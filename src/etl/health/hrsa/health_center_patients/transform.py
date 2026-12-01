"""Transform HRSA UDS patients by ZIP code into health_center_patients.

How many patients of federally funded health centers (Health Center Program
awardees and FQHC Look-Alikes) live in each Georgia county and the state, by
primary insurance, 2005 on. HRSA's Uniform Data System (UDS) reports each
health center's patients by home ZIP code; this topic allocates each ZIP's
patients to Georgia counties by 2020 Census population and sums them. Every
figure is our allocation, not a count by county.

Bronze: ``data/bronze/health/hrsa/health_center_patients/`` (structure doc +
catalog entry C6.2 of ``docs/health-data-sources.md``): one national workbook
per reporting year, ``H80-YYYY.xlsx`` (awardees, 2000-2025) and
``LAL-YYYY.xlsx`` (Look-Alikes, 2012-2025), personal columns stripped at
bronze. Only the ZIP sheet is used (``tblGranteeZipCodes`` 2005-2010,
``GranteeZipCodes`` 2011, ``HealthCenterZipCodes`` 2012-2025) plus the
awardee-information sheet's id and state (and, for the H80/LAL overlap check
only, the organization name and address); 2000-2004 have no ZIP sheet, so gold
starts in 2005. Three checks read other sheets: Table 3A (2011-2012), Table 5
headers and UIIDInfo (virtual visits). ZIP-to-county shares come from
``census/reference/zcta`` and ``census/reference/blocks``, and the ZCTA of a
ZIP that is not one from ``health/reference/hrsa_zip_zcta_crosswalk``, all
through ``src/etl/health/_zip_county.py`` (this topic's ``bronze:`` list).

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a health center patient (a person with at least one
countable visit in the year) living in a ZIP code. The insurance cells are a
partition of the ZIP total (checked on every bronze row), so ``insurance`` is
a categorical with an ``all`` total, one family.

Key metric (§4c): ``num_patients`` (``count``): the topic is a headcount. No
``metric_component`` and no ``pooled_rates``: there is no rate. No per-1,000
rate is served (a county population series would be our calculation).

Design decisions (made by the caller, 2026-10-28; judgment items in the run
report):

1. **Filter on the patient's ZIP, not the awardee's state.** Bronze is
   national. A ``ZipCode`` row is kept when its normalized ZIP
   (``_zip_county.normalize_zip``: strip, left-pad to 5 digits) is a Georgia
   ZIP (``is_georgia_zip``: 300-319, 398, 399, plus 36855). Normalizing first
   matters: 2020 lost the leading zeros of 8,213 ZIPs (``3101`` is New
   Hampshire's ``03101``), 2008-2009 carry values like ``4103 ``. Georgia-ZIP
   patients of out-of-state awardees (Chattanooga's, for example) are kept and
   counted on the manifest; Georgia awardees' patients in other states are
   dropped.
2. **H80 and LAL are summed** (no ``program`` column): Georgia Look-Alikes are
   0-2 a year. LAL Georgia-ZIP patients are recorded per year. One Georgia
   organization (BHCMISID 0443690) filed both an awardee and a Look-Alike
   report in 2012 and 2013, with different ZIP lists: both are summed (a
   possible double count of people seen under both), listed on the manifest
   (``h80_lal_overlap``) and in ``limitations``.
3. **Allocation.** Each kept ZIP row's numeric cells (the total and each
   insurance cell, independently, by the same shares) are split across
   Georgia counties by the ZCTA's 2020 population shares
   (``_zip_county.allocate``); the part matching residents of another state
   (ZCTAs 30165, 30741, 36855 cross the state line) is left out. 2020 shares
   are used for every year. The unrounded allocations are summed per county x
   insurance x year and only the published figures are rounded to whole
   patients (half away from zero): the topic is a headcount of people, a
   tenth of a patient is false precision, and the rounding error (at most 0.5
   a cell) is far below the unplaced share. So rounded insurance rows need
   not add exactly to ``all``.
4. **Non-ZCTA ZIPs through HRSA's crosswalk (Shane, 2026-10-30).** A
   Georgia ZIP that is not a 2020 ZCTA (PO boxes, single-organization ZIPs;
   0.24-1.22% of patients a year) takes the ZCTA HRSA's ZIP Code to ZCTA
   crosswalk assigns it (the ZCTA around its ZIP point; the points are
   Esri's, via HRSA) and is then allocated like that ZCTA
   (``_zip_county.resolve_zcta``). The data year's own edition is used
   (2022-2025), else the nearest usable one: 2005-2021 use the 2022 edition,
   because the 2021 edition is on 2010-based ZCTAs and fails the helper's
   2020 checks. The Georgia rows of the four usable editions are identical.
5. **Unplaced, never filled.** (a) ZIPs in neither source (retired or
   invalid ZIPs, such as ``31251`` in 2012 and ``30393`` in 2006); (b)
   suppressed cells ``--`` (1-15 patients), confidential ``---`` and ``-``
   (no entry), and the four empty 2008 cells, all NULL, never 0; (c) the
   ``Other ZIP Codes`` / ``Others`` and ``Unknown Residence`` / ``Unknown``
   rows (2011 on; 2005-2010 have none). All are counted per year on the
   manifest (``per_year``), with the Georgia-ZIP patients the shares put out
   of state. Every year, placed (unrounded) + unplaced ZIPs + out-of-state
   remainder must equal the numeric Georgia-ZIP total; the totals and
   non-ZCTA figures must equal the zcta bronze report's table, and the
   crosswalk-placed and unplaced figures the crosswalk bronze report's
   (both pinned).
6. **Insurance.** ``all`` (the total column) for every year; ``uninsured``,
   ``medicaid_chip_other_public``, ``medicare``, ``private`` from 2013. On
   every bronze row with the four insurance cells and the total numeric, the
   four add up exactly to the total (no exception in any year, national; the
   run stops otherwise), and no row has a positive insurance cell beside a
   non-numeric total. In gold the insurance rows add up to less than ``all``
   (insurance cells are suppressed far more often than totals); no residual
   or unknown-insurance row is computed (it would undo suppression).
7. **Rows.** 159 counties x insurance x year, zero-filled (a county with
   nothing placed is 0), plus a Georgia row per year x insurance that is
   exactly the sum of the published (rounded) county rows, so it undoes no
   suppression. ``tract_geoid`` is always NULL. ``zero_is_real=False``: a 0
   can hide suppressed patients, patients in an Other ZIP Codes row, or under
   half a patient allocated.
8. **Users are patients.** 2005-2011 call the column "users"
   (``gz_lngUsers``, ``NumberofUsers``), 2012 on "patients". HRSA's own
   2010-2011 crosswalk maps ``gz_lngUsers`` to ``NumberofPatients``, and every
   run checks that in 2011 (labelled users) and 2012 each awardee's ZIP rows
   bracket its Table 3A "Total Patients" (numeric cells plus 1-15 per
   suppressed cell). 2005-2010 workbooks have no Other ZIP Codes or Unknown
   Residence rows, yet their ZIP rows still fall short of Table 3A by a few
   percent, as later years' do (Georgia awardees: 92-97% of Table 3A in
   2005-2010, about 96-97% from 2011), so 2011 is no break in the series. Two
   2008 awardees' ZIP rows exceed their Table 3A (gi_lngGranteeID 265, Hawaii,
   and 968, South Carolina, whose 2008 ZIP list is 3.6 times its Table 3A and
   has 5 Georgia-ZIP rows); both are kept as published (open question).
9. **Virtual visits.** Table 5 gains a "Virtual Visits (b2)" column in the
   2020 workbook (checked every run against 2019): UDS counts virtual visits
   from 2020, so someone seen only by video or phone may be a patient from
   then (our reading; the patient definition itself is not in bronze).

Reading: the ZIP and information sheets are read with
``pl.read_excel(engine="calamine", infer_schema_length=0)`` (every value a
string), not ``read_bronze_file``, which would turn ``--``, ``---`` and ``-``
into NULL and lose the distinction. Headers are normalized by removing
spaces (2015-2020 spell them with spaces); each era's column set is pinned
exactly (rename coverage, §4.1) and ``PrivateInsurancePatients`` (2013-2014)
maps to ``private``. A count cell that is neither digits nor a known marker
stops the run. Read loss: the sheet's declared row count (its XML
``dimension``) against the rows read; where they differ the skipped rows are
confirmed entirely empty with openpyxl and recorded with a note (2005: one
empty row, the structure doc's empty-ZIP row). Awardees join the information
sheet on ``gi_lngGranteeID`` (2005-2010) or ``BHCMISID`` (2011 on); a ZIP-sheet
awardee missing from it stops the run.

Dedup tie-break: a documented no-op. Every gold cell is one group-by of the
allocated cells, as the collision guard and grain-uniqueness check confirm;
``sort_col="num_patients"`` would keep the larger count if a key repeated.

§4b masks: none. Counts are non-negative integers or markers (asserted).

Personal data: bronze is already stripped. Organization names and addresses
are read only for the H80/LAL overlap check and never carried toward gold;
gold has no names and no awardee ids.

Quality checks authored (§15b): counties sum exactly to the state row;
insurance values within ``all`` + 2 (rounding) per county-year; a complete
cube (one state row and 159 county rows per year x insurance; ``all`` only
before the first insurance year, all five from it); counts never NULL;
``tract_geoid`` always NULL; no year before the first ZIP sheet (2005).

Usage:
    uv run python -m src.etl.health.hrsa.health_center_patients.transform
"""

