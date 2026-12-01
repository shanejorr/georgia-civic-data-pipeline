"""Transform ICE removal records (Deportation Data Project) into gold.

Source: four FOUO Excel workbooks (federal fiscal years 2023-2026; 1,250,386
rows in total) of every removal ICE carried out nationally, one row per
removal, as ICE produced them under FOIA (*Hausman v. ICE*) with no DDP
processing. The transform keeps the rows whose originating arrest was recorded
in Georgia (`Apprehension State == 'GEORGIA'`, 13,923 rows) and aggregates
them into the sub_topic's shared **state-only** gold shape
(`src/etl/immigration/CLAUDE.md`, "Gold shape"): calendar `year` x `month`
(`all` + each month) x `demographic` x `criminality` x `ice_program` x
`citizenship_country` as a full cross product on the complete coverage time
frame, zero-filled (a state zero is real), with `num_removals` = the number of
removal rows in the cell. There is no county grain: the source has no county
column and `Apprehension City` (72% null, case-inconsistent, contaminated with
detention towns such as Lumpkin) cannot support one, so no disclosure-control
suppression applies.

Measure family (data-cleaning-standards §2a): ONE - the removal headcount.
`num_removals` is the only metric and the key metric (the topic *is* a
headcount); `criminality`, `ice_program` and `citizenship_country` are grain
categoricals of the same event, not separate events.

Decisions (verified against the bronze on 2026-09-06):

- **Georgia is thin and skewed by construction.** `Apprehension State` is NULL
  on 71.7% of national rows (896,039), and that NULL is not random: 829,606 of
  the 832,219 CBP rows (99.7%) carry no state, against 66,433 of the 418,167
  ICE rows (15.9%). A state filter therefore selects almost only interior (ICE)
  arrests - Georgia's 13,923 rows split ICE 13,913 / CBP 10 while the nation
  splits CBP 66.6% / ICE 33.4%. The Georgia figure is a floor on removals that
  began in Georgia, and the contract's `limitations` say so.
- **The floor is low, and the CBP label is not a border marker** (measured
  2026-09-30 by linking each removal to the same person's ICE arrest in the
  DDP joined arrests file; `ARREST_LINKAGE` below). 7,930 removals outside
  this count (57% more) link to an ICE arrest recorded in Georgia, 48-65% more
  in every full calendar year; 7,026 have a blank state and 5,838 are labeled
  CBP. Nationally 7.7% of CBP-labeled removals departing before 2025 link to
  an interior ICE arrest, against 57.4% of those departing from July 2025.
  The served filter is unchanged; `limitations` states the shortfall. The
  figures are pinned to the release they were measured on, and
  `build_limitations` raises when the Georgia count no longer matches it.
- **`Arresting Agency` is NOT a categorical here** (a reversal of the first
  build, 2026-09-06): it is an exact partition and the one column no sibling
  topic has, but for Georgia it is empty by construction - 13,913 ICE / 10 CBP
  - so a partition value that is zero in 99.9% of state cells took one of the
  three categorical slots. The slot now holds `ice_program` (the program that
  produced the removal: CAP 58%, Fugitive Operations 19%, the 287(g) jail
  program 8.5%, ...), and the CBP/ICE fact is stated in `limitations`, which
  is still what stops a Georgia total being compared against a national
  headline that is two-thirds CBP-labeled removals (a label that, from mid-2025,
  mostly marks interior ICE arrests; see the bullet above).
- **The `Final Program` / `Final Program Code` headers are swapped in the
  source** (bronze doc consideration 1): the column *named* `Final Program`
  holds the short codes (`BP`, `CAP`, `FUG`, `287`, `TFM`, ...) and the column
  *named* `Final Program Code` holds the labels (`Border Patrol`, `ERO Criminal
  Alien Program`, `287G Program`, ...). `_check_program_columns` detects this
  by content on every workbook - it requires `Border Patrol` in the
  `...Code` column and `BP` in the `...Program` column and a 1:1 code<->label
  pairing - and raises if a future release fixes the headers, so `ice_program`
  (mapped from the LABEL column) cannot silently invert. **The `Latest
  Apprehension Program` pair is NOT swapped** (the bronze doc says it is):
  `Latest Apprehension Program` holds the labels and `Latest Apprehension
  Program Code` the codes. Only the Final pair feeds gold.
- **287(g) code-vs-label (bronze doc consideration 10) - no discrepancy.**
  The doc compared the *Final Program* code `287` (11,376) against the
  *Latest Apprehension Program* labels `287G Program` (8,340) + `287g Task
  Force` (1,076) - two different fields (the program at removal vs the
  program at the person's most recent apprehension). Within the Final pair
  the pairing is exact on all 1,250,386 rows: `287` <-> `287G Program` 11,376
  and `TFM` <-> `287g Task Force` 1,939 (the 33 codes and 33 labels are a
  bijection). The bare code `287` is therefore the jail-enforcement program
  alone, NOT the union of both 287(g) programs; the task-force model has its
  own code `TFM`. `ice_program` maps the label column through the shared
  `ICE_PROGRAM_MAP` (extended with the five HSI/intelligence labels seen in
  Georgia - `Intelligence` 38, `Non-User Fee Investigations` 24, `HSI Criminal
  Arrest Only` 9, `User Fee Investigations` 6, `Joint Terrorism Task Force` 4
  - all `other`). Georgia's Final Program labels: `ERO Criminal Alien Program`
  8,086, `Fugitive Operations` 2,595, `287G Program` 1,178, `287g Task Force`
  72.
- **Year is the calendar year of `Departed Date`** (zero nulls; Georgia range
  2022-10-03 -> 2026-08-05), not the workbook's fiscal-year label;
  `filter_to_coverage` enforces the release's 2022-10-01 -> 2026-08-06 window
  (it drops nothing today and stays as the guard for a future release).
- **Dedup**: rows identical on all 35 source columns are collapsed
  (`unique`) - 870 nationally, none among the Georgia rows - and recorded per
  calendar year with `record_filtered` when any drop. There is no second dedup:
  `Anonymized Unique Identifier` is person-level and a person removed twice is
  two removals.
- **§4b: no value masks.** The only column promoted from bronze is `Departed
  Date`, which is clean. The corrupt dates the bronze doc lists (`Apprehension
  Date` year 0001, `Entry Date` 8017, `MSC Charge Date` 0002, `MSC Conviction
  Date` 0004, `Final Order Date` 1919) and `Birth Year` are not promoted, so
  no mask is invented for them; the only drop is the coverage filter.
- **Dedup tie-break**: `deduplicate_by_levels(..., sort_col="num_removals")`
  is a formality - the grid is a complete cross product built by
  `complete_grid`, so no natural key can repeat; the guard
  `assert_no_natural_key_collisions` runs first regardless.
- **Manifest categoricals** are recorded against the *final* gold column, so
  `gold_values_produced` includes the cube's `all` marginal. `Gender =
  'Unknown'` is recorded as `-> all` because those removals count in the `all`
  demographic row only (no unknown-gender key exists in the demographics
  dimension).

Source quirks left alone: the column is literally spelled `Progrocessing
Disposition` in the workbooks (not published; the bronze is not "fixed").
`Alien File Number` holds only the FOIA exemption marker `(b)(6), (b)(7)(c)`
and `Anonymized Unique Identifier` is PII; both are dropped right after the
exact-row dedup and neither is used.

Usage:
    uv run python -m src.etl.immigration.deportation_data.ice_removals.transform
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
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

TOPIC = "ice_removals"
BRONZE_DIR = Path("data/bronze/immigration/deportation_data/ice_removals")
GOLD_DIR = Path("data/gold/immigration/ice_removals")

# `2026-08-06_Hausman_REM_FY2023_LESA-STU_FINAL Highlighted.xlsx` - the FY is
# provenance only (the workbook's fiscal-year cut); gold `year` comes from the
# event date.
FILE_RE = re.compile(r"_REM_FY(?P<fy>\d{4})_")

GEORGIA = "GEORGIA"

# Source columns the transform reads. Everything else in the 35-column sheet
# is dropped right after the exact-row dedup (which needs every column).
SRC_DATE = "Departed Date"
SRC_STATE = "Apprehension State"
SRC_AGENCY = "Arresting Agency"
SRC_CRIMINALITY = "Case Criminality"
SRC_CITIZENSHIP = "Citizenship Country"
SRC_GENDER = "Gender"
SOURCE_COLUMNS = [
    SRC_DATE,
    SRC_STATE,
    SRC_AGENCY,
    SRC_CRIMINALITY,
    SRC_CITIZENSHIP,
    SRC_GENDER,
    "Final Program Code",  # holds the LABEL (swapped header); -> ice_program
]

# The swapped program pair (bronze doc consideration 1; module docstring). The
# names below say what each column HOLDS, not what its header says. The LABEL
# column feeds `ice_program`; `_check_program_columns` guards the swap so the
# recode cannot silently invert.
SRC_PROGRAM_LABEL = "Final Program Code"  # header says code, holds the LABEL
SRC_PROGRAM_CODE = "Final Program"  # header says label, holds the CODE
PROGRAM_SENTINEL_LABEL = "Border Patrol"
PROGRAM_SENTINEL_CODE = "BP"
PROGRAM_287G_LABELS = ("287G Program", "287g Task Force")

# =============================================================================
# 2. Normalization maps (topic-specific)
# =============================================================================

# Which agency made the originating arrest - counted for `limitations` only
# (Georgia: 13,913 ICE / 10 CBP; module docstring). Strict - a third value raises.
ARRESTING_AGENCY_MAP: dict[str, str] = {"CBP": "cbp", "ICE": "ice"}

# ICE's gender field, strict: `Unknown` -> NULL so the cube counts those
# removals toward the `all` demographic only (the demographics dimension has
# no unknown-gender key); any label outside these three raises. The manifest
# records the same rule with `Unknown -> all` so the reviewer sees where the
# rows went.
GENDER_STRICT_MAP: dict[str, str | None] = {**sh.GENDER_MAP, "Unknown": None}
GENDER_MANIFEST_MAP: dict[str, str] = {**sh.GENDER_MAP, "Unknown": sh.ALL}

# Arrest-linkage figures the contract's `limitations` quote. They come from a
# one-off analysis outside this transform (2026-09-30): every national removal
# linked to the same person's ICE arrest in
# `ice_arrests_with_detention_stays/` (anonymized ID; DDP's stay link, then the
# removal's own Apprehension Date +-1 day, then a book-in window). The
# transform does not read the arrests bronze, so it cannot recompute them;
# `georgia_counted` pins them to the release they describe and
# `build_limitations` raises when this run's Georgia count differs - re-measure
# and update the block before re-emitting the contract on a new release.
ARREST_LINKAGE: dict[str, int | float | str] = {
    "release": "2026-08-06",
    "georgia_counted": 13_923,
    "added": 7_930,  # linked ICE arrest in Georgia, Apprehension State != GEORGIA
    "added_pct": 57,
    "added_blank_state": 7_026,
    "added_cbp_label": 5_838,
    "full_year_min_pct": 48,  # 2023
    "full_year_max_pct": 65,  # 2024
    "cbp_linked_pct_pre_2025": 7.7,
    "cbp_linked_pct_from_jul_2025": 57.4,
}

# =============================================================================
# 3. Output schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "month",
    "county_fips",
    "demographic",
    "criminality",
    "ice_program",
    "citizenship_country",
    "num_removals",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "month": pl.Utf8,
    "county_fips": pl.Utf8,
    "demographic": pl.Utf8,
    "criminality": pl.Utf8,
    "ice_program": pl.Utf8,
    "citizenship_country": pl.Utf8,
    "num_removals": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["num_removals"]
CUBE_COLUMNS = [
    "month",
    "demographic",
    "criminality",
    "ice_program",
    "citizenship_country",
]
NATURAL_KEYS = ["year", "month", "county_fips"] + CUBE_COLUMNS[1:]
STATE_KEYS = [k for k in NATURAL_KEYS if k != "county_fips"]

# Every value each state-grain categorical takes, `all` first. The grid is the
# cross product of these lists with the coverage time frame.
GRID_VALUES: dict[str, list[str]] = {
    "demographic": sh.DEMOGRAPHIC_VALUES,
    "criminality": [sh.ALL] + sh.CRIMINALITY_VALUES,
    "ice_program": [sh.ALL] + sh.ICE_PROGRAM_VALUES,
    "citizenship_country": [sh.ALL] + sh.CITIZENSHIP_VALUES,
}
MONTH_VALUES = [sh.ALL] + sh.MONTHS


# =============================================================================
# 4. Read + prepare the removal rows
# =============================================================================


@dataclass
class NationalTally:
    """Whole-source figures the contract's `limitations` quote (log only)."""

    rows: int = 0
    cbp: int = 0
    ice: int = 0
    null_state: int = 0
    null_state_cbp: int = 0
    row_hashes: list[pl.Series] = field(default_factory=list)

    def add(self, national: pl.DataFrame) -> None:
        agency = pl.col(SRC_AGENCY)
        state_null = pl.col(SRC_STATE).is_null()
        counts = national.select(
            pl.len().alias("rows"),
            (agency == "CBP").sum().alias("cbp"),
            (agency == "ICE").sum().alias("ice"),
            state_null.sum().alias("null_state"),
            (state_null & (agency == "CBP")).sum().alias("null_state_cbp"),
        ).row(0, named=True)
        self.rows += int(counts["rows"])
        self.cbp += int(counts["cbp"])
        self.ice += int(counts["ice"])
        self.null_state += int(counts["null_state"])
        self.null_state_cbp += int(counts["null_state_cbp"])
        # A 64-bit hash of every column keeps the whole-source exact-duplicate
        # count computable (the four workbooks never sit in memory together).
        row_hash = national.select(
            pl.concat_str(pl.all().fill_null("\x00"), separator="\x1f")
            .hash()
            .alias("_h")
        )["_h"]
        self.row_hashes.append(row_hash)

    @property
    def duplicate_rows(self) -> int:
        hashes = pl.concat(self.row_hashes)
        return int(hashes.len() - hashes.n_unique())

    @property
    def null_state_share(self) -> float:
        return self.null_state / self.rows if self.rows else 0.0

    @property
    def cbp_share(self) -> float:
        return self.cbp / self.rows if self.rows else 0.0


