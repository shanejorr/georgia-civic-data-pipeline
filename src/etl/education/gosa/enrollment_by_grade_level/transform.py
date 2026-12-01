"""Transform bronze enrollment_by_grade_level files into gold fact tables.

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — student enrollment
counts by grade level for every Georgia public school, school district, and
the state, school years 2010-11 through 2024-25 (15 bronze CSV files; the
filename year equals the ending calendar year of the school year and is
cross-checked against the in-file LONG_SCHOOL_YEAR). Each (geography, grade,
period) cell carries one metric: the number of enrolled students, snapshotted
twice per school year (Fall and Spring — GaDOE's twice-yearly FTE enrollment
collection cycles).

Design decisions (from bronze-data-structure.md and data-cleaning-standards):

- **Two eras, one transform body.** Era 1 (2023-2025) adds a constant
  ``#RPT_NAME`` column ("Enrollment_by_Grade") and emits sparse school rows
  (~28k rows/year): a school row exists for exactly the grades in that
  school's published ``GRADES_SERVED_DESC`` (verified 2023, 2024, 2025),
  while district and state rows stay dense (every published district carries
  all 13 grades x 2 periods; a grade it does not serve is a TFS row). Era 2
  (2011-2022) has no ``#RPT_NAME`` and emits a dense set (~65k rows/year:
  every present (entity, period) pair carries all 13 grade rows, with 0 or
  TFS for grades not served). After uppercasing column names and dropping
  ``#RPT_NAME``, both eras share the same 7 working columns, so a single
  body handles both. Era detection is by column signature, never year range.
  The 2025 file has Era 1's exact 11-column signature and needs no new
  handling.
- **2012 casing quirk.** The 2012 file alone names the metric column
  ``Enrollment_Count``; every other file uses ``ENROLLMENT_COUNT``. All
  column names are uppercased immediately after read to absorb this.
- **Three suppression regimes** for ``ENROLLMENT_COUNT``:
  (1) 2011-2020 — no suppression; ``0`` is a true zero (grade not served)
  and is preserved as a real value, never NULLed; (2) 2021-2022 — any cell
  <10 (including true zeros) is the literal ``TFS``, mapped to NULL by
  ``read_bronze_file``'s shared suppression markers; (3) 2023-2025 — TFS
  continues AND school rows for grades outside the school's grades-served
  list are no longer emitted at all (row count roughly halves).
- **2022 School+ALL sentinel twins are dropped (52 rows).** The 2022 file
  alone emits rows with ``DETAIL_LVL_DESC='School'`` but
  ``INSTN_NUMBER='ALL'`` for two single-school charter districts (7830627
  Atlanta SMART Academy, 7830636 Northwest Classical Academy; 26 rows
  each). Verified against bronze: every such row exactly duplicates the
  matching school-coded row's ENROLLMENT_COUNT for the same (district,
  period, grade), and neither district has District-level rows in 2022 —
  so the ALL-row is a redundant copy of the lone school, not a real
  district aggregate. The rows are dropped, guarded by an exact-duplicate
  assertion (the drop hard-fails if a twin ever lacks a matching
  school-coded row) and recorded via ``manifest.record_filtered``. Both
  districts are single-school charters with no 2022 District rows, so the
  D-9 copy (below) then builds their 52 district rows from the school rows:
  the same values the twins carried.
- **Grade encoding.** Bronze mixes ``K`` with ordinal-suffix strings
  (``1st``..``12th``); gold uses the canonical §16 vocabulary via the
  shared ``normalize_grade_column`` (``'k'``, ``'01'``..``'12'``). This
  source publishes no PK and no cross-grade aggregate row, so ``'pk'`` /
  ``'all'`` never appear.
- **No demographic column.** No file publishes any demographic breakdown —
  every row is a total count, so the column is omitted per §5.
- **ID formatting.** ``district_code`` zfill(3) (3-char standard codes,
  plus state agency 891 and, from 2020, the combined State Schools code
  799; 7-char state-charter 782 / commission-charter 783 codes pass through
  unchanged — present in EVERY year 2011-2025, not just recent ones — as do
  the 7-char state-school codes 7991893-7991895 in 2011-2019);
  ``school_code`` zfill(4). The bronze ``ALL`` sentinel in
  either ID column becomes NULL. All codes join the districts/schools
  dimensions with zero misses (verified across all 15 years).
- **Revised 2024 file used as published.** The publisher re-issued the
  2023-24 file (bronze replaced 2026-10-24). Against the earlier copy, state
  and district rows are identical; school rows lose 162 and gain 116 keys
  (0 value changes on shared keys) because those schools'
  ``GRADES_SERVED_DESC`` lists changed in the revision (every removed row is
  a grade the revised list drops, every added row one it adds). 41 removed
  and 58 added rows carry real
  counts, so this is not suppression-only. The transform takes the file
  as published and does not restore removed rows (bronze-faithful).
- **District-row coverage; single-school charters copied (D-9).**
  School-only entities (School rows, no District rows) are 16 in 2023-2024
  and 26 in 2025: single-school state charters (7-digit 782/783 codes: 14,
  14 and 24) plus 799 and 891; also 6 charters in 2018, 2 in 2019 and the
  2 twin-drop charters in 2022. Where a single-school charter does publish
  its District rows they are exactly its school rows, plus, in the sparse
  era, a NULL (TFS) row for every (period, grade) the school does not
  serve (all 1,134 such rows in 2023-2025 are NULL; re-checked on every run
  by ``single_school_charter_district_rows_equal_school_rows``). So
  ``_charter_district_rows.add_single_school_charter_district_rows`` copies
  the school rows to the district level from 2018 on, and
  ``_pad_copied_districts_to_full_grid`` adds the NULL rows in sparse-era
  years (both on the manifest as ``derived``). 799 and 891 (several
  schools) are never rebuilt; the limitations state the district-sum
  shortfall they leave. School 714/0111 (new in 2025) has Spring rows only
  — a real source shape, not a defect.
- **Dedup tie-break.** Each bronze file covers exactly one school year and
  no file overlaps another; verified zero duplicate (year, geography,
  period, grade) keys across all 859k rows post twin-drop, so dedup is
  purely defensive. ``sort_col="num_students"`` documents the safety net:
  if a future republication introduces duplicates, prefer the row with a
  reported (non-NULL) count over a suppressed placeholder. The collision
  guard runs first so divergent-metric duplicates raise instead of being
  silently resolved.
- **No §4b masks.** The metric is a non-negative integer count; bronze
  contains only digit strings (verified: every non-TFS value matches
  ^\\d+$ in every year), so no impossible values exist to NULL.
- **Quality checks (§15b).** Single count metric, no demographics — no
  partition-sum or co-null shapes exist. Authored checks pin structural
  facts proven against bronze: exactly 13 state rows per (year, period)
  and 26 per year; the 2011-2022 dense-era invariant that every
  (geography, period) group carries all 13 grade rows; its 2023-onward
  counterpart that every district carries all 26 (period, grade) rows
  (only school rows are sparse; copied charter districts are padded to
  match); NULL counts only from 2021 onward (no
  suppression existed before); and ID length facts (district_code 3 or 7
  chars, school_code 4 chars).

Judgment calls (non-interactive run):

1. Dropped (not reclassified) the 52 School+ALL twin rows in 2022 — see
   above; exact-duplicate guard makes the decision self-verifying. (Since
   D-9 the single-school charter copy rebuilds the same 52 district rows
   from the school rows.)
2. Named the gold metric ``num_students`` (§16 canonical for an
   enrollment-slice count) over the structure doc's suggested
   ``enrollment_count``; the doc predates the vocabulary registry entry.
3. Bronze ``GRADES_SERVED_DESC`` (institution metadata), name columns
   (dimension attributes), and the constant ``#RPT_NAME`` are not carried
   into gold, per the structure doc's Gold Schema Classification.
"""

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME, SOURCE_TAGS, SOURCE_URL
from src.etl.education.gosa._charter_district_rows import (
    add_single_school_charter_district_rows,
    charter_district_quality_check,
)
from src.utils.grades import GRADE_LEVEL_MAP, normalize_grade_column
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files, read_bronze_file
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

