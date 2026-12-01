"""Build education dimension tables (districts and schools) from bronze data.

Scans GOSA bronze (Era 3+, 2011 onward) and Georgia Insights bronze to extract
district and school information, then produces:
  - data/gold/education/_dimensions/districts.parquet
  - data/gold/education/_dimensions/schools.parquet

Pre-2011 GOSA bronze (Era 1/2) is scanned for both schools (school-level
rows) and districts (district aggregate rows where ``school == "ALL"``).
Pre-2011 records are applied to each dimension as a **fallback only** —
codes already present in Era 3+ keep their canonical modern name (so
"Atlanta Public Schools" is never overridden by the older "Atlanta City").
The fallback recovers entities that closed before 2011, including charter
districts like 795 (CCAT), 796 (Odyssey), 797 (KidsPeace), and 798
(Mountain Education Center). Pre-2011 schools use a compound
``SysSchoolID`` of the form ``"<system>:<school>"`` where ``school == "ALL"``
indicates a district aggregate row.

Hard-coded district entries are applied for sentinel agencies that report
under a district code but never appear in GOSA bronze under that code with a
clean name (e.g., Department of Corrections, Department of Human Resources).

Usage:
    uv run python -m src.etl.education.build_dimensions
"""

import csv
import io
import logging
import re
import zipfile
from functools import lru_cache
from pathlib import Path

import pandas as pd
import polars as pl

from src.etl.education.nces import download as nces_download
from src.utils.crosswalks import add_census_district_code
from src.utils.dimension_contract_emitter import (
    emit_districts_contract,
    emit_schools_contract,
)
from src.utils.readers import (
    extract_year_from_filename,
    list_bronze_files,
    read_bronze_file,
)
from src.utils.transformers import title_case_name

logger = logging.getLogger(__name__)

GOSA_BRONZE_ROOT = Path("data/bronze/education/gosa")
GEORGIA_INSIGHTS_BRONZE_ROOT = Path("data/bronze/education/georgiainsights")
OUTPUT_DIR = Path("data/gold/education/_dimensions")

# District code column names across eras and topics.
#
# Several Era 3+ topics ship bronze with non-canonical headers that the
# dim build must still pick up so the schools/districts dims contain every
# (district_code, school_code) pair the topic transforms emit. Examples
# observed in bronze (2011-2024):
#   • SCHOOL_DISTRCT_CD          — canonical Era 3 (most topics, 2011-2023)
#   • SCHOOL_DSTRCT_CD           — Era 4 rename (most topics, 2024+; missing the 'I')
#   • DISTRICT_CODE              — revenues_and_expenditures (2011-2022)
#   • School District Code       — retained_students (2011-2022)
#   • School_District_Code       — retained_students (2023-2024, underscore-separated)
#   • SYSTEM_ID                  — direct_certification_* (2014-2016)
#
# Same idea for district name, school code, and school name — each topic
# has its own conventions. The scanner tries each alias in order and uses
# the first one it finds. Sentinel/aggregate rows (school_code in
# SCHOOL_SENTINELS, district_code in DISTRICT_SENTINELS) are filtered out
# downstream regardless of which column name was used.
DISTRICT_CODE_COLUMNS = [
    "SCHOOL_DISTRCT_CD",
    "SCHOOL_DSTRCT_CD",
    "DISTRICT_CODE",
    "School District Code",
    "School_District_Code",
    "SYSTEM_ID",
]

# District name column variants.
DISTRICT_NAME_COLUMNS = [
    "SCHOOL_DSTRCT_NM",
    "DISTRICT_NAME",
    "School District Name",
    "School_District_Name",
    "SYSTEM_NAME",
]

# School code column variants.
SCHOOL_CODE_COLUMNS = [
    "INSTN_NUMBER",
    "SCHOOL_CODE",
    "School Code",
    "School_Code",
    "SCHOOL_ID",
]

# School name column variants.
SCHOOL_NAME_COLUMNS = [
    "INSTN_NAME",
    "SCHOOL_NAME",
    "School Name",
    "School_Name",
]

# Compound district+school ID column names used by GOSA Era 1/2 (pre-2011)
# bronze. Format is ``"<system>:<school>"`` where school is "ALL" for
# district aggregates. Multiple capitalizations exist; check all.
PRE2011_COMPOUND_ID_COLUMNS = [
    "SysSchoolID",
    "SysSchoolid",
    "SysSchoolId",
    "SYSSCHOOLID",
    "ID",
]

# School name column variants in pre-2011 bronze.
PRE2011_SCHOOL_NAME_COLUMNS = [
    "School Name",
    "SchoolName",
    "SchoolNme",
    "schoolname",
]

# District (system) name column variants in pre-2011 bronze. Only some
# pre-2011 sources carry this — most omit it.
PRE2011_DISTRICT_NAME_COLUMNS = [
    "System Name",
    "systemname",
    "SystemName",
]

# Sentinel values in school_code that indicate aggregate rows, not real schools.
# Compared after upstream uppercasing, so entries here must be uppercase.
SCHOOL_SENTINELS = {"ALL", "SCHOOL_ALL", "9999", "0000"}

# Some bronze files publish unused "placeholder" school codes with a trailing
# `x` (e.g., `2052X`, `3060X`, `4752X`, `4050X`, `3055X`). None of these are
# referenced by any fact table — they survive as dimension pollution. Drop
# any code that ends in `X` after uppercasing.
SCHOOL_CODE_X_SUFFIX_RE = re.compile(r"X$")

# Sentinel values in district_code/name that indicate aggregate rows, not real
# districts. Compared after upstream uppercasing.
DISTRICT_SENTINELS = {
    "ALL",
    "ALL SYSTEMS",
    "DISTRICT_ALL",
    "STATE OF GEORGIA",
    "STATEWIDE",
}

# District type classification by GOSA code prefix.
# Standard districts use 3-digit codes; charter and specialty schools use 7-digit codes.
DISTRICT_TYPE_RULES: list[tuple[str, str]] = [
    ("782", "state_charter"),
    ("783", "commission_charter"),
    ("799", "state_school"),
]

# Explicit district_type for specific 3-digit agency codes that the prefix
# rules would otherwise misclassify as `standard`. These are real GOSA
# reporting entities that are NOT Census-matchable school districts, so
# leaving them typed `standard` (a) mislabels them in the public API and
# (b) drags the standard-district Census match rate below the >95% target
# (they legitimately have no `district_census_id`). Pulling them out of
# `standard` makes `standard` mean "Census-matchable school district"
# (match rate ~100%) and gives consumers an honest `district_type`.
#
#   - `resa`  — Regional Educational Service Agencies (16 service agencies
#               in the 850-888 range; not districts, no Census ID).
#   - `state_agency` — state agencies that report education programs under a
#               district code but are not themselves schools (Depts. of
#               Juvenile Justice / Labor here; Depts. of Corrections (890)
#               and Human Resources (892) carry the same type via
#               HARDCODED_DISTRICTS). Distinct from `state_school`, which is
#               reserved for the 799-prefix Georgia state schools (Deaf /
#               Blind).
#   - `state_charter` / `state_special` — legacy charter and residential
#               special schools that predate the 782/783 charter numbering.
#
# Codes are matched after zfill(3). Verified against the live dimension on
# 2026-06-01: these are exactly the 24 `standard`-typed rows with a NULL
# district_census_id.
DISTRICT_TYPE_OVERRIDES: dict[str, str] = {
    # Regional Educational Service Agencies (RESAs)
    "850": "resa",  # Northwest Georgia RESA
    "852": "resa",  # North Georgia RESA
    "854": "resa",  # Pioneer RESA
    "856": "resa",  # Metro RESA
    "858": "resa",  # Northeast Georgia RESA
    "860": "resa",  # West Georgia RESA
    "862": "resa",  # Griffin RESA
    "864": "resa",  # Middle Georgia RESA
    "866": "resa",  # Oconee RESA
    "868": "resa",  # Central Savannah River RESA
    "872": "resa",  # Chattahoochee-Flint RESA
    "876": "resa",  # Heart of Georgia RESA
    "880": "resa",  # First District RESA
    "884": "resa",  # Southwest Georgia RESA
    "886": "resa",  # Coastal Plains RESA
    "888": "resa",  # Okefenokee RESA
    # State agencies reporting education data under a district code (not
    # schools themselves) — grouped under `state_agency` with the
    # HARDCODED_DISTRICTS Depts. of Corrections (890) / Human Resources (892).
    "891": "state_agency",  # Department of Juvenile Justice
    "896": "state_agency",  # Department of Labor
    # Legacy charter / special schools (pre-782/783 numbering)
    "768": "state_charter",  # Ivy Prep
    "770": "state_charter",  # Scholars Academy
    "795": "state_charter",  # Charter Conservatory for Arts and Technology
    "796": "state_charter",  # Odyssey
    "798": "state_charter",  # Mountain Education Center
    "797": "state_special",  # KidsPeace (residential treatment facility)
}

# Hard-coded district entries for state agencies that report under a
# district code but appear inconsistently in bronze. These take precedence
# over bronze-derived names if a code collision occurs.
#
# Schema: district_code -> (district_name, district_census_id, district_type)
HARDCODED_DISTRICTS: dict[str, tuple[str, str | None, str]] = {
    # Department of Corrections operates education programs in state
    # prisons. Appears in Georgia Insights enrollment files (FY2011+) and
    # in numerous derived gold facts but never in GOSA bronze under code
    # 890 with a clean district name. Typed `state_agency` (a state agency
    # running education programs, not a school) alongside DJJ/DOL.
    "890": ("Department of Corrections", None, "state_agency"),
    # Department of Human Resources historically operated youth detention
    # education programs. Appears in 2011-2017 Georgia Insights enrollment
    # files only. Typed `state_agency` (see Dept. of Corrections above).
    "892": ("Department of Human Resources", None, "state_agency"),
    # Residential Treatment Center — a state-managed aggregate covering
    # students educated in residential treatment facilities across Georgia.
    # Appears in GOSA CCRPI bronze (content_mastery 2015-2017,
    # graduation_rate 2015-2018) as a non-numeric pseudo-district code.
    # Classified as `state_special` to distinguish from numeric GOSA
    # district codes — this is the canonical home for non-numeric pseudo-
    # district aggregates.
    "RTC": ("Residential Treatment Center", None, "state_special"),
}

# Allowlist of non-numeric pseudo-district codes that survive the post-
# build length guard. Add a code here ONLY when it also appears in
# HARDCODED_DISTRICTS with an explicit district_type — this is the single
# place to document non-3/7-digit codes.
PSEUDO_DISTRICT_CODES: set[str] = {"RTC"}

# --------------------------------------------------------------------------- #
# Schools from the GaDOE registry that the name bronze does not carry yet.
#
# The GaDOE Facilities Database (app3.doe.k12.ga.us, "View School Data",
# accessed 2026-10-01) is the state's registry of the 4-digit school codes.
# ``SCHOOLS_ADDED`` are schools it lists as open whose codes no bronze has yet
# (none now); like any school opened since the NCES snapshot they
# are name-only rows with active = false. ``SCHOOL_NAME_OVERRIDES`` are codes
# whose current GaDOE name differs from the latest bronze name: the dimension
# keeps the latest name only, so earlier years' rows take it too. An override
# is written as served (title casing is not applied to it), so it also holds
# a current name the bronze spells only in a later fallback file or that
# title casing would garble ("BIA" -> "Bia"). ``DISTRICT_NAME_RENAMES`` does
# the same for the districts dimension: a single-school charter "district"
# carries its school's name, so a charter renamed in an override is renamed
# there too. Every other charter district loses any container prefix its
# latest bronze spelling carries ("State Specialty Schools II- ";
# ``_strip_charter_container_prefixes``). New 2026-27 school "REACH Public
# School" is served title-cased, "Reach Public School" (Shane, 2026-11-12).
#
# The NCES CCD SY 2025-26 directory lists further schools and charter LEAs
# with operational status Future (opening after SY 2025-26) whose codes no
# bronze has yet; they are added the same way (SCHOOLS_ADDED below the GaDOE
# entries, and DISTRICTS_ADDED, named as NCES lists them), so every CCD
# entity lands in the dimension. Their CCD status keeps a school
# active = false until it opens.
#
# The FY2027-1 Georgia Insights FTE CSVs (October 2026 count) carry the
# August 2026 openings (667/1822, 710/0413, 721/0400, 725/0298) and all but
# one of the Future schools (631/0385, 710/0412, 7830653-7830655, with their
# districts), so those entries left both lists and take their bronze names.
# --------------------------------------------------------------------------- #
SCHOOLS_ADDED: dict[tuple[str, str], str] = {
    # NCES CCD SY 2025-26 directory, status Future.
    ("675", "0808"): "Henry County Schools STEM Academy",
}
# NCES CCD SY 2025-26 LEA directory, status Future: single-school commission
# charters under their 7-digit codes that no bronze carries yet (none now).
# No census id (CHARTER_SCHOOL_CENSUS_MAP has no host county for them);
# district_type from DISTRICT_TYPE_RULES.
DISTRICTS_ADDED: dict[str, str] = {}
SCHOOL_NAME_OVERRIDES: dict[tuple[str, str], str] = {
    # Midway Hills Primary and Academy consolidated (2026-27).
    ("605", "0303"): "Midway Hills Elementary",
    ("625", "0116"): "Pulaski K-8 School",
    # Pine Ridge ES took the Stephenson cluster's name (July 2025).
    ("644", "0190"): "Stephenson Elementary School",
    # Every spelling the build reads is cut: GOSA's "Arabia Mountain High
    # School - Acade" (35 characters, the latest) and "... Engineering,
    # Medicine and Environm" (75), and NCES's "... Engineering- Medic" (59),
    # so the truncation repair has no full form to restore. Served by the
    # school's short name (Shane, 2026-10-27).
    ("644", "0610"): "Arabia Mountain High School",
    # GaDOE reused the code of a 2019-20 "Rincon Elementary Facility" record.
    ("651", "0391"): "Creekside Elementary School",
    # Royston Elementary moved to its new building and was renamed (Jan 2025).
    ("659", "1052"): "South Franklin Elementary School",
    ("660", "2058"): "Mary McLeod Bethune Elementary School",
    # Conley Hills ES's replacement building (August 2025).
    ("660", "5052"): "Briar Hills Elementary School",
    ("666", "0201"): "Greene County Elementary School",
    # Houston County WIN Academy's code reports as Houston Connect from
    # 2026-27: one school for the district's WIN Academy, Houston Virtual and
    # Academy of Innovation programs (hcbe.net/houstonconnect, accessed
    # 2026-11-10). Bronze has the new name only in the FY2027-1 Georgia
    # Insights FTE CSVs, a fallback that never renames a code the primary
    # scan carries.
    ("676", "0116"): "Houston Connect",
    ("676", "3052"): "Parkwood Primary School",
    ("678", "0107"): "East Jackson High School",
    # Grades 9-12 since 0298 took grades 6-8 (2026-27).
    ("725", "0196"): "Seminole County High School",
    ("761", "0199"): "Centennial Academy (Charter)",
    ("761", "0288"): "Luther J. Price Middle School",
    # The school of district 795 (Charter Conservatory for Arts and
    # Technology), seen only before 2011: every bronze spelling is "CCAT
    # School" (2004-2009), which title casing turns into "Ccat School".
    ("795", "0103"): "CCAT School",
    # The commission charters renamed for 2026-27. Bronze has the new names
    # only in the 2026 Georgia Insights FTE CSVs, a fallback that never
    # renames a code the primary scan carries. Brookhaven Innovation Academy
    # is "BIA Charter School" in those files and on its own site
    # (biaschool.org, accessed 2026-10-25); the State Charter Schools
    # Commission approved the charter holder's rename to BIA Charter School,
    # Inc. in 2024.
    ("7830613", "0613"): "BIA Charter School",
    # International Academy of Smyrna became Jonquil Preparatory Academy on
    # June 30, 2026 (the school's site, nhaschools.com, accessed 2026-10-25;
    # same address, 2144 S Cobb Dr SE, Smyrna).
    ("7830619", "0619"): "Jonquil Preparatory Academy",
}
DISTRICT_NAME_RENAMES: dict[str, str] = {
    # The two charters above, under their 7-digit charter district codes.
    "7830613": "BIA Charter School",
    "7830619": "Jonquil Preparatory Academy",
}

# --------------------------------------------------------------------------- #
# School names the source truncated.
#
# GOSA's school-name fields are fixed-width. Most files cut a name at 35
# characters ("Lakeview-Fort Oglethorpe High Schoo"), the long-form files at
# 75, and a cut that lands on a space loses it to the strip ("Floyd L. Shelton
# Elementary School" for "... School at Crossroad"). The 2014-15 Georgia
# Insights files also carry a 15-character short name, cut or abbreviated to
# fit ("Coretta Scott K", "Burghard Elem", "World Lang Aca"). The latest-name
# rule keeps such a cut whenever it is the latest spelling (and an all-caps or
# cut spelling sorts before its same-year full name).
# ``repair_truncated_school_names`` restores the full name from another
# spelling of the same school, GOSA's own before the NCES CCD directory's
# (which cuts its names at 59 characters), and records every repair, and
# every apparent cut it could not repair, in ``SCHOOL_NAME_REPAIRS_PATH``.
# The cut spelling often lacks the full one's punctuation (GOSA's capitals
# files drop it: "BARACK H OBAMA ELEMENTARY MAGNET SC" of "Barack H. Obama
# Elementary Magnet School of Technology", "GEORGIA BAPTIST CHILDRENS HOME
# AND" of "... Children's Home and Family Ministries"), so a cut is also
# recognized with punctuation ignored (``_loose_form``).
# --------------------------------------------------------------------------- #
GOSA_SCHOOL_NAME_WIDTHS = (35, 75)
# GOSA's district-name fields: 35 characters, and 50 for the container-
# prefixed charter names ("State Charter Schools- International Charter
# Schoo"): 34 and 40 of the bronze's distinct district spellings are exactly
# 35 and 50 characters long, against 2 to 14 at every neighbouring length.
GOSA_DISTRICT_NAME_WIDTHS = (35, 50)
# The container prefix GOSA and NCES put before a charter "district" name
# ("State Specialty Schools II- ", "Commission Charter Schools-").
CHARTER_CONTAINER_PREFIX_RE = (
    r"(?i)^\s*(?:state specialty schools i{1,2}|state charter schools(?: ii)?"
    r"|commission charter schools)\s*-\s*"
)
SHORT_SCHOOL_NAME_WIDTH = 15
NCES_SCHOOL_NAME_WIDTH = 59
SCHOOL_NAME_REPAIRS_PATH = Path("src/etl/education/school_name_repairs.csv")
# The same cut hits charter "district" names, which GOSA stores in a field
# of the same width ("International Charter School Of Atl");
# ``repair_truncated_district_names`` repairs them by the same rule and
# lists them here.
DISTRICT_NAME_REPAIRS_PATH = Path("src/etl/education/district_name_repairs.csv")

# --------------------------------------------------------------------------- #
# NCES CCD directory enrichment (latest directory snapshot).
#
# Bronze written by ``src/etl/education/nces/download.py``: the GA rows of
# the NCES CCD school and LEA directory files (``CCD_YEAR``) and of the NCES
# EDGE public school and LEA geocode files (``EDGE_YEAR``), which supply
# latitude/longitude, county and locale. Codes and text are NCES's own (see
# each file's companion/layout documentation). The snapshot is current-state
# only: dim rows that don't match keep NULL directory attributes and
# active = false.
# --------------------------------------------------------------------------- #

