"""Transform ACS B15003 bronze into the educational_attainment gold fact table.

One row per year x geography x attainment_level with the derived
`attainment_rate` (key metric: the bucket's share of adults 25 and over),
its derived MOE, the bucket count numerator, and the 25+ universe
denominator repeated on every row (+ their MOEs). There is NO 'all'
attainment row — the denominator column carries the universe instead.
Detail levels grow with the bronze present on disk: Pass A serves
counties + states; Pass B attaches districts + tracts (the transform is
level-agnostic — it processes whatever `acs5_*_{level}_b*.json` files
exist). Single era: pinned-variable API pull with one schema per
(level, batch) for every vintage (2020-2024, decision D9), so no
column-based era detection applies — schema drift hard-fails via
``require_columns`` instead.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- B15003 has 50 pinned value variables (universe total + 24 detailed
  attainment cells, E/M pairs), so each (vintage, level) arrives as TWO
  request batches covering the same geography rows; they are joined 1:1
  on the geography component columns (`NAME` repeats in both — verified
  equal, then dropped). The graduate bucket (023+024+025) spans the batch
  boundary, so the merged frame is the unit of work.
- The 24 detailed cells collapse into six buckets via the pinned
  ``BUCKET_CELLS`` map; the universe denominator is ``TOTAL_CELL``
  (B15003_001) direct. The collapse is recorded on the manifest as
  joined-member-cell-list -> bucket for 100%% review coverage.
- ACS annotation sentinels (only -555555555 "controlled estimate"
  observed, on B15003_001M for Clarke County and the coterminous Clarke
  County School District, 2022-2024, 6 cells) -> NULL +
  ``manifest.record_masked``, applied to the RAW cell columns BEFORE any
  bucket sum so a sentinel can never leak into a sum; a NULL member cell
  then propagates NULL into its bucket value (NULL-propagating addition,
  never a NULL-skipping horizontal sum).
- Bucket MOEs are ``_acs.moe_sum`` (sqrt-sum-of-squares) over member-cell
  MOEs with the Census zero-estimate rule (``estimates=``: of the member
  cells estimated at 0 only the largest margin enters) — non-integer,
  served as Float64, never rounded. The universe MOE is the published
  Int64 value.
- `attainment_rate` = num_in_attainment_level / num_adults_25_plus (0-1),
  NULL when the denominator is 0 or NULL; `attainment_rate_moe` uses the
  Census ratio formula (`_acs.moe_ratio`, negative-radicand fallback) on
  the Float64 bucket MOE vs the universe MOE; a rate of exactly 0 or 1
  takes the Census 0%/100% model margin instead (``avg_weight=`` the
  vintage's pinned ``ACS5_AVERAGE_PERSON_WEIGHT_GA``; the 25+ universe is a
  person universe); a computed MOE > 1 is NULLed as known-bad
  (`_acs.null_moe_over_one`).
- Metric casts use ``strict=True`` deliberately (the §3 ``strict=False``
  convention exists for textual suppression markers; this source is
  verified all-numeric, so a non-numeric cell is schema drift and must
  hard-fail, not silently NULL).
- District rows (Pass B): Census SDU codes map to standard-district
  ``district_code`` via ``_acs.sdu_to_district_code``.

Usage:
    uv run python -m src.etl.census.acs.educational_attainment.transform
"""

from __future__ import annotations

import functools
import logging
import operator
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.educational_attainment.download import (
    BUCKET_CELLS,
    TOTAL_CELL,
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

TOPIC = "educational_attainment"
BRONZE_DIR = Path("data/bronze/census/acs/educational_attainment")
GOLD_DIR = Path("data/gold/census/educational_attainment")

FILE_RE = re.compile(
    r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "attainment_level",
    "attainment_rate",
    "attainment_rate_moe",
    "num_in_attainment_level",
    "num_in_attainment_level_moe",
    "num_adults_25_plus",
    "num_adults_25_plus_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "attainment_level": pl.Utf8,
    "attainment_rate": pl.Float64,
    "attainment_rate_moe": pl.Float64,
    "num_in_attainment_level": pl.Int64,
    # Float64 on purpose: moe_sum produces non-integer square roots.
    "num_in_attainment_level_moe": pl.Float64,
    "num_adults_25_plus": pl.Int64,
    # Int64: the universe MOE is the published B15003_001M value, unaggregated.
    "num_adults_25_plus_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "attainment_rate",
    "attainment_rate_moe",
    "num_in_attainment_level",
    "num_in_attainment_level_moe",
    "num_adults_25_plus",
    "num_adults_25_plus_moe",
]
NATURAL_KEYS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "attainment_level",
]