from __future__ import annotations

import logging
import re
import zipfile
from dataclasses import dataclass
from pathlib import Path

import fastexcel
import openpyxl
import polars as pl

from src.etl.health._zip_county import (
    ZCTA_SOURCE_CROSSWALK,
    ZCTA_SOURCE_ZCTA,
    ZipCounty,
    ZipZctaCrosswalk,
    allocate,
    allocation_text,
    crosswalk_text,
    is_georgia_zip,
    normalize_zip,
    read_zip_county,
    read_zip_zcta_crosswalk,
    resolve_zcta,
)
from src.etl.health.hrsa.download import CITATION, DOWNLOAD_PAGE, UDS_ROOT
from src.etl.health.reference.download import HRSA_XWALK_PAGE as XWALK_PAGE
from src.utils.crosswalks import load_counties_dimension
from src.utils.metadata import write_data_dictionary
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

TOPIC = "health_center_patients"
BRONZE_DIR = Path("data/bronze/health/hrsa/health_center_patients")
GOLD_DIR = Path("data/gold/health/health_center_patients")

FILE_RE = re.compile(r"^(H80|LAL)-(\d{4})\.xlsx$")
DOC_FILES = frozenset({"_provenance.md", "bronze-data-structure.md"})
AWARDEE, LOOK_ALIKE = "H80", "LAL"
FIRST_ZIP_SHEET_YEAR = 2005  # 2000-2004 workbooks have no ZIP sheet
GEORGIA = "GA"
NUM_GEORGIA_COUNTIES = 159
SUPPRESSED_MAX = 15  # "--" = a patient count of 1-15 (Coversheet)

ZIP_SHEETS = ("tblGranteeZipCodes", "GranteeZipCodes", "HealthCenterZipCodes")
INFO_SHEETS = ("tblGranteeInfo", "GranteeInfo", "HealthCenterInfo")

# =============================================================================
# 2. Source layout: ZIP-sheet eras (headers with spaces removed), markers
# =============================================================================

ALL = "all"
INSURANCE_VALUES = [
    ALL,
    "uninsured",
    "medicaid_chip_other_public",
    "medicare",
    "private",
]
_INSURANCE_CELLS = {
    "None_UninsuredPatients": "uninsured",
    "Medicaid_CHIP_OtherPublicPatients": "medicaid_chip_other_public",
    "MedicarePatients": "medicare",
}


@dataclass(frozen=True)
class Era:
    """One ZIP-sheet layout: its exact columns and what each count column is."""

    columns: tuple[str, ...]
    id_col: str
    zip_col: str
    type_col: str | None
    counts: dict[str, str]  # bronze count column -> insurance value


# Most specific first (detect_era_by_columns takes the first full match).
ERAS: dict[str, Era] = {
    "d2_insurance_2015_on": Era(
        ("BHCMISID", "GrantNumber", "ReportingYear", "ZipCode", "ZipCodeType",
         *_INSURANCE_CELLS, "PrivatePatients", "TotalNumberofPatients"),
        "BHCMISID", "ZipCode", "ZipCodeType",
        {"TotalNumberofPatients": ALL, **_INSURANCE_CELLS,
         "PrivatePatients": "private"},
    ),
    "d1_insurance_2013_2014": Era(
        ("BHCMISID", "GrantNumber", "ReportingYear", "ZipCode", "ZipCodeType",
         *_INSURANCE_CELLS, "PrivateInsurancePatients", "TotalNumberofPatients"),
        "BHCMISID", "ZipCode", "ZipCodeType",
        {"TotalNumberofPatients": ALL, **_INSURANCE_CELLS,
         "PrivateInsurancePatients": "private"},
    ),
    "c_total_2012": Era(
        ("BHCMISID", "GrantNumber", "ReportingYear", "ZipCode", "NumberofPatients",
         "ZipCodeType"),
        "BHCMISID", "ZipCode", "ZipCodeType", {"NumberofPatients": ALL},
    ),
    "b_users_2011": Era(
        ("BHCMISID", "GrantNumber", "ZipCode", "NumberofUsers", "ZipCodeType"),
        "BHCMISID", "ZipCode", "ZipCodeType", {"NumberofUsers": ALL},
    ),
    "a_users_2005_2010": Era(
        ("gz_lngZipID", "gi_lngGranteeID", "gz_txtZipCode", "gz_lngUsers"),
        "gi_lngGranteeID", "gz_txtZipCode", None, {"gz_lngUsers": ALL},
    ),
}  # fmt: skip
ERA_SIGNATURES = {name: list(era.columns) for name, era in ERAS.items()}
# Every bronze count column -> gold insurance value (recorded on the manifest).
INSURANCE_MAP = {src: ins for era in ERAS.values() for src, ins in era.counts.items()}

# Information sheet: awardee id, state, and (overlap check only) name/address.
INFO_LAYOUTS = {
    "health_center_info": ("BHCMISID", "HealthCenterState", "HealthCenterName",
                           "HealthCenterStreetAddress", "HealthCenterCity"),
    "grantee_info_2011": ("BHCMISID", "GranteeState", "GranteeName",
                          "GranteeAddress", "GranteeCity"),
    "tbl_grantee_info": ("gi_lngGranteeID", "gi_txtState", "gi_txtName",
                         "gi_txtStreetAddress", "gi_txtCity"),
}  # fmt: skip
INFO_SIGNATURES = {name: list(cols) for name, cols in INFO_LAYOUTS.items()}

ZIP_ROW, OTHER_ZIPS, UNKNOWN_RESIDENCE = (
    "zip_code",
    "other_zip_codes",
    "unknown_residence",
)
ZIP_CODE_TYPE_MAP = {
    "ZipCode": ZIP_ROW,
    "Other ZIP Codes": OTHER_ZIPS,  # 2013 on
    "Other Zip Codes": OTHER_ZIPS,  # 2012
    "Others": OTHER_ZIPS,  # 2011
    "Unknown Residence": UNKNOWN_RESIDENCE,  # 2012 on
    "Unknown": UNKNOWN_RESIDENCE,  # 2011
}

# Cell markers (Coversheet footnotes). An empty cell (2008: four) is like "-".
NUMERIC, SUPPRESSED, CONFIDENTIAL, NO_ENTRY, EMPTY = (
    "numeric", "suppressed", "confidential", "no_entry", "empty",
)  # fmt: skip
MARKERS = {"--": SUPPRESSED, "---": CONFIDENTIAL, "-": NO_ENTRY}
DIGITS = r"^\d+$"

# Pins from the zcta bronze report ("Coverage of the three ZIP-coded topics'
# bronze"): per year, numeric Georgia-ZIP patients (all, H80 + LAL) and the
# non-ZCTA ZIPs, their numeric patients and their suppressed total cells. A
# re-pull that changes any of them stops the run.
BRONZE_REPORT_PINS: dict[int, tuple[int, int, int, int]] = {
    2005: (218_415, 113, 953, 122), 2006: (229_515, 101, 2_266, 102),
    2007: (243_466, 103, 1_385, 92), 2008: (265_100, 85, 2_145, 0),
    2009: (283_997, 93, 2_061, 72), 2010: (296_640, 64, 2_052, 41),
    2011: (304_201, 65, 1_692, 39), 2012: (311_301, 133, 3_811, 131),
    2013: (330_722, 104, 2_071, 86), 2014: (354_900, 75, 2_466, 45),
    2015: (385_953, 76, 2_562, 39), 2016: (436_687, 90, 2_351, 59),
    2017: (471_196, 84, 2_469, 45), 2018: (528_684, 82, 2_024, 53),
    2019: (566_501, 69, 2_175, 33), 2020: (600_942, 71, 2_039, 42),
    2021: (636_835, 56, 1_974, 17), 2022: (642_557, 60, 1_885, 30),
    2023: (685_230, 69, 1_919, 33), 2024: (722_668, 58, 1_821, 17),
    2025: (741_228, 49, 1_755, 17),
}  # fmt: skip
# Pins from the crosswalk bronze report (health/reference/
# hrsa_zip_zcta_crosswalk, "Coverage of the two topics' bronze"): per year,
# the non-ZCTA ZIPs HRSA's crosswalk places (any cell) and their numeric
# patients, then the ZIPs in neither source and their numeric patients
# (insurance all). A re-pull of either bronze that changes them stops the run.
CROSSWALK_PINS: dict[int, tuple[int, int, int, int]] = {
    2005: (85, 883, 28, 70), 2006: (70, 1_316, 31, 950),
    2007: (83, 1_385, 20, 0), 2008: (73, 2_084, 12, 61),
    2009: (69, 1_692, 24, 369), 2010: (64, 2_052, 0, 0),
    2011: (65, 1_692, 0, 0), 2012: (106, 2_169, 27, 1_642),
    2013: (97, 2_040, 7, 31), 2014: (63, 2_448, 12, 18),
    2015: (63, 2_504, 13, 58), 2016: (79, 2_351, 11, 0),
    2017: (82, 2_469, 2, 0), 2018: (78, 1_987, 4, 37),
    2019: (66, 2_148, 3, 27), 2020: (70, 2_039, 1, 0),
    2021: (48, 1_974, 8, 0), 2022: (52, 1_638, 8, 247),
    2023: (66, 1_919, 3, 0), 2024: (56, 1_722, 2, 99),
    2025: (48, 1_755, 1, 0),
}  # fmt: skip
ACCOUNTING_TOLERANCE = 1e-6  # patients; float sums of shares

