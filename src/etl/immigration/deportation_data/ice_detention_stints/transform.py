"""Transform the Deportation Data Project's ICE detention *stints* bronze into
the ``ice_detention_stints`` gold fact table.

Bronze is one row per **book-in to one detention facility** nationally
(3,202,317 rows, 53 columns, 2022-10-01 -> 2026-08-06 plus a pre-window
residue). Gold keeps the stints at facilities whose ``state == 'GA'`` and
aggregates them into the sub_topic's shared gold shape
(``src/etl/immigration/CLAUDE.md``, "Gold shape") via the helpers in
``deportation_data/_shared.py``:

- **state rows** - calendar ``year`` x ``month`` (``all`` + each month) x
  ``demographic`` x ``arresting_agency_group`` x ``release_reason`` x
  ``citizenship_country`` as a full cross product with ``all`` totals,
  zero-filled (a state zero is real);
- **county rows** - ``year`` x ``county_fips`` on the complete 159-county grid
  with every categorical pinned to ``all``, then the domain's
  disclosure-control rule (``_shared.suppress_county_cells``): counts below 5
  withheld, zero included, with complementary suppression (the ended-within-
  stints complement is deliberately not registered, matching
  ``ice_detention_stays`` — a still-open remainder of 1–4 people at a
  detention facility is a facility-population fact, not a person; see the
  contract limitations), and the average
  withheld wherever its N is withheld.

Measure family (data-cleaning-standards §2a): ONE - the facility book-in.
``num_stints`` (the key metric: this topic *is* the headcount of book-ins),
``num_stints_ended`` (the same stints, restricted to those with a book-out -
the N behind the average) and ``avg_stint_length_days`` (mean length of the
ended stints) all describe the same observed event. The bond columns
(``initial_bond_set_amount``, ``bond_posted_amount``, ``bond_posted_date``)
measure a *different* event - a bond decision by a judge or ICE, absent for
93% of stints - and are NOT promoted; they are a separate topic if ever
published (the bronze doc's family 2). ``criminality`` is deliberately outside
this topic's categorical budget: it is served by ``ice_arrests``,
``ice_detainers`` and ``ice_removals``, and the three slots here go to the
fields that are unique to detention (how the stint ended, which agency's
arrest produced it, citizenship).

Decisions (verified against the bronze on 2026-09-06):

- **Geography is the FACILITY'S, never the person's.** ``state == 'GA'``
  selects stints at Georgia facilities (134,281 rows); ``county`` is the
  facility's county as DDP geocoded it from the facility address and resolves
  through the shared ``add_county_fips``. The ``SAVANNAH HOLD ROOM`` (996
  stints) has a NULL county and contributes to state rows only. Facility
  grouping is keyed on ``detention_facility_code`` (the ICE DETLOC), never the
  name - ``COBBJGA`` appears under two names. Three Georgia facilities carry a
  NULL ``state`` and ``county`` in the source (Whitfield County Jail, D. Ray
  James in Folkston, DeKalb County Jail - 49 book-ins); they are placed in
  Georgia and their county by DETLOC before the state filter
  (``_shared.NULL_STATE_GEORGIA_FACILITIES``) and recorded as reclassified.
- **Event date** = ``book_in_date_time`` taken at face value, which is the
  Eastern date: DDP labels the column UTC, but ICE records the facility's
  local wall-clock time (``_shared``, "Time zones"), and every facility here
  is in Georgia. ``stint_length_days`` equals ``book_out - book_in`` exactly.
  ``filter_to_coverage`` enforces the release's 2022-10-01 -> 2026-08-06
  window, which drops the pre-window residue: stints that began before the
  FOIA window and were still open inside it (1,597 in Georgia, 24,974
  nationally - the bronze doc's "31 in Georgia" counts only calendar 2021;
  January-September 2022 book-ins are pre-window too). Recorded per year.
- **Dedup = DDP's ``duplicate_drop_row`` flag**, the rule the sibling
  ``ice_arrests`` applies. It is true for 749 Georgia rows (none pre-window);
  ``duplicate_likely`` / ``duplicate_likely_sameday`` are investigated and
  logged but not used (they coincide with the drop flag). ``stint_ID``,
  ``stay_ID`` and ``unique_identifier`` are person/event keys and are never
  read.
- **``release_reason``**: ``detention_release_reason`` through the shared
  ``RELEASE_REASON_MAP``; a NULL reason is a stint with no book-out (still held
  at extraction) and becomes ``still_detained`` - a real category, so the
  partition is exact. The transform asserts the three "ended" signals
  (book-out, reason, length) are exactly co-null before relying on this.
- **``arresting_agency_group``**: DDP's ``apprehension_final_program_group``
  (``ICE`` / ``CBP``); NULL (6.6% of Georgia stints) becomes ``unknown`` so the
  partition is exact.
- **``avg_stint_length_days``** is the mean of ``stint_length_days`` over the
  ended stints in the cell, computed from a day-sum and a day-count carried
  through the cube and divided after the grid fill (exact, not an average of
  averages); NULL where no stint in the cell has ended. No ``unit`` - days are
  neither a percentage nor a score - guarded by authored ``>= 0`` and
  ``<= coverage window`` quality checks instead.
- **§4b**: ``stint_length_days`` is NULLed at event level (before averaging)
  where negative or longer than the coverage window (1,406 days) - impossible
  for a stint booked in on or after 2022-10-01. Georgia's maximum is 1,097.9
  days and nothing masks in this release; the guard stays. ``birth_year``,
  ``entry_date``, ``final_order_date``, ``departed_date``, ``stay_length_days``
  (8,116 days) carry impossible values but are not promoted.
- **Dedup tie-break**: ``deduplicate_by_levels(..., sort_col="num_stints")`` is
  a formality - both grids are complete cross products built by
  ``complete_grid``, so no natural key can repeat; the guard
  ``assert_no_natural_key_collisions`` runs first regardless.

Usage:
    uv run python -m src.etl.immigration.deportation_data.ice_detention_stints.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.immigration.deportation_data import _shared as sh
from src.utils.crosswalks import add_county_fips, load_counties_dimension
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

TOPIC = "ice_detention_stints"
BRONZE_DIR = Path("data/bronze/immigration/deportation_data/ice_detention_stints")
GOLD_DIR = Path("data/gold/immigration/ice_detention_stints")

# One dated release file per bronze dir (the downloader stamps the coverage end
# date because DDP overwrites `detention-stints-latest.parquet` in place).
BRONZE_FILE_RE = re.compile(
    r"^ice_detention_stints_(?P<release>\d{4}-\d{2}-\d{2})\.parquet$"
)

GEORGIA = "GA"
STATE_COL = "state"
COUNTY_COL = "county"
FACILITY_COL = "detention_facility"
FACILITY_CODE_COL = "detention_facility_code"
BOOK_IN_COL = "book_in_date_time"
BOOK_OUT_COL = "book_out_date_time"
LENGTH_COL = "stint_length_days"
RELEASE_REASON_COL = "detention_release_reason"
GENDER_COL = "gender"
AGENCY_GROUP_COL = "apprehension_final_program_group"
CITIZENSHIP_COL = "citizenship_country"
DROP_FLAG_COL = "duplicate_drop_row"
EVENT_DATE = "_event_date"

# Bronze columns the transform reads. Projected at scan time so the 53-column,
# 3.2M-row national file never materializes; the person/event keys
# (`unique_identifier`, `stay_ID`, `stint_ID`) are deliberately absent.
BRONZE_COLUMNS = [
    BOOK_IN_COL,
    BOOK_OUT_COL,
    LENGTH_COL,
    RELEASE_REASON_COL,
    STATE_COL,
    COUNTY_COL,
    FACILITY_COL,
    FACILITY_CODE_COL,
    GENDER_COL,
    AGENCY_GROUP_COL,
    CITIZENSHIP_COL,
    DROP_FLAG_COL,
    "duplicate_likely",
    "duplicate_likely_sameday",
]

DEDUP_REASON = "duplicate_drop_row = true (DDP's recommended duplicate-stint drop)"
STATE_ONLY = "state_only"

# The longest stint physically possible in this release: booked in on the
# first day of the coverage window and still held on the last (+1 for the
# fractional day). Anything longer is a §4b impossible value.
COVERAGE_DAYS = (sh.ICE_COVERAGE[1] - sh.ICE_COVERAGE[0]).days + 1

# =============================================================================
# 2. Normalization maps (topic-specific)
# =============================================================================

# ICE's gender field, strict: `Unknown` -> NULL so the cube counts those stints
# toward the `all` demographic only (the demographics dimension has no
# unknown-gender key); any label outside these three raises. The manifest
# records the same rule with `Unknown -> all` so the reviewer sees where the
# rows went.
GENDER_STRICT_MAP: dict[str, str | None] = {**sh.GENDER_MAP, "Unknown": None}
GENDER_MANIFEST_MAP: dict[str, str] = {**sh.GENDER_MAP, "Unknown": sh.ALL}

# Manifest labels for the NULL -> category routes (a map key can't be NULL).
NULL_RELEASE_REASON_LABEL = "(NULL: no book-out, still held at extraction)"
NULL_AGENCY_GROUP_LABEL = "(NULL: program group not recorded)"

# =============================================================================
# 3. Output schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "month",
    "county_fips",
    "demographic",
    "arresting_agency_group",
    "release_reason",
    "citizenship_country",
    "num_stints",
    "num_stints_ended",
    "avg_stint_length_days",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "month": pl.Utf8,
    "county_fips": pl.Utf8,
    "demographic": pl.Utf8,
    "arresting_agency_group": pl.Utf8,
    "release_reason": pl.Utf8,
    "citizenship_country": pl.Utf8,
    "num_stints": pl.Int64,
    "num_stints_ended": pl.Int64,
    "avg_stint_length_days": pl.Float64,
    "detail_level": pl.Utf8,
}

COUNT_COLUMNS = ["num_stints", "num_stints_ended"]
METRIC_COLUMNS = COUNT_COLUMNS + ["avg_stint_length_days"]
CATEGORICALS = [
    "demographic",
    "arresting_agency_group",
    "release_reason",
    "citizenship_country",
]
STATE_CUBE_COLUMNS = ["month"] + CATEGORICALS
NATURAL_KEYS = ["year", "month", "county_fips"] + CATEGORICALS
STATE_KEYS = [k for k in NATURAL_KEYS if k != "county_fips"]
GRID_KEYS = ["year", "month"] + CATEGORICALS

# Every value each state-grain categorical takes, `all` first. The grid is the
# cross product of these lists with the coverage time frame.
GRID_VALUES: dict[str, list[str]] = {
    "demographic": sh.DEMOGRAPHIC_VALUES,
    "arresting_agency_group": [sh.ALL] + sh.ARRESTING_AGENCY_GROUP_VALUES,
    "release_reason": [sh.ALL] + sh.RELEASE_REASON_VALUES,
    "citizenship_country": [sh.ALL] + sh.CITIZENSHIP_VALUES,
}
MONTH_TOKENS = [sh.ALL] + sh.MONTHS

# Working columns carried through the cube so the average is exact: the sum
# of stint lengths and the number of (valid) lengths in the cell. Dropped once
# the average is computed, before harmonize/export.
SUM_DAYS = "_sum_days"
NUM_DAYS = "_num_days"
CUBE_ZERO_COLUMNS = COUNT_COLUMNS + [SUM_DAYS, NUM_DAYS]

# One aggregation set for both grains: book-ins, ended stints, and the
# day-sum/day-count behind the average (polars `sum`/`count` skip NULLs).
CUBE_AGGS = [
    pl.len().cast(pl.Int64).alias("num_stints"),
    pl.col("_ended").sum().cast(pl.Int64).alias("num_stints_ended"),
    pl.col(LENGTH_COL).sum().cast(pl.Float64).alias(SUM_DAYS),
    pl.col(LENGTH_COL).count().cast(pl.Int64).alias(NUM_DAYS),
]


# =============================================================================
# 4. Contract prose and quality checks
# =============================================================================


def _partition_check(
    name: str, part_col: str, metric: str, violation_op: str, description: str
) -> dict:
    """One-scan pivot check at state grain: a categorical's parts vs its `all` row.

    ``violation_op`` is the comparison that flags a violation (`<>` for an
    exact partition, `>` for a parts-within-total bound). Conditional
    aggregation, never a self-join (§15b); `county_fips IS NULL` scopes the
    check to state rows, whose counts are complete (zero-filled).
    """
    keys = ", ".join(k for k in GRID_KEYS if k != part_col)
    query = (
        "SELECT COUNT(*) FROM ("
        f"SELECT {keys}, "
        f"MAX(CASE WHEN {part_col} = 'all' THEN {metric} END) AS total, "
        f"SUM(CASE WHEN {part_col} <> 'all' THEN {metric} END) AS parts "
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
            f"{expected} rows - one per categorical combination - and no slot "
            "outside the window exists. A missing zero cell or a stray month "
            "would otherwise pass every partition-sum check."
        ),
        "dimension": "completeness",
        "query": query,
        "mustBe": 0,
    }


def _partition_checks_for(metric: str) -> list[dict]:
    """The five state-grain partition/bound checks, for one count column."""
    return [
        _partition_check(
            f"state_gender_parts_within_total_{metric}",
            "demographic",
            metric,
            ">",
            f"At state grain male + female <= all for {metric} within each "
            "(year, month, arresting_agency_group, release_reason, "
            "citizenship_country) cell: ICE's `Unknown` gender counts toward "
            "`all` only.",
        ),
        _partition_check(
            f"state_months_sum_to_annual_total_{metric}",
            "month",
            metric,
            "<>",
            f"Exact partition in time: the monthly rows of {metric} sum to the "
            "month = 'all' calendar-year row in every state cell (every stint "
            "has a book-in date).",
        ),
        _partition_check(
            f"state_arresting_agency_group_parts_sum_to_total_{metric}",
            "arresting_agency_group",
            metric,
            "<>",
            f"Exact partition: cbp + ice + unknown = all for {metric} in every "
            "state cell (a NULL program group is published as unknown).",
        ),
        _partition_check(
            f"state_release_reason_parts_sum_to_total_{metric}",
            "release_reason",
            metric,
            "<>",
            f"Exact partition: the seven release_reason values sum to all for "
            f"{metric} in every state cell (a stint with no book-out is "
            "published as still_detained).",
        ),
        _partition_check(
            f"state_citizenship_parts_sum_to_total_{metric}",
            "citizenship_country",
            metric,
            "<>",
            f"Exact partition: the named countries + other + unknown sum to all "
            f"for {metric} in every state cell (a NULL country maps to unknown).",
        ),
    ]


def _county_rollup_check(metric: str) -> dict:
    return {
        "name": f"county_rollup_within_state_total_{metric}",
        "description": (
            f"Published county {metric} never sum to more than the state annual "
            "total (the Savannah hold room has no county, and withheld cells "
            "make the county rollup strictly smaller)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, "
            f"SUM(CASE WHEN county_fips IS NOT NULL THEN {metric} END) "
            "AS county_sum, "
            "MAX(CASE WHEN county_fips IS NULL AND month = 'all' AND "
            "demographic = 'all' AND arresting_agency_group = 'all' AND "
            "release_reason = 'all' AND citizenship_country = 'all' "
            f"THEN {metric} END) AS state_total "
            "FROM {object} GROUP BY year) "
            "WHERE county_sum IS NOT NULL AND state_total IS NOT NULL "
            "AND county_sum > state_total"
        ),
        "mustBe": 0,
    }


QUALITY_CHECKS: list[dict] = [
    _grid_completeness_check(),
    {
        "name": "month_vocabulary",
        "description": "month is 'all' or a zero-padded '01'-'12' token.",
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE month IS NULL OR month NOT IN ("
            + ", ".join(f"'{m}'" for m in MONTH_TOKENS)
            + ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rows_are_annual_totals",
        "description": (
            "Structural: county rows (county_fips IS NOT NULL) carry month = 'all' "
            "and every categorical = 'all' - the disclosure-control rule publishes "
            "no county breakdowns."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND ("
            "month <> 'all' OR demographic <> 'all' OR arresting_agency_group <> 'all' "
            "OR release_reason <> 'all' OR citizenship_country <> 'all')"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_rows_have_complete_counts",
        "description": (
            "Structural: state rows are a zero-filled full cross product, so no "
            "count is NULL there (suppression applies to county rows only)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND ("
            "num_stints IS NULL OR num_stints_ended IS NULL)"
        ),
        "mustBe": 0,
    },
    *_partition_checks_for("num_stints"),
    *_partition_checks_for("num_stints_ended"),
    {
        "name": "ended_within_stints",
        "description": (
            "num_stints_ended never exceeds num_stints: an ended stint is one of "
            "the book-ins in the cell (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_stints_ended IS NOT NULL "
            "AND num_stints IS NOT NULL AND num_stints_ended > num_stints"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_non_negative",
        "description": (
            "avg_stint_length_days is never negative (a duration; the column has "
            "no unit so no range check is derived for it)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_stint_length_days IS NOT NULL "
            "AND avg_stint_length_days < 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_within_coverage_window",
        "description": (
            f"avg_stint_length_days never exceeds {COVERAGE_DAYS} days - a stint "
            f"booked in on or after {sh.ICE_COVERAGE[0].isoformat()} cannot be "
            f"longer than the coverage window ending {sh.ICE_COVERAGE[1].isoformat()} "
            "(the §4b guard applied to stint_length_days at event level)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_stint_length_days IS NOT NULL "
            f"AND avg_stint_length_days > {COVERAGE_DAYS}"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_null_iff_ended_below_5",
        "description": (
            "State rows: avg_stint_length_days is NULL exactly when "
            "num_stints_ended is below 5 (no ended stint to average, or an "
            "average over one to four people - those people's own durations, "
            "withheld at every grain) and present otherwise. County rows are "
            "covered by avg_null_when_ended_withheld."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
            "num_stints_ended IS NOT NULL AND "
            "((avg_stint_length_days IS NULL) <> (num_stints_ended < 5))"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_null_when_ended_withheld",
        "description": (
            "County rows: avg_stint_length_days is NULL wherever num_stints_ended "
            "is withheld - an average over fewer than five people is disclosive "
            "(disclosure rule 5, dependents)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND "
            "avg_stint_length_days IS NOT NULL AND num_stints_ended IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "still_detained_has_no_ended",
        "description": (
            "Co-null rule: rows with release_reason = 'still_detained' have no "
            "book-out by definition, so num_stints_ended = 0 and "
            "avg_stint_length_days is NULL."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE release_reason = 'still_detained' "
            "AND ((num_stints_ended IS NOT NULL AND num_stints_ended <> 0) "
            "OR avg_stint_length_days IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "ended_reasons_have_all_stints_ended",
        # The complement of still_detained_has_no_ended (raised by the Claude
        # review): every non-'still_detained' release reason is a book-out, so
        # in those rows every stint has ended.
        "description": (
            "Co-null rule (complement): rows whose release_reason is a real "
            "book-out reason (anything other than 'still_detained' or 'all') "
            "have num_stints_ended = num_stints, NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE release_reason NOT IN "
            "('still_detained', 'all') AND num_stints IS NOT NULL AND "
            "num_stints_ended IS NOT NULL AND num_stints_ended <> num_stints"
        ),
        "mustBe": 0,
    },
    # --- County-grid structural facts the disclosure design depends on: the
    # generic disclosure check only catches counts in [1, 5) and cannot see a
    # missing row, a published zero, or a county rollup above the state total.
    {
        "name": "county_grid_complete",
        "description": (
            "Structural: the county file is a complete 159-county grid in every "
            "year, so a withheld cell is indistinguishable from an absent county."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS c FROM {object} "
            "WHERE county_fips IS NOT NULL GROUP BY year) WHERE c <> 159"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_counts_never_zero",
        "description": (
            "The county rule withholds zero as well as 1-4, so no county count "
            "column ever publishes a 0 (the generic validator only rejects 1-4)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND ("
            "num_stints = 0 OR num_stints_ended = 0)"
        ),
        "mustBe": 0,
    },
    _county_rollup_check("num_stints"),
    _county_rollup_check("num_stints_ended"),
]


def _limitations(
    *,
    georgia_rows: int,
    pre_window: int,
    ddp_dropped: int,
    counted: int,
    state_only: int,
    resolved_share: float,
    still_detained_share: float,
) -> str:
    start, end = sh.ICE_COVERAGE
    return (
        "Calendar years, not federal fiscal years: `year` and `month` come from "
        "the stint's book-in date in Eastern time (ICE records each facility's "
        "local wall-clock time, although DDP labels the column UTC; every "
        "facility here is in Georgia, so the recorded date is the Eastern date), "
        "so figures here will NOT match ICE's own or "
        "the Deportation Data Project's published FY totals (federal FY runs "
        f"October 1 - September 30). Coverage is the release window "
        f"{start.isoformat()} through {end.isoformat()}: calendar {start.year} is "
        f"October-December only and {end.year} stops on {end.strftime('%-d %B')}, "
        "so both end years are partial and a year-over-year chart dips at both "
        f"ends. Of the {georgia_rows:,} Georgia stint rows in the source, "
        f"{pre_window:,} were booked in BEFORE {start.isoformat()} (back to "
        "October 2021) and were still open when the FOIA window opened; they are "
        "the residue of earlier detention, not a series, and are dropped. "
        f"{ddp_dropped:,} rows DDP flags as duplicate book-ins (duplicate_drop_row) "
        f"are also dropped, leaving {counted:,} stints. Three Georgia facilities "
        "have no state or county in the source (Whitfield County Jail, D. Ray "
        "James in Folkston, DeKalb County Jail); they are placed in Georgia and "
        "their county by facility code, so their book-ins are counted. "
        "A STINT IS A BOOK-IN TO ONE FACILITY, NOT A PERSON: someone transferred "
        "between facilities has several stints inside one detention stay (a "
        "transfer into Stewart from Folkston is a new stint at Stewart), and "
        "`transferred` is the most common way a Georgia stint ends. "
        f"{counted:,} Georgia stints are therefore NOT {counted:,} people; use "
        "ice_detention_stays for person-level questions (how many "
        "people were detained, how long a whole detention lasted). "
        "GEOGRAPHY IS THE DETENTION FACILITY'S COUNTY, NEVER THE PERSON'S: "
        "`county_fips` is the county where the facility sits, as geocoded by DDP "
        "from the facility address. Stewart County (Stewart Detention Center), "
        "Charlton County (the three Folkston processing centers), Irwin County "
        "(Irwin County Detention Center), Fulton County (the Atlanta hold room "
        "and U.S. Penitentiary) and Clayton County (Robert A. Deyton) hold ICE "
        "detention facilities, and their rows measure DETENTION CAPACITY IN THAT "
        "COUNTY, not residents of it - Stewart County has about 5,000 residents "
        "and tens of thousands of book-ins. Nothing in the source says where the "
        "detained person lived or was arrested. Only about a dozen Georgia "
        "counties hold any facility, so most county rows are withheld/empty by "
        "design. The Savannah hold room has no county in the source and "
        f"contributes to state rows only ({state_only:,} stints; "
        f"{resolved_share:.1%} of counted stints resolved to a county), so "
        "county rows sum to slightly less than the state total. "
        "Disclosure control (the platform's own rule; the source has none): "
        "county rows are annual totals with every categorical pinned to `all` "
        "(`month`, `release_reason`, `arresting_agency_group` and "
        "`citizenship_country` are published at state grain only), on a "
        "complete 159-county x 5-year grid; any county count below 5 - ZERO "
        "INCLUDED - is withheld as NULL, with complementary suppression so a "
        "withheld cell cannot be recovered by subtraction, and "
        "avg_stint_length_days is withheld wherever its N (num_stints_ended) is. "
        "The still-open remainder num_stints - num_stints_ended is deliberately "
        "NOT treated as a disclosive complement at county grain (the same "
        "decision as ice_detention_stays): it counts people still held at a "
        "detention facility on the extraction date, an attribute of the facility "
        "population rather than of an identifiable person, and withholding it "
        "would blank the ended count for the largest facility counties to hide "
        "remainders of one to three. "
        "A county NULL therefore means 'fewer than five, possibly none', never a "
        "real zero; state rows are complete and a state 0 is a real zero. "
        "avg_stint_length_days is the mean length of stints that had ENDED by "
        f"{end.isoformat()} ({still_detained_share:.1%} of counted stints were "
        "still open and carry no length), so the most recent months are biased "
        "SHORT - a long stint that began recently is still open and excluded - "
        "and `still_detained` rows never carry an average. "
        "`demographic` is ICE's own gender determination (`Male` / `Female`), not "
        "self-reported; ICE's `Unknown` counts toward `all` only, so male + "
        "female is at most `all`. `citizenship_country` names the 22 countries "
        "most frequent among Georgia records across the ICE and immigration-court "
        "sources; every other country is `other` and an unrecorded country is "
        "`unknown`. `arresting_agency_group` is DDP's program-group flag for the "
        "arrest that led to the detention: `cbp` means a Border Patrol or port "
        "arrest whose subject was then detained in Georgia, `ice` an ICE arrest, "
        "`unknown` no recorded program. `release_reason` is ICE's book-out reason "
        "collapsed to seven values; `other` pools rare outcomes (voluntary "
        "departure, transfer to the U.S. Marshals, court-ordered release, death, "
        "escape and similar)."
    )


COUNTY_NULL_MEANING = (
    "withheld: fewer than 5, including zero - county rows only; state rows are complete"
)
_START, _END = sh.ICE_COVERAGE

# Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level.
CONTRACT_COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "Calendar year the stint began (the book-in date at the facility, in "
            "Eastern time) - "
            f"NOT the federal fiscal year ICE reports by. {_START.year} covers "
            f"October-December only; {_END.year} runs through {_END.isoformat()}."
        ),
    },
    {
        "name": "month",
        "type": "string",
        "nullable": False,
        "validValues": MONTH_TOKENS,
        "example": "all",
        "short_description": (
            "Calendar month of the book-in, or 'all' for the annual total."
        ),
        "description": (
            "Calendar month of the book-in, '01'-'12', or 'all' for the "
            "calendar-year total. County rows carry 'all' only (monthly counts "
            "are published at state grain)."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13259",
        "description": (
            "5-digit FIPS of the county where the DETENTION FACILITY sits (DDP's "
            "geocode of the facility address) - not the person's residence or "
            "place of arrest. NULL on state rows. Stints at the Savannah hold "
            "room (no county in the source) appear in state rows only. Only "
            "about a dozen Georgia counties hold a facility; the rest are on "
            "the grid with every count withheld."
        ),
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": sh.DEMOGRAPHIC_VALUES,
        "example": "all",
        "description": (
            "ICE's own gender determination (agency-assigned, not "
            "self-reported): 'male', 'female', or 'all'. ICE's 'Unknown' "
            "counts toward 'all' only, so male + female is at most 'all'. "
            "County rows carry 'all' only."
        ),
    },
    {
        "name": "arresting_agency_group",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["arresting_agency_group"],
        "example": "ice",
        "short_description": (
            "Which agency's arrest led to the detention: ICE, CBP, or unknown."
        ),
        "description": (
            "The Deportation Data Project's program-group flag for the arrest "
            "that put the person in detention: 'ice' (an ICE enforcement "
            "program), 'cbp' (a Border Patrol or port-of-entry arrest whose "
            "subject was then held in Georgia), or 'unknown' (no program "
            "recorded); 'all' = total. The three parts sum exactly to 'all'. "
            "County rows carry 'all' only."
        ),
    },
    {
        "name": "release_reason",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["release_reason"],
        "example": "transferred",
        "short_description": "How the stint at this facility ended.",
        "description": (
            "How the stint ended, from ICE's book-out reason collapsed to seven "
            "values: 'transferred' (moved to another facility - the most common "
            "outcome), 'removed' (deported from this facility), "
            "'released_on_bond' (bond set by an immigration judge or ICE), "
            "'paroled' (any parole), 'released_on_order' (order of recognizance "
            "or supervision), 'other', or 'still_detained' (no book-out as of "
            f"{_END.isoformat()}); 'all' = total. 'other' is a mixed bucket "
            "and NOT all of it is a release: in Georgia about a quarter of it "
            "is 'Processing Disposition Changed Locally' (an administrative "
            "re-booking at the same facility), the rest is transfer to the "
            "U.S. Marshals or another agency, voluntary departure/return, "
            "relief granted by an immigration judge, proceedings terminated, "
            "court-ordered release, withdrawal, death and escape. The seven "
            "parts sum exactly to 'all'. County rows carry 'all' only."
        ),
    },
    {
        "name": "citizenship_country",
        "type": "string",
        "nullable": False,
        "validValues": GRID_VALUES["citizenship_country"],
        "example": "mexico",
        "short_description": "Citizenship country (22 named, else 'other').",
        "description": (
            "Citizenship country as recorded by ICE, mapped to the sub_topic's "
            "shared vocabulary: the 22 countries most frequent among Georgia "
            "records across the ICE and EOIR sources, 'other' for every other "
            "country, 'unknown' for stateless / unknown / unrecorded labels; "
            "'all' = total. Published at state grain only - county rows carry "
            "'all'. Not a demographic - no FK to the demographics dimension."
        ),
    },
    {
        "name": "num_stints",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 2734,
        "short_description": "Book-ins to ICE detention facilities in the cell.",
        "description": (
            "Number of stints - book-ins to one detention facility in Georgia - "
            "that began in the cell, after DDP's duplicate flag is applied. "
            "Counts book-ins, not people: a person transferred between two "
            "Georgia facilities is two stints. State rows are complete (a 0 is "
            "a real zero); county counts below 5, zero included, are withheld "
            "as NULL."
        ),
    },
    {
        "name": "num_stints_ended",
        "type": "int64",
        "unit": "count",
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 2698,
        "short_description": (
            "Stints in the cell that had a book-out by the coverage end."
        ),
        "description": (
            "The stints in the cell that had ended (a recorded book-out) by "
            f"{_END.isoformat()} - the N behind avg_stint_length_days. "
            "num_stints - num_stints_ended is the number still held at "
            "extraction (the 'still_detained' release_reason). Always 0 on "
            "still_detained rows. State rows are complete; county counts below "
            "5, zero included, are withheld as NULL."
        ),
    },
    {
        "name": "avg_stint_length_days",
        "type": "float64",
        "null_meaning": (
            "state rows: no ended stint in the cell (num_stints_ended = 0), so no "
            "average exists; county rows: withheld because num_stints_ended is "
            "withheld (fewer than 5, including zero) or no ended stints"
        ),
        "example": 21.4,
        "short_description": "Mean length in days of the stints that had ended.",
        "description": (
            "Mean stint length in days (fractional; book-out minus book-in) over "
            "the ended stints in the cell - an exact mean, not an average of "
            "averages. Only stints with a book-out contribute, so recent months "
            "are biased short (long stints still open are excluded). NULL where "
            "num_stints_ended is 0 and, on county rows, wherever "
            "num_stints_ended is withheld (an average over fewer than five "
            "people is disclosive). Unitless duration: guarded by the "
            f"avg_non_negative and avg_within_coverage_window ({COVERAGE_DAYS} "
            "days) quality checks; the §4b guard NULLs any event-level length "
            "that is negative or longer than the window before averaging (none "
            "in this release - the Georgia maximum is 1,097.9 days)."
        ),
    },
]


# =============================================================================
# 5. Bronze reading and event preparation
# =============================================================================


def read_georgia_stints(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Scan the national parquet once; return the projected Georgia rows.

    Two plans share one scan via ``collect_all``: a lightweight national
    aggregate (row count + DDP drop-flag count, logged so the reconciliation
    with the bronze doc is on the run log) and the Georgia slice with the
    state filter and column projection pushed into the parquet reader.

    A parquet read cannot drop rows the way a CSV parser can, so there is no
    read-loss event to record; the whole-file row count on ``record_file`` is
    the raw count.
    """
    match = BRONZE_FILE_RE.match(path.name)
    if match is None:
        raise ValueError(f"unexpected bronze file name: {path.name}")
    release = match["release"]

    lf = pl.scan_parquet(path)
    schema = lf.collect_schema()
    missing = [c for c in BRONZE_COLUMNS if c not in schema.names()]
    if missing:
        raise ValueError(f"{path.name}: missing expected bronze column(s) {missing}")

    national_plan = lf.select(
        pl.len().alias("rows"),
        pl.col(DROP_FLAG_COL).fill_null(False).sum().alias("flagged"),
        (pl.col(BOOK_IN_COL).dt.date() < sh.ICE_COVERAGE[0]).sum().alias("pre_window"),
    )
    # Georgia facilities whose state (and county) the source leaves NULL are
    # placed in Georgia first (`_shared.NULL_STATE_GEORGIA_FACILITIES`), so the
    # state filter below cannot drop their book-ins.
    placed = sh.null_state_georgia_facility(STATE_COL, FACILITY_CODE_COL)
    georgia_plan = (
        lf.with_columns(placed.alias("_null_state_placed"))
        .with_columns(
            sh.place_null_state_georgia_facilities(
                STATE_COL, COUNTY_COL, FACILITY_CODE_COL
            )
        )
        .filter(pl.col(STATE_COL) == GEORGIA)
        .select(BRONZE_COLUMNS + ["_null_state_placed"])
    )
    national, georgia = pl.collect_all([national_plan, georgia_plan])
    for year, n in (
        georgia.filter(pl.col("_null_state_placed"))
        .group_by(pl.col(BOOK_IN_COL).dt.year().alias("_y"))
        .len()
        .sort("_y")
        .iter_rows()
    ):
        manifest.record_reclassified(
            int(year),
            int(n),
            "book-in at a Georgia facility whose state and county the source "
            "leaves NULL, placed in Georgia by DETLOC "
            "(_shared.NULL_STATE_GEORGIA_FACILITIES)",
        )
    georgia = georgia.drop("_null_state_placed")

    n_rows = int(national["rows"].item())
    logger.info(
        f"{path.name}: {n_rows:,} national rows; DDP duplicate_drop_row flags "
        f"{int(national['flagged'].item()):,}; "
        f"{int(national['pre_window'].item()):,} booked in before "
        f"{sh.ICE_COVERAGE[0].isoformat()}"
    )
    logger.info(
        f"Georgia filter ({STATE_COL} == {GEORGIA!r}, the FACILITY's state): kept "
        f"{georgia.height:,} of {n_rows:,} rows"
    )
    # The whole-file row count goes on the manifest (the file spans every
    # year, so it is keyed by the release's coverage-end year and stamped with
    # the release date as its era); per-year bronze counts are Georgia rows.
    manifest.record_file(
        path, int(release[:4]), f"ddp_release_{release}", n_rows, schema.names()
    )
    return georgia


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


