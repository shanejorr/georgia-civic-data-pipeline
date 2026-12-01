"""Transform SAHIE bronze into the census ``uninsured`` gold table.

One row per estimate year x geography (Georgia + its 159 counties) x
race/ethnicity (``demographic``) x ``sex`` x ``age_bracket`` x
``income_to_poverty`` carrying the U.S. Census Bureau's Small Area Health
Insurance Estimates (SAHIE) for people UNDER 65: the published percent
uninsured as ``uninsured_rate`` (the key metric, a proportion), the number
uninsured (numerator), the group size (denominator) and the number insured,
each with its published 90% margin of error. SAHIE is model-based: every
figure is a Census Bureau estimate combining the American Community Survey
with administrative records and population estimates, not a direct count.

Measure-family verdict (structure doc): SINGLE TOPIC. Health insurance
status of people under 65 in a demographic group. ``num_uninsured`` (NUI)
and ``num_population`` (NIPR) are the key metric's numerator and denominator
(§2a criterion 2); ``num_insured`` (NIC) is the same event's complement
(criterion 4); the margins are same-event statistics. Age, sex, income range
and race are breakdown axes, not families.

Eras (one column signature in every file, so no column-based era detection
applies; the eras are methodological, documented by the Census Bureau, and
keyed on the year):

- 2006-2007: the CPS-based SAHIE series. The Census Bureau says it is not
  comparable with the ACS-based series, and the catalog (docs/health-data-
  sources.md H1) and the structure doc both say gold starts at 2008. The two
  years are read (read-loss accounted, identity and category pins checked)
  and then dropped whole, recorded with ``manifest.record_filtered``.
- 2008-2024: the ACS-based series, served. Category coverage grows by year
  (structure doc's era table): ``record_file`` gets an era label naming the
  category codes present, and the contract's ``value_coverage`` shows each
  value's first year.
- Within the served years, 2008-2012 and 2013+ differ in arithmetic only
  (measured on this bronze, not a published break): from 2013 the published
  counts add exactly (male + female = all; the 159 counties = the state row)
  and the published percent reproduces from the counts within rounding;
  2008-2012 are off by rounding (sexes within 1 person, counties within 16)
  and the published percent can differ from NUI / NIPR by up to 0.86 points.
  The quality checks carry that split (``EXACT_ADDITIVITY_FROM_YEAR``).

Design decisions (the judgment calls this module owns):

- **Race on ``demographic``, sex on a ``sex`` categorical.** SAHIE crosses
  race with sex (and age and income) at state level, and the ``demographic``
  FK can carry one category per row, so one axis must be a topic
  categorical. The census domain rule (src/etl/census/CLAUDE.md) puts a
  genuinely mutually exclusive race axis on ``demographic``
  (``population_by_race``, B03002) and an overlapping one on a topic
  categorical (``race_iteration``). SAHIE's race codes split Hispanic origin
  the way B03002 does - Hispanic of any race plus six not-Hispanic race-alone
  groups and not-Hispanic two-or-more races - but follow the Census Bureau
  population estimates' race categories, which have no "some other race"
  group (those people are counted in a specific race), so they are close to
  but not identical with ``population_by_race`` (which has an ``other``
  group). The seven groups partition the total (verified: 2021+ RACECAT 1-7
  sum to RACECAT 0 exactly), so race takes ``demographic`` with the same
  keys as ``population_by_race``.
  Sex (all / male / female, an exact partition) is the ``sex`` categorical
  with an ``all`` total. Race is published for the state only; county rows
  are always ``demographic = 'all'``. The race keys come from a pinned
  RACECAT code -> canonical key table (the census convention: the shared
  ``DEMOGRAPHIC_ALIASES`` carries none of SAHIE's labels), each code's label
  checked against the downloader's pin and every key against
  ``CANONICAL_DEMOGRAPHICS``.
- **Totals are ``all``.** ``age_bracket = 'all'`` is SAHIE's AGECAT 0
  ("Under 65 years"): everyone SAHIE covers, since the universe is under 65.
  Naming it ``all`` makes it the axis total every serving surface pins; the
  column description, ``limitations`` and ``usage`` say it means under 65.
- **Overlapping axes are ``non_additive``.** AGECAT bands nest (18-64 holds
  21-64, 40-64, 50-64 and 21-29; under 19 and 18-64 share 18-year-olds) and
  IPRCAT ranges are cumulative (<= 138% inside <= 200% inside <= 250%
  inside <= 400%; 138-400% inside <= 400%): both columns are declared
  non_additive so no surface presents a sum across their values as a total.
  Sex and race are partitions and need no declaration.
- **Served columns.** PCTUI / 100 (rounded to 3 decimals, which only strips
  float noise: 14.0 / 100 = 0.14000000000000001) and PCTUI_MOE / 100; NUI,
  NIPR, NIC and their margins as published integers. Dropped, with
  build-time proof they are redundant: every ``_LB90`` / ``_UB90`` bound
  (exactly PT -/+ MOE on every row; ``variables.json`` swaps the NIPR bound
  labels, the values do not), and the percent insured PCTIC (exactly 100 -
  PCTUI with a margin identical to PCTUI's on every 2008+ row). Not served:
  ``NAME`` (counties dimension), the ``*_DESC`` labels (pinned to their
  codes), ``GEOCAT`` (the detail level), the API echo columns ``time`` /
  ``state`` / ``county``.
- **PCTUI is served as published, never recomputed** (structure doc; Census
  practice): the rate is authoritative, the counts are its components.
- **NIPR_MOE = 0** occurs on exactly the income_to_poverty 'all' rows (every
  one of them, state and county; never on an income-range row): there the
  group size is a population-estimate control SAHIE treats as fixed. The 0
  is served as published (not NULLed: it is the source's statement, not a
  missing value), documented in the column description, and enforced as a
  biconditional quality check. Every other published margin is positive.
- ``year_meaning`` is not declared: ``year`` is the calendar year the model
  estimates (single-year ACS input), which is when the figures were measured.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- Detail levels: state (GEOCAT 040) and county (GEOCAT 050) only;
  ``district_code`` and ``tract_geoid`` are NULL on every row (the pep / nesd
  shape). ``county_fips`` = the 5-digit GEOID, asserted equal to the API's
  state + county components; state rows' GEOID is "13000" (asserted; the
  structure doc's "13" is the API's ``state`` component).
- Bronze reads use the census-level JSON reader (all-Utf8; the
  ``read_bronze_file`` equivalent for API JSON, read loss recorded) and a
  pinned column set checked both ways (missing or unexpected columns
  hard-fail); each file's YEAR / time / GEOCAT / state / GEOID and the
  159-county count are asserted, and every category (code, label) pair is
  checked against the downloader's pinned ``CATEGORIES`` before mapping, so a
  re-coded category hard-fails instead of mapping silently.
- Metric casts are ``strict=True`` (the structure doc found zero non-numeric,
  null or negative cells): a non-numeric cell is schema drift, not
  suppression. SAHIE publishes every modeled cell, so
  ``suppressed_to_null=False`` and every metric is non-NULL (a check).
- No §4b mask: every rate and margin is inside [0, 1] after scaling (PCTUI
  2.6-82.9, its margin 0.3-16.5), every count is positive (NIPR >= 17,
  NUI >= 3), and every component identity holds within rounding.
- Dedup tie-break is a documented no-op: one file per (year, level) and the
  structure doc found no duplicate keys, so the collision guard proves one
  row per key; ``sort_col="num_population"`` is explicit only to keep the
  decision recorded.

Quality checks authored (§15b): the sex partition (exact from 2013, within 1
before); the race partition (the seven groups sum exactly to 'all' wherever
all seven are published, and never exceed it); the county -> state
partition (exact from 2013, within 20 people before); the age-band and
income-range nesting bounds for all three counts plus the 138-400% band =
<= 400% minus <= 138% (within 1); uninsured + insured = group size (within
1); counts within the group size; the published rate against the counts'
ratio (within rounding from 2013, within 0.009 every year); the 0.1-point
grid of the rate and its margin; the NIPR_MOE = 0 <=> all-incomes rule;
positive rate / count margins; metrics never NULL; race rows only on the
state row; under_19 only at both sexes and all races; the per-year shape
(one state total row, 159 counties, every county cell in every county and at
the state); district_code / tract_geoid always NULL.

Usage:
    uv run python -m src.etl.census.sahie.uninsured.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census._readers import read_census_api_json, require_columns
from src.etl.census.sahie.uninsured.download import (
    BRONZE_DIR,
    CATEGORIES,
    DATASET,
    GEOCAT,
    LEVELS,
    MEASURES,
    N_COUNTIES,
    STATS,
    YEARS,
)
from src.utils.demographics import CANONICAL_DEMOGRAPHICS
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

TOPIC = "uninsured"
GOLD_DIR = Path("data/gold/census/uninsured")
SOURCE_URL = f"https://api.census.gov/data/{DATASET}"

FILE_RE = re.compile(r"^sahie_(?P<year>\d{4})_(?P<level>states|counties)\.json$")
LEVEL_DETAIL = {"states": "state", "counties": "county"}
GEORGIA_STATE_FIPS = "13"
# SAHIE's state GEOID is the state FIPS padded to the county width ("13000"),
# not the bare "13" (the structure doc's "13" is the API's `state` component).
STATE_GEOID = f"{GEORGIA_STATE_FIPS}000"

# SAHIE's ACS-based method starts with 2008; 2006-2007 are the CPS-based series
# the Census Bureau says not to compare with it (module docstring), so gold
# starts here.
ACS_FIRST_YEAR = 2008
SERVED_YEARS: tuple[int, ...] = tuple(y for y in YEARS if y >= ACS_FIRST_YEAR)

# From 2013 the published counts add exactly across sexes and counties and the
# published percent reproduces from the counts within rounding; 2008-2012 are
# off by rounding (measured on this bronze; module docstring). The quality
# checks use it as the tolerance switch.
EXACT_ADDITIVITY_FROM_YEAR = 2013

# --- Category maps (bronze code -> gold value) ------------------------------
# Keyed by the API code; each code's label is checked against the downloader's
# pinned CATEGORIES before mapping (check_category_pins), so a re-labelled code
# hard-fails rather than mapping to the wrong gold value.

# RACECAT -> demographics FK keys (the population estimates' race categories:
# no "some other race" group, so close to but not identical with
# population_by_race's B03002 groups):
# 'hispanic' = Hispanic or Latino of any race; every other group is the
# not-Hispanic race-alone group ('multiracial' = two or more races, not
# Hispanic). Asian (5) and NHPI (6) are published separately (no combined
# bucket anywhere), so they map to the split keys (§5b); codes 4-7 start 2021.
RACE_MAP: dict[str, str] = {
    "0": "all",
    "1": "white",
    "2": "black",
    "3": "hispanic",
    "4": "native_american",
    "5": "asian",
    "6": "pacific_islander",
    "7": "multiracial",
}
SEX_MAP: dict[str, str] = {"0": "all", "1": "male", "2": "female"}
# AGECAT 0 ("Under 65 years") is SAHIE's whole universe, served as 'all' so it
# is the axis total (module docstring). The others nest / overlap.
AGE_MAP: dict[str, str] = {
    "0": "all",
    "1": "18_64",
    "2": "40_64",
    "3": "50_64",
    "4": "under_19",
    "5": "21_64",
    "6": "21_29",
}
# IPRCAT: income as a percent of the poverty threshold. 1-4 are cumulative
# ("at or below"); 5 is the 138%-400% band (above 138, at or below 400).
INCOME_MAP: dict[str, str] = {
    "0": "all",
    "1": "at_or_below_200_pct",
    "2": "at_or_below_250_pct",
    "3": "at_or_below_138_pct",
    "4": "at_or_below_400_pct",
    "5": "138_to_400_pct",
}
# Gold column <- (bronze code column, map). Order = gold column order.
CATEGORY_COLUMNS: dict[str, tuple[str, dict[str, str]]] = {
    "demographic": ("RACECAT", RACE_MAP),
    "sex": ("SEXCAT", SEX_MAP),
    "age_bracket": ("AGECAT", AGE_MAP),
    "income_to_poverty": ("IPRCAT", INCOME_MAP),
}
for _gold, (_code_col, _map) in CATEGORY_COLUMNS.items():
    if set(_map) != set(CATEGORIES[_code_col]):
        raise RuntimeError(
            f"{_gold}: map codes {sorted(_map)} != pinned {_code_col} codes "
            f"{sorted(CATEGORIES[_code_col])} (download.CATEGORIES changed)"
        )

# Contract enum order (served value lists): the total first, then the bands
# from youngest / lowest income up - not the API's code order.
AGE_VALUES = ["all", "under_19", "18_64", "21_64", "21_29", "40_64", "50_64"]
INCOME_VALUES = [
    "all",
    "at_or_below_138_pct",
    "at_or_below_200_pct",
    "at_or_below_250_pct",
    "at_or_below_400_pct",
    "138_to_400_pct",
]
if set(AGE_VALUES) != set(AGE_MAP.values()) or set(INCOME_VALUES) != set(
    INCOME_MAP.values()
):
    raise RuntimeError("AGE_VALUES / INCOME_VALUES out of step with their maps")
RACE_GROUPS = [v for v in RACE_MAP.values() if v != "all"]
# The race keys go on the demographics FK: a pinned code -> key table (the
# census convention; DEMOGRAPHIC_ALIASES carries none of SAHIE's labels), so
# guard the keys against the canonical set at import.
_NON_CANONICAL = set(RACE_MAP.values()) - set(CANONICAL_DEMOGRAPHICS)
if _NON_CANONICAL:
    raise RuntimeError(f"non-canonical race keys {sorted(_NON_CANONICAL)}")

# --- Bronze columns -----------------------------------------------------------

LABEL_COLUMNS = {
    "AGECAT": "AGE_DESC",
    "IPRCAT": "IPR_DESC",
    "SEXCAT": "SEX_DESC",
    "RACECAT": "RACE_DESC",
}
MEASURE_COLUMNS = [f"{m}_{s}" for m in MEASURES for s in STATS]
REQUIRED_COLUMNS = [
    "NAME",
    "GEOCAT",
    "GEOID",
    "YEAR",
    *LABEL_COLUMNS,
    *LABEL_COLUMNS.values(),
    *MEASURE_COLUMNS,
    "time",
    "state",
]
COUNT_FAMILIES = ("NIPR", "NUI", "NIC")
PERCENT_FAMILIES = ("PCTUI", "PCTIC")

# --- Gold schema --------------------------------------------------------------

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "demographic",
    "sex",
    "age_bracket",
    "income_to_poverty",
    "uninsured_rate",
    "uninsured_rate_moe",
    "num_uninsured",
    "num_uninsured_moe",
    "num_population",
    "num_population_moe",
    "num_insured",
    "num_insured_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    "sex": pl.Utf8,
    "age_bracket": pl.Utf8,
    "income_to_poverty": pl.Utf8,
    "uninsured_rate": pl.Float64,
    "uninsured_rate_moe": pl.Float64,
    "num_uninsured": pl.Int64,
    "num_uninsured_moe": pl.Int64,
    "num_population": pl.Int64,
    "num_population_moe": pl.Int64,
    "num_insured": pl.Int64,
    "num_insured_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "uninsured_rate",
    "uninsured_rate_moe",
    "num_uninsured",
    "num_uninsured_moe",
    "num_population",
    "num_population_moe",
    "num_insured",
    "num_insured_moe",
]
CATEGORY_KEYS = list(CATEGORY_COLUMNS)
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid", *CATEGORY_KEYS]
# deduplicate_by_levels keys: the two grains SAHIE publishes.
DEDUP_KEYS = {
    "state": ["year", *CATEGORY_KEYS],
    "county": ["year", "county_fips", *CATEGORY_KEYS],
}

# --- Contract quality checks (§15b) ---------------------------------------------

_GEO = "year, county_fips, district_code, tract_geoid"
_COUNTS = ("num_population", "num_uninsured", "num_insured")
_TOTAL_CELL = (
    "demographic = 'all' AND sex = 'all' AND age_bracket = 'all'"
    " AND income_to_poverty = 'all'"
)
# Tolerances, all measured on the bronze (module docstring) with headroom.
_ROUNDING = f"CASE WHEN year >= {EXACT_ADDITIVITY_FROM_YEAR} THEN 0 ELSE 1 END"
# 2008-2012 county sums miss the state row by at most 16 people (159 counties'
# independent rounding); exact from 2013.
COUNTY_SUM_TOLERANCE_EARLY = 20
_COUNTY_TOL = (
    f"CASE WHEN year >= {EXACT_ADDITIVITY_FROM_YEAR} THEN 0"
    f" ELSE {COUNTY_SUM_TOLERANCE_EARLY} END"
)
# Published percent (one decimal) vs NUI / NIPR: half a 0.1-point step from
# 2013 (observed max exactly 0.0005); up to 0.00865 in 2008-2012.
RATE_ROUNDING_TOLERANCE = 0.000501
RATE_ANY_YEAR_TOLERANCE = 0.009

# Nesting pairs (subset, superset) on each overlapping axis.
AGE_NESTING = [
    ("50_64", "40_64"),
    ("40_64", "18_64"),
    ("21_29", "21_64"),
    ("21_64", "18_64"),
    ("18_64", "all"),
    ("under_19", "all"),
]
INCOME_NESTING = [
    ("at_or_below_138_pct", "at_or_below_200_pct"),
    ("at_or_below_200_pct", "at_or_below_250_pct"),
    ("at_or_below_250_pct", "at_or_below_400_pct"),
    ("at_or_below_400_pct", "all"),
    ("138_to_400_pct", "at_or_below_400_pct"),
]


def _alias(metric: str, value: str) -> str:
    return f"{metric}__{value}"


def _partition_check(
    name: str, axis: str, n_members: int, group: str, violation: str, description: str
) -> dict:
    """One-scan pivot over ``axis`` per ``group`` (never a self-join).

    Per count: ``t{i}`` the 'all' row, ``p{i}`` the members' sum, ``n{i}`` how
    many members carry a value; ``violation`` is written over those aliases
    (``{i}`` substituted per count) and OR-ed across the three counts.
    """
    pivots, violations = [], []
    for i, metric in enumerate(_COUNTS):
        pivots += [
            f"MAX(CASE WHEN {axis} = 'all' THEN {metric} END) AS t{i}",
            f"SUM(CASE WHEN {axis} <> 'all' THEN {metric} END) AS p{i}",
            f"COUNT(CASE WHEN {axis} <> 'all' AND {metric} IS NOT NULL THEN 1 END)"
            f" AS n{i}",
        ]
        violations.append("(" + violation.format(i=i, n=n_members) + ")")
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {group}, {', '.join(pivots)}"
            f" FROM {{object}} GROUP BY {group}) WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


def _nesting_check(axis: str, pairs: list[tuple[str, str]], others: str) -> dict:
    """Every nested band's counts are within its container's (all 3 counts)."""
    values = sorted({v for pair in pairs for v in pair})
    pivots = [
        f"MAX(CASE WHEN {axis} = '{v}' THEN {m} END) AS {_alias(m, v)}"
        for m in _COUNTS
        for v in values
    ]
    # NULL comparisons are NULL, so a band absent in a year never counts.
    violations = [
        f"{_alias(m, sub)} > {_alias(m, sup)}" for m in _COUNTS for sub, sup in pairs
    ]
    group = f"{_GEO}, {others}"
    return {
        "name": f"{axis}_nesting_bounds",
        "description": (
            f"The {axis} values nest: for every year x geography x {others} "
            "and each of num_population, num_uninsured and num_insured, a "
            "nested value never exceeds its container ("
            + "; ".join(f"{sub} <= {sup}" for sub, sup in pairs)
            + "). Holds on every bronze row. One-scan pivot, NULL-safe (a "
            "value not published that year is never compared)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {group}, {', '.join(pivots)}"
            f" FROM {{object}} GROUP BY {group}) WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


def _band_difference_check() -> dict:
    """138-400% band = (<= 400%) - (<= 138%) within 1 person (rounding)."""
    group = f"{_GEO}, demographic, sex, age_bracket"
    bands = ("138_to_400_pct", "at_or_below_400_pct", "at_or_below_138_pct")
    pivots = [
        f"MAX(CASE WHEN income_to_poverty = '{b}' THEN {m} END) AS {_alias(m, b)}"
        for m in _COUNTS
        for b in bands
    ]
    violations = [
        f"ABS({_alias(m, bands[0])} - ({_alias(m, bands[1])}"
        f" - {_alias(m, bands[2])})) > 1"
        for m in _COUNTS
    ]
    return {
        "name": "income_band_138_to_400_is_difference",
        "description": (
            "The 138_to_400_pct band is everyone at or below 400% of poverty "
            "minus everyone at or below 138%: for num_population, "
            "num_uninsured and num_insured, 138_to_400_pct = "
            "at_or_below_400_pct - at_or_below_138_pct within 1 person (each "
            "is rounded independently; observed differences are 0 or 1). "
            "NULL-safe: years without the band (before 2012) are skipped."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {group}, {', '.join(pivots)}"
            f" FROM {{object}} GROUP BY {group}) WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


QUALITY_CHECKS = [
    {
        "name": "rate_reproduces_from_counts_from_2013",
        "description": (
            f"From {EXACT_ADDITIVITY_FROM_YEAR} the published percent "
            "uninsured (one decimal) is num_uninsured / num_population "
            "rounded: uninsured_rate is within half a 0.1-point step "
            f"({RATE_ROUNDING_TOLERANCE}) of the counts' ratio. A pairing "
            "error between the rate and its counts breaks this. "
            "NULL/zero-guarded."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE year >= {EXACT_ADDITIVITY_FROM_YEAR}"
            " AND uninsured_rate IS NOT NULL AND num_uninsured IS NOT NULL"
            " AND num_population > 0"
            " AND ABS(uninsured_rate"
            " - CAST(num_uninsured AS DOUBLE) / num_population)"
            f" > {RATE_ROUNDING_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_close_to_counts_every_year",
        "description": (
            "In every year the published rate is within "
            f"{RATE_ANY_YEAR_TOLERANCE} (0.9 points) of num_uninsured / "
            "num_population. 2008-2012 publish percents that do not "
            "reproduce exactly from the published counts (observed maximum "
            "0.00865); the rate is served as published, never recomputed, "
            "and this bound still catches a mis-paired row."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE uninsured_rate IS NOT NULL AND num_uninsured IS NOT NULL"
            " AND num_population > 0"
            " AND ABS(uninsured_rate"
            " - CAST(num_uninsured AS DOUBLE) / num_population)"
            f" > {RATE_ANY_YEAR_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_and_margin_on_tenth_point_grid",
        "description": (
            "SAHIE publishes the percent uninsured and its margin to one "
            "decimal (0.1 point), so uninsured_rate x 1000 and "
            "uninsured_rate_moe x 1000 are whole numbers (tolerance 1e-6): a "
            "fractional value means a derived or mis-scaled figure leaked in."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (uninsured_rate IS NOT NULL AND ABS(uninsured_rate * 1000"
            " - ROUND(uninsured_rate * 1000)) > 1e-6)"
            " OR (uninsured_rate_moe IS NOT NULL AND ABS(uninsured_rate_moe"
            " * 1000 - ROUND(uninsured_rate_moe * 1000)) > 1e-6)"
        ),
        "mustBe": 0,
    },
    {
        "name": "uninsured_plus_insured_equals_population",
        "description": (
            "Component reconciliation: num_uninsured + num_insured = "
            "num_population within 1 person (the three are rounded "
            "independently; observed differences are -1, 0 or 1)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_uninsured IS NOT NULL"
            " AND num_insured IS NOT NULL AND num_population IS NOT NULL"
            " AND ABS(num_uninsured + num_insured - num_population) > 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_within_population",
        "description": (
            "Neither the uninsured nor the insured count exceeds the group "
            "size (strict subsets of num_population)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_population IS NOT NULL"
            " AND (num_uninsured > num_population"
            " OR num_insured > num_population)"
        ),
        "mustBe": 0,
    },
    {
        "name": "population_moe_zero_exactly_on_all_incomes",
        "description": (
            "Biconditional: num_population_moe is 0 on every income_to_poverty "
            "'all' row (the group size there is a population-estimate control "
            "SAHIE treats as fixed) and positive on every income-range row "
            "(the group size within an income range is itself modeled)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_population_moe IS NOT NULL"
            " AND (income_to_poverty = 'all') <> (num_population_moe = 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "margins_paired_on_all_income_rows",
        "description": (
            "Ties each margin to its row: on income_to_poverty 'all' rows the "
            "group size is fixed, so num_insured_moe equals num_uninsured_moe "
            "exactly, and from 2013 uninsured_rate_moe equals "
            "num_uninsured_moe / num_population within half a 0.1-point "
            "rounding step (2008-2012 published values do not reproduce that "
            "tightly). A swapped or mis-paired margin column fails here."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE income_to_poverty = 'all'"
            " AND (num_uninsured_moe <> num_insured_moe OR (year >= 2013"
            " AND ABS(uninsured_rate_moe"
            " - CAST(num_uninsured_moe AS DOUBLE) / num_population) > 0.000501))"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_and_count_margins_positive",
        "description": (
            "SAHIE publishes a strictly positive margin for every modeled "
            "rate and count (minimum 0.3 point and 1+ people in the bronze): "
            "a zero or negative uninsured_rate_moe, num_uninsured_moe or "
            "num_insured_moe is a transform defect."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE uninsured_rate_moe <= 0"
            " OR num_uninsured_moe <= 0 OR num_insured_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "metrics_never_null",
        "description": (
            "SAHIE publishes every modeled cell with no suppression, so a "
            "NULL in any metric column can only be a transform defect."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            + " OR ".join(f"{c} IS NULL" for c in METRIC_COLUMNS)
        ),
        "mustBe": 0,
    },
    _partition_check(
        "sex_partition_sums_to_all",
        "sex",
        2,
        f"{_GEO}, demographic, age_bracket, income_to_poverty",
        "t{i} IS NOT NULL AND n{i} = {n} AND ABS(p{i} - t{i}) > " + _ROUNDING,
        (
            "sex is an exact partition: male + female = the sex 'all' row "
            "for num_population, num_uninsured and num_insured, per year x "
            "geography x race x age x income - exactly from "
            f"{EXACT_ADDITIVITY_FROM_YEAR}, within 1 person (rounding) "
            "before. Only cells with both sexes are compared (under_19 is "
            "published for both sexes only)."
        ),
    ),
    _partition_check(
        "race_partition_sums_to_all",
        "demographic",
        len(RACE_GROUPS),
        f"{_GEO}, sex, age_bracket, income_to_poverty",
        "t{i} IS NOT NULL AND ((n{i} = {n} AND p{i} <> t{i}) OR p{i} > t{i})",
        (
            "The race/ethnicity groups are mutually exclusive: where all "
            f"{len(RACE_GROUPS)} groups are published (2021 on) they sum "
            "EXACTLY to the demographic 'all' row for num_population, "
            "num_uninsured and num_insured; where only white, black and "
            "hispanic are published (2008-2020) their sum never exceeds it."
        ),
    ),
    {
        "name": "county_rows_sum_to_state_row",
        "description": (
            "SAHIE controls its county estimates to the state estimates: for "
            "every year x race x sex x age x income cell published in all "
            f"{N_COUNTIES} counties, the county num_population, num_uninsured "
            "and num_insured sum to the state row exactly from "
            f"{EXACT_ADDITIVITY_FROM_YEAR} and within "
            f"{COUNTY_SUM_TOLERANCE_EARLY} people before (observed maximum "
            "16, independent rounding of 159 counties). Pivot-style."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, demographic, sex, age_bracket,"
            " income_to_poverty, "
            + ", ".join(
                f"MAX(CASE WHEN county_fips IS NULL THEN {m} END) AS s{i},"
                f" SUM(CASE WHEN county_fips IS NOT NULL THEN {m} END) AS c{i},"
                f" COUNT(CASE WHEN county_fips IS NOT NULL AND {m} IS NOT NULL"
                f" THEN 1 END) AS n{i}"
                for i, m in enumerate(_COUNTS)
            )
            + " FROM {object} GROUP BY year, demographic, sex, age_bracket,"
            " income_to_poverty) WHERE "
            + " OR ".join(
                f"(s{i} IS NOT NULL AND n{i} = {N_COUNTIES}"
                f" AND ABS(c{i} - s{i}) > {_COUNTY_TOL})"
                for i in range(len(_COUNTS))
            )
        ),
        "mustBe": 0,
    },
    _nesting_check("age_bracket", AGE_NESTING, "demographic, sex, income_to_poverty"),
    _nesting_check(
        "income_to_poverty", INCOME_NESTING, "demographic, sex, age_bracket"
    ),
    _band_difference_check(),
    {
        "name": "race_rows_only_on_state_row",
        "description": (
            "Structural fact: SAHIE publishes race/ethnicity for the state "
            "only, so a demographic other than 'all' never appears on a "
            "county row."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE demographic <> 'all'"
            " AND county_fips IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "under_19_only_both_sexes_all_races",
        "description": (
            "Structural fact: SAHIE publishes the under-19 band for both "
            "sexes and all races only, so age_bracket 'under_19' appears only "
            "with sex 'all' and demographic 'all'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE age_bracket = 'under_19'"
            " AND (sex <> 'all' OR demographic <> 'all')"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_state_total_and_159_counties_per_year",
        "description": (
            "Shape the partition checks assume: every year carries exactly "
            f"one state total row (all four axes 'all') and {N_COUNTIES} "
            "distinct counties."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(DISTINCT county_fips) AS n_county,"
            f" COUNT(CASE WHEN county_fips IS NULL AND {_TOTAL_CELL}"
            " THEN 1 END) AS n_state_total"
            " FROM {object} GROUP BY year)"
            f" WHERE n_county <> {N_COUNTIES} OR n_state_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_cells_in_every_county_and_at_state",
        "description": (
            "Completeness: every race x sex x age x income cell published "
            f"for any county in a year is published for all {N_COUNTIES} "
            "counties and for the state, so no county is missing a row the "
            "others carry."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, demographic, sex, age_bracket,"
            " income_to_poverty,"
            " COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS n_state,"
            " COUNT(CASE WHEN county_fips IS NOT NULL THEN 1 END) AS n_county"
            " FROM {object} GROUP BY year, demographic, sex, age_bracket,"
            " income_to_poverty)"
            f" WHERE n_county > 0 AND (n_state <> 1 OR n_county <> {N_COUNTIES})"
        ),
        "mustBe": 0,
    },
    {
        "name": "district_code_always_null",
        "description": (
            "Structural fact: SAHIE publishes no school-district geography, "
            "so district_code is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE district_code IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: SAHIE publishes no census-tract geography, so "
            "tract_geoid is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

AGE_NON_ADDITIVE = {
    "column": "age_bracket",
    "reason": (
        "The age bands nest and overlap: 18_64 contains 21_64, 40_64, 50_64 "
        "and 21_29, and under_19 and 18_64 both include 18-year-olds, so "
        "counts summed across age bands count people more than once. 'all' "
        "(everyone under 65) is the total."
    ),
}
INCOME_NON_ADDITIVE = {
    "column": "income_to_poverty",
    "reason": (
        "The income ranges are cumulative and overlap: at_or_below_138_pct is "
        "inside at_or_below_200_pct, which is inside at_or_below_250_pct and "
        "at_or_below_400_pct, and 138_to_400_pct is inside "
        "at_or_below_400_pct, so counts summed across ranges count people "
        "more than once. 'all' (every income) is the total."
    ),
}

# The caveats most likely to mislead lead, because Data Talk grounds on a
# 500-char sentence-truncated prefix of this text: the under-65 universe, the
# model-based nature, the overlapping axes and the state-only race axis.
LIMITATIONS = (
    "People UNDER 65 only: SAHIE publishes nothing for ages 65 and older, so "
    "uninsured_rate is the under-65 rate (age_bracket 'all' means under 65), "
    "not an all-ages rate. Every figure is a Census Bureau model-based "
    "estimate, not a direct count. age_bracket and income_to_poverty values "
    "overlap: never add across them. Race/ethnicity (demographic) is "
    "state-only, never for under_19; native_american, asian, "
    "pacific_islander and multiracial start in 2021. Before 2021 only white, "
    "black and hispanic are published, so the groups do not sum to 'all' "
    "until 2021. The model "
    "combines American Community Survey responses with administrative "
    "records and population estimates. Not comparable with "
    "census/acs/health_insurance_by_citizenship, which covers all ages over "
    "a pooled multi-year survey period. "
    "year is a single estimate year, an annual series rather than "
    "a pooled period: year-to-year change can be read, but judge it against "
    "both years' 90 percent margins of error (the *_moe columns). 2008-2024 "
    "are served; the 2006-2007 estimates, made with an earlier method based "
    "on the Current Population Survey, are not comparable and are excluded. "
    "Coverage grows: county 50_64 from 2010, 138_to_400_pct from 2012, "
    "21_64 from 2014, 21_29 from 2024. uninsured_rate is the Census's "
    "published percent / 100, never recomputed: from 2013 it equals "
    "num_uninsured / num_population within rounding, but in 2008-2012 the "
    "published percent can differ from the counts' ratio by up to 0.86 "
    "points. County estimates are controlled to the state's, so the 159 "
    "counties sum to the state row (exactly from 2013, within 16 people "
    "before) and male + female = all. num_population_moe is 0 on every "
    "all-incomes row because the group size there is a population estimate "
    "SAHIE treats as fixed; that is not a claim the count is exact, and the "
    "rate keeps its own margin. SAHIE publishes every cell: there is no "
    "suppression and no NULL. The published percent insured (exactly 1 - "
    "uninsured_rate, same margin) and the 90 percent confidence bounds "
    "(estimate plus or minus the margin) are not served. State and county "
    "geography only; there is no school-district or tract geography."
)

USAGE = (
    "Star-schema fact table at state and county grain. Join the counties "
    "dimension on county_fips (NULL on the state row) and the demographics "
    "dimension on demographic; district_code and tract_geoid are always "
    "NULL. For the headline under-65 uninsured rate pin demographic, sex, "
    "age_bracket and income_to_poverty to 'all', then vary one axis at a "
    "time. The rate for several counties together is SUM(num_uninsured) / "
    "SUM(num_population) over them, never an average of county rates; never "
    "sum across age_bracket or income_to_poverty values. These are "
    "model-based estimates: compare places, groups or years against the "
    "margins of error. Read directly with DuckDB over Parquet."
)


# The in-code schema declaration (STANDARD_COLUMNS minus detail_level, in
# parquet order); projected verbatim into the contract's properties.
COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": SERVED_YEARS[-1],
        "description": (
            "Estimate year: the calendar year SAHIE models, from that year's "
            "single-year American Community Survey responses combined with "
            "administrative records and population estimates (2024 = 2024). "
            "An annual series: each year is its own estimate, not a pooled "
            f"period. Served {SERVED_YEARS[0]}-{SERVED_YEARS[-1]}, the "
            "ACS-based SAHIE series; the 2006-2007 estimates (an earlier "
            "method based on the Current Population Survey, not comparable) "
            "are excluded."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (state 13 + county). Populated only on "
            "county-level rows; NULL on the state rows."
        ),
    },
    {
        "name": "district_code",
        "type": "string",
        "description": (
            "Always NULL: SAHIE publishes no school-district geography. Kept "
            "for the census domain's standard key shape."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: SAHIE publishes no census-tract geography. Kept for "
            "the census domain's standard key shape."
        ),
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": ["all", *RACE_GROUPS],
        "example": "hispanic",
        "short_description": (
            "Race/ethnicity (state rows only); 'all' is everyone under 65."
        ),
        "description": (
            "Race/ethnicity (FK to the demographics dimension), published by "
            "SAHIE for the STATE only: county rows are always 'all'. Mutually "
            "exclusive groups: 'hispanic' is Hispanic or Latino of any race; "
            "'white', 'black', 'native_american' (American Indian and Alaska "
            "Native), 'asian', 'pacific_islander' (Native Hawaiian and Other "
            "Pacific Islander) and 'multiracial' (two or more races) are the "
            "not-Hispanic groups; 'all' is everyone. They split Hispanic "
            "origin the same way as census/acs/population_by_race but follow "
            "the Census Bureau population estimates' race categories, which "
            "have no 'some other race' group (those people are counted in a "
            "specific race), so they are close to, but not identical with, "
            "population_by_race's groups (which include 'other'): do not mix "
            "counts from the two topics. "
            "2008-2020 publish only white, black and hispanic (they do not "
            "sum to 'all'); from 2021 all seven are published and sum exactly "
            "to 'all'. Never published for age_bracket 'under_19'. Sex is on "
            "the sex column, not here."
        ),
    },
    {
        "name": "sex",
        "type": "string",
        "nullable": False,
        "validValues": ["all", "male", "female"],
        "example": "female",
        "short_description": "Sex: all, male or female.",
        "description": (
            "Sex: 'male', 'female', or 'all' (both sexes). A partition: male "
            "+ female = all for every count (exactly from 2013; within 1 "
            "person in 2008-2012 by rounding). Published at state and county "
            "level, but not for age_bracket 'under_19' (both sexes only)."
        ),
    },
    {
        "name": "age_bracket",
        "type": "string",
        "nullable": False,
        "validValues": AGE_VALUES,
        "example": "18_64",
        "short_description": (
            "Age band; 'all' is everyone under 65. Bands overlap - never add them."
        ),
        "description": (
            "Age band. 'all' is everyone SAHIE covers: people UNDER 65 (SAHIE "
            "publishes nothing for 65 and older). The other bands nest and "
            "overlap rather than partition: under_19 (ages 0-18), 18_64, "
            "21_64 (from 2014), 21_29 (from 2024), 40_64, and 50_64 (county "
            "rows from 2010; state rows from 2008). 18_64 contains 21_64, "
            "40_64, 50_64 and 21_29, "
            "and under_19 and 18_64 both include 18-year-olds, so counts must "
            "never be added across bands. under_19 is published for both "
            "sexes and all races only."
        ),
    },
    {
        "name": "income_to_poverty",
        "type": "string",
        "nullable": False,
        "validValues": INCOME_VALUES,
        "example": "at_or_below_138_pct",
        "short_description": (
            "Family income as a percent of the poverty line; 'all' is every "
            "income. Ranges overlap - never add them."
        ),
        "description": (
            "Family income as a percent of the federal poverty threshold (the "
            "income-to-poverty ratio). 'all' is every income. The others are "
            "cumulative or overlapping ranges, not a partition: "
            "at_or_below_138_pct, at_or_below_200_pct, at_or_below_250_pct, "
            "at_or_below_400_pct, and 138_to_400_pct (above 138% up to 400%, "
            "from 2012). Each 'at or below' range contains the lower ones, so "
            "counts must never be added across ranges. 138% of poverty is "
            "the Affordable Care Act's Medicaid-expansion income limit."
        ),
    },
    {
        "name": "uninsured_rate",
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Uninsured Rate (Under 65)",
        "example": 0.14,
        "short_description": (
            "Share of people under 65 without health insurance (model-based estimate)."
        ),
        "description": (
            "Share of the group without health insurance coverage (0-1): "
            "SAHIE's published percent uninsured divided by 100, served as "
            "published and never recomputed. A model-based estimate for "
            "people under 65. From 2013 it equals num_uninsured / "
            "num_population within rounding (0.0005); in 2008-2012 the "
            "published percent can differ from the counts' ratio by up to "
            "0.0086 (0.86 points), a property of the source."
        ),
    },
    {
        "name": "uninsured_rate_moe",
        "type": "float64",
        "unit": "proportion",
        "label": "Uninsured Rate Margin of Error",
        "description": (
            "90 percent margin of error for uninsured_rate (0-1 scale; the "
            "published percent margin / 100): the 90 percent confidence "
            "interval is uninsured_rate plus or minus this value (the "
            "source's published bounds equal exactly that and are not "
            "served). Always positive. Never the headline metric."
        ),
    },
    {
        "name": "num_uninsured",
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "label": "Number Uninsured",
        "example": 1270400,
        "description": (
            "People in the group without health insurance coverage, as "
            "published (model-based estimate) - the rate's numerator."
        ),
    },
    {
        "name": "num_uninsured_moe",
        "type": "int64",
        "unit": "count",
        "description": (
            "90 percent margin of error for num_uninsured, as published. "
            "Always positive."
        ),
    },
    {
        "name": "num_population",
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "label": "Number in Group (Under 65)",
        "example": 9088938,
        "description": (
            "People in the group (the age x sex x race group within the "
            "income range), as published - the universe and the rate's "
            "denominator. On income_to_poverty 'all' rows it is the Census "
            "Bureau's population estimate for the group; on income-range "
            "rows it is itself a model-based estimate."
        ),
    },
    {
        "name": "num_population_moe",
        "type": "int64",
        "unit": "count",
        "description": (
            "90 percent margin of error for num_population, as published. 0 "
            "on every income_to_poverty 'all' row: there the group size is a "
            "population estimate SAHIE treats as fixed (a control), so the "
            "source publishes no model error for it. That 0 does not mean "
            "the count is exact, and it does not mean the rate has no "
            "uncertainty (uninsured_rate_moe carries that). Positive on "
            "every income-range row."
        ),
    },
    {
        "name": "num_insured",
        "type": "int64",
        "unit": "count",
        "label": "Number Insured",
        "example": 7818538,
        "description": (
            "People in the group with health insurance coverage, as "
            "published (model-based estimate). num_uninsured + num_insured = "
            "num_population within 1 person (independent rounding)."
        ),
    },
    {
        "name": "num_insured_moe",
        "type": "int64",
        "unit": "count",
        "description": (
            "90 percent margin of error for num_insured, as published. Equal "
            "to num_uninsured_moe on income_to_poverty 'all' rows, where the "
            "group size is fixed; generally different on income-range rows. "
            "Always positive."
        ),
    },
]


# --- Bronze reading ---------------------------------------------------------------


def discover_files() -> list[tuple[int, str, Path]]:
    """The pinned (year, level) bronze set; hard-fail on a missing or stray file."""
    found: dict[tuple[int, str], Path] = {}
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name)
        if match is None:
            raise ValueError(f"unexpected bronze file {path.name}")
        found[(int(match["year"]), match["level"])] = path
    expected = {(y, lv) for y in YEARS for lv in LEVELS}
    missing = sorted(expected - set(found))
    extra = sorted(set(found) - expected)
    if missing or extra:
        raise ValueError(f"bronze set drift: missing {missing}, unexpected {extra}")
    return [(y, lv, found[(y, lv)]) for y, lv in sorted(expected)]


def check_identity(df: pl.DataFrame, year: int, level: str, name: str) -> None:
    """Hard-fail unless the file is the (year, level) its name says.

    YEAR and the API's ``time`` echo equal the filename year; GEOCAT matches
    the level; every row is Georgia; GEOID is "13000" on state rows and state +
    county (5 digits) on county rows; a county file covers all 159 counties.
    """
    problems = []
    if set(df["YEAR"].unique()) != {str(year)}:
        problems.append(f"YEAR {sorted(df['YEAR'].unique())}")
    if df.filter(pl.col("time") != pl.col("YEAR")).height:
        problems.append("time != YEAR")
    if set(df["GEOCAT"].unique()) != {GEOCAT[level]}:
        problems.append(f"GEOCAT {sorted(df['GEOCAT'].unique())}")
    if set(df["state"].unique()) != {GEORGIA_STATE_FIPS}:
        problems.append(f"state {sorted(df['state'].unique())}")
    if level == "counties":
        bad_geoid = df.filter(
            (pl.col("GEOID") != pl.col("state") + pl.col("county"))
            | (pl.col("GEOID").str.len_chars() != 5)
        )
        if bad_geoid.height:
            problems.append(f"{bad_geoid.height} GEOID != state + county")
        n_counties = df["GEOID"].n_unique()
        if n_counties != N_COUNTIES:
            problems.append(f"{n_counties} counties")
    elif set(df["GEOID"].unique()) != {STATE_GEOID}:
        problems.append(f"state GEOID {sorted(df['GEOID'].unique())}")
    if problems:
        raise ValueError(f"{name}: identity check failed: {problems}")


def check_category_pins(df: pl.DataFrame, name: str) -> None:
    """Every (code, label) pair must be the downloader's pinned pair."""
    for code_col, label_col in LABEL_COLUMNS.items():
        pairs = df.select(code_col, label_col).unique().rows()
        bad = [p for p in pairs if CATEGORIES[code_col].get(p[0]) != p[1]]
        if bad:
            raise ValueError(f"{name}: unpinned {code_col} (code, label) {bad}")


