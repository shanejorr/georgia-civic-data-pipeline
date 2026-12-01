"""Transform the Deportation Data Project's ICE arrests (joined to detention
stays) into the ``ice_arrests`` gold fact table.

Bronze is DDP's arrests-joined-to-detention-stays table: one row per
DDP-deduplicated ICE administrative arrest nationally (886,369 rows,
2022-10-01 → 2026-08-06), each flagged with whether it led to an ICE detention
stay (``has_detention_stay``). Gold is a **state-grain count cube** for
Georgia: ``year`` × ``month`` (``all`` + each month) × ``demographic`` ×
``criminality`` × ``apprehension_method_group`` × ``citizenship_country``, as a
full cross product on a complete time grid, carrying ``num_arrests`` (the key
metric), ``num_arrests_detained`` (the subset matched to a detention stay) and
their ratio ``detention_rate_after_arrest``. Shape and vocabularies follow
``src/etl/immigration/CLAUDE.md`` ("Gold shape") via the shared helpers in
``deportation_data/_shared.py``.

**Source (1.1.0, 2026-09).** Until 1.0.0 this topic read ICE's arrest file
(``ice_arrests/ice_arrests_2026-08-06.parquet``) and a sibling topic,
``ice_arrests_with_detention_stays``, read the joined table for the detention
rate. The two were one measure family split in two (detained arrests are a
strict subset of arrests, ``data-cleaning-standards`` §2a criterion 3), so the
sibling was retired and its columns merged here. The merged table is built
from the JOINED table alone — one source, so ``num_arrests_detained`` can never
exceed ``num_arrests`` in any cell. The arrest file is no longer read.

Decisions (verified against the bronze on 2026-09-22):

- **Same arrests as 1.0.0.** Matched row for row on DDP's source-workbook
  keys, the joined table's 27,567 Georgia rows are exactly the 27,567 arrests
  left after DDP's ``duplicate_drop_row`` flag in the arrest file, with the
  same date, criminality and apprehension method on every row. Every total,
  month, criminality and apprehension_method_group cell of 1.0.0 is
  reproduced exactly.
- **Gender and citizenship shift.** On the 23,594 detained arrests the joined
  record carries DDP's detention-side gender and citizenship; on the 3,973
  non-detained arrests they equal the arrest file's. Gender differs on 292
  arrests (Unknown falls from 215 to 55), citizenship on 109. Gender cells
  move by up to 101 arrests (2025 male), citizenship cells by up to 8 (up to
  32 when also broken out by gender). Stated in ``limitations``.
- **Georgia** = ``apprehension_state_filled_in == 'GEORGIA'``. The joined
  table carries no ``apprehension_state_original``, so the landmark back-fill
  count comes from the arrest file for the release (``ARREST_FILE_FIGURES``).
  ``apprehension_aor`` is NOT a Georgia filter — the Atlanta AOR also covers
  NC and SC; its no-state arrests are counted and named in ``limitations``.
- **No dedup here.** DDP dropped its own ``duplicate_drop_row`` flag (one
  arrest per 24-hour episode) before joining, so the flag is uniformly false
  on all 886,369 rows. The transform **asserts** that and applies no further
  drop. No dedup on ``unique_identifier`` (a person key; never read here).
- **Event date** = ``apprehension_date`` (Date; no NULLs, 2022-10-02 →
  2026-08-05 in Georgia), so ``filter_to_coverage`` drops nothing today but
  stays as the guard for a future release.
- **The ``has_detention_stay = false`` rows are never dropped** — 3,973 of the
  27,567 Georgia arrests (14.4%) — they are arrests like any other. A NULL flag
  raises (none exist; a two-valued outcome has no third state to default to).
- **§2a / §4c**: one measure family — the ICE arrest. ``num_arrests`` is the
  key metric (arrest volume is the headline question); ``num_arrests_detained``
  is a strict subset of it and ``detention_rate_after_arrest`` a same-event
  variant (the share of those arrests that led to detention). A count key
  metric has no ``metric_component`` flags, so none are set.
- **The final ten days of the release are removed.** DDP matches a stay
  booked in up to ten days after the arrest, but the detention records stop at
  the release's coverage end, so an arrest in the final ten days could only be
  matched to a stay that had already begun (the Georgia rate fell from 0.950
  in July 2026 to 0.817 in August before this rule). This topic's window
  therefore ends ``MATCH_DAYS_AFTER_ARREST`` days before the release's
  (``COVERAGE``); the later arrests are dropped from every column, counts
  included, and recorded on the manifest (``truncation_prose``).
- **§4b: no value masks.** The only bronze columns promoted are
  ``apprehension_date`` (clean) and the boolean ``has_detention_stay``; the
  impossible-valued columns the bronze doc lists (``birth_year``,
  ``entry_date``, ``stay_length_days``, bond amounts) are not promoted.
- **Disclosure control**: state-only (the source has no arrest-county field),
  so no small-cell suppression applies; every state zero is real and the rate
  is NULL only where a cell has zero arrests.
- **Manifest categoricals** are recorded against the *final* gold column, so
  ``gold_values_produced`` includes the cube's ``all`` marginal (not a bronze
  label). ``gender = 'Unknown'`` is recorded as ``→ all`` because those arrests
  are counted in the ``all`` demographic row only (no unknown-gender key exists
  in the demographics dimension).

Usage:
    uv run python -m src.etl.immigration.deportation_data.ice_arrests.transform
"""

from __future__ import annotations

import logging
import re
from datetime import date, timedelta
from pathlib import Path

import polars as pl

from src.etl.immigration.deportation_data import _shared as sh
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "ice_arrests"

# The bronze this topic reads lives in the sibling bronze dir: DDP's joined
# arrests + detention stays table. That dir outlived its retired topic id
# because it feeds this one; `ice_arrests`' own bronze dir is kept (it holds
# the arrest file) but nothing in it is read.
SOURCE_TOPIC = "ice_arrests_with_detention_stays"
BRONZE_DIR = Path(f"data/bronze/immigration/deportation_data/{SOURCE_TOPIC}")
GOLD_DIR = Path(f"data/gold/immigration/{TOPIC}")

