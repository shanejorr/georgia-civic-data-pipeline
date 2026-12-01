"""Transform HRSA's Medically Underserved Area designations into mua_designations.

How much of each Georgia county is a Medically Underserved Area (MUA), each
year from 2000: the share of the county's residents (2020 Census) living in a
geographic MUA, the county's coverage status (whole county; whole county for
a population group only; part of the county; none), the number of area and
population-group designations, and the lowest Index of Medical Underservice
(IMU) score behind the status. HRSA uses MUA/P designations to decide where
Health Center Program grants can go.

Bronze (this topic's ``topic-status.yaml`` ``bronze:`` field, its own
directory first):

- ``data/bronze/health/hrsa/mua_designations/``: HRSA's national detail file
  ``MUA_DET.csv`` (one row per designation component, current and withdrawn
  designations, built 2026-10-23) and the data dictionary
  ``MUA_DATAMART_METADATA.XLSX`` (not read). Structure doc + catalog entry C1
  of ``docs/health-data-sources.md``.
- ``data/bronze/census/reference/relationship_2010_2020/``,
  ``data/bronze/census/reference/blocks/`` and
  ``data/bronze/census/reference/county_subdivisions/``: as for
  ``hpsa_designations`` (2010-to-2020 tract and block relationship files,
  2020 block populations and TIGER interior points, 2020 county
  subdivisions), read through ``src/etl/health/hrsa/_shortage.py``.

Measure-family verdict (§2a; structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, an area or population group being designated
medically underserved. The share of residents in a geographic MUA is the key
metric; its two counts are components of it (criterion 2, though not tagged:
see the key metric); the coverage status, the designation counts by kind and
the IMU score describe the same designations (criterion 4). Layout decided by
Shane, 2026-10-27 (``src/etl/health/CLAUDE.md``, "Shortage areas"; docs C1),
the same as ``hpsa_designations`` without the discipline.

Key metric (§4c): ``pct_population_in_geographic_mua`` (``proportion``) =
``num_population_in_geographic_mua`` / ``num_population``, our calculation.
Neither count is a ``metric_component``: HRSA designates whole counties,
tracts and subdivisions, so residents are not independent events (the HPSA
reasoning). ``pooled_rates`` declares the share = numerator / denominator so
counties pool correctly. A designation count is never the headline.

Design decisions (judgment items; the run report lists them):

1. **One row per year x county, county rows only** (159 counties x 27 years =
   4,293 rows); ``tract_geoid`` NULL, no state row (pool with
   ``pooled_rates``). Every county has a row every year; zeros are real.
2. **Year and as-of date.** Year Y (2000-2025) is the designations in effect
   on December 31 of Y; 2026 is the file's build date (HRSA's ``Data
   Warehouse Record Create Date``, 2026-10-23 08:55:57.913, one value in the
   file), i.e. HRSA's current list. In effect on D: designated on or before D
   and not withdrawn on or before D; ``Proposed For Withdrawal`` (one
   designation, Houston Service Area 07925) is still designated. MUA/Ps have
   no expiry; the run checks that the dates reproduce HRSA's current status
   on the build date exactly (``_shortage.check_status_matches_dates``: 168
   Designated + 1 Proposed For Withdrawal in effect, 21 Withdrawn with a
   withdrawal date on or before it, after decision 9). No Georgia component
   flags a break in designation (checked).
3. **Designation kinds** (``KIND_MAP``): geographic = Medically Underserved
   Area and its governor's exception (MUA, MUA-GE: the whole population of an
   area); population = Medically Underserved Population and its governor's
   exception (MUP, MUP-GE: a group in an area). MUA/P has no facility
   designations, so there is no facility tier or count (the helper's
   ``facilities=False`` / ``facility=None``). Components: Single County,
   Census Tract, County Subdivision (``COMPONENT_MAP``; code lengths 5 / 11 /
   10, each starting with its county FIPS, checked).
4. **The share counts geographic designations only.** A whole-county
   geographic designation makes the share 1. Tract and county-subdivision
   designations are weighted by 2020 Census population, each resident once
   (``_shortage.union_population``), in the county of the 2020 block. HRSA's
   designation population is never used. Population designations show only
   in the status and the counts.
5. **Tract vintage per designation** (``_shortage.designation_tract_vintage``):
   a designation with any 2010-only tract code is read entirely as 2010
   tracts (through the block relationship file); one with a 2020-only code as
   2020 tracts. In effect on the build date: 25 designations on 2010 tracts
   (221 tract components, 51 of them 2010-only codes) of 240 tract
   components; one on 2020 tracts (Houston Service Area 1136509211,
   designated 2026-07-17). Three withdrawn designations with only codes valid
   in both vintages ended before 2020 and are read as 2010 by rule.
   **Ambiguous vintage (pinned, ``AMBIGUOUS_VINTAGE_DESIGNATIONS``):** seven
   designations in effect now list only codes valid in both 2010 and 2020
   (Dougherty 00731, 00732, 00733; Muscogee 00737; Chatham 00744; Richmond
   00745; Ware 00750, all designated in 1994 and never updated since). They
   are read as **2010 tracts**, not 2020 as the relationship report's
   per-code rule would, because every other Georgia designation made before
   2026 that names any vintage-specific code names 2010-only codes (22
   designations, 20 in effect since 2000, none with a 2020-only code),
   including their same-day siblings (Fulton 00719 and Clarke 00722,
   1994-05-11; Ware 00751, the same name and date as 00750; Houston 00735),
   and those siblings' update dates
   are also 1994: HRSA re-coded the old designations' tracts to 2010 tracts
   without touching the update date, and nothing shows a 2020 re-coding. The
   choice matters little: read as 2020 tracts, only Muscogee 00737 changes,
   by 27 residents (15,747 against 15,720; pinned in
   ``AMBIGUOUS_READING_DIFFERENCE``, the readings in the manifest).
6. **County subdivisions are weighted like tracts**
   (``_shortage.read_block_county_subdivisions``): all 22 Georgia subdivision
   components (15 designations, all geographic MUAs, all in effect on some
   as-of date) are weighted; HRSA's 10-digit codes are read as 2020 census
   county divisions (a code that is not one stops the run). Cross-checked:
   Yorkville/Buchanan Service Area (00726, Buchanan CCD) covers 7,731
   residents, the CCD's published 2020 count; Chatham Service Area (00744,
   one 1:1 tract) covers 4,242, the tract's ``population_2020``.
7. **Coverage status** (``coverage_status``, outside the grain): the widest
   designation in the county: ``whole_county`` (a geographic designation of
   the whole county, or parts naming every resident: no such row),
   ``whole_county_population_group``, ``part_of_county``, ``none``. The
   population tier's label is ``whole_county_population_group``, not HPSA's
   ``whole_county_low_income``: MUP population types are low income (LI),
   "Other" (Gwinnett's governor's exception) and, on three withdrawn 2007
   MUPs, HRSA's area type (TRC), so "low income" is not true by type. In the
   gold every row with this status is a low-income MUP (82 rows of LI MUPs
   and Early County 2007-2011, "Low Inc - Early County", typed TRC), which
   the column description says; a guard stops the run on any other
   whole-county MUP not typed low income
   (``WHOLE_COUNTY_MUPS_NOT_TYPED_LOW_INCOME``: 07560 and the always
   outranked Charlton 07567 and Jenkins 07599). Latest year: 119 / 7 / 24 /
   9 (pinned).
8. **IMU score** (``min_imu_score``): HRSA's file holds each designation's
   current IMU only, set when it was designated or last updated (lower is
   more underserved; 62.0 or less qualifies). The score is the lowest among
   the designations behind the status (whole-county geographic ones for
   ``whole_county``, whole-county population ones for the population tier,
   tract and subdivision ones for ``part_of_county``), left out for governor's
   exceptions (HRSA shows 0.00 for both Georgia ones: Southeast Gainesville
   00715 and Gwinnett Governor 00642). Unlike HPSA scores (re-scored often,
   so ``max_hpsa_score`` is latest-year only), an MUA's record is unchanged
   since its ``MUA/P Update Date``, so its score held on every as-of date on
   or after that date; the score is shown for a year only when every scored
   designation behind the status was last updated on or before the year's
   as-of date, else NULL. A later-withdrawn designation is always NULL (its
   withdrawal is its last update). Scored rows: 93 in 2000 rising to 148 in
   2026 (the 2 left in 2026 are Hall and Gwinnett, governor's exceptions
   only). The IMU inputs (poverty, 65+, infant mortality, providers) are NULL
   on most rows and stay in bronze.
9. **Undated withdrawals are dated by their update date.** Five withdrawn
   Georgia designations (all geographic MUAs) have no withdrawal date. Every
   dated withdrawal in the file, 487 nationally and all 16 in Georgia, has
   ``MUA/P Update Date`` equal to its withdrawal date (a withdrawal is the
   record's last update; checked for Georgia every run), and three of the
   five update dates are the designation dates of replacements in the same
   county (DeKalb 00720 / 00721 on 2000-08-17, when South Decatur 06145 was
   designated; Chatham 00730 on 2000-09-13, the Northwest Savannah low-income
   MUP 06155; Early 00630 on 2007-03-12, two weeks after the Early low-income
   MUP 07560). So the update date is taken as the withdrawal date (pinned,
   ``UNDATED_WITHDRAWALS``; recorded as reclassified). Effect: Early County is
   ``whole_county`` 2000-2006 (dropping the designation instead, the HPSA
   rule for undated facility withdrawals, would make it ``none``), and
   Chatham's Rockdale Service Area tract (00746, 3,899 residents) counts in
   2000-2004; the other three ended in 2000 before December 31, no effect.
10. **Designation counts by kind** (``num_*_designations``): designations in
    effect with any component in the county; the one multi-county
    designation counts in each county, so they are ``non_additive`` across
    counties.
11. **Georgia filter on the component's county FIPS**, not the primary state
    (docs C1): Georgia designation South Columbus Service Area (00714) also
    lists a Russell County, Alabama tract (01113030800), dropped and recorded
    as filtered (pinned). No other state's designation has a Georgia
    component.
12. **No stray components.** The HPSA file's pattern (a distant rural
    county's every tract listed under an urban tract designation) does not
    occur: among tract and subdivision designations in effect since 2000 only
    one spans two counties, Low Income - Southwest Atlanta (07910, MUP,
    2013-), whose Clayton component is the Hartsfield-Jackson airport tract
    13063980000 (no residents in 2020) beside the Fulton airport tract
    13121980000 it also lists: adjacent and the same airport, so kept and
    pinned (``MULTI_COUNTY_PART_DESIGNATIONS``). Its effect: Clayton is
    ``part_of_county`` from 2013 with a share of 0 (said in the
    coverage_status description and ``limitations``). Any other
    multi-county designation stops the run.

Reading: ``read_bronze_file(infer_schema_length=0, return_loss=True)`` (all
strings; header pinned exactly; read loss stops the run); the census
reference files through ``_shortage``. ISO dates are parsed strictly and
checked against their text copies; the IMU is cast strictly and checked
(governor's exceptions exactly 0, every other designation above 0 and at
most 62.0). HRSA marks no suppression, so a value that does not parse is a
source change and stops the run. Peak memory about 0.8 GB.

Dedup tie-break: a documented no-op. Each county and year is built once from
the full grid (the collision guard and the grain-uniqueness check confirm);
``sort_col="num_population"`` would keep the larger population if a key ever
repeated.

§4b masks: none. Every share is built from whole-number populations and lies
in [0, 1]; IMU scores are checked at read time.

Quality checks authored (§15b): the share as covered / population, never
NULL; whole-county status means share 1; each status's implied counts; a
positive share needs a geographic designation; covered within population;
one population per county summing to the 2020 Census count every year; a
complete grid (159 counties x every year 2000-2026); the score set only
behind a designating status and within (0, 62]; ``tract_geoid`` always NULL;
counts never NULL; no year before 2000.

Usage:
    uv run python -m src.etl.health.hrsa.mua_designations.transform
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from pathlib import Path

import polars as pl

from src.etl.health.hrsa import _shortage
from src.etl.health.hrsa.download import CITATION, DOWNLOAD_PAGE, MUA_FILES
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

TOPIC = "mua_designations"
BRONZE_DIR = Path("data/bronze/health/hrsa/mua_designations")
GOLD_DIR = Path("data/gold/health/mua_designations")

FIRST_YEAR = _shortage.FIRST_YEAR  # 2000, the health domain floor
BUILD_DATE = date(2026, 10, 23)  # HRSA's file build date (pinned; checked)
BUILD_STAMP = "2026-10-23 08:55:57.913"  # Data Warehouse Record Create Date
LATEST_YEAR = BUILD_DATE.year
NUM_YEARS = LATEST_YEAR - FIRST_YEAR + 1
NUM_COUNTIES = _shortage.NUM_GEORGIA_COUNTIES
GEORGIA_POPULATION = _shortage.GEORGIA_POPULATION_2020
GEORGIA_PREFIX = _shortage.GEORGIA_STATE_FIPS

DATA_FILE = "MUA_DET.csv"
DICTIONARY_FILE = "MUA_DATAMART_METADATA.XLSX"
DOC_FILES = frozenset({"_provenance.md", "bronze-data-structure.md"})

# =============================================================================
# 2. Source columns (header pinned exactly)
# =============================================================================

COL_ID = "MUA/P ID"
COL_CODE = "MUA/P Area Code"
COL_TYPE_CODE = "Designation Type Code"
COL_TYPE = "Designation Type"
COL_STATUS_CODE = "MUA/P Status Code"
COL_STATUS = "MUA/P Status Description"
COL_START = "Designation Date"
COL_START_TEXT = "MUA/P Designation Date String"
COL_UPDATE = "MUA/P Update Date"
COL_UPDATE_TEXT = "MUA/P Update Date String"
COL_END = "Medically Underserved Area/Population (MUA/P) Withdrawal Date"
COL_END_TEXT = f"{COL_END} in Text Format"
COL_BREAK = "Break in Designation"
COL_IMU = "IMU Score"
COL_POP_TYPE_CODE = "MUA/P Population Type Code"
COL_POP_TYPE = "Population Type"
_COMPONENT = "Medically Underserved Area/Population (MUA/P) Component Geographic Type"
COL_COMPONENT_CODE = f"{_COMPONENT} Code"
COL_COMPONENT = f"{_COMPONENT} Description"
COL_COUNTY = "State and County Federal Information Processing Standard Code"
COL_PRIMARY_STATE = "Primary State Abbreviation"
COL_BUILD = "Data Warehouse Record Create Date"
DATE_FORMAT = "%Y-%m-%d"
_MUAP = "Medically Underserved Area/Population (MUA/P)"
_POVERTY = (
    "Percent of Population with Incomes at or Below 100 Percent of the U.S. "
    "Federal Poverty Level"
)

# The served header (63 columns), in order.
HEADER = [
    COL_ID, COL_CODE, "MUA/P Service Area Name", COL_TYPE_CODE, COL_TYPE,
    COL_STATUS_CODE, COL_STATUS, COL_START, COL_START_TEXT, COL_UPDATE,
    COL_UPDATE_TEXT, COL_END, COL_END_TEXT, COL_BREAK, COL_IMU,
    COL_POP_TYPE_CODE, COL_POP_TYPE, f"{_MUAP} Metropolitan Indicator",
    f"{_MUAP} Metropolitan Description", f"{_MUAP} Component Geographic Name",
    COL_COMPONENT_CODE, COL_COMPONENT, "HHS Region Code", "HHS Region Name",
    "State FIPS Code", "State Name", "State Abbreviation", COL_COUNTY,
    "County or County Equivalent Federal Information Processing Standard Code",
    "Complete County Name", "County Equivalent Name", "County Description",
    "County Subdivision Name", "County Subdivision FIPS Code", "Census Tract",
    "Rural Status Code", "Rural Status Description",
    "U.S. - Mexico Border 100 Kilometer Indicator",
    "U.S. - Mexico Border County Indicator", _POVERTY,
    f"{_POVERTY} Index of Medical Underservice Score",
    "Percentage of Population Age 65 and Over",
    "Percentage of Population Age 65 and Over IMU Score",
    "Infant Mortality Rate", "Infant Mortality Rate IMU Score",
    f"Designation Population in a {_MUAP}",
    f"{_MUAP} Total Resident Civilian Population",
    "Providers per 1000 Population", "Ratio of Providers per 1000 Population",
    "Ratio of Providers per 1000 Population IMU Score",
    "Primary HHS Region Code", "Primary HHS Region Name",
    "Primary State FIPS Code", COL_PRIMARY_STATE, "Primary State Name",
    "Common Region Code", "Common Region Name", "Common State Name",
    "Common State Abbreviation", "Common State FIPS Code",
    "Common State County FIPS Code", "Common County Name", COL_BUILD,
]  # fmt: skip
USED_COLUMNS = [
    COL_ID, COL_CODE, COL_TYPE_CODE, COL_TYPE, COL_STATUS_CODE, COL_STATUS,
    COL_START, COL_START_TEXT, COL_UPDATE, COL_UPDATE_TEXT, COL_END,
    COL_END_TEXT, COL_BREAK, COL_IMU, COL_POP_TYPE_CODE, COL_POP_TYPE,
    COL_COMPONENT_CODE, COL_COMPONENT, COL_COUNTY, COL_PRIMARY_STATE,
]  # fmt: skip
NULLABLE_USED = {COL_END, COL_END_TEXT}

# =============================================================================
# 3. Categorical maps (HRSA's national vocabulary in the file)
# =============================================================================

GEOGRAPHIC, POPULATION = "geographic", "population"
KIND_MAP = {
    "Medically Underserved Area": GEOGRAPHIC,
    "Medically Underserved Area-Governor's Exception": GEOGRAPHIC,
    "Medically Underserved Population": POPULATION,
    "Medically Underserved Population-Governor's Exception": POPULATION,
}
# Type code -> type description (checked pairwise); the governor's exceptions
# carry no IMU score (HRSA shows 0.00).
TYPE_CODES = {
    "MUA": "Medically Underserved Area",
    "MUA-GE": "Medically Underserved Area-Governor's Exception",
    "MUP": "Medically Underserved Population",
    "MUP-GE": "Medically Underserved Population-Governor's Exception",
}
GOVERNORS_EXCEPTION = frozenset({"MUA-GE", "MUP-GE"})
COUNTY, TRACT, CSD = "county", "tract", "county_subdivision"
COMPONENT_MAP = {
    "Single County": COUNTY,
    "Census Tract": TRACT,
    "County Subdivision": CSD,
}
COMPONENT_CODES = {
    "SCTY": "Single County",
    "CT": "Census Tract",
    "CSD": "County Subdivision",
}
CODE_LENGTH = {COUNTY: 5, TRACT: 11, CSD: 10}
STATUS_CODES = {"D": "Designated", "P": "Proposed For Withdrawal", "W": "Withdrawn"}
POPULATION_TYPE_CODES = {
    "TRC": "Medically Underserved Area",
    "LI": "MUP Low Income",
    "Other": "MUP Other Population",
}
ACTIVE_STATUSES = {"Designated", "Proposed For Withdrawal"}
WITHDRAWN = "Withdrawn"
NO_BREAK = "N"
LOW_INCOME_TYPE = "MUP Low Income"  # MUA/P Population Type of low-income MUPs

# Coverage status: MUA/P has no facility designations, so no facilities tier.
# The population tier covers every MUP population type (low income, "other",
# and three withdrawn MUPs HRSA labels with the area population type).
POPULATION_TIER = "whole_county_population_group"
STATUS_VALUES = _shortage.coverage_statuses(POPULATION_TIER, facilities=False)
WHOLE, PART = _shortage.TIER_WHOLE_GEOGRAPHIC, _shortage.TIER_PART
SCORE_TIERS = (WHOLE, POPULATION_TIER, PART)
IMU_QUALIFYING_MAX = 62.0  # an IMU of 62.0 or less qualifies (HRSA)

# =============================================================================
# 4. Gold schema
# =============================================================================

KEY_METRIC = "pct_population_in_geographic_mua"
NUMERATOR = "num_population_in_geographic_mua"
DENOMINATOR = "num_population"
COUNT_COLUMNS = {
    GEOGRAPHIC: "num_geographic_designations",
    POPULATION: "num_population_designations",
}
SCORE = "min_imu_score"
METRIC_COLUMNS = [NUMERATOR, DENOMINATOR, KEY_METRIC, *COUNT_COLUMNS.values(), SCORE]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "coverage_status",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "coverage_status": pl.Utf8,
    NUMERATOR: pl.Int64,
    DENOMINATOR: pl.Int64,
    KEY_METRIC: pl.Float64,
    **{c: pl.Int64 for c in COUNT_COLUMNS.values()},
    SCORE: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid"]
DEDUP_KEYS = {"county": ["year", "county_fips"]}
SHARE_TOLERANCE = 1e-9

# =============================================================================
# 5. Pins (figures the prose quotes; a re-pull that changes them stops the run)
# =============================================================================

# Withdrawn Georgia designations with no withdrawal date -> HRSA's last update
# date, read as the withdrawal date (decision 9): every dated withdrawal in the
# file (487 nationally, 16 in Georgia) was last updated on its withdrawal date.
UNDATED_WITHDRAWALS: dict[str, date] = {
    "00630": date(2007, 3, 12),  # Early County (whole county), MUA since 1978
    "00720": date(2000, 8, 17),  # DeKalb, 3 tracts, MUA since 1994
    "00721": date(2000, 8, 17),  # DeKalb, 1 tract, MUA since 1994
    "00730": date(2000, 9, 13),  # Chatham, 16 tracts, MUA since 1994
    "00746": date(2005, 1, 11),  # Chatham "Rockdale Service Area", 1 tract
}
# Components of Georgia designations lying outside Georgia (dropped): South
# Columbus Service Area's Russell County, Alabama tract (decision 11).
OUTSIDE_GEORGIA_COMPONENTS = {("00714", "01113030800")}
# Designations in effect on the build date whose tract codes are all valid in
# both vintages, read as 2010 tracts (decision 5).
AMBIGUOUS_VINTAGE_DESIGNATIONS = {
    "00731", "00732", "00733", "00737", "00744", "00745", "00750",
}  # fmt: skip
AMBIGUOUS_VINTAGE = _shortage.VINTAGE_2010
# Residents the 2020 reading would add, per ambiguous designation (rounded;
# 0 for the others): the choice moves only Muscogee's share.
AMBIGUOUS_READING_DIFFERENCE = {"00737": 27}
# In effect on the build date: (designations on 2010 tracts, their tract
# components, 2010-only codes among them, all tract components in effect,
# designations on 2020 tracts).
VINTAGE_PINS = (25, 221, 51, 240, 1)
# A 1:1 tract (same code and land in both vintages) covers exactly the tracts
# dimension's population_2020: Chatham Service Area, tract 13051010200.
CROSS_CHECK_TRACT = ("00744", 4_242)
# A single-subdivision designation covers exactly the CCD's published 2020
# count: Yorkville/Buchanan Service Area, Buchanan CCD 1314390450 (Haralson).
CSD_CROSS_CHECK = ("00726", 7_731)
# Georgia subdivision components in the file (all weighted) and the
# subdivision designations in effect on an as-of date (all geographic MUAs).
NUM_SUBDIVISION_COMPONENTS = 22
SUBDIVISION_DESIGNATIONS_IN_EFFECT = {
    "00718", "00723", "00724", "00725", "00726", "00738", "00740", "00741",
    "00742", "00743", "00747", "00748", "00752", "00753", "00754",
}  # fmt: skip
# Tract or subdivision designations in effect since 2000 spanning two
# counties: Low Income - Southwest Atlanta, whose Clayton part is the airport
# tract 13063980000 beside Fulton's 13121980000 (decision 12). Another stops
# the run.
MULTI_COUNTY_PART_DESIGNATIONS = {"07910"}
# Whole-county population designations in effect since 2000 whose population
# type is not low income: three withdrawn 2007 MUPs HRSA types as areas
# (Charlton 07567 and Jenkins 07599, always outranked by a whole-county MUA;
# "Low Inc - Early County" 07560). Another stops the run, since the status
# description says the whole-county groups are low-income residents.
WHOLE_COUNTY_MUPS_NOT_TYPED_LOW_INCOME = {"07560", "07567", "07599"}
# Designations in effect on the build date, and how many date from 1978 and
# from 1994 (limitations).
DESIGNATION_ERAS = {"in_effect": 169, "1978": 106, "1994": 24}
# Latest-year status counts (whole, population group, part, none).
DOCUMENTED_STATUS = (119, 7, 24, 9)
# Latest-year partial shares, rounded to 4 places, by county.
DOCUMENTED_PARTIAL = {
    "13009": 0.7011,  # Baldwin
    "13047": 0.11,  # Catoosa
    "13051": 0.0144,  # Chatham
    "13057": 0.1273,  # Cherokee
    "13059": 0.2129,  # Clarke
    "13073": 0.1102,  # Columbia
    "13077": 0.9236,  # Coweta
    "13089": 0.058,  # DeKalb
    "13095": 0.3788,  # Dougherty
    "13121": 0.1297,  # Fulton
    "13139": 0.2562,  # Hall
    "13143": 0.2584,  # Haralson
    "13153": 0.2553,  # Houston
    "13157": 0.7789,  # Jackson
    "13171": 0.3881,  # Lamar
    "13185": 0.1871,  # Lowndes
    "13215": 0.3908,  # Muscogee
    "13245": 0.0436,  # Richmond
    "13285": 0.1724,  # Troup
    "13293": 0.1814,  # Upson
    "13299": 0.4779,  # Ware
}
# Georgia's pooled latest-year share (percent, 2 places), and its range over
# all years (limitations).
DOCUMENTED_GEORGIA = 37.61
GEORGIA_RANGE = (37.16, 37.74)  # lowest and highest year, 2 places

# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================

_SCORED = f"('{WHOLE}', '{POPULATION_TIER}', '{PART}')"
_GEO, _POP = (COUNT_COLUMNS[k] for k in (GEOGRAPHIC, POPULATION))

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
            f"coverage_status {WHOLE} means a geographic designation of the "
            f"whole county: {KEY_METRIC} is exactly 1, {NUMERATOR} equals "
            f"{DENOMINATOR}, and {_GEO} is at least 1."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE coverage_status = '{WHOLE}'"
            f" AND ({KEY_METRIC} IS DISTINCT FROM 1.0 OR {NUMERATOR} IS DISTINCT"
            f" FROM {DENOMINATOR} OR {_GEO} < 1)"
        ),
        "mustBe": 0,
    },
    {
        "name": "status_matches_designation_counts",
        "description": (
            f"none: no designation and a share of 0; {POPULATION_TIER}: {_POP} "
            f"at least 1; {PART}: {_GEO} or {_POP} at least 1 and a share "
            "below 1. There is no facility tier (MUA/P has no facility "
            "designations)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            f" (coverage_status = 'none' AND ({_GEO} + {_POP} <> 0 OR"
            f" {KEY_METRIC} <> 0))"
            f" OR (coverage_status = '{POPULATION_TIER}' AND {_POP} < 1)"
            f" OR (coverage_status = '{PART}' AND ({_GEO} + {_POP} < 1"
            f" OR {KEY_METRIC} >= 1))"
        ),
        "mustBe": 0,
    },
    {
        "name": "positive_share_needs_geographic_designation",
        "description": (
            f"A {KEY_METRIC} above 0 needs at least one geographic designation "
            f"in effect in the county ({_GEO} >= 1): population-group "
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
            f"{GEORGIA_POPULATION:,}, in every year."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT county_fips FROM {object}"
            f" GROUP BY county_fips HAVING MIN({DENOMINATOR}) <>"
            f" MAX({DENOMINATOR}))) + (SELECT COUNT(*) FROM (SELECT year FROM"
            f" {{object}} GROUP BY year HAVING SUM({DENOMINATOR}) <>"
            f" {GEORGIA_POPULATION}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "complete_grid",
        "description": (
            f"Every year {FIRST_YEAR}-{LATEST_YEAR} has {NUM_COUNTIES} county "
            "rows and nothing else: a county with no designation has a row with "
            "zeros."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT year FROM {object} GROUP BY"
            f" year HAVING COUNT(DISTINCT county_fips) <> {NUM_COUNTIES} OR"
            f" COUNT(*) <> {NUM_COUNTIES})) + ABS((SELECT COUNT(DISTINCT year)"
            f" FROM {{object}}) - {NUM_YEARS}) + (SELECT COUNT(*) FROM"
            f" {{object}} WHERE year < {FIRST_YEAR} OR year > {LATEST_YEAR}"
            " OR county_fips IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "score_only_behind_a_status",
        "description": (
            f"{SCORE} is set only where the coverage status names designations "
            f"({WHOLE}, {POPULATION_TIER}, {PART}), never for none; when set "
            f"it qualifies: above 0 and at most {IMU_QUALIFYING_MAX} (governor's "
            "exceptions, which have no score, are left out)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {SCORE} IS NOT NULL AND"
            f" (coverage_status NOT IN {_SCORED} OR {SCORE} <= 0 OR {SCORE} >"
            f" {IMU_QUALIFYING_MAX})"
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
            f"{DENOMINATOR} and the two designation counts are never NULL (0 "
            "where the county has none)."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {DENOMINATOR} IS NULL OR"
            f" {_GEO} IS NULL OR {_POP} IS NULL"
        ),
        "mustBe": 0,
    },
]

# =============================================================================
# 7. Contract prose
# =============================================================================

_BUILD_TEXT = f"{BUILD_DATE:%B} {BUILD_DATE.day}, {BUILD_DATE.year}"
_ERA_COUNT = DESIGNATION_ERAS["1978"] + DESIGNATION_ERAS["1994"]

DESCRIPTION = (
    "How much of each Georgia county is a Medically Underserved Area (MUA), "
    f"each year from {FIRST_YEAR}, from HRSA's designation file: the share of "
    "the county's residents (2020 Census) living in a geographic MUA, our "
    "calculation, with the county's coverage status (whole county; whole "
    "county for a population group only, a Medically Underserved Population "
    "or MUP; part of the county; none), the number of area and "
    "population-group designations, and the lowest Index of Medical "
    "Underservice (IMU) score behind the status. HRSA uses MUA/P designations "
    "to decide where Health Center Program (community health center) grants "
    "can go. Past years are rebuilt from designation and withdrawal dates."
)

YEAR_MEANING = (
    f"year Y ({FIRST_YEAR}-{LATEST_YEAR - 1}) gives the Medically Underserved "
    "Area and Population designations in effect on December 31 of Y, rebuilt "
    "from HRSA's designation and withdrawal dates; "
    f"{LATEST_YEAR} gives those in effect on {_BUILD_TEXT}, the date HRSA built "
    f"the file (its current list), so {LATEST_YEAR} is not a full year. Every "
    "year counts 2020 Census residents and each designation's current list of "
    "areas; an IMU score shows only from its designation's last update on."
)

_VINTAGE_TEXT = (
    "Some designations still list 2010 census tracts. A designation with any "
    "tract code that is a 2010 tract and not a 2020 tract is read entirely as "
    "2010 tracts, whose 2020 Census residents come from the Census Bureau's "
    "2010-to-2020 block relationship file (a 2020 block split between 2010 "
    "tracts is split by land area). Seven 1994 designations list only codes "
    "valid in both 2010 and 2020; they are read as 2010 tracts too, like the "
    "other designations of their time (read as 2020 tracts, Muscogee would "
    f"gain {AMBIGUOUS_READING_DIFFERENCE['00737']} residents). One "
    "designation, from 2026, uses 2020 tracts."
)

LIMITATIONS = (
    "Our calculation, not an HRSA figure: the share of a county's residents "
    "(2020 Census) in a geographic Medically Underserved Area (MUA), rebuilt "
    "yearly from HRSA's designation and withdrawal dates. It counts "
    "geographic designations only (population-group MUPs show in "
    "coverage_status) and is not a count of designations. MUAs are "
    "designated once on an Index of Medical Underservice (IMU) score of 62 "
    f"or less and rarely re-scored: {_ERA_COUNT} of the "
    f"{DESIGNATION_ERAS['in_effect']} in effect in {LATEST_YEAR} date from "
    "1978 or 1994. "
    + _shortage.share_method_text("MUA")
    + " "
    + _VINTAGE_TEXT
    + " "
    + _shortage.history_text(BUILD_DATE, "designation")
    + " "
    + _shortage.subdivision_text()
    + " Five withdrawn designations have no withdrawal date; we date each "
    "withdrawal by HRSA's last update of the record (every dated withdrawal "
    "in the file was last updated on its withdrawal date), which keeps Early "
    "County wholly designated through 2006 and a Chatham tract through 2004. "
    "A Georgia designation's Alabama tract (South Columbus Service Area, "
    f"Russell County) is left out. {SCORE} is the lowest IMU score (lower is "
    "more underserved) among the designations behind coverage_status, set "
    "when each was designated or last updated from the data of that time "
    "(most in 1978 or 1994), so it is not a current measure. It shows only "
    "in years on or after every one of those designations' last update "
    "(HRSA's file holds no earlier score), and governor's exceptions have no "
    "score. Clayton County's part_of_county status from 2013 rests only on "
    "the Hartsfield-Jackson airport tract, which has no residents, listed in "
    "a Fulton low-income designation. Georgia's pooled share stays between "
    f"{GEORGIA_RANGE[0]}% and {GEORGIA_RANGE[1]}% in every year. A "
    "designation covering several counties "
    "counts in each county's designation counts: never add counts across "
    "counties."
)

USAGE = (
    "Star-schema fact table at county grain (tract_geoid always NULL), one row "
    f"per county and year {FIRST_YEAR}-{LATEST_YEAR}. Join the counties "
    f"dimension on county_fips. {KEY_METRIC} is the headline; coverage_status "
    "says whether the whole county, a population group across the whole "
    "county, part of it, or none of it is designated. For several counties, "
    f"pool as SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one year, never an "
    "average of shares; never sum the designation counts across counties (a "
    f"multi-county designation counts in each). {SCORE}: lower is more "
    "underserved; NULL where the year's score is not in HRSA's file. Read "
    "directly with DuckDB over Parquet."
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
]

EXAMPLE_QUERIES = [
    {
        "description": (
            "Every county's coverage in the latest year, highest share first"
        ),
        "query": (
            f"SELECT * FROM {TOPIC} WHERE year = {LATEST_YEAR}"
            f" ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": (
            "Georgia's share of residents in a geographic MUA by year (pooled "
            "over counties)"
        ),
        "query": (
            f"SELECT year, SUM({NUMERATOR})::DOUBLE / SUM({DENOMINATOR}) AS"
            f" share FROM {TOPIC} GROUP BY year ORDER BY year"
        ),
    },
    {
        "description": "Fulton County's status over time",
        "query": (
            f"SELECT year, coverage_status, {KEY_METRIC}, {SCORE} FROM {TOPIC}"
            " WHERE county_fips = '13121' ORDER BY year"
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
            "Georgia county has a row every year."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": "Always NULL: this table has county rows only.",
        "null_meaning": "County row: the table has no tract rows.",
    },
    {
        "name": "coverage_status",
        "type": "string",
        "nullable": False,
        "exclude_from_grain": True,
        "validValues": STATUS_VALUES,
        "example": WHOLE,
        "label": "Coverage Status",
        "short_description": (
            "Whether the whole county, a population group across it, part of "
            "it, or none of it is designated."
        ),
        "description": (
            "The widest kind of designation in effect in the county, first that "
            f"applies: {WHOLE} (a Medically Underserved Area, or a governor's "
            f"exception area, covering the whole county); {POPULATION_TIER} (a "
            "Medically Underserved Population covering a group of the whole "
            "county's residents: in Georgia always low-income residents); "
            f"{PART} (area or population designations of some census tracts or "
            "county subdivisions: the share is 0 where only population ones "
            "apply, as in Gwinnett, and Clayton's status from 2013 rests only "
            "on the airport tract, which has no residents); none. MUA/P has no "
            "facility designations. An attribute of the row, not part of its "
            "key. Population-group designations show here, not in the share."
        ),
    },
    {
        "name": NUMERATOR,
        "type": "int64",
        "unit": "count",
        "label": "Residents in a Geographic MUA",
        "example": 138390,
        "description": (
            "Residents (2020 Census) living in a geographic Medically "
            "Underserved Area in effect in the county: the whole county "
            "population for a whole-county designation, otherwise the residents "
            "of the covered census tracts (2010 or 2020 tracts, through 2020 "
            "blocks) and county subdivisions (2020 census county divisions), "
            "each counted once and rounded to a whole person. Our calculation; "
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
            f"every year; Georgia {GEORGIA_POPULATION:,}. The denominator of "
            f"{KEY_METRIC}."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Share of Residents in a Geographic MUA",
        "example": 0.1297,
        "short_description": (
            "Share of the county's residents living in a geographic Medically "
            "Underserved Area."
        ),
        "description": (
            "Share of the county's residents (2020 Census) living in a "
            "geographic Medically Underserved Area (including governor's "
            "exception areas) in effect at the year's as-of date: our "
            f"calculation, {NUMERATOR} / {DENOMINATOR}, on the 0-1 scale "
            "(0.1297 = 12.97%). 1 for a county wholly designated; between 0 and "
            "1 where some tracts or county subdivisions are; 0 where none is, "
            "including counties designated only for a population group (see "
            f"coverage_status). {LATEST_YEAR}, Georgia pooled: "
            f"{DOCUMENTED_GEORGIA}%. For several counties, pool as "
            f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one year."
        ),
    },
    {
        "name": COUNT_COLUMNS[GEOGRAPHIC],
        "type": "int64",
        "unit": "count",
        "label": "Area Designations",
        "example": 1,
        "description": (
            "Medically Underserved Areas (including governor's exception "
            "areas) in effect with any area in the county. Detail only: a "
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
            "Medically Underserved Populations in effect with any area in the "
            "county: in Georgia, low-income residents, apart from Gwinnett's "
            "governor's exception for another group (and three withdrawn 2007 "
            "county MUPs HRSA types as areas). Detail only; a designation "
            "spanning several counties counts in each."
        ),
    },
    {
        "name": SCORE,
        "type": "float64",
        "unit": "score",
        "value_min": 0,
        "value_max": 100,
        "label": "Lowest IMU Score",
        "example": 56.7,
        "null_meaning": (
            "coverage_status none; only governor's exceptions behind the "
            "status (they have no IMU score; HRSA shows 0); or a designation "
            "behind the status was last updated after the year's as-of date, "
            "so its score then is not in HRSA's file (always the case for a "
            "designation later withdrawn: the withdrawal is its last update)."
        ),
        "description": (
            "The lowest Index of Medical Underservice score (0-100; 62 or "
            "less qualifies; lower is more underserved) among the designations "
            "behind the coverage status: the whole-county area ones, the "
            "whole-county population ones, or the tract and subdivision ones. "
            "HRSA sets the score when it designates (or updates) an area from "
            "the poverty, age 65+, infant mortality and primary care provider "
            "data of that time, mostly 1978 or 1994 in Georgia, so it is not a "
            "current measure. Shown only for years on or after the last update "
            "of every designation behind the status."
        ),
    },
]

# =============================================================================
# 8. Bronze read
# =============================================================================


def check_bronze_files() -> None:
    """Stop unless the directory holds exactly the expected files."""
    found = {p.name for p in BRONZE_DIR.iterdir() if p.is_file()}
    expected = {DATA_FILE, DICTIONARY_FILE} | DOC_FILES
    if found != expected or set(MUA_FILES) != expected - DOC_FILES:
        raise ValueError(
            f"Unexpected bronze files: extra {sorted(found - expected)}, missing "
            f"{sorted(expected - found)}"
        )


def _record_map(manifest, column, mapping, bronze, gold) -> None:
    manifest.record_categorical(
        column=column, map_dict=mapping, bronze_series=bronze, gold_series=gold
    )
    unmapped = bronze.filter(gold.is_null()).drop_nulls().unique().to_list()
    if unmapped:
        raise ValueError(f"{column}: unmapped values {unmapped}")


def _check_pairs(df: pl.DataFrame, code: str, text: str, pairs: dict) -> None:
    """Stop unless every (code, description) pair is the pinned one."""
    seen = df.select(code, text).unique().rows()
    wrong = [(c, t) for c, t in seen if pairs.get(c) != t]
    if wrong:
        raise ValueError(f"{code} / {text}: unexpected pairs {wrong}")


def read_raw(manifest: TransformManifest) -> pl.DataFrame:
    """The national file, every column a string, header and build pinned."""
    check_bronze_files()
    path = BRONZE_DIR / DATA_FILE
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    manifest.record_read_loss(
        LATEST_YEAR, path.name, loss["raw_rows"], loss["parsed_rows"]
    )
    if loss["parsed_rows"] < loss["raw_rows"]:
        raise ValueError(f"{path.name}: read loss {loss}")
    if df.columns != HEADER:
        raise ValueError(
            f"{path.name}: header differs: missing "
            f"{sorted(set(HEADER) - set(df.columns))}, extra "
            f"{sorted(set(df.columns) - set(HEADER))}"
        )
    manifest.record_file(path, LATEST_YEAR, "snapshot", df.height, df.columns)
    manifest.record_bronze(LATEST_YEAR, df.height)
    builds = df[COL_BUILD].unique().to_list()
    if builds != [BUILD_STAMP]:
        raise ValueError(f"{path.name}: build stamps {builds}, pinned {BUILD_STAMP}")
    return df


def filter_georgia(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia component rows: the component's county FIPS (docs C1).

    A designation counts for the Georgia county its component lies in, whatever
    its primary state; a Georgia designation's component in another state is
    dropped (pinned: South Columbus's Russell County, Alabama tract).
    """
    in_ga = pl.col(COL_COUNTY).str.starts_with(GEORGIA_PREFIX)
    ga_ids = df.filter(in_ga)[COL_ID].unique()
    outside = df.filter(~in_ga & pl.col(COL_ID).is_in(ga_ids.to_list()))
    found = set(outside.select(COL_ID, COL_CODE).rows())
    if found != OUTSIDE_GEORGIA_COMPONENTS:
        raise ValueError(
            f"Georgia designations' components outside Georgia changed: {found}, "
            f"pinned {OUTSIDE_GEORGIA_COMPONENTS}"
        )
    other_states = df.filter(~in_ga).height - outside.height
    manifest.record_filtered(LATEST_YEAR, other_states, "component_outside_georgia")
    manifest.record_filtered(
        LATEST_YEAR, outside.height, "georgia_designation_component_outside_georgia"
    )
    ga = df.filter(in_ga)
    manifest.add_note(
        "cross_state",
        {
            "georgia_designations_components_outside_georgia_dropped": outside.select(
                COL_ID, COL_CODE, COL_COUNTY, COL_STATUS
            ).to_dicts(),
            "other_states_designations_with_georgia_components": ga.filter(
                pl.col(COL_PRIMARY_STATE) != "GA"
            )
            .select(COL_ID, COL_PRIMARY_STATE, COL_COUNTY)
            .to_dicts(),
        },
    )
    return ga


