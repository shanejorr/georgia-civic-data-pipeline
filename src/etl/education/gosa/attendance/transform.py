"""Transform bronze attendance files into gold fact tables.

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — Attendance,
2004-2025 (22 bronze files, one school year each; filename year = ending
calendar year). For every Georgia public school, plus official district and
state rollups, reports the distribution of students across three absentee
tiers (5 or fewer, 6-15, more than 15 days absent), a chronic-absence rate
(10%% or more of enrolled days; 2018+ only), and the student count in the
denominator, by demographic subgroup.

Design decisions (from bronze-data-structure.md and data-cleaning-standards):

- **Eight bronze eras collapse to two transform paths.** Eras 1-4 (2004-2010)
  are wide format: 60 metric columns (4 metrics x 15 demographic labels) and
  a compound ``district:school`` entity key under three identifier-casing
  variants (``SysSchoolID`` / ``sysschoolid`` / ``SchoolID``). Eras 5-8
  (2011-2025) are tidy long format keyed by ``DETAIL_LVL_DESC`` with the same
  4 metrics x 15 demographics as column-name suffixes, plus 15
  ``CHRONIC_ABSENT_PERC_*`` columns in 2011 and 2018-2025 and a leading
  constant ``#RPT_NAME`` column in 2023-2025. Era detection is by column
  signature (most-specific first), never by year range.
- **Asian / Pacific Islander is the combined bucket (§5b).** The bronze
  publishes only six race buckets (Asian, Black, Hispanic, Multiracial,
  Native American, White) and never a separate Pacific Islander row or
  column in any era. The §5b math test confirms the pre-1997 OMB convention:
  at the state level the six race-bucket student counts sum EXACTLY to the
  ALL Students total in 21 of 22 years (male+female sum exactly in all 22).
  The single exception is 2013, where the race buckets fall short of the
  total by exactly 8 students out of 1,837,279 (0.0004%% — an unallocated-
  records artifact, three orders of magnitude below Georgia's ~0.1-0.2%%
  NHPI share, so it is not a dropped-Pacific-Islander signal). The bare
  ``Asian`` / ``ASIAN`` label is therefore remapped topic-locally to
  ``Asian/Pacific Islander`` BEFORE ``normalize_demographic_column()`` —
  the shared ``DEMOGRAPHIC_ALIASES`` is never edited, and no rollup rows
  are synthesized alongside split rows. Both facts are pinned as contract
  quality checks (exact partition for year <> 2013; the 2013 gap pinned at
  exactly 8).
- **Zero-or-sub-threshold placeholder zero rates are masked (§4b).** In
  2005-2020 (wide 2005-2010 and tidy 2011-2020), when a demographic subgroup
  reads count = 0 the source publishes ``0`` for every percentage metric
  instead of leaving the cell blank: all three tiers exactly 0.0 (the tiers
  of a real population must sum to ~100, so an all-zero triple proves a
  placeholder, not a measurement) and, where the chronic column exists
  (2011, 2018-2020), chronic = 0.0 as well. All of 2011's non-null chronic
  values (8,351) are exactly these count-0 placeholders, which is why 2011
  publishes no real chronic data. These placeholder rates are set to NULL
  (rows kept); 2004 already publishes NULL in this situation, so the mask
  makes all eras consistent. What the count = 0 itself means differs by
  era — a real empty subgroup in 2005-2010, a suppressed cell in 2011-2020
  (next bullet) — so the manifest records the rate mask separately per era
  (``zero_population_placeholder_zero_rate`` for the wide era,
  ``zero_or_sub_threshold_placeholder_zero_rate`` for the tidy era).
  Enforced by the ``zero_population_rates_null`` quality check.
- **Sub-threshold counts published as 0 are masked (§4b, tidy era).** In the
  tidy-era files before TFS (2011-2020) the source publishes ``0`` for the
  count AND every rate whenever a subgroup has fewer than 10 students (or
  none) — ``0`` is its suppression code, not a measurement. Evidence: the
  school-level minimum non-zero count is 1 in every year 2004-2010 and
  exactly 10 in every year 2011-2025 (rows with 1-9 students: 4,291-4,611
  per year through 2010, none from 2011); zero-count school rows jump from
  ~3,500 per year (2005-2010) to ~8,000 (2011-2020) and vanish in 2021 when
  the identical cells become TFS; and within single files 157-177
  (district, demographic) groups per year carry a district count above 0
  while every school row reads 0 (2015 district 633 native_american = 251
  across 111 schools). ``num_students`` is therefore set to NULL on every
  count = 0 row from a tidy-era file (``_null_sub_threshold_zero_counts``,
  recorded as ``sub_threshold_count_published_as_zero``). The mask is
  conditioned on the file's era — carried through the pipeline as a
  temporary ``_era`` column and dropped before export — never on a year
  range. The mask covers the pre-TFS tidy eras only
  (``SUB_THRESHOLD_ZERO_ERAS``): 2021-2022 publish TFS instead of 0, so it
  is a no-op there, and Era 8 (2023-2025) is excluded because its zeros are
  real (next bullet). Wide-era zeros (2004-2010) are real — the source
  publishes counts down to 1 — and are kept, so every 0 remaining in gold
  is a real zero and the contract's ``zero_is_real`` stays true. Pinned by
  the ``tidy_era_no_zero_counts`` quality check (2011-2022). Expected side
  effect on the NULL profile: ``num_students`` is about 22 percent NULL in
  2011-2022 (2011-2020 from this mask; 2021-2022 under the row-level TFS
  regime) and about 12 percent in 2023-2025 (TFS counts only) — the same
  sub-threshold cells, encoded consistently across eras. The
  ``null_rate_spikes`` check (>20 pp above the median year) does not fire.
- **Era 8 (2023-2025) uses two distinct codes, decoded separately.** The
  shared reader collapses the ``TFS`` literal and an empty cell into one
  NULL, but in the Era 8 files they mean different things, so those three
  files are re-read raw (``_read_era8_raw``: every cell a string, nothing
  nulled) and decoded per cell: an EMPTY count is a real zero-student
  subgroup (``num_students = 0``; every empty count sits on a row whose four
  rate cells are empty too, and on the complementary subgroups
  ``ALL - sibling = 0`` for 100 percent of the 1,045 / 1,058 / 1,490
  testable empty cells in 2023 / 2024 / 2025 while the race partition
  closes exactly on 262 / 244 / 239 rows), ``TFS`` in a count is the
  suppressed 1-9 (implied 1-9 on every testable cell but the five MALE
  cells beside an impossible FEMALE = 0 count: one each in 2023 and 2024,
  three in 2025), and ``TFS`` in a RATE cell is the source's zero encoding
  (0.0): 2023-2025 print no explicit 0 in any rate column (2021-2022 print
  hundreds), and on every row with a TFS tier the published tiers already
  sum to 100 (1,725 / 1,725 published-count rows, 10,516 / 10,516
  TFS-count rows). An empty rate cell occurs only on
  zero-count rows (rates undefined -> NULL). Both decodes are ledgered in
  the manifest (``era8_empty_count_decoded_as_zero`` per year and
  ``era8_tfs_rate_decoded_as_zero:<column>`` per year and column), a
  residue guard hard-stops on any other non-numeric token, and a whole-row
  guard hard-stops if an empty count and empty rates ever stop travelling
  together. Applied to ``era_8_tidy_rpt`` only — 2021-2022 keep TFS -> NULL
  because there the code is row-level and explicit zeros are printed.
  Decoded per year (2023 / 2024 / 2025): 4,017 / 4,047 / 4,411 empty counts
  to 0 and 8,707 / 8,848 / 9,238 TFS rate cells to 0.0.
- **Impossible zero student counts are masked (§4b).** In 2023 (5 rows),
  2024 (6 rows) and 2025 (4 rows) — all FEMALE rows at tiny
  special-population schools — the
  source publishes ``STUDENT_COUNT_FEMALE = 0`` alongside non-zero published
  percentages for the same subgroup. Sibling counts prove the population is
  non-empty (e.g. East DeKalb Special Education Center 2023: ALL = 80,
  MALE = 71, so 9 female students exist while FEMALE count reads 0) — a
  zero count cannot carry non-zero rates, so the count is the impossible
  value (a sub-threshold count published as 0 instead of TFS). The count is
  set to NULL; the published rates are kept. This mask runs before the
  sub-threshold mask so the 15 rows keep their own manifest provenance.
- **2004 ends with a corrupted trailing re-paste block (dropped).** The
  file's last 23 lines re-publish the rows for districts 754-756: one
  partial line carrying only the tail of the intact 754:197 White County
  High School record (no entity key, values misaligned), then 21
  byte-identical duplicate lines, then a final line that is a TRUNCATED
  copy of the intact 756:101 record (52 of 62 fields; the cut field reads
  "42" where the original reads "42.4", so its metrics diverge). The whole
  block is dropped explicitly before the collision guard
  (``_drop_corrupt_trailing_repaste_block``, recorded via
  ``record_filtered``: 1 + 22 rows) — detection is evidence-based (an
  unkeyable row marks the block start and the function hard-stops if any
  subsequent key is not a duplicate of an intact earlier row). Every block
  key has an intact earlier row, so nothing is lost.
- **Dedup tie-break.** Each bronze file covers exactly one school year and
  years never overlap across files; after the 2004 block drop, the only
  duplicate keys are 2009's republished 768:ALL / 770:ALL charter aggregate
  rows (byte-identical metrics; one copy has a NULL name), which pass the
  collision guard and are removed by dedup (2 keys x 15 demographics =
  30 gold-grain rows). ``sort_col="num_students"`` is the documented
  safety net: prefer the row with a reported (non-null, larger) student
  count over a placeholder.
- **2022 mislabeled district aggregates, reclassified (§4.3c).** The 2022
  file labels the district-aggregate rows of two state-charter districts —
  7830627 (State Charter Schools II- Atlanta SMART Academy) and 7830636
  (State Charter Schools II- Northwest Classical Academy) — as
  ``DETAIL_LVL_DESC=School`` while carrying the ``INSTN_NUMBER=ALL``
  aggregate sentinel (2 rows; no genuine District twin exists for either
  code). The sentinel itself proves the row is an aggregate, so any
  "School" row with it is reclassified to district detail (recorded via
  ``record_reclassified``; the collision guard protects against a clash
  with a genuine district row). The same defect is documented in the GOSA
  dropout_rate_7_12 2022 file.
- **Chronic absence coverage.** ``chronically_absent_rate`` is published only
  from 2018 on: the wide era (2004-2010) and Era 6 (2012-2017) never carry
  the column (emitted as typed NULL with a log line), and 2011's column
  holds only zero-population placeholders (NULL after the mask). Pinned by
  the ``chronically_absent_rate_null_through_2017`` quality check.
- **Suppression regime by era.** 2004 publishes the count but blanks the
  tier rates when a subgroup has fewer than 10 students (and blanks some
  cells outright — up to state level); 2005-2010 publish everything down to
  n = 1 (no suppression); 2011-2020 publish ``0`` for the count and every
  rate when n < 10 (masked, see above); 2021-2022 use the ``TFS`` literal
  on all five cells of a suppressed row (NULL via ``read_bronze_file``'s
  suppression handling + strict=False casts); 2023-2025 use ``TFS`` for a
  suppressed 1-9 count and for a zero-valued rate, and an empty cell for a
  zero-student subgroup (decoded per cell, see above). In 2011-2022 the
  count and the tiers are therefore always co-null (pinned by the
  ``count_and_tiers_co_null_2011_2022`` / ``count_and_chronic_co_null_2018_2022``
  checks); in 2023-2025 a suppressed count sits under published rates, so
  the co-null invariant ends in 2022.
- **Single-school charter district rows copied (D-9).** In 2018, 2019 and
  2025 a few first-year state-charter schools (7-digit 782/783 codes: 6, 2
  and 3) have a school row but no district row. Where a single-school
  charter does publish its district row it equals its school row on every
  demographic and metric (every year; re-checked on every run by
  ``single_school_charter_district_rows_equal_school_rows``), so
  ``_charter_district_rows.add_single_school_charter_district_rows`` copies
  the school rows to the district level from 2018 on (manifest
  ``derived``), before the collision guard and the §4b masks (a copy is
  masked exactly like its school row).
"""

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME, SOURCE_TAGS, SOURCE_URL
from src.etl.education.gosa._charter_district_rows import (
    add_single_school_charter_district_rows,
    charter_district_quality_check,
)
from src.utils.demographics import (
    DEMOGRAPHIC_ALIASES,
    normalize_demographic_column,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import (
    extract_year_from_filename,
    list_bronze_files,
    parse_school_year,
    read_bronze_file,
)
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    detect_era_by_columns,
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

TOPIC = "attendance"
BRONZE_DIR = Path("data/bronze/education/gosa/attendance")
GOLD_DIR = Path("data/gold/education/attendance")

# Aggregate-row sentinel in the geography code columns (and inside the
# wide-era compound key). Becomes NULL in gold, never a key value.
GEOGRAPHY_SENTINEL = "ALL"

DETAIL_LEVEL_MAP: dict[str, str] = {
    "State": "state",
    "District": "district",
    "School": "school",
}

# §5b topic-local override: bare "Asian" is the combined pre-1997 OMB
# Asian + Pacific Islander bucket for this source (state-level race sums
# equal the all-students total — see module docstring). Applied BEFORE
# normalize_demographic_column(); DEMOGRAPHIC_ALIASES is never edited.
ASIAN_PI_REMAP: dict[str, str] = {
    "Asian": "Asian/Pacific Islander",
    "ASIAN": "Asian/Pacific Islander",
}

# Wide-era (2004-2010) demographic labels exactly as embedded in the 60
# metric column names ("Number of Students {label}", etc.).
WIDE_DEMOGRAPHIC_LABELS: list[str] = [
    "All",
    "Economically Disadvantaged",
    "Migrant",
    "Not Economically Disadvantaged",
    "Asian",
    "Black",
    "Female",
    "Hispanic",
    "Limited English Proficient",
    "Male",
    "Native Amer/Alaskan Native",
    "Students without Disabilities",
    "Students with Disabilities",
    "Multiracial",
    "White",
]

# Wide-era metric column-name prefixes -> gold column.
WIDE_METRIC_PREFIXES: dict[str, str] = {
    "Number of Students": "num_students",
    "5 or Fewer Days Absent": "five_or_fewer_days_absent_rate",
    "6 to 15 Days Absent": "six_to_fifteen_days_absent_rate",
    "More than 15 Days Absent": "over_15_days_absent_rate",
}

# Tidy-era (2011-2025) demographic column-name suffixes. HISPANI (sic) is the
# literal truncated suffix in the bronze; INDIAN is Native American/Alaskan.
TIDY_DEMOGRAPHIC_SUFFIXES: list[str] = [
    "ALL",
    "INDIAN",
    "ASIAN",
    "BLACK",
    "WHITE",
    "HISPANI",
    "MULTI",
    "FEMALE",
    "MALE",
    "SWD",
    "NOT_SWD",
    "ED",
    "NOT_ED",
    "LEP",
    "MIGRANT",
]

# Tidy-era metric column-name prefixes -> gold column (chronic handled
# separately because Era 6 lacks the columns entirely).
TIDY_METRIC_PREFIXES: dict[str, str] = {
    "STUDENT_COUNT": "num_students",
    "FIVE_OR_FEWER_PERCENT": "five_or_fewer_days_absent_rate",
    "SIX_TO_FIFTEEN_PERCENT": "six_to_fifteen_days_absent_rate",
    "OVER_15_PERCENT": "over_15_days_absent_rate",
}
TIDY_CHRONIC_PREFIX = "CHRONIC_ABSENT_PERC"

# Era-detection signatures, most-specific first. The three tidy signatures
# are supersets of each other (#RPT_NAME > chronic columns > base), so order
# matters; the three wide signatures are disjoint identifier-casing variants.
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_8_tidy_rpt": ["#RPT_NAME", "LONG_SCHOOL_YEAR", "STUDENT_COUNT_ALL"],
    "era_5_7_tidy_chronic": [
        "LONG_SCHOOL_YEAR",
        "STUDENT_COUNT_ALL",
        "CHRONIC_ABSENT_PERC_ALL",
    ],
    "era_6_tidy": ["LONG_SCHOOL_YEAR", "STUDENT_COUNT_ALL"],
    "era_1_wide": ["SysSchoolID", "School Name", "Number of Students All"],
    "era_2_4_wide": ["sysschoolid", "schoolname", "Number of Students All"],
    "era_3_wide": ["SchoolID", "School Name", "Number of Students All"],
}

