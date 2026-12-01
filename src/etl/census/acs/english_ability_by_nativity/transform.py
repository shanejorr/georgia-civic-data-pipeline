"""Transform ACS B16005 bronze into the english_ability_by_nativity gold fact table.

One row per year x geography x ``citizenship_status`` x ``language_group``
for the population 5 years and over, carrying the derived
``pct_limited_english`` (key metric: persons who speak English less than
"very well" / the group's persons 5+), its derived MOE, the numerator and
denominator counts (+ MOEs), and the four English-ability counts (+ MOEs) as
a wide subset hierarchy, at four detail levels: state / county / district /
tract. Single era: pinned-variable API pull, identical cell ids and labels in
every vintage (2020-2024, decision D9), so no column-based era detection
applies - schema drift hard-fails via ``require_columns`` and the import-time
label checks instead. Measure-family verdict (structure doc, re-confirmed):
SINGLE TOPIC - one event (a person's self-reported ability to speak English),
one rate; the limited-English and group-population counts are its numerator
and denominator, the four ability counts its subset hierarchy (well + not well
+ not at all = the numerator), and every MOE a same-event uncertainty variant.

Collected, not transformed (Shane, 2026-09-23)
-----------------------------------------------

The C16002 household files (*Household Language by Household Limited English
Speaking Status*; universe: HOUSEHOLDS; request batch 1) share this bronze
directory and are never read here - C16002 has no nativity axis. The pinned
inventory (``check_bronze_inventory``) recognises them by name and skips them;
the freshness gate still checksums the whole directory. They could become
their own topic (``limited_english_households``) without new bronze work. The
twenty files, ``acs5_{vintage}_{level}_b1.json``:

- 2020: acs5_2020_states_b1.json, acs5_2020_counties_b1.json,
  acs5_2020_districts_b1.json, acs5_2020_tracts_b1.json
- 2021: acs5_2021_states_b1.json, acs5_2021_counties_b1.json,
  acs5_2021_districts_b1.json, acs5_2021_tracts_b1.json
- 2022: acs5_2022_states_b1.json, acs5_2022_counties_b1.json,
  acs5_2022_districts_b1.json, acs5_2022_tracts_b1.json
- 2023: acs5_2023_states_b1.json, acs5_2023_counties_b1.json,
  acs5_2023_districts_b1.json, acs5_2023_tracts_b1.json
- 2024: acs5_2024_states_b1.json, acs5_2024_counties_b1.json,
  acs5_2024_districts_b1.json, acs5_2024_tracts_b1.json

Only the forty B16005 files ``acs5_{vintage}_{level}_b2.json`` (cells
001-024) and ``_b3.json`` (cells 025-045) are read, joined 1:1 per (vintage,
level) on the geography components (never by row position).

The row design (the decision this module owns)
----------------------------------------------

B16005 is a tree: total (001) -> native (002) / foreign born (024) -> speak
only English + four language groups (Spanish; other Indo-European; Asian and
Pacific Island; other) -> four English-ability cells per language group
("very well" / "well" / "not well" / "not at all"). Served per the topic
guidance of 2026-09-23 as 18 rows per geography:

- ``citizenship_status`` - ``all`` / ``native`` / ``foreign_born``, the
  three-value subset of the shared ``_nativity.py`` vocabulary that B16005
  publishes (no naturalized / noncitizen split). A hierarchy: all = native +
  foreign_born.
- ``language_group`` - ``all`` / ``english_only`` / ``spanish`` /
  ``other_indo_european`` / ``asian_pacific_island`` / ``other`` (topic-local
  axis). A partition of each citizenship group's persons 5+.
- **Wide ability counts, not an ``english_ability`` categorical** (the
  guidance's preferred shape, overriding the structure doc's long proposal):
  ``num_speak_english_very_well`` / ``_well`` / ``_not_well`` /
  ``_not_at_all`` sit on each citizenship_status x language_group row beside
  ``num_limited_english`` (numerator) and ``num_population_5_plus``
  (denominator). A long ability axis would scatter the numerator (three
  ability rows) and the denominator (the 'all' ability row) across rows, so
  no single row could carry the rate with its two ``metric_component`` counts
  - which Data Talk's count-weighted analysis and the Data Explorer both need
  on the same row.
- **english_only rows** carry only ``num_population_5_plus`` (+ MOE): people
  who speak only English at home are not asked the ability question, so the
  four ability counts, ``num_limited_english``, and ``pct_limited_english``
  (and their MOEs) are NULL there - never a fabricated 0. By the Census
  definition these people are not limited English proficient, which is how
  the 'all' rows treat them (next item).
- **language_group 'all' rows** use the Census standard all-language rate:
  the denominator is the whole citizenship group's persons 5+ (English-only
  speakers included, counted as not limited) and the numerator is the
  limited-English count summed over the four non-English groups. Their four
  ability counts are the sums over the four non-English groups, so they cover
  only people who speak another language: very well + well + not well + not
  at all = num_population_5_plus minus the english_only row's population
  (authored as a check).

**Published vs derived.** Every served count is either one published B16005
cell or the exact ONE-STEP sum of published cells (never a sum of other
derived rows: the zero-cell MOE rule is not associative), with the Census
sqrt-sum-of-squares margin under the zero-estimate rule (``_acs.moe_sum``
with ``estimates=``). Published: the population on 13 of 18 rows (the total
001, the native / foreign-born subtotals 002 / 024, and the ten native /
foreign-born x language cells) and every ability count on the eight native /
foreign-born x non-English rows. Derived: the population on the five
citizenship_status 'all' x specific-language rows (native + foreign-born
cells), every ability count on the ten 'all' rows that span nativities or
language groups, and ``num_limited_english`` everywhere (well + not well +
not at all). MOE columns are Float64 on purpose (derived margins are square
roots; published margins are cast, never rounded). The manifest records each
row's source cells for the review (``row_design`` note).

``pct_limited_english_moe`` uses the Census ratio formula
(``_acs.moe_ratio``, addition-form fallback whenever the radicand is not
positive, so a served margin is never 0); a rate of exactly 0 or 1 takes the
Census 0%/100% model margin instead (``avg_weight=`` the vintage's pinned
``ACS5_AVERAGE_PERSON_WEIGHT_GA``; persons 5+ are a person universe) unless
a component margin is NULL (the controlled total stays NULL); a computed
MOE > 1 is NULLed as
known-bad (section 4b, ``_acs.null_moe_over_one``, recorded via
``manifest.record_masked``).

Naming (section 16 registry)
----------------------------

The guidance name ``limited_english_share`` is unusable: the vocabulary
registry fails any column ending in ``_share`` (share-of-denominator metrics
take the ``pct_*`` prefix). Served as ``pct_limited_english`` (+ ``_moe``),
with ``num_limited_english`` / ``num_population_5_plus`` and the
``num_speak_english_*`` ability counts per the ``num_*`` count rule.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md)
------------------------------------------------------------------

- `year` = ACS vintage END year from the filename.
- Metric casts use ``strict=False`` (the standards' default) followed by a
  parse-loss guard that hard-fails if any non-null string failed to parse:
  the source is verified all-numeric, so a parse loss is schema drift, never
  suppression.
- ACS annotation sentinels: only -555555555 ("controlled estimate") on
  B16005_001M, 36 cells 2020-2024 (3-5 counties per vintage and their
  coterminous school districts; structure doc). ``_acs.null_sentinels`` runs
  on EVERY raw cell (defensively) before any sum, NULLs the value, keeps the
  row, and records the mask. The (all, all) row then serves a NULL
  ``num_population_5_plus_moe`` (controlled estimate - no sampling error
  published) and, by NULL propagation through ``moe_ratio``, a NULL
  ``pct_limited_english_moe`` (the educational_attainment precedent); the
  rate itself is served.
- Published zeros are real (``zero_is_real=True``): tiny language groups are
  legitimately 0 with a positive margin, and a zero group population yields a
  NULL rate (no denominator). A zero estimate means no one in the group was
  sampled there - not proof there are none.
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).
- Dedup tie-break is a documented no-op: one pinned pull per (vintage, level)
  yields exactly one row per natural key, which
  ``assert_no_natural_key_collisions`` proves before dedup runs; the explicit
  ``sort_col`` keeps the decision recorded.

Quality checks (section 15b) are authored below: the three exact partitions
(citizenship, language, ability) as pivots, the english_only structural
fact, the row shape, the rate co-null biconditional and reconciliations,
MOE reconciliations for every derived margin, and geographic additivity.

Usage:
    uv run python -m src.etl.census.acs.english_ability_by_nativity.transform
"""

