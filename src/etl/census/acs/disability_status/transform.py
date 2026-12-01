"""Transform ACS B18101 / C18108 / S1810 bronze into the disability_status gold table.

One row per year x geography x demographic (sex) x age_bracket x
race_iteration with the derived ``disability_rate`` (key metric: people with
any of the six ACS disabilities / the civilian noninstitutionalized group
total), its 90%% MOE, the numerator / denominator counts with their published
margins, and - on the total row only - the number-of-disabilities split
(one type / two or more types) from C18108, at four detail levels: state /
county / district / tract. Single era: pinned-variable API pull, identical
cell ids and labels in every vintage (2020-2024, decision D9; verified by the
downloader against each vintage's groups/{table}.json), so no column-based
era detection applies - schema drift hard-fails via ``require_columns``.

Measure-family verdict (structure doc): SINGLE TOPIC - one event (having any
of the six ACS disabilities). B18101's with-disability count and group total
are the rate's numerator and denominator; C18108's one-type /
two-or-more-types counts are a strict subset partition of the with-disability
count (criterion 3; one + two-or-more = with on every bronze row); S1810's
C01 / C02 / C03 rows 001-018 are the same event's published totals, counts
and percents (criterion 4). S1810 rows 019-069 (each disability TYPE by
detailed age) are a different family and belong to the sibling topic
``census/acs/disability_by_type``; they are read (every batch file is merged
and NAME-checked) but never served here.

The row structure (the design decision this module owns)
--------------------------------------------------------

Three tables publish the same people on three incompatible breakdowns -
B18101 sex x 6 ages, C18108 3 ages (no sex), S1810 sex / race / age MARGINS
with no crosses. One row structure is served:

- ``demographic`` (FK to the demographics dimension: all / male / female -
  sex is mutually exclusive, so it honors the dimension's promise) x
  ``age_bracket`` (all / under_5 / 5_17 / 18_34 / 35_64 / 65_74 / 75_plus,
  B18101's six bands) - the full 3 x 7 cross, 21 rows at race_iteration
  'all'. Both axes are exact partitions (authored as quality checks).
- ``race_iteration`` (all + the §6a nine-key vocabulary minus 'all') - 8
  rows, published by S1810 ONLY at all sexes x all ages, so a race row exists
  only at demographic 'all' x age_bracket 'all' (a quality check + a
  dependent_filters declaration say so). The iterations OVERLAP (race-alone
  groups include Hispanic members) and are declared non_additive.

29 rows per geography. Where each row's figures come from:

- The 12 sex x age cells (demographic male/female x a non-'all' bracket):
  B18101's PUBLISHED cells (group total + with-a-disability, each with its
  published margin). ``disability_rate_moe`` is DERIVED with the Census ratio
  formula (``_acs.moe_ratio``: addition-form fallback whenever the radicand
  is not positive; a rate of exactly 0 or 1 takes the Census 0%%/100%% model
  margin with the vintage's pinned Georgia average weight); a derived margin
  above 1.0 is NULLed as known-bad (``_acs.null_moe_over_one``, recorded).
- The 9 aggregate rows (all x all; each sex x all ages; all sexes x each
  bracket) and the 8 race rows: S1810's PUBLISHED C01 (total) and C02 (with a
  disability) counts with their published margins, and S1810's PUBLISHED
  C03 percent margin / 100 as ``disability_rate_moe``. Before serving, the
  transform hard-fails unless every S1810 C01 / C02 estimate equals the
  B18101 sum of the cells it aggregates (the population_by_age / S0101
  precedent - so no count margin anywhere is a sqrt-sum approximation), the
  seven race-alone rows (004-010) sum exactly to the total and rows 011 / 012
  satisfy the White-alone identity bounds (011 <= 004, 004 - 011 <= 012)
  (proving the row mapping), and every published C03 percent is within
  rounding (0.15 point) of 100 x C02 / C01 (proving the C03 margin is the
  same row's). The
  published margins already embody the Census's own 0%%/100%% model (the
  structure exploration found published / formula ratio 0.999 on boundary
  rows) and are capped by the Census at 100 points, so a published 1.0 is
  served as published.
- ``disability_rate`` itself is always DERIVED, num_with_disability /
  num_population (unrounded; S1810's C03 is rounded to 0.1 point and differs
  from round(100 x C02 / C01, 1) by 0.1 on a few hundred rows).
- ``num_one_disability`` / ``num_two_plus_disabilities``: C18108 publishes
  them only by under 18 / 18-64 / 65+ (bands that are unions of B18101's, so
  they cannot share the age_bracket axis without overlap). They are served
  ONLY on the total row (all x all x all) as the exact sum of the three age
  cells with the Census sqrt-sum-of-squares margin under the zero-estimate
  rule (``_acs.moe_sum(..., estimates=...)``, Float64), NULL on every other
  row. The transform hard-fails unless, per C18108 band, one + two-or-more
  equals B18101's with-a-disability sum and the band total equals B18101's
  band total (and C18108_001 = B18101_001).

Race vocabulary: the poverty / median_household_income §6a keys - 'white'
is S1810 row 011 (White alone, NOT Hispanic), 'hispanic' row 012 (any race),
'black' ... 'multiracial' the race-alone rows 005-010 (which INCLUDE Hispanic
members). S1810 row 004 (White alone, including Hispanic members) is read for
the race-alone partition assertion but NOT served: the census race_iteration
vocabulary has no key for it and 'white' must mean the same population in
every census topic (judgment item; adding it later is an additive minor
version).

Not served: B18101's no-disability cells (exactly num_population -
num_with_disability on every row; verified by the structure doc) and C18108's
no-disability cells (same identity).

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- Each (vintage, level) is 3 detailed batch files (B18101 b1-b2, C18108 b3)
  and 9 subject files (S1810); each family is joined 1:1 on the geography
  components by ``_acs.merge_batches`` (hard-fail on a lost row, a NAME
  mismatch, or a batch count other than 3 / 9), then the two families are
  joined 1:1 the same way.
- Metric casts use ``strict=True`` deliberately (verified all-numeric
  source; a non-numeric cell is schema drift, not suppression).
- ACS annotation sentinels -> NULL + ``manifest.record_masked``
  (``_acs.null_sentinels``) on the RAW served cells before any sum or ratio.
  Only S1810's C03 margin carries them in rows 001-018 (-222222222.0 beside
  a zero universe, where the rate is NULL anyway); B18101 / C18108 / S1810
  C01-C02 publish none.
- A zero universe yields a NULL rate and margin: no one in the group was
  sampled there, which is not proof there are none (and not suppression).
  ``zero_is_real=True``; ``suppressed_to_null=False`` (ACS publishes no
  suppression in these tables).
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).
- Dedup tie-break is moot: one merged frame per (vintage, level) yields
  exactly one row per key (the collision guard proves it); ``sort_col`` is
  explicit only to keep the decision documented.

Usage:
    uv run python -m src.etl.census.acs.disability_status.transform
"""

from __future__ import annotations

import functools
import logging
import operator
import re
from pathlib import Path
from typing import NamedTuple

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

TOPIC = "disability_status"
BRONZE_DIR = Path("data/bronze/census/acs/disability_status")
GOLD_DIR = Path("data/gold/census/disability_status")

