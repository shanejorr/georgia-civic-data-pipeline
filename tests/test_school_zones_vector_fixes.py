"""Unit tests for the ``only_uncovered`` zone-source option (no gold, no network).

A source marked ``only_uncovered: true`` (Clayton's Fountain Elementary: its
2014 lines from NCES SABS 2015-16) keeps only the part of its level that the
district's other sources leave uncovered, so the current source wins wherever
the two disagree and the older drawing adds no overlap.
"""

from __future__ import annotations

import datetime as dt

import numpy as np
import shapely

from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)
from src.etl.education.school_zones.school_attendance_zones.transform import (
    _keep_uncovered,
)
from src.utils.geo.crs import area_m2


def _district(*sources: reg.ZoneSource) -> reg.District:
    return reg.District(
        district_code="999",
        name="Test County",
        tier="A",
        terms={"redistribution": "unstated"},
        zones=tuple(sources),
        expected_schools={},
    )


def _raw(source_id: str, name: str, geom, level: str = "elementary") -> RawZone:
    return RawZone(
        source_id=source_id,
        zone_level=level,
        source_school_name=name,
        geometry=geom,
        method="official_gis",
        accuracy_class="authoritative_vector",
        boundary_vintage="test",
        currency_status="current_presumed",
        source_url="https://example.org",
        source_publisher="district",
        retrieved_on=dt.date(2026, 10, 1),
    )


# About 1.1 km squares near Atlanta (lon/lat), so areas are in square metres.
WEST = shapely.box(-84.40, 33.60, -84.39, 33.61)
EAST = shapely.box(-84.39, 33.60, -84.38, 33.61)
# The older drawing overlaps WEST's eastern quarter and covers EAST's area.
OLD = shapely.box(-84.3925, 33.60, -84.38, 33.61)


def _area(g) -> float:
    return float(area_m2(np.array([g], dtype=object))[0])


def test_marked_source_keeps_only_what_the_others_leave_uncovered():
    live = reg.ZoneSource(id="live", adapter="arcgis_rest", levels=("elementary",))
    old = reg.ZoneSource(
        id="old",
        adapter="arcgis_rest",
        levels=("elementary",),
        params={"only_uncovered": True},
    )
    prepared = [
        (_raw("live", "West ES", WEST), ("0001",), WEST),
        (_raw("old", "East ES", OLD), ("0002",), OLD),
    ]
    problems: list[str] = []
    out = _keep_uncovered(_district(live, old), prepared, problems)
    assert problems == []
    assert len(out) == 2
    # The live source's zone is untouched.
    assert out[0][2] is WEST
    # The old drawing loses the part the live zone covers: what is left is
    # EAST, with no overlap against WEST.
    kept = out[1][2]
    assert _area(shapely.symmetric_difference(kept, EAST)) < 1.0
    assert _area(shapely.intersection(kept, WEST)) < 1.0


def test_marked_source_ignores_other_levels_and_unmarked_districts():
    live = reg.ZoneSource(id="live", adapter="arcgis_rest", levels=("middle",))
    old = reg.ZoneSource(
        id="old",
        adapter="arcgis_rest",
        levels=("elementary",),
        params={"only_uncovered": True},
    )
    prepared = [
        (_raw("live", "West MS", WEST, "middle"), ("0003",), WEST),
        (_raw("old", "East ES", OLD), ("0002",), OLD),
    ]
    out = _keep_uncovered(_district(live, old), prepared, [])
    # Nothing at the elementary level besides the marked source: kept whole.
    assert out[1][2] is OLD
    # A district with no marked source is returned as is.
    plain = [(_raw("live", "West MS", WEST, "middle"), ("0003",), WEST)]
    assert _keep_uncovered(_district(live), plain, []) is plain


def test_marked_zone_fully_covered_is_a_problem():
    live = reg.ZoneSource(id="live", adapter="arcgis_rest", levels=("elementary",))
    old = reg.ZoneSource(
        id="old",
        adapter="arcgis_rest",
        levels=("elementary",),
        params={"only_uncovered": True},
    )
    inner = shapely.box(-84.398, 33.602, -84.392, 33.608)
    prepared = [
        (_raw("live", "West ES", WEST), ("0001",), WEST),
        (_raw("old", "Gone ES", inner), ("0004",), inner),
    ]
    problems: list[str] = []
    out = _keep_uncovered(_district(live, old), prepared, problems)
    assert [r.source_id for r, _, _ in out] == ["live"]
    assert len(problems) == 1 and "only_uncovered" in problems[0]


def test_only_uncovered_is_parsed_as_a_source_parameter(tmp_path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        """
districts:
  '999':
    name: Test County
    tier: A
    terms: {redistribution: unstated}
    zones:
    - id: live
      adapter: infofinder
      levels: [elementary]
    - id: old
      adapter: arcgis_rest
      levels: [elementary]
      only_uncovered: true
"""
    )
    d = reg.load_sources(path)["999"]
    assert d.zones[1].params["only_uncovered"] is True
    assert not d.zones[0].params.get("only_uncovered")
