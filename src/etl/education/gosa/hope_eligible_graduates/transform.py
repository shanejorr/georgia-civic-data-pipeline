"""Transform bronze hope_eligible_graduates files into gold fact tables.

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — HOPE Eligibility
report. For every Georgia public high school, school district, and the state
as a whole, GOSA publishes the count of graduating seniors who met the
academic eligibility criteria for Georgia's HOPE scholarship program.
Coverage: spring 2004 through spring 2025 (22 files; filename year = spring
graduation year in every era, per structure-doc ETL note 4).

Grain: one row per (year, district_code, school_code) — geography keys NULL
at higher aggregation levels. Three metrics: ``num_graduates`` (regular
high-school graduates), ``num_hope_eligible`` (subset meeting HOPE academic
eligibility), ``hope_eligible_rate`` (the share, bronze 0-100 divided by 100
onto the 0-1 proportion scale per §4).

Design decisions (from bronze-data-structure.md, re-verified against bronze):

- **Seven schema eras, one tidy gold shape.** Era 1 (2023-2025) adds
  ``#RPT_NAME`` + explicit ``DETAIL_LVL_DESC``; Era 2 (2009, 2011-2022) is
  the LONG_SCHOOL_YEAR schema with ``ALL`` sentinels marking rollup rows;
  Era 3 (2010), Era 5 (2007), Era 6 (2006), and Era 7 (2004-2005) ship a
  composite ``{district}:{school}`` key under four different column-name
  spellings; Era 4 (2008) is the Report Card multi-sheet export. Era
  detection is by column signature (Era 1 listed before Era 2 because its
  signature is a strict superset; Eras 5/7 are disambiguated by the
  graduate-count column name).
- **Year derivation.** Filename year is canonical for every era. Eras 1-2
  carry LONG_SCHOOL_YEAR (``YYYY-YY``); its ending year is asserted equal to
  the filename year (raises on drift). Era 4's constant ``Data Year`` column
  is likewise asserted. The 2005 file reuses the stale header ``Number of
  2004 Graduates`` — a label artifact only; per-school values differ from
  the 2004 file, so the data is the spring-2005 cohort (ETL note 2).
- **2005 file is a mislabeled XLS.** Despite the ``.csv`` extension it is an
  OLE binary; ``read_bronze_file`` detects the real format via magic bytes.
- **TFS suppression → NULL.** Modern eras (2009, 2011-2025) censor cells
  with the literal ``TFS`` (Too Few Students; the 2009 source SQL applies it
  when graduates <= 9). ``read_bronze_file`` nulls it at read time;
  ``strict=False`` casts are a second net. NULL has a second bronze cause in
  Era 2: genuinely blank cells — values GOSA left unreported (verified: 2014
  and 2020 contain zero ``TFS`` yet carry 12-37 truly empty metric cells per
  column; other Era 2 years mix both causes). Both arrive as NULL through
  the reader and are indistinguishable in gold. Verified co-null structure
  across all 13,092 bronze rows: num_graduates NULL always implies the
  other two metrics NULL (303 fully-null rows; partial censoring affects
  only num_hope_eligible and/or the rate — 269 + 280 + 1 rows) — pinned by
  the ``suppression_nulls_graduates_last`` quality check. Pre-2008 + 2010
  files have no suppression at all; their zeros are real zeros.
- **2004 quirks (Era 7).** (a) One trailing junk/footer row (NUL-padded
  ``SYSSCHOOLID``, all other fields null) is dropped and manifest-recorded.
  (b) Eight school codes carry a trailing ``x`` (e.g. ``644:775x``), each
  with a canonical same-named sibling row (verified); they are separately
  tallied sub-groups of the same school, so the ``x`` is stripped and the 8
  colliding pairs are summed (rate recomputed as eligible/graduates for the
  8 merged rows ONLY — the 338 singleton schools keep the bronze published
  1-decimal rate; recomputing those would silently replace published
  values). (c) Bronze has no district rollups (school + state only), so
  district aggregates for 2004's 174 districts are derived by summing school
  rows (rate = sum(eligible)/sum(graduates), a graduate-weighted mean).
  (d) Known bronze artifact: the official 2004 state row (68,163 graduates /
  42,233 eligible) exceeds the itemized school-row sums (68,029 / 42,146) by
  ~0.2%; both are preserved as published — user rollups from schools or
  districts to state run ~0.2% short for 2004 only.
- **2008 (Era 4) is school-level-only bronze.** The ``System Level`` and
  ``State Level`` sheets are exact pre-aggregations of the ``School Level``
  sheet (state: 31,443 / 81,569 / 38.5477% — verified), so only ``School
  Level`` is read and district + state aggregates are derived, keeping era
  handling uniform. Of the 5 rows with null ``School ID``: 4 carry a valid
  ``System ID`` (alternative campuses / evening schools) — they are excluded
  from the schools fact (no key) but their counts are folded into the
  district + state aggregates (manifest: reclassified); 1 row (RENAISSANCE
  ACADEMY, 28 graduates / 0 eligible) is fully orphaned (null System ID,
  School ID, System Name) and is excluded everywhere — matching the bronze
  State Level total, which also excludes it (manifest: filtered).
- **2008 duplicate school key.** Bronze publishes two distinct rows under
  key 721/2574 (WESTSIDE HIGH SCHOOL, 241/61 + WESTSIDE COMPREHENSIVE HIGH
  SCHOOL, 140/30). Both carry real students; they are summed (not deduped).
  The merge regroups all 2008 school rows and recomputes
  ``hope_eligible_rate = eligible/graduates`` for every 2008 school row.
  This is semantically a no-op for the singletons: bronze 2008 ``Percent
  Eligible`` is itself the full-precision ratio (measured
  max |bronze/100 - e/g| ~ 1e-15, pure float ulp noise on 60 of 381 rows),
  unlike the 1-decimal-rounded pre-2008 years — and it keeps the merged
  Westside row and the derived aggregates arithmetically consistent.
- **Composite-key splitting (Eras 3/5/6/7).** ``{district}:{school}`` splits
  on the first ``:``; ``ALL`` on either side is a rollup sentinel that
  becomes NULL, then detail level derives from the NULL pattern (state =
  both NULL; district = school NULL; school = both present).
- **ID formatting.** ``district_code`` zfill(3) (7-digit charter /
  state-school codes such as 7820412 appear from late Era 2 onward and pass
  through unchanged); ``school_code`` zfill(4) (bronze mixes unpadded
  3/4-digit and zero-padded 4-digit across eras and years — including
  *within* the 2008 file, whose School ID cells are mixed numeric/text).
- **Series break 2006 -> 2007 (real, preserved).** State percent eligible
  drops from ~62% (2004-2006) to ~38% in 2007 (37-39% through 2010), then
  rises to about 50% in 2021-2025 (2025: 50.05%). Starting with the class of
  2007 the Georgia Student Finance Commission began computing each student's
  HOPE GPA directly from electronic transcripts instead of the
  school-reported GPA. Documented, not "fixed"; declared as a
  ``series_breaks`` entry at 2007 for hope_eligible_rate and
  num_hope_eligible (state 45,731 -> 29,617 eligible while graduates rise
  74,059 -> 77,737; num_graduates keeps its basis).
- **2025 charter keying (Era 1; structure doc ETL note 20).** Every file
  2010-2024 keys each state / commission charter under its own 7-digit
  "district" code (parent + school code: 782 + 0108 -> 7820108) with one
  SCHOOL row and one DISTRICT row carrying identical figures. The 2025 file
  instead keys three charters under the 3-digit parent code (782/0108
  Mountain Education, 783/0103 CCAT, 783/0210 Pataula) and publishes two
  parent DISTRICT rows (782 = its one school; 783 = its two schools summed)
  in place of their 7-digit DISTRICT rows. The other 2025 GOEWS files
  (attendance, SAT, ACT, graduation rate, HS completers) key the same three
  schools 7820108 / 7830103 / 7830210. ``_rekey_parent_coded_charters``
  restores the 2010-2024 shape: SCHOOL rows get ``district_code = parent +
  school_code``; the parent DISTRICT rows are dropped after asserting each
  equals the sum of its re-keyed schools (334/57; 65/44) and one DISTRICT
  row per charter is emitted carrying that school's three published
  metrics. It raises on any collision with a row already in the file and is
  a no-op for 2023-2024 (no parent-coded rows). Manifest: two reclassified
  events. 782/783 never appear as fact keys in any year — pinned by the
  ``no_rows_keyed_under_charter_parent_codes`` and
  ``seven_digit_districts_mirror_their_single_school`` quality checks. The
  state schools (799) are deliberately NOT re-keyed (ETL note 21): each
  flips between 799/18xx and 799xxxx/18xx across 2011-2025 on its own
  schedule, 799 "State Schools" is a real published multi-school district
  entity, and each year stays as published.
- **No demographic column.** No era publishes any demographic breakdown —
  every row is the all-students total, so the column is omitted per §5.
- **No §4b masks.** All values are physically possible: counts are
  non-negative, every bronze rate reconciles with eligible/graduates within
  0.0005 on the 0-1 scale (max measured deviation; 1-decimal bronze
  rounding), and eligible never exceeds graduates (0 violations measured
  across all 22 files).
- **Dedup tie-break.** After the era-internal merges above, the natural key
  is unique across all 22 files (verified: the only bronze duplicate keys
  are the 8 2004 trailing-x pairs and the 2008 Westside pair, both summed
  before the global guard; the 2025 charter re-keying refuses to create a
  duplicate). ``sort_col="num_graduates"`` remains as the documented
  defensive net — prefer the row with the larger populated cohort over a
  hypothetical placeholder twin.
"""

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME, SOURCE_TAGS, SOURCE_URL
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

