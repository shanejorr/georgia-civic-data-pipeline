"""Transform USDA ERS's 2025 SNAP-authorized Retailer Access Map into food_access.

How many Georgians live far from any store authorized to accept SNAP benefits,
for Georgia, its 159 counties and its 2020 census tracts: the residents (2020
Census) living more than a set distance from the nearest SNAP-authorized store
on ERS's June 2025 store list, measured straight-line and by road, and their
share of the population. USDA's main definition, the default
``distance_threshold``, counts people more than 1 mile from a store in urban
census tracts and more than 10 miles in rural tracts. SNAP-authorized stores
include convenience and dollar stores, so this is low access to any SNAP
store, not to a supermarket.

Bronze: the shared ``data/bronze/health/usda/food_access_sram/`` (this topic's
``topic-status.yaml`` ``bronze:`` field; structure doc + catalog entry G3 of
``docs/health-data-sources.md``), read entirely through
``src/etl/health/usda/_sram.py``: ``2025-sram-fara-data.zip`` (the General
Tract Characteristics, Straight Line Distance and Driving Distance CSVs, each
84,119 2020 tracts nationally, their three variable lookups and a read-me)
and the reference guide HTML (read by hand). The helper pins the file set,
the zip members, the column counts, the lookups' long names of every column
this run uses (``LOOKUP_PINS``), Georgia's 2,791 tracts and its 2020 Census
population (10,711,908, equal to the tracts dimension's ``population_2020`` on
every tract), and stops the run on any drift.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED for the source): this topic is family 1, a resident living
beyond distance X from the nearest SNAP-authorized store. Family 2 (people in
USDA's low-income and low-access tracts) is the sibling topic
``health/usda/low_income_low_access_tracts`` on the same bronze. The seven
distance thresholds and the two distance methods are same-event variants
(criterion 4) served long on two grain categoricals; the population is the key
metric's denominator (criterion 2).

Key metric (§4c): ``pct_population_low_access`` (``proportion``) =
``num_population_low_access`` / ``num_population``, our calculation on every
row (ERS's own shares are rounded to 0.01 points and only used as a check),
with both counts as its ``metric_component`` numerator and denominator. The
numerator is ERS's ``{SD,DD}_SRAM_<threshold>`` count; the denominator is
``POP2020`` from the General file (the only file that has it).

Design decisions (decided by Shane / the orchestrator; judgment items in the
run report):

1. **Tract, county and state rows.** ERS publishes 2020 census tracts, which
   join the tracts dimension (``tract_geoid``; ``county_fips`` NULL on tract
   rows, ``HEALTH_DOMAIN_CONFIG``). Each county row sums its tracts'
   low-access counts and ``POP2020`` (county = the GEOID prefix, checked
   against ERS's county name, the counties dimension and the tracts
   dimension's ``county_fips``); the state row sums all 2,791 tracts. The
   share is the summed count over the summed population, never an average
   of tract shares. Our calculation, said in ``limitations`` and ``usage``.
   2 methods x 7 thresholds x (2,791 + 159 + 1) = 41,314 rows.
2. **``distance_method``: ``straight_line`` and ``driving``** (no total,
   ``non_additive``): the same residents measured two ways, from the SD and
   DD files. ``straight_line`` is first in the enum, so MCP's
   ``recommended_query`` defaults to it.
3. **``distance_threshold``: seven values,** the same vocabulary and order as
   ``health/usda/food_access_2019``: ERS's three combined urban/rural
   definitions (``LAPOP1_10``, USDA's main definition and the default pin;
   ``LAPOP05_10``; ``LAPOP1_20``) and its four single distances applied to
   every tract (``lapophalf``, ``lapop1``, ``lapop10``, ``lapop20``). The
   single distances answer "how many people live more than 10 miles from a
   SNAP store?" and are published counts of the same event (preserve bronze
   granularity); keeping all seven, not only the three urban/rural ones, is a
   judgment item. The thresholds nest and ``num_population`` repeats on every
   threshold row, so the column is ``non_additive``; a quality check keeps
   the nesting. Every run checks, on every tract and both methods, that each
   combined count is exactly the single-distance count of the tract's
   urban/rural rule (``LAPOP1_10`` = ``lapop1`` if ``Urban`` else
   ``lapop10``; ``LAPOP05_10`` = ``lapophalf`` / ``lapop10``; ``LAPOP1_20`` =
   ``lapop1`` / ``lapop20``), that the single distances nest, that no count
   exceeds ``POP2020``, and that ERS's shares equal count / ``POP2020`` x 100
   to within 0.005 (so ``POP2020`` is ERS's denominator), blank exactly on
   the zero-population tracts (``tract_count_checks`` on the manifest).
4. **Zero-population and water tracts.** The 7 special-use ``98xxxx`` tracts
   (``_sram.ZERO_POPULATION_TRACTS``) have ``POP2020`` 0 and every count 0:
   their rows are kept with ``num_population`` 0 and the key metric NULL
   (0/0, ``null_meaning``; 98 rows). The tracts dimension's 5 water-only
   ``99xxxx`` tracts (``_sram.DIMENSION_TRACTS_NOT_IN_SRAM``) are not in
   ERS's file and have no rows (said in ``limitations``).
5. **Counts are rounded estimates: ``zero_is_real=False``,
   ``suppressed_to_null=False``.** ERS suppresses nothing and leaves no count
   blank. But it places each tract's people on a grid from LandScan USA 2020
   population density patterns and rounds each count separately: the six
   one-race counts beyond a distance differ from the population count beyond
   that distance by up to 2 people on 1,176 (straight-line) and 1,212
   (driving) of the 2,791 tracts at half a mile, while the six tract race
   totals add up to ``POP2020`` exactly (structure doc). So a 0 can be less
   than one person rounded down. Recomputed on every run
   (``rounded_estimates_evidence`` on the manifest; the figures here are
   pinned by ``check_documented_figures``).
6. **``year`` = 2025**, the store list (SNAP-authorized stores as of June
   2025, USDA's Store Tracking and Redemption System). The population is the
   2020 Census on 2020 tracts, placed within tracts from LandScan USA 2020
   density patterns; ERS released the map in July 2026. One release, said in
   ``year_meaning``. Neither it nor the ``year`` description pairs an
   "N-year" span with "overlap", which would make Data Talk apply its ACS
   survey wording (``planning.overlapping_period_years``).
7. **Left out of gold** (``source_columns_not_served`` on the manifest):
   every count built on ``TractLOWI`` (``LALOWI*``, ``lalowi*``,
   ``TractLOWI``: ERS's low-income population sums to 69% of Georgia's
   people, implausible for people at or below 200% of poverty; structure
   doc), housing-unit counts (``lahunv*``, ``lasnap*``, ``OHU2020``,
   ``TractHUNV``, ``TractSNAP``), subgroups (children, seniors, race groups,
   Hispanic people, veterans; the race groups overlap Hispanic, so they
   could never go on ``demographic``), every ``*share`` column, the tract
   flags (``LILATracts_*``, ``LA*``, ``LATracts*``, ``HUNVFlag``), ``Urban``
   and the tract context columns.
8. **Wording.** "Low access to any SNAP-authorized store", never "food
   desert": the store list includes convenience and dollar stores, so rural
   low access nearly vanishes (1,182 Georgians beyond 10 miles straight-line)
   and the highest county shares are suburbs (Forsyth 37.0%, Fayette 35.5%
   straight-line). ``limitations`` says, inside Data Talk's 500-character
   cut, that it is any SNAP store, that it is not comparable with
   ``health/usda/food_access_2019`` or USDA's low-income and low-access
   (LILA) tract designation, and that county and state rows are our sums.
9. **Driving is not always above straight-line.** Driving counts are at
   least the straight-line counts on every tract and threshold except one
   Gwinnett tract (``13135050570``) at the two half-mile thresholds, 3
   people fewer by road (``driving_below_straight_line`` on the manifest,
   pinned). So no driving >= straight-line quality check is authored.

Reading: ``_sram.read_general`` (typed ``POP2020``, ``Urban``, group
quarters; Georgia only) and ``_sram.read_distance`` for each method (Georgia
rows, prefix stripped, still text; ``read_bronze_file(zip_member=...,
infer_schema_length=0, return_loss=True, encoding="utf8-lossy")`` under the
hood, read loss recorded and blocking; the national rows of each distance
member are its bronze rows, the other states' rows filtered as
``state_not_georgia``). Counts are cast with ``_sram.to_int`` (strict: a cell
that is not a whole number stops the run; a blank count stops it too). The
race columns are read only for the rounding evidence (decision 5) and are
not pinned in the lookup (their long names mix "or" and "and").

Filters: only the state filter (in the helper). The 5,582 Georgia
tract-method rows become 39,074 tract rows (x 7 thresholds) plus 2,226 county
rows and 14 state rows (``row_build`` note).

Dedup tie-break: a documented no-op. Every tract, county and state row is
built once per method and threshold (the collision guard and the
grain-uniqueness check confirm); ``sort_col="num_population"`` would keep the
larger population if a key ever repeated.

§4b masks: none. Every count is a whole number from 0 to its tract's
``POP2020`` (checked). Extreme but conceivable, preserved and documented on
the key metric: Chattahoochee County (13053), mostly the Fort Benning army post
(23% of its residents live in group quarters), 56.1% straight-line and 68.1%
driving at USDA's main definition, the highest. ``check_documented_figures``
stops the run if it or any figure the prose quotes moves.

Quality checks authored (§15b): the key metric as numerator / population,
NULL exactly where the population is 0; the seven thresholds nesting within
each place and method; on tract rows, the combined definitions following one
urban/rural rule; one population per place across methods and thresholds;
tract rows summing exactly to their county rows and county rows to the state
row, both counts, per method and threshold; the completeness grid (2,791
tract rows, 159 county rows and 1 state row per method and threshold; 2
methods; 7 thresholds; 14 pairs); a population of 0 only on the 7 special-use
tracts; the state population equal to the 2020 Census count; counts never
NULL; the low-access count at most the population; year 2025 only.

Usage:
    uv run python -m src.etl.health.usda.food_access.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.usda import _sram
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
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
    HEALTH_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "food_access"
BRONZE_DIR = _sram.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/food_access")

YEAR = _sram.YEAR  # 2025: the store list labels the release (see YEAR_MEANING)
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
GEORGIA_POPULATION_2020 = _sram.GEORGIA_POPULATION_2020
NUM_TRACTS = _sram.NUM_GEORGIA_TRACTS
NUM_COUNTIES = _sram.NUM_GEORGIA_COUNTIES
ZERO_POPULATION_TRACTS = _sram.ZERO_POPULATION_TRACTS
WATER_TRACTS = _sram.DIMENSION_TRACTS_NOT_IN_SRAM

# =============================================================================
# 2. Source columns and categorical maps
# =============================================================================

POP_COL = _sram.POP_COL  # POP2020 (General file only)
URBAN_COL = _sram.URBAN_COL
GQ_COUNT_COL = _sram.GQ_COUNT_COL
GQ_FLAG_COL = _sram.GQ_FLAG_COL

METHODS = list(_sram.DISTANCE_METHODS)  # straight_line first (enum order)
MAIN_METHOD = METHODS[0]
# Column prefix of each method's member -> gold distance_method value.
PREFIX_TO_METHOD = {prefix: method for method, prefix in _sram.DISTANCE_METHODS.items()}

# Gold distance_threshold value -> ERS count column (after the prefix). Order
# is the contract enum order and food_access_2019's: USDA's main definition
# first (MCP's recommended_query default is the first enum value).
THRESHOLDS: dict[str, str] = {
    "1_mile_urban_10_miles_rural": "LAPOP1_10",
    "half_mile_urban_10_miles_rural": "LAPOP05_10",
    "1_mile_urban_20_miles_rural": "LAPOP1_20",
    "all_tracts_half_mile": "lapophalf",
    "all_tracts_1_mile": "lapop1",
    "all_tracts_10_miles": "lapop10",
    "all_tracts_20_miles": "lapop20",
}
THRESHOLD_VALUES = list(THRESHOLDS)
MAIN_THRESHOLD = THRESHOLD_VALUES[0]
SOURCE_TO_THRESHOLD = {src: gold for gold, src in THRESHOLDS.items()}
COUNT_COLUMNS = list(THRESHOLDS.values())

# Single distances, nearest first (ERS's field suffix): a person beyond one
# is beyond every nearer one.
SINGLE_DISTANCES: dict[str, str] = {
    "lapophalf": "half",
    "lapop1": "1",
    "lapop10": "10",
    "lapop20": "20",
}
# Combined definition -> (its urban single distance, its rural one).
COMBINED_PARTS: dict[str, tuple[str, str]] = {
    "LAPOP1_10": ("lapop1", "lapop10"),
    "LAPOP05_10": ("lapophalf", "lapop10"),
    "LAPOP1_20": ("lapop1", "lapop20"),
}
SHARE_COLUMNS = [f"{c}share" for c in SINGLE_DISTANCES]
SHARE_TOLERANCE_PCT = 0.005 + 1e-9  # ERS rounds its percent shares to 0.01
# One-race groups (they add up to POP2020 in Georgia): rounding evidence only.
RACE_GROUPS = ("white", "black", "asian", "nhopi", "aian", "omultir")
RACE_COLUMNS = [f"la{r}{d}" for d in SINGLE_DISTANCES.values() for r in RACE_GROUPS]

# Every distance-member column the run reads (after the prefix); a missing one
# stops it (an unmatched column would otherwise NULL silently).
REQUIRED_COLUMNS = [*COUNT_COLUMNS, *SHARE_COLUMNS, *RACE_COLUMNS]
ERA_SIGNATURES = {_sram.ERA: REQUIRED_COLUMNS}

# Lookup long names (after the method's lead) of the columns the gold and its
# checks are built from, pinned so a re-defined column cannot slip through.
LOOKUP_PINS: dict[str, str] = {
    "LAPOP1_10": (
        "Low access, population at 1 mile for urban areas and 10 miles for "
        "rural areas, number"
    ),
    "LAPOP05_10": (
        "Low access, population at 1/2 mile for urban areas and 10 miles for "
        "rural areas, number"
    ),
    "LAPOP1_20": (
        "Low access, population at 1 mile for urban areas and 20 miles for "
        "rural areas, number"
    ),
    "lapophalf": "Low access, population at 1/2 mile, number",
    "lapop1": "Low access, population at 1 mile, number",
    "lapop10": "Low access, population at 10 miles, number",
    "lapop20": "Low access, population at 20 miles, number",
    "lapophalfshare": "Low access, population at 1/2 mile, share",
    "lapop1share": "Low access, population at 1 mile, share",
    "lapop10share": "Low access, population at 10 miles, share",
    "lapop20share": "Low access, population at 20 miles, share",
}

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_METRIC = "pct_population_low_access"
NUMERATOR = "num_population_low_access"
DENOMINATOR = "num_population"
METRIC_COLUMNS = [NUMERATOR, DENOMINATOR, KEY_METRIC]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "distance_method",
    "distance_threshold",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "distance_method": pl.Utf8,
    "distance_threshold": pl.Utf8,
    NUMERATOR: pl.Int64,
    DENOMINATOR: pl.Int64,
    KEY_METRIC: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = [
    "year",
    "county_fips",
    "tract_geoid",
    "distance_method",
    "distance_threshold",
]
_GRAIN_TAIL = ["distance_method", "distance_threshold"]
DEDUP_KEYS = {
    "tract": ["year", "tract_geoid", *_GRAIN_TAIL],
    "county": ["year", "county_fips", *_GRAIN_TAIL],
    "state": ["year", *_GRAIN_TAIL],
}

SHARE_TOLERANCE = 1e-9  # key metric vs its recomputation in SQL

# =============================================================================
# 4. Quality checks (§15b)
# =============================================================================

# Short aliases for the pivoted threshold counts in the nesting checks.
_ALIAS = {
    "1_mile_urban_10_miles_rural": "u1r10",
    "half_mile_urban_10_miles_rural": "uhr10",
    "1_mile_urban_20_miles_rural": "u1r20",
    "all_tracts_half_mile": "d_half",
    "all_tracts_1_mile": "d1",
    "all_tracts_10_miles": "d10",
    "all_tracts_20_miles": "d20",
}
_PIVOT = ", ".join(
    f"MAX(CASE WHEN distance_threshold = '{v}' THEN {NUMERATOR} END) AS {a}"
    for v, a in _ALIAS.items()
)
_PLACE_METHOD = "year, county_fips, tract_geoid, distance_method"
# A tract's combined count is its urban or its rural single-distance count,
# so a place's combined total lies between the two single-distance totals.
_NEST_VIOLATION = " OR ".join(
    [
        "d_half < d1",
        "d1 < d10",
        "d10 < d20",
        "uhr10 < u1r10",
        "u1r10 < u1r20",
        "u1r10 > d1",
        "u1r10 < d10",
        "uhr10 > d_half",
        "uhr10 < d10",
        "u1r20 > d1",
        "u1r20 < d20",
    ]
)
# On a tract, all three combined counts follow the tract's one rule: the
# urban single distances, or the rural ones.
_URBAN_RURAL_RULE = (
    "(u1r10 = d1 AND uhr10 = d_half AND u1r20 = d1)"
    " OR (u1r10 = d10 AND uhr10 = d10 AND u1r20 = d20)"
)
_COUNTS_NOT_NULL = f"{NUMERATOR} IS NOT NULL AND {DENOMINATOR} IS NOT NULL"
_IS_STATE = "county_fips IS NULL AND tract_geoid IS NULL"


def _sums_match(level_filter: str, total_filter: str, group: str) -> str:
    """Rows of one level sum exactly to their total row, both counts (SQL)."""
    return (
        f"SELECT COUNT(*) FROM (SELECT {group},"
        f" SUM(CASE WHEN {level_filter} THEN {NUMERATOR} END) AS pn,"
        f" MAX(CASE WHEN {total_filter} THEN {NUMERATOR} END) AS tn,"
        f" SUM(CASE WHEN {level_filter} THEN {DENOMINATOR} END) AS pp,"
        f" MAX(CASE WHEN {total_filter} THEN {DENOMINATOR} END) AS tp"
        " FROM {object} WHERE "
        f"({level_filter}) OR ({total_filter}) GROUP BY {group})"
        " WHERE pn IS DISTINCT FROM tn OR pp IS DISTINCT FROM tp"
    )


QUALITY_CHECKS = [
    {
        "name": "key_metric_is_low_access_over_population",
        "description": (
            f"{KEY_METRIC} equals {NUMERATOR} / {DENOMINATOR} (within "
            f"{SHARE_TOLERANCE}) wherever the population is above 0, and is "
            "NULL exactly where it is 0 (the 7 special-use tracts with no "
            "residents): our calculation on every row."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({DENOMINATOR} > 0 AND "
            f"({KEY_METRIC} IS NULL OR ABS({KEY_METRIC} - {NUMERATOR}::DOUBLE"
            f" / {DENOMINATOR}) > {SHARE_TOLERANCE})) OR ({DENOMINATOR} = 0 "
            f"AND {KEY_METRIC} IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "distance_thresholds_nest",
        "description": (
            "For every place and distance_method, the low-access counts nest: "
            "half a mile >= 1 mile >= 10 miles >= 20 miles for the single "
            "distances; half mile urban / 10 miles rural >= 1 mile urban / 10 "
            "miles rural >= 1 mile urban / 20 miles rural; and each combined "
            "definition lies between the single-distance totals it is built "
            "from (a tract counts its urban or its rural distance)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_PLACE_METHOD}, {_PIVOT}"
            f" FROM {{object}} GROUP BY {_PLACE_METHOD}) WHERE {_NEST_VIOLATION}"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_combined_definitions_follow_one_urban_rural_rule",
        "description": (
            "For every tract and distance_method, the three combined "
            "definitions equal the tract's urban single distances (1 mile, "
            "half a mile, 1 mile) or its rural ones (10, 10 and 20 miles): "
            "ERS applies one urban/rural rule per tract."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_PLACE_METHOD}, {_PIVOT}"
            " FROM {object} WHERE tract_geoid IS NOT NULL"
            f" GROUP BY {_PLACE_METHOD}) WHERE NOT ({_URBAN_RURAL_RULE})"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_population_per_place",
        "description": (
            f"{DENOMINATOR} is the same on every distance_method and "
            "distance_threshold row of a tract, county or the state: one 2020 "
            "population divides every row, so it never adds across them."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, tract_geoid FROM "
            "{object} GROUP BY year, county_fips, tract_geoid HAVING "
            f"MIN({DENOMINATOR}) <> MAX({DENOMINATOR}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "tracts_sum_to_county_rows",
        "description": (
            "For every distance_method and distance_threshold, a county's "
            "tract rows (the county is the tract GEOID's first five digits) "
            f"sum exactly to its county row, for both {NUMERATOR} and "
            f"{DENOMINATOR}: county rows are our sums of ERS's tracts."
        ),
        "dimension": "consistency",
        "query": _sums_match(
            "tract_geoid IS NOT NULL",
            "county_fips IS NOT NULL",
            "year, distance_method, distance_threshold, "
            "COALESCE(county_fips, LEFT(tract_geoid, 5))",
        ),
        "mustBe": 0,
    },
    {
        "name": "counties_sum_to_state_row",
        "description": (
            "For every distance_method and distance_threshold, the 159 county "
            f"rows sum exactly to the state row, for both {NUMERATOR} and "
            f"{DENOMINATOR}: both are sums of the same 2,791 tracts."
        ),
        "dimension": "consistency",
        "query": _sums_match(
            "county_fips IS NOT NULL",
            _IS_STATE,
            "year, distance_method, distance_threshold",
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_county_state_rows_per_method_and_threshold",
        "description": (
            "Every year has both distance methods, all seven thresholds and "
            "all 14 pairs of them, and each pair has exactly one state row, "
            f"one row for each of Georgia's {NUM_COUNTIES} counties and one "
            f"for each of ERS's {NUM_TRACTS:,} Georgia tracts."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT year, distance_method,"
            " distance_threshold,"
            f" COUNT(*) FILTER (WHERE {_IS_STATE}) AS n_state,"
            " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS n_county_rows,"
            " COUNT(DISTINCT county_fips) AS n_counties,"
            " COUNT(*) FILTER (WHERE tract_geoid IS NOT NULL) AS n_tract_rows,"
            " COUNT(DISTINCT tract_geoid) AS n_tracts"
            " FROM {object} GROUP BY year, distance_method, distance_threshold)"
            f" WHERE n_state <> 1 OR n_county_rows <> {NUM_COUNTIES}"
            f" OR n_counties <> {NUM_COUNTIES} OR n_tract_rows <> {NUM_TRACTS}"
            f" OR n_tracts <> {NUM_TRACTS})"
            " + (SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(DISTINCT distance_method) AS n_methods,"
            " COUNT(DISTINCT distance_threshold) AS n_thresholds,"
            " COUNT(DISTINCT distance_method || '|' || distance_threshold)"
            " AS n_pairs FROM {object} GROUP BY year)"
            f" WHERE n_methods <> {len(METHODS)}"
            f" OR n_thresholds <> {len(THRESHOLD_VALUES)}"
            f" OR n_pairs <> {len(METHODS) * len(THRESHOLD_VALUES)})"
        ),
        "mustBe": 0,
    },
    {
        "name": "zero_population_only_on_special_use_tracts",
        "description": (
            f"{DENOMINATOR} is 0 only on tract rows of the "
            f"{len(ZERO_POPULATION_TRACTS)} special-use tracts with no "
            "residents (GEOIDs whose tract code starts 98), and on all of them."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT (SELECT COUNT(*) FROM {object} WHERE "
            f"{DENOMINATOR} = 0 AND (tract_geoid IS NULL OR "
            "SUBSTR(tract_geoid, 6, 2) <> '98'))"
            " + (SELECT ABS(COUNT(DISTINCT tract_geoid) - "
            f"{len(ZERO_POPULATION_TRACTS)}) FROM {{object}} "
            f"WHERE {DENOMINATOR} = 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_population_is_2020_census_count",
        "description": (
            f"The state row's {DENOMINATOR} is {GEORGIA_POPULATION_2020:,}, "
            "Georgia's 2020 Census population: ERS's tracts cover every "
            "resident (the tracts it leaves out are water)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_IS_STATE}"
            f" AND {DENOMINATOR} IS DISTINCT FROM {GEORGIA_POPULATION_2020}"
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_never_null",
        "description": (
            "ERS suppresses nothing and publishes every tract count, so a "
            "NULL count can only be a transform defect."
        ),
        "dimension": "completeness",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE NOT ({_COUNTS_NOT_NULL})",
        "mustBe": 0,
    },
    {
        "name": "low_access_at_most_population",
        "description": (
            f"{NUMERATOR} never exceeds {DENOMINATOR}: the residents beyond a "
            "distance are some of the place's residents."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_COUNTS_NOT_NULL}"
            f" AND {NUMERATOR} > {DENOMINATOR}"
        ),
        "mustBe": 0,
    },
    {
        "name": "single_release_year_2025",
        "description": (
            f"One release: every row has year {YEAR} (the store-list year; "
            f"at or after the health domain floor, {FIRST_HEALTH_YEAR})."
        ),
        "dimension": "consistency",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE year <> {YEAR}",
        "mustBe": 0,
    },
]

# =============================================================================
# 5. Contract prose
# =============================================================================

# Figures the prose quotes, pinned; check_documented_figures stops the run if
# the data no longer gives them (state shares rounded to 0.1 point).
DOCUMENTED_STATE_PCT: dict[str, dict[str, float]] = {
    "straight_line": {
        "1_mile_urban_10_miles_rural": 12.8,
        "half_mile_urban_10_miles_rural": 35.4,
        "1_mile_urban_20_miles_rural": 12.8,
        "all_tracts_half_mile": 59.9,
        "all_tracts_1_mile": 31.6,
    },
    "driving": {
        "1_mile_urban_10_miles_rural": 28.2,
        "half_mile_urban_10_miles_rural": 49.5,
        "1_mile_urban_20_miles_rural": 28.0,
        "all_tracts_half_mile": 76.1,
        "all_tracts_1_mile": 51.4,
    },
}
DOCUMENTED_STATE_COUNTS: dict[str, dict[str, int]] = {
    "straight_line": {
        "1_mile_urban_10_miles_rural": 1_376_441,
        "all_tracts_10_miles": 1_182,
        "all_tracts_20_miles": 0,
    },
    "driving": {
        "1_mile_urban_10_miles_rural": 3_018_574,
        "all_tracts_10_miles": 21_827,
        "all_tracts_20_miles": 1_567,
    },
}
# Highest county shares at the main definition (county FIPS, percent):
# Chattahoochee, Forsyth, Fayette.
DOCUMENTED_TOP_COUNTIES: dict[str, list[tuple[str, float]]] = {
    "straight_line": [("13053", 56.1), ("13117", 37.0), ("13113", 35.5)],
    "driving": [("13053", 68.1), ("13117", 63.7), ("13113", 56.8)],
}
# Counties with nobody low-access at the main definition (driving: Evans,
# Haralson).
DOCUMENTED_ZERO_COUNTIES = {"straight_line": 60, "driving": 2}
DOCUMENTED_ZERO_COUNTIES_DRIVING = ["13109", "13143"]
DOCUMENTED_CHATTAHOOCHEE_GQ_PCT = 23
DOCUMENTED_GROUP_QUARTERS = 255_178
DOCUMENTED_GQ_TRACTS = 15
# Rounding evidence (module docstring, decision 5): tracts whose one-race
# counts beyond half a mile do not add up to the count beyond half a mile,
# and the largest gap.
DOCUMENTED_ROUNDING = {
    "half_mile_tracts_differing": {"straight_line": 1_176, "driving": 1_212},
    "max_abs_difference": 2,
}
# The only tract x threshold cells where the driving count is below the
# straight-line count (module docstring, decision 9).
DOCUMENTED_DRIVING_BELOW = [
    {
        "tract_geoid": "13135050570",
        "source_column": "LAPOP05_10",
        "straight_line": 4038,
        "driving": 4035,
    },
    {
        "tract_geoid": "13135050570",
        "source_column": "lapophalf",
        "straight_line": 4038,
        "driving": 4035,
    },
]

YEAR_MEANING = (
    f"year {YEAR} is the date of ERS's store list: the stores authorized to "
    f"accept SNAP benefits as of {_sram.STORE_LIST_DATE} (USDA's Store "
    "Tracking and Redemption System). The people counted are the 2020 Census "
    "population on 2020 census tracts, which ERS placed within each tract "
    "using LandScan USA 2020 population density patterns, so each figure says "
    "how many 2020 residents lived far from a June 2025 store, not how many "
    f"Georgians lived far from a store in {YEAR}. ERS released the map in "
    f"{_sram.RELEASE_DATE}; it is one release, not a series, and no other "
    "year is in this table."
)

LIMITATIONS = (
    "Low access to any SNAP-authorized store, not to a supermarket: a "
    "resident counts when the nearest store accepting SNAP benefits in June "
    "2025, including convenience and dollar stores, is beyond the distance. "
    "Not a 'food desert' measure, and not comparable with "
    "health/usda/food_access_2019 (supermarkets, 2010 tracts, a 2019 store "
    "list) or with USDA's low-income and low-access (LILA) tract designation. "
    "County and state rows are our sums of ERS's tract counts. "
    f"One release (year {YEAR} labels the store list; the people are the "
    "2020 Census population on 2020 tracts; see year_meaning). Because small "
    "stores count, rural low access nearly vanishes (1,182 Georgians live "
    "more than 10 miles from a SNAP store in a straight line, 21,827 by road) "
    "and, after Chattahoochee County (mostly the Fort Benning army post), the "
    "highest county shares are suburbs where homes are more than a mile from "
    "any store (Forsyth 37.0%, Fayette 35.5% at USDA's main definition, "
    "straight-line); 60 counties show 0 people low-access by that definition "
    "straight-line, 2 by road. "
    f"Pin one distance_method ({MAIN_METHOD}: straight-line distance; "
    "driving: along roads) and one distance_threshold "
    f"({MAIN_THRESHOLD}: USDA's main definition, more than 1 mile in an urban "
    "census tract and more than 10 miles in a rural one): the methods measure "
    "the same people, and the thresholds nest. ERS calls a tract urban when "
    "its population-weighted center lies in a Census Bureau urban area (at "
    "least 5,000 people or 2,000 housing units). Distance runs from where ERS "
    "placed each tract's people (LandScan USA 2020 density patterns) to the "
    "nearest store and ignores whether people have a vehicle, transit, prices "
    "and store quality. Driving counts are at least the straight-line counts "
    "everywhere but one Gwinnett tract, which has 3 fewer people beyond half a "
    "mile by road. Tract counts are ERS's "
    "rounded estimates, so a 0 can be less than one person rather than "
    "nobody, and a county's sum can differ by a few people from an unrounded "
    "total. "
    "Residents of group quarters (dormitories, barracks, prisons, nursing "
    f"homes: {DOCUMENTED_GROUP_QUARTERS:,} Georgians in ERS's file) count "
    f"where they live; ERS marks {DOCUMENTED_GQ_TRACTS} Georgia tracts where "
    "at least 67% of residents live in group quarters. ERS suppresses "
    f"nothing. The {len(ZERO_POPULATION_TRACTS)} special-use tracts with no "
    "residents (tract codes 98xxxx) have counts of 0 and a NULL share; the "
    f"tracts dimension's {len(WATER_TRACTS)} water-only tracts (99xxxx) are "
    "not in ERS's file and have no rows. Not served: ERS's counts for "
    "low-income people, children, seniors, race and ethnicity groups, "
    "veterans, households without a vehicle and SNAP households, its tract "
    "flags (including the LILA flags) and its tract context columns."
)

USAGE = (
    "Star-schema fact table at state, county and 2020 census-tract grain, one "
    f"release (year {YEAR}). Join the counties dimension on county_fips "
    "(county rows) and the tracts dimension on tract_geoid (tract rows; it "
    "gives each tract's county); the Georgia row has both NULL. Always pin "
    f"distance_method ({MAIN_METHOD} is the default) and distance_threshold "
    f"({MAIN_THRESHOLD} is USDA's main low-access definition): the methods "
    "measure the same residents and the thresholds nest, so never add rows "
    "across either. For several places, pool as "
    f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one method and threshold, "
    f"never an average of shares. {DENOMINATOR} repeats on every method and "
    "threshold row of a place: never add it across them. Tract rows add up "
    "exactly to their county rows, and county rows to the Georgia row. County "
    "and state figures are our calculation, sums of ERS's 2020 census-tract "
    "counts. Read directly with DuckDB over Parquet."
)

NON_ADDITIVE = [
    {
        "column": "distance_method",
        "reason": (
            "Straight-line and driving distance measure the same residents "
            f"two ways, and {DENOMINATOR} is the place's whole 2020 "
            "population on both. A sum across methods is not a total: pick "
            "one method."
        ),
    },
    {
        "column": "distance_threshold",
        "reason": (
            "The thresholds count the same residents at different distances: "
            "everyone beyond 1 mile is also beyond half a mile, and the "
            "urban/rural definitions overlap the single distances they are "
            f"built from. {DENOMINATOR} is the place's whole 2020 population, "
            "repeated on every threshold row. A sum across thresholds is not "
            "a total: pick one threshold."
        ),
    },
]

_ROUNDED = (
    "ERS's tract counts are rounded estimates (people placed within the tract "
    "from population density patterns), so a 0 can be less than one person."
)

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": YEAR,
        "description": (
            f"{YEAR}, the date of ERS's store list (SNAP-authorized stores as "
            f"of {_sram.STORE_LIST_DATE}); the population is from the 2020 "
            "Census (see year_meaning). One release."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13117",
        "description": (
            "5-digit county FIPS code (FK to the counties dimension), set on "
            "county rows. NULL on tract rows (the tracts dimension gives each "
            "tract's county) and on the Georgia row."
        ),
        "null_meaning": (
            "Tract row (the row's geography is tract_geoid) or the Georgia (state) row."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "example": "13117130304",
        "description": (
            "11-digit 2020 census tract GEOID (FK to the tracts dimension), set "
            "on tract rows. NULL on county rows and the Georgia row. ERS's "
            f"{NUM_TRACTS:,} Georgia tracts: the tracts dimension's "
            f"{len(WATER_TRACTS)} water-only tracts (99xxxx) have no rows, and "
            f"its {len(ZERO_POPULATION_TRACTS)} special-use tracts with no "
            "residents (98xxxx) have rows with a population of 0."
        ),
        "null_meaning": "County row (county_fips) or the Georgia (state) row.",
    },
    {
        "name": "distance_method",
        "type": "string",
        "nullable": False,
        "validValues": METHODS,
        "example": MAIN_METHOD,
        "label": "Distance Method",
        "short_description": (
            "How distance to the nearest SNAP-authorized store is measured; "
            f"{MAIN_METHOD} is the default."
        ),
        "description": (
            "How ERS measured the distance from where people live to the "
            "nearest SNAP-authorized store: straight_line (a straight line, "
            "'as the crow flies') or driving (along the road network). Both "
            "measure the same residents: pick one, never add across them. "
            "Road distances are longer, so driving counts are at least the "
            "straight-line counts everywhere but one Gwinnett tract (3 fewer "
            "people beyond half a mile by road)."
        ),
    },
    {
        "name": "distance_threshold",
        "type": "string",
        "nullable": False,
        "validValues": THRESHOLD_VALUES,
        "example": MAIN_THRESHOLD,
        "label": "Distance Threshold",
        "short_description": (
            "How far from a SNAP-authorized store counts as low access; "
            f"{MAIN_THRESHOLD} is USDA's main definition."
        ),
        "description": (
            "The distance to the nearest SNAP-authorized store beyond which a "
            "resident counts as having low access. USDA's urban/rural "
            f"definitions: {MAIN_THRESHOLD} (USDA's main definition: more than "
            "1 mile in urban tracts, more than 10 miles in rural tracts), "
            "half_mile_urban_10_miles_rural and 1_mile_urban_20_miles_rural. "
            "One distance for every tract, urban or rural: all_tracts_half_"
            "mile, all_tracts_1_mile, all_tracts_10_miles and all_tracts_20_"
            "miles. ERS calls a tract urban when its population-weighted "
            "center lies in a Census Bureau urban area (at least 5,000 people "
            "or 2,000 housing units), rural otherwise. The thresholds nest (a "
            "resident beyond 1 mile is also beyond half a mile): pick one, "
            "never add across them."
        ),
    },
    {
        "name": NUMERATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "label": "Residents with Low Access",
        "example": 92896,
        "null_meaning": (
            "Never NULL: ERS publishes a count for every tract and suppresses nothing."
        ),
        "description": (
            "Residents (2020 Census) living beyond the distance threshold from "
            "the nearest SNAP-authorized store as of June 2025, by the row's "
            "distance_method: ERS's count for a tract; the sum of its tract "
            f"counts for a county or Georgia (our calculation). {_ROUNDED} "
            f"The numerator of {KEY_METRIC}."
        ),
    },
    {
        "name": DENOMINATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "label": "Population (2020 Census)",
        "example": 251283,
        "null_meaning": (
            "Never NULL: every Georgia tract in ERS's file has a 2020 Census "
            "population (0 on the 7 special-use tracts with no residents)."
        ),
        "description": (
            "The 2020 Census population: ERS's tract count (equal to the "
            "tracts dimension's population_2020), summed for a county or "
            f"Georgia ({GEORGIA_POPULATION_2020:,}). 0 on the "
            f"{len(ZERO_POPULATION_TRACTS)} special-use tracts with no "
            "residents. The same on every distance_method and "
            "distance_threshold row of a place: never add it across them. "
            f"The denominator of {KEY_METRIC}."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Share of Residents with Low Access to a SNAP-Authorized Store",
        "example": 0.3697,
        "null_meaning": (
            f"NULL only on the {len(ZERO_POPULATION_TRACTS)} special-use tracts "
            f"with no residents ({DENOMINATOR} 0): a share of nobody is "
            "undefined."
        ),
        "short_description": (
            "Share of residents living beyond the distance threshold from the "
            "nearest SNAP-authorized store."
        ),
        "description": (
            "Share of residents (2020 Census) living beyond the distance "
            "threshold from the nearest SNAP-authorized store as of June 2025, "
            "convenience and dollar stores included: our calculation, "
            f"{NUMERATOR} / {DENOMINATOR}, on the 0-1 scale (0.128 = 12.8%). "
            "Georgia at USDA's main definition (1 mile urban / 10 miles "
            "rural): 12.8% straight-line, 28.2% driving. Straight-line, 35.4% "
            "at half a mile urban / 10 miles rural, 12.8% at 1 mile urban / 20 "
            "miles rural, 59.9% beyond half a mile and 31.6% beyond 1 mile in "
            "every tract; driving, 49.5%, 28.0%, 76.1% and 51.4%. Beyond 10 "
            "miles: 1,182 people straight-line, 21,827 driving. Low access to "
            "any SNAP store, not USDA's low-income and low-access tract "
            f"designation. For several places, pool as SUM({NUMERATOR}) / "
            f"SUM({DENOMINATOR}) within one method and threshold. "
            "Chattahoochee County, mostly the Fort Benning army post (23% of its "
            "residents live in group quarters), has the highest share, 56.1% "
            "straight-line and 68.1% driving, preserved as published; next "
            "are Forsyth (37.0%, 63.7%) and Fayette (35.5%, 56.8%)."
        ),
    },
]

# =============================================================================
# 6. Bronze read
# =============================================================================


def read_general_keyed(zip_path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """The General file's Georgia tracts with ``county_fips``, checked twice.

    ``_sram.add_county_fips`` checks the GEOID prefix against ERS's county
    name and the counties dimension and records the ``county_fips``
    categorical (once per run); this adds that the tracts dimension puts every
    tract in the same county.
    """
    general = _sram.add_county_fips(
        _sram.read_general(zip_path, manifest), manifest, record=True
    )
    dim = pl.read_parquet(_sram.TRACTS_DIM).select(
        "tract_geoid", pl.col("county_fips").alias("dim_county_fips")
    )
    differ = general.join(dim, on="tract_geoid", how="left").filter(
        pl.col("dim_county_fips").ne_missing(pl.col("county_fips"))
    )
    if differ.height:
        raise ValueError(
            "Tracts whose GEOID prefix is not the tracts dimension's county:\n"
            f"{differ.select('tract_geoid', 'county_fips', 'dim_county_fips')}"
        )
    return general


def read_method(
    zip_path: Path, method: str, manifest: TransformManifest
) -> pl.DataFrame:
    """One distance member's Georgia rows, prefix stripped, still text.

    Every column the run reads must be present (``detect_era_by_columns``
    against ``REQUIRED_COLUMNS``); the lookup pins are checked by the helper.
    """
    distance = _sram.read_distance(zip_path, method, manifest, pins=LOOKUP_PINS)
    if detect_era_by_columns(distance, ERA_SIGNATURES) is None:
        missing = [c for c in REQUIRED_COLUMNS if c not in distance.columns]
        raise ValueError(f"{method}: required columns missing {missing}")
    return distance


def type_tracts(
    distance: pl.DataFrame, general: pl.DataFrame, method: str
) -> pl.DataFrame:
    """Join the General columns and type what the run uses (strict casts).

    A blank count stops the run: ERS publishes every count. Shares stay NULL
    where ERS leaves them blank (the zero-population tracts).
    """
    joined = _sram.join_general(distance, general)
    typed = joined.select(
        pl.lit(method).alias("distance_method"),
        pl.lit(_sram.DISTANCE_METHODS[method]).alias("source_prefix"),
        "tract_geoid",
        "county_fips",
        URBAN_COL,
        POP_COL,
        *[_sram.to_int(c) for c in [*COUNT_COLUMNS, *RACE_COLUMNS]],
        *[pl.col(c).cast(pl.Float64, strict=True) for c in SHARE_COLUMNS],
    )
    blanks = {
        c: n
        for c, n in typed.select(COUNT_COLUMNS + RACE_COLUMNS)
        .null_count()
        .row(0, named=True)
        .items()
        if n
    }
    if blanks:
        raise ValueError(f"{method}: blank counts in Georgia tracts {blanks}")
    return typed


# =============================================================================
# 7. Tract checks and evidence
# =============================================================================


def _tract_check_exprs() -> dict[str, pl.Expr]:
    """Boolean row tests whose counts must all be 0 (module docstring, 3)."""
    urban = pl.col(URBAN_COL) == 1
    pop = pl.col(POP_COL)
    singles = list(SINGLE_DISTANCES)
    checks: dict[str, pl.Expr] = {}
    # Each combined count is the single-distance count of the tract's rule.
    for combined, (u_col, r_col) in COMBINED_PARTS.items():
        rule = pl.when(urban).then(pl.col(u_col)).otherwise(pl.col(r_col))
        checks[f"{combined}_not_urban_rural_single"] = pl.col(combined) != rule
    # Nearer distances hold at least as many people as farther ones.
    for near, far in zip(singles, singles[1:], strict=False):
        checks[f"{far}_above_{near}"] = pl.col(far) > pl.col(near)
    checks["LAPOP1_10_above_LAPOP05_10"] = pl.col("LAPOP1_10") > pl.col("LAPOP05_10")
    checks["LAPOP1_20_above_LAPOP1_10"] = pl.col("LAPOP1_20") > pl.col("LAPOP1_10")
    # Whole counts from 0 to the tract's population.
    for col in COUNT_COLUMNS:
        checks[f"{col}_outside_0_to_pop"] = (pl.col(col) < 0) | (pl.col(col) > pop)
    # ERS's share is count / POP2020 x 100 (rounded to 0.01), blank exactly
    # where POP2020 is 0: POP2020 is ERS's own denominator.
    for col in SINGLE_DISTANCES:
        share = pl.col(f"{col}share")
        checks[f"{col}share_not_count_over_pop"] = (pop > 0) & (
            share.is_null()
            | ((share - pl.col(col) / pop * 100).abs() > SHARE_TOLERANCE_PCT)
        )
        checks[f"{col}share_blank_mismatch"] = share.is_null() != (pop == 0)
    # The zero-population tracts publish 0 at every distance.
    for col in COUNT_COLUMNS:
        checks[f"{col}_nonzero_on_zero_pop"] = (pop == 0) & (pl.col(col) != 0)
    return checks


def check_tract_counts(tracts: pl.DataFrame, manifest: TransformManifest) -> None:
    """Hard-fail unless every tract count behaves as ERS documents.

    One pass per method; the per-method results go on the manifest as
    ``tract_count_checks`` (every value must be 0).
    """
    exprs = _tract_check_exprs()
    by_method = (
        tracts.group_by("distance_method")
        .agg(expr.fill_null(False).sum().alias(name) for name, expr in exprs.items())
        .sort("distance_method")
    )
    results = {
        row.pop("distance_method"): {k: int(v) for k, v in row.items()}
        for row in by_method.to_dicts()
    }
    manifest.add_note(
        "tract_count_checks",
        {
            "decision": (
                "Every Georgia tract, both methods: combined counts follow the "
                "urban/rural rule, single distances nest, counts lie in "
                "[0, POP2020], ERS's shares equal count / POP2020 x 100 within "
                "0.005 and are blank exactly on zero-population tracts. Every "
                "value below must be 0."
            ),
            "checks_by_method": results,
        },
    )
    bad = {m: {k: v for k, v in r.items() if v} for m, r in results.items()}
    bad = {m: r for m, r in bad.items() if r}
    if bad:
        raise ValueError(f"Tract count checks broken: {bad}")
    logger.info(
        f"Tract counts hold on {tracts.height:,} tract-method rows "
        f"({len(exprs)} checks each)"
    )


def note_rounded_estimates(
    tracts: pl.DataFrame, manifest: TransformManifest
) -> dict[str, dict[str, dict[str, int]]]:
    """The one-race counts beyond each distance vs the population count.

    Different sums on many tracts show each count is rounded separately
    (module docstring, decision 5). Returns per method and distance the
    number of tracts that differ and the largest gap.
    """
    exprs = []
    for col, suffix in SINGLE_DISTANCES.items():
        gap = (
            pl.sum_horizontal(pl.col(f"la{r}{suffix}") for r in RACE_GROUPS)
            - pl.col(col)
        ).abs()
        exprs += [
            (gap != 0).sum().alias(f"{suffix}|tracts_differing"),
            gap.max().alias(f"{suffix}|max_abs_difference"),
        ]
    rows = tracts.group_by("distance_method").agg(exprs).to_dicts()
    evidence: dict[str, dict[str, dict[str, int]]] = {}
    for row in rows:
        method = row.pop("distance_method")
        evidence[method] = {}
        for key, value in row.items():
            suffix, stat = key.split("|")
            evidence[method].setdefault(suffix, {})[stat] = int(value)
    manifest.add_note(
        "rounded_estimates_evidence",
        {
            "decision": (
                "zero_is_real=False: ERS's tract counts are rounded estimates. "
                "The six one-race counts beyond a distance (la{white,black,"
                "asian,nhopi,aian,omultir}{d}) should add up to the population "
                "count beyond it (lapop{d}), as the race totals add up to "
                "POP2020; they differ by a few people on many tracts, so each "
                "count is rounded separately and a 0 can be under one person."
            ),
            "by_method_and_distance": evidence,
        },
    )
    return evidence


def note_driving_vs_straight_line(
    tracts: pl.DataFrame, manifest: TransformManifest
) -> list[dict]:
    """Tract x threshold cells where the driving count is below straight-line.

    Expected almost never (road distances are longer); listed on the manifest
    because the exception means no driving >= straight-line quality check.
    """
    keys = ["tract_geoid", "source_column"]
    long = tracts.unpivot(
        on=COUNT_COLUMNS,
        index=["tract_geoid", "distance_method"],
        variable_name="source_column",
        value_name="count",
    )
    wide = long.pivot(on="distance_method", index=keys, values="count")
    below = (
        wide.filter(pl.col("driving") < pl.col("straight_line"))
        .select(*keys, "straight_line", "driving")
        .sort(keys)
    )
    found = below.to_dicts()
    manifest.add_note(
        "driving_below_straight_line",
        {
            "note": (
                "Tract x threshold cells where fewer people are beyond the "
                "distance by road than in a straight line; every other cell "
                "has driving >= straight-line. No quality check is authored "
                "for the ordering because of these."
            ),
            "cells": found,
        },
    )
    return found


# =============================================================================
# 8. Aggregation and gold
# =============================================================================


def aggregate(tracts: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Tract rows plus county and state sums, one per method x threshold (long).

    Counts and populations are summed (never tract shares averaged); the key
    metric is the count over the population, NULL where the population is 0.
    """
    by_method = ["distance_method", "source_prefix"]
    sums = [pl.col(c).sum() for c in [*COUNT_COLUMNS, POP_COL]]
    tract = tracts.select(
        *by_method, "county_fips", "tract_geoid", *COUNT_COLUMNS, POP_COL
    ).with_columns(pl.lit("tract").alias("detail_level"))
    county = (
        tracts.group_by([*by_method, "county_fips"])
        .agg(sums)
        .with_columns(pl.lit("county").alias("detail_level"))
    )
    state = (
        tracts.group_by(by_method)
        .agg(sums)
        .with_columns(pl.lit("state").alias("detail_level"))
    )
    wide = pl.concat([tract, county, state], how="diagonal")
    long = wide.unpivot(
        on=COUNT_COLUMNS,
        index=[*by_method, "county_fips", "tract_geoid", "detail_level", POP_COL],
        variable_name="source_column",
        value_name=NUMERATOR,
    ).with_columns(
        pl.col("source_column")
        .replace_strict(SOURCE_TO_THRESHOLD)
        .alias("distance_threshold")
    )
    # distance_method was set per member; record its prefix -> value map, and
    # the source column -> distance_threshold map just applied.
    manifest.record_categorical(
        column="distance_method",
        map_dict=PREFIX_TO_METHOD,
        bronze_series=long["source_prefix"],
        gold_series=long["distance_method"],
    )
    manifest.record_categorical(
        column="distance_threshold",
        map_dict=SOURCE_TO_THRESHOLD,
        bronze_series=long["source_column"],
        gold_series=long["distance_threshold"],
    )
    note_row_build(tracts, tract, county, state, long, manifest)
    pop = pl.col(POP_COL)
    return long.select(
        pl.lit(YEAR, dtype=pl.Int32).alias("year"),
        "county_fips",
        "tract_geoid",
        "distance_method",
        "distance_threshold",
        pl.col(NUMERATOR),
        pop.alias(DENOMINATOR),
        pl.when(pop > 0).then(pl.col(NUMERATOR) / pop).alias(KEY_METRIC),
        "detail_level",
    )


