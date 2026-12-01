"""Transform USDA ERS's 2025 SNAP map into low_income_low_access_tracts.

How many Georgians live in a census tract USDA flags as low-income and
low-access (LILA): the tract's population when ERS flags it, summed to
counties and Georgia, and the share of residents that is. A LILA tract is a
low-income tract where at least 500 people, or 33% of residents, live beyond
a set distance from the nearest SNAP-authorized store. USDA's main
definition, the default ``lila_definition``, uses 1 mile in urban tracts and
10 miles in rural ones; straight-line distance is the default
``distance_method`` (ERS publishes straight-line and driving distance side by
side and calls neither its main measure).

Bronze: the shared ``data/bronze/health/usda/food_access_sram/`` (this topic's
``topic-status.yaml`` ``bronze:`` field; structure doc + catalog entry G3 of
``docs/health-data-sources.md``), read through ``src/etl/health/usda/_sram.py``
(the release pin, the bronze file set and zip members, the lossy Latin-1 read
with its U+FFFD check on Georgia rows, tract-ID padding, the Georgia filter,
the General-file join, ``POP2020`` against the 2020 Census count and the
tracts dimension, county keys against the counties dimension). Members used:
the General Tract Characteristics CSV (``POP2020``, ``LowIncomeTracts``) and
the Straight Line and Driving Distance CSVs (the LILA flags and the
low-access flags they are built from), each with its variable lookup.

Measure-family verdict (§2a): family 2 of the structure doc's Measure-Family
Assessment (SPLIT REQUIRED; this topic is one of the two proposed topics).
One event: a resident living in a tract USDA flags as low-income and
low-access. The four LILA definitions and the two distance methods are
same-event variants (criterion 4) served long on two grain categoricals; the
population is the key metric's denominator (criterion 2). People beyond a
distance (family 1) are ``health/usda/food_access``.

Key metric (§4c): ``pct_population_in_lila_tracts`` (``proportion``) =
``num_population_in_lila_tracts`` / ``num_population``, our calculation on
every row, with both counts beside it. Neither count is a
``metric_component``: ERS flags whole tracts (about 3,800 people each), so a
count-weighted binomial test treating each resident as independent gives
ranges 64-71 times too narrow (the same reason YPLL years is never a
component). ``pooled_rates`` declares the share = numerator / denominator so
places still pool correctly.

Design decisions (judgment items; the run report lists them):

1. **Tract, county and state rows.** ERS publishes 2020 tracts, which join the
   tracts dimension (all 2,791 Georgia SRAM tracts are in it; its five
   water-only ``99xxxx`` tracts are not in SRAM; ``_sram`` pins both). A tract
   row's numerator is its whole ``POP2020`` when flagged and 0 otherwise, so
   its share is 1 or 0: the flag is queryable on the tract row with no extra
   column. County rows sum their tracts (county FIPS = the GEOID's first
   five digits, checked against ERS's county name and the counties
   dimension) and the state row sums all 2,791 tracts (10,711,908 people,
   the 2020 Census count). Our calculation, said in ``limitations`` and
   ``usage``; never an average of shares. Tract rows carry ``county_fips``
   NULL, as ``HEALTH_DOMAIN_CONFIG`` and the PLACES tract rows do.
2. **Zero-population tracts.** The seven special-use ``98xxxx`` tracts have
   ``POP2020`` 0: their rows carry counts 0 and a NULL share (0 / 0) with a
   ``null_meaning``. None of them is flagged under any definition or method
   (checked every run; a flag there would be lost at tract level).
3. **``lila_definition``: four values, no total, ``non_additive``.**
   ``LILATracts_1And10`` -> ``1_mile_urban_10_miles_rural`` (USDA's main
   definition), ``LILATracts_halfAnd10`` -> ``half_mile_urban_10_miles_rural``,
   ``LILATracts_1And20`` -> ``1_mile_urban_20_miles_rural`` (the names of the
   matching ``distance_threshold`` values in ``food_access_2019``), and
   ``LILATracts_Vehicle`` -> ``no_vehicle_half_mile_or_20_miles``: ERS's
   vehicle definition is a low-income tract where at least 100 households
   with no vehicle live more than half a mile from the nearest SNAP store, or
   at least 500 people (33%) live more than 20 miles from one, urban or
   rural (reference guide; verified below: the flag equals
   ``LowIncomeTracts`` AND (``HUNVFlag`` OR ``LATracts20``); in Georgia no
   tract meets the 20-mile part by either method, so it flags tracts only
   for their households without a vehicle, as ``limitations`` says). The
   name says that rule in the same distance words as the other three values,
   where a
   bare ``vehicle_access`` could read as "tracts where people have cars". The
   main definition is first in the enum (MCP ``recommended_query`` uses enum
   order) and first alphabetically (digits sort before letters; the Data
   Explorer takes the first combination at equal row counts), so both
   default to it. The first three nest (1/20 within 1/10 within ½/10, a
   quality check); the vehicle definition overlaps them.
4. **``distance_method``: ``straight_line`` then ``driving``, no total,
   ``non_additive``** (the names ``_sram.DISTANCE_METHODS`` gives both SRAM
   topics). All four definitions have both methods in the data (straight-line
   138/511/138/139 flagged tracts, driving 379/693/376/257). MCP defaults to
   ``straight_line`` (first in the enum); the Data Explorer's ``/values``
   tie-break is alphabetical, so it defaults to ``driving`` (reported as a
   judgment item: fixing it needs a web/ change or other value names). Every
   tract flagged by straight-line distance is also flagged by driving
   distance (a road route is never shorter than the straight line; a quality
   check).
5. **The flags are checked against what they are built from** (stop the run
   otherwise; results on the manifest as ``lila_flag_evidence``): every LILA
   flag is 0 or 1 and never blank; each equals ``LowIncomeTracts`` (ERS's New
   Markets Tax Credit tract rule) AND its low-access flag (``LA1and10``,
   ``LAhalfand10``, ``LA1and20``, ``LATractsVehicle_20``), a blank low-access
   flag counting as not flagged; ``LATractsVehicle_20`` equals ``HUNVFlag``
   OR ``LATracts20`` wherever it is published; ``LATracts20`` is never 1 and
   no tract has 500 people or 33% of residents beyond 20 miles (``lapop20``,
   ``lapop20share``; driving maxima 219 people and 15.73%); low-access flags
   are blank only on the zero-population tracts. So the LILA flags never use
   ``TractLOWI`` (ERS's low-income person count, which looks wrong in this
   release; the structure doc), and no ``TractLOWI``-based count
   (``TractLOWI``, ``LALOWI*``, ``lalowi*``) is read into gold (owner
   decision).
6. **``year`` = 2025**, the store-list year (SNAP-authorized stores as of June
   2025). The population is the 2020 Census and the low-income tract test
   uses the American Community Survey 2020-2024; ``year_meaning`` says so.
   One release, not a series.
7. **Wording.** USDA's LILA tracts are often called food deserts, but SRAM
   measures distance to any SNAP-authorized store (convenience and dollar
   stores included), so ``limitations`` opens, inside Data Talk's 500-
   character cut, with: not the classic supermarket-based food desert, not
   comparable with ``food_access_2019`` or USDA's older LILA maps; a flagged
   tract counts its whole population; the share is our calculation.

Reading: ``_sram.read_general`` and ``_sram.read_distance`` (all-Utf8,
``encoding="utf8-lossy"``, read loss blocking, lookups checked; the long
names of the flag columns this run reads are pinned in ``LOOKUP_PINS``). The
flags are cast strictly (``_sram.to_flag``): a cell that is neither blank nor
an integer stops the run.

Filters: only the state filter (``state_not_georgia``, recorded by
``_sram`` for each distance member, whose national rows are the bronze
count). The 2,791 Georgia tracts x 2 methods are then reshaped long over the
four definitions (22,328 tract rows) and summed into 1,272 county rows and 8
state rows (23,608 gold rows; noted as ``tract_aggregation``).

Dedup tie-break: a documented no-op. Each tract, county and state row is
built once per definition and method (the collision guard and the
grain-uniqueness check confirm); ``sort_col="num_population"`` would keep the
larger population if a key ever repeated.

§4b masks: none. Every count is a whole number from 0 to its tract's
population, and every flag is 0 or 1 (checked). Extreme but conceivable,
preserved: Chattahoochee (13053) and Ben Hill (13017) counties have 47.8% and
47.2% of residents in straight-line LILA tracts at the main definition (the
highest), Ben Hill 68.4% by driving (the highest; ``county_ranges`` note).
By the vehicle definition two counties are at 100%: Quitman (13239, one
tract, both methods) and Stewart (13259, both of its tracts, driving). Tracts
count whole, so a county with few tracts jumps between 0% and 100%; the key
metric description says so.

Quality checks authored (§15b): the key metric as numerator / population
(NULL exactly where the population is 0); tract rows 0 or 1; NULL shares only
on the seven zero-population tracts; counts never NULL; one population per
place across definitions and methods; tracts summing exactly to their county
row and counties to the state row; the three urban/rural definitions
nesting; driving never below straight-line; one state row, 159 county rows
and 2,791 tract rows per definition and method, four definitions, two
methods; the state population equal to the 2020 Census count; at most one
geography key per row; year 2025 only.

Usage:
    uv run python -m src.etl.health.usda.low_income_low_access_tracts.transform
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

TOPIC = "low_income_low_access_tracts"
BRONZE_DIR = _sram.BRONZE_DIR  # shared bronze (topic-status.yaml ``bronze:``)
GOLD_DIR = Path("data/gold/health/low_income_low_access_tracts")

YEAR = _sram.YEAR  # 2025, the store-list year (see YEAR_MEANING)
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
NUM_TRACTS = _sram.NUM_GEORGIA_TRACTS
NUM_COUNTIES = _sram.NUM_GEORGIA_COUNTIES
GEORGIA_POPULATION = _sram.GEORGIA_POPULATION_2020
NUM_ZERO_POPULATION_TRACTS = len(_sram.ZERO_POPULATION_TRACTS)

POP_COL = _sram.POP_COL  # POP2020 (General file only)
LOW_INCOME_COL = _sram.LOW_INCOME_TRACT_COL  # LowIncomeTracts (NMTC rule)

# =============================================================================
# 2. Normalization maps and source flags
# =============================================================================

# Gold lila_definition -> ERS's LILA flag (prefix stripped by _sram). Order is
# the contract enum order: USDA's main definition first (module docstring 3).
LILA_DEFINITIONS: dict[str, str] = {
    "1_mile_urban_10_miles_rural": "LILATracts_1And10",
    "half_mile_urban_10_miles_rural": "LILATracts_halfAnd10",
    "1_mile_urban_20_miles_rural": "LILATracts_1And20",
    "no_vehicle_half_mile_or_20_miles": "LILATracts_Vehicle",
}
DEFINITION_VALUES = list(LILA_DEFINITIONS)
MAIN_DEFINITION = DEFINITION_VALUES[0]
FLAG_TO_DEFINITION = {flag: gold for gold, flag in LILA_DEFINITIONS.items()}
LILA_FLAGS = list(LILA_DEFINITIONS.values())

# Gold distance_method values, straight-line first (_sram's order and pins).
METHOD_VALUES = list(_sram.DISTANCE_METHODS)
MAIN_METHOD = METHOD_VALUES[0]
PREFIX_TO_METHOD = {prefix: m for m, prefix in _sram.DISTANCE_METHODS.items()}

# Each LILA flag is LowIncomeTracts AND this low-access flag (verified on
# every run, module docstring 5).
LOW_ACCESS_FLAGS: dict[str, str] = {
    "LILATracts_1And10": "LA1and10",
    "LILATracts_halfAnd10": "LAhalfand10",
    "LILATracts_1And20": "LA1and20",
    "LILATracts_Vehicle": "LATractsVehicle_20",
}
# LATractsVehicle_20 = HUNVFlag (>= 100 no-vehicle households beyond half a
# mile) OR LATracts20 (>= 500 people / 33% beyond 20 miles).
HUNV_FLAG = "HUNVFlag"
LA20_FLAG = "LATracts20"
FLAG_COLUMNS = [*LILA_FLAGS, *LOW_ACCESS_FLAGS.values(), HUNV_FLAG, LA20_FLAG]
# People beyond 20 miles (count and percent of POP2020): read only to back the
# prose that no Georgia tract meets the vehicle definition's 20-mile part
# (>= 500 people or >= 33% beyond 20 miles) by either method.
FAR_COUNT, FAR_SHARE = "lapop20", "lapop20share"
FAR_PEOPLE_MIN, FAR_SHARE_MIN = 500, 33.0

# Lookup long names (after _sram's method lead, identical for both methods)
# of the flags this run reads, pinned so a re-defined column cannot slip
# through under the same name. The double space is ERS's.
LOOKUP_PINS: dict[str, str] = {
    "LILATracts_1And10": (
        "Low income and low access tract measured at 1 mile for urban areas "
        "and 10 miles for rural areas"
    ),
    "LILATracts_halfAnd10": (
        "Low income and low access tract measured at 1/2 mile for urban areas "
        "and 10 miles for rural areas"
    ),
    "LILATracts_1And20": (
        "Low income and low access tract measured at 1 mile for urban areas "
        "and 20 miles for rural areas"
    ),
    "LILATracts_Vehicle": (
        "Low income and low access tract using vehicle access or low income "
        "and low access tract measured at 20 miles"
    ),
    "LA1and10": (
        "Low access tract at 1 mile for urban areas and 10 miles for rural areas"
    ),
    "LAhalfand10": (
        "Low access tract at 1/2 mile for urban areas and 10 miles for rural areas"
    ),
    "LA1and20": (
        "Low access tract at 1 mile for urban areas and 20 miles for rural areas"
    ),
    "LATractsVehicle_20": (
        "Low access tract using vehicle access and at 20 miles  in rural areas"
    ),
    HUNV_FLAG: "Vehicle access, tract with low vehicle access",
    LA20_FLAG: "Low access tract at 20 miles",
    FAR_COUNT: "Low access, population at 20 miles, number",
    FAR_SHARE: "Low access, population at 20 miles, share",
}

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_METRIC = "pct_population_in_lila_tracts"
NUMERATOR = "num_population_in_lila_tracts"
DENOMINATOR = "num_population"
METRIC_COLUMNS = [NUMERATOR, DENOMINATOR, KEY_METRIC]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "lila_definition",
    "distance_method",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "lila_definition": pl.Utf8,
    "distance_method": pl.Utf8,
    NUMERATOR: pl.Int64,
    DENOMINATOR: pl.Int64,
    KEY_METRIC: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = [
    "year",
    "county_fips",
    "tract_geoid",
    "lila_definition",
    "distance_method",
]
DEDUP_KEYS = {
    "tract": ["year", "tract_geoid", "lila_definition", "distance_method"],
    "county": ["year", "county_fips", "lila_definition", "distance_method"],
    "state": ["year", "lila_definition", "distance_method"],
}

SHARE_TOLERANCE = 1e-9  # key metric vs its recomputation in SQL

# =============================================================================
# 4. Quality checks (§15b)
# =============================================================================

# The three urban/rural definitions, which nest: 1/20 within 1/10 within 1/2/10.
_MILE_10 = MAIN_DEFINITION
_HALF_10 = DEFINITION_VALUES[1]
_MILE_20 = DEFINITION_VALUES[2]
_STATE_ROW = "county_fips IS NULL AND tract_geoid IS NULL"
_NUM_COMBOS = len(DEFINITION_VALUES) * len(METHOD_VALUES)

QUALITY_CHECKS = [
    {
        "name": "key_metric_is_lila_population_over_population",
        "description": (
            f"{KEY_METRIC} equals {NUMERATOR} / {DENOMINATOR} (within "
            f"{SHARE_TOLERANCE}) wherever {DENOMINATOR} is above 0: our "
            f"calculation. Where {DENOMINATOR} is 0 (a tract with no "
            f"residents), {KEY_METRIC} is NULL and {NUMERATOR} is 0."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({DENOMINATOR} > 0 AND "
            f"({KEY_METRIC} IS NULL OR ABS({KEY_METRIC} - "
            f"{NUMERATOR}::DOUBLE / {DENOMINATOR}) > {SHARE_TOLERANCE}))"
            f" OR ({DENOMINATOR} = 0 AND ({KEY_METRIC} IS NOT NULL"
            f" OR {NUMERATOR} <> 0))"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_rows_count_all_or_none",
        "description": (
            f"On a tract row {NUMERATOR} is the tract's whole population "
            "(flagged) or 0 (not flagged), so the share is 1 or 0: ERS flags "
            "whole tracts."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL"
            f" AND {NUMERATOR} <> 0 AND {NUMERATOR} <> {DENOMINATOR}"
        ),
        "mustBe": 0,
    },
    {
        "name": "null_share_only_on_zero_population_tracts",
        "description": (
            f"{KEY_METRIC} is NULL on exactly the {NUM_ZERO_POPULATION_TRACTS} "
            "special-use tracts with no residents, under every definition and "
            f"method ({NUM_ZERO_POPULATION_TRACTS * _NUM_COMBOS} rows), and "
            "nowhere else."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT ABS((SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC}"
            f" IS NULL) - {NUM_ZERO_POPULATION_TRACTS * _NUM_COMBOS})"
            f" + (SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL"
            f" AND (tract_geoid IS NULL OR {DENOMINATOR} <> 0))"
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_never_null",
        "description": (
            f"{NUMERATOR} and {DENOMINATOR} are never NULL: ERS publishes "
            "every Georgia tract's flags and population and suppresses nothing."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {NUMERATOR} IS NULL"
            f" OR {DENOMINATOR} IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_population_per_place",
        "description": (
            f"{DENOMINATOR} is the same on every lila_definition and "
            "distance_method row of a tract, county or the state: one 2020 "
            "population, never added across definitions or methods."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, tract_geoid"
            " FROM {object} GROUP BY year, county_fips, tract_geoid"
            f" HAVING MIN({DENOMINATOR}) <> MAX({DENOMINATOR}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "tracts_sum_to_county_rows",
        "description": (
            f"For every definition and method, a county row's {NUMERATOR} "
            f"and {DENOMINATOR} equal the sums over its tract rows (a tract's "
            "county is the first five digits of its GEOID): county rows are "
            "our sums of ERS's tracts."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year,"
            " COALESCE(county_fips, SUBSTR(tract_geoid, 1, 5)) AS cf,"
            " lila_definition, distance_method,"
            f" SUM(CASE WHEN tract_geoid IS NOT NULL THEN {NUMERATOR} END) AS tn,"
            f" MAX(CASE WHEN county_fips IS NOT NULL THEN {NUMERATOR} END) AS cn,"
            f" SUM(CASE WHEN tract_geoid IS NOT NULL THEN {DENOMINATOR} END) AS tp,"
            f" MAX(CASE WHEN county_fips IS NOT NULL THEN {DENOMINATOR} END) AS cp"
            f" FROM {{object}} WHERE NOT ({_STATE_ROW})"
            " GROUP BY year, cf, lila_definition, distance_method)"
            " WHERE tn IS DISTINCT FROM cn OR tp IS DISTINCT FROM cp"
        ),
        "mustBe": 0,
    },
    {
        "name": "counties_sum_to_state_row",
        "description": (
            f"For every definition and method, the {NUM_COUNTIES} county rows "
            f"sum exactly to the Georgia row, for both {NUMERATOR} and "
            f"{DENOMINATOR}: both are sums of the same {NUM_TRACTS:,} tracts."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, lila_definition, distance_method,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {NUMERATOR} END) AS cn,"
            f" MAX(CASE WHEN {_STATE_ROW} THEN {NUMERATOR} END) AS sn,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {DENOMINATOR} END) AS cp,"
            f" MAX(CASE WHEN {_STATE_ROW} THEN {DENOMINATOR} END) AS sp"
            " FROM {object} GROUP BY year, lila_definition, distance_method)"
            " WHERE cn IS DISTINCT FROM sn OR cp IS DISTINCT FROM sp"
        ),
        "mustBe": 0,
    },
    {
        "name": "urban_rural_definitions_nest",
        "description": (
            "For every place and method, the residents of LILA tracts nest: "
            f"{_HALF_10} >= {_MILE_10} >= {_MILE_20}. A tract with 500 people "
            "(or 33%) beyond 20 miles has them beyond 10 miles, and beyond 1 "
            "mile beyond half a mile, so its flags nest."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, tract_geoid,"
            " distance_method,"
            f" MAX(CASE WHEN lila_definition = '{_HALF_10}' THEN {NUMERATOR} END)"
            " AS h10,"
            f" MAX(CASE WHEN lila_definition = '{_MILE_10}' THEN {NUMERATOR} END)"
            " AS m10,"
            f" MAX(CASE WHEN lila_definition = '{_MILE_20}' THEN {NUMERATOR} END)"
            " AS m20"
            " FROM {object} GROUP BY year, county_fips, tract_geoid,"
            " distance_method) WHERE h10 < m10 OR m10 < m20"
        ),
        "mustBe": 0,
    },
    {
        "name": "driving_never_below_straight_line",
        "description": (
            "For every place and definition, the residents of LILA tracts by "
            "driving distance are at least those by straight-line distance: "
            "a road route is never shorter than the straight line, so every "
            "tract flagged by straight-line distance is flagged by driving "
            "distance too."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, tract_geoid,"
            " lila_definition,"
            f" MAX(CASE WHEN distance_method = 'straight_line' THEN {NUMERATOR}"
            " END) AS sl,"
            f" MAX(CASE WHEN distance_method = 'driving' THEN {NUMERATOR} END)"
            " AS dr"
            " FROM {object} GROUP BY year, county_fips, tract_geoid,"
            " lila_definition) WHERE dr < sl"
        ),
        "mustBe": 0,
    },
    {
        "name": "rows_per_definition_and_method",
        "description": (
            "Every year has all four definitions and both methods, and each of "
            "the eight combinations has exactly one Georgia row, one row for "
            f"each of the {NUM_COUNTIES} counties and one for each of the "
            f"{NUM_TRACTS:,} tracts in ERS's file."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT year, lila_definition,"
            " distance_method,"
            f" COUNT(*) FILTER (WHERE {_STATE_ROW}) AS n_state,"
            " COUNT(DISTINCT county_fips) AS n_counties,"
            " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS n_county_rows,"
            " COUNT(DISTINCT tract_geoid) AS n_tracts,"
            " COUNT(*) FILTER (WHERE tract_geoid IS NOT NULL) AS n_tract_rows"
            " FROM {object} GROUP BY year, lila_definition, distance_method)"
            f" WHERE n_state <> 1 OR n_counties <> {NUM_COUNTIES}"
            f" OR n_county_rows <> {NUM_COUNTIES} OR n_tracts <> {NUM_TRACTS}"
            f" OR n_tract_rows <> {NUM_TRACTS})"
            " + (SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(DISTINCT lila_definition) AS n_def,"
            " COUNT(DISTINCT distance_method) AS n_method,"
            " COUNT(DISTINCT lila_definition || '|' || distance_method) AS n_combo"
            f" FROM {{object}} GROUP BY year) WHERE n_def <> {len(DEFINITION_VALUES)}"
            f" OR n_method <> {len(METHOD_VALUES)} OR n_combo <> {_NUM_COMBOS})"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_population_is_2020_census_count",
        "description": (
            f"The Georgia row's {DENOMINATOR} is {GEORGIA_POPULATION:,}, "
            "Georgia's 2020 Census population: ERS's tracts cover every "
            "resident."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_STATE_ROW}"
            f" AND {DENOMINATOR} IS DISTINCT FROM {GEORGIA_POPULATION}"
        ),
        "mustBe": 0,
    },
    {
        "name": "at_most_one_geography_key",
        "description": (
            "Each row is a tract (tract_geoid set), a county (county_fips set) "
            "or Georgia (both NULL), never both keys."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL"
            " AND tract_geoid IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "single_release_year_2025",
        "description": (
            f"One release: every row has year {YEAR} (the store-list year; at "
            f"or after the health domain floor, {FIRST_HEALTH_YEAR})."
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
# the data no longer gives them. Georgia's share (percent, 2 decimals) and
# flagged tracts by (distance_method, lila_definition).
DOCUMENTED_STATE: dict[tuple[str, str], tuple[float, int]] = {
    ("straight_line", "1_mile_urban_10_miles_rural"): (5.72, 138),
    ("straight_line", "half_mile_urban_10_miles_rural"): (19.71, 511),
    ("straight_line", "1_mile_urban_20_miles_rural"): (5.72, 138),
    ("straight_line", "no_vehicle_half_mile_or_20_miles"): (5.58, 139),
    ("driving", "1_mile_urban_10_miles_rural"): (15.00, 379),
    ("driving", "half_mile_urban_10_miles_rural"): (25.46, 693),
    ("driving", "1_mile_urban_20_miles_rural"): (14.91, 376),
    ("driving", "no_vehicle_half_mile_or_20_miles"): (10.11, 257),
}
DOCUMENTED_LOW_INCOME_TRACTS = 1_245
# Counties with no LILA tract at the main definition, by method.
DOCUMENTED_ZERO_COUNTIES = {"straight_line": 99, "driving": 87}

YEAR_MEANING = (
    f"year {YEAR} is the year of ERS's store list: the stores authorized to "
    "accept SNAP benefits as of June 2025 (USDA's STARS directory). The people "
    "counted are the 2020 Census population, and ERS's low-income tract test "
    "uses incomes and poverty from the American Community Survey 2020-2024, "
    "so each figure says how many 2020 residents lived in a tract flagged "
    "against the June 2025 store list, not how many Georgians lived in such "
    "a tract in 2025. ERS released the map in July 2026; it is one release, "
    "not a series, and no other year is in this table."
)

LIMITATIONS = (
    "USDA's low-income and low-access (LILA) tracts are often called food "
    "deserts, but this map measures distance to any SNAP-authorized store, "
    "convenience and dollar stores included: it is not the classic "
    "supermarket-based food desert and not comparable with food_access_2019 "
    "or USDA's older LILA maps. A flagged tract counts its whole population, "
    "not only its low-income residents or those far from a store. The share "
    "is our calculation from summed 2020 Census tract populations. "
    "A tract is low-income by the New Markets Tax Credit rule (a poverty rate "
    "of 20% or more, or a median family income at or below 80% of the state's "
    "or its metro area's, from the American Community Survey 2020-2024: "
    f"{DOCUMENTED_LOW_INCOME_TRACTS:,} of Georgia's {NUM_TRACTS:,} tracts) and "
    "low-access when at least 500 people, or 33% of its residents, live "
    f"beyond the distance. lila_definition {MAIN_DEFINITION} (USDA's main "
    "definition) uses 1 mile in urban tracts and 10 miles in rural ones; "
    "half_mile_urban_10_miles_rural and 1_mile_urban_20_miles_rural change "
    "the urban or the rural distance; no_vehicle_half_mile_or_20_miles flags "
    "a low-income tract where at least 100 households with no vehicle live "
    "more than half a mile from a store, or 500 people (33%) more than 20 "
    "miles, urban or rural. In Georgia no tract has that many people 20 miles "
    "from a store, so that definition flags tracts only for their households "
    "without a vehicle. ERS calls a tract urban when its population-weighted "
    "center lies in a Census urban area (at least 5,000 people or 2,000 "
    "housing units). ERS publishes both distance methods side by side: "
    f"distance_method {MAIN_METHOD} (this table's default) is as the crow "
    "flies, driving is along roads: driving flags more tracts, "
    "and every tract flagged by straight-line distance is also flagged by "
    "driving distance. The definitions and methods count the same residents "
    "several times: pick one of each, never add across them. Distances run "
    "from the cells of a population grid (LandScan USA 2020) to the nearest "
    "store on USDA's June 2025 list; they ignore travel time, transit, prices "
    "and what a store sells. Tract rows give the tract's flag as a share of 1 "
    "(flagged) or 0; the seven special-use tracts with no residents (GEOIDs "
    "ending 980000) have a NULL share and are never flagged, and the five "
    "water-only tracts are not in ERS's file. County and Georgia rows are our "
    "sums of the tracts (Georgia: "
    f"{GEORGIA_POPULATION:,} people, the 2020 Census count). ERS suppresses "
    "nothing. Not served: ERS's counts of people living beyond each distance "
    "(in food_access, from the same map), its counts of low-income people, "
    "and its other tract flags and characteristics."
)

USAGE = (
    "Star-schema fact table at state, county and census-tract grain, one "
    f"release (year {YEAR}). Each row carries at most one of county_fips "
    "(county rows) and tract_geoid (tract rows); the Georgia row has both "
    "NULL. Join the counties dimension on county_fips and the tracts "
    "dimension on tract_geoid (it gives each tract's county, name and 2020 "
    "population). Always pin lila_definition and distance_method: "
    f"{MAIN_DEFINITION} is USDA's main definition and {MAIN_METHOD} this "
    "table's default method (ERS publishes both methods side by side). Never "
    "add rows across definitions or methods: they count the same residents, "
    f"and {DENOMINATOR} repeats on every one of a place's rows. On tract rows "
    f"{KEY_METRIC} is 1 for a flagged tract and 0 otherwise, so list the "
    f"flagged tracts with {KEY_METRIC} = 1. For several places, pool as "
    f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one definition and method, "
    "never an average of shares. Tract rows add up exactly to their county "
    "row and county rows to the Georgia row: all are our sums of ERS's tract "
    "flags and 2020 Census populations. Read directly with DuckDB over Parquet."
)

NON_ADDITIVE = [
    {
        "column": "lila_definition",
        "reason": (
            "The definitions flag overlapping sets of tracts (every tract "
            "flagged at 1 mile urban / 20 miles rural is flagged at 1 mile / "
            "10 miles, and those at half a mile / 10 miles; the vehicle "
            f"definition overlaps them), and {DENOMINATOR} is the place's "
            "whole population on every definition row. A sum across "
            "definitions is not a total: pick one."
        ),
    },
    {
        "column": "distance_method",
        "reason": (
            "Straight-line and driving distance classify the same tracts and "
            "residents two ways (every tract flagged by straight-line "
            f"distance is also flagged by driving distance), and "
            f"{DENOMINATOR} repeats on both rows. A sum across methods is not "
            "a total: pick one."
        ),
    },
]

# Replace the emitter's derived examples, which pin lila_definition but not
# distance_method (and so mix the two methods' rows).
_MAIN_PINS = (
    f"lila_definition = '{MAIN_DEFINITION}' AND distance_method = '{MAIN_METHOD}'"
)
EXAMPLE_QUERIES = [
    {
        "description": (
            "Georgia's share of residents in LILA tracts at USDA's main "
            "definition (1 mile urban / 10 miles rural), straight-line distance"
        ),
        "query": (
            f"SELECT * FROM {TOPIC} WHERE year = {YEAR} AND county_fips IS NULL"
            f" AND tract_geoid IS NULL AND {_MAIN_PINS}"
        ),
    },
    {
        "description": ("Every county at USDA's main definition, highest share first"),
        "query": (
            f"SELECT * FROM {TOPIC} WHERE year = {YEAR} AND county_fips IS NOT"
            f" NULL AND {_MAIN_PINS} ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": (
            "The flagged tracts in one county (Fulton: tract GEOIDs start with "
            "its county FIPS, 13121) at USDA's main definition"
        ),
        "query": (
            f"SELECT * FROM {TOPIC} WHERE year = {YEAR} AND tract_geoid LIKE"
            f" '13121%' AND {_MAIN_PINS} AND {KEY_METRIC} = 1"
            " ORDER BY tract_geoid"
        ),
    },
]

_DEFINITIONS_TEXT = (
    f"{MAIN_DEFINITION} (USDA's main definition): at least 500 people, or 33% "
    "of residents, beyond 1 mile in an urban tract or 10 miles in a rural one; "
    "half_mile_urban_10_miles_rural: half a mile urban, 10 miles rural; "
    "1_mile_urban_20_miles_rural: 1 mile urban, 20 miles rural; "
    "no_vehicle_half_mile_or_20_miles: at least 100 households with no "
    "vehicle beyond half a mile, or 500 people (33%) beyond 20 miles, urban "
    "or rural (in Georgia only the no-vehicle part flags any tract)."
)

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": YEAR,
        "description": (
            f"{YEAR}, the year of ERS's SNAP-authorized store list (stores as "
            "of June 2025); the population is from the 2020 Census (see "
            "year_meaning). One release."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (FK to the counties dimension), set on "
            "county rows. NULL on tract rows (the tracts dimension gives each "
            "tract's county, also the first five digits of its GEOID) and on "
            "the Georgia row."
        ),
        "null_meaning": "Tract row (see tract_geoid) or the Georgia (state) row.",
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "example": "13121000100",
        "description": (
            "11-digit 2020 census tract GEOID (FK to the tracts dimension), set "
            f"on tract rows: all {NUM_TRACTS:,} Georgia tracts in ERS's file. "
            "The five water-only tracts of the dimension are not in it. NULL "
            "on county and Georgia rows."
        ),
        "null_meaning": "County row (see county_fips) or the Georgia (state) row.",
    },
    {
        "name": "lila_definition",
        "type": "string",
        "nullable": False,
        "validValues": DEFINITION_VALUES,
        "example": MAIN_DEFINITION,
        "label": "Low-Income, Low-Access Definition",
        "short_description": (
            "USDA's definition of a low-income, low-access tract; "
            f"{MAIN_DEFINITION} is USDA's main one."
        ),
        "description": (
            "USDA's low-income and low-access (LILA) tract definition. A tract "
            "is LILA when it is a low-income tract (New Markets Tax Credit "
            "rule) and enough of its residents live far from the nearest "
            f"SNAP-authorized store: {_DEFINITIONS_TEXT} ERS calls a tract "
            "urban when its population-weighted center lies in a Census urban "
            "area. The first three nest; the vehicle definition overlaps them. "
            "Pick one, never add across them."
        ),
    },
    {
        "name": "distance_method",
        "type": "string",
        "nullable": False,
        "validValues": METHOD_VALUES,
        "example": MAIN_METHOD,
        "label": "Distance Method",
        "short_description": (
            "How distance to the nearest SNAP store is measured; "
            f"{MAIN_METHOD} is the default."
        ),
        "description": (
            "How distance to the nearest SNAP-authorized store is measured: "
            f"{MAIN_METHOD} (as the crow flies; this table's default) or "
            "driving (along the road network). ERS publishes both side by "
            "side and calls neither its main measure. Driving distances are "
            "longer, so "
            "driving flags more tracts: every tract flagged by straight-line "
            "distance is also flagged by driving distance. Pick one, never "
            "add across them."
        ),
    },
    {
        "name": NUMERATOR,
        "type": "int64",
        "unit": "count",
        "label": "Residents of Low-Income, Low-Access Tracts",
        "example": 612409,
        "null_meaning": (
            "Never NULL: ERS publishes every Georgia tract's flags and population."
        ),
        "description": (
            "Residents (2020 Census) of the tracts USDA flags as low-income "
            "and low-access under the row's definition and distance method: "
            "on a tract row, the tract's whole population if flagged and 0 "
            "otherwise; on county and Georgia rows, the sum over their flagged "
            "tracts. Our calculation from ERS's tract flags and populations. "
            "Every resident of a flagged tract counts, not only its low-income "
            f"residents or those far from a store. The numerator of {KEY_METRIC}."
        ),
    },
    {
        "name": DENOMINATOR,
        "type": "int64",
        "unit": "count",
        "label": "Population (2020 Census)",
        "example": GEORGIA_POPULATION,
        "null_meaning": (
            "Never NULL: every Georgia tract in ERS's file has a 2020 Census "
            "population (0 on the seven special-use tracts with no residents)."
        ),
        "description": (
            "The place's 2020 Census population (ERS's POP2020, equal to the "
            "tracts dimension's population_2020): the tract's own, or the sum "
            f"over the county's (Georgia's) tracts; Georgia {GEORGIA_POPULATION:,}. "
            "The same on every definition and method row of a place: never "
            "add it across them. 0 on the seven special-use tracts with no "
            f"residents. The denominator of {KEY_METRIC}."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Share of Residents in Low-Income, Low-Access Tracts",
        "example": 0.0572,
        "null_meaning": (
            "NULL only on the seven special-use tracts with no residents "
            "(GEOIDs ending 980000: 0 people / 0 people); none of them is "
            "flagged."
        ),
        "short_description": (
            "Share of residents living in a census tract USDA flags as "
            "low-income and low-access (far from any SNAP-authorized store)."
        ),
        "description": (
            "Share of residents (2020 Census) living in a tract USDA flags as "
            "low-income and low-access (LILA) under the row's definition and "
            f"distance method: our calculation, {NUMERATOR} / {DENOMINATOR}, "
            "on the 0-1 scale (0.0572 = 5.72%). On a tract row it is 1 (the "
            "tract is flagged) or 0 (not flagged); on county and Georgia rows "
            "it is the share of residents living in flagged tracts. Georgia, "
            "straight-line: 5.72% at USDA's main definition (138 of 2,791 "
            "tracts), 19.71% at half a mile urban / 10 miles rural (511 "
            "tracts), 5.72% at 1 mile urban / 20 miles rural (138), 5.58% by "
            "the vehicle definition (139); driving: 15.00% (379), 25.46% "
            "(693), 14.91% (376) and 10.11% (257). At the main definition, 99 "
            "of 159 counties have no flagged tract by straight-line distance "
            "and 87 by driving. Tracts count whole, so a county with few "
            "tracts can be at 0% or 100% (a one-tract county is 100% when its "
            "tract is flagged). Distance is to any SNAP-authorized store, so "
            "this is not the classic supermarket-based food desert. For "
            f"several places, pool as SUM({NUMERATOR}) / SUM({DENOMINATOR}) "
            "within one definition and method."
        ),
    },
]

# =============================================================================
# 6. Bronze read and flag checks
# =============================================================================


def read_tracts(manifest: TransformManifest) -> pl.DataFrame:
    """Georgia's tracts, one row per tract x distance method, flags typed.

    Columns: ``tract_geoid``, ``county_fips``, ``distance_method``,
    ``source_prefix`` (the member's column prefix, the method's bronze
    label), ``POP2020``, ``LowIncomeTracts`` and every flag in
    ``FLAG_COLUMNS`` (Int8, blank -> NULL). Every guard of ``_sram`` applies.
    """
    zip_path = _sram.check_bronze_files()
    _sram.check_zip_members(zip_path)
    # County keys once, on the General file: every distance row joins to it.
    general = _sram.add_county_fips(_sram.read_general(zip_path, manifest), manifest)
    frames = {
        method: _sram.read_distance(zip_path, method, manifest, pins=LOOKUP_PINS)
        for method in METHOD_VALUES
    }
    _sram.check_same_columns(frames)
    typed = [
        _sram.join_general(frame, general).select(
            "tract_geoid",
            "county_fips",
            pl.lit(method).alias("distance_method"),
            pl.lit(_sram.DISTANCE_METHODS[method]).alias("source_prefix"),
            POP_COL,
            LOW_INCOME_COL,
            *[_sram.to_flag(c) for c in FLAG_COLUMNS],
            # Strict casts: a cell that is neither blank nor a number stops
            # the run (the share is blank on tracts with no residents).
            pl.col(FAR_COUNT).cast(pl.Float64, strict=True),
            pl.col(FAR_SHARE).cast(pl.Float64, strict=True),
        )
        for method, frame in frames.items()
    ]
    return pl.concat(typed)


def _flag_checks() -> dict[str, pl.Expr]:
    """Boolean row tests whose counts must all be 0 (module docstring, 5)."""
    low_income = pl.col(LOW_INCOME_COL) == 1
    checks: dict[str, pl.Expr] = {}
    for lila, la in LOW_ACCESS_FLAGS.items():
        # A LILA flag is never blank, and it is exactly a low-income tract
        # that is low-access (a blank low-access flag counts as not flagged).
        built = (low_income & (pl.col(la) == 1)).fill_null(False).cast(pl.Int8)
        checks[f"{lila}_blank"] = pl.col(lila).is_null()
        checks[f"{lila}_not_{LOW_INCOME_COL}_and_{la}"] = pl.col(lila) != built
    vehicle_parts = (
        ((pl.col(HUNV_FLAG) == 1) | (pl.col(LA20_FLAG) == 1))
        .fill_null(False)
        .cast(pl.Int8)
    )
    checks[f"LATractsVehicle_20_not_{HUNV_FLAG}_or_{LA20_FLAG}"] = pl.col(
        "LATractsVehicle_20"
    ).is_not_null() & (pl.col("LATractsVehicle_20") != vehicle_parts)
    # The prose says no Georgia tract is low-access at 20 miles (so the
    # vehicle definition flags tracts only for their no-vehicle households):
    # ERS's flag and the people counts it is built from must both say so.
    checks[f"{LA20_FLAG}_flagged"] = pl.col(LA20_FLAG) == 1
    checks["500_people_or_33_percent_beyond_20_miles"] = (
        pl.col(FAR_COUNT) >= FAR_PEOPLE_MIN
    ) | (pl.col(FAR_SHARE) >= FAR_SHARE_MIN)
    # A flagged zero-population tract would lose its flag at tract level
    # (0 / 0 share), and blank low-access flags belong to those tracts only.
    no_residents = pl.col(POP_COL) == 0
    checks["zero_population_tract_flagged"] = no_residents & pl.any_horizontal(
        pl.col(c) == 1 for c in LILA_FLAGS
    )
    checks["low_access_flag_blank_on_populated_tract"] = (
        ~no_residents
    ) & pl.any_horizontal(
        pl.col(c).is_null() for c in [*LOW_ACCESS_FLAGS.values(), HUNV_FLAG, LA20_FLAG]
    )
    return checks


def check_flags(tracts: pl.DataFrame, manifest: TransformManifest) -> None:
    """Stop unless every flag is 0/1 and the LILA flags are what ERS says.

    Records the per-method check counts, blank low-access flags, flagged
    tracts and low-income tracts on the manifest (``lila_flag_evidence``).
    """
    for col in [LOW_INCOME_COL, *FLAG_COLUMNS]:
        values = set(tracts[col].drop_nulls().unique().to_list())
        if not values <= {0, 1}:
            raise ValueError(f"{col}: values {sorted(values)} outside 0/1")
    checks = _flag_checks()
    by_method = (
        tracts.group_by("distance_method")
        .agg(
            *[e.fill_null(False).sum().alias(name) for name, e in checks.items()],
            *[(pl.col(c) == 1).sum().alias(f"flagged|{c}") for c in LILA_FLAGS],
            *[
                pl.col(c).is_null().sum().alias(f"blank|{c}")
                for c in [*LOW_ACCESS_FLAGS.values(), HUNV_FLAG, LA20_FLAG]
            ],
            (pl.col(LOW_INCOME_COL) == 1).sum().alias("low_income_tracts"),
            pl.col(FAR_COUNT).max().alias("max_tract_people_beyond_20_miles"),
            pl.col(FAR_SHARE).max().alias("max_tract_pct_beyond_20_miles"),
        )
        .sort("distance_method")
    )
    evidence = {r.pop("distance_method"): r for r in by_method.to_dicts()}
    manifest.add_note(
        "lila_flag_evidence",
        {
            "decision": (
                "Each LILA flag must equal LowIncomeTracts AND its low-access "
                "flag (LATractsVehicle_20 = HUNVFlag OR LATracts20); every "
                "check count must be 0."
            ),
            "by_method": evidence,
        },
    )
    bad = {
        f"{method}:{name}": counts[name]
        for method, counts in evidence.items()
        for name in checks
        if counts[name]
    }
    if bad:
        raise ValueError(f"LILA flag evidence broken on Georgia tracts: {bad}")
    low_income = {m: c["low_income_tracts"] for m, c in evidence.items()}
    if set(low_income.values()) != {DOCUMENTED_LOW_INCOME_TRACTS}:
        raise ValueError(
            f"Low-income tracts {low_income} != {DOCUMENTED_LOW_INCOME_TRACTS} "
            "(quoted in limitations)"
        )
    logger.info(
        f"LILA flags hold on {tracts.height:,} tract x method rows: each is "
        f"{LOW_INCOME_COL} AND its low-access flag; no tract without residents "
        "is flagged"
    )


# =============================================================================
# 7. Reshape and aggregation
# =============================================================================


def _with_share(df: pl.DataFrame) -> pl.DataFrame:
    """The key metric: numerator / population, NULL where nobody lives (0/0)."""
    return df.with_columns(
        pl.when(pl.col(DENOMINATOR) > 0)
        .then(pl.col(NUMERATOR) / pl.col(DENOMINATOR))
        .otherwise(None)
        .alias(KEY_METRIC)
    )


def tract_rows(tracts: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Long tract rows: one per tract x definition x method.

    A flagged tract's numerator is its whole population, else 0. ``county_fips``
    is kept for the county sums; the tract level NULLs it afterwards.
    """
    long = tracts.unpivot(
        on=LILA_FLAGS,
        index=[
            "tract_geoid",
            "county_fips",
            "distance_method",
            "source_prefix",
            POP_COL,
        ],
        variable_name="source_flag",
        value_name="flag",
    ).with_columns(
        pl.col("source_flag")
        .replace_strict(FLAG_TO_DEFINITION)
        .alias("lila_definition")
    )
    manifest.record_categorical(
        column="lila_definition",
        map_dict=FLAG_TO_DEFINITION,
        bronze_series=long["source_flag"],
        gold_series=long["lila_definition"],
    )
    # distance_method comes from which member a row was read from; its bronze
    # label is the member's column prefix (SD_SRAM_ / DD_SRAM_).
    manifest.record_categorical(
        column="distance_method",
        map_dict=PREFIX_TO_METHOD,
        bronze_series=long["source_prefix"],
        gold_series=long["distance_method"],
    )
    return long.select(
        "tract_geoid",
        "county_fips",
        "lila_definition",
        "distance_method",
        (pl.col(POP_COL) * pl.col("flag").cast(pl.Int64)).alias(NUMERATOR),
        pl.col(POP_COL).alias(DENOMINATOR),
    )


