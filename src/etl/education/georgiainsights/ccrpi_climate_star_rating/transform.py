"""Transform bronze ccrpi_climate_star_rating files into gold fact tables.

Source: Georgia Insights (GaDOE). The bronze files publish two CCRPI (College
and Career Ready Performance Index) metrics at the school level, but this topic
carries only ONE of them to gold:

    1. School Climate Star Rating — ordinal 1-5 rating. 2014-2024: whole
       stars built from four equally weighted components (surveys, student
       discipline, safe / substance-free environment, school-wide
       attendance). 2025: GaDOE's revised calculation, in quarter-star steps
       (1.00, 1.25, ..., 5.00), in a statewide Hold Harmless year that GaDOE
       says is not for comparison with previous years.
       Published 2014-2019 and 2024-2025. THIS is the topic's sole metric.

The bronze also carries the CCRPI Single Score (the 0-100 composite
accountability score), but it is intentionally NOT published here (removed in
contract v2.0.0): it was stale — dropped from the 2024 release, so 2014-2019
only — and is duplicated by the `ccrpi_scoring_by_component` topic, whose
`ccrpi_single_score` column holds a score for every one of the 13,160
school-years this bronze scores, plus 2012-2013 and district and state
aggregates. It is not a strict superset: 13,155 values match and 5 differ
(measured 2026-10-25 against that topic's gold): 2015 Muscogee Youth
Development Campus 891/0405 (36.3 here, 36.6 there), KIPP WAYS Academy
761/0605 (83.1 vs 85.9) and Atlanta Neighborhood Charter Middle 761/0206
(69.0 vs 72.7); 2018 Rice Creek School 625/0512 (81.2 vs 59.9) and Port
Wentworth Elementary 625/4068 (71.7 vs 62.1). The transform reads past the
bronze column and drops it.

Bronze: eight single-sheet xlsx/xls files (2014-2019 + 2024-2025; 2020-2023
are absent — GaDOE published no star-rating files for them; Georgia paused
CCRPI during COVID). Re-verified during authoring (2025 re-verified at the
2026-10-25 refresh):

- **2025 file (era 4) renames the ID columns** (`System ID` -> `District
  Code`, `School ID` -> `School Code`, `System Name` -> `District Name`) and
  adds a 2025-only `Comparison Group` grade-band label (`Elem`, `Middle`,
  `High`, ..., `Exempt`). Era 4 has its own rename map and is detected before
  era 3 (the 2025 columns also satisfy era 3's signature). `Comparison Group`
  is read past and dropped by the final select (a new 2025-only column would
  be a contract minor bump; `Exempt` is recoverable as a NULL rating). The
  transform raises unless `Exempt` marks exactly the NULL-rating rows, since
  the contract's null_meaning says so.
- **2025 is a series break** (contract `series_breaks`, so the Data Explorer
  breaks its line before 2025 and MCP flags a result spanning 2024-2025).
  GaDOE's School Climate page calls 2024-25 a Hold Harmless year under a
  revised calculation, not for comparison with earlier years. Measured in
  gold (2026-10-25): across the 2,193 schools rated in both 2024 and 2025,
  ratings average 0.31 stars higher in 2025 and the two years correlate at
  0.57; 2018 to 2019, the last earlier adjacent pair, moved +0.05 at 0.74.

- **School-only.** No file carries an "ALL"/aggregate sentinel or a NULL in
  either ID column — every row is one school. The transform still guards the
  assumption: any aggregate sentinel in an ID column raises (a sentinel would
  mean district/state rows appeared and the school-only shape broke).
- **In-file year is authoritative.** Each file holds exactly one distinct
  `Year`/`School Year` value. Seven filenames carry that same year; the 2014
  data ships in `CCRPI Score and School Climate Star Rating 04.14.15.xlsx`
  (an April 2015 publication date, no parseable 20XX year). The transform
  raises when a parseable filename year disagrees with the in-file year.
- **One byte-identical duplicate row** in the 2015 file (Murray County 705 /
  Spring Place Elementary School 1052, CCRPI 68.6, star 5 — twice). The
  collision guard tolerates it (identical metrics); dedup drops one copy
  (gold 2015 has 2,270 rows vs 2,271 bronze rows) and the drop is recorded
  via ``manifest.record_filtered``. No other duplicate keys exist
  source-wide. Documented in the structure doc's Corrections section.
- **No read loss.** All bronze reads are whole-sheet Excel loads via the
  shared ``read_bronze_file`` (single data sheet per file — no multi-sheet
  helper needed), so raw == parsed by construction;
  ``manifest.record_read_loss`` is still called with the loss dict for
  auditability (a structural no-op).
- **No §4b masks.** Star ratings are whole values in {1..5} in every file
  2014-2024 and quarter steps in [1, 5] in 2025 (0 out-of-scale or off-grid
  values; both invariants are authored as year-scoped quality checks). The
  2025 quarter stars are kept exactly as published — never rounded.
- **`NA` markers, not blank cells; not suppression.** Raw-cell inspection
  shows EVERY star rating NULL in EVERY year originates from a literal `NA`
  text marker — there are zero blank rating cells in any file (per-year `NA`
  counts: star rating 17/28/35/11/42/42/60/89 for 2014-2019+2024-2025). The
  markers mean "not rated", not a withheld small group: `NA` is the only
  non-numeric value in the rating column of any file (no `TFS`, `*`, `<10`
  or other small-cell marker; re-checked 2026-10-25, each file has one data
  sheet and no legend), a star rating is a whole-school score rather than a
  student count, and the unrated schools are almost all special-purpose
  programs (treatment centers, youth-detention campuses, alternative and
  virtual schools, the state schools for the deaf and blind). In 2025
  GaDOE's legend reads "Not Applicable – School is exempt" and the 89 `NA`
  rows are exactly the `Comparison Group` = `Exempt` rows. Hence
  `suppressed_to_null=False` (served `null_semantics`) and an explicit
  `limitations` saying what a NULL means. The shared reader's
  SUPPRESSION_VALUES nulls the markers at read; strict=False casts catch
  residue.

No demographic breakdowns and no topic-specific categorical columns exist —
the `demographic` column is omitted per data-cleaning-standards §5 and no
``record_categorical`` calls are needed (nothing is recoded), so the
manifest's unmapped guard is trivially satisfied.

Natural key: (year, district_code, school_code) — one row per school per
year, detail level always "school" (only schools.parquet is written).
"""

