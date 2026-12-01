"""Transform DOL OFLC H-2A labor certifications into a Georgia gold series.

Source: the U.S. Department of Labor, Employment and Training Administration,
Office of Foreign Labor Certification (OFLC) **H-2A temporary agricultural
labor certification** disclosure data, one workbook per federal fiscal year
(one row per application: a Form ETA-9142A with its ETA-790A job order).

Bronze inputs (49 files, ``bronze-data-structure.md``)
------------------------------------------------------
- **Read**: the seven main disclosure workbooks ``H-2A_Disclosure_Data_FY*.xlsx``
  (FY2020, FY2021, FY2022_Q4 ... FY2025_Q4, FY2026_Q3). One workbook is read at
  a time through ``_oflc_shared.read_oflc_workbook`` with a 12-column projection
  (all-string, so the ``#NAME?`` formula-error cells in FY2020/FY2022
  ``ADDITIONAL_JOB_REQUIREMENTS`` cannot abort the read - that column is not
  projected anyway); the Georgia rows are kept and the national frame is
  released before the next workbook is opened. The 74-77 MB workbooks are Excel
  styling, not rows. ``read_bronze_file`` (pandas/openpyxl) is not used: it is
  slow on these workbooks and infers dtypes; read loss is accounted as the
  sheet's declared data rows vs the rows read (``record_read_loss``), and both
  must equal the pinned national row count.
- **Collected, not read**: the 14 Addendum B workbooks (additional places of
  employment - not additive, ``TOTAL_WORKERS`` repeats the application total on
  every site row - and additional housing sites, which belong to the future
  worker-housing family), the 21 record-layout PDFs and the 7 selected-statistics
  PDFs (audit references: their Georgia "positions certified" figures are pinned
  below as ``DOL_SELECTED_STATISTICS_GA_CERTIFIED`` and hard-fail the run).

Measure family (data-cleaning-standards §2a): ONE, family 1 of the structure
doc (SINGLE TOPIC verdict) - an OFLC certification determination on an H-2A job
order. ``num_positions_certified`` (unit count; the topic IS the count of
certified job slots) is the key metric; ``num_positions_requested`` (the same
applications' requested H-2A workers) and ``num_applications`` (the rows) are
same-event variants. ``num_workers_needed`` (contract 1.1.0, 2026-09-25;
``TOTAL_WORKERS_NEEDED``, "total number of US and H-2A full-time workers
needed", Form ETA-790A item A.2a) is the top of a strict subset hierarchy
(§2a criterion 3): certified H-2A positions <= requested H-2A positions (item
A.2b) <= all workers the job order needs, US and H-2A - the same job slots,
one level up, so it belongs here. Worker housing (family 2: ``TOTAL_UNITS``,
``TOTAL_OCCUPANCY``, ``HOUSING_*``) is EXCLUDED - its own topic,
``h2a_worker_housing``. The average hourly wage offer (``WAGE_OFFER`` where
``PER = 'Hour'``) is a DIFFERENT measure family under §2a - a price, not a
count of job slots: choosing between it and positions certified as the one
key metric would be arbitrary, the one-sentence summary needs "and"
("positions certified and the wage offered"), it covers only hourly-paid
certified job orders and does not sum across a breakdown, and in this table no
serving surface could ever chart it. It is its own topic, ``h2a_wage_offers``,
which reads these same Georgia applications through ``prepare_applications``.

Key-metric components (§4c): none. A ``count`` key metric has no
``metric_component`` flags, so ``num_positions_requested`` is served as a
same-event variant without a ``denominator`` flag. No ``share_certified`` /
certification-rate column is published: under §4c its numerator/denominator
flags would belong to the key metric, which is a count; the rate is the ratio
of two published columns.

Gold shape (topic guidance, Shane 2026-09-23)
---------------------------------------------
- ``year`` = the **federal fiscal year** (October 1 - September 30) of
  ``DECISION_DATE``, from the filename token and asserted row by row by
  ``check_decision_date_window``. No ``month`` (the domain rule for work-visa
  topics). FY2026 is the Q3 file: a PARTIAL year (decisions through
  2026-06-30), flagged in ``limitations`` and the ``year`` description.
- **state rows** (``county_fips`` NULL): ``year`` x ``case_status`` (4 + ``all``)
  x ``soc_occupation`` (6 + ``all``) x ``labor_contractor`` (3 + ``all``), the
  full cross product (5 x 7 x 4 = 140 cells a year, within the domain budget of
  ~3,000); every empty cell is a real 0. ``num_workers_needed`` alone can be
  NULL: in the FY2020 cells that hold one of the 18 Georgia applications filed
  without it (below).
- **county rows**: the complete 159-county x year grid with every categorical
  pinned to ``all`` (no county-grain exception). Zeros are real. The topic is in
  ``IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`` (rows are
  job orders, not people), so nothing is suppressed anywhere.
- Georgia = ``WORKSITE_STATE == 'GA'`` exactly (the FIRST worksite; DOL's own
  state-of-employment statistic). Geography is never taken from employer,
  point-of-contact, agent or attorney addresses (``EMPLOYER_COUNTRY =
  'GEORGIA'`` is the country).

Key decisions (each recorded on the manifest)
---------------------------------------------
- **Positions certified** = Σ ``TOTAL_WORKERS_H2A_CERTIFIED`` over Georgia rows,
  ALL statuses, blank -> 0 (DOL leaves it blank on withdrawn/denied rows). This
  reproduces DOL's "positions certified by state of employment" exactly in every
  year; one FY2022 withdrawn application carries 1 certified position and is
  kept (DOL's total includes it).
- **case_status**: strip whitespace (2 FY2025 national rows carry a trailing
  space) and the ``Determination Issued - `` prefix, fold ``(Expired)`` into
  its base status -> ``certified`` / ``partially_certified`` / ``withdrawn`` /
  ``denied``. Every national raw value per file is inventoried on the manifest
  (``case_status_raw_values``); the categorical record carries the effective
  raw -> gold map of the Georgia rows.
- **soc_occupation**: ``normalize_soc_code_expr`` folds ``45-2092.00`` /
  O*NET detail codes (``45-2092.02``) to the SOC. The five SOC codes with the
  most Georgia positions certified over FY2020-FY2026 are named
  (``SOC_OCCUPATION_CODES``: 45-2092, 45-2091, 45-2093, 13-1074, 53-3032);
  every other code is ``other`` (the effective per-code map is on the manifest,
  so ``other`` is auditable). A Georgia SOC that does not normalize stops the
  run.
- **labor_contractor**: ``H2A_LABOR_CONTRACTOR`` Y/N -> ``yes`` / ``no``; blank
  (18 FY2020 Georgia applications, among the 624 FY2020 rows that also lack
  ``TOTAL_WORKERS_NEEDED`` and the housing fields) -> ``unknown`` so the parts
  sum to ``all`` exactly; the blank count per year is pinned.
- **County**: ``WORKSITE_COUNTY`` -> FIPS through ``add_georgia_county_fips``
  (raises on any unresolved non-null Georgia name; FY2020's mixed case and
  FY2026 Q3's `` COUNTY`` suffix resolve). DOL's own county is sometimes
  impossible for the worksite ZIP (``APPLING``, the first county on the form,
  on worksites across the state; a city typed as the county, ``NEWTON`` for
  Newton in Baker County).
  First the worksite street address: ``place_by_address`` looks it up in
  the topic's Census Geocoder bronze (``census_geocoder_worksites.csv``);
  where the geocoder matched the same ZIP, house number and street, the
  address's county fills a blank DOL county, and replaces a different one only
  when a second sign agrees - DOL's county holds under 5% of the ZIP's
  residents, or the point lies at least 500 m from DOL's county (2020 TIGER
  boundaries, ``tl_2020_13_county20.zip``) - else DOL's county is kept and
  counted as disputed; counts pinned
  (``EXPECTED_ADDRESS_PLACEMENT``), every replacement on the manifest
  (``address_placement``). Then, for the rows the address did not settle,
  ``override_certain_county_conflicts`` (Shane,
  2026-09-24: override only when certain) replaces it with the ZIP's county
  only when the stated county has no 2020 population in the ZIP, at least 99%
  of the ZIP lives in one county, and the worksite city is the ZIP's USPS
  name or a Census place in that county (and not also one in the stated
  county); every override and every "known conflict" left as stated is listed
  on the manifest (``county_overrides``) and the per-year counts are pinned
  (``EXPECTED_COUNTY_OVERRIDES``). State totals cannot change: positions only
  move between Georgia counties. FY2025 applications decided in the
  last quarter carry no county: the street address places 58 of the 132 and
  ``recover_county_from_zip`` assigns the ZIP's population-dominant county
  (2020 Census crosswalk) to 73 more, each logged as a reclassification; one
  (ZIP 30472, not in the crosswalk, no certain address) stays NULL and
  counts at state grain only. It is NOT hand-mapped. The misassignment risk is
  measured in-run (``zip_county_agreement``: on applications where DOL does
  name a county - as corrected by the override - how often the ZIP's dominant
  county disagrees) and stated in ``limitations``.
- **Dedup tie-break**: DOL's page describes each file as unique records "based
  on the most recent date a case determination decision was issued", yet FY2020
  repeats 4 case numbers and FY2021 2 (none in Georgia). Within a file the row
  with the latest ``DECISION_DATE`` wins (the full timestamp, then the latest
  ``RECEIVED_DATE``, then the remaining projected columns for determinism).
  No pair is identical in every column read. The dropped rows are logged
  (``record_filtered`` + ``duplicate_cases`` note) and asserted to be outside
  Georgia. No cross-year dedup: a case re-determined in a later fiscal year is
  a new determination in that year, as DOL counts it. The gold-level
  ``deduplicate_by_levels(..., sort_col="num_positions_certified")`` runs on
  complete grids built by ``complete_grid`` and removes nothing.
- **num_workers_needed** (1.1.0) = Σ ``TOTAL_WORKERS_NEEDED`` (integer >= 1
  where present). It is blank on exactly the 18 FY2020 Georgia applications
  that also leave ``H2A_LABOR_CONTRACTOR`` and the housing fields blank (an
  older form version; asserted to be the same rows). A sum over them would
  understate, so a cell holding any of them is NULL (never 0); a cell with no
  applications is 0. Georgia sums per year are pinned
  (``EXPECTED_WORKERS_NEEDED``). Four Georgia applications (one a year,
  FY2023-FY2026) request more H-2A workers than their total workers needed - a
  filing inconsistency, kept as filed (each value is conceivable; only the pair
  disagrees); the Georgia totals always satisfy needed >= requested (a quality
  check). County rows reconcile to the state row as the counts do (the FY2025
  unplaced application's workers needed is the only gap); in FY2020 the state
  total is NULL and so is every county row holding one of the 18.
- **§4b**: no masks. Four Georgia applications certify MORE positions than they
  requested (FY2020 1, FY2025 3; e.g. 142 requested / 206 certified) -
  conceivable (a job-order amendment raising the worker count after filing),
  preserved as DOL's figure, and needed for the PDF totals. So certified may
  exceed requested in a cell; only the state totals are asserted.

Quality checks (§15b), authored in ``build_quality_checks``: the state totals
pinned to DOL's selected-statistics PDFs; county rows reconcile to the state
row exactly up to the pinned unplaceable amounts (``num_workers_needed`` too,
wherever the state total is published; its NULL county cells counted); complete
grids (140 state + 159 county rows a year, county categoricals pinned to
``all``) and no year gaps;
each categorical's parts sum to its ``all`` total (all four metrics; for
``num_workers_needed`` wherever the total is published, and the total is NULL
exactly when a part is); metrics never NULL except ``num_workers_needed`` in
FY2020 cells; the Georgia total of workers needed pinned to the bronze sums
and never below the positions requested; every application requests at least
one worker (requested >= applications; no applications <=> no positions);
denied applications certify nothing; the state total certified never exceeds
the state total requested.

Parse assertions: per-file national rows, Georgia rows, Georgia Σ certified and
Σ requested (``EXPECTED_FILE_PROFILE``); duplicate case numbers per file; the
FY2025 ZIP-recovery counts (``EXPECTED_ZIP_RECOVERY``); the county overrides
and known conflicts per year (``EXPECTED_COUNTY_OVERRIDES``); blank
labor-contractor flags (``EXPECTED_LABOR_CONTRACTOR_BLANK``). A mismatch stops
the run. The grid
helpers (``cube_aggregate``, ``complete_grid``, ``fill_grid``) come from the
domain module ``src/etl/immigration/_grid.py`` - the domain's one
implementation of the state cross product and the 159-county grid (the
``deportation_data`` transforms use the same functions, re-exported by their
``_shared.py``).

Usage:
    uv run python -m src.etl.immigration.dol_oflc.h2a_certifications.transform
"""

from __future__ import annotations

