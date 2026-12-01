"""Transform: population, all ages and ages 5-17, in each school attendance zone.

Two rows per school zone (school x zone_level), one per ``age_bracket``
(``all`` and ``5_17``), with the zone's estimated population (key metric),
its population density per square mile of land, each with a 90% margin of
error, and the zone's land area. The zones are the
``school_attendance_zones`` geometry topic; the population is the ACS
5-year estimates (table B01001) of the release ``_vintages.ACS_END_YEAR``
names. A sibling of
``school_zone_income``, built the same way: a zone that is its whole school
district takes the Census's own figures for that district; one that is its
whole county (and not a whole district) takes the county's; every other zone
is rolled up from **block groups** through the official
``school_attendance_zone_block_groups`` crosswalk (``estimate_source``).

Decisions (Shane, 2026-10-07)
-----------------------------
1. **Key metric**: ``num_population``.
2. **Units**: density is ``rate_per_area`` (the per-area factor is in the
   column name, as ``rate_per_population`` keeps its per-N factor there);
   land area is ``area``. Both units were added for this topic.
3. **Withholding**: the same rule as income. A population estimate whose
   90% margin exceeds the estimate is NULLed, with its margin, its density
   and the density's margin. ``land_area_sq_mi`` is never withheld. Withheld
   counts are reported by ``age_bracket`` (manifest ``withheld_uncertain``).
4. **Land area is a plain metric column, not a declared denominator.** No
   column sets ``metric_component`` (a ``count`` key metric has no
   components, and that rule stays). The topic still publishes everything
   pooled density needs; the contract's ``usage`` gives the formula,
   ``SUM(num_population) / SUM(land_area_sq_mi)`` at one ``zone_level`` and
   one ``age_bracket``.
5. **Overcount** (2026-10-08, pending re-approval): a pooled figure
   over a level's zones double-counts where schools split the level's
   grades (Bryan County's elementary zones about 45% high), so each row
   carries ``pct_level_overcounted``, its district level's share of summed
   2020 people counted more than once (``level_overcount``), and the
   contract's school_code ``non_additive`` names it (``overlap_share``):
   consumers pool only where it is 0. A level-wide share, not a per-zone
   one: the block-group weights tell exactly how much a level's zones
   overcount together, but not which zone's homes inside a shared block
   group are the doubled ones (a per-zone split credits neighbours sharing
   the block group; 23 zones got spurious shares under 1%), and the level's
   share is what decides whether a pooled sum double-counts. 2026-10-08: of
   216 district levels with two or more zones, 148 compute to 0 and 68
   overcount, from 0.0455 (Henry elementary) to 0.75; no single-zone level
   overcounts. The computation is ``_zone_rollup.level_overcount``, shared
   with ``school_zone_income``'s households share (moved there unchanged,
   2026-10-08; this gold re-ran byte-identical).

Method (whole districts and counties)
-------------------------------------
- The classification is ``_zone_rollup.classify_zones``, shared with
  ``school_zone_income``: a zone is its whole district when, at every grade it
  serves, it is the district's only zone, no extension beyond the district's
  unified outline serves the grade, and it holds at least 99% of the 2020
  population the crosswalk weighs the district over; its whole county when
  it holds 99% of the county's 2020 population and the county 99% of its at
  every grade. District figures are preferred where both apply.
- Such a zone serves the district's (county's) published B01001 figures:
  ``all`` is ``B01001_001``; ``5_17`` is the sum of the six 5-17 cells (male
  ``_004``-``_006``, female ``_028``-``_030``), margin by root sum of
  squares with the Census zero-estimate rule (``_acs.moe_sum``), as the
  census ``population_by_age`` topic builds its ``5_17``. The Census
  **controls** most district and county totals to its population estimates
  and publishes no margin for them (annotation -555555555): those ``all``
  rows carry a NULL margin.
- The block-group roll-up is still computed for these zones and compared
  with the published figures (manifest ``whole_area_check``). 2026-10-07:
  388 whole-district zones (132 districts) and one whole-county zone
  (Chattahoochee's high zone, county 13053), as in income. The all-ages
  roll-up equals the published figure for 292 of the 389, two more within
  0.05% (a county district's block groups nest in it exactly); p90 gap
  1.8%, largest Webster (roll-up
  2,296 vs 1,997 +/- 345). Webster's district is smaller than its county
  (a 0.05 sq mi piece, 71 people in 2020, is in Stewart's district and
  Stewart's zone, in the ACS geography as on the crosswalk), so its total
  is not a Census control total and is sampled: the ACS puts 384 people in
  that piece (Webster County minus district equals Stewart district minus
  county, cell by cell), within the margins. Checked after the Claude
  review, 2026-10-07.

Method (block groups)
---------------------
- **Zone weights.** The crosswalk gives, per school, grade and 2020 block
  group, ``pct_of_block_group_population``: the share of the block group's
  2020 population in the zone at that grade. A block group's ACS people are
  placed in the zone in that share, averaged over the level's grades the
  school serves (a grade where the zone misses the block group counts 0;
  ``_zone_rollup.zone_weights``); where the zone differs between grades,
  ``zone_differs_by_grade`` is true: its block groups or their 2020 people
  differ (the shared test), or its land differs by at least 0.001 sq mi (a
  block with no people in the zone at some grades only; added after the
  Codex review, 2026-10-07: 19 zones, 3 of them by land alone). A
  crosswalk block group with no 2020 population gets no weight; the
  transform hard-fails if the ACS puts people there (none on 2026-10-07).
- **Population**: the weighted sum over the zone's block groups, for ``all``
  (``B01001_001``) and ``5_17`` (each block group's six cells summed first).
- **Margins**: a block group's ``5_17`` margin is the root sum of squares of
  its six cell margins (zero-estimate rule); the zone's margin is the root
  sum of squares of its block groups' weighted margins, Census zero-cell
  rule across block groups (``_zone_rollup.weighted_var``).

Land area and density
---------------------
- ``land_area_sq_mi`` = sum over the zone's block groups of the block
  group's ``land_area_sq_mi`` (``_dimensions/block_groups``, 2020 TIGER
  land) times the crosswalk's ``pct_of_block_group_area``, averaged over
  grades like the population weights. That share is a share of **land**: the
  crosswalk sums block ``land_area_m2`` times each block's zone weight over
  the block group's summed block land (checked 2026-10-07). The same method
  serves every zone, whole-district and whole-county ones included, so
  densities are comparable. Rounded to 0.001 square mile.
- ``population_per_sq_mi`` = ``num_population`` / ``land_area_sq_mi`` (the
  served, rounded values), to 0.1. Its margin is the population margin over
  the land area: land area is treated as exact.

Run checks (manifest)
---------------------
- ``district_totals`` (hard-fails on a large gap): per district and grade,
  the zones' served ``all`` populations add to the district's published
  total, scaled by the share of the district's 2020 population the zones
  cover at that grade (the crosswalk's covered people over the district's
  block universe); every district's worst grade per level is reported.
  Tested where a block-group zone serves the grade; grades an extension
  serves are reported only (the ACS district excludes Fort Benning and Fort
  Stewart: Liberty's grades 7-12 run 17% over, Fort Stewart's people). The
  tolerance, ``DISTRICT_TOTAL_MAX_GAP`` = 5%: on 2026-10-07 the 736 tested
  grades in 69 districts have a median gap of 0 (zones that partition a
  county district's block groups add to it exactly) and a largest of +3.65%
  (Dalton, whose block groups straddle the city line and are split by 2020
  shares); a weighting or mapping error moves a district by far more.
- ``whole_area_check`` (report): block-group roll-up vs published figures.
- ``census_age_check`` (report): the published district figures against
  ``census/population_by_age`` gold for the same release (read-only; 2026-10-07: all
  180 standard districts identical in both brackets).
- ``land_vs_polygon`` (hard-fails): each zone's land area is at most its
  polygon's ``area_sq_mi`` in ``school_attendance_zones``, plus a tolerance
  (``POLYGON_REL_TOL``, 10%: the crosswalk gives a block to the zone holding
  its interior point whole, so land can pass the drawn line; median ratio
  0.99, largest 1.058 on 2026-10-07).
- The crosswalk must have passed its last validation after it was written
  (``_zone_rollup.load_crosswalk``; sha256 in the manifest).
- Bronze identities (hard-fail): every file adds to the same state totals,
  ``5_17`` never exceeds ``all``, every crosswalk block group is in the
  bronze, every standard district maps to one ACS district.

Decisions (structural)
----------------------
- **One measure family (§2a)**: residents of the zone. ``num_population`` is
  the key; ``age_bracket`` is a subset hierarchy (``all`` the total row);
  density is a same-event variant; land area is its base.
- **year** is the zones' school year (its ending calendar year), as on the
  crosswalk; the ACS release is ``_vintages.ACS_END_YEAR``'s (``ACS_SPAN``).
- **Grain** (year, district_code, school_code, zone_level, age_bracket),
  built one row per key; the dedup call is a documented no-op behind the
  collision guard.
- **Casts are strict**: the bronze is all-numeric with the annotation
  sentinel as its only missingness.
- **Determinism**: zone sums run in numpy in a fixed order.

Usage:
    uv run python -m src.etl.education.school_zones.school_zone_population.transform
"""