TOPIC = "hope_eligible_graduates"
BRONZE_DIR = Path("data/bronze/education/gosa/hope_eligible_graduates")
GOLD_DIR = Path("data/gold/education/hope_eligible_graduates")

# Rollup sentinel used by every era's geography codes (state rows set the
# district code to ALL; state + district rows set the school code to ALL).
BRONZE_ALL_SENTINEL = "ALL"

# Era 1's explicit detail-level labels -> gold detail_level values.
DETAIL_LEVEL_MAP: dict[str, str] = {
    "STATE": "state",
    "DISTRICT": "district",
    "SCHOOL": "school",
}

# Charter umbrella ("parent") district codes: State Charter Schools (782) and
# State Commission Charter Schools (783). Every file 2010-2024 keys each of
# their charters under its own 7-digit code (parent + 4-digit school code);
# all 137 seven-digit district-years 2010-2024 are single-school "districts"
# whose DISTRICT row equals the SCHOOL row on all three metrics, and 782/783
# never appear as fact keys. The 2025 file alone keys three charters under
# the parent code (782/0108, 783/0103, 783/0210) — the other 2025 GOEWS
# files (attendance, SAT, ACT, graduation rate, HS completers) key them
# 7820108 / 7830103 / 7830210 — so _rekey_parent_coded_charters restores the
# 7-digit keying (structure doc ETL note 20). 799 (state schools) is NOT
# listed: it is a published multi-school district entity (ETL note 21).
CHARTER_PARENT_CODES: tuple[str, ...] = ("782", "783")

# Era-detection signatures, most-specific first (detect_era_by_columns
# returns the first signature fully present). Era 1's column set is a strict
# superset of Era 2's, so Era 1 must be listed first. Eras 5 and 7 share the
# SYSSCHOOLID + SchoolNme pair and are disambiguated by the graduate-count
# column name (each file carries exactly one of the two spellings).
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_1_2023_2025_detail_lvl_desc": [
        "#RPT_NAME",
        "DETAIL_LVL_DESC",
        "LONG_SCHOOL_YEAR",
        "SCHOOL_DISTRCT_CD",
        "INSTN_NUMBER",
        "NUMBER_OF_GRADUATES",
        "HOPE_ELIGIBLE",
        "HOPE_ELIGIBLE_PCT",
    ],
    "era_2_2009_2011_2022_long_school_year": [
        "LONG_SCHOOL_YEAR",
        "SCHOOL_DISTRCT_CD",
        "INSTN_NUMBER",
        "NUMBER_OF_GRADUATES",
        "HOPE_ELIGIBLE",
        "HOPE_ELIGIBLE_PCT",
    ],
    "era_3_2010_sysschoolid": [
        "Sysschoolid",
        "System/School Name",
        "Number of Graduates",
        "Number Eligible",
        "Percent Eligible",
    ],
    "era_4_2008_report_card": [
        "Data Year",
        "System ID",
        "School ID",
        "# Eligible for HOPE 2008",
        "Number of Regular Graduates - Report Card",
        "Percent Eligible",
    ],
    "era_5_2007_sysschoolid_uppercase": [
        "SYSSCHOOLID",
        "SchoolNme",
        "Number of Graduates",
        "Number Eligible",
        "Percent Eligible",
    ],
    "era_6_2006_sysschoolid_titlecase": [
        "SysSchoolID",
        "School Name",
        "Number of Graduates",
        "Number Eligible",
        "Percent Eligible",
    ],
    "era_7_2004_2005_stale_header": [
        "SYSSCHOOLID",
        "SchoolNme",
        "Number of 2004 Graduates",
        "Number Eligible",
        "Percent Eligible",
    ],
}

# Gold fact column order. detail_level is carried through dedup /
# geography-nulling / export-splitting, then dropped by export_to_parquet().
# No demographic column — no era has demographic breakdowns (§5).
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "num_graduates",
    "num_hope_eligible",
    "hope_eligible_rate",
    "detail_level",
]

# Counts use Int64 — the state rollup exceeds 100K graduates by 2022.
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "num_graduates": pl.Int64,
    "num_hope_eligible": pl.Int64,
    "hope_eligible_rate": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS: list[str] = [
    "num_graduates",
    "num_hope_eligible",
    "hope_eligible_rate",
]

# The contract grain. detail_level is deliberately excluded: uniqueness must
# hold ACROSS detail levels (a district row and a school row may never share
# the same NULL-pattern key tuple).
NATURAL_KEYS: list[str] = ["year", "district_code", "school_code"]


# =============================================================================
# Shared helpers
# =============================================================================