TOPIC = "enrollment_by_grade_level"
BRONZE_DIR = Path("data/bronze/education/gosa/enrollment_by_grade_level")
GOLD_DIR = Path("data/gold/education/enrollment_by_grade_level")

# Bronze sentinel marking aggregate rows in the two ID columns:
# SCHOOL_DSTRCT_CD='ALL' on state rows; INSTN_NUMBER='ALL' on state and
# district rows (and, in 2022 only, on the 52 School-level twin rows).
BRONZE_ALL_SENTINEL = "ALL"

# Sentinel for unmapped categorical values (mirrors demographics/grades
# conventions so the manifest unmapped guard catches any new bronze label).
SENTINEL_UNMATCHED = "99999999"

# ENROLLMENT_PERIOD normalization: simple case folding, but routed through
# replace_strict + manifest so a new bronze label fails loudly.
ENROLLMENT_PERIOD_MAP: dict[str, str] = {
    "Fall": "fall",
    "Spring": "spring",
}

# Era detection by column signature (post-uppercase), most specific first:
# Era 1's signature is Era 2's plus #RPT_NAME, so Era 1 must be checked
# before Era 2 (whose columns are a subset of Era 1's).
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_1_2023_2025_rpt_name_sparse": [
        "#RPT_NAME",
        "LONG_SCHOOL_YEAR",
        "DETAIL_LVL_DESC",
        "SCHOOL_DSTRCT_CD",
        "INSTN_NUMBER",
        "ENROLLMENT_PERIOD",
        "GRADE_LEVEL",
        "ENROLLMENT_COUNT",
    ],
    "era_2_2011_2022_dense": [
        "LONG_SCHOOL_YEAR",
        "DETAIL_LVL_DESC",
        "SCHOOL_DSTRCT_CD",
        "INSTN_NUMBER",
        "ENROLLMENT_PERIOD",
        "GRADE_LEVEL",
        "ENROLLMENT_COUNT",
    ],
}

# The 7 bronze columns every era must carry (post-uppercase). Anything
# missing means source drift — fail loudly instead of emitting NULLs.
REQUIRED_BRONZE_COLUMNS = frozenset(
    {
        "LONG_SCHOOL_YEAR",
        "DETAIL_LVL_DESC",
        "SCHOOL_DSTRCT_CD",
        "INSTN_NUMBER",
        "ENROLLMENT_PERIOD",
        "GRADE_LEVEL",
        "ENROLLMENT_COUNT",
    }
)

