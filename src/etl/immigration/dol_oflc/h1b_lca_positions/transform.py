"""Transform DOL OFLC H-1B labor condition applications into a Georgia gold series.

Source: the U.S. Department of Labor, Employment and Training Administration,
Office of Foreign Labor Certification (OFLC) **LCA program disclosure data** -
labor condition applications (Form ETA-9035/9035E) for H-1B, H-1B1 (Chile,
Singapore) and E-3 (Australia) specialty-occupation positions, one row per
application (case), published as quarterly workbooks per federal fiscal year.

Bronze inputs (53 files, ``bronze-data-structure.md``)
------------------------------------------------------
- **Read**: the 25 disclosure workbooks ``LCA_Disclosure_Data_FY####_Q#.xlsx``
  (FY2020-FY2025 Q1-Q4, plus the single year-to-date FY2026 Q3 file). The
  fiscal year and quarter come from the filename only (``FY####_Q#``;
  a disclosure workbook without it is rejected - sheet tabs mislabel years).
- **Collected, not read**: the 7 ``LCA_Worksites`` workbooks
  (``LCA_FY2020_Worksites.xlsx``, ``LCA_Worksites_FY2021.xlsx``,
  ``LCA_Worksites_FY20{22..25}_Q4.xlsx``, ``LCA_Worksites_FY_2026_Q3.xlsx``:
  every worksite of each LCA, not additive - a case's workers repeat at each
  site - and the FY2026 Q3 extract is incomplete), the 14 record-layout PDFs
  and the 7 selected-statistics PDFs (audit references: their national and
  Georgia figures are pinned below).

Reader (topic-local; this is the repo's largest bronze, 3.0 GB)
---------------------------------------------------------------
``_oflc_shared.read_oflc_workbook`` (fastexcel over the declared sheet extent)
is not used: nine workbooks declare 0.56-1.04 M rows for 107-437 k real ones,
and the 250-290 MB workbooks must not be materialized. Each workbook is
streamed ONE AT A TIME through DuckDB ``read_xlsx(all_varchar=true,
stop_at_empty=true)`` (sheet 0 - the only sheet, asserted - by position, never
by name; ``memory_limit`` 3 GB, 2 threads) into an 11-column, all-string,
zstd parquet cached under this package's gitignored
``__pycache__/xlsx_cache/`` (``$H1B_LCA_XLSX_CACHE_DIR`` overrides), keyed by
the workbook's SHA-256 and the projection; the fix loop then re-reads in
seconds. Columns resolve by name after dropping ``-``/``_`` (a missing or
ambiguous column stops the run); the header layout (6 known layouts, 96/97/98
columns) is detected by signature and its width asserted. Dates are Excel
serials under ``all_varchar`` (``parse_excel_date_expr``: 1899-12-30 + days).
``read_bronze_file`` is not used (pandas/openpyxl over these workbooks is what
the structure doc warns against). Read loss = rows DuckDB returned vs rows with
a CASE_NUMBER (never the declared extent), both pinned to the structure doc's
data rows; the declared extents are recorded per file on the manifest.

Measure family (data-cleaning-standards §2a): ONE, the structure doc's SINGLE
TOPIC verdict - an OFLC determination on an LCA. ``num_positions_certified``
(unit count; the topic IS the count of certified job slots, DOL's published
statistic) is the key metric; ``num_positions_requested`` (the same LCAs'
positions) and ``num_applications`` (the rows) are same-event variants. Same
three metric names as ``h2a_certifications`` / ``h2b_certifications``.
Key-metric components (§4c): none - a ``count`` key metric carries no
``metric_component``; no ``share_certified`` column (the ratio of two
published columns). The offered wage (``WAGE_RATE_OF_PAY_FROM``) is a
DIFFERENT measure family under §2a - a price, not a count of job slots: the
key-metric choice between it and positions certified would be arbitrary, the
summary needs "and" ("positions certified and the wage offered"), it covers
only certified LCAs with an annual wage and a median does not sum across a
breakdown, and in this table no serving surface could chart it. It is its own
topic, ``h1b_wage_offers``, which reads these same Georgia LCAs through
``prepare_applications`` (the wage columns are projected here for it and never
aggregated here). DEFERRED, not lost (bronze keeps them): the petition-basis
position split, the H-1B-dependent flag and industry (NAICS). The secondary
worksites are the sibling topic ``h1b_lca_secondary_worksites`` (LCAs whose
first worksite is outside Georgia but that list a Georgia site), which reads
this module's disclosure reader and rules.

Gold shape (topic guidance, Shane 2026-09-23; same shape as H-2A / H-2B)
------------------------------------------------------------------------
- ``year`` = the **federal fiscal year** of ``DECISION_DATE``, from the
  filename; every file's decision dates are asserted inside October 1 -> the
  end of its quarter (``check_decision_date_window``). No ``month``. FY2026 is
  PARTIAL (the cumulative Q3 file: decisions 2025-10-01 -> 2026-06-30; October
  2025 holds 1,459 national / 55 Georgia determinations - the shutdown).
- **state rows** (``county_fips`` NULL): ``year`` x ``case_status`` (5 + ``all``)
  x ``occupation_group`` (6 + ``all``) x ``visa_class`` (4 + ``all``), the full
  cross product (6 x 7 x 5 = 210 cells a year, within the domain budget of
  ~3,000); every empty cell is a real 0.
- **county rows**: the complete 159-county x year grid with every categorical
  pinned to ``all``. Zeros are real. The topic is in
  ``IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`` (rows are
  applications, not people): nothing is suppressed.
- Georgia = ``WORKSITE_STATE == 'GA'`` exactly (the FIRST worksite; DOL's
  state-of-employment basis); a spelled-out/padded variant stops the run.
  Employer, contact, agent, attorney and preparer fields are never read
  (``EMPLOYER_COUNTRY = 'GEORGIA'`` is the country).

Key decisions (each recorded on the manifest)
---------------------------------------------
- **Fiscal year = union of its quarter files, one row per CASE_NUMBER.**
  FY2021 Q2/Q3 and FY2023 Q2 (and FY2026 Q3) are cumulative year-to-date
  extracts; FY2025's slices repeat 1,731 re-determined cases. **Dedup
  tie-break**: the latest ``DECISION_DATE`` wins (the case's final determination
  in the year - DOL's basis); on an equal date the later quarter file wins (the
  newer publication of the same row). Every same-date duplicate is asserted
  identical to the kept row in every read column once SOC/ZIP formatting is
  normalized (FY2021 Q1 omits the ``.00`` SOC suffix; Q3 drops ZIP leading
  zeros), so the tie-break cannot change a counted value. Union -> distinct is
  pinned per year (FY2021 826,305 -> 528,902; FY2023 644,607 -> 543,580; FY2025
  596,552 -> 594,821). No cross-year dedup: a case re-determined in a later
  fiscal year counts in both, as DOL counts it. The gold-level
  ``deduplicate_by_levels(..., sort_col="num_positions_certified")`` runs on
  complete grids and removes nothing.
- **DOL's counting rule** (verified to the unit): positions certified = Σ
  ``TOTAL_WORKER_POSITIONS`` over ``Certified`` rows plus ``Certified -
  Withdrawn`` rows whose ``ORIGINAL_CERT_DATE`` is inside the fiscal year;
  positions requested = Σ over every row except ``Certified - Withdrawn`` rows
  certified in an EARLIER fiscal year; applications = every row.
- **case_status** makes that rule explicit - five values, each inside exactly
  one of DOL's three published buckets: ``certified``, ``certified_withdrawn``
  (certified and withdrawn in this year; DOL: certified),
  ``certified_withdrawn_earlier_year`` (certified in an earlier year, withdrawn
  in this one; DOL: withdrawn; 0 positions), ``withdrawn``, ``denied``. The
  guidance named four buckets; splitting ``Certified - Withdrawn`` by the rule
  keeps both the raw status (``certified_withdrawn`` +
  ``certified_withdrawn_earlier_year`` = the raw count) and DOL's buckets
  reconstructible, and keeps every cell's positions homogeneous.
- **occupation_group**: SOC code -> 7-character SOC (topic-local repairs, then
  a fold of extra suffix groups such as ``15-1132.00.00`` / ``13-1111.0``, then
  the shared ``normalize_soc_code_expr``). ``software_developers`` = 2018
  15-1252 plus its 2010 predecessors 15-1132 and 15-1133 (BLS 2010->2018 SOC
  crosswalk - the files switch vintage during FY2022); every other group is a
  SOC major group, stable across vintages: 15 -> ``other_computer_mathematical``,
  17 -> ``architecture_engineering``, 11 + 13 -> ``management_business_finance``,
  25 + 29 + 31 -> ``education_health``, anything else -> ``other``. Georgia
  codes must be hyphenated with a valid SOC major group or be listed in
  ``SOC_CODE_REPAIRS`` (6 raw values, each classified from its own SOC_TITLE:
  three Excel date auto-conversions of the code, two typos, one NAICS code ->
  ``other``); anything else stops the run.
- **visa_class**: ``VISA_CLASS`` -> ``h1b`` / ``h1b1_chile`` /
  ``h1b1_singapore`` / ``e3_australia`` (strict), asserted 1:1 with the
  CASE_NUMBER prefix (I-200/201/202/203) on every Georgia row.
- **County**: ``WORKSITE_COUNTY`` -> the shared ``normalize_worksite_county_expr``
  (upper-case, strip `` COUNTY``) -> topic-local ``FORSYTHE`` -> Forsyth (43
  FY2020 Q1 rows) and ``GEORGIA`` -> blank (2 rows) -> the shared, fail-closed
  ``add_georgia_county_fips`` (``De Kalb`` resolves via the crosswalk). DOL's
  own county is sometimes impossible for the worksite ZIP (``FULTON`` for a
  Cumming worksite in Forsyth; ``DECATUR`` - the county - for the city of
  Decatur in DeKalb).
  First the worksite street address: ``place_by_address`` looks it up in
  the topic's Census Geocoder bronze (``census_geocoder_worksites.csv``; a
  street line is read from its house number on, past a leading name or unit
  block - ``read_street_line`` - and sent to the geocoder that way);
  where the geocoder matched the same ZIP, house number and street, the
  address's county fills a blank DOL county, and replaces a different one only
  when a second sign agrees - DOL's county holds under 5% of the ZIP's
  residents, or the point lies at least 500 m from DOL's county (2020 TIGER
  boundaries, ``tl_2020_13_county20.zip``) - else DOL's county is kept and
  counted as disputed. An address the geocoder cannot match (or matches in a
  county records contradict) but whose county the county's own records settle
  takes the recorded county whatever DOL wrote: ``ADDRESS_COUNTY_PINS`` (a
  parcel or address point found under the address; mostly office complexes
  near the Fulton / Forsyth / Gwinnett / DeKalb / Cobb lines) or
  ``ADDRESS_SITE_PINS`` (a landmark site's parcel found by owner name or map
  location and corroborated by an independent source: the Qcells plant, CNN
  Center, Emory University Hospital). Counts
  pinned (``EXPECTED_ADDRESS_PLACEMENT``), every replacement on the manifest
  (``address_placement``). Then, for the rows the address did not settle,
  ``override_certain_county_conflicts`` (Shane,
  2026-09-24: override only when certain; the same rule as the H-2A and H-2B
  topics) replaces it with the ZIP's county only when the stated county has
  no 2020 population in the ZIP, at least 99% of the ZIP lives in one county,
  and the worksite city is the ZIP's USPS name or a Census place in that
  county (and not also one in the stated county - so Atlanta, in Fulton and
  DeKalb, never overrules either); every override and every "known conflict"
  left as stated is on the manifest (``county_overrides``) and the per-year
  counts are pinned (``EXPECTED_COUNTY_OVERRIDES``). Positions only move
  between Georgia counties, so state totals cannot change. A blank
  county - most Georgia rows of the FY2025 Q4 file (3,673 of its 4,341;
  decided 2025-07-01 -> 09-30) plus 3 FY2020 rows - is placed by its street
  address where certain or pinned (2,690), else goes through the shared
  ``recover_county_from_zip`` (the ZIP's population-dominant county, 2020
  Census crosswalk): 967 recovered, 19 FY2025 rows unplaceable (no certain
  address, and a ZIP that is not a Georgia ZCTA) count at state grain only.
  Pinned per year
  (``EXPECTED_ZIP_RECOVERY``). The misassignment risk is measured in-run
  (``zip_county_agreement``, against the certain street-address county) and
  stated in ``limitations``.
- **§4b**: no masks - wages are not aggregated here (``h1b_wage_offers``
  applies its own bounds), and positions are asserted integer
  >= 1 on every row (national and Georgia).

Reuse of ``_oflc_shared.py``
---------------------------
Used: ``FiscalYearFile`` + ``check_decision_date_window`` +
``fiscal_year_window`` (window per file, through its quarter), the county
chain (``normalize_worksite_county_expr``, ``add_georgia_county_fips``), the
certain-only override (``override_certain_county_conflicts``,
``county_override_counts`` / ``_facts`` / ``_prose`` /
``_column_prose``), the
ZIP fallback (``recover_county_from_zip``, ``load_zip_county_lookup``,
``normalize_zip5_expr``), ``normalize_soc_code_expr``,
``parse_excel_date_expr``, ``parse_number_expr``, ``MissingColumnError``.
Local, because H-1B differs: the fiscal year is the UNION of quarter files
(``select_fiscal_year_files`` refuses two files per year by design); the
DuckDB-to-cached-parquet reader (``read_oflc_workbook`` would materialize the
declared extents); the stricter SOC parse (the shared normalizer accepts a
hyphen-less 6-digit number, and ``409743`` - an Excel date - would read as
"40-9743"); the ``FORSYTHE`` / ``GEORGIA`` county spellings (topic-local by
instruction; the shared map is not edited).

Quality checks (§15b), authored in ``build_quality_checks``: state totals pinned
(positions certified = DOL's published Georgia figure FY2020-FY2025, and the
bronze rule sums for requested / applications / FY2026); the case_status parts
reproduce the raw status counts and the Certified-only position sum; county
rows reconcile to the state row up to the pinned unplaceable amounts; complete
grids (210 state + 159 county rows a year, county categoricals ``all``) and no
year gaps; metrics never NULL; each categorical's parts sum to its ``all``
(all three metrics); certified LCAs certify every position requested (no
partial certification); non-certifications and earlier-year withdrawals count
no positions certified, and the latter none requested; requested >=
applications where positions count; no applications <=> no positions;
certified <= requested everywhere.

Parse assertions (hard failures): per file - data rows, the four status
counts, Σ positions, Georgia rows / positions / blank counties
(``EXPECTED_FILE_PROFILE``), the slice-vs-cumulative classification, unique
CASE_NUMBERs, integer positions >= 1, parseable dates, ORIGINAL_CERT_DATE on
every Certified - Withdrawn row; per year - union -> distinct, the NATIONAL rule
figures (``EXPECTED_NATIONAL_RULE``; DOL's PDFs are recorded beside them with
the FY2023 +7 / FY2025 +2 residuals), the Georgia profile
(``EXPECTED_GEORGIA``) and DOL's published Georgia figure; the ZIP recovery;
the county overrides and known conflicts (``EXPECTED_COUNTY_OVERRIDES``).

Usage:
    uv run python -m src.etl.immigration.dol_oflc.h1b_lca_positions.transform
"""

from __future__ import annotations

