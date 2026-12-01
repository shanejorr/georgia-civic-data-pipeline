"""Transform: school attendance zone x 2020 census block group crosswalk.

The block-group sibling of ``school_attendance_zone_tracts``: for every school
zone of the ``school_attendance_zones`` geometry topic and every grade it
assigns, the 2020 census block groups it covers, with population, household
and land-area shares. It rolls block-group data (ACS 5-year tables published
by block group, keyed on the ``block_groups`` dimension's
``block_group_geoid``) up to zones; ``school_zone_income`` is built on it.

The blocks are assigned exactly as in the tract crosswalk (its ``build``,
run with ``unit_col="block_group_geoid"``): 2020 P.L. 94-171 block
populations on 2020 TIGER blocks; a block goes whole to the zone holding its
interior point unless a zone line or the district's substantive gap crosses
it, when it is split by area in whole persons; edge and gap rules as there
(see that module's docstring and ``docs/school-attendance-zones.md``). Block
groups nest in tracts, so only the grouping differs.

Households are the 2020 P.L. 94-171 ``H1_002N`` (occupied housing units) of
each block (this topic's bronze), apportioned with the same weights as
persons (whole households by largest remainder), so a dorm, prison or
barracks block with residents and no households adds people and no
households. ``pct_of_block_group_households`` is the share to roll household
data (ACS household tables) up to a zone; ``pct_of_block_group_population``
the share for person data.

Gates (hard-fail):

- The zones must have passed their last validation after they were written
  (sha256 and validation time pinned in the manifest).
- Every block of the layer has a household count; the block groups' totals
  equal the ``block_groups`` dimension's ``population_2020`` and
  ``households_2020`` exactly.
- Summed to tracts, the rows' people equal the tract crosswalk gold's
  ``num_population`` for every (school, grade, tract): same blocks, same
  apportionment.

Rows with nobody in them covering under 0.1% of the block group's land are
dropped (as in the tract crosswalk, at block-group scale); households in such
rows are counted in the manifest (``sliver_households_dropped``).

Usage:
    uv run python -m \\
        src.etl.education.school_zones.school_attendance_zone_block_groups.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.census._readers import read_census_api_json, require_columns
from src.etl.census.reference.blocks import download as blocks_dl
from src.etl.education.school_zones._vintages import (
    CENSUS_YEAR,
    HOUSEHOLDS_COLUMN,
    POPULATION_COLUMN,
    ZONE_SCHOOL_YEAR,
    ZONE_YEAR,
)
from src.etl.education.school_zones.school_attendance_zone_block_groups import (
    download as bg_download,
)
from src.etl.education.school_zones.school_attendance_zone_tracts import (
    transform as xw,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    GRADES,
    LEVELS,
)
from src.utils.geo.geoparquet import read_geoparquet
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, export_to_parquet
from src.utils.validators import run_topic_validation

logger = logging.getLogger(__name__)

TOPIC = "school_attendance_zone_block_groups"
BRONZE_DIR = Path(
    "data/bronze/education/school_zones/school_attendance_zone_block_groups"
)
GOLD_DIR = Path("data/gold/education/school_attendance_zone_block_groups")
BLOCK_GROUPS_DIM = Path("data/gold/_dimensions/block_groups.parquet")
TRACT_CROSSWALK = xw.GOLD_DIR / f"year={ZONE_YEAR}" / "schools.parquet"
ERA = f"dec_pl_{CENSUS_YEAR}"

STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "zone_level",
    "grade_level",
    "block_group_geoid",
    "num_population",
    "num_block_group_population",
    "pct_of_block_group_population",
    "pct_of_block_group_area",
    "pct_of_zone_population",
    "num_households",
    "num_block_group_households",
    "pct_of_block_group_households",
    "is_largest_zone_for_block_group",
    "detail_level",
]
METRIC_COLUMNS: list[str] = [
    "num_population",
    "num_block_group_population",
    "pct_of_block_group_population",
    "pct_of_block_group_area",
    "pct_of_zone_population",
    "num_households",
    "num_block_group_households",
    "pct_of_block_group_households",
]
# xw.build names its unit totals and shares after tracts.
RENAMES = {
    "num_tract_population": "num_block_group_population",
    "pct_of_tract_population": "pct_of_block_group_population",
    "pct_of_tract_area": "pct_of_block_group_area",
    "is_largest_zone_for_tract": "is_largest_zone_for_block_group",
}


class BlockGroupCrosswalkError(RuntimeError):
    """Raised when an input is stale or a consistency gate fails."""


def read_block_households(manifest: TransformManifest) -> pl.DataFrame:
    """2020 P.L. occupied housing units per block, from the 159 county files."""
    frames = []
    for county in blocks_dl.county_codes():
        path = BRONZE_DIR / bg_download.households_file(county)
        df, loss = read_census_api_json(path)
        manifest.record_read_loss(
            ZONE_YEAR, path.name, loss["raw_rows"], loss["parsed_rows"]
        )
        require_columns(
            df, ["state", "county", "tract", "block", *bg_download.VARIABLES], path.name
        )
        manifest.record_file(path, ZONE_YEAR, ERA, df.height, df.columns)
        frames.append(df)
    df = pl.concat(frames)
    # Bronze rows are blocks, gold rows crosswalk rows: no row-count ledger
    # (as in the tract crosswalk); the real drop is recorded in main().
    out = df.select(
        (pl.col("state") + pl.col("county") + pl.col("tract") + pl.col("block")).alias(
            "block_geoid"
        ),
        pl.col("H1_002N").cast(pl.Int64, strict=True).alias("households"),
    )
    if out["block_geoid"].is_duplicated().any() or (out["households"] < 0).any():
        raise BlockGroupCrosswalkError("duplicate blocks or negative household counts")
    return out


def check_against_dimension(bdf: pl.DataFrame, block_hh: pl.DataFrame) -> pl.DataFrame:
    """Per block group, 2020 population and households over all of its blocks;
    hard-fails unless they equal the block_groups dimension."""
    aligned = bdf.select("block_geoid", "population").join(
        block_hh, on="block_geoid", how="left"
    )
    if aligned["households"].null_count() or block_hh.height != bdf.height:
        raise BlockGroupCrosswalkError(
            f"household blocks ({block_hh.height}) do not match the block layer "
            f"({bdf.height})"
        )
    totals = aligned.group_by(
        pl.col("block_geoid").str.slice(0, 12).alias("block_group_geoid")
    ).agg(
        pl.col("population").sum().cast(pl.Int64).alias("_pop"),
        pl.col("households").sum().cast(pl.Int64).alias("num_block_group_households"),
    )
    dim = pl.read_parquet(
        BLOCK_GROUPS_DIM,
        columns=["block_group_geoid", POPULATION_COLUMN, HOUSEHOLDS_COLUMN],
    )
    check = totals.join(dim, on="block_group_geoid", how="full", coalesce=True)
    bad = check.filter(
        pl.col("_pop").is_null()
        | pl.col(POPULATION_COLUMN).is_null()
        | (pl.col("_pop") != pl.col(POPULATION_COLUMN))
        | (pl.col("num_block_group_households") != pl.col(HOUSEHOLDS_COLUMN))
    )
    if bad.height:
        raise BlockGroupCrosswalkError(
            f"block-group totals differ from the block_groups dimension on "
            f"{bad.height} block groups: {bad.head(3).rows()}"
        )
    return totals.select("block_group_geoid", "num_block_group_households")


def check_against_tract_crosswalk(df: pl.DataFrame) -> dict:
    """Summed to tracts, the rows' people must equal the tract crosswalk gold
    for every (school, grade, tract): same blocks, same apportionment. A
    tract row the tract crosswalk dropped as a sliver (nobody in it) must sum
    to 0 here."""
    key = ["district_code", "school_code", "grade_level", "tract_geoid"]
    mine = df.group_by(
        "district_code",
        "school_code",
        "grade_level",
        pl.col("block_group_geoid").str.slice(0, 11).alias("tract_geoid"),
    ).agg(pl.col("num_population").sum().alias("_bg_pop"))
    gold = pl.read_parquet(TRACT_CROSSWALK).select(*key, "num_population")
    both = mine.join(gold, on=key, how="full", coalesce=True)
    bad = both.filter(
        pl.col("_bg_pop").fill_null(0) != pl.col("num_population").fill_null(0)
    )
    if bad.height:
        raise BlockGroupCrosswalkError(
            f"people differ from the tract crosswalk on {bad.height} "
            f"(school, grade, tract) rows (re-run the tract crosswalk): "
            f"{bad.head(3).rows()}"
        )
    return {
        "school_grade_tract_rows": both.height,
        "mismatches": 0,
        "note": (
            "Rows summed to tracts equal the tract crosswalk's num_population "
            "exactly (rows either side dropped as slivers hold nobody)."
        ),
    }


def build(manifest: TransformManifest) -> tuple[pl.DataFrame, dict]:
    provenance = xw.zones_provenance()
    zones, zgeoms = read_geoparquet(xw.ZONES_PATH)
    bdf, _ = xw.ref.blocks()
    block_hh = read_block_households(manifest)
    bg_households = check_against_dimension(bdf, block_hh)
    aligned = bdf.select("block_geoid").join(
        block_hh, on="block_geoid", how="left", maintain_order="left"
    )
    df, stats, overlaps = xw.build(
        zones,
        zgeoms,
        extra={"num_households": aligned["households"].to_numpy()},
        unit_col="block_group_geoid",
    )
    df = (
        df.rename(RENAMES)
        .join(bg_households, on="block_group_geoid", how="left")
        .with_columns(
            pl.when(pl.col("num_block_group_households") > 0)
            .then(pl.col("num_households") / pl.col("num_block_group_households"))
            .alias("pct_of_block_group_households")
        )
        .select(STANDARD_COLUMNS)
    )
    notes = {
        "zones": provenance,
        "block_assignment_grade_counts": {
            **{k: v for k, v in stats.items() if not k.startswith("sliver_dropped")},
            "note": (
                "Blocks x grades by assignment rule, as in the tract crosswalk; "
                "sliver_rows_dropped counts rows."
            ),
        },
        "sliver_households_dropped": stats.get("sliver_dropped_num_households", 0),
        "same_grade_school_overlaps": overlaps,
        "tract_crosswalk_check": check_against_tract_crosswalk(df),
    }
    return df, notes


# =============================================================================
# Contract
# =============================================================================
QUALITY_CHECKS: list[dict] = [
    {
        "name": "block_group_population_shares_sum_to_one",
        "description": (
            f"Where a block group's zones hold all of its {CENSUS_YEAR} population at "
            "a grade, pct_of_block_group_population adds to 1 (1e-6), per "
            "(block group, grade)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT block_group_geoid, grade_level, "
            "SUM(num_population) AS pop, MAX(num_block_group_population) AS total, "
            "SUM(pct_of_block_group_population) AS share FROM {object} "
            "GROUP BY block_group_geoid, grade_level) "
            "WHERE total > 0 AND pop = total AND ABS(share - 1) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "block_group_household_shares_sum_to_one",
        "description": (
            f"Where a block group's zones hold all of its {CENSUS_YEAR} households at "
            "a grade, pct_of_block_group_households adds to 1 (1e-6), per "
            "(block group, grade): the shares school_zone_income weights by."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT block_group_geoid, grade_level, "
            "SUM(num_households) AS hh, MAX(num_block_group_households) AS total, "
            "SUM(pct_of_block_group_households) AS share FROM {object} "
            "GROUP BY block_group_geoid, grade_level) "
            "WHERE total > 0 AND hh = total AND ABS(share - 1) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "block_group_never_over_assigned",
        "description": (
            "No (block group, grade) assigns more people or households than the "
            "block group has: each block's people and households go to at most "
            "one zone per grade, across levels and districts."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT block_group_geoid, grade_level FROM "
            "{object} GROUP BY block_group_geoid, grade_level HAVING "
            "SUM(num_population) > MAX(num_block_group_population) OR "
            "SUM(num_households) > MAX(num_block_group_households))"
        ),
        "mustBe": 0,
    },
    {
        "name": "zone_population_shares_sum_to_one",
        "description": (
            "pct_of_zone_population adds to 1 over each populated zone's block "
            "groups at a grade (1e-6)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT district_code, school_code, grade_level, "
            "SUM(pct_of_zone_population) AS s, SUM(num_population) AS p "
            "FROM {object} GROUP BY district_code, school_code, grade_level) "
            "WHERE p > 0 AND ABS(s - 1) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "share_identities",
        "description": (
            "pct_of_block_group_population = num_population / "
            "num_block_group_population and pct_of_block_group_households = "
            "num_households / num_block_group_households wherever the "
            "denominator is positive, NULL where it is 0; counts never NULL."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_population IS NULL OR "
            "num_block_group_population IS NULL OR num_households IS NULL OR "
            "num_block_group_households IS NULL OR "
            "(num_block_group_population > 0 AND (pct_of_block_group_population "
            "IS NULL OR ABS(pct_of_block_group_population - "
            "num_population::DOUBLE / num_block_group_population) > 1e-9)) OR "
            "(num_block_group_population = 0 AND pct_of_block_group_population "
            "IS NOT NULL) OR (num_block_group_households > 0 AND "
            "(pct_of_block_group_households IS NULL OR "
            "ABS(pct_of_block_group_households - num_households::DOUBLE / "
            "num_block_group_households) > 1e-9)) OR "
            "(num_block_group_households = 0 AND pct_of_block_group_households "
            "IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "zone_share_identity",
        "description": (
            "pct_of_zone_population is num_population over the zone's total at "
            "the row's year and grade (its rows summed) wherever the zone has "
            "people, and NULL where it has none (the tract crosswalk's check)."
        ),
        "dimension": "accuracy",
        "query": (
            "WITH z AS (SELECT year, district_code, school_code, grade_level, "
            "SUM(num_population) AS zp FROM {object} GROUP BY year, "
            "district_code, school_code, grade_level) SELECT COUNT(*) FROM "
            "{object} o JOIN z USING (year, district_code, school_code, "
            "grade_level) WHERE (z.zp > 0 AND (o.pct_of_zone_population IS NULL "
            "OR ABS(o.pct_of_zone_population - o.num_population::DOUBLE / z.zp) "
            "> 1e-9)) OR (z.zp = 0 AND o.pct_of_zone_population IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "households_within_block_group",
        "description": "num_households never exceeds num_block_group_households.",
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_households > num_block_group_households"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_largest_zone_per_block_group_grade",
        "description": (
            "Exactly one row per (block group, grade) has "
            "is_largest_zone_for_block_group true."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT block_group_geoid, grade_level, "
            "SUM(CASE WHEN is_largest_zone_for_block_group THEN 1 ELSE 0 END) "
            "AS n FROM {object} GROUP BY block_group_geoid, grade_level) "
            "WHERE n <> 1"
        ),
        "mustBe": 0,
    },
]

_GRADE_REASON = (
    f"Every grade's rows assign the same {CENSUS_YEAR} residents and households again "
    "(a block group's people are counted once per grade), so a count summed "
    "across grade_level counts them up to 13 times. Pin one grade."
)
_UNIT_TOTAL_REASON = (
    "num_block_group_population and num_block_group_households are the block "
    f"group's whole {CENSUS_YEAR} counts, repeated on each zone's row for it, so "
    "summed across schools or districts they count the block group again for every "
    "zone that touches it."
)

USAGE = (
    "Pin one grade_level: each row holds for that grade only, and a block "
    "group's zones at one grade split its people and households without "
    "overlap (across levels and districts). zone_level follows from the grade, "
    "so pin a grade of the level wanted. To roll a block-group household "
    "count (an ACS household table) up to a zone at that grade, multiply it "
    "by pct_of_block_group_households and add over the zone's rows; for a "
    "person count use pct_of_block_group_population. Never add the "
    "num_block_group_* totals across rows."
)

LIMITATIONS = (
    "A zone is a school's default assignment area, not its enrollment: "
    "students living in it can attend elsewhere by transfer or at charter, "
    "magnet and other choice schools, so these shares describe residents. "
    "Covers the districts whose zones were collected: a block group in a "
    "district without zones at a grade, or in a gap, has no rows there or "
    "rows whose shares add to less than 1 (gaps include withheld new "
    "schools' areas, placement areas and closed schools' former areas; see "
    "the zones topic's coverage table). Some zones predate an adopted "
    "boundary change (currency_status stale_known_changes on the zones topic) "
    f"and carry that error here. Weights are the {CENSUS_YEAR} census: the share of a "
    f"block group in each zone is frozen at April {CENSUS_YEAR}, so it misses growth "
    "and new housing since. A block that a zone line or a gap's edge crosses "
    "is split by area, assuming its people and households are spread evenly "
    "over its land. Household counts carry the Census's disclosure-avoidance "
    "noise (a block can show households and no people), which shrinks as "
    "blocks are summed. A block counts toward the district whose current "
    "TIGER/Line outline holds its interior point. The same blocks and rules "
    "as the tract crosswalk (school_attendance_zone_tracts): summed to "
    "tracts, the people match it exactly. Rows are school rows."
)


def emit_contract() -> Path:
    return write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="School Attendance Zone Block Groups",
        summary=(
            f"Which {CENSUS_YEAR} census block groups each Georgia school attendance "
            "zone covers at each grade, with population, household and land-area "
            "shares."
        ),
        description=(
            "A crosswalk between Georgia public school attendance zones (the "
            f"school_attendance_zones geometry topic) and {CENSUS_YEAR} census block "
            "groups. One row per school, grade and block group its zone covers "
            f"at that grade. Weights are {CENSUS_YEAR} Census P.L. 94-171 block "
            "populations and households (occupied housing units), assigned to "
            "zones block by block exactly as in the tract crosswalk "
            "(school_attendance_zone_tracts): a block goes to the zone holding "
            "its interior point, or is split by area where a zone line or an "
            "unzoned gap crosses it. Use pct_of_block_group_households to roll "
            "block-group household data (ACS household tables) up to a zone, "
            "pct_of_block_group_population for person data. year is the school "
            f"year the zones are in effect for ({ZONE_YEAR} = {ZONE_SCHOOL_YEAR}). "
            "Zones are not official enrollment determinations; each zone's source and "
            "accuracy are on the zones topic."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": ZONE_YEAR,
                "description": (
                    "School year the zones are in effect for, as its ending "
                    f"calendar year ({ZONE_YEAR} = {ZONE_SCHOOL_YEAR}). The weights "
                    f"are {CENSUS_YEAR} census counts."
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
                "exclude_from_grain": True,
                "example": "elementary",
                "short_description": "Elementary, middle or high zone.",
                "description": (
                    "The level of the school's zone at this grade on the zones "
                    "topic: elementary, middle or high. It follows from the "
                    "grade and the school, so pin grade_level first."
                ),
            },
            {
                "name": "grade_level",
                "type": "string",
                "nullable": False,
                "validValues": [g for g in GRADES if g != "pk"],
                "example": "k",
                "short_description": "Grade (k, 01-12).",
                "description": (
                    "The grade the row's shares hold for (k, 01-12; pre-K is not "
                    "zoned)."
                ),
            },
            {
                "name": "block_group_geoid",
                "type": "string",
                "nullable": False,
                "example": "131210111001",
                "description": (
                    f"12-digit {CENSUS_YEAR} census block group GEOID (FK to the "
                    "block_groups dimension), as ACS 5-year tables publish."
                ),
            },
            {
                "name": "num_population",
                "type": "int64",
                "unit": "count",
                "metric_component": "numerator",
                "example": 812,
                "description": (
                    f"{CENSUS_YEAR} census population of the block group living in the "
                    "zone (whole persons)."
                ),
            },
            {
                "name": "num_block_group_population",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 1532,
                "description": (
                    f"The block group's {CENSUS_YEAR} census population (all of its "
                    "blocks), repeated on each of its rows: never add it across "
                    "rows."
                ),
            },
            {
                "name": "pct_of_block_group_population",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.53,
                "null_meaning": (
                    f"The block group had no {CENSUS_YEAR} census population."
                ),
                "short_description": (
                    f"Share of the block group's {CENSUS_YEAR} population living in "
                    "this zone."
                ),
                "description": (
                    f"Share of the block group's {CENSUS_YEAR} population living in "
                    "this zone at this grade (num_population / "
                    "num_block_group_population)."
                ),
            },
            {
                "name": "pct_of_block_group_area",
                "type": "float64",
                "unit": "proportion",
                "example": 0.48,
                "null_meaning": "The block group has no land area (water only).",
                "description": (
                    f"Share of the block group's {CENSUS_YEAR} land area in this zone."
                ),
            },
            {
                "name": "pct_of_zone_population",
                "type": "float64",
                "unit": "proportion",
                "example": 0.04,
                "null_meaning": f"The zone had no {CENSUS_YEAR} census population.",
                "description": (
                    f"Share of the zone's {CENSUS_YEAR} population at this grade "
                    "living in this block group (adds to 1 over the zone's block "
                    "groups)."
                ),
            },
            {
                "name": "num_households",
                "type": "int64",
                "unit": "count",
                "example": 301,
                "description": (
                    f"{CENSUS_YEAR} census households (occupied housing units, P.L. "
                    "94-171 H1_002N) of the block group in the zone, apportioned "
                    "with the same block weights as the population (whole "
                    "households)."
                ),
            },
            {
                "name": "num_block_group_households",
                "type": "int64",
                "unit": "count",
                "example": 598,
                "description": (
                    f"The block group's {CENSUS_YEAR} households (all of its blocks; "
                    f"equals the block_groups dimension's {HOUSEHOLDS_COLUMN}), "
                    "repeated on each of its rows: never add it across rows."
                ),
            },
            {
                "name": "pct_of_block_group_households",
                "type": "float64",
                "unit": "proportion",
                "example": 0.503,
                "null_meaning": f"The block group had no {CENSUS_YEAR} households.",
                "description": (
                    f"Share of the block group's {CENSUS_YEAR} households in this zone "
                    "at this grade (num_households / num_block_group_households): "
                    "the weight for household data."
                ),
            },
            {
                "name": "is_largest_zone_for_block_group",
                "type": "boolean",
                "exclude_from_grain": True,
                "example": True,
                "description": (
                    "True for the zone holding the most of the block group's "
                    f"{CENSUS_YEAR} population at this grade (ties: more land, then "
                    "the lower district and school code): one row per block group "
                    "and grade."
                ),
            },
        ],
        source=(
            "School attendance zones (this platform's school_attendance_zones "
            f"topic); U.S. Census Bureau {CENSUS_YEAR} Census P.L. 94-171 block "
            f"populations and occupied housing units, TIGER/Line {CENSUS_YEAR} blocks, "
            "and TIGER/Line school district outlines."
        ),
        source_url="https://www.census.gov/programs-surveys/decennial-census/about/rdo/summary-files.html",
        update_frequency="as zones change",
        year_range=(ZONE_YEAR, ZONE_YEAR),
        suppressed_to_null=False,
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        dependent_filters=[
            {
                "primary": "grade_level",
                "dependent": "zone_level",
                "note": (
                    "zone_level follows from grade_level: pin a grade of the "
                    "level wanted."
                ),
            }
        ],
        year_meaning=(
            f"Year {ZONE_YEAR} is the {ZONE_SCHOOL_YEAR} school year these attendance "
            "zones are in effect for, not when the people were counted: the "
            f"population, household and area figures come from the {CENSUS_YEAR} "
            f"Census and its {CENSUS_YEAR} blocks."
        ),
        non_additive=[
            {"column": "grade_level", "reason": _GRADE_REASON},
            {
                "column": "school_code",
                "reason": _UNIT_TOTAL_REASON,
                "metrics": ["num_block_group_population", "num_block_group_households"],
            },
            {
                "column": "district_code",
                "reason": _UNIT_TOTAL_REASON,
                "metrics": ["num_block_group_population", "num_block_group_households"],
            },
        ],
        search_aliases={
            "en": [
                "census block groups",
                "block group crosswalk",
                "ACS data by zone",
                "households in zone",
                "census crosswalk",
                "zone household shares",
                "neighborhoods in zone",
                "census geography",
            ],
            "es": [
                "grupos de bloques censales",
                "censo por zona",
                "hogar por zona",
                "correspondencia censal",
                "datos del censo",
                "barrios de la zona",
                "geografía censal",
                "población por zona",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    df, notes = build(manifest)
    for key, value in notes.items():
        manifest.add_note(key, value)
    # The only rows removed: zone x grade x block group rows with nobody in
    # them covering under 0.1% of the block group's land (tract crosswalk rule).
    manifest.record_filtered(
        ZONE_YEAR,
        notes["block_assignment_grade_counts"]["sliver_rows_dropped"],
        f"sliver rows: no {CENSUS_YEAR} residents, under 0.1% of the block "
        "group's land",
    )
    manifest.add_note(
        "row_ledger",
        f"Bronze rows are {CENSUS_YEAR} blocks (232,717) and gold rows are school x "
        "grade x block group, so no bronze-to-gold row ledger is recorded; the only "
        "removal is the sliver rows (filtered_explicit).",
    )
    manifest.record_gold_from_dataframe(df)
    manifest.compute_metric_stats(df, METRIC_COLUMNS)
    export_to_parquet(df, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)
    logger.info(f"Emitted contract {emit_contract()}")
    logger.info(
        f"{df.height} rows; {df['block_group_geoid'].n_unique()} block groups; "
        f"sliver households dropped {notes['sliver_households_dropped']}"
    )
    run_topic_validation(GOLD_DIR)


if __name__ == "__main__":
    main()
