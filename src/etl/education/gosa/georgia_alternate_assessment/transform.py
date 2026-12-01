"""Transform bronze georgia_alternate_assessment files into gold fact tables.

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — Georgia Alternate
Assessment (GAA) achievement-level results for Georgia public school students
with significant cognitive disabilities. Gold covers the 2011-2025 achievement
regime only (2008-2010 are GOSA archive gaps; 2020-2021 are COVID testing
suspensions). The 2004-2007 bronze files carry a different measure family — a
participation-only summary (enrollment in AYP-applicable grades + count taking
the GAA, no demographics, no subject, no achievement levels) — and are
excluded per the education §2a restructure (2026-07): every pre-2011 file is
read, counted, and dropped with a manifest `pre_2011_participation_era`
record, and the participation-era column `num_enrolled_ayp_grades` no longer
exists in gold.

Era routing (column-signature detection, most-specific first; pre-2011 files
are skipped by filename year before detection):

    * Era 3 (2011-2018): 16-col tidy achievement fact per (entity x
      subgroup x subject). 3-tier scoring (LIMITED/PARTIAL/ADEQUATE); the
      `THUROUGH_*` columns (source typo) are reserved-but-never-populated
      (verified: only 0/null in all 8 files) and are dropped — the gold
      `*_distinguished_learner` metrics are NULL for this era, never 0.
      Suppression = null cells.
    * Era 4 (2019): generic `Level1`-`Level4` names; first 4-tier year, all
      levels populated. `INSTN_NUMBER` is NOT zero-padded in this one file
      (`"100"` not `"0100"`) — zfill(4) at gold time fixes it.
    * Era 5 (2022-2023): typo corrected to `THOROUGH_*`; 4-tier; `"TFS"`
      string suppression (mapped to NULL by the shared reader).
    * Era 6 (2024-2025): adds `#ASSMT_CD` = "GAA" and `ACDMC_LVL` = "ALL
      GRADES" constants (verified constant, dropped) and renames levels to
      the Milestones names (`BEGIN`/`DEVELOPING`/`PROFICIENT`/`DISTINGUISHED`,
      `*_PCT`). Suppressed rows are now EMITTED with `"TFS"` fills instead
      of omitted (row count jumps ~15K -> ~64K), `NUM_TESTED_CNT` is itself
      suppressed on ~84% of rows, while `BEGIN/DEVELOPING/PROFICIENT_PCT`
      are never suppressed — percentages remain usable signal on otherwise
      fully suppressed rows. `DISTINGUISHED_PCT` is "TFS" on exactly the
      "Active Duty" rows (430 in 2024, 422 in 2025; also all 11 / 12 in
      2022-2023) and no other row, so the distinguished share and both
      `_or_above` cumulatives are NULL for every `active_duty` row from
      2022. The other three Active Duty shares are published as "0" (and
      in 2022-2023 all four counts too): suppression placeholders, NULLed
      after geography nulling (see "Active Duty mask" below). The 2025
      file (2024-25, added 2026-10-24) has the identical 18 columns in the
      same order and reads through this handler unchanged.

Achievement-level unification (gold names per data-cleaning-standards §16):

    beginning     <- LIMITED (E3/E5) / Level1 (E4) / BEGIN (E6)
    developing    <- PARTIAL (E3/E5) / Level2 (E4) / DEVELOPING (E6)
    proficient    <- ADEQUATE (E3/E5) / Level3 (E4) / PROFICIENT (E6)
    distinguished <- Level4 (E4) / THOROUGH (E5) / DISTINGUISHED (E6);
                     NULL for Era 3 (tier did not exist).

Derived cumulative `_or_above` columns (era-aware):

    * 4-tier eras (2019+): developing_or_above = developing + proficient +
      distinguished; proficient_or_above = proficient + distinguished.
      NULL-propagates on any suppressed summand.
    * Era 3 (2011-2018, 3-tier): the distinguished tier is ABSENT, not a
      null summand — developing_or_above = developing + proficient and
      proficient_or_above = proficient, so Era 3 cumulatives are populated.
    * Publisher-rounded per-level pcts can sum slightly past 1.0 (bronze max
      100.1 on the 0-100 scale, verified per file); `_cap_or_above` snaps
      overshoot within +0.005 back to 1.0 so the `proportion` unit contract
      holds. Larger overshoot would pass through and fail validation.

Known source quirks preserved (extreme-but-conceivable, §4b):

    * The "Homeless" subgroup's four level percentages sum to ~50%% instead
      of ~100%% (denominator inconsistency at the source). 2022-2023 show it
      on a handful of district/state rows (50 in 2022, 77 in 2023); from
      2024 the quirk is SYSTEMATIC — all 1,135 Homeless rows in 2024 (4
      state, 300 district, 831 school) and all 1,178 in 2025 (4 state, 330
      district, 844 school) publish shares summing to 0.499-0.501. Every
      2022-2025 Homeless row that reports all four level counts (130 rows)
      has num_tested exactly twice their sum (largest shortfall: 2025
      state ELA, 844 tested vs 422 banded). Preserved as published; the
      partition-sums-to-one quality check is therefore scoped to 2011-2019
      and only an upper-bound check is asserted for 2022+.

No §4b range mask is needed: every bronze percentage is within 0-100 and
every count is non-negative (verified across all 17 files, including the
2025 refresh).

Active Duty mask (D-3, decided 2026-10-25). On every ``active_duty`` row
from 2022 (11 / 12 / 430 / 422 rows in 2022-2025) the source publishes 0
for the beginning, developing and proficient shares and withholds the
distinguished share; in 2022-2023 it also publishes all four level counts as
0 against 10-145 students tested. These are not results: Active Duty
students are a subset of Military Connected, and in 2025 statewide ELA 134
Active Duty students tested inside Military Connected's 149, of whom 45 were
Developing and 66 Proficient, so at least 96 Active Duty students scored
Developing or Proficient while the source shows 0%. After
``null_aggregate_geography`` every ``num_*_learner`` and ``pct_*_learner``
value (and both ``_or_above`` shares, already NULL) on those rows is NULLed
and recorded on the manifest; ``num_tested`` is kept.

Demographics: Era 3-6 `SUBGROUP_NAME` (22 labels in 2024-2025) normalize via the
shared DEMOGRAPHIC_ALIASES with zero unmapped values. This is a
split-convention topic (§5b): bronze publishes separate "Asian" and "Native
Hawaiian or Other Pacific Islander" rows, so bare "Asian" is genuinely
Asian-only. Every observed label maps to a distinct canonical key
("Active Duty" -> active_duty and "Military Connected" -> military_connected
are intentionally distinct, nested keys), so no demographic collisions can
occur and `aggregate_demographic_collisions` is not needed; the collision
guard protects against future alias changes.
"""

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME, SOURCE_TAGS, SOURCE_URL
from src.utils.demographics import DEMOGRAPHIC_ALIASES, normalize_demographic_column
from src.utils.metadata import write_data_dictionary
from src.utils.readers import (
    extract_year_from_filename,
    list_bronze_files,
    parse_school_year,
    read_bronze_file,
)
from src.utils.subjects import apply_subject_normalization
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

