"""Transform bronze georgia_milestones_end_of_course files into gold fact tables.

Source: Georgia Insights (GaDOE) — Georgia Milestones End-of-Course (EOC)
assessment results for high-school content areas (literature, algebra
courses, Biology, US History, etc.). Each school year publishes up to three
administrations — Winter (GaDOE's Winter Main window, late November to early
January), Spring (Spring Main, late April to late May), Full-Year
(titled "Fall, Winter, Spring", but its counts equal winter + spring
exactly; no fall file is published) — each at three detail levels
(state, system/district, school). Bronze ships 75 files spanning Winter 2014
through Full-Year 2025-2026 (gold years 2015-2026); there are no demographic
breakdowns anywhere in this bronze, so per data-cleaning-standards §5 the
``demographic`` column is omitted from gold.

Era routing is STRUCTURAL (zip member count / workbook sheet count), not
year-tag based. Four file shapes exist (bronze-data-structure.md "Excel
Sheet Structure", re-verified against all 72 files during authoring; the
three 2025-2026 files added 2026-10-24 are ``xlsx_multi_sheet`` with the
Era 9 column set):

- ``state_single_sheet`` — 6 state files 2014-2017: single sheet, subjects
  are ROWS in a ``Content Area`` column; ``header=1``.
- ``zip_per_subject`` — 12 School/System zips 2014-2017: one single-sheet
  workbook per subject; ``header=1`` per member, subject from the member
  filename.
- ``zip_multi_sheet_xlsx`` — Spring 2018 School/System zips wrapping a
  single multi-sheet xlsx; read like ``xlsx_multi_sheet``.
- ``xlsx_multi_sheet`` — every direct multi-sheet workbook (Winter 2017 —
  Full-Year 2025-2026): ``header=[1, 2]`` two-row header, subject from the
  sheet name.

All reads go through pandas with ``dtype=str`` + topic suppression markers
as ``na_values`` (the multi-sheet reader nulls the same markers right after
the read instead, see below; the shared ``read_bronze_file`` reads only the
first sheet of a workbook, so multi-sheet/zip reading uses a local helper —
the GeorgiaInsights precedent set by attendance_dashboard / ccrpi_*). Whole-sheet
Excel reads cannot drop records at parse time, so read-loss raw == parsed by
construction and no read-loss events are recorded.

Design decisions (each re-verified against bronze during authoring):

- **Year + administration come ONLY from the filename.** ``Winter YYYY`` →
  year = YYYY+1 (the Winter Main window, late November to early January,
  falls inside the school year ending the NEXT spring); ``Spring YYYY`` → YYYY;
  ``Full[ _-]Year YYYY1-YYYY2`` → YYYY2; ``Full_Year_YYYY`` → YYYY (the
  sheet titles spell out "Full Year 2020-2021 ... 2021"). The range form is
  matched before the single-year form so ``Full-Year-2024-2025`` cannot
  mis-parse as 2024. The 2025-2026 files (``2025-2026-EOC-<Level>-Level``)
  carry NO season token: the bare range maps to full_year, year 2026, only
  because every sheet's title row reads ``Full Year 2025-2026 (Fall,
  Winter, Spring) …`` — the reader verifies that and raises on a mismatch
  (counts are full-year sized too: state Algebra CC N 141,765 vs Spring
  2025's 121,904). GaDOE published no Winter-2025 or Spring-2026 file, so
  year 2026 holds full_year rows only.

- **administration is a fact categorical** (``winter`` / ``spring`` /
  ``full_year``), each kept as its own row keyed by
  (year, administration, geography, subject) exactly as published. The
  slices OVERLAP: a ``full_year`` row is that school year's ``winter`` and
  ``spring`` rows combined (num_tested = winter + spring on all 11,912
  full_year rows of 2022-2025 that have a seasonal row), so a count summed
  across administrations double-counts. Declared ``non_additive`` on
  ``administration`` (num_tested, num_sgp_received) and guarded by the
  ``full_year_num_tested_equals_winter_plus_spring`` quality check.

- **Subject labels normalize to one snake_case vocabulary.** Raw labels come
  from three places (sheet names, zip member filenames, the ``Content
  Area`` column in 2014-2017 state files) with heavy drift ("History",
  "U. S. History", "U S History", "United States History" are all
  us_history). The local ``SUBJECT_MAP`` covers every observed label and
  RAISES on anything unmapped; the shared ``apply_subject_normalization``
  runs as a §10a backstop. "Phys(ical) Science Gr8" (Full-Year 2020-2021's
  8th-grade-only administration) folds into ``physical_science`` — the
  metrics describe the same course content and the grade-aware sibling
  topics carry grade detail; the fold is documented in the contract.
  "Lit & Comp II" (2025-2026: Literature & Composition II, which replaced
  American Literature) maps to its own ``literature_and_composition_ii``,
  never to american_literature_and_composition; it reaches the subject
  ledger but no gold row (next bullets).

- **Percent columns ship 0-100 in every era** (re-verified per era) and are
  divided by 100 to the canonical 0-1 scale. Floating-point residue within
  1e-9 of the [0, 1] boundaries, on EITHER side, is snapped to the boundary:
  bronze stores sums like ``a + b - 100`` as ``-3.55e-15``, and the 2015
  (Winter 2014 / Spring 2015) workbooks store ``% Proficient Learner &
  Above`` as the complement ``100 - beginning - developing``, so a true 0
  arrives as e.g. ``1.78e-15`` (113 cells; displayed as ``0.0``). A real
  share is at least 1/num_tested (>= 7e-6 here), so nothing legitimate is
  snapped; real out-of-range values would still fail the contract range
  checks. ``avg_scale_score`` (140-820 EOC scale), ``scale_score_std_dev``
  and ``sgp_median`` (1-99 percentile rank, Float64 because 2025 bronze
  publishes half-point medians like 61.5) keep their natural scales.

- **Suppression → NULL, row kept.** Markers vary by era (``'--'``,
  ``'---'``, ``'     -----'``); all are nulled at read time (``na_values``,
  or the equivalent exact-match mask right after the multi-sheet read) plus
  an explicit post-read marker sweep. Through 2024-25 suppressed rows keep
  geography + ``num_tested`` (never suppressed then), so they survive the
  all-null-metric filter below.

- **Fully suppressed rows are dropped** (ledgered as
  ``fully_suppressed_row``, and counted in bronze rows): a row whose
  Number Tested is itself a suppression marker and whose every other
  metric is a marker or blank carries no data. The only such rows are the
  2025-2026 Literature & Composition II sheets — every cell ``'--'`` on all
  512 school, 198 system and 1 state rows — so year 2026 has no literature
  rows at all (american_literature_and_composition ends in 2025) and the
  ``subject`` values in gold are unchanged. GaDOE's 2025-26 EOC Score
  Interpretation Guide says the new ELA tests (first given in 2025-26)
  need cut scores set before scores are released in November 2026, which
  matches this release; re-check when GaDOE republishes the file. Keeping
  them would publish metric-less rows and break ``num_tested_never_null``.
  Detection needs the
  raw marker, which is why the multi-sheet reader nulls markers after the
  read rather than via ``na_values`` (identical result for every other
  cell; re-verified: 2015-2025 gold unchanged).

- **Footnote rows are filtered explicitly** (ledgered per file as
  ``footnote_row``): the observed set is the Lexile reading-status footnote
  (``^To achieve…`` / ``*To achieve…``), the Full-Year 2020-2021 COVID
  notes (``Note:…``, ``For more information…``, ``The EOG analysis…``,
  ``https://…``, ``*Only spring…``), and Spring 2015's ``Results for all
  students…`` placeholder members.

- **Rows whose EVERY metric (incl. num_tested) is blank are dropped**
  (ledgered as ``all_metric_columns_null``). These are template/footer
  residue, not data: the Spring-2024 and Full-Year-2023-2024 "Algebra CC"
  sheets are EMPTY templates (header-only at school/system level, one
  all-NaN state row) — which is why year=2024 has no algebra_cc rows (GaDOE
  has published combined Winter+Spring 2024 Algebra CC results elsewhere;
  ingesting them would need a bronze re-harvest) — and
  trailing spacer rows with no district code (e.g. the ``System Name = ' '``
  row ending ``System - Lit & Comp II`` in 2025-2026). The first populated
  Algebra CC data is Winter-2024 (year=2025, no SGP block) and Spring/Full-
  Year 2025 and Full-Year 2026 (with SGP).

- **Charter SYSTEM→CAMPUS promotion** (shared
  ``_charter_district_promotion`` module): 2015-2017 school-level rows
  report State/Commission Charter campuses under the umbrella SYSTEM codes
  782/783; they are rewritten to the 7-digit campus codes
  (district_code + school_code) the repo keys school rows on. Promotions
  are ledgered per year as manifest ``reclassified`` events.

- **Dedup tie-break**: each (year, administration, detail_level) is fed by
  exactly one bronze file and natural keys are unique within files, so
  dedup is purely defensive; ``sort_col="num_tested"`` would prefer a row
  with a reported count over a placeholder. ``assert_no_natural_key_
  collisions`` runs first (after promotion) so a promotion-induced or
  bronze-duplicate key with DIVERGENT metrics fails loudly instead of being
  silently resolved.

Natural key: (year, administration, detail_level via filename,
district_code, school_code, subject).

Known bronze quirks corrected in bronze-data-structure.md (Corrections
section): Standard Deviation already present in Winter-2021 (Era 5) files;
Winter-2024 Algebra CC has NO SGP block; Spring-2024 / Full-Year-2023-2024
Algebra CC sheets are empty templates; the "blank row 2" in Winter/Spring
2016 *School* workbooks does not exist (only the Winter 2016 *State* file
has it). The 2014-2016 legacy xls files truncate school names to 13-16
characters; names never enter the fact table (the schools dimension takes
them from the latest era).
"""

