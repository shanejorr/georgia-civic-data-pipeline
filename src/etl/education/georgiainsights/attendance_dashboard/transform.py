"""Transform bronze attendance_dashboard files into gold fact tables.

Source: Georgia Insights (GaDOE) Attendance Dashboard — one xlsx per school
year, 2018-2026. For every Georgia public school, district, and the state,
reports three closely related absenteeism metrics plus the enrollment
denominator, broken out by grade level and by demographic subgroup:

- ``chronically_absent_rate`` — share of students absent >=10%% of their
  enrolled days (the federal chronic-absenteeism definition).
- ``average_daily_absenteeism_rate`` — total absent-days / total
  enrolled-days.
- ``average_daily_attendance_rate`` — total present-days / total
  enrolled-days (the complement of the absenteeism rate).
- ``num_students`` — the enrollment denominator; never suppressed.

Design decisions (every invariant re-verified against THIS topic's 9 bronze
files — authored on 2018-2025, re-checked on GaDOE's revised 2025 and the new
2026 file — see bronze-data-structure.md):

- **Single era, three data sheets per file.** All 9 files share an identical
  11-column layout across three parallel data sheets (``All Students``,
  ``Grade Level``, ``Subgroups``) that are vertically concatenated; the
  ``Read Me`` sheet is documentation only and is never ingested. The shared
  ``read_bronze_file`` reads only a workbook's first sheet (which here is
  ``Read Me``), so sheet reading goes through a local pandas
  ``read_excel(sheet_name=[...])`` helper using the same ``dtype=str`` +
  ``SUPPRESSION_VALUES`` conventions as the shared XLSX path. Excel reads
  load whole sheets (nothing is dropped at parse time), so read-loss
  raw == parsed by construction.

- **Grade-in-demographic policy** (per ``src/etl/education/CLAUDE.md``):
  bronze publishes grade values (``Kindergarten``, ``Grade 1``..``Grade 12``)
  as one slice among many demographic-style breakouts in the
  ``Group``/``Subgroup`` columns, alongside race/ethnicity, gender, and
  special populations. Grade is therefore kept INSIDE the ``demographic``
  column (long-form keys ``kindergarten``, ``grade_1``..``grade_12``) rather
  than torn into a separate ``grade_level`` axis — a separate axis would
  force fabricating cells the source does not measure (e.g. grade_3 x black).

- **Asian / Pacific Islander is the combined bucket (§5b).** Bronze
  publishes the explicit label ``Asian/Pacific Islander`` (pre-1997 OMB
  6-bucket race convention) and never a separate Asian or Pacific Islander
  row in any year. The label canonicalizes to ``asian_pacific_islander`` via
  the shared aliases — no topic-local remap is needed and the split
  ``asian`` / ``pacific_islander`` keys are never emitted.

- **Grade-band roll-ups are excluded.** From GaDOE's revised 2025 file on,
  the ``Grade Level`` sheet also carries ``Group = "Grade Bands"`` rows
  (``Grades K-5``, ``Grades 6-8``, ``Grades 9-12``; 2025: 3,177 rows, 2026:
  3,159). They are exact roll-ups of the single grades (enrollment = sum of
  the member grades at every entity; chronic rate = enrollment-weighted mean
  within 0.0008). The demographics dimension has no grade-band keys, and a
  band inside the ``grade`` category would overlap the 13 single grades
  (§5a) and break the grade-partition check, so the band rows are dropped
  before demographic normalization and recorded per year via
  ``manifest.record_filtered`` (``grade_band_rollup_of_single_grades``). A
  ``Grade Bands`` row with any other ``Subgroup`` label raises. 2018-2024
  have no band rows, so the filter leaves them untouched.

- **Military-connected students (revised 2025 on).** The ``Subgroups``
  sheet gains ``Military Connected Students`` (2025: 1,962 rows, 2026:
  1,942; ~69% ``TFS``). It maps to the existing dimension key
  ``military_connected`` (category ``military``) through the shared alias
  ``MILITARY CONNECTED STUDENTS`` in ``DEMOGRAPHIC_ALIASES`` (added for this
  label; no topic-local remap). Like ``homeless`` it has no complement row
  and sits outside the gender / race / disability / grade partitions; no
  rows exist before 2025. Its enrollment never exceeds the entity's ``all``
  row (authored, with the other single special populations, as a
  subset-bound quality check).

- **Enrollment is not additive across levels.** ``num_students`` counts a
  student at every school and district they were enrolled in during the
  year but once in the parent row: for ``all``, school rows sum to 1.7-2.9%
  more than their district row and district rows to 2.7-3.8% more than the
  state row (2018-2026), and no sum of children is ever below its parent
  (0 of every district x demographic x year group; 0 of every state
  group). The gap is tens of thousands of integer students a year, one
  direction only, so it is overlap, not rounding. Declared as
  ``non_additive`` on ``district_code`` and ``school_code`` and stated in
  the ``num_students`` description. The ``Read Me`` sheet does not define
  ``Total Students``, so the counting rule is inferred from the data.

- **``economically_disadvantaged`` shifts between years.** Its state share
  of ``all`` moves 64.1% (2021) -> 54.5% (2022) -> 63.2% (2023) -> 73.0%
  (2026), and Cobb (633) reports 112,099 of 112,131 students in 2021
  against 43.3% in 2020 and 24.5% in 2022. Values are kept as published;
  the source gives no reason, so the contract limitations state the shifts
  without a cause.

- **No demographic collisions.** The 29 bronze ``Subgroup`` labels kept in
  gold (28 in 2018-2024, plus ``Military Connected Students`` from the
  revised 2025 file) map 1:1 onto 29 distinct canonical demographic keys,
  so ``aggregate_demographic_collisions`` is not needed; the natural-key
  collision guard still runs and would catch any future label drift.

- **Suppression**: ``TFS`` ("Too Few Students") is the only marker, and it
  is always all-or-nothing across the three rate columns (0 partially
  suppressed rows across all 27 file/sheet combinations — authored as a
  quality check). ``num_students`` is never suppressed (0 nulls in bronze —
  authored as a quality check). Suppression arrives as the literal ``TFS``
  string in every file/sheet (no empty cells observed); the ``dtype=str``
  read + ``strict=False`` casts would normalize either form to NULL.

- **Complement invariant**: ``average_daily_attendance_rate +
  average_daily_absenteeism_rate = 1.0`` row-by-row; max observed deviation
  across all 9 files is 0.001 (independent rounding of each rate to 3
  decimals at publication). Authored as a quality check with 0.005 tolerance.

- **Geography sentinels**: aggregate rows carry the literal ``"All"`` in
  ``System ID`` / ``School ID`` (state = All/All, district = code/All,
  school = code/code). The fourth quadrant (All + digit school code) is
  structurally absent in every year — guarded with a hard raise. District
  codes zfill(3) (preserving 7-digit state-charter codes), school codes
  zfill(4) (bronze strips leading zeros from some 4-digit codes).

- **Dedup tie-break**: each xlsx covers exactly one year and the bronze
  grain is unique within each file, so no natural-key duplicates are
  expected; ``sort_col="num_students"`` is the documented defensive
  tie-break (prefer the row with a reported, larger enrollment over a
  placeholder).

- **All three rate columns are already on the 0-1 scale** in every file and
  sheet (verified min/max; max observed value is exactly 1.0). No division
  by 100 is applied. All are bounded proportions (``unit: proportion``).
"""

