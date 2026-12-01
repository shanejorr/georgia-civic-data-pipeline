"""Transform bronze georgia_milestones_end_of_grade_by_grade_level
files to gold.

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — Georgia Milestones
End-of-Grade (EOG) assessment results disaggregated by individual grade level
(grades 3-8). Each bronze row is one (entity x grade x demographic subgroup x
subject) cell reporting the total Number Tested plus the count and percentage
of test-takers at each of four achievement levels (Beginning, Developing,
Proficient, Distinguished). Coverage: school years 2014-15 through 2024-25
(10 files; 2019-20 absent — EOG administration cancelled during the COVID-19
school closures).

Design decisions (from bronze-data-structure.md and data-cleaning-standards):

- **Two bronze eras, one shared transform.** Era 1 (2015-2023, 8 files) is a
  17-column tidy format; Era 2 (2024-2025, 2 files with identical headers)
  prepends one constant column ``#ASSMT_CD = "EOG_by_GRADE"`` (validated then
  dropped — no signal). All other columns are identical, so both eras route
  through one function. The 2025 file (2024-25, added 2026-10-24) matches the
  Era 2 signature unchanged and adds no categorical values (same 21
  subgroups, 5 subjects, grades 03-08).
- **Year = filename year, cross-checked.** Each file carries exactly one
  ``LONG_SCHOOL_YEAR`` (``YYYY-YY``); its ending calendar year must equal the
  filename year or the transform raises (source-drift guard).
- **Detail levels from the ``ALL`` sentinels.** ``SCHOOL_DISTRCT_CD == "ALL"``
  and ``INSTN_NUMBER == "ALL"`` -> state; only ``INSTN_NUMBER == "ALL"`` ->
  district; otherwise school. No (district=ALL, school!=ALL) rows exist in any
  file (verified). Sentinels become NULL geography keys in gold.
- **ID formatting.** ``district_code`` zfill(3) (7-digit state-charter /
  state-school codes pass through unchanged — never truncated);
  ``school_code`` zfill(4) (2015 and 2019 publish unpadded 3-char codes that
  the zfill repairs to the cross-year standard).
- **``grade_level`` is the grain-distinguishing categorical.** Bronze
  ``ACDMC_LVL`` is unpadded (``3``-``8``) in 2015/2019 and zero-padded
  (``03``-``08``) elsewhere; the shared ``normalize_grade_column`` resolves
  both to the canonical 2-char form ``03``-``08`` (data-cleaning-standards
  §16).
- **``subject``** (academic content, §16): the four core EOG subjects appear
  in every year; ``Physical Science`` was added in 2022 (an 8th-grade
  accelerated option — a real addition, never merged with ``science``).
  Topic-local snake_case map, then the shared ``apply_subject_normalization``
  (a no-op for these five values, applied for cross-topic consistency).
- **Demographics use the split race convention (§5a/§5b).** Bronze publishes
  separate ``Asian`` and ``Native Hawaiian or Other Pacific Islander`` rows
  in every file (verified across all 10 files), so bare "Asian" is genuinely
  Asian-only — no combined-bucket remap. Gold keeps ``asian`` and
  ``pacific_islander`` distinct and never synthesizes a rollup row.
  Subgroup evolution: 18 core labels (2015-2019); 2021 adds ``Active Duty``
  and ``Homeless``; 2022+ renames ``Active Duty`` -> ``Military Connected``
  and adds ``Foster Care`` (21 labels). ``active_duty`` (2021) and
  ``military_connected`` (2022+) are distinct canonical keys that never
  co-occur in a year, and no two bronze labels normalize to the same
  canonical key within a year — so no demographic-collision aggregation is
  needed; ``assert_no_natural_key_collisions`` hard-fails if that ever
  changes. NOTE: active_duty is a SUBSET of military_connected conceptually
  (non-additive across years; documented in the contract).
- **Suppression** mixes the ``TFS`` string ("Too Few Students") and genuine
  empty CSV fields, varying by year (2015/2019: both; 2016-2018: empties
  only; 2021-2023: TFS only, occasionally on the pct columns; 2024-2025: TFS
  on counts including ~30-31% of NUM_TESTED_CNT, never on pct columns). Reading
  with ``infer_schema_length=0`` (all-Utf8) plus ``read_bronze_file``'s
  suppression-marker nulling and non-strict numeric casts converts both
  mechanisms to NULL.
- **Not Economically Disadvantaged thins out in 2025 (D-33, verified in
  bronze 2026-10-25).** 7,162 rows against 10,104 in 2024 (district 1,085
  vs 1,726; school 6,061 vs 8,362). Not new suppression: the TFS share of
  Not ED school rows fell (10.4% -> 6.4%). In 2024 and 2025 every district
  or school cell without a Not ED row has an Economically Disadvantaged
  NUM_TESTED_CNT equal to All Students' (no exception), and such cells grew
  from 1,611 to 2,264 (district) and 5,646 to 7,921 (school): more
  districts count every tested student as ED (e.g. district 606 grade-3
  ELA: 150 of 225 ED in 2024, 213 of 213 in 2025). Served as one sentence
  in the limitations.
- **Percentage scaling.** All ``*_PCT`` columns are 0-100 in bronze; divided
  by 100 to the canonical 0-1 scale (§4). Verified per level:
  |pct/100 - count/num_tested| <= 0.0005 wherever all parts are non-null —
  the published percentages are exact shares of ``num_tested`` rounded to one
  decimal (authored as a quality check).
- **Cumulative ``_or_above`` columns are derived** (bronze does not publish
  them): developing+proficient+distinguished and proficient+distinguished.
  Summing publisher-rounded per-level pcts can overshoot 1.0 by one rounding
  unit (bronze max sum 100.1); a probability cannot exceed 1.0, so overshoot
  within ``_OR_ABOVE_ROUNDING_TOLERANCE`` (0.005) snaps to 1.0. Larger
  excursions pass through for the bounded-proportion validator to flag.
  Polars NULL-propagation keeps either cumulative NULL when any summand is
  NULL (suppression-as-NULL preserved).
- **Foster Care publisher artifacts (2022-2025): untested cells dropped,
  placeholder shares nulled (D-2, decided 2026-10-25).** Every row in any
  year whose four per-level percentages do NOT sum to 1 +/- 0.02 is a
  ``Foster Care`` row (206/282/4,738/5,785 deviating rows in 2022-2025, zero
  in 2015-2021). Two artifacts, handled after geography nulling:
    * **Untested cells are dropped** (``_drop_untested_foster_cells``).
      GOSA publishes Foster Care rows at (year, geography, grade, subject)
      cells that have no All Students row — science grades 3/4/6/7 and
      social studies grades 3-7, which are not administered, plus 11 school
      rows in 2024-2025 at administered combinations the school has no All
      Students row for: 149 / 168 / 4,053 / 4,871 rows in 2022-2025 (38% of
      the 2025 Foster Care rows). Every one has all four counts suppressed
      and all-zero shares; the ``num_tested`` some of them carry (149 / 168
      / 143 / 182) is mostly the subgroup's ELA count copied over (state
      grade-3 science 2025 shows 732 tested). A quality check asserts every
      non-``all`` row has an ``all`` row in its cell, so another subgroup
      showing the pattern fails the run.
    * **Placeholder shares are nulled** (``_mask_placeholder_shares``; rule
      narrowed 2026-10-25). On Foster Care rows with a suppressed level
      count GOSA often publishes 0 for the suppressed levels (157 / 173 /
      4,106 / 4,909 rows publish 0/0/0/0 outright, so the key metric read
      0.0). A row's four level shares and both ``_or_above`` cumulatives
      are NULLed (counts and ``num_tested`` kept) when ALL of: at least one
      level count is suppressed; the four shares sum outside 1 +/- 0.02;
      and either ``num_tested`` is suppressed or a level whose count is
      suppressed publishes a share of exactly 0. The rule runs on every
      subgroup, but only Foster Care rows match: 48 / 93 / 663 / 871 rows
      in 2022-2025 after the untested cells are dropped (every dropped row
      matches too).
  Foster Care rows whose shares fall short without that signature are real
  publications and are kept: the 43 fully published state-level rows
  (7/11/10/15 in 2022-2025) whose level counts sum to LESS than num_tested —
  students tested but not assigned a performance level at publication — and
  77 rows with a suppressed count and a reported ``num_tested`` whose shares
  show no 0 at a suppressed level and fall 1-121 students short (8/14/19/36
  in 2022-2025; 72 district, 2 school, 3 state rows; the small cells' shares
  are exact whole-student shares; e.g. 2022 state grade 8 social studies,
  622 tested, counts 294/207/83/TFS, shares sum 0.953). The partition-sum
  quality check exempts exactly those kept rows.
- **Dedup tie-break.** Each bronze file covers a distinct year and no file
  contains duplicate natural keys (verified per file: zero duplicate
  (district, school, grade, subgroup, subject) tuples), so dedup is a safety
  net only; ``sort_col="num_tested"`` prefers the row with a reported,
  larger count over a suppressed placeholder if bronze ever republishes.
- **Not in gold:** name columns (dimension attributes), the Era 2 constant
  ``#ASSMT_CD``, and ``LONG_SCHOOL_YEAR`` (derivable from ``year``).
- **Natural PK:** (year, district_code, school_code, demographic,
  grade_level, subject) with geography NULLs per detail level; there is no
  all-grades row (Lexile measures from the same test are the sibling
  ``georgia_milestones_end_of_grade_lexile``). Grade x subject availability
  is naturally sparse (Science /
  Social Studies restricted to grades 5/8 from 2017, Social Studies to grade
  8 from 2021, Physical Science grade 8 only) and the sparsity is preserved —
  no fabricated cells; rare out-of-pattern audit/retest rows are retained.
  The Foster Care rows GOSA publishes at untested cells are dropped (see the
  Foster Care bullet above).
"""

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME, SOURCE_TAGS, SOURCE_URL
from src.utils.demographics import (
    DEMOGRAPHIC_ALIASES,
    normalize_demographic_column,
)
from src.utils.grades import GRADE_LEVEL_MAP, normalize_grade_column
from src.utils.metadata import write_data_dictionary
from src.utils.readers import (
    extract_year_from_filename,
    list_bronze_files,
    parse_school_year,
    read_bronze_file,
)
from src.utils.subjects import (
    SUBJECT_NORMALIZATION_MAP,
    apply_subject_normalization,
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

TOPIC = "georgia_milestones_end_of_grade_by_grade_level"
BRONZE_DIR = Path(
    "data/bronze/education/gosa/georgia_milestones_end_of_grade_by_grade_level"
)
GOLD_DIR = Path("data/gold/education/georgia_milestones_end_of_grade_by_grade_level")

# Bronze sentinel marking aggregate rows in SCHOOL_DISTRCT_CD / INSTN_NUMBER.
# Both eras use the same uppercase literal.
BRONZE_ALL_SENTINEL = "ALL"

# Era 2's constant assessment-code column (name literally starts with '#').
ASSMT_CD_COLUMN = "#ASSMT_CD"
ASSMT_CD_EXPECTED = "EOG_by_GRADE"

# Bronze TEST_CMPNT_TYP_NM -> gold `subject` (snake_case, §10/§16). The five
# values are the full cross-era set: four core EOG subjects in every file;
# Physical Science added in 2022. Every distinct bronze value is mapped
# explicitly so the manifest's unmapped guard stays meaningful.
SUBJECT_MAP: dict[str, str] = {
    "English Language Arts": "english_language_arts",
    "Mathematics": "mathematics",
    "Science": "science",
    "Social Studies": "social_studies",
    "Physical Science": "physical_science",
}

# Achievement-level bronze->gold column pairs, identical across both eras.
# Canonical naming per data-cleaning-standards §16 (proficiency bands).
COUNT_MAP: dict[str, str] = {
    "BEGIN_CNT": "num_beginning_learner",
    "DEVELOPING_CNT": "num_developing_learner",
    "PROFICIENT_CNT": "num_proficient_learner",
    "DISTINGUISHED_CNT": "num_distinguished_learner",
}
PCT_MAP: dict[str, str] = {
    "BEGIN_PCT": "pct_beginning_learner",
    "DEVELOPING_PCT": "pct_developing_learner",
    "PROFICIENT_PCT": "pct_proficient_learner",
    "DISTINGUISHED_PCT": "pct_distinguished_learner",
}

# Era-detection signatures, most-specific first: Era 2 is an Era-1 superset
# distinguished only by the prepended constant `#ASSMT_CD`.
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_2_2024_2025": [
        ASSMT_CD_COLUMN,
        "LONG_SCHOOL_YEAR",
        "SCHOOL_DISTRCT_CD",
        "INSTN_NUMBER",
        "ACDMC_LVL",
        "SUBGROUP_NAME",
        "TEST_CMPNT_TYP_NM",
        "BEGIN_CNT",
        "BEGIN_PCT",
    ],
    "era_1_2015_2023": [
        "LONG_SCHOOL_YEAR",
        "SCHOOL_DISTRCT_CD",
        "INSTN_NUMBER",
        "ACDMC_LVL",
        "SUBGROUP_NAME",
        "TEST_CMPNT_TYP_NM",
        "NUM_TESTED_CNT",
        "BEGIN_CNT",
        "DEVELOPING_CNT",
        "PROFICIENT_CNT",
        "DISTINGUISHED_CNT",
        "BEGIN_PCT",
        "DEVELOPING_PCT",
        "PROFICIENT_PCT",
        "DISTINGUISHED_PCT",
    ],
}