from __future__ import annotations

import hashlib
import logging
from pathlib import Path

import numpy as np
import polars as pl

from src.etl.census.acs import _acs
from src.etl.education.school_zones import _zone_rollup as rollup
from src.etl.education.school_zones._vintages import (
    ACS_END_YEAR,
    ACS_SPAN,
    CENSUS_YEAR,
    POPULATION_COLUMN,
    acs_span,
    school_year,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    GRADES,
    LEVELS,
    level_of_grade,
)
from src.etl.education.school_zones.school_zone_population.download import (
    AGE_BRACKET_CELLS,
    BRONZE_FILES,
    VARIABLES,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    EDUCATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

TOPIC = "school_zone_population"
BRONZE_DIR = Path("data/bronze/education/school_zones/school_zone_population")
GOLD_DIR = Path("data/gold/education/school_zone_population")
BLOCK_GROUPS_DIM = rollup.BLOCK_GROUPS_DIM
ZONES_DIR = Path("data/gold/education/school_attendance_zones")
CENSUS_AGE_GOLD = Path(f"data/gold/census/population_by_age/year={ACS_END_YEAR}")

ERA = f"acs5_{acs_span(ACS_END_YEAR, sep='_')}"
AGE_BRACKETS: tuple[str, ...] = tuple(AGE_BRACKET_CELLS)
# The zone grain, estimate_source values and ACS keys shared with income.
ZONE_KEY = rollup.ZONE_KEY
SOURCES = rollup.SOURCES
ACS_KEYS = rollup.ACS_KEYS

# Rounding of the served figures.
LAND_DECIMALS = 3
DENSITY_DECIMALS = 1
# The level overcount column (``_zone_rollup.level_overcount``).
OVERCOUNT_COLUMN = "pct_level_overcounted"
# A zone whose land differs between the grades it serves by at least this
# (the served precision) is flagged zone_differs_by_grade even where its
# people do not differ (2026-10-07: 3 zones; 9 more differ by less).
LAND_GRADE_DIFF_SQ_MI = 0.001

# District totals: a zone set's served population over its district's
# published total, scaled by the zones' 2020 coverage of the district, may
# differ from 1 by at most this much at any tested grade (see
# district_totals; 2026-10-07 largest +3.65%, Dalton).
DISTRICT_TOTAL_MAX_GAP = 0.05
# district_totals' name for that census coverage share (manifest).
COVERAGE = f"coverage_{CENSUS_YEAR}"
# Land vs polygon: a zone's land area may exceed its polygon's area by at
# most this share plus this many square miles (see land_vs_polygon). The
# crosswalk gives a block whose interior point the zone holds to the zone
# whole, so land can pass the drawn line: 2026-10-07, 157 of 1,945 zones
# exceed their polygon, at most by 5.8% (Glynn 4052, 1.787 vs 1.689 sq mi:
# its interior-point blocks hold 0.26 sq mi outside the line). A grade or
# level double count, or a unit slip, is 100% or more.
POLYGON_REL_TOL = 0.10
POLYGON_ABS_TOL_SQ_MI = 0.01

STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "zone_level",
    "age_bracket",
    "num_population",
    "num_population_moe",
    "population_per_sq_mi",
    "population_per_sq_mi_moe",
    "land_area_sq_mi",
    "pct_level_overcounted",
    "estimate_source",
    "zone_differs_by_grade",
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "zone_level": pl.Utf8,
    "age_bracket": pl.Utf8,
    "num_population": pl.Int64,
    "num_population_moe": pl.Int64,
    "population_per_sq_mi": pl.Float64,
    "population_per_sq_mi_moe": pl.Float64,
    "land_area_sq_mi": pl.Float64,
    "pct_level_overcounted": pl.Float64,
    "estimate_source": pl.Utf8,
    "zone_differs_by_grade": pl.Boolean,
    "detail_level": pl.Utf8,
}
METRIC_COLUMNS: list[str] = [
    "num_population",
    "num_population_moe",
    "population_per_sq_mi",
    "population_per_sq_mi_moe",
    "land_area_sq_mi",
    "pct_level_overcounted",
]
NATURAL_KEYS: list[str] = ["year", *ZONE_KEY, "age_bracket"]


class ZonePopulationError(rollup.ZoneRollupError):
    """Raised when an input is stale or a bronze identity or run check fails."""


# =============================================================================
# Inputs
# =============================================================================
def _est(bracket: str) -> str:
    return f"pop_{bracket}"


def _moe(bracket: str) -> str:
    return f"pop_{bracket}_moe"


def read_acs(level: str, year: int, manifest: TransformManifest) -> pl.DataFrame:
    """One ACS bronze file (``level`` = block_groups, districts or counties):
    per geography (keyed by ``ACS_KEYS[level]``), ``pop_all`` /
    ``pop_all_moe`` and ``pop_5_17`` / ``pop_5_17_moe``, Float64. Sentinels
    (controlled margins) -> NULL (masked); ``5_17`` sums its six cells, margin
    by root sum of squares with the zero-estimate rule."""
    path = BRONZE_DIR / BRONZE_FILES[level]
    geo, key = ACS_KEYS[level]
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    _acs.require_columns(df, ["NAME", *geo, *VARIABLES], path.name)
    manifest.record_file(path, year, ERA, df.height, df.columns)
    key_parts = geo[1:] if level == "districts" else geo
    df = df.select(
        pl.concat_str(key_parts).alias(key),
        *[pl.col(v).cast(pl.Float64, strict=True) for v in VARIABLES],
    )
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, year)
    cols = []
    for bracket, cells in AGE_BRACKET_CELLS.items():
        est = [f"{c}E" for c in cells]
        moe = [f"{c}M" for c in cells]
        cols.append(pl.sum_horizontal(est).alias(_est(bracket)))
        cols.append(
            (
                pl.col(moe[0]) if len(cells) == 1 else _acs.moe_sum(*moe, estimates=est)
            ).alias(_moe(bracket))
        )
    estimates = [c for c in VARIABLES if c.endswith("E")]
    out = df.select(
        key,
        pl.any_horizontal(pl.col(estimates).is_null()).alias("_missing"),
        *cols,
    )
    bad = out.filter(pl.col("_missing") | (pl.col(_est("5_17")) > pl.col(_est("all"))))
    if bad.height or out[key].is_duplicated().any():
        raise ZonePopulationError(
            f"{path.name}: {bad.height} rows with a missing estimate or 5-17 "
            f"above the total (or duplicate keys): {bad.head(3).rows()}"
        )
    return out.drop("_missing")


def record_age_brackets(manifest: TransformManifest) -> None:
    """The B01001 cell -> age_bracket map, as a categorical recode."""
    cell_map = {c: b for b, cells in AGE_BRACKET_CELLS.items() for c in cells}
    cells = pl.Series("cell", list(cell_map))
    manifest.record_categorical(
        "age_bracket", cell_map, cells, cells.replace_strict(cell_map)
    )


def check_state_totals(levels: dict[str, pl.DataFrame]) -> dict:
    """The three files add to the same state totals for both brackets (the
    block groups tile the counties and the state; the ACS districts, standard
    and not, tile the state); hard-fails otherwise."""
    totals = {
        level: {b: int(df[_est(b)].sum()) for b in AGE_BRACKETS}
        for level, df in levels.items()
    }
    if len({tuple(t.values()) for t in totals.values()}) != 1:
        raise ZonePopulationError(f"state totals differ between files: {totals}")
    return {
        "totals": totals,
        "note": (
            "Population summed over every row of each bronze file (all ACS "
            "districts, including 00003 and 99999): identical, as the "
            "geographies tile the state."
        ),
    }


def controlled_margins(levels: dict[str, pl.DataFrame]) -> dict:
    """Rows of each file whose all-ages margin is the controlled-estimate
    annotation (NULLed by ``read_acs``)."""
    return {
        "rows_with_null_all_margin": {
            level: int(df[_moe("all")].null_count()) for level, df in levels.items()
        },
        "note": (
            "B01001_001M is the -555555555 annotation (a controlled estimate: "
            "fixed to the Census population estimates, no margin published) "
            "on these rows of each file; masked_values lists the same counts "
            "per column. Whole-area zones taking such a total serve a NULL "
            "all-ages margin."
        ),
    }