import logging
from pathlib import Path

import pandas as pd
import polars as pl

from src.utils.demographics import (
    DEMOGRAPHIC_ALIASES,
    normalize_demographic_column,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import (
    SUPPRESSION_VALUES,
    extract_year_from_filename,
    list_bronze_files,
)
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

TOPIC = "attendance_dashboard"
BRONZE_DIR = Path("data/bronze/education/georgiainsights/attendance_dashboard")
GOLD_DIR = Path("data/gold/education/attendance_dashboard")
SOURCE_URL = "https://georgiainsights.gadoe.org/data-downloads/"

# The three data sheets in every bronze workbook. The `Read Me` sheet is
# metadata only (metric definitions, the TFS acronym) and is never ingested.
DATA_SHEETS: list[str] = ["All Students", "Grade Level", "Subgroups"]

# Aggregate-row sentinel in `System ID` / `School ID` (title-case in this
# source, unlike GOSA's upper-case `ALL`). Becomes NULL in gold.
GEOGRAPHY_SENTINEL = "All"

# Bronze -> gold column rename. Five bronze headers embed literal `\n` line
# breaks, so an explicit full-name map is required — substring matching would
# silently miss them and the columns would become NULL in gold.
COLUMN_RENAME: dict[str, str] = {
    "School \nYear": "year",
    "System \nID": "district_code",
    "School \nID": "school_code",
    "Subgroup": "demographic_raw",
    "Total \nStudents": "num_students",
    "Chronically Absent \n(10% or more)": "chronically_absent_rate",
    "Average Daily Absenteeism Rate": "average_daily_absenteeism_rate",
    "Average Daily Attendance Rate": "average_daily_attendance_rate",
}

# Bronze columns intentionally NOT selected: `System Name` / `School Name`
# are dimension attributes (live in the districts/schools dimensions), and
# `Group` is the sheet's demographic-category label — fully redundant once
# `Subgroup` is mapped to a canonical demographic code (it is read only to
# find the grade-band rows below).
BRONZE_ONLY_COLUMNS: list[str] = ["System Name", "School Name", "Group"]

# Grade-band roll-up rows (revised 2025 file on): `Group = "Grade Bands"` in
# the `Grade Level` sheet. Exact roll-ups of the single grades with no
# dimension key, so they are excluded and recorded on the manifest (see
# module docstring). Any other Subgroup under this Group raises.
GRADE_BAND_GROUP = "Grade Bands"
GRADE_BAND_LABELS: frozenset[str] = frozenset(
    {"Grades K-5", "Grades 6-8", "Grades 9-12"}
)
GRADE_BAND_FILTER_REASON = "grade_band_rollup_of_single_grades"

# Gold fact column order. `detail_level` is carried through dedup /
# geography-nulling / export-splitting, then dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "demographic",
    "num_students",
    "chronically_absent_rate",
    "average_daily_absenteeism_rate",
    "average_daily_attendance_rate",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "demographic": pl.Utf8,
    "num_students": pl.Int64,
    "chronically_absent_rate": pl.Float64,
    "average_daily_absenteeism_rate": pl.Float64,
    "average_daily_attendance_rate": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS: list[str] = [
    "num_students",
    "chronically_absent_rate",
    "average_daily_absenteeism_rate",
    "average_daily_attendance_rate",
]

RATE_COLUMNS: list[str] = [
    "chronically_absent_rate",
    "average_daily_absenteeism_rate",
    "average_daily_attendance_rate",
]

NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "demographic",
    "detail_level",
]