def _fiscal_year(path: Path) -> int:
    match = FILE_RE.search(path.name)
    if not match:
        raise ValueError(f"cannot read the fiscal-year label from {path.name}")
    return int(match["fy"])


def _check_program_columns(national: pl.DataFrame, name: str) -> None:
    """Verify by content that the Final Program headers are swapped (docstring).

    Requires the `...Code`-named column to hold the labels and the
    `...Program`-named column to hold the codes, and the two to pair 1:1.
    Raises if a future release fixes the headers (so a pass that publishes
    `ice_program` must revisit the orientation rather than silently invert),
    and logs the 287(g) pairing the bronze doc questioned.
    """
    labels = set(national[SRC_PROGRAM_LABEL].drop_nulls().unique().to_list())
    codes = set(national[SRC_PROGRAM_CODE].drop_nulls().unique().to_list())
    if PROGRAM_SENTINEL_LABEL in codes or PROGRAM_SENTINEL_CODE in labels:
        raise ValueError(
            f"{name}: the {SRC_PROGRAM_CODE!r} / {SRC_PROGRAM_LABEL!r} headers are "
            "no longer swapped - the source was fixed upstream; revisit the "
            "program-column orientation before publishing ice_program"
        )
    if PROGRAM_SENTINEL_LABEL not in labels or PROGRAM_SENTINEL_CODE not in codes:
        raise ValueError(
            f"{name}: cannot orient the program columns by content "
            f"(labels sample {sorted(labels)[:5]}, codes sample {sorted(codes)[:5]})"
        )
    pairs = national.group_by(SRC_PROGRAM_CODE, SRC_PROGRAM_LABEL).len()
    n_codes = pairs[SRC_PROGRAM_CODE].n_unique()
    n_labels = pairs[SRC_PROGRAM_LABEL].n_unique()
    if not (pairs.height == n_codes == n_labels):
        raise ValueError(
            f"{name}: program code <-> label is not 1:1 ({pairs.height} pairs, "
            f"{n_codes} codes, {n_labels} labels)"
        )
    g287 = pairs.filter(pl.col(SRC_PROGRAM_LABEL).is_in(list(PROGRAM_287G_LABELS)))
    logger.info(
        f"{name}: program headers swapped as expected ({pairs.height} code<->label "
        f"pairs, 1:1); 287(g) pairs: {g287.sort('len', descending=True).to_dicts()}"
    )


