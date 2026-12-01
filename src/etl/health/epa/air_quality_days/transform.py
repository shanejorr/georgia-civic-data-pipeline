"""Transform EPA AirData's annual AQI-by-county files into air_quality_days.

One row per calendar year x monitored Georgia county: how many days the
county had a daily Air Quality Index (AQI) value, how those days split across
EPA's six AQI categories and across the five pollutants that set the day's
AQI, the year's maximum / 90th-percentile / median daily AQI, and the key
metric, the share of monitored days whose AQI was above 100 (unhealthy for
sensitive groups or worse). The first ``health`` topic to reach gold.

Bronze: ``data/bronze/health/epa/air_quality_days/annual_aqi_by_county_{YYYY}
.zip``, 2000-2025, one national CSV per zip (structure doc + catalog entry G1
of ``docs/health-data-sources.md``). The expected files are pinned to the
downloader's ``YEARS``; a missing or an extra zip stops the run.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): every column describes one event, a county-day with a daily
AQI. The six category day counts partition ``num_days_with_aqi`` (a band
partition, criterion 3), the five main-pollutant day counts partition it a
second way (a same-event slice, criterion 4), and max / 90th percentile /
median are statistics over the same daily values (criterion 4).

Key metric (§4c): ``pct_days_unhealthy_for_sensitive_groups_or_above`` =
(USG + Unhealthy + Very Unhealthy + Hazardous days) / days with AQI, unit
``proportion``, with ``num_days_unhealthy_for_sensitive_groups_or_above``
(numerator) and ``num_days_with_aqi`` (denominator) as its ``metric_component``
counts. Why a share and not a raw count: the days a county is monitored vary
from 11 to 366 (403 of 822 rows under 300; ozone-only monitors run the
March-October ozone season, particle samplers may run every third or sixth
day, monitors start and stop mid-year), so a raw count of unhealthy days is
not comparable across counties or years and a share of monitored days is.
Why "USG or above" and not ``median_aqi``: the catalog entry and the
structure doc both name unhealthy days as the measure people ask for ("how
many bad air days"), the AQI's own health messaging starts at 101, and the
median is a same-event statistic of the same daily values, served beside it.
The numerator is our sum of four published counts (exact integers), served so
MCP ``aggregate(weighted_rate)`` can pool counties and years as a share of
monitored county-days. The suffix is ``_or_above`` per §16 (share at or
beyond a level).

Conventions (``src/etl/health/CLAUDE.md``):

- Key columns ``year``, ``county_fips``, ``tract_geoid``; county rows only,
  so ``tract_geoid`` is NULL on every row (``HEALTH_DOMAIN_CONFIG``), written
  to ``counties.parquet`` via ``HEALTH_DETAIL_LEVEL_FILES``.
- ``year`` is the calendar year (the file's ``Year`` column, asserted equal to
  the file-name year); the series starts in 2000, the domain's floor.
- No state row: the source has none, and a sum over the monitored counties
  is a sum over a set that changes from year to year (35 counties in
  2005-2008, 26 in 2025). Pooling is left to consumers, as a share of
  monitored county-days, and ``usage`` / ``limitations`` say so.
- Small cells: day counts describe air, not people; EPA suppresses nothing
  and neither does the platform (the domain inherits each publisher's rule).

Reading: ``read_bronze_file`` reads CSV, not zip, so each zip's single member
(asserted to be ``annual_aqi_by_county_{YYYY}.csv``) is extracted to a
temporary directory under ``data/_scratch/`` (deleted at the end of the run),
read there with ``read_bronze_file(..., infer_schema_length=0,
return_loss=True)`` (all-Utf8), and its read loss recorded against the zip.
Metric casts use ``strict=True`` deliberately (same rationale as the PEP
transforms): the source is verified all-integer with no suppression markers,
so a non-numeric cell is schema drift and must stop the run, and a NULL left
by the reader's suppression markers is caught by an explicit no-NULL check.

County names -> FIPS: ``add_county_fips`` against the global counties
dimension; all 36 Georgia names resolve (``DeKalb`` matches the dimension's
casing). The name -> FIPS map is recorded as the ``county_fips`` categorical
so the manifest's unmapped guard (must be 0) covers it, and an unresolved
name stops the run before the guard.

Filters: only the State filter (``State == "Georgia"``), recorded per year
via ``record_filtered`` (``state_not_georgia``) with the national row count as
the year's bronze count, so bronze = gold + filtered reconciles per year.

Dedup tie-break: a documented no-op. One national file per year lists each
county once (asserted by the collision guard and grain-uniqueness check);
``sort_col="num_days_with_aqi"`` would keep the more-monitored row if a
county ever appeared twice with equal metrics.

§4b masks: none. Every count is a non-negative integer, ``num_days_with_aqi``
is 11-366 and never above the year's length, both partitions sum exactly to
``num_days_with_aqi`` on all 822 Georgia rows, and median <= 90th percentile
<= max AQI everywhere. Max AQI reaches 22,897 nationally (California dust) and
357 in Georgia, so the AQI statistics carry ``value_min`` 0 and no
``value_max``: values above 500 are real ("beyond the index"), not errors.
Extreme-but-conceivable, preserved and documented on ``max_aqi``: Richmond
County 2017, max AQI 357 on the series' only hazardous day
(``check_documented_extreme`` stops the run if a refresh moves it).

Quality checks authored (§15b): the AQI-category partition, the
main-pollutant partition, the numerator as the sum of its four categories,
the key metric as numerator / denominator, days with AQI within the calendar
year (365 or 366), the ordering 0 <= median <= 90th percentile <= max, the
highest non-empty category agreeing with max AQI at every breakpoint, metrics
never NULL, year >= 2000, and the county-only geography shape.

Usage:
    uv run python -m src.etl.health.epa.air_quality_days.transform
"""