NCES_BRONZE_DIR = Path("data/bronze/education/nces/ccd_directory")
COUNTIES_DIM_PATH = Path("data/gold/_dimensions/counties.parquet")
# NCES school years of the directory snapshot and of the geocodes joined to
# it (file-name notation: "2526" = SY 2025-26). The two differ when NCES has
# posted a directory year before its EDGE geocodes; a school new in the
# directory year then has NULL coordinates, county and locale.
CCD_YEAR = nces_download.CCD_YEAR
EDGE_YEAR = nces_download.EDGE_YEAR

# Contract enum vocabularies (imported by the dimension contract emitter so
# the contracts can never drift from the build logic).
SCHOOL_LEVEL_ENUM = ["elementary", "middle", "high", "k12", "other"]
LOCALE_ENUM = ["city", "suburb", "town", "rural"]
# Canonical grade-span codes for grade_low/grade_high — the repo's grade
# vocabulary (matches fact tables' grade_level codes; NOT the CCD's PK/KG).
GRADE_SPAN_VALUES = ["pk", "k"] + [f"{g:02d}" for g in range(1, 13)]

# CCD school LEVEL text -> our enum. Elementary/Middle/High map directly;
# everything else the CCD distinguishes (Other, Prekindergarten, Ungraded,
# Adult Education, Secondary — GA's Secondary schools are freshman campuses /
# junior highs spanning the middle/high boundary) maps to ``other``; Not
# reported / Not applicable -> NULL. A LEVEL text outside this map fails the
# build. The k12 override is applied after this mapping (see
# load_ccd_school_directory).
CCD_SCHOOL_LEVEL_MAP = {
    "Elementary": "elementary",
    "Middle": "middle",
    "High": "high",
    "Other": "other",
    "Prekindergarten": "other",
    "Ungraded": "other",
    "Adult Education": "other",
    "Secondary": "other",
    "Not reported": None,
    "Not applicable": None,
}

# EDGE urban-centric LOCALE code -> collapsed major class (2-digit codes).
# Anything else (blank, not assigned, missing) -> NULL.
CCD_LOCALE_MAP = {
    "11": "city",
    "12": "city",
    "13": "city",
    "21": "suburb",
    "22": "suburb",
    "23": "suburb",
    "31": "town",
    "32": "town",
    "33": "town",
    "41": "rural",
    "42": "rural",
    "43": "rural",
}

# CCD grade code (GSLO/GSHI) -> canonical grade string: PK -> pk, KG -> k,
# 01-12 unchanged. 13 (grade 13), UG (ungraded), AE (adult education),
# N (not applicable) and M (missing) -> NULL. A code outside this map fails
# the build.
CCD_GRADE_MAP = (
    {"PK": "pk", "KG": "k"}
    | {f"{g:02d}": f"{g:02d}" for g in range(1, 13)}
    | {code: None for code in ("13", "UG", "AE", "N", "M")}
)

# CCD UPDATED_STATUS codes that count as an OPEN operational status for the
# ``active`` flag: 1 Open, 3 New, 4 Added, 5 Changed Agency, 8 Reopened.
# 2 Closed, 6 Inactive and 7 Future are not open. A code outside 1-8 fails
# the build.
CCD_OPEN_STATUS = {"1", "3", "4", "5", "8"}
CCD_STATUS_CODES = {str(code) for code in range(1, 9)}

# CCD CHARTER_TEXT -> charter flag. Not applicable -> False; anything else
# (missing) -> NULL.
CCD_CHARTER_MAP = {"Yes": True, "No": False, "Not applicable": False}

# District types the CCD LEA universe structurally excludes — Georgia's
# state-operated schools (Deaf/Blind, 799-prefix) and the state-managed
# pseudo-districts (RTC). For these, ``active`` is NULL (unknowable from the
# CCD), never False: False would misread as "closed" for entities that are
# in fact operating.
CCD_OUT_OF_SCOPE_DISTRICT_TYPES = {"state_school", "state_special"}


def _detect_col(columns: list[str], candidates: list[str]) -> str | None:
    """Find the first matching column name in a DataFrame's columns.

    Args:
        columns: List of column names from the bronze file.
        candidates: List of accepted column-name aliases in priority order.

    Returns:
        The matching column name, or None if no alias is present.
    """
    column_set = set(columns)
    for col in candidates:
        if col in column_set:
            return col
    return None


def _detect_district_code_col(columns: list[str]) -> str | None:
    """Find the district code column name in a DataFrame's columns."""
    return _detect_col(columns, DISTRICT_CODE_COLUMNS)


def _classify_district_type(code: str) -> str:
    """Classify a district by its GOSA code.

    Explicit per-code overrides (RESAs, state agencies, legacy charter /
    special schools) win over the prefix rules so genuine non-districts are
    not emitted as `standard`. Falls back to the code-prefix rules, then to
    `standard`.

    Args:
        code: GOSA district code string (zfill(3)-normalized).

    Returns:
        District type string.
    """
    if code in DISTRICT_TYPE_OVERRIDES:
        return DISTRICT_TYPE_OVERRIDES[code]
    for prefix, district_type in DISTRICT_TYPE_RULES:
        if code.startswith(prefix):
            return district_type
    return "standard"


def scan_bronze_entities() -> pl.DataFrame:
    """Scan all GOSA bronze files to collect district and school entities.

    Only processes Era 3+ files (2011 onward). Header conventions vary by
    topic and year, so for each column slot (district_code, district_name,
    school_code, school_name) the scanner tries every alias listed in the
    module-level ``*_COLUMNS`` lists and uses the first one it finds.
    Earlier eras use a compound ``SysSchoolID`` column and are handled by
    ``scan_pre2011_gosa_schools``/``scan_pre2011_gosa_districts``.

    A file is included if it has at least a district code column and a
    district name column. School code/name are optional — many topics are
    district- or state-level only.

    Returns:
        DataFrame with columns: district_code, district_name, school_code,
        school_name, year.
    """
    all_records: list[pl.DataFrame] = []

    topic_dirs = sorted(d for d in GOSA_BRONZE_ROOT.iterdir() if d.is_dir())
    logger.info(f"Scanning {len(topic_dirs)} GOSA topics for dimension data")

    for topic_dir in topic_dirs:
        files = list_bronze_files(topic_dir)
        for path in files:
            year = extract_year_from_filename(path.name)
            if year is None or year < 2011:
                continue

            try:
                df = read_bronze_file(path)
            except Exception as e:
                logger.warning(f"Failed to read {path}: {e}")
                continue

            # Detect each column slot independently so that topics with
            # non-canonical headers (e.g., revenues_and_expenditures uses
            # DISTRICT_CODE/SCHOOL_CODE/DISTRICT_NAME/SCHOOL_NAME for
            # 2011-2022; retained_students uses "School District Code"
            # style headers) still contribute their entities.
            district_code_col = _detect_col(df.columns, DISTRICT_CODE_COLUMNS)
            district_name_col = _detect_col(df.columns, DISTRICT_NAME_COLUMNS)
            if district_code_col is None or district_name_col is None:
                continue

            school_code_col = _detect_col(df.columns, SCHOOL_CODE_COLUMNS)
            school_name_col = _detect_col(df.columns, SCHOOL_NAME_COLUMNS)
            has_school = school_code_col is not None and school_name_col is not None

            # Extract relevant columns, renaming to standard names
            select_exprs = [
                pl.col(district_code_col)
                .cast(pl.Utf8)
                .str.strip_chars()
                .alias("district_code"),
                pl.col(district_name_col)
                .cast(pl.Utf8)
                .str.strip_chars()
                .alias("district_name"),
                pl.lit(year).cast(pl.Int32).alias("year"),
            ]

            if has_school:
                select_exprs.extend(
                    [
                        pl.col(school_code_col)
                        .cast(pl.Utf8)
                        .str.strip_chars()
                        .alias("school_code"),
                        pl.col(school_name_col)
                        .cast(pl.Utf8)
                        .str.strip_chars()
                        .alias("school_name"),
                    ]
                )
            else:
                select_exprs.extend(
                    [
                        pl.lit(None).cast(pl.Utf8).alias("school_code"),
                        pl.lit(None).cast(pl.Utf8).alias("school_name"),
                    ]
                )

            extracted = df.select(select_exprs)
            all_records.append(extracted)

    if not all_records:
        raise ValueError("No bronze files found with expected columns")

    combined = pl.concat(all_records)
    logger.info(f"Collected {combined.height:,} raw entity records from bronze files")
    return combined


def scan_pre2011_gosa_schools() -> pl.DataFrame | None:
    """Scan pre-2011 GOSA bronze for the schools dimension only.

    Pre-2011 GOSA files use a compound ``SysSchoolID`` column of the form
    ``"<system>:<school>"`` where ``school == "ALL"`` is a district
    aggregate row. School names are in one of several columns
    (``School Name``, ``SchoolName``, ``SchoolNme``, ``schoolname``).

    These years are scanned for the school dim. District-aggregate rows
    (``school == "ALL"``) are skipped here and harvested separately by
    ``scan_pre2011_gosa_districts``; both are applied to their respective
    dims as fallbacks only, so canonical Era 3+ names always win for codes
    that exist in both eras (e.g., "Atlanta Public Schools" is preserved
    over the older "Atlanta City"). Pre-2011 schools are added when their
    composite key is not already present in the Era 3+ scan, providing a
    fallback for schools that closed before 2011.

    Returns:
        DataFrame with columns: ``district_code``, ``school_code``,
        ``school_name``, ``year``. ``district_name`` is intentionally
        omitted — pre-2011 sources may carry a system name but it is not
        used for the districts dim. Returns None if no records were found.
    """
    all_records: list[pl.DataFrame] = []

    topic_dirs = sorted(d for d in GOSA_BRONZE_ROOT.iterdir() if d.is_dir())

    for topic_dir in topic_dirs:
        files = list_bronze_files(topic_dir)
        for path in files:
            year = extract_year_from_filename(path.name)
            if year is None or year >= 2011:
                continue

            try:
                df = read_bronze_file(path)
            except Exception as e:
                logger.warning(f"Failed to read pre-2011 {path}: {e}")
                continue

            # Detect compound ID column for this file's variant
            id_col = next(
                (c for c in PRE2011_COMPOUND_ID_COLUMNS if c in df.columns),
                None,
            )
            if id_col is None:
                continue

            # Detect school name column variant
            name_col = next(
                (c for c in PRE2011_SCHOOL_NAME_COLUMNS if c in df.columns),
                None,
            )
            if name_col is None:
                continue

            try:
                # Parse compound ID into (district_code, school_code).
                # Skip rows where the school component is "ALL" — those
                # are district aggregates and don't belong in the school
                # dim. Bronze rows with a missing/empty ``school_name`` are
                # kept and back-filled with a stable placeholder name so
                # the (district_code, school_code) pair is still present
                # in the schools dim — topic fact tables otherwise produce
                # orphan FKs that silently break API joins. Mirrors the
                # ``HARDCODED_DISTRICTS`` precedent: fact rows stay clean,
                # dim absorbs the messiness.
                #
                # Note on the validity filter: a handful of pre-2011 CSV
                # files have parser-corruption rows where the compound ID
                # split produces strings with commas/quotes/etc. We require
                # district_code to look like a normal numeric district
                # code (1-7 digits, optionally with a hyphen for the 2015
                # ``782-0410`` charter shape) and school_code to start
                # with at least one digit (real bronze sometimes carries a
                # legitimate trailing alphanumeric tag like ``2052x``).
                ext = (
                    df.select([id_col, name_col])
                    .with_columns(
                        pl.col(id_col).cast(pl.Utf8).str.strip_chars().alias("_id"),
                        pl.col(name_col)
                        .cast(pl.Utf8)
                        .str.strip_chars()
                        .alias("school_name"),
                    )
                    .filter(pl.col("_id").str.contains(":"))
                    .with_columns(
                        pl.col("_id").str.split(":").list.get(0).alias("district_code"),
                        pl.col("_id").str.split(":").list.get(1).alias("school_code"),
                    )
                    .filter(
                        pl.col("school_code").is_not_null()
                        & ~pl.col("school_code")
                        .str.to_uppercase()
                        .is_in(SCHOOL_SENTINELS)
                        # Reject parser-corruption rows whose codes don't
                        # match the expected shape.
                        & pl.col("district_code").str.contains(r"^\d{1,7}(-\d+)?$")
                        & pl.col("school_code").str.contains(r"^\d+[A-Za-z]?$")
                        # Reject rows whose school_code becomes a sentinel
                        # after zfill (e.g. bronze ``069:0`` → ``0000``).
                        & ~pl.col("school_code")
                        .str.zfill(4)
                        .str.to_uppercase()
                        .is_in(SCHOOL_SENTINELS)
                    )
                    .with_columns(
                        # Back-fill null/empty school names with a stable
                        # placeholder so the composite key is preserved.
                        pl.when(
                            pl.col("school_name").is_null()
                            | (pl.col("school_name").str.len_chars() == 0)
                        )
                        .then(
                            pl.format(
                                "Unknown School {} ({})",
                                pl.col("school_code"),
                                pl.col("district_code"),
                            )
                        )
                        .otherwise(pl.col("school_name"))
                        .alias("school_name")
                    )
                    .select(["district_code", "school_code", "school_name"])
                    .with_columns(pl.lit(year).cast(pl.Int32).alias("year"))
                )
                if ext.height > 0:
                    all_records.append(ext)
            except Exception as e:
                logger.debug(f"Pre-2011 parse failed for {path}: {e}")
                continue

    if not all_records:
        logger.info("Pre-2011 GOSA scan: no school records extracted")
        return None

    combined = pl.concat(all_records, how="diagonal")
    logger.info(
        f"Pre-2011 GOSA scan: collected {combined.height:,} school records "
        f"from years 2004-2010"
    )
    return combined


def scan_pre2011_gosa_districts() -> pl.DataFrame | None:
    """Scan pre-2011 GOSA bronze for district aggregate rows.

    Pre-2011 GOSA files carry a compound ``SysSchoolID`` of the form
    ``"<system>:<school>"`` where ``school == "ALL"`` indicates a district
    aggregate row. The district name on those aggregate rows lives in the
    same school-name column variant (``School Name`` / ``SchoolName`` /
    ``SchoolNme`` / ``schoolname``).

    Used as a **fallback only** by ``build_districts`` — codes already
    present in Era 3+ keep their canonical modern name, so this never
    overrides "Atlanta Public Schools" with the older "Atlanta City". It
    fills in pre-2011-only districts (e.g., 795 CCAT, 796 Odyssey,
    797 KidsPeace, 798 Mountain Education Center) that closed or merged
    before Era 3+ began.

    Returns:
        DataFrame with columns: ``district_code``, ``district_name``,
        ``year``. Returns None if no records were found.
    """
    all_records: list[pl.DataFrame] = []

    topic_dirs = sorted(d for d in GOSA_BRONZE_ROOT.iterdir() if d.is_dir())

    for topic_dir in topic_dirs:
        files = list_bronze_files(topic_dir)
        for path in files:
            year = extract_year_from_filename(path.name)
            if year is None or year >= 2011:
                continue

            try:
                df = read_bronze_file(path)
            except Exception as e:
                logger.warning(f"Failed to read pre-2011 {path}: {e}")
                continue

            id_col = next(
                (c for c in PRE2011_COMPOUND_ID_COLUMNS if c in df.columns),
                None,
            )
            if id_col is None:
                continue

            # The district name on aggregate rows lives in the school-name
            # column variant. Prefer an explicit system-name column when
            # the file carries one.
            name_col = next(
                (c for c in PRE2011_DISTRICT_NAME_COLUMNS if c in df.columns),
                None,
            )
            if name_col is None:
                name_col = next(
                    (c for c in PRE2011_SCHOOL_NAME_COLUMNS if c in df.columns),
                    None,
                )
            if name_col is None:
                continue

            try:
                ext = (
                    df.select([id_col, name_col])
                    .with_columns(
                        pl.col(id_col).cast(pl.Utf8).str.strip_chars().alias("_id"),
                        pl.col(name_col)
                        .cast(pl.Utf8)
                        .str.strip_chars()
                        .alias("district_name"),
                    )
                    .filter(pl.col("_id").str.contains(":"))
                    .with_columns(
                        pl.col("_id").str.split(":").list.get(0).alias("district_code"),
                        pl.col("_id").str.split(":").list.get(1).alias("school_code"),
                    )
                    # Keep only district-aggregate rows (school component = "ALL").
                    .filter(
                        pl.col("school_code").str.to_uppercase().is_in(SCHOOL_SENTINELS)
                        & pl.col("district_code").is_not_null()
                        & (pl.col("district_code").str.len_chars() > 0)
                        & ~pl.col("district_code")
                        .str.to_uppercase()
                        .is_in(DISTRICT_SENTINELS)
                        & pl.col("district_name").is_not_null()
                        & (pl.col("district_name").str.len_chars() > 0)
                    )
                    .select(["district_code", "district_name"])
                    .with_columns(pl.lit(year).cast(pl.Int32).alias("year"))
                )
                if ext.height > 0:
                    all_records.append(ext)
            except Exception as e:
                logger.debug(f"Pre-2011 districts parse failed for {path}: {e}")
                continue

    if not all_records:
        logger.info("Pre-2011 GOSA districts scan: no records extracted")
        return None

    combined = pl.concat(all_records, how="diagonal")
    logger.info(
        f"Pre-2011 GOSA districts scan: collected {combined.height:,} district "
        f"aggregate records from years 2004-2010"
    )
    return combined


# Canonical header names for Georgia Insights bronze columns. Bronze headers
# are normalized via _canon_gi_col (uppercase + whitespace collapsed) before
# lookup. Multiple names per slot because sub_topics use different conventions
# (EOC uses "System Code", CCRPI uses "System ID", etc.).
_GI_DISTRICT_CODE_HEADERS = ("SYSTEM CODE", "SYSTEM ID")
_GI_SCHOOL_CODE_HEADERS = ("SCHOOL CODE", "SCHOOL ID")
_GI_DISTRICT_NAME_HEADERS = ("SYSTEM NAME",)
_GI_SCHOOL_NAME_HEADERS = ("SCHOOL NAME",)
# Some Spring 2016 EOC school files ship a single compound 7-digit "Key"
# column (system_code * 10000 + school_code) instead of separate code columns.
_GI_COMPOUND_KEY_HEADERS = ("KEY",)

# Header row offsets to try when reading a Georgia Insights sheet. EOC files
# have a title on row 0 and the real header on row 1 (single) or rows 1-2
# (multi-row, 2024+). CCRPI files have the header on row 0. We try each
# offset and keep the first one whose columns match an expected code header.
_GI_HEADER_TRIES: tuple[int | list[int], ...] = (1, [1, 2], 0)


def _canon_gi_col(col) -> str:
    """Canonicalize a Georgia Insights bronze column name.

    For multi-row headers, pandas returns tuples; take the last level (the
    leaf header) and fold to uppercase with whitespace collapsed.
    """
    if isinstance(col, tuple):
        col = col[-1]
    return " ".join(str(col).upper().split())


