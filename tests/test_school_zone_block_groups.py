"""Unit tests for the zone x block group crosswalk (no gold, no network):
the shared ``district_rows`` grouped by block group with apportioned
households, and the block-group transform's consistency gates."""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import polars as pl
import pytest
import shapely

from src.etl.education.school_zones.school_attendance_zone_block_groups import (
    transform as bgx,
)
from src.etl.education.school_zones.school_attendance_zone_tracts import (
    transform as xw,
)

TRACT = "13001000100"
BG_A, BG_B = TRACT + "1", TRACT + "2"


def _square(x0, y0, x1, y1):
    # Unit coordinates placed in Georgia (shares are measured in EPSG:5070).
    return shapely.box(-84 + x0 / 100, 33 + y0 / 100, -84 + x1 / 100, 33 + y1 / 100)


@pytest.fixture
def district(monkeypatch):
    """Two zones splitting the unit square at x = 0.5 and four blocks: one
    in each half, one straddling the line (half each way), one more in the
    east. Every block is in the district's universe; no extensions."""
    container = _square(0, 0, 1, 1)
    monkeypatch.setattr(xw.ref, "container", lambda *a, **k: container)
    monkeypatch.setattr(xw.ref, "_extensions", lambda *a, **k: [])
    blocks = np.array(
        [
            _square(0.1, 0.1, 0.3, 0.3),  # west, BG_A
            _square(0.6, 0.1, 0.8, 0.3),  # east, BG_B
            _square(0.4, 0.5, 0.6, 0.7),  # straddles, BG_A
            _square(0.7, 0.6, 0.9, 0.8),  # east, BG_A
        ],
        dtype=object,
    )
    pts = shapely.point_on_surface(blocks)
    bdf = pl.DataFrame(
        {
            "intpt_lon": shapely.get_x(pts),
            "intpt_lat": shapely.get_y(pts),
            "population": [10, 20, 7, 5],
            "land_area_m2": [1.0, 1.0, 1.0, 1.0],
            "water_area_m2": [0.0, 0.0, 0.0, 0.0],
            "tract_geoid": [TRACT] * 4,
            "block_group_geoid": [BG_A, BG_B, BG_A, BG_A],
        }
    )
    monkeypatch.setattr(
        xw, "block_universe", lambda *a, **k: np.ones(bdf.height, dtype=bool)
    )
    zdf = pl.DataFrame(
        {
            "district_code": ["601", "601"],
            "school_code": ["0101", "0102"],
            "zone_level": ["elementary", "elementary"],
            "grade_low": ["k", "k"],
            "grade_high": ["05", "05"],
        }
    )
    zgeoms = np.array([_square(0, 0, 0.5, 1), _square(0.5, 0, 1, 1)], dtype=object)
    households = np.array([4, 9, 3, 2])
    return zdf, zgeoms, bdf, blocks, households


def _rows(district, unit_col, extra=True):
    zdf, zgeoms, bdf, blocks, households = district
    rows = xw.district_rows(
        zdf,
        zgeoms,
        bdf,
        blocks,
        defaultdict(int),
        {},
        {"num_households": households} if extra else None,
        unit_col,
    )
    return pl.DataFrame(rows)


def test_block_group_rows_add_up_to_the_tract_rows(district):
    bg = _rows(district, "block_group_geoid")
    tract = _rows(district, "tract_geoid", extra=False)
    key = ["school_code", "grade_level"]
    summed = bg.group_by(key).agg(pl.col("num_population").sum()).sort(key)
    assert summed.equals(tract.select(*key, "num_population").sort(key))
    # The tract crosswalk passes no extra: its rows carry no household column.
    assert "num_households" not in tract.columns


def test_households_are_whole_and_add_to_the_blocks(district):
    bg = _rows(district, "block_group_geoid")
    k = bg.filter(pl.col("grade_level") == "k")
    assert k["num_households"].dtype == pl.Int64
    # Every block is covered, so each block group's households are all placed.
    got = dict(
        k.group_by("block_group_geoid").agg(pl.col("num_households").sum()).iter_rows()
    )
    assert got == {BG_A: 4 + 3 + 2, BG_B: 9}
    # The straddling block's 3 households split by largest remainder: 1 + 2
    # or 2 + 1 between the schools, never fractions.
    west = k.filter(
        (pl.col("school_code") == "0101") & (pl.col("block_group_geoid") == BG_A)
    )
    assert west["num_households"][0] in (4 + 1, 4 + 2)


def test_build_rejects_an_unknown_unit(monkeypatch):
    monkeypatch.setattr(xw.ref, "blocks", lambda: (pl.DataFrame(), np.array([])))
    with pytest.raises(xw.CrosswalkError):
        xw.build(pl.DataFrame(), np.array([]), unit_col="county_fips")


def test_dimension_gate_passes_and_fails(tmp_path, monkeypatch):
    dim = tmp_path / "block_groups.parquet"
    pl.DataFrame(
        {
            "block_group_geoid": [BG_A, BG_B],
            "population_2020": [22, 20],
            "households_2020": [9, 9],
        }
    ).write_parquet(dim)
    monkeypatch.setattr(bgx, "BLOCK_GROUPS_DIM", dim)
    bdf = pl.DataFrame(
        {
            "block_geoid": [BG_A + "001", BG_B + "001", BG_A + "002"],
            "population": [10, 20, 12],
        }
    )
    hh = pl.DataFrame({"block_geoid": bdf["block_geoid"], "households": [4, 9, 5]})
    out = bgx.check_against_dimension(bdf, hh)
    assert dict(out.sort("block_group_geoid").iter_rows()) == {BG_A: 9, BG_B: 9}
    with pytest.raises(bgx.BlockGroupCrosswalkError):
        bgx.check_against_dimension(
            bdf, hh.with_columns(pl.Series("households", [4, 9, 6]))
        )


def test_tract_crosswalk_gate_passes_and_fails(tmp_path, monkeypatch):
    gold = tmp_path / "schools.parquet"
    pl.DataFrame(
        {
            "district_code": ["601"],
            "school_code": ["0101"],
            "grade_level": ["k"],
            "tract_geoid": [TRACT],
            "num_population": [30],
        }
    ).write_parquet(gold)
    monkeypatch.setattr(bgx, "TRACT_CROSSWALK", gold)
    rows = pl.DataFrame(
        {
            "district_code": ["601", "601"],
            "school_code": ["0101", "0101"],
            "grade_level": ["k", "k"],
            "block_group_geoid": [BG_A, BG_B],
            "num_population": [10, 20],
        }
    )
    assert bgx.check_against_tract_crosswalk(rows)["mismatches"] == 0
    with pytest.raises(bgx.BlockGroupCrosswalkError):
        bgx.check_against_tract_crosswalk(
            rows.with_columns(pl.Series("num_population", [10, 21]))
        )
