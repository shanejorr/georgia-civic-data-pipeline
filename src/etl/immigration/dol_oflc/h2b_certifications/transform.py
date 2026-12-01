"""Transform DOL OFLC H-2B labor certifications into a Georgia gold series.

Source: the U.S. Department of Labor, Employment and Training Administration,
Office of Foreign Labor Certification (OFLC) **H-2B temporary non-agricultural
labor certification** disclosure data, one workbook per federal fiscal year
(one row per application: a Form ETA-9142B).

Bronze inputs (35 files, ``bronze-data-structure.md``)
------------------------------------------------------
- **Read**: the seven main disclosure workbooks (``MAIN_WORKBOOK_GLOB``):
  ``H2B_Disclosure_Data_FY2020.xlsx`` (DOL's basename has no hyphen),
  ``H-2B_Disclosure_Data_FY2021.xlsx``, ``H-2B_Disclosure_Data_FY2022_Q4.xlsx``,
  ``H-2B_Disclosure_Data_FY2023_Q4.xlsx``, ``H-2B_Disclosure_FY2024_Q4.xlsx``
  (no ``_Data``), ``H-2B_Disclosure_Data_FY2025_Q4.xlsx`` and
  ``H-2B_Disclosure_Data_FY2026_Q3.xlsx``. The shared fiscal-year parser accepts
  all seven names (verified). One workbook is read at a time through
  ``_oflc_shared.read_oflc_workbook`` with a 13-column projection, every column
  forced to string - ``ADDITIONAL_WAGE_CONDITIONS`` (the ``#NAME?`` formula-error
  cells of FY2023/FY2024 that abort fastexcel's dtype inference) is not
  projected at all. The national frame is reduced to its totals and the Georgia
  rows, then released before the next workbook is opened (the 47-73 MB FY2023+
  workbooks are Excel styling, not rows). ``read_bronze_file`` (pandas/openpyxl)
  is not used: it is slow on these workbooks and infers dtypes; read loss is
  accounted as the sheet's declared data rows vs the rows read
  (``record_read_loss``), and both must equal the pinned national row count.
- **Collected, not read**: the seven Appendix A additional-worksite workbooks
  (``H2B_FY2020_Appendix_A.xlsx``, ``H-2B_Appendix_A_FY2021.xlsx``,
  ``H-2B_Appendix_A_FY20{22..25}_Q4.xlsx``, ``H-2B_Appendix_A_FY2026_Q3.xlsx`` -
  not additive: per-crew ``TOTAL_WORKERS`` overlaps and repeats, the state is
  spelled out, the county is empty FY2022-FY2025 and there is no ZIP), the 14
  record-layout PDFs, and the 7 selected-statistics PDFs (audit references:
  their NATIONAL positions requested / certified and applications by outcome
  are pinned below as ``DOL_SELECTED_STATISTICS_NATIONAL`` and hard-fail the
  run; they carry no Georgia figure - Georgia is never in their top 10 states).

Measure family (data-cleaning-standards §2a): ONE, the structure doc's SINGLE
TOPIC verdict - an OFLC certification determination on an H-2B application.
``num_positions_certified`` (unit count; the topic IS the count of certified job
slots) is the key metric; ``num_positions_requested`` (the same applications'
requested H-2B workers) and ``num_applications`` (the rows) are same-event
variants. ``NATURE_OF_TEMPORARY_NEED`` is published as the ``nature_of_need``
categorical (contract 1.1.0, 2026-09-25): a property of the same application,
not a metric. The average hourly wage offer (``BASIC_WAGE_RATE_FROM`` where
``PER = 'Hour'``) is a DIFFERENT measure family under §2a - a price, not a count
of job slots: choosing between it and positions certified as the one key
metric would be arbitrary, the one-sentence summary needs "and" ("positions
certified and the wage offered"), it covers only hourly-paid certified
applications and does not sum across a breakdown, and in this table no serving
surface could ever chart it. It is its own topic, ``h2b_wage_offers``, which
reads these same Georgia applications through ``prepare_applications``.

Key-metric components (§4c): none. A ``count`` key metric has no
``metric_component`` flags, so ``num_positions_requested`` is served as a
same-event variant without a ``denominator`` flag. No ``share_certified`` column
is published (same reasoning as ``h2a_certifications``): the rate is the ratio
of two published columns.

Gold shape (topic guidance, Shane 2026-09-23: "same shape as H-2A")
-------------------------------------------------------------------
- ``year`` = the **federal fiscal year** (October 1 - September 30) of
  ``DECISION_DATE``, from the filename token and asserted row by row by
  ``check_decision_date_window``. No ``month`` (the domain rule for work-visa
  topics). FY2026 is the Q3 file: a PARTIAL year (decisions through
  2026-06-30, none before 2025-11-03 - the October 2025 shutdown gap), flagged
  in ``limitations`` and the ``year`` description.
- **state rows** (``county_fips`` NULL): ``year`` x ``case_status`` (5 + ``all``)
  x ``soc_occupation`` (6 + ``all``) x ``cap_status`` (4 + ``all``) x
  ``nature_of_need`` (4 + ``all``; added in 1.1.0), the full cross product
  (6 x 7 x 5 x 5 = 1,050 cells a year, within the domain budget of ~3,000 -
  four categoricals, the same number of grain axes as the domain's "three topic
  categoricals plus ``demographic``", since work-visa topics carry no
  ``demographic``); every empty cell is a real 0.
- **county rows**: the complete 159-county x year grid with every categorical
  pinned to ``all`` (no county-grain exception). Zeros are real. The topic is in
  ``IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`` (rows are
  applications, not people), so nothing is suppressed anywhere.
- Georgia = ``WORKSITE_STATE == 'GA'`` exactly (the FIRST worksite). Rows outside
  Georgia are dropped before any county mapping. Geography is never taken from
  employer, point-of-contact, agent or attorney addresses (``EMPLOYER_COUNTRY =
  'GEORGIA'`` is the country, and is not read).

Key decisions (each recorded on the manifest)
---------------------------------------------
- **Positions certified** = Σ ``TOTAL_WORKERS_CERTIFIED`` over Georgia rows, ALL
  statuses, blank -> 0 (DOL leaves it blank - NULL, not 0 - on withdrawn,
  denied and rejected rows; the certified-status-only sum is identical). No
  Georgia H-2B figure is published by DOL, so the Georgia sums per year are the
  structure doc's bronze sums (3,958 / 3,745 / 5,870 / 5,744 / 6,271 / 6,289 /
  5,993, FY2020-FY2026 Q3), pinned in ``EXPECTED_FILE_PROFILE``; the NATIONAL
  sums are what is checked against DOL's PDFs, every year.
- **Positions requested** = Σ ``TOTAL_WORKERS_REQUESTED``; blank only on 5
  FY2023 Georgia applications, all ``Rejected`` (incomplete filings bounced
  without a determination on the merits), counted 0. A blank on any other
  status stops the run; the blank count is pinned.
- **case_status**: strip whitespace and the ``Determination Issued - `` prefix
  (``Withdrawn`` has none), fold ``(Returned)`` - a certification the employer
  RETURNED TO OFLC unused (DOL's H-2B FAQs and webinars: an employer may return
  a certification it no longer needs, most often because the H-2B visa cap was
  reached, and re-file the same job with a later start date; the record layout
  lists the status without defining it) - into its base status, as DOL's own
  certified counts do (the national outcome counts match DOL's PDFs only with
  the fold); the Georgia returned applications and positions per year are on
  the manifest (``returned_certifications``) and in ``limitations`` ->
  ``certified`` / ``partially_certified`` / ``withdrawn`` / ``denied`` /
  ``rejected``. Every national raw value per file is inventoried on the manifest
  (``case_status_raw_values``), and the NATIONAL outcome counts are checked
  against DOL's PDFs.
- **soc_occupation**: ``normalize_soc_code_expr`` folds ``37-3011.00`` / O*NET
  detail codes to the SOC. The five SOC codes with the most Georgia positions
  certified over FY2020-FY2026 Q3 are named (``SOC_OCCUPATION_CODES``: 37-3011,
  45-4011, 51-3022, 37-2012, 53-7064); every other code is ``other`` (the
  effective per-code map and the full Georgia distribution are on the
  manifest). Two Georgia raw codes do not normalize and are handled explicitly
  (``SOC_CODE_REPAIRS``): ``4 7-2061.00`` (a stray space; -> 47-2061, which is
  ``other``) and ``23`` (a bare SOC major group, Legal Occupations; no named
  occupation is in group 23, so it is ``other``). Both are rejected
  applications. Any other unparseable Georgia code stops the run. The ranking
  that names the five is PINNED (``EXPECTED_SOC_RANKING``: the top six codes
  with their positions certified - fifth-placed 53-7064 leads sixth-placed
  47-4051 by only 6 positions, 969 vs 963): any change in the order or the
  counts stops the run, so a new bronze release cannot silently name the wrong
  five; re-rank deliberately (renaming an enum value is a major version bump).
  The five totals are also a contract quality check.
- **cap_status** (application level; see "Cap-status shape" below).
- **nature_of_need** (1.1.0): ``NATURE_OF_TEMPORARY_NEED`` (Form ETA-9142B
  Section B, item 7, the regulatory basis of the temporary need, 8 CFR
  214.2(h)(6)(ii)(B)) -> ``one_time_occurrence`` / ``seasonal`` / ``peakload`` /
  ``intermittent``, strict (a blank or new value stops the run; every Georgia
  application carries one). Application level, like ``cap_status``.
- **County**: ``WORKSITE_COUNTY`` -> FIPS through ``add_georgia_county_fips``
  (raises on any unresolved non-null Georgia name; FY2020's ``FULTON(ATLANTA)``
  and FY2026 Q3's `` COUNTY`` suffix resolve through the shared normalizer).
  DOL's own county is sometimes impossible for the worksite ZIP, mostly a city
  typed as the county (``MACON`` for Macon ZIP 31216, which is Bibb; ``CAMDEN``
  for Jekyll Island, Glynn).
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
  2026-09-24: override only when certain; the same rule as
  ``h2a_certifications``) replaces it with the ZIP's county only when the
  stated county has no 2020 population in the ZIP, at least 99% of the ZIP
  lives in one county, and the worksite city is the ZIP's USPS name or a
  Census place in that county (and not also one in the stated county); every
  override and every "known conflict" left as stated is on the manifest
  (``county_overrides``) and the per-year counts are pinned
  (``EXPECTED_COUNTY_OVERRIDES``). Positions only move between Georgia
  counties, so state totals cannot change. A
  blank county (FY2022 2, FY2023 7, FY2025 7, FY2026 Q3 1 Georgia rows) is
  placed by its street address where certain (4: FY2025 3, FY2026 1), else
  recovered by ``recover_county_from_zip`` (the ZIP's population-dominant
  county, 2020 Census crosswalk) where the ZIP is in the crosswalk - 11 more,
  logged as reclassifications; the two FY2022 Atlanta applications whose ZIPs
  (``3026``, ``30026``) are not Georgia ZCTAs stay NULL-county and count at
  state grain only (never hand-mapped). The misassignment risk is measured
  in-run (``zip_county_agreement``) and stated in ``limitations``.
- **Dedup tie-break**: none is needed in bronze - every file's ``CASE_NUMBER`` is
  unique (asserted; a repeated case stops the run so a tie-break can be decided
  on evidence - H-2A's rule is "latest determination wins"), and no Georgia
  case appears in two fiscal years (measured, noted). No cross-year dedup: a
  case re-determined in a later year is a new determination in that year, as
  DOL counts it. The gold-level ``deduplicate_by_levels(...,
  sort_col="num_positions_certified")`` runs on complete grids built by
  ``complete_grid`` and removes nothing.
- **§4b**: no masks. No Georgia application certifies more positions than it
  requested, and no count is negative or fractional (asserted).

Cap-status shape (the judgment the topic guidance asked for)
------------------------------------------------------------
The H-2B statutory cap is reported two different ways, so ``cap_status`` is an
**application-level** categorical whose source changes with the form:

- FY2020-FY2023 (and the 24 FY2024 Georgia applications filed on the older
  form): the yes/no flag ``CAP_EXEMPT`` ("Indicates if H-2B workers will be
  exempt from the statutory cap", Form ETA-9142B item A.1), spelled
  ``Yes``/``No`` in FY2020 and ``Y``/``N`` later -> ``cap_exempt`` /
  ``cap_subject``. An application is wholly one or the other; ``mixed`` cannot
  occur.
- FY2024+ (new form, items A.1a/A.1b): the worker counts ``CAP_SUBJECT_WORKERS``
  / ``CAP_EXEMPT_WORKERS`` (they partition the requested workers). All requested
  workers cap-subject -> ``cap_subject``; all exempt -> ``cap_exempt``; some of
  each -> ``mixed``. When both counts are present they are used (the flag is
  ``N/A`` on those rows in FY2024-FY2025 and absent in FY2026 Q3); otherwise
  the flag is used; neither -> ``unknown`` (1 FY2026 Q3 rejected application).
  Where a Y/N flag and complete counts coexist they must agree (asserted).

Why not worker-level cap columns (``num_positions_requested_cap_subject`` /
``..._cap_exempt``): they could only be published from FY2024, as NULL before,
and DOL reports the split for REQUESTED workers only - the certified positions
of a mixed application cannot be divided. An application-level categorical
keeps one definition that holds for all three metrics in every year; the
worker-level totals of the mixed applications are recorded on the manifest
(``cap_worker_counts``) and the era break is stated in ``limitations``.

Quality checks (§15b), authored in ``build_quality_checks``: the Georgia state
totals of all three metrics pinned to the bronze sums; county rows reconcile to
the state row exactly up to the pinned unplaceable amounts; complete grids (1,050
state + 159 county rows a year, county categoricals pinned to ``all``) and no
year gaps; each categorical's parts sum to its ``all`` total (all three
metrics); metrics never NULL; ``mixed`` cap status has no application before
FY2024; certified never exceeds requested in any cell; certified and partially
certified applications each certify at least one position, and withdrawn,
denied and rejected applications certify none; applications with an outcome on
the merits request at least one worker each; a cell with no applications has
no positions.

Parse assertions: per-file national rows and the national totals / outcome
counts vs DOL's PDFs (``DOL_SELECTED_STATISTICS_NATIONAL``); per-file Georgia
rows, Σ certified and Σ requested (``EXPECTED_FILE_PROFILE``); no duplicated
case numbers; the ZIP-recovery counts (``EXPECTED_ZIP_RECOVERY``); the county
overrides and known conflicts per year (``EXPECTED_COUNTY_OVERRIDES``); blank
requested counts (``EXPECTED_REQUESTED_BLANK``); the cap-status sources per year
(``EXPECTED_CAP_SOURCES``). A mismatch stops the run. The grid helpers
(``cube_aggregate``, ``complete_grid``, ``fill_grid``) come from the domain
module ``src/etl/immigration/_grid.py``, as in ``h2a_certifications``.

Usage:
    uv run python -m src.etl.immigration.dol_oflc.h2b_certifications.transform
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

TOPIC = "h2b_certifications"
# 1.1.0 adds the nature_of_need categorical (an additive schema change).
CONTRACT_VERSION = "1.1.0"
BRONZE_DIR = Path("data/bronze/immigration/dol_oflc/h2b_certifications")
GOLD_DIR = Path("data/gold/immigration/h2b_certifications")
SOURCE_URL = "https://www.dol.gov/agencies/eta/foreign-labor/performance"

# The seven main disclosure workbooks. `H*2B` covers DOL's hyphen-less FY2020
# basename and `_Disclosure_*FY` its `_Data`-less FY2024 one; the Appendix A
# workbooks carry the same FY tokens but never match (asserted on read).
MAIN_WORKBOOK_GLOB = "H*2B_Disclosure_*FY*.xlsx"

GEORGIA = "GA"  # WORKSITE_STATE is a 2-letter code on the main file

# The cap columns change with the form (see module docstring); they are read as
# optional so each era's expected subset can be verified explicitly.
CAP_FLAG = "CAP_EXEMPT"
CAP_SUBJECT = "CAP_SUBJECT_WORKERS"
CAP_EXEMPT_COUNT = "CAP_EXEMPT_WORKERS"
CAP_COLUMNS = [CAP_FLAG, CAP_SUBJECT, CAP_EXEMPT_COUNT]

# The only columns read. No employer, contact, attorney or agent field is
# projected, so none can reach gold. The first worksite's street address is
# read only to look up its Census geocode (``place_by_address``) and is dropped
# with the other identifiers before gold.
WORKSITE_STREET_COL = "WORKSITE_ADDRESS1"
WAGE_COLUMNS = ["BASIC_WAGE_RATE_FROM", "BASIC_WAGE_RATE_TO", "PER"]
READ_COLUMNS = [
    "CASE_NUMBER",
    "CASE_STATUS",
    "DECISION_DATE",
    *CAP_COLUMNS,
    "SOC_CODE",
    "TOTAL_WORKERS_REQUESTED",
    "TOTAL_WORKERS_CERTIFIED",
    WORKSITE_STREET_COL,
    "WORKSITE_CITY",
    "WORKSITE_STATE",
    "WORKSITE_POSTAL_CODE",
    "WORKSITE_COUNTY",
    "OTHER_WORKSITE_LOCATION",
    "NATURE_OF_TEMPORARY_NEED",
    # The wage offer is read for the sibling topic h2b_wage_offers (it calls
    # prepare_applications with extra_columns); this topic never aggregates it.
    *WAGE_COLUMNS,
]

# Header signatures of the structure doc's four eras, most specific first
# (FY2025 and FY2026 Q3 share LAWFIRM_BUSINESS_FEIN; only FY2025 keeps the
# flag). The metric columns carry the same names in every era, so the era
# routes nothing but the expected cap columns below.
ERA_SIGNATURES: dict[str, list[str]] = {
    "era3_fy2025": ["LAWFIRM_BUSINESS_FEIN", CAP_FLAG],
    "era4_fy2026": ["LAWFIRM_BUSINESS_FEIN", CAP_SUBJECT],
    "era2_fy2024": [CAP_SUBJECT, "PREPARER_MIDDLE_INITIAL"],
    "era1_fy2020_fy2023": [CAP_FLAG, "PREPARER_MIDDLE_NAME"],
}
# Rename-coverage guard: the cap columns each era's header must carry, and no
# others (a missing one would silently become NULL -> 'unknown').
ERA_CAP_COLUMNS: dict[str, set[str]] = {
    "era1_fy2020_fy2023": {CAP_FLAG},
    "era2_fy2024": {CAP_FLAG, CAP_SUBJECT, CAP_EXEMPT_COUNT},
    "era3_fy2025": {CAP_FLAG, CAP_SUBJECT, CAP_EXEMPT_COUNT},
    "era4_fy2026": {CAP_SUBJECT, CAP_EXEMPT_COUNT},
}

# Parse assertions, measured on the bronze (structure doc + this run):
# fiscal year -> (quarter, national rows, Georgia rows, Georgia Σ certified,
# Georgia Σ requested). Quarter None = an annual file (the full year). DOL
# publishes no Georgia H-2B figure, so the Georgia sums are bronze-derived.
EXPECTED_FILE_PROFILE: dict[int, tuple[int | None, int, int, int, int]] = {
    2020: (None, 9_401, 160, 3_958, 4_595),
    2021: (None, 9_798, 172, 3_745, 4_470),
    2022: (4, 14_401, 299, 5_870, 7_650),
    2023: (4, 15_501, 295, 5_744, 8_492),
    2024: (4, 17_674, 338, 6_271, 8_360),
    2025: (4, 17_553, 330, 6_289, 8_484),
    2026: (3, 17_075, 328, 5_993, 8_178),
}

# DOL OFLC "H-2B Temporary Non-Agricultural Program - Selected Statistics" PDFs
# (one per fiscal year; FY2026 = Q3, October 1, 2025 - June 30, 2026),
# "Applications Processed" block, fiscal-year column: NATIONAL positions
# requested and certified, and applications certified (full + partial) /
# denied / withdrawn / rejected. The bronze national totals must equal these
# exactly. FY2023's PDF prints "Total Processed" 15,502, one more than its own
# four outcome rows sum to (15,501 = the bronze rows); the outcomes are pinned.
NATIONAL_KEYS = [
    "positions_requested",
    "positions_certified",
    "certified",
    "denied",
    "withdrawn",
    "rejected",
]
DOL_SELECTED_STATISTICS_NATIONAL: dict[int, tuple[int, int, int, int, int, int]] = {
    2020: (188_564, 160_557, 8_056, 442, 849, 54),
    2021: (206_011, 181_451, 8_479, 499, 690, 130),
    2022: (267_986, 211_254, 11_567, 1_440, 1_177, 217),
    2023: (274_037, 211_666, 12_054, 1_340, 2_000, 107),
    2024: (301_881, 243_798, 14_139, 1_571, 1_883, 81),
    2025: (319_205, 232_434, 13_850, 1_221, 2_396, 86),
    2026: (286_397, 206_642, 12_512, 946, 3_555, 62),
}
DOL_PDF_TOTAL_PROCESSED_DISCREPANCY = {2023: {"pdf_total": 15_502, "outcomes": 15_501}}

# Georgia blank counties: year -> (Georgia rows with no WORKSITE_COUNTY, rows
# placed by their street address, rows recovered from the ZIP, rows left
# unplaceable). Every other year is (0, 0, 0, 0).
EXPECTED_ZIP_RECOVERY: dict[int, tuple[int, int, int, int]] = {
    2022: (2, 0, 0, 2),
    2023: (7, 0, 7, 0),
    2025: (7, 3, 4, 0),
    2026: (1, 1, 0, 0),
}

# County from the worksite street address (``place_by_address``; Shane,
# 2026-09-24: correct a county whenever the right one is certain): year ->
# (applications whose DOL county the address replaced, blank counties it
# filled, DOL counties it confirmed, DOL counties it disputes but cannot
# overturn alone, applications with no certain match). A drift - new bronze,
# or a re-geocoded address - stops the run. 2026-09-27: 18 formerly uncertain
# applications confirmed by new pins - 17 by ADDRESS_SITE_PINS (13 at the Omni
# hotel at CNN Center, 4 at the Qcells plant) and 1 by an address pin.
EXPECTED_ADDRESS_PLACEMENT: dict[int, tuple[int, int, int, int, int]] = {
    2020: (7, 0, 120, 1, 32),
    2021: (11, 0, 135, 2, 24),
    2022: (10, 0, 226, 2, 61),
    2023: (10, 0, 195, 0, 90),
    2024: (12, 0, 231, 1, 94),
    2025: (22, 3, 232, 1, 72),
    2026: (16, 1, 227, 0, 84),
}

# Certain-only county overrides (``override_certain_county_conflicts``; Shane,
# 2026-09-24): year -> (applications whose impossible WORKSITE_COUNTY is
# replaced by the ZIP's county, "known conflicts" - an impossible county kept as
# stated because the ZIP straddles a county line or the city does not confirm
# the ZIP). Every other year is (0, 0). A drift stops the run.
EXPECTED_COUNTY_OVERRIDES: dict[int, tuple[int, int]] = {
    2022: (0, 2),
    2023: (0, 2),
    2024: (0, 1),
    2025: (1, 1),
    2026: (0, 2),
}

# Georgia applications with a blank TOTAL_WORKERS_REQUESTED, per year (all
# Rejected; counted 0). Any other year or status stops the run.
EXPECTED_REQUESTED_BLANK: dict[int, int] = {2023: 5}

# =============================================================================
# 2. Normalization maps
# =============================================================================

CASE_STATUS_PREFIX = "Determination Issued - "

# Keyed on CASE_STATUS after stripping whitespace and the prefix above.
# "(Returned)" marks a certification the employer returned to OFLC unused
# (DOL's H-2B FAQs: an unneeded certification may be returned - most often
# because the visa cap was reached - and the job re-filed with a later start
# date). DOL still counts it as certified, so it folds into its base status.
# Source: https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/H-2B_Visa-Cap_FAQs_03.06.2020.pdf
CASE_STATUS_MAP: dict[str, str] = {
    "Certification": "certified",
    "Certification (Returned)": "certified",
    "Partial Certification": "partially_certified",
    "Partial Certification (Returned)": "partially_certified",
    "Withdrawn": "withdrawn",
    "Denied": "denied",
    "Rejected": "rejected",
}
CASE_STATUS_VALUES: list[str] = [
    ALL,
    "certified",
    "partially_certified",
    "withdrawn",
    "denied",
    "rejected",
]
CERTIFYING_STATUSES = ["certified", "partially_certified"]
NON_CERTIFYING_STATUSES = ["withdrawn", "denied", "rejected"]

# The five SOC codes with the most Georgia positions certified, FY2020-FY2026 Q3
# (37-3011 19,595; 45-4011 4,671; 51-3022 1,504; 37-2012 1,099; 53-7064 969 -
# sixth is 47-4051 at 963). Names follow the SOC 2018 titles. Every other code
# -> OTHER. The ranking is pinned (EXPECTED_SOC_RANKING); a change stops the run.
OTHER = "other"
SOC_OCCUPATION_CODES: dict[str, str] = {
    "37-3011": "landscaping_groundskeeping_workers",
    "45-4011": "forest_conservation_workers",
    "51-3022": "meat_poultry_fish_cutters_trimmers",
    "37-2012": "maids_housekeeping_cleaners",
    "53-7064": "hand_packers_packagers",
}
SOC_TITLES: dict[str, str] = {
    "37-3011": "Landscaping and Groundskeeping Workers",
    "45-4011": "Forest and Conservation Workers",
    "51-3022": "Meat, Poultry, and Fish Cutters and Trimmers",
    "37-2012": "Maids and Housekeeping Cleaners",
    "53-7064": "Packers and Packagers, Hand",
}
SOC_OCCUPATION_VALUES: list[str] = [ALL, *SOC_OCCUPATION_CODES.values(), OTHER]
# The Georgia ranking by positions certified, FY2020-FY2026 Q3, that names the
# five codes above: the top SIX (code, positions certified), in order. The
# fifth/sixth margin is 6 positions, so the whole list is pinned - a changed
# order or count (new bronze) stops the run for a deliberate re-rank.
EXPECTED_SOC_RANKING: list[tuple[str, int]] = [
    ("37-3011", 19_595),
    ("45-4011", 4_671),
    ("51-3022", 1_504),
    ("37-2012", 1_099),
    ("53-7064", 969),
    ("47-4051", 963),
]
if [c for c, _ in EXPECTED_SOC_RANKING[: len(SOC_OCCUPATION_CODES)]] != list(
    SOC_OCCUPATION_CODES
):
    raise ValueError("SOC_OCCUPATION_CODES must be the pinned top five, in order")
# Georgia raw SOC codes the shared normalizer cannot parse, each with its SOC
# (None = no detailed code; placed in OTHER because no named code shares it).
SOC_CODE_REPAIRS: dict[str, str | None] = {
    # FY2023 rejected application: a stray space inside the code.
    "4 7-2061.00": "47-2061",
    # FY2026 Q3 rejected application: a bare major group (23 = Legal
    # Occupations); none of the five named codes is in group 23.
    "23": None,
}

# cap_status: one application-level value from the worker counts when both are
# present (FY2024+ form), else from the yes/no flag (FY2020-FY2023 form).
# Rules are keyed on a descriptor of what the row reports, so the manifest's
# map shows every observed pattern and its outcome.
UNKNOWN = "unknown"
CAP_STATUS_RULES: dict[str, str] = {
    "counts: subject>0, exempt=0": "cap_subject",
    "counts: subject=0, exempt>0": "cap_exempt",
    "counts: subject>0, exempt>0": "mixed",
    "flag: No": "cap_subject",
    "flag: N": "cap_subject",
    "flag: Yes": "cap_exempt",
    "flag: Y": "cap_exempt",
    "flag: N/A": UNKNOWN,
    "flag: (blank)": UNKNOWN,
}
CAP_STATUS_VALUES: list[str] = [ALL, "cap_subject", "cap_exempt", "mixed", UNKNOWN]
# First fiscal year whose form reports the worker counts (so `mixed` exists).
CAP_COUNTS_FIRST_YEAR = 2024
# Georgia applications per year by cap-status source: (counts, flag, neither).
EXPECTED_CAP_SOURCES: dict[int, tuple[int, int, int]] = {
    2020: (0, 160, 0),
    2021: (0, 172, 0),
    2022: (0, 299, 0),
    2023: (0, 295, 0),
    2024: (314, 24, 0),
    2025: (330, 0, 0),
    2026: (327, 0, 1),
}

# NATURE_OF_TEMPORARY_NEED (Form ETA-9142B Section B, item 7, per every record
# layout FY2020-FY2026 Q3): the regulatory basis of the temporary need, 8 CFR
# 214.2(h)(6)(ii)(B). Strict: a blank or unseen value stops the run (no Georgia
# application lacks it, FY2020-FY2026 Q3).
NATURE_OF_NEED_MAP: dict[str, str] = {
    "One-Time Occurrence": "one_time_occurrence",
    "Seasonal": "seasonal",
    "Peakload": "peakload",
    "Intermittent": "intermittent",
}
NATURE_OF_NEED_VALUES: list[str] = [ALL, *NATURE_OF_NEED_MAP.values()]

CATEGORICALS = ["case_status", "soc_occupation", "cap_status", "nature_of_need"]
CATEGORICAL_VALUES: dict[str, list[str]] = {
    "case_status": CASE_STATUS_VALUES,
    "soc_occupation": SOC_OCCUPATION_VALUES,
    "cap_status": CAP_STATUS_VALUES,
    "nature_of_need": NATURE_OF_NEED_VALUES,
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
    "cap_status",
    "nature_of_need",
    "num_positions_certified",
    "num_positions_requested",
    "num_applications",
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "case_status": pl.Utf8,
    "soc_occupation": pl.Utf8,
    "cap_status": pl.Utf8,
    "nature_of_need": pl.Utf8,
    "num_positions_certified": pl.Int64,
    "num_positions_requested": pl.Int64,
    "num_applications": pl.Int64,
    "detail_level": pl.Utf8,
}
METRIC_COLUMNS = [
    "num_positions_certified",
    "num_positions_requested",
    "num_applications",
]
NATURAL_KEYS = ["year", "county_fips", *CATEGORICALS]
STATE_KEYS = ["year", *CATEGORICALS]
N_COUNTIES = 159

# One aggregation set for both grains (application rows -> gold cells).
COUNT_AGGS = [
    pl.col("_certified").sum().cast(pl.Int64).alias("num_positions_certified"),
    pl.col("_requested").sum().cast(pl.Int64).alias("num_positions_requested"),
    pl.len().cast(pl.Int64).alias("num_applications"),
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


def _verify_cap_columns(era: str, resolved: dict[str, str], path: Path) -> None:
    """The era's cap columns resolved, and no other (rename coverage, §4.1).

    ``read_oflc_workbook`` fills an absent optional column with NULL; that
    fallback is legitimate only where the era's form lacks the field.
    """
    present = {c for c in CAP_COLUMNS if c in resolved}
    expected = ERA_CAP_COLUMNS[era]
    if present != expected:
        raise ValueError(
            f"{path.name} ({era}): cap columns {sorted(present)}, expected "
            f"{sorted(expected)} - a renamed column would silently read as NULL"
        )
    absent = sorted(set(CAP_COLUMNS) - present)
    if absent:
        logger.info(f"{path.name} ({era}): {absent} not in this form; read as NULL")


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
    sheet = read_oflc_workbook(fy.path, READ_COLUMNS, optional=CAP_COLUMNS)
    era = _detect_era(sheet.header, fy.path)
    _verify_cap_columns(era, sheet.resolved_columns, fy.path)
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


def _case_status_key() -> pl.Expr:
    """CASE_STATUS with whitespace and the determination prefix stripped."""
    return (
        pl.col("CASE_STATUS")
        .str.strip_chars()
        .str.strip_prefix(CASE_STATUS_PREFIX)
        .str.strip_chars()
    )


def _case_status_inventory(national: pl.DataFrame) -> dict[str, int]:
    """Every raw CASE_STATUS value in the file (national), with its row count."""
    counts = national.group_by("CASE_STATUS").len().sort("CASE_STATUS")
    return {repr(v): int(n) for v, n in counts.iter_rows()}


def _national_totals(national: pl.DataFrame, fy: FiscalYearFile) -> dict[str, int]:
    """National totals vs DOL's selected-statistics PDF (hard failure).

    Positions sum with blank -> 0 (DOL's convention); outcomes use the same
    strict case-status map as Georgia, so a new national status value stops
    the run here rather than slipping past the PDF check.
    """
    outcome = _case_status_key().replace_strict(CASE_STATUS_MAP)
    got = national.select(
        parse_number_expr("TOTAL_WORKERS_REQUESTED").sum().alias("positions_requested"),
        parse_number_expr("TOTAL_WORKERS_CERTIFIED").sum().alias("positions_certified"),
        outcome.is_in(CERTIFYING_STATUSES).sum().alias("certified"),
        *[(outcome == s).sum().alias(s) for s in NON_CERTIFYING_STATUSES],
        parse_number_expr("TOTAL_WORKERS_REQUESTED")
        .is_null()
        .sum()
        .alias("requested_blank_rows"),
    ).row(0, named=True)
    observed = {k: int(got[k]) for k in NATIONAL_KEYS}
    expected = dict(
        zip(
            NATIONAL_KEYS, DOL_SELECTED_STATISTICS_NATIONAL[fy.fiscal_year], strict=True
        )
    )
    if observed != expected:
        raise ValueError(
            f"{fy.path.name}: national totals {observed} != DOL selected "
            f"statistics {expected}"
        )
    return {
        "rows": national.height,
        **observed,
        "requested_blank_rows": int(got["requested_blank_rows"]),
        "matches_dol_selected_statistics": True,
    }


def _assert_unique_cases(national: pl.DataFrame, fy: FiscalYearFile) -> None:
    """No CASE_NUMBER repeats within a file (none does; a repeat needs a decision).

    H-2A's FY2020/FY2021 files repeat a few cases and keep the latest
    determination; no H-2B file does, so a repeat here stops the run for the
    tie-break to be decided on evidence rather than applied blind.
    """
    n_dup = national.filter(pl.col("CASE_NUMBER").is_duplicated())[
        "CASE_NUMBER"
    ].n_unique()
    if n_dup:
        raise ValueError(
            f"{fy.path.name}: {n_dup} duplicated CASE_NUMBER(s); decide the "
            "tie-break (h2a_certifications keeps the latest determination)"
        )


def _filter_georgia(
    national: pl.DataFrame, fy: FiscalYearFile, manifest: TransformManifest
) -> pl.DataFrame:
    """Keep the rows whose first worksite is in Georgia (exact 'GA').

    A spelled-out or padded variant would be silently dropped by the exact
    match, so any such variant stops the run instead. Non-Georgia rows go
    before any county mapping (their county names are not Georgia's).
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
    the national totals (checked against DOL's PDF), asserts unique cases,
    filters to Georgia, and releases the national frame before the next
    workbook is opened.
    """
    national = _read_workbook(fy, manifest)
    window = check_decision_date_window(national, fy, "_decision_date")
    facts["decision_windows"][fy.label] = window.as_dict()
    facts["case_status_raw_values"][fy.label] = _case_status_inventory(national)
    facts["national_totals"][fy.label] = _national_totals(national, fy)
    _assert_unique_cases(national, fy)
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


POSITION_COLUMNS = ["TOTAL_WORKERS_REQUESTED", "TOTAL_WORKERS_CERTIFIED"]


def map_case_status(apps: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """CASE_STATUS -> case_status (strict; prefix + whitespace stripped)."""
    out = apps.with_columns(
        _case_status_key().replace_strict(CASE_STATUS_MAP).alias("case_status")
    )
    effective = dict(out.select("CASE_STATUS", "case_status").unique().iter_rows())
    manifest.record_categorical(
        "case_status", effective, out["CASE_STATUS"], out["case_status"]
    )
    return out


def parse_positions(apps: pl.DataFrame, facts: dict) -> pl.DataFrame:
    """Requested / certified strings -> Int64; blank -> 0 where DOL leaves it blank.

    Certified is blank on withdrawn / denied / rejected rows (counted 0, as
    DOL's own totals do). Requested is blank only on rejected applications
    (pinned per year, counted 0); a blank requested on any other status, or
    any present value that is not a non-negative integer (requested >= 1),
    stops the run.
    """
    out = apps.with_columns(
        parse_number_expr("TOTAL_WORKERS_REQUESTED").alias("_requested_f"),
        parse_number_expr("TOTAL_WORKERS_CERTIFIED").alias("_certified_f"),
    )
    req, cert = pl.col("_requested_f"), pl.col("_certified_f")
    bad = out.filter(
        (req.is_null() & (pl.col("case_status") != "rejected"))
        | (req.is_null() & pl.col("TOTAL_WORKERS_REQUESTED").is_not_null())
        | (req < 1)
        | (req % 1 != 0)
        | (cert.is_null() & pl.col("TOTAL_WORKERS_CERTIFIED").is_not_null())
        | (cert < 0)
        | (cert % 1 != 0)
    )
    if bad.height:
        rows = bad.select("year", "CASE_NUMBER", "case_status", *POSITION_COLUMNS)
        raise ValueError(
            "Georgia rows with an unparseable, fractional, negative or missing "
            f"worker count: {rows.to_dicts()}"
        )
    blank = out.filter(req.is_null())
    by_year = dict(blank.group_by("year").len().sort("year").iter_rows())
    if by_year != EXPECTED_REQUESTED_BLANK:
        raise ValueError(
            f"blank TOTAL_WORKERS_REQUESTED by year {by_year}, expected "
            f"{EXPECTED_REQUESTED_BLANK}"
        )
    facts["requested_blank_counted_zero"] = [
        {"fiscal_year": y, "case_number": c, "case_status": s}
        for y, c, s in blank.select("year", "CASE_NUMBER", "case_status")
        .sort("year", "CASE_NUMBER")
        .iter_rows()
    ]
    return out.with_columns(
        req.fill_null(0).cast(pl.Int64).alias("_requested"),
        cert.fill_null(0).cast(pl.Int64).alias("_certified"),
    ).drop("_requested_f", "_certified_f")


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
    logger.info(f"Georgia profile matches the pinned bronze sums: {observed}")


def _soc_key() -> pl.Expr:
    """7-character SOC from SOC_CODE, with the explicit repairs applied first."""
    repaired = pl.col("SOC_CODE").replace(
        {raw: soc for raw, soc in SOC_CODE_REPAIRS.items() if soc is not None}
    )
    return normalize_soc_code_expr(repaired)


def map_soc_occupation(
    apps: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """SOC_CODE -> 7-character SOC -> soc_occupation (named top 5 or `other`)."""
    out = apps.with_columns(_soc_key().alias("_soc"))
    unresolvable = [raw for raw, soc in SOC_CODE_REPAIRS.items() if soc is None]
    bad = out.filter(pl.col("_soc").is_null() & ~pl.col("SOC_CODE").is_in(unresolvable))
    if bad.height:
        raise ValueError(
            f"Georgia SOC_CODE values that do not normalize: "
            f"{bad['SOC_CODE'].unique().to_list()}"
        )
    # An unresolvable code (no detailed SOC) cannot be a named occupation.
    out = out.with_columns(
        pl.when(pl.col("_soc").is_null())
        .then(pl.lit(OTHER))
        .otherwise(pl.col("_soc").replace_strict(SOC_OCCUPATION_CODES, default=OTHER))
        .alias("soc_occupation")
    )
    effective = dict(out.select("SOC_CODE", "soc_occupation").unique().iter_rows())
    manifest.record_categorical(
        "soc_occupation", effective, out["SOC_CODE"], out["soc_occupation"]
    )
    facts["soc_code_repairs"] = [
        {
            "fiscal_year": r["year"],
            "case_number": r["CASE_NUMBER"],
            "case_status": r["case_status"],
            "raw_soc_code": r["SOC_CODE"],
            "soc": SOC_CODE_REPAIRS[r["SOC_CODE"]],
            "soc_occupation": r["soc_occupation"],
        }
        for r in out.filter(pl.col("SOC_CODE").is_in(list(SOC_CODE_REPAIRS)))
        .sort("year", "CASE_NUMBER")
        .iter_rows(named=True)
    ]
    _record_soc_distribution(out, facts)
    return out.drop("_soc")


def _record_soc_distribution(apps: pl.DataFrame, facts: dict) -> None:
    """The full Georgia SOC distribution (so `other` is auditable) + top-5 check."""
    dist = (
        apps.filter(pl.col("_soc").is_not_null())
        .group_by("_soc")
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
    # The ranking that names the five is pinned: its order AND counts (the
    # fifth/sixth margin is 6 positions). A change stops the run for a
    # deliberate re-rank rather than a silently stale enum.
    observed = [
        (s, int(c))
        for s, c in dist.select("_soc", "positions_certified")
        .head(len(EXPECTED_SOC_RANKING))
        .iter_rows()
    ]
    if observed != EXPECTED_SOC_RANKING:
        raise ValueError(
            "The Georgia SOC ranking by positions certified changed: observed top "
            f"{len(EXPECTED_SOC_RANKING)} {observed} != pinned "
            f"{EXPECTED_SOC_RANKING}. Re-rank SOC_OCCUPATION_CODES deliberately "
            "(a renamed enum value is a major version bump) and update the pins."
        )
    fifth, sixth = EXPECTED_SOC_RANKING[4], EXPECTED_SOC_RANKING[5]
    facts["soc_ranking_pinned"] = {
        "top_six": [{"soc": s, "positions_certified": c} for s, c in observed],
        "fifth_sixth_margin": fifth[1] - sixth[1],
        "result": "observed ranking equals the pin (else hard fail)",
    }


def map_nature_of_need(apps: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """NATURE_OF_TEMPORARY_NEED -> nature_of_need (strict; blank stops the run)."""
    raw = pl.col("NATURE_OF_TEMPORARY_NEED")
    blank = apps.filter(raw.is_null() | (raw.str.strip_chars() == ""))
    if blank.height:
        raise ValueError(
            "Georgia applications with no NATURE_OF_TEMPORARY_NEED: "
            f"{blank.select('year', 'CASE_NUMBER').to_dicts()}"
        )
    out = apps.with_columns(
        raw.str.strip_chars().replace_strict(NATURE_OF_NEED_MAP).alias("nature_of_need")
    )
    effective = dict(
        out.select("NATURE_OF_TEMPORARY_NEED", "nature_of_need").unique().iter_rows()
    )
    manifest.record_categorical(
        "nature_of_need",
        effective,
        out["NATURE_OF_TEMPORARY_NEED"],
        out["nature_of_need"],
    )
    return out


def _cap_descriptor() -> pl.Expr:
    """What a row reports about the cap: complete worker counts, else the flag."""
    cs, ce = pl.col("_cap_subject"), pl.col("_cap_exempt")
    both = cs.is_not_null() & ce.is_not_null()
    return (
        pl.when(both)
        .then(
            pl.concat_str(
                pl.lit("counts: subject"),
                pl.when(cs > 0).then(pl.lit(">0")).otherwise(pl.lit("=0")),
                pl.lit(", exempt"),
                pl.when(ce > 0).then(pl.lit(">0")).otherwise(pl.lit("=0")),
            )
        )
        .otherwise(
            pl.concat_str(
                pl.lit("flag: "),
                pl.col(CAP_FLAG).str.strip_chars().fill_null("(blank)"),
            )
        )
    )


def _assert_cap_counts(out: pl.DataFrame) -> None:
    """Counts are non-negative integers; a Y/N flag agrees with complete counts."""
    cs, ce = pl.col("_cap_subject"), pl.col("_cap_exempt")
    bad = out.filter(
        (cs.is_null() & pl.col(CAP_SUBJECT).is_not_null())
        | (ce.is_null() & pl.col(CAP_EXEMPT_COUNT).is_not_null())
        | (cs < 0)
        | (cs % 1 != 0)
        | (ce < 0)
        | (ce % 1 != 0)
    )
    flag = pl.col(CAP_FLAG).str.strip_chars().str.to_uppercase()
    both = cs.is_not_null() & ce.is_not_null()
    clash = out.filter(
        both
        & ((flag.is_in(["Y", "YES"]) & (cs > 0)) | (flag.is_in(["N", "NO"]) & (ce > 0)))
    )
    if bad.height or clash.height:
        rows = pl.concat([bad, clash]).select("year", "CASE_NUMBER", *CAP_COLUMNS)
        raise ValueError(
            f"cap columns unparseable or contradicting the flag: {rows.to_dicts()}"
        )


def map_cap_status(
    apps: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Cap flag / worker counts -> application-level cap_status (strict)."""
    out = apps.with_columns(
        parse_number_expr(CAP_SUBJECT).alias("_cap_subject"),
        parse_number_expr(CAP_EXEMPT_COUNT).alias("_cap_exempt"),
    )
    _assert_cap_counts(out)
    out = out.with_columns(_cap_descriptor().alias("_cap_source"))
    out = out.with_columns(
        pl.col("_cap_source").replace_strict(CAP_STATUS_RULES).alias("cap_status")
    )
    manifest.record_categorical(
        "cap_status",
        dict(out.select("_cap_source", "cap_status").unique().iter_rows()),
        out["_cap_source"],
        out["cap_status"],
    )
    _record_cap_facts(out, facts)
    return out.drop("_cap_subject", "_cap_exempt", "_cap_source")


def _record_cap_facts(out: pl.DataFrame, facts: dict) -> None:
    """Pinned sources per year; worker-level totals; counts off the requested sum."""
    kind = pl.col("_cap_source").str.extract(r"^(counts|flag)", 1)
    unknown = pl.col("cap_status") == UNKNOWN
    src = out.group_by("year").agg(
        (kind == "counts").sum().alias("counts"),
        ((kind == "flag") & ~unknown).sum().alias("flag"),
        unknown.sum().alias("neither"),
    )
    observed = {y: (c, f, n) for y, c, f, n in src.sort("year").iter_rows()}
    if observed != EXPECTED_CAP_SOURCES:
        raise ValueError(
            f"cap-status sources (counts, flag, neither) by year {observed}, "
            f"expected {EXPECTED_CAP_SOURCES}"
        )
    facts["cap_status_sources"] = {
        str(y): dict(zip(["counts", "flag", "neither"], v, strict=True))
        for y, v in observed.items()
    }
    workers = (
        out.filter(kind == "counts")
        .group_by("year", "cap_status")
        .agg(
            pl.len().alias("applications"),
            pl.col("_cap_subject").sum().cast(pl.Int64).alias("cap_subject_workers"),
            pl.col("_cap_exempt").sum().cast(pl.Int64).alias("cap_exempt_workers"),
            pl.col("_requested").sum().alias("positions_requested"),
            pl.col("_certified").sum().alias("positions_certified"),
        )
        .sort("year", "cap_status")
    )
    facts["cap_worker_counts"] = workers.to_dicts()
    facts["cap_counts_not_summing_to_requested"] = (
        out.filter(
            (kind == "counts")
            & (pl.col("_cap_subject") + pl.col("_cap_exempt") != pl.col("_requested"))
        )
        .select(
            pl.col("year").alias("fiscal_year"),
            pl.col("CASE_NUMBER").alias("case_number"),
            pl.col("_cap_subject").cast(pl.Int64).alias("cap_subject_workers"),
            pl.col("_cap_exempt").cast(pl.Int64).alias("cap_exempt_workers"),
            pl.col("_requested").alias("positions_requested"),
            "cap_status",
        )
        .to_dicts()
    )
    facts["cap_unknown"] = (
        out.filter(unknown)
        .select(
            pl.col("year").alias("fiscal_year"),
            pl.col("CASE_NUMBER").alias("case_number"),
            "case_status",
            pl.col("_cap_source").alias("reported"),
        )
        .to_dicts()
    )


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
        pl.col("case_status").unique().sort().alias("statuses"),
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
            "blank_county_statuses": row["statuses"],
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
            "case_status": r["case_status"],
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


def _round(value: float | None, digits: int = 4) -> float | None:
    return round(float(value), digits) if value is not None else None


def note_row_facts(apps: pl.DataFrame, facts: dict) -> None:
    """Row-level facts the quality checks and the prose rely on (asserted)."""
    over = apps.filter(pl.col("_certified") > pl.col("_requested"))
    stray = apps.filter(
        pl.col("case_status").is_in(NON_CERTIFYING_STATUSES)
        & (pl.col("_certified") > 0)
    )
    empty = apps.filter(
        pl.col("case_status").is_in(CERTIFYING_STATUSES) & (pl.col("_certified") < 1)
    )
    if over.height or stray.height or empty.height:
        rows = pl.concat([over, stray, empty]).select(
            "year", "CASE_NUMBER", "case_status", "_requested", "_certified"
        )
        raise ValueError(
            "Georgia rows break an authored invariant (certified > requested, a "
            "non-certification with certified positions, or a certification "
            f"with none): {rows.to_dicts()}"
        )
    partial = apps.filter(pl.col("case_status") == "partially_certified")
    facts["partially_certified_positions"] = {
        "applications": partial.height,
        "certified_fewer_than_requested": partial.filter(
            pl.col("_certified") < pl.col("_requested")
        ).height,
        "certified_all_requested": partial.filter(
            pl.col("_certified") == pl.col("_requested")
        ).height,
    }
    blank = (
        apps.filter(pl.col("TOTAL_WORKERS_CERTIFIED").is_null())
        .group_by("year", "case_status")
        .len()
        .sort("year", "case_status")
    )
    facts["certified_blank_counted_zero"] = [
        {"fiscal_year": y, "case_status": s, "applications": n}
        for y, s, n in blank.iter_rows()
    ]
    other_sites = pl.col("OTHER_WORKSITE_LOCATION").str.strip_chars().str.to_uppercase()
    facts["georgia_additional_worksites"] = {
        "applications": apps.height,
        "other_worksite_location_y": apps.filter(other_sites == "Y").height,
        "other_worksite_location_n": apps.filter(other_sites == "N").height,
        "other_worksite_location_blank_or_other": apps.filter(
            ~other_sites.is_in(["Y", "N"]) | other_sites.is_null()
        ).height,
    }
    facts["georgia_cases_in_more_than_one_year"] = apps.filter(
        pl.col("CASE_NUMBER").is_duplicated()
    )["CASE_NUMBER"].n_unique()
    returned = (
        apps.filter(_case_status_key().str.ends_with("(Returned)"))
        .group_by("year")
        .agg(
            pl.len().alias("applications"),
            pl.col("_certified").sum().alias("positions_certified"),
        )
        .sort("year")
    )
    totals = dict(apps.group_by("year").agg(pl.col("_certified").sum()).iter_rows())
    facts["returned_certifications"] = {
        str(y): {
            "applications": int(n),
            "positions_certified": int(c),
            "share_of_positions_certified": round(c / totals[y], 4),
        }
        for y, n, c in returned.iter_rows()
    }


def nature_of_need_outcomes(apps: pl.DataFrame) -> dict:
    """Per nature_of_need value, over every year: applications and outcomes.

    Feeds the served ``nature_of_need`` description, so a Georgia-specific
    statement about a value (e.g. that none was ever certified) is computed
    from the run, never typed in. Called from ``main`` on the prepared
    applications (not inside ``prepare_applications``, which the sibling
    ``h2b_wage_offers`` shares).
    """
    agg = (
        apps.group_by("nature_of_need")
        .agg(
            pl.len().alias("applications"),
            pl.col("_certified").sum().alias("positions_certified"),
            pl.col("_requested").sum().alias("positions_requested"),
            pl.col("case_status")
            .is_in(CERTIFYING_STATUSES)
            .sum()
            .alias("certifying_applications"),
            pl.col("case_status").unique().sort().alias("case_statuses"),
        )
        .sort("nature_of_need")
    )
    return {
        row["nature_of_need"]: {
            "applications": int(row["applications"]),
            "positions_certified": int(row["positions_certified"]),
            "positions_requested": int(row["positions_requested"]),
            "certifying_applications": int(row["certifying_applications"]),
            "case_statuses": row["case_statuses"],
        }
        for row in agg.iter_rows(named=True)
    }


# =============================================================================
# 6. Gold grains
# =============================================================================


def build_state_rows(apps: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x the four categoricals (+ `all` each), zero-filled."""
    cube = cube_aggregate(apps, ["year"], CATEGORICALS, COUNT_AGGS)
    grid = complete_grid(years, CATEGORICAL_VALUES)
    filled = fill_grid(grid, cube, STATE_KEYS, zero_cols=METRIC_COLUMNS)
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
    filled = fill_grid(grid, agg, NATURAL_KEYS, zero_cols=METRIC_COLUMNS)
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


def georgia_totals() -> dict[int, tuple[int, int, int]]:
    """Pinned Georgia (certified, requested, applications) per fiscal year."""
    return {y: (p[3], p[4], p[2]) for y, p in EXPECTED_FILE_PROFILE.items()}


def assert_gold_totals(gold: pl.DataFrame, gaps: dict) -> None:
    """Hard-fail unless state totals match the pins and counties reconcile."""
    totals = (
        gold.filter(pl.all_horizontal([pl.col(c) == ALL for c in CATEGORICALS]))
        .group_by("year")
        .agg(
            [
                pl.col(m).filter(pl.col("county_fips").is_null()).sum().alias(f"s_{m}")
                for m in METRIC_COLUMNS
            ]
            + [
                pl.col(m)
                .filter(pl.col("county_fips").is_not_null())
                .sum()
                .alias(f"c_{m}")
                for m in METRIC_COLUMNS
            ]
        )
    )
    if sorted(totals["year"].to_list()) != sorted(EXPECTED_FILE_PROFILE):
        raise ValueError(f"gold years {sorted(totals['year'].to_list())} incomplete")
    pins = georgia_totals()
    for row in totals.iter_rows(named=True):
        year = row["year"]
        state = tuple(row[f"s_{m}"] for m in METRIC_COLUMNS)
        if state != pins[year]:
            raise ValueError(
                f"FY{year}: gold state totals {state} != pins {pins[year]}"
            )
        got = tuple(row[f"s_{m}"] - row[f"c_{m}"] for m in METRIC_COLUMNS)
        if got != gaps[year]:
            raise ValueError(
                f"FY{year}: state minus county totals {got} != unplaced {gaps[year]}"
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
        for m in METRIC_COLUMNS
    )
    mismatch = " OR ".join(
        f"t_{m} IS NULL OR p_{m} IS NULL OR t_{m} <> p_{m}" for m in METRIC_COLUMNS
    )
    return {
        "name": f"{axis}_parts_sum_to_all",
        "description": (
            f"State rows: for every year and every ({', '.join(others)}) cell, the "
            f"{axis} = 'all' row equals the sum of its {n_parts} parts exactly, for "
            "all three metrics (each application has exactly one value). "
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
    """State totals pinned to the bronze sums; counties reconcile to the state row."""
    all_cells = ALL_CELLS_SQL
    pins = georgia_totals()
    pin_values = _values_sql(pins)
    gap_values = _values_sql(gaps)
    unplaced_prose = "; ".join(
        f"FY{y}: {c:,} certified, {r:,} requested, {a} application(s)"
        for y, (c, r, a) in sorted(gaps.items())
        if c or r or a
    )
    pin_prose = "; ".join(
        f"FY{y} {c:,} / {r:,} / {a}" for y, (c, r, a) in sorted(pins.items())
    )
    return [
        {
            "name": "state_totals_match_georgia_bronze_sums",
            "description": (
                "The Georgia total (state row, every categorical 'all') equals, "
                "for all three metrics, the sums over DOL's disclosure rows with a "
                "Georgia first worksite measured on the bronze (positions "
                f"certified / requested / applications: {pin_prose}), with no "
                "other year. DOL publishes no Georgia H-2B figure (Georgia is never "
                "in its top-10 states), so the pins are bronze-derived; the "
                "national totals are what the transform checks against DOL's "
                "selected statistics."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.c IS NULL "
                "AS missing, g.c <> e.c OR g.r <> e.r OR g.a <> e.a AS differs "
                f"FROM (VALUES {pin_values}) AS e(year, c, r, a) FULL OUTER JOIN "
                "(SELECT year, num_positions_certified AS c, "
                "num_positions_requested AS r, num_applications AS a FROM {object} "
                f"WHERE county_fips IS NULL AND {all_cells}) AS g "
                "ON e.year = g.year) WHERE extra OR missing OR differs"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_rows_reconcile_to_state_rows",
            "description": (
                "Per year and metric, the state total minus the sum of the 159 "
                "county rows equals the applications no county could be assigned "
                f"to (state grain only) - {unplaced_prose or 'none'} - and 0 in "
                "every other year. Each application is placed once, at its first "
                "worksite."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT g.year, "
                + ", ".join(
                    f"MAX(CASE WHEN g.county_fips IS NULL THEN g.{m} END) - "
                    f"SUM(CASE WHEN g.county_fips IS NOT NULL THEN g.{m} END) AS d_{m}"
                    for m in METRIC_COLUMNS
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
            "name": "certified_within_requested",
            "description": (
                "No cell certifies more positions than it requested: no Georgia "
                "H-2B application in the source certifies more than it requested "
                "(asserted row by row in the transform), so every sum holds too."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                "num_positions_certified > num_positions_requested"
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
                "(the full case_status x soc_occupation x cap_status x "
                f"nature_of_need cross product) and {N_COUNTIES} county rows, one "
                "per Georgia county; a missing row would read as 'not reported', "
                "not zero."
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
                "County rows are annual totals: case_status, soc_occupation, "
                "cap_status and nature_of_need are all 'all' on every county row."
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
        {
            "name": "cap_status_mixed_only_from_fy2024",
            "description": (
                "Era structure of cap_status: before FY"
                f"{CAP_COUNTS_FIRST_YEAR} the form carried only a yes/no cap-exempt "
                "flag per application, so no application can be 'mixed'; the "
                "worker counts that identify mixed applications start in FY"
                f"{CAP_COUNTS_FIRST_YEAR}."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE cap_status = 'mixed' AND "
                f"year < {CAP_COUNTS_FIRST_YEAR} AND num_applications <> 0"
            ),
            "mustBe": 0,
        },
    ]


def _value_checks() -> list[dict]:
    """Row-level facts that survive aggregation into every cell."""
    certifying = ", ".join(f"'{s}'" for s in CERTIFYING_STATUSES)
    non_certifying = ", ".join(f"'{s}'" for s in NON_CERTIFYING_STATUSES)
    merits = ", ".join(
        f"'{s}'" for s in CASE_STATUS_VALUES if s not in (ALL, "rejected")
    )
    return [
        {
            "name": "requested_at_least_applications",
            "description": (
                "Every application with an outcome on the merits (certified, "
                "partially certified, withdrawn, denied) requests at least one "
                "H-2B worker, so num_positions_requested >= num_applications in "
                "those cells. Rejected applications are excluded (and so are 'all' "
                "cells, which contain them): five FY2023 rejected filings left the "
                "requested count blank, counted 0. A cell with no applications "
                "has no positions requested or certified, everywhere."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE (case_status IN "
                f"({merits}) AND num_positions_requested < num_applications) OR "
                "(num_applications = 0 AND (num_positions_requested <> 0 OR "
                "num_positions_certified <> 0))"
            ),
            "mustBe": 0,
        },
        {
            "name": "non_certifications_certify_no_positions",
            "description": (
                "A withdrawn, denied or rejected application certifies no "
                "positions (DOL leaves the certified count blank, counted 0)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE case_status IN "
                f"({non_certifying}) AND num_positions_certified <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "certifications_certify_at_least_one_position",
            "description": (
                "Every certified or partially certified application certifies at "
                "least one position, so num_positions_certified >= "
                "num_applications in those cells."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE case_status IN "
                f"({certifying}) AND num_positions_certified < num_applications"
            ),
            "mustBe": 0,
        },
    ]


def _soc_ranking_check() -> dict:
    """The five named occupations' FY2020-FY2026 totals equal the pinned ranking."""
    named = dict(EXPECTED_SOC_RANKING[: len(SOC_OCCUPATION_CODES)])
    values = ", ".join(
        f"('{SOC_OCCUPATION_CODES[code]}', {n})" for code, n in named.items()
    )
    others = [c for c in CATEGORICALS if c != "soc_occupation"]
    sixth_code, sixth_n = EXPECTED_SOC_RANKING[len(SOC_OCCUPATION_CODES)]
    return {
        "name": "named_occupations_match_pinned_ranking",
        "description": (
            "The five named soc_occupation values are the Georgia top five SOC "
            "codes by positions certified over every published fiscal year: "
            "their state totals (every other categorical 'all'), summed over the "
            "years, equal the pinned ranking exactly - "
            + "; ".join(f"{SOC_OCCUPATION_CODES[c]} {n:,}" for c, n in named.items())
            + f". The sixth code, SOC {sixth_code} ({sixth_n:,}, in 'other'), "
            "trails the fifth by only "
            f"{named[EXPECTED_SOC_RANKING[4][0]] - sixth_n} positions, so the "
            "transform also pins the order and stops on any change."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT e.occ IS NULL AS extra, g.v IS NULL AS "
            f"missing, g.v <> e.v AS differs FROM (VALUES {values}) AS e(occ, v) "
            "FULL OUTER JOIN (SELECT soc_occupation AS occ, "
            "SUM(num_positions_certified) AS v FROM {object} WHERE county_fips IS "
            "NULL AND "
            + " AND ".join(f"{c} = '{ALL}'" for c in others)
            + f" AND soc_occupation NOT IN ('{ALL}', '{OTHER}') GROUP BY "
            "soc_occupation) AS g ON e.occ = g.occ) WHERE extra OR missing OR "
            "differs"
        ),
        "mustBe": 0,
    }


def build_quality_checks(gaps: dict[int, tuple[int, int, int]]) -> list[dict]:
    """The §15b invariants (module docstring)."""
    return [
        *_total_checks(gaps),
        *_structure_checks(),
        *[_partition_check(axis) for axis in CATEGORICALS],
        *_value_checks(),
        _soc_ranking_check(),
    ]


def _fmt_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def _georgia_share_range() -> tuple[float, float]:
    """Georgia's share of national positions certified, lowest and highest year."""
    shares = [
        EXPECTED_FILE_PROFILE[y][3] / DOL_SELECTED_STATISTICS_NATIONAL[y][1]
        for y in EXPECTED_FILE_PROFILE
    ]
    return min(shares), max(shares)


def _coverage_prose(facts: dict) -> str:
    """Fiscal-year basis, the national check, the partial last year, positions."""
    partial = facts["partial"]
    first, last = min(EXPECTED_FILE_PROFILE), max(EXPECTED_FILE_PROFILE)
    lo, hi = _georgia_share_range()
    pdf_gap = "; ".join(
        f"DOL's FY{y} PDF prints {v['pdf_total']:,} applications processed, one "
        f"more than its own outcome rows and the file hold, {v['outcomes']:,}"
        for y, v in DOL_PDF_TOTAL_PROCESSED_DISCREPANCY.items()
    )
    blank_years = "/FY".join(str(y) for y in sorted(EXPECTED_REQUESTED_BLANK))
    return (
        "Federal fiscal years (October 1 - September 30), not calendar years: "
        "`year` is the fiscal year in which DOL's Office of Foreign Labor "
        "Certification issued its final determination on the application (the "
        "decision date), the basis DOL itself reports on. DOL publishes no "
        "Georgia H-2B total: its selected statistics list only the top 10 states, "
        f"and Georgia ({lo:.1%}-{hi:.1%} of national positions certified) is "
        "never among them. The national totals of the same disclosure files - "
        "positions requested, positions certified, and applications by outcome - "
        "match DOL's published H-2B Selected Statistics exactly in every year, "
        f"FY{first}-FY{last} ({pdf_gap}). "
        f"FY{partial['year']} is PARTIAL: it holds decisions through "
        f"{_fmt_date(partial['window_end'])} only (DOL's cumulative Q"
        f"{partial['quarter']} file) and will be replaced when DOL posts the full "
        "year; do not compare it with complete years. No decision is dated "
        f"before {_fmt_date(partial['first_national'])} nationally or "
        f"{_fmt_date(partial['first_georgia'])} in Georgia, so October 2025 is "
        "empty - a gap that falls within the October 1 - November 12, 2025 "
        "federal government shutdown. "
        "Positions certified are job slots DOL approved for temporary foreign "
        "non-agricultural workers, not workers admitted or visas issued: the "
        "employer must still petition USCIS - where cap-subject workers count "
        "against the annual H-2B visa cap - and each worker must obtain a visa, "
        "so fewer may arrive. Each fiscal year counts the determinations issued "
        "in it, as in DOL's own figures. Withdrawn, denied and rejected "
        "applications certify no positions (DOL leaves the count blank, counted "
        "0 here); rejected applications are incomplete filings returned without "
        "a decision on the merits, and "
        f"{sum(EXPECTED_REQUESTED_BLANK.values())} FY{blank_years} rejected "
        "applications left the requested count blank, counted 0."
    )


def _plural(n: int, word: str) -> str:
    return f"{n:,} {word}" + ("" if n == 1 else "s")


def _recovery_prose(facts: dict) -> str:
    """Blank DOL counties: how many, what the ZIP fallback placed, what it left."""
    rec = facts["zip_recovery"]
    blank = sum(r["blank_county_rows"] for r in rec.values())
    if not blank:
        return "DOL names the worksite county on every Georgia application."
    by_year = ", ".join(f"FY{y} {r['blank_county_rows']}" for y, r in rec.items())
    by_address = sum(r["placed_by_address_rows"] for r in rec.values())
    placed = sum(r["recovered_rows"] for r in rec.values())
    placed_pos = sum(r["recovered_positions_certified"] for r in rec.values())
    straddling = sum(r["recovered_in_straddling_zips"] for r in rec.values())
    agree = facts["zip_county_agreement"]
    n_compared = (
        agree["zip_dominant_county_agrees"] + agree["zip_dominant_county_disagrees"]
    )
    text = (
        "DOL left the worksite county blank on "
        f"{_plural(blank, 'Georgia application')} ({by_year}). "
        + (
            f"{by_address} of them are placed by their street address (above); "
            if by_address
            else ""
        )
        + f"{placed} ({_plural(placed_pos, 'position')} certified) are placed in "
        "the county "
        "holding most of the population of their worksite ZIP code (2020 Census); "
        f"{straddling} of them "
        + (
            "sits in a ZIP code that straddles"
            if straddling == 1
            else "sit in ZIP codes that straddle"
        )
        + " a county line. "
        "Where DOL does name "
        "the county (as corrected above), the ZIP's dominant county disagrees "
        "with it on "
        f"{agree['zip_dominant_county_disagrees']} of the {n_compared:,} Georgia "
        f"applications whose ZIP is in the crosswalk "
        f"({agree['disagreement_rate']:.1%}), so a recovered county may be the "
        "neighboring one."
    )
    for year in sorted({u["fiscal_year"] for u in facts["unplaced"]}):
        rows = [u for u in facts["unplaced"] if u["fiscal_year"] == year]
        zips = ", ".join(sorted(u["worksite_postal_code"] for u in rows))
        statuses = "/".join(sorted({u["case_status"] for u in rows}))
        cert = sum(u["positions_certified"] for u in rows)
        req = sum(u["positions_requested"] for u in rows)
        text += (
            f" {_plural(len(rows), f'FY{year} {statuses} application')} could not "
            f"be placed (worksite ZIP {zips}, not a Georgia ZIP in the crosswalk) "
            "and count in the state row only, so that year's county rows sum to "
            f"{_plural(len(rows), 'application')}, "
            f"{_plural(req, 'position')} requested and "
            f"{_plural(cert, 'position')} certified fewer than the state row."
        )
    return text


def _override_prose(facts: dict) -> str:
    """The address rule, then the ZIP-based override, with their counts."""
    return (
        address_placement_prose(facts["address_placement"], "application")
        + " "
        + county_override_prose(
            facts["county_overrides"],
            "application",
            after_address=True,
        )
    )


def _geography_prose(facts: dict) -> str:
    """First-worksite placement, the ZIP recovery and its risk."""
    sites = facts["georgia_additional_worksites"]
    share_multi = sites["other_worksite_location_y"] / sites["applications"]
    first, last = min(EXPECTED_FILE_PROFILE), max(EXPECTED_FILE_PROFILE)
    return (
        "Geography is the application's FIRST worksite (its worksite state, "
        f"county and ZIP). {share_multi:.0%} of the FY{first}-FY{last} Georgia "
        "applications report work at additional worksites (DOL's Appendix A), "
        "which may lie in other counties or states; those sites are not used, so "
        "each application is counted once, where its first worksite is, and an "
        "application whose first worksite is outside Georgia is not counted even "
        "if it also lists Georgia sites. Employer, agent and attorney addresses "
        f"are never used. {_override_prose(facts)} {_recovery_prose(facts)} In "
        "every other year county "
        "rows sum exactly to the state row."
    )


def _cap_prose(facts: dict) -> str:
    """The cap_status era break, stated in plain terms."""
    src = facts["cap_status_sources"]
    old_form_2024 = src[str(CAP_COUNTS_FIRST_YEAR)]["flag"]
    unknown = facts["cap_unknown"]
    unknown_text = (
        "; 'unknown' is "
        + "; ".join(
            f"a FY{u['fiscal_year']} {u['case_status']} application that reports "
            "neither"
            for u in unknown
        )
        if unknown
        else ""
    )
    return (
        "`cap_status` says whether an application's workers count against the "
        "statutory H-2B cap, and its source changes with DOL's form, so the "
        "series breaks in FY"
        f"{CAP_COUNTS_FIRST_YEAR}: through FY{CAP_COUNTS_FIRST_YEAR - 1} it is "
        "the application's single yes/no cap-exempt flag, so every application "
        "is wholly 'cap_subject' or 'cap_exempt' and none can be 'mixed'; from "
        f"FY{CAP_COUNTS_FIRST_YEAR} the form reports how many of the requested "
        "workers are subject to the cap and how many are exempt, and an "
        "application with some of each is 'mixed' (FY"
        f"{CAP_COUNTS_FIRST_YEAR} also includes {old_form_2024} Georgia "
        "applications filed on the older form, classified by their flag)"
        f"{unknown_text}. It is an application-level label: the positions of a "
        "'mixed' application are not split, because DOL reports the "
        "subject/exempt split for requested workers only, not for certified "
        "ones."
    )


def _returned_prose(facts: dict) -> str:
    """The '(Returned)' certifications: what they are, and how many in Georgia."""
    returned = facts["returned_certifications"]
    per_year = "; ".join(
        f"FY{y} {r['applications']} "
        + ("application" if r["applications"] == 1 else "applications")
        + f", {r['positions_certified']:,} positions "
        f"({r['share_of_positions_certified']:.0%})"
        for y, r in returned.items()
    )
    # Files with no "(Returned)" status at all, nationally: returns cannot be
    # told apart there (derived from the national raw-status inventory).
    unlabeled = [
        label
        for label, counts in sorted(facts["case_status_raw_values"].items())
        if not any("(Returned)" in raw for raw in counts)
    ]
    gap = (
        f" DOL's {', '.join(unlabeled)} "
        + ("file carries" if len(unlabeled) == 1 else "files carry")
        + " no '(Returned)' status at all, nationally, so returns cannot be "
        "identified in " + ("that year." if len(unlabeled) == 1 else "those years.")
        if unlabeled
        else ""
    )
    return (
        "`case_status` is the final determination. Certifications DOL marks "
        "'(Returned)' count as certified or partially certified, as in DOL's own "
        "totals, but the employer returned them to DOL: DOL's H-2B guidance "
        "lets an employer return a certification it no longer needs - "
        "typically unused, most often because the H-2B visa cap was reached - "
        "and file the same job again with a later start date (DOL does not "
        "define the label in the record layout; the return procedure is in its "
        "H-2B FAQs, https://www.dol.gov/sites/dolgov/files/ETA/oflc/pdfs/"
        "H-2B_Visa-Cap_FAQs_03.06.2020.pdf, and its H-2B webinars say only an "
        "unused certification may be returned). So the same job slots can be "
        "certified twice. Georgia's returned certifications: "
        f"{per_year}.{gap}"
    )


def _or_join(words: list[str]) -> str:
    """'a', 'a or b', 'a, b or c'."""
    return words[0] if len(words) == 1 else f"{', '.join(words[:-1])} or {words[-1]}"


def _never_certified_need_prose(facts: dict) -> str:
    """A sentence per nature_of_need value no Georgia application got certified.

    Computed from ``nature_of_need_outcomes`` (every year pooled); empty when
    every value certified at least one position.
    """
    first, last = min(EXPECTED_FILE_PROFILE), max(EXPECTED_FILE_PROFILE)
    text = ""
    for value, o in facts["nature_of_need_outcomes"].items():
        if o["positions_certified"] or not o["applications"]:
            continue
        statuses = _or_join([s.replace("_", " ") for s in o["case_statuses"]])
        text += (
            f"No Georgia application stating a{'n' if value[0] in 'aeiou' else ''} "
            f"{value.replace('_', ' ')} need was certified in FY{first}-FY{last}: "
            f"{_plural(o['applications'], 'application')}, "
            + ("all " if o["applications"] > 1 else "")
            + f"{statuses}. "
        )
    return text


def _categorical_prose(facts: dict) -> str:
    """What the other breakdowns mean, and the no-suppression statement."""
    return (
        _returned_prose(facts) + " "
        "`soc_occupation` names the five occupations (SOC codes) with the most "
        "Georgia positions certified over FY2020-FY2026 and groups every other "
        "occupation as 'other'. `nature_of_need` is the application's stated "
        "basis for the temporary need (one-time occurrence, seasonal, peakload, "
        "intermittent), as the employer filed it. County rows are totals only "
        "(every categorical 'all'); the breakdowns are statewide. "
        "No suppression: rows are applications (job orders), not people, so the "
        "domain's county small-cell rule does not apply, small county counts are "
        "published, and every zero is a real zero. Wages and employer identity "
        "are not published here."
    )


def build_limitations(facts: dict) -> str:
    return " ".join(
        [
            _coverage_prose(facts),
            _geography_prose(facts),
            _cap_prose(facts),
            _categorical_prose(facts),
        ]
    )


CONTRACT_DESCRIPTION = (
    "Positions certified by the U.S. Department of Labor for H-2B temporary "
    "non-agricultural workers at Georgia worksites, by federal fiscal year: the "
    "job slots DOL's Office of Foreign Labor Certification (OFLC) approved on "
    "each employer's H-2B application, with the positions requested and the "
    "number of applications decided. Statewide by case outcome, occupation (SOC), "
    "whether the workers are subject to the H-2B visa cap and the employer's "
    "stated nature of the temporary need (seasonal, peakload, one-time "
    "occurrence, intermittent), and by the county of the application's first "
    "worksite. From OFLC's H-2B program disclosure "
    "data, FY2020 through the third quarter of FY2026."
)


def build_columns(facts: dict) -> list[dict]:
    """Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level."""
    partial = facts["partial"]
    soc_list = "; ".join(
        f"'{name}' = SOC {code} {SOC_TITLES[code]}"
        for code, name in SOC_OCCUPATION_CODES.items()
    )
    old_form_2024 = facts["cap_status_sources"][str(CAP_COUNTS_FIRST_YEAR)]["flag"]
    n_unknown = len(facts["cap_unknown"])
    unknown_years = "/".join(
        f"FY{y}" for y in sorted({u["fiscal_year"] for u in facts["cap_unknown"]})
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
            "example": "13121",
            "description": (
                "5-digit FIPS of the county of the application's first worksite. "
                "NULL on statewide rows. "
                + address_column_prose(facts["address_placement"])
                + " "
                + county_override_column_prose(facts["county_overrides"])
                + " Where DOL left the worksite county blank the county comes "
                "from the street address or, failing that, the worksite ZIP code; "
                "applications "
                "with no placeable county count in statewide rows only."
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
                "rejected, or all."
            ),
            "description": (
                "OFLC's final determination on the application: 'certified' "
                "(certified in full), 'partially_certified' (certified only in "
                "part: almost always fewer positions than requested; on a few "
                "applications every requested position is certified for the same "
                "period, and the disclosure data do not say what part was not "
                "certified), 'withdrawn' (by the "
                "employer), 'denied', 'rejected' (an incomplete filing returned "
                "without a decision on the merits); 'all' = every application. "
                "Certifications DOL marks '(Returned)' - returned to DOL unused, "
                "most often because the visa cap was reached - are folded into "
                "their base status, as in DOL's totals. Statewide rows only; "
                "county rows are 'all'."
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
                "Occupation of the job (Standard Occupational Classification; "
                f"O*NET detail codes folded to the SOC): {soc_list}; 'other' = "
                "every other occupation (highway maintenance workers, construction "
                "laborers, dishwashers, amusement attendants, cooks, ...); 'all' = "
                "every occupation. The five named codes hold the most Georgia "
                "positions certified over FY2020-FY2026. Statewide rows only; "
                "county rows are 'all'."
            ),
        },
        {
            "name": "cap_status",
            "type": "string",
            "nullable": False,
            "validValues": CAP_STATUS_VALUES,
            "example": ALL,
            "label": "H-2B Cap Status",
            "short_description": (
                "Whether the application's workers count against the H-2B visa "
                "cap: subject, exempt, mixed, unknown, or all."
            ),
            "description": (
                "Whether the application's H-2B workers are subject to the "
                "statutory annual H-2B visa cap - an application-level label: "
                "'cap_subject' (all subject), 'cap_exempt' (all exempt), 'mixed' "
                "(some of each), 'unknown' (neither reported: "
                f"{n_unknown} {unknown_years} application"
                f"{'' if n_unknown == 1 else 's'}); 'all' = every application. "
                f"The source changes in FY{CAP_COUNTS_FIRST_YEAR}: through "
                f"FY{CAP_COUNTS_FIRST_YEAR - 1} the application's yes/no "
                "CAP_EXEMPT flag (so 'mixed' cannot occur); from "
                f"FY{CAP_COUNTS_FIRST_YEAR} the requested-worker counts "
                "CAP_SUBJECT_WORKERS / CAP_EXEMPT_WORKERS ("
                f"{old_form_2024} FY{CAP_COUNTS_FIRST_YEAR} applications on the "
                "older form use the flag). A mixed application's positions are "
                "not split. Statewide rows only; county rows are 'all'."
            ),
        },
        {
            "name": "nature_of_need",
            "type": "string",
            "nullable": False,
            "validValues": NATURE_OF_NEED_VALUES,
            "example": ALL,
            "label": "Nature of Temporary Need",
            "short_description": (
                "The employer's basis for a temporary need: one-time occurrence, "
                "seasonal, peakload, intermittent, or all."
            ),
            "description": (
                "The basis on which the employer's need for H-2B workers is "
                "temporary, as stated on the application (Form ETA-9142B Section "
                "B, item 7, NATURE_OF_TEMPORARY_NEED; the four standards of 8 CFR "
                "214.2(h)(6)(ii)(B)): 'one_time_occurrence' (a need that has not "
                "arisen before and will not recur), 'seasonal' (tied to a season "
                "or event, recurring each year), 'peakload' (permanent staff "
                "supplemented during a short peak), 'intermittent' (occasional "
                "short-term needs); 'all' = every application. "
                + _never_certified_need_prose(facts)
                + "The employer's claim, which DOL reviews; an "
                "application-level label. Added in version 1.1.0. Statewide rows "
                "only; county rows are 'all'."
            ),
        },
        {
            "name": "num_positions_certified",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 6289,
            "label": "H-2B Positions Certified",
            "short_description": (
                "H-2B non-farm worker positions DOL certified in the fiscal year."
            ),
            "description": (
                "Number of H-2B worker positions OFLC certified on the "
                "applications decided in the fiscal year (sum of "
                "TOTAL_WORKERS_CERTIFIED; blank on withdrawn, denied and rejected "
                "applications, counted 0). Job slots approved, not workers "
                "admitted or visas issued. DOL publishes no Georgia H-2B total; "
                "the national sum of the same field equals DOL's published "
                "positions certified exactly."
            ),
        },
        {
            "name": "num_positions_requested",
            "type": "int64",
            "unit": "count",
            "example": 8484,
            "label": "H-2B Positions Requested",
            "short_description": "H-2B positions the employers requested.",
            "description": (
                "Number of H-2B workers the same applications requested (sum of "
                "TOTAL_WORKERS_REQUESTED, every status; blank on five FY2023 "
                "rejected filings, counted 0). Positions certified divided by "
                "positions requested is the share certified."
            ),
        },
        {
            "name": "num_applications",
            "type": "int64",
            "unit": "count",
            "example": 330,
            "label": "Applications",
            "short_description": "H-2B applications DOL decided in the fiscal year.",
            "description": (
                "Number of H-2B applications (Form ETA-9142B) on which OFLC issued "
                "a final determination (or which were withdrawn or rejected) in "
                "the fiscal year."
            ),
        },
    ]


def emit_contract(facts: dict, gaps: dict[int, tuple[int, int, int]]) -> None:
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="H-2B Non-Agricultural Labor Certifications",
        summary=(
            "H-2B temporary non-farm worker positions the Labor Department "
            "certified for Georgia worksites each fiscal year, by county, "
            "occupation, cap status, nature of need and outcome."
        ),
        description=CONTRACT_DESCRIPTION,
        usage=(
            "Star-schema fact table. State rows (county_fips NULL) carry the full "
            "case_status x soc_occupation x cap_status x nature_of_need cross "
            "product with 'all' totals - filter all four to 'all' for Georgia's "
            "total, and sum a breakdown's non-'all' values only with the other "
            "three fixed. County "
            "rows are totals (every categorical 'all') on a complete 159-county "
            "grid with real zeros. `year` is the federal fiscal year; the last "
            "year is partial; cap_status changes source in FY2024. Read directly "
            "with DuckDB over Parquet."
        ),
        columns=build_columns(facts),
        source=(
            "U.S. Department of Labor, Employment and Training Administration, "
            "Office of Foreign Labor Certification: H-2B program disclosure data "
            "(Performance Data), FY2020-FY2026 Q3"
        ),
        source_url=SOURCE_URL,
        update_frequency="quarterly",
        year_range=(min(EXPECTED_FILE_PROFILE), max(EXPECTED_FILE_PROFILE)),
        limitations=build_limitations(facts),
        quality_checks=build_quality_checks(gaps),
        # No suppression: exempt topic (rows are applications), so every zero
        # is real and no metric is ever NULL.
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        # 1.1.0 (2026-09-25): the nature_of_need categorical (additive).
        version=CONTRACT_VERSION,
        search_aliases={
            "en": [
                "seasonal workers",
                "temporary foreign workers",
                "seasonal work visas",
                "visa cap",
                "landscaping workers",
                "housekeeping workers",
                "meatpacking workers",
                "migrant seasonal workers",
                "immigrant guest workers",
                "labor immigration",
            ],
            "es": [
                "trabajadores temporales",
                "trabajadores extranjeros temporales",
                "visas de temporada",
                "límite de visas",
                "jardinería y paisajismo",
                "trabajadores de limpieza",
                "empacadores de carne",
                "trabajadores migrantes temporales",
                "trabajadores inmigrantes temporales",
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
    appendix = [p.name for p in paths if "APPENDIX" in p.name.upper()]
    if appendix:
        raise ValueError(f"Appendix workbooks matched the main glob: {appendix}")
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
        "national_totals": {},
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
    are carried through for the sibling ``h2b_wage_offers`` topic, which reads
    the same applications with the same county placement; this topic passes
    none.
    """
    apps, files = read_georgia_applications(manifest, facts)
    facts["partial"] = _partial_year_facts(files, facts)
    apps = map_case_status(apps, manifest)
    apps = parse_positions(apps, facts)
    assert_file_profile(apps)
    apps = map_soc_occupation(apps, manifest, facts)
    apps = map_cap_status(apps, manifest, facts)
    apps = map_nature_of_need(apps, manifest)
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
        "georgia_profile_bronze_derived",
        {
            str(y): dict(
                zip(["rows", "positions_certified", "positions_requested"], p[2:])
            )
            for y, p in EXPECTED_FILE_PROFILE.items()
        },
    )
    manifest.add_note(
        "dol_selected_statistics_national_check",
        {
            "pinned": {
                str(y): dict(zip(NATIONAL_KEYS, v, strict=True))
                for y, v in DOL_SELECTED_STATISTICS_NATIONAL.items()
            },
            "pdf_total_processed_discrepancy": {
                str(y): v for y, v in DOL_PDF_TOTAL_PROCESSED_DISCREPANCY.items()
            },
            "result": "bronze national totals equal the PDFs exactly (else hard "
            "fail); DOL's PDFs carry no Georgia H-2B figure",
        },
    )
    manifest.add_note(
        "unplaced_state_only",
        {str(y): dict(zip(METRIC_COLUMNS, g, strict=True)) for y, g in gaps.items()},
    )
    for key in sorted(facts):
        manifest.add_note(key, facts[key])
    manifest.add_note(
        "files_not_read",
        "Appendix A additional-worksite workbooks (7; not additive - per-crew "
        "worker counts overlap and repeat, county empty FY2022-FY2025, no ZIP), "
        "record-layout PDFs (14) and selected-statistics PDFs (7; audit "
        "references, national figures pinned in DOL_SELECTED_STATISTICS_NATIONAL)",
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
    facts["nature_of_need_outcomes"] = nature_of_need_outcomes(apps)
    gaps = unplaced_gaps(apps)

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
    assert_gold_totals(combined, gaps)
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        raise ValueError(f"unexpected NULL-rate spikes: {spikes.details}")
    validate_output(
        combined,
        required_non_null=["year", *CATEGORICALS, *METRIC_COLUMNS, "detail_level"],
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
