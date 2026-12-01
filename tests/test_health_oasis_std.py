"""``_std`` (OASIS STD module): the looser race_unknown, the unknown-share
bounds on OASIS's whole race x ethnicity table, the identities they rest on,
the race mask's place-years and the row drops (Shane's decisions of
2026-10-29; the review fixes of 2026-10-30)."""

import itertools
import random

import polars as pl
import pytest

from src.etl.health.oasis import _rate_topic as rt
from src.etl.health.oasis import _std
from src.utils.transformers import TransformManifest

CAUSE = _std.STI_TOTAL
RACES = list(rt.OASIS_RACES)  # the seven, Unknown race last
INTERIOR = ("Hispanic", "Not Hispanic", "Unknown")
MEASURES = _std.measures("n", "crude", "adj")


def _full(interior: dict[tuple[str, str], int]) -> dict[str, int]:
    """A consistent 32-cell table from its 21 interior cells (race x
    Hispanic / Not Hispanic / Unknown; missing cells are 0): every race row
    and ethnicity column summed, keyed ``"Race|Ethnicity"``."""
    cells = {(r, e): interior.get((r, e), 0) for r in RACES for e in INTERIOR}
    out = {f"{r}|{e}": n for (r, e), n in cells.items()}
    for r in RACES:
        out[f"{r}|All Ethnicities"] = sum(cells[r, e] for e in INTERIOR)
    for e in INTERIOR:
        out[f"All Races|{e}"] = sum(cells[r, e] for r in RACES)
    out["All Races|All Ethnicities"] = sum(cells.values())
    return out


def _rows(place: str, table: dict[str, int], hide: dict[str, int]) -> list[dict]:
    """Race x ethnicity rows of one place; ``hide`` maps a cell to its code."""
    rows = []
    for key in _std.TABLE_CELLS:
        race, eth = key.split("|")
        code = hide.get(key)
        rows.append(
            {
                rt.GEO: place,
                "Race": race,
                "Ethnicity": eth,
                "Cause": CAUSE,
                "n": None if code else float(table[key]),
                "n" + rt.CODE: code,
            }
        )
    return rows


def _frame(rows: list[dict]) -> pl.DataFrame:
    return pl.DataFrame(
        rows, schema_overrides={"n": pl.Float64, "n" + rt.CODE: pl.Int64}
    )


def _bounds(table: dict[str, int], hide: dict[str, int]) -> dict:
    frame = _frame(_rows("P", table, hide))
    return _std.unknown_share_bounds(frame, "n", CAUSE).row(0, named=True)


# A: 100 cases, race_unknown 25 = 20 of unknown ethnicity + 5 non-Hispanic of
# unknown race.
A_TABLE = _full(
    {
        ("White", "Hispanic"): 10,
        ("White", "Not Hispanic"): 42,
        ("Black or African-American", "Not Hispanic"): 20,
        ("Asian", "Not Hispanic"): 3,
        ("Unknown", "Not Hispanic"): 5,
        ("White", "Unknown"): 8,
        ("Unknown", "Unknown"): 12,
    }
)


def test_race_unknown_looser_rule():
    rows = _rows("A", A_TABLE, {})
    # B: Asian hidden: a count race_unknown subtracts, so NULL.
    rows += _rows("B", A_TABLE, {"Asian|Not Hispanic": -7})
    # D: only OASIS's unknown cells hidden: still given (25).
    rows += _rows("D", A_TABLE, {"All Races|Unknown": -6, "Unknown|Unknown": -6})
    out, null_rows, beside_hidden = _std.race_unknown_rows(_frame(rows), MEASURES)
    got = dict(out.select(rt.GEO, "n").iter_rows())
    assert got == {"A": 25.0, "B": None, "D": 25.0}
    assert (null_rows, beside_hidden) == (1, 1)


def test_bounds_exact_where_race_unknown_published():
    b = _bounds(A_TABLE, {"All Races|Unknown": -6, "Unknown|Unknown": -6})
    assert (b["share_lo"], b["share_hi"], b["status"]) == (0.25, 0.25, "over")