FILE_RE = re.compile(
    r"^(?P<family>acs5|acs5subject)_(?P<vintage>\d{4})_(?P<level>[a-z]+)"
    r"_b(?P<batch>\d+)\.json$"
)
DETAILED_BATCHES = 3  # B18101 b1-b2, C18108 b3
SUBJECT_BATCHES = 9  # S1810 b1-b9

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "demographic",
    "age_bracket",
    "race_iteration",
    "disability_rate",
    "disability_rate_moe",
    "num_with_disability",
    "num_with_disability_moe",
    "num_population",
    "num_population_moe",
    "num_one_disability",
    "num_one_disability_moe",
    "num_two_plus_disabilities",
    "num_two_plus_disabilities_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    "age_bracket": pl.Utf8,
    "race_iteration": pl.Utf8,
    "disability_rate": pl.Float64,
    "disability_rate_moe": pl.Float64,
    "num_with_disability": pl.Int64,
    # Int64: every served count margin is a published integer (B18101 cell or
    # S1810 C01/C02 margin); none is derived.
    "num_with_disability_moe": pl.Int64,
    "num_population": pl.Int64,
    "num_population_moe": pl.Int64,
    "num_one_disability": pl.Int64,
    # Float64: the all-ages C18108 split is a sum of three age cells whose
    # margin is a square root (moe_sum), served unrounded.
    "num_one_disability_moe": pl.Float64,
    "num_two_plus_disabilities": pl.Int64,
    "num_two_plus_disabilities_moe": pl.Float64,
    "detail_level": pl.Utf8,
}