import logging
from pathlib import Path

import polars as pl

from src.utils.metadata import write_data_dictionary
from src.utils.readers import (
    extract_year_from_filename,
    list_bronze_files,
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

TOPIC = "ccrpi_climate_star_rating"
BRONZE_DIR = Path("data/bronze/education/georgiainsights/ccrpi_climate_star_rating")
GOLD_DIR = Path("data/gold/education/ccrpi_climate_star_rating")
SOURCE_URL = "https://georgiainsights.gadoe.org/data-downloads/"

# Era signatures, most specific first (first match wins). era_3's signature
# is a strict subset of era_2's and era_4's, so both MUST precede it —
# otherwise the 2019 file (which has CCRPI Single Score) or the 2025 file
# (renamed ID columns) would mis-route to era_3.
ERA_SIGNATURES: dict[str, list[str]] = {
    # 2025 release: `School Year`, renamed ID columns (`District Code` /
    # `School Code`), new `Comparison Group`, climate star rating only.
    "era_4_district_code_ids": [
        "School Year",
        "District Code",
        "School Code",
        "School Climate Star Rating",
    ],
    # 2014-2018 releases: `Year` column, both metrics.
    "era_1_year_both_metrics": [
        "Year",
        "CCRPI Single Score",
        "School Climate Star Rating",
    ],
    # 2019 release: `School Year` column, both metrics.
    "era_2_school_year_both_metrics": [
        "School Year",
        "CCRPI Single Score",
        "School Climate Star Rating",
    ],
    # 2024 release: `School Year` column, climate star rating only.
    "era_3_climate_only": ["School Year", "School Climate Star Rating"],
}

# Bronze -> gold renames shared by every era (the year column is normalized
# separately because its bronze name drifts: `Year` vs `School Year`).
# System Name / School Name are dimension attributes and never enter the
# fact table (education domain CLAUDE.md). The bronze `CCRPI Single Score`
# column is deliberately NOT renamed — it is left in place and dropped by the
# final select (see module docstring; it lives in ccrpi_scoring_by_component).
COLUMN_RENAME_BASE: dict[str, str] = {
    "System ID": "district_code",
    "School ID": "school_code",
    "School Climate Star Rating": "school_climate_star_rating",
}

# 2025 (era 4) renamed the ID columns; a map keyed on the old names would
# leave them unmapped, so era 4 gets its own map. `District Name` and the
# 2025-only `Comparison Group` label are not renamed and fall to the final
# select (dimension attribute / not carried — see module docstring).
COLUMN_RENAME_ERA_4: dict[str, str] = {
    "District Code": "district_code",
    "School Code": "school_code",
    "School Climate Star Rating": "school_climate_star_rating",
}

# Rename map per detected era (keys must match ERA_SIGNATURES).
ERA_RENAMES: dict[str, dict[str, str]] = {
    "era_4_district_code_ids": COLUMN_RENAME_ERA_4,
    "era_1_year_both_metrics": COLUMN_RENAME_BASE,
    "era_2_school_year_both_metrics": COLUMN_RENAME_BASE,
    "era_3_climate_only": COLUMN_RENAME_BASE,
}

# 2025 `Comparison Group` value GaDOE uses for exempt (not-rated) schools.
# The contract's null_meaning says every 2025 NULL rating is an exempt
# school, so the transform checks the two coincide row for row.
COMPARISON_GROUP_COLUMN = "Comparison Group"
COMPARISON_GROUP_EXEMPT = "Exempt"

# Aggregate-row sentinel that siblings' bronze uses in ID columns. This
# topic's bronze has none (re-verified) — its presence would invalidate the
# school-only shape, so it raises rather than being silently nulled.
AGGREGATE_SENTINEL = "ALL"

# Gold column order. `detail_level` is carried for the export splitter and
# dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    "school_climate_star_rating",
]

