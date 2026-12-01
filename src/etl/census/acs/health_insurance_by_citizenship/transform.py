"""Transform ACS B27020 bronze into the health_insurance_by_citizenship gold fact table.

One row per year x geography x citizenship_status with the derived
`uninsured_rate` (key metric: no-coverage / civilian noninstitutionalized
group total), its derived MOE, the numerator/denominator counts, and three
same-event coverage counts (insured, private, public), each with a 90%% MOE,
at four detail levels: state / county / district / tract. Single era:
pinned-variable API pull, identical cell ids in every vintage (2020-2024,
decision D9; only the label spelling drifts: 2020-2022 "Native Born" /
"Foreign Born", 2023-2024 "Native" / "Foreign-born"), so no column-based era
detection applies - schema drift hard-fails via
``require_columns`` instead. Measure-family verdict (structure doc): SINGLE
TOPIC - one event (a person's health insurance coverage status at interview),
one rate; the uninsured count and group total are its numerator and
denominator, the insured count its complement (insured + uninsured = the
group, an exact partition), private and public coverage overlapping subsets
of the insured (criterion 3), and every MOE a same-event uncertainty variant.

The citizenship axis and the published-vs-derived split (the design decision
this module owns)
------------------------------------------------------------------------

B27020 is a tree: total (001) -> native (002) + foreign-born (007), and
foreign-born -> naturalized (008) + noncitizen (013). Coverage cells
(insured / private / public / uninsured) are published ONLY under the three
leaves: native (003-006), naturalized (009-012), noncitizen (014-017). The
tree is served on the shared five-value ``citizenship_status`` vocabulary
from ``_nativity.py`` (never edited here; its ``naturalized`` wins over the
structure doc's ``naturalized_citizen`` proposal for cross-topic
consistency) as a HIERARCHY, never a partition: all = native + foreign_born
and foreign_born = naturalized + noncitizen. Both identities are authored as
exact-sum quality checks on all five counts; summing the five values
double-counts.

- ``num_insurance_universe`` is the PUBLISHED group total on every row
  (001 / 002 / 007 / 008 / 013) with its PUBLISHED margin (Int64 - no
  universe margin is derived; the total is not a controlled estimate, so
  001M is a real margin).
- The four coverage counts on the three leaf rows are the published cells
  with their published margins.
- The four coverage counts on the ``all`` and ``foreign_born`` rows are
  DERIVED: the NULL-propagating sum of the leaf cells (all = native +
  naturalized + noncitizen; foreign_born = naturalized + noncitizen) with the
  Census sqrt-sum-of-squares margin under the zero-estimate rule
  (``_acs.moe_sum(..., estimates=...)``) - non-integer, so every coverage
  margin column is Float64. Deriving them is exact, not an approximation, on
  the estimates: the source publishes 002 + 007 = 001, 008 + 013 = 007,
  003 + 006 = 002, 009 + 012 = 008, and 014 + 017 = 013 on every row of all 20
  files (re-verified 2026-09-23 before authoring the checks), so derived
  insured + derived uninsured reproduces the published total exactly
  (``insured_plus_uninsured_equals_universe``).

Private and public coverage OVERLAP (a person can hold both, e.g. employer
insurance plus Medicare): they are served as two overlapping subset counts of
the insured, never summed, never differenced into "private only", and no
``private + public = insured`` check exists. What IS authored is the bound
that the overlap implies and bronze honors on every row: max(private, public)
<= insured <= private + public (every insured person holds at least one of the
two types; the sum exceeds insured by the people holding both).

``uninsured_rate_moe`` uses the Census ratio formula (``_acs.moe_ratio``,
addition-form fallback whenever the radicand is not positive so a zero
radicand never serves a 0.0 margin); a rate of exactly 0 or 1 takes the
Census 0%/100% model margin instead (``avg_weight=`` the vintage's pinned
``ACS5_AVERAGE_PERSON_WEIGHT_GA``; the civilian noninstitutionalized
population is a person universe); a computed MOE > 1 is NULLed as
known-bad (§4b, recorded via ``manifest.record_masked``). The rate co-null
rule is enforced in both directions
(``uninsured_rate_null_without_valid_components`` +
``uninsured_rate_present_with_valid_components``), a margin never outlives
its rate (``uninsured_rate_moe_null_when_rate_null``), a served margin is
always > 0 (``uninsured_rate_moe_positive_when_present``), and every served
or masked margin is recomputed from the served components
(``uninsured_rate_moe_reconciles_with_components``).

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- Thirty-four value variables fit one API request, so each (vintage, level)
  is exactly one bronze file; a second batch file for the same group
  hard-fails rather than being silently ignored.
- Metric casts use ``strict=True`` deliberately (verified all-numeric source;
  a non-numeric cell is schema drift, not suppression).
- No ACS annotation sentinel appears in the source (structure doc: full
  sentinel-family scan, 0 hits), so no count is masked in 2020-2024; the
  ``_acs.null_sentinels`` gate still runs on the RAW cells before any sum so
  a future vintage's sentinel is NULLed and recorded rather than leaking into
  a derived count. A NULL count margin beside a present estimate would be a
  controlled estimate, never suppression.
- Published zeros are real (``zero_is_real=True``): small foreign-born cells
  are legitimately 0 with a positive margin, and a zero group total yields a
  NULL rate (no denominator). A zero estimate means no one in the group was
  sampled there - not proof there are none.
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).
- Dedup tie-break is moot: one file per (vintage, level) yields exactly one
  row per key (the collision guard proves it); ``sort_col`` is explicit only
  to keep the decision documented.

Usage:
    uv run python -m src.etl.census.acs.health_insurance_by_citizenship.transform
"""

from __future__ import annotations

