"""school_zones/_zone_rollup: the code shared by the zone topics
(school_zone_income, school_zone_population) on synthetic inputs (no gold)."""

from __future__ import annotations

import datetime as dt
import json

import numpy as np
import polars as pl
import pytest

from src.etl.education.school_zones import _zone_rollup as rollup


# =============================================================================
# Crosswalk staleness gate
# =============================================================================
def _crosswalk_gold(tmp_path, monkeypatch, *, validated_after: bool, passed=True):
    """A one-year crosswalk parquet and its _validation.json, validated just
    after (or before) the parquet was written."""
    folder = tmp_path / "year=2027"
    folder.mkdir()
    path = folder / "schools.parquet"
    pl.DataFrame(
        {"year": [2027], "grade_level": ["k"], "block_group_geoid": ["130010001001"]}
    ).write_parquet(path)
    written = dt.datetime.fromtimestamp(path.stat().st_mtime, tz=dt.UTC)
    shift = dt.timedelta(seconds=5 if validated_after else -5)
    (tmp_path / "_validation.json").write_text(
        json.dumps({"passed": passed, "timestamp": (written + shift).isoformat()})
    )
    monkeypatch.setattr(rollup, "CROSSWALK_DIR", tmp_path)
    monkeypatch.setattr(rollup, "CROSSWALK_VALIDATION", tmp_path / "_validation.json")


def test_crosswalk_validated_after_it_was_written_loads(tmp_path, monkeypatch):
    _crosswalk_gold(tmp_path, monkeypatch, validated_after=True)
    crosswalk, year, provenance = rollup.load_crosswalk()
    assert year == 2027 and crosswalk.height == 1
    assert len(provenance["crosswalk_sha256"]) == 64


def test_crosswalk_written_after_its_validation_is_refused(tmp_path, monkeypatch):
    _crosswalk_gold(tmp_path, monkeypatch, validated_after=False)
    with pytest.raises(rollup.ZoneRollupError, match="after its last validation"):
        rollup.load_crosswalk()


def test_crosswalk_whose_validation_failed_is_refused(tmp_path, monkeypatch):
    _crosswalk_gold(tmp_path, monkeypatch, validated_after=True, passed=False)
    with pytest.raises(rollup.ZoneRollupError, match="validation failed"):
        rollup.load_crosswalk()


# =============================================================================
# Weighted sums and margins
# =============================================================================
def test_weighted_sum_adds_each_group_in_order():
    keys = pl.DataFrame({"zone": ["a", "a", "b"]})
    starts = rollup.group_starts(keys)
    assert starts.tolist() == [0, 2]
    total = rollup.weighted_sum(
        np.array([10.0, np.nan, 4.0]), np.array([0.5, 1.0, 0.25]), starts
    )
    # A NaN value adds nothing.
    assert total.tolist() == [5.0, 1.0]


def test_weighted_var_keeps_only_the_largest_zero_cell():
    est = np.array([0.0, 0.0, 50.0])
    moe = np.array([14.0, 20.0, 30.0])
    w = np.array([1.0, 0.5, 1.0])
    var = rollup.weighted_var(est, moe, w, np.array([0]))
    # (1 x 14)^2 = 196 beats (0.5 x 20)^2 = 100; plus 30^2.
    assert var[0] == pytest.approx(196 + 900)


def test_weighted_var_ignores_zero_weight_rows():
    var = rollup.weighted_var(
        np.array([0.0, 10.0]),
        np.array([40.0, 5.0]),
        np.array([0.0, 1.0]),
        np.array([0]),
    )
    assert var[0] == pytest.approx(25.0)


# =============================================================================
# Whole-district and whole-county zones
# =============================================================================
def _zones(rows: list[tuple]) -> pl.DataFrame:
    """Crosswalk rows of district 601: (school, grade, block group, people)."""
    return pl.DataFrame(
        [("601", s, "elementary", g, bg, p) for s, g, bg, p in rows],
        schema={
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            "zone_level": pl.Utf8,
            "grade_level": pl.Utf8,
            "block_group_geoid": pl.Utf8,
            "num_population": pl.Int64,
        },
        orient="row",
    )