from __future__ import annotations

import functools
import logging
import operator
from pathlib import Path
from typing import NamedTuple

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.english_ability_by_nativity.download import (
    B16005_CELLS,
    B16005_VARIABLES,
    BATCHES,
    BRONZE_DIR,
    C16002_VARIABLES,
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

TOPIC = "english_ability_by_nativity"
GOLD_DIR = Path("data/gold/census/english_ability_by_nativity")
ERA = "acs5"

# Request batches by filename batch number (download.BATCHES is 0-indexed):
# b1 = C16002 (collected, not transformed), b2 + b3 = B16005 (this topic).
C16002_BATCH = 1
B16005_BATCHES: dict[int, list[str]] = {2: BATCHES[1], 3: BATCHES[2]}
assert set(BATCHES[0]) == set(C16002_VARIABLES), "batch 1 is not C16002"
assert sorted(v for vs in B16005_BATCHES.values() for v in vs) == sorted(
    B16005_VARIABLES
), "batches 2-3 are not exactly B16005"
VARIABLES: tuple[str, ...] = tuple(B16005_VARIABLES)

LEVELS: tuple[str, ...] = tuple(_acs.LEVEL_TO_DETAIL)


# --- Served vocabularies ('all' first, as every served enum) ----------------

# The B16005 nativity split is the three-value subset of the shared vocabulary.
CITIZENSHIP_STATUS_VALUES: tuple[str, ...] = ("all", "native", "foreign_born")
assert set(CITIZENSHIP_STATUS_VALUES) <= set(_nativity.CITIZENSHIP_STATUS_VALUES)
NATIVITIES: tuple[str, ...] = ("native", "foreign_born")

LANGUAGE_GROUP_VALUES: tuple[str, ...] = (
    "all",
    "english_only",
    "spanish",
    "other_indo_european",
    "asian_pacific_island",
    "other",
)
# The four groups asked the English-ability question, in table order.
NON_ENGLISH_GROUPS: tuple[str, ...] = LANGUAGE_GROUP_VALUES[2:]

# B16005 label fragments (download.B16005_CELLS) for each served axis value;
# the row design resolves every cell id FROM ITS LABEL, so a mis-pinned id in
# the downloader fails at import instead of landing on the wrong row.
NATIVITY_LABELS: dict[str, str] = {"native": "Native", "foreign_born": "Foreign born"}
LANGUAGE_LABELS: dict[str, str] = {
    "spanish": "Speak Spanish",
    "other_indo_european": "Speak other Indo-European languages",
    "asian_pacific_island": "Speak Asian and Pacific Island languages",
    "other": "Speak other languages",
}
ABILITY_LABELS: dict[str, str] = {
    "num_speak_english_very_well": 'Speak English "very well"',
    "num_speak_english_well": 'Speak English "well"',
    "num_speak_english_not_well": 'Speak English "not well"',
    "num_speak_english_not_at_all": 'Speak English "not at all"',
}
ABILITY_COLUMNS: tuple[str, ...] = tuple(ABILITY_LABELS)
# "Less than very well" - the Census limited-English-proficiency definition.
LIMITED_ABILITY_COLUMNS: tuple[str, ...] = ABILITY_COLUMNS[1:]

# --- Output schema ----------------------------------------------------------

COUNT_COLUMNS: list[str] = [
    "num_limited_english",
    "num_population_5_plus",
    *ABILITY_COLUMNS,
]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    "language_group",
    "pct_limited_english",
    "pct_limited_english_moe",
    "num_limited_english",
    "num_limited_english_moe",
    "num_population_5_plus",
    "num_population_5_plus_moe",
    *(c for col in ABILITY_COLUMNS for c in (col, f"{col}_moe")),
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "citizenship_status": pl.Utf8,
    "language_group": pl.Utf8,
    "pct_limited_english": pl.Float64,
    "pct_limited_english_moe": pl.Float64,
    # Counts are Int64; every count MOE is Float64 because some rows derive it
    # as a square root (moe_sum) - published margins are cast, never rounded.
    **{col: pl.Int64 for col in COUNT_COLUMNS},
    **{f"{col}_moe": pl.Float64 for col in COUNT_COLUMNS},
    "detail_level": pl.Utf8,
}
assert set(TARGET_TYPES) == set(STANDARD_COLUMNS)

METRIC_COLUMNS = [c for c in STANDARD_COLUMNS[6:] if c != "detail_level"]
CATEGORICAL_COLUMNS = ["citizenship_status", "language_group"]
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

# --- The row design ---------------------------------------------------------

_LABEL_TO_CELL: dict[str, str] = {label: cell for cell, label in B16005_CELLS.items()}
assert len(_LABEL_TO_CELL) == len(B16005_CELLS), "duplicate B16005 labels"


def _cell(label: str) -> str:
    """The pinned B16005 cell id carrying ``label`` (hard-fails if absent)."""
    try:
        return _LABEL_TO_CELL[label]
    except KeyError as exc:
        raise ValueError(f"B16005 pin has no cell labelled {label!r}") from exc


def _population_cell(nativity: str, group: str) -> str:
    """The published persons-5+ subtotal for one nativity x language group."""
    nat = NATIVITY_LABELS[nativity]
    if group == "all":
        return _cell(f"{nat}:")
    if group == "english_only":
        return _cell(f"{nat}: Speak only English")
    return _cell(f"{nat}: {LANGUAGE_LABELS[group]}:")


def _ability_cell(nativity: str, group: str, column: str) -> str:
    """The published ability cell for one nativity x language group x ability."""
    return _cell(
        f"{NATIVITY_LABELS[nativity]}: {LANGUAGE_LABELS[group]}: "
        f"{ABILITY_LABELS[column]}"
    )


class RowDesign(NamedTuple):
    """The published cells composing one served row (ids without E/M)."""

    population: tuple[str, ...]  # the denominator's member cell(s)
    abilities: dict[str, tuple[str, ...]] | None  # None on english_only rows
    limited: tuple[str, ...] | None  # numerator member cells; None likewise


def _build_row_design() -> dict[tuple[str, str], RowDesign]:
    """Every (citizenship_status, language_group) -> its published cells.

    The population is the published subtotal wherever the source has one
    (the 001 total, the 002 / 024 nativity subtotals, and each nativity x
    language cell), else the native + foreign-born cells. Ability and
    numerator members are always the finest published cells - a one-step
    sum, never a sum of derived rows.
    """
    rows: dict[tuple[str, str], RowDesign] = {}
    for cs in CITIZENSHIP_STATUS_VALUES:
        nativities = NATIVITIES if cs == "all" else (cs,)
        for lg in LANGUAGE_GROUP_VALUES:
            if (cs, lg) == ("all", "all"):
                population: tuple[str, ...] = (_cell("Total:"),)
            else:
                population = tuple(_population_cell(n, lg) for n in nativities)
            if lg == "english_only":
                rows[cs, lg] = RowDesign(population, None, None)
                continue
            groups = NON_ENGLISH_GROUPS if lg == "all" else (lg,)
            abilities = {
                col: tuple(_ability_cell(n, g, col) for n in nativities for g in groups)
                for col in ABILITY_COLUMNS
            }
            limited = tuple(
                cell for col in LIMITED_ABILITY_COLUMNS for cell in abilities[col]
            )
            rows[cs, lg] = RowDesign(population, abilities, limited)
    return rows


ROW_DESIGN = _build_row_design()
ROWS_PER_GEOGRAPHY = len(ROW_DESIGN)
assert ROWS_PER_GEOGRAPHY == len(CITIZENSHIP_STATUS_VALUES) * len(LANGUAGE_GROUP_VALUES)
# Every pinned cell lands on at least one served row (none silently unused).
_CELLS_USED = {
    cell
    for design in ROW_DESIGN.values()
    for cell in (
        *design.population,
        *(c for cells in (design.abilities or {}).values() for c in cells),
    )
}
assert _CELLS_USED == set(B16005_CELLS), "row design != pinned B16005 cells"
PUBLISHED_POPULATION_ROWS = sum(len(d.population) == 1 for d in ROW_DESIGN.values())
assert PUBLISHED_POPULATION_ROWS == 13

# One manifest key per served row: its denominator member cells, which are
# unique per row. The full per-column member lists go to the row_design note.
VARIABLE_KEYS = {key: "+".join(d.population) for key, d in ROW_DESIGN.items()}
assert len(set(VARIABLE_KEYS.values())) == ROWS_PER_GEOGRAPHY, "manifest keys collide"
CITIZENSHIP_BY_CELLS = {VARIABLE_KEYS[k]: k[0] for k in ROW_DESIGN}
LANGUAGE_GROUP_BY_CELLS = {VARIABLE_KEYS[k]: k[1] for k in ROW_DESIGN}