# One dated release file per bronze dir (the downloader stamps the coverage end
# date because DDP overwrites `joined-arrests-detention-stays-latest.parquet`
# in place).
BRONZE_FILE_RE = re.compile(
    rf"^{SOURCE_TOPIC}_(?P<release>\d{{4}}-\d{{2}}-\d{{2}})\.parquet$"
)

GEORGIA = "GEORGIA"
EVENT_DATE = "apprehension_date"
STATE_COL = "apprehension_state_filled_in"
AOR_COL = "apprehension_aor"
ATLANTA_AOR = "Atlanta Area of Responsibility"
DETAINED_COL = "has_detention_stay"
DEDUP_FLAG = "duplicate_drop_row"

# Figures from ICE's raw arrest file (this topic's 1.0.0 source, no longer
# read) for the same release, measured 2026-09-22: Georgia rows before DDP's
# duplicate flag, rows the flag drops, and the deduplicated arrests whose
# ICE-recorded state is blank (Georgia by DDP's landmark back-fill). The joined
# table carries none of these, so `limitations` cites them only for a release
# listed here and falls back to prose for any other.
ARREST_FILE_FIGURES: dict[str, dict[str, int]] = {
    "2026-08-06": {"georgia_rows": 28_220, "dropped": 653, "back_filled": 942},
}
# Georgia arrests in 1.0.0 for the same release (the arrest file after DDP's
# flag). Logged as a reconciliation; a mismatch warns, never forces.
PREVIOUS_GEORGIA_ARRESTS: dict[str, int] = {"2026-08-06": 27_567}

# Bronze columns the transform reads. Projected at scan time so the 86-column,
# 886k-row national file never fully materializes; `unique_identifier` and
# `stay_ID` (person/stay keys) are deliberately absent.
BRONZE_COLUMNS = [
    EVENT_DATE,
    STATE_COL,
    "gender",
    "apprehension_criminality",
    "apprehension_method_simple",
    "citizenship_country",
    DETAINED_COL,
    DEDUP_FLAG,
]

# =============================================================================
# 2. Normalization maps (topic-specific)
# =============================================================================

# DDP's 4-way recode of the 28-value `apprehension_method`. Preferred over the
# long-tail field (deferred, not lost — the bronze keeps it).
APPREHENSION_METHOD_GROUP_MAP: dict[str, str] = {
    "At-Large Arrest": "at_large_arrest",
    "Custodial Arrest": "custodial_arrest",
    "287(g) Program": "287g_program",
    "Other": "other",
}
APPREHENSION_METHOD_GROUP_VALUES = sorted(set(APPREHENSION_METHOD_GROUP_MAP.values()))

# ICE's gender field, strict: `Unknown` → NULL so the cube counts those arrests
# toward the `all` demographic only (the demographics dimension has no
# unknown-gender key); any label outside these three raises. The manifest
# records the same rule with `Unknown → all` so the reviewer sees where the
# rows went.
GENDER_STRICT_MAP: dict[str, str | None] = {**sh.GENDER_MAP, "Unknown": None}
GENDER_MANIFEST_MAP: dict[str, str] = {**sh.GENDER_MAP, "Unknown": sh.ALL}

# =============================================================================
# 3. Output schema
# =============================================================================

COUNT_COLUMNS = ["num_arrests", "num_arrests_detained"]
RATE_COLUMN = "detention_rate_after_arrest"
METRIC_COLUMNS = COUNT_COLUMNS + [RATE_COLUMN]

STANDARD_COLUMNS = [
    "year",
    "month",
    "county_fips",
    "demographic",
    "criminality",
    "apprehension_method_group",
    "citizenship_country",
    *METRIC_COLUMNS,
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "month": pl.Utf8,
    "county_fips": pl.Utf8,
    "demographic": pl.Utf8,
    "criminality": pl.Utf8,
    "apprehension_method_group": pl.Utf8,
    "citizenship_country": pl.Utf8,
    "num_arrests": pl.Int64,
    "num_arrests_detained": pl.Int64,
    RATE_COLUMN: pl.Float64,
    "detail_level": pl.Utf8,
}

CUBE_COLUMNS = [
    "month",
    "demographic",
    "criminality",
    "apprehension_method_group",
    "citizenship_country",
]
NATURAL_KEYS = ["year", "month", "county_fips"] + CUBE_COLUMNS[1:]
STATE_KEYS = [k for k in NATURAL_KEYS if k != "county_fips"]

# Every value each state-grain categorical takes, `all` first. The grid is the
# cross product of these lists with the coverage time frame.
GRID_VALUES: dict[str, list[str]] = {
    "demographic": sh.DEMOGRAPHIC_VALUES,
    "criminality": [sh.ALL] + sh.CRIMINALITY_VALUES,
    "apprehension_method_group": [sh.ALL] + APPREHENSION_METHOD_GROUP_VALUES,
    "citizenship_country": [sh.ALL] + sh.CITIZENSHIP_VALUES,
}
MONTH_VALUES = [sh.ALL] + sh.MONTHS
N_NAMED_COUNTRIES = len(sh.CITIZENSHIP_VALUES) - 2  # minus other + unknown

# DDP matches an arrest to a stay booked in up to this many days AFTER it. The
# detention records stop at the release's coverage end, so arrests in the
# final window cannot be matched to a later book-in: the detention columns are
# right-censored there (raised by the 1.1.0 Claude review).
MATCH_DAYS_AFTER_ARREST = 10
# This topic's window: the release's, ending MATCH_DAYS_AFTER_ARREST days
# early so every published arrest had its full follow-up window inside the
# detention records (an arrest on the new end date is matched through the
# release's last day).
COVERAGE: tuple[date, date] = (
    sh.ICE_COVERAGE[0],
    sh.ICE_COVERAGE[1] - timedelta(days=MATCH_DAYS_AFTER_ARREST),
)