from __future__ import annotations

import logging
import tempfile
import zipfile
from pathlib import Path

import polars as pl

from src.etl.health.epa.download import LANDING_PAGE, YEARS
from src.utils.crosswalks import add_county_fips
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    detect_era_by_columns,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    HEALTH_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "air_quality_days"
BRONZE_DIR = Path("data/bronze/health/epa/air_quality_days")
GOLD_DIR = Path("data/gold/health/air_quality_days")
SCRATCH_ROOT = Path("data/_scratch/health/epa/air_quality_days")

BRONZE_FILE_TEMPLATE = "annual_aqi_by_county_{year}"
GEORGIA = "Georgia"
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
NUM_GEORGIA_COUNTIES = 159

# =============================================================================
# 2. Source column map (rename coverage is checked against it per file)
# =============================================================================

# Bronze header -> gold metric name. The 15 metric columns of every file
# (one era, 2000-2025); State/County/Year are the identity columns.
METRIC_RENAMES: dict[str, str] = {
    "Days with AQI": "num_days_with_aqi",
    "Good Days": "num_days_good",
    "Moderate Days": "num_days_moderate",
    "Unhealthy for Sensitive Groups Days": "num_days_unhealthy_for_sensitive_groups",
    "Unhealthy Days": "num_days_unhealthy",
    "Very Unhealthy Days": "num_days_very_unhealthy",
    "Hazardous Days": "num_days_hazardous",
    "Max AQI": "max_aqi",
    "90th Percentile AQI": "aqi_90th_percentile",
    "Median AQI": "median_aqi",
    "Days CO": "num_days_main_pollutant_co",
    "Days NO2": "num_days_main_pollutant_no2",
    "Days Ozone": "num_days_main_pollutant_ozone",
    "Days PM2.5": "num_days_main_pollutant_pm25",
    "Days PM10": "num_days_main_pollutant_pm10",
}
IDENTITY_COLUMNS = ["State", "County", "Year"]
EXPECTED_SOURCE_COLUMNS = IDENTITY_COLUMNS + list(METRIC_RENAMES)

# One era; the signature still guards the header (a renamed column fails here
# before the exact-header check names it).
ERA_SIGNATURES = {"era_1": EXPECTED_SOURCE_COLUMNS}

CATEGORY_COLUMNS = [
    "num_days_good",
    "num_days_moderate",
    "num_days_unhealthy_for_sensitive_groups",
    "num_days_unhealthy",
    "num_days_very_unhealthy",
    "num_days_hazardous",
]
# Days with AQI above 100: the numerator of the key metric.
USG_OR_ABOVE_COLUMNS = CATEGORY_COLUMNS[2:]
POLLUTANT_COLUMNS = [
    "num_days_main_pollutant_co",
    "num_days_main_pollutant_no2",
    "num_days_main_pollutant_ozone",
    "num_days_main_pollutant_pm25",
    "num_days_main_pollutant_pm10",
]
AQI_STAT_COLUMNS = ["max_aqi", "aqi_90th_percentile", "median_aqi"]

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_METRIC = "pct_days_unhealthy_for_sensitive_groups_or_above"
NUMERATOR = "num_days_unhealthy_for_sensitive_groups_or_above"
DENOMINATOR = "num_days_with_aqi"

