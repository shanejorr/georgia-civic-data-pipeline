"""Transform ICE 287(g) agreements (Deportation Data Project) into gold.

Source: the Deportation Data Project's ``ice-287g`` repository, which resolves
every ICE 287(g) participating-agencies list ever archived (April 2008 on,
plus ICE / DHS OIG records back to 2002) into one row per **agreement** - a
support model signed by one agency on one date (`agreement_id =
{agency_id}#{MODEL}#{signed}`) - and one row per agency. The bronze directory
holds four files; gold is built from the agreements table ALONE:

- ``ice_287g_agreements_sf_*.parquet`` - the rows. Polars cannot open it (GDAL
  wrote `geometry` with the native Parquet GEOMETRY logical type), so it is
  read with pyarrow and the geometry dropped before ``pl.from_arrow``.
- ``ice_287g_agencies_*.parquet`` - a per-agency rollup of the same agreements
  (its `n_agreements` sums to the agreements table). Used only as the
  county fallback for a single-county agency whose agreement row lacks
  `county_fips`, and to cross-check the agreement rows' counties. Never rows.
- ``ParticipatingAgencies*.xlsx`` - ICE's current sheet, a snapshot DDP
  already absorbed. QA only (manifest note `ice_sheet_qa`). Never rows.
- ``ddp_ice_287g_readme_*.txt`` - the codebook; not read.

Gold shape (topic guidance, Shane 2026-09-23):

- **Event** = the signing of one agreement; ``year`` is the CALENDAR year of
  `signed` (an enforcement-program topic: calendar year, not federal fiscal
  year). No `month` key.
- **state rows** - `year` x `agreement_type` (four models + `all`), every
  Georgia agreement counted, state-agency agreements included;
- **county rows** - `year` x `county_fips` x `agreement_type` on the complete
  159-county grid, every year from the source's first signing year (2002) to
  the release year. Zeros are real (a missing row would read as "not
  reported"). This topic is exempt from the domain's county small-cell rule
  (`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`: rows
  are agreements, not people), so no suppression is applied anywhere.

Measure family (data-cleaning-standards §2a): ONE - the signing of a 287(g)
agreement. The key metric `num_agreements_signed` (unit count; the topic IS
the count of signings) and the same-event variant `num_agreements_active` (the
same agreement rows counted where the agreement was in force on 31 December of
the year - on the release's as-of date for the current, partial year - from
DDP's listing window: `first_appeared <= ref` and (`removed_by` NULL or
`removed_by > ref`)). A distinct-agency count (`num_agencies`) is a different
family (a distinct count over the same rows, the "arrests vs people arrested"
case) and is deliberately NOT published.

Key decisions (each also recorded on the manifest):

- **`agreement_type`** recodes `support_type`'s seven spellings to four models
  (`SUPPORT_TYPE_MAP`); Hall County's 2008-2013 `JAIL & TASK FORCE` MOA stays
  `jail_and_task_force` rather than being split. The recode is cross-checked
  against the model token inside `agreement_id`.
- **Active stock before the first dated listing is NOT derivable** (§4b-style
  mask, `record_masked`): DDP's agreement listing windows begin 2008-04-29 (the
  national minimum `first_appeared`; ICE's undated 2007-08 lists attest
  agencies, not agreement windows), so for 2007 the listing-window rule would
  return 0 for agreements that were demonstrably in force (Cobb County's
  February 2007 and Public Safety's July 2007 MOAs). The mask covers only the
  years from Georgia's first signing (2007) to the year before the first
  listing - 2002-2006 precede every Georgia signing, so their computed 0 is a
  real zero. Masked cells are NULL, not a false zero; `num_agreements_signed`
  is complete in every year.
- **Counties**: the agreement row's own `county_fips` (5-digit, all `13...`).
  State agencies (Corrections, Public Safety) and the Northern Judicial
  Circuit Probation Office (a five-county judicial circuit; DDP places it on a
  judicial-district polygon and leaves `county_fips` NULL) have no single
  county and count at state grain only, so county rows sum to at most the
  state row. The agencies-table fallback fills a NULL county only for
  `County` / `Municipal` agreements; in this release it fills none (Euharlee
  PD, whose AGENCY row lacks a county, already carries 13015 on its agreement
  row).
- **ICE's 2013 relabel** of Hall County's 2008 MOA (JTF -> JEM, same signing
  date) is one instrument that DDP ships as two agreements (the old one
  `superseded`). The newer member of each relabel pair adds NO signing: the
  instrument counts once in `num_agreements_signed`, under its original label
  in its signing year (2008: state `all` 2, Hall 1). The newer member still
  counts toward `num_agreements_active` while listed under its new label (its
  2013-04-02 to 2013-09-03 window holds no 31 December, so no year-end stock
  changes). Manifest note `relabel_pairs` + a reclassified event.
- **Dedup tie-break**: none is needed - `agreement_id` is asserted unique and
  gold never unions files. `deduplicate_by_levels(..., sort_col=
  "num_agreements_signed")` runs on complete grids built by `complete_grid`,
  so no key can repeat; `assert_no_natural_key_collisions` runs first anyway.
- **§4b**: no impossible values - every Georgia `signed <= first_appeared <
  removed_by` holds - so the only mask is the unobservable active stock above.

Quality checks (§15b), authored in `_quality_checks`: `agreement_type` parts
sum to `all` (both metrics, both grains); county rows sum to at most the state
row (both metrics); the grids are complete (5 state + 795 county rows per
year, no year gaps); `num_agreements_signed` never NULL; `num_agreements_active`
NULL exactly in the Georgia-signed pre-listing years (2007); active never
exceeds the cumulative signings through the year in the same cell.

Future work: the agency behind each agreement (FBI ORI, DDP's `ORI9`) becomes
an `ori` FK once the global `law_enforcement_agencies` dimension exists; it is
not published now. No person-level column exists in this source.

Usage:
    uv run python -m src.etl.immigration.deportation_data.ice_287g_agreements.transform
"""