import gc
import logging
from collections.abc import Sequence
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.immigration._grid import (
    ALL,
    complete_grid,
    cube_aggregate,
    fill_grid,
    georgia_county_fips,
)
from src.etl.immigration.dol_oflc._oflc_shared import (
    COUNTY_BOUNDARIES_FILENAME,
    FiscalYearFile,
    add_georgia_county_fips,
    address_column_prose,
    address_placement_counts,
    address_placement_facts,
    address_placement_prose,
    address_settled_expr,
    check_decision_date_window,
    county_override_column_prose,
    county_override_counts,
    county_override_facts,
    county_override_prose,
    geocode_county_distances,
    load_worksite_geocodes,
    load_zip_county_lookup,
    normalize_soc_code_expr,
    normalize_zip5_expr,
    override_certain_county_conflicts,
    parse_excel_date_expr,
    parse_number_expr,
    place_by_certain_address,
    read_oflc_workbook,
    recover_county_from_zip,
    select_fiscal_year_files,
    worksite_address_parts,
    zip_rule_address_agreement,
)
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

TOPIC = "h2a_certifications"
# 1.1.0 adds num_workers_needed (an additive schema change).
CONTRACT_VERSION = "1.1.0"
BRONZE_DIR = Path("data/bronze/immigration/dol_oflc/h2a_certifications")
GOLD_DIR = Path("data/gold/immigration/h2a_certifications")
SOURCE_URL = "https://www.dol.gov/agencies/eta/foreign-labor/performance"

# The seven main disclosure workbooks; the Addendum B workbooks carry the same
# FY tokens and are never read (see module docstring).
MAIN_WORKBOOK_GLOB = "H-2A_Disclosure_Data_FY*.xlsx"

GEORGIA = "GA"  # WORKSITE_STATE is a 2-letter code on the main file

# The only columns read. No employer, contact, attorney or agent field is
# projected, so none can reach gold. The first worksite's street address is
# read only to look up its Census geocode (``place_by_address``) and is dropped
# with the other identifiers before gold.
WORKSITE_STREET_COL = "WORKSITE_ADDRESS"
WAGE_COLUMNS = ["WAGE_OFFER", "PER"]
READ_COLUMNS = [
    "CASE_NUMBER",
    "CASE_STATUS",
    "RECEIVED_DATE",
    "DECISION_DATE",
    "H2A_LABOR_CONTRACTOR",
    "SOC_CODE",
    "TOTAL_WORKERS_H2A_REQUESTED",
    "TOTAL_WORKERS_H2A_CERTIFIED",
    "TOTAL_WORKERS_NEEDED",
    # The wage offer is read for the sibling topic h2a_wage_offers (it calls
    # prepare_applications with extra_columns); this topic never aggregates it.
    *WAGE_COLUMNS,
    WORKSITE_STREET_COL,
    "WORKSITE_CITY",
    "WORKSITE_STATE",
    "WORKSITE_POSTAL_CODE",
    "WORKSITE_COUNTY",
]

# Header signatures of the structure doc's five eras, most specific first. The
# projected columns above carry the same names in every era, so the era is a
# manifest label and a guard against an unrecognized layout, not a router.
ERA_SIGNATURES: dict[str, list[str]] = {
    "era5_fy2025_fy2026": ["LAWFIRM_BUSINESS_FEIN", "PREPARER_FEIN"],
    "era4_fy2024": ["AG_ASSN_OR_AGENCY_STATUS", "EMPLOYER_FEIN"],
    "era3_fy2022_fy2023": ["ADDENDUM_C_ATTACHED", "ADDITIONAL_JOB_REQUIREMENTS"],
    "era2_fy2021": ["ADDENDUM_C_ATTACHED", "SPECIAL_REQUIREMENTS"],
    "era1_fy2020": ["HOURLY_WORK_SCHEDULE_START", "ADDITIONAL_JOB_REQUIREMENTS"],
}

# Parse assertions, measured on the bronze (structure doc + batch notes):
# fiscal year -> (quarter, national rows, Georgia rows, Georgia Σ certified,
# Georgia Σ requested). Quarter None = an annual file (the full year).
EXPECTED_FILE_PROFILE: dict[int, tuple[int | None, int, int, int, int]] = {
    2020: (None, 14_063, 417, 27_614, 29_442),
    2021: (None, 16_334, 563, 35_205, 37_336),
    2022: (4, 19_088, 614, 34_974, 36_441),
    2023: (4, 20_881, 723, 37_536, 40_180),
    2024: (4, 22_621, 851, 43_436, 45_320),
    2025: (4, 24_526, 867, 42_723, 44_343),
    2026: (3, 20_638, 752, 39_586, 40_618),
}

# DOL OFLC "H-2A Selected Statistics" PDFs, "Review of Positions Certified -
# Top 10 States of Employment": Georgia's positions certified per fiscal year
# (FY2026 = Q3, October 1, 2025 - June 30, 2026). The gold state total must
# equal these exactly - a hard failure in-run and a contract quality check.
DOL_SELECTED_STATISTICS_GA_CERTIFIED: dict[int, int] = {
    2020: 27_614,
    2021: 35_205,
    2022: 34_974,
    2023: 37_536,
    2024: 43_436,
    2025: 42_723,
    2026: 39_586,
}

# Georgia Σ TOTAL_WORKERS_NEEDED per fiscal year over the applications that
# report it, and the applications that leave it blank (FY2020 only: the same 18
# as the blank labor-contractor flag). A drift stops the run.
EXPECTED_WORKERS_NEEDED: dict[int, int] = {
    2020: 30_009,
    2021: 40_795,
    2022: 39_730,
    2023: 45_228,
    2024: 48_544,
    2025: 48_772,
    2026: 43_451,
}
EXPECTED_WORKERS_NEEDED_BLANK: dict[int, int] = {2020: 18}

# Duplicated CASE_NUMBERs per file (all outside Georgia; see dedup tie-break).
EXPECTED_DUPLICATE_CASES: dict[int, int] = {2020: 4, 2021: 2}

# FY2025 blank counties: year -> (Georgia rows with no WORKSITE_COUNTY, rows
# placed by their street address, rows recovered from the ZIP, rows left
# unplaceable). Every other year is (0, 0, 0, 0). 2026-09-27: 10 more blanks
# placed by the address, read by the street parser (read_street_line) past a
# farm name ("Dollar Farm 1220 Hutchinson Ferry Road").
EXPECTED_ZIP_RECOVERY: dict[int, tuple[int, int, int, int]] = {
    2025: (132, 68, 63, 1),
}

# County from the worksite street address (``place_by_address``; Shane,
# 2026-09-24: correct a county whenever the right one is certain): year ->
# (applications whose DOL county the address replaced, blank counties it
# filled, DOL counties it confirmed, DOL counties it disputes but cannot
# overturn alone, applications with no certain match). A drift - new bronze,
# or a re-geocoded address - stops the run. 2026-09-27: 192 formerly uncertain
# applications settled by the street parser (read_street_line: a line read past
# a leading farm name, a closed farm label such as "Field 1:", a list marker or
# coordinates; geocoder_street sent the rewritten lines to the geocoder, 138 new
# geocode rows): 171 confirmed, 10 moved, 10 placed, 1 disputed. 13 of the 20
# moved or placed applications land where the approved gold already had them
# (the ZIP rule or the impossible-county override: DOL's form-default Appling
# for Ocilla and Bainbridge farms, Colquitt for a Statesboro one). The 7 that
# move gold sit at 4 addresses, each borne out by
# records outside the geocoder (2026-09-27 review): 2214 J Frank Culpepper Rd,
# Lowndes -> Echols (the road lies wholly in Echols; DOL says Echols on 13 other
# applications there), 2984 Lecounte Rd, Liberty -> McIntosh (the road lies
# wholly in McIntosh), 2297 Hwy 56 W, Montgomery -> Toombs (Montgomery's SR 56
# ranges stop at 899; DOL says Toombs on 17 other applications) and 616 Oveda
# Fussell Rd, Atkinson -> Coffee (the road lies wholly in Coffee).
# 2026-09-27 (follow-up): ADDRESS_COUNTY_PINS put "754 Oveda Russell Rd", 31650
# (FY2024, denied: 74 requested, 0 certified) in Coffee, moving it from DOL's
# Atkinson: Coffee's address point and tax parcel 0001 002 are at 754 Oveda
# Fussell Rd, the same filing's Addendum B writes Fussell, and no Oveda Russell
# road exists in Georgia. 1 moved, 1 fewer uncertain.
EXPECTED_ADDRESS_PLACEMENT: dict[int, tuple[int, int, int, int, int]] = {
    2020: (13, 0, 183, 3, 218),
    2021: (27, 0, 269, 1, 266),
    2022: (6, 0, 324, 2, 282),
    2023: (11, 0, 378, 1, 333),
    2024: (19, 0, 457, 3, 372),
    2025: (10, 68, 395, 0, 394),
    2026: (23, 0, 406, 2, 321),
}

# Certain-only county overrides (``override_certain_county_conflicts``; Shane,
# 2026-09-24): year -> (applications whose impossible WORKSITE_COUNTY is
# replaced by the ZIP's county, "known conflicts" - an impossible county kept as
# stated because the ZIP straddles a county line or the city does not confirm
# the ZIP). Every other year is (0, 0). A drift stops the run. 2026-09-27: the
# FY2020-22 overrides at addresses the street parser now reads (3) are settled
# by the address before this rule runs.
EXPECTED_COUNTY_OVERRIDES: dict[int, tuple[int, int]] = {
    2020: (0, 9),
    2021: (2, 3),
    2022: (2, 5),
    2023: (3, 11),
    2024: (2, 6),
    2025: (1, 16),
    2026: (1, 16),
}
APPLING_FIPS = "13001"  # the form-default county the H-2A review found

# =============================================================================
# 2. Normalization maps
# =============================================================================

CASE_STATUS_PREFIX = "Determination Issued - "

# Keyed on CASE_STATUS after stripping whitespace and the prefix above.
# "(Expired)" marks a certification whose validity period had passed when DOL
# cut the file: it was still certified, so it folds into its base status.
CASE_STATUS_MAP: dict[str, str] = {
    "Certification": "certified",
    "Certification (Expired)": "certified",
    "Partial Certification": "partially_certified",
    "Partial Certification (Expired)": "partially_certified",
    "Withdrawn": "withdrawn",
    "Denied": "denied",
}
CASE_STATUS_VALUES: list[str] = [
    ALL,
    "certified",
    "partially_certified",
    "withdrawn",
    "denied",
]

# The five SOC codes with the most Georgia positions certified, FY2020-FY2026
# (45-2092 ~253.7k, 45-2091 ~4.1k, 45-2093 ~1.7k, 13-1074 433, 53-3032 312).
# Names follow the SOC 2018 titles. Every other code -> OTHER.
OTHER = "other"
SOC_OCCUPATION_CODES: dict[str, str] = {
    "45-2092": "crop_nursery_greenhouse_farmworkers",
    "45-2091": "agricultural_equipment_operators",
    "45-2093": "farm_ranch_animal_farmworkers",
    "13-1074": "farm_labor_contractors",
    "53-3032": "heavy_tractor_trailer_truck_drivers",
}
SOC_TITLES: dict[str, str] = {
    "45-2092": "Farmworkers and Laborers, Crop, Nursery, and Greenhouse",
    "45-2091": "Agricultural Equipment Operators",
    "45-2093": "Farmworkers, Farm, Ranch, and Aquacultural Animals",
    "13-1074": "Farm Labor Contractors",
    "53-3032": "Heavy and Tractor-Trailer Truck Drivers",
}
SOC_OCCUPATION_VALUES: list[str] = [ALL, *SOC_OCCUPATION_CODES.values(), OTHER]

# H2A_LABOR_CONTRACTOR is Y/N; a blank (FY2020 only) is recorded as UNKNOWN so
# the parts partition `all`. BLANK_TOKEN stands for the blank on the manifest.
UNKNOWN = "unknown"
BLANK_TOKEN = "(blank)"
# Georgia applications with a blank H2A_LABOR_CONTRACTOR, per fiscal year (FY2020
# rows that also lack TOTAL_WORKERS_NEEDED and housing); no other year has any.
EXPECTED_LABOR_CONTRACTOR_BLANK: dict[int, int] = {2020: 18}
LABOR_CONTRACTOR_MAP: dict[str, str] = {"Y": "yes", "N": "no"}
LABOR_CONTRACTOR_VALUES: list[str] = [ALL, "yes", "no", UNKNOWN]

CATEGORICALS = ["case_status", "soc_occupation", "labor_contractor"]
CATEGORICAL_VALUES: dict[str, list[str]] = {
    "case_status": CASE_STATUS_VALUES,
    "soc_occupation": SOC_OCCUPATION_VALUES,
    "labor_contractor": LABOR_CONTRACTOR_VALUES,
}
# Domain budget: product of (values + 1) across the categoricals <= ~3,000.
CATEGORICAL_BUDGET = 3_000