METRIC_COLUMNS = [
    KEY_METRIC,
    NUMERATOR,
    DENOMINATOR,
    *CATEGORY_COLUMNS,
    *AQI_STAT_COLUMNS,
    *POLLUTANT_COLUMNS,
]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    *METRIC_COLUMNS,
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    KEY_METRIC: pl.Float64,
    **{c: pl.Int64 for c in [NUMERATOR, DENOMINATOR, *CATEGORY_COLUMNS]},
    # AQI values are index points: score columns are Float64 (§3).
    **{c: pl.Float64 for c in AQI_STAT_COLUMNS},
    **{c: pl.Int64 for c in POLLUTANT_COLUMNS},
    "detail_level": pl.Utf8,
}

NATURAL_KEYS = ["year", "county_fips", "tract_geoid"]
DEDUP_KEYS = {"county": ["year", "county_fips"]}

# Key metric vs numerator / denominator: the share is computed in-transform,
# so it reproduces exactly up to float rounding.
SHARE_TOLERANCE = 1e-9

# AQI breakpoints between EPA's six categories (index points; every pollutant
# shares them). The highest category with a day equals max AQI's category.
CATEGORY_BREAKPOINTS = [
    (50, CATEGORY_COLUMNS[1:]),
    (100, CATEGORY_COLUMNS[2:]),
    (150, CATEGORY_COLUMNS[3:]),
    (200, CATEGORY_COLUMNS[4:]),
    (300, CATEGORY_COLUMNS[5:]),
]


def _sum_sql(columns: list[str]) -> str:
    return " + ".join(columns)


def _max_category_condition() -> str:
    """SQL: a row whose max AQI disagrees with its highest non-empty category."""
    parts = [
        f"((max_aqi > {bp}) <> (({_sum_sql(cols)}) > 0))"
        for bp, cols in CATEGORY_BREAKPOINTS
    ]
    return " OR ".join(parts)


_ALL_NOT_NULL = " AND ".join(f"{c} IS NOT NULL" for c in METRIC_COLUMNS)

QUALITY_CHECKS = [
    {
        "name": "aqi_category_days_partition_days_with_aqi",
        "description": (
            "The six AQI-category day counts (good, moderate, unhealthy for "
            "sensitive groups, unhealthy, very unhealthy, hazardous) sum "
            "exactly to num_days_with_aqi: every monitored day has one daily "
            "AQI and so falls in exactly one category (exact on all source "
            "rows)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_ALL_NOT_NULL}"
            f" AND {_sum_sql(CATEGORY_COLUMNS)} <> num_days_with_aqi"
        ),
        "mustBe": 0,
    },
    {
        "name": "main_pollutant_days_partition_days_with_aqi",
        "description": (
            "The five main-pollutant day counts (CO, NO2, ozone, PM2.5, PM10) "
            "sum exactly to num_days_with_aqi: each day's AQI is set by one "
            "pollutant. A second split of the same days, so a pollutant count "
            "never adds to a category count."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_ALL_NOT_NULL}"
            f" AND {_sum_sql(POLLUTANT_COLUMNS)} <> num_days_with_aqi"
        ),
        "mustBe": 0,
    },
    {
        "name": "usg_or_above_days_sum_their_categories",
        "description": (
            f"{NUMERATOR} is the sum of the unhealthy for sensitive groups, "
            "unhealthy, very unhealthy and hazardous day counts (AQI above "
            "100)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_ALL_NOT_NULL}"
            f" AND {NUMERATOR} <> {_sum_sql(USG_OR_ABOVE_COLUMNS)}"
        ),
        "mustBe": 0,
    },
    {
        "name": "key_metric_is_numerator_over_days_with_aqi",
        "description": (
            f"{KEY_METRIC} equals {NUMERATOR} / {DENOMINATOR} on every row "
            f"(within {SHARE_TOLERANCE}); the denominator is at least 1."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_ALL_NOT_NULL}"
            f" AND ({DENOMINATOR} < 1 OR ABS({KEY_METRIC} - "
            f"{NUMERATOR}::DOUBLE / {DENOMINATOR}) > {SHARE_TOLERANCE})"
        ),
        "mustBe": 0,
    },
    {
        "name": "days_with_aqi_within_calendar_year",
        "description": (
            "num_days_with_aqi is between 1 and the year's length: 366 in "
            "leap years (2000, 2004, ..., 2024), 365 otherwise."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_days_with_aqi IS NOT NULL"
            " AND (num_days_with_aqi < 1 OR num_days_with_aqi > CASE"
            " WHEN year % 4 = 0 AND (year % 100 <> 0 OR year % 400 = 0)"
            " THEN 366 ELSE 365 END)"
        ),
        "mustBe": 0,
    },
    {
        "name": "aqi_statistics_ordered",
        "description": (
            "0 <= median_aqi <= aqi_90th_percentile <= max_aqi: three "
            "statistics of the same daily AQI values. No upper bound: AQI "
            "values above 500 are published as measured (beyond the index)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE median_aqi IS NOT NULL"
            " AND aqi_90th_percentile IS NOT NULL AND max_aqi IS NOT NULL"
            " AND (median_aqi < 0 OR median_aqi > aqi_90th_percentile"
            " OR aqi_90th_percentile > max_aqi)"
        ),
        "mustBe": 0,
    },
    {
        "name": "max_aqi_matches_highest_category",
        "description": (
            "The year's max AQI and the category counts agree at every AQI "
            "breakpoint (50, 100, 150, 200, 300): max_aqi is above a "
            "breakpoint exactly when some day falls in a category above it."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_ALL_NOT_NULL}"
            f" AND ({_max_category_condition()})"
        ),
        "mustBe": 0,
    },
    {
        "name": "metrics_never_null",
        "description": (
            "EPA publishes every column for every monitored county with no "
            "suppression, so a NULL metric can only be a transform defect."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE NOT (" + _ALL_NOT_NULL + ")",
        "mustBe": 0,
    },
    {
        "name": "year_not_before_2000",
        "description": (
            "Health topics start in calendar year 2000 (the domain floor)."
        ),
        "dimension": "consistency",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_HEALTH_YEAR}",
        "mustBe": 0,
    },
    {
        "name": "county_rows_only",
        "description": (
            "Structural fact: the source publishes monitored counties only, so "
            "every row has a county_fips and tract_geoid is always NULL (no "
            "state or tract rows)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE county_fips IS NULL OR tract_geoid IS NOT NULL"
        ),
        "mustBe": 0,
    },
]

