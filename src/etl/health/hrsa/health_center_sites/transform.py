"""Transform HRSA's health center site list into health_center_sites.

How many federally qualified health center sites each Georgia county (and the
state) had on one date a year: every site of a Health Center Program awardee
(an FQHC funded by HRSA's Section 330 grant) or of an FQHC Look-Alike, the
safety-net clinics that serve patients regardless of ability to pay. The key
metric is the number of sites that deliver services to patients, beside every
site in the list (administrative-only offices included) and the counted
sites' total weekly operating hours, broken down by program, location type
and setting, each with an ``all`` total.

Bronze: ``data/bronze/health/hrsa/health_center_sites/`` (structure doc +
catalog entry C6.1 of ``docs/health-data-sources.md``): dated snapshots
``Health_Center_Service_Delivery_and_LookAlike_Sites_YYYY-MM-DD.csv``
(national, one per pull; the date is the UTC retrieval date; the downloader
removed ``Site Telephone Number``) and the data dictionary
``..._Data_Download_Metadata.xlsx`` (column definitions; not read). Any other
file in the directory stops the run.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a health center site in HRSA's scope on the list
date. ``num_service_delivery_sites`` is a subset of ``num_sites`` (criterion
3) and ``site_hours_per_week`` is a statistic of the same counted sites
(criterion 4).

Key metric (§4c): ``num_service_delivery_sites`` (``count``): the topic is a
headcount of places. No rate: HRSA publishes no population, and a per-capita
rate would be our calculation on a derived denominator.

Design decisions (judgment items; the run report lists them):

1. **Grain: ``program`` x ``location_type`` x ``setting``, each with an
   ``all`` total, as a full cube.** ``program`` (HRSA's Health Center Type)
   is ``awardee`` / ``look_alike``: both are FQHCs, so the value is not
   called ``fqhc`` (a question about "FQHCs" must not pin away the
   Look-Alikes). ``location_type`` is permanent / mobile van / seasonal and
   ``setting`` school / other clinic / unknown (HRSA's other settings have no
   Georgia site). Site type (service delivery, administrative/service
   delivery, administrative) is not a grain column: it decides which sites the
   key metric counts (decision 3). Operator, schedule, calendar, grantee type
   and the border flags stay in bronze (Operator: 451 of 467 Georgia sites run
   by the health center itself; schedule and calendar are Unknown for about
   three quarters of sites). Every combination of the three columns' values
   and ``all`` has a row for every county and the state, so any pin a
   consumer can make (one value, several, or the totals) returns a row: 48
   cells x 160 places = 7,680 rows a year.
2. **Zeros are real and zero-filled across the whole cube.** The file lists
   every site in scope, so a county or cell with no site is a real 0: all 159
   counties have rows (22 had no site on the first list date). The cube is
   filled over the values seen in Georgia in any snapshot used (``program``
   always over both values: after decision 7 Georgia had no Look-Alike-only
   site on the first list date), so every year has the same cells; a
   setting with no Georgia site in any snapshot
   (hospital, nursing home, ...) has no rows, which ``limitations`` and the
   ``setting`` description say means 0.
3. **The headline counts sites that deliver services; administrative-only
   offices are in ``num_sites`` only.** HRSA's site type Administrative (19
   Georgia sites) is an office where no patients are seen; the catalog's "449
   deliver services" (448 in the first snapshot) counts Service Delivery and
   Administrative/Service Delivery sites, the places people can get care.
   ``num_sites`` (all 467) sits beside it, so HRSA's own site count is
   reproduced and ``num_sites - num_service_delivery_sites`` is the
   administrative-only offices. No Georgia county's only site is
   administrative.
4. **A state row (both FKs NULL) = the sum of the 159 counties.** Every site
   carries a Georgia county FIPS, so the sum is a true total (asserted, and a
   quality check).
5. **``site_hours_per_week`` sums HRSA's Operating Hours per Week over the
   counted service delivery sites only.** All 10 Georgia sites with no hours
   are administrative-only, so the sum over service delivery sites is
   complete. Should a later snapshot list a service delivery site without
   hours, every cell that site belongs to gets NULL hours (a partial sum is
   never served), counted on the manifest. Hours are ``count`` (an additive
   quantity, fractional: 0.75 to 88 a site); a site's hours above 168 (a
   week) or below 0 would be impossible and stop the run.
6. **``year`` = the calendar year of the snapshot's build date; the latest
   snapshot of each year is used** (latest build date, then latest retrieval
   date). HRSA rebuilds the list daily and publishes no history, so a year's
   figures are the sites listed on that one date, not sites open during the
   year; ``year_meaning`` and ``limitations`` name the date, derived from the
   snapshot used. The build date is HRSA's ``Data Warehouse Record Create
   Date`` (one value per file, asserted, never after the retrieval date).
   Superseded snapshots are read and checked but not used, and listed on the
   manifest (``snapshots_superseded``).
7. **A site listed under both programs counts once, as ``awardee``.** When a
   Look-Alike organization is awarded a Health Center Program grant, HRSA
   adds its sites under the award while the Look-Alike records stay in the
   list for a time: on 2026-10-23 every Georgia Look-Alike record (5, at
   Southwest Georgia Healthcare Clinics and Ethne Health, both awarded with
   sites added 08/01/2026) repeated an awardee site; 279 such pairs
   nationally. ``drop_look_alike_duplicates`` pairs a Look-Alike record
   with an awardee record of the same organization id at the same
   normalized site name, address and city (one-to-one, agreeing on county,
   location type, setting and site type, or the run stops) and keeps the
   awardee record, the current funding status and its hours (they differ for
   one pair: 28 awardee vs 36 Look-Alike). Dropped records are recorded via
   ``record_filtered`` (``look_alike_record_duplicates_awardee_site``) and
   the ``look_alike_duplicate_records`` note.

Georgia filter: county FIPS starting ``13``, asserted to select exactly the
rows with ``Site State Abbreviation`` GA and ``State FIPS Code`` 13 (467 in
the first snapshot); recorded per year via ``record_filtered``
(``site_not_in_georgia``) with the national row count as the year's bronze
count. Each Georgia FIPS must be in the counties dimension and HRSA's
``County Equivalent Name`` must equal the dimension's name for it. Each site
(``BPHC Assigned Number``) must appear once and be Active; any other status
(HRSA's dictionary also lists Unknown, Pending Verification and Terminated)
stops the run, since whether such a site is in scope is undecided. A site
listed twice under two ids (a Look-Alike record repeating an awardee site)
is caught by decision 7, not by the id check.

Categorical maps carry HRSA's whole vocabulary (the served national values
plus the dictionary's Tribal setting and Unknown location type), so a value
new to Georgia maps; a label outside them stops the run.

Reading: ``read_bronze_file(..., infer_schema_length=0, return_loss=True)``
(all-Utf8; the FIPS is zero-padded), header pinned exactly (the served
trailing empty column included); any read loss stops the run. The reader's
suppression markers turn HRSA's ``NA`` grantee type into NULL; no column used
is affected (asserted: the used columns have no NULL but hours). Hours are
cast with ``strict=True`` on purpose: HRSA marks no suppression (a missing
value is empty), so a non-numeric value is a source change and stops the run.

Dedup tie-break: at file level, the latest snapshot of a year wins (decision
6). At row level a documented no-op: each cube cell is aggregated once per
year, as the collision guard and grain-uniqueness check confirm;
``sort_col="num_sites"`` would keep the larger count if a key ever repeated.

§4b masks: none. Every count is built from the list and every Georgia site's
hours are within 0-168 (asserted per site).

Personal data: site names, addresses, URLs, ids, coordinates and the
congressional representatives' and senators' names never leave this module;
the organization id, site name, address and city are read only to find
repeated Look-Alike records (decision 7) and dropped in ``site_rows``, so
only the county FIPS and the four categoricals are carried toward gold.

Quality checks authored (§15b): each of the three categoricals' values
partition its ``all`` row (both counts and hours), county rows sum to the
state row, a complete cube (one state row and 159 county rows per cell, every
combination present), service delivery sites within all sites, hours 0 where
no service delivery site and at most 168 a site, counts never NULL,
``tract_geoid`` always NULL, and no year before the first snapshot (2026).

Usage:
    uv run python -m src.etl.health.hrsa.health_center_sites.transform
"""

