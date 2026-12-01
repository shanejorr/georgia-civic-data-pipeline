"""ArcGIS Online web map items whose layers are embedded feature collections.

Some districts publish their attendance areas only inside a public web map:
the polygons live in the item's own JSON (``operationalLayers[].featureCollection``),
with no feature service behind them. The item data is one anonymous GET::

    GET https://www.arcgis.com/sharing/rest/content/items/<ITEM>/data?f=json

Only the data document is saved; the item's descriptive metadata (owner
account, etc.) is not fetched. Geometry arrives as Esri JSON rings in the
collection's spatial reference (usually Web Mercator, wkid 102100/3857) and is
reprojected to longitude/latitude.

``sources.yaml`` zone entry::

    - id: agol_webmap
      adapter: agol_webmap
      item_id: 58b441751a054c8db039b4e6021b7330
      publisher: district
      currency_status: current_presumed
      boundary_vintage: "..."
      levels: [elementary, middle, high]
      layers:                      # operational layer title -> level
        - {title: "High School Boundaries", level: high, name_field: SchoolName}
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import shapely

from src.etl.education.school_zones.school_attendance_zones._fetch import (
    FetchError,
    retrieved_on,
)
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    arcgis_rest,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)
from src.utils.geo.crs import project

name = "agol_webmap"
SHARING = "https://www.arcgis.com/sharing/rest/content/items"
WEB_MERCATOR = {102100, 102113, 3857, 900913}


def _data_url(item_id: str) -> str:
    return f"{SHARING}/{item_id}/data?f=json"


def _path(bronze_dir: Path, source: ZoneSource) -> Path:
    return bronze_dir / f"{source.id}__item_data.json"


def _check_webmap(content: bytes) -> None:
    try:
        doc = json.loads(content)
    except ValueError as exc:
        raise FetchError(f"item data is not JSON: {exc}") from exc
    if "error" in doc or "operationalLayers" not in doc:
        raise FetchError(f"not a web map: {str(doc.get('error', doc))[:200]}")


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    fetcher.fetch(
        _data_url(source.params["item_id"]),
        _path(bronze_dir, source),
        validate=_check_webmap,
    )


def _crs(spatial_reference: dict | None) -> str:
    sr = spatial_reference or {}
    wkid = sr.get("latestWkid") or sr.get("wkid")
    if wkid in WEB_MERCATOR:
        return "EPSG:3857"
    if wkid in (4326, None) and not sr.get("wkt"):
        return "EPSG:4326"
    raise RegistryError(f"unsupported spatial reference {sr}")


def _collections(doc: dict) -> dict[str, list[dict]]:
    """Operational layer title -> its feature-collection layers."""
    out: dict[str, list[dict]] = {}
    for layer in doc.get("operationalLayers") or []:
        fc = layer.get("featureCollection")
        if fc:
            out[" ".join(str(layer.get("title") or "").split())] = (
                fc.get("layers") or []
            )
    return out


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    path = _path(bronze_dir, source)
    if not path.exists():
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    doc = json.loads(path.read_bytes())
    collections = _collections(doc)
    rel = path.relative_to(bronze_dir.parent).as_posix()
    groups: dict[tuple[str, str], list] = defaultdict(list)
    for spec in params.get("layers") or []:
        title = " ".join(spec["title"].split())
        if title not in collections:
            raise RegistryError(
                f"{district.district_code}: web map has no layer {title!r} "
                f"(has {sorted(collections)})"
            )
        level = spec["level"]
        if level not in source.levels:
            continue
        for sub in collections[title]:
            fs = sub.get("featureSet") or {}
            ld = sub.get("layerDefinition") or {}
            crs = _crs(
                fs.get("spatialReference")
                or ld.get("spatialReference")
                or (ld.get("extent") or {}).get("spatialReference")
                or doc.get("spatialReference")
            )
            for feat in fs.get("features") or []:
                rings = (feat.get("geometry") or {}).get("rings")
                school = " ".join(
                    str(
                        (feat.get("attributes") or {}).get(spec["name_field"]) or ""
                    ).split()
                )
                if not rings or not school:
                    continue
                geom = arcgis_rest.esri_rings_to_geometry(rings)
                if crs != "EPSG:4326":
                    geom = shapely.make_valid(project(geom, crs, "EPSG:4326"))
                groups[(level, school)].append(geom)
    grades = params.get("grades") or {}
    out: list[RawZone] = []
    for (level, school), geoms in sorted(groups.items()):
        band = grades.get(school)
        out.append(
            RawZone(
                source_id=source.id,
                zone_level=level,
                source_school_name=school,
                geometry=shapely.union_all(geoms),
                method=params.get("method", "official_gis"),
                accuracy_class=params.get("accuracy_class", "authoritative_vector"),
                boundary_vintage=params["boundary_vintage"],
                currency_status=params["currency_status"],
                source_url=_data_url(params["item_id"]),
                source_publisher=params["publisher"],
                retrieved_on=retrieved_on(rel),
                grade_low=band[0] if band else None,
                grade_high=band[1] if band else None,
            )
        )
    return out