# --- Quality checks ---------------------------------------------------------

# The geography grain and the state-row predicate, shared by the pivots.
_GEO = "year, county_fips, district_code, tract_geoid"
_STATE_ROW = "county_fips IS NULL AND district_code IS NULL AND tract_geoid IS NULL"
_PUBLISHED_NATIVITY = "citizenship_status IN ('native', 'foreign_born')"
_NON_ENGLISH_SQL = ", ".join(f"'{g}'" for g in NON_ENGLISH_GROUPS)


def _axis_sum_check(
    name: str,
    description: str,
    axis: str,
    total: str,
    parts: list[str],
    group_by: str,
    metrics: list[str],
) -> dict:
    """Pivot-style exact partition: ``total = sum(parts)`` on each metric.

    One scan grouped by ``group_by`` (never a self-join), NULL-guarded per
    metric, no tolerance: the source publishes exact partitions and every
    derived count is an exact integer sum.
    """
    selects, violations = [], []
    for m_i, metric in enumerate(metrics):
        aliases = []
        for v_i, value in enumerate([total, *parts]):
            alias = f"m{m_i}_{v_i}"
            selects.append(
                f"MAX(CASE WHEN {axis} = '{value}' THEN {metric} END) AS {alias}"
            )
            aliases.append(alias)
        guards = " AND ".join(f"{a} IS NOT NULL" for a in aliases)
        violations.append(f"({guards} AND {aliases[0]} <> {' + '.join(aliases[1:])})")
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {group_by}, {', '.join(selects)}"
            " FROM {object}"
            f" GROUP BY {group_by}) WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


def _zero_rule_terms(pairs: list[tuple[str, str]]) -> tuple[str, str]:
    """Row-level SQL pieces of ``_acs.moe_sum(estimates=...)`` over (est, moe).

    Returns (sum of squared margins of the NON-zero estimates, the largest
    margin among the zero estimates or NULL). A NULL estimate counts as
    non-zero, exactly as in the Polars helper.
    """
    nonzero = " + ".join(
        f"CASE WHEN {c} = 0 THEN 0 ELSE {m} * {m} END" for c, m in pairs
    )
    zeros = [f"CASE WHEN {c} = 0 THEN {m} END" for c, m in pairs]
    largest_zero = zeros[0] if len(zeros) == 1 else f"GREATEST({', '.join(zeros)})"
    return nonzero, largest_zero