def _parse_date(col: str) -> pl.Expr:
    return pl.col(col).str.strptime(pl.Date, DATE_FORMAT, strict=True)


def type_components(ga: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Typed Georgia components.

    Columns: ``mua_id``, ``kind``, ``type_code``, ``governors_exception``,
    ``component``, ``code``, ``county_fips``, ``status``, ``start``,
    ``updated``, ``end``, ``imu``, ``population_type``.
    """
    nulls = {c: ga[c].null_count() for c in USED_COLUMNS if c not in NULLABLE_USED}
    if any(nulls.values()):
        raise ValueError(f"NULL in used columns {nulls}")
    _check_pairs(ga, COL_TYPE_CODE, COL_TYPE, TYPE_CODES)
    _check_pairs(ga, COL_COMPONENT_CODE, COL_COMPONENT, COMPONENT_CODES)
    _check_pairs(ga, COL_STATUS_CODE, COL_STATUS, STATUS_CODES)
    _check_pairs(ga, COL_POP_TYPE_CODE, COL_POP_TYPE, POPULATION_TYPE_CODES)
    # The text copies of the dates must repeat the dates exactly.
    copies = {
        c: ga.filter(pl.col(c).ne_missing(pl.col(t))).height
        for c, t in (
            (COL_START, COL_START_TEXT),
            (COL_UPDATE, COL_UPDATE_TEXT),
            (COL_END, COL_END_TEXT),
        )
    }
    breaks = ga.filter(pl.col(COL_BREAK) != NO_BREAK).height
    if any(copies.values()) or breaks:
        raise ValueError(
            f"Date copies disagree {copies}, or {breaks} components flag a break "
            "in designation (the dates would not show the gap)"
        )
    out = ga.with_columns(
        pl.col(COL_TYPE).replace_strict(KIND_MAP, default=None).alias("kind"),
        pl.col(COL_COMPONENT)
        .replace_strict(COMPONENT_MAP, default=None)
        .alias("component"),
        _parse_date(COL_START).alias("start"),
        _parse_date(COL_UPDATE).alias("updated"),
        _parse_date(COL_END).alias("end"),
        pl.col(COL_IMU).cast(pl.Float64, strict=True).alias("imu"),
        pl.col(COL_TYPE_CODE)
        .is_in(sorted(GOVERNORS_EXCEPTION))
        .alias("governors_exception"),
    )
    _record_map(manifest, "designation_kind", KIND_MAP, out[COL_TYPE], out["kind"])
    _record_map(
        manifest, "component_type", COMPONENT_MAP, out[COL_COMPONENT], out["component"]
    )
    return out.select(
        pl.col(COL_ID).alias("mua_id"),
        "kind",
        pl.col(COL_TYPE_CODE).alias("type_code"),
        "governors_exception",
        "component",
        pl.col(COL_CODE).alias("code"),
        pl.col(COL_COUNTY).alias("county_fips"),
        pl.col(COL_STATUS).alias("status"),
        "start",
        "updated",
        "end",
        "imu",
        pl.col(COL_POP_TYPE).alias("population_type"),
    )


def check_components(df: pl.DataFrame) -> None:
    """Stop on fields varying within a designation, bad codes or scores."""
    fields = ("kind", "type_code", "status", "start", "updated", "end", "imu")
    per_id = df.group_by("mua_id").agg(
        *[pl.col(c).n_unique().alias(c) for c in (*fields, "population_type")]
    )
    multi = {c: per_id.filter(pl.col(c) > 1).height for c in per_id.columns[1:]}
    if any(multi.values()):
        raise ValueError(f"Designation fields vary across components {multi}")
    bad_code = df.filter(
        (
            pl.col("code").str.len_chars()
            != pl.col("component").replace_strict(CODE_LENGTH, return_dtype=pl.UInt32)
        )
        | ~pl.col("code").str.contains(r"^\d+$")
        | (pl.col("code").str.slice(0, 5) != pl.col("county_fips"))
    )
    if bad_code.height or df.group_by("mua_id", "code").len()["len"].max() > 1:
        raise ValueError(f"Malformed or repeated component codes {bad_code.head(5)}")
    # IMU: governor's exceptions carry 0.00 (no score); every other designation
    # qualifies (above 0, at most 62.0). Anything else is a source change.
    ge = pl.col("governors_exception")
    bad_imu = df.filter(
        (ge & (pl.col("imu") != 0))
        | (~ge & ((pl.col("imu") <= 0) | (pl.col("imu") > IMU_QUALIFYING_MAX)))
        | ((pl.col("imu") * 100).round(6) != (pl.col("imu") * 100).round(0))
    )
    if bad_imu.height:
        raise ValueError(f"IMU scores outside the expected pattern {bad_imu.head(5)}")


def date_undated_withdrawals(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Give withdrawn designations with no withdrawal date their update date.

    HRSA records a withdrawal as the designation's last update: every dated
    withdrawal (487 nationally, all 16 in Georgia) has update date =
    withdrawal date (checked here for Georgia). The five undated Georgia
    withdrawals are pinned with their update dates (decision 9).
    """
    withdrawn = df.filter(pl.col("status") == WITHDRAWN)
    dated = withdrawn.filter(pl.col("end").is_not_null())
    if dated.filter(pl.col("updated") != pl.col("end")).height:
        raise ValueError("A dated withdrawal was updated after its withdrawal date")
    undated = withdrawn.filter(pl.col("end").is_null())
    found = dict(undated.select("mua_id", "updated").unique().rows())
    if found != UNDATED_WITHDRAWALS:
        raise ValueError(
            f"Undated withdrawals changed: {found}, pinned {UNDATED_WITHDRAWALS}"
        )
    manifest.record_reclassified(
        LATEST_YEAR,
        undated.height,
        "withdrawal_date_from_update_date (withdrawn, no withdrawal date)",
    )
    manifest.add_note(
        "undated_withdrawals_dated_by_update",
        {
            "rule": (
                "A withdrawn designation with no withdrawal date takes its last "
                "update date: every dated withdrawal in the file was last updated "
                "on its withdrawal date (transform docstring decision 9)."
            ),
            "dated_withdrawals_georgia": dated["mua_id"].n_unique(),
            "designations": undated.group_by("mua_id")
            .agg(
                pl.col("kind", "type_code", "start", "updated").first(),
                pl.col("component").first(),
                pl.col("county_fips").unique().sort().first(),
                pl.len().alias("components"),
            )
            .sort("mua_id")
            .with_columns(pl.col("start", "updated").cast(pl.Utf8))
            .to_dicts(),
        },
    )
    is_undated = (pl.col("status") == WITHDRAWN) & pl.col("end").is_null()
    return df.with_columns(
        pl.when(is_undated)
        .then(pl.col("updated"))
        .otherwise(pl.col("end"))
        .alias("end")
    )


def read_mua(manifest: TransformManifest) -> pl.DataFrame:
    """Georgia's MUA/P components, typed and checked."""
    ga = filter_georgia(read_raw(manifest), manifest)
    comps = type_components(ga, manifest)
    check_components(comps)
    counties = set(pl.read_parquet(_shortage.COUNTIES_DIMENSION)["county_fips"])
    unknown = set(comps["county_fips"]) - counties
    if unknown:
        raise ValueError(f"Component counties not in the counties dimension: {unknown}")
    return date_undated_withdrawals(comps, manifest)


def check_whole_county_population_types(
    comps: pl.DataFrame, des: pl.DataFrame, ever: pl.DataFrame
) -> None:
    """Stop unless every whole-county MUP in effect since 2000 is low income.

    Three withdrawn 2007 MUPs typed as areas are pinned (only "Low Inc -
    Early County" ever sets the status, and its name says low income).
    """
    whole = comps.filter(pl.col("component") == COUNTY).select("mua_id").unique()
    other = set(
        des.join(ever, on="mua_id", how="semi")
        .join(whole, on="mua_id", how="semi")
        .filter(
            (pl.col("kind") == POPULATION)
            & (pl.col("population_type") != LOW_INCOME_TYPE)
        )["mua_id"]
    )
    if other != WHOLE_COUNTY_MUPS_NOT_TYPED_LOW_INCOME:
        raise ValueError(
            f"Whole-county MUPs not typed low income changed: {sorted(other)}, "
            f"pinned {sorted(WHOLE_COUNTY_MUPS_NOT_TYPED_LOW_INCOME)}"
        )


def check_multi_county_parts(
    comps: pl.DataFrame, ever: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Stop if a tract or subdivision designation in effect since 2000 spans
    counties other than the pinned one.

    This is the HPSA stray-component guard (a distant rural county's every
    tract listed under an urban designation). The MUA file has no such case:
    its one multi-county part designation is Low Income - Southwest Atlanta,
    whose Clayton part is the airport tract beside Fulton's (decision 12).
    """
    multi = (
        comps.filter(pl.col("component").is_in([TRACT, CSD]))
        .join(ever, on="mua_id", how="semi")
        .group_by("mua_id")
        .agg(
            pl.col("county_fips").unique().sort(),
            pl.col("code").sort().alias("codes"),
        )
        .filter(pl.col("county_fips").list.len() > 1)
        .sort("mua_id")
    )
    manifest.add_note("multi_county_part_designations", multi.to_dicts())
    if set(multi["mua_id"]) != MULTI_COUNTY_PART_DESIGNATIONS:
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
        comps.group_by("mua_id")
        .agg(
            pl.col(c).first()
            for c in (
                "kind",
                "type_code",
                "governors_exception",
                "status",
                "start",
                "updated",
                "end",
                "imu",
                "population_type",
            )
        )
        .sort("mua_id")
    )
    counts = _shortage.check_status_matches_dates(
        des,
        BUILD_DATE,
        id_col="mua_id",
        status_col="status",
        start_col="start",
        end_col="end",
        active_statuses=ACTIVE_STATUSES,
        withdrawn_status=WITHDRAWN,
    )
    if des.filter(pl.col("updated") > BUILD_DATE).height:
        raise ValueError("A designation was updated after the build date")
    current = des.filter(pl.col("status").is_in(sorted(ACTIVE_STATUSES)))
    eras = {
        "in_effect": current.height,
        "1978": current.filter(pl.col("start").dt.year() == 1978).height,
        "1994": current.filter(pl.col("start").dt.year() == 1994).height,
    }
    _shortage.check_documented(eras, DESIGNATION_ERAS, "Designation eras")
    return des, counts


def tract_vintages(
    comps: pl.DataFrame,
    des: pl.DataFrame,
    ever: pl.DataFrame,
    codes_2010: set[str],
    codes_2020: set[str],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Tract components (of designations ever in effect) with their vintage.

    Designations whose codes are all valid in both vintages and that were in
    effect in 2020 or later are read as 2010 tracts (decision 5, pinned).
    """
    tracts = comps.filter(pl.col("component") == TRACT).join(
        ever, on="mua_id", how="semi"
    )
    vintage = _shortage.designation_tract_vintage(
        tracts,
        id_col="mua_id",
        code_col="code",
        end_col="end",
        codes_2010=codes_2010,
        codes_2020=codes_2020,
        ambiguous_vintage=AMBIGUOUS_VINTAGE,
    )
    ambiguous = set(
        vintage.filter(pl.col("rule") == "all_codes_both_current_after_2020")["mua_id"]
    )
    if ambiguous != AMBIGUOUS_VINTAGE_DESIGNATIONS:
        raise ValueError(
            f"Designations of ambiguous vintage changed: {sorted(ambiguous)}, "
            f"pinned {sorted(AMBIGUOUS_VINTAGE_DESIGNATIONS)}"
        )
    tracts = tracts.join(vintage.select("mua_id", "vintage"), on="mua_id")
    check_vintage_pins(tracts, des, vintage, codes_2010, codes_2020, manifest)
    return tracts


def check_vintage_pins(tracts, des, vintage, codes_2010, codes_2020, manifest) -> None:
    """Pin the vintage counts of the tract designations in effect now."""
    cur = tracts.filter(pl.col("status").is_in(sorted(ACTIVE_STATUSES)))
    only_2010 = sorted(codes_2010 - codes_2020)
    v10 = cur.filter(pl.col("vintage") == _shortage.VINTAGE_2010)
    v20 = cur.filter(pl.col("vintage") == _shortage.VINTAGE_2020)
    found = (
        v10["mua_id"].n_unique(),
        v10.height,
        v10.filter(pl.col("code").is_in(only_2010)).height,
        cur.height,
        v20["mua_id"].n_unique(),
    )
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
            "in_effect_on_build_date": dict(
                zip(
                    [
                        "designations_2010",
                        "components_2010",
                        "codes_2010_only",
                        "tract_components",
                        "designations_2020",
                    ],
                    found,
                    strict=True,
                )
            ),
            "designations": vintage.join(
                des.select("mua_id", "type_code", "status", "start", "end"),
                on="mua_id",
            )
            .with_columns(pl.col("start", "end").cast(pl.Utf8))
            .to_dicts(),
        },
    )
    if found != VINTAGE_PINS:
        raise ValueError(
            f"Tract vintage counts changed: {found}, pinned {VINTAGE_PINS}"
        )


