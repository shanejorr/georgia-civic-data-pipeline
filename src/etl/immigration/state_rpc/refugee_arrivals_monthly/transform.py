"""Transform RPC's monthly refugee arrivals for Georgia into gold.

Source: the U.S. Department of State Refugee Processing Center's "Refugee
Arrivals by State and Nationality" reports. The PDF-era reports (FY2021
onward) print each state x nationality row by month of admission (`Oct` ...
`Sep`). Bronze is SHARED with the sibling `refugee_arrivals`: the six PDFs
(FY2021-FY2025 year-end, FY2026 year-to-date through 2026-08-31) live in its
directory, and this topic's own bronze directory holds only its structure
doc, whose checksum table names those files by relative path.

Measure family (data-cleaning-standards §2a): ONE, and the SAME family as
`refugee_arrivals` - a refugee's arrival for resettlement. `num_arrivals`
(unit count; the topic IS the headcount) is the only metric. The topic is
split from its sibling for TIME BASIS, not family:

- `refugee_arrivals` keys `year` to the federal fiscal year (as RPC publishes
  it) and keeps its annual values. This domain's `month` pairs with a
  CALENDAR year (the enforcement topics, the MCP server instructions and the
  Data Talk planner all read `year` + `month` that way), so a fiscal month
  under a fiscal year would turn "October 2024" into October 2023 for any
  consumer applying the domain rule. Calendar months need their own table.
- Months exist only from FY2021; the annual series starts in FY2012.
- The served annual topic stays byte-identical.

Gold shape
----------
State rows only (`county_fips` NULL). `year` = CALENDAR year, `month` =
`"01"`-`"12"` for the month of admission, or `"all"` for the calendar-year
total (the sum of the months inside the coverage window; RPC publishes no
calendar totals). Coverage: 2020-10 through 2026-08, so calendar 2020 holds
October-December only and 2026 January-August only. `nationality` = the
sibling's tokens (`refugee_arrivals.transform.RAW_LABEL_MAP`) for every
nationality with a Georgia arrival in these reports, plus `all` (Georgia's
`Total` row; FY2025 prints none, so the sum of its nationality rows). The grid
is complete: every month in the window x every nationality, 0 where RPC
prints no arrival (blank cells and absent rows are zeros).

Where the numbers come from
---------------------------
The sibling's reader (`refugee_arrivals.transform.read_report`, via its
`_extract.py`) reads each PDF - text layer for FY2021/2023/2025/2026, OCR for
FY2022/2024 (sharing the sibling's OCR cache) - and applies the sibling's
gates: every report reconciles (each row's months sum to its total; state and
national totals add up), and its national total equals RPC's. One report per
fiscal year (`select_reports`: the latest period end wins; today a no-op) and
the pinned periods (`assert_expected_periods`). This transform adds the checks
the month grain needs, all hard failures:

- month placement, not just row totals: Georgia's nationality rows sum, month
  by month, to Georgia's `Total` row (every report but FY2025), and for the
  text-layer reports every state's rows sum, month by month, to the national
  `Grand Total` row;
- no Georgia row is a doubtful OCR read (one cannot be placed by month);
- Georgia's monthly totals equal `EXPECTED_GEORGIA_MONTHS` (structure doc);
- the fiscal-year sums of Georgia's months equal the sibling's published
  annual totals (`EXPECTED_GEORGIA_TOTALS`).

Dedup tie-break: the latest report of a fiscal year wins (`_report_as_of`),
the rule `select_reports` already applied; `deduplicate_by_levels` is a safety
net that must remove nothing (each calendar month comes from exactly one
fiscal-year report).

§4b: no masks. Every value is a non-negative integer count that reconciles.
No suppression: RPC publishes exact counts down to 1; the topic is listed in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` (state
rows only).

Quality checks authored (§15b): state rows only; the complete grid; month
`all` = sum of the months; nationality `all` = sum of the nationalities;
months only inside the coverage window; the fiscal-year sums of the months
equal RPC's published Georgia totals; Georgia's monthly totals equal RPC's
printed months; no NULL.

Usage:
    uv run python -m src.etl.immigration.state_rpc.refugee_arrivals_monthly.transform
"""

from __future__ import annotations

import calendar
import logging
import shutil
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.immigration.state_rpc.refugee_arrivals import _extract as ex
from src.etl.immigration.state_rpc.refugee_arrivals import transform as annual
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files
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

