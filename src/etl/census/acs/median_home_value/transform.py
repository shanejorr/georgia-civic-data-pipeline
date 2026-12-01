"""Transform ACS B25077 bronze into the median_home_value gold fact table.

One row per year x geography with `median_home_value` (+ its 90%% MOE
sibling). Detail levels grow with the bronze present on disk: Pass A serves
counties + states; Pass B attaches districts + tracts (the transform is
level-agnostic — it processes whatever `acs5_*_{level}_b*.json` files
exist). Single era: pinned-variable API pull; schema drift hard-fails via
``require_columns``.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- Metric casts use ``strict=True`` deliberately (verified all-numeric
  source; a non-numeric cell is schema drift, not suppression).
- ACS annotation sentinels (e.g. -666666666 "median cannot be computed" on
  thin tract markets) -> NULL + ``manifest.record_masked``.
- Jam values are PRESERVED (extreme-but-real): 2000001 = "$2,000,000 or
  more" (top-code), 9999 = "$9,999 or less" (bottom-code).

Usage:
    uv run python -m src.etl.census.acs.median_home_value.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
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

TOPIC = "median_home_value"
BRONZE_DIR = Path("data/bronze/census/acs/median_home_value")
GOLD_DIR = Path("data/gold/census/median_home_value")

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "median_home_value",
    "median_home_value_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "median_home_value": pl.Int64,
    "median_home_value_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["median_home_value", "median_home_value_moe"]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid"]

QUALITY_CHECKS = [
    {
        "name": "median_home_value_positive",
        "description": (
            "A published median home value is a positive dollar amount "
            "(unit currency has no auto range check; the 9999 bottom-code "
            "jam value still satisfies this)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE median_home_value IS NOT NULL AND median_home_value <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "median_home_value_moe_non_negative",
        "description": (
            "A published margin of error is never negative (unit currency "
            "has no auto range check; keeps the all-negative ACS annotation "
            "sentinel family enforceable at rest on the MOE column too)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE median_home_value_moe IS NOT NULL "
            "AND median_home_value_moe < 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "moe_null_when_median_null",
        "description": (
            "A margin of error cannot exist for a median the source could "
            "not compute: median NULL implies MOE NULL. The converse is "
            "legitimate (annotation -333333333, 'margin not appropriate', "
            "beside a published bottom-coded 9999)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE median_home_value IS NULL "
            "AND median_home_value_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "median_home_value_top_coded",
        "description": (
            "The published median is top-coded at 2000001 ('$2,000,000 or "
            "more'), so no value above that jam value can occur."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE median_home_value IS NOT NULL "
            "AND median_home_value > 2000001"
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
    "Universe: OWNER-OCCUPIED housing units only - renters' housing is "
    "invisible in this measure. Medians never sum or average across "
    "geographies. Published medians are censored at the scale ends and "
    "preserved as-is (see the jam_values listing on the column): 2000001 "
    "means '$2,000,000 or more' and 9999 means '$9,999 or less'. A NULL "
    "median means the source could not compute one; this happens only at "
    "census-tract grain (about 3 percent of tract medians across "
    "2020-2024, concentrated in tracts with very few owner-occupied "
    "units). State, county, and school-district medians publish "
    "everywhere."
)


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> gold-shaped rows for its (vintage, level)."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)

    _acs.require_columns(df, ["B25077_001E", "B25077_001M"], path.name)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    out = df.select(
        pl.lit(vintage, dtype=pl.Int32).alias("year"),
        pl.col("county_fips"),
        pl.col("district_code"),
        pl.col("tract_geoid"),
        pl.col("B25077_001E").cast(pl.Int64, strict=True).alias("median_home_value"),
        pl.col("B25077_001M")
        .cast(pl.Int64, strict=True)
        .alias("median_home_value_moe"),
        pl.col("detail_level"),
    )
    return _acs.null_sentinels(out, METRIC_COLUMNS, manifest, vintage)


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
        combined, _acs.GEO_KEYS_BY_DETAIL, sort_col="median_home_value"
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
            "Median value of owner-occupied housing units from the American "
            "Community Survey 5-year estimates (detailed table B25077), for "
            "Georgia at state, county, school district, and census tract "
            "geography, vintages 2020-2024. One dollar figure per geography "
            "per vintage with its 90 percent margin of error."
        ),
        title="Median Home Value (ACS)",
        summary=(
            "What a typical owner-occupied home is worth in each Georgia "
            "community - American Community Survey 5-year median values "
            "down to the census-tract level."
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
                "name": "median_home_value",
                "type": "int64",
                "unit": "currency",
                "key_metric": True,
                "example": 303300,
                "short_description": "Median owner-occupied home value.",
                "jam_values": [
                    {"value": 9999, "meaning": "$9,999 or less (bottom-coded)"},
                    {
                        "value": 2000001,
                        "meaning": "$2,000,000 or more (top-coded)",
                    },
                ],
                "description": (
                    "Median value of owner-occupied housing units, dollars. "
                    "Censored at the scale ends and preserved as published: "
                    "2000001 means $2,000,000 or more; 9999 means $9,999 or "
                    "less. NULL when the source could not compute a median."
                ),
            },
            {
                "name": "median_home_value_moe",
                "type": "int64",
                "unit": "currency",
                "null_meaning": (
                    "The source published no margin (annotation sentinel), "
                    "e.g. for a median it could not compute."
                ),
                "description": (
                    "90 percent margin of error for median_home_value, "
                    "dollars, as published. Never the headline metric."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B25077?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        search_aliases={
            "en": [
                "home values",
                "house prices",
                "home prices",
                "housing",
                "property values",
                "what homes are worth",
                "owner-occupied homes",
                "housing values",
                "cost of homes",
                "real estate values",
            ],
            "es": [
                "valor de la vivienda",
                "valor de casas",
                "precio de casas",
                "precio de vivienda",
                "vivienda",
                "valor de propiedades",
                "costo de vivienda",
                "casas propias",
                "valor inmobiliario",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("median_home_value transform complete")


if __name__ == "__main__":
    main()