from __future__ import annotations

import logging
import re
from datetime import date
from pathlib import Path

import polars as pl
import pyarrow.parquet as pq

from src.etl.immigration.deportation_data._shared import (
    ALL,
    complete_grid,
    cube_aggregate,
    fill_grid,
    georgia_county_fips,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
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

TOPIC = "ice_287g_agreements"
BRONZE_DIR = Path("data/bronze/immigration/deportation_data/ice_287g_agreements")
GOLD_DIR = Path("data/gold/immigration/ice_287g_agreements")

# DDP files carry an ISO release stamp (the newest GitHub commit touching the
# file); ICE's workbook keeps ICE's own MMDDYYYY + am/mid/pm release stamp.
AGREEMENTS_RE = re.compile(r"^ice_287g_agreements_sf_(\d{4}-\d{2}-\d{2})\.parquet$")
AGENCIES_RE = re.compile(r"^ice_287g_agencies_(\d{4}-\d{2}-\d{2})\.parquet$")
SHEET_RE = re.compile(r"^ParticipatingAgencies(\d{2})(\d{2})(\d{4})(am|mid|pm)\.xlsx$")
SHEET_SLOT = {"am": 0, "mid": 1, "pm": 2}

GEORGIA = "Georgia"  # DDP `state` (title case)
GEORGIA_SHEET = "GEORGIA"  # ICE sheet `STATE` (upper case, stray spaces)

# Agreement columns the transform reads (the geometry is dropped on read).
AGREEMENT_COLUMNS = [
    "agreement_id",
    "agency_id",
    "agency",
    "status",
    "state",
    "jurisdiction_level",
    "support_type",
    "signed",
    "first_appeared",
    "last_appeared",
    "removed_by",
    "county_fips",
]
AGENCY_COLUMNS = ["agency_id", "state", "jurisdiction_level", "county_fips"]
SHEET_COLUMNS = ["STATE", "LAW ENFORCEMENT AGENCY", "SUPPORT TYPE", "SIGNED"]

# =============================================================================
# 2. Normalization maps
# =============================================================================

# `support_type` as printed on the list that carried the agreement: the three
# current labels plus the 2007-2013 spellings. Seven spellings, four models.
# `JAIL & TASK FORCE` is Hall County's 2008-2013 combined MOA - kept as its own
# model, never split into two agreements.
SUPPORT_TYPE_MAP: dict[str, str] = {
    "Jail Enforcement Model": "jail_enforcement_model",
    "JAIL ENFORCEMENT": "jail_enforcement_model",
    "Jail Enforcement": "jail_enforcement_model",
    "Task Force Model": "task_force_model",
    "TASK FORCE": "task_force_model",
    "Warrant Service Officer": "warrant_service_officer",
    "JAIL & TASK FORCE": "jail_and_task_force",
}
# DDP's model token inside `agreement_id` - an independent statement of the
# model, used to cross-check the recode above.
MODEL_TOKEN_MAP: dict[str, str] = {
    "JEM": "jail_enforcement_model",
    "TFM": "task_force_model",
    "WSO": "warrant_service_officer",
    "JTF": "jail_and_task_force",
}
AGREEMENT_TYPE_VALUES: list[str] = [ALL] + sorted(set(SUPPORT_TYPE_MAP.values()))

# Agreement jurisdiction levels that sit inside ONE county, so the agencies
# table may supply a missing county. Every other level (State, Judicial
# District, Regional, ...) spans several counties and counts at state grain.
SINGLE_COUNTY_LEVELS = frozenset({"County", "Municipal"})

# =============================================================================
# 3. Gold schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "agreement_type",
    "num_agreements_signed",
    "num_agreements_active",
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "agreement_type": pl.Utf8,
    "num_agreements_signed": pl.Int64,
    "num_agreements_active": pl.Int64,
    "detail_level": pl.Utf8,
}
METRIC_COLUMNS = ["num_agreements_signed", "num_agreements_active"]
NATURAL_KEYS = ["year", "county_fips", "agreement_type"]
N_COUNTIES = 159

# One aggregation set for both grains: agreements signed in the year, and
# agreements in force on the year's reference date.
COUNT_AGGS = [
    pl.col("_signed").sum().cast(pl.Int64).alias("num_agreements_signed"),
    pl.col("_active").sum().cast(pl.Int64).alias("num_agreements_active"),
]


# =============================================================================
# 4. Bronze reading
# =============================================================================


def _newest(pattern: re.Pattern[str], key) -> Path:
    """The newest bronze snapshot matching ``pattern`` (by its release stamp).

    Each DDP / ICE file is a cumulative snapshot, so a later release
    supersedes an earlier one; older snapshots are logged and ignored.
    """
    hits = sorted(
        (p for p in BRONZE_DIR.iterdir() if pattern.match(p.name)),
        key=lambda p: key(pattern.match(p.name)),
    )
    if not hits:
        raise FileNotFoundError(f"no bronze file matching {pattern.pattern}")
    if len(hits) > 1:
        logger.info(f"Using {hits[-1].name}; superseded: {[p.name for p in hits[:-1]]}")
    return hits[-1]


def _ddp_stamp(match: re.Match[str]) -> date:
    return date.fromisoformat(match[1])


def _sheet_stamp(match: re.Match[str]) -> tuple[date, int]:
    month, day, year, slot = match.groups()
    return date(int(year), int(month), int(day)), SHEET_SLOT[slot]


def _parquet_raw_rows(path: Path) -> int:
    """Row count from the parquet footer - the raw count a read must reproduce."""
    return int(pq.ParquetFile(path).metadata.num_rows)