import logging
import operator
import re
from functools import reduce
from pathlib import Path
from typing import NamedTuple

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.health_insurance_by_citizenship.download import (
    B27020_CELLS,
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

TOPIC = "health_insurance_by_citizenship"
BRONZE_DIR = Path("data/bronze/census/acs/health_insurance_by_citizenship")
GOLD_DIR = Path("data/gold/census/health_insurance_by_citizenship")

FILE_RE = re.compile(
    r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    "uninsured_rate",
    "uninsured_rate_moe",
    "num_uninsured",
    "num_uninsured_moe",
    "num_insurance_universe",
    "num_insurance_universe_moe",
    "num_insured",
    "num_insured_moe",
    "num_private_coverage",
    "num_private_coverage_moe",
    "num_public_coverage",
    "num_public_coverage_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "citizenship_status": pl.Utf8,
    "uninsured_rate": pl.Float64,
    "uninsured_rate_moe": pl.Float64,
    "num_uninsured": pl.Int64,
    # Float64 on the four coverage margins: the 'all' and 'foreign_born' rows
    # derive them as a square root (moe_sum); published leaf margins are cast.
    "num_uninsured_moe": pl.Float64,
    "num_insurance_universe": pl.Int64,
    # Int64: every row's universe margin is a published integer (the group
    # totals 001/002/007/008/013 are all published; none is derived).
    "num_insurance_universe_moe": pl.Int64,
    "num_insured": pl.Int64,
    "num_insured_moe": pl.Float64,
    "num_private_coverage": pl.Int64,
    "num_private_coverage_moe": pl.Float64,
    "num_public_coverage": pl.Int64,
    "num_public_coverage_moe": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [c for c in STANDARD_COLUMNS[5:] if c != "detail_level"]
COUNT_COLUMNS = [
    "num_insurance_universe",
    "num_uninsured",
    "num_insured",
    "num_private_coverage",
    "num_public_coverage",
]
CATEGORICAL_COLUMNS = ["citizenship_status"]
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


class LeafCells(NamedTuple):
    """One citizenship leaf's published B27020 cells (ids without the E/M suffix)."""

    total: str  # the group total (civilian noninstitutionalized)
    insured: str  # with health insurance coverage
    private: str  # with private health insurance (overlaps public)
    public: str  # with public coverage (overlaps private)
    uninsured: str  # no health insurance coverage


# The three leaves under which B27020 publishes coverage cells.
LEAF_CELLS: dict[str, LeafCells] = {
    "native": LeafCells(
        "B27020_002", "B27020_003", "B27020_004", "B27020_005", "B27020_006"
    ),
    "naturalized": LeafCells(
        "B27020_008", "B27020_009", "B27020_010", "B27020_011", "B27020_012"
    ),
    "noncitizen": LeafCells(
        "B27020_013", "B27020_014", "B27020_015", "B27020_016", "B27020_017"
    ),
}


class RowDesign(NamedTuple):
    """How one served citizenship_status row is built from the source."""

    total: str  # the PUBLISHED group-total cell -> num_insurance_universe
    leaves: tuple[str, ...]  # leaves whose coverage cells compose the row


# citizenship_status -> source design, in the shared vocabulary's order. The
# universe is always published; the coverage counts are published for the
# three single-leaf rows and derived (leaf sums) for 'all' and 'foreign_born'.
ROW_DESIGN: dict[str, RowDesign] = {
    "all": RowDesign("B27020_001", ("native", "naturalized", "noncitizen")),
    "native": RowDesign("B27020_002", ("native",)),
    "foreign_born": RowDesign("B27020_007", ("naturalized", "noncitizen")),
    "naturalized": RowDesign("B27020_008", ("naturalized",)),
    "noncitizen": RowDesign("B27020_013", ("noncitizen",)),
}

# Gold coverage-count column -> the LeafCells field it draws from.
COVERAGE_FIELDS: dict[str, str] = {
    "num_uninsured": "uninsured",
    "num_insured": "insured",
    "num_private_coverage": "private",
    "num_public_coverage": "public",
}

# The design must serve exactly the shared vocabulary, keep single-leaf rows
# on their own published total, and consume every pinned cell - a typo here
# would otherwise surface far from its cause (an enum or FK failure).
assert tuple(ROW_DESIGN) == _nativity.CITIZENSHIP_STATUS_VALUES
for _status, _design in ROW_DESIGN.items():
    if len(_design.leaves) == 1:
        assert LEAF_CELLS[_design.leaves[0]].total == _design.total, _status


def _row_cells(design: RowDesign) -> list[str]:
    """Every source cell one served row draws from, in table order."""
    cells = {design.total}
    for leaf in design.leaves:
        cells.update(getattr(LEAF_CELLS[leaf], f) for f in COVERAGE_FIELDS.values())
    return sorted(cells)


_CELLS_USED = {c for design in ROW_DESIGN.values() for c in _row_cells(design)}
assert _CELLS_USED == set(B27020_CELLS), "row design != pinned cells"

# Manifest key per served row: its source cells joined in table order
# ("B27020_002+B27020_003+..."), so the review sees exactly which cells
# (published or summed) landed on each citizenship_status row.
VARIABLE_KEYS = {
    status: "+".join(_row_cells(design)) for status, design in ROW_DESIGN.items()
}
assert len(set(VARIABLE_KEYS.values())) == len(ROW_DESIGN), "manifest keys collide"
CITIZENSHIP_BY_CELLS = {key: status for status, key in VARIABLE_KEYS.items()}

# --- Contract quality checks (§15b) -----------------------------------------

_GEO = "year, county_fips, district_code, tract_geoid"
_STATE_ROW = "county_fips IS NULL AND district_code IS NULL AND tract_geoid IS NULL"


def _hierarchy_check(name: str, description: str, total: str, parts: list[str]) -> dict:
    """Pivot-style exact-sum check on ALL FIVE counts for one hierarchy level.

    ``total = sum(parts)`` per year x geography on every count column; one
    scan with conditional aggregation (never a self-join). NULL-guarded, no
    tolerance: the universes are a published exact partition and the derived
    coverage counts are exact integer sums of the leaf cells.
    """
    statuses = [total, *parts]
    pivots, violations = [], []
    for m, metric in enumerate(COUNT_COLUMNS):
        aliases = [f"c{m}_{i}" for i in range(len(statuses))]
        pivots += [
            f"MAX(CASE WHEN citizenship_status = '{s}' THEN {metric} END) AS {a}"
            for s, a in zip(statuses, aliases)
        ]
        guard = " AND ".join(f"{a} IS NOT NULL" for a in aliases)
        violations.append(f"({guard} AND {aliases[0]} <> {' + '.join(aliases[1:])})")
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GEO}, {', '.join(pivots)}"
            f" FROM {{object}} GROUP BY {_GEO}) WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


def _derived_margin_check(status: str, description: str) -> dict:
    """Pivot-style recomputation of one derived row's four coverage margins.

    For a multi-leaf row ('all' or 'foreign_born'), each coverage-count
    margin is recomputed from the served leaf rows under the same Census
    zero-estimate rule as ``_acs.moe_sum``: every leaf with a non-zero
    estimate enters the quadrature sum, but of the zero-estimate leaves only
    the LARGEST margin does. One scan with conditional aggregation (never a
    self-join). With every leaf estimate and margin present, the served
    derived margin must be present and match within 1e-6; with any leaf
    margin NULL it must be NULL (``moe_sum`` never silently understates).
    Mirrors the shared helper: if ``_acs.moe_sum``'s zero-cell rule changes,
    re-author this check in the same change.
    """
    leaves = ROW_DESIGN[status].leaves
    pivots, violations = [], []
    for m, metric in enumerate(COVERAGE_FIELDS):
        derived = f"d{m}"
        pivots.append(
            f"MAX(CASE WHEN citizenship_status = '{status}'"
            f" THEN {metric}_moe END) AS {derived}"
        )
        estimates = [f"e{m}_{i}" for i in range(len(leaves))]
        margins = [f"m{m}_{i}" for i in range(len(leaves))]
        for leaf, est, moe in zip(leaves, estimates, margins):
            pivots += [
                f"MAX(CASE WHEN citizenship_status = '{leaf}'"
                f" THEN {metric} END) AS {est}",
                f"MAX(CASE WHEN citizenship_status = '{leaf}'"
                f" THEN {metric}_moe END) AS {moe}",
            ]
        present = " AND ".join(f"{a} IS NOT NULL" for a in [*estimates, *margins])
        any_null_margin = " OR ".join(f"{moe} IS NULL" for moe in margins)
        nonzero_sq = " + ".join(
            f"CASE WHEN {est} = 0 THEN 0 ELSE POWER({moe}, 2) END"
            for est, moe in zip(estimates, margins)
        )
        largest_zero = ", ".join(
            f"CASE WHEN {est} = 0 THEN {moe} ELSE 0 END"
            for est, moe in zip(estimates, margins)
        )
        expected = f"SQRT({nonzero_sq} + POWER(GREATEST({largest_zero}), 2))"
        violations += [
            f"({present} AND ({derived} IS NULL"
            f" OR ABS({derived} - {expected}) > 0.000001))",
            f"(({any_null_margin}) AND {derived} IS NOT NULL)",
        ]
    return {
        "name": f"{status}_coverage_moe_reconciles_with_leaves",
        "description": description,
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GEO}, {', '.join(pivots)}"
            f" FROM {{object}} GROUP BY {_GEO}) WHERE {' OR '.join(violations)}"
        ),
        "mustBe": 0,
    }


