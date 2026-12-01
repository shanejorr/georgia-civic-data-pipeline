"""Transform ACS B19013(B-I) bronze into the median_household_income fact table.

One row per year x geography x race_iteration with `median_household_income`
(+ its 90%% MOE sibling). Detail levels grow with the bronze on disk: Pass A
serves counties + states; Pass B attaches districts + tracts. Single era:
pinned-variable API pull; schema drift hard-fails via ``require_columns``.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- §6a iteration vocabulary (documented, never "fixed"): white=H (not
  Hispanic), hispanic=I (any race), B-G race-alone iterations include
  Hispanic members - the iterations OVERLAP (a Hispanic Black householder
  is in both `hispanic` and `black`); medians never sum anyway. They are
  therefore served on the topic-specific `race_iteration` categorical
  (same nine keys, `all` total pin, NO demographics FK) and never on the
  shared `demographic` axis, whose dimension promises mutual exclusivity
  within a category.
- Metric casts use ``strict=True`` deliberately (verified all-numeric
  source; a non-numeric cell is schema drift, not suppression).
- ACS annotation sentinels (-666666666 uncomputable medians on thin
  iterations, -222222222/-333333333 margins) -> NULL +
  ``manifest.record_masked``. The 250001 top-code ("$250,000 or more") is
  PRESERVED (extreme-but-real).

Usage:
    uv run python -m src.etl.census.acs.median_household_income.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.median_household_income.download import (
    DEMOGRAPHIC_BY_TABLE as ITERATION_BY_TABLE,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    CENSUS_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    CENSUS_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

TOPIC = "median_household_income"
BRONZE_DIR = Path("data/bronze/census/acs/median_household_income")
GOLD_DIR = Path("data/gold/census/median_household_income")

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "race_iteration",
    "median_household_income",
    "median_household_income_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "race_iteration": pl.Utf8,
    "median_household_income": pl.Int64,
    "median_household_income_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["median_household_income", "median_household_income_moe"]
NATURAL_KEYS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "race_iteration",
]

DEDUP_KEYS = {
    level: keys + ["race_iteration"] for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

QUALITY_CHECKS = [
    {
        "name": "median_household_income_within_censoring_window",
        "description": (
            "A published median household income lies inside the source's "
            "censoring window [2499, 250001]: the Census bottom-codes every "
            "median at 2499 ('$2,499 or less') and top-codes at 250001 "
            "('$250,000 or more'), so a value below 2499 or above 250001 is "
            "impossible and would be the signature of a scale or "
            "column-swap error (unit currency has no auto range check; the "
            "jam values themselves sit exactly on the bounds)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE median_household_income IS NOT NULL "
            "AND median_household_income NOT BETWEEN 2499 AND 250001"
        ),
        "mustBe": 0,
    },
    {
        "name": "median_household_income_moe_non_negative",
        "description": (
            "A published margin of error is never negative (keeps the "
            "all-negative ACS annotation sentinel family enforceable at "
            "rest on the MOE column)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE median_household_income_moe IS NOT NULL "
            "AND median_household_income_moe < 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "moe_null_when_median_null",
        "description": (
            "An uncomputable median (ACS -666666666) always pairs with an "
            "uncomputable margin (-222222222), so a NULL median never "
            "carries a margin. The converse is not an invariant: censored "
            "(jam-value) medians are published with no margin."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE median_household_income IS NULL "
            "AND median_household_income_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "moe_null_iff_jam_value",
        "description": (
            "A published median has a NULL margin exactly when it is a "
            "censored jam value (2499 / 250001), where the Census marks the "
            "margin 'not appropriate' (-333333333); every other published "
            "median carries a margin. Enforces both directions of the "
            "median_household_income_moe null_meaning at rest."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE median_household_income IS NOT NULL "
            "AND ((median_household_income_moe IS NULL) "
            "<> (median_household_income IN (2499, 250001)))"
        ),
        "mustBe": 0,
    },
    {
        "name": "at_most_one_geography_fk_per_row",
        "description": (
            "Structural fact: a row carries at most one geography FK "
            "(state rows none; county/district/tract rows exactly their own)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (CASE WHEN county_fips IS NOT NULL THEN 1 ELSE 0 END"
            "  + CASE WHEN district_code IS NOT NULL THEN 1 ELSE 0 END"
            "  + CASE WHEN tract_geoid IS NOT NULL THEN 1 ELSE 0 END) > 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "entity_always_has_total_row",
        "description": (
            "race_iteration declares total_value 'all', so every (year, "
            "geography) entity carries exactly one 'all' row (B19013, all "
            "households). The Data Explorer and MCP recommended_query pin "
            "this value by default; the overlapping race iterations are "
            "medians and can never be combined to reconstruct it."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, district_code, "
            "tract_geoid FROM {object} GROUP BY year, county_fips, "
            "district_code, tract_geoid HAVING "
            "SUM(CASE WHEN race_iteration = 'all' THEN 1 ELSE 0 END) <> 1) "
            "AS bad"
        ),
        "mustBe": 0,
    },
]

# Topic-specific caveats FIRST (compose_limitations): Data Talk grounds on a
# 500-char sentence-truncated prefix, so the load-bearing prose must lead —
# the iteration-overlap caveat is the analytically dangerous one here.
LIMITATIONS = _acs.compose_limitations(
    "Race/ethnicity of householder is served on the topic-specific "
    "race_iteration column, NOT the shared demographic axis, because the "
    "Census race-iteration tables OVERLAP: 'white' is White alone NOT "
    "Hispanic (B19013H) and 'hispanic' is Hispanic of any race (B19013I), "
    "but the remaining groups are race-ALONE iterations (B19013B-G) that "
    "INCLUDE Hispanic householders - a Hispanic Black householder is in "
    "both 'hispanic' and 'black'. The demographics dimension promises "
    "mutually exclusive categories, which these rows cannot honor (the "
    "Census publishes no other non-Hispanic income splits), so never "
    "combine rows across race_iteration values; 'all' (B19013) is all "
    "households and is the default pin. population_by_race (B03002) IS "
    "mutually exclusive and stays on demographic. "
    "Universe: households; race is the HOUSEHOLDER's. Dollars are "
    "inflation-adjusted to each vintage's END year, so cross-vintage "
    "comparisons mix different dollars. Medians never sum or average "
    "across geographies or categories. Published medians are censored at "
    "BOTH scale ends and preserved as-is (see the jam_values listing on "
    "the column): 250001 means '$250,000 or more' and 2499 means '$2,499 "
    "or less'. A NULL median means the source could not compute one - "
    "rare for the 'all' row (about 1 percent of tracts, never at county/"
    "state grain) but increasingly common for small race iterations at "
    "tract grain (from about 10 percent of tract rows for 'white' to "
    "nearly all for 'native_american' and 'pacific_islander'), because a "
    "median needs enough sampled households in the group to estimate."
)


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> tidy long rows for its (vintage, level)."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)

    expected = [f"{t}_001{s}" for t in ITERATION_BY_TABLE for s in ("E", "M")]
    _acs.require_columns(df, expected, path.name)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    # Unpivot the nine iteration tables to tidy long format. strict=True on
    # purpose - see the module docstring.
    frames = []
    for table, iteration in ITERATION_BY_TABLE.items():
        frames.append(
            df.select(
                pl.lit(vintage, dtype=pl.Int32).alias("year"),
                pl.col("county_fips"),
                pl.col("district_code"),
                pl.col("tract_geoid"),
                pl.lit(table).alias("_table"),
                pl.lit(iteration).alias("race_iteration"),
                pl.col(f"{table}_001E")
                .cast(pl.Int64, strict=True)
                .alias("median_household_income"),
                pl.col(f"{table}_001M")
                .cast(pl.Int64, strict=True)
                .alias("median_household_income_moe"),
                pl.col("detail_level"),
            )
        )
    long = pl.concat(frames)

    manifest.record_categorical(
        column="race_iteration",
        map_dict=ITERATION_BY_TABLE,
        bronze_series=long["_table"],
        gold_series=long["race_iteration"],
    )
    long = long.drop("_table")

    return _acs.null_sentinels(long, METRIC_COLUMNS, manifest, vintage)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames: list[pl.DataFrame] = []
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path.name}")
        vintage, level = int(match["vintage"]), match["level"]
        if level not in _acs.LEVEL_TO_DETAIL:
            raise ValueError(f"{path.name}: unknown level {level!r}")
        logger.info(f"Processing {path.name}")
        frames.append(transform_file(path, vintage, level, manifest))

    if not frames:
        raise RuntimeError(f"no bronze files found in {BRONZE_DIR}")

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (pinned pull yields one row per key); documented
    # sort_col keeps the dedup decision explicit per the standards.
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="median_household_income"
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")

    validate_output(combined, required_non_null=["year"])
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=CENSUS_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Median household income by Census race/ethnicity iteration of "
            "householder from the American Community Survey 5-year estimates (table "
            "B19013 and its race iterations B19013B-I), for Georgia at "
            "state, county, school district, and census tract geography, "
            "vintages 2020-2024. Inflation-adjusted dollars with 90 "
            "percent margins of error."
        ),
        title="Median Household Income (ACS)",
        summary=(
            "What a typical household earns in each Georgia community, "
            "overall and by race/ethnicity of householder - American "
            "Community Survey 5-year medians down to the census-tract "
            "level."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "ACS 5-year vintage END year: 2024 covers the pooled "
                    "2020-2024 survey period (dollars inflation-adjusted to "
                    "2024). Consecutive vintages overlap."
                ),
            },
            {
                "name": "county_fips",
                "type": "string",
                "example": "13121",
                "description": (
                    "5-digit county FIPS code (state 13 + county). Populated "
                    "only on county-level rows."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "660",
                "description": (
                    "GCD school district code (FK to the education districts "
                    "dimension). Populated only on district-level rows - "
                    "Census unified-school-district estimates mapped onto the "
                    "~180 standard districts."
                ),
            },
            {
                "name": "tract_geoid",
                "type": "string",
                "example": "13121011100",
                "description": (
                    "11-digit census tract GEOID (2020 boundaries). Populated "
                    "only on tract-level rows."
                ),
            },
            {
                "name": "race_iteration",
                "type": "string",
                "nullable": False,
                "validValues": sorted(set(ITERATION_BY_TABLE.values())),
                "example": "hispanic",
                "short_description": (
                    "Census race-iteration table of the householder; the "
                    "groups overlap, so never combine them - 'all' is the "
                    "total."
                ),
                "description": (
                    "Census race-iteration table membership, by race/"
                    "ethnicity of the householder (topic-specific categorical "
                    "- NOT the shared demographic axis and no FK to the "
                    "demographics dimension). 'all' = all households "
                    "(B19013); 'white' = White alone, not Hispanic or Latino "
                    "(iteration H); 'hispanic' = Hispanic or Latino of any "
                    "race (iteration I); 'black', 'native_american', 'asian', "
                    "'pacific_islander', 'other', 'multiracial' = the "
                    "race-alone iterations B-G, which INCLUDE Hispanic "
                    "householders. The iterations OVERLAP and are NOT "
                    "mutually exclusive (a Hispanic Black householder is in "
                    "both 'hispanic' and 'black'), so the rows are never "
                    "additive and must not be combined across this column."
                ),
            },
            {
                "name": "median_household_income",
                "type": "int64",
                "unit": "currency",
                "key_metric": True,
                "example": 77353,
                "short_description": "Median household income, dollars.",
                "jam_values": [
                    {"value": 2499, "meaning": "$2,499 or less (bottom-coded)"},
                    {
                        "value": 250001,
                        "meaning": "$250,000 or more (top-coded)",
                    },
                ],
                "description": (
                    "Median household income in the past 12 months, "
                    "inflation-adjusted to the vintage end year. Censored "
                    "at both scale ends as published: 250001 means "
                    "$250,000 or more; 2499 means $2,499 or less. NULL "
                    "when the source could not compute a median (too few "
                    "households in the category)."
                ),
            },
            {
                "name": "median_household_income_moe",
                "type": "int64",
                "unit": "currency",
                "null_meaning": (
                    "NULL when the source published no margin: either the "
                    "median itself could not be computed (annotation "
                    "-222222222, and the median is NULL too), or the median "
                    "is censored at a scale end (250001 / 2499), where the "
                    "Census marks the margin 'not appropriate' (-333333333). "
                    "Every NULL margin beside a published median is a jam "
                    "value (enforced by the moe_null_iff_jam_value check)."
                ),
                "description": (
                    "90 percent margin of error for median_household_income, "
                    "dollars, as published. Never the headline metric."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B19013?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # 2.0.0 (2026-09): breaking - `demographic` (FK) renamed to the
        # topic-specific `race_iteration` categorical; grain changed.
        version="2.0.0",
        non_additive=[_acs.RACE_ITERATION_NON_ADDITIVE],
        search_aliases={
            "en": [
                "household income",
                "household earnings",
                "how much households earn",
                "median income",
                "typical income",
                "income by race",
                "income",
                "race",
            ],
            "es": [
                "ingresos del hogar",
                "ingreso mediano",
                "cuánto ganan los hogares",
                "ingresos por raza",
                "ingresos",
                "hogar",
                "hogares",
                "raza",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("median_household_income transform complete")


if __name__ == "__main__":
    main()