# Gold fact column order (data-cleaning-standards §1): year, geography keys,
# demographic, topic categoricals, metrics. `detail_level` is carried through
# dedup / geography-nulling / export-splitting, then dropped by
# export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "demographic",
    "grade_level",
    "subject",
    "num_tested",
    "num_beginning_learner",
    "num_developing_learner",
    "num_proficient_learner",
    "num_distinguished_learner",
    "pct_beginning_learner",
    "pct_developing_learner",
    "pct_proficient_learner",
    "pct_distinguished_learner",
    "pct_developing_learner_or_above",
    "pct_proficient_learner_or_above",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "demographic": pl.Utf8,
    "grade_level": pl.Utf8,
    "subject": pl.Utf8,
    "num_tested": pl.Int64,
    "num_beginning_learner": pl.Int64,
    "num_developing_learner": pl.Int64,
    "num_proficient_learner": pl.Int64,
    "num_distinguished_learner": pl.Int64,
    "pct_beginning_learner": pl.Float64,
    "pct_developing_learner": pl.Float64,
    "pct_proficient_learner": pl.Float64,
    "pct_distinguished_learner": pl.Float64,
    "pct_developing_learner_or_above": pl.Float64,
    "pct_proficient_learner_or_above": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS: list[str] = [
    "num_tested",
    "num_beginning_learner",
    "num_developing_learner",
    "num_proficient_learner",
    "num_distinguished_learner",
    "pct_beginning_learner",
    "pct_developing_learner",
    "pct_proficient_learner",
    "pct_distinguished_learner",
    "pct_developing_learner_or_above",
    "pct_proficient_learner_or_above",
]