# `school_climate_star_rating` is Float64 (not Int8): the 2025 file reports
# quarter stars (1.25, 4.75, ...), which need a float, and the API exposes
# one star-rating type across topics (FESR star ratings take half-steps;
# data-cleaning-standards §3). Quarters are exact in binary floating point,
# so nothing is rounded. The star rating is ordinal, not scaled to 0-1
# (education CLAUDE.md "Percentage Scale Exceptions").
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "detail_level": pl.Utf8,
    "school_climate_star_rating": pl.Float64,
}

METRIC_COLUMNS: list[str] = [
    "school_climate_star_rating",
]

# detail_level is constant ("school") but stays in the key so the guard and
# dedup operate on the same per-level grain the validator checks.
NATURAL_KEYS: list[str] = ["year", "district_code", "school_code", "detail_level"]


# =============================================================================
# Era transform
# =============================================================================


def _transform_one_file(
    df: pl.DataFrame,
    year: int,
    rename_map: dict[str, str],
) -> pl.DataFrame:
    """Transform one bronze file's frame into gold-shaped school rows.

    The schema differences across eras that reach gold are the year column's
    bronze name (`Year` vs `School Year`, already normalized by the caller)
    and the 2025 ID-column renames (handled by the era's ``rename_map``). The
    bronze `CCRPI Single Score` column (present 2014-2019, gone in 2024) and
    the 2025-only `Comparison Group` label are left un-renamed and dropped by
    the final select — this topic publishes only the climate star rating.
    """
    # Rename-coverage guard: an unmatched source column silently becomes
    # NULL in gold (the most common data-loss bug) — fail loudly instead.
    # Every era carries the three columns we keep, under its own names.
    missing = set(rename_map) - set(df.columns)
    if missing:
        raise ValueError(
            f"Year {year}: bronze missing expected column(s) "
            f"{sorted(missing)}. Present: {sorted(df.columns)}"
        )
    df = df.rename(rename_map)

    # School-only shape guard: no file carries aggregate sentinel or NULL
    # IDs (re-verified). If either ever appears, district/state rows have
    # entered the feed and the constant detail_level below would be wrong.
    bad = df.filter(
        pl.col("district_code").is_null()
        | pl.col("school_code").is_null()
        | (pl.col("district_code").str.to_uppercase() == AGGREGATE_SENTINEL)
        | (pl.col("school_code").str.to_uppercase() == AGGREGATE_SENTINEL)
    ).height
    if bad:
        raise ValueError(
            f"Year {year}: {bad} row(s) with NULL or "
            f"'{AGGREGATE_SENTINEL}' ID values — school-only assumption broke"
        )

    # ID formatting (education domain CLAUDE.md): zfill(3) pads standard
    # 3-digit district codes and passes 7-digit charter codes through
    # untouched (never truncate); zfill(4) restores school leading zeros —
    # critical for 2024, whose school codes arrive as bare integers ("100").
    # Metric cast uses strict=False so any non-numeric residue (the `NA`
    # markers present in every file are already NULL via SUPPRESSION_VALUES
    # at read; this is belt-and-suspenders) becomes NULL instead of raising.
    # The 2025 quarter stars ("4.75") cast exactly — never rounded. Every row
    # is school-level (guarded above), so detail_level is constant.
    df = df.with_columns(
        pl.col("district_code").cast(pl.Utf8).str.zfill(3),
        pl.col("school_code").cast(pl.Utf8).str.zfill(4),
        pl.col("year").cast(pl.Int32, strict=False),
        pl.col("school_climate_star_rating").cast(pl.Float64, strict=False),
        pl.lit("school").alias("detail_level"),
    )

    if COMPARISON_GROUP_COLUMN in df.columns:
        _check_exempt_matches_null_rating(df, year)
    return df.select(STANDARD_COLUMNS)