def _state_and_sum_columns(fk: str) -> str:
    """Per-count state value, FK-level sum, and NULL-member count (SQL list)."""
    cols = []
    for m, metric in enumerate(COUNT_COLUMNS):
        cols += [
            f"MAX(CASE WHEN {_STATE_ROW} THEN {metric} END) AS state_{m}",
            f"SUM(CASE WHEN {fk} IS NOT NULL THEN {metric} END) AS sum_{m}",
        ]
    nulls = " OR ".join(f"{metric} IS NULL" for metric in COUNT_COLUMNS)
    cols.append(
        f"COUNT(CASE WHEN {fk} IS NOT NULL AND ({nulls}) THEN 1 END) AS null_parts"
    )
    return ", ".join(cols)


def _all_present(n: int) -> str:
    return " AND ".join(
        f"state_{m} IS NOT NULL AND sum_{m} IS NOT NULL" for m in range(n)
    )


def _geography_sum_check(name: str, description: str, fk: str) -> dict:
    """County/tract rows sum EXACTLY to the state row on all five counts."""
    n = len(COUNT_COLUMNS)
    mismatch = " OR ".join(f"sum_{m} <> state_{m}" for m in range(n))
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, citizenship_status, "
            f"{_state_and_sum_columns(fk)} FROM {{object}}"
            " GROUP BY year, citizenship_status)"
            f" WHERE null_parts = 0 AND {_all_present(n)} AND ({mismatch})"
        ),
        "mustBe": 0,
    }