# Natural key for the collision guard (detail_level included so the same
# district-aggregate and school keys can't shadow each other).
NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "demographic",
    "grade_level",
    "subject",
]

# Tolerance for snapping publisher-rounding overshoot in the derived
# `_or_above` cumulatives back to 1.0. Bronze per-level pcts are rounded to
# one decimal on the 0-100 scale, so summing three of them can land at most
# one rounding unit above 100 (verified bronze max: 100.1 -> 1.001 on the 0-1
# scale). A probability cannot exceed 1.0; anything above the tolerance is a
# real anomaly and passes through for the bounded-proportion check to flag.
_OR_ABOVE_ROUNDING_TOLERANCE = 0.005

# Foster Care publisher artifacts (module docstring, D-2). The untested-cell
# filter drops foster_care only; the placeholder-share mask runs on every
# subgroup and year (only foster_care 2022-2025 rows match).
FOSTER_CARE = "foster_care"
# Four level shares that sum outside 1 +/- this are not a partition of the
# tested students (publisher rounding moves a sum by at most 0.002). The
# float slack keeps a sum of exactly 0.98 or 1.02 inside (0.64 + 0.26 + 0.06
# + 0.02 evaluates to 0.98 - 1.8e-17); the quality SQL uses the same bound.
PCT_PARTITION_TOLERANCE = 0.02
_FLOAT_SLACK = 1e-9
COUNT_COLUMNS: list[str] = list(COUNT_MAP.values())
PCT_COLUMNS: list[str] = list(PCT_MAP.values())
OR_ABOVE_COLUMNS: list[str] = [
    "pct_developing_learner_or_above",
    "pct_proficient_learner_or_above",
]
# A test cell: one grade x subject at one geography in one year. Every
# subgroup row needs the cell's All Students row (detail_level separates a
# district aggregate from its schools).
CELL_KEYS: list[str] = [
    "year",
    "detail_level",
    "district_code",
    "school_code",
    "grade_level",
    "subject",
]
UNTESTED_CELL_REASON = (
    "publisher placeholder cell for a grade × subject not administered"
)

PLACEHOLDER_SHARE_REASON = (
    "placeholder share: a level count is suppressed, the four published "
    f"shares sum outside 1 +/- {PCT_PARTITION_TOLERANCE}, and num_tested is "
    "suppressed or a suppressed level publishes a share of 0"
)

# Served null_meaning shared by the four level-share columns.
_PCT_NULL_MEANING = (
    "Suppressed by GOSA (whole-cell suppression), or a placeholder share "
    "NULLed here (foster_care rows, 2022-2025; see pct_beginning_learner). "
    "Outside those rows, never NULL in 2024-2025."
)

# Quality-SQL predicate for the placeholder signature the transform masks
# (evaluated on rows whose four shares are still published).
_PLACEHOLDER_SIGNATURE_SQL = (
    "(num_beginning_learner IS NULL OR num_developing_learner IS NULL "
    "OR num_proficient_learner IS NULL OR num_distinguished_learner IS NULL) "
    "AND (num_tested IS NULL "
    "OR (num_beginning_learner IS NULL AND pct_beginning_learner = 0) "
    "OR (num_developing_learner IS NULL AND pct_developing_learner = 0) "
    "OR (num_proficient_learner IS NULL AND pct_proficient_learner = 0) "
    "OR (num_distinguished_learner IS NULL AND pct_distinguished_learner = 0))"
)


# =============================================================================
# Helpers
# =============================================================================


def _cap_or_above(expr: pl.Expr) -> pl.Expr:
    """Snap small publisher-rounding overshoot above 1.0 back to 1.0.

    Values in (1.0, 1.0 + tolerance] become exactly 1.0; everything else
    (including NULL, via polars NULL-propagation) passes through unchanged.
    """
    return (
        pl.when((expr > 1.0) & (expr <= 1.0 + _OR_ABOVE_ROUNDING_TOLERANCE))
        .then(1.0)
        .otherwise(expr)
    )


def _require_columns(df: pl.DataFrame, required: list[str], label: str) -> None:
    """Raise if any expected bronze column is absent (rename-coverage guard).

    An unmatched source column silently becomes NULL in gold — the most
    common data-loss bug — so a missing expected column is a hard stop.
    """
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"{label}: expected bronze column(s) missing: {missing}. "
            f"Present: {df.columns}"
        )


def _resolve_year(df: pl.DataFrame, path: Path) -> int:
    """Resolve the reporting year and cross-check filename vs file content.

    The filename year is the ending calendar year of the school year; each
    file carries exactly one LONG_SCHOOL_YEAR whose ending year must agree.
    A mismatch means bronze drift and fails loudly.
    """
    filename_year = extract_year_from_filename(path.name)
    if filename_year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")
    school_years = df["LONG_SCHOOL_YEAR"].drop_nulls().unique().to_list()
    if len(school_years) != 1:
        raise ValueError(
            f"{path.name}: expected one LONG_SCHOOL_YEAR, got {school_years}"
        )
    content_year = parse_school_year(school_years[0])
    if content_year != filename_year:
        raise ValueError(
            f"{path.name}: LONG_SCHOOL_YEAR {school_years[0]!r} ending year "
            f"{content_year} disagrees with filename year {filename_year}"
        )
    return filename_year