import io
import logging
import re
import zipfile
from pathlib import Path

import pandas as pd
import polars as pl

from src.etl.education.georgiainsights._charter_district_promotion import (
    promote_charter_system_to_campus_district,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import SUPPRESSION_VALUES, list_bronze_files
from src.utils.subjects import apply_subject_normalization
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    EDUCATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# =============================================================================
# Configuration
# =============================================================================

TOPIC = "georgia_milestones_end_of_course"
BRONZE_DIR = Path(
    "data/bronze/education/georgiainsights/georgia_milestones_end_of_course"
)
GOLD_DIR = Path("data/gold/education/georgia_milestones_end_of_course")

# =============================================================================
# Normalization maps
# =============================================================================

# Season token (from the filename) → administration categorical. Winter files
# carry a +1 year offset (the late-November-to-early-January Winter Main window
# belongs to the school year ending the next spring); the range Full-Year form
# must match before the single-year form.
ADMINISTRATION_MAP: dict[str, str] = {
    "Winter": "winter",
    "Spring": "spring",
    "Full Year": "full_year",
}

# Each entry: (pattern, season token, title-row check required). The last
# pattern is the 2025-2026 bare range (``2025-2026-EOC-School-Level.xlsx``),
# which carries NO season token: it maps to Full Year only after every sheet's
# title row confirms ``Full Year YYYY1-YYYY2`` (a filename-only rule would
# mislabel a future token-less Winter/Spring file). Anchored at ``^`` on a
# digit, so it cannot capture any season-tokened name, all of which start
# with Winter / Spring / Full; it is also tried last.
_ADMIN_FILENAME_PATTERNS: list[tuple[re.Pattern, str, bool]] = [
    (
        re.compile(r"Full[-_ ]Year[-_ ]?(\d{4})-(\d{4})", re.IGNORECASE),
        "Full Year",
        False,
    ),
    (re.compile(r"Full[-_ ]Year[-_ ]?(\d{4})", re.IGNORECASE), "Full Year", False),
    (re.compile(r"Winter[-_ ](\d{4})", re.IGNORECASE), "Winter", False),
    (re.compile(r"Spring[-_ ](\d{4})", re.IGNORECASE), "Spring", False),
    (re.compile(r"^(\d{4})-(\d{4})-EOC", re.IGNORECASE), "Full Year", True),
]

# Canonicalized subject key (lowercase, whitespace→underscore — produced by
# _canonical_subject after stripping detail-level prefixes / file suffixes /
# the Spring-2017 member-name marker) → canonical gold subject. Every key was
# observed in bronze (sheet names, zip member basenames, or Content Area
# column values across the 6 single-sheet state files); _canonical_subject
# RAISES on labels not covered here. Canonical values follow §16 / the shared
# subject vocabulary: full `_and_composition` forms, `us_history`,
# `economics_business_free_enterprise`. Curriculum-era distinct courses
# (coordinate_algebra / algebra_i / algebra_concepts_and_connections;
# geometry / analytic_geometry) stay distinct on purpose.
SUBJECT_MAP: dict[str, str] = {
    # 9th Grade Literature & Composition (2014-2020; discontinued after)
    "9th_grade_literature": "9th_grade_literature_and_composition",
    "9th_grade_literature_&_composition": "9th_grade_literature_and_composition",
    "9th_grade_literature_and_composition": "9th_grade_literature_and_composition",
    "ninth_grade_literature_&_composition": "9th_grade_literature_and_composition",
    # American Literature & Composition (all eras)
    "american_literature": "american_literature_and_composition",
    "american_literature_&_composition": "american_literature_and_composition",
    "american_literature_and_composition": "american_literature_and_composition",
    # Literature & Composition II (2025-2026 sheets "<Level> - Lit & Comp II"),
    # the course that replaced American Literature in the 2025-26 slate. Its
    # own canonical value, never folded into american_literature (curriculum-
    # era courses stay distinct). Every 2025-26 row is fully suppressed, so it
    # reaches the subject ledger but no gold row (see module docstring).
    "lit_&_comp_ii": "literature_and_composition_ii",
    # Algebra family — three DISTINCT courses across curriculum eras
    "coordinate_algebra": "coordinate_algebra",
    "algebra_i": "algebra_i",
    "algebra_cc": "algebra_concepts_and_connections",
    # Geometry family — two DISTINCT courses
    "analytic_geometry": "analytic_geometry",
    "geometry": "geometry",
    # Biology (all eras)
    "biology": "biology",
    # Physical Science. "Phys(ical) Science Gr8" is Full-Year 2020-2021's
    # 8th-grade-only administration of the same course — folded into
    # physical_science (see module docstring).
    "physical_science": "physical_science",
    "phys_science_gr8": "physical_science",
    "physical_science_gr8": "physical_science",
    # US History — the heaviest label drift in the topic
    "history": "us_history",
    "us_history": "us_history",
    "u_s_history": "us_history",
    "u._s._history": "us_history",
    "u.s._history": "us_history",
    "united_states_history": "us_history",
    # Economics (2014-2020; discontinued after)
    "economics": "economics_business_free_enterprise",
    "economics/business/free_enterprise": "economics_business_free_enterprise",
}

# =============================================================================
# Gold schema
# =============================================================================

METRIC_COLUMNS: list[str] = [
    "num_tested",
    "avg_scale_score",
    "scale_score_std_dev",
    "pct_beginning_learner",
    "pct_developing_learner",
    "pct_proficient_learner",
    "pct_distinguished_learner",
    "pct_developing_learner_or_above",
    "pct_proficient_learner_or_above",
    "pct_below_grade_level_lexile",
    "pct_grade_level_or_above_lexile",
    "num_sgp_received",
    "sgp_median",
    "pct_sgp_low_growth",
    "pct_sgp_typical_growth",
    "pct_sgp_high_growth",
    "enrolled_tested_rate",
]

STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "administration",
    "subject",
    *METRIC_COLUMNS,
]

# sgp_median is a 1-99 percentile rank but Float64 because 2025 bronze
# publishes half-point medians (61.5 etc. — 81 such values re-verified in
# Spring-2025 American Literature alone).
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "detail_level": pl.Utf8,
    "administration": pl.Utf8,
    "subject": pl.Utf8,
    "num_tested": pl.Int64,
    "avg_scale_score": pl.Float64,
    "scale_score_std_dev": pl.Float64,
    "pct_beginning_learner": pl.Float64,
    "pct_developing_learner": pl.Float64,
    "pct_proficient_learner": pl.Float64,
    "pct_distinguished_learner": pl.Float64,
    "pct_developing_learner_or_above": pl.Float64,
    "pct_proficient_learner_or_above": pl.Float64,
    "pct_below_grade_level_lexile": pl.Float64,
    "pct_grade_level_or_above_lexile": pl.Float64,
    "num_sgp_received": pl.Int64,
    "sgp_median": pl.Float64,
    "pct_sgp_low_growth": pl.Float64,
    "pct_sgp_typical_growth": pl.Float64,
    "pct_sgp_high_growth": pl.Float64,
    "enrolled_tested_rate": pl.Float64,
}

# Percent columns that are divided by 100 to the gold 0-1 scale. Score /
# count / percentile columns are excluded (natural scale preserved).
# enrolled_tested_rate is a 0-1 rate too (bronze ships 0-100) but lacks the
# pct_ prefix, so it is added explicitly.
_PCT_COLUMNS: set[str] = {c for c in METRIC_COLUMNS if c.startswith("pct_")} | {
    "enrolled_tested_rate"
}

# Snap floating-point residue around the [0, 1] boundaries, from either side
# (bronze stores spreadsheet sums like `a + b - 100` as e.g. -3.55e-15, and
# 2015 complements `100 - a - b` as e.g. 1.78e-15 for a true 0). Far below
# the smallest real share (1/num_tested); larger deviations still surface as
# real out-of-range values via the contract range checks.
_PCT_CLAMP_TOLERANCE = 1e-9

# Era-specific suppression markers on top of the shared set
# (bronze-data-structure.md §11): '--' (Era 4+ universal), '---'
# (Spring 2016 School), '     -----' (5 spaces + 5 dashes, Winter 2014 /
# Spring 2015).
_TOPIC_SUPPRESSION_VALUES: set[str] = SUPPRESSION_VALUES | {
    "--",
    "---",
    "     -----",
}

