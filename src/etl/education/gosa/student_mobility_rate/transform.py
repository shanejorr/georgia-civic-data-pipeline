"""Transform bronze student_mobility_rate files into one multi-level gold table.

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — annual student
mobility (churn) rate for Georgia public schools and districts, school years
2011-12 through 2024-25. The single published metric is the mobility rate, a
churn rate: student entries plus withdrawals between the fall count date and
May 1, divided by the fall (FTE) count enrollment. It counts moves rather than
distinct students — one student who enters and leaves counts twice — so it is
not a share of students and can legitimately exceed 100%%.

**This topic merges two formerly separate GOSA download families** —
``student_mobility_rates_school`` (one row per school) and
``student_mobility_rates_district`` (one row per district) — into a single
star-schema fact table with two detail levels (``school`` / ``district``).
The two families are distinct downloads with identical metric semantics; the
only structural difference is detail level. A single transform body handles
both behind a per-family dispatch keyed on the ``_school_`` / ``_district_``
infix in each filename.

Detail levels in the merged fact table (``detail_level`` is implicit in the
parquet filename per ``src/etl/education/CLAUDE.md`` and is dropped on export):

- ``school``   — both geography keys populated (school family rows).
- ``district`` — ``district_code`` populated, ``school_code`` NULL (district
  family rows).

There is no ``state`` level — neither family publishes a statewide rollup.
Because ``detail_level`` is not a stored column, the merged quality checks
discriminate detail by the geography-key NULL pattern in the unioned table
(school ⟺ ``school_code IS NOT NULL``; district ⟺ ``school_code IS NULL``).

Design decisions (carried verbatim from the two source transforms — the merge
changes routing and the contract, never the per-file value handling):

- **One metric, ``mobility_rate`` (unit: ratio).** Bronze publishes 0-100; the
  transform divides by 100 (§4). It is a decimal ratio, NOT a bounded
  proportion (§4a): the churn methodology counts moves, not movers, so values
  above 1.0 are legitimate at high-churn facilities (alternative schools, DJJ
  sites, residential treatment centers). The bronze metric column is
  ``mobility_rate`` (2012-2020) then ``mobility`` (2021-2025) in both families,
  semantically identical; era-routed per family.
- **2025 eras carry the rate's parts, and so does gold (contract 1.1.0).**
  The 2024-25 files (District Era 5, School Era D) are column supersets of
  the 2021-2024 eras: GOEWS adds the entry/exit rates, the entry/exit/total
  churn counts and the fall FTE count, and the school file adds
  ``school_district_cd`` / ``school_id`` beside ``sys_sch``. Because the
  older era signatures would match these files too, the 2025 signatures
  (keyed on ``sch_churn`` + ``fte_count``) are listed first. The metric
  source stays ``mobility``. The parts are carried as ``num_moves``
  (``sch_churn``, the key metric's numerator), ``fte_enrollment``
  (``fte_count``, its denominator; whole numbers in bronze, so Int64 and
  ``unit: count``), ``num_entries`` / ``num_withdrawals`` (``sch_enter_churn``
  / ``sch_exit_churn``, a partition of the numerator) and ``entry_rate`` /
  ``exit_rate`` (``entryrate`` / ``exitrate`` divided by 100, ``unit:
  ratio``). They are NULL on every 2012-2024 row (never published) and
  populated on every 2025 row; the one 2025 school with an FTE count of 0
  has blank rates and published counts. Counts must parse as whole numbers
  (a hard stop otherwise). Quality checks pin the arithmetic: entries +
  withdrawals = moves, the three rates = their count over FTE within the
  published 0.1-point rounding, FTE = 0 exactly where the rates are blank,
  and each district's 2025 counts = the sums of its schools' counts. The 2025
  school file's ``school_district_cd`` / ``school_id`` are used only as a
  hard cross-check of the ``sys_sch`` split.
- **2014 district file is dropped (the school-level anomaly).** Despite the
  topic name, the district family's 2014 file publishes one row per *school*
  (2,261 rows keyed by ``sys_sch``/``school_name``) with no enrollment counts,
  so GOSA's district-level 2014 rate cannot be reconstructed. It is detected by
  signature, recorded via ``manifest.record_filtered``, and dropped from the
  district detail. The byte-identical school family 2014 file supplies 2014's
  school-level rows, so the merged table has full 2014 *school* coverage and a
  documented 2014 *district* gap.
- **District family: exactly 180 districts per year (school_code NULL).** All
  13 district-level files carry the same 180 three-digit codes (601-793), zero
  nulls, no 7-digit charter codes, no state rollup. Pinned by the
  ``district_detail_180_per_year`` quality check (scoped to district-detail
  rows so school rows do not perturb the count).
- **School family: compound ``sys_sch`` splits to the domain dimension scheme.**
    * 6/7-char codes (regular districts): district = first 3 chars, school =
      remainder zero-padded to 4 (``601103`` -> ``601``/``0103``).
    * 10-char codes prefixed ``782``/``783`` (charters): district = first 7
      chars, school = last 3 zero-padded to 4 (``7820108108`` ->
      ``7820108``/``0108``); the 3-char tail repeats the district tail.
    * Codes prefixed ``799`` (state schools): district = first 3, school =
      chars[3:7] zero-padded — covers both the 11-char 2012-2019 form
      (``79918931893`` -> ``799``/``1893``) and the bare 7-char 2020-2025 form
      (``7991893`` -> ``799``/``1893``); both split to identical keys. A shape
      guard hard-stops on any code that fits none of these patterns, and from
      2025 a second guard hard-stops unless the split equals the file's own
      ``school_district_cd`` and zero-padded ``school_id`` on every row.
- **No ``demographic`` column.** No era of either family publishes any
  breakdown — every row is implicitly all-students, so the column is omitted
  per §5.
- **No suppression (``suppressed_to_null=False``).** No TFS/``*``/N-A markers
  exist in any file of either family. The district family has zero NULLs; the
  school family has exactly five genuinely blank mobility cells — one each in
  2019, 2020, 2021, 2024, 2025 — that become true NULL via the strict=False
  cast. The 2025 blank (``714111``, GA Baptist Children's Home - Meansville
  Campus) has a fall FTE count of 0, so its rate is undefined. Both facts
  are pinned by quality checks.
- **2020 Eagle's Landing Academy outlier is PRESERVED (§4b
  extreme-but-conceivable).** sys_sch=701298 (Mitchell County) publishes
  11500.0 raw (115.0 post-divide), ~17x the next 2020 extreme (657.9). A churn
  ratio has no defined upper bound, so it is kept, flagged by the sanity
  warning on every run, and documented in the contract column.
- **2025 Dooly County Prep Academy value is PRESERVED (§4b).** sys_sch=646205
  publishes raw 1100.0 (11.0 post-divide, above SANITY_THRESHOLD): 11 entries
  over a fall FTE count of 1. Unlike the 2020 value it agrees with its own
  published counts — a tiny-denominator value, not a typo — so it is kept
  and the sanity warning lists it. No §4b masks apply to this topic.

Judgment calls (non-interactive merge):

1. ``default_detail`` is left to auto-derivation, which resolves to the finest
   level present (``schools``), matching the platform convention. Not
   overridden.
2. The cross-level "school rows sum to their district row" invariant is
   asserted for 2025 only: the school and district families are independent
   GOSA downloads whose mobility numerators (the district rate rolls up
   entry/withdrawal counts, not row-averages of the school rates) need not
   reconcile. In 2025 each of the 180 districts' churn and FTE counts equal
   the sums of its school rows exactly (``district_counts_equal_school_sums_2025``),
   so the 2025 district rate is its schools' pooled rate; no earlier year has
   counts to check, so nothing is asserted before 2025.
3. ``all_expected_years_present`` takes its upper bound from the bronze
   filenames (``EXPECTED_YEAR_MIN`` through the newest bronze year), so a
   refresh needs no edit while a bronze year that produced no gold still
   fails.

Maintainer notes on reading bronze: the era renames normalized to gold are,
district family, ``school_district_nm_hs`` (2019-2020) and ``mobility``
(2021-2025); school family, ``school_district_nm_hs`` / ``school_name_hs``
(2019-2020) and ``mobility`` (2021-2025). Name columns are dimension
attributes, never carried into the fact table. Every one of the 31,927 school
rows of 2012-2025 joins the schools and districts dimensions.
"""

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME, SOURCE_TAGS, SOURCE_URL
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

