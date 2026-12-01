"""KML documents — a district's Google My Maps export or a published .kml file.

A My Maps map a district embeds on its own site exports anonymously as KML::

    GET https://www.google.com/maps/d/kml?mid=<MAP_ID>&forcekml=1

Zones are Placemarks grouped in Folders; the folder says the level and the
placemark (or, where the map's author reused a shape, the folder) names the
school. Coordinates are longitude,latitude[,altitude] (KML is always WGS84).

``sources.yaml`` zone entry::

    - id: google_my_maps
      adapter: kml
      url: https://www.google.com/maps/d/kml?mid=...&forcekml=1
      publisher: district
      currency_status: current_presumed
      boundary_vintage: "..."
      levels: [elementary, middle, high]
      folders:
        - {folder: "Elementary Schools", level: elementary}
        # a folder whose placemark names are wrong: name the school here
        - {folder: "Albany Middle.kml", level: middle, school: "Albany Middle"}
      skip:                          # placemarks that are not current zones
        "Morningside Elementary": "closed in 2024 (now a pre-K center)"
      currency: {"MLK": stale_known_changes}   # optional per-name override
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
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
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "kml"
NS = {"k": "http://www.opengis.net/kml/2.2"}


def _path(bronze_dir: Path, source: ZoneSource) -> Path:
    return bronze_dir / f"{source.id}.kml"


def _check_kml(content: bytes) -> None:
    try:
        root = ET.fromstring(content)
    except ET.ParseError as exc:
        raise FetchError(f"not KML: {exc}") from exc
    if not root.tag.endswith("kml"):
        raise FetchError(f"not KML: root element {root.tag}")


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    fetcher.fetch(source.params["url"], _path(bronze_dir, source), validate=_check_kml)


def _text(el, tag: str) -> str:
    return " ".join((el.findtext(f"k:{tag}", default="", namespaces=NS)).split())


def _ring(el) -> list[tuple[float, float]]:
    coords = el.findtext(".//k:coordinates", default="", namespaces=NS).split()
    out = []
    for c in coords:
        parts = c.split(",")
        out.append((float(parts[0]), float(parts[1])))
    return out


def placemark_geometry(pm):
    """A Placemark's polygons (Polygon or MultiGeometry) as one shapely geometry."""
    polys = []
    for poly in pm.iter(f"{{{NS['k']}}}Polygon"):
        outer = poly.find("k:outerBoundaryIs", NS)
        if outer is None:
            continue
        shell = _ring(outer)
        holes = [_ring(h) for h in poly.findall("k:innerBoundaryIs", NS)]
        if len(shell) >= 4:
            polys.append(shapely.Polygon(shell, [h for h in holes if len(h) >= 4]))
    if not polys:
        return None
    geom = shapely.union_all([shapely.make_valid(p) for p in polys])
    return geom


def _folders(root) -> dict[str, list]:
    out: dict[str, list] = {}
    for folder in root.iter(f"{{{NS['k']}}}Folder"):
        out[_text(folder, "name")] = folder.findall("k:Placemark", NS)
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
    folders = _folders(ET.fromstring(path.read_bytes()))
    skip = params.get("skip") or {}
    currency = params.get("currency") or {}
    grades = params.get("grades") or {}
    rel = path.relative_to(bronze_dir.parent).as_posix()
    groups: dict[tuple[str, str], list] = defaultdict(list)
    for spec in params.get("folders") or []:
        title = " ".join(spec["folder"].split())
        if title not in folders:
            raise RegistryError(
                f"{district.district_code}: KML has no folder {title!r} "
                f"(has {sorted(folders)})"
            )
        level = spec["level"]
        if level not in source.levels:
            continue
        for pm in folders[title]:
            school = spec.get("school") or _text(pm, "name")
            if not school or school in skip:
                continue
            geom = placemark_geometry(pm)
            if geom is not None:
                groups[(level, school)].append(geom)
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
                currency_status=currency.get(school, params["currency_status"]),
                source_url=params["url"],
                source_publisher=params["publisher"],
                retrieved_on=retrieved_on(rel),
                grade_low=band[0] if band else None,
                grade_high=band[1] if band else None,
            )
        )
    return out
