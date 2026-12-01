"""Transform ACS B01001 bronze into the population_by_age gold fact table.

One row per year x geography x age_bracket with `population_count` (+ its
90%% MOE sibling). Detail levels grow with the bronze present on disk: Pass A
serves counties + states; Pass B attaches districts + tracts (the transform
is level-agnostic — it processes whatever `acs5_*_{level}_b*.json` files
exist). Single era: the bronze is a pinned-variable API pull with one schema
per (level, batch) for every vintage (2020-2024, decision D9), so no
column-based era detection applies — schema drift hard-fails via
``require_columns`` instead.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- B01001 has 94 pinned value variables, so each (vintage, level) arrives as
  TWO request batches covering the same geography rows; they are joined 1:1
  on the geography component columns (`NAME` repeats in both — verified
  equal, then dropped).
- The 46 sex-by-age cells collapse into six brackets via the pinned
  ``BRACKET_CELLS`` map (summed over sex — no sex split is served); the
  `all` bracket is B01001_001 direct. The collapse is recorded on the
  manifest as joined-member-cell-list -> bracket for 100%% review coverage.
- ACS annotation sentinels (only -555555555 "controlled estimate" observed,
  MOE columns only) -> NULL + ``manifest.record_masked``, applied to the RAW
  cell columns BEFORE any bracket sum so a sentinel can never leak into a
  sum; a NULL member cell then propagates NULL into its bracket value (the
  correct known-bad behavior — sums use NULL-propagating addition, never a
  NULL-skipping horizontal sum).
- Bracket MOEs are ``_acs.moe_sum`` (sqrt-sum-of-squares) over member-cell
  MOEs with the Census zero-estimate rule (``estimates=``: of the member
  cells estimated at 0 only the largest margin enters) — non-integer, served
  as Float64, never rounded - EXCEPT under_5, 18_24 and 65_plus, which serve
  S0101's published margin (Shane, 2026-09-24). The approximation ignores the
  correlation the population controls create between B01001 cells, so it
  ran several times wider than S0101 at county level (65+ median 5.7x, 18-24
  2.1x, under 5 1.4x); the S0101 companion pull (``attach_subject``) is
  joined 1:1 on geography and its estimate must equal the bracket sum on
  every row. 5_17, 25_44 and 45_64 have no S0101 row and keep the
  approximation (conservative at county level).
- Metric casts use ``strict=True`` deliberately (the §3 ``strict=False``
  convention exists for textual suppression markers; this source is verified
  all-numeric, so a non-numeric cell is schema drift and must hard-fail,
  not silently NULL).
- District rows (Pass B): Census SDU codes map to standard-district
  ``district_code`` via ``_acs.sdu_to_district_code``.

Usage:
    uv run python -m src.etl.census.acs.population_by_age.transform
"""

from __future__ import annotations