def test_bounds_read_the_whole_table():
    """Gwinnett 2022 (congenital syphilis, second review round): All 6,
    Hispanic and Not Hispanic hidden (-7), unknown ethnicity -6. The 11-cell
    bound allowed race_unknown 1-4 (1/6 to 2/3); Black's and Unknown race's
    own unknown-ethnicity cells (-6, at least 1 each) make All Races |
    Unknown at least 2, so the share is 1/3 to 2/3: surely above 20%."""
    table = _full(
        {
            ("White", "Hispanic"): 1,
            ("Black or African-American", "Not Hispanic"): 2,
            ("Black or African-American", "Unknown"): 1,
            ("Unknown", "Unknown"): 2,
        }
    )
    assert table["All Races|All Ethnicities"] == 6
    hide = {
        "All Races|Hispanic": -7,
        "All Races|Not Hispanic": -7,
        "All Races|Unknown": -6,
        "White|All Ethnicities": -7,
        "White|Hispanic": -7,
        "Black or African-American|All Ethnicities": -7,
        "Black or African-American|Not Hispanic": -7,
        "Black or African-American|Unknown": -6,
        "Unknown|All Ethnicities": -6,
        "Unknown|Unknown": -6,
    }
    b = _bounds(table, hide)
    assert (b["share_lo"], b["share_hi"]) == pytest.approx((2 / 6, 4 / 6))
    assert b["status"] == "over"


def test_bounds_straddle_and_within():
    # Hispanic hidden (1-4) with the unknown cells hidden: the share is
    # bounded on both sides of 20% (straddles), or below it (within).
    table = _full(
        {
            ("White", "Hispanic"): 2,
            ("White", "Not Hispanic"): 58,
            ("Black or African-American", "Not Hispanic"): 20,
            ("White", "Unknown"): 19,
            ("Unknown", "Not Hispanic"): 1,
        }
    )
    hide = {
        "All Races|Hispanic": -7,
        "White|Hispanic": -7,
        "All Races|Unknown": -6,
        "White|Unknown": -6,
        "White|All Ethnicities": -6,
        "Unknown|Not Hispanic": -7,
        "Unknown|All Ethnicities": -7,
    }
    b = _bounds(table, hide)
    assert b["share_lo"] <= 0.2 < b["share_hi"] and b["status"] == "straddles"
    low = _full({("White", "Not Hispanic"): 90, ("Unknown", "Unknown"): 1})
    b = _bounds(low, {"Unknown|Unknown": -7, "Unknown|All Ethnicities": -7})
    # The unknown-ethnicity column pins Unknown | Unknown at 1: 1 of 91.
    assert b["status"] == "within" and b["share_hi"] == pytest.approx(1 / 91)


def test_hidden_total_assessed():
    """The total hidden (-7, 1-4) while race_unknown is at least 1: at least
    25% unknown, so masked; with no unknown cell possible, kept."""
    table = _full(
        {
            ("Black or African-American", "Not Hispanic"): 1,
            ("Black or African-American", "Unknown"): 1,
        }
    )
    hide = {
        "All Races|All Ethnicities": -7,
        "All Races|Not Hispanic": -7,
        "All Races|Unknown": -7,
        "Black or African-American|All Ethnicities": -7,
        "Black or African-American|Not Hispanic": -7,
        "Black or African-American|Unknown": -7,
    }
    b = _bounds(table, hide)
    assert b["all_count"] is None and b["share_lo"] is None
    assert b["status"] == "over"
    kept = _full({("White", "Not Hispanic"): 2})
    hide = {
        "All Races|All Ethnicities": -7,
        "All Races|Not Hispanic": -7,
        "White|All Ethnicities": -7,
        "White|Not Hispanic": -7,
    }
    assert _bounds(kept, hide)["status"] == "within"
    # -6 total with no upper bound: every case is of unknown ethnicity, so
    # the share is 1 however many there are.
    unknown = _full({("White", "Unknown"): 3})
    hide = {
        "All Races|All Ethnicities": -6,
        "All Races|Unknown": -6,
        "White|All Ethnicities": -6,
        "White|Unknown": -6,
    }
    assert _bounds(unknown, hide)["status"] == "over"


def test_no_cases_has_no_share():
    b = _bounds(_full({}), {})
    assert b["status"] == "no_cases" and b["share_lo"] is None


def test_inconsistent_or_unknown_codes_stop():
    broken = {**A_TABLE, "White|All Ethnicities": A_TABLE["White|All Ethnicities"] + 1}
    with pytest.raises(ValueError):
        _bounds(broken, {})
    with pytest.raises(ValueError):
        _bounds(broken, {"Asian|Not Hispanic": -7})
    with pytest.raises(ValueError):
        _bounds(A_TABLE, {"Asian|Not Hispanic": -3})


