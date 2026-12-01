"""Transform DOL OFLC H-2A worker housing into a Georgia gold series.

Source: the U.S. Department of Labor, Employment and Training Administration,
Office of Foreign Labor Certification (OFLC) **H-2A temporary agricultural
labor certification** disclosure data, one set of workbooks per federal fiscal
year. Every H-2A job order (Form ETA-790A) must list the housing the employer
provides: Section D of the main disclosure workbook holds the **primary housing
site** (one per application), and the **Addendum B Housing** workbook holds one
row per **additional housing site**.

Bronze inputs (shared with ``h2a_certifications``)
--------------------------------------------------
The workbooks live in the sibling directory
``data/bronze/immigration/dol_oflc/h2a_certifications/``; this topic's own
bronze directory holds only its structure doc, whose checksum table names the
14 files it reads by relative path (``../h2a_certifications/<file>``), so its
freshness gate pins exactly these bytes.

- **Read**: the seven main disclosure workbooks ``H-2A_Disclosure_Data_FY*.xlsx``
  (a 14-column projection: case number, status, dates, first-worksite state and
  the Section D housing fields) and the seven Addendum B Housing workbooks
  ``*Housing*.xlsx`` (a 9-column projection). One workbook is read at a time
  through ``_oflc_shared.read_oflc_workbook`` (all-string, so no Excel error
  cell can abort the read) and released before the next is opened. Read loss =
  the sheet's declared data rows vs the rows read, both pinned to the national
  row counts.
- **Collected, not read**: the Addendum B employment workbooks, the record
  layouts and selected-statistics PDFs, the Census Geocoder worksite file and
  the TIGER county boundaries (worksite geocodes; this topic places housing,
  whose street addresses are not geocoded).

Measure family (data-cleaning-standards §2a): ONE - family 2 of the
``h2a_certifications`` structure doc. Verdict (orchestrator, 2026-09-25):
worker housing is a DIFFERENT measure family from certified positions. Its
event noun is housing capacity listed on a job order, not a certified job
slot; the key-metric choice between beds and positions would be arbitrary
(both headline-worthy, neither a component, subset or variant of the other);
and its coverage differs (housing sites, placed by the housing's own address,
not the application's first worksite; about half the job orders list several
sites). Here ``num_housing_beds`` (Σ ``TOTAL_OCCUPANCY``, "the total occupancy
capacity for all of the housing units ... of the listed housing location") is
the key metric; ``num_housing_units`` (Σ ``TOTAL_UNITS``) and
``num_housing_sites`` (the listings) are same-event variants of the same
housing listings, and ``num_applications`` counts the job orders that list
them.

Key-metric components (§4c): none - a ``count`` key metric has no
``metric_component`` flags.

Gold shape
----------
- ``year`` = the **federal fiscal year** of the application's final
  determination (``DECISION_DATE``; the main workbook's filename token,
  asserted row by row by ``check_decision_date_window``). No ``month`` (the
  domain rule for work-visa topics). FY2026 is the Q3 file: a PARTIAL year.
- **state rows** (``county_fips`` NULL): one per year. No categoricals.
- **county rows**: the complete 159-county x year grid. Empty cells are real
  zeros. The topic is in ``IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]
  ["exempt_topics"]`` (rows are housing sites, not people): no suppression.

Universe and key decisions (each recorded on the manifest)
----------------------------------------------------------
- **A site** is the main file's primary housing site where ``HOUSING_STATE ==
  'GA'`` (2-letter) plus every Addendum B Housing row where
  ``PHYSICAL_LOCATION_STATE == 'GEORGIA'`` (spelled out). A padded or
  alternative spelling of Georgia stops the run rather than being dropped.
  Georgia membership is by the HOUSING location, whatever the application's
  first worksite (both directions are counted on the manifest). Every addendum
  row is joined to its own fiscal year's main file on ``CASE_NUMBER`` for the
  case status and decision date; an addendum case missing from its main file
  (pinned: none) stops the run.
- **Certified job orders only**: sites whose application's final determination
  is ``certified`` or ``partially_certified`` (``h2a_certifications``'
  ``CASE_STATUS_MAP``, which folds DOL's "(Expired)" into its base status).
  Sites on withdrawn and denied job orders are dropped (``record_filtered``,
  per-year counts and beds in ``sites_by_case_status``); the effective raw
  status -> kept/dropped map is the manifest categorical ``case_status_filter``.
- **Metrics per site**: ``TOTAL_OCCUPANCY`` -> beds, ``TOTAL_UNITS`` -> units.
  Both must parse as non-negative integers on every Georgia site (measured: no
  blank); a blank stops the run (never counted as 0). §4b: no value is
  provably impossible, so nothing is masked. Zero-bed and zero-unit sites are
  preserved and listed (``zero_capacity_sites``); the largest sites are listed
  (``largest_sites``). Each site counts as DOL lists it: an addendum row that
  repeats another listing of the same job order exactly (same address, city,
  ZIP, units and beds) is counted, and the repeats are measured
  (``repeated_listings``) and disclosed.
- ``TOTAL_HOUSING_RECORDS`` is not used. The record layout defines it as the
  number of Addendum B rows, but it equals the addendum rows + 1 (the primary
  site counted too) on most job orders and the addendum rows alone on a few;
  the distribution is recorded (``total_housing_records``).
- **County**: ``HOUSING_COUNTY`` / ``PHYSICAL_LOCATION_COUNTY`` -> FIPS through
  ``add_georgia_county_fips`` (fail-closed on unknown names). DOL's county is
  NOT used (treated as blank) in three cases (``blank_reason_expr``): DOL left
  it blank (the FY2025 last-quarter blackout, a few elsewhere); the
  **FY2026 Q3 Addendum B file**, whose county is ONE value per job order copied
  onto every site row (measured per file by ``county_per_job_order_share``:
  among job orders with sites in 3+ ZIP codes of one state, 100% carry a
  single county in FY2026 vs 16-25% in FY2020-FY2025, and no FY2026 job order
  nationally lists two - so it is not the site's county; the years are pinned
  in ``EXPECTED_COPIED_COUNTY_YEARS``); and the one Georgia-addressed FY2021
  row naming a Massachusetts county (``NOT_A_GEORGIA_COUNTY``, topic-local).
  A used county goes through ``override_certain_county_conflicts`` (the
  certain-only ZIP + city rule the siblings use, on the housing ZIP and city);
  every override and known conflict is on the manifest (``county_overrides``)
  and pinned (``EXPECTED_COUNTY_OVERRIDES``). A blank county takes the housing
  ZIP's population-dominant county (``recover_county_from_zip``), recorded as a
  reclassification; a site whose ZIP is missing or not in the crosswalk stays
  NULL-county and counts at state grain only (never hand-mapped). Counts per
  reason pinned (``EXPECTED_COUNTY_PLACEMENT``). Housing street addresses are
  NOT geocoded (no geocoder bronze exists for them), unlike the worksite
  counties of the sibling topics. The ZIP rule's agreement with the counties
  DOL does name is measured in-run (``zip_county_agreement``).
- **Georgia by the state field**: a site whose state field names another
  state is not counted even when its ZIP is Georgia's (usually a mistyped
  ZIP); such rows are listed (``non_georgia_state_with_georgia_zip``), flagged
  where the county agrees with the Georgia ZIP too (one FY2021 site).
- **Dedup tie-break**: FY2020 repeats 4 case numbers and FY2021 2 in the main
  file (none with Georgia housing, main or addendum - asserted). Within a file
  the row with the latest ``DECISION_DATE`` wins (the raw timestamp, then the
  latest ``RECEIVED_DATE``, then the other projected columns), as in
  ``h2a_certifications``. No cross-year dedup: a job order re-determined in a
  later year counts again, as DOL counts it.
- **num_applications** = distinct certified job orders with at least one
  Georgia housing site in the geography. It is NOT additive across counties:
  a job order with sites in two counties counts in each (the county sum per
  year is pinned, ``EXPECTED_COUNTY_APPLICATION_SUM``).

Quality checks (§15b), authored in ``build_quality_checks``: state totals of
beds / units / sites / applications pinned to the bronze-derived sums; county
rows reconcile to the state row exactly up to the unplaced sites' amounts
(beds, units, sites) and the county sum of applications equals its pin; complete
grids (1 state + 159 county rows a year) and no year gaps; metrics never NULL;
sites >= applications on every row; sites = 0 <=> applications = 0 <=> beds =
0, and an empty cell has no units (zero-bed sites exist, but never alone in a
cell).

Parse assertions: national main and addendum row counts per file; duplicate
case numbers per file (none with Georgia housing); no addendum orphans; the
blank-housing applications (``EXPECTED_BLANK_HOUSING``); Georgia sites per
source and status (``EXPECTED_SITE_COUNTS``); state totals
(``EXPECTED_STATE_TOTALS``); county placement and overrides. A mismatch stops
the run.

Usage:
    uv run python -m src.etl.immigration.dol_oflc.h2a_worker_housing.transform
"""

from __future__ import annotations

import functools
import gc
import logging
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.immigration._grid import complete_grid, fill_grid, georgia_county_fips
from src.etl.immigration.dol_oflc._oflc_shared import (
    CONFLICT_CITY_AMBIGUOUS,
    CONFLICT_CITY_NOT_CORROBORATED,
    CONFLICT_ZIP_SPLIT,
    COUNTY_OVERRIDE_MIN_ZIP_SHARE,
    FiscalYearFile,
    add_georgia_county_fips,
    check_decision_date_window,
    county_override_counts,
    county_override_facts,
    load_county_override_evidence,
    load_zip_county_lookup,
    normalize_place_text_expr,
    normalize_worksite_county_expr,
    normalize_zip5_expr,
    override_certain_county_conflicts,
    parse_excel_date_expr,
    parse_number_expr,
    read_oflc_workbook,
    recover_county_from_zip,
    select_fiscal_year_files,
)
from src.etl.immigration.dol_oflc.h2a_certifications.transform import (
    CASE_STATUS_MAP,
    CASE_STATUS_PREFIX,
    DOL_SELECTED_STATISTICS_GA_CERTIFIED,
    ERA_SIGNATURES,
    EXPECTED_DUPLICATE_CASES,
    EXPECTED_FILE_PROFILE,
    MAIN_WORKBOOK_GLOB,
)
from src.utils.crosswalks import add_county_fips
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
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
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "h2a_worker_housing"
SIBLING_TOPIC = "h2a_certifications"
CONTRACT_VERSION = "1.0.0"
# Shared bronze: the H-2A workbooks are archived in the sibling's directory
# (this topic's own bronze dir holds only its structure doc).
BRONZE_DIR = Path("data/bronze/immigration/dol_oflc/h2a_certifications")
GOLD_DIR = Path("data/gold/immigration/h2a_worker_housing")
SOURCE_URL = "https://www.dol.gov/agencies/eta/foreign-labor/performance"

# The Addendum B Housing workbooks (FY2020's is named H-2A_FY2020_AddendumB_
# Housing.xlsx, the rest H-2A_Addendum_B_Housing_FY*.xlsx); the record-layout
# PDFs share the word but not the extension.
ADDENDUM_WORKBOOK_GLOB = "*Housing*.xlsx"

GEORGIA_MAIN = "GA"  # HOUSING_STATE is a 2-letter code on the main file
GEORGIA_ADDENDUM = "GEORGIA"  # PHYSICAL_LOCATION_STATE is spelled out

# The only columns read. No employer, contact, attorney or agent field is
# projected. The housing street address is read only to measure repeated
# listings and is dropped before gold.
MAIN_READ_COLUMNS = [
    "CASE_NUMBER",
    "CASE_STATUS",
    "RECEIVED_DATE",
    "DECISION_DATE",
    "WORKSITE_STATE",
    "HOUSING_ADDRESS_LOCATION",
    "HOUSING_CITY",
    "HOUSING_STATE",
    "HOUSING_POSTAL_CODE",
    "HOUSING_COUNTY",
    "TOTAL_UNITS",
    "TOTAL_OCCUPANCY",
    "TOTAL_HOUSING_RECORDS",
]
# The housing fields every main-file site carries; an application with all of
# them blank filed on the older form (FY2020) and lists no housing.
MAIN_HOUSING_FIELDS = [
    "HOUSING_ADDRESS_LOCATION",
    "HOUSING_CITY",
    "HOUSING_STATE",
    "HOUSING_POSTAL_CODE",
    "HOUSING_COUNTY",
    "TOTAL_UNITS",
    "TOTAL_OCCUPANCY",
]
# Canonical name -> FY2020 spelling (Era A).
ADDENDUM_READ_COLUMNS: dict[str, list[str]] = {
    "CASE_NUMBER": [],
    "PHYSICAL_LOCATION_ADDRESS1": ["PHYSICAL_LOCATION_ADDRESS_1"],
    "PHYSICAL_LOCATION_ADDRESS2": ["PHYSICAL_LOCATION_ADDRESS_2"],
    "PHYSICAL_LOCATION_CITY": [],
    "PHYSICAL_LOCATION_STATE": [],
    "PHYSICAL_LOCATION_POSTAL_CODE": [],
    "PHYSICAL_LOCATION_COUNTY": [],
    "TOTAL_UNITS": [],
    "TOTAL_OCCUPANCY": [],
}

