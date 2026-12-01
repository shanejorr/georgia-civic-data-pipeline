"""Transform BLS QCEW annual averages into the census ``health_care_employment`` gold.

One row per year x geography (Georgia + its counties) x ``industry`` (NAICS
sector 62 and its four subsectors) x ``ownership`` (federal, state and local
government, private) carrying the Bureau of Labor Statistics' Quarterly Census
of Employment and Wages (QCEW) annual averages: average employment (jobs; the
key metric), average establishments, total wages, average annual pay and the
employment location quotient. QCEW is a **Bureau of Labor Statistics** source,
the first non-Census-Bureau source under ``census`` (decided 2026-10-23,
docs/health-data-sources.md H5); the contract says so.

Measure-family verdict (structure doc, "Measure-Family Assessment"): SINGLE
TOPIC. The family is covered employment in the industry: the jobs
(``num_employees``, key metric) and, as same-event variants of that one
observation (§2a criterion 4), the establishments those jobs are in, the wages
paid for them, the average pay per job and the employment location quotient
(the jobs' concentration against the nation). Decisions on the other bronze
columns:

- ``annual_avg_wkly_wage``: NOT served. It is average annual pay / 52 rounded
  (asserted at build time on every disclosed row: within $1), so it adds no
  information and a second pay column would invite a mixed-unit comparison.
- ``taxable_annual_wages``, ``annual_contributions``: NOT served. The
  unemployment-insurance tax base and the employer tax paid on it measure the
  UI tax system, not employment (structure doc: off-topic); BLS does not
  publish them for the 2000 reconstructed history at all.
- ``oty_*`` (change from the prior year): NOT served; derivable from two
  served years.
- ``lq_*`` other than employment: NOT served. The employment location
  quotient is the standard concentration measure; the establishment, wage and
  pay quotients are not needed for this topic.
- Labels (era-2 ``*_title``), ``agglvl_code``, ``size_code``, ``qtr``,
  ``disclosure_code``: not in gold (labels are pinned to their codes; the
  rest are constant per level or drive the NULLing).

Eras (column signature, ``detect_era_by_columns``; each also cross-checked
against its filename form):

- ``open_data_api`` (2014-2025): the open-data CSV API, 38 columns.
- ``bulk_by_industry`` (2000-2013): the members of the bulk annual-by-industry
  zips, 43 columns: the same plus five ``*_title`` label columns, with the
  establishment columns named ``annual_avg_estabs_count`` /
  ``lq_annual_avg_estabs_count`` / ``oty_annual_avg_estabs_count_*``
  (renamed to the API names).

Three publication regimes inside those files (all verified at build time and
hard-failing if the bronze stops matching them):

- **2000 is BLS's reconstructed NAICS history** (1990-2000 were rebuilt on
  NAICS from establishment reports in 2004; QCEW was tabulated on SIC until
  2001). Its disclosure method left withheld cells out entirely: the 2000
  files carry no ``N`` row (asserted), only 133 of the 159 counties, and in 9
  county-ownership cells a subsector without its sector row. 2000 is served
  (the health catalog's start-at-2000 rule; judgment item in the report), and
  the contract says a missing 2000 row may be a withheld cell.
- **2001-2003**: withheld cells are rows with ``disclosure_code = 'N'`` whose
  employment, wages, pay, location quotient AND establishment count are all
  printed as 0 (every one of the 2,773 Georgia N rows: asserted).
- **2004 on**: ``N`` rows print employment, wages, pay and location quotient
  as 0 but publish the establishment count (only 1-12 N rows a year show 0
  establishments, which is what a rounded average of under half an
  establishment prints; the guard below hard-fails if a later year reverts to
  the all-zero form).

Design decisions (the judgment calls this module owns):

- **Suppression is inherited, never undone.** On every ``N`` row the
  employment, total wages, average pay and location quotient become NULL, and
  so does the establishment count in 2001-2003 (``ESTABS_WITHHELD_YEARS``).
  Nothing is backed out of a total minus the published parts. These NULLs are
  the publisher's suppression, not §4b masks: they are recorded as manifest
  notes, not ``record_masked``. ``zero_is_real=True``: once the placeholder
  zeros are NULL, every 0 left in gold is a published value on a disclosed row
  (an average under half a job or establishment rounds to 0).
- **No all-ownership total.** QCEW publishes no total-covered (own_code 0) row
  for these industries, so ``ownership`` has no ``all`` value and is a required
  single-select. A total is NOT synthesized from the four parts (it would be
  an unpublished figure, and NULL wherever any part is withheld). The enum
  lists ``private`` first so the default pin is the ownership that holds most
  of the jobs (82% of the state's sector jobs in 2000, 91% in 2025).
- **Industry keeps the sector and its subsectors, named in words.** NAICS 62
  is ``health_care_and_social_assistance`` (listed first, the default pin);
  621-624 are its four subsectors. 62 = 621 + 622 + 623 + 624, so ``industry``
  is declared ``non_additive`` (the structure doc's recommendation). The
  sector value is NOT named ``all`` (that would read as "all industries"), so
  industry is a required single-select too (judgment item: naming it ``all``
  would give the Data Explorer a subsector breakdown). A "health care only"
  (621-623) row is not synthesized; ``usage`` says how to add it.
- **Area 13999** ("Unknown Or Undefined, Georgia": establishments with no
  county) is neither a county nor the state: dropped with
  ``record_filtered``; its jobs stay inside the state row. So the counties
  never sum to the state, which ``limitations`` says.
- **Average annual pay is served as published, with one §4b mask.** BLS
  computes it as total wages / unrounded average employment, so a small cell
  can show pay well away from total_wages / num_employees (a cell with 0.6 of
  a job on average prints 1 employee). Where average employment rounds to 0
  BLS prints a pay of 0 (74 served rows, 78 counting area 13999; 1 served row
  shows wages paid beside it): an average over no jobs is undefined, and a 0
  average pay beside positive wages is impossible, so
  ``_null_undefined_average_pay`` NULLs every published 0 pay (all on rows
  with 0 employment, asserted) and records the mask. Pay above 0 on a
  0-employment row (a real average over a fraction of a job) is kept.
  ``pooled_rates`` declares pay = total_wages / num_employees for pooling
  several places. That approximates how BLS forms its own aggregates (BLS
  divides by unrounded employment), close for large cells but far off when
  the pooled rows hold only a few jobs; the served prose says so. A single
  row's published pay stays the authority.
- **Location quotient** (``lq_annual_avg_emplvl``) uses unit ``ratio``: a
  ratio near 1 that legitimately exceeds it (1.0 = the U.S. concentration; the
  reference is each area's all-industry, all-ownership employment, per BLS).
  It shares the employment's ``N`` flag (``lq_disclosure_code`` equals
  ``disclosure_code`` on every row: asserted).
- No ``metric_component``: the key metric is a count. No ``year_meaning``:
  ``year`` is the calendar year the annual averages describe.

Conventions (src/etl/census/CLAUDE.md "Non-ACS sub_topics"; the pep / sahie
shape): state and county detail levels only, ``district_code`` and
``tract_geoid`` NULL on every row; ``county_fips`` = ``area_fips`` (5 digits)
on county rows, NULL on the state row (``area_fips`` 13000). All-Utf8 reads
(``infer_schema_length=0``) keep the zero-padded codes; metric casts are
``strict=True`` because every Georgia metric cell is numeric (a non-numeric
or empty cell is schema drift, not suppression: suppression is the ``N`` flag).
The bronze file set is pinned to the downloader's years x industries, both
ways; each file's columns are pinned per era, both ways; each file's year,
industry, quarter, size, ownership codes, aggregation level and (bulk era)
labels are asserted before anything is mapped.

Dedup tie-break: a documented no-op. One file per (year, industry), one row
per (area, ownership) in each; the collision guard proves one row per key, and
``sort_col="num_establishments"`` is explicit only to keep the decision
recorded (a row count change hard-fails).

Quality checks authored (§15b): sector = sum of its subsectors from 2001
(employment and establishments within 2 for rounding, wages exact) where every
subsector row is published; no subsector above its sector (any year);
sector and subsector rows present together from 2001; the published counties
never above the state (employment and establishments within rounding, wages
exact); wages and location quotient NULL exactly with employment; average pay
NULL only on withheld or zero-employment rows; establishments NULL only on
2001-2003 withheld rows; no withheld cell in 2000; average pay consistent with
total wages over rounded employment (within the rounding bound); pay positive
and wages non-negative; every county row's industry x ownership has a state
row; district_code / tract_geoid always NULL.

Usage:
    uv run python -m src.etl.census.bls_qcew.health_care_employment.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.census._readers import require_columns
from src.etl.census.bls_qcew.health_care_employment.download import (
    API_YEARS,
    BRONZE_DIR,
    BULK_YEARS,
    INDUSTRIES,
    LANDING_PAGE,
    api_file,
    bulk_member,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
from src.utils.transformers import (
    CENSUS_DETAIL_LEVEL_FILES,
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
    CENSUS_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

TOPIC = "health_care_employment"
GOLD_DIR = Path("data/gold/census/health_care_employment")
SOURCE_URL = LANDING_PAGE

YEARS: tuple[int, ...] = (*BULK_YEARS, *API_YEARS)

# --- Georgia areas ---------------------------------------------------------------
GEORGIA_PREFIX = "13"
STATE_AREA = "13000"
# "Unknown Or Undefined, Georgia": statewide establishments with no county.
UNKNOWN_COUNTY_AREA = "13999"
NUM_GEORGIA_COUNTIES = 159

# --- Publication regimes (module docstring; each asserted on the bronze) ----------
# BLS's reconstructed NAICS history (1990-2000): withheld cells are absent, not
# flagged, so these years must carry no 'N' row.
RECONSTRUCTED_HISTORY_YEARS = frozenset({2000})
# The first year whose withheld cells are 'N' rows (the sector = sum of
# subsectors identity holds from here on).
FIRST_FLAGGED_YEAR = 2001
# 2001-2003 'N' rows print the establishment count as 0 too (withheld).
ESTABS_WITHHELD_YEARS = frozenset({2001, 2002, 2003})
# Outside ESTABS_WITHHELD_YEARS, an 'N' row printing 0 establishments is a
# rounded average under 0.5 (observed at most 12 of ~300-830 N rows a year,
# under 2%). Above this share a year would look like the all-zero form and
# needs a human look before it is served.
MAX_ZERO_ESTABS_SHARE_OF_N_ROWS = 0.10

# --- Category maps (bronze code -> gold value) -------------------------------------
# NAICS sector 62 and its four 3-digit subsectors. 62 = 621 + 622 + 623 + 624;
# 624 (social assistance: child day care, food banks, ...) is not health care.
SECTOR = "health_care_and_social_assistance"
INDUSTRY_MAP: dict[str, str] = {
    "62": SECTOR,
    "621": "ambulatory_health_care_services",
    "622": "hospitals",
    "623": "nursing_and_residential_care_facilities",
    "624": "social_assistance",
}
SUBSECTORS = [v for k, v in INDUSTRY_MAP.items() if k != "62"]
# QCEW ownership codes present for these industries (no 0 = total covered, no
# 4 = international government, in any Georgia row).
OWNERSHIP_MAP: dict[str, str] = {
    "1": "federal_government",
    "2": "state_government",
    "3": "local_government",
    "5": "private",
}
# Bulk-era label pins (code -> the publisher's title), checked before mapping.
OWNERSHIP_TITLES: dict[str, str] = {
    "1": "Federal Government",
    "2": "State Government",
    "3": "Local Government",
    "5": "Private",
}
AREA_TITLES: dict[str, str] = {
    STATE_AREA: "Georgia -- Statewide",
    UNKNOWN_COUNTY_AREA: "Unknown Or Undefined, Georgia",
}
if set(INDUSTRY_MAP) != set(INDUSTRIES):
    raise RuntimeError(
        f"INDUSTRY_MAP codes {sorted(INDUSTRY_MAP)} != download.INDUSTRIES "
        f"{sorted(INDUSTRIES)}"
    )

# Contract enum order: the sector first (the default pin), then the subsectors
# in NAICS order; private first (the default pin, ~90% of the jobs), then the
# government levels in BLS code order.
INDUSTRY_VALUES = [SECTOR, *SUBSECTORS]
OWNERSHIP_VALUES = [
    "private",
    "federal_government",
    "state_government",
    "local_government",
]
if set(OWNERSHIP_VALUES) != set(OWNERSHIP_MAP.values()):
    raise RuntimeError("OWNERSHIP_VALUES out of step with OWNERSHIP_MAP")

# QCEW aggregation-level codes: state / county x (sector | 3-digit) x ownership.
AGGLVL_BY_DIGITS = {
    2: {"state": "54", "county": "74"},
    3: {"state": "55", "county": "75"},
}

# --- Bronze columns (pinned per era, exact order) -----------------------------------
API_COLUMNS = [
    "area_fips", "own_code", "industry_code", "agglvl_code", "size_code", "year",
    "qtr", "disclosure_code", "annual_avg_estabs", "annual_avg_emplvl",
    "total_annual_wages", "taxable_annual_wages", "annual_contributions",
    "annual_avg_wkly_wage", "avg_annual_pay", "lq_disclosure_code",
    "lq_annual_avg_estabs", "lq_annual_avg_emplvl", "lq_total_annual_wages",
    "lq_taxable_annual_wages", "lq_annual_contributions", "lq_annual_avg_wkly_wage",
    "lq_avg_annual_pay", "oty_disclosure_code", "oty_annual_avg_estabs_chg",
    "oty_annual_avg_estabs_pct_chg", "oty_annual_avg_emplvl_chg",
    "oty_annual_avg_emplvl_pct_chg", "oty_total_annual_wages_chg",
    "oty_total_annual_wages_pct_chg", "oty_taxable_annual_wages_chg",
    "oty_taxable_annual_wages_pct_chg", "oty_annual_contributions_chg",
    "oty_annual_contributions_pct_chg", "oty_annual_avg_wkly_wage_chg",
    "oty_annual_avg_wkly_wage_pct_chg", "oty_avg_annual_pay_chg",
    "oty_avg_annual_pay_pct_chg",
]  # fmt: skip
# Bulk members name the establishment columns with "_count" and add five labels.
BULK_RENAMES = {
    "annual_avg_estabs_count": "annual_avg_estabs",
    "lq_annual_avg_estabs_count": "lq_annual_avg_estabs",
    "oty_annual_avg_estabs_count_chg": "oty_annual_avg_estabs_chg",
    "oty_annual_avg_estabs_count_pct_chg": "oty_annual_avg_estabs_pct_chg",
}
BULK_TITLES = [
    "area_title",
    "own_title",
    "industry_title",
    "agglvl_title",
    "size_title",
]
_API_TO_BULK = {v: k for k, v in BULK_RENAMES.items()}
BULK_COLUMNS = [
    *API_COLUMNS[:8],
    *BULK_TITLES,
    *(_API_TO_BULK.get(c, c) for c in API_COLUMNS[8:]),
]
ERA_API = "open_data_api"
ERA_BULK = "bulk_by_industry"
# Most specific signature first (detect_era_by_columns returns the first match).
ERA_SIGNATURES: dict[str, list[str]] = {
    ERA_BULK: ["annual_avg_estabs_count", *BULK_TITLES],
    ERA_API: ["annual_avg_estabs"],
}
ERA_COLUMNS = {ERA_API: API_COLUMNS, ERA_BULK: BULK_COLUMNS}

# Bronze metric columns read (after the bulk rename): integers, plus the float LQ.
INT_SOURCE_COLUMNS = [
    "annual_avg_estabs",
    "annual_avg_emplvl",
    "total_annual_wages",
    "annual_avg_wkly_wage",
    "avg_annual_pay",
]
LQ_SOURCE_COLUMN = "lq_annual_avg_emplvl"
# Printed as 0 on every 'N' row (withheld), in every flagged year.
WITHHELD_ON_N = [
    "annual_avg_emplvl",
    "total_annual_wages",
    "annual_avg_wkly_wage",
    "avg_annual_pay",
    LQ_SOURCE_COLUMN,
]
# Weekly wage vs average annual pay / 52 (both rounded to whole dollars;
# observed max 0.5 against the unrounded quotient).
WEEKLY_WAGE_TOLERANCE = 1.0

# --- Gold schema ----------------------------------------------------------------------

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "industry",
    "ownership",
    "num_employees",
    "num_establishments",
    "total_wages",
    "avg_annual_pay",
    "employment_location_quotient",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "industry": pl.Utf8,
    "ownership": pl.Utf8,
    "num_employees": pl.Int64,
    "num_establishments": pl.Int64,
    "total_wages": pl.Int64,
    "avg_annual_pay": pl.Int64,
    "employment_location_quotient": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "num_employees",
    "num_establishments",
    "total_wages",
    "avg_annual_pay",
    "employment_location_quotient",
]
CATEGORY_KEYS = ["industry", "ownership"]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid", *CATEGORY_KEYS]
# deduplicate_by_levels keys: the two grains this source publishes.
DEDUP_KEYS = {
    "state": ["year", *CATEGORY_KEYS],
    "county": ["year", "county_fips", *CATEGORY_KEYS],
}

# --- Contract quality checks (§15b) ---------------------------------------------------

# Annual averages are rounded per row, so a sum of rows can miss the published
# total by half a unit per row: the sector vs its <= 4 subsectors by at most 2
# (observed -2..+1 from 2001), one subsector vs its sector by at most 1
# (observed 0), and the 159 counties vs the state by at most 80 (observed: the
# disclosed counties exceed the state by at most 13 establishments and 6 jobs).
# Total wages are sums of whole dollars: exact.
SECTOR_SUM_TOLERANCE = 2
SUBSECTOR_TOLERANCE = 1
COUNTY_SUM_TOLERANCE = 80
_AVERAGED_COUNTS = ("num_employees", "num_establishments")
_SUMMED = ("num_employees", "num_establishments", "total_wages")


def _year_list(years: frozenset[int]) -> str:
    return ", ".join(str(y) for y in sorted(years))


def _tol(metric: str, averaged: int) -> int:
    return averaged if metric in _AVERAGED_COUNTS else 0


def _sector_sum_check(metric: str) -> dict:
    tol = _tol(metric, SECTOR_SUM_TOLERANCE)
    return {
        "name": f"sector_{metric}_equals_sum_of_subsectors_from_{FIRST_FLAGGED_YEAR}",
        "description": (
            f"From {FIRST_FLAGGED_YEAR}, the {SECTOR} row (NAICS 62) equals the "
            f"sum of its subsector rows (621-624) for {metric} at the same year, "
            f"place and ownership, within {tol} (each row's annual average is "
            "rounded separately; total wages are exact), wherever the sector and "
            "every subsector row present are published (a withheld NULL "
            "anywhere in the group skips it). A subsector with no row has no "
            "establishments there. Not checked for 2000, BLS's reconstructed "
            "history, which leaves withheld cells out entirely. Pivot-style."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, ownership,"
            f"    MAX(CASE WHEN industry = '{SECTOR}' THEN {metric} END) AS sector,"
            f"    SUM(CASE WHEN industry <> '{SECTOR}' THEN {metric} END) AS subs,"
            f"    COUNT(CASE WHEN industry <> '{SECTOR}' THEN 1 END) AS n_sub,"
            f"    COUNT(CASE WHEN industry <> '{SECTOR}' AND {metric} IS NULL"
            "          THEN 1 END) AS null_sub"
            f"  FROM {{object}} WHERE year >= {FIRST_FLAGGED_YEAR}"
            "  GROUP BY year, county_fips, ownership"
            ") WHERE sector IS NOT NULL AND n_sub > 0 AND null_sub = 0"
            f"  AND ABS(sector - subs) > {tol}"
        ),
        "mustBe": 0,
    }


def _county_sum_check(metric: str) -> dict:
    tol = _tol(metric, COUNTY_SUM_TOLERANCE)
    return {
        "name": f"published_county_{metric}_never_above_state",
        "description": (
            f"For each year, industry and ownership, the published (non-NULL) "
            f"county {metric} values sum to no more than the state row's "
            f"(within {tol}: each county's annual average is rounded "
            "separately; total wages are exact). The state row also holds the "
            "withheld county cells and the establishments with no county (BLS "
            "area 13999, not served), so the counties are a lower bound, never "
            "a partition of the state. Pivot-style, never a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, industry, ownership,"
            f"    MAX(CASE WHEN county_fips IS NULL THEN {metric} END) AS state,"
            f"    SUM(CASE WHEN county_fips IS NOT NULL THEN {metric} END)"
            "      AS county_sum"
            "  FROM {object}"
            "  GROUP BY year, industry, ownership"
            ") WHERE state IS NOT NULL AND county_sum IS NOT NULL"
            f"  AND county_sum > state + {tol}"
        ),
        "mustBe": 0,
    }


def _subsector_bound_check() -> dict:
    conditions = " OR ".join(
        f"(s_{m} IS NOT NULL AND max_{m} IS NOT NULL"
        f" AND max_{m} > s_{m} + {_tol(m, SUBSECTOR_TOLERANCE)})"
        for m in _SUMMED
    )
    selects = ", ".join(
        f"MAX(CASE WHEN industry = '{SECTOR}' THEN {m} END) AS s_{m},"
        f" MAX(CASE WHEN industry <> '{SECTOR}' THEN {m} END) AS max_{m}"
        for m in _SUMMED
    )
    return {
        "name": "no_subsector_above_its_sector",
        "description": (
            "Every year (2000 included): no published subsector row (621-624) "
            f"exceeds the {SECTOR} row (NAICS 62) at the same year, place and "
            "ownership in employment or establishments (within 1, rounding) or "
            "total wages (exact). NULL-guarded; pivot-style."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, county_fips, ownership, {selects}"
            "  FROM {object} GROUP BY year, county_fips, ownership"
            f") WHERE {conditions}"
        ),
        "mustBe": 0,
    }


QUALITY_CHECKS = [
    *(_sector_sum_check(m) for m in _SUMMED),
    _subsector_bound_check(),
    {
        "name": f"sector_and_subsector_rows_coexist_from_{FIRST_FLAGGED_YEAR}",
        "description": (
            f"From {FIRST_FLAGGED_YEAR}, every year-place-ownership group that "
            f"has a {SECTOR} row has at least one subsector row and vice versa "
            "(withheld cells are rows with NULL figures, not missing rows). "
            "The 2000 reconstructed history leaves withheld cells out, so it "
            "is exempt."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, county_fips, ownership,"
            f"    COUNT(CASE WHEN industry = '{SECTOR}' THEN 1 END) AS n_sector,"
            f"    COUNT(CASE WHEN industry <> '{SECTOR}' THEN 1 END) AS n_sub"
            f"  FROM {{object}} WHERE year >= {FIRST_FLAGGED_YEAR}"
            "  GROUP BY year, county_fips, ownership"
            ") WHERE (n_sector = 0) <> (n_sub = 0)"
        ),
        "mustBe": 0,
    },
    *(_county_sum_check(m) for m in _SUMMED),
    {
        "name": "county_rows_have_a_state_row",
        "description": (
            "Every industry x ownership published for a county in a year is "
            "also published for the state that year (the state row may itself "
            "be withheld, i.e. NULL figures, but it exists)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, industry, ownership,"
            "    COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS n_state,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL THEN 1 END) AS n_county"
            "  FROM {object}"
            "  GROUP BY year, industry, ownership"
            ") WHERE n_state <> 1 AND n_county > 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "wages_and_location_quotient_null_exactly_with_employment",
        "description": (
            "BLS withholds a cell's employment, wages and location quotient "
            "together (disclosure code N; the location quotient's own flag "
            "equals it on every row): total_wages and "
            "employment_location_quotient are NULL exactly when num_employees "
            "is."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE (num_employees IS NULL) <> (total_wages IS NULL)"
            "    OR (num_employees IS NULL) <> (employment_location_quotient IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "average_pay_null_only_when_withheld_or_no_employment",
        "description": (
            "avg_annual_pay is NULL on every withheld row (num_employees NULL) "
            "and otherwise only where average employment rounds to 0 (BLS "
            "prints 0 for an average over no jobs; masked as undefined)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE (num_employees IS NULL AND avg_annual_pay IS NOT NULL)"
            "    OR (avg_annual_pay IS NULL AND num_employees IS NOT NULL"
            "        AND num_employees <> 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "establishments_null_only_on_2001_2003_withheld_rows",
        "description": (
            "BLS publishes the establishment count even for withheld cells, "
            "except in 2001-2003, when withheld rows print it as 0 too: "
            "num_establishments is NULL only on a withheld row (num_employees "
            "NULL) in 2001-2003."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_establishments IS NULL"
            f"   AND NOT (year IN ({_year_list(ESTABS_WITHHELD_YEARS)})"
            "            AND num_employees IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "no_withheld_cells_in_2000",
        "description": (
            "Structural fact of BLS's reconstructed 2000 history: withheld "
            "cells were left out entirely, so every 2000 row is published "
            "(a missing 2000 row may be a withheld cell)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE year IN ({_year_list(RECONSTRUCTED_HISTORY_YEARS)})"
            "   AND num_employees IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "average_pay_consistent_with_wages_and_rounded_employment",
        "description": (
            "BLS computes average annual pay as total wages / UNROUNDED average "
            "employment, then rounds both: so |avg_annual_pay x num_employees - "
            "total_wages| is at most 0.5 x avg_annual_pay + 0.5 x num_employees "
            "+ 0.25 on every row (the error bound of the two roundings). A small "
            "cell's pay can sit far from total_wages / num_employees (0.6 of a "
            "job prints as 1) and still pass; a pay paired with the wrong row "
            "cannot."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE avg_annual_pay IS NOT NULL AND num_employees IS NOT NULL"
            "   AND total_wages IS NOT NULL"
            "   AND ABS(CAST(avg_annual_pay AS DOUBLE) * num_employees - total_wages)"
            "       > 0.5 * avg_annual_pay + 0.5 * num_employees + 0.25"
        ),
        "mustBe": 0,
    },
    {
        "name": "average_pay_positive",
        "description": (
            "A published average annual pay is above 0 (BLS's 0 over no jobs is "
            "masked to NULL)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE avg_annual_pay IS NOT NULL AND avg_annual_pay <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "total_wages_non_negative",
        "description": "Total wages paid are never negative.",
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE total_wages IS NOT NULL AND total_wages < 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "district_code_always_null",
        "description": (
            "Structural fact: QCEW publishes no school-district geography, so "
            "district_code is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE district_code IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: QCEW publishes no census-tract geography, so "
            "tract_geoid is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

INDUSTRY_NON_ADDITIVE = {
    "column": "industry",
    "reason": (
        f"{SECTOR} is NAICS sector 62, the sum of its four subsectors "
        "(ambulatory_health_care_services, hospitals, "
        "nursing_and_residential_care_facilities, social_assistance): adding "
        "the sector to any subsector counts the same jobs, establishments and "
        "wages twice. The subsectors do not overlap one another; health care "
        "without social assistance is the sum of the first three where all "
        "three are published."
    ),
}

# Written from scratch (no ACS boilerplate: no periods, no MOEs, no district or
# tract rows). The caveats most likely to mislead lead, because Data Talk
# grounds on a 500-char sentence-truncated prefix: what is counted (jobs at the
# workplace), the BLS source, social assistance inside sector 62, withheld
# cells, and the missing ownership total.
LIMITATIONS = (
    "Counts JOBS by place of work, not residents: a person with two jobs counts "
    "twice. Source is the Bureau of Labor Statistics' Quarterly Census of "
    "Employment and Wages (QCEW), not the Census Bureau, covering jobs under "
    "unemployment insurance (no self-employed). Sector 62 includes social "
    "assistance (child day care, food banks), which is not health care. NULLs "
    "are cells BLS withheld for confidentiality (or a pay printed as 0): never "
    "zero, never to be filled from a total minus the published parts. There is "
    "no total across ownerships. "
    "Each row is one industry and one ownership (federal, state or local "
    "government, or private); the four ownerships add to the industry's total "
    "only where none is withheld. BLS withheld most small county cells (about "
    "three in five county rows in 2001-2021, one in four to three in ten from "
    "2022), and in 2001-2003 it withheld the establishment count of those "
    "cells too. 2000 is BLS's reconstructed NAICS history: withheld cells there "
    "have no row at all, so a missing 2000 row may be a withheld cell, and 26 "
    "counties have no 2000 row; from 2001 a missing row means BLS counted no "
    "establishment in that industry and ownership there. The counties never "
    "add up to the state row: the state also "
    "holds the withheld county cells and the jobs at establishments with no "
    "county (not served). Employment is the average of the 12 monthly counts; "
    "establishments the average of the four quarterly counts; wages are the "
    "year's total, in current dollars (not adjusted for inflation). Average "
    "annual pay is BLS's total wages divided by unrounded average employment, "
    "so in a cell of a few jobs it can differ a lot from total_wages / "
    "num_employees, and pay pooled over several rows as SUM(total_wages) / "
    "SUM(num_employees) is an approximation that can be far off when the rows "
    "hold only a few jobs. Where BLS printed a pay of 0 (only on cells whose "
    "average employment rounds to 0) the pay is NULL as undefined, not "
    "withheld; other cells whose employment rounds to 0 keep BLS's positive "
    "pay. The location quotient compares the industry's share of all of "
    "the area's jobs with its share of all U.S. jobs. BLS revises recent QCEW "
    "data, so the newest year can change. State and county geography only; "
    "there is no school-district or tract geography."
)

USAGE = (
    "Star-schema fact table at state and county grain. Join the counties "
    "dimension on county_fips (NULL on the state row); district_code and "
    "tract_geoid are always NULL. Pin one industry and one ownership: neither "
    f"has a total value. For the headline figure use industry '{SECTOR}' and "
    "ownership 'private' (82-91%% of the sector's statewide jobs), or add the four "
    "ownerships where none is NULL. Never add the sector to a subsector; the "
    "four subsectors add to the sector (within rounding), and health care "
    "without social assistance is ambulatory_health_care_services + hospitals "
    "+ nursing_and_residential_care_facilities where all three are published. "
    "Average pay for several places or rows together is approximately "
    "SUM(total_wages) / SUM(num_employees), never an average of "
    "avg_annual_pay: BLS divides by unrounded employment and num_employees is "
    "rounded, so the approximation is close for large cells but can be far off "
    "when the rows pooled hold only a few jobs. NULL is withheld, not zero, "
    "except avg_annual_pay where BLS printed a pay of 0 (undefined, not "
    "withheld). Read directly with DuckDB over Parquet."
)

_WITHHELD_NULL_MEANING = (
    "NULL where BLS withheld the cell to protect employer confidentiality "
    "(disclosure code N; the source prints 0): not zero, and never to be "
    "derived from a total minus the published parts. In 2000 withheld cells "
    "have no row at all."
)


# The in-code schema declaration (STANDARD_COLUMNS minus detail_level, in
# parquet order); projected verbatim into the contract's properties.
COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": YEARS[-1],
        "description": (
            "Calendar year of the QCEW annual averages (January-December): "
            "employment is the average of the 12 monthly job counts, "
            "establishments the average of the four quarterly counts, and wages "
            f"the year's total. Served {YEARS[0]}-{YEARS[-1]}; {YEARS[0]} is "
            "BLS's reconstructed NAICS history (QCEW was tabulated on the older "
            "SIC system before 2001), with withheld cells left out rather than "
            "flagged."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (state 13 + county), the county where the "
            "jobs are located. Populated only on county-level rows; NULL on the "
            "state rows."
        ),
    },
    {
        "name": "district_code",
        "type": "string",
        "description": (
            "Always NULL: QCEW publishes no school-district geography. Kept for "
            "the census domain's standard key shape."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: QCEW publishes no census-tract geography. Kept for "
            "the census domain's standard key shape."
        ),
    },
    {
        "name": "industry",
        "type": "string",
        "nullable": False,
        "validValues": INDUSTRY_VALUES,
        "example": SECTOR,
        "short_description": (
            "NAICS sector 62 (health care and social assistance) or one of its "
            "four subsectors. The sector already includes the subsectors."
        ),
        "description": (
            f"Industry (NAICS): '{SECTOR}' is sector 62, the whole of the other "
            "four together; 'ambulatory_health_care_services' (621: doctors', "
            "dentists' and other practitioners' offices, outpatient centers, "
            "labs, home health care), 'hospitals' (622), "
            "'nursing_and_residential_care_facilities' (623) and "
            "'social_assistance' (624: child day care, food banks, vocational "
            "rehabilitation and other services, which are not health care). "
            "Never add the sector to a subsector. The subsectors add to the "
            "sector within rounding (from 2001, where all are published). There "
            "is no all-industries value: this topic covers sector 62 only."
        ),
    },
    {
        "name": "ownership",
        "type": "string",
        "nullable": False,
        "validValues": OWNERSHIP_VALUES,
        "example": "private",
        "short_description": (
            "Employer ownership: private, or federal, state or local government. "
            "No all-ownerships total is published."
        ),
        "description": (
            "Who owns the establishment (QCEW ownership code): 'private' (5), "
            "'federal_government' (1, e.g. Veterans Affairs hospitals), "
            "'state_government' (2, e.g. state hospitals and university medical "
            "centers) or 'local_government' (3, e.g. county hospital "
            "authorities). The four do not overlap, but BLS publishes no total "
            "across them for these industries: pick one, or add them where none "
            "is NULL. Private holds most of the sector's jobs (82%% statewide in "
            "2000, 91%% in 2025). Not every "
            "pair exists (no federal nursing and residential care; federal "
            "ambulatory care from 2004)."
        ),
    },
    {
        "name": "num_employees",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "label": "Average Employment (Jobs)",
        "example": 613199,
        "null_meaning": _WITHHELD_NULL_MEANING,
        "short_description": (
            "Average number of jobs during the year in the industry, ownership "
            "and place (place of work)."
        ),
        "description": (
            "Annual average employment (QCEW annual_avg_emplvl): the average of "
            "the 12 monthly counts of jobs covered by unemployment insurance, "
            "each the number of workers on the payroll for the pay period "
            "including the 12th of the month, counted where they work. A count "
            "of jobs, not people (a person with two jobs counts twice), and it "
            "excludes the self-employed. A published 0 is real: average "
            "employment under 0.5 (a job held for only a few months)."
        ),
    },
    {
        "name": "num_establishments",
        "type": "int64",
        "unit": "count",
        "label": "Average Establishments",
        "example": 35943,
        "null_meaning": (
            "NULL only on withheld cells in 2001-2003, when BLS printed the "
            "establishment count of a withheld cell as 0. From 2004 BLS "
            "publishes the count even when the cell's jobs and wages are "
            "withheld."
        ),
        "description": (
            "Annual average number of establishments (QCEW annual_avg_estabs): "
            "the average of the four quarterly counts of worksites (an office, "
            "clinic or hospital at one location, not a company) in the "
            "industry, ownership and place. Published for most withheld cells "
            "too (from 2004). A published 0 is a rounded average under 0.5."
        ),
    },
    {
        "name": "total_wages",
        "type": "int64",
        "unit": "currency",
        "label": "Total Annual Wages",
        "example": 39406569579,
        "null_meaning": _WITHHELD_NULL_MEANING,
        "description": (
            "Total wages paid during the year (QCEW total_annual_wages), in "
            "current dollars (not adjusted for inflation): pay including "
            "bonuses, tips and some employer contributions to deferred "
            "compensation, as reported for unemployment insurance. Adds across "
            "places, ownerships and subsectors (never the sector plus a "
            "subsector). The numerator of the pooled average pay."
        ),
    },
    {
        "name": "avg_annual_pay",
        "type": "int64",
        "unit": "currency",
        "label": "Average Annual Pay",
        "example": 67024,
        "null_meaning": (
            _WITHHELD_NULL_MEANING
            + " Also NULL, though not withheld, where BLS printed a pay of 0 "
            "(only on cells whose average employment rounds to 0): an average "
            "over no jobs is undefined (masked). A cell whose employment rounds "
            "to 0 but whose published pay is above 0 keeps that pay."
        ),
        "description": (
            "Average annual pay per job (QCEW avg_annual_pay), current dollars: "
            "total wages divided by the UNROUNDED annual average employment, as "
            "published. Because num_employees is rounded, a cell of a few jobs "
            "can show pay well away from total_wages / num_employees; for 100 or "
            "more jobs they agree within 0.5%%. Pay for several places or rows "
            "together is approximately SUM(total_wages) / SUM(num_employees), "
            "never an average of this column: close for large cells, but rows "
            "of only a few jobs can push it far off (num_employees is rounded). "
            "BLS's average weekly wage is this / 52 and is not served. Where BLS "
            "printed 0 (only on cells whose average employment rounds to 0) the "
            "value is NULL: an average over no jobs is undefined, and a 0 "
            "average beside positive wages is impossible."
        ),
    },
    {
        "name": "employment_location_quotient",
        "type": "float64",
        "unit": "ratio",
        "label": "Employment Location Quotient",
        "example": 0.98,
        "null_meaning": _WITHHELD_NULL_MEANING,
        "description": (
            "BLS employment location quotient (QCEW lq_annual_avg_emplvl), "
            "rounded to 2 decimals: this industry-and-ownership's share of ALL "
            "jobs in the place (every industry and ownership) divided by the "
            "same share for the United States. 1.0 = the same concentration as "
            "the nation, 2.0 = twice it, 0.5 = half; a county with a sizable "
            "employer in an industry-ownership pair that is rare nationally "
            "(e.g. a state-run social assistance facility) can run very high "
            "(up to about 285). Compares places; never add or average it."
        ),
    },
]


# --- Bronze reading -------------------------------------------------------------------


def discover_files() -> list[tuple[int, str, Path]]:
    """The pinned (year, industry) bronze set; hard-fail on a missing or stray file."""
    expected: dict[Path, tuple[int, str]] = {}
    for year in YEARS:
        for code in INDUSTRIES:
            name = (
                bulk_member(year, code) if year in BULK_YEARS else api_file(year, code)
            )
            expected[BRONZE_DIR / name] = (year, code)
    found = set(BRONZE_DIR.glob("*.csv"))
    missing = sorted(p.name for p in set(expected) - found)
    extra = sorted(p.name for p in found - set(expected))
    if missing or extra:
        raise ValueError(f"bronze set drift: missing {missing}, unexpected {extra}")
    return sorted(
        ((y, c, p) for p, (y, c) in expected.items()), key=lambda t: (t[0], t[1])
    )


def read_file(
    path: Path, year: int, code: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Read one national industry file (all-Utf8) and return its Georgia rows.

    Era by column signature, cross-checked against the filename form; the
    era's full column list pinned both ways; the national row count goes on
    the file record, the Georgia row count is the per-year bronze input.
    """
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    era = detect_era_by_columns(df, ERA_SIGNATURES)
    expected_era = ERA_BULK if year in BULK_YEARS else ERA_API
    if era != expected_era:
        raise ValueError(f"{path.name}: era {era!r}, filename says {expected_era!r}")
    # Column coverage both ways and in order: a missing column would silently
    # NULL a metric; an unexpected one is a layout change nobody has reviewed.
    require_columns(df, ERA_COLUMNS[era], path.name)
    if df.columns != ERA_COLUMNS[era]:
        raise ValueError(f"{path.name}: columns differ from the pinned {era} layout")
    manifest.record_file(path, year, era, df.height, df.columns)

    # National file: keep Georgia (area_fips 13xxx; MSAs are "C####", other
    # states other prefixes). Logged with sample dropped areas; not a per-year
    # filter event because the Georgia rows are this topic's bronze input.
    is_georgia = pl.col("area_fips").str.starts_with(GEORGIA_PREFIX)
    georgia = df.filter(is_georgia)
    sample = df.filter(~is_georgia)["area_fips"].unique().sort().head(3).to_list()
    if era == ERA_BULK:
        check_bulk_labels(georgia, code, path.name)
        georgia = georgia.drop(BULK_TITLES).rename(BULK_RENAMES)
    manifest.record_bronze(year, georgia.height)
    logger.info(
        f"{path.name} ({era}): kept {georgia.height} Georgia rows of "
        f"{df.height:,} (dropped other areas, e.g. {sample})"
    )
    return georgia