from __future__ import annotations

import itertools
import logging
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

import polars as pl

from src.etl.health.hrsa.download import (
    CITATION,
    DD_ROOT,
    DOWNLOAD_PAGE,
    SITES_CSV,
    SITES_DICT,
    SITES_STEM,
)
from src.utils.crosswalks import load_counties_dimension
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

TOPIC = "health_center_sites"
BRONZE_DIR = Path("data/bronze/health/hrsa/health_center_sites")
GOLD_DIR = Path("data/gold/health/health_center_sites")

SNAPSHOT_RE = re.compile(rf"^{re.escape(SITES_STEM)}_(\d{{4}}-\d{{2}}-\d{{2}})\.csv$")
DOC_FILES = frozenset({"_provenance.md", "bronze-data-structure.md"})
FIRST_SNAPSHOT_YEAR = 2026  # HRSA publishes no history: the first pull
NUM_GEORGIA_COUNTIES = 159
GEORGIA_STATE_FIPS = "13"
GEORGIA_ABBR = "GA"
ACTIVE = "Active"
HOURS_IN_WEEK = 168

# =============================================================================
# 2. Source columns (header pinned exactly, in served order)
# =============================================================================

COL_PROGRAM = "Health Center Type"
COL_SITE_ID = "BPHC Assigned Number"
COL_STATE_ABBR = "Site State Abbreviation"
COL_HOURS = "Operating Hours per Week"
COL_SETTING = "Health Center Service Delivery Site Location Setting Description"
COL_STATUS = "Site Status Description"
COL_LOCATION = "Health Center Location Type Description"
COL_SITE_TYPE = "Health Center Type Description"
COL_COUNTY_FIPS = "State and County Federal Information Processing Standard Code"
COL_COUNTY_NAME = "County Equivalent Name"
COL_STATE_FIPS = "State FIPS Code"
COL_BUILD_DATE = "Data Warehouse Record Create Date"
BUILD_DATE_FORMAT = "%m/%d/%Y"
# Read only to find a Look-Alike record that repeats an awardee site
# (site_rows); dropped there, never carried toward gold.
COL_ORG_ID = "BHCMIS Organization Identification Number"
COL_SITE_NAME = "Site Name"
COL_SITE_ADDRESS = "Site Address"
COL_SITE_CITY = "Site City"
MATCH_COLUMNS = [COL_ORG_ID, COL_SITE_NAME, COL_SITE_ADDRESS, COL_SITE_CITY]

# The 55 columns of the served file minus Site Telephone Number (removed at
# bronze), the served trailing empty column name included.
EXPECTED_COLUMNS = [
    COL_PROGRAM, "Health Center Number",
    "BHCMIS Organization Identification Number", COL_SITE_ID, "Site Name",
    "Site Address", "Site City", COL_STATE_ABBR, "Site Postal Code",
    "Site Web Address", COL_HOURS,
    "Health Center Location Setting Identification Number", COL_SETTING,
    "Health Center Status Identification Number", COL_STATUS,
    "FQHC Site Medicare Billing Number", "FQHC Site NPI Number",
    "Health Center Location Identification Number", COL_LOCATION,
    "Health Center Type Identification Number", COL_SITE_TYPE,
    "Health Center Operator Identification Number",
    "Health Center Operator Description",
    "Health Center Operating Schedule Identification Number",
    "Health Center Operational Schedule Description",
    "Health Center Operating Calendar Surrogate Key",
    "Health Center Operating Calendar", "Site Added to Scope this Date",
    "Health Center Name", "Health Center Organization Street Address",
    "Health Center Organization City", "Health Center Organization State",
    "Health Center Organization ZIP Code",
    "Grantee Organization Type Description",
    "Geocoding Artifact Address Primary X Coordinate",
    "Geocoding Artifact Address Primary Y Coordinate",
    "U.S. - Mexico Border 100 Kilometer Indicator",
    "U.S. - Mexico Border County Indicator", COL_COUNTY_FIPS,
    "Complete County Name", COL_COUNTY_NAME, "County Description",
    "HHS Region Code", "HHS Region Name", COL_STATE_FIPS, "State Name",
    "State FIPS and Congressional District Number Code",
    "Congressional District Number", "Congressional District Name",
    "Congressional District Code", "U.S. Congressional Representative Name",
    "Name of U.S. Senator Number One", "Name of U.S. Senator Number Two",
    COL_BUILD_DATE, "",
]  # fmt: skip
# The columns this transform reads; the era signature guards them first.
USED_COLUMNS = [
    COL_PROGRAM, COL_SITE_ID, COL_STATE_ABBR, COL_HOURS, COL_SETTING,
    COL_STATUS, COL_LOCATION, COL_SITE_TYPE, COL_COUNTY_FIPS, COL_COUNTY_NAME,
    COL_STATE_FIPS, COL_BUILD_DATE, *MATCH_COLUMNS,
]  # fmt: skip
ERA_SIGNATURES = {"snapshot_v1": USED_COLUMNS}

# =============================================================================
# 3. Categorical maps (HRSA's national vocabulary, from the structure doc)
# =============================================================================

ALL = "all"

# Both are FQHCs; the Look-Alike gets no Health Center Program grant.
PROGRAM_MAP = {
    "Federally Qualified Health Center (FQHC)": "awardee",
    "Federally Qualified Health Center (FQHC) Look-Alike": "look_alike",
}
# HRSA's dictionary also lists Unknown (no Georgia site has it yet).
LOCATION_TYPE_MAP = {
    "Permanent": "permanent",
    "Mobile Van": "mobile_van",
    "Seasonal": "seasonal",
    "Unknown": "unknown",
}
# The served national values plus Tribal (in HRSA's dictionary, in no row yet).
SETTING_MAP = {
    "All Other Clinic Types": "other_clinic",
    "School": "school",
    "Hospital": "hospital",
    "Nursing Home": "nursing_home",
    "Domestic Violence": "domestic_violence",
    "Correctional Facility": "correctional_facility",
    "Transitional Care in Carceral Setting": "transitional_care_in_carceral_setting",
    "Tribal": "tribal",
    "Unknown": "unknown",
}
# Site type is not a gold column: it routes a site into the key metric.
SITE_TYPE_MAP = {
    "Service Delivery Site": "service_delivery",
    "Administrative/Service Delivery Site": "administrative_service_delivery",
    "Administrative": "administrative",
}
SERVICE_DELIVERY_TYPES = frozenset(
    {"service_delivery", "administrative_service_delivery"}
)