TOPIC = "georgia_alternate_assessment"
BRONZE_DIR = Path("data/bronze/education/gosa/georgia_alternate_assessment")
GOLD_DIR = Path("data/gold/education/georgia_alternate_assessment")

# Bronze sentinel marking aggregate rows in SCHOOL_DISTRCT_CD / INSTN_NUMBER.
# Always uppercase in source (verified: no mixed-case variants in any file).
BRONZE_ALL_SENTINEL = "ALL"

# The 2004-2007 bronze files hold the retired participation-era measure
# family (§2a restructure, 2026-07) — files with an earlier filename year are
# read for accounting, then dropped in full.
EARLIEST_GOLD_YEAR = 2011

# Bronze TEST_CMPNT_TYP_NM -> gold `subject` (§16 canonical snake_case).
# The four GAA content areas are stable across every tiered era.
SUBJECT_MAP: dict[str, str] = {
    "English Language Arts": "english_language_arts",
    "Mathematics": "mathematics",
    "Science": "science",
    "Social Studies": "social_studies",
}

# Era-detection signatures, most-specific first. Era 6 is Era-5-shaped plus
# new constants and Milestones level names; Era 4 is distinguished by the
# generic Level1/Level4 names; Era 3 by the THUROUGH typo. The pre-2011
# participation-era files (Eras 1-2) are skipped by filename year before
# detection, so they carry no signature.
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_6_2024_2025": [
        "#ASSMT_CD",
        "ACDMC_LVL",
        "LONG_SCHOOL_YEAR",
        "SCHOOL_DISTRCT_CD",
        "INSTN_NUMBER",
        "BEGIN_CNT",
        "DISTINGUISHED_CNT",
    ],
    "era_5_2022_2023": [
        "LONG_SCHOOL_YEAR",
        "SCHOOL_DISTRCT_CD",
        "INSTN_NUMBER",
        "TEST_CMPNT_TYP_NM",
        "LIMITED_CNT",
        "THOROUGH_CNT",
    ],
    "era_4_2019": [
        "LONG_SCHOOL_YEAR",
        "SCHOOL_DISTRCT_CD",
        "INSTN_NUMBER",
        "TEST_CMPNT_TYP_NM",
        "Level1_CNT",
        "Level4_CNT",
    ],
    "era_3_2011_2018": [
        "LONG_SCHOOL_YEAR",
        "SCHOOL_DISTRCT_CD",
        "INSTN_NUMBER",
        "TEST_CMPNT_TYP_NM",
        "LIMITED_CNT",
        "THUROUGH_CNT",
    ],
}

# Gold fact column order per §1: year, geography keys, demographic, topic
# categoricals, metrics. `detail_level` is carried for dedup / geography
# nulling / export splitting, then dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "demographic",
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

# Natural key for the collision guard. detail_level is included so the
# pre-nulled geography patterns (district rows already carry school_code
# NULL) cannot alias across levels.
NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "demographic",
    "subject",
]

# Bronze achievement-level column -> gold metric name, per era. Era 3 has no
# 4th tier (THUROUGH_* dropped; gold distinguished metrics stay NULL).
ERA3_COUNT_MAP: dict[str, str] = {
    "LIMITED_CNT": "num_beginning_learner",
    "PARTIAL_CNT": "num_developing_learner",
    "ADEQUATE_CNT": "num_proficient_learner",
}
ERA3_PCT_MAP: dict[str, str] = {
    "LIMITED_PERCENT": "pct_beginning_learner",
    "PARTIAL_PERCENT": "pct_developing_learner",
    "ADEQUATE_PERCENT": "pct_proficient_learner",
}
ERA4_COUNT_MAP: dict[str, str] = {
    "Level1_CNT": "num_beginning_learner",
    "Level2_CNT": "num_developing_learner",
    "Level3_CNT": "num_proficient_learner",
    "Level4_CNT": "num_distinguished_learner",
}
ERA4_PCT_MAP: dict[str, str] = {
    "Level1_PERCENT": "pct_beginning_learner",
    "Level2_PERCENT": "pct_developing_learner",
    "Level3_PERCENT": "pct_proficient_learner",
    "Level4_PERCENT": "pct_distinguished_learner",
}
ERA5_COUNT_MAP: dict[str, str] = {
    "LIMITED_CNT": "num_beginning_learner",
    "PARTIAL_CNT": "num_developing_learner",
    "ADEQUATE_CNT": "num_proficient_learner",
    "THOROUGH_CNT": "num_distinguished_learner",
}
ERA5_PCT_MAP: dict[str, str] = {
    "LIMITED_PERCENT": "pct_beginning_learner",
    "PARTIAL_PERCENT": "pct_developing_learner",
    "ADEQUATE_PERCENT": "pct_proficient_learner",
    "THOROUGH_PERCENT": "pct_distinguished_learner",
}
ERA6_COUNT_MAP: dict[str, str] = {
    "BEGIN_CNT": "num_beginning_learner",
    "DEVELOPING_CNT": "num_developing_learner",
    "PROFICIENT_CNT": "num_proficient_learner",
    "DISTINGUISHED_CNT": "num_distinguished_learner",
}
ERA6_PCT_MAP: dict[str, str] = {
    "BEGIN_PCT": "pct_beginning_learner",
    "DEVELOPING_PCT": "pct_developing_learner",
    "PROFICIENT_PCT": "pct_proficient_learner",
    "DISTINGUISHED_PCT": "pct_distinguished_learner",
}

# Era-3 bronze columns with the source typo `THUROUGH` — always 0/null
# (verified per file), dropped so gold never serves an all-zero phantom tier.
ERA3_THUROUGH_COLS: tuple[str, ...] = ("THUROUGH_CNT", "THUROUGH_PERCENT")