WIDE_ERAS = {"era_1_wide", "era_2_4_wide", "era_3_wide"}
# Every non-wide signature is tidy (era_5_7_tidy_chronic / era_6_tidy /
# era_8_tidy_rpt) — derived so it can never drift from the dispatch in
# transform_file(), which routes wide eras to _transform_wide and the rest
# to _transform_tidy.
TIDY_ERAS = frozenset(ERA_SIGNATURES) - WIDE_ERAS

# Era 8 (2023-2025) is read raw and decoded per cell (see _read_era8_raw and
# the module docstring): TFS in a count = suppressed 1-9, TFS in a rate = 0.0,
# an empty cell = zero-student subgroup (count 0, rates undefined).
ERA_8 = "era_8_tidy_rpt"
ERA8_SUPPRESSION_LITERAL = "TFS"
# Numeric-token shape accepted by the Era 8 decode ("558", "99.5", ".2").
ERA8_NUMERIC_RE = r"^-?(\d+\.?\d*|\.\d+)$"

# Tidy eras whose published 0 is the source's suppression code: 2011-2020
# (era_6_tidy and the 2011 / 2018-2020 files of era_5_7_tidy_chronic; the
# 2021-2022 files of that era publish TFS instead, so the mask is a no-op
# there). Era 8 is excluded — its zero-student encoding is the empty cell,
# decoded to a real 0 that must survive.
SUB_THRESHOLD_ZERO_ERAS = TIDY_ERAS - {ERA_8}

# Temporary per-row column carrying the source file's era from
# transform_file() through harmonize/dedup to the §4b masks — the
# sub-threshold-zero count mask is conditioned on the era, never on a year
# range. Dropped in main() before manifest stats and export.
ERA_COLUMN = "_era"

# Wide-era identifier columns per era: (entity_id_col, entity_name_col).
WIDE_ID_COLUMNS: dict[str, tuple[str, str]] = {
    "era_1_wide": ("SysSchoolID", "School Name"),
    "era_2_4_wide": ("sysschoolid", "schoolname"),
    "era_3_wide": ("SchoolID", "School Name"),
}

# Gold fact column order. `detail_level` is carried through dedup /
# geography-nulling / export-splitting, then dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "demographic",
    "num_students",
    "five_or_fewer_days_absent_rate",
    "six_to_fifteen_days_absent_rate",
    "over_15_days_absent_rate",
    "chronically_absent_rate",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "demographic": pl.Utf8,
    "num_students": pl.Int64,
    "five_or_fewer_days_absent_rate": pl.Float64,
    "six_to_fifteen_days_absent_rate": pl.Float64,
    "over_15_days_absent_rate": pl.Float64,
    "chronically_absent_rate": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS: list[str] = [
    "num_students",
    "five_or_fewer_days_absent_rate",
    "six_to_fifteen_days_absent_rate",
    "over_15_days_absent_rate",
    "chronically_absent_rate",
]

# The four percentage metrics (everything except num_students).
RATE_COLUMNS: list[str] = METRIC_COLUMNS[1:]

NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "demographic",
    "detail_level",
]

# The 15 canonical demographic keys this topic publishes in every year.
DEMOGRAPHIC_VALUES: list[str] = sorted(
    [
        "all",
        "asian_pacific_islander",
        "black",
        "economically_disadvantaged",
        "english_learners",
        "female",
        "hispanic",
        "male",
        "migrant",
        "multiracial",
        "native_american",
        "not_economically_disadvantaged",
        "students_with_disabilities",
        "students_without_disabilities",
        "white",
    ]
)