def _format_geography_codes(
    df: pl.DataFrame, district_raw_col: str, school_raw_col: str
) -> pl.DataFrame:
    """Null the ALL rollup sentinels and zero-pad both geography codes.

    district_code: zfill(3) pads the standard 3-digit codes; 7-digit charter
    / state-school codes (e.g. 7820412, present from late Era 2 onward) pass
    through unchanged. school_code: zfill(4) normalizes the unpadded 3/4-digit
    spellings that several eras (and individual 2008 cells) ship.
    """
    return df.with_columns(
        pl.when(pl.col(district_raw_col) == BRONZE_ALL_SENTINEL)
        .then(None)
        .otherwise(pl.col(district_raw_col).str.zfill(3))
        .alias("district_code"),
        pl.when(pl.col(school_raw_col) == BRONZE_ALL_SENTINEL)
        .then(None)
        .otherwise(pl.col(school_raw_col).str.zfill(4))
        .alias("school_code"),
    ).drop([district_raw_col, school_raw_col])


def _derive_detail_level_from_sentinels(df: pl.DataFrame) -> pl.DataFrame:
    """Derive detail_level from the geography NULL pattern (post-nulling).

    Both codes NULL -> state; school NULL only -> district; else school.
    Used by every era except Era 1 (explicit DETAIL_LVL_DESC) and Era 4
    (school-level-only bronze; aggregate rows are derived, not classified).
    """
    return df.with_columns(
        pl.when(pl.col("district_code").is_null() & pl.col("school_code").is_null())
        .then(pl.lit("state"))
        .when(pl.col("school_code").is_null())
        .then(pl.lit("district"))
        .otherwise(pl.lit("school"))
        .alias("detail_level")
    )


def _cast_metrics(
    df: pl.DataFrame, graduate_col: str, eligible_col: str, pct_col: str
) -> pl.DataFrame:
    """Cast the three metrics to gold dtypes; scale percent from 0-100 to 0-1.

    All bronze columns arrive as Utf8 (infer_schema_length=0 / dtype=str
    reads); TFS suppression markers were already nulled by read_bronze_file,
    and strict=False nulls any residual non-numeric string instead of
    raising.
    """
    return df.with_columns(
        pl.col(graduate_col).cast(pl.Int64, strict=False).alias("num_graduates"),
        pl.col(eligible_col).cast(pl.Int64, strict=False).alias("num_hope_eligible"),
        # Bronze percent is 0-100 in every era (structure-doc ETL note 16);
        # gold convention is the 0-1 proportion scale (§4).
        (pl.col(pct_col).cast(pl.Float64, strict=False) / 100.0).alias(
            "hope_eligible_rate"
        ),
    ).drop([graduate_col, eligible_col, pct_col])


def _split_composite_key(df: pl.DataFrame, key_col: str) -> pl.DataFrame:
    """Split a ``{district}:{school}`` composite key into raw code columns.

    Splits at the first ``:`` only (no school code contains a colon, but
    n=1 keeps the parse well-defined if one ever did). The raw halves still
    carry the ALL sentinels for _format_geography_codes to null.
    """
    return (
        df.with_columns(
            pl.col(key_col)
            .str.split_exact(":", n=1)
            .struct.rename_fields(["district_code_raw", "school_code_raw"])
            .alias("_split")
        )
        .unnest("_split")
        .drop(key_col)
    )


def _derive_aggregates(
    school_df: pl.DataFrame, year: int, include_state: bool
) -> pl.DataFrame:
    """Derive district (and optionally state) aggregate rows from school rows.

    Used where bronze omits the rollups: Era 4 / 2008 (district + state) and
    Era 7 / 2004 (district only — bronze has school + state). Counts are
    summed; the rate is the graduate-weighted mean sum(eligible) /
    sum(graduates) — NULL when the graduate sum is not positive — which
    matches how GOSA's own pre-aggregated 2008 sheets are computed.
    """
    district_agg = (
        school_df.group_by("district_code")
        .agg(
            pl.col("num_graduates").sum(),
            pl.col("num_hope_eligible").sum(),
        )
        .with_columns(
            pl.when(pl.col("num_graduates") > 0)
            .then(pl.col("num_hope_eligible") / pl.col("num_graduates"))
            .otherwise(None)
            .alias("hope_eligible_rate"),
            pl.lit(None).cast(pl.Utf8).alias("school_code"),
            pl.lit(year).cast(pl.Int32).alias("year"),
            pl.lit("district").alias("detail_level"),
        )
    )
    logger.info(
        "Year %d: derived %d district aggregate rows", year, district_agg.height
    )
    aggregates = [district_agg.select(STANDARD_COLUMNS)]

    if include_state:
        state_agg = school_df.select(
            pl.col("num_graduates").sum(),
            pl.col("num_hope_eligible").sum(),
        ).with_columns(
            pl.when(pl.col("num_graduates") > 0)
            .then(pl.col("num_hope_eligible") / pl.col("num_graduates"))
            .otherwise(None)
            .alias("hope_eligible_rate"),
            pl.lit(None).cast(pl.Utf8).alias("district_code"),
            pl.lit(None).cast(pl.Utf8).alias("school_code"),
            pl.lit(year).cast(pl.Int32).alias("year"),
            pl.lit("state").alias("detail_level"),
        )
        logger.info("Year %d: derived 1 state aggregate row", year)
        aggregates.append(state_agg.select(STANDARD_COLUMNS))

    return pl.concat(aggregates)


def _assert_in_file_year(path_name: str, in_file_year: int, filename_year: int) -> None:
    """Raise when an in-file year column disagrees with the filename year."""
    if in_file_year != filename_year:
        raise ValueError(
            f"{path_name}: in-file year {in_file_year} != filename year "
            f"{filename_year} — source drift, refusing to guess."
        )


# =============================================================================
# Era transforms
# =============================================================================


def _assert_parent_rows_equal_school_sums(
    parent_districts: pl.DataFrame, parent_schools: pl.DataFrame, year: int
) -> None:
    """Raise unless each parent DISTRICT row is exactly its schools' sum.

    This is the evidence that dropping the parent rows loses nothing and that
    the per-charter rows emitted in their place count no one twice. Per
    count metric, a parent row passes when its schools are all published and
    it equals their sum, or (null-aware, single-school parent) when it and
    its one school are both suppressed. Anything else — a missing parent row,
    a parent row with no schools, a suppressed school under a multi-school
    parent — cannot be reconciled and raises rather than guessing.
    """
    schools_by_parent = parent_schools.group_by("district_code").agg(
        pl.len().alias("n_schools"),
        pl.col("num_graduates").sum().alias("school_sum_graduates"),
        pl.col("num_graduates").null_count().alias("school_nulls_graduates"),
        pl.col("num_hope_eligible").sum().alias("school_sum_eligible"),
        pl.col("num_hope_eligible").null_count().alias("school_nulls_eligible"),
    )
    paired = parent_districts.select(
        "district_code",
        pl.col("num_graduates").alias("parent_graduates"),
        pl.col("num_hope_eligible").alias("parent_eligible"),
        pl.lit(True).alias("has_parent_row"),
    ).join(schools_by_parent, on="district_code", how="full", coalesce=True)

    def _reconciles(metric: str) -> pl.Expr:
        parent = pl.col(f"parent_{metric}")
        nulls = pl.col(f"school_nulls_{metric}")
        all_published = (nulls == 0) & parent.is_not_null()
        both_suppressed = (pl.col("n_schools") == 1) & (nulls == 1) & parent.is_null()
        return (all_published & (parent == pl.col(f"school_sum_{metric}"))) | (
            both_suppressed
        )

    unreconciled = paired.filter(
        ~(
            pl.col("has_parent_row").fill_null(False)
            & pl.col("n_schools").is_not_null()
            & _reconciles("graduates").fill_null(False)
            & _reconciles("eligible").fill_null(False)
        )
    )
    if not unreconciled.is_empty():
        raise ValueError(
            f"Year {year}: parent-coded charter DISTRICT rows do not reconcile "
            f"with their re-keyed SCHOOL rows — refusing to re-key: "
            f"{unreconciled.to_dicts()}"
        )


