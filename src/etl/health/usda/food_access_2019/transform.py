"""Transform USDA ERS's 2019 Large Retailer Access Map into food_access_2019.

How many Georgians lived far from a supermarket, supercenter or large grocery
store, for Georgia and each of its 159 counties: the residents (2010 Census)
living more than a set straight-line distance from the nearest such store on
ERS's 2019 store list, and their share of the population. USDA's main
definition, the default ``distance_threshold``, counts people more than 1 mile
from a store in urban census tracts and more than 10 miles in rural tracts.

Bronze: ``data/bronze/health/usda/food_access_2019/`` (structure doc +
catalog entry G3 of ``docs/health-data-sources.md``):
``2019_Food_Access_Research_Atlas_Data.zip`` (the 2019 LRAM download, formerly
the Food Access Research Atlas; members ``Food Access Research Atlas.csv``,
72,531 2010 tracts x 147 columns, ``VariableLookup.csv`` and ``ReadMe.csv``)
and ``lram_reference_guide_{date}.html`` (ERS's variable definitions, read by
hand, not by the run). The file set and the zip's members are pinned; a
missing or an extra file stops the run. ``ReadMe.csv`` is prose (a contents
list and "Initial release: April 2021") and is not read.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a resident living beyond distance X from the
nearest supermarket, supercenter or large grocery store. The seven distance
thresholds are same-event variants (criterion 4) served long on a
``distance_threshold`` grain categorical; the population is the key metric's
denominator (criterion 2).

Key metric (§4c): ``pct_population_low_access`` (``proportion``) =
``num_population_low_access`` / ``num_population``, our calculation on every
row, with both counts as its ``metric_component`` numerator and denominator.

Design decisions (judgment items; the run report lists them):

1. **County and state rows, not tracts.** ERS publishes 2010 census tracts,
   which do not join the platform's 2020 tracts dimension. Georgia's 159
   counties are the same in 2010 and 2020, and every 2010 tract lies in one
   county (county FIPS = the first five digits of the tract GEOID, checked
   against ERS's county name and the counties dimension), so each county row
   sums its tracts' low-access counts and ``Pop2010``, and the state row sums
   all 1,957 tracts. The share is the summed count over the summed
   population, never an average of tract shares (ERS's own shares are rounded
   to 0.01 percentage points and not read). Our calculation, said in
   ``limitations`` and ``usage``. The state total equals Georgia's 2010
   Census count, 9,687,653, so the 2010 tracts ERS leaves out have no
   residents (pinned; a quality check keeps it).
2. **``distance_threshold``: seven values.** ERS's three combined urban/rural
   definitions (``LAPOP1_10``, ``LAPOP05_10``, ``LAPOP1_20``) and its four
   single distances applied to every tract (``lapophalf``, ``lapop1``,
   ``lapop10``, ``lapop20``). The single distances answer questions the
   combined ones cannot ("how many people live more than 10 miles from a
   supermarket?") and are published counts of the same event, so they are
   kept (preserve bronze granularity). Names put the urban/rural definitions
   first alphabetically (``1_mile_urban_10_miles_rural`` sorts before
   ``all_tracts_*`` and ``half_mile_*``) and first in the enum, so the Data
   Explorer (first value at equal row counts) and MCP ``recommended_query``
   (enum order) both default to USDA's main definition without a code change.
   The thresholds nest, and ``num_population`` repeats on every threshold
   row, so the column is ``non_additive``; a quality check keeps the nesting.
3. **NULL counts are 0.** ERS writes a missing count as the literal
   ``NULL``. In Georgia, 9 to 1,953 tracts per count column are ``NULL`` and
   none is blank. A ``NULL`` means nobody in the tract lives beyond that
   distance, so it is summed as 0 (the catalog's 30.9% statewide figure
   does the same). Evidence, each checked on every run (hard failure
   otherwise, results on the manifest as ``null_count_evidence``): (a) every
   ``NULL`` count's own ERS low-access flag is 0 (``LATracts_half``,
   ``LATracts1``, ``LATracts10``, ``LATracts20``, ``LA1and10``,
   ``LAhalfand10``, ``LA1and20``; the half- and 1-mile flags are 0 on every
   rural tract, so for rural tracts (b) carries the evidence); (b) a ``NULL``
   at one distance is ``NULL`` at every farther distance, and a published 0
   is followed by ``NULL`` at every farther distance, the pattern of "nobody
   that far", never of a cell that was not computed; (c) each combined count
   is exactly the single-distance count of the tract's urban/rural rule,
   ``NULL`` included (``LAPOP1_10`` = ``lapop1`` in urban, ``lapop10`` in
   rural tracts); (d) the share columns are ``NULL`` exactly where the counts
   are. Checked outside the run (the Food Environment Atlas is another bronze
   directory): ERS's own 2019 county roll-up of this map
   (``health/usda/food_environment_atlas``, ``LACCESS_POP19`` and
   ``PCT_LACCESS_POP19``) matches these county sums with ``NULL`` as 0 to
   within 3.7 people and 0.02 percentage points in all 159 counties, with
   each county's whole 2010 population as the denominator; dropping the
   ``NULL`` tracts instead would move county shares by up to 60 points. So no
   gold cell is NULL. ``zero_is_real=False`` (nothing is suppressed,
   ``suppressed_to_null=False``): ERS's tract counts are whole-number
   estimates, and 8 Georgia single-distance cells show a published 0 beside a
   positive share (Marion County tract ``13197920200``: ``lapop10`` 0,
   ``lapop10share`` 0.01), so a 0 can be a fraction of a person rounded
   down, not a true absence (Codex review, 2026-10-28).
4. **``year`` = 2019**, the store-list year (ERS's own label for the map).
   The population is the 2010 Census and ERS's low-income measures use ACS
   2014-2018, so ``year_meaning`` says so; it is one release, not a series.
5. **No subgroups.** ERS also publishes low-income people (``LALOWI*``,
   ``lalowi*``; LRAM's ``TractLOWI`` is plausible, 36.8% of the population,
   unlike SRAM's), children, seniors, race groups (one race alone) and
   Hispanic people (an overlay on race), but only low-income people at the
   combined thresholds. Left out to keep one clean grain; they can come back
   as a ``population_group`` categorical with an ``all`` total carrying every
   current row (a minor version under the platform's grain-change rule), and
   the race groups must then stay off the ``demographic`` FK (they are not
   mutually exclusive with Hispanic). Housing-unit counts (``lahunv*``,
   ``lasnap*``, ``OHU2010``), the tract flags and the tract context columns
   (poverty, income, group quarters) stay in bronze.
6. **Wording.** The measure is low access to a supermarket, supercenter or
   large grocery store by straight-line distance; never "food desert"
   without qualification (USDA's low-income and low-access tract designation
   is a different measure, not served). ``limitations`` says the SNAP-store
   map (SRAM, 2025) is not comparable and must not be spliced or trended with
   this one.

Reading: ``read_bronze_file(path, zip_member=..., infer_schema_length=0,
return_loss=True)`` (all-Utf8; the reader extracts the member under
``data/_scratch/``). The reader turns its own suppression markers (``*``,
``-``, ``NA``...) into NULL; this file uses none (no reader NULLs, checked),
so ``NULL`` strings are mapped explicitly and every other cell is cast
strictly: a cell that is neither an integer nor ``NULL`` stops the run.
``VariableLookup.csv`` is read too: it must document every data column
(case-insensitively: it lists ``POP2010``, the header is ``Pop2010``), and the
long names of the columns this run uses are pinned.

Filters: only the state filter (``State == "Georgia"``, asserted equal to
tract GEOIDs starting ``13``), recorded with ``record_filtered``
(``state_not_georgia``); the national row count is the bronze count. The
1,957 Georgia tracts are then summed into 159 county rows and one state row
per threshold (1,120 gold rows; noted as ``tract_aggregation``).

Dedup tie-break: a documented no-op. Every county and state row is built
once per threshold by the group-by (the collision guard and grain-uniqueness
check confirm); ``sort_col="num_population"`` would keep the larger
population if a key ever repeated.

§4b masks: none. Every count is a whole number from 0 to the tract's
``Pop2010`` (checked), and the thresholds nest exactly. Extreme but
conceivable, preserved and documented on the key metric: Chattahoochee County
(13053), 97.6% beyond 1 mile urban / 10 miles rural (the highest). 29% of
its residents live in group quarters, but the share is the same without
them; food sources on the Army post may not be on ERS's 2019 store list.
``check_documented_figures`` stops the run if it or the statewide
figures the prose quotes move.

Quality checks authored (§15b): the key metric as numerator / population;
the seven thresholds nesting (single distances in order, the combined
definitions between the single distances they are built from); one
population per place across thresholds; county rows summing exactly to the
state row; one state row and 159 county rows per threshold, seven
thresholds; the state population equal to the 2010 Census count; metrics
never NULL; year 2019 only; tract_geoid always NULL.

Usage:
    uv run python -m src.etl.health.usda.food_access_2019.transform
"""

