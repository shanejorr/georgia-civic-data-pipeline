"""The `daca_recipients` as_of_date quality checks (contract 1.1.0).

Each authored SQL check must fail on the defect it names, not only pass on good
gold. The rows below are hand-pinned from the bronze structure doc's snapshot
inventory - never read from gitignored gold - and run through DuckDB exactly
as the validator runs contract quality SQL (`{object}` -> the table).
"""

from __future__ import annotations

from datetime import date

import duckdb
import polars as pl
import pytest

from src.etl.immigration.uscis.daca_recipients import transform as t

# (year, quarter, as_of_date): a quarter-end release, an irregular early
# month-end, a quarter that held two snapshots (the later is published), a
# December snapshot (next fiscal year) and the latest release.
GOOD_ROWS = [
    (2017, "q4", date(2017, 9, 4)),
    (2018, "q2", date(2018, 3, 31)),
    (2019, "q2", date(2019, 2, 28)),
    (2026, "q1", date(2025, 12, 31)),
    (2026, "q3", date(2026, 6, 30)),
]
CHECKS = {
    "in_quarter": t.AS_OF_IN_QUARTER_CHECK,
    "release": t.as_of_release_check(),
}


def _violations(rows: list[tuple]) -> dict[str, int]:
    gold = pl.DataFrame(
        rows,
        schema={"year": pl.Int32, "quarter": pl.Utf8, "as_of_date": pl.Date},
        orient="row",
    )
    con = duckdb.connect()
    con.register("gold", gold.to_arrow())
    return {
        name: con.execute(check["query"].replace("{object}", "gold")).fetchone()[0]
        for name, check in CHECKS.items()
    }


def _with(year: int, quarter: str, as_of: date | None) -> list[tuple]:
    return [(y, q, as_of if (y, q) == (year, quarter) else d) for y, q, d in GOOD_ROWS]


def test_good_rows_pass_both_checks():
    assert _violations(GOOD_ROWS) == {"in_quarter": 0, "release": 0}


@pytest.mark.parametrize(
    ("snap", "cell"),
    [
        (date(2025, 12, 31), (2026, "q1")),  # December -> NEXT fiscal year
        (date(2026, 3, 31), (2026, "q2")),
        (date(2026, 6, 30), (2026, "q3")),
        (date(2017, 9, 4), (2017, "q4")),
        (date(2018, 11, 30), (2019, "q1")),
    ],
)
def test_fiscal_quarter_of(snap, cell):
    assert t.fiscal_quarter_of(snap) == cell


@pytest.mark.parametrize(
    ("label", "rows", "expected"),
    [
        # Same quarter, wrong day: only the pinned release date can tell.
        ("off by one day", _with(2026, "q1", date(2025, 12, 30)), (0, 1)),
        # The superseded earlier snapshot of FY2018 q2 (2018-01-31).
        ("superseded snapshot", _with(2018, "q2", date(2018, 1, 31)), (0, 1)),
        # Calendar year used as the fiscal year for a December snapshot.
        ("calendar-year slip", _with(2026, "q1", date(2024, 12, 31)), (1, 1)),
        ("wrong quarter", _with(2026, "q1", date(2026, 1, 31)), (1, 1)),
        # A NULL must fail each check on its own (IS DISTINCT FROM, not <>).
        ("null date", _with(2026, "q1", None), (1, 1)),
    ],
)
def test_each_defect_is_caught(label, rows, expected):
    got = _violations(rows)
    assert (got["in_quarter"], got["release"]) == expected, label


def test_release_check_rejects_a_quarter_with_no_release():
    # FY2023 q3 was never published: a row there has no pinned date.
    rows = [*GOOD_ROWS, (2023, "q3", date(2023, 6, 30))]
    assert _violations(rows)["release"] == 1
