"""Transform ICE detention stays (Deportation Data Project) into gold.

Source: one parquet (`ice_detention_stays_2026-08-06.parquet`, 1,264,756 rows
x 71 columns) of every **stay** in ICE detention nationally - one row per
uninterrupted period in custody, possibly spanning several facilities - built
by DDP from the stint-level FOIA release (*Hausman v. ICE*), plus the sibling
stint-level parquet (`ice_detention_stints/ice_detention_stints_2026-08-06.parquet`,
one row per facility book-in), which decides WHICH stays are Georgia's and
WHERE in Georgia they are placed. The transform keeps every stay that had at
least one stint at a Georgia facility and aggregates them into the sub_topic's
shared gold shape (`src/etl/immigration/CLAUDE.md`, "Gold shape"):

- **state rows** - calendar `year` x `month` (`all` + each month) x
  `demographic` x `arresting_agency_group` x `release_reason` x
  `citizenship_country` as a full cross product with `all` totals, counts
  zero-filled (a state zero is real);
- **county rows** - `year` x `county_fips` on the complete 159-county grid
  with every categorical pinned to `all`, then the domain's disclosure-control
  rule (`_shared.suppress_county_cells`): counts below 5 withheld, zero
  included, with complementary suppression.

Measure family (data-cleaning-standards §2a): ONE. Every metric describes the
same event - one stay in ICE detention: the key metric `num_stays` (stays
booked in - the topic is a headcount of detention stays, and the count is
published in every state cell, while the averages are withheld wherever fewer
than five stays ended), `num_stays_ended` (the subset with a book-out - the N
the two duration averages are taken over), `avg_stay_length_days` (mean length
of the ended stays, WHOLE stay), `avg_days_in_georgia` (mean part of those same
ended stays spent at Georgia facilities - a same-event variant: the Georgia
share of the stay's own duration) and `avg_facilities_per_stay` (mean number of
facilities a stay passed through - a same-event variant measuring transfer
intensity). The bond columns (`initial_bond_set_amount`, `bond_posted_amount`,
`bond_posted_date`) are a second family - a bond is an immigration judge's
decision, not a property of being detained - and are not promoted (a later
`ice_detention_bonds` topic).
`n_stays` (the person's lifetime number of stays) is not published: it
re-identifies repeat detainees. `criminality` is in the sub_topic vocabulary
but outside this topic's categorical budget (three categoricals + gender).

Key decisions (each also recorded on the manifest):

- **Membership: a stay is Georgia's if ANY of its stints was at a Georgia
  facility** (stints `state == 'GA'`, linked by `stay_ID`, DDP's
  `duplicate_drop_row` stints dropped exactly as the stints topic drops them).
  This replaced (2.0.0) the stays file's own `state_longest == 'GA'` reading,
  which dropped every stay that passed through Georgia but spent longer
  elsewhere: in the 2022-10-01 -> 2026-08-06 window 78,248 stays touched
  Georgia against 68,369 by longest facility (a strict subset), 31,385 by
  first and 44,679 by last. The ~9,900 added stays spent most of their time in
  Arizona, Mississippi, Texas and Louisiana and a median of about a week in
  Georgia; most of them ended in Georgia. Georgia stints with a NULL `stay_ID`
  (53 in this release) cannot be linked to a stay and are logged, not counted.
  Every non-null Georgia `stay_ID` must exist in the stays file (raises
  otherwise - a release mismatch would silently drop stays).
- **County: one Georgia county per stay - where it spent the most days.**
  Each stay's Georgia stints are summed by the facility's county (stint days =
  book-out - book-in; an open stint runs to the end of the coverage end date,
  2026-08-07 00:00 on the facility's clock - DDP stamps the column UTC,
  but the values are local wall-clock times). A NULL county (the Savannah
  hold room) is its own candidate; if it wins the stay is state-only. Ties go
  to the county with the most recent Georgia book-in, then the lower FIPS,
  NULL last (no exact tie in this release). A stay is counted in ONE county
  only, so county rows can never sum above the state total. County names
  resolve through the shared `add_county_fips`, as in `ice_detention_stints`;
  a named county that fails to resolve, or a facility code carrying two
  counties, raises. About 31,000
  stays touched more than one Georgia location (most often the Atlanta hold
  room and Stewart, or Folkston and Stewart).
- **`avg_days_in_georgia`** = mean Georgia days over the ENDED stays with a
  valid length - exactly the stays `avg_stay_length_days` averages - so it is
  censored the same way and cannot exceed it. Overlapping Georgia stints of one
  stay (3 stays in this release, none flagged by DDP's duplicate flag; summing
  them overshot the stay's own length by up to 117 days) are counted once: a
  stint is credited only with time after every earlier stint of the stay has
  ended. The same trimmed days drive the county choice.
- **Whole-stay measures describe the whole stay.** `year` / `month` come from
  the STAY's book-in (which may be outside Georgia for a stay transferred in),
  and `avg_stay_length_days`, `avg_facilities_per_stay`, `release_reason`,
  `arresting_agency_group`, `citizenship_country` and `demographic` all
  describe the whole stay, including time outside Georgia.
- **Year is the calendar year of `stay_book_in_date_time` in Eastern time**,
  not a federal fiscal year. ICE records the facility's local wall-clock time
  (DDP's UTC label is wrong; `_shared`, "Time zones"), so the book-in is
  re-read in the first facility's zone and converted to America/New_York -
  a no-op for the stays that began in Georgia. The three Georgia facilities
  with a NULL state in the stints file are placed in Georgia by DETLOC before
  the membership filter (`_shared.NULL_STATE_GEORGIA_FACILITIES`).
  `filter_to_coverage` enforces the release's 2022-10-01 ->
  2026-08-06 window. Stays booked in before the window are the left-censored
  residue of detentions that were still open when the FOIA window opened
  (back to 2004, `stay_length_days` up to 8,116) - not a series - and are
  dropped with a recorded reason.
- **`stay_ID` is unique per row** (asserted on the Georgia slice) and never
  reaches gold, nor do `unique_identifier`, `stint_ID` or the delimited
  `detention_facility_codes_all`. The transform also runs the bronze doc's
  cross-check - distinct non-null `stay_ID` in the stints parquet equals the
  stays row count - and logs (never fails on) the result.
- **§4b**: `stay_length_days` is NULLed when negative or longer than the
  coverage window (`_null_impossible_durations`); `n_stints` is NULLed when
  below 1 (`_null_impossible_stint_counts`); per-stay Georgia days are NULLed
  when negative, longer than the coverage window, or (ended stays) longer than
  the stay's own length plus a 1e-6-day float tolerance
  (`_null_impossible_georgia_days`). All are applied on the stay rows BEFORE
  aggregation because the published values are averages of them - an
  aggregate cannot be un-masked afterwards. None fires in this release.
- **Dedup tie-break**: `deduplicate_by_levels(..., sort_col="num_stays")` is
  a formality - both grids are complete cross products built by
  `complete_grid`, so no natural key can repeat; the guard
  `assert_no_natural_key_collisions` runs first regardless.
- **Disclosure control** treats the three averages as dependents of their N
  (`derived={"avg_stay_length_days": (None, "num_stays_ended"),
  "avg_days_in_georgia": (None, "num_stays_ended"),
  "avg_facilities_per_stay": (None, "num_stays")}`) - the helper's rule 1
  hides both counts below 5 and rule 5 blanks the averages with them, and
  `null_thin_averages` withholds any average over fewer than five stays at
  every grain. The complement variant (`("num_stays_ended", "num_stays")`,
  which would also withhold the ended count when `num_stays - num_stays_ended`
  is 1-4) was measured and rejected under the 1.x longest-facility rule: it
  blanked num_stays_ended and the length average for Stewart 2023, Charlton
  2022-2023 and Fulton 2025 (13,001 ended stays, 20.7% of the county total) to
  hide four still-open remainders of one or two people - counts of a category
  at a 1,000+-bed facility, not identities, and already published in the state
  `release_reason = still_detained` series at month x citizenship grain.
  Under 2.0.0 membership the county-years with a still-open remainder of 1-4
  are Charlton 2022-2023, Stewart 2023, Fulton 2025 and Irwin 2025 (one to
  three people each, 17,543 ended stays, 24.3% of the county total); the same
  reasoning holds. Over-suppression is a failure too (domain doc).

Usage:
    uv run python -m src.etl.immigration.deportation_data.ice_detention_stays.transform
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, time, timedelta, timezone
from pathlib import Path

import polars as pl

from src.etl.immigration.deportation_data._shared import (
    ALL,
    ARRESTING_AGENCY_GROUP_MAP,
    ARRESTING_AGENCY_GROUP_UNKNOWN,
    ARRESTING_AGENCY_GROUP_VALUES,
    CITIZENSHIP_VALUES,
    DEMOGRAPHIC_VALUES,
    EASTERN,
    GENDER_MAP,
    ICE_COVERAGE,
    MONTHS,
    RELEASE_REASON_MAP,
    RELEASE_REASON_STILL_DETAINED,
    RELEASE_REASON_VALUES,
    add_calendar_keys,
    citizenship_key_expr,
    complete_grid,
    county_time_frame,
    cube_aggregate,
    effective_map,
    facility_time_zone,
    fill_grid,
    filter_to_coverage,
    georgia_county_fips,
    local_to_eastern_date,
    null_state_georgia_facility,
    null_thin_averages,
    place_null_state_georgia_facilities,
    state_time_frame,
    suppress_county_cells,
)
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

TOPIC = "ice_detention_stays"
BRONZE_DIR = Path("data/bronze/immigration/deportation_data/ice_detention_stays")
GOLD_DIR = Path("data/gold/immigration/ice_detention_stays")
# The sibling stint-level release of the same DDP extract. It decides which
# stays are Georgia's (any Georgia stint) and each stay's Georgia county (most
# Georgia days), and carries the bronze doc's stay_ID cardinality cross-check.
# Required: without it the topic has no membership rule.
STINTS_BRONZE_DIR = Path(
    "data/bronze/immigration/deportation_data/ice_detention_stints"
)

# `ice_detention_stays_2026-08-06.parquet` - the date is the release's coverage
# end (DDP overwrites its files in place, so the bronze name carries it). The
# stints file must carry the SAME release date (one extract, two shapes).
BRONZE_FILE_RE = re.compile(
    r"^ice_detention_stays_(?P<release>\d{4}-\d{2}-\d{2})\.parquet$"
)
STINTS_FILE_RE = re.compile(
    r"^ice_detention_stints_(?P<release>\d{4}-\d{2}-\d{2})\.parquet$"
)

# Stays source columns the transform reads; the projection is pushed into the
# parquet scan so the other 58 columns (PII, bonds, facility names,
# case-lifecycle fields) are never materialised.
SRC_STAY_ID = "stay_ID"
SRC_BOOK_IN = "stay_book_in_date_time"
SRC_BOOK_OUT = "stay_book_out_date_time"
SRC_LENGTH = "stay_length_days"
SRC_N_STINTS = "n_stints"
SRC_RELEASE_REASON = "stay_release_reason"
SRC_AGENCY_GROUP = "apprehension_final_program_group"
SRC_CITIZENSHIP = "citizenship_country"
SRC_GENDER = "gender"
# The stays file's own first / longest / last facility states: read only for
# the reconciliation figures quoted in `limitations` (the published geography
# comes from the stints), never published.
SRC_STATE_FIRST = "state_first"
SRC_STATE_LONGEST = "state_longest"
SRC_STATE_LAST = "state_last"
# The first facility's location sets the time zone its book-in was recorded in
# (ICE times are the facility's local wall-clock time; `_shared`, "Time zones").
SRC_COUNTY_FIRST = "county_first"
SRC_FACILITY_CODE_FIRST = "detention_facility_code_first"
SOURCE_COLUMNS = [
    SRC_STAY_ID,
    SRC_BOOK_IN,
    SRC_BOOK_OUT,
    SRC_LENGTH,
    SRC_N_STINTS,
    SRC_RELEASE_REASON,
    SRC_AGENCY_GROUP,
    SRC_CITIZENSHIP,
    SRC_GENDER,
    SRC_STATE_FIRST,
    SRC_COUNTY_FIRST,
    SRC_FACILITY_CODE_FIRST,
    SRC_STATE_LONGEST,
    SRC_STATE_LAST,
]

# Stints source columns (Georgia rows only are materialised). `stint_ID` and
# `unique_identifier` are never read; `stay_ID` is the join key and is dropped
# before aggregation.
STINT_STAY_ID = "stay_ID"
STINT_STATE = "state"
STINT_COUNTY = "county"
STINT_FACILITY_CODE = "detention_facility_code"
STINT_FACILITY = "detention_facility"
STINT_BOOK_IN = "book_in_date_time"
STINT_BOOK_OUT = "book_out_date_time"
STINT_LENGTH = "stint_length_days"
STINT_DROP_FLAG = "duplicate_drop_row"
STINT_COLUMNS = [
    STINT_STAY_ID,
    STINT_COUNTY,
    STINT_FACILITY_CODE,
    STINT_FACILITY,
    STINT_BOOK_IN,
    STINT_BOOK_OUT,
    STINT_LENGTH,
    STINT_DROP_FLAG,
]
STINT_DEDUP_REASON = (
    "duplicate_drop_row = true (DDP's recommended duplicate-stint drop, as in "
    "ice_detention_stints)"
)

GEORGIA = "GA"
STATE_ONLY = "state_only"

# Run figures quoted in `limitations`: the reconciliation counts from the two
# scans, the pre-window drop, the membership and county-resolution tallies.
RUN_STATS: dict[str, float | int | str] = {}

# Longest possible stay inside the coverage window - the §4b upper bound for
# `stay_length_days` (and Georgia days) once pre-window book-ins are gone.
COVERAGE_DAYS = (ICE_COVERAGE[1] - ICE_COVERAGE[0]).days

# An open stint (no book-out at extraction) is counted to the END of the
# release's coverage end date. The latest book-in in the release is 00:48 UTC
# on that date, so the start of the day would give negative days. Only the
# county choice of still-open stays uses this; `avg_days_in_georgia` averages
# ended stays, whose Georgia stints have all ended.
OPEN_STINT_END = datetime.combine(
    ICE_COVERAGE[1] + timedelta(days=1), time(0, 0), tzinfo=timezone.utc
)
DAY_MICROSECONDS = 86_400_000_000

# Float tolerance (days) for "Georgia days never exceed the stay's length":
# Georgia days are stint-timestamp arithmetic, `stay_length_days` is DDP's own
# float, and the two differ by at most ~1e-13 days on identical intervals
# (hundreds of stays sit that hair above, depending on the arithmetic). 1e-6
# days is ~0.09 seconds.
GA_DAYS_TOLERANCE = 1e-6

# =============================================================================
# 2. Gold schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "month",
    "county_fips",
    "demographic",
    "arresting_agency_group",
    "release_reason",
    "citizenship_country",
    "num_stays",
    "num_stays_ended",
    "avg_stay_length_days",
    "avg_days_in_georgia",
    "avg_facilities_per_stay",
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
    "num_stays": pl.Int64,
    "num_stays_ended": pl.Int64,
    "avg_stay_length_days": pl.Float64,
    "avg_days_in_georgia": pl.Float64,
    "avg_facilities_per_stay": pl.Float64,
    "detail_level": pl.Utf8,
}

COUNT_COLUMNS = ["num_stays", "num_stays_ended"]
AVERAGE_COLUMNS = [
    "avg_stay_length_days",
    "avg_days_in_georgia",
    "avg_facilities_per_stay",
]
METRIC_COLUMNS = COUNT_COLUMNS + AVERAGE_COLUMNS
CATEGORICALS = [
    "demographic",
    "arresting_agency_group",
    "release_reason",
    "citizenship_country",
]
STATE_CUBE_COLUMNS = ["month"] + CATEGORICALS
NATURAL_KEYS = ["year", "month", "county_fips"] + CATEGORICALS
GRID_KEYS = ["year", "month"] + CATEGORICALS
STATE_GRID_VALUES: dict[str, list[str]] = {
    "demographic": DEMOGRAPHIC_VALUES,
    "arresting_agency_group": [ALL] + ARRESTING_AGENCY_GROUP_VALUES,
    "release_reason": [ALL] + RELEASE_REASON_VALUES,
    "citizenship_country": [ALL] + CITIZENSHIP_VALUES,
}

# Sums and non-null counts carried through the cube; the three averages are
# divided out AFTER the grid fill so an empty cell averages to NULL, not 0.
# `_ga_days_ended` is non-NULL only on the stays `_days` averages over (ended,
# valid length), so the two duration averages share their N.
SUM_COLUMNS = [
    "_sum_days",
    "_n_days",
    "_sum_ga_days",
    "_n_ga_days",
    "_sum_stints",
    "_n_stints",
]
CUBE_AGGS = [
    pl.len().cast(pl.Int64).alias("num_stays"),
    pl.col("_ended").sum().cast(pl.Int64).alias("num_stays_ended"),
    pl.col("_days").sum().cast(pl.Float64).alias("_sum_days"),
    pl.col("_days").count().cast(pl.Int64).alias("_n_days"),
    pl.col("_ga_days_ended").sum().cast(pl.Float64).alias("_sum_ga_days"),
    pl.col("_ga_days_ended").count().cast(pl.Int64).alias("_n_ga_days"),
    pl.col("_stints").sum().cast(pl.Int64).alias("_sum_stints"),
    pl.col("_stints").count().cast(pl.Int64).alias("_n_stints"),
]

MONTH_TOKENS = [ALL] + MONTHS


# =============================================================================
# 3. Contract prose and quality checks
# =============================================================================


def _partition_sums_to_total_sql(part_col: str, metric: str) -> str:
    """State-grain pivot: the `all` value of ``part_col`` equals the sum of its parts.

    One scan with conditional aggregation (never a self-join, §15b). The
    other grain columns form the GROUP BY; `county_fips IS NULL` scopes the
    check to state rows, whose counts are complete (zero-filled).
    """
    others = [c for c in GRID_KEYS if c != part_col]
    group = ", ".join(others)
    return (
        "SELECT COUNT(*) FROM ("
        f"SELECT {group}, "
        f"MAX(CASE WHEN {part_col} = 'all' THEN {metric} END) AS total, "
        f"SUM(CASE WHEN {part_col} <> 'all' THEN {metric} END) AS parts "
        "FROM {object} WHERE county_fips IS NULL "
        f"GROUP BY {group}"
        ") WHERE total IS NOT NULL AND parts IS NOT NULL AND total <> parts"
    )


def _partition_checks(part_col: str, why: str) -> list[dict]:
    """Exact partition-sum checks for ``part_col`` on both count columns."""
    return [
        {
            "name": f"state_{part_col}_parts_sum_to_{metric}_total",
            "description": (
                f"At state grain {part_col} = 'all' equals the sum of its parts "
                f"for {metric} ({why})."
            ),
            "dimension": "consistency",
            "query": _partition_sums_to_total_sql(part_col, metric),
            "mustBe": 0,
        }
        for metric in COUNT_COLUMNS
    ]


def _grid_completeness_check() -> dict:
    """The state grid is exactly the coverage time frame x every categorical.

    Partition sums cannot see a missing *zero* cell or an out-of-window month
    (both leave every sum unchanged), so this check enumerates the expected
    (year, month) slots from the coverage window and requires each to hold
    exactly one row per categorical combination - and no other slot to exist.
    """
    frame = state_time_frame(ICE_COVERAGE).sort(["year", "month"])
    slots = ", ".join(f"({y}, '{m}')" for y, m in frame.iter_rows())
    expected = 1
    for values in STATE_GRID_VALUES.values():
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
            f"({ICE_COVERAGE[0].isoformat()} to {ICE_COVERAGE[1].isoformat()}, "
            f"plus one 'all' slot per year; {frame.height} slots) holds exactly "
            f"{expected} rows - one per categorical combination - and no slot "
            "outside the window exists. A missing zero cell or a stray month "
            "would otherwise pass every partition-sum check."
        ),
        "dimension": "completeness",
        "query": query,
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
            "num_stays IS NULL OR num_stays_ended IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_gender_parts_within_total",
        "description": (
            "At state grain, male + female <= all per (year, month, "
            "arresting_agency_group, release_reason, citizenship_country): ICE's "
            "`Unknown` gender counts toward `all` only. Conditional-aggregation "
            "pivot, not a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "SELECT year, month, arresting_agency_group, release_reason, "
            "citizenship_country, "
            "MAX(CASE WHEN demographic = 'all' THEN num_stays END) AS total, "
            "MAX(CASE WHEN demographic = 'male' THEN num_stays END) AS male, "
            "MAX(CASE WHEN demographic = 'female' THEN num_stays END) AS female "
            "FROM {object} WHERE county_fips IS NULL "
            "GROUP BY year, month, arresting_agency_group, release_reason, "
            "citizenship_country"
            ") WHERE total IS NOT NULL AND male IS NOT NULL AND female IS NOT NULL "
            "AND male + female > total"
        ),
        "mustBe": 0,
    },
    *_partition_checks(
        "month", "the month = 'all' row is the calendar-year total of the monthly rows"
    ),
    *_partition_checks(
        "arresting_agency_group",
        "NULL program groups are published as 'unknown', so the partition is "
        "exhaustive",
    ),
    *_partition_checks(
        "release_reason",
        "a NULL book-out is published as 'still_detained', so the partition is "
        "exhaustive",
    ),
    *_partition_checks(
        "citizenship_country",
        "every raw label maps to a country, 'other' or 'unknown'",
    ),
    # --- County-grid structural facts the disclosure design depends on (the
    # generic disclosure check only catches counts in [1, 5) and cannot see a
    # missing row, a published zero, or a county rollup above the state total).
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
            "num_stays = 0 OR num_stays_ended = 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rollup_within_state_total",
        "description": (
            "Published county stays never sum to more than the state annual total: "
            "each stay is placed in ONE Georgia county (the one where it spent the "
            "most days), and stays whose most-time Georgia location has no county "
            "(the Savannah hold room) or whose county cell is withheld make the "
            "rollup strictly smaller."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, "
            "SUM(CASE WHEN county_fips IS NOT NULL THEN num_stays END) AS county_sum, "
            "MAX(CASE WHEN county_fips IS NULL AND month = 'all' AND "
            "demographic = 'all' AND arresting_agency_group = 'all' AND "
            "release_reason = 'all' AND citizenship_country = 'all' "
            "THEN num_stays END) AS state_total "
            "FROM {object} GROUP BY year) "
            "WHERE county_sum IS NOT NULL AND state_total IS NOT NULL "
            "AND county_sum > state_total"
        ),
        "mustBe": 0,
    },
    # --- Same-row invariants of the stay metrics.
    {
        "name": "ended_within_stays",
        "description": (
            "num_stays_ended is the subset of num_stays with a book-out, so it never "
            "exceeds num_stays (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_stays_ended IS NOT NULL "
            "AND num_stays IS NOT NULL AND num_stays_ended > num_stays"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_stay_non_negative",
        "description": (
            "avg_stay_length_days (no unit - days) is never negative; negative "
            "source lengths are NULLed under §4b before aggregation."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_stay_length_days IS NOT NULL "
            "AND avg_stay_length_days < 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_stay_within_coverage_window",
        "description": (
            f"No stay inside the window can exceed its length ({COVERAGE_DAYS} "
            "days), so neither can an average of them; the §4b guard NULLs longer "
            "source values before aggregation."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_stay_length_days IS NOT NULL "
            f"AND avg_stay_length_days > {COVERAGE_DAYS}"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_days_in_georgia_non_negative",
        "description": (
            "avg_days_in_georgia (no unit - days) is never negative; per-stay "
            "Georgia days below 0 are NULLed under §4b before aggregation. The "
            "bound is >= 0, not > 0: a stay whose only Georgia stints are "
            "zero-length book-ins has 0 Georgia days."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_days_in_georgia IS NOT NULL "
            "AND avg_days_in_georgia < 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_days_in_georgia_within_avg_stay_length",
        "description": (
            "avg_days_in_georgia never exceeds avg_stay_length_days in the same "
            "row: both average the same ended stays, and a stay's Georgia time "
            "(overlapping Georgia stints counted once) lies inside the stay. "
            f"Tolerance {GA_DAYS_TOLERANCE:g} days for float arithmetic "
            "(stint timestamps vs DDP's stay_length_days differ by at most "
            "~1e-13 days on identical intervals); §4b NULLs any per-stay value "
            "above the stay's own length before aggregation."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_days_in_georgia IS NOT NULL "
            "AND avg_stay_length_days IS NOT NULL "
            f"AND avg_days_in_georgia > avg_stay_length_days + {GA_DAYS_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_facilities_at_least_one",
        "description": (
            "Every stay passes through at least one facility, so "
            "avg_facilities_per_stay is >= 1 wherever published (n_stints below 1 "
            "is NULLed under §4b before aggregation)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_facilities_per_stay IS NOT NULL "
            "AND avg_facilities_per_stay < 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_stay_null_iff_ended_below_5",
        "description": (
            "Co-null rule on state rows (where counts are complete): "
            "avg_stay_length_days is NULL exactly when num_stays_ended is below "
            "5 - no ended stay to average, or an average over one to four "
            "people (their own durations), which is withheld at every grain."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND ("
            "(avg_stay_length_days IS NULL AND num_stays_ended >= 5) OR "
            "(avg_stay_length_days IS NOT NULL AND num_stays_ended < 5))"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_days_in_georgia_null_iff_ended_below_5",
        "description": (
            "Co-null rule on state rows (where counts are complete): "
            "avg_days_in_georgia is NULL exactly when num_stays_ended is below "
            "5 - the same N and the same every-grain threshold as "
            "avg_stay_length_days."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND ("
            "(avg_days_in_georgia IS NULL AND num_stays_ended >= 5) OR "
            "(avg_days_in_georgia IS NOT NULL AND num_stays_ended < 5))"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_days_in_georgia_co_null_with_avg_stay_length",
        "description": (
            "Co-null rule at every grain: avg_days_in_georgia and "
            "avg_stay_length_days are NULL together - they average the same "
            "ended stays, share the N >= 5 rule, and are withheld together on "
            "county rows when num_stays_ended is."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            "(avg_days_in_georgia IS NULL) <> (avg_stay_length_days IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_facilities_null_iff_stays_below_5",
        "description": (
            "Co-null rule on state rows: avg_facilities_per_stay is NULL exactly "
            "when num_stays is below 5 (same every-grain threshold)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND ("
            "(avg_facilities_per_stay IS NULL AND num_stays >= 5) OR "
            "(avg_facilities_per_stay IS NOT NULL AND num_stays < 5))"
        ),
        "mustBe": 0,
    },
    {
        "name": "still_detained_has_no_ended",
        "description": (
            "release_reason = 'still_detained' is defined as 'no book-out', so those "
            "rows carry num_stays_ended = 0 and neither duration average "
            "(NULL-guarded for county rows, which are pinned to 'all')."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE release_reason = 'still_detained' "
            "AND ((num_stays_ended IS NOT NULL AND num_stays_ended <> 0) "
            "OR avg_stay_length_days IS NOT NULL OR avg_days_in_georgia IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "closed_release_parts_fully_ended",
        "description": (
            "At state grain every release_reason part other than 'all' and "
            "'still_detained' is a book-out, so its stays have all ended "
            "(num_stays_ended = num_stays). Together with "
            "still_detained_has_no_ended and the release_reason partition "
            "checks, this makes num_stays - num_stays_ended equal the "
            "still_detained count - the open count the contract describes."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
            "release_reason NOT IN ('all', 'still_detained') AND "
            "num_stays_ended <> num_stays"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_averages_null_when_counts_withheld",
        "description": (
            "Dependents rule: on county rows an average is NULL whenever the count "
            "it is taken over is withheld (avg_stay_length_days and "
            "avg_days_in_georgia <- num_stays_ended, avg_facilities_per_stay <- "
            "num_stays)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND ("
            "(avg_stay_length_days IS NOT NULL AND num_stays_ended IS NULL) OR "
            "(avg_days_in_georgia IS NOT NULL AND num_stays_ended IS NULL) OR "
            "(avg_facilities_per_stay IS NOT NULL AND num_stays IS NULL))"
        ),
        "mustBe": 0,
    },
]


# Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level.
COUNTY_NULL_MEANING = (
    "withheld: fewer than 5, including zero - county rows only; state rows are complete"
)

_START, _END = ICE_COVERAGE

CONTRACT_COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "Calendar year the STAY began (stay_book_in_date_time, as an "
            "Eastern-time date) - NOT the federal fiscal year ICE reports by. "
            "For a stay transferred into Georgia this is when it began "
            "elsewhere, not when it reached "
            f"Georgia. {_START.year} covers October-December only; {_END.year} "
            f"runs through {_END.isoformat()}."
        ),
    },
    {
        "name": "month",
        "type": "string",
        "nullable": False,
        "validValues": MONTH_TOKENS,
        "example": "all",
        "short_description": "Calendar month the stay began, or 'all' for the year.",
        "description": (
            "Calendar month the stay began (possibly outside Georgia), "
            "'01'-'12', or 'all' for the calendar-year total. County rows carry "
            "'all' only (monthly counts are published at state grain)."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13259",
        "description": (
            "5-digit FIPS of the Georgia county where the stay spent the MOST "
            "TIME in ICE detention: the stay's Georgia stints (facility "
            "book-ins) are summed by the facility's county and the largest "
            "wins; ties go to the county of the most recent Georgia book-in, "
            "then the lower FIPS. Each stay is placed in ONE county only, so "
            "county rows never double-count a stay that moved between Georgia "
            "facilities. It is the DETENTION FACILITY'S county, never the "
            "person's residence. Georgia's ICE facilities sit in Stewart "
            "(Stewart Detention Center), Charlton (the Folkston processing "
            "centers), Irwin, Fulton (the Atlanta hold room and the federal "
            "penitentiary), Clayton (Robert A. Deyton), plus county jails that "
            "hold ICE detainees for short periods (Floyd, and Cobb, whose small "
            "counts are withheld). Short book-ins at other Georgia jails (Hall, "
            "Chatham and a few more) never hold a stay's most time in Georgia, "
            "so those counties carry no stays. NULL on state rows; stays whose "
            "most-time Georgia location has no county in the source (the "
            "Savannah hold room) appear in state rows only."
        ),
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": DEMOGRAPHIC_VALUES,
        "example": "all",
        "description": (
            "ICE's own gender determination (agency-assigned, not "
            "self-reported): 'male', 'female', or 'all'. ICE's 'Unknown' counts "
            "toward 'all' only, so male + female is at most 'all'. County rows "
            "carry 'all' only."
        ),
    },
    {
        "name": "arresting_agency_group",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + ARRESTING_AGENCY_GROUP_VALUES,
        "example": "ice",
        "short_description": "Which agency's program produced the arrest: ICE or CBP.",
        "description": (
            "The Deportation Data Project's program-group flag "
            "(apprehension_final_program_group) for the arrest that led to the "
            "stay: 'ice' (an ICE program) or 'cbp' (a Border Patrol / port of "
            "entry program - typically a border arrest whose stay later passed "
            "through Georgia); a NULL flag in the source is published as "
            "'unknown' so the three parts sum exactly to 'all'. County rows "
            "carry 'all' only."
        ),
    },
    {
        "name": "release_reason",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + RELEASE_REASON_VALUES,
        "example": "removed",
        "short_description": "How the whole stay ended, or 'still_detained'.",
        "description": (
            "How the WHOLE stay ended (stay_release_reason) - possibly after "
            "the person was moved out of Georgia (a stay transferred to "
            "Louisiana and removed from there is 'removed'). Collapsed to the "
            "sub_topic's shared vocabulary: 'removed', 'transferred' (ICE's "
            "stay-closing code 'Transferred' - rare at stay level, and in "
            "Georgia four in five such stays are followed by another ICE stay "
            "for the same person, about half of them beginning within a week, "
            "so it marks a re-booking gap, not a hand-off out of ICE custody), "
            "'released_on_bond', "
            "'released_on_order' (recognizance or supervision), 'paroled', "
            "'other' (a mixed bucket: transfer to the U.S. Marshals or another "
            "agency - the actual hand-off out of ICE custody - voluntary "
            "departure/return, relief granted, proceedings terminated, court "
            "ordered, administrative re-processing, death, escape); "
            "'still_detained' = no book-out at extraction (a real category, "
            "not missingness - the person may be held outside Georgia by "
            "then); 'all' = total. County rows carry 'all' only."
        ),
    },
    {
        "name": "citizenship_country",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + CITIZENSHIP_VALUES,
        "example": "mexico",
        "short_description": "Citizenship country (22 named, else 'other').",
        "description": (
            "Citizenship country as recorded by ICE, mapped to the sub_topic's "
            "shared vocabulary: the 22 countries most frequent among Georgia "
            "records across the ICE and EOIR sources, 'other' for every other "
            "country, 'unknown' for stateless / unknown labels; 'all' = total. "
            "Published at state grain only - county rows carry 'all'."
        ),
    },
    {
        "name": "num_stays",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 2415,
        "short_description": (
            "Stays in ICE detention with any time at a Georgia facility."
        ),
        "description": (
            "Number of stays - uninterrupted periods in ICE detention, possibly "
            "across several facilities - that began in the cell's month/year "
            "and included at least one stint (book-in) at a GEORGIA facility, "
            "however short and wherever the rest of the stay was spent. County "
            "rows count each such stay once, in the Georgia county where it "
            "spent the most time. A stay is not a person: someone detained "
            "twice is two stays. Includes stays still open at extraction. State "
            "rows are complete (a 0 is a real zero); county counts below 5, "
            "zero included, are withheld as NULL."
        ),
    },
    {
        "name": "num_stays_ended",
        "type": "int64",
        "unit": "count",
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 2298,
        "short_description": (
            f"Stays in the cell that had ended by {_END.strftime('%-d %B %Y')}."
        ),
        "description": (
            "Stays in the cell with a book-out date by the coverage end "
            f"({_END.isoformat()}) - the N that avg_stay_length_days and "
            "avg_days_in_georgia average over; num_stays - num_stays_ended is "
            "the number still detained at extraction (in Georgia or elsewhere). "
            "Recent months have many open stays, so this lags num_stays there. "
            "County counts below 5, zero included, are withheld as NULL."
        ),
    },
    {
        "name": "avg_stay_length_days",
        "type": "float64",
        "null_meaning": (
            "state rows: fewer than 5 stays in the cell have ended "
            "(num_stays_ended < 5; an average over one to four people is "
            "withheld); county rows: withheld because num_stays_ended was "
            "withheld"
        ),
        "example": 61.4,
        "short_description": (
            "Average days in ICE detention for the whole stay, ended stays only."
        ),
        "description": (
            "Mean stay_length_days (book-in to book-out of the WHOLE stay, "
            "fractional days - including any time held outside Georgia before "
            "or after its Georgia stints) over the stays in the cell that had "
            f"ENDED by {_END.isoformat()}, i.e. sum of lengths / "
            "num_stays_ended. Open stays are excluded, so the most recent "
            "months are biased SHORT: the long stays that are still open are "
            "missing from their book-in month, and a rising or falling series "
            "near the end of the window can be a censoring artifact. No unit "
            "(days). §4b: a length below 0 or above the coverage window "
            f"({COVERAGE_DAYS} days) is NULLed before averaging; none occur in "
            "the window."
        ),
    },
    {
        "name": "avg_days_in_georgia",
        "type": "float64",
        "null_meaning": (
            "state rows: fewer than 5 stays in the cell have ended "
            "(num_stays_ended < 5; an average over one to four people is "
            "withheld); county rows: withheld because num_stays_ended was "
            "withheld"
        ),
        "example": 48.2,
        "short_description": (
            "Average days the stay spent at Georgia facilities, ended stays only."
        ),
        "description": (
            "Mean number of days the stay spent at GEORGIA detention facilities "
            "- the sum of its Georgia stints (book-out minus book-in), with "
            "overlapping Georgia stints of one stay counted once - over the "
            "same ended stays avg_stay_length_days averages (N = "
            "num_stays_ended). It therefore never exceeds avg_stay_length_days; "
            "the difference is, roughly, the average time held outside Georgia "
            "(before being moved in, or after being moved out). Censored "
            "exactly like avg_stay_length_days: open stays are excluded, so "
            "recent months are biased short. No unit (days). §4b: a per-stay "
            "value below 0, above the coverage window "
            f"({COVERAGE_DAYS} days) or above the stay's own length is NULLed "
            "before averaging; none occur."
        ),
    },
    {
        "name": "avg_facilities_per_stay",
        "type": "float64",
        "null_meaning": (
            "state rows: fewer than 5 stays in the cell (num_stays < 5); county "
            "rows: withheld because num_stays was withheld"
        ),
        "example": 3.1,
        "short_description": "Average number of facilities a stay passed through.",
        "description": (
            "Mean n_stints - the number of facility stints making up the WHOLE "
            "stay, Georgia and out-of-state facilities alike - over ALL stays "
            "in the cell (open ones included): a measure of transfer "
            "intensity, 1.0 meaning nobody was moved. No unit. §4b: an "
            "n_stints below 1 is NULLed before averaging; none occur."
        ),
    },
]


def _limitations(stats: dict) -> str:
    start, end = ICE_COVERAGE
    return (
        "Calendar years, not federal fiscal years: `year` and `month` come from "
        "`stay_book_in_date_time` (the date the STAY began - for a stay "
        "transferred into Georgia, the date it began at a facility elsewhere), "
        "taken in Eastern time: ICE records each facility's local wall-clock "
        "time (DDP labels it UTC), so a stay that began at a facility in another "
        "time zone is converted to its Eastern date "
        f"({RUN_STATS.get('tz_date_moved', 0):,} stays moved to the next day, "
        f"{RUN_STATS.get('tz_month_moved', 0):,} of them into another month), "
        "so figures here "
        "will NOT match ICE's own or DDP's published FY totals (federal FY runs "
        "October 1 - September 30). Coverage is the release window "
        f"{start.isoformat()} through {end.isoformat()}: calendar {start.year} "
        f"is October-December only and {end.year} stops on "
        f"{end.strftime('%-d %B')}, so both end years are partial and a "
        "year-over-year chart dips at both ends. Stays that began BEFORE the "
        f"window ({stats['pre_window']:,} with a Georgia stint, reaching back to "
        "2004) are the left-censored residue of detentions still open when the "
        "FOIA window opened, not a series, and are dropped. "
        "WHICH STAYS COUNT: a stay is one uninterrupted period in ICE detention, "
        "possibly across several facilities (transfers do not end a stay), and "
        "this topic counts every stay with AT LEAST ONE stint (facility book-in) "
        "at a Georgia facility, however short, taken from the stint-level "
        "release of the same extract (DDP's duplicate-flagged stints dropped). "
        f"Of the stays that began in the window, {stats['any_ga']:,} touched "
        "Georgia; the stays file's own single-facility readings give "
        f"{stats['first_ga']:,} by first facility, {stats['longest_ga']:,} by the "
        f"facility where the person spent the longest and {stats['last_ga']:,} by "
        "last facility, so a 'detentions in Georgia' figure depends on the "
        "reading. Version 1.x of this dataset used the longest-facility reading; "
        f"the {stats['added']:,} stays added in 2.0.0 passed through Georgia but "
        "spent longer at a facility in another state (for "
        f"{stats['added_top_share']:.0%} of them one in "
        f"{stats['added_top_states']}). Among those that had ended, the median "
        f"stay spent {stats['added_median_ga_days']:.1f} days in Georgia (a "
        f"median {stats['added_median_ga_share']:.0%} of the stay), and "
        f"{stats['added_ended_in_ga_share']:.0%} ended at a Georgia facility. "
        "Georgia is both an "
        "entry point and a way station: "
        f"{stats['first_ga_ended_elsewhere_share']:.0%} of the window's stays "
        "whose first facility was in Georgia ended in another state, chiefly "
        "Louisiana and Texas, while people first booked in Fulton are largely "
        "moved on to Stewart and Folkston. "
        f"{stats['ga_stints_no_stay_id']:,} Georgia stints in the stint file "
        "carry no stay_ID and cannot be linked to a stay; a stay whose only "
        "Georgia time was one of them is missed. "
        "WHOLE-STAY MEASURES: `avg_stay_length_days`, `avg_facilities_per_stay`, "
        "`release_reason`, `arresting_agency_group`, `citizenship_country`, "
        "`demographic` and the `year`/`month` keys describe the WHOLE stay, "
        "including time held outside Georgia before it arrived or after it was "
        "moved on; a stay moved to Louisiana and removed from there is "
        "`removed` here. Only `avg_days_in_georgia` is Georgia-specific: the "
        "mean days the same ended stays spent at Georgia facilities "
        f"({stats['mean_ga_days']:.1f} of {stats['mean_stay_days']:.1f} days on "
        "average across all ended stays in the window). "
        "COUNTY: each stay is placed in ONE Georgia county - the one where it "
        "spent the most days, summing its Georgia stints by the facility's "
        "county (an open stint runs to the end of "
        f"{end.isoformat()}); ties go to the county of the most recent Georgia "
        "book-in, then the lower FIPS. "
        f"{stats['multi_location']:,} stays touched more than one Georgia "
        "location (most often the Atlanta hold room and Stewart, or Folkston "
        "and Stewart); "
        "they count only in their most-time county, so a county row is NOT "
        "every stay that passed through that county's facilities (use "
        "ice_detention_stints for book-ins by facility county), and county rows "
        "can never sum above the state total. Overlapping Georgia stints of one "
        f"stay ({stats['overlap_stays']:,} stays in this release, not flagged "
        "as duplicates by DDP) are counted once. Geography is the DETENTION "
        "FACILITY'S county, never the person's residence: Stewart, Charlton, "
        "Irwin, Fulton and Clayton hold ICE facilities (Floyd and Cobb county "
        "jails also hold ICE detainees for short periods), and nothing here "
        f"says where the detained person lived. {stats['resolved_share']:.2%} "
        f"of Georgia stays resolved to a county ({stats['state_only']:,} "
        "state-only, whose most-time Georgia location has no county in the "
        "source), so county rows sum to slightly less than the state total. "
        "Disclosure control (the platform's own rule; the source has none): "
        "county rows are annual totals with every categorical pinned to `all` "
        "(`month` and `citizenship_country` are published at state grain only), "
        f"on a complete 159-county x {end.year - start.year + 1}-year grid; any "
        "county count below 5 - ZERO INCLUDED - is withheld as NULL, with "
        "complementary suppression so a withheld cell cannot be recovered by "
        "subtraction, and every average is withheld wherever its N is below 5 "
        "(at every grain) or withheld. A county NULL therefore means 'fewer "
        "than five, possibly none', never a real zero; state rows are complete "
        "and a state 0 is a real zero. At county grain num_stays - "
        "num_stays_ended (the still-open count) is published by implication "
        "even when small; it is a count of a category at a large facility, not "
        "an identity, and the state series publishes it directly. "
        "CENSORING: `avg_stay_length_days` and `avg_days_in_georgia` average "
        f"ENDED stays only ({stats['open_share']:.1%} of Georgia stays in the "
        "window were still open at extraction, "
        f"{stats['open_share_last_year']:.0%} of those that began in "
        f"{stats['last_year']}), so the most recent months are biased short - "
        "the long stays still in progress are missing from their book-in month "
        "- and an apparent fall (or rise, as they close) in average length near "
        "the end of the window can be a censoring artifact rather than a change "
        "in practice. `num_stays - num_stays_ended` is the open count in each "
        "cell. "
        "`demographic` is ICE's own gender determination (`Male` / `Female`), "
        "not self-reported; ICE's `Unknown` counts toward `all` only, so male + "
        "female is at most `all`. `citizenship_country` names the 22 countries "
        "most frequent in Georgia records; everything else is `other`. "
        "`arresting_agency_group` is the Deportation Data Project's program-group "
        "flag for the arrest that led to the stay (ICE vs CBP), not an ICE "
        "field; a NULL flag is published as `unknown`. `release_reason` "
        "collapses ICE's release labels to six outcome groups plus "
        f"`still_detained` (no book-out by {end.isoformat()})."
    )


# =============================================================================
# 4. Bronze reading and stay preparation
# =============================================================================


def _single_release(directory: Path, pattern: re.Pattern[str]) -> tuple[Path, str]:
    """The one dated release parquet in ``directory``; raises on zero or several."""
    paths = sorted(p for p in directory.glob("*.parquet") if pattern.match(p.name))
    if len(paths) != 1:
        raise RuntimeError(
            f"expected exactly one {pattern.pattern} parquet in {directory}, found "
            f"{[p.name for p in paths]}"
        )
    match = pattern.match(paths[0].name)
    assert match is not None
    return paths[0], match["release"]


def read_georgia_stints(
    path: Path, release: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Scan the national stints parquet once; return the linkable Georgia stints.

    Two plans share one scan via ``collect_all``: a national aggregate (row
    count and the distinct non-null `stay_ID` count for the bronze doc's
    cardinality cross-check) and the Georgia slice (`state == 'GA'`, the
    FACILITY's state) with the column projection pushed into the reader - the
    313 MB, 3.2M-row file is never materialised whole.

    Drops, each logged and recorded as a manifest note (these are input
    rows of the membership rule, not gold rows): DDP's `duplicate_drop_row`
    stints (a NULL flag is kept, as in the stints topic) and stints with a NULL
    `stay_ID`, which cannot be linked to any stay.
    """
    lf = pl.scan_parquet(path)
    schema = lf.collect_schema()
    needed = STINT_COLUMNS + [STINT_STATE]
    missing = [c for c in needed if c not in schema.names()]
    if missing:
        raise ValueError(f"{path.name}: missing expected bronze column(s) {missing}")

    national_plan = lf.select(
        pl.len().alias("rows"),
        pl.col(STINT_STAY_ID).drop_nulls().n_unique().alias("distinct_stay_ids"),
    )
    # Georgia facilities whose state (and county) the source leaves NULL are
    # placed in Georgia first (`_shared.NULL_STATE_GEORGIA_FACILITIES`), so the
    # state filter cannot drop them - here or in ice_detention_stints.
    georgia_plan = (
        lf.with_columns(
            null_state_georgia_facility(STINT_STATE, STINT_FACILITY_CODE).alias(
                "_null_state_placed"
            )
        )
        .with_columns(
            place_null_state_georgia_facilities(
                STINT_STATE, STINT_COUNTY, STINT_FACILITY_CODE
            )
        )
        .filter(pl.col(STINT_STATE) == GEORGIA)
        .select(STINT_COLUMNS + ["_null_state_placed"])
    )
    national, georgia = pl.collect_all([national_plan, georgia_plan])
    n_null_state_placed = int(georgia["_null_state_placed"].sum())
    georgia = georgia.drop("_null_state_placed")
    RUN_STATS["ga_stints_null_state_placed"] = n_null_state_placed
    n_rows = int(national["rows"].item())
    RUN_STATS["stints_distinct_stay_ids"] = int(national["distinct_stay_ids"].item())

    flag = pl.col(STINT_DROP_FLAG).fill_null(False)
    n_flag_null = int(georgia[STINT_DROP_FLAG].null_count())
    if n_flag_null:
        logger.warning(
            f"{n_flag_null:,} Georgia stint(s) have a NULL {STINT_DROP_FLAG}; "
            "treated as not-a-duplicate (kept), as in ice_detention_stints"
        )
    n_dup = int(georgia.select(flag.sum()).item())
    kept = georgia.filter(~flag)
    no_id = int(kept[STINT_STAY_ID].null_count())
    kept = kept.filter(pl.col(STINT_STAY_ID).is_not_null())
    RUN_STATS["ga_stints_no_stay_id"] = no_id

    # stint_length_days is book_out - book_in on ended stints (the stints
    # topic relies on it); the Georgia days here are computed from the
    # timestamps, so log the agreement for the review.
    ended = kept.filter(pl.col(STINT_BOOK_OUT).is_not_null())
    drift = ended.select(
        (
            (pl.col(STINT_BOOK_OUT) - pl.col(STINT_BOOK_IN)).dt.total_microseconds()
            / DAY_MICROSECONDS
            - pl.col(STINT_LENGTH)
        )
        .abs()
        .max()
    ).item()
    logger.info(
        f"{path.name}: {n_rows:,} national stints; Georgia facilities "
        f"({STINT_STATE} == {GEORGIA!r}) hold {georgia.height:,}; dropped "
        f"{n_dup:,} {STINT_DEDUP_REASON} and {no_id:,} with a NULL {STINT_STAY_ID} "
        f"(unlinkable); {kept.height:,} Georgia stints across "
        f"{kept[STINT_STAY_ID].n_unique():,} stays. Max |book_out - book_in - "
        f"{STINT_LENGTH}| on ended stints: {drift} days"
    )
    manifest.record_file(
        path,
        int(release[:4]),
        f"ddp_release_{release}_stints_membership",
        n_rows,
        schema.names(),
    )
    manifest.add_note(
        "georgia_membership_stints",
        {
            "file": path.name,
            "rule": (
                "a stay counts for Georgia if ANY non-duplicate stint (state == "
                "'GA', linked by stay_ID) was at a Georgia facility"
            ),
            "national_stints": n_rows,
            "georgia_stints": georgia.height,
            "null_state_georgia_facility_stints_placed": n_null_state_placed,
            "dropped_duplicate_drop_row": n_dup,
            "dropped_null_stay_id": no_id,
            "georgia_stints_linkable": kept.height,
            "georgia_stays_all_years": int(kept[STINT_STAY_ID].n_unique()),
            "max_abs_length_minus_timestamps_days": drift,
        },
    )
    return kept.drop(STINT_DROP_FLAG, STINT_LENGTH)


