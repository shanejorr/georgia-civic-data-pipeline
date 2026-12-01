"""Transform HRSA's shortage area designations into hpsa_designations.

How much of each Georgia county is a Health Professional Shortage Area
(HPSA), for primary care, dental and mental health, each year from 2000: the
share of the county's residents (2020 Census) living in a geographic HPSA,
the county's coverage status (whole county; whole county for low-income
residents only; part of the county; facilities only; none), the number of
designations of each kind, and, for the latest year only, HRSA's shortage
score. HPSAs decide where National Health Service Corps clinicians, loan
repayment and Medicare bonus payments go.

Bronze (this topic's ``topic-status.yaml`` ``bronze:`` field, its own
directory first):

- ``data/bronze/health/hrsa/hpsa_designations/``: HRSA's national detail
  files ``BCD_HPSA_FCT_DET_{PC,DH,MH}.csv`` (one row per designation
  component, current and withdrawn designations, built 2026-10-23) and the
  data dictionary ``HPSA_DATAMART_METADATA.XLSX`` (not read). Structure doc +
  catalog entry C1 of ``docs/health-data-sources.md``.
- ``data/bronze/census/reference/relationship_2010_2020/``: the Census
  Bureau's 2010-to-2020 tract and block relationship files (pipe-delimited).
- ``data/bronze/census/reference/blocks/``: the 2020 Census P.L. 94-171
  block populations (``dec_pl_2020_blocks_{county}.json``) and the TIGER
  block layer's interior points and areas (``tl_2020_13_tabblock20.zip``,
  no geometry read); the Block Assignment File is not read.
- ``data/bronze/census/reference/county_subdivisions/``: the 2020 TIGER
  county subdivisions (census county divisions) and their published 2020
  populations, to place each 2020 block in a subdivision.

Shared logic (years and as-of dates, 2020 population atoms, tract vintage per
designation, the union of covered residents, county subdivisions, coverage
status, shared prose) is in ``src/etl/health/hrsa/_shortage.py``, which
``mua_designations`` reuses.

Measure-family verdict (§2a; structure doc's Measure-Family Assessment,
SINGLE TOPIC, one family across three disciplines): one event, an area,
population group or facility being designated a shortage area. The share of
residents in a geographic HPSA is the key metric; its two counts are
components of it (criterion 2, though not tagged: see the key metric); the
coverage status, the designation counts by kind and the score describe the
same designations (criterion 4). Layout decided by Shane, 2026-10-27
(``src/etl/health/CLAUDE.md``, "Shortage areas"; docs C1).

Key metric (§4c): ``pct_population_in_geographic_hpsa`` (``proportion``) =
``num_population_in_geographic_hpsa`` / ``num_population``, our calculation.
Neither count is a ``metric_component``: HRSA designates whole counties and
tracts, so residents are not independent events and a count-weighted
binomial test would give ranges far too narrow (the LILA tracts and YPLL
reasoning). ``pooled_rates`` declares the share = numerator / denominator so
counties pool correctly. A designation count is never the headline (Shane:
counts mostly measure facilities).

Design decisions (judgment items; the run report lists them):

1. **One row per year x county x discipline, county rows only** (159
   counties x 3 disciplines x 27 years = 12,879 rows); ``tract_geoid`` NULL,
   no state row (pool with ``pooled_rates``). Every county has a row every
   year; zeros are real.
2. **Year and as-of date.** Year Y (2000-2025) is the designations in
   effect on December 31 of Y; the latest year, 2026, is the file's build
   date (HRSA's ``Data Warehouse Record Create Date``, 2026-10-23, one value
   in all three files), i.e. HRSA's current list. In effect on D: designated
   on or before D and not withdrawn on or before D. ``Proposed For
   Withdrawal`` is still designated. The run checks that the dates reproduce
   HRSA's current status on the build date exactly
   (``_shortage.check_status_matches_dates``). Year-end was chosen because it
   is the last state of each year and makes the latest year the current
   list; ``year_meaning`` says so.
3. **Designation kinds** (``KIND_MAP``, HRSA's national vocabulary):
   geographic = Geographic HPSA and High Needs Geographic HPSA (the whole
   population of an area); population = HPSA Population (a group in an area:
   in Georgia, low-income residents, a few of them low-income migrant or
   seasonal farmworkers or homeless people; any other population type
   stops the run); facility = health centers, rural health clinics,
   correctional facilities, state mental hospitals, tribal and other
   facilities. Component types map to county / tract / county subdivision /
   facility (``COMPONENT_MAP``); a geographic or population designation with a
   facility component, or the reverse, stops the run.
4. **The share counts geographic designations only.** A whole-county
   geographic designation makes the share 1. Tract and county-subdivision
   designations are weighted by 2020 Census population, each resident once
   (the union of covered 2020 block pieces per county, discipline and year,
   ``_shortage.union_population``), in the county of the 2020 block. HRSA's
   designation population is never used (not split by county). Population and
   facility designations show only in the status and the counts.
5. **Tract vintage per designation** (``_shortage.designation_tract_vintage``):
   a designation with any 2010-only tract code is read entirely as 2010 tracts
   (through the block relationship file); one with a 2020-only code as 2020
   tracts. Every Georgia tract code of a designation in effect since 2000 is
   a 2010 or a 2020 tract (none in neither: withdrawn designations list 2010
   tracts too, so HRSA appears to have re-coded older ones; not stated).
   Three primary care designations in effect since 2000 have only codes
   valid in both vintages (``1139991323``, 1982 to 2017-06-26; and, once
   their stray components are dropped, decision 12, the low-income
   ``113999133J`` and ``1139991375``, both ended 2011-11-03); they ended
   before 2020, so they are read as 2010 tracts (one still in effect would
   stop the run).
   Pinned (``VINTAGE_PINS``): among designations in effect on
   the build date, those on 2010 tracts are exactly the tract designations
   proposed for withdrawal (primary care 9 designations with 194 tract
   components, dental 4 with 96, mental health 1 with 48), and the only tract
   designations on 2020 tracts (primary care and dental, low-income Richmond
   and Columbia, designated 2020-12-15) are designated. So every partial
   share in the latest year (primary care: Chatham, Effingham, Fulton; mental
   health: Fulton) rests on designations HRSA proposes to withdraw.
6. **County subdivisions are weighted like tracts**
   (``_shortage.read_block_county_subdivisions``): each 2020 block counts in
   the 2020 census county division containing its TIGER interior point
   (exact, since blocks nest in subdivisions; the run checks every
   division's land, water and published 2020 population). HRSA's 10-digit
   subdivision codes are valid in both 2010 and 2020 (Georgia's 586 division
   codes did not change), so they are read as 2020 divisions. All 14 Georgia
   subdivision components in the files are weighted (a code that is not a
   2020 division stops the run). One geographic subdivision designation is
   in effect on an as-of date: primary care Woodbine (``1139991320``, Camden
   County, 1982 to 2001-07-25), 8,252 residents, the whole Woodbine
   division (pinned: ``CSD_CROSS_CHECK``), which sets Camden's 2000 primary
   care share. Low-income subdivision designations (Pembroke, Central
   Marietta) affect only the status.
7. **Coverage status** (``coverage_status``, outside the grain): the widest
   designation in the county, in this order: ``whole_county`` (a geographic
   designation of the whole county, or geographic tract designations naming
   every resident, ``_shortage.fully_covered_by_parts``: no row since the
   stray components are dropped, decision 12), ``whole_county_low_income`` (a
   low-income population designation of the whole county),
   ``part_of_county`` (a geographic or low-income designation of some tracts
   or subdivisions: the share is 0 where only low-income ones apply),
   ``facilities_only``, ``none``. Reproduces Shane's primary care counts
   46 / 91 / 7 / 3 / 12 for the latest year (pinned).
8. **Designation counts by kind** (``num_*_designations``): designations in
   effect with any component in the county; a designation spanning two
   counties counts in each, so they are ``non_additive`` across counties.
9. **Score for the latest year only.** HRSA's file holds each designation's
   current score only. ``max_hpsa_score`` is the highest score among the
   designations behind the status (the whole-county geographic ones for
   ``whole_county``, the whole-county low-income ones for
   ``whole_county_low_income``, the tract and subdivision ones for
   ``part_of_county``), latest year only; NULL for earlier years,
   ``facilities_only`` and ``none``.
10. **Undated withdrawals are dropped.** 21 withdrawn Georgia designations
    have no withdrawal date (primary care 8, dental 6, mental health 7, all
    facility designations: health centers and rural health clinics), so their
    years cannot be placed; they are recorded as filtered and pinned (a
    geographic or population one would stop the run).
11. **Georgia filter on the component's county FIPS**, not the primary state
    (docs C1): an Alabama-primary geographic designation covers Clay County
    (2006-2011) and counts there; Georgia-primary components in other states
    are dropped. Recorded as filtered.
12. **Stray components dropped (decided by Shane, 2026-10-28; reversible).**
    Three withdrawn urban tract designations also list every 2010 tract of a
    distant rural county, which reads as an HRSA data-migration error:
    dental ``6139991312`` West Atlanta (1994-2007, 27 Fulton tracts) lists
    Hart County's 5 tracts; primary care ``113999133J`` Low Income - Stone
    Mountain/Clarkson (2001-2011, DeKalb tract 221) lists Turner County's 2;
    primary care ``1139991375`` Low Income - Central Muscogee (1995-2011, 13
    Muscogee tracts) lists Dodge County's 6. Each stray county is complete
    (every 2010 tract), not adjacent to the designation's county (93, 202
    and 126 km of other counties between them) and, for Hart, marked
    ``Rural`` beside ``Non-Rural`` Fulton tracts; Turner and Dodge carry
    their own whole-county low-income designations from two weeks and two
    and a half months earlier. The 13 components are pinned by designation
    and tract (``STRAY_COMPONENTS``; a re-pull that changes them stops the
    run), recorded as filtered and named in ``limitations``. Effect: Hart
    dental 2000-2006 is ``none`` with share 0 (it was ``whole_county``, 1),
    and Turner (2001-2010) and Dodge (2000-2010) primary care count one
    population designation, not two. Any other designation in effect since
    2000 whose tracts or subdivisions span two counties stops the run unless
    pinned (``MULTI_COUNTY_PART_DESIGNATIONS``: only the adjacent Richmond /
    Columbia pair).

Reading: the HRSA CSVs with ``read_bronze_file(infer_schema_length=0,
return_loss=True)`` (all strings; header pinned exactly, read loss stops the
run); the relationship files and block populations through ``_shortage``
(pipe-delimited files read by polars with ``separator="|"``, every column a
string; ``read_bronze_file`` has no separator option). The block
relationship member is read from the zip in memory, only the 11 columns used.
The county subdivision polygons and the block layer's interior points are
read with pyogrio (no block geometry). Peak memory about 0.75 GB. Scores,
dates and areas are cast strictly on
purpose: HRSA and the Census Bureau mark no suppression, so a value that does
not parse is a source change and stops the run.

Dedup tie-break: a documented no-op. Each county, discipline and year is
built once from the full grid (the collision guard and the grain-uniqueness
check confirm); ``sort_col="num_population"`` would keep the larger
population if a key ever repeated.

§4b masks: none. Every share is built from whole-number populations and lies
in [0, 1]; scores are whole numbers within HRSA's ranges (checked).

Quality checks authored (§15b): the share as covered / population, never
NULL (every subdivision is weighted); whole-county status means share 1;
each status's implied counts; a positive share needs a geographic
designation; covered within population; one population per county, summing
to the 2020 Census count every year and discipline; a complete grid (159
counties x 3 disciplines x every year 2000-2026); the score only in the
latest year and exactly where the status names a scored designation;
``tract_geoid`` always NULL; counts never NULL; no year before 2000.

Usage:
    uv run python -m src.etl.health.hrsa.hpsa_designations.transform
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from pathlib import Path

import polars as pl

from src.etl.health.hrsa import _shortage
from src.etl.health.hrsa.download import CITATION, DOWNLOAD_PAGE, HPSA_FILES
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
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

TOPIC = "hpsa_designations"
BRONZE_DIR = Path("data/bronze/health/hrsa/hpsa_designations")
GOLD_DIR = Path("data/gold/health/hpsa_designations")

FIRST_YEAR = _shortage.FIRST_YEAR  # 2000, the health domain floor
BUILD_DATE = date(2026, 10, 23)  # HRSA's file build date (pinned; checked)
LATEST_YEAR = BUILD_DATE.year
NUM_YEARS = LATEST_YEAR - FIRST_YEAR + 1
NUM_COUNTIES = _shortage.NUM_GEORGIA_COUNTIES
GEORGIA_POPULATION = _shortage.GEORGIA_POPULATION_2020
GEORGIA_PREFIX = _shortage.GEORGIA_STATE_FIPS

# Gold discipline -> its file. Order is the contract enum order: primary care
# first (MCP recommended_query uses enum order).
DISCIPLINE_FILES: dict[str, str] = {
    "primary_care": "BCD_HPSA_FCT_DET_PC.csv",
    "dental": "BCD_HPSA_FCT_DET_DH.csv",
    "mental_health": "BCD_HPSA_FCT_DET_MH.csv",
}
DISCIPLINES = list(DISCIPLINE_FILES)
DICTIONARY_FILE = "HPSA_DATAMART_METADATA.XLSX"
DOC_FILES = frozenset({"_provenance.md", "bronze-data-structure.md"})

# =============================================================================
# 2. Source columns (header pinned exactly)
# =============================================================================

COL_ID = "HPSA ID"
COL_TYPE = "Designation Type"
COL_DISCIPLINE = "HPSA Discipline Class"
COL_SCORE = "HPSA Score"
COL_PRIMARY_STATE = "Primary State Abbreviation"
COL_STATUS = "HPSA Status"
COL_START = "HPSA Designation Date"
COL_END = "Withdrawn Date"
COL_GEO_ID = "HPSA Geography Identification Number"
COL_POP_TYPE = "HPSA Population Type"
COL_COMPONENT = "HPSA Component Type Description"
COL_COUNTY = "State and County Federal Information Processing Standard Code"
COL_BUILD = "Data Warehouse Record Create Date"
DATE_FORMAT = "%m/%d/%Y"
MCTA = "PC MCTA Score"  # primary care file only, after HPSA Score

# The served DH / MH header (65 columns, the trailing empty one included);
# the PC file adds MCTA after HPSA Score.
HEADER = [
    "HPSA Name", COL_ID, COL_TYPE, COL_DISCIPLINE, COL_SCORE, COL_PRIMARY_STATE,
    COL_STATUS, COL_START, "HPSA Designation Last Update Date",
    "Metropolitan Indicator", COL_GEO_ID, "HPSA Degree of Shortage", COL_END,
    "HPSA FTE", "HPSA Designation Population",
    "% of Population Below 100% Poverty", "HPSA Formal Ratio", COL_POP_TYPE,
    "Rural Status", "Longitude", "Latitude",
    "BHCMIS Organization Identification Number", "Break in Designation",
    "Common County Name", "Common Postal Code", "Common Region Name",
    "Common State Abbreviation", "Common State County FIPS Code",
    "Common State FIPS Code", "Common State Name", "County Equivalent Name",
    "County or County Equivalent Federal Information Processing Standard Code",
    "Discipline Class Number", "HPSA Address", "HPSA City",
    "HPSA Component Name", "HPSA Component Source Identification Number",
    "HPSA Component State Abbreviation", "HPSA Component Type Code",
    COL_COMPONENT, "HPSA Designation Population Type Description",
    "HPSA Estimated Served Population", "HPSA Estimated Underserved Population",
    "HPSA Metropolitan Indicator Code", "HPSA Population Type Code",
    "HPSA Postal Code", "HPSA Provider Ratio Goal",
    "HPSA Resident Civilian Population", "HPSA Shortage", "HPSA Status Code",
    "HPSA Type Code", "HPSA Withdrawn Date String", "Primary State FIPS Code",
    "Primary State Name", "Provider Type", "Rural Status Code",
    "State Abbreviation", COL_COUNTY, "State FIPS Code", "State Name",
    "U.S. - Mexico Border 100 Kilometer Indicator",
    "U.S. - Mexico Border County Indicator", COL_BUILD,
    "Data Warehouse Record Create Date Text", "",
]  # fmt: skip
USED_COLUMNS = [
    COL_ID, COL_TYPE, COL_DISCIPLINE, COL_SCORE, COL_PRIMARY_STATE, COL_STATUS,
    COL_START, COL_END, COL_GEO_ID, COL_POP_TYPE, COL_COMPONENT, COL_COUNTY,
    COL_BUILD,
]  # fmt: skip

# =============================================================================
# 3. Categorical maps (HRSA's national vocabulary in the three files)
# =============================================================================

DISCIPLINE_MAP = {
    "Primary Care": "primary_care",
    "Dental Health": "dental",
    "Mental Health": "mental_health",
}
GEOGRAPHIC, POPULATION, FACILITY = "geographic", "population", "facility"
KIND_MAP = {
    "Geographic HPSA": GEOGRAPHIC,
    "High Needs Geographic HPSA": GEOGRAPHIC,
    "HPSA Population": POPULATION,
    "Federally Qualified Health Center": FACILITY,
    "Federally Qualified Health Center Look A Like": FACILITY,
    "Rural Health Clinic": FACILITY,
    "Correctional Facility": FACILITY,
    "State Mental Hospital": FACILITY,
    "Indian Health Service, Tribal Health, and Urban Indian Health Organizations": (
        FACILITY
    ),
    "Other Facility": FACILITY,
}
COUNTY, TRACT, CSD = "county", "tract", "county_subdivision"
COMPONENT_MAP = {
    "Single County": COUNTY,
    "Census Tract": TRACT,
    "County Subdivision": CSD,
    "Unknown": FACILITY,  # facility designations: geography "POINT"
}
GEO_ID_LENGTH = {COUNTY: 5, TRACT: 11, CSD: 10}
FACILITY_GEO_ID = "POINT"
ACTIVE_STATUSES = {"Designated", "Proposed For Withdrawal"}
PROPOSED_FOR_WITHDRAWAL = "Proposed For Withdrawal"
WITHDRAWN = "Withdrawn"
# Population designations in Georgia since 2000 are all for low-income people
# (the status says "low-income residents only"); another type stops the run.
LOW_INCOME_PREFIX = "Low Income"

LOW_INCOME_TIER = "whole_county_low_income"
STATUS_VALUES = _shortage.coverage_statuses(LOW_INCOME_TIER)

# =============================================================================
# 4. Gold schema
# =============================================================================

KEY_METRIC = "pct_population_in_geographic_hpsa"
NUMERATOR = "num_population_in_geographic_hpsa"
DENOMINATOR = "num_population"
COUNT_COLUMNS = {
    GEOGRAPHIC: "num_geographic_designations",
    POPULATION: "num_population_designations",
    FACILITY: "num_facility_designations",
}
SCORE = "max_hpsa_score"
SCORE_MAX = 26  # dental's maximum (primary care and mental health: 25)
METRIC_COLUMNS = [NUMERATOR, DENOMINATOR, KEY_METRIC, *COUNT_COLUMNS.values(), SCORE]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "discipline",
    "coverage_status",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "discipline": pl.Utf8,
    "coverage_status": pl.Utf8,
    NUMERATOR: pl.Int64,
    DENOMINATOR: pl.Int64,
    KEY_METRIC: pl.Float64,
    **{c: pl.Int64 for c in COUNT_COLUMNS.values()},
    SCORE: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "discipline"]
DEDUP_KEYS = {"county": ["year", "county_fips", "discipline"]}
SHARE_TOLERANCE = 1e-9

# =============================================================================
# 5. Pins (figures the prose quotes; a re-pull that changes them stops the run)
# =============================================================================

# Withdrawn Georgia designations with no withdrawal date, by discipline (all
# facility designations).
UNDATED_WITHDRAWALS = {"primary_care": 8, "dental": 6, "mental_health": 7}
# In effect on the build date: (designations on 2010 tracts, their tract
# components, 2010-only codes among them, all tract components in effect,
# designations on 2020 tracts). The 2010 ones are exactly the tract
# designations proposed for withdrawal (checked separately).
VINTAGE_PINS = {
    "primary_care": (9, 194, 56, 256, 1),
    "dental": (4, 96, 20, 158, 1),
    "mental_health": (1, 48, 12, 48, 0),
}
# A designation's covered 2020 residents, cross-checked against the 2010-2020
# relationship structure doc (PC 1137264384, DeKalb, read as 2010 tracts:
# 76,793, which counts 1.0 resident in a Gwinnett 2020 block; within DeKalb,
# the rule here, 76,792): (id, all its tracts' atoms, within its county).
CROSS_CHECK_DESIGNATION = ("1137264384", 76_793, 76_792)
# The one geographic subdivision designation in effect since 2000 (PC
# Woodbine, Camden County, Woodbine CCD 1303993408): its covered residents
# equal the CCD's published 2020 count.
CSD_CROSS_CHECK = ("1139991320", 8_252)
# Georgia subdivision components in the three files (all weighted), and the
# geographic subdivision designations in effect on an as-of date.
NUM_SUBDIVISION_COMPONENTS = 14
SUBDIVISION_GEOGRAPHIC_IN_EFFECT = {"1139991320"}
# HRSA data-migration error (decision 12; Shane, 2026-10-28): a distant rural
# county's complete 2010 tract list attached to an urban tract designation.
# designation -> (discipline, stray county, its tracts listed). Dropped.
STRAY_COMPONENTS: dict[str, tuple[str, str, frozenset[str]]] = {
    # Dental, West Atlanta (Fulton), 1994-08-03 to 2007-01-22: all of Hart.
    "6139991312": (
        "dental",
        "13147",
        frozenset(f"13147960{i}00" for i in range(1, 6)),
    ),
    # PC, Low Income - Stone Mountain/Clarkson (DeKalb), 2001-05-16 to
    # 2011-11-03: both of Turner's tracts.
    "113999133J": ("primary_care", "13287", frozenset({"13287970200", "13287970300"})),
    # PC, Low Income - Central Muscogee (Muscogee), 1995-03-14 to 2011-11-03:
    # all of Dodge.
    "1139991375": (
        "primary_care",
        "13091",
        frozenset(f"13091960{i}00" for i in range(1, 7)),
    ),
}
# Designations in effect since 2000 whose tract or subdivision components
# span two counties, after the drop: the adjacent Richmond / Columbia pair
# (primary care and dental, designated 2020-12-15). Another stops the run.
MULTI_COUNTY_PART_DESIGNATIONS = {"1137971744", "6133638665"}
# Latest-year status counts (whole, low-income, part, facilities, none).
DOCUMENTED_STATUS = {
    "primary_care": (46, 91, 7, 3, 12),
    "dental": (34, 85, 5, 8, 27),
    "mental_health": (110, 43, 1, 2, 3),
}
# Latest-year partial shares, rounded to 4 places: (discipline, county).
DOCUMENTED_PARTIAL = {
    ("primary_care", "13051"): 0.2701,  # Chatham
    ("primary_care", "13103"): 0.3731,  # Effingham
    ("primary_care", "13121"): 0.0949,  # Fulton
    ("mental_health", "13121"): 0.1783,  # Fulton
}
# Georgia's pooled latest-year share (percent, 2 places).
DOCUMENTED_GEORGIA = {"primary_care": 7.94, "dental": 4.18, "mental_health": 41.34}

# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================

_SCORED = "('whole_county', 'whole_county_low_income', 'part_of_county')"
_GEO, _POP, _FAC = (COUNT_COLUMNS[k] for k in (GEOGRAPHIC, POPULATION, FACILITY))

QUALITY_CHECKS = [
    {
        "name": "key_metric_is_covered_over_population",
        "description": (
            f"{KEY_METRIC} equals {NUMERATOR} / {DENOMINATOR} (within "
            f"{SHARE_TOLERANCE}), our calculation; {DENOMINATOR} is always "
            "above 0."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {DENOMINATOR} IS NULL OR"
            f" {DENOMINATOR} <= 0 OR (({KEY_METRIC} IS NULL) <> ({NUMERATOR} IS"
            f" NULL)) OR ABS({KEY_METRIC} - {NUMERATOR}::DOUBLE / {DENOMINATOR})"
            f" > {SHARE_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "share_never_null",
        "description": (
            f"{KEY_METRIC} and {NUMERATOR} are never NULL: every geographic "
            "designation's area is weighted, county subdivisions included "
            "(each 2020 block placed in its 2020 census county division)."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL OR"
            f" {NUMERATOR} IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "whole_county_status_is_share_one",
        "description": (
            "coverage_status whole_county means a geographic designation of the "
            f"whole county: {KEY_METRIC} is exactly 1, {NUMERATOR} equals "
            f"{DENOMINATOR}, and {_GEO} is at least 1."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE coverage_status = 'whole_county'"
            f" AND ({KEY_METRIC} IS DISTINCT FROM 1.0 OR {NUMERATOR} IS DISTINCT"
            f" FROM {DENOMINATOR} OR {_GEO} < 1)"
        ),
        "mustBe": 0,
    },
    {
        "name": "status_matches_designation_counts",
        "description": (
            f"none: no designation and a share of 0; facilities_only: {_FAC} at "
            f"least 1, {_GEO} and {_POP} 0, share 0; "
            f"whole_county_low_income: {_POP} at least 1; part_of_county: {_GEO} "
            f"or {_POP} at least 1 and a share below 1."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            f" (coverage_status = 'none' AND ({_GEO} + {_POP} + {_FAC} <> 0 OR"
            f" {KEY_METRIC} <> 0))"
            f" OR (coverage_status = 'facilities_only' AND ({_FAC} < 1 OR {_GEO}"
            f" + {_POP} <> 0 OR {KEY_METRIC} <> 0))"
            f" OR (coverage_status = 'whole_county_low_income' AND {_POP} < 1)"
            f" OR (coverage_status = 'part_of_county' AND ({_GEO} + {_POP} < 1"
            f" OR {KEY_METRIC} >= 1))"
        ),
        "mustBe": 0,
    },
    {
        "name": "positive_share_needs_geographic_designation",
        "description": (
            f"A {KEY_METRIC} above 0 needs at least one geographic designation "
            f"in effect in the county ({_GEO} >= 1): population and facility "
            "designations never count toward the share."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} > 0 AND {_GEO} < 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "covered_within_population",
        "description": (
            f"{NUMERATOR} is between 0 and the county's {DENOMINATOR}: each "
            "resident counts once."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {NUMERATOR} < 0 OR"
            f" {NUMERATOR} > {DENOMINATOR}"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_population_per_county",
        "description": (
            f"{DENOMINATOR} (2020 Census) is the same on every row of a county, "
            "and the 159 counties add up to Georgia's 2020 Census count, "
            f"{GEORGIA_POPULATION:,}, in every year and discipline."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT county_fips FROM {object}"
            f" GROUP BY county_fips HAVING MIN({DENOMINATOR}) <>"
            f" MAX({DENOMINATOR}))) + (SELECT COUNT(*) FROM (SELECT year,"
            f" discipline FROM {{object}} GROUP BY year, discipline HAVING"
            f" SUM({DENOMINATOR}) <> {GEORGIA_POPULATION}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "complete_grid",
        "description": (
            f"Every year {FIRST_YEAR}-{LATEST_YEAR} has {NUM_COUNTIES} county "
            f"rows for each of the {len(DISCIPLINES)} disciplines, and nothing "
            "else: a county with no designation has a row with zeros."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT year, discipline FROM {object}"
            " GROUP BY year, discipline HAVING COUNT(DISTINCT county_fips) <>"
            f" {NUM_COUNTIES} OR COUNT(*) <> {NUM_COUNTIES})) + ABS((SELECT"
            " COUNT(DISTINCT year) FROM {object}) -"
            f" {NUM_YEARS}) + ABS((SELECT COUNT(DISTINCT discipline) FROM"
            f" {{object}}) - {len(DISCIPLINES)}) + (SELECT COUNT(*) FROM"
            f" {{object}} WHERE year < {FIRST_YEAR} OR year > {LATEST_YEAR}"
            " OR county_fips IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "score_latest_year_only",
        "description": (
            f"{SCORE} is NULL before {LATEST_YEAR} (HRSA's file holds only "
            f"current scores) and, in {LATEST_YEAR}, set exactly where the "
            "coverage status names a scored designation (whole_county, "
            "whole_county_low_income, part_of_county)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE (year < {LATEST_YEAR} AND"
            f" {SCORE} IS NOT NULL) OR (year = {LATEST_YEAR} AND (({SCORE} IS"
            f" NOT NULL) <> (coverage_status IN {_SCORED})))"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": "County rows only: tract_geoid is never set.",
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "counts_never_null",
        "description": (
            f"{DENOMINATOR} and the three designation counts are never NULL "
            "(0 where the county has none)."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {DENOMINATOR} IS NULL OR"
            f" {_GEO} IS NULL OR {_POP} IS NULL OR {_FAC} IS NULL"
        ),
        "mustBe": 0,
    },
]

# =============================================================================
# 7. Contract prose
# =============================================================================

_BUILD_TEXT = f"{BUILD_DATE:%B} {BUILD_DATE.day}, {BUILD_DATE.year}"

YEAR_MEANING = (
    f"year Y ({FIRST_YEAR}-{LATEST_YEAR - 1}) gives the shortage area "
    "designations in effect on December 31 of Y, rebuilt from HRSA's "
    f"designation and withdrawal dates; {LATEST_YEAR} gives those in effect on "
    f"{_BUILD_TEXT}, the date HRSA built the file (its current list), so "
    f"{LATEST_YEAR} is not a full year. Every year counts 2020 Census residents "
    "and each designation's current list of areas; HRSA's scores are for "
    f"{LATEST_YEAR} only."
)

LIMITATIONS = (
    "Our calculation, not an HRSA figure: the share of a county's residents "
    "(2020 Census) living in a geographic Health Professional Shortage Area, "
    "rebuilt for each year from HRSA's designation and withdrawal dates. The "
    "share counts geographic designations only; low-income and facility "
    "designations show only in coverage_status and the counts. This is not a "
    "count of designations, which mostly measures facilities. "
    + _shortage.share_method_text("HPSA")
    + " "
    + _shortage.vintage_text()
    + " Among designations in effect in "
    f"{LATEST_YEAR}, every one still on 2010 tracts is proposed for withdrawal, "
    f"so the {LATEST_YEAR} partial shares (primary care: Chatham 27.0%, "
    "Effingham 37.3%, Fulton 9.5%; mental health: Fulton 17.8%) rest on "
    "designations HRSA has proposed to withdraw. "
    + _shortage.history_text(BUILD_DATE, "designation")
    + " "
    + _shortage.subdivision_text()
    + " Withdrawn designations with no withdrawal date (21, all facilities) "
    "are left out. So are 13 tract components we read as an HRSA data error: "
    "three withdrawn urban designations also list every census tract of a "
    "distant rural county (dental West Atlanta, 1994-2007: Hart County's 5 "
    "tracts; primary care Low Income - Stone Mountain/Clarkson, 2001-2011: "
    "Turner County's 2; primary care Low Income - Central Muscogee, "
    "1995-2011: Dodge County's 6). Without them Hart County has no dental "
    "designation in 2000-2006. "
    "HRSA's scores exist only for the current list, so max_hpsa_score "
    f"is {LATEST_YEAR} only. Facility designation counts jump in 2003, when "
    "health centers began to be designated automatically. Shares fall in "
    "years HRSA withdrew many designations at once: primary care and dental "
    "in November 2011 and January 2024, mental health in November 2011 and "
    "July 2018. A designation covering several counties counts in each county's "
    "designation counts, and the disciplines count the same residents: never "
    "add counts across counties or residents across disciplines."
)

USAGE = (
    "Star-schema fact table at county grain (tract_geoid always NULL), one row "
    f"per county, discipline and year {FIRST_YEAR}-{LATEST_YEAR}. Join the "
    "counties dimension on county_fips. Always pin discipline (primary_care, "
    "dental or mental_health): the three are separate designations of the same "
    f"residents. {KEY_METRIC} is the headline; coverage_status says whether the "
    "whole county, its low-income residents, part of it, or only facilities "
    "are designated. For several counties, pool as "
    f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one discipline and year, "
    "never an average of shares; never sum the designation counts across "
    f"counties (a multi-county designation counts in each). {SCORE} is "
    f"{LATEST_YEAR} only. Read directly with DuckDB over Parquet."
)

NON_ADDITIVE = [
    {
        "column": "county_fips",
        "metrics": list(COUNT_COLUMNS.values()),
        "reason": (
            "A designation whose areas lie in several counties counts once in "
            "each county's designation counts, so a sum across counties counts "
            "it more than once and is not the number of designations."
        ),
    },
    {
        "column": "discipline",
        "metrics": [NUMERATOR, DENOMINATOR],
        "reason": (
            "Primary care, dental and mental health designations cover the same "
            "residents, and the county population repeats on every discipline's "
            "row: a sum of residents across disciplines counts people two or "
            "three times."
        ),
    },
]

_PC = "discipline = 'primary_care'"
EXAMPLE_QUERIES = [
    {
        "description": (
            "Every county's primary care coverage in the latest year, highest "
            "share first"
        ),
        "query": (
            f"SELECT * FROM {TOPIC} WHERE year = {LATEST_YEAR} AND {_PC}"
            f" ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": (
            "Georgia's share of residents in a geographic primary care HPSA by "
            "year (pooled over counties)"
        ),
        "query": (
            f"SELECT year, SUM({NUMERATOR})::DOUBLE / SUM({DENOMINATOR}) AS"
            f" share FROM {TOPIC} WHERE {_PC} AND {NUMERATOR} IS NOT NULL"
            " GROUP BY year ORDER BY year"
        ),
    },
    {
        "description": "Fulton County's status in each discipline over time",
        "query": (
            f"SELECT year, discipline, coverage_status, {KEY_METRIC} FROM {TOPIC}"
            " WHERE county_fips = '13121' ORDER BY discipline, year"
        ),
    },
]

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": LATEST_YEAR,
        "description": (
            f"The designations in effect on December 31 of the year ({LATEST_YEAR}: "
            f"on {_BUILD_TEXT}, the date HRSA built its file), rebuilt from "
            f"designation and withdrawal dates, {FIRST_YEAR} on (see year_meaning)."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "nullable": False,
        "example": "13121",
        "description": (
            "5-digit county FIPS code (FK to the counties dimension). Every "
            "Georgia county has a row every year and discipline."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": "Always NULL: this table has county rows only.",
        "null_meaning": "County row: the table has no tract rows.",
    },
    {
        "name": "discipline",
        "type": "string",
        "nullable": False,
        "validValues": DISCIPLINES,
        "example": "primary_care",
        "label": "Discipline",
        "short_description": (
            "Kind of care: primary care, dental or mental health shortage areas."
        ),
        "description": (
            "HRSA's HPSA discipline: primary_care, dental or mental_health. "
            "Each is designated separately (a county can be a mental health "
            "shortage area and not a primary care one), and all three cover "
            "the same residents: pick one, never add across them."
        ),
    },
    {
        "name": "coverage_status",
        "type": "string",
        "nullable": False,
        "exclude_from_grain": True,
        "validValues": STATUS_VALUES,
        "example": "whole_county",
        "label": "Coverage Status",
        "short_description": (
            "Whether the whole county, its low-income residents, part of it, or "
            "only facilities are designated."
        ),
        "description": (
            "The widest kind of shortage designation in effect in the county, "
            "first that applies: whole_county (a geographic HPSA covering the "
            "whole county, or tract designations naming every resident: every "
            "resident); whole_county_low_income (a "
            "population HPSA covering the county's low-income residents, in a "
            "few cases low-income migrant or seasonal farmworkers or homeless "
            "people); part_of_county (geographic or low-income designations of "
            "some census tracts or county subdivisions: the share is 0 where "
            "only low-income ones apply); facilities_only (only facility HPSAs: "
            "health centers, rural health clinics, prisons, state mental "
            "hospitals); none. An attribute of the row, not part of its key. "
            "Population-group designations show here, not in the share."
        ),
    },
    {
        "name": NUMERATOR,
        "type": "int64",
        "unit": "count",
        "label": "Residents in a Geographic HPSA",
        "example": 101255,
        "description": (
            "Residents (2020 Census) living in a geographic HPSA of the "
            "discipline in effect in the county: the whole county population "
            "for a whole-county designation, otherwise the residents of the "
            "covered census tracts (2020 or 2010 tracts, through 2020 blocks) "
            "and county subdivisions (2020 census county divisions), each "
            "counted once and rounded to a whole person. Our calculation; "
            f"the numerator of {KEY_METRIC}. Never HRSA's designation population."
        ),
    },
    {
        "name": DENOMINATOR,
        "type": "int64",
        "unit": "count",
        "label": "County Population (2020 Census)",
        "example": 1066710,
        "description": (
            "The county's 2020 Census population (the sum of its 2020 blocks; "
            "equal to the tracts dimension's population_2020), the same in "
            f"every year and discipline; Georgia {GEORGIA_POPULATION:,}. The "
            f"denominator of {KEY_METRIC}: never add it across disciplines."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Share of Residents in a Geographic HPSA",
        "example": 0.0949,
        "short_description": (
            "Share of the county's residents living in a geographic Health "
            "Professional Shortage Area for the discipline."
        ),
        "description": (
            "Share of the county's residents (2020 Census) living in a "
            "geographic Health Professional Shortage Area of the discipline "
            "in effect at the year's as-of date: our calculation, "
            f"{NUMERATOR} / {DENOMINATOR}, on the 0-1 scale (0.0949 = 9.49%). 1 "
            "for a county wholly designated; between 0 and 1 where some tracts "
            "or county subdivisions are; 0 where none is, including counties "
            "designated only for "
            "low-income residents or facilities (see coverage_status). "
            f"{LATEST_YEAR}, Georgia pooled: primary care "
            f"{DOCUMENTED_GEORGIA['primary_care']}%, dental "
            f"{DOCUMENTED_GEORGIA['dental']}%, mental health "
            f"{DOCUMENTED_GEORGIA['mental_health']}%. For several counties, "
            f"pool as SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one "
            "discipline and year."
        ),
    },
    {
        "name": COUNT_COLUMNS[GEOGRAPHIC],
        "type": "int64",
        "unit": "count",
        "label": "Geographic Designations",
        "example": 1,
        "description": (
            "Geographic HPSAs (Geographic and High Needs Geographic) of the "
            "discipline in effect with any area in the county. Detail only: a "
            "designation spanning several counties counts in each."
        ),
    },
    {
        "name": COUNT_COLUMNS[POPULATION],
        "type": "int64",
        "unit": "count",
        "label": "Population-Group Designations",
        "example": 1,
        "description": (
            "Population HPSAs (in Georgia, low-income residents) of the "
            "discipline in effect with any area in the county. Detail only; "
            "a designation spanning several counties counts in each."
        ),
    },
    {
        "name": COUNT_COLUMNS[FACILITY],
        "type": "int64",
        "unit": "count",
        "label": "Facility Designations",
        "example": 2,
        "description": (
            "Facility HPSAs of the discipline in effect in the county: health "
            "centers (designated automatically, so counts jump in 2003), rural "
            "health clinics, correctional facilities, state mental hospitals, "
            "tribal and other facilities. Detail only: counts mostly measure "
            "facilities, not shortage."
        ),
    },
    {
        "name": SCORE,
        "type": "float64",
        "unit": "score",
        "value_min": 0,
        "value_max": SCORE_MAX,
        "label": "Highest HPSA Score",
        "example": 18,
        "null_meaning": (
            f"Before {LATEST_YEAR} (HRSA's file holds only current scores), and "
            "where the county's status is facilities_only or none."
        ),
        "description": (
            f"{LATEST_YEAR} only: the highest HRSA shortage score (whole points; "
            "primary care and mental health 0-25, dental 0-26; higher is a "
            "greater shortage, used to place National Health Service Corps "
            "clinicians) among the designations behind the coverage status: "
            "the whole-county geographic ones, the whole-county low-income "
            "ones, or the tract and subdivision ones."
        ),
    },
]

# =============================================================================
# 8. Bronze read
# =============================================================================


def check_bronze_files() -> None:
    """Stop unless the directory holds exactly the expected files."""
    found = {p.name for p in BRONZE_DIR.iterdir() if p.is_file()}
    expected = set(DISCIPLINE_FILES.values()) | {DICTIONARY_FILE} | DOC_FILES
    if found != expected or set(HPSA_FILES) != expected - DOC_FILES:
        raise ValueError(
            f"Unexpected bronze files: extra {sorted(found - expected)}, missing "
            f"{sorted(expected - found)}"
        )


def _blank_to_null(col: str) -> pl.Expr:
    return pl.col(col).replace("", None)


def _record_map(manifest, column, mapping, bronze, gold) -> None:
    manifest.record_categorical(
        column=column, map_dict=mapping, bronze_series=bronze, gold_series=gold
    )
    unmapped = bronze.filter(gold.is_null()).drop_nulls().unique().to_list()
    if unmapped:
        raise ValueError(f"{column}: unmapped values {unmapped}")


def read_discipline(discipline: str, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia component rows of one discipline file, typed and checked.

    Columns: ``hpsa_id``, ``discipline``, ``kind``, ``component``, ``code``,
    ``county_fips``, ``status``, ``start``, ``end``, ``score``,
    ``population_type``, ``designation_type``.
    """
    path = BRONZE_DIR / DISCIPLINE_FILES[discipline]
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    manifest.record_read_loss(
        LATEST_YEAR, path.name, loss["raw_rows"], loss["parsed_rows"]
    )
    if loss["parsed_rows"] < loss["raw_rows"]:
        raise ValueError(f"{path.name}: read loss {loss}")
    expected = list(HEADER)
    if discipline == "primary_care":
        expected.insert(expected.index(COL_SCORE) + 1, MCTA)
    if df.columns != expected:
        raise ValueError(
            f"{path.name}: header differs: missing "
            f"{sorted(set(expected) - set(df.columns))}, extra "
            f"{sorted(set(df.columns) - set(expected))}"
        )
    manifest.record_file(path, LATEST_YEAR, "snapshot", df.height, df.columns)
    manifest.record_bronze(LATEST_YEAR, df.height)
    builds = df[COL_BUILD].unique().to_list()
    if builds != [f"{BUILD_DATE:%m/%d/%Y}"]:
        raise ValueError(f"{path.name}: build dates {builds}, pinned {BUILD_DATE}")

    # Georgia = the component's county FIPS (docs C1): a cross-state
    # designation counts for the Georgia county it covers.
    in_ga = pl.col(COL_COUNTY).str.starts_with(GEORGIA_PREFIX)
    ga_primary = pl.col(COL_PRIMARY_STATE) == "GA"
    manifest.record_filtered(
        LATEST_YEAR, df.filter(~in_ga).height, f"{discipline}_component_outside_georgia"
    )
    manifest.add_note(
        f"{discipline}_cross_state_components",
        {
            "georgia_components_of_other_states_designations": df.filter(
                in_ga & ~ga_primary
            )
            .select(COL_ID, COL_PRIMARY_STATE, COL_STATUS, COL_COUNTY)
            .to_dicts(),
            "georgia_designations_components_outside_georgia": df.filter(
                ~in_ga & ga_primary
            ).height,
        },
    )
    ga = df.filter(in_ga).select(USED_COLUMNS)
    nulls = {
        c: ga[c].null_count() for c in USED_COLUMNS if c not in (COL_END, COL_POP_TYPE)
    }
    if any(nulls.values()):
        raise ValueError(f"{path.name}: NULL in used columns {nulls}")

    out = ga.with_columns(
        pl.col(COL_DISCIPLINE)
        .replace_strict(DISCIPLINE_MAP, default=None)
        .alias("discipline"),
        pl.col(COL_TYPE).replace_strict(KIND_MAP, default=None).alias("kind"),
        pl.col(COL_COMPONENT)
        .replace_strict(COMPONENT_MAP, default=None)
        .alias("component"),
        pl.col(COL_START)
        .str.strptime(pl.Date, DATE_FORMAT, strict=True)
        .alias("start"),
        _blank_to_null(COL_END)
        .str.strptime(pl.Date, DATE_FORMAT, strict=True)
        .alias("end"),
        pl.col(COL_SCORE).cast(pl.Float64, strict=True).alias("score"),
        _blank_to_null(COL_POP_TYPE).alias("population_type"),
    )
    _record_map(
        manifest, "discipline", DISCIPLINE_MAP, out[COL_DISCIPLINE], out["discipline"]
    )
    _record_map(manifest, "designation_kind", KIND_MAP, out[COL_TYPE], out["kind"])
    _record_map(
        manifest, "component_type", COMPONENT_MAP, out[COL_COMPONENT], out["component"]
    )
    if out["discipline"].unique().to_list() != [discipline]:
        raise ValueError(
            f"{path.name}: discipline {out['discipline'].unique().to_list()}"
        )
    out = out.select(
        pl.col(COL_ID).alias("hpsa_id"),
        "discipline",
        "kind",
        "component",
        pl.col(COL_GEO_ID).alias("code"),
        pl.col(COL_COUNTY).alias("county_fips"),
        pl.col(COL_STATUS).alias("status"),
        "start",
        "end",
        "score",
        "population_type",
        pl.col(COL_TYPE).alias("designation_type"),
    )
    check_components(out, path.name)
    return drop_undated_withdrawals(out, discipline, manifest)


