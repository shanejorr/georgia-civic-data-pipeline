"""Transform ACS B05009 bronze into the children_of_immigrants gold fact table.

One row per year x geography x age_band x living_arrangement x
parent_nativity x parent_nativity_detail x child_nativity with
`children_count` (key metric - a headcount topic) and its 90%% MOE
sibling, at four detail levels: state / county / district / tract. Single
era: pinned-variable API pull, identical cell ids in every vintage
(2020-2024, decision D9), so no column-based era detection applies - schema
drift hard-fails via ``require_columns`` instead.
Measure-family verdict (structure doc): SINGLE TOPIC - every cell is a
headcount of own children under 18 in families and subfamilies; the
subtotals are its subset hierarchy and the MOE its same-event uncertainty
variant.

The five-categorical cross (the design decision this module owns)
-----------------------------------------------------------------

B05009 nests age band > living arrangement > TWO interleaved partitions of
the same subtotal: the child's own nativity (004/005 under 003) and the
parents' nativity (006/007/010 under 003), with the child's nativity split
published again inside each foreign-born-parent cell (008/009, 011/012). A
flat categorical mixing the two partitions would double-count, so they are
served as two categoricals - ``parent_nativity`` x ``child_nativity`` - each
a complete breakdown of its subtotal when the other is pinned to ``all``:

- ``age_band`` (all / under_6 / 6_17) and ``living_arrangement`` (all /
  two_parents / one_parent): the subtotal axes. 001, 002, 020 are the
  published subtotals; every other age-'all' or arrangement-'all' row is
  DERIVED as the exact sum of published cells (see below).
- ``parent_nativity`` is served as the collapsed pair that is defined in
  BOTH living arrangements: ``any_foreign_born_parent`` (= 007 + 010 under
  two parents; = 017 under one parent) vs ``no_foreign_born_parent`` (= 006;
  = 016). "Children with at least one foreign-born parent" is the headline
  measure of the topic.
- ``parent_nativity_detail`` (contract 1.1.0, additive) serves the two-parent
  detail that any_foreign_born_parent collapses: ``both_foreign_born`` (007;
  025 for 6-17) vs ``one_native_one_foreign_born`` (010; 028), each with its
  child-nativity split (008/009, 011/012; 026/027, 029/030). It is nested
  under (living_arrangement = two_parents, parent_nativity =
  any_foreign_born_parent) - the only place the source splits it (a lone
  parent is simply foreign-born, cell 017) - the way child_nativity is
  absent under no_foreign_born_parent: every other row carries 'all', and no
  row is fabricated at living_arrangement 'all' (it would not partition the
  any_foreign_born_parent subtotal there, which also counts 017/035). The
  age_band 'all' detail rows are one-step sums (007 + 025, ...).
- ``child_nativity`` (all / native / foreign_born) is published under
  parent_nativity ``all`` (004/005, 014/015, ...) and under the foreign-born-
  parent cells (008+011 / 009+012 under two parents, 018 / 019 under one
  parent). The source has NO child-nativity split under both-parents-native
  (006/024) or native-parent (016/034), so under ``no_foreign_born_parent``
  the only served row is child_nativity ``all``: the split is derivable by
  subtraction (004 - 008 - 011 ...) but a difference of estimates is a cell
  the Census chose not to tabulate, and its margin would dwarf the tiny
  estimate at tract grain - so no such row is fabricated (judgment item).

**Derived rollups.** Every served row is either one published cell or the
exact ONE-STEP sum of published cells, with the Census sqrt-sum-of-squares
margin under the zero-estimate rule (``_acs.moe_sum`` with ``estimates=``).
One-step matters: the zero-cell rule is not associative, so a rollup is
always summed directly from its published member cells, never from other
derived rows. 81 rows per geography: 37 published cells served as-is (the
three subtotals + the 34 finest-level cells, the two-parent detail included)
and 44 derived sums. The headline "children with at least one foreign-born
parent, all ages, all arrangements" is such a sum (007 + 010 + 017 + 025 +
028 + 035 = 544,777 in Georgia 2024, the structure doc's figure); without it
the Data Explorer's default pins (every axis at 'all') could show nothing.
The manifest records each served row's member cells for the review.

**The overlap.** parent_nativity and child_nativity are two partitions of the
same children: (arr, all, native) + (arr, all, foreign_born) = (arr, all,
all) = (arr, any_fbp, all) + (arr, no_fbp, all). Consumers reading one axis
at a time never double-count; consumers adding across both axes do. Both
identities are authored as quality checks.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- Each (vintage, level) is split across two request batches (cells 001-024
  and 025-037) that repeat NAME and the geography columns; the shared
  ``_acs.merge_batches`` joins them 1:1 on the geography components (never
  by row position) and hard-fails on a lost row, a NAME mismatch, or a batch
  count other than two.
- Metric casts use ``strict=True`` deliberately (verified all-numeric source;
  a non-numeric cell is schema drift, not suppression).
- B05009 publishes NO annotation sentinels in vintages 2020-2024 (structure
  doc: full sentinel-family scan, zero hits). ``_acs.null_sentinels`` still
  runs on the raw cells before any sum so a future sentinel could never leak
  into a derived row; a NULL margin anywhere fails the ``no_null_margins``
  quality check on purpose (it must be looked at, not passed).
- ``children_count_moe`` is Float64 on purpose: derived margins are square
  roots; published margins are cast, never rounded.
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).

Usage:
    uv run python -m src.etl.census.acs.children_of_immigrants.transform
"""

from __future__ import annotations

import functools
import logging
import operator
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.children_of_immigrants.download import LABEL_BY_CELL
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

TOPIC = "children_of_immigrants"
BRONZE_DIR = Path("data/bronze/census/acs/children_of_immigrants")
GOLD_DIR = Path("data/gold/census/children_of_immigrants")

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "age_band",
    "living_arrangement",
    "parent_nativity",
    "parent_nativity_detail",
    "child_nativity",
    "children_count",
    "children_count_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "age_band": pl.Utf8,
    "living_arrangement": pl.Utf8,
    "parent_nativity": pl.Utf8,
    "parent_nativity_detail": pl.Utf8,
    "child_nativity": pl.Utf8,
    "children_count": pl.Int64,
    # Float64 on purpose: derived rollup margins are square roots (moe_sum);
    # published margins are cast, never rounded.
    "children_count_moe": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["children_count", "children_count_moe"]