# Canonical bronze header (UPPERCASE, whitespace-collapsed — see
# _canonical_header) → gold column. Destinations starting with "_" are
# either intentional drops (names/RESA are dimension attributes) or
# intermediates (_compound_key, _subject_raw) resolved by the readers.
_HEADER_MAP: dict[str, str] = {
    "SYSTEM CODE": "district_code",
    "SCHOOL CODE": "school_code",
    "SYSTEM NAME": "_drop_name",
    "SCHOOL NAME": "_drop_name",
    "RESA": "_drop_resa",
    # 2015/2016 School workbooks: 7-digit Key = system(3) + school(4)
    "KEY": "_compound_key",
    # State files where subjects are rows; redundant column on modern state sheets
    "CONTENT AREA": "_subject_raw",
    # Number tested — Winter 2014 / Spring 2015 use bare "N " (trailing space)
    "N": "num_tested",
    "NUMBER TESTED": "num_tested",
    "MEAN SCALE SCORE": "avg_scale_score",
    # Spring 2015 System (era-unique), Winter 2021, and Spring 2022 onward
    "STANDARD DEVIATION": "scale_score_std_dev",
    "% BEGINNING LEARNER": "pct_beginning_learner",
    "% DEVELOPING LEARNER": "pct_developing_learner",
    "% PROFICIENT LEARNER": "pct_proficient_learner",
    "% DISTINGUISHED LEARNER": "pct_distinguished_learner",
    "% DEVELOPING LEARNER & ABOVE": "pct_developing_learner_or_above",
    "% PROFICIENT LEARNER & ABOVE": "pct_proficient_learner_or_above",
    # Reading Status sub-headers — per-course Lexile thresholds (1050L for
    # 9th Grade Lit, 1185L for American Lit in every year it is reported;
    # both flatten into one
    # column pair, threshold documented in the contract)
    "% BELOW GRADE LEVEL (LEXILE < 1050L)": "pct_below_grade_level_lexile",
    "% BELOW GRADE LEVEL (LEXILE < 1185L)": "pct_below_grade_level_lexile",
    "% GRADE LEVEL OR ABOVE (LEXILE ≥ 1050L)": "pct_grade_level_or_above_lexile",
    "% GRADE LEVEL OR ABOVE (LEXILE ≥ 1185L)": "pct_grade_level_or_above_lexile",
    # COVID participation column — Full-Year 2020-2021 only
    "PERCENT OF ENROLLED STUDENTS TESTED": "enrolled_tested_rate",
    # SGP sub-headers — populated data exists from year=2025 on
    "NUMBER RECEIVED SGP": "num_sgp_received",
    "SGP MEDIAN": "sgp_median",
    "% SGP LOW GROWTH": "pct_sgp_low_growth",
    "% SGP TYPICAL GROWTH": "pct_sgp_typical_growth",
    "% SGP HIGH GROWTH": "pct_sgp_high_growth",
}

_DROP_DESTINATIONS: set[str] = {"_drop_name", "_drop_resa"}

# Columns a frame may legitimately carry after rename. Anything else means a
# new/unknown bronze header — fail loudly rather than silently dropping data.
_ALLOWED_POST_RENAME: set[str] = set(METRIC_COLUMNS) | {
    "district_code",
    "school_code",
    "_compound_key",
    "_subject_raw",
}

# Footnote / footer-row prefixes observed across all 75 files (full-file scan
# during authoring, re-checked on the 2025-2026 files, whose only footer is
# the "^To achieve…" Lexile note; see module docstring). Matched with
# str.starts_with against every string column. Conservative: none of these
# can be a real district/school name or Content Area value.
_FOOTNOTE_PREFIXES: tuple[str, ...] = (
    "^",
    "Note:",
    "*To achieve",
    "*Only spring",
    "Results for all students",
    "For more information",
    "The EOG analysis",
    "https://",
)


# =============================================================================
# Filename parsing
# =============================================================================


def _parse_filename(filename: str) -> tuple[int, str, str, str, str | None]:
    """Extract (year, administration, detail_level, season_token, title_prefix).

    Year semantics (bronze-data-structure.md §1): Winter YYYY → YYYY + 1
    (the school year that ends the NEXT spring); Spring YYYY → YYYY;
    Full-Year range and the token-less 2025-2026 range → the end year;
    Full_Year_YYYY → YYYY. Detail level comes from the School/System/State
    token present in every filename. ``title_prefix`` is the text every
    sheet's title row must start with (``"Full Year 2025-2026"``) for a
    token-less file, else None — the reader raises on a mismatch.
    """
    season = None
    year = None
    title_prefix = None
    for pattern, token, needs_title_check in _ADMIN_FILENAME_PATTERNS:
        match = pattern.search(filename)
        if match:
            season = token
            if token == "Winter":
                year = int(match.group(1)) + 1
            elif len(match.groups()) == 2:
                year = int(match.group(2))
            else:
                year = int(match.group(1))
            if needs_title_check:
                title_prefix = f"Full Year {match.group(1)}-{match.group(2)}"
            break
    if season is None or year is None:
        raise ValueError(f"Cannot parse administration/year from {filename!r}")

    lower = filename.lower()
    if "school" in lower:
        detail = "school"
    elif "system" in lower:
        detail = "district"
    elif "state" in lower:
        detail = "state"
    else:
        raise ValueError(f"Cannot parse detail level from {filename!r}")

    return year, ADMINISTRATION_MAP[season], detail, season, title_prefix


# =============================================================================
# Subject + header canonicalization
# =============================================================================


def _canonical_subject(raw: str, *, context: str) -> str:
    """Normalize a raw subject label to the canonical gold value.

    Accepts sheet names ("School - Algebra CC"), zip member basenames
    ("U S History_System.xlsx", "Spring 2017 EOC - School Level -
    Biology.xlsx"), and Content Area column values ("U. S. History").
    Raises on anything not covered by SUBJECT_MAP so new labels cannot
    silently produce wrong subjects.
    """
    s = str(raw).strip()
    # Detail-level prefix used by sheet names and 2014-2015 member names.
    for prefix in ("School -", "System -", "State -"):
        if s.startswith(prefix):
            s = s[len(prefix) :].strip()
            break
    # File suffixes on zip member basenames (longest first).
    for suffix in (
        "_School.xlsx",
        "_System.xlsx",
        "_School.xls",
        "_System.xls",
        ".xlsx",
        ".xls",
    ):
        if s.endswith(suffix):
            s = s[: -len(suffix)].strip()
            break
    # Spring 2017 members: "Spring 2017 EOC - School Level - <subject>".
    for marker in ("EOC - School Level - ", "EOC - System Level - "):
        if marker in s:
            s = s.split(marker, 1)[1].strip()
            break
    key = re.sub(r"\s+", "_", s.lower().strip())
    subject = SUBJECT_MAP.get(key)
    if subject is None:
        raise ValueError(
            f"{context}: unmapped subject label {raw!r} (key {key!r}). "
            f"Add it to SUBJECT_MAP."
        )
    return subject


def _canonical_header(name: object) -> str:
    """Canonicalize a bronze header for _HEADER_MAP lookup.

    Handles the two-row-header MultiIndex tuples pandas produces for
    ``header=[1, 2]`` reads: the sub-header (row 2) carries the real metric
    name under the merged "Reading Status*/^" and "SGP " parents, so a
    non-empty sub-header wins; pandas' "Unnamed: N_level_1" placeholders
    count as empty. Scalar headers are uppercased with whitespace runs
    (including embedded newlines like "Number\\nTested") collapsed and the
    footnote daggers (* ^) on parents are irrelevant because parents only
    survive when the sub-header is empty.
    """
    if isinstance(name, tuple):
        parent = "" if name[0] is None or pd.isna(name[0]) else str(name[0])
        sub = ""
        if len(name) > 1 and name[1] is not None and not pd.isna(name[1]):
            sub = str(name[1])
        if sub.startswith("Unnamed:"):
            sub = ""
        if parent.startswith("Unnamed:"):
            parent = ""
        name = sub if sub else parent
    s = str(name).replace("\n", " ").replace("\r", " ")
    return " ".join(s.split()).strip().upper()


# =============================================================================
# Frame-level helpers
# =============================================================================


def _frame_from_pandas(pdf: pd.DataFrame, *, context: str) -> pl.DataFrame:
    """Convert a raw pandas read into a renamed polars frame.

    Steps: drop all-NaN columns (trailing unnamed/None columns, and the
    duplicate forward-filled MultiIndex tails on state sheets) BEFORE header
    canonicalization so duplicates cannot collide; canonicalize headers;
    rename via _HEADER_MAP (dropping name/RESA dimension attributes); drop
    fully-null rows (blank spacers); raise on any unknown surviving header.
    """
    non_empty = [c for c in pdf.columns if not pdf[c].isna().all()]
    pdf = pdf.loc[:, non_empty]
    pdf.columns = [_canonical_header(c) for c in pdf.columns]

    df = pl.from_pandas(pdf)
    # Empty template sheets (2024 Algebra CC) reduce to a 0x0 frame here;
    # all_horizontal needs at least one column, so guard the spacer filter.
    if df.width and df.height:
        df = df.filter(~pl.all_horizontal(pl.all().is_null()))

    rename = {
        c: _HEADER_MAP[c]
        for c in df.columns
        if c in _HEADER_MAP and _HEADER_MAP[c] not in _DROP_DESTINATIONS
    }
    drop = [
        c
        for c in df.columns
        if c in _HEADER_MAP and _HEADER_MAP[c] in _DROP_DESTINATIONS
    ]
    df = df.rename(rename)
    if drop:
        df = df.drop(drop)

    unknown = [c for c in df.columns if c not in _ALLOWED_POST_RENAME]
    if unknown:
        raise ValueError(
            f"{context}: unknown bronze header(s) {unknown} — extend "
            f"_HEADER_MAP (silent drops hide data loss)."
        )
    return df


def _null_markers_drop_fully_suppressed(
    pdf: pd.DataFrame,
) -> tuple[pd.DataFrame, int]:
    """Null suppression markers; drop rows published with EVERY metric suppressed.

    Equivalent to passing ``_TOPIC_SUPPRESSION_VALUES`` as read-time
    ``na_values`` (exact-match markers -> NaN in every column), but sees the
    markers first: a row whose tested count is itself a marker and whose
    every other metric is a marker or blank carries no data at all — the
    2025-2026 Literature & Composition II rows (all ``'--'``, Number Tested
    included). Those are counted and dropped here, so the caller can ledger
    them apart from blank template/spacer residue (which has no marker).
    Through 2024-25 the source never suppressed Number Tested, so this drops
    nothing in any earlier file.
    """
    # Positional (numpy) masks: header tuples can repeat or hold NaN, so no
    # label alignment is relied on.
    is_marker = pdf.isin(list(_TOPIC_SUPPRESSION_VALUES)).to_numpy()
    masked = pdf.mask(is_marker)
    dest = [_HEADER_MAP.get(_canonical_header(c)) for c in pdf.columns]
    metric_pos = [i for i, d in enumerate(dest) if d in METRIC_COLUMNS]
    tested_pos = [i for i, d in enumerate(dest) if d == "num_tested"]
    if not tested_pos:
        return masked, 0
    tested_suppressed = is_marker[:, tested_pos].all(axis=1)
    no_metric_left = masked.isna().to_numpy()[:, metric_pos].all(axis=1)
    fully_suppressed = tested_suppressed & no_metric_left
    return masked.loc[~fully_suppressed], int(fully_suppressed.sum())