# =============================================================================
# Shared era transform (Era 1 and Era 2 differ only by one dropped constant)
# =============================================================================


def _transform_era(
    df: pl.DataFrame,
    year: int,
    era: str,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Transform one bronze file (either era) into gold-shaped rows.

    Both eras share the same tidy (entity x grade x subgroup x subject) row
    grain and identical metric column names; Era 2's constant `#ASSMT_CD`
    has already been validated and dropped by the caller.
    """
    required = (
        [
            "LONG_SCHOOL_YEAR",
            "SCHOOL_DISTRCT_CD",
            "INSTN_NUMBER",
            "ACDMC_LVL",
            "SUBGROUP_NAME",
            "TEST_CMPNT_TYP_NM",
            "NUM_TESTED_CNT",
        ]
        + list(COUNT_MAP)
        + list(PCT_MAP)
    )
    _require_columns(df, required, f"{era} {year}")

    # Detail level from the ALL sentinels: (ALL, ALL) -> state;
    # (code, ALL) -> district; (code, code) -> school. The structure doc
    # confirms no (ALL, code) rows exist in any file.
    district_clean = pl.col("SCHOOL_DISTRCT_CD").str.strip_chars()
    school_clean = pl.col("INSTN_NUMBER").str.strip_chars()
    df = df.with_columns(
        pl.when(
            (district_clean == BRONZE_ALL_SENTINEL)
            & (school_clean == BRONZE_ALL_SENTINEL)
        )
        .then(pl.lit("state"))
        .when(school_clean == BRONZE_ALL_SENTINEL)
        .then(pl.lit("district"))
        .otherwise(pl.lit("school"))
        .alias("detail_level"),
        # Geography keys: sentinel -> NULL before zfill so "ALL" can never be
        # zero-padded into a fake code; zfill(3) pads standard district codes
        # while passing 7-digit state-charter codes through; zfill(4) repairs
        # the unpadded 2015/2019 school codes.
        pl.when(district_clean == BRONZE_ALL_SENTINEL)
        .then(None)
        .otherwise(district_clean.str.zfill(3))
        .alias("district_code"),
        pl.when(school_clean == BRONZE_ALL_SENTINEL)
        .then(None)
        .otherwise(school_clean.str.zfill(4))
        .alias("school_code"),
        pl.lit(year).cast(pl.Int32).alias("year"),
    )

    # Grade level: shared normalizer resolves the unpadded-vs-padded bronze
    # variants ('3' in 2015/2019, '03' elsewhere) to canonical '03'-'08'.
    bronze_grade = df["ACDMC_LVL"]
    df = df.with_columns(normalize_grade_column("ACDMC_LVL").alias("grade_level"))
    observed_grades = {
        str(v).strip().upper() for v in bronze_grade.drop_nulls().unique().to_list()
    }
    manifest.record_categorical(
        column="grade_level",
        map_dict={k: v for k, v in GRADE_LEVEL_MAP.items() if k in observed_grades},
        bronze_series=bronze_grade,
        gold_series=df["grade_level"],
    )

    # Subject: topic-local snake_case map, then the shared spelling
    # normalizer (no-op for these five values; applied per the checklist so
    # cross-topic variants can never diverge silently).
    bronze_subject = df["TEST_CMPNT_TYP_NM"]
    df = df.with_columns(
        pl.col("TEST_CMPNT_TYP_NM")
        .replace_strict(SUBJECT_MAP, default=None)
        .pipe(apply_subject_normalization)
        .alias("subject")
    )
    manifest.record_categorical(
        column="subject",
        map_dict={**SUBJECT_MAP, **SUBJECT_NORMALIZATION_MAP},
        bronze_series=bronze_subject,
        gold_series=df["subject"],
    )

    # Demographic: the shared canonical path (strip/upper/alias-map). The
    # manifest records the effective alias slice — the aliases actually hit
    # this year — per /transform-topic §4.3a, keeping map_used reviewable.
    bronze_demo = df["SUBGROUP_NAME"]
    df = df.with_columns(
        normalize_demographic_column("SUBGROUP_NAME").alias("demographic")
    )
    observed_demo = {
        str(v).strip().upper() for v in bronze_demo.drop_nulls().unique().to_list()
    }
    manifest.record_categorical(
        column="demographic",
        map_dict={k: v for k, v in DEMOGRAPHIC_ALIASES.items() if k in observed_demo},
        bronze_series=bronze_demo,
        gold_series=df["demographic"],
    )

    # Metrics: counts to Int64, percentages to Float64 / 100 (bronze 0-100 ->
    # gold 0-1, §4). strict=False turns residual non-numeric residue (empty
    # fields in 2015-2019; any stray TFS already nulled by read_bronze_file)
    # into NULL instead of raising.
    cast_exprs: list[pl.Expr] = [
        pl.col("NUM_TESTED_CNT").cast(pl.Int64, strict=False).alias("num_tested"),
    ]
    cast_exprs += [
        pl.col(src).cast(pl.Int64, strict=False).alias(dst)
        for src, dst in COUNT_MAP.items()
    ]
    cast_exprs += [
        (pl.col(src).cast(pl.Float64, strict=False) / 100.0).alias(dst)
        for src, dst in PCT_MAP.items()
    ]
    df = df.with_columns(cast_exprs)

    # Derived cumulative thresholds (§16 `_or_above`). NULL whenever any
    # summand is NULL (suppression-as-NULL); rounding overshoot above 1.0 is
    # snapped back within _OR_ABOVE_ROUNDING_TOLERANCE (see module docstring).
    df = df.with_columns(
        _cap_or_above(
            pl.col("pct_developing_learner")
            + pl.col("pct_proficient_learner")
            + pl.col("pct_distinguished_learner")
        ).alias("pct_developing_learner_or_above"),
        _cap_or_above(
            pl.col("pct_proficient_learner") + pl.col("pct_distinguished_learner")
        ).alias("pct_proficient_learner_or_above"),
    )

    return df.select(STANDARD_COLUMNS)


# =============================================================================
# File routing
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read one bronze file, detect its era, and route to the era transform.

    All columns are read as Utf8 (``infer_schema_length=0``) so suppressed
    values and zero-padded codes survive intact; every numeric cast happens
    explicitly downstream (§4.3b).
    """
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    year = _resolve_year(df, path)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])

    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        raise ValueError(f"{path.name}: no era signature matched columns {df.columns}")

    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)
    logger.info(
        "Processing %s as %s (year %d, %d rows)", path.name, era, year, df.height
    )

    if era == "era_2_2024_2025":
        # Validate then drop the Era-2 constant. Any value other than the
        # expected code means foreign rows are mixed into this topic's bronze.
        codes = df[ASSMT_CD_COLUMN].drop_nulls().unique().to_list()
        if codes != [ASSMT_CD_EXPECTED]:
            raise ValueError(
                f"{path.name}: unexpected {ASSMT_CD_COLUMN} values {codes} "
                f"(expected only {ASSMT_CD_EXPECTED!r})"
            )
        df = df.drop(ASSMT_CD_COLUMN)

    return _transform_era(df, year, era, manifest)