import gc
import hashlib
import json
import logging
import os
import re
import time
import zipfile
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import duckdb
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
    MissingColumnError,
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
    fiscal_year_window,
    geocode_county_distances,
    load_worksite_geocodes,
    load_zip_county_lookup,
    normalize_soc_code_expr,
    normalize_worksite_county_expr,
    normalize_zip5_expr,
    override_certain_county_conflicts,
    parse_excel_date_expr,
    parse_number_expr,
    place_by_certain_address,
    recover_county_from_zip,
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

TOPIC = "h1b_lca_positions"
BRONZE_DIR = Path("data/bronze/immigration/dol_oflc/h1b_lca_positions")
GOLD_DIR = Path("data/gold/immigration/h1b_lca_positions")
SOURCE_URL = "https://www.dol.gov/agencies/eta/foreign-labor/performance"

# The 25 disclosure workbooks are read; the 7 LCA_Worksites workbooks and the
# 21 PDFs are collected, not read (module docstring). The fiscal year and
# quarter come from the filename only - sheet tabs mislabel the year.
DISCLOSURE_FILENAME_RE = re.compile(r"^LCA_Disclosure_Data_FY(\d{4})_Q([1-4])\.xlsx$")
DISCLOSURE_GLOB = "LCA_Disclosure*.xlsx"
WORKSITES_GLOB = "LCA_*Worksites*.xlsx"

GEORGIA = "GA"  # WORKSITE_STATE is a 2-letter code in the disclosure file

# Workbook -> parquet cache: one projected, all-string parquet per workbook,
# keyed by the workbook's SHA-256 and the projection, so the fix loop re-reads
# in seconds. Gitignored (under __pycache__/); never written into bronze.
CACHE_ENV_VAR = "H1B_LCA_XLSX_CACHE_DIR"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parent / "__pycache__" / "xlsx_cache"
CACHE_FORMAT_VERSION = "1"
# DuckDB streams one workbook at a time within this budget (a 290 MB workbook
# converts in well under 1 GB); never two conversions at once.
DUCKDB_MEMORY_LIMIT = "3GB"
DUCKDB_THREADS = 2

# The only columns read. No employer, contact, attorney or agent field is
# projected, so none can reach gold. The wage columns (WAGE_COLUMNS) are read
# for the sibling topic h1b_wage_offers, which calls prepare_applications with
# extra_columns; this topic never aggregates them. The worksite street address
# is read only to look up its Census geocode (``place_by_address``) and is
# dropped with the other identifiers before gold. Header names are
# matched after upper-casing and dropping every non-alphanumeric character, so
# a `-`/`_` respelling between releases (the H-1B dependent flag is spelled
# three ways) still resolves; every column must resolve exactly once.
WORKSITE_STREET_COL = "WORKSITE_ADDRESS1"
WAGE_COLUMNS: list[str] = [
    "WAGE_RATE_OF_PAY_FROM",
    "WAGE_UNIT_OF_PAY",
    "PREVAILING_WAGE",
    "PW_UNIT_OF_PAY",
]
READ_COLUMNS: list[str] = [
    "CASE_NUMBER",
    "CASE_STATUS",
    "DECISION_DATE",
    "ORIGINAL_CERT_DATE",
    "VISA_CLASS",
    "SOC_CODE",
    "TOTAL_WORKER_POSITIONS",
    WORKSITE_STREET_COL,
    "WORKSITE_CITY",
    "WORKSITE_COUNTY",
    "WORKSITE_STATE",
    "WORKSITE_POSTAL_CODE",
    *WAGE_COLUMNS,
]
PROJECTION_TAG = hashlib.sha256(
    json.dumps([CACHE_FORMAT_VERSION, READ_COLUMNS]).encode()
).hexdigest()[:10]

# Header layouts (structure doc "Eras"), most specific first. Only spellings of
# unread columns change between them, so the layout routes nothing; an unknown
# layout, or a width that does not match its layout, stops the run.
ERA_SIGNATURES: dict[str, list[str]] = {
    "layout_98_lawfirm_fein": ["LAWFIRM_BUSINESS_FEIN", "EMPLOYER_FEIN"],
    "layout_97_employer_fein_h-1b": ["EMPLOYER_FEIN", "H-1B_DEPENDENT"],
    "layout_97_employer_fein": ["EMPLOYER_FEIN", "H_1B_DEPENDENT"],
    "layout_96_h_1b_dependent": ["H_1B_DEPENDENT"],
    "layout_96_h1b_dependent": ["H1B_DEPENDENT", "EMPLOYER_POC_ADDRESS_1"],
    "layout_96_h-1b_dependent": ["H-1B_DEPENDENT", "EMPLOYER_POC_ADDRESS1"],
}
ERA_WIDTH: dict[str, int] = {
    "layout_98_lawfirm_fein": 98,
    "layout_97_employer_fein_h-1b": 97,
    "layout_97_employer_fein": 97,
    "layout_96_h_1b_dependent": 96,
    "layout_96_h1b_dependent": 96,
    "layout_96_h-1b_dependent": 96,
}

# -----------------------------------------------------------------------------
# Parse assertions, measured on the bronze (structure doc tables). A mismatch
# stops the run.
# -----------------------------------------------------------------------------

# Per disclosure file (fiscal year, quarter) -> (data rows, Certified,
# Certified - Withdrawn, Withdrawn, Denied, Σ TOTAL_WORKER_POSITIONS over all
# rows, Georgia rows, Georgia Σ positions over Certified + Certified -
# Withdrawn rows, Georgia rows with no WORKSITE_COUNTY). Before any dedup.
EXPECTED_FILE_PROFILE: dict[tuple[int, int], tuple[int, ...]] = {
    (2020, 1): (112_017, 104_216, 5_261, 1_812, 728, 163_530, 3_949, 4_662, 0),
    (2020, 2): (157_173, 150_011, 2_884, 3_092, 1_186, 276_593, 5_225, 6_760, 1),
    (2020, 3): (190_749, 181_172, 4_331, 3_649, 1_597, 278_705, 6_440, 9_134, 0),
    (2020, 4): (117_395, 110_222, 4_262, 2_439, 472, 160_657, 4_000, 4_435, 0),
    (2021, 1): (80_622, 75_064, 3_333, 1_723, 502, 204_787, 2_730, 3_735, 0),
    (2021, 2): (213_481, 199_971, 8_055, 4_280, 1_175, 517_722, 6_958, 10_180, 0),
    (2021, 3): (405_626, 381_037, 14_812, 7_602, 2_175, 857_243, 13_902, 21_161, 0),
    (2021, 4): (126_576, 116_297, 7_419, 2_343, 517, 214_261, 4_543, 6_349, 0),
    (2022, 1): (120_306, 109_771, 8_017, 2_068, 450, 220_758, 4_464, 6_298, 0),
    (2022, 2): (151_603, 140_408, 7_613, 2_814, 768, 305_548, 5_241, 7_471, 0),
    (2022, 3): (235_530, 220_832, 8_917, 4_349, 1_432, 379_577, 9_380, 13_284, 0),
    (2022, 4): (118_645, 105_210, 10_789, 2_200, 446, 179_309, 4_356, 5_134, 0),
    (2023, 1): (98_735, 88_021, 8_475, 1_847, 392, 182_434, 3_572, 4_127, 0),
    (2023, 2): (231_544, 210_262, 16_232, 4_120, 930, 496_525, 8_051, 10_033, 0),
    (2023, 3): (186_389, 174_127, 7_868, 3_243, 1_151, 276_130, 8_162, 9_429, 0),
    (2023, 4): (127_939, 115_849, 9_382, 2_165, 543, 196_678, 5_089, 6_622, 0),
    (2024, 1): (99_692, 87_417, 9_724, 1_652, 899, 156_896, 4_097, 4_651, 0),
    (2024, 2): (123_978, 114_141, 6_620, 2_160, 1_057, 218_738, 4_597, 6_028, 0),
    (2024, 3): (216_470, 203_176, 7_895, 3_439, 1_960, 303_665, 9_156, 10_603, 0),
    (2024, 4): (120_897, 110_162, 8_313, 1_880, 542, 152_170, 4_796, 5_223, 0),
    (2025, 1): (107_414, 98_749, 6_610, 1_614, 441, 176_463, 4_206, 5_527, 0),
    (2025, 2): (132_133, 122_547, 6_781, 2_008, 797, 242_466, 4_736, 6_298, 0),
    (2025, 3): (238_425, 224_127, 8_611, 4_045, 1_642, 360_939, 9_027, 10_095, 0),
    (2025, 4): (118_580, 106_613, 9_082, 1_844, 1_041, 182_988, 4_341, 5_696, 3_673),
    (2026, 3): (437_496, 401_412, 26_303, 7_224, 2_557, 863_076, 15_406, 17_894, 0),
}
FILE_PROFILE_KEYS = [
    "rows",
    "certified",
    "certified_withdrawn",
    "withdrawn",
    "denied",
    "positions_all_rows",
    "georgia_rows",
    "georgia_positions_certified_or_certified_withdrawn",
    "georgia_county_blank",
]
# Cumulative year-to-date extracts (their decisions start before their own
# quarter); every other quarter file is a slice of its quarter.
EXPECTED_CUMULATIVE_FILES: set[tuple[int, int]] = {
    (2021, 2),
    (2021, 3),
    (2023, 2),
    (2026, 3),
}

# Per fiscal year: quarter-file union rows -> distinct CASE_NUMBERs.
EXPECTED_UNION_DISTINCT: dict[int, tuple[int, int]] = {
    2020: (577_334, 577_334),
    2021: (826_305, 528_902),
    2022: (626_084, 626_084),
    2023: (644_607, 543_580),
    2024: (561_037, 561_037),
    2025: (596_552, 594_821),
    2026: (437_496, 437_496),
}

# NATIONAL figures reproduced by DOL's rule on the deduplicated year (the
# structure doc's "(rule)" columns): applications, certified applications,
# denied, withdrawn, positions certified, positions requested. Pinned exactly.
NATIONAL_KEYS = [
    "applications",
    "certified",
    "denied",
    "withdrawn",
    "positions_certified",
    "positions_requested",
]
EXPECTED_NATIONAL_RULE: dict[int, tuple[int, int, int, int, int, int]] = {
    2020: (577_334, 558_626, 3_983, 14_725, 857_386, 875_553),
    2021: (528_902, 507_235, 2_692, 18_975, 1_027_735, 1_045_621),
    2022: (626_084, 590_326, 3_096, 32_662, 1_041_124, 1_060_690),
    2023: (543_580, 508_103, 2_624, 32_853, 925_194, 942_020),
    2024: (561_037, 524_612, 4_458, 31_967, 790_845, 808_091),
    2025: (594_821, 561_507, 3_921, 29_393, 910_970, 934_673),
    2026: (437_496, 409_668, 2_557, 25_271, 830_710, 844_209),
}
# DOL OFLC "LCA (H-1B, H-1B1, and E-3) ... Selected Statistics" PDFs, fiscal-year
# column (FY2026 = Q3, October 1, 2025 - June 30, 2026), same keys. Recorded, not
# enforced: FY2023 (+7) and FY2025 (+2) differ from the rule's reproduction by
# re-determined cases DOL keeps and the CASE_NUMBER dedup discards.
DOL_SELECTED_STATISTICS_NATIONAL: dict[int, tuple[int, int, int, int, int, int]] = {
    2020: (577_334, 558_626, 3_983, 14_725, 857_386, 875_553),
    2021: (528_902, 507_235, 2_692, 18_975, 1_027_735, 1_045_621),
    2022: (626_084, 590_326, 3_096, 32_662, 1_041_124, 1_060_690),
    2023: (543_573, 508_096, 2_624, 32_853, 925_187, 942_013),
    2024: (561_037, 524_612, 4_458, 31_967, 790_845, 808_091),
    2025: (594_819, 561_505, 3_921, 29_393, 910_968, 934_671),
    2026: (437_496, 409_668, 2_557, 25_271, 830_710, 844_209),
}
# DOL's published "positions certified" for Georgia (top-10 states of
# employment). FY2026 Q3 does not list Georgia (outside the top 10; the 10th
# state, Utah, has 17,628).
DOL_SELECTED_STATISTICS_GA_CERTIFIED: dict[int, int] = {
    2020: 24_849,
    2021: 26_770,
    2022: 31_395,
    2023: 25_259,
    2024: 25_706,
    2025: 26_301,
}

# GEORGIA per fiscal year (deduplicated; structure doc "Georgia by fiscal
# year"): rows, Certified, Certified - Withdrawn, Withdrawn, Denied, positions
# certified (DOL rule), Σ positions Certified only, Σ positions Certified + all
# Certified - Withdrawn, positions requested (DOL rule), blank WORKSITE_COUNTY.
GEORGIA_KEYS = [
    "rows",
    "certified",
    "certified_withdrawn",
    "withdrawn",
    "denied",
    "positions_certified",
    "positions_certified_status_only",
    "positions_certified_or_certified_withdrawn",
    "positions_requested",
    "county_blank",
]
EXPECTED_GEORGIA: dict[int, tuple[int, ...]] = {
    2020: (19_614, 18_626, 531, 352, 105, 24_849, 24_334, 24_991, 25_390, 1),
    2021: (18_349, 17_299, 651, 328, 71, 26_770, 26_046, 27_101, 27_251, 0),
    2022: (23_441, 21_781, 1_079, 452, 129, 31_395, 30_916, 32_187, 32_073, 0),
    2023: (21_223, 19_580, 1_107, 434, 102, 25_259, 24_881, 26_005, 25_853, 0),
    2024: (22_646, 20_925, 1_178, 392, 151, 25_706, 25_305, 26_505, 26_282, 0),
    2025: (22_251, 20_797, 997, 360, 97, 26_301, 25_262, 26_963, 26_831, 3_673),
    2026: (15_406, 14_246, 806, 285, 69, 17_316, 17_082, 17_894, 17_713, 0),
}
FISCAL_YEARS: list[int] = sorted(EXPECTED_GEORGIA)
PARTIAL_YEAR = 2026  # FY2026 = the cumulative Q3 file only

# Georgia county placement: year -> (Georgia rows with no usable
# WORKSITE_COUNTY, rows placed by their street address, rows recovered from the
# ZIP, rows left unplaceable). ``place_by_address`` runs first, so the ZIP only
# fills what the address could not. Every other year is (0, 0, 0, 0). FY2020:
# the 2 FY2020 Q1 rows whose county is "GEORGIA" and 1 FY2020 Q2 blank.
# FY2025: 3,673 of the Q4 file's 4,341 Georgia rows (decided 2025-07-01 ->
# 09-30); the 15 unplaceable have no certain address match and carry a ZIP that
# is not a Georgia ZCTA (out-of-state, invalid, or a PO-box/unique ZIP) - the
# structure doc's 3,650 + 23, less the 8 of those 23 the address places.
# 2026-09-26: 93 FY2025 blanks at addresses pinned by property records
# (ADDRESS_COUNTY_PINS) moved from the ZIP recovery to the address.
# 2026-09-27: 148 more FY2025 blanks placed by the address - 42 by the street
# parser (read_street_line), 106 by the new pins (97 at 2900 Westside Pkwy, 4
# at 1932 Wynnton Rd, 4 at 1364 Clifton Rd, 1 at the Qcells plant) - so the ZIP
# recovers 144 fewer and 4 fewer are unplaceable: the 1932 Wynnton Rd rows,
# whose ZIP 31999 is Aflac's own (not a ZCTA), now in Muscogee.
EXPECTED_ZIP_RECOVERY: dict[int, tuple[int, int, int, int]] = {
    2020: (3, 1, 2, 0),
    2025: (3_673, 2_837, 821, 15),
}