# Header signatures of the Addendum B Housing eras (structure doc), most
# specific first. A manifest label and a layout guard, not a router: the
# projected columns resolve in every era through the aliases above.
ADDENDUM_ERA_SIGNATURES: dict[str, list[str]] = {
    "addendum_era_c_fy2024_fy2026": ["INSP_ENTITY_LOCAL", "INSP_ENTITY_SWA"],
    "addendum_era_b_fy2021_fy2023": [
        "HOUSING_STANDARDS_LOCAL",
        "PHYSICAL_LOCATION_ADDRESS1",
    ],
    "addendum_era_a_fy2020": ["HOUSING_STANDARD_LOCAL", "PHYSICAL_LOCATION_ADDRESS_1"],
}

# National Addendum B Housing rows per fiscal year (structure doc). A drift
# (new bronze, a truncated read) stops the run.
EXPECTED_ADDENDUM_ROWS: dict[int, int] = {
    2020: 15_191,
    2021: 19_212,
    2022: 22_299,
    2023: 22_716,
    2024: 26_998,
    2025: 29_689,
    2026: 24_200,
}

# Main-file applications with every housing field blank: year -> (national,
# with a Georgia first worksite, of those certified or partially certified).
# FY2020's are the older-form applications; FY2026's one has no worksite state
# either. No addendum row belongs to any of them.
EXPECTED_BLANK_HOUSING: dict[int, tuple[int, int, int]] = {
    2020: (624, 18, 13),
    2026: (1, 0, 0),
}

# Georgia housing sites per year: (main-file primary sites, addendum sites) on
# every job order, then (main, addendum) on the certified ones kept.
EXPECTED_SITE_COUNTS: dict[int, tuple[int, int, int, int]] = {
    2020: (400, 580, 365, 580),
    2021: (567, 859, 508, 813),
    2022: (626, 813, 591, 789),
    2023: (730, 797, 695, 777),
    2024: (854, 1013, 823, 982),
    2025: (872, 1046, 847, 1019),
    2026: (751, 875, 731, 862),
}

# The state row per year: (beds, units, sites, applications). Also the
# contract's accuracy check.
EXPECTED_STATE_TOTALS: dict[int, tuple[int, int, int, int]] = {
    2020: (40_036, 4_189, 945, 375),
    2021: (50_206, 5_849, 1_321, 521),
    2022: (51_931, 5_549, 1_380, 609),
    2023: (54_493, 5_897, 1_472, 701),
    2024: (66_485, 7_552, 1_805, 827),
    2025: (71_648, 8_166, 1_866, 851),
    2026: (62_105, 7_265, 1_593, 739),
}

# Σ over the 159 county rows of num_applications per year (a job order with
# housing in k counties counts k times; one with no placeable site, 0 times).
EXPECTED_COUNTY_APPLICATION_SUM: dict[int, int] = {
    2020: 459,
    2021: 640,
    2022: 735,
    2023: 824,
    2024: 1_017,
    2025: 1_024,
    2026: 934,
}

# County placement of the kept sites: year -> (DOL left the county blank, the
# FY2026 addendum's per-job-order county, DOL named another state's county
# (NOT_A_GEORGIA_COUNTY), recovered from the ZIP, left unplaced). Every other
# year is (0, 0, 0, 0, 0).
EXPECTED_COUNTY_PLACEMENT: dict[int, tuple[int, int, int, int, int]] = {
    2020: (4, 0, 0, 4, 0),
    2021: (18, 0, 1, 19, 0),
    2022: (8, 0, 0, 7, 1),
    2023: (5, 0, 0, 5, 0),
    2024: (4, 0, 0, 4, 0),
    2025: (321, 0, 0, 313, 8),
    2026: (0, 862, 0, 851, 11),
}

# Certain-only county overrides of the kept sites: year -> (sites whose
# impossible county is replaced by the ZIP's county, known conflicts kept as
# stated). Every other year is (0, 0).
EXPECTED_COUNTY_OVERRIDES: dict[int, tuple[int, int]] = {
    2020: (5, 15),
    2021: (18, 27),
    2022: (9, 13),
    2023: (10, 14),
    2024: (13, 16),
    2025: (9, 13),
    2026: (4, 7),
}

# =============================================================================
# 2. Normalization maps
# =============================================================================

# The final determinations whose job orders are counted.
KEPT_STATUSES = ["certified", "partially_certified"]
KEPT, DROPPED = "kept", "dropped"

# County names on Georgia-addressed addendum rows that are another state's
# county (the filer copied the county of its out-of-state sites onto every
# row; city, state and ZIP are Georgia's). Keyed by the normalized name
# (upper case, " COUNTY" stripped). Such a county is treated as blank, so the
# ZIP fallback places the site. None is a Georgia county name.
NOT_A_GEORGIA_COUNTY: dict[str, str] = {
    "HAMPDEN": "Hampden County, Massachusetts",  # FY2021, a Waycross site
}

# The FY2026 Q3 Addendum B Housing file gives ONE county per job order, copied
# onto every site row (measured: among job orders listing sites in 3+ ZIP
# codes of one state, 100% carry a single county, against 16-25% in
# FY2020-FY2025; nationally no FY2026 job order has two). It is not the site's
# county, so it is treated as blank. The classification is measured per file
# (share >= COPIED_COUNTY_MIN_SHARE) and the years pinned, so a corrected
# (or newly defective) file stops the run for a new decision.
COPIED_COUNTY_MIN_SHARE = 0.99
EXPECTED_COPIED_COUNTY_YEARS: list[int] = [2026]

# Why a site's DOL county is not used (then the ZIP fallback places it).
BLANK_DOL = "dol_blank"
BLANK_JOB_ORDER_COUNTY = "job_order_county"
BLANK_NOT_GEORGIA = "not_a_georgia_county"
BLANK_REASONS = [BLANK_DOL, BLANK_JOB_ORDER_COUNTY, BLANK_NOT_GEORGIA]

# =============================================================================
# 3. Gold schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "num_housing_beds",
    "num_housing_units",
    "num_housing_sites",
    "num_applications",
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "num_housing_beds": pl.Int64,
    "num_housing_units": pl.Int64,
    "num_housing_sites": pl.Int64,
    "num_applications": pl.Int64,
    "detail_level": pl.Utf8,
}
KEY_METRIC = "num_housing_beds"
METRIC_COLUMNS = [
    "num_housing_beds",
    "num_housing_units",
    "num_housing_sites",
    "num_applications",
]
# The three metrics that add up across counties (applications do not).
ADDITIVE_METRICS = ["num_housing_beds", "num_housing_units", "num_housing_sites"]
NATURAL_KEYS = ["year", "county_fips"]
STATE_KEYS = ["year"]
N_COUNTIES = 159

# One aggregation set for both grains (site rows -> gold cells).
SITE_AGGS = [
    pl.col("_beds").sum().cast(pl.Int64).alias("num_housing_beds"),
    pl.col("_units").sum().cast(pl.Int64).alias("num_housing_units"),
    pl.len().cast(pl.Int64).alias("num_housing_sites"),
    pl.col("CASE_NUMBER").n_unique().cast(pl.Int64).alias("num_applications"),
]

# =============================================================================
# 4. Bronze reading (one workbook at a time)
# =============================================================================


def _check_pin(name: str, got: object, expected: object) -> None:
    """Stop the run when a measured value drifts from its pin."""
    if got != expected:
        raise ValueError(f"{name}: observed {got}, pinned {expected}")


def _detect_era(
    header: tuple[str, ...], signatures: dict[str, list[str]], path: Path
) -> str:
    """Era label from a workbook header; an unrecognized layout stops the run."""
    era = detect_era_by_columns(pl.DataFrame(schema=list(header)), signatures)
    if era is None:
        raise ValueError(f"{path.name}: header matches no known era signature")
    return era


def status_expr(col: str = "CASE_STATUS") -> pl.Expr:
    """Raw CASE_STATUS -> h2a_certifications' case_status (strict)."""
    key = pl.col(col).str.strip_chars().str.strip_prefix(CASE_STATUS_PREFIX)
    return key.str.strip_chars().replace_strict(CASE_STATUS_MAP)


