"""Zone-source adapters, keyed by the ``adapter`` name used in ``sources.yaml``.

Each adapter module exposes ``download(district, source, bronze_dir, fetcher)``
and ``extract(district, source, bronze_dir, ctx) -> list[RawZone]`` (see
:mod:`.base`).
"""

from __future__ import annotations

from types import ModuleType

from src.etl.education.school_zones.school_attendance_zones.adapters import (
    agol_webmap,
    arcgis_rest,
    busplanner,
    district_outline,
    etstack,
    feeder_union,
    findmyschool,
    geopdf,
    infofinder,
    kml,
    mapline,
    raster_geopdf,
    raster_image,
    slide_zones,
    street_list,
    vector_pdf,
    xyz_tiles,
)

ADAPTERS: dict[str, ModuleType] = {
    m.name: m
    for m in (
        agol_webmap,
        arcgis_rest,
        busplanner,
        district_outline,
        etstack,
        feeder_union,
        findmyschool,
        geopdf,
        infofinder,
        kml,
        mapline,
        raster_geopdf,
        raster_image,
        slide_zones,
        street_list,
        vector_pdf,
        xyz_tiles,
    )
}


def get_adapter(name: str) -> ModuleType:
    try:
        return ADAPTERS[name]
    except KeyError as exc:
        raise KeyError(
            f"unknown zone adapter {name!r}; known: {sorted(ADAPTERS)}"
        ) from exc