from __future__ import annotations

import logging
import zipfile
from pathlib import Path

import polars as pl

from src.etl.health.usda.download import FARA_PAGE, LRAM_ZIP
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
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

TOPIC = "food_access_2019"
BRONZE_DIR = Path("data/bronze/health/usda/food_access_2019")
GOLD_DIR = Path("data/gold/health/food_access_2019")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")

ZIP_NAME = LRAM_ZIP[0]  # 2019_Food_Access_Research_Atlas_Data.zip
DATA_MEMBER = "Food Access Research Atlas.csv"
LOOKUP_MEMBER = "VariableLookup.csv"
README_MEMBER = "ReadMe.csv"
ZIP_MEMBERS = {DATA_MEMBER, LOOKUP_MEMBER, README_MEMBER}
GUIDE_GLOB = "lram_reference_guide_*.html"
DOC_FILES = {"_provenance.md", "bronze-data-structure.md"}

ERA = "lram_2019"  # one release, one layout
YEAR = 2019  # the store-list year labels the release (see YEAR_MEANING)
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
GEORGIA = "Georgia"
GEORGIA_FIPS = "13"
NUM_GEORGIA_COUNTIES = 159
NULL_TOKEN = "NULL"  # ERS's literal for a missing count
NUM_DATA_COLUMNS = 147

# Georgia's 2010 Census population (U.S. Census Bureau). ERS's tracts must add
# up to it: the 2010 tracts absent from ERS's file then have no residents.
GEORGIA_POPULATION_2010 = 9_687_653

# =============================================================================
# 2. Source columns
# =============================================================================

TRACT_COL = "CensusTract"
STATE_COL = "State"
COUNTY_COL = "County"
URBAN_COL = "Urban"
POP_COL = "Pop2010"  # VariableLookup lists it as POP2010
# Group-quarters context, read only for the figures the prose quotes.
GQ_COUNT_COL = "NUMGQTRS"
GQ_FLAG_COL = "GroupQuartersFlag"

# Gold distance_threshold value -> (ERS count column, ERS low-access flag for
# the same threshold). Order is the contract enum order: USDA's main
# definition first (MCP's recommended_query default is the first enum value).
THRESHOLDS: dict[str, tuple[str, str]] = {
    "1_mile_urban_10_miles_rural": ("LAPOP1_10", "LA1and10"),
    "half_mile_urban_10_miles_rural": ("LAPOP05_10", "LAhalfand10"),
    "1_mile_urban_20_miles_rural": ("LAPOP1_20", "LA1and20"),
    "all_tracts_half_mile": ("lapophalf", "LATracts_half"),
    "all_tracts_1_mile": ("lapop1", "LATracts1"),
    "all_tracts_10_miles": ("lapop10", "LATracts10"),
    "all_tracts_20_miles": ("lapop20", "LATracts20"),
}
THRESHOLD_VALUES = list(THRESHOLDS)
MAIN_THRESHOLD = THRESHOLD_VALUES[0]
SOURCE_TO_THRESHOLD = {src: gold for gold, (src, _) in THRESHOLDS.items()}
COUNT_COLUMNS = [src for src, _ in THRESHOLDS.values()]
FLAG_COLUMNS = [flag for _, flag in THRESHOLDS.values()]

# Single distances, nearest first: a person beyond one is beyond every
# nearer one.
SINGLE_DISTANCES = ["lapophalf", "lapop1", "lapop10", "lapop20"]
# Combined definition -> (its urban single distance, its rural one).
COMBINED_PARTS: dict[str, tuple[str, str]] = {
    "LAPOP1_10": ("lapop1", "lapop10"),
    "LAPOP05_10": ("lapophalf", "lapop10"),
    "LAPOP1_20": ("lapop1", "lapop20"),
}

REQUIRED_COLUMNS = [
    TRACT_COL,
    STATE_COL,
    COUNTY_COL,
    URBAN_COL,
    POP_COL,
    *COUNT_COLUMNS,
    *FLAG_COLUMNS,
    *[f"{c}share" for c in SINGLE_DISTANCES],
    GQ_COUNT_COL,
    GQ_FLAG_COL,
]
ERA_SIGNATURES = {ERA: REQUIRED_COLUMNS}