def _district_nesting_check() -> dict:
    """District rows sum to AT MOST the state, within the dropped SDUs' gap."""
    n = len(COUNT_COLUMNS)
    over = " OR ".join(f"sum_{m} > state_{m}" for m in range(n))
    gap = " OR ".join(f"(state_{m} - sum_{m}) > total_gap" for m in range(n))
    return {
        "name": "district_rows_nest_within_state",
        "description": (
            "Geographic nesting at district grain: for every year x "
            "citizenship_status the 180 served district rows' counts (all "
            "five) each sum to AT MOST the state row. District rows are not "
            "exactly additive on purpose - the two Census-only SDUs (Fort "
            "Stewart 00003, Remainder of Georgia 99999) are dropped, and "
            "their residents are the whole gap. Three bounds, NULL-guarded: "
            "(1) no district sum exceeds the state (a mis-joined SDU map - a "
            "charter or second code receiving a host SDU's estimates, or a "
            "duplicated SDU row); (2) the 'all' universe gap is under 1 "
            "percent of the state (about 0.14 percent in 2020-2024; more "
            "means a standard district was silently dropped - the SDU drop "
            "cap tolerates up to 5); (3) every other row's gap on any count "
            "is at most that 'all' universe gap, the exact bound on what the "
            "dropped SDUs can hold."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT *,"
            " MAX(CASE WHEN citizenship_status = 'all' THEN state_0 - sum_0 END)"
            " OVER (PARTITION BY year) AS total_gap,"
            " MAX(CASE WHEN citizenship_status = 'all' THEN state_0 END)"
            " OVER (PARTITION BY year) AS total_state"
            " FROM (SELECT year, citizenship_status, "
            f"{_state_and_sum_columns('district_code')} FROM {{object}}"
            " GROUP BY year, citizenship_status))"
            f" WHERE null_parts = 0 AND {_all_present(n)}"
            " AND total_gap IS NOT NULL AND total_state IS NOT NULL"
            f" AND ({over} OR total_gap > 0.01 * total_state OR {gap})"
        ),
        "mustBe": 0,
    }


_RATEABLE = (
    "num_insurance_universe IS NOT NULL AND num_insurance_universe > 0 "
    "AND num_uninsured IS NOT NULL"
)