def read_georgia_removals(
    path: Path, manifest: TransformManifest, tally: NationalTally
) -> pl.DataFrame:
    """Read one FOUO workbook and return its Georgia rows (all 35 columns).

    The national frame is dropped as soon as the Georgia rows and the national
    tally are taken so four ~300k-row all-Utf8 workbooks never sit in memory
    together. The per-calendar-year bronze count recorded here is the Georgia
    row count - the input the gold is built from - while `record_file` keeps
    the whole workbook's row count for comparison with the bronze doc.
    """
    fiscal_year = _fiscal_year(path)
    logger.info(f"Processing {path.name} (FY{fiscal_year})")
    national = sh.read_fouo_workbook(path)
    needed = SOURCE_COLUMNS + [SRC_PROGRAM_CODE]
    missing = [c for c in needed if c not in national.columns]
    if missing:
        raise ValueError(f"{path.name}: expected source columns missing: {missing}")
    national_rows = national.height
    manifest.record_file(
        path, fiscal_year, "fouo_workbook", national_rows, national.columns
    )
    # Excel has no parse loss (calamine returns every sheet row); recorded so
    # the read-loss ledger shows the file was accounted for.
    manifest.record_read_loss(fiscal_year, path.name, national_rows, national_rows)
    _check_program_columns(national, path.name)
    tally.add(national)

    # Exact match on the originating arrest's state. The column is not a
    # US-state vocabulary (it also carries Mexican states and an `OTHER - FOR
    # COUNTRIES...` bucket) and is NULL on ~72% of rows - mostly CBP border
    # arrests - so this selects removals whose arrest was RECORDED in Georgia.
    georgia = national.filter(pl.col(SRC_STATE) == GEORGIA)
    del national
    georgia = georgia.with_columns(sh.parse_datetime(SRC_DATE).alias("_event_date"))
    unparsed = georgia["_event_date"].null_count()
    if unparsed:
        logger.warning(
            f"{path.name}: {unparsed} Georgia rows with unparseable {SRC_DATE}"
        )
    for year, n in (
        georgia.group_by(pl.col("_event_date").dt.year().alias("_y"))
        .len()
        .sort("_y")
        .iter_rows()
    ):
        manifest.record_bronze(int(year or 0), int(n))
    logger.info(f"{path.name}: {georgia.height:,} Georgia rows of {national_rows:,}")
    return georgia