TOPIC = "student_mobility_rate"
BRONZE_DIR = Path("data/bronze/education/gosa/student_mobility_rate")
GOLD_DIR = Path("data/gold/education/student_mobility_rate")

# Gold fact column order. `detail_level` is carried through dedup /
# geography-nulling / export-splitting, then dropped by export_to_parquet().
# No `demographic` column — neither family publishes any breakdown (§5).
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "mobility_rate",
    "num_moves",
    "fte_enrollment",
    "num_entries",
    "num_withdrawals",
    "entry_rate",
    "exit_rate",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "mobility_rate": pl.Float64,
    "num_moves": pl.Int64,
    "fte_enrollment": pl.Int64,
    "num_entries": pl.Int64,
    "num_withdrawals": pl.Int64,
    "entry_rate": pl.Float64,
    "exit_rate": pl.Float64,
    "detail_level": pl.Utf8,
}

# The rate's parts, published from 2024-25 (year 2025) only: gold column ->
# bronze column. Counts are whole numbers (Int64); the two rates are 0-100 in
# bronze and divided by 100 like the mobility rate. NULL in every earlier era.
COMPONENT_COUNTS: dict[str, str] = {
    "num_moves": "sch_churn",
    "fte_enrollment": "fte_count",
    "num_entries": "sch_enter_churn",
    "num_withdrawals": "sch_exit_churn",
}
COMPONENT_RATES: dict[str, str] = {
    "entry_rate": "entryrate",
    "exit_rate": "exitrate",
}
COMPONENT_COLUMNS: list[str] = [*COMPONENT_COUNTS, *COMPONENT_RATES]

METRIC_COLUMNS: list[str] = ["mobility_rate", *COMPONENT_COLUMNS]

# First school year of the series (2011-12). The newest year is read from the
# bronze filenames each run (see all_expected_years_present).
EXPECTED_YEAR_MIN = 2012

# The first year the files publish the rate's parts (both families). The
# component quality checks pin "NULL exactly before this year".
COMPONENTS_FIRST_YEAR = 2025

NATURAL_KEYS: list[str] = ["year", "district_code", "school_code", "detail_level"]

# Post-divide sanity threshold (10.0 = 1,000%% raw). School-family values above
# it are preserved but warned about on every run — see module docstring.
SANITY_THRESHOLD = 10.0

# Every district-level bronze file carries exactly 180 districts (verified: the
# identical 3-digit code set in all 13 district-level files). A deviation is a
# red flag — warn at transform time; the district_detail_180_per_year contract
# check enforces it.
EXPECTED_DISTRICTS_PER_YEAR = 180


# =============================================================================
# Rate components (2025 eras only) — shared by both families
# =============================================================================


def _component_exprs(df: pl.DataFrame, has_components: bool, label: str) -> list:
    """The six component columns as gold expressions.

    Eras before 2025 publish none of them: NULL literals. A 2025-era file
    must carry every bronze source column (a missing one would NULL a whole
    year silently), every count must be a whole number, and no non-blank
    cell may fail to parse; any of these is a hard stop. The rates divide by
    100 onto the 0-1 ratio scale like the mobility rate (§4).
    """
    if not has_components:
        return [
            *(pl.lit(None).cast(pl.Int64).alias(c) for c in COMPONENT_COUNTS),
            *(pl.lit(None).cast(pl.Float64).alias(c) for c in COMPONENT_RATES),
        ]
    sources = {**COMPONENT_COUNTS, **COMPONENT_RATES}
    missing = [src for src in sources.values() if src not in df.columns]
    if missing:
        raise ValueError(f"{label}: component column(s) {missing} missing")

    def number(src: str) -> pl.Expr:
        return (
            pl.col(src).cast(pl.Utf8).str.strip_chars().cast(pl.Float64, strict=False)
        )

    raw = df.select(
        *(
            pl.col(src).cast(pl.Utf8).str.strip_chars().alias(src)
            for src in sources.values()
        )
    )
    for src in sources.values():
        unparsed = raw.filter(
            pl.col(src).is_not_null()
            & (pl.col(src) != "")
            & pl.col(src).cast(pl.Float64, strict=False).is_null()
        ).height
        if unparsed:
            raise ValueError(f"{label}: {unparsed} non-numeric {src} cell(s)")
    for src in COMPONENT_COUNTS.values():
        value = pl.col(src).cast(pl.Float64, strict=False)
        fractional = raw.filter(value.is_not_null() & (value != value.round(0))).height
        if fractional:
            raise ValueError(f"{label}: {fractional} fractional {src} value(s)")
    return [
        *(
            number(src).cast(pl.Int64).alias(gold)
            for gold, src in COMPONENT_COUNTS.items()
        ),
        *((number(src) / 100.0).alias(gold) for gold, src in COMPONENT_RATES.items()),
    ]


# =============================================================================
# DISTRICT FAMILY — readers + era transform (rows: detail_level "district")
# =============================================================================

# Era-detection signatures, most-specific first (detect_era_by_columns returns
# the first signature fully present). Era 5 (2025) leads: it is a superset of
# Era 4's columns, so Era 4 would match it too; its churn/FTE count columns are
# unique to it. The 2014 school-level anomaly's sys_sch/school_name columns are
# unique to that file; Era 3 is the _hs-suffixed name column, Era 4 the renamed
# metric. Era 1 (plain) goes last.
DISTRICT_ERA_SIGNATURES: dict[str, list[str]] = {
    "era_5_2025_components": [
        "school_district_cd",
        "school_district_nm",
        "mobility",
        "sch_churn",
        "fte_count",
    ],
    "era_2_2014_school_level_anomaly": ["sys_sch", "school_name", "mobility_rate"],
    "era_3_2019_2020_nm_hs": [
        "school_district_cd",
        "school_district_nm_hs",
        "mobility_rate",
    ],
    "era_4_2021_2024_mobility_renamed": [
        "school_district_cd",
        "school_district_nm",
        "mobility",
    ],
    "era_1_standard": ["school_district_cd", "school_district_nm", "mobility_rate"],
}

