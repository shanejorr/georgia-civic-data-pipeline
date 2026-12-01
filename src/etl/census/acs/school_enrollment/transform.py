"""Transform ACS B14003 bronze into the school_enrollment gold fact table.

One row per year x geography x school_type (public / private /
not_enrolled) for SCHOOL-AGE children (3-17), with the derived
`pct_of_school_age_population` (key metric), its derived MOE, and the derived component
counts. Detail levels grow with the bronze on disk: Pass A serves counties
+ states; Pass B attaches districts + tracts. Single era: pinned-variable
API pull; schema drift hard-fails via ``require_columns``.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- **Scoped to ages 3-17 by decision** - B14003's universe is population 3+,
  where adult non-enrollment would dominate the headline share.
- Type counts sum the pinned member cells over sex and the four age bands;
  the school-age denominator is the sum of ALL 24 cells (B14003 publishes
  no 3-17 total). MOEs aggregate via sqrt-sum-of-squares under the Census
  zero-estimate rule (``_acs.moe_sum(estimates=)``: of the member cells
  whose estimate is zero only the largest margin enters the sum - B14003
  at 3-17 grain is zero-dense, and summing every zero cell's margin
  overstated most served margins).
- Sentinel-null the RAW cells (Int64 strict cast first) before summing, so
  a masked cell NULL-propagates into its sums (never understates).
- `pct_of_school_age_population` = type / school-age total; its MOE uses the Census
  proportion-MOE formula with the ratio-form (addition) fallback when the
  radicand is not positive (`_acs.moe_ratio`); derived MOE > 1 -> NULL + mask.
  A share of exactly 0 or 1 takes the Census 0%/100% model margin instead
  (``avg_weight=`` the vintage's pinned ``ACS5_AVERAGE_PERSON_WEIGHT_GA``;
  school-age children are a person universe), so a share = 1.0 row (all
  tracts) and its sibling 0-of-N rows serve the same margin. Before the
  model, the 1.0 rows took the addition-form fallback sqrt(2) * MOE / N
  (the numerator and denominator margins coincide) and the served prose
  pointed readers at the sibling rows instead.

Usage:
    uv run python -m src.etl.census.acs.school_enrollment.transform
"""

from __future__ import annotations

import functools
import logging
import operator
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.school_enrollment.download import TYPE_CELLS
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

TOPIC = "school_enrollment"
BRONZE_DIR = Path("data/bronze/census/acs/school_enrollment")
GOLD_DIR = Path("data/gold/census/school_enrollment")

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "school_type",
    "pct_of_school_age_population",
    "pct_of_school_age_population_moe",
    "num_in_school_type",
    "num_in_school_type_moe",
    "num_school_age_population",
    "num_school_age_population_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "school_type": pl.Utf8,
    "pct_of_school_age_population": pl.Float64,
    "pct_of_school_age_population_moe": pl.Float64,
    "num_in_school_type": pl.Int64,
    "num_in_school_type_moe": pl.Float64,
    "num_school_age_population": pl.Int64,
    "num_school_age_population_moe": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "pct_of_school_age_population",
    "pct_of_school_age_population_moe",
    "num_in_school_type",
    "num_in_school_type_moe",
    "num_school_age_population",
    "num_school_age_population_moe",
]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid", "school_type"]