# Data Talk grounds on a 500-char prefix of this text: coverage first.
LIMITATIONS = (
    "Monitored counties only: a county has a row only in years it had an "
    "air monitor reporting a daily Air Quality Index (26 to 35 of Georgia's "
    "159 counties a year, 36 over 2000-2025). No row is not clean air; it "
    "means no measurement. Shares are of the days the county had an AQI "
    "(num_days_with_aqi, 11 to 366), not of the calendar year: ozone-only "
    "monitors mostly run in the March-October ozone season, when most "
    "unhealthy "
    "days occur, and particle samplers may run every third or sixth day, "
    "so raw day counts are not comparable across counties or years and even "
    "shares are not strictly so. A county's daily AQI is the highest AQI "
    "among its monitors and pollutants that day, so it depends on which "
    "monitors the county had; monitors open and close (counties join in "
    "2002 and 2005 and drop out in 2003, 2009, 2017-2018 and 2025), so a "
    "sum or pooled share across counties "
    "covers a changing set and there is no statewide row. EPA computes every "
    "year with the current AQI breakpoints (ozone revised 2015, fine "
    "particles 2024), so years are on one scale, but counts can differ from "
    "AQI reports published at the time. EPA regenerates the whole series in "
    "place; these files are as of 2026-06-25. The share of days unhealthy "
    "for sensitive groups or above and its day count are our calculation "
    "from EPA's published category counts. Unhealthy days come in episodes "
    "of consecutive days that often reach several counties at once, so they "
    "are not independent events: a test that treats each day separately "
    "overstates its certainty. EPA suppresses nothing: there "
    "are no NULLs, and a 0 is a real count of monitored days. tract_geoid is "
    "always NULL."
)

USAGE = (
    "Star-schema fact table at county grain, monitored counties only. Join "
    "the counties dimension on county_fips; tract_geoid is always NULL. For "
    "several counties or years, pool the key metric as "
    f"SUM({NUMERATOR}) / SUM({DENOMINATOR}), a share of monitored "
    "county-days, never an average of county shares. Day counts add across "
    "counties only as county-days, never as days of the year. The six "
    "category counts split num_days_with_aqi and the five main-pollutant "
    "counts split it again, so never add a category count to a pollutant "
    "count. Max, 90th-percentile and median AQI never add or average across "
    "counties or years. Read directly with DuckDB over Parquet."
)

_NEVER_NULL = (
    "Never NULL: EPA publishes every column for every monitored county, with "
    "no suppression. A county with no monitor has no row at all."
)


def _category_column(name: str, label: str, aqi_range: str) -> dict:
    return {
        "name": name,
        "type": "int64",
        "unit": "count",
        "label": label,
        "null_meaning": _NEVER_NULL,
        "description": (
            f"Days in the year whose daily AQI was {aqi_range}, as published. "
            "One of six category counts that sum to num_days_with_aqi; a "
            "count of monitored days, so compare shares of num_days_with_aqi "
            "across counties and years, not raw counts."
        ),
    }