# The 29 canonical demographic keys this topic publishes (contract enum).
# The bronze Subgroup lexicon is identical across 2018-2024 (28 labels); the
# revised 2025 and the 2026 files add `Military Connected Students` (kept)
# and three grade-band labels (excluded). Every kept label maps 1:1.
DEMOGRAPHIC_VALUES: list[str] = sorted(
    [
        "all",
        # Grade slice (grade-in-demographic policy; see module docstring).
        "kindergarten",
        *[f"grade_{g}" for g in range(1, 13)],
        # Race (combined Asian/Pacific Islander bucket — §5b).
        "native_american",
        "asian_pacific_islander",
        "black",
        "hispanic",
        "multiracial",
        "white",
        # Gender.
        "female",
        "male",
        # Special populations.
        "students_with_disabilities",
        "students_without_disabilities",
        "economically_disadvantaged",
        "english_learners",
        "homeless",
        "migrant",
        # Revised 2025 file on (no complement row).
        "military_connected",
    ]
)


# =============================================================================
# Bronze reading (multi-sheet xlsx)
# =============================================================================


def _read_data_sheets(path: Path) -> tuple[pl.DataFrame, dict]:
    """Read the three data sheets of one bronze xlsx and concatenate them.

    The shared ``read_bronze_file`` reads only a workbook's first sheet —
    here that is the documentation-only ``Read Me`` sheet — so the three data
    sheets are read directly via pandas with the same ``dtype=str`` +
    ``SUPPRESSION_VALUES`` conventions the shared XLSX path uses. ``dtype=str``
    collapses the source's dtype drift (the rate columns are Float64 in some
    file/sheet combinations and Utf8-with-``TFS`` in others) into one Utf8
    schema; suppression markers arrive as NULL. A single ``read_excel`` call
    parses the workbook once for all three sheets.

    Returns:
        ``(df, loss)`` — the concatenated all-Utf8 frame and a read-loss
        dict. Excel reads load whole sheets via pandas (no rows can be
        dropped at parse time), so raw == parsed by construction.
    """
    sheets = pd.read_excel(
        path,
        sheet_name=DATA_SHEETS,
        engine="openpyxl",
        dtype=str,
        na_values=list(SUPPRESSION_VALUES),
    )
    # The three sheets share an identical 11-column schema in every year;
    # `how="vertical"` raises on any mismatch instead of silently aligning.
    df = pl.concat(
        [pl.from_pandas(sheets[name]) for name in DATA_SHEETS], how="vertical"
    )
    loss = {"raw_rows": df.height, "parsed_rows": df.height, "format": "xlsx"}
    return df, loss


# =============================================================================
# Shared helpers
# =============================================================================


