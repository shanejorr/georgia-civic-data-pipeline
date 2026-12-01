"""Shared bronze logic for the two K-12 finance derived topics.

The GOSA K-12 Revenues and Expenditures report (15 bronze CSVs, school
years 2010-11 through 2024-25) publishes one row per (bucket, functional
category) cell per entity: a total dollar amount and a per-FTE dollar
amount at state / district / school detail. The two buckets are two
measure families — money coming in by funding source vs money going out
by spending function — so the education §2a restructure (2026-07) retired
the single `revenues_and_expenditures` topic and split it into two topics
that both read THIS shared bronze source
(`data/bronze/education/gosa/revenues_and_expenditures/` — the bronze dir
keeps the retired topic's name, exactly like the
`enrollment_by_subgroup_programs` shared-bronze precedent):

    * `k12_revenues`     — the "K-12 Revenues" rows: `revenue_source`
      (6 values) x `revenue_amount` / `revenue_per_pupil`. Districts +
      states ONLY — the source never publishes school-level revenues.
    * `k12_expenditures` — the "K-12 Expenditures" rows:
      `expenditure_function` (11 values) x `expenditure_amount` /
      `expenditure_per_pupil`. Schools + districts + states.

The old `rev_exp_category` column disappears — it IS the split. Each
topic filters the bronze to its bucket's rows (recording the dropped
sibling-family rows on its manifest) and recodes the bronze `Description`
labels through its own subset of the retired topic's category map.

This module owns everything the two transforms must agree on (era logic
carried over from the retired transform essentially verbatim):

    * **Three eras, detected by column signature.** Era 1 (2023-2025)
      renames every column (`LONG_SCHOOL_YEAR` / `SCHOOL_DSTRCT_CD` /
      `INSTN_NUMBER` / `DETAIL_LVL_DESC` ...); Era 3 (2012-2014) adds
      `FTE_COUNT` to the base 9-column schema; Eras 2+4 (2011,
      2015-2022) share one identical 9-column schema and one branch.
    * **Year cross-check.** Every file carries exactly one SCHOOL_YEAR /
      LONG_SCHOOL_YEAR value whose ending year must agree with the
      filename year — a misnamed file cannot silently mislabel a year.
    * **Detail level.** Era 2-4 derive it from the `ALL` sentinels (both
      ALL -> state; school ALL only -> district; else school). Era 1
      carries an explicit `DETAIL_LVL_DESC` whose fourth value
      `DOE OTHER` (2023-2024 files only; the 2025 file has just State /
      District / School, so the split finds no rows and records nothing)
      is split by `INSTN_NUMBER`: real institution number ->
      school (Era 2-4 comparability; expenditure rows only in practice),
      `INSTN_NUMBER='ALL'` -> district (the 16 RESA-style rollups; both
      buckets). Both routings are recorded as manifest reclassification
      events on the topic that owns the rows.
    * **ID formatting.** `ALL` sentinel -> NULL BEFORE zfill so the
      literal string can never be emitted as a code. zfill(3) pads
      district codes (7-char charter compounds pass through — never
      truncated); zfill(4) pads school codes (the 2012 file publishes a
      minority of school codes as 3-digit).
    * **Era 3 `FTE_COUNT` is verified, then dropped.** Only 3 of 15
      years carry it and the per-FTE column exists in every era. Before
      dropping, this module re-verifies the retired transform's fact at
      run time: `Dollars per FTE` = `REV_EXP_VALUE / FTE_COUNT` within
      half a cent wherever FTE is non-null and non-zero — so dropping
      the denominator loses no information.
    * **No suppression anywhere; negative dollars are real.** Neither
      monetary column carries TFS/`*`-style markers in any year
      (verified: zero cast-induced NULLs in all 15 files) —
      `suppressed_to_null=False` on both contracts. Signed dollars have
      no bounded scale: bronze publishes genuine negative budget
      adjustments in both metrics in every year; preserved as-is.
    * **Era 2-4 typo.** Bronze `School food Services` (lowercase `food`)
      is an upstream-report typo present in every year; the expenditure
      map normalizes it to `school_food_services`.
    * **Collision guard -> defensive dedup -> geography nulling** run
      here on each bucket frame. The per-file detail-level grain is
      unique in all 15 files (verified: zero duplicate key groups), so
      dedup is a safety net only; `sort_col=<amount column>` prefers the
      row with the larger reported dollar value over a null/zero
      placeholder if a future republication introduces duplicates.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME as SOURCE_NAME
from src.etl.education.gosa import SOURCE_URL as SOURCE_URL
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
    harmonize_columns,
    null_aggregate_geography,
)
from src.utils.validators import EDUCATION_DOMAIN_CONFIG

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/education/gosa/revenues_and_expenditures")

# Aggregate-row sentinel in the bronze ID columns (DISTRICT_CODE/SCHOOL_CODE
# in Era 2-4, SCHOOL_DSTRCT_CD/INSTN_NUMBER in Era 1). Becomes NULL in gold.
GEOGRAPHY_SENTINEL = "ALL"

# The two bucket values of the bronze Revenues/Expenditures column,
# identical in every year (verified across all 15 files). Any other value
# is a hard stop — it would mean a new measure family appeared in bronze.
KNOWN_BUCKET_VALUES: set[str] = {"K-12 Revenues", "K-12 Expenditures"}

# Bronze Description -> gold category, per bucket. The two maps are the
# disjoint subsets of the retired topic's 17-value CATEGORY_MAP (verified
# disjoint and identical in every year). `School food Services` preserves
# the upstream lowercase-`food` typo on the bronze side.
REVENUE_SOURCE_MAP: dict[str, str] = {
    "Federal": "federal",
    "Local": "local",
    "Other": "other",
    "State Lottery": "state_lottery",
    "State Other": "state_other",
    "State QBE": "state_qbe",
}
EXPENDITURE_FUNCTION_MAP: dict[str, str] = {
    "Debt Services": "debt_services",
    "General Administration": "general_administration",
    "Instruction": "instruction",
    "Instructional Support": "instructional_support",
    "Maintenance and Operations": "maintenance_and_operations",
    "Media": "media",
    "Pupil Services": "pupil_services",
    "Renovation and Capital Projects": "renovation_and_capital_projects",
    "School Administration": "school_administration",
    "School food Services": "school_food_services",
    "Transportation": "transportation",
}

# Era 1 explicit detail levels. `DOE OTHER` is split by INSTN_NUMBER at
# runtime (see _transform_era_1): real institution number -> school
# (Era 2-4 comparability), INSTN_NUMBER='ALL' -> district (RESA rollups).
# This dict carries the base mapping; the rollup branch is attested in the
# manifest under the synthetic key `DOE OTHER (INSTN_NUMBER=ALL)`.
DETAIL_LEVEL_MAP: dict[str, str] = {
    "State": "state",
    "District": "district",
    "School": "school",
    "DOE OTHER": "school",
}

# Era-detection signatures, most-specific first: Era 1 has wholly renamed
# columns; Era 3 is Era 2-4 plus FTE_COUNT, so it must be checked first.
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_1": [
        "LONG_SCHOOL_YEAR",
        "DETAIL_LVL_DESC",
        "SCHOOL_DSTRCT_CD",
        "INSTN_NUMBER",
        "REVENUES/EXPENDITURES",
        "DESCRIPTION",
        "REV_EXP_VALUE",
        "DOLLARS_PER_FTE",
    ],
    "era_3": [
        "SCHOOL_YEAR",
        "DISTRICT_CODE",
        "SCHOOL_CODE",
        "Revenues/Expenditures",
        "Description",
        "REV_EXP_VALUE",
        "Dollars per FTE",
        "FTE_COUNT",
    ],
    "era_2_4": [
        "SCHOOL_YEAR",
        "DISTRICT_CODE",
        "SCHOOL_CODE",
        "Revenues/Expenditures",
        "Description",
        "REV_EXP_VALUE",
        "Dollars per FTE",
    ],
}

# Era 3 per-FTE reconciliation tolerance: the published `Dollars per FTE`
# is rounded to the cent, so |published - value/FTE| can legitimately reach
# exactly half a cent; the small overage absorbs float error (observed max
# residual across 2012-2014: 0.005000000005).
FTE_RECONCILIATION_TOLERANCE = 0.0051


@dataclass(frozen=True)
class BucketSpec:
    """Everything that differs between the two derived topics."""

    name: str  # "revenues" | "expenditures"
    topic: str  # gold topic id
    sibling_topic: str  # the other derived topic's id
    bronze_value: str  # this bucket's Revenues/Expenditures value
    category_column: str  # gold categorical column name
    amount_column: str  # gold total-dollars column name
    per_pupil_column: str  # gold per-FTE column name
    category_map: dict[str, str] = field(repr=False)

    @property
    def filtered_reason(self) -> str:
        """Manifest reason for the dropped sibling-bucket rows."""
        other = "expenditure" if self.name == "revenues" else "revenue"
        return (
            f"{other} measure family rows "
            f"(split into sibling topic {self.sibling_topic})"
        )

    @property
    def standard_columns(self) -> list[str]:
        """Gold fact column order; detail_level dropped at export."""
        return [
            "year",
            "district_code",
            "school_code",
            self.category_column,
            self.amount_column,
            self.per_pupil_column,
            "detail_level",
        ]

    @property
    def target_types(self) -> dict[str, pl.DataType]:
        return {
            "year": pl.Int32,
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            self.category_column: pl.Utf8,
            self.amount_column: pl.Float64,
            self.per_pupil_column: pl.Float64,
            "detail_level": pl.Utf8,
        }

    @property
    def metric_columns(self) -> list[str]:
        return [self.amount_column, self.per_pupil_column]

    @property
    def natural_keys(self) -> list[str]:
        return [
            "year",
            "district_code",
            "school_code",
            self.category_column,
            "detail_level",
        ]


BUCKETS: dict[str, BucketSpec] = {
    "revenues": BucketSpec(
        name="revenues",
        topic="k12_revenues",
        sibling_topic="k12_expenditures",
        bronze_value="K-12 Revenues",
        category_column="revenue_source",
        amount_column="revenue_amount",
        per_pupil_column="revenue_per_pupil",
        category_map=REVENUE_SOURCE_MAP,
    ),
    "expenditures": BucketSpec(
        name="expenditures",
        topic="k12_expenditures",
        sibling_topic="k12_revenues",
        bronze_value="K-12 Expenditures",
        category_column="expenditure_function",
        amount_column="expenditure_amount",
        per_pupil_column="expenditure_per_pupil",
        category_map=EXPENDITURE_FUNCTION_MAP,
    ),
}


# =============================================================================
# Shared helpers
# =============================================================================


def _require_columns(df: pl.DataFrame, required: list[str], label: str) -> None:
    """Raise if any expected bronze column is absent (rename-coverage guard).

    An unmatched source column silently becomes NULL in gold — the most
    common data-loss bug — so a missing column is a hard stop, not a warning.
    """
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"{label}: expected bronze column(s) missing: {missing}. "
            f"Present: {df.columns}"
        )


def _to_float_expr(col: str) -> pl.Expr:
    """Cast an all-string bronze monetary column to Float64.

    strict=False is defensive only: bronze publishes no suppression markers
    in either monetary column (verified: zero cast-induced NULLs in all 15
    files), but a future marker would become NULL instead of crashing.
    Negative values are legitimate budget adjustments — never clamped.
    """
    return pl.col(col).str.strip_chars().cast(pl.Float64, strict=False)


def _format_id_expr(col: str, width: int) -> pl.Expr:
    """Map the ALL sentinel to NULL, then zero-pad a bronze ID column.

    Sentinel-first ordering guarantees the literal string `ALL` can never be
    emitted as a code (zfill would otherwise mint a bogus `0ALL`). zfill
    pads 3-digit district / 4-digit school codes (incl. the 2012 file's
    3-digit school codes) and leaves 7-char commission/state-charter
    compound codes unchanged — never truncate.
    """
    cleaned = pl.col(col).str.strip_chars()
    return (
        pl.when(cleaned == GEOGRAPHY_SENTINEL)
        .then(None)
        .otherwise(cleaned.str.zfill(width))
    )


def _recode_category(
    df: pl.DataFrame,
    source_col: str,
    spec: BucketSpec,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Recode the bronze Description label to the bucket's gold categorical.

    Shared across eras — only the bronze column name differs. The frame is
    already filtered to the bucket's rows, so only the bucket's own label
    subset should appear; a sibling-bucket or new label maps to NULL and
    trips the manifest's unmapped guard at write() time.
    """
    df = df.with_columns(
        pl.col(source_col)
        .str.strip_chars()
        .replace_strict(spec.category_map, default=None)
        .alias(spec.category_column)
    )
    manifest.record_categorical(
        column=spec.category_column,
        map_dict=spec.category_map,
        bronze_series=df[source_col],
        gold_series=df[spec.category_column],
    )
    return df


