"""Transform EOIR immigration-court case outcomes (Deportation Data Project) into gold.

Source: one parquet (`eoir_cases_2026-08-01.parquet`, 10,853,283 rows x 119
columns) of every immigration-court case opened nationally since October 1997
- one row per case - built by the Deportation Data Project from the Case
database EOIR posts monthly to its FOIA Library. The transform keeps the cases
whose address of record is in Georgia (`state_fips_code == '13'`, 384,027
rows) and aggregates them into the sub_topic's shared gold shape
(`src/etl/immigration/CLAUDE.md`, "Gold shape"):

- **state rows** - calendar `year` x `month` (`all` + each month) x
  `demographic` x `custody` x `in_absentia` x `citizenship_country` as a full
  cross product with `all` totals, counts zero-filled (a state zero is real);
- **county rows** - `year` x `county_fips` x `custody` on the complete
  159-county grid with every other categorical pinned to `all`, then the
  domain's disclosure-control rule (`_shared.suppress_county_cells`): counts
  below 5 withheld, zero included, with complementary suppression across the
  custody partition.

**This is a SPLIT topic.** The bronze topic `eoir_cases` holds four measure
families (data-cleaning-standards §2a) and is tombstoned `retired: true` in
`topic-status.yaml`; this module builds family 1 only. The three siblings -
`eoir_representation` (whether the respondent had counsel),
`eoir_bond_decisions` (bond proceedings) and `eoir_asylum_decisions`
(applications for relief) - are later builds on the same bronze directory,
which is why `BRONZE_DIR` points at the parent `eoir_cases/` and no
`eoir_case_outcomes/` bronze directory exists (precedent:
`education/gosa/certified_personnel` -> `certified_personnel_*`).

Measure family: ONE - an immigration-court case and how it ended. `num_cases`
(cases filed), `num_cases_decided` (the subset with a recorded outcome - the
denominator), `num_removal_orders` (the subset of decided cases ordered
removed - the numerator), the key metric `removal_order_rate` = removal
orders / decided, and `avg_days_to_decision` (mean filing-to-decision
interval over decided cases - a same-event duration). Voluntary departure,
relief, termination and in-absentia-order counts are same-event variants of
the same outcome field that a later minor version can add; this pass keeps
the five metrics above.

Key decisions (each also recorded on the manifest):

- **Year is the calendar year the case was FILED** (`nta_date`, the Notice
  to Appear that opens the case; zero nulls), not decided and not a federal
  fiscal year. `filter_to_coverage` enforces the release's 1997-10-01 ->
  2026-08-01 window; every Georgia `nta_date` already lies inside it (the one
  national 2029 row is not a Georgia case), so the filter drops nothing here
  and stays in place as the guard.
- **County is the respondent's ADDRESS OF RECORD** as DDP derived it from
  the ZIP code - and for a detained respondent that address is the detention
  center. That is why `custody` is a grain contributor at BOTH grains (the
  one sanctioned county-grain categorical in the domain): without it Stewart
  County's Stewart Detention Center caseload reads as residents.
  `county_fips_code` arrives as a 5-char zero-padded string and is read as
  Utf8 - never cast through an integer. Every observed code must be in the
  counties dimension (raised otherwise, never silently dropped).
- **`idncase` is unique per row** (asserted on the Georgia slice) and never
  reaches gold; nor do the judge, court, hearing-location or place fields.
- **"Decided" is well-defined**: the NULL sets of `case_outcome` and
  `ij_or_bia_completion_date_last` are asserted identical (100,403 Georgia
  cases pending), so `num_cases_decided` = cases with a non-null outcome.
- **Removal orders** are the four `Remove*` outcomes - `Remove` plus the
  INA-withholding, CAT-withholding and CAT-deferral variants, which are
  removal orders whose execution to a particular country is barred; the
  respondent is still ordered removed. The classification of all 28 outcome
  labels lands on the manifest (`case_outcome_class`).
- **§4b**: `nta_date_to_ij_or_bia_completion_date_last_days` is NULLed when
  negative (a decision before its filing is impossible; 4 Georgia cases at
  -70 to -1 days) or above the coverage window (none), on the case rows
  BEFORE aggregation because the published value is an average of them. The
  masked cases still count in `num_cases_decided`; they contribute no
  duration, so the average's N (`_n_days`) can trail the decided count by up
  to the masked total. Measured: no state cell and no county cell has decided
  cases whose durations are all masked, so `avg_days_to_decision` is NULL
  exactly when `num_cases_decided` is 0 (authored as a quality check).
- **Dedup tie-break**: `deduplicate_by_levels(..., sort_col="num_cases")` is
  a formality - both grids are complete cross products built by
  `complete_grid`, so no natural key can repeat; the guard
  `assert_no_natural_key_collisions` runs first regardless.
- **Disclosure control**: `suppress_county_cells(count_cols=<the three
  counts>, derived={rate: (removal, decided), avg: (None, decided)},
  partition_col="custody")` - rule 1 hides county counts below 5 (zero
  included), rule 2 hides the removal count when the non-removal remainder
  is 1-4, rule 3 withholds the county `all` TOTAL whenever any custody part
  is withheld (the parts stay; a published total is then always the exact
  sum of published parts - NULL-custody cases are excluded from county rows -
  and a withheld total signals nothing), rule 4 blanks a second county within
  a year/part,
  rule 5 blanks the rate and average with their components. A belt-and-braces
  guard also NULLs a county average whose timed N is below 5 while its
  decided count is published (never fires today; recorded if it does).

Usage:
    uv run python -m src.etl.immigration.deportation_data.eoir_case_outcomes.transform
"""

from __future__ import annotations

import logging
import re
import warnings
from pathlib import Path

import polars as pl

from src.etl.immigration.deportation_data._shared import (
    ALL,
    CITIZENSHIP_VALUES,
    DEMOGRAPHIC_VALUES,
    EOIR_COVERAGE,
    GENDER_MAP,
    MIN_CELL_SIZE,
    MONTHS,
    add_calendar_keys,
    citizenship_key_expr,
    complete_grid,
    county_time_frame,
    cube_aggregate,
    effective_map,
    fill_grid,
    filter_to_coverage,
    georgia_county_fips,
    null_thin_averages,
    state_time_frame,
    suppress_county_cells,
)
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

TOPIC = "eoir_case_outcomes"
# Split topic: the bronze lives under the PARENT topic id (`eoir_cases`), which
# is shared with the three sibling families. Do not create a bronze dir here.
BRONZE_TOPIC = "eoir_cases"
BRONZE_DIR = Path(f"data/bronze/immigration/deportation_data/{BRONZE_TOPIC}")
GOLD_DIR = Path(f"data/gold/immigration/{TOPIC}")

# `eoir_cases_2026-08-01.parquet` - the date is the release's coverage end
# (DDP overwrites its files in place, so the bronze name carries it).
BRONZE_FILE_RE = re.compile(
    rf"^{BRONZE_TOPIC}_(?P<release>\d{{4}}-\d{{2}}-\d{{2}})\.parquet$"
)

# Source columns the transform reads; the projection and the Georgia filter
# are pushed into the parquet scan so the other 108 columns (judges, courts,
# bonds, relief applications, appeals, charge sections, `idncase` after the
# uniqueness assertion) are never materialised beyond the Georgia slice.
SRC_CASE_ID = "idncase"
SRC_NTA_DATE = "nta_date"
SRC_STATE_FIPS = "state_fips_code"
SRC_COUNTY_FIPS = "county_fips_code"
SRC_SEX = "sex"
SRC_CUSTODY = "custody"
SRC_IN_ABSENTIA = "in_absentia"
SRC_NATIONALITY = "nationality"
SRC_OUTCOME = "case_outcome"
SRC_COMPLETION_DATE = "ij_or_bia_completion_date_last"
SRC_DAYS = "nta_date_to_ij_or_bia_completion_date_last_days"
# Read only to count 'Withholding Only' proceedings for `limitations` — they
# can never yield a removal order (not published as a categorical).
SRC_CASE_TYPE = "case_type"
SOURCE_COLUMNS = [
    SRC_CASE_ID,
    SRC_NTA_DATE,
    SRC_COUNTY_FIPS,
    SRC_SEX,
    SRC_CUSTODY,
    SRC_IN_ABSENTIA,
    SRC_NATIONALITY,
    SRC_OUTCOME,
    SRC_COMPLETION_DATE,
    SRC_DAYS,
    SRC_CASE_TYPE,
]
# The FIPS columns are zero-padded strings in the source (`13`, `13121`); the
# scan reads them as Utf8 and nothing here ever casts them through an integer.
GEORGIA_STATE_FIPS = "13"

