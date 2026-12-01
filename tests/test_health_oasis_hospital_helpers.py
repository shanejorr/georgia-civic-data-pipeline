"""The hospital-family helpers' row drops and shared checks (Shane's health
decisions 1, 3, 5a and 5b, 2026-10-29)."""

import duckdb
import polars as pl
import pytest

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _payer as pay
from src.utils.transformers import TransformManifest


def _frame() -> pl.DataFrame:
    rows = []
    for year in (2015, 2016):
        for county in (None, "13001"):
            causes = (("all", 10), ("flu", 4), ("lack_of_oxygen_to_the_fetus", 0))
            for cause, n in causes:
                n = 1 if (cause.startswith("lack") and year == 2015) else n
                rows.append(
                    {"year": year, "county_fips": county, "cause": cause, "n": n}
                )
    return pl.DataFrame(rows, schema_overrides={"county_fips": pl.Utf8})


def test_drop_rules_drop_only_zero_rows_and_record_them():
    rules = hosp.no_icd10cm_rules((2015, 2016))
    assert [r.years for r in rules] == [(2016,)]
    rules = [hosp.DropRule(r.column, r.value, r.years, r.reason, ("n",)) for r in rules]
    manifest = TransformManifest("health", "oasis", "t")
    kept, dropped = hosp.drop_rules(_frame(), rules, manifest)
    assert dropped == {"lack_of_oxygen_to_the_fetus": 2}
    assert kept.height == 10
    assert kept.filter(pl.col("cause").str.starts_with("lack"))["year"].to_list() == [
        2015,
        2015,
    ]


def test_drop_rules_stop_on_a_recorded_value():
    rule = hosp.DropRule("cause", "lack_of_oxygen_to_the_fetus", (2015,), "x", ("n",))
    with pytest.raises(ValueError, match="was recorded"):
        hosp.drop_rules(_frame(), [rule], TransformManifest("health", "oasis", "t"))


def test_present_count_sql_and_full_grid_check():
    rule = hosp.DropRule("payer", "peachcare", (2004, 2005), "x")
    sql = hosp.present_count_sql(pay.PAYERS, [rule], "payer")
    con = duckdb.connect()
    got = con.sql(f"SELECT {sql} FROM (VALUES (2005), (2006)) t(year)").fetchall()
    assert got == [(6,), (7,)]
    assert hosp.present_count_sql(pay.PAYERS, [], "payer") == "7"
    check = hosp.full_grid_check({2015: 6, 2016: 5}, "grid")
    con.register("obj", _frame().filter(pl.col("n") != 0).to_arrow())
    assert con.sql(check["query"].replace("{object}", "obj")).fetchone()[0] == 1


def test_partition_check_skips_masked_place_years():
    rows = [
        {"year": 2020, "county_fips": c, "cause": "all", "demographic": d, "n": n}
        for c, parts in (("13001", (6, 4)), ("13003", (None, None)))
        for d, n in zip(("white", "race_unknown"), parts, strict=True)
    ] + [
        {"year": 2020, "county_fips": c, "cause": "all", "demographic": "all", "n": 10}
        for c in ("13001", "13003")
    ]
    con = duckdb.connect()
    con.register("obj", pl.DataFrame(rows).to_arrow())
    plain = hosp.partition_check(
        "p", ["white", "race_unknown"], "d", "n", count_col="n"
    )
    masked = hosp.partition_check(
        "p", ["white", "race_unknown"], "d", "n", count_col="n", skip_null=True
    )
    assert con.sql(plain["query"].replace("{object}", "obj")).fetchone()[0] == 1
    assert con.sql(masked["query"].replace("{object}", "obj")).fetchone()[0] == 0


def test_payer_topic_years_and_rules():
    births = pay.birth_payer_rules(range(2008, 2026))
    topic = pay.PayerTopic(
        module="birth",
        bronze_dir=None,
        measure=pay.PayerMeasure("Births", "num_births", "pct_of_births"),
        drop=births,
    )
    assert set(topic.payers_in(2013)) == set(pay.PAYERS)
    assert "peachcare" in topic.payers_in(2016) and "medicare" not in topic.payers_in(
        2016
    )
    assert len(topic.payers_in(2025)) == 5
    assert topic.rows_in(2025) == 160 * 5
    assert [r.years for r in pay.peachcare_rules(range(2000, 2026))] == [
        tuple(range(2000, 2006))
    ]