def dedup_events(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Collapse rows identical on all 35 source columns; record the drop per year.

    The derived `_event_date` is a pure function of `Departed Date`, so it
    cannot split a duplicate pair. This is the only dedup: the person key is
    never read, and a person removed twice is two removals.
    """
    source_cols = [c for c in df.columns if not c.startswith("_")]
    year = pl.col("_event_date").dt.year().alias("_y")
    exact = df.unique(subset=source_cols, keep="first", maintain_order=True)
    dropped = df.height - exact.height
    if dropped:
        per_year = (
            df.with_columns(year)
            .group_by("_y")
            .len()
            .join(
                exact.with_columns(year).group_by("_y").len(), on="_y", suffix="_kept"
            )
            .with_columns((pl.col("len") - pl.col("len_kept")).alias("_dropped"))
            .filter(pl.col("_dropped") > 0)
            .sort("_y")
        )
        for y, n in per_year.select("_y", "_dropped").iter_rows():
            manifest.record_filtered(
                int(y),
                int(n),
                f"exact duplicate row (all {len(source_cols)} source columns "
                "identical)",
            )
    logger.info(
        f"Exact-row dedup: dropped {dropped:,} Georgia row(s) -> {exact.height:,}"
    )
    return exact


def recode_categoricals(df: pl.DataFrame) -> pl.DataFrame:
    """Map the four categoricals onto the shared/topic vocabularies.

    Every `replace_strict` raises on a label its map does not carry (no
    silent NULL); citizenship routes unlisted countries to `other` by design.
    The manifest records each map against the FINAL gold column in
    `record_categoricals`.
    """
    return df.with_columns(
        pl.col(SRC_GENDER)
        .replace_strict(GENDER_STRICT_MAP, return_dtype=pl.Utf8)
        .alias("demographic"),
        pl.col(SRC_CRIMINALITY).replace_strict(sh.CRIMINALITY_MAP).alias("criminality"),
        # The LABEL column (header says "Code" - swapped in the source; guarded
        # by _check_program_columns). Strict: an unmapped label raises.
        pl.col(SRC_PROGRAM_LABEL)
        .replace_strict(sh.ICE_PROGRAM_MAP)
        .alias("ice_program"),
        sh.citizenship_key_expr(SRC_CITIZENSHIP).alias("citizenship_country"),
    )


# =============================================================================
# 5. State cube on the complete grid
# =============================================================================


def build_state_grid(events: pl.DataFrame) -> pl.DataFrame:
    """Full marginal cross product of the state categoricals, zero-filled."""
    cube = sh.cube_aggregate(
        events.select(["year"] + CUBE_COLUMNS),
        fixed_keys=["year"],
        cube_cols=CUBE_COLUMNS,
        aggs=[pl.len().cast(pl.Int64).alias("num_removals")],
    )
    grid = sh.complete_grid(sh.state_time_frame(sh.ICE_COVERAGE), GRID_VALUES)
    state = sh.fill_grid(
        grid, cube, keys=["year"] + CUBE_COLUMNS, zero_cols=METRIC_COLUMNS
    )
    logger.info(
        f"State grid: {grid.height:,} cells, {cube.height:,} populated by the cube, "
        f"{grid.height - cube.height:,} zero-filled"
    )
    # State-only topic: the source has no county column (module docstring).
    return state.with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def record_categoricals(
    events: pl.DataFrame, gold: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Record every recode against the raw bronze column and the FINAL gold column.

    The gold series is post-cube so `gold_values_produced` matches the
    contract enum (which includes the `all` marginal). The maps are the
    effective raw -> key entries; `all` is never a bronze label.
    """
    manifest.record_categorical(
        "demographic", GENDER_MANIFEST_MAP, events[SRC_GENDER], gold["demographic"]
    )
    manifest.record_categorical(
        "criminality", sh.CRIMINALITY_MAP, events[SRC_CRIMINALITY], gold["criminality"]
    )
    manifest.record_categorical(
        "ice_program",
        sh.ICE_PROGRAM_MAP,
        events[SRC_PROGRAM_LABEL],
        gold["ice_program"],
    )
    manifest.record_categorical(
        "citizenship_country",
        sh.effective_map(
            events[SRC_CITIZENSHIP], sh.citizenship_key_expr(SRC_CITIZENSHIP)
        ),
        events[SRC_CITIZENSHIP],
        gold["citizenship_country"],
    )


# =============================================================================
# 6. Contract prose + quality checks
# =============================================================================


def _partition_check(
    name: str, part_col: str, violation_op: str, description: str
) -> dict:
    """One-scan pivot check: SUM of a categorical's parts vs its `all` row.

    ``violation_op`` is the comparison that flags a violation (`<>` for an
    exact partition, `>` for a parts-within-total bound). Conditional
    aggregation, never a self-join (§15b).
    """
    keys = ", ".join(k for k in STATE_KEYS if k != part_col)
    query = (
        "SELECT COUNT(*) FROM ("
        f"SELECT {keys}, "
        f"MAX(CASE WHEN {part_col} = 'all' THEN num_removals END) AS total, "
        f"SUM(CASE WHEN {part_col} <> 'all' THEN num_removals END) AS parts "
        "FROM {object} WHERE county_fips IS NULL "
        f"GROUP BY {keys}"
        ") WHERE total IS NOT NULL AND parts IS NOT NULL "
        f"AND parts {violation_op} total"
    )
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": query,
        "mustBe": 0,
    }