def _rekey_parent_coded_charters(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Re-key charter rows published under a parent code (2025) to 7 digits.

    See CHARTER_PARENT_CODES and the module docstring for the evidence.
    SCHOOL rows under 782/783 get ``district_code = parent + school_code``;
    the parent DISTRICT rows are dropped (after
    _assert_parent_rows_equal_school_sums) and replaced by one DISTRICT row
    per re-keyed charter carrying that school's three published metrics —
    the 2010-2024 shape (single-school "district", DISTRICT == SCHOOL).
    Raises when a re-keyed key already exists in the file. No-op when the
    file has no parent-coded rows (2023, 2024).
    """
    # fill_null: the state row's NULL district_code must count as "not a
    # parent", otherwise ~is_parent is NULL and the filter drops it.
    is_parent = pl.col("district_code").is_in(CHARTER_PARENT_CODES).fill_null(False)
    parent_schools = df.filter(is_parent & (pl.col("detail_level") == "school"))
    parent_districts = df.filter(is_parent & (pl.col("detail_level") == "district"))
    if parent_schools.is_empty() and parent_districts.is_empty():
        return df
    rest = df.filter(~is_parent)

    _assert_parent_rows_equal_school_sums(parent_districts, parent_schools, year)

    rekeyed_schools = parent_schools.with_columns(
        (pl.col("district_code") + pl.col("school_code")).alias("district_code")
    )
    per_charter_districts = rekeyed_schools.with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("school_code"),
        pl.lit("district").alias("detail_level"),
    )

    # Refuse to merge into an entity the file already publishes under the
    # 7-digit code — that would be a double count, not a re-key.
    new_codes = rekeyed_schools["district_code"].to_list()
    clashes = rest.filter(
        pl.col("district_code").is_in(new_codes)
        & pl.col("detail_level").is_in(["school", "district"])
    )
    bad_codes = [code for code in new_codes if len(code) != 7]
    if not clashes.is_empty() or bad_codes:
        raise ValueError(
            f"Year {year}: re-keying parent-coded charters would collide with "
            f"rows already in the file ({clashes.to_dicts()}) or produce "
            f"non-7-digit codes ({bad_codes}) — refusing to re-key."
        )

    # Human-readable key mapping for the log + manifest reason (<= a few rows).
    rekey_pairs = ", ".join(
        f"{p}/{s} -> {p}{s}"
        for p, s in parent_schools.select("district_code", "school_code")
        .sort("district_code", "school_code")
        .iter_rows()
    )
    parent_codes = ", ".join(sorted(parent_districts["district_code"].to_list()))
    logger.info(
        "Year %d: re-keyed %d parent-coded charter school row(s) (%s); replaced "
        "parent DISTRICT row(s) %s with %d per-charter DISTRICT row(s)",
        year,
        rekeyed_schools.height,
        rekey_pairs,
        parent_codes,
        per_charter_districts.height,
    )
    manifest.record_reclassified(
        year,
        rekeyed_schools.height,
        "charter SCHOOL rows keyed under parent district code 782/783 re-keyed "
        f"to their 7-digit charter district code ({rekey_pairs}), the keying "
        "of 2010-2024 and of the other 2025 GOEWS files",
    )
    manifest.record_reclassified(
        year,
        parent_districts.height,
        f"parent DISTRICT rows {parent_codes} (each verified equal to the sum of "
        f"its re-keyed charter schools) replaced by {per_charter_districts.height} "
        "per-charter DISTRICT rows carrying each school's published figures",
    )
    return pl.concat([rest, rekeyed_schools, per_charter_districts])


def _transform_era1(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Era 1 (2023-2025): explicit DETAIL_LVL_DESC + #RPT_NAME columns.

    detail_level is a recode of the bronze label (recorded to the manifest);
    geography sentinels and metric handling match Era 2. The 2025 file's
    parent-coded charters are re-keyed to their 7-digit codes
    (_rekey_parent_coded_charters; a no-op for 2023-2024).
    """
    # #RPT_NAME is the constant report label; LONG_SCHOOL_YEAR was already
    # asserted against the filename year by the dispatcher; the two name
    # columns are dimension attributes.
    df = df.drop(["#RPT_NAME", "LONG_SCHOOL_YEAR", "SCHOOL_DSTRCT_NM", "INSTN_NAME"])

    # Recode the bronze level label via replace_strict so an unexpected
    # label raises instead of passing through silently.
    bronze_levels = df["DETAIL_LVL_DESC"]
    df = df.with_columns(
        pl.col("DETAIL_LVL_DESC").replace_strict(DETAIL_LEVEL_MAP).alias("detail_level")
    ).drop("DETAIL_LVL_DESC")
    manifest.record_categorical(
        column="detail_level",
        map_dict=DETAIL_LEVEL_MAP,
        bronze_series=bronze_levels,
        gold_series=df["detail_level"],
    )

    df = _format_geography_codes(df, "SCHOOL_DISTRCT_CD", "INSTN_NUMBER")
    df = _cast_metrics(df, "NUMBER_OF_GRADUATES", "HOPE_ELIGIBLE", "HOPE_ELIGIBLE_PCT")
    df = df.with_columns(pl.lit(year).cast(pl.Int32).alias("year"))
    # Runs after padding (the 7-digit code is parent + 4-digit school code)
    # and casting (the parent-row reconciliation compares numeric counts).
    df = _rekey_parent_coded_charters(df, year, manifest)
    return df.select(STANDARD_COLUMNS)


def _transform_era2(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Era 2 (2009, 2011-2022): no DETAIL_LVL_DESC — level from ALL sentinels."""
    del manifest  # No recoded categoricals — detail_level is derived.
    df = df.drop(["LONG_SCHOOL_YEAR", "SCHOOL_DSTRCT_NM", "INSTN_NAME"])
    df = _format_geography_codes(df, "SCHOOL_DISTRCT_CD", "INSTN_NUMBER")
    df = _derive_detail_level_from_sentinels(df)
    df = _cast_metrics(df, "NUMBER_OF_GRADUATES", "HOPE_ELIGIBLE", "HOPE_ELIGIBLE_PCT")
    df = df.with_columns(pl.lit(year).cast(pl.Int32).alias("year"))
    return df.select(STANDARD_COLUMNS)


def _transform_composite_key_era(
    df: pl.DataFrame,
    year: int,
    key_col: str,
    name_col: str,
    graduate_col: str,
) -> pl.DataFrame:
    """Shared body for the composite-key eras (3, 5, 6, and 7's core).

    The four eras differ only in column-name spellings: the composite key
    column, the name column, and (Era 7) the graduate-count column.
    """
    df = df.drop(name_col)
    df = _split_composite_key(df, key_col)
    df = _format_geography_codes(df, "district_code_raw", "school_code_raw")
    df = _derive_detail_level_from_sentinels(df)
    df = _cast_metrics(df, graduate_col, "Number Eligible", "Percent Eligible")
    df = df.with_columns(pl.lit(year).cast(pl.Int32).alias("year"))
    return df.select(STANDARD_COLUMNS)


def _transform_era3(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Era 3 (2010): composite ``Sysschoolid`` + ``System/School Name``."""
    del manifest
    return _transform_composite_key_era(
        df, year, "Sysschoolid", "System/School Name", "Number of Graduates"
    )


def _transform_era4_2008(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Era 4 (2008): Report Card School Level sheet; aggregates derived.

    The reader loads only the first sheet (School Level — the atomic grain);
    the pre-aggregated System Level / State Level sheets are exact rollups
    of it (verified) and are intentionally not read. Row policy (verified
    against bronze, matches the bronze State Level totals):

    - 376 school rows with valid keys -> schools fact (the two rows sharing
      key 721/2574 — Westside High + Westside Comprehensive High — are
      distinct schools whose students are summed under the shared code).
    - 4 null-School-ID rows with a valid System ID (alternative campuses /
      evening schools; 226 graduates / 42 eligible) -> folded into district
      + state aggregates only (manifest: reclassified).
    - 1 fully orphaned row (RENAISSANCE ACADEMY: null System ID, School ID,
      System Name; 28 graduates / 0 eligible) -> excluded everywhere, as
      the bronze State Level sheet itself does (manifest: filtered).
    """
    # The in-file year columns are constant 2008; assert rather than trust.
    data_year = int(float(df["Data Year"].drop_nulls()[0]))
    _assert_in_file_year("hope_eligible_graduates_2008.xls", data_year, year)

    # Constants + dimension-attribute name columns.
    df = df.drop(
        [
            "Data Year",
            "Report Card Year",
            "Data Type",
            "Report Card Section",
            "System Name",
            "School Name",
        ]
    )

    # NULL ids must survive formatting (no ALL sentinels in this era).
    df = df.with_columns(
        pl.when(pl.col("System ID").is_null())
        .then(None)
        .otherwise(pl.col("System ID").str.zfill(3))
        .alias("district_code"),
        pl.when(pl.col("School ID").is_null())
        .then(None)
        .otherwise(pl.col("School ID").str.zfill(4))
        .alias("school_code"),
    ).drop(["System ID", "School ID"])

    df = _cast_metrics(
        df,
        "Number of Regular Graduates - Report Card",
        "# Eligible for HOPE 2008",
        "Percent Eligible",
    )
    df = df.with_columns(pl.lit(year).cast(pl.Int32).alias("year"))

    # --- Partition by id completeness --------------------------------
    school_rows = df.filter(pl.col("school_code").is_not_null())
    fold_rows = df.filter(
        pl.col("school_code").is_null() & pl.col("district_code").is_not_null()
    )
    orphan_rows = df.filter(
        pl.col("school_code").is_null() & pl.col("district_code").is_null()
    )
    if fold_rows.height > 0:
        manifest.record_reclassified(
            year,
            fold_rows.height,
            "null school_code rows with valid district folded into district/state "
            "aggregates only (alternative campuses without a school code)",
        )
    if orphan_rows.height > 0:
        manifest.record_filtered(
            year,
            orphan_rows.height,
            "fully_orphaned_null_id_row_excluded_from_all_levels",
        )
        logger.warning(
            "Year %d: dropping %d fully-orphaned row(s) (null district AND "
            "school id) — excluded from every aggregate, matching the bronze "
            "State Level sheet",
            year,
            orphan_rows.height,
        )

    # --- Sum the duplicate school key, recompute rate -----------------
    # Two real schools share key 721/2574; their cohorts are summed. The
    # group_by covers ALL school rows and recomputes the rate as e/g, which
    # is exact for singletons too: 2008 bronze Percent Eligible IS the
    # full-precision ratio (max |bronze/100 - e/g| ~ 1e-15 ulp noise), so no
    # published value changes — and the merged row + derived aggregates stay
    # arithmetically consistent.
    dup_groups = school_rows.group_by(NATURAL_KEYS).len().filter(pl.col("len") > 1)
    if dup_groups.height > 0:
        merged_away = int(dup_groups["len"].sum()) - dup_groups.height
        logger.info(
            "Year %d: summing %d duplicate school key group(s): %s",
            year,
            dup_groups.height,
            dup_groups.select(NATURAL_KEYS).to_dicts(),
        )
        manifest.record_filtered(
            year, merged_away, "duplicate_school_key_rows_summed_not_deduped"
        )
        school_rows = (
            school_rows.group_by(NATURAL_KEYS)
            .agg(
                pl.col("num_graduates").sum(),
                pl.col("num_hope_eligible").sum(),
            )
            .with_columns(
                pl.when(pl.col("num_graduates") > 0)
                .then(pl.col("num_hope_eligible") / pl.col("num_graduates"))
                .otherwise(None)
                .alias("hope_eligible_rate")
            )
        )

    school_out = school_rows.with_columns(
        pl.lit("school").alias("detail_level")
    ).select(STANDARD_COLUMNS)

    # District + state aggregates: schools plus the 4 fold rows (Renaissance
    # excluded — bronze State Level also excludes it, totals verified equal).
    agg_source_cols = [
        "year",
        "district_code",
        "school_code",
        "num_graduates",
        "num_hope_eligible",
        "hope_eligible_rate",
    ]
    rows_for_aggregates = pl.concat(
        [school_rows.select(agg_source_cols), fold_rows.select(agg_source_cols)]
    )
    aggregates = _derive_aggregates(rows_for_aggregates, year, include_state=True)
    return pl.concat([school_out, aggregates])


def _transform_era5(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Era 5 (2007): composite ``SYSSCHOOLID`` + ``SchoolNme``."""
    del manifest
    return _transform_composite_key_era(
        df, year, "SYSSCHOOLID", "SchoolNme", "Number of Graduates"
    )


def _transform_era6(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Era 6 (2006): composite ``SysSchoolID`` + ``School Name`` (with space)."""
    del manifest
    return _transform_composite_key_era(
        df, year, "SysSchoolID", "School Name", "Number of Graduates"
    )


def _transform_era7_2004_2005(
    df: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Era 7 (2004-2005): stale ``Number of 2004 Graduates`` header.

    Both files reuse the 2004-labeled graduate column; the 2005 values are
    the spring-2005 cohort (per-school numbers differ from 2004 — verified
    in the structure doc), so the label is ignored and the filename year
    wins. 2004 additionally has a junk footer row, eight trailing-x
    sub-tally school codes, and no district rollups (see module docstring).
    """
    # Junk footer row (2004 only): NUL-padded SYSSCHOOLID, all else null.
    # Filtering on null SchoolNme covers it without touching real rows
    # (2005 has zero null names — verified).
    junk = df.filter(pl.col("SchoolNme").is_null())
    if junk.height > 0:
        logger.info("Year %d: dropping %d junk footer row(s)", year, junk.height)
        manifest.record_filtered(year, junk.height, "footer_junk_row_all_null")
        df = df.filter(pl.col("SchoolNme").is_not_null())

    # Trailing-x school codes (2004 only): eight `{code}x` rows are
    # separately tallied sub-groups of a canonical same-named sibling row
    # (verified: every stripped code has a sibling). Strip the suffix so the
    # pair collides, then sum below.
    x_count = int(df["SYSSCHOOLID"].str.contains(r"x$").sum())
    if x_count > 0:
        logger.info(
            "Year %d: stripping trailing 'x' from %d sub-tally school code(s)",
            year,
            x_count,
        )
        df = df.with_columns(pl.col("SYSSCHOOLID").str.strip_suffix("x"))

    df = _transform_composite_key_era(
        df, year, "SYSSCHOOLID", "SchoolNme", "Number of 2004 Graduates"
    )

    # Sum the collided x-pairs (2004 only). Unlike Era 4, ONLY the duplicate
    # groups are regrouped: the bronze rate here is 1-decimal rounded, so
    # recomputing it for the 338 singleton schools would silently replace
    # published values; the 8 merged rows get the exact recomputed ratio.
    school_rows = df.filter(pl.col("detail_level") == "school")
    other_rows = df.filter(pl.col("detail_level") != "school")
    dup_groups = school_rows.group_by(NATURAL_KEYS).len().filter(pl.col("len") > 1)
    if dup_groups.height > 0:
        merged_away = int(dup_groups["len"].sum()) - dup_groups.height
        logger.info(
            "Year %d: summing %d sub-tally school key pair(s) after trailing-x "
            "normalization",
            year,
            dup_groups.height,
        )
        manifest.record_filtered(
            year, merged_away, "trailing_x_subtally_rows_summed_into_canonical_school"
        )
        duplicates = school_rows.join(
            dup_groups.select(NATURAL_KEYS), on=NATURAL_KEYS, how="semi"
        )
        singletons = school_rows.join(
            dup_groups.select(NATURAL_KEYS), on=NATURAL_KEYS, how="anti"
        )
        merged = (
            duplicates.group_by(NATURAL_KEYS)
            .agg(
                pl.col("detail_level").first(),
                pl.col("num_graduates").sum(),
                pl.col("num_hope_eligible").sum(),
            )
            .with_columns(
                pl.when(pl.col("num_graduates") > 0)
                .then(pl.col("num_hope_eligible") / pl.col("num_graduates"))
                .otherwise(None)
                .alias("hope_eligible_rate")
            )
            .select(STANDARD_COLUMNS)
        )
        school_rows = pl.concat([singletons, merged])
        df = pl.concat([other_rows, school_rows])

    # 2004 ships no district rollup rows (school + state only) — derive the
    # district level from the merged school rows so every year carries all
    # three detail levels. (2005 ships its own rollups; no-op there.)
    has_district_rows = df.filter(pl.col("detail_level") == "district").height > 0
    if not has_district_rows:
        district_agg = _derive_aggregates(
            df.filter(pl.col("detail_level") == "school"), year, include_state=False
        )
        df = pl.concat([df, district_agg])

    return df


# Era name -> transform function (dispatch table).
_ERA_TRANSFORMS = {
    "era_1_2023_2025_detail_lvl_desc": _transform_era1,
    "era_2_2009_2011_2022_long_school_year": _transform_era2,
    "era_3_2010_sysschoolid": _transform_era3,
    "era_4_2008_report_card": _transform_era4_2008,
    "era_5_2007_sysschoolid_uppercase": _transform_era5,
    "era_6_2006_sysschoolid_titlecase": _transform_era6,
    "era_7_2004_2005_stale_header": _transform_era7_2004_2005,
}


# =============================================================================
# File dispatcher
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame | None:
    """Read one bronze file, detect its era, cross-check the year, and route.

    All columns are read as Utf8 (infer_schema_length=0 for CSV; the shared
    XLS reader is all-string by construction) so suppression markers and the
    ALL sentinels survive until explicit casting (§4.3b).
    """
    year = extract_year_from_filename(path.name)
    if year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")

    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])

    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        raise ValueError(f"{path.name}: no era signature matched {sorted(df.columns)}")

    # Eras 1-2 carry LONG_SCHOOL_YEAR (`YYYY-YY`); assert its ending year
    # equals the filename year so a misnamed file fails loudly (ETL note 4).
    if "LONG_SCHOOL_YEAR" in df.columns:
        in_file = parse_school_year(df["LONG_SCHOOL_YEAR"].drop_nulls()[0])
        _assert_in_file_year(path.name, in_file, year)

    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)

    if df.height == 0:
        logger.warning("Year %d: bronze file %s is empty, skipping", year, path.name)
        return None

    logger.info(
        "Processing %s (year=%d, era=%s, rows=%d)", path.name, year, era, df.height
    )
    return _ERA_TRANSFORMS[era](df, year, manifest)


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for hope_eligible_graduates."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform all 22 bronze files (read-loss accounted per file).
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

    # 3. Collision guard BEFORE dedup: after the era-internal sums (2004
    # trailing-x pairs, 2008 Westside pair) the natural key is unique across
    # all files — any collision here is a routing/aggregation bug.
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: no duplicates expected (each file covers one year; verified
    # unique post-merge). Defensive net only — prefer the row with the larger
    # populated graduating cohort over a null/placeholder twin.
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code"],
        district_keys=["year", "district_code"],
        state_keys=["year"],
        sort_col="num_graduates",
    )

    # 4. Geography nulling (shared domain rules — idempotent here: every era
    # already nulls its sentinels; transform and validator share one rule
    # source). No §4b masks: all values are physically possible (see module
    # docstring).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # NULL-rate spikes are expected in the TFS years (2009, 2011-2025
    # suppress small cohorts) vs the suppression-free 2004-2008 + 2010 —
    # informational.
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning(
            "NULL-rate spikes (expected — TFS years): %s", spike_result.details
        )
    validate_output(combined, required_non_null=["year", "detail_level"])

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
            "Governor's Office of Education and Workforce Strategy (GOEWS, "
            "formerly GOSA) HOPE "
            "Eligibility dataset. For every Georgia public high school, "
            "school district, and the state as a whole, reports the number "
            "of graduating seniors who met the academic eligibility "
            "criteria for Georgia's HOPE scholarship program. Three "
            "metrics: num_graduates (regular graduates), "
            "num_hope_eligible (subset that met HOPE academic "
            "eligibility), and hope_eligible_rate (the share that met "
            "eligibility, on a 0-1 decimal scale). Coverage: spring 2004 "
            "through spring 2025 (22 files; filename year = spring "
            "graduation year). No demographic / gender / race breakdowns — "
            "every row is the all-students total. There is a substantive "
            "series break between 2006 and 2007: state-level percent "
            "eligible drops from ~62%% (2004-2006) to ~38%% in 2007; it "
            "has since risen to about 50%% (2021-2025). This "
            "reflects a real methodology change in HOPE eligibility "
            "determination, not a data-processing artifact: beginning with "
            "the high school graduating class of 2007, the Georgia Student "
            "Finance Commission (GSFC) began computing each student's HOPE "
            "GPA directly from electronic high-school transcript data (the "
            "GSFC-calculated HOPE GPA) rather than relying on the "
            "school-reported GPA used previously. The break is preserved "
            "as published, not 'fixed'. Treat 2004-2006 and 2007-2025 as "
            "separate eras when comparing percentages."
        ),
        title="HOPE-Eligible Graduates",
        summary=(
            "Georgia high school graduates who met the academic eligibility "
            "criteria for the HOPE scholarship, by school, district, and "
            "state, 2004-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Spring graduation year (e.g., 2024 = spring-2024 "
                    "graduating class, 2023-2024 school year). For Era 1 "
                    "and Era 2 files the filename year is cross-checked "
                    "against the LONG_SCHOOL_YEAR column's ending year and "
                    "must match."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "601",
                "description": (
                    "3-digit GOSA district code (zero-padded). 7-digit "
                    "charter / state-school codes pass through unchanged "
                    "(e.g., 7820412); each is a single-school 'district' "
                    "whose district row equals its school row. In 2025 the "
                    "source keyed three charters under the 3-digit parent "
                    "code (782/0108, 783/0103, 783/0210); they are re-keyed "
                    "to their 7-digit codes (7820108, 7830103, 7830210) used "
                    "in every earlier year, so 782 and 783 never appear "
                    "here. State schools (799) are kept as published, which "
                    "switches between 799 and 799xxxx across years. NULL for "
                    "state-level aggregate rows. FK to districts dimension."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0103",
                "description": (
                    "4-digit GOSA school code (zero-padded). NULL for "
                    "district- and state-level aggregate rows. FK to "
                    "schools dimension (composite PK with district_code). "
                    "Bronze padding is inconsistent across eras (the "
                    "composite-key eras ship unpadded 3-digit codes; Era 2 "
                    "mixes by year; 2008 mixes within the file); the "
                    "transform normalizes to 4 digits via zfill."
                ),
            },
            {
                "name": "num_graduates",
                "metric_component": "denominator",
                "type": "int64",
                "unit": "count",
                "example": 335,
                "description": (
                    "Number of regular high-school graduates in the cohort. "
                    "NULL for two distinct bronze reasons. (1) TFS "
                    "suppression (Too Few Students; the 2009 source SQL "
                    "applies it when graduates <= 9) — present in this "
                    "column only in 2009 and 2021-2025. (2) A genuinely "
                    "blank cell — a value GOSA left unreported; this is the "
                    "only cause of NULL graduate counts in 2011-2020 (9-24 "
                    "cells per year), and a blank cell implies nothing about "
                    "cohort size. The 2004-2008 and 2010 files have no "
                    "suppression, so their values are uncensored."
                ),
            },
            {
                "name": "num_hope_eligible",
                "metric_component": "numerator",
                "type": "int64",
                "unit": "count",
                "example": 170,
                "description": (
                    "Number of graduates in this cohort who met HOPE "
                    "academic eligibility (GPA + required-course "
                    "requirements). NULL when TFS-suppressed (2009, "
                    "2011-2013, 2015-2019, 2021-2025) or when the bronze "
                    "cell is genuinely blank (2011-2020; see the "
                    "num_graduates description). May be 0 (e.g., school "
                    "676/0300 in 2007 had 56 graduates and 0 HOPE-eligible "
                    "— a real zero, not suppression). Never "
                    "exceeds num_graduates (enforced by a quality check; 0 "
                    "violations in bronze)."
                ),
            },
            {
                "name": "hope_eligible_rate",
                "key_metric": True,
                "type": "float64",
                "unit": "proportion",
                "example": 0.5075,
                "short_description": (
                    "Share of graduates that met HOPE academic eligibility, "
                    "on a 0-1 scale; NULL when suppressed (too few students)."
                ),
                "description": (
                    "Share of graduates that met HOPE academic eligibility, "
                    "on a 0-1 decimal scale (bronze 0-100 divided by 100). "
                    "NULL when TFS-suppressed or genuinely blank in bronze "
                    "(see the num_graduates description). For derived "
                    "district + state "
                    "aggregates (2008 all levels above school; 2004 "
                    "district level) and bronze rows merged under one "
                    "school code (the 2004 trailing-x pairs, the 2008 "
                    "Westside pair), this is computed as "
                    "num_hope_eligible / num_graduates — a "
                    "graduate-count weighted mean across the contributing "
                    "rows. Reconciles with the published counts within "
                    "0.005 everywhere (measured max deviation 0.0005, from "
                    "1-decimal bronze rounding)."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        tags=SOURCE_TAGS,
        # Only the eligibility side changed basis in 2007; the graduate count
        # does not break (it keeps rising), so it is left out of `metrics`.
        series_breaks=[
            {
                "year": 2007,
                "reason": (
                    "From the class of 2007 the Georgia Student Finance "
                    "Commission computes each student's HOPE GPA from "
                    "high-school transcripts instead of using the "
                    "school-reported GPA, so the state share eligible falls "
                    "from 0.617 (2006) to 0.381 (2007), and the eligible "
                    "count from 45,731 to 29,617, while graduates keep "
                    "rising (74,059 to 77,737)."
                ),
                "metrics": ["hope_eligible_rate", "num_hope_eligible"],
            }
        ],
        limitations=(
            "Suppressed cells are NULL (not zero). State rows have NULL "
            "district_code and school_code; district rows have NULL "
            "school_code. Derived-aggregate caveat: for 2008 the bronze "
            "ships only school-level rows, so all district and state "
            "aggregate rows are derived here (sum of counts, "
            "graduate-count-weighted mean for hope_eligible_rate); the "
            "derived 2008 state total matches the bronze State Level sheet "
            "exactly (Renaissance Academy, fully orphaned, is excluded by "
            "both). Four 2008 rows with no school code (alternative and "
            "evening campuses in Fayette County, Houston County and Atlanta "
            "Public Schools; 226 graduates, 42 HOPE-eligible) count only "
            "toward their district and state totals, so those three "
            "district rows exceed the sum of their school rows by 3, 7 and "
            "216 graduates. For 2004 the bronze has school + state rows but no "
            "district rollups, so the 2004 district rows are likewise "
            "derived from the school rows. A separate known 2004 bronze "
            "artifact means the official state total (68,163 graduates / "
            "42,233 eligible) is ~0.2% higher than the sum of itemized "
            "2004 school rows, so a user roll-up from schools/districts "
            "to state will be ~0.2% short for 2004 only."
        ),
        quality_checks=[
            {
                "name": "district_rows_not_below_their_school_rows",
                "description": (
                    "Containment across the stacked detail levels: a district row is "
                    "never below the sum of its visible school rows on either count "
                    "(0 violations on all 4,095 district-years). Suppression makes the "
                    "child sum a lower bound only, so the check is one-directional by "
                    "design; it guards _derive_aggregates and the geography-nulling "
                    "rules."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT d.year, d.district_code FROM "
                    "{object} d JOIN (SELECT year, district_code, SUM(num_graduates) "
                    "AS sg, SUM(num_hope_eligible) AS se FROM {object} WHERE "
                    "school_code IS NOT NULL GROUP BY 1, 2) s ON d.year = s.year AND "
                    "d.district_code = s.district_code WHERE d.school_code IS NULL AND "
                    "d.district_code IS NOT NULL AND (d.num_graduates < s.sg OR "
                    "d.num_hope_eligible < s.se)) AS bad"
                ),
                "mustBe": 0,
            },
            {
                "name": "state_row_not_below_district_sum",
                "description": (
                    "Containment one level up: the state row is never below the sum "
                    "of the visible district rows on either count (ratio "
                    "sum(districts)/state is 0.9979-1.0000 in all 22 years)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT st.year FROM {object} st "
                    "JOIN (SELECT year, SUM(num_graduates) AS sg, "
                    "SUM(num_hope_eligible) AS se FROM {object} "
                    "WHERE district_code IS NOT NULL AND school_code IS NULL "
                    "GROUP BY year) d ON d.year = st.year "
                    "WHERE st.district_code IS NULL AND st.school_code IS NULL "
                    "AND (st.num_graduates < d.sg OR st.num_hope_eligible < d.se)) "
                    "AS bad"
                ),
                "mustBe": 0,
            },
            {
                "name": "derived_aggregates_equal_component_sums",
                "description": (
                    "The transform derives the 2004 district rows from school rows "
                    "and the 2008 state row from district rows; each derived row "
                    "equals the exact sum of its components on both counts (2004: "
                    "174 district pairs; 2008: state 81,569 / 31,443)."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT (SELECT COUNT(*) FROM (SELECT d.year, d.district_code "
                    "FROM {object} d JOIN (SELECT year, district_code, "
                    "SUM(num_graduates) AS sg, SUM(num_hope_eligible) AS se "
                    "FROM {object} WHERE year = 2004 AND school_code IS NOT NULL "
                    "GROUP BY 1, 2) s ON d.year = s.year "
                    "AND d.district_code = s.district_code "
                    "WHERE d.year = 2004 AND d.school_code IS NULL "
                    "AND d.district_code IS NOT NULL "
                    "AND (d.num_graduates <> s.sg OR d.num_hope_eligible <> s.se)) "
                    "AS bad_2004) + (SELECT COUNT(*) FROM (SELECT st.year FROM "
                    "{object} st JOIN (SELECT year, SUM(num_graduates) AS sg, "
                    "SUM(num_hope_eligible) AS se FROM {object} WHERE year = 2008 "
                    "AND district_code IS NOT NULL AND school_code IS NULL "
                    "GROUP BY year) d ON d.year = st.year WHERE st.year = 2008 "
                    "AND st.district_code IS NULL AND st.school_code IS NULL "
                    "AND (st.num_graduates <> d.sg OR st.num_hope_eligible <> d.se)) "
                    "AS bad_2008)"
                ),
                "mustBe": 0,
            },
            {
                "name": "num_hope_eligible_not_exceeding_num_graduates",
                "description": (
                    "The HOPE-eligible subset (num_hope_eligible) never "
                    "exceeds the graduating cohort (num_graduates) where "
                    "both are present. Verified 0 violations across all "
                    "22 bronze files."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE num_hope_eligible IS NOT NULL "
                    "AND num_graduates IS NOT NULL "
                    "AND num_hope_eligible > num_graduates"
                ),
                "mustBe": 0,
            },
            {
                "name": "hope_eligible_rate_reconciles_with_count_over_graduates",
                "description": (
                    "Where all three metrics are present and "
                    "num_graduates > 0, the published rate equals "
                    "num_hope_eligible / num_graduates within 0.005 "
                    "(0.5pp). Measured max bronze deviation is 0.0005 — "
                    "half-ulp of the 1-decimal rounding used in 2004-2007 "
                    "and 2010; derived/merged rows are exact by "
                    "construction."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE hope_eligible_rate IS NOT NULL "
                    "AND num_hope_eligible IS NOT NULL "
                    "AND num_graduates IS NOT NULL AND num_graduates > 0 "
                    "AND ABS(hope_eligible_rate "
                    "- (CAST(num_hope_eligible AS DOUBLE) "
                    "/ num_graduates)) > 0.005"
                ),
                "mustBe": 0,
            },
            {
                "name": "suppression_nulls_graduates_last",
                "description": (
                    "Co-null structure of TFS suppression: whenever "
                    "num_graduates is NULL, num_hope_eligible and "
                    "hope_eligible_rate are NULL too (full suppression "
                    "censors all three together; partial suppression "
                    "censors only the eligible count and/or the rate, "
                    "never the graduate count alone). Verified 0 "
                    "violations across all bronze years."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE num_graduates IS NULL "
                    "AND (num_hope_eligible IS NOT NULL "
                    "OR hope_eligible_rate IS NOT NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "exactly_one_state_row_per_year",
                "description": (
                    "Structural fact: every published year carries exactly "
                    "one statewide rollup row (both geography keys NULL) — "
                    "from bronze in 21 years, derived from school rows in "
                    "2008. More or fewer means a level-classification or "
                    "aggregation bug."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM ("
                    "SELECT year FROM {object} "
                    "WHERE district_code IS NULL AND school_code IS NULL "
                    "GROUP BY year HAVING COUNT(*) <> 1"
                    ") AS bad_years"
                ),
                "mustBe": 0,
            },
            {
                "name": "seven_digit_districts_mirror_their_single_school",
                "description": (
                    "Structural fact of the charter / state-school keying: every "
                    "7-digit district code in a year has exactly one district row "
                    "and exactly one school row, the school code is the code's last "
                    "four digits, and the two rows carry identical values on all "
                    "three metrics (NULL-aware). Holds on all 150 7-digit "
                    "district-years 2010-2025 (782xxxx, 783xxxx and 799xxxx), "
                    "including the three 2025 charters re-keyed from their parent "
                    "code."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, "
                    "COUNT(*) FILTER (WHERE school_code IS NOT NULL) AS n_school, "
                    "COUNT(*) FILTER (WHERE school_code IS NULL) AS n_district, "
                    "MAX(school_code) AS sc, "
                    "MAX(CASE WHEN school_code IS NULL THEN num_graduates END) AS d_g, "
                    "MAX(CASE WHEN school_code IS NOT NULL THEN num_graduates END) "
                    "AS s_g, "
                    "MAX(CASE WHEN school_code IS NULL THEN num_hope_eligible END) "
                    "AS d_e, "
                    "MAX(CASE WHEN school_code IS NOT NULL THEN num_hope_eligible "
                    "END) AS s_e, "
                    "MAX(CASE WHEN school_code IS NULL THEN hope_eligible_rate END) "
                    "AS d_r, "
                    "MAX(CASE WHEN school_code IS NOT NULL THEN hope_eligible_rate "
                    "END) AS s_r "
                    "FROM {object} WHERE LENGTH(district_code) = 7 GROUP BY 1, 2) "
                    "AS g WHERE n_school <> 1 OR n_district <> 1 "
                    "OR sc IS DISTINCT FROM SUBSTR(district_code, 4) "
                    "OR d_g IS DISTINCT FROM s_g OR d_e IS DISTINCT FROM s_e "
                    "OR d_r IS DISTINCT FROM s_r"
                ),
                "mustBe": 0,
            },
            {
                "name": "no_rows_keyed_under_charter_parent_codes",
                "description": (
                    "The charter umbrella codes 782 and 783 are never fact keys: "
                    "every charter is keyed under its own 7-digit code. Bronze used "
                    "the parent code only in 2025 (three charters, re-keyed by the "
                    "transform); a 782/783 row here means the re-keying regressed."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE district_code IN ('782', '783')"
                ),
                "mustBe": 0,
            },
        ],
        search_aliases={
            "en": [
                "HOPE scholarship",
                "HOPE eligibility",
                "lottery scholarship",
                "college scholarship",
                "scholarship eligibility",
                "college aid eligibility",
                "qualifying seniors",
                "graduates eligible for scholarship",
            ],
            "es": [
                "beca HOPE",
                "becas universitarias",
                "beca de la lotería",
                "elegibilidad para becas",
                "ayuda universitaria",
                "graduados elegibles",
                "becas para la universidad",
                "graduación y becas",
            ],
        },
    )


if __name__ == "__main__":
    main()
