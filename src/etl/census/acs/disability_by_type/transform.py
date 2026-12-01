"""Transform ACS B18102-B18107 bronze into the disability_by_type gold fact table.

One row per year x geography x demographic (sex: all / male / female) x
disability_type x age_bracket with the derived ``difficulty_rate`` (key metric:
people with the difficulty / the type's civilian noninstitutionalized
universe), its 90%% margin, and the numerator / denominator counts with their
margins, at four detail levels (state / county / district / tract), vintages
2020-2024 (D9). Single era: a pinned-variable API pull with identical cell ids
and labels in every vintage (label digests verified by ``download.py``), so no
column-based era detection applies - schema drift hard-fails via
``require_columns`` instead.

Measure family (structure doc: SINGLE TOPIC)
--------------------------------------------
The six tables are the six ACS disability questions - one observation (a
person's functional difficulty at interview) on one ``disability_type`` axis,
same-event variants with one key metric. ``difficulty_rate`` is the key metric;
``num_with_difficulty`` / ``num_population`` are its numerator / denominator;
every ``*_moe`` is a same-event uncertainty variant (§2a criteria 2 and 4).
The "no difficulty" cells are not served (= population - with).

Axes (the design decisions this module owns)
--------------------------------------------
- ``disability_type`` (hearing B18102, vision B18103, cognitive B18104,
  ambulatory B18105, self_care B18106, independent_living B18107) is declared
  ``non_additive``: a person can report several difficulties, so counts never
  add across types (the any-disability count is ``census/acs/disability_status``).
  It has no ``all`` value on purpose.
- Sex goes on the shared ``demographic`` FK (``all`` / ``male`` / ``female``,
  the demographics dimension's ``gender`` category), not a topic-local
  ``sex`` column: male / female are mutually exclusive and ``all`` is their
  exact sum, so the FK's promise holds (census CLAUDE.md: the column depends
  on exclusivity; the ACS undocumented-characteristics and ICE topics do the
  same). Keys come from ``DEMOGRAPHIC_ALIASES`` on the Census sex labels.
- ``age_bracket`` keeps the tables' own six mutually exclusive bands (under_5,
  5_17, 18_34, 35_64, 65_74, 75_plus) plus ``all``. A type covers only the
  bands its question is asked of: hearing and vision all six (``all`` = all
  ages); cognitive, ambulatory and self-care from 5_17 (``all`` = 5 and over);
  independent living from 18_34 (``all`` = 18 and over). Bands a type lacks
  have no row. S1810's broader under 18 / 18-64 / 65+ groups are NOT served:
  they would overlap the detailed bands on one axis. Column name and values
  match ``population_by_age`` and the sibling ``disability_status`` (same
  B18101-family bands), so the two disability topics join on it (the
  structure doc's proposed ``age_group`` was dropped for that reason).

Counts and margins: published wherever the Census publishes the aggregate
--------------------------------------------------------------------------
- male / female x one age band: the published B-table cells (universe cell,
  "with" cell) with their published margins.
- male / female x ``all``: the published sex total is the universe (published
  margin); the with-difficulty count is the NULL-propagating sum of that sex's
  age-band cells, its margin ``_acs.moe_sum`` with the zero-estimate rule
  (non-integer; conservative - it ignores between-cell correlation).
- ``all`` x one age band and ``all`` x ``all``: subject table S1810 (Disability
  Characteristics, rows 019-069, "disability type by detailed age") publishes
  these aggregates, so their margins are the Census's own. S1810 is read from
  the SIBLING bronze directory ``data/bronze/census/acs/disability_status``
  (its ``acs5subject_*`` files, all nine batches; the topic's
  ``topic-status.yaml`` entry lists both directories in ``bronze:`` so the
  freshness gate covers them). The transform asserts on every row that
  S1810's universe (C01) and with-difficulty count (C02) equal the B-table
  sums exactly and that S1810's published percent (C03, 0-100, one decimal)
  equals 100 x the derived rate within its 0.1 rounding; it hard-fails
  otherwise. Then: ``num_population_moe`` = S1810 C01 margin (age rows; the
  ``all`` x ``all`` universe is the table's own published total 001),
  ``num_with_difficulty_moe`` = S1810 C02 margin, and ``difficulty_rate_moe``
  = S1810 C03 margin / 100 (whole tenths of a percentage point). Note S1810's
  "Population under 18 years" row under cognitive / ambulatory / self-care is
  the 5-17 band (those questions start at age 5; asserted via C01 = B-table
  5-17 cells).
- ``difficulty_rate`` is always num_with_difficulty / num_population (exact,
  not S1810's rounded percent), NULL when the universe estimate is 0 (no one
  in the group was sampled there - not proof there are none, not suppression).
- male / female rate margins use the Census ratio formula (``_acs.moe_ratio``,
  addition-form fallback when the radicand is not positive; a rate of exactly
  0 or 1 takes the Census 0%/100% model with the vintage's pinned Georgia
  average weight - the civilian noninstitutionalized population is a person
  universe).

§4b masks: ACS annotation sentinels -> NULL + ``manifest.record_masked``
(``_acs.null_sentinels``). The B tables carry none (structure doc full scan);
S1810 carries -666666666 / -222222222 in C03 where a row's universe is 0
(the rate is NULL there anyway) - those are NULLed on the raw cells before
any use. A derived rate margin above 1.0 is known-bad and NULLed
(``_acs.null_moe_over_one``); a published S1810 margin never exceeds 100
points.

Dedup tie-break: moot - one (vintage, level) batch group yields exactly one
row per key (``assert_no_natural_key_collisions`` proves it); ``sort_col`` =
``num_population`` only keeps the decision explicit.

Quality checks (§15b): rate reconciliation + co-null biconditional, subset
bound, margin positivity / co-null / formula reconciliation (male / female
rows) / published-whole-number checks (all rows), sex and age partitions,
shared universes across types, county -> state and tract -> county
additivity, type x age coverage and one total row per type.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- ``year`` = ACS vintage END year from the filename.
- Metric casts use ``strict=True`` deliberately (verified all-numeric source;
  a non-numeric cell is schema drift and must hard-fail, not silently NULL).
- District rows: Census SDU codes map to standard-district ``district_code``
  via ``_acs.sdu_to_district_code`` (Fort Stewart 00003 and the 99999
  remainder entry drop and are recorded).

Usage:
    uv run python -m src.etl.census.acs.disability_by_type.transform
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
from src.etl.census.acs.disability_by_type.download import TABLES
from src.utils.demographics import DEMOGRAPHIC_ALIASES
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

TOPIC = "disability_by_type"
BRONZE_DIR = Path("data/bronze/census/acs/disability_by_type")
# S1810 (published type x age aggregates + margins) lives in the sibling
# topic's bronze; topic-status.yaml's `bronze:` field names both directories.
SUBJECT_BRONZE_DIR = Path("data/bronze/census/acs/disability_status")
GOLD_DIR = Path("data/gold/census/disability_by_type")

FILE_RE = re.compile(
    r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)
SUBJECT_FILE_RE = re.compile(
    r"^acs5subject_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)
N_TABLE_BATCHES = sum(len(t.batches) for t in TABLES)  # 12: two per table
N_SUBJECT_BATCHES = 9  # S1810 C01..C03 x rows 001-069 (disability_status pull)

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "demographic",
    "disability_type",
    "age_bracket",
    "difficulty_rate",
    "difficulty_rate_moe",
    "num_with_difficulty",
    "num_with_difficulty_moe",
    "num_population",
    "num_population_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    "disability_type": pl.Utf8,
    "age_bracket": pl.Utf8,
    "difficulty_rate": pl.Float64,
    "difficulty_rate_moe": pl.Float64,
    "num_with_difficulty": pl.Int64,
    # Float64 on purpose: the male/female all-ages count is a moe_sum.
    "num_with_difficulty_moe": pl.Float64,
    "num_population": pl.Int64,
    # Every universe margin is published (B-table cell or S1810 C01).
    "num_population_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "difficulty_rate",
    "difficulty_rate_moe",
    "num_with_difficulty",
    "num_with_difficulty_moe",
    "num_population",
    "num_population_moe",
]
GRAIN_CATEGORICALS = ["demographic", "disability_type", "age_bracket"]
NATURAL_KEYS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    *GRAIN_CATEGORICALS,
]
DEDUP_KEYS = {
    level: keys + GRAIN_CATEGORICALS for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

# --- Pinned axes ------------------------------------------------------------

# Census table labels (verified against groups/{table}.json 2020-2024; the
# download pins their digest) -> gold keys. "Total" is the table's own total.
AGE_BRACKET_BY_LABEL = {
    "Total": "all",
    "Under 5 years": "under_5",
    "5 to 17 years": "5_17",
    "18 to 34 years": "18_34",
    "35 to 64 years": "35_64",
    "65 to 74 years": "65_74",
    "75 years and over": "75_plus",
}
SEX_LABELS = ("Total", "Male", "Female")
# Effective slice of the shared aliases (TOTAL -> all, MALE -> male, ...).
DEMOGRAPHIC_BY_SEX_LABEL = {
    label: DEMOGRAPHIC_ALIASES[label.upper()] for label in SEX_LABELS
}

_AGES_ALL = (
    "Under 5 years",
    "5 to 17 years",
    "18 to 34 years",
    "35 to 64 years",
    "65 to 74 years",
    "75 years and over",
)
_AGES_5_PLUS = _AGES_ALL[1:]
_AGES_18_PLUS = _AGES_ALL[2:]


class TypeSpec(NamedTuple):
    """One disability table: its gold key, age bands and S1810 rows."""

    table: str
    disability_type: str
    ages: tuple[str, ...]
    s1810_header_row: int  # the type's all-ages row (C02 count, C03 percent)
    s1810_age_rows: dict[str, int]  # age label -> S1810 row (C01/C02/C03)


TYPE_SPECS: tuple[TypeSpec, ...] = (
    TypeSpec(
        "B18102",
        "hearing",
        _AGES_ALL,
        19,
        dict(zip(_AGES_ALL, (21, 22, 24, 25, 27, 28), strict=True)),
    ),
    TypeSpec(
        "B18103",
        "vision",
        _AGES_ALL,
        29,
        dict(zip(_AGES_ALL, (31, 32, 34, 35, 37, 38), strict=True)),
    ),
    # S1810 labels row 040 "Population under 18 years", but the cognitive
    # question starts at age 5: it is the 5-17 band (C01 asserted equal).
    TypeSpec(
        "B18104",
        "cognitive",
        _AGES_5_PLUS,
        39,
        dict(zip(_AGES_5_PLUS, (40, 42, 43, 45, 46), strict=True)),
    ),
    TypeSpec(
        "B18105",
        "ambulatory",
        _AGES_5_PLUS,
        47,
        dict(zip(_AGES_5_PLUS, (48, 50, 51, 53, 54), strict=True)),
    ),
    TypeSpec(
        "B18106",
        "self_care",
        _AGES_5_PLUS,
        55,
        dict(zip(_AGES_5_PLUS, (56, 58, 59, 61, 62), strict=True)),
    ),
    TypeSpec(
        "B18107",
        "independent_living",
        _AGES_18_PLUS,
        63,
        dict(zip(_AGES_18_PLUS, (65, 66, 68, 69), strict=True)),
    ),
)
DISABILITY_TYPE_BY_TABLE = {s.table: s.disability_type for s in TYPE_SPECS}

# Every table is [total, male block, female block]; a sex block is [sex total,
# then (age total, with, no) per band]. Guard the arithmetic against the pins.
_PINNED_CELLS = {t.table: len(t.cells) for t in TABLES}
for _spec in TYPE_SPECS:
    if _PINNED_CELLS.get(_spec.table) != 1 + 2 * (1 + 3 * len(_spec.ages)):
        raise RuntimeError(f"{_spec.table}: cell layout disagrees with download.TABLES")
if list(_PINNED_CELLS) != [s.table for s in TYPE_SPECS]:
    raise RuntimeError("TYPE_SPECS tables differ from download.TABLES")

TABLE_VARIABLES = [v for t in TABLES for v in t.variables]


def s1810(column: int, row: int, suffix: str) -> str:
    """S1810 variable id, e.g. s1810(2, 19, "E") -> 'S1810_C02_019E'."""
    return f"S1810_C{column:02d}_{row:03d}{suffix}"


class RowSource(NamedTuple):
    """Where one gold row's numbers come from (B cell ids, no E/M suffix)."""

    sex_label: str  # "Total" | "Male" | "Female"
    age_label: str  # "Total" | a band label
    universe: tuple[str, ...]
    with_cells: tuple[str, ...]
    s1810_row: int | None  # S1810 row publishing this aggregate (both sexes)