# =============================================================================
# 3. Gold schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "case_status",
    "soc_occupation",
    "labor_contractor",
    "num_positions_certified",
    "num_positions_requested",
    "num_applications",
    "num_workers_needed",
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "case_status": pl.Utf8,
    "soc_occupation": pl.Utf8,
    "labor_contractor": pl.Utf8,
    "num_positions_certified": pl.Int64,
    "num_positions_requested": pl.Int64,
    "num_applications": pl.Int64,
    "num_workers_needed": pl.Int64,
    "detail_level": pl.Utf8,
}
# The three metrics published on every row (never NULL, zero-filled on empty
# cells); num_workers_needed can be NULL (FY2020 cells with a blank) and is
# handled beside them.
COUNT_METRICS = [
    "num_positions_certified",
    "num_positions_requested",
    "num_applications",
]
NEEDED = "num_workers_needed"
METRIC_COLUMNS = [*COUNT_METRICS, NEEDED]
NATURAL_KEYS = ["year", "county_fips", *CATEGORICALS]
STATE_KEYS = ["year", *CATEGORICALS]
N_COUNTIES = 159

# One aggregation set for both grains (application rows -> gold cells).
COUNT_AGGS = [
    pl.col("_certified").sum().cast(pl.Int64).alias("num_positions_certified"),
    pl.col("_requested").sum().cast(pl.Int64).alias("num_positions_requested"),
    pl.len().cast(pl.Int64).alias("num_applications"),
    # NULL when any application in the cell left TOTAL_WORKERS_NEEDED blank: a
    # sum over the others would understate the cell.
    pl.when(pl.col("_needed").null_count() > 0)
    .then(None)
    .otherwise(pl.col("_needed").sum())
    .cast(pl.Int64)
    .alias(NEEDED),
]


def _grid_size() -> int:
    size = 1
    for values in CATEGORICAL_VALUES.values():
        size *= len(values)
    return size


STATE_CELLS_PER_YEAR = _grid_size()

# =============================================================================
# 4. Bronze reading (one workbook at a time)
# =============================================================================


def _detect_era(header: tuple[str, ...], path: Path) -> str:
    """Era label from the workbook header; an unrecognized layout stops the run."""
    era = detect_era_by_columns(pl.DataFrame(schema=list(header)), ERA_SIGNATURES)
    if era is None:
        raise ValueError(f"{path.name}: header matches no known era signature")
    return era


