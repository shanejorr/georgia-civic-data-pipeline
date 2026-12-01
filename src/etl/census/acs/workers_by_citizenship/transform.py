"""Transform ACS B08111 bronze into the workers_by_citizenship gold fact table.

One row per year x geography x citizenship_status with `workers_count` (key
metric - a headcount topic) and its 90%% MOE sibling, at four detail levels:
state / county / district / tract. Single era: pinned-variable API pull,
identical cell ids and labels in every vintage (2020-2024, decision D9), so no
column-based era detection applies - schema drift hard-fails via
``require_columns`` instead. Measure-family verdict (structure doc): SINGLE
TOPIC - one event (being at work in the ACS reference week), one count; the
citizenship cells are its subset hierarchy and the MOE its same-event
uncertainty variant.

The citizenship axis (the design decision this module owns)
-----------------------------------------------------------

Only the five citizenship-total cells of B08111 are collected (001-005; the 30
means-of-transportation cells are deliberately not pulled). They are served on
the shared ``citizenship_status`` vocabulary from ``_nativity.py`` (never
edited here) as the full five-value HIERARCHY, per the topic guidance of
2026-09-23: all (001) = native (002) + foreign_born (003) and foreign_born
(003) = naturalized (004) + noncitizen (005). Both identities are authored as
quality checks; summing the five values double-counts. This overrides the
structure doc's four-value partition proposal (which dropped the foreign_born
subtotal): serving the subtotal keeps this topic's axis identical to
``foreign_born_population`` and the S0501 siblings, so one filter value works
across every nativity topic. The hierarchy holds exactly in every row of every
bronze file (verified 2026-09-23: 0 mismatches over 20 files).

Universe
--------

Workers 16 years and over who were AT WORK in the ACS reference week, counted
at their place of RESIDENCE. That is neither the employed population (people
employed but absent from work that week are excluded; Armed Forces at work are
included - see ``labor_force_by_nativity`` / ``occupation_by_nativity`` for the
S0501 civilian-employed universe) nor a workplace count (the workplace-geography
twin table B08511 is not collected).

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- Ten value variables fit one API request, so each (vintage, level) is exactly
  one bronze file; a second batch file for the same group hard-fails rather
  than being silently ignored (the batch-join logic this topic does not need
  would have to be added deliberately).
- Metric casts use ``strict=True`` deliberately (verified all-numeric source;
  a non-numeric cell is schema drift, not suppression).
- No ACS annotation sentinel appears in the source (structure doc: full
  sentinel-family scan, 0 hits), so no value is masked in 2020-2024; the
  ``_acs.null_sentinels`` gate still runs so a future vintage's sentinel is
  NULLed and recorded rather than served. A NULL workers_count_moe next to a
  present estimate would be a controlled estimate, never suppression.
- Published zeros are real: six counties (2024) publish 0 foreign-born workers
  with margins of 14-23, and the 9800/9900 special-use tracts publish 0 total
  workers. Kept as-is (``zero_is_real=True``).
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).

Usage:
    uv run python -m src.etl.census.acs.workers_by_citizenship.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.workers_by_citizenship.download import LABEL_BY_CELL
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

TOPIC = "workers_by_citizenship"
BRONZE_DIR = Path("data/bronze/census/acs/workers_by_citizenship")
GOLD_DIR = Path("data/gold/census/workers_by_citizenship")

FILE_RE = re.compile(
    r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    "workers_count",
    "workers_count_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "citizenship_status": pl.Utf8,
    "workers_count": pl.Int64,
    # Int64: every served margin is a published integer (no derived cells in
    # this topic), matching the population_by_race precedent.
    "workers_count_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["workers_count", "workers_count_moe"]
NATURAL_KEYS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
]

DEDUP_KEYS = {
    level: keys + ["citizenship_status"]
    for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

# Pinned cell -> shared citizenship_status value, in Census table order (the
# categorical axis IS the variable id; recorded on the manifest so the review
# has 100% coverage of which cell landed on which value). The five cells are
# the hierarchy all = native + foreign_born, foreign_born = naturalized +
# noncitizen - see the module docstring.
CITIZENSHIP_BY_CELL: dict[str, str] = {
    "B08111_001": "all",
    "B08111_002": "native",
    "B08111_003": "foreign_born",
    "B08111_004": "naturalized",
    "B08111_005": "noncitizen",
}
# The map must cover exactly the downloader's pinned cells and draw only from
# the shared vocabulary - a drift here would otherwise surface as an enum or
# require_columns failure far from its cause.
assert set(CITIZENSHIP_BY_CELL) == set(LABEL_BY_CELL), "pinned cells drifted"
assert tuple(CITIZENSHIP_BY_CELL.values()) == _nativity.CITIZENSHIP_STATUS_VALUES

# Every pinned cell, estimate + MOE (10 value variables, one request batch).
VARIABLES: tuple[str, ...] = tuple(
    f"{cell}{suffix}" for cell in CITIZENSHIP_BY_CELL for suffix in ("E", "M")
)

# Pivot helper reused by the row-shape checks: the geography grain.
_GEO = "year, county_fips, district_code, tract_geoid"

QUALITY_CHECKS = [
    {
        "name": "all_equals_native_plus_foreign_born",
        "description": (
            "citizenship_status is a hierarchy, not a partition: the 'all' "
            "workers count equals native + foreign_born exactly per year x "
            "geography (B08111 cells 002 + 003 = 001; the source publishes "
            "an exact partition - NULL-guarded, no tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            "        THEN workers_count END) AS total,"
            "    MAX(CASE WHEN citizenship_status = 'native'"
            "        THEN workers_count END) AS native,"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        THEN workers_count END) AS fb"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE total IS NOT NULL AND native IS NOT NULL"
            "  AND fb IS NOT NULL AND total <> native + fb"
        ),
        "mustBe": 0,
    },
    {
        "name": "foreign_born_equals_naturalized_plus_noncitizen",
        "description": (
            "The second hierarchy level: the foreign_born workers count "
            "equals naturalized + noncitizen exactly per year x geography "
            "(B08111 cells 004 + 005 = 003; NULL-guarded, no tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        THEN workers_count END) AS fb,"
            "    MAX(CASE WHEN citizenship_status = 'naturalized'"
            "        THEN workers_count END) AS nat,"
            "    MAX(CASE WHEN citizenship_status = 'noncitizen'"
            "        THEN workers_count END) AS noncit"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE fb IS NOT NULL AND nat IS NOT NULL"
            "  AND noncit IS NOT NULL AND fb <> nat + noncit"
        ),
        "mustBe": 0,
    },
    {
        "name": "five_citizenship_rows_per_geography",
        "description": (
            "Shape the hierarchy checks assume: every year x geography "
            "carries exactly five citizenship_status rows and exactly one "
            "'all' row with a non-NULL count, so a missing or masked total "
            "surfaces as a failure instead of a silently skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(CASE WHEN citizenship_status = 'all'"
            "          AND workers_count IS NOT NULL THEN 1 END) AS n_total"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE n <> 5 OR n_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "moe_present_for_every_estimate",
        "description": (
            "Co-null rule: B08111 carries no annotation sentinel in vintages "
            "2020-2024 (no controlled or suppressed cells), so every served "
            "estimate has a published margin - a NULL workers_count_moe "
            "beside a present workers_count does not occur. A NULL margin "
            "means a new sentinel in a future vintage (a controlled estimate) "
            "and must be looked at, not passed."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE workers_count IS NOT NULL AND workers_count_moe IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rows_sum_to_state",
        "description": (
            "Geographic additivity: for every year x citizenship_status the "
            "159 county counts sum exactly to the state count - ACS counts at "
            "nested geographies of one vintage come from the same weighted "
            "microdata. A dropped or duplicated county or a mis-assembled "
            "FIPS breaks this. District rows are excluded on purpose: the "
            "two Census-only SDUs are dropped, so district rows are not "
            "additive to the state (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, citizenship_status,"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN workers_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL"
            "          THEN workers_count END) AS county_sum,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND workers_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, citizenship_status"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND county_sum IS NOT NULL AND county_sum <> state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_rows_sum_to_state",
        "description": (
            "Geographic additivity at tract grain: for every year x "
            "citizenship_status the 2,796 tract counts sum exactly to the "
            "state count (the 2020-vintage tracts tile the state). A dropped "
            "or duplicated tract or a mis-assembled GEOID breaks this "
            "(NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, citizenship_status,"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN workers_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN tract_geoid IS NOT NULL"
            "          THEN workers_count END) AS tract_sum,"
            "    COUNT(CASE WHEN tract_geoid IS NOT NULL"
            "          AND workers_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, citizenship_status"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND tract_sum IS NOT NULL AND tract_sum <> state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "district_rows_nest_within_state",
        "description": (
            "Geographic nesting at district grain: for every year x "
            "citizenship_status the 180 served district counts sum to LESS "
            "than the state count, and the gap is under 1 percent of it. "
            "District rows are not exactly additive on purpose - the two "
            "Census-only SDUs (Fort Stewart 00003, Remainder of Georgia "
            "99999) are dropped, and their workers are the whole gap "
            "(0.3 percent of the state in 2020-2024). A district sum ABOVE "
            "the state means a mis-joined SDU map (a charter or second code "
            "receiving a host SDU's estimates, or a duplicated SDU row); a "
            "gap over 1 percent means a standard district was silently "
            "dropped (the SDU drop cap tolerates up to 5). NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, citizenship_status,"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN workers_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN district_code IS NOT NULL"
            "          THEN workers_count END) AS district_sum,"
            "    COUNT(CASE WHEN district_code IS NOT NULL"
            "          AND workers_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, citizenship_status"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND district_sum IS NOT NULL"
            "  AND (district_sum > state_total"
            "       OR (state_total - district_sum) > 0.01 * state_total)"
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
# 500-char sentence-truncated prefix, so the universe scoping and the
# hierarchy - the two facts that change an answer - must lead.
LIMITATIONS = _acs.compose_limitations(
    "Universe: workers 16 and over who were AT WORK in the ACS reference "
    "week, counted by place of RESIDENCE - not the employed population "
    "(people employed but absent that week are excluded; Armed Forces at "
    "work are included) and not a count by place of work (B08511 is not "
    "served). citizenship_status is a hierarchy, not a partition: all = "
    "native + foreign_born and foreign_born = naturalized + noncitizen, so "
    "never sum across it. For the civilian-employed universe see "
    "labor_force_by_nativity and occupation_by_nativity. The ACS asks "
    "citizenship, not legal status: "
    "noncitizen covers lawful permanent residents, temporary visa holders, "
    "humanitarian migrants, and unauthorized migrants alike. Published zeros "
    "are real estimates, not suppression: several small counties (six in "
    "vintage 2024) report 0 foreign-born workers with margins of 14-23, and "
    "the special-use census tracts (airports, bases, water; tract numbers "
    "9800/9900) report 0 workers in total. No annotation sentinel appears in "
    "vintages 2020-2024, so no value is masked; a NULL workers_count_moe "
    "beside a present estimate would be a controlled estimate (no sampling "
    "error published), never suppression."
)


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> the five tidy citizenship rows per geography."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, list(VARIABLES), path.name)

    # Cast the raw cells first (strict=True on purpose - see the module
    # docstring) and NULL any annotation sentinel before reshaping, so the
    # masks are recorded against the bronze cell census and before the SDU
    # drop, matching the structure doc's per-file sentinel scan.
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    # Unpivot the five pinned E/M pairs to tidy long format; the cell id rides
    # along as _variable so the categorical map is recorded on observed data.
    long = pl.concat(
        [
            df.select(
                pl.lit(vintage, dtype=pl.Int32).alias("year"),
                pl.col("county_fips"),
                pl.col("district_code"),
                pl.col("tract_geoid"),
                pl.lit(cell).alias("_variable"),
                pl.lit(status).alias("citizenship_status"),
                pl.col(f"{cell}E").alias("workers_count"),
                pl.col(f"{cell}M").alias("workers_count_moe"),
                pl.col("detail_level"),
            )
            for cell, status in CITIZENSHIP_BY_CELL.items()
        ]
    )
    manifest.record_categorical(
        column="citizenship_status",
        map_dict=CITIZENSHIP_BY_CELL,
        bronze_series=long["_variable"],
        gold_series=long["citizenship_status"],
    )
    return long.drop("_variable")


def _contract_columns() -> list[dict]:
    """The in-code schema declaration, in STANDARD_COLUMNS order (no detail_level)."""
    return [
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
            "example": "13135",
            "description": (
                "5-digit county FIPS code (state 13 + county). Populated "
                "only on county-level rows."
            ),
        },
        {
            "name": "district_code",
            "type": "string",
            "example": "667",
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
            "example": "13135050433",
            "description": (
                "11-digit census tract GEOID (2020 boundaries). Populated "
                "only on tract-level rows."
            ),
        },
        {
            "name": "citizenship_status",
            "type": "string",
            "nullable": False,
            "validValues": list(_nativity.CITIZENSHIP_STATUS_VALUES),
            "example": "foreign_born",
            "short_description": (
                "Native vs foreign born, and the foreign born by citizenship; "
                "a hierarchy, never summed."
            ),
            "description": (
                _nativity.CITIZENSHIP_STATUS_DESCRIPTION
                + " In this topic the universe is workers 16 and over at "
                "work in the reference week, by residence (B08111 cells "
                "001-005)."
            ),
        },
        {
            "name": "workers_count",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 165270,
            "null_meaning": (
                "NULL means the Census published an annotation code instead "
                "of an estimate for this cell (suppressed or inapplicable); "
                "no estimate is masked in vintages 2020-2024 - the source "
                "carries no sentinel at all."
            ),
            "short_description": (
                "Estimated workers 16+ (at work, by residence) in the "
                "citizenship category."
            ),
            "description": (
                "ACS 5-year estimate of workers 16 years and over who were "
                "at work in the reference week, living in the geography, in "
                "the citizenship_status category (the published B08111 "
                "cell). Survey estimate, not a full count - see "
                "workers_count_moe. Published zeros are real: small "
                "counties with 0 foreign-born workers and special-use "
                "tracts with 0 workers are served as 0, not NULL."
            ),
        },
        {
            "name": "workers_count_moe",
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "Controlled estimate: the Census fixed the value to an "
                "official total and publishes no sampling error for it "
                "(annotation -555555555 in the source). Every margin is "
                "present in vintages 2020-2024."
            ),
            "description": (
                "90 percent margin of error for workers_count, as published "
                "(integer). Never the headline metric."
            ),
        },
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # One file per (vintage, level): the ten pinned variables fit a single
    # request. A second batch for the same group would need a geography join
    # this topic does not implement - fail loudly rather than drop it.
    seen: dict[tuple[int, str], Path] = {}
    frames: list[pl.DataFrame] = []
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path.name}")
        vintage, level = int(match["vintage"]), match["level"]
        if level not in _acs.LEVEL_TO_DETAIL:
            raise ValueError(f"{path.name}: unknown level {level!r}")
        if (vintage, level) in seen:
            raise ValueError(
                f"{path.name}: second batch file for {level} {vintage} "
                f"(already read {seen[vintage, level].name}); this transform "
                "expects one batch per (vintage, level)"
            )
        seen[vintage, level] = path
        logger.info(f"Processing {path.name}")
        frames.append(transform_file(path, vintage, level, manifest))

    if not frames:
        raise RuntimeError(f"no bronze files found in {BRONZE_DIR}")

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (a pinned pull yields exactly one row per key and the
    # guard above proves it); the explicit sort_col keeps the dedup decision
    # documented per the standards.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="workers_count")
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
            "Workers by nativity and citizenship status from the American "
            "Community Survey 5-year estimates (detailed table B08111, Means "
            "of Transportation to Work by Citizenship Status - the five "
            "citizenship-total cells only), for Georgia at state, county, "
            "school district, and census tract geography, vintages "
            "2020-2024: workers 16 years and over at work in the reference "
            "week, by place of residence, split native / foreign born and "
            "the foreign born by citizenship (naturalized U.S. citizen vs "
            "not a U.S. citizen), each with its 90 percent margin of error."
        ),
        title="Workers by Citizenship Status (ACS)",
        summary=(
            "How many workers living in each Georgia community are native "
            "born, foreign born, naturalized citizens, or noncitizens - ACS "
            "5-year estimates down to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B08111?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # ACS publishes no suppression markers and this table carries no
        # annotation sentinel at all in 2020-2024; zeros are real estimates.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[_nativity.CITIZENSHIP_STATUS_NON_ADDITIVE],
        search_aliases={
            "en": [
                "immigrant workers",
                "foreign-born workers",
                "noncitizen workers",
                "naturalized workers",
                "working immigrants",
                "workers by citizenship",
                "jobs",
                "employed immigrants",
            ],
            "es": [
                "trabajadores inmigrantes",
                "trabajadores extranjeros",
                "trabajadores no ciudadanos",
                "trabajadores naturalizados",
                "mano de obra inmigrante",
                "empleo",
                "trabajo",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("workers_by_citizenship transform complete")


if __name__ == "__main__":
    main()