def _brute(table: dict[str, int], hide: dict[str, int], cap: int):
    """Every whole-number filling of the hidden interior cells (each in its
    box, -6 capped at ``cap``) whose sums meet every published or hidden
    margin: the (race_unknown, all) pairs it allows."""
    interior = [f"{r}|{e}" for r in RACES for e in INTERIOR]
    hidden = [c for c in interior if c in hide]

    def box(code):
        return range(1, 5) if code == -7 else range(1, cap + 1)

    found = set()
    for fill in itertools.product(*(box(hide[c]) for c in hidden)):
        cells = {c: table[c] for c in interior} | dict(zip(hidden, fill, strict=True))
        full = _full({tuple(k.split("|")): v for k, v in cells.items()})
        ok = True
        for key, value in full.items():
            if key in interior:
                continue
            code = hide.get(key)
            if code == -7:
                ok = 1 <= value <= 4
            elif code == -6:
                ok = value >= 1
            else:
                ok = value == table[key]
            if not ok:
                break
        if ok:
            r = full["All Races|Unknown"] + full["Unknown|Not Hispanic"]
            found.add((r, full["All Races|All Ethnicities"]))
    return found


def test_bounds_equal_brute_force():
    """The integer program's bounds and status equal an exhaustive search of
    small random tables, published totals and hidden ones alike."""
    rnd = random.Random(11)
    checked = {"published": 0, "hidden": 0}
    for _ in range(400):
        cells = rnd.sample([(r, e) for r in RACES for e in INTERIOR], rnd.randint(1, 5))
        true = _full({c: rnd.randint(1, 3) for c in cells})
        total = true["All Races|All Ethnicities"]
        hide: dict[str, int] = {}
        for key, v in true.items():
            u = rnd.random()
            if 1 <= v <= 4 and u < 0.35:
                hide[key] = -7
            elif v >= 1 and u > 0.85:
                hide[key] = -6
        interior = [
            k
            for k in hide
            if not k.startswith("All Races") and not k.endswith("All Ethnicities")
        ]
        wide_open = [k for k in interior if hide[k] == -6]
        total_code = hide.get("All Races|All Ethnicities")
        if len(interior) > 4 or len(wide_open) > 2 or total_code == -6:
            continue
        b = _bounds(true, hide)
        # Each hidden interior cell is at most the total (at most 4 if hidden).
        found = _brute(true, hide, cap=total if total_code is None else 4)
        rs = [r for r, _ in found]
        if total_code is None:
            assert (b["share_lo"], b["share_hi"]) == pytest.approx(
                (min(rs) / total, max(rs) / total)
            )
            checked["published"] += 1
        else:
            checked["hidden"] += 1
        shares = [r / a for r, a in found]
        want = (
            "over"
            if min(shares) > 0.2
            else "within"
            if max(shares) <= 0.2
            else "straddles"
        )
        assert b["status"] == want, (true, hide, b, sorted(found))
    assert checked["published"] > 150 and checked["hidden"] > 20


def test_unknown_share_outcomes_and_mask():
    rows = _rows("A", A_TABLE, {"Asian|Not Hispanic": -7})
    rows += _rows("Z", _full({}), {})
    rows += _rows(
        "H",
        _full({("White", "Not Hispanic"): 2}),
        {
            "All Races|All Ethnicities": -7,
            "All Races|Not Hispanic": -7,
            "White|All Ethnicities": -7,
            "White|Not Hispanic": -7,
        },
    )
    bounds = _std.unknown_share_bounds(_frame(rows), "n", CAUSE).with_columns(
        pl.lit(2020).alias("year"), pl.col(rt.GEO).alias("county_fips")
    )
    place_years, tally = _std.unknown_share_outcomes(bounds)
    assert place_years["county_fips"].to_list() == ["A"]
    assert tally["masked"] == 1 and tally["kept"] == 1 and tally["no_cases"] == 1
    assert tally["total_hidden"] == {"masked": 0, "kept": 1, "undetermined": 0}
    gold = pl.DataFrame(
        {
            "year": [2020] * 4,
            "county_fips": ["A", "A", "A", "Z"],
            "demographic": ["all", "white", "race_unknown", "white"],
            "n": [100, 58, 25, 0],
        }
    )
    masked, over, cells = _std.mask_race_groups(gold, place_years, ["n"])
    assert masked["n"].to_list() == [100, None, 25, 0]
    assert over.height == 1 and cells == {"n": {2020: 1}}


def test_check_identities_whole_table():
    checks: dict[str, int] = {}
    frame = _frame(_rows("A", A_TABLE, {"Asian|Not Hispanic": -7}))
    _std.check_identities(frame, "race-eth", "n", "t", checks)
    # 8 rows + 4 columns; Asian's row and the Not Hispanic column skipped.
    assert checks["race_eth_rows_add_up"] == 7
    assert checks["race_eth_columns_add_up"] == 3
    assert checks["race_eth_rows_add_up_skipped_coded"] == 1
    bad = {**A_TABLE, "Asian|Hispanic": 1}
    with pytest.raises(ValueError):
        _std.check_identities(_frame(_rows("A", bad, {})), "race-eth", "n", "t", {})