# Figures this run computes for the contract prose.
RUN_STATS: dict[str, int] = {}


def truncation_prose() -> str:
    """Why the window ends early, with this run's dropped-arrest count."""
    release_end, end = sh.ICE_COVERAGE[1], COVERAGE[1]
    return (
        f"The release runs through {release_end.isoformat()}, but this dataset "
        f"stops {MATCH_DAYS_AFTER_ARREST} days earlier, on {end.isoformat()}: "
        "DDP matches an arrest to a stay booked in up to ten days after it, and "
        f"the detention records end on {release_end.isoformat()}, so an arrest "
        "in the final ten days could not be matched to a later book-in and "
        "would have counted as not detained. Those "
        f"{RUN_STATS.get('truncated_arrests', 0):,} Georgia arrests are removed "
        "from every column, counts included, rather than published with an "
        "understated detention rate; a later release will cover them."
    )


# =============================================================================
# 4. Read + prepare the arrest rows
# =============================================================================


def read_georgia_arrests(
    path: Path, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[str, int], str]:
    """Scan the national parquet once; return the Georgia rows, facts, release.

    Three plans share one scan via ``collect_all``: a national aggregate (row
    count, DDP drop-flag tally, detained tally, no-state tally), the no-state
    Atlanta-AOR tally (arrests that cannot be attributed to any state, for
    ``limitations``), and the Georgia slice with the state filter and column
    projection pushed into the parquet reader.

    ``read_bronze_file`` does not read parquet, and a parquet read cannot
    drop rows the way a CSV parser can, so there is no read-loss event to
    record; the whole-file row count on ``record_file`` is the raw count.
    """
    match = BRONZE_FILE_RE.match(path.name)
    if match is None:
        raise ValueError(f"unexpected bronze file name: {path.name}")
    release = match["release"]

    lf = pl.scan_parquet(path)
    schema = lf.collect_schema()
    missing = [c for c in BRONZE_COLUMNS + [AOR_COL] if c not in schema.names()]
    if missing:
        raise ValueError(f"{path.name}: missing expected bronze column(s) {missing}")

    national_plan = lf.select(
        pl.len().alias("rows"),
        pl.col(DEDUP_FLAG).fill_null(False).sum().alias("flagged"),
        pl.col(DEDUP_FLAG).null_count().alias("flag_null"),
        pl.col(DETAINED_COL).fill_null(False).sum().alias("detained"),
        pl.col(STATE_COL).is_null().sum().alias("no_state"),
    )
    no_state_plan = lf.filter(
        pl.col(STATE_COL).is_null() & (pl.col(AOR_COL) == ATLANTA_AOR)
    ).select(
        pl.len().alias("rows"),
        pl.col(DETAINED_COL).fill_null(False).sum().alias("detained"),
    )
    georgia_plan = lf.filter(pl.col(STATE_COL) == GEORGIA).select(BRONZE_COLUMNS)
    national, no_state, georgia = pl.collect_all(
        [national_plan, no_state_plan, georgia_plan]
    )

    facts = {
        "national_rows": int(national["rows"].item()),
        "national_flagged": int(national["flagged"].item()),
        "national_flag_null": int(national["flag_null"].item()),
        "national_detained": int(national["detained"].item()),
        "national_no_state": int(national["no_state"].item()),
        "no_state_rows": int(no_state["rows"].item()),
        "no_state_detained": int(no_state["detained"].item()),
    }
    n_rows = facts["national_rows"]

    # DDP already applied its duplicate rule to build this table, so the flag
    # must be uniformly false. A true or NULL flag means the release changed
    # its dedup semantics — stop rather than guess whether to re-apply the drop.
    if facts["national_flagged"] or facts["national_flag_null"]:
        raise RuntimeError(
            f"{path.name}: {DEDUP_FLAG} is not uniformly false "
            f"({facts['national_flagged']:,} true, {facts['national_flag_null']:,} "
            f"NULL of {n_rows:,}); this table is expected to be DDP-deduplicated"
        )
    logger.info(
        f"{path.name}: {n_rows:,} national rows, {DEDUP_FLAG} false on every row "
        f"(DDP-deduplicated; no further dedup applied); "
        f"{facts['national_detained']:,} led to a detention stay "
        f"({facts['national_detained'] / n_rows:.1%})"
    )
    logger.info(
        f"Georgia filter ({STATE_COL} == {GEORGIA!r}): kept {georgia.height:,} "
        f"of {n_rows:,} rows"
    )
    logger.info(
        f"{facts['national_no_state']:,} arrests carry no state at all "
        f"({facts['no_state_rows']:,} of them in the {ATLANTA_AOR}, "
        f"{facts['no_state_detained']:,} of those detained) and are in no "
        "state's count"
    )

    # The whole-file row count goes on the manifest (the file spans every
    # year, so it is keyed by the release's coverage-end year and stamped with
    # the release date as its era); per-year bronze counts are Georgia rows.
    manifest.record_file(
        path, int(release[:4]), f"ddp_release_{release}", n_rows, schema.names()
    )
    manifest.add_note(
        "source",
        {
            "bronze_file": str(path),
            "dedup": f"{DEDUP_FLAG} asserted false on all {n_rows:,} rows "
            "(DDP-deduplicated upstream; no drop applied here)",
            "national_rows": n_rows,
            "national_detained": facts["national_detained"],
            "national_no_state": facts["national_no_state"],
            "atlanta_aor_no_state": facts["no_state_rows"],
            "atlanta_aor_no_state_detained": facts["no_state_detained"],
        },
    )
    return georgia, facts, release


def _record_by_year(
    df: pl.DataFrame, manifest: TransformManifest, record: str, reason: str = ""
) -> None:
    """Call ``manifest.record_bronze`` / ``record_filtered`` once per year."""
    counts = df.group_by(pl.col("year").fill_null(0)).len().sort("year")
    for year, n in counts.iter_rows():
        if record == "bronze":
            manifest.record_bronze(int(year), int(n))
        else:
            manifest.record_filtered(int(year), int(n), reason)