def _investigate_duplicate_flags(df: pl.DataFrame) -> None:
    """Log DDP's three duplicate flags on the Georgia slice (drop flag only is used).

    ``duplicate_likely`` / ``duplicate_likely_sameday`` are DDP's looser
    flags; they are reported for the review but do not drive any drop.
    """
    flags = df.select(
        pl.col(DROP_FLAG_COL).sum().alias("drop_true"),
        pl.col(DROP_FLAG_COL).null_count().alias("drop_null"),
        pl.col("duplicate_likely").sum().alias("likely_true"),
        pl.col("duplicate_likely").null_count().alias("likely_null"),
        pl.col("duplicate_likely_sameday").sum().alias("sameday_true"),
        pl.col("duplicate_likely_sameday").null_count().alias("sameday_null"),
        (pl.col(DROP_FLAG_COL) & ~pl.col("duplicate_likely").fill_null(False))
        .sum()
        .alias("drop_without_likely"),
    ).to_dicts()[0]
    logger.info(f"DDP duplicate flags on the Georgia slice: {flags}")


def prepare_stints(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia rows -> counted stints with gold keys attached.

    Order matters for the manifest: bronze counts are the Georgia rows per
    calendar year of the book-in (before any drop), then the coverage-window
    and DDP-duplicate drops are recorded per year.
    """
    # Book-in timestamps are taken at face value (see the module docstring);
    # the calendar date is the event date.
    df = df.with_columns(pl.col(BOOK_IN_COL).dt.date().alias(EVENT_DATE))
    df = sh.add_calendar_keys(df, EVENT_DATE)
    _record_by_year(df, manifest, "bronze")
    _investigate_duplicate_flags(df)

    # Pre-window book-ins are stints that began before the FOIA window and
    # were still open inside it - a residue, not a series.
    df = sh.filter_to_coverage(df, EVENT_DATE, sh.ICE_COVERAGE, manifest)

    # DDP's recommended drop flag: ICE records some book-ins more than once for
    # administrative reasons; DDP marks the repeats.
    flag = pl.col(DROP_FLAG_COL).fill_null(False)
    n_null_flag = df[DROP_FLAG_COL].null_count()
    if n_null_flag:
        logger.warning(
            f"{n_null_flag:,} Georgia row(s) have a NULL {DROP_FLAG_COL}; "
            "treated as not-a-duplicate (kept)"
        )
    dropped = df.filter(flag)
    _record_by_year(dropped, manifest, "filtered", DEDUP_REASON)
    df = df.filter(~flag)
    logger.info(
        f"DDP duplicate flag: dropped {dropped.height:,} Georgia row(s) "
        f"(e.g. {dropped.head(3).select(FACILITY_CODE_COL, EVENT_DATE).to_dicts()}); "
        f"{df.height:,} stints retained"
    )

    # The three "ended" signals must be exactly co-null: `still_detained` is
    # derived from the NULL reason and the average from the NULL length.
    mismatch = df.select(
        (pl.col(BOOK_OUT_COL).is_null() != pl.col(RELEASE_REASON_COL).is_null())
        .sum()
        .alias("reason"),
        (pl.col(BOOK_OUT_COL).is_null() != pl.col(LENGTH_COL).is_null())
        .sum()
        .alias("length"),
    ).to_dicts()[0]
    if mismatch["reason"] or mismatch["length"]:
        raise RuntimeError(
            "book_out_date_time is not co-null with detention_release_reason / "
            f"stint_length_days ({mismatch}); the still_detained derivation and "
            "the average assume it is - investigate before proceeding"
        )
    return df.with_columns(pl.col(BOOK_OUT_COL).is_not_null().alias("_ended"))


def _null_implausible_stint_lengths(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """§4b: NULL a stint length that is negative or longer than the coverage window.

    Applied at EVENT level (before the cube) because the gold metric is an
    average derived from this column: the stint keeps its row and still counts
    in num_stints / num_stints_ended, but a physically impossible length
    cannot enter the mean. Recorded on the manifest when anything masks.
    """
    length = pl.col(LENGTH_COL)
    bad = length.is_not_null() & ((length < 0) | (length > COVERAGE_DAYS))
    n = int(df.select(bad.sum()).item())
    observed_max = df[LENGTH_COL].max()
    if n:
        years = df.filter(bad)["year"].unique().to_list()
        manifest.record_masked(
            LENGTH_COL,
            n,
            f"impossible stint length (negative or > {COVERAGE_DAYS}-day coverage "
            "window) NULLed at event level before averaging into "
            "avg_stint_length_days; the stint still counts",
            years=years,
        )
        df = df.with_columns(
            pl.when(bad).then(None).otherwise(length).alias(LENGTH_COL)
        )
    logger.info(
        f"§4b stint-length guard [0, {COVERAGE_DAYS}] days: {n:,} value(s) masked; "
        f"Georgia maximum {observed_max:,.1f} days"
    )
    return df


def recode_categoricals(df: pl.DataFrame) -> pl.DataFrame:
    """Map the four categoricals onto the shared vocabularies.

    Every ``replace_strict`` raises on a label its map does not carry (no
    silent NULL); citizenship routes unlisted countries to `other` by design.
    NULL release reason -> `still_detained`, NULL program group -> `unknown`.
    """
    return df.with_columns(
        pl.col(GENDER_COL)
        .replace_strict(GENDER_STRICT_MAP, return_dtype=pl.Utf8)
        .alias("demographic"),
        pl.col(AGENCY_GROUP_COL)
        .replace_strict(sh.ARRESTING_AGENCY_GROUP_MAP, return_dtype=pl.Utf8)
        .fill_null(sh.ARRESTING_AGENCY_GROUP_UNKNOWN)
        .alias("arresting_agency_group"),
        pl.col(RELEASE_REASON_COL)
        .replace_strict(sh.RELEASE_REASON_MAP, return_dtype=pl.Utf8)
        .fill_null(sh.RELEASE_REASON_STILL_DETAINED)
        .alias("release_reason"),
        sh.citizenship_key_expr(CITIZENSHIP_COL).alias("_citizenship_key"),
    )


def record_categoricals(
    events: pl.DataFrame, gold: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Record every recode against the raw bronze column and the FINAL gold column.

    The gold series is post-cube so ``gold_values_produced`` matches the
    contract enum (which includes the `all` marginal). The maps are the
    effective raw -> key entries, with a labelled entry for each NULL route
    (a map key cannot be NULL, and the reviewer must see where NULLs went).
    """
    manifest.record_categorical(
        "demographic", GENDER_MANIFEST_MAP, events[GENDER_COL], gold["demographic"]
    )
    manifest.record_categorical(
        "arresting_agency_group",
        {
            **sh.ARRESTING_AGENCY_GROUP_MAP,
            NULL_AGENCY_GROUP_LABEL: sh.ARRESTING_AGENCY_GROUP_UNKNOWN,
        },
        events[AGENCY_GROUP_COL],
        gold["arresting_agency_group"],
    )
    observed_reasons = set(events[RELEASE_REASON_COL].drop_nulls().unique().to_list())
    manifest.record_categorical(
        "release_reason",
        {
            **{k: v for k, v in sh.RELEASE_REASON_MAP.items() if k in observed_reasons},
            NULL_RELEASE_REASON_LABEL: sh.RELEASE_REASON_STILL_DETAINED,
        },
        events[RELEASE_REASON_COL],
        gold["release_reason"],
    )
    manifest.record_categorical(
        "citizenship_country",
        sh.effective_map(
            events[CITIZENSHIP_COL], sh.citizenship_key_expr(CITIZENSHIP_COL)
        ),
        events[CITIZENSHIP_COL],
        gold["citizenship_country"],
    )


# =============================================================================
# 6. County resolution (the facility's county)
# =============================================================================


def _facility_lookup(events: pl.DataFrame) -> pl.DataFrame:
    """One row per DETLOC code: its names, DDP county, resolved FIPS and stint count.

    Keyed on the code because names and codes are not 1:1 (`COBBJGA` carries
    two names). Raises if one code maps to more than one county - the county
    is a property of the facility.
    """
    lookup = (
        events.group_by(FACILITY_CODE_COL)
        .agg(
            pl.col(FACILITY_COL).unique().sort().alias("_names"),
            pl.col(COUNTY_COL).unique().alias("_counties"),
            pl.col("county_fips").unique().alias("_fips"),
            pl.len().alias("len"),
        )
        .sort("len", descending=True)
    )
    multi = lookup.filter(pl.col("_counties").list.len() > 1)
    if multi.height:
        raise ValueError(
            "a facility code maps to more than one county: "
            f"{multi.select(FACILITY_CODE_COL, '_counties').to_dicts()}"
        )
    return lookup.with_columns(
        pl.col("_counties").list.first().alias(COUNTY_COL),
        pl.col("_fips").list.first().alias("county_fips"),
    ).join(
        load_counties_dimension().select("county_fips", "county_name"),
        on="county_fips",
        how="left",
    )


def _log_resolution(lookup: pl.DataFrame) -> None:
    """Log the facility table + resolution rate; raise below 90 percent."""
    total = int(lookup["len"].sum())
    resolved = int(lookup.filter(pl.col("county_fips").is_not_null())["len"].sum())
    share = resolved / total if total else 0.0
    logger.info(
        "Facilities by DETLOC code (names, county, stints): "
        f"{lookup.select(FACILITY_CODE_COL, '_names', 'county_name', 'len').to_dicts()}"
    )
    collisions = lookup.filter(pl.col("_names").list.len() > 1)
    if collisions.height:
        logger.info(
            "Facility codes carrying more than one name (grouped on the code): "
            f"{collisions.select(FACILITY_CODE_COL, '_names').to_dicts()}"
        )
    logger.info(
        f"County resolution: {resolved:,} of {total:,} Georgia stints ({share:.1%}) "
        f"placed in the facility's county; {total - resolved:,} state-only at "
        f"{lookup.filter(pl.col('county_fips').is_null())[FACILITY_CODE_COL].to_list()}"
    )
    if share < 0.90:
        raise ValueError(
            f"only {share:.1%} of Georgia stints resolved to a county - investigate "
            "the facility county values before proceeding"
        )


def _record_resolution(lookup: pl.DataFrame, manifest: TransformManifest) -> None:
    """Manifest: facility code -> county name and facility name -> county name.

    Values are names, not FIPS, so every placement is auditable by eye;
    `state_only` marks the facilities that contribute to state rows alone.
    The name-keyed map is the readable one; the code-keyed map is the one the
    grouping actually uses.
    """
    gold_name = pl.col("county_name").fill_null(STATE_ONLY)
    by_code = lookup.with_columns(gold_name.alias("_gold"))
    manifest.record_categorical(
        "detention_facility_code_county",
        dict(zip(by_code[FACILITY_CODE_COL].to_list(), by_code["_gold"].to_list())),
        bronze_series=by_code[FACILITY_CODE_COL],
        gold_series=by_code["_gold"],
    )
    by_name = by_code.explode("_names")
    manifest.record_categorical(
        "detention_facility_county",
        dict(zip(by_name["_names"].to_list(), by_name["_gold"].to_list())),
        bronze_series=by_name["_names"],
        gold_series=by_name["_gold"],
    )


def resolve_facility_counties(
    events: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Attach `county_fips` = the facility's county; NULL = state only.

    The county name is DDP's geocode of the facility address, resolved through
    the shared ``add_county_fips``. A named county that fails to resolve is a
    crosswalk bug and raises; a NULL county (the Savannah hold room) is
    state-only by design. The facility table is logged, gated at 90 percent
    resolution and recorded on the manifest.
    """
    out = add_county_fips(events, COUNTY_COL)
    if out.height != events.height:
        raise RuntimeError("county crosswalk join changed the row count")
    unresolved = out.filter(
        pl.col(COUNTY_COL).is_not_null() & pl.col("county_fips").is_null()
    )
    if unresolved.height:
        raise ValueError(
            "facility county names not in the counties dimension: "
            f"{unresolved[COUNTY_COL].unique().to_list()}"
        )
    lookup = _facility_lookup(out)
    _log_resolution(lookup)
    _record_resolution(lookup, manifest)
    return out


# =============================================================================
# 7. Gold grains
# =============================================================================


def _with_average(df: pl.DataFrame) -> pl.DataFrame:
    """sum of days / number of ended stints with a length; NULL where none ended."""
    return df.with_columns(
        pl.when(pl.col(NUM_DAYS) > 0)
        .then(pl.col(SUM_DAYS) / pl.col(NUM_DAYS))
        .otherwise(None)
        .cast(pl.Float64)
        .alias("avg_stint_length_days")
    ).drop(SUM_DAYS, NUM_DAYS)


def build_state_rows(events: pl.DataFrame) -> pl.DataFrame:
    """Full cross product year x month x demographic x categoricals, zero-filled."""
    cube = sh.cube_aggregate(events, ["year"], STATE_CUBE_COLUMNS, CUBE_AGGS)
    grid = sh.complete_grid(sh.state_time_frame(sh.ICE_COVERAGE), GRID_VALUES)
    filled = sh.fill_grid(grid, cube, GRID_KEYS, zero_cols=CUBE_ZERO_COLUMNS)
    logger.info(
        f"State grain: {filled.height:,} grid rows from {cube.height:,} cube cells "
        f"({filled.height - cube.height:,} zero-filled)"
    )
    return _with_average(filled).with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def build_county_rows(events: pl.DataFrame) -> pl.DataFrame:
    """year x county_fips annual totals on the complete 159-county grid (raw counts)."""
    placed = events.filter(pl.col("county_fips").is_not_null())
    agg = (
        placed.group_by(["year", "county_fips"])
        .agg(CUBE_AGGS)
        .with_columns([pl.lit(sh.ALL).alias(c) for c in ["month"] + CATEGORICALS])
    )
    grid = sh.complete_grid(
        sh.county_time_frame(sh.ICE_COVERAGE),
        {c: [sh.ALL] for c in CATEGORICALS},
        county_fips=sh.georgia_county_fips(),
    )
    filled = sh.fill_grid(
        grid,
        agg,
        ["year", "month", "county_fips"] + CATEGORICALS,
        zero_cols=CUBE_ZERO_COLUMNS,
    )
    logger.info(
        f"County grain: {filled.height:,} grid rows ({agg.height:,} county-years with "
        f"stints, {placed.height:,} stints placed)"
    )
    return _with_average(filled).with_columns(pl.lit("county").alias("detail_level"))


def emit_contract(
    manifest: TransformManifest, events: pl.DataFrame, georgia_rows: int
) -> None:
    """Emit the ODCS contract with this run's reconciliation figures inlined."""
    counted = events.height
    by_reason = manifest.tracker.filtered_explicit_by_reason()
    pre_window = sum(
        n for reason, n in by_reason.items() if "before coverage start" in reason
    )
    placed = int(events["county_fips"].is_not_null().sum())
    still_detained = int((~events["_ended"]).sum())
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="ICE Detention Book-ins at Georgia Facilities",
        summary=(
            "Monthly book-ins to ICE detention facilities in Georgia since October "
            "2022, how each stint ended and how long it lasted; annual totals by "
            "the facility's county."
        ),
        description=(
            "Detention stints - book-ins to one ICE detention facility in "
            f"Georgia - from {_START.isoformat()} through {_END.isoformat()}, "
            "aggregated from the person-level detention records ICE released "
            "under FOIA (Hausman v. ICE) and the Deportation Data Project "
            "processed. A stint is time at ONE facility; a person transferred "
            "between facilities has several stints, so this is the facility-level "
            "view of detention (use ice_detention_stays for people). Counts of "
            "stints begun, stints ended, and the mean stint length in days, by "
            "calendar month, ICE's gender determination, which agency's arrest "
            "led to the detention (ICE or CBP), how the stint ended (transferred, "
            "removed, bonded out, paroled, released on order, other, or still "
            "detained), and citizenship country at state level; annual totals by "
            "the DETENTION FACILITY'S county - Stewart, Charlton (Folkston), "
            "Irwin, Fulton and Clayton hold the large facilities, and their rows "
            "measure detention capacity, not residents."
        ),
        columns=CONTRACT_COLUMNS,
        source=(
            "Deportation Data Project - ICE detention stints (ICE detention "
            "records released under FOIA in Hausman v. ICE, processed by DDP into "
            "one row per facility book-in)"
        ),
        source_url="https://deportationdata.org/data/processed/ice.html",
        update_frequency="irregular",
        year_range=(_START.year, _END.year),
        limitations=_limitations(
            georgia_rows=georgia_rows,
            pre_window=pre_window,
            ddp_dropped=by_reason.get(DEDUP_REASON, 0),
            counted=counted,
            state_only=counted - placed,
            resolved_share=placed / counted if counted else 0.0,
            still_detained_share=still_detained / counted if counted else 0.0,
        ),
        quality_checks=QUALITY_CHECKS,
        suppressed_to_null=True,
        # Every published 0 is real: county 0-4 are NULLed (domain doc).
        zero_is_real=True,
        default_detail="states",
        search_aliases={
            "en": [
                "immigration detention",
                "immigrant detention centers",
                "migrant detention",
                "undocumented detainees",
                "ICE detention facilities",
                "detainee transfers",
                "detention admissions",
                "time at facility",
                "deportation from detention",
                "deported detainees",
            ],
            "es": [
                "centros de detención",
                "detención de inmigrantes",
                "detención de migrantes",
                "indocumentados detenidos",
                "instalaciones de ICE",
                "centros de la migra",
                "traslados de detenidos",
                "ingresos a detención",
                "detenciones de inmigración",
                "deportación desde detención",
            ],
        },
    )


# =============================================================================
# 8. main()
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. One dated release; scan it once, keep the projected Georgia rows.
    paths = sorted(
        p for p in BRONZE_DIR.glob("*.parquet") if BRONZE_FILE_RE.match(p.name)
    )
    if len(paths) != 1:
        raise RuntimeError(
            f"expected exactly one dated ice_detention_stints release in "
            f"{BRONZE_DIR}, found {[p.name for p in paths]}"
        )
    raw = read_georgia_stints(paths[0], manifest)
    georgia_rows = raw.height

    # 2. Calendar keys, coverage window, DDP duplicate drop, §4b length guard,
    #    categoricals, the facility's county.
    events = prepare_stints(raw, manifest)
    del raw
    events = _null_implausible_stint_lengths(events, manifest)
    events = recode_categoricals(events)
    events = resolve_facility_counties(events, manifest)
    counted = events.height
    logger.info(f"Georgia stints counted: {counted:,}")

    # 3. Two grains on the shared gold columns; categoricals recorded against
    #    the final state gold column (post-cube, so `all` is included).
    cube_input = events.select(
        "year",
        "month",
        "county_fips",
        "demographic",
        "arresting_agency_group",
        "release_reason",
        pl.col("_citizenship_key").alias("citizenship_country"),
        "_ended",
        LENGTH_COL,
    )
    state = build_state_rows(cube_input)
    county = build_county_rows(cube_input)
    record_categoricals(events, state, manifest)
    combined = pl.concat(
        harmonize_columns([state, county], STANDARD_COLUMNS, TARGET_TYPES)
    )

    # 4. Disclosure control. Averages over fewer than five ended stints are
    #    withheld at EVERY grain (they are those people's own durations), then
    #    the county rule: counts below 5 (zero included) withheld,
    #    complementary suppression, the average withheld with its N.
    combined, thin = sh.null_thin_averages(
        combined, {"avg_stint_length_days": "num_stints_ended"}
    )
    for col, n in thin.items():
        manifest.record_masked(
            col, n, "average over fewer than 5 ended stints withheld (all grains)"
        )
    combined, suppression = sh.suppress_county_cells(
        combined,
        count_cols=COUNT_COLUMNS,
        derived={"avg_stint_length_days": (None, "num_stints_ended")},
    )
    suppression.log()
    suppression.record(manifest)

    # 5. Geography nulling, collision guard, dedup (a formality on complete grids).
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    # Tie-break: both grids are complete cross products built by complete_grid,
    # so no key repeats; sort_col documents the rule the shared dedup would apply.
    combined = deduplicate_by_levels(
        combined,
        {"county": NATURAL_KEYS, "state": STATE_KEYS},
        sort_col="num_stints",
    )

    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(
        combined, required_non_null=["year", "month", "demographic", "detail_level"]
    )

    # 6. Manifest stats on the final frame, export, manifest.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 7. Contract, with this run's reconciliation figures inlined.
    emit_contract(manifest, events, georgia_rows)

    # 8. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