# =============================================================================
# Foster Care publisher artifacts (D-2; see module docstring)
# =============================================================================


def _drop_untested_foster_cells(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Drop Foster Care rows at cells with no All Students row.

    A subgroup cannot have test-takers where All Students has none, so these
    rows are placeholders, not results. Only foster_care is dropped; the
    quality check ``subgroup_rows_have_all_students_row`` fails the run if
    any other subgroup ever shows the pattern.
    """
    all_cells = (
        df.filter(pl.col("demographic") == "all")
        .select(CELL_KEYS)
        .unique()
        .with_columns(pl.lit(True).alias("_has_all_row"))
    )
    df = df.join(
        all_cells, on=CELL_KEYS, how="left", nulls_equal=True, maintain_order="left"
    )
    untested = (pl.col("demographic") == FOSTER_CARE) & pl.col("_has_all_row").is_null()
    for row in df.filter(untested).group_by("year").len().sort("year").iter_rows():
        manifest.record_filtered(row[0], row[1], UNTESTED_CELL_REASON)
    return df.filter(~untested).drop("_has_all_row")


def _placeholder_share_signature() -> pl.Expr:
    """True on a row whose published level shares are placeholders.

    ALL of: at least one level count suppressed; the four shares (all
    published) sum outside 1 +/- PCT_PARTITION_TOLERANCE; and either
    num_tested is suppressed or a level whose count is suppressed publishes
    a share of exactly 0. Rows that fall short without the last condition
    are real publications (tested students not assigned a level).
    """
    share_sum = pl.sum_horizontal(PCT_COLUMNS)
    zero_at_suppressed_level = pl.any_horizontal(
        [
            pl.col(cnt).is_null() & (pl.col(pct) == 0.0)
            for cnt, pct in zip(COUNT_COLUMNS, PCT_COLUMNS, strict=True)
        ]
    )
    return (
        pl.any_horizontal([pl.col(c).is_null() for c in COUNT_COLUMNS])
        & pl.all_horizontal([pl.col(c).is_not_null() for c in PCT_COLUMNS])
        & ((share_sum - 1.0).abs() > PCT_PARTITION_TOLERANCE + _FLOAT_SLACK)
        & (pl.col("num_tested").is_null() | zero_at_suppressed_level)
    )


def _mask_placeholder_shares(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL the level shares and cumulatives on placeholder-share rows.

    Runs on every subgroup and year (only foster_care 2022-2025 rows match
    today); counts and num_tested are kept. Records the masked values per
    column and year, and the masked rows per year and subgroup.
    """
    df = df.with_columns(_placeholder_share_signature().alias("_placeholder"))
    masked = df.filter(pl.col("_placeholder"))
    masked_cols = PCT_COLUMNS + OR_ABOVE_COLUMNS
    counts = (
        masked.group_by("year")
        .agg([pl.col(c).is_not_null().sum().alias(c) for c in masked_cols])
        .sort("year")
    )
    for row in counts.iter_rows(named=True):
        for col in masked_cols:
            manifest.record_masked(
                column=col,
                count=int(row[col]),
                reason=PLACEHOLDER_SHARE_REASON,
                years=[int(row["year"])],
            )
    by_subgroup: dict[str, dict[str, int]] = {}
    for year, demo, n in (
        masked.group_by("year", "demographic").len().sort("year", "demographic").rows()
    ):
        by_subgroup.setdefault(str(year), {})[demo] = int(n)
    manifest.add_note("placeholder_share_rows", by_subgroup)
    return df.with_columns(
        [
            pl.when(pl.col("_placeholder")).then(None).otherwise(pl.col(c)).alias(c)
            for c in masked_cols
        ]
    ).drop("_placeholder")


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for EOG assessment by grade."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform every bronze file (read-loss accounted per file).
    all_dfs: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR):
        result = transform_file(path, manifest)
        if result is not None and result.height > 0:
            all_dfs.append(result)
    if not all_dfs:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    # 2. Harmonize columns/dtypes across eras and concatenate.
    all_dfs = harmonize_columns(all_dfs, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(all_dfs)
    logger.info("Combined %d rows across %d files", combined.height, len(all_dfs))

    # 3. Collision guard BEFORE dedup: duplicate keys with divergent metrics
    # mean an alias/aggregation bug and must raise, not be silently deduped.
    # (Also why no demographic-collision aggregation step exists: no two
    # bronze labels normalize to one canonical key in the same year — Active
    # Duty is 2021-only, Military Connected 2022+, and they map to distinct
    # keys — so any future collision must trip this guard for analysis.)
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: each file is a distinct year and no file carries duplicate
    # natural keys (verified in bronze), so dedup is a safety net; prefer the
    # row with a reported, larger num_tested over a suppressed placeholder.
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=[
            "year",
            "district_code",
            "school_code",
            "demographic",
            "grade_level",
            "subject",
        ],
        district_keys=[
            "year",
            "district_code",
            "demographic",
            "grade_level",
            "subject",
        ],
        state_keys=["year", "demographic", "grade_level", "subject"],
        sort_col="num_tested",
    )

    # 4. Geography nulling from the shared domain rules (transform and
    # validator share one rule source, so they cannot disagree).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # 4b. Publisher artifacts (D-2): drop the untested foster_care cells
    # first, so the masked counts on the manifest describe rows in gold
    # (every dropped row would also match the mask).
    combined = _drop_untested_foster_cells(combined, manifest)
    combined = _mask_placeholder_shares(combined, manifest)

    # Pre-export sanity. NULL-rate spikes are expected with a documented
    # bronze cause: suppression patterns vary by year (counts ~TFS-heavy in
    # 2015/2019/2021+, near-zero NULLs in 2016-2018; num_tested ~30% NULL
    # in 2024-2025 since GOSA extended TFS to NUM_TESTED_CNT).
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning("NULL-rate spikes (documented cause): %s", spike_result.details)
    validate_output(
        combined,
        required_non_null=[
            "year",
            "detail_level",
            "demographic",
            "grade_level",
            "subject",
        ],
    )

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
    declaration order MUST match STANDARD_COLUMNS minus ``detail_level`` —
    the contract's properties (and the validator's schema check) follow it.
    """
    write_data_dictionary(
        version="1.1.0",
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Georgia Milestones End-of-Grade (EOG) assessment results for "
            "Georgia public-school students in grades 3-8, disaggregated by "
            "individual grade level. Each row is one (entity x grade x "
            "demographic subgroup x subject) cell reporting the number of "
            "students tested plus the count and percentage of test-takers at "
            "each of four achievement levels (Beginning, Developing, "
            "Proficient, Distinguished), with derived cumulative "
            "developing-or-above and proficient-or-above shares. State, "
            "district, and school detail levels. School years 2014-15 "
            "through 2024-25; 2019-20 is absent (EOG administration "
            "cancelled, COVID-19)."
        ),
        title="Georgia Milestones End-of-Grade Assessment by Grade",
        summary=(
            "Georgia Milestones End-of-Grade achievement levels by grade, "
            "subject, and demographic for schools, districts, and the state, "
            "2015-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending calendar year of the school year (e.g., 2024 = "
                    "2023-24), from the filename and cross-checked against "
                    "the file's LONG_SCHOOL_YEAR. 2020 has no rows (EOG "
                    "cancelled during COVID-19 closures)."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "601",
                "description": (
                    "GOSA district code (FK to districts dimension): 3-digit "
                    "zero-padded standard codes or 7-digit state-charter / "
                    "commission-charter / state-school codes. NULL on "
                    "state-level rows."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0103",
                "description": (
                    "GOSA school code, zero-padded to 4 characters "
                    "(composite FK to schools dimension with district_code; "
                    "not globally unique on its own). NULL on district- and "
                    "state-level rows."
                ),
            },
            {
                "name": "demographic",
                "type": "string",
                "nullable": False,
                "example": "all",
                "short_description": (
                    "Student subgroup the row covers (race, gender, "
                    "economic, disability, English-learner, etc.); 'all' is "
                    "all students."
                ),
                "description": (
                    "Canonical demographic subgroup (FK to the global "
                    "demographics dimension), normalized from bronze "
                    "SUBGROUP_NAME. This topic uses the split race "
                    "convention: asian and pacific_islander are separate, "
                    "mutually exclusive rows (the source publishes both "
                    "labels in every year). 18 core subgroups in 2015-2019; "
                    "active_duty and homeless added in 2021; foster_care and "
                    "military_connected (renaming active_duty) added in "
                    "2022. NON-ADDITIVE MILITARY KEYS: active_duty (2021) "
                    "and military_connected (2022+) never co-occur in a "
                    "year, but conceptually active-duty dependents are a "
                    "subset of military-connected students — do not sum the "
                    "two keys across years as if disjoint."
                ),
            },
            {
                "name": "grade_level",
                "type": "string",
                "nullable": False,
                "example": "05",
                "validValues": ["03", "04", "05", "06", "07", "08"],
                "short_description": (
                    "Grade tested, 03-08; one row per grade (no all-grades row)."
                ),
                "description": (
                    "Grade of the test-takers in this row, as a canonical "
                    "2-char zero-padded string. Bronze ACDMC_LVL is unpadded "
                    "(3-8) in 2015 and 2019 and zero-padded (03-08) in all "
                    "other years; gold normalizes both to 03-08. There is "
                    "no all-grades row. Lexile measures from the same test "
                    "are in georgia_milestones_end_of_grade_lexile."
                ),
            },
            {
                "name": "subject",
                "type": "string",
                "nullable": False,
                "example": "mathematics",
                "validValues": sorted(set(SUBJECT_MAP.values())),
                "short_description": (
                    "EOG content area tested (ELA, mathematics, science, "
                    "social studies, physical science); coverage varies by "
                    "grade and year."
                ),
                "description": (
                    "EOG academic subject. english_language_arts and "
                    "mathematics span grades 3-8 in every year; science and "
                    "social_studies are restricted to grades 5 and 8 from "
                    "2017 (social_studies to grade 8 only from 2021); "
                    "physical_science (2022+) is an 8th-grade accelerated "
                    "option. The natural grade x subject sparsity is "
                    "preserved — untested combinations have no rows (from "
                    "2022 the source also publishes foster_care placeholder "
                    "rows at untested combinations; they are dropped). "
                    "Genuine out-of-pattern audit/retest cells are rare "
                    "(12-96 rows a year from 2017) and are retained."
                ),
            },
            {
                "name": "num_tested",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 144,
                "null_meaning": (
                    "Suppressed by GOSA (TFS, too few students). Rare before "
                    "2024; ~30% of 2024-2025 rows."
                ),
                "description": (
                    "Number of students tested in this (entity x grade x "
                    "subgroup x subject) cell. NULL when GOSA suppressed the "
                    "cell (TFS); from 2024 GOSA extended suppression to this "
                    "column (~30%% of rows in 2024-2025) while still "
                    "publishing the rounded percentage distribution."
                ),
            },
            {
                "name": "num_beginning_learner",
                "type": "int64",
                "unit": "count",
                "example": 11,
                "null_meaning": "Suppressed by GOSA (TFS or empty source field).",
                "description": (
                    "Count of students at the lowest achievement level "
                    "(Beginning Learner). Bronze BEGIN_CNT; NULL when "
                    "suppressed."
                ),
            },
            {
                "name": "num_developing_learner",
                "type": "int64",
                "unit": "count",
                "example": 35,
                "null_meaning": "Suppressed by GOSA (TFS or empty source field).",
                "description": (
                    "Count of students at the second achievement level "
                    "(Developing Learner). Bronze DEVELOPING_CNT; NULL when "
                    "suppressed."
                ),
            },
            {
                "name": "num_proficient_learner",
                "type": "int64",
                "unit": "count",
                "example": 70,
                "null_meaning": "Suppressed by GOSA (TFS or empty source field).",
                "description": (
                    "Count of students at the third achievement level "
                    "(Proficient Learner). Bronze PROFICIENT_CNT; NULL when "
                    "suppressed."
                ),
            },
            {
                "name": "num_distinguished_learner",
                "type": "int64",
                "unit": "count",
                "example": 28,
                "null_meaning": "Suppressed by GOSA (TFS or empty source field).",
                "description": (
                    "Count of students at the highest achievement level "
                    "(Distinguished Learner). Bronze DISTINGUISHED_CNT; the "
                    "most-suppressed metric (~70-76%% of rows in recent "
                    "years — few cells have enough distinguished scorers to "
                    "clear the threshold)."
                ),
            },
            {
                "name": "pct_beginning_learner",
                "type": "float64",
                "unit": "proportion",
                "example": 0.157,
                "null_meaning": _PCT_NULL_MEANING,
                "description": (
                    "Share of tested students at the Beginning level, 0-1 "
                    "scale (bronze 0-100 divided by 100). Published shares "
                    "are exact to one decimal on the 0-100 scale against "
                    "num_tested. FOSTER CARE CAVEAT (2022-2025): where a "
                    "row has a suppressed level count, its four shares sum "
                    "outside 1 +/- 0.02, and either num_tested is "
                    "suppressed or a suppressed level shows a share of 0, "
                    "the shares are source placeholders and are NULL here, "
                    "as are both cumulative shares (only foster_care rows "
                    "match). Other foster_care rows whose shares sum below "
                    "1 are real: some tested students were not assigned a "
                    "level (43 fully published state rows and 77 rows with "
                    "a suppressed count)."
                ),
            },
            {
                "name": "pct_developing_learner",
                "type": "float64",
                "unit": "proportion",
                "example": 0.549,
                "null_meaning": _PCT_NULL_MEANING,
                "description": (
                    "Share of tested students at the Developing level, 0-1 "
                    "scale. See pct_beginning_learner for the foster_care "
                    "caveat."
                ),
            },
            {
                "name": "pct_proficient_learner",
                "type": "float64",
                "unit": "proportion",
                "example": 0.255,
                "null_meaning": _PCT_NULL_MEANING,
                "description": (
                    "Share of tested students at the Proficient level, 0-1 "
                    "scale. See pct_beginning_learner for the foster_care "
                    "caveat."
                ),
            },
            {
                "name": "pct_distinguished_learner",
                "type": "float64",
                "unit": "proportion",
                "example": 0.039,
                "null_meaning": _PCT_NULL_MEANING,
                "description": (
                    "Share of tested students at the Distinguished level, "
                    "0-1 scale. See pct_beginning_learner for the "
                    "foster_care caveat."
                ),
            },
            {
                "name": "pct_developing_learner_or_above",
                "type": "float64",
                "unit": "proportion",
                "example": 0.843,
                "null_meaning": "NULL whenever any of its three summands is NULL.",
                "description": (
                    "Derived cumulative share at Developing or above "
                    "(developing + proficient + distinguished), 0-1 scale. "
                    "Computed at transform time from the published per-level "
                    "shares; sums of publisher-rounded shares that land "
                    "within 0.005 above 1.0 are snapped to 1.0 (a share "
                    "cannot exceed 1)."
                ),
            },
            {
                "name": "pct_proficient_learner_or_above",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "short_description": (
                    "Share of tested students scoring Proficient or "
                    "Distinguished (proficient-or-above), on a 0-1 scale; "
                    "the headline achievement measure."
                ),
                "example": 0.294,
                "null_meaning": "NULL whenever either summand is NULL.",
                "description": (
                    "Derived cumulative share at Proficient or above "
                    "(proficient + distinguished), 0-1 scale. Computed at "
                    "transform time from the published per-level shares; "
                    "rounding overshoot above 1.0 within 0.005 is snapped "
                    "to 1.0."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        limitations=(
            "Suppressed cells are NULL (not zero). State rows have NULL "
            "district_code and school_code; district rows have NULL "
            "school_code. 2020 has no rows (EOG cancelled during COVID-19). "
            "Grade x subject coverage is naturally sparse and changes over "
            "time (science/social_studies grades 5+8 only from 2017, "
            "social_studies grade 8 only from 2021, physical_science grade 8 "
            "only). Foster Care caveats (2022-2025): the source publishes "
            "foster_care rows at grade x subject cells no one was tested in "
            "(no all-students row, mostly science and social studies grades "
            "where the test is not given); these placeholders are not in "
            "this table (149 / 168 / 4,053 / 4,871 rows in 2022-2025). Where "
            "a row has a suppressed level count, its four shares sum "
            "outside 1 +/- 0.02, and either num_tested is suppressed or a "
            "suppressed level shows a share of 0, the shares are source "
            "placeholders and are NULL here, as are both cumulative shares "
            "(48 / 93 / 663 / 871 rows in 2022-2025, all foster_care). "
            "Other foster_care rows whose shares sum below 1 are kept as "
            "published, because some tested students were not assigned a "
            "performance level at publication: 43 fully published "
            "state-level rows and 77 rows with a suppressed count. "
            "not_economically_disadvantaged rows thin out in 2025 (7,162 "
            "against 10,104 in 2024): the source publishes no row for that "
            "group where it counts every tested student as economically "
            "disadvantaged, which held for 2,264 district and 7,921 school "
            "grade x subject cells in 2025 against 1,611 and 5,646 in 2024. "
            "economically_disadvantaged is not a like-for-like group across "
            "years: statewide it is 66.0% of ELA test-takers in 2019, 64.3% "
            "in 2021, 56.6% in 2022, 65.0% in 2023, 70.5% in 2024 and 73.5% "
            "in 2025; Cobb County (633) counts all of its tested students in "
            "the group in 2021 (100%, against 45.2% in 2019, 25.6% in 2022 "
            "and 46.0% in 2023). GOEWS does not document these shifts; check "
            "the group's share before comparing it across years or districts."
        ),
        quality_checks=[
            {
                "name": "pct_levels_sum_to_one_except_foster_care_shortfall",
                "description": (
                    "The four achievement-level shares partition the tested "
                    "population: where all four are non-NULL they must sum "
                    "to 1.0 within rounding (+/-0.02), except on foster_care "
                    "rows without the placeholder signature (no suppressed "
                    "level count; or num_tested reported and no suppressed "
                    "level showing a share of 0), where 18 fully published "
                    "state rows and 77 rows with a suppressed count fall "
                    "short because some tested students were not assigned a "
                    "level. A row with the signature fails the check (the "
                    "transform NULLs its shares), whatever its subgroup. "
                    "Outside foster_care every row deviates by at most "
                    "0.002."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "(demographic <> 'foster_care' OR "
                    f"({_PLACEHOLDER_SIGNATURE_SQL})) "
                    "AND pct_beginning_learner IS NOT NULL "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND ABS((pct_beginning_learner + pct_developing_learner "
                    "+ pct_proficient_learner + pct_distinguished_learner) "
                    "- 1.0) > 0.020000001"
                ),
                "mustBe": 0,
            },
            {
                "name": "pct_developing_or_above_equals_level_sum",
                "description": (
                    "pct_developing_learner_or_above equals developing + "
                    "proficient + distinguished within rounding tolerance "
                    "(+/-0.011, covering the 0.005 overshoot snap) wherever "
                    "all summands are non-NULL. Holds by construction — the "
                    "column is derived from these summands."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "pct_developing_learner_or_above IS NOT NULL "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND ABS(pct_developing_learner_or_above "
                    "- (pct_developing_learner + pct_proficient_learner "
                    "+ pct_distinguished_learner)) > 0.011"
                ),
                "mustBe": 0,
            },
            {
                "name": "pct_proficient_or_above_equals_level_sum",
                "description": (
                    "pct_proficient_learner_or_above equals proficient + "
                    "distinguished within rounding tolerance (+/-0.011) "
                    "wherever both summands are non-NULL. Holds by "
                    "construction."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "pct_proficient_learner_or_above IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND ABS(pct_proficient_learner_or_above "
                    "- (pct_proficient_learner + pct_distinguished_learner)) "
                    "> 0.011"
                ),
                "mustBe": 0,
            },
            {
                "name": "proficient_or_above_never_exceeds_developing_or_above",
                "description": (
                    "Nested cumulative thresholds: the proficient-or-above "
                    "share can never exceed the developing-or-above share "
                    "(+0.001 float slack) where both are non-NULL."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "pct_proficient_learner_or_above IS NOT NULL "
                    "AND pct_developing_learner_or_above IS NOT NULL "
                    "AND pct_proficient_learner_or_above "
                    "> pct_developing_learner_or_above + 0.001"
                ),
                "mustBe": 0,
            },
            {
                "name": "level_count_never_exceeds_num_tested",
                "description": (
                    "No single achievement-level count can exceed the number "
                    "tested in its cell. Verified: zero violations in every "
                    "bronze year."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_tested IS NOT NULL "
                    "AND ((num_beginning_learner IS NOT NULL AND "
                    "num_beginning_learner > num_tested) "
                    "OR (num_developing_learner IS NOT NULL AND "
                    "num_developing_learner > num_tested) "
                    "OR (num_proficient_learner IS NOT NULL AND "
                    "num_proficient_learner > num_tested) "
                    "OR (num_distinguished_learner IS NOT NULL AND "
                    "num_distinguished_learner > num_tested))"
                ),
                "mustBe": 0,
            },
            {
                "name": "level_counts_sum_never_exceed_num_tested",
                "description": (
                    "Where all four level counts and num_tested are "
                    "non-NULL, the level counts sum to at most num_tested "
                    "(the four levels partition test-takers; the only "
                    "source deviation — 43 state-level foster_care rows, "
                    "2022-2025 — falls short, never over)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_tested IS NOT NULL "
                    "AND num_beginning_learner IS NOT NULL "
                    "AND num_developing_learner IS NOT NULL "
                    "AND num_proficient_learner IS NOT NULL "
                    "AND num_distinguished_learner IS NOT NULL "
                    "AND (num_beginning_learner + num_developing_learner "
                    "+ num_proficient_learner + num_distinguished_learner) "
                    "> num_tested"
                ),
                "mustBe": 0,
            },
            {
                "name": "level_counts_sum_equals_num_tested_below_state",
                "description": (
                    "On district- and school-level rows (district_code IS "
                    "NOT NULL — quality SQL self-scopes by geography "
                    "NULL-ness), fully-unsuppressed cells reconcile exactly: "
                    "the four level counts sum to num_tested. The only "
                    "source exceptions are 43 STATE-level foster_care rows "
                    "(2022-2025), excluded by the scope and documented in "
                    "limitations."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE district_code IS NOT NULL "
                    "AND num_tested IS NOT NULL "
                    "AND num_beginning_learner IS NOT NULL "
                    "AND num_developing_learner IS NOT NULL "
                    "AND num_proficient_learner IS NOT NULL "
                    "AND num_distinguished_learner IS NOT NULL "
                    "AND (num_beginning_learner + num_developing_learner "
                    "+ num_proficient_learner + num_distinguished_learner) "
                    "!= num_tested"
                ),
                "mustBe": 0,
            },
            {
                "name": "pct_matches_count_share",
                "description": (
                    "Each published level share equals its level count "
                    "divided by num_tested within one-decimal source "
                    "rounding (+/-0.0006 on the 0-1 scale) wherever count, "
                    "share, and num_tested are all non-NULL. Verified max "
                    "bronze deviation 0.0005 — holds even on the foster_care "
                    "shortfall rows (shares are computed against num_tested)."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_tested IS NOT NULL "
                    "AND num_tested > 0 AND ("
                    "(pct_beginning_learner IS NOT NULL AND "
                    "num_beginning_learner IS NOT NULL AND "
                    "ABS(pct_beginning_learner - CAST(num_beginning_learner "
                    "AS DOUBLE) / num_tested) > 0.0006) "
                    "OR (pct_developing_learner IS NOT NULL AND "
                    "num_developing_learner IS NOT NULL AND "
                    "ABS(pct_developing_learner - CAST(num_developing_learner "
                    "AS DOUBLE) / num_tested) > 0.0006) "
                    "OR (pct_proficient_learner IS NOT NULL AND "
                    "num_proficient_learner IS NOT NULL AND "
                    "ABS(pct_proficient_learner - CAST(num_proficient_learner "
                    "AS DOUBLE) / num_tested) > 0.0006) "
                    "OR (pct_distinguished_learner IS NOT NULL AND "
                    "num_distinguished_learner IS NOT NULL AND "
                    "ABS(pct_distinguished_learner - "
                    "CAST(num_distinguished_learner AS DOUBLE) / num_tested) "
                    "> 0.0006))"
                ),
                "mustBe": 0,
            },
            {
                "name": "subgroup_rows_have_all_students_row",
                "description": (
                    "Every row with demographic other than 'all' has an "
                    "'all' row in the same cell (same year, district_code, "
                    "school_code, grade_level and subject): a subgroup "
                    "cannot have test-takers where all students has none. "
                    "The foster_care rows the source publishes at untested "
                    "cells are dropped by the transform."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} t WHERE t.demographic <> "
                    "'all' AND NOT EXISTS (SELECT 1 FROM {object} a WHERE "
                    "a.demographic = 'all' AND a.year = t.year "
                    "AND a.grade_level = t.grade_level "
                    "AND a.subject = t.subject "
                    "AND a.district_code IS NOT DISTINCT FROM t.district_code "
                    "AND a.school_code IS NOT DISTINCT FROM t.school_code)"
                ),
                "mustBe": 0,
            },
        ],
        tags=SOURCE_TAGS,
        search_aliases={
            "en": [
                "EOG by grade",
                "proficient or above",
                "achievement levels",
                "EOG proficiency",
                "scores by subgroup",
                "grade-by-grade results",
                "GMAS",
                "test scores by demographic",
            ],
            "es": [
                "exámenes finales por grado",
                "nivel de dominio",
                "niveles de logro",
                "competentes o superior",
                "exámenes por subgrupo",
                "resultados por grado",
                "pruebas estatales",
                "puntajes por demografía",
            ],
        },
    )


if __name__ == "__main__":
    main()