def prepare_arrests(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia rows → arrests with gold keys and recoded categoricals.

    Order matters for the manifest: bronze counts are the Georgia rows per
    calendar year of ``apprehension_date`` (before any drop), then the
    coverage-window drop is recorded per year. There is no dedup step (see
    the module docstring).
    """
    df = sh.add_calendar_keys(df, EVENT_DATE)
    _record_by_year(df, manifest, "bronze")

    RUN_STATS["truncated_arrests"] = int(
        df.filter(
            pl.col(EVENT_DATE).is_between(
                COVERAGE[1], sh.ICE_COVERAGE[1], closed="right"
            )
        ).height
    )
    df = sh.filter_to_coverage(df, EVENT_DATE, COVERAGE, manifest)
    logger.info(
        f"Final {MATCH_DAYS_AFTER_ARREST} days removed: "
        f"{RUN_STATS['truncated_arrests']:,} Georgia arrests after "
        f"{COVERAGE[1].isoformat()} (no full ten-day detention follow-up)"
    )

    # The outcome flag feeds num_arrests_detained; a NULL would be neither
    # detained nor not-detained, and defaulting it either way would bias the
    # rate. None exist today — raise rather than pick a side.
    n_null_flag = df[DETAINED_COL].null_count()
    if n_null_flag:
        raise RuntimeError(
            f"{n_null_flag:,} Georgia row(s) have a NULL {DETAINED_COL}; the "
            "detention outcome must be true or false on every arrest"
        )
    n_detained = int(df[DETAINED_COL].sum())
    logger.info(
        f"Georgia: {df.height:,} arrests, {n_detained:,} led to a detention stay "
        f"({n_detained / df.height:.1%}), {df.height - n_detained:,} did not "
        "(kept — they are arrests like any other)"
    )

    # If citizenship were recorded only on the detention side, the non-detained
    # arrests would all land in `unknown`. Measure it rather than assume it
    # (it is 0 today) so the prose stays honest.
    cit_null = df.group_by(DETAINED_COL).agg(
        pl.col("citizenship_country").null_count().alias("n")
    )
    for detained, n in cit_null.iter_rows():
        if n:
            logger.warning(
                f"{n:,} Georgia arrest(s) with {DETAINED_COL}={detained} have a NULL "
                "citizenship_country → mapped to 'unknown'"
            )

    # Recode the four categoricals onto the shared/topic vocabularies. Every
    # replace_strict raises on a label its map does not carry (no silent NULL);
    # citizenship routes unlisted countries to `other` by design.
    return df.with_columns(
        pl.col("gender")
        .replace_strict(GENDER_STRICT_MAP, return_dtype=pl.Utf8)
        .alias("demographic"),
        pl.col("apprehension_criminality")
        .replace_strict(sh.CRIMINALITY_MAP)
        .alias("criminality"),
        pl.col("apprehension_method_simple")
        .replace_strict(APPREHENSION_METHOD_GROUP_MAP)
        .alias("apprehension_method_group"),
        sh.citizenship_key_expr("citizenship_country").alias("citizenship_country_key"),
    )


# =============================================================================
# 5. State cube on the complete grid
# =============================================================================


def build_state_grid(arrests: pl.DataFrame) -> pl.DataFrame:
    """Full marginal cross product of the state categoricals, zero-filled.

    Both counts are aggregated in the cube and zero-filled on the grid; the
    rate is computed AFTER filling so a cell with no arrests is NULL (the
    rate is undefined there) rather than 0/0.
    """
    events = arrests.select(
        "year",
        "month",
        "demographic",
        "criminality",
        "apprehension_method_group",
        pl.col("citizenship_country_key").alias("citizenship_country"),
        DETAINED_COL,
    )
    cube = sh.cube_aggregate(
        events,
        fixed_keys=["year"],
        cube_cols=CUBE_COLUMNS,
        aggs=[
            pl.len().cast(pl.Int64).alias("num_arrests"),
            pl.col(DETAINED_COL).cast(pl.Int64).sum().alias("num_arrests_detained"),
        ],
    )
    grid = sh.complete_grid(sh.state_time_frame(COVERAGE), GRID_VALUES)
    state = sh.fill_grid(
        grid, cube, keys=["year"] + CUBE_COLUMNS, zero_cols=COUNT_COLUMNS
    )
    logger.info(
        f"State grid: {grid.height:,} cells, {cube.height:,} populated by the cube, "
        f"{grid.height - cube.height:,} zero-filled"
    )
    # State-only topic: no arrest-county column exists in the source.
    return state.with_columns(
        pl.when(pl.col("num_arrests") > 0)
        .then(pl.col("num_arrests_detained") / pl.col("num_arrests"))
        .otherwise(None)
        .cast(pl.Float64)
        .alias(RATE_COLUMN),
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def record_categoricals(
    arrests: pl.DataFrame, gold: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Record every recode against the raw bronze column and the FINAL gold column.

    The gold series is post-cube so ``gold_values_produced`` matches the
    contract enum (which includes the `all` marginal). The maps are the
    effective raw → key entries; `all` is never a bronze label.
    """
    manifest.record_categorical(
        "demographic", GENDER_MANIFEST_MAP, arrests["gender"], gold["demographic"]
    )
    manifest.record_categorical(
        "criminality",
        sh.CRIMINALITY_MAP,
        arrests["apprehension_criminality"],
        gold["criminality"],
    )
    manifest.record_categorical(
        "apprehension_method_group",
        APPREHENSION_METHOD_GROUP_MAP,
        arrests["apprehension_method_simple"],
        gold["apprehension_method_group"],
    )
    manifest.record_categorical(
        "citizenship_country",
        sh.effective_map(
            arrests["citizenship_country"],
            sh.citizenship_key_expr("citizenship_country"),
        ),
        arrests["citizenship_country"],
        gold["citizenship_country"],
    )


# =============================================================================
# 6. Contract prose + quality checks
# =============================================================================


def _partition_check(
    name: str, part_col: str, violation_op: str, description: str
) -> dict:
    """One-scan pivot check: SUM of a categorical's parts vs its `all` row.

    Checks BOTH counts in the same scan (each is a count over the same
    arrests, so each partitions identically). ``violation_op`` is the
    comparison that flags a violation (`<>` for an exact partition, `>` for a
    parts-within-total bound). Conditional aggregation, never a self-join
    (§15b).
    """
    keys = ", ".join(k for k in STATE_KEYS if k != part_col)
    pivots = ", ".join(
        f"MAX(CASE WHEN {part_col} = 'all' THEN {m} END) AS total_{m}, "
        f"SUM(CASE WHEN {part_col} <> 'all' THEN {m} END) AS parts_{m}"
        for m in COUNT_COLUMNS
    )
    violations = " OR ".join(
        f"(total_{m} IS NOT NULL AND parts_{m} IS NOT NULL "
        f"AND parts_{m} {violation_op} total_{m})"
        for m in COUNT_COLUMNS
    )
    query = (
        "SELECT COUNT(*) FROM ("
        f"SELECT {keys}, {pivots} "
        "FROM {object} WHERE county_fips IS NULL "
        f"GROUP BY {keys}"
        f") WHERE {violations}"
    )
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": query,
        "mustBe": 0,
    }