def _rollup_moe_check(
    name: str,
    description: str,
    group_by: str,
    where: str,
    target_pred: str,
    member_pred: str,
    targets: dict[str, list[str]],
) -> dict:
    """A derived margin equals the zero-rule sum over its PUBLISHED members.

    Aggregates across the member rows (published native / foreign-born x
    language cells) instead of pivoting them: for each target column, the sum
    of squared non-zero-estimate margins over every member (row, column) and
    the largest zero-estimate margin, then compares with the target row's
    served margin (tolerance 1e-6 on Float64). ``targets`` maps a served MOE
    column to the member count columns it is summed from (each member count
    ``c`` carries its margin in ``c_moe``). NULL-guarded: a group with a NULL
    member or a NULL target is out of scope (co-null checks cover those).
    """
    selects, violations = [], []
    for t_i, (target, members) in enumerate(targets.items()):
        nonzero, largest_zero = _zero_rule_terms([(c, f"{c}_moe") for c in members])
        null_members = " OR ".join(f"{c} IS NULL OR {c}_moe IS NULL" for c in members)
        selects += [
            f"MAX(CASE WHEN {target_pred} THEN {target} END) AS t{t_i}",
            f"SUM(CASE WHEN {member_pred} THEN {nonzero} END) AS s{t_i}",
            f"MAX(CASE WHEN {member_pred} THEN {largest_zero} END) AS z{t_i}",
            f"COUNT(CASE WHEN {member_pred} AND ({null_members}) THEN 1 END) AS n{t_i}",
        ]
        violations.append(
            f"(t{t_i} IS NOT NULL AND s{t_i} IS NOT NULL AND n{t_i} = 0"
            f" AND ABS(t{t_i} - SQRT(s{t_i} + POWER(COALESCE(z{t_i}, 0), 2)))"
            " > 0.000001)"
        )
    return {
        "name": name,
        "description": description,
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {group_by}, {', '.join(selects)}"
            " FROM {object}"
            f" WHERE {where} GROUP BY {group_by}) WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


def _geography_sum_check(name: str, description: str, fk: str) -> dict:
    """County / tract rows sum EXACTLY to the state row on every count.

    Per year x citizenship_status x language_group; NULL-guarded per metric
    (english_only ability counts are NULL at every level and skip).
    """
    selects, violations = [], []
    for i, m in enumerate(COUNT_COLUMNS):
        selects += [
            f"MAX(CASE WHEN {_STATE_ROW} THEN {m} END) AS st{i}",
            f"SUM(CASE WHEN {fk} IS NOT NULL THEN {m} END) AS sm{i}",
            f"COUNT(CASE WHEN {fk} IS NOT NULL AND {m} IS NULL THEN 1 END) AS nl{i}",
        ]
        violations.append(
            f"(st{i} IS NOT NULL AND sm{i} IS NOT NULL AND nl{i} = 0"
            f" AND sm{i} <> st{i})"
        )
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, citizenship_status, language_group, "
            f"{', '.join(selects)}"
            " FROM {object}"
            " GROUP BY year, citizenship_status, language_group)"
            f" WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


def _district_nesting_check() -> dict:
    """District rows sum to AT MOST the state row, with a bounded gap.

    Three bounds, NULL-guarded: (1) no district sum exceeds the state; (2)
    the (all, all) population gap is under 1 percent of the state; (3) every
    other row's gap on any count is at most that (all, all) gap - the exact
    bound on what the two dropped Census-only SDUs can hold.
    """
    selects, violations = [], []
    for i, m in enumerate(COUNT_COLUMNS):
        selects += [
            f"MAX(CASE WHEN {_STATE_ROW} THEN {m} END) AS st{i}",
            f"SUM(CASE WHEN district_code IS NOT NULL THEN {m} END) AS sm{i}",
            f"COUNT(CASE WHEN district_code IS NOT NULL AND {m} IS NULL THEN 1 END)"
            f" AS nl{i}",
        ]
        violations.append(
            f"(st{i} IS NOT NULL AND sm{i} IS NOT NULL AND nl{i} = 0"
            f" AND (sm{i} > st{i} OR st{i} - sm{i} > total_gap))"
        )
    pop = COUNT_COLUMNS.index("num_population_5_plus")
    return {
        "name": "district_rows_nest_within_state",
        "description": (
            "Geographic nesting at district grain: for every year x "
            "citizenship_status x language_group the 180 served district "
            "rows' counts (persons 5 years and over) each sum to AT MOST the "
            "state row. District rows are not exactly additive on purpose - "
            "the two Census-only SDUs (Fort Stewart 00003, Remainder of "
            "Georgia 99999) are dropped, and their residents are the whole "
            "gap (all 182 bronze SDU rows sum exactly to the state). Bounds, "
            "all NULL-guarded: no district sum exceeds the state (a mis-joined "
            "SDU map - a charter or second code receiving a host SDU's "
            "estimates, or a duplicated SDU row); the (all, all) population "
            "gap is under 1 percent of the state (more means a standard "
            "district was silently dropped - the SDU drop cap tolerates up to "
            "5); and every row's gap on every count is at most that (all, "
            "all) population gap, the exact bound on what the dropped SDUs "
            "can hold."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT *,"
            "  MAX(CASE WHEN citizenship_status = 'all' AND language_group = 'all'"
            f"      THEN st{pop} - sm{pop} END) OVER (PARTITION BY year) AS total_gap,"
            "  MAX(CASE WHEN citizenship_status = 'all' AND language_group = 'all'"
            f"      THEN st{pop} END) OVER (PARTITION BY year) AS total_state"
            " FROM (SELECT year, citizenship_status, language_group, "
            f"{', '.join(selects)}"
            " FROM {object}"
            " GROUP BY year, citizenship_status, language_group))"
            " WHERE total_gap IS NOT NULL AND total_state IS NOT NULL"
            f" AND (total_gap > 0.01 * total_state OR {' OR '.join(violations)})"
        ),
        "mustBe": 0,
    }


_ABILITY_SUM_SQL = " + ".join(ABILITY_COLUMNS)
_LIMITED_SUM_SQL = " + ".join(LIMITED_ABILITY_COLUMNS)
_ABILITY_AND_NUMERATOR = ["num_limited_english", *ABILITY_COLUMNS]
_ENGLISH_ONLY_NULL_COLUMNS = [
    "pct_limited_english",
    "pct_limited_english_moe",
    *(c for col in _ABILITY_AND_NUMERATOR for c in (col, f"{col}_moe")),
]

QUALITY_CHECKS = [
    _axis_sum_check(
        "citizenship_all_equals_native_plus_foreign_born",
        "citizenship_status is a hierarchy, not a partition: for every year x "
        "geography x language_group, the 'all' row's num_population_5_plus, "
        "num_limited_english, and four num_speak_english_* counts (persons 5 "
        "years and over) each equal native + foreign_born exactly (source "
        "identity 001 = 002 + 024 on the (all, all) population; every other "
        "'all' count is built as that exact sum). NULL-guarded per count "
        "(english_only ability counts are NULL and skip), no tolerance.",
        "citizenship_status",
        "all",
        list(NATIVITIES),
        f"{_GEO}, language_group",
        COUNT_COLUMNS,
    ),
    _axis_sum_check(
        "language_groups_partition_population",
        "language_group partitions each citizenship group: for every year x "
        "geography x citizenship_status, the 'all' row's num_population_5_plus "
        "(persons 5 years and over) equals english_only + spanish + "
        "other_indo_european + asian_pacific_island + other exactly (source "
        "identities 003 + 004 + 009 + 014 + 019 = 002 and 025 + 026 + 031 + "
        "036 + 041 = 024; NULL-guarded, no tolerance).",
        "language_group",
        "all",
        list(LANGUAGE_GROUP_VALUES[1:]),
        f"{_GEO}, citizenship_status",
        ["num_population_5_plus"],
    ),
    _axis_sum_check(
        "non_english_groups_sum_ability_counts",
        "The language_group 'all' row's num_limited_english and four "
        "num_speak_english_* counts (persons 5 years and over) equal the sum "
        "over the four non-English groups (spanish + other_indo_european + "
        "asian_pacific_island + other) exactly, per year x geography x "
        "citizenship_status - english_only speakers are not asked the "
        "ability question and enter none of these counts (NULL-guarded, no "
        "tolerance).",
        "language_group",
        "all",
        list(NON_ENGLISH_GROUPS),
        f"{_GEO}, citizenship_status",
        _ABILITY_AND_NUMERATOR,
    ),
    {
        "name": "ability_counts_partition_language_group",
        "description": (
            "On every non-English language_group row (spanish, "
            "other_indo_european, asian_pacific_island, other), the four "
            "English-ability counts partition the group's persons 5 years and "
            "over: very_well + well + not_well + not_at_all = "
            "num_population_5_plus exactly (source identities such as 005 + "
            "006 + 007 + 008 = 004; NULL-guarded, no tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE language_group IN ({_NON_ENGLISH_SQL})"
            + "".join(f" AND {c} IS NOT NULL" for c in ABILITY_COLUMNS)
            + " AND num_population_5_plus IS NOT NULL"
            f" AND {_ABILITY_SUM_SQL} <> num_population_5_plus"
        ),
        "mustBe": 0,
    },
    {
        "name": "all_language_ability_counts_plus_english_only_equal_population",
        "description": (
            "On a language_group 'all' row the four English-ability counts "
            "cover only persons who speak a language other than English, so "
            "per year x geography x citizenship_status: very_well + well + "
            "not_well + not_at_all on the 'all' row + the english_only row's "
            "num_population_5_plus = the 'all' row's num_population_5_plus "
            "exactly (persons 5 years and over; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, citizenship_status,"
            "    MAX(CASE WHEN language_group = 'all'"
            "        THEN num_population_5_plus END) AS pop_all,"
            "    MAX(CASE WHEN language_group = 'english_only'"
            "        THEN num_population_5_plus END) AS pop_eng,"
            "    MAX(CASE WHEN language_group = 'all'"
            f"        THEN {_ABILITY_SUM_SQL} END) AS ability_sum"
            "  FROM {object}"
            f"  GROUP BY {_GEO}, citizenship_status"
            ") WHERE pop_all IS NOT NULL AND pop_eng IS NOT NULL"
            "  AND ability_sum IS NOT NULL AND pop_all <> pop_eng + ability_sum"
        ),
        "mustBe": 0,
    },
    {
        "name": "limited_english_equals_less_than_very_well",
        "description": (
            "Same-row component reconciliation: num_limited_english = "
            "num_speak_english_well + num_speak_english_not_well + "
            "num_speak_english_not_at_all exactly on every row where all four "
            "are present (the Census 'less than very well' definition; "
            "NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_limited_english IS NOT NULL"
            + "".join(f" AND {c} IS NOT NULL" for c in LIMITED_ABILITY_COLUMNS)
            + f" AND num_limited_english <> {_LIMITED_SUM_SQL}"
        ),
        "mustBe": 0,
    },
    {
        "name": "english_only_rows_carry_no_ability_split",
        "description": (
            "Structural fact: persons 5 years and over who speak only English "
            "at home are not asked the English-ability question, so every "
            "english_only row carries NULL pct_limited_english, "
            "num_limited_english, and num_speak_english_* (and their margins) "
            "- never a fabricated value; only num_population_5_plus (+ "
            "margin) is served there."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE language_group = 'english_only'"
            " AND ("
            + " OR ".join(f"{c} IS NOT NULL" for c in _ENGLISH_ONLY_NULL_COLUMNS)
            + ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_present_off_english_only",
        "description": (
            "Completeness: B16005 publishes no annotation code on any "
            "ESTIMATE in vintages 2020-2024 (the only sentinel is on the "
            "total's margin), so num_population_5_plus is present on every "
            "row, and num_limited_english, the four num_speak_english_* "
            "counts, and their margins are present on every non-english_only "
            "row. A NULL here means a new sentinel in a future vintage or a "
            "broken derivation, and must be looked at, not passed."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_population_5_plus IS NULL"
            " OR (language_group <> 'english_only' AND ("
            + " OR ".join(
                f"{c} IS NULL"
                for col in _ABILITY_AND_NUMERATOR
                for c in (col, f"{col}_moe")
            )
            + "))"
        ),
        "mustBe": 0,
    },
    {
        "name": "population_moe_null_only_on_controlled_total",
        "description": (
            "Co-null rule: the only annotation sentinel in the source is the "
            "controlled total's margin (-555555555 on B16005_001M, 3-5 "
            "counties and their coterminous school districts per vintage), "
            "so a NULL num_population_5_plus_moe appears only on the (all, "
            "all) row - every other published or derived population margin "
            "is present. A NULL elsewhere means a new sentinel and must be "
            "looked at, not passed."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_population_5_plus_moe IS NULL"
            " AND NOT (citizenship_status = 'all' AND language_group = 'all')"
        ),
        "mustBe": 0,
    },
    {
        "name": "eighteen_rows_per_geography",
        "description": (
            "Shape the partition checks assume: every year x geography "
            "carries exactly 18 rows (3 citizenship_status x 6 "
            "language_group) and exactly one (all, all) total row with a "
            "non-NULL num_population_5_plus, so a missing or masked total "
            "surfaces as a failure instead of a silently skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(CASE WHEN citizenship_status = 'all'"
            "          AND language_group = 'all'"
            "          AND num_population_5_plus IS NOT NULL THEN 1 END) AS n_total"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            f") WHERE n <> {ROWS_PER_GEOGRAPHY} OR n_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_reconciles_with_components",
        "description": (
            "pct_limited_english equals num_limited_english / "
            "num_population_5_plus (tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE pct_limited_english IS NOT NULL "
            "AND num_limited_english IS NOT NULL "
            "AND num_population_5_plus IS NOT NULL "
            "AND num_population_5_plus > 0 "
            "AND ABS(pct_limited_english - "
            "CAST(num_limited_english AS DOUBLE) / num_population_5_plus) "
            "> 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "pct_limited_english_null_without_valid_components",
        "description": (
            "Co-null rule: a rate never exists without valid components - "
            "pct_limited_english is NULL wherever the group population is "
            "zero/NULL or the limited-English count is NULL (the english_only "
            "rows and zero-estimate groups; the transform's nulling rule, made "
            "enforceable at rest)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE (num_population_5_plus IS NULL "
            "OR num_population_5_plus = 0 "
            "OR num_limited_english IS NULL) "
            "AND pct_limited_english IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "pct_limited_english_present_with_valid_components",
        "description": (
            "Completeness direction of the co-null rule, which together with "
            "pct_limited_english_null_without_valid_components makes it a "
            "biconditional: a row with a positive population and a present "
            "limited-English count always carries a rate, so a regression "
            "that silently NULLs the key metric on valid rows fails here."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_population_5_plus IS NOT NULL "
            "AND num_population_5_plus > 0 "
            "AND num_limited_english IS NOT NULL "
            "AND pct_limited_english IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "pct_limited_english_moe_null_when_rate_null",
        "description": (
            "A margin never exists without its rate: pct_limited_english_moe "
            "is NULL wherever pct_limited_english is NULL. The converse is "
            "not an invariant - a served rate carries a NULL margin when a "
            "component margin is not published (controlled total) or the "
            "derived margin exceeded 1.0 (the known-bad mask)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE pct_limited_english IS NULL "
            "AND pct_limited_english_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "pct_limited_english_moe_null_when_component_margin_null",
        "description": (
            "A rate margin is never served when a component margin is "
            "missing: pct_limited_english_moe is NULL wherever "
            "num_limited_english_moe or num_population_5_plus_moe is NULL "
            "(the controlled (all, all) total in a few counties and school "
            "districts) - NULL propagates, the margin is never understated."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE pct_limited_english_moe IS NOT NULL "
            "AND (num_limited_english_moe IS NULL "
            "OR num_population_5_plus_moe IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "pct_limited_english_moe_reconciles_with_components",
        "description": (
            "pct_limited_english_moe equals the Census ratio formula "
            "recomputed from the served components (_acs.moe_ratio): with p = "
            "num_limited_english / num_population_5_plus, a rate of exactly 0 "
            "or 1 (num = 0 or num = den) takes the Census 0%/100% model "
            "1.645 * sqrt(R * (1 - R) * AW / den) with R = min(2.3 * AW / "
            "den, 0.5) and AW the vintage's pinned Georgia average weight (a "
            "CASE on year); otherwise the addition form "
            "sqrt(MOE_num^2 + p^2 * MOE_den^2) / den when the exact-product "
            "test MOE_num * den <= num * MOE_den holds (radicand not "
            "positive), else the subtraction form. A served margin must match "
            "within 1e-9; a NULL margin on a rateable row with both component "
            "margins present is allowed only where the recomputed value "
            "exceeds 1.0 (the known-bad mask). Rows with an empty group or a "
            "NULL component are out of scope (covered by the co-null checks). "
            "Mirrors the shared helper: if _acs.moe_ratio's branch rule "
            "changes, re-author this check in the same change."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT pct_limited_english_moe,"
            "    CASE WHEN num_limited_english = 0"
            "              OR num_limited_english = num_population_5_plus"
            f"     THEN {_acs.moe_boundary_proportion_sql('num_population_5_plus')}"
            "      WHEN num_limited_english_moe * num_population_5_plus"
            "              <= CAST(num_limited_english AS DOUBLE)"
            "              * num_population_5_plus_moe"
            "      THEN SQRT(POWER(num_limited_english_moe, 2)"
            "        + POWER(CAST(num_limited_english AS DOUBLE)"
            "                / num_population_5_plus, 2)"
            "        * POWER(num_population_5_plus_moe, 2))"
            "        / num_population_5_plus"
            "      ELSE SQRT(GREATEST(POWER(num_limited_english_moe, 2)"
            "        - POWER(CAST(num_limited_english AS DOUBLE)"
            "                / num_population_5_plus, 2)"
            "        * POWER(num_population_5_plus_moe, 2), 0))"
            "        / num_population_5_plus"
            "    END AS expected_moe"
            "  FROM {object}"
            "  WHERE num_population_5_plus IS NOT NULL"
            "    AND num_population_5_plus > 0"
            "    AND num_limited_english IS NOT NULL"
            "    AND num_limited_english_moe IS NOT NULL"
            "    AND num_population_5_plus_moe IS NOT NULL"
            ") WHERE (pct_limited_english_moe IS NOT NULL"
            "         AND ABS(pct_limited_english_moe - expected_moe) > 0.000000001)"
            "    OR (pct_limited_english_moe IS NULL AND expected_moe <= 0.999999999)"
        ),
        "mustBe": 0,
    },
    {
        "name": "pct_limited_english_moe_positive_when_present",
        "description": (
            "A served pct_limited_english_moe is strictly positive: the "
            "transform serves the Census's own 0%/100% model margin for every "
            "rate of exactly 0 or 1 (e.g. a one-person cell whose numerator "
            "equals its denominator, where the subtraction form's radicand is "
            "zero) and applies the Census addition-form fallback whenever any "
            "other row's radicand is not positive, so no margin at rest may "
            "be zero or negative."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE pct_limited_english_moe IS NOT NULL "
            "AND pct_limited_english_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "limited_english_within_population",
        "description": (
            "The limited-English count never exceeds the group's persons 5 "
            "years and over (strict subset invariant)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_limited_english IS NOT NULL "
            "AND num_population_5_plus IS NOT NULL "
            "AND num_limited_english > num_population_5_plus"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_row_limited_english_moe_is_sqrt_sum_of_squares",
        "description": (
            "On the eight published native / foreign_born x non-English "
            "language rows, num_limited_english is the sum of the row's own "
            "well / not_well / not_at_all cells, so its margin is the Census "
            "sqrt-sum-of-squares of those three published margins under the "
            "zero-estimate rule (of the member cells whose estimate is 0 only "
            "the largest margin enters). Same-row, NULL-guarded, tolerance "
            "1e-6."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE {_PUBLISHED_NATIVITY}"
            f" AND language_group IN ({_NON_ENGLISH_SQL})"
            " AND num_limited_english_moe IS NOT NULL"
            + "".join(
                f" AND {c} IS NOT NULL AND {c}_moe IS NOT NULL"
                for c in LIMITED_ABILITY_COLUMNS
            )
            + " AND ABS(num_limited_english_moe - SQRT("
            + "{0} + POWER(COALESCE({1}, 0), 2)".format(
                *_zero_rule_terms([(c, f"{c}_moe") for c in LIMITED_ABILITY_COLUMNS])
            )
            + ")) > 0.000001"
        ),
        "mustBe": 0,
    },
    _rollup_moe_check(
        "citizenship_rollup_moes_are_one_step_sums",
        "Derived citizenship_status 'all' rows at a specific language_group "
        "sum the native and foreign_born published cells in ONE step, so for "
        "every year x geography x language_group (other than 'all'): the "
        "population margin (all five groups, english_only included), each "
        "ability-count margin, and the num_limited_english margin (the six "
        "published well / not_well / not_at_all cells) equal the Census "
        "sqrt-sum-of-squares over the published member margins under the "
        "zero-estimate rule. Tolerance 1e-6; NULL-guarded.",
        f"{_GEO}, language_group",
        "language_group <> 'all'",
        "citizenship_status = 'all'",
        _PUBLISHED_NATIVITY,
        {
            "num_population_5_plus_moe": ["num_population_5_plus"],
            **{f"{c}_moe": [c] for c in ABILITY_COLUMNS},
            "num_limited_english_moe": list(LIMITED_ABILITY_COLUMNS),
        },
    ),
    _rollup_moe_check(
        "language_rollup_moes_are_one_step_sums",
        "Derived language_group 'all' ability counts at citizenship_status "
        "native / foreign_born sum the four non-English groups' published "
        "cells in ONE step, so for every year x geography x nativity: each "
        "ability-count margin and the num_limited_english margin (the twelve "
        "published well / not_well / not_at_all cells) equal the Census "
        "sqrt-sum-of-squares over the published member margins under the "
        "zero-estimate rule. The population on these rows is the published "
        "subtotal (002 / 024) with its own margin and is not re-derived. "
        "Tolerance 1e-6; NULL-guarded.",
        f"{_GEO}, citizenship_status",
        f"{_PUBLISHED_NATIVITY} AND language_group <> 'english_only'",
        "language_group = 'all'",
        f"language_group IN ({_NON_ENGLISH_SQL})",
        {
            **{f"{c}_moe": [c] for c in ABILITY_COLUMNS},
            "num_limited_english_moe": list(LIMITED_ABILITY_COLUMNS),
        },
    ),
    _rollup_moe_check(
        "total_row_moes_are_one_step_sums",
        "The (all, all) row's ability counts sum eight published cells "
        "(native and foreign_born x four non-English groups) and its "
        "num_limited_english twenty-four, in ONE step, so each margin equals "
        "the Census sqrt-sum-of-squares over those published member margins "
        "under the zero-estimate rule, per year x geography. The population "
        "is the published total (001) with its own margin (NULL where "
        "controlled) and is not re-derived. Tolerance 1e-6; NULL-guarded.",
        _GEO,
        "language_group <> 'english_only'",
        "citizenship_status = 'all' AND language_group = 'all'",
        f"{_PUBLISHED_NATIVITY} AND language_group IN ({_NON_ENGLISH_SQL})",
        {
            **{f"{c}_moe": [c] for c in ABILITY_COLUMNS},
            "num_limited_english_moe": list(LIMITED_ABILITY_COLUMNS),
        },
    ),
    _geography_sum_check(
        "county_rows_sum_to_state",
        "Geographic additivity: for every year x citizenship_status x "
        "language_group the 159 county rows' counts (persons 5 years and "
        "over: population, limited-English, and the four ability counts) sum "
        "exactly to the state row - ACS counts at nested geographies of one "
        "vintage come from the same weighted microdata (verified on every "
        "B16005 cell, 2020-2024). A dropped or duplicated county or a "
        "mis-assembled FIPS breaks this (NULL-guarded).",
        "county_fips",
    ),
    _geography_sum_check(
        "tract_rows_sum_to_state",
        "Geographic additivity at tract grain: for every year x "
        "citizenship_status x language_group the 2,796 tract rows' counts "
        "(persons 5 years and over) sum exactly to the state row (the "
        "2020-vintage tracts tile the state). A dropped or duplicated tract "
        "or a mis-assembled GEOID breaks this (NULL-guarded).",
        "tract_geoid",
    ),
    _district_nesting_check(),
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
# 500-char sentence-truncated prefix, so the universe, the rate definition,
# and the english_only treatment - the analytically dangerous facts - lead.
LIMITATIONS = _acs.compose_limitations(
    "Universe: persons 5 years and over (not households). pct_limited_english "
    "is the Census limited-English-proficiency share: persons who speak a "
    "language other than English at home and speak English less than 'very "
    "well' (well, not well, or not at all), divided by all persons 5 years "
    "and over in the citizenship_status x language_group group. On "
    "language_group 'all' rows the denominator includes people who speak only "
    "English, counted as not limited (the Census standard all-language rate); "
    "english_only rows carry only num_population_5_plus, because the ability "
    "question is not asked of them - their ability counts, numerator, and "
    "rate are NULL, never 0. citizenship_status here is all / native / "
    "foreign_born only (all = native + foreign_born; B16005 has no "
    "naturalized or noncitizen split), and language_group partitions each "
    "citizenship group (all = english_only + spanish + other_indo_european + "
    "asian_pacific_island + other), so never sum an 'all' row with its "
    "parts. The four num_speak_english_* counts partition the persons 5 years "
    "and over in a non-English language group; on a language_group 'all' row "
    "they cover only people who speak another language, so they sum to the "
    "row's population minus its english_only speakers. English ability is "
    "self-reported (or reported for the person by a household respondent), "
    "not tested. Languages are the Census four-group collapse (Spanish; "
    "other Indo-European; Asian and Pacific Island; other). The (all, all), "
    "native and foreign_born totals and every native / foreign-born x "
    "language cell are published; citizenship_status 'all' rows with a "
    "specific language group, all ability counts on 'all' rows, and every "
    "num_limited_english are derived as exact sums of published B16005 cells "
    "with Census sqrt-sum-of-squares margins under the zero-estimate rule "
    "(non-integer, served as floats). The total's margin (B16005_001M) is a "
    "controlled estimate with no published sampling error in 3-5 counties "
    "and their coterminous school districts per vintage (e.g. Clarke, "
    "Clinch, Taylor), "
    "so num_population_5_plus_moe and pct_limited_english_moe are NULL on "
    "those (all, all) rows. Published zeros are real estimates, not "
    "suppression: small language groups in rural counties and many tracts "
    "are 0 with a positive margin, and a NULL pct_limited_english on a "
    "non-English row means the group's population is estimated at 0 there: "
    "no one in the group was sampled, which is not proof there are none - a "
    "zero estimate carries a margin of error like any other. "
    "pct_limited_english_moe is derived with the Census ratio formula "
    "(addition-form fallback whenever the subtraction form's radicand is not "
    "positive, so a served margin is never zero; a 0 or 100 percent rate "
    "takes the Census's own model margin for such estimates); a degenerate "
    "small-sample margin above 1.0 is set to NULL."
)


# --- Bronze reading ---------------------------------------------------------


def check_bronze_inventory() -> int:
    """Hard-fail on an unexpected or missing bronze file; return the skipped count.

    The B16005 set (vintage x level x batches 2-3) must be exactly present.
    The C16002 batch-1 files are recognised by their pinned names and skipped
    (collected, not transformed - module docstring). Anything else - a new
    vintage, a fourth batch, a renamed file - must go through
    /bronze-data-structure and be added to the pins; it is never silently
    ingested or ignored.
    """
    expected = {
        _acs.bronze_file_name(v, lv, batch=b)
        for v in _acs.VINTAGES
        for lv in LEVELS
        for b in B16005_BATCHES
    }
    not_transformed = {
        _acs.bronze_file_name(v, lv, batch=C16002_BATCH)
        for v in _acs.VINTAGES
        for lv in LEVELS
    }
    present = {p.name for p in BRONZE_DIR.glob("*.json")}
    unexpected = sorted(present - expected - not_transformed)
    missing = sorted(expected - present)
    if unexpected or missing:
        raise ValueError(
            f"bronze inventory drift in {BRONZE_DIR}: unexpected={unexpected} "
            f"missing={missing}"
        )
    skipped = sorted(present & not_transformed)
    logger.info(
        f"Skipping {len(skipped)} C16002 file(s) (collected, not transformed; "
        f"Shane, 2026-09-23), e.g. {skipped[:2]}"
    )
    return len(skipped)


def _cast_cells(df: pl.DataFrame, label: str) -> pl.DataFrame:
    """Cast every pinned cell to Int64 (strict=False) behind a parse-loss guard.

    The source is verified all-numeric with no JSON nulls, so a non-null
    string that fails to parse is schema drift, not suppression - hard-fail
    rather than let it become a silent NULL.
    """
    cast = df.with_columns(pl.col(c).cast(pl.Int64, strict=False) for c in VARIABLES)
    lost = [c for c in VARIABLES if cast[c].null_count() > df[c].null_count()]
    if lost:
        raise ValueError(f"{label}: non-numeric values in {lost[:5]}")
    return cast


# --- Row construction -------------------------------------------------------


def _sum_expr(cells: tuple[str, ...]) -> tuple[pl.Expr, pl.Expr]:
    """(estimate, margin) expressions for a published cell or a one-step sum.

    A single cell serves the published estimate + published margin (cast to
    Float64, never rounded). A multi-cell sum is NULL-propagating (never a
    NULL-skipping horizontal sum: a masked member must NULL the sum) with the
    Census sqrt-sum-of-squares margin under the zero-estimate rule.
    """
    if len(cells) == 1:
        return pl.col(f"{cells[0]}E"), pl.col(f"{cells[0]}M").cast(pl.Float64)
    estimate = functools.reduce(operator.add, [pl.col(f"{c}E") for c in cells])
    margin = _acs.moe_sum(*[f"{c}M" for c in cells], estimates=[f"{c}E" for c in cells])
    return estimate, margin


def _row_frame(
    df: pl.DataFrame, vintage: int, key: tuple[str, str], design: RowDesign
) -> pl.DataFrame:
    """One served (citizenship_status, language_group) row per geography."""
    null_count, null_moe = pl.lit(None, pl.Int64), pl.lit(None, pl.Float64)
    population, population_moe = _sum_expr(design.population)
    if design.limited is None:
        # english_only: the ability question is not asked - NULL, never 0.
        limited, limited_moe = null_count, null_moe
        abilities = {col: (null_count, null_moe) for col in ABILITY_COLUMNS}
    else:
        assert design.abilities is not None
        limited, limited_moe = _sum_expr(design.limited)
        abilities = {col: _sum_expr(cells) for col, cells in design.abilities.items()}
    return df.select(
        pl.lit(vintage, dtype=pl.Int32).alias("year"),
        pl.col("county_fips"),
        pl.col("district_code"),
        pl.col("tract_geoid"),
        pl.lit(VARIABLE_KEYS[key]).alias("_variable"),
        pl.lit(key[0]).alias("citizenship_status"),
        pl.lit(key[1]).alias("language_group"),
        limited.alias("num_limited_english"),
        limited_moe.alias("num_limited_english_moe"),
        population.alias("num_population_5_plus"),
        population_moe.alias("num_population_5_plus_moe"),
        *(
            expr.alias(name)
            for col, (est, moe) in abilities.items()
            for expr, name in ((est, col), (moe, f"{col}_moe"))
        ),
        pl.col("detail_level"),
    )


def _derive_rate(long: pl.DataFrame, vintage: int, manifest) -> pl.DataFrame:  # noqa: ANN001
    """Add pct_limited_english + its MOE from the cleaned components.

    NULL when the group population is zero/NULL or the numerator is NULL
    (english_only rows), so a masked component can never fabricate a rate.
    ``moe_ratio`` NULLs the margin in exactly those cases too (a NULL
    numerator propagates through both branches), and a NULL component margin
    (the controlled total) propagates to a NULL rate margin.
    """
    num = pl.col("num_limited_english").cast(pl.Float64)
    den = pl.col("num_population_5_plus").cast(pl.Float64)
    long = long.with_columns(
        pl.when(den.is_null() | (den == 0) | num.is_null())
        .then(None)
        .otherwise(num / den)
        .alias("pct_limited_english"),
        _acs.moe_ratio(
            num,
            den,
            pl.col("num_limited_english_moe"),
            pl.col("num_population_5_plus_moe"),
            avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
        ).alias("pct_limited_english_moe"),
    )
    # Section 4b: a derived rate margin above 1.0 is impossible on a [0,1]
    # scale (degenerate small-sample cell) - NULLed + recorded, row kept.
    return _acs.null_moe_over_one(long, ["pct_limited_english_moe"], manifest, vintage)


def _record_state_headline(long: pl.DataFrame, vintage: int, manifest) -> None:  # noqa: ANN001
    """Log + attach the state headline rows for the review's cross-check."""
    headline = {}
    for cs, lg in (
        ("all", "all"),
        ("native", "all"),
        ("foreign_born", "all"),
        ("foreign_born", "spanish"),
    ):
        row = long.filter(
            (pl.col("citizenship_status") == cs) & (pl.col("language_group") == lg)
        )
        headline[f"{cs}/{lg}"] = {
            "num_limited_english": row["num_limited_english"][0],
            "num_population_5_plus": row["num_population_5_plus"][0],
            "pct_limited_english": round(row["pct_limited_english"][0], 6),
        }
    logger.info(f"Vintage {vintage}: state headline {headline}")
    manifest.add_note(f"state_headline_{vintage}", headline)


def transform_group(vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One (vintage, level) batch pair -> the 18 tidy rows per geography."""
    # Batch 2 carries B16005 cells 001-024 and batch 3 cells 025-045; each
    # file must carry its own pinned slice.
    paths = [
        BRONZE_DIR / _acs.bronze_file_name(vintage, level, batch=batch)
        for batch in B16005_BATCHES
    ]
    df = _acs.merge_batches(
        paths,
        vintage,
        level,
        manifest,
        era=ERA,
        batch_columns=list(B16005_BATCHES.values()),
    )
    manifest.record_bronze(vintage, df.height)

    # Sentinels are NULLed on the RAW cells BEFORE any sum so an annotation
    # value can never leak into a derived row; masks are recorded before the
    # SDU drop so the manifest counts match the structure doc's census.
    df = _cast_cells(df, f"{level} {vintage}")
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    long = pl.concat(
        [_row_frame(df, vintage, key, design) for key, design in ROW_DESIGN.items()]
    )
    for column, map_dict in (
        ("citizenship_status", CITIZENSHIP_BY_CELLS),
        ("language_group", LANGUAGE_GROUP_BY_CELLS),
    ):
        manifest.record_categorical(
            column=column,
            map_dict=map_dict,
            bronze_series=long["_variable"],
            gold_series=long[column],
        )
    long = _derive_rate(long.drop("_variable"), vintage, manifest)
    if level == "states":
        _record_state_headline(long, vintage, manifest)
    return long


# --- Contract ---------------------------------------------------------------


def _categorical_column(
    name: str, values: tuple[str, ...], description: str, example: str, short: str
) -> dict:
    """Contract dict for one served categorical (enum in served order)."""
    return {
        "name": name,
        "type": "string",
        "nullable": False,
        "validValues": list(values),
        "example": example,
        "short_description": short,
        "description": description,
    }


_NOT_ASKED = (
    "Not applicable on english_only rows: persons 5 years and over who speak "
    "only English at home are not asked the English-ability question (by the "
    "Census definition they are not limited English proficient). Never NULL "
    "on any other row - B16005 publishes no annotation code on any estimate "
    "in vintages 2020-2024."
)


def _ability_columns() -> list[dict]:
    """The four ability counts + margins (subset hierarchy, no component role)."""
    phrases = {
        "num_speak_english_very_well": "'very well'",
        "num_speak_english_well": "'well'",
        "num_speak_english_not_well": "'not well'",
        "num_speak_english_not_at_all": "'not at all'",
    }
    columns = []
    for col, phrase in phrases.items():
        columns += [
            {
                "name": col,
                "type": "int64",
                "unit": "count",
                "null_meaning": _NOT_ASKED,
                "description": (
                    "Persons 5 years and over in the citizenship_status x "
                    "language_group group who speak a language other than "
                    f"English at home and speak English {phrase} (self-"
                    "reported). Published B16005 cell on the native / "
                    "foreign_born x specific-language rows; the exact sum of "
                    "those cells on 'all' rows. On a non-English language row "
                    "the four ability counts partition num_population_5_plus; "
                    "on a language_group 'all' row they cover only people who "
                    "speak another language (they sum to the row's population "
                    "minus its english_only speakers). NULL on english_only "
                    "rows (not asked)."
                ),
            },
            {
                "name": f"{col}_moe",
                "type": "float64",
                "unit": "count",
                "null_meaning": _NOT_ASKED,
                "description": (
                    f"90 percent margin of error for {col} (persons 5 years "
                    "and over): the published margin (cast to float, never "
                    "rounded) on published cells; the Census "
                    "sqrt-sum-of-squares over the published member-cell "
                    "margins under the zero-estimate rule on derived 'all' "
                    "rows (non-integer). Never the headline metric."
                ),
            },
        ]
    return columns


def _key_columns() -> list[dict]:
    """Year + the three geography FKs (census key shape)."""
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
            "example": "13135050440",
            "description": (
                "11-digit census tract GEOID (2020 boundaries). Populated "
                "only on tract-level rows."
            ),
        },
    ]


def _categorical_columns() -> list[dict]:
    """The two served categoricals (enums in served order)."""
    return [
        _categorical_column(
            "citizenship_status",
            CITIZENSHIP_STATUS_VALUES,
            "Nativity of persons 5 years and over - the three-value subset of "
            "the shared citizenship_status vocabulary that B16005 publishes. "
            + " ".join(
                f"{v} - {_nativity.CITIZENSHIP_STATUS_PROSE[v]}"
                for v in CITIZENSHIP_STATUS_VALUES
            )
            + " A hierarchy, not a partition: all = native + foreign_born, so "
            "never sum 'all' with its parts. B16005 does not split the "
            "foreign born by citizenship, so naturalized and noncitizen do not "
            "occur in this topic.",
            "foreign_born",
            "Native vs foreign born (persons 5 and over); 'all' is both.",
        ),
        _categorical_column(
            "language_group",
            LANGUAGE_GROUP_VALUES,
            "Language spoken at home by persons 5 years and over, in the "
            "Census four-group collapse: english_only = speaks only English "
            "at home; spanish; other_indo_european = other Indo-European "
            "languages (e.g. French, German, Russian, Hindi); "
            "asian_pacific_island = Asian and Pacific Island languages (e.g. "
            "Chinese, Vietnamese, Korean, Tagalog); other = all other "
            "languages (e.g. Arabic and African languages). 'all' is the "
            "citizenship group's total and the default pin. A partition of "
            "each citizenship group's persons 5 years and over: all = "
            "english_only + spanish + other_indo_european + "
            "asian_pacific_island + other. English-ability counts, "
            "num_limited_english, and pct_limited_english exist only on the "
            "four non-English groups and their 'all' rollup; english_only "
            "rows carry only num_population_5_plus (not asked).",
            "spanish",
            "Language spoken at home (Census four-group collapse, or English only).",
        ),
    ]


def _rate_columns() -> list[dict]:
    """The key metric and its derived margin."""
    return [
        {
            "name": "pct_limited_english",
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "example": 0.0585,
            "null_meaning": (
                "Not applicable on english_only rows (the ability question is "
                "not asked of people who speak only English at home), or the "
                "group's estimate of persons 5 years and over is 0 in the "
                "geography: no one in the group was sampled there, which is "
                "not proof there are none (and not suppression)."
            ),
            "short_description": (
                "Share of persons 5 and over who speak English less than 'very well'."
            ),
            "description": (
                "Persons 5 years and over who speak English less than 'very "
                "well' (well, not well, or not at all) as a share of all "
                "persons 5 years and over in the citizenship_status x "
                "language_group group (0-1), derived as num_limited_english / "
                "num_population_5_plus - the Census limited-English-"
                "proficiency definition. On language_group 'all' rows the "
                "denominator includes people who speak only English, counted "
                "as not limited (the Census standard all-language rate); on a "
                "non-English language row it is the share of that group's "
                "speakers. NULL on english_only rows and for groups "
                "estimated at 0."
            ),
        },
        {
            "name": "pct_limited_english_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": (
                "No margin derivable: the rate is NULL (english_only row or "
                "empty group); the denominator is a controlled estimate with "
                "no published margin (the (all, all) row in 3-5 counties and "
                "their coterminous school districts per vintage, annotation "
                "-555555555 on "
                "B16005_001M); or the derived margin exceeded 1.0 (degenerate "
                "small-sample cell; a 0 or 100 percent rate's model margin "
                "exceeds 1.0 only on a group of 12 people or fewer)."
            ),
            "description": (
                "90 percent margin of error for pct_limited_english, derived "
                "from the count margins with the Census ratio formula: the "
                "subtraction form, with the Census addition-form fallback "
                "whenever the radicand is not positive, so a served margin is "
                "always greater than zero; a result above 1.0 is set to NULL "
                "as known-bad. "
                "A rate of exactly 0 or 1 (0 or 100 percent) instead takes the "
                "Census's own model margin for such estimates, 1.645 * sqrt(R * (1 - "
                "R) * AW / N) with R = min(2.3 * AW / N, 0.5), N the denominator and "
                "AW Georgia's average survey weight for the vintage (18 in 2020, 19 "
                "in 2021-2024): the ratio formula would give a 0 percent rate only "
                "the zero count's margin over N, about half the width the Census "
                "publishes. Never the headline metric."
            ),
        },
    ]


def _component_columns() -> list[dict]:
    """The rate's numerator + denominator counts and margins."""
    return [
        {
            "name": "num_limited_english",
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "example": 602706,
            "null_meaning": _NOT_ASKED,
            "description": (
                "Persons 5 years and over in the citizenship_status x "
                "language_group group who speak a language other than English "
                "at home and speak English less than 'very well' - "
                "num_speak_english_well + num_speak_english_not_well + "
                "num_speak_english_not_at_all, the rate's numerator. Always "
                "an exact sum of published B16005 cells (three on a published "
                "native / foreign_born x language row; up to 24 on the (all, "
                "all) row). Published zeros are real."
            ),
        },
        {
            "name": "num_limited_english_moe",
            "type": "float64",
            "unit": "count",
            "null_meaning": _NOT_ASKED,
            "description": (
                "90 percent margin of error for num_limited_english (persons "
                "5 years and over): the Census sqrt-sum-of-squares over the "
                "published member-cell margins, in one step, under the "
                "zero-estimate rule (of the member cells whose estimate is 0 "
                "only the largest margin enters; non-integer). Never the "
                "headline metric."
            ),
        },
        {
            "name": "num_population_5_plus",
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 10304177,
            "null_meaning": (
                "Never NULL in vintages 2020-2024 (B16005 publishes no "
                "annotation code on any estimate); NULL would mean a member "
                "cell carried one."
            ),
            "description": (
                "Persons 5 years and over in the citizenship_status x "
                "language_group group - the rate's denominator. The published "
                "B16005 cell on the (all, all) total (001), the native / "
                "foreign_born subtotals (002 / 024), and every native / "
                "foreign_born x language row; on citizenship_status 'all' "
                "rows with a specific language group, the exact sum of the "
                "native and foreign-born cells (derived)."
            ),
        },
        {
            "name": "num_population_5_plus_moe",
            "type": "float64",
            "unit": "count",
            "null_meaning": (
                "Controlled estimate: the Census fixed the total to official "
                "population estimates and publishes no sampling error for it "
                "(annotation -555555555 on B16005_001M) - only on the (all, "
                "all) row, in 3-5 counties and their coterminous school "
                "districts per vintage."
            ),
            "description": (
                "90 percent margin of error for num_population_5_plus "
                "(persons 5 years and over): the published margin (cast to "
                "float, never rounded) on published cells; on "
                "citizenship_status 'all' rows with a specific language group "
                "the Census sqrt-sum-of-squares over the native and "
                "foreign-born cell margins under the zero-estimate rule "
                "(non-integer). Never the headline metric."
            ),
        },
    ]


def _contract_columns() -> list[dict]:
    """The in-code schema declaration, in STANDARD_COLUMNS order (no detail_level)."""
    return (
        _key_columns()
        + _categorical_columns()
        + _rate_columns()
        + _component_columns()
        + _ability_columns()
    )


# --- Pipeline ---------------------------------------------------------------


def _record_design_notes(manifest: TransformManifest, skipped: int) -> None:
    """Attach the skipped-family count and the full row design for the review.

    The categorical maps key each row by its denominator cells only; this
    note gives every served column's published member cells per row, so the
    review can verify the one-step sums without re-deriving the design.
    """
    manifest.add_note(
        "bronze_files_not_transformed",
        {
            "count": skipped,
            "family": "C16002 (acs5_*_b1.json; household language by household "
            "limited English speaking status; universe households, no "
            "nativity axis) - collected, not transformed (Shane, 2026-09-23)",
        },
    )
    manifest.add_note(
        "row_design",
        {
            "rows_per_geography": ROWS_PER_GEOGRAPHY,
            "published_population_rows": PUBLISHED_POPULATION_ROWS,
            "rows": {
                f"{cs}/{lg}": {
                    "population": list(d.population),
                    "limited": list(d.limited) if d.limited else None,
                    "abilities": (
                        {c: list(v) for c, v in d.abilities.items()}
                        if d.abilities
                        else None
                    ),
                }
                for (cs, lg), d in ROW_DESIGN.items()
            },
        },
    )


def _emit_contract() -> None:
    """Emit the ODCS contract from the in-code declaration (section 12a)."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Ability to speak English among persons 5 years and over, by "
            "nativity and language spoken at home, from the American "
            "Community Survey 5-year estimates (detailed table B16005, "
            "Nativity by Language Spoken at Home by Ability to Speak English "
            "for the Population 5 Years and Over), for Georgia at state, "
            "county, school district, and census tract geography, vintages "
            "2020-2024: the share of native-born and foreign-born persons 5 "
            "years and over who speak English less than 'very well', by "
            "language group (English only, Spanish, other Indo-European, "
            "Asian and Pacific Island, other), with the four English-ability "
            "counts and 90 percent margins of error."
        ),
        title="English Ability by Nativity (ACS)",
        summary=(
            "How many native-born and foreign-born people 5 and older speak "
            "English less than 'very well', by language spoken at home - ACS "
            "5-year estimates down to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B16005?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # ACS publishes no suppression; the one sentinel is a controlled
        # estimate's margin, and zeros are real estimates.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "limited english",
                "limited english proficiency",
                "immigrants who speak english",
                "people who speak spanish",
                "language spoken at home",
                "home language",
                "non-english speakers",
                "LEP",
                "english fluency",
                "spanish speakers",
            ],
            "es": [
                "inglés limitado",
                "dominio del inglés",
                "nivel de inglés",
                "hablan español",
                "hablantes de español",
                "idioma en casa",
                "no hablan inglés",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    _record_design_notes(manifest, check_bronze_inventory())

    # Pinned vintage x level loop (not a glob): the unit of work is the
    # batch-2 + batch-3 pair; the C16002 batch-1 files are never touched.
    frames: list[pl.DataFrame] = []
    for vintage in _acs.VINTAGES:
        for level in LEVELS:
            logger.info(f"Processing B16005 {level} {vintage}")
            frames.append(transform_group(vintage, level, manifest))

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (a pinned pull yields exactly one row per key and the
    # guard above proves it); the explicit sort_col keeps the decision recorded.
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="num_population_5_plus"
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
    _emit_contract()

    # ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info("english_ability_by_nativity transform complete")


if __name__ == "__main__":
    main()