def _pollutant_column(name: str, label: str, pollutant: str) -> dict:
    return {
        "name": name,
        "type": "int64",
        "unit": "count",
        "label": label,
        "null_meaning": _NEVER_NULL,
        "description": (
            f"Days {pollutant} was the main pollutant (the one whose AQI set "
            "the county's daily AQI), as published. The five main-pollutant "
            "counts sum to num_days_with_aqi; a second split of the same "
            "days as the AQI categories, so never add one to a category "
            "count. A 0 can mean the pollutant was measured but never the "
            "highest, or not measured in the county."
        ),
    }


def _aqi_stat_column(
    name: str, label: str, statistic: str, example: float, note: str = ""
) -> dict:
    return {
        "name": name,
        "type": "float64",
        "unit": "score",
        "value_min": 0,
        "label": label,
        "example": example,
        "null_meaning": _NEVER_NULL,
        "description": (
            f"{statistic} of the county's daily AQI values over its monitored "
            "days, in AQI index points as published (whole numbers). The AQI "
            "runs 0-500 for reporting, but EPA publishes higher values as "
            "measured (above 500 elsewhere in the U.S.), so there is no upper "
            f"bound.{note} A statistic of one county's year: never sum or "
            "average it across counties or years."
        ),
    }


# Extreme-but-conceivable (§4b): preserved as published and documented.
MAX_AQI_NOTE = (
    " Georgia's highest is 357 (Richmond County, 2017), the series' only "
    "hazardous day, preserved as published."
)


COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "Calendar year (January 1 - December 31) of the daily AQI values."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "nullable": False,
        "example": "13121",
        "description": (
            "5-digit county FIPS code, matched from EPA's county name through "
            "the counties dimension. Only counties with an AQI-reporting "
            "monitor that year have a row."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: EPA's AQI summary is by county. Kept for the health "
            "domain's standard key shape."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Share of Days Unhealthy for Sensitive Groups or Worse",
        "example": 0.0137,
        "null_meaning": _NEVER_NULL,
        "short_description": (
            "Share of the county's monitored days with an AQI above 100 "
            "(unhealthy for sensitive groups or worse)."
        ),
        "description": (
            "Share of the county's monitored days (num_days_with_aqi) whose "
            "daily AQI was above 100: unhealthy for sensitive groups "
            "(101-150), unhealthy (151-200), very unhealthy (201-300) or "
            f"hazardous (301 and up). Our calculation, {NUMERATOR} / "
            f"{DENOMINATOR}, on the 0-1 scale (0.0137 = 1.37%%). A share of "
            "the days the county had an AQI, not of the calendar year, so it "
            "is comparable where raw day counts are not; with few monitored "
            "days (as low as 11) it is noisy. For several counties or years, "
            f"pool as SUM({NUMERATOR}) / SUM({DENOMINATOR})."
        ),
    },
    {
        "name": NUMERATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "label": "Days Unhealthy for Sensitive Groups or Worse",
        "null_meaning": _NEVER_NULL,
        "description": (
            "Days with a daily AQI above 100: our sum of the published "
            "unhealthy for sensitive groups, unhealthy, very unhealthy and "
            f"hazardous day counts. The numerator of {KEY_METRIC}; a count "
            "of monitored days, so not comparable across counties or years "
            "on its own."
        ),
    },
    {
        "name": DENOMINATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "label": "Days with an AQI",
        "example": 365,
        "null_meaning": _NEVER_NULL,
        "description": (
            "Days in the year the county had a daily AQI value (11 to 366 in "
            "Georgia), as published (Days with AQI): the days monitored, not "
            "the calendar year. Below 365 when monitors run only in the "
            "March-October ozone season, sample every third or sixth day, or "
            f"start or stop mid-year. The denominator of {KEY_METRIC}."
        ),
    },
    _category_column("num_days_good", "Good Days", "0-50 (good)"),
    _category_column("num_days_moderate", "Moderate Days", "51-100 (moderate)"),
    _category_column(
        "num_days_unhealthy_for_sensitive_groups",
        "Days Unhealthy for Sensitive Groups",
        "101-150 (unhealthy for sensitive groups)",
    ),
    _category_column("num_days_unhealthy", "Unhealthy Days", "151-200 (unhealthy)"),
    _category_column(
        "num_days_very_unhealthy", "Very Unhealthy Days", "201-300 (very unhealthy)"
    ),
    _category_column(
        "num_days_hazardous", "Hazardous Days", "301 or higher (hazardous)"
    ),
    _aqi_stat_column("max_aqi", "Maximum AQI", "Highest", 154.0, MAX_AQI_NOTE),
    _aqi_stat_column(
        "aqi_90th_percentile", "90th Percentile AQI", "90th percentile", 64.0
    ),
    _aqi_stat_column("median_aqi", "Median AQI", "Median", 45.0),
    _pollutant_column(
        "num_days_main_pollutant_co",
        "Days Carbon Monoxide Was Main Pollutant",
        "carbon monoxide (CO)",
    ),
    _pollutant_column(
        "num_days_main_pollutant_no2",
        "Days Nitrogen Dioxide Was Main Pollutant",
        "nitrogen dioxide (NO2)",
    ),
    _pollutant_column(
        "num_days_main_pollutant_ozone",
        "Days Ozone Was Main Pollutant",
        "ground-level ozone",
    ),
    _pollutant_column(
        "num_days_main_pollutant_pm25",
        "Days PM2.5 Was Main Pollutant",
        "fine particulate matter (PM2.5)",
    ),
    _pollutant_column(
        "num_days_main_pollutant_pm10",
        "Days PM10 Was Main Pollutant",
        "coarse particulate matter (PM10)",
    ),
]