# VariableLookup long names of the columns the gold is built from, pinned so a
# re-defined column cannot slip through under the same name.
LOOKUP_PINS: dict[str, str] = {
    "CensusTract": "Census tract",
    "Urban": "Urban tract",
    "POP2010": "Population, tract total",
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
}
LOOKUP_COLUMNS = ["Field", "LongName", "Description"]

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
    "distance_threshold",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "distance_threshold": pl.Utf8,
    NUMERATOR: pl.Int64,
    DENOMINATOR: pl.Int64,
    KEY_METRIC: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "distance_threshold"]
DEDUP_KEYS = {
    "county": ["year", "county_fips", "distance_threshold"],
    "state": ["year", "distance_threshold"],
}

SHARE_TOLERANCE = 1e-9  # key metric vs its recomputation in SQL

# =============================================================================
# 4. Quality checks (§15b)
# =============================================================================

# Short aliases for the pivoted threshold counts in the nesting check.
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
_METRICS_NOT_NULL = " AND ".join(f"{c} IS NOT NULL" for c in METRIC_COLUMNS)

QUALITY_CHECKS = [
    {
        "name": "key_metric_is_low_access_over_population",
        "description": (
            f"{KEY_METRIC} equals {NUMERATOR} / {DENOMINATOR} on every row "
            f"(within {SHARE_TOLERANCE}): our calculation from the summed "
            "tract counts. The population is at least 1."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_METRICS_NOT_NULL}"
            f" AND ({DENOMINATOR} < 1 OR ABS({KEY_METRIC} - "
            f"{NUMERATOR}::DOUBLE / {DENOMINATOR}) > {SHARE_TOLERANCE})"
        ),
        "mustBe": 0,
    },
    {
        "name": "distance_thresholds_nest",
        "description": (
            "For every place, the low-access counts nest: half a mile >= 1 "
            "mile >= 10 miles >= 20 miles for the single distances; half mile "
            "urban / 10 miles rural >= 1 mile urban / 10 miles rural >= 1 mile "
            "urban / 20 miles rural; and each combined definition lies between "
            "the single-distance totals it is built from (a tract counts its "
            "urban or its rural distance)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, county_fips, {_PIVOT}"
            " FROM {object} GROUP BY year, county_fips)"
            f" WHERE {_NEST_VIOLATION}"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_population_per_place",
        "description": (
            f"{DENOMINATOR} is the same on every distance_threshold row of a "
            "county (or the state): one 2010 population divides every "
            "threshold, so it never adds across thresholds."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips FROM {object}"
            f" GROUP BY year, county_fips HAVING MIN({DENOMINATOR})"
            f" <> MAX({DENOMINATOR}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "counties_sum_to_state_row",
        "description": (
            "For every distance_threshold, the 159 county rows sum exactly to "
            f"the state row, for both {NUMERATOR} and {DENOMINATOR}: both are "
            "sums of the same 1,957 tracts."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, distance_threshold,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {NUMERATOR} END) AS cn,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {NUMERATOR} END) AS sn,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {DENOMINATOR} END) AS cp,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {DENOMINATOR} END) AS sp"
            " FROM {object} GROUP BY year, distance_threshold)"
            " WHERE cn IS DISTINCT FROM sn OR cp IS DISTINCT FROM sp"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_row_and_159_county_rows_per_threshold",
        "description": (
            "Every year has all seven distance thresholds, and each has "
            "exactly one state row and one row for each of Georgia's 159 "
            "counties (every county has 2010 tracts in ERS's file)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT year, distance_threshold,"
            " COUNT(*) FILTER (WHERE county_fips IS NULL) AS n_state,"
            " COUNT(DISTINCT county_fips) AS n_counties,"
            " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS n_county_rows"
            " FROM {object} GROUP BY year, distance_threshold)"
            f" WHERE n_state <> 1 OR n_counties <> {NUM_GEORGIA_COUNTIES}"
            f" OR n_county_rows <> {NUM_GEORGIA_COUNTIES})"
            " + (SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(DISTINCT distance_threshold) AS n FROM {object}"
            f" GROUP BY year) WHERE n <> {len(THRESHOLD_VALUES)})"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_population_is_2010_census_count",
        "description": (
            f"The state row's {DENOMINATOR} is {GEORGIA_POPULATION_2010:,}, "
            "Georgia's 2010 Census population: ERS's tracts cover every "
            "resident (the 2010 tracts absent from its file have none)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL"
            f" AND {DENOMINATOR} IS DISTINCT FROM {GEORGIA_POPULATION_2010}"
        ),
        "mustBe": 0,
    },
    {
        "name": "metrics_never_null",
        "description": (
            "ERS suppresses nothing, and a NULL tract count is nobody beyond "
            "the distance (summed as 0), so a NULL metric can only be a "
            "transform defect."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE NOT (" + _METRICS_NOT_NULL + ")",
        "mustBe": 0,
    },
    {
        "name": "single_release_year_2019",
        "description": (
            f"One release: every row has year {YEAR} (the store-list year; "
            f"at or after the health domain floor, {FIRST_HEALTH_YEAR})."
        ),
        "dimension": "consistency",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE year <> {YEAR}",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: ERS's tracts are 2010 tracts, which do not join "
            "the platform's 2020 tracts dimension, so every row is a county "
            "row or the state row and tract_geoid is always NULL."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

# =============================================================================
# 5. Contract prose
# =============================================================================

# Figures the prose quotes, pinned; check_documented_figures stops the run if
# the data no longer gives them (state shares rounded to 0.1 point).
DOCUMENTED_STATE_PCT = {
    "1_mile_urban_10_miles_rural": 30.9,
    "half_mile_urban_10_miles_rural": 55.8,
    "1_mile_urban_20_miles_rural": 29.8,
    "all_tracts_half_mile": 82.6,
    "all_tracts_1_mile": 54.8,
    "all_tracts_10_miles": 1.1,
}
DOCUMENTED_MAIN_STATE_COUNT = 2_992_914
DOCUMENTED_20_MILE_STATE_COUNT = 452
DOCUMENTED_GROUP_QUARTERS = 253_199
DOCUMENTED_GQ_TRACTS = 10
EXTREME_COUNTY = {"county_fips": "13053", "pct": 97.6}  # Chattahoochee
DOCUMENTED_MAIN_ZERO_COUNTIES = 6

YEAR_MEANING = (
    f"year {YEAR} is the year of ERS's store list: the supermarkets, "
    "supercenters and large grocery stores located as of 2019 (USDA's list of "
    "SNAP-authorized stores merged with the TDLinx store directory). The "
    "people counted are the 2010 Census population, so each figure says how "
    "many 2010 residents lived far from a 2019 store, not how many Georgians "
    "lived far from a store in 2019. ERS's low-income measures, which use "
    "incomes from the 2014-2018 American Community Survey, are not in this "
    "table. ERS released the map in April 2021; it is one release, "
    "not a series, and no other year is in this table."
)

_DISTANCE_TEXT = (
    "Distance is straight-line, from the center of each half-kilometer grid "
    "cell where ERS placed the population (from 2010 census blocks) to the "
    "center of the cell with the nearest store: not travel distance, and "
    "blind to roads, vehicles, transit, prices and store quality."
)

LIMITATIONS = (
    f"One release, not a series: where Georgia's 2010 Census population lived "
    "relative to the supermarkets, supercenters and large grocery stores of "
    f"2019 (year {YEAR} labels the store list; see year_meaning). A resident "
    "has low access when the nearest such store is more than a set "
    "straight-line distance away: by USDA's main definition (distance_"
    f"threshold {MAIN_THRESHOLD}) more than 1 mile in an urban census tract "
    "and more than 10 miles in a rural one. The thresholds nest: pick one. "
    "Not USDA's 'food desert' (low-income and low-access tract) designation: "
    "this counts everyone beyond the distance, at any income and in any "
    "tract. County and state figures are our calculation: ERS publishes 2010 "
    "census tracts, which do not match the 2020 tracts, so each county row "
    "sums its tracts' counts and 2010 populations (Georgia's 159 counties "
    "did not change between 2010 and 2020) and the share is the summed count "
    "over the summed population. "
    f"{_DISTANCE_TEXT} Other food sources (convenience and dollar stores, "
    "small grocers, farmers' markets) do not count. A county's figure at the "
    "urban/rural thresholds mixes its urban tracts (the 1-mile or half-mile "
    "rule) and its rural tracts (10 or 20 miles); ERS calls a tract rural when "
    "its population-weighted center is outside any urban area of 2,500 or "
    "more people. Where nobody lives beyond the distance, ERS writes NULL (no "
    "value) in place of a tract's count; those tracts count as 0 here (ERS "
    "flags none of them as low access at that distance, and none has anyone "
    "at a farther distance). Tract counts are ERS's whole-number estimates, "
    "so a 0, a tract's or a county's, can be a fraction of a person rounded "
    "down rather than nobody (a few tracts show a count of 0 beside a "
    "positive share), and sums can differ by a few people from ERS's own "
    "unrounded county figures. "
    "Residents of group quarters (dormitories, barracks, prisons, nursing "
    f"homes: {DOCUMENTED_GROUP_QUARTERS:,} Georgians in ERS's file) count "
    "where they live, though many have food provided on site; ERS marks "
    f"{DOCUMENTED_GQ_TRACTS} Georgia tracts where at least 67%% of residents "
    "live in group quarters. Not comparable with USDA's 2025 SNAP-authorized "
    "Retailer Access Map (SRAM): it counts any SNAP-authorized store "
    "(including convenience and dollar stores), on 2020 tracts with 2020 "
    "population, so never splice the two or read a trend between them. ERS "
    "expects a new version of this map in winter 2026-27, which would be a "
    "separate release. ERS's file lists 1,957 Georgia tracts; the 2010 tracts "
    "it leaves out have no residents (its population adds up to Georgia's 2010 "
    f"Census count, {GEORGIA_POPULATION_2010:,}). ERS suppresses nothing, "
    "and there are no NULLs; a 0 means nobody, or by ERS's estimate less "
    "than one person, lives beyond the distance. Not "
    "served: ERS's counts for low-income people, children, seniors, race and "
    "ethnicity groups and households without a vehicle, its tract flags, and "
    "tract rows. tract_geoid is always NULL."
)

USAGE = (
    "Star-schema fact table at state and county grain, one release (year "
    f"{YEAR}). Join the counties dimension on county_fips (NULL on the Georgia "
    "row); tract_geoid is always NULL. Always pin distance_threshold: "
    f"{MAIN_THRESHOLD} is USDA's main low-access definition. The thresholds "
    "nest (people beyond 1 mile are also beyond half a mile), so never add "
    "rows across them. For several counties, pool as "
    f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one threshold, never an "
    f"average of county shares. {DENOMINATOR} repeats on every threshold row "
    "of a place: never add it across thresholds. County rows add up exactly "
    "to the Georgia row. County and state figures are our calculation, sums "
    "of ERS's 2010 census-tract counts. Read directly with DuckDB over Parquet."
)

NON_ADDITIVE = [
    {
        "column": "distance_threshold",
        "reason": (
            "The thresholds count the same residents at different distances: "
            "everyone beyond 1 mile is also beyond half a mile, and the "
            "urban/rural definitions overlap the single distances they are "
            f"built from. {DENOMINATOR} is the place's whole 2010 population, "
            "repeated on every threshold row. A sum across thresholds is not "
            "a total: pick one threshold."
        ),
    }
]

_NEVER_NULL = (
    "Never NULL: ERS suppresses nothing, and a tract count ERS writes as NULL "
    "(no value: nobody beyond the distance) is summed as 0."
)
_NEVER_NULL_POPULATION = (
    "Never NULL: every Georgia tract in ERS's file has a 2010 Census population."
)

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": YEAR,
        "description": (
            f"{YEAR}, the year of ERS's supermarket list; the population is "
            "from the 2010 Census (see year_meaning). One release."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (FK to the counties dimension): the "
            "first five digits of ERS's 2010 census tract codes. NULL on the "
            "Georgia (state) row."
        ),
        "null_meaning": "Statewide row (Georgia as a whole).",
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: ERS publishes 2010 census tracts, which do not join "
            "the 2020 tracts dimension, so figures are summed to counties. "
            "Kept for the health domain's standard key shape."
        ),
        "null_meaning": "Always NULL (no tract rows).",
    },
    {
        "name": "distance_threshold",
        "type": "string",
        "nullable": False,
        "validValues": THRESHOLD_VALUES,
        "example": MAIN_THRESHOLD,
        "label": "Distance Threshold",
        "short_description": (
            "How far from a supermarket counts as low access; "
            f"{MAIN_THRESHOLD} is USDA's main definition."
        ),
        "description": (
            "The straight-line distance to the nearest supermarket, "
            "supercenter or large grocery store beyond which a resident counts "
            "as having low access. USDA's urban/rural definitions: "
            f"{MAIN_THRESHOLD} (USDA's main definition: more than 1 mile in "
            "urban tracts, more than 10 miles in rural tracts), "
            "half_mile_urban_10_miles_rural and 1_mile_urban_20_miles_rural. "
            "One distance for every tract, urban or rural: all_tracts_half_"
            "mile, all_tracts_1_mile, all_tracts_10_miles and all_tracts_20_"
            "miles. ERS calls a tract rural when its population-weighted "
            "center is outside any urban area of 2,500 or more people. The "
            "thresholds nest (a resident beyond 1 mile is also beyond half a "
            "mile): pick one, never add across them."
        ),
    },
    {
        "name": NUMERATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "label": "Residents with Low Access",
        "example": 271723,
        "null_meaning": _NEVER_NULL,
        "description": (
            "Residents (2010 Census) living beyond the distance threshold from "
            "the nearest supermarket, supercenter or large grocery store on "
            "ERS's 2019 list: the sum of ERS's 2010 census-tract counts in the "
            "county (or Georgia), a tract count ERS writes as NULL (no value) "
            "counted as 0. Our calculation. ERS's tract counts are "
            "whole-number estimates, so a 0 can be less than one person "
            f"rounded down. The numerator of {KEY_METRIC}."
        ),
    },
    {
        "name": DENOMINATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "label": "Population (2010 Census)",
        "example": 920581,
        "null_meaning": _NEVER_NULL_POPULATION,
        "description": (
            "The county's (or Georgia's) 2010 Census population: the sum of "
            "ERS's 2010 census-tract populations (Georgia "
            f"{GEORGIA_POPULATION_2010:,}, the 2010 Census count). The same on "
            "every distance_threshold row of a place: never add it across "
            f"thresholds. The denominator of {KEY_METRIC}."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Share of Residents with Low Access to a Supermarket",
        "example": 0.2952,
        "null_meaning": _NEVER_NULL,
        "short_description": (
            "Share of residents living beyond the distance threshold from the "
            "nearest supermarket, supercenter or large grocery store."
        ),
        "description": (
            "Share of residents (2010 Census) living beyond the distance "
            "threshold, straight-line, from the nearest supermarket, "
            "supercenter or large grocery store on ERS's 2019 list: our "
            f"calculation, {NUMERATOR} / {DENOMINATOR}, on the 0-1 scale "
            "(0.309 = 30.9%%). Georgia: 30.9%% at USDA's main definition (1 "
            "mile urban / 10 miles rural), 55.8%% at half a mile urban / 10 "
            "miles rural, 29.8%% at 1 mile urban / 20 miles rural; 82.6%% "
            "beyond half a mile and 54.8%% beyond 1 mile in every tract, 1.1%% "
            f"beyond 10 miles and {DOCUMENTED_20_MILE_STATE_COUNT} people "
            "beyond 20 miles. Low access, not USDA's low-income and low-access "
            "('food desert') tract designation. For several counties, pool as "
            f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one threshold. "
            "Chattahoochee County's 97.6%% at the main definition (the "
            "highest) is preserved as published: 29%% of its residents live "
            "in group quarters, and the share is the same without them; food "
            "sources on the Army post may not be on ERS's 2019 store list."
        ),
    },
]