def _drop_duplicate_cases(
    national: pl.DataFrame, year: int, manifest: TransformManifest
) -> tuple[pl.DataFrame, list[dict]]:
    """Keep one row per CASE_NUMBER within a file: the latest determination.

    DOL describes each file as unique records by the most recent determination
    date, so the latest DECISION_DATE wins; its raw timestamp (FY2020 carries a
    time of day), then the latest RECEIVED_DATE, then the other projected
    columns break ties deterministically. The duplicated cases must all lie
    outside Georgia, so the drop cannot move a Georgia total.
    """
    dup = national.filter(pl.col("CASE_NUMBER").is_duplicated())
    n_cases = dup["CASE_NUMBER"].n_unique()
    if n_cases != EXPECTED_DUPLICATE_CASES.get(year, 0):
        raise ValueError(
            f"FY{year}: {n_cases} duplicated CASE_NUMBER(s), expected "
            f"{EXPECTED_DUPLICATE_CASES.get(year, 0)}"
        )
    if n_cases == 0:
        return national, []
    if (dup["WORKSITE_STATE"] == GEORGIA).any():
        raise ValueError(
            f"FY{year}: a duplicated CASE_NUMBER has a Georgia worksite - "
            "re-inspect the tie-break before dropping it"
        )
    order = [
        "_decision_date",
        "DECISION_DATE",
        "RECEIVED_DATE",
        *[c for c in READ_COLUMNS if c not in ("DECISION_DATE", "RECEIVED_DATE")],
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
                "worksite_states": sorted(set(rows["WORKSITE_STATE"].to_list())),
                "identical_in_read_columns": (
                    rows.select(READ_COLUMNS).unique().height == 1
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
        "duplicate CASE_NUMBER within the file (kept the latest determination; "
        "none in Georgia)",
    )
    logger.info(f"FY{year}: dropped {dropped} duplicate-case row(s): {detail}")
    return deduped, detail


def _case_status_inventory(national: pl.DataFrame) -> dict[str, int]:
    """Every raw CASE_STATUS value in the file (national), with its row count."""
    counts = national.group_by("CASE_STATUS").len().sort("CASE_STATUS")
    return {repr(v): int(n) for v, n in counts.iter_rows()}


def _null_county_window(national: pl.DataFrame) -> dict | None:
    """National decision-date span of rows with no WORKSITE_COUNTY, if any."""
    blank = national.filter(pl.col("WORKSITE_COUNTY").is_null())
    if blank.height == 0:
        return None
    return {
        "rows": blank.height,
        "first_decision": blank["_decision_date"].min().isoformat(),
        "last_decision": blank["_decision_date"].max().isoformat(),
    }


def _read_workbook(fy: FiscalYearFile, manifest: TransformManifest) -> pl.DataFrame:
    """Read one workbook's projection; record file, read loss and bronze rows.

    Returns the national frame (all strings) plus the parsed `_decision_date`.
    The declared sheet height must equal both the rows read and the pinned
    national row count, so a truncated read stops the run.
    """
    year = fy.fiscal_year
    quarter, n_rows, *_ = EXPECTED_FILE_PROFILE[year]
    if fy.quarter != quarter:
        raise ValueError(f"{fy.path.name}: quarter {fy.quarter}, expected {quarter}")
    sheet = read_oflc_workbook(fy.path, READ_COLUMNS)
    era = _detect_era(sheet.header, fy.path)
    manifest.record_file(fy.path, year, era, sheet.sheet_rows, list(sheet.header))
    manifest.record_read_loss(
        year,
        fy.path.name,
        sheet.sheet_rows,
        sheet.df.height,
        note=(
            f"{sheet.blank_rows_dropped} row(s) blank in every projected column"
            if sheet.blank_rows_dropped
            else None
        ),
    )
    if sheet.sheet_rows != n_rows or sheet.df.height != n_rows:
        raise ValueError(
            f"{fy.path.name}: {sheet.sheet_rows} declared / {sheet.df.height} read "
            f"rows, expected {n_rows}"
        )
    manifest.record_bronze(year, sheet.df.height)
    national = sheet.df.with_columns(
        parse_excel_date_expr("DECISION_DATE").alias("_decision_date")
    )
    # A present-but-unparseable decision date would slip past the window check.
    unparsed = national.filter(
        pl.col("_decision_date").is_null() & pl.col("DECISION_DATE").is_not_null()
    )
    if unparsed.height:
        raise ValueError(
            f"{fy.path.name}: unparseable DECISION_DATE "
            f"{unparsed['DECISION_DATE'].head(5).to_list()}"
        )
    logger.info(f"{fy.label}: era {era}")
    return national


def _filter_georgia(
    national: pl.DataFrame, fy: FiscalYearFile, manifest: TransformManifest
) -> pl.DataFrame:
    """Keep the rows whose first worksite is in Georgia (exact 'GA').

    A spelled-out or padded variant would be silently dropped by the exact
    match, so any such variant stops the run instead.
    """
    state = pl.col("WORKSITE_STATE")
    variants = national.filter(
        state.str.strip_chars().str.to_uppercase().is_in([GEORGIA, "GEORGIA"])
        & (state != GEORGIA)
    )
    if variants.height:
        raise ValueError(
            f"{fy.path.name}: Georgia worksite-state variants "
            f"{variants['WORKSITE_STATE'].unique().to_list()}"
        )
    georgia = national.filter(state == GEORGIA).with_columns(
        pl.lit(fy.fiscal_year, dtype=pl.Int32).alias("year")
    )
    dropped = national.height - georgia.height
    manifest.record_filtered(
        fy.fiscal_year,
        dropped,
        "first worksite outside Georgia (WORKSITE_STATE != 'GA')",
    )
    top = (
        national.filter(state != GEORGIA)
        .group_by("WORKSITE_STATE")
        .len()
        .sort("len", descending=True)
        .head(3)
    )
    logger.info(
        f"{fy.label}: {georgia.height} Georgia rows kept, {dropped:,} other-state "
        f"rows dropped (largest: {dict(top.iter_rows())})"
    )
    return georgia


def read_fiscal_year(
    fy: FiscalYearFile, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Read one workbook; return its Georgia application rows (all strings).

    Records the decision-date window, the national case-status inventory and
    the national blank-county span, drops duplicate cases, filters to Georgia,
    and releases the national frame before the next workbook is opened.
    """
    national = _read_workbook(fy, manifest)
    window = check_decision_date_window(national, fy, "_decision_date")
    facts["decision_windows"][fy.label] = window.as_dict()
    facts["case_status_raw_values"][fy.label] = _case_status_inventory(national)
    null_window = _null_county_window(national)
    if null_window:
        facts["national_null_county"][str(fy.fiscal_year)] = null_window

    national, dup_detail = _drop_duplicate_cases(national, fy.fiscal_year, manifest)
    facts["duplicate_cases"].extend(dup_detail)
    georgia = _filter_georgia(national, fy, manifest)
    del national
    gc.collect()

    first = georgia["_decision_date"].min()
    facts["georgia_first_decision"][fy.label] = first.isoformat()
    facts["georgia_null_decision_dates"][fy.label] = georgia[
        "_decision_date"
    ].null_count()
    return georgia


# =============================================================================
# 5. Georgia application rows: metrics, categoricals, county
# =============================================================================


POSITION_COLUMNS = ["TOTAL_WORKERS_H2A_REQUESTED", "TOTAL_WORKERS_H2A_CERTIFIED"]


def parse_positions(apps: pl.DataFrame) -> pl.DataFrame:
    """Requested / certified strings -> Int64; blank certified -> 0.

    Requested is required and at least 1 on every application; certified is
    blank on withdrawn/denied rows (counted 0, as DOL's own state total does).
    A present value that does not parse as a non-negative integer stops the run.
    """
    out = apps.with_columns(
        parse_number_expr("TOTAL_WORKERS_H2A_REQUESTED").alias("_requested_f"),
        parse_number_expr("TOTAL_WORKERS_H2A_CERTIFIED").alias("_certified_f"),
    )
    bad = out.filter(
        pl.col("_requested_f").is_null()
        | (pl.col("_requested_f") < 1)
        | (pl.col("_requested_f") % 1 != 0)
        | (
            pl.col("_certified_f").is_null()
            & pl.col("TOTAL_WORKERS_H2A_CERTIFIED").is_not_null()
        )
        | (pl.col("_certified_f") < 0)
        | (pl.col("_certified_f") % 1 != 0)
    )
    if bad.height:
        raise ValueError(
            "Georgia rows with an unparseable, fractional, negative or missing "
            "worker count: "
            f"{bad.select('year', 'CASE_NUMBER', *POSITION_COLUMNS).to_dicts()}"
        )
    return out.with_columns(
        pl.col("_requested_f").cast(pl.Int64).alias("_requested"),
        pl.col("_certified_f").fill_null(0).cast(pl.Int64).alias("_certified"),
    ).drop("_requested_f", "_certified_f")


def parse_workers_needed(apps: pl.DataFrame, facts: dict) -> pl.DataFrame:
    """TOTAL_WORKERS_NEEDED -> `_needed` (Int64; NULL where blank).

    A present value must be an integer >= 1. The blank rows must be exactly the
    FY2020 applications whose labor-contractor flag is also blank (the older
    form; pinned per year), so a new blank anywhere stops the run. Records the
    applications that request more H-2A workers than their total needed.
    """
    raw = pl.col("TOTAL_WORKERS_NEEDED")
    out = apps.with_columns(parse_number_expr(raw).alias("_needed_f"))
    bad = out.filter(
        (pl.col("_needed_f").is_null() & raw.is_not_null())
        | (pl.col("_needed_f") < 1)
        | (pl.col("_needed_f") % 1 != 0)
    )
    if bad.height:
        raise ValueError(
            "Georgia rows with an unparseable, fractional or non-positive "
            "TOTAL_WORKERS_NEEDED: "
            f"{bad.select('year', 'CASE_NUMBER', 'TOTAL_WORKERS_NEEDED').to_dicts()}"
        )
    blank = out.filter(pl.col("_needed_f").is_null())
    by_year = dict(blank.group_by("year").len().sort("year").iter_rows())
    if by_year != EXPECTED_WORKERS_NEEDED_BLANK:
        raise ValueError(
            f"blank TOTAL_WORKERS_NEEDED by year {by_year}, expected "
            f"{EXPECTED_WORKERS_NEEDED_BLANK}"
        )
    if blank.filter(pl.col("H2A_LABOR_CONTRACTOR").is_not_null()).height:
        raise ValueError(
            "a blank TOTAL_WORKERS_NEEDED on an application with a labor-contractor "
            "flag: the blanks are no longer the older-form FY2020 rows"
        )
    out = out.with_columns(pl.col("_needed_f").cast(pl.Int64).alias("_needed")).drop(
        "_needed_f"
    )
    sums = dict(
        out.filter(pl.col("_needed").is_not_null())
        .group_by("year")
        .agg(pl.col("_needed").sum())
        .iter_rows()
    )
    if sums != EXPECTED_WORKERS_NEEDED:
        raise ValueError(
            f"Georgia TOTAL_WORKERS_NEEDED sums {sums} != {EXPECTED_WORKERS_NEEDED}"
        )
    over = out.filter(pl.col("_requested") > pl.col("_needed"))
    facts["workers_needed"] = {
        "blank_applications": {str(y): n for y, n in by_year.items()},
        "blank_positions_certified": {
            str(y): int(c)
            for y, c in blank.group_by("year")
            .agg(pl.col("_certified").sum())
            .iter_rows()
        },
        "requested_exceeds_needed": [
            {
                "fiscal_year": r["year"],
                "case_number": r["CASE_NUMBER"],
                "requested": r["_requested"],
                "needed": r["_needed"],
                "certified": r["_certified"],
            }
            for r in over.sort("year", "CASE_NUMBER").iter_rows(named=True)
        ],
    }
    return out


def assert_file_profile(apps: pl.DataFrame) -> None:
    """Georgia rows / Σ certified / Σ requested per year equal the pins."""
    got = apps.group_by("year").agg(
        pl.len().alias("rows"),
        pl.col("_certified").sum().alias("certified"),
        pl.col("_requested").sum().alias("requested"),
    )
    observed = {y: (r, c, q) for y, r, c, q in got.iter_rows()}
    expected = {y: p[2:] for y, p in EXPECTED_FILE_PROFILE.items()}
    if observed != expected:
        raise ValueError(
            f"Georgia profile mismatch: observed {observed}, expected {expected}"
        )
    for year, (_, certified, _) in observed.items():
        if certified != DOL_SELECTED_STATISTICS_GA_CERTIFIED[year]:
            raise ValueError(
                f"FY{year}: Georgia positions certified {certified:,} != DOL "
                f"selected statistics {DOL_SELECTED_STATISTICS_GA_CERTIFIED[year]:,}"
            )
    logger.info(f"Georgia profile matches the pins and DOL's PDFs: {observed}")


def map_case_status(apps: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """CASE_STATUS -> case_status (strict; prefix + whitespace stripped)."""
    key = (
        pl.col("CASE_STATUS")
        .str.strip_chars()
        .str.strip_prefix(CASE_STATUS_PREFIX)
        .str.strip_chars()
    )
    out = apps.with_columns(key.replace_strict(CASE_STATUS_MAP).alias("case_status"))
    effective = dict(out.select("CASE_STATUS", "case_status").unique().iter_rows())
    manifest.record_categorical(
        "case_status", effective, out["CASE_STATUS"], out["case_status"]
    )
    return out


def map_soc_occupation(
    apps: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """SOC_CODE -> 7-character SOC -> soc_occupation (named top 5 or `other`)."""
    out = apps.with_columns(normalize_soc_code_expr("SOC_CODE").alias("_soc"))
    bad = out.filter(pl.col("_soc").is_null())
    if bad.height:
        raise ValueError(
            f"Georgia SOC_CODE values that do not normalize: "
            f"{bad['SOC_CODE'].unique().to_list()}"
        )
    out = out.with_columns(
        pl.col("_soc")
        .replace_strict(SOC_OCCUPATION_CODES, default=OTHER)
        .alias("soc_occupation")
    )
    effective = dict(out.select("SOC_CODE", "soc_occupation").unique().iter_rows())
    manifest.record_categorical(
        "soc_occupation", effective, out["SOC_CODE"], out["soc_occupation"]
    )
    # The full Georgia SOC distribution, so the `other` bucket is auditable.
    dist = (
        out.group_by("_soc")
        .agg(
            pl.len().alias("applications"),
            pl.col("_certified").sum().alias("positions_certified"),
        )
        .sort("positions_certified", "_soc", descending=[True, False])
    )
    facts["soc_distribution"] = [
        {
            "soc": s,
            "soc_occupation": SOC_OCCUPATION_CODES.get(s, OTHER),
            "applications": a,
            "positions_certified": c,
        }
        for s, a, c in dist.iter_rows()
    ]
    return out.drop("_soc")


def map_labor_contractor(
    apps: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """H2A_LABOR_CONTRACTOR Y/N -> yes/no; blank -> unknown (strict otherwise)."""
    raw = pl.col("H2A_LABOR_CONTRACTOR")
    out = apps.with_columns(
        pl.when(raw.is_null())
        .then(pl.lit(UNKNOWN))
        .otherwise(
            raw.str.strip_chars()
            .str.to_uppercase()
            .replace_strict(LABOR_CONTRACTOR_MAP)
        )
        .alias("labor_contractor")
    )
    blanks = dict(
        out.filter(raw.is_null()).group_by("year").len().sort("year").iter_rows()
    )
    if blanks != EXPECTED_LABOR_CONTRACTOR_BLANK:
        raise ValueError(
            f"blank H2A_LABOR_CONTRACTOR by year {blanks}, expected "
            f"{EXPECTED_LABOR_CONTRACTOR_BLANK}"
        )
    # The blank is spelled BLANK_TOKEN on the manifest so its recode is visible.
    pairs = out.select(raw.fill_null(BLANK_TOKEN).alias("_raw"), "labor_contractor")
    manifest.record_categorical(
        "labor_contractor",
        dict(pairs.unique().iter_rows()),
        pairs["_raw"],
        pairs["labor_contractor"],
    )
    return out


def _assert_zip_recovery(
    blank: pl.DataFrame,
    by_address: pl.DataFrame,
    recovered: pl.DataFrame,
    unplaced: pl.DataFrame,
) -> None:
    """Blank / address-placed / ZIP-recovered / unplaced rows equal the pins."""
    counts = {
        name: dict(frame.group_by("year").len().iter_rows())
        for name, frame in (
            ("b", blank),
            ("a", by_address),
            ("r", recovered),
            ("u", unplaced),
        )
    }
    for year in sorted(EXPECTED_FILE_PROFILE):
        got = tuple(counts[k].get(year, 0) for k in ("b", "a", "r", "u"))
        expected = EXPECTED_ZIP_RECOVERY.get(year, (0, 0, 0, 0))
        if got != expected:
            raise ValueError(
                f"FY{year}: blank/address/ZIP-recovered/unplaced county rows "
                f"{got}, expected {expected}"
            )


def _zip_recovery_facts(
    blank: pl.DataFrame, by_address: pl.DataFrame, recovered: pl.DataFrame
) -> dict:
    """Per year: the blank-county rows, and what the address and ZIP did."""
    b = blank.group_by("year").agg(
        pl.len().alias("blank_county_rows"),
        pl.col("_certified").sum().alias("blank_county_positions_certified"),
        pl.col("_decision_date").min().alias("first"),
        pl.col("_decision_date").max().alias("last"),
    )
    a = by_address.group_by("year").agg(
        pl.len().alias("address_rows"),
        pl.col("_certified").sum().alias("address_positions_certified"),
    )
    r = recovered.group_by("year").agg(
        pl.len().alias("recovered_rows"),
        pl.col("_certified").sum().alias("recovered_positions_certified"),
        (pl.col("_zip_county_share") < 1).sum().alias("recovered_in_straddling_zips"),
        pl.col("_zip_county_share").min().alias("share"),
    )
    out = {}
    joined = b.join(a, on="year", how="left").join(r, on="year", how="left")
    for row in joined.sort("year").iter_rows(named=True):
        out[str(row["year"])] = {
            "blank_county_rows": row["blank_county_rows"],
            "blank_county_positions_certified": row["blank_county_positions_certified"],
            "blank_county_first_decision": _iso(row["first"]),
            "blank_county_last_decision": _iso(row["last"]),
            "placed_by_address_rows": row["address_rows"] or 0,
            "placed_by_address_positions_certified": (
                row["address_positions_certified"] or 0
            ),
            "recovered_rows": row["recovered_rows"] or 0,
            "recovered_positions_certified": row["recovered_positions_certified"] or 0,
            "recovered_in_straddling_zips": row["recovered_in_straddling_zips"] or 0,
            "min_dominant_county_share": _round(row["share"]),
        }
    return out


def place_by_address(
    placed: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Use the first worksite's street-address county where it is certain.

    ``place_by_certain_address`` (see ``_oflc_shared``) looks each Georgia
    worksite address up in the topic's Census Geocoder bronze file. Where the
    geocoder matched it in the same ZIP with the same house number and street,
    the matched block's county fills a blank DOL county, and replaces a
    different DOL county only when a second sign agrees (DOL's county holds
    under 5% of the ZIP's residents, or the point lies at least 500 m from
    DOL's county); otherwise DOL's county is kept and counted as disputed.
    Counts are pinned; every replaced county is on the manifest, with where
    the ZIP rule would have agreed. Adds ``_address_settled`` for
    ``override_counties``.
    """
    geocodes = load_worksite_geocodes(BRONZE_DIR)
    out = place_by_certain_address(
        placed,
        geocodes,
        street_col=WORKSITE_STREET_COL,
        county_distances=lambda pairs: geocode_county_distances(
            geocodes, pairs, BRONZE_DIR / COUNTY_BOUNDARIES_FILENAME
        ),
    )
    got = address_placement_counts(out)
    if got != EXPECTED_ADDRESS_PLACEMENT:
        raise ValueError(
            "address placement (overridden, placed, confirmed, disputed, "
            f"uncertain) per "
            f"year {got} != pinned {EXPECTED_ADDRESS_PLACEMENT}"
        )
    record = address_placement_facts(out, EXPECTED_FILE_PROFILE)
    record["zip_rule_agreement"] = zip_rule_address_agreement(out)
    for year, tally in record["by_year"].items():
        if tally["overridden"]:
            manifest.record_reclassified(
                int(year),
                tally["overridden"],
                "county_fips from the worksite street address (a certain Census "
                "Geocoder match: same ZIP, house number and street) where it "
                "differs from DOL's WORKSITE_COUNTY",
            )
        if tally["placed"]:
            manifest.record_reclassified(
                int(year),
                tally["placed"],
                "county_fips from the worksite street address (a certain Census "
                "Geocoder match) where DOL left WORKSITE_COUNTY blank",
            )
    facts["address_placement"] = record
    t = record["totals"]
    logger.info(
        f"Address placement: {t['certain']:,} of {t['rows']:,} applications "
        f"certain; {t['overridden']} moved ({t['overridden_positions_certified']:,} "
        f"positions), {t['placed']} placed, {t['confirmed']:,} confirmed, "
        f"{t['disputed']} disputed (DOL's county kept)"
    )
    return out.with_columns(address_settled_expr().alias("_address_settled")).drop(
        "address_status",
        "address_reason",
        "address_stated_fips",
        "address_geocode_fips",
        "address_stated_zip_share",
        "address_dol_county_distance_m",
        "address_corroboration",
    )


def override_counties(
    placed: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Replace an impossible DOL county only where the answer is certain.

    Runs only on applications the street address did not settle
    (``place_by_address``). ``override_certain_county_conflicts`` (see
    ``_oflc_shared``) moves an application to its ZIP's county only when the
    stated county has no 2020 population in the ZIP, >= 99% of the ZIP lives
    in that county, and the city confirms the ZIP; an impossible county that
    fails the other tests is kept and listed as a known conflict. NULL
    counties are untouched (the ZIP fallback runs after this). Counts are
    pinned; every row is on the manifest.
    """
    out = override_certain_county_conflicts(placed, exempt_col="_address_settled")
    got = county_override_counts(out)
    if got != EXPECTED_COUNTY_OVERRIDES:
        raise ValueError(
            f"county overrides / known conflicts per year {got} != pinned "
            f"{EXPECTED_COUNTY_OVERRIDES}"
        )
    record = county_override_facts(out, EXPECTED_FILE_PROFILE)
    for year, tally in record["by_year"].items():
        manifest.record_reclassified(
            int(year),
            tally["overrides"],
            "county_fips overridden: DOL's WORKSITE_COUNTY has no 2020 population "
            "in the worksite ZIP, >= 99% of the ZIP lives in one other county, "
            "and the worksite city confirms the ZIP (certain-only override)",
        )
    facts["county_overrides"] = record
    t = record["totals"]
    logger.info(
        f"County overrides: {t['overrides']} applications "
        f"({t['override_positions_certified']:,} positions) moved; "
        f"{t['known_conflicts']} known conflicts kept as stated"
    )
    return out.drop(
        "_address_settled",
        "county_override_status",
        "county_override_reason",
        "county_override_stated_fips",
        "county_override_zip_county_fips",
        "county_override_zip_share",
    )


def place_counties(
    apps: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """WORKSITE_COUNTY -> county_fips; blank county -> the ZIP's dominant county.

    ``add_georgia_county_fips`` raises on any unresolved non-null name; an
    impossible named county is then corrected only where certain
    (``override_counties``). A blank
    county is filled from ``WORKSITE_POSTAL_CODE`` (population-dominant county
    of the ZIP); a ZIP absent from the crosswalk leaves the row NULL-county, so
    it counts at state grain only (never hand-mapped). Recovered rows are
    recorded as reclassifications; the per-year counts are pinned.
    """
    out = add_georgia_county_fips(apps, "WORKSITE_COUNTY").with_columns(
        pl.col("county_fips").is_null().alias("_dol_blank")
    )
    blank = out.filter(pl.col("_dol_blank"))
    out = override_counties(place_by_address(out, manifest, facts), manifest, facts)
    out = recover_county_from_zip(
        out, "WORKSITE_POSTAL_CODE", share_col="_zip_county_share"
    )
    by_address = out.filter(
        pl.col("_dol_blank")
        & ~pl.col("county_from_zip")
        & pl.col("county_fips").is_not_null()
    )
    recovered = out.filter(pl.col("county_from_zip"))
    unplaced = out.filter(pl.col("county_fips").is_null())
    _assert_zip_recovery(blank, by_address, recovered, unplaced)
    for year, n in recovered.group_by("year").len().sort("year").iter_rows():
        manifest.record_reclassified(
            int(year),
            int(n),
            "county_fips recovered from WORKSITE_POSTAL_CODE (the ZIP's "
            "population-dominant county, 2020 Census crosswalk) where DOL left "
            "WORKSITE_COUNTY blank",
        )
    facts["zip_recovery"] = _zip_recovery_facts(blank, by_address, recovered)
    facts["unplaced"] = [
        {
            "fiscal_year": r["year"],
            "case_number": r["CASE_NUMBER"],
            "worksite_city": r["WORKSITE_CITY"],
            "worksite_postal_code": r["WORKSITE_POSTAL_CODE"],
            "decision_date": r["_decision_date"].isoformat(),
            "positions_certified": r["_certified"],
            "positions_requested": r["_requested"],
            "handling": "ZIP not in the ZCTA crosswalk; not hand-mapped - counts "
            "at state grain only",
        }
        for r in unplaced.sort("year", "CASE_NUMBER").iter_rows(named=True)
    ]
    facts["zip_county_agreement"] = zip_county_agreement(out)
    logger.info(
        f"County placement: {blank.height} blank, {by_address.height} placed by "
        f"address, {recovered.height} recovered from ZIP, {unplaced.height} "
        f"unplaced ({facts['unplaced']})"
    )
    return out.drop("county_from_zip", "_zip_county_share", "_dol_blank")


def zip_county_agreement(placed: pl.DataFrame) -> dict:
    """How often the ZIP's dominant county matches DOL's own worksite county.

    Measured on the Georgia applications where DOL names a county (never on
    the recovered rows), as corrected by ``override_counties`` - the served
    county, the best available truth: the disagreement rate is the expected
    misassignment rate of a ZIP-recovered county.
    """
    named = placed.filter(pl.col("county_fips").is_not_null() & ~pl.col("_dol_blank"))
    joined = named.with_columns(
        normalize_zip5_expr("WORKSITE_POSTAL_CODE").alias("_zip5")
    ).join(load_zip_county_lookup(), left_on="_zip5", right_on="zip", how="left")
    matched = joined.filter(pl.col("zip_county_fips").is_not_null())
    agree = matched.filter(pl.col("zip_county_fips") == pl.col("county_fips")).height
    disagree = matched.height - agree
    return {
        "georgia_applications_with_dol_county": named.height,
        "zip_dominant_county_agrees": agree,
        "zip_dominant_county_disagrees": disagree,
        "zip_not_in_crosswalk": named.height - matched.height,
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


def note_row_facts(apps: pl.DataFrame, facts: dict) -> None:
    """Certified-over-requested rows and blank-certified counts, for the review."""
    over = apps.filter(pl.col("_certified") > pl.col("_requested"))
    facts["certified_exceeds_requested"] = [
        {
            "fiscal_year": r["year"],
            "case_number": r["CASE_NUMBER"],
            "case_status": r["case_status"],
            "requested": r["_requested"],
            "certified": r["_certified"],
            "county_fips": r["county_fips"],
        }
        for r in over.sort("year", "CASE_NUMBER").iter_rows(named=True)
    ]
    blank = (
        apps.filter(pl.col("TOTAL_WORKERS_H2A_CERTIFIED").is_null())
        .group_by("year", "case_status")
        .len()
        .sort("year", "case_status")
    )
    facts["certified_blank_counted_zero"] = [
        {"fiscal_year": y, "case_status": s, "applications": n}
        for y, s, n in blank.iter_rows()
    ]
    non_cert = apps.filter(
        pl.col("case_status").is_in(["withdrawn", "denied"])
        & (pl.col("_certified") > 0)
    )
    facts["withdrawn_or_denied_with_certified_positions"] = [
        {
            "fiscal_year": r["year"],
            "case_number": r["CASE_NUMBER"],
            "case_status": r["case_status"],
            "certified": r["_certified"],
        }
        for r in non_cert.iter_rows(named=True)
    ]


# =============================================================================
# 6. Gold grains
# =============================================================================


def _zero_needed_on_empty_cells(filled: pl.DataFrame) -> pl.DataFrame:
    """num_workers_needed: 0 on a cell with no applications, else as aggregated.

    ``fill_grid`` zero-fills only the count metrics, so the NULL an aggregate
    carries (a blank in the cell) survives; an empty cell is a real 0.
    """
    return filled.with_columns(
        pl.when(pl.col("num_applications") == 0)
        .then(pl.lit(0, dtype=pl.Int64))
        .otherwise(pl.col(NEEDED))
        .alias(NEEDED)
    )


def build_state_rows(apps: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x case_status x soc_occupation x labor_contractor (+ `all`), zero-filled."""
    cube = cube_aggregate(apps, ["year"], CATEGORICALS, COUNT_AGGS)
    grid = complete_grid(years, CATEGORICAL_VALUES)
    filled = _zero_needed_on_empty_cells(
        fill_grid(grid, cube, STATE_KEYS, zero_cols=COUNT_METRICS)
    )
    logger.info(f"State grain: {filled.height} grid rows from {cube.height} cube cells")
    return filled.with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def build_county_rows(apps: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x county_fips on the complete 159-county grid, categoricals `all`."""
    placed = apps.filter(pl.col("county_fips").is_not_null())
    agg = (
        placed.group_by("year", "county_fips")
        .agg(COUNT_AGGS)
        .with_columns([pl.lit(ALL).alias(c) for c in CATEGORICALS])
    )
    grid = complete_grid(
        years,
        {c: [ALL] for c in CATEGORICALS},
        county_fips=georgia_county_fips(),
    )
    filled = _zero_needed_on_empty_cells(
        fill_grid(grid, agg, NATURAL_KEYS, zero_cols=COUNT_METRICS)
    )
    logger.info(
        f"County grain: {filled.height:,} grid rows ({agg.height} populated "
        "county-years)"
    )
    return filled.with_columns(pl.lit("county").alias("detail_level"))


def unplaced_gaps(apps: pl.DataFrame) -> dict[int, tuple[int, int, int]]:
    """Per year: (certified, requested, applications) with no county (state only)."""
    gaps = {y: (0, 0, 0) for y in EXPECTED_FILE_PROFILE}
    rows = (
        apps.filter(pl.col("county_fips").is_null())
        .group_by("year")
        .agg(
            pl.col("_certified").sum(),
            pl.col("_requested").sum(),
            pl.len(),
        )
    )
    for year, cert, req, n in rows.iter_rows():
        gaps[int(year)] = (int(cert), int(req), int(n))
    return gaps


def workers_needed_reconciliation(
    apps: pl.DataFrame,
) -> dict[int, tuple[int | None, int]]:
    """Per year: (workers needed with no county, county rows it is NULL in).

    The first is Σ ``_needed`` over the applications no county could be
    assigned to (state grain only; None if one of them left it blank). The
    second is the number of counties holding an application that left it
    blank - their county rows are NULL, like the state total.
    """
    out: dict[int, tuple[int | None, int]] = {}
    for year in sorted(EXPECTED_FILE_PROFILE):
        rows = apps.filter(pl.col("year") == year)
        unplaced = rows.filter(pl.col("county_fips").is_null())["_needed"]
        gap = None if unplaced.null_count() else int(unplaced.sum() or 0)
        null_counties = rows.filter(
            pl.col("county_fips").is_not_null() & pl.col("_needed").is_null()
        )["county_fips"].n_unique()
        out[year] = (gap, null_counties)
    return out


def assert_gold_totals(
    gold: pl.DataFrame,
    gaps: dict,
    needed_gaps: dict[int, tuple[int | None, int]],
) -> None:
    """Hard-fail unless state totals match DOL's PDFs and counties reconcile.

    ``num_workers_needed`` reconciles like the counts wherever the state total
    is published; its NULL county rows must be exactly the counties holding an
    application that left it blank.
    """
    totals = (
        gold.filter(pl.all_horizontal([pl.col(c) == ALL for c in CATEGORICALS]))
        .group_by("year")
        .agg(
            [
                pl.col(m).filter(pl.col("county_fips").is_null()).sum().alias(f"s_{m}")
                for m in COUNT_METRICS
            ]
            + [
                pl.col(m)
                .filter(pl.col("county_fips").is_not_null())
                .sum()
                .alias(f"c_{m}")
                for m in COUNT_METRICS
            ]
            + [
                pl.col(NEEDED).filter(pl.col("county_fips").is_null()).first(),
                pl.col(NEEDED)
                .filter(pl.col("county_fips").is_not_null())
                .sum()
                .alias("c_needed"),
                pl.col(NEEDED)
                .filter(pl.col("county_fips").is_not_null())
                .null_count()
                .alias("c_needed_null"),
            ]
        )
    )
    if sorted(totals["year"].to_list()) != sorted(EXPECTED_FILE_PROFILE):
        raise ValueError(f"gold years {sorted(totals['year'].to_list())} incomplete")
    for row in totals.iter_rows(named=True):
        year = row["year"]
        if (
            row["s_num_positions_certified"]
            != DOL_SELECTED_STATISTICS_GA_CERTIFIED[year]
        ):
            raise ValueError(
                f"FY{year}: gold state positions certified "
                f"{row['s_num_positions_certified']:,} != DOL "
                f"{DOL_SELECTED_STATISTICS_GA_CERTIFIED[year]:,}"
            )
        got = tuple(row[f"s_{m}"] - row[f"c_{m}"] for m in COUNT_METRICS)
        if got != gaps[year]:
            raise ValueError(
                f"FY{year}: state minus county totals {got} != unplaced {gaps[year]}"
            )
        expected_needed = (
            None
            if EXPECTED_WORKERS_NEEDED_BLANK.get(year)
            else EXPECTED_WORKERS_NEEDED[year]
        )
        if row[NEEDED] != expected_needed:
            raise ValueError(
                f"FY{year}: Georgia num_workers_needed {row[NEEDED]} != "
                f"{expected_needed}"
            )
        needed_gap, null_cells = needed_gaps[year]
        if row["c_needed_null"] != null_cells:
            raise ValueError(
                f"FY{year}: {row['c_needed_null']} NULL county num_workers_needed "
                f"cells, expected {null_cells}"
            )
        if row[NEEDED] is not None and (
            needed_gap is None or row[NEEDED] - row["c_needed"] != needed_gap
        ):
            raise ValueError(
                f"FY{year}: state minus county num_workers_needed "
                f"{row[NEEDED] - row['c_needed']} != unplaced {needed_gap}"
            )
        if row[NEEDED] is None and null_cells == 0 and needed_gap is not None:
            raise ValueError(
                f"FY{year}: NULL state num_workers_needed with no NULL county "
                "cell and no blank on an unplaced application"
            )


# =============================================================================
# 7. Contract prose and quality checks
# =============================================================================


def _values_sql(rows: dict[int, tuple]) -> str:
    return ", ".join(
        f"({y}, {', '.join(str(v) for v in vals)})" for y, vals in sorted(rows.items())
    )


def _partition_check(axis: str) -> dict:
    """At state grain, `axis` = 'all' equals the sum of its parts (all metrics)."""
    others = [c for c in CATEGORICALS if c != axis]
    n_parts = len(CATEGORICAL_VALUES[axis]) - 1
    totals = ", ".join(
        f"MAX(CASE WHEN {axis} = '{ALL}' THEN {m} END) AS t_{m}, "
        f"SUM(CASE WHEN {axis} <> '{ALL}' THEN {m} END) AS p_{m}"
        for m in COUNT_METRICS
    )
    mismatch = " OR ".join(
        f"t_{m} IS NULL OR p_{m} IS NULL OR t_{m} <> p_{m}" for m in COUNT_METRICS
    )
    return {
        "name": f"{axis}_parts_sum_to_all",
        "description": (
            f"State rows: for every year and every ({', '.join(others)}) cell, the "
            f"{axis} = 'all' row equals the sum of its {n_parts} parts exactly, for "
            "the three count metrics (each application has exactly one value; "
            "num_workers_needed has its own check). "
            "Conditional-aggregation pivot, one scan."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, {', '.join(others)}, {totals}, "
            f"COUNT(CASE WHEN {axis} <> '{ALL}' THEN 1 END) AS n_parts "
            "FROM {object} WHERE county_fips IS NULL "
            f"GROUP BY year, {', '.join(others)}) "
            f"WHERE n_parts <> {n_parts} OR {mismatch}"
        ),
        "mustBe": 0,
    }


# The Georgia-total cell: every categorical at its `all` total.
ALL_CELLS_SQL = " AND ".join(f"{c} = '{ALL}'" for c in CATEGORICALS)


def _total_checks(gaps: dict[int, tuple[int, int, int]]) -> list[dict]:
    """State totals pinned to DOL's PDFs; counties reconcile to the state row."""
    all_cells = ALL_CELLS_SQL
    pdf_values = _values_sql(
        {y: (v,) for y, v in DOL_SELECTED_STATISTICS_GA_CERTIFIED.items()}
    )
    gap_values = _values_sql(gaps)
    unplaced_prose = "; ".join(
        f"FY{y}: {c:,} certified, {r:,} requested, {a} application(s)"
        for y, (c, r, a) in sorted(gaps.items())
        if c or r or a
    )
    pdf_prose = "; ".join(
        f"FY{y} {v:,}" for y, v in sorted(DOL_SELECTED_STATISTICS_GA_CERTIFIED.items())
    )
    return [
        {
            "name": "state_positions_certified_match_dol_selected_statistics",
            "description": (
                "The Georgia total (state row, every categorical 'all') of "
                "num_positions_certified equals the positions certified DOL OFLC "
                "publishes for Georgia in each fiscal year's H-2A Selected "
                "Statistics ('Top 10 States of Employment'), exactly, with no "
                f"other year: {pdf_prose}."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.v IS NULL "
                f"AS missing, g.v <> e.v AS differs FROM (VALUES {pdf_values}) AS "
                "e(year, v) FULL OUTER JOIN (SELECT year, num_positions_certified "
                "AS v FROM {object} WHERE county_fips IS NULL AND "
                f"{all_cells}) AS g ON e.year = g.year) "
                "WHERE extra OR missing OR differs"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_rows_reconcile_to_state_rows",
            "description": (
                "Per year and metric, the state total minus the sum of the 159 "
                "county rows equals the applications no county could be assigned "
                f"to (state grain only) - {unplaced_prose or 'none'} - and 0 in "
                "every other year. Each "
                "application is placed once, at its first worksite."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT g.year, "
                + ", ".join(
                    f"MAX(CASE WHEN g.county_fips IS NULL THEN g.{m} END) - "
                    f"SUM(CASE WHEN g.county_fips IS NOT NULL THEN g.{m} END) AS d_{m}"
                    for m in COUNT_METRICS
                )
                + " FROM {object} g WHERE "
                + " AND ".join(f"g.{c} = '{ALL}'" for c in CATEGORICALS)
                + f" GROUP BY g.year) AS t JOIN (VALUES {gap_values}) AS "
                "e(year, c, r, a) ON t.year = e.year WHERE "
                "d_num_positions_certified <> e.c OR d_num_positions_requested "
                "<> e.r OR d_num_applications <> e.a OR d_num_positions_certified "
                "IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_total_certified_within_requested",
            "description": (
                "Georgia's total positions certified never exceeds its total "
                "positions requested in a year. Asserted on the state total only: "
                "a few applications certify more than they requested (amendments), "
                "so a smaller cell can exceed."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
                f"{all_cells} AND num_positions_certified > num_positions_requested"
            ),
            "mustBe": 0,
        },
    ]


def _structure_checks() -> list[dict]:
    """Complete grids, pinned county categoricals, contiguous years, no NULLs."""
    all_cells = ALL_CELLS_SQL
    return [
        {
            "name": "grids_complete_every_year",
            "description": (
                f"Structural: every year carries {STATE_CELLS_PER_YEAR} state rows "
                "(the full case_status x soc_occupation x labor_contractor cross "
                f"product) and {N_COUNTIES} county rows, one per Georgia county; a "
                "missing row would read as 'not reported', not zero."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                "COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS s, "
                "COUNT(county_fips) AS c, COUNT(DISTINCT county_fips) AS dc "
                "FROM {object} GROUP BY year) "
                f"WHERE s <> {STATE_CELLS_PER_YEAR} OR c <> {N_COUNTIES} "
                f"OR dc <> {N_COUNTIES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_rows_categoricals_all",
            "description": (
                "County rows are annual totals: case_status, soc_occupation and "
                "labor_contractor are all 'all' on every county row."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND "
                f"NOT ({all_cells})"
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
                "No suppression and no missing cells: the three count metrics are "
                "published on every row, and an empty cell is a real zero "
                "(num_workers_needed has its own NULL rule)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                + " OR ".join(f"{m} IS NULL" for m in COUNT_METRICS)
            ),
            "mustBe": 0,
        },
    ]


def _value_checks() -> list[dict]:
    """Row-level facts that survive aggregation into every cell."""
    return [
        {
            "name": "requested_at_least_applications",
            "description": (
                "Every application requests at least one H-2A worker, so "
                "num_positions_requested >= num_applications in every cell, and a "
                "cell with no applications has no positions requested or certified."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_positions_requested < "
                "num_applications OR (num_applications = 0 AND "
                "(num_positions_requested <> 0 OR num_positions_certified <> 0))"
            ),
            "mustBe": 0,
        },
        {
            "name": "denied_certify_no_positions",
            "description": (
                "A denied application certifies no positions (DOL leaves the "
                "certified count blank, counted 0)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE case_status = 'denied' AND "
                "num_positions_certified <> 0"
            ),
            "mustBe": 0,
        },
    ]


def _needed_partition_check(axis: str) -> dict:
    """num_workers_needed: the `all` total is NULL iff a part is, else the sum."""
    others = [c for c in CATEGORICALS if c != axis]
    return {
        "name": f"{axis}_parts_sum_to_all_workers_needed",
        "description": (
            f"State rows: for every year and every ({', '.join(others)}) cell, the "
            f"{axis} = 'all' row's num_workers_needed is NULL exactly when one of "
            "its parts is NULL (an application in it left the field blank), and "
            "otherwise equals the sum of the parts."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, {', '.join(others)}, "
            f"MAX(CASE WHEN {axis} = '{ALL}' THEN {NEEDED} END) AS t, "
            f"COUNT(CASE WHEN {axis} = '{ALL}' AND {NEEDED} IS NULL THEN 1 END) "
            "AS t_null, "
            f"SUM(CASE WHEN {axis} <> '{ALL}' THEN {NEEDED} END) AS p, "
            f"COUNT(CASE WHEN {axis} <> '{ALL}' AND {NEEDED} IS NULL THEN 1 END) "
            "AS p_null FROM {object} WHERE county_fips IS NULL "
            f"GROUP BY year, {', '.join(others)}) "
            "WHERE (t_null > 0) <> (p_null > 0) OR (t_null = 0 AND t <> p)"
        ),
        "mustBe": 0,
    }


def _needed_reconciliation_check(
    needed_gaps: dict[int, tuple[int | None, int]],
) -> dict:
    """num_workers_needed: county rows reconcile to the state row (NULL-aware)."""
    values = ", ".join(
        f"({y}, {'NULL' if d is None else d}, {n})"
        for y, (d, n) in sorted(needed_gaps.items())
    )
    gap_prose = "; ".join(
        f"FY{y} {d:,}" for y, (d, _) in sorted(needed_gaps.items()) if d
    )
    null_prose = "; ".join(
        f"FY{y} {n}" for y, (_, n) in sorted(needed_gaps.items()) if n
    )
    return {
        "name": "county_rows_reconcile_to_state_rows_workers_needed",
        "description": (
            "Per year, wherever Georgia's num_workers_needed total (state row, "
            "every categorical 'all') is published, it minus the sum of the 159 "
            "county rows equals the workers needed on the applications no county "
            f"could be assigned to ({gap_prose or 'none'}; 0 in every other "
            "year). County rows are NULL in exactly the counties that hold an "
            "application that left it blank "
            f"({null_prose or 'none'}; 0 in every other year), and a NULL state "
            "total is matched by such a NULL county row or a blank on an "
            "unplaced application."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT g.year, "
            f"MAX(CASE WHEN g.county_fips IS NULL THEN g.{NEEDED} END) AS s, "
            f"SUM(CASE WHEN g.county_fips IS NOT NULL THEN g.{NEEDED} END) AS c, "
            "COUNT(CASE WHEN g.county_fips IS NOT NULL AND "
            f"g.{NEEDED} IS NULL THEN 1 END) AS c_null FROM {{object}} g WHERE "
            + " AND ".join(f"g.{c} = '{ALL}'" for c in CATEGORICALS)
            + f" GROUP BY g.year) AS t FULL OUTER JOIN (VALUES {values}) AS "
            "e(year, d, n) ON t.year = e.year WHERE t.year IS NULL OR e.year IS "
            "NULL OR t.c_null <> e.n OR (t.s IS NOT NULL AND (e.d IS NULL OR "
            "t.s - COALESCE(t.c, 0) <> e.d)) OR (t.s IS NULL AND t.c_null = 0 "
            "AND e.d IS NOT NULL)"
        ),
        "mustBe": 0,
    }


def _needed_checks() -> list[dict]:
    """Where num_workers_needed may be NULL, its Georgia totals, and the hierarchy."""
    blank_years = sorted(EXPECTED_WORKERS_NEEDED_BLANK)
    published = {
        y: (v,)
        for y, v in EXPECTED_WORKERS_NEEDED.items()
        if not EXPECTED_WORKERS_NEEDED_BLANK.get(y)
    }
    in_blank_years = ", ".join(str(y) for y in blank_years) or "NULL"
    return [
        {
            "name": "workers_needed_null_only_in_cells_with_a_blank",
            "description": (
                "num_workers_needed is NULL only in "
                + "/".join(f"FY{y}" for y in blank_years)
                + " cells that hold at least one application (the older-form "
                "applications that left it blank); a cell with no applications "
                "is 0, and every other year is complete."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {NEEDED} IS NULL AND "
                f"(year NOT IN ({in_blank_years}) OR num_applications = 0)"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_workers_needed_match_bronze_sums",
            "description": (
                "The Georgia total (state row, every categorical 'all') of "
                "num_workers_needed equals the sum of TOTAL_WORKERS_NEEDED over "
                "the year's Georgia applications, in every year with no blank: "
                + "; ".join(f"FY{y} {v:,}" for y, (v,) in sorted(published.items()))
                + ". "
                + "; ".join(
                    f"FY{y}'s total is NULL ({n} applications left it blank)"
                    for y, n in EXPECTED_WORKERS_NEEDED_BLANK.items()
                )
                + "."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.v IS NULL "
                f"AS missing, g.v <> e.v AS differs FROM (VALUES "
                f"{_values_sql(published)}) AS e(year, v) FULL OUTER JOIN (SELECT "
                f"year, {NEEDED} AS v FROM {{object}} WHERE county_fips IS NULL AND "
                f"{ALL_CELLS_SQL} AND year NOT IN ({in_blank_years})) AS g ON "
                "e.year = g.year) WHERE extra OR missing OR differs"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_workers_needed_at_least_requested",
            "description": (
                "Georgia's total workers needed (US and H-2A) is never below its "
                "total H-2A positions requested, which it contains. Asserted on the "
                "state total only: a few applications request more H-2A workers "
                "than the total they list as needed (a filing inconsistency, kept "
                "as filed)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
                f"{ALL_CELLS_SQL} AND {NEEDED} < num_positions_requested"
            ),
            "mustBe": 0,
        },
    ]


def build_quality_checks(
    gaps: dict[int, tuple[int, int, int]],
    needed_gaps: dict[int, tuple[int | None, int]],
) -> list[dict]:
    """The §15b invariants (module docstring)."""
    return [
        *_total_checks(gaps),
        *_structure_checks(),
        *[_partition_check(axis) for axis in CATEGORICALS],
        *[_needed_partition_check(axis) for axis in CATEGORICALS],
        *_value_checks(),
        *_needed_checks(),
        _needed_reconciliation_check(needed_gaps),
    ]


def _fmt_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def _coverage_prose(facts: dict) -> str:
    """Fiscal-year basis, the partial last year, and what a position is."""
    partial = facts["partial"]
    wd = facts["withdrawn_or_denied_with_certified_positions"]
    exception = "; ".join(
        f"a FY{w['fiscal_year']} {w['case_status']} application with "
        f"{w['certified']} certified "
        + ("position" if w["certified"] == 1 else "positions")
        for w in wd
    )
    return (
        "Federal fiscal years (October 1 - September 30), not calendar years: "
        "`year` is the fiscal year in which DOL's Office of Foreign Labor "
        "Certification issued its final determination on the application (the "
        "decision date), the basis DOL itself reports on. Georgia's statewide "
        "positions certified match DOL's published H-2A Selected Statistics "
        "('positions certified' by state of employment) exactly in every year, "
        f"FY{min(DOL_SELECTED_STATISTICS_GA_CERTIFIED)}-FY{partial['year']}. "
        f"FY{partial['year']} is PARTIAL: it holds decisions through "
        f"{_fmt_date(partial['window_end'])} only (DOL's cumulative Q"
        f"{partial['quarter']} file) and will be replaced when DOL posts the full "
        "year; do not compare it with complete years. No decision is dated "
        f"before {_fmt_date(partial['first_national'])} nationally or "
        f"{_fmt_date(partial['first_georgia'])} in Georgia, so October 2025 is "
        "all but empty - a gap that falls within the October 1 - November 12, "
        "2025 federal government shutdown. "
        "Positions certified are job slots DOL approved for temporary foreign "
        "agricultural workers, not workers admitted or visas issued: the employer "
        "must still petition USCIS and each worker must obtain a visa, and fewer "
        "may arrive. Each fiscal year counts the determinations issued in it, so "
        "an application re-determined in a later year (for example certified, "
        "then withdrawn) appears in both years, as in DOL's own figures. Withdrawn "
        "and denied applications certify no positions (DOL leaves the count "
        "blank, counted 0 here)"
        + (
            f"; the one exception, {exception}, is kept because DOL's total includes it"
            if wd
            else ""
        )
        + ". "
        f"DOL certified {len(facts['certified_exceeds_requested'])} Georgia "
        "applications for more positions than they requested (likely amended "
        "after filing); they are kept as published, so certified can exceed "
        "requested in a small cell."
    )


def _geography_prose(facts: dict) -> str:
    """First-worksite placement, the ZIP recovery and its risk, the dedup."""
    agree = facts["zip_county_agreement"]
    dups = facts["duplicate_cases"]
    needed_rec = facts["workers_needed_reconciliation"]
    rec_text = " ".join(
        f"In FY{y}, DOL left the worksite county blank on {r['blank_county_rows']} "
        f"Georgia applications ({r['blank_county_positions_certified']:,} positions "
        f"certified), all decided {_fmt_date(r['blank_county_first_decision'])} - "
        f"{_fmt_date(r['blank_county_last_decision'])} (nationally, every blank "
        "worksite county is on a decision dated "
        f"{_fmt_date(facts['national_null_county'][y]['first_decision'])} or "
        "later). "
        f"{r['placed_by_address_rows']} of them "
        f"({r['placed_by_address_positions_certified']:,} positions) are placed "
        "by their street address (above); the other "
        f"{r['recovered_rows']} ({r['recovered_positions_certified']:,} "
        "positions) are placed in the county holding most of the population of "
        "their worksite ZIP code (2020 Census); "
        f"{r['recovered_in_straddling_zips']} of them "
        + (
            "sits in a ZIP code that straddles"
            if r["recovered_in_straddling_zips"] == 1
            else "sit in ZIP codes that straddle"
        )
        + " a county line "
        f"(dominant share as low as {r['min_dominant_county_share']:.0%}), so the "
        "worksite may be in the neighboring county."
        for y, r in facts["zip_recovery"].items()
    )
    unplaced_text = " ".join(
        f"One FY{u['fiscal_year']} application ({u['positions_certified']} positions "
        f"certified, worksite ZIP {u['worksite_postal_code']}, "
        f"{u['worksite_city'].title()}) has a ZIP absent from the crosswalk and no "
        "county: it counts in the state row only, so that year's county rows sum "
        f"to {u['positions_certified']} fewer positions certified (and "
        f"{u['positions_requested']} fewer requested, "
        + _unplaced_needed_prose(needed_rec[str(u["fiscal_year"])])
        + "1 fewer application) than the state row."
        for u in facts["unplaced"]
    )
    null_years = [
        (y, r["county_rows_null"])
        for y, r in sorted(needed_rec.items())
        if r["state_total_null"]
    ]
    needed_exception = "".join(
        f", except num_workers_needed in FY{y}, whose state total is NULL, as "
        f"are the {n} county rows holding one of the applications that left it "
        "blank"
        for y, n in null_years
    )
    n_compared = (
        agree["zip_dominant_county_agrees"] + agree["zip_dominant_county_disagrees"]
    )
    dup_years = "/FY".join(str(y) for y in sorted({d["fiscal_year"] for d in dups}))
    return (
        "Geography is the application's FIRST worksite (its worksite state, "
        "county and ZIP). About half of H-2A job orders list further places of "
        "employment, which may lie in other counties or states; those additional "
        "sites are not used, so each application is counted once, where its "
        "first worksite is, and an application whose first worksite is outside "
        "Georgia is not counted even if it also lists Georgia farms. Employer, "
        "agent and attorney addresses are never used. "
        f"{_override_prose(facts)} "
        f"{rec_text} Where DOL does name the county (as corrected above), the "
        "ZIP's dominant county "
        f"disagrees with it on {agree['zip_dominant_county_disagrees']} of the "
        f"{n_compared:,} Georgia applications whose ZIP is in the crosswalk "
        f"({agree['disagreement_rate']:.1%}; "
        f"{agree['disagreements_in_straddling_zips']} of the disagreements are "
        "in straddling ZIPs), so expect roughly that share of the recovered "
        f"applications to sit in a neighboring county. {unplaced_text} In every "
        f"other year county rows sum exactly to the state row{needed_exception}. "
        f"DOL's FY{dup_years} files repeat {len(dups)} case numbers (none with a "
        "Georgia worksite); the latest determination is kept."
    )


def _unplaced_needed_prose(record: dict) -> str:
    """The unplaced application's share of the workers-needed gap, as a clause."""
    gap = record["unplaced_workers_needed"]
    if gap is None:
        return "workers needed not reported, "
    return f"{gap:,} fewer workers needed, "


def _override_prose(facts: dict) -> str:
    """The certain-only override, its counts, and the Appling known conflicts."""
    record = facts["county_overrides"]
    text = address_placement_prose(facts["address_placement"], "application")
    text += " " + county_override_prose(
        record,
        "application",
        examples="Appling, the first county on DOL's list, on worksites across the "
        "state, such as Moultrie; or a city typed as the county, such as Newton "
        "for Newton in Baker County",
        after_address=True,
    )
    appling = [
        k for k in record["known_conflicts"] if k["stated_county_fips"] == APPLING_FIPS
    ]
    if appling:
        cert = sum(k["positions_certified"] for k in appling)
        text += (
            f" {len(appling)} of them, with {cert:,} positions certified, name "
            "Appling and stay in Appling County's rows."
        )
    return text


def _categorical_prose() -> str:
    """What the three breakdowns mean, and the no-suppression statement."""
    blank = "; ".join(
        f"{n} FY{y}" for y, n in sorted(EXPECTED_LABOR_CONTRACTOR_BLANK.items())
    )
    return (
        "`case_status` is the final determination; certifications marked "
        "'(Expired)' - their validity period had passed when DOL compiled the "
        "file - count as certified or partially certified. `soc_occupation` "
        "names the five occupations (SOC codes) with the most Georgia positions "
        "certified over FY2020-FY2026 and groups every other occupation as "
        "'other'. `labor_contractor` is whether the employer filed as an H-2A "
        f"labor contractor; 'unknown' is the {blank} applications that left the "
        "field blank. County rows are totals only (every categorical 'all'); the "
        "breakdowns are statewide. "
        "No suppression: rows are applications (job orders), not people, so the "
        "domain's county small-cell rule does not apply, small county counts are "
        "published, and every zero is a real zero. Wages, worker housing and "
        "employer identity are not published here."
    )


def _needed_prose(facts: dict) -> str:
    """What num_workers_needed adds, its FY2020 gap, and the inconsistent rows."""
    needed = facts["workers_needed"]
    blanks = "; ".join(
        f"{n} FY{y} applications ({needed['blank_positions_certified'][y]:,} "
        "positions certified)"
        for y, n in needed["blank_applications"].items()
    )
    over = needed["requested_exceeds_needed"]
    return (
        "`num_workers_needed` is the job orders' total full-time workers needed, "
        "US and H-2A together; the H-2A positions requested are part of it and "
        "the remainder are jobs the employer must also offer to US workers. It is "
        f"not reported on {blanks} - the same applications that leave "
        "labor_contractor blank - so any cell that holds one of them is NULL "
        f"(including Georgia's FY{min(int(y) for y in needed['blank_applications'])} "
        "total). "
        f"{len(over)} Georgia applications request more H-2A workers than the "
        "total workers they list as needed; they are kept as filed."
    )


def build_limitations(facts: dict) -> str:
    return " ".join(
        [
            _coverage_prose(facts),
            _geography_prose(facts),
            _categorical_prose(),
            _needed_prose(facts),
        ]
    )


CONTRACT_DESCRIPTION = (
    "Positions certified by the U.S. Department of Labor for H-2A temporary "
    "agricultural workers at Georgia worksites, by federal fiscal year: the job "
    "slots DOL's Office of Foreign Labor Certification (OFLC) approved on each "
    "employer's H-2A application, with the positions requested and the number of "
    "applications decided. Statewide by case outcome, occupation (SOC) and "
    "whether the employer is an H-2A labor contractor, and by the county of the "
    "application's first worksite. From OFLC's H-2A program disclosure data, "
    "FY2020 through the third quarter of FY2026."
)


def build_columns(facts: dict) -> list[dict]:
    """Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level."""
    partial = facts["partial"]
    soc_list = "; ".join(
        f"'{name}' = SOC {code} {SOC_TITLES[code]}"
        for code, name in SOC_OCCUPATION_CODES.items()
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                "Federal fiscal year (October 1 - September 30; FY2025 = October "
                "1, 2024 - September 30, 2025) of DOL's final determination on the "
                "application (its decision date), NOT the calendar year. "
                f"FY{min(EXPECTED_FILE_PROFILE)}-FY{partial['year']}. "
                f"FY{partial['year']} is partial: decisions through "
                f"{_fmt_date(partial['window_end'])} only, with no Georgia decision "
                f"before {_fmt_date(partial['first_georgia'])} (the October 1 - "
                "November 12, 2025 federal shutdown); it will be replaced by the "
                "full-year file."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13071",
            "description": (
                "5-digit FIPS of the county of the application's first worksite. "
                "NULL on statewide rows. "
                + address_column_prose(facts["address_placement"])
                + " "
                + county_override_column_prose(facts["county_overrides"])
                + " FY2025 applications decided in the last "
                "quarter carry a county from their street address or, failing "
                "that, recovered from the worksite ZIP code; "
                "applications with no placeable county count in statewide rows "
                "only."
            ),
        },
        {
            "name": "case_status",
            "type": "string",
            "nullable": False,
            "validValues": CASE_STATUS_VALUES,
            "example": ALL,
            "label": "Case Status",
            "short_description": (
                "DOL's decision: certified, partially certified, withdrawn, denied, "
                "or all."
            ),
            "description": (
                "OFLC's final determination on the application: 'certified' "
                "(certified in full), 'partially_certified' (certified only in "
                "part: almost always fewer positions than requested; on a few "
                "applications every requested position is certified, and the "
                "disclosure data do not say what part was not certified), "
                "'withdrawn' (by the employer), 'denied'; 'all' = "
                "every application. "
                "Certifications DOL marks '(Expired)' are folded into their base "
                "status. Statewide rows only; county rows are 'all'."
            ),
        },
        {
            "name": "soc_occupation",
            "type": "string",
            "nullable": False,
            "validValues": SOC_OCCUPATION_VALUES,
            "example": ALL,
            "label": "Occupation",
            "short_description": "Occupation (SOC) of the job: top five, other, all.",
            "description": (
                "Occupation of the job order (Standard Occupational Classification; "
                f"O*NET detail codes folded to the SOC): {soc_list}; 'other' = "
                "every other occupation (supervisors, graders and sorters, "
                "shuttle drivers, construction laborers, mechanics, ...); 'all' = "
                "every occupation. The five named codes hold the most Georgia "
                "positions certified over FY2020-FY2026. 'farm_labor_contractors' "
                "is an occupation code and is distinct from labor_contractor. "
                "Statewide rows only; county rows are 'all'."
            ),
        },
        {
            "name": "labor_contractor",
            "type": "string",
            "nullable": False,
            "validValues": LABOR_CONTRACTOR_VALUES,
            "example": ALL,
            "label": "H-2A Labor Contractor",
            "short_description": (
                "Whether the employer is an H-2A labor contractor: yes, no, "
                "unknown, or all."
            ),
            "description": (
                "Whether the employer filed as an H-2A labor contractor (H-2ALC: "
                "an employer that furnishes crews of workers to growers rather "
                "than farming a fixed site itself), from the application's "
                "H2A_LABOR_CONTRACTOR flag: 'yes', 'no' (not an H-2ALC, e.g. a "
                "fixed-site grower), 'unknown' (flag left blank - 18 FY2020 "
                "applications only), 'all' = every application. Statewide rows "
                "only; county rows are 'all'."
            ),
        },
        {
            "name": "num_positions_certified",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 42723,
            "label": "H-2A Positions Certified",
            "short_description": (
                "H-2A farmworker positions DOL certified in the fiscal year."
            ),
            "description": (
                "Number of H-2A worker positions OFLC certified on the "
                "applications decided in the fiscal year (sum of "
                "TOTAL_WORKERS_H2A_CERTIFIED; blank on withdrawn and denied "
                "applications, counted 0). Job slots approved, not workers "
                "admitted or visas issued. The statewide total equals DOL's "
                "published positions certified for Georgia exactly. A few "
                "applications were certified for more positions than they "
                "requested and are kept as published."
            ),
        },
        {
            "name": "num_positions_requested",
            "type": "int64",
            "unit": "count",
            "example": 44343,
            "label": "H-2A Positions Requested",
            "short_description": "H-2A positions the employers requested.",
            "description": (
                "Number of H-2A workers the same applications requested (sum of "
                "TOTAL_WORKERS_H2A_REQUESTED, every status). Positions certified "
                "divided by positions requested is the share certified."
            ),
        },
        {
            "name": "num_applications",
            "type": "int64",
            "unit": "count",
            "example": 867,
            "label": "Applications",
            "short_description": "H-2A applications DOL decided in the fiscal year.",
            "description": (
                "Number of H-2A applications (Form ETA-9142A, one job order each) "
                "on which OFLC issued a final determination in the fiscal year."
            ),
        },
        {
            "name": NEEDED,
            "type": "int64",
            "unit": "count",
            "example": 48772,
            "label": "Workers Needed (US and H-2A)",
            "short_description": (
                "All full-time workers, US and H-2A, the job orders said they need."
            ),
            "description": (
                "Number of full-time workers, US and H-2A together, that the same "
                "applications' job orders say are needed (sum of "
                "TOTAL_WORKERS_NEEDED, Form ETA-790A item A.2a; every status). It "
                "contains the H-2A positions requested (item A.2b): the rest are "
                "jobs the employer must also offer to US workers. Georgia's total "
                "is never below its positions requested, though a few single "
                "applications list more H-2A workers than total workers (kept as "
                "filed). Added in version 1.1.0."
            ),
            "null_meaning": (
                "Not reported: the cell holds at least one of the "
                + ", ".join(
                    f"{n} FY{y}" for y, n in EXPECTED_WORKERS_NEEDED_BLANK.items()
                )
                + " Georgia applications filed on an older form without this "
                "field, so a sum would understate it. Every other cell is "
                "complete, and an empty cell is 0."
            ),
        },
    ]


def emit_contract(
    facts: dict,
    gaps: dict[int, tuple[int, int, int]],
    needed_gaps: dict[int, tuple[int | None, int]],
) -> None:
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="H-2A Agricultural Labor Certifications",
        summary=(
            "H-2A temporary farmworker positions the Labor Department certified "
            "for Georgia worksites each fiscal year, by county, occupation and "
            "outcome."
        ),
        description=CONTRACT_DESCRIPTION,
        usage=(
            "Star-schema fact table. State rows (county_fips NULL) carry the full "
            "case_status x soc_occupation x labor_contractor cross product with "
            "'all' totals - filter all three to 'all' for Georgia's total, and "
            "sum a breakdown's non-'all' values only with the other two fixed. "
            "County rows are totals (every categorical 'all') on a complete "
            "159-county grid with real zeros. `year` is the federal fiscal year; "
            "the last year is partial. Read directly with DuckDB over Parquet."
        ),
        columns=build_columns(facts),
        source=(
            "U.S. Department of Labor, Employment and Training Administration, "
            "Office of Foreign Labor Certification: H-2A program disclosure data "
            "(Performance Data), FY2020-FY2026 Q3"
        ),
        source_url=SOURCE_URL,
        update_frequency="quarterly",
        year_range=(min(EXPECTED_FILE_PROFILE), max(EXPECTED_FILE_PROFILE)),
        limitations=build_limitations(facts),
        quality_checks=build_quality_checks(gaps, needed_gaps),
        # No suppression: exempt topic (rows are job orders), so every zero is
        # real; only num_workers_needed is ever NULL (not reported, FY2020).
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        # 1.1.0 (2026-09-25): num_workers_needed (additive).
        version=CONTRACT_VERSION,
        search_aliases={
            "en": [
                "farmworker visas",
                "guest workers",
                "seasonal farmworkers",
                "migrant farmworkers",
                "immigrant farmworkers",
                "temporary farm jobs",
                "farm labor contractors",
                "crop workers",
                "labor immigration",
                "agricultural labor",
            ],
            "es": [
                "visas para campesinos",
                "jornaleros",
                "trabajadores temporales agrícolas",
                "campesinos migrantes",
                "trabajadores agrícolas inmigrantes",
                "empleos agrícolas temporales",
                "contratistas agrícolas",
                "trabajadores del campo",
                "inmigración laboral",
            ],
        },
    )


# =============================================================================
# 8. main()
# =============================================================================


def read_georgia_applications(
    manifest: TransformManifest, facts: dict
) -> tuple[pl.DataFrame, list[FiscalYearFile]]:
    """Read the seven workbooks one at a time; return the Georgia rows."""
    paths = sorted(BRONZE_DIR.glob(MAIN_WORKBOOK_GLOB))
    files = select_fiscal_year_files(paths)
    if [f.fiscal_year for f in files] != sorted(EXPECTED_FILE_PROFILE):
        raise ValueError(
            f"Main workbooks {[f.label for f in files]} do not match the "
            f"expected fiscal years {sorted(EXPECTED_FILE_PROFILE)}"
        )
    frames = [read_fiscal_year(fy, manifest, facts) for fy in files]
    return pl.concat(frames), files


def _partial_year_facts(files: list[FiscalYearFile], facts: dict) -> dict:
    """The last file must be a partial year; its window and first decisions."""
    last = files[-1]
    if not last.is_partial:
        raise ValueError(
            f"{last.label} is a full year: revise the partial-year prose "
            "(limitations, year description) before publishing"
        )
    return {
        "year": last.fiscal_year,
        "quarter": last.quarter,
        "window_end": last.window[1].isoformat(),
        "first_national": facts["decision_windows"][last.label]["min_decision_date"],
        "first_georgia": facts["georgia_first_decision"][last.label],
    }


def new_facts() -> dict:
    """The empty facts record every run fills in."""
    return {
        "decision_windows": {},
        "case_status_raw_values": {},
        "national_null_county": {},
        "duplicate_cases": [],
        "georgia_first_decision": {},
        "georgia_null_decision_dates": {},
    }


def georgia_worksite_addresses() -> pl.DataFrame:
    """Every Georgia application's first-worksite address parts.

    For ``geocode_worksites`` only (it geocodes the distinct addresses into
    bronze); reads the bronze exactly as a run does and writes nothing.
    """
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    apps, _ = read_georgia_applications(manifest, new_facts())
    return worksite_address_parts(
        apps, WORKSITE_STREET_COL, "WORKSITE_CITY", "WORKSITE_POSTAL_CODE"
    )


def prepare_applications(
    manifest: TransformManifest,
    facts: dict,
    extra_columns: Sequence[str] = (),
) -> pl.DataFrame:
    """Georgia applications with metrics, categoricals and county placed.

    ``extra_columns`` (bronze columns in ``READ_COLUMNS``, e.g. ``WAGE_COLUMNS``)
    are carried through for the sibling ``h2a_wage_offers`` topic, which reads
    the same applications with the same county placement; this topic passes
    none.
    """
    apps, files = read_georgia_applications(manifest, facts)
    facts["partial"] = _partial_year_facts(files, facts)
    apps = parse_positions(apps)
    assert_file_profile(apps)
    apps = parse_workers_needed(apps, facts)
    apps = map_case_status(apps, manifest)
    apps = map_soc_occupation(apps, manifest, facts)
    apps = map_labor_contractor(apps, manifest)
    apps = place_counties(apps, manifest, facts)
    note_row_facts(apps, facts)
    # No identifier, name or free-text column survives past this point (the
    # extra columns are the caller's to aggregate away).
    return apps.select(
        "year",
        "county_fips",
        *CATEGORICALS,
        "_certified",
        "_requested",
        "_needed",
        *extra_columns,
    )


def build_gold(apps: pl.DataFrame) -> pl.DataFrame:
    years = pl.DataFrame(
        {"year": sorted(EXPECTED_FILE_PROFILE)}, schema={"year": pl.Int32}
    )
    return pl.concat(
        harmonize_columns(
            [build_state_rows(apps, years), build_county_rows(apps, years)],
            STANDARD_COLUMNS,
            TARGET_TYPES,
        )
    )


def record_notes(
    manifest: TransformManifest, facts: dict, gaps: dict[int, tuple[int, int, int]]
) -> None:
    """Every transform-level finding the data review reads from the manifest."""
    manifest.add_note(
        "categorical_budget",
        {
            **{f"{c}_values_with_all": len(v) for c, v in CATEGORICAL_VALUES.items()},
            "product": STATE_CELLS_PER_YEAR,
            "budget": CATEGORICAL_BUDGET,
            "county_grain": "every categorical pinned to 'all' (no exception)",
        },
    )
    manifest.add_note(
        "georgia_profile",
        {
            str(y): dict(
                zip(["rows", "positions_certified", "positions_requested"], p[2:])
            )
            for y, p in EXPECTED_FILE_PROFILE.items()
        },
    )
    manifest.add_note(
        "dol_selected_statistics_check",
        {
            "georgia_positions_certified": {
                str(y): v for y, v in DOL_SELECTED_STATISTICS_GA_CERTIFIED.items()
            },
            "result": "gold state totals equal the PDFs exactly (else hard fail)",
        },
    )
    manifest.add_note(
        "unplaced_state_only",
        {str(y): dict(zip(COUNT_METRICS, g, strict=True)) for y, g in gaps.items()},
    )
    for key in sorted(facts):
        manifest.add_note(key, facts[key])
    manifest.add_note(
        "files_not_read",
        "Addendum B employment/housing workbooks (not additive; housing is "
        "family 2), record-layout PDFs and selected-statistics PDFs (audit "
        "references; pinned in DOL_SELECTED_STATISTICS_GA_CERTIFIED)",
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    if STATE_CELLS_PER_YEAR > CATEGORICAL_BUDGET:
        raise ValueError(
            f"categorical cross product {STATE_CELLS_PER_YEAR} exceeds the budget"
        )
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    facts = new_facts()

    # 1. Georgia applications (one workbook at a time), placed and recoded.
    apps = prepare_applications(manifest, facts)
    gaps = unplaced_gaps(apps)
    needed_gaps = workers_needed_reconciliation(apps)
    # Set here, not in prepare_applications: h2a_wage_offers records that
    # function's facts on its own manifest.
    facts["workers_needed_reconciliation"] = {
        str(y): {
            "unplaced_workers_needed": d,
            "county_rows_null": n,
            "state_total_null": bool(EXPECTED_WORKERS_NEEDED_BLANK.get(y)),
        }
        for y, (d, n) in needed_gaps.items()
    }

    # 2. Both grains as complete grids.
    combined = build_gold(apps)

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
        sort_col="num_positions_certified",
    )

    # 4. No §4b masks (see docstring). Hard totals, then pre-export sanity.
    assert_gold_totals(combined, gaps, needed_gaps)
    # num_workers_needed's FY2020 NULLs are by design (asserted by the quality
    # checks and parse_workers_needed); the spike check covers the counts.
    spikes = check_null_rate_spikes(combined, COUNT_METRICS)
    if spikes.status != "pass":
        raise ValueError(f"unexpected NULL-rate spikes: {spikes.details}")
    validate_output(
        combined,
        required_non_null=["year", *CATEGORICALS, *COUNT_METRICS, "detail_level"],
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
    emit_contract(facts, gaps, needed_gaps)
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