QUALITY_CHECKS = [
    _hierarchy_check(
        "all_equals_native_plus_foreign_born",
        "citizenship_status is a hierarchy, not a partition: the 'all' row "
        "equals native + foreign_born exactly per year x geography on every "
        "count (num_insurance_universe: the published B27020 cells 002 + 007 "
        "= 001; num_uninsured / num_insured / num_private_coverage / "
        "num_public_coverage: the 'all' and 'foreign_born' coverage counts "
        "are derived leaf sums, so this also verifies the derivation). "
        "NULL-guarded, no tolerance.",
        "all",
        ["native", "foreign_born"],
    ),
    _hierarchy_check(
        "foreign_born_equals_naturalized_plus_noncitizen",
        "The second hierarchy level: the foreign_born row equals naturalized "
        "+ noncitizen exactly per year x geography on every count "
        "(num_insurance_universe: published 008 + 013 = 007; the four "
        "coverage counts: foreign_born is derived as the naturalized + "
        "noncitizen leaf sums). NULL-guarded, no tolerance.",
        "foreign_born",
        ["naturalized", "noncitizen"],
    ),
    _derived_margin_check(
        "foreign_born",
        "The derived foreign_born coverage margins (num_uninsured_moe, "
        "num_insured_moe, num_private_coverage_moe, num_public_coverage_moe) "
        "equal the Census sum-of-estimates margin recomputed from the "
        "naturalized + noncitizen rows under the zero-estimate rule "
        "(_acs.moe_sum: non-zero leaves enter the quadrature sum; of the "
        "zero-estimate leaves only the largest margin does). Tolerance 1e-6; "
        "a NULL leaf margin must NULL the derived margin. Anchors "
        "uninsured_rate_moe_reconciles_with_components, which consumes the "
        "derived num_uninsured_moe. Private and public are checked "
        "separately - they are never summed with each other.",
    ),
    _derived_margin_check(
        "all",
        "The derived 'all' coverage margins (num_uninsured_moe, "
        "num_insured_moe, num_private_coverage_moe, num_public_coverage_moe) "
        "equal the Census sum-of-estimates margin recomputed from the three "
        "leaf rows native + naturalized + noncitizen (B27020 publishes no "
        "'all' coverage cell) under the zero-estimate rule (_acs.moe_sum: "
        "non-zero leaves enter the quadrature sum; of the zero-estimate "
        "leaves only the largest margin does). Tolerance 1e-6; a NULL leaf "
        "margin must NULL the derived margin. Private and public are checked "
        "separately - they are never summed with each other.",
    ),
    {
        "name": "insured_plus_uninsured_equals_universe",
        "description": (
            "Coverage status partitions each citizenship group: num_insured "
            "+ num_uninsured equals num_insurance_universe exactly on every "
            "row (published 003 + 006 = 002, 009 + 012 = 008, 014 + 017 = "
            "013; on the 'all' and 'foreign_born' rows the derived leaf sums "
            "reproduce the published totals 001 and 007). NULL-guarded, no "
            "tolerance."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_insured IS NOT NULL"
            " AND num_uninsured IS NOT NULL AND num_insurance_universe IS NOT NULL"
            " AND num_insured + num_uninsured <> num_insurance_universe"
        ),
        "mustBe": 0,
    },
    {
        "name": "private_and_public_within_insured",
        "description": (
            "Subset bound: num_private_coverage and num_public_coverage each "
            "count people WITH coverage, so neither exceeds num_insured "
            "(NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_insured IS NOT NULL"
            " AND ((num_private_coverage IS NOT NULL"
            "       AND num_private_coverage > num_insured)"
            "   OR (num_public_coverage IS NOT NULL"
            "       AND num_public_coverage > num_insured))"
        ),
        "mustBe": 0,
    },
    {
        "name": "insured_covered_by_private_or_public",
        "description": (
            "The overlap bound, NOT a partition: every insured person holds "
            "private or public coverage (or both), so num_insured never "
            "exceeds num_private_coverage + num_public_coverage; the sum "
            "exceeds num_insured by the people holding both types, so it is "
            "an upper bound only - never an insured count, and never "
            "differenced into a 'private only' count. Holds on every row of "
            "all 20 bronze files (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_insured IS NOT NULL"
            " AND num_private_coverage IS NOT NULL"
            " AND num_public_coverage IS NOT NULL"
            " AND num_insured > num_private_coverage + num_public_coverage"
        ),
        "mustBe": 0,
    },
    {
        "name": "five_rows_per_geography",
        "description": (
            "Shape the hierarchy checks assume: every year x geography "
            "carries exactly five rows (one per citizenship_status) and "
            "exactly one 'all' row with a non-NULL universe, so a missing or "
            "masked group surfaces as a failure instead of a silently "
            "skipped hierarchy check."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GEO}, COUNT(*) AS n,"
            " COUNT(DISTINCT citizenship_status) AS n_status,"
            " COUNT(CASE WHEN citizenship_status = 'all'"
            "       AND num_insurance_universe IS NOT NULL THEN 1 END) AS n_total"
            f" FROM {{object}} GROUP BY {_GEO})"
            " WHERE n <> 5 OR n_status <> 5 OR n_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "uninsured_rate_reconciles_with_components",
        "description": (
            "uninsured_rate equals num_uninsured / num_insurance_universe "
            "(tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE uninsured_rate IS NOT NULL"
            f" AND {_RATEABLE} AND ABS(uninsured_rate"
            " - CAST(num_uninsured AS DOUBLE) / num_insurance_universe)"
            " > 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "uninsured_rate_null_without_valid_components",
        "description": (
            "Co-null rule: a rate never exists without valid components - "
            "uninsured_rate is NULL wherever the universe is zero/NULL or the "
            "uninsured count is NULL (the transform's nulling rule, made "
            "enforceable at rest)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE (num_insurance_universe IS NULL"
            " OR num_insurance_universe = 0 OR num_uninsured IS NULL)"
            " AND uninsured_rate IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "uninsured_rate_present_with_valid_components",
        "description": (
            "Completeness direction of the co-null rule, which together with "
            "uninsured_rate_null_without_valid_components makes it a "
            "biconditional: uninsured_rate is NULL if and only if the "
            "universe is zero/NULL or the uninsured count is NULL. A row "
            "with a positive universe and a present uninsured count always "
            "carries a rate, so a regression that silently NULLs the key "
            "metric on valid rows fails here."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_RATEABLE}"
            " AND uninsured_rate IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "uninsured_rate_moe_null_when_rate_null",
        "description": (
            "A margin never exists without its rate: uninsured_rate_moe is "
            "NULL wherever uninsured_rate is NULL (empty universe). The "
            "converse is not an invariant - a served rate carries a NULL "
            "margin when the derived margin exceeded 1.0 (the known-bad "
            "mask; see uninsured_rate_moe_reconciles_with_components)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE uninsured_rate IS NULL AND uninsured_rate_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "uninsured_rate_moe_reconciles_with_components",
        "description": (
            "uninsured_rate_moe equals the Census ratio formula recomputed "
            "from the served components (_acs.moe_ratio): with p = "
            "num_uninsured / num_insurance_universe, a rate of exactly 0 or "
            "1 (uninsured = 0 or uninsured = universe) takes the Census "
            "0%/100% model 1.645 * sqrt(R * (1 - R) * AW / universe) with R "
            "= min(2.3 * AW / universe, 0.5) and AW the vintage's pinned "
            "Georgia average weight (a CASE on year); otherwise the addition "
            "form sqrt(MOE_uninsured^2 + p^2 * MOE_universe^2) / universe "
            "when the exact-product test MOE_uninsured * universe <= "
            "uninsured * MOE_universe holds (radicand not positive), else the "
            "subtraction form. A served margin must match within 1e-9; a "
            "NULL margin on a rateable row is allowed only where the "
            "recomputed value exceeds 1.0 (the known-bad mask). Rows with an "
            "empty universe or a NULL component are out of scope (covered by "
            "the co-null checks). Mirrors the shared helper: if "
            "_acs.moe_ratio's branch rule changes, re-author this check in "
            "the same change."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT uninsured_rate_moe,"
            " CASE WHEN num_uninsured = 0"
            "           OR num_uninsured = num_insurance_universe"
            f"  THEN {_acs.moe_boundary_proportion_sql('num_insurance_universe')}"
            "   WHEN num_uninsured_moe * num_insurance_universe"
            "           <= CAST(num_uninsured AS DOUBLE)"
            "              * num_insurance_universe_moe"
            "   THEN SQRT(POWER(num_uninsured_moe, 2)"
            "     + POWER(CAST(num_uninsured AS DOUBLE)"
            "             / num_insurance_universe, 2)"
            "     * POWER(CAST(num_insurance_universe_moe AS DOUBLE), 2))"
            "     / num_insurance_universe"
            "   ELSE SQRT(GREATEST(POWER(num_uninsured_moe, 2)"
            "     - POWER(CAST(num_uninsured AS DOUBLE)"
            "             / num_insurance_universe, 2)"
            "     * POWER(CAST(num_insurance_universe_moe AS DOUBLE), 2), 0))"
            "     / num_insurance_universe"
            " END AS expected_moe"
            f" FROM {{object}} WHERE {_RATEABLE}"
            " AND num_uninsured_moe IS NOT NULL"
            " AND num_insurance_universe_moe IS NOT NULL)"
            " WHERE (uninsured_rate_moe IS NOT NULL"
            "        AND ABS(uninsured_rate_moe - expected_moe) > 0.000000001)"
            "    OR (uninsured_rate_moe IS NULL AND expected_moe <= 0.999999999)"
        ),
        "mustBe": 0,
    },
    {
        "name": "uninsured_rate_moe_positive_when_present",
        "description": (
            "A served uninsured_rate_moe is strictly positive. The Census "
            "ratio formula's subtraction form returns exactly 0 when the "
            "numerator equals the denominator with equal margins (a zero "
            "radicand - e.g. a tiny all-uninsured tract cell), which would "
            "assert zero sampling uncertainty; the transform serves the "
            "Census's own 0%/100% model margin for every rate of exactly 0 "
            "or 1 instead, applies the addition-form fallback to any other "
            "non-positive radicand (and NULLs results above 1.0), so no "
            "margin at rest may be zero or negative."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE uninsured_rate_moe IS NOT NULL AND uninsured_rate_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "count_moe_present_for_every_estimate",
        "description": (
            "Co-null rule: B27020 carries no annotation sentinel in vintages "
            "2020-2024 (no controlled or suppressed cells; even the total's "
            "margin is published), so every served count has a margin - "
            "published on the leaf rows and for every universe, derived "
            "(NULL-propagating) for the 'all' / 'foreign_born' coverage "
            "counts. A NULL count margin beside a present estimate means a "
            "new sentinel in a future vintage (a controlled estimate) and "
            "must be looked at, not passed."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            + " OR ".join(
                f"({c} IS NOT NULL AND {c}_moe IS NULL)" for c in COUNT_COLUMNS
            )
        ),
        "mustBe": 0,
    },
    _geography_sum_check(
        "county_rows_sum_to_state",
        "Geographic additivity: for every year x citizenship_status the 159 "
        "county rows' five counts each sum exactly to the state row - ACS "
        "counts at nested geographies of one vintage come from the same "
        "weighted microdata (verified on all five vintages). A dropped or "
        "duplicated county or a mis-assembled FIPS breaks this. District "
        "rows are excluded on purpose (two Census-only SDUs are dropped; see "
        "district_rows_nest_within_state). NULL-guarded.",
        "county_fips",
    ),
    _geography_sum_check(
        "tract_rows_sum_to_state",
        "Geographic additivity at tract grain: for every year x "
        "citizenship_status the 2,796 tract rows' five counts each sum "
        "exactly to the state row (the 2020-vintage tracts tile the state). A "
        "dropped or duplicated tract or a mis-assembled GEOID breaks this "
        "(NULL-guarded).",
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
# 500-char sentence-truncated prefix, so the analytically dangerous facts -
# the hierarchy, the private/public overlap, the universe - must lead.
LIMITATIONS = _acs.compose_limitations(
    "citizenship_status is a hierarchy, not a partition: all = native + "
    "foreign_born and foreign_born = naturalized + noncitizen, so never sum "
    "across it. Private and public coverage overlap (a person can hold both), "
    "so never add num_private_coverage and num_public_coverage or derive a "
    "'private only' count; only insured + uninsured partition a group. "
    "Universe: the civilian noninstitutionalized population, excluding "
    "active-duty military and institutional group quarters. The private + "
    "public sum double-counts people holding both (e.g. employer insurance plus "
    "Medicare) and so is at least, and almost always more than, "
    "num_insured. The 'all' universe is smaller than the total population "
    "(10,746,448 vs 10,940,407 in population_by_race for 2024) because "
    "prisons, nursing homes, and military personnel are outside it; the gap "
    "is material in counties with large institutional or military "
    "populations. Coverage is measured at the time of the "
    "interview, not over the year; people whose only coverage is the Indian "
    "Health Service count as uninsured. The source publishes coverage cells "
    "only for native, naturalized, and noncitizen residents: the 'all' and "
    "'foreign_born' rows' uninsured, insured, private, and public counts are "
    "derived as exact sums of those cells, with margins from the Census "
    "sqrt-sum-of-squares approximation under the zero-estimate rule "
    "(non-integer, served as floats), while num_insurance_universe on every "
    "row is the published group total with its published margin. "
    "uninsured_rate_moe is derived from the count margins with the Census "
    "ratio formula (addition-form fallback whenever the subtraction form's "
    "radicand is not positive, so a served margin is never zero; a 0 or "
    "100 percent rate takes the Census's own model margin for such "
    "estimates); a degenerate small-sample margin above 1.0 is set to NULL. "
    "Published "
    "zeros are real estimates, not suppression: small foreign-born cells in "
    "rural counties and many tracts are 0 with a positive margin, and a NULL "
    "uninsured_rate means the group's civilian noninstitutionalized "
    "universe is estimated at 0 in the geography: no one in the group was "
    "sampled there, which is not proof there are none - a zero estimate "
    "carries a margin of error like any other. The ACS "
    "asks citizenship, not legal status: noncitizen covers lawful permanent "
    "residents, temporary visa holders, humanitarian migrants, and "
    "unauthorized migrants alike. No annotation sentinel appears in vintages "
    "2020-2024, so no count is masked; a NULL count margin beside a present "
    "estimate would be a controlled estimate, never suppression."
)


def _coverage_exprs(column: str, cells: list[str]) -> list[pl.Expr]:
    """One coverage count + margin: published (one leaf) or a leaf sum.

    A single-leaf row serves the published cell and margin. A multi-leaf row
    ('all', 'foreign_born') serves the NULL-propagating sum (never the
    NULL-skipping ``sum_horizontal``: a masked member must NULL the sum) and
    the Census sqrt-sum-of-squares margin under the zero-estimate rule.
    """
    if len(cells) == 1:
        estimate = pl.col(f"{cells[0]}E")
        margin = pl.col(f"{cells[0]}M").cast(pl.Float64)
    else:
        estimate = reduce(operator.add, [pl.col(f"{c}E") for c in cells])
        margin = _acs.moe_sum(
            *[f"{c}M" for c in cells], estimates=[f"{c}E" for c in cells]
        )
    return [estimate.alias(column), margin.alias(f"{column}_moe")]


def _row_frame(df: pl.DataFrame, vintage: int, status: str) -> pl.DataFrame:
    """One served citizenship_status row per geography (counts only)."""
    design = ROW_DESIGN[status]
    leaves = [LEAF_CELLS[leaf] for leaf in design.leaves]
    coverage = [
        expr
        for column, field in COVERAGE_FIELDS.items()
        for expr in _coverage_exprs(column, [getattr(leaf, field) for leaf in leaves])
    ]
    return df.select(
        pl.lit(vintage, dtype=pl.Int32).alias("year"),
        pl.col("county_fips"),
        pl.col("district_code"),
        pl.col("tract_geoid"),
        pl.lit(VARIABLE_KEYS[status]).alias("_variable"),
        pl.lit(status).alias("citizenship_status"),
        pl.col(f"{design.total}E").alias("num_insurance_universe"),
        pl.col(f"{design.total}M").alias("num_insurance_universe_moe"),
        *coverage,
        pl.col("detail_level"),
    )


def _add_rate(long: pl.DataFrame, manifest, vintage: int) -> pl.DataFrame:  # noqa: ANN001
    """Derive uninsured_rate + its MOE from the cleaned components.

    Derived after sentinel NULLing so a masked component can never fabricate
    a rate; NULL when the group's universe estimate is 0 (no denominator).
    """
    num = pl.col("num_uninsured").cast(pl.Float64)
    den = pl.col("num_insurance_universe").cast(pl.Float64)
    long = long.with_columns(
        pl.when(den.is_null() | (den == 0) | num.is_null())
        .then(None)
        .otherwise(num / den)
        .alias("uninsured_rate"),
        _acs.moe_ratio(
            num,
            den,
            pl.col("num_uninsured_moe"),
            pl.col("num_insurance_universe_moe").cast(pl.Float64),
            avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
        ).alias("uninsured_rate_moe"),
    )
    # §4b: a derived rate margin above 1.0 is impossible on a [0,1] scale
    # (degenerate small-sample cell) - NULLed + recorded, row kept.
    return _acs.null_moe_over_one(long, ["uninsured_rate_moe"], manifest, vintage)


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> the five tidy citizenship rows per geography."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, list(VARIABLES), path.name)

    # Cast the raw cells first (strict=True on purpose - see the module
    # docstring) and NULL any annotation sentinel BEFORE any sum, so a masked
    # member can never leak into a derived count and the masks are recorded
    # against the bronze cell census, before the SDU drop.
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    long = pl.concat([_row_frame(df, vintage, status) for status in ROW_DESIGN])
    manifest.record_categorical(
        column="citizenship_status",
        map_dict=CITIZENSHIP_BY_CELLS,
        bronze_series=long["_variable"],
        gold_series=long["citizenship_status"],
    )
    return _add_rate(long.drop("_variable"), manifest, vintage)


def _margin_column(name: str, of: str, description: str, null_meaning: str) -> dict:
    """Contract dict for one count margin (never the headline metric)."""
    return {
        "name": name,
        "type": "int64" if TARGET_TYPES[name] == pl.Int64 else "float64",
        "unit": "count",
        "null_meaning": null_meaning,
        "description": f"90 percent margin of error for {of}. {description} "
        "Never the headline metric.",
    }


_DERIVED_MARGIN_NULL = (
    "Controlled estimate or masked component: a published leaf margin "
    "carried an annotation code (the derived 'all' / 'foreign_born' margin "
    "NULL-propagates). Every margin is present in vintages 2020-2024."
)
_DERIVED_MARGIN_PROSE = (
    "Published (integer, cast to float) on the native, naturalized, and "
    "noncitizen rows; on the 'all' and 'foreign_born' rows the Census "
    "sqrt-sum-of-squares approximation over the summed leaf cells' margins "
    "under the zero-estimate rule (non-integer)."
)
_DERIVED_COUNT_PROSE = (
    "Published on the native, naturalized, and noncitizen rows; DERIVED on "
    "the 'all' row (native + naturalized + noncitizen cells) and the "
    "'foreign_born' row (naturalized + noncitizen cells), because B27020 "
    "publishes coverage cells only under those three groups. Published "
    "zeros are real."
)
_COUNT_NULL = (
    "NULL means a source cell carried an annotation code (suppressed or "
    "inapplicable); none does in vintages 2020-2024."
)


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
            "name": "citizenship_status",
            "type": "string",
            "nullable": False,
            "validValues": list(_nativity.CITIZENSHIP_STATUS_VALUES),
            "example": "noncitizen",
            "short_description": (
                "Native vs foreign born, and the foreign born by citizenship; "
                "a hierarchy, never summed."
            ),
            "description": _nativity.CITIZENSHIP_STATUS_DESCRIPTION
            + " In this topic the universe is the civilian noninstitutionalized "
            "population (B27020). The 'all' and 'foreign_born' rows' coverage "
            "counts are derived sums of the native / naturalized / noncitizen "
            "cells; every row's universe is published.",
        },
        {
            "name": "uninsured_rate",
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "example": 0.409,
            "short_description": (
                "Share of the citizenship group with no health insurance."
            ),
            "description": (
                "Share of the citizenship group's civilian noninstitutionalized "
                "population with no health insurance coverage at the time of "
                "the interview (0-1), derived as num_uninsured / "
                "num_insurance_universe. NULL when the group's universe "
                "estimate is 0 in the geography: no one in the group was "
                "sampled there, which is not proof there are none (and not "
                "suppression)."
            ),
        },
        {
            "name": "uninsured_rate_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": (
                "No margin derivable: a component margin was masked, the "
                "universe is zero, or the derived margin exceeded 1.0 "
                "(degenerate small-sample cell, e.g. a tiny all-uninsured "
                "tract cell; a 0 or 100 percent rate's model margin exceeds "
                "1.0 only on a universe of 12 people or fewer)."
            ),
            "description": (
                "90 percent margin of error for uninsured_rate, derived from "
                "the count margins with the Census ratio formula: the "
                "subtraction form, with the Census addition-form fallback "
                "whenever the radicand is not positive, so a served margin "
                "is always greater than zero; a result above 1.0 is set to "
                "NULL as known-bad. "
                "A rate of exactly 0 or 1 (0 or 100 percent) instead takes the "
                "Census's own model margin for such estimates, 1.645 * sqrt(R * (1 - "
                "R) * AW / N) with R = min(2.3 * AW / N, 0.5), N the denominator and "
                "AW Georgia's average survey weight for the vintage (18 in 2020, 19 "
                "in 2021-2024): the ratio formula would give a 0 percent rate only "
                "the zero count's margin over N, about half the width the Census "
                "publishes. Never the headline metric."
            ),
        },
        {
            "name": "num_uninsured",
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "example": 256442,
            "null_meaning": _COUNT_NULL,
            "description": (
                "People in the citizenship group with no health insurance "
                "coverage (people whose only coverage is the Indian Health "
                "Service count as uninsured) - the rate's numerator. "
                + _DERIVED_COUNT_PROSE
            ),
        },
        _margin_column(
            "num_uninsured_moe",
            "num_uninsured",
            _DERIVED_MARGIN_PROSE,
            _DERIVED_MARGIN_NULL,
        ),
        {
            "name": "num_insurance_universe",
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 627021,
            "null_meaning": (
                "NULL means the published group total carried an annotation "
                "code in the source; none does in vintages 2020-2024."
            ),
            "description": (
                "Civilian noninstitutionalized population of the citizenship "
                "group - the rate's denominator. Always the PUBLISHED B27020 "
                "group total (001 all, 002 native, 007 foreign born, 008 "
                "naturalized, 013 noncitizen), never derived. Excludes "
                "active-duty military and people in institutional group "
                "quarters, so it is smaller than the total population."
            ),
        },
        _margin_column(
            "num_insurance_universe_moe",
            "num_insurance_universe",
            "Always the published group-total margin (integer).",
            "Controlled estimate: the Census fixed the value and publishes no "
            "sampling error for it (annotation -555555555 in the source). "
            "Every margin is present in vintages 2020-2024.",
        ),
        {
            "name": "num_insured",
            "type": "int64",
            "unit": "count",
            "example": 370579,
            "null_meaning": _COUNT_NULL,
            "description": (
                "People in the citizenship group with health insurance "
                "coverage (private, public, or both). With num_uninsured it "
                "partitions the group exactly: num_insured + num_uninsured = "
                "num_insurance_universe. " + _DERIVED_COUNT_PROSE
            ),
        },
        _margin_column(
            "num_insured_moe",
            "num_insured",
            _DERIVED_MARGIN_PROSE,
            _DERIVED_MARGIN_NULL,
        ),
        {
            "name": "num_private_coverage",
            "type": "int64",
            "unit": "count",
            "example": 320934,
            "null_meaning": _COUNT_NULL,
            "description": (
                "People in the citizenship group with private health "
                "insurance (employer-based, direct-purchase, or TRICARE), "
                "alone or together with public coverage. OVERLAPS "
                "num_public_coverage - never add the two (their sum exceeds "
                "num_insured by the people holding both) and never subtract "
                "them to get a 'private only' count. " + _DERIVED_COUNT_PROSE
            ),
        },
        _margin_column(
            "num_private_coverage_moe",
            "num_private_coverage",
            _DERIVED_MARGIN_PROSE,
            _DERIVED_MARGIN_NULL,
        ),
        {
            "name": "num_public_coverage",
            "type": "int64",
            "unit": "count",
            "example": 64011,
            "null_meaning": _COUNT_NULL,
            "description": (
                "People in the citizenship group with public coverage "
                "(Medicare, Medicaid and other means-tested coverage, or VA "
                "health care), alone or together with private insurance. "
                "OVERLAPS num_private_coverage - never add the two (their sum "
                "exceeds num_insured by the people holding both) and never "
                "subtract them to get a 'public only' count. " + _DERIVED_COUNT_PROSE
            ),
        },
        _margin_column(
            "num_public_coverage_moe",
            "num_public_coverage",
            _DERIVED_MARGIN_PROSE,
            _DERIVED_MARGIN_NULL,
        ),
    ]


def _read_all_bronze(manifest) -> list[pl.DataFrame]:  # noqa: ANN001
    """Transform every bronze file; exactly one batch per (vintage, level).

    The thirty-four pinned variables fit a single request. A second batch
    for the same group would need a geography join this transform does not
    implement - fail loudly rather than drop it.
    """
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
    return frames


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames = _read_all_bronze(manifest)
    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (a pinned pull yields exactly one row per key and the
    # guard above proves it); the explicit sort_col keeps the dedup decision
    # documented per the standards.
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="num_insurance_universe"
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
            "Health insurance coverage by nativity and citizenship from the "
            "American Community Survey 5-year estimates (detailed table "
            "B27020, Health Insurance Coverage Status and Type by Citizenship "
            "Status), for Georgia at state, county, school district, and "
            "census tract geography, vintages 2020-2024: the share of the "
            "civilian noninstitutionalized population with no health "
            "insurance among the native born, the foreign born, naturalized "
            "citizens, and noncitizens, with the underlying uninsured, "
            "insured, private-coverage, and public-coverage counts and 90 "
            "percent margins of error."
        ),
        title="Health Insurance by Citizenship Status (ACS)",
        summary=(
            "How uninsured rates differ between native-born residents, "
            "naturalized citizens, and noncitizens in each Georgia community "
            "- ACS 5-year estimates down to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B27020?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # ACS publishes no suppression markers and this table carries no
        # annotation sentinel at all in 2020-2024; zeros are real estimates.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[
            _nativity.CITIZENSHIP_STATUS_NON_ADDITIVE,
            {
                "column": "num_private_coverage",
                "with": ["num_public_coverage"],
                "reason": (
                    "A person can hold both private and public coverage, so the two "
                    "counts overlap and their sum exceeds the insured count."
                ),
            },
        ],
        search_aliases={
            "en": [
                "uninsured",
                "insurance",
                "uninsured immigrants",
                "uninsured noncitizens",
                "immigrants without insurance",
                "no health insurance",
                "health coverage",
                "public coverage",
                "private insurance",
                "uninsured rate",
            ],
            "es": [
                "sin seguro",
                "seguro",
                "seguro médico",
                "asegurados",
                "no asegurados",
                "inmigrantes sin seguro",
                "cobertura médica",
                "cobertura pública",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