def check_bulk_labels(georgia: pl.DataFrame, code: str, name: str) -> None:
    """Bulk era: every (code, title) pair must be the pinned pair."""
    problems = []
    own = georgia.select("own_code", "own_title").unique().rows()
    bad_own = [p for p in own if OWNERSHIP_TITLES.get(p[0]) != p[1]]
    if bad_own:
        problems.append(f"own titles {bad_own}")
    titles = set(georgia["industry_title"].unique())
    if titles != {INDUSTRIES[code]}:
        problems.append(f"industry titles {sorted(titles)}")
    areas = georgia.filter(pl.col("area_fips").is_in(list(AREA_TITLES)))
    bad_area = [
        p
        for p in areas.select("area_fips", "area_title").unique().rows()
        if AREA_TITLES[p[0]] != p[1]
    ]
    if bad_area:
        problems.append(f"area titles {bad_area}")
    if problems:
        raise ValueError(f"{name}: unpinned bulk labels: {problems}")


def check_identity(georgia: pl.DataFrame, year: int, code: str, name: str) -> None:
    """Hard-fail unless the Georgia rows are the (year, industry) the name says.

    year / industry match the filename; quarter 'A' (annual) and size class 0
    (all sizes); ownership codes are the four pinned ones; areas are 13000,
    5-digit counties 13001-13321 or 13999; the aggregation level matches the
    area kind and the industry's digits; one row per (area, ownership).
    """
    problems = []
    checks = {
        "year": {str(year)},
        "industry_code": {code},
        "qtr": {"A"},
        "size_code": {"0"},
    }
    for col, allowed in checks.items():
        seen = set(georgia[col].unique())
        if seen != allowed:
            problems.append(f"{col} {sorted(seen, key=str)}")
    own = set(georgia["own_code"].unique()) - set(OWNERSHIP_MAP)
    if own:
        problems.append(f"unmapped own_code {sorted(own)}")
    # 13000, 13999 and the counties are all "13" + 3 digits; which county codes
    # exist is the counties-dimension FK check's job at validation time.
    bad_area = georgia.filter(~pl.col("area_fips").str.contains(r"^13\d{3}$"))
    if bad_area.height:
        problems.append(f"unexpected areas {sorted(bad_area['area_fips'].unique())}")
    agglvl = AGGLVL_BY_DIGITS[len(code)]
    bad_lvl = georgia.filter(
        pl.col("agglvl_code")
        != pl.when(pl.col("area_fips") == STATE_AREA)
        .then(pl.lit(agglvl["state"]))
        .otherwise(pl.lit(agglvl["county"]))
    )
    if bad_lvl.height:
        problems.append(f"{bad_lvl.height} rows with an unexpected agglvl_code")
    if georgia.select("area_fips", "own_code").is_duplicated().any():
        problems.append("duplicate (area_fips, own_code) rows")
    if problems:
        raise ValueError(f"{name}: identity check failed: {problems}")