def _grid_completeness_check() -> dict:
    """The state grid is exactly the coverage time frame × every categorical.

    Partition sums cannot see a missing *zero* cell or an out-of-window month
    (both leave every sum unchanged), so this check enumerates the expected
    (year, month) slots from the coverage window and requires each to hold
    exactly one row per categorical combination — and no other slot to exist.
    """
    frame = sh.state_time_frame(COVERAGE).sort(["year", "month"])
    slots = ", ".join(f"({y}, '{m}')" for y, m in frame.iter_rows())
    expected = 1
    for values in GRID_VALUES.values():
        expected *= len(values)
    query = (
        "SELECT COUNT(*) FROM ("
        "SELECT e.year IS NULL AS extra, g.n "
        f"FROM (VALUES {slots}) AS e(year, month) "
        "FULL OUTER JOIN ("
        "SELECT year, month, COUNT(*) AS n FROM {object} "
        "WHERE county_fips IS NULL GROUP BY year, month"
        ") AS g ON e.year = g.year AND e.month = g.month"
        f") WHERE extra OR n IS NULL OR n <> {expected}"
    )
    return {
        "name": "state_grid_complete_for_coverage",
        "description": (
            f"Structural: every (year, month) slot of the coverage window "
            f"({COVERAGE[0].isoformat()} to {COVERAGE[1].isoformat()}, "
            f"plus one 'all' slot per year; {frame.height} slots) holds exactly "
            f"{expected} rows — one per categorical combination — and no slot "
            "outside the window exists. A missing zero cell or a stray month "
            "would otherwise pass every partition-sum check."
        ),
        "dimension": "completeness",
        "query": query,
        "mustBe": 0,
    }


