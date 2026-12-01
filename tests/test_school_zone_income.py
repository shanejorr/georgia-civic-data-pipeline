"""school_zone_income: the zone roll-up math on synthetic inputs (no gold)."""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from src.etl.education.school_zones import _zone_rollup as rollup
from src.etl.education.school_zones.school_zone_income import transform as t

BRACKETS = [f"b{i:02d}" for i in range(1, 17)]


def _counts(**cells: float) -> np.ndarray:
    """One row of 16 bracket counts, e.g. ``_counts(b02=100)``."""
    row = np.zeros((1, 16))
    for name, value in cells.items():
        row[0, int(name[1:]) - 1] = value
    return row


def test_median_interpolates_linearly_inside_the_bracket():
    counts = _counts(b01=100, b02=100, b03=100, b04=100)
    median, _ = t.interpolate(t._cumulative(counts), np.array([0.5]))
    # Half the households are under $15,000: the median is the 10-15k edge.
    assert median[0] == pytest.approx(15_000)
    q, _ = t.interpolate(t._cumulative(counts), np.array([0.375]))
    assert q[0] == pytest.approx(12_500)


def test_median_in_open_top_bracket_is_nan_for_top_coding():
    counts = _counts(b15=40, b16=60)
    median, moe = t.median_and_moe(counts, np.full((1, 16), 25.0), np.array([100.0]))
    assert np.isnan(median[0]) and np.isnan(moe[0])


def test_lower_end_at_zero_share_is_zero_even_with_empty_first_bracket():
    counts = _counts(b05=10, b06=10)
    value, _ = t.interpolate(t._cumulative(counts), np.array([0.0]))
    assert value[0] == 0.0


def test_median_margin_matches_hand_computation():
    # 200 households split between the 10-15k and 15-20k brackets; each
    # bracket's variance 100 (MOE 10), the total's 400. Share below the
    # median: the empty first bracket (zero-cell, kept as the only zero) plus
    # all of the second -> variance 200; proportion form 200 - 0.25*400 = 100,
    # SE(p) = 10 / 1.645 / 200; half-width = SE(p) x 10,000 dollars per unit
    # share -> MOE = 1.645 x that = 500.
    counts = _counts(b02=100, b03=100)
    var = np.full((1, 16), 100.0)
    median, moe = t.median_and_moe(counts, var, np.array([400.0]))
    assert median[0] == pytest.approx(15_000)
    assert moe[0] == pytest.approx(500.0)


def _crosswalk(rows: list[tuple]) -> pl.DataFrame:
    """Crosswalk rows: (grade, block group, population, bg population, share
    of population, households, bg households, share of households)."""
    return pl.DataFrame(
        [("601", "0101", "elementary", *r) for r in rows],
        schema={
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            "zone_level": pl.Utf8,
            "grade_level": pl.Utf8,
            "block_group_geoid": pl.Utf8,
            "num_population": pl.Int64,
            "num_block_group_population": pl.Int64,
            "pct_of_block_group_population": pl.Float64,
            "num_households": pl.Int64,
            "num_block_group_households": pl.Int64,
            "pct_of_block_group_households": pl.Float64,
        },
        orient="row",
    )


BG1, BG2 = "130010001001", "130010001002"


def test_zone_weights_use_household_shares_averaged_over_grades():
    rows = [(g, BG1, 1000, 1000, 1.0, 400, 400, 1.0) for g in ("k", "01", "02")] + [
        (g, BG1, 500, 1000, 0.5, 100, 400, 0.25) for g in ("03", "04", "05")
    ]
    xw = _crosswalk(rows)
    w = rollup.zone_weights(t.household_shares(xw), rollup.grade_variation(xw))
    # Household shares (1.0 x 3 grades + 0.25 x 3) / 6, not population ones.
    assert w["weight"].to_list() == pytest.approx([0.625])
    assert w["zone_differs_by_grade"][0] is True


def test_household_share_falls_back_to_population_without_households():
    # BG2 had people but no 2020 households (a dorm block group).
    rows = [
        ("k", BG1, 800, 1000, 0.8, 200, 400, 0.5),
        ("k", BG2, 300, 600, 0.5, 0, 0, None),
    ]
    shares = t.household_shares(_crosswalk(rows)).sort("block_group_geoid")
    assert shares["share"].to_list() == pytest.approx([0.5, 0.5])
    assert shares["basis"].to_list() == ["households", "population"]