def category_era(df: pl.DataFrame, year: int) -> str:
    """Era label for the manifest: method series + the category codes present.

    The column signature never changes, so the era is the methodological
    series (CPS-based before 2008, ACS-based after) plus the category coverage
    this file carries (the structure doc's era table).
    """
    series = "acs" if year >= ACS_FIRST_YEAR else "cps"
    codes = "/".join(
        f"{col}={''.join(sorted(df[col].unique()))}"
        for col in ("AGECAT", "IPRCAT", "RACECAT")
    )
    return f"{series}:{codes}"


def read_file(
    path: Path, year: int, level: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Read one bronze file (all-Utf8), account its rows, and run the pins."""
    df, loss = read_census_api_json(path)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    # Column coverage both ways: a missing pinned column would silently NULL a
    # metric; an unexpected one is an API change nobody has looked at yet.
    expected = REQUIRED_COLUMNS + (["county"] if level == "counties" else [])
    require_columns(df, expected, path.name)
    unexpected = sorted(set(df.columns) - set(expected))
    if unexpected:
        raise ValueError(f"{path.name}: unexpected bronze columns {unexpected}")
    manifest.record_file(path, year, category_era(df, year), df.height, df.columns)
    manifest.record_bronze(year, df.height)
    check_identity(df, year, level, path.name)
    check_category_pins(df, path.name)
    return df


def cast_measures(df: pl.DataFrame, name: str) -> pl.DataFrame:
    """Type the measure columns: counts Int64, percents Float64 (strict).

    strict=True on purpose: the structure doc found every cell numeric, so a
    non-numeric value is schema drift to stop on, not suppression to NULL.
    """
    try:
        return df.with_columns(
            *(
                pl.col(f"{f}_{s}").cast(pl.Int64, strict=True)
                for f in COUNT_FAMILIES
                for s in STATS
            ),
            *(
                pl.col(f"{f}_{s}").cast(pl.Float64, strict=True)
                for f in PERCENT_FAMILIES
                for s in STATS
            ),
        )
    except pl.exceptions.InvalidOperationError as exc:
        raise ValueError(f"{name}: non-numeric measure cell ({exc})") from exc


def assert_dropped_columns_redundant(df: pl.DataFrame, name: str) -> dict[str, int]:
    """Prove what is not served is recoverable from what is (hard-fail if not).

    Every ``_LB90`` / ``_UB90`` equals PT -/+ MOE exactly, and the percent
    insured is exactly 100 - PCTUI with PCTUI's margin. Returns the per-check
    violation counts (all 0) for the manifest note.
    """
    eps = 1e-9
    checks: dict[str, pl.Expr] = {}
    for fam in (*COUNT_FAMILIES, *PERCENT_FAMILIES):
        pt, moe = pl.col(f"{fam}_PT"), pl.col(f"{fam}_MOE")
        checks[f"{fam}_bounds_equal_pt_minus_plus_moe"] = (
            (pt - moe - pl.col(f"{fam}_LB90")).abs() > eps
        ) | ((pt + moe - pl.col(f"{fam}_UB90")).abs() > eps)
    checks["PCTIC_equals_100_minus_PCTUI"] = (
        pl.col("PCTIC_PT") + pl.col("PCTUI_PT") - 100
    ).abs() > 1e-6
    checks["PCTIC_MOE_equals_PCTUI_MOE"] = (
        pl.col("PCTIC_MOE") - pl.col("PCTUI_MOE")
    ).abs() > eps
    counts = df.select(
        *(expr.sum().alias(label) for label, expr in checks.items())
    ).row(0, named=True)
    bad = {k: v for k, v in counts.items() if v}
    if bad:
        raise ValueError(f"{name}: a dropped column is not redundant: {bad}")
    return {k: int(v) for k, v in counts.items()}


def map_categories(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Bronze category codes -> gold values; every mapping recorded."""
    # replace_strict with no default: an unpinned code raises (the label pins
    # already guarantee every code is known; this is the belt to that brace).
    df = df.with_columns(
        pl.col(code_col).replace_strict(mapping, return_dtype=pl.Utf8).alias(gold)
        for gold, (code_col, mapping) in CATEGORY_COLUMNS.items()
    )
    for gold, (code_col, mapping) in CATEGORY_COLUMNS.items():
        manifest.record_categorical(
            column=gold,
            map_dict=mapping,
            bronze_series=df[code_col],
            gold_series=df[gold],
        )
    return df


def to_gold(df: pl.DataFrame, year: int, level: str) -> pl.DataFrame:
    """Typed, mapped bronze -> gold columns (plus detail_level)."""
    is_county = level == "counties"
    null_str = pl.lit(None, dtype=pl.Utf8)
    return df.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        (pl.col("GEOID") if is_county else null_str).alias("county_fips"),
        null_str.alias("district_code"),
        null_str.alias("tract_geoid"),
        *CATEGORY_KEYS,
        # Published percent / 100; round(3) only strips float noise (the
        # source is on a 0.1-point grid, i.e. 3 decimals as a proportion).
        (pl.col("PCTUI_PT") / 100.0).round(3).alias("uninsured_rate"),
        (pl.col("PCTUI_MOE") / 100.0).round(3).alias("uninsured_rate_moe"),
        pl.col("NUI_PT").alias("num_uninsured"),
        pl.col("NUI_MOE").alias("num_uninsured_moe"),
        pl.col("NIPR_PT").alias("num_population"),
        pl.col("NIPR_MOE").alias("num_population_moe"),
        pl.col("NIC_PT").alias("num_insured"),
        pl.col("NIC_MOE").alias("num_insured_moe"),
        pl.lit(LEVEL_DETAIL[level]).alias("detail_level"),
    )