# Gold categorical -> (bronze column, map). The map's value order is the served
# enum order (after `all`); only values seen in Georgia are served.
CATEGORICALS: dict[str, tuple[str, dict[str, str]]] = {
    "program": (COL_PROGRAM, PROGRAM_MAP),
    "location_type": (COL_LOCATION, LOCATION_TYPE_MAP),
    "setting": (COL_SETTING, SETTING_MAP),
}
CATEGORICAL_COLUMNS = list(CATEGORICALS)
SETTING_LABELS = {v: k for k, v in SETTING_MAP.items()}
# Served with every value even when Georgia has none: both programs are
# always meaningful, so a Look-Alike count of 0 is a real 0, not a dropped value.
PINNED_VOCAB = frozenset({"program"})
# A Look-Alike record and an awardee record of one organization at one site
# (normalized name, address, city) are one site listed twice; the pair must
# agree on these, and the awardee record is kept.
DUPLICATE_PAIR_AGREES_ON = [COL_COUNTY_FIPS, "location_type", "setting", "site_type"]
DUPLICATE_REASON = "look_alike_record_duplicates_awardee_site"

# =============================================================================
# 4. Gold schema
# =============================================================================

KEY_METRIC = "num_service_delivery_sites"
ALL_SITES = "num_sites"
HOURS = "site_hours_per_week"
COUNT_COLUMNS = [KEY_METRIC, ALL_SITES]
METRIC_COLUMNS = [*COUNT_COLUMNS, HOURS]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    *CATEGORICAL_COLUMNS,
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    **{c: pl.Utf8 for c in CATEGORICAL_COLUMNS},
    KEY_METRIC: pl.Int64,
    ALL_SITES: pl.Int64,
    HOURS: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", *CATEGORICAL_COLUMNS]
CELL_KEYS = ["year", "detail_level", "county_fips", *CATEGORICAL_COLUMNS]
DEDUP_KEYS = {
    "county": ["year", "county_fips", *CATEGORICAL_COLUMNS],
    "state": ["year", *CATEGORICAL_COLUMNS],
}
HOURS_TOLERANCE = 1e-6  # float sums of hundredths


# =============================================================================
# 5. Quality checks (§15b)
# =============================================================================


def _partition_check(column: str) -> dict:
    """The values of ``column`` sum to its ``all`` row, all else fixed."""
    others = [c for c in CATEGORICAL_COLUMNS if c != column]
    group = ", ".join(["year", "county_fips", *others])
    parts = []
    for metric, alias in [(KEY_METRIC, "sd"), (ALL_SITES, "n"), (HOURS, "h")]:
        parts.append(
            f"MAX(CASE WHEN {column} = '{ALL}' THEN {metric} END) AS t_{alias}, "
            f"SUM(CASE WHEN {column} <> '{ALL}' THEN {metric} END) AS p_{alias}"
        )
    return {
        "name": f"{column}_values_sum_to_all",
        "description": (
            f"For every year, place and value of the other breakdowns, the "
            f"{column} values sum to the {column} = 'all' row: exactly for "
            f"{KEY_METRIC} and {ALL_SITES}, within {HOURS_TOLERANCE} for "
            f"{HOURS}, whose all row is NULL exactly when a value row is (a "
            "site's values are one each, so the values partition all)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {group}, {', '.join(parts)}, "
            f"COUNT(CASE WHEN {column} <> '{ALL}' AND {HOURS} IS NULL THEN 1 END)"
            f" AS p_h_null FROM {{object}} GROUP BY {group})"
            " WHERE t_sd IS DISTINCT FROM p_sd OR t_n IS DISTINCT FROM p_n"
            " OR (p_h_null = 0 AND (t_h IS NULL"
            f" OR ABS(t_h - p_h) > {HOURS_TOLERANCE}))"
            " OR (p_h_null > 0 AND t_h IS NOT NULL)"
        ),
        "mustBe": 0,
    }


_CELL = ", ".join(["year", *CATEGORICAL_COLUMNS])
_CELL_CONCAT = " || '|' || ".join(CATEGORICAL_COLUMNS)