# =============================================================================
# 6. Bronze read
# =============================================================================


def check_bronze_files() -> Path:
    """The bronze directory holds exactly the pinned zip, guide and docs."""
    present = {p.name for p in BRONZE_DIR.iterdir() if p.is_file()}
    guides = {n for n in present if Path(n).match(GUIDE_GLOB)}
    expected = {ZIP_NAME, *DOC_FILES}
    missing = sorted(expected - present)
    extra = sorted(present - expected - guides)
    if missing or extra or len(guides) != 1:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: bronze files differ from the pinned set (missing "
            f"{missing}, unexpected {extra}, reference guides {sorted(guides)})"
        )
    return BRONZE_DIR / ZIP_NAME


def _read_member(
    path: Path, member: str, manifest: TransformManifest
) -> tuple[pl.DataFrame, str]:
    """One zip member, all-Utf8, read loss recorded (any loss stops the run)."""
    df, loss = read_bronze_file(
        path, zip_member=member, infer_schema_length=0, return_loss=True
    )
    source = f"{path.name}:{loss['member']}"
    manifest.record_read_loss(YEAR, source, loss["raw_rows"], loss["parsed_rows"])
    if loss["parsed_rows"] < loss["raw_rows"]:
        raise ValueError(f"{source}: read loss {loss}; investigate before use")
    # infer_schema_length=0 reads every column as text; any other dtype means
    # the reader fell back to pandas (which infers types and drops zeros).
    typed = {c: str(t) for c, t in df.schema.items() if t != pl.Utf8}
    if typed:
        raise ValueError(f"{source}: columns not read as text: {typed}")
    return df, source