def cast_and_flag(georgia: pl.DataFrame, year: int, name: str) -> pl.DataFrame:
    """Type the metric columns (strict) and the disclosure flag; check the N rows.

    strict=True and a no-NULL check on purpose: every Georgia metric cell is
    numeric (structure doc), so an empty or non-numeric cell is schema drift,
    not suppression (suppression is the disclosure flag). Then the placeholder
    convention: every 'N' row prints 0 in each withheld column (and in the
    establishment count in ESTABS_WITHHELD_YEARS); the reconstructed-history
    year has no 'N' row; the location quotient's flag equals the cell's.
    """
    try:
        typed = georgia.with_columns(
            *(pl.col(c).cast(pl.Int64, strict=True) for c in INT_SOURCE_COLUMNS),
            pl.col(LQ_SOURCE_COLUMN).cast(pl.Float64, strict=True),
            pl.col("disclosure_code").fill_null(""),
            pl.col("lq_disclosure_code").fill_null(""),
        )
    except pl.exceptions.InvalidOperationError as exc:
        raise ValueError(f"{name}: non-numeric metric cell ({exc})") from exc
    nulls = {
        c: n
        for c, n in typed.select(
            pl.col(*INT_SOURCE_COLUMNS, LQ_SOURCE_COLUMN).null_count()
        )
        .row(0, named=True)
        .items()
        if n
    }
    if nulls:
        raise ValueError(f"{name}: empty metric cells in Georgia rows {nulls}")
    flags = set(typed["disclosure_code"].unique())
    if not flags <= {"", "N"}:
        raise ValueError(f"{name}: unexpected disclosure codes {sorted(flags)}")
    if typed.filter(pl.col("lq_disclosure_code") != pl.col("disclosure_code")).height:
        raise ValueError(f"{name}: lq_disclosure_code differs from disclosure_code")

    is_n = pl.col("disclosure_code") == "N"
    n_rows = typed.filter(is_n)
    if year in RECONSTRUCTED_HISTORY_YEARS and n_rows.height:
        raise ValueError(
            f"{name}: {n_rows.height} 'N' rows in a reconstructed-history year "
            "(withheld cells were expected to be absent)"
        )
    # Every 'N' row must print 0 in each withheld column; a nonzero value would
    # mean the placeholder convention changed and NULLing would discard data.
    zero_cols = WITHHELD_ON_N + (
        ["annual_avg_estabs"] if year in ESTABS_WITHHELD_YEARS else []
    )
    nonzero_counts = n_rows.select(
        (pl.col(c) != 0).sum().alias(c) for c in zero_cols
    ).row(0, named=True)
    nonzero = {c: n for c, n in nonzero_counts.items() if n}
    if nonzero:
        raise ValueError(
            f"{name}: 'N' rows with a nonzero withheld value {nonzero}; the "
            "placeholder convention changed"
        )
    return typed