def _filter_to_bucket(
    df: pl.DataFrame,
    era: str,
    year: int,
    spec: BucketSpec,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Keep only this bucket's rows; record the sibling-family drop.

    The bucket column carries exactly two values in every year (verified);
    an unknown value is a hard stop, never a silent drop — it would mean a
    new measure family appeared in bronze.
    """
    bucket_col = "REVENUES/EXPENDITURES" if era == "era_1" else "Revenues/Expenditures"
    stripped = pl.col(bucket_col).str.strip_chars()
    observed = set(df.select(stripped).to_series().drop_nulls().unique().to_list())
    unexpected = observed - KNOWN_BUCKET_VALUES
    if unexpected:
        raise ValueError(
            f"{spec.topic} {year}: unexpected {bucket_col} value(s) "
            f"{sorted(unexpected)} — a new measure family appeared in bronze; "
            "analyze before serving."
        )

    kept = df.filter(stripped == spec.bronze_value)
    n_dropped = df.height - kept.height
    manifest.record_filtered(year, n_dropped, spec.filtered_reason)
    return kept


# =============================================================================
# Era transforms (operate on bucket-filtered frames)
# =============================================================================


def _transform_era_2_4(
    df: pl.DataFrame, year: int, spec: BucketSpec, manifest: TransformManifest
) -> pl.DataFrame:
    """Transform the shared 9-column schema (2011, 2015-2022; Era 3 delegates).

    Detail level is derived from the ALL sentinels (no explicit column in
    these eras): both IDs ALL -> state, school ALL only -> district, else
    school.
    """
    _require_columns(df, ERA_SIGNATURES["era_2_4"], f"{spec.topic} era_2_4 {year}")

    # Detail level from the sentinel pattern, then IDs (sentinel -> NULL,
    # zero-padded), then metric casts — all era-independent from here on.
    df = df.with_columns(
        pl.when(
            (pl.col("DISTRICT_CODE").str.strip_chars() == GEOGRAPHY_SENTINEL)
            & (pl.col("SCHOOL_CODE").str.strip_chars() == GEOGRAPHY_SENTINEL)
        )
        .then(pl.lit("state"))
        .when(pl.col("SCHOOL_CODE").str.strip_chars() == GEOGRAPHY_SENTINEL)
        .then(pl.lit("district"))
        .otherwise(pl.lit("school"))
        .alias("detail_level"),
    )
    df = df.with_columns(
        pl.lit(year).cast(pl.Int32).alias("year"),
        _format_id_expr("DISTRICT_CODE", 3).alias("district_code"),
        _format_id_expr("SCHOOL_CODE", 4).alias("school_code"),
        _to_float_expr("REV_EXP_VALUE").alias(spec.amount_column),
        _to_float_expr("Dollars per FTE").alias(spec.per_pupil_column),
    )
    df = _recode_category(df, "Description", spec, manifest)

    # Drops DISTRICT_NAME / SCHOOL_NAME (dimension attributes, not facts)
    # and the already-consumed Revenues/Expenditures bucket column.
    return df.select(spec.standard_columns)


def _transform_era_3(
    df: pl.DataFrame, year: int, spec: BucketSpec, manifest: TransformManifest
) -> pl.DataFrame:
    """Transform Era 3 (2012-2014): the 9-column schema plus FTE_COUNT.

    FTE_COUNT is verified, then dropped (3 of 15 years only; the per-FTE
    column exists in every era — see module docstring): `Dollars per FTE`
    must equal `REV_EXP_VALUE / FTE_COUNT` within half a cent wherever FTE
    is non-null and non-zero, so dropping the denominator loses no
    information the per-FTE column doesn't already carry. A violation is a
    hard stop — it would mean the two columns diverged in a republication.
    """
    _require_columns(df, ERA_SIGNATURES["era_3"], f"{spec.topic} era_3 {year}")

    checked = df.select(
        _to_float_expr("REV_EXP_VALUE").alias("value"),
        _to_float_expr("Dollars per FTE").alias("per_fte"),
        _to_float_expr("FTE_COUNT").alias("fte"),
    ).filter(pl.col("fte").is_not_null() & (pl.col("fte") != 0))
    residual = (checked["per_fte"] - checked["value"] / checked["fte"]).abs().max()
    if residual is not None and residual > FTE_RECONCILIATION_TOLERANCE:
        raise ValueError(
            f"{spec.topic} era_3 {year}: Dollars per FTE diverges from "
            f"REV_EXP_VALUE / FTE_COUNT by up to {residual} (> "
            f"{FTE_RECONCILIATION_TOLERANCE}) — FTE_COUNT can no longer be "
            "dropped as redundant; re-analyze."
        )
    logger.info(
        "%s year %d: Era 3 per-FTE reconciliation OK on %d rows "
        "(max residual %s); dropping FTE_COUNT",
        spec.topic,
        year,
        checked.height,
        residual,
    )
    return _transform_era_2_4(df.drop("FTE_COUNT"), year, spec, manifest)


def _transform_era_1(
    df: pl.DataFrame, year: int, spec: BucketSpec, manifest: TransformManifest
) -> pl.DataFrame:
    """Transform Era 1 (2023-2025): renamed columns + explicit detail level.

    DOE OTHER rows (2023-2024 files; the 2025 file has none) are split by
    INSTN_NUMBER before the detail-level map is applied (see module
    docstring): real institution numbers -> school
    (Era 2-4 comparability; in practice expenditure rows only),
    INSTN_NUMBER='ALL' -> district (the 16 RESA-style rollups, present in
    both buckets). Both routings are recorded as manifest reclassification
    events on the topic that owns the rows. The frame is already filtered
    to this bucket, so the recorded counts are bucket-scoped.
    """
    _require_columns(df, ERA_SIGNATURES["era_1"], f"{spec.topic} era_1 {year}")

    is_doe_other = pl.col("DETAIL_LVL_DESC").str.strip_chars() == "DOE OTHER"
    is_instn_all = pl.col("INSTN_NUMBER").str.strip_chars() == GEOGRAPHY_SENTINEL

    # Manifest artifacts for the two DOE OTHER routing groups: these rows
    # cross detail levels relative to their bronze label, so the repair
    # must be verifiable from the manifest, not just from log lines. Only
    # non-empty groups are recorded (the revenues bucket has no DOE OTHER
    # rows with a real institution number in any known year).
    n_rollup = df.filter(is_doe_other & is_instn_all).height
    n_school = df.filter(is_doe_other & ~is_instn_all).height
    if n_school:
        manifest.record_reclassified(
            year,
            n_school,
            "DOE OTHER rows with a real INSTN_NUMBER routed to detail_level="
            "'school' (same entities appeared under school in Era 2-4 via "
            "the ALL-marker heuristic)",
        )
    if n_rollup:
        manifest.record_reclassified(
            year,
            n_rollup,
            "DOE OTHER rows with INSTN_NUMBER='ALL' routed to detail_level="
            "'district' (RESA-style rollups, district codes 850-888; Era "
            "2-4 carried the same codes as district rows)",
        )
    logger.info(
        "%s year %d: DOE OTHER split — %d rows -> school, %d rows -> district",
        spec.topic,
        year,
        n_school,
        n_rollup,
    )

    # Detail level: the explicit DETAIL_LVL_DESC is authoritative; only the
    # DOE OTHER + INSTN_NUMBER='ALL' branch overrides the base map.
    df = df.with_columns(
        pl.when(is_doe_other & is_instn_all)
        .then(pl.lit("district"))
        .otherwise(
            pl.col("DETAIL_LVL_DESC")
            .str.strip_chars()
            .replace_strict(DETAIL_LEVEL_MAP, default=None)
        )
        .alias("detail_level"),
    )
    # Attest the conditional split in the manifest: the rollup branch is
    # keyed under a synthetic bronze label so both DOE OTHER outcomes are
    # separately reviewable.
    bronze_detail = df.select(
        pl.when(is_doe_other & is_instn_all)
        .then(pl.lit("DOE OTHER (INSTN_NUMBER=ALL)"))
        .otherwise(pl.col("DETAIL_LVL_DESC").str.strip_chars())
        .alias("DETAIL_LVL_DESC")
    )["DETAIL_LVL_DESC"]
    manifest.record_categorical(
        column="detail_level",
        map_dict={**DETAIL_LEVEL_MAP, "DOE OTHER (INSTN_NUMBER=ALL)": "district"},
        bronze_series=bronze_detail,
        gold_series=df["detail_level"],
    )

    df = df.with_columns(
        pl.lit(year).cast(pl.Int32).alias("year"),
        _format_id_expr("SCHOOL_DSTRCT_CD", 3).alias("district_code"),
        _format_id_expr("INSTN_NUMBER", 4).alias("school_code"),
        _to_float_expr("REV_EXP_VALUE").alias(spec.amount_column),
        _to_float_expr("DOLLARS_PER_FTE").alias(spec.per_pupil_column),
    )
    df = _recode_category(df, "DESCRIPTION", spec, manifest)

    # Drops #RPT_NAME (constant), SCHOOL_DSTRCT_NM / INSTN_NAME (dimension
    # attributes), GRADES_SERVED_DESC (school metadata, not a fact), and
    # the already-consumed REVENUES/EXPENDITURES bucket column.
    return df.select(spec.standard_columns)


# =============================================================================
# File dispatcher + bucket frame builder
# =============================================================================


def _transform_file(
    path: Path, spec: BucketSpec, manifest: TransformManifest
) -> pl.DataFrame | None:
    """Read one bronze CSV, cross-check its year, filter to the bucket, and
    transform it to the bucket's gold shape.

    Year resolution: every file carries exactly one SCHOOL_YEAR /
    LONG_SCHOOL_YEAR value whose ending year must agree with the filename
    year (cross-verified for all 15 files in the bronze doc) — a misnamed
    file cannot silently mislabel a whole year. Read-loss / file / bronze
    counts are recorded for the FULL file (before the bucket filter); the
    sibling bucket's rows are then accounted as a filtered event.
    """
    # All-string read: zero-padded codes and the ALL sentinels are never
    # schema-inference casualties; metrics are cast explicitly later.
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

    year_col = "LONG_SCHOOL_YEAR" if era == "era_1" else "SCHOOL_YEAR"
    school_years = df[year_col].drop_nulls().unique().to_list()
    if len(school_years) != 1:
        raise ValueError(f"{path.name}: expected one {year_col}, got {school_years}")
    year = parse_school_year(school_years[0])
    if year != filename_year:
        raise ValueError(
            f"{path.name}: {year_col} ending year {year} disagrees with "
            f"filename year {filename_year}"
        )

    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)
    if df.height == 0:
        logger.warning("Year %d: bronze file is empty, skipping %s", year, path.name)
        return None
    logger.info(
        "Processing %s as %s (year %d, %d rows)", path.name, era, year, df.height
    )

    if era == "era_1":
        # Hard-stop if the constant report-name column carries unexpected
        # values: anything else means another GOSA report's rows are mixed
        # into bronze.
        rpt_names = df["#RPT_NAME"].drop_nulls().unique().to_list()
        if rpt_names != ["Revenue_and_Expenditures"]:
            raise ValueError(f"era_1 {year}: unexpected #RPT_NAME values {rpt_names}")

    df = _filter_to_bucket(df, era, year, spec, manifest)

    if era == "era_1":
        return _transform_era_1(df, year, spec, manifest)
    if era == "era_3":
        return _transform_era_3(df, year, spec, manifest)
    return _transform_era_2_4(df, year, spec, manifest)


def build_bucket_frame(manifest: TransformManifest, bucket: str) -> pl.DataFrame:
    """Read all 15 bronze CSVs and return one bucket's finished gold frame.

    Runs everything the two derived topics must share: per-file read with
    read-loss accounting, era detection, year cross-checks, the bucket
    filter (with filtered-row accounting), era transforms, harmonize +
    concat, the collision guard, defensive dedup, and geography nulling.
    The caller owns validation, export, and the contract.
    """
    spec = BUCKETS[bucket]

    frames: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR, extensions=[".csv"]):
        result = _transform_file(path, spec, manifest)
        if result is not None and result.height > 0:
            frames.append(result)
    if not frames:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    frames = harmonize_columns(frames, spec.standard_columns, spec.target_types)
    combined = pl.concat(frames)
    logger.info(
        "%s: combined %d rows across %d files", spec.topic, combined.height, len(frames)
    )

    # Collision guard BEFORE dedup: duplicate keys with divergent metrics
    # mean an era-routing or DOE-OTHER-split bug and must raise, not be
    # silently deduped away.
    assert_no_natural_key_collisions(
        combined,
        natural_keys=spec.natural_keys,
        metric_cols=spec.metric_columns,
        label=spec.topic,
    )
    # Tie-break: each file is one school year, years never overlap, and the
    # per-file detail-level grain is unique in all 15 files (verified: zero
    # duplicate key groups) — so dedup is a safety net only. Prefer the row
    # with the larger reported dollar value over a null/zero placeholder.
    pre_dedup = dict(combined.group_by("year").len().iter_rows())
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code", spec.category_column],
        district_keys=["year", "district_code", spec.category_column],
        state_keys=["year", spec.category_column],
        sort_col=spec.amount_column,
    )
    post_dedup = dict(combined.group_by("year").len().iter_rows())
    for year in sorted(pre_dedup):
        removed = pre_dedup[year] - post_dedup.get(year, 0)
        if removed > 0:
            manifest.record_filtered(year, removed, "duplicate_rows_deduped")

    # Geography nulling (shared domain rules — idempotent here because the
    # ALL->NULL sentinel mapping already nulled aggregate IDs, but keeps
    # the transform and validator on one rule source). No §4b masks: signed
    # dollars have no bounded scale, negatives are real adjustments (see
    # module docstring).
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