def _filter_footnote_rows(df: pl.DataFrame) -> tuple[pl.DataFrame, int]:
    """Drop rows where ANY string column starts with a footnote prefix.

    Applied BEFORE ID formatting / subject mapping so footer text landing in
    the first column (System Code / Content Area) cannot masquerade as a
    district code or trip the unmapped-subject guard.
    """
    str_cols = [c for c in df.columns if df.schema[c] == pl.Utf8]
    if not str_cols or df.height == 0:
        return df, 0
    pred = None
    for c in str_cols:
        for prefix in _FOOTNOTE_PREFIXES:
            p = pl.col(c).str.starts_with(prefix).fill_null(False)
            pred = p if pred is None else pred | p
    filtered = df.filter(~pred)
    return filtered, df.height - filtered.height


def _split_compound_key(df: pl.DataFrame) -> pl.DataFrame:
    """Split the 2015/2016 School ``Key`` (system*10000 + school) column.

    7-digit int like 6010103 → district_code "601" + school_code "0103".
    """
    if "_compound_key" not in df.columns:
        return df
    padded = (
        pl.col("_compound_key")
        .cast(pl.Utf8, strict=False)
        .str.replace(r"\.0$", "")
        .str.zfill(7)
    )
    return df.with_columns(
        padded.str.slice(0, 3).alias("district_code"),
        padded.str.slice(3, 4).alias("school_code"),
    ).drop("_compound_key")


def _format_ids(df: pl.DataFrame) -> pl.DataFrame:
    """Zero-pad district_code (3) / school_code (4) where present.

    Strips the trailing ".0" float-cast residue from the xls eras, then
    zfills — zfill never truncates, so 7-digit charter campus codes survive.
    Covers the Spring 2017 bare-int School Code quirk (103 → "0103").
    """
    exprs = []
    for col, width in (("district_code", 3), ("school_code", 4)):
        if col in df.columns:
            exprs.append(
                pl.col(col)
                .cast(pl.Utf8, strict=False)
                .str.replace(r"\.0$", "")
                .str.zfill(width)
                .alias(col)
            )
    return df.with_columns(exprs) if exprs else df


def _null_suppression_markers(df: pl.DataFrame) -> pl.DataFrame:
    """Null any residual suppression marker / blank in string metric columns.

    ``na_values`` at read time catches exact markers; this sweep adds the
    stripped-equality and whitespace-only cases for metric columns that are
    still Utf8 (the readers bypass read_bronze_file, so the shared marker
    handling does not apply).
    """
    markers = list(_TOPIC_SUPPRESSION_VALUES)
    exprs = []
    for col in METRIC_COLUMNS:
        if col in df.columns and df.schema[col] == pl.Utf8:
            stripped = pl.col(col).str.strip_chars()
            is_marker = stripped.is_in(markers) | (stripped == "")
            exprs.append(
                pl.when(is_marker).then(None).otherwise(pl.col(col)).alias(col)
            )
    return df.with_columns(exprs) if exprs else df


def _cast_metric_columns(df: pl.DataFrame) -> pl.DataFrame:
    """Cast metrics to TARGET_TYPES; scale percent columns to 0-1.

    ``strict=False`` so any remaining non-numeric string lands as NULL.
    Percent columns divide by 100 then snap residue within
    _PCT_CLAMP_TOLERANCE of the [0, 1] boundaries, from either side.
    """
    exprs = []
    for col in METRIC_COLUMNS:
        if col not in df.columns:
            continue
        if col in _PCT_COLUMNS:
            scaled = pl.col(col).cast(pl.Float64, strict=False) / 100.0
            # Residue is the publisher's own unrounded math (100 - a - b), so snap here,
            # two-sided: a true 0 arrives as +1.78e-15 (2015) as well as -3.55e-15.
            exprs.append(
                pl.when(scaled.abs() < _PCT_CLAMP_TOLERANCE)
                .then(0.0)
                .when((scaled - 1.0).abs() < _PCT_CLAMP_TOLERANCE)
                .then(1.0)
                .otherwise(scaled)
                .alias(col)
            )
        else:
            exprs.append(pl.col(col).cast(TARGET_TYPES[col], strict=False).alias(col))
    return df.with_columns(exprs) if exprs else df


def _annotate(
    df: pl.DataFrame, year: int, administration: str, detail_level: str
) -> pl.DataFrame:
    """Attach the year / administration / detail_level fact columns."""
    return df.with_columns(
        pl.lit(year).cast(pl.Int32).alias("year"),
        pl.lit(administration).alias("administration"),
        pl.lit(detail_level).alias("detail_level"),
    )


# =============================================================================
# Readers (one per structural file shape)
# =============================================================================


def _read_state_single_sheet(
    path: Path, year: int, administration: str, subject_ledger: dict[str, str]
) -> tuple[pl.DataFrame, int]:
    """Read a 2014-2017 state file: one sheet, one row per Content Area."""
    pdf = pd.read_excel(
        path,
        sheet_name=0,
        header=1,
        dtype=str,
        na_values=list(_TOPIC_SUPPRESSION_VALUES),
    )
    df = _frame_from_pandas(pdf, context=path.name)
    if "_subject_raw" not in df.columns:
        raise ValueError(f"{path.name}: state file lacks a 'Content Area' column")

    # Footnotes first so footer text cannot reach the subject map.
    df, n_footnotes = _filter_footnote_rows(df)

    raw_subjects = df["_subject_raw"].drop_nulls().unique().to_list()
    mapping = {raw: _canonical_subject(raw, context=path.name) for raw in raw_subjects}
    subject_ledger.update(mapping)
    df = (
        df.with_columns(
            pl.col("_subject_raw")
            .replace_strict(mapping, default=None)
            .alias("subject")
        )
        .drop("_subject_raw")
        .filter(pl.col("subject").is_not_null())
    )

    df = _null_suppression_markers(df)
    df = _cast_metric_columns(df)
    return _annotate(df, year, administration, "state"), n_footnotes


def _read_zip_per_subject(
    path: Path,
    year: int,
    administration: str,
    detail_level: str,
    subject_ledger: dict[str, str],
) -> tuple[pl.DataFrame, int]:
    """Read a 2014-2017 zip whose members are one single-sheet workbook each.

    Subject comes from the member basename (Winter_2016_EOC_School.zip nests
    members under a subdirectory — basename only). Single-row header
    (row 0 title, row 1 header).
    """
    frames: list[pl.DataFrame] = []
    n_footnotes = 0
    with zipfile.ZipFile(path) as zf:
        for member in zf.namelist():
            if member.endswith("/"):
                continue
            basename = member.rsplit("/", 1)[-1]
            subject = _canonical_subject(basename, context=f"{path.name}:{member}")
            subject_ledger[basename] = subject
            buf = zf.read(member)
            engine = "xlrd" if basename.lower().endswith(".xls") else "openpyxl"
            pdf = pd.read_excel(
                io.BytesIO(buf),
                sheet_name=0,
                engine=engine,
                header=1,
                dtype=str,
                na_values=list(_TOPIC_SUPPRESSION_VALUES),
            )
            df = _frame_from_pandas(pdf, context=f"{path.name}:{member}")
            df, n = _filter_footnote_rows(df)
            n_footnotes += n
            df = _split_compound_key(df)
            df = _format_ids(df)
            df = _null_suppression_markers(df)
            df = _cast_metric_columns(df)
            df = df.with_columns(pl.lit(subject).alias("subject"))
            frames.append(_annotate(df, year, administration, detail_level))

    if not frames:
        raise ValueError(f"{path.name}: no member workbooks in zip")
    # Members differ in column sets (Spring 2015 System has Standard
    # Deviation; school vs system shapes) — harmonize before concat.
    frames = harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES)
    return pl.concat(frames, how="vertical"), n_footnotes