TOPIC = "refugee_arrivals_monthly"
SIBLING_TOPIC = annual.TOPIC
# Shared bronze: the PDF-era reports are archived in the sibling's directory.
BRONZE_DIR = annual.BRONZE_DIR
GOLD_DIR = Path("data/gold/immigration/refugee_arrivals_monthly")
BRONZE_EXTENSIONS = [".pdf"]  # the FY2012-FY2020 spreadsheets have no months
SOURCE_URL = annual.SOURCE_URL
TARGET_STATE = annual.TARGET_STATE
ALL = annual.ALL
TIE_BREAK = annual.TIE_BREAK

# Fiscal month -> (calendar-year offset from the fiscal year, calendar month).
# FY N runs from October of calendar year N-1 through September of N.
FISCAL_TO_CALENDAR: dict[str, tuple[int, str]] = {
    "Oct": (-1, "10"),
    "Nov": (-1, "11"),
    "Dec": (-1, "12"),
    "Jan": (0, "01"),
    "Feb": (0, "02"),
    "Mar": (0, "03"),
    "Apr": (0, "04"),
    "May": (0, "05"),
    "Jun": (0, "06"),
    "Jul": (0, "07"),
    "Aug": (0, "08"),
    "Sep": (0, "09"),
}
if tuple(FISCAL_TO_CALENDAR) != ex.MONTHS:
    raise RuntimeError("FISCAL_TO_CALENDAR must list the extractor's MONTHS")

# Georgia's monthly totals by fiscal year, in fiscal order Oct..Sep (the
# structure doc's table; FY2025 = the sum of its nationality rows; FY2026 is
# year to date and its Sep is outside the report). A new report or a revised
# month stops the run until it is read against the source.
# fmt: off
EXPECTED_GEORGIA_MONTHS: dict[int, tuple[int, ...]] = {
    2021: (0, 16, 11, 5, 13, 6, 7, 46, 65, 44, 34, 138),
    2022: (5, 73, 59, 38, 36, 87, 71, 71, 65, 94, 58, 161),
    2023: (85, 109, 119, 80, 80, 269, 191, 189, 262, 172, 240, 431),
    2024: (247, 320, 198, 278, 426, 267, 194, 263, 177, 215, 234, 408),
    2025: (307, 334, 440, 339, 0, 7, 0, 0, 0, 5, 0, 10),
    2026: (0, 0, 11, 26, 12, 29, 32, 14, 34, 46, 82),
}
# fmt: on

# =============================================================================
# 2. Output schema
# =============================================================================

KEY_METRIC = annual.KEY_METRIC  # num_arrivals
METRIC_COLUMNS = [KEY_METRIC]
STANDARD_COLUMNS = [
    "year",
    "month",
    "county_fips",
    "nationality",
    KEY_METRIC,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "month": pl.Utf8,
    "county_fips": pl.Utf8,
    "nationality": pl.Utf8,
    KEY_METRIC: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "month", "county_fips", "nationality"]
# Calendar order ('01'..'12'), as every immigration month topic lists them.
MONTH_TOKENS = sorted(m for _, m in FISCAL_TO_CALENDAR.values())

# =============================================================================
# 3. Reading and the month-grain checks
# =============================================================================


def read_reports(manifest: TransformManifest) -> list[ex.Report]:
    """The PDF-era reports through the sibling's reader and gates."""
    paths = list_bronze_files(BRONZE_DIR, extensions=BRONZE_EXTENSIONS)
    reports = annual.select_reports(
        [annual.read_report(p, manifest) for p in paths], manifest
    )
    annual.assert_expected_periods(reports)
    no_months = [r.path.name for r in reports if not r.month_columns]
    unknown = {
        r.path.name: sorted(set(r.month_columns) - set(FISCAL_TO_CALENDAR))
        for r in reports
        if set(r.month_columns) - set(FISCAL_TO_CALENDAR)
    }
    if no_months or unknown:
        raise ValueError(f"reports without month columns {no_months}; {unknown}")
    return sorted(reports, key=lambda r: r.fiscal_year)


def _month_sums(rows: list[ex.Row], months: list[str]) -> dict[str, int]:
    return {m: sum(r.values.get(m, 0) for r in rows) for m in months}


