"""ArcGIS REST feature layers (FeatureServer / MapServer) — official GIS.

``sources.yaml`` zone entry::

    - id: county_gis
      adapter: arcgis_rest
      levels: [elementary, middle, high]
      publisher: county                  # source_publisher
      method: official_gis               # default
      accuracy_class: authoritative_vector   # default
      currency_status: current_presumed
      boundary_vintage: "layer last edited 2026-09-18"
      layers:
        - url: https://.../FeatureServer/14      # verbatim
          where: "1=1"                          # optional server-side filter
          # a single-level layer:
          level: elementary
          name_field: SCHOOL
          # or a composite layer (one polygon per elementary zone carrying
          # its middle and high school names), dissolved per level:
          levels:
            elementary: {name_field: ELEMENTARY}
            middle: {name_field: MIDDLE}
          skip_names: ["N/A"]                   # values that are not schools
          grades: {"Some ES": [k, "03"]}        # optional per-name grade band
      fill_gaps: nearest     # parcel layers: streets/water go to the nearest zone
      level_currency: {elementary: stale_known_changes}   # optional per level

Download: the layer's ``?f=json`` metadata, its object-id list
(``returnIdsOnly``, saved as ``__ids.json``), then every feature paged by object
id (``outSR=4326``, ``f=geojson``; ``f=json`` Esri rings when the server has no
GeoJSON output), each page saved verbatim. Only the fields the build reads are
requested (the name fields, plus any ``extra_fields``): layers often carry
editor-tracking fields with staff names or emails, which never enter bronze. A
forced re-download removes pages a shrunken layer no longer fills.

Extract asserts the pages are complete: every object id the layer listed was
read exactly once (or, for bronze saved before the id list was kept, the page
files are exactly the logged requests and hold every feature asked for).
Features skipped for a null geometry or a null school name are counted in
``SKIPPED`` (the transform writes them to its manifest).

A GeoJSON polygon part lying inside another part of the same feature (a
"nested shell", which some servers emit for a hole) is a hole, as an Esri-JSON
counterclockwise ring is: parts are combined even-odd.
"""

from __future__ import annotations

import json
import logging
import re
from collections import defaultdict
from pathlib import Path

import shapely

from src.etl.education.school_zones.school_attendance_zones._fetch import (
    FetchError,
    _cached_log,
    retrieved_on,
)
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "arcgis_rest"
PAGE_SIZE = 200
logger = logging.getLogger(__name__)

# Features read but skipped, per (district, source id, layer index): those with
# no geometry, and per level those with no school name. Filled by extract().
SKIPPED: dict[tuple[str, str, int], dict] = {}


def _layer_prefix(source: ZoneSource, i: int) -> str:
    return f"{source.id}__layer{i}"