def _check_exempt_matches_null_rating(df: pl.DataFrame, year: int) -> None:
    """Raise unless `Comparison Group` = `Exempt` marks exactly the NULL ratings.

    The 2025 file labels each school with a grade-band `Comparison Group`;
    GaDOE's legend defines `NA` as "Not Applicable – School is exempt". The
    contract's null_meaning states every 2025 NULL rating is an exempt
    school, so a row where the two disagree would make that claim false.
    The column itself is not carried to gold (dropped by the final select).
    """
    is_exempt = (pl.col(COMPARISON_GROUP_COLUMN) == COMPARISON_GROUP_EXEMPT).fill_null(
        False
    )
    is_null = pl.col("school_climate_star_rating").is_null()
    counts = df.select(
        is_exempt.sum().alias("exempt"),
        is_null.sum().alias("null"),
        (is_exempt != is_null).sum().alias("mismatched"),
    ).row(0, named=True)
    if counts["mismatched"]:
        sample = df.filter(is_exempt != is_null).head(5).to_dicts()
        raise ValueError(
            f"Year {year}: {counts['mismatched']} row(s) where `Comparison "
            f"Group` = '{COMPARISON_GROUP_EXEMPT}' does not match a NULL "
            f"rating; sample: {sample}"
        )
    logger.info(
        "Year %d: `%s` read past and not carried to gold; its %d '%s' rows "
        "are exactly the %d NULL ratings",
        year,
        COMPARISON_GROUP_COLUMN,
        counts["exempt"],
        COMPARISON_GROUP_EXEMPT,
        counts["null"],
    )