# deduplicate_by_levels keys: geography keys per level + the bucket axis.
DEDUP_KEYS = {
    level: keys + ["attainment_level"]
    for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

# Recorded on the manifest: joined member-cell list -> bucket, giving the
# data review 100% coverage of the collapse decision (which cells were
# summed into which served bucket).
BUCKET_BY_CELLS = {"+".join(cells): bucket for bucket, cells in BUCKET_CELLS.items()}

QUALITY_CHECKS = [
    {
        "name": "bucket_counts_sum_to_universe",
        "description": (
            "B15003 attainment cells are a strict partition: the six bucket "
            "counts sum exactly to num_adults_25_plus per year x geography "
            "(NULL-guarded; no tolerance - bucket values are exact sums of "
            "source cells and the universe is the published total)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, district_code, tract_geoid,"
            "    MAX(num_adults_25_plus) AS total,"
            "    SUM(num_in_attainment_level) AS parts,"
            "    COUNT(CASE WHEN num_in_attainment_level IS NULL THEN 1 END)"
            "      AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, county_fips, district_code, tract_geoid"
            ") WHERE total IS NOT NULL AND null_parts = 0"
            "  AND parts IS NOT NULL AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "rates_sum_to_one",
        "description": (
            "The six attainment_rate shares sum to 1 within 0.001 per year x "
            "geography (NULL-guarded: only groups with all six bucket rows "
            "present and all six rates non-NULL are tested)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, district_code, tract_geoid,"
            "    SUM(attainment_rate) AS rate_sum,"
            "    COUNT(attainment_rate) AS n_rates,"
            "    COUNT(*) AS n_rows"
            "  FROM {object}"
            "  GROUP BY year, county_fips, district_code, tract_geoid"
            ") WHERE n_rows = 6 AND n_rates = 6"
            "  AND ABS(rate_sum - 1.0) > 0.001"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_reconciles_with_components",
        "description": (
            "attainment_rate equals num_in_attainment_level / "
            "num_adults_25_plus (tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE attainment_rate IS NOT NULL "
            "AND num_in_attainment_level IS NOT NULL "
            "AND num_adults_25_plus IS NOT NULL "
            "AND num_adults_25_plus > 0 "
            "AND ABS(attainment_rate - "
            "CAST(num_in_attainment_level AS DOUBLE) / num_adults_25_plus) "
            "> 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "level_count_within_universe",
        "description": (
            "A bucket count never exceeds the 25+ universe it is drawn from "
            "(strict subset invariant)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_in_attainment_level IS NOT NULL "
            "AND num_adults_25_plus IS NOT NULL "
            "AND num_in_attainment_level > num_adults_25_plus"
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
    "Universe: the population 25 years and over - attainment of younger "
    "adults is not covered, and each geography's six attainment shares "
    "describe adults only. There is no 'all' attainment row; the "
    "num_adults_25_plus denominator rides every row instead. hs_grad "
    "includes GED and other alternative credentials, not just regular "
    "diplomas. For the four multi-cell levels (less_than_hs, hs_grad, "
    "some_college, graduate) num_in_attainment_level_moe is the Census "
    "sqrt-sum-of-squares approximation over member-cell margins (counting, "
    "of the cells estimated at zero, only the largest margin, as the Census "
    "advises), not a published margin; for associate and bachelors the "
    "level is a single "
    "B15003 cell, so the Census's published margin is carried through "
    "unchanged. attainment_rate_moe uses the Census ratio formula on the "
    "derived share (a 0 or 100 percent share takes the Census's own model "
    "margin for such estimates); a degenerate derived margin above 1.0 is "
    "set to NULL."
)


def transform_group(
    paths: list[Path], vintage: int, level: str, manifest
) -> pl.DataFrame:  # noqa: ANN001
    """One (vintage, level) batch group -> tidy long bucket rows."""
    df = _acs.merge_batches(paths, vintage, level, manifest)
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, list(VARIABLES), paths[0].name)

    # Sentinels are NULLed on the RAW cells BEFORE any bucket sum so an
    # annotation value can never leak into a sum. strict=True on purpose -
    # see the module docstring.
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    frames = []
    for bucket, cells in BUCKET_CELLS.items():
        # NULL-propagating addition (never a NULL-skipping horizontal sum):
        # a NULLed member cell must NULL the bucket count and its MOE.
        count = functools.reduce(operator.add, [pl.col(f"{c}E") for c in cells])
        # Census zero-estimate rule: of the member cells estimated at 0, only
        # the largest margin enters the sum (less_than_hs has 15 cells, and a
        # tract's zero cells each carry a model margin that would otherwise
        # inflate the bucket's).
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
                pl.lit(bucket).alias("attainment_level"),
                count.alias("num_in_attainment_level"),
                moe.alias("num_in_attainment_level_moe"),
                # The 25+ universe rides every bucket row: published estimate
                # + published MOE (Int64 direct, never aggregated).
                pl.col(f"{TOTAL_CELL}E").alias("num_adults_25_plus"),
                pl.col(f"{TOTAL_CELL}M").alias("num_adults_25_plus_moe"),
                pl.col("detail_level"),
            )
        )
    long = pl.concat(frames)

    # Derive the rate + its MOE from the cleaned components so a masked
    # component can never fabricate a rate.
    num = pl.col("num_in_attainment_level").cast(pl.Float64)
    den = pl.col("num_adults_25_plus").cast(pl.Float64)
    long = long.with_columns(
        pl.when(den.is_null() | (den == 0) | num.is_null())
        .then(None)
        .otherwise(num / den)
        .alias("attainment_rate"),
        _acs.moe_ratio(
            num,
            den,
            pl.col("num_in_attainment_level_moe"),
            pl.col("num_adults_25_plus_moe").cast(pl.Float64),
            avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
        ).alias("attainment_rate_moe"),
    )
    long = _acs.null_moe_over_one(long, ["attainment_rate_moe"], manifest, vintage)

    manifest.record_categorical(
        column="attainment_level",
        map_dict=BUCKET_BY_CELLS,
        bronze_series=long["_variable"],
        gold_series=long["attainment_level"],
    )
    return long.drop("_variable")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    groups: dict[tuple[int, str], list[Path]] = {}
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path.name}")
        vintage, level = int(match["vintage"]), match["level"]
        if level not in _acs.LEVEL_TO_DETAIL:
            raise ValueError(f"{path.name}: unknown level {level!r}")
        groups.setdefault((vintage, level), []).append(path)

    if not groups:
        raise RuntimeError(f"no bronze files found in {BRONZE_DIR}")

    frames: list[pl.DataFrame] = []
    for (vintage, level), paths in sorted(groups.items()):
        logger.info(f"Processing {level} {vintage}: {[p.name for p in paths]}")
        frames.append(transform_group(paths, vintage, level, manifest))

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (pinned pull yields one row per key); documented
    # sort_col keeps the dedup decision explicit per the standards.
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="num_in_attainment_level"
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
            "Educational attainment from the American Community Survey "
            "5-year estimates (detailed table B15003, Educational "
            "Attainment for the Population 25 Years and Over), for Georgia "
            "at state, county, school district, and census tract "
            "geography, vintages 2020-2024. The 24 detailed attainment "
            "cells are collapsed into six levels (less than high school "
            "through graduate/professional degree); each row carries the "
            "level's share of adults 25 and over, the underlying counts, "
            "and 90 percent margins of error."
        ),
        title="Educational Attainment (ACS)",
        summary=(
            "The share of each Georgia community's adults 25 and over at "
            "each education level, from less than high school to a "
            "graduate degree - American Community Survey 5-year estimates "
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
                "name": "attainment_level",
                "type": "string",
                "nullable": False,
                "validValues": sorted(BUCKET_CELLS),
                "example": "bachelors",
                "description": (
                    "Highest education level attained, collapsed from the 24 "
                    "B15003 cells: less_than_hs (no diploma), hs_grad "
                    "(regular diploma or GED/alternative credential), "
                    "some_college (no degree), associate, bachelors, "
                    "graduate (master's, professional, or doctorate). The "
                    "six levels are mutually exclusive and partition the "
                    "25+ universe exactly - there is no 'all' row."
                ),
            },
            {
                "name": "attainment_rate",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.2106,
                "short_description": ("Share of adults 25+ at this education level."),
                "description": (
                    "Adults 25 and over whose highest attainment falls in "
                    "this level, as a share of all adults 25 and over (0-1), "
                    "derived as num_in_attainment_level / "
                    "num_adults_25_plus. NULL when the geography's 25+ "
                    "population estimate is 0 (no one sampled - not proof "
                    "there are none). A geography's six shares sum to 1."
                ),
            },
            {
                "name": "attainment_rate_moe",
                "type": "float64",
                "unit": "proportion",
                "null_meaning": (
                    "No margin derivable: a component margin was not "
                    "published (e.g. a controlled universe total), the "
                    "universe is zero, or the derived margin exceeded 1.0 "
                    "(degenerate small-sample cell; a 0 or 100 percent "
                    "share's model margin exceeds 1.0 only on a universe of "
                    "12 people or fewer)."
                ),
                "description": (
                    "90 percent margin of error for attainment_rate, "
                    "derived from the component margins with the Census "
                    "ratio formula. "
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
                "name": "num_in_attainment_level",
                "type": "int64",
                "unit": "count",
                "metric_component": "numerator",
                "example": 1549944,
                "description": (
                    "Adults 25 and over whose highest attainment falls in "
                    "this level (ACS estimate; sum of the level's B15003 "
                    "member cells) - the rate's numerator."
                ),
            },
            {
                "name": "num_in_attainment_level_moe",
                "type": "float64",
                "unit": "count",
                "null_meaning": (
                    "A member-cell margin was not published (annotation "
                    "sentinel in the source)."
                ),
                "description": (
                    "90 percent margin of error for num_in_attainment_level: "
                    "the Census sqrt-sum-of-squares approximation over the "
                    "level's member-cell MOEs, counting only the largest "
                    "margin among cells estimated at zero (stored as Float64 "
                    "and never "
                    "rounded; integral for the single-cell associate and "
                    "bachelors levels, where it is the published margin). "
                    "Never the headline metric."
                ),
            },
            {
                "name": "num_adults_25_plus",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 7359821,
                "description": (
                    "Total population 25 years and over (ACS estimate, "
                    "B15003_001) - the rate's denominator, repeated on each "
                    "of the geography's six attainment rows."
                ),
            },
            {
                "name": "num_adults_25_plus_moe",
                "type": "int64",
                "unit": "count",
                "null_meaning": (
                    "Controlled estimate: the universe total is fixed to "
                    "official population estimates, so the Census publishes "
                    "no sampling error (annotation -555555555 in the "
                    "source)."
                ),
                "description": (
                    "90 percent margin of error for num_adults_25_plus, as "
                    "published. Never the headline metric."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B15003?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        search_aliases={
            "en": [
                "education level",
                "highest degree",
                "college degree",
                "bachelor's degree",
                "high school diploma",
                "college graduates",
                "adults without diploma",
                "graduate degree",
                "less than high school",
            ],
            "es": [
                "nivel educativo",
                "nivel de estudios",
                "título universitario",
                "diploma de secundaria",
                "graduados universitarios",
                "escolaridad",
                "adultos sin diploma",
                "posgrado",
                "estudios universitarios",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("educational_attainment transform complete")


if __name__ == "__main__":
    main()
