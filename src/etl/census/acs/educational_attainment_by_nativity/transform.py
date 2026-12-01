"""Transform ACS B06009 bronze into the educational_attainment_by_nativity gold table.

One row per year x geography x place_of_birth x attainment_level with the
derived `attainment_rate` (key metric: the level's share of the place-of-birth
group's adults 25 and over), its derived MOE, the level count numerator, and
the group's 25+ total as the denominator (+ their MOEs), at four detail
levels: state / county / district / tract. Single era: pinned-variable API
pull, identical cell ids and labels in every vintage (2020-2024, decision D9),
so no column-based era detection applies - schema drift hard-fails via
``require_columns`` instead. Measure-family verdict (structure doc): SINGLE
TOPIC - one observation (an adult's highest attainment) sliced by two axes;
every count is the key metric's numerator (a level cell), its denominator (a
place-of-birth total), or a subset-hierarchy member, and every MOE a
same-event uncertainty variant.

The two-categorical cross (the design decision this module owns)
----------------------------------------------------------------

B06009 is a full 5 x 6 grid: five place-of-birth blocks (the total 001-006,
born in state of residence 007-012, born in another state 013-018, native
born outside the U.S. 019-024, foreign born 025-030), each a subtotal
followed by the same five attainment bands. Every node is a strict partition
(verified exact on all 40 bronze files and again 2026-09-23 before authoring
the checks). The grid becomes two FULLY CROSSED categoricals - no sparse
axis, no dependent filter, 25 rows per geography:

- ``place_of_birth`` - the shared five-value vocabulary from ``_nativity.py``
  (never edited here). B06009's first group, "born in state of residence",
  is born in Georgia (the state of residence is always Georgia here). A
  PARTITION: all = born_in_state + born_other_state + native_born_abroad +
  foreign_born, on both counts at every attainment level.
- ``attainment_level`` - aligned with the served ``educational_attainment``
  topic (topic guidance 2026-09-23, which OVERRIDES the structure doc's
  ``attainment`` / ``less_than_high_school`` / ``some_college`` /
  ``graduate_professional`` proposal). B06009 publishes five bands, not the
  served topic's six: the four identical bands reuse the served keys
  (``less_than_hs``, ``hs_grad``, ``bachelors``, ``graduate``); B06009's
  combined "some college or associate's degree" band gets its own key,
  ``some_college_or_associate`` - never ``some_college`` or ``associate``,
  which the served topic defines differently.

**No 'all' attainment row** - the served topic's choice (its contract:
``attainment_level`` enum without 'all', ``has_total: false``), followed
here: the five levels partition each place-of-birth group exactly and the
group's 25+ total rides every row as ``num_adults_25_plus`` (B06009_001 /
007 / 013 / 019 / 025, published estimate + published margin), so the
subtotal cells are served as the denominator instead of as a 1.0-rate row.
Every one of the 30 pinned cells feeds the served table exactly once
(asserted at import).

Rates and margins
-----------------

- `attainment_rate` = num_in_attainment_level / num_adults_25_plus (0-1),
  NULL when the group's total is 0 (e.g. no native-born-abroad adult
  sampled in a tract - a zero estimate, not proof there are none) or a
  component is NULL.
- `attainment_rate_moe` uses the Census ratio formula (``_acs.moe_ratio``,
  addition-form fallback whenever the radicand is not positive so a served
  margin is never 0.0); a rate of exactly 0 or 1 takes the Census 0%/100%
  model margin instead (``avg_weight=`` the vintage's pinned
  ``ACS5_AVERAGE_PERSON_WEIGHT_GA``; adults 25+ are a person universe); a
  computed MOE > 1 is NULLed as known-bad (§4b,
  ``_acs.null_moe_over_one`` records the mask). A served margin is therefore
  always > 0. The rate co-null rule is enforced in both directions, a margin
  never outlives its rate, and every served or masked margin is recomputed
  from the served components in contract SQL.
- Both count margins are the PUBLISHED integers (every served count is a
  single published cell - no cell is summed, so no ``moe_sum`` applies and
  both MOE columns are Int64; the served topic's level MOE is Float64 only
  because four of its levels sum B15003 cells).

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- 60 value variables exceed one request, so each (vintage, level) arrives as
  two batches (b1 = cells 001-024, b2 = cells 025-030) that repeat NAME and
  the geography components; they are joined 1:1 on the geography components
  (never by row position) and a lost row or NAME mismatch hard-fails.
- Metric casts use ``strict=True`` deliberately (verified all-numeric source;
  a non-numeric cell is schema drift, not suppression - the §3
  ``strict=False`` convention exists for textual suppression markers, which
  this source never carries).
- The only ACS annotation sentinel in the source is -555555555 ("controlled
  estimate") on B06009_001M for Clarke County and the coterminous Clarke
  County School District in vintages 2022-2024 (6 cells), NULLed on the RAW
  cells via ``_acs.null_sentinels`` (run on every column defensively) and
  recorded on the manifest. It lands on ``num_adults_25_plus_moe`` for the
  place_of_birth = 'all' rows, whose ``attainment_rate_moe`` is then NULL
  too (no margin derivable - the served topic's handling of the same cell).
- Published zeros are real (``zero_is_real=True``); the source has no
  suppression (``suppressed_to_null=False``).
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).
- ``NAME`` is not carried to gold (names live in the dimensions).

Dedup: a pinned pull yields exactly one row per natural key (proven by the
collision guard), so the tie-break is moot; ``sort_col`` is explicit per the
standards.

Usage:
    uv run python -m src.etl.census.acs.educational_attainment_by_nativity.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import NamedTuple

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.educational_attainment_by_nativity.download import (
    B06009_CELLS,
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

TOPIC = "educational_attainment_by_nativity"
BRONZE_DIR = Path("data/bronze/census/acs/educational_attainment_by_nativity")
GOLD_DIR = Path("data/gold/census/educational_attainment_by_nativity")

FILE_RE = re.compile(
    r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)

EXPECTED_BATCHES = 2

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "place_of_birth",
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
    "place_of_birth": pl.Utf8,
    "attainment_level": pl.Utf8,
    "attainment_rate": pl.Float64,
    "attainment_rate_moe": pl.Float64,
    "num_in_attainment_level": pl.Int64,
    # Int64: every served count is one published cell, so both margins are
    # the published integers (nothing is summed).
    "num_in_attainment_level_moe": pl.Int64,
    "num_adults_25_plus": pl.Int64,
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
CATEGORICAL_COLUMNS = ["place_of_birth", "attainment_level"]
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

# attainment_level vocabulary in B06009 band order. The four keys shared with
# the served educational_attainment topic name IDENTICAL bands; the combined
# some-college-or-associate band gets its own key (never some_college /
# associate, which the served topic defines as separate, narrower levels).
# Value -> the Census band label it is pinned to (asserted below).
ATTAINMENT_LEVEL_LABELS: dict[str, str] = {
    "less_than_hs": "Less than high school graduate",
    "hs_grad": "High school graduate (includes equivalency)",
    "some_college_or_associate": "Some college or associate's degree",
    "bachelors": "Bachelor's degree",
    "graduate": "Graduate or professional degree",
}
ATTAINMENT_LEVEL_VALUES: tuple[str, ...] = tuple(ATTAINMENT_LEVEL_LABELS)
N_LEVELS = len(ATTAINMENT_LEVEL_VALUES)

# place_of_birth value -> (first cell number of its B06009 block, the Census
# block label). The block's first cell is the group's 25+ total; the next five
# are its attainment bands in ATTAINMENT_LEVEL_VALUES order.
PLACE_BLOCKS: dict[str, tuple[int, str]] = {
    "all": (1, "Total"),
    "born_in_state": (7, "Born in state of residence"),
    "born_other_state": (13, "Born in other state in the United States"),
    "native_born_abroad": (19, "Native; born outside the United States"),
    "foreign_born": (25, "Foreign born"),
}
assert tuple(PLACE_BLOCKS) == _nativity.PLACE_OF_BIRTH_VALUES
N_PLACES = len(PLACE_BLOCKS)


class RowCells(NamedTuple):
    """The source cells composing one served row (ids without the E/M suffix)."""

    level: str  # numerator: the attainment band cell
    total: str  # denominator: the place-of-birth group's 25+ total


def _cell(n: int) -> str:
    return f"B06009_{n:03d}"


def _build_row_cells() -> dict[tuple[str, str], RowCells]:
    """(place_of_birth, attainment_level) -> source cells, label-verified.

    Each pairing is checked against the Census labels pinned in download.py
    (``B06009_CELLS``), so an off-by-one block offset fails at import rather
    than landing a band on the wrong row.
    """
    rows: dict[tuple[str, str], RowCells] = {}
    for place, (start, block_label) in PLACE_BLOCKS.items():
        total = _cell(start)
        if B06009_CELLS[total] != f"{block_label}:":
            raise ValueError(f"{total}: label {B06009_CELLS[total]!r} != {place}")
        for offset, (level, band_label) in enumerate(
            ATTAINMENT_LEVEL_LABELS.items(), start=1
        ):
            cell = _cell(start + offset)
            # The total block's bands are bare labels; the others are prefixed.
            expected = band_label if place == "all" else f"{block_label}: {band_label}"
            if B06009_CELLS[cell] != expected:
                raise ValueError(
                    f"{cell}: label {B06009_CELLS[cell]!r} != {expected!r}"
                )
            rows[(place, level)] = RowCells(level=cell, total=total)
    return rows


# The served row design: 5 places x 5 levels = 25 rows per geography.
ROW_CELLS = _build_row_cells()
assert len(ROW_CELLS) == N_PLACES * N_LEVELS
_LEVEL_CELLS = [c.level for c in ROW_CELLS.values()]
_TOTAL_CELLS = {c.total for c in ROW_CELLS.values()}
# Every pinned cell is consumed: 25 band cells once each + the 5 group totals.
assert len(_LEVEL_CELLS) == len(set(_LEVEL_CELLS)), "a band cell feeds two rows"
assert set(_LEVEL_CELLS) | _TOTAL_CELLS == set(B06009_CELLS), "row design != pin"

# Manifest key per served row: "<numerator cell>/<denominator cell>" - distinct
# per row, so both categorical maps stay 1:1 and the review sees exactly which
# cells landed on which (place_of_birth, attainment_level) row.
VARIABLE_KEYS = {
    key: f"{cells.level}/{cells.total}" for key, cells in ROW_CELLS.items()
}
PLACE_BY_CELLS = {VARIABLE_KEYS[k]: k[0] for k in ROW_CELLS}
LEVEL_BY_CELLS = {VARIABLE_KEYS[k]: k[1] for k in ROW_CELLS}

# Pivot helpers reused by the checks: the geography grain and the state row.
_GEO = "year, county_fips, district_code, tract_geoid"
_STATE_ROW = "county_fips IS NULL AND district_code IS NULL AND tract_geoid IS NULL"
_NON_ALL_PLACES = [p for p in PLACE_BLOCKS if p != "all"]


def _place_partition_check() -> dict:
    """all = the four places on BOTH counts, per year x geography x level.

    Pivot-style (never a self-join): on ``num_in_attainment_level`` this is
    the band partition (e.g. 008 + 014 + 020 + 026 = 002); on the
    ``num_adults_25_plus`` rider it is the place-of-birth partition of the
    grand total (007 + 013 + 019 + 025 = 001), tested on every level row.
    """

    def _pivot(metric: str, alias: str) -> str:
        return ", ".join(
            f"MAX(CASE WHEN place_of_birth = '{p}' THEN {metric} END) AS {alias}_{i}"
            for i, p in enumerate(PLACE_BLOCKS)
        )

    def _violation(alias: str) -> str:
        cols = [f"{alias}_{i}" for i in range(N_PLACES)]
        guards = " AND ".join(f"{c} IS NOT NULL" for c in cols)
        return f"({guards} AND {cols[0]} <> {' + '.join(cols[1:])})"

    return {
        "name": "place_of_birth_partitions_all_on_both_counts",
        "description": (
            "place_of_birth IS a partition: per year x geography x "
            "attainment_level, the 'all' row's num_in_attainment_level equals "
            "born_in_state + born_other_state + native_born_abroad + "
            "foreign_born exactly (B06009 band cells, e.g. 008 + 014 + 020 + "
            "026 = 002), and so does num_adults_25_plus (the group totals 007 "
            "+ 013 + 019 + 025 = 001). NULL-guarded, no tolerance - the source "
            "publishes an exact partition and every served count is a "
            "published cell."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, attainment_level,"
            f"    {_pivot('num_in_attainment_level', 'n')},"
            f"    {_pivot('num_adults_25_plus', 'd')}"
            "  FROM {object}"
            f"  GROUP BY {_GEO}, attainment_level"
            f") WHERE {_violation('n')} OR {_violation('d')}"
        ),
        "mustBe": 0,
    }


def _geography_sum_check(name: str, description: str, fk: str) -> dict:
    """County/tract rows sum EXACTLY to the state row on both counts.

    Per year x place_of_birth x attainment_level (NULL-guarded).
    """
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, place_of_birth, attainment_level,"
            f"    MAX(CASE WHEN {_STATE_ROW} THEN num_in_attainment_level END)"
            "      AS state_n,"
            f"    MAX(CASE WHEN {_STATE_ROW} THEN num_adults_25_plus END)"
            "      AS state_d,"
            f"    SUM(CASE WHEN {fk} IS NOT NULL THEN num_in_attainment_level END)"
            "      AS sum_n,"
            f"    SUM(CASE WHEN {fk} IS NOT NULL THEN num_adults_25_plus END)"
            "      AS sum_d,"
            f"    COUNT(CASE WHEN {fk} IS NOT NULL"
            "          AND (num_in_attainment_level IS NULL"
            "               OR num_adults_25_plus IS NULL) THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, place_of_birth, attainment_level"
            ") WHERE state_n IS NOT NULL AND state_d IS NOT NULL AND null_parts = 0"
            "  AND sum_n IS NOT NULL AND sum_d IS NOT NULL"
            "  AND (sum_n <> state_n OR sum_d <> state_d)"
        ),
        "mustBe": 0,
    }


QUALITY_CHECKS = [
    {
        "name": "levels_sum_to_place_of_birth_total",
        "description": (
            "The five attainment levels partition each place-of-birth group "
            "exactly: per year x geography x place_of_birth, the five "
            "num_in_attainment_level counts sum to num_adults_25_plus (e.g. "
            "B06009 cells 008 + ... + 012 = 007; 002 + ... + 006 = 001). "
            "NULL-guarded (only groups with all five level counts present), "
            "no tolerance."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, place_of_birth,"
            "    MAX(num_adults_25_plus) AS total,"
            "    SUM(num_in_attainment_level) AS parts,"
            "    COUNT(num_in_attainment_level) AS n_parts"
            "  FROM {object}"
            f"  GROUP BY {_GEO}, place_of_birth"
            f") WHERE total IS NOT NULL AND n_parts = {N_LEVELS}"
            "  AND parts <> total"
        ),
        "mustBe": 0,
    },
    _place_partition_check(),
    {
        "name": "denominator_constant_across_levels",
        "description": (
            "Structural fact of the rider design: num_adults_25_plus and "
            "num_adults_25_plus_moe are the place-of-birth group's published "
            "25+ total and margin, repeated identically on each of the group's "
            "five attainment_level rows (NULL on all five or on none)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, place_of_birth, COUNT(*) AS n_rows,"
            "    MAX(num_adults_25_plus) AS d_max,"
            "    MIN(num_adults_25_plus) AS d_min,"
            "    COUNT(num_adults_25_plus) AS d_n,"
            "    MAX(num_adults_25_plus_moe) AS m_max,"
            "    MIN(num_adults_25_plus_moe) AS m_min,"
            "    COUNT(num_adults_25_plus_moe) AS m_n"
            "  FROM {object}"
            f"  GROUP BY {_GEO}, place_of_birth"
            ") WHERE d_max <> d_min OR m_max <> m_min"
            "  OR d_n NOT IN (0, n_rows) OR m_n NOT IN (0, n_rows)"
        ),
        "mustBe": 0,
    },
    {
        "name": "twenty_five_rows_per_geography",
        "description": (
            "Shape the partition checks assume: every year x geography carries "
            "exactly 25 rows - the full cross of the five place_of_birth "
            "values and the five attainment levels - and a non-NULL grand "
            "total (place_of_birth 'all') on all five of its level rows, so a "
            "missing row or masked total surfaces as a failure instead of a "
            "silently skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(DISTINCT place_of_birth) AS n_places,"
            "    COUNT(DISTINCT attainment_level) AS n_levels,"
            "    COUNT(CASE WHEN place_of_birth = 'all'"
            "          AND num_adults_25_plus IS NOT NULL THEN 1 END) AS n_total"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            f") WHERE n <> {N_PLACES * N_LEVELS} OR n_places <> {N_PLACES}"
            f"  OR n_levels <> {N_LEVELS} OR n_total <> {N_LEVELS}"
        ),
        "mustBe": 0,
    },
    {
        "name": "rates_sum_to_one",
        "description": (
            "Per year x geography x place_of_birth, the five attainment_rate "
            "shares sum to 1 within 1e-6 (NULL-guarded: only groups with all "
            "five rates present - a group with an empty 25+ total has none)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, place_of_birth,"
            "    SUM(attainment_rate) AS rate_sum,"
            "    COUNT(attainment_rate) AS n_rates"
            "  FROM {object}"
            f"  GROUP BY {_GEO}, place_of_birth"
            f") WHERE n_rates = {N_LEVELS} AND ABS(rate_sum - 1.0) > 0.000001"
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
        "name": "attainment_rate_null_without_valid_components",
        "description": (
            "Co-null rule: a rate never exists without valid components - "
            "attainment_rate is NULL wherever the group's 25+ total is "
            "zero/NULL or the level count is NULL (the transform's nulling "
            "rule, made enforceable at rest)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE (num_adults_25_plus IS NULL "
            "OR num_adults_25_plus = 0 "
            "OR num_in_attainment_level IS NULL) "
            "AND attainment_rate IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "attainment_rate_present_with_valid_components",
        "description": (
            "Completeness direction of the co-null rule, which together with "
            "attainment_rate_null_without_valid_components makes it a "
            "biconditional: attainment_rate is NULL if and only if the group's "
            "25+ total is zero/NULL or the level count is NULL. A row with a "
            "positive total and a present level count always carries a rate, "
            "so a regression that silently NULLs the key metric on valid rows "
            "fails here instead of passing every other check."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_adults_25_plus IS NOT NULL "
            "AND num_adults_25_plus > 0 "
            "AND num_in_attainment_level IS NOT NULL "
            "AND attainment_rate IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "attainment_rate_moe_null_when_rate_null",
        "description": (
            "A margin never exists without its rate: attainment_rate_moe is "
            "NULL wherever attainment_rate is NULL (empty group). The converse "
            "is not an invariant - a served rate carries a NULL margin when a "
            "component margin is unpublished (the controlled Clarke total) or "
            "the derived margin exceeded 1.0 (the known-bad mask; see "
            "attainment_rate_moe_reconciles_with_components)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE attainment_rate IS NULL AND attainment_rate_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "attainment_rate_moe_reconciles_with_components",
        "description": (
            "attainment_rate_moe equals the Census ratio formula recomputed "
            "from the served components (_acs.moe_ratio): with p = "
            "num_in_attainment_level / num_adults_25_plus, a rate of exactly "
            "0 or 1 (level = 0 or level = total) takes the Census 0%/100% "
            "model 1.645 * sqrt(R * (1 - R) * AW / total) with R = min(2.3 * "
            "AW / total, 0.5) and AW the vintage's pinned Georgia average "
            "weight (a CASE on year); otherwise the addition form "
            "sqrt(MOE_level^2 + p^2 * MOE_total^2) / total when the "
            "exact-product test MOE_level * total <= level * MOE_total holds "
            "(radicand not positive), else the subtraction form. A served "
            "margin must match within 1e-9; a NULL margin on a rateable row "
            "is allowed only where the recomputed value exceeds 1.0 (the "
            "known-bad mask). Rows with an empty total or a NULL component or "
            "component margin are out of scope (covered by the co-null "
            "checks). Mirrors the shared helper: if _acs.moe_ratio's branch "
            "rule changes, re-author this check in the same change."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT attainment_rate_moe,"
            "    CASE WHEN num_in_attainment_level = 0"
            "              OR num_in_attainment_level = num_adults_25_plus"
            f"     THEN {_acs.moe_boundary_proportion_sql('num_adults_25_plus')}"
            "      WHEN CAST(num_in_attainment_level_moe AS DOUBLE)"
            "              * num_adults_25_plus"
            "              <= CAST(num_in_attainment_level AS DOUBLE)"
            "              * num_adults_25_plus_moe"
            "      THEN SQRT(POWER(CAST(num_in_attainment_level_moe AS DOUBLE), 2)"
            "        + POWER(CAST(num_in_attainment_level AS DOUBLE)"
            "                / num_adults_25_plus, 2)"
            "        * POWER(CAST(num_adults_25_plus_moe AS DOUBLE), 2))"
            "        / num_adults_25_plus"
            "      ELSE SQRT(GREATEST("
            "        POWER(CAST(num_in_attainment_level_moe AS DOUBLE), 2)"
            "        - POWER(CAST(num_in_attainment_level AS DOUBLE)"
            "                / num_adults_25_plus, 2)"
            "        * POWER(CAST(num_adults_25_plus_moe AS DOUBLE), 2), 0))"
            "        / num_adults_25_plus"
            "    END AS expected_moe"
            "  FROM {object}"
            "  WHERE num_adults_25_plus IS NOT NULL"
            "    AND num_adults_25_plus > 0"
            "    AND num_in_attainment_level IS NOT NULL"
            "    AND num_in_attainment_level_moe IS NOT NULL"
            "    AND num_adults_25_plus_moe IS NOT NULL"
            ") WHERE (attainment_rate_moe IS NOT NULL"
            "         AND ABS(attainment_rate_moe - expected_moe) > 0.000000001)"
            "    OR (attainment_rate_moe IS NULL AND expected_moe <= 0.999999999)"
        ),
        "mustBe": 0,
    },
    {
        "name": "attainment_rate_moe_positive_when_present",
        "description": (
            "A served attainment_rate_moe is strictly positive. The Census "
            "ratio formula's subtraction form returns exactly 0 when the "
            "numerator equals the denominator with equal margins (a zero "
            "radicand - e.g. a one-person tract group), which would assert "
            "zero sampling uncertainty on a cell whose own components carry "
            "margins; the transform serves the Census's own 0%/100% model "
            "margin for every rate of exactly 0 or 1 instead, applies the "
            "addition-form fallback to any other non-positive radicand (and "
            "NULLs results above 1.0), so no margin at rest may be zero or "
            "negative."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE attainment_rate_moe IS NOT NULL AND attainment_rate_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "level_count_within_universe",
        "description": (
            "A level count never exceeds the place-of-birth group's 25+ total "
            "it is drawn from (strict subset invariant)."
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
        "name": "count_moe_null_only_on_controlled_total",
        "description": (
            "Co-null rule: the only annotation sentinel in the source is the "
            "controlled grand total's margin (-555555555 on B06009_001M, "
            "Clarke County and Clarke County School District, 2022-2024), so "
            "a NULL margin beside a present estimate appears only on "
            "num_adults_25_plus_moe at place_of_birth = 'all'; every level "
            "margin and every place-of-birth subtotal margin is published. The "
            "check pins that exact location: a NULL num_adults_25_plus_moe is "
            "allowed only at place_of_birth = 'all', years 2022-2024, on the "
            "Clarke County row (county_fips 13059) or the Clarke County School "
            "District row (district_code 629) with the other geography keys "
            "NULL. A NULL margin anywhere else (another geography, another "
            "year, a subtotal or level margin) means a new sentinel in the "
            "source and must be looked at, not passed; a new vintage that "
            "keeps Clarke controlled extends the year list here."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE (num_in_attainment_level IS NOT NULL"
            "        AND num_in_attainment_level_moe IS NULL)"
            "    OR (num_adults_25_plus IS NOT NULL"
            "        AND num_adults_25_plus_moe IS NULL"
            "        AND NOT COALESCE(place_of_birth = 'all'"
            "                 AND year BETWEEN 2022 AND 2024"
            "                 AND tract_geoid IS NULL"
            "                 AND ((county_fips = '13059'"
            "                       AND district_code IS NULL)"
            "                   OR (district_code = '629'"
            "                       AND county_fips IS NULL)), FALSE))"
        ),
        "mustBe": 0,
    },
    _geography_sum_check(
        "county_rows_sum_to_state",
        "Geographic additivity: for every year x place_of_birth x "
        "attainment_level the 159 county rows' num_in_attainment_level and "
        "num_adults_25_plus sum exactly to the state row - ACS counts at "
        "nested geographies of one vintage come from the same weighted "
        "microdata (verified exact on all 30 cells, 2020-2024). A dropped or "
        "duplicated county or a mis-assembled FIPS breaks this. District rows "
        "are excluded on purpose: the two Census-only SDUs are dropped, so "
        "district rows are not additive to the state (NULL-guarded).",
        "county_fips",
    ),
    _geography_sum_check(
        "tract_rows_sum_to_state",
        "Geographic additivity at tract grain: for every year x "
        "place_of_birth x attainment_level the 2,796 tract rows' "
        "num_in_attainment_level and num_adults_25_plus sum exactly to the "
        "state row (the 2020-vintage tracts tile the state). A dropped or "
        "duplicated tract or a mis-assembled GEOID breaks this (NULL-guarded).",
        "tract_geoid",
    ),
    {
        "name": "district_rows_nest_within_state",
        "description": (
            "Geographic nesting at district grain: for every year x "
            "place_of_birth x attainment_level the 180 served district rows' "
            "num_in_attainment_level and num_adults_25_plus each sum to AT "
            "MOST the state row. District rows are not exactly additive on "
            "purpose - the two Census-only SDUs (Fort Stewart 00003, "
            "Remainder of Georgia 99999) are dropped, and their residents are "
            "the whole gap. Three bounds, all NULL-guarded: (1) no district "
            "sum exceeds the state (a mis-joined SDU map - a charter or second "
            "code receiving a host SDU's estimates, or a duplicated SDU row); "
            "(2) the grand-total gap (place_of_birth 'all' num_adults_25_plus) "
            "is under 1 percent of the state (more means a standard district "
            "was silently dropped - the SDU drop cap tolerates up to 5); (3) "
            "every row's gap on either count is at most that grand-total gap, "
            "the exact bound on what the dropped SDUs can hold."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT *,"
            "    MAX(CASE WHEN place_of_birth = 'all'"
            "          THEN state_d - sum_d END) OVER (PARTITION BY year)"
            "      AS total_gap,"
            "    MAX(CASE WHEN place_of_birth = 'all'"
            "          THEN state_d END) OVER (PARTITION BY year) AS total_state"
            "  FROM ("
            "    SELECT year, place_of_birth, attainment_level,"
            f"      MAX(CASE WHEN {_STATE_ROW} THEN num_in_attainment_level END)"
            "        AS state_n,"
            f"      MAX(CASE WHEN {_STATE_ROW} THEN num_adults_25_plus END)"
            "        AS state_d,"
            "      SUM(CASE WHEN district_code IS NOT NULL"
            "            THEN num_in_attainment_level END) AS sum_n,"
            "      SUM(CASE WHEN district_code IS NOT NULL"
            "            THEN num_adults_25_plus END) AS sum_d,"
            "      COUNT(CASE WHEN district_code IS NOT NULL"
            "            AND (num_in_attainment_level IS NULL"
            "                 OR num_adults_25_plus IS NULL) THEN 1 END)"
            "        AS null_parts"
            "    FROM {object}"
            "    GROUP BY year, place_of_birth, attainment_level"
            "  )"
            ") WHERE state_n IS NOT NULL AND state_d IS NOT NULL AND null_parts = 0"
            "  AND sum_n IS NOT NULL AND sum_d IS NOT NULL"
            "  AND total_gap IS NOT NULL AND total_state IS NOT NULL"
            "  AND (sum_n > state_n OR sum_d > state_d"
            "       OR total_gap > 0.01 * total_state"
            "       OR (state_n - sum_n) > total_gap"
            "       OR (state_d - sum_d) > total_gap)"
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
# 500-char sentence-truncated prefix, so the analytically dangerous facts -
# the universe, the no-'all'-level design, the non-comparable band - lead.
LIMITATIONS = _acs.compose_limitations(
    "Universe: the population 25 years and over - each place-of-birth "
    "group's five attainment shares describe its adults 25+ only. There is "
    "no 'all' attainment row; the group's 25+ total (num_adults_25_plus) "
    "rides every row instead. place_of_birth is a partition: all = "
    "born_in_state + born_other_state + native_born_abroad + foreign_born, "
    "and 'born in state' means born in Georgia (B06009's 'born in state of "
    "residence'). B06009 publishes five attainment bands, not the six of "
    "the educational_attainment topic: less_than_hs, hs_grad, bachelors, "
    "and graduate are the same bands there, but some_college_or_associate "
    "combines that topic's some_college and associate levels and has no "
    "single counterpart in it - add those two when comparing. hs_grad "
    "includes GED and other equivalency credentials. Published zeros are "
    "real estimates, not suppression: small native-born-abroad and "
    "foreign-born groups in rural counties and many tracts are 0 with a "
    "positive margin, and a NULL attainment_rate means the group's adults "
    "25+ are estimated at 0 in the geography: no one in the group was "
    "sampled there, which is not proof there are none - a zero estimate "
    "carries a margin of error like any other. Every count and count "
    "margin is a published B06009 cell; attainment_rate_moe is derived with "
    "the Census ratio formula (addition-form fallback whenever the "
    "subtraction form's radicand is not positive, so a served margin is "
    "never zero; a 0 or 100 percent rate takes the Census's own model margin "
    "for such estimates), and a degenerate small-sample margin above 1.0 is "
    "set to NULL. The grand total for Clarke County and Clarke County School "
    "District in 2022-2024 is a controlled estimate with no published "
    "margin, so num_adults_25_plus_moe and attainment_rate_moe are NULL on "
    "those place_of_birth 'all' rows."
)


def _row_frame(
    df: pl.DataFrame, vintage: int, key: tuple[str, str], cells: RowCells
) -> pl.DataFrame:
    """One served (place_of_birth, attainment_level) row per geography.

    The level count + margin and the group's 25+ total + margin are all
    published cells, served as-is (the total repeats on the group's five
    level rows).
    """
    place, level = key
    return df.select(
        pl.lit(vintage, dtype=pl.Int32).alias("year"),
        pl.col("county_fips"),
        pl.col("district_code"),
        pl.col("tract_geoid"),
        pl.lit(VARIABLE_KEYS[key]).alias("_variable"),
        pl.lit(place).alias("place_of_birth"),
        pl.lit(level).alias("attainment_level"),
        pl.col(f"{cells.level}E").alias("num_in_attainment_level"),
        pl.col(f"{cells.level}M").alias("num_in_attainment_level_moe"),
        pl.col(f"{cells.total}E").alias("num_adults_25_plus"),
        pl.col(f"{cells.total}M").alias("num_adults_25_plus_moe"),
        pl.col("detail_level"),
    )


def _derive_rate(long: pl.DataFrame, vintage: int, manifest) -> pl.DataFrame:  # noqa: ANN001
    """Add attainment_rate + its Census ratio-formula MOE; mask MOE > 1.

    Derived from the cleaned components so a masked component can never
    fabricate a rate; NULL when the group's 25+ total is 0.
    """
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
            pl.col("num_in_attainment_level_moe").cast(pl.Float64),
            pl.col("num_adults_25_plus_moe").cast(pl.Float64),
            avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
        ).alias("attainment_rate_moe"),
    )
    # §4b: a derived rate margin above 1.0 is impossible on a [0,1] scale
    # (degenerate small-sample cell) - NULLed + recorded, row kept.
    return _acs.null_moe_over_one(long, ["attainment_rate_moe"], manifest, vintage)


def transform_group(
    paths: list[Path], vintage: int, level: str, manifest
) -> pl.DataFrame:  # noqa: ANN001
    """One (vintage, level) batch group -> the 25 tidy rows per geography."""
    df = _acs.merge_batches(
        paths, vintage, level, manifest, expected_batches=EXPECTED_BATCHES
    )
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, list(VARIABLES), paths[0].name)

    # Cast the raw cells (strict=True on purpose - see the module docstring)
    # and NULL annotation sentinels on EVERY column before reshaping, so the
    # masks are recorded against the bronze cell census (before the SDU drop).
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    long = pl.concat(
        [_row_frame(df, vintage, key, cells) for key, cells in ROW_CELLS.items()]
    )
    for column, map_dict in (
        ("place_of_birth", PLACE_BY_CELLS),
        ("attainment_level", LEVEL_BY_CELLS),
    ):
        manifest.record_categorical(
            column=column,
            map_dict=map_dict,
            bronze_series=long["_variable"],
            gold_series=long[column],
        )
    return _derive_rate(long.drop("_variable"), vintage, manifest)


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
            "example": "13135050440",
            "description": (
                "11-digit census tract GEOID (2020 boundaries). Populated "
                "only on tract-level rows."
            ),
        },
        _categorical_column(
            "place_of_birth",
            _nativity.PLACE_OF_BIRTH_VALUES,
            _nativity.PLACE_OF_BIRTH_DESCRIPTION
            + " In this topic the universe is the population 25 years and "
            "over (B06009), and every place_of_birth value is crossed with "
            "all five attainment levels; the partition holds on both counts "
            "at every level.",
            "foreign_born",
            "Where adults 25+ were born: Georgia, another state, abroad as "
            "a citizen, or abroad as a foreign national.",
        ),
        _categorical_column(
            "attainment_level",
            ATTAINMENT_LEVEL_VALUES,
            "Highest education level attained, in the five B06009 bands: "
            "less_than_hs (no high school diploma), hs_grad (high school "
            "graduate, including GED/equivalency), some_college_or_associate "
            "(some college with no degree, or an associate's degree), "
            "bachelors, graduate (master's, professional, or doctorate). "
            "The five levels are mutually exclusive and partition each "
            "place-of-birth group's adults 25+ exactly - there is no 'all' "
            "row (num_adults_25_plus carries the total). less_than_hs, "
            "hs_grad, bachelors, and graduate match the educational_attainment "
            "topic's levels; some_college_or_associate equals that topic's "
            "some_college + associate combined.",
            "bachelors",
            "Highest education level of adults 25+, in five bands.",
        ),
        {
            "name": "attainment_rate",
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "example": 0.2144,
            "short_description": (
                "Share of the place-of-birth group's adults 25+ at this "
                "education level."
            ),
            "description": (
                "Adults 25 and over in the place-of-birth group whose highest "
                "attainment falls in this level, as a share of all the "
                "group's adults 25 and over (0-1), derived as "
                "num_in_attainment_level / num_adults_25_plus. NULL when the "
                "group's adults-25+ estimate is 0 in the geography: no one in "
                "the group was sampled there, which is not proof there are "
                "none (and not suppression). A group's five shares sum to 1."
            ),
        },
        {
            "name": "attainment_rate_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": (
                "No margin derivable: the group's adults-25+ estimate is 0, a "
                "component margin was not published (the controlled grand "
                "total for Clarke County / Clarke County School District, "
                "2022-2024, on place_of_birth 'all' rows), or the derived "
                "margin exceeded 1.0 (degenerate small-sample cell; a 0 or "
                "100 percent rate's model margin exceeds 1.0 only on a group "
                "of 12 adults or fewer)."
            ),
            "description": (
                "90 percent margin of error for attainment_rate, derived "
                "from the count margins with the Census ratio formula: the "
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
            "name": "num_in_attainment_level",
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "example": 227263,
            "null_meaning": (
                "NULL means the Census published an annotation code instead "
                "of an estimate for this cell; no level count is masked in "
                "vintages 2020-2024."
            ),
            "description": (
                "Adults 25 and over in the place-of-birth group whose highest "
                "attainment falls in this level (the published B06009 band "
                "cell) - the rate's numerator. Published zeros are real."
            ),
        },
        {
            "name": "num_in_attainment_level_moe",
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "Controlled estimate or annotation code in the source; every "
                "level margin is published in vintages 2020-2024."
            ),
            "description": (
                "90 percent margin of error for num_in_attainment_level, as "
                "published (integer). Never the headline metric."
            ),
        },
        {
            "name": "num_adults_25_plus",
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 1059942,
            "null_meaning": (
                "NULL means the Census published an annotation code instead "
                "of an estimate for the group total; none is masked in "
                "vintages 2020-2024."
            ),
            "description": (
                "Total adults 25 and over in the place-of-birth group (the "
                "published B06009 subtotal: 001 for 'all', 007 born in "
                "Georgia, 013 born in another state, 019 native born abroad, "
                "025 foreign born) - the rate's denominator, repeated on each "
                "of the group's five attainment rows."
            ),
        },
        {
            "name": "num_adults_25_plus_moe",
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "Controlled estimate: the grand total (place_of_birth 'all') "
                "is fixed to official population estimates for Clarke County "
                "and Clarke County School District in 2022-2024, so the "
                "Census publishes no sampling error (annotation -555555555 in "
                "the source). Every place-of-birth subtotal margin is "
                "published."
            ),
            "description": (
                "90 percent margin of error for num_adults_25_plus, as "
                "published (integer). Never the headline metric."
            ),
        },
    ]


def _group_bronze_files() -> dict[tuple[int, str], list[Path]]:
    """Bronze files grouped by (vintage, level), batches in filename order."""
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
    return groups


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames: list[pl.DataFrame] = []
    for (vintage, level), paths in sorted(_group_bronze_files().items()):
        logger.info(f"Processing {level} {vintage}: {[p.name for p in paths]}")
        frames.append(transform_group(paths, vintage, level, manifest))

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (a pinned pull yields exactly one row per key and the
    # guard above proves it); the explicit sort_col keeps the dedup decision
    # documented per the standards.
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
            "Educational attainment by place of birth from the American "
            "Community Survey 5-year estimates (detailed table B06009, Place "
            "of Birth by Educational Attainment in the United States), for "
            "Georgia at state, county, school district, and census tract "
            "geography, vintages 2020-2024: the share of adults 25 and over "
            "at each of five education levels (less than high school through "
            "graduate/professional degree) among those born in Georgia, born "
            "in another state, native born abroad, and foreign born, with the "
            "underlying counts and 90 percent margins of error."
        ),
        title="Educational Attainment by Place of Birth (ACS)",
        summary=(
            "How education levels of adults 25 and over differ between "
            "residents born in Georgia, in other states, and abroad - ACS "
            "5-year estimates down to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B06009?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # ACS publishes no suppression markers: the only sentinel is the
        # controlled grand total's MOE, masked as known-bad and named above.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "immigrant education",
                "education of immigrants",
                "immigrants with degrees",
                "education by birthplace",
                "degrees by birthplace",
                "foreign-born education",
            ],
            "es": [
                "educación de inmigrantes",
                "nivel educativo inmigrantes",
                "inmigrantes con título",
                "escolaridad de inmigrantes",
                "estudios de extranjeros",
                "nivel educativo por origen",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("educational_attainment_by_nativity transform complete")


if __name__ == "__main__":
    main()