def check_components(df: pl.DataFrame, name: str) -> None:
    """Stop on any component that does not fit its designation's kind."""
    per_id = df.group_by("hpsa_id").agg(
        *[
            pl.col(c).n_unique().alias(c)
            for c in (
                "kind",
                "status",
                "start",
                "end",
                "score",
                "population_type",
                "designation_type",
            )
        ],
    )
    multi = {c: per_id.filter(pl.col(c) > 1).height for c in per_id.columns[1:]}
    if any(multi.values()):
        raise ValueError(f"{name}: designation fields vary across components {multi}")
    facility = pl.col("kind") == FACILITY
    wrong = df.filter(
        (
            facility
            & ((pl.col("component") != FACILITY) | (pl.col("code") != FACILITY_GEO_ID))
        )
        | (~facility & (pl.col("component") == FACILITY))
    )
    if wrong.height:
        raise ValueError(
            f"{name}: components that do not fit their kind {wrong.head(5)}"
        )
    area = df.filter(~facility)
    bad_code = area.filter(
        (
            pl.col("code").str.len_chars()
            != pl.col("component").replace_strict(GEO_ID_LENGTH, return_dtype=pl.UInt32)
        )
        | ~pl.col("code").str.contains(r"^\d+$")
        | (pl.col("code").str.slice(0, 5) != pl.col("county_fips"))
    )
    if bad_code.height:
        raise ValueError(f"{name}: malformed component codes {bad_code.head(5)}")
    dup = area.group_by("hpsa_id", "code").len().filter(pl.col("len") > 1)
    if dup.height or df.filter(facility).group_by("hpsa_id").len()["len"].max() not in (
        1,
        None,
    ):
        raise ValueError(f"{name}: repeated components")
    bad_score = df.filter(
        (pl.col("score") < 0)
        | (pl.col("score") > SCORE_MAX)
        | (pl.col("score") != pl.col("score").round(0))
    )
    if bad_score.height:
        raise ValueError(f"{name}: scores outside 0-{SCORE_MAX} {bad_score.head(5)}")