# =============================================================================
# 4. Per-file read
# =============================================================================


def _expected_files() -> list[tuple[int, Path]]:
    """Pinned (year, zip) pairs; a missing or an unexpected zip stops the run."""
    expected = {
        BRONZE_DIR / f"{BRONZE_FILE_TEMPLATE.format(year=y)}.zip": y for y in YEARS
    }
    present = set(BRONZE_DIR.glob("*.zip"))
    missing = sorted(p.name for p in set(expected) - present)
    extra = sorted(p.name for p in present - set(expected))
    if missing or extra:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: bronze zips differ from the downloader's YEARS "
            f"(missing {missing}, unexpected {extra})"
        )
    if min(YEARS) < FIRST_HEALTH_YEAR:
        raise ValueError(f"YEARS starts before {FIRST_HEALTH_YEAR}: {min(YEARS)}")
    return sorted((y, p) for p, y in expected.items())


def _extract_member(path: Path, year: int, scratch: Path) -> Path:
    """Extract the zip's single CSV member to the scratch dir and return it."""
    member = f"{BRONZE_FILE_TEMPLATE.format(year=year)}.csv"
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        if names != [member]:
            raise ValueError(
                f"{path.name}: expected one member {member!r}, found {names}"
            )
        return Path(zf.extract(member, scratch))


def _check_header(df: pl.DataFrame, name: str) -> None:
    """Rename coverage (§4.1): every expected column present, nothing unknown."""
    if detect_era_by_columns(df, ERA_SIGNATURES) is None:
        missing = [c for c in EXPECTED_SOURCE_COLUMNS if c not in df.columns]
        raise ValueError(f"{name}: no era signature matches; missing {missing}")
    unexpected = [c for c in df.columns if c not in EXPECTED_SOURCE_COLUMNS]
    if unexpected:
        raise ValueError(f"{name}: unmatched source columns {unexpected}")


def read_year(
    path: Path, year: int, scratch: Path, manifest: TransformManifest
) -> pl.DataFrame:
    """Read one year's national file and return its Georgia rows, typed.

    Records the file, its read loss, the national row count as the year's
    bronze count, and the non-Georgia rows as a filter. Returns the Georgia
    rows with the gold metric names, ``Year`` asserted equal to the file year.
    """
    csv_path = _extract_member(path, year, scratch)
    df, loss = read_bronze_file(csv_path, infer_schema_length=0, return_loss=True)
    csv_path.unlink()
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, year, "era_1", df.height, df.columns)
    manifest.record_bronze(year, df.height)
    _check_header(df, path.name)

    # National file: keep Georgia. EPA's State is a name ("Georgia"), never a
    # code; the dropped rows are every other state, DC, PR, VI and Mexico.
    georgia = df.filter(pl.col("State") == GEORGIA)
    dropped = df.height - georgia.height
    manifest.record_filtered(year, dropped, "state_not_georgia")
    others = df.filter(pl.col("State") != GEORGIA)["State"].unique().sort()
    logger.info(
        f"{path.name}: kept {georgia.height} Georgia rows of {df.height:,} "
        f"(dropped {dropped:,} rows from {others.len()} other states/areas, "
        f"e.g. {others.head(3).to_list()})"
    )
    if georgia.height == 0:
        raise ValueError(f"{path.name}: no Georgia rows")

    typed = georgia.select(
        pl.col("Year").cast(pl.Int32, strict=True).alias("year"),
        pl.col("County").alias("county_name"),
        *[
            pl.col(src).cast(TARGET_TYPES[gold], strict=True).alias(gold)
            for src, gold in METRIC_RENAMES.items()
        ],
    )
    # The reader turns suppression markers into NULL before the strict cast,
    # and EPA publishes none: any NULL here is a source change, not data.
    nulls = {c: n for c, n in typed.null_count().row(0, named=True).items() if n}
    if nulls:
        raise ValueError(f"{path.name}: NULLs in Georgia rows: {nulls}")
    years = typed["year"].unique().to_list()
    if years != [year]:
        raise ValueError(f"{path.name}: Year column {years} != file year {year}")
    return typed