DEDUP_KEYS = {
    level: keys + ["school_type"] for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

_ALL_CELLS = [c for cells in TYPE_CELLS.values() for c in cells]

QUALITY_CHECKS = [
    {
        "name": "type_counts_partition_school_age_population",
        "description": (
            "The three school_type counts sum exactly to the school-age "
            "denominator per year x geography (the denominator is derived "
            "as that sum; NULL-guarded regression guard)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, district_code, tract_geoid,"
            "    SUM(num_in_school_type) AS parts,"
            "    MAX(num_school_age_population) AS total,"
            "    COUNT(CASE WHEN num_in_school_type IS NULL THEN 1 END)"
            "      AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, county_fips, district_code, tract_geoid"
            ") WHERE total IS NOT NULL AND null_parts = 0"
            "  AND parts IS NOT NULL AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "shares_sum_to_one",
        "description": (
            "The three enrollment shares sum to 1 per year x geography "
            "(construction-guaranteed; tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, district_code, tract_geoid,"
            "    SUM(pct_of_school_age_population) AS share_sum,"
            "    COUNT(CASE WHEN pct_of_school_age_population IS NULL THEN 1 END)"
            "      AS null_shares"
            "  FROM {object}"
            "  GROUP BY year, county_fips, district_code, tract_geoid"
            ") WHERE null_shares = 0 AND share_sum IS NOT NULL"
            "  AND ABS(share_sum - 1.0) > 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "share_reconciles_with_components",
        "description": (
            "pct_of_school_age_population equals num_in_school_type / "
            "num_school_age_population (tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE pct_of_school_age_population IS NOT NULL "
            "AND num_in_school_type IS NOT NULL "
            "AND num_school_age_population IS NOT NULL "
            "AND num_school_age_population > 0 "
            "AND ABS(pct_of_school_age_population - "
            "CAST(num_in_school_type AS DOUBLE) / num_school_age_population) "
            "> 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "share_null_iff_zero_school_age_population",
        "description": (
            "Co-null rule for the key metric's documented NULL semantics: "
            "pct_of_school_age_population is NULL exactly when the geography's "
            "school-age population estimate is 0 or NULL (a 0 means no "
            "school-age child was sampled there, not proof there are none) - "
            "never a NULL share over a positive denominator, and "
            "never a served share over an empty one. share_reconciles_with_"
            "components inspects only non-NULL shares, so this closes the "
            "NULL side."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE (pct_of_school_age_population IS NULL) "
            "<> (num_school_age_population IS NULL "
            "OR num_school_age_population = 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "type_count_within_school_age_population",
        "description": (
            "A school_type count never exceeds the school-age denominator "
            "(strict subset invariant)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_in_school_type IS NOT NULL "
            "AND num_school_age_population IS NOT NULL "
            "AND num_in_school_type > num_school_age_population"
        ),
        "mustBe": 0,
    },
    {
        "name": "type_moe_within_school_age_population_moe",
        "description": (
            "A school_type margin never exceeds the school-age denominator "
            "margin (the 8 member cells are a subset of the 24)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_in_school_type_moe IS NOT NULL "
            "AND num_school_age_population_moe IS NOT NULL "
            "AND num_in_school_type_moe > num_school_age_population_moe"
        ),
        "mustBe": 0,
    },
    {
        "name": "school_age_population_constant_per_geography",
        "description": (
            "The school-age denominator is repeated on each school_type row "
            "of a year x geography, so it never takes two distinct values "
            "within one group."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, district_code, tract_geoid,"
            "    COUNT(DISTINCT num_school_age_population) AS n"
            "  FROM {object}"
            "  GROUP BY year, county_fips, district_code, tract_geoid"
            ") WHERE n > 1"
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
]

# Topic-specific caveats FIRST (compose_limitations): Data Talk grounds on a
# 500-char sentence-truncated prefix, so the load-bearing prose must lead.
LIMITATIONS = _acs.compose_limitations(
    "Universe: SCHOOL-AGE children (ages 3-17) by deliberate scoping - the "
    "source table covers population 3+, where adult non-enrollment would "
    "dominate the not_enrolled share. The public/private split is the "
    "Census school-type split (nursery through college), not K-12 "
    "enrollment specifically: a 16-year-old enrolled in college counts in "
    "public or private per their institution. not_enrolled is concentrated "
    "among 3-4-year-olds (pre-K non-attendance). The school-age denominator "
    "and its margin are derived by aggregating the 24 source cells (the "
    "table publishes no 3-17 total), so the count margins are "
    "sqrt-sum-of-squares approximations applying the Census zero-estimate "
    "rule (of the member cells whose estimate is zero, only the largest "
    "margin enters the sum); share margins use the Census proportion-MOE "
    "formula (ratio-form fallback when the radicand is not positive; a 0 or "
    "100 percent share takes the Census's own model margin for such "
    "estimates), and a margin above 1.0 is NULLed."
)


def _sum_cells(cells: list[str], suffix: str) -> pl.Expr:
    """NULL-propagating sum of member cells (never understate a masked sum)."""
    return functools.reduce(operator.add, (pl.col(f"{c}{suffix}") for c in cells))


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> tidy long rows for its (vintage, level)."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)

    expected = [f"{c}{s}" for c in _ALL_CELLS for s in ("E", "M")]
    _acs.require_columns(df, expected, path.name)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    # Cast the raw cells (strict=True - see module docstring), then
    # sentinel-null them BEFORE any summation.
    df = df.with_columns(
        pl.col(f"{c}{s}").cast(pl.Int64, strict=True)
        for c in _ALL_CELLS
        for s in ("E", "M")
    )
    df = _acs.null_sentinels(
        df, [f"{c}{s}" for c in _ALL_CELLS for s in ("E", "M")], manifest, vintage
    )

    # Derived denominator: the sum of all 24 cells (no published 3-17 total).
    df = df.with_columns(
        _sum_cells(_ALL_CELLS, "E").alias("num_school_age_population"),
        _acs.moe_sum(
            *[f"{c}M" for c in _ALL_CELLS],
            estimates=[f"{c}E" for c in _ALL_CELLS],
        ).alias("num_school_age_population_moe"),
    )

    frames = []
    for school_type, cells in TYPE_CELLS.items():
        frames.append(
            df.select(
                pl.lit(vintage, dtype=pl.Int32).alias("year"),
                pl.col("county_fips"),
                pl.col("district_code"),
                pl.col("tract_geoid"),
                pl.lit("+".join(cells)).alias("_cells"),
                pl.lit(school_type).alias("school_type"),
                _sum_cells(cells, "E").alias("num_in_school_type"),
                _acs.moe_sum(
                    *[f"{c}M" for c in cells], estimates=[f"{c}E" for c in cells]
                ).alias("num_in_school_type_moe"),
                pl.col("num_school_age_population"),
                pl.col("num_school_age_population_moe"),
                pl.col("detail_level"),
            )
        )
    long = pl.concat(frames)

    manifest.record_categorical(
        column="school_type",
        map_dict={"+".join(cells): t for t, cells in TYPE_CELLS.items()},
        bronze_series=long["_cells"],
        gold_series=long["school_type"],
    )
    long = long.drop("_cells")

    num = pl.col("num_in_school_type").cast(pl.Float64)
    den = pl.col("num_school_age_population").cast(pl.Float64)
    long = long.with_columns(
        pl.when(den.is_null() | (den == 0) | num.is_null())
        .then(None)
        .otherwise(num / den)
        .alias("pct_of_school_age_population"),
        _acs.moe_ratio(
            num,
            den,
            pl.col("num_in_school_type_moe"),
            pl.col("num_school_age_population_moe"),
            avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
        ).alias("pct_of_school_age_population_moe"),
    )
    return _acs.null_moe_over_one(
        long, ["pct_of_school_age_population_moe"], manifest, vintage
    )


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
        combined, DEDUP_KEYS, sort_col="num_in_school_type"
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
            "School enrollment of school-age children (ages 3-17) from the "
            "American Community Survey 5-year estimates (detailed table "
            "B14003), for Georgia at state, county, school district, and "
            "census tract geography, vintages 2020-2024: the share of "
            "children enrolled in public school, private school, or not "
            "enrolled, with the underlying counts and margins of error."
        ),
        title="School Enrollment of Children (ACS)",
        summary=(
            "Where each Georgia community's school-age children (3-17) go "
            "to school - public, private, or not enrolled - American "
            "Community Survey 5-year shares down to the census-tract level."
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
                "name": "school_type",
                "type": "string",
                "nullable": False,
                "validValues": sorted(TYPE_CELLS),
                "example": "public",
                "description": (
                    "Enrollment status of school-age children (3-17): "
                    "enrolled in public school, enrolled in private school, "
                    "or not enrolled. The Census type split covers nursery "
                    "school through college, not K-12 specifically. The "
                    "three types partition the school-age population."
                ),
            },
            {
                "name": "pct_of_school_age_population",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.773,
                "short_description": (
                    "Share of school-age children in this enrollment type."
                ),
                "description": (
                    "Children aged 3-17 in this school_type as a share of "
                    "the school-age population (0-1), derived as "
                    "num_in_school_type / num_school_age_population. NULL "
                    "when the geography's school-age population estimate is "
                    "0: no school-age child was sampled there, which is not "
                    "proof there are none (and not suppression)."
                ),
            },
            {
                "name": "pct_of_school_age_population_moe",
                "type": "float64",
                "unit": "proportion",
                "null_meaning": (
                    "No margin derivable: a component margin was masked, "
                    "the school-age population is zero, or the derived "
                    "margin exceeded 1.0 - a 90 percent half-width wider "
                    "than the whole 0-1 scale. Of the 57 masked rows in "
                    "2020-2024, 47 are shares of exactly 0 or 1 in tracts "
                    "with 12 or fewer school-age children, where even the "
                    "Census's own model margin for such estimates exceeds "
                    "1.0, and 10 are very small cells whose aggregated count "
                    "margins (already under the Census zero-estimate rule) "
                    "dwarf the counts."
                ),
                "description": (
                    "90 percent margin of error for pct_of_school_age_population, "
                    "derived from the two aggregated count margins (each built "
                    "under the Census zero-estimate rule) with the Census "
                    "proportion-MOE formula, falling back to the ratio-form "
                    "(addition) formula whenever the radicand is not positive; "
                    "a margin above 1.0 is NULLed. A share of exactly 0 or 1 "
                    "(0 or 100 percent) instead takes the Census's own model "
                    "margin for such estimates, 1.645 * sqrt(R * (1 - R) * AW "
                    "/ N) with R = min(2.3 * AW / N, 0.5), N the school-age "
                    "population and AW Georgia's average survey weight for "
                    "the vintage (18 in 2020, 19 in 2021-2024): the proportion "
                    "formula would give a 0 percent share only the zero "
                    "count's margin over N, about half the width the Census "
                    "publishes, and degenerates at 1.0, where the numerator "
                    "and denominator margins coincide. So when a geography's "
                    "entire school-age population sits in one school_type "
                    "(share exactly 1.0; 418 tract rows in 2020-2024), that "
                    "row and its sibling rows (0 of N children) serve the "
                    "same margin, as MOE(p) = MOE(1 - p) requires. Never the "
                    "headline metric."
                ),
            },
            {
                "name": "num_in_school_type",
                "type": "int64",
                "unit": "count",
                "metric_component": "numerator",
                "example": 1678235,
                "description": (
                    "Children aged 3-17 in this school_type (sum of the "
                    "pinned B14003 sex x age cells) - the share's numerator."
                ),
            },
            {
                "name": "num_in_school_type_moe",
                "type": "float64",
                "unit": "count",
                "null_meaning": (
                    "A member-cell margin was masked (annotation sentinel), "
                    "so no aggregate margin is derivable."
                ),
                "description": (
                    "90 percent margin of error for num_in_school_type: "
                    "sqrt-sum-of-squares over the member cells' published "
                    "margins under the Census zero-estimate rule (of the "
                    "member cells whose estimate is zero, only the largest "
                    "margin enters the sum)."
                ),
            },
            {
                "name": "num_school_age_population",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 2170967,
                "description": (
                    "Children aged 3-17 (sum of all 24 pinned B14003 cells; "
                    "the table publishes no 3-17 total) - the share's "
                    "denominator, repeated on each school_type row."
                ),
            },
            {
                "name": "num_school_age_population_moe",
                "type": "float64",
                "unit": "count",
                "null_meaning": (
                    "A member-cell margin was masked (annotation sentinel), "
                    "so no aggregate margin is derivable."
                ),
                "description": (
                    "90 percent margin of error for "
                    "num_school_age_population: sqrt-sum-of-squares "
                    "approximation over all 24 member cells under the Census "
                    "zero-estimate rule (of the member cells whose estimate "
                    "is zero, only the largest margin enters the sum)."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B14003?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        search_aliases={
            "en": [
                "kids in school",
                "private school share",
                "public school share",
                "children not in school",
                "out-of-school children",
                "school-age children",
                "enrollment",
                "kids not enrolled",
            ],
            "es": [
                "niños en la escuela",
                "escuela privada",
                "escuela pública",
                "niños sin escuela",
                "niños en edad escolar",
                "matrícula",
                "inscripción",
                "niños no inscritos",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("school_enrollment transform complete")


if __name__ == "__main__":
    main()