def check_national_months(report: ex.Report) -> dict | None:
    """Text-layer reports: the state rows sum to the national row, per month.

    This is what proves every cell sits under its own month nationally (a
    row total can reconcile with a cell under the wrong month). OCR reports
    are read only through Georgia's block, so they have no national check.
    """
    if not report.complete:
        return None
    national = next(r for r in report.rows if r.kind == "national")
    has_totals = any(r.kind == "state_total" for r in report.rows)
    parts = [
        r
        for r in report.rows
        if r.kind == ("state_total" if has_totals else "nationality")
    ]
    sums = _month_sums(parts, report.month_columns)
    off = {
        m: (s, national.values.get(m, 0))
        for m, s in sums.items()
        if s != national.values.get(m, 0)
    }
    if off:
        raise ValueError(f"{report.path.name}: states vs national by month: {off}")
    return {
        "compared": "state Total rows" if has_totals else "nationality rows",
        "months": len(sums),
    }


def georgia_months(report: ex.Report) -> tuple[pl.DataFrame, dict]:
    """Georgia's rows as (fiscal month, printed label, arrivals), checked.

    Each Georgia nationality row's months sum, month by month, to Georgia's
    `Total` row (when the report prints one); a doubtful OCR row stops the
    run, because its cells cannot be placed by month.
    """
    rows = [r for r in report.rows if r.state == TARGET_STATE]
    doubtful = [r.nationality for r in rows if r.status == "doubtful"]
    if doubtful:
        raise ValueError(f"{report.path.name}: doubtful Georgia rows {doubtful}")
    nat = [r for r in rows if r.kind == "nationality"]
    totals = [r for r in rows if r.kind == "state_total"]
    unreconciled = [r.nationality for r in rows if not r.reconciles()]
    if unreconciled or not nat or len(totals) > 1:
        raise ValueError(
            f"{report.path.name}: Georgia rows unreconciled {unreconciled} or "
            f"{len(totals)} total rows"
        )
    sums = _month_sums(nat, report.month_columns)
    if totals:
        printed = {m: totals[0].values.get(m, 0) for m in report.month_columns}
        if printed != sums:
            raise ValueError(
                f"{report.path.name}: Georgia rows vs Total by month: "
                f"{ {m: (sums[m], printed[m]) for m in sums if sums[m] != printed[m]} }"
            )
    records = [
        {"fiscal_month": m, "label_raw": r.nationality, "num": r.values.get(m, 0)}
        for r in nat
        for m in report.month_columns
    ]
    records += [
        {"fiscal_month": m, "label_raw": ex.TOTAL, "num": n} for m, n in sums.items()
    ]
    note = {
        "georgia_rows": len(nat),
        "georgia_total_row": bool(totals),
        "all_source": (
            "state Total row (= the rows' month sums, checked)"
            if totals
            else "sum of Georgia's nationality rows (no state Total row)"
        ),
        "month_columns": report.month_columns,
        "months_absent_from_report": [
            m for m in FISCAL_TO_CALENDAR if m not in report.month_columns
        ],
    }
    df = pl.DataFrame(
        records,
        schema={"fiscal_month": pl.Utf8, "label_raw": pl.Utf8, "num": pl.Int64},
    ).with_columns(
        pl.lit(report.fiscal_year, dtype=pl.Int32).alias("fiscal_year"),
        pl.lit(int(report.period_end.strftime("%Y%m%d")), dtype=pl.Int64).alias(
            TIE_BREAK
        ),
    )
    return df, note


def assert_expected_months(cells: pl.DataFrame) -> None:
    """Georgia's monthly totals = the pins; their FY sums = RPC's annual totals."""
    totals = cells.filter(pl.col("label_raw") == ex.TOTAL)
    problems = []
    for fy, expected in sorted(EXPECTED_GEORGIA_MONTHS.items()):
        got = dict(
            totals.filter(pl.col("fiscal_year") == fy)
            .select("fiscal_month", "num")
            .rows()
        )
        series = tuple(got.get(m, 0) for m in list(FISCAL_TO_CALENDAR)[: len(expected)])
        if series != expected:
            problems.append(f"FY{fy}: read {series}, expected {expected}")
        if sum(got.values()) != annual.EXPECTED_GEORGIA_TOTALS.get(fy):
            problems.append(
                f"FY{fy}: months sum to {sum(got.values())}, RPC's annual total "
                f"is {annual.EXPECTED_GEORGIA_TOTALS.get(fy)}"
            )
    extra = set(totals["fiscal_year"].to_list()) - set(EXPECTED_GEORGIA_MONTHS)
    if extra:
        problems.append(f"fiscal years with no pinned months: {sorted(extra)}")
    if problems:
        raise ValueError("Georgia monthly totals:\n  " + "\n  ".join(problems))
    logger.info(
        "Georgia monthly totals match the pins for %d fiscal years",
        len(EXPECTED_GEORGIA_MONTHS),
    )