def row_sources(spec: TypeSpec) -> list[RowSource]:
    """All (sex x age) rows of one table, with their source cells."""
    n = len(spec.ages)

    def cell(i: int) -> str:
        return f"{spec.table}_{i:03d}"

    by_sex_age: dict[tuple[str, str], tuple[str, str]] = {}
    rows: list[RowSource] = []
    for sex, base in (("Male", 2), ("Female", 3 + 3 * n)):
        for i, age in enumerate(spec.ages):
            by_sex_age[(sex, age)] = (cell(base + 1 + 3 * i), cell(base + 2 + 3 * i))
            rows.append(
                RowSource(
                    sex,
                    age,
                    (by_sex_age[(sex, age)][0],),
                    (by_sex_age[(sex, age)][1],),
                    None,
                )
            )
        sex_withs = tuple(by_sex_age[(sex, age)][1] for age in spec.ages)
        rows.append(RowSource(sex, "Total", (cell(base),), sex_withs, None))
    for age in spec.ages:
        (mu, mw), (fu, fw) = by_sex_age[("Male", age)], by_sex_age[("Female", age)]
        rows.append(
            RowSource("Total", age, (mu, fu), (mw, fw), spec.s1810_age_rows[age])
        )
    all_withs = tuple(w for _, w in by_sex_age.values())
    rows.append(
        RowSource("Total", "Total", (cell(1),), all_withs, spec.s1810_header_row)
    )
    return rows