def _layers(source: ZoneSource) -> list[dict]:
    layers = source.params.get("layers") or []
    if not layers:
        raise RegistryError(f"{source.id}: arcgis_rest needs at least one layer")
    return layers


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    for i, layer in enumerate(_layers(source)):
        url = layer["url"].rstrip("/")
        prefix = _layer_prefix(source, i)
        meta_path = fetcher.fetch(
            url, bronze_dir / f"{prefix}__meta.json", params={"f": "json"}
        )
        meta = json.loads(meta_path.read_bytes())
        if "error" in meta:
            raise FetchError(f"{url}: {meta['error']}")
        pages = sorted(bronze_dir.glob(f"{prefix}__page*.json")) + sorted(
            bronze_dir.glob(f"{prefix}__page*.geojson")
        )
        if pages and not fetcher.force:
            continue
        where = layer.get("where") or "1=1"
        ids_raw = fetcher.request(
            url + "/query",
            params={"where": where, "returnIdsOnly": "true", "f": "json"},
        )
        ids_resp = ids_raw.json()
        if "error" in ids_resp:
            raise FetchError(f"{url}: {ids_resp['error']}")
        ids = sorted(ids_resp.get("objectIds") or [])
        if not ids:
            raise FetchError(f"{url}: no features match where={where!r}")
        # The layer's id list, kept so extract can assert every id was read.
        fetcher.save(
            bronze_dir / f"{prefix}__ids.json",
            ids_raw.content,
            url=url + "/query",
            request_desc=f"query where={where} returnIdsOnly ({len(ids)} ids)",
            content_type=ids_raw.headers.get("Content-Type"),
        )
        # Pages left from an earlier download of a larger layer would be read
        # as features: remove them before the new pages are written.
        for old in pages:
            old.unlink()
        out_fields = _out_fields(layer)
        formats = (meta.get("supportedQueryFormats") or "").lower()
        fmt = "geojson" if "geojson" in formats else "json"
        page_size = min(PAGE_SIZE, int(meta.get("maxRecordCount") or PAGE_SIZE))
        for k in range(0, len(ids), page_size):
            chunk = ids[k : k + page_size]

            def _fetch_page(fmt: str) -> None:
                fetcher.fetch(
                    url + "/query",
                    bronze_dir / f"{prefix}__page{k // page_size:03d}.{fmt}",
                    request_desc=(
                        f"query objectIds {chunk[0]}..{chunk[-1]} ({len(chunk)}), "
                        f"outFields={out_fields}, outSR=4326, f={fmt}"
                    ),
                    method="POST",
                    validate=lambda content: _check_features(content, chunk),
                    data={
                        "objectIds": ",".join(str(x) for x in chunk),
                        "outFields": out_fields,
                        "outSR": "4326",
                        "returnGeometry": "true",
                        "f": fmt,
                    },
                )

            try:
                _fetch_page(fmt)
            except FetchError:
                if fmt != "geojson":
                    raise
                # Some servers advertise GeoJSON but fail it: use Esri JSON.
                fmt = "json"
                _fetch_page(fmt)


def _check_features(content: bytes, ids: list[int] | None = None) -> None:
    """Reject an ArcGIS error document served with HTTP 200, and a page that
    is not every requested feature exactly once: one the server marks as
    truncated (``exceededTransferLimit``), or whose feature count (or, where
    features carry ids, id set) differs from the ``ids`` asked for."""
    try:
        doc = json.loads(content)
    except ValueError as exc:
        raise FetchError(f"query response is not JSON: {exc}") from exc
    if "error" in doc or "features" not in doc:
        raise FetchError(f"query failed: {str(doc.get('error', doc))[:200]}")
    if doc.get("exceededTransferLimit") or (doc.get("properties") or {}).get(
        "exceededTransferLimit"
    ):
        raise FetchError("query page truncated by the server (exceededTransferLimit)")
    if ids is None:
        return
    features = doc["features"]
    if len(features) != len(ids):
        raise FetchError(
            f"query returned {len(features)} features for {len(ids)} requested ids"
        )
    got = [f.get("id") for f in features]
    if all(g is not None for g in got) and sorted(got) != sorted(ids):
        raise FetchError("query returned features other than the requested ids")


def _out_fields(layer: dict) -> str:
    """The attribute fields to request: the name fields plus ``extra_fields``."""
    if "levels" in layer:
        names = {spec["name_field"] for spec in layer["levels"].values()}
    else:
        names = {layer["name_field"]}
    return ",".join(sorted(names | set(layer.get("extra_fields") or [])))


def esri_rings_to_geometry(rings: list[list[list[float]]]):
    """Esri JSON polygon rings → shapely (Multi)Polygon.

    Esri outer rings run clockwise and holes counterclockwise; each hole is
    assigned to the outer ring that contains it.
    """
    outers, holes = [], []
    for ring in rings:
        if len(ring) < 4:
            continue
        lr = shapely.LinearRing([(p[0], p[1]) for p in ring])
        (holes if lr.is_ccw else outers).append(lr)
    polys = [[shapely.Polygon(o), []] for o in outers]
    for h in holes:
        hp = shapely.Polygon(h)
        for entry in polys:
            if entry[0].contains(hp.representative_point()):
                entry[1].append(h)
                break
    out = [shapely.Polygon(o.exterior, hs) for o, hs in polys]
    geom = shapely.MultiPolygon(out) if out else shapely.Polygon()
    return geom if geom.is_valid else shapely.make_valid(geom)