def ambiguous_reading_check(
    tracts: pl.DataFrame, atoms: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Record what reading the ambiguous designations as 2020 tracts would change.

    Evidence for decision 5: per designation, residents covered as 2010
    tracts (used) and as 2020 tracts; the difference is pinned.
    """
    amb = tracts.filter(pl.col("mua_id").is_in(sorted(AMBIGUOUS_VINTAGE_DESIGNATIONS)))
    readings = {}
    for vintage in (_shortage.VINTAGE_2010, _shortage.VINTAGE_2020):
        covered, _ = _shortage.tract_component_atoms(
            amb.with_columns(pl.lit(vintage).alias("vintage")),
            atoms,
            id_col="mua_id",
            code_col="code",
        )
        readings[vintage] = covered.group_by("mua_id").agg(
            pl.col("population").sum().alias(f"residents_{vintage}")
        )
    both = (
        readings[_shortage.VINTAGE_2010]
        .join(readings[_shortage.VINTAGE_2020], on="mua_id", how="full", coalesce=True)
        .fill_null(0.0)
        .with_columns(
            (pl.col("residents_2020") - pl.col("residents_2010"))
            .round(0)
            .cast(pl.Int64)
            .alias("difference")
        )
        .sort("mua_id")
    )
    manifest.add_note(
        "ambiguous_vintage_readings",
        both.with_columns(
            pl.col("residents_2010", "residents_2020").round(1)
        ).to_dicts(),
    )
    found = {
        r["mua_id"]: r["difference"]
        for r in both.iter_rows(named=True)
        if r["difference"]
    }
    if found != AMBIGUOUS_READING_DIFFERENCE:
        raise ValueError(
            f"2020 reading of the ambiguous designations changed: {found}, "
            f"pinned {AMBIGUOUS_READING_DIFFERENCE}"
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
        tracts, atoms, id_col="mua_id", code_col="code"
    )
    # Cross-check: a 1:1 tract covers exactly its dimension population.
    mua_id, pinned = CROSS_CHECK_TRACT
    got = round(covered.filter(pl.col("mua_id") == mua_id)["population"].sum())
    manifest.add_note(
        "atoms_across_county_lines_left_out",
        dropped.rename(
            {"_component_county": "component_county", "county_fips": "block_county"}
        ).to_dicts(),
    )
    csd = comps.filter(pl.col("component") == CSD)
    csd_covered = _shortage.csd_component_atoms(
        csd, atoms, block_csd, id_col="mua_id", code_col="code"
    )
    per_code = (
        csd_covered.join(block_csd, on="block_geoid")
        .group_by("mua_id", pl.col("csd_geoid").alias("code"))
        .agg(pl.col("population").sum())
    )
    in_effect = set(csd.join(ever, on="mua_id", how="semi")["mua_id"])
    manifest.add_note(
        "county_subdivision_components",
        csd.join(per_code, on=["mua_id", "code"], how="left")
        .select(
            "mua_id",
            "kind",
            "code",
            "county_fips",
            pl.col("start", "end").cast(pl.Utf8),
            pl.col("mua_id").is_in(sorted(in_effect)).alias("in_effect_2000_on"),
            pl.col("population").round(0).cast(pl.Int64).alias("residents_2020"),
        )
        .sort("mua_id", "code")
        .to_dicts(),
    )
    csd_id, csd_pinned = CSD_CROSS_CHECK
    csd_got = round(csd_covered.filter(pl.col("mua_id") == csd_id)["population"].sum())
    if (
        got != pinned
        or csd.height != NUM_SUBDIVISION_COMPONENTS
        or in_effect != SUBDIVISION_DESIGNATIONS_IN_EFFECT
        or csd_got != csd_pinned
    ):
        raise ValueError(
            f"Cross-checks changed: {mua_id} covers {got} (pinned {pinned}); "
            f"{csd.height} subdivision components (pinned "
            f"{NUM_SUBDIVISION_COMPONENTS}); in effect {sorted(in_effect)}; "
            f"{csd_id} covers {csd_got} (pinned {csd_pinned})"
        )
    covered = pl.concat([covered, csd_covered])
    geographic = comps.filter(pl.col("kind") == GEOGRAPHIC)["mua_id"].unique()
    return covered.filter(pl.col("mua_id").is_in(geographic.to_list()))


def county_flags(
    active: pl.DataFrame, des: pl.DataFrame, comps: pl.DataFrame, as_of: pl.DataFrame
) -> pl.DataFrame:
    """Per year x county: status flags, counts by kind, and each tier's score.

    A tier's score is the lowest IMU among its designations other than
    governor's exceptions (which have none), and only when every one of them
    was last updated on or before the year's as-of date: an earlier score is
    not in HRSA's file (decision 8).
    """
    rows = (
        active.join(as_of, on="year")
        .join(
            des.select("mua_id", "kind", "governors_exception", "imu", "updated"),
            on="mua_id",
        )
        .join(comps.select("mua_id", "county_fips", "component").unique(), on="mua_id")
    )
    whole = pl.col("component") == COUNTY
    tiers = {
        WHOLE: (pl.col("kind") == GEOGRAPHIC) & whole,
        POPULATION_TIER: (pl.col("kind") == POPULATION) & whole,
        PART: ~whole,
    }
    scored = ~pl.col("governors_exception")
    later = pl.col("updated") > pl.col("as_of")
    flags = rows.group_by("year", "county_fips").agg(
        tiers[WHOLE].any().alias("has_whole_geographic"),
        tiers[POPULATION_TIER].any().alias("has_whole_population"),
        tiers[PART].any().alias("has_part"),
        *[
            pl.col("mua_id").filter(pl.col("kind") == k).n_unique().alias(col)
            for k, col in COUNT_COLUMNS.items()
        ],
        *[
            pl.col("imu").filter(cond & scored).min().alias(f"_min_{t}")
            for t, cond in tiers.items()
        ],
        *[
            (cond & scored & later).any().alias(f"_later_{t}")
            for t, cond in tiers.items()
        ],
    )
    return flags.with_columns(
        pl.when(~pl.col(f"_later_{t}")).then(pl.col(f"_min_{t}")).alias(f"_score_{t}")
        for t in tiers
    )


def build_grid(
    as_of: pl.DataFrame,
    flags: pl.DataFrame,
    union: pl.DataFrame,
    county_pop: pl.DataFrame,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """The full year x county grid with the gold columns."""
    grid = (
        as_of.select("year")
        .join(county_pop, how="cross")
        .join(flags, on=["year", "county_fips"], how="left")
        .join(union, on=["year", "county_fips"], how="left")
        .with_columns(
            pl.col("^has_.*$").fill_null(False),
            *[pl.col(c).fill_null(0) for c in COUNT_COLUMNS.values()],
            pl.col("num_covered").fill_null(0.0),
        )
        .with_columns(
            _shortage.coverage_status_expr(POPULATION_TIER, facility=None).alias(
                "coverage_status"
            ),
            pl.when(pl.col("has_whole_geographic"))
            .then(pl.col(DENOMINATOR))
            .otherwise(pl.col("num_covered").round(0).cast(pl.Int64))
            .alias(NUMERATOR),
        )
    )
    # Geographic tract or subdivision designations naming every resident of
    # the county make it wholly designated, though no single-county component
    # says so: "part of the county" would be false there.
    all_parts = _shortage.fully_covered_by_parts(
        "coverage_status", NUMERATOR, DENOMINATOR
    )
    manifest.add_note(
        "part_designations_covering_whole_county",
        grid.filter(all_parts).select("year", "county_fips").to_dicts(),
    )
    status = pl.col("coverage_status")
    grid = grid.with_columns(
        pl.when(all_parts)
        .then(pl.lit(WHOLE))
        .otherwise(status)
        .alias("coverage_status")
    ).with_columns(
        (pl.col(NUMERATOR) / pl.col(DENOMINATOR)).alias(KEY_METRIC),
        # The score of the designations behind the status (whole-county
        # status from parts takes the parts' score).
        pl.when((status == WHOLE) & pl.col("has_whole_geographic"))
        .then(pl.col(f"_score_{WHOLE}"))
        .when((status == WHOLE) | (status == PART))
        .then(pl.col(f"_score_{PART}"))
        .when(status == POPULATION_TIER)
        .then(pl.col(f"_score_{POPULATION_TIER}"))
        .alias(SCORE),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.lit("county").alias("detail_level"),
    )
    if grid[KEY_METRIC].null_count():
        raise ValueError(f"{grid[KEY_METRIC].null_count()} shares are NULL")
    manifest.add_note(
        "population_group_status_with_geographic_parts",
        grid.filter((status == POPULATION_TIER) & (pl.col(KEY_METRIC) > 0))
        .select("year", "county_fips", KEY_METRIC)
        .to_dicts(),
    )
    manifest.add_note(
        "part_of_county_population_only_rows",
        grid.filter((status == PART) & (pl.col(COUNT_COLUMNS[GEOGRAPHIC]) == 0)).height,
    )
    manifest.add_note(
        "score_null_behind_a_status",
        grid.filter(status.is_in(list(SCORE_TIERS)) & pl.col(SCORE).is_null())
        .group_by("year")
        .len()
        .sort("year")
        .to_dicts(),
    )
    return grid.select(STANDARD_COLUMNS)


# =============================================================================
# 10. Documented figures
# =============================================================================


def check_documented_figures(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """Stop if the figures the prose quotes no longer hold; note the history."""
    latest = gold.filter(pl.col("year") == LATEST_YEAR)
    status = tuple(
        latest.filter(pl.col("coverage_status") == s).height for s in STATUS_VALUES
    )
    partial = {
        r["county_fips"]: round(r[KEY_METRIC], 4)
        for r in latest.filter(
            (pl.col(KEY_METRIC) > 0) & (pl.col(KEY_METRIC) < 1)
        ).iter_rows(named=True)
    }
    by_year = (
        gold.group_by("year")
        .agg(
            (100 * pl.col(NUMERATOR).sum() / pl.col(DENOMINATOR).sum())
            .round(2)
            .alias("georgia_pct"),
            *[(pl.col("coverage_status") == s).sum().alias(s) for s in STATUS_VALUES],
            *[pl.col(c).sum().alias(f"sum_{c}") for c in COUNT_COLUMNS.values()],
            pl.col(SCORE).is_not_null().sum().alias("rows_with_score"),
        )
        .sort("year")
    )
    georgia = by_year.filter(pl.col("year") == LATEST_YEAR)["georgia_pct"].item()
    # Two places, like the latest-year figure: one place rounded the 2017 low
    # (37.16) and the 2013-2015 high (37.74) inward (data-review-claude Fix 1).
    georgia_range = (
        round(by_year["georgia_pct"].min(), 2),
        round(by_year["georgia_pct"].max(), 2),
    )
    manifest.add_note(
        "documented_figures",
        {
            "latest_status_counts": dict(zip(STATUS_VALUES, status, strict=True)),
            "latest_partial_shares": dict(sorted(partial.items())),
            "georgia_pooled_pct_latest": georgia,
            "by_year": by_year.to_dicts(),
        },
    )
    if (
        status != DOCUMENTED_STATUS
        or partial != DOCUMENTED_PARTIAL
        or georgia != DOCUMENTED_GEORGIA
        or georgia_range != GEORGIA_RANGE
    ):
        raise ValueError(
            f"Documented figures changed: status {status} (pinned "
            f"{DOCUMENTED_STATUS}), partial {partial} (pinned "
            f"{DOCUMENTED_PARTIAL}), Georgia {georgia} (pinned {DOCUMENTED_GEORGIA}),"
            f" range {georgia_range} (pinned {GEORGIA_RANGE})"
        )


# =============================================================================
# 11. Contract
# =============================================================================


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=DESCRIPTION,
        title="Medically Underserved Areas (HRSA)",
        summary=(
            "Share of each county's residents living in a Medically Underserved "
            f"Area, and how the county is designated, {FIRST_YEAR} on."
        ),
        columns=COLUMNS,
        source=(
            "Health Resources and Services Administration (HRSA), Bureau of "
            "Health Workforce: Medically Underserved Areas/Populations detail "
            f"file (data.hrsa.gov Data Downloads, built {BUILD_DATE}, retrieved "
            "2026-10-24); U.S. Census Bureau, 2020 Census P.L. 94-171 block "
            "and county subdivision populations, the 2010-to-2020 tract and "
            "block relationship files and the 2020 TIGER/Line block and county "
            "subdivision layers (our calculation of residents covered). "
            f"Citation: {CITATION}"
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
        # HRSA suppresses nothing: the only NULLs are scores (see the column's
        # null_meaning); zeros are real.
        suppressed_to_null=False,
        search_aliases={
            "en": [
                "underserved communities",
                "medical deserts",
                "health care deserts",
                "lack of doctors",
                "no doctor nearby",
                "MUA",
                "MUP",
                "IMU score",
                "health center eligibility",
                "underserved populations",
            ],
            "es": [
                "comunidades desatendidas",
                "desiertos médicos",
                "falta de médicos",
                "sin médico cerca",
                "poblaciones desatendidas",
                "MUA",
                "MUP",
                "índice IMU",
                "elegibilidad centros de salud",
                "acceso a la salud",
            ],
        },
    )


# =============================================================================
# 12. Pipeline
# =============================================================================


def coverage_inputs(
    comps: pl.DataFrame,
    des: pl.DataFrame,
    ever: pl.DataFrame,
    active: pl.DataFrame,
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Covered residents per year x county, and each county's population."""
    codes_2010, codes_2020 = _shortage.read_tract_codes(manifest)
    atoms = _shortage.read_population_atoms(manifest)
    block_csd = _shortage.read_block_county_subdivisions(manifest, atoms)
    tracts = tract_vintages(comps, des, ever, codes_2010, codes_2020, manifest)
    ambiguous_reading_check(tracts, atoms, manifest)
    covered = covered_atoms(comps, tracts, ever, atoms, block_csd, manifest)
    del block_csd
    union = _shortage.union_population(
        active, covered, id_col="mua_id", group_cols=["year", "county_fips"]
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
    return union, county_pop


def designation_history(
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """Components, designations, as-of dates, and designations in effect."""
    comps = read_mua(manifest)
    des, status_counts = designation_table(comps)
    manifest.add_note("designation_status_counts_georgia", status_counts)
    as_of = _shortage.as_of_dates(BUILD_DATE)
    active = _shortage.active_by_year(
        des, as_of, id_col="mua_id", start_col="start", end_col="end"
    )
    ever = active.select("mua_id").unique()
    manifest.add_note("as_of_dates", [str(d) for d in as_of["as_of"].to_list()])
    manifest.add_note(
        "population_designation_types_in_effect_2000_on",
        active.join(des, on="mua_id")
        .filter(pl.col("kind") == POPULATION)
        .group_by("type_code", "population_type")
        .agg(pl.col("mua_id").n_unique().alias("designations"))
        .sort("type_code", "population_type")
        .to_dicts(),
    )
    check_multi_county_parts(comps, ever, manifest)
    check_whole_county_population_types(comps, des, ever)
    return comps, des, as_of, active, ever


def write_gold(combined: pl.DataFrame, manifest: TransformManifest) -> None:
    """Pre-export checks, manifest stats and notes, Parquet and manifest."""
    spike = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike.status != "pass":
        logger.warning(
            f"NULL-rate spikes (the score is NULL before designations' last "
            f"update): {spike.details}"
        )
    validate_output(
        combined,
        required_non_null=[
            "year",
            "county_fips",
            "coverage_status",
            NUMERATOR,
            DENOMINATOR,
            KEY_METRIC,
            *COUNT_COLUMNS.values(),
        ],
    )
    manifest.add_note(
        "row_derivation",
        f"Gold is a full grid of {NUM_YEARS} years x {NUM_COUNTIES} counties "
        "rebuilt from one snapshot (bronze rows are recorded under "
        f"{LATEST_YEAR}, the snapshot year); earlier years have no bronze count "
        "of their own.",
    )
    manifest.add_note(
        "source_columns_not_served",
        "HRSA's designation and resident civilian populations, the IMU inputs "
        "(poverty, age 65+, infant mortality, providers per 1,000) and their "
        "component scores, rural and metro status, names and labels stay in "
        "bronze. HRSA's designation population is never used (not split by "
        "county).",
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


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    comps, des, as_of, active, ever = designation_history(manifest)
    union, county_pop = coverage_inputs(comps, des, ever, active, manifest)
    flags = county_flags(active, des, comps, as_of)
    grid = build_grid(as_of, flags, union, county_pop, manifest)

    combined = pl.concat(harmonize_columns([grid], STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (each county and year is one grid
    # cell); were a key ever repeated, keep the larger population.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=DENOMINATOR)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # No §4b mask: shares are built from whole-number populations, and IMU
    # scores are checked at read time (governor's exceptions 0, others in
    # (0, 62]).
    check_documented_figures(combined, manifest)
    write_gold(combined, manifest)

    emit_contract()

    run_topic_validation(GOLD_DIR)
    logger.info(
        f"{TOPIC} transform complete: {combined.height:,} rows "
        f"({datetime.now():%H:%M:%S})"
    )


if __name__ == "__main__":
    main()
