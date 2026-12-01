"""Transform ACS B23025 bronze into the employment gold fact table.

One row per year x geography with the derived `unemployment_rate` (key
metric), its derived MOE, and the published numerator/denominator counts
(+ their MOEs). Detail levels grow with the bronze present on disk: Pass A
serves counties + states; Pass B attaches districts + tracts. Single era:
pinned-variable API pull; schema drift hard-fails via ``require_columns``.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- `unemployment_rate` = unemployed / civilian labor force (0-1), NULL when
  the denominator is 0 or NULL (uninhabited / group-quarters-only tracts).
- `unemployment_rate_moe` uses the Census ratio formula (`_acs.moe_ratio`,
  negative-radicand fallback); a rate of exactly 0 or 1 takes the Census
  0%/100% model margin instead (``avg_weight=`` the vintage's pinned
  ``ACS5_AVERAGE_PERSON_WEIGHT_GA``; the civilian labor force is a person
  universe); a computed MOE > 1 is NULLed as known-bad.
- Metric casts use ``strict=True`` deliberately (verified all-numeric
  source; a non-numeric cell is schema drift, not suppression).
- ACS annotation sentinels -> NULL + ``manifest.record_masked``.

Usage:
    uv run python -m src.etl.census.acs.employment.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.employment.download import COMPONENT_VARIABLES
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

TOPIC = "employment"
BRONZE_DIR = Path("data/bronze/census/acs/employment")
GOLD_DIR = Path("data/gold/census/employment")

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "unemployment_rate",
    "unemployment_rate_moe",
    "num_unemployed",
    "num_unemployed_moe",
    "num_civilian_labor_force",
    "num_civilian_labor_force_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "unemployment_rate": pl.Float64,
    "unemployment_rate_moe": pl.Float64,
    "num_unemployed": pl.Int64,
    "num_unemployed_moe": pl.Int64,
    "num_civilian_labor_force": pl.Int64,
    "num_civilian_labor_force_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "unemployment_rate",
    "unemployment_rate_moe",
    "num_unemployed",
    "num_unemployed_moe",
    "num_civilian_labor_force",
    "num_civilian_labor_force_moe",
]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid"]

QUALITY_CHECKS = [
    {
        "name": "rate_reconciles_with_components",
        "description": (
            "unemployment_rate equals num_unemployed / "
            "num_civilian_labor_force (tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE unemployment_rate IS NOT NULL "
            "AND num_unemployed IS NOT NULL "
            "AND num_civilian_labor_force IS NOT NULL "
            "AND num_civilian_labor_force > 0 "
            "AND ABS(unemployment_rate - "
            "CAST(num_unemployed AS DOUBLE) / num_civilian_labor_force) "
            "> 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "unemployed_within_labor_force",
        "description": (
            "The unemployed count never exceeds the civilian labor force "
            "(strict subset invariant)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_unemployed IS NOT NULL "
            "AND num_civilian_labor_force IS NOT NULL "
            "AND num_unemployed > num_civilian_labor_force"
        ),
        "mustBe": 0,
    },
    {
        "name": "unemployment_rate_null_iff_no_valid_components",
        "description": (
            "Co-null rule in both directions: unemployment_rate is NULL "
            "exactly where the civilian labor force is zero/NULL or the "
            "unemployed count is NULL (the transform's nulling rule, made "
            "enforceable at rest), and never NULL on a populated cell."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE (unemployment_rate IS NULL) != "
            "(num_civilian_labor_force IS NULL "
            "OR num_civilian_labor_force = 0 "
            "OR num_unemployed IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "unemployment_rate_moe_positive_when_present",
        "description": (
            "A served unemployment_rate_moe is strictly positive. The Census "
            "ratio formula's subtraction form returns exactly 0 when the "
            "unemployed count equals the labor force with equal published "
            "margins (a zero radicand - e.g. a one-person tract cell), which "
            "would assert zero sampling uncertainty on a cell whose own "
            "components carry margins; the transform serves the Census's "
            "own 0%/100% model margin for every rate of exactly 0 or 1 "
            "instead, applies the addition-form fallback to any other "
            "non-positive radicand (and NULLs results above 1.0), so no "
            "margin at rest may be zero or negative."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE unemployment_rate_moe IS NOT NULL "
            "AND unemployment_rate_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "unemployment_rate_moe_null_when_rate_null",
        "description": (
            "A margin never exists without its rate: unemployment_rate_moe "
            "is NULL wherever unemployment_rate is NULL (empty or masked "
            "labor force). The converse is not an invariant - a served rate "
            "may carry a NULL margin when the derived margin exceeded 1.0 "
            "or a component margin was masked."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE unemployment_rate IS NULL "
            "AND unemployment_rate_moe IS NOT NULL"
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
    "Universe: population 16 years and over; the denominator is the "
    "CIVILIAN labor force (armed forces excluded). ACS unemployment is a "
    "5-year survey average - related to but NOT the official BLS LAUS "
    "county unemployment series, and the 2020-2024 vintages pool the COVID "
    "years. unemployment_rate_moe is derived from the published count MOEs "
    "with the Census ratio formula (a 0 or 100 percent rate takes the "
    "Census's own model margin for such estimates); a degenerate "
    "small-sample margin above 1.0 is set to NULL."
)

_CLF = COMPONENT_VARIABLES["civilian_labor_force"]
_UNEMP = COMPONENT_VARIABLES["unemployed"]


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> gold-shaped rows for its (vintage, level)."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)

    expected = [f"{v}{s}" for v in COMPONENT_VARIABLES.values() for s in ("E", "M")]
    _acs.require_columns(df, expected, path.name)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    out = df.select(
        pl.lit(vintage, dtype=pl.Int32).alias("year"),
        pl.col("county_fips"),
        pl.col("district_code"),
        pl.col("tract_geoid"),
        pl.col(f"{_UNEMP}E").cast(pl.Int64, strict=True).alias("num_unemployed"),
        pl.col(f"{_UNEMP}M").cast(pl.Int64, strict=True).alias("num_unemployed_moe"),
        pl.col(f"{_CLF}E")
        .cast(pl.Int64, strict=True)
        .alias("num_civilian_labor_force"),
        pl.col(f"{_CLF}M")
        .cast(pl.Int64, strict=True)
        .alias("num_civilian_labor_force_moe"),
        pl.col("detail_level"),
    )
    # Sentinels first (counts), then derive the rate + its MOE from the
    # cleaned components so a masked component can never fabricate a rate.
    out = _acs.null_sentinels(
        out,
        [
            "num_unemployed",
            "num_unemployed_moe",
            "num_civilian_labor_force",
            "num_civilian_labor_force_moe",
        ],
        manifest,
        vintage,
    )
    num = pl.col("num_unemployed").cast(pl.Float64)
    den = pl.col("num_civilian_labor_force").cast(pl.Float64)
    out = out.with_columns(
        pl.when(den.is_null() | (den == 0) | num.is_null())
        .then(None)
        .otherwise(num / den)
        .alias("unemployment_rate"),
        _acs.moe_ratio(
            num,
            den,
            pl.col("num_unemployed_moe").cast(pl.Float64),
            pl.col("num_civilian_labor_force_moe").cast(pl.Float64),
            avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
        ).alias("unemployment_rate_moe"),
    )
    return _acs.null_moe_over_one(out, ["unemployment_rate_moe"], manifest, vintage)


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
        combined, _acs.GEO_KEYS_BY_DETAIL, sort_col="num_civilian_labor_force"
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
            "Unemployment from the American Community Survey 5-year "
            "estimates (detailed table B23025, Employment Status for the "
            "Population 16 Years and Over), for Georgia at state, county, "
            "school district, and census tract geography, vintages "
            "2020-2024: the unemployed share of the civilian labor force, "
            "with the underlying counts and 90 percent margins of error."
        ),
        title="Unemployment (ACS)",
        summary=(
            "The share of each Georgia community's civilian labor force "
            "that is unemployed - American Community Survey 5-year "
            "averages down to the census-tract level."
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
                "name": "unemployment_rate",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.0513,
                "short_description": "Unemployed share of the civilian labor force.",
                "description": (
                    "Unemployed residents as a share of the civilian labor "
                    "force (0-1), derived as num_unemployed / "
                    "num_civilian_labor_force. NULL when the geography has "
                    "no civilian labor force. A 5-year survey average - not "
                    "the official BLS LAUS series."
                ),
            },
            {
                "name": "unemployment_rate_moe",
                "type": "float64",
                "unit": "proportion",
                "null_meaning": (
                    "No margin derivable: a component margin was not "
                    "published, the labor force is zero, or the derived "
                    "margin exceeded 1.0 (degenerate small-sample cell; a 0 "
                    "or 100 percent rate's model margin exceeds 1.0 only on "
                    "a labor force of 12 people or fewer)."
                ),
                "description": (
                    "90 percent margin of error for unemployment_rate, "
                    "derived from the published count margins with the "
                    "Census ratio formula. "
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
                "name": "num_unemployed",
                "type": "int64",
                "unit": "count",
                "metric_component": "numerator",
                "example": 282204,
                "description": (
                    "Unemployed civilians 16 and over (ACS estimate) - the "
                    "rate's numerator."
                ),
            },
            {
                "name": "num_unemployed_moe",
                "type": "int64",
                "unit": "count",
                "null_meaning": "The source published no margin (annotation sentinel).",
                "description": (
                    "90 percent margin of error for num_unemployed, as published."
                ),
            },
            {
                "name": "num_civilian_labor_force",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 5496061,
                "description": (
                    "Civilian labor force 16 and over (ACS estimate) - the "
                    "rate's denominator. Armed forces excluded."
                ),
            },
            {
                "name": "num_civilian_labor_force_moe",
                "type": "int64",
                "unit": "count",
                "null_meaning": "The source published no margin (annotation sentinel).",
                "description": (
                    "90 percent margin of error for num_civilian_labor_force, "
                    "as published."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B23025?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        search_aliases={
            "en": [
                "jobless",
                "jobless rate",
                "unemployment rate",
                "unemployed",
                "out of work",
                "looking for work",
                "people without jobs",
                "labor force",
                "employment status",
                "jobs",
            ],
            "es": [
                "desempleo",
                "tasa de desempleo",
                "desempleados",
                "sin empleo",
                "sin trabajo",
                "buscan trabajo",
                "fuerza laboral",
                "situación laboral",
                "empleo",
                "trabajo",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("employment transform complete")


if __name__ == "__main__":
    main()