# =============================================================================
# File dispatcher
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame | None:
    """Read one bronze file, resolve its data year, and route by era.

    The data year comes from the in-file `Year`/`School Year` column (the
    source of truth per the structure doc): the 2014 data ships in a file
    whose name carries only the 04.14.15 publication date. A parseable
    filename year that DISAGREES with the in-file year raises — currently
    all seven dated filenames agree.
    """
    # Whole-sheet Excel read: every file has a single data sheet, so the
    # shared reader (first sheet, all-Utf8, SUPPRESSION_VALUES -> NULL)
    # suffices. raw == parsed by construction for Excel; record_read_loss is
    # called (after the year is resolved) for auditability and is a
    # structural no-op here.
    df, loss = read_bronze_file(path, return_loss=True)

    if df.height == 0:
        logger.warning("%s: bronze file is empty — skipping", path.name)
        return None

    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        # Unrecognized schema = hard failure; silent skipping would quietly
        # drop a year from gold.
        raise ValueError(
            f"{path.name}: no era signature matches columns {df.columns}. "
            f"Update ERA_SIGNATURES if this is a new schema."
        )

    # Normalize the year column name, then pin the single in-file year.
    bronze_columns = list(df.columns)
    year_col = "Year" if "Year" in df.columns else "School Year"
    df = df.rename({year_col: "year"})
    year_vals = df["year"].cast(pl.Int32, strict=False).drop_nulls().unique().to_list()
    if len(year_vals) != 1:
        raise ValueError(
            f"{path.name}: expected exactly one in-file year, got {year_vals}"
        )
    year = int(year_vals[0])

    # Filename-vs-sheet year cross-check (sibling CCRPI precedent). The
    # 2014 file's name has no parseable 20XX year (publication date
    # 04.14.15) — logged, in-file year wins.
    filename_year = extract_year_from_filename(path.name)
    if filename_year is None:
        logger.info(
            "%s: no parseable filename year (publication-date name) — using "
            "in-file year %d",
            path.name,
            year,
        )
    elif filename_year != year:
        raise ValueError(
            f"{path.name}: filename year {filename_year} != in-file year {year}"
        )

    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, year, era, df.height, bronze_columns)
    manifest.record_bronze(year, df.height)

    result = _transform_one_file(df, year, ERA_RENAMES[era])
    logger.info("Processed %s (%s, year=%d): %d rows", path.name, era, year, df.height)
    return result


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for ccrpi_climate_star_rating."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform every bronze file (single-sheet Excel only).
    all_dfs: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR, extensions=[".xlsx", ".xls"]):
        result = transform_file(path, manifest)
        if result is not None and result.height > 0:
            all_dfs.append(result)
    if not all_dfs:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    # 2. Harmonize dtypes/columns across eras and concatenate.
    all_dfs = harmonize_columns(all_dfs, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(all_dfs)
    logger.info("Combined %d rows across %d files", combined.height, len(all_dfs))

    # 3. Collision guard BEFORE dedup: duplicate keys with divergent metrics
    # would mean alias collapse and must raise. The only duplicate key
    # source-wide is the byte-identical 2015 Spring Place Elementary pair
    # (705/1052), which the guard tolerates (identical metrics).
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Dedup tie-break: prefer the row with the higher (non-null-first)
    # school_climate_star_rating, so a hypothetical all-null placeholder twin
    # loses to the data-bearing row. Moot today — the lone duplicate pair is
    # byte-identical — but explicit per transform-topic §4.6.
    before_dedup = combined
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code"],
        district_keys=["year", "district_code"],
        state_keys=["year"],
        sort_col="school_climate_star_rating",
    )
    if combined.height != before_dedup.height:
        dropped = (
            before_dedup.group_by("year")
            .len()
            .join(combined.group_by("year").len(), on="year", suffix="_after")
            .with_columns((pl.col("len") - pl.col("len_after")).alias("_dropped"))
            .filter(pl.col("_dropped") > 0)
        )
        for row in dropped.iter_rows(named=True):
            manifest.record_filtered(
                int(row["year"]),
                int(row["_dropped"]),
                "byte-identical duplicate row in bronze (dedup keep-first)",
            )

    # 4. Geography nulling — a structural no-op here (every row is school-
    # level), run for consistency with the shared pipeline contract. No §4b
    # masks: star ratings are whole 1-5 stars 2014-2024 and quarter steps in
    # [1, 5] in 2025 — nothing off the scale (year-scoped quality checks).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # school_climate_star_rating carries only small per-year NA counts
    # (11-89 of ~2,300 rows); any spike is logged, never fatal.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status == "warning":
        logger.warning("NULL-rate spikes (expected bronze gaps): %s", spikes.details)
    validate_output(
        combined,
        required_non_null=["year", "detail_level", "district_code", "school_code"],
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

    Column declaration order MUST match STANDARD_COLUMNS minus
    ``detail_level`` — contract properties (and the validator's schema
    check) follow it.
    """
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Georgia public schools' School Climate Star Rating (CCRPI) from "
            "Georgia Insights / GaDOE: an ordinal 1-5 rating of school "
            "climate, published 2014-2019 and 2024-2025. Through 2024 it is a "
            "whole-star rating built from four equally weighted components "
            "(climate surveys, student discipline, safe & substance-free "
            "environment, school-wide attendance). 2025 (school year "
            "2024-25) uses GaDOE's revised calculation and is reported in "
            "quarter-star steps (1.00, 1.25, ..., 5.00). GaDOE calls 2024-25 "
            "a statewide Hold Harmless year and says its results should not "
            "be used for accountability decisions, consequences, or "
            "comparisons to previous years, so 2025 is not comparable with "
            "earlier years and a trend across 2024-2025 mixes two methods. "
            "School-level only — the source publishes no district or state "
            "aggregate rows — with no demographic breakdowns. Years "
            "2020-2023 are absent (GaDOE published no star-rating files for "
            "them; Georgia paused CCRPI during COVID). The CCRPI Single Score "
            "that GaDOE paired with this rating through 2019 is not carried "
            "here; it lives in the `ccrpi_scoring_by_component` topic."
        ),
        title="CCRPI Climate Star Rating",
        # The summary is what Data Explorer's topic header and Data Talk's
        # `about:` line show, so it carries the 2025 method break too.
        summary=(
            "Georgia schools' 1-5 School Climate Star Rating (CCRPI), "
            "school-level, 2014-2019 and 2024-2025; 2025 uses a revised "
            "method, not comparable with earlier years."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2018,
                "description": (
                    "Ending calendar year of the school year (e.g., 2018 = "
                    "2017-2018). Sourced from the in-file Year / School Year "
                    "column, not the filename — the 2014 data ships in a "
                    "file named with its 04.14.15 publication date. Coverage: "
                    "2014-2019 and 2024-2025 (2020-2023 absent; no GaDOE "
                    "files, COVID CCRPI pause). 2025 (2024-25) is a GaDOE "
                    "Hold Harmless year under a revised calculation, not "
                    "comparable with earlier years."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "nullable": False,
                "example": "601",
                "description": (
                    "GOSA district code (FK to districts dimension): "
                    "standard 3-digit codes zero-padded; 7-digit state-"
                    "charter / state-school operator codes (e.g., '7820108') "
                    "preserved in full. Non-NULL on every row — this topic "
                    "is school-level only."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "nullable": False,
                "example": "0103",
                "description": (
                    "4-digit GOSA school code, zero-padded (FK to schools "
                    "dimension; composite key with district_code). The 2024 "
                    "file ships bare integer codes ('100'), padded to align "
                    "with prior years ('0100'); the 2025 file ships 4-digit "
                    "text codes. Non-NULL on every row."
                ),
            },
            {
                "name": "school_climate_star_rating",
                "type": "float64",
                "unit": "rating",
                "value_min": 1,
                "value_max": 5,
                "key_metric": True,
                "example": 4.0,
                "short_description": (
                    "Overall school climate rating from 1 (most in need of "
                    "improvement) to 5 (excellent): whole stars through "
                    "2024, quarter stars in 2025 (revised method, not "
                    "comparable with earlier years); NULL if not rated."
                ),
                "null_meaning": (
                    "School did not receive a climate rating — a literal "
                    "`NA` text marker in bronze, never a blank cell; 11-89 "
                    "NULLs per year. 2014-2024: typically new schools, "
                    "special-purpose facilities such as youth detention "
                    "centers, and very small enrollments. 2025: all 89 "
                    "NULLs are schools GaDOE marks exempt (legend: 'Not "
                    "Applicable – School is exempt'; comparison group "
                    "'Exempt')."
                ),
                "description": (
                    "School Climate Star Rating, ordinal 1-5 — a diagnostic "
                    "measure of school climate; 5 = excellent, 1 = most in "
                    "need of improvement. 2014-2024: whole stars only "
                    "(enforced as a quality check), from four equally "
                    "weighted (25%% each) components: (1) student/teacher/"
                    "parent climate surveys, (2) student discipline "
                    "(weighted suspension rate), (3) safe & substance-free "
                    "learning environment, (4) school-wide attendance. "
                    "2025: GaDOE's revised calculation, reported in "
                    "quarter-star steps (1.00, 1.25, ..., 5.00; enforced as "
                    "a quality check) and kept exactly as published, never "
                    "rounded. GaDOE calls 2024-25 a Hold Harmless year and "
                    "says its results should not be compared with previous "
                    "years: a change between 2024 and 2025 mixes two "
                    "methods. Stored Float64 (the quarter stars need it, "
                    "and it matches the half-step FESR star ratings, so the "
                    "API exposes one star-rating type). NOT scaled to 0-1."
                ),
            },
        ],
        source="Georgia Insights (GaDOE)",
        source_url=SOURCE_URL,
        update_frequency="annual",
        # Breaking change: ccrpi_single_score removed (was the key metric);
        # school_climate_star_rating is now the sole metric + key metric.
        version="2.0.0",
        year_range=year_range,
        partitioned_by=["year"],
        # 2025 is not comparable with earlier years (see module docstring):
        # the Data Explorer breaks its line before 2025, MCP flags a result
        # that spans it, Data Talk caveats a trend across it.
        series_breaks=[
            {
                "year": 2025,
                "reason": (
                    "GaDOE rated 2025 (the 2024-25 school year) with a revised "
                    "calculation, in quarter stars rather than whole stars, "
                    "and calls it a Hold Harmless year whose ratings are not "
                    "for comparison with earlier years."
                ),
            }
        ],
        # NULL ratings are unrated schools, not suppressed cells (see module
        # docstring), so the derived "Suppressed cells are NULL" sentence is
        # replaced and null_semantics says NULL is not suppression.
        suppressed_to_null=False,
        limitations=(
            "A NULL rating means the school was not rated (the source "
            "publishes NA): never a withheld small group and never a zero. In "
            "2025 these are the 89 schools GaDOE marks exempt; in earlier "
            "years they are mostly special-purpose programs (treatment "
            "centers, youth-detention campuses, alternative and virtual "
            "schools). 2025 ratings are not comparable with earlier years: "
            "GaDOE rated 2025 with a revised calculation, in quarter stars, "
            "and calls 2024-25 a Hold Harmless year. Across the 2,193 schools "
            "rated in both years, 2025 ratings average 0.31 stars higher than "
            "2024 and the two years correlate at only 0.57 (from 2018 to 2019 "
            "the average rose 0.05 stars, with a correlation of 0.74), so do "
            "not read a 2024-2025 change as a trend. "
            "Years 2020-2023 are absent (GaDOE published no ratings during "
            "the COVID pause). School-level rows only; no district or state "
            "figures."
        ),
        quality_checks=[
            {
                # The derived [1, 5] range check would let a fractional 2.5
                # pass; CCRPI climate ratings are whole stars through 2024
                # (verified in every bronze year 2014-2019/2024). 2025 moved
                # to quarter stars, so this rule is scoped to year <= 2024.
                "name": "school_climate_star_rating_whole_star",
                "description": (
                    "school_climate_star_rating is a whole star in "
                    "{1, 2, 3, 4, 5} when present, for years 2014-2024 — no "
                    "fractional stars in any bronze year 2014-2019/2024 "
                    "(verified: 0 violations). 2025 uses quarter stars (see "
                    "school_climate_star_rating_quarter_star)."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year <= 2024 AND "
                    "school_climate_star_rating IS NOT NULL AND "
                    "school_climate_star_rating NOT IN (1, 2, 3, 4, 5)"
                ),
                "mustBe": 0,
            },
            {
                # GaDOE's revised 2025 calculation reports quarter stars
                # (1.00, 1.25, ..., 5.00); the [1, 5] range check alone
                # would let an off-grid 4.1 or a rounding error through.
                "name": "school_climate_star_rating_quarter_star",
                "description": (
                    "From 2025, school_climate_star_rating is a quarter-star "
                    "step (rating * 4 is a whole number) when present — "
                    "GaDOE's revised calculation (verified 2025: 17 distinct "
                    "values 1.00-5.00, 0 off-grid)."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2025 AND "
                    "school_climate_star_rating IS NOT NULL AND "
                    "school_climate_star_rating * 4 <> "
                    "ROUND(school_climate_star_rating * 4)"
                ),
                "mustBe": 0,
            },
            {
                # Structural fact: school-only topic — both geography keys
                # are populated on every row (no aggregate rows in source).
                "name": "all_rows_school_level",
                "description": (
                    "The source publishes school-level rows only: "
                    "district_code and school_code are non-NULL on every "
                    "row (no district/state aggregates exist in any bronze "
                    "file)."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE district_code IS "
                    "NULL OR school_code IS NULL"
                ),
                "mustBe": 0,
            },
        ],
        search_aliases={
            "en": [
                "school climate rating",
                "climate star",
                "1-5 stars",
                "school climate survey",
                "safe and substance-free",
                "school discipline climate",
                "student behavior climate",
                "school environment rating",
            ],
            "es": [
                "clima escolar",
                "calificación de clima escolar",
                "estrellas de clima",
                "encuesta de clima escolar",
                "disciplina escolar",
                "ambiente escolar seguro",
                "conducta estudiantil",
                "ambiente libre de sustancias",
            ],
        },
    )


if __name__ == "__main__":
    main()