def note_weekly_wage_redundant(df: pl.DataFrame, name: str) -> tuple[int, float]:
    """Prove the dropped weekly wage is average annual pay / 52 (hard-fail if not).

    Disclosed rows only (an 'N' row prints both as 0). Returns (rows checked,
    max |weekly - pay / 52|) for the manifest note.
    """
    disclosed = df.filter(pl.col("disclosure_code") != "N")
    if not disclosed.height:
        return 0, 0.0
    dev = (pl.col("annual_avg_wkly_wage") - pl.col("avg_annual_pay") / 52.0).abs()
    worst = float(disclosed.select(dev.max()).item())
    if worst > WEEKLY_WAGE_TOLERANCE:
        raise ValueError(
            f"{name}: weekly wage differs from annual pay / 52 by {worst} "
            f"(> {WEEKLY_WAGE_TOLERANCE}); it is no longer redundant"
        )
    return disclosed.height, worst


def to_gold(df: pl.DataFrame, year: int, manifest: TransformManifest) -> pl.DataFrame:
    """Typed, flagged Georgia rows (13999 already dropped) -> gold columns.

    Withheld cells become NULL here (the publisher's suppression, inherited):
    employment, wages, pay and location quotient on every 'N' row, and the
    establishment count too in ESTABS_WITHHELD_YEARS.
    """
    is_n = pl.col("disclosure_code") == "N"
    estabs_withheld = is_n & pl.lit(year in ESTABS_WITHHELD_YEARS)
    is_state = pl.col("area_fips") == STATE_AREA
    null_str = pl.lit(None, dtype=pl.Utf8)

    mapped = df.with_columns(
        pl.col("industry_code")
        .replace_strict(INDUSTRY_MAP, return_dtype=pl.Utf8)
        .alias("industry"),
        pl.col("own_code")
        .replace_strict(OWNERSHIP_MAP, return_dtype=pl.Utf8)
        .alias("ownership"),
    )
    manifest.record_categorical(
        column="industry",
        map_dict=INDUSTRY_MAP,
        bronze_series=mapped["industry_code"],
        gold_series=mapped["industry"],
    )
    manifest.record_categorical(
        column="ownership",
        map_dict=OWNERSHIP_MAP,
        bronze_series=mapped["own_code"],
        gold_series=mapped["ownership"],
    )

    def withheld(col: str, mask: pl.Expr = is_n) -> pl.Expr:
        return pl.when(mask).then(None).otherwise(pl.col(col))

    return mapped.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        # county_fips = area_fips on county rows; the state row (13000) gets
        # NULL. QCEW has no district or tract geography.
        pl.when(is_state)
        .then(null_str)
        .otherwise(pl.col("area_fips"))
        .alias("county_fips"),
        null_str.alias("district_code"),
        null_str.alias("tract_geoid"),
        "industry",
        "ownership",
        withheld("annual_avg_emplvl").alias("num_employees"),
        withheld("annual_avg_estabs", estabs_withheld).alias("num_establishments"),
        withheld("total_annual_wages").alias("total_wages"),
        withheld("avg_annual_pay").alias("avg_annual_pay"),
        withheld(LQ_SOURCE_COLUMN).alias("employment_location_quotient"),
        pl.when(is_state)
        .then(pl.lit("state"))
        .otherwise(pl.lit("county"))
        .alias("detail_level"),
    )