# County from the worksite street address (``place_by_address``; Shane,
# 2026-09-24: correct a county whenever the right one is certain): year ->
# (LCAs whose DOL county the address replaced, blank counties it filled, DOL
# counties it confirmed, DOL counties it disputes but cannot overturn alone,
# LCAs with no certain match). A drift - new bronze, or a re-geocoded
# address - stops the run. 2026-09-26: the six LCAs at the Eatonton plant (110
# Industrial Blvd, ZIP 31024; FY2020 1, FY2023 1, FY2025 2, FY2026 2) moved from
# overridden to uncertain when their geocode - on Gray's Industrial Blvd, in
# Jones - joined ADDRESS_GEOCODE_EXCLUSIONS; DOL's Putnam now stands. Then three
# disputed LCAs in ZIP 30337 (FY2020 4849 and FY2026 4820 Massachusetts Blvd,
# FY2024 2077 Convention Center Concourse) moved from DOL's Fulton to Clayton
# when Clayton's parcel records joined ADDRESS_GEOCODE_CONFIRMATIONS. Later that
# day ADDRESS_COUNTY_PINS settled 5,526 LCAs at addresses the geocoder cannot
# match (or matches in a county the records contradict) that county tax-parcel
# records place (2,036 moved from DOL's county, 93 blanks filled, 3,397 DOL
# counties confirmed; 5,523 had been uncertain), and the records lists began
# reading a street after a leading name or suite (records_street_core): the
# other 3 are a "#400 1725 Windward Concourse" spelling whose certain Fulton
# geocode the exclusion now also sets aside (DOL's Fulton had been confirmed),
# and 7 disputed LCAs at 4080 McGinnis Ferry Rd ("Mc Ginnis" and "Suite 1305
# 4080 ..." spellings) took the Forsyth county the records confirm.
# 2026-09-27: 4,830 more formerly uncertain LCAs settled. 2,584 by the street
# parser (read_street_line: a line read past a leading name, unit block, list
# marker or glued house number; geocoder_street sent the rewritten lines to the
# geocoder, 534 new geocode rows), now certain matches: 2,381 confirm DOL's
# county, 150 move, 42 fill a blank, 11 dispute. 2,246 by pins: ADDRESS_SITE_PINS
# (the Qcells plant, CNN Center, Emory University Hospital: county parcels filed
# under another address), the landmark ADDRESS_COUNTY_PINS entries (6655 Town
# Square, 2900 Westside Pkwy, 1001 Garden View Dr, 40 Technology Pkwy S, 1932
# Wynnton Rd) and 4 rows at older pins the parser now reaches (McGinnis Village
# "Ste106", Deerfield Crossing "Apartment", 6205-B Peachtree Dunwoody): 77
# moved, 106 placed, 2,063 confirmed.
# 2026-09-27 (follow-up): ADDRESS_COUNTY_PINS put 1465 Sullivan Rd, 30337, in
# Clayton (Clayton's address point on the airport's parcel; Fulton's Sullivan Rd
# runs 2144-2888). The two "1465B" LCAs (FY2020, FY2025), disputed, take the
# certain Clayton geocode the pin confirms; the 14 "1465-B" / "1465 B" LCAs,
# uncertain, are pinned: 13 move from DOL's Fulton, 1 (FY2020) confirms DOL's
# Clayton. 15 moved, 1 confirmed; 2 fewer disputed, 14 fewer uncertain.
EXPECTED_ADDRESS_PLACEMENT: dict[int, tuple[int, int, int, int, int]] = {
    2020: (1_229, 1, 14_272, 55, 4_057),
    2021: (1_219, 0, 13_492, 64, 3_574),
    2022: (1_739, 0, 17_053, 92, 4_557),
    2023: (1_578, 0, 15_277, 103, 4_265),
    2024: (1_793, 0, 15_670, 121, 5_062),
    2025: (1_219, 2_837, 13_080, 71, 5_044),
    2026: (827, 0, 10_974, 69, 3_536),
}

# Certain-only county overrides (``override_certain_county_conflicts``; Shane,
# 2026-09-24): year -> (LCAs whose impossible WORKSITE_COUNTY is replaced by the
# ZIP's county, "known conflicts" - an impossible county kept as stated because
# the ZIP straddles a county line, the city does not confirm the ZIP, or the
# city - mostly Atlanta - lies on both sides). A drift stops the run.
# 2026-09-26: rows at addresses pinned by property records are settled before
# this rule runs, so 1 FY2024 override and 90 known conflicts left it.
# 2026-09-27: the parser and the new pins settle more rows before it: 23 fewer
# ZIP overrides and 55 fewer known conflicts. Later that day the 1465 Sullivan
# Rd pin settled one FY2020 known conflict: DOL's Clayton at "1465-B Sullivan
# Road", impossible for ZIP 30337 on residents alone, which the pin confirms.
EXPECTED_COUNTY_OVERRIDES: dict[int, tuple[int, int]] = {
    2020: (15, 58),
    2021: (8, 60),
    2022: (11, 60),
    2023: (14, 62),
    2024: (14, 50),
    2025: (12, 53),
    2026: (14, 44),
}

# =============================================================================
# 2. Normalization maps
# =============================================================================

CW = "Certified - Withdrawn"
RAW_STATUSES = ["Certified", CW, "Withdrawn", "Denied"]

# case_status is keyed on a descriptor of the raw status plus, for Certified -
# Withdrawn, DOL's original-certification rule: a case certified inside this
# fiscal year (ORIGINAL_CERT_DATE on or after October 1) is counted CERTIFIED
# by DOL; one certified in an earlier fiscal year is counted WITHDRAWN and its
# positions in neither total (they were counted in the year of certification).
CW_THIS_YEAR = f"{CW} | certified in this fiscal year"
CW_EARLIER_YEAR = f"{CW} | certified in an earlier fiscal year"
CASE_STATUS_RULES: dict[str, str] = {
    "Certified": "certified",
    CW_THIS_YEAR: "certified_withdrawn",
    CW_EARLIER_YEAR: "certified_withdrawn_earlier_year",
    "Withdrawn": "withdrawn",
    "Denied": "denied",
}
CASE_STATUS_VALUES: list[str] = [ALL, *CASE_STATUS_RULES.values()]
# Each gold value lies inside exactly one of DOL's three published buckets, so
# DOL's certified / withdrawn / denied application counts are sums of values.
DOL_BUCKET: dict[str, str] = {
    "certified": "certified",
    "certified_withdrawn": "certified",
    "certified_withdrawn_earlier_year": "withdrawn",
    "withdrawn": "withdrawn",
    "denied": "denied",
}
CERTIFYING_STATUSES = [s for s, b in DOL_BUCKET.items() if b == "certified"]
NON_CERTIFYING_STATUSES = [s for s, b in DOL_BUCKET.items() if b != "certified"]
# Statuses whose positions count as requested (all but the earlier-year
# certifications withdrawn this year).
REQUESTING_STATUSES = [
    s for s in CASE_STATUS_RULES.values() if s != "certified_withdrawn_earlier_year"
]

# occupation_group: SOC codes appear in the 2010 SOC through FY2022 and in the
# 2018 SOC from FY2022 (both in the FY2022 files). Software developers are the
# one group whose codes changed: 2010 15-1132 (Software Developers,
# Applications) and 15-1133 (Software Developers, Systems Software) became 2018
# 15-1252 (Software Developers) - BLS's 2010-to-2018 SOC crosswalk. Every other
# group is a SOC major group (2 digits), which is stable across the two
# vintages for these occupations, so no further crosswalk is needed.
SOC_2010_TO_2018_SOFTWARE_DEVELOPERS: dict[str, str] = {
    "15-1132": "15-1252",
    "15-1133": "15-1252",
    "15-1252": "15-1252",
}
SOFTWARE_DEVELOPERS = "software_developers"
OTHER = "other"
MAJOR_GROUP_OCCUPATION: dict[str, str] = {
    "15": "other_computer_mathematical",  # Computer and Mathematical
    "17": "architecture_engineering",  # Architecture and Engineering
    "11": "management_business_finance",  # Management
    "13": "management_business_finance",  # Business and Financial Operations
    "25": "education_health",  # Educational Instruction and Library
    "29": "education_health",  # Healthcare Practitioners and Technical
    "31": "education_health",  # Healthcare Support
}
OCCUPATION_GROUP_VALUES: list[str] = [
    ALL,
    SOFTWARE_DEVELOPERS,
    "other_computer_mathematical",
    "architecture_engineering",
    "management_business_finance",
    "education_health",
    OTHER,
]
# Extra suffix groups ("15-1132.00.00", "13-1111.0", "15-1199.02.00",
# "15-2041.1" - float and doubled renderings, 20 raw forms on Georgia rows) are
# folded to the 7-character SOC before the shared normalizer runs.
SOC_EXTRA_SUFFIX_RE = r"^(\d{2}-\d{4})(?:\.\d+)+$"
# Georgia raw SOC codes that are not SOC codes, with the SOC each stands for -
# evidence: the row's own SOC_TITLE (spot-read from bronze). Three are Excel
# date auto-conversions of the code ("11-2021" read as November 2021 = serial
# 44501; "11-9041" = 2608503; "11-3021" = 409743). None = no occupation can
# be recovered -> occupation_group 'other'. Any other Georgia value that is not
# a hyphenated SOC with a valid major group stops the run (the shared
# normalizer alone would read "409743" as "40-9743").
SOC_CODE_REPAIRS: dict[str, str | None] = {
    # FY2022 Q3, 3 certified LCAs; SOC_TITLE "Marketing Managers".
    "44501": "11-2021",
    # FY2022 Q4, 1 certified LCA; "Architectural and Engineering Managers".
    "2608503": "11-9041",
    # FY2022 Q1, 2 certified LCAs; "Computer and Information Systems Managers".
    "409743": "11-3021",
    # FY2025 Q1, 1 certified LCA; "Software Developers" (major group 12 does
    # not exist: 15-1252 mistyped).
    "12-1252": "15-1252",
    # FY2023 Q3, 1 certified LCA; "Information Technology Project Managers"
    # (O*NET 15-1299.09, one digit doubled).
    "15-12299.09": "15-1299",
    # FY2024 Q4, 1 certified LCA: the employer's NAICS code (its "SOC title"
    # is the NAICS title "Data Processing, Hosting, and Related Services");
    # the occupation is unknown.
    "518210": None,
}
# The 22 SOC 2018 (and 2010) major groups; a code outside them is not a SOC.
VALID_SOC_MAJOR_GROUPS: set[str] = {str(g) for g in range(11, 56, 2)}

# visa_class: the LCA program. VISA_CLASS is 1:1 with the CASE_NUMBER prefix.
VISA_CLASS_MAP: dict[str, str] = {
    "H-1B": "h1b",
    "H-1B1 Chile": "h1b1_chile",
    "H-1B1 Singapore": "h1b1_singapore",
    "E-3 Australian": "e3_australia",
}
VISA_CLASS_VALUES: list[str] = [ALL, *VISA_CLASS_MAP.values()]
CASE_NUMBER_PREFIX: dict[str, str] = {
    "h1b": "I-200",
    "h1b1_chile": "I-201",
    "h1b1_singapore": "I-202",
    "e3_australia": "I-203",
}

# Topic-local county spellings (on top of the shared normalizer's upper-case /
# ` COUNTY`-strip / GEORGIA_COUNTY_SPELLINGS and the crosswalk's `De Kalb`):
# FORSYTHE (FY2020 Q1) is Forsyth; GEORGIA is the state, not a county -> NULL
# (then the ZIP fallback, like any blank county).
LOCAL_COUNTY_SPELLINGS: dict[str, str] = {"FORSYTHE": "FORSYTH"}
NOT_A_COUNTY: set[str] = {"GEORGIA"}