QUALITY_CHECKS = [
    _grid_completeness_check(),
    {
        "name": "month_in_vocabulary",
        "description": (
            "month is 'all' (the calendar-year total) or a zero-padded '01'–'12'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE month IS NULL OR month NOT IN ("
            + ", ".join(f"'{m}'" for m in MONTH_VALUES)
            + ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_fips_always_null",
        "description": (
            "Structural: this is a state-only topic (the source has no arrest-"
            "county field), so county_fips is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "detained_within_arrests",
        "description": (
            "num_arrests_detained never exceeds num_arrests: the detained arrests "
            "are a subset of the arrests in every cell."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_arrests IS NOT NULL AND "
            "num_arrests_detained IS NOT NULL AND num_arrests_detained > num_arrests"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_reconciles",
        "description": (
            "detention_rate_after_arrest equals num_arrests_detained / num_arrests "
            "(within 1e-6) wherever it is published."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE detention_rate_after_arrest IS NOT "
            "NULL AND num_arrests > 0 AND ABS(detention_rate_after_arrest - "
            "num_arrests_detained * 1.0 / num_arrests) > 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_null_only_when_zero_arrests",
        "description": (
            "Co-null rule: detention_rate_after_arrest is NULL exactly when "
            "num_arrests is 0 (the rate is undefined, not suppressed) and "
            "published on every cell with at least one arrest."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE (detention_rate_after_arrest IS "
            "NULL) <> (COALESCE(num_arrests, 0) = 0)"
        ),
        "mustBe": 0,
    },
    _partition_check(
        "gender_parts_within_total",
        "demographic",
        ">",
        "male + female never exceeds the all row (for both counts) within each "
        "(year, month, criminality, apprehension_method_group, "
        "citizenship_country) cell; the gap is arrests recorded with gender "
        "Unknown, which count toward all only.",
    ),
    _partition_check(
        "criminality_parts_sum_to_total",
        "criminality",
        "<>",
        "Exact partition: the three criminality values sum to the all row for "
        "both counts in every cell (apprehension_criminality has no NULLs in "
        "the source).",
    ),
    _partition_check(
        "apprehension_method_group_parts_sum_to_total",
        "apprehension_method_group",
        "<>",
        "Exact partition: the four apprehension_method_group values sum to the "
        "all row for both counts in every cell (apprehension_method_simple has "
        "no NULLs in the source).",
    ),
    _partition_check(
        "citizenship_country_parts_sum_to_total",
        "citizenship_country",
        "<>",
        "Exact partition: the named countries + other + unknown sum to the all "
        "row for both counts in every cell (a NULL source country is mapped to "
        "unknown).",
    ),
    _partition_check(
        "months_sum_to_annual_total",
        "month",
        "<>",
        "Exact partition in time: the twelve monthly rows sum to the month = "
        "'all' calendar-year row for both counts in every cell (every arrest "
        "has a date).",
    ),
]


def _dedup_and_georgia_prose(release: str, retained: int) -> str:
    """Dedup + Georgia-definition sentences, with arrest-file figures if known."""
    figures = ARREST_FILE_FIGURES.get(release)
    if figures is None:
        return (
            "Arrests are deduplicated by DDP to one per 24-hour episode (ICE "
            "records some arrests more than once; duplicate_drop_row is false on "
            f"every row of this table), leaving {retained:,} Georgia arrests. "
            "Georgia is defined by DDP's apprehension_state_filled_in field: "
            "where ICE's own state field is blank, DDP infers the state from "
            "the event landmark. "
        )
    return (
        "Arrests are deduplicated by DDP to one per 24-hour episode (ICE records "
        f"some arrests more than once): ICE's raw arrest file for the {release} "
        f"release has {figures['georgia_rows']:,} Georgia rows, of which DDP's "
        f"duplicate_drop_row flag drops {figures['dropped']:,}, leaving "
        f"{retained:,} arrests. Georgia is defined by DDP's "
        f"apprehension_state_filled_in field; {figures['back_filled']:,} of the "
        f"{retained:,} arrests carry no state in ICE's own field and are "
        "attributed to Georgia by DDP's inference from the event landmark. "
    )


def build_limitations(
    *,
    release: str,
    retained: int,
    detained: int,
    national_no_state: int,
    no_state_rows: int,
    no_state_detained: int,
    unknown_gender: int,
    named_share: float,
    cit_null_non_detained: int,
) -> str:
    """Contract ``limitations`` with this run's reconciliation figures inlined."""
    start, end = COVERAGE
    no_state_rate = no_state_detained / no_state_rows if no_state_rows else 0.0
    cit_clause = (
        ""
        if cit_null_non_detained == 0
        else (
            f" {cit_null_non_detained:,} arrests that led to no detention stay "
            "have no recorded citizenship and sit in 'unknown', so the detention "
            "rate for 'unknown' is understated relative to named countries."
        )
    )
    return (
        "Years are CALENDAR years of the arrest date (with a month column), "
        "not federal fiscal years. ICE and the Deportation Data Project report "
        "by fiscal year (October 1 to September 30), so a figure here will not "
        f"match a published 'FY{end.year}' number. Coverage is "
        f"{start.isoformat()} through {end.isoformat()}: calendar {start.year} "
        f"is October–December only and {end.year} stops on "
        f"{end.strftime('%-d %B')}, so both end years are partial and a trend "
        "line of counts dips at each end for that reason alone. "
        + _dedup_and_georgia_prose(release, retained)
        + "The ICE 'Atlanta' area of responsibility also covers North and South "
        "Carolina and is not used as the filter. "
        f"Nationally, {national_no_state:,} deduplicated arrests carry no state "
        f"at all ({no_state_rows:,} of them made by the Atlanta area of "
        "responsibility) and are counted in no state's series, so the Georgia "
        "figures are a floor; that gap is proportionally largest before 2025. "
        f"The Atlanta no-state arrests' detention rate ({no_state_rate:.0%}) is "
        "well below Georgia's, so the published rate would be slightly lower "
        "if they could be placed. "
        "DETENTION COLUMNS. num_arrests_detained and detention_rate_after_arrest "
        "come from DDP's match of each arrest to an ICE detention stay: a stay "
        "whose book-in falls between five days before and ten days after the "
        "arrest, keeping the closest when several fit. DDP describes this as an "
        "imperfect method that works most of the time, so the detention rate "
        "is an ESTIMATE of the share of arrests that led to detention, not an "
        f"exact administrative figure ({detained:,} of {retained:,} Georgia "
        f"arrests, {detained / retained:.1%}, were matched to a stay). "
        + truncation_prose()
        + " Scope, "
        "in DDP's own words: 'there are many detention stays that start "
        "without an ICE arrest (most often at the border, with a CBP arrest), "
        "and those detention stays are not included here.' These columns "
        "describe what followed ICE arrests made in Georgia; they are not a "
        "count of people detained in Georgia. "
        "The source has no arrest-county field, so this dataset is STATE-ONLY: "
        "county_fips is NULL on every row and there is no county breakdown. "
        "State rows are a complete grid of every month × category combination, "
        "so a 0 count means no arrest matched that cell (zero is real; no "
        "suppression is applied at state grain), and "
        "detention_rate_after_arrest is NULL only where num_arrests is 0. "
        "Rates over a handful of arrests swing widely — check num_arrests before "
        "comparing cells. month = 'all' is the calendar-year total; every "
        "categorical's 'all' value is its total, so filter each to 'all' except "
        "the one you are breaking out, or the same arrest is counted on several "
        "rows. "
        "demographic is ICE's own gender determination (male/female), not "
        f"self-reported; the {unknown_gender:,} arrests recorded with gender "
        "Unknown count toward 'all' only, so male + female is slightly below "
        f"all. citizenship_country names the {N_NAMED_COUNTRIES} countries most "
        "frequent among Georgia records across the ICE and immigration-court "
        f"sources (about {named_share:.0%} of Georgia arrests); every other "
        "country is 'other' and an unrecorded country is 'unknown'."
        f"{cit_clause} "
        "CHANGE IN VERSION 1.1.0: this dataset is now built from DDP's table "
        "joining each arrest to its detention stay, not from ICE's arrest file "
        "alone. The arrests are the same and every total, month, criminality "
        "and apprehension_method_group count is unchanged, but for arrests "
        "that led to detention the joined record carries DDP's detention-side "
        "gender and citizenship. In the 2026-08-06 release that changed the "
        "gender of 292 arrests (Unknown fell from 215 to 55) and the "
        "citizenship of 109, so gender cells moved by up to about 100 arrests "
        "(the 2025 male total rose by 101) and citizenship cells by up to 8 "
        "(up to 32 when also broken out by gender) against version 1.0.0. "
        "criminality and apprehension_method_group are ICE's own "
        "classifications at the time of arrest, as recoded by DDP."
    )


# The contract's column declaration — same order as STANDARD_COLUMNS minus
# detail_level (the emitter projects it straight into schema[0].properties).
_START, _END = COVERAGE
COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "Calendar year of the arrest date (apprehension_date) — NOT "
            f"the federal fiscal year. The date is Eastern time: ICE records "
            "local time (DDP labels it UTC) and every arrest here was made in "
            f"Georgia. {_START.year} covers October–December "
            f"only; {_END.year} runs through {_END.isoformat()}, ten days before "
            "the release ends (see limitations)."
        ),
    },
    {
        "name": "month",
        "type": "string",
        "nullable": False,
        "validValues": MONTH_VALUES,
        "example": "all",
        "short_description": (
            "'all' is the calendar-year total; '01'–'12' is the arrest month."
        ),
        "description": (
            "Arrest month as a zero-padded '01'–'12', or 'all' for the "
            "calendar-year total. The twelve monthly rows' counts sum exactly "
            "to the 'all' row. Pin to 'all' for annual figures."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": None,
        "description": (
            "Always NULL: the source has no arrest-county field, so this "
            "dataset is published at state grain only. Kept for the "
            "immigration domain's shared key shape (FK to the counties "
            "dimension when populated)."
        ),
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": sh.DEMOGRAPHIC_VALUES,
        "example": "all",
        "short_description": ("Gender as determined by ICE: all, female, or male."),
        "description": (
            "Demographic key (FK to the demographics dimension): 'all', "
            "'female', or 'male'. Gender here is ICE's own determination, "
            "not self-reported. Since version 1.1.0 it comes from DDP's joined "
            "arrest-stay record, which carries the detention-side value for "
            "detained arrests, so some gender cells differ from version 1.0.0 "
            "by up to about 100 arrests. Arrests recorded with gender "
            "'Unknown' count toward 'all' only, so female + male is at most "
            "'all'."
        ),
    },
    {
        "name": "criminality",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["criminality"],
        "example": "all",
        "short_description": (
            "ICE's criminal-history classification at arrest; 'all' is the total."
        ),
        "description": (
            "ICE's criminality classification at the time of arrest: "
            "'convicted_criminal' (a criminal conviction on record), "
            "'pending_criminal_charges', or 'other_immigration_violator' "
            "(no known conviction or pending charge). 'all' is the total; "
            "the three parts' counts sum exactly to it."
        ),
    },
    {
        "name": "apprehension_method_group",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["apprehension_method_group"],
        "example": "all",
        "short_description": (
            "How the arrest was made: at large, custodial (from a jail or "
            "prison), 287(g), or other."
        ),
        "description": (
            "How the arrest was made, using the Deportation Data Project's "
            "four-way grouping of ICE's 28 apprehension-method codes: "
            "'at_large_arrest' (in the community, e.g. fugitive operations "
            "and non-custodial arrests), 'custodial_arrest' (taken into ICE "
            "custody from a jail or prison, including the Criminal Alien "
            "Program), '287g_program' (arrests made under a 287(g) "
            "agreement with a local law-enforcement agency), or 'other'. "
            "'all' is the total; the four parts' counts sum exactly to it."
        ),
    },
    {
        "name": "citizenship_country",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["citizenship_country"],
        "example": "all",
        "short_description": (
            f"Country of citizenship: the {N_NAMED_COUNTRIES} most common among "
            "Georgia records, plus other and unknown."
        ),
        "description": (
            "Country of citizenship as recorded on DDP's joined arrest-stay "
            "record (since version 1.1.0; it carries the detention-side value "
            "for detained arrests, so some cells differ from version 1.0.0 by "
            "up to 8 arrests, more where gender is also broken out), keyed to "
            f"the {N_NAMED_COUNTRIES} countries most "
            "frequent among "
            "Georgia records across the ICE and immigration-court sources; "
            "every other country is 'other' and an unrecorded country is "
            "'unknown'. Recorded for detained and non-detained arrests alike. "
            "'all' is the total; the parts' counts sum exactly to it. Not a "
            "demographic — this column has no FK to the demographics dimension."
        ),
    },
    {
        "name": "num_arrests",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "nullable": False,
        "example": 11163,
        "short_description": "Number of ICE arrests in the cell.",
        "description": (
            "Number of ICE administrative arrests in Georgia in the cell, as "
            "DDP deduplicated them (one arrest per 24-hour episode). Counts "
            "arrests, not people: a person arrested twice is two arrests. 0 "
            "means no arrest matched the cell (the state grid is complete; no "
            "suppression is applied)."
        ),
    },
    {
        "name": "num_arrests_detained",
        "type": "int64",
        "unit": "count",
        "nullable": False,
        "example": 9591,
        "short_description": (
            "How many of the cell's arrests led to a stay in ICE detention."
        ),
        "description": (
            "Number of the cell's arrests that DDP matched to an ICE detention "
            "stay (a book-in between five days before and ten days after the "
            "arrest, closest match kept) — a subset of num_arrests, so it never "
            "exceeds it. An estimate: the match is approximate, and detention "
            "stays that did not begin with an ICE arrest are out of scope. 0 "
            "means none of the cell's arrests was matched to a stay (or the "
            "cell has no arrests). " + truncation_prose()
        ),
    },
    {
        "name": RATE_COLUMN,
        "type": "float64",
        "unit": "proportion",
        "example": 0.8592,
        "null_meaning": (
            "num_arrests is 0 in this cell, so the rate is undefined; never "
            "suppression."
        ),
        "short_description": (
            "Share of the cell's ICE arrests that led to a detention stay (0–1)."
        ),
        "description": (
            "Share of the cell's ICE arrests that led to an ICE detention stay: "
            "num_arrests_detained / num_arrests, on a 0–1 scale. An estimate — "
            "DDP's arrest-to-stay match is approximate (book-in within five "
            "days before to ten days after the arrest). NULL only where "
            "num_arrests is 0; never suppressed. Rates over a handful of "
            "arrests swing widely — check num_arrests before comparing cells. "
            + truncation_prose()
        ),
    },
]


def _prose_figures(
    arrests: pl.DataFrame,
    combined: pl.DataFrame,
    facts: dict[str, int],
    release: str,
) -> dict:
    """Figures the contract prose inlines, all computed from this run."""
    named_share = 1 - (
        arrests.filter(
            pl.col("citizenship_country_key").is_in(["other", "unknown"])
        ).height
        / arrests.height
    )
    annual = (
        combined.filter(
            (pl.col("month") == sh.ALL)
            & pl.all_horizontal([pl.col(c) == sh.ALL for c in CUBE_COLUMNS[1:]])
        )
        .select("year", *METRIC_COLUMNS)
        .sort("year")
    )
    logger.info(f"Annual Georgia totals:\n{annual}")

    return {
        "release": release,
        "retained": arrests.height,
        "detained": int(arrests[DETAINED_COL].sum()),
        "national_no_state": facts["national_no_state"],
        "no_state_rows": facts["no_state_rows"],
        "no_state_detained": facts["no_state_detained"],
        "unknown_gender": int(arrests["demographic"].is_null().sum()),
        "named_share": named_share,
        "cit_null_non_detained": int(
            arrests.filter(~pl.col(DETAINED_COL))["citizenship_country"].null_count()
        ),
    }


def emit_contract(
    arrests: pl.DataFrame,
    combined: pl.DataFrame,
    facts: dict[str, int],
    release: str,
) -> None:
    """Emit the ODCS contract with this run's figures inlined in the prose."""
    start, end = COVERAGE
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="ICE Arrests in Georgia",
        summary=(
            "Monthly counts of ICE arrests made in Georgia since October 2022 and "
            "the share that led to ICE detention, by gender, criminal history, "
            "arrest method, and citizenship."
        ),
        description=(
            "Count of U.S. Immigration and Customs Enforcement (ICE) "
            "administrative arrests made in Georgia, by calendar year and month, "
            "with the number and share of those arrests that led to a stay in "
            "ICE detention. Built from the Deportation Data Project's table "
            "joining each ICE arrest (person-level records ICE released under "
            "FOIA, deduplicated by DDP) to the detention stay it led to, if any. "
            "Each arrest is counted once and broken out by ICE's gender "
            "determination, criminality at arrest (convicted, pending charges, "
            "or other immigration violator), how the arrest was made (at-large, "
            "custodial, 287(g) program, other), and country of citizenship. "
            "State-level only: the source has no arrest-county field. The "
            "detention share is a DDP estimate from an approximate arrest-to-"
            "stay match; detention stays that did not begin with an ICE arrest "
            "(most border arrests) are out of scope."
        ),
        columns=COLUMNS,
        source=(
            "Deportation Data Project — ICE arrests joined to detention stays "
            "(ICE records released under FOIA in Hausman v. ICE, deduplicated "
            "and matched by DDP)"
        ),
        source_url="https://deportationdata.org/data/processed/ice.html",
        update_frequency="irregular",
        year_range=(start.year, end.year),
        limitations=build_limitations(
            **_prose_figures(arrests, combined, facts, release)
        ),
        suppressed_to_null=False,
        zero_is_real=True,
        quality_checks=QUALITY_CHECKS,
        default_detail="states",
        # 1.1.0 (2026-09): additive - `num_arrests_detained` and
        # `detention_rate_after_arrest` merged in from the retired
        # `ice_arrests_with_detention_stays` topic; built from its joined
        # source (gender/citizenship cells shift slightly; see limitations).
        version="1.1.0",
        search_aliases={
            "en": [
                "ICE raids",
                "immigration raids",
                "immigration arrests",
                "immigrant arrests",
                "migrant arrests",
                "undocumented immigrants arrested",
                "deportation arrests",
                "at-large arrests",
                "arrests leading to detention",
                "immigrants and crime",
            ],
            "es": [
                "redadas de ICE",
                "redada migratoria",
                "detenciones de ICE",
                "detención tras arresto",
                "arrestos de inmigrantes",
                "migrantes arrestados",
                "indocumentados arrestados",
                "la migra",
                "crimen e inmigración",
                "delito y deportación",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    paths = sorted(
        p for p in BRONZE_DIR.glob("*.parquet") if BRONZE_FILE_RE.match(p.name)
    )
    if len(paths) != 1:
        raise RuntimeError(
            f"expected exactly one dated {SOURCE_TOPIC} release in {BRONZE_DIR}, "
            f"found {[p.name for p in paths]}"
        )

    raw, facts, release = read_georgia_arrests(paths[0], manifest)
    arrests = prepare_arrests(raw, manifest)

    # Reconcile to 1.0.0's Georgia count for the same release: report, never
    # force (the arrest file itself is no longer read).
    previous = PREVIOUS_GEORGIA_ARRESTS.get(release)
    if previous is not None and arrests.height != previous:
        logger.warning(
            f"Georgia arrests ({arrests.height:,}) differ from 1.0.0's count "
            f"({previous:,}) for release {release}: difference "
            f"{arrests.height - previous:+,}"
        )
    elif previous is not None:
        logger.info(
            f"Georgia arrests ({arrests.height:,}) reconcile exactly to 1.0.0's "
            f"count for release {release}"
        )

    state = build_state_grid(arrests)
    record_categoricals(arrests, state, manifest)

    combined = pl.concat(harmonize_columns([state], STANDARD_COLUMNS, TARGET_TYPES))

    # The grid guarantees one row per key, so the collision guard and the
    # dedup are formalities; sort_col=num_arrests keeps the tie-break explicit.
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    combined = deduplicate_by_levels(
        combined, {"state": STATE_KEYS}, sort_col="num_arrests"
    )
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # §4b: no masks — see the module docstring.

    # The rate is NULL wherever a grid cell has zero arrests, so its per-year
    # NULL rate tracks how sparsely each year fills the grid (2022 is three
    # months of 623 arrests). A spike here is structural, not data loss.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(
        combined, required_non_null=["year", "month", "demographic", "detail_level"]
    )

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(arrests, combined, facts, release)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