def test_apply_drops_checks_zeros_and_records():
    frame = pl.DataFrame(
        {
            "demographic": ["all", "pacific_islander", "race_unknown", "white"],
            "infection": ["neurosyphilis", "neurosyphilis", "neurosyphilis", "all"],
            "n": [0, 0, None, 7],
        },
        schema_overrides={"n": pl.Float64},
    )
    drops = [_std.RowDrop("infection", "neurosyphilis", (2006,), "retired")]
    manifest = TransformManifest(topic="t", bronze_dir=".", gold_dir=".")
    tally: dict[str, int] = {}
    kept = _std.apply_drops(frame, 2006, drops, "n", manifest, tally)
    assert kept["demographic"].to_list() == ["white"]
    assert tally == {"retired": 3}
    assert _std.apply_drops(frame, 2005, drops, "n", manifest).height == 4
    bad = frame.with_columns(pl.lit(1.0).alias("n"))
    with pytest.raises(ValueError):
        _std.apply_drops(bad, 2006, drops, "n", manifest)


# The joint program (third review round, 2026-10-30): a place-year the own
# table leaves straddling 20% is bounded again with the infections' tables
# and County Summary.

# Own table: all 10 published; Not Hispanic (at least 1) and unknown
# ethnicity (1-4) hidden, so race_unknown is 1-4: 10%-40%, straddling.
OPEN_TABLE = _full(
    {("White", "Not Hispanic"): 7, ("White", "Unknown"): 3},
)
OPEN_HIDE = {
    "All Races|Not Hispanic": -6,
    "All Races|Unknown": -7,
    "White|All Ethnicities": -6,
    "White|Not Hispanic": -6,
    "White|Unknown": -7,
}


def _cause_rows(place: str, cause: str, table, hide) -> list[dict]:
    return [{**r, "Cause": cause} for r in _rows(place, table, hide)]


def test_own_table_leaves_open_table_straddling():
    b = _bounds(OPEN_TABLE, OPEN_HIDE)
    assert b["status"] == "straddles"
    assert (b["share_lo"], b["share_hi"]) == pytest.approx((0.1, 0.4))


def test_joint_program_with_infection_parts():
    """The parts' published tables pin the total's unknown-ethnicity cell
    (3 + 0 = 3 of 10: 30%, over), exactly or as a lower bound."""
    x = _full({("White", "Not Hispanic"): 5, ("White", "Unknown"): 3})
    y = _full({("White", "Not Hispanic"): 2})
    rows = _cause_rows("P", CAUSE, OPEN_TABLE, OPEN_HIDE)
    rows += _cause_rows("P", "X", x, {}) + _cause_rows("P", "Y", y, {})
    frame = _frame(rows)
    # 32 cells less the total's 5 hidden ones.
    assert _std.check_parts_identity(frame, "n", CAUSE, ["X", "Y"], True) == 27
    for exact in (True, False):
        b = _std.unknown_share_bounds(
            frame, "n", CAUSE, parts=["X", "Y"], parts_exact=exact
        ).row(0, named=True)
        assert (b["status"], b["bound"]) == ("over", "joint")
        assert b["share_lo"] == pytest.approx(0.3)
    # Without parts the place stays straddling, bounded on its own table.
    b = _std.unknown_share_bounds(frame, "n", CAUSE).row(0, named=True)
    assert (b["status"], b["bound"]) == ("straddles", "table")


def test_check_parts_identity_stops_on_a_violation():
    x = _full({("White", "Not Hispanic"): 9, ("White", "Unknown"): 3})
    frame = _frame(_cause_rows("P", CAUSE, A_TABLE, {}) + _cause_rows("P", "X", x, {}))
    # One part that is not the whole total: "at least" holds, "equal" fails.
    assert _std.check_parts_identity(frame, "n", CAUSE, ["X"], False) == 32
    with pytest.raises(ValueError):
        _std.check_parts_identity(frame, "n", CAUSE, ["X"], True)
    # A part above the total fails "at least" too.
    over = _full({("White", "Not Hispanic"): 50})
    frame = _frame(
        _cause_rows("P", CAUSE, A_TABLE, {}) + _cause_rows("P", "X", over, {})
    )
    with pytest.raises(ValueError):
        _std.check_parts_identity(frame, "n", CAUSE, ["X"], False)


