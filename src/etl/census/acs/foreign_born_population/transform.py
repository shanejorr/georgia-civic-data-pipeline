"""Transform ACS B05002 bronze into the foreign_born_population gold fact table.

One row per year x geography x citizenship_status x place_of_birth x
region_of_birth x native_birthplace_detail with `population_count` (key
metric - a headcount topic) and its 90%% MOE sibling, at four detail
levels: state / county / district / tract. Single era: pinned-variable API
pull, identical cell ids in every vintage (2020-2024, decision D9), so no
column-based era detection applies - schema drift hard-fails via
``require_columns`` instead. Measure-family verdict (structure doc): SINGLE
TOPIC - every cell is a headcount of the residing population; the subtotals
are its subset hierarchy and the MOE its same-event uncertainty variant.

The four-categorical cross (the design decision this module owns)
-----------------------------------------------------------------

B05002 is a tree, not a flat partition. The two shared axes come from
``_nativity.py`` (never edited here) and are served, with two topic-local
axes nested under them, so that each axis is a complete breakdown when the
others are pinned to ``all`` (a nested axis: to its parent value):

- ``citizenship_status`` (place_of_birth = all, region_of_birth = all): a
  HIERARCHY, never a partition - all (001) = native (002) + foreign_born
  (013); foreign_born (013) = naturalized (014) + noncitizen (021). Both
  identities are authored as quality checks. Summing the five values
  double-counts.
- ``place_of_birth`` (citizenship_status = all, region_of_birth = all): a
  PARTITION of the total - all (001) = born_in_state (003) + born_other_state
  (004) + native_born_abroad (009) + foreign_born (013). Authored as a check.
- ``region_of_birth`` (place_of_birth = all): the six world regions exist only
  under the foreign-born statuses. naturalized x region = cells 015-020 and
  noncitizen x region = cells 022-027 are published; foreign_born x region is
  DERIVED as their exact sum with the Census sqrt-sum-of-squares MOE
  (``_acs.moe_sum`` under the zero-estimate rule). A native x region cell does
  not exist in the source and is never published (no fabricated zeros).
- ``native_birthplace_detail`` (contract 1.1.0, additive): the finer native
  birthplace cells, nested under ``place_of_birth`` the way region_of_birth
  nests under the foreign-born statuses. Under born_other_state (004), the
  Census region of the birth state: other_state_northeast (005),
  other_state_midwest (006), other_state_south (007), other_state_west (008).
  Under native_born_abroad (009): puerto_rico (010), us_island_areas (011),
  born_abroad_of_american_parents (012). Each group is an exact partition of
  its parent (005..008 = 004 and 010..012 = 009 on every bronze row
  2020-2024; authored as a check). Non-'all' values exist only at
  citizenship_status = region_of_birth = 'all' and under their own
  place_of_birth parent; every other row carries 'all'. All seven are
  published cells with published margins - nothing is derived, so no margin
  is recomputed. Topic-local, not in ``_nativity.py``: no other served table
  carries these cells (poverty_by_nativity pins its own native_birthplace
  axis the same way), and the shared ``place_of_birth`` vocabulary - and so
  every other topic that carries it - is untouched.

**The overlap.** ``foreign_born`` is a value on BOTH shared axes and is the
same people (cell 013): the row (foreign_born, all, all) and the row (all,
foreign_born, all) carry identical values by construction (quality check
``foreign_born_same_on_both_axes``). Consumers reading one axis at a time
never see it twice; consumers summing across axes must not.

**Born at sea (2023+).** From vintage 2023 the six noncitizen region cells sum
to 32 (2023) / 29 (2024) fewer than the noncitizen subtotal - foreign-born
non-citizens born at sea, all in one Cobb County tract (302.45), so the same
gap appears on the Cobb County row and the Cobb County School District row.
The source is right; the region partition check is therefore authored as
``sum(regions) <= subtotal``, never equality, and the per-vintage state-level
gap is recorded on the manifest (``born_at_sea_gap``) for the review.

**Every pinned cell is served.** Contract 1.0.0 left the seven finer native
birthplace cells (005-008, 010-012) in bronze; 1.1.0 serves them on the
``native_birthplace_detail`` axis above. The 27 rows per geography of 1.0.0
are unchanged (their native_birthplace_detail is 'all'); the seven detail
rows are added, for 34.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- `year` = ACS vintage END year from the filename.
- Each (vintage, level) is split across two request batches (cells 001-024
  and 025-027) that repeat NAME and the geography columns; the shared
  ``_acs.merge_batches`` joins them 1:1 on the geography components (never
  by row position) and hard-fails on a lost row, a NAME mismatch, or a batch
  count other than two.
- Metric casts use ``strict=True`` deliberately (verified all-numeric source;
  a non-numeric cell is schema drift, not suppression).
- The only ACS annotation sentinel in the source is -555555555 ("controlled
  estimate") on B05002_001M, the total's MOE - NULLed on the raw cell before
  any sum (so a masked member could never leak into a derived row) and
  recorded via ``manifest.record_masked``. A NULL population_count_moe next
  to a present estimate is a controlled estimate, never suppression.
- ``population_count_moe`` is Float64 on purpose: the derived foreign_born x
  region margins are square roots (population_by_age precedent); published
  margins are cast, never rounded.
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).

Usage:
    uv run python -m src.etl.census.acs.foreign_born_population.transform
"""

from __future__ import annotations