def note_row_build(
    tracts: pl.DataFrame,
    tract: pl.DataFrame,
    county: pl.DataFrame,
    state: pl.DataFrame,
    long: pl.DataFrame,
    manifest: TransformManifest,
) -> None:
    """Record how the tract-method rows became gold rows."""
    zero_pop = tracts.filter(pl.col(POP_COL) == 0)
    manifest.add_note(
        "row_build",
        {
            "georgia_tract_method_rows": tracts.height,
            "tract_rows_per_threshold_both_methods": tract.height,
            "county_rows_per_threshold_both_methods": county.height,
            "state_rows_per_threshold_both_methods": state.height,
            "methods": len(METHODS),
            "thresholds": len(THRESHOLD_VALUES),
            "gold_rows": long.height,
            "zero_population_tracts": sorted(zero_pop["tract_geoid"].unique()),
            "key_metric_null_rows": zero_pop.height * len(THRESHOLD_VALUES),
            "dimension_tracts_without_rows": list(WATER_TRACTS),
            "note": (
                "Tract rows are ERS's counts; each county row sums its 2020 "
                "tracts (county FIPS = tract GEOID prefix, checked against "
                "ERS's county name and both dimensions); the state row sums "
                "all Georgia tracts. Tract shares are never averaged. The key "
                "metric is NULL (0/0) on the zero-population tracts' rows."
            ),
        },
    )


