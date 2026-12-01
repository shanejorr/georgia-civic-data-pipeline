"""Transform ICE detainer records (Deportation Data Project) into gold.

Source: four FOUO Excel workbooks (federal fiscal years 2023-2026) of every
detainer ICE issued nationally, one row per detainer, as ICE produced them
under FOIA (*Hausman v. ICE*) with no DDP processing. The transform keeps the
rows whose receiving jail is in Georgia (`State == 'GEORGIA'`) and aggregates
them into the sub_topic's shared gold shape (`src/etl/immigration/CLAUDE.md`,
"Gold shape"):

- **state rows** - calendar `year` x `month` (`all` + each month) x
  `demographic` x `criminality` x `ice_program` x `citizenship_country` as a
  full cross product with `all` totals, zero-filled (a state zero is real);
- **county rows** - `year` x `county_fips` on the complete 159-county grid
  with every categorical pinned to `all`, then the domain's disclosure-control
  rule (`_shared.suppress_county_cells`): counts below 5 withheld, zero
  included, with complementary suppression.

Measure family (data-cleaning-standards §2a): ONE. Every metric is a count of
the same event - a detainer request - or its outcome: the key metric
`num_detainers` (all requests issued - the topic IS the headcount of where ICE
asks Georgia jails to hold people), `num_detainers_declined` (`Detainer Lift
Reason == 'Detainer Declined by LEA'`) and `num_detainers_honored` (`'Booked
into Detention'`). The lift reason describes what happened to *that*
detainer, so the outcome split is a same-event variant, not a second event.
A `detainer_decline_rate` (declined / detainers) was published through
version 1.x and removed in 2.0.0: Georgia agencies declined only 93 detainers
in the window, so the rate was near zero everywhere at state grain and
withheld in all but a handful of county-years. The declined count stays, and
so does its complement suppression (`complements=`), because the undeclined
remainder is still derivable from the two published counts.

Key decisions (each also recorded on the manifest):

- **Year is the calendar year of `Detainer Prepared Date`** (zero nulls), not
  the workbook's fiscal-year label; `filter_to_coverage` enforces the
  release's 2022-10-01 -> 2026-08-06 window.
- **Dedup, three steps**: (1) rows identical on all 44 source columns are
  collapsed (`unique`); (2) rows whose lift reason is `Duplicate` - ICE's own
  flag for an administratively duplicated request - and (3) rows whose lift
  reason is `Superseding - New Form Issued` - a request replaced by a new
  form that carries the outcome - are excluded from the counts. All are
  `record_filtered` per year.
- **The county is the receiving jail's, never the person's.** Resolved in
  three explicit tiers, all module-level and reviewable: per-facility
  overrides (statewide / federal / ICE / ORR entities -> state rows only; one
  misfiled city), the `<NAME> COUNTY|CO` token in `Detention Facility`
  (+ two spelling fixes) through the shared `add_county_fips`, then
  `CITY_TO_COUNTY` for municipal police departments and city jails. Every
  facility and city lands on the manifest as an effective per-value map, with
  `state_only` for the entities that contribute to state rows alone.
- **§4b**: gold uses only `Detainer Prepared Date`, whose Georgia values all
  parse and all fall inside the coverage window; the corrupt date columns the
  bronze doc lists (`MSC Charge Date` year 0002, `Final Order Date` 1919 ...)
  are not promoted, so no mask is invented for them. The only date rule is
  the coverage filter, recorded as a filter.
- **Dedup tie-break**: `deduplicate_by_levels(..., sort_col="num_detainers")`
  is a formality - both grids are complete cross products built by
  `complete_grid`, so no natural key can repeat; the guard
  `assert_no_natural_key_collisions` runs first regardless.

PII: `Alien File Number` is a FOIA redaction marker and `Anonymized Unique
Identifier` is person-level; both are dropped right after the header lift and
neither is used (the exact-row dedup runs on all 44 columns before the drop).

Usage:
    uv run python -m src.etl.immigration.deportation_data.ice_detainers.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.immigration.deportation_data._shared import (
    ALL,
    CITIZENSHIP_VALUES,
    CRIMINALITY_MAP,
    CRIMINALITY_VALUES,
    DEMOGRAPHIC_VALUES,
    GENDER_MAP,
    ICE_COVERAGE,
    ICE_PROGRAM_MAP,
    ICE_PROGRAM_VALUES,
    MONTHS,
    add_calendar_keys,
    citizenship_key_expr,
    complete_grid,
    county_time_frame,
    cube_aggregate,
    effective_map,
    fill_grid,
    filter_to_coverage,
    georgia_county_fips,
    parse_datetime,
    read_fouo_workbook,
    state_time_frame,
    suppress_county_cells,
)
from src.utils.crosswalks import add_county_fips, load_counties_dimension
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "ice_detainers"
BRONZE_DIR = Path("data/bronze/immigration/deportation_data/ice_detainers")
GOLD_DIR = Path("data/gold/immigration/ice_detainers")

# `2026-08-06_Hausman_DPR_FY2023_LESA-STU_FINAL Highlighted.xlsx` - the FY is
# provenance only (the workbook's fiscal-year cut); gold `year` comes from the
# event date.
FILE_RE = re.compile(r"_DPR_FY(?P<fy>\d{4})_")

# Source columns the transform reads. Everything else in the 44-column sheet
# is dropped immediately after the header lift (memory, and no PII carried).
SRC_DATE = "Detainer Prepared Date"
SRC_STATE = "State"
SRC_CITY = "City"
SRC_FACILITY = "Detention Facility"
SRC_LIFT_REASON = "Detainer Lift Reason"
SRC_CRIMINALITY = "Detainer Prepared Criminality"
SRC_PROGRAM = "TOD Final Program"
SRC_CITIZENSHIP = "Citizenship Country"
SRC_GENDER = "Gender"
# Read only to state, in `limitations`, the share of counted detainers that are
# I-247G advance-notification requests (no 48-hour hold) — not a categorical.
SRC_DETAINER_TYPE = "Detainer Type"
SOURCE_COLUMNS = [
    SRC_DATE,
    SRC_STATE,
    SRC_CITY,
    SRC_FACILITY,
    SRC_LIFT_REASON,
    SRC_CRIMINALITY,
    SRC_PROGRAM,
    SRC_CITIZENSHIP,
    SRC_GENDER,
    SRC_DETAINER_TYPE,
]

GEORGIA = "GEORGIA"
LIFT_DECLINED = "Detainer Declined by LEA"
LIFT_HONORED = "Booked into Detention"
LIFT_DUPLICATE = "Duplicate"
# A detainer lifted because ICE issued a new form for the same person (e.g. the
# I-247A reissued in its May-2025 version). The replacement carries the real
# outcome, so counting both would double-count one request (482 Georgia rows).
LIFT_SUPERSEDED = "Superseding - New Form Issued"

# =============================================================================
# 2. County resolution maps (topic-specific: the receiving jail's county)
# =============================================================================

# `<NAME> COUNTY ...` / `<NAME> CO ...` / `<NAME> CO. ...` - the county token
# most Georgia jail names carry (`GWINNETT COUNTY JAIL`, `COBB CO SHERIFFS OFC
# ADULT DET CTR`, `EFFINGHAM CO. SHERIFF`, `PAULDING CO GEORGIA`).
COUNTY_TOKEN_RE = r"^(.+?)\s+(?:COUNTY|CO)\b"

# Misspelled county tokens observed in the source; the city confirms each
# (`CLARK COUNTY JAIL` is in Athens, `TRUETLEN COUNTY SHERIFF` in Soperton).
COUNTY_TOKEN_FIXES: dict[str, str] = {
    "CLARK": "CLARKE",
    "TRUETLEN": "TREUTLEN",
}

# Receiving entities that are NOT a county or municipal law-enforcement agency:
# the state prison system, federal prisons and the U.S. Marshals, ICE's own
# facilities and hold rooms, federal-contract detention centers, and ORR
# juvenile shelters. A detainer to one of these is not a local sheriff's
# decision, so these rows contribute to state rows only.
STATE_ONLY_FACILITIES: frozenset[str] = frozenset(
    {
        # Georgia Department of Corrections (state prisons, incl. contract-run)
        "GEORGIA DEPT OF CORRECTIO",  # truncated in the source
        "GEORGIA DIAG & CLASS STATE PRISON",
        "GALHOUN STATE PRISON",  # sic - Calhoun State Prison
        "COFFEE CORRECTIONAL FACILITY",
        "MCRAE CORRECTIONAL FACILITY, CCA",
        "MCRAE WOMEN?S FACILITY - 287(G)",
        "JENKINS CORRECTIONAL FACILITY",
        # Other state agency
        "GEORGIA STATE PRTL PST 10",  # Georgia State Patrol post
        # Federal Bureau of Prisons / U.S. Marshals Service
        "ATLANTA U.S. PEN.",
        "JESUP FED.CORR.INST.",
        "USM N DIST GEORGIA",
        "US MARSHALS, N.DIST.GA",
        "US MARSHALS, MIDDLE DIST.GA",
        "US MARSHALS, S.DIST.GA",
        # Federal-contract detention (USMS / ICE), privately operated
        "ROBERT A DEYTON DETENTION FAC",
        "IRWIN COUNTY DETENTION CENTER",  # carries a county token; not the jail
        "STEWART DETENTION CENTER",
        # ICE's own facilities and hold rooms
        "ATLANTA DIST. HOLD RM",
        "SAVANNAH HOLD ROOM",
        "FOLKSTON D RAY ICE PROCESSING CTR",
        "FOLKSTON ANNEX IPC",
        # ORR juvenile shelters (federal contractors)
        "NYAP DULUTH GA",
        "NATIONAL YOUTH ADVOC PRG - GA",
        "LIRS - CHRIS 180 ATLANTA TFC",
        "LIRS-BCS ATLANTA TFC (GA)",
    }
)

# Facilities whose `City` is misfiled in the source. Brookhaven is in DeKalb
# County but the source records its city as ATLANTA, which the city fallback
# would send to Fulton.
FACILITY_COUNTY_OVERRIDES: dict[str, str] = {
    "BROOKHAVEN PD": "DeKalb",
}

# Georgia `City` -> county name (dimension spelling) for the receiving
# facilities that carry no county token - municipal police departments and
# city jails. Built from the bronze: every city observed on such a facility.
# Cities not listed stay state-only (logged + on the manifest as `state_only`).
CITY_TO_COUNTY: dict[str, str] = {
    "ACWORTH": "Cobb",
    "ALPHARETTA": "Fulton",
    "ASHBURN": "Turner",
    "ATHENS": "Clarke",
    # Atlanta City Detention Center, East Point PD, Sandy Springs PD
    "ATLANTA": "Fulton",
    "BYRON": "Peach",
    "CANTON": "Cherokee",
    "CEDARTOWN": "Polk",
    "CHAMBLEE": "DeKalb",
    "CLAXTON": "Evans",
    "COLLEGE PARK": "Fulton",
    "COLUMBUS": "Muscogee",
    "DORAVILLE": "DeKalb",
    "DOUGLAS": "Coffee",  # the city of Douglas (Douglasville is Douglas County)
    "EATONTON": "Putnam",
    "EMERSON": "Bartow",
    "FAIRBURN": "Fulton",
    "FOREST PARK": "Clayton",
    "GROVETOWN": "Columbia",
    "KENNESAW": "Cobb",
    "LILBURN": "Gwinnett",
    "MARIETTA": "Cobb",
    "PEACHTREE CITY": "Fayette",
    "POOLER": "Chatham",
    "QUITMAN": "Brooks",  # the city of Quitman (Quitman County's seat is Georgetown)
    "ROME": "Floyd",
    "ROSWELL": "Fulton",
    "SMYRNA": "Cobb",
    "SOPERTON": "Treutlen",
    "UNION CITY": "Fulton",
    "VILLA RICA": "Carroll",
    "WEST POINT": "Troup",
    "WOODSTOCK": "Cherokee",
}

STATE_ONLY = "state_only"

# =============================================================================
# 3. Gold schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "month",
    "county_fips",
    "demographic",
    "criminality",
    "ice_program",
    "citizenship_country",
    "num_detainers",
    "num_detainers_declined",
    "num_detainers_honored",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "month": pl.Utf8,
    "county_fips": pl.Utf8,
    "demographic": pl.Utf8,
    "criminality": pl.Utf8,
    "ice_program": pl.Utf8,
    "citizenship_country": pl.Utf8,
    "num_detainers": pl.Int64,
    "num_detainers_declined": pl.Int64,
    "num_detainers_honored": pl.Int64,
    "detail_level": pl.Utf8,
}

COUNT_COLUMNS = ["num_detainers", "num_detainers_declined", "num_detainers_honored"]
METRIC_COLUMNS = COUNT_COLUMNS
CATEGORICALS = ["demographic", "criminality", "ice_program", "citizenship_country"]
STATE_CUBE_COLUMNS = ["month"] + CATEGORICALS
NATURAL_KEYS = ["year", "month", "county_fips"] + CATEGORICALS
GRID_KEYS = ["year", "month"] + CATEGORICALS

# One aggregation set for both grains: rows, declined rows, honored rows.
COUNT_AGGS = [
    pl.len().cast(pl.Int64).alias("num_detainers"),
    pl.col("_declined").sum().cast(pl.Int64).alias("num_detainers_declined"),
    pl.col("_honored").sum().cast(pl.Int64).alias("num_detainers_honored"),
]

MONTH_TOKENS = [ALL] + MONTHS


# =============================================================================
# 4. Contract prose and quality checks
# =============================================================================


def _partition_sums_to_total_sql(part_col: str) -> str:
    """State-grain pivot: the `all` value of ``part_col`` equals the sum of its parts.

    One scan with conditional aggregation (never a self-join, §15b). The
    other grain columns form the GROUP BY; `county_fips IS NULL` scopes the
    check to state rows, whose counts are complete (zero-filled).
    """
    others = [c for c in GRID_KEYS if c != part_col]
    group = ", ".join(others)
    return (
        "SELECT COUNT(*) FROM ("
        f"SELECT {group}, "
        f"MAX(CASE WHEN {part_col} = 'all' THEN num_detainers END) AS total, "
        f"SUM(CASE WHEN {part_col} <> 'all' THEN num_detainers END) AS parts "
        "FROM {object} WHERE county_fips IS NULL "
        f"GROUP BY {group}"
        ") WHERE total IS NOT NULL AND parts IS NOT NULL AND total <> parts"
    )


QUALITY_CHECKS: list[dict] = [
    {
        "name": "declined_within_detainers",
        "description": (
            "num_detainers_declined never exceeds num_detainers (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_detainers_declined IS NOT NULL "
            "AND num_detainers IS NOT NULL AND num_detainers_declined > num_detainers"
        ),
        "mustBe": 0,
    },
    {
        "name": "honored_within_detainers",
        "description": (
            "num_detainers_honored never exceeds num_detainers (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_detainers_honored IS NOT NULL "
            "AND num_detainers IS NOT NULL AND num_detainers_honored > num_detainers"
        ),
        "mustBe": 0,
    },
    {
        "name": "declined_plus_honored_within_detainers",
        "description": (
            "Declined and honored are disjoint outcomes of the same detainers, so "
            "their sum never exceeds num_detainers (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_detainers_declined IS NOT NULL "
            "AND num_detainers_honored IS NOT NULL AND num_detainers IS NOT NULL "
            "AND num_detainers_declined + num_detainers_honored > num_detainers"
        ),
        "mustBe": 0,
    },
    {
        "name": "month_vocabulary",
        "description": "month is 'all' or a zero-padded '01'-'12' token.",
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE month IS NULL OR month NOT IN ("
            + ", ".join(f"'{m}'" for m in MONTH_TOKENS)
            + ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rows_are_annual_totals",
        "description": (
            "Structural: county rows (county_fips IS NOT NULL) carry month = 'all' "
            "and every categorical = 'all' - the disclosure-control rule publishes "
            "no county breakdowns."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND ("
            "month <> 'all' OR demographic <> 'all' OR criminality <> 'all' "
            "OR ice_program <> 'all' OR citizenship_country <> 'all')"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_rows_have_complete_counts",
        "description": (
            "Structural: state rows are a zero-filled full cross product, so no "
            "count is NULL there (suppression applies to county rows only)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND ("
            "num_detainers IS NULL OR num_detainers_declined IS NULL "
            "OR num_detainers_honored IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_gender_parts_within_total",
        "description": (
            "At state grain, male + female <= all per (year, month, criminality, "
            "ice_program, citizenship_country): ICE's `Unknown` gender counts toward "
            "`all` only. Conditional-aggregation pivot, not a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "SELECT year, month, criminality, ice_program, citizenship_country, "
            "MAX(CASE WHEN demographic = 'all' THEN num_detainers END) AS total, "
            "MAX(CASE WHEN demographic = 'male' THEN num_detainers END) AS male, "
            "MAX(CASE WHEN demographic = 'female' THEN num_detainers END) AS female "
            "FROM {object} WHERE county_fips IS NULL "
            "GROUP BY year, month, criminality, ice_program, citizenship_country"
            ") WHERE total IS NOT NULL AND male IS NOT NULL AND female IS NOT NULL "
            "AND male + female > total"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_months_sum_to_annual_total",
        "description": (
            "At state grain the month = 'all' row equals the sum of the monthly rows "
            "per (year, demographic, criminality, ice_program, citizenship_country)."
        ),
        "dimension": "consistency",
        "query": _partition_sums_to_total_sql("month"),
        "mustBe": 0,
    },
    {
        "name": "state_criminality_parts_sum_to_total",
        "description": (
            "At state grain criminality = 'all' equals the sum of its three parts "
            "(the source column has no nulls, so the partition is exhaustive)."
        ),
        "dimension": "consistency",
        "query": _partition_sums_to_total_sql("criminality"),
        "mustBe": 0,
    },
    {
        "name": "state_ice_program_parts_sum_to_total",
        "description": (
            "At state grain ice_program = 'all' equals the sum of its parts (the "
            "source column has no nulls, so the partition is exhaustive)."
        ),
        "dimension": "consistency",
        "query": _partition_sums_to_total_sql("ice_program"),
        "mustBe": 0,
    },
    {
        "name": "state_citizenship_parts_sum_to_total",
        "description": (
            "At state grain citizenship_country = 'all' equals the sum of its parts "
            "(every raw label maps to a country, `other` or `unknown`)."
        ),
        "dimension": "consistency",
        "query": _partition_sums_to_total_sql("citizenship_country"),
        "mustBe": 0,
    },
    # --- County-grid structural facts the disclosure design depends on (raised by
    # the Claude review): the generic disclosure check only catches counts in
    # [1, 5) and cannot see a missing row, a published zero, or a county rollup
    # that exceeds the state total.
    {
        "name": "county_grid_complete",
        "description": (
            "Structural: the county file is a complete 159-county grid in every "
            "year, so a withheld cell is indistinguishable from an absent county."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS c FROM {object} "
            "WHERE county_fips IS NOT NULL GROUP BY year) WHERE c <> 159"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_counts_never_zero",
        "description": (
            "The county rule withholds zero as well as 1-4, so no county count "
            "column ever publishes a 0 (the generic validator only rejects 1-4)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND ("
            "num_detainers = 0 OR num_detainers_declined = 0 OR "
            "num_detainers_honored = 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rollup_within_state_total",
        "description": (
            "Published county detainers never sum to more than the state annual "
            "total (state-only facilities make the county rollup strictly smaller)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, "
            "SUM(CASE WHEN county_fips IS NOT NULL THEN num_detainers END) "
            "AS county_sum, "
            "MAX(CASE WHEN county_fips IS NULL AND month = 'all' AND "
            "demographic = 'all' AND criminality = 'all' AND ice_program = 'all' AND "
            "citizenship_country = 'all' THEN num_detainers END) AS state_total "
            "FROM {object} GROUP BY year) "
            "WHERE county_sum IS NOT NULL AND state_total IS NOT NULL "
            "AND county_sum > state_total"
        ),
        "mustBe": 0,
    },
]


def _limitations(
    resolved_share: float,
    state_only_detainers: int,
    outstanding_share: float,
    notification_share: float,
) -> str:
    return (
        "'Detainer' here is every form ICE's detainer system issued: about "
        f"{1 - notification_share:.0%} of counted Georgia detainers are I-247A "
        "immigration detainers (a request to hold the person up to 48 hours past "
        f"release) and about {notification_share:.0%} are I-247G requests for "
        "advance notification of release, which ask the jail to notify ICE but "
        "not to hold anyone; the two are counted together and the form type is "
        "not broken out in this pass. "
        "Calendar years, not federal fiscal years: `year` and `month` come from "
        "`Detainer Prepared Date`, so figures here will NOT match ICE's own or "
        "DDP's published FY totals (federal FY runs October 1 - September 30). "
        "Coverage is the release window 2022-10-01 through 2026-08-06: calendar "
        "2022 is October-December only and 2026 stops on 6 August, so both end "
        "years are partial and a year-over-year chart dips at both ends. "
        "The source workbooks hold 740,601 rows nationally against the ~610K "
        "the Deportation Data Project page advertises; the observed count is "
        "treated as authoritative and no rows were dropped to reconcile. Three "
        "dedup rules apply before counting: rows identical on all 44 source "
        "columns are collapsed; detainers ICE itself marked `Duplicate` in the "
        "lift reason are excluded; and detainers marked `Superseding - New Form "
        "Issued` (replaced by a new form, which carries the outcome) are "
        "excluded so one request is not counted twice. "
        "Geography is the RECEIVING JAIL'S county, never the person's residence: "
        "`county_fips` is derived from the jail or sheriff's office named in "
        "`Detention Facility` (and its city), so a county's rows measure "
        "detainers lodged at that county's jails. Detainers sent to statewide "
        "or federal facilities (the Georgia Department of Corrections, federal "
        "prisons, the U.S. Marshals, ICE's own facilities, ORR shelters) cannot "
        "be placed in a county and appear in state rows only; that includes "
        "the Irwin County Detention Center, a private federal-contract "
        "facility rather than the county sheriff's jail, so Irwin County's rows "
        "hold only detainers sent to its sheriff - "
        f"{resolved_share:.1%} of Georgia detainers ({state_only_detainers:,} "
        "state-only) resolved to a county, so county rows sum to slightly less "
        "than the state total. "
        "Disclosure control (the platform's own rule; the source has none): "
        "county rows are annual totals with every categorical pinned to `all` "
        "(`month` and `citizenship_country` are published at state grain only), "
        "on a complete 159-county x 5-year grid; any county count below 5 - "
        "ZERO INCLUDED - is withheld as NULL, with complementary suppression so "
        "a withheld cell cannot be recovered by subtraction. A county NULL "
        "therefore means 'fewer than five, possibly none', never a real zero; "
        "state rows are complete and a state 0 is a real zero. "
        "`demographic` is ICE's own gender determination (`Male` / `Female`), "
        "not self-reported; ICE's `Unknown` counts toward `all` only, so male + "
        "female is at most `all`. "
        f"Outstanding detainers - NULL lift reason, {outstanding_share:.0%} of "
        "Georgia detainers in the window (27 percent nationally) - "
        "remain in num_detainers, so declined and honored counts are shares "
        "of ALL detainers issued in the cell, not of resolved detainers; the "
        "two are disjoint outcomes and never sum to the total. Declines are "
        "rare in Georgia (93 in the window), so at county grain the declined "
        "count is withheld almost everywhere; the state series carries the "
        "signal."
    )


# Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level.
COUNTY_NULL_MEANING = (
    "withheld: fewer than 5, including zero - county rows only; state rows are complete"
)

CONTRACT_COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "Calendar year the detainer was prepared (from Detainer Prepared "
            "Date) - NOT the federal fiscal year ICE reports by. 2022 covers "
            "October-December only; 2026 runs through 6 August."
        ),
    },
    {
        "name": "month",
        "type": "string",
        "nullable": False,
        "validValues": MONTH_TOKENS,
        "example": "all",
        "short_description": "Calendar month, or 'all' for the annual total.",
        "description": (
            "Calendar month the detainer was prepared, '01'-'12', or 'all' "
            "for the calendar-year total. County rows carry 'all' only "
            "(monthly counts are published at state grain)."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13135",
        "description": (
            "5-digit FIPS of the county whose jail or sheriff's office "
            "RECEIVED the detainer (from the Detention Facility name and "
            "city) - the receiving agency's county, not the person's "
            "residence. NULL on state rows. Detainers to statewide or "
            "federal facilities (state prisons, U.S. Marshals, federal "
            "prisons, ICE facilities, ORR shelters) have no county and "
            "appear in state rows only."
        ),
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": DEMOGRAPHIC_VALUES,
        "example": "all",
        "description": (
            "ICE's own gender determination (agency-assigned, not "
            "self-reported): 'male', 'female', or 'all'. ICE's 'Unknown' "
            "counts toward 'all' only, so male + female is at most 'all'. "
            "County rows carry 'all' only."
        ),
    },
    {
        "name": "criminality",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + CRIMINALITY_VALUES,
        "example": "convicted_criminal",
        "short_description": "Criminal history when the detainer was issued.",
        "description": (
            "ICE's criminality classification when the detainer was "
            "prepared: 'convicted_criminal' (a criminal conviction on "
            "record), 'pending_criminal_charges', or "
            "'other_immigration_violator' (neither); 'all' = total. County "
            "rows carry 'all' only."
        ),
    },
    {
        "name": "ice_program",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + ICE_PROGRAM_VALUES,
        "example": "criminal_alien_program",
        "short_description": "ICE program that issued the detainer.",
        "description": (
            "ICE enforcement program responsible for the detainer (TOD "
            "Final Program), collapsed to the shared vocabulary: "
            "'criminal_alien_program' (jail-based screening; most Georgia "
            "detainers), '287g_program' (the 287(g) jail-enforcement "
            "model) and '287g_task_force' (the 287(g) task-force model - "
            "different programs, kept distinct), 'fugitive_operations', "
            "'docket_control', 'alternatives_to_detention', 'other'; "
            "'all' = total. 'border_patrol' is in the vocabulary but has "
            "no Georgia detainers. County rows carry 'all' only."
        ),
    },
    {
        "name": "citizenship_country",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + CITIZENSHIP_VALUES,
        "example": "mexico",
        "short_description": ("Citizenship country (22 named, else 'other')."),
        "description": (
            "Citizenship country as recorded by ICE, mapped to the "
            "sub_topic's shared vocabulary: the 22 countries most frequent "
            "among Georgia records across the ICE and EOIR sources, "
            "'other' for every other country, 'unknown' for stateless / "
            "unknown labels; 'all' = total. Published at state grain "
            "only - county rows carry 'all'."
        ),
    },
    {
        "name": "num_detainers",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 4723,
        "short_description": "Detainers ICE issued to the jail(s) in the cell.",
        "description": (
            "Number of detainers ICE prepared for jails in the cell, after "
            "collapsing rows identical on all source columns and excluding "
            "requests ICE itself flagged 'Duplicate' or 'Superseding - New "
            "Form Issued' (a request replaced by a new form; the replacement "
            "carries the outcome). The headline metric: where ICE asks "
            "Georgia jails to hold - or, for the I-247G notification forms "
            "that are about a fifth of the count, to notify it about - people. "
            "Includes detainers still "
            "outstanding (no lift reason). State rows are complete "
            "(a 0 is a real zero); county counts below 5, zero included, "
            "are withheld as NULL."
        ),
    },
    {
        "name": "num_detainers_declined",
        "type": "int64",
        "unit": "count",
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 23,
        "short_description": "Detainers the receiving agency declined.",
        "description": (
            "Detainers whose lift reason is 'Detainer Declined by LEA' - "
            "the receiving law-enforcement agency did not hold the person "
            "for ICE. Rare in Georgia (93 statewide in the window), so at "
            "county grain this is withheld (NULL) almost everywhere. "
            "County counts below 5, zero included, are withheld, plus "
            "complementary suppression when the undeclined remainder "
            "would be below 5."
        ),
    },
    {
        "name": "num_detainers_honored",
        "type": "int64",
        "unit": "count",
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 2604,
        "short_description": ("Detainers that ended with the person in ICE custody."),
        "description": (
            "Detainers whose lift reason is 'Booked into Detention' - ICE "
            "took custody. A same-event outcome alongside declined; the two "
            "do not sum to num_detainers because other outcomes (released "
            "before ICE arrived, prosecutorial discretion, "
            "still outstanding) are not broken out. County counts below 5, "
            "zero included, are withheld as NULL."
        ),
    },
]


# =============================================================================
# 5. Bronze reading and event preparation
# =============================================================================


def _fiscal_year(path: Path) -> int:
    match = FILE_RE.search(path.name)
    if not match:
        raise ValueError(f"cannot read the fiscal-year label from {path.name}")
    return int(match["fy"])


def read_georgia_detainers(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read one FOUO workbook and return its Georgia rows (all 44 columns).

    The national frame is dropped as soon as the Georgia rows are extracted so
    four ~200k-row all-Utf8 workbooks never sit in memory together. The
    per-calendar-year bronze count recorded here is the Georgia row count -
    the input the gold is built from - while `record_file` keeps the whole
    workbook's row count for comparison with the bronze structure doc.
    """
    fiscal_year = _fiscal_year(path)
    logger.info(f"Processing {path.name} (FY{fiscal_year})")
    national = read_fouo_workbook(path)
    missing = [c for c in SOURCE_COLUMNS if c not in national.columns]
    if missing:
        raise ValueError(f"{path.name}: expected source columns missing: {missing}")
    national_rows = national.height
    manifest.record_file(
        path, fiscal_year, "fouo_workbook", national_rows, national.columns
    )
    # Excel has no parse loss (calamine returns every sheet row); recorded so
    # the read-loss ledger shows the file was accounted for.
    manifest.record_read_loss(fiscal_year, path.name, national_rows, national_rows)

    # Exact-match filter on the receiving jail's state. The column is the
    # facility's state, so this selects detainers lodged AT Georgia jails.
    georgia = national.filter(pl.col(SRC_STATE) == GEORGIA)
    del national
    georgia = georgia.with_columns(parse_datetime(SRC_DATE).alias("_event_date"))
    unparsed = georgia["_event_date"].null_count()
    if unparsed:
        logger.warning(
            f"{path.name}: {unparsed} Georgia rows with unparseable {SRC_DATE}"
        )
    for year, n in (
        georgia.group_by(pl.col("_event_date").dt.year().alias("_y"))
        .len()
        .sort("_y")
        .iter_rows()
    ):
        manifest.record_bronze(int(year or 0), int(n))
    logger.info(f"{path.name}: {georgia.height:,} Georgia rows of {national_rows:,}")
    return georgia