def check_zip_members(path: Path) -> None:
    """The archive holds exactly the three members ERS ships."""
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
    if names != ZIP_MEMBERS:
        raise ValueError(
            f"{path.name}: members {sorted(names)} != {sorted(ZIP_MEMBERS)}"
        )


def check_lookup(
    path: Path, data_columns: list[str], manifest: TransformManifest
) -> None:
    """VariableLookup documents every data column; used long names are pinned.

    Matching is case-insensitive: the lookup lists ``POP2010`` where the data
    header reads ``Pop2010``.
    """
    lookup, source = _read_member(path, LOOKUP_MEMBER, manifest)
    if lookup.columns != LOOKUP_COLUMNS:
        raise ValueError(f"{source}: header {lookup.columns} != {LOOKUP_COLUMNS}")
    manifest.record_file(
        BRONZE_DIR / source, YEAR, "variable_lookup", lookup.height, lookup.columns
    )
    fields = {f.lower(): f for f in lookup["Field"].to_list()}
    undocumented = sorted(c for c in data_columns if c.lower() not in fields)
    unused = sorted(
        f for k, f in fields.items() if k not in {c.lower() for c in data_columns}
    )
    if undocumented or unused or lookup.height != len(data_columns):
        raise ValueError(
            f"{source}: lookup and data header differ (undocumented "
            f"{undocumented}, not in data {unused})"
        )
    long_names = dict(zip(lookup["Field"], lookup["LongName"], strict=True))
    drift = {
        f: (long_names.get(f), pinned)
        for f, pinned in LOOKUP_PINS.items()
        if long_names.get(f) != pinned
    }
    if drift:
        raise ValueError(f"{source}: pinned long names changed: {drift}")
    logger.info(f"{source}: documents all {lookup.height} columns; pins hold")


