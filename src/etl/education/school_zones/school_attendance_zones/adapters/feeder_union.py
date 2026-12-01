"""Zones derived from another source's zones by the district's feeder key.

Some districts draw only elementary zones and publish which elementary zones
feed each middle and high school (Gordon County's map legend: Red Bud,
Fairmount and Sonoraville ES feed Red Bud MS and Sonoraville HS; Belwood ES
splits at I-75). A middle or high zone is then the union of its feeder zones,
with a split zone cut along a TIGER/Line road fetched from TIGERweb into bronze.
Such a row's ``method`` is ``feeder_union`` (no source draws that level); its
``accuracy_class``, ``positional_rmse_m`` and source URL are its base zones'.

``sources.yaml`` zone entry::

    - id: feeders
      adapter: feeder_union
      from_source: geopdf            # the district's zone source to build from
      levels: [middle, high]
      accuracy_class: derived_from_official_map   # default: the base zones'
      currency_status: current_presumed
      boundary_vintage: "..."
      key_url: https://…/map.png     # optional: the document stating the feeder
                                     # key, when not the base source (fetched
                                     # into bronze as evidence; Jackson's legend)
      lines:
        i75: {where: "NAME LIKE 'I- 75%'", bbox: [-85.1, 34.35, -84.6, 34.75]}
      unions:
        - name: Red Bud MS
          level: middle
          parts: [Red Bud, Fairmount, Sonoraville,
                  {part: Belwood, line: i75, side: east}]

A part may instead be cut to (``within``) or cut away from (``outside``) a
named area that a second copy of the district's zones assigns to one school
(``_copies.copy_area``: Gordon's road listings put the Newtown roads of Red Bud
ES on the Ashworth MS / Gordon Central HS sheet, against the map's feeder key)::

      areas:
        newtown: {copy: road_list, level: middle, zone: AMS,
                  bbox: [-84.936, 34.5, -84.875, 34.545]}
      unions:
        - name: Ashworth MS
          level: middle
          parts: [Tolbert, {part: Red Bud, within: newtown}]
        - name: Red Bud MS
          level: middle
          parts: [{part: Red Bud, outside: newtown}, Fairmount]
"""

from __future__ import annotations

import json
from pathlib import Path

import shapely
from shapely.ops import nearest_points, split

