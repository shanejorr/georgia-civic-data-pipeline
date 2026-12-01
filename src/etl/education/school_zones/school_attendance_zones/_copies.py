"""Areas a district's second copy assigns to one of its zones.

A second copy (``sources.yaml`` ``second_copies``: a district street listing
rebuilt on TIGER/Line, another layer) normally only checks the published zones
(test D). Where the copy is the better evidence for part of the district (the
district's current road listing against an older map), an adapter may take
that part from it. ``copy_area`` is the copy's zone ``zone`` at ``level``, cut
to ``bbox`` (the area where the copy was checked road by road against the
published zones; outside it the copy is not used), in longitude/latitude::

    {copy: road_list, level: middle, zone: AMS, bbox: [-84.936, 34.5, -84.875, 34.545]}

``near: {copy, level, zone, buffer_m}`` further keeps the area within
``buffer_m`` metres of another copy's zone: a street listing of one zone (whose
names also match same-named streets in other towns) cut to the neighbourhood of
the map it goes with. The copy is built by its own adapter, once per district
and copy.

``reassign`` on any zone source moves the part of zone ``from`` that such an
area covers to zone ``to`` (the transform applies it to every source's zones,
and ``feeder_union`` to its base source's)::

    reassign:
      - {from: Tolbert, to: Red Bud, copy: road_list, level: elementary,
         zone: RBE, bbox: [-84.936, 34.505, -84.916, 34.534],
         boundary_vintage: "..."}

The two zones' rows then describe the mix: a ``reassign`` may set their
``boundary_vintage``, ``currency_status``, ``currency_note``, ``method`` and
``accuracy_class``;
when it sets a digitized ``method``, the rows also take the copy zone's
``positional_rmse_m`` (the larger of the two).
"""

from __future__ import annotations

from pathlib import Path

import shapely

from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)

_ZONES: dict[tuple[str, str, str], dict[tuple[str, str], object]] = {}
DIGITIZED = ("raster_digitized", "tile_digitized", "pdf_vector_georeferenced")
ROW_FIELDS = (
    "boundary_vintage",
    "currency_status",
    "currency_note",
    "method",
    "accuracy_class",
)


def _copy_zones(district: District, copy_id: str, bronze_dir: Path) -> dict:
    # adapters import this module: the registry of adapters is imported late.
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        get_adapter,
    )

    key = (district.district_code, copy_id, str(bronze_dir))
    if key not in _ZONES:
        source = next((c for c in district.copies if c.id == copy_id), None)
        if source is None:
            raise RegistryError(
                f"{district.district_code}: no second copy {copy_id!r} with an adapter"
            )
        raws = get_adapter(source.adapter).extract(district, source, bronze_dir, None)
        _ZONES[key] = {(r.zone_level, r.source_school_name): r for r in raws}
    return _ZONES[key]


def _copy_zone(district: District, spec: dict, bronze_dir: Path):
    zones = _copy_zones(district, spec["copy"], bronze_dir)
    key = (spec["level"], str(spec["zone"]))
    if key not in zones:
        raise RegistryError(
            f"{district.district_code}: copy {spec['copy']!r} has no {key[0]} zone "
            f"{key[1]!r} (has {sorted(zones)})"
        )
    return zones[key]


def copy_area(district: District, spec: dict, bronze_dir: Path):
    """The copy's zone ``spec['zone']`` at ``spec['level']`` within ``spec['bbox']``."""
    zone = _copy_zone(district, spec, bronze_dir)
    bbox = spec.get("bbox")
    if not bbox or len(bbox) != 4:
        raise RegistryError(
            f"{district.district_code}: an area from copy {spec['copy']!r} needs a "
            "bbox [xmin, ymin, xmax, ymax]"
        )
    area = shapely.intersection(zone.geometry, shapely.box(*bbox))
    near = spec.get("near")
    if near:
        # A street listing names streets, not places: a common name ('Main St')
        # also matches the same name in another town. ``near`` keeps the area
        # within ``buffer_m`` of another copy's zone (the map the listing goes with).
        from src.utils.geo.crs import from_equal_area, to_equal_area

        other = _copy_zone(district, near, bronze_dir).geometry
        reach = from_equal_area(
            shapely.buffer(to_equal_area(other), float(near["buffer_m"]))
        )
        area = shapely.intersection(area, reach)
    return shapely.make_valid(area)


def reassign(district: District, source: ZoneSource, zones: list, bronze_dir: Path):
    """``source``'s zones (``RawZone``) after its ``reassign`` moves: per level,
    zone ``from`` loses the area to zone ``to``. A no-op without ``reassign``."""
    for spec in source.params.get("reassign") or []:
        area = copy_area(district, spec, bronze_dir)
        level = spec["level"]
        frm = [
            z
            for z in zones
            if z.source_school_name == spec["from"] and z.zone_level == level
        ]
        to = [
            z
            for z in zones
            if z.source_school_name == spec["to"] and z.zone_level == level
        ]
        if not frm or not to:
            raise RegistryError(
                f"{district.district_code} {source.id}: reassign needs zones "
                f"{spec['from']!r} and {spec['to']!r} at {level}"
            )
        moved = shapely.union_all([shapely.intersection(z.geometry, area) for z in frm])
        for z in frm:
            z.geometry = shapely.make_valid(shapely.difference(z.geometry, area))
        for z in to:
            z.geometry = shapely.make_valid(shapely.union(z.geometry, moved))
        rmse = _copy_zone(district, spec, bronze_dir).positional_rmse_m
        for z in frm + to:
            z.notes = {**z.notes, "reassigned_from_copy": spec["copy"]}
            for field in ROW_FIELDS:
                if field in spec:
                    setattr(z, field, spec[field])
            if spec.get("method") in DIGITIZED and rmse is not None:
                z.positional_rmse_m = max(z.positional_rmse_m or 0.0, rmse)
    return zones