def test_zone_missing_a_grade_counts_zero():
    rows = [
        ("k", BG1, 800, 1000, 0.8, 300, 400, 0.75),
        ("k", BG2, 60, 100, 0.6, 20, 40, 0.5),
        ("01", BG1, 800, 1000, 0.8, 300, 400, 0.75),
    ]
    xw = _crosswalk(rows)
    w = rollup.zone_weights(t.household_shares(xw), rollup.grade_variation(xw))
    got = dict(zip(w["block_group_geoid"], w["weight"], strict=True))
    assert got[BG1] == pytest.approx(0.75)
    assert got[BG2] == pytest.approx(0.25)


def test_weight_basis_fails_when_households_would_be_lost():
    shares = pl.DataFrame(
        {"block_group_geoid": [BG1], "basis": ["none"], "share": [0.0]}
    )
    bgs = pl.DataFrame({"block_group_geoid": [BG1], "households": [12.0]})
    with pytest.raises(t.ZoneIncomeError):
        t.weight_basis(shares, bgs)


def _bg(geoid: str, households: float, aggregate: float | None) -> dict:
    row = {
        "block_group_geoid": geoid,
        "households": households,
        "households_moe": 10.0,
        "aggregate": aggregate,
        "aggregate_moe": None if aggregate is None else 1000.0,
    }
    # Every household in the 50-60k bracket.
    for b in BRACKETS:
        row[b] = households if b == "b10" else 0.0
        row[f"{b}_moe"] = 10.0
    return row


def _estimate(bgs: list[dict], weights: dict[str, float]) -> pl.DataFrame:
    w = pl.DataFrame(
        {
            "district_code": ["601"] * len(weights),
            "school_code": ["0101"] * len(weights),
            "zone_level": ["elementary"] * len(weights),
            "block_group_geoid": list(weights),
            "weight": list(weights.values()),
            "zone_differs_by_grade": [False] * len(weights),
        }
    )
    return t.zone_estimates(w, pl.DataFrame(bgs, infer_schema_length=None))


def test_mean_uses_published_block_groups_when_withheld_share_is_small():
    est = _estimate(
        [_bg(BG1, 1000, 60_000_000.0), _bg(BG2, 5, None)], {BG1: 1.0, BG2: 1.0}
    )
    row = est.row(0, named=True)
    assert row["num_households"] == 1005
    assert row["withheld_share"] == pytest.approx(5 / 1005)
    assert row["mean"] == pytest.approx(60_000.0)
    assert 50_000 <= row["median"] <= 60_000


def test_mean_is_null_when_withheld_block_groups_hold_over_one_percent():
    est = _estimate(
        [_bg(BG1, 1000, 60_000_000.0), _bg(BG2, 20, None)], {BG1: 1.0, BG2: 1.0}
    )
    row = est.row(0, named=True)
    assert row["mean"] is None and row["mean_moe"] is None
    assert row["median"] is not None


def test_income_figures_null_below_the_household_floor():
    est = _estimate([_bg(BG1, 49, 2_940_000.0)], {BG1: 1.0})
    row = est.row(0, named=True)
    assert row["num_households"] == 49
    assert row["median"] is None and row["mean"] is None


def test_cumulative_is_exactly_one_from_the_last_occupied_bracket():
    # Fractional weighted counts whose separately reduced total differs from
    # the running sum in the last bit (review fix: a margin went NULL).
    rng = np.random.default_rng(7)
    counts = rng.random((500, 16)) * rng.random((500, 1)) * 3
    counts[:, 12:] = 0.0  # empty upper brackets, including the open top one
    cum = t._cumulative(counts)
    assert (cum[:, 11:] == 1.0).all()