def map_districts(acs: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """The ACS school-district rows keyed by ``district_code``: the standard
    districts only (Fort Stewart's DoDEA district and the "Remainder of
    Georgia" balance have none); every standard district must be there."""
    sdu = _acs.load_standard_district_map()
    out = acs.join(sdu, on="district_census_id", how="inner")
    missing = sdu.join(acs, on="district_census_id", how="anti")
    if missing.height:
        raise ZonePopulationError(
            f"standard districts not in the ACS file: {missing.rows()}"
        )
    manifest.add_note(
        "acs_districts",
        {
            "standard_districts": out.height,
            "not_standard": sorted(
                acs.join(sdu, on="district_census_id", how="anti")[
                    "district_census_id"
                ].to_list()
            ),
            "note": (
                "ACS school districts kept (mapped to district_code through the "
                "districts dimension's standard districts) and those without a "
                "standard district (00003 Fort Stewart DoDEA, 99999 Remainder "
                "of Georgia), which no zone uses."
            ),
        },
    )
    return out.drop("district_census_id")


def load_land(bg_ids: pl.Series) -> pl.DataFrame:
    """Each block group's 2020 land area (square miles) from the dimension;
    every crosswalk block group must be there."""
    dim = pl.read_parquet(
        BLOCK_GROUPS_DIM, columns=["block_group_geoid", "land_area_sq_mi"]
    )
    missing = set(bg_ids) - set(dim["block_group_geoid"])
    if missing:
        raise ZonePopulationError(
            f"{len(missing)} crosswalk block groups not in the dimension"
        )
    return dim.rename({"land_area_sq_mi": "bg_land_sq_mi"})


# =============================================================================
# Zone weights and the block-group roll-up
# =============================================================================
def population_shares(crosswalk: pl.DataFrame) -> pl.DataFrame:
    """Per crosswalk row, the block group's share placed in the zone: its
    2020 population share (0 where the block group had no 2020 people)."""
    return crosswalk.select(
        *ZONE_KEY,
        "grade_level",
        "block_group_geoid",
        pl.when(pl.col("num_block_group_population") > 0)
        .then(pl.col("pct_of_block_group_population"))
        .otherwise(0.0)
        .alias("share"),
    )


def land_shares(crosswalk: pl.DataFrame) -> pl.DataFrame:
    """Per crosswalk row, the share of the block group's 2020 land in the
    zone (NULL for a water-only block group, which has no land: 0)."""
    return crosswalk.select(
        *ZONE_KEY,
        "grade_level",
        "block_group_geoid",
        pl.col("pct_of_block_group_area").fill_null(0.0).alias("share"),
    )


def weight_basis(crosswalk: pl.DataFrame, bgs: pl.DataFrame) -> dict:
    """ACS people in the crosswalk's block groups by whether the block group
    had 2020 people (its zone shares rest on them); hard-fails if any ACS
    people are in one without (they would be lost)."""
    per_bg = (
        crosswalk.select(
            "block_group_geoid",
            (pl.col("num_block_group_population") > 0).alias("has_census_population"),
        )
        .unique()
        .join(bgs.select("block_group_geoid", _est("all")), on="block_group_geoid")
    )
    lost = per_bg.filter(~pl.col("has_census_population") & (pl.col(_est("all")) > 0))
    if lost.height:
        raise ZonePopulationError(
            f"ACS people with no {CENSUS_YEAR} weight: {lost.rows()}"
        )
    table = (
        per_bg.group_by("has_census_population")
        .agg(
            pl.len().alias("block_groups"),
            pl.col(_est("all")).sum().cast(pl.Int64).alias("acs_population"),
        )
        .sort("has_census_population")
    )
    return {
        ("population" if r.pop("has_census_population") else "none"): r
        for r in table.to_dicts()
    }


def grade_variation(crosswalk: pl.DataFrame, land: pl.DataFrame) -> pl.DataFrame:
    """The shared per-zone grade count and ``zone_differs_by_grade`` (the
    zone's block groups or their 2020 population differ between grades),
    also true where the zone's land differs between grades by at least
    ``LAND_GRADE_DIFF_SQ_MI``: a block with no people can sit in the zone at
    some grades only, which leaves the population sets equal."""
    per_grade = (
        land_shares(crosswalk)
        .join(land, on="block_group_geoid")
        .sort([*ZONE_KEY, "grade_level", "block_group_geoid"])
        .group_by([*ZONE_KEY, "grade_level"], maintain_order=True)
        .agg((pl.col("share") * pl.col("bg_land_sq_mi")).sum().alias("_land"))
    )
    land_differs = per_grade.group_by(ZONE_KEY).agg(
        (pl.col("_land").max() - pl.col("_land").min() >= LAND_GRADE_DIFF_SQ_MI).alias(
            "_land_differs"
        )
    )
    return (
        rollup.grade_variation(crosswalk)
        .join(land_differs, on=ZONE_KEY)
        .with_columns(
            (pl.col("zone_differs_by_grade") | pl.col("_land_differs")).alias(
                "zone_differs_by_grade"
            )
        )
        .drop("_land_differs")
    )


def zone_rollup(
    crosswalk: pl.DataFrame, bgs: pl.DataFrame, land: pl.DataFrame
) -> pl.DataFrame:
    """One row per zone: the block-group roll-up of both brackets' population
    and variance (MOE^2 units), the zone's land area (square miles, before
    rounding) and ``zone_differs_by_grade``."""
    variation = grade_variation(crosswalk, land)
    w_pop = rollup.zone_weights(population_shares(crosswalk), variation)
    w_land = rollup.zone_weights(land_shares(crosswalk), variation).select(
        *ZONE_KEY, "block_group_geoid", pl.col("weight").alias("land_weight")
    )
    weights = w_pop.join(w_land, on=[*ZONE_KEY, "block_group_geoid"])
    if weights.height != w_pop.height:
        raise ZonePopulationError("population and land weights cover different rows")
    missing = weights.join(bgs, on="block_group_geoid", how="anti")
    if missing.height:
        raise ZonePopulationError(
            f"{missing.height} crosswalk block groups not in bronze"
        )
    j = (
        weights.join(bgs, on="block_group_geoid")
        .join(land, on="block_group_geoid")
        .sort([*ZONE_KEY, "block_group_geoid"])
    )
    starts = rollup.group_starts(j.select(ZONE_KEY))
    w = j["weight"].to_numpy()
    out = j.select(*ZONE_KEY, "zone_differs_by_grade")[starts]
    cols = []
    for b in AGE_BRACKETS:
        est = j[_est(b)].to_numpy()
        cols.append(pl.Series(_est(b), rollup.weighted_sum(est, w, starts)))
        cols.append(
            pl.Series(
                f"pop_{b}_var",
                rollup.weighted_var(est, j[_moe(b)].to_numpy(), w, starts),
            )
        )
    land_sq_mi = rollup.weighted_sum(
        j["bg_land_sq_mi"].to_numpy(), j["land_weight"].to_numpy(), starts
    )
    return out.with_columns(*cols, pl.Series("land_sq_mi", land_sq_mi))


def level_overcount(crosswalk: pl.DataFrame) -> pl.DataFrame:
    """Per (district_code, zone_level): ``pct_level_overcounted``, the share
    of the level's zones' summed 2020 population counted more than once
    (``_zone_rollup.level_overcount`` over the population shares the
    roll-up weights by, block groups weighted by their 2020 people)."""
    return rollup.level_overcount(
        crosswalk,
        population_shares(crosswalk),
        "num_block_group_population",
        OVERCOUNT_COLUMN,
    )


def grade_population(crosswalk: pl.DataFrame, bgs: pl.DataFrame) -> pl.DataFrame:
    """Per school zone and grade: the block-group roll-up of the ``all``
    population at that grade alone (no averaging over grades), and the
    zone's 2020 population at the grade."""
    return (
        population_shares(crosswalk)
        .join(
            crosswalk.select(
                *ZONE_KEY, "grade_level", "block_group_geoid", "num_population"
            ),
            on=[*ZONE_KEY, "grade_level", "block_group_geoid"],
        )
        .join(bgs.select("block_group_geoid", _est("all")), on="block_group_geoid")
        .sort([*ZONE_KEY, "grade_level", "block_group_geoid"])
        .group_by([*ZONE_KEY, "grade_level"], maintain_order=True)
        .agg(
            (pl.col("share") * pl.col(_est("all"))).sum().alias("rollup_at_grade"),
            pl.col("num_population").sum().alias("census_pop_at_grade"),
        )
    )


# =============================================================================
# Whole-district and whole-county zones
# =============================================================================
def whole_area_check(whole: pl.DataFrame) -> dict:
    """Per age bracket, the block-group roll-up of each whole-district and
    whole-county zone (``pop_*``) against the published figure it serves
    (``_pub_pop_*``): relative-error summary and the largest all-ages gaps."""
    check: dict = {}
    if not whole.height:
        return check
    for b in AGE_BRACKETS:
        rel = (
            ((whole[_est(b)] - whole[f"_pub_{_est(b)}"]) / whole[f"_pub_{_est(b)}"])
            .drop_nulls()
            .to_numpy()
        )
        check[b] = {
            "zones": int(len(rel)),
            "mean_relative_error": round(float(rel.mean()), 4),
            "median_abs_relative_error": round(float(np.median(np.abs(rel))), 4),
            "p90_abs_relative_error": round(float(np.quantile(np.abs(rel), 0.9)), 4),
            "max_abs_relative_error": round(float(np.abs(rel).max()), 4),
        }
    pub = pl.col(f"_pub_{_est('all')}")
    worst = (
        whole.with_columns(((pl.col(_est("all")) - pub) / pub).alias("rel"))
        .with_columns(pl.col("rel").abs().alias("_abs"))
        .sort(["_abs", *ZONE_KEY], descending=[True, False, False, False])
        .head(5)
    )
    check["largest_all_gaps"] = [
        {
            "zone": "/".join(r[c] for c in ZONE_KEY),
            "estimate_source": r["estimate_source"],
            "rollup": round(r[_est("all")]),
            "published": round(r[f"_pub_{_est('all')}"]),
            "relative_error": round(r["rel"], 4),
        }
        for r in worst.iter_rows(named=True)
    ]
    check["note"] = (
        "The block-group roll-up of each whole-district/county zone (not "
        "served) vs the published district/county figures it serves "
        "instead: an outside check on the block-group method. Report only."
    )
    return check


def area_estimates(
    est: pl.DataFrame,
    sources: pl.DataFrame,
    districts: pl.DataFrame,
    counties: pl.DataFrame,
) -> tuple[pl.DataFrame, dict]:
    """``est`` (the block-group roll-up of every zone) with each
    whole-district and whole-county zone's population replaced by its
    district's or county's published figures (variance from the published
    margin; NULL where the Census controls the total), plus
    ``estimate_source``; and the comparison of the two for those zones
    (``whole_area_check``)."""
    figures = [c for b in AGE_BRACKETS for c in (_est(b), _moe(b))]
    published = pl.concat(
        [
            districts.select(
                pl.col("district_code").alias("area_key"), *figures
            ).with_columns(pl.lit("school_district").alias("estimate_source")),
            counties.select(
                pl.col("county_fips").alias("area_key"), *figures
            ).with_columns(pl.lit("county").alias("estimate_source")),
        ]
    )
    used = sources.filter(pl.col("estimate_source") != "block_groups").join(
        published, on=["estimate_source", "area_key"], how="left"
    )
    if (
        used.select(pl.any_horizontal(pl.col(_est(b)).is_null() for b in AGE_BRACKETS))
        .to_series()
        .any()
    ):
        raise ZonePopulationError(
            "a whole-district/county zone has no published figure"
        )
    joined = est.join(
        used.select(
            *ZONE_KEY,
            "estimate_source",
            "area_key",
            *[pl.col(c).alias(f"_pub_{c}") for c in figures],
        ),
        on=ZONE_KEY,
        how="left",
    )
    area = pl.col("estimate_source").is_not_null()

    check = whole_area_check(joined.filter(area))

    out = joined.with_columns(
        pl.col("estimate_source").fill_null("block_groups"),
        *[
            pl.when(area)
            .then(pl.col(f"_pub_{_est(b)}"))
            .otherwise(pl.col(_est(b)))
            .alias(_est(b))
            for b in AGE_BRACKETS
        ],
        *[
            pl.when(area)
            .then(pl.col(f"_pub_{_moe(b)}") ** 2)
            .otherwise(pl.col(f"pop_{b}_var"))
            .alias(f"pop_{b}_var")
            for b in AGE_BRACKETS
        ],
    ).drop([c for c in joined.columns if c.startswith("_pub_")])
    return out, check


# =============================================================================
# Served rows
# =============================================================================
def to_long(est: pl.DataFrame, year: int) -> pl.DataFrame:
    """One row per zone and age bracket: population and margin rounded to
    whole persons (half to even), land area to 0.001 square mile, density
    from the served values, before withholding."""
    land = pl.col("land_sq_mi").round(LAND_DECIMALS)
    frames = []
    for b in AGE_BRACKETS:
        frames.append(
            est.select(
                pl.lit(year, dtype=pl.Int32).alias("year"),
                *ZONE_KEY,
                pl.lit(b).alias("age_bracket"),
                pl.col(_est(b)).round(0).cast(pl.Int64).alias("num_population"),
                pl.col(f"pop_{b}_var")
                .sqrt()
                .round(0)
                .cast(pl.Int64)
                .alias("num_population_moe"),
                land.alias("land_area_sq_mi"),
                "pct_level_overcounted",
                "estimate_source",
                "zone_differs_by_grade",
            )
        )
    long = pl.concat(frames).sort([*ZONE_KEY, "age_bracket"])
    return long.with_columns(
        (pl.col("num_population") / pl.col("land_area_sq_mi"))
        .round(DENSITY_DECIMALS)
        .alias("population_per_sq_mi"),
        (pl.col("num_population_moe") / pl.col("land_area_sq_mi"))
        .round(DENSITY_DECIMALS)
        .alias("population_per_sq_mi_moe"),
        pl.lit("school").alias("detail_level"),
    )


def withhold_uncertain(long: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    """NULL a population (with its margin, density and density margin) whose
    served margin exceeds it; list the zones by age bracket for the
    manifest. Land area is never withheld."""
    hit = pl.col("num_population_moe") > pl.col("num_population")
    withheld = {
        b: [
            "/".join(r)
            for r in long.filter(hit & (pl.col("age_bracket") == b))
            .select(ZONE_KEY)
            .sort(ZONE_KEY)
            .rows()
        ]
        for b in AGE_BRACKETS
    }
    out = long.with_columns(
        pl.when(hit).then(None).otherwise(pl.col(c)).alias(c)
        for c in (
            "num_population",
            "num_population_moe",
            "population_per_sq_mi",
            "population_per_sq_mi_moe",
        )
    )
    return out, {
        "counts": {b: len(z) for b, z in withheld.items()},
        "zones": withheld,
        "note": (
            "Zones whose population was withheld (NULL, with its margin, "
            "density and density margin) because its 90% margin of error "
            "exceeded the estimate, by age_bracket."
        ),
    }


# =============================================================================
# Run checks
# =============================================================================
def district_grade_gaps(
    crosswalk: pl.DataFrame,
    bgs: pl.DataFrame,
    sources: pl.DataFrame,
    served: pl.DataFrame,
    districts: pl.DataFrame,
    universe: pl.DataFrame,
) -> pl.DataFrame:
    """Per district and grade (see ``district_totals``): the zones' served
    all-ages population, their 2020 coverage, the published total, ``gap``,
    ``raw_gap`` and ``kind`` (tested, whole_area or extension), sorted by
    |gap| descending (ties by district and grade)."""
    per_grade = (
        grade_population(crosswalk, bgs)
        .join(sources.select(*ZONE_KEY, "estimate_source"), on=ZONE_KEY)
        .join(
            served.filter(pl.col("age_bracket") == "all").select(
                *ZONE_KEY, pl.col("num_population").alias("_served")
            ),
            on=ZONE_KEY,
        )
    )
    # A whole-area zone is the district's only zone at its grades and serves
    # the published figure at each; the others serve their roll-up, here at
    # the grade itself (a split-grade school's row averages over its grades).
    per_grade = per_grade.with_columns(
        pl.when(pl.col("estimate_source") == "block_groups")
        .then(pl.col("rollup_at_grade"))
        .otherwise(pl.col("_served").cast(pl.Float64))
        .alias("value")
    )
    # Reported by the grade's default level band (a district can teach one
    # grade at two levels, as Savannah's grade 6 in K-6 and 6-8 schools).
    band = pl.DataFrame(
        {"grade_level": list(GRADES)},
    ).with_columns(
        pl.col("grade_level")
        .replace_strict(
            {g: level_of_grade(g) or LEVELS[0] for g in GRADES},
            return_dtype=pl.Utf8,
        )
        .alias("zone_level")
    )
    by_grade = (
        per_grade.group_by("district_code", "grade_level")
        .agg(
            pl.col("value").sum().alias("zones_population"),
            pl.col("census_pop_at_grade").sum().alias("census_covered"),
            (pl.col("estimate_source") == "block_groups").any().alias("rolled"),
        )
        .join(band, on="grade_level")
        .join(universe, on=["district_code", "grade_level"], how="left")
        .join(
            districts.select(
                "district_code", pl.col(_est("all")).alias("published_total")
            ),
            on="district_code",
            how="left",
        )
    )
    if (
        by_grade.select(
            pl.col("universe_pop").is_null() | pl.col("published_total").is_null()
        )
        .to_series()
        .any()
    ):
        raise ZonePopulationError(
            "a zoned district lacks its universe or published total"
        )
    by_grade = by_grade.with_columns(
        (pl.col("census_covered") / pl.col("universe_pop")).alias(COVERAGE),
        (pl.col("zones_population") / pl.col("published_total") - 1).alias("raw_gap"),
    ).with_columns(
        (
            pl.col("zones_population") / (pl.col("published_total") * pl.col(COVERAGE))
            - 1
        ).alias("gap")
    )
    by_grade = by_grade.with_columns(
        pl.when(pl.col("extension"))
        .then(pl.lit("extension"))
        .when(pl.col("rolled"))
        .then(pl.lit("tested"))
        .otherwise(pl.lit("whole_area"))
        .alias("kind"),
        pl.col("gap").abs().alias("_abs"),
    ).sort(["_abs", "district_code", "grade_level"], descending=[True, False, False])
    return by_grade


def district_totals(
    crosswalk: pl.DataFrame,
    bgs: pl.DataFrame,
    sources: pl.DataFrame,
    served: pl.DataFrame,
    districts: pl.DataFrame,
    universe: pl.DataFrame,
) -> dict:
    """Per district and grade: the zones' served ``all`` population (the
    roll-up at that grade for block-group zones, the published figure for
    whole-area zones) against the district's published total, scaled by the
    zones' 2020 coverage of the district at the grade (covered people over
    the district's block universe). Tested: every grade with a block-group
    zone. Reported, not tested: grades an extension beyond the unified
    outline serves (the ACS district excludes the extension's people), and
    grades whose only zone is a whole-area zone (it serves the published
    total, so its gap is just 1 / coverage - 1). Hard-fails when any tested
    grade's gap exceeds ``DISTRICT_TOTAL_MAX_GAP``."""
    by_grade = district_grade_gaps(crosswalk, bgs, sources, served, districts, universe)
    worst = (
        by_grade.group_by("district_code", "zone_level", maintain_order=True)
        .first()
        .sort("district_code", "zone_level")
    )
    tested = by_grade.filter(pl.col("kind") == "tested")
    tested_worst = tested.group_by(
        "district_code", "zone_level", maintain_order=True
    ).first()
    failing = tested.filter(pl.col("_abs") > DISTRICT_TOTAL_MAX_GAP)
    gaps = tested_worst["_abs"].to_numpy()
    raw = tested_worst["raw_gap"].to_numpy()
    whole = by_grade.filter(pl.col("kind") == "whole_area")
    result = {
        "district_levels": worst.height,
        "tested_district_levels": tested_worst.height,
        "tested_districts": tested["district_code"].n_unique(),
        "tested_grades": tested.height,
        **_spread("tested_gap", gaps, abs_values=True),
        **_spread("tested_raw_gap", raw),
        "max_gap_allowed": DISTRICT_TOTAL_MAX_GAP,
        "largest_gaps": [
            _gap_row(r) for r in tested_worst.head(10).iter_rows(named=True)
        ],
        "whole_area_grades": {
            "grades": whole.height,
            "districts": whole["district_code"].n_unique(),
            "gap_max_abs": round(float(whole["_abs"].max() or 0), 4),
        },
        "extension_grades_not_tested": [
            _gap_row(r)
            for r in by_grade.filter(pl.col("kind") == "extension")
            .group_by("district_code", "zone_level", maintain_order=True)
            .first()
            .sort("district_code", "zone_level")
            .iter_rows(named=True)
        ],
        "by_district_level": {
            f"{r['district_code']}/{r['zone_level']}": [
                round(r["gap"], 4),
                round(r["raw_gap"], 4),
                round(r[COVERAGE], 4),
            ]
            for r in worst.iter_rows(named=True)
        },
        "note": (
            "Per district and grade: the zones' served all-ages population "
            "(block-group zones at the grade itself; whole-area zones their "
            "published figure) over the district's published B01001 total. "
            "raw_gap = zones/published - 1 (includes areas no zone covers); "
            f"gap scales the published total by {COVERAGE}, the share of "
            f"the district's {CENSUS_YEAR} population (its block universe at the "
            "grade) the zones hold, so gap measures the estimate, not coverage. "
            "by_district_level lists each district and level's worst grade as "
            f"[gap, raw_gap, {COVERAGE}]. Tested: grades with a block-group "
            "zone (the tested_* figures are each district and level's worst "
            "tested grade). Not tested: grades served by an extension beyond "
            "the unified outline (Fort Benning, Fort Stewart; the ACS district "
            "excludes the extension's people), and grades whose only zone is a "
            "whole-area zone (it serves the published total itself). "
            f"Fails when a tested grade's |gap| exceeds {DISTRICT_TOTAL_MAX_GAP}."
        ),
    }
    if failing.height:
        raise ZonePopulationError(
            "zone populations far from their district's published total: "
            f"{failing.head(5).rows()}"
        )
    return result


def _spread(name: str, values: np.ndarray, *, abs_values: bool = False) -> dict:
    """Median, p90 and max (or median and min) of ``values``; NULLs when
    there are none."""
    if not len(values):
        return {f"{name}_median": None}
    if abs_values:
        return {
            f"{name}_median_abs": round(float(np.median(values)), 4),
            f"{name}_p90_abs": round(float(np.quantile(values, 0.9)), 4),
            f"{name}_max_abs": round(float(values.max()), 4),
        }
    return {
        f"{name}_median": round(float(np.median(values)), 4),
        f"{name}_min": round(float(values.min()), 4),
    }


def _gap_row(r: dict) -> dict:
    return {
        "district_level": f"{r['district_code']}/{r['zone_level']}",
        "grade": r["grade_level"],
        "gap": round(r["gap"], 4),
        "raw_gap": round(r["raw_gap"], 4),
        COVERAGE: round(r[COVERAGE], 4),
        "zones_population": round(r["zones_population"]),
        "published_total": round(r["published_total"]),
    }


def land_vs_polygon(crosswalk: pl.DataFrame, served: pl.DataFrame, year: int) -> dict:
    """Each zone's land area against its polygon area: at every grade the
    crosswalk places the zone, the summed ``area_sq_mi`` of the school's zone
    rows serving that grade (the union's area at most), maximised over the
    grades. Hard-fails where land exceeds that by more than
    ``POLYGON_REL_TOL`` plus ``POLYGON_ABS_TOL_SQ_MI``."""
    path = ZONES_DIR / f"year={year}" / "zones.parquet"
    polygons = pl.read_parquet(
        path,
        columns=[
            "district_code",
            "school_code",
            "grade_low",
            "grade_high",
            "area_sq_mi",
        ],
    )
    # Each zone row serves its grade band: pair it with every grade in it.
    index = {g: i for i, g in enumerate(GRADES)}
    grades = pl.DataFrame({"grade_level": list(GRADES), "_i": range(len(GRADES))})
    by_grade = (
        polygons.with_columns(
            pl.col("grade_low")
            .replace_strict(index, return_dtype=pl.Int64)
            .alias("_lo"),
            pl.col("grade_high")
            .replace_strict(index, return_dtype=pl.Int64)
            .alias("_hi"),
        )
        .join(grades, how="cross")
        .filter(pl.col("_i").is_between(pl.col("_lo"), pl.col("_hi")))
        .group_by("district_code", "school_code", "grade_level")
        .agg(pl.col("area_sq_mi").sum().alias("polygon_sq_mi"))
    )
    zone_grades = crosswalk.select(*ZONE_KEY, "grade_level").unique()
    bound = (
        zone_grades.join(
            by_grade, on=["district_code", "school_code", "grade_level"], how="left"
        )
        .group_by(ZONE_KEY)
        .agg(pl.col("polygon_sq_mi").max())
    )
    cmp = (
        served.filter(pl.col("age_bracket") == "all")
        .select(*ZONE_KEY, "land_area_sq_mi")
        .join(bound, on=ZONE_KEY, how="left")
    )
    if cmp["polygon_sq_mi"].null_count():
        raise ZonePopulationError("a zone has no polygon in school_attendance_zones")
    cmp = cmp.with_columns(
        (pl.col("land_area_sq_mi") / pl.col("polygon_sq_mi")).alias("ratio")
    )
    over = cmp.filter(
        pl.col("land_area_sq_mi")
        > pl.col("polygon_sq_mi") * (1 + POLYGON_REL_TOL) + POLYGON_ABS_TOL_SQ_MI
    )
    ratio = cmp["ratio"].to_numpy()
    result = {
        "zones": cmp.height,
        "ratio_median": round(float(np.median(ratio)), 4),
        "ratio_p05_p95": [round(float(q), 4) for q in np.quantile(ratio, [0.05, 0.95])],
        "ratio_max": round(float(ratio.max()), 4),
        "zones_land_over_polygon": int((ratio > 1).sum()),
        "largest_ratios": [
            {
                "zone": "/".join(r[c] for c in ZONE_KEY),
                "land_area_sq_mi": r["land_area_sq_mi"],
                "polygon_sq_mi": round(r["polygon_sq_mi"], 3),
                "ratio": round(r["ratio"], 4),
            }
            for r in cmp.sort("ratio", descending=True).head(5).iter_rows(named=True)
        ],
        "tolerance": {"relative": POLYGON_REL_TOL, "sq_mi": POLYGON_ABS_TOL_SQ_MI},
        "note": (
            "land_area_sq_mi over the zone polygon's area_sq_mi (land and "
            "water; for a zone of several rows, the largest summed area over "
            f"the grades it serves). The land comes from whole {CENSUS_YEAR} blocks "
            "(split by area only where two zones each cover more than 1%), so "
            "it can pass the drawn line slightly. Fails beyond the tolerance."
        ),
    }
    if over.height:
        raise ZonePopulationError(
            f"zone land area above its polygon's area: {over.head(5).rows()}"
        )
    return result


def census_age_check(districts: pl.DataFrame) -> dict:
    """The published district figures this topic serves against
    ``census/population_by_age`` gold for the same vintage (report only)."""
    path = CENSUS_AGE_GOLD / "districts.parquet"
    if not path.exists():
        return {"skipped": f"{path} not found"}
    gold = (
        pl.read_parquet(
            path, columns=["district_code", "age_bracket", "population_count"]
        )
        .filter(pl.col("age_bracket").is_in(list(AGE_BRACKETS)))
        .pivot(on="age_bracket", index="district_code", values="population_count")
    )
    cmp = districts.select("district_code", *[_est(b) for b in AGE_BRACKETS]).join(
        gold, on="district_code", how="full", coalesce=True
    )
    result: dict = {
        "districts_here": districts.height,
        "districts_in_gold": gold.height,
    }
    for b in AGE_BRACKETS:
        diff = (cmp[_est(b)] - cmp[b]).abs()
        result[b] = {
            "compared": int(diff.drop_nulls().len()),
            "unmatched": int(diff.null_count()),
            "differing": int((diff.drop_nulls() > 0).sum()),
            "max_abs_difference": float(diff.max() or 0),
        }
    result["note"] = (
        "Published B01001 district figures (all; 5-17 summed from the six "
        f"cells) vs census/population_by_age gold for {ACS_END_YEAR} "
        "(population_count). Report only."
    )
    return result


# =============================================================================
# Contract
# =============================================================================
QUALITY_CHECKS: list[dict] = [
    {
        "name": "age_5_17_within_all",
        "description": (
            "A zone's 5_17 population never exceeds its all-ages population."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, district_code, school_code, "
            "zone_level, MAX(CASE WHEN age_bracket = 'all' THEN num_population "
            "END) AS total, MAX(CASE WHEN age_bracket = '5_17' THEN "
            "num_population END) AS school_age FROM {object} GROUP BY year, "
            "district_code, school_code, zone_level) WHERE total IS NOT NULL "
            "AND school_age IS NOT NULL AND school_age > total"
        ),
        "mustBe": 0,
    },
    {
        "name": "density_is_population_over_land",
        "description": (
            "population_per_sq_mi equals num_population / land_area_sq_mi "
            "and its margin num_population_moe / land_area_sq_mi, to the "
            "served 0.1 rounding; each is NULL exactly when its numerator is."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            "((population_per_sq_mi IS NULL) <> (num_population IS NULL)) OR "
            "((population_per_sq_mi_moe IS NULL) <> (num_population_moe IS "
            "NULL)) OR ABS(population_per_sq_mi - num_population / "
            "land_area_sq_mi) > 0.050001 OR ABS(population_per_sq_mi_moe - "
            "num_population_moe / land_area_sq_mi) > 0.050001"
        ),
        "mustBe": 0,
    },
    {
        "name": "land_area_positive",
        "description": "Every zone has land: land_area_sq_mi is present and > 0.",
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE land_area_sq_mi IS NULL OR "
            "land_area_sq_mi <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_row_per_age_bracket",
        "description": ("Every zone has exactly one all row and one 5_17 row."),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, district_code, school_code, "
            "zone_level FROM {object} GROUP BY year, district_code, "
            "school_code, zone_level HAVING COUNT(*) FILTER (WHERE "
            "age_bracket = 'all') <> 1 OR COUNT(*) FILTER (WHERE age_bracket "
            "= '5_17') <> 1)"
        ),
        "mustBe": 0,
    },
    {
        "name": "zone_attributes_equal_across_brackets",
        "description": (
            "land_area_sq_mi, estimate_source and zone_differs_by_grade are "
            "the same on a zone's two rows."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, district_code, school_code, "
            "zone_level FROM {object} GROUP BY year, district_code, "
            "school_code, zone_level HAVING COUNT(DISTINCT land_area_sq_mi) > 1 "
            "OR COUNT(DISTINCT estimate_source) > 1 OR COUNT(DISTINCT "
            "zone_differs_by_grade) > 1)"
        ),
        "mustBe": 0,
    },
    rollup.overcount_check(OVERCOUNT_COLUMN, "zone and age_bracket row"),
    {
        "name": "served_estimates_exceed_margins",
        "description": (
            "No served population has a margin of error larger than itself "
            "(those are withheld as too uncertain)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_population_moe > num_population"
        ),
        "mustBe": 0,
    },
    {
        "name": "margins_follow_estimates",
        "description": (
            "A NULL population never carries a margin; a margin is missing "
            "on a served population only for a controlled published total "
            "(an all-ages row of a whole-district or whole-county zone)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE (num_population IS NULL AND "
            "num_population_moe IS NOT NULL) OR (num_population IS NOT NULL "
            "AND num_population_moe IS NULL AND (estimate_source = "
            "'block_groups' OR age_bracket <> 'all'))"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_figures_whole",
        "description": (
            "Published figures are served whole: every zone taking its "
            "district's (or county's) figures carries the same population, "
            "per age bracket, as the district's other such zones."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT district_code FROM {object} WHERE "
            "estimate_source <> 'block_groups' GROUP BY estimate_source, "
            "district_code, age_bracket HAVING COUNT(DISTINCT num_population) "
            "> 1 OR COUNT(DISTINCT num_population_moe) > 1)"
        ),
        "mustBe": 0,
    },
]


def _count(n: int, noun: str) -> str:
    return f"{n or 'no'} {noun}{'' if n == 1 else 's'}"


def limitations(facts: dict) -> str:
    """The contract's limitations, with this run's figures (``facts``) so the
    prose cannot go stale on a refresh."""
    return (
        "Describes the people living in each zone, not the students enrolled "
        "at its school: a zone is the default assignment, and students can "
        "attend elsewhere by transfer or at charter, magnet and other choice "
        "schools. "
        "Block-group zones assume the people of each census block group are "
        f"spread inside it as they were in the {CENSUS_YEAR} census: each block "
        "group's ACS population is placed in the zone in proportion to the share of "
        f"its {CENSUS_YEAR} population living there, so a zone holding part of a block "
        "group gets that share of its people, whatever has been built since. "
        "A zone that is its whole school district, or its whole county, "
        "carries the Census's own published figures for it instead "
        "(estimate_source); the district figures are for the district's "
        "boundary in the ACS release. Population is the ACS "
        f"{ACS_SPAN} 5-year estimate, an average over those "
        "five years, not a count at one date, while the zones are those in "
        f"effect for the {facts['school_year']} school year; a later school "
        "year will pair its zones with the newest ACS release, and "
        "consecutive releases share most of their sample, so a difference "
        "between years is not annual change. Margins of error (90%) of "
        "block-group zones use the Census approximation formulas and do not "
        "include the error of placing block-group people in zones; the "
        "Census publishes no margin for a controlled district or county "
        "total, so those all-ages rows have none "
        f"({_count(facts['controlled'], 'zone')}). Density's margin treats "
        f"land area as exact. Land area is the {CENSUS_YEAR} census land (no water) of "
        "the zone's blocks, the same method for every zone. A population "
        "whose margin of error exceeds the estimate is withheld (NULL, with "
        "its margin and density: "
        f"{_count(facts['withheld_all'], 'row')} for all ages and "
        f"{_count(facts['withheld_5_17'], 'row')} for ages 5-17); others "
        f"remain very uncertain ({_count(facts['uncertain_all'], 'row')} for "
        f"all ages and {_count(facts['uncertain_5_17'], 'row')} for ages 5-17 "
        "with a margin over half the estimate): read every figure with its "
        "margin. Coverage is "
        "the crosswalk's: districts whose zones were collected; a zone's "
        "gaps and stale boundaries carry through (see the "
        "school_attendance_zones topic). A row averages the zone over its "
        "grades where the zone differs by grade (zone_differs_by_grade). "
        "Zones are not enrollment: the 5-17 population is the zone's "
        "school-age residents, in public, private or home school or none, "
        "not the school's students."
    )


def contract_facts(served: pl.DataFrame, withheld: dict, year: int) -> dict:
    """The figures ``limitations`` quotes: this run's counts."""

    def uncertain(bracket: str) -> int:
        return served.filter(
            (pl.col("age_bracket") == bracket)
            & (pl.col("num_population_moe") > 0.5 * pl.col("num_population"))
        ).height

    return {
        "school_year": school_year(year),
        "withheld_all": withheld["counts"]["all"],
        "withheld_5_17": withheld["counts"]["5_17"],
        "uncertain_all": uncertain("all"),
        "uncertain_5_17": uncertain("5_17"),
        "controlled": served.filter(
            pl.col("num_population").is_not_null()
            & pl.col("num_population_moe").is_null()
        ).height,
    }


USAGE = (
    "Two rows per school zone, one per age_bracket: all (every resident) and "
    "5_17 (residents aged 5 to 17); pin age_bracket, since all includes 5_17. "
    "A school with zones at two levels (a K-8 school's elementary and middle "
    "zones) has rows for each, so pin zone_level too. Population density "
    "across several zones: SUM(num_population) / SUM(land_area_sq_mi) over "
    "zones at one zone_level and one age_bracket whose pct_level_overcounted "
    "is 0 (the district's zones at that level do not share homes); never "
    "average population_per_sq_mi across zones, which weights a 1-square-mile "
    "zone like a 300-square-mile one. num_population and land_area_sq_mi "
    "never add across zone_level (each level's zones cover the same homes "
    "again), across age_bracket, or across the zones of a level whose "
    "pct_level_overcounted is above 0: schools that split the level's grades "
    "(a K-2 primary and a 3-5 elementary, a 9th-grade campus and a 10-12 high "
    "school) hold the same homes, and the share says how much of the summed "
    "population is counted more than once. A zone that is its whole "
    "school district carries the district's published figures, the same on "
    "every such row of the district (estimate_source school_district); one "
    "that is its whole county but not its district carries the county's "
    "(county). Compare two zones only when their margins of error do not "
    "overlap."
)


def emit_contract(year: int, facts: dict) -> Path:
    zone_school_year = school_year(year)
    return write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        # 1.1.0 (2026-10-08): added pct_level_overcounted.
        version="1.1.0",
        title="School Zone Population",
        summary=(
            "How many people, and how many 5-17-year-olds, live in each "
            "Georgia public school's attendance zone, with density and land area."
        ),
        description=(
            "Population of each Georgia public school's attendance zone, all "
            "ages and ages 5-17: estimated residents (the key metric) and "
            "residents per square mile of land, each with a 90 percent margin "
            "of error, and the zone's land area, from the American Community "
            f"Survey {ACS_SPAN} 5-year estimates (table B01001, sex by age). A "
            "zone that is its whole school district carries the Census's own "
            "figures for that district, and one that is its whole county the "
            "county's (estimate_source). Every other zone is built from "
            "block-group estimates placed in the zone by the "
            f"school_attendance_zone_block_groups crosswalk's {CENSUS_YEAR} population "
            f"shares. Land area is the zone's {CENSUS_YEAR} census land, built the "
            "same way for every zone. Two rows per school and zone level, one per "
            "age_bracket. year is the school year the zones are in effect for "
            f"({year} = {zone_school_year})."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": year,
                "description": (
                    "School year the zones are in effect for, as its ending "
                    f"calendar year ({year} = {zone_school_year}). The population is "
                    f"the ACS {ACS_SPAN} 5-year estimate."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "nullable": False,
                "example": "667",
                "description": "GOSA district code (FK to the districts dimension).",
            },
            {
                "name": "school_code",
                "type": "string",
                "nullable": False,
                "example": "0177",
                "description": (
                    "4-digit GOSA school code (composite FK to the schools "
                    "dimension with district_code): the zone's school."
                ),
            },
            {
                "name": "zone_level",
                "type": "string",
                "nullable": False,
                "validValues": list(LEVELS),
                "example": "elementary",
                "short_description": "Elementary, middle or high zone.",
                "description": (
                    "The level of the school's zone: elementary, middle or high, "
                    "as the crosswalk gives it. Most schools have one; a school "
                    "with zones at two or three levels (a K-8, a 6-12, a K-12 "
                    "school) has rows for each, and its zones can differ in "
                    "area. A school drawing a single grade at two levels is "
                    "counted at the lower one, as on the crosswalk."
                ),
            },
            {
                "name": "age_bracket",
                "type": "string",
                "nullable": False,
                "validValues": list(AGE_BRACKETS),
                "example": "5_17",
                "short_description": "All ages, or ages 5 to 17.",
                "description": (
                    "all: every resident (B01001_001, the total row); 5_17: "
                    "residents aged 5 to 17, the sum of the male and female "
                    "5 to 9, 10 to 14 and 15 to 17 cells. The same values as "
                    "the census population_by_age topic."
                ),
            },
            {
                "name": "num_population",
                "type": "int64",
                "unit": "count",
                "label": "Population",
                "key_metric": True,
                "example": 14820,
                "short_description": (
                    "Estimated residents of the zone in the age bracket."
                ),
                "null_meaning": (
                    "Withheld by this topic: the estimate's 90 percent margin "
                    "of error exceeds the estimate."
                ),
                "description": (
                    "Estimated residents of the zone in the age bracket (ACS "
                    "B01001): for a whole-district or whole-county zone, the "
                    "Census's published estimate for the district or county; "
                    "otherwise each block group's estimate times the share of "
                    f"its {CENSUS_YEAR} population living in the zone, added over the "
                    "zone's block groups and rounded to whole persons."
                ),
            },
            {
                "name": "num_population_moe",
                "type": "int64",
                "unit": "count",
                "label": "Population Moe",
                "null_meaning": (
                    "NULL when the population is NULL, or when it is a "
                    "district's or county's controlled total (all-ages rows of "
                    "whole-area zones only): the Census fixes those to its "
                    "population estimates and publishes no margin "
                    "(annotation -555555555)."
                ),
                "description": (
                    "90 percent margin of error of num_population: the "
                    "published margin for a whole district or county (for "
                    "5_17, the root sum of squares of the six cells' margins, "
                    "Census zero-estimate rule); otherwise the root sum of "
                    "squares of the block groups' weighted margins (Census "
                    "zero-cell rule). Never the headline metric."
                ),
            },
            {
                "name": "population_per_sq_mi",
                "type": "float64",
                "unit": "rate_per_area",
                "label": "Population per Square Mile",
                "example": 812.4,
                "null_meaning": "NULL exactly when num_population is NULL.",
                "description": (
                    "Residents in the age bracket per square mile of land: "
                    "num_population / land_area_sq_mi, to 0.1. Never average "
                    "it across zones: pool as SUM(num_population) / "
                    "SUM(land_area_sq_mi)."
                ),
            },
            {
                "name": "population_per_sq_mi_moe",
                "type": "float64",
                "unit": "rate_per_area",
                "label": "Population per Square Mile Moe",
                "null_meaning": "NULL exactly when num_population_moe is NULL.",
                "description": (
                    "90 percent margin of error of population_per_sq_mi: "
                    "num_population_moe / land_area_sq_mi, to 0.1 (land area "
                    "treated as exact). A margin under 0.05 shows as 0.0 (a "
                    "large zone whose published margin is small), not an "
                    "exact density."
                ),
            },
            {
                "name": "land_area_sq_mi",
                "type": "float64",
                "unit": "area",
                "label": "Land Area (Square Miles)",
                "nullable": False,
                "example": 23.415,
                "description": (
                    "The zone's land area in square miles, to 0.001: each "
                    f"{CENSUS_YEAR} block group's census land area times the share of "
                    "that land in the zone (the crosswalk's "
                    f"pct_of_block_group_area, from {CENSUS_YEAR} blocks), added over "
                    "the zone's block groups. Water is excluded. The same on "
                    "both age_bracket rows of a zone and never withheld."
                ),
            },
            {
                "name": "pct_level_overcounted",
                "type": "float64",
                "unit": "proportion",
                "label": "Share of the Level's Population Counted Twice",
                "nullable": False,
                "example": 0.0,
                "short_description": (
                    "Share of the district's zones at this level's summed "
                    "people counted more than once."
                ),
                "description": (
                    "Share of the summed population of all the district's "
                    "zones at this zone_level that the sum counts more than "
                    "once, to 0.0001: 0 where the level's zones do not share "
                    "homes (most levels, and every level with one zone). "
                    "Where a level's grades are split between schools (a K-2 "
                    "primary and a 3-5 elementary drawing the same homes), "
                    "each school's zone counts those homes again: two such "
                    "zones over the same area give 0.5. From the "
                    f"{CENSUS_YEAR} weights the roll-up uses: in each block "
                    "group, the people the level's zones hold together "
                    "(grade-averaged) beyond the most they hold at any one "
                    "grade, summed over block groups by their "
                    f"{CENSUS_YEAR} people; a home in one school's zone for "
                    "some grades and another's for the rest (a phased "
                    "rezoning) is held once and adds nothing. One value per "
                    "district and zone_level, on every zone and age_bracket "
                    "row of it. A pooled figure over the level's zones "
                    "(SUM(num_population), SUM(land_area_sq_mi), or the "
                    "pooled density) double-counts where it is above 0."
                ),
            },
            {
                "name": "estimate_source",
                "type": "string",
                "nullable": False,
                "validValues": list(SOURCES),
                "exclude_from_grain": True,
                "example": "block_groups",
                "short_description": "Where the row's population comes from.",
                "description": (
                    "school_district: the zone is its whole school district "
                    "(the district's only zone at every grade the school "
                    "serves at this level), so the row carries the Census's "
                    "own figures for the district; county: the zone is its "
                    "whole county but not a whole district (a zone adding an "
                    "area outside the district's unified outline, as a "
                    "military base's high school area), so the county's own "
                    "figures; block_groups: built from the zone's block "
                    "groups (every other zone). Land area is built from "
                    "block groups for every zone."
                ),
            },
            {
                "name": "zone_differs_by_grade",
                "type": "boolean",
                "nullable": False,
                "exclude_from_grain": True,
                "example": False,
                "description": (
                    "True when the school's zone at this level is not the same "
                    "area at every grade it serves (a phased-in rezoning, or a "
                    "neighbouring school serving only some grades): its block "
                    f"groups or their {CENSUS_YEAR} population differ between grades, "
                    "or its land does by at least 0.001 square mile. The row then "
                    "describes the zone averaged over those grades. False for "
                    "most zones."
                ),
            },
        ],
        # Names the table, not an "N-Year Estimates" product: MCP and Data
        # Talk read such a source as "year is the ACS period's end year"
        # (src/mcp/planning.py), and here year is the zones' school year.
        source=(
            "U.S. Census Bureau, American Community Survey table B01001 (sex "
            "by age) for school districts, counties and block groups (the "
            f"{ACS_SPAN} five-year release) and {CENSUS_YEAR} census land areas; "
            f"school attendance zones and their {CENSUS_YEAR} census block group "
            "crosswalk (this platform's school_attendance_zones and "
            f"school_attendance_zone_block_groups topics, weighted by {CENSUS_YEAR} "
            "Census P.L. 94-171 population)."
        ),
        source_url=f"https://data.census.gov/table/ACSDT5Y{ACS_END_YEAR}.B01001?g=040XX00US13$1500000",
        update_frequency="as zones change and each December (new ACS 5-year release)",
        year_range=(year, year),
        # A NULL population is withheld by this topic (margin over the
        # estimate); a NULL margin can also be a controlled published total.
        suppressed_to_null=True,
        limitations=limitations(facts),
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        default_detail="schools",
        year_meaning=(
            f"Year {year} is the {zone_school_year} school year these attendance zones "
            "are in effect for, not when the people were counted: the population "
            f"figures are the American Community Survey {ACS_SPAN} 5-year "
            "estimates."
        ),
        # Several zones' density is their people over their land (the USAGE
        # formula), which MCP aggregate and Data Talk compute from this.
        pooled_rates=[
            {
                "column": "population_per_sq_mi",
                "numerator": "num_population",
                "denominator": "land_area_sq_mi",
            }
        ],
        non_additive=[
            {
                "column": "zone_level",
                "reason": (
                    "Each level's zones cover the same homes again (a home is in "
                    "an elementary, a middle and a high school zone), so "
                    "population or land area summed across zone_level is "
                    "counted up to three times. Pin one level."
                ),
                "metrics": ["num_population", "num_population_moe", "land_area_sq_mi"],
            },
            {
                "column": "school_code",
                "reason": (
                    "Where a level's grades are split between schools (a K "
                    "primary, a 1-2 and a 3-4 school; a 9th-grade campus and a "
                    "10-12 high school), each school's zone holds the same homes, "
                    "so population or land area summed across schools can count "
                    "them two to four times."
                ),
                "metrics": ["num_population", "num_population_moe", "land_area_sq_mi"],
                # Only split-grade schools' zones overlap; the level's share
                # of people counted twice says where (0 = no overlap).
                "overlap_share": "pct_level_overcounted",
            },
            {
                "column": "age_bracket",
                "reason": (
                    "all includes the 5_17 residents, and land area repeats on "
                    "both rows of a zone, so population or land area summed "
                    "across age_bracket double-counts. Pin one bracket."
                ),
                "metrics": ["num_population", "num_population_moe", "land_area_sq_mi"],
            },
        ],
        search_aliases={
            "en": [
                "school-age children",
                "child population",
                "ages 5 to 17",
                "population density",
                "people per square mile",
                "residents per zone",
                "census population",
                "land area",
                "how many kids",
            ],
            "es": [
                "niños en edad escolar",
                "población infantil",
                "edades 5 a 17",
                "densidad de población",
                "personas por milla cuadrada",
                "habitantes por zona",
                "población del censo",
                "población en edad escolar",
            ],
        },
    )


# =============================================================================
# Main
# =============================================================================
def record_notes(
    manifest: TransformManifest,
    provenance: dict,
    crosswalk: pl.DataFrame,
    served: pl.DataFrame,
    basis: dict,
) -> None:
    """Inputs, zone counts and weight bases, for review."""
    manifest.add_note(
        "inputs",
        {
            **provenance,
            "block_groups_dimension_sha256": hashlib.sha256(
                BLOCK_GROUPS_DIM.read_bytes()
            ).hexdigest(),
            "acs_vintage": ACS_SPAN,
        },
    )
    zones = served.filter(pl.col("age_bracket") == "all")
    manifest.add_note(
        "zones",
        {
            "school_zones": zones.height,
            "schools": zones.select("district_code", "school_code").n_unique(),
            "zones_by_level": dict(
                zones.group_by("zone_level").len().sort("zone_level").iter_rows()
            ),
            "zones_by_source": dict(
                zones.group_by("estimate_source")
                .len()
                .sort("estimate_source")
                .iter_rows()
            ),
            "zones_differing_by_grade": int(zones["zone_differs_by_grade"].sum()),
            "block_groups": crosswalk["block_group_geoid"].n_unique(),
            "land_area_sq_mi": {
                "min": float(zones["land_area_sq_mi"].min()),
                "median": float(zones["land_area_sq_mi"].median()),
                "max": float(zones["land_area_sq_mi"].max()),
            },
        },
    )
    manifest.add_note(
        "weight_basis",
        {
            "by_basis": basis,
            "note": (
                "ACS people of the crosswalk's block groups by what their zone "
                f"shares rest on: population (the block group's {CENSUS_YEAR} people), "
                f"none (no {CENSUS_YEAR} people; must hold no ACS people)."
            ),
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    crosswalk, year, provenance = rollup.load_crosswalk()

    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    bgs = read_acs("block_groups", year, manifest)
    districts_acs = read_acs("districts", year, manifest)
    counties = read_acs("counties", year, manifest)
    record_age_brackets(manifest)
    levels = {"block_groups": bgs, "districts": districts_acs, "counties": counties}
    manifest.add_note("state_totals", check_state_totals(levels))
    manifest.add_note("controlled_margins", controlled_margins(levels))
    districts = map_districts(districts_acs, manifest)
    land = load_land(crosswalk["block_group_geoid"])

    basis = weight_basis(crosswalk, bgs)
    est = zone_rollup(crosswalk, bgs, land)
    overcount = level_overcount(crosswalk)
    manifest.add_note(
        "level_overcount",
        rollup.overcount_note(overcount, est, OVERCOUNT_COLUMN, "population"),
    )
    est = est.join(overcount, on=rollup.LEVEL_KEY, how="left")
    if est[OVERCOUNT_COLUMN].null_count():
        raise ZonePopulationError("a zone's level has no overcount share")

    universe = rollup.district_universe(
        crosswalk.select("district_code", "grade_level").unique()
    )
    sources, summary = rollup.classify_zones(
        crosswalk,
        universe,
        pl.read_parquet(BLOCK_GROUPS_DIM, columns=["county_fips", POPULATION_COLUMN])
        .group_by("county_fips")
        .agg(pl.col(POPULATION_COLUMN).sum().alias("county_pop")),
        set(districts["district_code"]),
    )
    manifest.add_note("whole_areas", summary)
    est, check = area_estimates(est, sources, districts, counties)
    manifest.add_note("whole_area_check", check)

    served, withheld = withhold_uncertain(to_long(est, year))
    manifest.add_note("withheld_uncertain", withheld)
    manifest.add_note(
        "district_totals",
        district_totals(crosswalk, bgs, sources, served, districts, universe),
    )
    manifest.add_note("land_vs_polygon", land_vs_polygon(crosswalk, served, year))
    manifest.add_note("census_age_check", census_age_check(districts))
    facts = contract_facts(served, withheld, year)

    # One frame, but harmonize enforces TARGET_TYPES and the column order.
    combined = pl.concat(harmonize_columns([served], STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # No-op by construction (one row per zone and bracket, proven by the guard
    # above); the explicit sort_col keeps the tie-break documented.
    combined = deduplicate_by_detail_level(
        combined, NATURAL_KEYS, NATURAL_KEYS, NATURAL_KEYS, sort_col="num_population"
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(
        combined,
        required_non_null=["year", *ZONE_KEY, "age_bracket", "land_area_sq_mi"],
    )

    record_notes(manifest, provenance, crosswalk, combined, basis)
    manifest.add_note(
        "row_ledger",
        "Bronze rows are geographies (7,446 block groups, 182 school districts, "
        "159 counties) and gold rows school zones (two per zone, one per "
        "age_bracket), so no bronze-to-gold row ledger is recorded; no rows "
        "are filtered.",
    )
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)
    logger.info(f"Emitted contract {emit_contract(year, facts)}")
    logger.info(f"{combined.height} rows")
    run_topic_validation(GOLD_DIR)


if __name__ == "__main__":
    main()