def _extract_gi_entities_from_pdf(pdf: pd.DataFrame, year: int) -> pl.DataFrame | None:
    """Extract entity records from a single Georgia Insights sheet.

    Returns None if the sheet has no recognizable code columns (common for
    state-only files where the only subject identifier is "Content Area").
    """
    if pdf.empty:
        return None

    # Flatten all column names to canonical uppercase strings before handing
    # to polars. Pandas multi-row headers produce MultiIndex columns (tuples)
    # which polars cannot address by lookup; taking the leaf level here
    # standardizes single-row and multi-row headers to the same shape.
    pdf = pdf.copy()
    pdf.columns = [_canon_gi_col(c) for c in pdf.columns]
    # Drop duplicate canonical names (rare but possible when two leaves
    # collide after canonicalization, e.g. empty "Unnamed" siblings).
    pdf = pdf.loc[:, ~pd.Index(pdf.columns).duplicated()]

    canonical_cols = set(pdf.columns)

    dist_code_col = next(
        (h for h in _GI_DISTRICT_CODE_HEADERS if h in canonical_cols), None
    )
    compound_key_col = next(
        (h for h in _GI_COMPOUND_KEY_HEADERS if h in canonical_cols), None
    )
    if dist_code_col is None and compound_key_col is None:
        return None

    sch_code_col = next(
        (h for h in _GI_SCHOOL_CODE_HEADERS if h in canonical_cols), None
    )
    dist_name_col = next(
        (h for h in _GI_DISTRICT_NAME_HEADERS if h in canonical_cols), None
    )
    sch_name_col = next(
        (h for h in _GI_SCHOOL_NAME_HEADERS if h in canonical_cols), None
    )

    df = pl.from_pandas(pdf.astype(str))

    if compound_key_col is not None and dist_code_col is None:
        # Compound 7-digit key → 3-digit district + 4-digit school.
        df = df.with_columns(
            pl.col(compound_key_col).str.strip_chars().alias("_key_raw")
        )
        df = df.filter(pl.col("_key_raw").str.len_chars() == 7)
        df = df.with_columns(
            pl.col("_key_raw").str.slice(0, 3).alias("district_code"),
            pl.col("_key_raw").str.slice(3, 4).alias("school_code"),
        )
    else:
        df = df.with_columns(
            pl.col(dist_code_col).str.strip_chars().alias("district_code")
        )
        if sch_code_col is not None:
            df = df.with_columns(
                pl.col(sch_code_col).str.strip_chars().alias("school_code")
            )
        else:
            df = df.with_columns(pl.lit(None).cast(pl.Utf8).alias("school_code"))

    df = df.with_columns(
        (
            pl.col(dist_name_col).str.strip_chars()
            if dist_name_col is not None
            else pl.lit(None).cast(pl.Utf8)
        ).alias("district_name"),
        (
            pl.col(sch_name_col).str.strip_chars()
            if sch_name_col is not None
            else pl.lit(None).cast(pl.Utf8)
        ).alias("school_name"),
        pl.lit(year).cast(pl.Int32).alias("year"),
    )

    df = df.select(
        ["district_code", "district_name", "school_code", "school_name", "year"]
    )

    # Drop the "nan" strings that come from pandas.astype(str) on NaN cells.
    for col in ("district_code", "district_name", "school_code", "school_name"):
        df = df.with_columns(
            pl.when(pl.col(col).str.to_lowercase().is_in(["nan", "none", ""]))
            .then(None)
            .otherwise(pl.col(col))
            .alias(col)
        )

    # Filter out aggregate/sentinel rows and obviously-invalid district codes.
    df = df.filter(
        pl.col("district_code").is_not_null()
        & ~pl.col("district_code").str.to_uppercase().is_in(DISTRICT_SENTINELS)
    )

    return df if df.height > 0 else None


def _read_gi_sheets(
    source: Path | io.BytesIO, label: str
) -> dict[str, pd.DataFrame] | None:
    """Read every sheet in a Georgia Insights Excel file.

    Tries each header offset in _GI_HEADER_TRIES and returns the first result
    whose first sheet contains an expected code column. Returns None if no
    offset produces recognizable columns.
    """
    for header in _GI_HEADER_TRIES:
        try:
            sheets = pd.read_excel(source, sheet_name=None, header=header, dtype=str)
        except Exception as e:
            logger.debug(f"Failed to read {label} with header={header}: {e}")
            if isinstance(source, io.BytesIO):
                source.seek(0)
            continue

        # Check whether any sheet has a recognizable code header.
        for pdf in sheets.values():
            canonical = {_canon_gi_col(c) for c in pdf.columns}
            if canonical & (
                set(_GI_DISTRICT_CODE_HEADERS) | set(_GI_COMPOUND_KEY_HEADERS)
            ):
                return sheets
        if isinstance(source, io.BytesIO):
            source.seek(0)

    return None


def _read_gi_csv(path: Path) -> pd.DataFrame | None:
    """Read a Georgia Insights CSV file with multi-line header tolerance.

    GI enrollment CSVs typically begin with 3-4 preamble lines (e.g., a
    title row, a sub-title, a date row, an empty separator) before the
    real header line. The header line is the first line that begins with
    a recognized code column name (e.g., "System ID,") possibly preceded
    by a quote.

    Returns:
        A pandas DataFrame, or None if no recognizable header was found
        within the first 20 lines.
    """
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception as e:
        logger.debug(f"Failed to read GI CSV {path}: {e}")
        return None

    lines = text.split("\n")
    header_row = None
    for i, line in enumerate(lines[:20]):
        # Use the csv module to parse the first row tokens robustly
        # (handles quoted values like "System ID","System Name",...).
        try:
            first_tokens = next(csv.reader([line]))
        except Exception:
            continue
        canonical_first = {_canon_gi_col(t) for t in first_tokens}
        if canonical_first & (
            set(_GI_DISTRICT_CODE_HEADERS) | set(_GI_COMPOUND_KEY_HEADERS)
        ):
            header_row = i
            break

    if header_row is None:
        return None

    try:
        # ``skiprows`` (not ``header``) is correct here because preamble
        # rows often have a single un-quoted text cell whose width
        # mismatches the real header row's column count, which confuses
        # pandas's column-count alignment when ``header`` is used alone.
        return pd.read_csv(
            io.StringIO(text),
            skiprows=header_row,
            dtype=str,
            on_bad_lines="skip",
        )
    except Exception as e:
        logger.debug(f"Pandas CSV read failed for {path}: {e}")
        return None


def scan_georgia_insights_entities() -> pl.DataFrame | None:
    """Scan all Georgia Insights Excel/zip bronze files for district/school entities.

    Walks every sub_topic under ``GEORGIA_INSIGHTS_BRONZE_ROOT``, reads each
    xls/xlsx (and inner sheets within zip archives), and extracts
    identifier + name records for dimensions. Files whose headers do not
    match any expected code column are skipped silently — they are assumed
    to be state-only or non-geography-keyed topics.

    CSV files are NOT included here — they are scanned separately by
    ``scan_georgia_insights_csv_fallback`` and used only as a fallback for
    codes not otherwise present in the dim. This preserves the historical
    "State Charter Schools-" naming for charter codes that have since been
    rebranded by GADOE to "State Specialty Schools I-" in the FTE
    enrollment CSVs (older bronze for other topics still references the
    old names, and the rename would otherwise break name-based matching
    in those topics' transforms).

    Returns None if the directory does not exist or no entities were
    extracted; callers should tolerate None to allow dimension rebuilds to
    proceed from GOSA alone.
    """
    if not GEORGIA_INSIGHTS_BRONZE_ROOT.exists():
        return None

    all_records: list[pl.DataFrame] = []
    files_scanned = 0
    files_skipped = 0

    topic_dirs = [
        d for d in sorted(GEORGIA_INSIGHTS_BRONZE_ROOT.rglob("*")) if d.is_dir()
    ]
    logger.info(
        f"Scanning Georgia Insights bronze under {GEORGIA_INSIGHTS_BRONZE_ROOT}"
    )

    for topic_dir in topic_dirs:
        for path in sorted(topic_dir.iterdir()):
            if not path.is_file():
                continue
            suffix = path.suffix.lower()
            if suffix not in (".xls", ".xlsx", ".zip"):
                continue

            year = extract_year_from_filename(path.name)
            if year is None:
                continue

            files_scanned += 1

            if suffix == ".zip":
                try:
                    with zipfile.ZipFile(path) as zf:
                        for inner_name in zf.namelist():
                            if not inner_name.lower().endswith((".xls", ".xlsx")):
                                continue
                            with zf.open(inner_name) as fh:
                                buf = io.BytesIO(fh.read())
                            label = f"{path.name}:{inner_name}"
                            sheets = _read_gi_sheets(buf, label)
                            if sheets is None:
                                files_skipped += 1
                                continue
                            for pdf in sheets.values():
                                rec = _extract_gi_entities_from_pdf(pdf, year)
                                if rec is not None:
                                    all_records.append(rec)
                except zipfile.BadZipFile as e:
                    logger.warning(f"Bad zip {path}: {e}")
                    files_skipped += 1
                continue

            sheets = _read_gi_sheets(path, path.name)
            if sheets is None:
                files_skipped += 1
                continue
            for pdf in sheets.values():
                rec = _extract_gi_entities_from_pdf(pdf, year)
                if rec is not None:
                    all_records.append(rec)

    if not all_records:
        logger.info(
            f"Georgia Insights scan: no entities extracted "
            f"({files_scanned} files scanned, {files_skipped} skipped)"
        )
        return None

    combined = pl.concat(all_records)
    logger.info(
        f"Georgia Insights scan: collected {combined.height:,} raw entity "
        f"records from {files_scanned} files ({files_skipped} skipped)"
    )
    return combined


def scan_georgia_insights_csv_fallback() -> pl.DataFrame | None:
    """Scan Georgia Insights CSV bronze files (used as a fallback only).

    GI CSVs (FTE Enrollment series, etc.) carry district/school identifiers
    that the Excel/zip scanner doesn't see — most importantly the
    Department of Corrections (890) and Department of Human Resources (892)
    sentinel agencies, which never appear with clean district names in
    GOSA bronze. They also carry rebranded charter names ("State Specialty
    Schools I-…") that DIFFER from the historical names other topics'
    bronze still uses ("State Charter Schools-…").

    To avoid breaking name-based matching in transforms that consume older
    bronze, the caller should treat this DataFrame as a supplement only:
    add codes that are missing from the primary scan, never overwrite
    existing entries.

    Returns:
        DataFrame with columns: ``district_code``, ``district_name``,
        ``school_code``, ``school_name``, ``year``. Returns None if the
        directory does not exist or no entities were extracted.
    """
    if not GEORGIA_INSIGHTS_BRONZE_ROOT.exists():
        return None

    all_records: list[pl.DataFrame] = []
    files_scanned = 0
    files_skipped = 0

    topic_dirs = [
        d for d in sorted(GEORGIA_INSIGHTS_BRONZE_ROOT.rglob("*")) if d.is_dir()
    ]

    for topic_dir in topic_dirs:
        for path in sorted(topic_dir.iterdir()):
            if not path.is_file() or path.suffix.lower() != ".csv":
                continue

            year = extract_year_from_filename(path.name)
            if year is None:
                continue

            files_scanned += 1
            pdf = _read_gi_csv(path)
            if pdf is None:
                files_skipped += 1
                continue
            rec = _extract_gi_entities_from_pdf(pdf, year)
            if rec is not None:
                all_records.append(rec)

    if not all_records:
        logger.info(
            f"Georgia Insights CSV fallback: no entities extracted "
            f"({files_scanned} files scanned, {files_skipped} skipped)"
        )
        return None

    combined = pl.concat(all_records)
    logger.info(
        f"Georgia Insights CSV fallback: collected {combined.height:,} raw "
        f"entity records from {files_scanned} files ({files_skipped} skipped)"
    )
    return combined


def _district_rows(scan: pl.DataFrame) -> pl.DataFrame:
    """Every distinct (district_code, district_name, year) row of one scan,
    sentinel rows dropped and codes canonicalized: hyphens are stripped
    before the zfill so the 2015-era charter code ``782-0410`` collapses
    onto the 2016+ form ``7820410`` (topic transforms strip them on the
    fact-table side too, so the dim PK stays in sync), then codes are
    zero-padded to 3 digits (7-digit charter codes are preserved)."""
    return (
        scan.select(["district_code", "district_name", "year"])
        .filter(
            pl.col("district_code").is_not_null()
            & pl.col("district_name").is_not_null()
            # Aggregate-level sentinel values are not real districts.
            & ~pl.col("district_code").str.to_uppercase().is_in(DISTRICT_SENTINELS)
            & ~pl.col("district_name").str.to_uppercase().is_in(DISTRICT_SENTINELS)
        )
        .unique()
        .with_columns(pl.col("district_code").str.replace_all("-", "").str.zfill(3))
    )


def _latest_district_names(rows: pl.DataFrame) -> pl.DataFrame:
    """One row per district_code: the latest year's name. Year descending
    lets the modern name win when a code appears in both the hyphenated
    (2015) and unhyphenated (2016+) shape. Name ascending is the SECONDARY
    sort key: when two names share the latest year the winner must be
    deterministic (alphabetical) — an unstable tie-break here made every
    rebuild flip ~67 district names, which breaks hash-based drift
    detection."""
    return (
        rows.sort(["year", "district_name"], descending=[True, False])
        .group_by("district_code")
        .first()
        .drop("year")
    )


