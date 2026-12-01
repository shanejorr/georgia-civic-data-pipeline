"""Transform ACS B17001(B-I) bronze into the poverty gold fact table.

One row per year x geography x race_iteration with the derived `poverty_rate`
(key metric), its derived MOE, and the published numerator/denominator
counts (+ their MOEs). Detail levels grow with the bronze on disk: Pass A
serves counties + states; Pass B attaches districts + tracts. Single era:
pinned-variable API pull; schema drift hard-fails via ``require_columns``.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- §6a iteration vocabulary (documented, never "fixed"): white=H (not
  Hispanic), hispanic=I (any race), B-G race-alone iterations include
  Hispanic members - the iterations OVERLAP (a Hispanic Black person is in
  both `hispanic` and `black`), so split below-poverty counts do NOT sum
  to the `all` row. They are therefore served on the topic-specific
  `race_iteration` categorical (same nine keys, `all` total pin, NO
  demographics FK) and never on the shared `demographic` axis, whose
  dimension promises mutual exclusivity within a category. No sum-to-all
  check exists on purpose.
- `poverty_rate` = below-poverty / universe per iteration; NULL when the
  universe estimate is 0 (no one in the iteration sampled in a small
  geography - not proof there are none).
- `poverty_rate_moe` uses the Census ratio formula (`_acs.moe_ratio`,
  addition-form fallback whenever the radicand is not positive - a zero
  radicand would otherwise serve a 0.0 margin); a rate of exactly 0 or 1
  takes the Census 0%/100% model margin instead (``avg_weight=`` the
  vintage's pinned ``ACS5_AVERAGE_PERSON_WEIGHT_GA``; the universe -
  people with poverty status determined - is a person universe); a
  computed MOE > 1 is NULLed as known-bad. A served margin is therefore
  always > 0 (enforced by the `poverty_rate_moe_positive_when_present`
  quality check). The rate co-null rule is enforced in both directions
  (`poverty_rate_null_without_valid_components` +
  `poverty_rate_present_with_valid_components`), a margin never outlives its
  rate (`poverty_rate_moe_null_when_rate_null`), and every served or masked
  margin is recomputed from the served components
  (`poverty_rate_moe_reconciles_with_components`), as in poverty_by_nativity.
- Metric casts use ``strict=True`` deliberately (verified all-numeric
  source; a non-numeric cell is schema drift, not suppression).
- ACS annotation sentinels -> NULL + ``manifest.record_masked``.

Usage:
    uv run python -m src.etl.census.acs.poverty.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.poverty.download import (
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

TOPIC = "poverty"
BRONZE_DIR = Path("data/bronze/census/acs/poverty")
GOLD_DIR = Path("data/gold/census/poverty")

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "race_iteration",
    "poverty_rate",
    "poverty_rate_moe",
    "num_below_poverty",
    "num_below_poverty_moe",
    "num_poverty_universe",
    "num_poverty_universe_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "race_iteration": pl.Utf8,
    "poverty_rate": pl.Float64,
    "poverty_rate_moe": pl.Float64,
    "num_below_poverty": pl.Int64,
    "num_below_poverty_moe": pl.Int64,
    "num_poverty_universe": pl.Int64,
    "num_poverty_universe_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "poverty_rate",
    "poverty_rate_moe",
    "num_below_poverty",
    "num_below_poverty_moe",
    "num_poverty_universe",
    "num_poverty_universe_moe",
]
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
        "name": "rate_reconciles_with_components",
        "description": (
            "poverty_rate equals num_below_poverty / num_poverty_universe "
            "(tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE poverty_rate IS NOT NULL "
            "AND num_below_poverty IS NOT NULL "
            "AND num_poverty_universe IS NOT NULL "
            "AND num_poverty_universe > 0 "
            "AND ABS(poverty_rate - "
            "CAST(num_below_poverty AS DOUBLE) / num_poverty_universe) "
            "> 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_null_without_valid_components",
        "description": (
            "Co-null rule: a rate never exists without valid components - "
            "poverty_rate is NULL wherever the universe is zero/NULL or the "
            "below-poverty count is NULL (the transform's nulling rule, "
            "made enforceable at rest)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE (num_poverty_universe IS NULL "
            "OR num_poverty_universe = 0 "
            "OR num_below_poverty IS NULL) "
            "AND poverty_rate IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "below_poverty_within_universe",
        "description": (
            "The below-poverty count never exceeds the poverty universe "
            "(strict subset invariant)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_below_poverty IS NOT NULL "
            "AND num_poverty_universe IS NOT NULL "
            "AND num_below_poverty > num_poverty_universe"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_moe_positive_when_present",
        "description": (
            "A served poverty_rate_moe is strictly positive. The Census "
            "ratio formula's subtraction form returns exactly 0 when the "
            "numerator equals the denominator with equal published margins "
            "(a zero radicand - e.g. a one-person tract cell), which would "
            "assert zero sampling uncertainty on a cell whose own components "
            "carry margins; the transform serves the Census's own 0%/100% "
            "model margin for every rate of exactly 0 or 1 instead, applies "
            "the addition-form fallback to any other non-positive radicand "
            "(and NULLs results above 1.0), so no margin at rest may be zero "
            "or negative."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE poverty_rate_moe IS NOT NULL AND poverty_rate_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_present_with_valid_components",
        "description": (
            "Completeness direction of the co-null rule, which together with "
            "poverty_rate_null_without_valid_components makes it a "
            "biconditional: poverty_rate is NULL if and only if the universe "
            "is zero/NULL or the below-poverty count is NULL. A row with a "
            "positive universe and a present below count always carries a "
            "rate, so a regression that silently NULLs the key metric on "
            "valid rows fails here instead of passing every other check."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_poverty_universe IS NOT NULL "
            "AND num_poverty_universe > 0 "
            "AND num_below_poverty IS NOT NULL "
            "AND poverty_rate IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_moe_null_when_rate_null",
        "description": (
            "A margin never exists without its rate: poverty_rate_moe is "
            "NULL wherever poverty_rate is NULL (empty universe). The "
            "converse is not an invariant - a served rate carries a NULL "
            "margin when the derived margin exceeded 1.0 (the known-bad "
            "mask; see poverty_rate_moe_reconciles_with_components)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE poverty_rate IS NULL AND poverty_rate_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_moe_reconciles_with_components",
        "description": (
            "poverty_rate_moe equals the Census ratio formula recomputed from "
            "the served components (_acs.moe_ratio): with p = "
            "num_below_poverty / num_poverty_universe, a rate of exactly 0 "
            "or 1 (below = 0 or below = universe) takes the Census 0%/100% "
            "model 1.645 * sqrt(R * (1 - R) * AW / universe) with R = "
            "min(2.3 * AW / universe, 0.5) and AW the vintage's pinned "
            "Georgia average weight (a CASE on year); otherwise the addition "
            "form sqrt(MOE_below^2 + p^2 * MOE_universe^2) / universe when "
            "the exact-product test MOE_below * universe <= below * "
            "MOE_universe holds (radicand not positive), else the "
            "subtraction form. A "
            "served margin must match within 1e-9; a NULL margin on a "
            "rateable row is allowed only where the recomputed value exceeds "
            "1.0 (the known-bad mask). Rows with an empty universe or a NULL "
            "component are out of scope (covered by the co-null checks). "
            "Mirrors the shared helper: if _acs.moe_ratio's branch rule "
            "changes, re-author this check in the same change."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT poverty_rate_moe,"
            "    CASE WHEN num_below_poverty = 0"
            "              OR num_below_poverty = num_poverty_universe"
            f"     THEN {_acs.moe_boundary_proportion_sql('num_poverty_universe')}"
            "      WHEN CAST(num_below_poverty_moe AS DOUBLE)"
            "              * num_poverty_universe"
            "              <= CAST(num_below_poverty AS DOUBLE)"
            "              * num_poverty_universe_moe"
            "      THEN SQRT(POWER(CAST(num_below_poverty_moe AS DOUBLE), 2)"
            "        + POWER(CAST(num_below_poverty AS DOUBLE)"
            "                / num_poverty_universe, 2)"
            "        * POWER(num_poverty_universe_moe, 2))"
            "        / num_poverty_universe"
            "      ELSE SQRT(GREATEST("
            "        POWER(CAST(num_below_poverty_moe AS DOUBLE), 2)"
            "        - POWER(CAST(num_below_poverty AS DOUBLE)"
            "                / num_poverty_universe, 2)"
            "        * POWER(num_poverty_universe_moe, 2), 0))"
            "        / num_poverty_universe"
            "    END AS expected_moe"
            "  FROM {object}"
            "  WHERE num_poverty_universe IS NOT NULL"
            "    AND num_poverty_universe > 0"
            "    AND num_below_poverty IS NOT NULL"
            "    AND num_below_poverty_moe IS NOT NULL"
            "    AND num_poverty_universe_moe IS NOT NULL"
            ") WHERE (poverty_rate_moe IS NOT NULL"
            "         AND ABS(poverty_rate_moe - expected_moe) > 0.000000001)"
            "    OR (poverty_rate_moe IS NULL AND expected_moe <= 0.999999999)"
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
            "geography) entity carries exactly one 'all' row (B17001, the "
            "total population). The Data Explorer and MCP recommended_query "
            "pin this value by default; the overlapping race iterations can "
            "never be summed to reconstruct it."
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
    {
        "name": "county_rows_sum_to_state",
        "description": (
            "Geographic additivity: for every (year, race_iteration) the "
            "county rows' num_below_poverty and num_poverty_universe sum "
            "exactly to the state row - ACS counts at nested geographies of "
            "one vintage come from the same weighted microdata. A dropped or "
            "duplicated county, a mis-assembled FIPS, or a level mix-up in a "
            "future vintage breaks this. District rows are excluded on "
            "purpose: the Census-only SDUs with no GCD district code are "
            "dropped, so district rows are not additive to the state."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} s JOIN ("
            "SELECT year, race_iteration, "
            "SUM(num_below_poverty) AS n, SUM(num_poverty_universe) AS u "
            "FROM {object} WHERE county_fips IS NOT NULL "
            "GROUP BY year, race_iteration) c "
            "ON c.year = s.year AND c.race_iteration = s.race_iteration "
            "WHERE s.county_fips IS NULL AND s.district_code IS NULL "
            "AND s.tract_geoid IS NULL "
            "AND (s.num_below_poverty <> c.n OR s.num_poverty_universe <> c.u)"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_rows_sum_to_state",
        "description": (
            "Geographic additivity at tract grain: for every (year, "
            "race_iteration) the tract rows' num_below_poverty and "
            "num_poverty_universe sum exactly to the state row (all 2,796 "
            "2020-vintage tracts tile the state). A dropped or duplicated "
            "tract or a mis-assembled GEOID breaks this. District rows are "
            "excluded (see county_rows_sum_to_state)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} s JOIN ("
            "SELECT year, race_iteration, "
            "SUM(num_below_poverty) AS n, SUM(num_poverty_universe) AS u "
            "FROM {object} WHERE tract_geoid IS NOT NULL "
            "GROUP BY year, race_iteration) c "
            "ON c.year = s.year AND c.race_iteration = s.race_iteration "
            "WHERE s.county_fips IS NULL AND s.district_code IS NULL "
            "AND s.tract_geoid IS NULL "
            "AND (s.num_below_poverty <> c.n OR s.num_poverty_universe <> c.u)"
        ),
        "mustBe": 0,
    },
]

# Topic-specific caveats FIRST (compose_limitations): Data Talk grounds on a
# 500-char sentence-truncated prefix, so the load-bearing prose must lead —
# the iteration-overlap caveat is the analytically dangerous one here.
LIMITATIONS = _acs.compose_limitations(
    "Race/ethnicity is served on the topic-specific race_iteration column, "
    "NOT the shared demographic axis, because the Census race-iteration "
    "tables OVERLAP: 'white' is White alone NOT Hispanic (B17001H) and "
    "'hispanic' is Hispanic of any race (B17001I), but the remaining groups "
    "are race-ALONE iterations (B17001B-G) that INCLUDE Hispanic members - "
    "a Hispanic Black person is counted in both 'hispanic' and 'black'. The "
    "demographics dimension promises mutually exclusive categories, which "
    "these rows cannot honor (the Census publishes no other non-Hispanic "
    "poverty splits), so the split below-poverty counts never sum to the "
    "'all' row and must not be added across race_iteration values; 'all' "
    "(B17001) is the total population and is the default pin. "
    "population_by_race (B03002) IS mutually exclusive and stays on "
    "demographic. Universe: the population for whom "
    "poverty status is determined, which EXCLUDES most group quarters "
    "(college dorms, prisons, military barracks) - material in counties "
    "with large institutional populations. A NULL poverty_rate at tract "
    "grain almost always means the race iteration's poverty universe is "
    "estimated at 0 in that tract: no one in the group was sampled there, "
    "which is not proof there are none (and not suppression); the universe "
    "count on the row says which. "
    "ACS poverty is NOT the same construct as GOSA's 'economically "
    "disadvantaged' (a program-eligibility flag) - related, not "
    "equivalent. poverty_rate_moe is derived from the published count "
    "margins with the Census ratio formula (addition-form fallback whenever "
    "the subtraction form's radicand is not positive, so a served margin is "
    "never zero; a 0 or 100 percent rate takes the Census's own model margin "
    "for such estimates); a degenerate small-sample margin above 1.0 is set "
    "to NULL."
)


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> tidy long rows for its (vintage, level)."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)

    expected = [
        f"{t}_{c}{s}"
        for t in ITERATION_BY_TABLE
        for c in ("001", "002")
        for s in ("E", "M")
    ]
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
                pl.col(f"{table}_002E")
                .cast(pl.Int64, strict=True)
                .alias("num_below_poverty"),
                pl.col(f"{table}_002M")
                .cast(pl.Int64, strict=True)
                .alias("num_below_poverty_moe"),
                pl.col(f"{table}_001E")
                .cast(pl.Int64, strict=True)
                .alias("num_poverty_universe"),
                pl.col(f"{table}_001M")
                .cast(pl.Int64, strict=True)
                .alias("num_poverty_universe_moe"),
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

    # Sentinels first (counts), then derive the rate + its MOE from the
    # cleaned components so a masked component can never fabricate a rate.
    long = _acs.null_sentinels(
        long,
        [
            "num_below_poverty",
            "num_below_poverty_moe",
            "num_poverty_universe",
            "num_poverty_universe_moe",
        ],
        manifest,
        vintage,
    )
    num = pl.col("num_below_poverty").cast(pl.Float64)
    den = pl.col("num_poverty_universe").cast(pl.Float64)
    long = long.with_columns(
        pl.when(den.is_null() | (den == 0) | num.is_null())
        .then(None)
        .otherwise(num / den)
        .alias("poverty_rate"),
        _acs.moe_ratio(
            num,
            den,
            pl.col("num_below_poverty_moe").cast(pl.Float64),
            pl.col("num_poverty_universe_moe").cast(pl.Float64),
            avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
        ).alias("poverty_rate_moe"),
    )
    return _acs.null_moe_over_one(long, ["poverty_rate_moe"], manifest, vintage)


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
        combined, DEDUP_KEYS, sort_col="num_poverty_universe"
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
            "Poverty status by Census race/ethnicity iteration from the "
            "American Community Survey 5-year estimates (table B17001 and "
            "its race iterations B17001B-I), for Georgia at state, county, school "
            "district, and census tract geography, vintages 2020-2024: the "
            "share of people below the federal poverty line, with the "
            "underlying counts and 90 percent margins of error."
        ),
        title="Poverty (ACS)",
        summary=(
            "The share of people living below the poverty line in each "
            "Georgia community, overall and by race/ethnicity - American "
            "Community Survey 5-year estimates down to the census-tract "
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
                    "2020-2024 survey period. Consecutive vintages overlap."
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
                    "Census race-iteration table; the groups overlap, so "
                    "never sum them - 'all' is the total."
                ),
                "description": (
                    "Census race-iteration table membership (topic-specific "
                    "categorical - NOT the shared demographic axis and no FK "
                    "to the demographics dimension). 'all' = the total "
                    "population with poverty status determined (B17001); "
                    "'white' = White alone, not Hispanic or Latino (iteration "
                    "H); 'hispanic' = Hispanic or Latino of any race "
                    "(iteration I); 'black', 'native_american', 'asian', "
                    "'pacific_islander', 'other', 'multiracial' = the "
                    "race-alone iterations B-G, which INCLUDE Hispanic "
                    "members. The iterations OVERLAP and are NOT mutually "
                    "exclusive (a Hispanic Black person is in both 'hispanic' "
                    "and 'black'), so the rows never sum to 'all' and must "
                    "not be added across this column."
                ),
            },
            {
                "name": "poverty_rate",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.1339,
                "short_description": "Share below the federal poverty line.",
                "description": (
                    "People below the federal poverty line as a share of "
                    "those with poverty status determined (0-1), derived as "
                    "num_below_poverty / num_poverty_universe. NULL when the "
                    "category's universe estimate is 0 in the geography (no "
                    "one sampled - not proof there are none). Not the "
                    "same construct as school data's 'economically "
                    "disadvantaged'."
                ),
            },
            {
                "name": "poverty_rate_moe",
                "type": "float64",
                "unit": "proportion",
                "null_meaning": (
                    "No margin derivable: a component margin was masked, "
                    "the universe is zero, or the derived margin exceeded "
                    "1.0 (degenerate small-sample cell, e.g. a one-person "
                    "cell whose numerator equals its denominator; a 0 or "
                    "100 percent rate's model margin exceeds 1.0 only on a "
                    "universe of 12 people or fewer)."
                ),
                "description": (
                    "90 percent margin of error for poverty_rate, derived "
                    "from the published count margins with the Census ratio "
                    "formula: the subtraction form, with the Census "
                    "addition-form fallback whenever the radicand is not "
                    "positive, so a served margin is always greater than "
                    "zero. "
                    "A rate of exactly 0 or 1 (0 or 100 percent) instead takes the "
                    "Census's own model margin for such estimates, 1.645 * sqrt(R * "
                    "(1 - R) * AW / N) with R = min(2.3 * AW / N, 0.5), N the "
                    "denominator and AW Georgia's average survey weight for the "
                    "vintage (18 in 2020, 19 in 2021-2024): the ratio formula would "
                    "give a 0 percent rate only the zero count's margin over N, about "
                    "half the width the Census publishes. Never the headline metric."
                ),
            },
            {
                "name": "num_below_poverty",
                "type": "int64",
                "unit": "count",
                "metric_component": "numerator",
                "example": 1430012,
                "description": (
                    "People with income below the poverty level in the past "
                    "12 months (ACS estimate) - the rate's numerator."
                ),
            },
            {
                "name": "num_below_poverty_moe",
                "type": "int64",
                "unit": "count",
                "null_meaning": "The source published no margin (annotation sentinel).",
                "description": (
                    "90 percent margin of error for num_below_poverty, as published."
                ),
            },
            {
                "name": "num_poverty_universe",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 10679691,
                "description": (
                    "Population for whom poverty status is determined (ACS "
                    "estimate) - the rate's denominator. Excludes most group "
                    "quarters (dorms, prisons, barracks)."
                ),
            },
            {
                "name": "num_poverty_universe_moe",
                "type": "int64",
                "unit": "count",
                "null_meaning": "The source published no margin (annotation sentinel).",
                "description": (
                    "90 percent margin of error for num_poverty_universe, as published."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B17001?g=040XX00US13",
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
                "poverty",
                "poor",
                "poverty rate",
                "poverty line",
                "people in poverty",
                "federal poverty level",
                "low income",
                "poverty by race",
                "race",
                "living in poverty",
            ],
            "es": [
                "pobreza",
                "pobre",
                "tasa de pobreza",
                "línea de pobreza",
                "personas pobres",
                "nivel de pobreza",
                "bajos ingresos",
                "pobreza por raza",
                "raza",
                "viven en pobreza",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("poverty transform complete")


if __name__ == "__main__":
    main()