def geojson_to_geometry(g: dict):
    """A GeoJSON (Multi)Polygon → shapely, with its polygon parts combined
    even-odd: a part inside another part (a "nested shell") is a hole, as in
    the Esri-JSON path. Parts that cross without nesting are unioned."""
    geom = shapely.geometry.shape(g)
    parts = [shapely.make_valid(p) for p in shapely.get_parts(geom)]
    if len(parts) < 2:
        return geom
    nested = False
    for i, a in enumerate(parts):
        for b in parts[i + 1 :]:
            if not shapely.intersects(a, b):
                continue
            if shapely.covers(a, b) or shapely.covers(b, a):
                nested = True
            elif shapely.area(shapely.intersection(a, b)) > 0:
                return shapely.union_all(parts)  # crossing parts: not a nesting
    if not nested:
        return geom
    out = parts[0]
    for p in parts[1:]:
        out = shapely.symmetric_difference(out, p)
    return out


def _page_files(bronze_dir: Path, prefix: str) -> list[Path]:
    return sorted(bronze_dir.glob(f"{prefix}__page*"))


def _expected_ids(bronze_dir: Path, prefix: str, pages: list[Path]):
    """``(count, ids or None)`` the pages must hold: the saved id list, or —
    for bronze saved before it was kept — the logged page requests ("query
    objectIds a..b (n)"), whose files must be exactly the pages on disk."""
    ids_path = bronze_dir / f"{prefix}__ids.json"
    if ids_path.exists():
        doc = json.loads(ids_path.read_bytes())
        ids = doc.get("objectIds") or []
        return len(ids), (set(ids), doc.get("objectIdFieldName"))
    numbers = [int(re.search(r"__page(\d+)", p.name).group(1)) for p in pages]
    if sorted(numbers) != list(range(len(pages))):
        raise RegistryError(
            f"{prefix}: page files {[p.name for p in pages]} are not one "
            "contiguous download (a stale page left by an earlier one?)"
        )
    log = _cached_log()
    total = 0
    for page in pages:
        rel = page.relative_to(bronze_dir.parent).as_posix()
        m = re.search(
            r"objectIds \S+ \((\d+)\)", (log.get(rel) or {}).get("request", "")
        )
        if m is None:
            raise RegistryError(f"{rel}: no logged page request to check it against")
        total += int(m.group(1))
    return total, None


def _features(bronze_dir: Path, prefix: str) -> list[tuple[dict, object]]:
    """(attributes, geometry) for every feature saved for one layer;
    ``None`` geometry for a feature that has none."""
    out = []
    for page in _page_files(bronze_dir, prefix):
        doc = json.loads(page.read_bytes())
        if page.suffix == ".geojson":
            for f in doc.get("features") or []:
                g = f.get("geometry")
                props = dict(f.get("properties") or {})
                if f.get("id") is not None:
                    props.setdefault("__id", f["id"])
                out.append((props, geojson_to_geometry(g) if g else None))
        else:
            for f in doc.get("features") or []:
                g = f.get("geometry") or {}
                out.append(
                    (
                        f.get("attributes") or {},
                        esri_rings_to_geometry(g["rings"]) if g.get("rings") else None,
                    )
                )
    return out


def _check_complete(where: str, bronze_dir: Path, prefix: str, feats: list) -> None:
    """Every feature the layer listed was read, once."""
    pages = _page_files(bronze_dir, prefix)
    count, ids = _expected_ids(bronze_dir, prefix, pages)
    if len(feats) != count:
        raise RegistryError(
            f"{where}: read {len(feats)} features but the layer listed {count} "
            "(incomplete or stale pages: re-run download.py --force)"
        )
    if ids is None:
        return
    id_set, oid_field = ids
    got = [
        a.get("__id", a.get(oid_field)) if oid_field else a.get("__id")
        for a, _ in feats
    ]
    if all(g is not None for g in got) and (
        len(set(got)) != len(got) or set(got) != id_set
    ):
        raise RegistryError(f"{where}: the pages' object ids differ from the layer's")