ROW_SOURCES: dict[str, list[RowSource]] = {s.table: row_sources(s) for s in TYPE_SPECS}

# The S1810 cells this topic reads: per type, the all-ages row's C02/C03 and
# each age row's C01/C02/C03 (E + M). C01 on the header row is -888888888
# (not applicable) in every file and is never read.
_SUBJECT_COUNT_CELLS = [
    s1810(c, r, s)
    for spec in TYPE_SPECS
    for r in (spec.s1810_header_row, *spec.s1810_age_rows.values())
    for c in (1, 2)
    if not (c == 1 and r == spec.s1810_header_row)
    for s in ("E", "M")
]
_SUBJECT_PCT_CELLS = [
    s1810(3, r, s)
    for spec in TYPE_SPECS
    for r in (spec.s1810_header_row, *spec.s1810_age_rows.values())
    for s in ("E", "M")
]
SUBJECT_VARIABLES = _SUBJECT_COUNT_CELLS + _SUBJECT_PCT_CELLS


def _sum(columns: list[str]) -> pl.Expr:
    """NULL-propagating sum (never a NULL-skipping horizontal sum)."""
    return functools.reduce(operator.add, [pl.col(c) for c in columns])


# --- Quality checks (§15b) ----------------------------------------------------

_GEO = "county_fips, district_code, tract_geoid"
_IS_STATE = "county_fips IS NULL AND district_code IS NULL AND tract_geoid IS NULL"

