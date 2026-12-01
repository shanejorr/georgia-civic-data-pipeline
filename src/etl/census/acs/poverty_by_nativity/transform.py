"""Transform ACS B17025 bronze into the poverty_by_nativity gold fact table.

One row per year x geography x citizenship_status x native_birthplace with
the derived `poverty_rate` (key metric: below-poverty / universe), its
derived MOE, and the numerator/denominator counts (+ their MOEs), at four
detail levels: state / county / district / tract. Single era: pinned-variable
API pull, identical cell ids and labels in every vintage (2020-2024, decision
D9), so no column-based era detection applies - schema drift hard-fails via
``require_columns`` instead. Measure-family verdict (structure doc): SINGLE
TOPIC - one event (a person's poverty status determination), one rate; the
below / at-or-above counts are its numerator and denominator components, the
nativity cells its subset hierarchy, and every MOE a same-event uncertainty
variant.

The two-categorical cross (the design decision this module owns)
----------------------------------------------------------------

B17025 is a tree: total -> below / at-or-above -> native (born in the U.S. /
born outside the U.S.) + foreign born (naturalized / not a citizen). The
poverty split becomes the metric family (below = numerator, below +
at-or-above = the group's universe = denominator); the nativity tree becomes
two categoricals, per the topic guidance of 2026-09-23 (which OVERRIDES the
structure doc's single seven-value ``nativity`` proposal):

- ``citizenship_status`` - the shared five-value vocabulary from
  ``_nativity.py`` (never edited here), served at native_birthplace = 'all'
  as a HIERARCHY, never a partition: all (001 block) = native (003/010) +
  foreign_born (006/013); foreign_born = naturalized (007/014) + noncitizen
  (008/015). Both identities are authored as quality checks on BOTH counts;
  summing the five values double-counts.
- ``native_birthplace`` - a TOPIC-LOCAL axis (``all`` / ``born_in_us`` /
  ``born_outside_us``) that preserves the native sub-split (004/011 vs
  005/012) without stretching the shared ``place_of_birth`` vocabulary, whose
  values (born_in_state / born_other_state / native_born_abroad) partition
  the native population by a different cut and cannot host these cells.
  Its non-'all' values exist ONLY under citizenship_status = 'native' (the
  source has no birthplace split for the foreign born, who are by definition
  born outside the U.S.); no other cross is published and no zero is ever
  fabricated for a cell the source does not have. native = born_in_us +
  born_outside_us is authored as a check, the sparse axis as a structural
  check, and the shape (7 rows per geography) as a completeness check.

The universe and its margin
---------------------------

Every group's universe is below + at-or-above, which the source publishes
as an exact partition (all six sums hold on every row of all 20 files,
re-verified 2026-09-23 before authoring the checks). For the six sub-group
rows the universe is that sum and its margin the Census sqrt-sum-of-squares
(``_acs.moe_sum`` under the zero-estimate rule; non-integer, so
``num_poverty_universe_moe`` is Float64 - unlike the served ``poverty``
topic, whose universe margins are all published integers). The 'all' row
uses the PUBLISHED total (B17025_001E, equal to 002 + 009) and its PUBLISHED
margin (001M): the total is not a controlled estimate, and deriving its
margin from the two poverty cells would overstate it roughly fourteen-fold
(state 2024: 1,959 published vs ~27,100 derived) because the below and
at-or-above cells partition a near-fixed total and are strongly negatively
correlated, which the quadrature approximation ignores. The at-or-above
count is not served (redundant: universe - below).

``poverty_rate_moe`` uses the Census ratio formula (``_acs.moe_ratio``,
addition-form fallback whenever the radicand is not positive so a zero
radicand never serves a 0.0 margin); a rate of exactly 0 or 1 takes the
Census 0%/100% model margin instead (``avg_weight=`` the vintage's pinned
``ACS5_AVERAGE_PERSON_WEIGHT_GA``; people with poverty status determined are
a person universe); a computed MOE > 1 is NULLed as
known-bad (§4b, recorded via ``manifest.record_masked``). A served margin is
therefore always > 0 (``poverty_rate_moe_positive_when_present``). The rate
co-null rule is enforced in both directions
(``poverty_rate_null_without_valid_components`` +
``poverty_rate_present_with_valid_components``), a margin never outlives its
rate (``poverty_rate_moe_null_when_rate_null``), and every served or masked
margin is recomputed from the served components
(``poverty_rate_moe_reconciles_with_components``).

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- Thirty value variables fit one API request, so each (vintage, level) is
  exactly one bronze file; a second batch file for the same group hard-fails
  rather than being silently ignored.
- Metric casts use ``strict=True`` deliberately (verified all-numeric source;
  a non-numeric cell is schema drift, not suppression).
- No ACS annotation sentinel appears in the source (structure doc: full
  sentinel-family scan, 0 hits; the total's 001M is a real margin), so no
  value is masked in 2020-2024 other than the rate-MOE rule above; the
  ``_acs.null_sentinels`` gate still runs on the RAW cells before any sum so
  a future vintage's sentinel is NULLed and recorded rather than leaking into
  a derived universe. A NULL count margin beside a present estimate would be
  a controlled estimate, never suppression.
- Published zeros are real (``zero_is_real=True``): small foreign-born and
  born-outside-the-U.S. cells are legitimately 0 with a positive margin, and
  a zero sub-group universe yields a NULL rate (no denominator). A zero
  estimate means no one in the group was sampled there - not proof there are
  none.
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).

Usage:
    uv run python -m src.etl.census.acs.poverty_by_nativity.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import NamedTuple

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.poverty_by_nativity.download import B17025_CELLS, VARIABLES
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

TOPIC = "poverty_by_nativity"
BRONZE_DIR = Path("data/bronze/census/acs/poverty_by_nativity")
GOLD_DIR = Path("data/gold/census/poverty_by_nativity")

FILE_RE = re.compile(
    r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    "native_birthplace",
    "poverty_rate",
    "poverty_rate_moe",
    "num_below_poverty",
    "num_below_poverty_moe",
    "num_poverty_universe",
    "num_poverty_universe_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "citizenship_status": pl.Utf8,
    "native_birthplace": pl.Utf8,
    "poverty_rate": pl.Float64,
    "poverty_rate_moe": pl.Float64,
    "num_below_poverty": pl.Int64,
    # Int64: the numerator margin is always a published integer.
    "num_below_poverty_moe": pl.Int64,
    "num_poverty_universe": pl.Int64,
    # Float64 on purpose: six of the seven rows derive the universe margin as
    # a square root (moe_sum); the published 001M is cast, never rounded.
    "num_poverty_universe_moe": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "poverty_rate",
    "poverty_rate_moe",
    "num_below_poverty",
    "num_below_poverty_moe",
    "num_poverty_universe",
    "num_poverty_universe_moe",
]
CATEGORICAL_COLUMNS = ["citizenship_status", "native_birthplace"]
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

# Topic-local native_birthplace vocabulary ('all' first, as every served
# enum). Pinned here, not in _nativity.py: it is B17025's own cut of the
# native population and no other served table carries it.
NATIVE_BIRTHPLACE_VALUES: tuple[str, ...] = ("all", "born_in_us", "born_outside_us")


class RowCells(NamedTuple):
    """The source cells composing one served row (ids without the E/M suffix)."""

    below: str  # numerator: income below poverty level
    above: str  # at or above poverty level (universe = below + above)
    universe: str | None  # the published group total, only where one exists


# The served row design: (citizenship_status, native_birthplace) -> source
# cells. Every row serves the published below count + margin; the universe is
# the published total where the source has one (the 'all' row, B17025_001)
# and otherwise below + above with a sqrt-sum-of-squares margin. 7 rows per
# geography; each of the 15 pinned cells feeds exactly one row.
ROW_CELLS: dict[tuple[str, str], RowCells] = {
    # citizenship_status hierarchy at native_birthplace = all
    ("all", "all"): RowCells("B17025_002", "B17025_009", "B17025_001"),
    ("native", "all"): RowCells("B17025_003", "B17025_010", None),
    ("foreign_born", "all"): RowCells("B17025_006", "B17025_013", None),
    ("naturalized", "all"): RowCells("B17025_007", "B17025_014", None),
    ("noncitizen", "all"): RowCells("B17025_008", "B17025_015", None),
    # native_birthplace partition of the native population
    ("native", "born_in_us"): RowCells("B17025_004", "B17025_011", None),
    ("native", "born_outside_us"): RowCells("B17025_005", "B17025_012", None),
}
assert len(ROW_CELLS) == 7

# The design must draw only from the pinned vocabularies and consume every
# pinned cell exactly once - a typo here would otherwise surface as an enum
# or require_columns failure at validation time, far from the cause.
assert {k[0] for k in ROW_CELLS} <= set(_nativity.CITIZENSHIP_STATUS_VALUES)
assert {k[1] for k in ROW_CELLS} <= set(NATIVE_BIRTHPLACE_VALUES)
_CELLS_USED = [c for cells in ROW_CELLS.values() for c in cells if c is not None]
assert sorted(_CELLS_USED) == sorted(B17025_CELLS), "row design != pinned cells"
assert len(_CELLS_USED) == len(set(_CELLS_USED)), "a cell feeds two rows"


def _variable_key(cells: RowCells) -> str:
    """Manifest key for one served row: its source cells in table order.

    Self-describing ("B17025_003+B17025_010"; the 'all' row also names the
    published total it draws its universe from) so both categorical maps
    stay 1:1 and the review sees exactly which cells landed on which row.
    """
    used = [c for c in (cells.universe, cells.below, cells.above) if c is not None]
    return "+".join(sorted(used))


# One manifest key per served row; the two maps below are built from it.
VARIABLE_KEYS = {key: _variable_key(cells) for key, cells in ROW_CELLS.items()}
assert len(set(VARIABLE_KEYS.values())) == len(ROW_CELLS), "manifest keys collide"

# Recorded on the manifest, one map per served categorical: manifest key ->
# value. Together they give the data review 100% coverage of which cells
# landed on which (citizenship_status, native_birthplace) row.
CITIZENSHIP_BY_CELLS = {VARIABLE_KEYS[k]: k[0] for k in ROW_CELLS}
BIRTHPLACE_BY_CELLS = {VARIABLE_KEYS[k]: k[1] for k in ROW_CELLS}

# Pivot helper reused by the row-shape checks: the geography grain.
_GEO = "year, county_fips, district_code, tract_geoid"
_STATE_ROW = "county_fips IS NULL AND district_code IS NULL AND tract_geoid IS NULL"


def _hierarchy_check(
    name: str, description: str, scope_sql: str, axis: str, total: str, parts: list[str]
) -> dict:
    """A pivot-style exact-sum check on BOTH counts for one hierarchy level.

    ``total = sum(parts)`` on ``num_below_poverty`` and ``num_poverty_universe``
    per year x geography, with the rows pinned by ``scope_sql`` (the other
    axis at its 'all' / 'native' value). NULL-guarded, no tolerance: the
    source publishes an exact partition and the universes are exact sums.
    """

    def _pivot(metric: str, alias: str) -> str:
        return ", ".join(
            f"MAX(CASE WHEN {axis} = '{v}' THEN {metric} END) AS {alias}_{i}"
            for i, v in enumerate([total, *parts])
        )

    def _violation(alias: str) -> str:
        cols = [f"{alias}_{i}" for i in range(len(parts) + 1)]
        guards = " AND ".join(f"{c} IS NOT NULL" for c in cols)
        return f"({guards} AND {cols[0]} <> {' + '.join(cols[1:])})"

    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, {_pivot('num_below_poverty', 'b')},"
            f"    {_pivot('num_poverty_universe', 'u')}"
            "  FROM {object}"
            f"  WHERE {scope_sql}"
            f"  GROUP BY {_GEO}"
            f") WHERE {_violation('b')} OR {_violation('u')}"
        ),
        "mustBe": 0,
    }


def _geography_sum_check(name: str, description: str, fk: str) -> dict:
    """County/tract rows sum EXACTLY to the state row on both counts.

    Per year x citizenship_status x native_birthplace (NULL-guarded).
    """
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, citizenship_status, native_birthplace,"
            f"    MAX(CASE WHEN {_STATE_ROW} THEN num_below_poverty END)"
            "      AS state_b,"
            f"    MAX(CASE WHEN {_STATE_ROW} THEN num_poverty_universe END)"
            "      AS state_u,"
            f"    SUM(CASE WHEN {fk} IS NOT NULL THEN num_below_poverty END)"
            "      AS sum_b,"
            f"    SUM(CASE WHEN {fk} IS NOT NULL THEN num_poverty_universe END)"
            "      AS sum_u,"
            f"    COUNT(CASE WHEN {fk} IS NOT NULL AND (num_below_poverty IS NULL"
            "          OR num_poverty_universe IS NULL) THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, citizenship_status, native_birthplace"
            ") WHERE state_b IS NOT NULL AND state_u IS NOT NULL AND null_parts = 0"
            "  AND sum_b IS NOT NULL AND sum_u IS NOT NULL"
            "  AND (sum_b <> state_b OR sum_u <> state_u)"
        ),
        "mustBe": 0,
    }


QUALITY_CHECKS = [
    _hierarchy_check(
        "all_equals_native_plus_foreign_born",
        "citizenship_status is a hierarchy, not a partition: at "
        "native_birthplace = 'all', the 'all' row's num_below_poverty and "
        "num_poverty_universe each equal native + foreign_born exactly per "
        "year x geography (B17025 cells 003 + 006 = 002 for the below count; "
        "the universes are exact sums of an exact partition, and the 'all' "
        "universe is the published total 001 = 002 + 009). NULL-guarded, no "
        "tolerance.",
        "native_birthplace = 'all'",
        "citizenship_status",
        "all",
        ["native", "foreign_born"],
    ),
    _hierarchy_check(
        "foreign_born_equals_naturalized_plus_noncitizen",
        "The second hierarchy level: at native_birthplace = 'all', the "
        "foreign_born row's num_below_poverty and num_poverty_universe each "
        "equal naturalized + noncitizen exactly per year x geography (cells "
        "007 + 008 = 006 below; 014 + 015 = 013 at or above). NULL-guarded, "
        "no tolerance.",
        "native_birthplace = 'all'",
        "citizenship_status",
        "foreign_born",
        ["naturalized", "noncitizen"],
    ),
    _hierarchy_check(
        "native_equals_born_in_us_plus_born_outside_us",
        "native_birthplace partitions the native population: at "
        "citizenship_status = 'native', the 'all' row's num_below_poverty and "
        "num_poverty_universe each equal born_in_us + born_outside_us exactly "
        "per year x geography (cells 004 + 005 = 003 below; 011 + 012 = 010 "
        "at or above). NULL-guarded, no tolerance.",
        "citizenship_status = 'native'",
        "native_birthplace",
        "all",
        ["born_in_us", "born_outside_us"],
    ),
    {
        "name": "sparse_axis_follows_the_cross_design",
        "description": (
            "Structural fact of the two-axis design: a non-'all' "
            "native_birthplace appears only with citizenship_status = "
            "'native'. The source splits birthplace for the native "
            "population only (the foreign born are by definition born "
            "outside the U.S.), so no other cross is published - never a "
            "fabricated zero for a cell the source does not have."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE native_birthplace <> 'all' AND citizenship_status <> 'native'"
        ),
        "mustBe": 0,
    },
    {
        "name": "seven_rows_per_geography",
        "description": (
            "Shape the hierarchy checks assume: every year x geography "
            "carries exactly seven rows (5 citizenship_status at "
            "native_birthplace 'all' + the 2 native birthplaces) and exactly "
            "one (all, all) total row with a non-NULL universe, so a missing "
            "or masked total surfaces as a failure instead of a silently "
            "skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(CASE WHEN citizenship_status = 'all'"
            "          AND native_birthplace = 'all'"
            "          AND num_poverty_universe IS NOT NULL THEN 1 END) AS n_total"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE n <> 7 OR n_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_reconciles_with_components",
        "description": (
            "poverty_rate equals num_below_poverty / num_poverty_universe "
            "(tolerance 1e-6; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE poverty_rate IS NOT NULL "
            "AND num_below_poverty IS NOT NULL "
            "AND num_poverty_universe IS NOT NULL "
            "AND num_poverty_universe > 0 "
            "AND ABS(poverty_rate - "
            "CAST(num_below_poverty AS DOUBLE) / num_poverty_universe) "
            "> 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_null_without_valid_components",
        "description": (
            "Co-null rule: a rate never exists without valid components - "
            "poverty_rate is NULL wherever the universe is zero/NULL or the "
            "below-poverty count is NULL (the transform's nulling rule, "
            "made enforceable at rest)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE (num_poverty_universe IS NULL "
            "OR num_poverty_universe = 0 "
            "OR num_below_poverty IS NULL) "
            "AND poverty_rate IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_present_with_valid_components",
        "description": (
            "Completeness direction of the co-null rule, which together with "
            "poverty_rate_null_without_valid_components makes it a "
            "biconditional: poverty_rate is NULL if and only if the universe "
            "is zero/NULL or the below-poverty count is NULL. A row with a "
            "positive universe and a present below count always carries a "
            "rate, so a regression that silently NULLs the key metric on "
            "valid rows fails here instead of passing every other check."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_poverty_universe IS NOT NULL "
            "AND num_poverty_universe > 0 "
            "AND num_below_poverty IS NOT NULL "
            "AND poverty_rate IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_moe_null_when_rate_null",
        "description": (
            "A margin never exists without its rate: poverty_rate_moe is "
            "NULL wherever poverty_rate is NULL (empty universe). The "
            "converse is not an invariant - a served rate carries a NULL "
            "margin when the derived margin exceeded 1.0 (the known-bad "
            "mask; see poverty_rate_moe_reconciles_with_components)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE poverty_rate IS NULL AND poverty_rate_moe IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_moe_reconciles_with_components",
        "description": (
            "poverty_rate_moe equals the Census ratio formula recomputed from "
            "the served components (_acs.moe_ratio): with p = "
            "num_below_poverty / num_poverty_universe, a rate of exactly 0 "
            "or 1 (below = 0 or below = universe) takes the Census 0%/100% "
            "model 1.645 * sqrt(R * (1 - R) * AW / universe) with R = "
            "min(2.3 * AW / universe, 0.5) and AW the vintage's pinned "
            "Georgia average weight (a CASE on year); otherwise the addition "
            "form sqrt(MOE_below^2 + p^2 * MOE_universe^2) / universe when "
            "the exact-product test MOE_below * universe <= below * "
            "MOE_universe holds (radicand not positive), else the "
            "subtraction form. A "
            "served margin must match within 1e-9; a NULL margin on a "
            "rateable row is allowed only where the recomputed value exceeds "
            "1.0 (the known-bad mask). Rows with an empty universe or a NULL "
            "component are out of scope (covered by the co-null checks). "
            "Mirrors the shared helper: if _acs.moe_ratio's branch rule "
            "changes, re-author this check in the same change."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT poverty_rate_moe,"
            "    CASE WHEN num_below_poverty = 0"
            "              OR num_below_poverty = num_poverty_universe"
            f"     THEN {_acs.moe_boundary_proportion_sql('num_poverty_universe')}"
            "      WHEN CAST(num_below_poverty_moe AS DOUBLE)"
            "              * num_poverty_universe"
            "              <= CAST(num_below_poverty AS DOUBLE)"
            "              * num_poverty_universe_moe"
            "      THEN SQRT(POWER(CAST(num_below_poverty_moe AS DOUBLE), 2)"
            "        + POWER(CAST(num_below_poverty AS DOUBLE)"
            "                / num_poverty_universe, 2)"
            "        * POWER(num_poverty_universe_moe, 2))"
            "        / num_poverty_universe"
            "      ELSE SQRT(GREATEST("
            "        POWER(CAST(num_below_poverty_moe AS DOUBLE), 2)"
            "        - POWER(CAST(num_below_poverty AS DOUBLE)"
            "                / num_poverty_universe, 2)"
            "        * POWER(num_poverty_universe_moe, 2), 0))"
            "        / num_poverty_universe"
            "    END AS expected_moe"
            "  FROM {object}"
            "  WHERE num_poverty_universe IS NOT NULL"
            "    AND num_poverty_universe > 0"
            "    AND num_below_poverty IS NOT NULL"
            "    AND num_below_poverty_moe IS NOT NULL"
            "    AND num_poverty_universe_moe IS NOT NULL"
            ") WHERE (poverty_rate_moe IS NOT NULL"
            "         AND ABS(poverty_rate_moe - expected_moe) > 0.000000001)"
            "    OR (poverty_rate_moe IS NULL AND expected_moe <= 0.999999999)"
        ),
        "mustBe": 0,
    },
    {
        "name": "below_poverty_within_universe",
        "description": (
            "The below-poverty count never exceeds the poverty universe "
            "(strict subset invariant: the universe is below + at-or-above)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_below_poverty IS NOT NULL "
            "AND num_poverty_universe IS NOT NULL "
            "AND num_below_poverty > num_poverty_universe"
        ),
        "mustBe": 0,
    },
    {
        "name": "poverty_rate_moe_positive_when_present",
        "description": (
            "A served poverty_rate_moe is strictly positive. The Census "
            "ratio formula's subtraction form returns exactly 0 when the "
            "numerator equals the denominator with equal margins (a zero "
            "radicand - e.g. a one-person tract cell), which would assert "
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
            "WHERE poverty_rate_moe IS NOT NULL AND poverty_rate_moe <= 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "count_moe_present_for_every_estimate",
        "description": (
            "Co-null rule: B17025 carries no annotation sentinel in vintages "
            "2020-2024 (no controlled or suppressed cells; even the total's "
            "margin is published), so every served count has a margin - the "
            "published below-poverty margin, the published total margin on "
            "the (all, all) row, or the NULL-propagating derived universe "
            "margin elsewhere. A NULL count margin beside a present estimate "
            "means a new sentinel in a future vintage (a controlled estimate) "
            "and must be looked at, not passed."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE (num_below_poverty IS NOT NULL"
            "        AND num_below_poverty_moe IS NULL)"
            "    OR (num_poverty_universe IS NOT NULL"
            "        AND num_poverty_universe_moe IS NULL)"
        ),
        "mustBe": 0,
    },
    _geography_sum_check(
        "county_rows_sum_to_state",
        "Geographic additivity: for every year x citizenship_status x "
        "native_birthplace the 159 county rows' num_below_poverty and "
        "num_poverty_universe sum exactly to the state row - ACS counts at "
        "nested geographies of one vintage come from the same weighted "
        "microdata. A dropped or duplicated county or a mis-assembled FIPS "
        "breaks this. District rows are excluded on purpose: the two "
        "Census-only SDUs are dropped, so district rows are not additive to "
        "the state (NULL-guarded).",
        "county_fips",
    ),
    _geography_sum_check(
        "tract_rows_sum_to_state",
        "Geographic additivity at tract grain: for every year x "
        "citizenship_status x native_birthplace the 2,796 tract rows' "
        "num_below_poverty and num_poverty_universe sum exactly to the state "
        "row (the 2020-vintage tracts tile the state). A dropped or "
        "duplicated tract or a mis-assembled GEOID breaks this (NULL-guarded).",
        "tract_geoid",
    ),
    {
        "name": "district_rows_nest_within_state",
        "description": (
            "Geographic nesting at district grain: for every year x "
            "citizenship_status x native_birthplace the 180 served district "
            "rows' num_below_poverty and num_poverty_universe each sum to AT "
            "MOST the state row. District rows are not exactly additive on "
            "purpose - the two Census-only SDUs (Fort Stewart 00003, "
            "Remainder of Georgia 99999) are dropped, and their residents "
            "are the whole gap. Three bounds, all NULL-guarded: (1) no "
            "district sum exceeds the state (a mis-joined SDU map - a "
            "charter or second code receiving a host SDU's estimates, or a "
            "duplicated SDU row); (2) the (all, all) universe gap is under 1 "
            "percent of the state (0.16-0.20 percent in 2020-2024; more "
            "means a standard district was silently dropped - the SDU drop "
            "cap tolerates up to 5); (3) every other row's gap on either "
            "count is at most that (all, all) universe gap, the exact bound "
            "on what the dropped SDUs can hold. A flat 1 percent per row "
            "would fail legitimately: the dropped SDUs hold 0.8-1.2 percent "
            "of the small native-born-outside-the-U.S. below-poverty cell "
            "(mostly the Remainder pseudo-entry), yet only ~180 people."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT *,"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            "          AND native_birthplace = 'all'"
            "          THEN state_u - sum_u END) OVER (PARTITION BY year)"
            "      AS total_gap,"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            "          AND native_birthplace = 'all'"
            "          THEN state_u END) OVER (PARTITION BY year) AS total_state"
            "  FROM ("
            "    SELECT year, citizenship_status, native_birthplace,"
            f"      MAX(CASE WHEN {_STATE_ROW} THEN num_below_poverty END)"
            "        AS state_b,"
            f"      MAX(CASE WHEN {_STATE_ROW} THEN num_poverty_universe END)"
            "        AS state_u,"
            "      SUM(CASE WHEN district_code IS NOT NULL"
            "            THEN num_below_poverty END) AS sum_b,"
            "      SUM(CASE WHEN district_code IS NOT NULL"
            "            THEN num_poverty_universe END) AS sum_u,"
            "      COUNT(CASE WHEN district_code IS NOT NULL"
            "            AND (num_below_poverty IS NULL"
            "                 OR num_poverty_universe IS NULL) THEN 1 END)"
            "        AS null_parts"
            "    FROM {object}"
            "    GROUP BY year, citizenship_status, native_birthplace"
            "  )"
            ") WHERE state_b IS NOT NULL AND state_u IS NOT NULL AND null_parts = 0"
            "  AND sum_b IS NOT NULL AND sum_u IS NOT NULL"
            "  AND total_gap IS NOT NULL AND total_state IS NOT NULL"
            "  AND (sum_b > state_b OR sum_u > state_u"
            "       OR total_gap > 0.01 * total_state"
            "       OR (state_b - sum_b) > total_gap"
            "       OR (state_u - sum_u) > total_gap)"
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
# the hierarchy, the sparse axis, the universe scoping - must lead.
LIMITATIONS = _acs.compose_limitations(
    "citizenship_status is a hierarchy, not a partition: all = native + "
    "foreign_born and foreign_born = naturalized + noncitizen, so never sum "
    "across it. native_birthplace values other than 'all' exist only under "
    "citizenship_status 'native', where born_in_us + born_outside_us "
    "partition the native population (the foreign born are by definition "
    "born outside the U.S., so the source publishes no such split for them); "
    "under any other citizenship_status the only native_birthplace row is "
    "'all'. Universe: the population for whom poverty status is determined, "
    "which excludes institutionalized people, military group quarters, "
    "college dormitories, and unrelated individuals under 15 - so the 'all' "
    "universe is smaller than the total population (10,679,691 vs 10,940,407 "
    "in population_by_race for 2024) and is material in counties with large "
    "institutional or campus populations. Published zeros are real "
    "estimates, not suppression: small foreign-born and born-outside-the-"
    "U.S. cells in rural counties and many tracts are 0 with a positive "
    "margin, and a NULL poverty_rate at tract grain almost always means the "
    "group's poverty universe is estimated at 0 there: no one in the group "
    "was sampled, which is not proof there are none - a zero estimate "
    "carries a margin of error like any other. Each group's universe is its "
    "below-poverty plus at-or-above-"
    "poverty count, an exact partition in the source; the six sub-group "
    "universe margins are derived with the Census sqrt-sum-of-squares "
    "approximation (non-integer, served as a float), while the 'all' row "
    "serves the published total and its published margin, which is far "
    "tighter than a derived one because the two poverty cells partition a "
    "near-fixed total. poverty_rate_moe is derived from the count margins "
    "with the Census ratio formula (addition-form fallback whenever the "
    "subtraction form's radicand is not positive, so a served margin is "
    "never zero; a 0 or 100 percent rate takes the Census's own model margin "
    "for such estimates); a degenerate small-sample margin above 1.0 is set "
    "to NULL. "
    "ACS poverty is NOT the same construct as GOSA's 'economically "
    "disadvantaged' (a program-eligibility flag) - related, not equivalent. "
    "The ACS asks citizenship, not legal status: noncitizen covers lawful "
    "permanent residents, temporary visa holders, humanitarian migrants, and "
    "unauthorized migrants alike. No annotation sentinel appears in vintages "
    "2020-2024, so no count is masked; a NULL count margin beside a present "
    "estimate would be a controlled estimate, never suppression."
)


def _row_frame(
    df: pl.DataFrame, vintage: int, key: tuple[str, str], cells: RowCells
) -> pl.DataFrame:
    """One served (citizenship_status, native_birthplace) row per geography.

    The below count + margin are published. The universe is the published
    total where the source has one (the 'all' row) and otherwise the
    NULL-propagating sum below + above (never a NULL-skipping horizontal
    sum: a masked member must NULL the sum) with the Census
    sqrt-sum-of-squares margin under the zero-estimate rule.
    """
    citizenship, birthplace = key
    if cells.universe is None:
        universe = pl.col(f"{cells.below}E") + pl.col(f"{cells.above}E")
        universe_moe = _acs.moe_sum(
            f"{cells.below}M",
            f"{cells.above}M",
            estimates=[f"{cells.below}E", f"{cells.above}E"],
        )
    else:
        universe = pl.col(f"{cells.universe}E")
        universe_moe = pl.col(f"{cells.universe}M").cast(pl.Float64)
    return df.select(
        pl.lit(vintage, dtype=pl.Int32).alias("year"),
        pl.col("county_fips"),
        pl.col("district_code"),
        pl.col("tract_geoid"),
        pl.lit(VARIABLE_KEYS[key]).alias("_variable"),
        pl.lit(citizenship).alias("citizenship_status"),
        pl.lit(birthplace).alias("native_birthplace"),
        pl.col(f"{cells.below}E").alias("num_below_poverty"),
        pl.col(f"{cells.below}M").alias("num_below_poverty_moe"),
        universe.alias("num_poverty_universe"),
        universe_moe.alias("num_poverty_universe_moe"),
        pl.col("detail_level"),
    )


def transform_file(path: Path, vintage: int, level: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """One bronze file -> the seven tidy rows per geography, rate derived."""
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, "acs5", df.height, df.columns)
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, list(VARIABLES), path.name)

    # Cast the raw cells first (strict=True on purpose - see the module
    # docstring) and NULL any annotation sentinel BEFORE any sum, so a masked
    # member can never leak into a derived universe and the masks are
    # recorded against the bronze cell census, before the SDU drop.
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    long = pl.concat(
        [_row_frame(df, vintage, key, cells) for key, cells in ROW_CELLS.items()]
    )
    for column, map_dict in (
        ("citizenship_status", CITIZENSHIP_BY_CELLS),
        ("native_birthplace", BIRTHPLACE_BY_CELLS),
    ):
        manifest.record_categorical(
            column=column,
            map_dict=map_dict,
            bronze_series=long["_variable"],
            gold_series=long[column],
        )
    long = long.drop("_variable")

    # Derive the rate + its MOE from the cleaned components so a masked
    # component can never fabricate a rate; NULL when the universe is 0.
    num = pl.col("num_below_poverty").cast(pl.Float64)
    den = pl.col("num_poverty_universe").cast(pl.Float64)
    long = long.with_columns(
        pl.when(den.is_null() | (den == 0) | num.is_null())
        .then(None)
        .otherwise(num / den)
        .alias("poverty_rate"),
        _acs.moe_ratio(
            num,
            den,
            pl.col("num_below_poverty_moe").cast(pl.Float64),
            pl.col("num_poverty_universe_moe"),
            avg_weight=_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage],
        ).alias("poverty_rate_moe"),
    )
    # §4b: a derived rate margin above 1.0 is impossible on a [0,1] scale
    # (degenerate small-sample cell) - NULLed + recorded, row kept.
    return _acs.null_moe_over_one(long, ["poverty_rate_moe"], manifest, vintage)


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
        _categorical_column(
            "citizenship_status",
            _nativity.CITIZENSHIP_STATUS_VALUES,
            _nativity.CITIZENSHIP_STATUS_DESCRIPTION
            + " In this topic the universe is the population for whom "
            "poverty status is determined (B17025), and the five values are "
            "served at native_birthplace = 'all'; only 'native' additionally "
            "splits by native_birthplace.",
            "foreign_born",
            "Native vs foreign born, and the foreign born by citizenship; "
            "a hierarchy, never summed.",
        ),
        _categorical_column(
            "native_birthplace",
            NATIVE_BIRTHPLACE_VALUES,
            "Where the native-born population was born (topic-local axis "
            "from B17025): born_in_us = born in one of the 50 states or the "
            "District of Columbia; born_outside_us = born in Puerto Rico or "
            "a U.S. Island Area, or abroad to at least one U.S.-citizen "
            "parent. A partition of the native population: native = "
            "born_in_us + born_outside_us. 'all' is the total for the "
            "citizenship_status row and is the default pin. Values other "
            "than 'all' exist only under citizenship_status = 'native' - the "
            "foreign born are by definition born outside the U.S., so the "
            "source publishes no birthplace split for them and no such row "
            "is served. Not the shared place_of_birth axis (which splits the "
            "native born by state of birth).",
            "born_in_us",
            "Whether native-born residents were born in the U.S. or "
            "abroad as citizens; pin citizenship_status to 'native' to use it.",
        ),
        {
            "name": "poverty_rate",
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "example": 0.1339,
            "short_description": (
                "Share of the nativity group below the federal poverty line."
            ),
            "description": (
                "People below the federal poverty line as a share of those "
                "in the nativity / citizenship group with poverty status "
                "determined (0-1), derived as num_below_poverty / "
                "num_poverty_universe. NULL when the group's universe "
                "estimate is 0 in the geography: no one in the group was "
                "sampled there, which is not proof there are none (and not "
                "suppression). "
                "Not the same construct as school data's 'economically "
                "disadvantaged'."
            ),
        },
        {
            "name": "poverty_rate_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": (
                "No margin derivable: a component margin was masked, the "
                "universe is zero, or the derived margin exceeded 1.0 "
                "(degenerate small-sample cell, e.g. a one-person cell whose "
                "numerator equals its denominator; a 0 or 100 percent rate's "
                "model margin exceeds 1.0 only on a universe of 12 people or "
                "fewer)."
            ),
            "description": (
                "90 percent margin of error for poverty_rate, derived from "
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
            "name": "num_below_poverty",
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "example": 1430012,
            "null_meaning": (
                "NULL means the Census published an annotation code instead "
                "of an estimate for this cell (suppressed or inapplicable); "
                "no estimate is masked in vintages 2020-2024 - the source "
                "carries no sentinel at all."
            ),
            "description": (
                "People in the nativity / citizenship group with income "
                "below the poverty level in the past 12 months (the "
                "published B17025 below-poverty cell) - the rate's "
                "numerator. Published zeros are real."
            ),
        },
        {
            "name": "num_below_poverty_moe",
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "Controlled estimate: the Census fixed the value and "
                "publishes no sampling error for it (annotation -555555555 "
                "in the source). Every margin is present in vintages "
                "2020-2024."
            ),
            "description": (
                "90 percent margin of error for num_below_poverty, as "
                "published (integer). Never the headline metric."
            ),
        },
        {
            "name": "num_poverty_universe",
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 10679691,
            "null_meaning": (
                "NULL means a component cell (below or at-or-above poverty) "
                "carried an annotation code in the source; none does in "
                "vintages 2020-2024."
            ),
            "description": (
                "Population in the nativity / citizenship group for whom "
                "poverty status is determined - the rate's denominator. The "
                "published total (B17025_001) on the (all, all) row; the "
                "exact sum of the group's below-poverty and at-or-above-"
                "poverty cells elsewhere. Excludes institutionalized people, "
                "military group quarters, college dormitories, and unrelated "
                "individuals under 15, so it is smaller than the total "
                "population."
            ),
        },
        {
            "name": "num_poverty_universe_moe",
            "type": "float64",
            "unit": "count",
            "null_meaning": (
                "Controlled estimate or masked component: the published "
                "total's margin carried an annotation code, or one of the "
                "two summed cells' margins did (the derived margin "
                "NULL-propagates). Every margin is present in vintages "
                "2020-2024."
            ),
            "description": (
                "90 percent margin of error for num_poverty_universe. The "
                "published total margin (B17025_001M, cast to float, never "
                "rounded) on the (all, all) row; on the six sub-group rows "
                "the Census sqrt-sum-of-squares approximation over the "
                "below-poverty and at-or-above-poverty cell margins under "
                "the zero-estimate rule (non-integer). Never the headline "
                "metric."
            ),
        },
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # One file per (vintage, level): the thirty pinned variables fit a single
    # request. A second batch for the same group would need a geography join
    # this transform does not implement - fail loudly rather than drop it.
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
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="num_poverty_universe"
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
            "Poverty status by nativity and citizenship from the American "
            "Community Survey 5-year estimates (detailed table B17025, "
            "Poverty Status in the Past 12 Months by Nativity), for Georgia "
            "at state, county, school district, and census tract geography, "
            "vintages 2020-2024: the share of people below the federal "
            "poverty line among the native born (born in the U.S. vs born "
            "outside it), the foreign born, naturalized citizens, and "
            "noncitizens, with the underlying counts and 90 percent margins "
            "of error."
        ),
        title="Poverty by Nativity and Citizenship (ACS)",
        summary=(
            "How poverty rates differ between native-born residents, "
            "naturalized citizens, and noncitizens in each Georgia community "
            "- ACS 5-year estimates down to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B17025?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        dependent_filters=[
            {
                "primary": "citizenship_status",
                "dependent": "native_birthplace",
                "note": (
                    "native_birthplace values other than 'all' exist only "
                    "under citizenship_status 'native' - pin "
                    "citizenship_status to 'native' before breaking down by "
                    "birthplace; under the default 'all' pin the only "
                    "native_birthplace row is 'all'."
                ),
            },
        ],
        default_detail="counties",
        # ACS publishes no suppression markers and this table carries no
        # annotation sentinel at all in 2020-2024; zeros are real estimates.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[_nativity.CITIZENSHIP_STATUS_NON_ADDITIVE],
        search_aliases={
            "en": [
                "poverty",
                "poor",
                "immigrant poverty",
                "poor immigrants",
                "immigrants in poverty",
                "noncitizen poverty",
                "poverty by citizenship",
                "born abroad poverty",
            ],
            "es": [
                "pobreza",
                "pobre",
                "pobreza de inmigrantes",
                "inmigrantes pobres",
                "pobreza por ciudadanía",
                "no ciudadanos pobres",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("poverty_by_nativity transform complete")


if __name__ == "__main__":
    main()