# Longest interval possible inside the coverage window - the §4b upper bound
# for a filing-to-decision duration once the filing is known to be in-window.
COVERAGE_DAYS = (EOIR_COVERAGE[1] - EOIR_COVERAGE[0]).days

# Run figures quoted in `limitations` and the report (filled in by main()).
RUN_STATS: dict[str, float | int] = {}

# =============================================================================
# 2. Normalization maps (topic-specific categoricals)
# =============================================================================

# EOIR's custody status over the life of the case. NULL (3 Georgia cases)
# deliberately maps to nothing: those cases count toward the `all` custody
# total only, so the three parts sum to at most `all`.
CUSTODY_MAP: dict[str, str] = {
    "Never Detained": "never_detained",
    "Detained Throughout": "detained_throughout",
    "Released": "released",
}
CUSTODY_VALUES: list[str] = sorted(set(CUSTODY_MAP.values()))

# Boolean -> yes/no (polars renders a Boolean cast to Utf8 as `true`/`false`).
IN_ABSENTIA_MAP: dict[str, str] = {"true": "yes", "false": "no"}
IN_ABSENTIA_VALUES: list[str] = sorted(set(IN_ABSENTIA_MAP.values()))

# The four `case_outcome` labels that are removal orders. The withholding and
# deferral variants are removal orders whose EXECUTION to a particular country
# is barred (INA §241(b)(3) withholding, Convention Against Torture
# withholding / deferral); the respondent is still ordered removed.
REMOVAL_OUTCOMES: frozenset[str] = frozenset(
    {
        "Remove",
        "Remove-INA Withholding Granted",
        "Remove-CAT Withholding Granted",
        "Remove-CAT Deferral Granted",
    }
)
OUTCOME_CLASS_REMOVAL = "removal_order"
OUTCOME_CLASS_OTHER = "other_completion"

# Georgia's detention-facility counties, named in the contract prose: Stewart
# (Stewart Detention Center, Lumpkin), Charlton (the Folkston processing
# centers) and Irwin (Irwin County Detention Center). Their detained shares
# are computed at run time and quoted in `limitations`.
FACILITY_COUNTIES: dict[str, str] = {
    "stewart": "13259",
    "charlton": "13049",
    "irwin": "13155",
}

# =============================================================================
# 3. Gold schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "month",
    "county_fips",
    "demographic",
    "custody",
    "in_absentia",
    "citizenship_country",
    "num_cases",
    "num_cases_decided",
    "num_removal_orders",
    "removal_order_rate",
    "avg_days_to_decision",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "month": pl.Utf8,
    "county_fips": pl.Utf8,
    "demographic": pl.Utf8,
    "custody": pl.Utf8,
    "in_absentia": pl.Utf8,
    "citizenship_country": pl.Utf8,
    "num_cases": pl.Int64,
    "num_cases_decided": pl.Int64,
    "num_removal_orders": pl.Int64,
    "removal_order_rate": pl.Float64,
    "avg_days_to_decision": pl.Float64,
    "detail_level": pl.Utf8,
}

COUNT_COLUMNS = ["num_cases", "num_cases_decided", "num_removal_orders"]
METRIC_COLUMNS = COUNT_COLUMNS + ["removal_order_rate", "avg_days_to_decision"]
CATEGORICALS = ["demographic", "custody", "in_absentia", "citizenship_country"]
STATE_CUBE_COLUMNS = ["month"] + CATEGORICALS
NATURAL_KEYS = ["year", "month", "county_fips"] + CATEGORICALS
GRID_KEYS = ["year", "month"] + CATEGORICALS
STATE_GRID_VALUES: dict[str, list[str]] = {
    "demographic": DEMOGRAPHIC_VALUES,
    "custody": [ALL] + CUSTODY_VALUES,
    "in_absentia": [ALL] + IN_ABSENTIA_VALUES,
    "citizenship_country": [ALL] + CITIZENSHIP_VALUES,
}
# County rows: annual, every categorical pinned to `all` EXCEPT custody - the
# domain's one sanctioned county-grain categorical (see module docstring).
COUNTY_GRID_VALUES: dict[str, list[str]] = {
    "demographic": [ALL],
    "custody": [ALL] + CUSTODY_VALUES,
    "in_absentia": [ALL],
    "citizenship_country": [ALL],
}
COUNTY_ROWS_PER_YEAR = 159 * len(COUNTY_GRID_VALUES["custody"])

# Sum and non-null count of the duration carried through the cube; the average
# is divided out AFTER the grid fill so an empty cell averages to NULL, not 0.
SUM_COLUMNS = ["_sum_days", "_n_days"]
CUBE_AGGS = [
    pl.len().cast(pl.Int64).alias("num_cases"),
    pl.col("_decided").sum().cast(pl.Int64).alias("num_cases_decided"),
    pl.col("_removal").sum().cast(pl.Int64).alias("num_removal_orders"),
    pl.col("_days").sum().cast(pl.Float64).alias("_sum_days"),
    pl.col("_days").count().cast(pl.Int64).alias("_n_days"),
]

MONTH_TOKENS = [ALL] + MONTHS


# =============================================================================
# 4. Contract quality checks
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
    """Exact partition-sum checks for ``part_col`` on all three count columns."""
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


def _parts_within_total_sql(
    part_col: str, parts: list[str], metric: str, group: list[str], scope: str
) -> str:
    """Pivot check that the named parts of ``part_col`` sum to at most `all`.

    Used where the partition is NOT exhaustive (a NULL source value counts
    toward `all` only). NULL-guarded on every pivoted value so county rows
    with withheld cells never trip it.
    """
    pivots = ", ".join(
        f"MAX(CASE WHEN {part_col} = '{p}' THEN {metric} END) AS p{i}"
        for i, p in enumerate(parts)
    )
    guards = " AND ".join(f"p{i} IS NOT NULL" for i in range(len(parts)))
    total = " + ".join(f"p{i}" for i in range(len(parts)))
    return (
        "SELECT COUNT(*) FROM ("
        f"SELECT {', '.join(group)}, "
        f"MAX(CASE WHEN {part_col} = 'all' THEN {metric} END) AS total, {pivots} "
        f"FROM {{object}}{scope} GROUP BY {', '.join(group)}"
        f") WHERE total IS NOT NULL AND {guards} AND {total} > total"
    )


