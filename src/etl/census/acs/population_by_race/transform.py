"""Transform ACS B03002 bronze into the population_by_race gold fact table.

One row per year x geography x demographic with `population_count` (+ its
90%% MOE sibling) at four detail levels: state / county / district / tract.
Single era: the bronze is a pinned-variable API pull with one schema per
level for every vintage (2020-2024, decision D9), so no column-based era
detection applies — schema drift hard-fails via ``require_columns`` instead.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- The nine B03002 estimate cells map 1:1 onto canonical demographic keys via
  the pinned ``DEMOGRAPHIC_BY_VARIABLE`` table (label normalization does not
  apply — the bronze categorical IS the variable id); the map is recorded on
  the manifest for 100%% review coverage.
- Metric casts use ``strict=True`` deliberately (the §3 ``strict=False``
  convention exists for textual suppression markers; this source is verified
  all-numeric, so a non-numeric cell is schema drift and must hard-fail,
  not silently NULL).
- ACS annotation sentinels (only -555555555 "controlled estimate" observed)
  -> NULL + ``manifest.record_masked``.
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart + the "Remainder of Georgia" pseudo-entry are
  dropped and documented).

Usage:
    uv run python -m src.etl.census.acs.population_by_race.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.population_by_race.download import DEMOGRAPHIC_BY_VARIABLE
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

TOPIC = "population_by_race"
BRONZE_DIR = Path("data/bronze/census/acs/population_by_race")
GOLD_DIR = Path("data/gold/census/population_by_race")

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "demographic",
    "population_count",
    "population_count_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    "population_count": pl.Int64,
    "population_count_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["population_count", "population_count_moe"]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid", "demographic"]

# deduplicate_by_levels keys: geography keys per level + the demographic axis.
DEDUP_KEYS = {
    level: keys + ["demographic"] for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

QUALITY_CHECKS = [
    {
        "name": "race_partition_sums_to_all",
        "description": (
            "B03002 is a strict partition: the eight non-'all' demographic "
            "counts sum exactly to the 'all' row per year x geography "
            "(NULL-guarded; no tolerance - the source publishes exact "
            "partitions)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, district_code, tract_geoid,"
            "    MAX(CASE WHEN demographic = 'all' THEN population_count END)"
            "      AS total,"
            "    SUM(CASE WHEN demographic <> 'all' THEN population_count END)"
            "      AS parts,"
            "    COUNT(CASE WHEN demographic <> 'all'"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, county_fips, district_code, tract_geoid"
            ") WHERE total IS NOT NULL AND null_parts = 0"
            "  AND parts IS NOT NULL AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "nine_demographic_rows_per_geography",
        "description": (
            "Shape the partition check assumes: every year x geography "
            "carries exactly nine demographic rows and exactly one non-NULL "
            "'all' total, so a masked or missing total surfaces as a "
            "failure instead of a silently skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, district_code, tract_geoid,"
            "    COUNT(*) AS n,"
            "    COUNT(CASE WHEN demographic = 'all'"
            "          AND population_count IS NOT NULL THEN 1 END) AS n_total"
            "  FROM {object}"
            "  GROUP BY year, county_fips, district_code, tract_geoid"
            ") WHERE n <> 9 OR n_total <> 1"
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
    "Race categories are mutually exclusive and sum exactly to the 'all' "
    "row: 'hispanic' is Hispanic or Latino of any race, and every other "
    "category is the not-Hispanic 'alone' group ('other' = some other race "
    "alone; 'multiracial' = two or more races). A NULL population_count_moe "
    "next to a present estimate means a controlled estimate (fixed to "
    "official population totals, no sampling error published) - it is not "
    "suppression of the estimate itself. Census race/ethnicity is "
    "self-reported and differs from administrative race capture in school "
    "and justice data - related, not equivalent."
)


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> tidy long rows for its (vintage, level)."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)

    expected = [f"{var}{s}" for var in DEMOGRAPHIC_BY_VARIABLE for s in ("E", "M")]
    _acs.require_columns(df, expected, path.name)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    # Unpivot the nine pinned E/M pairs to tidy long format. strict=True on
    # purpose - see the module docstring.
    frames = []
    for var, demographic in DEMOGRAPHIC_BY_VARIABLE.items():
        frames.append(
            df.select(
                pl.lit(vintage, dtype=pl.Int32).alias("year"),
                pl.col("county_fips"),
                pl.col("district_code"),
                pl.col("tract_geoid"),
                pl.lit(var).alias("_variable"),
                pl.lit(demographic).alias("demographic"),
                pl.col(f"{var}E").cast(pl.Int64, strict=True).alias("population_count"),
                pl.col(f"{var}M")
                .cast(pl.Int64, strict=True)
                .alias("population_count_moe"),
                pl.col("detail_level"),
            )
        )
    long = pl.concat(frames)

    manifest.record_categorical(
        column="demographic",
        map_dict=DEMOGRAPHIC_BY_VARIABLE,
        bronze_series=long["_variable"],
        gold_series=long["demographic"],
    )
    long = long.drop("_variable")

    return _acs.null_sentinels(long, METRIC_COLUMNS, manifest, vintage)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames: list[pl.DataFrame] = []
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path.name}")
        vintage = int(match["vintage"])
        level = match["level"]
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
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="population_count")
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
            "Population counts by race and ethnicity from the American "
            "Community Survey 5-year estimates (detailed table B03002, "
            "Hispanic or Latino Origin by Race), for Georgia at state, "
            "county, school district, and census tract geography, vintages "
            "2020-2024. Categories are mutually exclusive (Hispanic of any "
            "race plus the not-Hispanic alone groups) and sum exactly to "
            "the total, matching the platform's canonical demographic "
            "vocabulary. Use it to compare school districts or census tracts "
            "with their county and the state on one survey. For a plain "
            "annual state or county count by race, use the Census Bureau's "
            "official estimates in resident_population_by_age_sex_race "
            "instead (its race groups have no 'some other race' group, so "
            "the two differ slightly)."
        ),
        title="Population by Race and Ethnicity (ACS)",
        summary=(
            "How many people live in each Georgia community, broken down by "
            "race and ethnicity - American Community Survey 5-year estimates "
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
                    "~180 standard districts via the dimension's "
                    "district_census_id."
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
                "name": "demographic",
                "type": "string",
                "nullable": False,
                "validValues": sorted(set(DEMOGRAPHIC_BY_VARIABLE.values())),
                "example": "hispanic",
                "description": (
                    "Race/ethnicity category (FK to the demographics "
                    "dimension). Mutually exclusive B03002 mapping: "
                    "'hispanic' is Hispanic or Latino of any race; every "
                    "other category is the not-Hispanic alone group; 'all' "
                    "is total population. Categories sum exactly to 'all'."
                ),
            },
            {
                "name": "population_count",
                "type": "int64",
                "unit": "count",
                "key_metric": True,
                "example": 1077,
                "null_meaning": (
                    "NULL means the Census published an annotation code "
                    "instead of an estimate for this cell (suppressed or "
                    "inapplicable); no estimate is currently masked in "
                    "vintages 2020-2024."
                ),
                "short_description": "Estimated residents in the category.",
                "description": (
                    "ACS 5-year estimate of the number of residents in the "
                    "demographic category (survey estimate, not a full "
                    "count - see population_count_moe)."
                ),
            },
            {
                "name": "population_count_moe",
                "type": "int64",
                "unit": "count",
                "null_meaning": (
                    "Controlled estimate: the value is fixed to official "
                    "population totals, so the Census publishes no sampling "
                    "error (annotation -555555555 in the source)."
                ),
                "description": (
                    "90 percent margin of error for population_count, as "
                    "published. Never the headline metric."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B03002?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        search_aliases={
            "en": [
                "race",
                "ethnicity",
                "racial makeup",
                "demographics",
                "hispanic population",
                "latino population",
                "black population",
                "diversity",
                "racial composition",
                "race by school district",
            ],
            "es": [
                "raza",
                "raza y etnia",
                "composición racial",
                "demografía",
                "población hispana",
                "población latina",
                "población negra",
                "diversidad",
                "censo",
                "raza por distrito escolar",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("population_by_race transform complete")


if __name__ == "__main__":
    main()