def _read_multi_sheet_workbook(
    source: Path | io.BytesIO,
    *,
    filename: str,
    year: int,
    administration: str,
    detail_level: str,
    subject_ledger: dict[str, str],
    expected_title_prefix: str | None = None,
) -> tuple[pl.DataFrame, int, int]:
    """Read a Winter-2017+ multi-sheet workbook (two-row header layout).

    One sheet per subject (sheet name carries the label). ``header=[1, 2]``:
    row 1 is the main header, row 2 the sub-header that names the Reading
    Status / SGP columns (blank elsewhere — data always starts at row 3 in
    this era). State sheets carry a redundant ``Content Area`` column that
    is dropped in favor of the sheet name.

    ``expected_title_prefix`` (token-less 2025-2026 filenames only): every
    sheet's row-0 title must start with it (``"Full Year 2025-2026"``) or
    the read raises — the title is the only administration label such a
    file has. Returns (frame, footnote rows dropped, fully suppressed rows
    dropped).
    """
    xl = pd.ExcelFile(source)
    frames: list[pl.DataFrame] = []
    n_footnotes = 0
    n_fully_suppressed = 0
    for sheet_name in xl.sheet_names:
        context = f"{filename}:{sheet_name}"
        if expected_title_prefix is not None:
            title = xl.parse(sheet_name=sheet_name, header=None, nrows=1, dtype=str)
            title_text = str(title.iloc[0, 0]).strip() if title.size else ""
            if not title_text.startswith(expected_title_prefix):
                raise ValueError(
                    f"{context}: title row {title_text[:80]!r} does not start "
                    f"with {expected_title_prefix!r}; the filename carries no "
                    f"administration token, so the title must confirm it."
                )
        subject = _canonical_subject(sheet_name, context=context)
        subject_ledger[sheet_name] = subject
        # Markers are nulled after the read (not via na_values) so rows the
        # source published with every metric suppressed can be told apart
        # from blank template residue and ledgered separately.
        pdf = xl.parse(sheet_name=sheet_name, header=[1, 2], dtype=str)
        pdf, n_full = _null_markers_drop_fully_suppressed(pdf)
        n_fully_suppressed += n_full
        if n_full:
            logger.info(f"  {context}: {n_full} fully suppressed row(s)")
        df = _frame_from_pandas(pdf, context=context)
        df, n = _filter_footnote_rows(df)
        n_footnotes += n
        if n_full and df.height == 0:
            # Every data row was fully suppressed (2025-2026 Lit & Comp II):
            # skip the empty sheet, or the subject literal below would
            # broadcast into a phantom row on a zero-width state frame.
            continue
        if "_subject_raw" in df.columns:
            # Redundant with the sheet name on state sheets.
            df = df.drop("_subject_raw")
        df = _format_ids(df)
        df = _null_suppression_markers(df)
        df = _cast_metric_columns(df)
        df = df.with_columns(pl.lit(subject).alias("subject"))
        frames.append(_annotate(df, year, administration, detail_level))

    if not frames:
        raise ValueError(f"{filename}: no sheets read")
    frames = harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES)
    return pl.concat(frames, how="vertical"), n_footnotes, n_fully_suppressed


# =============================================================================
# File-level dispatch
# =============================================================================


def _detect_file_shape(path: Path) -> str:
    """Structural era detection (no filename year tags).

    - zip with one member → a wrapped multi-sheet xlsx (Spring 2018);
      zip with many members → one workbook per subject (2014-2017).
    - direct workbook with one sheet → state all-content-areas file
      (subjects are rows; only state files have a single sheet);
      multiple sheets → modern multi-sheet layout (two-row header).
    """
    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as zf:
            members = [m for m in zf.namelist() if not m.endswith("/")]
        return "zip_multi_sheet_xlsx" if len(members) == 1 else "zip_per_subject"
    n_sheets = len(pd.ExcelFile(path).sheet_names)
    return "state_single_sheet" if n_sheets == 1 else "xlsx_multi_sheet"


def _ledger_drops_and_filter_residue(
    df: pl.DataFrame,
    year: int,
    manifest: TransformManifest,
    *,
    n_footnotes: int,
    n_fully_suppressed: int,
) -> pl.DataFrame:
    """Ledger the reader's drops, then drop blank metric-less residue rows.

    Three distinct ``record_filtered`` reasons: ``footnote_row`` (footer
    text), ``fully_suppressed_row`` (published with every metric incl.
    Number Tested as a suppression marker — 2025-2026 Lit & Comp II), and
    ``all_metric_columns_null`` (rows whose metric cells are all blank, not
    suppressed: template/footer residue such as the empty 2024 Algebra CC
    sheets and trailing spacer rows).
    """
    if n_footnotes:
        manifest.record_filtered(year, n_footnotes, "footnote_row")
        logger.info(f"  Dropped {n_footnotes} footnote row(s)")
    if n_fully_suppressed:
        manifest.record_filtered(year, n_fully_suppressed, "fully_suppressed_row")
        logger.info(
            f"  Dropped {n_fully_suppressed} fully suppressed row(s): every "
            f"metric incl. Number Tested published as a suppression marker"
        )

    present_metrics = [m for m in METRIC_COLUMNS if m in df.columns]
    if not present_metrics:
        return df
    keep = pl.any_horizontal([pl.col(m).is_not_null() for m in present_metrics])
    before = df.height
    df = df.filter(keep)
    dropped = before - df.height
    if dropped:
        manifest.record_filtered(year, dropped, "all_metric_columns_null")
        logger.info(f"  Dropped {dropped} all-metric-null row(s)")
    return df


def transform_file(
    path: Path, manifest: TransformManifest, subject_ledger: dict[str, str]
) -> tuple[pl.DataFrame | None, str]:
    """Transform one bronze file; returns (frame, season_token).

    Whole-sheet Excel reads cannot drop records at parse time (read-loss
    raw == parsed by construction), so no read-loss events are recorded.
    Footnote rows, fully suppressed rows and all-metric-null residue are
    ledgered via record_filtered under distinct reasons.
    """
    year, administration, detail_level, season, title_prefix = _parse_filename(
        path.name
    )
    shape = _detect_file_shape(path)
    logger.info(
        f"{path.name}: year={year} admin={administration} "
        f"detail={detail_level} shape={shape}"
    )
    # Only the multi-sheet reader checks title rows; a token-less file of any
    # other shape would have its administration unconfirmed.
    if title_prefix is not None and shape != "xlsx_multi_sheet":
        raise ValueError(
            f"{path.name}: token-less filename needs a title-row check, which "
            f"only the multi-sheet reader performs (shape={shape})"
        )

    # Rows published with every metric suppressed (num_tested included) are
    # counted by the multi-sheet reader only; no other shape suppresses N.
    n_fully_suppressed = 0
    if shape == "state_single_sheet":
        if detail_level != "state":
            raise ValueError(f"{path.name}: single-sheet workbook is not state-level")
        df, n_footnotes = _read_state_single_sheet(
            path, year, administration, subject_ledger
        )
    elif shape == "zip_per_subject":
        df, n_footnotes = _read_zip_per_subject(
            path, year, administration, detail_level, subject_ledger
        )
    elif shape == "zip_multi_sheet_xlsx":
        with zipfile.ZipFile(path) as zf:
            members = [m for m in zf.namelist() if not m.endswith("/")]
            buf = zf.read(members[0])
        df, n_footnotes, n_fully_suppressed = _read_multi_sheet_workbook(
            io.BytesIO(buf),
            filename=f"{path.name}:{members[0]}",
            year=year,
            administration=administration,
            detail_level=detail_level,
            subject_ledger=subject_ledger,
        )
    else:
        df, n_footnotes, n_fully_suppressed = _read_multi_sheet_workbook(
            path,
            filename=path.name,
            year=year,
            administration=administration,
            detail_level=detail_level,
            subject_ledger=subject_ledger,
            expected_title_prefix=title_prefix,
        )

    # Fully suppressed rows are real published rows (unlike footnotes), so
    # they count as bronze and as filtered: bronze - gold stays explainable.
    n_bronze = df.height + n_fully_suppressed
    manifest.record_file(path, year, shape, n_bronze, df.columns)
    manifest.record_bronze(year, n_bronze)
    df = _ledger_drops_and_filter_residue(
        df,
        year,
        manifest,
        n_footnotes=n_footnotes,
        n_fully_suppressed=n_fully_suppressed,
    )

    if df.height == 0:
        logger.warning(f"{path.name}: no data rows after transform")
        return None, season
    return df, season