CATEGORICALS = ["case_status", "occupation_group", "visa_class"]
CATEGORICAL_VALUES: dict[str, list[str]] = {
    "case_status": CASE_STATUS_VALUES,
    "occupation_group": OCCUPATION_GROUP_VALUES,
    "visa_class": VISA_CLASS_VALUES,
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
    "occupation_group",
    "visa_class",
    "num_positions_certified",
    "num_positions_requested",
    "num_applications",
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "case_status": pl.Utf8,
    "occupation_group": pl.Utf8,
    "visa_class": pl.Utf8,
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
# 4. Bronze reading: workbook -> cached parquet, one workbook at a time
# =============================================================================


@dataclass(frozen=True)
class DisclosureFile:
    """One disclosure workbook and the fiscal-year quarter its filename names."""

    path: Path
    fiscal_year: int
    quarter: int

    @property
    def label(self) -> str:
        return f"FY{self.fiscal_year}_Q{self.quarter}"

    @property
    def fy_file(self) -> FiscalYearFile:
        """The shared helper's view: window = October 1 -> end of this quarter."""
        return FiscalYearFile(self.path, self.fiscal_year, self.quarter)

    @property
    def quarter_start(self) -> date:
        """First day of this quarter (a slice file's earliest possible decision)."""
        if self.quarter == 1:
            return fiscal_year_window(self.fiscal_year, 1)[0]
        return fiscal_year_window(self.fiscal_year, self.quarter - 1)[1] + timedelta(1)


@dataclass(frozen=True)
class CachedSheet:
    """A workbook's projected, all-string parquet plus what the read observed."""

    file: DisclosureFile
    parquet: Path
    sha256: str
    sheet_name: str
    declared_rows: int | None  # data rows the sheet's <dimension> claims
    rows_read: int  # rows DuckDB returned (it stops at the first empty row)
    header: tuple[str, ...]
    resolved: dict[str, str]  # canonical name -> header as spelled
    from_cache: bool
    seconds: float


def list_disclosure_files() -> list[DisclosureFile]:
    """The 25 disclosure workbooks, by (fiscal year, quarter) from the filename.

    A disclosure workbook whose name lacks ``FY####_Q#`` is rejected (the sheet
    tab is not a reliable year label), and the set must equal the pinned one.
    The worksites workbooks are listed only to prove they are not read.
    """
    files: list[DisclosureFile] = []
    for path in sorted(BRONZE_DIR.glob(DISCLOSURE_GLOB)):
        m = DISCLOSURE_FILENAME_RE.match(path.name)
        if m is None:
            raise ValueError(f"{path.name}: disclosure workbook without FY####_Q#")
        files.append(DisclosureFile(path, int(m.group(1)), int(m.group(2))))
    keys = [(f.fiscal_year, f.quarter) for f in files]
    if keys != sorted(EXPECTED_FILE_PROFILE):
        raise ValueError(
            f"disclosure workbooks {keys} != expected {sorted(EXPECTED_FILE_PROFILE)}"
        )
    worksites = sorted(p.name for p in BRONZE_DIR.glob(WORKSITES_GLOB))
    logger.info(
        f"{len(files)} disclosure workbooks read; {len(worksites)} worksites "
        f"workbooks collected, not read: {worksites}"
    )
    return files


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(8 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def cache_dir() -> Path:
    """The workbook cache directory (``$H1B_LCA_XLSX_CACHE_DIR`` overrides)."""
    override = os.environ.get(CACHE_ENV_VAR)
    return Path(override) if override else DEFAULT_CACHE_DIR


_SHEET_RE = re.compile(r'<sheet\b[^>]*\bname="([^"]*)"')
_DIMENSION_RE = re.compile(r'<dimension ref="[A-Z]+\d+:[A-Z]+(\d+)"')


def _peek_workbook(path: Path) -> tuple[str, int | None]:
    """(sheet name, declared data rows) from the xlsx zip, without reading rows.

    Every OFLC disclosure workbook has exactly one sheet (asserted: DuckDB reads
    the first sheet, i.e. sheet 0 by position, never by name). The declared
    extent is the ``<dimension>`` row count minus the header - recorded only;
    nine workbooks over-declare it with empty formatting rows.
    """
    with zipfile.ZipFile(path) as zf:
        sheets = _SHEET_RE.findall(zf.read("xl/workbook.xml").decode("utf-8"))
        parts = [
            n
            for n in zf.namelist()
            if n.startswith("xl/worksheets/") and n.endswith(".xml")
        ]
        if len(sheets) != 1 or len(parts) != 1:
            raise ValueError(f"{path.name}: expected one sheet, found {sheets} {parts}")
        with zf.open(parts[0]) as fh:
            head = fh.read(64 * 1024).decode("utf-8", errors="replace")
    m = _DIMENSION_RE.search(head)
    return sheets[0], (int(m.group(1)) - 1 if m else None)


def _header_key(name: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", name.upper())


def resolve_columns(header: tuple[str, ...], path: Path) -> dict[str, str]:
    """Map each READ_COLUMNS name to its header spelling (rename coverage, §4.1).

    A column that is missing, or that two header names could both match,
    stops the run - an unmatched projection would otherwise read as NULL.
    """
    by_key: dict[str, list[str]] = {}
    for name in header:
        by_key.setdefault(_header_key(name), []).append(name)
    resolved: dict[str, str] = {}
    problems: list[str] = []
    for canonical in READ_COLUMNS:
        hits = by_key.get(_header_key(canonical), [])
        if len(hits) == 1:
            resolved[canonical] = hits[0]
        else:
            problems.append(f"{canonical}: {hits or 'absent'}")
    if problems:
        raise MissingColumnError(f"{path.name}: unresolved columns {problems}")
    return resolved


def _sql_str(value: str | Path) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _sql_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _convert_workbook(path: Path, target: Path) -> dict:
    """Stream one workbook's projected columns to ``target`` (DuckDB, all-string).

    ``read_xlsx(..., all_varchar=true, stop_at_empty=true)`` reads sheet 0 and
    stops at the first empty row - the real end of the data, verified in the
    structure doc against a full read of every row. Excel error cells cannot
    abort it (everything is a string) and dates arrive as Excel serial strings.
    """
    sheet_name, declared = _peek_workbook(path)
    workdir = target.parent
    tmp = target.with_name(target.name + ".tmp")
    con = duckdb.connect()
    try:
        con.execute(f"SET memory_limit = {_sql_str(DUCKDB_MEMORY_LIMIT)}")
        con.execute(f"SET threads = {DUCKDB_THREADS}")
        con.execute(f"SET temp_directory = {_sql_str(workdir / 'duckdb_tmp')}")
        con.execute("SET preserve_insertion_order = true")
        scan = (
            f"read_xlsx({_sql_str(path)}, header = true, all_varchar = true, "
            "stop_at_empty = true)"
        )
        header = tuple(
            r[0] for r in con.execute(f"DESCRIBE SELECT * FROM {scan}").fetchall()
        )
        resolved = resolve_columns(header, path)
        select = ", ".join(
            f"{_sql_ident(src)} AS {_sql_ident(canon)}"
            for canon, src in resolved.items()
        )
        con.execute(
            f"COPY (SELECT {select} FROM {scan}) TO {_sql_str(tmp)} "
            "(FORMAT parquet, COMPRESSION zstd)"
        )
        rows_read = con.execute(
            f"SELECT COUNT(*) FROM read_parquet({_sql_str(tmp)})"
        ).fetchone()[0]
    finally:
        con.close()
    tmp.replace(target)
    return {
        "sheet_name": sheet_name,
        "declared_rows": declared,
        "rows_read": int(rows_read),
        "header": list(header),
        "resolved": resolved,
    }


def load_sheet(dfile: DisclosureFile) -> CachedSheet:
    """The workbook's cached parquet, converting it first on a cache miss."""
    start = time.monotonic()
    sha = _sha256(dfile.path)
    directory = cache_dir()
    directory.mkdir(parents=True, exist_ok=True)
    stem = f"{dfile.path.stem}.{sha[:16]}.{PROJECTION_TAG}"
    parquet, sidecar = directory / f"{stem}.parquet", directory / f"{stem}.json"
    meta = None
    if parquet.exists() and sidecar.exists():
        meta = json.loads(sidecar.read_text())
        if meta.get("sha256") != sha:
            meta = None
    from_cache = meta is not None
    if meta is None:
        meta = {**_convert_workbook(dfile.path, parquet), "sha256": sha}
        tmp = sidecar.with_name(sidecar.name + ".tmp")
        tmp.write_text(json.dumps(meta, indent=1))
        tmp.replace(sidecar)
    sheet = CachedSheet(
        file=dfile,
        parquet=parquet,
        sha256=sha,
        sheet_name=meta["sheet_name"],
        declared_rows=meta["declared_rows"],
        rows_read=meta["rows_read"],
        header=tuple(meta["header"]),
        resolved=dict(meta["resolved"]),
        from_cache=from_cache,
        seconds=time.monotonic() - start,
    )
    logger.info(
        f"{dfile.label}: {sheet.rows_read:,} rows read "
        f"({'cache' if from_cache else 'converted'}, {sheet.seconds:.1f}s; sheet "
        f"{sheet.sheet_name!r} declares {sheet.declared_rows})"
    )
    return sheet


def detect_layout(sheet: CachedSheet) -> str:
    """Header layout (era) of a workbook; unknown or mis-sized stops the run."""
    era = detect_era_by_columns(pl.DataFrame(schema=list(sheet.header)), ERA_SIGNATURES)
    if era is None or len(sheet.header) != ERA_WIDTH[era]:
        raise ValueError(
            f"{sheet.file.path.name}: header ({len(sheet.header)} columns) matches "
            f"no known layout (detected {era})"
        )
    return era


# =============================================================================
# 5. Per-file profile, fiscal-year union + dedup, DOL's counting rule
# =============================================================================


def _scan(sheet: CachedSheet) -> pl.LazyFrame:
    """The cached rows with parsed dates/positions and the source quarter."""
    return pl.scan_parquet(sheet.parquet).with_columns(
        pl.lit(sheet.file.quarter, dtype=pl.Int8).alias("_quarter"),
        pl.col("CASE_STATUS").str.strip_chars().alias("_status"),
        parse_excel_date_expr("DECISION_DATE").alias("_decision_date"),
        parse_excel_date_expr("ORIGINAL_CERT_DATE").alias("_original_cert_date"),
        parse_number_expr("TOTAL_WORKER_POSITIONS").alias("_positions_f"),
        normalize_worksite_county_expr("WORKSITE_COUNTY").alias("_county_key"),
    )


def _file_stats(lf: pl.LazyFrame) -> dict:
    """One pass over a file: the pinned profile plus every parse guard."""
    ga = pl.col("WORKSITE_STATE") == GEORGIA
    pos = pl.col("_positions_f")
    certified_like = pl.col("_status").is_in(["Certified", CW])
    exprs = [
        pl.len().alias("rows"),
        *[
            (pl.col("_status") == s).sum().alias(k)
            for s, k in zip(RAW_STATUSES, FILE_PROFILE_KEYS[1:5], strict=True)
        ],
        pos.sum().cast(pl.Int64).alias("positions_all_rows"),
        ga.sum().alias("georgia_rows"),
        pos.filter(ga & certified_like)
        .sum()
        .cast(pl.Int64)
        .alias(FILE_PROFILE_KEYS[7]),
        (ga & pl.col("_county_key").is_null()).sum().alias("georgia_county_blank"),
        # Guards - each must be 0.
        pl.col("CASE_NUMBER").is_null().sum().alias("blank_case_number"),
        pl.col("CASE_NUMBER").is_duplicated().sum().alias("duplicated_case_rows"),
        (~pl.col("_status").is_in(RAW_STATUSES)).sum().alias("unknown_status"),
        (pos.is_null() | (pos < 1) | (pos % 1 != 0)).sum().alias("bad_positions"),
        pl.col("_decision_date").is_null().sum().alias("bad_decision_date"),
        (
            pl.col("_original_cert_date").is_null()
            & pl.col("ORIGINAL_CERT_DATE").is_not_null()
        )
        .sum()
        .alias("unparsed_original_cert_date"),
        ((pl.col("_status") == CW) & pl.col("_original_cert_date").is_null())
        .sum()
        .alias("certified_withdrawn_without_cert_date"),
        ((pl.col("_status") != CW) & pl.col("_original_cert_date").is_not_null())
        .sum()
        .alias("cert_date_on_other_status"),
        pl.col("_decision_date").min().alias("min_decision_date"),
        pl.col("_decision_date").max().alias("max_decision_date"),
    ]
    return lf.select(exprs).collect().row(0, named=True)


GUARD_KEYS = [
    "blank_case_number",
    "duplicated_case_rows",
    "unknown_status",
    "bad_positions",
    "bad_decision_date",
    "unparsed_original_cert_date",
    "certified_withdrawn_without_cert_date",
]
# ORIGINAL_CERT_DATE on a status other than Certified - Withdrawn: one national
# case (I-200-21082-166340, Minnesota, Withdrawn, cert date = decision date),
# repeated by the cumulative FY2021 Q3 file. DOL's rule reads the date only on
# Certified - Withdrawn rows, so it changes nothing; pinned so a new one shows.
EXPECTED_CERT_DATE_ON_OTHER_STATUS: dict[tuple[int, int], int] = {
    (2021, 2): 1,
    (2021, 3): 1,
}


def profile_file(
    sheet: CachedSheet, manifest: TransformManifest, facts: dict
) -> pl.LazyFrame:
    """Guard and record one workbook; return its lazy frame for the union.

    Read-loss accounting counts the rows DuckDB returned against the rows with
    a CASE_NUMBER (never the declared extent, which nine workbooks inflate
    with empty formatting rows); both must equal the pinned data rows.
    """
    dfile = sheet.file
    layout = detect_layout(sheet)
    lf = _scan(sheet)
    stats = _file_stats(lf)
    with_case = stats["rows"] - stats["blank_case_number"]
    manifest.record_file(
        dfile.path, dfile.fiscal_year, layout, with_case, list(sheet.header)
    )
    manifest.record_read_loss(
        dfile.fiscal_year, dfile.path.name, sheet.rows_read, with_case
    )
    manifest.record_bronze(dfile.fiscal_year, with_case)
    bad = {k: stats[k] for k in GUARD_KEYS if stats[k]}
    key = (dfile.fiscal_year, dfile.quarter)
    if stats["cert_date_on_other_status"] != EXPECTED_CERT_DATE_ON_OTHER_STATUS.get(
        key, 0
    ):
        bad["cert_date_on_other_status"] = stats["cert_date_on_other_status"]
    if bad:
        raise ValueError(f"{dfile.path.name}: parse guards failed {bad}")
    observed = tuple(stats[k] for k in FILE_PROFILE_KEYS)
    expected = EXPECTED_FILE_PROFILE[key]
    if observed != expected or sheet.rows_read != expected[0]:
        raise ValueError(
            f"{dfile.path.name}: profile {dict(zip(FILE_PROFILE_KEYS, observed))} "
            f"(rows read {sheet.rows_read}) != expected {expected}"
        )
    # Every decision date inside October 1 -> end of the file's quarter.
    window = check_decision_date_window(
        lf.select("_decision_date").collect(), dfile.fy_file, "_decision_date"
    )
    cumulative = dfile.quarter > 1 and stats["min_decision_date"] < dfile.quarter_start
    if cumulative != ((dfile.fiscal_year, dfile.quarter) in EXPECTED_CUMULATIVE_FILES):
        raise ValueError(f"{dfile.path.name}: cumulative={cumulative} unexpected")
    facts["files"][dfile.label] = {
        "layout": layout,
        "sheet_name": sheet.sheet_name,
        "sha256": sheet.sha256,
        "declared_rows": sheet.declared_rows,
        "rows_read": sheet.rows_read,
        "rows_with_case_number": with_case,
        "trailing_empty_rows_declared": (
            sheet.declared_rows - with_case if sheet.declared_rows else None
        ),
        "extract": "cumulative year to date" if cumulative else "quarter slice",
        **window.as_dict(),
        **dict(zip(FILE_PROFILE_KEYS[1:], observed[1:], strict=True)),
        "cert_date_on_other_status": stats["cert_date_on_other_status"],
    }
    return lf


def _case_status_expr(fy_start: date) -> pl.Expr:
    """Raw status -> the case_status descriptor (DOL's original-cert rule)."""
    in_year = pl.col("_original_cert_date") >= fy_start
    return (
        pl.when(pl.col("_status") == CW)
        .then(
            pl.when(in_year)
            .then(pl.lit(CW_THIS_YEAR))
            .otherwise(pl.lit(CW_EARLIER_YEAR))
        )
        .otherwise(pl.col("_status"))
    )


def dedup_fiscal_year(
    frames: list[pl.LazyFrame], year: int, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """Union the year's quarter files; keep one row per CASE_NUMBER.

    Tie-break (documented decision): the row with the latest DECISION_DATE
    wins - the case's final determination in the year, which is how DOL
    counts - and on an equal date the later quarter file wins (a cumulative
    extract restates an earlier quarter's row; the later file is the newer
    publication). The union -> distinct counts are pinned.
    """
    ranked = (
        pl.concat(frames, how="vertical")
        .sort(
            ["CASE_NUMBER", "_decision_date", "_quarter"],
            descending=[False, True, True],
        )
        .with_columns(pl.int_range(pl.len()).over("CASE_NUMBER").alias("_rank"))
        .collect()
    )
    kept = ranked.filter(pl.col("_rank") == 0).drop("_rank")
    union_rows = ranked.height
    observed = (union_rows, kept.height)
    if observed != EXPECTED_UNION_DISTINCT[year]:
        raise ValueError(
            f"FY{year}: union -> distinct {observed} != {EXPECTED_UNION_DISTINCT[year]}"
        )
    manifest.record_filtered(
        year,
        union_rows - kept.height,
        "duplicate CASE_NUMBER across the fiscal year's quarter files (cumulative "
        "extracts and re-determined cases): kept the latest DECISION_DATE, ties "
        "to the later quarter file",
    )
    facts["dedup"][str(year)] = _dedup_facts(ranked, union_rows, kept.height)
    del ranked
    logger.info(f"FY{year}: {union_rows:,} union rows -> {kept.height:,} cases")
    return kept


# Columns compared between a dropped duplicate and the row kept for its case,
# SOC and ZIP in normalized form: the cumulative FY2021 files re-render them
# (Q1 "15-1132" vs Q3 "15-1132.00"; "15-1199" vs "15-1199-06"; Q3 drops ZIP
# leading zeros, "07310" -> "7310"), which is formatting, not a different
# determination. The SOC key here is only the leading 2+4 digits.
COMPARE_COLUMNS = [
    "_status",
    "_decision_date",
    "_original_cert_date",
    "_positions_f",
    "VISA_CLASS",
    "_soc7",
    "WORKSITE_STATE",
    "_county_key",
    "_zip5",
]
RAW_FORMAT_COLUMNS = ["SOC_CODE", "WORKSITE_POSTAL_CODE"]


def _dedup_facts(ranked: pl.DataFrame, union_rows: int, distinct: int) -> dict:
    """What the dropped duplicates were: repeats vs re-determinations.

    A dropped row with the kept row's decision date is a repeat (a cumulative
    extract restating an earlier quarter); it must match the kept row in every
    read column (normalized), so the tie-break cannot change a counted value.
    """
    ranked = ranked.with_columns(
        pl.col("SOC_CODE")
        .str.strip_chars()
        .str.replace(r"^(\d{2})-?(\d{4})\D.*$", "${1}-${2}")
        .alias("_soc7"),
        normalize_zip5_expr("WORKSITE_POSTAL_CODE").alias("_zip5"),
    )
    compare = [*COMPARE_COLUMNS, *RAW_FORMAT_COLUMNS, *WAGE_COLUMNS]
    kept = ranked.filter(pl.col("_rank") == 0).select(
        "CASE_NUMBER", *[pl.col(c).alias(f"k{c}") for c in compare]
    )
    dropped = ranked.filter(pl.col("_rank") > 0).join(kept, on="CASE_NUMBER")
    same_date = pl.col("_decision_date") == pl.col("k_decision_date")

    def differs(cols: list[str]) -> pl.Expr:
        return pl.any_horizontal([pl.col(c).ne_missing(pl.col(f"k{c}")) for c in cols])

    repeats_differing = dropped.filter(same_date & differs(COMPARE_COLUMNS))
    if repeats_differing.height:
        raise ValueError(
            f"{repeats_differing.height} same-date duplicate rows differ from the "
            "kept row in a read column; decide the tie-break on evidence: "
            f"{repeats_differing.select('CASE_NUMBER').head(5).to_series().to_list()}"
        )
    transitions = (
        dropped.group_by(
            pl.concat_str(pl.col("_status"), pl.lit(" -> "), pl.col("k_status")).alias(
                "t"
            )
        )
        .len()
        .sort("t")
    )
    georgia = (pl.col("WORKSITE_STATE") == GEORGIA) | (
        pl.col("kWORKSITE_STATE") == GEORGIA
    )
    return {
        "union_rows": union_rows,
        "distinct_cases": distinct,
        "dropped_rows": dropped.height,
        "dropped_repeats_same_decision_date": dropped.filter(same_date).height,
        "repeats_differing_only_in_soc_or_zip_formatting": dropped.filter(
            same_date & differs(RAW_FORMAT_COLUMNS)
        ).height,
        # Not part of the identity assertion (this topic counts positions): a
        # same-date repeat whose wage fields differ keeps the later quarter
        # file's wage, which h1b_wage_offers reads.
        "repeats_differing_in_wage_columns": dropped.filter(
            same_date & differs(WAGE_COLUMNS)
        ).height,
        "dropped_redeterminations_earlier_decision_date": dropped.filter(
            ~same_date
        ).height,
        "status_transitions_dropped_to_kept": dict(transitions.iter_rows()),
        "dropped_georgia_rows": dropped.filter(georgia).height,
        "dropped_where_state_changed": dropped.filter(
            pl.col("WORKSITE_STATE").ne_missing(pl.col("kWORKSITE_STATE"))
        ).height,
    }


def classify_year(cases: pl.DataFrame, year: int, through_quarter: int) -> pl.DataFrame:
    """Add case_status and the per-row certified / requested positions.

    ``_certified`` = positions on DOL-certified rows (Certified, and Certified -
    Withdrawn certified this year); ``_requested`` = positions on every row
    except a Certified - Withdrawn certified in an earlier year (DOL counted
    those positions in the year of certification).
    """
    fy_start, fy_end = fiscal_year_window(year, through_quarter)
    late = cases.filter(
        (pl.col("_status") == CW) & (pl.col("_original_cert_date") > fy_end)
    )
    if late.height:
        raise ValueError(f"FY{year}: {late.height} ORIGINAL_CERT_DATE after {fy_end}")
    out = cases.with_columns(
        _case_status_expr(fy_start).alias("_status_rule"),
        pl.col("_positions_f").cast(pl.Int64).alias("_positions"),
    ).with_columns(
        pl.col("_status_rule").replace_strict(CASE_STATUS_RULES).alias("case_status")
    )
    certifying = pl.col("case_status").is_in(CERTIFYING_STATUSES)
    requesting = pl.col("case_status").is_in(REQUESTING_STATUSES)
    return out.with_columns(
        pl.when(certifying).then(pl.col("_positions")).otherwise(0).alias("_certified"),
        pl.when(requesting).then(pl.col("_positions")).otherwise(0).alias("_requested"),
        pl.col("case_status").replace_strict(DOL_BUCKET).alias("_dol_bucket"),
    )


DOL_BUCKET_NAMES = ["certified", "denied", "withdrawn"]


def _rule_totals(frame: pl.DataFrame) -> dict[str, int]:
    got = frame.select(
        pl.len().alias("applications"),
        *[(pl.col("_dol_bucket") == b).sum().alias(b) for b in DOL_BUCKET_NAMES],
        pl.col("_certified").sum().alias("positions_certified"),
        pl.col("_requested").sum().alias("positions_requested"),
    ).row(0, named=True)
    return {k: int(got[k]) for k in NATIONAL_KEYS}


def national_check(cases: pl.DataFrame, year: int, facts: dict) -> None:
    """National totals by DOL's rule: pinned exactly; PDF residuals recorded."""
    observed = _rule_totals(cases)
    expected = dict(zip(NATIONAL_KEYS, EXPECTED_NATIONAL_RULE[year], strict=True))
    if observed != expected:
        raise ValueError(f"FY{year}: national rule totals {observed} != {expected}")
    pdf = dict(zip(NATIONAL_KEYS, DOL_SELECTED_STATISTICS_NATIONAL[year], strict=True))
    facts["national"][str(year)] = {
        "rule": observed,
        "dol_pdf": pdf,
        "rule_minus_pdf": {k: observed[k] - pdf[k] for k in NATIONAL_KEYS},
        "raw_status_counts": dict(
            cases.group_by("_status").len().sort("_status").iter_rows()
        ),
        "certified_withdrawn_split": dict(
            cases.filter(pl.col("_status") == CW)
            .group_by("case_status")
            .len()
            .sort("case_status")
            .iter_rows()
        ),
        "certified_withdrawn_cert_date_after_decision_date": cases.filter(
            (pl.col("_status") == CW)
            & (pl.col("_original_cert_date") > pl.col("_decision_date"))
        ).height,
        "blank_worksite_state": cases["WORKSITE_STATE"].null_count(),
    }


def extract_georgia(
    cases: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Rows whose FIRST worksite is in Georgia (WORKSITE_STATE == 'GA' exactly).

    A spelled-out or padded variant would be silently dropped by the exact
    match, so any such variant stops the run. Employer, agent, attorney and
    preparer addresses are never read (EMPLOYER_COUNTRY = 'GEORGIA' is the
    country).
    """
    state = pl.col("WORKSITE_STATE")
    variants = cases.filter(
        state.str.strip_chars().str.to_uppercase().is_in([GEORGIA, "GEORGIA"])
        & (state != GEORGIA)
    )
    if variants.height:
        raise ValueError(
            f"FY{year}: Georgia worksite-state variants "
            f"{variants['WORKSITE_STATE'].unique().to_list()}"
        )
    georgia = cases.filter(state == GEORGIA).with_columns(
        pl.lit(year, dtype=pl.Int32).alias("year")
    )
    manifest.record_filtered(
        year,
        cases.height - georgia.height,
        "first worksite outside Georgia (WORKSITE_STATE != 'GA', or blank)",
    )
    top = (
        cases.filter(state.ne_missing(GEORGIA))
        .group_by("WORKSITE_STATE")
        .len()
        .sort("len", descending=True)
        .head(3)
    )
    logger.info(
        f"FY{year}: {georgia.height:,} Georgia rows kept, "
        f"{cases.height - georgia.height:,} other-state rows dropped (largest: "
        f"{dict(top.iter_rows())})"
    )
    return georgia


def georgia_check(georgia: pl.DataFrame, year: int) -> dict[str, int]:
    """Georgia's per-year profile under DOL's rule equals the pins."""
    raw = pl.col("_status")
    pos = pl.col("_positions")
    got = georgia.select(
        pl.len().alias("rows"),
        *[
            (raw == s).sum().alias(k)
            for s, k in zip(RAW_STATUSES, GEORGIA_KEYS[1:5], strict=True)
        ],
        pl.col("_certified").sum().alias("positions_certified"),
        pos.filter(raw == "Certified").sum().alias("positions_certified_status_only"),
        pos.filter(raw.is_in(["Certified", CW]))
        .sum()
        .alias("positions_certified_or_certified_withdrawn"),
        pl.col("_requested").sum().alias("positions_requested"),
        pl.col("_county_key").is_null().sum().alias("county_blank"),
    ).row(0, named=True)
    observed = {k: int(got[k]) for k in GEORGIA_KEYS}
    expected = dict(zip(GEORGIA_KEYS, EXPECTED_GEORGIA[year], strict=True))
    if observed != expected:
        raise ValueError(f"FY{year}: Georgia profile {observed} != {expected}")
    published = DOL_SELECTED_STATISTICS_GA_CERTIFIED.get(year)
    if published is not None and observed["positions_certified"] != published:
        raise ValueError(f"FY{year}: Georgia certified != DOL's {published}")
    return observed


def read_fiscal_year(
    year: int,
    files: list[DisclosureFile],
    manifest: TransformManifest,
    facts: dict,
) -> pl.DataFrame:
    """One fiscal year: read + guard its files, dedup, check, keep Georgia."""
    # A finished year has Q1-Q4; the partial year has only its year-to-date file.
    through_quarter = max(f.quarter for f in files)
    quarters = sorted(f.quarter for f in files)
    if (year == PARTIAL_YEAR) != (quarters != [1, 2, 3, 4]):
        raise ValueError(
            f"FY{year}: quarter files {quarters} (partial = FY{PARTIAL_YEAR})"
        )
    frames = [profile_file(load_sheet(f), manifest, facts) for f in files]
    cases = classify_year(
        dedup_fiscal_year(frames, year, manifest, facts), year, through_quarter
    )
    national_check(cases, year, facts)
    if year == PARTIAL_YEAR:
        facts["partial_year_months"] = _monthly_decisions(cases)
    georgia = extract_georgia(cases, year, manifest)
    del cases, frames
    gc.collect()
    facts["georgia_profile"][str(year)] = georgia_check(georgia, year)
    return georgia.select(
        "year",
        "_quarter",
        "CASE_NUMBER",
        "_status",
        "_status_rule",
        "case_status",
        "_decision_date",
        "VISA_CLASS",
        "SOC_CODE",
        "_positions",
        "_certified",
        "_requested",
        WORKSITE_STREET_COL,
        "WORKSITE_CITY",
        "WORKSITE_COUNTY",
        "_county_key",
        "WORKSITE_POSTAL_CODE",
        *WAGE_COLUMNS,
    )


def _monthly_decisions(cases: pl.DataFrame) -> dict[str, dict[str, int]]:
    """Decisions per calendar month, national and Georgia (the shutdown gap)."""
    month = pl.col("_decision_date").dt.strftime("%Y-%m")
    out = (
        cases.group_by(month.alias("m"))
        .agg(
            pl.len().alias("national"),
            (pl.col("WORKSITE_STATE") == GEORGIA).sum().alias("georgia"),
        )
        .sort("m")
    )
    return {m: {"national": n, "georgia": g} for m, n, g in out.iter_rows()}


# =============================================================================
# 6. Georgia application rows: categoricals and county
# =============================================================================


def record_case_status(
    apps: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> None:
    """Record the case_status recoding (already applied, strictly, in classify_year)."""
    effective = dict(
        apps.select("_status_rule", "case_status").unique().sort(pl.all()).iter_rows()
    )
    manifest.record_categorical(
        "case_status", effective, apps["_status_rule"], apps["case_status"]
    )
    split = (
        apps.group_by("year", "case_status")
        .agg(
            pl.len().alias("applications"),
            pl.col("_positions").sum().alias("positions_on_form"),
        )
        .sort("year", "case_status")
    )
    facts["georgia_case_status"] = {}
    for y, s, a, p in split.iter_rows():
        facts["georgia_case_status"].setdefault(str(y), {})[s] = {
            "applications": a,
            "positions_on_form": p,
        }


def map_visa_class(
    apps: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """VISA_CLASS -> visa_class (strict), checked against the case-number prefix."""
    out = apps.with_columns(
        pl.col("VISA_CLASS")
        .str.strip_chars()
        .replace_strict(VISA_CLASS_MAP)
        .alias("visa_class")
    )
    effective = dict(
        out.select("VISA_CLASS", "visa_class").unique().sort(pl.all()).iter_rows()
    )
    manifest.record_categorical(
        "visa_class", effective, out["VISA_CLASS"], out["visa_class"]
    )
    prefix = pl.col("CASE_NUMBER").str.slice(0, 5)
    mismatch = out.filter(
        prefix != pl.col("visa_class").replace_strict(CASE_NUMBER_PREFIX)
    )
    facts["visa_class_case_prefix_mismatches"] = mismatch.select(
        pl.col("year").alias("fiscal_year"),
        pl.col("CASE_NUMBER").alias("case_number"),
        "VISA_CLASS",
    ).to_dicts()
    if mismatch.height:
        raise ValueError(
            f"{mismatch.height} Georgia rows whose VISA_CLASS disagrees with the "
            f"CASE_NUMBER prefix: {facts['visa_class_case_prefix_mismatches'][:5]}"
        )
    return out


def _soc_expr() -> pl.Expr:
    """7-character SOC from SOC_CODE: repairs, suffix fold, shared normalizer."""
    repaired = (
        pl.col("SOC_CODE")
        .str.strip_chars()
        .replace({raw: soc or "" for raw, soc in SOC_CODE_REPAIRS.items()})
        .str.replace(SOC_EXTRA_SUFFIX_RE, "${1}")
    )
    # A hyphen-less number is a date serial or an industry code, never a SOC.
    return (
        pl.when(repaired.str.contains(r"^\d{2}-\d{4}"))
        .then(normalize_soc_code_expr(repaired))
        .otherwise(None)
    )


def map_occupation_group(
    apps: pl.DataFrame, manifest: TransformManifest, facts: dict
) -> pl.DataFrame:
    """SOC_CODE -> occupation_group (software developers via the 2010->2018
    crosswalk, else the SOC major group; everything unlisted is ``other``)."""
    out = apps.with_columns(_soc_expr().alias("_soc"))
    unknown = [raw for raw, soc in SOC_CODE_REPAIRS.items() if soc is None]
    bad = out.filter(
        (
            pl.col("_soc").is_null()
            & ~pl.col("SOC_CODE").str.strip_chars().is_in(unknown)
        )
        | ~pl.col("_soc").str.slice(0, 2).is_in(list(VALID_SOC_MAJOR_GROUPS))
    )
    if bad.height:
        raise ValueError(
            "Georgia SOC_CODE values that do not normalize: "
            f"{bad['SOC_CODE'].unique().sort().to_list()}"
        )
    soc = pl.col("_soc")
    out = out.with_columns(
        pl.when(soc.is_in(list(SOC_2010_TO_2018_SOFTWARE_DEVELOPERS)))
        .then(pl.lit(SOFTWARE_DEVELOPERS))
        # A code with no recoverable occupation (SOC_CODE_REPAIRS None).
        .when(soc.is_null())
        .then(pl.lit(OTHER))
        .otherwise(
            soc.str.slice(0, 2).replace_strict(MAJOR_GROUP_OCCUPATION, default=OTHER)
        )
        .alias("occupation_group")
    )
    effective = dict(
        out.select("SOC_CODE", "occupation_group").unique().sort(pl.all()).iter_rows()
    )
    manifest.record_categorical(
        "occupation_group", effective, out["SOC_CODE"], out["occupation_group"]
    )
    _record_soc_facts(out, facts)
    return out.drop("_soc")


def _record_soc_facts(apps: pl.DataFrame, facts: dict) -> None:
    """The Georgia SOC distribution (so `other` is auditable) and the vintage switch."""
    dist = (
        apps.group_by("_soc", "occupation_group")
        .agg(
            pl.len().alias("applications"),
            pl.col("_certified").sum().alias("positions_certified"),
            pl.col("year").min().alias("first_year"),
            pl.col("year").max().alias("last_year"),
        )
        .sort("positions_certified", "_soc", descending=[True, False])
    )
    facts["soc_distribution"] = [
        {
            "soc": s,
            "occupation_group": g,
            "applications": a,
            "positions_certified": c,
            "years": f"{f}-{last}",
        }
        for s, g, a, c, f, last in dist.iter_rows()
    ]
    groups = (
        apps.group_by("year", "occupation_group")
        .agg(pl.col("_certified").sum().alias("c"))
        .sort("year", "occupation_group")
    )
    facts["occupation_group_positions_certified"] = {}
    for y, g, c in groups.iter_rows():
        facts["occupation_group_positions_certified"].setdefault(str(y), {})[g] = c
    vintage = (
        apps.filter(pl.col("_soc").is_in(list(SOC_2010_TO_2018_SOFTWARE_DEVELOPERS)))
        .group_by("year", "_soc")
        .agg(pl.col("_certified").sum().alias("c"))
        .sort("year", "_soc")
    )
    facts["software_developer_codes_by_year"] = {}
    for y, s, c in vintage.iter_rows():
        facts["software_developer_codes_by_year"].setdefault(str(y), {})[s] = c
    nonstandard = apps.filter(
        ~pl.col("SOC_CODE").str.strip_chars().str.contains(r"^\d{2}-\d{4}(\.\d{2})?$")
        & ~pl.col("SOC_CODE").str.strip_chars().is_in(list(SOC_CODE_REPAIRS))
    )
    facts["soc_extra_suffix_folded"] = dict(
        nonstandard.group_by("SOC_CODE").len().sort("SOC_CODE").iter_rows()
    )
    facts["soc_code_repairs"] = [
        {
            "fiscal_year": r["year"],
            "case_number": r["CASE_NUMBER"],
            "raw_soc_code": r["SOC_CODE"],
            "soc": SOC_CODE_REPAIRS[r["SOC_CODE"].strip()],
            "occupation_group": r["occupation_group"],
        }
        for r in apps.filter(
            pl.col("SOC_CODE").str.strip_chars().is_in(list(SOC_CODE_REPAIRS))
        )
        .sort("year", "CASE_NUMBER")
        .iter_rows(named=True)
    ]


def _county_name_expr() -> pl.Expr:
    """Shared normalization, then the topic-local spellings (FORSYTHE, GEORGIA)."""
    key = pl.col("_county_key")
    return (
        pl.when(key.is_in(list(NOT_A_COUNTY)))
        .then(None)
        .otherwise(key.replace(LOCAL_COUNTY_SPELLINGS))
    )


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
    DOL's county); otherwise DOL's county is kept and counted as disputed. An
    address the geocoder cannot match (or matches in a county records
    contradict) but county tax-parcel records place (``ADDRESS_COUNTY_PINS``)
    takes the recorded county. Counts are pinned;
    every replaced county is on the manifest, with where the ZIP rule would
    have agreed. Adds ``_address_settled`` for ``override_counties``.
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
    record = address_placement_facts(out, FISCAL_YEARS)
    record["zip_rule_agreement"] = zip_rule_address_agreement(out)
    for year, tally in record["by_year"].items():
        if tally["overridden"] - tally["pinned_moved"]:
            manifest.record_reclassified(
                int(year),
                tally["overridden"] - tally["pinned_moved"],
                "county_fips from the worksite street address (a certain Census "
                "Geocoder match: same ZIP, house number and street) where it "
                "differs from DOL's WORKSITE_COUNTY",
            )
        if tally["placed"] - tally["pinned_filled"]:
            manifest.record_reclassified(
                int(year),
                tally["placed"] - tally["pinned_filled"],
                "county_fips from the worksite street address (a certain Census "
                "Geocoder match) where DOL left WORKSITE_COUNTY blank",
            )
        if tally["pinned_moved"] + tally["pinned_filled"]:
            manifest.record_reclassified(
                int(year),
                tally["pinned_moved"] + tally["pinned_filled"],
                "county_fips from county tax-parcel records of a worksite street "
                "address the geocoder cannot match (ADDRESS_COUNTY_PINS, or for a "
                "landmark site a parcel found by owner name or map location, "
                "ADDRESS_SITE_PINS) where it differs from DOL's WORKSITE_COUNTY or "
                "DOL left it blank",
            )
    facts["address_placement"] = record
    t = record["totals"]
    logger.info(
        f"Address placement: {t['certain']:,} of {t['rows']:,} LCAs "
        f"certain; {t['overridden']} moved ({t['overridden_positions_certified']:,} "
        f"positions), {t['placed']} placed, {t['confirmed']:,} confirmed, "
        f"{t['disputed']} disputed (DOL's county kept); {t['pinned']:,} pinned by "
        f"property records ({t['site_pinned']:,} by landmark site parcels; "
        f"{t['pinned_moved']} of the moved, {t['pinned_filled']} of the placed)"
    )
    return out.with_columns(
        address_settled_expr().alias("_address_settled"),
        pl.col("address_geocode_fips").alias("_address_county"),
    ).drop(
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

    Runs only on LCAs the street address did not settle (``place_by_address``).
    ``override_certain_county_conflicts`` (see ``_oflc_shared``) moves an LCA
    to its ZIP's county only when the stated county has no 2020 population in
    the ZIP, >= 99% of the ZIP lives in that county, and the city confirms the
    ZIP; an impossible county that fails the other tests is kept and listed as
    a known conflict. NULL counties are untouched (the ZIP fallback runs after
    this). Counts are pinned; every row is on the manifest.
    """
    out = override_certain_county_conflicts(placed, exempt_col="_address_settled")
    got = county_override_counts(out)
    if got != EXPECTED_COUNTY_OVERRIDES:
        raise ValueError(
            f"county overrides / known conflicts per year {got} != pinned "
            f"{EXPECTED_COUNTY_OVERRIDES}"
        )
    record = county_override_facts(out, FISCAL_YEARS)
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
        f"County overrides: {t['overrides']} LCAs "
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
    """WORKSITE_COUNTY -> county_fips; a blank county -> the ZIP's dominant county.

    ``add_georgia_county_fips`` raises on any unresolved non-null name; an
    impossible named county is then corrected only where certain
    (``override_counties``). A blank
    county (the FY2025 Q4 blackout, a stray blank, or the state name GEORGIA)
    is filled from WORKSITE_POSTAL_CODE (the ZIP's population-dominant county,
    2020 Census crosswalk); a ZIP absent from the crosswalk leaves the row
    NULL-county, so it counts at state grain only (never hand-mapped).
    Recovered rows are recorded as reclassifications; per-year counts are
    pinned.
    """
    local = apps.filter(
        pl.col("_county_key").is_in([*LOCAL_COUNTY_SPELLINGS, *NOT_A_COUNTY])
    )
    facts["local_county_spellings"] = [
        {"fiscal_year": y, "raw": r, "applications": n, "handling": h}
        for y, r, n, h in local.group_by(
            "year",
            "WORKSITE_COUNTY",
            pl.when(pl.col("_county_key").is_in(list(NOT_A_COUNTY)))
            .then(pl.lit("not a county: NULL, then the ZIP fallback"))
            .otherwise(pl.lit("FORSYTH"))
            .alias("h"),
        )
        .len()
        .select("year", "WORKSITE_COUNTY", "len", "h")
        .sort("year", "WORKSITE_COUNTY")
        .iter_rows()
    ]
    out = add_georgia_county_fips(
        apps.with_columns(_county_name_expr().alias("_county_name")), "_county_name"
    ).with_columns(pl.col("county_fips").is_null().alias("_dol_blank"))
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
            "WORKSITE_COUNTY blank or gave the state name",
        )
    facts["zip_recovery"] = _zip_recovery_facts(blank, by_address, recovered, unplaced)
    facts["zip_county_agreement"] = zip_county_agreement(out)
    logger.info(
        f"County placement: {blank.height:,} blank, {by_address.height:,} placed by "
        f"address, {recovered.height:,} recovered from ZIP, {unplaced.height} "
        "unplaced"
    )
    return out.drop(
        "county_from_zip",
        "_zip_county_share",
        "_county_name",
        "_dol_blank",
        "_address_county",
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
    for year in FISCAL_YEARS:
        got = tuple(counts[k].get(year, 0) for k in ("b", "a", "r", "u"))
        expected = EXPECTED_ZIP_RECOVERY.get(year, (0, 0, 0, 0))
        if got != expected:
            raise ValueError(
                f"FY{year}: blank/address/ZIP-recovered/unplaced county rows "
                f"{got}, expected {expected}"
            )


def _zip_recovery_facts(
    blank: pl.DataFrame,
    by_address: pl.DataFrame,
    recovered: pl.DataFrame,
    unplaced: pl.DataFrame,
) -> dict:
    """Per year: the blank-county rows, and what the address and ZIP did."""
    out: dict[str, dict] = {}
    for year in sorted(blank["year"].unique().to_list()):
        b = blank.filter(pl.col("year") == year)
        a = by_address.filter(pl.col("year") == year)
        r = recovered.filter(pl.col("year") == year)
        u = unplaced.filter(pl.col("year") == year)
        out[str(year)] = {
            "blank_county_rows": b.height,
            "blank_county_positions_certified": int(b["_certified"].sum()),
            "blank_by_quarter_file": {
                f"Q{q}": n
                for q, n in b.group_by("_quarter").len().sort("_quarter").iter_rows()
            },
            "blank_decision_dates": [
                _iso(b["_decision_date"].min()),
                _iso(b["_decision_date"].max()),
            ],
            "placed_by_address_rows": a.height,
            "placed_by_address_positions_certified": int(a["_certified"].sum()),
            "recovered_rows": r.height,
            "recovered_positions_certified": int(r["_certified"].sum()),
            "recovered_in_straddling_zips": r.filter(
                pl.col("_zip_county_share") < 1
            ).height,
            "recovered_where_dominant_county_under_80pct": r.filter(
                pl.col("_zip_county_share") < 0.8
            ).height,
            "unplaced_rows": u.height,
            "unplaced_positions_certified": int(u["_certified"].sum()),
            "unplaced_positions_requested": int(u["_requested"].sum()),
            "unplaced_postal_codes": sorted(
                u["WORKSITE_POSTAL_CODE"].fill_null("(blank)").unique().to_list()
            ),
        }
    return out


def zip_county_agreement(placed: pl.DataFrame) -> dict:
    """How often the ZIP's dominant county is the worksite's true county.

    Measured where the street address locates the LCA with certainty or
    property records pin it (``place_by_address``: ``_address_county``) - the
    best available truth,
    independent of DOL's own county, which is often wrong. Over all years,
    FY2025 Q3 (the quarter before the FY2025 Q4 blackout), and the FY2025
    blank-county LCAs the address placed (the very rows the ZIP fallback
    stands in for). The disagreement rate is the expected misassignment rate
    of a ZIP-recovered county.
    """
    located = placed.filter(pl.col("_address_county").is_not_null())
    joined = located.with_columns(
        normalize_zip5_expr("WORKSITE_POSTAL_CODE").alias("_zip5")
    ).join(load_zip_county_lookup(), left_on="_zip5", right_on="zip", how="inner")

    def rates(frame: pl.DataFrame) -> dict:
        agree = frame.filter(
            pl.col("zip_county_fips") == pl.col("_address_county")
        ).height
        return {
            "compared": frame.height,
            "agrees": agree,
            "disagrees": frame.height - agree,
            "agreement_rate": _round(agree / frame.height) if frame.height else None,
        }

    fy25 = pl.col("year") == 2025
    return {
        "truth": (
            "the county of a certain street-address geocode, or of a pin "
            "(ADDRESS_COUNTY_PINS or ADDRESS_SITE_PINS)"
        ),
        "all_years": {
            **rates(joined),
            "zip_not_in_crosswalk": located.height - joined.height,
        },
        "fy2025_q3": rates(joined.filter(fy25 & (pl.col("_quarter") == 3))),
        "fy2025_blank_county": rates(joined.filter(fy25 & pl.col("_dol_blank"))),
    }


def _iso(value: date | None) -> str | None:
    return value.isoformat() if value is not None else None


def _round(value: float | None, digits: int = 4) -> float | None:
    return round(float(value), digits) if value is not None else None


def note_row_facts(apps: pl.DataFrame, facts: dict) -> None:
    """Row-level facts the quality checks rely on (asserted) plus recurrences."""
    broken = apps.filter(
        (pl.col("_positions") < 1)
        | (pl.col("_certified") > pl.col("_requested"))
        | (
            pl.col("case_status").is_in(CERTIFYING_STATUSES)
            & (pl.col("_certified") != pl.col("_positions"))
        )
        | (
            pl.col("case_status").is_in(NON_CERTIFYING_STATUSES)
            & (pl.col("_certified") != 0)
        )
    )
    if broken.height:
        raise ValueError(
            "Georgia rows break an authored invariant: "
            f"{broken.select('year', 'CASE_NUMBER', 'case_status').head(5).to_dicts()}"
        )
    recurring = apps.filter(pl.col("CASE_NUMBER").is_duplicated())
    facts["georgia_cases_in_more_than_one_year"] = {
        "cases": recurring["CASE_NUMBER"].n_unique(),
        "rows_by_case_status": dict(
            recurring.group_by("case_status").len().sort("case_status").iter_rows()
        ),
    }


# =============================================================================
# 7. Gold grains
# =============================================================================


def build_state_rows(apps: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x case_status x occupation_group x visa_class (+ `all`), zero-filled."""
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
    gaps = {y: (0, 0, 0) for y in FISCAL_YEARS}
    rows = (
        apps.filter(pl.col("county_fips").is_null())
        .group_by("year")
        .agg(pl.col("_certified").sum(), pl.col("_requested").sum(), pl.len())
    )
    for year, cert, req, n in rows.iter_rows():
        gaps[int(year)] = (int(cert), int(req), int(n))
    return gaps


def georgia_totals() -> dict[int, tuple[int, int, int]]:
    """Pinned Georgia (certified, requested, applications) per fiscal year."""
    idx = {k: i for i, k in enumerate(GEORGIA_KEYS)}
    return {
        y: (
            p[idx["positions_certified"]],
            p[idx["positions_requested"]],
            p[idx["rows"]],
        )
        for y, p in EXPECTED_GEORGIA.items()
    }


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
    if sorted(totals["year"].to_list()) != FISCAL_YEARS:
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
# 8. Contract prose and quality checks
# =============================================================================


def _values_sql(rows: dict[int, tuple]) -> str:
    return ", ".join(
        f"({y}, {', '.join(str(v) for v in vals)})" for y, vals in sorted(rows.items())
    )


# The Georgia-total cell: every categorical at its `all` total.
ALL_CELLS_SQL = " AND ".join(f"{c} = '{ALL}'" for c in CATEGORICALS)


def _sql_list(values: list[str]) -> str:
    return ", ".join(f"'{v}'" for v in values)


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


def _state_total_check() -> dict:
    """State totals = DOL's published Georgia figure / the pinned bronze sums."""
    pins = georgia_totals()
    published = ", ".join(
        f"FY{y} {v:,}" for y, v in DOL_SELECTED_STATISTICS_GA_CERTIFIED.items()
    )
    pin_prose = "; ".join(
        f"FY{y} {c:,} / {r:,} / {a:,}" for y, (c, r, a) in sorted(pins.items())
    )
    return {
        "name": "state_totals_match_dol_and_bronze",
        "description": (
            "The Georgia total (state row, every categorical 'all') equals, for "
            "positions certified / positions requested / applications, "
            f"{pin_prose}, with no other year. Positions certified equal DOL's "
            f"published 'positions certified' for Georgia ({published}; FY2026 is "
            "unpublished - Georgia is outside DOL's top 10); positions requested "
            "and applications are the same DOL counting rule applied to the "
            "deduplicated disclosure rows."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.c IS NULL "
            "AS missing, g.c <> e.c OR g.r <> e.r OR g.a <> e.a AS differs "
            f"FROM (VALUES {_values_sql(pins)}) AS e(year, c, r, a) FULL OUTER "
            "JOIN (SELECT year, num_positions_certified AS c, "
            "num_positions_requested AS r, num_applications AS a FROM {object} "
            f"WHERE county_fips IS NULL AND {ALL_CELLS_SQL}) AS g "
            "ON e.year = g.year) WHERE extra OR missing OR differs"
        ),
        "mustBe": 0,
    }


def _status_count_check() -> dict:
    """The case_status parts reproduce the raw CASE_STATUS counts and sums."""
    idx = {k: i for i, k in enumerate(GEORGIA_KEYS)}
    rows = {
        y: tuple(
            p[idx[k]]
            for k in [
                "certified",
                "certified_withdrawn",
                "withdrawn",
                "denied",
                "positions_certified_status_only",
                "positions_certified",
            ]
        )
        for y, p in EXPECTED_GEORGIA.items()
    }
    cells = "occupation_group = 'all' AND visa_class = 'all'"
    piv = ", ".join(
        [
            "SUM(CASE WHEN case_status = 'certified' THEN num_applications END) AS c",
            "SUM(CASE WHEN case_status IN ('certified_withdrawn', "
            "'certified_withdrawn_earlier_year') THEN num_applications END) AS cw",
            "SUM(CASE WHEN case_status = 'withdrawn' THEN num_applications END) AS w",
            "SUM(CASE WHEN case_status = 'denied' THEN num_applications END) AS d",
            "SUM(CASE WHEN case_status = 'certified' THEN num_positions_certified "
            "END) AS pc",
            "SUM(CASE WHEN case_status IN ('certified', 'certified_withdrawn') THEN "
            "num_positions_certified END) AS pr",
        ]
    )
    return {
        "name": "case_status_matches_raw_status_counts",
        "description": (
            "Georgia state rows (occupation_group and visa_class 'all'): per year, "
            "'certified' applications = DOL's raw 'Certified' count; "
            "'certified_withdrawn' + 'certified_withdrawn_earlier_year' = the raw "
            "'Certified - Withdrawn' count; 'withdrawn' and 'denied' = their raw "
            "counts; positions certified on 'certified' rows = the raw "
            "'Certified' position sum; and 'certified' + 'certified_withdrawn' "
            "positions = DOL's positions certified - pinned from the bronze."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, " + piv + " FROM {object} WHERE "
            f"county_fips IS NULL AND {cells} GROUP BY year) AS g FULL OUTER JOIN "
            f"(VALUES {_values_sql(rows)}) AS e(year, c, cw, w, d, pc, pr) ON "
            "g.year = e.year WHERE g.year IS NULL OR e.year IS NULL OR g.c <> e.c "
            "OR g.cw <> e.cw OR g.w <> e.w OR g.d <> e.d OR g.pc <> e.pc "
            "OR g.pr <> e.pr"
        ),
        "mustBe": 0,
    }


def _reconcile_check(gaps: dict[int, tuple[int, int, int]]) -> dict:
    """County rows sum to the state row up to the pinned unplaced amounts."""
    unplaced_prose = "; ".join(
        f"FY{y}: {c:,} certified, {r:,} requested, {a:,} application(s)"
        for y, (c, r, a) in sorted(gaps.items())
        if c or r or a
    )
    return {
        "name": "county_rows_reconcile_to_state_rows",
        "description": (
            "Per year and metric, the state total minus the sum of the 159 "
            "county rows equals the applications no county could be assigned to "
            f"(state grain only) - {unplaced_prose or 'none'} - and 0 in every "
            "other year. Each application is placed once, at its first worksite."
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
            + f" GROUP BY g.year) AS t JOIN (VALUES {_values_sql(gaps)}) AS "
            "e(year, c, r, a) ON t.year = e.year WHERE "
            "d_num_positions_certified <> e.c OR d_num_positions_requested "
            "<> e.r OR d_num_applications <> e.a OR d_num_positions_certified "
            "IS NULL"
        ),
        "mustBe": 0,
    }


def _structure_checks() -> list[dict]:
    """Complete grids, pinned county categoricals, contiguous years, no NULLs."""
    return [
        {
            "name": "grids_complete_every_year",
            "description": (
                f"Structural: every year carries {STATE_CELLS_PER_YEAR} state rows "
                "(the full case_status x occupation_group x visa_class cross "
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
                "County rows are annual totals: case_status, occupation_group and "
                "visa_class are all 'all' on every county row."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND "
                f"NOT ({ALL_CELLS_SQL})"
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
    certifying = _sql_list(CERTIFYING_STATUSES)
    non_certifying = _sql_list(NON_CERTIFYING_STATUSES)
    requesting = _sql_list(REQUESTING_STATUSES)
    return [
        {
            "name": "certified_lcas_certify_every_position",
            "description": (
                "An LCA is certified whole or not at all (no partial "
                "certification): in 'certified' and 'certified_withdrawn' cells "
                "positions certified = positions requested, and each LCA covers "
                "at least one position (certified >= applications)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE case_status IN "
                f"({certifying}) AND (num_positions_certified <> "
                "num_positions_requested OR num_positions_certified < "
                "num_applications)"
            ),
            "mustBe": 0,
        },
        {
            "name": "non_certifications_certify_no_positions",
            "description": (
                "Withdrawn and denied applications, and LCAs certified in an "
                "earlier fiscal year and withdrawn in this one, count no positions "
                "certified (DOL's rule)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE case_status IN "
                f"({non_certifying}) AND num_positions_certified <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "earlier_year_withdrawals_request_no_positions",
            "description": (
                "LCAs certified in an earlier fiscal year and withdrawn in this one "
                "count no positions requested: DOL counted them in the year of "
                "certification."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE case_status = "
                "'certified_withdrawn_earlier_year' AND num_positions_requested <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "requested_at_least_applications",
            "description": (
                "Every LCA whose positions count as requested covers at least one "
                "position (TOTAL_WORKER_POSITIONS >= 1), so num_positions_requested "
                ">= num_applications in 'certified', 'certified_withdrawn', "
                "'withdrawn' and 'denied' cells ('all' cells include the "
                "earlier-year withdrawals, which request none). A cell with no "
                "applications has no positions, everywhere; and no cell certifies "
                "more positions than it requests."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE (case_status IN "
                f"({requesting}) AND num_positions_requested < num_applications) "
                "OR (num_applications = 0 AND (num_positions_requested <> 0 OR "
                "num_positions_certified <> 0)) OR num_positions_certified > "
                "num_positions_requested"
            ),
            "mustBe": 0,
        },
    ]


def build_quality_checks(gaps: dict[int, tuple[int, int, int]]) -> list[dict]:
    """The §15b invariants (module docstring)."""
    return [
        _state_total_check(),
        _status_count_check(),
        _reconcile_check(gaps),
        *_structure_checks(),
        *[_partition_check(axis) for axis in CATEGORICALS],
        *_value_checks(),
    ]


def _fmt_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def _plural(n: int, word: str) -> str:
    return f"{n:,} {word}" + ("" if n == 1 else "s")


def _partial_prose(facts: dict) -> str:
    """The FY2026 partial year and the October 2025 shutdown gap."""
    months = facts["partial_year_months"]
    window = facts["files"][f"FY{PARTIAL_YEAR}_Q3"]
    october = months["2025-10"]
    later = [v["national"] for m, v in months.items() if m != "2025-10"]
    return (
        f"FY{PARTIAL_YEAR} is PARTIAL: it holds decisions from "
        f"{_fmt_date(window['min_decision_date'])} through "
        f"{_fmt_date(window['window_end'])} only (DOL's cumulative year-to-date Q3 "
        "file) and will be replaced when DOL posts the full year; do not compare "
        f"it with complete years. October 2025 holds only {october['national']:,} "
        f"determinations nationally ({october['georgia']} in Georgia) against "
        f"{min(later):,}-{max(later):,} in each later month - the October 1 - "
        "November 12, 2025 federal government shutdown."
    )


def _national_prose(facts: dict) -> str:
    """The national reproduction and its two documented residuals."""
    diffs = []
    for year, v in sorted(facts["national"].items()):
        d = v["rule_minus_pdf"]
        if any(d.values()):
            diffs.append(
                f"FY{year} has {d['certified']} more certified applications and "
                f"{d['positions_certified']} more positions certified and requested "
                f"than DOL's {v['dol_pdf']['certified']:,} / "
                f"{v['dol_pdf']['positions_certified']:,}"
            )
    return (
        "Nationally the same rows and rule reproduce DOL's applications processed "
        "(certified, denied, withdrawn) and positions requested and certified "
        "exactly in every year except two - "
        + "; ".join(diffs)
        + " - a few re-determined cases that the quarter files carry twice and "
        "that DOL's own tabulation resolves differently from the one-row-per-case "
        "rule. The difference is national only: Georgia's figures match DOL "
        "exactly."
    )


def _coverage_prose(facts: dict) -> str:
    """Fiscal-year basis, quarter-file dedup, DOL's rule, the published match."""
    dedup = facts["dedup"]
    collapsed = "; ".join(
        f"FY{y} {d['union_rows']:,} rows -> {d['distinct_cases']:,} cases"
        for y, d in sorted(dedup.items())
        if d["dropped_rows"]
    )
    published = ", ".join(
        f"FY{y} {v:,}" for y, v in DOL_SELECTED_STATISTICS_GA_CERTIFIED.items()
    )
    return (
        "Federal fiscal years (October 1 - September 30), not calendar years: "
        "`year` is the fiscal year in which DOL's Office of Foreign Labor "
        "Certification issued its determination on the labor condition "
        "application (LCA) - its decision date - the basis DOL itself reports "
        "on. DOL publishes each year as quarterly disclosure files, some of them "
        "cumulative year-to-date extracts that repeat earlier quarters and some "
        "carrying a case re-determined within the year twice, so each year here "
        "is the union of its quarter files with one row per case number, the "
        f"latest determination kept ({collapsed}). Counting follows DOL's rule: "
        "positions certified are the positions on LCAs certified in the year, "
        "including LCAs certified and then withdrawn by the employer within the "
        "same year; positions requested are the positions on every LCA decided "
        "in the year except those certified in an EARLIER year and withdrawn in "
        "this one, whose positions DOL counted in the year they were certified. "
        "With that rule Georgia's statewide positions certified equal DOL's "
        "published LCA Selected Statistics ('positions certified' by state of "
        f"employment) exactly in every year DOL lists Georgia ({published}); the "
        f"FY{PARTIAL_YEAR} statistics list only the top 10 states and Georgia is "
        f"not among them. {_national_prose(facts)} {_partial_prose(facts)}"
    )


def _lca_prose(facts: dict) -> str:
    """An LCA is not a visa; how one case can count in two years."""
    recur = facts["georgia_cases_in_more_than_one_year"]["cases"]
    return (
        "An LCA is not a visa. Certified positions are employer attestations "
        "about wages and working conditions that DOL approves BEFORE the employer "
        "petitions USCIS (where cap-subject H-1B petitions go through the annual "
        "lottery) and before any worker is admitted, so they overstate H-1B "
        "employment: employers certify more positions than they fill, a petition "
        "can lose the lottery or be denied, and one worker can generate several "
        "LCAs (a new job, a change of employer, an amendment or an extension "
        "each needs one). DOL counts a 'Certified - Withdrawn' LCA as certified "
        "in the fiscal year of its original certification, and a case "
        "re-determined in a later fiscal year - typically certified in one year "
        "and withdrawn in the next - counts in both years: as a certification in "
        "the first and as an application with no positions in the second "
        f"({_plural(recur, 'Georgia case')} appear in two years)."
    )


def _recovery_prose(facts: dict, gaps: dict[int, tuple[int, int, int]]) -> str:
    """Blank DOL counties: the FY2025 Q4 blackout, the ZIP fallback, its risk."""
    rec = facts["zip_recovery"]
    agree = facts["zip_county_agreement"]
    q3, allyears = agree["fy2025_q3"], agree["all_years"]
    blank_rate = agree["fy2025_blank_county"]
    blank = sum(r["blank_county_rows"] for r in rec.values())
    by_address = sum(r["placed_by_address_rows"] for r in rec.values())
    placed = sum(r["recovered_rows"] for r in rec.values())
    straddling = sum(r["recovered_in_straddling_zips"] for r in rec.values())
    fy25 = rec.get("2025", {})
    fy25_total = EXPECTED_GEORGIA[2025][0]
    fy25_q4_georgia = EXPECTED_FILE_PROFILE[(2025, 4)][
        FILE_PROFILE_KEYS.index("georgia_rows")
    ]
    text = (
        "DOL left the worksite county blank on most LCAs decided July 1 - "
        "September 30, 2025 (the FY2025 Q4 file): "
        f"{fy25.get('blank_county_rows', 0):,} of that quarter's "
        f"{fy25_q4_georgia:,} Georgia LCAs (FY2025 has {fy25_total:,} in all), "
        f"holding {fy25.get('blank_county_positions_certified', 0):,} "
        "positions certified; the quarter's other Georgia LCAs keep DOL's "
        "county. "
        f"Of the {_plural(blank, 'Georgia LCA')} with no usable county across "
        f"all years, {by_address:,} are placed by their street address (above) "
        f"and {placed:,} of the rest in the county holding most of the "
        "population of their worksite ZIP code (2020 Census ZIP-county "
        f"crosswalk); {straddling:,} of those sit in ZIPs that straddle a county "
        "line. Where the street address (geocoded, or placed by property "
        "records) locates an LCA with certainty, the "
        "ZIP's dominant county is the address's county on "
        f"{blank_rate['agreement_rate']:.1%} of the FY2025 LCAs DOL left blank "
        f"({q3['agreement_rate']:.1%} of FY2025 Q3 LCAs, "
        f"{allyears['agreement_rate']:.1%} over all years), so roughly "
        f"{1 - blank_rate['agreement_rate']:.0%} of the ZIP-recovered FY2025 "
        "counties may be a neighboring county."
    )
    for year, (cert, req, n) in sorted(gaps.items()):
        if n:
            zips = ", ".join(rec[str(year)]["unplaced_postal_codes"])
            text += (
                f" {_plural(n, f'FY{year} LCA')} could not be placed (worksite ZIP "
                f"{zips}: not a Georgia ZIP in the crosswalk) and count in the "
                f"statewide rows only, so FY{year}'s county rows sum to "
                f"{_plural(n, 'application')}, {_plural(req, 'position')} "
                f"requested and {_plural(cert, 'position')} certified fewer than "
                "the state row."
            )
    return text


def _override_prose(facts: dict) -> str:
    """The address rule, then the ZIP-based override, with their counts."""
    return (
        address_placement_prose(facts["address_placement"], "LCA")
        + " "
        + county_override_prose(
            facts["county_overrides"],
            "LCA",
            examples="such as Fulton for a Cumming worksite in Forsyth County, or "
            "Decatur County for the city of Decatur in DeKalb",
            after_address=True,
        )
    )


def _geography_prose(facts: dict, gaps: dict[int, tuple[int, int, int]]) -> str:
    local = facts["local_county_spellings"]
    forsythe = [r for r in local if r["handling"] == "FORSYTH"]
    forsythe_n = sum(r["applications"] for r in forsythe)
    forsythe_years = "/".join(sorted({f"FY{r['fiscal_year']}" for r in forsythe}))
    return (
        "Geography is the LCA's FIRST worksite (worksite state 'GA', county and "
        "ZIP), DOL's own state-of-employment basis. An LCA may list up to ten "
        "worksites; the others (in DOL's separate worksite files, not used here) "
        "may lie in other counties or states, so each LCA is counted once, at "
        "its first worksite, and an LCA whose first worksite is outside Georgia "
        "is not counted even if it lists a Georgia site (DOL's worksite files "
        "show about 3,400 such LCAs a year). Employer, agent, attorney and "
        "preparer addresses are never used. "
        f"{_override_prose(facts)} {_recovery_prose(facts, gaps)} The worksite "
        "county spelled 'FORSYTHE' "
        f"({_plural(forsythe_n, f'{forsythe_years} LCA')}) is Forsyth, and "
        "'GEORGIA' given as a "
        "county is treated as blank."
    )


def _categorical_prose() -> str:
    return (
        "`case_status` is DOL's determination with DOL's rule made explicit: "
        "'certified' and 'certified_withdrawn' (certified this fiscal year, then "
        "withdrawn by the employer in the same year) together are DOL's certified "
        "applications; 'withdrawn' and 'certified_withdrawn_earlier_year' "
        "(certified in an earlier fiscal year, withdrawn in this one; no "
        "positions) together are DOL's withdrawn applications; 'denied' is "
        "DOL's denied. `occupation_group` groups the SOC code: DOL's files switch "
        "from the 2010 to the 2018 SOC during FY2022, so 'software_developers' "
        "joins 2010 15-1132 and 15-1133 to 2018 15-1252 (BLS crosswalk), and the "
        "other groups are SOC major groups, stable across the two vintages. "
        "`visa_class` is the program: H-1B, H-1B1 (Chile, Singapore) or E-3 "
        "(Australia) - all file the same LCA; filter it to 'h1b' for H-1B alone. "
        "County rows are totals only (every categorical 'all'); the breakdowns "
        "are statewide. No suppression: rows are applications (job slots), not "
        "people, so the domain's county small-cell rule does not apply, small "
        "county counts are published, and every zero is a real zero. Wages, "
        "employer identity, industry and the H-1B-dependent flag are not "
        "published here."
    )


def build_limitations(facts: dict, gaps: dict[int, tuple[int, int, int]]) -> str:
    return " ".join(
        [
            _coverage_prose(facts),
            _lca_prose(facts),
            _geography_prose(facts, gaps),
            _categorical_prose(),
        ]
    )


CONTRACT_DESCRIPTION = (
    "Positions certified by the U.S. Department of Labor on labor condition "
    "applications (LCAs) for H-1B specialty-occupation workers - and the H-1B1 "
    "(Chile, Singapore) and E-3 (Australia) programs that file the same form - "
    "at Georgia worksites, by federal fiscal year: the job slots DOL's Office "
    "of Foreign Labor Certification (OFLC) certified, with the positions "
    "requested and the number of applications decided. Statewide by case "
    "outcome, occupation group and visa program, and by the county of the "
    "LCA's first worksite. From OFLC's LCA program disclosure data, FY2020 "
    "through the third quarter of FY2026. An LCA precedes the H-1B petition and "
    "the cap lottery: certified positions are not visas issued or workers "
    "hired."
)


def build_columns(facts: dict) -> list[dict]:
    """Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level."""
    window = facts["files"][f"FY{PARTIAL_YEAR}_Q3"]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                "Federal fiscal year (October 1 - September 30; FY2025 = October "
                "1, 2024 - September 30, 2025) of DOL's determination on the LCA "
                "(its decision date), NOT the calendar year. "
                f"FY{FISCAL_YEARS[0]}-FY{PARTIAL_YEAR}. FY{PARTIAL_YEAR} is "
                f"partial: decisions through {_fmt_date(window['window_end'])} "
                "only, with October 2025 nearly empty (the October 1 - November "
                "12, 2025 federal shutdown); it will be replaced by the full-year "
                "files."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS of the county of the LCA's first worksite. NULL on "
                "statewide rows. "
                + address_column_prose(facts["address_placement"], "LCA")
                + " "
                + county_override_column_prose(facts["county_overrides"], "LCA")
                + " Where DOL left the worksite county blank (most "
                "LCAs decided July 1 - September 30, 2025, plus "
                f"{EXPECTED_ZIP_RECOVERY[2020][0]} FY2020 LCAs) "
                "the county comes from the street address or, failing that, "
                "the worksite ZIP code's population-dominant county; LCAs "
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
                "DOL's decision: certified, certified then withdrawn, withdrawn, "
                "denied, or all."
            ),
            "description": (
                "OFLC's determination, with DOL's counting rule for 'Certified - "
                "Withdrawn' cases applied: 'certified'; 'certified_withdrawn' "
                "(certified in this fiscal year and withdrawn by the employer in "
                "the same year - DOL counts it certified); "
                "'certified_withdrawn_earlier_year' (certified in an earlier "
                "fiscal year and withdrawn in this one - DOL counts it as a "
                "withdrawn application and its positions in neither total, so "
                "its positions are 0 here); 'withdrawn' (withdrawn by the "
                "employer before a determination); 'denied'; 'all' = every "
                "application. DOL's certified applications = 'certified' + "
                "'certified_withdrawn'; DOL's withdrawn = 'withdrawn' + "
                "'certified_withdrawn_earlier_year'. Statewide rows only; county "
                "rows are 'all'."
            ),
        },
        {
            "name": "occupation_group",
            "type": "string",
            "nullable": False,
            "validValues": OCCUPATION_GROUP_VALUES,
            "example": ALL,
            "label": "Occupation Group",
            "short_description": (
                "Occupation group of the job (SOC): software developers, other "
                "computer/math, engineering, management/business, "
                "education/health, other, all."
            ),
            "description": (
                "Occupation group of the job, from its Standard Occupational "
                "Classification (SOC) code: 'software_developers' (2018 SOC "
                "15-1252 Software Developers, and its 2010 predecessors 15-1132 "
                "Software Developers, Applications and 15-1133 Software "
                "Developers, Systems Software); 'other_computer_mathematical' "
                "(every other SOC 15 Computer and Mathematical occupation: systems "
                "analysts, QA testers, IT project managers, data scientists, "
                "...); 'architecture_engineering' (SOC 17); "
                "'management_business_finance' (SOC 11 Management and 13 Business "
                "and Financial Operations, incl. computer and information systems "
                "managers); 'education_health' (SOC 25 Educational Instruction, "
                "29 Healthcare Practitioners, 31 Healthcare Support); 'other' "
                "(every other occupation: scientists, pilots, designers, ...); "
                "'all'. DOL's files use the 2010 SOC through FY2022 and the 2018 "
                "SOC from FY2022; the groups are stable across the switch. "
                "Statewide rows only; county rows are 'all'."
            ),
        },
        {
            "name": "visa_class",
            "type": "string",
            "nullable": False,
            "validValues": VISA_CLASS_VALUES,
            "example": ALL,
            "label": "Visa Program",
            "short_description": (
                "LCA program: H-1B, H-1B1 Chile, H-1B1 Singapore, E-3, all."
            ),
            "description": (
                "The program the LCA supports: 'h1b' (H-1B specialty occupation, "
                "about 97% of LCAs), 'h1b1_chile' / 'h1b1_singapore' (H-1B1 "
                "free-trade-agreement visas), 'e3_australia' (E-3 for Australian "
                "nationals); 'all' = every program. Filter to 'h1b' for H-1B "
                "alone. Statewide rows only; county rows are 'all'."
            ),
        },
        {
            "name": "num_positions_certified",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 26301,
            "label": "LCA Positions Certified",
            "short_description": (
                "H-1B (and H-1B1/E-3) worker positions DOL certified on LCAs in "
                "the fiscal year."
            ),
            "description": (
                "Worker positions on the LCAs OFLC certified in the fiscal year "
                "(sum of TOTAL_WORKER_POSITIONS over 'certified' and "
                "'certified_withdrawn' LCAs; 0 for every other status). An LCA is "
                "certified whole, never in part. Job slots attested by employers "
                "and approved by DOL before any USCIS petition or cap lottery - "
                "not visas issued or workers hired. Georgia's statewide total "
                "equals DOL's published 'positions certified' for Georgia exactly "
                "in FY2020-FY2025."
            ),
        },
        {
            "name": "num_positions_requested",
            "type": "int64",
            "unit": "count",
            "example": 26831,
            "label": "LCA Positions Requested",
            "short_description": "Worker positions the employers' LCAs requested.",
            "description": (
                "Worker positions on every LCA decided in the fiscal year (sum of "
                "TOTAL_WORKER_POSITIONS), except LCAs certified in an earlier "
                "fiscal year and withdrawn in this one (DOL's rule; 0 on "
                "'certified_withdrawn_earlier_year' rows). Positions certified "
                "divided by positions requested is the share certified."
            ),
        },
        {
            "name": "num_applications",
            "type": "int64",
            "unit": "count",
            "example": 22251,
            "label": "Applications",
            "short_description": "LCAs DOL decided in the fiscal year.",
            "description": (
                "Number of labor condition applications (Form ETA-9035/9035E) on "
                "which OFLC issued a determination in the fiscal year - "
                "certified, withdrawn or denied, one per case number (DOL's "
                "'applications processed'). Includes the earlier-year "
                "certifications withdrawn this year, which carry no positions."
            ),
        },
    ]


def emit_contract(facts: dict, gaps: dict[int, tuple[int, int, int]]) -> None:
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="H-1B Labor Condition Application Positions",
        summary=(
            "H-1B (and H-1B1/E-3) worker positions the Labor Department certified "
            "for Georgia worksites each fiscal year, by county, occupation, visa "
            "program and outcome."
        ),
        description=CONTRACT_DESCRIPTION,
        usage=(
            "Star-schema fact table. State rows (county_fips NULL) carry the full "
            "case_status x occupation_group x visa_class cross product with 'all' "
            "totals - filter all three to 'all' for Georgia's total, and sum a "
            "breakdown's non-'all' values only with the other two fixed. County "
            "rows are totals (every categorical 'all') on a complete 159-county "
            "grid with real zeros. `year` is the federal fiscal year; the last "
            "year is partial. Read directly with DuckDB over Parquet."
        ),
        columns=build_columns(facts),
        source=(
            "U.S. Department of Labor, Employment and Training Administration, "
            "Office of Foreign Labor Certification: LCA (H-1B, H-1B1, E-3) program "
            "disclosure data (Performance Data), FY2020-FY2026 Q3"
        ),
        source_url=SOURCE_URL,
        update_frequency="quarterly",
        year_range=(FISCAL_YEARS[0], FISCAL_YEARS[-1]),
        limitations=build_limitations(facts, gaps),
        quality_checks=build_quality_checks(gaps),
        # No suppression: exempt topic (rows are applications), so every zero
        # is real and no metric is ever NULL.
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        search_aliases={
            "en": [
                "H-1B visas",
                "work visas",
                "visa sponsorship",
                "skilled immigrants",
                "migrant tech workers",
                "high-skilled immigration",
                "foreign workers",
                "specialty occupation jobs",
                "tech worker visas",
                "LCA filings",
            ],
            "es": [
                "visas H-1B",
                "visas de trabajo",
                "patrocinio de visa",
                "trabajadores extranjeros",
                "inmigrantes calificados",
                "migrantes calificados",
                "inmigración laboral",
                "empleos especializados",
                "trabajadores de tecnología",
                "solicitudes LCA",
            ],
        },
    )


# =============================================================================
# 9. main()
# =============================================================================


def read_georgia_applications(manifest: TransformManifest, facts: dict) -> pl.DataFrame:
    """Every fiscal year in turn (its quarter files one at a time); Georgia rows."""
    by_year: dict[int, list[DisclosureFile]] = {}
    for dfile in list_disclosure_files():
        by_year.setdefault(dfile.fiscal_year, []).append(dfile)
    if sorted(by_year) != FISCAL_YEARS:
        raise ValueError(f"fiscal years {sorted(by_year)} != {FISCAL_YEARS}")
    frames = [read_fiscal_year(y, by_year[y], manifest, facts) for y in FISCAL_YEARS]
    return pl.concat(frames)


def new_facts() -> dict:
    """The empty facts record every run fills in."""
    return {"files": {}, "dedup": {}, "national": {}, "georgia_profile": {}}


def georgia_worksite_addresses() -> pl.DataFrame:
    """Every Georgia LCA's first-worksite address parts.

    For ``geocode_worksites`` only (it geocodes the distinct addresses into
    bronze); reads the bronze exactly as a run does and writes nothing.
    """
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    apps = read_georgia_applications(manifest, new_facts())
    return worksite_address_parts(
        apps, WORKSITE_STREET_COL, "WORKSITE_CITY", "WORKSITE_POSTAL_CODE"
    )


def prepare_applications(
    manifest: TransformManifest,
    facts: dict,
    extra_columns: Sequence[str] = (),
) -> pl.DataFrame:
    """Georgia applications with metrics, categoricals and county placed.

    ``extra_columns`` (columns kept by ``read_fiscal_year``, e.g.
    ``WAGE_COLUMNS`` or ``_status_rule``) are carried through for the sibling
    ``h1b_wage_offers`` topic, which reads the same LCAs with the same county
    placement; this topic passes none.
    """
    apps = read_georgia_applications(manifest, facts)
    record_case_status(apps, manifest, facts)
    apps = map_visa_class(apps, manifest, facts)
    apps = map_occupation_group(apps, manifest, facts)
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
    years = pl.DataFrame({"year": FISCAL_YEARS}, schema={"year": pl.Int32})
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
        "dol_selected_statistics_georgia_positions_certified",
        {
            "pinned": {
                str(y): v for y, v in DOL_SELECTED_STATISTICS_GA_CERTIFIED.items()
            },
            "fy2026": "not published (Georgia outside DOL's top 10; 10th is Utah "
            "at 17,628); the rule's 17,316 is pinned from the bronze",
            "result": "gold Georgia totals equal DOL exactly (else hard fail)",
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
        "LCA_Worksites workbooks (7: every worksite of each LCA; not additive - a "
        "case's workers repeat at each site; the FY2026 Q3 extract is "
        "incomplete), record-layout PDFs (14) and selected-statistics PDFs (7; "
        "audit references, figures pinned in DOL_SELECTED_STATISTICS_*)",
    )
    manifest.add_note(
        "wages_deferred",
        "WAGE_RATE_OF_PAY_FROM / PREVAILING_WAGE are not read in v1 (see the "
        "module docstring); no §4b mask is applied.",
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    started = time.monotonic()
    if STATE_CELLS_PER_YEAR > CATEGORICAL_BUDGET:
        raise ValueError(
            f"categorical cross product {STATE_CELLS_PER_YEAR} exceeds the budget"
        )
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    facts = new_facts()

    # 1. Georgia applications: each fiscal year's quarter files unioned and
    #    deduplicated (one workbook converted at a time), then recoded + placed.
    apps = prepare_applications(manifest, facts)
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

    # 4. No §4b masks (wages are not aggregated here). Hard totals, then
    #    pre-export sanity.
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
    logger.info(
        f"{TOPIC} transform complete: {combined.height:,} rows in "
        f"{time.monotonic() - started:.0f}s"
    )


if __name__ == "__main__":
    main()