def _grid_completeness_check() -> dict:
    """The state grid is exactly the coverage time frame x every categorical.

    Partition sums cannot see a missing *zero* cell or an out-of-window month
    (both leave every sum unchanged), so this check enumerates the expected
    (year, month) slots from the coverage window and requires each to hold
    exactly one row per categorical combination - and no other slot to exist.
    """
    frame = sh.state_time_frame(sh.ICE_COVERAGE).sort(["year", "month"])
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
            f"({sh.ICE_COVERAGE[0].isoformat()} to {sh.ICE_COVERAGE[1].isoformat()}, "
            f"plus one 'all' slot per year; {frame.height} slots) holds exactly "
            f"{expected} rows - one per demographic x criminality x ice_program "
            "x citizenship_country combination - and no slot outside "
            "the window exists. A missing zero cell or a stray month would "
            "otherwise pass every partition-sum check."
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
            "month is 'all' (the calendar-year total) or a zero-padded '01'-'12'."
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
            "Structural: this is a state-only topic (the source has no county "
            "field), so county_fips is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL",
        "mustBe": 0,
    },
    _partition_check(
        "gender_parts_within_total",
        "demographic",
        ">",
        "male + female never exceeds the all row within each (year, month, "
        "criminality, ice_program, citizenship_country) cell; the gap is "
        "removals ICE recorded with gender Unknown, which count toward all only.",
    ),
    _partition_check(
        "ice_program_parts_sum_to_total",
        "ice_program",
        "<>",
        "Exact partition: the eight ice_program groups sum to the all row in "
        "every cell (the Final Program label has no NULLs in the source).",
    ),
    _partition_check(
        "criminality_parts_sum_to_total",
        "criminality",
        "<>",
        "Exact partition: the three criminality values sum to the all row in "
        "every cell (Case Criminality has no NULLs in the source).",
    ),
    _partition_check(
        "citizenship_country_parts_sum_to_total",
        "citizenship_country",
        "<>",
        "Exact partition: the named countries + other + unknown sum to the "
        "all row in every cell (a NULL source country is mapped to unknown).",
    ),
    _partition_check(
        "months_sum_to_annual_total",
        "month",
        "<>",
        "Exact partition in time: the monthly rows sum to the month = 'all' "
        "calendar-year row in every cell (every removal has a departure date).",
    ),
]