def _universe(pop: int, *, extension: bool = False, grades=("k", "01")):
    return pl.DataFrame(
        {
            "district_code": ["601"] * len(grades),
            "grade_level": list(grades),
            "universe_pop": [pop] * len(grades),
            "extension": [extension] * len(grades),
        }
    )


COUNTY = pl.DataFrame({"county_fips": ["13001"], "county_pop": [5000]})
COUNTY_BG = "130010001001"


def _source(zones: pl.DataFrame, universe: pl.DataFrame, published=("601",)):
    out, _ = rollup.classify_zones(zones, universe, COUNTY, set(published))
    return dict(zip(out["school_code"], out["estimate_source"], strict=True))


def test_only_zone_holding_the_district_takes_district_figures():
    zones = _zones([("0101", "k", COUNTY_BG, 995), ("0101", "01", COUNTY_BG, 995)])
    assert _source(zones, _universe(1000)) == {"0101": "school_district"}


def test_zone_sharing_a_grade_with_another_school_is_not_the_whole_district():
    zones = _zones(
        [
            ("0101", "k", COUNTY_BG, 600),
            ("0101", "01", COUNTY_BG, 1000),
            ("0102", "k", COUNTY_BG, 400),
        ]
    )
    assert _source(zones, _universe(1000)) == {
        "0101": "block_groups",
        "0102": "block_groups",
    }


def test_district_missing_more_than_one_percent_stays_on_block_groups():
    # The district's other zones were not collected: 2% of its people are in
    # no zone, so the one zone is not the district.
    zones = _zones([("0101", "k", COUNTY_BG, 980), ("0101", "01", COUNTY_BG, 980)])
    assert _source(zones, _universe(1000)) == {"0101": "block_groups"}


def test_zone_with_an_extension_takes_its_whole_county_instead():
    zones = _zones([("0101", "k", COUNTY_BG, 5000), ("0101", "01", COUNTY_BG, 5000)])
    got = _source(zones, _universe(5000, extension=True))
    assert got == {"0101": "county"}


def test_unpublished_district_falls_back_to_county():
    zones = _zones([("0101", "k", COUNTY_BG, 5000), ("0101", "01", COUNTY_BG, 5000)])
    assert _source(zones, _universe(5000), published=()) == {"0101": "county"}


def test_zone_larger_than_its_district_universe_fails():
    zones = _zones([("0101", "k", COUNTY_BG, 1001), ("0101", "01", COUNTY_BG, 1000)])
    with pytest.raises(rollup.ZoneRollupError):
        rollup.classify_zones(zones, _universe(1000), COUNTY, {"601"})


def test_zone_that_is_two_whole_counties_fails():
    zones = _zones(
        [
            ("0101", "k", "130010001001", 5000),
            ("0101", "k", "130030001001", 5000),
        ]
    )
    counties = pl.DataFrame(
        {"county_fips": ["13001", "13003"], "county_pop": [5000, 5000]}
    )
    # At 99% each way a zone cannot hold two whole counties; both fail the
    # "zone in the county" side, so the zone stays on block groups.
    out, _ = rollup.classify_zones(
        zones, _universe(20_000, grades=("k",)), counties, set()
    )
    assert out["estimate_source"].to_list() == ["block_groups"]


# =============================================================================
# Level overcount
# =============================================================================
OV_BG1, OV_BG2 = "130010001001", "130010001002"


def _level_crosswalk(rows: list[tuple]) -> pl.DataFrame:
    """Crosswalk rows of district 601: (school, level, grade, block group,
    the zone's population there, the block group's size)."""
    return pl.DataFrame(
        [("601", *r) for r in rows],
        schema={
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            "zone_level": pl.Utf8,
            "grade_level": pl.Utf8,
            "block_group_geoid": pl.Utf8,
            "num_population": pl.Int64,
            "num_size": pl.Int64,
        },
        orient="row",
    )