def _clean_name(value) -> str | None:
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    grades = params.get("grades") or {}
    groups: dict[tuple[str, str], list] = defaultdict(list)
    urls: dict[tuple[str, str], str] = {}
    retrieved: dict[tuple[str, str], object] = {}
    for i, layer in enumerate(_layers(source)):
        prefix = _layer_prefix(source, i)
        where = f"{district.district_code} {source.id} layer {i}"
        feats = _features(bronze_dir, prefix)
        if not feats:
            raise RegistryError(f"{where}: no bronze — run download.py")
        _check_complete(where, bronze_dir, prefix, feats)
        skipped = {
            "district_code": district.district_code,
            "source_id": source.id,
            "layer": i,
            "url": layer["url"],
            "null_geometry": sum(g is None for _, g in feats),
            "null_name": {},
        }
        feats = [(a, g) for a, g in feats if g is not None]
        page = sorted(bronze_dir.glob(f"{prefix}__page*"))[0]
        rel = page.relative_to(bronze_dir.parent).as_posix()
        per_level = (
            layer["levels"]
            if "levels" in layer
            else {layer["level"]: {"name_field": layer["name_field"]}}
        )
        skip = set(layer.get("skip_names") or [])
        layer_retrieved = retrieved_on(rel)
        for level, spec in per_level.items():
            if level not in source.levels:
                continue
            for attrs, geom in feats:
                school = _clean_name(attrs.get(spec["name_field"]))
                if school is None:
                    skipped["null_name"][level] = skipped["null_name"].get(level, 0) + 1
                    continue
                if school in skip:
                    continue
                key = (level, school)
                groups[key].append(geom)
                urls[key] = layer["url"]
                retrieved[key] = layer_retrieved
        SKIPPED[(district.district_code, source.id, i)] = skipped
        if skipped["null_geometry"] or skipped["null_name"]:
            logger.info(
                f"{where}: skipped {skipped['null_geometry']} feature(s) with no "
                f"geometry and {skipped['null_name'] or 'none'} with no school name"
            )
    merged = {key: shapely.union_all(geoms) for key, geoms in groups.items()}
    if params.get("fill_gaps") == "nearest":
        # Parcel-built zones leave streets and water out: share those gaps
        # out by nearest zone (see _gapfill).
        from src.etl.education.school_zones.school_attendance_zones import (
            _gapfill,
        )
        from src.etl.education.school_zones.school_attendance_zones import (
            _reference as ref,
        )

        for level in {lv for lv, _ in merged}:
            container = ref.container(district.district_code, level)
            filled = _gapfill.fill_gaps(
                {s: g for (lv, s), g in merged.items() if lv == level}, container
            )
            # The filled zones stop at the district outline; parcels the
            # source assigns beyond it (city annexations newer than TIGER)
            # are kept so the transform's clip report measures them (test B)
            # before its clip removes them.
            merged.update(
                {
                    (level, s): shapely.union(
                        g,
                        shapely.difference(
                            shapely.make_valid(merged[(level, s)]), container
                        ),
                    )
                    for s, g in filled.items()
                }
            )
    out: list[RawZone] = []
    for (level, school), geom in sorted(merged.items()):
        band = grades.get(school)
        out.append(
            RawZone(
                source_id=source.id,
                zone_level=level,
                source_school_name=school,
                geometry=geom,
                method=params.get("method", "official_gis"),
                accuracy_class=params.get("accuracy_class", "authoritative_vector"),
                boundary_vintage=params["boundary_vintage"],
                currency_status=(params.get("level_currency") or {}).get(
                    level, params["currency_status"]
                ),
                source_url=urls[(level, school)],
                source_publisher=params["publisher"],
                retrieved_on=retrieved[(level, school)],
                grade_low=band[0] if band else None,
                grade_high=band[1] if band else None,
            )
        )
    return out