def test_whole_distribution_interval_stops_at_last_occupied_bracket():
    # Tiny group with huge margins: SE(p) >= 0.5, so the interval is the whole
    # distribution. With nobody in the open top bracket its upper end is the
    # $200,000 edge: MOE = 1.645 x 200,000 / 2.
    counts = _counts(b01=0.1, b02=0.2, b05=0.3, b15=0.4)
    var = np.full((1, 16), 1e6)
    median, moe = t.median_and_moe(counts, var, np.array([1e6]))
    assert not np.isnan(median[0])
    assert moe[0] == pytest.approx(164_500.0)


def _published(median: float) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "district_code": ["601"],
            "households": [1000.0],
            "households_moe": [50.0],
            "aggregate": [56_000_000.0],
            "aggregate_moe": [3_000_000.0],
            "published_median": [median],
            "published_median_moe": [4000.0],
        }
    )


def _counties() -> pl.DataFrame:
    return (
        _published(50_000.0)
        .rename({"district_code": "county_fips"})
        .with_columns(pl.lit("13001").alias("county_fips"))
    )


def test_whole_district_zone_serves_the_published_figures():
    est = _estimate([_bg(BG1, 1000, 56_000_000.0)], {BG1: 1.0})
    sources = pl.DataFrame(
        {
            "district_code": ["601"],
            "school_code": ["0101"],
            "zone_level": ["elementary"],
            "estimate_source": ["school_district"],
            "area_key": ["601"],
        }
    )
    out, check = t.area_estimates(est, sources, _published(54_321.0), _counties())
    row = out.row(0, named=True)
    assert row["estimate_source"] == "school_district"
    assert row["num_households"] == 1000
    assert row["median"] == 54_321.0 and row["median_moe"] == 4000.0
    assert row["mean"] == pytest.approx(56_000.0)
    # Census ratio formula: sqrt(3e6^2 + 56000^2 x 50^2) / 1000.
    assert row["mean_moe"] == pytest.approx((3e6**2 + 56_000**2 * 50**2) ** 0.5 / 1000)
    assert check["zones"] == 1


def test_coded_published_median_fails():
    est = _estimate([_bg(BG1, 1000, 56_000_000.0)], {BG1: 1.0})
    sources = pl.DataFrame(
        {
            "district_code": ["601"],
            "school_code": ["0101"],
            "zone_level": ["elementary"],
            "estimate_source": ["school_district"],
            "area_key": ["601"],
        }
    )
    with pytest.raises(t.ZoneIncomeError):
        t.area_estimates(est, sources, _published(250_001.0), _counties())


def test_estimates_with_margins_larger_than_themselves_are_withheld():
    est = pl.DataFrame(
        {
            "district_code": ["601", "601"],
            "school_code": ["0101", "0102"],
            "zone_level": ["elementary", "elementary"],
            "median": [18_779.0, 60_000.0],
            "median_moe": [51_455.0, 59_999.0],
            "mean": [77_223.0, 70_000.0],
            "mean_moe": [39_134.0, 70_001.0],
        }
    )
    out, withheld = t.withhold_uncertain(est)
    assert out["median"].to_list() == [None, 60_000.0]
    assert out["median_moe"].to_list() == [None, 59_999.0]
    assert out["mean"].to_list() == [77_223.0, None]
    assert out["mean_moe"].to_list() == [39_134.0, None]
    assert withheld["median"] == ["601/0101/elementary"]
    assert withheld["mean"] == ["601/0102/elementary"]


def _acs_rows(medians: list[float], households: float = 100.0) -> list[list]:
    """An ACS block-group API payload: one row per median, every household
    in the 50-60k bracket (B19001_011), sentinel aggregate on the last."""
    from src.etl.education.school_zones.school_zone_income.download import VARIABLES

    header = ["NAME", *VARIABLES, "state", "county", "tract", "block group"]
    rows = [header]
    for i, median in enumerate(medians):
        cells = {v: "0" for v in VARIABLES}
        cells["B19001_001E"] = cells["B19001_011E"] = str(households)
        cells["B19025_001E"] = "-666666666" if i == len(medians) - 1 else "5500000"
        cells["B19013_001E"] = str(median)
        cells["B19013_001M"] = "5000"
        rows.append(
            [f"Block Group {i}", *(cells[v] for v in VARIABLES), "13", "001"]
            + ["000100", str(i)]
        )
    return rows