from src.etl.education.school_zones.school_attendance_zones._copies import (
    copy_area,
    reassign,
)
from src.etl.education.school_zones.school_attendance_zones._fetch import (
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

name = "feeder_union"
TIGERWEB_PRIMARY_ROADS = (
    "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/"
    "Transportation/MapServer/2"
)
SIDES = ("east", "west", "north", "south")


def _line_path(bronze_dir: Path, source: ZoneSource, key: str) -> Path:
    return bronze_dir / f"{source.id}__line_{key}.geojson"


def _key_path(bronze_dir: Path, source: ZoneSource, url: str) -> Path:
    suffix = Path(url.split("?")[0]).suffix.lower() or ".bin"
    return bronze_dir / f"{source.id}__feeder_key{suffix}"


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    # The document that states the feeder key, when it is not the base
    # source itself (Jackson's map legend), kept in bronze as evidence.
    if source.params.get("key_url"):
        url = source.params["key_url"]
        fetcher.fetch(url, _key_path(bronze_dir, source, url))
    for key, spec in (source.params.get("lines") or {}).items():
        xmin, ymin, xmax, ymax = spec["bbox"]
        fetcher.fetch(
            spec.get("url", TIGERWEB_PRIMARY_ROADS) + "/query",
            _line_path(bronze_dir, source, key),
            params={
                "where": spec["where"],
                "geometry": f"{xmin},{ymin},{xmax},{ymax}",
                "geometryType": "esriGeometryEnvelope",
                "inSR": "4326",
                "spatialRel": "esriSpatialRelIntersects",
                "outFields": "NAME,MTFCC",
                "returnGeometry": "true",
                "outSR": "4326",
                "f": "geojson",
            },
            validate=arcgis_rest._check_features,
        )


def _line(path: Path):
    doc = json.loads(path.read_bytes())
    lines = [
        shapely.geometry.shape(f["geometry"])
        for f in doc.get("features") or []
        if f.get("geometry")
    ]
    if not lines:
        raise RegistryError(f"{path.name}: no line features")
    return shapely.line_merge(shapely.union_all(lines))


def _side(piece, line, side: str) -> bool:
    p = piece.representative_point()
    q = nearest_points(line, p)[0]
    return {
        "east": p.x > q.x,
        "west": p.x < q.x,
        "north": p.y > q.y,
        "south": p.y < q.y,
    }[side]


def _cut(geom, line, side: str):
    if side not in SIDES:
        raise RegistryError(f"feeder_union: side {side!r} not in {SIDES}")
    pieces = [
        piece
        for poly in shapely.get_parts(geom)
        for piece in shapely.get_parts(split(poly, line))
    ]
    keep = [p for p in pieces if _side(p, line, side)]
    if not keep:
        raise RegistryError(f"feeder_union: nothing {side} of the line")
    return shapely.union_all(keep)


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        get_adapter,
    )

    params = source.params
    base_source = next(
        (z for z in district.zones if z.id == params["from_source"]), None
    )
    if base_source is None:
        raise RegistryError(
            f"{district.district_code}: feeder_union source "
            f"{params['from_source']!r} not found"
        )
    base = {}
    base_zones = get_adapter(base_source.adapter).extract(
        district, base_source, bronze_dir, ctx
    )
    for raw in reassign(district, base_source, base_zones, bronze_dir):
        base.setdefault(raw.source_school_name, raw)
    lines = {
        key: _line(_line_path(bronze_dir, source, key))
        for key in params.get("lines") or {}
    }
    first_line = next(iter(params.get("lines") or {}), None)
    rel = (
        _line_path(bronze_dir, source, first_line)
        .relative_to(bronze_dir.parent)
        .as_posix()
        if first_line
        else None
    )
    if params.get("key_url"):
        key = _key_path(bronze_dir, source, params["key_url"])
        if not key.exists():
            raise RegistryError(
                f"{district.district_code} {source.id}: no bronze feeder key — "
                "run download.py"
            )
        rel = key.relative_to(bronze_dir.parent).as_posix()
    areas = {
        key: copy_area(district, spec, bronze_dir)
        for key, spec in (params.get("areas") or {}).items()
    }
    out: list[RawZone] = []
    for spec in params.get("unions") or []:
        if spec["level"] not in source.levels:
            continue
        geoms, rmses = [], []
        for part in spec["parts"]:
            name_ = part if isinstance(part, str) else part["part"]
            if name_ not in base:
                raise RegistryError(
                    f"{district.district_code}: feeder part {name_!r} is not a "
                    f"zone of {params['from_source']!r}"
                )
            geom = base[name_].geometry
            if base[name_].positional_rmse_m is not None:
                rmses.append(base[name_].positional_rmse_m)
            if not isinstance(part, str):
                if "line" in part:
                    geom = _cut(geom, lines[part["line"]], part["side"])
                if "within" in part:
                    geom = shapely.intersection(geom, areas[part["within"]])
                if "outside" in part:
                    geom = shapely.difference(geom, areas[part["outside"]])
            geoms.append(geom)
        template = base[next(iter(base))]
        out.append(
            RawZone(
                source_id=source.id,
                zone_level=spec["level"],
                source_school_name=spec["name"],
                geometry=shapely.make_valid(shapely.union_all(geoms)),
                # No source draws this level: the row says it is a union (its
                # lines, accuracy class and error are the base zones').
                method=params.get("method", "feeder_union"),
                accuracy_class=params.get("accuracy_class", template.accuracy_class),
                boundary_vintage=params["boundary_vintage"],
                currency_status=params["currency_status"],
                source_url=template.source_url,
                source_publisher=params.get("publisher", template.source_publisher),
                retrieved_on=retrieved_on(rel) if rel else template.retrieved_on,
                # A union is as uncertain as its least certain part.
                positional_rmse_m=max(rmses) if rmses else None,
                notes={"feeder_parts": [str(p) for p in spec["parts"]]},
            )
        )
    return out
