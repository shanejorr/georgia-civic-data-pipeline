"""Unit tests for the zone x tract crosswalk weights (no gold, no network)."""

from __future__ import annotations

import numpy as np
import polars as pl
import shapely

from src.etl.education.school_zones.school_attendance_zone_tracts.transform import (
    _apportion,
    _coverage_matrices,
    _gap_columns,
    _grade_weights,
    largest_flags,
    substantive_gap,
)


def _square(x0, y0, x1, y1):
    # Unit coordinates placed in Georgia (shares are measured in EPSG:5070).
    return shapely.box(-84 + x0 / 100, 33 + y0 / 100, -84 + x1 / 100, 33 + y1 / 100)


def _matrices(zones, blocks):
    pts = shapely.point_on_surface(blocks)
    return _coverage_matrices(zones, blocks, shapely.get_x(pts), shapely.get_y(pts))


def test_blocks_by_interior_point_straddle_edge_and_gap():
    # Two zones split the unit square at x = 0.5.
    west, east = _square(0, 0, 0.5, 1), _square(0.5, 0, 1, 1)
    blocks = np.array(
        [
            _square(0.0, 0.0, 0.2, 0.2),  # inside west
            _square(0.4, 0.0, 0.64, 0.2),  # straddles 10/24 west, 14/24 east
            _square(0.95, 0.95, 1.2, 1.2),  # mostly past the district: edge
            _square(2.0, 2.0, 2.2, 2.2),  # touches no zone: gap
            _square(0.45, 0.4, 0.8, 0.6),  # straddles 1/7 west, 6/7 east
            _square(0.9, 1.0, 1.1, 1.3),  # touched, point in the district: gap
        ],
        dtype=object,
    )
    share, inside = _matrices([west, east], blocks)
    outside = np.array([False, False, True, True, False, False])
    weights, stats = _grade_weights(share, inside, outside)
    assert stats == {
        "straddling": 2,
        "straddling_gap": 0,
        "interior_point": 1,
        "gap_point": 0,
        "edge": 1,
        "gap": 2,
        "overlap_point": 0,
    }
    # The last column is the (absent) gap.
    np.testing.assert_allclose(weights[0], [1, 0, 0])
    np.testing.assert_allclose(weights[1], [10 / 24, 14 / 24, 0], atol=1e-4)
    np.testing.assert_allclose(weights[2], [0, 1, 0])
    np.testing.assert_allclose(weights[3], [0, 0, 0])
    np.testing.assert_allclose(weights[4], [1 / 7, 6 / 7, 0], atol=1e-4)
    np.testing.assert_allclose(weights[5], [0, 0, 0])


def test_edge_rule_needs_one_percent():
    # A block whose point is outside the district, grazed by a zone (<1%): gap.
    zone = _square(0, 0, 1, 1)
    block = np.array([_square(0.999, 0.2, 1.5, 0.4)], dtype=object)
    share, inside = _matrices([zone], block)
    weights, stats = _grade_weights(share, inside, np.array([True]))
    assert stats["gap"] == 1 and weights.sum() == 0


def test_a_sliver_below_the_straddle_share_does_not_split():
    west, east = _square(0, 0, 0.5, 1), _square(0.5, 0, 1, 1)
    block = np.array([_square(0.1, 0.1, 0.504, 0.2)], dtype=object)  # 1% east
    share, inside = _matrices([west, east], block)
    weights, stats = _grade_weights(share, inside, np.array([False]))
    np.testing.assert_allclose(weights[0], [1, 0, 0])
    assert stats["interior_point"] == 1


def test_apportion_keeps_whole_persons_and_block_totals():
    weights = np.array([[0.5, 0.5], [1 / 3, 2 / 3], [1, 0], [0, 0]])
    pop = np.array([3, 10, 7, 5])
    persons = _apportion(weights, pop)
    assert persons.dtype == np.int64
    assert persons[0].sum() == 3 and persons[1].sum() == 10
    assert persons[1].tolist() == [3, 7]
    assert persons[2].tolist() == [7, 0]
    assert persons[3].tolist() == [0, 0]  # a gap block counts toward no zone