def test_read_acs_keys_rows_and_nulls_sentinels(tmp_path, monkeypatch):
    import json

    from src.utils.transformers import TransformManifest

    (tmp_path / t.BRONZE_FILES["block_groups"]).write_text(
        json.dumps(_acs_rows([55_000.0, 55_000.0]))
    )
    monkeypatch.setattr(t, "BRONZE_DIR", tmp_path)
    manifest = TransformManifest(topic=t.TOPIC, bronze_dir=tmp_path, gold_dir=tmp_path)
    out = t.read_acs("block_groups", 2027, manifest)
    assert out["block_group_geoid"].to_list() == ["130010001000", "130010001001"]
    assert out["aggregate"].to_list() == [5_500_000.0, None]
    assert out["b10"].to_list() == [100.0, 100.0]


def test_read_acs_fails_when_brackets_do_not_add_to_households(tmp_path, monkeypatch):
    import json

    from src.utils.transformers import TransformManifest

    rows = _acs_rows([55_000.0])
    rows[1][rows[0].index("B19001_001E")] = "101"
    (tmp_path / t.BRONZE_FILES["counties"]).write_text(
        json.dumps([r[:-2] for r in rows])
    )
    monkeypatch.setattr(t, "BRONZE_DIR", tmp_path)
    manifest = TransformManifest(topic=t.TOPIC, bronze_dir=tmp_path, gold_dir=tmp_path)
    with pytest.raises(t.ZoneIncomeError):
        t.read_acs("counties", 2027, manifest)


def _check_frame(published: float, n: int = 40) -> pl.DataFrame:
    """Block groups whose households all sit in the 50-60k bracket (the
    interpolated median is 55,000) with ``published`` as the B19013."""
    row = {"block_group_geoid": "x", "households": 100.0, "households_moe": 20.0}
    for b in BRACKETS:
        row[b] = 100.0 if b == "b10" else 0.0
        row[f"{b}_moe"] = 20.0
    # 2,000: the method's own margin on these brackets, so only the median
    # comparison decides.
    row |= {"published_median": published, "published_median_moe": 2000.0}
    return pl.DataFrame([{**row, "block_group_geoid": f"{i:012d}"} for i in range(n)])


def test_bg_median_check_passes_when_method_matches_published():
    out = t.check_bg_medians(_check_frame(55_500.0))
    assert out["bg_median_check"]["median_abs_relative_error"] < 0.01


def test_bg_median_check_fails_on_a_gross_mismatch():
    # A bracket mix-up would land every median ~25% off.
    with pytest.raises(t.ZoneIncomeError):
        t.check_bg_medians(_check_frame(73_000.0))


def test_top_coded_median_without_a_margin_is_not_withheld():
    est = pl.DataFrame(
        {
            "district_code": ["601"],
            "school_code": ["0101"],
            "zone_level": ["elementary"],
            "median": [float(t.TOP_CODE)],
            "median_moe": [None],
            "mean": [250_000.0],
            "mean_moe": [40_000.0],
        },
        schema_overrides={"median_moe": pl.Float64},
    )
    out, withheld = t.withhold_uncertain(est)
    assert out["median"].to_list() == [float(t.TOP_CODE)]
    assert withheld["median"] == [] and withheld["mean"] == []


def test_limitations_quote_the_run_figures():
    text = t.limitations(
        {
            "bg_p50": 0.0298,
            "area_p50": 0.0103,
            "area_p90": 0.0408,
            "withheld_median": 1,
            "withheld_mean": 0,
            "uncertain_median": 8,
            "uncertain_mean": 3,
            "school_year": "2026-27",
        }
    )
    assert "within 3% of the Census's published median" in text
    assert "1.0% of the published median for half of them and 4.1%" in text
    assert "(NULL: 1 median and no means)" in text
    assert "8 medians with a margin over half the median, 3 means" in text
    assert "the 2026-27 school year" in text