# The six mutually exclusive race buckets (combined Asian/PI convention).
RACE_BUCKET_KEYS: list[str] = [
    "asian_pacific_islander",
    "black",
    "hispanic",
    "multiracial",
    "native_american",
    "white",
]


# =============================================================================
# Casting helpers
# =============================================================================


def _to_float_expr(col: str) -> pl.Expr:
    """Cast an all-string bronze metric column to Float64.

    Suppression markers (TFS, blanks) already arrived as NULL from
    ``read_bronze_file``; ``strict=False`` nulls any other non-numeric
    residue instead of failing the cast.
    """
    return pl.col(col).str.strip_chars().cast(pl.Float64, strict=False)


def _to_rate_expr(col: str) -> pl.Expr:
    """Cast a 0-100 bronze percentage column onto the 0-1 proportion scale."""
    return _to_float_expr(col) / 100.0


def _to_int_expr(col: str) -> pl.Expr:
    """Cast an all-string bronze count column to Int64 via Float64.

    The Float64 hop tolerates decimal-formatted counts ("954.0" from Excel
    string reads) without silently nulling them; counts are integral so the
    Int64 cast is exact.
    """
    return _to_float_expr(col).cast(pl.Int64)


def _era8_count_expr(col: str) -> pl.Expr:
    """Decode an Era 8 raw count cell: numeric -> value, TFS -> NULL, empty -> 0.

    The empty cell is the source's zero-student-subgroup code (rates empty
    too); TFS is the suppressed 1-9 count. Requires the raw read from
    ``_read_era8_raw`` (nothing pre-nulled) and the residue guard in
    ``_transform_tidy`` (only numeric / TFS / empty tokens reach this cast).
    """
    cell = pl.col(col).str.strip_chars()
    return (
        pl.when(cell.is_null() | (cell == ""))
        .then(pl.lit(0))
        .when(cell == ERA8_SUPPRESSION_LITERAL)
        .then(None)
        .otherwise(cell.cast(pl.Float64, strict=False))
        .cast(pl.Int64)
    )


def _era8_rate_expr(col: str) -> pl.Expr:
    """Decode an Era 8 raw rate cell: numeric -> value / 100, TFS -> 0.0, empty -> NULL.

    TFS in an Era 8 rate cell is the source's zero encoding (2023-2025 print
    no explicit 0 in any rate column while 2021-2022 print hundreds, and on
    every row with a TFS tier the published tiers already sum to 100); an
    empty rate cell occurs only on zero-count rows, where the rate is
    undefined.
    """
    cell = pl.col(col).str.strip_chars()
    return (
        pl.when(cell.is_null() | (cell == ""))
        .then(None)
        .when(cell == ERA8_SUPPRESSION_LITERAL)
        .then(pl.lit(0.0))
        .otherwise(cell.cast(pl.Float64, strict=False) / 100.0)
        .cast(pl.Float64)
    )


def _read_era8_raw(path: Path, reference: pl.DataFrame, label: str) -> pl.DataFrame:
    """Re-read an Era 8 CSV so TFS and empty cells stay distinguishable.

    ``read_bronze_file`` nulls the TFS literal at read time (shared
    ``SUPPRESSION_VALUES``), which is right for 2021-2022 but collapses Era
    8's two codes into one. The raw re-read keeps every cell a string with
    nothing nulled (empty cells arrive as NULL, TFS as the literal). The
    shared reader's frame stays the read-loss authority; the raw frame must
    match it exactly in shape and column order or the transform halts.
    """
    raw = pl.read_csv(path, infer_schema_length=0, null_values=None)
    if raw.shape != reference.shape or raw.columns != reference.columns:
        raise ValueError(
            f"{label}: raw re-read shape {raw.shape} / columns differ from the "
            f"shared reader's {reference.shape} — cannot decode Era 8 cells"
        )
    # Single chunk, as the shared reader returns (D-28): a direct read_csv's
    # chunk layout follows the thread count, which can flip float sums by 1 ulp.
    return raw.rechunk()


def _guard_era8_cells(
    df: pl.DataFrame, count_cols: list[str], rate_cols: list[str], label: str
) -> None:
    """Hard-stop if an Era 8 file breaks the encoding the decode relies on.

    (1) Residue: every metric cell must be numeric, TFS, or empty — any other
    token would be silently nulled by the strict=False cast, so it halts the
    transform instead. (2) Whole-row zeros: an empty count must sit on a row
    whose rate cells are all empty, and an empty rate cell must sit on an
    empty-count row — the property that makes "empty = zero-student subgroup"
    the only reading; a violation means a new regime that must be analyzed.
    """
    for col in count_cols + rate_cols:
        cell = pl.col(col).str.strip_chars()
        residue = df.filter(
            cell.is_not_null()
            & (cell != "")
            & (cell != ERA8_SUPPRESSION_LITERAL)
            & ~cell.str.contains(ERA8_NUMERIC_RE)
        )
        if residue.height:
            raise ValueError(
                f"{label}: {residue.height} non-numeric, non-TFS token(s) in "
                f"{col} (e.g. {residue[col].head(5).to_list()}) — extend the "
                "Era 8 decode before trusting this file"
            )
    for suffix in TIDY_DEMOGRAPHIC_SUFFIXES:
        count_empty = _era8_is_empty(f"STUDENT_COUNT_{suffix}")
        rate_empty = [
            _era8_is_empty(c)
            for c in rate_cols
            if c.endswith(f"_{suffix}")
            and c.removesuffix(f"_{suffix}")
            in (*TIDY_METRIC_PREFIXES, TIDY_CHRONIC_PREFIX)
        ]
        broken = df.filter(
            (count_empty & ~pl.all_horizontal(rate_empty))
            | (~count_empty & pl.any_horizontal(rate_empty))
        )
        if broken.height:
            raise ValueError(
                f"{label}: {broken.height} row(s) where an empty "
                f"STUDENT_COUNT_{suffix} and empty rate cells do not travel "
                "together — the Era 8 empty-cell-is-zero decode no longer holds"
            )


def _era8_is_empty(col: str) -> pl.Expr:
    """True where an Era 8 raw cell is empty (NULL or whitespace-only)."""
    cell = pl.col(col).str.strip_chars()
    return cell.is_null() | (cell == "")


def _require_columns(df: pl.DataFrame, required: list[str], label: str) -> None:
    """Raise if any expected bronze column is absent (rename-coverage guard).

    An unmatched source column silently becomes NULL in gold — the most
    common data-loss bug — so every expected metric column is asserted
    present before any selection happens.
    """
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"{label}: expected bronze column(s) missing: {missing}. "
            f"Present: {df.columns}"
        )


# =============================================================================
# Shared demographic normalization (§5 / §5b)
# =============================================================================