def _read_main(
    fy: FiscalYearFile, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Read one main workbook's projection; national frame with status + date."""
    year = fy.fiscal_year
    quarter, n_rows, *_ = EXPECTED_FILE_PROFILE[year]
    _check_pin(f"{fy.path.name} quarter", fy.quarter, quarter)
    sheet = read_oflc_workbook(fy.path, MAIN_READ_COLUMNS)
    era = _detect_era(sheet.header, ERA_SIGNATURES, fy.path)
    manifest.record_file(fy.path, year, era, sheet.sheet_rows, list(sheet.header))
    manifest.record_read_loss(year, fy.path.name, sheet.sheet_rows, sheet.df.height)
    _check_pin(
        f"{fy.path.name} declared/read rows",
        (sheet.sheet_rows, sheet.df.height),
        (n_rows, n_rows),
    )
    manifest.record_bronze(year, sheet.df.height)
    national = sheet.df.with_columns(
        parse_excel_date_expr("DECISION_DATE").alias("_decision_date"),
        status_expr().alias("case_status"),
    )
    unparsed = national.filter(
        pl.col("_decision_date").is_null() & pl.col("DECISION_DATE").is_not_null()
    )
    if unparsed.height:
        raise ValueError(
            f"{fy.path.name}: unparseable DECISION_DATE "
            f"{unparsed['DECISION_DATE'].head(5).to_list()}"
        )
    window = check_decision_date_window(national, fy, "_decision_date")
    facts["decision_windows"][fy.label] = window.as_dict()
    counts = national.group_by("CASE_STATUS").len().sort("CASE_STATUS")
    facts["case_status_raw_values"][fy.label] = {
        repr(v): int(n) for v, n in counts.iter_rows()
    }
    logger.info(f"{fy.label}: main era {era}")
    return national


def _drop_duplicate_cases(
    national: pl.DataFrame, year: int, manifest: TransformManifest
) -> tuple[pl.DataFrame, list[dict]]:
    """Keep one main-file row per CASE_NUMBER: the latest determination.

    The rule of ``h2a_certifications``: the latest DECISION_DATE wins (its
    raw timestamp, then the latest RECEIVED_DATE, then the other projected
    columns for determinism). No duplicated case may list Georgia housing on
    the main file (the addendum is checked in ``_read_addendum``), so the drop
    cannot move a Georgia total.
    """
    dup = national.filter(pl.col("CASE_NUMBER").is_duplicated())
    n_cases = dup["CASE_NUMBER"].n_unique()
    _check_pin(
        f"FY{year} duplicated CASE_NUMBERs",
        n_cases,
        EXPECTED_DUPLICATE_CASES.get(year, 0),
    )
    if n_cases == 0:
        return national, []
    if (dup["HOUSING_STATE"] == GEORGIA_MAIN).any():
        raise ValueError(
            f"FY{year}: a duplicated CASE_NUMBER lists Georgia housing - "
            "re-inspect the tie-break before dropping it"
        )
    order = [
        "_decision_date",
        "DECISION_DATE",
        "RECEIVED_DATE",
        *[c for c in MAIN_READ_COLUMNS if c not in ("DECISION_DATE", "RECEIVED_DATE")],
    ]
    descending = [True, True, True] + [False] * (len(order) - 3)
    deduped = national.sort(order, descending=descending, nulls_last=True).unique(
        "CASE_NUMBER", keep="first", maintain_order=True
    )
    kept = deduped.join(dup.select("CASE_NUMBER").unique(), on="CASE_NUMBER")
    detail = []
    for case in sorted(dup["CASE_NUMBER"].unique().to_list()):
        rows = dup.filter(pl.col("CASE_NUMBER") == case)
        win = kept.filter(pl.col("CASE_NUMBER") == case).row(0, named=True)
        detail.append(
            {
                "fiscal_year": year,
                "case_number": case,
                "rows": rows.height,
                "housing_states": sorted(
                    {str(s) for s in rows["HOUSING_STATE"].to_list()}
                ),
                "statuses_decision_dates": [
                    f"{s} @ {d}"
                    for s, d in rows.select("CASE_STATUS", "DECISION_DATE").iter_rows()
                ],
                "kept": f"{win['CASE_STATUS']} @ {win['DECISION_DATE']}",
            }
        )
    dropped = national.height - deduped.height
    manifest.record_filtered(
        year,
        dropped,
        "duplicate CASE_NUMBER within the main file (kept the latest "
        "determination; none lists Georgia housing)",
    )
    return deduped, detail


def _blank_housing_facts(national: pl.DataFrame, year: int) -> dict | None:
    """Applications with every housing field blank (the FY2020 older form)."""
    blank = national.filter(
        pl.all_horizontal([pl.col(c).is_null() for c in MAIN_HOUSING_FIELDS])
    )
    georgia = blank.filter(pl.col("WORKSITE_STATE") == GEORGIA_MAIN)
    kept = georgia.filter(pl.col("case_status").is_in(KEPT_STATUSES))
    got = (blank.height, georgia.height, kept.height)
    _check_pin(
        f"FY{year} blank-housing applications (national, GA worksite, kept)",
        got,
        EXPECTED_BLANK_HOUSING.get(year, (0, 0, 0)),
    )
    # A state-less site with other housing fields filled could hide a Georgia
    # site from the state filter.
    partial = national.filter(
        pl.col("HOUSING_STATE").is_null()
        & pl.any_horizontal([pl.col(c).is_not_null() for c in MAIN_HOUSING_FIELDS])
    )
    if partial.height:
        raise ValueError(
            f"FY{year}: {partial.height} main-file housing site(s) with no "
            "HOUSING_STATE but other housing fields filled"
        )
    if not blank.height:
        return None
    return {
        "applications_national": blank.height,
        "applications_with_georgia_worksite": georgia.height,
        "georgia_worksite_certified": kept.height,
        "georgia_worksite_by_status": dict(
            sorted(georgia.group_by("case_status").len().iter_rows())
        ),
    }


def _filter_state(
    frame: pl.DataFrame, state_col: str, georgia: str, label: str
) -> pl.DataFrame:
    """Rows whose housing state is exactly `georgia`; a variant stops the run.

    A padded or alternative spelling (``Ga``, ``GEORGIA`` on the 2-letter main
    file, ``GA`` on the spelled-out addendum) would be silently dropped by the
    exact match.
    """
    state = pl.col(state_col)
    variants = frame.filter(
        state.str.strip_chars().str.to_uppercase().is_in([GEORGIA_MAIN, "GEORGIA"])
        & (state != georgia)
    )
    if variants.height:
        raise ValueError(
            f"{label}: Georgia {state_col} variants "
            f"{variants[state_col].unique().to_list()}"
        )
    return frame.filter(state == georgia)


@functools.lru_cache(maxsize=1)
def _georgia_zip_counties() -> pl.DataFrame:
    """Every (ZIP, Georgia county) pair with 2020 population."""
    ev = load_county_override_evidence()
    return ev.zip_county.select(
        pl.col("zip").alias("_zip5"),
        pl.col("county").alias("_fips"),
        pl.lit(True).alias("georgia_zip_and_county"),
    )


def state_zip_conflicts(
    frame: pl.DataFrame,
    *,
    state_col: str,
    georgia: str,
    zip_col: str,
    city_col: str,
    county_col: str,
    source: str,
    year: int,
) -> list[dict]:
    """Sites whose state field is another state but whose ZIP is Georgia's.

    Not counted - the state field decides membership (a ZIP is often the one
    field mistyped) - but listed for the review, flagged
    ``georgia_zip_and_county`` when the stated county is also a Georgia county
    with population in that ZIP (two fields agree on Georgia).
    """
    pairs = _georgia_zip_counties()
    hits = frame.filter(
        pl.col(state_col).is_not_null()
        & (pl.col(state_col) != georgia)
        & normalize_zip5_expr(zip_col).is_in(pairs["_zip5"].unique().to_list())
    )
    if not hits.height:
        return []
    hits = add_county_fips(
        hits.with_columns(
            normalize_zip5_expr(zip_col).alias("_zip5"),
            normalize_worksite_county_expr(county_col).alias("_key"),
        ),
        "_key",
        output_col="_fips",
    ).join(pairs, on=["_zip5", "_fips"], how="left")
    return [
        {
            "fiscal_year": year,
            "case_number": r["CASE_NUMBER"],
            "source": source,
            "stated_state": r[state_col],
            "city": r[city_col],
            "postal_code": r[zip_col],
            "county": r[county_col],
            "total_occupancy": r["TOTAL_OCCUPANCY"],
            "georgia_zip_and_county": bool(r["georgia_zip_and_county"]),
        }
        for r in hits.sort("CASE_NUMBER").iter_rows(named=True)
    ]


def _main_sites(national: pl.DataFrame, year: int) -> pl.DataFrame:
    """The Georgia primary housing sites of one main file (every status)."""
    georgia = _filter_state(national, "HOUSING_STATE", GEORGIA_MAIN, f"FY{year} main")
    return georgia.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        "CASE_NUMBER",
        pl.lit("main").alias("source"),
        pl.col("HOUSING_ADDRESS_LOCATION").alias("housing_street"),
        pl.col("HOUSING_CITY").alias("housing_city"),
        pl.col("HOUSING_POSTAL_CODE").alias("housing_postal_code"),
        pl.col("HOUSING_COUNTY").alias("housing_county"),
        "TOTAL_UNITS",
        "TOTAL_OCCUPANCY",
        pl.lit(False).alias("_copied_county"),
    )


def county_per_job_order_share(national: pl.DataFrame) -> dict:
    """Is an addendum file's county a per-site value or one per job order?

    Among job orders listing sites in at least 3 distinct ZIP codes of one
    state, the share that give every site the same county. Sites spread
    across ZIP codes usually span counties (16-25% single-county in
    FY2020-FY2025); a share of ~100% means the file copies one county onto
    every row of a job order.
    """
    spread = (
        national.filter(pl.col("PHYSICAL_LOCATION_STATE").is_not_null())
        .group_by("CASE_NUMBER", "PHYSICAL_LOCATION_STATE")
        .agg(
            normalize_zip5_expr("PHYSICAL_LOCATION_POSTAL_CODE")
            .drop_nulls()
            .n_unique()
            .alias("zips"),
            pl.col("PHYSICAL_LOCATION_COUNTY")
            .drop_nulls()
            .n_unique()
            .alias("counties"),
        )
        .filter(pl.col("zips") >= 3)
    )
    single = spread.filter(pl.col("counties") == 1).height
    share = single / spread.height if spread.height else None
    return {
        "job_orders_with_3plus_zips_in_a_state": spread.height,
        "single_county": single,
        "share": _round(share),
        "county_is_per_job_order": share is not None
        and share >= COPIED_COUNTY_MIN_SHARE,
    }