# Checks on other sheets (decisions 8 and 9).
TABLE3A_TOTAL = {  # per ZIP-sheet era: Table 3A "Total Patients" (male, female)
    "b_users_2011": ("Table3A", "BHCMISID",
                     ("TotalPatients-MalePatients", "TotalPatients-FemalePatients")),
    "c_total_2012": ("Table3A", "BHCMISID", ("T3a_L39_Ca", "T3a_L39_Cb")),
}  # fmt: skip
VIRTUAL_VISITS_FIRST_YEAR = 2020
VIRTUAL_VISIT_COLUMN = re.compile(r"^T5_L\w+_Cb2$")

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_METRIC = "num_patients"
METRIC_COLUMNS = [KEY_METRIC]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "insurance",
    KEY_METRIC,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "insurance": pl.Utf8,
    KEY_METRIC: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "insurance"]
DEDUP_KEYS = {
    "county": ["year", "county_fips", "insurance"],
    "state": ["year", "insurance"],
}
# Four rounded insurance cells can exceed their rounded all by at most 2.
INSURANCE_ROUNDING_SLACK = 2


# =============================================================================
# 4. Quality checks (§15b)
# =============================================================================


def quality_checks(first_insurance_year: int) -> list[dict]:
    """The topic's cross-row invariants (the first insurance year from data)."""
    n_values = len(INSURANCE_VALUES)
    return [
        {
            "name": "counties_sum_to_state_row",
            "description": (
                "For every year and insurance value, the 159 county rows sum "
                "exactly to the Georgia row: the state row is the sum of the "
                "published (rounded) county figures, so it reveals no "
                "suppressed or unplaced patient."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, insurance,"
                f" SUM(CASE WHEN county_fips IS NOT NULL THEN {KEY_METRIC} END) AS c,"
                f" MAX(CASE WHEN county_fips IS NULL THEN {KEY_METRIC} END) AS s"
                " FROM {object} GROUP BY year, insurance) WHERE c IS DISTINCT FROM s"
            ),
            "mustBe": 0,
        },
        {
            "name": "insurance_values_within_all",
            "description": (
                "For every county and year with insurance rows, the four "
                "insurance values add up to at most the all row plus "
                f"{INSURANCE_ROUNDING_SLACK} (rounding): every bronze row's "
                "insurance cells add up to its total, and suppressed insurance "
                "cells are left out, so the insurance rows are a subset of all."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips,"
                f" MAX(CASE WHEN insurance = '{ALL}' THEN {KEY_METRIC} END) AS a,"
                f" SUM(CASE WHEN insurance <> '{ALL}' THEN {KEY_METRIC} END) AS p,"
                f" COUNT(CASE WHEN insurance <> '{ALL}' THEN 1 END) AS n"
                " FROM {object} WHERE county_fips IS NOT NULL"
                " GROUP BY year, county_fips)"
                f" WHERE n > 0 AND (a IS NULL OR p > a + {INSURANCE_ROUNDING_SLACK})"
            ),
            "mustBe": 0,
        },
        {
            "name": "complete_cube_every_place",
            "description": (
                "Every year and insurance value has exactly one Georgia row and "
                "one row for each of the 159 counties (0 where nothing was "
                f"placed); years before {first_insurance_year} have only "
                f"insurance = '{ALL}', and every year from {first_insurance_year} "
                f"has all {n_values} insurance values."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT (SELECT COUNT(*) FROM (SELECT year, insurance,"
                " COUNT(*) FILTER (WHERE county_fips IS NULL) AS n_state,"
                " COUNT(DISTINCT county_fips) AS n_counties,"
                " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS n_county_rows"
                " FROM {object} GROUP BY year, insurance)"
                f" WHERE n_state <> 1 OR n_counties <> {NUM_GEORGIA_COUNTIES}"
                f" OR n_county_rows <> {NUM_GEORGIA_COUNTIES})"
                " + (SELECT COUNT(*) FROM (SELECT year,"
                " COUNT(DISTINCT insurance) AS k,"
                f" BOOL_OR(insurance = '{ALL}') AS has_all"
                " FROM {object} GROUP BY year) WHERE NOT has_all"
                f" OR (year < {first_insurance_year} AND k <> 1)"
                f" OR (year >= {first_insurance_year} AND k <> {n_values}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "num_patients_never_null",
            "description": (
                "Every row has a count: a county with nothing placed is 0, and "
                "suppressed cells are left out of the sums, never NULL."
            ),
            "dimension": "completeness",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL",
            "mustBe": 0,
        },
        {
            "name": "tract_geoid_always_null",
            "description": (
                "Structural fact: patients are allocated to counties only, so "
                "tract_geoid is always NULL."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "year_not_before_first_zip_sheet",
            "description": (
                "UDS workbooks have a patients-by-ZIP sheet from "
                f"{FIRST_ZIP_SHEET_YEAR}, so no year precedes it."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_ZIP_SHEET_YEAR}"
            ),
            "mustBe": 0,
        },
    ]


# =============================================================================
# 5. Bronze workbooks
# =============================================================================


@dataclass(frozen=True)
class Workbook:
    path: Path
    year: int
    program: str  # AWARDEE (H80) or LOOK_ALIKE (LAL)
    sheets: tuple[str, ...]


def discover_workbooks() -> list[Workbook]:
    """Every UDS workbook in bronze; an unexpected file stops the run."""
    found, unexpected = [], []
    for path in sorted(BRONZE_DIR.iterdir()):
        if not path.is_file() or path.name in DOC_FILES:
            continue
        match = FILE_RE.match(path.name)
        if match is None:
            unexpected.append(path.name)
            continue
        sheets = tuple(fastexcel.read_excel(path).sheet_names)
        found.append(Workbook(path, int(match.group(2)), match.group(1), sheets))
    if unexpected:
        raise FileNotFoundError(f"{BRONZE_DIR}: unexpected files {unexpected}")
    return found


def _one_sheet(wb: Workbook, candidates: tuple[str, ...]) -> str | None:
    hits = [s for s in wb.sheets if s in candidates]
    if len(hits) > 1:
        raise ValueError(f"{wb.path.name}: several of {candidates}: {hits}")
    return hits[0] if hits else None


def _declared_rows(path: Path, sheet: str) -> int:
    """Data rows the sheet's XML declares (its ``dimension``, minus the header)."""
    with zipfile.ZipFile(path) as z:
        workbook = z.read("xl/workbook.xml").decode()
        rels = z.read("xl/_rels/workbook.xml.rels").decode()
        rid = re.search(
            rf'<sheet [^>]*name="{re.escape(sheet)}"[^>]*r:id="([^"]+)"', workbook
        ).group(1)
        target = re.search(
            rf'<Relationship [^>]*(?:Id="{rid}"[^>]*Target="([^"]+)"'
            rf'|Target="([^"]+)"[^>]*Id="{rid}")',
            rels,
        )
        member = (target.group(1) or target.group(2)).lstrip("/")
        member = member if member.startswith("xl/") else f"xl/{member}"
        with z.open(member) as f:
            head = f.read(65_536).decode(errors="ignore")
    dim = re.search(r'<dimension ref="[A-Z]+\d+(?::[A-Z]+(\d+))?"', head)
    if dim is None or dim.group(1) is None:
        raise ValueError(f"{path.name}:{sheet}: no sheet dimension")
    return int(dim.group(1)) - 1


def _nonempty_rows(path: Path, sheet: str) -> int:
    """Data rows with any value (openpyxl, read-only): the read-loss check."""
    wb = openpyxl.load_workbook(path, read_only=True)
    try:
        rows = wb[sheet].iter_rows(min_row=2, values_only=True)
        return sum(1 for row in rows if any(v not in (None, "") for v in row))
    finally:
        wb.close()


def read_sheet(wb: Workbook, sheet: str, manifest: TransformManifest) -> pl.DataFrame:
    """One sheet, every value a string, headers with spaces removed.

    Read loss: rows read against the sheet's declared rows; any difference
    must be entirely empty rows (checked with openpyxl) and is recorded
    with a note, otherwise the run stops.
    """
    df = pl.read_excel(
        wb.path, sheet_name=sheet, engine="calamine", infer_schema_length=0
    )
    df.columns = [c.replace(" ", "") for c in df.columns]
    declared = _declared_rows(wb.path, sheet)
    if declared != df.height:
        nonempty = _nonempty_rows(wb.path, sheet)
        if nonempty != df.height:
            raise ValueError(
                f"{wb.path.name}:{sheet}: read {df.height:,} rows, sheet has "
                f"{nonempty:,} non-empty of {declared:,}"
            )
        manifest.record_read_loss(
            wb.year,
            f"{wb.path.name}:{sheet}",
            declared,
            df.height,
            note=(
                f"{declared - df.height} entirely empty row(s) (no id, ZIP or "
                "count; checked with openpyxl) skipped by the reader"
            ),
        )
    return df


# =============================================================================
# 6. ZIP sheet -> typed wide rows; information sheet -> awardee state
# =============================================================================


def _cell_status(column: str) -> pl.Expr:
    c = pl.col(column)
    return (
        pl.when(c.is_null())
        .then(pl.lit(EMPTY))
        .when(c.str.contains(DIGITS))
        .then(pl.lit(NUMERIC))
        .otherwise(c.replace_strict(MARKERS, default=None))
    )


def _check_cells(df: pl.DataFrame, era: Era, name: str) -> None:
    """Every count cell is digits or a known marker; insurance partitions all."""
    for col in era.counts:
        bad = df.filter(_cell_status(col).is_null())[col].unique().to_list()
        if bad:
            raise ValueError(f"{name}: unknown {col} values {bad[:10]}")
    parts = [c for c, ins in era.counts.items() if ins != ALL]
    if not parts:
        return
    total = next(c for c, ins in era.counts.items() if ins == ALL)
    numeric = {c: pl.col(c).str.contains(DIGITS).fill_null(False) for c in era.counts}
    as_int = {
        c: pl.col(c).cast(pl.Int64, strict=False).fill_null(0) for c in era.counts
    }
    full = df.filter(pl.all_horizontal(numeric.values()))
    off = full.filter(pl.sum_horizontal(as_int[c] for c in parts) != as_int[total])
    # A positive insurance cell beside a non-numeric total, or numeric
    # insurance cells adding up to more than a numeric total.
    over = df.filter(
        (~numeric[total] & pl.any_horizontal(as_int[c] > 0 for c in parts))
        | (
            numeric[total]
            & (pl.sum_horizontal(as_int[c] for c in parts) > as_int[total])
        )
    )
    if off.height or over.height:
        raise ValueError(
            f"{name}: insurance cells do not partition the total on "
            f"{off.height} complete rows and exceed it on {over.height}"
        )


def zip_sheet(
    wb: Workbook, manifest: TransformManifest
) -> tuple[pl.DataFrame, str, dict]:
    """The ZIP sheet as typed rows (one per awardee x ZIP or summary row)."""
    sheet = _one_sheet(wb, ZIP_SHEETS)
    df = read_sheet(wb, sheet, manifest)
    name = f"{wb.path.name}:{sheet}"
    era_name = detect_era_by_columns(df, ERA_SIGNATURES)
    if era_name is None or set(df.columns) != set(ERAS[era_name].columns):
        raise ValueError(f"{name}: columns {df.columns} match no pinned era")
    era = ERAS[era_name]
    manifest.record_file(Path(name), wb.year, era_name, df.height, df.columns)
    if "ReportingYear" in df.columns and set(df["ReportingYear"]) != {str(wb.year)}:
        raise ValueError(f"{name}: ReportingYear {set(df['ReportingYear'])}")
    _check_cells(df, era, name)
    manifest.record_categorical(
        column="insurance",
        map_dict=INSURANCE_MAP,
        bronze_series=pl.Series(list(era.counts)),
        gold_series=pl.Series(list(era.counts.values())),
    )
    if era.type_col:
        zip_type = pl.col(era.type_col).replace_strict(ZIP_CODE_TYPE_MAP, default=None)
        manifest.record_categorical(
            column="zip_code_type",
            map_dict=ZIP_CODE_TYPE_MAP,
            bronze_series=df[era.type_col],
            gold_series=df.select(zip_type)[era.type_col],
        )
        if df.select(zip_type.is_null().any()).item():
            raise ValueError(f"{name}: unmapped {era.type_col} values")
    else:
        # 2005-2010: no type column and no summary rows; every row is a ZIP.
        zip_type = pl.lit(ZIP_ROW)
    raw = pl.col(era.zip_col).str.strip_chars()
    rows = df.select(
        pl.lit(wb.year, dtype=pl.Int32).alias("year"),
        pl.lit(wb.program).alias("program"),
        pl.col(era.id_col).str.strip_chars().alias("awardee_id"),
        normalize_zip(pl.col(era.zip_col)).alias("zip"),
        zip_type.alias("zip_code_type"),
        *(pl.col(src).alias(ins) for src, ins in era.counts.items()),
        # ZIPs the normalizer padded, and the rows a naive 30/31/398/399
        # prefix test on the raw string would have misread as Georgia.
        (normalize_zip(pl.col(era.zip_col)).is_not_null() & (raw.str.len_chars() < 5))
        .fill_null(False)
        .alias("_padded"),
        raw.str.contains(r"^(3[01]|39[89])").fill_null(False).alias("_naive_ga"),
    )
    total = next(c for c, ins in era.counts.items() if ins == ALL)
    shape = {
        "era": era_name,
        "rows": df.height,
        "suppressed_total_cells_national": int((df[total] == "--").sum()),
    }
    return rows, era_name, shape


def awardee_info(wb: Workbook, manifest: TransformManifest) -> pl.DataFrame:
    """Awardee id, state, name, street and city from the information sheet."""
    sheet = _one_sheet(wb, INFO_SHEETS)
    df = read_sheet(wb, sheet, manifest)
    name = f"{wb.path.name}:{sheet}"
    layout = detect_era_by_columns(df, INFO_SIGNATURES)
    if layout is None:
        raise ValueError(f"{name}: no id/state/name/address columns")
    cols = INFO_LAYOUTS[layout]
    manifest.record_file(Path(name), wb.year, layout, df.height, list(cols))
    info = df.select(
        pl.col(c).str.strip_chars().alias(a)
        for c, a in zip(
            cols, ["awardee_id", "state", "name", "street", "city"], strict=True
        )
    )
    if info["awardee_id"].n_unique() != info.height or info["state"].null_count():
        raise ValueError(f"{name}: awardee ids not unique or a state missing")
    return info


# =============================================================================
# 7. Checks on other sheets: users vs patients, virtual visits, H80/LAL overlap
# =============================================================================


def check_users_are_patients(
    wb: Workbook, era_name: str, rows: pl.DataFrame, manifest: TransformManifest
) -> dict | None:
    """Each awardee's ZIP rows bracket its Table 3A total patients (2011-2012).

    Lower bound: numeric cells + 1 per suppressed cell; upper: + 15 each. In
    2011 the ZIP column is "users", so a match shows it is the same count.
    """
    if era_name not in TABLE3A_TOTAL:
        return None
    sheet, id_col, total_cols = TABLE3A_TOTAL[era_name]
    t3 = read_sheet(wb, sheet, manifest)
    # 2011's Table 3A repeats its UIID codes (T3a_L39_Ca, ...) as a first data
    # row with id "-": a second header, not an awardee.
    codes = t3.filter(pl.col(id_col) == "-")
    if codes.height > 1 or not all(
        codes[c].str.contains(r"^T3a_").all() for c in total_cols
    ):
        raise ValueError(f"{wb.path.name}:{sheet}: unexpected rows with id '-'")
    t3 = t3.filter(pl.col(id_col) != "-").select(
        pl.col(id_col).str.strip_chars().alias("awardee_id"),
        pl.sum_horizontal(
            pl.col(c).cast(pl.Int64, strict=True) for c in total_cols
        ).alias("table3a"),
    )
    zip_sums = rows.group_by("awardee_id").agg(
        pl.col(ALL).cast(pl.Int64, strict=False).sum().alias("numeric"),
        (pl.col(ALL) == "--").sum().alias("suppressed"),
    )
    both = zip_sums.join(t3, on="awardee_id", how="inner")
    outside = both.filter(
        (pl.col("table3a") < pl.col("numeric") + pl.col("suppressed"))
        | (
            pl.col("table3a")
            > pl.col("numeric") + SUPPRESSED_MAX * pl.col("suppressed")
        )
    )
    if both.height != zip_sums.height or outside.height:
        raise ValueError(
            f"{wb.path.name}: {outside.height} awardees' ZIP rows do not bracket "
            f"Table 3A total patients ({both.height} of {zip_sums.height} matched)"
        )
    return {"awardees": both.height, "within_bounds": both.height}


def check_virtual_visits(workbooks: list[Workbook]) -> dict:
    """Table 5's Virtual Visits column first appears in the pinned year."""
    by_year = {wb.year: wb for wb in workbooks if wb.program == AWARDEE}
    found = {}
    for year in (VIRTUAL_VISITS_FIRST_YEAR - 1, VIRTUAL_VISITS_FIRST_YEAR):
        wb = by_year[year]
        cols = pl.read_excel(
            wb.path,
            sheet_name="Table5",
            engine="calamine",
            infer_schema_length=0,
            read_options={"n_rows": 1},
        ).columns
        found[year] = [c for c in cols if VIRTUAL_VISIT_COLUMN.match(c)]
    first = by_year[VIRTUAL_VISITS_FIRST_YEAR]
    uiid = pl.read_excel(
        first.path, sheet_name="UIIDInfo", engine="calamine", infer_schema_length=0
    )
    uiid.columns = [c.replace(" ", "") for c in uiid.columns]
    titles = set(
        uiid.filter(pl.col("UIID").is_in(found[VIRTUAL_VISITS_FIRST_YEAR]))[
            "ColumnTitle"
        ]
    )
    if (
        found[VIRTUAL_VISITS_FIRST_YEAR - 1]
        or not found[VIRTUAL_VISITS_FIRST_YEAR]
        or (titles != {"Virtual Visits (b2)"})
    ):
        raise ValueError(f"Virtual visit columns moved: {found}, titles {titles}")
    return {
        "first_year": VIRTUAL_VISITS_FIRST_YEAR,
        "table5_columns": len(found[VIRTUAL_VISITS_FIRST_YEAR]),
        "column_title": "Virtual Visits (b2)",
    }


def _normalized(column: str) -> pl.Expr:
    return pl.col(column).str.to_uppercase().str.replace_all(r"[^A-Z0-9]", "")


def h80_lal_overlap(
    year: int, infos: dict[str, pl.DataFrame], ga_rows: pl.DataFrame
) -> list[dict]:
    """Organizations filing both an H80 and an LAL report this year that have
    Georgia-ZIP rows in either: same id, or same normalized name (or street
    and city) in the same state."""
    if LOOK_ALIKE not in infos:
        return []
    keyed = {
        p: infos[p].select(
            "awardee_id",
            "state",
            _normalized("name").alias("n"),
            (_normalized("street") + "|" + _normalized("city")).alias("a"),
        )
        for p in (AWARDEE, LOOK_ALIKE)
    }
    h, lal = keyed[AWARDEE], keyed[LOOK_ALIKE]
    same_id = h.join(lal, on="awardee_id", suffix="_l").select(
        "awardee_id", "state", pl.col("awardee_id").alias("awardee_id_l")
    )
    pairs = pl.concat(
        [
            same_id,
            *(
                h.join(lal, on=[key, "state"], suffix="_l").select(
                    "awardee_id", "state", "awardee_id_l"
                )
                for key in ("n", "a")
            ),
        ]
    ).unique()
    out = []
    for h_id, state, l_id in sorted(pairs.rows()):
        sides = {
            p: ga_rows.filter((pl.col("program") == p) & (pl.col("awardee_id") == i))
            for p, i in ((AWARDEE, h_id), (LOOK_ALIKE, l_id))
        }
        if not any(s.height for s in sides.values()):
            continue
        zips = {p: set(s["zip"]) for p, s in sides.items()}
        patients = {
            p: int(s[ALL].cast(pl.Int64, strict=False).sum()) for p, s in sides.items()
        }
        out.append(
            {
                "year": year,
                "h80_awardee_id": h_id,
                "lal_awardee_id": l_id,
                "organization_state": state,
                "georgia_zip_rows": {p: s.height for p, s in sides.items()},
                "georgia_zip_patients": patients,
                "shared_zips": len(zips[AWARDEE] & zips[LOOK_ALIKE]),
                # Only numeric patients reach gold: a double count needs both.
                "placed_under_both": all(patients.values()),
            }
        )
    return out


# =============================================================================
# 8. Per-year rows, cells and allocation
# =============================================================================


def year_rows(
    year: int, books: list[Workbook], manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """One year's Georgia-relevant rows (H80 + LAL) with the awardee state.

    Keeps ZIP rows in Georgia ZIPs (any awardee) and Georgia awardees'
    summary rows (counted, never placed); records the rest as filtered.
    """
    frames, infos, facts = [], {}, {"files": {}, "users_vs_table3a": {}}
    for wb in books:
        rows, era_name, shape = zip_sheet(wb, manifest)
        info = awardee_info(wb, manifest)
        infos[wb.program] = info
        missing = set(rows["awardee_id"]) - set(info["awardee_id"])
        if missing:
            raise ValueError(
                f"{wb.path.name}: awardees not in the info sheet {missing}"
            )
        rows = rows.join(
            info.select("awardee_id", "state"), on="awardee_id", how="left"
        )
        check = check_users_are_patients(wb, era_name, rows, manifest)
        if check:
            facts["users_vs_table3a"][wb.path.name] = check
        facts["files"][wb.path.name] = shape | {
            "georgia_awardees": int(info.filter(pl.col("state") == GEORGIA).height),
            "zips_padded": int(rows["_padded"].sum()),
            "naive_prefix_false_georgia_rows": int(
                rows.filter(pl.col("_naive_ga") & ~is_georgia_zip(pl.col("zip"))).height
            ),
        }
        frames.append(rows)
    eras = {shape["era"] for shape in facts["files"].values()}
    if len(eras) != 1:
        raise ValueError(f"{year}: H80 and LAL ZIP sheets differ in layout {eras}")
    rows = pl.concat(frames)
    manifest.record_bronze(year, rows.height)
    is_zip_row = pl.col("zip_code_type") == ZIP_ROW
    ga_zip = is_zip_row & is_georgia_zip(pl.col("zip"))
    ga_summary = ~is_zip_row & (pl.col("state") == GEORGIA)
    filtered = {
        "zip_row_not_in_georgia": rows.filter(
            is_zip_row & ~ga_zip & pl.col("zip").is_not_null()
        ).height,
        "zip_row_without_a_valid_zip": rows.filter(
            is_zip_row & pl.col("zip").is_null()
        ).height,
        "summary_row_of_non_georgia_awardee": rows.filter(
            ~is_zip_row & ~ga_summary
        ).height,
        "georgia_awardee_summary_row_unplaceable": rows.filter(ga_summary).height,
    }
    for reason, n in filtered.items():
        manifest.record_filtered(year, n, reason)
    kept = rows.filter(ga_zip | ga_summary)
    facts["h80_lal_overlap"] = h80_lal_overlap(year, infos, kept.filter(is_zip_row))
    facts["filtered_rows"] = filtered
    dropped = rows.filter(is_zip_row & ~ga_zip)["zip"].drop_nulls().unique().sort()
    logger.info(
        f"{year}: {rows.height:,} ZIP-sheet rows; kept "
        f"{kept.filter(is_zip_row).height:,} Georgia-ZIP rows and "
        f"{filtered['georgia_awardee_summary_row_unplaceable']} Georgia awardees' "
        f"summary rows; dropped {filtered['zip_row_not_in_georgia']:,} rows in "
        f"other states' ZIPs (e.g. {dropped.gather_every(5000).head(3).to_list()})"
    )
    return kept.drop("_padded", "_naive_ga"), facts


def to_cells(rows: pl.DataFrame) -> pl.DataFrame:
    """One row per kept row x insurance cell: status and numeric patients."""
    present = [v for v in INSURANCE_VALUES if v in rows.columns]
    return rows.unpivot(
        index=["year", "program", "awardee_id", "state", "zip", "zip_code_type"],
        on=present,
        variable_name="insurance",
        value_name="cell",
    ).with_columns(
        _cell_status("cell").alias("status"),
        pl.when(pl.col("cell").str.contains(DIGITS).fill_null(False))
        .then(pl.col("cell").cast(pl.Int64, strict=False))
        .alias("patients"),
    )


def allocate_cells(
    cells: pl.DataFrame, zc: ZipCounty, xw: ZipZctaCrosswalk
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Allocated patients per year x county x insurance (unrounded), and the
    per-year x insurance accounting of every numeric Georgia-ZIP patient.

    Each ZIP row's ZCTA is the ZIP itself or, for a ZIP that is not a 2020
    ZCTA, the one HRSA's crosswalk assigns it (decision 4); a ZIP in neither
    source stays unplaced (decision 5)."""
    zip_cells = cells.filter(pl.col("zip_code_type") == ZIP_ROW)
    georgia_zctas = zc.shares["zcta"].unique().to_list()
    # A Georgia ZIP that is a ZCTA with no Georgia residents would need an
    # all-out-of-state rule; none exists (2005-2025), so it stops the run.
    odd = zip_cells.filter(
        ~pl.col("zip").is_in(georgia_zctas)
        & pl.col("zip").is_in(sorted(zc.national_zctas))
    )
    if odd.height:
        raise ValueError(
            f"Georgia ZIPs that are ZCTAs with no Georgia residents: {odd}"
        )
    numeric = resolve_zcta(
        zip_cells.filter(pl.col("status") == NUMERIC), "zip", "year", zc, xw
    ).with_columns(
        (pl.col("zcta_source") == ZCTA_SOURCE_ZCTA).fill_null(False).alias("in_zcta"),
        (pl.col("zcta_source") == ZCTA_SOURCE_CROSSWALK)
        .fill_null(False)
        .alias("by_crosswalk"),
        pl.col("zcta").is_not_null().alias("placeable"),
    )
    placed = allocate(numeric.filter("placeable"), "zcta", ["patients"], zc.shares)
    by_county = placed.group_by("year", "county_fips", "insurance").agg(
        pl.col("patients").sum().alias("allocated")
    )
    remainder = numeric.filter("placeable").join(
        zc.georgia_share(), on="zcta", how="left"
    )
    keys = ["year", "insurance"]
    accounting = (
        numeric.group_by(keys)
        .agg(
            pl.col("patients").sum().alias("georgia_zip_patients"),
            pl.col("patients")
            .filter(~pl.col("in_zcta"))
            .sum()
            .alias("non_zcta_patients"),
            pl.col("patients").filter("by_crosswalk").sum().alias("crosswalk_patients"),
            pl.col("patients")
            .filter(~pl.col("placeable"))
            .sum()
            .alias("unplaced_zip_patients"),
            pl.col("patients")
            .filter(pl.col("program") == LOOK_ALIKE)
            .sum()
            .alias("look_alike_patients"),
            pl.col("patients")
            .filter(pl.col("state") != GEORGIA)
            .sum()
            .alias("out_of_state_awardee_patients"),
            pl.col("awardee_id")
            .filter(pl.col("state") != GEORGIA)
            .n_unique()
            .alias("out_of_state_awardees"),
        )
        .join(
            placed.group_by(keys).agg(pl.col("patients").sum().alias("placed")),
            on=keys,
            how="left",
        )
        .join(
            remainder.group_by(keys).agg(
                (pl.col("patients") * (1 - pl.col("georgia_share")))
                .sum()
                .alias("out_of_state_remainder")
            ),
            on=keys,
            how="left",
        )
        .with_columns(pl.col("placed", "out_of_state_remainder").fill_null(0.0))
        .sort(keys)
    )
    gap = accounting.filter(
        (
            pl.col("placed")
            + pl.col("unplaced_zip_patients")
            + pl.col("out_of_state_remainder")
            - pl.col("georgia_zip_patients")
        ).abs()
        > ACCOUNTING_TOLERANCE
    )
    split = accounting.filter(
        pl.col("crosswalk_patients") + pl.col("unplaced_zip_patients")
        != pl.col("non_zcta_patients")
    )
    if gap.height or split.height:
        raise ValueError(
            f"Placed + unplaced ZIPs + out-of-state != Georgia-ZIP total: {gap}; "
            f"crosswalk + unplaced != non-ZCTA: {split}"
        )
    return by_county, accounting


def cell_counts(
    cells: pl.DataFrame, zc: ZipCounty, xw: ZipZctaCrosswalk
) -> pl.DataFrame:
    """Per year x insurance x row kind x status: cells and numeric patients.

    Kinds: the summary rows' own type, else ``georgia_zcta``,
    ``crosswalk_zip`` (placed through HRSA's crosswalk) or ``unplaced_zip``.
    """
    return (
        resolve_zcta(cells, "zip", "year", zc, xw)
        .with_columns(
            pl.when(pl.col("zip_code_type") != ZIP_ROW)
            .then(pl.col("zip_code_type"))
            .when(pl.col("zcta_source") == ZCTA_SOURCE_ZCTA)
            .then(pl.lit("georgia_zcta"))
            .when(pl.col("zcta_source") == ZCTA_SOURCE_CROSSWALK)
            .then(pl.lit("crosswalk_zip"))
            .otherwise(pl.lit("unplaced_zip"))
            .alias("kind")
        )
        .group_by("year", "insurance", "kind", "status")
        .agg(pl.len().alias("cells"), pl.col("patients").sum().alias("patients"))
        .sort("year", "insurance", "kind", "status")
    )


def check_pins(
    cells: pl.DataFrame, accounting: pl.DataFrame, zc: ZipCounty, xw: ZipZctaCrosswalk
) -> None:
    """The zcta and crosswalk bronze reports' per-year tables, reproduced."""
    georgia_zctas = zc.shares["zcta"].unique().to_list()
    total = cells.filter(
        (pl.col("insurance") == ALL) & (pl.col("zip_code_type") == ZIP_ROW)
    )
    non_zcta = (
        total.filter(~pl.col("zip").is_in(georgia_zctas))
        .group_by("year")
        .agg(
            pl.col("zip").n_unique().alias("zips"),
            (pl.col("status") == SUPPRESSED).sum().alias("suppressed"),
        )
    )
    source = pl.col("zcta_source")
    by_source = (
        resolve_zcta(total, "zip", "year", zc, xw)
        .group_by("year")
        .agg(
            pl.col("zip").filter(source == ZCTA_SOURCE_CROSSWALK).n_unique().alias("x"),
            pl.col("zip").filter(source.is_null()).n_unique().alias("u"),
        )
    )
    xw_zips = {y: (x, u) for y, x, u in by_source.rows()}
    got, got_xw = {}, {}
    for row in accounting.filter(pl.col("insurance") == ALL).iter_rows(named=True):
        year = row["year"]
        nz = non_zcta.filter(pl.col("year") == year)
        zips, sup = (
            (nz["zips"].item(), nz["suppressed"].item()) if nz.height else (0, 0)
        )
        got[year] = (row["georgia_zip_patients"], zips, row["non_zcta_patients"], sup)
        x, u = xw_zips.get(year, (0, 0))
        got_xw[year] = (x, row["crosswalk_patients"], u, row["unplaced_zip_patients"])
    for name, have, pins in (
        ("Bronze report", got, BRONZE_REPORT_PINS),
        ("Crosswalk", got_xw, CROSSWALK_PINS),
    ):
        if have != pins:
            diff = {y: (have.get(y), p) for y, p in pins.items() if have.get(y) != p}
            raise ValueError(f"{name} pins differ (got, pinned): {diff}")


# =============================================================================
# 9. Gold cube
# =============================================================================


def build_gold(
    by_county: pl.DataFrame,
    insurance_by_year: dict[int, list[str]],
    counties: list[str],
) -> pl.DataFrame:
    """County rows (zero-filled, rounded) and the Georgia row (their sum)."""
    places = pl.DataFrame({"county_fips": counties}, schema={"county_fips": pl.Utf8})
    scaffold = pl.concat(
        [
            pl.DataFrame(
                {"year": [year] * len(values), "insurance": values},
                schema={"year": pl.Int32, "insurance": pl.Utf8},
            ).join(places, how="cross")
            for year, values in sorted(insurance_by_year.items())
        ]
    )
    county = scaffold.join(
        by_county, on=["year", "county_fips", "insurance"], how="left"
    )
    if county["allocated"].count() != by_county.height:
        raise ValueError("Allocated cells fell outside the county scaffold")
    # Round only the published figure: sums of unrounded allocations, to the
    # nearest whole patient; a county with nothing placed is a 0.
    county = county.with_columns(
        pl.col("allocated")
        .fill_null(0.0)
        .round(0, mode="half_away_from_zero")
        .cast(pl.Int64)
        .alias(KEY_METRIC),
        pl.lit("county").alias("detail_level"),
    ).drop("allocated")
    # The Georgia row is the sum of the published county rows (never the
    # unrounded total), so it reveals nothing the county rows do not.
    state = county.group_by("year", "insurance").agg(
        pl.col(KEY_METRIC).sum(),
        pl.lit("state").alias("detail_level"),
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
    )
    combined = pl.concat(
        [
            df.with_columns(pl.lit(None, dtype=pl.Utf8).alias("tract_geoid")).select(
                STANDARD_COLUMNS
            )
            for df in (county, state)
        ]
    )
    combined = pl.concat(harmonize_columns([combined], STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (each cell is one group-by of the
    # allocated cells); were a key ever repeated, keep the larger count.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    order = pl.col("insurance").replace_strict(
        {v: i for i, v in enumerate(INSURANCE_VALUES)}, return_dtype=pl.Int32
    )
    return combined.sort(pl.col("year"), pl.col("county_fips"), order, nulls_last=False)


# =============================================================================
# 10. Run facts (manifest + prose)
# =============================================================================


STATUSES = (NUMERIC, SUPPRESSED, CONFIDENTIAL, NO_ENTRY, EMPTY)
ZIP_KINDS = ("georgia_zcta", "crosswalk_zip", "unplaced_zip")


def _tally(cnt: pl.DataFrame, kinds: tuple[str, ...], ins: str) -> dict[str, dict]:
    """Cells and numeric patients by status for some row kinds, one insurance."""
    hit = cnt.filter(pl.col("kind").is_in(kinds) & (pl.col("insurance") == ins))
    out = {}
    for status in STATUSES:
        s = hit.filter(pl.col("status") == status)
        out[status] = {
            "cells": int(s["cells"].sum()),
            "patients": int(s["patients"].sum()),
        }
    return out


def year_facts(
    accounting: pl.DataFrame,
    counts: pl.DataFrame,
    gold: pl.DataFrame,
    raw: dict,
    xw: ZipZctaCrosswalk,
) -> dict[int, dict]:
    """Per-year facts: the unplaced accounting, cell counts, the state row."""
    facts = {}
    for year in sorted(raw):
        acc = {
            r["insurance"]: r
            for r in accounting.filter(pl.col("year") == year)
            .drop("year")
            .iter_rows(named=True)
        }
        cnt = counts.filter(pl.col("year") == year)
        state = dict(
            gold.filter((pl.col("year") == year) & pl.col("county_fips").is_null())
            .select("insurance", KEY_METRIC)
            .rows()
        )
        a = acc[ALL]
        ga_cells = {
            ins: {s: v["cells"] for s, v in _tally(cnt, ZIP_KINDS, ins).items()}
            for ins in acc
        }
        summary = {}
        for kind in (OTHER_ZIPS, UNKNOWN_RESIDENCE):
            t = _tally(cnt, (kind,), ALL)
            summary[kind] = {
                "rows": sum(v["cells"] for v in t.values()),
                "patients": t[NUMERIC]["patients"],
                "suppressed_cells": t[SUPPRESSED]["cells"],
            }
        insurance_sum = sum(state.get(i, 0) for i in INSURANCE_VALUES[1:])
        facts[year] = {
            "georgia_zip_patients": int(a["georgia_zip_patients"]),
            "placed_unrounded": round(a["placed"], 3),
            "state_row_all": int(state[ALL]),
            "non_zcta_patients": int(a["non_zcta_patients"]),
            "non_zcta_share": a["non_zcta_patients"] / a["georgia_zip_patients"],
            "crosswalk_edition": xw.edition_for(year),
            "crosswalk_patients": int(a["crosswalk_patients"]),
            "crosswalk_zips": CROSSWALK_PINS[year][0],
            "unplaced_zip_patients": int(a["unplaced_zip_patients"]),
            "unplaced_zips": CROSSWALK_PINS[year][2],
            "unplaced_zip_share": (
                a["unplaced_zip_patients"] / a["georgia_zip_patients"]
            ),
            "out_of_state_remainder": round(a["out_of_state_remainder"], 3),
            "look_alike_patients": int(a["look_alike_patients"]),
            "out_of_state_awardee_patients": int(a["out_of_state_awardee_patients"]),
            "out_of_state_awardees": int(a["out_of_state_awardees"]),
            "georgia_zip_cells_by_insurance_and_status": ga_cells,
            "georgia_awardee_summary_rows": summary,
            "state_row": {k: int(v) for k, v in state.items()},
            "insurance_rows_share_of_all": (
                insurance_sum / state[ALL] if len(state) > 1 and state[ALL] else None
            ),
            "by_insurance": {
                ins: {
                    k: (round(v, 3) if isinstance(v, float) else int(v))
                    for k, v in r.items()
                    if k != "insurance"
                }
                for ins, r in acc.items()
            },
            **raw[year],
        }
    return facts


def record_notes(
    manifest: TransformManifest, facts: dict[int, dict], extra: dict
) -> None:
    """Manifest notes: the per-year accounting, overlaps and checks."""
    manifest.add_note("per_year", {int(y): f for y, f in facts.items()})
    manifest.add_note(
        "h80_lal_overlap",
        {
            "rule": (
                "an organization filing both an awardee (H80) and a Look-Alike "
                "(LAL) report in a year (same id, or same normalized name or "
                "street and city in the same state) with Georgia-ZIP rows in "
                "either: both reports are summed (possible double count of "
                "people seen under both)"
            ),
            "found": [o for f in facts.values() for o in f["h80_lal_overlap"]],
        },
    )
    manifest.add_note("checks", extra)
    manifest.add_note(
        "gold_rows",
        "Gold rows are a cube of allocated sums, not bronze rows: per year, the "
        "159 counties + the Georgia row x the year's insurance values (all only "
        "before the first insurance year). zip_code_type is recorded as a "
        "categorical but is not a gold column: it routes ZIP rows into the "
        "allocation and summary rows into the unplaced counts. program "
        "(H80/LAL) is summed, not a column.",
    )


# =============================================================================
# 11. Contract text (figures read from the run)
# =============================================================================


def _pct(x: float) -> str:
    return f"{100 * x:.2f}%"


def _overlap_text(facts: dict[int, dict]) -> str:
    """The organizations whose placed patients come from both reports."""
    found = [o for f in facts.values() for o in f["h80_lal_overlap"]]
    both = [o for o in found if o["placed_under_both"]]
    if not both:
        return (
            "no organization's patients are placed from both an awardee and a "
            "Look-Alike report"
        )
    years = sorted({o["year"] for o in both})
    orgs = sorted({o["h80_awardee_id"] for o in both})
    states = sorted({o["organization_state"] for o in both})
    shared = max(o["shared_zips"] for o in both)
    where = "Georgia " if states == [GEORGIA] else ""
    who = (
        f"one {where}organization"
        if len(orgs) == 1
        else f"{len(orgs)} {where}organizations"
    )
    if not where:
        who += f" (in {', '.join(states)})"
    return (
        f"in {' and '.join(map(str, years))} {who} filed "
        f"both, for mostly different ZIPs (at most {shared} shared), and both "
        "are counted"
    )


# The three caveats Data Talk must see (it reads limitations cut at the last
# full stop before character 500): the allocation, the undercount, coverage.
LIMITATIONS_LEAD = (
    "Our allocation, not a count by county: HRSA gives patients by home ZIP "
    "code; we split each ZIP (PO boxes via HRSA's ZIP-to-ZCTA crosswalk) among "
    "counties by 2020 Census population, every year. Undercounts: suppressed "
    "cells (1-15 per center and ZIP), Other ZIP Codes rows and unplaceable "
    "ZIPs are left out. Covers Georgians seen by any HRSA-funded health center "
    "or look-alike, out-of-state ones included, not all clinic patients "
    "(health departments, free and rural clinics are not in UDS)."
)


def _crosswalk_sentences(facts: dict[int, dict]) -> tuple[str, str]:
    """How the non-ZCTA ZIPs are placed and what share that covers (a full
    sentence), and the unplaced ZIPs' clause for the left-out list (figures
    from the run)."""
    years = sorted(facts)
    last_year = years[-1]
    last = facts[last_year]
    nz = [facts[y]["non_zcta_share"] for y in years]
    eds = sorted({facts[y]["crosswalk_edition"] for y in years})
    before = [y for y in years if y < eds[0]]
    xw_sum = sum(facts[y]["crosswalk_patients"] for y in years)
    nz_sum = sum(facts[y]["non_zcta_patients"] for y in years)
    un = [facts[y]["unplaced_zip_share"] for y in years]
    worst = max(years, key=lambda y: facts[y]["unplaced_zip_patients"])
    earlier = (
        f" ({before[0]}-{before[-1]} use the {eds[0]} edition, the nearest on "
        "2020 ZCTAs: the 2021 edition is on 2010 ZCTAs)"
        if before
        else ""
    )
    return (
        "ZIP codes that are not ZCTAs (mostly PO boxes and single-organization ZIPs, "
        f"{_pct(min(nz))}-{_pct(max(nz))} of Georgia-ZIP patients a year) are "
        "placed through HRSA's ZIP Code to ZCTA crosswalk: each takes the ZCTA "
        "around its ZIP point (the ZIP points are Esri's, via HRSA) and is then "
        "split like that ZCTA, using the crosswalk edition of its own year, "
        f"{eds[0]}-{eds[-1]}{earlier}. That places "
        f"{100 * xw_sum / nz_sum:.1f}% of those patients ({xw_sum:,} of "
        f"{nz_sum:,} patient-years, {years[0]}-{last_year}; {last_year}: "
        f"{last['crosswalk_patients']:,} of {last['non_zcta_patients']:,}). "
    ), (
        "patients in ZIPs neither the ZCTAs nor the crosswalk place (retired or "
        f"invalid ZIPs; {_pct(min(un))}-{_pct(max(un))} a year, at most "
        f"{facts[worst]['unplaced_zip_patients']:,} in {worst}; {last_year}: "
        f"{last['unplaced_zip_patients']:,})"
    )


def limitations_text(facts: dict[int, dict], first_ins: int, lal_first: int) -> str:
    """Data Talk reads the first ~500 characters: the allocation, the
    undercount and the coverage lead; the rest follows."""
    if len(LIMITATIONS_LEAD) > 495:  # the next sentence must not end before 500
        raise ValueError("LIMITATIONS_LEAD would not survive Data Talk's cut")
    years = sorted(facts)
    last = facts[years[-1]]
    sup = [
        facts[y]["georgia_zip_cells_by_insurance_and_status"][ALL][SUPPRESSED]
        for y in years
    ]
    other = last["georgia_awardee_summary_rows"]
    # Years in which HRSA suppressed no ZIP total anywhere in the country.
    no_sup = [
        y
        for y in years
        if not any(
            f["suppressed_total_cells_national"] for f in facts[y]["files"].values()
        )
    ]
    no_sup_text = (
        f"In {', '.join(map(str, no_sup))} HRSA suppressed no cells, so small "
        "ZIPs are placed that year only. "
        if no_sup
        else ""
    )
    ins_share = last["insurance_rows_share_of_all"]
    sup = [n for y, n in zip(years, sup, strict=True) if y not in no_sup]
    no_sup_years = f"; none in {', '.join(map(str, no_sup))}" if no_sup else ""
    placed_text, unplaced_text = _crosswalk_sentences(facts)
    return (
        # Data Talk's cut (~500 characters) must keep these three sentences.
        f"{LIMITATIONS_LEAD} "
        f"Insurance is reported from {first_ins}; its rows are incomplete, "
        "because HRSA suppresses insurance cells far more often than ZIP totals "
        f"(in {years[-1]} the four add up to {_pct(ins_share)} of all statewide), "
        "so they add up to less than all, and no unknown-insurance row is "
        "computed (it would undo suppression). Patients 2005-2011 are HRSA's "
        "users, the same count under an earlier name: in 2011 each center's ZIP "
        "rows add up "
        "to its total patients in UDS Table 3A; 2005-2010 workbooks have no Other "
        "ZIP Codes or Unknown Residence rows, yet their ZIP rows still fall a few "
        "percent short of each center's Table 3A total patients, as later years' "
        "rows do, so 2011 is not a break in the series. A person seen by two "
        "health centers "
        "counts twice. Look-alikes report from "
        f"{lal_first} and are summed with awardees ({last['look_alike_patients']:,} "
        f"Georgia-ZIP patients in {years[-1]}); {_overlap_text(facts)}. "
        f"{placed_text}Left out each year: {unplaced_text}, suppressed "
        "Georgia-ZIP totals "
        f"({min(sup)}-{max(sup)} cells a year{no_sup_years}), Georgia health "
        "centers' Other ZIP Codes rows "
        f"({years[-1]}: {other[OTHER_ZIPS]['patients']:,} patients) and Unknown "
        f"Residence rows ({other[UNKNOWN_RESIDENCE]['patients']:,}), and the "
        "out-of-state residents' share of the border ZCTAs 30165, 30741 and "
        f"36855 ({years[-1]}: {round(last['out_of_state_remainder']):,} patients). "
        f"{no_sup_text}From "
        f"{VIRTUAL_VISITS_FIRST_YEAR} UDS counts virtual visits (Table 5), so "
        "someone seen only by video or phone may count as a patient from then "
        "(our reading). 2020 shares can misplace patients where a ZIP's "
        "population has shifted since, more so in early years. Out-of-state "
        f"health centers' patients in Georgia ZIPs are included ({years[-1]}: "
        f"{last['out_of_state_awardee_patients']:,}). Figures are rounded to whole "
        "patients after summing, so insurance rows can exceed all by up to "
        f"{INSURANCE_ROUNDING_SLACK} in a county, and a 0 can hide suppressed "
        "patients, an Other ZIP Codes row, an unplaceable ZIP or under half a "
        "patient allocated. The "
        "Georgia row is the sum of the published county rows, not HRSA's state "
        "total. tract_geoid is always NULL."
    )


USAGE = (
    "Star-schema fact table at state and county grain, one row per year x "
    "place x insurance; every figure is allocated from home ZIP codes. Join the "
    "counties dimension on county_fips (NULL on the Georgia row, the sum of the "
    "159 published county rows); tract_geoid is always NULL. Pin insurance = "
    "'all' for total patients (the only value before insurance is reported). "
    "The four other values count the patients whose insurance cell HRSA "
    "published: compare or add them with each other, never treat all minus "
    "their sum as uninsured or unknown. Add counts across counties, never "
    "across years (a patient seen in two years counts in both). For a rate per "
    "resident, divide by a county population series of your own (none is "
    "served here). Read directly with DuckDB over Parquet."
)


def columns(facts: dict[int, dict], first_ins: int) -> list[dict]:
    """The column declaration (order = gold parquet order)."""
    years = sorted(facts)
    last = facts[years[-1]]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": years[-1],
            "description": (
                "UDS reporting year: the calendar year whose patients the health "
                f"centers report ({years[0]}-{years[-1]}; workbooks before "
                f"{FIRST_ZIP_SHEET_YEAR} have no patients-by-ZIP sheet). Every year "
                "is allocated with the same 2020 Census shares."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS code of the county the patients were allocated to. "
                "NULL on the Georgia row. All 159 counties have rows, 0 where "
                "nothing was placed."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: patients are allocated to counties only. Kept for the "
                "health domain's standard key shape."
            ),
        },
        {
            "name": "insurance",
            "type": "string",
            "nullable": False,
            "validValues": INSURANCE_VALUES,
            "example": ALL,
            "short_description": "Patients' primary medical insurance, or all.",
            "description": (
                "Primary medical insurance as the health center reports it: all = "
                "every patient (the ZIP total); uninsured = none or uninsured; "
                "medicaid_chip_other_public = Medicaid, CHIP or other public "
                "insurance; medicare = Medicare; private = private insurance. "
                f"Reported from {first_ins}: earlier years have only all. The four "
                "values are a partition of each ZIP total in HRSA's file, but HRSA "
                "suppresses insurance cells far more often than totals, so in gold "
                "they add up to less than all "
                f"({_pct(last['insurance_rows_share_of_all'])} of all statewide in "
                f"{years[-1]})."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "label": "Health Center Patients (Allocated)",
            "example": 1500,
            "null_meaning": (
                "Never NULL: a county with nothing placed is 0. Suppressed cells, "
                "Other ZIP Codes rows and ZIPs neither the ZCTAs nor HRSA's "
                "crosswalk place are left out of the sums, not NULL."
            ),
            "short_description": (
                "Residents seen at federally funded health centers, allocated to "
                "the county from home ZIP codes."
            ),
            "description": (
                "Health center patients living in the county: our allocation of "
                "HRSA's patients by home ZIP code (every Health Center Program "
                "awardee and Look-Alike in the country, each counting a person with "
                "at least one visit in the year) to counties by 2020 Census "
                "population, summed and rounded to whole patients. PO-box and "
                "other non-ZCTA ZIPs are placed through HRSA's ZIP Code to ZCTA "
                "crosswalk (ZIP points: Esri, via HRSA; "
                f"{last['crosswalk_patients']:,} patients in {years[-1]}). "
                "Suppressed cells (1-15), Other ZIP Codes rows and ZIPs neither "
                "source places are left out, so it undercounts (Georgia "
                f"{years[-1]}: {last['state_row_all']:,} placed of "
                f"{last['georgia_zip_patients']:,} patients shown in Georgia ZIPs). "
                "A person seen by two health centers counts twice. 2005-2011: HRSA's "
                "users, the same count."
            ),
        },
    ]


def emit_contract(facts: dict[int, dict], first_ins: int, lal_first: int) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    years = sorted(facts)
    eds = sorted({f["crosswalk_edition"] for f in facts.values()})
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Patients of federally funded health centers (Health Center Program "
            "awardees, the federally qualified health centers funded by HRSA, "
            "and FQHC Look-Alikes) living in each Georgia county and the state, "
            f"by primary insurance, {years[0]}-{years[-1]}. "
            + allocation_text("HRSA's counts of each health center's patients")
            + " "
            + crosswalk_text()
            + " Insurance (uninsured; Medicaid, CHIP or other public; Medicare; "
            f"private) is reported from {first_ins}. From HRSA's Uniform Data "
            "System, the annual report every health center files."
        ),
        title="Health Center Patients by County (Allocated)",
        summary=(
            "Georgia residents seen at federally funded health centers, "
            "allocated to counties from home ZIP codes, by insurance."
        ),
        columns=columns(facts, first_ins),
        source=(
            "Health Resources and Services Administration (HRSA), Bureau of "
            "Primary Health Care: Uniform Data System (UDS), Health Center "
            "Program awardees (H80-YYYY.xlsx) and Look-Alikes (LAL-YYYY.xlsx), "
            "patients by ZIP code sheet, data.hrsa.gov Data Downloads, retrieved "
            "2026-10-24; ZIP to county shares from U.S. Census Bureau 2020 "
            "TIGER/Line ZCTAs and blocks, the 2020 ZCTA to county relationship "
            "file and 2020 Census counts; ZIPs that are not ZCTAs placed through "
            "HRSA's GeoCare Navigator ZIP Code to ZCTA Crosswalk, "
            f"{eds[0]}-{eds[-1]} editions (ZIP points: Esri, U.S. ZIP Code "
            "Points, via HRSA). "
            f"{CITATION}"
        ),
        source_url=f"{UDS_ROOT}/H80-{{YYYY}}.xlsx; {DOWNLOAD_PAGE}; {XWALK_PAGE}",
        update_frequency="annual (HRSA publishes a reporting year the next summer)",
        year_range=(years[0], years[-1]),
        limitations=limitations_text(facts, first_ins, lal_first),
        usage=USAGE,
        quality_checks=quality_checks(first_ins),
        # Gold has no NULL: suppressed cells are left out of the sums. A 0 can
        # hide suppressed or unplaced patients, so zeros are not certain.
        suppressed_to_null=False,
        zero_is_real=False,
        search_aliases={
            "en": [
                "FQHC patients",
                "community clinic patients",
                "safety net clinics",
                "sliding fee clinics",
                "uninsured patients",
                "medicaid patients",
                "medicare patients",
                "health center insurance",
                "medical clinics",
                "HRSA health centers",
            ],
            "es": [
                "pacientes de FQHC",
                "clínicas comunitarias",
                "clínicas de bajo costo",
                "pacientes sin seguro",
                "pacientes de medicaid",
                "pacientes de medicare",
                "centros de salud comunitarios",
                "centro médico comunitario",
                "asegurados y sin seguro",
            ],
        },
    )


# =============================================================================
# 12. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    counties_dim = load_counties_dimension()
    counties = sorted(counties_dim["county_fips"].to_list())
    if len(counties) != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {len(counties)} rows, not 159")
    zc = read_zip_county(manifest)
    xw = read_zip_zcta_crosswalk(manifest, zc)

    workbooks = discover_workbooks()
    no_zip = sorted(
        wb.path.name for wb in workbooks if _one_sheet(wb, ZIP_SHEETS) is None
    )
    if any(
        wb.year >= FIRST_ZIP_SHEET_YEAR for wb in workbooks if wb.path.name in no_zip
    ) or any(
        wb.year < FIRST_ZIP_SHEET_YEAR for wb in workbooks if wb.path.name not in no_zip
    ):
        raise ValueError(f"ZIP sheets not exactly {FIRST_ZIP_SHEET_YEAR} on: {no_zip}")
    manifest.add_note("workbooks_without_zip_sheet_not_read", no_zip)
    by_year: dict[int, list[Workbook]] = {}
    for wb in workbooks:
        if wb.path.name not in no_zip:
            by_year.setdefault(wb.year, []).append(wb)

    # Unpivot each year on its own era's count columns (a year without the
    # insurance columns gets no insurance cells, never empty ones).
    cell_frames, raw = [], {}
    for year, books in sorted(by_year.items()):
        rows, raw[year] = year_rows(year, books, manifest)
        cell_frames.append(to_cells(rows))
    cells = pl.concat(cell_frames)
    lal_first = min(
        y
        for y, books in by_year.items()
        if any(wb.program == LOOK_ALIKE for wb in books)
    )
    insurance_by_year = {
        y: [v for v in INSURANCE_VALUES if v in set(g["insurance"])]
        for (y,), g in cells.group_by("year")
    }
    first_ins = min(y for y, v in insurance_by_year.items() if len(v) > 1)
    by_county, accounting = allocate_cells(cells, zc, xw)
    check_pins(cells, accounting, zc, xw)

    combined = build_gold(by_county, insurance_by_year, counties)
    facts = year_facts(accounting, cell_counts(cells, zc, xw), combined, raw, xw)
    record_notes(manifest, facts, {"virtual_visits": check_virtual_visits(workbooks)})
    # No §4b mask: counts are non-negative integers or markers (asserted).
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "insurance", KEY_METRIC])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(facts, first_ins, lal_first)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