def read_georgia_stays(
    path: Path,
    release: str,
    member_ids: pl.Series,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Scan the national stays parquet once; return the projected Georgia stays.

    Georgia = the stays whose `stay_ID` appears among the Georgia stints
    (``member_ids``). Two plans share one scan via ``collect_all``: a national
    aggregate (row count plus the in-window Georgia counts under the stays
    file's own first / longest / last facility readings and the transfer-out
    share, quoted in ``limitations``) and the Georgia slice, filtered and
    projected inside the reader.

    Raises if a Georgia stint's `stay_ID` is missing from the stays file - the
    two files are one extract, and a mismatch would silently drop stays.
    """
    lf = pl.scan_parquet(path)
    schema = lf.collect_schema()
    needed = SOURCE_COLUMNS
    missing = [c for c in needed if c not in schema.names()]
    if missing:
        raise ValueError(f"{path.name}: missing expected bronze column(s) {missing}")

    start, end = ICE_COVERAGE
    in_window = pl.col(SRC_BOOK_IN).dt.date().is_between(start, end, closed="both")
    first_ga = in_window & (pl.col(SRC_STATE_FIRST) == GEORGIA)
    national_plan = lf.select(
        pl.len().alias("rows"),
        first_ga.sum().alias("first_ga"),
        (in_window & (pl.col(SRC_STATE_LONGEST) == GEORGIA)).sum().alias("longest_ga"),
        (in_window & (pl.col(SRC_STATE_LAST) == GEORGIA)).sum().alias("last_ga"),
        # Ended in another state (a NULL last state counts as "not Georgia").
        (first_ga & (pl.col(SRC_STATE_LAST).fill_null("") != GEORGIA))
        .sum()
        .alias("first_ga_ended_elsewhere"),
    )
    georgia_plan = lf.filter(pl.col(SRC_STAY_ID).is_in(member_ids.implode())).select(
        SOURCE_COLUMNS
    )
    national, georgia = pl.collect_all([national_plan, georgia_plan])

    stats = {k: int(national[k].item()) for k in national.columns}
    RUN_STATS.update(stats)
    # Exact set check (a row-count difference could hide an absent ID behind a
    # duplicated one; duplicates themselves raise in prepare_stays).
    unmatched = int((~member_ids.is_in(georgia[SRC_STAY_ID].implode())).sum())
    if unmatched:
        raise ValueError(
            f"{unmatched:,} Georgia stint stay_ID(s) are absent from {path.name}: "
            "the stints and stays files are not the same extract"
        )
    logger.info(
        f"{path.name}: {stats['rows']:,} national stays; in the coverage window "
        f"Georgia holds {stats['first_ga']:,} by first facility, "
        f"{stats['longest_ga']:,} by longest, {stats['last_ga']:,} by last; "
        f"{stats['first_ga_ended_elsewhere']:,} of the first-Georgia stays ended "
        "in another state"
    )
    logger.info(
        f"Georgia membership (any Georgia stint): kept {georgia.height:,} of "
        f"{stats['rows']:,} stays (all years, before the coverage filter)"
    )
    # The whole-file row count goes on the manifest (the file spans every
    # year, so it is keyed by the release's coverage-end year and stamped with
    # the release date as its era); per-year bronze counts are Georgia rows.
    manifest.record_file(
        path, int(release[:4]), f"ddp_release_{release}", stats["rows"], schema.names()
    )
    return georgia


def cross_check_stints(national_rows: int) -> None:
    """Bronze doc consideration 8: distinct non-null stay_ID in stints == rows here.

    The distinct count comes from the stints scan. Logged, never fatal: a
    mismatch is a finding for the review, not a reason to block this topic's
    gold (the membership join raises separately on any unmatched Georgia ID).
    """
    distinct = int(RUN_STATS["stints_distinct_stay_ids"])
    verdict = "MATCH" if distinct == national_rows else "MISMATCH"
    log = logger.info if distinct == national_rows else logger.warning
    log(
        f"stay_ID cross-check: {distinct:,} distinct non-null stay_ID in stints vs "
        f"{national_rows:,} stay rows - {verdict}"
    )


def _record_by_year(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """``record_bronze`` once per calendar year of the event date (0 = unparsed)."""
    counts = (
        df.group_by(pl.col("_event_date").dt.year().fill_null(0).alias("_y"))
        .len()
        .sort("_y")
    )
    for year, n in counts.iter_rows():
        manifest.record_bronze(int(year), int(n))


def prepare_stays(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia rows -> in-window stays with gold keys.

    Asserts ``stay_ID`` uniqueness on the slice (the bronze doc's grain
    claim), records the per-year bronze counts BEFORE the coverage drop, then
    filters to the window and derives `year` / `month` from the book-in date.
    ``stay_ID`` is kept only as the join key to the Georgia stints
    (``attach_georgia_time`` drops it); it never reaches the cube.
    """
    ids = df[SRC_STAY_ID]
    if ids.null_count() or ids.n_unique() != df.height:
        raise ValueError(
            f"{SRC_STAY_ID} is not unique on the Georgia slice: {ids.n_unique():,} "
            f"distinct / {ids.null_count():,} null of {df.height:,} rows"
        )
    # The calendar cell is the book-in's EASTERN date. DDP stamps the column
    # UTC, but ICE records each facility's local wall-clock time (`_shared`,
    # "Time zones"), so the book-in is re-read in the FIRST facility's zone and
    # converted to America/New_York. Georgia-first stays are unchanged; a stay
    # that began in Arizona at 10:30 p.m. on 31 January starts 1 February here.
    df = df.with_columns(
        facility_time_zone(
            SRC_STATE_FIRST, SRC_COUNTY_FIRST, SRC_FACILITY_CODE_FIRST
        ).alias("_zone")
    ).with_columns(
        local_to_eastern_date(SRC_BOOK_IN, "_zone").alias("_event_date"),
        pl.col(SRC_BOOK_IN).dt.date().alias("_face_date"),
    )
    _record_by_year(df, manifest)
    before = df.height
    RUN_STATS["pre_window"] = int((df["_event_date"] < ICE_COVERAGE[0]).sum())
    df = filter_to_coverage(df, "_event_date", ICE_COVERAGE, manifest)
    logger.info(
        f"Coverage window {ICE_COVERAGE[0]} -> {ICE_COVERAGE[1]}: kept {df.height:,} "
        f"of {before:,} Georgia stays (any Georgia stint; "
        f"{before - df.height:,} dropped, "
        f"{RUN_STATS['pre_window']:,} of them booked in before the window)"
    )
    _record_time_zone_shift(df, manifest)
    return add_calendar_keys(
        df.drop("_zone", "_face_date", SRC_COUNTY_FIRST, SRC_FACILITY_CODE_FIRST),
        "_event_date",
    )


def _record_time_zone_shift(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Log + note how many in-window stays the Eastern conversion moved."""
    shifted = pl.col("_event_date") != pl.col("_face_date")
    month_moved = shifted & (
        pl.col("_event_date").dt.month() != pl.col("_face_date").dt.month()
    )
    tally = df.select(
        pl.col("_zone").null_count().alias("zone_unknown"),
        (pl.col("_zone") != EASTERN).sum().alias("recorded_outside_eastern"),
        shifted.sum().alias("date_moved"),
        month_moved.sum().alias("month_moved"),
    ).row(0, named=True)
    zones = df.group_by("_zone").len().sort("len", descending=True).rows()
    RUN_STATS.update({f"tz_{k}": int(v) for k, v in tally.items()})
    logger.info(
        f"Eastern calendar dates: {tally['recorded_outside_eastern']:,} in-window "
        f"stays began at a facility outside Eastern time; converting moved "
        f"{tally['date_moved']:,} to the next day ({tally['month_moved']:,} into "
        f"another month); {tally['zone_unknown']:,} with an unplaceable first "
        "facility keep their recorded date"
    )
    manifest.add_note(
        "calendar_date_time_zone",
        {
            "rule": (
                "year/month = Eastern (America/New_York) date of the book-in, the "
                "first facility's local wall-clock time converted to Eastern"
            ),
            **{k: int(v) for k, v in tally.items()},
            "stays_by_first_facility_zone": {str(z): int(n) for z, n in zones},
        },
    )


def recode_categoricals(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Map the four categoricals onto the shared vocabularies + record each.

    ``replace_strict`` without a default raises on any raw label the shared
    map does not carry (a new ICE release label fails loudly here, before the
    manifest's unmapped guard would); the NULL -> `unknown` / `still_detained`
    routes are explicit branches so a NULL never masquerades as unmapped.
    """
    agency = pl.col(SRC_AGENCY_GROUP)
    reason = pl.col(SRC_RELEASE_REASON)
    out = df.with_columns(
        # ICE gender -> demographics FK. `Unknown` maps to NULL so those rows
        # count toward the `all` demographic only (cube_aggregate semantics).
        pl.col(SRC_GENDER)
        .replace_strict(GENDER_MAP, default=None)
        .alias("demographic"),
        pl.when(agency.is_null())
        .then(pl.lit(ARRESTING_AGENCY_GROUP_UNKNOWN))
        .otherwise(agency.replace_strict(ARRESTING_AGENCY_GROUP_MAP))
        .alias("arresting_agency_group"),
        # A NULL release reason is a stay with no book-out at extraction -
        # published as the real category `still_detained`, not as missingness.
        pl.when(reason.is_null())
        .then(pl.lit(RELEASE_REASON_STILL_DETAINED))
        .otherwise(reason.replace_strict(RELEASE_REASON_MAP))
        .alias("release_reason"),
        citizenship_key_expr(SRC_CITIZENSHIP).alias("citizenship_country"),
        pl.col(SRC_BOOK_OUT).is_not_null().alias("_ended"),
    )
    null_agency = int(df[SRC_AGENCY_GROUP].null_count())
    null_reason = int(df[SRC_RELEASE_REASON].null_count())
    logger.info(
        f"NULL routes: {null_agency:,} stays with no program group -> "
        f"'{ARRESTING_AGENCY_GROUP_UNKNOWN}'; {null_reason:,} with no release reason "
        f"(no book-out) -> '{RELEASE_REASON_STILL_DETAINED}'"
    )
    # The effective gender map names where every raw value lands: `Unknown`
    # produces no gender row, only the `all` total, so it is recorded as `all`.
    manifest.record_categorical(
        "demographic",
        {**GENDER_MAP, "Unknown": ALL},
        bronze_series=out[SRC_GENDER],
        gold_series=out["demographic"].fill_null(ALL),
    )
    manifest.record_categorical(
        "arresting_agency_group",
        ARRESTING_AGENCY_GROUP_MAP,
        out[SRC_AGENCY_GROUP],
        out["arresting_agency_group"],
    )
    manifest.record_categorical(
        "release_reason",
        RELEASE_REASON_MAP,
        out[SRC_RELEASE_REASON],
        out["release_reason"],
    )
    # The recode writes over the same-named source column, so the raw labels
    # must be taken from the INPUT frame — recording `out[...]` here would put
    # a gold→gold map on the manifest (raised by the Claude review).
    raw_citizenship = df[SRC_CITIZENSHIP]
    manifest.record_categorical(
        "citizenship_country",
        effective_map(raw_citizenship, citizenship_key_expr(SRC_CITIZENSHIP)),
        raw_citizenship,
        out["citizenship_country"],
    )
    return out


# =============================================================================
# 5. §4b masks (applied to the stay rows the averages are taken over)
# =============================================================================


def _mask_years(df: pl.DataFrame, hit: pl.Expr) -> list[int]:
    return sorted(int(y) for y in df.filter(hit)["year"].unique().to_list())


def _null_impossible_durations(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL `stay_length_days` outside [0, coverage window]; keep the stay.

    A negative length is a book-out before book-in; a length longer than the
    window cannot belong to a stay that began inside it. Both are impossible
    on the metric's scale (§4b), so the value is NULLed - the stay still
    counts in num_stays / num_stays_ended, it just contributes no length.
    """
    length = pl.col(SRC_LENGTH)
    hit = length.is_not_null() & ((length < 0) | (length > COVERAGE_DAYS))
    n = int(df.select(hit.sum()).item())
    if n:
        manifest.record_masked(
            "avg_stay_length_days",
            n,
            f"{SRC_LENGTH} negative or above the {COVERAGE_DAYS}-day coverage window "
            "(impossible for a stay that began inside it) - NULLed before averaging",
            years=_mask_years(df, hit),
        )
        df = df.with_columns(
            pl.when(hit).then(None).otherwise(length).alias(SRC_LENGTH)
        )
    logger.info(
        f"§4b {SRC_LENGTH}: {n:,} impossible value(s) NULLed; in-window max "
        f"{df[SRC_LENGTH].max()} days, min {df[SRC_LENGTH].min()}"
    )
    return df.with_columns(pl.col(SRC_LENGTH).cast(pl.Float64).alias("_days"))


def _null_impossible_stint_counts(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL `n_stints` below 1 (a stay is at least one stint); keep the stay."""
    stints = pl.col(SRC_N_STINTS)
    hit = stints.is_not_null() & (stints < 1)
    n = int(df.select(hit.sum()).item())
    if n:
        manifest.record_masked(
            "avg_facilities_per_stay",
            n,
            f"{SRC_N_STINTS} below 1 (a stay is at least one facility stint) - "
            "NULLed before averaging",
            years=_mask_years(df, hit),
        )
        df = df.with_columns(
            pl.when(hit).then(None).otherwise(stints).alias(SRC_N_STINTS)
        )
    logger.info(
        f"§4b {SRC_N_STINTS}: {n:,} impossible value(s) NULLed; in-window max "
        f"{df[SRC_N_STINTS].max()}, nulls {df[SRC_N_STINTS].null_count():,}"
    )
    return df.with_columns(pl.col(SRC_N_STINTS).cast(pl.Int64).alias("_stints"))


def _null_impossible_georgia_days(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL per-stay Georgia days that cannot be true; derive the averaged column.

    Impossible (§4b): negative, longer than the coverage window, or - for an
    ended stay with a valid length - longer than the stay itself (plus
    ``GA_DAYS_TOLERANCE`` for float arithmetic). Overlap trimming in
    ``_georgia_stint_days`` already keeps Georgia days inside the stay; the
    guard keeps a future release's inconsistent timestamps (an open Georgia
    stint inside an ended stay, a stint outside its stay's bounds) out of the
    average. The stay keeps its row and its county.

    ``_ga_days_ended`` is the value the cube averages: non-NULL only where
    ``_days`` (the valid stay length of an ENDED stay) is, so
    avg_days_in_georgia and avg_stay_length_days are taken over the same stays.
    """
    ga = pl.col("_ga_days")
    length = pl.col(SRC_LENGTH)
    over_stay = (
        pl.col("_ended") & length.is_not_null() & (ga > length + GA_DAYS_TOLERANCE)
    )
    hit = ga.is_not_null() & ((ga < 0) | (ga > COVERAGE_DAYS) | over_stay)
    n = int(df.select(hit.sum()).item())
    if n:
        manifest.record_masked(
            "avg_days_in_georgia",
            n,
            "per-stay Georgia days negative, above the "
            f"{COVERAGE_DAYS}-day coverage window, or above the stay's own "
            f"stay_length_days (+{GA_DAYS_TOLERANCE:g} day) - NULLed before "
            "averaging",
            years=_mask_years(df, hit),
        )
        df = df.with_columns(pl.when(hit).then(None).otherwise(ga).alias("_ga_days"))
    ended = df.filter(pl.col("_ended"))
    excess = ended.select((ga - length).max()).item()
    logger.info(
        f"§4b Georgia days: {n:,} impossible value(s) NULLed; ended stays: max "
        f"{ended['_ga_days'].max()} days, max (Georgia days - stay length) "
        f"{excess} days, {ended['_ga_days'].null_count():,} NULL"
    )
    return df.with_columns(
        pl.when(pl.col("_days").is_not_null())
        .then(ga)
        .otherwise(None)
        .cast(pl.Float64)
        .alias("_ga_days_ended")
    )


# =============================================================================
# 6. Georgia time and county (from the Georgia stints)
# =============================================================================


def _resolve_stint_counties(
    stints: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Attach `county_fips` = the stint facility's county; NULL = no county.

    The same resolution as ``ice_detention_stints``: DDP's geocoded facility
    county through the shared ``add_county_fips``. A NAMED county that fails to
    resolve raises (it would silently demote stays to state-only); a facility
    code carrying more than one county raises (the county is a property of the
    facility). The facility-code -> county-name map lands on the manifest
    (`state_only` for a facility with no county).
    """
    out = add_county_fips(stints, STINT_COUNTY)
    if out.height != stints.height:
        raise RuntimeError("county crosswalk join changed the row count")
    unresolved = out.filter(
        pl.col(STINT_COUNTY).is_not_null() & pl.col("county_fips").is_null()
    )
    if unresolved.height:
        raise ValueError(
            "facility county names not in the counties dimension: "
            f"{unresolved[STINT_COUNTY].unique().to_list()}"
        )
    facilities = (
        out.group_by(STINT_FACILITY_CODE)
        .agg(
            pl.col(STINT_FACILITY).unique().sort().alias("_names"),
            pl.col("county_fips").unique().alias("_fips"),
            pl.len().alias("stints"),
        )
        .sort("stints", descending=True)
    )
    multi = facilities.filter(pl.col("_fips").list.len() > 1)
    if multi.height:
        raise ValueError(
            "a facility code maps to more than one county: "
            f"{multi.select(STINT_FACILITY_CODE, '_fips').to_dicts()}"
        )
    facilities = (
        facilities.with_columns(pl.col("_fips").list.first().alias("county_fips"))
        .join(
            load_counties_dimension().select("county_fips", "county_name"),
            on="county_fips",
            how="left",
        )
        .with_columns(pl.col("county_name").fill_null(STATE_ONLY).alias("_gold_name"))
        .sort("stints", descending=True)
    )
    listing = facilities.select(STINT_FACILITY_CODE, "_names", "_gold_name", "stints")
    logger.info(
        "Georgia facilities of counted stays (code, names, county, stints): "
        f"{listing.to_dicts()}"
    )
    manifest.record_categorical(
        "detention_facility_county",
        dict(
            zip(
                facilities[STINT_FACILITY_CODE].to_list(),
                facilities["_gold_name"].to_list(),
            )
        ),
        bronze_series=facilities[STINT_FACILITY_CODE],
        gold_series=facilities["_gold_name"],
    )
    return out


def _georgia_stint_days(stints: pl.DataFrame) -> pl.DataFrame:
    """Add `_stint_days`: each Georgia stint's days, overlap with earlier ones trimmed.

    Stint days = book-out - book-in (an open stint runs to ``OPEN_STINT_END``).
    Within a stay the stints are ordered by book-in; a stint is credited only
    with the time after every earlier stint of the stay has ended (the running
    maximum of the earlier book-outs), floored at 0. For non-overlapping stints
    this is the plain length; for overlapping ones (not flagged by DDP's
    duplicate flag) the shared time is counted once, credited to the earlier
    stint. The per-stay sum is therefore the length of the UNION of the stay's
    Georgia intervals and cannot exceed the stay.
    """
    end = pl.col(STINT_BOOK_OUT).fill_null(
        pl.lit(OPEN_STINT_END, dtype=pl.Datetime("us", "UTC"))
    )
    out = stints.with_columns(end.alias("_end")).sort(
        [STINT_STAY_ID, STINT_BOOK_IN, "_end"]
    )
    prev_end = pl.col("_end").cum_max().shift(1).over(STINT_STAY_ID)
    book_in = pl.col(STINT_BOOK_IN)
    start = pl.max_horizontal(book_in, prev_end.fill_null(book_in))
    raw = (pl.col("_end") - pl.col(STINT_BOOK_IN)).dt.total_microseconds()
    trimmed = (pl.col("_end") - start).dt.total_microseconds()
    out = out.with_columns(
        (raw / DAY_MICROSECONDS).alias("_raw_days"),
        (trimmed.clip(lower_bound=0) / DAY_MICROSECONDS).alias("_stint_days"),
    )
    overlap = out.filter(pl.col("_raw_days") - pl.col("_stint_days") > 0)
    RUN_STATS["overlap_stays"] = int(overlap[STINT_STAY_ID].n_unique())
    RUN_STATS["overlap_days_trimmed"] = float(
        (overlap["_raw_days"] - overlap["_stint_days"]).sum()
    )
    logger.info(
        f"Overlapping Georgia stints: {overlap.height:,} stint(s) in "
        f"{RUN_STATS['overlap_stays']:,} stay(s) trimmed by "
        f"{RUN_STATS['overlap_days_trimmed']:.2f} days in total (counted once)"
    )
    # One chunk: the stay sort above splits the frame into one chunk per
    # thread, and the per-stay group_by downstream sums a stay's days in
    # pieces at chunk boundaries, so avg_days_in_georgia moved in its last
    # bits with POLARS_MAX_THREADS.
    return out.drop("_end", "_raw_days").rechunk()


def attach_georgia_time(
    stays: pl.DataFrame, stints: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Attach `county_fips`, `_ga_days` and `_n_ga_locations`; drop `stay_ID`.

    Uses the Georgia stints of the counted (in-window) stays only.

    - ``_ga_days`` - total days at Georgia facilities (overlap-trimmed).
    - ``county_fips`` - the Georgia county with the most of those days; the
      NULL-county group (the Savannah hold room) is a candidate like any
      county and, if it wins, leaves the stay state-only. Tie-break: the most
      recent Georgia book-in in that county, then the lower FIPS, NULL last.
    - ``_n_ga_locations`` - distinct Georgia counties touched, the no-county
      location counted as one (for the `limitations` figure).
    """
    counted = stints.join(stays.select(SRC_STAY_ID), on=STINT_STAY_ID, how="semi")
    counted = _georgia_stint_days(_resolve_stint_counties(counted, manifest))

    by_county = counted.group_by([STINT_STAY_ID, "county_fips"]).agg(
        pl.col("_stint_days").sum().alias("_county_days"),
        pl.col(STINT_BOOK_IN).max().alias("_last_book_in"),
    )
    ranked = by_county.sort(
        [STINT_STAY_ID, "_county_days", "_last_book_in", "county_fips"],
        descending=[False, True, True, False],
        nulls_last=True,
    )
    top_two = ranked.group_by(STINT_STAY_ID, maintain_order=True).head(2)
    ties = (
        top_two.group_by(STINT_STAY_ID)
        .agg(pl.len().alias("n"), pl.col("_county_days").n_unique().alias("u"))
        .filter((pl.col("n") == 2) & (pl.col("u") == 1))
        .height
    )
    chosen = ranked.unique(subset=[STINT_STAY_ID], keep="first", maintain_order=True)
    per_stay = counted.group_by(STINT_STAY_ID).agg(
        pl.col("_stint_days").sum().alias("_ga_days"),
        pl.col("county_fips").n_unique().alias("_n_ga_locations"),
    )
    geo = chosen.select(STINT_STAY_ID, "county_fips").join(
        per_stay, on=STINT_STAY_ID, how="inner"
    )
    out = stays.join(geo, left_on=SRC_STAY_ID, right_on=STINT_STAY_ID, how="left")
    if out.height != stays.height or out["_ga_days"].null_count():
        raise RuntimeError(
            "every counted stay must carry Georgia time from its Georgia stints"
        )

    total = out.height
    placed = int(out["county_fips"].is_not_null().sum())
    RUN_STATS.update(
        {
            "total": total,
            "placed": placed,
            "county_ties": ties,
            "multi_location": int((out["_n_ga_locations"] > 1).sum()),
        }
    )
    logger.info(
        f"County (most Georgia days): {placed:,} of {total:,} Georgia stays "
        f"({placed / total:.2%}) placed in a county; {total - placed:,} "
        f"state-only; {ties:,} exact tie(s) at the top broken by the rule; "
        f"{RUN_STATS['multi_location']:,} stays touched more than one Georgia "
        "location"
    )
    manifest.add_note(
        "georgia_county_rule",
        {
            "rule": (
                "county = the Georgia county with the most Georgia stint days "
                "(overlap counted once; open stints to "
                f"{OPEN_STINT_END.isoformat()}); NULL county is a candidate "
                "(state-only if it wins); ties: most recent Georgia book-in, then "
                "lower county_fips, NULL last"
            ),
            "stays": total,
            "placed_in_county": placed,
            "state_only": total - placed,
            "exact_ties_at_top": ties,
            "stays_touching_more_than_one_georgia_location": RUN_STATS[
                "multi_location"
            ],
            "stays_with_overlapping_georgia_stints": RUN_STATS["overlap_stays"],
            "overlap_days_trimmed": RUN_STATS["overlap_days_trimmed"],
        },
    )
    return out.drop(SRC_STAY_ID)


# =============================================================================
# 7. Gold grains
# =============================================================================


def _with_averages(df: pl.DataFrame) -> pl.DataFrame:
    """Divide the carried sums by their non-null counts; NULL where the N is 0."""
    return df.with_columns(
        pl.when(pl.col("_n_days") > 0)
        .then(pl.col("_sum_days") / pl.col("_n_days"))
        .otherwise(None)
        .cast(pl.Float64)
        .alias("avg_stay_length_days"),
        pl.when(pl.col("_n_ga_days") > 0)
        .then(pl.col("_sum_ga_days") / pl.col("_n_ga_days"))
        .otherwise(None)
        .cast(pl.Float64)
        .alias("avg_days_in_georgia"),
        pl.when(pl.col("_n_stints") > 0)
        .then(pl.col("_sum_stints") / pl.col("_n_stints"))
        .otherwise(None)
        .cast(pl.Float64)
        .alias("avg_facilities_per_stay"),
    ).drop(SUM_COLUMNS)


def build_state_rows(stays: pl.DataFrame) -> pl.DataFrame:
    """Full cross product year x month x demographic x categoricals, zero-filled."""
    cube = cube_aggregate(stays, ["year"], STATE_CUBE_COLUMNS, CUBE_AGGS)
    grid = complete_grid(state_time_frame(ICE_COVERAGE), STATE_GRID_VALUES)
    filled = fill_grid(grid, cube, GRID_KEYS, zero_cols=COUNT_COLUMNS + SUM_COLUMNS)
    logger.info(
        f"State grain: {filled.height:,} grid rows from {cube.height:,} cube cells"
    )
    return _with_averages(filled).with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def build_county_rows(stays: pl.DataFrame) -> pl.DataFrame:
    """year x county_fips annual totals on the complete 159-county grid (raw values)."""
    placed = stays.filter(pl.col("county_fips").is_not_null())
    agg = (
        placed.group_by(["year", "county_fips"])
        .agg(CUBE_AGGS)
        .with_columns([pl.lit(ALL).alias(c) for c in ["month"] + CATEGORICALS])
    )
    grid = complete_grid(
        county_time_frame(ICE_COVERAGE),
        {c: [ALL] for c in CATEGORICALS},
        county_fips=georgia_county_fips(),
    )
    filled = fill_grid(
        grid,
        agg,
        ["year", "month", "county_fips"] + CATEGORICALS,
        zero_cols=COUNT_COLUMNS + SUM_COLUMNS,
    )
    logger.info(
        f"County grain: {filled.height:,} grid rows ({agg.height:,} county-years with "
        f"stays, {placed.height:,} stays placed)"
    )
    return _with_averages(filled).with_columns(pl.lit("county").alias("detail_level"))


# =============================================================================
# 8. main()
# =============================================================================


def _join_codes(codes: list[str]) -> str:
    """'AZ, MS, TX or LA' - postal codes as a prose list."""
    if len(codes) <= 1:
        return "".join(codes)
    return ", ".join(codes[:-1]) + " or " + codes[-1]


def _limitation_stats(stays: pl.DataFrame) -> dict:
    """The data-derived figures `limitations` quotes (and the manifest notes)."""
    last_year = int(stays["year"].max())
    open_last = stays.filter(pl.col("year") == last_year)["_ended"]
    total = int(RUN_STATS["total"])
    first_ga = int(RUN_STATS["first_ga"])

    # The stays added by the any-stint rule over the 1.x longest-facility rule.
    longest_ga = (pl.col(SRC_STATE_LONGEST) == GEORGIA).fill_null(False)
    by_longest = int(stays.select(longest_ga.sum()).item())
    if by_longest != RUN_STATS["longest_ga"]:
        # Every longest-in-Georgia stay has a Georgia stint unless a release
        # breaks the stints/stays correspondence; logged for the review.
        logger.warning(
            f"{RUN_STATS['longest_ga']:,} in-window stays are longest in Georgia "
            f"but only {by_longest:,} of them have a Georgia stint"
        )
    added = stays.filter(~longest_ga)
    added_ended = added.filter(pl.col("_ended") & pl.col("_days").is_not_null())
    top = (
        added.group_by(SRC_STATE_LONGEST)
        .len()
        .sort(["len", SRC_STATE_LONGEST], descending=[True, False], nulls_last=True)
        .head(4)
    )
    share = added_ended.filter(pl.col("_days") > 0).select(
        (pl.col("_ga_days_ended") / pl.col("_days")).median()
    )
    ended = stays.filter(pl.col("_ga_days_ended").is_not_null())
    return {
        "pre_window": RUN_STATS["pre_window"],
        "any_ga": total,
        "first_ga": first_ga,
        "longest_ga": RUN_STATS["longest_ga"],
        "last_ga": RUN_STATS["last_ga"],
        "added": added.height,
        "added_top_states": _join_codes(
            [str(c) for c in top[SRC_STATE_LONGEST].to_list()]
        ),
        "added_top_share": (top["len"].sum() / added.height) if added.height else 0.0,
        "added_median_ga_days": added_ended["_ga_days_ended"].median() or 0.0,
        "added_median_ga_share": share.item() or 0.0,
        "added_ended_in_ga_share": (
            (added_ended[SRC_STATE_LAST] == GEORGIA).mean() or 0.0
        ),
        "first_ga_ended_elsewhere_share": (
            RUN_STATS["first_ga_ended_elsewhere"] / first_ga if first_ga else 0.0
        ),
        "ga_stints_no_stay_id": RUN_STATS["ga_stints_no_stay_id"],
        "mean_ga_days": ended["_ga_days_ended"].mean() or 0.0,
        "mean_stay_days": ended["_days"].mean() or 0.0,
        "multi_location": RUN_STATS["multi_location"],
        "overlap_stays": RUN_STATS["overlap_stays"],
        "resolved_share": RUN_STATS["placed"] / total if total else 0.0,
        "state_only": total - int(RUN_STATS["placed"]),
        "open_share": 1 - (stays["_ended"].sum() / total if total else 0.0),
        "open_share_last_year": 1 - (open_last.mean() or 0.0),
        "last_year": last_year,
    }


def emit_contract(stats: dict) -> None:
    """Emit the ODCS contract; the prose figures come from this run's stays."""
    start, end = ICE_COVERAGE
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Stays in ICE detention that spent any time at a Georgia facility, "
            f"{start.strftime('%B %Y')} through {end.strftime('%-d %B %Y')}, from "
            "the ICE detention records released under FOIA (Hausman v. ICE) and "
            "processed to the stay and stint level by the Deportation Data "
            "Project. A stay is one uninterrupted period in ICE custody, possibly "
            "across several facilities and states; it counts here if at least one "
            "of its facility book-ins was in Georgia, and its county is the "
            "Georgia county where it spent the most time. Counts of stays begun "
            "and ended, the average length of the whole ended stay, the average "
            "days of it spent in Georgia, and the average number of facilities "
            "per stay, by calendar month, ICE's gender determination, the "
            "arresting agency (ICE or CBP), how the stay ended, and citizenship "
            "country at state level; annual totals by the facility's county."
        ),
        title="ICE Detention Stays at Georgia Facilities",
        summary=(
            "ICE detention stays with any time at a Georgia facility: stays begun "
            "each month, how long they lasted, how much of that was in Georgia, "
            "and how they ended."
        ),
        columns=CONTRACT_COLUMNS,
        source=(
            "U.S. Immigration and Customs Enforcement detention records released "
            "under FOIA (Hausman v. ICE), processed to one row per detention stay "
            "and one row per facility stint by the Deportation Data Project"
        ),
        source_url="https://deportationdata.org/data/processed/ice.html",
        update_frequency="irregular",
        year_range=(start.year, end.year),
        limitations=_limitations(stats),
        quality_checks=QUALITY_CHECKS,
        suppressed_to_null=True,
        # Every published 0 is real: county 0-4 are NULLed (domain doc).
        zero_is_real=True,
        default_detail="states",
        # 2.0.0 (2026-09): breaking - rows now count every stay with ANY stint
        # at a Georgia facility (was: longest facility in Georgia), county =
        # the Georgia county with the most days (was: county_longest), and
        # `avg_days_in_georgia` added.
        version="2.0.0",
        search_aliases={
            "en": [
                "immigration detention",
                "immigrant detention",
                "migrant detention",
                "undocumented detainees",
                "ICE custody",
                "CBP custody",
                "detention length",
                "detention before deportation",
                "detained then deported",
                "bond releases",
            ],
            "es": [
                "detención de inmigrantes",
                "detención de migrantes",
                "indocumentados detenidos",
                "custodia de ICE",
                "custodia de CBP",
                "detenidos por la migra",
                "tiempo de detención",
                "detención y deportación",
                "detenciones de inmigración",
                "libertad bajo fianza",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. The two shapes of one DDP extract. The Georgia stints decide
    #    membership (any Georgia stint); the stays scan then keeps those stays.
    stays_path, release = _single_release(BRONZE_DIR, BRONZE_FILE_RE)
    stints_path, stints_release = _single_release(STINTS_BRONZE_DIR, STINTS_FILE_RE)
    if stints_release != release:
        raise RuntimeError(
            f"stays release {release} and stints release {stints_release} differ: "
            "membership must come from the same extract"
        )
    stints = read_georgia_stints(stints_path, release, manifest)
    member_ids = stints[STINT_STAY_ID].unique()
    stays = read_georgia_stays(stays_path, release, member_ids, manifest)
    cross_check_stints(int(RUN_STATS["rows"]))

    # 2. Grain assertion, bronze counts, coverage window, calendar keys.
    stays = prepare_stays(stays, manifest)

    # 3. Categoricals, §4b masks on the person-level inputs, Georgia time and
    #    the most-time Georgia county (from the stints), the Georgia-days mask.
    stays = recode_categoricals(stays, manifest)
    stays = _null_impossible_durations(stays, manifest)
    stays = _null_impossible_stint_counts(stays, manifest)
    stays = attach_georgia_time(stays, stints, manifest)
    del stints
    stays = _null_impossible_georgia_days(stays, manifest)
    logger.info(f"Georgia stays counted: {stays.height:,}")
    stats = _limitation_stats(stays)
    manifest.add_note(
        "membership_reconciliation",
        {
            k: stats[k]
            for k in (
                "any_ga",
                "first_ga",
                "longest_ga",
                "last_ga",
                "added",
                "added_top_states",
                "added_top_share",
                "added_median_ga_days",
                "added_median_ga_share",
                "added_ended_in_ga_share",
                "mean_ga_days",
                "mean_stay_days",
            )
        },
    )
    logger.info(f"Limitation figures: {stats}")

    # 4. Two grains, harmonized + combined; county disclosure control.
    state = build_state_rows(stays)
    county = build_county_rows(stays)
    combined = pl.concat(
        harmonize_columns([state, county], STANDARD_COLUMNS, TARGET_TYPES)
    )
    # Averages over fewer than five stays are withheld at EVERY grain (they are
    # those people's own durations / transfer counts); then the county rule.
    combined, thin = null_thin_averages(
        combined,
        {
            "avg_stay_length_days": "num_stays_ended",
            "avg_days_in_georgia": "num_stays_ended",
            "avg_facilities_per_stay": "num_stays",
        },
    )
    for col, n in thin.items():
        manifest.record_masked(
            col, n, "average over fewer than 5 stays withheld (all grains)"
        )
    # Each average is a dependent of the count it is taken over (None = no
    # numerator: an average, not a rate); see the module docstring for why the
    # ended-within-stays complement is deliberately NOT registered.
    combined, suppression = suppress_county_cells(
        combined,
        count_cols=COUNT_COLUMNS,
        derived={
            "avg_stay_length_days": (None, "num_stays_ended"),
            "avg_days_in_georgia": (None, "num_stays_ended"),
            "avg_facilities_per_stay": (None, "num_stays"),
        },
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
        {
            "county": NATURAL_KEYS,
            "state": [k for k in NATURAL_KEYS if k != "county_fips"],
        },
        sort_col="num_stays",
    )

    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(combined, required_non_null=["year", "month"])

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

    # 7. Contract.
    emit_contract(stats)

    # 8. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