def _read_addendum(
    fy: FiscalYearFile,
    apps: pl.DataFrame,
    dup_cases: list[str],
    manifest: TransformManifest,
    facts: dict,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Read one Addendum B Housing workbook.

    Returns its Georgia sites (every status) and the national addendum row
    count per case (for the ``TOTAL_HOUSING_RECORDS`` facts). Every case must
    be in the same year's main file; no duplicated main-file case may have a
    Georgia addendum row.
    """
    year = fy.fiscal_year
    sheet = read_oflc_workbook(fy.path, ADDENDUM_READ_COLUMNS)
    era = _detect_era(sheet.header, ADDENDUM_ERA_SIGNATURES, fy.path)
    manifest.record_file(fy.path, year, era, sheet.sheet_rows, list(sheet.header))
    manifest.record_read_loss(year, fy.path.name, sheet.sheet_rows, sheet.df.height)
    n_rows = EXPECTED_ADDENDUM_ROWS[year]
    _check_pin(
        f"{fy.path.name} declared/read rows",
        (sheet.sheet_rows, sheet.df.height),
        (n_rows, n_rows),
    )
    manifest.record_bronze(year, sheet.df.height)
    national = sheet.df
    orphans = national.join(apps.select("CASE_NUMBER"), on="CASE_NUMBER", how="anti")
    _check_pin(
        f"{fy.path.name} rows whose case is not in the main file", orphans.height, 0
    )
    georgia = _filter_state(
        national, "PHYSICAL_LOCATION_STATE", GEORGIA_ADDENDUM, fy.path.name
    )
    if georgia.filter(pl.col("CASE_NUMBER").is_in(dup_cases)).height:
        raise ValueError(
            f"{fy.path.name}: a duplicated main-file CASE_NUMBER has a Georgia "
            "addendum site - re-inspect the tie-break"
        )
    manifest.record_filtered(
        year,
        national.height - georgia.height,
        "Addendum B housing site outside Georgia (PHYSICAL_LOCATION_STATE != "
        "'GEORGIA', or blank)",
    )
    facts["non_georgia_state_with_georgia_zip"].extend(
        state_zip_conflicts(
            national,
            state_col="PHYSICAL_LOCATION_STATE",
            georgia=GEORGIA_ADDENDUM,
            zip_col="PHYSICAL_LOCATION_POSTAL_CODE",
            city_col="PHYSICAL_LOCATION_CITY",
            county_col="PHYSICAL_LOCATION_COUNTY",
            source="addendum",
            year=year,
        )
    )
    n_add = national.group_by("CASE_NUMBER").len("n_addendum")
    copy = county_per_job_order_share(national)
    facts["addendum_county_per_job_order"][str(year)] = copy
    sites = georgia.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        "CASE_NUMBER",
        pl.lit("addendum").alias("source"),
        pl.concat_str(
            ["PHYSICAL_LOCATION_ADDRESS1", "PHYSICAL_LOCATION_ADDRESS2"],
            separator=" ",
            ignore_nulls=True,
        ).alias("housing_street"),
        pl.col("PHYSICAL_LOCATION_CITY").alias("housing_city"),
        pl.col("PHYSICAL_LOCATION_POSTAL_CODE").alias("housing_postal_code"),
        pl.col("PHYSICAL_LOCATION_COUNTY").alias("housing_county"),
        "TOTAL_UNITS",
        "TOTAL_OCCUPANCY",
        pl.lit(copy["county_is_per_job_order"]).alias("_copied_county"),
    )
    logger.info(
        f"{fy.label}: addendum era {era}; {georgia.height} Georgia sites of "
        f"{national.height:,}"
    )
    return sites, n_add


def _housing_records_class(thr: pl.Expr, n_add: pl.Expr) -> pl.Expr:
    """How TOTAL_HOUSING_RECORDS compares with the addendum rows listed."""
    return (
        pl.when(thr.is_null())
        .then(pl.lit("blank"))
        .when(thr == n_add + 1)
        .then(pl.lit("addendum_rows_plus_1"))
        .when(thr == n_add)
        .then(pl.lit("equals_addendum_rows"))
        .when(thr > n_add + 1)
        .then(pl.lit("more_than_addendum_rows_plus_1"))
        .otherwise(pl.lit("fewer_than_addendum_rows"))
    )


def _housing_records_facts(
    apps: pl.DataFrame, n_add: pl.DataFrame, georgia_cases: pl.Series
) -> dict:
    """TOTAL_HOUSING_RECORDS vs the addendum rows: national and Georgia kept."""
    joined = apps.join(n_add, on="CASE_NUMBER", how="left").with_columns(
        _housing_records_class(
            parse_number_expr("TOTAL_HOUSING_RECORDS"),
            pl.col("n_addendum").fill_null(0),
        ).alias("cls")
    )
    georgia = joined.filter(
        pl.col("CASE_NUMBER").is_in(georgia_cases.to_list())
        & pl.col("case_status").is_in(KEPT_STATUSES)
    )
    return {
        "national_applications": dict(sorted(joined.group_by("cls").len().iter_rows())),
        "georgia_certified_applications": dict(
            sorted(georgia.group_by("cls").len().iter_rows())
        ),
    }


def _worksite_without_housing(apps: pl.DataFrame, georgia_cases: pl.Series) -> dict:
    """Certified job orders with a Georgia first worksite but no Georgia housing."""
    ga = apps.filter(
        (pl.col("WORKSITE_STATE") == GEORGIA_MAIN)
        & pl.col("case_status").is_in(KEPT_STATUSES)
        & ~pl.col("CASE_NUMBER").is_in(georgia_cases.to_list())
    )
    blank = ga.filter(pl.col("HOUSING_STATE").is_null())
    return {
        "applications": ga.height,
        "housing_fields_blank": blank.height,
        "primary_housing_state": dict(
            sorted(
                ga.filter(pl.col("HOUSING_STATE").is_not_null())
                .group_by("HOUSING_STATE")
                .len()
                .iter_rows()
            )
        ),
    }


def read_fiscal_year(
    main_fy: FiscalYearFile,
    add_fy: FiscalYearFile,
    manifest: TransformManifest,
    facts: dict,
) -> pl.DataFrame:
    """Read one fiscal year's main and addendum workbooks; its Georgia sites.

    Every site (all statuses) carries its application's case status, raw
    status, decision date and first-worksite state. The national frames are
    released before the next year is read.
    """
    year = main_fy.fiscal_year
    national = _read_main(main_fy, manifest, facts)
    national, dup_detail = _drop_duplicate_cases(national, year, manifest)
    facts["duplicate_cases"].extend(dup_detail)
    blank = _blank_housing_facts(national, year)
    if blank:
        facts["blank_housing_applications"][str(year)] = blank
    main_sites = _main_sites(national, year)
    facts["non_georgia_state_with_georgia_zip"].extend(
        state_zip_conflicts(
            national,
            state_col="HOUSING_STATE",
            georgia=GEORGIA_MAIN,
            zip_col="HOUSING_POSTAL_CODE",
            city_col="HOUSING_CITY",
            county_col="HOUSING_COUNTY",
            source="main",
            year=year,
        )
    )
    manifest.record_filtered(
        year,
        national.height - main_sites.height,
        "main-file primary housing site outside Georgia (HOUSING_STATE != 'GA', "
        "or every housing field blank)",
    )
    apps = national.select(
        "CASE_NUMBER",
        "CASE_STATUS",
        "case_status",
        "_decision_date",
        "WORKSITE_STATE",
        "HOUSING_STATE",
        "TOTAL_HOUSING_RECORDS",
    )
    del national
    gc.collect()

    dup_cases = [d["case_number"] for d in dup_detail]
    add_sites, n_add = _read_addendum(add_fy, apps, dup_cases, manifest, facts)
    gc.collect()

    sites = pl.concat([main_sites, add_sites]).join(
        apps.select(
            "CASE_NUMBER",
            "CASE_STATUS",
            "case_status",
            "_decision_date",
            "WORKSITE_STATE",
        ),
        on="CASE_NUMBER",
        how="left",
    )
    cases = sites["CASE_NUMBER"].unique()
    facts["total_housing_records"][str(year)] = _housing_records_facts(
        apps, n_add, cases
    )
    kept_cases = sites.filter(pl.col("case_status").is_in(KEPT_STATUSES))[
        "CASE_NUMBER"
    ].unique()
    facts["georgia_worksite_without_georgia_housing"][str(year)] = (
        _worksite_without_housing(apps, kept_cases)
    )
    return sites


# =============================================================================
# 5. Georgia housing sites: capacity, status filter, county
# =============================================================================


CAPACITY = ["TOTAL_UNITS", "TOTAL_OCCUPANCY"]


def parse_capacity(sites: pl.DataFrame) -> pl.DataFrame:
    """TOTAL_UNITS / TOTAL_OCCUPANCY strings -> `_units` / `_beds` (Int64).

    Both must be present, whole and non-negative on every Georgia site (every
    status): a blank would otherwise be counted as nothing, silently.
    """
    out = sites.with_columns(
        parse_number_expr("TOTAL_UNITS").alias("_units_f"),
        parse_number_expr("TOTAL_OCCUPANCY").alias("_beds_f"),
    )
    bad = out.filter(
        pl.any_horizontal(
            [
                pl.col(c).is_null() | (pl.col(c) < 0) | (pl.col(c) % 1 != 0)
                for c in ("_units_f", "_beds_f")
            ]
        )
    )
    if bad.height:
        raise ValueError(
            "Georgia housing sites with a blank, fractional or negative unit or "
            "occupancy count: "
            f"{bad.select('year', 'CASE_NUMBER', 'source', *CAPACITY).to_dicts()}"
        )
    return out.with_columns(
        pl.col("_units_f").cast(pl.Int64).alias("_units"),
        pl.col("_beds_f").cast(pl.Int64).alias("_beds"),
    ).drop("_units_f", "_beds_f", "TOTAL_UNITS", "TOTAL_OCCUPANCY")


def filter_certified(
    sites: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Keep the sites of certified / partially certified job orders.

    Records the effective raw CASE_STATUS -> kept/dropped map as the manifest
    categorical ``case_status_filter`` (100% of the Georgia sites' raw values),
    the per-year sites and beds by status, and the dropped sites per year.
    """
    decided = sites.with_columns(
        pl.when(pl.col("case_status").is_in(KEPT_STATUSES))
        .then(pl.lit(KEPT))
        .otherwise(pl.lit(DROPPED))
        .alias("_filter")
    )
    effective = dict(decided.select("CASE_STATUS", "_filter").unique().iter_rows())
    manifest.record_categorical(
        "case_status_filter", effective, decided["CASE_STATUS"], decided["_filter"]
    )
    facts["case_status_filter_map"] = [
        {"raw": raw, "case_status": status, "filter": f}
        for raw, status, f in decided.select("CASE_STATUS", "case_status", "_filter")
        .unique()
        .sort("CASE_STATUS")
        .iter_rows()
    ]
    by_status = (
        decided.group_by("year", "case_status")
        .agg(pl.len().alias("sites"), pl.col("_beds").sum().alias("beds"))
        .sort("year", "case_status")
    )
    facts["sites_by_case_status"] = {
        str(y): {
            s: {"sites": n, "beds": b}
            for _, s, n, b in by_status.filter(pl.col("year") == y).iter_rows()
        }
        for y in sorted(EXPECTED_FILE_PROFILE)
    }
    by_source = decided.group_by("year").agg(
        (pl.col("source") == "main").sum().alias("m"),
        (pl.col("source") == "addendum").sum().alias("a"),
        ((pl.col("source") == "main") & (pl.col("_filter") == KEPT)).sum().alias("mk"),
        ((pl.col("source") == "addendum") & (pl.col("_filter") == KEPT))
        .sum()
        .alias("ak"),
    )
    got = {y: (m, a, mk, ak) for y, m, a, mk, ak in by_source.sort("year").iter_rows()}
    _check_pin(
        "Georgia sites (main, addendum, main kept, addendum kept)",
        got,
        EXPECTED_SITE_COUNTS,
    )
    dropped = decided.filter(pl.col("_filter") == DROPPED)
    for year, n in dropped.group_by("year").len().sort("year").iter_rows():
        manifest.record_filtered(
            int(year),
            int(n),
            "Georgia housing site on a withdrawn or denied job order (only "
            "certified and partially certified job orders are counted)",
        )
    return decided.filter(pl.col("_filter") == KEPT).drop("_filter")


def _county_key_expr() -> pl.Expr:
    return normalize_worksite_county_expr("housing_county")


def _rename_metric_keys(obj: object) -> object:
    """Rename the shared override record's position keys to housing terms.

    ``county_override_facts`` is written for positions (``positions_
    certified`` / ``positions_requested``) and worksites; here the same
    columns carry beds / units and the housing address.
    """
    renames = [
        ("positions_certified", "beds"),
        ("positions_requested", "units"),
        ("worksite_", "housing_"),
    ]
    if isinstance(obj, dict):
        out = {}
        for key, value in obj.items():
            for old, new in renames:
                key = key.replace(old, new)
            out[key] = _rename_metric_keys(value)
        return out
    if isinstance(obj, list):
        return [_rename_metric_keys(v) for v in obj]
    return obj


def override_counties(
    placed: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Replace an impossible DOL housing county only where the answer is certain.

    ``override_certain_county_conflicts`` on the housing ZIP and city: a
    site moves to its ZIP's county only when the stated county has no 2020
    population in the ZIP, >= 99% of the ZIP lives in one county, and the city
    confirms the ZIP; an impossible county failing the other tests is kept and
    listed as a known conflict. NULL counties are untouched (the ZIP fallback
    runs after this). Counts pinned; every row on the manifest.
    """
    out = override_certain_county_conflicts(
        placed, zip_col="housing_postal_code", city_col="housing_city"
    )
    _check_pin(
        "county overrides / known conflicts per year",
        county_override_counts(out),
        EXPECTED_COUNTY_OVERRIDES,
    )
    record = _rename_metric_keys(
        county_override_facts(
            out,
            EXPECTED_FILE_PROFILE,
            county_name_col="housing_county",
            zip_col="housing_postal_code",
            city_col="housing_city",
            certified_col="_beds",
            requested_col="_units",
        )
    )
    record["rule"] = (
        "DOL's stated housing county is replaced by county C only when (a) none "
        "of the housing ZIP's 2020 population lives in the stated county, (b) "
        f"at least {COUNTY_OVERRIDE_MIN_ZIP_SHARE:.0%} of it lives in C, and (c) "
        "the normalized housing city is the ZIP's USPS name or a Census place "
        "with population in C, and is not also a USPS ZIP name or Census place "
        "with population in the stated county. (a) without (b)/(c) = known "
        "conflict, kept as stated. Counts are housing sites; 'beds' / 'units' "
        "are their TOTAL_OCCUPANCY / TOTAL_UNITS."
    )
    for year, tally in record["by_year"].items():
        manifest.record_reclassified(
            int(year),
            tally["overrides"],
            "county_fips overridden: DOL's housing county has no 2020 population "
            "in the housing ZIP, >= 99% of the ZIP lives in one other county, "
            "and the housing city confirms the ZIP (certain-only override)",
        )
    facts["county_overrides"] = record
    return out.drop(
        "county_override_status",
        "county_override_reason",
        "county_override_stated_fips",
        "county_override_zip_county_fips",
        "county_override_zip_share",
    )


def _county_placement_facts(out: pl.DataFrame) -> dict:
    """Per year: the blanked counties by reason, what the ZIP did, and when."""
    blank = out.filter(pl.col("_blank_reason").is_not_null())
    rows = {}
    for year in sorted(EXPECTED_FILE_PROFILE):
        b = blank.filter(pl.col("year") == year)
        if not b.height:
            continue
        rec = b.filter(pl.col("county_from_zip"))
        by_reason = {}
        for reason in BLANK_REASONS:
            r = b.filter(pl.col("_blank_reason") == reason)
            if r.height:
                by_reason[reason] = {
                    "sites": r.height,
                    "beds": int(r["_beds"].sum()),
                    "first_decision": _iso(r["_decision_date"].min()),
                    "last_decision": _iso(r["_decision_date"].max()),
                    "decided_in_last_quarter": r.filter(
                        pl.col("_decision_date") >= date(year, 7, 1)
                    ).height,
                    "recovered_sites": r.filter(pl.col("county_from_zip")).height,
                }
        rows[str(year)] = {
            "blanked": by_reason,
            "recovered_sites": rec.height,
            "recovered_beds": int(rec["_beds"].sum()),
            "recovered_in_straddling_zips": rec.filter(
                pl.col("_zip_county_share") < 1
            ).height,
            "min_dominant_county_share": _round(rec["_zip_county_share"].min()),
            "unplaced_sites": b.height - rec.height,
        }
    return rows


def blank_reason_expr() -> pl.Expr:
    """Why a site's DOL county is not used (NULL = it is used).

    In order: the FY2026 Q3 addendum's county is one value per job order
    (``_copied_county``, measured in ``_read_addendum``); a name in
    ``NOT_A_GEORGIA_COUNTY``; DOL left it blank.
    """
    key = _county_key_expr()
    return (
        pl.when(pl.col("_copied_county"))
        .then(pl.lit(BLANK_JOB_ORDER_COUNTY))
        .when(key.is_in(list(NOT_A_GEORGIA_COUNTY)).fill_null(False))
        .then(pl.lit(BLANK_NOT_GEORGIA))
        .when(key.is_null())
        .then(pl.lit(BLANK_DOL))
        .otherwise(None)
    )


def place_counties(
    sites: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Housing county name -> county_fips; a blank county -> the ZIP's county.

    A DOL county is used unless ``blank_reason_expr`` says otherwise;
    ``add_georgia_county_fips`` raises on any unresolved name that is used,
    and an impossible county is corrected only where certain
    (``override_counties``). A blank county is filled from the housing ZIP (its
    population-dominant county, 2020 Census crosswalk); a ZIP missing or absent
    from the crosswalk leaves the site NULL-county (state grain only, never
    hand-mapped). Recovered sites are reclassifications; per-year counts are
    pinned.
    """
    out = sites.with_columns(blank_reason_expr().alias("_blank_reason"))
    out = out.with_columns(
        pl.when(pl.col("_blank_reason").is_null())
        .then(pl.col("housing_county"))
        .otherwise(None)
        .alias("_county_name")
    )
    facts["not_a_georgia_county"] = [
        {
            "fiscal_year": r["year"],
            "case_number": r["CASE_NUMBER"],
            "source": r["source"],
            "stated_county": r["housing_county"],
            "is": NOT_A_GEORGIA_COUNTY[r["_key"]],
            "housing_city": r["housing_city"],
            "housing_postal_code": r["housing_postal_code"],
            "beds": r["_beds"],
            "handling": "not a Georgia county: blank, then the ZIP fallback",
        }
        for r in out.filter(pl.col("_blank_reason") == BLANK_NOT_GEORGIA)
        .with_columns(_county_key_expr().alias("_key"))
        .sort("year", "CASE_NUMBER", "housing_city")
        .iter_rows(named=True)
    ]
    out = add_georgia_county_fips(out, "_county_name")
    out = override_counties(out, manifest, facts)
    out = recover_county_from_zip(
        out, "housing_postal_code", share_col="_zip_county_share"
    )
    blank = out.filter(pl.col("_blank_reason").is_not_null())
    counts = {}
    for year in sorted(EXPECTED_FILE_PROFILE):
        b = blank.filter(pl.col("year") == year)
        got = (
            *(b.filter(pl.col("_blank_reason") == r).height for r in BLANK_REASONS),
            b.filter(pl.col("county_from_zip")).height,
            b.filter(pl.col("county_fips").is_null()).height,
        )
        if any(got):
            counts[year] = got
    _check_pin(
        "county placement (DOL blank, job-order county, not a Georgia county, "
        "ZIP-recovered, unplaced) per year",
        counts,
        EXPECTED_COUNTY_PLACEMENT,
    )
    reasons = {
        BLANK_DOL: "DOL left the housing county blank",
        BLANK_JOB_ORDER_COUNTY: "DOL's FY2026 Q3 addendum gives one county per job "
        "order, not per site",
        BLANK_NOT_GEORGIA: "DOL named another state's county",
    }
    recovered = out.filter(pl.col("county_from_zip"))
    per_reason = recovered.group_by("year", "_blank_reason").len()
    for year, reason, n in per_reason.sort("year", "_blank_reason").iter_rows():
        manifest.record_reclassified(
            int(year),
            int(n),
            "county_fips from the housing ZIP code (the ZIP's population-dominant "
            f"county, 2020 Census crosswalk) where {reasons[reason]}",
        )
    facts["county_placement"] = _county_placement_facts(out)
    unplaced = out.filter(pl.col("county_fips").is_null())
    facts["unplaced"] = [
        {
            "fiscal_year": r["year"],
            "case_number": r["CASE_NUMBER"],
            "source": r["source"],
            "stated_county": r["housing_county"],
            "why_blank": r["_blank_reason"],
            "housing_city": r["housing_city"],
            "housing_postal_code": r["housing_postal_code"],
            "beds": r["_beds"],
            "units": r["_units"],
            "handling": "no usable county and no housing ZIP in the crosswalk; not "
            "hand-mapped - counts at state grain only",
        }
        for r in unplaced.sort("year", "CASE_NUMBER", "housing_city").iter_rows(
            named=True
        )
    ]
    facts["zip_county_agreement"] = zip_county_agreement(out)
    return out.drop("county_from_zip", "_zip_county_share", "_county_name")


def zip_county_agreement(placed: pl.DataFrame) -> dict:
    """How often the housing ZIP's dominant county matches DOL's own county.

    Measured on the kept sites where DOL names a Georgia county (as corrected
    by ``override_counties``), never on the recovered ones: the disagreement
    rate is the expected misassignment rate of a ZIP-recovered county.
    """
    named = placed.filter(
        pl.col("county_fips").is_not_null() & pl.col("_blank_reason").is_null()
    )
    joined = named.with_columns(
        normalize_zip5_expr("housing_postal_code").alias("_zip5")
    ).join(load_zip_county_lookup(), left_on="_zip5", right_on="zip", how="left")
    matched = joined.filter(pl.col("zip_county_fips").is_not_null())
    agree = matched.filter(pl.col("zip_county_fips") == pl.col("county_fips")).height
    disagree = matched.height - agree
    return {
        "georgia_sites_with_dol_county": named.height,
        "zip_dominant_county_agrees": agree,
        "zip_dominant_county_disagrees": disagree,
        "zip_missing_or_not_in_crosswalk": named.height - matched.height,
        "disagreement_rate": _round(disagree / matched.height),
        "disagreements_in_straddling_zips": matched.filter(
            (pl.col("zip_county_fips") != pl.col("county_fips"))
            & (pl.col("zip_county_share") < 1)
        ).height,
    }


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value is not None else None


def _round(value: float | None, digits: int = 4) -> float | None:
    return round(float(value), digits) if value is not None else None


def _site_row(r: dict) -> dict:
    return {
        "fiscal_year": r["year"],
        "case_number": r["CASE_NUMBER"],
        "source": r["source"],
        "housing_city": r["housing_city"],
        "county_fips": r["county_fips"],
        "units": r["_units"],
        "beds": r["_beds"],
    }


def listing_key_exprs() -> list[pl.Expr]:
    """The fields that make two listings of one job order identical."""
    return [
        pl.col("year"),
        pl.col("CASE_NUMBER"),
        normalize_place_text_expr("housing_street").alias("_street"),
        normalize_place_text_expr("housing_city").alias("_city"),
        normalize_zip5_expr("housing_postal_code").alias("_zip5"),
        pl.col("_units"),
        pl.col("_beds"),
    ]


def repeated_listings(sites: pl.DataFrame) -> dict:
    """Listings that repeat another listing of the same job order exactly.

    Same normalized street, city and ZIP, units and beds. Each is counted as
    DOL lists it (it may be a second identical building at the address or a
    double entry; the record cannot tell); this measures how much of each
    year's total such repeats could be. ``repeats_primary`` = an addendum row
    identical to the job order's main-file primary site.
    """
    keyed = sites.select(*listing_key_exprs(), "source")
    groups = (
        keyed.group_by(
            "year", "CASE_NUMBER", "_street", "_city", "_zip5", "_units", "_beds"
        )
        .agg(pl.len().alias("n"), (pl.col("source") == "main").any().alias("has_main"))
        .filter(pl.col("n") > 1)
        .with_columns((pl.col("n") - 1).alias("extra"))
    )
    out = {}
    for year in sorted(EXPECTED_FILE_PROFILE):
        g = groups.filter(pl.col("year") == year)
        main = g.filter(pl.col("has_main"))
        out[str(year)] = {
            "extra_listings": int(g["extra"].sum()),
            "extra_beds": int((g["extra"] * g["_beds"]).sum()),
            "extra_units": int((g["extra"] * g["_units"]).sum()),
            "repeats_primary_listings": int(main["extra"].sum()),
            "repeats_primary_beds": int((main["extra"] * main["_beds"]).sum()),
            "job_orders": g["CASE_NUMBER"].n_unique(),
        }
    return out


def note_site_facts(sites: pl.DataFrame, facts: dict) -> None:
    """Row-level facts the contract prose and the review read."""
    zero = sites.filter((pl.col("_beds") == 0) | (pl.col("_units") == 0))
    facts["zero_capacity_sites"] = [
        _site_row(r) for r in zero.sort("year", "CASE_NUMBER").iter_rows(named=True)
    ]
    facts["largest_sites"] = [
        _site_row(r)
        for r in sites.sort(
            ["_beds", "year", "CASE_NUMBER"], descending=[True, False, False]
        )
        .head(10)
        .iter_rows(named=True)
    ]
    facts["repeated_listings"] = repeated_listings(sites)
    outside = sites.filter(pl.col("WORKSITE_STATE") != GEORGIA_MAIN)
    facts["georgia_housing_with_first_worksite_outside_georgia"] = {
        str(y): {
            "sites": o.height,
            "beds": int(o["_beds"].sum()),
            "applications": o["CASE_NUMBER"].n_unique(),
            "first_worksite_states": dict(
                sorted(o.group_by("WORKSITE_STATE").len().iter_rows())
            ),
        }
        for y in sorted(EXPECTED_FILE_PROFILE)
        if (o := outside.filter(pl.col("year") == y)).height
    }
    placed = sites.filter(pl.col("county_fips").is_not_null())
    per_app = placed.group_by("year", "CASE_NUMBER").agg(
        pl.col("county_fips").n_unique().alias("k")
    )
    all_apps = sites.group_by("year").agg(pl.col("CASE_NUMBER").n_unique().alias("n"))
    placed_apps = per_app.group_by("year").agg(
        pl.len().alias("placed"),
        (pl.col("k") > 1).sum().alias("multi"),
        pl.col("k").max().alias("max_k"),
    )
    facts["applications_by_county_count"] = {
        str(y): {
            "applications": n,
            "with_no_placeable_site": n - (p or 0),
            "with_sites_in_two_or_more_counties": m or 0,
            "most_counties_on_one_application": k,
        }
        for y, n, p, m, k in all_apps.join(placed_apps, on="year", how="left")
        .sort("year")
        .iter_rows()
    }
    beds = sites.group_by("year").agg(pl.col("_beds").sum()).sort("year")
    positions = DOL_SELECTED_STATISTICS_GA_CERTIFIED
    facts["beds_vs_positions_certified"] = {
        str(y): {
            "beds": int(b),
            "positions_certified_georgia_worksites": positions[y],
            "ratio": _round(b / positions[y], 3),
        }
        for y, b in beds.iter_rows()
    }


def assert_state_totals(sites: pl.DataFrame) -> None:
    """Beds / units / sites / applications per year equal the pins."""
    got = sites.group_by("year").agg(SITE_AGGS).sort("year")
    observed = {y: (b, u, s, a) for y, b, u, s, a in got.iter_rows()}
    _check_pin(
        "Georgia state totals (beds, units, sites, applications)",
        observed,
        EXPECTED_STATE_TOTALS,
    )


# =============================================================================
# 6. Gold grains
# =============================================================================


def build_state_rows(sites: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """One row per year, zero-filled."""
    agg = sites.group_by("year").agg(SITE_AGGS)
    filled = fill_grid(complete_grid(years, {}), agg, STATE_KEYS, METRIC_COLUMNS)
    return filled.with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def build_county_rows(sites: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x county_fips on the complete 159-county grid, zero-filled."""
    placed = sites.filter(pl.col("county_fips").is_not_null())
    agg = placed.group_by("year", "county_fips").agg(SITE_AGGS)
    grid = complete_grid(years, {}, county_fips=georgia_county_fips())
    filled = fill_grid(grid, agg, NATURAL_KEYS, METRIC_COLUMNS)
    logger.info(
        f"County grain: {filled.height:,} grid rows ({agg.height} populated "
        "county-years)"
    )
    return filled.with_columns(pl.lit("county").alias("detail_level"))


def unplaced_gaps(sites: pl.DataFrame) -> dict[int, tuple[int, int, int]]:
    """Per year: (beds, units, sites) with no county (state grain only)."""
    gaps = {y: (0, 0, 0) for y in EXPECTED_FILE_PROFILE}
    rows = (
        sites.filter(pl.col("county_fips").is_null())
        .group_by("year")
        .agg(pl.col("_beds").sum(), pl.col("_units").sum(), pl.len())
    )
    for year, beds, units, n in rows.iter_rows():
        gaps[int(year)] = (int(beds), int(units), int(n))
    return gaps


def assert_gold_totals(gold: pl.DataFrame, gaps: dict) -> None:
    """Hard-fail unless the state rows and the county sums match the pins."""
    totals = gold.group_by("year").agg(
        [
            pl.col(m).filter(pl.col("county_fips").is_null()).sum().alias(f"s_{m}")
            for m in METRIC_COLUMNS
        ]
        + [
            pl.col(m).filter(pl.col("county_fips").is_not_null()).sum().alias(f"c_{m}")
            for m in METRIC_COLUMNS
        ]
    )
    _check_pin(
        "gold years", sorted(totals["year"].to_list()), sorted(EXPECTED_FILE_PROFILE)
    )
    for row in totals.iter_rows(named=True):
        year = row["year"]
        state = tuple(row[f"s_{m}"] for m in METRIC_COLUMNS)
        _check_pin(f"FY{year} gold state row", state, EXPECTED_STATE_TOTALS[year])
        diff = tuple(row[f"s_{m}"] - row[f"c_{m}"] for m in ADDITIVE_METRICS)
        _check_pin(
            f"FY{year} state minus county (beds, units, sites)", diff, gaps[year]
        )
        _check_pin(
            f"FY{year} county sum of applications",
            row["c_num_applications"],
            EXPECTED_COUNTY_APPLICATION_SUM[year],
        )


# =============================================================================
# 7. Contract prose and quality checks
# =============================================================================


def _values_sql(rows: dict[int, tuple]) -> str:
    return ", ".join(
        f"({y}, {', '.join(str(v) for v in vals)})" for y, vals in sorted(rows.items())
    )


def _total_checks(gaps: dict[int, tuple[int, int, int]]) -> list[dict]:
    """State totals pinned to the bronze; counties reconcile to the state row."""
    totals_prose = "; ".join(
        f"FY{y} {b:,} beds / {u:,} units / {s:,} sites / {a:,} job orders"
        for y, (b, u, s, a) in sorted(EXPECTED_STATE_TOTALS.items())
    )
    unplaced_prose = "; ".join(
        f"FY{y}: {b:,} beds, {_plural(u, 'unit')}, {_plural(s, 'site')}"
        for y, (b, u, s) in sorted(gaps.items())
        if s
    )
    app_sums = {y: (v,) for y, v in EXPECTED_COUNTY_APPLICATION_SUM.items()}
    app_sum_prose = "; ".join(
        f"FY{y} {v:,}" for y, v in sorted(EXPECTED_COUNTY_APPLICATION_SUM.items())
    )
    return [
        {
            "name": "state_totals_match_bronze_sums",
            "description": (
                "The state row of each fiscal year equals the sums over the "
                "year's Georgia housing sites on certified and partially "
                "certified H-2A job orders (main-file Section D primary site + "
                "Addendum B Housing rows) - TOTAL_OCCUPANCY, TOTAL_UNITS, the "
                "site count and the distinct job orders - exactly, with no "
                f"other year: {totals_prose}."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.b IS NULL "
                "AS missing, g.b <> e.b OR g.u <> e.u OR g.s <> e.s OR g.a <> e.a "
                f"AS differs FROM (VALUES {_values_sql(EXPECTED_STATE_TOTALS)}) AS "
                "e(year, b, u, s, a) FULL OUTER JOIN (SELECT year, "
                "num_housing_beds AS b, num_housing_units AS u, num_housing_sites "
                "AS s, num_applications AS a FROM {object} WHERE county_fips IS "
                "NULL) AS g ON e.year = g.year) WHERE extra OR missing OR differs"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_rows_reconcile_to_state_rows",
            "description": (
                "Per year, the state row minus the sum of the 159 county rows "
                "equals, for beds, units and sites, the housing sites no county "
                f"could be assigned to (state grain only) - {unplaced_prose or 'none'}"
                " - and 0 in every other year. Each site is in exactly one "
                "county."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                + ", ".join(
                    f"MAX(CASE WHEN county_fips IS NULL THEN {m} END) - "
                    f"SUM(CASE WHEN county_fips IS NOT NULL THEN {m} END) AS d_{m}"
                    for m in ADDITIVE_METRICS
                )
                + " FROM {object} GROUP BY year) AS t FULL OUTER JOIN (VALUES "
                f"{_values_sql(gaps)}) AS e(year, b, u, s) ON t.year = e.year WHERE "
                "t.year IS NULL OR e.year IS NULL OR d_num_housing_beds IS NULL OR "
                "d_num_housing_beds <> e.b OR d_num_housing_units <> e.u OR "
                "d_num_housing_sites <> e.s"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_applications_sum_pinned",
            "description": (
                "num_applications is not additive across counties: a job order "
                "with housing in two counties counts in each, and one whose only "
                "Georgia sites could not be placed counts in none. Per year the "
                "sum over the 159 county rows equals the value measured from the "
                f"sites - {app_sum_prose} - and is never below the state row "
                "minus the job orders with no placeable site."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, SUM(CASE WHEN county_fips IS "
                "NOT NULL THEN num_applications END) AS c FROM {object} GROUP BY "
                "year) AS t FULL OUTER JOIN (VALUES "
                f"{_values_sql(app_sums)}"
                ") AS e(year, v) ON t.year = e.year WHERE t.year IS NULL OR e.year "
                "IS NULL OR t.c IS NULL OR t.c <> e.v"
            ),
            "mustBe": 0,
        },
    ]


def _structure_checks() -> list[dict]:
    """Complete grids, contiguous years, no NULL metrics."""
    return [
        {
            "name": "grids_complete_every_year",
            "description": (
                "Structural: every year carries 1 state row and "
                f"{N_COUNTIES} county rows, one per Georgia county; a missing row "
                "would read as 'not reported', not zero."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                "COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS s, "
                "COUNT(county_fips) AS c, COUNT(DISTINCT county_fips) AS dc "
                "FROM {object} GROUP BY year) "
                f"WHERE s <> 1 OR c <> {N_COUNTIES} OR dc <> {N_COUNTIES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_year_gaps",
            "description": "Structural: the covered fiscal years are contiguous.",
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT COUNT(DISTINCT year) AS n, "
                "MIN(year) AS lo, MAX(year) AS hi FROM {object}) "
                "WHERE n <> hi - lo + 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "metrics_never_null",
            "description": (
                "No suppression and no missing cells: every metric is published "
                "on every row, and an empty cell is a real zero."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                + " OR ".join(f"{m} IS NULL" for m in METRIC_COLUMNS)
            ),
            "mustBe": 0,
        },
    ]


def _value_checks() -> list[dict]:
    """Row-level facts that survive aggregation into every cell."""
    return [
        {
            "name": "sites_at_least_applications",
            "description": (
                "A job order counted in a geography lists at least one housing "
                "site there, so num_housing_sites >= num_applications on every row."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_housing_sites < "
                "num_applications"
            ),
            "mustBe": 0,
        },
        {
            "name": "empty_cells_are_empty",
            "description": (
                "A cell has housing sites exactly when it has job orders and "
                "exactly when it has beds, and a cell with no sites has no units. "
                "A few sites list 0 beds, but none is ever the only site in a "
                "cell (a new file could break this: re-check, do not loosen)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE (num_housing_sites = 0) <> "
                "(num_applications = 0) OR (num_housing_sites = 0) <> "
                "(num_housing_beds = 0) OR (num_housing_sites = 0 AND "
                "num_housing_units <> 0)"
            ),
            "mustBe": 0,
        },
    ]


def build_quality_checks(gaps: dict[int, tuple[int, int, int]]) -> list[dict]:
    """The §15b invariants (module docstring)."""
    return [*_total_checks(gaps), *_structure_checks(), *_value_checks()]


def _fmt_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def _plural(n: int, word: str, plural: str | None = None) -> str:
    return f"{n:,} {word if n == 1 else (plural or word + 's')}"


def _verb(n: int, plural_form: str, singular_form: str | None = None) -> str:
    """Present-tense verb agreeing with a count (`list` / `lists`)."""
    if n == 1:
        return singular_form or plural_form + "s"
    return plural_form


def _coverage_prose(facts: dict) -> str:
    """Fiscal-year basis, the partial last year, the universe."""
    partial = facts["partial"]
    by_status = facts["sites_by_case_status"]
    dropped = {
        y: sum(v["sites"] for s, v in st.items() if s not in KEPT_STATUSES)
        for y, st in by_status.items()
    }
    dropped_beds = {
        y: sum(v["beds"] for s, v in st.items() if s not in KEPT_STATUSES)
        for y, st in by_status.items()
    }
    blank = facts["blank_housing_applications"]
    blank_text = " ".join(
        f"{_plural(b['applications_national'], 'FY' + y + ' application')} "
        f"nationally ({b['applications_with_georgia_worksite']} with a Georgia first "
        f"worksite, {b['georgia_worksite_certified']} of them certified) left every "
        "housing field blank (an older version of the form) and list no housing "
        "addendum; their housing is unknown and not counted."
        for y, b in blank.items()
        if b["applications_with_georgia_worksite"]
    )
    return (
        "Federal fiscal years (October 1 - September 30), not calendar years: "
        "`year` is the fiscal year in which DOL's Office of Foreign Labor "
        "Certification issued its final determination on the H-2A application "
        "(the decision date), the basis DOL reports on. "
        f"FY{partial['year']} is PARTIAL: it holds decisions through "
        f"{_fmt_date(partial['window_end'])} only (DOL's cumulative Q"
        f"{partial['quarter']} file) and will be replaced when DOL posts the full "
        "year; do not compare it with complete years. No decision is dated "
        f"before {_fmt_date(partial['first_national'])} nationally or "
        f"{_fmt_date(partial['first_georgia'])} on a job order with Georgia "
        "housing, so October 2025 is all but empty - a gap that falls within the "
        "October 1 - November 12, 2025 federal government shutdown. "
        "The universe is every housing site physically in Georgia listed on an "
        "H-2A job order DOL certified in full or in part in the year "
        "(certifications DOL marks '(Expired)' included): the primary housing "
        "site in Section D of the job order and each additional site in its "
        "Addendum B. Housing on withdrawn and denied job orders is excluded ("
        + ", ".join(
            f"FY{y} {n} sites / {dropped_beds[y]:,} beds"
            for y, n in dropped.items()
            if n
        )
        + "). Each fiscal year counts the determinations issued in it, so a job "
        "order re-determined in a later year counts again, as in DOL's own "
        f"figures. {blank_text}"
    )


def _capacity_prose(facts: dict) -> str:
    """What a bed is, why beds exceed positions, listing quirks."""
    ratio = facts["beds_vs_positions_certified"]
    comparison = "; ".join(
        f"FY{y} {v['beds']:,} beds vs {v['positions_certified_georgia_worksites']:,} "
        "positions"
        for y, v in ratio.items()
    )
    rep = facts["repeated_listings"]
    rep_text = "; ".join(
        f"FY{y} {v['extra_listings']} ({v['extra_beds']:,} beds)"
        for y, v in rep.items()
        if v["extra_listings"]
    )
    zero = facts["zero_capacity_sites"]
    zero_beds = [z for z in zero if z["beds"] == 0]
    zero_units = [z for z in zero if z["units"] == 0 and z["beds"] > 0]
    largest = facts["largest_sites"][0]
    top = [s for s in facts["largest_sites"] if s["beds"] == largest["beds"]]
    largest_where = "listed in " + ", ".join(
        f"FY{y}" for y in sorted({s["fiscal_year"] for s in top})
    )
    thr = facts["total_housing_records"]
    ga_classes: dict[str, int] = {}
    for rec in thr.values():
        for cls, n in rec["georgia_certified_applications"].items():
            ga_classes[cls] = ga_classes.get(cls, 0) + n
    n_ga = sum(ga_classes.values())
    return (
        "Beds are the total occupancy capacity the employer listed for each "
        "housing site (TOTAL_OCCUPANCY) - capacity listed on certified job "
        "orders, not unique beds, beds built, or workers actually housed. A camp "
        "listed on several job orders in a year (an employer's successive "
        "seasons, or several employers sharing it) counts once per job order, "
        "and the listed capacity is a maximum, so Georgia's listed beds exceed "
        "the H-2A positions certified at Georgia worksites (dataset "
        f"h2a_certifications): {comparison}. Units (TOTAL_UNITS) are the "
        "buildings, trailers or apartments as the employer counts them. "
        "Sites are counted as DOL lists them. "
        f"{_plural(len(zero_beds), 'site')} {_verb(len(zero_beds), 'list')} 0 "
        f"beds and {_plural(len(zero_units), 'site')} "
        f"{_verb(len(zero_units), 'list')} 0 units with beds (e.g. one "
        "barracks); they are kept as filed. The largest single listing is "
        f"{largest['beds']:,} beds ({largest_where}); large camps are real and "
        "kept. Some listings repeat another listing of the same job "
        "order exactly (same street address, city, ZIP, units and beds) - "
        f"{rep_text or 'none'} - and are counted as listed, because DOL's record "
        "cannot tell a second identical building at one address from a double "
        "entry; they bound the possible double counting. DOL's own count of a "
        "job order's housing records (TOTAL_HOUSING_RECORDS) is not used: the "
        "record layout defines it as the Addendum B rows, but on "
        f"{ga_classes.get('addendum_rows_plus_1', 0):,} of the {n_ga:,} "
        "certified job orders with Georgia housing it equals the addendum rows "
        "plus the primary site, on "
        f"{ga_classes.get('equals_addendum_rows', 0):,} the addendum rows alone, "
        "and on the rest neither."
    )


def _membership_prose(facts: dict) -> str:
    """Georgia by housing location, both directions."""
    outside = facts["georgia_housing_with_first_worksite_outside_georgia"]
    o_sites = sum(v["sites"] for v in outside.values())
    o_beds = sum(v["beds"] for v in outside.values())
    o_apps = sum(v["applications"] for v in outside.values())
    without = facts["georgia_worksite_without_georgia_housing"]
    w_apps = sum(v["applications"] for v in without.values())
    w_blank = sum(v["housing_fields_blank"] for v in without.values())
    w_states = {s for v in without.values() for s in v["primary_housing_state"]}
    mistyped = [
        m
        for m in facts["non_georgia_state_with_georgia_zip"]
        if m["georgia_zip_and_county"]
    ]
    return (
        "A site is in Georgia by its own address (the housing state), whatever "
        "the job order's first worksite: over all years "
        f"{_plural(o_sites, 'Georgia site')} ({o_beds:,} beds, "
        f"{_plural(o_apps, 'job order')}) belong to job orders whose first "
        "worksite is in another state, and are counted; "
        f"{_plural(w_apps, 'certified job order')} with a Georgia first worksite "
        f"list no Georgia housing ({w_blank} of them left the housing fields "
        "blank; the rest list their primary housing in "
        + ", ".join(sorted(w_states))
        + ") and are not counted. So this table's job orders are "
        "not the same set as h2a_certifications' applications."
        + (
            f" The state field decides: {_plural(len(mistyped), 'site')} "
            f"({sum(int(m['total_occupancy']) for m in mistyped):,} beds) whose "
            "ZIP code and county are Georgia's but whose state field names "
            "another state ("
            + ", ".join(
                f"FY{m['fiscal_year']} {m['city']}, stated {m['stated_state']}"
                for m in mistyped
            )
            + f") {_verb(len(mistyped), 'are', 'is')} not counted."
            if mistyped
            else ""
        )
    )


def _override_prose(record: dict) -> str:
    """The certain-only override and its counts, in housing terms."""
    t = record["totals"]
    text = (
        "County is DOL's own housing county (HOUSING_COUNTY on the main file, "
        "PHYSICAL_LOCATION_COUNTY on the addendum), corrected only by the "
        "certain-only ZIP rule the worksite topics also use; housing street "
        "addresses are not geocoded, unlike those topics' worksite counties. "
        "Where DOL's housing county is impossible for the housing ZIP code - "
        "none of the ZIP's 2020 population lives in it - it is replaced only when "
        f"the right one is certain: at least {COUNTY_OVERRIDE_MIN_ZIP_SHARE:.0%} "
        "of the ZIP's population lives in one other county, and the housing city "
        "is the ZIP's postal name or a Census place in that county, and not also "
        "a place or postal name in the stated county."
    )
    if t["overrides"]:
        years = ", ".join(
            f"FY{y} {v['overrides']}"
            for y, v in record["by_year"].items()
            if v["overrides"]
        )
        text += (
            f" {_plural(t['overrides'], 'site')} ({t['override_beds']:,} beds) "
            f"{'was' if t['overrides'] == 1 else 'were'} moved this way ({years})."
        )
    else:
        text += " No site met that test."
    k = t["known_conflicts"]
    if k:
        reasons = t["known_conflicts_by_reason"]
        parts = [
            (reasons.get(CONFLICT_ZIP_SPLIT, 0), "the ZIP straddles a county line"),
            (
                reasons.get(CONFLICT_CITY_NOT_CORROBORATED, 0),
                "the city does not match the ZIP (the ZIP itself may be mistyped)",
            ),
            (
                reasons.get(CONFLICT_CITY_AMBIGUOUS, 0),
                "the city lies on both sides of the county line",
            ),
        ]
        clauses = [f"in {n:,} {why}" for n, why in parts if n]
        why = (
            clauses[0]
            if len(clauses) == 1
            else ", ".join(clauses[:-1]) + " and " + clauses[-1]
        )
        text += (
            f" Another {_plural(k, 'site')} "
            f"({t['known_conflict_beds']:,} beds) keep a stated county that is "
            "impossible for their ZIP, because the evidence falls short of "
            f"certain: {why}. Their county may be wrong."
        )
    return text


def _reason_total(placement: dict, reason: str, field: str = "sites") -> int:
    return sum(r["blanked"].get(reason, {}).get(field, 0) for r in placement.values())


def _recovery_prose(facts: dict) -> str:
    """Which DOL counties are not used, and how the ZIP places those sites."""
    placement = facts["county_placement"]
    parts = []
    dol = {
        y: r["blanked"][BLANK_DOL]
        for y, r in placement.items()
        if BLANK_DOL in r["blanked"]
    }
    if dol:
        big = max(dol, key=lambda y: dol[y]["sites"])
        rest = ", ".join(f"FY{y} {v['sites']}" for y, v in dol.items() if y != big)
        parts.append(
            "DOL left the housing county blank on "
            f"{_plural(_reason_total(placement, BLANK_DOL), 'site')} "
            f"({_reason_total(placement, BLANK_DOL, 'beds'):,} beds): FY{big} "
            f"{dol[big]['sites']} ({dol[big]['decided_in_last_quarter']} of them "
            "on job orders decided from July 1, the last-quarter gap that also "
            f"blanks FY{big} worksite counties; the rest decided from "
            f"{_fmt_date(dol[big]['first_decision'])})"
            + (f", and a few in other years ({rest})" if rest else "")
            + "."
        )
    copied = [
        y
        for y, v in facts["addendum_county_per_job_order"].items()
        if v["county_is_per_job_order"]
    ]
    if copied:
        others = [
            1 - v["share"]
            for v in facts["addendum_county_per_job_order"].values()
            if not v["county_is_per_job_order"]
        ]
        n = _reason_total(placement, BLANK_JOB_ORDER_COUNTY)
        parts.append(
            "DOL's "
            + "/".join(f"FY{y}" for y in copied)
            + " Addendum B file gives one county per job order, copied onto "
            "every additional site (no job order in it lists two counties; in "
            f"earlier years {min(others):.0%}-{max(others):.0%} of job orders "
            "with sites in three or more ZIP codes list more than one county), "
            f"so for those {_plural(n, 'site')} "
            f"({_reason_total(placement, BLANK_JOB_ORDER_COUNTY, 'beds'):,} beds) "
            "the county is not used."
        )
    for rec in facts["not_a_georgia_county"]:
        parts.append(
            f"One FY{rec['fiscal_year']} site in {rec['housing_city']} names "
            f"{rec['is']}, and its county is not used."
        )
    recovered = sum(r["recovered_sites"] for r in placement.values())
    beds = sum(r["recovered_beds"] for r in placement.values())
    straddling = sum(r["recovered_in_straddling_zips"] for r in placement.values())
    shares = [
        r["min_dominant_county_share"]
        for r in placement.values()
        if r["min_dominant_county_share"] is not None
    ]
    unplaced = sum(r["unplaced_sites"] for r in placement.values())
    parts.append(
        f"Those sites take the county holding most of their housing ZIP code's "
        f"2020 population: {_plural(recovered, 'site')} ({beds:,} beds), "
        f"{straddling:,} of them in ZIP codes that straddle a county line "
        f"(dominant share as low as {min(shares):.0%})"
        + (
            f"; {_plural(unplaced, 'site')} with no usable ZIP "
            "count in the state row only (never hand-mapped)."
            if unplaced
            else "."
        )
    )
    return " ".join(parts)


def _geography_prose(facts: dict, gaps: dict) -> str:
    """County method, ZIP recovery and its risk, unplaced sites."""
    agree = facts["zip_county_agreement"]
    rec_text = _recovery_prose(facts)
    n_compared = (
        agree["zip_dominant_county_agrees"] + agree["zip_dominant_county_disagrees"]
    )
    gap_text = "; ".join(
        f"FY{y} {_plural(s, 'site')}, {b:,} beds, {_plural(u, 'unit')}"
        for y, (b, u, s) in sorted(gaps.items())
        if s
    )
    return (
        _override_prose(facts["county_overrides"])
        + " "
        + rec_text
        + " Where DOL does name the county (as corrected above), the ZIP's dominant "
        f"county disagrees with it on {agree['zip_dominant_county_disagrees']} of "
        f"the {n_compared:,} Georgia sites whose ZIP is in the crosswalk "
        f"({agree['disagreement_rate']:.1%}), so expect roughly that share of the "
        "ZIP-placed sites to sit in a neighboring county. County rows sum to the "
        "state row for beds, units and sites except for the unplaced sites ("
        + (gap_text or "none")
        + "). num_applications is not additive across counties: a job order with "
        "housing in two counties counts in each, so the county rows sum to more "
        "job orders than the state row."
    )


def _closing_prose(facts: dict) -> str:
    dups = facts["duplicate_cases"]
    dup_years = "/FY".join(str(y) for y in sorted({d["fiscal_year"] for d in dups}))
    return (
        f"DOL's FY{dup_years} main files repeat {len(dups)} case numbers (none "
        "with Georgia housing); the latest determination is kept. No "
        "suppression: rows are housing sites on job orders, not people, so the "
        "domain's county small-cell rule does not apply, small county counts are "
        "published, and every zero is a real zero. Housing type, inspection "
        "fields, addresses and employer identity are not published here."
    )


def build_limitations(facts: dict, gaps: dict) -> str:
    return " ".join(
        [
            _coverage_prose(facts),
            _capacity_prose(facts),
            _membership_prose(facts),
            _geography_prose(facts, gaps),
            _closing_prose(facts),
        ]
    )


CONTRACT_DESCRIPTION = (
    "Housing capacity that employers listed for H-2A temporary agricultural "
    "workers at sites in Georgia, by federal fiscal year: the beds (total "
    "occupancy), housing units and housing sites on the job orders the U.S. "
    "Department of Labor's Office of Foreign Labor Certification (OFLC) "
    "certified in the year, and the number of those job orders. Statewide and "
    "by the county of each housing site, from the primary housing in Section D "
    "of each job order and the additional housing in its Addendum B, in OFLC's "
    "H-2A program disclosure data, FY2020 through the third quarter of FY2026."
)


def build_columns(facts: dict) -> list[dict]:
    """Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level."""
    partial = facts["partial"]
    fy25 = EXPECTED_STATE_TOTALS.get(2025, (0, 0, 0, 0))
    placement = facts["county_placement"]
    copied_sites = _reason_total(placement, BLANK_JOB_ORDER_COUNTY)
    copied_beds = _reason_total(placement, BLANK_JOB_ORDER_COUNTY, "beds")
    zero_units = [
        z for z in facts["zero_capacity_sites"] if z["units"] == 0 and z["beds"] > 0
    ]
    zero_years = ", ".join(sorted({f"FY{z['fiscal_year']}" for z in zero_units}))
    n_zero = len(zero_units)
    zero_units_text = (
        f"{_plural(n_zero, 'site')} ({zero_years}) {_verb(n_zero, 'list')} beds "
        f"with 0 units ({'a barracks' if n_zero == 1 else 'e.g. barracks'}) and "
        f"{_verb(n_zero, 'are', 'is')}"
        if zero_units
        else "No site lists beds with 0 units; sites are"
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "label": "Fiscal Year",
            "short_description": (
                "Federal fiscal year of DOL's decision on the job order."
            ),
            "description": (
                "Federal fiscal year (October 1 - September 30; FY2025 = October "
                "1, 2024 - September 30, 2025) of DOL's final determination on "
                "the job order listing the housing, NOT the calendar year. "
                f"FY{min(EXPECTED_FILE_PROFILE)}-FY{partial['year']}. "
                f"FY{partial['year']} is partial: decisions through "
                f"{_fmt_date(partial['window_end'])} only, with no decision on a "
                "job order with Georgia housing before "
                f"{_fmt_date(partial['first_georgia'])} (the October 1 - November "
                "12, 2025 federal shutdown); it will be replaced by the full-year "
                "file."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13071",
            "label": "County",
            "short_description": (
                "County where the housing is; empty on statewide rows."
            ),
            "description": (
                "5-digit FIPS of the county where the housing site is: DOL's "
                "housing county, replaced only where it is impossible for the "
                "housing ZIP code and the right county is certain; where DOL "
                "left it blank (FY2025's last quarter), named another state's "
                "county, or - for FY2026's additional (Addendum B) sites - gave "
                "one county per job order rather than per site "
                f"({copied_sites:,} sites, {copied_beds:,} beds), the county "
                "holding most of the housing ZIP's population. Housing "
                "addresses are not geocoded. Sites with no "
                "placeable county count in statewide rows only. NULL on "
                "statewide rows."
            ),
        },
        {
            "name": "num_housing_beds",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": fy25[0],
            "label": "H-2A Housing Beds Listed",
            "short_description": (
                "Beds (occupancy capacity) employers listed for H-2A workers on "
                "certified job orders."
            ),
            "description": (
                "Total occupancy capacity of the housing sites in the geography "
                "listed on the H-2A job orders DOL certified (in full or in part) "
                "in the fiscal year: the sum of TOTAL_OCCUPANCY, 'the total "
                "occupancy capacity for all of the housing units' at each listed "
                "location (job order Section D item 8; Addendum B item 5). "
                "Capacity listed, not beds built or workers housed: a camp listed "
                "on several job orders in a year counts once per job order, so "
                "beds exceed positions certified."
            ),
        },
        {
            "name": "num_housing_units",
            "type": "int64",
            "unit": "count",
            "example": fy25[1],
            "label": "H-2A Housing Units Listed",
            "short_description": "Housing units (houses, trailers, apartments) listed.",
            "description": (
                "Number of housing units at the same listed sites: the sum of "
                "TOTAL_UNITS, 'the total number of housing units available to "
                "house workers at the listed housing location' (Section D item 7; "
                "Addendum B item 4), as the employer counts them. "
                f"{zero_units_text} kept as filed."
            ),
        },
        {
            "name": "num_housing_sites",
            "type": "int64",
            "unit": "count",
            "example": fy25[2],
            "label": "H-2A Housing Sites Listed",
            "short_description": "Housing locations listed on the job orders.",
            "description": (
                "Number of housing sites listed: each job order's primary housing "
                "site (Section D) and each additional site in its Addendum B, "
                "counted as DOL lists them. The same camp listed on several job "
                "orders counts once per job order."
            ),
        },
        {
            "name": "num_applications",
            "type": "int64",
            "unit": "count",
            "example": fy25[3],
            "label": "Certified Job Orders With Housing Here",
            "short_description": (
                "Certified H-2A job orders listing housing in the geography "
                "(not additive across counties)."
            ),
            "description": (
                "Number of certified or partially certified H-2A applications "
                "(one job order each) decided in the fiscal year that list at "
                "least one housing site in the geography. NOT additive across "
                "counties: a job order with housing in two counties counts in "
                "each, so county rows sum to more than the state row. Not the "
                "same set as h2a_certifications' applications, which are placed "
                "by the first worksite and include every outcome."
            ),
        },
    ]


def emit_contract(facts: dict, gaps: dict[int, tuple[int, int, int]]) -> None:
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="H-2A Worker Housing",
        summary=(
            "Beds, housing units and sites employers listed for H-2A farmworkers "
            "in Georgia on certified job orders, by fiscal year and county."
        ),
        description=CONTRACT_DESCRIPTION,
        usage=(
            "Star-schema fact table. One state row per fiscal year (county_fips "
            "NULL) and county rows on a complete 159-county grid with real zeros. "
            "Beds, units and sites add up across counties; num_applications does "
            "not (a job order with housing in two counties counts in each). "
            "`year` is the federal fiscal year; the last year is partial. Read "
            "directly with DuckDB over Parquet."
        ),
        columns=build_columns(facts),
        source=(
            "U.S. Department of Labor, Employment and Training Administration, "
            "Office of Foreign Labor Certification: H-2A program disclosure data "
            "(Performance Data), main file Section D housing and Addendum B "
            "Housing, FY2020-FY2026 Q3"
        ),
        source_url=SOURCE_URL,
        update_frequency="quarterly",
        year_range=(min(EXPECTED_FILE_PROFILE), max(EXPECTED_FILE_PROFILE)),
        limitations=build_limitations(facts, gaps),
        quality_checks=build_quality_checks(gaps),
        # No suppression: exempt topic (rows are housing sites), so every zero
        # is real and no metric is ever NULL.
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        version=CONTRACT_VERSION,
        non_additive=[
            {
                "column": "county_fips",
                "metrics": ["num_applications"],
                "reason": (
                    "A job order with housing in several Georgia counties counts in "
                    "each, so county num_applications rows add up to more job orders "
                    "than the statewide row (beds, units and sites do add up)."
                ),
            }
        ],
        search_aliases={
            "en": [
                "farmworker housing",
                "migrant labor camps",
                "guest worker housing",
                "employer-provided housing",
                "worker beds",
                "farm worker lodging",
                "immigrant farmworker housing",
                "visa worker housing",
                "labor immigration",
                "housing capacity",
            ],
            "es": [
                "vivienda para campesinos",
                "vivienda de jornaleros",
                "campamentos de migrantes",
                "alojamiento de trabajadores",
                "camas para trabajadores",
                "vivienda de inmigrantes agrícolas",
                "vivienda del empleador",
                "inmigración laboral",
            ],
        },
    )


# =============================================================================
# 8. main()
# =============================================================================


def _fiscal_year_pairs() -> list[tuple[FiscalYearFile, FiscalYearFile]]:
    """The seven main workbooks paired with their addendum by fiscal year."""
    mains = select_fiscal_year_files(sorted(BRONZE_DIR.glob(MAIN_WORKBOOK_GLOB)))
    adds = select_fiscal_year_files(sorted(BRONZE_DIR.glob(ADDENDUM_WORKBOOK_GLOB)))
    years = sorted(EXPECTED_FILE_PROFILE)
    _check_pin("main workbook fiscal years", [f.fiscal_year for f in mains], years)
    _check_pin("addendum workbook fiscal years", [f.fiscal_year for f in adds], years)
    for m, a in zip(mains, adds, strict=True):
        _check_pin(f"FY{m.fiscal_year} addendum quarter", a.quarter, m.quarter)
    return list(zip(mains, adds, strict=True))


def new_facts() -> dict:
    """The empty facts record every run fills in."""
    return {
        "decision_windows": {},
        "case_status_raw_values": {},
        "duplicate_cases": [],
        "blank_housing_applications": {},
        "total_housing_records": {},
        "georgia_worksite_without_georgia_housing": {},
        "non_georgia_state_with_georgia_zip": [],
        "addendum_county_per_job_order": {},
    }


def _partial_year_facts(last: FiscalYearFile, sites: pl.DataFrame, facts: dict) -> dict:
    """The last file must be a partial year; its window and first decisions."""
    if not last.is_partial:
        raise ValueError(
            f"{last.label} is a full year: revise the partial-year prose "
            "(limitations, year description) before publishing"
        )
    first_georgia = sites.filter(pl.col("year") == last.fiscal_year)[
        "_decision_date"
    ].min()
    return {
        "year": last.fiscal_year,
        "quarter": last.quarter,
        "window_end": last.window[1].isoformat(),
        "first_national": facts["decision_windows"][last.label]["min_decision_date"],
        "first_georgia": first_georgia.isoformat(),
    }


def prepare_sites(manifest: TransformManifest, facts: dict) -> pl.DataFrame:
    """Georgia housing sites on certified job orders, with capacity and county."""
    pairs = _fiscal_year_pairs()
    frames = [read_fiscal_year(m, a, manifest, facts) for m, a in pairs]
    copied = [
        int(y)
        for y, v in facts["addendum_county_per_job_order"].items()
        if v["county_is_per_job_order"]
    ]
    _check_pin(
        "addendum files whose county is one value per job order",
        copied,
        EXPECTED_COPIED_COUNTY_YEARS,
    )
    sites = parse_capacity(pl.concat(frames))
    sites = filter_certified(sites, manifest, facts)
    facts["partial"] = _partial_year_facts(pairs[-1][0], sites, facts)
    assert_state_totals(sites)
    sites = place_counties(sites, manifest, facts)
    note_site_facts(sites, facts)
    # No identifier, address or free-text column survives past this point.
    return sites.select("year", "county_fips", "CASE_NUMBER", "_beds", "_units")


def build_gold(sites: pl.DataFrame) -> pl.DataFrame:
    years = pl.DataFrame(
        {"year": sorted(EXPECTED_FILE_PROFILE)}, schema={"year": pl.Int32}
    )
    return pl.concat(
        harmonize_columns(
            [build_state_rows(sites, years), build_county_rows(sites, years)],
            STANDARD_COLUMNS,
            TARGET_TYPES,
        )
    )


def record_notes(
    manifest: TransformManifest, facts: dict, gaps: dict[int, tuple[int, int, int]]
) -> None:
    """Every transform-level finding the data review reads from the manifest."""
    manifest.add_note(
        "shared_bronze",
        f"Files read from {BRONZE_DIR} (the {SIBLING_TOPIC} bronze), pinned by "
        f"data/bronze/immigration/dol_oflc/{TOPIC}/bronze-data-structure.md",
    )
    manifest.add_note(
        "state_totals",
        {
            str(y): dict(zip(METRIC_COLUMNS, v, strict=True))
            for y, v in EXPECTED_STATE_TOTALS.items()
        },
    )
    manifest.add_note(
        "georgia_site_counts",
        {
            str(y): dict(
                zip(
                    [
                        "main_all",
                        "addendum_all",
                        "main_certified",
                        "addendum_certified",
                    ],
                    v,
                    strict=True,
                )
            )
            for y, v in EXPECTED_SITE_COUNTS.items()
        },
    )
    manifest.add_note(
        "unplaced_state_only",
        {str(y): dict(zip(ADDITIVE_METRICS, g, strict=True)) for y, g in gaps.items()},
    )
    manifest.add_note(
        "county_application_sum",
        {str(y): v for y, v in EXPECTED_COUNTY_APPLICATION_SUM.items()},
    )
    for key in sorted(facts):
        manifest.add_note(key, facts[key])
    manifest.add_note(
        "files_not_read",
        "Addendum B employment workbooks, record-layout and selected-statistics "
        "PDFs, census_geocoder_worksites.csv and tl_2020_13_county20.zip (all "
        f"{SIBLING_TOPIC} inputs for worksites)",
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    facts = new_facts()

    # 1. Georgia housing sites (one workbook at a time), filtered and placed.
    sites = prepare_sites(manifest, facts)
    gaps = unplaced_gaps(sites)

    # 2. Both grains as complete grids.
    combined = build_gold(sites)

    # 3. Geography nulling, collision guard, dedup (a formality on complete
    #    grids: no key can repeat; sort_col documents the rule dedup would use).
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    combined = deduplicate_by_levels(
        combined,
        {"county": NATURAL_KEYS, "state": STATE_KEYS},
        sort_col=KEY_METRIC,
    )

    # 4. No §4b masks (see docstring). Hard totals, then pre-export sanity.
    assert_gold_totals(combined, gaps)
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        raise ValueError(f"unexpected NULL-rate spikes: {spikes.details}")
    validate_output(
        combined, required_non_null=["year", *METRIC_COLUMNS, "detail_level"]
    )

    # 5. Manifest notes + stats on the final frame, export, manifest.
    record_notes(manifest, facts, gaps)
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 6. Contract, then ALWAYS LAST: validate the gold against it.
    emit_contract(facts, gaps)
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
