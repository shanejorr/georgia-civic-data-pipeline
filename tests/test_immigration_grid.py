"""Tests for the domain grid module (``src/etl/immigration/_grid.py``).

The behaviour of the four helpers is covered through their re-export in
``tests/test_immigration_shared.py``; these tests pin the move itself: the
``deportation_data`` re-exports and every DOL OFLC transform use the very same
function objects, so no immigration topic can drift onto a second copy.
"""

from __future__ import annotations

import importlib

import polars as pl
import pytest

from src.etl.immigration import _grid
from src.etl.immigration.deportation_data import _shared

GRID_NAMES = ["ALL", "complete_grid", "cube_aggregate", "fill_grid"]

DOL_TRANSFORMS = [
    "src.etl.immigration.dol_oflc.h2a_certifications.transform",
    "src.etl.immigration.dol_oflc.h2b_certifications.transform",
    "src.etl.immigration.dol_oflc.h1b_lca_positions.transform",
]


@pytest.mark.parametrize("name", [*GRID_NAMES, "georgia_county_fips"])
def test_shared_reexports_the_grid_objects(name):
    assert getattr(_shared, name) is getattr(_grid, name)


@pytest.mark.parametrize("module", DOL_TRANSFORMS)
def test_dol_transforms_use_the_domain_grid(module):
    mod = importlib.import_module(module)
    for name in [*GRID_NAMES, "georgia_county_fips"]:
        assert getattr(mod, name) is getattr(_grid, name), name


def test_cube_fill_round_trip_without_month():
    """The DOL shape: a year-only time frame, two categoricals, zero-filled."""
    apps = pl.DataFrame(
        {
            "year": pl.Series([2025, 2025, 2025], dtype=pl.Int32),
            "status": ["a", "a", "b"],
            "kind": ["x", "y", "x"],
            "n": [1, 2, 4],
        }
    )
    cube = _grid.cube_aggregate(
        apps, ["year"], ["status", "kind"], [pl.col("n").sum().alias("n")]
    )
    years = pl.DataFrame({"year": [2025]}, schema={"year": pl.Int32})
    grid = _grid.complete_grid(
        years, {"status": ["all", "a", "b"], "kind": ["all", "x", "y"]}
    )
    out = _grid.fill_grid(grid, cube, ["year", "status", "kind"], ["n"])
    assert out.height == 9
    cell = dict(
        ((s, k), n) for s, k, n in out.select("status", "kind", "n").iter_rows()
    )
    assert cell[("all", "all")] == 7
    assert cell[("b", "y")] == 0  # an empty cell is a real zero
    assert cell[("a", "all")] == 3