def test_largest_zone_flag_is_per_grade():
    # Tract T at grade 05: school A has 10 people, B 30 (B flagged); at grade
    # 06 only C serves (flagged). Exactly one flag per tract and grade.
    df = pl.DataFrame(
        {
            "district_code": ["601"] * 4,
            "school_code": ["0001", "0002", "0003", "0001"],
            "grade_level": ["05", "05", "06", "k"],
            "tract_geoid": ["T", "T", "T", "T"],
            "num_population": [10, 30, 40, 10],
            "land_m2": [1.0, 2.0, 3.0, 1.0],
        }
    )
    assert largest_flags(df).to_list() == [False, True, True, True]


def test_block_partly_in_an_inhabited_gap_is_split_with_it():
    """A block 70% in a zone whose interior point lies in the gap (a withheld
    new school's area) is split 70/30, not given whole to the gap; one whose
    point is in the zone is split the same way, not given whole to the zone."""
    zone = _square(0, 0, 0.7, 1)
    container = _square(0, 0, 1, 1)
    blocks = np.array(
        [
            _square(0.0, 0.0, 1.0, 0.1),  # 70% zone; point at x=0.5 in the zone
            _square(0.6, 0.2, 0.9333, 0.3),  # 30% zone; point in the gap
            _square(0.1, 0.5, 0.3, 0.7),  # wholly in the zone
            _square(0.8, 0.5, 0.95, 0.7),  # wholly in the gap
        ],
        dtype=object,
    )
    pts = shapely.point_on_surface(blocks)
    bx, by = shapely.get_x(pts), shapely.get_y(pts)
    pop = np.array([100, 60, 40, 500])
    gap = substantive_gap(container, zone, bx, by, pop)
    assert gap is not None
    share, inside = _coverage_matrices([zone], blocks, bx, by)
    gap_share, gap_inside = _gap_columns(gap, blocks, bx, by, np.zeros(len(blocks)))
    weights, stats = _grade_weights(
        share, inside, np.zeros(len(blocks), dtype=bool), gap_share, gap_inside
    )
    np.testing.assert_allclose(weights[0], [0.7, 0.3], atol=0.02)
    np.testing.assert_allclose(weights[1], [0.3, 0.7], atol=0.02)
    np.testing.assert_allclose(weights[2], [1, 0])
    np.testing.assert_allclose(weights[3], [0, 1])
    assert stats["straddling_gap"] == 2 and stats["gap_point"] == 1
    persons = _apportion(weights, pop)[:, 0]  # the gap's people count nowhere
    np.testing.assert_allclose(persons, [70, 18, 40, 0], atol=1)


def test_uninhabited_or_thin_gaps_do_not_compete():
    """Marsh or a lake no source zones (nobody's interior point in it), and a
    sliver under twice the opening radius, are not gaps for the split."""
    zone = _square(0, 0, 0.7, 1)
    container = _square(0, 0, 1, 1)
    blocks = np.array([_square(0.6, 0.0, 0.9, 0.2), _square(0.8, 0.5, 0.95, 0.7)])
    pts = shapely.point_on_surface(blocks)
    bx, by = shapely.get_x(pts), shapely.get_y(pts)
    assert substantive_gap(container, zone, bx, by, np.array([0, 0])) is None
    sliver = _square(0, 0, 0.95, 1)  # leaves a strip about 46 m wide
    assert substantive_gap(container, sliver, bx, by, np.array([300, 500])) is None


def test_gap_share_is_net_of_block_water():
    """A zone source that stops at the shoreline leaves a block's water
    uncovered: that part is not taken from the zone."""
    zone = _square(0, 0, 0.7, 1)
    container = _square(0, 0, 1, 1)
    block = np.array([_square(0.5, 0.4, 0.8, 0.6)], dtype=object)  # 2/3 zone
    pts = shapely.point_on_surface(block)
    bx, by = shapely.get_x(pts), shapely.get_y(pts)
    gap = substantive_gap(
        container, zone, np.r_[bx, -83.9], np.r_[by, 33.005], np.array([0, 900])
    )
    share, _ = _gap_columns(gap, block, bx, by, np.array([1 / 3]))
    assert share[0] == 0.0