CATEGORICAL_COLUMNS = ["demographic", "age_bracket", "race_iteration"]
METRIC_COLUMNS = [
    c
    for c in STANDARD_COLUMNS
    if c not in ("year", "county_fips", "district_code", "tract_geoid", "detail_level")
    and c not in CATEGORICAL_COLUMNS
]
NATURAL_KEYS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    *CATEGORICAL_COLUMNS,
]
DEDUP_KEYS = {
    level: keys + CATEGORICAL_COLUMNS for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

# --- Pinned cell maps --------------------------------------------------------

# B18101 group-total cell number per (sex, age bracket); +1 = with a
# disability, +2 = no disability (structure doc's cell table).
B18101_TOTAL_CELL: dict[tuple[str, str], int] = {
    (sex, age): base + offset
    for sex, base in (("male", 0), ("female", 19))
    for age, offset in (
        ("under_5", 3),
        ("5_17", 6),
        ("18_34", 9),
        ("35_64", 12),
        ("65_74", 15),
        ("75_plus", 18),
    )
}
AGE_BRACKETS = ["under_5", "5_17", "18_34", "35_64", "65_74", "75_plus"]
SEXES = ["male", "female"]
B18101_SEX_TOTAL = {"male": 2, "female": 21}


def b18101(cell: int) -> str:
    """Cell id stem (no E/M suffix) of a B18101 cell."""
    return f"B18101_{cell:03d}"


def s1810(column: int, row: int) -> str:
    """Cell id stem of an S1810 cell, e.g. s1810(2, 13) -> 'S1810_C02_013'."""
    return f"S1810_C{column:02d}_{row:03d}"


# S1810 row per served aggregate (demographic, age_bracket, race_iteration).
S1810_AGGREGATE_ROWS: dict[tuple[str, str, str], int] = {
    ("all", "all", "all"): 1,
    ("male", "all", "all"): 2,
    ("female", "all", "all"): 3,
    **{("all", age, "all"): 13 + i for i, age in enumerate(AGE_BRACKETS)},
}
# S1810 race / Hispanic-origin rows -> the §6a race_iteration keys (row 004,
# White alone incl. Hispanic, is deliberately unserved - module docstring).
S1810_RACE_ROWS: dict[str, int] = {
    "black": 5,  # Black or African American alone (incl. Hispanic members)
    "native_american": 6,  # American Indian and Alaska Native alone
    "asian": 7,  # Asian alone
    "pacific_islander": 8,  # Native Hawaiian and Other Pacific Islander alone
    "other": 9,  # Some other race alone
    "multiracial": 10,  # Two or more races
    "white": 11,  # White alone, NOT Hispanic or Latino
    "hispanic": 12,  # Hispanic or Latino (of any race)
}
S1810_WHITE_ALONE_ROW = 4  # read for the race-alone partition assertion only
# White alone + the six served race-alone rows partition the total (004-010);
# built from the served map so the assertion proves the map itself.
S1810_RACE_ALONE_ROWS = [
    S1810_WHITE_ALONE_ROW,
    *(
        S1810_RACE_ROWS[k]
        for k in (
            "black",
            "native_american",
            "asian",
            "pacific_islander",
            "other",
            "multiracial",
        )
    ),
]

# C18108 (one type, two or more types) cells per band; band total = one - 1,
# no disability = one + 2. Bands: under 18, 18-64, 65+.
C18108_BANDS: dict[str, tuple[int, int, tuple[str, ...]]] = {
    "under_18": (3, 4, ("under_5", "5_17")),
    "18_64": (7, 8, ("18_34", "35_64")),
    "65_plus": (11, 12, ("65_74", "75_plus")),
}


def c18108(cell: int) -> str:
    """Cell id stem of a C18108 cell."""
    return f"C18108_{cell:03d}"


class ServedRow(NamedTuple):
    """Where one served (demographic, age_bracket, race_iteration) row comes from."""

    demographic: str
    age_bracket: str
    race_iteration: str
    population: str  # cell stem -> num_population (+ its published margin)
    with_disability: str  # cell stem -> num_with_disability (+ margin)
    rate_moe: str | None  # S1810 C03 cell stem (published margin) or None (derived)


def _served_rows() -> list[ServedRow]:
    rows = [
        ServedRow(d, a, r, s1810(1, n), s1810(2, n), s1810(3, n))
        for (d, a, r), n in S1810_AGGREGATE_ROWS.items()
    ]
    rows += [
        ServedRow(
            sex,
            age,
            "all",
            b18101(B18101_TOTAL_CELL[(sex, age)]),
            b18101(B18101_TOTAL_CELL[(sex, age)] + 1),
            None,
        )
        for sex in SEXES
        for age in AGE_BRACKETS
    ]
    rows += [
        ServedRow("all", "all", race, s1810(1, n), s1810(2, n), s1810(3, n))
        for race, n in S1810_RACE_ROWS.items()
    ]
    return rows


SERVED_ROWS = _served_rows()
ROWS_PER_GEOGRAPHY = len(SERVED_ROWS)
assert ROWS_PER_GEOGRAPHY == 29
assert (
    len({(r.demographic, r.age_bracket, r.race_iteration) for r in SERVED_ROWS}) == 29
)

# Manifest key per served row: its numerator / denominator source cells, so
# the review sees which published cells landed on each categorical combo.
SOURCE_KEY = {r: f"{r.population}+{r.with_disability}" for r in SERVED_ROWS}
assert len(set(SOURCE_KEY.values())) == ROWS_PER_GEOGRAPHY
CATEGORY_MAPS: dict[str, dict[str, str]] = {
    col: {SOURCE_KEY[r]: getattr(r, col) for r in SERVED_ROWS}
    for col in CATEGORICAL_COLUMNS
}

# Every raw cell (E + M) that feeds a served gold column; sentinels are NULLed
# on exactly these, before any sum or ratio.
SERVED_COUNT_CELLS = sorted(
    {c for r in SERVED_ROWS for c in (r.population, r.with_disability)}
    | {c18108(n) for one, two, _ in C18108_BANDS.values() for n in (one, two)}
)
SERVED_RATE_MOE_CELLS = sorted({f"{r.rate_moe}M" for r in SERVED_ROWS if r.rate_moe})
COUNT_VARIABLES = [f"{c}{s}" for c in SERVED_COUNT_CELLS for s in ("E", "M")]

# Cells read only by the integrity assertions (never served).
ASSERTION_COUNT_CELLS = sorted(
    {b18101(n) for n in range(1, 40)}
    | {c18108(n) for n in range(1, 14)}
    | {s1810(c, n) for c in (1, 2) for n in S1810_RACE_ALONE_ROWS}
)
ASSERTION_PERCENT_CELLS = sorted({f"{r.rate_moe}E" for r in SERVED_ROWS if r.rate_moe})

INT_VARIABLES = sorted(
    set(COUNT_VARIABLES)
    | {f"{c}{s}" for c in ASSERTION_COUNT_CELLS for s in ("E", "M")}
)
FLOAT_VARIABLES = sorted(set(SERVED_RATE_MOE_CELLS) | set(ASSERTION_PERCENT_CELLS))

# --- Contract quality checks (§15b) -----------------------------------------

_GEO = "year, county_fips, district_code, tract_geoid"
_PUBLISHED_ROW = "(demographic = 'all' OR age_bracket = 'all')"
_DERIVED_ROW = "(demographic <> 'all' AND age_bracket <> 'all')"
_TOTAL_ROW = "(demographic = 'all' AND age_bracket = 'all' AND race_iteration = 'all')"
_COUNT_PAIR = ("num_with_disability", "num_population")


def _partition_check(name: str, axis: str, members: list[str], group: str) -> dict:
    """Exact-sum check: the axis's member rows sum to its 'all' row (both counts).

    One scan with conditional aggregation per ``group`` (never a self-join),
    at race_iteration 'all' (the only place the sex x age cross exists);
    NULL-guarded; no tolerance - B18101 publishes exact partitions and S1810's
    aggregates are asserted equal to their B18101 sums.
    """
    pivots, violations = [], []
    for m, metric in enumerate(_COUNT_PAIR):
        total = f"t{m}"
        pivots.append(f"MAX(CASE WHEN {axis} = 'all' THEN {metric} END) AS {total}")
        pivots.append(f"SUM(CASE WHEN {axis} <> 'all' THEN {metric} END) AS p{m}")
        pivots.append(
            f"COUNT(CASE WHEN {axis} <> 'all' AND {metric} IS NOT NULL THEN 1 END)"
            f" AS n{m}"
        )
        violations.append(
            f"({total} IS NOT NULL AND n{m} = {len(members)} AND p{m} <> {total})"
        )
    return {
        "name": name,
        "description": (
            f"{axis} is an exact partition: the {len(members)} non-'all' rows "
            f"({', '.join(members)}) sum to the '{axis} = all' row for both "
            "num_with_disability and num_population, per year x geography x "
            f"{group} at race_iteration 'all' (NULL-guarded: only groups with "
            "every member present are compared; no tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GEO}, {group}, {', '.join(pivots)}"
            f" FROM {{object}} WHERE race_iteration = 'all'"
            f" GROUP BY {_GEO}, {group}) WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


def _geography_sum_check(level_col: str, level_name: str) -> dict:
    """Every count summed over one level's rows equals the state row exactly."""
    counts = [
        "num_with_disability",
        "num_population",
        "num_one_disability",
        "num_two_plus_disabilities",
    ]
    sums = ", ".join(f"SUM({c}) AS {c}" for c in counts)
    keys = "year, demographic, age_bracket, race_iteration"
    on = " AND ".join(f"c.{k} = s.{k}" for k in keys.split(", "))
    mismatch = " OR ".join(f"s.{c} <> c.{c}" for c in counts)
    return {
        "name": f"{level_name}_rows_sum_to_state",
        "description": (
            f"Geographic additivity: for every year x demographic x age_bracket "
            f"x race_iteration the {level_name} rows' counts (with a "
            "disability, population, one type, two or more types) sum exactly "
            "to the state row - ACS counts at nested geographies of one vintage "
            "come from the same weighted microdata. A dropped or duplicated "
            f"{level_name}, a mis-assembled id, or a level mix-up breaks this. "
            "District rows are excluded on purpose: the Census-only SDUs with "
            "no GCD district code are dropped, so district rows do not add to "
            "the state."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} s JOIN (SELECT {keys}, {sums}"
            f" FROM {{object}} WHERE {level_col} IS NOT NULL GROUP BY {keys}) c"
            f" ON {on} WHERE s.county_fips IS NULL AND s.district_code IS NULL"
            f" AND s.tract_geoid IS NULL AND ({mismatch})"
        ),
        "mustBe": 0,
    }


QUALITY_CHECKS = [
    {
        "name": "rate_reconciles_with_components",
        "description": (
            "disability_rate equals num_with_disability / num_population "
            "(tolerance 1e-9; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE disability_rate IS NOT NULL"
            " AND num_with_disability IS NOT NULL AND num_population > 0"
            " AND ABS(disability_rate"
            " - CAST(num_with_disability AS DOUBLE) / num_population) > 1e-9"
        ),
        "mustBe": 0,
    },
    {
        "name": "disability_rate_null_without_valid_components",
        "description": (
            "Co-null rule: a rate never exists without valid components - "
            "disability_rate is NULL wherever num_population is zero/NULL or "
            "num_with_disability is NULL."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE (num_population IS NULL"
            " OR num_population = 0 OR num_with_disability IS NULL)"
            " AND disability_rate IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "disability_rate_present_with_valid_components",
        "description": (
            "Completeness direction of the co-null rule (together a "
            "biconditional): a row with a positive universe and a present "
            "with-a-disability count always carries a rate, so a regression "
            "that silently NULLs the key metric on valid rows fails here."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_population > 0"
            " AND num_with_disability IS NOT NULL AND disability_rate IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "with_disability_within_population",
        "description": (
            "The with-a-disability count never exceeds the group's civilian "
            "noninstitutionalized population (strict subset)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_with_disability IS NOT NULL"
            " AND num_population IS NOT NULL"
            " AND num_with_disability > num_population"
        ),
        "mustBe": 0,
    },
    {
        "name": "disability_rate_moe_null_when_rate_null",
        "description": (
            "A margin never exists without its rate: disability_rate_moe is "
            "NULL wherever disability_rate is NULL (zero universe). The "
            "converse holds only on published rows (see "
            "published_rate_moe_present_when_rate_present): a derived sex x "
            "age margin above 1.0 is masked to NULL."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE disability_rate IS NULL"
            " AND disability_rate_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "disability_rate_moe_positive_when_present",
        "description": (
            "A served disability_rate_moe is strictly positive: S1810 never "
            "publishes a 0.0 percent margin beside a non-zero universe, and the "
            "derived margins take the Census 0%%/100%% model for boundary rates "
            "and the addition-form fallback for any non-positive radicand, so "
            "no margin at rest may be zero or negative."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE disability_rate_moe IS NOT NULL AND disability_rate_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_rate_moe_present_when_rate_present",
        "description": (
            "On the rows whose margin is S1810's published percent margin "
            "(any row with demographic or age_bracket 'all': the total, each "
            "sex, each age bracket, each race iteration), a served rate always "
            "carries its margin - the Census publishes one for every non-zero "
            "universe and nothing is masked there."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_PUBLISHED_ROW}"
            " AND disability_rate IS NOT NULL AND disability_rate_moe IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_rate_moe_on_tenth_point_grid",
        "description": (
            "S1810 publishes percent margins to one decimal (0.1 point), so on "
            "the published rows disability_rate_moe x 1000 is a whole number "
            "(tolerance 1e-6): a fractional value would mean the derived ratio "
            "formula leaked onto a row that should carry the published margin."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_PUBLISHED_ROW}"
            " AND disability_rate_moe IS NOT NULL"
            " AND ABS(disability_rate_moe * 1000"
            " - ROUND(disability_rate_moe * 1000)) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "derived_rate_moe_reconciles_with_components",
        "description": (
            "On the 12 sex x age rows (demographic and age_bracket both not "
            "'all') disability_rate_moe equals the Census ratio formula "
            "recomputed from the served components (_acs.moe_ratio): with p = "
            "num_with_disability / num_population, a rate of exactly 0 or 1 "
            "takes the Census 0%%/100%% model 1.645 * sqrt(R * (1 - R) * AW / "
            "N) with R = min(2.3 * AW / N, 0.5), N the population and AW the "
            "vintage's pinned Georgia average weight (a CASE on year); "
            "otherwise the addition form sqrt(MOE_with^2 + p^2 * MOE_pop^2) / "
            "N when the exact-product test MOE_with * N <= with * MOE_pop "
            "holds (radicand not positive), else the subtraction form. A "
            "served margin must match within 1e-9; a NULL margin on a rateable "
            "row is allowed only where the recomputed value exceeds 1.0 (the "
            "known-bad mask). Mirrors the shared helper: if _acs.moe_ratio's "
            "branch rule changes, re-author this check in the same change."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT disability_rate_moe,"
            "    CASE WHEN num_with_disability = 0"
            "              OR num_with_disability = num_population"
            f"     THEN {_acs.moe_boundary_proportion_sql('num_population')}"
            "      WHEN CAST(num_with_disability_moe AS DOUBLE) * num_population"
            "              <= CAST(num_with_disability AS DOUBLE)"
            "              * num_population_moe"
            "      THEN SQRT(POWER(CAST(num_with_disability_moe AS DOUBLE), 2)"
            "        + POWER(CAST(num_with_disability AS DOUBLE)"
            "                / num_population, 2)"
            "        * POWER(num_population_moe, 2)) / num_population"
            "      ELSE SQRT(GREATEST("
            "        POWER(CAST(num_with_disability_moe AS DOUBLE), 2)"
            "        - POWER(CAST(num_with_disability AS DOUBLE)"
            "                / num_population, 2)"
            "        * POWER(num_population_moe, 2), 0)) / num_population"
            "    END AS expected_moe"
            f"  FROM {{object}} WHERE {_DERIVED_ROW}"
            "    AND num_population > 0 AND num_with_disability IS NOT NULL"
            "    AND num_with_disability_moe IS NOT NULL"
            "    AND num_population_moe IS NOT NULL"
            ") WHERE (disability_rate_moe IS NOT NULL"
            "         AND ABS(disability_rate_moe - expected_moe) > 1e-9)"
            "    OR (disability_rate_moe IS NULL AND expected_moe <= 0.999999999)"
        ),
        "mustBe": 0,
    },
    {
        "name": "count_margins_present_with_estimates",
        "description": (
            "Every published count carries its published margin: B18101 and "
            "S1810 C01/C02 publish no controlled-estimate or other annotation "
            "sentinel in 2020-2024, so a NULL count margin beside a present "
            "estimate would be new source behavior that must be looked at "
            "(a controlled estimate would need its null_meaning), not passed."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (num_with_disability IS NOT NULL AND num_with_disability_moe IS NULL)"
            " OR (num_population IS NOT NULL AND num_population_moe IS NULL)"
            " OR (num_one_disability IS NOT NULL AND num_one_disability_moe IS NULL)"
            " OR (num_two_plus_disabilities IS NOT NULL"
            "     AND num_two_plus_disabilities_moe IS NULL)"
        ),
        "mustBe": 0,
    },
    _partition_check("sex_partition_sums_to_all", "demographic", SEXES, "age_bracket"),
    _partition_check(
        "age_partition_sums_to_all", "age_bracket", AGE_BRACKETS, "demographic"
    ),
    {
        "name": "number_of_disabilities_sums_to_with_disability",
        "description": (
            "C18108 splits everyone with a disability into exactly one type or "
            "two or more types: num_one_disability + num_two_plus_disabilities "
            "= num_with_disability wherever the split is served (NULL-guarded; "
            "no tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_one_disability IS NOT NULL"
            " AND num_two_plus_disabilities IS NOT NULL"
            " AND num_with_disability IS NOT NULL"
            " AND num_one_disability + num_two_plus_disabilities"
            " <> num_with_disability"
        ),
        "mustBe": 0,
    },
    {
        "name": "number_of_disabilities_only_on_total_row",
        "description": (
            "Structural fact, both directions: the C18108 one-type / two-or-more "
            "split (and its margins) is present on every total row (demographic, "
            "age_bracket and race_iteration all 'all') and on no other row - "
            "C18108 has no sex or race breakdown and its age bands (under 18, "
            "18-64, 65+) do not match age_bracket."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({_TOTAL_ROW} AND ("
            " num_one_disability IS NULL OR num_two_plus_disabilities IS NULL"
            " OR num_one_disability_moe IS NULL"
            " OR num_two_plus_disabilities_moe IS NULL))"
            f" OR (NOT {_TOTAL_ROW} AND (num_one_disability IS NOT NULL"
            " OR num_two_plus_disabilities IS NOT NULL"
            " OR num_one_disability_moe IS NOT NULL"
            " OR num_two_plus_disabilities_moe IS NOT NULL))"
        ),
        "mustBe": 0,
    },
    {
        "name": "race_rows_only_at_all_sexes_and_ages",
        "description": (
            "Structural fact: S1810 publishes race / Hispanic-origin rows only "
            "for all sexes and all ages, so a race_iteration other than 'all' "
            "appears only with demographic 'all' and age_bracket 'all'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE race_iteration <> 'all'"
            " AND (demographic <> 'all' OR age_bracket <> 'all')"
        ),
        "mustBe": 0,
    },
    {
        "name": "full_row_set_per_geography",
        "description": (
            f"Completeness: every year x geography carries exactly "
            f"{ROWS_PER_GEOGRAPHY} rows - the 21-row sex x age cross at "
            "race_iteration 'all' plus the 8 race-iteration rows at all sexes x "
            "all ages. With grain uniqueness and "
            "race_rows_only_at_all_sexes_and_ages this proves the set is "
            "complete, including exactly one total row."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GEO} FROM {{object}} GROUP BY {_GEO}"
            f" HAVING COUNT(*) <> {ROWS_PER_GEOGRAPHY})"
        ),
        "mustBe": 0,
    },
    {
        "name": "race_iterations_within_total",
        "description": (
            "Per year x geography no race iteration's population or "
            "with-a-disability count exceeds the total row's, and 'white' "
            "(White alone, not Hispanic) plus 'hispanic' (any race) - two "
            "disjoint groups - never exceed the total (the other iterations "
            "overlap 'hispanic' and are never summed)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, district_code,"
            " tract_geoid,"
            f" MAX(CASE WHEN {_TOTAL_ROW} THEN num_population END) AS tp,"
            f" MAX(CASE WHEN {_TOTAL_ROW} THEN num_with_disability END) AS tw,"
            " MAX(CASE WHEN race_iteration <> 'all' THEN num_population END) AS mp,"
            " MAX(CASE WHEN race_iteration <> 'all' THEN num_with_disability END)"
            " AS mw,"
            " SUM(CASE WHEN race_iteration IN ('white', 'hispanic')"
            " THEN num_population END) AS wh_p,"
            " SUM(CASE WHEN race_iteration IN ('white', 'hispanic')"
            " THEN num_with_disability END) AS wh_w"
            f" FROM {{object}} GROUP BY {_GEO})"
            " WHERE mp > tp OR mw > tw OR wh_p > tp OR wh_w > tw"
        ),
        "mustBe": 0,
    },
    _geography_sum_check("county_fips", "county"),
    _geography_sum_check("tract_geoid", "tract"),
    {
        "name": "at_most_one_geography_fk_per_row",
        "description": (
            "Structural fact: a row carries at most one geography FK (state "
            "rows none; county/district/tract rows exactly their own)."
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
    "Disability here is the ACS survey definition - serious difficulty with "
    "hearing, vision, cognition, walking, self-care, or independent living, "
    "self- or proxy-reported - NOT the schools' 'students with disabilities' "
    "(IDEA special-education eligibility). Not every question is asked at "
    "every age: under 5 only hearing and vision, 5-17 all but independent "
    "living, so the youngest brackets measure a narrower definition. "
    "Universe: the civilian noninstitutionalized population, which EXCLUDES "
    "people in nursing homes, prisons and other institutions and active-duty "
    "military - material for the 75_plus bracket and for counties with "
    "large institutional populations. Race/ethnicity is served on the "
    "topic-specific race_iteration column, NOT the demographic axis, and "
    "only for all sexes and all ages (subject table S1810 publishes no "
    "race-by-sex or race-by-age figures): 'white' is White alone NOT "
    "Hispanic and 'hispanic' is Hispanic of any race, but the other groups "
    "are race-ALONE groups that INCLUDE Hispanic members, so the iterations "
    "overlap and never sum to 'all' (the White-alone-including-Hispanic row "
    "is not served). demographic carries sex (all/male/female); demographic "
    "and age_bracket are exact partitions. num_one_disability and "
    "num_two_plus_disabilities (table C18108) are served only on the total "
    "row (all sexes, all ages, all races): C18108 has no sex or race split "
    "and its age bands (under 18, 18-64, 65+) differ from age_bracket. "
    "disability_rate is derived from the published counts (it can differ "
    "from the Census's published one-decimal percent by rounding). Margins: "
    "every population and with-a-disability margin is published (B18101 "
    "cells or S1810, whose aggregate counts equal the B18101 sums); "
    "disability_rate_moe is S1810's published percent margin on the total, "
    "sex, age and race rows (capped by the Census at 100 points) and is "
    "derived with the Census ratio formula on the 12 sex-by-age rows (a 0 or "
    "100 percent rate takes the Census's own model margin; a derived margin "
    "above 1.0 is set to NULL); the C18108 split's margins are the Census "
    "sqrt-sum-of-squares approximation over its three age cells. A NULL "
    "rate means the group's universe estimate is 0 in the geography: no one "
    "in the group was sampled there, which is not proof there are none (and "
    "not suppression)."
)


# --- Bronze reading -------------------------------------------------------------


def group_bronze_files() -> dict[tuple[int, str], dict[str, list[Path]]]:
    """Group bronze JSON by (vintage, level) and family; hard-fail on drift.

    The expected set is pinned (5 vintages x 4 levels x (3 detailed + 9
    subject) batches): an unexpected file (a new vintage, a stray pull) must
    go through /bronze-data-structure first, and a missing one would silently
    drop a level.
    """
    groups: dict[tuple[int, str], dict[str, list[Path]]] = {}
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path.name}")
        vintage, level = int(match["vintage"]), match["level"]
        if level not in _acs.LEVEL_TO_DETAIL or vintage not in _acs.VINTAGES:
            raise ValueError(f"{path.name}: unpinned vintage or level")
        family = groups.setdefault((vintage, level), {"acs5": [], "acs5subject": []})
        family[match["family"]].append(path)

    expected = {(v, lv) for v in _acs.VINTAGES for lv in _acs.LEVEL_TO_DETAIL}
    if set(groups) != expected:
        raise ValueError(
            f"bronze (vintage, level) set drifted: missing "
            f"{sorted(expected - set(groups))}, unexpected "
            f"{sorted(set(groups) - expected)}"
        )
    for family in groups.values():
        # Sort by batch number (b10 would sort before b2 lexically).
        for paths in family.values():
            paths.sort(key=lambda p: int(FILE_RE.match(p.name)["batch"]))
    return groups


def read_group(
    vintage: int, level: str, files: dict[str, list[Path]], manifest: TransformManifest
) -> pl.DataFrame:
    """Merge one (vintage, level)'s detailed + subject batches into one wide frame.

    Each family's batches join 1:1 on the geography components inside
    ``_acs.merge_batches`` (exact batch counts enforced); the two families
    then join 1:1 the same way with a NAME check - a lost row or a NAME
    mismatch means the API paired different geographies, so hard-fail.
    """
    detailed = _acs.merge_batches(
        files["acs5"],
        vintage,
        level,
        manifest,
        era="acs5",
        expected_batches=DETAILED_BATCHES,
    )
    subject = _acs.merge_batches(
        files["acs5subject"],
        vintage,
        level,
        manifest,
        era="acs5subject",
        expected_batches=SUBJECT_BATCHES,
    )
    keys = _acs.BATCH_JOIN_KEYS[level]
    joined = detailed.join(
        subject.rename({"NAME": "_subject_name"}), on=keys, how="inner", validate="1:1"
    )
    if joined.height != detailed.height or joined.height != subject.height:
        raise ValueError(
            f"{level} {vintage}: S1810 geography differs from B18101/C18108 "
            f"({detailed.height} vs {subject.height} -> {joined.height})"
        )
    if joined.filter(pl.col("NAME") != pl.col("_subject_name")).height:
        raise ValueError(f"{level} {vintage}: NAME mismatch between table families")
    # One bronze row per geography per (vintage, level): the 12 batch files
    # are the same rows split by column, so the count is recorded once.
    manifest.record_bronze(vintage, joined.height)

    _acs.require_columns(
        joined, INT_VARIABLES + FLOAT_VARIABLES, f"{level} {vintage} merged"
    )
    # strict=True on purpose - see the module docstring. S1810 C03 cells are
    # published with one decimal ("13.1"), so they parse as Float64.
    return joined.drop("_subject_name").with_columns(
        [pl.col(c).cast(pl.Int64, strict=True) for c in INT_VARIABLES]
        + [pl.col(c).cast(pl.Float64, strict=True) for c in FLOAT_VARIABLES]
    )


# --- Integrity assertions (hard-fail before serving) ---------------------------


def _sum(cols: list[str]) -> pl.Expr:
    """NULL-propagating sum of columns (never a NULL-skipping horizontal sum)."""
    return functools.reduce(operator.add, [pl.col(c) for c in cols])


def _assert_equal(df: pl.DataFrame, left: pl.Expr, right: pl.Expr, what: str) -> None:
    """Hard-fail unless ``left == right`` on every row where both are present."""
    off = df.filter(left.is_not_null() & right.is_not_null() & (left != right))
    if off.height:
        raise ValueError(
            f"{what}: {off.height} row(s) differ, e.g. {off['NAME'][:3].to_list()}"
        )


def _b18101_members(sexes: list[str], ages: list[str]) -> tuple[list[str], list[str]]:
    """B18101 estimate columns (group totals, with-a-disability) for sex x age cells."""
    keys = [(sex, age) for sex in sexes for age in ages]
    totals = [f"{b18101(B18101_TOTAL_CELL[k])}E" for k in keys]
    withs = [f"{b18101(B18101_TOTAL_CELL[k] + 1)}E" for k in keys]
    return totals, withs


def _assert_s1810_rows(df: pl.DataFrame, label: str) -> None:
    """S1810 aggregate and race rows are the rows the pinned maps say they are."""
    # Each served S1810 aggregate equals the B18101 cells it sums (C01 total,
    # C02 with) - so its published margins can stand in for a sqrt-sum.
    for (demo, age, _), row in S1810_AGGREGATE_ROWS.items():
        totals, withs = _b18101_members(
            SEXES if demo == "all" else [demo],
            AGE_BRACKETS if age == "all" else [age],
        )
        _assert_equal(
            df, pl.col(f"{s1810(1, row)}E"), _sum(totals), f"{label} C01 row {row}"
        )
        _assert_equal(
            df, pl.col(f"{s1810(2, row)}E"), _sum(withs), f"{label} C02 row {row}"
        )
    # The totals S1810 shares with a published B18101 cell share its margin.
    for demo, row in (("all", 1), ("male", 2), ("female", 3)):
        b_cell = b18101(1 if demo == "all" else B18101_SEX_TOTAL[demo])
        for suffix in ("E", "M"):
            _assert_equal(
                df,
                pl.col(f"{s1810(1, row)}{suffix}"),
                pl.col(f"{b_cell}{suffix}"),
                f"{label} C01 row {row}{suffix} vs {b_cell}",
            )
    # White alone + the six served race-alone rows partition the total,
    # proving rows 004-010. Rows 011/012 are bounded by the identity White
    # alone = White not Hispanic + White Hispanic: 011 <= 004 and the White
    # Hispanic remainder (004 - 011) fits inside Hispanic (012).
    for col in (1, 2):
        _assert_equal(
            df,
            pl.col(f"{s1810(col, 1)}E"),
            _sum([f"{s1810(col, n)}E" for n in S1810_RACE_ALONE_ROWS]),
            f"{label} S1810 C{col:02d} race-alone partition",
        )
        white_alone = pl.col(f"{s1810(col, S1810_WHITE_ALONE_ROW)}E")
        white_nh = pl.col(f"{s1810(col, S1810_RACE_ROWS['white'])}E")
        hispanic = pl.col(f"{s1810(col, S1810_RACE_ROWS['hispanic'])}E")
        off = df.filter((white_nh > white_alone) | (white_alone - white_nh > hispanic))
        if off.height:
            raise ValueError(
                f"{label} S1810 C{col:02d}: rows 011/012 break the White-alone "
                f"identity on {off.height} row(s) - row mapping drifted"
            )


def _assert_c18108(df: pl.DataFrame, label: str) -> None:
    """C18108 counts the same people as B18101, band by band."""
    _assert_equal(
        df, pl.col("C18108_001E"), pl.col("B18101_001E"), f"{label} C18108 total"
    )
    for band, (one, two, ages) in C18108_BANDS.items():
        totals, withs = _b18101_members(SEXES, list(ages))
        band_total = pl.col(f"{c18108(one - 1)}E")
        _assert_equal(df, band_total, _sum(totals), f"{label} C18108 {band} total")
        _assert_equal(
            df,
            _sum([f"{c18108(one)}E", f"{c18108(two)}E"]),
            _sum(withs),
            f"{label} C18108 {band} with",
        )
        _assert_equal(
            df,
            band_total,
            _sum([f"{c18108(n)}E" for n in (one, two, two + 1)]),
            f"{label} C18108 {band} partition",
        )


def _check_c03_percents(df: pl.DataFrame, label: str) -> int:
    """Hard-fail unless each served C03 percent is its row's 100 x C02 / C01.

    Within rounding (0.15 point): this proves the C03 margin served beside the
    derived rate belongs to the same S1810 row. Returns how many published
    percents differ from round(100 x C02 / C01, 1) (the Census rounds from
    unrounded figures) for the manifest note.
    """
    rounding_diffs = 0
    for r in SERVED_ROWS:
        if r.rate_moe is None:
            continue
        pct = pl.col(f"{r.rate_moe}E")
        derived = 100.0 * pl.col(f"{r.with_disability}E") / pl.col(f"{r.population}E")
        scoped = df.filter(pl.col(f"{r.population}E") > 0)
        bad = scoped.filter(pct.is_null() | ((pct - derived).abs() > 0.15))
        if bad.height:
            raise ValueError(
                f"{label} {r.rate_moe}E: {bad.height} published percent(s) disagree "
                f"with 100 x C02 / C01 beyond rounding"
            )
        rounding_diffs += scoped.filter(
            (pct - (derived * 10).round(0) / 10).abs() > 0.05
        ).height
    return rounding_diffs


def assert_source_consistency(
    df: pl.DataFrame, vintage: int, level: str
) -> dict[str, int]:
    """Prove the pinned row mappings against B18101 before anything is served.

    Every check is an exact equality on published integers except the C03
    percent check, which allows the Census's one-decimal rounding. Returns
    small counters for the manifest note.
    """
    label = f"{level} {vintage}"
    _assert_s1810_rows(df, label)
    _assert_c18108(df, label)
    return {
        "rows_checked": df.height,
        "c03_rounding_diffs": _check_c03_percents(df, label),
    }


# --- Reshape ---------------------------------------------------------------------


def to_long(
    df: pl.DataFrame, vintage: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Unpivot the 29 served rows per geography into tidy rows, wide over metrics."""
    avg_weight = _acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage]
    # C18108 all-ages split: exact sum of the three band cells; Census
    # sqrt-sum-of-squares margin with the zero-estimate rule (one-step sums).
    split: dict[str, tuple[pl.Expr, pl.Expr]] = {}
    for col, pick in (("num_one_disability", 0), ("num_two_plus_disabilities", 1)):
        cells = [c18108(band[pick]) for band in C18108_BANDS.values()]
        split[col] = (
            _sum([f"{c}E" for c in cells]),
            _acs.moe_sum(*[f"{c}M" for c in cells], estimates=[f"{c}E" for c in cells]),
        )

    null_int, null_float = pl.lit(None, dtype=pl.Int64), pl.lit(None, dtype=pl.Float64)
    frames: list[pl.DataFrame] = []
    for r in SERVED_ROWS:
        num = pl.col(f"{r.with_disability}E")
        den = pl.col(f"{r.population}E")
        if r.rate_moe is None:
            # Sex x age cell: no published rate margin - Census ratio formula
            # (0%/100% model at the boundary) from the published count margins.
            rate_moe = _acs.moe_ratio(
                num.cast(pl.Float64),
                den.cast(pl.Float64),
                pl.col(f"{r.with_disability}M").cast(pl.Float64),
                pl.col(f"{r.population}M").cast(pl.Float64),
                avg_weight=avg_weight,
            )
        else:
            # S1810's published percent margin, 0-100 -> proportion; rounded
            # to 3 decimals (lossless: published to 0.1 point) so 2.2 serves
            # as 0.022, not the float artifact 0.022000000000000002.
            rate_moe = (pl.col(f"{r.rate_moe}M") / 100.0).round(3)
        # The C18108 split rides only on the total row (no sex/race split,
        # mismatched age bands); every other row carries typed NULLs.
        is_total = r[:3] == ("all", "all", "all")
        exprs = [
            pl.lit(vintage, dtype=pl.Int32).alias("year"),
            pl.col("county_fips"),
            pl.col("district_code"),
            pl.col("tract_geoid"),
            pl.lit(SOURCE_KEY[r]).alias("_source"),
            pl.lit(r.demographic).alias("demographic"),
            pl.lit(r.age_bracket).alias("age_bracket"),
            pl.lit(r.race_iteration).alias("race_iteration"),
            # Rate NULL on a zero/NULL universe or a NULL numerator (no
            # denominator - not proof there is no one in the group).
            pl.when(den.is_null() | (den == 0) | num.is_null())
            .then(None)
            .otherwise(num.cast(pl.Float64) / den.cast(pl.Float64))
            .alias("disability_rate"),
            rate_moe.cast(pl.Float64).alias("disability_rate_moe"),
            num.alias("num_with_disability"),
            pl.col(f"{r.with_disability}M").alias("num_with_disability_moe"),
            den.alias("num_population"),
            pl.col(f"{r.population}M").alias("num_population_moe"),
        ]
        for col in ("num_one_disability", "num_two_plus_disabilities"):
            est, moe = split[col] if is_total else (null_int, null_float)
            exprs += [est.alias(col), moe.cast(pl.Float64).alias(f"{col}_moe")]
        exprs.append(pl.col("detail_level"))
        frames.append(df.select(exprs))
    long = pl.concat(frames)

    for col in CATEGORICAL_COLUMNS:
        manifest.record_categorical(
            column=col,
            map_dict=CATEGORY_MAPS[col],
            bronze_series=long["_source"],
            gold_series=long[col],
        )
    long = long.drop("_source")
    # §4b: a derived proportion margin above 1.0 is known-bad (wider than the
    # whole scale) - NULL it, keep the row, record the mask. Published S1810
    # margins never exceed 1.0 (the Census caps them at 100 points).
    return _acs.null_moe_over_one(long, ["disability_rate_moe"], manifest, vintage)


def transform_group(
    vintage: int, level: str, files: dict[str, list[Path]], manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[str, int]]:
    """One (vintage, level): read, assert, NULL sentinels, geography, reshape."""
    df = read_group(vintage, level, files, manifest)
    checks = assert_source_consistency(df, vintage, level)
    # Sentinels NULLed on the RAW served cells before any sum or ratio, so an
    # annotation value can never leak into a served figure.
    df = _acs.null_sentinels(
        df, COUNT_VARIABLES + SERVED_RATE_MOE_CELLS, manifest, vintage
    )
    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)
    return to_long(df, vintage, manifest), checks


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames: list[pl.DataFrame] = []
    cross_checks: dict[str, dict[str, int]] = {}
    for (vintage, level), files in sorted(group_bronze_files().items()):
        logger.info(f"Processing {level} {vintage}")
        long, checks = transform_group(vintage, level, files, manifest)
        frames.append(long)
        cross_checks[f"{level}_{vintage}"] = checks

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))
    manifest.add_note(
        "source_consistency_assertions",
        {
            "rule": (
                "Hard-failed unless: every served S1810 C01/C02 aggregate equals "
                "the B18101 cells it sums (and C01 rows 001-003 share B18101's "
                "margins); S1810 race-alone rows 004-010 sum to the total and rows "
                "011/012 satisfy 011 <= 004 and 004 - 011 <= 012; C18108 "
                "total = B18101_001 and, per band, total / one + two-or-more = the "
                "B18101 band sums; every served S1810 C03 percent is within 0.15 "
                "point of 100 x C02 / C01. c03_rounding_diffs counts rows where "
                "the published percent differs from round(100 x C02 / C01, 1) "
                "(Census rounds from unrounded figures)."
            ),
            "per_level_vintage": cross_checks,
        },
    )
    manifest.add_note(
        "rate_moe_source",
        {
            "published_s1810_c03": sorted(
                f"{r.demographic}/{r.age_bracket}/{r.race_iteration} <- {r.rate_moe}M"
                for r in SERVED_ROWS
                if r.rate_moe
            ),
            "derived_moe_ratio": sorted(
                f"{r.demographic}/{r.age_bracket}"
                for r in SERVED_ROWS
                if not r.rate_moe
            ),
            "unserved_s1810_rows": {
                "004": "White alone (incl. Hispanic) - no race_iteration key",
                "019-069": "disability type by age - census/acs/disability_by_type",
            },
        },
    )

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (one merged frame per (vintage, level) yields one row
    # per key; the guard above proves it); sort_col keeps the decision explicit.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="num_population")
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

    write_contract()
    run_topic_validation(GOLD_DIR)
    logger.info("disability_status transform complete")


def write_contract() -> None:
    """Emit the ODCS contract (column order = STANDARD_COLUMNS minus detail_level)."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Disability status of the civilian noninstitutionalized population "
            "from the American Community Survey 5-year estimates (detailed "
            "tables B18101, Sex by Age by Disability Status, and C18108, Age by "
            "Number of Disabilities, with subject table S1810, Disability "
            "Characteristics), for Georgia at state, county, school district, "
            "and census tract geography, vintages 2020-2024: the share of "
            "people with a hearing, vision, cognitive, ambulatory, self-care or "
            "independent-living difficulty, by sex x age group and by "
            "race/ethnicity, with the underlying counts, the number with one "
            "versus two or more disabilities, and 90 percent margins of error."
        ),
        title="Disability Status (ACS)",
        summary=(
            "The share of people with a disability in each Georgia community, "
            "by sex, age group and race/ethnicity - American Community Survey "
            "5-year estimates down to the census-tract level."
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
                "validValues": ["all", "female", "male"],
                "example": "female",
                "short_description": "Sex: all, male or female.",
                "description": (
                    "Sex (FK to the demographics dimension): 'male', 'female', "
                    "or 'all' (both sexes). Mutually exclusive - male + female "
                    "= all for every count. Race/ethnicity is on "
                    "race_iteration, not here; race rows exist only at "
                    "demographic 'all'."
                ),
            },
            {
                "name": "age_bracket",
                "type": "string",
                "nullable": False,
                "validValues": ["all", *AGE_BRACKETS],
                "example": "65_74",
                "short_description": "Age group; 'all' is every age.",
                "description": (
                    "Age group from table B18101: under_5, 5_17, 18_34, 35_64, "
                    "65_74, 75_plus, or 'all' (every age). The six brackets "
                    "are mutually exclusive and sum exactly to 'all'. Not "
                    "every disability question is asked at every age (under 5: "
                    "hearing and vision only; 5-17: all but independent "
                    "living), so the youngest brackets measure a narrower "
                    "definition. Race rows exist only at age_bracket 'all'."
                ),
            },
            {
                "name": "race_iteration",
                "type": "string",
                "nullable": False,
                "validValues": sorted(["all", *S1810_RACE_ROWS]),
                "example": "hispanic",
                "short_description": (
                    "Census race/ethnicity group; the groups overlap, so never "
                    "sum them - 'all' is the total."
                ),
                "description": (
                    "Census race/Hispanic-origin group from subject table "
                    "S1810 (topic-specific categorical - NOT the shared "
                    "demographic axis and no FK to the demographics "
                    "dimension), published only for all sexes and all ages "
                    "(demographic and age_bracket 'all'). 'all' = everyone; "
                    "'white' = White alone, not Hispanic or Latino; 'hispanic' "
                    "= Hispanic or Latino of any race; 'black', "
                    "'native_american', 'asian', 'pacific_islander', 'other', "
                    "'multiracial' = race-alone groups (two or more races for "
                    "multiracial) that INCLUDE Hispanic members. The groups "
                    "OVERLAP and are NOT mutually exclusive (a Hispanic Black "
                    "person is in both 'hispanic' and 'black'), so the rows "
                    "never sum to 'all' and must not be added across this "
                    "column. S1810's White-alone row including Hispanic "
                    "members is not served."
                ),
            },
            {
                "name": "disability_rate",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.1312,
                "short_description": "Share of people with a disability.",
                "description": (
                    "Share of the group's civilian noninstitutionalized "
                    "population with at least one of the six ACS disabilities "
                    "(serious difficulty hearing, seeing, with cognition, "
                    "walking or climbing stairs, with self-care, or with "
                    "independent living) (0-1), derived as num_with_disability "
                    "/ num_population. NULL when the group's universe estimate "
                    "is 0 in the geography: no one in the group was sampled "
                    "there, which is not proof there are none (and not "
                    "suppression). Not the same construct as school data's "
                    "'students with disabilities' (IDEA eligibility)."
                ),
            },
            {
                "name": "disability_rate_moe",
                "type": "float64",
                "unit": "proportion",
                "null_meaning": (
                    "No margin: the rate is NULL (zero universe), or - on the "
                    "12 sex-by-age rows only - the derived margin exceeded 1.0 "
                    "(a degenerate small-sample cell; a 0 or 100 percent "
                    "rate's model margin exceeds 1.0 only on a universe of 12 "
                    "people or fewer)."
                ),
                "description": (
                    "90 percent margin of error for disability_rate (0-1 "
                    "scale). On the total, each-sex, each-age-bracket and "
                    "race rows (demographic or age_bracket 'all') it is the "
                    "Census's PUBLISHED margin of S1810's percent with a "
                    "disability, divided by 100 (published to 0.1 point and "
                    "capped by the Census at 100 points, so a value of 1.0 is "
                    "the Census's own cap, served as published). On the 12 "
                    "sex-by-age rows (male/female x a non-'all' bracket), "
                    "where no rate margin is published, it is DERIVED from the "
                    "published count margins with the Census ratio formula: "
                    "the subtraction form, with the addition-form fallback "
                    "whenever the radicand is not positive; a rate of exactly "
                    "0 or 1 instead takes the Census's own model margin, 1.645 "
                    "* sqrt(R * (1 - R) * AW / N) with R = min(2.3 * AW / N, "
                    "0.5), N the population and AW Georgia's average survey "
                    "weight for the vintage (18 in 2020, 19 in 2021-2024); a "
                    "derived margin above 1.0 is set to NULL as known-bad. "
                    "Never the headline metric."
                ),
            },
            {
                "name": "num_with_disability",
                "type": "int64",
                "unit": "count",
                "metric_component": "numerator",
                "example": 1409891,
                "description": (
                    "People in the group with at least one of the six ACS "
                    "disabilities (ACS estimate) - the rate's numerator. "
                    "Published B18101 cell on the sex-by-age rows; S1810's "
                    "published count elsewhere (equal to the B18101 sum, "
                    "asserted by the transform)."
                ),
            },
            {
                "name": "num_with_disability_moe",
                "type": "int64",
                "unit": "count",
                "description": (
                    "90 percent margin of error for num_with_disability, as "
                    "published (B18101 cell margin on the sex-by-age rows, "
                    "S1810 margin elsewhere)."
                ),
            },
            {
                "name": "num_population",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 10746448,
                "description": (
                    "The group's civilian noninstitutionalized population (ACS "
                    "estimate) - the rate's denominator and the universe of "
                    "the disability questions. Excludes people in "
                    "institutions (nursing homes, prisons, juvenile "
                    "facilities) and active-duty military. Published B18101 "
                    "cell on the sex-by-age rows; S1810's published total "
                    "elsewhere (equal to the B18101 sum, asserted)."
                ),
            },
            {
                "name": "num_population_moe",
                "type": "int64",
                "unit": "count",
                "description": (
                    "90 percent margin of error for num_population, as "
                    "published (B18101 cell margin on the sex-by-age rows, "
                    "S1810 margin elsewhere)."
                ),
            },
            {
                "name": "num_one_disability",
                "type": "int64",
                "unit": "count",
                "null_meaning": (
                    "Not published for this breakdown: the number-of-"
                    "disabilities split (table C18108) is served only on the "
                    "total row (demographic, age_bracket and race_iteration "
                    "all 'all')."
                ),
                "example": 764252,
                "description": (
                    "People with exactly one of the six disability types (ACS "
                    "table C18108, summed over its under 18 / 18-64 / 65+ "
                    "bands) - a subset of num_with_disability; with "
                    "num_two_plus_disabilities it sums exactly to it. Served "
                    "only on the total row."
                ),
            },
            {
                "name": "num_one_disability_moe",
                "type": "float64",
                "unit": "count",
                "null_meaning": (
                    "Not published for this breakdown (served only on the "
                    "total row, like num_one_disability)."
                ),
                "description": (
                    "90 percent margin of error for num_one_disability: the "
                    "Census sqrt-sum-of-squares approximation over the three "
                    "C18108 age cells' published margins, counting only the "
                    "largest margin among cells estimated at zero "
                    "(non-integer, unrounded)."
                ),
            },
            {
                "name": "num_two_plus_disabilities",
                "type": "int64",
                "unit": "count",
                "null_meaning": (
                    "Not published for this breakdown: the number-of-"
                    "disabilities split (table C18108) is served only on the "
                    "total row (demographic, age_bracket and race_iteration "
                    "all 'all')."
                ),
                "example": 645639,
                "description": (
                    "People with two or more of the six disability types (ACS "
                    "table C18108, summed over its under 18 / 18-64 / 65+ "
                    "bands) - a subset of num_with_disability. Served only on "
                    "the total row."
                ),
            },
            {
                "name": "num_two_plus_disabilities_moe",
                "type": "float64",
                "unit": "count",
                "null_meaning": (
                    "Not published for this breakdown (served only on the "
                    "total row, like num_two_plus_disabilities)."
                ),
                "description": (
                    "90 percent margin of error for num_two_plus_disabilities: "
                    "the Census sqrt-sum-of-squares approximation over the "
                    "three C18108 age cells' published margins, counting only "
                    "the largest margin among cells estimated at zero "
                    "(non-integer, unrounded)."
                ),
            },
        ],
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSST5Y2024.S1810?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        suppressed_to_null=False,
        default_detail="counties",
        non_additive=[_acs.RACE_ITERATION_NON_ADDITIVE],
        dependent_filters=[
            {
                "primary": "age_bracket",
                "dependent": "race_iteration",
                "note": (
                    "race_iteration values other than 'all' exist only at "
                    "age_bracket 'all' (and demographic 'all'): S1810 "
                    "publishes no race-by-age or race-by-sex figures."
                ),
            },
            {
                "primary": "demographic",
                "dependent": "race_iteration",
                "note": (
                    "race_iteration values other than 'all' exist only at "
                    "demographic 'all' (and age_bracket 'all')."
                ),
            },
        ],
        search_aliases={
            "en": [
                "disability",
                "disabled people",
                "people with disabilities",
                "disability rate",
                "disability by race",
                "disability by age",
                "multiple disabilities",
                "share with disability",
                "race",
            ],
            "es": [
                "discapacidad",
                "personas con discapacidad",
                "tasa de discapacidad",
                "discapacitados",
                "discapacidad por raza",
                "discapacidad por edad",
                "varias discapacidades",
                "raza",
            ],
        },
    )


if __name__ == "__main__":
    main()