import functools
import logging
import operator
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.foreign_born_population.download import LABEL_BY_CELL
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

TOPIC = "foreign_born_population"
BRONZE_DIR = Path("data/bronze/census/acs/foreign_born_population")
GOLD_DIR = Path("data/gold/census/foreign_born_population")

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    "place_of_birth",
    "region_of_birth",
    "native_birthplace_detail",
    "population_count",
    "population_count_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "citizenship_status": pl.Utf8,
    "place_of_birth": pl.Utf8,
    "region_of_birth": pl.Utf8,
    "native_birthplace_detail": pl.Utf8,
    "population_count": pl.Int64,
    # Float64 on purpose: the derived foreign_born x region margins are
    # square roots (moe_sum); published margins are cast, never rounded.
    "population_count_moe": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["population_count", "population_count_moe"]
CATEGORICAL_COLUMNS = [
    "citizenship_status",
    "place_of_birth",
    "region_of_birth",
    "native_birthplace_detail",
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

# Every pinned cell, estimate + MOE (54 value variables across two batches).
VARIABLES: tuple[str, ...] = tuple(
    f"{cell}{suffix}" for cell in LABEL_BY_CELL for suffix in ("E", "M")
)

# region_of_birth vocabulary, in Census table order ('all' first, as every
# served enum). Pinned per topic (not shared) per _nativity.py.
REGION_OF_BIRTH_VALUES: tuple[str, ...] = (
    "all",
    "europe",
    "asia",
    "africa",
    "oceania",
    "latin_america",
    "northern_america",
)
_REGIONS = REGION_OF_BIRTH_VALUES[1:]

# native_birthplace_detail: value -> (its place_of_birth parent, its cell), in
# Census table order. Topic-local like region_of_birth - B05002's own finer
# cut of the native population, nested under place_of_birth - and pinned
# here, not in _nativity.py (poverty_by_nativity pins its native_birthplace
# axis the same way). Northeast/Midwest/South/West are the Census regions of
# the OTHER U.S. state of birth (the South excludes Georgia itself, which is
# born_in_state).
NATIVE_BIRTHPLACE_DETAIL_CELLS: dict[str, tuple[str, str]] = {
    "other_state_northeast": ("born_other_state", "B05002_005"),
    "other_state_midwest": ("born_other_state", "B05002_006"),
    "other_state_south": ("born_other_state", "B05002_007"),
    "other_state_west": ("born_other_state", "B05002_008"),
    "puerto_rico": ("native_born_abroad", "B05002_010"),
    "us_island_areas": ("native_born_abroad", "B05002_011"),
    "born_abroad_of_american_parents": ("native_born_abroad", "B05002_012"),
}
NATIVE_BIRTHPLACE_DETAIL_VALUES: tuple[str, ...] = (
    "all",
    *NATIVE_BIRTHPLACE_DETAIL_CELLS,
)

# Region cells in the same order as _REGIONS (015-020 naturalized, 022-027
# noncitizen), per the structure doc's cell table.
_NATURALIZED_REGION_CELLS = tuple(f"B05002_{n:03d}" for n in range(15, 21))
_NONCITIZEN_REGION_CELLS = tuple(f"B05002_{n:03d}" for n in range(22, 28))

# The served row design: (citizenship_status, place_of_birth, region_of_birth,
# native_birthplace_detail) -> the source cell(s) that compose it. A one-cell
# entry serves the published estimate + published MOE; a two-cell entry
# (foreign_born x region) serves the exact sum + the sqrt-sum-of-squares MOE.
# 34 rows per geography. The same cell 013 appears twice on purpose (the axis
# overlap on foreign_born).
ROW_CELLS: dict[tuple[str, str, str, str], tuple[str, ...]] = {
    # citizenship_status hierarchy at place_of_birth = all, region = all
    ("all", "all", "all", "all"): ("B05002_001",),
    ("native", "all", "all", "all"): ("B05002_002",),
    ("foreign_born", "all", "all", "all"): ("B05002_013",),
    ("naturalized", "all", "all", "all"): ("B05002_014",),
    ("noncitizen", "all", "all", "all"): ("B05002_021",),
    # place_of_birth partition at citizenship_status = all, region = all
    ("all", "born_in_state", "all", "all"): ("B05002_003",),
    ("all", "born_other_state", "all", "all"): ("B05002_004",),
    ("all", "native_born_abroad", "all", "all"): ("B05002_009",),
    ("all", "foreign_born", "all", "all"): ("B05002_013",),
}
for _region, _nat_cell, _noncit_cell in zip(
    _REGIONS, _NATURALIZED_REGION_CELLS, _NONCITIZEN_REGION_CELLS
):
    ROW_CELLS[("naturalized", "all", _region, "all")] = (_nat_cell,)
    ROW_CELLS[("noncitizen", "all", _region, "all")] = (_noncit_cell,)
    ROW_CELLS[("foreign_born", "all", _region, "all")] = (_nat_cell, _noncit_cell)
# native_birthplace_detail partitions of born_other_state / native_born_abroad
# at citizenship_status = all, region = all (published cells, published MOE).
for _detail, (_place, _cell) in NATIVE_BIRTHPLACE_DETAIL_CELLS.items():
    ROW_CELLS[("all", _place, "all", _detail)] = (_cell,)
ROWS_PER_GEOGRAPHY = len(ROW_CELLS)
assert ROWS_PER_GEOGRAPHY == 34

# The design must draw only from the pinned vocabularies - a typo here would
# otherwise surface as an enum failure at validation time, far from the cause.
assert {k[0] for k in ROW_CELLS} <= set(_nativity.CITIZENSHIP_STATUS_VALUES)
assert {k[1] for k in ROW_CELLS} <= set(_nativity.PLACE_OF_BIRTH_VALUES)
assert {k[2] for k in ROW_CELLS} <= set(REGION_OF_BIRTH_VALUES)
assert {k[3] for k in ROW_CELLS} <= set(NATIVE_BIRTHPLACE_DETAIL_VALUES)
# Every pinned cell lands in at least one served row (none silently unused).
assert {c for cells in ROW_CELLS.values() for c in cells} == set(LABEL_BY_CELL)


# Cell lists that feed more than one served row (today only cell 013, the
# axis overlap on foreign_born). A bare cell string would collide as a
# manifest key and the later row's mapping would silently overwrite the
# earlier one's (the unmapped gate only checks key presence, so it cannot
# see the collision).
_SHARED_CELLS = {
    cells for cells in ROW_CELLS.values() if list(ROW_CELLS.values()).count(cells) > 1
}


def _variable_key(key: tuple[str, ...], cells: tuple[str, ...]) -> str:
    """Manifest key for one served row: its source cells ("B05002_015+B05002_022").

    A cell list shared by several rows is suffixed with the axis the row
    breaks down ("B05002_013@place_of_birth") so every served row keeps a
    distinct, self-describing key and all four categorical maps stay 1:1.
    """
    base = "+".join(cells)
    if cells not in _SHARED_CELLS:
        return base
    axis = next(name for name, value in zip(CATEGORICAL_COLUMNS, key) if value != "all")
    return f"{base}@{axis}"


# One manifest key per served row; the four maps below are built from it.
VARIABLE_KEYS = {key: _variable_key(key, cells) for key, cells in ROW_CELLS.items()}
assert len(set(VARIABLE_KEYS.values())) == len(ROW_CELLS), "manifest keys collide"

# Recorded on the manifest, one map per served categorical: manifest key ->
# value. Together they give the data review 100% coverage of which cell(s)
# landed on which (citizenship, place, region, detail) row, the overlap
# included.
CITIZENSHIP_BY_CELLS = {VARIABLE_KEYS[k]: k[0] for k in ROW_CELLS}
PLACE_BY_CELLS = {VARIABLE_KEYS[k]: k[1] for k in ROW_CELLS}
REGION_BY_CELLS = {VARIABLE_KEYS[k]: k[2] for k in ROW_CELLS}
DETAIL_BY_CELLS = {VARIABLE_KEYS[k]: k[3] for k in ROW_CELLS}

# SQL: native_birthplace_detail value -> its place_of_birth parent (the
# nesting check below), built from the pinned design so they cannot drift.
_DETAIL_PARENT_SQL = (
    "CASE native_birthplace_detail "
    + " ".join(
        f"WHEN '{detail}' THEN '{place}'"
        for detail, (place, _cell) in NATIVE_BIRTHPLACE_DETAIL_CELLS.items()
    )
    + " END"
)
_DETAIL_COUNT_BY_PARENT = {
    place: sum(1 for p, _c in NATIVE_BIRTHPLACE_DETAIL_CELLS.values() if p == place)
    for place, _cell in NATIVE_BIRTHPLACE_DETAIL_CELLS.values()
}
assert _DETAIL_COUNT_BY_PARENT == {"born_other_state": 4, "native_born_abroad": 3}

# Pivot helper reused by the row-shape checks: the geography grain.
_GEO = "year, county_fips, district_code, tract_geoid"

QUALITY_CHECKS = [
    {
        "name": "citizenship_all_equals_native_plus_foreign_born",
        "description": (
            "citizenship_status is a hierarchy, not a partition: at "
            "place_of_birth = 'all' and region_of_birth = 'all', the 'all' "
            "count equals native + foreign_born exactly per year x geography "
            "(B05002 cells 002 + 013 = 001; NULL-guarded, no tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            "        THEN population_count END) AS total,"
            "    MAX(CASE WHEN citizenship_status = 'native'"
            "        THEN population_count END) AS native,"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        THEN population_count END) AS fb"
            "  FROM {object}"
            "  WHERE place_of_birth = 'all' AND region_of_birth = 'all'"
            f"  GROUP BY {_GEO}"
            ") WHERE total IS NOT NULL AND native IS NOT NULL"
            "  AND fb IS NOT NULL AND total <> native + fb"
        ),
        "mustBe": 0,
    },
    {
        "name": "foreign_born_equals_naturalized_plus_noncitizen",
        "description": (
            "The second hierarchy level: at place_of_birth = 'all', the "
            "foreign_born count equals naturalized + noncitizen exactly per "
            "year x geography x region_of_birth. At region 'all' this is the "
            "published partition (cells 014 + 021 = 013); at each of the six "
            "regions it guards the derived foreign_born x region rows, which "
            "are built as exactly that sum (NULL-guarded, no tolerance)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, region_of_birth,"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        THEN population_count END) AS fb,"
            "    MAX(CASE WHEN citizenship_status = 'naturalized'"
            "        THEN population_count END) AS nat,"
            "    MAX(CASE WHEN citizenship_status = 'noncitizen'"
            "        THEN population_count END) AS noncit"
            "  FROM {object}"
            "  WHERE place_of_birth = 'all'"
            f"  GROUP BY {_GEO}, region_of_birth"
            ") WHERE fb IS NOT NULL AND nat IS NOT NULL"
            "  AND noncit IS NOT NULL AND fb <> nat + noncit"
        ),
        "mustBe": 0,
    },
    {
        "name": "derived_region_moe_is_sqrt_sum_of_squares",
        "description": (
            "The derived foreign_born x region margin (the topic's only "
            "computed value): at place_of_birth = 'all' and each of the six "
            "regions, population_count_moe on the foreign_born row equals the "
            "Census sqrt-sum-of-squares of the naturalized and noncitizen "
            "margins under the zero-estimate rule - when both member "
            "estimates are 0 only the larger margin is kept (_acs.moe_sum "
            "with estimates=). NULL-guarded; tolerance 1e-6 on the Float64 "
            "column."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, region_of_birth,"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        THEN population_count_moe END) AS fb_m,"
            "    MAX(CASE WHEN citizenship_status = 'naturalized'"
            "        THEN population_count END) AS nat_c,"
            "    MAX(CASE WHEN citizenship_status = 'naturalized'"
            "        THEN population_count_moe END) AS nat_m,"
            "    MAX(CASE WHEN citizenship_status = 'noncitizen'"
            "        THEN population_count END) AS non_c,"
            "    MAX(CASE WHEN citizenship_status = 'noncitizen'"
            "        THEN population_count_moe END) AS non_m"
            "  FROM {object}"
            "  WHERE place_of_birth = 'all' AND region_of_birth <> 'all'"
            f"  GROUP BY {_GEO}, region_of_birth"
            ") WHERE fb_m IS NOT NULL AND nat_m IS NOT NULL AND non_m IS NOT NULL"
            "  AND nat_c IS NOT NULL AND non_c IS NOT NULL"
            "  AND ABS(fb_m - CASE WHEN nat_c = 0 AND non_c = 0"
            "                     THEN GREATEST(nat_m, non_m)"
            "                     ELSE SQRT(nat_m * nat_m + non_m * non_m) END)"
            "      > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "place_of_birth_partition_sums_to_all",
        "description": (
            "place_of_birth IS a partition: at citizenship_status = 'all' "
            "and region_of_birth = 'all', born_in_state + born_other_state + "
            "native_born_abroad + foreign_born equals the 'all' count "
            "exactly per year x geography (cells 003 + 004 + 009 + 013 = "
            "001; NULL-guarded, no tolerance). Read at "
            "native_birthplace_detail = 'all': the detail rows nested under "
            "born_other_state and native_born_abroad partition their parent "
            "and are checked separately."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN place_of_birth = 'all'"
            "        THEN population_count END) AS total,"
            "    SUM(CASE WHEN place_of_birth <> 'all'"
            "        THEN population_count END) AS parts,"
            "    COUNT(CASE WHEN place_of_birth <> 'all'"
            "          AND population_count IS NULL THEN 1 END) AS null_parts,"
            "    COUNT(CASE WHEN place_of_birth <> 'all' THEN 1 END) AS n_parts"
            "  FROM {object}"
            "  WHERE citizenship_status = 'all' AND region_of_birth = 'all'"
            "    AND native_birthplace_detail = 'all'"
            f"  GROUP BY {_GEO}"
            ") WHERE total IS NOT NULL AND null_parts = 0 AND n_parts = 4"
            "  AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "foreign_born_same_on_both_axes",
        "description": (
            "The axis overlap: the row (citizenship_status = 'foreign_born', "
            "place_of_birth = 'all') and the row (citizenship_status = 'all', "
            "place_of_birth = 'foreign_born') are the same people (cell 013) "
            "and carry an identical count and margin per year x geography at "
            "region_of_birth = 'all'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        AND place_of_birth = 'all' THEN population_count END)"
            "      AS on_citizenship,"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            "        AND place_of_birth = 'foreign_born' THEN population_count END)"
            "      AS on_place,"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        AND place_of_birth = 'all' THEN population_count_moe END)"
            "      AS moe_on_citizenship,"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            "        AND place_of_birth = 'foreign_born'"
            "        THEN population_count_moe END) AS moe_on_place"
            "  FROM {object}"
            "  WHERE region_of_birth = 'all'"
            f"  GROUP BY {_GEO}"
            ") WHERE on_citizenship IS DISTINCT FROM on_place"
            "  OR moe_on_citizenship IS DISTINCT FROM moe_on_place"
        ),
        "mustBe": 0,
    },
    {
        "name": "region_cells_within_citizenship_subtotal",
        "description": (
            "Region partition, authored as <= on purpose: for each foreign-"
            "born status (naturalized, noncitizen, foreign_born) at "
            "place_of_birth = 'all', the six region counts sum to AT MOST the "
            "status's region 'all' count per year x geography. Equality holds "
            "everywhere except that from vintage 2023 the noncitizen (and so "
            "the foreign_born) subtotal exceeds its region cells by the "
            "foreign-born population born at sea (32 in 2023, 29 in 2024, all "
            "in Cobb County tract 302.45 and its county/district parents) - "
            "the source is right and is not 'fixed'. NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, citizenship_status,"
            "    MAX(CASE WHEN region_of_birth = 'all'"
            "        THEN population_count END) AS total,"
            "    SUM(CASE WHEN region_of_birth <> 'all'"
            "        THEN population_count END) AS parts,"
            "    COUNT(CASE WHEN region_of_birth <> 'all'"
            "          AND population_count IS NULL THEN 1 END) AS null_parts,"
            "    COUNT(CASE WHEN region_of_birth <> 'all' THEN 1 END) AS n_parts"
            "  FROM {object}"
            "  WHERE place_of_birth = 'all'"
            "    AND citizenship_status IN"
            "      ('naturalized', 'noncitizen', 'foreign_born')"
            f"  GROUP BY {_GEO}, citizenship_status"
            ") WHERE total IS NOT NULL AND null_parts = 0 AND n_parts = 6"
            "  AND parts > total"
        ),
        "mustBe": 0,
    },
    {
        "name": "sparse_axes_follow_the_cross_design",
        "description": (
            "Structural fact of the cross design (the shared axes and "
            "region_of_birth; native_birthplace_detail has its own nesting "
            "check): a non-'all' "
            "region_of_birth appears only with citizenship_status in "
            "('foreign_born', 'naturalized', 'noncitizen') and place_of_birth "
            "= 'all' (the source has no native x region cell); a non-'all' "
            "place_of_birth appears only with citizenship_status = 'all' and "
            "region_of_birth = 'all'. No other cross is published - never a "
            "fabricated zero for a cell the source does not have."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (region_of_birth <> 'all' AND ("
            "    citizenship_status NOT IN"
            "      ('foreign_born', 'naturalized', 'noncitizen')"
            "    OR place_of_birth <> 'all'))"
            " OR (place_of_birth <> 'all' AND ("
            "    citizenship_status <> 'all' OR region_of_birth <> 'all'))"
        ),
        "mustBe": 0,
    },
    {
        "name": "native_birthplace_detail_nests_under_its_place_of_birth",
        "description": (
            "Structural fact of the nested detail axis: a non-'all' "
            "native_birthplace_detail appears only at citizenship_status = "
            "'all' and region_of_birth = 'all', and only under its own "
            "place_of_birth parent - the four other_state_* Census regions "
            "under born_other_state (cells 005-008), puerto_rico, "
            "us_island_areas, and born_abroad_of_american_parents under "
            "native_born_abroad (cells 010-012). Every other row carries "
            "'all'; no other cross is published."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE native_birthplace_detail <> 'all' AND ("
            "   citizenship_status <> 'all' OR region_of_birth <> 'all'"
            f"   OR place_of_birth IS DISTINCT FROM ({_DETAIL_PARENT_SQL}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "native_birthplace_detail_partitions_its_parent",
        "description": (
            "native_birthplace_detail IS a partition of its place_of_birth "
            "parent: at citizenship_status = 'all' and region_of_birth = "
            "'all', the four other_state_* counts sum exactly to the "
            "born_other_state count (cells 005 + 006 + 007 + 008 = 004) and "
            "puerto_rico + us_island_areas + born_abroad_of_american_parents "
            "sum exactly to the native_born_abroad count (010 + 011 + 012 = "
            "009), per year x geography (verified on every bronze row "
            "2020-2024; NULL-guarded, no tolerance, and a group missing a "
            "member is skipped here and caught by the rows-per-geography "
            "check)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, place_of_birth,"
            "    MAX(CASE WHEN native_birthplace_detail = 'all'"
            "        THEN population_count END) AS total,"
            "    SUM(CASE WHEN native_birthplace_detail <> 'all'"
            "        THEN population_count END) AS parts,"
            "    COUNT(CASE WHEN native_birthplace_detail <> 'all'"
            "          AND population_count IS NULL THEN 1 END) AS null_parts,"
            "    COUNT(CASE WHEN native_birthplace_detail <> 'all' THEN 1 END)"
            "      AS n_parts"
            "  FROM {object}"
            "  WHERE citizenship_status = 'all' AND region_of_birth = 'all'"
            "    AND place_of_birth IN ('born_other_state', 'native_born_abroad')"
            f"  GROUP BY {_GEO}, place_of_birth"
            ") WHERE total IS NOT NULL AND null_parts = 0"
            "  AND n_parts = CASE place_of_birth"
            "    WHEN 'born_other_state' THEN"
            f"      {_DETAIL_COUNT_BY_PARENT['born_other_state']}"
            f"    ELSE {_DETAIL_COUNT_BY_PARENT['native_born_abroad']} END"
            "  AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "thirty_four_rows_per_geography",
        "description": (
            "Shape the partition checks assume: every year x geography "
            f"carries exactly {ROWS_PER_GEOGRAPHY} rows (5 citizenship + 4 "
            "place-of-birth + 6 regions x 3 foreign-born statuses + 7 "
            "native-birthplace details) and exactly one (all, all, all, all) "
            "total row with a non-NULL count, so a missing or masked total "
            "surfaces as a failure instead of a silently skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(CASE WHEN citizenship_status = 'all'"
            "          AND place_of_birth = 'all' AND region_of_birth = 'all'"
            "          AND native_birthplace_detail = 'all'"
            "          AND population_count IS NOT NULL THEN 1 END) AS n_total"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            f") WHERE n <> {ROWS_PER_GEOGRAPHY} OR n_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "moe_null_only_on_controlled_total",
        "description": (
            "Co-null rule: the only annotation sentinel in the source is the "
            "controlled total's margin (-555555555 on B05002_001M), so a NULL "
            "population_count_moe appears only on the (all, all, all, all) "
            "row - "
            "every other served or derived margin is present. A NULL margin "
            "elsewhere means a new sentinel in a future vintage and must be "
            "looked at, not passed."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE population_count_moe IS NULL"
            "   AND NOT (citizenship_status = 'all' AND place_of_birth = 'all'"
            "            AND region_of_birth = 'all'"
            "            AND native_birthplace_detail = 'all')"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rows_sum_to_state",
        "description": (
            "Geographic additivity: for every year x citizenship_status x "
            "place_of_birth x region_of_birth x native_birthplace_detail the "
            "159 county counts sum "
            "exactly to the state count - ACS counts at nested geographies of "
            "one vintage come from the same weighted microdata. A dropped or "
            "duplicated county or a mis-assembled FIPS breaks this. District "
            "rows are excluded on purpose: the Census-only SDUs are dropped, "
            "so district rows are not additive to the state (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, citizenship_status, place_of_birth, region_of_birth,"
            "    native_birthplace_detail,"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN population_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL"
            "          THEN population_count END) AS county_sum,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, citizenship_status, place_of_birth, region_of_birth,"
            "    native_birthplace_detail"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND county_sum IS NOT NULL AND county_sum <> state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_rows_sum_to_state",
        "description": (
            "Geographic additivity at tract grain: for every year x "
            "citizenship_status x place_of_birth x region_of_birth x "
            "native_birthplace_detail the 2,796 tract counts sum exactly to "
            "the state count (the 2020-vintage "
            "tracts tile the state). A dropped or duplicated tract or a "
            "mis-assembled GEOID breaks this (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, citizenship_status, place_of_birth, region_of_birth,"
            "    native_birthplace_detail,"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN population_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN tract_geoid IS NOT NULL"
            "          THEN population_count END) AS tract_sum,"
            "    COUNT(CASE WHEN tract_geoid IS NOT NULL"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  GROUP BY year, citizenship_status, place_of_birth, region_of_birth,"
            "    native_birthplace_detail"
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
# 500-char sentence-truncated prefix, so the analytically dangerous facts -
# the hierarchy, the sparse axes, the overlap - must lead.
LIMITATIONS = _acs.compose_limitations(
    "citizenship_status is a hierarchy, not a partition: all = native + "
    "foreign_born and foreign_born = naturalized + noncitizen, so never sum "
    "across it. Each axis is a complete breakdown only with the others "
    "pinned to 'all': region_of_birth values other than 'all' exist only "
    "under citizenship_status foreign_born, naturalized, or noncitizen (the "
    "source has no native x region cell), and place_of_birth values other "
    "than 'all' exist only under citizenship_status 'all', where they "
    "partition the total (born_in_state + born_other_state + "
    "native_born_abroad + foreign_born). native_birthplace_detail values "
    "other than 'all' exist only under their place_of_birth parent, which "
    "they partition: the Census region of the other state of birth "
    "(other_state_northeast, other_state_midwest, other_state_south, "
    "other_state_west) under born_other_state, and puerto_rico, "
    "us_island_areas, and born_abroad_of_american_parents under "
    "native_born_abroad. The foreign_born value on the two "
    "axes is the same people (B05002 cell 013) served twice; do not add the "
    "axes together. foreign_born x region rows are derived as the exact sum "
    "of the naturalized and noncitizen region cells, with a Census "
    "sqrt-sum-of-squares margin (non-integer, served as a float). From "
    "vintage 2023 the noncitizen and foreign_born subtotals exceed the sum "
    "of their six region cells by the foreign-born population born at sea "
    "(32 people in 2023, 29 in 2024, all in Cobb County tract 302.45 and "
    "its county and school-district parents); the region rows therefore "
    "sum to at most, not exactly, the subtotal. The ACS asks citizenship, "
    "not legal status: noncitizen covers lawful permanent residents, "
    "temporary visa holders, humanitarian migrants, and unauthorized "
    "migrants alike. A NULL population_count_moe next to a present "
    "estimate is a controlled estimate (the total is fixed to official "
    "population totals, so no sampling error is published) - never "
    "suppression."
)


def _row_frame(
    df: pl.DataFrame,
    vintage: int,
    key: tuple[str, str, str, str],
    cells: tuple[str, ...],
) -> pl.DataFrame:
    """One served (citizenship, place, region, detail) row per geography.

    A single cell serves the published estimate + published MOE; a multi-cell
    row (foreign_born x region) serves the NULL-propagating sum (never a
    NULL-skipping horizontal sum: a masked member must NULL the sum) and the
    Census sqrt-sum-of-squares MOE under the zero-estimate rule.
    """
    citizenship, place, region, detail = key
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
        pl.lit(citizenship).alias("citizenship_status"),
        pl.lit(place).alias("place_of_birth"),
        pl.lit(region).alias("region_of_birth"),
        pl.lit(detail).alias("native_birthplace_detail"),
        count.alias("population_count"),
        moe.alias("population_count_moe"),
        pl.col("detail_level"),
    )


def _record_born_at_sea_gap(df: pl.DataFrame, vintage: int, manifest) -> None:  # noqa: ANN001
    """Record the state-level region-partition shortfall for the review.

    subtotal - sum(region cells) per foreign-born status at the state row:
    0 everywhere in 2020-2022; 32 (2023) / 29 (2024) on noncitizen only -
    the born-at-sea population the structure doc traced to one Cobb tract.
    """
    # Called on the states group only (one row), before geography assembly.
    if df.height != 1:
        return
    row = df.row(0, named=True)

    def _gap(subtotal: str, cells: tuple[str, ...]) -> int | None:
        parts = [row[f"{c}E"] for c in cells]
        if row[f"{subtotal}E"] is None or any(p is None for p in parts):
            return None
        return row[f"{subtotal}E"] - sum(parts)

    gaps = {
        "naturalized": _gap("B05002_014", _NATURALIZED_REGION_CELLS),
        "noncitizen": _gap("B05002_021", _NONCITIZEN_REGION_CELLS),
    }
    logger.info(f"Vintage {vintage}: state-level born-at-sea gap {gaps}")
    manifest.add_note(f"born_at_sea_gap_{vintage}", gaps)


def transform_group(
    paths: list[Path], vintage: int, level: str, manifest
) -> pl.DataFrame:  # noqa: ANN001
    """One (vintage, level) batch group -> the 34 tidy rows per geography."""
    df = _acs.merge_batches(paths, vintage, level, manifest, expected_batches=2)
    manifest.record_bronze(vintage, df.height)
    _acs.require_columns(df, list(VARIABLES), paths[0].name)

    # Sentinels are NULLed on the RAW cells BEFORE any sum so an annotation
    # value can never leak into a derived row. strict=True on purpose - see
    # the module docstring. Masks are recorded before the SDU drop so the
    # manifest counts match the structure doc's bronze sentinel census.
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in VARIABLES)
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)
    if level == "states":
        _record_born_at_sea_gap(df, vintage, manifest)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)

    long = pl.concat(
        [_row_frame(df, vintage, key, cells) for key, cells in ROW_CELLS.items()]
    )

    for column, map_dict in (
        ("citizenship_status", CITIZENSHIP_BY_CELLS),
        ("place_of_birth", PLACE_BY_CELLS),
        ("region_of_birth", REGION_BY_CELLS),
        ("native_birthplace_detail", DETAIL_BY_CELLS),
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
            "example": "13067030245",
            "description": (
                "11-digit census tract GEOID (2020 boundaries). Populated "
                "only on tract-level rows."
            ),
        },
        _categorical_column(
            "citizenship_status",
            _nativity.CITIZENSHIP_STATUS_VALUES,
            _nativity.CITIZENSHIP_STATUS_DESCRIPTION
            + " In this topic the five values are served at place_of_birth "
            "= 'all' (region_of_birth = 'all' for the subtotals); the six "
            "region_of_birth breakdowns exist only under foreign_born, "
            "naturalized, and noncitizen. foreign_born here and "
            "place_of_birth = 'foreign_born' are the same people (B05002 "
            "cell 013).",
            "foreign_born",
            "Native vs foreign born, and the foreign born by citizenship; "
            "a hierarchy, never summed.",
        ),
        _categorical_column(
            "place_of_birth",
            _nativity.PLACE_OF_BIRTH_VALUES,
            _nativity.PLACE_OF_BIRTH_DESCRIPTION
            + " In this topic the four non-'all' values are served only at "
            "citizenship_status = 'all' and region_of_birth = 'all', where "
            "they partition the total; foreign_born here and "
            "citizenship_status = 'foreign_born' are the same people "
            "(B05002 cell 013). born_other_state and native_born_abroad each "
            "split further on native_birthplace_detail.",
            "born_in_state",
            "Where residents were born: Georgia, another state, abroad as "
            "a citizen, or abroad as a foreign national.",
        ),
        _categorical_column(
            "region_of_birth",
            REGION_OF_BIRTH_VALUES,
            "World region of birth of the foreign-born population, per "
            "the Census B05002 grouping: europe, asia, africa, oceania, "
            "latin_america (Mexico, Central America, the Caribbean, South "
            "America), northern_america (Canada, Bermuda, Greenland, St. "
            "Pierre and Miquelon). 'all' is the status subtotal. Non-'all' "
            "values exist only under citizenship_status foreign_born, "
            "naturalized, and noncitizen at place_of_birth = 'all' - the "
            "source has no region cell for the native population, so no "
            "such row is published. The six regions sum to at most the "
            "subtotal: from vintage 2023 the noncitizen and foreign_born "
            "subtotals also include a few dozen people born at sea (one "
            "Cobb County tract) who belong to no region.",
            "latin_america",
            "World region the foreign born were born in; pin "
            "citizenship_status to a foreign-born status to use it.",
        ),
        _categorical_column(
            "native_birthplace_detail",
            NATIVE_BIRTHPLACE_DETAIL_VALUES,
            "Finer birthplace of the native population born outside "
            "Georgia, nested under place_of_birth (added in contract 1.1.0). "
            "Under place_of_birth = 'born_other_state', the Census region of "
            "the U.S. state of birth: other_state_northeast, "
            "other_state_midwest, other_state_south (the South region, "
            "Georgia itself excluded - it is born_in_state), "
            "other_state_west (B05002 cells 005-008). Under place_of_birth "
            "= 'native_born_abroad': puerto_rico, us_island_areas (American "
            "Samoa, Guam, the Northern Mariana Islands, the U.S. Virgin "
            "Islands), and born_abroad_of_american_parents (born in a "
            "foreign country to at least one U.S.-citizen parent) (cells "
            "010-012). Each group partitions its place_of_birth parent "
            "exactly. 'all' is the parent total and the only value on every "
            "other row: values other than 'all' exist only at "
            "citizenship_status = 'all' and region_of_birth = 'all', under "
            "their own place_of_birth parent.",
            "other_state_south",
            "Region of the other U.S. state of birth, or Puerto Rico / U.S. "
            "Island Areas / born abroad to American parents; pin "
            "place_of_birth to the parent to use it.",
        ),
        {
            "name": "population_count",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 278504,
            "null_meaning": (
                "NULL means the Census published an annotation code "
                "instead of an estimate for this cell (suppressed or "
                "inapplicable); no estimate is masked in vintages "
                "2020-2024 - only the total's margin carries a sentinel."
            ),
            "short_description": (
                "Estimated residents in the nativity / citizenship / "
                "region-of-birth / native-birthplace-detail category."
            ),
            "description": (
                "ACS 5-year estimate of the number of residents in the "
                "(citizenship_status, place_of_birth, region_of_birth, "
                "native_birthplace_detail) cell: the published B05002 cell "
                "(the seven native_birthplace_detail rows included), except "
                "that foreign_born "
                "x region rows are the exact sum of the naturalized and "
                "noncitizen region cells. Survey estimate, not a full "
                "count - see population_count_moe."
            ),
        },
        {
            "name": "population_count_moe",
            "type": "float64",
            "unit": "count",
            "null_meaning": (
                "Controlled estimate: the total population (the all / all "
                "/ all / all row) is fixed to official population totals, so "
                "the "
                "Census publishes no sampling error for it (annotation "
                "-555555555 in the source). Every other margin is present."
            ),
            "description": (
                "90 percent margin of error for population_count. "
                "Published margins are served as-is (cast to float, never "
                "rounded); the six derived foreign_born x region rows carry "
                "the Census sqrt-sum-of-squares approximation over the two "
                "member-cell margins under the zero-estimate rule "
                "(non-integer). Never the headline metric."
            ),
        },
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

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
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="population_count")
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
            "Population by nativity and citizenship from the American "
            "Community Survey 5-year estimates (detailed table B05002, Place "
            "of Birth by Nativity and Citizenship Status), for Georgia at "
            "state, county, school district, and census tract geography, "
            "vintages 2020-2024: the total population split native / foreign "
            "born, the foreign born by citizenship (naturalized U.S. citizen "
            "vs not a U.S. citizen) and by world region of birth, and the "
            "place-of-birth partition of the total (born in Georgia, another "
            "state, native born abroad, foreign born) with the other-state "
            "births by Census region and the native born abroad by Puerto "
            "Rico, U.S. Island Areas, or born abroad to American parents, "
            "each with its 90 percent margin of error."
        ),
        title="Foreign-Born Population (ACS)",
        summary=(
            "How many residents of each Georgia community were born abroad, "
            "whether they have become citizens, and which world region they "
            "come from - ACS 5-year estimates down to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B05002?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        dependent_filters=[
            {
                "primary": "citizenship_status",
                "dependent": "region_of_birth",
                "note": (
                    "region_of_birth values other than 'all' exist only under "
                    "citizenship_status foreign_born, naturalized, or "
                    "noncitizen - pin citizenship_status to one of those "
                    "before breaking down by region; under the default 'all' "
                    "pin the only region row is 'all'."
                ),
            },
            {
                "primary": "place_of_birth",
                "dependent": "native_birthplace_detail",
                "note": (
                    "native_birthplace_detail values other than 'all' exist "
                    "only under their place_of_birth parent - the four "
                    "other_state_* regions under born_other_state; "
                    "puerto_rico, us_island_areas, and "
                    "born_abroad_of_american_parents under native_born_abroad "
                    "- with citizenship_status and region_of_birth at 'all'. "
                    "Under the default 'all' place_of_birth pin the only "
                    "detail row is 'all'."
                ),
            },
        ],
        default_detail="counties",
        # 1.1.0: native_birthplace_detail added. It widens the grain, but its
        # 'all' value carries every 1.0.0 row unchanged (same keys at detail
        # 'all', same values), so it is served as an additive minor bump; a
        # consumer that filters place_of_birth to born_other_state /
        # native_born_abroad without pinning the detail now also gets the
        # detail rows, the same pattern as region_of_birth under the
        # foreign-born statuses.
        version="1.1.0",
        # ACS publishes no suppression markers: the only sentinel is the
        # controlled total's MOE, masked as known-bad and named above.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[_nativity.CITIZENSHIP_STATUS_NON_ADDITIVE],
        value_implications=[
            _nativity.native_birthplace_implication(
                "place_of_birth", _nativity.NATIVE_PLACE_OF_BIRTH_VALUES
            ),
            _nativity.native_birthplace_implication(
                "native_birthplace_detail", tuple(NATIVE_BIRTHPLACE_DETAIL_CELLS)
            ),
        ],
        search_aliases={
            "en": [
                "immigrants",
                "immigrant population",
                "how many immigrants",
                "naturalized citizens",
                "noncitizens",
                "born abroad",
                "born out of state",
                "immigration",
                "citizenship status",
            ],
            "es": [
                "inmigrantes",
                "inmigrante",
                "población inmigrante",
                "ciudadanos naturalizados",
                "no ciudadanos",
                "nacidos en el extranjero",
                "lugar de nacimiento",
                "nacidos en otro estado",
                "inmigración",
                "extranjeros",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("foreign_born_population transform complete")


if __name__ == "__main__":
    main()