def build_gold(tracts: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Aggregate, harmonize, guard, dedup and null the geography keys."""
    combined = pl.concat(
        harmonize_columns([aggregate(tracts, manifest)], STANDARD_COLUMNS, TARGET_TYPES)
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (each place, method and threshold is
    # built once); were a key ever repeated, keep the larger population.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=DENOMINATOR)
    # Tract rows keep only tract_geoid, county rows only county_fips, and the
    # state row neither (HEALTH_DOMAIN_CONFIG).
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


# =============================================================================
# 9. Documented figures and ranges
# =============================================================================


def _pct(value: float) -> float:
    return round(100 * value, 1)


def _gold_figures(gold: pl.DataFrame) -> dict:
    """The state and county figures the prose quotes, read from the gold."""
    state = gold.filter(pl.col("detail_level") == "state")
    main = gold.filter(
        (pl.col("detail_level") == "county")
        & (pl.col("distance_threshold") == MAIN_THRESHOLD)
    )
    found: dict = {"state_pct": {}, "state_counts": {}, "top_counties": {}}
    found["zero_counties"] = {}
    for method in METHODS:
        rows = state.filter(pl.col("distance_method") == method)
        pct = dict(zip(rows["distance_threshold"], rows[KEY_METRIC], strict=True))
        cnt = dict(zip(rows["distance_threshold"], rows[NUMERATOR], strict=True))
        found["state_pct"][method] = {
            k: _pct(pct[k]) for k in DOCUMENTED_STATE_PCT[method]
        }
        found["state_counts"][method] = {
            k: cnt[k] for k in DOCUMENTED_STATE_COUNTS[method]
        }
        counties = main.filter(pl.col("distance_method") == method)
        top = counties.sort(KEY_METRIC, descending=True).head(3)
        found["top_counties"][method] = [
            (r["county_fips"], _pct(r[KEY_METRIC])) for r in top.iter_rows(named=True)
        ]
        found["zero_counties"][method] = counties.filter(pl.col(NUMERATOR) == 0).height
    found["zero_counties_driving"] = sorted(
        main.filter(
            (pl.col("distance_method") == "driving") & (pl.col(NUMERATOR) == 0)
        )["county_fips"]
    )
    found["state_population"] = int(state[DENOMINATOR][0])
    return found


def check_documented_figures(
    gold: pl.DataFrame,
    general: pl.DataFrame,
    rounding: dict,
    driving_below: list[dict],
    manifest: TransformManifest,
) -> None:
    """Stop if the figures the contract prose and docstring quote no longer hold.

    ``general`` (Georgia's typed General rows) gives the group-quarters
    figures; ``rounding`` and ``driving_below`` the evidence notes' results.
    """
    found = _gold_figures(gold)
    chatt = general.filter(pl.col("county_fips") == "13053")
    found["chattahoochee_gq_pct"] = round(
        100 * chatt[GQ_COUNT_COL].sum() / chatt[POP_COL].sum()
    )
    found["group_quarters_residents"] = int(general[GQ_COUNT_COL].sum())
    found["group_quarters_flag_tracts"] = general.filter(
        pl.col(GQ_FLAG_COL) == 1
    ).height
    found["rounding"] = {
        "half_mile_tracts_differing": {
            m: rounding[m]["half"]["tracts_differing"] for m in METHODS
        },
        "max_abs_difference": max(
            d["max_abs_difference"] for m in METHODS for d in rounding[m].values()
        ),
    }
    found["driving_below_straight_line"] = driving_below
    expected = {
        "state_pct": DOCUMENTED_STATE_PCT,
        "state_counts": DOCUMENTED_STATE_COUNTS,
        "top_counties": DOCUMENTED_TOP_COUNTIES,
        "zero_counties": DOCUMENTED_ZERO_COUNTIES,
        "zero_counties_driving": DOCUMENTED_ZERO_COUNTIES_DRIVING,
        "state_population": GEORGIA_POPULATION_2020,
        "chattahoochee_gq_pct": DOCUMENTED_CHATTAHOOCHEE_GQ_PCT,
        "group_quarters_residents": DOCUMENTED_GROUP_QUARTERS,
        "group_quarters_flag_tracts": DOCUMENTED_GQ_TRACTS,
        "rounding": DOCUMENTED_ROUNDING,
        "driving_below_straight_line": DOCUMENTED_DRIVING_BELOW,
    }
    manifest.add_note("documented_figures", found)
    stale = {k: (found[k], v) for k, v in expected.items() if found[k] != v}
    if stale:
        raise ValueError(f"Documented figures are stale (found, pinned): {stale}")
    logger.info(
        f"Georgia, {MAIN_THRESHOLD}: "
        + "; ".join(
            f"{m} {found['state_counts'][m][MAIN_THRESHOLD]:,} "
            f"({found['state_pct'][m][MAIN_THRESHOLD]}%)"
            for m in METHODS
        )
        + f" of {found['state_population']:,}"
    )


def note_ranges(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-method x threshold county and tract ranges, for the review."""
    ranges = (
        gold.filter(pl.col("detail_level").is_in(["county", "tract"]))
        .group_by("detail_level", "distance_method", "distance_threshold")
        .agg(
            pl.col(KEY_METRIC).min().round(4).alias("min_pct"),
            pl.col(KEY_METRIC).median().round(4).alias("median_pct"),
            pl.col(KEY_METRIC).max().round(4).alias("max_pct"),
            (pl.col(NUMERATOR) == 0).sum().alias("rows_with_zero"),
        )
        .sort("detail_level", "distance_method", "distance_threshold")
    )
    note: dict[str, dict[str, dict]] = {}
    for row in ranges.to_dicts():
        key = f"{row.pop('detail_level')}|{row.pop('distance_method')}"
        note.setdefault(key, {})[row.pop("distance_threshold")] = row
    manifest.add_note("ranges_by_level_method_threshold", note)


# =============================================================================
# 10. Contract
# =============================================================================


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How many Georgians live far from any store authorized to accept "
            "SNAP benefits, for Georgia, its 159 counties and its 2020 census "
            "tracts, from the U.S. Department of Agriculture Economic Research "
            "Service's 2025 SNAP-authorized Retailer Access Map (SRAM, part of "
            "the Food Access Research Atlas): the residents (2020 Census) "
            "living more than a set distance from the nearest SNAP-authorized "
            "store as of June 2025, measured in a straight line and along "
            "roads, and their share of the population. SNAP-authorized stores "
            "include convenience and dollar stores, not only supermarkets. "
            "USDA's main definition counts people more than 1 mile from a "
            "store in urban census tracts and more than 10 miles in rural "
            "tracts; two other urban/rural thresholds and four single "
            "distances (half a mile to 20 miles) are also served. County and "
            "state figures are our sums of ERS's tract counts."
        ),
        title="Low Access to SNAP-Authorized Stores (USDA 2025 Map)",
        summary=(
            "Share of residents living far from any SNAP-authorized store, by "
            "tract and county: USDA's June 2025 store list, 2020 Census people."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Department of Agriculture, Economic Research Service: Food "
            "Access Research Atlas, 2025 SNAP-authorized Retailer Access Map "
            f"(SRAM) data download (released {_sram.RELEASE_DATE}; 2020 census "
            "tracts, 2020 Census population, SNAP-authorized stores as of "
            f"{_sram.STORE_LIST_DATE}), retrieved {_sram.RETRIEVED}. Citation: "
            f"{_sram.CITATION} Reference guide: {_sram.GUIDE_URL}"
        ),
        source_url=_sram.SOURCE_URL,
        update_frequency="irregular",
        year_range=(YEAR, YEAR),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        non_additive=NON_ADDITIVE,
        year_meaning=YEAR_MEANING,
        default_detail="counties",
        # ERS suppresses nothing, but its tract counts are rounded estimates:
        # a 0 can be less than one person (module docstring, decision 5).
        suppressed_to_null=False,
        zero_is_real=False,
        search_aliases={
            "en": [
                "grocery store access",
                "distance to groceries",
                "far from stores",
                "SNAP retailers",
                "food stamps stores",
                "convenience stores",
                "dollar stores",
                "healthy food access",
                "lack of nearby stores",
            ],
            "es": [
                "acceso a supermercados",
                "acceso a tiendas",
                "tiendas de comestibles",
                "lejos de las tiendas",
                "tiendas SNAP",
                "cupones de alimentos",
                "distancia a la tienda",
                "tiendas de conveniencia",
                "acceso a alimentos saludables",
            ],
        },
    )