def transform_file(
    path: Path, year: int, level: str, manifest: TransformManifest
) -> tuple[pl.DataFrame | None, dict[str, int] | None]:
    """Read, check and reshape one bronze file; None for a dropped CPS year."""
    raw = read_file(path, year, level, manifest)
    if year < ACS_FIRST_YEAR:
        # The CPS-based series is not comparable with the ACS-based one
        # (module docstring): the whole file is dropped, on the record.
        manifest.record_filtered(year, raw.height, "cps_based_series_not_comparable")
        logger.info(
            f"{path.name}: dropped {raw.height:,} rows (CPS-based {year}, "
            f"not comparable with the ACS-based series from {ACS_FIRST_YEAR})"
        )
        return None, None
    typed = cast_measures(raw, path.name)
    redundancy = assert_dropped_columns_redundant(typed, path.name)
    mapped = map_categories(typed, manifest)
    return to_gold(mapped, year, level), redundancy


# --- Manifest notes (reviewable cross-checks; the contract enforces them) ----------


def note_category_labels(manifest: TransformManifest) -> None:
    manifest.add_note(
        "category_labels",
        {
            gold: {
                code: {"source_label": CATEGORIES[code_col][code], "gold": value}
                for code, value in mapping.items()
            }
            for gold, (code_col, mapping) in CATEGORY_COLUMNS.items()
        },
    )