def _require_columns(df: pl.DataFrame, required: list[str], label: str) -> None:
    """Raise if any expected bronze column is absent (rename-coverage guard).

    An unmatched source column silently becomes NULL in gold — the most
    common data-loss bug — so a missing column fails loudly instead.
    """
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"{label}: expected bronze column(s) missing: {missing}. "
            f"Present: {sorted(df.columns)}"
        )


def _drop_grade_band_rows(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Drop the ``Group = "Grade Bands"`` roll-up rows and record the filter.

    The bands (``Grades K-5`` / ``6-8`` / ``9-12``) re-publish sums of the
    single grades already in gold and have no demographics-dimension key, so
    keeping them would double-count the ``grade`` category. ``eq_missing``
    keeps a NULL ``Group`` row (none observed) rather than dropping it.
    """
    is_band = pl.col("Group").eq_missing(GRADE_BAND_GROUP)
    bands = df.filter(is_band)
    if bands.height == 0:
        return df
    labels = set(bands["demographic_raw"].unique().to_list())
    unexpected = labels - GRADE_BAND_LABELS
    if unexpected:
        raise ValueError(
            f"{TOPIC} {year}: unexpected Subgroup label(s) under Group="
            f"{GRADE_BAND_GROUP!r}: {sorted(map(str, unexpected))} — only "
            f"{sorted(GRADE_BAND_LABELS)} are known roll-ups"
        )
    logger.info(
        "Year %d: excluded %d %r roll-up rows (labels: %s)",
        year,
        bands.height,
        GRADE_BAND_GROUP,
        sorted(labels),
    )
    manifest.record_filtered(year, bands.height, GRADE_BAND_FILTER_REASON)
    return df.filter(~is_band)


# =============================================================================
# Year transform (single era)
# =============================================================================


def _transform_year(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Transform one year's concatenated 3-sheet frame into gold rows.

    Single-era topic: all 9 files (2018-2026) share the same 11 columns.
    Detail level derives from the ``"All"`` sentinels in the ID columns
    (state = All/All, district = code/All, school = code/code).
    """
    _require_columns(df, list(COLUMN_RENAME) + BRONZE_ONLY_COLUMNS, f"{TOPIC} {year}")
    df = df.rename(COLUMN_RENAME)

    # Grade-band roll-ups (revised 2025 file on) are excluded before any
    # other work so they never reach demographic normalization.
    df = _drop_grade_band_rows(df, year, manifest)

    # Year cross-check: the sheet's `School \nYear` is a single value equal
    # to the filename year (the spring/ending year of the school year). A
    # mismatch means a misnamed or mis-filled file — fail loudly.
    sheet_years = df["year"].drop_nulls().unique().to_list()
    if sheet_years != [str(year)]:
        raise ValueError(
            f"{TOPIC} {year}: sheet School Year values {sheet_years} disagree "
            f"with filename year {year}"
        )

    # Structural guard: the (System ID = "All", School ID = digits) quadrant
    # is absent in every bronze year; such a row has no derivable detail
    # level, so its appearance must fail loudly rather than mislabel rows.
    bad_quadrant = df.filter(
        (pl.col("district_code") == GEOGRAPHY_SENTINEL)
        & (pl.col("school_code") != GEOGRAPHY_SENTINEL)
    ).height
    if bad_quadrant:
        raise ValueError(
            f"{TOPIC} {year}: {bad_quadrant} row(s) with System ID='All' but "
            f"a concrete School ID — unknown detail level"
        )

    is_dist_all = pl.col("district_code") == GEOGRAPHY_SENTINEL
    is_sch_all = pl.col("school_code") == GEOGRAPHY_SENTINEL
    df = df.with_columns(
        pl.lit(year).cast(pl.Int32).alias("year"),
        # Detail level from the sentinel pattern (the bad quadrant was
        # excluded above, so `otherwise` can only be a genuine school row).
        pl.when(is_dist_all & is_sch_all)
        .then(pl.lit("state"))
        .when(is_sch_all)
        .then(pl.lit("district"))
        .otherwise(pl.lit("school"))
        .alias("detail_level"),
        # Geography keys: "All" sentinel -> NULL; zfill(3) pads 3-digit
        # district codes while passing 7-digit state-charter codes through;
        # zfill(4) restores the leading zero bronze strips from some
        # 4-digit school codes (e.g. "618" -> "0618").
        pl.when(is_dist_all)
        .then(None)
        .otherwise(pl.col("district_code").str.zfill(3))
        .alias("district_code"),
        pl.when(is_sch_all)
        .then(None)
        .otherwise(pl.col("school_code").str.zfill(4))
        .alias("school_code"),
        # Counts hop through Float64 so a float-formatted count string would
        # survive; strict=False turns any residual non-numeric string into
        # NULL. (Bronze counts are clean integers — 0 NULLs expected.)
        pl.col("num_students")
        .cast(pl.Float64, strict=False)
        .cast(pl.Int64, strict=False)
        .alias("num_students"),
        # Rates are already 0-1 scale (verified every file/sheet) — cast
        # only; strict=False nulls any suppression string the reader missed.
        *[pl.col(c).cast(pl.Float64, strict=False).alias(c) for c in RATE_COLUMNS],
    )

    # Demographic normalization via the shared canonical path (§5). Record
    # the effective slice — each observed label onto the alias it hits — so
    # the manifest stays reviewable while the unmapped guard still flags any
    # label the shared map cannot place (it is left out of the slice).
    df = df.with_columns(
        normalize_demographic_column("demographic_raw").alias("demographic")
    )
    effective_map: dict[str, str] = {}
    for label in df["demographic_raw"].drop_nulls().unique().to_list():
        alias_key = label.strip().upper()
        if alias_key in DEMOGRAPHIC_ALIASES:
            effective_map[alias_key] = DEMOGRAPHIC_ALIASES[alias_key]
    manifest.record_categorical(
        column="demographic",
        map_dict=effective_map,
        bronze_series=df["demographic_raw"],
        gold_series=df["demographic"],
    )

    return df.select(STANDARD_COLUMNS)


# =============================================================================
# File dispatcher
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame | None:
    """Read one bronze workbook (3 data sheets) and transform it."""
    year = extract_year_from_filename(path.name)
    if year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")

    df, loss = _read_data_sheets(path)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    # Single-era topic; the era name documents why there is no dispatch.
    manifest.record_file(
        path, year, "era_1_2018_2026_three_sheet_xlsx", df.height, df.columns
    )
    manifest.record_bronze(year, df.height)

    if df.height == 0:
        logger.warning("Year %d: bronze file %s is empty, skipping", year, path.name)
        return None
    logger.info("Processing %s (year %d, %d rows)", path.name, year, df.height)
    return _transform_year(df, year, manifest)


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for attendance_dashboard."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform every bronze file (read-loss accounted per file).
    all_dfs: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR, extensions=[".xlsx"]):
        result = transform_file(path, manifest)
        if result is not None and result.height > 0:
            all_dfs.append(result)
    if not all_dfs:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    # 2. Harmonize columns/dtypes across years and concatenate.
    all_dfs = harmonize_columns(all_dfs, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(all_dfs)
    logger.info("Combined %d rows across %d files", combined.height, len(all_dfs))

    # 3. Collision guard BEFORE dedup: duplicate keys with divergent metrics
    # mean an alias-collapse bug and must raise, not be deduped away. (No
    # demographic collisions exist: the 29 kept bronze Subgroup labels map
    # 1:1 onto 29 canonical keys, so aggregate_demographic_collisions is not
    # needed — see module docstring.)
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: each xlsx covers exactly one year and the bronze grain is
    # unique within every file, so no duplicates are expected; prefer the
    # row with a reported (non-null, larger) enrollment as the safety net.
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code", "demographic"],
        district_keys=["year", "district_code", "demographic"],
        state_keys=["year", "demographic"],
        sort_col="num_students",
    )

    # 4. Geography nulling (shared domain rules — transform and validator
    # read the same dict, so they cannot disagree). No §4b masks: every
    # observed value is within its metric's defined scale.
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # Pre-export sanity. Rate suppression varies by year (e.g. the Grade
    # Level sheet has more TFS rows in 2021/2023/2024, and the new
    # military_connected rows are ~69% TFS from 2025) — the spike check
    # warns; expected and documented.
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning("NULL-rate spikes: %s", spike_result.details)
    validate_output(combined, required_non_null=["year", "detail_level", "demographic"])

    # 5. Manifest stats on the FINAL DataFrame, then export.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 6. Contract + README from the in-code column declaration.
    _emit_contract_and_readme(
        year_range=(int(combined["year"].min()), int(combined["year"].max()))
    )

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 7. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _emit_contract_and_readme(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract and gold README via ``write_data_dictionary``.

    The column declaration order MUST match STANDARD_COLUMNS minus
    ``detail_level`` — the contract properties (and the validator's schema
    check) follow it.
    """
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Georgia Insights (GaDOE) Attendance Dashboard. For every "
            "Georgia public school, school district, and the state as a "
            "whole, reports three absenteeism metrics — the chronic "
            "absenteeism rate (share of students absent 10%% or more of "
            "their enrolled days), the average daily absenteeism rate, and "
            "the average daily attendance rate — plus the enrollment "
            "denominator, broken out by grade level (kindergarten through "
            "grade 12) and by demographic subgroup (race/ethnicity with the "
            "combined `asian_pacific_islander` bucket, gender, students "
            "with/without disabilities, economically disadvantaged, English "
            "learners, homeless, migrant, and — from year 2025 — "
            "military-connected students). Coverage spans the 2017-18 "
            "school year (year 2018) through the 2025-26 school year (year "
            "2026) — 9 files, no gap years. From year 2025 GaDOE also "
            "publishes grade-band roll-ups (grades K-5, 6-8, 9-12); they are "
            "not included, because each is the sum of single grades already "
            "in the table — add the member grades' num_students for a band "
            "enrollment."
        ),
        title="School Attendance and Chronic Absenteeism",
        summary=(
            "Georgia school, district, and state absenteeism and attendance "
            "rates by grade and demographic subgroup, 2018-2026."
        ),
        version="1.1.0",
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2025,
                "description": (
                    "Ending calendar year of the school year (2025 = "
                    "2024-2025). Sourced from the bronze `School Year` "
                    "column, cross-checked against the filename year."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "601",
                "description": (
                    "3-digit GOSA district code (zero-padded) for standard "
                    "districts; 7-digit code for state-charter / "
                    "state-specialty systems. NULL for state-level "
                    "aggregate rows. FK to districts dimension."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0618",
                "description": (
                    "4-digit GOSA school code (zero-padded; bronze strips "
                    "the leading zero from some codes). NULL for district- "
                    "and state-level aggregate rows. FK to schools "
                    "dimension (composite key with district_code)."
                ),
            },
            {
                "name": "demographic",
                "type": "string",
                "nullable": False,
                "example": "black",
                "validValues": DEMOGRAPHIC_VALUES,
                "short_description": (
                    "Which student group the row covers - `all`, a grade "
                    "level (kindergarten through grade 12), a race, a "
                    "gender, or a special population."
                ),
                "description": (
                    "Canonical demographic code (FK to demographics "
                    "dimension). `all` is the unfiltered total; grade "
                    "levels are encoded INSIDE this column (`kindergarten`, "
                    "`grade_1`..`grade_12`) per the grade-in-demographic "
                    "policy — there is no separate grade_level axis; race "
                    "uses the combined `asian_pacific_islander` bucket "
                    "(pre-1997 OMB 6-bucket convention — the source never "
                    "publishes separate Asian or Pacific Islander rows); "
                    "plus gender (`male`/`female`) and special-population "
                    "codes. `military_connected` (bronze `Military "
                    "Connected Students`) has rows from year 2025 on (none "
                    "in 2018-2024) and, like `homeless`, no complement row. "
                    "The source's "
                    "grade-band rows (`Grades K-5`, `Grades 6-8`, `Grades "
                    "9-12`, year 2025 on) are excluded: each is the sum of "
                    "its single grades, which are kept. Values are mutually "
                    "exclusive within a category; `all` overlaps every "
                    "category."
                ),
            },
            {
                "name": "num_students",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "nullable": False,
                "example": 913,
                "description": (
                    "Enrollment denominator for this (entity, demographic) "
                    "cell — the number of students the three rate columns "
                    "are computed over. Never suppressed in source (always "
                    "populated, even on rows whose rates are suppressed). "
                    "Not additive across levels: a student enrolled at "
                    "more than one school or district during the year "
                    "appears to be counted at each but once in the parent "
                    "row, so school rows add up to more than their "
                    "district row and district rows to more than the "
                    "state row, never less (for all students, 1.7-2.9% "
                    "and 2.7-3.8% more in 2018-2026). Use the published "
                    "district or state row rather than summing schools or "
                    "districts."
                ),
            },
            {
                "name": "chronically_absent_rate",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.284,
                "short_description": (
                    "Share of students absent 10%% or more of their enrolled "
                    "days, on a 0-1 scale; NULL when suppressed."
                ),
                "null_meaning": (
                    "Suppressed by GaDOE (`TFS` — Too Few Students). "
                    "Suppression is all-or-nothing across the three rate "
                    "columns. In every file, exactly the rows with fewer "
                    "than 15 students."
                ),
                "description": (
                    "Share of students absent 10%% or more of their "
                    "enrolled days (the federal chronic-absenteeism "
                    "definition). 0-1 decimal scale, as published — no "
                    "rescaling applied. NULL when suppressed."
                ),
            },
            {
                "name": "average_daily_absenteeism_rate",
                "type": "float64",
                "unit": "proportion",
                "example": 0.081,
                "null_meaning": (
                    "Suppressed by GaDOE (`TFS` — Too Few Students). "
                    "Suppression is all-or-nothing across the three rate "
                    "columns. In every file, exactly the rows with fewer "
                    "than 15 students."
                ),
                "description": (
                    "Total absent-days divided by total enrolled-days. 0-1 "
                    "decimal scale, as published. The complement of "
                    "average_daily_attendance_rate. NULL when suppressed."
                ),
            },
            {
                "name": "average_daily_attendance_rate",
                "type": "float64",
                "unit": "proportion",
                "example": 0.919,
                "null_meaning": (
                    "Suppressed by GaDOE (`TFS` — Too Few Students). "
                    "Suppression is all-or-nothing across the three rate "
                    "columns. In every file, exactly the rows with fewer "
                    "than 15 students."
                ),
                "description": (
                    "Total present-days divided by total enrolled-days "
                    "(Average Daily Attendance, a fixed term of art in "
                    "school reporting). 0-1 decimal scale, as published. "
                    "Equals 1 - average_daily_absenteeism_rate within "
                    "0.001 (independent rounding of each rate to 3 "
                    "decimals); preserved so analysts need not recompute. "
                    "NULL when suppressed."
                ),
            },
        ],
        source="Georgia Insights (GaDOE)",
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        limitations_extra=(
            "The economically_disadvantaged group is not like-for-like across "
            "years: its share of all students statewide is 64.1% in 2021, "
            "54.5% in 2022, 63.2% in 2023, 69.5% in 2024, 72.8% in 2025 and "
            "73.0% in 2026, and Cobb County counts nearly all of its students "
            "in the group in 2021 (112,099 of 112,131) against 43.3% in 2020, "
            "24.5% in 2022 and 45.2% in 2023. The source does not document "
            "these shifts; check the group's share of the all-students row "
            "before comparing it across years or districts."
        ),
        quality_checks=[
            {
                "name": "num_students_gender_partition_sums_to_all",
                "description": (
                    "Partition invariant: at every (year, district_code, "
                    "school_code) entity the num_students of the 'all' row "
                    "equals the sum over the male/female pair. Verified exact on all "
                    "9 bronze files (0 of 22,614 entities differ)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, "
                    "school_code, SUM(CASE WHEN demographic = 'all' THEN "
                    "num_students END) AS total, SUM(CASE WHEN demographic IN ("
                    "'male', 'female'"
                    ") THEN num_students END) AS part_sum FROM {object} "
                    "GROUP BY 1, 2, 3) WHERE total IS DISTINCT FROM part_sum"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_students_race_partition_sums_to_all",
                "description": (
                    "Partition invariant: at every (year, district_code, "
                    "school_code) entity the num_students of the 'all' row "
                    "equals the sum over the six race/ethnicity buckets. "
                    "Verified exact on all "
                    "9 bronze files (0 of 22,614 entities differ)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, "
                    "school_code, SUM(CASE WHEN demographic = 'all' THEN "
                    "num_students END) AS total, SUM(CASE WHEN demographic IN ("
                    "'asian_pacific_islander', 'black', 'hispanic', "
                    "'multiracial', 'native_american', 'white'"
                    ") THEN num_students END) AS part_sum FROM {object} "
                    "GROUP BY 1, 2, 3) WHERE total IS DISTINCT FROM part_sum"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_students_disability_partition_sums_to_all",
                "description": (
                    "Partition invariant: at every (year, district_code, "
                    "school_code) entity the num_students of the 'all' row "
                    "equals the sum over the disability pair. Verified exact on all "
                    "9 bronze files (0 of 22,614 entities differ)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, "
                    "school_code, SUM(CASE WHEN demographic = 'all' THEN "
                    "num_students END) AS total, SUM(CASE WHEN demographic IN ("
                    "'students_with_disabilities', "
                    "'students_without_disabilities'"
                    ") THEN num_students END) AS part_sum FROM {object} "
                    "GROUP BY 1, 2, 3) WHERE total IS DISTINCT FROM part_sum"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_students_grade_partition_sums_to_all",
                "description": (
                    "Partition invariant: at every (year, district_code, "
                    "school_code) entity the num_students of the 'all' row "
                    "equals the sum over the thirteen grade keys. "
                    "Verified exact on all "
                    "9 bronze files (0 of 22,614 entities differ)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, "
                    "school_code, SUM(CASE WHEN demographic = 'all' THEN "
                    "num_students END) AS total, SUM(CASE WHEN demographic IN ("
                    "'kindergarten', 'grade_1', 'grade_2', 'grade_3', "
                    "'grade_4', 'grade_5', 'grade_6', 'grade_7', 'grade_8', "
                    "'grade_9', 'grade_10', 'grade_11', 'grade_12'"
                    ") THEN num_students END) AS part_sum FROM {object} "
                    "GROUP BY 1, 2, 3) WHERE total IS DISTINCT FROM part_sum"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_students_special_population_within_all",
                "description": (
                    "Subset bound: the special populations with no "
                    "complement row (economically_disadvantaged, "
                    "english_learners, homeless, migrant, "
                    "military_connected) each have an 'all' row at the "
                    "same (year, district_code, school_code) entity and "
                    "never exceed its num_students. Verified on all 9 "
                    "bronze files: 0 violations."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, "
                    "school_code, MAX(CASE WHEN demographic = 'all' THEN "
                    "num_students END) AS total, MAX(CASE WHEN demographic "
                    "IN ('economically_disadvantaged', 'english_learners', "
                    "'homeless', 'migrant', 'military_connected') THEN "
                    "num_students END) AS max_sub FROM {object} "
                    "GROUP BY 1, 2, 3) WHERE max_sub IS NOT NULL AND "
                    "(total IS NULL OR max_sub > total)"
                ),
                "mustBe": 0,
            },
            {
                "name": "attendance_absenteeism_complement",
                "description": (
                    "average_daily_attendance_rate + "
                    "average_daily_absenteeism_rate sums to 1.0 (+/-0.005) "
                    "on every row where both are populated (they are "
                    "complements; max bronze deviation is 0.001 from "
                    "independent 3-decimal rounding). Verified on all 9 "
                    "bronze files: 0 violations."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "average_daily_attendance_rate IS NOT NULL AND "
                    "average_daily_absenteeism_rate IS NOT NULL AND "
                    "ABS(average_daily_attendance_rate + "
                    "average_daily_absenteeism_rate - 1.0) > 0.005"
                ),
                "mustBe": 0,
            },
            {
                "name": "rate_suppression_all_or_nothing",
                "description": (
                    "Suppression is all-or-nothing across the three rate "
                    "columns: a row has either all three rates populated "
                    "or all three NULL. Verified on all 27 bronze "
                    "file/sheet combinations: 0 partially suppressed rows."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "(chronically_absent_rate IS NULL) <> "
                    "(average_daily_absenteeism_rate IS NULL) OR "
                    "(chronically_absent_rate IS NULL) <> "
                    "(average_daily_attendance_rate IS NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "rate_suppressed_iff_fewer_than_15_students",
                "description": (
                    "The three rates are NULL (TFS) exactly when "
                    "num_students is below 15 and populated whenever it is "
                    "15 or more. Verified on all 9 bronze files: 0 "
                    "exceptions."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "(chronically_absent_rate IS NULL) <> (num_students < 15)"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_students_never_null",
                "description": (
                    "num_students (the enrollment denominator) is never "
                    "suppressed or missing — populated on every row in "
                    "every bronze file, including rows whose rates are "
                    "suppressed."
                ),
                "dimension": "completeness",
                "query": ("SELECT COUNT(*) FROM {object} WHERE num_students IS NULL"),
                "mustBe": 0,
            },
        ],
        # Real overlap, not rounding: integer counts whose children never sum
        # below the parent (see module docstring, "Enrollment is not additive
        # across levels").
        non_additive=[
            {
                "column": "district_code",
                "metrics": ["num_students"],
                "reason": (
                    "Students enrolled in more than one district during the "
                    "year appear to be counted in each district but once in "
                    "the state row, so district rows add up to about 3% more "
                    "than the state figure."
                ),
            },
            {
                "column": "school_code",
                "metrics": ["num_students"],
                "reason": (
                    "Students enrolled at more than one school during the year "
                    "appear to be counted at each school but once in the "
                    "district and state rows, so school rows add up to more "
                    "than the published district or state figure."
                ),
            },
        ],
        search_aliases={
            "en": [
                "average daily attendance",
                "ADA",
                "daily absenteeism",
                "chronic absence by grade",
                "absences by grade",
                "attendance by grade",
                "military-connected students",
                "missing school",
            ],
            "es": [
                "asistencia diaria promedio",
                "ausentismo por grado",
                "ausentismo crónico",
                "asistencia por grado",
                "ausencias por grado",
                "faltar a la escuela",
                "estudiantes sin hogar",
                "asistencia escolar",
            ],
        },
    )


if __name__ == "__main__":
    main()