# =============================================================================
# 11. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    zip_path = _sram.check_bronze_files()
    _sram.check_zip_members(zip_path)
    general = read_general_keyed(zip_path, manifest)
    distances = {m: read_method(zip_path, m, manifest) for m in METHODS}
    _sram.check_same_columns(distances)
    tracts = pl.concat(
        [type_tracts(distances[m], general, m) for m in METHODS], how="vertical"
    )
    check_tract_counts(tracts, manifest)
    rounding = note_rounded_estimates(tracts, manifest)
    driving_below = note_driving_vs_straight_line(tracts, manifest)
    manifest.add_note(
        "source_columns_not_served",
        "Built on the suspect TractLOWI: LALOWI1_10, LALOWI05_10, LALOWI1_20, "
        "lalowi{half,1,10,20} (+ share) and TractLOWI. Housing units: "
        "lahunv*, lasnap* (+ share), OHU2020, TractHUNV, TractSNAP. Subgroups: "
        "la{kids,seniors,white,black,asian,nhopi,aian,omultir,hisp,veteran}"
        "{half,1,10,20} (+ share) and the Tract* subgroup totals (the race "
        "counts are read for the rounding evidence only). Every *share column "
        "(recomputed from counts; checked). Tract flags: LILATracts_*, "
        "LA1and10, LAhalfand10, LA1and20, LATracts*, LATractsVehicle_20, "
        "HUNVFlag, LowIncomeTracts. Urban (read for the urban/rural check). "
        "Tract context: PovertyRate, MedianFamilyIncome, GroupQuartersFlag, "
        "NUMGQTRS, PCTGQTRS, TractTribalArea (group quarters read for the "
        "documented figures only).",
    )

    combined = build_gold(tracts, manifest)
    # No §4b mask: every count is a whole number from 0 to its tract's
    # population (check_tract_counts stops the run otherwise).
    check_documented_figures(combined, general, rounding, driving_below, manifest)
    note_ranges(combined, manifest)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        combined, required_non_null=["year", "distance_method", "distance_threshold"]
    )

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract()

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