# Publisher-rounding tolerance for the derived `_or_above` cumulatives.
# Bronze per-level pcts are rounded to one decimal on the 0-100 scale, so
# their sum can overshoot 100 by up to 0.1 (verified max 100.1 across all
# files). A proportion cannot exceed 1.0 — overshoot within this tolerance
# is snapped back to 1.0; anything larger passes through for the validator
# to flag (none exists in current bronze).
_OR_ABOVE_ROUNDING_TOLERANCE = 0.005

# Active Duty placeholder mask (D-3; module docstring). From this year on the
# source's active_duty level counts and shares are placeholders.
ACTIVE_DUTY = "active_duty"
ACTIVE_DUTY_PLACEHOLDER_FROM = 2022
ACTIVE_DUTY_MASKED_COLUMNS: list[str] = [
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


# =============================================================================
# Helpers
# =============================================================================


def _cap_or_above(expr: pl.Expr) -> pl.Expr:
    """Snap publisher-rounding overshoot just above 1.0 back to 1.0."""
    return (
        pl.when((expr > 1.0) & (expr <= 1.0 + _OR_ABOVE_ROUNDING_TOLERANCE))
        .then(1.0)
        .otherwise(expr)
    )


def _null_if_all(col: pl.Expr) -> pl.Expr:
    """Return NULL where the value equals the bronze `ALL` sentinel."""
    return pl.when(col == BRONZE_ALL_SENTINEL).then(None).otherwise(col)


def _format_district_code(col: pl.Expr) -> pl.Expr:
    """zfill(3) district codes; 7-digit state-charter codes pass unchanged."""
    return col.cast(pl.Utf8).str.zfill(3)


def _format_school_code(col: pl.Expr) -> pl.Expr:
    """zfill(4) school codes — fixes Era 4 (2019) unpadded INSTN_NUMBER."""
    return col.cast(pl.Utf8).str.zfill(4)


def _mask_active_duty_placeholders(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL the placeholder level counts and shares on active_duty rows (D-3).

    From 2022 every active_duty level value is a source placeholder (0, or
    withheld), not a result; num_tested is real and kept. Each column's
    non-NULL values are counted per year before masking, for the manifest.
    """
    target = (pl.col("demographic") == ACTIVE_DUTY) & (
        pl.col("year") >= ACTIVE_DUTY_PLACEHOLDER_FROM
    )
    counts = (
        df.filter(target)
        .group_by("year")
        .agg([pl.col(c).is_not_null().sum() for c in ACTIVE_DUTY_MASKED_COLUMNS])
        .sort("year")
    )
    for row in counts.iter_rows(named=True):
        for col in ACTIVE_DUTY_MASKED_COLUMNS:
            manifest.record_masked(
                column=col,
                count=int(row[col]),
                reason=(
                    "active_duty placeholder from 2022: the source publishes 0 "
                    "for the level shares (and, 2022-2023, the level counts) "
                    "and withholds the distinguished share; military_connected, "
                    "a superset, shows most of these students at Developing or "
                    "Proficient"
                ),
                years=[int(row["year"])],
            )
    return df.with_columns(
        [
            pl.when(target).then(None).otherwise(pl.col(c)).alias(c)
            for c in ACTIVE_DUTY_MASKED_COLUMNS
        ]
    )


def _assert_school_year_matches(df: pl.DataFrame, year: int, era: str) -> None:
    """Fail loudly if LONG_SCHOOL_YEAR's ending year != the filename year.

    Era 3-6 files carry exactly one LONG_SCHOOL_YEAR value ("YYYY-YY"); a
    mismatch would mean bronze drift, which must halt rather than mislabel
    a whole year of data.
    """
    observed = df["LONG_SCHOOL_YEAR"].drop_nulls().unique().to_list()
    if len(observed) != 1 or parse_school_year(observed[0]) != year:
        raise ValueError(
            f"{era} year {year}: LONG_SCHOOL_YEAR {observed!r} does not match "
            f"the filename year — bronze drift, re-check the source file."
        )


# =============================================================================
# Eras 3-6 (2011-2025): tidy achievement-level fact
# =============================================================================


def _transform_era36(
    df: pl.DataFrame,
    year: int,
    era: str,
    count_map: dict[str, str],
    pct_map: dict[str, str],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Shared transform for the four tiered eras (3-6).

    The eras share one structural shape — a tidy row per (entity x subgroup
    x subject) with level counts and percentages — and differ only in the
    achievement-level column names (count_map / pct_map) and in whether the
    distinguished tier exists (absent from Era 3's map).
    """
    required = (
        {
            "LONG_SCHOOL_YEAR",
            "SCHOOL_DISTRCT_CD",
            "INSTN_NUMBER",
            "SUBGROUP_NAME",
            "TEST_CMPNT_TYP_NM",
            "NUM_TESTED_CNT",
        }
        | set(count_map)
        | set(pct_map)
    )
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"{era} year {year}: bronze is missing expected columns "
            f"{sorted(missing)}; available: {sorted(df.columns)}"
        )

    _assert_school_year_matches(df, year, era)

    # Detail level from the ALL sentinels: both ALL -> state; school-side
    # ALL only -> district; both real codes -> school.
    df = df.with_columns(
        pl.when(
            (pl.col("SCHOOL_DISTRCT_CD") == BRONZE_ALL_SENTINEL)
            & (pl.col("INSTN_NUMBER") == BRONZE_ALL_SENTINEL)
        )
        .then(pl.lit("state"))
        .when(pl.col("INSTN_NUMBER") == BRONZE_ALL_SENTINEL)
        .then(pl.lit("district"))
        .otherwise(pl.lit("school"))
        .cast(pl.Utf8)
        .alias("detail_level"),
    )

    # ALL -> NULL before zfill; zfill(4) also repairs Era 4's unpadded codes.
    df = df.with_columns(
        _format_district_code(_null_if_all(pl.col("SCHOOL_DISTRCT_CD"))).alias(
            "district_code"
        ),
        _format_school_code(_null_if_all(pl.col("INSTN_NUMBER"))).alias("school_code"),
        pl.lit(year).cast(pl.Int32).alias("year"),
    )

    # Subject: topic-local map, then the shared §10a normalizer (a no-op for
    # these four canonical values; guards against future vocabulary drift).
    bronze_subject = df["TEST_CMPNT_TYP_NM"]
    df = df.with_columns(
        apply_subject_normalization(
            pl.col("TEST_CMPNT_TYP_NM").replace_strict(SUBJECT_MAP, default="99999999")
        ).alias("subject")
    )
    manifest.record_categorical(
        column="subject",
        map_dict=SUBJECT_MAP,
        bronze_series=bronze_subject,
        gold_series=df["subject"],
    )

    # Demographic: the shared canonical path. Record the EFFECTIVE alias
    # slice (§4.3a) — the aliases actually hit, not all ~200 — preserving
    # the manifest's unmapped guard.
    bronze_demo = df["SUBGROUP_NAME"]
    df = df.with_columns(
        normalize_demographic_column("SUBGROUP_NAME").alias("demographic")
    )
    effective_aliases = {
        label: DEMOGRAPHIC_ALIASES[label.strip().upper()]
        for label in bronze_demo.drop_nulls().unique().to_list()
        if label.strip().upper() in DEMOGRAPHIC_ALIASES
    }
    manifest.record_categorical(
        column="demographic",
        map_dict=effective_aliases,
        bronze_series=bronze_demo,
        gold_series=df["demographic"],
    )

    # Metric casts. Bronze is all-Utf8 (infer_schema_length=0) with "TFS"
    # already nulled by the shared reader; strict=False nulls any residue.
    # Percentages are 0-100 in bronze -> divide by 100 (§4).
    cast_exprs: list[pl.Expr] = [
        pl.col("NUM_TESTED_CNT").cast(pl.Int64, strict=False).alias("num_tested"),
    ]
    for bronze_name, gold_name in count_map.items():
        cast_exprs.append(
            pl.col(bronze_name).cast(pl.Int64, strict=False).alias(gold_name)
        )
    for bronze_name, gold_name in pct_map.items():
        cast_exprs.append(
            (pl.col(bronze_name).cast(pl.Float64, strict=False) / 100.0).alias(
                gold_name
            )
        )
    df = df.with_columns(cast_exprs)

    # Era 3 has no distinguished tier — emit typed NULLs (never 0) so the
    # 3-tier years cannot be mistaken for "zero distinguished learners".
    has_distinguished = "pct_distinguished_learner" in pct_map.values()
    if not has_distinguished:
        df = df.with_columns(
            pl.lit(None).cast(pl.Int64).alias("num_distinguished_learner"),
            pl.lit(None).cast(pl.Float64).alias("pct_distinguished_learner"),
        )

    # Derived cumulative `_or_above` shares. NULL-propagation on suppressed
    # summands is the standard; Era 3's absent distinguished tier is OMITTED
    # from the sums (not a null summand) so 3-tier cumulatives stay
    # computable. `_cap_or_above` snaps rounding overshoot back to 1.0.
    if has_distinguished:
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
    else:
        df = df.with_columns(
            _cap_or_above(
                pl.col("pct_developing_learner") + pl.col("pct_proficient_learner")
            ).alias("pct_developing_learner_or_above"),
            _cap_or_above(pl.col("pct_proficient_learner")).alias(
                "pct_proficient_learner_or_above"
            ),
        )

    return df.select(STANDARD_COLUMNS)


# =============================================================================
# File dispatcher
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame | None:
    """Read one bronze file, detect its era, and route to the era handler."""
    # infer_schema_length=0 forces all-Utf8 so zero-padded codes keep their
    # leading zeros and every metric is cast explicitly downstream (§4.3b).
    # (Ignored for the three Excel files, which already read as strings.)
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)

    year = extract_year_from_filename(path.name)
    if year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])

    # The 2004-2007 participation-era files hold a retired measure family
    # (§2a restructure) — account for every row, then drop the file whole.
    if year < EARLIEST_GOLD_YEAR:
        manifest.record_file(
            path, year, "pre_2011_participation_era", df.height, df.columns
        )
        manifest.record_bronze(year, df.height)
        manifest.record_filtered(year, df.height, "pre_2011_participation_era")
        logger.info(
            f"Skipping {path.name} (year={year}, rows={df.height:,}): "
            f"pre-{EARLIEST_GOLD_YEAR} participation-era file excluded from gold"
        )
        return None

    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        raise ValueError(
            f"{path.name}: no era signature matched columns {df.columns[:15]}..."
        )

    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)

    if df.height == 0:
        logger.warning(f"Year {year}: bronze file is empty, skipping: {path.name}")
        return None

    logger.info(f"Processing {path.name} (year={year}, era={era}, rows={df.height:,})")

    if era == "era_3_2011_2018":
        # Drop the reserved-but-empty THUROUGH columns (source typo; only
        # 0/null) so gold never carries an all-zero phantom 4th tier.
        df = df.drop([c for c in ERA3_THUROUGH_COLS if c in df.columns])
        return _transform_era36(df, year, era, ERA3_COUNT_MAP, ERA3_PCT_MAP, manifest)
    if era == "era_4_2019":
        return _transform_era36(df, year, era, ERA4_COUNT_MAP, ERA4_PCT_MAP, manifest)
    if era == "era_5_2022_2023":
        return _transform_era36(df, year, era, ERA5_COUNT_MAP, ERA5_PCT_MAP, manifest)
    if era == "era_6_2024_2025":
        # Verify then drop the two Era 6 constants — topic identity and
        # an all-grades marker carry no row-level signal.
        for col, expected in (("#ASSMT_CD", "GAA"), ("ACDMC_LVL", "ALL GRADES")):
            vals = df[col].drop_nulls().unique().to_list()
            if vals != [expected]:
                raise ValueError(f"{era} year {year}: unexpected {col} values {vals}")
        df = df.drop(["#ASSMT_CD", "ACDMC_LVL"])
        return _transform_era36(df, year, era, ERA6_COUNT_MAP, ERA6_PCT_MAP, manifest)
    raise ValueError(f"Unhandled era: {era}")


