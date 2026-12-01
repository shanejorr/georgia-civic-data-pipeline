"""Real-gold consistency checks for school attendance zones.

These guard facts the generic validator does not recompute from first
principles:

- Tier N districts really are one zoned school per grade, and their zones are
  exactly the TIGER district outline (a district that silently splits a level
  in a future rebuild fails here, not just in review).
- Gold equals an in-memory rebuild for fast, offline districts (catches gold
  committed stale against the tracked registry/bronze).
- The coverage table's statuses agree with its own percentages and with an
  independent block-level population recomputation for sample districts.

All tests skip cleanly when local gold (or bronze) is absent — CI has none.
No network. Read-only.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import polars as pl
import pytest
import shapely

from src.utils.geo.crs import to_equal_area
from src.utils.geo.geoparquet import read_geoparquet

GOLD = Path("data/gold")
YEAR_DIR = GOLD / "education/school_attendance_zones/year=2027"
GEOM_DIR = GOLD / "education/_geometries"
BRONZE = Path("data/bronze/education/school_zones/school_attendance_zones")

pytestmark = [
    pytest.mark.data,
    pytest.mark.skipif(
        not (YEAR_DIR / "zones.parquet").exists(), reason="no local zones gold"
    ),
]

GRADE_NUM = {"pk": -1, "k": 0}
LEVEL_GRADES = {"elementary": range(0, 6), "middle": range(6, 9), "high": range(9, 13)}


def _gnum(g: str) -> int:
    return GRADE_NUM[g] if g in GRADE_NUM else int(g)


@pytest.fixture(scope="module")
def zones():
    df, geoms = read_geoparquet(YEAR_DIR / "zones.parquet")
    return df.with_columns(pl.Series("geometry", [shapely.to_wkb(g) for g in geoms]))


@pytest.fixture(scope="module")
def coverage():
    return pl.read_parquet(YEAR_DIR / "_coverage.parquet")


def test_tier_n_one_school_per_grade(zones, coverage):
    n_codes = coverage.filter(pl.col("status") == "one_school_per_grade")[
        "district_code"
    ].to_list()
    assert len(n_codes) == 82
    z = zones.filter(pl.col("district_code").is_in(n_codes))
    violations = []
    for (code, lvl), grp in z.group_by(["district_code", "zone_level"]):
        for g in LEVEL_GRADES[lvl]:
            rows = grp.filter(
                (pl.col("grade_low").map_elements(_gnum, return_dtype=pl.Int32) <= g)
                & (pl.col("grade_high").map_elements(_gnum, return_dtype=pl.Int32) >= g)
            )
            n = rows["school_code"].n_unique()
            if n != 1:
                violations.append((code, lvl, g, n))
    assert violations == []


def test_tier_n_zones_equal_tiger_outline(zones, coverage):
    bounds, bgeoms = read_geoparquet(GEOM_DIR / "school_district_boundaries.parquet")
    bounds = bounds.with_columns(
        pl.Series("geometry", [shapely.to_wkb(g) for g in bgeoms])
    )
    n_codes = coverage.filter(pl.col("status") == "one_school_per_grade")[
        "district_code"
    ].to_list()
    worst = 0.0
    for code in n_codes:
        tiger = bounds.filter(pl.col("district_code") == code)
        z = zones.filter(pl.col("district_code") == code)
        for row in z.iter_rows(named=True):
            parts = tiger.filter(pl.col("boundary_type") == "unified")
            # An extension counts at the grades it serves (Fort Benning 09-12).
            ext = tiger.filter(
                (pl.col("boundary_type") == "secondary_extension")
                & (
                    pl.col("grade_low").map_elements(_gnum, return_dtype=pl.Int32)
                    <= _gnum(row["grade_low"])
                )
                & (
                    pl.col("grade_high").map_elements(_gnum, return_dtype=pl.Int32)
                    >= _gnum(row["grade_low"])
                )
            )
            parts = pl.concat([parts, ext])
            outline = shapely.unary_union(
                [shapely.from_wkb(g) for g in parts["geometry"]]
            )
            sym = (
                to_equal_area(shapely.from_wkb(row["geometry"]))
                .symmetric_difference(to_equal_area(outline))
                .area
            )
            worst = max(worst, sym)
    assert worst <= 100.0  # m²; measured 0.0 at review time


def test_coverage_status_consistent_with_percentages(zones, coverage):
    """Every row, whatever its status: a zoned level covers 98% of land and
    2020 population; a one-school level covers 98% of land, and any
    population shortfall (Block Assignment File blocks outside the outline) is
    explained in the reason; a level short of that is ``partial``, and only in
    a partial district (review SZ-39)."""
    for row in coverage.iter_rows(named=True):
        code = row["district_code"]
        for lvl in LEVEL_GRADES:
            status = row[f"level_status_{lvl}"]
            land = row[f"pct_land_area_{lvl}"]
            pop = row[f"pct_population_{lvl}"]
            if status == "zoned":
                assert land >= 0.98 and pop >= 0.98, (code, lvl, land, pop)
            elif status == "one_school_per_grade":
                assert land >= 0.98, (code, lvl, land)
                if pop < 0.98:
                    assert "current outline leaves out" in (row["reason"] or ""), (
                        code,
                        lvl,
                        pop,
                    )
            elif status == "partial":
                assert row["status"] == "partial", (code, lvl, row["status"])
            else:
                assert status in ("not_available", "served_by_other_district")
                assert land is None and pop is None, (code, lvl, status)
        if row["status"] == "partial":
            assert row["reason"], row["district_code"]
        if row["status"] == "one_school_per_grade":
            assert row["methods"] == "district_outline", (
                row["district_code"],
                row["methods"],
            )


def _recompute_pop_coverage(zones, coverage, code, level):
    """Worst-grade share of 2020 block-interior-point population covered by any
    zone (any level) assigning that grade; universe: the district's blocks in
    the 2020 Block Assignment File plus those whose interior point lies in its
    TIGER outline (the sample districts have no secondary extension)."""
    blocks = pl.read_parquet(
        GEOM_DIR / "census_blocks_2020.parquet",
        columns=["district_census_id", "population", "intpt_lon", "intpt_lat"],
    )
    dists = pl.read_parquet(
        GOLD / "education/_dimensions/districts.parquet",
        columns=["district_code", "district_census_id", "district_type"],
    ).filter(pl.col("district_type") == "standard")
    dc2code = dict(zip(dists["district_census_id"], dists["district_code"]))
    outline = pl.read_parquet(
        GEOM_DIR / "school_district_boundaries.parquet",
        columns=["district_code", "boundary_type", "geometry"],
    ).filter((pl.col("district_code") == code) & (pl.col("boundary_type") == "unified"))
    shape = shapely.from_wkb(outline["geometry"][0])
    inside = shapely.contains_xy(
        shape, blocks["intpt_lon"].to_numpy(), blocks["intpt_lat"].to_numpy()
    )
    blocks = blocks.with_columns(
        pl.col("district_census_id").replace_strict(dc2code, default=None).alias("dc"),
        pl.Series("in_outline", inside),
    ).filter((pl.col("dc") == code) | pl.col("in_outline"))
    if blocks.height == 0:
        return None
    dz = zones.filter(pl.col("district_code") == code)
    pts = shapely.points(blocks["intpt_lon"].to_numpy(), blocks["intpt_lat"].to_numpy())
    pop = blocks["population"].to_numpy()
    from shapely import STRtree

    worst = 1.0
    for g in LEVEL_GRADES[level]:
        gz = dz.filter(
            (pl.col("grade_low").map_elements(_gnum, return_dtype=pl.Int32) <= g)
            & (pl.col("grade_high").map_elements(_gnum, return_dtype=pl.Int32) >= g)
        )
        if gz.height == 0:
            return 0.0
        tree = STRtree([shapely.from_wkb(w) for w in gz["geometry"]])
        idx = tree.query(pts, predicate="covered_by")
        covered = np.zeros(len(pop), bool)
        covered[np.unique(idx[0])] = True
        worst = min(worst, pop[covered].sum() / pop.sum() if pop.sum() else 1.0)
    return worst


@pytest.mark.parametrize(
    "code,level",
    [
        ("633", "elementary"),
        ("651", "elementary"),
        ("648", "elementary"),
        ("603", "high"),
    ],
)
def test_coverage_population_matches_recompute(zones, coverage, code, level):
    row = coverage.filter(pl.col("district_code") == code).to_dicts()[0]
    claimed = row[f"pct_population_{level}"]
    recomputed = _recompute_pop_coverage(zones, coverage, code, level)
    assert recomputed is not None
    assert abs(claimed - recomputed) < 0.001, (claimed, recomputed)


@pytest.mark.skipif(not BRONZE.exists(), reason="no local zones bronze")
@pytest.mark.parametrize("code", ["603", "785"])
def test_gold_matches_in_memory_rebuild(zones, code):
    from src.etl.education.school_zones.school_attendance_zones import (
        _registry as reg,
    )
    from src.etl.education.school_zones.school_attendance_zones import transform as t

    sources = reg.load_sources()
    aliases = reg.load_aliases()
    rows, geoms, _clip, _alias_obs, _withheld = t.build_zone_rows(
        {code: sources[code]}, aliases
    )
    gold = zones.filter(pl.col("district_code") == code)
    assert len(rows) == gold.height, (len(rows), gold.height)
    rebuilt = {}
    for row, geom in zip(rows, geoms, strict=True):
        key = (row["school_code"], row["zone_level"], row["grade_low"])
        rebuilt[key] = (row, geom)
    for grow in gold.iter_rows(named=True):
        key = (grow["school_code"], grow["zone_level"], grow["grade_low"])
        assert key in rebuilt, key
        rrow, rgeom = rebuilt[key]
        sym = (
            to_equal_area(shapely.from_wkb(grow["geometry"]))
            .symmetric_difference(to_equal_area(rgeom))
            .area
        )
        assert sym < 1.0, (key, sym)
        for attr in ("method", "accuracy_class", "currency_status", "source_url"):
            assert rrow[attr] == grow[attr], (key, attr, rrow[attr], grow[attr])