def _race_frame(white_13003: int | None) -> pl.DataFrame:
    """Two counties and Georgia, one cause: 13003's race rows masked when
    ``white_13003`` is None (decision 3)."""
    county = {
        "13001": {"all": 10, "white": 6, "black": 3, "race_unknown": 1},
        "13003": {"all": 10, "white": white_13003, "black": None, "race_unknown": 4},
    }
    georgia = {"all": 20, "white": 9, "black": 6, "race_unknown": 5}
    rows = [
        {"year": 2020, "county_fips": c, "cause": "all", "demographic": d, "n": n}
        for c, groups in (*county.items(), (None, georgia))
        for d, n in groups.items()
    ]
    return pl.DataFrame(rows, schema_overrides={"county_fips": pl.Utf8, "n": pl.Int64})


def _run(check: dict, frame: pl.DataFrame) -> int:
    con = duckdb.connect()
    con.register("obj", frame.to_arrow())
    return con.sql(check["query"].replace("{object}", "obj")).fetchone()[0]


def test_race_county_checks_bound_and_sum_the_masked_counties(monkeypatch):
    monkeypatch.setattr(hosp.rt, "KNOWN_RACE_GROUPS", ("white", "black"))
    bounded = hosp.race_counties_bounded_check("n", "stays", num_counties=2)
    exact = hosp.race_counties_exact_check("n", "stays")
    assert [c["name"] for c in hosp.race_county_checks("n", "stays")] == [
        bounded["name"],
        exact["name"],
    ]
    masked = _race_frame(None)
    # Georgia minus 13001: white 3, black 3; 13003 knows 6 stays by race.
    assert _run(bounded, masked) == 0
    assert _run(exact, masked) == 0
    # A county count over Georgia's breaks the lower bound; a changed
    # Georgia total breaks the exact sum.
    broken = masked.with_columns(
        pl.when((pl.col("county_fips") == "13001") & (pl.col("demographic") == "white"))
        .then(10)
        .otherwise(pl.col("n"))
        .alias("n")
    )
    assert _run(bounded, broken) == 1
    assert _run(exact, broken) == 1
    # Unmasked, the exact check needs Georgia = the counties.
    assert _run(exact, _race_frame(3).with_columns(pl.col("n").fill_null(3))) == 0


def test_highest_row_breaks_ties_and_names_them():
    frame = pl.DataFrame(
        {
            "year": [2020, 2020, 2020, 2021],
            "county_fips": ["13019", "13019", "13019", "13001"],
            "demographic": ["black"] * 4,
            "cause": [
                "alzheimers_disease_unspecified",
                "all",
                "alzheimers_disease",
                "all",
            ],
            "rate": [666.1, 666.1, 666.1, 5.0],
        }
    )
    keys = ("year", "county_fips", "demographic", "cause")
    for _ in range(3):
        top = hosp.highest_row(frame.sample(fraction=1.0, shuffle=True), "rate", keys)
        assert top["cause"] == "all"
        assert top["tied"] == ["alzheimers_disease", "alzheimers_disease_unspecified"]
    assert hosp.tied_text(top) == (
        "all, alzheimers_disease and alzheimers_disease_unspecified"
    )
    low = hosp.top_row(frame, "rate", keys, descending=False)
    assert (low["year"], low["rate"]) == (2021, 5.0)


def test_race_mask_null_meaning_names_what_is_kept():
    facts = {"place_years": 168}
    assert hosp.race_mask_null_meaning(facts, "stays").endswith(
        "the all, sex and race_unknown rows and the population are kept."
    )
    text = hosp.race_mask_null_meaning(facts, "stays", kept="the payer rows are kept")
    assert text.endswith("; the payer rows are kept.") and "population" not in text