# =============================================================================
# Pipeline orchestration
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for the GAA topic."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform each bronze file (read-loss accounted per file).
    all_dfs: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR, extensions=[".csv", ".xls"]):
        result = transform_file(path, manifest)
        if result is not None and result.height > 0:
            all_dfs.append(result)
    if not all_dfs:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    # 2. Harmonize columns/dtypes across eras and concatenate.
    all_dfs = harmonize_columns(all_dfs, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(all_dfs, how="vertical")
    logger.info(f"Combined all years: {combined.height:,} rows")

    # 3. Collision guard BEFORE dedup: duplicate keys with divergent metrics
    # mean an alias/aggregation bug and must raise, never be silently
    # deduped. aggregate_demographic_collisions is not needed — every
    # observed bronze label maps to a distinct canonical key (verified;
    # "Active Duty" -> active_duty and "Military Connected" ->
    # military_connected are intentionally distinct nested keys).
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: one bronze file per year and in-file natural keys are unique
    # (verified for every Era 3-6 file) — dedup is a pure safety net.
    # sort_col="num_tested" prefers a reported, larger-count row over a
    # suppressed placeholder should a future republish ever introduce a
    # duplicate.
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code", "demographic", "subject"],
        district_keys=["year", "district_code", "demographic", "subject"],
        state_keys=["year", "demographic", "subject"],
        sort_col="num_tested",
    )

    # 4. Geography nulling via the shared rule source (transform and
    # validator can't disagree). The era handlers already null the ALL
    # sentinels, so this is a formal no-op enforcement pass.
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # No §4b range mask is needed (every bronze pct is 0-100, every count
    # >= 0); the one mask is the active_duty placeholder values (D-3).
    combined = _mask_active_duty_placeholders(combined, manifest)

    # Pre-export sanity. Expected NULL-rate spikes (warnings, documented):
    # distinguished metrics are 100%% NULL for 2011-2018 (3-tier era);
    # num_tested is ~84%% NULL in 2024-2025 (suppression policy change).
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        combined,
        required_non_null=["year", "detail_level", "demographic", "subject"],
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
        f"Gold rows: {summary['total_gold']:,}; "
        f"Years: {summary['years_processed']}"
    )

    # 7. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _emit_contract_and_readme(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract and gold README via ``write_data_dictionary``.

    The column declaration order MUST match STANDARD_COLUMNS minus
    ``detail_level`` — the contract's properties (and the validator's
    schema check) follow it.
    """
    write_data_dictionary(
        version="2.0.0",
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Georgia Alternate Assessment (GAA) achievement-level results "
            "for Georgia public school students with significant cognitive "
            "disabilities, published by the Governor's Office of Education "
            "and Workforce Strategy (GOEWS, formerly GOSA). The GAA is a "
            "separate assessment from "
            "Georgia Milestones, taken by students whose IEP team determines "
            "they cannot access the general assessment. A tidy "
            "achievement-level fact per (entity x demographic subgroup x "
            "subject) with counts and percentages at up to four achievement "
            "levels plus two derived cumulative shares. 2011-2018 is the "
            "portfolio-based 3-tier GAA 1.0 (no distinguished tier — those "
            "metrics are NULL, not 0); the Milestones-aligned 4-tier GAA "
            "2.0 begins in 2019. Coverage: 2011-2019, 2022-2025 (2020-2021 "
            "COVID testing suspensions). The source also publishes a "
            "2004-2007 participation-only summary; that different measure "
            "family (participation, not achievement) is intentionally "
            "excluded from this table."
        ),
        title="Georgia Alternate Assessment (GAA)",
        summary=(
            "Achievement results on the alternate assessment for Georgia "
            "students with significant cognitive disabilities, by subject and "
            "subgroup, 2011-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending calendar year of the school year (e.g., 2024 = "
                    "2023-24). Derived from the filename and cross-checked "
                    "against the source's LONG_SCHOOL_YEAR. 2020-2021 are "
                    "absent from the source (COVID testing suspensions)."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "601",
                "description": (
                    "GOSA district code (FK to districts dimension): "
                    "3-digit zero-padded standard code or 7-digit "
                    "state-charter code. NULL on state-level aggregate rows."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0103",
                "description": (
                    "4-digit zero-padded GOSA school code (FK to schools "
                    "dimension as the composite (district_code, school_code) "
                    "key). NULL on district- and state-level aggregate rows. "
                    "The 2019 source file ships codes unpadded; zfill(4) "
                    "restores the dimension's 4-char format."
                ),
            },
            {
                "name": "demographic",
                "type": "string",
                "nullable": False,
                "example": "all",
                "description": (
                    "Canonical demographic subgroup (FK to the global "
                    "demographics dimension) — the full subgroup set (race, "
                    "gender, economic status, special populations), plus "
                    "'all' for the overall figure. This topic uses the SPLIT "
                    "race convention — separate `asian` and "
                    "`pacific_islander` rows, never the combined rollup. "
                    "NON-ADDITIVE MILITARY KEYS: `active_duty` (dependents "
                    "of currently-serving members) is a SUBSET of "
                    "`military_connected` (any DoD-connected family); both "
                    "appear from 2022 on — do not sum them across the "
                    "demographic axis. HOMELESS DENOMINATOR ANOMALY: for "
                    "demographic = 'homeless' (2022-2025; 50, 77, all 1,135 "
                    "and all 1,178 rows by year) the source publishes a num_tested "
                    "that is ~2x the sum of its own level counts, so every "
                    "pct_* share on those rows is about half the share among "
                    "banded students — compare homeless rows using the "
                    "counts, not the shares. ACTIVE DUTY: on every "
                    "demographic = 'active_duty' row from 2022 on the source "
                    "publishes 0 for the beginning, developing and "
                    "proficient shares and withholds (TFS) the distinguished "
                    "share; in 2022-2023 it also publishes 0 for all four "
                    "level counts against a num_tested of 10-145. These "
                    "zeros are suppression placeholders, not measured "
                    "results (the military_connected rows, a superset, show "
                    "most of these students at Developing or Proficient), so "
                    "every level count and share on those rows is NULL "
                    "here; only num_tested is published for active_duty."
                ),
                "short_description": (
                    "Demographic subgroup the row reports; 'all' for the "
                    "overall figure."
                ),
            },
            {
                "name": "subject",
                "type": "string",
                "nullable": False,
                "example": "mathematics",
                "validValues": sorted(set(SUBJECT_MAP.values())),
                "description": (
                    "GAA content area being assessed — one of the four GAA "
                    "subjects (english_language_arts, mathematics, science, "
                    "social_studies). Never NULL."
                ),
                "short_description": (
                    "Content area assessed (ELA, math, science, or social studies)."
                ),
            },
            {
                "name": "num_tested",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 22,
                "description": (
                    "Count of students taking the GAA in this cell. Always "
                    "reported 2011-2023; in 2024 and 2025 GOSA suppressed it "
                    "(TFS) on ~84%% of rows while still publishing the level "
                    "percentages, so most 2024-2025 rows have NULL num_tested "
                    "with non-NULL pct_*_learner values."
                ),
            },
            {
                "name": "num_beginning_learner",
                "type": "int64",
                "unit": "count",
                "example": 3,
                "description": (
                    "Count scoring at the lowest achievement tier. Unifies "
                    "the era namings LIMITED (2011-2018, 2022-2023), Level1 "
                    "(2019), and BEGIN (2024-2025). NULL for suppressed cells "
                    "and on every active_duty row from 2022 (the source's "
                    "placeholder 0 is nulled; see demographic)."
                ),
            },
            {
                "name": "num_developing_learner",
                "type": "int64",
                "unit": "count",
                "example": 8,
                "description": (
                    "Count scoring at the second tier (PARTIAL / Level2 / "
                    "DEVELOPING across eras). NULL for suppressed cells and "
                    "on every active_duty row from 2022 (see demographic)."
                ),
            },
            {
                "name": "num_proficient_learner",
                "type": "int64",
                "unit": "count",
                "example": 11,
                "description": (
                    "Count scoring at the third tier (ADEQUATE / Level3 / "
                    "PROFICIENT across eras). NULL for suppressed cells and "
                    "on every active_duty row from 2022 (see demographic)."
                ),
            },
            {
                "name": "num_distinguished_learner",
                "type": "int64",
                "unit": "count",
                "example": 4,
                "description": (
                    "Count scoring at the highest (4th) achievement tier "
                    "(Level4 / THOROUGH / DISTINGUISHED across eras). NULL "
                    "for all of 2011-2018: the GAA used 3-tier scoring then "
                    "and the tier did not exist (the source's reserved "
                    "THUROUGH column, always 0/empty, is dropped rather "
                    "than served as a phantom all-zero metric). Also NULL "
                    "for suppressed cells and on every active_duty row from "
                    "2022 (see demographic)."
                ),
            },
            {
                "name": "pct_beginning_learner",
                "type": "float64",
                "unit": "proportion",
                "example": 0.095,
                "description": (
                    "Share of tested students at the lowest tier, 0-1 scale "
                    "(bronze publishes 0-100; divided by 100). NULL for "
                    "suppressed cells and on every active_duty row from 2022 "
                    "(the source's placeholder 0 is nulled; see demographic)."
                ),
            },
            {
                "name": "pct_developing_learner",
                "type": "float64",
                "unit": "proportion",
                "example": 0.25,
                "description": (
                    "Share at the second tier, 0-1 scale. NULL for suppressed "
                    "cells and on every active_duty row from 2022 (see "
                    "demographic)."
                ),
            },
            {
                "name": "pct_proficient_learner",
                "type": "float64",
                "unit": "proportion",
                "example": 0.381,
                "description": (
                    "Share at the third tier, 0-1 scale. NULL for suppressed "
                    "cells and on every active_duty row from 2022 (see "
                    "demographic)."
                ),
            },
            {
                "name": "pct_distinguished_learner",
                "type": "float64",
                "unit": "proportion",
                "example": 0.524,
                "description": (
                    "Share at the highest tier, 0-1 scale. NULL for ALL of "
                    "2011-2018 (3-tier era — tier did not exist) and for "
                    "suppressed cells. From 2022 on the source withholds "
                    "(TFS) this share on every demographic = 'active_duty' "
                    "row and on no other row, so it is NULL for all "
                    "active_duty rows from 2022."
                ),
            },
            {
                "name": "pct_developing_learner_or_above",
                "type": "float64",
                "unit": "proportion",
                "example": 0.905,
                "description": (
                    "Derived cumulative share at Developing or higher, 0-1 "
                    "scale. For 4-tier years (2019+): developing + "
                    "proficient + distinguished (NULL when any summand is "
                    "suppressed). For the 3-tier 2011-2018 era the absent "
                    "distinguished tier is omitted from the sum (developing "
                    "+ proficient), so those years ARE populated. "
                    "Publisher-rounded summands can overshoot 1.0 by up to "
                    "0.001; overshoot within 0.005 is capped to 1.0. For "
                    "demographic = 'homeless' (2022-2025) the source's "
                    "num_tested is ~2x the sum of the level counts, so this "
                    "share is about half the share among banded students — "
                    "use the counts for homeless rows. NULL for every "
                    "demographic = 'active_duty' row from 2022 (the "
                    "source withholds the distinguished share there)."
                ),
            },
            {
                "name": "pct_proficient_learner_or_above",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.655,
                "short_description": (
                    "Share of tested students scoring Proficient Learner or "
                    "higher, on a 0-1 scale (the headline GAA proficiency "
                    "rate)."
                ),
                "description": (
                    "Derived cumulative share at Proficient or higher, 0-1 "
                    "scale. For 4-tier years (2019+): proficient + "
                    "distinguished; for 3-tier 2011-2018 it equals "
                    "pct_proficient_learner. Rounding overshoot within "
                    "0.005 is capped to 1.0. NULL when a summand is "
                    "suppressed. For demographic = 'homeless' (2022-2025) "
                    "the source's num_tested is ~2x the sum of the level "
                    "counts, so this share is about half the share among "
                    "banded students — use the counts for homeless rows. "
                    "NULL for every demographic = 'active_duty' row from "
                    "2022 (the source withholds the distinguished share "
                    "there)."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        limitations_extra=(
            "Before 2024 the source left suppressed cells out of its files; "
            "from 2024 it publishes them as rows with NULL counts, so 2024 "
            "and 2025 have about four times as many rows (63,689 and 63,173, "
            "against 14,617-18,477 a year in 2011-2023). Compare row or "
            "place counts only within one of the two periods. "
            "economically_disadvantaged is not a like-for-like group across "
            "years: statewide it is 76.8% of ELA test-takers in 2019, 65.4% "
            "in 2022, 76.2% in 2023, 85.3% in 2024 and 87.2% in 2025; in "
            "Cobb County (633) it is 58.9% in 2019, 36.9% in 2022 and 66.0% "
            "in 2023. GOEWS does not document these shifts; check the "
            "group's share before comparing it across years or districts."
        ),
        tags=SOURCE_TAGS,
        quality_checks=[
            {
                "name": "pct_matches_count_ratio",
                "description": (
                    "Per-level count/share pairing: each published pct_<level> equals "
                    "num_<level> / num_tested within publisher rounding (0.0005 "
                    "observed; 0.011 tolerance). The only check that catches a "
                    "transposed count/share map across the four bronze naming "
                    "schemes; partition checks alone cannot. num_tested is never 0."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_tested IS NOT NULL AND "
                    "num_tested > 0 AND ((num_beginning_learner IS NOT NULL AND "
                    "pct_beginning_learner IS NOT NULL AND ABS(pct_beginning_learner - "
                    "CAST(num_beginning_learner AS DOUBLE) / num_tested) > 0.011) OR "
                    "(num_developing_learner IS NOT NULL AND pct_developing_learner IS "
                    "NOT NULL AND ABS(pct_developing_learner - "
                    "CAST(num_developing_learner AS DOUBLE) / num_tested) > 0.011) OR "
                    "(num_proficient_learner IS NOT NULL AND pct_proficient_learner IS "
                    "NOT NULL AND ABS(pct_proficient_learner - "
                    "CAST(num_proficient_learner AS DOUBLE) / num_tested) > 0.011) OR "
                    "(num_distinguished_learner IS NOT NULL AND "
                    "pct_distinguished_learner IS NOT NULL AND "
                    "ABS(pct_distinguished_learner - CAST(num_distinguished_learner AS "
                    "DOUBLE) / num_tested) > 0.011))"
                ),
                "mustBe": 0,
            },
            {
                "name": "subject_never_null",
                "description": (
                    "Every row carries a GAA content area — the "
                    "participation-only era (which had no subject) is "
                    "excluded from this table, so subject is required."
                ),
                "dimension": "completeness",
                "query": "SELECT COUNT(*) FROM {object} WHERE subject IS NULL",
                "mustBe": 0,
            },
            {
                "name": "era3_distinguished_tier_absent",
                "description": (
                    "2011-2018 used 3-tier scoring: the distinguished count "
                    "and share are NULL for every row in those years "
                    "(verified — the source's reserved 4th-tier column is "
                    "only ever 0/empty)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year BETWEEN 2011 "
                    "AND 2018 AND (num_distinguished_learner IS NOT NULL "
                    "OR pct_distinguished_learner IS NOT NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_tested_always_reported_2011_2023",
                "description": (
                    "NUM_TESTED_CNT is never suppressed in the 2011-2023 "
                    "source files (verified: zero nulls); only the 2024 "
                    "and 2025 files suppress it."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year BETWEEN 2011 "
                    "AND 2023 AND num_tested IS NULL"
                ),
                "mustBe": 0,
            },
            {
                "name": "level_counts_sum_le_num_tested",
                "description": (
                    "The reported achievement-level counts (NULLs treated "
                    "as 0) never sum past num_tested (verified across all "
                    "source years). From 2022 the only fully reported rows "
                    "that undershoot are the Homeless rows (num_tested "
                    "exactly 2x the band sum; largest shortfall 422, the "
                    "2025 state Homeless ELA row)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_tested IS NOT "
                    "NULL AND (COALESCE(num_beginning_learner, 0) "
                    "+ COALESCE(num_developing_learner, 0) "
                    "+ COALESCE(num_proficient_learner, 0) "
                    "+ COALESCE(num_distinguished_learner, 0)) > num_tested"
                ),
                "mustBe": 0,
            },
            {
                "name": "no_single_level_count_exceeds_num_tested",
                "description": (
                    "No individual achievement-level count exceeds the "
                    "number of students tested in the same cell."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_tested IS NOT "
                    "NULL AND (num_beginning_learner > num_tested "
                    "OR num_developing_learner > num_tested "
                    "OR num_proficient_learner > num_tested "
                    "OR num_distinguished_learner > num_tested)"
                ),
                "mustBe": 0,
            },
            {
                "name": "level_counts_sum_equals_num_tested_2011_2019",
                "description": (
                    "In 2011-2019, where the active-tier counts are all "
                    "reported they sum EXACTLY to num_tested (verified, "
                    "zero exceptions; the active tiers are three for "
                    "2011-2018 and four for 2019). 2022+ relaxes to <= "
                    "because of the Homeless 2x rows."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_tested IS NOT "
                    "NULL AND ((year BETWEEN 2011 AND 2018 "
                    "AND num_beginning_learner IS NOT NULL "
                    "AND num_developing_learner IS NOT NULL "
                    "AND num_proficient_learner IS NOT NULL "
                    "AND num_beginning_learner + num_developing_learner "
                    "+ num_proficient_learner != num_tested) "
                    "OR (year = 2019 "
                    "AND num_beginning_learner IS NOT NULL "
                    "AND num_developing_learner IS NOT NULL "
                    "AND num_proficient_learner IS NOT NULL "
                    "AND num_distinguished_learner IS NOT NULL "
                    "AND num_beginning_learner + num_developing_learner "
                    "+ num_proficient_learner + num_distinguished_learner "
                    "!= num_tested))"
                ),
                "mustBe": 0,
            },
            {
                "name": "count_pct_co_null_2011_2019",
                "description": (
                    "In 2011-2019, suppression is all-or-nothing per tier: "
                    "a level count is NULL exactly when its share is NULL "
                    "(verified per row, zero mismatches). 2022+ breaks this "
                    "at the source (e.g., 2024 publishes shares without "
                    "counts), so the rule is scoped."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year BETWEEN 2011 "
                    "AND 2019 AND ("
                    "(num_beginning_learner IS NULL) "
                    "!= (pct_beginning_learner IS NULL) "
                    "OR (num_developing_learner IS NULL) "
                    "!= (pct_developing_learner IS NULL) "
                    "OR (num_proficient_learner IS NULL) "
                    "!= (pct_proficient_learner IS NULL) "
                    "OR (year = 2019 AND (num_distinguished_learner IS NULL) "
                    "!= (pct_distinguished_learner IS NULL)))"
                ),
                "mustBe": 0,
            },
            {
                "name": "pct_levels_partition_2011_2019",
                "description": (
                    "In 2011-2019, where all active-tier shares are "
                    "reported they partition the tested population: their "
                    "sum is 1.0 within publisher rounding (bronze observed "
                    "99.9-100.2 on the 0-100 scale). Not asserted for 2022+ "
                    "where the source's Homeless-subgroup denominator "
                    "inconsistency allows large undershoot (sums ~0.5; "
                    "systematic across all 1,135 Homeless rows in 2024 and "
                    "all 1,178 in 2025)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    "((year BETWEEN 2011 AND 2018 "
                    "AND pct_beginning_learner IS NOT NULL "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND ABS(pct_beginning_learner + pct_developing_learner "
                    "+ pct_proficient_learner - 1.0) > 0.0025) "
                    "OR (year = 2019 "
                    "AND pct_beginning_learner IS NOT NULL "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND ABS(pct_beginning_learner + pct_developing_learner "
                    "+ pct_proficient_learner + pct_distinguished_learner "
                    "- 1.0) > 0.0025))"
                ),
                "mustBe": 0,
            },
            {
                "name": "pct_levels_sum_at_most_one_2022_on",
                "description": (
                    "From 2022 on, where all four shares are reported their "
                    "sum may exceed 1.0 only by publisher rounding (bronze "
                    "max 100.2 on the 0-100 scale). The sum CAN fall well "
                    "below 1.0 — the source's Homeless-subgroup rows sum to "
                    "~0.5 (50 rows in 2022, 77 in 2023, and ALL Homeless "
                    "rows at every detail level from 2024: 1,135 in 2024, "
                    "1,178 in 2025) — so no lower bound is asserted."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2022 "
                    "AND pct_beginning_learner IS NOT NULL "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND (pct_beginning_learner + pct_developing_learner "
                    "+ pct_proficient_learner + pct_distinguished_learner) "
                    "> 1.0025"
                ),
                "mustBe": 0,
            },
            {
                "name": "pct_levels_partition_2022_on_excl_homeless",
                "description": (
                    "From 2022 on, every non-Homeless row with all four "
                    "shares reported partitions the tested population: the "
                    "sum is 1.0 within publisher rounding (verified "
                    "0.999-1.002 in 2022-2025). In 2024-2025 the counts are "
                    "suppressed on almost every row, so this is the check "
                    "that catches a share read from the wrong column or a "
                    "dropped level there. Homeless rows (sums ~0.5) are "
                    "excluded; active_duty rows drop out because their "
                    "shares are NULL."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2022 "
                    "AND demographic <> 'homeless' "
                    "AND pct_beginning_learner IS NOT NULL "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND ABS(pct_beginning_learner + pct_developing_learner "
                    "+ pct_proficient_learner + pct_distinguished_learner "
                    "- 1.0) > 0.0025"
                ),
                "mustBe": 0,
            },
            {
                "name": "developing_or_above_reconciles_4tier",
                "description": (
                    "For 4-tier years (2019+), pct_developing_learner_or_"
                    "above equals developing + proficient + distinguished "
                    "within the 0.005 rounding-cap tolerance and is non-NULL "
                    "whenever all three summands are non-NULL."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2019 "
                    "AND pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND (pct_developing_learner_or_above IS NULL "
                    "OR ABS(pct_developing_learner_or_above "
                    "- (pct_developing_learner + pct_proficient_learner "
                    "+ pct_distinguished_learner)) > 0.0051)"
                ),
                "mustBe": 0,
            },
            {
                "name": "proficient_or_above_reconciles_4tier",
                "description": (
                    "For 4-tier years (2019+), pct_proficient_learner_or_"
                    "above equals proficient + distinguished within the "
                    "0.005 rounding-cap tolerance and is non-NULL whenever "
                    "both summands are non-NULL."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2019 "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND pct_distinguished_learner IS NOT NULL "
                    "AND (pct_proficient_learner_or_above IS NULL "
                    "OR ABS(pct_proficient_learner_or_above "
                    "- (pct_proficient_learner + pct_distinguished_learner)) "
                    "> 0.0051)"
                ),
                "mustBe": 0,
            },
            {
                "name": "or_above_reconciles_3tier_era",
                "description": (
                    "For the 3-tier 2011-2018 era the cumulatives omit the "
                    "absent distinguished tier: developing_or_above = "
                    "developing + proficient and proficient_or_above = "
                    "proficient (within the 0.005 rounding-cap tolerance), "
                    "non-NULL whenever the summands are non-NULL."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year BETWEEN 2011 "
                    "AND 2018 AND ((pct_developing_learner IS NOT NULL "
                    "AND pct_proficient_learner IS NOT NULL "
                    "AND (pct_developing_learner_or_above IS NULL "
                    "OR ABS(pct_developing_learner_or_above "
                    "- (pct_developing_learner + pct_proficient_learner)) "
                    "> 0.0051)) "
                    "OR (pct_proficient_learner IS NOT NULL "
                    "AND (pct_proficient_learner_or_above IS NULL "
                    "OR ABS(pct_proficient_learner_or_above "
                    "- pct_proficient_learner) > 0.0051)))"
                ),
                "mustBe": 0,
            },
            {
                "name": "pcts_published_when_counts_suppressed_2024_on",
                "description": (
                    "From 2024 the source publishes the beginning, "
                    "developing, and proficient shares on every row except "
                    "active_duty, even fully suppressed ones (verified: zero "
                    "NULLs across the 63,259 non-active_duty rows in 2024 "
                    "and 62,751 in 2025) — the property that makes these "
                    "years' suppressed cells still carry usable signal. On "
                    "active_duty rows the three shares are placeholder zeros "
                    "and are NULL here (see the demographic column)."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2024 "
                    "AND demographic <> 'active_duty' "
                    "AND (pct_beginning_learner IS NULL "
                    "OR pct_developing_learner IS NULL "
                    "OR pct_proficient_learner IS NULL)"
                ),
                "mustBe": 0,
            },
        ],
        non_additive=[
            {
                "column": "demographic",
                "values": ["active_duty", "military_connected"],
                "reason": (
                    "Active-duty families are a subset of military-connected families "
                    "and both groups are published from 2022 on, so adding them counts "
                    "active-duty students twice."
                ),
            }
        ],
        search_aliases={
            "en": [
                "GAA",
                "alternate test",
                "special education testing",
                "cognitive disabilities",
                "IEP students",
                "portfolio assessment",
                "disability test scores",
            ],
            "es": [
                "evaluación alternativa",
                "discapacidad cognitiva",
                "pruebas de educación especial",
                "estudiantes con IEP",
                "evaluación por portafolio",
                "exámenes para discapacidad",
                "calificaciones GAA",
                "educación especial",
            ],
        },
    )


if __name__ == "__main__":
    main()