QUALITY_CHECKS = [
    {
        "name": "rate_reconciles_with_components",
        "description": (
            "difficulty_rate equals num_with_difficulty / num_population "
            "(tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE difficulty_rate IS NOT NULL"
            " AND num_with_difficulty IS NOT NULL AND num_population > 0"
            " AND ABS(difficulty_rate"
            " - CAST(num_with_difficulty AS DOUBLE) / num_population) > 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "difficulty_rate_null_without_valid_components",
        "description": (
            "Co-null rule: a rate never exists without valid components - "
            "difficulty_rate is NULL wherever the universe is zero/NULL or "
            "the with-difficulty count is NULL."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE (num_population IS NULL"
            " OR num_population = 0 OR num_with_difficulty IS NULL)"
            " AND difficulty_rate IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "difficulty_rate_present_with_valid_components",
        "description": (
            "Completeness direction of the co-null rule (together a "
            "biconditional): a row with a positive universe and a present "
            "with-difficulty count always carries a rate."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_population > 0"
            " AND num_with_difficulty IS NOT NULL AND difficulty_rate IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "with_difficulty_within_population",
        "description": (
            "The with-difficulty count never exceeds its universe (strict "
            "subset invariant)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_with_difficulty IS NOT NULL"
            " AND num_population IS NOT NULL"
            " AND num_with_difficulty > num_population"
        ),
        "mustBe": 0,
    },
    {
        "name": "difficulty_rate_moe_positive_when_present",
        "description": (
            "A served difficulty_rate_moe is strictly positive: S1810's "
            "published margins are at least 0.1 point, and the derived "
            "male/female margins use the 0%/100% model at the boundaries and "
            "the addition-form fallback on any non-positive radicand."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE difficulty_rate_moe IS NOT NULL"
            " AND difficulty_rate_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "difficulty_rate_moe_null_when_rate_null",
        "description": (
            "A margin never exists without its rate. The converse is not an "
            "invariant: a derived male/female margin above 1.0 is NULLed "
            "(known-bad) while its rate is served."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE difficulty_rate IS NULL"
            " AND difficulty_rate_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_rate_margin_present_with_rate",
        "description": (
            "On demographic 'all' rows the rate margin is S1810's published "
            "margin, which the Census publishes for every row with a nonzero "
            "universe: a served rate there always carries a margin."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE demographic = 'all'"
            " AND difficulty_rate IS NOT NULL AND difficulty_rate_moe IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "difficulty_rate_moe_reconciles_with_components",
        "description": (
            "On male/female rows difficulty_rate_moe equals the Census ratio "
            "formula recomputed from the served components (_acs.moe_ratio): "
            "with p = num_with_difficulty / num_population, a rate of exactly "
            "0 or 1 takes the Census 0%/100% model 1.645 * sqrt(R * (1 - R) * "
            "AW / N) with R = min(2.3 * AW / N, 0.5), N the universe and AW "
            "the vintage's pinned Georgia average weight; otherwise the "
            "addition form when MOE_with * N <= with * MOE_N (radicand not "
            "positive), else the subtraction form. A served margin matches "
            "within 1e-9; a NULL margin on a rateable row is allowed only "
            "where the recomputed value exceeds 1.0 (the known-bad mask). "
            "demographic 'all' rows carry S1810's published margin instead "
            "(see published_rate_margins_are_whole_tenths). Mirrors the shared "
            "helper: if _acs.moe_ratio's branch rule changes, re-author this "
            "check in the same change."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT difficulty_rate_moe,"
            "    CASE WHEN num_with_difficulty = 0"
            "              OR num_with_difficulty = num_population"
            f"     THEN {_acs.moe_boundary_proportion_sql('num_population')}"
            "      WHEN num_with_difficulty_moe * num_population"
            "              <= CAST(num_with_difficulty AS DOUBLE) * num_population_moe"
            "      THEN SQRT(POWER(num_with_difficulty_moe, 2)"
            "        + POWER(CAST(num_with_difficulty AS DOUBLE) / num_population, 2)"
            "        * POWER(num_population_moe, 2)) / num_population"
            "      ELSE SQRT(GREATEST(POWER(num_with_difficulty_moe, 2)"
            "        - POWER(CAST(num_with_difficulty AS DOUBLE) / num_population, 2)"
            "        * POWER(num_population_moe, 2), 0)) / num_population"
            "    END AS expected_moe"
            "  FROM {object}"
            "  WHERE demographic IN ('male', 'female') AND num_population > 0"
            "    AND num_with_difficulty IS NOT NULL"
            "    AND num_with_difficulty_moe IS NOT NULL"
            "    AND num_population_moe IS NOT NULL"
            ") WHERE (difficulty_rate_moe IS NOT NULL"
            "         AND ABS(difficulty_rate_moe - expected_moe) > 0.000000001)"
            "    OR (difficulty_rate_moe IS NULL AND expected_moe <= 0.999999999)"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_rate_margins_are_whole_tenths",
        "description": (
            "demographic 'all' rows carry S1810's published percent margin / "
            "100, which the Census rounds to 0.1 percentage point: a margin "
            "that is not a whole multiple of 0.001 there would mean the "
            "derived formula leaked in."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE demographic = 'all'"
            " AND difficulty_rate_moe IS NOT NULL"
            " AND ABS(difficulty_rate_moe * 1000"
            " - ROUND(difficulty_rate_moe * 1000)) > 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "with_difficulty_margins_whole_where_published",
        "description": (
            "num_with_difficulty_moe is a published margin (a whole number) "
            "on every row except male/female x age_bracket 'all', whose count "
            "is summed over age bands and carries the sqrt-sum-of-squares "
            "approximation."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE NOT (demographic <> 'all' AND age_bracket = 'all')"
            " AND num_with_difficulty_moe IS NOT NULL"
            " AND num_with_difficulty_moe <> ROUND(num_with_difficulty_moe)"
        ),
        "mustBe": 0,
    },
    {
        "name": "age_brackets_sum_to_all",
        "description": (
            "The age bands partition each type's universe: per year x "
            "geography x demographic x disability_type, the non-'all' rows' "
            "num_population and num_with_difficulty sum exactly to the 'all' "
            "row (NULL-guarded; exact - every value is a published cell or an "
            "exact sum of cells)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT year, {_GEO}, demographic, disability_type,"
            "    MAX(CASE WHEN age_bracket = 'all' THEN num_population"
            " END) AS pop_total,"
            "    SUM(CASE WHEN age_bracket <> 'all' THEN num_population"
            " END) AS pop_parts,"
            "    MAX(CASE WHEN age_bracket = 'all' THEN num_with_difficulty"
            " END) AS w_total,"
            "    SUM(CASE WHEN age_bracket <> 'all' THEN num_with_difficulty"
            " END) AS w_parts,"
            "    COUNT(CASE WHEN age_bracket <> 'all' AND (num_population IS NULL"
            "          OR num_with_difficulty IS NULL) THEN 1 END) AS null_parts"
            "  FROM {object}"
            f"  GROUP BY year, {_GEO}, demographic, disability_type"
            ") WHERE null_parts = 0"
            "  AND ((pop_total IS NOT NULL AND pop_parts <> pop_total)"
            "   OR (w_total IS NOT NULL AND w_parts <> w_total))"
        ),
        "mustBe": 0,
    },
    {
        "name": "sexes_sum_to_all",
        "description": (
            "Sex partitions every cell: per year x geography x "
            "disability_type x age_bracket, the male and female rows' "
            "num_population and num_with_difficulty sum exactly to the 'all' "
            "row (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT year, {_GEO}, disability_type, age_bracket,"
            "    MAX(CASE WHEN demographic = 'all' THEN num_population END) AS pop_all,"
            "    MAX(CASE WHEN demographic = 'male' THEN num_population END) AS pop_m,"
            "    MAX(CASE WHEN demographic = 'female' THEN num_population"
            " END) AS pop_f,"
            "    MAX(CASE WHEN demographic = 'all' THEN num_with_difficulty"
            " END) AS w_all,"
            "    MAX(CASE WHEN demographic = 'male' THEN num_with_difficulty"
            " END) AS w_m,"
            "    MAX(CASE WHEN demographic = 'female' THEN num_with_difficulty"
            " END) AS w_f"
            "  FROM {object}"
            f"  GROUP BY year, {_GEO}, disability_type, age_bracket"
            ") WHERE (pop_all IS NOT NULL AND pop_m IS NOT NULL AND pop_f IS NOT NULL"
            "         AND pop_m + pop_f <> pop_all)"
            "    OR (w_all IS NOT NULL AND w_m IS NOT NULL AND w_f IS NOT NULL"
            "         AND w_m + w_f <> w_all)"
        ),
        "mustBe": 0,
    },
    {
        "name": "universe_shared_across_types",
        "description": (
            "The six tables tabulate the same civilian noninstitutionalized "
            "population: per year x geography x demographic, every type's "
            "universe for one age band is identical, and the 'all' universes "
            "agree within an age floor (hearing = vision for all ages; "
            "cognitive = ambulatory = self_care for 5 and over). A mismatch "
            "means a cell was read from the wrong position."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT year, {_GEO}, demographic,"
            "    CASE WHEN age_bracket <> 'all' THEN age_bracket"
            "         WHEN disability_type IN ('hearing', 'vision') THEN 'all_ages'"
            "         WHEN disability_type = 'independent_living' THEN 'ages_18_plus'"
            "         ELSE 'ages_5_plus' END AS universe_group,"
            "    MIN(num_population) AS lo, MAX(num_population) AS hi"
            "  FROM {object}"
            f"  GROUP BY year, {_GEO}, demographic, universe_group"
            ") WHERE lo <> hi"
        ),
        "mustBe": 0,
    },
    {
        "name": "age_brackets_match_type_universe",
        "description": (
            "Structural fact: under_5 rows exist only for hearing and vision "
            "(the other questions start at age 5), and 5_17 rows never for "
            "independent_living (asked from age 18)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (age_bracket = 'under_5'"
            "  AND disability_type NOT IN ('hearing', 'vision'))"
            " OR (age_bracket = '5_17' AND disability_type = 'independent_living')"
        ),
        "mustBe": 0,
    },
    {
        "name": "entity_has_six_types_with_total_rows",
        "description": (
            "Every (year, geography) entity carries all six disability types, "
            "each with exactly one demographic 'all' x age_bracket 'all' row "
            "(the pinned default)."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, {_GEO} FROM {{object}}"
            f" GROUP BY year, {_GEO} HAVING COUNT(DISTINCT disability_type) <> 6"
            " OR SUM(CASE WHEN demographic = 'all' AND age_bracket = 'all'"
            " THEN 1 ELSE 0 END) <> 6) AS bad"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rows_sum_to_state",
        "description": (
            "Geographic additivity: per year x demographic x disability_type "
            "x age_bracket the 159 county rows' num_population and "
            "num_with_difficulty sum exactly to the state row (ACS counts at "
            "nested geographies of one vintage come from the same weighted "
            "microdata). District rows are excluded: two Census-only SDUs are "
            "dropped."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, demographic, disability_type, age_bracket,"
            f"    MAX(CASE WHEN {_IS_STATE} THEN num_population END) AS st_pop,"
            "    SUM(CASE WHEN county_fips IS NOT NULL THEN num_population"
            " END) AS co_pop,"
            f"    MAX(CASE WHEN {_IS_STATE} THEN num_with_difficulty END) AS st_w,"
            "    SUM(CASE WHEN county_fips IS NOT NULL THEN num_with_difficulty"
            " END) AS co_w"
            "  FROM {object} WHERE county_fips IS NOT NULL OR"
            f"    ({_IS_STATE})"
            "  GROUP BY year, demographic, disability_type, age_bracket"
            ") WHERE (st_pop IS NOT NULL AND co_pop IS NOT NULL AND st_pop <> co_pop)"
            "    OR (st_w IS NOT NULL AND co_w IS NOT NULL AND st_w <> co_w)"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_equals_tract_sum",
        "description": (
            "Geographic additivity at tract grain: per year x demographic x "
            "disability_type x age_bracket x county, the county row equals the "
            "sum of its tract rows (tract_geoid prefix = county_fips) for "
            "num_population and num_with_difficulty (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, demographic, disability_type, age_bracket,"
            "    COALESCE(county_fips, SUBSTR(tract_geoid, 1, 5)) AS cf,"
            "    MAX(CASE WHEN county_fips IS NOT NULL THEN num_population"
            " END) AS co_pop,"
            "    SUM(CASE WHEN tract_geoid IS NOT NULL THEN num_population"
            " END) AS tr_pop,"
            "    MAX(CASE WHEN county_fips IS NOT NULL THEN num_with_difficulty"
            " END) AS co_w,"
            "    SUM(CASE WHEN tract_geoid IS NOT NULL THEN num_with_difficulty"
            " END) AS tr_w"
            "  FROM {object} WHERE county_fips IS NOT NULL OR tract_geoid IS NOT NULL"
            "  GROUP BY year, demographic, disability_type, age_bracket,"
            "    COALESCE(county_fips, SUBSTR(tract_geoid, 1, 5))"
            ") WHERE (co_pop IS NOT NULL AND tr_pop IS NOT NULL AND co_pop <> tr_pop)"
            "    OR (co_w IS NOT NULL AND tr_w IS NOT NULL AND co_w <> tr_w)"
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

DISABILITY_TYPE_NON_ADDITIVE = {
    "column": "disability_type",
    "reason": (
        "A person can report several of the six difficulties, so counts summed "
        "across disability types count people more than once and are not the "
        "number of people with a disability (that is census/acs/disability_status); "
        "the types also cover different ages (all ages; 5 and over; 18 and over)."
    ),
}

# Topic-specific caveats FIRST (compose_limitations): Data Talk grounds on a
# 500-char sentence-truncated prefix, so the overlap + universe caveats lead.
LIMITATIONS = _acs.compose_limitations(
    "The six difficulty types overlap - one person can report several - so "
    "counts never add across disability_type (people with any disability: "
    "census/acs/disability_status). Universes differ by type: hearing and "
    "vision cover all ages, cognitive, ambulatory and self_care ages 5 and "
    "over, independent_living 18 and over, so age_bracket 'all' rates compare "
    "different populations across types; compare a type across places or "
    "an age band across types. The universe is the civilian "
    "noninstitutionalized population: nursing-home, prison and other "
    "institutional residents, and active-duty military, are excluded. "
    "Difficulties are self-reported (or reported by a household respondent) "
    "functional limitations from six survey questions - not a diagnosis, a "
    "benefit determination, or the school 'students with disabilities' "
    "(IDEA) count. A NULL difficulty_rate means the group's universe "
    "estimate is 0 in the geography: no one in the group was sampled there, "
    "which is not proof there are none (and not suppression). Margins: on "
    "demographic 'all' rows every margin is the Census's own published "
    "margin - subject table S1810's for the with-difficulty count, the rate "
    "and each age band's universe, and the B-table total cell's for the "
    "all-ages universe (S1810 publishes none there); the transform asserts "
    "S1810's counts equal the B18102-B18107 sums and its rounded percent "
    "equals the derived rate; "
    "rate margins there are rounded to 0.1 percentage point. Male and female "
    "rows carry the published B-table cell margins, except the all-ages "
    "with-difficulty count, summed over age bands, whose margin is the "
    "sqrt-sum-of-squares approximation (conservative); their rate margins "
    "are derived with the Census ratio formula (a 0 or 100 percent rate "
    "takes the Census's own model margin), and a degenerate small-sample "
    "margin above 1.0 is set to NULL."
)


# --- Bronze discovery + reading -----------------------------------------------


def _discover(
    directory: Path, pattern: re.Pattern, glob: str
) -> dict[tuple[int, str], list[Path]]:
    """(vintage, level) -> batch files ordered by batch NUMBER (b2 before b10)."""
    groups: dict[tuple[int, str], list[tuple[int, Path]]] = {}
    for path in sorted(directory.glob(glob)):
        match = pattern.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path}")
        level = match["level"]
        if level not in _acs.LEVEL_TO_DETAIL:
            raise ValueError(f"{path.name}: unknown level {level!r}")
        key = (int(match["vintage"]), level)
        groups.setdefault(key, []).append((int(match["batch"]), path))
    return {k: [p for _, p in sorted(v)] for k, v in groups.items()}


def load_subject(paths: list[Path], vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """S1810 batches -> the pinned cells, typed, sentinels NULLed + recorded."""
    subject = _acs.merge_batches(
        paths,
        vintage,
        level,
        manifest,
        era="acs5subject",
        expected_batches=N_SUBJECT_BATCHES,
    )
    _acs.require_columns(subject, SUBJECT_VARIABLES, paths[0].name)
    keys = _acs.BATCH_JOIN_KEYS[level]
    # The subject API serves floats ("-666666666.0"), so parse as Float64,
    # NULL the annotation sentinels (C03 on zero-universe rows), then prove
    # the C01/C02 counts and margins are whole before casting them to Int64.
    subject = subject.select(
        "NAME",
        *keys,
        *[pl.col(c).cast(pl.Float64, strict=True) for c in SUBJECT_VARIABLES],
    )
    subject = _acs.null_sentinels(subject, SUBJECT_VARIABLES, manifest, vintage)
    fractional = [
        c
        for c in _SUBJECT_COUNT_CELLS
        if subject.filter(pl.col(c) != pl.col(c).round()).height
    ]
    if fractional:
        raise ValueError(f"{level} {vintage}: S1810 counts not whole: {fractional[:5]}")
    return subject.with_columns(pl.col(c).cast(pl.Int64) for c in _SUBJECT_COUNT_CELLS)


def join_subject(
    df: pl.DataFrame, subject: pl.DataFrame, level: str, vintage: int
) -> pl.DataFrame:
    """Join S1810 onto the B tables 1:1 on geography (hard-fail on any gap)."""
    joined = df.join(
        subject.rename({"NAME": "_subject_name"}),
        on=_acs.BATCH_JOIN_KEYS[level],
        how="inner",
        validate="1:1",
    )
    if joined.height != df.height or joined.height != subject.height:
        raise ValueError(
            f"{level} {vintage}: S1810 geography differs from B18102-B18107 "
            f"({df.height} vs {subject.height} -> {joined.height})"
        )
    if joined.filter(pl.col("NAME") != pl.col("_subject_name")).height:
        raise ValueError(f"{level} {vintage}: NAME mismatch between S1810 and B tables")
    return joined.drop("_subject_name")


def assert_subject_matches(df: pl.DataFrame, level: str, vintage: int) -> None:
    """S1810's universe / with counts must equal the B-table sums exactly.

    This is what licenses serving S1810's margins on the both-sexes rows: the
    published aggregate counts the same people as our sum.
    """
    problems = []
    for spec in TYPE_SPECS:
        for src in ROW_SOURCES[spec.table]:
            if src.s1810_row is None:
                continue
            pairs = [(src.with_cells, s1810(2, src.s1810_row, "E"))]
            if len(src.universe) > 1:
                pairs.append((src.universe, s1810(1, src.s1810_row, "E")))
            for cells, published in pairs:
                n = df.filter(
                    _sum([f"{c}E" for c in cells]) != pl.col(published)
                ).height
                if n:
                    problems.append(f"{published} != {'+'.join(cells)} on {n} rows")
    if problems:
        raise ValueError(
            f"{level} {vintage}: S1810 differs from B tables: {problems[:5]}"
        )


# --- Reshape ------------------------------------------------------------------


def row_frame(
    df: pl.DataFrame, spec: TypeSpec, src: RowSource, vintage: int
) -> pl.DataFrame:
    """One (table, sex, age) source -> its gold rows for every geography."""
    if len(src.universe) == 1:
        # A published B cell (age total, sex total, or the table total 001).
        pop_moe = pl.col(f"{src.universe[0]}M")
    elif src.s1810_row is not None:
        # Both sexes x one band: S1810 C01 publishes it (asserted equal).
        pop_moe = pl.col(s1810(1, src.s1810_row, "M"))
    else:  # pragma: no cover - row_sources never builds this shape
        raise ValueError(f"{spec.table} {src}: summed universe without S1810")

    if len(src.with_cells) == 1:
        with_moe = pl.col(f"{src.with_cells[0]}M").cast(pl.Float64)
    elif src.s1810_row is not None:
        # Both sexes: S1810 C02 publishes the same count (asserted equal).
        with_moe = pl.col(s1810(2, src.s1810_row, "M")).cast(pl.Float64)
    else:
        # One sex, all ages: no published aggregate - Census zero-estimate
        # rule (only the largest zero-cell margin enters the sum).
        with_moe = _acs.moe_sum(
            *[f"{c}M" for c in src.with_cells],
            estimates=[f"{c}E" for c in src.with_cells],
        ).cast(pl.Float64)

    published = src.s1810_row is not None
    null_f64 = pl.lit(None, dtype=pl.Float64)
    return df.select(
        pl.lit(vintage, dtype=pl.Int32).alias("year"),
        "county_fips",
        "district_code",
        "tract_geoid",
        pl.lit(spec.table).alias("_table"),
        pl.lit(src.sex_label).alias("_sex_label"),
        pl.lit(src.age_label).alias("_age_label"),
        _sum([f"{c}E" for c in src.with_cells]).alias("num_with_difficulty"),
        with_moe.alias("num_with_difficulty_moe"),
        _sum([f"{c}E" for c in src.universe]).alias("num_population"),
        pop_moe.cast(pl.Int64).alias("num_population_moe"),
        pl.lit(published).alias("_rate_published"),
        (pl.col(s1810(3, src.s1810_row, "E")) if published else null_f64).alias(
            "_published_pct"
        ),
        (pl.col(s1810(3, src.s1810_row, "M")) / 100.0 if published else null_f64)
        .round(6)
        .alias("_published_rate_moe"),
        "detail_level",
    )


def map_axes(long: pl.DataFrame, manifest) -> pl.DataFrame:  # noqa: ANN001
    """Census table / sex / age labels -> gold keys, recorded on the manifest."""
    long = long.with_columns(
        pl.col("_sex_label")
        .replace_strict(DEMOGRAPHIC_BY_SEX_LABEL)
        .alias("demographic"),
        pl.col("_table")
        .replace_strict(DISABILITY_TYPE_BY_TABLE)
        .alias("disability_type"),
        pl.col("_age_label").replace_strict(AGE_BRACKET_BY_LABEL).alias("age_bracket"),
    )
    for column, source, mapping in (
        ("demographic", "_sex_label", DEMOGRAPHIC_BY_SEX_LABEL),
        ("disability_type", "_table", DISABILITY_TYPE_BY_TABLE),
        ("age_bracket", "_age_label", AGE_BRACKET_BY_LABEL),
    ):
        manifest.record_categorical(
            column=column,
            map_dict=mapping,
            bronze_series=long[source],
            gold_series=long[column],
        )
    return long.drop("_sex_label", "_table", "_age_label")


def derive_rate(long: pl.DataFrame, vintage: int, level: str) -> pl.DataFrame:
    """Rate from the counts; its margin published (both sexes) or derived."""
    num = pl.col("num_with_difficulty").cast(pl.Float64)
    den = pl.col("num_population").cast(pl.Float64)
    derived_moe = _acs.moe_ratio(
        num,
        den,
        pl.col("num_with_difficulty_moe"),
        pl.col("num_population_moe").cast(pl.Float64),
        avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
    )
    long = long.with_columns(
        pl.when(den.is_null() | (den == 0) | num.is_null())
        .then(None)
        .otherwise(num / den)
        .alias("difficulty_rate"),
        pl.when(pl.col("_rate_published"))
        .then(pl.col("_published_rate_moe"))
        .otherwise(derived_moe)
        .alias("difficulty_rate_moe"),
    )
    # S1810's published percent must be the same rate (to its 0.1 rounding;
    # the Census rounds from unrounded figures) and exist exactly where ours
    # does - a zero universe carries the -666666666 sentinel there.
    pub = long.filter(pl.col("_rate_published"))
    off = pub.filter(
        ((pl.col("difficulty_rate") * 100).round(1) - pl.col("_published_pct")).abs()
        > 0.1 + 1e-9
    ).height
    co_null = pub.filter(
        pl.col("difficulty_rate").is_null() != pl.col("_published_pct").is_null()
    ).height
    moe_null = pub.filter(
        pl.col("difficulty_rate").is_null() != pl.col("_published_rate_moe").is_null()
    ).height
    if off or co_null or moe_null:
        raise ValueError(
            f"{level} {vintage}: S1810 percent disagrees with the derived rate "
            f"(off by > 0.1 point: {off}; presence mismatch: {co_null}; "
            f"margin presence mismatch: {moe_null})"
        )
    return long.drop("_rate_published", "_published_pct", "_published_rate_moe")


def transform_group(
    table_paths: list[Path],
    subject_paths: list[Path],
    vintage: int,
    level: str,
    manifest,  # noqa: ANN001
) -> pl.DataFrame:
    """One (vintage, level): 12 B-table batches + 9 S1810 batches -> gold rows."""
    df = _acs.merge_batches(
        table_paths,
        vintage,
        level,
        manifest,
        era="acs5",
        expected_batches=N_TABLE_BATCHES,
    )
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, TABLE_VARIABLES, table_paths[0].name)
    # Sentinels are NULLed on the RAW cells before any sum so an annotation
    # value can never leak into a sum (none occur 2020-2024; the gate stays).
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in TABLE_VARIABLES)
    df = _acs.null_sentinels(df, TABLE_VARIABLES, manifest, vintage)
    subject = load_subject(subject_paths, vintage, level, manifest)
    df = join_subject(df, subject, level, vintage)
    assert_subject_matches(df, level, vintage)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    long = pl.concat(
        [
            row_frame(df, spec, src, vintage)
            for spec in TYPE_SPECS
            for src in ROW_SOURCES[spec.table]
        ]
    )
    long = map_axes(long, manifest)
    long = derive_rate(long, vintage, level)
    long = _acs.null_moe_over_one(long, ["difficulty_rate_moe"], manifest, vintage)
    return long.select(STANDARD_COLUMNS)


def _record_sources(manifest, n_rows_published: int) -> None:  # noqa: ANN001
    """Manifest notes: where every row's numbers come from (review coverage)."""
    manifest.add_note(
        "subject_bronze",
        {
            "directory": str(SUBJECT_BRONZE_DIR),
            "files": "acs5subject_{vintage}_{level}_b1..b9.json (S1810, sibling topic "
            "census/acs/disability_status); rows 019-069 C01/C02/C03 read",
        },
    )
    manifest.add_note(
        "row_sources",
        {
            f"{spec.disability_type}|{DEMOGRAPHIC_BY_SEX_LABEL[src.sex_label]}|"
            f"{AGE_BRACKET_BY_LABEL[src.age_label]}": {
                "num_population": "+".join(src.universe)
                + (
                    f" (margin {s1810(1, src.s1810_row, 'M')})"
                    if src.s1810_row is not None and len(src.universe) > 1
                    else ""
                ),
                "num_with_difficulty": "+".join(src.with_cells)
                + (
                    f" (= {s1810(2, src.s1810_row, 'E')}, margin "
                    f"{s1810(2, src.s1810_row, 'M')})"
                    if src.s1810_row is not None
                    else " (margin moe_sum)"
                    if len(src.with_cells) > 1
                    else ""
                ),
                "difficulty_rate_moe": (
                    f"{s1810(3, src.s1810_row, 'M')} / 100"
                    if src.s1810_row is not None
                    else "moe_ratio (derived)"
                ),
            }
            for spec in TYPE_SPECS
            for src in ROW_SOURCES[spec.table]
        },
    )
    manifest.add_note("published_margin_rows", n_rows_published)


# --- Contract -----------------------------------------------------------------


def _contract_columns() -> list[dict]:
    zero_universe = (
        "NULL when the group's universe estimate is 0 in the geography: no one "
        "in the group was sampled there, which is not proof there are none "
        "(and not suppression)."
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                "ACS 5-year vintage END year: 2024 covers the pooled 2020-2024 "
                "survey period. Consecutive vintages overlap."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit county FIPS code (state 13 + county). Populated only on "
                "county-level rows."
            ),
        },
        {
            "name": "district_code",
            "type": "string",
            "example": "660",
            "description": (
                "GCD school district code (FK to the education districts "
                "dimension). Populated only on district-level rows - Census "
                "unified-school-district estimates mapped onto the ~180 "
                "standard districts."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "example": "13121011100",
            "description": (
                "11-digit census tract GEOID (2020 boundaries). Populated only "
                "on tract-level rows."
            ),
        },
        {
            "name": "demographic",
            "type": "string",
            "nullable": False,
            "validValues": sorted(set(DEMOGRAPHIC_BY_SEX_LABEL.values())),
            "example": "all",
            "short_description": "Sex (female, male); 'all' = everyone.",
            "description": (
                "Sex as the ACS records it (FK to the demographics dimension): "
                "'male' or 'female' (the B-table sex blocks); 'all' = both "
                "sexes, their exact sum."
            ),
        },
        {
            "name": "disability_type",
            "type": "string",
            "nullable": False,
            "validValues": sorted(DISABILITY_TYPE_BY_TABLE.values()),
            "example": "ambulatory",
            "short_description": (
                "Which difficulty; types overlap, so never add them - pick one."
            ),
            "description": (
                "The ACS difficulty question: 'hearing' (deaf or serious "
                "difficulty hearing; B18102), 'vision' (blind or serious "
                "difficulty seeing even with glasses; B18103), 'cognitive' "
                "(serious difficulty concentrating, remembering or making "
                "decisions; B18104; ages 5+), 'ambulatory' (serious difficulty "
                "walking or climbing stairs; B18105; 5+), 'self_care' "
                "(difficulty dressing or bathing; B18106; 5+), "
                "'independent_living' (difficulty doing errands alone; B18107; "
                "18+). The types OVERLAP - one person can report several - so "
                "counts never add across this column, and there is no 'all' "
                "value (people with any disability: census/acs/disability_status)."
            ),
        },
        {
            "name": "age_bracket",
            "type": "string",
            "nullable": False,
            "validValues": sorted(AGE_BRACKET_BY_LABEL.values()),
            "example": "65_74",
            "short_description": "Age band; 'all' = every age the type covers.",
            "description": (
                "Age band from the B-table cells: under_5, 5_17, 18_34, 35_64, "
                "65_74, 75_plus (mutually exclusive; they sum exactly to "
                "'all'). 'all' = every age the type's question covers: all ages "
                "for hearing and vision, 5 and over for cognitive, ambulatory "
                "and self_care, 18 and over for independent_living. A type has "
                "no row for a band below its floor."
            ),
        },
        {
            "name": "difficulty_rate",
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "example": 0.0669,
            "short_description": "Share of the group with this difficulty.",
            "null_meaning": zero_universe,
            "description": (
                "People with the difficulty as a share of the group's civilian "
                "noninstitutionalized population (0-1), derived as "
                "num_with_difficulty / num_population. On demographic 'all' "
                "rows it equals S1810's published percent to its 0.1-point "
                "rounding (asserted). " + zero_universe
            ),
        },
        {
            "name": "difficulty_rate_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": (
                "No margin: the rate is NULL (zero universe), or on a male or "
                "female row the derived margin exceeded 1.0 (degenerate "
                "small-sample cell; a 0 or 100 percent rate's model margin "
                "exceeds 1.0 only on a universe of 12 people or fewer)."
            ),
            "description": (
                "90 percent margin of error for difficulty_rate. demographic "
                "'all' rows: the Census's published S1810 margin (percent / "
                "100, rounded to 0.1 percentage point; the Census caps it at "
                "100 points, so a universe of about 12 people or fewer carries "
                "1.0 there, served as published). male/female rows: "
                "derived from the served count margins with the Census ratio "
                "formula (subtraction form, addition-form fallback whenever "
                "the radicand is not positive); a rate of exactly 0 or 1 takes "
                "the Census's own model margin, 1.645 * sqrt(R * (1 - R) * AW "
                "/ N) with R = min(2.3 * AW / N, 0.5), N the universe and AW "
                "Georgia's average survey weight for the vintage (18 in 2020, "
                "19 in 2021-2024). Never the headline metric."
            ),
        },
        {
            "name": "num_with_difficulty",
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "example": 676576,
            "description": (
                "People in the group with the difficulty (ACS estimate) - the "
                "rate's numerator. A published B-table cell on male/female x "
                "age-band rows; otherwise the exact sum of those cells (on "
                "demographic 'all' rows it equals S1810's published count, "
                "asserted)."
            ),
        },
        {
            "name": "num_with_difficulty_moe",
            "type": "float64",
            "unit": "count",
            "null_meaning": "The source published no margin (annotation sentinel).",
            "description": (
                "90 percent margin of error for num_with_difficulty: the "
                "published B-table margin on male/female x age-band rows; "
                "S1810's published margin on demographic 'all' rows; on "
                "male/female x age_bracket 'all' rows (summed over age bands, "
                "not published) the Census sqrt-sum-of-squares approximation "
                "with the zero-estimate rule (non-integer; conservative)."
            ),
        },
        {
            "name": "num_population",
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 10110238,
            "description": (
                "The group's civilian noninstitutionalized population that "
                "the type's question covers - the rate's denominator: the "
                "age band's population, or on age_bracket 'all' all ages "
                "(hearing, vision), 5 and over (cognitive, ambulatory, "
                "self_care) or 18 and over (independent_living). A published "
                "B-table cell, except demographic 'all' x one age band (male + "
                "female cells, equal to S1810's published universe, asserted)."
            ),
        },
        {
            "name": "num_population_moe",
            "type": "int64",
            "unit": "count",
            "null_meaning": "The source published no margin (annotation sentinel).",
            "description": (
                "90 percent margin of error for num_population, as published: "
                "the B-table cell's margin, or S1810's margin on demographic "
                "'all' x one age band."
            ),
        },
    ]


def _emit_contract() -> None:
    """Emit the ODCS contract from the in-code declaration (step 6)."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "People with each of the six ACS disability types - hearing, "
            "vision, cognitive, ambulatory, self-care and independent-living "
            "difficulty - by sex and age, from the American Community Survey "
            "5-year estimates (detailed tables B18102-B18107; both-sexes "
            "figures carry the Census's own published margins, from subject "
            "table S1810 and the B-table totals), for "
            "Georgia at state, county, school district, and census tract "
            "geography, vintages 2020-2024: the share of each group with the "
            "difficulty, with the underlying counts and 90 percent margins of "
            "error. The types overlap and never add up."
        ),
        title="Disability by Type (ACS)",
        summary=(
            "The share of people with hearing, vision, cognitive, walking, "
            "self-care or independent-living difficulty in each Georgia "
            "community, by sex and age - ACS 5-year estimates."
        ),
        columns=_contract_columns(),
        source=(
            "U.S. Census Bureau, American Community Survey 5-Year Estimates "
            "(tables B18102-B18107 and S1810)"
        ),
        source_url="https://data.census.gov/table/ACSDT5Y2024.B18102?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # ACS publishes no suppression; the only sentinels (S1810 percent on a
        # zero universe) sit where the rate has no denominator. Zeros are real.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[DISABILITY_TYPE_NON_ADDITIVE],
        search_aliases={
            "en": [
                "hearing loss",
                "deaf",
                "vision impairment",
                "blind",
                "difficulty walking",
                "mobility limitations",
                "cognitive disability",
                "independent living",
                "self-care difficulty",
                "types of disability",
            ],
            "es": [
                "discapacidad auditiva",
                "sordera",
                "discapacidad visual",
                "ceguera",
                "dificultad para caminar",
                "movilidad reducida",
                "discapacidad cognitiva",
                "vida independiente",
                "cuidado personal",
                "tipos de discapacidad",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    tables = _discover(BRONZE_DIR, FILE_RE, "*.json")
    subjects = _discover(SUBJECT_BRONZE_DIR, SUBJECT_FILE_RE, "acs5subject_*.json")
    if not tables:
        raise RuntimeError(f"no bronze files found in {BRONZE_DIR}")
    missing = sorted(set(tables) - set(subjects))
    if missing:
        raise ValueError(f"no S1810 files in {SUBJECT_BRONZE_DIR} for {missing}")

    frames: list[pl.DataFrame] = []
    for (vintage, level), paths in sorted(tables.items()):
        logger.info(f"Processing {level} {vintage}: {len(paths)} + S1810 batches")
        frames.append(
            transform_group(paths, subjects[(vintage, level)], vintage, level, manifest)
        )

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (one pinned pull per (vintage, level) yields one row
    # per key); the explicit sort_col keeps the dedup decision documented.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="num_population")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")

    _record_sources(manifest, combined.filter(pl.col("demographic") == "all").height)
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

    _emit_contract()

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