CATEGORICAL_COLUMNS = [
    "age_band",
    "living_arrangement",
    "parent_nativity",
    "parent_nativity_detail",
    "child_nativity",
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

# Every pinned cell, estimate + MOE (74 value variables across two batches).
VARIABLES: tuple[str, ...] = tuple(
    f"{cell}{suffix}" for cell in LABEL_BY_CELL for suffix in ("E", "M")
)

# Served vocabularies, 'all' first as every served enum. Topic-local: the
# axes are child and parent nativity, not the shared _nativity.py pair.
AGE_BAND_VALUES: tuple[str, ...] = ("all", "under_6", "6_17")
LIVING_ARRANGEMENT_VALUES: tuple[str, ...] = ("all", "two_parents", "one_parent")
PARENT_NATIVITY_VALUES: tuple[str, ...] = (
    "all",
    "any_foreign_born_parent",
    "no_foreign_born_parent",
)
CHILD_NATIVITY_VALUES: tuple[str, ...] = ("all", "native", "foreign_born")
# The two-parent split of any_foreign_born_parent (contract 1.1.0).
PARENT_NATIVITY_DETAIL_VALUES: tuple[str, ...] = (
    "all",
    "both_foreign_born",
    "one_native_one_foreign_born",
)
# The only (living_arrangement, parent_nativity) the detail splits.
DETAIL_PARENT: tuple[str, str] = ("two_parents", "any_foreign_born_parent")

# The finest-level design for the under-6 block, keyed by (living_arrangement,
# parent_nativity, parent_nativity_detail, child_nativity) -> B05009 cell
# NUMBERS. A one-cell entry serves the published cell; a two-cell entry
# (two-parent any_foreign_born_parent at detail 'all' = both-foreign-born +
# one-of-each) is a derived sum. The 6-17 block is the same tree with every
# cell number offset by 18 (021-037 mirror 003-019 exactly, per the
# structure doc's cell table).
_UNDER_6_LEAVES: dict[tuple[str, str, str, str], tuple[int, ...]] = {
    ("two_parents", "all", "all", "all"): (3,),
    ("two_parents", "all", "all", "native"): (4,),
    ("two_parents", "all", "all", "foreign_born"): (5,),
    ("two_parents", "no_foreign_born_parent", "all", "all"): (6,),
    ("two_parents", "any_foreign_born_parent", "all", "all"): (7, 10),
    ("two_parents", "any_foreign_born_parent", "all", "native"): (8, 11),
    ("two_parents", "any_foreign_born_parent", "all", "foreign_born"): (9, 12),
    ("two_parents", "any_foreign_born_parent", "both_foreign_born", "all"): (7,),
    ("two_parents", "any_foreign_born_parent", "both_foreign_born", "native"): (8,),
    (
        "two_parents",
        "any_foreign_born_parent",
        "both_foreign_born",
        "foreign_born",
    ): (9,),
    (
        "two_parents",
        "any_foreign_born_parent",
        "one_native_one_foreign_born",
        "all",
    ): (10,),
    (
        "two_parents",
        "any_foreign_born_parent",
        "one_native_one_foreign_born",
        "native",
    ): (11,),
    (
        "two_parents",
        "any_foreign_born_parent",
        "one_native_one_foreign_born",
        "foreign_born",
    ): (12,),
    ("one_parent", "all", "all", "all"): (13,),
    ("one_parent", "all", "all", "native"): (14,),
    ("one_parent", "all", "all", "foreign_born"): (15,),
    ("one_parent", "no_foreign_born_parent", "all", "all"): (16,),
    ("one_parent", "any_foreign_born_parent", "all", "all"): (17,),
    ("one_parent", "any_foreign_born_parent", "all", "native"): (18,),
    ("one_parent", "any_foreign_born_parent", "all", "foreign_born"): (19,),
}
_AGE_BLOCK_OFFSET = {"under_6": 0, "6_17": 18}

# Finest-level (age x arrangement) rows -> published cell ids.
LEAF_CELLS: dict[tuple[str, str, str, str, str], tuple[str, ...]] = {
    (age, arr, pn, pnd, cn): tuple(f"B05009_{n + offset:03d}" for n in nums)
    for age, offset in _AGE_BLOCK_OFFSET.items()
    for (arr, pn, pnd, cn), nums in _UNDER_6_LEAVES.items()
}

# The three subtotals the source publishes directly at an 'all' axis value:
# served from the published cell (published margin), never re-summed.
PUBLISHED_SUBTOTALS: dict[tuple[str, str, str, str, str], tuple[str, ...]] = {
    ("all", "all", "all", "all", "all"): ("B05009_001",),
    ("under_6", "all", "all", "all", "all"): ("B05009_002",),
    ("6_17", "all", "all", "all", "all"): ("B05009_020",),
}


def _build_row_cells() -> dict[tuple[str, str, str, str, str], tuple[str, ...]]:
    """The served row design: every (age, arrangement, parent, detail, child) -> cells.

    A rollup over age_band and/or living_arrangement is the ONE-STEP union
    of its finest-level member cells (never a sum of other derived rows -
    the zero-cell MOE rule is not associative). Under no_foreign_born_parent
    only child_nativity 'all' exists (the source has no such split), and a
    parent_nativity_detail other than 'all' exists only under two_parents x
    any_foreign_born_parent (the only place the source splits it).
    """
    rows: dict[tuple[str, str, str, str, str], tuple[str, ...]] = {}
    for age in AGE_BAND_VALUES:
        for arr in LIVING_ARRANGEMENT_VALUES:
            for pn in PARENT_NATIVITY_VALUES:
                for pnd in PARENT_NATIVITY_DETAIL_VALUES:
                    for cn in CHILD_NATIVITY_VALUES:
                        key = (age, arr, pn, pnd, cn)
                        if pn == "no_foreign_born_parent" and cn != "all":
                            continue
                        if pnd != "all" and (arr, pn) != DETAIL_PARENT:
                            continue
                        if key in PUBLISHED_SUBTOTALS:
                            rows[key] = PUBLISHED_SUBTOTALS[key]
                            continue
                        ages = AGE_BAND_VALUES[1:] if age == "all" else (age,)
                        arrs = LIVING_ARRANGEMENT_VALUES[1:] if arr == "all" else (arr,)
                        rows[key] = tuple(
                            cell
                            for a in ages
                            for r in arrs
                            for cell in LEAF_CELLS[(a, r, pn, pnd, cn)]
                        )
    return rows


ROW_CELLS = _build_row_cells()
ROWS_PER_GEOGRAPHY = len(ROW_CELLS)
assert ROWS_PER_GEOGRAPHY == 81
# Every row has a distinct cell composition, so the joined cell list is a
# collision-free manifest key (no "@axis" suffix needed, unlike B05002).
assert len({cells for cells in ROW_CELLS.values()}) == ROWS_PER_GEOGRAPHY
# Every pinned cell lands in at least one served row (none silently unused).
assert {c for cells in ROW_CELLS.values() for c in cells} == set(LABEL_BY_CELL)
PUBLISHED_ROWS = sum(1 for cells in ROW_CELLS.values() if len(cells) == 1)
DERIVED_ROWS = ROWS_PER_GEOGRAPHY - PUBLISHED_ROWS
assert (PUBLISHED_ROWS, DERIVED_ROWS) == (37, 44)

# One manifest key per served row: its member cells joined with '+'.
VARIABLE_KEYS = {key: "+".join(cells) for key, cells in ROW_CELLS.items()}

# Recorded on the manifest, one map per served categorical: manifest key ->
# value. Together they give the data review 100% coverage of which cell(s)
# landed on which (age, arrangement, parent, detail, child) row.
AGE_BAND_BY_CELLS = {VARIABLE_KEYS[k]: k[0] for k in ROW_CELLS}
LIVING_ARRANGEMENT_BY_CELLS = {VARIABLE_KEYS[k]: k[1] for k in ROW_CELLS}
PARENT_NATIVITY_BY_CELLS = {VARIABLE_KEYS[k]: k[2] for k in ROW_CELLS}
PARENT_NATIVITY_DETAIL_BY_CELLS = {VARIABLE_KEYS[k]: k[3] for k in ROW_CELLS}
CHILD_NATIVITY_BY_CELLS = {VARIABLE_KEYS[k]: k[4] for k in ROW_CELLS}

# Standard school districts served every vintage: the 182 Census SDUs less
# the two Census-only entries (00003 Fort Stewart, 99999 Remainder of
# Georgia). Pinned (not read from the districts dimension) so a dimension
# regression that loses a district_census_id fails the completeness check.
EXPECTED_DISTRICTS = 180

# Pivot helper reused by the row-shape checks: the geography grain.
_GEO = "year, county_fips, district_code, tract_geoid"

# SQL fragment: the Census two-member zero-estimate MOE rule. When both member
# estimates are zero only the larger margin survives; otherwise (one zero or
# none) the plain sqrt-sum-of-squares - a single zero cell's margin is the
# largest zero margin and enters in full, so the two branches coincide.
_TWO_MEMBER_MOE = (
    "CASE WHEN a_c = 0 AND b_c = 0 THEN GREATEST(a_m, b_m)"
    " ELSE SQRT(a_m * a_m + b_m * b_m) END"
)

QUALITY_CHECKS = [
    {
        "name": "age_bands_partition_to_all",
        "description": (
            "age_band is a partition: for every year x geography x "
            "living_arrangement x parent_nativity x parent_nativity_detail x "
            "child_nativity the under_6 and 6_17 counts sum exactly to the "
            "'all' count. At the "
            "published subtotals this is the source identity 001 = 002 + 020; "
            "everywhere else it guards the derived age rollups, which are "
            "built as exactly that sum (NULL-guarded, no tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, living_arrangement, parent_nativity,"
            "    parent_nativity_detail, child_nativity,"
            "    MAX(CASE WHEN age_band = 'all' THEN children_count END) AS total,"
            "    MAX(CASE WHEN age_band = 'under_6' THEN children_count END) AS a,"
            "    MAX(CASE WHEN age_band = '6_17' THEN children_count END) AS b"
            "  FROM {object}"
            f"  GROUP BY {_GEO}, living_arrangement, parent_nativity,"
            "    parent_nativity_detail, child_nativity"
            ") WHERE total IS NOT NULL AND a IS NOT NULL AND b IS NOT NULL"
            "  AND total <> a + b"
        ),
        "mustBe": 0,
    },
    {
        "name": "living_arrangements_partition_to_all",
        "description": (
            "living_arrangement is a partition: for every year x geography x "
            "age_band x parent_nativity x child_nativity the two_parents and "
            "one_parent counts sum exactly to the 'all' count. At the "
            "published subtotals this is the source identity 002 = 003 + 013 "
            "(020 = 021 + 031); everywhere else it guards the derived "
            "arrangement rollups (NULL-guarded, no tolerance). Read at "
            "parent_nativity_detail = 'all': the detail exists only under "
            "two_parents, so it has no arrangement rollup."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, age_band, parent_nativity, child_nativity,"
            "    MAX(CASE WHEN living_arrangement = 'all'"
            "        THEN children_count END) AS total,"
            "    MAX(CASE WHEN living_arrangement = 'two_parents'"
            "        THEN children_count END) AS a,"
            "    MAX(CASE WHEN living_arrangement = 'one_parent'"
            "        THEN children_count END) AS b"
            "  FROM {object}"
            "  WHERE parent_nativity_detail = 'all'"
            f"  GROUP BY {_GEO}, age_band, parent_nativity, child_nativity"
            ") WHERE total IS NOT NULL AND a IS NOT NULL AND b IS NOT NULL"
            "  AND total <> a + b"
        ),
        "mustBe": 0,
    },
    {
        "name": "child_nativity_partitions_subtotal",
        "description": (
            "child_nativity is a partition of its subtotal wherever the "
            "source publishes the split: for every year x geography x "
            "age_band x living_arrangement at parent_nativity 'all' and "
            "'any_foreign_born_parent', native + foreign_born equals the "
            "child_nativity 'all' count exactly (source identities 003 = "
            "004 + 005, 007 + 010 = 008 + 011 + 009 + 012, 017 = 018 + 019, "
            "and their 6-17 and rollup counterparts), and at each "
            "parent_nativity_detail (007 = 008 + 009, 010 = 011 + 012, ...; "
            "NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, age_band, living_arrangement, parent_nativity,"
            "    parent_nativity_detail,"
            "    MAX(CASE WHEN child_nativity = 'all'"
            "        THEN children_count END) AS total,"
            "    MAX(CASE WHEN child_nativity = 'native'"
            "        THEN children_count END) AS a,"
            "    MAX(CASE WHEN child_nativity = 'foreign_born'"
            "        THEN children_count END) AS b"
            "  FROM {object}"
            "  WHERE parent_nativity IN ('all', 'any_foreign_born_parent')"
            f"  GROUP BY {_GEO}, age_band, living_arrangement, parent_nativity,"
            "    parent_nativity_detail"
            ") WHERE total IS NOT NULL AND a IS NOT NULL AND b IS NOT NULL"
            "  AND total <> a + b"
        ),
        "mustBe": 0,
    },
    {
        "name": "parent_nativity_partitions_subtotal",
        "description": (
            "parent_nativity is a partition of its subtotal: for every year "
            "x geography x age_band x living_arrangement at child_nativity "
            "'all', any_foreign_born_parent + no_foreign_born_parent equals "
            "the parent_nativity 'all' count exactly (source identities "
            "003 = 006 + 007 + 010 and 013 = 016 + 017, their 6-17 "
            "counterparts, and the derived rollups; NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, age_band, living_arrangement,"
            "    MAX(CASE WHEN parent_nativity = 'all'"
            "        THEN children_count END) AS total,"
            "    MAX(CASE WHEN parent_nativity = 'any_foreign_born_parent'"
            "        THEN children_count END) AS a,"
            "    MAX(CASE WHEN parent_nativity = 'no_foreign_born_parent'"
            "        THEN children_count END) AS b"
            "  FROM {object}"
            "  WHERE child_nativity = 'all' AND parent_nativity_detail = 'all'"
            f"  GROUP BY {_GEO}, age_band, living_arrangement"
            ") WHERE total IS NOT NULL AND a IS NOT NULL AND b IS NOT NULL"
            "  AND total <> a + b"
        ),
        "mustBe": 0,
    },
    {
        "name": "no_child_split_under_no_foreign_born_parent",
        "description": (
            "Structural fact of the sparse cross: under parent_nativity "
            "'no_foreign_born_parent' the only child_nativity row is 'all' - "
            "the source publishes no child-nativity split for children whose "
            "co-resident parents are all native (cells 006/024, 016/034), "
            "and none is derived or fabricated."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE parent_nativity = 'no_foreign_born_parent'"
            "   AND child_nativity <> 'all'"
        ),
        "mustBe": 0,
    },
    {
        "name": "parent_nativity_detail_only_under_two_parent_foreign_born",
        "description": (
            "Structural fact of the nested detail axis: a "
            "parent_nativity_detail other than 'all' appears only at "
            "living_arrangement = 'two_parents' and parent_nativity = "
            "'any_foreign_born_parent' - the only place B05009 splits "
            "both-parents-foreign-born (007/025) from one native and one "
            "foreign-born parent (010/028). A lone parent is simply "
            "foreign-born (017/035), so no detail row exists under "
            "one_parent or at living_arrangement 'all', and none is "
            "fabricated."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE parent_nativity_detail <> 'all'"
            f"   AND NOT (living_arrangement = '{DETAIL_PARENT[0]}'"
            f"            AND parent_nativity = '{DETAIL_PARENT[1]}')"
        ),
        "mustBe": 0,
    },
    {
        "name": "parent_nativity_detail_partitions_two_parent_foreign_born",
        "description": (
            "parent_nativity_detail IS a partition of its parent: at "
            "living_arrangement = 'two_parents' and parent_nativity = "
            "'any_foreign_born_parent', both_foreign_born + "
            "one_native_one_foreign_born equals the detail 'all' count "
            "exactly per year x geography x age_band x child_nativity "
            "(source identities 007 + 010 under 6, 025 + 028 for 6-17, and "
            "the child-nativity cells 008 + 011, 009 + 012, ...; the "
            "age_band 'all' rows are the one-step sums; NULL-guarded, no "
            "tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, age_band, child_nativity,"
            "    MAX(CASE WHEN parent_nativity_detail = 'all'"
            "        THEN children_count END) AS total,"
            "    MAX(CASE WHEN parent_nativity_detail = 'both_foreign_born'"
            "        THEN children_count END) AS a,"
            "    MAX(CASE WHEN parent_nativity_detail ="
            "        'one_native_one_foreign_born' THEN children_count END) AS b"
            "  FROM {object}"
            f"  WHERE living_arrangement = '{DETAIL_PARENT[0]}'"
            f"    AND parent_nativity = '{DETAIL_PARENT[1]}'"
            f"  GROUP BY {_GEO}, age_band, child_nativity"
            ") WHERE total IS NOT NULL AND a IS NOT NULL AND b IS NOT NULL"
            "  AND total <> a + b"
        ),
        "mustBe": 0,
    },
    {
        "name": "age_rollup_moe_is_sqrt_sum_of_squares",
        "description": (
            "Derived age_band 'all' rows at a specific living_arrangement are "
            "the one-step sum of the under_6 and 6_17 cells, so their margin "
            "is the Census sqrt-sum-of-squares of the two member margins "
            "under the zero-estimate rule (both members zero -> the larger "
            "margin). Checked wherever both members are themselves served "
            "published cells: every such row except two_parents x "
            "any_foreign_born_parent at parent_nativity_detail 'all', whose "
            "members are already two-cell sums (its both_foreign_born and "
            "one_native_one_foreign_born rows ARE checked here). "
            "NULL-guarded; tolerance 1e-6 on the Float64 column."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, living_arrangement, parent_nativity,"
            "    parent_nativity_detail, child_nativity,"
            "    MAX(CASE WHEN age_band = 'all' THEN children_count_moe END)"
            "      AS all_m,"
            "    MAX(CASE WHEN age_band = 'under_6' THEN children_count END) AS a_c,"
            "    MAX(CASE WHEN age_band = 'under_6' THEN children_count_moe END)"
            "      AS a_m,"
            "    MAX(CASE WHEN age_band = '6_17' THEN children_count END) AS b_c,"
            "    MAX(CASE WHEN age_band = '6_17' THEN children_count_moe END) AS b_m"
            "  FROM {object}"
            "  WHERE living_arrangement <> 'all'"
            "    AND NOT (living_arrangement = 'two_parents'"
            "             AND parent_nativity = 'any_foreign_born_parent'"
            "             AND parent_nativity_detail = 'all')"
            f"  GROUP BY {_GEO}, living_arrangement, parent_nativity,"
            "    parent_nativity_detail, child_nativity"
            ") WHERE all_m IS NOT NULL AND a_m IS NOT NULL AND b_m IS NOT NULL"
            "  AND a_c IS NOT NULL AND b_c IS NOT NULL"
            f"  AND ABS(all_m - {_TWO_MEMBER_MOE}) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "arrangement_rollup_moe_is_sqrt_sum_of_squares",
        "description": (
            "Derived living_arrangement 'all' rows at a specific age_band are "
            "the one-step sum of the two_parents and one_parent cells, so "
            "their margin is the Census sqrt-sum-of-squares of the two member "
            "margins under the zero-estimate rule. Checked wherever both "
            "members are served published cells: every such row except "
            "any_foreign_born_parent (its two-parent member is a two-cell "
            "sum) and the (all, all) subtotal, which is the published cell "
            "002/020 with its own published margin. NULL-guarded; tolerance "
            "1e-6 on the Float64 column."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, age_band, parent_nativity, child_nativity,"
            "    MAX(CASE WHEN living_arrangement = 'all'"
            "        THEN children_count_moe END) AS all_m,"
            "    MAX(CASE WHEN living_arrangement = 'two_parents'"
            "        THEN children_count END) AS a_c,"
            "    MAX(CASE WHEN living_arrangement = 'two_parents'"
            "        THEN children_count_moe END) AS a_m,"
            "    MAX(CASE WHEN living_arrangement = 'one_parent'"
            "        THEN children_count END) AS b_c,"
            "    MAX(CASE WHEN living_arrangement = 'one_parent'"
            "        THEN children_count_moe END) AS b_m"
            "  FROM {object}"
            "  WHERE age_band <> 'all'"
            "    AND parent_nativity <> 'any_foreign_born_parent'"
            "    AND parent_nativity_detail = 'all'"
            "    AND NOT (parent_nativity = 'all' AND child_nativity = 'all')"
            f"  GROUP BY {_GEO}, age_band, parent_nativity, child_nativity"
            ") WHERE all_m IS NOT NULL AND a_m IS NOT NULL AND b_m IS NOT NULL"
            "  AND a_c IS NOT NULL AND b_c IS NOT NULL"
            f"  AND ABS(all_m - {_TWO_MEMBER_MOE}) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "total_rollup_moe_is_sqrt_sum_of_squares",
        "description": (
            "The three derived rows at age_band = 'all' AND "
            "living_arrangement = 'all' whose four finest members are all "
            "served published cells - (all, native), (all, foreign_born), "
            "and (no_foreign_born_parent, all) as (parent_nativity, "
            "child_nativity), at parent_nativity_detail 'all' - carry the "
            "one-step four-member Census margin: the square root of the sum "
            "of the squared margins of the members with a non-zero estimate "
            "plus the square of the LARGEST margin among the zero-estimate "
            "members (the zero-estimate rule, _acs.moe_sum with "
            "estimates=), over the under_6 / 6_17 x two_parents / "
            "one_parent cells (e.g. 004 + 014 + 022 + 032). NULL-guarded; "
            "tolerance 1e-6 on the Float64 column."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, parent_nativity, child_nativity,"
            "    MAX(CASE WHEN age_band = 'all' AND living_arrangement = 'all'"
            "        THEN children_count_moe END) AS all_m,"
            "    MAX(CASE WHEN age_band = 'under_6'"
            "        AND living_arrangement = 'two_parents'"
            "        THEN children_count END) AS c1,"
            "    MAX(CASE WHEN age_band = 'under_6'"
            "        AND living_arrangement = 'two_parents'"
            "        THEN children_count_moe END) AS m1,"
            "    MAX(CASE WHEN age_band = 'under_6'"
            "        AND living_arrangement = 'one_parent'"
            "        THEN children_count END) AS c2,"
            "    MAX(CASE WHEN age_band = 'under_6'"
            "        AND living_arrangement = 'one_parent'"
            "        THEN children_count_moe END) AS m2,"
            "    MAX(CASE WHEN age_band = '6_17'"
            "        AND living_arrangement = 'two_parents'"
            "        THEN children_count END) AS c3,"
            "    MAX(CASE WHEN age_band = '6_17'"
            "        AND living_arrangement = 'two_parents'"
            "        THEN children_count_moe END) AS m3,"
            "    MAX(CASE WHEN age_band = '6_17'"
            "        AND living_arrangement = 'one_parent'"
            "        THEN children_count END) AS c4,"
            "    MAX(CASE WHEN age_band = '6_17'"
            "        AND living_arrangement = 'one_parent'"
            "        THEN children_count_moe END) AS m4"
            "  FROM {object}"
            "  WHERE parent_nativity_detail = 'all'"
            "    AND ((parent_nativity = 'all' AND child_nativity <> 'all')"
            "         OR parent_nativity = 'no_foreign_born_parent')"
            f"  GROUP BY {_GEO}, parent_nativity, child_nativity"
            ") WHERE all_m IS NOT NULL"
            "  AND m1 IS NOT NULL AND m2 IS NOT NULL"
            "  AND m3 IS NOT NULL AND m4 IS NOT NULL"
            "  AND c1 IS NOT NULL AND c2 IS NOT NULL"
            "  AND c3 IS NOT NULL AND c4 IS NOT NULL"
            "  AND ABS(all_m - SQRT("
            "    CASE WHEN c1 <> 0 THEN m1 * m1 ELSE 0 END"
            "    + CASE WHEN c2 <> 0 THEN m2 * m2 ELSE 0 END"
            "    + CASE WHEN c3 <> 0 THEN m3 * m3 ELSE 0 END"
            "    + CASE WHEN c4 <> 0 THEN m4 * m4 ELSE 0 END"
            "    + POWER(COALESCE(GREATEST("
            "        CASE WHEN c1 = 0 THEN m1 END, CASE WHEN c2 = 0 THEN m2 END,"
            "        CASE WHEN c3 = 0 THEN m3 END, CASE WHEN c4 = 0 THEN m4 END"
            "      ), 0), 2))) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "every_derived_moe_is_one_step_zero_rule_sum",
        "description": (
            "Every derived row's margin, from its finest published member "
            "rows: each finest row (age_band under_6 / 6_17, "
            "living_arrangement two_parents / one_parent, and under "
            "two_parents x any_foreign_born_parent a parent_nativity_detail "
            "other than 'all') is fanned out to every rollup it belongs to - "
            "age_band and/or living_arrangement and/or parent_nativity_detail "
            "set to 'all', parent_nativity and child_nativity kept - and each "
            "served rollup with two or more members must carry the one-step "
            "zero-estimate-rule margin over them (non-zero members squared "
            "plus the largest zero-member margin squared, square-rooted). "
            "Covers all 44 derived rows per geography, the headline "
            "all-ages any_foreign_born_parent six-cell sum included; the "
            "three published subtotals (every axis but age_band at 'all') "
            "keep their published margins and are excluded. One scan fanned "
            "out against a 7-row constant table (no self-join); "
            "NULL-guarded; tolerance 1e-6."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, ta, tr, tp, td, tc,"
            "    MAX(CASE WHEN is_self THEN m END) AS self_m,"
            "    SUM(CASE WHEN NOT is_self AND c <> 0 THEN m * m ELSE 0 END)"
            "      AS nz_sq,"
            "    MAX(CASE WHEN NOT is_self AND c = 0 THEN m END) AS z_max,"
            "    COUNT(CASE WHEN NOT is_self THEN 1 END) AS n_members,"
            "    COUNT(CASE WHEN NOT is_self AND (c IS NULL OR m IS NULL)"
            "          THEN 1 END) AS null_members"
            "  FROM ("
            f"    SELECT {_GEO}, age_band AS ta, living_arrangement AS tr,"
            "      parent_nativity AS tp, parent_nativity_detail AS td,"
            "      child_nativity AS tc, TRUE AS is_self,"
            "      children_count AS c, children_count_moe AS m"
            "    FROM {object}"
            "    UNION ALL"
            f"    SELECT {_GEO},"
            "      CASE WHEN r.ra THEN 'all' ELSE age_band END,"
            "      CASE WHEN r.rr THEN 'all' ELSE living_arrangement END,"
            "      parent_nativity,"
            "      CASE WHEN r.rd THEN 'all' ELSE parent_nativity_detail END,"
            "      child_nativity, FALSE, children_count, children_count_moe"
            "    FROM {object} CROSS JOIN (VALUES"
            "      (TRUE, FALSE, FALSE), (FALSE, TRUE, FALSE),"
            "      (TRUE, TRUE, FALSE), (FALSE, FALSE, TRUE),"
            "      (TRUE, FALSE, TRUE), (FALSE, TRUE, TRUE),"
            "      (TRUE, TRUE, TRUE)) AS r(ra, rr, rd)"
            "    WHERE age_band <> 'all' AND living_arrangement <> 'all'"
            f"      AND NOT (living_arrangement = '{DETAIL_PARENT[0]}'"
            f"               AND parent_nativity = '{DETAIL_PARENT[1]}'"
            "               AND parent_nativity_detail = 'all')"
            "      AND NOT (r.rd AND parent_nativity_detail = 'all')"
            "  )"
            "  WHERE NOT (tr = 'all' AND tp = 'all' AND td = 'all' AND tc = 'all')"
            f"  GROUP BY {_GEO}, ta, tr, tp, td, tc"
            ") WHERE self_m IS NOT NULL AND n_members >= 2 AND null_members = 0"
            "  AND ABS(self_m - SQRT(nz_sq + POWER(COALESCE(z_max, 0), 2)))"
            "      > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "eighty_one_rows_per_geography",
        "description": (
            "Shape the partition checks assume: every year x geography "
            f"carries exactly {ROWS_PER_GEOGRAPHY} rows (9 age x arrangement "
            "combinations x 7 nativity rows, plus 3 age bands x 6 "
            "two-parent parent_nativity_detail rows) and exactly one (all, "
            "all, all, all, all) total row with a non-NULL count, so a "
            "missing or masked total surfaces as a failure instead of a "
            "silently skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(CASE WHEN age_band = 'all' AND living_arrangement = 'all'"
            "          AND parent_nativity = 'all'"
            "          AND parent_nativity_detail = 'all'"
            "          AND child_nativity = 'all'"
            "          AND children_count IS NOT NULL THEN 1 END) AS n_total"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            f") WHERE n <> {ROWS_PER_GEOGRAPHY} OR n_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_hundred_eighty_districts_per_year",
        "description": (
            f"Completeness at district grain: every year serves exactly "
            f"{EXPECTED_DISTRICTS} distinct district_code values - the 182 "
            "Census unified school districts less the two Census-only "
            "entries that have no standard district (00003 Fort Stewart, "
            "99999 Remainder of Georgia). District rows are excluded from "
            "the additivity checks (those two SDUs drop), so this is the "
            "guard against a districts-dimension regression silently "
            "dropping a district (the SDU map's hard-fail cap allows up to "
            "5 drops). Counted over every row of the year, so a year whose "
            "district rows are missing entirely counts 0 and fails."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, COUNT(DISTINCT district_code) AS n FROM {object}"
            "  GROUP BY year"
            f") WHERE n <> {EXPECTED_DISTRICTS}"
        ),
        "mustBe": 0,
    },
    {
        "name": "no_null_margins",
        "description": (
            "Co-null rule: B05009 publishes no annotation sentinel in "
            "vintages 2020-2024 (no controlled or suppressed cell), so no "
            "children_count_moe is NULL. A NULL margin means a new sentinel "
            "in a future vintage - it must be looked at, not passed."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE children_count_moe IS NULL",
        "mustBe": 0,
    },
    {
        "name": "county_rows_sum_to_state",
        "description": (
            "Geographic additivity: for every year x age_band x "
            "living_arrangement x parent_nativity x parent_nativity_detail x "
            "child_nativity the 159 county counts sum exactly to the state "
            "count - ACS counts at "
            "nested geographies of one vintage come from the same weighted "
            "microdata. A dropped or duplicated county or a mis-assembled "
            "FIPS breaks this. District rows are excluded on purpose: the "
            "Census-only SDUs are dropped, so district rows are not additive "
            "to the state (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, age_band, living_arrangement, parent_nativity,"
            "    parent_nativity_detail, child_nativity,"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN children_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL"
            "          THEN children_count END) AS county_sum,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND children_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, age_band, living_arrangement, parent_nativity,"
            "    parent_nativity_detail, child_nativity"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND county_sum IS NOT NULL AND county_sum <> state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_rows_sum_to_state",
        "description": (
            "Geographic additivity at tract grain: for every year x age_band "
            "x living_arrangement x parent_nativity x parent_nativity_detail "
            "x child_nativity the 2,796 tract counts sum exactly to the state "
            "count (the "
            "2020-vintage tracts tile the state). A dropped or duplicated "
            "tract or a mis-assembled GEOID breaks this (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, age_band, living_arrangement, parent_nativity,"
            "    parent_nativity_detail, child_nativity,"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN children_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN tract_geoid IS NOT NULL"
            "          THEN children_count END) AS tract_sum,"
            "    COUNT(CASE WHEN tract_geoid IS NOT NULL"
            "          AND children_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, age_band, living_arrangement, parent_nativity,"
            "    parent_nativity_detail, child_nativity"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND tract_sum IS NOT NULL AND tract_sum <> state_total"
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
# two-partition overlap - the analytically dangerous facts - must lead.
LIMITATIONS = _acs.compose_limitations(
    "Universe: OWN children under 18 living in families and subfamilies - "
    "excludes children living with non-parent relatives (e.g. with "
    "grandparents and no parent present), foster and other unrelated "
    "children, and children in group quarters; parents' nativity refers to "
    "the co-resident parent(s) only, and a foreign-born parent may be a "
    "naturalized citizen. parent_nativity and child_nativity are two "
    "overlapping partitions of the same children: each is a complete "
    "breakdown when the other is pinned to 'all', and adding across both "
    "double-counts. The child_nativity split exists only under "
    "parent_nativity 'all' and 'any_foreign_born_parent'; under "
    "'no_foreign_born_parent' the only row is child_nativity 'all' (the "
    "source has no such cell and none is derived). The three published "
    "subtotals (all ages / all arrangements, and each age band at all "
    "arrangements) carry published margins; every other age_band 'all' or "
    "living_arrangement 'all' row, and every two_parents x "
    "any_foreign_born_parent row at parent_nativity_detail 'all' (007 + 010, "
    "025 + 028, ...), is derived as the exact sum of published B05009 "
    "cells with a Census sqrt-sum-of-squares margin under the zero-estimate "
    "rule (non-integer, served as a float) - including the headline "
    "all-ages, all-arrangements count of children with at least one "
    "foreign-born parent (the parent_nativity_detail rows at a specific age "
    "band are the published cells 007-012 / 025-030 with published "
    "margins). parent_nativity_detail splits "
    "any_foreign_born_parent under two_parents into both_foreign_born and "
    "one_native_one_foreign_born; its values other than 'all' exist only at "
    "living_arrangement 'two_parents' and parent_nativity "
    "'any_foreign_born_parent', where they partition it (a lone parent is "
    "simply foreign-born). B05009 publishes no annotation sentinels in "
    "vintages 2020-2024, so no margin is NULL."
)


def _row_frame(
    df: pl.DataFrame,
    vintage: int,
    key: tuple[str, str, str, str, str],
    cells: tuple[str, ...],
) -> pl.DataFrame:
    """One served (age, arrangement, parent, detail, child) row per geography.

    A single cell serves the published estimate + published MOE; a
    multi-cell row serves the NULL-propagating sum (never a NULL-skipping
    horizontal sum: a masked member must NULL the sum) and the Census
    sqrt-sum-of-squares MOE under the zero-estimate rule.
    """
    age, arrangement, parent, detail, child = key
    if len(cells) == 1:
        count = pl.col(f"{cells[0]}E")
        moe = pl.col(f"{cells[0]}M").cast(pl.Float64)
    else:
        count = functools.reduce(operator.add, [pl.col(f"{c}E") for c in cells])
        moe = _acs.moe_sum(
            *[f"{c}M" for c in cells], estimates=[f"{c}E" for c in cells]
        )
    return df.select(
        pl.lit(vintage, dtype=pl.Int32).alias("year"),
        pl.col("county_fips"),
        pl.col("district_code"),
        pl.col("tract_geoid"),
        pl.lit(VARIABLE_KEYS[key]).alias("_variable"),
        pl.lit(age).alias("age_band"),
        pl.lit(arrangement).alias("living_arrangement"),
        pl.lit(parent).alias("parent_nativity"),
        pl.lit(detail).alias("parent_nativity_detail"),
        pl.lit(child).alias("child_nativity"),
        count.alias("children_count"),
        moe.alias("children_count_moe"),
        pl.col("detail_level"),
    )


def _record_state_headline(long: pl.DataFrame, vintage: int, manifest) -> None:  # noqa: ANN001
    """Record the state-level headline rollups for the review.

    The all-ages, all-arrangements any_foreign_born_parent count is the
    topic's headline and a DERIVED six-cell sum (544,777 in 2024 per the
    structure doc); its foreign-born-child companion is a four-cell sum.
    Logged and attached to the manifest so the review can cross-check them
    against the structure doc without re-deriving.
    """
    # Called on the states group only (one geography -> one row per key).
    if long.height != ROWS_PER_GEOGRAPHY:
        return

    def _value(age: str, arr: str, parent: str, child: str) -> int | None:
        row = long.filter(
            (pl.col("age_band") == age)
            & (pl.col("living_arrangement") == arr)
            & (pl.col("parent_nativity") == parent)
            & (pl.col("parent_nativity_detail") == "all")
            & (pl.col("child_nativity") == child)
        )
        return row["children_count"][0] if row.height else None

    headline = {
        "all_own_children": _value("all", "all", "all", "all"),
        "any_foreign_born_parent": _value(
            "all", "all", "any_foreign_born_parent", "all"
        ),
        "foreign_born_children": _value("all", "all", "all", "foreign_born"),
    }
    logger.info(f"Vintage {vintage}: state headline {headline}")
    manifest.add_note(f"state_headline_{vintage}", headline)


def transform_group(
    paths: list[Path], vintage: int, level: str, manifest
) -> pl.DataFrame:  # noqa: ANN001
    """One (vintage, level) batch group -> the 81 tidy rows per geography."""
    df = _acs.merge_batches(paths, vintage, level, manifest, expected_batches=2)
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, list(VARIABLES), paths[0].name)

    # Sentinels are NULLed on the RAW cells BEFORE any sum so an annotation
    # value can never leak into a derived row. strict=True on purpose - see
    # the module docstring. Masks are recorded before the SDU drop so the
    # manifest counts match the structure doc's bronze sentinel census.
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    long = pl.concat(
        [_row_frame(df, vintage, key, cells) for key, cells in ROW_CELLS.items()]
    )
    if level == "states":
        _record_state_headline(long, vintage, manifest)

    for column, map_dict in (
        ("age_band", AGE_BAND_BY_CELLS),
        ("living_arrangement", LIVING_ARRANGEMENT_BY_CELLS),
        ("parent_nativity", PARENT_NATIVITY_BY_CELLS),
        ("parent_nativity_detail", PARENT_NATIVITY_DETAIL_BY_CELLS),
        ("child_nativity", CHILD_NATIVITY_BY_CELLS),
    ):
        manifest.record_categorical(
            column=column,
            map_dict=map_dict,
            bronze_series=long["_variable"],
            gold_series=long[column],
        )
    return long.drop("_variable")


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
            "age_band",
            AGE_BAND_VALUES,
            "Age of the child: under_6 (under 6 years) or 6_17 (6 to 17 "
            "years); 'all' is all own children under 18. A partition: "
            "under_6 + 6_17 = all on every row combination. The 'all' row "
            "at living_arrangement 'all' with both nativity axes at 'all' "
            "is the published B05009 total (cell 001); under_6 and 6_17 at "
            "that pin are the published subtotals 002 and 020; every other "
            "age_band 'all' row is the derived exact sum of its under_6 "
            "and 6_17 cells.",
            "under_6",
            "Under 6 or 6 to 17; 'all' is every own child under 18.",
        ),
        _categorical_column(
            "living_arrangement",
            LIVING_ARRANGEMENT_VALUES,
            "Whether the child lives with two parents or one parent (the "
            "Census family / subfamily structure); 'all' is both together. "
            "A partition: two_parents + one_parent = all on every row "
            "combination. Rows at 'all' with either nativity axis away from "
            "'all' are derived exact sums of the two arrangement cells.",
            "two_parents",
            "Lives with two parents or with one parent.",
        ),
        _categorical_column(
            "parent_nativity",
            PARENT_NATIVITY_VALUES,
            "Nativity of the child's co-resident parent(s), collapsed to the "
            "pair defined in both living arrangements: "
            "any_foreign_born_parent (two parents: both foreign-born or one "
            "native and one foreign-born, B05009 cells 007 + 010; one "
            "parent: foreign-born parent, cell 017) vs no_foreign_born_parent "
            "(both parents native, cell 006; native parent, cell 016), and "
            "their 6-17 counterparts. 'all' is the arrangement subtotal. A "
            "partition: any + no = all at child_nativity 'all'. "
            "any_foreign_born_parent is the headline 'children of "
            "immigrants' measure; foreign-born includes naturalized "
            "citizens. Under two_parents, any_foreign_born_parent splits "
            "further on parent_nativity_detail. Under no_foreign_born_parent "
            "the only child_nativity row is 'all'.",
            "any_foreign_born_parent",
            "Whether at least one co-resident parent was born abroad; pin "
            "to any_foreign_born_parent for children of immigrants.",
        ),
        _categorical_column(
            "parent_nativity_detail",
            PARENT_NATIVITY_DETAIL_VALUES,
            "The two-parent split of any_foreign_born_parent (added in "
            "contract 1.1.0): both_foreign_born (both co-resident parents "
            "foreign-born; B05009 cells 007 under 6 / 025 aged 6-17) vs "
            "one_native_one_foreign_born (one native and one foreign-born "
            "parent; 010 / 028), each with its child_nativity split (008/009, "
            "011/012; 026/027, 029/030). 'all' is the parent total and the "
            "only value on every other row: values other than 'all' exist "
            "only at living_arrangement = 'two_parents' and parent_nativity = "
            "'any_foreign_born_parent', where they partition it (a lone "
            "parent is simply foreign-born, so there is no split under "
            "one_parent or at living_arrangement 'all'). The age_band 'all' "
            "rows are the exact sum of the under_6 and 6_17 cells.",
            "both_foreign_born",
            "Two-parent families: both parents foreign-born, or one native "
            "and one foreign-born; pin living_arrangement to two_parents and "
            "parent_nativity to any_foreign_born_parent to use it.",
        ),
        _categorical_column(
            "child_nativity",
            CHILD_NATIVITY_VALUES,
            "The child's own nativity: native (born in the U.S., Puerto "
            "Rico, a U.S. Island Area, or abroad to a U.S.-citizen parent) "
            "or foreign_born; 'all' is the subtotal. A partition where "
            "published: native + foreign_born = all under parent_nativity "
            "'all' and 'any_foreign_born_parent'. The source has no "
            "child-nativity split for children with no foreign-born parent, "
            "so under no_foreign_born_parent only 'all' exists (nothing is "
            "derived). Most children of immigrants are native: pin "
            "parent_nativity to any_foreign_born_parent and read the "
            "native / foreign_born rows.",
            "native",
            "Whether the child was born in the U.S. or abroad.",
        ),
        {
            "name": "children_count",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 244629,
            "null_meaning": (
                "NULL would mean the Census published an annotation code "
                "instead of an estimate for the cell or for a member cell "
                "of a derived row; no cell is masked in vintages 2020-2024 "
                "(B05009 publishes no sentinels)."
            ),
            "short_description": (
                "Estimated own children under 18 in the age / arrangement / "
                "parent-nativity / child-nativity category."
            ),
            "description": (
                "ACS 5-year estimate of the number of own children under 18 "
                "in families and subfamilies in the (age_band, "
                "living_arrangement, parent_nativity, child_nativity) cell: "
                "the published B05009 cell where one exists (the three "
                "subtotals and the finest age x arrangement rows, the "
                "two-parent parent_nativity_detail rows included), else the "
                "exact sum of the published member cells (two-parent "
                "any_foreign_born_parent rows at parent_nativity_detail "
                "'all' and every other rollup to an 'all' age band or "
                "arrangement). Survey estimate, not a full count - see "
                "children_count_moe."
            ),
        },
        {
            "name": "children_count_moe",
            "type": "float64",
            "unit": "count",
            "null_meaning": (
                "NULL would mean a Census annotation code (controlled or "
                "suppressed cell) on the cell or on a member cell of a "
                "derived row; no margin is NULL in vintages 2020-2024 - "
                "B05009 publishes no sentinels."
            ),
            "description": (
                "90 percent margin of error for children_count. Published "
                "margins are served as-is (cast to float, never rounded); "
                "derived rows carry the Census sqrt-sum-of-squares "
                "approximation over the published member-cell margins under "
                "the zero-estimate rule (of member cells whose estimate is "
                "0 only the largest margin enters; non-integer). Never the "
                "headline metric."
            ),
        },
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    manifest.add_note(
        "row_design",
        {
            "rows_per_geography": ROWS_PER_GEOGRAPHY,
            "published_cell_rows": PUBLISHED_ROWS,
            "derived_sum_rows": DERIVED_ROWS,
            "child_nativity_split_absent_under": "no_foreign_born_parent",
        },
    )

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

    frames: list[pl.DataFrame] = []
    for (vintage, level), paths in sorted(groups.items()):
        logger.info(f"Processing {level} {vintage}: {[p.name for p in paths]}")
        frames.append(transform_group(paths, vintage, level, manifest))

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (a pinned pull yields exactly one row per key and the
    # guard above proves it); the explicit sort_col keeps the dedup decision
    # documented per the standards.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="children_count")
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
            "Own children under 18 living in families and subfamilies by "
            "the nativity of their parents and their own nativity, from the "
            "American Community Survey 5-year estimates (detailed table "
            "B05009, Age and Nativity of Own Children Under 18 Years in "
            "Families and Subfamilies by Number and Nativity of Parents), "
            "for Georgia at state, county, school district, and census "
            "tract geography, vintages 2020-2024: children by age band "
            "(under 6 / 6 to 17), living arrangement (two parents / one "
            "parent), whether at least one co-resident parent is "
            "foreign-born (for two-parent families: both parents or one of "
            "them), and whether the child is native or foreign-born, each "
            "with its 90 percent margin of error."
        ),
        title="Children of Immigrants (ACS)",
        summary=(
            "How many children in each Georgia community live with at least "
            "one foreign-born parent, and how many were themselves born "
            "abroad - ACS 5-year estimates down to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B05009?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        dependent_filters=[
            {
                "primary": "parent_nativity",
                "dependent": "parent_nativity_detail",
                "note": (
                    "parent_nativity_detail values other than 'all' exist only "
                    "under parent_nativity any_foreign_born_parent (with "
                    "living_arrangement two_parents) - pin both before "
                    "breaking down by detail; under the default 'all' pins "
                    "the only detail row is 'all'."
                ),
            },
            {
                "primary": "living_arrangement",
                "dependent": "parent_nativity_detail",
                "note": (
                    "parent_nativity_detail values other than 'all' exist only "
                    "under living_arrangement two_parents (with "
                    "parent_nativity any_foreign_born_parent) - a lone parent "
                    "is simply foreign-born, so there is no detail under "
                    "one_parent or at living_arrangement 'all'."
                ),
            },
        ],
        default_detail="counties",
        # 1.1.0: parent_nativity_detail added (a new categorical whose 'all'
        # value carries every 1.0.0 row unchanged - additive).
        version="1.1.0",
        # B05009 publishes no suppression markers or sentinels at all, so the
        # contract must not claim NULL means "suppressed".
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "immigrant children",
                "immigrant families",
                "immigrant parents",
                "immigrants",
                "immigration",
                "foreign-born parents",
                "second generation",
                "kids of immigrants",
                "children born abroad",
                "children with foreign-born parents",
            ],
            "es": [
                "hijos de inmigrantes",
                "niños inmigrantes",
                "familias inmigrantes",
                "padres inmigrantes",
                "inmigrantes",
                "inmigrante",
                "padres extranjeros",
                "segunda generación",
                "niños extranjeros",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("children_of_immigrants transform complete")


if __name__ == "__main__":
    main()