def aggregate(tracts_long: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Tract, county and state rows (counts summed, never shares averaged)."""
    sums = [pl.col(NUMERATOR).sum(), pl.col(DENOMINATOR).sum()]
    combo = ["lila_definition", "distance_method"]
    tract = tracts_long.with_columns(pl.lit("tract").alias("detail_level"))
    county = (
        tracts_long.group_by("county_fips", *combo)
        .agg(sums)
        .with_columns(
            pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
            pl.lit("county").alias("detail_level"),
        )
    )
    state = (
        tracts_long.group_by(combo)
        .agg(sums)
        .with_columns(
            pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
            pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
            pl.lit("state").alias("detail_level"),
        )
    )
    rows = _with_share(pl.concat([tract, county, state], how="diagonal"))
    manifest.add_note(
        "tract_aggregation",
        {
            "georgia_tracts": tracts_long["tract_geoid"].n_unique(),
            "definitions": len(DEFINITION_VALUES),
            "distance_methods": len(METHOD_VALUES),
            "tract_rows": tract.height,
            "county_rows": county.height,
            "state_rows": state.height,
            "gold_rows": rows.height,
            "note": (
                "Each tract row's numerator is its POP2020 when ERS flags it, "
                "else 0. Each county row sums its tracts (county FIPS = tract "
                "GEOID prefix); the state row sums all Georgia tracts. Shares "
                "are never averaged."
            ),
        },
    )
    return rows.with_columns(pl.lit(YEAR, dtype=pl.Int32).alias("year"))


def build_gold(tracts: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Reshape, aggregate, harmonize, guard, dedup and null the geography."""
    rows = aggregate(tract_rows(tracts, manifest), manifest)
    combined = pl.concat(harmonize_columns([rows], STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (each place, definition and method is
    # built once); were a key ever repeated, keep the larger population.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=DENOMINATOR)
    # Tract rows drop county_fips (HEALTH_DOMAIN_CONFIG: exactly one geography
    # key per row; the tracts dimension gives the county); state rows both.
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


# =============================================================================
# 8. Documented figures
# =============================================================================


def check_documented_figures(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """Stop if the figures the contract prose quotes no longer hold."""
    state = gold.filter(pl.col("detail_level") == "state")
    flagged = (
        gold.filter((pl.col("detail_level") == "tract") & (pl.col(NUMERATOR) > 0))
        .group_by("distance_method", "lila_definition")
        .len()
    )
    flagged_n = {(r[0], r[1]): r[2] for r in flagged.iter_rows()}
    found_state = {
        (r["distance_method"], r["lila_definition"]): (
            round(100 * r[KEY_METRIC], 2),
            flagged_n.get((r["distance_method"], r["lila_definition"]), 0),
        )
        for r in state.iter_rows(named=True)
    }
    main_county = gold.filter(
        (pl.col("detail_level") == "county")
        & (pl.col("lila_definition") == MAIN_DEFINITION)
    )
    zero_counties = {
        m: main_county.filter(
            (pl.col("distance_method") == m) & (pl.col(NUMERATOR) == 0)
        ).height
        for m in METHOD_VALUES
    }
    state_population = set(state[DENOMINATOR].to_list())
    manifest.add_note(
        "documented_figures",
        {
            "state_pct_and_flagged_tracts": {
                f"{m}|{d}": list(v) for (m, d), v in sorted(found_state.items())
            },
            "counties_without_lila_tract_main_definition": zero_counties,
            "state_population": sorted(state_population),
        },
    )
    stale = {
        f"{k}": (found_state.get(k), v)
        for k, v in DOCUMENTED_STATE.items()
        if found_state.get(k) != v
    }
    if zero_counties != DOCUMENTED_ZERO_COUNTIES:
        stale["zero_counties"] = (zero_counties, DOCUMENTED_ZERO_COUNTIES)
    if state_population != {GEORGIA_POPULATION}:
        stale["state_population"] = (state_population, GEORGIA_POPULATION)
    if stale:
        raise ValueError(f"Documented figures are stale (found, pinned): {stale}")
    main = found_state[(MAIN_METHOD, MAIN_DEFINITION)]
    logger.info(
        f"Georgia, {MAIN_METHOD} {MAIN_DEFINITION}: {main[0]}% of "
        f"{GEORGIA_POPULATION:,} residents in {main[1]} LILA tracts"
    )


def note_county_ranges(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-combination county ranges and the top county, for the review."""
    county = gold.filter(pl.col("detail_level") == "county")
    ranges = (
        county.sort(KEY_METRIC, descending=True)
        .group_by("distance_method", "lila_definition", maintain_order=True)
        .agg(
            pl.col(KEY_METRIC).min().round(4).alias("min_pct"),
            pl.col(KEY_METRIC).median().round(4).alias("median_pct"),
            pl.col(KEY_METRIC).max().round(4).alias("max_pct"),
            pl.col("county_fips").first().alias("top_county"),
            (pl.col(NUMERATOR) == 0).sum().alias("counties_with_zero"),
        )
        .sort("distance_method", "lila_definition")
    )
    manifest.add_note(
        "county_ranges",
        {
            f"{r.pop('distance_method')}|{r.pop('lila_definition')}": r
            for r in ranges.to_dicts()
        },
    )


# =============================================================================
# 9. Contract
# =============================================================================


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How many Georgians live in a census tract USDA flags as "
            "low-income and low-access (LILA), the designation often called a "
            "food desert, for Georgia, its 159 counties and its 2,791 census "
            "tracts, from the U.S. Department of Agriculture Economic Research "
            "Service's 2025 SNAP-authorized Retailer Access Map (Food Access "
            "Research Atlas): the residents (2020 Census) of flagged tracts and "
            "their share of the population. A LILA tract is a low-income tract "
            "where at least 500 people, or 33% of residents, live far from the "
            "nearest SNAP-authorized store (any store accepting SNAP, "
            "convenience and dollar stores included). USDA's main definition "
            "uses 1 mile in urban tracts and 10 miles in rural ones; two other "
            "urban/rural distances and a vehicle-based definition are also "
            "served, each by straight-line and by driving distance. Tract rows "
            "give each tract's flag; county and state figures are our sums of "
            "the tracts."
        ),
        title="Low-Income, Low-Access Tracts (USDA 2025 SNAP Store Map)",
        summary=(
            "Share of residents living in census tracts USDA flags as "
            "low-income and far from any SNAP-authorized store, by tract and "
            "county."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Department of Agriculture, Economic Research Service: Food "
            "Access Research Atlas, 2025 SNAP-authorized Retailer Access Map "
            f"(SRAM) data download (released {_sram.RELEASE_DATE}; "
            f"SNAP-authorized stores as of {_sram.STORE_LIST_DATE}, 2020 census "
            "tracts and 2020 Census population, low-income tracts from the "
            "American Community Survey 2020-2024), retrieved "
            f"{_sram.RETRIEVED}. Citation: {_sram.CITATION}"
        ),
        source_url=_sram.SOURCE_URL,
        update_frequency="irregular",
        year_range=(YEAR, YEAR),
        limitations=LIMITATIONS,
        usage=USAGE,
        example_queries=EXAMPLE_QUERIES,
        quality_checks=QUALITY_CHECKS,
        non_additive=NON_ADDITIVE,
        year_meaning=YEAR_MEANING,
        # Whole tracts are flagged, so residents are not independent events:
        # no metric_component (see the module docstring), pooled_rates instead.
        pooled_rates=[
            {"column": KEY_METRIC, "numerator": NUMERATOR, "denominator": DENOMINATOR}
        ],
        # ERS suppresses nothing: a NULL share is a tract with no residents
        # (0 / 0), and a 0 is a place with no flagged tract.
        suppressed_to_null=False,
        search_aliases={
            "en": [
                "food deserts",
                "food desert map",
                "LILA tracts",
                "low income low access",
                "grocery deserts",
                "no car grocery access",
                "healthy food access",
                "poor neighborhoods groceries",
            ],
            "es": [
                "desiertos alimentarios",
                "desierto de comida",
                "zonas sin supermercados",
                "bajos ingresos sin supermercado",
                "barrios sin tiendas",
                "sin carro ni tienda",
                "acceso a alimentos saludables",
                "LILA",
            ],
        },
    )


# =============================================================================
# 10. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    tracts = read_tracts(manifest)
    check_flags(tracts, manifest)
    manifest.add_note(
        "source_columns_not_served",
        "Everything but CensusTract20, County20, POP2020, LowIncomeTracts and "
        "the {SD,DD}_SRAM_ LILATracts_* flags (LA1and10, LAhalfand10, "
        "LA1and20, LATractsVehicle_20, HUNVFlag and LATracts20 are read only "
        "to check the LILA flags). Never read into gold: TractLOWI and every "
        "LALOWI*/lalowi* count (owner decision; the structure doc finds "
        "TractLOWI implausible). People beyond each distance are "
        "health/usda/food_access.",
    )
    manifest.add_note(
        "sram_helper",
        "Shared reading through src/etl/health/usda/_sram.py (not edited by "
        "this topic).",
    )

    combined = build_gold(tracts, manifest)
    # No §4b mask: every flag is 0/1 and every count a whole number from 0 to
    # its tract's population (check_flags and _sram stop the run otherwise).
    check_documented_figures(combined, manifest)
    note_county_ranges(combined, manifest)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        combined,
        required_non_null=[
            "year",
            "detail_level",
            "lila_definition",
            "distance_method",
            NUMERATOR,
            DENOMINATOR,
        ],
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