def district_name_observations(
    raw: pl.DataFrame,
    fallback_raw: pl.DataFrame | None = None,
    pre2011_fallback_raw: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """Every distinct (district_code, district_name, year) spelling the three
    district scans carry, codes formatted exactly as ``build_districts``
    formats them. The truncation repair reads a district's other spellings
    from here."""
    parts = [
        _district_rows(scan)
        for scan in (raw, fallback_raw, pre2011_fallback_raw)
        if scan is not None and scan.height > 0
    ]
    return pl.concat(parts, how="diagonal").unique()


def build_districts(
    raw: pl.DataFrame,
    fallback_raw: pl.DataFrame | None = None,
    pre2011_fallback_raw: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """Build the districts dimension table from raw scan data.

    Deduplicates by district_code, keeping the latest year's name.
    Adds census IDs and classifies district types. Fallback scans are
    layered in priority order:

    1. ``raw`` (Era 3+ GOSA + Georgia Insights Excel) — canonical modern names.
    2. ``fallback_raw`` (Georgia Insights CSV) — fills in codes the primary
       scan didn't see (e.g., Department of Corrections code 890).
    3. ``pre2011_fallback_raw`` (pre-2011 GOSA aggregate rows) — fills in
       codes that closed before 2011 (e.g., 795 CCAT, 798 Mountain Education
       Center).

    Existing codes are never overwritten by a fallback — this preserves
    stable canonical names across rebrands. Hard-coded entries from
    ``HARDCODED_DISTRICTS`` are then merged in: they replace any
    bronze-derived row with a colliding code, and are added if missing.

    Args:
        raw: Raw scan data from scan_bronze_entities() (and optionally
            ``scan_georgia_insights_entities``).
        fallback_raw: Optional supplementary scan (e.g. from
            ``scan_georgia_insights_csv_fallback``) used to fill in codes
            absent from the primary scan.
        pre2011_fallback_raw: Optional pre-2011 GOSA district scan from
            ``scan_pre2011_gosa_districts()``, applied after ``fallback_raw``
            to recover codes that disappeared before Era 3+.

    Returns:
        Districts dimension DataFrame.
    """
    districts = _latest_district_names(_district_rows(raw))

    # Merge in fallback codes (e.g. from GI CSVs) that are missing from
    # the primary scan. Anti-join on district_code so we never overwrite
    # an existing name — only add new codes.
    if fallback_raw is not None and fallback_raw.height > 0:
        fb = _latest_district_names(_district_rows(fallback_raw))
        existing_codes = districts.select("district_code")
        new_codes = fb.join(existing_codes, on="district_code", how="anti")
        if new_codes.height > 0:
            logger.info(
                f"Adding {new_codes.height} districts from fallback scan "
                f"(codes not in primary scan)"
            )
            districts = pl.concat([districts, new_codes], how="diagonal")

    # Merge in pre-2011 GOSA district aggregates as a final fallback. Anti-join
    # on district_code so modern canonical names always win for codes that
    # exist in both eras.
    if pre2011_fallback_raw is not None and pre2011_fallback_raw.height > 0:
        pre = _latest_district_names(_district_rows(pre2011_fallback_raw))
        existing_codes = districts.select("district_code")
        new_codes = pre.join(existing_codes, on="district_code", how="anti")
        if new_codes.height > 0:
            logger.info(
                f"Adding {new_codes.height} districts from pre-2011 GOSA scan "
                f"(codes not in primary or CSV fallback scans)"
            )
            districts = pl.concat([districts, new_codes], how="diagonal")

    # Apply title case with proper noun handling (DeKalb, McIntosh, etc.)
    districts = districts.with_columns(
        title_case_name(pl.col("district_name")).alias("district_name")
    )

    # Add Census district ID via crosswalk matching
    districts = add_census_district_code(
        districts,
        district_name_col="district_name",
        output_col="district_census_id",
        district_code_col="district_code",
    )

    # Classify district type by code prefix
    districts = districts.with_columns(
        pl.col("district_code")
        .map_elements(_classify_district_type, return_dtype=pl.Utf8)
        .alias("district_type")
    )

    # Final column order
    districts = districts.select(
        [
            "district_code",
            "district_name",
            "district_census_id",
            "district_type",
        ]
    )

    # Merge in hard-coded entries. These take precedence over any
    # bronze-derived row with the same code (e.g., a misspelling or a
    # transient pre-merger name) and are inserted if the code is missing.
    if HARDCODED_DISTRICTS:
        hardcoded = pl.DataFrame(
            {
                "district_code": list(HARDCODED_DISTRICTS.keys()),
                "district_name": [v[0] for v in HARDCODED_DISTRICTS.values()],
                "district_census_id": [v[1] for v in HARDCODED_DISTRICTS.values()],
                "district_type": [v[2] for v in HARDCODED_DISTRICTS.values()],
            },
            schema={
                "district_code": pl.Utf8,
                "district_name": pl.Utf8,
                "district_census_id": pl.Utf8,
                "district_type": pl.Utf8,
            },
        )
        # Drop bronze rows whose code is hard-coded, then concat.
        districts = districts.filter(
            ~pl.col("district_code").is_in(list(HARDCODED_DISTRICTS.keys()))
        )
        districts = pl.concat([districts, hardcoded])

    # Post-merge length guard. Education district codes are either 3-digit
    # standard codes or 7-digit charter codes (per src/etl/education/CLAUDE.md
    # ID rules), with a small allowlist of formal pseudo-district codes
    # (PSEUDO_DISTRICT_CODES) that survive the guard. Anything else slipped
    # through earlier filtering — drop it so the dimension doesn't expose
    # junk codes via the API.
    code_len = pl.col("district_code").str.len_chars()
    valid_shape = code_len.is_in([3, 7]) | pl.col("district_code").is_in(
        list(PSEUDO_DISTRICT_CODES)
    )
    bad_lengths = districts.filter(~valid_shape)
    if bad_lengths.height > 0:
        samples = bad_lengths.head(5).to_dicts()
        logger.warning(
            f"Dropping {bad_lengths.height} districts with invalid code shapes "
            f"(must be 3 or 7 chars, or in PSEUDO_DISTRICT_CODES). "
            f"Samples: {samples}"
        )
        districts = districts.filter(valid_shape)

    districts = districts.sort("district_code")
    return districts


_SCHOOL_ROW_COLUMNS = ["school_code", "school_name", "district_code", "year"]


def _format_school_keys(rows: pl.DataFrame) -> pl.DataFrame:
    """Zero-pad school codes to 4 and district codes to 3. Hyphens are
    stripped from district_code first so 2015-era charter codes
    (``782-0410``) collapse onto the 2016+ form (``7820410``); topic
    transforms do the same on the fact-table side."""
    return rows.with_columns(
        pl.col("school_code").str.zfill(4),
        pl.col("district_code").str.replace_all("-", "").str.zfill(3),
    )


# School rows keyed under a charter system's parent code (782 State Charter
# Schools, 783 State Commission Charter Schools) instead of the charter's own
# 7-digit code. The Georgia Insights Milestones and growth-model files of
# 2014-2017 key their charters this way; their transforms promote the rows to
# the 7-digit code (``georgiainsights/_charter_district_promotion.py``), and
# the schools dimension leaves the parent-coded keys out
# (``PARENT_CODED_SCHOOL_DUPLICATES`` below). Later files
# that do it (the 2025 HOPE file: 782/0108, 783/0103, 783/0210) are re-keyed
# by their transforms too, and their rows add no key the 2014-2017 files lack,
# only a later name ("CCAT High School" for 783/0103, a campus GOSA's files
# have named Statesboro STEAM Academy since 2017), so they are not scanned.
CHARTER_PARENT_CODES: tuple[str, ...] = ("782", "783")
CHARTER_PARENT_SCHOOL_ROWS_LAST_YEAR = 2017
# Parent-coded school keys left out of the schools dimension: no fact table
# uses them (every topic keys these charters by the 7-digit code), and a name
# lookup that lands on one finds no data (MCP ``resolve_entity`` picked
# 782/0108 for "Mountain Education Charter High School" over the campus's
# 7820108/0108, and 783/0613 for "Brookhaven Innovation Academy"). Each key's
# 7-digit twin, parent code + school code (782/0108 -> 7820108/0108), stays.
# The build fails if a listed key is no longer in the scans or its twin is
# missing, so each entry is dropped as bronze changes (Shane: the first three
# 2026-10-27, the other 21 2026-10-28).
PARENT_CODED_SCHOOL_DUPLICATES: frozenset[tuple[str, str]] = frozenset(
    {
        ("782", "0108"),  # Mountain Education Charter High School
        ("782", "0110"),  # Odyssey Charter School
        ("782", "0119"),  # Graduation Achievement Center Charter High School
        ("782", "0120"),  # Georgia Cyber Academy
        ("782", "0121"),  # Utopian Academy For The Arts Charter School
        ("782", "0212"),  # Cherokee Charter Academy
        ("782", "0412"),  # Georgia Connections Academy
        ("782", "0512"),  # Ivy Preparatory Young Men's Leadership Academy
        ("782", "0612"),  # Ivy Preparatory Academy
        ("782", "0613"),  # Foothills Regional High School
        ("782", "0614"),  # International Charter School Of Atlanta
        ("782", "0615"),  # Scintilla Charter Academy
        ("782", "0616"),  # Georgia School For Innovation And The Classics
        ("782", "0617"),  # Dubois Integrity Academy
        ("783", "0103"),  # Statesboro STEAM Academy (CCAT)
        ("783", "0110"),  # Ivy Preparatory Academy At Gwinnett
        ("783", "0210"),  # Pataula Charter Academy
        ("783", "0310"),  # Fulton Leadership Academy
        ("783", "0410"),  # Atlanta Heights Charter School
        ("783", "0610"),  # Coweta Charter Academy
        ("783", "0611"),  # Cirrus Charter Academy
        ("783", "0612"),  # Southwest Georgia S.T.E.M. Charter Academy
        ("783", "0613"),  # BIA Charter School (Brookhaven Innovation Academy)
        ("783", "0614"),  # Liberty Tech Charter Academy
    }
)


def _primary_school_rows(raw: pl.DataFrame) -> pl.DataFrame:
    """Every (school, name, year) row of the Era 3+ GOSA + Georgia Insights
    Excel scan, sentinel rows dropped and keys formatted. Parent-coded charter
    rows after ``CHARTER_PARENT_SCHOOL_ROWS_LAST_YEAR`` are dropped."""
    rows = raw.select(_SCHOOL_ROW_COLUMNS).filter(
        pl.col("school_code").is_not_null()
        & pl.col("school_name").is_not_null()
        & ~pl.col("school_code").str.to_uppercase().is_in(SCHOOL_SENTINELS)
    )
    return _format_school_keys(rows).filter(
        ~pl.col("district_code").is_in(CHARTER_PARENT_CODES)
        | (pl.col("year") <= CHARTER_PARENT_SCHOOL_ROWS_LAST_YEAR)
    )


def _gi_csv_school_rows(fallback_raw: pl.DataFrame | None) -> pl.DataFrame | None:
    """Every (school, name, year) row of the Georgia Insights CSV scan.

    GI enrollment CSVs ship the school identifier as a compound
    ``"NNNN-School Name"`` string in either the school_code or school_name
    slot (varies by file); it is parsed into a clean (code, name) pair.
    Rows of any other shape (bare codes the primary scan already handles,
    stray sentinel rows) are ignored. None when nothing parses.
    """
    if fallback_raw is None or fallback_raw.height == 0:
        return None
    # Coalesce the compound string from whichever slot the file used.
    fb = fallback_raw.select(
        ["district_code", "school_code", "school_name", "year"]
    ).with_columns(
        pl.coalesce(pl.col("school_code"), pl.col("school_name")).alias("_compound")
    )
    fb = fb.filter(
        pl.col("_compound").is_not_null()
        & pl.col("_compound").str.contains(r"^\d+-")
        & pl.col("district_code").is_not_null()
    )
    if fb.height == 0:
        return None
    fb = fb.with_columns(
        pl.col("_compound").str.extract(r"^(\d+)-", 1).alias("_parsed_code"),
        pl.col("_compound")
        .str.extract(r"^\d+-(.*)$", 1)
        .str.strip_chars()
        .alias("_parsed_name"),
    ).filter(
        pl.col("_parsed_code").is_not_null()
        & pl.col("_parsed_name").is_not_null()
        & (pl.col("_parsed_name").str.len_chars() > 0)
        & ~pl.col("_parsed_code").str.to_uppercase().is_in(SCHOOL_SENTINELS)
    )
    if fb.height == 0:
        return None
    return _format_school_keys(
        fb.with_columns(
            pl.col("_parsed_code").alias("school_code"),
            pl.col("_parsed_name").alias("school_name"),
        ).select(_SCHOOL_ROW_COLUMNS)
    )


def _pre2011_school_rows(pre2011_raw: pl.DataFrame | None) -> pl.DataFrame | None:
    """Every (school, name, year) row of the pre-2011 GOSA scan, sentinel
    rows dropped and keys formatted. None when the scan found nothing."""
    if pre2011_raw is None or pre2011_raw.height == 0:
        return None
    rows = pre2011_raw.select(_SCHOOL_ROW_COLUMNS).filter(
        pl.col("school_code").is_not_null()
        & pl.col("school_name").is_not_null()
        & ~pl.col("school_code").str.to_uppercase().is_in(SCHOOL_SENTINELS)
    )
    return _format_school_keys(rows)


def _latest_school_names(rows: pl.DataFrame) -> pl.DataFrame:
    """One row per (school_code, district_code): the latest year's name.
    Name ascending breaks a same-year tie deterministically."""
    return (
        rows.sort(["year", "school_name"], descending=[True, False])
        .group_by(["school_code", "district_code"])
        .first()
        .drop("year")
    )


def school_name_observations(
    raw: pl.DataFrame,
    pre2011_raw: pl.DataFrame | None = None,
    fallback_raw: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """Every distinct (district_code, school_code, school_name, year) spelling
    the three school scans carry, keys formatted exactly as ``build_schools``
    formats them. The truncation repair reads a school's other spellings
    from here."""
    parts = [_primary_school_rows(raw)]
    for rows in (_gi_csv_school_rows(fallback_raw), _pre2011_school_rows(pre2011_raw)):
        if rows is not None:
            parts.append(rows)
    return (
        pl.concat(parts, how="diagonal")
        .select(["district_code", "school_code", "school_name", "year"])
        .unique()
    )


def build_schools(
    raw: pl.DataFrame,
    pre2011_raw: pl.DataFrame | None = None,
    fallback_raw: pl.DataFrame | None = None,
) -> pl.DataFrame:
    """Build the schools dimension table from raw scan data.

    Deduplicates by (school_code, district_code) composite key, keeping
    the latest year's name from Era 3+ bronze.

    Fallbacks are layered in priority order, each anti-joined on the
    composite key so an existing canonical name is never overwritten:

    1. ``raw`` (Era 3+ GOSA + Georgia Insights Excel) — canonical modern names.
    2. ``fallback_raw`` (Georgia Insights CSV) — fills in keys the primary
       scan didn't see (e.g., DOC school 0198 under district 890). GI CSVs
       carry the school identifier as a compound ``"NNNN-School Name"``
       string in either the school_code or school_name slot; both shapes
       are parsed into a clean ``(school_code, school_name)`` pair before
       merging.
    3. ``pre2011_raw`` (pre-2011 GOSA, ``SysSchoolID``) — fills in schools
       that closed before 2011 (used by older topics like ``act_scores``,
       ``sat_scores_*``, ``high_school_completers``).

    Args:
        raw: Raw scan data from scan_bronze_entities() (Era 3+, 2011+).
        pre2011_raw: Optional pre-2011 GOSA scan data from
            ``scan_pre2011_gosa_schools()``. Each row needs
            ``district_code``, ``school_code``, ``school_name``, ``year``.
        fallback_raw: Optional Georgia Insights CSV scan from
            ``scan_georgia_insights_csv_fallback()``. Compound
            ``"NNNN-Name"`` strings are parsed automatically.

    Returns:
        Schools dimension DataFrame.
    """
    # Keep the latest name per (school_code, district_code) composite key.
    # School codes are NOT globally unique — the same code (e.g., "0101") can
    # appear in many districts.
    schools = _latest_school_names(_primary_school_rows(raw))

    # Merge GI CSV fallback schools for keys not already present (anti-join).
    fb_rows = _gi_csv_school_rows(fallback_raw)
    if fb_rows is not None:
        # Latest year wins among GI CSV observations for a given key.
        fb = _latest_school_names(fb_rows)
        existing_keys = schools.select(["school_code", "district_code"])
        fb_only = fb.join(
            existing_keys,
            on=["school_code", "district_code"],
            how="anti",
        )
        if fb_only.height > 0:
            logger.info(
                f"Adding {fb_only.height:,} schools from GI CSV fallback "
                f"(keys not present in Era 3+ scan)"
            )
            schools = pl.concat([schools, fb_only], how="diagonal")

    # Merge pre-2011 schools as a fallback for keys not already present.
    pre_rows = _pre2011_school_rows(pre2011_raw)
    if pre_rows is not None:
        # Latest *pre-2011* observation wins per composite key.
        pre = _latest_school_names(pre_rows)
        # Anti-join against Era 3+ keys so we never overwrite an active
        # school's canonical name.
        existing_keys = schools.select(["school_code", "district_code"])
        pre_only = pre.join(
            existing_keys,
            on=["school_code", "district_code"],
            how="anti",
        )
        if pre_only.height > 0:
            logger.info(
                f"Adding {pre_only.height:,} pre-2011 schools as fallbacks "
                f"for keys not present in Era 3+ scan"
            )
            schools = pl.concat([schools, pre_only], how="diagonal")

    schools = _drop_parent_coded_duplicates(schools)

    # Post-merge cleanup: drop pollution rows that survived the per-source
    # filters above.
    #
    # 1. `X`-suffix school codes (e.g., `2052X`, `3060X`, `4752X`, `4050X`,
    #    `3055X`) appear in some bronze sources as placeholder rows but are
    #    never referenced by any fact table. They should not be exposed as
    #    real schools via the API.
    # 2. Sentinel `district_code` values like `DISTRICT_ALL` only ever pair
    #    with sentinel school rows. Drop them defensively.
    # 3. After the above, every surviving school_code must be exactly 4
    #    chars (per src/etl/education/CLAUDE.md ID rules).
    school_upper = pl.col("school_code").str.to_uppercase()
    sentinel_mask = school_upper.str.contains(SCHOOL_CODE_X_SUFFIX_RE.pattern) | pl.col(
        "district_code"
    ).str.to_uppercase().is_in(DISTRICT_SENTINELS)
    dropped = schools.filter(sentinel_mask)
    if dropped.height > 0:
        samples = dropped.head(5).to_dicts()
        logger.warning(
            f"Dropping {dropped.height} school rows with sentinel / "
            f"X-suffix codes. Samples: {samples}"
        )
        schools = schools.filter(~sentinel_mask)

    bad_len = schools.filter(pl.col("school_code").str.len_chars() != 4)
    if bad_len.height > 0:
        samples = bad_len.head(5).to_dicts()
        logger.warning(
            f"Dropping {bad_len.height} schools with school_code length != 4. "
            f"Samples: {samples}"
        )
        schools = schools.filter(pl.col("school_code").str.len_chars() == 4)

    # Apply title case with proper noun handling
    schools = schools.with_columns(
        title_case_name(pl.col("school_name")).alias("school_name")
    )
    schools = _apply_school_registry(schools)

    # Final column order and sort. Lead with the composite primary key in its
    # canonical order (district_code, school_code) so the on-disk parquet matches
    # the schools dimension contract's property/primaryKey order, then the
    # attribute. (The API joins by name, but ordering the parquet to the contract
    # keeps strict schema-conformance consumers happy.)
    schools = schools.select(
        [
            "district_code",
            "school_code",
            "school_name",
            "former_names",
        ]
    ).sort("district_code", "school_code")

    return schools


def _drop_parent_coded_duplicates(schools: pl.DataFrame) -> pl.DataFrame:
    """Drop ``PARENT_CODED_SCHOOL_DUPLICATES`` from the merged school scans.
    A listed key the scans no longer carry, or one whose 7-digit twin they
    lack, is an error: the list must say what the bronze holds."""
    keys = set(schools.select("district_code", "school_code").iter_rows())
    listed = sorted(PARENT_CODED_SCHOOL_DUPLICATES)
    missing = [k for k in listed if k not in keys]
    no_twin = [(d, s) for d, s in listed if (d + s, s) not in keys]
    if missing or no_twin:
        raise ValueError(
            f"PARENT_CODED_SCHOOL_DUPLICATES keys not in bronze {missing}; "
            f"keys without a 7-digit twin {no_twin}"
        )
    drop = pl.DataFrame(
        listed,
        schema={"district_code": pl.Utf8, "school_code": pl.Utf8},
        orient="row",
    )
    logger.info(
        f"Dropping {len(listed)} parent-coded school keys that duplicate "
        f"7-digit charter keys: {listed}"
    )
    return schools.join(drop, on=["district_code", "school_code"], how="anti")


def _former_name_expr(old: str, new: str) -> pl.Expr:
    """``former_names`` from a rename: the bronze name it replaced (``old``),
    so a name lookup still finds the school or district by it; NULL where the override
    only repairs the same name (a case change, or one spelling a prefix of
    the other: a cut "Arabia Mountain High School - Acade")."""
    o, n = pl.col(old), pl.col(new)
    same = (
        o.is_null()
        | n.is_null()
        | o.str.to_lowercase().str.starts_with(n.str.to_lowercase())
        | n.str.to_lowercase().str.starts_with(o.str.to_lowercase())
    )
    return pl.when(same).then(None).otherwise(o).alias("former_names")


# A school's earlier bronze names become ``former_names`` (Shane,
# 2026-10-29) unless they are the same name written another way. These
# expand the abbreviations GOSA's cut fields use ("Elem", "Ms", "Mtn") and
# drop filler words before two names' words are compared.
_FORMER_NAME_ABBREVIATIONS: dict[str, str] = {
    "elem": "elementary",
    "el": "elementary",
    "e": "elementary",
    "es": "elementary school",
    "ms": "middle school",
    "hs": "high school",
    "mid": "middle",
    "midd": "middle",
    "jr": "junior",
    "sr": "senior",
    "int": "intermediate",
    "intermed": "intermediate",
    "prim": "primary",
    "sch": "school",
    "schl": "school",
    "acad": "academy",
    "ctr": "center",
    "cntr": "center",
    "ctrl": "central",
    "co": "county",
    "cty": "county",
    "cnty": "county",
    "comp": "comprehensive",
    "alt": "alternative",
    "ed": "education",
    "educ": "education",
    "tech": "technology",
    "prep": "preparatory",
    "mt": "mount",
    "mtn": "mountain",
    "ft": "fort",
    "n": "north",
    "s": "south",
    "w": "west",
}
_FORMER_NAME_FILLER = frozenset(
    {"school", "the", "inc", "of", "and", "for", "county", "at", "academy"}
)
# GOSA's closure marker ("Z - Montgomery Academy", "Z_Alpha Academy") and
# its placeholder for an unnamed code ("Unknown School 6501 (611)").
_CLOSURE_MARKER_RE = re.compile(r"^z\s*[-_]\s*", re.IGNORECASE)
_PLACEHOLDER_NAME_RE = re.compile(r"^unknown school\b", re.IGNORECASE)
# The 2014-2015 Georgia Insights files' short-name field is cut at 15
# characters ("Stone Mtn Midd"): a label, never a former name.
_SHORT_NAME_WIDTH = 15
_SHORT_NAME_YEARS = (2014, 2015)
FORMER_NAMES_SEPARATOR = "; "


def _former_loose(name: str) -> str:
    """A name's letters and digits, case folded, closure marker removed."""
    text = _CLOSURE_MARKER_RE.sub("", name).casefold()
    return re.sub(r"[^a-z0-9]", "", text.replace("&", "and").replace("@", "at"))


def _former_words(name: str) -> list[str]:
    """A name's words, abbreviations expanded and filler words dropped."""
    text = _CLOSURE_MARKER_RE.sub("", name).casefold()
    text = text.replace("&", " and ").replace("@", " at ")
    words: list[str] = []
    for word in re.findall(r"[a-z0-9]+", text):
        words += _FORMER_NAME_ABBREVIATIONS.get(word, word).split()
    return [w for w in words if w not in _FORMER_NAME_FILLER]


def _in_order(short: list[str], long: list[str]) -> bool:
    """Whether every word of ``short`` appears in ``long``, in order."""
    rest = iter(long)
    return all(word in rest for word in short)


def same_school_name(a: str, b: str) -> bool:
    """Whether two spellings are one name written two ways: equal ignoring
    case and punctuation, one a cut (prefix) of the other, or, abbreviations
    expanded and filler dropped, one's words all in the other in order
    ("Bryan High" of "Bryan County High School")."""
    la, lb = _former_loose(a), _former_loose(b)
    if la.startswith(lb) or lb.startswith(la):
        return True
    wa, wb = _former_words(a), _former_words(b)
    return _in_order(wa, wb) or _in_order(wb, wa)


def add_school_former_names(
    schools: pl.DataFrame, observations: pl.DataFrame
) -> pl.DataFrame:
    """Fill ``former_names`` from each school's earlier bronze names.

    Every spelling the scans give a key (``observations``, title-cased like
    ``build_schools``) is a former name unless it is the current name written
    another way (``same_school_name``), a 2014-2015 Georgia Insights short
    name (15 characters or fewer, seen only in those years), a placeholder
    ("Unknown School ..."), or the current name of another open school in the
    same district ("Austell Elementary School" stays 633/0207's). A rename's
    replaced name (already in ``former_names``) comes first, then the rest,
    most recently seen first, each kept once; joined with
    ``FORMER_NAMES_SEPARATOR``."""
    seen = (
        observations.with_columns(title_case_name(pl.col("school_name")).alias("old"))
        .group_by("district_code", "school_code", "old")
        .agg(pl.col("year").min().alias("first"), pl.col("year").max().alias("last"))
        .sort("last", "old", descending=[True, False])
    )
    by_key: dict[tuple[str, str], list[dict]] = {}
    for row in seen.iter_rows(named=True):
        by_key.setdefault((row["district_code"], row["school_code"]), []).append(row)
    open_names: dict[tuple[str, str], set[str]] = {}
    for row in schools.filter(pl.col("active").fill_null(False)).iter_rows(named=True):
        key = (row["district_code"], _former_loose(row["school_name"] or ""))
        open_names.setdefault(key, set()).add(row["school_code"])

    out: list[str | None] = []
    for row in schools.iter_rows(named=True):
        current = row["school_name"] or ""
        names = [n for n in (row["former_names"],) if n]
        for obs in by_key.get((row["district_code"], row["school_code"]), []):
            old = obs["old"]
            short = len(old) <= _SHORT_NAME_WIDTH and (
                _SHORT_NAME_YEARS[0]
                <= obs["first"]
                <= obs["last"]
                <= _SHORT_NAME_YEARS[1]
            )
            taken = open_names.get(
                (row["district_code"], _former_loose(old)), set()
            ) - {row["school_code"]}
            if (
                short
                or taken
                or _PLACEHOLDER_NAME_RE.match(old)
                or same_school_name(old, current)
                or any(same_school_name(old, kept) for kept in names)
            ):
                continue
            names.append(old)
        out.append(FORMER_NAMES_SEPARATOR.join(names) or None)
    logger.info(
        f"School former names: {sum(n is not None for n in out)} schools carry "
        f"{sum(len(n.split(FORMER_NAMES_SEPARATOR)) for n in out if n)} names"
    )
    return schools.with_columns(pl.Series("former_names", out, dtype=pl.Utf8))


def _apply_school_registry(schools: pl.DataFrame) -> pl.DataFrame:
    """Add ``SCHOOLS_ADDED`` and rename ``SCHOOL_NAME_OVERRIDES`` (both from
    the GaDOE registry). An added key the bronze already carries, or a renamed
    key it does not, is an error: the tracked lists must say which it is."""
    keys = set(schools.select("district_code", "school_code").iter_rows())
    present = sorted(k for k in SCHOOLS_ADDED if k in keys)
    missing = sorted(k for k in SCHOOL_NAME_OVERRIDES if k not in keys)
    if present or missing:
        raise ValueError(
            f"SCHOOLS_ADDED keys already in bronze {present}; "
            f"SCHOOL_NAME_OVERRIDES keys not in bronze {missing}"
        )
    renamed = pl.DataFrame(
        [
            {"district_code": d, "school_code": c, "_name": n}
            for (d, c), n in SCHOOL_NAME_OVERRIDES.items()
        ]
    )
    schools = (
        schools.join(renamed, on=["district_code", "school_code"], how="left")
        .with_columns(_former_name_expr("school_name", "_name"))
        .with_columns(pl.coalesce("_name", "school_name").alias("school_name"))
        .drop("_name")
    )
    added = pl.DataFrame(
        [
            {"district_code": d, "school_code": c, "school_name": n}
            for (d, c), n in SCHOOLS_ADDED.items()
        ]
    )
    return pl.concat([schools, added], how="diagonal")


def _apply_district_renames(districts: pl.DataFrame) -> pl.DataFrame:
    """Rename ``DISTRICT_NAME_RENAMES`` codes (served as written). A renamed
    code the bronze does not carry, or a ``HARDCODED_DISTRICTS`` code, is an
    error: those rows keep their own names."""
    codes = set(districts["district_code"].to_list())
    missing = sorted(c for c in DISTRICT_NAME_RENAMES if c not in codes)
    hardcoded = sorted(c for c in DISTRICT_NAME_RENAMES if c in HARDCODED_DISTRICTS)
    if missing or hardcoded:
        raise ValueError(
            f"DISTRICT_NAME_RENAMES codes not in bronze {missing}; "
            f"codes in HARDCODED_DISTRICTS {hardcoded}"
        )
    renamed = pl.DataFrame(
        {
            "district_code": list(DISTRICT_NAME_RENAMES),
            "_name": list(DISTRICT_NAME_RENAMES.values()),
        }
    )
    return (
        districts.join(renamed, on="district_code", how="left", maintain_order="left")
        .with_columns(_former_name_expr("district_name", "_name"))
        .with_columns(pl.coalesce("_name", "district_name").alias("district_name"))
        .drop("_name")
    )


# A state or commission charter "district" code: 782 or 783 and four digits.
CHARTER_DISTRICT_CODE_RE = r"^78[23]\d{4}$"


def _strip_charter_container_prefixes(districts: pl.DataFrame) -> pl.DataFrame:
    """Serve every charter "district" by its bare name (Shane, 2026-11-12):
    a latest bronze spelling with a container prefix ("State Specialty
    Schools II- The Anchor School", ``CHARTER_CONTAINER_PREFIX_RE``) loses
    it ("The Anchor School"), as most charter district names already have.
    The prefixed name is kept in ``former_names`` so a lookup by it still
    finds the district. Only 782/783 codes are touched (the 799 state
    schools keep "State Schools- "), never ``HARDCODED_DISTRICTS`` or
    ``DISTRICT_NAME_RENAMES`` rows, and never a name whose remainder is
    empty or still holds a "- " segment (a container label such as "...
    For Boys- All Schools", not a school name). Runs after
    ``_apply_district_renames``, which adds ``former_names``."""
    protected = [*HARDCODED_DISTRICTS, *DISTRICT_NAME_RENAMES]
    bare = (
        pl.col("district_name")
        .str.replace(CHARTER_CONTAINER_PREFIX_RE, "")
        .str.strip_chars()
    )
    strip = (
        pl.col("district_code").str.contains(CHARTER_DISTRICT_CODE_RE)
        & ~pl.col("district_code").is_in(protected)
        & (bare != pl.col("district_name").str.strip_chars())
        & (bare.str.len_chars() > 0)
        & ~bare.str.contains("- ", literal=True)
    ).fill_null(False)
    stripped = int(districts.select(strip.sum()).item())
    logger.info(f"Charter district names: {stripped} container prefixes removed")
    return districts.with_columns(
        pl.when(strip)
        .then(pl.coalesce("former_names", "district_name"))
        .otherwise(pl.col("former_names"))
        .alias("former_names"),
        pl.when(strip)
        .then(bare)
        .otherwise(pl.col("district_name"))
        .alias("district_name"),
    )


def _apply_district_additions(districts: pl.DataFrame) -> pl.DataFrame:
    """Add ``DISTRICTS_ADDED`` codes (served as written). An added code the
    bronze already carries is an error: move the entry out once bronze has
    caught up."""
    codes = set(districts["district_code"].to_list())
    present = sorted(c for c in DISTRICTS_ADDED if c in codes)
    if present:
        raise ValueError(f"DISTRICTS_ADDED codes already in bronze {present}")
    if not DISTRICTS_ADDED:
        return districts.sort("district_code")
    added = add_census_district_code(
        pl.DataFrame(
            {
                "district_code": list(DISTRICTS_ADDED),
                "district_name": list(DISTRICTS_ADDED.values()),
            }
        ),
        district_name_col="district_name",
        output_col="district_census_id",
        district_code_col="district_code",
    ).with_columns(
        pl.col("district_code")
        .map_elements(_classify_district_type, return_dtype=pl.Utf8)
        .alias("district_type")
    )
    added = added.with_columns(pl.lit(None, dtype=pl.Utf8).alias("former_names"))
    return pl.concat([districts, added.select(districts.columns)]).sort("district_code")


_WHITESPACE_RE = re.compile(r"\s+")
_WORD_RE = re.compile(r"[a-z0-9]+")


def _name_key(name: str) -> str:
    """A name's comparison form: whitespace collapsed, case folded."""
    return _WHITESPACE_RE.sub(" ", name).strip().casefold()


def _loose_form(name: str) -> tuple[str, frozenset[int]]:
    """A name with punctuation ignored: its letters and digits, case folded
    and run together, and the positions in that string where the name breaks
    between words. Any mark breaks ("Usher/Collier", "S.T.E.M.", "Children's"
    each break at every mark); "@" reads as "at" and "&" as "and".
    ``_loose_cut`` compares two spellings this way."""
    text = name.casefold().replace("@", " at ").replace("&", " and ")
    chars: list[str] = []
    breaks: set[int] = set()
    for ch in text:
        if ch.isalnum():
            chars.append(ch)
        elif chars:
            breaks.add(len(chars))
    return "".join(chars), frozenset(b for b in breaks if b < len(chars))


def _loose_cut(name: str, longer: str, widths: tuple[int, ...]) -> str | None:
    """How ``name`` is a cut of ``longer`` once punctuation is ignored, or None.

    ``longer`` must extend ``name``'s letters and digits and break wherever
    ``name`` breaks (it may add marks and breaks, "Stem" of "S.T.E.M.", but
    never join two of ``name``'s words: "Lake Side" is no cut of "Lakeside
    Elementary"). The cut is ``"mid_word_ignoring_punctuation"`` when
    ``name`` ends in a letter or digit that ``longer``'s word continues, and
    ``"width_ignoring_punctuation"`` when it falls between words and
    ``name`` is (or, cut on a space, is one under) a GOSA field width."""
    n, n_breaks = _loose_form(name)
    f, f_breaks = _loose_form(longer)
    if not n or len(f) <= len(n) or not f.startswith(n) or not n_breaks <= f_breaks:
        return None
    key = _name_key(name)
    if key[-1].isalnum() and len(n) not in f_breaks:
        return "mid_word_ignoring_punctuation"
    if len(n) in f_breaks and any(len(key) in (w - 1, w) for w in widths):
        return "width_ignoring_punctuation"
    return None


def _truncation_cut(
    name: str,
    longer: str,
    same_year: bool = False,
    widths: tuple[int, ...] = GOSA_SCHOOL_NAME_WIDTHS,
) -> str | None:
    """How ``name`` is a cut of ``longer``, or None if it is not one.

    ``longer`` must extend ``name`` (case-insensitive, whitespace-normalized
    prefix) by at least one letter or digit, so a flagged spelling such as
    ``"ANNIE BELLE CLARK ELEMENTARY SCHOOL *"`` never counts. The cut is
    ``"mid_word"`` when it falls inside a word ("... High Schoo"), ``"width"``
    when ``name`` is ``longer`` cut at a GOSA field width (``widths``; schools
    35 or 75 characters; a cut on a space is stripped, hence one character
    shorter). A cut at the
    15-character short-name width counts only when ``same_year`` (``longer``
    was published for the year ``name`` was taken from): many real names are
    that short ("Dutchtown High", GOSA's spelling since 2011). A shorter name
    ending on a word boundary anywhere else is a name of its own, not a cut.
    When ``longer`` is no literal extension of ``name``, the same test runs
    with punctuation ignored (``_loose_cut``; mid-word and field-width cuts
    only).
    """
    n, f = _name_key(name), _name_key(longer)
    if not n or len(f) <= len(n):
        return None
    if not f.startswith(n):
        return _loose_cut(name, longer, widths)
    if not any(ch.isalnum() for ch in f[len(n) :]):
        return None
    if n[-1].isalnum() and f[len(n)].isalnum():
        return "mid_word"
    if any(f[:w].rstrip() == n for w in widths):
        return "width"
    if same_year and f[:SHORT_SCHOOL_NAME_WIDTH].rstrip() == n:
        return "width"
    return None


def _at_field_width(
    name: str, source: str, widths: tuple[int, ...] = GOSA_SCHOOL_NAME_WIDTHS
) -> bool:
    """True when a spelling fills its source's name field (GOSA: exactly 35
    or 75 characters; NCES: 58 or more, its 59-character field or a cut on a
    space), so it may itself be truncated."""
    length = len(_name_key(name))
    if source == "nces":
        return length >= NCES_SCHOOL_NAME_WIDTH - 1
    return length in widths


def _cut_prone_length(
    length: int, widths: tuple[int, ...] = GOSA_SCHOOL_NAME_WIDTHS
) -> bool:
    """A length a fixed-width field can cut a name to: up to the short-name
    width, or at (or one under) a GOSA field width."""
    return length <= SHORT_SCHOOL_NAME_WIDTH or any(
        length in (w - 1, w) for w in widths
    )


def _words(name: str) -> list[str]:
    return _WORD_RE.findall(name.casefold())


# Words that make an extension no completion of a school's name: a legal-
# entity suffix ("Ivy Preparatory Academy At Gwinnett, Inc.") or a bare
# "Etc" ("Department Of Juvenile Justice Bibb ETC").
NON_NAME_SUFFIX_WORDS = frozenset(
    {"inc", "incorporated", "llc", "llp", "lp", "ltd", "corp", "corporation", "etc"}
)


def _adds_only_suffix(name: str, longer: str) -> bool:
    """True when ``longer`` extends ``name`` only by legal-entity suffix
    words or "Etc" (``NON_NAME_SUFFIX_WORDS``). A word ``name`` cuts mid-word
    counts as added, so "Academy, In" -> "Academy, Inc." is suffix-only too.
    An extension seen only with punctuation ignored (``_loose_cut``) is read
    the same way, on the ``_loose_form`` of both."""
    n, f = _name_key(name), _name_key(longer)
    if f.startswith(n):
        kept = _words(n)
        if kept and n[-1].isalnum() and f[len(n) : len(n) + 1].isalnum():
            kept = kept[:-1]  # the cut word is completed by ``longer``
        added = _words(f)[len(kept) :]
    else:
        n_chars, _ = _loose_form(name)
        f_chars, f_breaks = _loose_form(longer)
        if not f_chars.startswith(n_chars):
            return False
        # ``longer``'s words that end past the cut (the cut word among them).
        bounds = [0, *sorted(f_breaks), len(f_chars)]
        added = [f_chars[a:b] for a, b in zip(bounds, bounds[1:]) if b > len(n_chars)]
    return bool(added) and all(w in NON_NAME_SUFFIX_WORDS for w in added)


def repair_truncated_names(
    frame: pl.DataFrame,
    observations: pl.DataFrame,
    ccd_names: pl.DataFrame | None = None,
    *,
    key_cols: tuple[str, ...],
    name_col: str,
    ccd_name_col: str | None = None,
    protected: frozenset[tuple[str, ...]] = frozenset(),
    widths: tuple[int, ...] = GOSA_SCHOOL_NAME_WIDTHS,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Restore entity names the source cut at a fixed width.

    Shared by the schools dimension (``repair_truncated_school_names``) and
    the districts dimension (``repair_truncated_district_names``): GOSA cuts
    both name fields the same way. ``frame`` has one row per ``key_cols``
    with the name in ``name_col``; ``observations`` every bronze spelling
    (``key_cols``, ``name_col``, ``year``); ``ccd_names`` (optional) the NCES
    CCD name in ``ccd_name_col``. ``protected`` keys (tracked registry rows)
    are never touched. ``widths`` are the GOSA name field's widths.

    A name is replaced only by a longer spelling of the same key that it is
    a case-insensitive prefix of (whitespace normalized, or with punctuation
    ignored: "Childrens Home And" of "Children's Home and Family Ministries"),
    and only when the cut shows: it falls mid-word, or at a GOSA field width
    (``_truncation_cut``). A spelling that only adds a legal-entity suffix
    or "Etc" (``_adds_only_suffix``) is refused. A candidate is a full form
    only when it is no cut of another candidate, does not fill its own
    source's name field, and ends in a whole word. GOSA's spelling wins over
    NCES's; among GOSA spellings, the latest year's (then the shortest, then
    alphabetical). The winner is title cased like every other name
    (``title_case_name``).

    Returns the repaired frame (same rows, same order, only ``name_col``
    changed) and an audit frame: one ``repaired`` row per change, plus a
    ``left_alone`` row for each name that looks cut but has no trustworthy
    full form: a longer spelling showed the cut but none is a full form, or
    the name fills a field (a GOSA width, or 15 or fewer characters) and its
    last word is a fragment, a word that ends no name a field could not
    have cut.
    """
    keys = list(key_cols)
    n_keys = len(keys)
    spellings: dict[tuple[str, ...], dict[str, tuple[str, int, str]]] = {}
    years: dict[tuple[str, ...], set[int]] = {}
    # Every raw spelling, not only the one kept per comparison form: when the
    # latest year's spelling of a name is all caps ("HABERSHAM COUNTY"), its
    # mixed-case spellings must still add their words to the vocabulary.
    raw_spellings: set[tuple[str, str]] = set()

    def add(key: tuple[str, ...], name: str, year: int, source: str) -> None:
        name = _WHITESPACE_RE.sub(" ", name).strip()
        if not name:
            return
        raw_spellings.add((name, source))
        k = _name_key(name)
        if source == "gosa":
            years.setdefault((*key, k), set()).add(year)
        best = spellings.setdefault(key, {}).get(k)
        # One entry per comparison form: GOSA before NCES, latest year,
        # then the alphabetically first raw spelling.
        rank = (source != "gosa", -year, name)
        if best is None or rank < (best[2] != "gosa", -best[1], best[0]):
            spellings[key][k] = (name, year, source)

    for *key, n, y in observations.select(*keys, name_col, "year").iter_rows():
        if n is not None and all(v is not None for v in key):
            add(tuple(key), n, int(y) if y is not None else 0, "gosa")
    if ccd_names is not None and ccd_name_col is not None:
        for *key, n in ccd_names.select(*keys, ccd_name_col).iter_rows():
            if n is not None:
                add(tuple(key), n, 0, "nces")

    # Whole words: every word of an NCES name or of a bronze spelling whose
    # length no field cuts to, and the non-final words of a spelling at a
    # GOSA width. All-caps bronze spellings (the Georgia Insights files that
    # abbreviate: "CHARTER HIGH SCH") and short names (abbreviated throughout:
    # "Coastal Aca Psy") add none. A trailing " *" flag is not part of a
    # spelling's length. A name ending in anything else ends in a fragment.
    vocabulary: set[str] = set()
    for raw, source in raw_spellings:
        words = _words(raw)
        length = len(_name_key(raw).rstrip(" *"))
        if source == "nces":
            vocabulary.update(words)
        elif raw.isupper() or length <= SHORT_SCHOOL_NAME_WIDTH:
            continue
        elif not _cut_prone_length(length, widths):
            vocabulary.update(words)
        else:
            vocabulary.update(words[:-1])

    def ends_whole(name: str) -> bool:
        words = _words(name)
        return bool(words) and words[-1] in vocabulary

    audit: list[dict[str, str | None]] = []
    for *key_values, name in frame.select(*keys, name_col).iter_rows():
        key = tuple(key_values)
        if name is None or key in protected:
            continue
        forms = spellings.get(key, {})
        latest = max(years.get((*key, _name_key(name)), set()), default=None)
        cands = {
            k: (raw, year, source, cut)
            for k, (raw, year, source) in forms.items()
            if (
                cut := _truncation_cut(
                    name, raw, latest in years.get((*key, k), set()), widths
                )
            )
            is not None
        }
        # An extension that only adds a legal-entity suffix or "Etc" completes
        # nothing. A full form is no cut of another candidate, does not fill
        # its own source's name field, and ends in a whole word.
        real = {k: v for k, v in cands.items() if not _adds_only_suffix(name, v[0])}
        full = {
            k: v
            for k, v in real.items()
            if not any(
                _truncation_cut(v[0], o[0], widths=widths) for o in real.values()
            )
            and not _at_field_width(v[0], v[2], widths)
            and ends_whole(v[0])
        }
        row = dict(zip(keys, key)) | {name_col: name}
        if full:
            raw, _, source, cut = min(
                full.values(),
                key=lambda v: (v[2] != "gosa", -v[1], len(v[0]), v[0]),
            )
            audit.append(
                row
                | {
                    "status": "repaired",
                    "evidence": cut,
                    "repaired_from": source,
                    "full_name": raw,
                    "note": None,
                }
            )
            continue
        # Left alone but listed: a longer spelling showed the cut but none
        # is a full form, or the name fills a field (a GOSA width, or the
        # short-name field) and ends in a word fragment.
        length = len(_name_key(name))
        at_width = length in widths
        short = length <= SHORT_SCHOOL_NAME_WIDTH
        if cands or ((at_width or short) and not ends_whole(name)):
            longest = max((v[0] for v in cands.values()), key=len, default=None)
            note = f"longest spelling: {longest}" if longest else None
            if cands and not real:
                why = "longer spelling only adds a legal-entity suffix or Etc"
            elif cands:
                why = "no longer spelling is a full form"
            elif at_width:
                why = f"{length} characters, ends in a word fragment"
            else:
                why = "short name, ends in a word fragment"
            audit.append(
                row
                | {
                    "status": "left_alone",
                    "evidence": why,
                    "repaired_from": None,
                    "full_name": None,
                    "note": note,
                }
            )

    audit_columns = [
        "status",
        *keys,
        name_col,
        "repaired_name",
        "evidence",
        "repaired_from",
        "note",
    ]
    if not audit:
        empty = pl.DataFrame(schema={c: pl.Utf8 for c in audit_columns})
        return frame, empty
    audit_df = pl.DataFrame(audit, schema_overrides={c: pl.Utf8 for c in audit[0]})
    audit_df = (
        audit_df.with_columns(
            pl.when(pl.col("status") == "repaired")
            .then(title_case_name(pl.col("full_name")))
            .alias("repaired_name")
        )
        .select(audit_columns)
        .sort("status", *keys, descending=[True] + [False] * n_keys)
    )
    repaired = audit_df.filter(pl.col("status") == "repaired").select(
        *keys, pl.col("repaired_name").alias("_repaired")
    )
    out = (
        frame.join(repaired, on=keys, how="left", maintain_order="left")
        .with_columns(pl.coalesce("_repaired", name_col).alias(name_col))
        .drop("_repaired")
    )
    return out, audit_df


def repair_truncated_school_names(
    schools: pl.DataFrame,
    observations: pl.DataFrame,
    ccd_names: pl.DataFrame | None = None,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Restore school names the source cut at a fixed width
    (``repair_truncated_names``). Candidates are every other spelling the
    bronze scans carry for the ``(district_code, school_code)``
    (``observations``, from ``school_name_observations``) and the NCES CCD
    directory name of the school (``ccd_names``, keyed by the same
    ``seasch`` match that sets ``nces_school_id``; NCES cuts its names at 59
    characters). The GaDOE registry rows (``SCHOOL_NAME_OVERRIDES``,
    ``SCHOOLS_ADDED``) are never touched."""
    return repair_truncated_names(
        schools,
        observations,
        ccd_names,
        key_cols=("district_code", "school_code"),
        name_col="school_name",
        ccd_name_col="ccd_school_name",
        protected=frozenset(SCHOOL_NAME_OVERRIDES) | frozenset(SCHOOLS_ADDED),
    )


def repair_truncated_district_names(
    districts: pl.DataFrame,
    observations: pl.DataFrame,
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Restore district names the source cut at a fixed width
    (``repair_truncated_names``): GOSA's district-name fields
    (``GOSA_DISTRICT_NAME_WIDTHS``) cut the charter "districts" (single
    schools) as they cut schools ("International Charter School Of Atl").
    Candidates are every other spelling the bronze scans carry for the
    ``district_code`` (``observations``, from ``district_name_observations``).
    The NCES LEA names are no candidate: each carries the container prefix
    ("State Specialty Schools I- ...") that the cut names lack, and is cut at
    60 characters itself. GOSA's own spellings sometimes carry that prefix
    too ("State Specialty Schools II- Movement School South Fulton
    Elementary") while a later year's cut spelling lacks it ("Movement School
    South Fulton Elemen"), so each prefixed spelling is also a candidate with
    its prefix removed (``CHARTER_CONTAINER_PREFIX_RE``). A spelling that
    still has a "- " segment after the prefix ("Genesis Innovation Academy
    For Boys- All Schools", "... For Boys- Genesis Innovation Academy For
    Boys") is a container label, not a full form, and is no candidate.
    ``HARDCODED_DISTRICTS`` and ``DISTRICT_NAME_RENAMES`` rows are never
    touched."""
    rows = []
    for code, name, year in observations.select(
        "district_code", "district_name", "year"
    ).iter_rows():
        if name is None:
            continue
        rest = re.sub(CHARTER_CONTAINER_PREFIX_RE, "", name).strip()
        if rest == name.strip() or not rest or "- " in rest:
            continue
        rows.append((code, rest, year))
    stripped = pl.DataFrame(
        rows,
        schema=observations.select("district_code", "district_name", "year").schema,
        orient="row",
    ).join(observations, on=["district_code", "district_name", "year"], how="anti")
    return repair_truncated_names(
        districts,
        pl.concat([observations, stripped]),
        key_cols=("district_code",),
        name_col="district_name",
        protected=frozenset(
            (code,) for code in (*HARDCODED_DISTRICTS, *DISTRICT_NAME_RENAMES)
        ),
        widths=GOSA_DISTRICT_NAME_WIDTHS,
    )


class DimensionBuildError(RuntimeError):
    """Raised when a freshly built dimension fails its health assertions."""


# --------------------------------------------------------------------------- #
# CCD directory loading + enrichment
# --------------------------------------------------------------------------- #


def _require_ccd_bronze(path: Path) -> Path:
    """Hard-fail when a CCD bronze file is absent (the contracts declare the
    directory columns, so building without them would emit non-conformant
    dims). Re-run ``uv run python -m src.etl.education.nces.download``."""
    if not path.exists():
        raise DimensionBuildError(
            f"CCD directory bronze missing: {path}. Run "
            "`uv run python -m src.etl.education.nces.download` first."
        )
    return path


def _read_nces_csv(name: str) -> pl.DataFrame:
    """Read one NCES bronze CSV with every column as a string (verbatim)."""
    return pl.read_csv(
        _require_ccd_bronze(NCES_BRONZE_DIR / name), infer_schema_length=0
    )


def _assert_known_codes(
    df: pl.DataFrame, col: str, known: set[str] | dict, what: str
) -> None:
    """Fail when a CCD code column carries a value the code maps don't cover
    (a new NCES code must be mapped deliberately, never silently NULLed)."""
    unknown = sorted(set(df[col].drop_nulls().unique().to_list()) - set(known))
    if unknown:
        raise DimensionBuildError(f"{what}: unmapped {col} value(s) {unknown}")


def _street_address() -> pl.Expr:
    """The CCD location street, its three lines joined by single spaces.

    NCES cuts LSTREET1 at a fixed width and carries the rest in LSTREET2
    (occasionally mid-word, e.g. "Summit Bui" + "lding 2"), so the lines are
    joined as published rather than guessed back together.
    """
    joined = pl.concat_str(
        ["LSTREET1", "LSTREET2", "LSTREET3"], separator=" ", ignore_nulls=True
    )
    return pl.when(joined == "").then(None).otherwise(joined).alias("street_address")


def _unique_or_fail(df: pl.DataFrame, cols: list[str], what: str) -> None:
    dupes = df.filter(pl.struct(cols).is_duplicated())
    if dupes.height > 0:
        raise DimensionBuildError(
            f"{what}: {dupes.height} duplicate {cols} rows: "
            f"{dupes.select(cols).head(5).to_dicts()}"
        )


def load_ccd_school_directory() -> pl.DataFrame:
    """Load + key the NCES CCD school directory bronze (``CCD_YEAR``).

    Returns one row per (district_code, school_code) with the derived enum
    columns (school_level, locale, grade_low/high, charter, ccd_open) and the
    directory fields. Coordinates, county and locale come from the EDGE
    public school geocodes (``EDGE_YEAR``), joined on NCESSCH; a school the
    EDGE year does not list keeps them NULL (logged). The GOSA composite key
    is parsed from ``ST_SCHID`` (``"GA-<district>-<school>"`` — holds for
    3-digit standard and 7-digit charter districts alike).
    """
    raw = _read_nces_csv(nces_download.school_directory_file(CCD_YEAR))
    _assert_known_codes(raw, "LEVEL", CCD_SCHOOL_LEVEL_MAP, "CCD schools")
    _assert_known_codes(raw, "GSLO", CCD_GRADE_MAP, "CCD schools")
    _assert_known_codes(raw, "GSHI", CCD_GRADE_MAP, "CCD schools")
    _assert_known_codes(raw, "UPDATED_STATUS", CCD_STATUS_CODES, "CCD schools")

    bad_key = raw.filter(~pl.col("ST_SCHID").str.contains(r"^GA-\d+-\d{4}$"))
    if bad_key.height > 0:
        raise DimensionBuildError(
            f"CCD schools: {bad_key.height} ST_SCHID values not in "
            f"'GA-<district>-<school>' shape: {bad_key['ST_SCHID'].head(5).to_list()}"
        )

    geocodes = _edge_school_geocodes(EDGE_YEAR)

    key = pl.col("ST_SCHID").str.strip_prefix("GA-").str.split("-")
    out = (
        raw.select(
            key.list.get(0).str.zfill(3).alias("district_code"),
            key.list.get(1).str.zfill(4).alias("school_code"),
            pl.col("NCESSCH").alias("nces_school_id"),
            # Not a dim column: the truncated-name repair's NCES candidate.
            pl.col("SCH_NAME").alias("ccd_school_name"),
            pl.col("LEVEL").alias("_ccd_level"),
            pl.col("GSHI").alias("_ccd_ghi"),
            pl.col("GSLO")
            .replace_strict(CCD_GRADE_MAP, return_dtype=pl.Utf8)
            .alias("grade_low"),
            pl.col("GSHI")
            .replace_strict(CCD_GRADE_MAP, return_dtype=pl.Utf8)
            .alias("grade_high"),
            pl.col("CHARTER_TEXT")
            .replace_strict(CCD_CHARTER_MAP, default=None, return_dtype=pl.Boolean)
            .alias("charter"),
            pl.col("UPDATED_STATUS").is_in(sorted(CCD_OPEN_STATUS)).alias("ccd_open"),
            _street_address(),
            pl.col("LCITY").alias("city"),
            pl.col("LZIP").alias("zip"),
            pl.col("PHONE").alias("phone"),
            pl.col("WEBSITE").str.strip_chars().alias("website"),
        )
        .with_columns(
            pl.when(pl.col("website").str.len_chars() > 0)
            .then(pl.col("website"))
            .alias("website"),
            # CCD level -> enum, then the k12 override: any school whose span
            # covers at least grade 3 down (incl. pk/k) through grade 11 up
            # is k12 regardless of the CCD's plurality-based level.
            pl.when(
                pl.col("grade_low").is_in(["pk", "k", "01", "02", "03"])
                & pl.col("_ccd_ghi").is_in(["11", "12", "13"])
            )
            .then(pl.lit("k12"))
            .otherwise(
                pl.col("_ccd_level").replace_strict(
                    CCD_SCHOOL_LEVEL_MAP, return_dtype=pl.Utf8
                )
            )
            .alias("school_level"),
        )
        .join(geocodes, on="nces_school_id", how="left")
        .with_columns(
            pl.col("_edge_locale")
            .replace_strict(CCD_LOCALE_MAP, default=None, return_dtype=pl.Utf8)
            .alias("locale"),
        )
    )

    _unique_or_fail(out, ["district_code", "school_code"], "CCD schools")
    no_geocode = out.filter(pl.col("_in_edge").is_null())
    if no_geocode.height > 0:
        logger.warning(
            f"CCD schools: {no_geocode.height} not in the EDGE {EDGE_YEAR} "
            "geocodes (NULL coordinates, county and locale): "
            + "; ".join(
                f"{r['district_code']}-{r['school_code']} {r['ccd_school_name']}"
                for r in no_geocode.iter_rows(named=True)
            )
        )
    logger.info(
        f"CCD school directory {CCD_YEAR}: {out.height} rows loaded "
        f"({out.height - no_geocode.height} geocoded from EDGE {EDGE_YEAR})"
    )
    return out.select(pl.exclude("^_.*$"))


def load_ccd_lea_directory() -> pl.DataFrame:
    """Load + key the NCES CCD LEA directory bronze (``CCD_YEAR``).

    The GOSA district code is parsed from ``ST_LEAID`` (``"GA-<code>"`` —
    exact for ALL Georgia LEAs incl. RESAs and 7-digit charters). NOTE:
    ``LEAID == "13" + district_census_id`` was considered and rejected — for
    charters the census id is a host-county mapping, not the district's own
    federal id (55 mismatches). Office coordinates and county come from the
    EDGE public LEA geocodes (``EDGE_YEAR``), joined on LEAID; an LEA the EDGE
    year does not list keeps them NULL (logged). ``ccd_open`` is the LEA's
    operational status, decoded like a school's.
    """
    raw = _read_nces_csv(nces_download.lea_directory_file(CCD_YEAR))
    _assert_known_codes(raw, "UPDATED_STATUS", CCD_STATUS_CODES, "CCD LEAs")

    bad_key = raw.filter(~pl.col("ST_LEAID").str.contains(r"^GA-\d+$"))
    if bad_key.height > 0:
        raise DimensionBuildError(
            f"CCD LEAs: {bad_key.height} ST_LEAID values not 'GA-<code>': "
            f"{bad_key['ST_LEAID'].head(5).to_list()}"
        )

    geocodes = _edge_lea_geocodes(EDGE_YEAR)

    out = raw.select(
        pl.col("ST_LEAID").str.strip_prefix("GA-").str.zfill(3).alias("district_code"),
        pl.col("LEAID"),
        pl.col("LEA_NAME"),
        _street_address(),
        pl.col("LCITY").alias("city"),
        pl.col("LZIP").alias("zip"),
        pl.col("UPDATED_STATUS").is_in(sorted(CCD_OPEN_STATUS)).alias("ccd_open"),
    ).join(geocodes, on="LEAID", how="left")

    _unique_or_fail(out, ["district_code"], "CCD LEAs")
    no_geocode = out.filter(pl.col("_in_edge").is_null())
    if no_geocode.height > 0:
        logger.warning(
            f"CCD LEAs: {no_geocode.height} not in the EDGE {EDGE_YEAR} "
            "geocodes (NULL coordinates and county): "
            + "; ".join(
                f"{r['district_code']} {r['LEA_NAME']}"
                for r in no_geocode.iter_rows(named=True)
            )
        )
    logger.info(f"CCD LEA directory {CCD_YEAR}: {out.height} rows loaded")
    return out.select(
        "district_code",
        "_lea_county",
        "street_address",
        "city",
        "zip",
        "latitude",
        "longitude",
        "ccd_open",
    )


# --------------------------------------------------------------------------- #
# NCES directory history: last-known attributes.
#
# Every earlier NCES school year (``nces_download.HISTORY_YEARS``, SY 2003-04
# on, the first year with school rows in education gold) is read only as a
# lookup. A dim row takes all its directory attributes from one NCES year: the
# snapshot when it lists the entity as operating; else the latest year that
# lists it as operating (open status) — for a school, preferring a year whose
# record has a school level, since a school's last operating year often
# reports no grades — else the latest year that lists it at all.
# ``directory_year`` (the repo's year convention: the school year's ending
# calendar year) records which year. ``active`` is the snapshot's alone and
# never changes here.
#
# Rows are matched on each year's state IDs: the universe files (SY 2003-04 to
# 2013-14) carry STID (the GOSA district code) and SEASCH (the 4-digit school
# code); the directory files carry ST_LEAID / ST_SCHID, bare in 2014-15
# (school code only), "<district>-<school>" in 2015-16 and "GA-<district>-
# <school>" since 2016-17. A historical NCES row with no GOSA match is ignored;
# the match rate of each year is written to ``NCES_MATCHES_PATH``.
# --------------------------------------------------------------------------- #

NCES_MATCHES_PATH = Path("src/etl/education/nces_directory_matches.csv")

# The numeric LEVEL codes the files used through SY 2016-17 (1 Primary,
# 2 Middle, 3 High, 4 Other, N not applicable, M missing) beside the text the
# later files use, matched case-insensitively ("Not Reported" in 2017-18).
CCD_HISTORY_LEVEL_MAP = {k.lower(): v for k, v in CCD_SCHOOL_LEVEL_MAP.items()} | {
    "1": "elementary",
    "2": "middle",
    "3": "high",
    "4": "other",
    "n": None,
    "m": None,
}
# GSLO/GSHI "00" (SY 2003-04 and 2004-05): the school reported no students.
CCD_HISTORY_GRADE_MAP = CCD_GRADE_MAP | {"00": None}
# Universe CHARTR: 1 Yes, 2 No, N not applicable; M (missing) -> NULL.
CCD_CHARTR_MAP = {"1": True, "2": False, "N": False}
# Missing / not-applicable markers in the universe files' text fields.
CCD_MISSING = ["", "M", "N", "-1", "-2"]
# The first school year with an urban-centric locale (ULOCAL). Earlier files
# carry only the metro-centric LOCALE (1-8), which does not map onto
# city/suburb/town/rural, so those years leave locale NULL.
FIRST_ULOCAL_YEAR = 2007
# Words the universe files write in capitals that the later mixed-case files
# never spell, kept in capitals by ``_recase`` (a box number, a numeral), as
# is any two-letter word with no vowel (initials "JC", rural route "RR").
KEEP_UPPER = {"PO", "MLK", "II", "III", "IV"}
_ORDINAL_RE = re.compile(r"(\d+)(ST|ND|RD|TH)")
_INITIALS_RE = re.compile(r"[B-DF-HJ-NP-TV-XZ]{2}")

# The directory attributes taken together from one NCES year.
SCHOOL_DIRECTORY_COLUMNS = [
    "nces_school_id",
    "school_level",
    "grade_low",
    "grade_high",
    "county_fips",
    "street_address",
    "city",
    "zip",
    "phone",
    "website",
    "latitude",
    "longitude",
    "locale",
    "charter",
]
DISTRICT_DIRECTORY_COLUMNS = [
    "_lea_county",
    "street_address",
    "city",
    "zip",
    "latitude",
    "longitude",
]


def _repo_year(nces_year: str) -> int:
    """NCES file-name year -> repo year (``"0304"`` -> 2004)."""
    return 2000 + int(nces_year[2:])


def _col(df: pl.DataFrame, *bases: str) -> str | None:
    """The first column named one of ``bases``, bare or with a 2-digit year
    suffix (``STID07``)."""
    for base in bases:
        for c in df.columns:
            if re.fullmatch(rf"{base}(\d\d)?", c):
                return c
    return None


def _clean_text(df: pl.DataFrame, *bases: str) -> pl.Expr:
    """A text column with the missing markers NULLed (NULL if absent)."""
    c = _col(df, *bases)
    if c is None:
        return pl.lit(None, dtype=pl.Utf8)
    v = pl.col(c).str.strip_chars()
    return pl.when(v.is_in(CCD_MISSING)).then(None).otherwise(v)


@lru_cache(maxsize=1)
def _nces_casing() -> dict[str, str]:
    """``{WORD: spelling}``: each word of the mixed-case NCES files' street
    addresses and cities (the directory files, SY 2014-15 on, and the
    snapshot) mapped from capitals to its most common spelling there
    ("MCEVER" -> "McEver", "NE" -> "NE", "HWY" -> "Hwy"). A value written all
    in capitals is skipped, so the map learns only mixed-case spellings."""
    files = [
        name
        for year in [*nces_download.HISTORY_YEARS, nces_download.CCD_YEAR]
        if not nces_download.is_universe_year(year)
        for name in (nces_download.school_file(year), nces_download.lea_file(year))
    ]
    counts: dict[str, dict[str, int]] = {}
    for name in files:
        df = _read_nces_csv(name)
        for c in ("LSTREET1", "LSTREET2", "LSTREET3", "LCITY"):
            if c not in df.columns:
                continue
            for value in df[c].drop_nulls().to_list():
                if not _all_capitals(value):
                    for word in value.split():
                        forms = counts.setdefault(word.upper(), {})
                        forms[word] = forms.get(word, 0) + 1
    return {
        word: min(forms.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        for word, forms in counts.items()
    }


def _all_capitals(value: str) -> bool:
    return value == value.upper() and re.search("[A-Z]{2}", value) is not None


def _recase(value: str, casing: dict[str, str]) -> str:
    """An address or city the universe files write in capitals, word by word
    in the later files' spelling (``_nces_casing``); a word they never use is
    an ordinal ("1ST" -> "1st"), kept as written when it holds a digit, is in
    ``KEEP_UPPER`` or is two vowelless letters, else title-cased ("O'NEAL" ->
    "O'Neal"). A value that
    is not all capitals is returned unchanged."""
    if not _all_capitals(value):
        return value
    words = []
    for word in value.split():
        ordinal = _ORDINAL_RE.fullmatch(word)
        if word in casing:
            words.append(casing[word])
        elif ordinal:
            words.append(ordinal[1] + ordinal[2].lower())
        elif (
            word in KEEP_UPPER
            or _INITIALS_RE.fullmatch(word)
            or any(ch.isdigit() for ch in word)
        ):
            words.append(word)
        else:
            words.append(re.sub("[A-Z]+", lambda m: m[0].capitalize(), word))
    return " ".join(words)


def _recased(expr: pl.Expr) -> pl.Expr:
    """``_recase`` over a text column (the universe files' capitals)."""
    casing = _nces_casing()
    return expr.map_elements(lambda v: _recase(v, casing), return_dtype=pl.Utf8)


def _coordinate(df: pl.DataFrame, *bases: str) -> pl.Expr:
    """A latitude/longitude as a float. SY 2003-04 to 2005-06 write it with six
    implied decimals and no point ("032061379" = 32.061379)."""
    v = _clean_text(df, *bases)
    return (
        pl.when(v.str.contains(r"\."))
        .then(v.cast(pl.Float64, strict=False))
        .otherwise(v.cast(pl.Int64, strict=False) / 1_000_000)
    )


def _phone(expr: pl.Expr) -> pl.Expr:
    """Older files' bare 10-digit phone in the current "(706)883-1535" form."""
    return (
        pl.when(expr.str.contains(r"^\d{10}$"))
        .then(
            pl.format(
                "({}){}-{}",
                expr.str.slice(0, 3),
                expr.str.slice(3, 3),
                expr.str.slice(6),
            )
        )
        .otherwise(expr)
    )


def _valid_county(expr: pl.Expr, counties: list[str]) -> pl.Expr:
    """A county FIPS kept only when the counties dimension has it."""
    return pl.when(expr.is_in(counties)).then(expr)


def _edge_school_geocodes(year: str) -> pl.DataFrame:
    """One EDGE year's school geocodes: nces_school_id, county_fips, latitude,
    longitude and the raw locale code (``_edge_locale``). Column names vary by
    release (CNTY/CNTY15/CONUM, LAT/LAT1516/LATCODE, LOCALE/LOCALE15)."""
    raw = _read_nces_csv(nces_download.edge_school_file(year))
    out = raw.select(
        pl.col("NCESSCH").alias("nces_school_id"),
        pl.col(_col(raw, "CNTY", "CNTY15", "CONUM")).alias("county_fips"),
        _coordinate(raw, "LAT", "LAT1516", "LATCODE").alias("latitude"),
        _coordinate(raw, "LON", "LON1516", "LONGCODE").alias("longitude"),
        pl.col(_col(raw, "LOCALE", "LOCALE15")).alias("_edge_locale"),
        pl.lit(True).alias("_in_edge"),
    )
    _unique_or_fail(out, ["nces_school_id"], f"EDGE {year} school geocodes")
    return out


def _edge_lea_geocodes(year: str) -> pl.DataFrame:
    """One EDGE year's LEA geocodes: LEAID, _lea_county, latitude, longitude."""
    raw = _read_nces_csv(nces_download.edge_lea_file(year))
    out = raw.select(
        pl.col("LEAID"),
        pl.col(_col(raw, "CNTY", "CNTY15", "CONUM")).alias("_lea_county"),
        _coordinate(raw, "LAT", "LAT1516", "LATCODE").alias("latitude"),
        _coordinate(raw, "LON", "LON1516", "LONGCODE").alias("longitude"),
        pl.lit(True).alias("_in_edge"),
    )
    _unique_or_fail(out, ["LEAID"], f"EDGE {year} LEA geocodes")
    return out


def _keyed(df: pl.DataFrame, what: str) -> pl.DataFrame:
    """Rows whose state IDs parse as GOSA codes (3- or 7-digit district,
    up-to-4-digit school), zero-padded; a historical file's other IDs (e.g.
    the "C0105" placeholders of SY 2005-06 schools under construction) are
    dropped and counted."""
    ok = pl.col("district_code").str.contains(r"^(\d{3}|\d{7})$")
    if "school_code" in df.columns:
        ok = ok & pl.col("school_code").str.contains(r"^\d{1,4}$")
    bad = df.filter(~ok.fill_null(False))
    if bad.height:
        logger.info(f"{what}: {bad.height} rows with non-GOSA state IDs ignored")
    out = df.filter(ok.fill_null(False)).with_columns(
        pl.col("district_code").str.zfill(3)
    )
    if "school_code" in df.columns:
        out = out.with_columns(pl.col("school_code").str.zfill(4))
    return out


def _school_year_rows(year: str, counties: list[str]) -> pl.DataFrame:
    """One earlier NCES year's GA school rows in the dim's terms: the key,
    ``directory_year``, ``ccd_open`` and ``SCHOOL_DIRECTORY_COLUMNS``."""
    raw = _read_nces_csv(nces_download.school_file(year))
    what = f"CCD schools {year}"
    level = _col(raw, "LEVEL")
    lo, hi = _col(raw, "GSLO"), _col(raw, "GSHI")
    status = _col(raw, "UPDATED_STATUS", "STATUS")
    raw = raw.with_columns(pl.col(level).str.to_lowercase().alias("_level"))
    _assert_known_codes(raw, "_level", CCD_HISTORY_LEVEL_MAP, what)
    _assert_known_codes(raw, lo, CCD_HISTORY_GRADE_MAP, what)
    _assert_known_codes(raw, hi, CCD_HISTORY_GRADE_MAP, what)
    _assert_known_codes(raw, status, CCD_STATUS_CODES, what)

    if "ST_SCHID" in raw.columns:
        # Directory component (SY 2014-15 on), geocodes from that year's EDGE.
        _assert_known_codes(raw, "CHARTER_TEXT", CCD_CHARTER_MAP, what)
        sch = pl.col("ST_SCHID").str.strip_prefix("GA-")
        split = sch.str.contains("-")
        keys = [
            pl.when(split)
            .then(sch.str.split("-").list.get(0))
            .otherwise(pl.col("ST_LEAID").str.strip_prefix("GA-"))
            .alias("district_code"),
            pl.when(split)
            .then(sch.str.split("-").list.get(1, null_on_oob=True))
            .otherwise(sch)
            .alias("school_code"),
        ]
        charter = pl.col("CHARTER_TEXT").replace_strict(
            CCD_CHARTER_MAP, return_dtype=pl.Boolean
        )
        street = _street_address()
        city = _clean_text(raw, "LCITY")
        website = _clean_text(raw, "WEBSITE")
        geo = None
    else:
        # Universe file (SY 2003-04 to 2013-14): geocodes in the file itself.
        chartr = _col(raw, "CHARTR")
        _assert_known_codes(raw, chartr, {*CCD_CHARTR_MAP, "M"}, what)
        keys = [
            pl.col(_col(raw, "STID")).alias("district_code"),
            pl.col(_col(raw, "SEASCH")).alias("school_code"),
        ]
        charter = pl.col(chartr).replace_strict(
            CCD_CHARTR_MAP, default=None, return_dtype=pl.Boolean
        )
        street = _recased(_clean_text(raw, "LSTREE")).alias("street_address")
        city = _recased(_clean_text(raw, "LCITY"))
        website = pl.lit(None, dtype=pl.Utf8)
        ulocal = _col(raw, "ULOCAL")
        geo = [
            _clean_text(raw, "CONUM").alias("county_fips"),
            _coordinate(raw, "LATCOD").alias("latitude"),
            _coordinate(raw, "LONCOD").alias("longitude"),
            (pl.col(ulocal) if ulocal else pl.lit(None, dtype=pl.Utf8)).alias(
                "_edge_locale"
            ),
        ]

    out = raw.select(
        *keys,
        pl.lit(_repo_year(year), dtype=pl.Int32).alias("directory_year"),
        pl.col("NCESSCH").alias("nces_school_id"),
        pl.col("_level"),
        pl.col(hi).alias("_ccd_ghi"),
        pl.col(lo)
        .replace_strict(CCD_HISTORY_GRADE_MAP, return_dtype=pl.Utf8)
        .alias("grade_low"),
        pl.col(hi)
        .replace_strict(CCD_HISTORY_GRADE_MAP, return_dtype=pl.Utf8)
        .alias("grade_high"),
        charter.alias("charter"),
        pl.col(status).is_in(sorted(CCD_OPEN_STATUS)).alias("ccd_open"),
        street,
        city.alias("city"),
        _clean_text(raw, "LZIP").alias("zip"),
        _phone(_clean_text(raw, "PHONE")).alias("phone"),
        pl.when(website.str.len_chars() > 0).then(website).alias("website"),
        *(geo or []),
    )
    if geo is None:
        out = out.join(
            _edge_school_geocodes(year).drop("_in_edge"),
            on="nces_school_id",
            how="left",
        )
    out = _keyed(out, what).with_columns(
        # Same level rule as the snapshot (k12 override first).
        pl.when(
            pl.col("grade_low").is_in(["pk", "k", "01", "02", "03"])
            & pl.col("_ccd_ghi").is_in(["11", "12", "13"])
        )
        .then(pl.lit("k12"))
        .otherwise(
            pl.col("_level").replace_strict(CCD_HISTORY_LEVEL_MAP, return_dtype=pl.Utf8)
        )
        .alias("school_level"),
        pl.when(pl.col("directory_year") >= FIRST_ULOCAL_YEAR)
        .then(
            pl.col("_edge_locale").replace_strict(
                CCD_LOCALE_MAP, default=None, return_dtype=pl.Utf8
            )
        )
        .alias("locale"),
        _valid_county(pl.col("county_fips"), counties).alias("county_fips"),
    )
    return out.select(
        "district_code",
        "school_code",
        "directory_year",
        "ccd_open",
        *SCHOOL_DIRECTORY_COLUMNS,
    )


def _lea_year_rows(year: str, counties: list[str]) -> pl.DataFrame:
    """One earlier NCES year's GA LEA rows: district_code, directory_year,
    ccd_open and ``DISTRICT_DIRECTORY_COLUMNS``. The universe files' open
    status is BOUND (its codes parallel a school's status); their coordinates
    start in SY 2006-07."""
    raw = _read_nces_csv(nces_download.lea_file(year))
    what = f"CCD LEAs {year}"
    status = _col(raw, "UPDATED_STATUS", "BOUND")
    _assert_known_codes(raw, status, CCD_STATUS_CODES, what)
    common = [
        pl.lit(_repo_year(year), dtype=pl.Int32).alias("directory_year"),
        pl.col(status).is_in(sorted(CCD_OPEN_STATUS)).alias("ccd_open"),
        _clean_text(raw, "LZIP").alias("zip"),
    ]
    if "ST_LEAID" in raw.columns:
        out = raw.select(
            pl.col("ST_LEAID").str.strip_prefix("GA-").alias("district_code"),
            *common,
            _clean_text(raw, "LCITY").alias("city"),
            _street_address(),
            pl.col("LEAID"),
        ).join(_edge_lea_geocodes(year).drop("_in_edge"), on="LEAID", how="left")
    else:
        out = raw.select(
            pl.col(_col(raw, "STID")).alias("district_code"),
            *common,
            _recased(_clean_text(raw, "LCITY")).alias("city"),
            _recased(_clean_text(raw, "LSTREE")).alias("street_address"),
            _clean_text(raw, "CONUM").alias("_lea_county"),
            _coordinate(raw, "LATCOD").alias("latitude"),
            _coordinate(raw, "LONCOD").alias("longitude"),
        )
    out = _keyed(out, what).with_columns(
        _valid_county(pl.col("_lea_county"), counties).alias("_lea_county")
    )
    return out.select(
        "district_code", "directory_year", "ccd_open", *DISTRICT_DIRECTORY_COLUMNS
    )


def _one_row_per_key(df: pl.DataFrame, keys: list[str], what: str) -> pl.DataFrame:
    """Within a year, one row per GOSA key: an open row before a closed one
    (NCES occasionally lists a closed record and its successor under one state
    ID), then the lowest NCES id."""
    tiebreak = "nces_school_id" if "nces_school_id" in df.columns else keys[0]
    out = df.sort(
        [*keys, "ccd_open", tiebreak], descending=[False] * len(keys) + [True, False]
    ).unique(subset=keys, keep="first", maintain_order=True)
    if out.height < df.height:
        logger.info(f"{what}: {df.height - out.height} duplicate-key rows dropped")
    return out


def load_ccd_school_history(
    counties: list[str],
) -> tuple[pl.DataFrame, dict[int, int]]:
    """Every earlier NCES year's keyed school rows (``_school_year_rows``),
    and each year's count of GA rows in the file (for the match audit)."""
    frames, raw_rows = [], {}
    for year in nces_download.HISTORY_YEARS:
        raw_rows[_repo_year(year)] = _read_nces_csv(
            nces_download.school_file(year)
        ).height
        frames.append(
            _one_row_per_key(
                _school_year_rows(year, counties),
                ["district_code", "school_code"],
                f"schools {year}",
            )
        )
    out = pl.concat(frames)
    logger.info(
        f"CCD school history {nces_download.HISTORY_YEARS[0]}-"
        f"{nces_download.HISTORY_YEARS[-1]}: {out.height} keyed rows"
    )
    return out, raw_rows


def load_ccd_lea_history(
    counties: list[str],
) -> tuple[pl.DataFrame, dict[int, int]]:
    """Every earlier NCES year's keyed LEA rows (``_lea_year_rows``), and each
    year's count of GA rows in the file."""
    frames, raw_rows = [], {}
    for year in nces_download.HISTORY_YEARS:
        raw_rows[_repo_year(year)] = _read_nces_csv(nces_download.lea_file(year)).height
        frames.append(
            _one_row_per_key(
                _lea_year_rows(year, counties), ["district_code"], f"LEAs {year}"
            )
        )
    return pl.concat(frames), raw_rows


def _last_known(
    candidates: pl.DataFrame, keys: list[str], described: pl.Expr | None = None
) -> pl.DataFrame:
    """Per key, the row of the snapshot when it lists the entity as operating;
    else of the latest year listing it as operating (preferring a year whose
    record is ``described``: a school's last operating year often reports no
    grades, so no level); else of the latest year listing it at all."""
    snapshot_open = (pl.col("directory_year") == _repo_year(CCD_YEAR)) & pl.col(
        "ccd_open"
    )
    order = [snapshot_open, pl.col("ccd_open")]
    if described is not None:
        order.append(described)
    return (
        candidates.with_columns([o.alias(f"_rank{i}") for i, o in enumerate(order)])
        .sort(
            [*keys, *(f"_rank{i}" for i in range(len(order))), "directory_year"],
            descending=[False] * len(keys) + [True] * (len(order) + 1),
        )
        .unique(subset=keys, keep="first", maintain_order=True)
        .drop([f"_rank{i}" for i in range(len(order))])
    )


def nces_match_rates(
    level: str,
    candidates: pl.DataFrame,
    raw_rows: dict[int, int],
    dim_keys: pl.DataFrame,
) -> pl.DataFrame:
    """Per NCES year: GA rows in the file, rows whose state IDs parse as GOSA
    codes, how many of those (and of the open ones) match a dim key."""
    keys = dim_keys.columns
    return (
        candidates.join(
            dim_keys.with_columns(pl.lit(True).alias("_matched")), on=keys, how="left"
        )
        .with_columns(pl.col("_matched").fill_null(False))
        .group_by("directory_year")
        .agg(
            pl.len().alias("keyed_rows"),
            pl.col("_matched").sum().alias("matched_rows"),
            pl.col("ccd_open").sum().alias("open_rows"),
            (pl.col("_matched") & pl.col("ccd_open")).sum().alias("open_matched_rows"),
        )
        .join(
            pl.DataFrame(
                {
                    "directory_year": list(raw_rows),
                    "nces_rows": list(raw_rows.values()),
                },
                schema={"directory_year": pl.Int32, "nces_rows": pl.Int64},
            ),
            on="directory_year",
            how="left",
        )
        .with_columns(
            pl.lit(level).alias("level"),
            (pl.col("matched_rows") / pl.col("nces_rows")).round(4).alias("match_rate"),
            (pl.col("open_matched_rows") / pl.col("open_rows"))
            .round(4)
            .alias("open_match_rate"),
        )
        .select(
            "level",
            "directory_year",
            "nces_rows",
            "keyed_rows",
            "matched_rows",
            "match_rate",
            "open_rows",
            "open_matched_rows",
            "open_match_rate",
        )
        .sort("directory_year")
    )


def write_nces_match_audit(
    schools: pl.DataFrame,
    districts: pl.DataFrame,
    ccd_schools: pl.DataFrame,
    ccd_lea: pl.DataFrame,
    school_history: tuple[pl.DataFrame, dict[int, int]],
    lea_history: tuple[pl.DataFrame, dict[int, int]],
) -> None:
    """Write each NCES year's GOSA match rates (snapshot included) to the
    tracked ``NCES_MATCHES_PATH`` and log them."""
    snapshot_year = _repo_year(CCD_YEAR)
    year = pl.lit(snapshot_year, dtype=pl.Int32).alias("directory_year")
    audit = []
    for level, snapshot, (history, raw_rows), dim, keys in (
        (
            "school",
            ccd_schools,
            school_history,
            schools,
            ["district_code", "school_code"],
        ),
        ("district", ccd_lea, lea_history, districts, ["district_code"]),
    ):
        candidates = pl.concat(
            [snapshot.with_columns(year).select(history.columns), history]
        )
        audit.append(
            nces_match_rates(
                level,
                candidates,
                raw_rows | {snapshot_year: snapshot.height},
                dim.select(keys),
            )
        )
    out = pl.concat(audit)
    out.write_csv(NCES_MATCHES_PATH)
    for r in out.iter_rows(named=True):
        logger.info(
            f"NCES {r['level']} {r['directory_year']}: {r['matched_rows']}/"
            f"{r['nces_rows']} GA rows match a GOSA key ({r['match_rate']:.1%}); "
            f"open {r['open_matched_rows']}/{r['open_rows']}"
        )


def _snapshot_active() -> pl.Expr:
    """``active`` from the snapshot alone (after ``_with_snapshot_status``):
    in it, the entity's own open/closed status decides; absent -> False
    (closed/historical), except under CCD-out-of-scope district types
    (state_school/state_special), where absence is structural, not evidence
    of closure -> NULL."""
    return (
        pl.when(pl.col("_in_ccd").fill_null(False))
        .then(pl.col("_snapshot_open").fill_null(False))
        .when(pl.col("district_type").is_in(sorted(CCD_OUT_OF_SCOPE_DISTRICT_TYPES)))
        .then(None)
        .otherwise(False)
        .alias("active")
    )


def _with_snapshot_status(
    dim: pl.DataFrame, snapshot: pl.DataFrame, keys: list[str]
) -> pl.DataFrame:
    """The dim with the snapshot's open status (``_snapshot_open``) and
    presence (``_in_ccd``) per key."""
    return dim.join(
        snapshot.select(
            *keys,
            pl.col("ccd_open").alias("_snapshot_open"),
            pl.lit(True).alias("_in_ccd"),
        ),
        on=keys,
        how="left",
    )


def _log_last_known(name: str, out: pl.DataFrame) -> None:
    snapshot_year = _repo_year(CCD_YEAR)
    year = pl.col("directory_year")
    logger.info(
        f"{name}: directory attributes from the {snapshot_year} snapshot for "
        f"{out.filter(year == snapshot_year).height} rows, last-known from an "
        f"earlier NCES year for {out.filter(year < snapshot_year).height}, "
        f"none for {out.filter(year.is_null()).height} (no NCES file lists them)"
    )


def enrich_districts_with_ccd(
    districts: pl.DataFrame,
    ccd_lea: pl.DataFrame,
    ccd_schools: pl.DataFrame,
    lea_history: pl.DataFrame,
    school_history: pl.DataFrame,
) -> pl.DataFrame:
    """Attach the CCD directory attributes to the districts dimension.

    Attributes come from one NCES year per district (``_last_known``: the
    snapshot for an LEA open in it, else the latest year listing it as
    operating, else the latest year listing it), recorded in
    ``directory_year``. county_fips rule, applied to that year: standard
    districts carry their LEA county; a charter/state-school district
    carries a county only when ALL of its CCD schools that year sit in one
    county (multi-county charters -> NULL); RESAs, state agencies, and
    state-special pseudo-districts -> NULL. ``active`` follows the schools'
    rule on the snapshot only (``_snapshot_active``): an LEA the snapshot
    lists as Closed or Future is False.
    """
    snapshot_year = pl.lit(_repo_year(CCD_YEAR), dtype=pl.Int32)
    candidates = pl.concat(
        [
            ccd_lea.with_columns(snapshot_year.alias("directory_year")).select(
                lea_history.columns
            ),
            lea_history,
        ]
    )
    # County of each charter-style district in each year, derived from its
    # schools that year: set only when they span exactly one county.
    school_county = (
        pl.concat(
            [
                ccd_schools.with_columns(snapshot_year.alias("directory_year")).select(
                    "district_code", "directory_year", "county_fips"
                ),
                school_history.select("district_code", "directory_year", "county_fips"),
            ]
        )
        .group_by("district_code", "directory_year")
        .agg(
            pl.col("county_fips").n_unique().alias("_n_counties"),
            pl.col("county_fips").first().alias("_school_county"),
        )
        .with_columns(
            pl.when(pl.col("_n_counties") == 1)
            .then(pl.col("_school_county"))
            .otherwise(None)
            .alias("_school_county")
        )
        .drop("_n_counties")
    )

    out = (
        _with_snapshot_status(districts, ccd_lea, ["district_code"])
        .join(
            _last_known(candidates, ["district_code"]).drop("ccd_open"),
            on="district_code",
            how="left",
        )
        .join(school_county, on=["district_code", "directory_year"], how="left")
        .with_columns(
            pl.when(pl.col("district_type") == "standard")
            .then(pl.col("_lea_county"))
            .when(
                pl.col("district_type").is_in(
                    ["state_charter", "commission_charter", "state_school"]
                )
            )
            .then(pl.col("_school_county"))
            .otherwise(None)
            .alias("county_fips"),
            _snapshot_active(),
        )
    )

    matched = out.filter(pl.col("active").fill_null(False)).height
    logger.info(
        f"districts CCD match: {matched}/{out.height} rows active "
        f"({ccd_lea.height} CCD LEAs, all matched; "
        f"{ccd_lea.filter(~pl.col('ccd_open')).height} not open)"
    )
    _log_last_known("districts", out)
    return out.select(
        [
            "district_code",
            "district_name",
            "former_names",
            "district_census_id",
            "district_type",
            "county_fips",
            "street_address",
            "city",
            "zip",
            "latitude",
            "longitude",
            "active",
            "directory_year",
        ]
    )


def enrich_schools_with_ccd(
    schools: pl.DataFrame,
    districts: pl.DataFrame,
    ccd_schools: pl.DataFrame,
    school_history: pl.DataFrame,
) -> pl.DataFrame:
    """Attach the CCD directory attributes to the schools dimension.

    Attributes come from one NCES year per school (``_last_known``: the
    snapshot for a school open in it, else the latest year listing it as
    operating with a school level, else the latest operating year, else the
    latest year listing it), recorded in ``directory_year``; a school no NCES
    file lists keeps NULL attributes.
    ``active`` is the snapshot's (``_snapshot_active``): a school in it with
    a non-open status (Closed, Future) is False, an absent one False — or
    NULL under CCD-out-of-scope district types (state_school/state_special).
    """
    keys = ["district_code", "school_code"]
    candidates = pl.concat(
        [
            ccd_schools.with_columns(
                pl.lit(_repo_year(CCD_YEAR), dtype=pl.Int32).alias("directory_year")
            ).select(school_history.columns),
            school_history,
        ]
    )
    out = (
        _with_snapshot_status(schools, ccd_schools, keys)
        .join(
            districts.select("district_code", "district_type"),
            on="district_code",
            how="left",
        )
        .join(
            _last_known(
                candidates, keys, described=pl.col("school_level").is_not_null()
            ).drop("ccd_open"),
            on=keys,
            how="left",
        )
        .with_columns(_snapshot_active())
    )

    logger.info(
        f"schools CCD match: {out.filter(pl.col('_in_ccd').fill_null(False)).height}"
        f"/{out.height} dim rows in the snapshot ({ccd_schools.height} CCD schools)"
    )
    _log_last_known("schools", out)
    return out.select(
        [
            "district_code",
            "school_code",
            "school_name",
            "former_names",
            "school_level",
            "grade_low",
            "grade_high",
            "county_fips",
            "nces_school_id",
            "street_address",
            "city",
            "zip",
            "phone",
            "website",
            "latitude",
            "longitude",
            "locale",
            "charter",
            "active",
            "directory_year",
        ]
    )


def _assert_ccd_enrichment_health(
    name: str, df: pl.DataFrame, ccd_keys: pl.DataFrame
) -> None:
    """Hard gates on the CCD enrichment (both dims).

    - every non-null county_fips must exist in the counties dimension;
    - derived enum/vocabulary columns must stay inside their contract enums;
    - every CCD key must have landed in the dim (a CCD-only school/district
      would mean a *current* entity is missing from the dim — investigate,
      it usually means GOSA bronze lags the CCD snapshot).
    """
    counties = set(pl.read_parquet(COUNTIES_DIM_PATH)["county_fips"].to_list())
    bad_county = df.filter(
        pl.col("county_fips").is_not_null()
        & ~pl.col("county_fips").is_in(sorted(counties))
    )
    if bad_county.height > 0:
        raise DimensionBuildError(
            f"{name}: {bad_county.height} county_fips values not in the "
            f"counties dimension: "
            f"{bad_county['county_fips'].unique().to_list()[:10]}"
        )

    enum_checks: list[tuple[str, list[str]]] = []
    if "school_level" in df.columns:
        enum_checks += [
            ("school_level", SCHOOL_LEVEL_ENUM),
            ("locale", LOCALE_ENUM),
            ("grade_low", GRADE_SPAN_VALUES),
            ("grade_high", GRADE_SPAN_VALUES),
        ]
    for col, allowed in enum_checks:
        bad = df.filter(pl.col(col).is_not_null() & ~pl.col(col).is_in(allowed))
        if bad.height > 0:
            raise DimensionBuildError(
                f"{name}: {bad.height} {col} values outside the enum: "
                f"{bad[col].unique().to_list()[:10]}"
            )

    key_cols = [c for c in ("district_code", "school_code") if c in ccd_keys.columns]
    unmatched_ccd = ccd_keys.select(key_cols).join(
        df.select(key_cols), on=key_cols, how="anti"
    )
    if unmatched_ccd.height > 0:
        raise DimensionBuildError(
            f"{name}: {unmatched_ccd.height} CCD directory entities missing "
            f"from the dim (current entities the bronze scans never saw): "
            f"{unmatched_ccd.head(5).to_dicts()}"
        )


def _previous_row_count(parquet_path: Path) -> int | None:
    """Row count of the existing dimension parquet, or None if absent."""
    if not parquet_path.exists():
        return None
    try:
        return pl.read_parquet(parquet_path).height
    except Exception:  # pragma: no cover - unreadable previous build
        return None


def _assert_no_shrinkage(name: str, new_height: int, previous: int | None) -> None:
    """Fail when a rebuild drops rows vs the previous build.

    Dimensions are append-mostly (entities close but stay in the dim with
    their latest name); a shrinking rebuild usually means a bronze scan
    silently lost a source. Set ALLOW_DIM_SHRINK=1 to override deliberately.
    """
    import os

    if previous is not None and new_height < previous:
        if os.environ.get("ALLOW_DIM_SHRINK") == "1":
            logger.warning(
                f"{name}: row count shrank {previous} -> {new_height} "
                "(allowed via ALLOW_DIM_SHRINK=1)"
            )
            return
        raise DimensionBuildError(
            f"{name}: rebuild shrank from {previous} to {new_height} rows. "
            "If deliberate (e.g. a dropped sentinel), re-run with "
            "ALLOW_DIM_SHRINK=1."
        )


def _assert_districts_health(districts: pl.DataFrame) -> None:
    """Hard gates on the districts dimension (replaces log-and-hope)."""
    dupes = districts.filter(pl.col("district_code").is_duplicated())
    if dupes.height > 0:
        raise DimensionBuildError(
            f"districts: {dupes.height} duplicate district_code rows: "
            f"{dupes['district_code'].unique().to_list()[:10]}"
        )

    bad_shape = districts.filter(
        ~pl.col("district_code").str.len_chars().is_in([3, 7])
        & ~pl.col("district_code").is_in(list(PSEUDO_DISTRICT_CODES))
    )
    if bad_shape.height > 0:
        raise DimensionBuildError(
            f"districts: {bad_shape.height} codes outside the 3/7-digit + "
            f"allowlist shapes: {bad_shape['district_code'].to_list()[:10]}"
        )

    # Every standard district must carry a census ID (the contract's
    # standard_districts_have_census_id rule). Unmatched names are fixed by
    # adding a DISTRICT_NAME_OVERRIDES entry — failing here is the prompt.
    unmatched = districts.filter(
        pl.col("district_census_id").is_null() & (pl.col("district_type") == "standard")
    )
    if unmatched.height > 0:
        raise DimensionBuildError(
            f"districts: {unmatched.height} standard district(s) without "
            f"census IDs: {unmatched['district_name'].to_list()}. Add "
            "DISTRICT_NAME_OVERRIDES entries in src/utils/crosswalks.py."
        )


def _assert_schools_health(schools: pl.DataFrame, districts: pl.DataFrame) -> None:
    """Hard gates on the schools dimension."""
    dupes = schools.filter(pl.struct(["district_code", "school_code"]).is_duplicated())
    if dupes.height > 0:
        raise DimensionBuildError(
            f"schools: {dupes.height} duplicate (district_code, school_code) "
            f"rows: {dupes.head(10).to_dicts()}"
        )

    bad_len = schools.filter(pl.col("school_code").str.len_chars() != 4)
    if bad_len.height > 0:
        raise DimensionBuildError(
            f"schools: {bad_len.height} school_code values not 4 chars: "
            f"{bad_len['school_code'].to_list()[:10]}"
        )

    # Intra-dimension referential integrity: every school's district must
    # exist in the districts dim, or fact joins through schools will strand.
    orphans = schools.join(
        districts.select("district_code").unique(),
        on="district_code",
        how="anti",
    )
    if orphans.height > 0:
        raise DimensionBuildError(
            f"schools: {orphans.height} school(s) reference district codes "
            f"missing from the districts dim: "
            f"{orphans['district_code'].unique().to_list()[:10]}"
        )


def _run_dimension_contract_quality(contract_path: Path, parquet_path: Path) -> None:
    """Execute the dimension contract's quality SQL against the new parquet."""
    from src.utils import contract_reader
    from src.utils.validators import check_contract_quality_sql

    contract = contract_reader.load_contract(contract_path)
    result = check_contract_quality_sql(parquet_path, contract)
    if result.status == "fail":
        raise DimensionBuildError(
            f"{parquet_path.name}: contract quality checks failed — "
            f"{result.details or [result.message]}"
        )
    logger.info(f"{parquet_path.name}: {result.message}")


def main() -> None:
    """Build and export education dimension tables."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    # Preflight: the manual crosswalk overrides must still point at real
    # crosswalk entries, or census matching silently degrades.
    from src.utils.crosswalks import check_crosswalk_overrides

    override_problems = check_crosswalk_overrides()
    if override_problems:
        raise DimensionBuildError(
            "crosswalk override map(s) reference entries missing from the "
            f"crosswalk artifact: {override_problems}"
        )

    # Scan GOSA bronze (Era 3+), Georgia Insights Excel bronze, pre-2011
    # GOSA bronze (schools and district aggregates), and Georgia Insights
    # CSV bronze. Each supplementary source is optional — missing or
    # unreadable files never block a build.
    #   • Pre-2011 GOSA schools: schools dim, fills in pre-2011-only school
    #     keys (see scan_pre2011_gosa_schools).
    #   • Pre-2011 GOSA districts: districts dim, fills in pre-2011-only
    #     district codes (e.g., 795 CCAT, 798 Mountain Education Center).
    #   • GI CSV: both dims, applied as a fallback (only fills in codes
    #     the primary scan didn't see, e.g. Department of Corrections
    #     code 890 and its school 0198). It is NOT mixed into the primary
    #     scan because GI CSVs use rebranded charter names ("State
    #     Specialty Schools I-…") that differ from older bronze.
    raw_gosa = scan_bronze_entities()
    raw_gi = scan_georgia_insights_entities()
    raw_pre2011 = scan_pre2011_gosa_schools()
    raw_pre2011_districts = scan_pre2011_gosa_districts()
    raw_gi_csv = scan_georgia_insights_csv_fallback()
    if raw_gi is not None:
        # diagonal concat aligns by column name so the two scanners do not
        # need to emit columns in the same order.
        raw = pl.concat([raw_gosa, raw_gi], how="diagonal")
    else:
        raw = raw_gosa

    # Capture previous row counts BEFORE overwriting, for shrink detection.
    prev_districts = _previous_row_count(OUTPUT_DIR / "districts.parquet")
    prev_schools = _previous_row_count(OUTPUT_DIR / "schools.parquet")

    # Load the NCES CCD directory bronze (CCD_YEAR, with EDGE_YEAR geocodes)
    # used to enrich both dims with current-state directory attributes.
    # Hard-fails when absent.
    ccd_schools = load_ccd_school_directory()
    ccd_lea = load_ccd_lea_directory()
    # Every earlier NCES year, a lookup of last-known attributes for rows the
    # snapshot does not list as operating (county FIPS outside the counties
    # dim are NULLed there, so a historical file never trips the county gate).
    counties = sorted(pl.read_parquet(COUNTIES_DIM_PATH)["county_fips"].to_list())
    school_history = load_ccd_school_history(counties)
    lea_history = load_ccd_lea_history(counties)

    # Build districts (CSV scan + pre-2011 GOSA aggregates supply fallback codes)
    districts = build_districts(
        raw,
        fallback_raw=raw_gi_csv,
        pre2011_fallback_raw=raw_pre2011_districts,
    )
    # Restore charter names the source cut at a fixed width, from the
    # district's other bronze spellings; the audit file lists every repair
    # and every apparent cut left alone.
    districts, district_name_audit = repair_truncated_district_names(
        districts,
        district_name_observations(raw, raw_gi_csv, raw_pre2011_districts),
    )
    district_name_audit.write_csv(DISTRICT_NAME_REPAIRS_PATH)
    district_counts = dict(district_name_audit.group_by("status").len().iter_rows())
    logger.info(
        f"District names: {district_counts.get('repaired', 0)} truncated names "
        f"repaired, {district_counts.get('left_alone', 0)} apparent cuts left "
        f"alone (no trustworthy full form); see {DISTRICT_NAME_REPAIRS_PATH}"
    )
    districts = _apply_district_renames(districts)
    districts = _strip_charter_container_prefixes(districts)
    districts = _apply_district_additions(districts)
    districts = enrich_districts_with_ccd(
        districts, ccd_lea, ccd_schools, lea_history[0], school_history[0]
    )

    # Hard gates before anything is written: PK uniqueness, code shapes,
    # standard-district census coverage, row-count regression, CCD coverage.
    _assert_districts_health(districts)
    _assert_ccd_enrichment_health("districts", districts, ccd_lea)
    _assert_no_shrinkage("districts", districts.height, prev_districts)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    districts.write_parquet(OUTPUT_DIR / "districts.parquet")

    # Emit the git-tracked ODCS contract for the districts dimension (mirrors
    # the transform-emits-contract pattern). The contract's district_type enum
    # is derived from the live code constants, so it never drifts.
    districts_contract = emit_districts_contract()
    logger.info(f"Emitted districts dimension contract to {districts_contract}")

    # Run the contract's own quality SQL against the parquet just written.
    _run_dimension_contract_quality(
        districts_contract, OUTPUT_DIR / "districts.parquet"
    )

    # Log district stats
    census_matched = districts.filter(pl.col("district_census_id").is_not_null()).height
    census_rate = census_matched / districts.height if districts.height > 0 else 0
    type_counts = districts.group_by("district_type").len().sort("district_type")
    logger.info(
        f"Wrote {districts.height} districts to {OUTPUT_DIR / 'districts.parquet'} "
        f"(census match rate: {census_rate:.1%})"
    )
    for row in type_counts.iter_rows(named=True):
        logger.info(f"  {row['district_type']}: {row['len']}")

    # Build schools (GI CSV + pre-2011 fallbacks merged in build_schools)
    schools = build_schools(
        raw,
        pre2011_raw=raw_pre2011,
        fallback_raw=raw_gi_csv,
    )
    # Restore names the source cut at a fixed width, from the school's other
    # bronze spellings or its NCES name; the audit file lists every repair
    # and every apparent cut left alone.
    name_observations = school_name_observations(raw, raw_pre2011, raw_gi_csv)
    schools, name_audit = repair_truncated_school_names(
        schools,
        name_observations,
        ccd_schools,
    )
    name_audit.write_csv(SCHOOL_NAME_REPAIRS_PATH)
    status_counts = dict(name_audit.group_by("status").len().iter_rows())
    logger.info(
        f"School names: {status_counts.get('repaired', 0)} truncated names "
        f"repaired, {status_counts.get('left_alone', 0)} apparent cuts left "
        f"alone (no trustworthy full form); see {SCHOOL_NAME_REPAIRS_PATH}"
    )
    schools = enrich_schools_with_ccd(
        schools, districts, ccd_schools, school_history[0]
    )
    # Earlier bronze names, so a lookup by an old name finds the school
    # (needs the snapshot's active flag for the same-district guard).
    schools = add_school_former_names(schools, name_observations)

    _assert_schools_health(schools, districts)
    _assert_ccd_enrichment_health("schools", schools, ccd_schools)
    _assert_no_shrinkage("schools", schools.height, prev_schools)

    schools.write_parquet(OUTPUT_DIR / "schools.parquet")
    logger.info(f"Wrote {schools.height} schools to {OUTPUT_DIR / 'schools.parquet'}")
    write_nces_match_audit(
        schools, districts, ccd_schools, ccd_lea, school_history, lea_history
    )

    # Emit the git-tracked ODCS contract for the schools dimension (composite
    # primary key: district_code + school_code).
    schools_contract = emit_schools_contract()
    logger.info(f"Emitted schools dimension contract to {schools_contract}")

    _run_dimension_contract_quality(schools_contract, OUTPUT_DIR / "schools.parquet")


if __name__ == "__main__":
    main()