def transform_file(
    path: Path, year: int, code: str, manifest: TransformManifest, stats: dict
) -> pl.DataFrame:
    """Read, check and reshape one bronze file into gold rows."""
    georgia = read_file(path, year, code, manifest)
    check_identity(georgia, year, code, path.name)
    typed = cast_and_flag(georgia, year, path.name)

    checked, worst = note_weekly_wage_redundant(typed, path.name)
    wk = stats.setdefault("weekly_wage", {"rows_checked": 0, "max_abs_dev": 0.0})
    wk["rows_checked"] += checked
    wk["max_abs_dev"] = max(wk["max_abs_dev"], worst)

    # 13999 "Unknown Or Undefined, Georgia" is neither a county nor the state:
    # its jobs stay inside the state row; the row itself is not served.
    is_unknown = pl.col("area_fips") == UNKNOWN_COUNTY_AREA
    kept = typed.filter(~is_unknown)
    dropped = typed.height - kept.height
    manifest.record_filtered(year, dropped, "area_13999_unknown_or_undefined_county")
    if dropped:
        logger.info(
            f"{path.name}: dropped {dropped} row(s) for area {UNKNOWN_COUNTY_AREA} "
            "(Unknown Or Undefined, Georgia; counted in the state row)"
        )

    # Per-year withheld-cell tallies for the manifest note, in one pass.
    is_n = pl.col("disclosure_code") == "N"
    is_county = pl.col("area_fips") != STATE_AREA
    counts = kept.select(
        pl.len().alias("rows"),
        is_n.sum().alias("withheld_rows"),
        is_county.sum().alias("county_rows"),
        (is_n & is_county).sum().alias("withheld_county_rows"),
        (is_n & (pl.col("annual_avg_estabs") == 0))
        .sum()
        .alias("withheld_rows_zero_estabs"),
    ).row(0, named=True)
    per_year = stats.setdefault("withheld", {}).setdefault(year, {})
    for key, value in {**counts, "dropped_13999_rows": dropped}.items():
        per_year[key] = per_year.get(key, 0) + int(value)
    return to_gold(kept, year, manifest)