def _normalize_demographics(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Normalize ``_demographic_raw`` to the canonical ``demographic`` column.

    Applies the §5b topic-local remap first — bare "Asian"/"ASIAN" becomes
    "Asian/Pacific Islander" (the math test proves the combined bucket; see
    module docstring) — then the shared canonical path. The manifest records
    the effective alias slice with the override substituted, so the review
    sees ASIAN -> asian_pacific_islander explicitly.
    """
    df = df.with_columns(
        pl.col("_demographic_raw").replace(ASIAN_PI_REMAP).alias("_demographic_src")
    ).with_columns(
        normalize_demographic_column("_demographic_src").alias("demographic")
    )
    observed_upper = {
        str(v).strip().upper()
        for v in df["_demographic_raw"].drop_nulls().unique().to_list()
    }
    effective_map = {
        k: v for k, v in DEMOGRAPHIC_ALIASES.items() if k in observed_upper
    }
    # Document the topic-local §5b override in the manifest's map_used.
    if "ASIAN" in observed_upper:
        effective_map["ASIAN"] = "asian_pacific_islander"
    manifest.record_categorical(
        column="demographic",
        map_dict=effective_map,
        bronze_series=df["_demographic_raw"],
        gold_series=df["demographic"],
    )
    return df


# =============================================================================
# Wide era (2004-2010): unpivot 60 metric columns to tidy rows
# =============================================================================


def _drop_corrupt_trailing_repaste_block(
    df: pl.DataFrame, id_col: str, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Drop a corrupted trailing re-paste block marked by an unkeyable row.

    Known case (2004): the file's last 23 lines re-publish the rows for
    districts 754-756 — a partial line carrying only the tail of the intact
    754:197 record (no entity key, values misaligned), then 21 byte-identical
    duplicate lines, then a final line that is a TRUNCATED copy of the intact
    756:101 record (52 of 62 fields; its last field is cut from "42.4" to
    "42", so it diverges from the original and would trip the collision
    guard). Every key in the block has an intact earlier row, so dropping
    the whole block loses nothing.

    Detection is evidence-based, not positional: the first NULL/blank entity
    key marks the block start, and the function HARD-STOPS unless every
    keyed row at or after that point duplicates an entity key seen earlier
    in the file — a novel key would mean real data after the corruption
    marker, which must be analyzed, not dropped.
    """
    bad = pl.col(id_col).is_null() | (pl.col(id_col).str.strip_chars() == "")
    if df.filter(bad).height == 0:
        return df

    df = df.with_row_index("_idx")
    block_start = int(df.filter(bad)["_idx"].min())
    intact = df.filter(pl.col("_idx") < block_start)
    block = df.filter(pl.col("_idx") >= block_start)
    block_keyed = block.filter(~bad)

    # Hard-stop guard: the block must be a pure re-paste of earlier keys.
    novel = block_keyed.join(
        intact.select(pl.col(id_col).str.strip_chars().alias(id_col)).unique(),
        left_on=pl.col(id_col).str.strip_chars(),
        right_on=id_col,
        how="anti",
    )
    if novel.height:
        raise ValueError(
            f"Year {year}: {novel.height} row(s) after the unkeyable corruption "
            f"marker carry entity keys not seen earlier in the file "
            f"({novel[id_col].head(5).to_list()}) — not a pure re-paste block; "
            f"investigate before dropping."
        )

    n_unkeyable = block.height - block_keyed.height
    manifest.record_filtered(
        year, n_unkeyable, "corrupt_partial_record_missing_entity_id"
    )
    manifest.record_filtered(
        year, block_keyed.height, "corrupt_trailing_repaste_block_duplicates"
    )
    logger.warning(
        "Year %d: dropping corrupted trailing re-paste block of %d row(s) "
        "(%d unkeyable partial + %d duplicate re-pastes of intact earlier "
        "rows, incl. one truncated copy); keys: %s",
        year,
        block.height,
        n_unkeyable,
        block_keyed.height,
        sorted(block_keyed[id_col].unique().to_list())[:25],
    )
    return intact.drop("_idx")


def _transform_wide(
    df: pl.DataFrame,
    year: int,
    era: str,
    manifest: TransformManifest,
    label: str,
) -> pl.DataFrame:
    """Transform one wide-era file (2004-2010) to gold shape.

    Unpivots the 60 metric columns (4 metrics x 15 demographic labels) into
    one row per entity x demographic, deriving the detail level from the
    compound ``district:school`` key pattern (ALL:ALL = state, X:ALL =
    district, else school).
    """
    id_col, _name_col = WIDE_ID_COLUMNS[era]
    expected = [id_col] + [
        f"{prefix} {demo}"
        for demo in WIDE_DEMOGRAPHIC_LABELS
        for prefix in WIDE_METRIC_PREFIXES
    ]
    _require_columns(df, expected, label)

    df = _drop_corrupt_trailing_repaste_block(df, id_col, year, manifest)

    # Compound-key parsing: "{district}:{school}". Guard the 2-part shape so
    # a malformed key can never silently mis-derive geography.
    df = df.with_columns(pl.col(id_col).str.strip_chars().str.split(":").alias("_p"))
    bad_keys = df.filter(pl.col("_p").list.len() != 2)
    if bad_keys.height:
        raise ValueError(
            f"{label}: {bad_keys.height} row(s) with malformed entity key: "
            f"{bad_keys[id_col].head(5).to_list()}"
        )
    df = df.with_columns(
        pl.col("_p").list.get(0).alias("_district_raw"),
        pl.col("_p").list.get(1).alias("_school_raw"),
    ).with_columns(
        # Detail level from the sentinel pattern: ALL:ALL = state,
        # {district}:ALL = district aggregate, else school.
        pl.when(pl.col("_district_raw") == GEOGRAPHY_SENTINEL)
        .then(pl.lit("state"))
        .when(pl.col("_school_raw") == GEOGRAPHY_SENTINEL)
        .then(pl.lit("district"))
        .otherwise(pl.lit("school"))
        .alias("detail_level"),
        # ALL sentinels -> NULL; zfill pads 3-digit district / 4-digit school
        # codes and passes 7-digit charter codes (present from 2010) through
        # unchanged. Wide-era school codes are unpadded ("103" -> "0103").
        pl.when(pl.col("_district_raw") == GEOGRAPHY_SENTINEL)
        .then(None)
        .otherwise(pl.col("_district_raw").str.zfill(3))
        .alias("district_code"),
        pl.when(pl.col("_school_raw") == GEOGRAPHY_SENTINEL)
        .then(None)
        .otherwise(pl.col("_school_raw").str.zfill(4))
        .alias("school_code"),
    )

    # Unpivot: one sub-frame per demographic label, then concat. Chronic
    # absence is never published in the wide era — typed NULL by design.
    logger.info(
        "%s: chronic-absence columns not published in the wide era — "
        "emitting NULL chronically_absent_rate",
        label,
    )
    frames = [
        df.select(
            pl.lit(year).cast(pl.Int32).alias("year"),
            pl.col("district_code"),
            pl.col("school_code"),
            pl.lit(demo).alias("_demographic_raw"),
            _to_int_expr(f"Number of Students {demo}").alias("num_students"),
            _to_rate_expr(f"5 or Fewer Days Absent {demo}").alias(
                "five_or_fewer_days_absent_rate"
            ),
            _to_rate_expr(f"6 to 15 Days Absent {demo}").alias(
                "six_to_fifteen_days_absent_rate"
            ),
            _to_rate_expr(f"More than 15 Days Absent {demo}").alias(
                "over_15_days_absent_rate"
            ),
            pl.lit(None).cast(pl.Float64).alias("chronically_absent_rate"),
            pl.col("detail_level"),
        )
        for demo in WIDE_DEMOGRAPHIC_LABELS
    ]
    out = _normalize_demographics(pl.concat(frames), manifest)
    return out.select(STANDARD_COLUMNS)


# =============================================================================
# Tidy era (2011-2025): suffix-driven melt of demographic column groups
# =============================================================================


def _reclassify_mislabeled_aggregates(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Reclassify "School" rows carrying the INSTN_NUMBER=ALL sentinel (§4.3c).

    The ALL sentinel marks an aggregate row by definition, so a School-labeled
    row with it is a source mislabeling of a district aggregate. Known case:
    the 2022 file mislabels the district-aggregate rows of two state-charter
    districts — 7830627 (State Charter Schools II- Atlanta SMART Academy) and
    7830636 (State Charter Schools II- Northwest Classical Academy), 2 rows,
    neither with a genuine District twin — the same defect documented for the
    GOSA dropout_rate_7_12 2022 file. Applied generically because the
    sentinel itself is the proof; the collision guard in main() catches any
    clash with a genuine district row.
    """
    mislabeled = (pl.col("detail_level") == "school") & (
        pl.col("INSTN_NUMBER").str.strip_chars() == GEOGRAPHY_SENTINEL
    )
    mislabeled_df = df.filter(mislabeled)
    if mislabeled_df.height:
        affected = mislabeled_df["SCHOOL_DSTRCT_CD"].unique().sort().to_list()
        # Manifest artifact: the data review verifies repairs from here.
        manifest.record_reclassified(
            year, mislabeled_df.height, "school_labeled_aggregate_to_district"
        )
        logger.warning(
            "Year %d: reclassifying %d School-labeled row(s) carrying the "
            "INSTN_NUMBER=ALL aggregate sentinel to district detail "
            "(districts: %s) — source mislabeling, see module docstring",
            year,
            mislabeled_df.height,
            affected,
        )
        df = df.with_columns(
            pl.when(mislabeled)
            .then(pl.lit("district"))
            .otherwise(pl.col("detail_level"))
            .alias("detail_level")
        )
    return df


def _validate_era8_constants(df: pl.DataFrame, label: str) -> None:
    """Hard-stop if Era 8's constant #RPT_NAME column carries unexpected values.

    Anything other than "Attendance" means non-attendance report rows are
    mixed into this topic's bronze and must be analyzed, not silently kept.
    """
    rpt_names = df["#RPT_NAME"].drop_nulls().unique().to_list()
    if rpt_names != ["Attendance"]:
        raise ValueError(f"{label}: unexpected #RPT_NAME values {rpt_names}")


def _transform_tidy(
    df: pl.DataFrame,
    year: int,
    era: str,
    manifest: TransformManifest,
    label: str,
) -> pl.DataFrame:
    """Transform one tidy-era file (2011-2025) to gold shape.

    Each bronze row is one entity at one detail level; the 15 demographic
    groups live as column-name suffixes and are melted to one gold row per
    entity x demographic. Era 6 (2012-2017) lacks the chronic-absence
    columns entirely (logged, emitted as typed NULL).
    """
    # Only these columns are carried. GRADES_SERVED_DESC (grade span served)
    # and the entity names are institution metadata (names live in the
    # dimension tables); Era 8's constant #RPT_NAME is guarded, then unused.
    expected = ["DETAIL_LVL_DESC", "SCHOOL_DSTRCT_CD", "INSTN_NUMBER"] + [
        f"{prefix}_{suffix}"
        for suffix in TIDY_DEMOGRAPHIC_SUFFIXES
        for prefix in TIDY_METRIC_PREFIXES
    ]
    _require_columns(df, expected, label)
    if era == ERA_8:
        _validate_era8_constants(df, label)

    # Chronic columns exist in 2011 + 2018-2025 only. If present, all 15
    # suffixes must be present (partial coverage would be a rename bug).
    has_chronic = f"{TIDY_CHRONIC_PREFIX}_ALL" in df.columns
    if has_chronic:
        _require_columns(
            df,
            [f"{TIDY_CHRONIC_PREFIX}_{s}" for s in TIDY_DEMOGRAPHIC_SUFFIXES],
            label,
        )
    elif era == ERA_8:
        raise ValueError(f"{label}: Era 8 file without {TIDY_CHRONIC_PREFIX}_* columns")
    else:
        # Expected for Era 6 (2012-2017) per the structure doc; the log line
        # surfaces the fallback in case it ever fires for another year.
        logger.info(
            "%s: no %s_* columns — emitting NULL chronically_absent_rate",
            label,
            TIDY_CHRONIC_PREFIX,
        )

    # Detail level: State/District/School -> state/district/school. Unmapped
    # values become NULL and surface via the manifest's unmapped guard.
    df = df.with_columns(
        pl.col("DETAIL_LVL_DESC")
        .replace_strict(DETAIL_LEVEL_MAP, default=None)
        .alias("detail_level")
    )
    manifest.record_categorical(
        column="detail_level",
        map_dict=DETAIL_LEVEL_MAP,
        bronze_series=df["DETAIL_LVL_DESC"],
        gold_series=df["detail_level"],
    )

    # Source mislabeling repair (2022): aggregate rows labeled School.
    df = _reclassify_mislabeled_aggregates(df, year, manifest)

    # Geography keys: ALL sentinels -> NULL; zfill pads 3-digit district /
    # 4-digit school codes and passes 7-digit charter codes through unchanged.
    district_clean = pl.col("SCHOOL_DSTRCT_CD").str.strip_chars()
    school_clean = pl.col("INSTN_NUMBER").str.strip_chars()
    df = df.with_columns(
        pl.when(district_clean == GEOGRAPHY_SENTINEL)
        .then(None)
        .otherwise(district_clean.str.zfill(3))
        .alias("district_code"),
        pl.when(school_clean == GEOGRAPHY_SENTINEL)
        .then(None)
        .otherwise(school_clean.str.zfill(4))
        .alias("school_code"),
    )

    # Era 8 cells are decoded (empty count -> 0, TFS count -> NULL, TFS rate
    # -> 0.0) from the raw read; every other tidy era casts the shared
    # reader's frame (TFS/blank already NULL). The decode is ledgered per
    # year (empty counts) and per year x column (TFS rates) so the review
    # can verify the restored zeros from the manifest.
    if era == ERA_8:
        count_expr, rate_expr = _era8_count_expr, _era8_rate_expr
        _ledger_era8_decode(df, year, manifest, label)
    else:
        count_expr, rate_expr = _to_int_expr, _to_rate_expr

    frames = [
        df.select(
            pl.lit(year).cast(pl.Int32).alias("year"),
            pl.col("district_code"),
            pl.col("school_code"),
            pl.lit(suffix).alias("_demographic_raw"),
            count_expr(f"STUDENT_COUNT_{suffix}").alias("num_students"),
            rate_expr(f"FIVE_OR_FEWER_PERCENT_{suffix}").alias(
                "five_or_fewer_days_absent_rate"
            ),
            rate_expr(f"SIX_TO_FIFTEEN_PERCENT_{suffix}").alias(
                "six_to_fifteen_days_absent_rate"
            ),
            rate_expr(f"OVER_15_PERCENT_{suffix}").alias("over_15_days_absent_rate"),
            (
                rate_expr(f"{TIDY_CHRONIC_PREFIX}_{suffix}")
                if has_chronic
                else pl.lit(None).cast(pl.Float64)
            ).alias("chronically_absent_rate"),
            pl.col("detail_level"),
        )
        for suffix in TIDY_DEMOGRAPHIC_SUFFIXES
    ]
    out = _normalize_demographics(pl.concat(frames), manifest)
    return out.select(STANDARD_COLUMNS)


def _ledger_era8_decode(
    df: pl.DataFrame, year: int, manifest: TransformManifest, label: str
) -> None:
    """Guard the Era 8 encoding, then record both decodes on the manifest.

    Counts are cells of the raw frame; after the melt each cell is exactly
    one gold row, so the ledger reads as gold rows repaired in place:
    ``era8_empty_count_decoded_as_zero`` (num_students 0 restored) and
    ``era8_tfs_rate_decoded_as_zero:<gold column>`` (0.0 restored).
    """
    count_cols = [f"STUDENT_COUNT_{s}" for s in TIDY_DEMOGRAPHIC_SUFFIXES]
    rate_prefixes = {
        **{k: v for k, v in TIDY_METRIC_PREFIXES.items() if k != "STUDENT_COUNT"},
        TIDY_CHRONIC_PREFIX: "chronically_absent_rate",
    }
    rate_cols = [
        f"{prefix}_{s}" for prefix in rate_prefixes for s in TIDY_DEMOGRAPHIC_SUFFIXES
    ]
    _guard_era8_cells(df, count_cols, rate_cols, label)

    n_empty_counts = int(
        df.select(pl.sum_horizontal([_era8_is_empty(c) for c in count_cols]))
        .to_series()
        .sum()
    )
    manifest.record_reclassified(
        year, n_empty_counts, "era8_empty_count_decoded_as_zero"
    )
    for prefix, gold_col in rate_prefixes.items():
        n_tfs = int(
            df.select(
                pl.sum_horizontal(
                    [
                        pl.col(f"{prefix}_{s}").str.strip_chars()
                        == ERA8_SUPPRESSION_LITERAL
                        for s in TIDY_DEMOGRAPHIC_SUFFIXES
                    ]
                )
            )
            .to_series()
            .sum()
        )
        manifest.record_reclassified(
            year, n_tfs, f"era8_tfs_rate_decoded_as_zero:{gold_col}"
        )
    logger.info(
        "%s: Era 8 decode — %d empty count cell(s) -> 0 (zero-student "
        "subgroups); TFS rate cells -> 0.0 recorded per column",
        label,
        n_empty_counts,
    )


# =============================================================================
# Per-file dispatch
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read one bronze file, detect its era, and transform it to gold shape.

    Year resolution: wide-era files carry no year column, so the filename
    year (= school-year ending year, confirmed by year-over-year enrollment
    changes for the same school) is authoritative. Tidy-era files carry
    exactly one LONG_SCHOOL_YEAR whose ending year must agree with the
    filename year, so a misnamed file cannot silently mislabel a whole year.

    The returned frame carries the detected era in ``ERA_COLUMN`` so the
    era-conditioned §4b mask in main() never has to infer it from the year.
    """
    # All-string read: geography codes keep leading zeros and the ALL
    # sentinels are never schema-inference casualties; TFS/blank suppression
    # arrives as NULL (Era 8 is re-read raw below). XLS/XLSX (incl. the two
    # XLS-mislabeled-.csv files, dispatched by magic bytes) are read
    # dtype=str by read_bronze_file.
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    filename_year = extract_year_from_filename(path.name)
    if filename_year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")
    manifest.record_read_loss(
        filename_year, path.name, loss["raw_rows"], loss["parsed_rows"]
    )

    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        raise ValueError(f"{path.name}: no era signature matched columns {df.columns}")
    label = f"{era} {path.name}"
    if era == ERA_8:
        # Era 8 distinguishes TFS (suppressed / zero rate) from an empty cell
        # (zero-student subgroup); the shared reader collapses both to NULL,
        # so the file is re-read raw (shape-checked against the shared frame,
        # which remains the read-loss authority) and decoded per cell.
        df = _read_era8_raw(path, df, label)

    if era in WIDE_ERAS:
        year = filename_year
    else:
        # Exactly one LONG_SCHOOL_YEAR value per file; its ending year must
        # agree with the filename year.
        school_years = df["LONG_SCHOOL_YEAR"].drop_nulls().unique().to_list()
        if len(school_years) != 1:
            raise ValueError(
                f"{path.name}: expected one LONG_SCHOOL_YEAR, got {school_years}"
            )
        year = parse_school_year(school_years[0])
        if year != filename_year:
            raise ValueError(
                f"{path.name}: LONG_SCHOOL_YEAR ending year {year} disagrees "
                f"with filename year {filename_year}"
            )

    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)
    logger.info("Processing %s as %s (year %d)", path.name, era, year)

    if era in WIDE_ERAS:
        out = _transform_wide(df, year, era, manifest, label)
    else:
        out = _transform_tidy(df, year, era, manifest, label)
    # Carry the file's era to the §4b masks (dropped before export).
    return out.with_columns(pl.lit(era).alias(ERA_COLUMN))


# =============================================================================
# §4b masks
# =============================================================================


def _null_zero_population_placeholder_rates(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL placeholder 0.0 rates published on count = 0 rows (§4b).

    In 2005-2020 the source publishes 0 for every percentage metric when a
    demographic subgroup reads num_students = 0 (all rates exactly 0.0 or
    blank). The three tiers of a real population must sum to ~1.0, so an
    all-zero set proves a placeholder, not a measurement — the rates are
    undefined for an empty (or suppressed) denominator. Rates become NULL;
    the row is kept. 2004 already publishes NULL here, so this makes all
    eras consistent.

    What the count = 0 itself means differs by era: a real empty subgroup in
    the wide era (2005-2010 — counts are published down to 1) and the
    source's fewer-than-10-students suppression code in the tidy era
    (2011-2020 — see ``_null_sub_threshold_zero_counts``, which runs after
    this mask and NULLs those counts). The manifest therefore records this
    mask per era under two reasons: ``zero_population_placeholder_zero_rate``
    (wide) and ``zero_or_sub_threshold_placeholder_zero_rate`` (tidy).
    """
    placeholder = (
        (pl.col("num_students") == 0)
        & pl.all_horizontal(
            [pl.col(c).is_null() | (pl.col(c) == 0.0) for c in RATE_COLUMNS]
        )
        & pl.any_horizontal([pl.col(c).is_not_null() for c in RATE_COLUMNS])
    )
    affected = df.filter(placeholder)
    if affected.height:
        logger.warning(
            "§4b: NULLing placeholder zero rates on %d count=0 row(s)",
            affected.height,
        )
        for eras, reason in (
            (WIDE_ERAS, "zero_population_placeholder_zero_rate"),
            (TIDY_ERAS, "zero_or_sub_threshold_placeholder_zero_rate"),
        ):
            era_hit = affected.filter(pl.col(ERA_COLUMN).is_in(sorted(eras)))
            for col in RATE_COLUMNS:
                col_hit = era_hit.filter(pl.col(col).is_not_null())
                if col_hit.height:
                    manifest.record_masked(
                        col,
                        col_hit.height,
                        reason,
                        years=sorted(col_hit["year"].unique().to_list()),
                    )
        df = df.with_columns(
            [
                pl.when(placeholder).then(None).otherwise(pl.col(c)).alias(c)
                for c in RATE_COLUMNS
            ]
        )
    return df


def _null_impossible_zero_num_students(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL num_students = 0 published alongside non-zero rates (§4b).

    2023-2025 publish STUDENT_COUNT_FEMALE = 0 with non-zero attendance
    rates at a handful of tiny special-population schools (5 / 6 / 4 rows).
    A zero-student population cannot carry non-zero rates; the published
    non-zero rates themselves prove the population is non-empty
    (corroborated by ALL-minus-MALE arithmetic where sibling counts are
    published — 8 of 15 rows; the other 7 have TFS-suppressed siblings), so
    the count is the impossible value — a sub-threshold count published as
    0 instead of TFS. The count becomes NULL; the published rates are kept.
    Disjoint from the placeholder mask (which requires all rates 0/NULL).
    """
    impossible = (pl.col("num_students") == 0) & pl.any_horizontal(
        [pl.col(c).is_not_null() & (pl.col(c) > 0) for c in RATE_COLUMNS]
    )
    affected = df.filter(impossible)
    if affected.height:
        manifest.record_masked(
            "num_students",
            affected.height,
            "impossible_zero_count_with_published_rates",
            years=sorted(affected["year"].unique().to_list()),
        )
        logger.warning(
            "§4b: NULLing num_students on %d row(s) where count=0 "
            "contradicts published non-zero rates (demographics: %s)",
            affected.height,
            affected["demographic"].unique().to_list(),
        )
        df = df.with_columns(
            pl.when(impossible)
            .then(None)
            .otherwise(pl.col("num_students"))
            .alias("num_students")
        )
    return df


def _null_sub_threshold_zero_counts(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL num_students = 0 on tidy-era rows: the source's suppression code (§4b).

    In the tidy-era files before TFS (2011-2020) the source publishes 0 for
    the count and every rate whenever a subgroup has fewer than 10 students
    (or none). Evidence: the school-level minimum non-zero count is exactly
    10 in every year 2011-2025 (1 in every year 2004-2010); zero-count
    school rows jump from ~3,500 per year to ~8,000 at the 2010 -> 2011
    boundary and vanish in 2021 when the identical cells become TFS; and
    within single files 157-177 (district, demographic) groups per year
    carry a district count above 0 while every school row reads 0 (2015
    district 633 native_american = 251 across 111 schools). A 0 that cannot
    be told apart from 1-9 students is a suppressed cell, not a count, so it
    becomes NULL — the same encoding the identical cells get from 2021 on
    (TFS -> NULL). The row is kept.

    Conditioned on the file's era (``ERA_COLUMN`` in
    ``SUB_THRESHOLD_ZERO_ERAS``), never on a year range: wide-era zeros
    (2004-2010) are real and untouched; the 2021-2022 files publish no zeros
    (TFS instead), so the rule is a no-op there; Era 8 (2023-2025) is
    excluded because its zeros are decoded from the source's empty-cell code
    for a zero-student subgroup and are real. Runs AFTER the two masks that
    key on num_students = 0: the placeholder-rate mask has already NULLed
    the rates on these rows (asserted below — a surviving published rate
    would mean the masks ran out of order), and the 2023-2025
    impossible-count rows keep their own manifest provenance.
    """
    sub_threshold = pl.col(ERA_COLUMN).is_in(sorted(SUB_THRESHOLD_ZERO_ERAS)) & (
        pl.col("num_students") == 0
    )
    affected = df.filter(sub_threshold)
    if not affected.height:
        return df

    leaked = affected.filter(
        pl.any_horizontal([pl.col(c).is_not_null() for c in RATE_COLUMNS])
    )
    if leaked.height:
        raise ValueError(
            f"§4b: {leaked.height} tidy-era count=0 row(s) still carry a "
            "published rate — _null_zero_population_placeholder_rates must run "
            "before _null_sub_threshold_zero_counts"
        )

    years = sorted(affected["year"].unique().to_list())
    manifest.record_masked(
        "num_students",
        affected.height,
        "sub_threshold_count_published_as_zero",
        years=years,
    )
    by_level = dict(
        affected.group_by("detail_level").len().sort("detail_level").iter_rows()
    )
    logger.warning(
        "§4b: NULLing num_students on %d tidy-era row(s) published as 0 — the "
        "source's fewer-than-10-students suppression code (years %s; by "
        "detail level %s)",
        affected.height,
        years,
        by_level,
    )
    return df.with_columns(
        pl.when(sub_threshold)
        .then(None)
        .otherwise(pl.col("num_students"))
        .alias("num_students")
    )


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for attendance."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform every bronze file (read-loss accounted per file).
    all_dfs: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR):
        result = transform_file(path, manifest)
        if result is not None and result.height > 0:
            all_dfs.append(result)
    if not all_dfs:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    # 2. Harmonize columns/dtypes across eras and concatenate. The temporary
    # era column rides along for the era-conditioned §4b mask in step 4.
    all_dfs = harmonize_columns(
        all_dfs,
        [*STANDARD_COLUMNS, ERA_COLUMN],
        {**TARGET_TYPES, ERA_COLUMN: pl.Utf8},
    )
    combined = pl.concat(all_dfs)
    logger.info("Combined %d rows across %d files", combined.height, len(all_dfs))

    # 2b. Single-school charters whose district row the source omits
    # (2018 on): copy the one school's rows to the district level (D-9; see
    # the module docstring). Before the collision guard so it sees them.
    combined = add_single_school_charter_district_rows(combined, manifest=manifest)

    # 3. Collision guard BEFORE dedup: duplicate keys with divergent metrics
    # mean an alias/parsing bug and must raise, not be deduped away. The
    # known duplicates (2004 trailing re-paste block, 2009 republished
    # charter aggregates) are byte-identical, so they pass the guard.
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: each bronze file is a distinct school year with no overlap
    # across files; the only duplicate keys are byte-identical republished
    # rows, so the winner is value-identical. sort_col="num_students" is the
    # documented safety net: prefer a reported (non-null, larger) count.
    pre_dedup = dict(combined.group_by("year").len().iter_rows())
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code", "demographic"],
        district_keys=["year", "district_code", "demographic"],
        state_keys=["year", "demographic"],
        sort_col="num_students",
    )
    # Surface the dedup removals as explicit manifest provenance per year.
    post_dedup = dict(combined.group_by("year").len().iter_rows())
    for year in sorted(pre_dedup):
        removed = pre_dedup[year] - post_dedup.get(year, 0)
        if removed > 0:
            manifest.record_filtered(
                year, removed, "exact_duplicate_republished_rows_deduped"
            )

    # 4. Geography nulling (shared domain rules), then the three §4b masks
    # (after dedup/geography, before manifest stats and export). Order
    # matters: the placeholder-rate mask and the impossible-count mask both
    # key on num_students = 0, so the sub-threshold mask — which NULLs those
    # very counts on tidy-era rows — runs last. The era column has served
    # its purpose once the masks are done and is dropped here.
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    combined = _null_zero_population_placeholder_rates(combined, manifest)
    combined = _null_impossible_zero_num_students(combined, manifest)
    combined = _null_sub_threshold_zero_counts(combined, manifest)
    combined = combined.drop(ERA_COLUMN)

    # Pre-export sanity. NULL-rate differences across years are expected and
    # documented: the suppression regime changes by era (0-coded
    # sub-threshold counts in 2011-2020, masked; row-level TFS in 2021-2022;
    # per-cell TFS in 2023-2025 with empty cells decoded to real zeros) and
    # the placeholder-rate mask adds NULLs in 2005-2020 — num_students reads
    # ~22% NULL in 2011-2022 and ~12% in 2023-2025 (see module docstring).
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

    Kept out of ``main()`` so the pipeline flow stays readable. The column
    declaration order MUST match STANDARD_COLUMNS minus ``detail_level``.
    The absentee-tier partition check is pre-registered in the emitter's
    DOMAIN_QUALITY["attendance"] and is appended automatically — it is NOT
    duplicated here.
    """
    race_list = ", ".join(f"'{k}'" for k in RACE_BUCKET_KEYS)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Distribution of Georgia public-school students across three "
            "absentee tiers (5 or fewer, 6-15, and more than 15 days absent "
            "during the school year), plus a chronic-absence rate (10%% or "
            "more of enrolled days; published from 2018) and the student "
            "count in the denominator, for every school with official "
            "district and state rollups, by demographic subgroup "
            "(race/ethnicity, gender, economic status, English proficiency, "
            "migrant status, disability status). Published by GOEWS "
            "(formerly GOSA) for school years 2003-04 through 2024-25."
        ),
        title="Student Attendance and Chronic Absenteeism",
        summary=(
            "Student attendance tiers and chronic-absence rates by Georgia "
            "school, district, and demographic subgroup, 2004-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending (spring) calendar year of the school year (e.g. "
                    "2024 for 2023-24). 2011-2025 files carry a "
                    "LONG_SCHOOL_YEAR cross-checked against the filename; "
                    "2004-2010 files carry no year column, so the filename "
                    "year (verified as the ending year via year-over-year "
                    "enrollment continuity) is authoritative."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "601",
                "description": (
                    "GOSA district code (FK to districts dimension): 3-digit "
                    "zero-padded county/city codes or 7-digit state-charter "
                    "codes (present from 2010). NULL on state-level rows."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0103",
                "description": (
                    "GOSA school code, zero-padded to 4 characters (composite "
                    "FK to schools dimension with district_code; not globally "
                    "unique on its own). 2004-2010 sources publish unpadded "
                    "codes ('103'), zero-padded here to align with 2011-2025. "
                    "NULL on district- and state-level rows."
                ),
            },
            {
                "name": "demographic",
                "type": "string",
                "nullable": False,
                "example": "all",
                "validValues": DEMOGRAPHIC_VALUES,
                "short_description": (
                    "Student subgroup the row describes (race, gender, "
                    "economic status, English learner, migrant, or "
                    "disability); 'all' is every student."
                ),
                "description": (
                    "Demographic subgroup (FK to the global demographics "
                    "dimension); 15 subgroups in every year. Race buckets use "
                    "the combined asian_pacific_islander key (pre-1997 OMB "
                    "convention): the source publishes six race buckets with "
                    "a bare 'Asian' label and never a separate Pacific "
                    "Islander row, and the six buckets' state-level student "
                    "counts sum exactly to the 'all' total in every year "
                    "except 2013 (where they fall short by exactly 8 of 1.84M "
                    "students — an unallocated-records artifact, not a "
                    "dropped-Pacific-Islander population). 'all' is the "
                    "unfiltered total and overlaps every other value; "
                    "subgroups are mutually exclusive only within their own "
                    "category (race, gender, economic, English proficiency, "
                    "disability, migrant)."
                ),
            },
            {
                "name": "num_students",
                "type": "int64",
                "metric_component": "denominator",
                "unit": "count",
                "example": 954,
                "null_meaning": (
                    "Suppressed by the publisher (GOEWS, formerly GOSA) "
                    "for fewer than 10 students: in "
                    "2011-2020 the source published 0 for subgroups with "
                    "fewer than 10 students (or none) — NULLed as suppressed "
                    "(§4b); 2021-2022 TFS literals; 2023-2025 the TFS "
                    "literal only (an empty 2023-2025 cell is a real 0, not "
                    "NULL). Also masked: 15 rows in 2023-2025 published an "
                    "impossible count of 0 alongside non-zero rates."
                ),
                "description": (
                    "Number of students in the subgroup used as the "
                    "denominator for the rate metrics. What a published 0 "
                    "means depends on the era, and only real zeros survive "
                    "in gold: 2004-2010 — 0 is a real zero (the source "
                    "publishes counts down to 1); 2011-2020 — the source "
                    "published 0 for subgroups with fewer than 10 students "
                    "(or none): the school-level minimum non-zero count is "
                    "exactly 10 in every year from 2011 (1 in every year "
                    "through 2010) and district counts up to 251 sit above "
                    "all-zero school rows, so every 0 is NULLed as suppressed "
                    "(§4b); 2021-2022 — sub-threshold cells are TFS, NULL; "
                    "2023-2025 — TFS is the suppressed 1-9 count (NULL) and "
                    "an EMPTY cell is a zero-student subgroup, decoded to a "
                    "real 0 (every empty count sits on a row whose rate "
                    "cells are all empty, and on the complementary subgroups "
                    "all minus sibling equals 0 for 100% of the testable "
                    "empty cells — e.g. not_economically_disadvantaged at "
                    "schools where every student is economically "
                    "disadvantaged). Real zeros therefore exist in 2004-2010 "
                    "and 2023-2025 only. Second §4b mask: in 2023 (5 rows), "
                    "2024 (6 rows) and 2025 (4 rows) the source published "
                    "STUDENT_COUNT_FEMALE = 0 alongside non-zero published "
                    "rates at tiny special-population schools (e.g. East "
                    "DeKalb Special Education Center 2023: all=80, male=71, "
                    "female reads 0) — a zero population cannot carry "
                    "non-zero rates, so those counts are NULLed and the "
                    "rates kept."
                ),
            },
            {
                "name": "five_or_fewer_days_absent_rate",
                "type": "float64",
                "unit": "proportion",
                "example": 0.452,
                "null_meaning": (
                    "Suppressed by GOSA (blank cells in 2004; TFS on a "
                    "suppressed row in 2021-2022), undefined on a zero-student "
                    "subgroup (empty cells in 2023-2025, where num_students "
                    "is 0), or a placeholder 0 masked to NULL on a count=0 "
                    "row (2005-2020: a zero-population placeholder in "
                    "2005-2010; a zero-or-sub-threshold placeholder in "
                    "2011-2020, where the count is NULLed as well). A "
                    "2023-2025 TFS rate cell is NOT NULL — it is the "
                    "source's zero encoding, decoded to 0.0."
                ),
                "description": (
                    "Proportion of the subgroup absent five or fewer days "
                    "during the school year (0-1 scale; source publishes "
                    "0-100, divided by 100). Together with the 6-15 and "
                    "over-15 tiers it partitions the subgroup population "
                    "(sums to ~1.0). §4b mask: in 2005-2020 the source "
                    "publishes 0 for all rate metrics when the subgroup's "
                    "count reads 0 — a real empty subgroup in 2005-2010, a "
                    "subgroup with fewer than 10 students (or none) in "
                    "2011-2020; those placeholder zeros are NULLed (rates of "
                    "an empty or suppressed population are undefined; 2004 "
                    "already publishes NULL there). 2023-2025 zero encoding: "
                    "the source stopped printing 0 in the rate columns and "
                    "writes TFS in a tier whose numerator is zero (no "
                    "explicit 0 exists in any 2023-2025 rate column; on "
                    "every row with a TFS tier the published tiers already "
                    "sum to 100), so a 2023-2025 TFS rate cell is decoded "
                    "to 0.0 — including on rows whose count is TFS "
                    "(suppressed 1-9), where the rates are still published."
                ),
            },
            {
                "name": "six_to_fifteen_days_absent_rate",
                "type": "float64",
                "unit": "proportion",
                "example": 0.381,
                "null_meaning": (
                    "Suppressed by GOSA (blank cells in 2004; TFS on a "
                    "suppressed row in 2021-2022), undefined on a zero-student "
                    "subgroup (empty cells in 2023-2025, where num_students "
                    "is 0), or a placeholder 0 masked to NULL on a count=0 "
                    "row (2005-2020: a zero-population placeholder in "
                    "2005-2010; a zero-or-sub-threshold placeholder in "
                    "2011-2020, where the count is NULLed as well). A "
                    "2023-2025 TFS rate cell is NOT NULL — it is the "
                    "source's zero encoding, decoded to 0.0."
                ),
                "description": (
                    "Proportion of the subgroup absent six to fifteen days "
                    "during the school year (0-1 scale; source publishes "
                    "0-100, divided by 100). Middle tier of the three-tier "
                    "partition. Zero-or-sub-threshold placeholder zeros "
                    "NULLed in 2005-2020; 2023-2025 TFS rate cells decoded "
                    "to 0.0 (see five_or_fewer_days_absent_rate)."
                ),
            },
            {
                "name": "over_15_days_absent_rate",
                "type": "float64",
                "unit": "proportion",
                "example": 0.168,
                "null_meaning": (
                    "Suppressed by GOSA (blank cells in 2004; TFS on a "
                    "suppressed row in 2021-2022), undefined on a zero-student "
                    "subgroup (empty cells in 2023-2025, where num_students "
                    "is 0), or a placeholder 0 masked to NULL on a count=0 "
                    "row (2005-2020: a zero-population placeholder in "
                    "2005-2010; a zero-or-sub-threshold placeholder in "
                    "2011-2020, where the count is NULLed as well). A "
                    "2023-2025 TFS rate cell is NOT NULL — it is the "
                    "source's zero encoding, decoded to 0.0."
                ),
                "description": (
                    "Proportion of the subgroup absent more than fifteen "
                    "days during the school year (0-1 scale; source "
                    "publishes 0-100, divided by 100). Top tier of the "
                    "three-tier partition; often used as a chronic-"
                    "absenteeism proxy but distinct from "
                    "chronically_absent_rate (different cutoff definitions). "
                    "Zero-or-sub-threshold placeholder zeros NULLed in "
                    "2005-2020; 2023-2025 TFS rate cells decoded to 0.0 (see "
                    "five_or_fewer_days_absent_rate)."
                ),
            },
            {
                "name": "chronically_absent_rate",
                "type": "float64",
                "key_metric": True,
                "unit": "proportion",
                "example": 0.121,
                "short_description": (
                    "Share of the subgroup chronically absent (missing 10%% "
                    "or more of enrolled days), on a 0-1 scale; published from "
                    "2018."
                ),
                "null_meaning": (
                    "Not published before 2018 (no column 2004-2010 and "
                    "2012-2017; 2011's column holds only zero-or-sub-"
                    "threshold placeholders), suppressed (TFS on a "
                    "suppressed row in 2021-2022), undefined on a "
                    "zero-student subgroup (empty cells in 2023-2025, where "
                    "num_students is 0), or a zero-or-sub-threshold "
                    "placeholder 0 masked to NULL on a count=0 row "
                    "(2018-2020, where the count is NULLed as well). A "
                    "2023-2025 TFS cell is NOT NULL — it is the source's "
                    "zero encoding, decoded to 0.0."
                ),
                "description": (
                    "Proportion of the subgroup chronically absent — absent "
                    "10%% or more of enrolled days, the federal definition "
                    "(0-1 scale; source publishes 0-100, divided by 100). "
                    "Published 2018-2025 only: the column does not exist in "
                    "the 2004-2010 and 2012-2017 sources, and the 2011 "
                    "column's only non-null values are zero-or-sub-threshold "
                    "placeholder zeros on count=0 rows (masked to NULL), so "
                    "2004-2017 is entirely NULL. In 2023-2025 the source "
                    "writes TFS where no student in the subgroup was "
                    "chronically absent (it prints no explicit 0 in the "
                    "column; 1-student numerators such as 0.2%% of 558 are "
                    "published), so a 2023-2025 TFS cell is decoded to 0.0. "
                    "NOT equal to over_15_days_absent_rate — the cutoffs "
                    "differ (10%% of enrolled days vs a fixed 15-day count)."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        limitations=(
            "Suppressed cells are NULL (not zero), and the suppression regime "
            "changes by era: 2004 publishes the student count but blanks the "
            "tier rates for subgroups with fewer than 10 students (and blanks "
            "some cells outright, up to state level); 2005-2010 publish every "
            "count and rate down to a single student (no suppression — a 0 "
            "count is a real zero); 2011-2020 publish 0 for the count and "
            "every rate when a subgroup has fewer than 10 students (or none) "
            "— those 0 counts are NULLed as suppressed, so num_students is "
            "NULL on roughly a fifth of rows in those years and sums of "
            "school counts fall short of the district count by the "
            "suppressed students; 2021-2022 use the TFS (too few students) "
            "literal on every cell of a suppressed row; 2023-2025 use TFS "
            "only for a suppressed 1-9 count (NULL) and for a rate whose "
            "numerator is zero (decoded to 0.0), while an empty cell marks a "
            "zero-student subgroup (num_students = 0, rates NULL). In "
            "2011-2022 the count and the tier rates are always NULL "
            "together; in 2023-2025 a suppressed count sits under published "
            "rates, so 2023-2025 rates cannot be re-weighted by "
            "num_students where the count is NULL. Small-population "
            "subgroups (notably native_american and migrant) are therefore "
            "mostly NULL in 2011-2022, where the count and every rate are "
            "suppressed together. In 2023-2025 they split: a suppressed (TFS) "
            "count sits under published rates, and a zero-student subgroup "
            "reads num_students = 0 with NULL rates — in 2025 native_american "
            "has a NULL count on about 64% of rows but published rates on "
            "about 68%, and migrant reads num_students = 0 (rates NULL) on "
            "about 68% of rows with a suppressed count on about 23%. In 2018, "
            "2019 and 2025 a few first-year state-charter schools (6, 2 and "
            "3; 2025: districts 7820620, 7830648 and 7830649, 379 students) "
            "have a school row but no district row in the source file; "
            "their district row is a copy of the one school row (where the "
            "source does publish a single-school charter's district row, it "
            "equals the school row), so district rows sum to the state row "
            "in those years. "
            "Real zeros in num_students exist in "
            "2004-2010 and 2023-2025 only; most suppressed cells in the "
            "complementary subgroups (e.g. not_economically_disadvantaged "
            "at schools where every student is economically disadvantaged) "
            "are structural zeros, but the source does not distinguish 0 "
            "from 1-9 in 2011-2022. chronically_absent_rate is NULL for "
            "every year before 2018. Rate metrics are NULL (masked) on every "
            "num_students = 0 row. State rows have NULL district_code and "
            "school_code; district rows have NULL school_code. The race axis "
            "uses the combined asian_pacific_islander bucket — not comparable "
            "row-for-row with split-convention topics without aggregating "
            "those topics' asian + pacific_islander rows at query time. Two "
            "district-years publish an implausible absence profile for the "
            "whole district, kept as published: in 2014 every published "
            "tier rate for DeKalb County (644), on the district rows and "
            "every school row in every subgroup, is 100% five or fewer days "
            "absent and 0% in the other two tiers (55/32/12% at the district "
            "in 2013), and in 2004 every published five-or-fewer rate for "
            "Crawford County (639) and its three schools is 99.6-100% "
            "(62/30/8% at the district in 2005). Treat those two "
            "district-years' tier rates as unreliable. "
            "economically_disadvantaged (and so "
            "not_economically_disadvantaged) is not a like-for-like group "
            "across years: statewide it is 64% of students in 2019-2021, 54.5% "
            "in 2022, 63% in 2023 and 70% and 73% in 2024 and 2025, and Cobb "
            "County counts almost all of its students in the group in 2021 "
            "(114,112 of 114,145; 44% in 2019 and 2020, 25% in 2022, 46% in "
            "2023). GOEWS does not "
            "document these shifts; check the group's share of num_students "
            "before comparing it across years or districts."
        ),
        tags=SOURCE_TAGS,
        quality_checks=[
            {
                "name": "state_race_partition_sums_to_all",
                "description": (
                    "At the state level the six mutually exclusive race "
                    "buckets partition the student population: their "
                    "num_students values sum exactly to the 'all' total in "
                    "every year except 2013 (the §5b math test proving the "
                    "combined Asian/Pacific Islander convention). State "
                    "counts are never suppressed."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year FROM {object} "
                    "WHERE district_code IS NULL AND school_code IS NULL "
                    "AND year <> 2013 GROUP BY year HAVING "
                    f"SUM(CASE WHEN demographic IN ({race_list}) "
                    "THEN num_students ELSE 0 END) <> "
                    "MAX(CASE WHEN demographic = 'all' THEN num_students "
                    "END)) AS bad_years"
                ),
                "mustBe": 0,
            },
            {
                "name": "state_race_partition_2013_gap_is_8",
                "description": (
                    "The single race-partition exception: in 2013 the six "
                    "state-level race-bucket counts fall short of the 'all' "
                    "total by exactly 8 students (unallocated records, "
                    "0.0004%% of 1,837,279 — three orders of magnitude below "
                    "the expected Pacific Islander share, so not a dropped "
                    "population). Pinned exactly so any drift surfaces."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year FROM {object} "
                    "WHERE district_code IS NULL AND school_code IS NULL "
                    "AND year = 2013 GROUP BY year HAVING "
                    "MAX(CASE WHEN demographic = 'all' THEN num_students "
                    "END) - "
                    f"SUM(CASE WHEN demographic IN ({race_list}) "
                    "THEN num_students ELSE 0 END) <> 8) AS bad_years"
                ),
                "mustBe": 0,
            },
            {
                "name": "state_gender_partition_sums_to_all",
                "description": (
                    "At the state level male + female num_students sums "
                    "exactly to the 'all' total in every year (verified "
                    "across all 22 bronze years; state counts are never "
                    "suppressed)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year FROM {object} "
                    "WHERE district_code IS NULL AND school_code IS NULL "
                    "GROUP BY year HAVING "
                    "SUM(CASE WHEN demographic IN ('male', 'female') "
                    "THEN num_students ELSE 0 END) <> "
                    "MAX(CASE WHEN demographic = 'all' THEN num_students "
                    "END)) AS bad_years"
                ),
                "mustBe": 0,
            },
            {
                "name": "zero_population_rates_null",
                "description": (
                    "A subgroup with zero students has no defined rates: "
                    "every row with num_students = 0 — which, after the §4b "
                    "sub-threshold mask, exists only in 2004-2010 and "
                    "2023-2025 where 0 is a real zero — carries NULL for all "
                    "four rate metrics (enforces the §4b placeholder-rate "
                    "mask: the source's placeholder 0.0 rates for empty "
                    "subgroups in 2005-2010 are NULLed; 2004 already "
                    "publishes blanks there; 2023-2025 empty-cell zeros "
                    "carry empty rate cells)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_students = 0 "
                    "AND (five_or_fewer_days_absent_rate IS NOT NULL "
                    "OR six_to_fifteen_days_absent_rate IS NOT NULL "
                    "OR over_15_days_absent_rate IS NOT NULL "
                    "OR chronically_absent_rate IS NOT NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "chronically_absent_rate_null_through_2017",
                "description": (
                    "Chronic absence is published from 2018 only: the "
                    "2004-2010 and 2012-2017 sources have no chronic "
                    "column, and 2011's column holds only zero-or-sub-"
                    "threshold placeholders (masked). No non-NULL "
                    "chronically_absent_rate may exist before 2018."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year <= 2017 "
                    "AND chronically_absent_rate IS NOT NULL"
                ),
                "mustBe": 0,
            },
            {
                "name": "tidy_era_no_zero_counts",
                "description": (
                    "In 2011-2022 a published num_students of 0 is the "
                    "source's fewer-than-10-students suppression code "
                    "(2011-2020) or does not occur at all (2021-2022: TFS "
                    "instead), so no row in 2011-2022 may carry "
                    "num_students = 0 — the §4b sub-threshold mask NULLs "
                    "them. Real zeros exist in 2004-2010 and, decoded from "
                    "the source's empty-cell code, in 2023-2025."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year BETWEEN 2011 "
                    "AND 2022 AND num_students = 0"
                ),
                "mustBe": 0,
            },
            {
                "name": "count_and_tiers_co_null_2011_2022",
                "description": (
                    "In 2011-2022 the count and the three tier rates are "
                    "NULL together or published together: the 2011-2020 "
                    "source suppresses the count and its placeholder rates "
                    "as one unit (both §4b masks act on the same rows) and "
                    "the 2021-2022 TFS code is row-level. Pins the masks' "
                    "ordering and the reader's row-level TFS handling. "
                    "2023-2025 are excluded — there a suppressed count "
                    "legitimately sits under published rates."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year BETWEEN 2011 "
                    "AND 2022 AND ((num_students IS NULL) <> "
                    "(five_or_fewer_days_absent_rate IS NULL) OR "
                    "(num_students IS NULL) <> "
                    "(six_to_fifteen_days_absent_rate IS NULL) OR "
                    "(num_students IS NULL) <> "
                    "(over_15_days_absent_rate IS NULL))"
                ),
                "mustBe": 0,
            },
            {
                "name": "count_and_chronic_co_null_2018_2022",
                "description": (
                    "Where the chronic-absence column is published before "
                    "Era 8 (2018-2022), chronically_absent_rate is NULL "
                    "exactly where num_students is NULL (same co-suppression "
                    "as the tiers). 2023-2025 are excluded for the same "
                    "reason as the tier check."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year BETWEEN 2018 "
                    "AND 2022 AND (num_students IS NULL) <> "
                    "(chronically_absent_rate IS NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "era8_published_count_rows_carry_all_rates",
                "description": (
                    "From 2023 on (Era 8 begins with the 2023 file) every "
                    "row with a published count (num_students > 0) carries "
                    "all four rates: the source "
                    "writes TFS (decoded to 0.0) rather than a blank for a "
                    "zero-valued rate, and empty rate cells occur only on "
                    "zero-student rows. Pins the Era 8 TFS-rate decode — a "
                    "NULL rate under a published count would mean the decode "
                    "stopped applying."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2023 "
                    "AND num_students > 0 AND "
                    "(five_or_fewer_days_absent_rate IS NULL "
                    "OR six_to_fifteen_days_absent_rate IS NULL "
                    "OR over_15_days_absent_rate IS NULL "
                    "OR chronically_absent_rate IS NULL)"
                ),
                "mustBe": 0,
            },
            charter_district_quality_check(
                keys=["demographic"],
                metrics=METRIC_COLUMNS,
                float_metrics=[c for c in METRIC_COLUMNS if c != "num_students"],
                description=(
                    "A single-school state charter (7-digit district code "
                    "starting 782 or 783 whose rows carry one school code "
                    "that year) has a district row for every school row, "
                    "on the same demographic, with the same num_students "
                    "and four absence rates (rates to 1e-9 times the "
                    "larger of 1 and the value), and no other district "
                    "row; checked in every year 2004-2025. It covers the "
                    "district rows the source publishes (the evidence that "
                    "copying is exact) and the ones copied from the school "
                    "row where the source omits them (2018 on)."
                ),
            ),
        ],
        # 1.0.0 -> 1.1.0: value semantics of num_students changed (2011-2020
        # sub-threshold 0 counts NULLed as suppressed); schema unchanged.
        # 1.1.0 -> 1.2.0: value semantics of num_students and all four rate
        # columns changed in 2023-2024 (empty-cell zeros restored, TFS rate
        # cells decoded to 0.0); schema unchanged.
        version="1.2.0",
        search_aliases={
            "en": [
                "chronic absence",
                "missing school",
                "days absent",
                "excessive absences",
                "absent 15 days",
                "attendance tiers",
                "school absences",
                "kids missing school",
                "students in poverty",
            ],
            "es": [
                "ausentismo crónico",
                "faltar a la escuela",
                "días de ausencia",
                "ausencias excesivas",
                "asistencia escolar",
                "ausentismo escolar",
                "niños que faltan",
                "estudiantes en pobreza",
            ],
        },
    )


if __name__ == "__main__":
    main()