def note_rate_vs_counts(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-year max |published rate - NUI/NIPR| and rows beyond rounding."""
    dev = (
        pl.col("uninsured_rate")
        - pl.col("num_uninsured").cast(pl.Float64) / pl.col("num_population")
    ).abs()
    per_year = (
        df.group_by("year")
        .agg(
            dev.max().alias("max_abs_deviation"),
            (dev > RATE_ROUNDING_TOLERANCE).sum().alias("rows_beyond_rounding"),
        )
        .sort("year")
    )
    manifest.add_note(
        "published_rate_vs_count_ratio",
        {
            "rounding_tolerance": RATE_ROUNDING_TOLERANCE,
            "per_year": {
                int(r["year"]): {
                    "max_abs_deviation": round(float(r["max_abs_deviation"]), 6),
                    "rows_beyond_rounding": int(r["rows_beyond_rounding"]),
                }
                for r in per_year.iter_rows(named=True)
            },
        },
    )


def note_county_sums(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-year max |sum of 159 counties - state row| for each count."""
    cell = ["year", *CATEGORY_KEYS]
    county = (
        df.filter(pl.col("detail_level") == "county")
        .group_by(cell)
        .agg(*(pl.col(m).sum().alias(f"c_{m}") for m in _COUNTS), pl.len().alias("n"))
        .filter(pl.col("n") == N_COUNTIES)
    )
    state = df.filter(pl.col("detail_level") == "state").select(
        *cell, *(pl.col(m).alias(f"s_{m}") for m in _COUNTS)
    )
    joined = county.join(state, on=cell, how="inner")
    per_year = (
        joined.group_by("year")
        .agg(
            pl.len().alias("cells_compared"),
            *(
                (pl.col(f"c_{m}") - pl.col(f"s_{m}")).abs().max().alias(m)
                for m in _COUNTS
            ),
        )
        .sort("year")
    )
    manifest.add_note(
        "county_sum_vs_state_row_max_abs_diff",
        {int(r.pop("year")): r for r in per_year.iter_rows(named=True)},
    )


def note_population_moe_zero(df: pl.DataFrame, manifest: TransformManifest) -> None:
    zero = pl.col("num_population_moe") == 0
    all_inc = pl.col("income_to_poverty") == "all"
    counts = df.select(
        (zero & all_inc).sum().alias("zero_on_all_incomes"),
        (~zero & all_inc).sum().alias("positive_on_all_incomes"),
        (zero & ~all_inc).sum().alias("zero_on_income_ranges"),
    ).row(0, named=True)
    logger.info(f"num_population_moe = 0 pattern: {counts}")
    manifest.add_note(
        "num_population_moe_zero_cells", {k: int(v) for k, v in counts.items()}
    )


# --- Contract ----------------------------------------------------------------------


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Health insurance coverage of people under 65 from the U.S. "
            "Census Bureau's Small Area Health Insurance Estimates (SAHIE), "
            f"for Georgia and each of its {N_COUNTIES} counties, "
            f"{SERVED_YEARS[0]}-{SERVED_YEARS[-1]}: the share of people "
            "without health insurance (the headline uninsured rate), the "
            "number uninsured and insured, and the group's size, each with a "
            "90 percent margin of error, by sex, age band and family income "
            "relative to the poverty line, and - for the state only - by "
            "race/ethnicity. SAHIE estimates are model-based: they combine "
            "the American Community Survey with administrative records and "
            "population estimates, and are the only single-year uninsured "
            "estimates for every county."
        ),
        title="Uninsured Rate Under 65 (Census SAHIE)",
        summary=(
            "Share of Georgians under 65 without health insurance, statewide "
            f"and for every county, yearly {SERVED_YEARS[0]}-{SERVED_YEARS[-1]} "
            "- Census model-based estimates (SAHIE)."
        ),
        columns=COLUMNS,
        source="U.S. Census Bureau, Small Area Health Insurance Estimates (SAHIE)",
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(SERVED_YEARS[0], SERVED_YEARS[-1]),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        non_additive=[AGE_NON_ADDITIVE, INCOME_NON_ADDITIVE],
        dependent_filters=[
            {
                "primary": "age_bracket",
                "dependent": "sex",
                "note": (
                    "sex 'male' and 'female' do not exist for age_bracket "
                    "'under_19': SAHIE publishes under-19 estimates for both "
                    "sexes only."
                ),
            },
            {
                "primary": "age_bracket",
                "dependent": "demographic",
                "note": (
                    "race/ethnicity values other than 'all' do not exist for "
                    "age_bracket 'under_19', and exist only on the state row "
                    "(SAHIE publishes no county race estimates)."
                ),
            },
        ],
        # SAHIE publishes every modeled cell: no suppression, every value real.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "uninsured",
                "uninsured rate",
                "insurance",
                "no health insurance",
                "without health insurance",
                "uninsured by income",
                "uninsured by race",
                "uninsured children",
                "health coverage",
                "SAHIE",
            ],
            "es": [
                "sin seguro",
                "sin seguro médico",
                "no asegurados",
                "asegurados",
                "seguro",
                "seguro de salud",
                "cobertura de salud",
                "falta de seguro",
                "personas sin seguro",
                "niños sin seguro",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames: list[pl.DataFrame] = []
    redundancy_totals: dict[str, int] = {}
    for year, level, path in discover_files():
        logger.info(f"Processing {path.name}")
        gold, redundancy = transform_file(path, year, level, manifest)
        if gold is None:
            continue
        frames.append(gold)
        for key, value in (redundancy or {}).items():
            redundancy_totals[key] = redundancy_totals.get(key, 0) + value
    manifest.add_note(
        "dropped_columns_redundancy_violations",
        {
            "checked_years": [SERVED_YEARS[0], SERVED_YEARS[-1]],
            "violations": redundancy_totals,
            "dropped": [f"{f}_LB90" for f in MEASURES]
            + [f"{f}_UB90" for f in MEASURES]
            + ["PCTIC_PT", "PCTIC_MOE"],
        },
    )
    note_category_labels(manifest)

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is a no-op by construction: one file per (year, level) and no
    # duplicate keys in bronze (the guard above proves it); the explicit
    # sort_col keeps the decision documented.
    before = combined.height
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="num_population")
    if combined.height != before:
        raise ValueError(f"dedup removed {before - combined.height} rows; expected 0")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # No §4b mask: nothing in the source is impossible on its scale (module
    # docstring).

    note_rate_vs_counts(combined, manifest)
    note_county_sums(combined, manifest)
    note_population_moe_zero(combined, manifest)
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
    logger.info("uninsured transform complete")


if __name__ == "__main__":
    main()