def dedup_events(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Apply the three dedup rules and record each per calendar year.

    1. Rows identical on all 44 source columns (the derived `_event_date` is a
       pure function of one of them, so it cannot split a duplicate pair).
    2. Rows ICE marked `Duplicate` in the lift reason - an administratively
       duplicated request that would otherwise inflate num_detainers.
    3. Rows ICE marked `Superseding - New Form Issued` - the request was
       replaced by a new form, which carries the real outcome.
    """
    source_cols = [c for c in df.columns if not c.startswith("_")]
    year = pl.col("_event_date").dt.year().alias("_y")

    exact = df.unique(subset=source_cols, keep="first", maintain_order=True)
    dropped = df.height - exact.height
    if dropped:
        per_year = (
            df.with_columns(year)
            .group_by("_y")
            .len()
            .join(
                exact.with_columns(year).group_by("_y").len(), on="_y", suffix="_kept"
            )
            .with_columns((pl.col("len") - pl.col("len_kept")).alias("_dropped"))
            .filter(pl.col("_dropped") > 0)
            .sort("_y")
        )
        for y, n in per_year.select("_y", "_dropped").iter_rows():
            manifest.record_filtered(
                int(y), int(n), "exact duplicate row (all 44 source columns identical)"
            )
        logger.info(f"Dropped {dropped:,} exact duplicate rows -> {exact.height:,}")

    for label, reason in (
        (LIFT_DUPLICATE, "lift reason Duplicate - administratively duplicated request"),
        (
            LIFT_SUPERSEDED,
            "lift reason Superseding - New Form Issued - request replaced by a "
            "new form that carries the outcome",
        ),
    ):
        is_reason = pl.col(SRC_LIFT_REASON) == label
        hit = exact.filter(is_reason)
        if hit.height:
            for y, n in hit.group_by(year).len().sort("_y").iter_rows():
                manifest.record_filtered(int(y), int(n), reason)
            sample = hit.select(SRC_FACILITY).head(3)[SRC_FACILITY].to_list()
            logger.info(
                f"Excluded {hit.height:,} rows with lift reason {label!r} "
                f"(e.g. {sample}) -> {exact.height - hit.height:,}"
            )
        exact = exact.filter(~is_reason.fill_null(False))
    return exact


def recode_categoricals(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Map the four categoricals onto the shared vocabularies + record each."""
    out = df.with_columns(
        # ICE gender -> demographics FK. `Unknown` maps to NULL so those rows
        # count toward the `all` demographic only (cube_aggregate semantics).
        pl.col(SRC_GENDER)
        .replace_strict(GENDER_MAP, default=None)
        .alias("demographic"),
        pl.col(SRC_CRIMINALITY).replace_strict(CRIMINALITY_MAP).alias("criminality"),
        pl.col(SRC_PROGRAM).replace_strict(ICE_PROGRAM_MAP).alias("ice_program"),
        citizenship_key_expr(SRC_CITIZENSHIP).alias("citizenship_country"),
        (pl.col(SRC_LIFT_REASON) == LIFT_DECLINED).fill_null(False).alias("_declined"),
        (pl.col(SRC_LIFT_REASON) == LIFT_HONORED).fill_null(False).alias("_honored"),
    )
    # The effective gender map names where every raw value lands: `Unknown`
    # produces no gender row, only the `all` total, so it is recorded as `all`.
    manifest.record_categorical(
        "demographic",
        {**GENDER_MAP, "Unknown": ALL},
        bronze_series=out[SRC_GENDER],
        gold_series=out["demographic"].fill_null(ALL),
    )
    manifest.record_categorical(
        "criminality", CRIMINALITY_MAP, out[SRC_CRIMINALITY], out["criminality"]
    )
    manifest.record_categorical(
        "ice_program", ICE_PROGRAM_MAP, out[SRC_PROGRAM], out["ice_program"]
    )
    manifest.record_categorical(
        "citizenship_country",
        effective_map(out[SRC_CITIZENSHIP], citizenship_key_expr(SRC_CITIZENSHIP)),
        out[SRC_CITIZENSHIP],
        out["citizenship_country"],
    )
    return out


# =============================================================================
# 6. County resolution (the receiving jail's county)
# =============================================================================


def _assert_county_names_resolve(names: dict[str, str], label: str) -> None:
    """Fail loudly if a hand-authored county name is not in the counties dimension."""
    frame = pl.DataFrame({"_name": sorted(set(names.values()))})
    unresolved = add_county_fips(frame, "_name").filter(pl.col("county_fips").is_null())
    if unresolved.height:
        raise ValueError(
            f"{label}: county names not in the counties dimension: "
            f"{unresolved['_name'].to_list()}"
        )


def _facility_lookup(events: pl.DataFrame) -> pl.DataFrame:
    """One row per distinct (facility, city) with its resolved county, in three tiers.

    1. Overrides - `STATE_ONLY_FACILITIES` (statewide / federal / ICE / ORR
       entities contribute to state rows only) and
       `FACILITY_COUNTY_OVERRIDES` (a misfiled city).
    2. The `<NAME> COUNTY|CO` token in the facility name (with
       `COUNTY_TOKEN_FIXES`), resolved by the shared `add_county_fips`.
    3. `CITY_TO_COUNTY` for the remaining local agencies (city police, city
       jails); a city not in the map stays state-only (`unmapped_city`).

    Returns `_method`, `_county_name` (the tier's name), `county_fips`, and the
    dimension's canonical `county_name`.
    """
    facilities = (
        events.group_by(SRC_FACILITY, SRC_CITY).len().sort("len", descending=True)
    )
    facility = pl.col(SRC_FACILITY)
    token = facility.str.extract(COUNTY_TOKEN_RE, 1).replace(COUNTY_TOKEN_FIXES)
    facilities = facilities.with_columns(token.alias("_token"))
    facilities = add_county_fips(facilities, "_token", output_col="_token_fips")

    is_state_only = facility.is_in(list(STATE_ONLY_FACILITIES))
    override_name = facility.replace_strict(FACILITY_COUNTY_OVERRIDES, default=None)
    city_name = pl.col(SRC_CITY).replace_strict(CITY_TO_COUNTY, default=None)
    facilities = facilities.with_columns(
        pl.when(is_state_only)
        .then(pl.lit(STATE_ONLY))
        .when(override_name.is_not_null())
        .then(pl.lit("override"))
        .when(pl.col("_token_fips").is_not_null())
        .then(pl.lit("facility_token"))
        .when(city_name.is_not_null())
        .then(pl.lit("city"))
        .otherwise(pl.lit("unmapped_city"))
        .alias("_method"),
        # The county NAME each tier produced (state-only entities get none).
        pl.when(is_state_only)
        .then(None)
        .when(override_name.is_not_null())
        .then(override_name)
        .when(pl.col("_token_fips").is_not_null())
        .then(pl.col("_token").str.to_titlecase())
        .otherwise(city_name)
        .alias("_county_name"),
    )
    # Resolve the chosen name through the shared crosswalk (title-cased tokens
    # like `Athens-Clarke` or `Dekalb` normalize identically to the dimension),
    # then carry the dimension's own spelling (`DeKalb`, `Clarke`) for the
    # manifest so the review reads canonical county names.
    return add_county_fips(facilities, "_county_name").join(
        load_counties_dimension().select("county_fips", "county_name"),
        on="county_fips",
        how="left",
    )


def _log_resolution(facilities: pl.DataFrame) -> None:
    """Log the tier breakdown + the largest state-only facilities; raise below 90%."""
    by_method = (
        facilities.group_by("_method")
        .agg(pl.col("len").sum())
        .sort("len", descending=True)
    )
    total = int(facilities["len"].sum())
    resolved = int(facilities.filter(pl.col("county_fips").is_not_null())["len"].sum())
    share = resolved / total if total else 0.0
    logger.info(f"County resolution by tier: {by_method.to_dicts()}")
    logger.info(
        f"County resolution: {resolved:,} of {total:,} Georgia detainers "
        f"({share:.1%}) placed in a county; {total - resolved:,} state-only"
    )
    unresolved = facilities.filter(pl.col("county_fips").is_null()).head(8)
    logger.info(
        "Largest state-only facilities: "
        f"{unresolved.select(SRC_FACILITY, SRC_CITY, 'len', '_method').to_dicts()}"
    )
    unmapped_city = facilities.filter(pl.col("_method") == "unmapped_city")
    if unmapped_city.height:
        logger.warning(
            f"{unmapped_city['len'].sum():,} detainers at facilities whose city is "
            "not in CITY_TO_COUNTY (kept state-only): "
            f"{unmapped_city.select(SRC_FACILITY, SRC_CITY, 'len').to_dicts()}"
        )
    if share < 0.90:
        raise ValueError(
            f"only {share:.1%} of Georgia detainers resolved to a county - investigate "
            "the facility / city maps before proceeding"
        )


def _record_resolution(facilities: pl.DataFrame, manifest: TransformManifest) -> None:
    """Manifest: facility -> canonical county name; city -> county name (city tier).

    Values are names, not FIPS, so every placement is auditable by eye;
    `state_only` marks the entities that contribute to state rows alone. The
    city map is the effective slice - only cities that reached the city tier.
    """
    facilities = facilities.with_columns(
        pl.col("county_name").fill_null(STATE_ONLY).alias("_gold_name")
    )
    facility_map = dict(
        zip(facilities[SRC_FACILITY].to_list(), facilities["_gold_name"].to_list())
    )
    manifest.record_categorical(
        "detention_facility_county",
        facility_map,
        bronze_series=facilities[SRC_FACILITY],
        gold_series=facilities["_gold_name"],
    )
    city_tier = facilities.filter(pl.col("_method").is_in(["city", "unmapped_city"]))
    if city_tier.height:
        city_map = {
            c: CITY_TO_COUNTY.get(c, STATE_ONLY)
            for c in city_tier[SRC_CITY].unique().to_list()
        }
        manifest.record_categorical(
            "city_county",
            city_map,
            bronze_series=city_tier[SRC_CITY],
            gold_series=city_tier["_gold_name"],
        )


def resolve_facility_counties(
    events: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Attach `county_fips` = the receiving facility's county; NULL = state only.

    Built on the distinct (facility, city) pairs (`_facility_lookup`), logged
    and gated at 90 percent resolution (`_log_resolution`), recorded on the
    manifest (`_record_resolution`), then joined back onto the events.
    """
    _assert_county_names_resolve(FACILITY_COUNTY_OVERRIDES, "FACILITY_COUNTY_OVERRIDES")
    _assert_county_names_resolve(CITY_TO_COUNTY, "CITY_TO_COUNTY")
    facilities = _facility_lookup(events)
    _log_resolution(facilities)
    _record_resolution(facilities, manifest)

    lookup = facilities.select(SRC_FACILITY, SRC_CITY, "county_fips")
    out = events.join(lookup, on=[SRC_FACILITY, SRC_CITY], how="left", nulls_equal=True)
    if out.height != events.height:
        raise RuntimeError("facility lookup join changed the row count")
    return out


# =============================================================================
# 7. Gold grains
# =============================================================================


def build_state_rows(events: pl.DataFrame) -> pl.DataFrame:
    """Full cross product year x month x demographic x categoricals, zero-filled."""
    cube = cube_aggregate(events, ["year"], STATE_CUBE_COLUMNS, COUNT_AGGS)
    grid = complete_grid(
        state_time_frame(ICE_COVERAGE),
        {
            "demographic": DEMOGRAPHIC_VALUES,
            "criminality": [ALL] + CRIMINALITY_VALUES,
            "ice_program": [ALL] + ICE_PROGRAM_VALUES,
            "citizenship_country": [ALL] + CITIZENSHIP_VALUES,
        },
    )
    filled = fill_grid(grid, cube, GRID_KEYS, zero_cols=COUNT_COLUMNS)
    logger.info(
        f"State grain: {filled.height:,} grid rows from {cube.height:,} cube cells"
    )
    return filled.with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def build_county_rows(events: pl.DataFrame) -> pl.DataFrame:
    """year x county_fips annual totals on the complete 159-county grid (raw counts)."""
    placed = events.filter(pl.col("county_fips").is_not_null())
    agg = (
        placed.group_by(["year", "county_fips"])
        .agg(COUNT_AGGS)
        .with_columns([pl.lit(ALL).alias(c) for c in ["month"] + CATEGORICALS])
    )
    grid = complete_grid(
        county_time_frame(ICE_COVERAGE),
        {c: [ALL] for c in CATEGORICALS},
        county_fips=georgia_county_fips(),
    )
    filled = fill_grid(
        grid,
        agg,
        ["year", "month", "county_fips"] + CATEGORICALS,
        zero_cols=COUNT_COLUMNS,
    )
    logger.info(
        f"County grain: {filled.height:,} grid rows ({agg.height:,} county-years with "
        f"detainers, {placed.height:,} detainers placed)"
    )
    return filled.with_columns(pl.lit("county").alias("detail_level"))


# =============================================================================
# 8. main()
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read each workbook, keep Georgia rows; concat the bronze-shaped frames.
    paths = sorted(BRONZE_DIR.glob("*.xlsx"))
    if not paths:
        raise RuntimeError(f"no workbooks found in {BRONZE_DIR}")
    frames = [read_georgia_detainers(p, manifest) for p in paths]
    source_cols = frames[0].columns
    frames = harmonize_columns(
        frames, source_cols, {c: pl.Utf8 for c in source_cols if c != "_event_date"}
    )
    events = pl.concat(frames)
    del frames
    logger.info(f"Georgia rows across {len(paths)} workbooks: {events.height:,}")

    # 2. Dedup (exact rows, then ICE's Duplicate and Superseding flags), window,
    #    then drop every column gold does not need (incl. the PII columns).
    events = dedup_events(events, manifest)
    events = filter_to_coverage(events, "_event_date", ICE_COVERAGE, manifest)
    events = add_calendar_keys(
        events.select(SOURCE_COLUMNS + ["_event_date"]), "_event_date"
    )
    logger.info(f"Georgia detainers counted: {events.height:,}")

    # 3. Categoricals + the receiving jail's county.
    events = recode_categoricals(events, manifest)
    events = resolve_facility_counties(events, manifest)

    # 4. Two grains, harmonized + combined; county disclosure control.
    state = build_state_rows(events)
    county = build_county_rows(events)
    combined = pl.concat(
        harmonize_columns([state, county], STANDARD_COLUMNS, TARGET_TYPES)
    )
    combined, suppression = suppress_county_cells(
        combined,
        count_cols=COUNT_COLUMNS,
        complements=[("num_detainers_declined", "num_detainers")],
    )
    suppression.log()
    suppression.record(manifest)

    # 5. Geography nulling, collision guard, dedup (a formality on complete grids).
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    # Tie-break: both grids are complete cross products built by complete_grid,
    # so no key repeats; sort_col documents the rule the shared dedup would apply.
    combined = deduplicate_by_levels(
        combined,
        {
            "county": NATURAL_KEYS,
            "state": [k for k in NATURAL_KEYS if k != "county_fips"],
        },
        sort_col="num_detainers",
    )

    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(combined, required_non_null=["year", "month"])

    # 6. Manifest stats on the final frame, export, manifest.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 7. Contract.
    total = int(events.height)
    placed = int(events["county_fips"].is_not_null().sum())
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Immigration detainers ICE issued to jails and prisons in Georgia, "
            "October 2022 through 6 August 2026, from the ICE detainer records "
            "released under FOIA (Hausman v. ICE) and published by the "
            "Deportation Data Project. Most are I-247A detainers asking a jail "
            "to hold someone up to 48 hours past release so ICE can take "
            "custody; about a fifth are I-247G requests for advance notification "
            "of release, which ask for notice rather than a hold. Counts of "
            "detainers issued, declined by the receiving agency, and honored "
            "(the person booked into ICE detention), by calendar month, ICE's "
            "gender determination, criminal history at issuance, the ICE program "
            "that issued the detainer, and citizenship country at state level; "
            "annual totals by the receiving jail's county."
        ),
        title="ICE Detainers Issued to Georgia Jails",
        summary=(
            "Detainers ICE sent to Georgia jails each month, how many were declined "
            "or honored, and annual totals by the receiving jail's county."
        ),
        columns=CONTRACT_COLUMNS,
        source=(
            "U.S. Immigration and Customs Enforcement, ERO LESA Statistical "
            "Tracking Unit - detainer records released under FOIA (Hausman v. "
            "ICE), published unprocessed by the Deportation Data Project"
        ),
        source_url="https://deportationdata.org/data/ice.html",
        update_frequency="irregular",
        year_range=(2022, 2026),
        limitations=_limitations(
            placed / total if total else 0.0,
            total - placed,
            (int(events[SRC_LIFT_REASON].is_null().sum()) / total if total else 0.0),
            (
                int(
                    events[SRC_DETAINER_TYPE]
                    .cast(pl.Utf8)
                    .str.starts_with("I247G")
                    .fill_null(False)
                    .sum()
                )
                / total
                if total
                else 0.0
            ),
        ),
        quality_checks=QUALITY_CHECKS,
        suppressed_to_null=True,
        # Every published 0 is real: county 0-4 are NULLed (domain doc).
        zero_is_real=True,
        default_detail="states",
        # 2.0.0 (2026-09): breaking - `detainer_decline_rate` removed (93
        # Georgia declines in the window; the declined count stays).
        version="2.0.0",
        search_aliases={
            "en": [
                "ICE holds",
                "immigration holds",
                "police holds",
                "migrant jail holds",
                "48-hour holds",
                "deportation holds",
                "detainer requests",
                "I-247A",
                "immigrants held in jail",
                "crime and detainers",
            ],
            "es": [
                "retenciones migratorias",
                "retenciones de ICE",
                "órdenes de detención",
                "policía y cárceles",
                "la migra y cárceles",
                "inmigración y cárceles",
                "inmigrantes en cárceles",
                "migrantes en cárceles",
                "retenciones para deportación",
                "crimen y delito",
            ],
        },
    )

    # 8. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