def _to_int(column: str) -> pl.Expr:
    """ERS's ``NULL`` -> NULL; every other cell must be a whole number."""
    return (
        pl.when(pl.col(column) == NULL_TOKEN)
        .then(None)
        .otherwise(pl.col(column))
        .cast(pl.Int64, strict=True)
        .alias(column)
    )


def _to_flag(column: str) -> pl.Expr:
    return pl.col(column).cast(pl.Int8, strict=True).alias(column)


def read_tracts(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read the national tract table; return Georgia's tracts, typed.

    Records the member, its read loss, the national row count as the bronze
    count and the non-Georgia rows as a filter. Counts keep ERS's ``NULL`` as
    NULL here; ``resolve_null_counts`` decides them.
    """
    df, source = _read_member(path, DATA_MEMBER, manifest)
    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
        raise ValueError(f"{source}: required columns missing {missing}")
    if df.width != NUM_DATA_COLUMNS:
        raise ValueError(f"{source}: {df.width} columns, expected {NUM_DATA_COLUMNS}")
    manifest.record_file(BRONZE_DIR / source, YEAR, era, df.height, df.columns)
    manifest.record_bronze(YEAR, df.height)
    check_lookup(path, df.columns, manifest)

    # The file writes every missing value as the literal NULL and has no blank
    # cells; a reader NULL would be a suppression marker this run never saw.
    reader_nulls = {c: n for c, n in df.null_count().row(0, named=True).items() if n}
    if reader_nulls:
        raise ValueError(f"{source}: unexpected empty/marker cells {reader_nulls}")

    # CensusTract is an unpadded number (10 digits for states 01-09): pad to
    # the 11-digit GEOID before reading the state and county from it.
    bad_ids = df.filter(~pl.col(TRACT_COL).str.contains(r"^\d{10,11}$"))
    if bad_ids.height:
        raise ValueError(
            f"{source}: malformed tract ids {bad_ids[TRACT_COL].head(5).to_list()}"
        )
    df = df.with_columns(pl.col(TRACT_COL).str.zfill(11).alias("tract_geoid_2010"))

    # National file: keep Georgia. State is a name; the GEOID prefix must agree.
    georgia = df.filter(pl.col(STATE_COL) == GEORGIA)
    by_prefix = df.filter(pl.col("tract_geoid_2010").str.starts_with(GEORGIA_FIPS))
    if georgia.height != by_prefix.height or georgia.height == 0:
        raise ValueError(
            f"{source}: {georgia.height} rows named Georgia but "
            f"{by_prefix.height} tract ids starting {GEORGIA_FIPS}"
        )
    if not georgia["tract_geoid_2010"].str.starts_with(GEORGIA_FIPS).all():
        raise ValueError(f"{source}: a Georgia row has a non-13 tract id")
    dropped = df.height - georgia.height
    manifest.record_filtered(YEAR, dropped, "state_not_georgia")
    others = df.filter(pl.col(STATE_COL) != GEORGIA)[STATE_COL].unique().sort()
    logger.info(
        f"{source}: kept {georgia.height:,} Georgia tracts of {df.height:,} "
        f"(dropped {dropped:,} tracts of {others.len()} other states/DC, e.g. "
        f"{others.head(3).to_list()})"
    )
    if georgia["tract_geoid_2010"].n_unique() != georgia.height:
        raise ValueError(f"{source}: a Georgia tract is listed twice")

    typed = georgia.select(
        "tract_geoid_2010",
        pl.col(COUNTY_COL).alias("county_name_source"),
        _to_flag(URBAN_COL),
        pl.col(POP_COL).cast(pl.Int64, strict=True).alias(POP_COL),
        *[_to_int(c) for c in COUNT_COLUMNS],
        *[_to_flag(c) for c in [*FLAG_COLUMNS, GQ_FLAG_COL]],
        pl.col(GQ_COUNT_COL).cast(pl.Int64, strict=True).alias(GQ_COUNT_COL),
        *[
            pl.col(f"{c}share").eq(NULL_TOKEN).alias(f"{c}_share_null")
            for c in SINGLE_DISTANCES
        ],
    )
    for col in [URBAN_COL, *FLAG_COLUMNS, GQ_FLAG_COL]:
        values = set(typed[col].unique().to_list())
        if not values <= {0, 1}:
            raise ValueError(f"{source}: {col} values {sorted(values)} outside 0/1")
    if typed[POP_COL].min() < 1:
        raise ValueError(f"{source}: a Georgia tract has Pop2010 below 1")
    return typed


# =============================================================================
# 7. NULL counts, county keys, aggregation
# =============================================================================


def _null_evidence_checks() -> dict[str, pl.Expr]:
    """Boolean row tests whose counts must all be 0 (module docstring, 3)."""
    urban = pl.col(URBAN_COL) == 1
    pairs = list(zip(SINGLE_DISTANCES, SINGLE_DISTANCES[1:], strict=False))
    checks: dict[str, pl.Expr] = {}
    # (a) ERS never flags a tract as low access where its count is NULL.
    for src, flag in THRESHOLDS.values():
        checks[f"{src}_null_with_{flag}_1"] = pl.col(src).is_null() & (
            pl.col(flag) == 1
        )
    # (b) NULL (or a published 0) at one distance means NULL farther out.
    for near, far in pairs:
        checks[f"{near}_null_but_{far}_published"] = (
            pl.col(near).is_null() & pl.col(far).is_not_null()
        )
        checks[f"{near}_zero_but_{far}_published"] = (pl.col(near) == 0) & pl.col(
            far
        ).is_not_null()
    # (c) Each combined count is the single-distance count of the tract's
    # urban/rural rule, NULL included.
    for combined, (u_col, r_col) in COMBINED_PARTS.items():
        rule = pl.when(urban).then(pl.col(u_col)).otherwise(pl.col(r_col))
        checks[f"{combined}_not_urban_rural_single"] = ~pl.col(combined).eq_missing(
            rule
        )
    # (d) The share is NULL exactly where the count is.
    for col in SINGLE_DISTANCES:
        checks[f"{col}share_null_mismatch"] = pl.col(col).is_null() != pl.col(
            f"{col}_share_null"
        )
    # Ranges, NULLs aside: whole counts from 0 to the tract population, and the
    # single distances nesting with NULL as 0.
    for col in COUNT_COLUMNS:
        checks[f"{col}_outside_0_to_pop"] = (pl.col(col) < 0) | (
            pl.col(col) > pl.col(POP_COL)
        )
    for near, far in pairs:
        checks[f"{far}_above_{near}"] = pl.col(far).fill_null(0) > pl.col(
            near
        ).fill_null(0)
    return checks


def resolve_null_counts(
    tracts: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Check that ERS's NULL counts mean "nobody beyond", then read them as 0.

    Hard-fails on any exception to the evidence (module docstring, decision
    3) and records the per-column NULL counts and checks on the manifest.
    Every count is taken in one pass over the tracts.
    """
    urban = pl.col(URBAN_COL) == 1
    checks = tracts.select(
        expr.fill_null(False).sum().alias(name)
        for name, expr in _null_evidence_checks().items()
    ).row(0, named=True)
    tallies = tracts.select(
        expr
        for col in COUNT_COLUMNS
        for expr in (
            pl.col(col).is_null().sum().alias(f"{col}|null_tracts"),
            (pl.col(col).is_null() & urban).sum().alias(f"{col}|null_urban_tracts"),
            (pl.col(col).is_null() & ~urban).sum().alias(f"{col}|null_rural_tracts"),
            (pl.col(col) == 0).sum().alias(f"{col}|published_zero_tracts"),
        )
    ).row(0, named=True)
    nulls: dict[str, dict[str, int]] = {col: {} for col in COUNT_COLUMNS}
    for key, value in tallies.items():
        col, stat = key.split("|")
        nulls[col][stat] = int(value)
    manifest.add_note(
        "null_count_evidence",
        {
            "decision": (
                "ERS's NULL tract counts are read as 0 (nobody beyond the "
                "distance) before summing; every check below must be 0."
            ),
            "checks": {k: int(v) for k, v in checks.items()},
            "null_counts_by_column": nulls,
        },
    )
    bad = {k: v for k, v in checks.items() if v}
    if bad:
        raise ValueError(f"NULL-count evidence broken on Georgia tracts: {bad}")
    total_nulls = sum(v["null_tracts"] for v in nulls.values())
    logger.info(
        f"Read {total_nulls:,} NULL tract counts as 0 across {len(COUNT_COLUMNS)} "
        "columns; every evidence check holds"
    )
    return tracts.with_columns(pl.col(c).fill_null(0) for c in COUNT_COLUMNS)


def add_county_fips(tracts: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """County FIPS from the tract GEOID, checked against ERS's county name.

    Every one of the 159 counties in the counties dimension must appear, and
    ERS's ``"<name> County"`` must equal the dimension's name for the FIPS.
    The name -> FIPS map is recorded as the ``county_fips`` categorical.
    """
    dim = pl.read_parquet(COUNTIES_DIM).select(
        "county_fips", (pl.col("county_name") + " County").alias("expected_name")
    )
    keyed = tracts.with_columns(
        pl.col("tract_geoid_2010").str.slice(0, 5).alias("county_fips")
    )
    joined = keyed.join(dim, on="county_fips", how="left")
    unknown = joined.filter(pl.col("expected_name").is_null())["county_fips"].unique()
    mismatch = (
        joined.filter(pl.col("expected_name") != pl.col("county_name_source"))
        .select("county_fips", "county_name_source")
        .unique()
    )
    missing = dim.join(
        keyed.select("county_fips").unique(), on="county_fips", how="anti"
    )
    if (
        unknown.len()
        or mismatch.height
        or missing.height
        or dim.height != NUM_GEORGIA_COUNTIES
    ):
        raise ValueError(
            f"County keys: FIPS not in the dimension {unknown.to_list()}; name "
            f"mismatches {mismatch.rows()}; "
            f"counties with no tract {missing['county_fips'].to_list()}"
        )
    name_to_fips = dict(
        joined.select("county_name_source", "county_fips").unique().iter_rows()
    )
    manifest.record_categorical(
        column="county_fips",
        map_dict=name_to_fips,
        bronze_series=joined["county_name_source"],
        gold_series=joined["county_fips"],
    )
    logger.info(f"Keyed {joined.height:,} tracts to {len(name_to_fips)} counties")
    return joined.drop("expected_name")


def aggregate(tracts: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Sum tracts to county and state rows, one per threshold (long format).

    Counts and populations are summed (never tract shares averaged); the key
    metric is the summed count over the summed population.
    """
    sums = [pl.col(c).sum() for c in [*COUNT_COLUMNS, POP_COL]]
    county = (
        tracts.group_by("county_fips")
        .agg(sums)
        .with_columns(pl.lit("county").alias("detail_level"))
    )
    state = tracts.select(sums).with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )
    wide = pl.concat([county, state], how="diagonal")
    long = wide.unpivot(
        on=COUNT_COLUMNS,
        index=["county_fips", "detail_level", POP_COL],
        variable_name="source_column",
        value_name=NUMERATOR,
    ).with_columns(
        pl.col("source_column")
        .replace_strict(SOURCE_TO_THRESHOLD)
        .alias("distance_threshold")
    )
    manifest.record_categorical(
        column="distance_threshold",
        map_dict=SOURCE_TO_THRESHOLD,
        bronze_series=long["source_column"],
        gold_series=long["distance_threshold"],
    )
    manifest.add_note(
        "tract_aggregation",
        {
            "georgia_tracts": tracts.height,
            "county_rows_per_threshold": county.height,
            "state_rows_per_threshold": state.height,
            "thresholds": len(THRESHOLD_VALUES),
            "gold_rows": long.height,
            "note": (
                "Each county row sums its 2010 tracts (county FIPS = tract "
                "GEOID prefix); the state row sums all Georgia tracts. "
                "Tract shares are never averaged."
            ),
        },
    )
    return long.select(
        pl.lit(YEAR, dtype=pl.Int32).alias("year"),
        "county_fips",
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        "distance_threshold",
        pl.col(NUMERATOR),
        pl.col(POP_COL).alias(DENOMINATOR),
        (pl.col(NUMERATOR) / pl.col(POP_COL)).alias(KEY_METRIC),
        "detail_level",
    )


def build_gold(tracts: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Aggregate, harmonize, guard, dedup and null the state row's geography."""
    combined = pl.concat(
        harmonize_columns([aggregate(tracts, manifest)], STANDARD_COLUMNS, TARGET_TYPES)
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (the group-by builds each place and
    # threshold once); were a key ever repeated, keep the larger population.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=DENOMINATOR)
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


# =============================================================================
# 8. Documented figures and coverage
# =============================================================================


def check_documented_figures(
    gold: pl.DataFrame, tracts: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Stop if the figures the contract prose quotes no longer hold.

    ``tracts`` (Georgia's typed tracts) gives the group-quarters figures.
    """
    state = gold.filter(pl.col("detail_level") == "state")
    state_pct = {
        r["distance_threshold"]: round(100 * r[KEY_METRIC], 1)
        for r in state.iter_rows(named=True)
    }
    state_counts = dict(zip(state["distance_threshold"], state[NUMERATOR], strict=True))
    main_county = gold.filter(
        (pl.col("detail_level") == "county")
        & (pl.col("distance_threshold") == MAIN_THRESHOLD)
    )
    top = main_county.sort(KEY_METRIC, descending=True).row(0, named=True)
    zero_counties = main_county.filter(pl.col(NUMERATOR) == 0).height
    gq_total = int(tracts[GQ_COUNT_COL].sum())
    gq_tracts = tracts.filter(pl.col(GQ_FLAG_COL) == 1).height
    found = {
        "state_pct": {k: state_pct[k] for k in DOCUMENTED_STATE_PCT},
        "main_state_count": state_counts[MAIN_THRESHOLD],
        "state_count_20_miles": state_counts["all_tracts_20_miles"],
        "state_population": int(state[DENOMINATOR][0]),
        "top_county_main": {
            "county_fips": top["county_fips"],
            "pct": round(100 * top[KEY_METRIC], 1),
        },
        "counties_with_zero_low_access_main": zero_counties,
        "group_quarters_residents": gq_total,
        "group_quarters_flag_tracts": gq_tracts,
    }
    expected = {
        "state_pct": DOCUMENTED_STATE_PCT,
        "main_state_count": DOCUMENTED_MAIN_STATE_COUNT,
        "state_count_20_miles": DOCUMENTED_20_MILE_STATE_COUNT,
        "state_population": GEORGIA_POPULATION_2010,
        "top_county_main": EXTREME_COUNTY,
        "counties_with_zero_low_access_main": DOCUMENTED_MAIN_ZERO_COUNTIES,
        "group_quarters_residents": DOCUMENTED_GROUP_QUARTERS,
        "group_quarters_flag_tracts": DOCUMENTED_GQ_TRACTS,
    }
    manifest.add_note("documented_figures", found)
    stale = {k: (found[k], v) for k, v in expected.items() if found[k] != v}
    if stale:
        raise ValueError(f"Documented figures are stale (found, pinned): {stale}")
    logger.info(
        f"Georgia, {MAIN_THRESHOLD}: {found['main_state_count']:,} of "
        f"{found['state_population']:,} residents ({state_pct[MAIN_THRESHOLD]}%)"
    )


def note_county_ranges(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-threshold county ranges, for the review."""
    county = gold.filter(pl.col("detail_level") == "county")
    ranges = (
        county.group_by("distance_threshold")
        .agg(
            pl.col(KEY_METRIC).min().round(4).alias("min_pct"),
            pl.col(KEY_METRIC).median().round(4).alias("median_pct"),
            pl.col(KEY_METRIC).max().round(4).alias("max_pct"),
            (pl.col(NUMERATOR) == 0).sum().alias("counties_with_zero"),
        )
        .sort("distance_threshold")
    )
    manifest.add_note(
        "county_ranges_by_threshold",
        {r.pop("distance_threshold"): r for r in ranges.to_dicts()},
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
            "How many Georgians lived far from a supermarket, supercenter or "
            "large grocery store, for Georgia and each of its 159 counties, "
            "from the U.S. Department of Agriculture Economic Research "
            "Service's 2019 Large Retailer Access Map (formerly the Food "
            "Access Research Atlas): the residents (2010 Census) living more "
            "than a set straight-line distance from the nearest such store on "
            "ERS's 2019 store list, and their share of the population. USDA's "
            "main definition counts people more than 1 mile from a store in "
            "urban census tracts and more than 10 miles in rural tracts; two "
            "other urban/rural thresholds and four single distances (half a "
            "mile to 20 miles) are also served. County and state figures are "
            "our sums of ERS's 2010 census-tract counts."
        ),
        title="Low Access to Supermarkets (USDA 2019 Map)",
        summary=(
            "Share of residents living far from a supermarket or large grocery "
            "store, by county: USDA's 2019 store list and 2010 Census population."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Department of Agriculture, Economic Research Service: Food "
            "Access Research Atlas, 2019 Large Retailer Access Map (LRAM) data "
            "download (released April 2021; 2010 census tracts, 2010 Census "
            "population, 2019 store list), retrieved 2026-10-24. Citation: "
            "Rhone, Alana, et al., Food Access Research Atlas."
        ),
        source_url=FARA_PAGE,
        update_frequency="irregular",
        year_range=(YEAR, YEAR),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        non_additive=NON_ADDITIVE,
        year_meaning=YEAR_MEANING,
        # ERS suppresses nothing, but its tract counts are whole-number
        # estimates: a 0 can be less than one person rounded down (module
        # docstring, decision 3).
        suppressed_to_null=False,
        zero_is_real=False,
        search_aliases={
            "en": [
                "supermarket access",
                "distance to supermarket",
                "far from groceries",
                "large grocery stores",
                "supercenters",
                "food access atlas",
                "healthy food access",
                "grocery store access",
            ],
            "es": [
                "acceso a supermercados",
                "distancia al supermercado",
                "lejos del supermercado",
                "supermercados grandes",
                "supercentros",
                "atlas de acceso alimentario",
                "acceso a alimentos saludables",
                "acceso a comestibles",
            ],
        },
    )


# =============================================================================
# 10. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    zip_path = check_bronze_files()
    check_zip_members(zip_path)
    tracts = read_tracts(zip_path, manifest)
    tracts = add_county_fips(resolve_null_counts(tracts, manifest), manifest)
    manifest.add_note(
        "source_columns_not_served",
        "Subgroup counts and shares (la{lowi,kids,seniors,white,black,asian,"
        "nhopi,aian,omultir,hisp}*, LALOWI*), housing-unit counts (lahunv*, "
        "lasnap*, OHU2010), every *share column (recomputed from counts), the "
        "tract flags (LILATracts_*, LA*, LATracts*, HUNVFlag, LowIncomeTracts), "
        "tract context (PovertyRate, MedianFamilyIncome, GroupQuartersFlag, "
        "NUMGQTRS, PCTGQTRS) and the Tract* subgroup totals.",
    )

    combined = build_gold(tracts, manifest)
    # No §4b mask: every count is a whole number from 0 to its tract's
    # population (resolve_null_counts stops the run otherwise).
    check_documented_figures(combined, tracts, manifest)
    note_county_ranges(combined, manifest)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "distance_threshold"])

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