QUALITY_CHECKS = [
    *(_partition_check(c) for c in CATEGORICAL_COLUMNS),
    {
        "name": "counties_sum_to_state_row",
        "description": (
            "For every year and breakdown cell, the 159 county rows sum to the "
            f"state row: exactly for {KEY_METRIC} and {ALL_SITES}, within "
            f"{HOURS_TOLERANCE} for {HOURS} (NULL on the state row exactly when "
            "a county row is). Every site carries a Georgia county FIPS, so the "
            "state row is a true total."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_CELL},"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {KEY_METRIC} END) AS c_sd,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {KEY_METRIC} END) AS s_sd,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {ALL_SITES} END) AS c_n,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {ALL_SITES} END) AS s_n,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {HOURS} END) AS c_h,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {HOURS} END) AS s_h,"
            f" COUNT(CASE WHEN county_fips IS NOT NULL AND {HOURS} IS NULL"
            " THEN 1 END) AS c_h_null"
            f" FROM {{object}} GROUP BY {_CELL})"
            " WHERE c_sd IS DISTINCT FROM s_sd OR c_n IS DISTINCT FROM s_n"
            " OR (c_h_null = 0 AND (s_h IS NULL"
            f" OR ABS(s_h - c_h) > {HOURS_TOLERANCE}))"
            " OR (c_h_null > 0 AND s_h IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "complete_cube_every_place",
        "description": (
            "Every year has every combination of the program, location_type "
            "and setting values (all included), and each combination has "
            "exactly one state row and one row for each of Georgia's 159 "
            "counties: the list is complete, so a county with no such site "
            "has a 0 row, never a missing one."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT (SELECT COUNT(*) FROM (SELECT year, "
            + ", ".join(CATEGORICAL_COLUMNS)
            + ", COUNT(*) FILTER (WHERE county_fips IS NULL) AS n_state,"
            " COUNT(DISTINCT county_fips) AS n_counties,"
            " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS n_county_rows"
            f" FROM {{object}} GROUP BY {_CELL})"
            f" WHERE n_state <> 1 OR n_counties <> {NUM_GEORGIA_COUNTIES}"
            f" OR n_county_rows <> {NUM_GEORGIA_COUNTIES})"
            " + (SELECT COUNT(*) FROM (SELECT year,"
            f" COUNT(DISTINCT {_CELL_CONCAT}) AS n_cells, "
            + " * ".join(f"COUNT(DISTINCT {c})" for c in CATEGORICAL_COLUMNS)
            + " AS n_full FROM {object} GROUP BY year) WHERE n_cells <> n_full)"
        ),
        "mustBe": 0,
    },
    {
        "name": "service_delivery_sites_within_all_sites",
        "description": (
            f"{KEY_METRIC} is at most {ALL_SITES}: the sites that deliver "
            "services are a subset of all sites (the rest are "
            "administrative-only offices)."
        ),
        "dimension": "consistency",
        "query": (f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} > {ALL_SITES}"),
        "mustBe": 0,
    },
    {
        "name": "hours_zero_without_service_delivery_sites",
        "description": (
            f"{HOURS} is 0 (not NULL) wherever {KEY_METRIC} is 0: it sums the "
            "counted service delivery sites only, so an empty cell sums to 0."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} = 0"
            f" AND ({HOURS} IS NULL OR {HOURS} <> 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "hours_at_most_a_week_per_site",
        "description": (
            f"{HOURS} is at most {HOURS_IN_WEEK} hours (one week) times "
            f"{KEY_METRIC}: no site is open more hours than a week has."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {HOURS} IS NOT NULL"
            f" AND {HOURS} > {HOURS_IN_WEEK} * {KEY_METRIC} + {HOURS_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "counts_never_null",
        "description": (
            "HRSA's list is complete and suppresses nothing, so the site counts "
            "are never NULL (a cell with no site is 0)."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL"
            f" OR {ALL_SITES} IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: sites are counted by county, so every row is a "
            "county row or the state row and tract_geoid is always NULL."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "year_not_before_first_snapshot",
        "description": (
            "HRSA publishes only its current list, so no year precedes the "
            f"first snapshot ({FIRST_SNAPSHOT_YEAR})."
        ),
        "dimension": "consistency",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_SNAPSHOT_YEAR}",
        "mustBe": 0,
    },
]

# =============================================================================
# 6. Bronze snapshots
# =============================================================================


@dataclass
class Snapshot:
    """One dated snapshot: its dates, national row count and Georgia rows."""

    path: Path
    retrieved: date
    built: date
    national_rows: int
    loss: dict
    georgia: pl.DataFrame  # the Georgia rows, used columns only, all Utf8


def discover_snapshots() -> list[tuple[date, Path]]:
    """Every snapshot CSV in bronze, by retrieval date; unknown files stop."""
    found: list[tuple[date, Path]] = []
    unexpected: list[str] = []
    for path in sorted(BRONZE_DIR.iterdir()):
        if not path.is_file() or path.name in DOC_FILES or path.name == SITES_DICT:
            continue
        match = SNAPSHOT_RE.match(path.name)
        if match is None:
            unexpected.append(path.name)
            continue
        found.append((date.fromisoformat(match.group(1)), path))
    if unexpected:
        raise FileNotFoundError(f"{BRONZE_DIR}: unexpected bronze files {unexpected}")
    if not found:
        raise FileNotFoundError(f"{BRONZE_DIR}: no {SITES_STEM}_YYYY-MM-DD.csv")
    if not (BRONZE_DIR / SITES_DICT).exists():
        raise FileNotFoundError(f"{BRONZE_DIR}: missing {SITES_DICT}")
    return found


def _check_header(df: pl.DataFrame, name: str) -> None:
    """Rename coverage (§4.1): the served header, exactly."""
    if detect_era_by_columns(df, ERA_SIGNATURES) is None:
        missing = [c for c in USED_COLUMNS if c not in df.columns]
        raise ValueError(f"{name}: no era signature matches; missing {missing}")
    if df.columns != EXPECTED_COLUMNS:
        raise ValueError(
            f"{name}: header differs from the pinned one (missing "
            f"{[c for c in EXPECTED_COLUMNS if c not in df.columns]}, unexpected "
            f"{[c for c in df.columns if c not in EXPECTED_COLUMNS]})"
        )


def _build_date(df: pl.DataFrame, name: str, retrieved: date) -> date:
    """HRSA's build date: one value per file, never after the retrieval date."""
    values = df[COL_BUILD_DATE].unique().to_list()
    if len(values) != 1 or values[0] is None:
        raise ValueError(f"{name}: {COL_BUILD_DATE} is not one date: {values[:5]}")
    built = datetime.strptime(values[0], BUILD_DATE_FORMAT).date()
    if built > retrieved:
        raise ValueError(f"{name}: built {built} after retrieval {retrieved}")
    return built


def _georgia_rows(df: pl.DataFrame, name: str) -> pl.DataFrame:
    """Rows whose county FIPS starts 13, checked against state abbr and FIPS."""
    by_fips = pl.col(COL_COUNTY_FIPS).str.starts_with(GEORGIA_STATE_FIPS)
    by_state = (pl.col(COL_STATE_ABBR) == GEORGIA_ABBR) | (
        pl.col(COL_STATE_FIPS) == GEORGIA_STATE_FIPS
    )
    disagree = df.filter(by_fips.fill_null(False) != by_state.fill_null(False))
    if disagree.height:
        sample = disagree.select(COL_SITE_ID, COL_STATE_ABBR, COL_COUNTY_FIPS)
        raise ValueError(
            f"{name}: {disagree.height} rows where the county FIPS and the site "
            f"state disagree on Georgia: {sample.rows()[:10]}"
        )
    return df.filter(by_fips).select(USED_COLUMNS)


def read_snapshot(path: Path, retrieved: date) -> Snapshot:
    """Read one national snapshot (all-Utf8) and keep its Georgia rows."""
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    _check_header(df, path.name)
    if loss["parsed_rows"] != loss["raw_rows"]:
        raise ValueError(f"{path.name}: read loss {loss}")
    built = _build_date(df, path.name, retrieved)
    georgia = _georgia_rows(df, path.name)
    if georgia.height == 0:
        raise ValueError(f"{path.name}: no Georgia rows")
    # The dropped rows are every other state and territory (logged by sample).
    others = df[COL_STATE_ABBR].unique().drop_nulls().sort()
    others = others.filter(others != GEORGIA_ABBR)
    logger.info(
        f"{path.name}: built {built}, kept {georgia.height} Georgia sites of "
        f"{df.height:,} national rows (dropped {df.height - georgia.height:,} "
        f"rows in {others.len()} other states/areas, e.g. {others.head(3).to_list()})"
    )
    return Snapshot(path, retrieved, built, df.height, loss, georgia)


def select_snapshots(
    snapshots: list[Snapshot], manifest: TransformManifest
) -> dict[int, Snapshot]:
    """The latest snapshot of each build year; the rest go on the manifest.

    Latest = latest build date, then latest retrieval date. HRSA's list is a
    current-state file, so the year's last list is its best year-end state.
    """
    chosen: dict[int, Snapshot] = {}
    for snap in sorted(snapshots, key=lambda s: (s.built, s.retrieved)):
        chosen[snap.built.year] = snap  # later snapshots overwrite earlier
    used = {s.path.name for s in chosen.values()}
    superseded = {
        s.path.name: {
            "built": s.built.isoformat(),
            "superseded_by": chosen[s.built.year].path.name,
        }
        for s in snapshots
        if s.path.name not in used
    }
    manifest.add_note(
        "snapshot_selection",
        {
            "rule": (
                "year = calendar year of HRSA's build date; the latest snapshot "
                "of each year is used (latest build date, then retrieval date)"
            ),
            "used": {
                int(y): {
                    "file": s.path.name,
                    "built": s.built.isoformat(),
                    "retrieved": s.retrieved.isoformat(),
                }
                for y, s in sorted(chosen.items())
            },
            "snapshots_superseded": superseded,
        },
    )
    if superseded:
        logger.info(f"Superseded snapshots (not used): {sorted(superseded)}")
    if min(chosen) < FIRST_SNAPSHOT_YEAR:
        raise ValueError(f"A snapshot is built before {FIRST_SNAPSHOT_YEAR}")
    return dict(sorted(chosen.items()))


# =============================================================================
# 7. Site rows
# =============================================================================


def _map_categorical(
    df: pl.DataFrame, gold: str, source: str, mapping: dict[str, str],
    manifest: TransformManifest, name: str,
) -> pl.DataFrame:  # fmt: skip
    """Recode one bronze label column; an unknown label stops the run."""
    out = df.with_columns(
        pl.col(source).replace_strict(mapping, default=None).alias(gold)
    )
    manifest.record_categorical(
        column=gold, map_dict=mapping, bronze_series=out[source], gold_series=out[gold]
    )
    unmapped = out.filter(pl.col(gold).is_null())[source].unique().to_list()
    if unmapped:
        raise ValueError(f"{name}: unmapped {source} values {unmapped}")
    return out


def _check_counties(df: pl.DataFrame, counties: pl.DataFrame, name: str) -> None:
    """Each FIPS is a Georgia county of the dimension, named as HRSA names it."""
    pairs = df.select(COL_COUNTY_FIPS, COL_COUNTY_NAME).unique()
    joined = pairs.join(
        counties, left_on=COL_COUNTY_FIPS, right_on="county_fips", how="left"
    )
    bad = joined.filter(
        pl.col("county_name").is_null()
        | (pl.col("county_name").str.to_lowercase()
           != pl.col(COL_COUNTY_NAME).str.to_lowercase())
    )  # fmt: skip
    if bad.height or pairs[COL_COUNTY_FIPS].n_unique() != pairs.height:
        raise ValueError(f"{name}: county FIPS / name mismatches {bad.rows()[:10]}")


def _normalized(column: str) -> pl.Expr:
    """Lowercase, punctuation to spaces, `suite` -> `ste`, single spaces."""
    return (
        pl.col(column)
        .str.to_lowercase()
        .str.replace_all(r"[^a-z0-9]+", " ")
        .str.replace_all(r"\bsuite\b", "ste")
        .str.strip_chars()
    )


def drop_look_alike_duplicates(
    ga: pl.DataFrame, year: int, manifest: TransformManifest, name: str
) -> tuple[pl.DataFrame, dict]:
    """Drop Look-Alike records that repeat an awardee site of their organization.

    When a Look-Alike organization receives a Health Center Program award,
    HRSA adds its sites to scope under the award while the Look-Alike records
    stay in the list for a time (2026-10-23: both Georgia Look-Alike
    organizations, awarded with sites added 08/01/2026; 279 such pairs
    nationally). One site, two records: the awardee record (the current
    funding status and its hours) is kept. A pair is the same organization id
    with the same normalized site name, address and city; it must agree on
    county, location type, setting and site type, and match one-to-one, or the
    run stops.
    """
    keyed = ga.with_columns(
        _normalized(COL_SITE_NAME).alias("_name"),
        _normalized(COL_SITE_ADDRESS).alias("_address"),
        _normalized(COL_SITE_CITY).alias("_city"),
    )
    keys = [COL_ORG_ID, "_name", "_address", "_city"]
    pairs = keyed.filter(pl.col("program") == "look_alike").join(
        keyed.filter(pl.col("program") == "awardee"),
        on=keys,
        how="inner",
        suffix="_awardee",
    )
    if (
        pairs[COL_SITE_ID].n_unique() != pairs.height
        or pairs[f"{COL_SITE_ID}_awardee"].n_unique() != pairs.height
    ):
        raise ValueError(f"{name}: a Look-Alike/awardee site pair is not one-to-one")
    disagree = pairs.filter(
        pl.any_horizontal(
            pl.col(c) != pl.col(f"{c}_awardee") for c in DUPLICATE_PAIR_AGREES_ON
        )
    )
    if disagree.height:
        raise ValueError(
            f"{name}: {disagree.height} Look-Alike/awardee site pairs disagree on "
            f"{DUPLICATE_PAIR_AGREES_ON}: {disagree.select(COL_SITE_ID).rows()}"
        )
    hours_differ = pairs.filter(
        pl.col(COL_HOURS).ne_missing(pl.col(f"{COL_HOURS}_awardee"))
    ).height
    info = {
        "records_dropped": pairs.height,
        "organizations": pairs[COL_ORG_ID].n_unique(),
        "pairs_with_different_hours": hours_differ,
    }
    manifest.record_filtered(year, pairs.height, DUPLICATE_REASON)
    if pairs.height:
        logger.info(f"{name}: dropped Look-Alike repeats of awardee sites {info}")
    return ga.filter(~pl.col(COL_SITE_ID).is_in(pairs[COL_SITE_ID].implode())), info


def site_rows(
    snap: Snapshot, year: int, counties: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """One typed row per Georgia site: county, the three breakdowns, hours.

    Records the file, its read loss, the national row count as the year's
    bronze count and the non-Georgia rows as a filter; drops Look-Alike
    records that repeat an awardee site (``drop_look_alike_duplicates``) and
    returns that step's counts beside the sites.
    """
    name = snap.path.name
    ga = snap.georgia
    manifest.record_file(
        snap.path, year, "snapshot_v1", snap.national_rows, EXPECTED_COLUMNS
    )
    manifest.record_read_loss(
        year, name, snap.loss["raw_rows"], snap.loss["parsed_rows"]
    )
    manifest.record_bronze(year, snap.national_rows)
    # National file: keep the Georgia sites (county FIPS 13xxx); the rest are
    # every other state and territory.
    manifest.record_filtered(
        year, snap.national_rows - ga.height, "site_not_in_georgia"
    )

    # Hours may be NULL (see build_cube); a NULL match column only stops a
    # record from pairing as a duplicate.
    nulls = {
        c: n
        for c, n in ga.null_count().row(0, named=True).items()
        if n and c != COL_HOURS and c not in MATCH_COLUMNS
    }
    if nulls:
        raise ValueError(f"{name}: NULLs in used Georgia columns {nulls}")
    statuses = ga[COL_STATUS].unique().to_list()
    if statuses != [ACTIVE]:
        raise ValueError(f"{name}: site statuses {statuses}, expected only {ACTIVE}")
    if ga[COL_SITE_ID].n_unique() != ga.height:
        raise ValueError(f"{name}: a Georgia site id is listed more than once")
    if not ga[COL_COUNTY_FIPS].str.contains(r"^13\d{3}$").all():
        raise ValueError(f"{name}: malformed Georgia county FIPS")
    _check_counties(ga, counties, name)

    for gold, (source, mapping) in CATEGORICALS.items():
        ga = _map_categorical(ga, gold, source, mapping, manifest, name)
    ga = _map_categorical(ga, "site_type", COL_SITE_TYPE, SITE_TYPE_MAP, manifest, name)
    ga, duplicates = drop_look_alike_duplicates(ga, year, manifest, name)

    # Hours: a decimal string; strict cast so a non-numeric value stops the run.
    sites = ga.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.col(COL_COUNTY_FIPS).alias("county_fips"),
        *CATEGORICAL_COLUMNS,
        pl.col("site_type").is_in(SERVICE_DELIVERY_TYPES).alias("delivers_services"),
        pl.col(COL_HOURS).cast(pl.Float64, strict=True).alias("hours"),
    )
    out_of_week = sites.filter(
        (pl.col("hours") < 0) | (pl.col("hours") > HOURS_IN_WEEK)
    )
    if out_of_week.height:
        raise ValueError(f"{name}: site hours outside 0-{HOURS_IN_WEEK}: {out_of_week}")
    return sites, duplicates


# =============================================================================
# 8. County x breakdown cube
# =============================================================================


def _expand(sites: pl.DataFrame) -> pl.DataFrame:
    """Each site once per cube cell it belongs to, at county and state level.

    A site belongs to 2^3 cells per level: each breakdown at its value or
    `all`. The state level carries a NULL county.
    """
    levels = {
        "county": sites.with_columns(pl.lit("county").alias("detail_level")),
        "state": sites.with_columns(
            pl.lit("state").alias("detail_level"),
            pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        ),
    }
    parts = []
    for placed in levels.values():
        for rolled in itertools.product((False, True), repeat=len(CATEGORICAL_COLUMNS)):
            parts.append(
                placed.with_columns(
                    pl.lit(ALL).alias(c)
                    for c, roll in zip(CATEGORICAL_COLUMNS, rolled, strict=True)
                    if roll
                )
            )
    return pl.concat(parts)


def cube_vocabulary(sites: pl.DataFrame) -> dict[str, list[str]]:
    """Values seen in Georgia in any snapshot used, in served order (a
    PINNED_VOCAB column keeps every value of its map)."""
    vocab = {}
    for column, (_, mapping) in CATEGORICALS.items():
        seen = set(sites[column].unique().to_list())
        vocab[column] = [
            v
            for v in dict.fromkeys(mapping.values())
            if v in seen or column in PINNED_VOCAB
        ]
    return vocab


def build_cube(
    sites: pl.DataFrame, counties: list[str], vocab: dict[str, list[str]]
) -> pl.DataFrame:
    """Every year x place x breakdown cell, 0 where no site (a real zero).

    Hours sum the service delivery sites; a cell holding a service delivery
    site with no hours is NULL (never a partial sum).
    """
    totals = (
        _expand(sites)
        .group_by(CELL_KEYS)
        .agg(
            pl.len().cast(pl.Int64).alias(ALL_SITES),
            pl.col("delivers_services").sum().cast(pl.Int64).alias(KEY_METRIC),
            pl.col("hours").filter(pl.col("delivers_services")).sum().alias("_hours"),
            (pl.col("delivers_services") & pl.col("hours").is_null())
            .sum()
            .alias("_hours_missing"),
        )
    )
    places = pl.DataFrame(
        {
            "detail_level": ["county"] * len(counties) + ["state"],
            "county_fips": [*counties, None],
        },
        schema={"detail_level": pl.Utf8, "county_fips": pl.Utf8},
    )
    scaffold = pl.DataFrame(
        {"year": sorted(sites["year"].unique().to_list())}, schema={"year": pl.Int32}
    ).join(places, how="cross")
    for column, values in vocab.items():
        scaffold = scaffold.join(
            pl.DataFrame({column: [ALL, *values]}, schema={column: pl.Utf8}),
            how="cross",
        )
    cube = scaffold.join(totals, on=CELL_KEYS, how="left", nulls_equal=True)
    matched = cube.filter(pl.col(ALL_SITES).is_not_null()).height
    if matched != totals.height:
        raise ValueError(f"Cube scaffold kept {matched} of {totals.height} site cells")
    # An unmatched cell has no site: counts and hours are a real 0.
    return cube.with_columns(
        pl.when(pl.col(ALL_SITES).is_null())
        .then(0.0)
        .when(pl.col("_hours_missing") > 0)
        .then(None)
        .otherwise(pl.col("_hours"))
        .alias(HOURS),
        pl.col(*COUNT_COLUMNS).fill_null(0),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
    ).drop("_hours", "_hours_missing")


# =============================================================================
# 9. Reconciliation and run facts (also feed the dated prose)
# =============================================================================


def _total_row(df: pl.DataFrame, year: int, county: bool) -> pl.DataFrame:
    rows = df.filter(
        (pl.col("year") == year)
        & pl.all_horizontal(pl.col(c) == ALL for c in CATEGORICAL_COLUMNS)
    )
    return rows.filter(
        pl.col("county_fips").is_not_null()
        if county
        else pl.col("county_fips").is_null()
    )


def _year_facts(
    year: int, snap: Snapshot, gold: pl.DataFrame, sites: pl.DataFrame
) -> dict:
    """Check one year's gold totals against its site list; return its facts."""
    s = sites.filter(pl.col("year") == year)
    svc = s.filter(pl.col("delivers_services"))
    state = _total_row(gold, year, county=False).row(0, named=True)
    county = _total_row(gold, year, county=True)
    expected = {ALL_SITES: s.height, KEY_METRIC: svc.height}
    got = {ALL_SITES: state[ALL_SITES], KEY_METRIC: state[KEY_METRIC]}
    if got != expected or county[ALL_SITES].sum() != s.height:
        raise ValueError(f"{year}: state row {got} != site list {expected}")
    hours_missing = svc["hours"].null_count()
    if hours_missing == 0 and abs(state[HOURS] - svc["hours"].sum()) > HOURS_TOLERANCE:
        raise ValueError(f"{year}: state hours {state[HOURS]} != site sum")
    return {
        "built": snap.built.isoformat(),
        "retrieved": snap.retrieved.isoformat(),
        "file": snap.path.name,
        "georgia_sites": s.height,
        "service_delivery_sites": svc.height,
        "administrative_only_sites": s.height - svc.height,
        "look_alike_sites": s.filter(pl.col("program") == "look_alike").height,
        "counties_with_a_site": s["county_fips"].n_unique(),
        "counties_without_a_site": county.filter(pl.col(ALL_SITES) == 0).height,
        "counties_without_a_service_delivery_site": county.filter(
            pl.col(KEY_METRIC) == 0
        ).height,
        "service_delivery_sites_without_hours": hours_missing,
        "administrative_only_sites_without_hours": s.filter(
            ~pl.col("delivers_services")
        )["hours"].null_count(),
        "site_hours_min": svc["hours"].min(),
        "site_hours_max": svc["hours"].max(),
        "state_site_hours_per_week": state[HOURS],
        "unknown_setting_sites": s.filter(pl.col("setting") == "unknown").height,
        "unknown_setting_service_delivery_sites": svc.filter(
            pl.col("setting") == "unknown"
        ).height,
    }


def reconcile(
    gold: pl.DataFrame,
    sites: pl.DataFrame,
    snapshots: dict[int, Snapshot],
    manifest: TransformManifest,
    duplicates: dict[int, dict],
) -> dict[int, dict]:
    """Gold totals equal the site list; per-year facts for prose + manifest."""
    facts = {y: _year_facts(y, snap, gold, sites) for y, snap in snapshots.items()}
    for y, f in facts.items():
        f["look_alike_duplicate_records_dropped"] = duplicates[y]["records_dropped"]
    manifest.add_note("per_year_reconciliation", {int(y): f for y, f in facts.items()})
    return facts


def note_gold_shape(manifest: TransformManifest) -> None:
    """Manifest notes on the cube's shape and what stays in bronze."""
    manifest.add_note(
        "gold_rows",
        "Gold rows are a cube of aggregates, not sites: per year, every place "
        "(159 counties + the state row) x every combination of program, "
        "location_type and setting values plus their 'all' totals; 'all' is "
        "added by the transform, so it is in the contract enum but not in the "
        "recorded categorical maps. site_type is recorded as a categorical but "
        "is not a gold column: it routes each site into "
        f"{KEY_METRIC} (service_delivery, administrative_service_delivery) or "
        f"only {ALL_SITES} (administrative).",
    )
    manifest.add_note(
        "not_in_gold",
        {
            "site name, address, city, ZIP, web address, coordinates": (
                "site-level location detail; facility grain is deferred"
            ),
            "BPHC Assigned Number, Health Center Number, BHCMIS id, Medicare "
            "billing number, NPI": "site and organization ids",
            "congressional district, representative and senator names": (
                "public officials; kept in bronze only"
            ),
            "Health Center Operator Description": (
                "nearly every Georgia site is run by the health center itself "
                "(structure doc); kept out to keep the cube modest"
            ),
            "operating schedule and calendar": "Unknown for most sites",
            "grantee organization type, parent organization, border flags, "
            "HHS region, status (Active only, asserted), Site Added to Scope "
            "this Date": "organization attributes, constants or metadata",
            "Operating Hours per Week of administrative-only offices": (
                "not care hours; site_hours_per_week sums service delivery sites"
            ),
        },
    )


# =============================================================================
# 10. Contract text (dated prose derived from the snapshots used)
# =============================================================================


def _long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def _list_dates(facts: dict[int, dict]) -> str:
    return "; ".join(
        f"{y}: built {_long_date(f['built'])}, retrieved {_long_date(f['retrieved'])}"
        for y, f in sorted(facts.items())
    )


def _hours_text(n: float) -> str:
    return f"{n:g}"


def _unknown_setting_text(f: dict, as_of: str) -> str:
    n, svc = f["unknown_setting_sites"], f["unknown_setting_service_delivery_sites"]
    if n and svc == 0:
        return f"on {as_of} all {n} were administrative-only offices"
    return f"{n} sites on {as_of}, {svc} of them delivering services"


def _duplicates_text(f: dict, as_of: str) -> str:
    """The Look-Alike records dropped as repeats of awardee sites."""
    return (
        "A site HRSA lists under both programs (a Look-Alike organization "
        "newly awarded a Health Center Program grant keeps its Look-Alike "
        "records in the list for a time) is counted once, as awardee "
        f"({f['look_alike_duplicate_records_dropped']} Look-Alike records on "
        f"{as_of})."
    )


def year_meaning_text(facts: dict[int, dict]) -> str:
    first = min(facts)
    return (
        "year is the year of the HRSA site list the figures come from: each "
        "year counts the sites listed in scope on one date, the build date of "
        "the latest snapshot taken that year "
        f"({_list_dates(facts)}). It is not a count of sites open at any time "
        "during the year: a site that opened after that date, or closed before "
        "it, is not reflected. HRSA publishes only its current list, so there "
        f"is no year before the first snapshot ({first})."
    )


def limitations_text(facts: dict[int, dict], absent_settings: list[str]) -> str:
    """Contract limitations. Data Talk grounds on a 500-char prefix: the
    one-date meaning, the real zeros and the headline's meaning lead."""
    latest_year = max(facts)
    f = facts[latest_year]
    as_of = _long_date(f["built"])
    absent = ", ".join(SETTING_LABELS[s].lower() for s in absent_settings)
    hours_null = (
        f"none on {as_of}"
        if f["service_delivery_sites_without_hours"] == 0
        else f"{f['service_delivery_sites_without_hours']} on {as_of}"
    )
    return (
        "A count on one date: each year's figures are the sites in HRSA's list "
        f"on that year's snapshot date ({latest_year}: {as_of}), not sites open "
        "during the year, and the series starts with the first snapshot "
        f"({min(facts)}) because HRSA publishes no history. Every Georgia "
        "county has a row and a 0 is a real zero: the list is complete "
        f"({f['counties_without_a_site']} counties had no site on {as_of}). "
        f"The headline, {KEY_METRIC}, counts sites that deliver services "
        "(HRSA site types Service Delivery and Administrative/Service "
        f"Delivery: {f['service_delivery_sites']} statewide); {ALL_SITES} adds "
        "administrative-only offices, which offer no direct patient care "
        f"({f['administrative_only_sites']}). A site is a place, not a measure "
        "of capacity: a mobile van, a seasonal school clinic and a full-time "
        f"clinic each count as one, so read {HOURS} beside it. {HOURS} sums "
        "the weekly operating hours HRSA lists for the counted service "
        "delivery sites, the hours each is typically scheduled to be open for "
        "patient care; a seasonal site's hours apply only in its season, so "
        "the sum overstates year-round availability. A site is counted in the "
        "county HRSA gives for it (one county even for a mobile van that may "
        "travel), which need not be where its patients live. Settings with no "
        f"Georgia site ({absent}) have no rows: their count is 0. "
        f"{_duplicates_text(f, as_of)} Health center sites are one part of "
        "the safety net: rural health clinics, free clinics and most county "
        "health department clinics are not in HRSA's list (a few health "
        "department clinics that operate as health center sites are). "
        "Counts are a stock on one date, so never add them across years: a "
        "site listed in two years is the same site. HRSA suppresses nothing; "
        f"{HOURS} is NULL only where a counted site has no listed hours "
        f"({hours_null}). tract_geoid is always NULL."
    )


USAGE = (
    "Star-schema fact table at state and county grain, one list date per "
    "year. Join the counties dimension on county_fips (NULL on the Georgia "
    "row, which is the sum of the 159 counties); tract_geoid is always NULL. "
    "program, location_type and setting each have an all total that their "
    "values add up to: pin all on every one you are not breaking down, and "
    "add values within one column only, never the all row to its values. "
    "Every county has every combination, 0 where there is none. Counts and "
    "hours add across counties, never across years (each year is the list "
    f"on one date). {KEY_METRIC} is a subset of {ALL_SITES}; their "
    "difference is the administrative-only offices. For average weekly hours "
    f"per site, divide SUM({HOURS}) by SUM({KEY_METRIC}). Read directly "
    "with DuckDB over Parquet."
)

_COUNT_NEVER_NULL = (
    "Never NULL: HRSA's list is complete and suppresses nothing, so a county "
    "or combination with no such site is 0."
)


def _key_columns(facts: dict[int, dict]) -> list[dict]:
    """year and the two geography keys."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": max(facts),
            "description": (
                "Year of the HRSA site list: the build date of the latest "
                f"snapshot taken that year ({_list_dates(facts)}). The figures "
                "are the sites listed on that date, not during the year. See "
                "year_meaning."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS code of the county HRSA gives for the site (its "
                "State and County FIPS code). NULL on the Georgia (state) row. "
                "All 159 counties have rows, 0 where the county had no site."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: sites are counted by county. Kept for the health "
                "domain's standard key shape."
            ),
        },
    ]


def _categorical_columns(
    vocab: dict[str, list[str]], unknown_setting: str, absent: str, duplicates: str
) -> list[dict]:
    """The three breakdowns, each with its all total first in the enum."""
    return [
        {
            "name": "program",
            "type": "string",
            "nullable": False,
            "validValues": [ALL, *vocab["program"]],
            "example": ALL,
            "short_description": (
                "Health Center Program awardee or FQHC Look-Alike site."
            ),
            "description": (
                "HRSA's health center type. awardee = a site of a Health Center "
                "Program awardee, a Federally Qualified Health Center (FQHC) "
                "funded by HRSA's Health Center Program grant (Section 330 of "
                "the Public Health Service Act); look_alike = a site of an FQHC "
                "Look-Alike, which meets the program's requirements and is "
                "certified as an FQHC by HRSA but gets no Health Center Program "
                "grant; all = both, every FQHC site. Both serve patients "
                f"regardless of ability to pay, on a sliding fee. {duplicates} "
                "Both values are always served, so a Look-Alike count of 0 is "
                "a real 0."
            ),
        },
        {
            "name": "location_type",
            "type": "string",
            "nullable": False,
            "validValues": [ALL, *vocab["location_type"]],
            "example": ALL,
            "short_description": "Permanent site, mobile van or seasonal site.",
            "description": (
                "HRSA's site location type (the scope of operations of the "
                "site). permanent = a fixed site; mobile_van = a mobile medical "
                "van; seasonal = a site that operates only part of the year; "
                "all = every location type. HRSA no longer lists intermittent "
                "or migrant voucher screening sites (since 2016)."
            ),
        },
        {
            "name": "setting",
            "type": "string",
            "nullable": False,
            "validValues": [ALL, *vocab["setting"]],
            "example": "school",
            "short_description": "School-based site or other clinic.",
            "description": (
                "HRSA's site setting, the kind of institution the site may be "
                "affiliated with. school = a school-based site; other_clinic = "
                "HRSA's All Other Clinic Types, a site in no special setting; "
                f"unknown = HRSA lists no setting ({unknown_setting}); "
                "all = every setting. HRSA's other settings have no Georgia "
                f"site in any snapshot used ({absent}), so they have no rows: "
                "their count is 0."
            ),
        },
    ]


def _metric_columns(f: dict, as_of: str) -> list[dict]:
    """The key metric, all sites, and the counted sites' weekly hours."""
    return [
        {
            "name": KEY_METRIC,
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "label": "Health Center Sites Delivering Services",
            "example": 3,
            "null_meaning": _COUNT_NEVER_NULL,
            "short_description": (
                "Federally qualified health center sites where patients get "
                "care, on the year's list date."
            ),
            "description": (
                "Health center sites that deliver services to patients: our "
                "count of the sites in HRSA's list whose site type is Service "
                "Delivery Site or Administrative/Service Delivery Site (direct "
                "patient care, alone or with administration), on the "
                f"year's list date ({f['service_delivery_sites']} in Georgia on "
                f"{as_of}). Each site counts once whatever its size or hours: a "
                "mobile van and a full-time clinic are one site each. The state "
                "row is the sum of the counties."
            ),
        },
        {
            "name": ALL_SITES,
            "type": "int64",
            "unit": "count",
            "label": "All Health Center Sites",
            "example": 3,
            "null_meaning": _COUNT_NEVER_NULL,
            "description": (
                "Every site in HRSA's list: the sites that deliver services "
                f"({KEY_METRIC}) plus administrative-only offices (site type "
                "Administrative, which offer no direct patient care) "
                f"({f['georgia_sites']} sites in Georgia on {as_of}, "
                f"{f['administrative_only_sites']} of them administrative-only). "
                f"{ALL_SITES} - {KEY_METRIC} is the administrative-only offices."
            ),
        },
        {
            "name": HOURS,
            "type": "float64",
            "unit": "count",
            "label": "Weekly Operating Hours of Sites Delivering Services",
            "example": 120.0,
            "null_meaning": (
                "NULL where a counted service delivery site has no operating "
                "hours in HRSA's list, so the sum would be partial; "
                f"{f['service_delivery_sites_without_hours']} such sites on "
                f"{as_of}. A cell with no service delivery site is 0."
            ),
            "description": (
                "Total weekly operating hours of the sites counted in "
                f"{KEY_METRIC}: our sum of HRSA's Operating Hours per Week "
                "(the hours a week the site is typically scheduled to be open "
                "for patient care; "
                f"{_hours_text(f['site_hours_min'])} to "
                f"{_hours_text(f['site_hours_max'])} for one Georgia site on "
                f"{as_of}, fractional hours included). Administrative-only "
                "offices are not included. 0 where there is no service "
                "delivery site. A seasonal site's hours apply only in its "
                "season, and hours say when a site is open, not how many "
                "clinicians it has. For average hours per site, divide by "
                f"{KEY_METRIC}."
            ),
        },
    ]


def columns(
    facts: dict[int, dict], vocab: dict[str, list[str]], absent_settings: list[str]
) -> list[dict]:
    """The column declaration (order = gold parquet order); prose dated from
    the latest snapshot used."""
    f = facts[max(facts)]
    as_of = _long_date(f["built"])
    return [
        *_key_columns(facts),
        *_categorical_columns(
            vocab,
            _unknown_setting_text(f, as_of),
            ", ".join(absent_settings),
            _duplicates_text(f, as_of),
        ),
        *_metric_columns(f, as_of),
    ]


def emit_contract(
    facts: dict[int, dict], vocab: dict[str, list[str]], years: list[int]
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    absent_settings = [v for v in SETTING_MAP.values() if v not in vocab["setting"]]
    f = facts[max(facts)]
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How many federally qualified health center sites each Georgia "
            "county and the state had on one date a year: the sites of Health "
            "Center Program awardees (FQHCs funded by HRSA's Section 330 grant) "
            "and of FQHC Look-Alikes, the safety-net clinics that serve "
            "patients regardless of ability to pay, on a sliding fee. The "
            "headline is the number of sites that deliver services to "
            "patients; also served are every site in HRSA's list "
            "(administrative-only offices included) and the counted sites' "
            "total weekly operating hours. Broken down by program (awardee or "
            "Look-Alike), location type (permanent, mobile van, seasonal) and "
            "setting (school-based or other), each with an all total. From "
            "HRSA's list of every Health Center Program site, which shows only "
            "the current state, so each year is one snapshot of the list "
            f"({_list_dates(facts)})."
        ),
        title="Health Center Sites (FQHC)",
        summary=(
            "Federally qualified health center sites delivering care in each "
            "Georgia county, by setting, location type and program."
        ),
        columns=columns(facts, vocab, absent_settings),
        source=(
            "Health Resources and Services Administration (HRSA), Bureau of "
            "Primary Health Care: Health Center Service Delivery and Look-Alike "
            f"Sites ({SITES_CSV}), data.hrsa.gov Data Downloads, latest "
            f"snapshot built {f['built']} and retrieved {f['retrieved']}. "
            f"{CITATION}"
        ),
        source_url=f"{DD_ROOT}/{SITES_CSV}; {DOWNLOAD_PAGE}",
        update_frequency=(
            "snapshot (HRSA rebuilds the list daily; the latest snapshot of "
            "each year is served)"
        ),
        year_range=(years[0], years[-1]),
        limitations=limitations_text(facts, absent_settings),
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        year_meaning=year_meaning_text(facts),
        # HRSA suppresses nothing; a 0 is a real count from a complete list.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "FQHC locations",
                "community clinics",
                "safety net clinics",
                "sliding fee clinics",
                "mobile clinics",
                "school-based health centers",
                "low-cost clinics",
                "FQHC look-alikes",
                "clinic hours",
                "medical clinics",
            ],
            "es": [
                "ubicaciones de FQHC",
                "clínicas comunitarias",
                "clínicas de bajo costo",
                "clínicas móviles",
                "clínicas escolares",
                "centros de salud comunitarios",
                "tarifa según ingresos",
                "horarios de clínicas",
                "centro médico comunitario",
            ],
        },
    )


