"""Decision 3 (2026-10-29): the shared unknown-race mask in ``_rate_topic``."""

import duckdb
import polars as pl
import pytest

from src.etl.health.oasis import _rate_topic as rt
from src.utils.transformers import TransformManifest


def _frame() -> pl.DataFrame:
    # Two places: Georgia (NULL county) with 10% unknown, a county with 30%.
    rows = []
    for county, unknown in ((None, 10), ("13001", 30)):
        for cause in ("all", "flu"):
            scale = 1 if cause == "all" else 0.5
            for demo, n in (
                ("all", 100),
                ("white", 40),
                ("black", 100 - 40 - unknown),
                ("race_unknown", unknown),
                ("male", 50),
                ("female", 50),
            ):
                rows.append(
                    {
                        "year": 2020,
                        "county_fips": county,
                        "demographic": demo,
                        "cause": cause,
                        "num_events": int(n * scale),
                        "rate": None if demo == "race_unknown" else 1.5,
                        "num_population": None if demo == "race_unknown" else 1000,
                    }
                )
    return pl.DataFrame(rows, schema_overrides={"county_fips": pl.Utf8})


def test_shares_use_the_total_rows():
    shares = rt.unknown_race_shares(
        _frame(), count="num_events", total=pl.col("cause") == "all"
    )
    got = {r["county_fips"]: r["unknown_share"] for r in shares.iter_rows(named=True)}
    assert got == {None: pytest.approx(0.10), "13001": pytest.approx(0.30)}


def test_shares_refuse_an_ambiguous_total():
    with pytest.raises(ValueError, match="more than one total row"):
        rt.unknown_race_shares(_frame(), count="num_events")


def test_mask_nulls_known_groups_only_in_place_years_over_the_threshold():
    frame = _frame()
    shares = rt.unknown_race_shares(
        frame, count="num_events", total=pl.col("cause") == "all"
    )
    masked, over, cells = rt.mask_unknown_race(
        frame, shares, columns=["num_events", "rate"]
    )
    assert masked.height == frame.height and masked.columns == frame.columns
    assert over["county_fips"].to_list() == ["13001"]
    county = masked.filter(pl.col("county_fips") == "13001")
    known = county.filter(pl.col("demographic").is_in(["white", "black"]))
    assert known["num_events"].null_count() == known.height
    assert known["rate"].null_count() == known.height
    assert known["num_population"].null_count() == 0  # population kept
    kept = county.filter(pl.col("demographic").is_in(["all", "male", "race_unknown"]))
    assert kept["num_events"].null_count() == 0
    georgia = masked.filter(pl.col("county_fips").is_null())
    assert georgia.equals(frame.filter(pl.col("county_fips").is_null()))
    assert cells == {"num_events": {2020: 4}, "rate": {2020: 4}}


def test_record_and_quality_check():
    frame = _frame()
    shares = rt.unknown_race_shares(
        frame, count="num_events", total=pl.col("cause") == "all"
    )
    masked, over, cells = rt.mask_unknown_race(
        frame, shares, columns=["num_events", "rate"]
    )
    manifest = TransformManifest("health", "oasis", "test_topic")
    rt.record_unknown_race_mask(manifest, over, cells)
    assert [e["count"] for e in manifest.masked_values] == [4, 4]
    assert manifest.notes[rt.UNKNOWN_RACE_NOTE] == {"2020": 1}

    check = rt.unknown_race_check(
        "num_events", ["num_events", "rate"], total_where="cause = 'all'"
    )
    con = duckdb.connect()
    for name, df in (("before", frame), ("after", masked)):
        con.register(name, df.to_arrow())
    assert con.sql(check["query"].replace("{object}", "before")).fetchone()[0] == 4
    assert con.sql(check["query"].replace("{object}", "after")).fetchone()[0] == 0