def check_estabs_withheld_years(stats: dict) -> None:
    """Hard-fail if a year outside ESTABS_WITHHELD_YEARS looks like the all-zero form.

    In 2001-2003 every 'N' row prints 0 establishments (asserted per file); from
    2004 a 0 on an 'N' row is a rounded average and rare. A served year where
    most 'N' rows print 0 establishments would be serving withheld zeros as
    real ones.
    """
    bad = {}
    for year, v in stats["withheld"].items():
        if year in ESTABS_WITHHELD_YEARS or not v["withheld_rows"]:
            continue
        share = v["withheld_rows_zero_estabs"] / v["withheld_rows"]
        if share > MAX_ZERO_ESTABS_SHARE_OF_N_ROWS:
            bad[year] = round(share, 3)
    if bad:
        raise ValueError(
            "establishment count looks withheld (0) on most 'N' rows outside "
            f"{sorted(ESTABS_WITHHELD_YEARS)}: {bad}"
        )


# --- §4b mask -------------------------------------------------------------------------


def _null_undefined_average_pay(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL every published average annual pay of 0 (an average over no jobs).

    BLS prints 0 where average employment rounds to 0; an average over no jobs
    is undefined, and a few of these rows show wages paid beside the 0 (1 served
    row; 1 more in the dropped area 13999), which no real average allows. Every
    such row has num_employees = 0 (hard-fail otherwise: a 0 pay beside real
    employment would be a different defect).
    """
    zero_pay = pl.col("avg_annual_pay") == 0
    hits = df.filter(zero_pay)
    if hits.filter(pl.col("num_employees") != 0).height:
        raise ValueError("avg_annual_pay = 0 on a row with num_employees > 0")
    if not hits.height:
        return df
    years = sorted(int(y) for y in hits["year"].unique())
    with_wages = hits.filter(pl.col("total_wages") > 0).height
    manifest.record_masked(
        "avg_annual_pay",
        hits.height,
        "BLS prints average annual pay 0 where average employment rounds to 0: "
        f"an average over no jobs is undefined (wages paid beside the 0 on "
        f"{with_wages} of the rows)",
        years=years,
    )
    logger.warning(
        f"Masked {hits.height} avg_annual_pay = 0 values on 0-employment rows "
        f"({with_wages} with wages > 0) in years {years}"
    )
    return df.with_columns(
        pl.when(zero_pay)
        .then(None)
        .otherwise(pl.col("avg_annual_pay"))
        .alias("avg_annual_pay")
    )


# --- Manifest notes (reviewable cross-checks; the contract enforces them) -------------


def note_sector_vs_subsectors(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Min/max of sector - sum(subsectors) over fully published groups."""
    keys = ["year", "county_fips", "ownership"]
    is_sector = pl.col("industry") == SECTOR
    out = {}
    for m in _SUMMED:
        grouped = (
            df.group_by(keys)
            .agg(
                pl.col(m).filter(is_sector).first().alias("sector"),
                pl.col(m).filter(~is_sector).sum().alias("subs"),
                (~is_sector).sum().alias("n_sub"),
                (~is_sector & pl.col(m).is_null()).sum().alias("null_sub"),
            )
            .filter(
                pl.col("sector").is_not_null()
                & (pl.col("n_sub") > 0)
                & (pl.col("null_sub") == 0)
            )
            .with_columns((pl.col("sector") - pl.col("subs")).alias("diff"))
        )
        per = grouped.group_by(pl.col("year") >= FIRST_FLAGGED_YEAR).agg(
            pl.len().alias("groups"),
            pl.col("diff").min().alias("min_diff"),
            pl.col("diff").max().alias("max_diff"),
        )
        out[m] = {
            ("from_" + str(FIRST_FLAGGED_YEAR) if r["year"] else "2000"): {
                "groups": int(r["groups"]),
                "min_diff": int(r["min_diff"]),
                "max_diff": int(r["max_diff"]),
            }
            for r in per.iter_rows(named=True)
        }
    manifest.add_note("sector_minus_sum_of_subsectors", out)


def note_county_sums(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-metric max excess of the published counties over the state row."""
    keys = ["year", "industry", "ownership"]
    is_county = pl.col("county_fips").is_not_null()
    out = {}
    for m in _SUMMED:
        g = (
            df.group_by(keys)
            .agg(
                pl.col(m).filter(~is_county).first().alias("state"),
                pl.col(m).filter(is_county).sum().alias("county_sum"),
            )
            .filter(pl.col("state").is_not_null())
            .with_columns((pl.col("county_sum") - pl.col("state")).alias("excess"))
        )
        out[m] = {
            "cells": g.height,
            "max_county_excess_over_state": int(g["excess"].max()),
            "cells_with_counties_above_state": int((g["excess"] > 0).sum()),
        }
    manifest.add_note("published_counties_vs_state_row", out)


# --- Contract -------------------------------------------------------------------------


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Jobs, establishments and pay in Georgia's health care and social "
            "assistance industries (NAICS sector 62) from the U.S. Bureau of "
            "Labor Statistics' Quarterly Census of Employment and Wages (QCEW), "
            f"for the state and each of its {NUM_GEORGIA_COUNTIES} counties, "
            f"{YEARS[0]}-{YEARS[-1]}: average employment (the headline), average "
            "establishments, total wages, average annual pay and the employment "
            "location quotient, for the sector and its four subsectors "
            "(ambulatory care, hospitals, nursing and residential care, social "
            "assistance), by ownership (private, federal, state or local "
            "government). QCEW is a near-complete count of jobs covered by "
            "unemployment insurance, compiled from employers' tax reports and "
            "counted where people work; it is a Bureau of Labor Statistics "
            "source, not a Census Bureau one. Cells that could identify an "
            "employer are withheld by BLS and served as NULL."
        ),
        title="Health Care and Social Assistance Employment (BLS QCEW)",
        summary=(
            "Jobs, establishments and pay in Georgia's health care and social "
            f"assistance industries, statewide and by county, {YEARS[0]}-"
            f"{YEARS[-1]} (Bureau of Labor Statistics QCEW)."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Bureau of Labor Statistics, Quarterly Census of Employment and "
            "Wages (QCEW), annual averages: open-data CSV files "
            f"{API_YEARS[0]}-{API_YEARS[-1]}, annual-by-industry data files "
            f"{BULK_YEARS[0]}-{BULK_YEARS[-1]}"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(YEARS[0], YEARS[-1]),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        non_additive=[INDUSTRY_NON_ADDITIVE],
        pooled_rates=[
            {
                "column": "avg_annual_pay",
                "numerator": "total_wages",
                "denominator": "num_employees",
            }
        ],
        # Withheld cells are NULL (the source's placeholder zeros are never
        # served), so every 0 left in gold is a published value.
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "health care jobs",
                "healthcare workers",
                "hospital jobs",
                "nursing home jobs",
                "medical jobs",
                "jobs",
                "health care wages",
                "health care pay",
                "social assistance jobs",
                "QCEW",
            ],
            "es": [
                "empleos en salud",
                "trabajadores de la salud",
                "personal de salud",
                "empleo en hospitales",
                "hogares de ancianos",
                "salarios de salud",
                "asistencia social",
                "empleo",
                "trabajo",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames: list[pl.DataFrame] = []
    stats: dict = {}
    for year, code, path in discover_files():
        frames.append(transform_file(path, year, code, manifest, stats))
    check_estabs_withheld_years(stats)
    manifest.add_note(
        "withheld_cells_by_year",
        {
            "rule": (
                "disclosure_code 'N' -> NULL num_employees, total_wages, "
                "avg_annual_pay, employment_location_quotient; also "
                f"num_establishments in {sorted(ESTABS_WITHHELD_YEARS)}. "
                f"{sorted(RECONSTRUCTED_HISTORY_YEARS)} has no 'N' rows "
                "(withheld cells absent). Rows exclude area 13999."
            ),
            "per_year": {int(y): v for y, v in sorted(stats["withheld"].items())},
        },
    )
    manifest.add_note(
        "weekly_wage_dropped_as_redundant",
        {
            "rule": "annual_avg_wkly_wage == avg_annual_pay / 52 within "
            f"{WEEKLY_WAGE_TOLERANCE} on every disclosed Georgia row",
            **stats["weekly_wage"],
        },
    )

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is a no-op by construction: one file per (year, industry) and
    # one row per (area, ownership) in each (asserted in check_identity); the
    # explicit sort_col keeps the decision documented.
    before = combined.height
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="num_establishments"
    )
    if combined.height != before:
        raise ValueError(f"dedup removed {before - combined.height} rows; expected 0")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    combined = _null_undefined_average_pay(combined, manifest)

    note_sector_vs_subsectors(combined, manifest)
    note_county_sums(combined, manifest)
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")

    validate_output(combined, required_non_null=["year", *CATEGORY_KEYS])
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=CENSUS_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract()

    run_topic_validation(GOLD_DIR)
    logger.info("health_care_employment transform complete")


if __name__ == "__main__":
    main()