def drop_undated_withdrawals(
    df: pl.DataFrame, discipline: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Drop withdrawn designations with no withdrawal date (pinned)."""
    undated = (pl.col("status") == WITHDRAWN) & pl.col("end").is_null()
    gone = df.filter(undated)
    ids = gone["hpsa_id"].unique().sort().to_list()
    if (
        gone.filter(pl.col("kind") != FACILITY).height
        or len(ids) != UNDATED_WITHDRAWALS[discipline]
    ):
        raise ValueError(
            f"{discipline}: undated withdrawals changed: {len(ids)} designations "
            f"(pinned {UNDATED_WITHDRAWALS[discipline]}), kinds "
            f"{gone['kind'].unique().to_list()}"
        )
    manifest.record_filtered(
        LATEST_YEAR, gone.height, f"{discipline}_withdrawn_without_date"
    )
    manifest.add_note(
        f"{discipline}_undated_withdrawals",
        gone.select("hpsa_id", "designation_type", "county_fips", "start")
        .sort("hpsa_id")
        .with_columns(pl.col("start").cast(pl.Utf8))
        .to_dicts(),
    )
    return df.filter(~undated)


def read_hpsa(manifest: TransformManifest) -> pl.DataFrame:
    """All three disciplines' Georgia components, with checks across them."""
    check_bronze_files()
    comps = pl.concat([read_discipline(d, manifest) for d in DISCIPLINES])
    if (
        comps.group_by("hpsa_id")
        .agg(pl.col("discipline").n_unique())["discipline"]
        .max()
        != 1
    ):
        raise ValueError("An HPSA ID appears in two disciplines")
    counties = set(pl.read_parquet(_shortage.COUNTIES_DIMENSION)["county_fips"])
    unknown = set(comps["county_fips"]) - counties
    if unknown:
        raise ValueError(f"Component counties not in the counties dimension: {unknown}")
    return drop_stray_components(comps, manifest)


def drop_stray_components(
    comps: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Drop the pinned stray tract components (decision 12).

    Stops unless each pinned designation's components in its stray county
    are exactly the pinned tracts, of the pinned discipline, so a re-pull
    that changes them stops the run.
    """
    pins = pl.DataFrame(
        [
            {"hpsa_id": i, "discipline": d, "county_fips": c, "code": code}
            for i, (d, c, codes) in STRAY_COMPONENTS.items()
            for code in sorted(codes)
        ]
    )
    found = comps.join(
        pins.select("hpsa_id", "county_fips").unique(),
        on=["hpsa_id", "county_fips"],
        how="semi",
    )
    key = ["hpsa_id", "discipline", "county_fips", "code"]
    same = found.select(key).sort(key).to_dicts() == pins.sort(key).to_dicts()
    if not same or set(found["component"]) != {TRACT}:
        raise ValueError(
            "Stray components changed: found "
            f"{found.select(*key, 'component').sort(key).to_dicts()}, pinned "
            f"{pins.sort(key).to_dicts()}"
        )
    for d in DISCIPLINES:
        manifest.record_filtered(
            LATEST_YEAR,
            found.filter(pl.col("discipline") == d).height,
            f"{d}_stray_component_hrsa_data_error",
        )
    manifest.add_note(
        "stray_components_dropped",
        {
            "reason": (
                "A distant rural county's complete 2010 tract list attached to "
                "an urban tract designation: an HRSA data-migration error "
                "(decided by Shane, 2026-10-28; transform docstring decision 12)."
            ),
            "components": found.select(
                *key,
                "kind",
                pl.col("start").cast(pl.Utf8),
                pl.col("end").cast(pl.Utf8),
            )
            .sort(key)
            .to_dicts(),
        },
    )
    return comps.join(found.select(key), on=key, how="anti")


def check_multi_county_parts(
    comps: pl.DataFrame, ever: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Stop if a designation in effect since 2000 has parts in two counties.

    Tract or subdivision designations normally lie in one county; the stray
    components (decision 12) were the exceptions. After the drop only the
    adjacent Richmond / Columbia pair remains (pinned).
    """
    multi = (
        comps.filter(pl.col("component").is_in([TRACT, CSD]))
        .join(ever, on="hpsa_id", how="semi")
        .group_by("hpsa_id")
        .agg(pl.col("county_fips").unique().sort())
        .filter(pl.col("county_fips").list.len() > 1)
        .sort("hpsa_id")
    )
    manifest.add_note("multi_county_part_designations", multi.to_dicts())
    if set(multi["hpsa_id"]) != MULTI_COUNTY_PART_DESIGNATIONS:
        raise ValueError(
            f"Designations with tract or subdivision parts in two counties: "
            f"{multi.to_dicts()}, pinned {sorted(MULTI_COUNTY_PART_DESIGNATIONS)}"
        )


# =============================================================================
# 9. Designation history and coverage
# =============================================================================


def designation_table(comps: pl.DataFrame) -> tuple[pl.DataFrame, dict[str, int]]:
    """One row per designation, status and dates checked against each other."""
    des = (
        comps.group_by("hpsa_id")
        .agg(
            pl.col(c).first()
            for c in (
                "discipline",
                "kind",
                "status",
                "start",
                "end",
                "score",
                "population_type",
                "designation_type",
            )
        )
        .sort("hpsa_id")
    )
    counts = _shortage.check_status_matches_dates(
        des,
        BUILD_DATE,
        id_col="hpsa_id",
        status_col="status",
        start_col="start",
        end_col="end",
        active_statuses=ACTIVE_STATUSES,
        withdrawn_status=WITHDRAWN,
    )
    return des, counts


def check_population_types(active: pl.DataFrame, des: pl.DataFrame) -> None:
    """Every population designation in effect since 2000 is for low-income people."""
    types = (
        active.join(des, on="hpsa_id")
        .filter(pl.col("kind") == POPULATION)["population_type"]
        .unique()
        .to_list()
    )
    other = [t for t in types if t is None or not t.startswith(LOW_INCOME_PREFIX)]
    if other:
        raise ValueError(f"Population designations not for low-income people: {other}")


def tract_vintages(
    comps: pl.DataFrame,
    des: pl.DataFrame,
    ever: pl.DataFrame,
    codes_2010: set[str],
    codes_2020: set[str],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Tract components (of designations ever in effect) with their vintage."""
    tracts = comps.filter(pl.col("component") == TRACT).join(
        ever, on="hpsa_id", how="semi"
    )
    vintage = _shortage.designation_tract_vintage(
        tracts,
        id_col="hpsa_id",
        code_col="code",
        end_col="end",
        codes_2010=codes_2010,
        codes_2020=codes_2020,
        ambiguous_vintage=None,
    )
    tracts = tracts.join(vintage.select("hpsa_id", "vintage"), on="hpsa_id")
    check_vintage_pins(tracts, des, vintage, codes_2010, codes_2020, manifest)
    return tracts


def check_vintage_pins(tracts, des, vintage, codes_2010, codes_2020, manifest) -> None:
    """Pin the 2010-vintage designations: exactly those proposed for withdrawal."""
    current = tracts.filter(pl.col("status").is_in(sorted(ACTIVE_STATUSES)))
    only_2010 = sorted(codes_2010 - codes_2020)
    found, pfw_match = {}, {}
    for d in DISCIPLINES:
        cur = current.filter(pl.col("discipline") == d)
        v10 = cur.filter(pl.col("vintage") == _shortage.VINTAGE_2010)
        v20 = cur.filter(pl.col("vintage") == _shortage.VINTAGE_2020)
        found[d] = (
            v10["hpsa_id"].n_unique(),
            v10.height,
            v10.filter(pl.col("code").is_in(only_2010)).height,
            cur.height,
            v20["hpsa_id"].n_unique(),
        )
        pfw = set(cur.filter(pl.col("status") == PROPOSED_FOR_WITHDRAWAL)["hpsa_id"])
        pfw_match[d] = (set(v10["hpsa_id"]) == pfw) and not (set(v20["hpsa_id"]) & pfw)
    manifest.add_note(
        "tract_vintage",
        {
            "rule_counts": {
                f"{r['vintage']}|{r['rule']}": r["len"]
                for r in vintage.group_by("vintage", "rule")
                .len()
                .sort("rule")
                .to_dicts()
            },
            "in_effect_on_build_date": {
                d: dict(
                    zip(
                        [
                            "designations_2010",
                            "components_2010",
                            "codes_2010_only",
                            "tract_components",
                            "designations_2020",
                        ],
                        v,
                        strict=True,
                    )
                )
                for d, v in found.items()
            },
            "2010_vintage_equals_proposed_for_withdrawal": pfw_match,
            "designations": vintage.join(
                des.select("hpsa_id", "status", "kind", "end"), on="hpsa_id"
            )
            .with_columns(pl.col("end").cast(pl.Utf8))
            .to_dicts(),
        },
    )
    _shortage.check_documented(found, VINTAGE_PINS, "Tract vintage counts")
    if not all(pfw_match.values()):
        raise ValueError(
            f"2010-vintage designations are no longer exactly those "
            f"proposed for withdrawal: {pfw_match}"
        )


def covered_atoms(
    comps: pl.DataFrame,
    tracts: pl.DataFrame,
    ever: pl.DataFrame,
    atoms: pl.DataFrame,
    block_csd: pl.DataFrame,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Atoms each geographic designation covers (tracts and subdivisions)."""
    covered, dropped = _shortage.tract_component_atoms(
        tracts, atoms, id_col="hpsa_id", code_col="code"
    )
    # Cross-check one designation against the relationship structure doc.
    hpsa_id, pinned_all, pinned_in_county = CROSS_CHECK_DESIGNATION
    in_county = covered.filter(pl.col("hpsa_id") == hpsa_id)["population"].sum()
    outside = dropped.filter(pl.col("hpsa_id") == hpsa_id)["population"].sum()
    got = (round(in_county + outside), round(in_county))
    manifest.add_note(
        "cross_check_designation_population",
        {
            "hpsa_id": hpsa_id,
            "all_atoms_of_its_tracts": got[0],
            "within_its_county": got[1],
            "pinned": [pinned_all, pinned_in_county],
        },
    )
    if got != (pinned_all, pinned_in_county):
        raise ValueError(
            f"{hpsa_id} covers {got} residents, pinned {(pinned_all, pinned_in_county)}"
        )
    manifest.add_note(
        "atoms_across_county_lines_left_out",
        dropped.rename(
            {"_component_county": "component_county", "county_fips": "block_county"}
        ).to_dicts(),
    )
    # Every subdivision component in the files, in effect since 2000 or not,
    # must be a 2020 county subdivision (the helper stops otherwise).
    csd = comps.filter(pl.col("component") == CSD)
    csd_covered = _shortage.csd_component_atoms(
        csd, atoms, block_csd, id_col="hpsa_id", code_col="code"
    )
    csd_pop = csd_covered.group_by("hpsa_id").agg(pl.col("population").sum())
    per_code = (
        csd_covered.join(block_csd, on="block_geoid")
        .group_by("hpsa_id", pl.col("csd_geoid").alias("code"))
        .agg(pl.col("population").sum())
    )
    csd_in_effect = csd.join(ever, on="hpsa_id", how="semi")
    manifest.add_note(
        "county_subdivision_components",
        csd.join(per_code, on=["hpsa_id", "code"], how="left")
        .select(
            "hpsa_id",
            "discipline",
            "kind",
            "code",
            "county_fips",
            pl.col("start").cast(pl.Utf8),
            pl.col("end").cast(pl.Utf8),
            pl.col("hpsa_id")
            .is_in(csd_in_effect["hpsa_id"])
            .alias("in_effect_2000_on"),
            pl.col("population").round(0).cast(pl.Int64).alias("residents_2020"),
        )
        .sort("hpsa_id", "code")
        .to_dicts(),
    )
    geo_in_effect = set(
        csd_in_effect.filter(pl.col("kind") == GEOGRAPHIC)["hpsa_id"].to_list()
    )
    hpsa_id, pinned = CSD_CROSS_CHECK
    got = round(csd_pop.filter(pl.col("hpsa_id") == hpsa_id)["population"].sum())
    if (
        csd.height != NUM_SUBDIVISION_COMPONENTS
        or geo_in_effect != SUBDIVISION_GEOGRAPHIC_IN_EFFECT
        or got != pinned
    ):
        raise ValueError(
            f"Subdivision components changed: {csd.height} components (pinned "
            f"{NUM_SUBDIVISION_COMPONENTS}), geographic in effect {geo_in_effect} "
            f"(pinned {SUBDIVISION_GEOGRAPHIC_IN_EFFECT}), {hpsa_id} covers {got} "
            f"residents (pinned {pinned})"
        )
    covered = pl.concat([covered, csd_covered])
    geographic = comps.filter(pl.col("kind") == GEOGRAPHIC)["hpsa_id"].unique()
    return covered.filter(pl.col("hpsa_id").is_in(geographic.to_list()))


def county_flags(active: pl.DataFrame, comps: pl.DataFrame) -> pl.DataFrame:
    """Per year x discipline x county: status flags, counts by kind, score."""
    rows = active.join(
        comps.select(
            "hpsa_id", "discipline", "county_fips", "kind", "component", "score"
        ).unique(),
        on="hpsa_id",
    )
    area = pl.col("kind").is_in([GEOGRAPHIC, POPULATION])
    whole = pl.col("component") == COUNTY
    flags = rows.group_by("year", "discipline", "county_fips").agg(
        ((pl.col("kind") == GEOGRAPHIC) & whole).any().alias("has_whole_geographic"),
        ((pl.col("kind") == POPULATION) & whole).any().alias("has_whole_population"),
        (area & ~whole).any().alias("has_part"),
        (pl.col("kind") == FACILITY).any().alias("has_facility"),
        *[
            pl.col("hpsa_id").filter(pl.col("kind") == k).n_unique().alias(col)
            for k, col in COUNT_COLUMNS.items()
        ],
        # Highest score behind each status tier (latest year only, set later).
        pl.col("score")
        .filter((pl.col("kind") == GEOGRAPHIC) & whole)
        .max()
        .alias("_score_whole_county"),
        pl.col("score")
        .filter((pl.col("kind") == POPULATION) & whole)
        .max()
        .alias(f"_score_{LOW_INCOME_TIER}"),
        pl.col("score").filter(area & ~whole).max().alias("_score_part_of_county"),
    )
    return flags


def build_grid(
    as_of: pl.DataFrame,
    flags: pl.DataFrame,
    union: pl.DataFrame,
    county_pop: pl.DataFrame,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """The full year x discipline x county grid with the gold columns."""
    grid = (
        as_of.select("year")
        .join(pl.DataFrame({"discipline": DISCIPLINES}), how="cross")
        .join(county_pop, how="cross")
        .join(flags, on=["year", "discipline", "county_fips"], how="left")
        .join(union, on=["year", "discipline", "county_fips"], how="left")
        .with_columns(
            pl.col("^has_.*$").fill_null(False),
            *[pl.col(c).fill_null(0) for c in COUNT_COLUMNS.values()],
            pl.col("num_covered").fill_null(0.0),
        )
        .with_columns(
            _shortage.coverage_status_expr(LOW_INCOME_TIER).alias("coverage_status")
        )
    )
    grid = grid.with_columns(
        pl.when(pl.col("has_whole_geographic"))
        .then(pl.col(DENOMINATOR))
        .otherwise(pl.col("num_covered").round(0).cast(pl.Int64))
        .alias(NUMERATOR)
    )
    # Geographic tract or subdivision designations naming every resident of
    # the county make it wholly designated, though no single-county component
    # says so: "part of the county" would be false there. No HPSA row since
    # the stray components are dropped (decision 12).
    all_tracts = _shortage.fully_covered_by_parts(
        "coverage_status", NUMERATOR, DENOMINATOR
    )
    manifest.add_note(
        "tract_designations_covering_whole_county",
        grid.filter(all_tracts).select("year", "discipline", "county_fips").to_dicts(),
    )
    grid = grid.with_columns(
        pl.when(all_tracts)
        .then(pl.lit("whole_county"))
        .otherwise(pl.col("coverage_status"))
        .alias("coverage_status")
    ).with_columns(
        (pl.col(NUMERATOR) / pl.col(DENOMINATOR)).alias(KEY_METRIC),
        pl.when(pl.col("year") == LATEST_YEAR)
        .then(
            pl.when(pl.col("coverage_status") == "whole_county")
            .then(pl.coalesce("_score_whole_county", "_score_part_of_county"))
            .when(pl.col("coverage_status") == LOW_INCOME_TIER)
            .then(pl.col(f"_score_{LOW_INCOME_TIER}"))
            .when(pl.col("coverage_status") == "part_of_county")
            .then(pl.col("_score_part_of_county"))
        )
        .alias(SCORE),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.lit("county").alias("detail_level"),
    )
    if grid[KEY_METRIC].null_count():
        raise ValueError(f"{grid[KEY_METRIC].null_count()} shares are NULL")
    li_with_share = grid.filter(
        (pl.col("coverage_status") == LOW_INCOME_TIER) & (pl.col(KEY_METRIC) > 0)
    ).select("year", "discipline", "county_fips", KEY_METRIC)
    manifest.add_note(
        "low_income_status_with_geographic_tracts", li_with_share.to_dicts()
    )
    manifest.add_note(
        "part_of_county_low_income_only_rows",
        grid.filter(
            (pl.col("coverage_status") == "part_of_county")
            & (pl.col(COUNT_COLUMNS[GEOGRAPHIC]) == 0)
        ).height,
    )
    return grid


# =============================================================================
# 10. Documented figures
# =============================================================================


def check_documented_figures(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """Stop if the figures the prose quotes no longer hold; note the history."""
    latest = gold.filter(pl.col("year") == LATEST_YEAR)
    status = {
        d: tuple(
            latest.filter(
                (pl.col("discipline") == d) & (pl.col("coverage_status") == s)
            ).height
            for s in STATUS_VALUES
        )
        for d in DISCIPLINES
    }
    partial = {
        (r["discipline"], r["county_fips"]): round(r[KEY_METRIC], 4)
        for r in latest.filter(
            (pl.col(KEY_METRIC) > 0) & (pl.col(KEY_METRIC) < 1)
        ).iter_rows(named=True)
    }
    pooled = (
        gold.filter(pl.col(NUMERATOR).is_not_null())
        .group_by("year", "discipline")
        .agg(
            (100 * pl.col(NUMERATOR).sum() / pl.col(DENOMINATOR).sum())
            .round(2)
            .alias("pct")
        )
        .sort("discipline", "year")
    )
    georgia = {
        r["discipline"]: r["pct"]
        for r in pooled.filter(pl.col("year") == LATEST_YEAR).iter_rows(named=True)
    }
    by_year = (
        gold.group_by("year", "discipline")
        .agg(
            *[(pl.col("coverage_status") == s).sum().alias(s) for s in STATUS_VALUES],
            *[pl.col(c).sum().alias(f"sum_{c}") for c in COUNT_COLUMNS.values()],
        )
        .sort("discipline", "year")
    )
    manifest.add_note(
        "documented_figures",
        {
            "latest_status_counts": {d: list(v) for d, v in status.items()},
            "latest_partial_shares": {
                f"{d}|{c}": v for (d, c), v in sorted(partial.items())
            },
            "georgia_pooled_pct_by_year": {
                d: {
                    str(r["year"]): r["pct"]
                    for r in pooled.filter(pl.col("discipline") == d).iter_rows(
                        named=True
                    )
                }
                for d in DISCIPLINES
            },
            "status_and_county_designation_sums_by_year": by_year.to_dicts(),
        },
    )
    _shortage.check_documented(status, DOCUMENTED_STATUS, "Latest status counts")
    if partial != DOCUMENTED_PARTIAL:
        raise ValueError(f"Latest partial shares changed: {partial}")
    _shortage.check_documented(georgia, DOCUMENTED_GEORGIA, "Georgia pooled shares")


# =============================================================================
# 11. Contract
# =============================================================================


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How much of each Georgia county is a Health Professional Shortage "
            "Area (HPSA) for primary care, dental and mental health, each year "
            f"from {FIRST_YEAR}, from HRSA's designation files: the share of the "
            "county's residents (2020 Census) living in a geographic HPSA, our "
            "calculation, with the county's coverage status (whole county; "
            "whole county for low-income residents only; part of the county; "
            "facilities only; none), the number of geographic, population-group "
            "and facility designations, and, for the latest year, HRSA's "
            "highest shortage score. HPSAs decide where National Health Service "
            "Corps clinicians, loan repayment and Medicare bonus payments go. "
            "Past years are rebuilt from designation and withdrawal dates."
        ),
        title="Health Professional Shortage Areas (HRSA)",
        summary=(
            "Share of each county's residents living in a primary care, dental "
            "or mental health shortage area, and how the county is designated, "
            f"{FIRST_YEAR} on."
        ),
        columns=COLUMNS,
        source=(
            "Health Resources and Services Administration (HRSA), Bureau of "
            "Health Workforce: HPSA detail files for primary care, dental health "
            f"and mental health (data.hrsa.gov Data Downloads, built {BUILD_DATE},"
            " retrieved 2026-10-24); U.S. Census Bureau, 2020 Census P.L. 94-171 "
            "block populations and the 2010-to-2020 tract and block relationship "
            f"files (our calculation of residents covered). Citation: {CITATION}"
        ),
        source_url=DOWNLOAD_PAGE,
        update_frequency="daily (re-pulled on demand)",
        year_range=(FIRST_YEAR, LATEST_YEAR),
        limitations=LIMITATIONS,
        usage=USAGE,
        example_queries=EXAMPLE_QUERIES,
        quality_checks=QUALITY_CHECKS,
        non_additive=NON_ADDITIVE,
        year_meaning=YEAR_MEANING,
        # Whole areas are designated, so residents are not independent events:
        # no metric_component, pooled_rates instead (module docstring).
        pooled_rates=[
            {"column": KEY_METRIC, "numerator": NUMERATOR, "denominator": DENOMINATOR}
        ],
        # HRSA suppresses nothing: the only NULLs are scores outside the
        # latest year; zeros are real.
        suppressed_to_null=False,
        search_aliases={
            "en": [
                "doctor shortage",
                "areas without doctors",
                "primary care shortage",
                "dentist shortage",
                "mental health shortage",
                "HPSA",
                "medical shortage areas",
                "health care access",
                "NHSC clinicians",
                "provider shortage",
            ],
            "es": [
                "escasez de médicos",
                "áreas sin médicos",
                "falta de médicos",
                "escasez de dentistas",
                "escasez de salud mental",
                "atención primaria",
                "HPSA",
                "atención de salud",
                "médico de atención primaria",
                "escasez de proveedores",
            ],
        },
    )


# =============================================================================
# 12. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    comps = read_hpsa(manifest)
    des, status_counts = designation_table(comps)
    manifest.add_note("designation_status_counts_georgia", status_counts)
    as_of = _shortage.as_of_dates(BUILD_DATE)
    active = _shortage.active_by_year(
        des, as_of, id_col="hpsa_id", start_col="start", end_col="end"
    )
    ever = active.select("hpsa_id").unique()
    check_population_types(active, des)
    manifest.add_note("as_of_dates", [str(d) for d in as_of["as_of"].to_list()])

    check_multi_county_parts(comps, ever, manifest)

    codes_2010, codes_2020 = _shortage.read_tract_codes(manifest)
    atoms = _shortage.read_population_atoms(manifest)
    block_csd = _shortage.read_block_county_subdivisions(manifest, atoms)
    tracts = tract_vintages(comps, des, ever, codes_2010, codes_2020, manifest)
    covered = covered_atoms(comps, tracts, ever, atoms, block_csd, manifest)
    del block_csd

    active_d = active.join(des.select("hpsa_id", "discipline"), on="hpsa_id")
    union = _shortage.union_population(
        active_d,
        covered,
        id_col="hpsa_id",
        group_cols=["year", "discipline", "county_fips"],
    )
    county_pop = (
        atoms.group_by("county_fips")
        .agg(pl.col("population").sum().round(0).cast(pl.Int64).alias(DENOMINATOR))
        .sort("county_fips")
    )
    if (
        county_pop.height != NUM_COUNTIES
        or county_pop[DENOMINATOR].sum() != GEORGIA_POPULATION
    ):
        raise ValueError("County populations do not add up to the 2020 Census count")
    del atoms

    flags = county_flags(active, comps)
    grid = build_grid(as_of, flags, union, county_pop, manifest)

    combined = pl.concat(harmonize_columns([grid], STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (each county, discipline and year is
    # one grid cell); were a key ever repeated, keep the larger population.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=DENOMINATOR)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # No §4b mask: shares are built from whole-number populations and scores
    # are checked to be whole numbers within 0-26 at read time.
    check_documented_figures(combined, manifest)

    spike = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike.status != "pass":
        logger.warning(
            f"NULL-rate spikes (the score is latest-year only): {spike.details}"
        )
    validate_output(
        combined,
        required_non_null=[
            "year",
            "county_fips",
            "discipline",
            "coverage_status",
            NUMERATOR,
            DENOMINATOR,
            KEY_METRIC,
            *COUNT_COLUMNS.values(),
        ],
    )
    manifest.add_note(
        "row_derivation",
        f"Gold is a full grid of {NUM_YEARS} years x {len(DISCIPLINES)} disciplines"
        f" x {NUM_COUNTIES} counties rebuilt from one snapshot (bronze rows are "
        f"recorded under {LATEST_YEAR}, the snapshot year); earlier years have no "
        "bronze count of their own.",
    )
    manifest.add_note(
        "source_columns_not_served",
        "HRSA's designation population, FTE, shortage, ratios, poverty share, "
        "rural and metro status, names, addresses and coordinates stay in bronze; "
        "PC MCTA Score is not read. HRSA's designation population is never used "
        "(not split by county).",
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
    logger.info(
        f"{TOPIC} transform complete: {combined.height:,} rows "
        f"({datetime.now():%H:%M:%S})"
    )


if __name__ == "__main__":
    main()