def _share_of(xw: pl.DataFrame) -> pl.DataFrame:
    return xw.select(
        *rollup.ZONE_KEY,
        "grade_level",
        "block_group_geoid",
        (pl.col("num_population") / pl.col("num_size")).alias("share"),
    )


def test_level_overcount_is_per_district_level_and_named_by_the_caller():
    rows = [
        # Elementary: a K and a grade-1 school over the same block group.
        ("0101", "elementary", "k", OV_BG1, 600, 600),
        ("0102", "elementary", "01", OV_BG1, 600, 600),
        # Middle: two schools splitting both block groups at every grade.
        ("0201", "middle", "06", OV_BG1, 600, 600),
        ("0201", "middle", "06", OV_BG2, 100, 400),
        ("0202", "middle", "06", OV_BG2, 300, 400),
    ]
    xw = _level_crosswalk(rows)
    out = rollup.level_overcount(xw, _share_of(xw), "num_size", "pct_x")
    assert out.columns == [*rollup.LEVEL_KEY, "pct_x"]
    assert dict(zip(out["zone_level"], out["pct_x"], strict=True)) == {
        "elementary": 0.5,
        "middle": 0.0,
    }


def test_level_overcount_weights_block_groups_by_their_size():
    # Only BG2 is shared by the split-grade pair; its size decides the share.
    rows = [
        ("0101", "elementary", "k", OV_BG1, 100, 100),
        ("0101", "elementary", "01", OV_BG1, 100, 100),
        ("0101", "elementary", "k", OV_BG2, 300, 300),
        ("0102", "elementary", "01", OV_BG2, 300, 300),
    ]
    xw = _level_crosswalk(rows)
    share = rollup.level_overcount(xw, _share_of(xw), "num_size", "s")["s"][0]
    # 0101 holds BG2 at one of its two grades: 0.5 x 300 counted twice of
    # 100 + 150 + 300 summed.
    assert share == pytest.approx(round(150 / 550, rollup.OVERCOUNT_DECIMALS))


def test_level_overcount_refuses_a_block_group_of_two_sizes():
    xw = _level_crosswalk(
        [
            ("0101", "elementary", "k", OV_BG1, 100, 100),
            ("0102", "elementary", "01", OV_BG1, 100, 120),
        ]
    )
    with pytest.raises(rollup.ZoneRollupError, match="num_size differs"):
        rollup.level_overcount(xw, _share_of(xw), "num_size", "s")


def test_overcount_note_counts_multi_zone_levels():
    overcount = pl.DataFrame(
        {
            "district_code": ["601", "601", "602"],
            "zone_level": ["elementary", "high", "elementary"],
            "s": [0.5, 0.0, 0.0],
        }
    )
    zones = pl.DataFrame(
        {
            "district_code": ["601", "601", "601", "601", "602"],
            "school_code": ["0101", "0102", "0301", "0302", "0101"],
            "zone_level": ["elementary", "elementary", "high", "high", "elementary"],
        }
    )
    note = rollup.overcount_note(overcount, zones, "s", "households")
    assert note["levels_with_two_or_more_zones"] == 2
    assert note["overcounting"] == 1
    assert note["single_zone_levels_overcounting"] == 0
    assert note["largest"] == [{"level": "601/elementary", "share": 0.5}]
    assert "summed 2020 households counted more than once" in note["note"]


def test_overcount_check_sql_names_the_column():
    check = rollup.overcount_check("pct_x", "zone row")
    assert check["name"] == "overcount_is_the_levels" and check["mustBe"] == 0
    assert "COUNT(DISTINCT pct_x) > 1" in check["query"]
    assert "MAX(pct_x) > 0" in check["query"]
    assert "(every zone row of the level carries it)" in check["description"]