def build_limitations(
    tally: NationalTally, georgia_rows: int, georgia_dups: int, agency: dict[str, int]
) -> str:
    """Contract ``limitations`` with this run's reconciliation figures inlined."""
    start, end = sh.ICE_COVERAGE
    counted = georgia_rows - georgia_dups
    link = ARREST_LINKAGE
    if counted != link["georgia_counted"]:
        raise ValueError(
            f"Georgia removals counted ({counted:,}) differ from the "
            f"{link['release']} release the ARREST_LINKAGE figures were measured "
            f"on ({link['georgia_counted']:,}): re-run the arrest-linkage "
            "analysis on this release and update ARREST_LINKAGE before emitting "
            "the contract."
        )
    return (
        "Years are CALENDAR years of the departure date (Departed Date, with a "
        "month column), not federal fiscal years. ICE and the Deportation Data "
        "Project report by fiscal year (October 1 to September 30), so a figure "
        f"here will not match a published 'FY{end.year}' number. Coverage is "
        f"{start.isoformat()} through {end.isoformat()}: calendar {start.year} "
        f"is October-December only and {end.year} stops on "
        f"{end.strftime('%-d %B')}, so both end years are partial and a trend "
        "line dips at each end for that reason alone. "
        "GEORGIA MEANS REMOVALS WHOSE REMOVAL RECORD NAMES GEORGIA AS THE "
        "APPREHENSION STATE (Apprehension State = GEORGIA), not people removed "
        "from Georgia or Georgia residents. That field is empty on "
        f"{tally.null_state_share:.1%} of the {tally.rows:,} removals nationwide "
        f"({tally.null_state:,} rows, {tally.null_state_cbp:,} of them labeled "
        "as CBP arrests), and those removals are in no state's count. The "
        "Georgia figure is therefore a FLOOR, and a low one. Linking each "
        "removal to the same person's ICE arrest record (the Deportation Data "
        "Project's arrests file, matched on the anonymized person ID; measured "
        f"on the {link['release']} release) finds {link['added']:,} more "
        f"removals, {link['added_pct']}% more than the {counted:,} counted "
        "here, whose ICE arrest was recorded in Georgia - "
        f"{link['full_year_min_pct']}% to {link['full_year_max_pct']}% more in "
        f"every full calendar year. {link['added_blank_state']:,} of them have "
        f"no Apprehension State and {link['added_cbp_label']:,} are labeled CBP "
        "on the removal record, although the linked arrest is an interior ICE "
        "arrest in Georgia, usually on the same date. The publisher documents "
        "the person ID only between arrests and detention, so this link is "
        f"inferred; and the arrests file starts on {start.isoformat()}, so the "
        f"shortfall is understated for {start.year} and {start.year + 1}. The "
        "CBP label is therefore not a reliable sign of a border arrest: "
        f"nationally, {link['cbp_linked_pct_pre_2025']}% of CBP-labeled "
        "removals departing before 2025 link to an interior ICE arrest, against "
        f"{link['cbp_linked_pct_from_jul_2025']}% of those departing from July "
        f"2025. Of the {counted:,} Georgia removals counted here, "
        f"{agency.get('ice', 0):,} are labeled ICE and {agency.get('cbp', 0):,} "
        f"CBP, while nationally {tally.cbp_share:.1%} are labeled CBP. The "
        "arresting agency is NOT published as a breakdown (it would be a column "
        "that is 'ice' in 99.9 percent of cells). Every Georgia figure here is "
        "interior (ICE) enforcement; do not compare it against a national total "
        "that reads CBP-labeled removals as border removals. "
        "ice_program is the ICE program that "
        "produced the removal (the Criminal Alien Program - jail and prison "
        "handoffs - Fugitive Operations, the two 287(g) models, docket "
        "control, Alternatives to Detention, Border Patrol, other), from the "
        "source's 'Final Program Code' column, whose header is swapped with "
        "'Final Program' in the release (the transform reads the pair by "
        "content). "
        "Reliability caveat from the publisher: the Deportation Data Project "
        'states that it "continue[s] to have questions about the reliability of '
        'the removals data" and that recent releases differ from the '
        "late-July-2025 release it believes was most reliable; this dataset is "
        "built from the later 2026-08-06 release. The four source workbooks hold "
        f"{tally.rows:,} rows against the roughly 1.05 million records DDP's page "
        "advertises; the observed count is treated as authoritative and no rows "
        "were dropped to reconcile. Rows identical on all 35 source columns are "
        f"collapsed before counting ({tally.duplicate_rows:,} nationwide, "
        f"{georgia_dups:,} among the Georgia rows). "
        "The source has no county field, so this dataset is STATE-ONLY: "
        "county_fips is NULL on every row and there is no county breakdown "
        "(Apprehension City is mostly empty and mixes detention towns such as "
        "Lumpkin with arrest locations). State rows are a complete grid of every "
        "month x category combination, so a 0 means no removal matched that cell "
        "(zero is real; no suppression is applied at state grain). month = 'all' "
        "is the calendar-year total; every categorical's 'all' value is its "
        "total, so filter each to 'all' except the one you are breaking out, or "
        "the same removal is counted on several rows. "
        "demographic is ICE's own gender determination (male/female), not "
        "self-reported; removals recorded with gender Unknown count toward 'all' "
        "only, so male + female is slightly below all. "
        "citizenship_country names the 22 countries most frequent among Georgia "
        "records across the ICE and immigration-court sources; every other "
        "country is 'other' and an unrecorded country is 'unknown'. criminality "
        "is ICE's own case classification as recorded at removal. Removals are "
        "counted, not people: a person removed twice in the window is two "
        "removals. "
        "NOT THE SAME COUNT AS `eoir_case_outcomes`.num_removal_orders: that "
        "topic counts removal ORDERS an immigration judge issued, this one "
        "counts deportations ICE carried out. The two do not reconcile at "
        "state level and neither checks the other. Many removals here never "
        "passed through immigration court (reinstated prior orders, expedited "
        "removal), and an order there may never be executed (an in absentia "
        "order against someone not in custody, for example); `year` here is "
        "the departure year, there the filing year; and Georgia here is the "
        "state where the originating arrest was recorded, there the address of "
        "record (the detention center for detained respondents, including "
        "people arrested in other states)."
    )