# =============================================================================
# 5. Derivations and cross-checks
# =============================================================================


def resolve_county_fips(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """EPA county name -> 5-digit FIPS via the counties dimension.

    Any unresolved name stops the run; the effective name -> FIPS map is
    recorded as the ``county_fips`` categorical for the unmapped guard.
    """
    names = df.select(pl.col("county_name").unique().sort())
    resolved = add_county_fips(names, "county_name")
    unresolved = resolved.filter(pl.col("county_fips").is_null())["county_name"]
    if unresolved.len() or resolved.height != names.height:
        raise ValueError(
            "Georgia county names not in the counties dimension: "
            f"{unresolved.to_list()}"
        )
    name_to_fips = dict(resolved.iter_rows())
    out = df.join(resolved, on="county_name", how="left")
    manifest.record_categorical(
        column="county_fips",
        map_dict=name_to_fips,
        bronze_series=out["county_name"],
        gold_series=out["county_fips"],
    )
    logger.info(f"Resolved {len(name_to_fips)} Georgia county names to FIPS")
    return out


def add_key_metric(df: pl.DataFrame) -> pl.DataFrame:
    """Numerator (days with AQI above 100) and the key-metric share.

    The four categories above 100 are summed exactly (integers); the share
    divides by the published days with AQI, which is never below 11 here.
    """
    if df.filter(pl.col(DENOMINATOR) < 1).height:
        raise ValueError(f"{DENOMINATOR} < 1 on a Georgia row; share undefined")
    numerator = pl.sum_horizontal(USG_OR_ABOVE_COLUMNS).alias(NUMERATOR)
    return df.with_columns(numerator).with_columns(
        (pl.col(NUMERATOR) / pl.col(DENOMINATOR)).alias(KEY_METRIC)
    )


def note_source_invariants(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Hard-fail on a broken partition or ordering; note the results.

    The contract quality SQL enforces the same invariants on gold; this runs
    on the typed bronze rows so a source change fails with the rows named.
    """
    year_len = (
        pl.when(
            (pl.col("year") % 4 == 0)
            & ((pl.col("year") % 100 != 0) | (pl.col("year") % 400 == 0))
        )
        .then(366)
        .otherwise(365)
    )
    checks = {
        "category_sum_ne_days_with_aqi": pl.sum_horizontal(CATEGORY_COLUMNS)
        != pl.col(DENOMINATOR),
        "pollutant_sum_ne_days_with_aqi": pl.sum_horizontal(POLLUTANT_COLUMNS)
        != pl.col(DENOMINATOR),
        "days_with_aqi_above_year_length": pl.col(DENOMINATOR) > year_len,
        "aqi_statistics_out_of_order": (pl.col("median_aqi") < 0)
        | (pl.col("median_aqi") > pl.col("aqi_90th_percentile"))
        | (pl.col("aqi_90th_percentile") > pl.col("max_aqi")),
        "negative_count": pl.any_horizontal(
            [pl.col(c) < 0 for c in [*CATEGORY_COLUMNS, *POLLUTANT_COLUMNS]]
        ),
    }
    counts = df.select([expr.sum().alias(name) for name, expr in checks.items()]).row(
        0, named=True
    )
    manifest.add_note(
        "source_invariant_violations", {k: int(v) for k, v in counts.items()}
    )
    bad = {k: v for k, v in counts.items() if v}
    if bad:
        raise ValueError(f"Source invariants broken on Georgia rows: {bad}")
    logger.info(f"Source invariants hold on all {df.height} Georgia rows")


def check_documented_extreme(df: pl.DataFrame) -> None:
    """Stop if MAX_AQI_NOTE no longer describes the data (a refreshed series).

    The note names Georgia's highest max AQI and the series' only hazardous
    day; a regenerated EPA file that moves either must update the prose.
    """
    top = df.sort("max_aqi", descending=True).row(0, named=True)
    hazardous = df.filter(pl.col("num_days_hazardous") > 0)
    documented = (top["max_aqi"], top["county_fips"], top["year"]) == (
        357.0,
        "13245",
        2017,
    )
    if (
        not documented
        or hazardous.height != 1
        or hazardous["num_days_hazardous"][0] != 1
    ):
        raise ValueError(
            "MAX_AQI_NOTE is stale: highest max AQI is "
            f"{top['max_aqi']} ({top['county_fips']}, {top['year']}); "
            f"{hazardous.height} row(s) carry hazardous days. Update the note."
        )


def note_coverage(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-year monitoring coverage, for the limitations prose and the review."""
    per_year = (
        df.group_by("year")
        .agg(
            pl.len().alias("counties"),
            pl.col(DENOMINATOR).median().alias("median_days_with_aqi"),
            (pl.col(DENOMINATOR) < 300).sum().alias("counties_under_300_days"),
            (pl.col("num_days_main_pollutant_ozone") == pl.col(DENOMINATOR))
            .sum()
            .alias("ozone_only_counties"),
            pl.col(NUMERATOR).sum().alias("usg_or_above_county_days"),
        )
        .sort("year")
    )
    manifest.add_note(
        "monitoring_coverage",
        {
            "distinct_counties": df["county_fips"].n_unique(),
            "georgia_counties": NUM_GEORGIA_COUNTIES,
            "per_year": {int(r.pop("year")): r for r in per_year.to_dicts()},
        },
    )


# =============================================================================
# 6. Contract
# =============================================================================


def emit_contract(years: list[int]) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How many days each year the air in a Georgia county was good, "
            "moderate or unhealthy by the U.S. EPA's daily Air Quality Index "
            "(AQI), for every county with an AQI-reporting monitor (26 to 35 "
            f"counties a year), {years[0]}-{years[-1]}. The headline is the "
            "share of monitored days with an AQI above 100 (unhealthy for "
            "sensitive groups or worse). Also served: the days in each of "
            "EPA's six AQI categories, the year's maximum, 90th-percentile and "
            "median daily AQI, and the days each pollutant (ozone, fine "
            "particles PM2.5, coarse particles PM10, nitrogen dioxide, carbon "
            "monoxide) set the day's AQI. A county's daily AQI is the highest "
            "AQI among its monitors and pollutants that day."
        ),
        title="Air Quality Days (EPA AQI)",
        summary=(
            "Days by Air Quality Index category in Georgia's monitored "
            "counties, and the share unhealthy for sensitive groups or worse."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Environmental Protection Agency, Air Quality System, AirData "
            "pre-generated files: Annual Summary Data, AQI by County "
            "(annual_aqi_by_county_YYYY.zip, as of 2026-06-25)"
        ),
        source_url=LANDING_PAGE,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        # EPA suppresses nothing; a 0 is a real count of monitored days.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "air pollution",
                "smog",
                "ozone",
                "PM2.5",
                "particulate matter",
                "AQI",
                "bad air days",
                "unhealthy air",
                "EPA air monitors",
                "environmental health",
            ],
            "es": [
                "contaminación del aire",
                "smog",
                "ozono",
                "partículas finas",
                "aire contaminado",
                "días de aire malo",
                "calidad del aire",
                "AQI",
                "salud ambiental",
                "monitores de la EPA",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def build_gold(frames: list[pl.DataFrame], manifest: TransformManifest) -> pl.DataFrame:
    """Concatenate the Georgia rows, key them, derive the key metric, dedup."""
    georgia = pl.concat(frames)
    note_source_invariants(georgia, manifest)
    keyed = add_key_metric(resolve_county_fips(georgia, manifest)).with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.lit("county").alias("detail_level"),
    )
    combined = pl.concat(
        harmonize_columns(
            [keyed.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["county_fips"],
    )
    # Tie-break: a no-op by construction (each national file lists a county
    # once); were a county ever listed twice, keep the more-monitored row.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=DENOMINATOR)
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    SCRATCH_ROOT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SCRATCH_ROOT) as scratch:
        frames = [
            read_year(path, year, Path(scratch), manifest)
            for year, path in _expected_files()
        ]
    combined = build_gold(frames, manifest)
    # No §4b mask: nothing in the source is impossible on its scale (module
    # docstring); note_source_invariants hard-fails if that ever changes.
    check_documented_extreme(combined)
    note_coverage(combined, manifest)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "county_fips"])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(sorted(combined["year"].unique().to_list()))

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