# =============================================================================
# 4. Calendar months, the grid, the calendar-year totals
# =============================================================================


def coverage_months(reports: list[ex.Report]) -> list[tuple[int, str]]:
    """Every calendar (year, month) from the first report's start to the end."""
    start = min(r.period_start for r in reports)
    end = max(r.period_end for r in reports)
    months, y, m = [], start.year, start.month
    while date(y, m, 1) <= end:
        months.append((y, f"{m:02d}"))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return months


def to_calendar(cells: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Fiscal month -> calendar year + month; printed label -> nationality."""
    offset = {k: v[0] for k, v in FISCAL_TO_CALENDAR.items()}
    month = {k: v[1] for k, v in FISCAL_TO_CALENDAR.items()}
    mapped = cells.with_columns(
        (
            pl.col("fiscal_year")
            + pl.col("fiscal_month").replace_strict(offset, return_dtype=pl.Int32)
        ).alias("year"),
        pl.col("fiscal_month").replace_strict(month).alias("month"),
        pl.col("label_raw")
        .replace_strict(annual.RAW_LABEL_MAP, default=None)
        .alias("nationality"),
    )
    manifest.record_categorical(
        "nationality", annual.RAW_LABEL_MAP, mapped["label_raw"], mapped["nationality"]
    )
    manifest.record_categorical("month", month, mapped["fiscal_month"], mapped["month"])
    unseen = mapped.filter(pl.col("nationality").is_null())
    if unseen.height:
        pairs = sorted(set(unseen.select("fiscal_year", "label_raw").rows()))
        raise ValueError(f"Unseen nationality labels (FY, printed): {pairs}")
    dup = mapped.group_by("year", "month", "nationality").len()
    if dup.filter(pl.col("len") > 1).height:
        raise ValueError("two printed labels map to one token in a month")
    return mapped


def build_grid(mapped: pl.DataFrame, window: list[tuple[int, str]]) -> pl.DataFrame:
    """Every month in the window x every nationality (0-filled), plus `all` months.

    The 0-fill covers blank cells, nationalities absent from a month's report,
    and months a report omits (FY2026 `Oct`). Month `all` = the calendar-year
    sum of the months inside the window, per nationality.
    """
    vocab = pl.DataFrame({"nationality": sorted(mapped["nationality"].unique())})
    months = pl.DataFrame(
        {"year": [y for y, _ in window], "month": [m for _, m in window]},
        schema={"year": pl.Int32, "month": pl.Utf8},
    )
    as_of = mapped.group_by("year", "month").agg(pl.col(TIE_BREAK).max())
    grid = (
        months.join(vocab, how="cross")
        .join(
            mapped.select(
                "year", "month", "nationality", pl.col("num").alias(KEY_METRIC)
            ),
            on=["year", "month", "nationality"],
            how="left",
        )
        .join(as_of, on=["year", "month"], how="left")
        .with_columns(pl.col(KEY_METRIC).fill_null(0), pl.col(TIE_BREAK).fill_null(0))
    )
    outside = mapped.join(months, on=["year", "month"], how="anti")
    if outside.height:
        raise ValueError(f"cells outside the coverage window: {outside.head()}")
    yearly = (
        grid.group_by("year", "nationality")
        .agg(pl.col(KEY_METRIC).sum(), pl.col(TIE_BREAK).max())
        .with_columns(pl.lit(ALL).alias("month"))
    )
    cols = ["year", "month", "nationality", KEY_METRIC, TIE_BREAK]
    return pl.concat([grid.select(cols), yearly.select(cols)]).with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


# =============================================================================
# 5. Contract
# =============================================================================


def _window_text(window: list[tuple[int, str]]) -> str:
    (y0, m0), (y1, m1) = window[0], window[-1]
    return f"{y0}-{m0} through {y1}-{m1}"


def _fiscal_totals_check() -> dict:
    """The fiscal-year sums of Georgia's months = RPC's published FY totals."""
    expected = ", ".join(
        f"({fy}, {annual.EXPECTED_GEORGIA_TOTALS[fy]})"
        for fy in sorted(EXPECTED_GEORGIA_MONTHS)
    )
    return {
        "name": "fiscal_year_sums_match_rpc_totals",
        "description": (
            "Summed by federal fiscal year (October-September), Georgia's"
            " monthly 'all' rows equal the totals RPC published for FY2021-FY2025"
            " and FY2026 to date - the values refugee_arrivals serves - and no"
            " other fiscal year has months."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT e.fy AS efy, g.fy AS gfy, e.n AS en, "
            f"g.n AS gn FROM (VALUES {expected}) AS e(fy, n) FULL OUTER JOIN "
            "(SELECT CASE WHEN CAST(month AS INTEGER) >= 10 THEN year + 1 ELSE "
            f"year END AS fy, SUM({KEY_METRIC}) AS n FROM {{object}} WHERE "
            f"nationality = '{ALL}' AND month <> '{ALL}' GROUP BY 1) AS g ON "
            "e.fy = g.fy) WHERE efy IS NULL OR gfy IS NULL OR en <> gn"
        ),
        "mustBe": 0,
    }


def _expected_calendar_months() -> list[tuple[int, str, int]]:
    """EXPECTED_GEORGIA_MONTHS as (calendar year, month, arrivals)."""
    return [
        (fy + FISCAL_TO_CALENDAR[fm][0], FISCAL_TO_CALENDAR[fm][1], n)
        for fy, series in sorted(EXPECTED_GEORGIA_MONTHS.items())
        for fm, n in zip(FISCAL_TO_CALENDAR, series)
    ]


def _monthly_totals_check() -> dict:
    """Georgia's month rows = the monthly totals RPC printed, month by month."""
    expected = _expected_calendar_months()
    values = ", ".join(f"({y}, '{m}', {n})" for y, m, n in expected)
    return {
        "name": "georgia_monthly_totals_match_rpc",
        "description": (
            f"Georgia's nationality = 'all' row for each of the {len(expected)}"
            " months equals the monthly total RPC printed (Georgia's Total row;"
            " FY2025, which prints none, the sum of Georgia's rows), and no"
            " other month is present. Catches a count placed under the wrong"
            " month, which the fiscal-year sums cannot."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT e.y AS ey, g.year AS gy, e.n AS en, "
            f"g.{KEY_METRIC} AS gn FROM (VALUES {values}) AS e(y, m, n) FULL "
            f"OUTER JOIN (SELECT year, month, {KEY_METRIC} FROM {{object}} WHERE "
            f"nationality = '{ALL}' AND month <> '{ALL}') AS g ON e.y = g.year "
            "AND e.m = g.month) WHERE ey IS NULL OR gy IS NULL OR en <> gn"
        ),
        "mustBe": 0,
    }


def quality_checks(window: list[tuple[int, str]]) -> list[dict]:
    window_sql = ", ".join(f"({y}, '{m}')" for y, m in window)
    return [
        {
            "name": "state_rows_only",
            "description": (
                "Structural: county_fips is NULL on every row - RPC reports "
                "arrivals by state, with no county or city."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "months_inside_coverage_window",
            "description": (
                "Every month row lies inside the reports' coverage"
                f" ({_window_text(window)}), and every month in that window is"
                " present: no month is invented outside it or dropped inside it."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.y AS ey, g.y AS gy FROM (VALUES "
                f"{window_sql}) AS e(y, m) FULL OUTER JOIN (SELECT DISTINCT year "
                f"AS y, month AS m FROM {{object}} WHERE month <> '{ALL}') AS g "
                "ON e.y = g.y AND e.m = g.m) WHERE ey IS NULL OR gy IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "complete_grid",
            "description": (
                "Structural: every (year, month) present - the months and each"
                " year's 'all' - carries one row per nationality value"
                " (zero-filled)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, month, COUNT(*) AS n FROM "
                "{object} GROUP BY year, month) WHERE n <> (SELECT COUNT("
                "DISTINCT nationality) FROM {object})"
            ),
            "mustBe": 0,
        },
        {
            "name": "month_all_equals_sum_of_months",
            "description": (
                "Per calendar year and nationality, the month = 'all' row equals"
                " the sum of that year's month rows (RPC publishes no calendar"
                " totals; the partial first and last years sum only the months"
                " covered)."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, nationality, "
                f"MAX(CASE WHEN month = '{ALL}' THEN {KEY_METRIC} END) AS t, "
                f"SUM(CASE WHEN month <> '{ALL}' THEN {KEY_METRIC} END) AS p "
                "FROM {object} GROUP BY year, nationality) "
                "WHERE t IS NULL OR p IS NULL OR t <> p"
            ),
            "mustBe": 0,
        },
        {
            "name": "nationality_all_equals_sum_of_nationalities",
            "description": (
                "Per year and month, the nationality = 'all' row equals the sum of"
                " the nationality rows: nationalities partition Georgia's"
                " arrivals."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, month, "
                f"MAX(CASE WHEN nationality = '{ALL}' THEN {KEY_METRIC} END) AS t, "
                f"SUM(CASE WHEN nationality <> '{ALL}' THEN {KEY_METRIC} END) AS p "
                "FROM {object} GROUP BY year, month) "
                "WHERE t IS NULL OR p IS NULL OR t <> p"
            ),
            "mustBe": 0,
        },
        {
            "name": "num_arrivals_never_null",
            "description": (
                "RPC publishes every count and no Georgia row is a doubtful OCR"
                " read (the transform stops on one), so no value is NULL."
            ),
            "dimension": "completeness",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL",
            "mustBe": 0,
        },
        _monthly_totals_check(),
        _fiscal_totals_check(),
    ]


def build_limitations(
    reports: list[ex.Report], window: list[tuple[int, str]], vocab_size: int
) -> str:
    partial = "; ".join(
        f"FY{r.fiscal_year} is year to date, {r.period_start} through {r.period_end}"
        for r in reports
        if r.is_partial_year
    )
    pulls = "; ".join(f"FY{r.fiscal_year} {r.data_as_of}" for r in reports)
    (y0, _), (y1, m1) = window[0], window[-1]
    return " ".join(
        [
            "year is the CALENDAR year and month the calendar month of admission"
            " - the reverse of the sibling refugee_arrivals topic, whose year is"
            " the federal fiscal year (October-September) that RPC publishes."
            " A calendar year here spans two fiscal-year reports, so its total"
            f" will not match RPC's or {SIBLING_TOPIC}'s figure for the"
            " same-numbered year; summed from October to September, the months"
            " do reproduce RPC's fiscal-year totals exactly.",
            f"Coverage: {_window_text(window)} - the months of RPC's FY2021+"
            f" reports, the first to print months. PARTIAL YEARS: {y0} holds"
            f" October-December only and {y1} January-{calendar.month_name[int(m1)]}"
            f" only ({partial}), so"
            " their month = 'all' rows are partial sums; never compare them with"
            " a full year. month = 'all' is this platform's sum of the months (RPC"
            " publishes no calendar-year totals). The FY2012-FY2020 reports give"
            " fiscal-year totals only; they are in refugee_arrivals.",
            "Each month comes from the report of its fiscal year as archived:"
            " the FY2021-FY2025 year-end reports (FY2024 is RPC's `_updated`"
            " re-issue) and the FY2026 year-to-date report. RPC notes that"
            " historical monthly arrivals are subject to change due to"
            " reconciliation, so a later report can move an arrival between"
            f" months; the FY2026 months will be replaced by the year-end report."
            f" Data-pull timestamps printed on the reports: {pulls}.",
            "The state concept changes: FY2021-FY2023 reports (through September"
            " 2023) count arrivals by affiliate state (the resettlement agency"
            " affiliate's state), FY2024 onward (from October 2023) by actual"
            " destination state, which RPC defines as the placement state for"
            " Virtual R&P cases and the affiliate state otherwise; for"
            " conventionally placed refugees they coincide.",
            "Refugees only: Special Immigrant Visa (SIV) recipients who receive"
            " resettlement benefits are excluded, so Afghans counted here are"
            " refugees, not SIV holders.",
            f"nationality holds {vocab_size} nationalities (every one with a"
            " Georgia arrival in these reports) plus 'all' = Georgia's total, in"
            f" {SIBLING_TOPIC}'s vocabulary. The {annual.NATIONALITY_BASIS}"
            " Every month here is from the 'PA Nationality' reports.",
            "A 0 is a real zero: RPC prints blank cells and omits nationalities"
            " and months with no arrivals, and every row reconciles, so a zero"
            " month had no Georgia arrivals. RPC publishes exact counts down to 1"
            " with no suppression. Statewide only: county_fips is always NULL.",
            "The FY2022 (page images) and FY2024 (fonts with no text mapping)"
            " reports were read by OCR. Every Georgia row's months sum to its"
            " total, and Georgia's rows sum month by month to Georgia's Total"
            " row in every report that prints one (all but FY2025). In the"
            " text-layer reports (FY2021, FY2023, FY2025, FY2026) every state's"
            " rows also sum month by month to the national total, which confirms"
            " each count sits under its own month.",
        ]
    )


def contract_columns(
    reports: list[ex.Report], window: list[tuple[int, str]], vocab: list[str]
) -> list[dict]:
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "short_description": "Calendar year of admission (not the fiscal year).",
            "description": (
                "Calendar year of the refugee's admission (January-December) - NOT"
                f" the federal fiscal year {SIBLING_TOPIC} uses. Coverage"
                f" {_window_text(window)}: the first and last years are partial."
            ),
        },
        {
            "name": "month",
            "type": "string",
            "nullable": False,
            "validValues": [ALL, *MONTH_TOKENS],
            "example": "03",
            "short_description": "Month of admission (01-12); 'all' = the year.",
            "description": (
                "Calendar month of admission, '01'-'12'; 'all' = the calendar-year"
                " total, the sum of the year's months inside the coverage window"
                " (partial for the first and last years)."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": None,
            "description": (
                "Always NULL: RPC reports arrivals by state only. Kept for the"
                " immigration domain's shared key shape."
            ),
        },
        {
            "name": "nationality",
            "type": "string",
            "nullable": False,
            "validValues": [ALL, *vocab],
            "example": "afghanistan",
            "short_description": "Principal applicant's nationality; 'all' = total.",
            "description": (
                "The principal (primary) applicant's nationality, which RPC"
                " applies to every family member on the case, in"
                f" {SIBLING_TOPIC}'s vocabulary: every nationality with a Georgia"
                " arrival in these reports; 'all' = every arrival in Georgia. congo"
                " is the Republic of the Congo and dem_rep_congo the Democratic"
                " Republic of the Congo; burma is Myanmar. The nationality rows"
                " partition the 'all' row."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 247,
            "label": "Refugee Arrivals",
            "short_description": "Refugees resettled in Georgia in the month.",
            "description": (
                "Refugees admitted to the United States in the month (or calendar"
                " year, month = 'all') and resettled in Georgia (affiliate state"
                " through September 2023, actual destination state from October"
                " 2023), from RPC's Refugee Arrivals by State and Nationality"
                " reports. Excludes Special Immigrant Visa recipients. A 0 is a"
                " real zero."
            ),
        },
    ]


def write_contract(
    reports: list[ex.Report], gold: pl.DataFrame, window: list[tuple[int, str]]
) -> None:
    vocab = sorted(set(gold["nationality"].to_list()) - {ALL})
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="Monthly Refugee Arrivals in Georgia by Nationality",
        summary=(
            "Refugees resettled in Georgia each calendar month since October"
            " 2020, by nationality, from the State Department's arrival reports."
        ),
        description=(
            "Refugees resettled in Georgia by calendar month of admission and"
            " nationality, October 2020 through August 2026, from the U.S."
            " Department of State Refugee Processing Center's 'Refugee Arrivals"
            " by State and Nationality' reports (FY2021-FY2025 year-end and"
            " FY2026 year to date). One row per calendar month and nationality,"
            " plus Georgia's total (nationality = 'all') and calendar-year totals"
            " (month = 'all')."
        ),
        columns=contract_columns(reports, window, vocab),
        source=(
            "U.S. Department of State, Bureau of Population, Refugees, and "
            "Migration, Refugee Processing Center - Refugee Arrivals by State and "
            "Nationality (fiscal-year reports, by month of admission); analyzed "
            "by Georgia Civic Data"
        ),
        source_url=SOURCE_URL,
        update_frequency="monthly",
        year_range=(int(gold["year"].min()), int(gold["year"].max())),
        limitations=build_limitations(reports, window, len(vocab)),
        usage=(
            "Star-schema fact table of Georgia statewide rows (county_fips always"
            " NULL). Filter nationality = 'all' for Georgia's total; month = 'all'"
            " gives calendar-year totals (partial in the first and last years),"
            " '01'-'12' the months - never sum 'all' with the parts. For RPC's"
            f" fiscal-year figures use {SIBLING_TOPIC}. Read directly with DuckDB"
            " over Parquet."
        ),
        quality_checks=quality_checks(window),
        # RPC suppresses nothing and the topic is state-only: every 0 is real.
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        search_aliases={
            "en": [
                "refugee resettlement",
                "resettled refugees",
                "refugee admissions",
                "newly arrived refugees",
                "humanitarian arrivals",
                "refugees by month",
                "monthly resettlement",
                "refugees and migrants",
                "immigrants and refugees",
                "refugee immigration",
            ],
            "es": [
                "reasentamiento de refugiados",
                "refugiados reasentados",
                "admisión de refugiados",
                "refugiados recién llegados",
                "llegadas humanitarias",
                "refugiados por mes",
                "reasentamiento mensual",
                "refugiados y migrantes",
                "inmigrantes y refugiados",
                "inmigración de refugiados",
            ],
        },
    )


# =============================================================================
# 6. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for tool in ("pdftoppm", "tesseract"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} is required to read the OCR'd reports")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    annual.check_label_variants()

    # 1. Read the PDF-era reports (sibling reader + gates), then the month-grain
    #    checks: national month sums (text layers), Georgia month sums, pins.
    reports = read_reports(manifest)
    frames, notes = [], {}
    for report in reports:
        national = check_national_months(report)
        cells, note = georgia_months(report)
        note["national_month_check"] = national or "OCR report: Georgia only"
        notes[report.path.name] = note
        manifest.record_bronze(report.fiscal_year, len(report.rows))
        manifest.record_filtered(
            report.fiscal_year,
            len(report.rows) - note["georgia_rows"] - int(note["georgia_total_row"]),
            "rows of other states and the national total (Georgia only)",
        )
        frames.append(cells)
    cells = pl.concat(frames)
    assert_expected_months(cells)

    # 2. Calendar months, vocabulary, the zero-filled grid and the year totals.
    window = coverage_months(reports)
    mapped = to_calendar(cells, manifest)
    gold = harmonize_columns(
        [build_grid(mapped, window)],
        [*STANDARD_COLUMNS, TIE_BREAK],
        {**TARGET_TYPES, TIE_BREAK: pl.Int64},
    )[0]

    # 3. Collision guard, then dedup. Tie-break: the latest report of a fiscal
    #    year wins (select_reports applied it per file); each calendar month
    #    comes from one fiscal-year report, so the safety net removes nothing.
    gold = null_aggregate_geography(
        gold, "detail_level", IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"]
    )
    assert_no_natural_key_collisions(gold, NATURAL_KEYS, METRIC_COLUMNS)
    before = gold.height
    gold = deduplicate_by_levels(
        gold, {"state": ["year", "month", "nationality"]}, sort_col=TIE_BREAK
    ).drop(TIE_BREAK)
    if gold.height != before:
        raise ValueError(f"dedup removed {before - gold.height} rows; expected 0")
    spikes = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning("NULL-rate spikes: %s", spikes.details)
    validate_output(
        gold,
        required_non_null=["year", "month", "nationality", KEY_METRIC, "detail_level"],
        log_only=False,
    )

    # 4. Manifest, export.
    manifest.add_note(
        "shared_bronze",
        f"reads the FY2021+ PDF reports in the {SIBLING_TOPIC} bronze directory"
        " through that topic's reader, gates and OCR cache",
    )
    manifest.add_note("month_checks", notes)
    manifest.add_note("coverage_window", _window_text(window))
    manifest.add_note(
        "row_flow",
        "bronze = every printed row read from a report (all states for the text"
        " layers; the national row and Georgia's block for the OCR'd FY2022 and"
        " FY2024); other states and the national row are filtered. Gold = every"
        " month in the coverage window x (nationalities + 'all'), 0-filled, plus"
        " one month = 'all' row per calendar year and nationality. Bronze row"
        " counts are keyed by each report's FISCAL year and gold rows by"
        " CALENDAR year, so per-year expansion factors do not compare (2020 has"
        " gold rows and no bronze year of its own).",
    )
    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 5. Contract, then ALWAYS LAST: validate against it.
    write_contract(reports, gold, window)
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height} rows")


if __name__ == "__main__":
    main()