# The contract's column declaration - same order as STANDARD_COLUMNS minus
# detail_level (the emitter projects it straight into schema[0].properties).
_START, _END = sh.ICE_COVERAGE
COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "Calendar year of the departure date (Departed Date) - NOT the "
            f"federal fiscal year. {_START.year} covers October-December only; "
            f"{_END.year} runs through {_END.isoformat()}."
        ),
    },
    {
        "name": "month",
        "type": "string",
        "nullable": False,
        "validValues": MONTH_VALUES,
        "example": "all",
        "short_description": (
            "'all' is the calendar-year total; '01'-'12' is the departure month."
        ),
        "description": (
            "Departure month as a zero-padded '01'-'12', or 'all' for the "
            "calendar-year total. The monthly rows sum exactly to the 'all' "
            "row. Pin to 'all' for annual figures."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": None,
        "description": (
            "Always NULL: the ICE removals source has no county field, so "
            "this dataset is published at state grain only. Kept for the "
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
        "short_description": "Gender as determined by ICE: all, female, or male.",
        "description": (
            "Demographic key (FK to the demographics dimension): 'all', "
            "'female', or 'male'. Gender here is ICE's own determination, "
            "not self-reported. Removals recorded with gender 'Unknown' "
            "count toward 'all' only, so female + male is at most 'all'."
        ),
    },
    {
        "name": "criminality",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["criminality"],
        "example": "all",
        "short_description": (
            "ICE's criminal-history classification of the case; 'all' is the total."
        ),
        "description": (
            "ICE's criminality classification of the removal case: "
            "'convicted_criminal' (a criminal conviction on record), "
            "'pending_criminal_charges', or 'other_immigration_violator' "
            "(no known conviction or pending charge). 'all' is the total; "
            "the three parts sum exactly to it."
        ),
    },
    {
        "name": "ice_program",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["ice_program"],
        "example": "all",
        "short_description": (
            "ICE program that produced the removal (CAP, Fugitive Operations, "
            "287(g), ...); 'all' is the total."
        ),
        "description": (
            "The ICE program recorded on the removal, collapsed to the "
            "sub_topic's shared vocabulary: 'criminal_alien_program' (ERO CAP "
            "- people handed to ICE from jails and prisons; 58 percent of "
            "Georgia removals), 'fugitive_operations' (at-large arrests by "
            "ICE fugitive teams), '287g_program' (the jail-enforcement 287(g) "
            "model run with deputised local officers) and '287g_task_force' "
            "(the task-force model, appearing in Georgia only from 2025), "
            "'docket_control' (detained and non-detained docket control), "
            "'alternatives_to_detention', 'border_patrol' (six Georgia "
            "removals), and 'other' (Mobile Criminal Alien Team, HSI, "
            "Detention and Deportation, intelligence and task-force units); "
            "'all' is the total and the parts sum exactly to it. Read from "
            "the source's 'Final Program Code' column, which holds the LABEL "
            "(the header is swapped with 'Final Program' in the release)."
        ),
    },
    {
        "name": "citizenship_country",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["citizenship_country"],
        "example": "all",
        "short_description": (
            "Country of citizenship: the 22 most common among Georgia "
            "records, plus other and unknown."
        ),
        "description": (
            "Country of citizenship as recorded by ICE, keyed to the 22 "
            "countries most frequent among Georgia records across the ICE "
            "and immigration-court sources; every other country is "
            "'other' and an unrecorded country is 'unknown'. 'all' is the "
            "total; the parts sum exactly to it. Not a demographic - this "
            "column has no FK to the demographics dimension."
        ),
    },
    {
        "name": "num_removals",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "nullable": False,
        "example": 5736,
        "short_description": "Number of removals in the cell.",
        "description": (
            "Number of removals (deportations ICE carried out) in the cell "
            "whose originating arrest was recorded in Georgia, after rows "
            "identical on every source column are collapsed. Counts "
            "removals, not people: a person removed twice is two removals. "
            "0 means no removal matched the cell (the state grid is "
            "complete; no suppression is applied)."
        ),
    },
]

# =============================================================================
# 7. Pipeline
# =============================================================================


def read_georgia_events(
    manifest: TransformManifest, tally: NationalTally
) -> pl.DataFrame:
    """Read every workbook one at a time; return the concatenated Georgia rows."""
    paths = sorted(BRONZE_DIR.glob("*.xlsx"))
    if not paths:
        raise RuntimeError(f"no workbooks found in {BRONZE_DIR}")
    frames = [read_georgia_removals(p, manifest, tally) for p in paths]
    source_cols = frames[0].columns
    frames = harmonize_columns(
        frames, source_cols, {c: pl.Utf8 for c in source_cols if c != "_event_date"}
    )
    events = pl.concat(frames)
    logger.info(
        f"National: {tally.rows:,} rows, CBP {tally.cbp:,} / ICE {tally.ice:,} "
        f"({tally.cbp_share:.1%} CBP); {tally.null_state:,} without an apprehension "
        f"state ({tally.null_state_share:.1%}; {tally.null_state_cbp:,} CBP); "
        f"{tally.duplicate_rows:,} exact duplicate rows"
    )
    logger.info(f"Georgia rows across {len(paths)} workbooks: {events.height:,}")
    return events


def emit_contract(
    tally: NationalTally, georgia_rows: int, georgia_dups: int, agency: dict[str, int]
) -> None:
    """Emit the ODCS contract with this run's reconciliation figures inlined."""
    start, end = sh.ICE_COVERAGE
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="ICE Removals Originating in Georgia",
        summary=(
            "Monthly counts of deportations (ICE removals) whose originating "
            "arrest was recorded in Georgia since October 2022, by ICE program, "
            "gender, criminal history, and country of citizenship."
        ),
        description=(
            "Count of removals - deportations carried out by U.S. Immigration and "
            "Customs Enforcement (ICE) - whose originating arrest was recorded in "
            "Georgia, by calendar year and month of departure, from the "
            "person-level removal records ICE released under FOIA (Hausman v. "
            "ICE) and the Deportation Data Project published unprocessed. Each "
            "removal is counted once and broken out by ICE's gender determination, "
            "the case's criminality classification (convicted, pending charges, "
            "or other immigration violator), the ICE program that produced the "
            "removal (Criminal Alien Program, Fugitive Operations, 287(g), ...), "
            "and country of citizenship. State-level only: the source has no county "
            "field. Removals with no recorded apprehension state are in no "
            "state's count, so this is a floor: linking each removal to the "
            "same person's ICE arrest record puts the arrest in Georgia for "
            f"about {ARREST_LINKAGE['added_pct']}% more removals (see limitations)."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Immigration and Customs Enforcement, ERO LESA Statistical "
            "Tracking Unit - removal records released under FOIA (Hausman v. "
            "ICE), published unprocessed by the Deportation Data Project"
        ),
        source_url="https://deportationdata.org/data/ice.html",
        update_frequency="irregular",
        year_range=(start.year, end.year),
        limitations=build_limitations(tally, georgia_rows, georgia_dups, agency),
        suppressed_to_null=False,
        zero_is_real=True,
        quality_checks=QUALITY_CHECKS,
        default_detail="states",
        search_aliases={
            "en": [
                "deportations",
                "deported",
                "ICE deportations",
                "immigration removals",
                "immigrant deportations",
                "migrants deported",
                "crime and deportation",
                "deportation numbers",
            ],
            "es": [
                "deportaciones",
                "deportados",
                "deportación de inmigrantes",
                "deportaciones de ICE",
                "deportados por la migra",
                "migrantes deportados",
                "expulsiones de inmigración",
                "crimen y deportación",
                "delitos y deportaciones",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read each workbook one at a time, keep Georgia rows (bronze-shaped).
    tally = NationalTally()
    events = read_georgia_events(manifest, tally)
    georgia_rows = events.height

    # 2. Exact-row dedup, coverage window, then drop every column gold does not
    #    need (incl. the PII columns) and attach the calendar keys.
    events = dedup_events(events, manifest)
    georgia_dups = georgia_rows - events.height
    events = sh.filter_to_coverage(events, "_event_date", sh.ICE_COVERAGE, manifest)
    events = sh.add_calendar_keys(
        events.select(SOURCE_COLUMNS + ["_event_date"]), "_event_date"
    )
    logger.info(f"Georgia removals counted: {events.height:,}")

    # 3. Categoricals, the state cube on the complete grid, manifest recodes.
    events = recode_categoricals(events)
    # The CBP/ICE split is a `limitations` figure, not a published breakdown.
    agency_split = dict(
        events.select(pl.col(SRC_AGENCY).replace_strict(ARRESTING_AGENCY_MAP))
        .group_by(SRC_AGENCY)
        .len()
        .iter_rows()
    )
    logger.info(f"Georgia arresting-agency split (limitations only): {agency_split}")
    state = build_state_grid(events)
    record_categoricals(events, state, manifest)

    combined = pl.concat(harmonize_columns([state], STANDARD_COLUMNS, TARGET_TYPES))

    # 4. The grid guarantees one row per key, so the collision guard and the
    #    dedup are formalities; sort_col=num_removals keeps the tie-break explicit.
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    combined = deduplicate_by_levels(
        combined, {"state": STATE_KEYS}, sort_col="num_removals"
    )
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # §4b: no masks - see the module docstring.

    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(
        combined, required_non_null=["year", "month", "demographic", "detail_level"]
    )

    # 5. Manifest stats on the final frame, export, manifest, contract.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)
    emit_contract(tally, georgia_rows, georgia_dups, agency_split)

    # 6. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