import functools
import logging
import operator
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.population_by_age.download import (
    BRACKET_CELLS,
    SUBJECT_CELLS,
    SUBJECT_VARIABLES,
    VARIABLES,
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

TOPIC = "population_by_age"
BRONZE_DIR = Path("data/bronze/census/acs/population_by_age")
GOLD_DIR = Path("data/gold/census/population_by_age")

FILE_RE = re.compile(
    r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)
# The S0101 companion pull: one file per (vintage, level).
SUBJECT_FILE_RE = re.compile(
    r"^acs5subject_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b1\.json$"
)

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "age_bracket",
    "population_count",
    "population_count_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "age_bracket": pl.Utf8,
    "population_count": pl.Int64,
    # Float64 on purpose: moe_sum produces non-integer square roots.
    "population_count_moe": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["population_count", "population_count_moe"]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid", "age_bracket"]

# deduplicate_by_levels keys: geography keys per level + the bracket axis.
DEDUP_KEYS = {
    level: keys + ["age_bracket"] for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

# Recorded on the manifest: joined member-cell list -> bracket, giving the
# data review 100% coverage of the collapse decision (which cells were
# summed into which served bracket).
BRACKET_BY_CELLS = {
    "+".join(cells): bracket for bracket, cells in BRACKET_CELLS.items()
}

QUALITY_CHECKS = [
    {
        "name": "published_bracket_margins_are_whole",
        "description": (
            "under_5, 18_24 and 65_plus carry S0101's published margin, which "
            "the Census publishes as a whole number: a fractional margin there "
            "would mean the sqrt-sum approximation leaked in."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE age_bracket IN ('under_5', '18_24', '65_plus')"
            " AND population_count_moe IS NOT NULL"
            " AND population_count_moe <> ROUND(population_count_moe)"
        ),
        "mustBe": 0,
    },
    {
        "name": "age_brackets_sum_to_all",
        "description": (
            "B01001 age cells are a strict partition: the six non-'all' "
            "bracket counts sum exactly to the 'all' row per year x "
            "geography (NULL-guarded; no tolerance - bracket values are "
            "exact sums of source cells)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, district_code, tract_geoid,"
            "    MAX(CASE WHEN age_bracket = 'all' THEN population_count END)"
            "      AS total,"
            "    SUM(CASE WHEN age_bracket <> 'all' THEN population_count END)"
            "      AS parts,"
            "    COUNT(CASE WHEN age_bracket <> 'all'"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, county_fips, district_code, tract_geoid"
            ") WHERE total IS NOT NULL AND null_parts = 0"
            "  AND parts IS NOT NULL AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_equals_county_sum",
        "description": (
            "Geography-hierarchy partition: for every year x age_bracket the "
            "state row equals the sum of the 159 county rows exactly "
            "(NULL-guarded; the district level is excluded because two "
            "non-served SDUs are dropped)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, age_bracket,"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN population_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL"
            "          THEN population_count END) AS county_sum,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, age_bracket"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND county_sum IS NOT NULL AND county_sum <> state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_equals_tract_sum",
        "description": (
            "Geography-hierarchy partition: for every year x age_bracket x "
            "county the county row equals the sum of that county's tract "
            "rows exactly (tract_geoid prefix = county_fips; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, age_bracket,"
            "    COALESCE(county_fips, SUBSTR(tract_geoid, 1, 5)) AS cf,"
            "    MAX(CASE WHEN county_fips IS NOT NULL"
            "          THEN population_count END) AS county_total,"
            "    SUM(CASE WHEN tract_geoid IS NOT NULL"
            "          THEN population_count END) AS tract_sum,"
            "    COUNT(CASE WHEN tract_geoid IS NOT NULL"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  WHERE county_fips IS NOT NULL OR tract_geoid IS NOT NULL"
            "  GROUP BY year, age_bracket,"
            "    COALESCE(county_fips, SUBSTR(tract_geoid, 1, 5))"
            ") WHERE county_total IS NOT NULL AND null_parts = 0"
            "  AND tract_sum IS NOT NULL AND tract_sum <> county_total"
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
    "Age brackets are collapsed from the B01001 sex-by-age cells summed "
    "over sex - no sex split is served. The six non-'all' brackets are "
    "mutually exclusive and sum exactly to the 'all' row. Bracket margins "
    "of error: under_5, 18_24 and 65_plus carry the Census's own published "
    "margin from subject table S0101 (Age and Sex), whose estimate equals "
    "the bracket count; the 'all' row carries B01001's published MOE; "
    "5_17, 25_44 and 45_64, which S0101 does not publish, carry the Census "
    "sqrt-sum-of-squares approximation over member-cell MOEs, counting only "
    "the largest margin among cells estimated at zero (a non-integer "
    "float). That approximation ignores the correlation the Census's "
    "population controls create between the detailed cells, so at county "
    "level those three brackets' margins can be several times wider than "
    "the true margin (they are close at tract level); treat them as "
    "conservative. A NULL population_count_moe next "
    "to a present estimate means a controlled estimate (fixed to official "
    "population totals, no sampling error published; annotation -555555555 "
    "in the source) - either the 'all' row's own MOE or a bracket with at "
    "least one controlled member cell."
)


def attach_subject(
    df: pl.DataFrame, subject_path: Path, vintage: int, level: str, manifest
) -> pl.DataFrame:  # noqa: ANN001
    """Join the S0101 companion pull 1:1 on geography (hard-fail on any gap).

    Its ``-555555555`` margins (controlled estimates) are NULLed like the
    B01001 cells' sentinels.
    """
    subject, loss = _acs.read_acs_bronze(subject_path)
    manifest.record_read_loss(
        vintage, subject_path.name, loss["raw_rows"], loss["parsed_rows"]
    )
    manifest.record_file(
        subject_path, vintage, "acs5subject", subject.height, subject.columns
    )
    _acs.require_columns(subject, list(SUBJECT_VARIABLES), subject_path.name)
    subject = subject.with_columns(
        pl.col(c).cast(pl.Int64, strict=True) for c in SUBJECT_VARIABLES
    )
    subject = _acs.null_sentinels(subject, list(SUBJECT_VARIABLES), manifest, vintage)
    joined = df.join(
        subject.rename({"NAME": "_subject_name"}),
        on=_acs.BATCH_JOIN_KEYS[level],
        how="inner",
        validate="1:1",
    )
    if joined.height != df.height or joined.height != subject.height:
        raise ValueError(
            f"{subject_path.name}: S0101 geography differs from B01001 "
            f"({df.height} vs {subject.height} -> {joined.height})"
        )
    if joined.filter(pl.col("NAME") != pl.col("_subject_name")).height:
        raise ValueError(f"{subject_path.name}: NAME mismatch with B01001")
    return joined.drop("_subject_name")


def transform_group(
    paths: list[Path], subject_path: Path, vintage: int, level: str, manifest
) -> pl.DataFrame:  # noqa: ANN001
    """One (vintage, level) batch group -> tidy long bracket rows."""
    df = _acs.merge_batches(paths, vintage, level, manifest)
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, list(VARIABLES), paths[0].name)

    # Sentinels are NULLed on the RAW cells BEFORE any bracket sum so an
    # annotation value can never leak into a sum. strict=True on purpose -
    # see the module docstring.
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)
    df = attach_subject(df, subject_path, vintage, level, manifest)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    frames = []
    for bracket, cells in BRACKET_CELLS.items():
        if bracket == "all":
            # The total is B01001_001 direct: published estimate + published
            # MOE (cast Float64 to match the sqrt-sum bracket MOEs).
            count = pl.col("B01001_001E")
            moe = pl.col("B01001_001M").cast(pl.Float64)
        else:
            # NULL-propagating addition (never a NULL-skipping horizontal
            # sum): a NULLed controlled member cell must NULL the bracket.
            count = functools.reduce(operator.add, [pl.col(f"{c}E") for c in cells])
            if bracket in SUBJECT_CELLS:
                # S0101 publishes this age group: serve its published margin
                # (which reflects the population controls a sum of cell
                # margins ignores), after proving it counts the same people.
                cell = SUBJECT_CELLS[bracket]
                off = df.filter(
                    count.is_not_null()
                    & pl.col(f"{cell}E").is_not_null()
                    & (count != pl.col(f"{cell}E"))
                )
                if off.height:
                    raise ValueError(
                        f"{level} {vintage} {bracket}: S0101 {cell}E differs "
                        f"from the B01001 sum on {off.height} rows"
                    )
                moe = pl.col(f"{cell}M").cast(pl.Float64)
            else:
                # Census zero-estimate rule: of the member cells estimated at
                # 0, only the largest margin enters the sum.
                moe = _acs.moe_sum(
                    *[f"{c}M" for c in cells], estimates=[f"{c}E" for c in cells]
                )
        frames.append(
            df.select(
                pl.lit(vintage, dtype=pl.Int32).alias("year"),
                pl.col("county_fips"),
                pl.col("district_code"),
                pl.col("tract_geoid"),
                pl.lit("+".join(cells)).alias("_variable"),
                pl.lit(bracket).alias("age_bracket"),
                count.alias("population_count"),
                moe.alias("population_count_moe"),
                pl.col("detail_level"),
            )
        )
    long = pl.concat(frames)

    manifest.record_categorical(
        column="age_bracket",
        map_dict=BRACKET_BY_CELLS,
        bronze_series=long["_variable"],
        gold_series=long["age_bracket"],
    )
    return long.drop("_variable")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    groups: dict[tuple[int, str], list[Path]] = {}
    subjects: dict[tuple[int, str], Path] = {}
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name) or SUBJECT_FILE_RE.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path.name}")
        vintage, level = int(match["vintage"]), match["level"]
        if level not in _acs.LEVEL_TO_DETAIL:
            raise ValueError(f"{path.name}: unknown level {level!r}")
        if path.name.startswith("acs5subject_"):
            subjects[(vintage, level)] = path
        else:
            groups.setdefault((vintage, level), []).append(path)

    if not groups:
        raise RuntimeError(f"no bronze files found in {BRONZE_DIR}")
    if set(subjects) != set(groups):
        raise ValueError(
            f"S0101 files {sorted(subjects)} do not match the B01001 groups "
            f"{sorted(groups)}: run the downloader"
        )

    frames: list[pl.DataFrame] = []
    for (vintage, level), paths in sorted(groups.items()):
        logger.info(f"Processing {level} {vintage}: {[p.name for p in paths]}")
        frames.append(
            transform_group(paths, subjects[(vintage, level)], vintage, level, manifest)
        )

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))
    published = combined.filter(pl.col("age_bracket").is_in(list(SUBJECT_CELLS)))
    manifest.add_note(
        "published_bracket_margins",
        {
            "rule": (
                "under_5, 18_24 and 65_plus carry S0101's published Total-column "
                "margin (C01_002, C01_023, C01_030; its estimate equals the "
                "B01001 bracket sum on every row, asserted); the other brackets "
                "carry the sqrt-sum-of-squares approximation with the "
                "zero-estimate rule; 'all' carries B01001_001M"
            ),
            "cells": SUBJECT_CELLS,
            "rows": published.height,
            "null_moe_controlled": published["population_count_moe"].null_count(),
        },
    )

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
            "Population counts by age group from the American Community "
            "Survey 5-year estimates (detailed table B01001, Sex by Age), "
            "for Georgia at state, county, school district, and census "
            "tract geography, vintages 2020-2024. The 46 sex-by-age cells "
            "are collapsed into six school-age-aware brackets (summed over "
            "sex - no sex split is served) that are mutually exclusive and "
            "sum exactly to the total. Use it to compare school districts or "
            "census tracts with their county and the state on one survey, and "
            "for the school-age group (5-17). For a plain annual state or "
            "county population, use the Census Bureau's official estimates "
            "instead: resident_population (also cities and towns) and "
            "resident_population_by_age_sex_race (five-year age groups by "
            "sex and race)."
        ),
        title="Population by Age Group (ACS)",
        summary=(
            "How many people live in each Georgia community, broken down "
            "into six age groups - American Community Survey 5-year "
            "estimates down to the census-tract level."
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
                "name": "age_bracket",
                "type": "string",
                "nullable": False,
                "validValues": sorted(BRACKET_CELLS),
                "example": "5_17",
                "description": (
                    "Age group, collapsed from the B01001 sex-by-age cells "
                    "(summed over sex): under_5, 5_17 (school age), 18_24, "
                    "25_44, 45_64, 65_plus; 'all' is the total population. "
                    "The six brackets are mutually exclusive and sum exactly "
                    "to 'all'."
                ),
            },
            {
                "name": "population_count",
                "type": "int64",
                "unit": "count",
                "key_metric": True,
                "example": 3394,
                "short_description": "Estimated residents in the age group.",
                "description": (
                    "ACS 5-year estimate of the number of residents in the "
                    "age bracket: the sum of the bracket's male + female "
                    "B01001 cells ('all' is the published total). Survey "
                    "estimate, not a full count - see population_count_moe."
                ),
            },
            {
                "name": "population_count_moe",
                "type": "float64",
                "unit": "count",
                "null_meaning": (
                    "Controlled estimate: the value is fixed to official "
                    "population totals, so the Census publishes no sampling "
                    "error (annotation -555555555 in the source) - the 'all' "
                    "row's own MOE, S0101's margin for under_5 / 18_24 / "
                    "65_plus, or a summed bracket containing at least one "
                    "controlled member cell."
                ),
                "description": (
                    "90 percent margin of error for population_count. "
                    "under_5, 18_24 and 65_plus carry the Census's published "
                    "margin from subject table S0101; the 'all' row carries "
                    "B01001's published MOE; 5_17, 25_44 and 45_64 carry the "
                    "Census sqrt-sum-of-squares approximation over "
                    "member-cell MOEs (non-integer float, not rounded; "
                    "conservative at county level). Never the headline "
                    "metric."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B01001?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        search_aliases={
            "en": [
                "age groups",
                "age breakdown",
                "school district population by age",
                "census tract age groups",
                "seniors",
                "elderly",
                "older adults",
                "school-age children",
                "young adults",
                "census",
            ],
            "es": [
                "grupos de edad",
                "edad",
                "edad por distrito escolar",
                "censo",
                "adultos mayores",
                "personas mayores",
                "edad escolar",
                "jóvenes",
                "encuesta de la comunidad",
                "edad por sector censal",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("population_by_age transform complete")


if __name__ == "__main__":
    main()