# =============================================================================
# 11. Pipeline
# =============================================================================


def build_gold(
    sites: pl.DataFrame, counties: list[str], vocab: dict[str, list[str]]
) -> pl.DataFrame:
    """Sites -> the county x breakdown cube with state rows, deduplicated."""
    cube = build_cube(sites, counties, vocab)
    combined = pl.concat(
        harmonize_columns(
            [cube.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (one snapshot per year, each cube cell
    # aggregated once); were a key ever repeated, keep the larger site count.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=ALL_SITES)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined.sort("year", "county_fips", *CATEGORICAL_COLUMNS, nulls_last=False)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    counties_dim = load_counties_dimension()
    if counties_dim.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {counties_dim.height} rows, not 159")
    counties = sorted(counties_dim["county_fips"].to_list())

    snapshots = [read_snapshot(p, d) for d, p in discover_snapshots()]
    used = select_snapshots(snapshots, manifest)
    per_year = {
        year: site_rows(snap, year, counties_dim, manifest)
        for year, snap in used.items()
    }
    sites = pl.concat([s for s, _ in per_year.values()])
    duplicates = {year: d for year, (_, d) in per_year.items()}
    manifest.add_note(
        "look_alike_duplicate_records",
        {
            "rule": (
                "a Look-Alike record whose organization lists an awardee record "
                "with the same normalized site name, address and city is one site "
                "listed twice (an organization awarded while its Look-Alike "
                "records stay in HRSA's list): the awardee record is kept"
            ),
            "by_year": {int(y): d for y, d in duplicates.items()},
        },
    )
    vocab = cube_vocabulary(sites)
    manifest.add_note("cube_vocabulary", vocab)

    combined = build_gold(sites, counties, vocab)
    facts = reconcile(combined, sites, used, manifest, duplicates)
    note_gold_shape(manifest)
    # No §4b mask: counts are built from the list and every site's hours are
    # within 0-168 (site_rows hard-fails otherwise).
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        combined, required_non_null=["year", *CATEGORICAL_COLUMNS, *COUNT_COLUMNS]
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

    emit_contract(facts, vocab, sorted(combined["year"].unique().to_list()))

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