# =============================================================================
# Level overcount (households)
# =============================================================================
def _level(rows: list[tuple]) -> pl.DataFrame:
    """Crosswalk rows of one district level: (school, grade, block group,
    population, bg population, share of population, households, bg
    households, share of households)."""
    return pl.DataFrame(
        [("601", school, "elementary", *r) for school, *r in rows],
        schema={
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            "zone_level": pl.Utf8,
            "grade_level": pl.Utf8,
            "block_group_geoid": pl.Utf8,
            "num_population": pl.Int64,
            "num_block_group_population": pl.Int64,
            "pct_of_block_group_population": pl.Float64,
            "num_households": pl.Int64,
            "num_block_group_households": pl.Int64,
            "pct_of_block_group_households": pl.Float64,
        },
        orient="row",
    )


def _households_overcount(rows: list[tuple]) -> float:
    out = t.household_overcount(_level(rows))
    assert out.columns == ["district_code", "zone_level", t.OVERCOUNT_COLUMN]
    assert out.height == 1
    return out[t.OVERCOUNT_COLUMN][0]


def test_overcount_is_a_share_of_households_not_people():
    # A K and a grade-1 school share only BG2; 0101 also holds BG1 at both
    # grades. BG1 has many people but few households, BG2 the reverse.
    rows = [
        ("0101", "k", BG1, 900, 900, 1.0, 100, 100, 1.0),
        ("0101", "01", BG1, 900, 900, 1.0, 100, 100, 1.0),
        ("0101", "k", BG2, 300, 300, 1.0, 400, 400, 1.0),
        ("0102", "01", BG2, 300, 300, 1.0, 400, 400, 1.0),
    ]
    # 0101 holds BG2 at one of its two grades (weight 0.5), 0102 at its
    # only grade (1.0): 0.5 x 400 households counted twice, of 100 + 0.5 x
    # 400 + 400 summed.
    assert _households_overcount(rows) == pytest.approx(round(200 / 700, 4))


def test_a_block_group_without_households_weighs_nothing():
    # BG2 (people, no 2020 households: its population share stands in) is
    # held by both split-grade schools, but holds no households to double.
    rows = [
        ("0101", "k", BG1, 500, 500, 1.0, 200, 200, 1.0),
        ("0102", "01", BG1, 500, 500, 1.0, 200, 200, 1.0),
        ("0101", "k", BG2, 40, 40, 1.0, 0, 0, None),
        ("0102", "01", BG2, 40, 40, 1.0, 0, 0, None),
    ]
    assert _households_overcount(rows) == 0.5
    alone = [r for r in rows if r[2] == BG2]
    assert _households_overcount(alone) == 0.0


def test_two_whole_district_zones_splitting_the_grades_count_it_twice():
    # A K-2 primary and a 3-5 elementary each covering the whole district
    # (both take the district's published figures): their summed households
    # are the district's twice. A level with one such zone overcounts none.
    whole = [
        (school, g, bg, 100, 100, 1.0, 40, 40, 1.0)
        for school, grades in (("0101", ("k", "01", "02")), ("0102", ("03", "04")))
        for g in grades
        for bg in (BG1, BG2)
    ]
    assert _households_overcount(whole) == 0.5
    one = [r for r in whole if r[0] == "0101"]
    assert _households_overcount(one) == 0.0


def test_served_rows_carry_the_levels_household_overcount():
    est = pl.DataFrame(
        {
            "district_code": ["601"],
            "school_code": ["0101"],
            "zone_level": ["elementary"],
            "num_households": [1000],
            "households_moe": [80.0],
            "median": [61_250.0],
            "median_moe": [4_000.0],
            "mean": [74_310.0],
            "mean_moe": [3_000.0],
            t.OVERCOUNT_COLUMN: [0.4869],
            "estimate_source": ["block_groups"],
            "zone_differs_by_grade": [False],
        }
    )
    gold = t.to_gold(est, 2027)
    assert gold.columns == t.STANDARD_COLUMNS
    assert gold[t.OVERCOUNT_COLUMN].to_list() == [0.4869]


def test_usage_and_quality_check_name_the_household_overcount():
    assert f"whose {t.OVERCOUNT_COLUMN} is above 0" in t.USAGE
    (check,) = [q for q in t.QUALITY_CHECKS if q["name"] == "overcount_is_the_levels"]
    assert f"COUNT(DISTINCT {t.OVERCOUNT_COLUMN}) > 1" in check["query"]
    assert "every zone row of the level" in check["description"]