def test_joint_program_with_county_summary():
    """County A's own table straddles; County Summary (A + B) pins A's
    unknown-ethnicity cell at 3 (B has none): 30%, over. Georgia >= County
    Summary. A county the own table settles keeps its table bound."""
    b_table = _full({("Black or African-American", "Not Hispanic"): 40})
    summary_table = _full(
        {
            ("White", "Not Hispanic"): 7,
            ("White", "Unknown"): 3,
            ("Black or African-American", "Not Hispanic"): 40,
        }
    )
    georgia = _full(
        {
            ("White", "Not Hispanic"): 7,
            ("White", "Unknown"): 3,
            ("Black or African-American", "Not Hispanic"): 41,
        }
    )
    race_eth = _frame(
        _rows("A", OPEN_TABLE, OPEN_HIDE)
        + _rows("B", b_table, {})
        + _rows(rt.STATE, georgia, {})
    )
    summary = _frame(_rows(rt.COUNTY_SUMMARY, summary_table, {}))
    out = _std.unknown_share_bounds(
        race_eth, "n", CAUSE, summary=summary, counties=["A", "B"]
    )
    got = {r[rt.GEO]: (r["status"], r["bound"]) for r in out.iter_rows(named=True)}
    assert got == {
        "A": ("over", "joint"),
        "B": ("within", "table"),
        rt.STATE: ("within", "table"),
    }
    # A County Summary the counties cannot add up to stops the run.
    bad = _frame(_rows(rt.COUNTY_SUMMARY, georgia, {}))
    with pytest.raises(ValueError):
        _std.unknown_share_bounds(
            race_eth, "n", CAUSE, summary=bad, counties=["A", "B"]
        )
    # County Summary without its counties stops the run.
    with pytest.raises(ValueError):
        _std.unknown_share_bounds(race_eth, "n", CAUSE, summary=summary)


def test_outcomes_count_the_joint_place_years():
    bounds = pl.DataFrame(
        {
            "year": [2020] * 4,
            "county_fips": ["A", "B", "C", "D"],
            "all_count": [10.0, 10.0, 10.0, 10.0],
            "share_lo": [0.3, 0.0, 0.1, 0.5],
            "share_hi": [0.3, 0.1, 0.4, 0.5],
            "status": ["over", "within", "straddles", "over"],
            "bound": ["joint", "joint", "joint", "table"],
        }
    )
    masked, tally = _std.unknown_share_outcomes(bounds)
    assert sorted(masked["county_fips"]) == ["A", "D"]
    assert tally["joint"] == {"masked": 1, "kept": 1, "undetermined": 1}


def test_race_mask_checks_both_ways():
    import duckdb

    gold = pl.DataFrame(
        {
            "year": [2020] * 6,
            "county_fips": ["A", "A", "B", "B", None, None],
            "demographic": ["white", "race_unknown"] * 3,
            "n": [None, 4, 5, None, 7, 1],
            "rate": [None, None, 9.0, None, 1.0, None],
        },
        schema_overrides={"n": pl.Int64},
    )
    masked = [(2020, "A")]  # B and Georgia unmasked

    def fired(listed, place_years, frame):
        checks = _std.race_mask_checks(
            place_years,
            listed=listed,
            columns=["n", "rate"],
            count="n",
            names=("forward", "converse"),
            descriptions=("", ""),
        )
        con = duckdb.connect()
        con.register("obj", frame.to_arrow())
        return {
            c["name"]: con.execute(c["query"].replace("{object}", "obj")).fetchone()[0]
            for c in checks
        }

    kept = [(2020, "B"), (2020, None)]
    for listed, years in (("masked", masked), ("kept", kept)):
        assert fired(listed, years, gold) == {"forward": 0, "converse": 0}
        # A masked figure published; a NULL beside a published race_unknown.
        leak = gold.with_columns(
            pl.when(pl.col("county_fips") == "A")
            .then(pl.lit(3, dtype=pl.Int64))
            .otherwise(pl.col("n"))
            .alias("n")
        )
        assert fired(listed, years, leak)["forward"] == 1
        stray = gold.with_columns(
            pl.when(
                pl.col("county_fips").is_null() & (pl.col("demographic") == "white")
            )
            .then(None)
            .otherwise(pl.col("n"))
            .alias("n")
        )
        assert fired(listed, years, stray)["converse"] == 1
    assert _std.place_years_sql([(2021, None), (2020, "13001"), (2021, "13003")]) == (
        "(VALUES (2020, '13001'), (2021, '13003 Georgia')) m(y, c)"
    )