# The school-level anomaly era in the district family: detected explicitly so it
# is dropped with a manifest record instead of school IDs being silently
# treated as districts. The byte-identical school family file supplies 2014.
DISTRICT_ERA_2014_SCHOOL_ANOMALY = "era_2_2014_school_level_anomaly"

# Era-routed bronze metric column: Era 4 renamed `mobility_rate` to `mobility`;
# Era 5 keeps `mobility` and adds the rate's components (COMPONENT_COUNTS /
# COMPONENT_RATES), the only district era that has them.
DISTRICT_METRIC_SOURCE_BY_ERA: dict[str, str] = {
    "era_1_standard": "mobility_rate",
    "era_3_2019_2020_nm_hs": "mobility_rate",
    "era_4_2021_2024_mobility_renamed": "mobility",
    "era_5_2025_components": "mobility",
}
DISTRICT_COMPONENT_ERAS: frozenset[str] = frozenset({"era_5_2025_components"})


def _transform_district_era(df: pl.DataFrame, year: int, era: str) -> pl.DataFrame:
    """Transform one district-family bronze file (eras 1, 3, 4, 5) to gold shape.

    The four district eras differ only in column names, plus Era 5's rate
    components (NULL in the other eras); the era-routed metric pick is the
    rest of the difference. The district name columns are dimension
    attributes and are not carried into the fact table. Every row is district
    detail (school_code NULL) — no aggregate rows exist in this family.
    """
    metric_col = DISTRICT_METRIC_SOURCE_BY_ERA[era]
    # Rename-coverage guard (§4.1): the era signature guarantees the metric
    # column, but a hard check keeps a silent-NULL rename bug impossible.
    if metric_col not in df.columns:
        raise ValueError(
            f"district/{era} year {year}: expected metric column '{metric_col}' "
            f"missing. Present: {df.columns}"
        )

    # Geography: district codes arrive as clean 3-char digit strings (601-793;
    # verified, no 7-digit charters in this series); zfill(3) pads defensively
    # and never truncates. school_code is always NULL — district detail.
    # Metric: bronze publishes 0-100; divide by 100 onto the 0-1 ratio scale
    # (§4/§4a). strict=False is a defensive guard — the series is fully numeric.
    df = df.with_columns(
        pl.lit(year).cast(pl.Int32).alias("year"),
        pl.col("school_district_cd")
        .str.strip_chars()
        .str.zfill(3)
        .alias("district_code"),
        pl.lit(None).cast(pl.Utf8).alias("school_code"),
        (pl.col(metric_col).cast(pl.Float64, strict=False) / 100.0).alias(
            "mobility_rate"
        ),
        *_component_exprs(
            df, era in DISTRICT_COMPONENT_ERAS, f"district/{era} year {year}"
        ),
        pl.lit("district").alias("detail_level"),
    )
    return df.select(STANDARD_COLUMNS)


def _transform_district_file(
    path: Path, manifest: TransformManifest
) -> pl.DataFrame | None:
    """Read one district-family bronze file, detect its era, route it.

    The 2014 school-level anomaly is detected by signature and dropped (no rows
    returned), with the drop recorded so the district 2014 gap is reviewable
    rather than a silent absence.
    """
    # Year comes from the filename (..._district_YYYY.xls) — no in-file year
    # column exists in any era to cross-check against.
    year = extract_year_from_filename(path.name)
    if year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")

    df, loss = read_bronze_file(path, return_loss=True)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])

    era = detect_era_by_columns(df, DISTRICT_ERA_SIGNATURES)
    if era is None:
        raise ValueError(
            f"{path.name}: no district-family era signature matched "
            f"columns {df.columns}"
        )

    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)

    # 2014 school-level anomaly: drop from district detail (no enrollment
    # weights to reconstruct the district rate); the school family carries 2014.
    if era == DISTRICT_ERA_2014_SCHOOL_ANOMALY:
        manifest.record_filtered(
            year,
            df.height,
            "district_2014_school_level_anomaly_dropped_school_family_carries_it",
        )
        logger.warning(
            "Year %d: DROPPING %s — district file is school-level (%s rows), "
            "not district-level; no enrollment weights exist to reconstruct the "
            "district rate. The school family's identical 2014 file supplies "
            "2014 school rows; the district detail has a documented 2014 gap.",
            year,
            path.name,
            f"{df.height:,}",
        )
        return None

    if df.height != EXPECTED_DISTRICTS_PER_YEAR:
        # Warn only: the district_detail_180_per_year contract check is the
        # enforcement point, so a legitimate future change fails validation
        # loudly instead of being silently ingested.
        logger.warning(
            "Year %d (district): expected %d district rows, got %d — investigate",
            year,
            EXPECTED_DISTRICTS_PER_YEAR,
            df.height,
        )

    logger.info(
        "Processing %s as district/%s (year %d, %d rows)",
        path.name,
        era,
        year,
        df.height,
    )
    return _transform_district_era(df, year, era)


# =============================================================================
# SCHOOL FAMILY — readers + era transform (rows: detail_level "school")
# =============================================================================

# Era-detection signatures, most-specific first. Era D (2025) leads: it is a
# superset of Era C's columns, so Era C would match it too; its split-code and
# churn/FTE count columns are unique to it. Era B's `_hs` name columns and
# Era C's renamed `mobility` metric are each unique to their era; Era A
# (original names) is listed last as the historical-layout match.
SCHOOL_ERA_SIGNATURES: dict[str, list[str]] = {
    "era_d_2025_components": [
        "sys_sch",
        "school_district_cd",
        "school_id",
        "mobility",
        "sch_churn",
        "fte_count",
    ],
    "era_b_2019_2020_hs_suffix": [
        "sys_sch",
        "school_district_nm_hs",
        "school_name_hs",
        "mobility_rate",
    ],
    "era_c_2021_2024_mobility_renamed": [
        "sys_sch",
        "school_district_nm",
        "school_name",
        "mobility",
    ],
    "era_a_2012_2018_original": [
        "sys_sch",
        "school_district_nm",
        "school_name",
        "mobility_rate",
    ],
}

# Bronze metric source column per school era (the only cross-era difference that
# matters; the name columns are dimension attributes and are not carried).
SCHOOL_ERA_METRIC_COLUMN: dict[str, str] = {
    "era_d_2025_components": "mobility",
    "era_b_2019_2020_hs_suffix": "mobility_rate",
    "era_c_2021_2024_mobility_renamed": "mobility",
    "era_a_2012_2018_original": "mobility_rate",
}
# The only school era publishing the rate's components.
SCHOOL_COMPONENT_ERAS: frozenset[str] = frozenset({"era_d_2025_components"})

# From 2025 the school file also publishes the two parts of sys_sch as their
# own columns; when both are present they cross-check the split (never used as
# the key source, so every era derives keys by the same rules).
SCHOOL_SPLIT_CODE_COLUMNS: tuple[str, str] = ("school_district_cd", "school_id")

# Charter authorizers publish 10-char compound codes with a 7-char district
# prefix (every 7-digit district in the districts dimension starts with 782 or
# 783). State schools (deaf/blind) publish under the 799 authorizer as 11-char
# codes with a duplicated school tail (2012-2019) or plain 7-char codes
# (2020-2025).
CHARTER_DISTRICT_PREFIXES: tuple[str, ...] = ("782", "783")
STATE_SCHOOL_PREFIX = "799"