def _within_total_checks(
    part_col: str, parts: list[str], group: list[str], scope: str, why: str
) -> list[dict]:
    label = "state" if "county_fips IS NULL" in scope else "all_grains"
    return [
        {
            "name": f"{label}_{part_col}_parts_within_{metric}_total",
            "description": (
                f"{part_col}: {' + '.join(parts)} <= all for {metric} per "
                f"({', '.join(group)}) - {why}. Conditional-aggregation pivot, "
                "not a self-join."
            ),
            "dimension": "consistency",
            "query": _parts_within_total_sql(part_col, parts, metric, group, scope),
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
    frame = state_time_frame(EOIR_COVERAGE).sort(["year", "month"])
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
            f"({EOIR_COVERAGE[0].isoformat()} to {EOIR_COVERAGE[1].isoformat()}, "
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
        "name": "county_rows_are_annual_and_pinned_except_custody",
        "description": (
            "Structural: county rows (county_fips IS NOT NULL) carry month = 'all' "
            "and demographic / in_absentia / citizenship_country = 'all'. Only "
            "custody is broken out at county grain - the domain's one sanctioned "
            "county-grain categorical, needed so a detention-center county's "
            "caseload is not read as residents."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND ("
            "month <> 'all' OR demographic <> 'all' OR in_absentia <> 'all' "
            "OR citizenship_country <> 'all')"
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
            "num_cases IS NULL OR num_cases_decided IS NULL "
            "OR num_removal_orders IS NULL)"
        ),
        "mustBe": 0,
    },
    *_within_total_checks(
        "demographic",
        ["male", "female"],
        ["year", "month", "custody", "in_absentia", "citizenship_country"],
        " WHERE county_fips IS NULL",
        "EOIR's `sex` is missing on a large share of cases and those count "
        "toward `all` only",
    ),
    *_within_total_checks(
        "custody",
        CUSTODY_VALUES,
        [
            "year",
            "month",
            "county_fips",
            "demographic",
            "in_absentia",
            "citizenship_country",
        ],
        "",
        "a handful of cases carry no custody status and count toward `all` only; "
        "checked at both grains (GROUP BY treats the NULL state county_fips as "
        "one group)",
    ),
    *_partition_checks(
        "month", "the month = 'all' row is the calendar-year total of the monthly rows"
    ),
    *_partition_checks(
        "in_absentia", "the source Boolean has no NULLs, so yes + no is exhaustive"
    ),
    *_partition_checks(
        "citizenship_country",
        "every raw nationality maps to a country, 'other' or 'unknown'",
    ),
    # --- County-grid structural facts the disclosure design depends on (the
    # generic disclosure check only catches counts in [1, 5) and cannot see a
    # missing row, a published zero, or a county rollup above the state total).
    {
        "name": "county_grid_complete",
        "description": (
            f"Structural: the county file is a complete 159-county x "
            f"{len(COUNTY_GRID_VALUES['custody'])}-custody-value grid in every year "
            f"({COUNTY_ROWS_PER_YEAR} rows, 159 distinct counties), so a withheld "
            "cell is indistinguishable from an absent county."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS c, "
            "COUNT(DISTINCT county_fips) AS k FROM {object} "
            "WHERE county_fips IS NOT NULL GROUP BY year) "
            f"WHERE c <> {COUNTY_ROWS_PER_YEAR} OR k <> 159"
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
            "num_cases = 0 OR num_cases_decided = 0 OR num_removal_orders = 0)"
        ),
        "mustBe": 0,
    },
    # Disclosure invariant behind rule 3: a county-year publishes its custody
    # `all` total ONLY when every custody part is published, and then the total
    # is exactly their sum (NULL-custody cases are excluded from county rows).
    # One per count column. Anything else lets a withheld part be recovered by
    # subtraction, or lets a withheld total signal "1-4 combined".
    *[
        {
            "name": f"county_custody_total_only_with_every_part_{col}",
            "description": (
                f"County rows: wherever the custody = 'all' {col} is published, "
                "all three custody parts are published too and sum exactly to "
                "it. A published total beside a withheld part would recover the "
                "part by subtraction; a total withheld only for small residuals "
                "would itself signal that the withheld parts sum to 1-4."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, "
                f"MAX(CASE WHEN custody = 'all' THEN {col} END) AS total, "
                f"SUM(CASE WHEN custody <> 'all' THEN {col} END) AS parts, "
                f"SUM(CASE WHEN custody <> 'all' AND {col} IS NULL THEN 1 ELSE 0 END) "
                "AS withheld_parts "
                "FROM {object} WHERE county_fips IS NOT NULL "
                "GROUP BY year, county_fips) "
                "WHERE total IS NOT NULL "
                "AND (withheld_parts > 0 OR parts IS NULL OR total <> parts)"
            ),
            "mustBe": 0,
        }
        for col in ["num_cases", "num_cases_decided", "num_removal_orders"]
    ],
    {
        "name": "county_rollup_within_state_total",
        "description": (
            "Published county custody = 'all' cases never sum to more than the "
            "state annual total (every Georgia case has a county of record, so "
            "only suppression makes the rollup smaller)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, "
            "SUM(CASE WHEN county_fips IS NOT NULL AND custody = 'all' "
            "THEN num_cases END) AS county_sum, "
            "MAX(CASE WHEN county_fips IS NULL AND month = 'all' AND "
            "demographic = 'all' AND custody = 'all' AND in_absentia = 'all' AND "
            "citizenship_country = 'all' THEN num_cases END) AS state_total "
            "FROM {object} GROUP BY year) "
            "WHERE county_sum IS NOT NULL AND state_total IS NOT NULL "
            "AND county_sum > state_total"
        ),
        "mustBe": 0,
    },
    # --- Same-row invariants of the case metrics.
    {
        "name": "decided_within_cases",
        "description": (
            "num_cases_decided is the subset of num_cases with a recorded outcome, "
            "so it never exceeds num_cases (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_cases_decided IS NOT NULL "
            "AND num_cases IS NOT NULL AND num_cases_decided > num_cases"
        ),
        "mustBe": 0,
    },
    {
        "name": "removal_orders_within_decided",
        "description": (
            "num_removal_orders is the subset of decided cases ordered removed, so "
            "it never exceeds num_cases_decided (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_removal_orders IS NOT NULL "
            "AND num_cases_decided IS NOT NULL "
            "AND num_removal_orders > num_cases_decided"
        ),
        "mustBe": 0,
    },
    {
        "name": "removal_orders_within_cases",
        "description": (
            "num_removal_orders never exceeds num_cases, checked directly because "
            "county suppression can withhold num_cases_decided while both others "
            "are published (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_removal_orders IS NOT NULL "
            "AND num_cases IS NOT NULL AND num_removal_orders > num_cases"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_reconciles_with_components",
        "description": (
            "removal_order_rate equals num_removal_orders / num_cases_decided "
            "wherever all three are published (tolerance 1e-6)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE removal_order_rate IS NOT NULL "
            "AND num_removal_orders IS NOT NULL AND num_cases_decided IS NOT NULL "
            "AND num_cases_decided > 0 AND ABS(removal_order_rate - "
            "CAST(num_removal_orders AS DOUBLE) / num_cases_decided) > 0.000001"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_null_iff_no_decided",
        "description": (
            "Co-null rule on state rows (where counts are complete): "
            "removal_order_rate is NULL exactly when num_cases_decided is 0 - a "
            "rate exists iff at least one case in the cell has been decided."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND ("
            "(removal_order_rate IS NULL AND num_cases_decided > 0) OR "
            "(removal_order_rate IS NOT NULL AND num_cases_decided = 0))"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rate_null_when_components_withheld",
        "description": (
            "Dependents rule: on county rows the rate is NULL whenever either "
            "component count is withheld."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL "
            "AND removal_order_rate IS NOT NULL AND ("
            "num_removal_orders IS NULL OR num_cases_decided IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_days_non_negative",
        "description": (
            "avg_days_to_decision (no unit - days) is never negative; negative "
            "source durations are NULLed under §4b before aggregation."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_days_to_decision IS NOT NULL "
            "AND avg_days_to_decision < 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_days_within_coverage_window",
        "description": (
            "No case filed inside the window can take longer than the window "
            f"({COVERAGE_DAYS} days) to decide, so neither can an average; the §4b "
            "guard NULLs longer source values before aggregation."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_days_to_decision IS NOT NULL "
            f"AND avg_days_to_decision > {COVERAGE_DAYS}"
        ),
        "mustBe": 0,
    },
    {
        "name": "avg_days_null_iff_decided_below_5",
        "description": (
            "Co-null rule on state rows (where counts are complete): "
            "avg_days_to_decision is NULL exactly when num_cases_decided is "
            "below 5 - nothing to average, or an average over one to four "
            "people (their own case durations), withheld at every grain. Holds "
            "because no cell's decided cases all carry a §4b-masked duration "
            "(measured at build time)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND ("
            "(avg_days_to_decision IS NULL AND num_cases_decided >= 5) OR "
            "(avg_days_to_decision IS NOT NULL AND num_cases_decided < 5))"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_avg_days_null_when_decided_withheld",
        "description": (
            "Dependents rule: on county rows the average is NULL whenever "
            "num_cases_decided (the count it is taken over) is withheld."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL "
            "AND avg_days_to_decision IS NOT NULL AND num_cases_decided IS NULL"
        ),
        "mustBe": 0,
    },
]


# =============================================================================
# 5. Contract prose
# =============================================================================

# Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level.
COUNTY_NULL_MEANING = (
    "withheld: fewer than 5, including zero - county rows only; state rows are complete"
)

CONTRACT_COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2023,
        "description": (
            "Calendar year the case was FILED - the date of the Notice to Appear "
            "(nta_date) that opened it - NOT the year it was decided and NOT the "
            "federal fiscal year EOIR reports by. 1997 covers October-December "
            "only; 2026 runs through 1 August. Recent filing years mix decided "
            "and still-pending cases."
        ),
    },
    {
        "name": "month",
        "type": "string",
        "nullable": False,
        "validValues": MONTH_TOKENS,
        "example": "all",
        "short_description": (
            "Calendar month the case was filed, or 'all' for the year."
        ),
        "description": (
            "Calendar month of the Notice to Appear, '01'-'12', or 'all' for the "
            "calendar-year total. County rows carry 'all' only (monthly counts "
            "are published at state grain)."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13135",
        "description": (
            "5-digit FIPS of the county of the respondent's ADDRESS OF RECORD, "
            "as the Deportation Data Project derived it from the ZIP code on "
            "the case. For a detained respondent that address is the detention "
            "center: Stewart (13259, Stewart Detention Center), Charlton "
            "(13049, the Folkston processing centers) and Irwin (13155) hold "
            "almost entirely detained cases and are NOT places those "
            "respondents live - filter custody = 'never_detained' for a "
            "residence-like reading. NULL on state rows."
        ),
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": DEMOGRAPHIC_VALUES,
        "example": "all",
        "description": (
            "EOIR's recorded sex of the respondent (agency-recorded, not "
            "self-reported): 'male', 'female', or 'all'. Missing on a large "
            "share of cases, which count toward 'all' only, so male + female "
            "is well below 'all'. County rows carry 'all' only."
        ),
    },
    {
        "name": "custody",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + CUSTODY_VALUES,
        "example": "never_detained",
        "short_description": "Custody status over the life of the case.",
        "description": (
            "EOIR's custody status for the case: 'detained_throughout', "
            "'released' (detained at some point, then released), "
            "'never_detained', or 'all' = total. Broken out at BOTH grains - "
            "the one categorical published at county grain - because a "
            "detained respondent's county of record is the detention center's "
            "county. The 3 Georgia cases with no recorded status count toward "
            "the state 'all' rows only. At county grain the 'all' total is "
            "withheld whenever any custody part is withheld, so a published "
            "county total always equals the sum of its published parts and a "
            "withheld total says nothing about the parts; the parts "
            "themselves are withheld only when below 5."
        ),
    },
    {
        "name": "in_absentia",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + IN_ABSENTIA_VALUES,
        "example": "no",
        "short_description": "Whether the latest proceeding was heard in absentia.",
        "description": (
            "'yes' if the case's most recent proceeding was heard in absentia "
            "(the respondent did not appear), 'no' otherwise, 'all' = total. "
            "The source flag has no missing values, so yes + no equals all. "
            "County rows carry 'all' only."
        ),
    },
    {
        "name": "citizenship_country",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + CITIZENSHIP_VALUES,
        "example": "mexico",
        "short_description": "Nationality (22 named countries, else 'other').",
        "description": (
            "The respondent's nationality as EOIR records it (the source field "
            "is `nationality`; the gold column keeps the sub_topic's shared "
            "name so the ICE and EOIR topics agree), mapped to the shared "
            "vocabulary: the 22 countries most frequent among Georgia records "
            "across the ICE and EOIR sources, 'other' for every other country, "
            "'unknown' for stateless / unknown / missing; 'all' = total. "
            "Published at state grain only - county rows carry 'all'."
        ),
    },
    {
        "name": "num_cases",
        "type": "int64",
        "unit": "count",
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 61971,
        "short_description": "Immigration-court cases filed in the cell.",
        "description": (
            "Number of immigration-court cases (one row per case in the "
            "source, unique case id) whose Notice to Appear falls in the "
            "cell's month/year and whose address of record is in Georgia (or "
            "the county). Includes cases still pending. State rows are "
            "complete (a 0 is a real zero); county counts below 5, zero "
            "included, are withheld as NULL."
        ),
    },
    {
        "name": "num_cases_decided",
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "null_meaning": COUNTY_NULL_MEANING,
        "example": 31082,
        "short_description": (
            "Cases in the cell with a recorded outcome by 1 August 2026."
        ),
        "description": (
            "Cases in the cell with a recorded case_outcome (equivalently, an "
            "immigration-judge or BIA completion date) by the coverage end "
            "(2026-08-01) - the denominator of removal_order_rate. "
            "avg_days_to_decision is taken over the decided cases with a VALID "
            "duration, so its effective N can be slightly smaller: four Georgia "
            "cases with an impossible negative duration are masked (§4b) but "
            "still count as decided. num_cases - num_cases_decided is the "
            "number still pending; recent filing years have many. "
            "County counts below 5, zero included, are withheld as NULL."
        ),
    },
    {
        "name": "num_removal_orders",
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "null_meaning": (
            "withheld: fewer than 5 including zero, OR the non-removal remainder "
            "(decided minus removal orders) was 1-4 - county rows only; state "
            "rows are complete"
        ),
        "example": 20105,
        "short_description": "Decided cases that ended in a removal order.",
        "description": (
            "Decided cases whose outcome is a removal order: 'Remove', "
            "'Remove-INA Withholding Granted', 'Remove-CAT Withholding Granted' "
            "or 'Remove-CAT Deferral Granted'. The withholding / deferral "
            "variants are removal orders whose execution to a particular "
            "country is barred; the respondent is still ordered removed. "
            "Voluntary departure, termination, dismissal, relief and "
            "administrative closure are NOT removal orders. County counts "
            "below 5, zero included, are withheld, plus complementary "
            "suppression when the non-removal remainder would be below 5."
        ),
    },
    {
        "name": "removal_order_rate",
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "null_meaning": (
            "state rows: no case in the cell has been decided yet "
            "(num_cases_decided = 0); county rows: withheld because a component "
            "count was withheld"
        ),
        "example": 0.6468,
        "short_description": "Share of decided cases that ended in a removal order",
        "description": (
            "num_removal_orders / num_cases_decided (0-1): the share of the "
            "cell's DECIDED cases that ended in a removal order. Pending cases "
            "are excluded, so for recent filing years the rate is over the "
            "early-resolving subset and will drift as pending cases resolve. "
            "NULL where no case has been decided or, on county rows, where a "
            "component is withheld."
        ),
    },
    {
        "name": "avg_days_to_decision",
        "type": "float64",
        "null_meaning": (
            "fewer than 5 decided cases in the cell (including none) - an "
            "average over one to four people is withheld at every grain; on "
            "county rows also whenever num_cases_decided is withheld"
        ),
        "example": 557.5,
        "short_description": (
            "Average days from filing to decision, decided cases only."
        ),
        "description": (
            "Mean nta_date_to_ij_or_bia_completion_date_last_days - days from "
            "the Notice to Appear to the latest immigration-judge or BIA "
            "completion - over the cell's DECIDED cases, published only where "
            "at least 5 cases have been decided (an average over fewer is "
            "those people's own durations). Right-censored: "
            "pending cases contribute nothing, so recent filing years average "
            "only their fastest-resolving cases and look fast. No unit (days). "
            "§4b: a negative duration (a decision dated before its filing; 4 "
            "Georgia cases, -70 to -1 days) or one longer than the coverage "
            f"window ({COVERAGE_DAYS} days; none) is NULLed before averaging - "
            "the case still counts as decided but contributes no duration."
        ),
    },
]


def _limitations(s: dict) -> str:
    return (
        "GEOGRAPHY IS THE ADDRESS OF RECORD, AND FOR DETAINED RESPONDENTS THAT "
        "IS THE DETENTION CENTER. `county_fips` is the county the Deportation "
        "Data Project derived from the ZIP code on the case; a detained "
        "respondent's address of record is the facility holding them. Stewart "
        f"County's rows are {s['stewart_share']:.1%} custody = "
        "'detained_throughout' (Stewart Detention Center, Lumpkin), Charlton's "
        f"{s['charlton_share']:.1%} (the Folkston processing centers) and Irwin's "
        f"{s['irwin_share']:.1%} (Irwin County Detention Center) - these are not "
        "places those respondents live (Stewart County has under 6,000 "
        "residents). Use custody = 'never_detained' for a residence-like county "
        "map, and never read the custody = 'all' row of a facility county as "
        "residents; Fulton's 'all' row also mixes the Atlanta detention "
        "population with residents. "
        "`year` is the calendar year the case was FILED (the Notice to Appear "
        "date), not the year it was decided: recent filing years mix decided "
        f"and pending cases ({s['pending_share_last_year']:.0%} of "
        f"{s['last_year']} filings and {s['pending_share']:.0%} of all Georgia "
        "filings in the window were still pending on 2026-08-01). "
        "`removal_order_rate` is over DECIDED cases only and will drift as "
        "pending cases resolve, and `avg_days_to_decision` is right-censored - "
        "only finished cases count, so the most recent years look fast; an "
        "apparent speed-up near the end of the window is a censoring artifact "
        "before it is a change in practice. "
        "Calendar years, not federal fiscal years: figures here will NOT match "
        "EOIR's own or DDP's published FY totals (federal FY runs October 1 - "
        "September 30). Coverage is the release window 1997-10-01 through "
        "2026-08-01: calendar 1997 is October-December only and 2026 stops on "
        "1 August, so both end years are partial and a year-over-year chart "
        f"dips at both ends. {s['coverage_dropped']:,} Georgia case(s) fell "
        "outside the window. "
        "The 29-year span is not a uniform series: filings swing from a 2020 "
        "trough (court closures) to a 2023 peak; EOIR's recording practice "
        "changed over the period and several fields are sparse in the early "
        "years; and the 2019-2026 surge is dominated by never-detained "
        "respondents whose cases are largely still open. "
        "Disclosure control (the platform's own rule; the source has none): "
        "county rows are annual (`month` is published at state grain only) with "
        "`demographic`, `in_absentia` and `citizenship_country` pinned to `all` "
        "and only `custody` broken out, on a complete 159-county x 30-year x "
        "4-custody-value grid; any county count below 5 - ZERO INCLUDED - is "
        "withheld as NULL, with complementary suppression: across the custody "
        "partition the county `all` TOTAL is withheld whenever any custody "
        "part is withheld, so a published county total always equals the sum "
        "of its published parts and a withheld total reveals nothing about "
        "them (a facility county can show its never_detained residents while "
        "its misleading total is blank); across counties "
        "within a year; and of the removal count when the non-removal "
        "remainder would be 1-4. The still-pending remainder "
        "num_cases - num_cases_decided is NOT treated as a disclosive "
        "complement (a pending count is a property of the docket, not of a "
        "person; the same decision as the detention topics). A county NULL "
        "therefore means 'fewer than five, possibly none', never a real zero; "
        "state rows are complete and a state 0 is a real zero. "
        "avg_days_to_decision is additionally withheld, at EVERY grain, "
        "wherever fewer than 5 cases in the cell have been decided - an "
        "average over one to four people is those people's own durations. "
        f"The {s['county_no_custody_excluded']:,} Georgia cases with no "
        "recorded custody status are counted in state rows only, so every "
        "county `all` total is exactly the sum of its custody parts. "
        f"{s['county_all_published']:,} of {s['county_year_cells']:,} county-year "
        f"custody = 'all' cells and {s['county_nd_published']:,} custody = "
        "'never_detained' cells publish num_cases. "
        "`demographic` is EOIR's recorded sex (agency-recorded, not "
        f"self-reported), missing on {s['null_sex_share']:.1%} of Georgia cases, "
        "which count toward `all` only, so male + female is well below `all` - "
        "and the gap is an ERA effect, not random: sex is recorded on "
        f"{s['sex_share_through_2012']:.0%} of cases filed through 2012, "
        f"{s['sex_share_2013_2015']:.0%} of 2013-2015 filings and "
        f"{s['sex_share_from_2016']:.0%} from 2016 on, so a male/female series "
        "is only meaningful from about 2016. "
        f"{s['withholding_only_cases']:,} Georgia cases are 'Withholding Only' "
        "proceedings (case_type), which decide relief on an existing removal "
        "order and therefore can never produce a new removal order; they are "
        "counted in num_cases and num_cases_decided (their outcomes are "
        "'Deny' / 'Grant' rather than 'Remove'), which lowers "
        "removal_order_rate very slightly. "
        "`citizenship_country` is EOIR's `nationality` field mapped onto the "
        "sub_topic's shared 22-country vocabulary (the gold column keeps the "
        f"shared name so the ICE and EOIR topics agree); {s['other_share']:.1%} "
        "of Georgia cases fall in `other`. "
        "Removal orders include the INA-withholding, CAT-withholding and "
        "CAT-deferral variants of `Remove`: each is a removal order whose "
        "execution to a particular country is barred, and the respondent is "
        "still ordered removed. Voluntary departure, termination, dismissal, "
        "relief granted and administrative closure are decided but not removal "
        f"orders. Overall, {s['removal_rate']:.1%} of decided Georgia cases in "
        "the window ended in a removal order. "
        "Judge, court, hearing-location and place fields are never published: "
        "EOIR names individual immigration judges, and outcome rates by named "
        "judge would be a statement about a person, not about Georgia. "
        "This topic is family 1 of the four measure families in the EOIR case "
        "database; representation (`eoir_representation`), bond decisions "
        "(`eoir_bond_decisions`) and relief applications "
        "(`eoir_asylum_decisions`) are separate topics built on the same source. "
        "NOT THE SAME COUNT AS `ice_removals`: num_removal_orders counts "
        "removal ORDERS an immigration judge issued, while the sibling topic "
        "`ice_removals` counts deportations ICE carried out. The two do not "
        "reconcile at state level and neither checks the other. An order may "
        "never be executed (an in absentia order against someone not in "
        "custody, for example); many ICE removals never pass through "
        "immigration court (reinstated prior orders, expedited removal); "
        "`year` here is the filing year, there the departure year; and Georgia "
        "here is the address of record (the detention center for detained "
        "respondents, including people arrested in other states), there the "
        "state where the originating arrest was recorded."
    )


# =============================================================================
# 6. Bronze reading and case preparation
# =============================================================================


def read_georgia_cases(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Scan the national parquet once; return the projected Georgia rows.

    Two plans share one scan via ``collect_all``: a whole-file row count for
    ``record_file`` and the Georgia slice with the ``state_fips_code == '13'``
    filter and the column projection pushed into the parquet reader - the
    462 MB file is never materialised whole. A parquet read cannot drop rows
    the way a CSV parser can, so the read-loss ledger entry is a zero-loss
    record of the whole-file count.
    """
    match = BRONZE_FILE_RE.match(path.name)
    if match is None:
        raise ValueError(f"unexpected bronze file name: {path.name}")
    release = match["release"]

    # DDP writes the parquet from R; polars warns once per scan that the
    # `arrow.r.vctrs` extension type is unregistered and loads the storage
    # type, which is exactly what is wanted - suppress that one warning here.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=r"Extension type 'arrow\.r\.vctrs'")
        lf = pl.scan_parquet(path)
        schema = lf.collect_schema()
    needed = SOURCE_COLUMNS + [SRC_STATE_FIPS]
    missing = [c for c in needed if c not in schema.names()]
    if missing:
        raise ValueError(f"{path.name}: missing expected bronze column(s) {missing}")
    for col in (SRC_STATE_FIPS, SRC_COUNTY_FIPS):
        if schema[col] != pl.Utf8:
            raise ValueError(
                f"{path.name}: {col} must arrive as Utf8 (zero-padded FIPS), got "
                f"{schema[col]}"
            )

    national_plan = lf.select(pl.len().alias("rows"))
    georgia_plan = lf.filter(pl.col(SRC_STATE_FIPS) == GEORGIA_STATE_FIPS).select(
        SOURCE_COLUMNS
    )
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=r"Extension type 'arrow\.r\.vctrs'")
        national, georgia = pl.collect_all([national_plan, georgia_plan])
    national_rows = int(national["rows"].item())
    RUN_STATS["national_rows"] = national_rows
    logger.info(
        f"{path.name}: {national_rows:,} national cases; Georgia filter "
        f"({SRC_STATE_FIPS} == {GEORGIA_STATE_FIPS!r}) kept {georgia.height:,}"
    )
    # The whole-file row count goes on the manifest (the file spans every
    # year, so it is keyed by the release's coverage-end year and stamped with
    # the release date as its era); per-year bronze counts are Georgia rows.
    manifest.record_file(
        path, int(release[:4]), f"ddp_release_{release}", national_rows, schema.names()
    )
    manifest.record_read_loss(int(release[:4]), path.name, national_rows, national_rows)
    return georgia


def _record_by_year(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """``record_bronze`` once per calendar year of the filing date (0 = unparsed)."""
    counts = (
        df.group_by(pl.col(SRC_NTA_DATE).dt.year().fill_null(0).alias("_y"))
        .len()
        .sort("_y")
    )
    for year, n in counts.iter_rows():
        manifest.record_bronze(int(year), int(n))


def prepare_cases(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia rows -> in-window cases with gold keys, the case id gone.

    Asserts the bronze doc's grain claims on the slice - ``idncase`` unique,
    ``county_fips_code`` populated and 5 characters, ``in_absentia`` never
    NULL, and the NULL sets of ``case_outcome`` and the completion date
    identical (so "decided" is well-defined) - records the per-year bronze
    counts BEFORE the coverage drop, filters to the window and derives
    `year` / `month` from the filing date.
    """
    ids = df[SRC_CASE_ID]
    if ids.null_count() or ids.n_unique() != df.height:
        raise ValueError(
            f"{SRC_CASE_ID} is not unique on the Georgia slice: {ids.n_unique():,} "
            f"distinct / {ids.null_count():,} null of {df.height:,} rows"
        )
    county = df[SRC_COUNTY_FIPS]
    if county.null_count() or (county.str.len_chars() != 5).any():
        raise ValueError(
            f"{SRC_COUNTY_FIPS}: {county.null_count():,} null / non-5-char codes on "
            "the Georgia slice - the bronze doc claims zero nulls"
        )
    if df[SRC_IN_ABSENTIA].null_count():
        raise ValueError(
            f"{SRC_IN_ABSENTIA} has {df[SRC_IN_ABSENTIA].null_count():,} NULLs on the "
            "Georgia slice; the yes/no partition would not be exhaustive"
        )
    outcome_null = df[SRC_OUTCOME].is_null()
    completion_null = df[SRC_COMPLETION_DATE].is_null()
    mismatch = int((outcome_null != completion_null).sum())
    if mismatch:
        raise ValueError(
            f"'decided' is ill-defined: {mismatch:,} Georgia cases have a "
            f"{SRC_OUTCOME} without a {SRC_COMPLETION_DATE} or vice versa"
        )
    logger.info(
        f"Grain assertions passed: {df.height:,} unique {SRC_CASE_ID}; "
        f"{county.n_unique()} distinct counties, no nulls; "
        f"{int(outcome_null.sum()):,} pending cases (outcome and completion date "
        "both NULL)"
    )

    df = df.drop(SRC_CASE_ID, SRC_COMPLETION_DATE)
    _record_by_year(df, manifest)
    before = df.height
    df = filter_to_coverage(df, SRC_NTA_DATE, EOIR_COVERAGE, manifest)
    RUN_STATS["coverage_dropped"] = before - df.height
    logger.info(
        f"Coverage window {EOIR_COVERAGE[0]} -> {EOIR_COVERAGE[1]}: kept {df.height:,} "
        f"of {before:,} Georgia cases ({before - df.height:,} dropped)"
    )
    return add_calendar_keys(df, SRC_NTA_DATE).rename({SRC_COUNTY_FIPS: "county_fips"})


def recode_categoricals(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Map the four categoricals + the outcome flags, and record each.

    ``replace_strict`` without a default raises on any raw label the map does
    not carry (a new EOIR label fails loudly here, before the manifest's
    unmapped guard would). NULL `sex` and NULL `custody` pass through as NULL
    so those cases count toward the `all` marginal only.
    """
    in_absentia = pl.col(SRC_IN_ABSENTIA).cast(pl.Utf8)
    outcome = pl.col(SRC_OUTCOME)
    out = df.with_columns(
        pl.col(SRC_SEX).replace_strict(GENDER_MAP, default=None).alias("demographic"),
        pl.col(SRC_CUSTODY).replace_strict(CUSTODY_MAP).alias("custody"),
        in_absentia.replace_strict(IN_ABSENTIA_MAP).alias("in_absentia"),
        citizenship_key_expr(SRC_NATIONALITY).alias("citizenship_country"),
        # The source columns share the gold names `custody` / `in_absentia`, so
        # the raw series are kept aside for the manifest before being overwritten.
        pl.col(SRC_CUSTODY).alias("_custody_raw"),
        in_absentia.alias("_in_absentia_raw"),
        outcome.is_not_null().alias("_decided"),
        outcome.is_in(list(REMOVAL_OUTCOMES)).fill_null(False).alias("_removal"),
        # The outcome classification as a pseudo-categorical for the manifest.
        pl.when(outcome.is_in(list(REMOVAL_OUTCOMES)))
        .then(pl.lit(OUTCOME_CLASS_REMOVAL))
        .when(outcome.is_not_null())
        .then(pl.lit(OUTCOME_CLASS_OTHER))
        .otherwise(None)
        .alias("_outcome_class"),
    )
    null_sex = int(df[SRC_SEX].null_count())
    null_custody = int(df[SRC_CUSTODY].null_count())
    RUN_STATS["null_sex_share"] = null_sex / df.height if df.height else 0.0
    RUN_STATS["null_custody"] = null_custody
    # Sex is recorded almost only on recent filings; the eras go into
    # `limitations` (raised by the Claude review).
    sex_present = pl.col(SRC_SEX).is_not_null()

    def _share(mask: pl.Expr) -> float:
        part = df.filter(mask)
        return float(part.select(sex_present.mean()).item()) if part.height else 0.0

    RUN_STATS["sex_share_through_2012"] = _share(pl.col("year") <= 2012)
    RUN_STATS["sex_share_2013_2015"] = _share(pl.col("year").is_between(2013, 2015))
    RUN_STATS["sex_share_from_2016"] = _share(pl.col("year") >= 2016)
    RUN_STATS["withholding_only_cases"] = int(
        (df[SRC_CASE_TYPE] == "Withholding Only").sum()
    )
    logger.info(
        f"NULL routes (count toward `all` only): {null_sex:,} cases with no sex "
        f"({RUN_STATS['null_sex_share']:.1%}); {null_custody:,} with no custody status"
    )
    # The effective maps name where every raw value lands; a NULL produces no
    # part row, only the `all` total, so the gold series is recorded as `all`.
    manifest.record_categorical(
        "demographic",
        GENDER_MAP,
        bronze_series=out[SRC_SEX],
        gold_series=out["demographic"].fill_null(ALL),
    )
    manifest.record_categorical(
        "custody",
        CUSTODY_MAP,
        bronze_series=out["_custody_raw"],
        gold_series=out["custody"].fill_null(ALL),
    )
    manifest.record_categorical(
        "in_absentia", IN_ABSENTIA_MAP, out["_in_absentia_raw"], out["in_absentia"]
    )
    manifest.record_categorical(
        "citizenship_country",
        effective_map(out[SRC_NATIONALITY], citizenship_key_expr(SRC_NATIONALITY)),
        out[SRC_NATIONALITY],
        out["citizenship_country"],
    )
    # Every observed outcome label -> removal_order / other_completion, so the
    # numerator's definition is auditable label by label.
    observed = out[SRC_OUTCOME].drop_nulls().unique().sort().to_list()
    manifest.record_categorical(
        "case_outcome_class",
        {
            label: (
                OUTCOME_CLASS_REMOVAL
                if label in REMOVAL_OUTCOMES
                else OUTCOME_CLASS_OTHER
            )
            for label in observed
        },
        out[SRC_OUTCOME],
        out["_outcome_class"],
    )
    unseen = sorted(REMOVAL_OUTCOMES - set(observed))
    if unseen:
        logger.info(f"Removal-order labels not observed in Georgia: {unseen}")
    return out.drop("_custody_raw", "_in_absentia_raw", "_outcome_class")


# =============================================================================
# 7. §4b mask (applied to the case rows the average is taken over)
# =============================================================================


def _null_impossible_durations(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL the filing-to-decision duration outside [0, coverage window]; keep the case.

    A negative duration is a decision dated before its own filing; a duration
    longer than the window cannot belong to a case filed inside it. Both are
    impossible on the metric's scale (§4b), so the value is NULLed - the case
    still counts in num_cases / num_cases_decided / num_removal_orders, it
    just contributes no duration to the average.
    """
    days = pl.col(SRC_DAYS)
    hit = days.is_not_null() & ((days < 0) | (days > COVERAGE_DAYS))
    n = int(df.select(hit.sum()).item())
    RUN_STATS["masked_days"] = n
    if n:
        years = sorted(int(y) for y in df.filter(hit)["year"].unique().to_list())
        sample = df.filter(hit)[SRC_DAYS].head(5).to_list()
        manifest.record_masked(
            "avg_days_to_decision",
            n,
            f"{SRC_DAYS} negative or above the {COVERAGE_DAYS}-day coverage window "
            "(a decision before its filing, or longer than the window, is "
            "impossible) - NULLed before averaging; the case still counts as decided",
            years=years,
        )
        logger.warning(
            f"§4b {SRC_DAYS}: {n:,} impossible value(s) NULLed in years {years} "
            f"(e.g. {sample})"
        )
        df = df.with_columns(pl.when(hit).then(None).otherwise(days).alias(SRC_DAYS))
    logger.info(
        f"§4b {SRC_DAYS}: {n:,} masked; in-window min {df[SRC_DAYS].min()}, max "
        f"{df[SRC_DAYS].max()} days"
    )
    return df.with_columns(pl.col(SRC_DAYS).cast(pl.Float64).alias("_days"))


# =============================================================================
# 8. Gold grains
# =============================================================================


def _with_derived_metrics(df: pl.DataFrame) -> pl.DataFrame:
    """Rate = removal / decided (NULL when nothing decided); average = sum / N."""
    return df.with_columns(
        pl.when(pl.col("num_cases_decided") > 0)
        .then(pl.col("num_removal_orders") / pl.col("num_cases_decided"))
        .otherwise(None)
        .cast(pl.Float64)
        .alias("removal_order_rate"),
        pl.when(pl.col("_n_days") > 0)
        .then(pl.col("_sum_days") / pl.col("_n_days"))
        .otherwise(None)
        .cast(pl.Float64)
        .alias("avg_days_to_decision"),
    ).drop(SUM_COLUMNS)


def build_state_rows(cases: pl.DataFrame) -> pl.DataFrame:
    """Full cross product year x month x demographic x categoricals, zero-filled."""
    cube = cube_aggregate(cases, ["year"], STATE_CUBE_COLUMNS, CUBE_AGGS)
    grid = complete_grid(state_time_frame(EOIR_COVERAGE), STATE_GRID_VALUES)
    filled = fill_grid(grid, cube, GRID_KEYS, zero_cols=COUNT_COLUMNS + SUM_COLUMNS)
    # The iff checks on the averages assume no cell's decided cases are ALL
    # §4b-masked; verify rather than let the contract check be the first sign.
    all_masked = int(
        filled.select(
            ((pl.col("num_cases_decided") > 0) & (pl.col("_n_days") == 0)).sum()
        ).item()
    )
    logger.info(
        f"State grain: {filled.height:,} grid rows from {cube.height:,} cube cells; "
        f"{all_masked} cell(s) with decided cases but no timed duration"
    )
    RUN_STATS["state_cells_all_masked"] = all_masked
    return _with_derived_metrics(filled).with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def build_county_rows(cases: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """year x county_fips x custody annual totals on the complete 159-county grid.

    `custody` is cubed (so the `all` marginal and each part are both emitted)
    and every other categorical is pinned to `all`. The handful of cases with
    NO recorded custody (3 in Georgia) are excluded from the COUNTY rows so
    that a county's `all` total is exactly the sum of its custody parts —
    otherwise the disclosure helper's residual rule (total − published parts)
    cannot tell a withheld part from an unpartitioned case, and one such case
    leaked as a residual of 1 (Gwinnett 2024; raised by the Claude review).
    They still count toward the state `all` rows. Raw values - the disclosure
    rule runs on the combined frame in main().
    """
    with_custody = cases.filter(pl.col("custody").is_not_null())
    n_no_custody = cases.height - with_custody.height
    RUN_STATS["county_no_custody_excluded"] = n_no_custody
    if n_no_custody:
        logger.info(
            f"County rows: {n_no_custody:,} case(s) with no recorded custody are "
            "counted in state rows only (county `all` = exact sum of custody parts)"
        )
    agg = cube_aggregate(
        with_custody, ["year", "county_fips"], ["custody"], CUBE_AGGS
    ).with_columns(
        [pl.lit(ALL).alias(c) for c in ["month"] + CATEGORICALS if c != "custody"]
    )
    grid = complete_grid(
        county_time_frame(EOIR_COVERAGE),
        COUNTY_GRID_VALUES,
        county_fips=georgia_county_fips(),
    )
    filled = fill_grid(
        grid,
        agg,
        ["year", "month", "county_fips"] + CATEGORICALS,
        zero_cols=COUNT_COLUMNS + SUM_COLUMNS,
    )
    # Belt and braces for the domain's "no average over fewer than 5 people"
    # rule: the helper keys the average on num_cases_decided, but its true N is
    # the timed count, which the §4b mask can shrink. NULL the average (by
    # zeroing its N) where the timed N is 1-4 under a publishable decided count.
    thin = (
        (pl.col("num_cases_decided") >= MIN_CELL_SIZE)
        & (pl.col("_n_days") > 0)
        & (pl.col("_n_days") < MIN_CELL_SIZE)
    )
    n_thin = int(filled.select(thin.sum()).item())
    if n_thin:
        manifest.record_masked(
            "avg_days_to_decision",
            n_thin,
            f"county cell: fewer than {MIN_CELL_SIZE} timed decided cases under a "
            "published decided count (§4b-masked durations) - average withheld",
            years=sorted(int(y) for y in filled.filter(thin)["year"].unique()),
        )
        filled = filled.with_columns(
            pl.when(thin).then(0).otherwise(pl.col("_n_days")).alias("_n_days")
        )
    logger.info(
        f"County grain: {filled.height:,} grid rows ({agg.height:,} "
        f"county-year-custody cells with cases, {cases.height:,} cases placed); "
        f"{n_thin} thin-N averages withheld"
    )
    return _with_derived_metrics(filled).with_columns(
        pl.lit("county").alias("detail_level")
    )


# =============================================================================
# 9. main()
# =============================================================================


def _facility_shares(cases: pl.DataFrame) -> None:
    """Detained share of each facility county's cases (quoted in `limitations`)."""
    shares = (
        cases.filter(pl.col("county_fips").is_in(list(FACILITY_COUNTIES.values())))
        .group_by("county_fips")
        .agg(
            pl.len().alias("n"),
            (pl.col("custody") == "detained_throughout").sum().alias("detained"),
        )
    )
    lookup = {r["county_fips"]: r for r in shares.to_dicts()}
    for name, fips in FACILITY_COUNTIES.items():
        row = lookup.get(fips, {"n": 0, "detained": 0})
        share = row["detained"] / row["n"] if row["n"] else 0.0
        RUN_STATS[f"{name}_share"] = share
        logger.info(
            f"{name.title()} County ({fips}): {row['n']:,} cases, {row['detained']:,} "
            f"detained throughout ({share:.1%})"
        )


def _case_stats(cases: pl.DataFrame) -> None:
    """Decided / removal / pending figures for the log and `limitations`."""
    total = cases.height
    decided = int(cases["_decided"].sum())
    removal = int(cases["_removal"].sum())
    last_year = int(cases["year"].max())
    last = cases.filter(pl.col("year") == last_year)["_decided"]
    other = int((cases["citizenship_country"] == "other").sum())
    RUN_STATS.update(
        {
            "cases": total,
            "decided": decided,
            "removal": removal,
            "removal_rate": removal / decided if decided else 0.0,
            "pending_share": 1 - (decided / total if total else 0.0),
            "pending_share_last_year": 1 - (float(last.mean() or 0.0)),
            "last_year": last_year,
            "other_share": other / total if total else 0.0,
        }
    )
    logger.info(
        f"Georgia cases counted: {total:,}; decided {decided:,} "
        f"({RUN_STATS['pending_share']:.1%} pending); removal orders {removal:,} "
        f"({RUN_STATS['removal_rate']:.1%} of decided); {last_year}: "
        f"{RUN_STATS['pending_share_last_year']:.1%} pending"
    )


def _county_publication_tally(combined: pl.DataFrame) -> None:
    """How many county-year `all` and `never_detained` cells publish num_cases."""
    county = combined.filter(pl.col("detail_level") == "county")
    cells = int(county.filter(pl.col("custody") == ALL).height)
    pub_all = int(
        county.filter(
            (pl.col("custody") == ALL) & pl.col("num_cases").is_not_null()
        ).height
    )
    pub_nd = int(
        county.filter(
            (pl.col("custody") == "never_detained") & pl.col("num_cases").is_not_null()
        ).height
    )
    RUN_STATS.update(
        {
            "county_year_cells": cells,
            "county_all_published": pub_all,
            "county_nd_published": pub_nd,
        }
    )
    logger.info(
        f"County publication: {pub_all:,} of {cells:,} county-year custody='all' cells "
        f"publish num_cases; {pub_nd:,} custody='never_detained' cells publish"
    )


def emit_contract() -> None:
    """Emit the ODCS contract; the prose figures come from this run (RUN_STATS)."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Immigration-court cases with a Georgia address of record, filed "
            "October 1997 through 1 August 2026, from the case database the "
            "Executive Office for Immigration Review posts monthly and the "
            "Deportation Data Project processes to one row per case. Counts of "
            "cases filed, cases decided, and decided cases that ended in a removal "
            "order, the share of decided cases ordered removed, and the average "
            "days from filing to decision, by calendar month of filing, EOIR's "
            "recorded sex, custody status, whether the latest hearing was in "
            "absentia, and nationality at state level; annual totals by county "
            "of record and custody status. The county of record of a detained "
            "respondent is the detention center's county."
        ),
        title="Immigration Court Case Outcomes in Georgia",
        summary=(
            "Immigration-court cases filed by Georgia respondents each month, how "
            "many ended in a removal order, and how long decisions took; annual "
            "county totals by custody status."
        ),
        columns=CONTRACT_COLUMNS,
        source=(
            "Executive Office for Immigration Review — Case database (posted "
            "monthly to EOIR's FOIA Library), processed by the Deportation Data "
            "Project (CC-0)"
        ),
        source_url="https://deportationdata.org/data/processed/eoir.html",
        update_frequency="monthly",
        year_range=(EOIR_COVERAGE[0].year, EOIR_COVERAGE[1].year),
        limitations=_limitations(RUN_STATS),
        quality_checks=QUALITY_CHECKS,
        suppressed_to_null=True,
        # Every published 0 is real: county 0-4 are NULLed (domain doc).
        zero_is_real=True,
        default_detail="states",
        search_aliases={
            "en": [
                "immigration judge",
                "EOIR",
                "removal proceedings",
                "deportation orders",
                "ordered deported",
                "in absentia",
                "immigrant court cases",
                "migrant court cases",
                "case processing time",
            ],
            "es": [
                "juez de inmigración",
                "tribunal de inmigración",
                "audiencias de migrantes",
                "procedimientos de deportación",
                "órdenes de deportación",
                "deportaciones ordenadas",
                "órdenes en ausencia",
                "casos de inmigrantes",
                "tiempo de resolución",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. One lazy scan of the release; the Georgia slice, projected.
    paths = sorted(
        p for p in BRONZE_DIR.glob("*.parquet") if BRONZE_FILE_RE.match(p.name)
    )
    if len(paths) != 1:
        raise RuntimeError(
            f"expected exactly one {BRONZE_TOPIC} parquet in {BRONZE_DIR}, "
            f"found {paths}"
        )
    cases = read_georgia_cases(paths[0], manifest)

    # 2. Grain assertions, bronze counts, coverage window, calendar keys.
    cases = prepare_cases(cases, manifest)

    # 3. Categoricals, the §4b mask on the case-level duration, run figures.
    cases = recode_categoricals(cases, manifest)
    cases = _null_impossible_durations(cases, manifest)
    _facility_shares(cases)
    _case_stats(cases)

    # 4. Two grains, harmonized + combined; county disclosure control. The rate
    #    is (numerator, denominator) so the complement rule engages; the
    #    average is a dependent of the decided count; `custody` is the
    #    partition so rule 3 blanks a second part under a published total.
    state = build_state_rows(cases)
    county = build_county_rows(cases, manifest)
    combined = pl.concat(
        harmonize_columns([state, county], STANDARD_COLUMNS, TARGET_TYPES)
    )
    # Averages over fewer than five decided cases are withheld at EVERY grain
    # (they are those people's own case durations); then the county rule.
    combined, thin = null_thin_averages(
        combined, {"avg_days_to_decision": "num_cases_decided"}
    )
    for col, n in thin.items():
        manifest.record_masked(
            col, n, "average over fewer than 5 decided cases withheld (all grains)"
        )
    combined, suppression = suppress_county_cells(
        combined,
        count_cols=COUNT_COLUMNS,
        derived={
            "removal_order_rate": ("num_removal_orders", "num_cases_decided"),
            "avg_days_to_decision": (None, "num_cases_decided"),
        },
        partition_col="custody",
    )
    suppression.log()
    suppression.record(manifest)
    _county_publication_tally(combined)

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
        sort_col="num_cases",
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
    emit_contract()

    # 8. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    main()