# =============================================================================
# Pipeline orchestration
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for georgia_milestones_end_of_course."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    subject_ledger: dict[str, str] = {}
    admin_tokens: list[str] = []
    frames: list[pl.DataFrame] = []

    # The shared extract_year_from_filename cannot express the Winter year
    # offset (Winter YYYY = school year ending YYYY+1) — _parse_filename owns
    # year + administration + detail-level parsing for this topic.
    for path in list_bronze_files(BRONZE_DIR, extensions=[".xls", ".xlsx", ".zip"]):
        df, season = transform_file(path, manifest, subject_ledger)
        admin_tokens.append(season)
        if df is not None and df.height > 0:
            frames.append(df)

    if not frames:
        raise RuntimeError("No bronze data transformed — check bronze directory")

    # Eras carry different column subsets (no SGP before 2025, no Standard
    # Deviation in most eras, enrolled_tested_rate only in Full-Year
    # 2020-2021); harmonize adds the missing columns as typed NULLs.
    frames = harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(frames, how="vertical")
    logger.info(f"Combined all frames: {combined.height:,} rows")

    # §10a backstop: the local SUBJECT_MAP already produces canonical values
    # (and raises on unmapped labels); this keeps the vocabulary aligned with
    # the shared cross-topic normalizer even if the local map drifts.
    combined = combined.with_columns(
        apply_subject_normalization("subject").alias("subject")
    )

    # Charter SYSTEM → CAMPUS district codes on school-level rows (2015-2017
    # bronze quirk; ledgered as manifest reclassified events). Runs before
    # the collision guard + dedup so any key collision the rewrite creates
    # is surfaced/resolved by the standard machinery. (2017 is the only year
    # carrying both representations, in disjoint administrations — no
    # collision in practice.)
    combined = promote_charter_system_to_campus_district(combined, manifest=manifest)

    # Pinned source-key repair (ledgered): the Spring 2017 Biology school
    # sheet keys Georgia Academy for the Blind (school 1894) under System
    # Code 7991895 — the Georgia School for the Deaf campus — while its own
    # School Name, the System-level file (7991894 N=4) and every other 2017
    # subject key it under 7991894. Re-key that one row so it joins the right
    # district; (7991894, 1894) exists in both dimensions.
    miskeyed = (
        (pl.col("year") == 2017)
        & (pl.col("administration") == "spring")
        & (pl.col("district_code") == "7991895")
        & (pl.col("school_code") == "1894")
    )
    n_miskeyed = combined.filter(miskeyed).height
    if n_miskeyed:
        manifest.record_reclassified(
            2017,
            n_miskeyed,
            "school_1894_rekeyed_from_7991895_to_7991894_bronze_miskey",
        )
        logger.warning(
            "Re-keyed %d Spring 2017 row(s) for school 1894 from district "
            "7991895 to 7991894 (bronze System Code mis-key).",
            n_miskeyed,
        )
        combined = combined.with_columns(
            pl.when(miskeyed)
            .then(pl.lit("7991894"))
            .otherwise(pl.col("district_code"))
            .alias("district_code")
        )

    # Guard BEFORE dedup: duplicate keys with DIVERGENT metrics mean an
    # alias/promotion bug and must fail loudly. detail_level is part of the
    # key because district aggregates share (year, district, admin, subject)
    # with their school rows once school_code is NULL-harmonized.
    natural_keys = [
        "year",
        "detail_level",
        "district_code",
        "school_code",
        "administration",
        "subject",
    ]
    assert_no_natural_key_collisions(combined, natural_keys, METRIC_COLUMNS)

    # Defensive dedup: each (year, administration, detail_level) comes from
    # exactly one bronze file and keys are unique within files (re-verified —
    # the guard above would have raised otherwise). sort_col="num_tested"
    # prefers a row with a reported count over a placeholder if a true
    # duplicate ever appears.
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=[
            "year",
            "district_code",
            "school_code",
            "administration",
            "subject",
        ],
        district_keys=["year", "district_code", "administration", "subject"],
        state_keys=["year", "administration", "subject"],
        sort_col="num_tested",
    )

    # Shared geography-nulling rules (validator reads the same config).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    validate_output(combined, required_non_null=["year", "detail_level"])

    # Manifest stats on the FINAL frame, then export.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)

    # Categorical ledgers: subject as the effective raw-label → canonical map
    # observed across sheet names / zip members / Content Area values;
    # administration as the season-token map (filename-derived vocabulary).
    manifest.record_categorical(
        column="subject",
        map_dict=dict(sorted(subject_ledger.items())),
        bronze_series=pl.Series("subject_raw", sorted(subject_ledger.keys())),
        gold_series=combined["subject"],
    )
    manifest.record_categorical(
        column="administration",
        map_dict=ADMINISTRATION_MAP,
        bronze_series=pl.Series("season", admin_tokens),
        gold_series=combined["administration"],
    )
    manifest.write(GOLD_DIR)

    # Known legitimate NULL spikes (warnings only): SGP metrics are null
    # outside Algebra CC (2025-2026) and American Lit (2025); Reading Status
    # is null outside literature subjects (none in 2026: Lit & Comp II is
    # fully suppressed); scale_score_std_dev is null outside
    # Spring-2015-System / Winter-2021 / 2022+; enrolled_tested_rate is null
    # outside Full-Year 2020-2021.
    spike = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike.status == "warning":
        for detail in spike.details or []:
            logger.warning(f"NULL rate spike: {detail}")

    year_min = int(combined["year"].min())
    year_max = int(combined["year"].max())

    write_data_dictionary(
        version="1.1.0",
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Georgia Milestones End-of-Course (EOC) assessment results for "
            "high-school core content areas, published for each of up to "
            "three administrations per school year (Winter, Spring, and the "
            "Full-Year total, which equals winter plus spring wherever those "
            "are published) at the state, "
            "district/system, and school level. Core metrics are the count "
            "of students tested, the mean scale score, and the share of "
            "students at each of the four achievement levels (Beginning, "
            "Developing, Proficient, Distinguished Learner) plus the two "
            "cumulative shares. Literature subjects add a Reading Status "
            "split against a per-course Lexile threshold (9th Grade "
            "Literature 1050L through 2020; American Literature 1185L). "
            "Student Growth Percentile (SGP) metrics appear in the source "
            "layout from Spring 2024 but carry data only from the 2024-2025 "
            "school year (Algebra: Concepts & Connections in 2025 and 2026; "
            "American Literature in 2025). Full-Year 2020-2021 uniquely "
            "includes enrolled_tested_rate, reflecting COVID-era "
            "participation drops. The 2025-2026 school year has only the "
            "Full-Year administration, and its literature course (Literature "
            "& Composition II) was published with every value suppressed, so "
            "2026 covers Algebra: Concepts & Connections, Biology and US "
            "History only. That matches GaDOE's 2025-26 EOC Score "
            "Interpretation Guide, which lists Literature and Composition II "
            "as the English Language Arts EOC and says the new English "
            "Language Arts tests, aligned to the new Georgia K-12 English "
            "Language Arts Standards and given for the first time in "
            "2025-26, need technical work including setting achievement "
            "expectations (cut scores) before student scores are released "
            "in November 2026."
        ),
        title="Georgia Milestones End-of-Course (EOC) Results",
        summary=(
            "Georgia Milestones high-school end-of-course test results by "
            "school, district, and subject, 2015-2026."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "description": (
                    "Ending calendar year of the school year (e.g., 2024 = "
                    "school year 2023-2024). Winter administrations are "
                    "stored under the school year they fall inside: Winter "
                    "2014 EOC (tested in the winter of 2014-15) belongs to "
                    "school year 2014-2015, stored as year=2015."
                ),
                "nullable": False,
                "example": 2024,
            },
            {
                "name": "district_code",
                "type": "string",
                "description": (
                    "3-digit GOSA district/system code (FK to districts "
                    "dimension). School-level rows for State/Commission "
                    "Charter campuses use the 7-digit campus code (system "
                    "782/783 + school code) — 2015-2017 bronze published "
                    "those rows under the bare system code and they are "
                    "promoted here. NULL for state-level rows."
                ),
                "nullable": True,
                "example": "601",
            },
            {
                "name": "school_code",
                "type": "string",
                "description": (
                    "4-digit GOSA school code (FK to schools dimension, "
                    "composite with district_code). NULL for district- and "
                    "state-level rows."
                ),
                "nullable": True,
                "example": "0103",
            },
            {
                "name": "administration",
                "type": "string",
                "description": (
                    "Which of the three publications a row comes from: "
                    "winter = GaDOE's Winter Main administration (late "
                    "November to early January), spring = the Spring Main "
                    "administration (late April to late May), full_year = "
                    "the school year's winter and spring rows combined: on "
                    "every full_year row of 2022-2025 num_tested equals "
                    "winter + spring exactly. GaDOE titles the full-year "
                    "files 'Fall, Winter, Spring' but publishes no fall "
                    "file, so any fall testing (its August-November monthly "
                    "windows) is either inside the winter rows or not in "
                    "these files. Winter and spring are both "
                    "main EOC test windows (GaDOE also runs a summer window "
                    "and monthly ones): the EOC is a course's final exam, "
                    "taken when the course ends, and winter holds 15-28% of "
                    "a full year's state test-takers in 2024-2025 (2025 "
                    "Biology: 35,256 of 137,860). Because full_year "
                    "overlaps the other two, compare like with like and "
                    "never add full_year to them. Year "
                    "2021 has full_year rows only, and 2015-2020 have no "
                    "full_year rows. Year 2026 has full_year rows only (GaDOE "
                    "published no Winter 2025 or Spring 2026 file), so "
                    "winter and spring series end in 2025."
                ),
                "short_description": (
                    "Which test window the row covers: winter (late November "
                    "to early January), spring (late April to late May), or "
                    "the full-year total (winter plus spring where those are "
                    "published)."
                ),
                "nullable": False,
                "example": "spring",
                "validValues": ["winter", "spring", "full_year"],
            },
            {
                "name": "subject",
                "type": "string",
                "description": (
                    "Snake-case EOC content area. The tested slate changed "
                    "over time: 8-10 subjects through 2020 (incl. 9th Grade "
                    "Literature, Physical Science, Economics, two algebra "
                    "and two geometry courses); 5 standard subjects in "
                    "2021-2023 (gold year 2021 also carries the folded "
                    "one-off Full-Year 2020-2021 8th-grade Physical Science "
                    "administration as physical_science, so it shows 6 "
                    "values); 3 in 2024 (american_literature_and_composition, "
                    "biology, us_history — the 2024 Algebra: Concepts & "
                    "Connections sheets are empty templates); the 4-subject "
                    "slate (adding algebra_concepts_and_connections) in 2025; "
                    "and 3 in 2026 (algebra_concepts_and_connections, "
                    "biology, us_history). In 2025-26 Literature & "
                    "Composition II replaced American Literature & "
                    "Composition as the literature test, but GaDOE published "
                    "it with every value suppressed (tested count included) "
                    "at every level (scores for the new English Language "
                    "Arts tests are due in November 2026; see the dataset "
                    "description), so it has no gold rows; "
                    "american_literature_and_composition has no rows after "
                    "2025, and 2026 has no literature results."
                ),
                "short_description": (
                    "The high-school course tested (e.g. biology, us_history, "
                    "american_literature_and_composition)."
                ),
                "nullable": False,
                "example": "biology",
            },
            {
                "name": "num_tested",
                "unit": "count",
                "metric_component": "denominator",
                "type": "int64",
                "description": (
                    "Number of students tested. Non-null on every row: the "
                    "source never suppressed it through 2024-25, and the "
                    "2025-26 Literature & Composition II rows, where it is "
                    "suppressed along with every other value, are dropped "
                    "because they carry no data."
                ),
                "nullable": True,
                "example": 132,
            },
            {
                "name": "avg_scale_score",
                "unit": "score",
                "key_metric": True,
                "value_min": 140,
                "value_max": 820,
                "type": "float64",
                "description": (
                    "Mean scale score on the Georgia Milestones EOC scale. "
                    "Reported scores span roughly 400-650; the contract "
                    "enforces the full published EOC scale range of 140-820 "
                    "(per-course bounds differ; Biology spans the full "
                    "range per the GaDOE EOC Score Interpretation Guide). "
                    "Preserved on its natural scale."
                ),
                "short_description": (
                    "Average end-of-course scale score (about 400-650 in "
                    "practice); higher means stronger performance."
                ),
                "nullable": True,
                "example": 525.3,
            },
            {
                "name": "scale_score_std_dev",
                "type": "float64",
                "description": (
                    "Standard deviation of the scale scores — a dispersion "
                    "measure, NOT a bounded score. Units are scale-score "
                    "points; the value is always >= 0. Exempt from unit/range "
                    "checks (it has no fixed upper bound). Published only by "
                    "Spring 2015 system-level files, Winter 2021 files, and "
                    "every file from Spring 2022 onward; NULL elsewhere."
                ),
                "nullable": True,
                "example": 57.4,
            },
            {
                "name": "pct_beginning_learner",
                "unit": "proportion",
                "type": "float64",
                "description": (
                    "Share of tested students at the Beginning Learner "
                    "level (0-1 scale; bronze 0-100 divided by 100)."
                ),
                "nullable": True,
                "example": 0.2113,
            },
            {
                "name": "pct_developing_learner",
                "unit": "proportion",
                "type": "float64",
                "description": "Share at Developing Learner (0-1 scale).",
                "nullable": True,
                "example": 0.3333,
            },
            {
                "name": "pct_proficient_learner",
                "unit": "proportion",
                "type": "float64",
                "description": "Share at Proficient Learner (0-1 scale).",
                "nullable": True,
                "example": 0.3525,
            },
            {
                "name": "pct_distinguished_learner",
                "unit": "proportion",
                "type": "float64",
                "description": "Share at Distinguished Learner (0-1 scale).",
                "nullable": True,
                "example": 0.1026,
            },
            {
                "name": "pct_developing_learner_or_above",
                "unit": "proportion",
                "type": "float64",
                "description": (
                    "Share at Developing Learner or higher (= developing + "
                    "proficient + distinguished). Published by the source "
                    "and preserved verbatim rather than re-derived."
                ),
                "nullable": True,
                "example": 0.7885,
            },
            {
                "name": "pct_proficient_learner_or_above",
                "unit": "proportion",
                "type": "float64",
                "description": (
                    "Share at Proficient Learner or higher (= proficient + "
                    "distinguished). Published by the source and preserved "
                    "verbatim."
                ),
                "nullable": True,
                "example": 0.4551,
            },
            {
                "name": "pct_below_grade_level_lexile",
                "unit": "proportion",
                "type": "float64",
                "description": (
                    "Reading Status: share of tested students reading below "
                    "the course's Lexile threshold. Populated only for "
                    "literature subjects. The threshold is per course, not "
                    "per year: 9th Grade Literature uses 1050L (reported "
                    "2018-2020, discontinued after) and American Literature "
                    "uses 1185L in every year it is reported (2018 onward — "
                    "every American Literature sheet from Winter 2017 on is "
                    "labelled 1185L in its sub-header; only the 9th Grade "
                    "Literature sheets carry 1050L)."
                ),
                "nullable": True,
                "example": 0.3397,
            },
            {
                "name": "pct_grade_level_or_above_lexile",
                "unit": "proportion",
                "type": "float64",
                "description": (
                    "Reading Status: share reading at or above the Lexile "
                    "threshold; complement of pct_below_grade_level_lexile. "
                    "Populated only for literature subjects."
                ),
                "nullable": True,
                "example": 0.6603,
            },
            {
                "name": "num_sgp_received",
                "unit": "count",
                "type": "int64",
                "description": (
                    "Number of tested students who received a Student "
                    "Growth Percentile. SGP columns exist in the source "
                    "layout from Spring 2024, but the 2024 Algebra CC "
                    "sheets are empty templates — populated data starts "
                    "with the 2024-2025 school year (year=2025) for "
                    "algebra_concepts_and_connections (2025-2026) and "
                    "american_literature_and_composition (2025 only; 2026 "
                    "SGP is Algebra: Concepts & Connections only). NULL "
                    "elsewhere."
                ),
                "nullable": True,
                "example": 143,
            },
            {
                "name": "sgp_median",
                "unit": "percentile",
                "value_min": 1,
                "value_max": 99,
                "type": "float64",
                "description": (
                    "Median Student Growth Percentile (1-99 percentile "
                    "rank, preserved on its natural scale per "
                    "data-cleaning-standards §4). Float64 because 2025 and "
                    "2026 bronze publish half-point medians (e.g. 61.5). "
                    "Published for Algebra: Concepts & Connections "
                    "(2025-2026) and American Literature (2025)."
                ),
                "nullable": True,
                "example": 52.0,
            },
            {
                "name": "pct_sgp_low_growth",
                "unit": "proportion",
                "type": "float64",
                "description": (
                    "Share of SGP-scored students in the Low Growth band (0-1 scale)."
                ),
                "nullable": True,
                "example": 0.3287,
            },
            {
                "name": "pct_sgp_typical_growth",
                "unit": "proportion",
                "type": "float64",
                "description": "Share in the Typical Growth band (0-1 scale).",
                "nullable": True,
                "example": 0.3217,
            },
            {
                "name": "pct_sgp_high_growth",
                "unit": "proportion",
                "type": "float64",
                "description": "Share in the High Growth band (0-1 scale).",
                "nullable": True,
                "example": 0.3497,
            },
            {
                "name": "enrolled_tested_rate",
                "unit": "proportion",
                "type": "float64",
                "description": (
                    "Share of enrolled students who actually tested. "
                    "Published ONLY by the Full-Year 2020-2021 files (COVID "
                    "participation year); NULL for every other "
                    "administration."
                ),
                "nullable": True,
                "example": 0.9912,
            },
        ],
        source=(
            "Georgia Insights (GaDOE) — Georgia Milestones End-of-Course Assessment"
        ),
        source_url="https://georgiainsights.gadoe.org/data-downloads/",
        update_frequency="annual",
        year_range=(year_min, year_max),
        partitioned_by=["year"],
        quality_checks=[
            {
                "name": "suppression_is_atomic",
                "description": (
                    "The source blanks Mean Scale Score and all six achievement shares "
                    "together, so the seven core fields are all-or-none on every row "
                    "(0 mixed rows of 97,312). A column shift or partially mapped "
                    "header in a future era would surface here first. "
                    "scale_score_std_dev and enrolled_tested_rate are excluded - both "
                    "are legitimately published on suppressed rows."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE (avg_scale_score IS NULL) <> "
                    "(pct_beginning_learner IS NULL) OR (avg_scale_score IS NULL) <> "
                    "(pct_developing_learner IS NULL) OR (avg_scale_score IS NULL) <> "
                    "(pct_proficient_learner IS NULL) OR (avg_scale_score IS NULL) <> "
                    "(pct_distinguished_learner IS NULL) OR (avg_scale_score IS NULL) "
                    "<> (pct_developing_learner_or_above IS NULL) OR (avg_scale_score "
                    "IS NULL) <> (pct_proficient_learner_or_above IS NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "sgp_median_requires_sgp_count",
                "description": (
                    "sgp_median is never published without num_sgp_received (the "
                    "reverse - count present, median suppressed - is legitimate, 474 "
                    "rows)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE sgp_median IS NOT NULL "
                    "AND num_sgp_received IS NULL"
                ),
                "mustBe": 0,
            },
            {
                "name": "lexile_pair_co_null",
                "description": (
                    "The Reading Status pair is published together: "
                    "pct_below_grade_level_lexile and pct_grade_level_or_above_lexile "
                    "are both NULL or both present on every row."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE (pct_below_grade_level_lexile "
                    "IS NULL) <> (pct_grade_level_or_above_lexile IS NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "sgp_block_co_null",
                "description": (
                    "sgp_median and the three SGP growth bands are all-or-none on "
                    "every row (0 or 4 values)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE (sgp_median IS NULL) <> "
                    "(pct_sgp_low_growth IS NULL) OR (sgp_median IS NULL) <> "
                    "(pct_sgp_typical_growth IS NULL) OR (sgp_median IS NULL) <> "
                    "(pct_sgp_high_growth IS NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "lexile_metrics_only_2018_onward",
                "description": (
                    "Reading Status (Lexile) metrics are published from 2018 only."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year < 2018 AND "
                    "(pct_below_grade_level_lexile IS NOT NULL "
                    "OR pct_grade_level_or_above_lexile IS NOT NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "sgp_metrics_only_2025_onward",
                "description": (
                    "SGP metrics (count, median, three bands) are published from 2025 "
                    "only."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year < 2025 AND "
                    "(num_sgp_received IS NOT NULL OR sgp_median IS NOT NULL OR "
                    "pct_sgp_low_growth IS NOT NULL OR pct_sgp_typical_growth IS NOT "
                    "NULL OR pct_sgp_high_growth IS NOT NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "std_dev_scope_2015_spring_district_or_2022_onward",
                "description": (
                    "scale_score_std_dev is published only on 2015 spring district "
                    "rows and from 2022 onward (the documented era scope)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE scale_score_std_dev IS NOT "
                    "NULL AND NOT (year >= 2022 OR (year = 2015 AND administration = "
                    "'spring' AND district_code IS NOT NULL AND school_code IS NULL))"
                ),
                "mustBe": 0,
            },
            {
                "name": "achievement_levels_sum_to_one",
                "description": (
                    "The four mutually exclusive achievement levels "
                    "(Beginning, Developing, Proficient, Distinguished) "
                    "partition the tested population and sum to 1.0 "
                    "(+/-0.02 rounding tolerance) wherever all four are "
                    "present."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "pct_beginning_learner IS NOT NULL "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND ABS(pct_beginning_learner + pct_developing_learner "
                    "+ pct_proficient_learner + pct_distinguished_learner "
                    "- 1.0) > 0.02"
                ),
                "mustBe": 0,
            },
            {
                "name": "developing_or_above_consistent_with_components",
                "description": (
                    "The published cumulative pct_developing_learner_or_above "
                    "equals developing + proficient + distinguished "
                    "(+/-0.02) wherever all are present."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "pct_developing_learner_or_above IS NOT NULL "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND ABS(pct_developing_learner_or_above - "
                    "(pct_developing_learner + pct_proficient_learner + "
                    "pct_distinguished_learner)) > 0.02"
                ),
                "mustBe": 0,
            },
            {
                "name": "proficient_or_above_consistent_with_components",
                "description": (
                    "The published cumulative pct_proficient_learner_or_above "
                    "equals proficient + distinguished (+/-0.02) wherever "
                    "all are present."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "pct_proficient_learner_or_above IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND ABS(pct_proficient_learner_or_above - "
                    "(pct_proficient_learner + pct_distinguished_learner)) "
                    "> 0.02"
                ),
                "mustBe": 0,
            },
            {
                "name": "lexile_reading_status_complement",
                "description": (
                    "The Reading Status split (below vs at-or-above the "
                    "Lexile threshold) is a complement pair summing to 1.0 "
                    "(+/-0.02) wherever both are present."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "pct_below_grade_level_lexile IS NOT NULL "
                    "AND pct_grade_level_or_above_lexile IS NOT NULL "
                    "AND ABS(pct_below_grade_level_lexile "
                    "+ pct_grade_level_or_above_lexile - 1.0) > 0.02"
                ),
                "mustBe": 0,
            },
            {
                "name": "sgp_growth_bands_sum_to_one",
                "description": (
                    "The three SGP growth bands (Low, Typical, High) "
                    "partition the SGP-scored students and sum to 1.0 "
                    "(+/-0.02) wherever all three are present."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "pct_sgp_low_growth IS NOT NULL "
                    "AND pct_sgp_typical_growth IS NOT NULL "
                    "AND pct_sgp_high_growth IS NOT NULL "
                    "AND ABS(pct_sgp_low_growth + pct_sgp_typical_growth "
                    "+ pct_sgp_high_growth - 1.0) > 0.02"
                ),
                "mustBe": 0,
            },
            {
                "name": "lexile_metrics_only_on_literature_subjects",
                "description": (
                    "Reading Status (Lexile) metrics are published only for "
                    "the two literature courses."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "(pct_below_grade_level_lexile IS NOT NULL "
                    "OR pct_grade_level_or_above_lexile IS NOT NULL) "
                    "AND subject NOT IN "
                    "('9th_grade_literature_and_composition', "
                    "'american_literature_and_composition')"
                ),
                "mustBe": 0,
            },
            {
                "name": "sgp_metrics_only_on_sgp_subjects",
                "description": (
                    "SGP metrics are published only for Algebra: Concepts & "
                    "Connections and American Literature (first populated "
                    "data year=2025)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "(num_sgp_received IS NOT NULL OR sgp_median IS NOT NULL "
                    "OR pct_sgp_low_growth IS NOT NULL "
                    "OR pct_sgp_typical_growth IS NOT NULL "
                    "OR pct_sgp_high_growth IS NOT NULL) "
                    "AND subject NOT IN ('algebra_concepts_and_connections', "
                    "'american_literature_and_composition')"
                ),
                "mustBe": 0,
            },
            {
                "name": "enrolled_tested_rate_only_in_full_year_2021",
                "description": (
                    "enrolled_tested_rate is a COVID-era column published "
                    "only by the Full-Year 2020-2021 files."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "enrolled_tested_rate IS NOT NULL "
                    "AND NOT (administration = 'full_year' AND year = 2021)"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_tested_never_null",
                "description": (
                    "Every gold row carries num_tested. The source did not "
                    "suppress the tested count through 2024-25; rows with no "
                    "metric at all are dropped, whether blank template "
                    "residue or published fully suppressed (the 2025-26 "
                    "Literature & Composition II rows, tested count "
                    "included)."
                ),
                "dimension": "completeness",
                "query": ("SELECT COUNT(*) FROM {object} WHERE num_tested IS NULL"),
                "mustBe": 0,
            },
            {
                "name": "sgp_count_within_tested",
                "description": (
                    "num_sgp_received never exceeds num_tested — SGP "
                    "recipients are a subset of tested students. Verified "
                    "on all 4,702 SGP-bearing rows in bronze."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_sgp_received "
                    "IS NOT NULL AND num_tested IS NOT NULL AND "
                    "num_sgp_received > num_tested"
                ),
                "mustBe": 0,
            },
            {
                "name": "scale_score_std_dev_non_negative",
                "description": (
                    "scale_score_std_dev is a standard deviation (dispersion "
                    "of scale scores), so it is always >= 0 where present. "
                    "It is exempt from the bounded-score range check."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "scale_score_std_dev IS NOT NULL "
                    "AND scale_score_std_dev < 0"
                ),
                "mustBe": 0,
            },
            {
                "name": "full_year_num_tested_equals_winter_plus_spring",
                "description": (
                    "A full_year row is the school year's winter and spring "
                    "rows combined: its num_tested equals winter + spring for "
                    "the same (year, geography, subject) wherever a seasonal "
                    "row exists (all 11,912 such full_year rows, 2022-2025). "
                    "This is why administration is declared non_additive."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} f LEFT JOIN {object} w ON "
                    "w.administration = 'winter' AND w.year = f.year AND "
                    "w.subject = f.subject AND w.district_code IS NOT "
                    "DISTINCT FROM f.district_code AND w.school_code IS NOT "
                    "DISTINCT FROM f.school_code LEFT JOIN {object} s ON "
                    "s.administration = 'spring' AND s.year = f.year AND "
                    "s.subject = f.subject AND s.district_code IS NOT "
                    "DISTINCT FROM f.district_code AND s.school_code IS NOT "
                    "DISTINCT FROM f.school_code WHERE f.administration = "
                    "'full_year' AND (w.num_tested IS NOT NULL OR "
                    "s.num_tested IS NOT NULL) AND f.num_tested <> "
                    "COALESCE(w.num_tested, 0) + COALESCE(s.num_tested, 0)"
                ),
                "mustBe": 0,
            },
            {
                "name": "district_num_tested_equals_sum_of_schools",
                "description": (
                    "A district row's num_tested equals the sum of its school "
                    "rows for the same (year, administration, subject), on "
                    "every district row that has school rows. Catches a "
                    "mis-keyed or duplicated school row."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} d JOIN (SELECT year, "
                    "administration, subject, district_code, SUM(num_tested) "
                    "n FROM {object} WHERE school_code IS NOT NULL GROUP BY "
                    "ALL) s ON s.year = d.year AND s.administration = "
                    "d.administration AND s.subject = d.subject AND "
                    "s.district_code = d.district_code WHERE d.school_code "
                    "IS NULL AND d.district_code IS NOT NULL AND "
                    "d.num_tested <> s.n"
                ),
                "mustBe": 0,
            },
            {
                "name": "state_num_tested_equals_sum_of_districts",
                "description": (
                    "The state row's num_tested equals the sum of the "
                    "district rows for the same (year, administration, "
                    "subject)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} t JOIN (SELECT year, "
                    "administration, subject, SUM(num_tested) n FROM "
                    "{object} WHERE school_code IS NULL AND district_code IS "
                    "NOT NULL GROUP BY ALL) d ON d.year = t.year AND "
                    "d.administration = t.administration AND d.subject = "
                    "t.subject WHERE t.district_code IS NULL AND "
                    "t.school_code IS NULL AND t.num_tested <> d.n"
                ),
                "mustBe": 0,
            },
        ],
        non_additive=[
            {
                "column": "administration",
                "metrics": ["num_tested", "num_sgp_received"],
                "reason": (
                    "A full_year row is the school year's winter and spring "
                    "rows combined (its num_tested equals winter + spring on "
                    "every 2022-2025 row), so adding full_year to winter or "
                    "spring counts the same test sittings twice. Years 2021 "
                    "and 2026 have full_year rows only."
                ),
            },
        ],
        search_aliases={
            "en": [
                "EOC tests",
                "high school exams",
                "algebra exam",
                "biology exam",
                "US history exam",
                "literature exam",
                "GMAS",
                "scale scores",
                "winter spring testing",
                "state testing",
            ],
            "es": [
                "exámenes finales de curso",
                "examen de álgebra",
                "examen de biología",
                "examen de historia",
                "pruebas de secundaria",
                "puntaje de escala",
                "pruebas estatales",
                "calificaciones finales de curso",
                "exámenes estatales",
            ],
        },
    )

    # ALWAYS LAST: validate the gold just written against the contract just
    # emitted; raises (non-zero exit) on any failure.
    run_topic_validation(GOLD_DIR)

    summary = manifest.tracker.summary()
    logger.info(
        f"Done. Bronze rows: {summary['total_bronze']:,}; "
        f"Gold rows: {summary['total_gold']:,}; "
        f"Years: {summary['years_processed']}"
    )


if __name__ == "__main__":
    main()