# Gold fact column order. detail_level is carried for dedup / geography
# nulling / export splitting, then dropped by export_to_parquet(). No
# demographic column — this dataset has no demographic breakdowns.
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "enrollment_period",
    "grade_level",
    "num_students",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "detail_level": pl.Utf8,
    "enrollment_period": pl.Utf8,
    "grade_level": pl.Utf8,
    "num_students": pl.Int64,
}

METRIC_COLUMNS: list[str] = ["num_students"]

# Natural key for the collision guard: a fact cell is one
# (year, geography, period, grade) at one detail level.
NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "enrollment_period",
    "grade_level",
]

# Canonical grade vocabulary this source publishes (no 'pk', no 'all').
GRADE_LEVEL_VALUES: list[str] = [f"{n:02d}" for n in range(1, 13)] + ["k"]

# Era whose school rows are sparse (Era 1): a copied district is padded to
# the full grid in these files' years (see _pad_copied_districts_to_full_grid).
SPARSE_ERA = "era_1_2023_2025_rpt_name_sparse"


# NULL rows added to a copied district (D-9) in a sparse-era year, so it
# carries all 26 (period, grade) rows like every district the source
# publishes in that era (manifest `derived` events, this reason).
DISTRICT_GRID_PAD_REASON = (
    "single-school charter district copied from its school rows (D-9), "
    "padded with NULL rows to the full 2 periods x 13 grades grid that "
    "every published district carries in the sparse era (2023 onward)"
)