def _assert_sys_sch_shapes(df: pl.DataFrame, label: str) -> None:
    """Hard-stop on any sys_sch code the split rules do not cover.

    A malformed or novel code shape would silently mis-derive the geography
    keys (the most damaging failure for a fact table), so every code must be
    digit-only and match one of the three known patterns: 6/7-char regular,
    10-char charter (782/783 prefix), 7/11-char state school (799 prefix).
    """
    code = pl.col("sys_sch")
    is_charter = code.str.slice(0, 3).is_in(list(CHARTER_DISTRICT_PREFIXES))
    is_state_school = code.str.starts_with(STATE_SCHOOL_PREFIX)
    handled = code.str.contains(r"^\d+$") & (
        # Regular district schools: 3-char district + 3/4-char school.
        (code.str.len_chars().is_in([6, 7]) & ~is_charter & ~is_state_school)
        # Charter authorizers: 7-char district + 3-char repeated tail.
        | (is_charter & (code.str.len_chars() == 10))
        # State schools: 799 + 4-char school, either bare (7 chars, 2020-2025)
        # or with a 4-char duplicate tail (11 chars, 2012-2019).
        | (is_state_school & code.str.len_chars().is_in([7, 11]))
    )
    bad = df.filter(~handled)
    if bad.height:
        raise ValueError(
            f"{label}: {bad.height} sys_sch value(s) match no known code "
            f"shape — investigate before splitting: "
            f"{bad['sys_sch'].head(10).to_list()}"
        )


def _split_sys_sch(df: pl.DataFrame) -> pl.DataFrame:
    """Split compound ``sys_sch`` into ``district_code`` + ``school_code``.

    Pattern rules (shape-guarded by _assert_sys_sch_shapes; verified to join
    31,927/31,927 rows of 2012-2025 against the schools and districts
    dimensions):
      * 782/783 charter codes: district = first 7 chars, school = chars[7:]
        zero-padded to 4 (the 3-char tail repeats the district tail).
      * 799 state-school codes: district = first 3 chars, school = chars[3:7]
        zero-padded — covers both the 11-char 2012-2019 form and the bare
        7-char 2020-2025 form, which split to identical keys.
      * Everything else: district = first 3 chars, school = chars[3:]
        zero-padded to 4.
    """
    is_charter = (
        pl.col("sys_sch").str.slice(0, 3).is_in(list(CHARTER_DISTRICT_PREFIXES))
    )
    is_state_school = pl.col("sys_sch").str.starts_with(STATE_SCHOOL_PREFIX)
    return df.with_columns(
        pl.when(is_charter)
        .then(pl.col("sys_sch").str.slice(0, 7))
        .otherwise(pl.col("sys_sch").str.slice(0, 3))
        .alias("district_code"),
        pl.when(is_charter)
        .then(pl.col("sys_sch").str.slice(7).str.zfill(4))
        .when(is_state_school)
        .then(pl.col("sys_sch").str.slice(3, 4).str.zfill(4))
        .otherwise(pl.col("sys_sch").str.slice(3).str.zfill(4))
        .alias("school_code"),
    )


def _assert_split_matches_code_columns(df: pl.DataFrame, label: str) -> None:
    """Hard-stop unless the sys_sch split equals the file's own code columns.

    From 2025 the school file publishes ``school_district_cd`` and an unpadded
    ``school_id`` beside ``sys_sch``. The derived keys must equal them (the
    school id zero-padded to 4) on every row; a mismatch means the split rules
    no longer fit the publisher's codes. A no-op for files without the columns.
    """
    district_col, school_col = SCHOOL_SPLIT_CODE_COLUMNS
    if not {district_col, school_col} <= set(df.columns):
        return
    # ne_missing: a NULL on either side counts as a mismatch, never a pass.
    mismatch = df.filter(
        pl.col("district_code").ne_missing(pl.col(district_col).str.strip_chars())
        | pl.col("school_code").ne_missing(
            pl.col(school_col).str.strip_chars().str.zfill(4)
        )
    )
    if mismatch.height:
        sample = (
            mismatch.select(
                "sys_sch", "district_code", "school_code", district_col, school_col
            )
            .head(10)
            .to_dicts()
        )
        raise ValueError(
            f"{label}: {mismatch.height} row(s) where the sys_sch split differs "
            f"from {district_col}/{school_col} — investigate before ingesting: "
            f"{sample}"
        )
    logger.info(
        "%s: sys_sch split matches %s/%s on all %d rows",
        label,
        district_col,
        school_col,
        df.height,
    )


def _transform_school_era(
    df: pl.DataFrame,
    year: int,
    era: str,
    label: str,
) -> pl.DataFrame:
    """Transform one school-family bronze file (any era) to gold shape.

    Every row in every era is a single school (no aggregate rows exist in this
    family), so detail_level is the constant "school"; the year comes from the
    filename (no in-file year column in any era).
    """
    # Rename-coverage guard: the era's metric column must be present, or the
    # metric would silently become NULL for the whole year.
    metric_col = SCHOOL_ERA_METRIC_COLUMN[era]
    if metric_col not in df.columns:
        raise ValueError(
            f"{label}: expected metric column '{metric_col}' missing. "
            f"Present: {df.columns}"
        )

    df = df.with_columns(pl.col("sys_sch").str.strip_chars().alias("sys_sch"))
    _assert_sys_sch_shapes(df, label)
    df = _split_sys_sch(df)
    _assert_split_matches_code_columns(df, label)

    df = df.select(
        pl.lit(year).cast(pl.Int32).alias("year"),
        pl.col("district_code"),
        pl.col("school_code"),
        # Bronze publishes 0-100 (all-string Excel read); divide by 100 onto
        # the 0-1 scale per §4. strict=False turns the five genuinely blank
        # cells (2019/2020/2021/2024/2025) into true NULLs; values above 1.0
        # are legitimate churn ratios and are preserved (unit: ratio, §4a).
        (
            pl.col(metric_col).str.strip_chars().cast(pl.Float64, strict=False) / 100.0
        ).alias("mobility_rate"),
        # 2025 only: the rate's parts (NULL literals in every earlier era).
        # The one school with an FTE count of 0 keeps its published counts
        # and blank rates.
        *_component_exprs(df, era in SCHOOL_COMPONENT_ERAS, label),
        pl.lit("school").alias("detail_level"),
    )

    # Sanity warning for extreme churn (§4b extreme-but-conceivable — preserved,
    # never capped or dropped). Includes the known 2020 Eagle's Landing Academy
    # suspected source defect (raw 11500 -> 115.0) and the 2025 Dooly County
    # Prep Academy value (raw 1100 -> 11.0, 11 moves over a fall FTE of 1).
    extreme = df.filter(pl.col("mobility_rate") > SANITY_THRESHOLD)
    if extreme.height:
        logger.warning(
            "%s: %d row(s) with mobility_rate > %.1f (>%d%% raw) — preserved "
            "as-is per §4b. Sample: %s",
            label,
            extreme.height,
            SANITY_THRESHOLD,
            int(SANITY_THRESHOLD * 100),
            extreme.select("district_code", "school_code", "mobility_rate")
            .head(5)
            .to_dicts(),
        )

    return df