def read_agreements(
    path: Path, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """Read the agreements table (pyarrow, geometry dropped); return Georgia + facts.

    ``read_bronze_file`` reads CSV / XLS / XLSX only and polars cannot parse
    GDAL's GEOMETRY logical type, so this reads with pyarrow and accounts for
    read loss against the parquet footer's row count. The national frame is
    used only for release-level facts: the first archived ICE list
    (min `first_appeared`), the release's as-of date (max `last_appeared` -
    the current ICE sheet DDP absorbed) and the first signing year.
    """
    table = pq.read_table(path).drop(["geometry"])
    national = pl.from_arrow(table)
    missing = [c for c in AGREEMENT_COLUMNS if c not in national.columns]
    if missing:
        raise ValueError(f"{path.name}: expected columns missing: {missing}")
    facts = {
        "national_agreements": national.height,
        "first_list_date": national["first_appeared"].min(),
        "as_of": national["last_appeared"].max(),
        "first_signed": national["signed"].min(),
    }
    release_year = facts["as_of"].year
    manifest.record_file(
        path, release_year, "ddp_agreements", national.height, national.columns
    )
    manifest.record_read_loss(
        release_year, path.name, _parquet_raw_rows(path), national.height
    )

    if national["agreement_id"].n_unique() != national.height:
        raise ValueError(f"{path.name}: agreement_id is not unique")
    # Exact-match state filter: DDP's `state` is title case with no stray
    # spaces; `state_fips == '13'` selects the identical 147 rows.
    georgia = national.filter(pl.col("state") == GEORGIA).select(AGREEMENT_COLUMNS)
    logger.info(
        f"{path.name}: {georgia.height} Georgia agreements of {national.height:,}; "
        f"first ICE list {facts['first_list_date']}, as-of {facts['as_of']}"
    )
    for year, n in (
        georgia.group_by(pl.col("signed").dt.year().alias("_y"))
        .len()
        .sort("_y")
        .iter_rows()
    ):
        manifest.record_bronze(int(year), int(n))
    return georgia, facts


def read_agencies(path: Path, manifest: TransformManifest, year: int) -> pl.DataFrame:
    """Read the agencies rollup; return Georgia agency_id -> county/level."""
    national = pl.read_parquet(path)
    missing = [c for c in AGENCY_COLUMNS if c not in national.columns]
    if missing:
        raise ValueError(f"{path.name}: expected columns missing: {missing}")
    manifest.record_file(
        path, year, "ddp_agencies_lookup", national.height, national.columns
    )
    manifest.record_read_loss(year, path.name, _parquet_raw_rows(path), national.height)
    georgia = national.filter(pl.col("state") == GEORGIA).select(
        "agency_id",
        pl.col("jurisdiction_level").alias("agency_level"),
        pl.col("county_fips").alias("agency_county_fips"),
    )
    logger.info(f"{path.name}: {georgia.height} Georgia agencies (lookup only)")
    return georgia


# =============================================================================
# 5. Agreement preparation (county placement, model recode, notes)
# =============================================================================


def place_counties(
    agreements: pl.DataFrame, agencies: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Fill a missing county from the agencies table, for single-county levels only.

    The agreement row's own `county_fips` wins. A NULL is filled from the
    agency's county only when the agreement's jurisdiction is `County` or
    `Municipal`; a statewide or multi-county agency (State, Judicial District,
    Regional) stays NULL and counts at state grain only. Fails loudly if a
    single-county agreement is still unplaced, and records every fill (a
    reclassification) plus the state-grain-only agreements on the manifest.
    """
    joined = agreements.join(agencies, on="agency_id", how="left")
    if joined.height != agreements.height:
        raise RuntimeError("agencies join changed the row count")
    disagree = joined.filter(
        pl.col("county_fips").is_not_null()
        & pl.col("agency_county_fips").is_not_null()
        & (pl.col("county_fips") != pl.col("agency_county_fips"))
    )
    fillable = (
        pl.col("county_fips").is_null()
        & pl.col("jurisdiction_level").is_in(list(SINGLE_COUNTY_LEVELS))
        & pl.col("agency_county_fips").is_not_null()
    )
    filled = joined.filter(fillable)
    for year, n in filled.group_by(pl.col("signed").dt.year()).len().iter_rows():
        manifest.record_reclassified(
            int(year),
            int(n),
            "county_fips filled from the agencies table (single-county agency)",
        )
    placed = joined.with_columns(
        pl.when(fillable)
        .then(pl.col("agency_county_fips"))
        .otherwise(pl.col("county_fips"))
        .alias("county_fips")
    )
    unplaced = placed.filter(
        pl.col("county_fips").is_null()
        & pl.col("jurisdiction_level").is_in(list(SINGLE_COUNTY_LEVELS))
    )
    if unplaced.height:
        raise ValueError(
            "single-county agreements with no county after the agencies fallback: "
            f"{unplaced['agreement_id'].to_list()}"
        )
    state_only = placed.filter(pl.col("county_fips").is_null())
    manifest.add_note(
        "county_placement",
        {
            "filled_from_agencies_table": dict(
                zip(
                    filled["agreement_id"].to_list(),
                    filled["agency_county_fips"].to_list(),
                )
            ),
            "agreement_vs_agency_county_disagreements": disagree[
                "agreement_id"
            ].to_list(),
            "state_grain_only": dict(
                zip(
                    state_only["agreement_id"].to_list(),
                    state_only["jurisdiction_level"].to_list(),
                )
            ),
            "rule": "agreement county_fips; agencies-table fallback for "
            "County/Municipal only; statewide and multi-county agencies count at "
            "state grain only",
        },
    )
    logger.info(
        f"County placement: {filled.height} filled from the agencies table, "
        f"{disagree.height} agreement/agency county disagreements, "
        f"{state_only.height} state-grain-only agreements "
        f"({state_only['jurisdiction_level'].value_counts().to_dicts()})"
    )
    return placed.drop("agency_level", "agency_county_fips")


def recode_agreement_type(
    agreements: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """`support_type` -> `agreement_type` (strict), cross-checked vs the id token."""
    out = agreements.with_columns(
        pl.col("support_type").replace_strict(SUPPORT_TYPE_MAP).alias("agreement_type"),
        pl.col("agreement_id")
        .str.split("#")
        .list.get(1)
        .replace_strict(MODEL_TOKEN_MAP)
        .alias("_id_model"),
    )
    manifest.record_categorical(
        "agreement_type", SUPPORT_TYPE_MAP, out["support_type"], out["agreement_type"]
    )
    mismatch = out.filter(pl.col("agreement_type") != pl.col("_id_model"))
    if mismatch.height:
        raise ValueError(
            "support_type disagrees with the agreement_id model token: "
            f"{mismatch.select('agreement_id', 'support_type').to_dicts()}"
        )
    return out.drop("_id_model")


def relabel_successors(
    agreements: pl.DataFrame, manifest: TransformManifest
) -> list[str]:
    """The newer member of each ICE relabel pair - a relabel, not a signing.

    DDP marks ICE's 2011-13 relabel of one MOA under a new model (same agency,
    same signing date, the new label first listed once the old one stops) as
    two agreements, the old one `superseded`. One instrument was signed, so
    the newer member is excluded from `num_agreements_signed` (the original
    carries the signing under its original label); it still counts toward
    `num_agreements_active` while listed. Returns the newer members'
    `agreement_id`s and records the pairs (note) and the exclusion
    (reclassified event) on the manifest.
    """
    pairs = (
        agreements.join(agreements, on=["agency_id", "signed"], suffix="_new")
        .filter(
            (pl.col("status") == "superseded")
            & (pl.col("agreement_type") != pl.col("agreement_type_new"))
            & (pl.col("first_appeared_new") >= pl.col("last_appeared"))
        )
        .select("agreement_id", "agreement_id_new", "signed")
    )
    successors = pairs["agreement_id_new"].unique().to_list()
    if pairs.height != len(successors):
        raise ValueError(f"an agreement relabels two MOAs: {pairs.to_dicts()}")
    manifest.add_note(
        "relabel_pairs",
        {
            "pairs": pairs.select("agreement_id", "agreement_id_new").to_dicts(),
            "handling": "one instrument: the newer member adds no signing "
            "(num_agreements_signed counts the original once, under its original "
            "label in its signing year); the newer member still counts toward "
            "num_agreements_active while listed",
        },
    )
    for year, n in pairs.group_by(pl.col("signed").dt.year()).len().iter_rows():
        manifest.record_reclassified(
            int(year),
            int(n),
            "ICE relabel of an existing MOA (same agency and signing date, new "
            "model): not counted as a second signing in num_agreements_signed",
        )
    if pairs.height:
        logger.info(
            f"ICE relabels counted as one signing each: "
            f"{pairs.select('agreement_id', 'agreement_id_new').to_dicts()}"
        )
    return successors


# =============================================================================
# 6. ICE sheet QA (never rows)
# =============================================================================


def qa_against_ice_sheet(
    path: Path, agreements: pl.DataFrame, as_of: date, manifest: TransformManifest
) -> dict:
    """Compare ICE's current sheet with DDP's active Georgia agreements (note only).

    Returns the QA dict (also written to the manifest as `ice_sheet_qa`). No
    sheet row is ever counted: DDP's identity layer already resolves the
    sheet, and a sheet signing newer than the release waits for the next one.
    """
    sheet_date, _ = _sheet_stamp(SHEET_RE.match(path.name))
    sheet, loss = read_bronze_file(path, return_loss=True)
    manifest.record_read_loss(
        sheet_date.year, path.name, loss["raw_rows"], loss["parsed_rows"]
    )
    manifest.record_file(
        path, sheet_date.year, "ice_sheet_qa", sheet.height, sheet.columns
    )
    missing = [c for c in SHEET_COLUMNS if c not in sheet.columns]
    if missing:
        raise ValueError(f"{path.name}: expected columns missing: {missing}")

    # Every sheet string carries stray spaces in places; strip before comparing,
    # and collapse case + inner whitespace for agency-name matching.
    def norm(col: str) -> pl.Expr:
        return (
            pl.col(col)
            .str.to_uppercase()
            .str.replace_all(r"\s+", " ")
            .str.strip_chars()
        )

    georgia = sheet.filter(
        pl.col("STATE").str.strip_chars() == GEORGIA_SHEET
    ).with_columns(
        norm("LAW ENFORCEMENT AGENCY").alias("_agency"),
        pl.col("SUPPORT TYPE").str.strip_chars().alias("_model"),
        pl.col("SIGNED")
        .cast(pl.Utf8)
        .str.to_datetime("%Y-%m-%d %H:%M:%S", strict=False)
        .dt.date()
        .alias("_signed"),
    )
    active = agreements.filter(pl.col("status") == "active").with_columns(
        norm("agency").alias("_agency")
    )
    all_ddp = set(agreements.select(norm("agency"))["agency"].to_list())
    sheet_names = set(georgia["_agency"].to_list())
    active_names = set(active["_agency"].to_list())
    after = georgia.filter(pl.col("_signed") > as_of)
    qa = {
        "sheet_file": path.name,
        "sheet_georgia_rows": georgia.height,
        "ddp_active_georgia_agreements": active.height,
        "sheet_by_model": dict(
            georgia.group_by("_model").len().sort("_model").iter_rows()
        ),
        "ddp_active_by_model": dict(
            active.group_by("support_type").len().sort("support_type").iter_rows()
        ),
        "sheet_agencies_not_active_in_ddp": sorted(sheet_names - active_names),
        "ddp_active_agencies_not_on_sheet": sorted(active_names - sheet_names),
        "ddp_agencies_not_on_sheet": sorted(all_ddp - sheet_names),
        "sheet_signings_after_ddp_as_of": after.select(
            "LAW ENFORCEMENT AGENCY", "_model", "_signed"
        )
        .with_columns(pl.col("_signed").cast(pl.Utf8))
        .to_dicts(),
        "use": "QA only - no sheet row reaches gold; the next DDP release absorbs "
        "newer signings",
    }
    manifest.add_note("ice_sheet_qa", qa)
    logger.info(
        f"ICE sheet QA: {georgia.height} Georgia rows vs {active.height} DDP active; "
        f"sheet-only {qa['sheet_agencies_not_active_in_ddp']}; "
        f"DDP-active-only {qa['ddp_active_agencies_not_on_sheet']}; "
        f"signed after {as_of}: {qa['sheet_signings_after_ddp_as_of']}"
    )
    return qa


# =============================================================================
# 7. Gold grains
# =============================================================================


def year_frame(first_year: int, as_of: date) -> pl.DataFrame:
    """Every coverage year with its reference date (31 Dec, or as-of for the last)."""
    years = list(range(first_year, as_of.year + 1))
    refs = [date(y, 12, 31) if y < as_of.year else as_of for y in years]
    return pl.DataFrame(
        {"year": years, "_ref": refs}, schema={"year": pl.Int32, "_ref": pl.Date}
    )


def agreement_years(
    agreements: pl.DataFrame, years: pl.DataFrame, relabels: list[str]
) -> pl.DataFrame:
    """One row per (agreement, year) where it was signed that year or in force.

    `_signed`: the calendar year of `signed` is the row's year, except for the
    newer member of an ICE relabel pair (``relabels``), which is the same
    instrument and never adds a signing. `_active`: the agreement was on ICE's
    list on the year's reference date - first listed on or before it and not
    yet absent from a list (`removed_by` is the first list WITHOUT the
    agreement, so `removed_by == ref` is already out).
    """
    ref = pl.col("_ref")
    return (
        agreements.select(
            "agreement_id",
            "county_fips",
            "agreement_type",
            "signed",
            "first_appeared",
            "removed_by",
        )
        .join(years, how="cross")
        .with_columns(
            (
                (pl.col("signed").dt.year() == pl.col("year"))
                & ~pl.col("agreement_id").is_in(relabels)
            ).alias("_signed"),
            (
                (pl.col("first_appeared") <= ref)
                & (pl.col("removed_by").is_null() | (pl.col("removed_by") > ref))
            ).alias("_active"),
        )
        .filter(pl.col("_signed") | pl.col("_active"))
    )


def build_state_rows(membership: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x agreement_type (+ `all`), every Georgia agreement, zero-filled."""
    cube = cube_aggregate(membership, ["year"], ["agreement_type"], COUNT_AGGS)
    grid = complete_grid(
        years.select("year"), {"agreement_type": AGREEMENT_TYPE_VALUES}
    )
    filled = fill_grid(grid, cube, ["year", "agreement_type"], zero_cols=METRIC_COLUMNS)
    logger.info(f"State grain: {filled.height} grid rows from {cube.height} cube cells")
    return filled.with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def build_county_rows(membership: pl.DataFrame, years: pl.DataFrame) -> pl.DataFrame:
    """year x county_fips x agreement_type on the complete 159-county grid."""
    placed = membership.filter(pl.col("county_fips").is_not_null())
    cube = cube_aggregate(
        placed, ["year", "county_fips"], ["agreement_type"], COUNT_AGGS
    )
    grid = complete_grid(
        years.select("year"),
        {"agreement_type": AGREEMENT_TYPE_VALUES},
        county_fips=georgia_county_fips(),
    )
    filled = fill_grid(grid, cube, NATURAL_KEYS, zero_cols=METRIC_COLUMNS)
    logger.info(
        f"County grain: {filled.height:,} grid rows ({cube.height} populated cells)"
    )
    return filled.with_columns(pl.lit("county").alias("detail_level"))


def _blind_years(facts: dict) -> tuple[int, int]:
    """[first, end) of the years whose active stock is not derivable.

    From Georgia's first signing year up to (not including) the year of the
    first dated agreement listing. Earlier years precede every Georgia signing,
    so the listing-window rule's 0 there is a real zero.
    """
    return facts["ga_first_year"], facts["first_list_date"].year


def _span(lo: int, hi: int) -> str:
    """Inclusive year span as prose: '2007' or '2007-2009'."""
    return str(lo) if lo == hi else f"{lo}-{hi}"


def _null_unobservable_active(
    df: pl.DataFrame, facts: dict, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL `num_agreements_active` for Georgia-signed years before the first listing.

    The listing-window rule returns 0 there for agreements that were in force
    (Georgia's 2007 MOAs), because DDP's agreement listing windows begin at
    `first_list_date` (ICE's undated 2007-08 lists attest agencies, not
    agreement windows). A computed 0 would be a false zero on a topic whose
    zeros are real, so the stock is withheld as not derivable; years before
    Georgia's first signing keep their real 0, and the signed count is
    unaffected.
    """
    first_list_date = facts["first_list_date"]
    lo, hi = _blind_years(facts)
    blind = (pl.col("year") >= lo) & (pl.col("year") < hi)
    blind_years = sorted(df.filter(blind)["year"].unique().to_list())
    n = int(
        df.select((blind & pl.col("num_agreements_active").is_not_null()).sum()).item()
    )
    manifest.record_masked(
        "num_agreements_active",
        n,
        "not derivable: Georgia agreements were already signed but the year "
        "ends before the first dated agreement listing "
        f"({first_list_date.isoformat()}), so the listing-window rule would "
        "return a false 0 for agreements in force",
        years=blind_years,
    )
    return df.with_columns(
        pl.when(blind)
        .then(None)
        .otherwise(pl.col("num_agreements_active"))
        .alias("num_agreements_active")
    )


# =============================================================================
# 8. Contract prose and quality checks
# =============================================================================


def _partition_sql(metric: str) -> str:
    """`all` = sum of the four model parts, per (year, county_fips) - one scan."""
    return (
        "SELECT COUNT(*) FROM (SELECT year, county_fips, "
        f"MAX(CASE WHEN agreement_type = 'all' THEN {metric} END) AS total, "
        f"SUM(CASE WHEN agreement_type <> 'all' THEN {metric} END) AS parts, "
        f"COUNT(CASE WHEN agreement_type <> 'all' AND {metric} IS NULL THEN 1 END) "
        "AS null_parts FROM {object} GROUP BY year, county_fips) "
        "WHERE total IS NOT NULL AND null_parts = 0 AND total <> parts"
    )


def _county_within_state_sql(metric: str) -> str:
    """Sum of county rows <= the state row, per (year, agreement_type)."""
    return (
        "SELECT COUNT(*) FROM (SELECT year, agreement_type, "
        f"SUM(CASE WHEN county_fips IS NOT NULL THEN {metric} END) AS county_sum, "
        f"MAX(CASE WHEN county_fips IS NULL THEN {metric} END) AS state_total "
        "FROM {object} GROUP BY year, agreement_type) "
        "WHERE county_sum IS NOT NULL AND state_total IS NOT NULL "
        "AND county_sum > state_total"
    )


def _metric_checks() -> list[dict]:
    """Per-metric partition + county-within-state checks (§15b)."""
    checks: list[dict] = []
    for metric in METRIC_COLUMNS:
        checks.append(
            {
                "name": f"{metric}_types_sum_to_all",
                "description": (
                    f"{metric}: agreement_type = 'all' equals the sum of the four "
                    "models in every (year, county_fips) - each agreement has exactly "
                    "one model. Conditional-aggregation pivot, NULL-guarded."
                ),
                "dimension": "consistency",
                "query": _partition_sql(metric),
                "mustBe": 0,
            }
        )
        checks.append(
            {
                "name": f"{metric}_county_rows_within_state",
                "description": (
                    f"{metric}: county rows sum to at most the state row per (year, "
                    "agreement_type) - statewide and multi-county agencies count at "
                    "state grain only."
                ),
                "dimension": "consistency",
                "query": _county_within_state_sql(metric),
                "mustBe": 0,
            }
        )
    return checks


def _quality_checks(blind_years: tuple[int, int]) -> list[dict]:
    """Every authored check: the per-metric pair plus the structural facts."""
    n_types = len(AGREEMENT_TYPE_VALUES)
    lo, hi = blind_years
    return _metric_checks() + [
        {
            "name": "grids_complete_every_year",
            "description": (
                f"Structural: every year carries {n_types} state rows and "
                f"{N_COUNTIES} x {n_types} county rows (complete grids; a missing "
                "row would read as 'not reported')."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                "COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS s, "
                "COUNT(county_fips) AS c FROM {object} GROUP BY year) "
                f"WHERE s <> {n_types} OR c <> {N_COUNTIES * n_types}"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_year_gaps",
            "description": "Structural: the covered years are contiguous.",
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT COUNT(DISTINCT year) AS n, "
                "MIN(year) AS lo, MAX(year) AS hi FROM {object}) "
                "WHERE n <> hi - lo + 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "signed_never_null",
            "description": (
                "num_agreements_signed is complete: no suppression, and every "
                "empty cell is a real zero."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_agreements_signed IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "active_null_only_before_first_ice_list",
            "description": (
                "Co-null: num_agreements_active is NULL exactly in the years from "
                "Georgia's first signing to the year before the first dated "
                f"agreement listing ({lo} <= year < {hi}) and published in every "
                "other year (earlier years are real zeros)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE (num_agreements_active IS "
                f"NULL) <> (year >= {lo} AND year < {hi})"
            ),
            "mustBe": 0,
        },
        {
            "name": "active_within_cumulative_signed",
            "description": (
                "An agreement in force by a year's reference date was signed by "
                "then (every Georgia signed <= first_appeared), so the active stock "
                "never exceeds the cumulative signings through that year in the "
                "same (county_fips, agreement_type) cell. Window sum, no self-join. "
                "The newer member of an ICE relabel pair carries no signing of its "
                "own (Hall County's 2013 JEM relabel of its 2008 MOA); its listing "
                "window holds no 31 December in this release, so the identity holds "
                "in every cell."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT num_agreements_active AS active, "
                "SUM(num_agreements_signed) OVER (PARTITION BY county_fips, "
                "agreement_type ORDER BY year ROWS BETWEEN UNBOUNDED PRECEDING "
                "AND CURRENT ROW) AS signed_to_date FROM {object}) "
                "WHERE active IS NOT NULL AND active > signed_to_date"
            ),
            "mustBe": 0,
        },
    ]


def _limitations(f: dict) -> str:
    state_only = "; ".join(
        f"{name} ({n})" for name, n in f["state_only_agencies"].items()
    )
    return (
        "Calendar years, not federal fiscal years (an enforcement-program "
        "topic): `year` is the calendar year the agreement was SIGNED for "
        "`num_agreements_signed`, and the calendar year on whose 31 December the "
        "in-force stock is taken for `num_agreements_active`, so a figure here "
        "will not match a count reported for a federal fiscal year (October 1 - "
        "September 30). "
        f"Coverage runs from {f['first_year']} (the program's first signing, "
        f"{f['first_signed']}) to {f['as_of'].year}; Georgia's first agreements "
        f"were signed in {f['ga_first_year']}, so earlier years are real zeros. "
        f"{f['as_of'].year} is partial: this release is current to "
        f"{f['as_of']} (the latest ICE list the Deportation Data Project "
        "absorbed), and its active count is taken on that date instead of 31 "
        f"December. ICE's own list of {f['sheet_date']} already shows "
        f"{f['sheet_newer']} Georgia signing(s) after that date, which the next "
        "release will carry. "
        "`num_agreements_active` counts agreements on ICE's list on 31 December, "
        "derived from the listing window (first list showing the agreement on "
        "or before the date, and no later list without it). Listing lags "
        "signing: since March 2025 ICE dates its own lists and the lag is days; "
        "before that the lists are undated and dated here by their Wayback "
        "Machine capture, weeks to months late (Gwinnett's October 2009 MOA was "
        "first captured in April 2010, so it is not active on 31 December "
        "2009), and an agreement's end is the first capture without it. The "
        "Deportation Data Project's agreement listing windows begin with the "
        f"first archived ICE list it dates ({f['first_list_date']}); ICE's "
        "undated 2007-08 lists attest agencies, not agreement windows. The "
        "active count is therefore NULL (not derivable) for "
        f"{_span(f['ga_first_year'], f['first_list_date'].year - 1)}, when "
        "Georgia agreements were already in force; "
        f"{_span(f['first_year'], f['ga_first_year'] - 1)} precede "
        "every Georgia signing and are real zeros, and the signed count is "
        "complete in every year. "
        "These are agreements, not agencies: one agency may hold up to three "
        "at once (one per model), and every renewal or re-signing ICE listed is "
        "a new agreement in the year it was signed. The count of distinct agencies is "
        "not published here. ICE relabeled Hall County's 2008 Jail & Task Force "
        "MOA as a Jail Enforcement Model MOA in 2013 (same signing date); the "
        "source keeps both labels as agreements, but it is one instrument, so "
        "2008 counts that signing once, under Jail & Task Force. "
        "`agreement_type` merges the historical spellings (`JAIL ENFORCEMENT`, "
        "`Jail Enforcement` -> jail enforcement model; `TASK FORCE` -> task "
        "force model) and keeps the 2008-2013 combined jail & task force MOA "
        "distinct. "
        "Geography is the signing agency's county: a municipal police "
        "department counts in the county it sits in. Statewide and "
        f"multi-county agencies - {state_only} - have no single county and "
        "appear in state rows only, so county rows sum to at most the state "
        "row. "
        "No suppression: rows are agreements between ICE and an agency, not "
        "people, so the domain's county small-cell rule does not apply and "
        "every published zero is real. The agency behind each agreement (its "
        "FBI ORI) is not published yet. Signing dates are ICE's printed dates "
        "after the Deportation Data Project's corrections."
    )


def _contract_columns(f: dict) -> list[dict]:
    """Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                "Calendar year (NOT the federal fiscal year): the signing year "
                "for num_agreements_signed; for num_agreements_active, the year "
                "on whose 31 December the in-force stock is taken "
                f"({f['as_of']} for {f['as_of'].year}). "
                f"{f['first_year']}-{f['as_of'].year}; {f['as_of'].year} runs "
                f"through {f['as_of']}."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13139",
            "description": (
                "5-digit FIPS of the signing agency's county (a municipal police "
                "department's county). NULL on state rows. Statewide and "
                "multi-county agencies (Department of Corrections, Department of "
                "Public Safety, the Northern Judicial Circuit Probation Office) "
                "appear in state rows only."
            ),
        },
        {
            "name": "agreement_type",
            "type": "string",
            "nullable": False,
            "validValues": AGREEMENT_TYPE_VALUES,
            "example": "task_force_model",
            "short_description": "287(g) model: jail, task force or warrant service.",
            "description": (
                "The 287(g) support model: 'jail_enforcement_model' (officers "
                "screen people booked into the jail), 'task_force_model' "
                "(officers enforce immigration law during routine policing), "
                "'warrant_service_officer' (officers serve ICE administrative "
                "warrants in the jail), 'jail_and_task_force' (the 2008-2013 "
                "combined MOA - Hall County's in Georgia - kept distinct, not "
                "split); 'all' = total. Historical spellings are merged."
            ),
        },
        {
            "name": "num_agreements_signed",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 37,
            "short_description": "287(g) agreements signed in the year.",
            "description": (
                "Number of 287(g) agreements (memoranda of agreement between ICE "
                "and a state or local agency, one per support model) signed in "
                "the calendar year. A renewal or re-signing is a new agreement; "
                "ICE's 2013 relabel of Hall County's 2008 MOA is not a new "
                "signing: the MOA counts once, in 2008, under jail_and_task_force. "
                "Complete in every year - a 0 is a real zero."
            ),
        },
        {
            "name": "num_agreements_active",
            "type": "int64",
            "unit": "count",
            "example": 125,
            "null_meaning": (
                "not derivable: Georgia agreements were already signed but the "
                "year ends before the first dated agreement listing "
                f"({f['first_list_date']}), so the in-force stock cannot be read "
                "from listing dates"
            ),
            "short_description": "Agreements in force at year end.",
            "description": (
                "Number of agreements on ICE's participating-agencies list on 31 "
                f"December of the year - on {f['as_of']} (the release's as-of "
                f"date) for {f['as_of'].year} - from the listing window: first "
                "listed on or before the date and not yet dropped. Same event "
                "as the signed count, taken as a stock. Listing lags signing "
                "(days since March 2025; weeks to months earlier, when lists are "
                "dated by Wayback capture). NULL for "
                f"{_span(f['ga_first_year'], f['first_list_date'].year - 1)}, when "
                "Georgia agreements were in force before the first dated "
                f"agreement listing ({f['first_list_date']}): the rule would "
                "return a false 0. Earlier years precede every Georgia signing "
                "and are real zeros."
            ),
        },
    ]


# =============================================================================
# 9. main()
# =============================================================================


def prepare_agreements(manifest: TransformManifest) -> tuple[pl.DataFrame, dict]:
    """Read the three data files; return placed + recoded Georgia agreements + facts."""
    agreements, facts = read_agreements(_newest(AGREEMENTS_RE, _ddp_stamp), manifest)
    agencies = read_agencies(
        _newest(AGENCIES_RE, _ddp_stamp), manifest, facts["as_of"].year
    )
    agreements = place_counties(agreements, agencies, manifest)
    agreements = recode_agreement_type(agreements, manifest)
    relabels = relabel_successors(agreements, manifest)
    sheet_path = _newest(SHEET_RE, _sheet_stamp)
    qa = qa_against_ice_sheet(sheet_path, agreements, facts["as_of"], manifest)

    state_only = agreements.filter(pl.col("county_fips").is_null())
    facts |= {
        "first_year": facts["first_signed"].year,
        "ga_first_year": int(agreements["signed"].dt.year().min()),
        "sheet_date": _sheet_stamp(SHEET_RE.match(sheet_path.name))[0],
        "sheet_newer": len(qa["sheet_signings_after_ddp_as_of"]),
        "state_only_agencies": dict(
            state_only.group_by("agency").len().sort("agency").iter_rows()
        ),
        "relabel_successors": relabels,
    }
    manifest.add_note(
        "release_facts",
        {k: (v.isoformat() if isinstance(v, date) else v) for k, v in facts.items()},
    )
    return agreements, facts


def build_gold(agreements: pl.DataFrame, facts: dict) -> pl.DataFrame:
    """Both grains, harmonized; the as-of active count must equal DDP's status."""
    as_of = facts["as_of"]
    years = year_frame(facts["first_year"], as_of)
    membership = agreement_years(agreements, years, facts["relabel_successors"])
    active_now = membership.filter((pl.col("year") == as_of.year) & pl.col("_active"))
    n_status_active = agreements.filter(pl.col("status") == "active").height
    if active_now.height != n_status_active:
        # DDP's `status == 'active'` means "on the current sheet"; the listing
        # rule on the as-of date must reproduce it exactly.
        raise ValueError(
            f"active on {as_of} by listing window ({active_now.height}) != "
            f"status 'active' ({n_status_active}) - check the as-of derivation"
        )
    return pl.concat(
        harmonize_columns(
            [build_state_rows(membership, years), build_county_rows(membership, years)],
            STANDARD_COLUMNS,
            TARGET_TYPES,
        )
    )


def emit_contract(facts: dict) -> None:
    """Write the ODCS contract from the column declaration and release facts."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "287(g) agreements between U.S. Immigration and Customs Enforcement "
            "and Georgia law-enforcement agencies - the memoranda of agreement "
            "under INA section 287(g) that deputize state and local officers to "
            "perform immigration-enforcement functions. Counts of agreements "
            "signed in each calendar year and of agreements in force at year end, "
            "by support model (jail enforcement, task force, warrant service "
            "officer, and the 2008-2013 combined jail & task force MOA), statewide "
            "and by the signing agency's county, from the Deportation Data "
            "Project's reconstruction of every ICE participating-agencies list "
            "since 2008 plus ICE and DHS records back to 2002."
        ),
        title="ICE 287(g) Agreements with Georgia Agencies",
        summary=(
            "287(g) agreements Georgia sheriffs, police and state agencies signed "
            "with ICE each year, and how many were in force, by model and county."
        ),
        columns=_contract_columns(facts),
        source=(
            "U.S. Immigration and Customs Enforcement, via the Deportation Data "
            "Project (ice-287g): every archived ICE 287(g) participating-agencies "
            "list, resolved into agreement records"
        ),
        source_url="https://github.com/deportationdata/ice-287g",
        update_frequency="irregular",
        year_range=(facts["first_year"], facts["as_of"].year),
        limitations=_limitations(facts),
        quality_checks=_quality_checks(_blind_years(facts)),
        # No suppression anywhere: the topic is exempt from the county
        # small-cell rule (rows are agreements), so every zero is real and a
        # NULL means only "not derivable" (see null_meaning).
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        search_aliases={
            "en": [
                "police ICE partnerships",
                "sheriff ICE agreements",
                "local immigration enforcement",
                "policing immigrant communities",
                "policing migrants",
                "deputized officers",
                "task force model",
                "jail enforcement model",
                "warrant service officers",
                "287g program",
            ],
            "es": [
                "policía y ICE",
                "policía local",
                "alguaciles y ICE",
                "la migra",
                "acuerdos 287g",
                "oficiales deputizados",
                "control de inmigración",
                "policía e inmigrantes",
                "policía y migrantes",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Georgia agreements, placed in counties and recoded; QA against ICE.
    agreements, facts = prepare_agreements(manifest)

    # 2. Each agreement's signing year and in-force years -> both grains.
    combined = build_gold(agreements, facts)

    # 3. Geography nulling, collision guard, dedup (a formality on complete grids).
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    # Tie-break: both grids are complete cross products from complete_grid, so
    # no key repeats; sort_col documents the rule the shared dedup would apply.
    combined = deduplicate_by_levels(
        combined,
        {"county": NATURAL_KEYS, "state": ["year", "agreement_type"]},
        sort_col="num_agreements_signed",
    )

    # 4. The one mask: the active stock in Georgia-signed years before the first
    #    dated listing.
    combined = _null_unobservable_active(combined, facts, manifest)
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(
            "NULL-rate spikes (expected: active stock not derivable for "
            f"{_span(facts['ga_first_year'], facts['first_list_date'].year - 1)}): "
            f"{spikes.details}"
        )
    validate_output(
        combined,
        required_non_null=[
            "year",
            "agreement_type",
            "num_agreements_signed",
            "detail_level",
        ],
    )

    # 5. Manifest stats on the final frame, export, manifest.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 6. Contract, then ALWAYS LAST: validate the gold against it.
    emit_contract(facts)
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