def _pad_copied_districts_to_full_grid(
    combined: pl.DataFrame,
    copied: pl.DataFrame,
    sparse_years: set[int],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Give each copied district the dense grid of a published district.

    In the sparse era (Era 1, 2023 onward) school rows exist only for the
    grades a school serves, while every district the source publishes
    carries all 26 (period, grade) rows, a grade it does not serve being a
    TFS (NULL) row. A single-school charter's published district rows are
    exactly its school rows plus such NULL rows (all 1,134 extra rows in
    2023-2025 are NULL), so a district copied from the school rows by
    ``add_single_school_charter_district_rows`` is padded the same way. In
    the dense era (2011-2022) the school rows already carry every grade of
    each period they publish, so nothing is added.

    Args:
        combined: The frame after the copy (school, district, state rows).
        copied: (year, district_code) of the copied districts.
        sparse_years: Years read from an Era 1 (sparse) file.
        manifest: Receives one ``record_derived`` event per padded year.
    """
    targets = copied.filter(pl.col("year").is_in(sorted(sparse_years)))
    if targets.height == 0:
        return combined
    grid = pl.DataFrame(
        {"enrollment_period": list(ENROLLMENT_PERIOD_MAP.values())}
    ).join(pl.DataFrame({"grade_level": GRADE_LEVEL_VALUES}), how="cross")
    full = targets.join(grid, how="cross")
    present = combined.filter(pl.col("detail_level") == "district").select(
        "year", "district_code", "enrollment_period", "grade_level"
    )
    pad = (
        full.join(
            present,
            on=["year", "district_code", "enrollment_period", "grade_level"],
            how="anti",
        )
        .with_columns(
            pl.lit(None, dtype=pl.Utf8).alias("school_code"),
            pl.lit("district").alias("detail_level"),
            pl.lit(None, dtype=pl.Int64).alias("num_students"),
        )
        .select(STANDARD_COLUMNS)
    )
    per_year = (
        pad.group_by("year")
        .agg(pl.len().alias("n"), pl.col("district_code").unique().sort())
        .sort("year")
    )
    for year, count, codes in per_year.iter_rows():
        manifest.record_derived(
            int(year), int(count), DISTRICT_GRID_PAD_REASON, codes=codes
        )
    return pl.concat([combined, pad], how="vertical")


# =============================================================================
# Helpers
# =============================================================================


def _parse_year_from_long_school_year(value: str) -> int:
    """Parse the ending calendar year from a ``YYYY-YY`` school-year string.

    Args:
        value: Bronze LONG_SCHOOL_YEAR value (e.g., ``"2023-24"``).

    Returns:
        Ending calendar year (e.g., 2024).

    Raises:
        ValueError: If the value doesn't match the ``YYYY-YY`` format.
    """
    match = re.fullmatch(r"(\d{4})-(\d{2})", value.strip())
    if not match:
        raise ValueError(f"Unexpected LONG_SCHOOL_YEAR format: {value!r}")
    start_year, end_suffix = int(match.group(1)), int(match.group(2))
    # All files are 2000s school years; the century carry is well-defined.
    return (start_year // 100) * 100 + end_suffix


def _extract_year_from_filename(name: str) -> int:
    """Extract the 4-digit year from ``enrollment_by_grade_level_YYYY.csv``.

    Anchored to the topic prefix so unrelated 4-digit substrings in a future
    filename cannot confuse year extraction.
    """
    match = re.search(r"enrollment_by_grade_level_(\d{4})", name)
    if not match:
        raise ValueError(f"Cannot extract year from filename: {name!r}")
    return int(match.group(1))


def _drop_school_all_sentinel_twins(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Drop School-level rows carrying the ``INSTN_NUMBER='ALL'`` sentinel.

    2022-only bronze quirk: two single-school charter districts (7830627,
    7830636) publish each cell twice — once school-coded, once with the
    ``ALL`` sentinel. The sentinel twin is a redundant copy of the lone
    school, not a district aggregate (neither district has District-level
    rows). Every dropped row must exactly duplicate a school-coded row's
    count for the same (district, period, grade) — guarded below so any
    future non-duplicate School+ALL row hard-fails instead of being lost.
    """
    twin_mask = (pl.col("detail_level") == "school") & (
        pl.col("INSTN_NUMBER") == BRONZE_ALL_SENTINEL
    )
    twins = df.filter(twin_mask)
    if twins.height == 0:
        return df

    join_cols = ["SCHOOL_DSTRCT_CD", "ENROLLMENT_PERIOD", "GRADE_LEVEL", "_count_chk"]
    # NULL-safe duplicate check: TFS counts are NULL after read, and polars
    # joins treat NULL != NULL — fill with a sentinel so NULL twins match.
    twins_chk = twins.with_columns(
        pl.col("ENROLLMENT_COUNT").fill_null("__NULL__").alias("_count_chk")
    )
    school_coded_chk = df.filter(
        (pl.col("detail_level") == "school") & ~twin_mask.fill_null(False)
    ).with_columns(pl.col("ENROLLMENT_COUNT").fill_null("__NULL__").alias("_count_chk"))
    unmatched = twins_chk.join(
        school_coded_chk.select(join_cols).unique(), on=join_cols, how="anti"
    )
    if unmatched.height:
        sample = unmatched.select(
            "SCHOOL_DSTRCT_CD", "ENROLLMENT_PERIOD", "GRADE_LEVEL"
        ).head(5)
        raise ValueError(
            f"Year {year}: {unmatched.height} School-level row(s) with "
            f"INSTN_NUMBER='ALL' do NOT duplicate a school-coded row — "
            f"refusing to drop. Sample: {sample.to_dicts()}"
        )

    df = df.filter(~twin_mask)
    manifest.record_filtered(
        year, twins.height, "school_all_sentinel_twin_of_school_coded_row"
    )
    logger.info(
        f"Year {year}: Dropped {twins.height} School-level row(s) with "
        f"INSTN_NUMBER='ALL' (exact duplicates of the school-coded rows for "
        f"single-school charter districts "
        f"{sorted(twins['SCHOOL_DSTRCT_CD'].unique().to_list())})."
    )
    return df


# =============================================================================
# Shared era transform body
# =============================================================================


def _transform(
    df: pl.DataFrame, year: int, era: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Transform one bronze file (either era) to gold shape.

    Both eras share the same 7 working columns after uppercase + #RPT_NAME
    drop; era differences (sparsity, suppression regime) need no branching
    here because they only affect which rows/values exist, not their shape.
    """
    missing = REQUIRED_BRONZE_COLUMNS - set(df.columns)
    if missing:
        raise ValueError(
            f"Year {year} ({era}): bronze is missing required columns "
            f"{sorted(missing)}. Present: {sorted(df.columns)}"
        )

    # detail_level from the explicit bronze DETAIL_LVL_DESC; year as a
    # literal (already cross-checked against LONG_SCHOOL_YEAR upstream).
    df = df.with_columns(
        pl.lit(year).cast(pl.Int32).alias("year"),
        pl.col("DETAIL_LVL_DESC").str.to_lowercase().alias("detail_level"),
    )

    # 2022-only quirk: School rows carrying the ALL sentinel duplicate the
    # school-coded rows of single-school charter districts — drop, guarded.
    df = _drop_school_all_sentinel_twins(df, year, manifest)

    # Normalize enrollment_period (Fall/Spring -> fall/spring), recorded so
    # the manifest unmapped guard catches any new bronze label.
    bronze_period = df["ENROLLMENT_PERIOD"]
    df = df.with_columns(
        pl.col("ENROLLMENT_PERIOD")
        .replace_strict(ENROLLMENT_PERIOD_MAP, default=SENTINEL_UNMATCHED)
        .alias("enrollment_period")
    )
    manifest.record_categorical(
        column="enrollment_period",
        map_dict=ENROLLMENT_PERIOD_MAP,
        bronze_series=bronze_period,
        gold_series=df["enrollment_period"],
    )

    # Normalize grade_level via the shared §16 normalizer (K, 1st..12th ->
    # k, 01..12). Record the effective map slice (the spellings actually
    # observed) so map_used stays reviewable; unmapped values still raise.
    bronze_grade = df["GRADE_LEVEL"]
    df = df.with_columns(normalize_grade_column("GRADE_LEVEL").alias("grade_level"))
    observed_grades = {
        str(v).strip().upper() for v in bronze_grade.drop_nulls().unique().to_list()
    }
    grade_map_slice = {
        g: GRADE_LEVEL_MAP[g] for g in observed_grades & GRADE_LEVEL_MAP.keys()
    }
    manifest.record_categorical(
        column="grade_level",
        map_dict=grade_map_slice,
        bronze_series=bronze_grade,
        gold_series=df["grade_level"],
    )

    # ID formatting: ALL sentinel -> NULL; otherwise zfill (3-char standard
    # district codes pad, 7-char charter/state-school codes pass through;
    # school codes pad to 4). Codes verified to join the dimensions.
    # Metric: TFS already NULL from read; cast strict=False so any other
    # non-numeric residue becomes NULL instead of crashing. True zeros in
    # 2011-2020 pass through as real Int64 zeros — never NULLed.
    df = df.with_columns(
        pl.when(pl.col("SCHOOL_DSTRCT_CD") == BRONZE_ALL_SENTINEL)
        .then(None)
        .otherwise(pl.col("SCHOOL_DSTRCT_CD").str.zfill(3))
        .alias("district_code"),
        pl.when(pl.col("INSTN_NUMBER") == BRONZE_ALL_SENTINEL)
        .then(None)
        .otherwise(pl.col("INSTN_NUMBER").str.zfill(4))
        .alias("school_code"),
        pl.col("ENROLLMENT_COUNT").cast(pl.Int64, strict=False).alias("num_students"),
    )

    return df.select(STANDARD_COLUMNS)


# =============================================================================
# Per-file dispatch
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame | None:
    """Read one bronze file, detect its era, and transform it to gold shape."""
    # All-string read: ID columns keep leading zeros, and the literal TFS
    # suppression marker becomes NULL via the shared SUPPRESSION_VALUES.
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    filename_year = _extract_year_from_filename(path.name)
    manifest.record_read_loss(
        filename_year, path.name, loss["raw_rows"], loss["parsed_rows"]
    )

    # Uppercase all column names to absorb the 2012 `Enrollment_Count`
    # casing quirk before era detection ('#RPT_NAME' is unaffected).
    df = df.rename({c: c.upper() for c in df.columns})

    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        raise ValueError(f"{path.name}: no era signature matched columns {df.columns}")

    # Era-1-only constant report-name column carries no information.
    if "#RPT_NAME" in df.columns:
        df = df.drop("#RPT_NAME")

    # Cross-check the filename year against LONG_SCHOOL_YEAR (one school
    # year per file); a mismatch means source drift, not a parse choice.
    long_years = df["LONG_SCHOOL_YEAR"].drop_nulls().unique().to_list()
    if len(long_years) != 1:
        raise ValueError(
            f"{path.name}: expected exactly one LONG_SCHOOL_YEAR, got {long_years}"
        )
    year = _parse_year_from_long_school_year(long_years[0])
    if year != filename_year:
        raise ValueError(
            f"{path.name}: filename year {filename_year} != LONG_SCHOOL_YEAR "
            f"{long_years[0]!r} ending year {year} — source drift."
        )

    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)

    if df.height == 0:
        logger.warning(f"{path.name}: bronze file is empty, skipping")
        return None

    logger.info(f"Processing {path.name} (year={year}, era={era}, rows={df.height:,})")
    return _transform(df, year, era, manifest)


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for enrollment_by_grade_level."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform every bronze file (read-loss accounted per file).
    all_dfs: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR):
        result = transform_file(path, manifest)
        if result is not None and result.height > 0:
            all_dfs.append(result)
    if not all_dfs:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    # 2. Harmonize dtypes across eras and concatenate.
    all_dfs = harmonize_columns(all_dfs, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(all_dfs)
    logger.info(f"Combined {combined.height:,} rows across {len(all_dfs)} files")

    # 2b. Single-school charters whose district rows the source omits
    # (2018 on): copy the one school's rows to the district level (D-9; see
    # the module docstring), then pad each copy in a sparse-era year to the
    # full 26-row grid every published district carries. Before the
    # collision guard so it sees them.
    before = combined.filter(pl.col("detail_level") == "district").select(
        "year", "district_code"
    )
    combined = add_single_school_charter_district_rows(combined, manifest=manifest)
    copied = (
        combined.filter(pl.col("detail_level") == "district")
        .select("year", "district_code")
        .unique()
        .join(before.unique(), on=["year", "district_code"], how="anti")
    )
    sparse_years = {
        int(f["year"]) for f in manifest.files_processed if f["era"] == SPARSE_ERA
    }
    combined = _pad_copied_districts_to_full_grid(
        combined, copied, sparse_years, manifest
    )

    # 3. Collision guard BEFORE dedup: duplicate keys with divergent counts
    # would mean an era-routing or sentinel-handling bug and must raise.
    # Verified zero duplicate keys in current bronze (post twin-drop).
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: each file is one non-overlapping school year, so dedup is
    # purely defensive. sort_col="num_students" prefers a row with a
    # reported count over a suppressed/NULL placeholder if a future
    # republication ever introduces duplicates.
    pre_dedup = dict(combined.group_by("year").len().iter_rows())
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=[
            "year",
            "district_code",
            "school_code",
            "enrollment_period",
            "grade_level",
        ],
        district_keys=["year", "district_code", "enrollment_period", "grade_level"],
        state_keys=["year", "enrollment_period", "grade_level"],
        sort_col="num_students",
    )
    post_dedup = dict(combined.group_by("year").len().iter_rows())
    for year in sorted(pre_dedup):
        removed = pre_dedup[year] - post_dedup.get(year, 0)
        if removed > 0:
            manifest.record_filtered(year, removed, "duplicate_rows_deduped")

    # 4. Geography nulling from the shared domain rules — defensive no-op
    # here (ALL sentinels already became NULL per-file) but keeps transform
    # and validator on one rule source. No §4b masks apply (non-negative
    # integer counts only; bronze verified all-digit strings).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # Expected NULL-rate spike: 2011-2020 have 0% NULL num_students, while
    # the TFS years 2021-2022 (~58%) and 2023-2025 (~3-4%) exceed the median —
    # a documented consequence of the suppression-regime change.
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning(
            f"NULL-rate spikes (expected, TFS regime change): {spike_result.details}"
        )
    validate_output(
        combined,
        required_non_null=["year", "detail_level", "enrollment_period", "grade_level"],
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
        f"Done. Bronze rows: {summary['total_bronze']:,}; "
        f"gold rows: {summary['total_gold']:,}; "
        f"years: {summary['years_processed']}"
    )

    # 7. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _emit_contract_and_readme(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract and gold README via ``write_data_dictionary``.

    Kept out of ``main()`` so the pipeline flow stays readable. The column
    declaration order MUST match STANDARD_COLUMNS minus ``detail_level``.
    """
    write_data_dictionary(
        version="1.1.0",
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Student enrollment counts by grade level for every Georgia "
            "public school, school district, and the state, published by "
            "GOEWS (formerly GOSA) for school years 2010-11 through 2024-25. "
            "Each row is the "
            "total number of students enrolled in one grade (K through 12) "
            "at one entity in one enrollment-snapshot period — GaDOE counts "
            "enrollment twice per school year (Fall and Spring collection "
            "cycles), and both snapshots are preserved as distinct rows. "
            "There is no demographic breakdown: every row is a total count "
            "for its (year, geography, period, grade) cell."
        ),
        title="Enrollment by Grade Level",
        summary=(
            "Student enrollment counts by grade (K-12) for each Georgia "
            "school, district, and the state, per Fall/Spring snapshot, "
            "2011-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending calendar year of the school year (2024 = "
                    "2023-24). Parsed from the bronze LONG_SCHOOL_YEAR and "
                    "cross-checked against the filename year."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "nullable": True,
                "example": "601",
                "description": (
                    "GOSA district code (FK to districts dimension): "
                    "3-character zero-padded code for standard county/city "
                    "districts, the state agency 891 (Dept. of Juvenile "
                    "Justice, 2016 onward) and, from 2020, the combined "
                    "State Schools code 799; 7-character code for "
                    "state-charter (782 prefix) and commission-charter (783 "
                    "prefix) entities in every year 2011-2025, and for the "
                    "individual state schools (7991893-7991895) in "
                    "2011-2019. NULL on state-level aggregate rows (bronze "
                    "sentinel 'ALL')."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "nullable": True,
                "example": "0103",
                "description": (
                    "4-character zero-padded GOSA school code (composite FK "
                    "to schools dimension with district_code; school codes "
                    "are not globally unique on their own). NULL on district- "
                    "and state-level aggregate rows (bronze sentinel 'ALL')."
                ),
            },
            {
                "name": "enrollment_period",
                "type": "string",
                "nullable": False,
                "example": "fall",
                "validValues": ["fall", "spring"],
                "short_description": (
                    "Enrollment snapshot within the school year: fall "
                    "(October) or spring (March); never sum across them."
                ),
                "description": (
                    "Enrollment-count snapshot within the school year: "
                    "'fall' (October collection) or 'spring' (March "
                    "collection). Both snapshots exist for nearly every "
                    "entity — queries wanting one headline count per year "
                    "must filter to a single period, never sum across them."
                ),
            },
            {
                "name": "grade_level",
                "type": "string",
                "nullable": False,
                "example": "03",
                "validValues": sorted(GRADE_LEVEL_VALUES),
                "short_description": (
                    "Grade of the students counted: 'k' for kindergarten, "
                    "'01'-'12' for grades 1-12; no pre-K or all-grades row."
                ),
                "description": (
                    "Grade level of the students counted: 'k' for "
                    "kindergarten, '01' through '12' for grades 1-12 "
                    "(canonical zero-padded codes per the shared grade "
                    "vocabulary). This source publishes no pre-K row and no "
                    "cross-grade aggregate row, so 'pk' and 'all' never "
                    "appear. Bronze spellings were K and 1st..12th."
                ),
            },
            {
                "name": "num_students",
                "type": "int64",
                "unit": "count",
                "key_metric": True,
                "nullable": True,
                "example": 80,
                "null_meaning": (
                    "Varies by year: never NULL in 2011-2020 (zeros are real "
                    "and preserved); in 2021-2022 NULL is a TFS suppression "
                    "that conflates true zeros with counts 1-9; in 2023-2025 "
                    "NULL means a suppressed <10 cell. In 2023-2025 a school "
                    "row exists only for the grades in the school's "
                    "published grades-served list, so any other grade is an "
                    "absent row, not a NULL; district and state rows still "
                    "carry all 13 grades in both periods, so a grade a "
                    "district does not serve is a NULL (suppressed) row."
                ),
                "short_description": (
                    "Number of students enrolled in this grade and period "
                    "at this entity."
                ),
                "description": (
                    "Number of students enrolled in this grade and period at "
                    "this entity. Three source regimes govern 0 vs NULL: "
                    "(1) 2011-2020 — no suppression; an explicit 0 is a true "
                    "zero (grade not served) and is preserved; (2) 2021-2022 "
                    "— the source replaces both true zeros and counts 1-9 "
                    "with 'TFS' (Too Few Students), stored as NULL here; "
                    "(3) 2023-2025 — TFS suppression continues AND school "
                    "rows for grades outside the school's published "
                    "grades-served list are no longer emitted, roughly "
                    "halving the row count per year (district and state "
                    "rows still carry all 13 grades in both periods)."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        # Extends (not replaces) the emitter's auto-derived prose: GOSA
        # publishes each detail level independently, so component sums do
        # not reconcile exactly to the published aggregates (data-review
        # finding; bronze-faithful source characteristic).
        limitations=(
            "Suppressed cells are NULL (not zero). State rows have NULL "
            "district_code and school_code. District rows have NULL "
            "school_code. State and district rows are independently "
            "published GOSA aggregates, not derived sums (except a "
            "single-school charter's district rows, see below). In "
            "2011-2022, year-period grand totals of district rows and of "
            "school rows are within 0.07%% of the state row (at most "
            "0.068%%, 2022 Fall school rows), and each state (period, "
            "grade) cell is within 0.2%% of its summed district rows and of "
            "its summed school rows. A district row can differ much more from "
            "its own school rows: state-agency district 891 (Dept. of "
            "Juvenile Justice) publishes district rows up to 138 students "
            "above the sum of its facility rows (2020 Fall grade 9: 215 vs "
            "77); in 2011-2020 every other district row is within 10 "
            "students of the sum of its school rows. Some entities "
            "publish School rows but no District rows: single-school state "
            "charters (7-digit district codes; 6 in 2018, 2 in 2019, 2 in "
            "2022, 14 in 2023 and 2024, 24 in 2025) and, from 2023, 799 "
            "(State Schools) and 891 (DJJ). For a single-school charter the "
            "district rows are then a copy of its one school's rows, with a "
            "NULL row for each (period, grade) the school does not serve "
            "from 2023 on, exactly as the source's own district rows for "
            "such a charter look. 799 and 891 have several schools and stay "
            "missing, so from 2023 summed district rows fall short of the "
            "state row: 0.02%% in 2023 (about 320-330 students per period), "
            "0.09-0.10%% in 2024 (about 1,490-1,650) and 0.05%% in 2025 "
            "(about 860-870), and at most 0.24%% in an individual (period, "
            "grade) cell. Also in "
            "2023-2025, a school row exists only for the grades in that "
            "school's published grades-served list, so a grade the source "
            "leaves off a school's list is absent even when the district "
            "row counts those students (clearest in 2024, from the "
            "publisher's revised file: Carrollton City's 6th grade has a "
            "district row of 414 in Fall but no unsuppressed school row). "
            "Do not treat component sums as exact reconciliations, and do "
            "not use district rows as a statewide rollup for 2023 onward."
        ),
        tags=SOURCE_TAGS,
        quality_checks=[
            {
                "name": "district_never_below_any_own_school",
                "description": (
                    "Hierarchy monotonicity: a published district aggregate is never "
                    "smaller than any single school row of the same (year, period, "
                    "grade) in that district (0 violations on 701,455 non-NULL "
                    "district/school pairs across 79,731 district cells, 2011-2025; "
                    "NULL cells drop out, so suppression cannot false-positive). The "
                    "reverse direction is deliberately unchecked because the source "
                    "publishes levels independently."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT d.year, d.district_code, "
                    "d.enrollment_period, d.grade_level FROM {object} d "
                    "JOIN {object} s ON s.year = d.year "
                    "AND s.district_code = d.district_code "
                    "AND s.enrollment_period = d.enrollment_period "
                    "AND s.grade_level = d.grade_level AND s.school_code IS NOT NULL "
                    "WHERE d.school_code IS NULL AND d.district_code IS NOT NULL "
                    "AND d.num_students IS NOT NULL AND s.num_students IS NOT NULL "
                    "AND d.num_students < s.num_students) t"
                ),
                "mustBe": 0,
            },
            {
                "name": "state_never_below_any_district",
                "description": (
                    "Hierarchy monotonicity one level up: the state aggregate is never "
                    "smaller than any single district row of the same (year, period, "
                    "grade) (0 violations on 79,782 non-NULL state/district pairs, "
                    "2011-2025)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT st.year, st.enrollment_period, "
                    "st.grade_level FROM {object} st JOIN {object} d ON d.year = "
                    "st.year AND d.enrollment_period = st.enrollment_period AND "
                    "d.grade_level = st.grade_level AND d.district_code IS NOT NULL "
                    "AND d.school_code IS NULL WHERE st.district_code IS NULL AND "
                    "st.num_students IS NOT NULL AND d.num_students IS NOT NULL AND "
                    "st.num_students < d.num_students) t"
                ),
                "mustBe": 0,
            },
            {
                "name": "state_rows_exactly_26_per_year",
                "description": (
                    "Every year publishes exactly 26 state-level rows (2 "
                    "enrollment periods x 13 grades K-12). Fewer means data "
                    "loss; more means a dedup or sentinel-routing bug. State "
                    "rows are those with NULL district_code AND NULL "
                    "school_code. Verified to hold for all 15 years."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM ("
                    "SELECT year, COUNT(*) AS n FROM {object} "
                    "WHERE district_code IS NULL AND school_code IS NULL "
                    "GROUP BY year) t WHERE t.n <> 26"
                ),
                "mustBe": 0,
            },
            {
                "name": "state_rows_13_grades_per_period",
                "description": (
                    "Each (year, enrollment_period) publishes exactly 13 "
                    "state-level grade rows (k, 01-12) — the per-period "
                    "refinement of the 26-per-year invariant, catching a "
                    "missing/duplicated grade even when the yearly total "
                    "still lands on 26."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM ("
                    "SELECT year, enrollment_period, COUNT(*) AS n "
                    "FROM {object} "
                    "WHERE district_code IS NULL AND school_code IS NULL "
                    "GROUP BY year, enrollment_period) t WHERE t.n <> 13"
                ),
                "mustBe": 0,
            },
            {
                "name": "dense_years_full_grade_set",
                "description": (
                    "Dense-era structural fact (2011-2022 files): every "
                    "(geography, enrollment_period) group carries exactly 13 "
                    "grade rows — the source emits all grades for every "
                    "present entity-period, with 0 or suppressed-NULL counts "
                    "for grades not served. Verified to hold for all 12 "
                    "dense years after the 2022 sentinel-twin drop. GROUP BY "
                    "treats NULL geography keys as equal, so one scan covers "
                    "state, district, and school levels. 2023 onward school "
                    "rows are sparse by design, so those years are excluded "
                    "here (their district rows are pinned by "
                    "sparse_years_district_rows_full_grade_set)."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM ("
                    "SELECT year, district_code, school_code, "
                    "enrollment_period, COUNT(*) AS n FROM {object} "
                    "WHERE year <= 2022 "
                    "GROUP BY year, district_code, school_code, "
                    "enrollment_period) t WHERE t.n <> 13"
                ),
                "mustBe": 0,
            },
            {
                "name": "sparse_years_district_rows_full_grade_set",
                "description": (
                    "Sparse-era structural fact (2023 onward): only school "
                    "rows are sparse. Every district with district rows "
                    "carries all 26 (period, grade) rows (2 periods x 13 "
                    "grades), with a suppressed-NULL count for a grade it "
                    "does not serve; a single-school charter's district "
                    "rows copied from its school rows are padded the same "
                    "way. Verified 2023 (224 districts, 14 of them copied), "
                    "2024 (232, 14) and 2025 (232, 24). Grain uniqueness "
                    "caps a group at 26, so 26 means complete."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM ("
                    "SELECT year, district_code, COUNT(*) AS n FROM {object} "
                    "WHERE year >= 2023 AND district_code IS NOT NULL "
                    "AND school_code IS NULL "
                    "GROUP BY year, district_code) t WHERE t.n <> 26"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_students_suppression_floor_from_2021",
                "description": (
                    "From 2021 onward the source suppresses any cell below "
                    "10 as TFS (stored as NULL), so no published "
                    "num_students under 10 can exist in 2021-2025 — a value "
                    "0-9 in those years means a suppression-handling or cast "
                    "regression. Verified: gold minimum is 10 in every "
                    "suppression-era year."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE year >= 2021 AND num_students IS NOT NULL "
                    "AND num_students < 10"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_students_never_null_before_2021",
                "description": (
                    "2011-2020 bronze has no suppression and no blank cells "
                    "(every value is a digit string, including true zeros), "
                    "so a NULL num_students in those years means a cast or "
                    "read regression. TFS suppression begins in 2021."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE year <= 2020 AND num_students IS NULL"
                ),
                "mustBe": 0,
            },
            {
                "name": "district_code_length_3_or_7",
                "description": (
                    "Non-NULL district_code is a 3-character standard code "
                    "or a 7-character charter/state-school code — any other "
                    "length means zfill or sentinel handling regressed."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE district_code IS NOT NULL "
                    "AND LENGTH(district_code) NOT IN (3, 7)"
                ),
                "mustBe": 0,
            },
            {
                "name": "school_code_length_4",
                "description": (
                    "Non-NULL school_code is always zero-padded to exactly "
                    "4 characters, matching the schools dimension key."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE school_code IS NOT NULL AND LENGTH(school_code) <> 4"
                ),
                "mustBe": 0,
            },
            charter_district_quality_check(
                keys=["enrollment_period", "grade_level"],
                metrics=["num_students"],
                allow_null_padding=True,
                description=(
                    "A single-school state charter (7-digit district code "
                    "starting 782 or 783 whose rows carry one school code "
                    "that year) has a district row for every school row, "
                    "on the same enrollment_period and grade_level, with "
                    "the same num_students; any other district row it has "
                    "is a NULL row for a (period, grade) its school does "
                    "not publish (the sparse-era grid). Checked in every "
                    "year 2011-2025. It covers the district rows the "
                    "source publishes (the evidence that copying is exact) "
                    "and the ones copied from the school row where the "
                    "source omits them (2018 on)."
                ),
            ),
        ],
        search_aliases={
            "en": [
                "K-12 headcount",
                "students per grade",
                "grade-level enrollment",
                "how many students",
                "fall and spring counts",
                "FTE count",
                "school size",
            ],
            "es": [
                "matrícula K-12",
                "estudiantes por grado",
                "cuántos estudiantes",
                "conteo otoño y primavera",
                "inscripción por grado",
                "número de alumnos",
                "matrícula escolar",
            ],
        },
    )


if __name__ == "__main__":
    main()