def _transform_school_file(
    path: Path, manifest: TransformManifest
) -> pl.DataFrame | None:
    """Read one school-family bronze file, detect its era, transform it."""
    # All-string read: keeps the variable-length sys_sch codes intact and makes
    # every cast explicit. XLS files are read whole-sheet via pandas, so raw ==
    # parsed by construction — still recorded for the manifest.
    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)

    # Year is ONLY in the filename (no year column in any era); it is the ending
    # calendar year of the school year per GOSA convention.
    year = extract_year_from_filename(path.name)
    if year is None:
        raise ValueError(f"Cannot extract year from filename: {path.name}")
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])

    era = detect_era_by_columns(df, SCHOOL_ERA_SIGNATURES)
    if era is None:
        raise ValueError(
            f"{path.name}: no school-family era signature matched columns {df.columns}"
        )
    label = f"school/{era} {path.name}"

    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)

    if df.height == 0:
        logger.warning("%s: bronze file is empty, skipping", path.name)
        return None

    logger.info(
        "Processing %s as school/%s (year %d, %d rows)", path.name, era, year, df.height
    )
    return _transform_school_era(df, year, era, label)


# =============================================================================
# Per-file dispatch (route by filename family infix)
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame | None:
    """Dispatch one bronze file to the school or district family transform.

    The merged bronze dir holds both download families; the ``_school_`` /
    ``_district_`` infix in the filename selects the per-family reader + era
    logic. Anything else is an unrecognized file and must stop the pipeline.
    """
    name = path.name
    if "_school_" in name:
        return _transform_school_file(path, manifest)
    if "_district_" in name:
        return _transform_district_file(path, manifest)
    raise ValueError(
        f"{name}: cannot route — filename carries neither '_school_' nor "
        f"'_district_' family infix"
    )


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for the merged student_mobility_rate."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read + transform every bronze file from BOTH families (read-loss
    # accounted per file; the district family's 2014 school-level file is
    # recorded, then dropped — the school family carries 2014).
    all_dfs: list[pl.DataFrame] = []
    bronze_paths = list_bronze_files(BRONZE_DIR)
    # The newest school year bronze holds: the upper bound of the
    # all_expected_years_present check (no hand edit per refresh).
    bronze_year_max = max(
        y for y in (extract_year_from_filename(p.name) for p in bronze_paths) if y
    )
    for path in bronze_paths:
        result = transform_file(path, manifest)
        if result is not None and result.height > 0:
            all_dfs.append(result)
    if not all_dfs:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    # 2. Harmonize columns/dtypes across eras + families and concatenate.
    all_dfs = harmonize_columns(all_dfs, STANDARD_COLUMNS, TARGET_TYPES)
    combined = pl.concat(all_dfs)
    logger.info("Combined %d rows across %d files", combined.height, len(all_dfs))

    # 3. Collision guard BEFORE dedup: duplicate keys with divergent metrics
    # mean an era-routing or ID-formatting bug and must raise, never be silently
    # deduped. detail_level is part of the natural key, so a school and a
    # district row that share (year, district_code) never collide (school rows
    # carry a non-NULL school_code).
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: each file is one non-overlapping school year with no in-file
    # duplicates, so dedup is purely defensive. sort_col="mobility_rate" prefers
    # a row with a reported rate over a blank placeholder if a future
    # republication introduces duplicates.
    pre_dedup = dict(combined.group_by("year").len().iter_rows())
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code"],
        district_keys=["year", "district_code"],
        state_keys=["year"],
        sort_col="mobility_rate",
    )
    post_dedup = dict(combined.group_by("year").len().iter_rows())
    for year in sorted(pre_dedup):
        removed = pre_dedup[year] - post_dedup.get(year, 0)
        if removed > 0:
            manifest.record_filtered(year, removed, "duplicate_rows_deduped")

    # 4. Geography nulling via the shared domain rules: district rows keep
    # school_code NULL; school rows keep both keys. A structural no-op here
    # (every district row already has school_code NULL and every school row has
    # both keys populated) but run so transform and validator share one rule
    # source. No §4b masks apply (the 2020 outlier is preserved).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # Pre-export sanity. Expected NULLs: exactly one blank school mobility cell
    # in each of 2019, 2020, 2021, 2024, 2025 (~0.04%% of those years) — no spike
    # expected. Only year + detail_level + district_code are universally
    # non-null (school rows additionally carry school_code).
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning("NULL-rate spikes: %s", spike_result.details)
    validate_output(
        combined, required_non_null=["year", "detail_level", "district_code"]
    )

    # 5. Manifest stats on the FINAL DataFrame, then export to schools /
    # districts parquet by detail level.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 6. Contract + README from the in-code column declaration. detail_levels /
    # default_detail are auto-discovered from the gold layout the export just
    # wrote (schools/districts -> default schools).
    _emit_contract_and_readme(
        year_range=(int(combined["year"].min()), int(combined["year"].max())),
        bronze_year_max=bronze_year_max,
    )

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 7. ALWAYS LAST: validate the gold just written against the contract just
    # emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _emit_contract_and_readme(
    year_range: tuple[int, int], bronze_year_max: int
) -> None:
    """Emit the ODCS contract and gold README via ``write_data_dictionary``.

    The column declaration order MUST match STANDARD_COLUMNS minus
    ``detail_level``. Quality checks discriminate detail level by the
    geography-key NULL pattern (detail_level is implicit in the parquet filename
    and absent from the unioned validation view). ``bronze_year_max`` is the
    newest year in the bronze filenames (the expected-years check's bound).
    """
    expected_years = bronze_year_max - EXPECTED_YEAR_MIN + 1
    first = COMPONENTS_FIRST_YEAR
    # A rate equals its count over FTE within the published rounding: GOEWS
    # rounds the 0-100 rate to 0.1, so 0.0005 on the 0-1 scale (plus float
    # slack; seven school rows sit exactly at the half).
    tol = "0.000500001"
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Annual student mobility (churn) rate for Georgia public schools "
            "and districts, published by GOEWS (formerly GOSA) for school "
            "years 2011-12 through "
            "2024-25 (filename year = ending calendar year, e.g. 2025 = "
            "2024-25). Mobility is a churn rate: student entries plus "
            "withdrawals between the fall count date and May 1, divided by the "
            "fall (FTE) count enrollment. It counts moves rather than distinct "
            "students (one student who enters and leaves counts twice), so it "
            "is not a share of students and can legitimately exceed 100%%. "
            "One fact table at two detail levels: school (one row per school) "
            "and district (one row per district / system). No demographic "
            "breakdowns. Merges the formerly separate "
            "student_mobility_rates_school and student_mobility_rates_district "
            "topics."
        ),
        title="Student Mobility Rates",
        # 1.1.0 (2026-10-25): the 2025 rate components (six new columns).
        version="1.1.0",
        summary=(
            "How often students change schools in each Georgia public school "
            "and district, as an annual churn rate, 2012-2025 (no 2014 "
            "district rows)."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending (spring) calendar year of the school year (e.g. "
                    "2024 for 2023-24), taken from the bronze filename — no "
                    "in-file year column exists in either family."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "601",
                "null_meaning": (
                    "Never NULL — neither family publishes a statewide "
                    "aggregate, so every school and district row carries a "
                    "populated district_code."
                ),
                "description": (
                    "GOSA district code (FK to districts dimension), "
                    "zero-padded to 3 digits for standard county/city "
                    "districts (codes 601-793), the 799 state-schools "
                    "authorizer, and the state-agency codes 890 (Department "
                    "of Corrections, 4 school rows, 2022-2025) and 891 "
                    "(Department of Juvenile Justice, 64 school rows, "
                    "2016-2025), which split under the same first-3/remainder "
                    "rule and carry district_type = state_agency in the "
                    "districts dimension; 7-digit state/commission-charter "
                    "authorizer codes (782xxxx/783xxxx, school rows only) are "
                    "preserved unchanged. On district-detail rows it is the "
                    "bronze "
                    "school_district_cd; on school-detail rows it is the first "
                    "3 (or 7) characters of the compound sys_sch code. Never "
                    "NULL."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0103",
                "null_meaning": (
                    "Populated only on school-detail rows; NULL on every "
                    "district-detail row (the district level has no school "
                    "code). The column is shared across the education key "
                    "shape."
                ),
                "description": (
                    "GOSA school code, zero-padded to 4 characters (composite "
                    "FK to schools dimension with district_code; not globally "
                    "unique on its own). Populated on school rows only — "
                    "district rows carry NULL. Extracted from the compound "
                    "bronze sys_sch code: chars after the 3-char district "
                    "prefix for regular districts ('601103' -> '0103'), chars "
                    "4-7 for 799 state-school codes (both the 11-char "
                    "2012-2019 form '79918931893' and the 7-char 2020-2025 "
                    "form '7991893' -> '1893'), or the last 3 chars for "
                    "10-char charter codes ('7820108108' -> '0108')."
                ),
            },
            {
                "name": "mobility_rate",
                "key_metric": True,
                "type": "float64",
                "unit": "ratio",
                "example": 0.214,
                "null_meaning": (
                    "The source cell was genuinely blank (no rate published "
                    "for that school that year) — NOT small-cell suppression. "
                    "Exactly five such blanks exist, all school-detail: one "
                    "each in 2019, 2020, 2021, 2024, and 2025. The 2025 blank "
                    "(district 714 / school 0111, GA Baptist Children's Home "
                    "- Meansville Campus) has a fall FTE count of zero, so its "
                    "rate is undefined. District rows are never NULL."
                ),
                "short_description": (
                    "Student churn rate (0-1 scale): student moves per fall "
                    "enrollment; counts moves, so it can exceed 1.0."
                ),
                "description": (
                    "Student mobility (churn) rate on the 0-1 scale (0.214 = "
                    "21.4%%): student entries plus withdrawals between the fall "
                    "count date and May 1, divided by fall-count enrollment. "
                    "Bronze publishes 0-100; divided by 100 per "
                    "data-cleaning-standards §4. A ratio, not a bounded "
                    "proportion: the metric counts student moves rather than "
                    "distinct students, so values above 1.0 are legitimate and "
                    "preserved — at the school level 33-59 rows per year exceed "
                    "1.0 at alternative schools, DJJ facilities, and "
                    "residential treatment centers (e.g. 5.333 = 533.3%% at "
                    "Lighthouse Care Center of Augusta, 2024). District-level "
                    "values stay below 1.0 in all published years (max 0.59 in "
                    "2016). One school value is a suspected source defect "
                    "preserved per §4b (extreme-but-conceivable): 2020 "
                    "district_code=701 / school_code=0298 (Eagle's Landing "
                    "Academy) publishes 115.0 (raw 11500), ~17x that year's "
                    "next extreme (657.9); it is retained, not capped, and "
                    "flagged by the transform's sanity warning. A second very "
                    "high school value is not a defect: 2025 "
                    "district_code=646 / school_code=0205 (Dooly County Prep "
                    "Academy) publishes 11.0 (raw 1100), which matches its "
                    "published counts (11 entries over a fall FTE count of 1); "
                    "it is a tiny-denominator value, retained and also flagged "
                    "by the sanity warning. Bronze column "
                    "name: mobility_rate (2012-2020), renamed to mobility "
                    "(2021-2025) in both families, semantically identical. "
                    "From 2025 its parts are published too: mobility_rate = "
                    "num_moves / fte_enrollment (to the published 0.1-point "
                    "rounding)."
                ),
            },
            {
                "name": "num_moves",
                "type": "int64",
                "unit": "count",
                "metric_component": "numerator",
                "label": "Student Moves",
                "example": 313,
                "short_description": (
                    "Student moves (entries plus withdrawals) between the fall "
                    "count date and May 1; published from 2024-25 only."
                ),
                "description": (
                    "Count of student moves: entries plus withdrawals between "
                    "the fall count date and May 1 (num_entries + "
                    "num_withdrawals on every row), the mobility rate's "
                    "numerator. A student who enters and later leaves counts "
                    "twice. Bronze column sch_churn, published from 2024-25 "
                    "(year 2025) in both files."
                ),
                "null_meaning": (
                    "Not published before 2024-25: NULL on every 2012-2024 row "
                    "at both detail levels, populated on every 2025 row."
                ),
            },
            {
                "name": "fte_enrollment",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "label": "FTE Enrollment",
                "example": 3192,
                "short_description": (
                    "Fall FTE count enrollment, the mobility rate's "
                    "denominator; published from 2024-25 only."
                ),
                "description": (
                    "Fall (FTE) count enrollment, the denominator of the "
                    "mobility, entry and exit rates. Bronze column fte_count, "
                    "a whole number in every published cell, published from "
                    "2024-25 (year 2025) in both files. One 2025 school "
                    "(district 714 / school 0111) has 0, so its rates are "
                    "blank while its move counts are published. Each "
                    "district's 2025 count equals the sum of its schools' "
                    "counts."
                ),
                "null_meaning": (
                    "Not published before 2024-25: NULL on every 2012-2024 row "
                    "at both detail levels, populated on every 2025 row."
                ),
            },
            {
                "name": "num_entries",
                "type": "int64",
                "unit": "count",
                "label": "Student Entries",
                "example": 154,
                "short_description": (
                    "Students entering between the fall count date and May 1; "
                    "published from 2024-25 only."
                ),
                "description": (
                    "Count of student entries between the fall count date and "
                    "May 1, the entry part of num_moves. Bronze column "
                    "sch_enter_churn, published from 2024-25 (year 2025)."
                ),
                "null_meaning": (
                    "Not published before 2024-25: NULL on every 2012-2024 row "
                    "at both detail levels, populated on every 2025 row."
                ),
            },
            {
                "name": "num_withdrawals",
                "type": "int64",
                "unit": "count",
                "label": "Student Withdrawals",
                "example": 159,
                "short_description": (
                    "Students withdrawing between the fall count date and May "
                    "1; published from 2024-25 only."
                ),
                "description": (
                    "Count of student withdrawals between the fall count date "
                    "and May 1, the withdrawal part of num_moves. Bronze "
                    "column sch_exit_churn, published from 2024-25 (year "
                    "2025)."
                ),
                "null_meaning": (
                    "Not published before 2024-25: NULL on every 2012-2024 row "
                    "at both detail levels, populated on every 2025 row."
                ),
            },
            {
                "name": "entry_rate",
                "type": "float64",
                "unit": "ratio",
                "example": 0.048,
                "short_description": (
                    "Student entries per fall enrollment (0-1 scale); "
                    "published from 2024-25 only."
                ),
                "description": (
                    "Entry rate on the 0-1 scale: num_entries / "
                    "fte_enrollment (to the published 0.1-point rounding). "
                    "Bronze entryrate, published 0-100 and divided by 100. A "
                    "ratio, not a bounded proportion: one tiny-enrollment "
                    "school reaches 11.0 in 2025. entry_rate + exit_rate "
                    "equals mobility_rate within the rounding."
                ),
                "null_meaning": (
                    "Not published before 2024-25 (NULL on every 2012-2024 "
                    "row); in 2025 blank only where fte_enrollment is 0 "
                    "(district 714 / school 0111), where the rate is "
                    "undefined."
                ),
            },
            {
                "name": "exit_rate",
                "type": "float64",
                "unit": "ratio",
                "example": 0.05,
                "short_description": (
                    "Student withdrawals per fall enrollment (0-1 scale); "
                    "published from 2024-25 only."
                ),
                "description": (
                    "Exit (withdrawal) rate on the 0-1 scale: num_withdrawals "
                    "/ fte_enrollment (to the published 0.1-point rounding). "
                    "Bronze exitrate, published 0-100 and divided by 100. A "
                    "ratio, not a bounded proportion (school values reach "
                    "2.74 in 2025)."
                ),
                "null_meaning": (
                    "Not published before 2024-25 (NULL on every 2012-2024 "
                    "row); in 2025 blank only where fte_enrollment is 0 "
                    "(district 714 / school 0111), where the rate is "
                    "undefined."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        # No suppression anywhere in either family — every district publishes a
        # numeric rate in every year, and the only school NULLs are five blank
        # cells (pinned by mobility_rate quality checks).
        suppressed_to_null=False,
        limitations=(
            "Two detail levels (school, district) in one fact table, split by "
            "parquet filename; school_code is NULL on district rows. No "
            "statewide rollup is published in either family, so state figures "
            "cannot be read from this table. The district level has a "
            "documented 2014 gap: GOSA published the 2014 district file at the "
            "school level only (a file byte-identical to the school family's "
            "2014 file), with no enrollment counts from which to reconstruct "
            "the district rate, so the district 2014 rows are omitted; 2014 "
            "school-level rows are present (from the school family). The "
            "school-level and district-level rows come from two independent "
            "GOSA downloads — the district rate rolls up entry/withdrawal "
            "counts rather than averaging the school rates — so school rows are "
            "NOT guaranteed to reconcile with their district row. In 2025, the "
            "first year with counts, each district's move and FTE counts equal "
            "the sums of its schools' counts, so the 2025 district rate is its "
            "schools' pooled rate (total moves over total FTE enrollment, to "
            "the published rounding); earlier years cannot be checked. "
            "Mobility is a "
            "churn ratio, not a bounded proportion: it counts moves rather than "
            "movers, so school-level values above 1.0 are legitimate and "
            "preserved (one suspected 2020 source defect, Eagle's Landing "
            "Academy at 115.0, is retained per §4b). No suppression exists in "
            "this topic — the only NULL mobility rates are five genuinely "
            "blank school cells "
            "(2019, 2020, 2021, 2024, 2025); NULL never means suppressed. The "
            "rate's parts (moves, entries, withdrawals, the fall FTE count, "
            "and the entry and exit rates) are published from 2024-25 (year "
            "2025) only and are NULL in every earlier year, so a rate can be "
            "pooled across schools or districts (total moves over total FTE "
            "enrollment) for 2025 alone; a pooled figure for an earlier year "
            "or a span of years cannot be made, and the earlier years have "
            "only each school's and district's own rate."
        ),
        tags=SOURCE_TAGS,
        quality_checks=[
            {
                "name": "school_detail_present_every_year",
                "description": (
                    "Every published year carries school-detail rows (school_code IS "
                    "NOT NULL); observed 2,261-2,302 per year across 2012-2025. Zero "
                    "(or a collapse below 2,000) means the _school_ family failed to "
                    "route - the merge's central failure mode, which no other check "
                    "would catch."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year FROM {object} GROUP BY year "
                    "HAVING SUM(CASE WHEN school_code IS NOT NULL THEN 1 ELSE 0 END) "
                    "< 2000) AS bad_years"
                ),
                "mustBe": 0,
            },
            {
                "name": "no_state_rows",
                "description": (
                    "Structural fact: neither family publishes a statewide "
                    "rollup, so every gold row (school or district detail) has "
                    "a populated district_code. A NULL district_code means a "
                    "state row appeared or an ID parse failed — either must be "
                    "analyzed."
                ),
                "dimension": "consistency",
                "query": ("SELECT COUNT(*) FROM {object} WHERE district_code IS NULL"),
                "mustBe": 0,
            },
            {
                "name": "district_code_length_3_or_7",
                "description": (
                    "district_code is a 3-character standard county/city / "
                    "state-schools code or a 7-character charter-authorizer "
                    "code (school rows only) — any other length means the ID "
                    "formatting or the sys_sch split regressed."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE LENGTH(district_code) NOT IN (3, 7)"
                ),
                "mustBe": 0,
            },
            {
                "name": "school_code_length_4",
                "description": (
                    "Where populated (school-detail rows), school_code is "
                    "always zero-padded to exactly 4 characters, matching the "
                    "schools dimension key format."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE school_code IS NOT NULL AND LENGTH(school_code) <> 4"
                ),
                "mustBe": 0,
            },
            {
                "name": "district_detail_180_per_year",
                "description": (
                    "Every published year except 2014 carries exactly one "
                    "district-detail row for each of the same 180 standard "
                    "districts (verified: the identical 3-digit code set in all "
                    "13 district-level bronze files; 2014 is omitted). "
                    "District-detail rows are the school_code IS NULL rows. The "
                    "count runs over every year in the table (school rows exist "
                    "in every year), so a year whose whole district file is "
                    "missing fails with a count of 0 instead of being skipped. "
                    "A deviation means a dropped/added entity or a missing or "
                    "mis-routed file and must be analyzed."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year FROM {object} "
                    "WHERE year <> 2014 GROUP BY year "
                    "HAVING SUM(CASE WHEN school_code IS NULL THEN 1 ELSE 0 END) "
                    "<> 180 "
                    "OR COUNT(DISTINCT CASE WHEN school_code IS NULL "
                    "THEN district_code END) <> 180) AS bad_years"
                ),
                "mustBe": 0,
            },
            {
                "name": "all_expected_years_present",
                "description": (
                    f"Every school year {EXPECTED_YEAR_MIN} through "
                    f"{bronze_year_max} has rows in the table: from the "
                    "series' first year to the newest year in the bronze "
                    "filenames (read by the transform on each run, so a "
                    "refresh needs no edit). A year missing from both "
                    "families would leave no group for the per-year checks "
                    "to flag, and a bronze year that produced no gold fails "
                    "here."
                ),
                "dimension": "completeness",
                "query": (
                    f"SELECT {expected_years} - COUNT(DISTINCT year) FROM "
                    f"{{object}} WHERE year BETWEEN {EXPECTED_YEAR_MIN} AND "
                    f"{bronze_year_max}"
                ),
                "mustBe": 0,
            },
            {
                "name": "components_null_exactly_before_2025",
                "description": (
                    f"The rate's parts (num_moves, fte_enrollment, "
                    f"num_entries, num_withdrawals) are published from "
                    f"{first} only: NULL on every row before {first} and "
                    f"populated on every row from {first} on, at both detail "
                    "levels. entry_rate and exit_rate are NULL on every row "
                    f"before {first}. Counts the rows that break either "
                    "rule."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    f"(year < {first} AND (num_moves IS NOT NULL OR "
                    "fte_enrollment IS NOT NULL OR num_entries IS NOT NULL "
                    "OR num_withdrawals IS NOT NULL OR entry_rate IS NOT "
                    "NULL OR exit_rate IS NOT NULL)) OR "
                    f"(year >= {first} AND (num_moves IS NULL OR "
                    "fte_enrollment IS NULL OR num_entries IS NULL OR "
                    "num_withdrawals IS NULL))"
                ),
                "mustBe": 0,
            },
            {
                "name": "entries_plus_withdrawals_equal_moves",
                "description": (
                    "num_entries + num_withdrawals = num_moves exactly on "
                    "every row that carries the counts (every 2025 row, both "
                    "detail levels)."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE num_moves IS NOT NULL "
                    "AND num_entries + num_withdrawals <> num_moves"
                ),
                "mustBe": 0,
            },
            {
                "name": "rates_match_counts_over_fte",
                "description": (
                    "Wherever fte_enrollment is above 0, mobility_rate, "
                    "entry_rate and exit_rate each equal num_moves, "
                    "num_entries and num_withdrawals over fte_enrollment "
                    "within 0.0005 (GOEWS rounds the 0-100 rates to 0.1). "
                    "Counts the rows where any of the three is off by more "
                    "or is NULL."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE fte_enrollment > 0 "
                    "AND (mobility_rate IS NULL OR entry_rate IS NULL OR "
                    "exit_rate IS NULL "
                    "OR ABS(mobility_rate - num_moves / fte_enrollment) > "
                    f"{tol} "
                    "OR ABS(entry_rate - num_entries / fte_enrollment) > "
                    f"{tol} "
                    "OR ABS(exit_rate - num_withdrawals / fte_enrollment) > "
                    f"{tol})"
                ),
                "mustBe": 0,
            },
            {
                "name": "zero_fte_exactly_when_rates_blank",
                "description": (
                    f"From {first}, the rates are blank exactly where the fall "
                    "FTE count is 0 (the rate is undefined): one school, "
                    "district 714 / school 0111, in 2025. Counts the rows "
                    "where fte_enrollment = 0 does not coincide with all three "
                    "rates NULL, in either direction."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE "
                    f"year >= {first} AND "
                    "((fte_enrollment = 0) <> (mobility_rate IS NULL) OR "
                    "(fte_enrollment = 0) <> (entry_rate IS NULL) OR "
                    "(fte_enrollment = 0) <> (exit_rate IS NULL))"
                ),
                "mustBe": 0,
            },
            {
                "name": "district_counts_equal_school_sums_2025",
                "description": (
                    "Every district row's num_moves, fte_enrollment, "
                    "num_entries and num_withdrawals equal the sums of its "
                    f"school rows' counts in each year from {first} (verified "
                    "for all 180 districts in 2025), so the district rate is "
                    "its schools' pooled rate. Counts the district rows that "
                    "differ or have no school rows."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, "
                    "num_moves, fte_enrollment, num_entries, num_withdrawals "
                    "FROM {object} WHERE school_code IS NULL AND year >= "
                    f"{first}) d LEFT JOIN (SELECT year, district_code, "
                    "SUM(num_moves) AS moves, SUM(fte_enrollment) AS fte, "
                    "SUM(num_entries) AS entries, SUM(num_withdrawals) AS "
                    "withdrawals FROM {object} WHERE school_code IS NOT NULL "
                    f"AND year >= {first} GROUP BY year, district_code) s "
                    "USING (year, district_code) WHERE s.moves IS NULL OR "
                    "d.num_moves <> s.moves OR d.fte_enrollment <> s.fte OR "
                    "d.num_entries <> s.entries OR d.num_withdrawals <> "
                    "s.withdrawals"
                ),
                "mustBe": 0,
            },
            {
                "name": "no_district_rows_2014",
                "description": (
                    "Structural fact: the district family's 2014 file is "
                    "school-level and is dropped, so there must be zero "
                    "district-detail rows (school_code IS NULL) in 2014. A "
                    "district row in 2014 means the school-level anomaly file "
                    "was mis-routed as district data."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE year = 2014 AND school_code IS NULL"
                ),
                "mustBe": 0,
            },
            {
                "name": "district_mobility_rate_never_null",
                "description": (
                    "The district family has no suppression and no blank "
                    "cells: every district-detail row (school_code IS NULL) in "
                    "every published year carries a numeric mobility_rate. A "
                    "NULL there means a parsing/era-routing regression."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE school_code IS NULL AND mobility_rate IS NULL"
                ),
                "mustBe": 0,
            },
            {
                "name": "school_mobility_nulls_only_in_known_years",
                "description": (
                    "The source has no suppression; the only NULL mobility_rate "
                    "values are the five genuinely blank school-level bronze "
                    "cells, one each in 2019, 2020, 2021, 2024, and 2025. A "
                    "NULL in any other year (or on a district row) means a "
                    "cast or era-routing regression."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE mobility_rate IS NULL "
                    "AND year NOT IN (2019, 2020, 2021, 2024, 2025)"
                ),
                "mustBe": 0,
            },
            {
                "name": "school_mobility_at_most_one_null_per_year",
                "description": (
                    "Exactly one blank mobility cell in each of 2019, 2020, "
                    "2021, 2024 and 2025 (keys 701/0298, 640/5050, 701/0298, "
                    "667/1821, 714/0111) and none in any other year - "
                    "evaluated over every dataset year, so a filled-in or "
                    "dropped blank fails as well as a duplicate."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM ("
                    "SELECT year FROM {object} GROUP BY year "
                    "HAVING SUM(CASE WHEN mobility_rate IS NULL THEN 1 "
                    "ELSE 0 END) <> CASE WHEN year IN (2019, 2020, 2021, "
                    "2024, 2025) THEN 1 ELSE 0 END) AS bad_years"
                ),
                "mustBe": 0,
            },
        ],
        search_aliases={
            "en": [
                "student turnover",
                "student churn",
                "transient students",
                "students moving",
                "changing schools",
                "school changes",
                "entries and withdrawals",
                "enrollment turnover",
            ],
            "es": [
                "rotación de estudiantes",
                "cambio de escuela",
                "estudiantes que se mudan",
                "movilidad estudiantil",
                "entradas y retiros",
                "estudiantes itinerantes",
                "rotación escolar",
                "movimiento de estudiantes",
            ],
        },
    )


if __name__ == "__main__":
    main()
