"""school_zone_population: the zone roll-up, withholding and run checks on
synthetic inputs (no gold)."""

from __future__ import annotations

import json

import polars as pl
import pytest

from src.etl.education.school_zones.school_zone_population import download as dl
from src.etl.education.school_zones.school_zone_population import transform as t
from src.utils.transformers import TransformManifest

BG1, BG2 = "130010001001", "130010001002"
ZONE = {"district_code": "601", "school_code": "0101", "zone_level": "elementary"}


def _manifest(tmp_path) -> TransformManifest:
    return TransformManifest(topic=t.TOPIC, bronze_dir=tmp_path, gold_dir=tmp_path)


def _acs_payload(rows: list[dict[str, tuple[str, str]]]) -> list[list[str]]:
    """A block-group API payload: per row, {cell: (estimate, margin)}; cells
    not given are 0 with margin 15 (the ACS zero-estimate margin)."""
    header = ["NAME", *dl.VARIABLES, "state", "county", "tract", "block group"]
    out = [header]
    for i, cells in enumerate(rows):
        values = {v: ("0" if v.endswith("E") else "15") for v in dl.VARIABLES}
        for cell, (est, moe) in cells.items():
            values[f"{cell}E"], values[f"{cell}M"] = est, moe
        out.append(
            [f"Block Group {i}", *(values[v] for v in dl.VARIABLES)]
            + ["13", "001", "000100", str(i)]
        )
    return out


def _read(tmp_path, monkeypatch, rows) -> pl.DataFrame:
    (tmp_path / t.BRONZE_FILES["block_groups"]).write_text(
        json.dumps(_acs_payload(rows))
    )
    monkeypatch.setattr(t, "BRONZE_DIR", tmp_path)
    return t.read_acs("block_groups", 2027, _manifest(tmp_path))


# =============================================================================
# Bronze
# =============================================================================
def test_age_brackets_are_the_census_topic_cells():
    assert dl.AGE_BRACKET_CELLS == {
        "all": ["B01001_001"],
        "5_17": [
            "B01001_004",
            "B01001_005",
            "B01001_006",
            "B01001_028",
            "B01001_029",
            "B01001_030",
        ],
    }


def test_verify_labels_passes_and_fails_on_drift():
    live = {}
    for cell, label in dl.CELL_LABELS.items():
        live[f"{cell}E"] = {"label": label}
        live[f"{cell}M"] = {"label": label.replace("Estimate!!", "Margin of Error!!")}
    dl.verify_labels(live)
    live["B01001_005E"] = {"label": "Estimate!!Total:!!Male:!!10 to 15 years"}
    with pytest.raises(dl.LabelDriftError, match="B01001_005E"):
        dl.verify_labels(live)


def test_read_acs_sums_5_17_and_nulls_controlled_margins(tmp_path, monkeypatch):
    out = _read(
        tmp_path,
        monkeypatch,
        [
            {
                "B01001_001": ("1000", "200"),
                "B01001_004": ("100", "30"),
                "B01001_028": ("50", "40"),
            },
            {"B01001_001": ("800", "-555555555"), "B01001_030": ("20", "9")},
        ],
    )
    assert out["block_group_geoid"].to_list() == ["130010001000", "130010001001"]
    assert out["pop_all"].to_list() == [1000.0, 800.0]
    assert out["pop_all_moe"].to_list() == [200.0, None]
    assert out["pop_5_17"].to_list() == [150.0, 20.0]
    # Zero-estimate rule: of the four zero cells only one 15 enters.
    assert out["pop_5_17_moe"][0] == pytest.approx((30**2 + 40**2 + 15**2) ** 0.5)
    assert out["pop_5_17_moe"][1] == pytest.approx((9**2 + 15**2) ** 0.5)


def test_read_acs_fails_when_5_17_exceeds_the_total(tmp_path, monkeypatch):
    with pytest.raises(t.ZonePopulationError, match="5-17 above the total"):
        _read(
            tmp_path,
            monkeypatch,
            [{"B01001_001": ("100", "20"), "B01001_004": ("101", "20")}],
        )


def test_state_totals_must_agree_across_files():
    def frame(total: float) -> pl.DataFrame:
        return pl.DataFrame({"pop_all": [total], "pop_5_17": [10.0]})

    t.check_state_totals({"a": frame(100.0), "b": frame(100.0)})
    with pytest.raises(t.ZonePopulationError, match="state totals differ"):
        t.check_state_totals({"a": frame(100.0), "b": frame(101.0)})


# =============================================================================
# Weights and the block-group roll-up
# =============================================================================
def _crosswalk(rows: list[tuple]) -> pl.DataFrame:
    """Crosswalk rows of one zone: (grade, block group, population, block
    group population, share of population, share of land)."""
    return pl.DataFrame(
        [(*ZONE.values(), *r) for r in rows],
        schema={
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            "zone_level": pl.Utf8,
            "grade_level": pl.Utf8,
            "block_group_geoid": pl.Utf8,
            "num_population": pl.Int64,
            "num_block_group_population": pl.Int64,
            "pct_of_block_group_population": pl.Float64,
            "pct_of_block_group_area": pl.Float64,
        },
        orient="row",
    )


def _bgs(**pops: tuple[float, float, float, float]) -> pl.DataFrame:
    """Block groups: {geoid: (all, all margin, 5-17, 5-17 margin)}."""
    return pl.DataFrame(
        [(k, *v) for k, v in pops.items()],
        schema=[
            "block_group_geoid",
            "pop_all",
            "pop_all_moe",
            "pop_5_17",
            "pop_5_17_moe",
        ],
        orient="row",
    )


LAND = pl.DataFrame({"block_group_geoid": [BG1, BG2], "bg_land_sq_mi": [10.0, 4.0]})


def test_rollup_averages_population_and_land_shares_over_grades():
    # BG1 is wholly in the zone at both grades (half its land); BG2 is half
    # in it at grade k only (a fifth of its land).
    xw = _crosswalk(
        [
            ("k", BG1, 600, 600, 1.0, 0.5),
            ("01", BG1, 600, 600, 1.0, 0.5),
            ("k", BG2, 200, 400, 0.5, 0.2),
        ]
    )
    bgs = _bgs(**{BG1: (1000.0, 200.0, 180.0, 40.0), BG2: (400.0, 100.0, 60.0, 30.0)})
    row = t.zone_rollup(xw, bgs, LAND).row(0, named=True)
    # BG2's weight: (0.5 + 0) / 2 grades.
    assert row["pop_all"] == pytest.approx(1000 + 0.25 * 400)
    assert row["pop_all_var"] == pytest.approx(200**2 + (0.25 * 100) ** 2)
    assert row["pop_5_17"] == pytest.approx(180 + 0.25 * 60)
    assert row["land_sq_mi"] == pytest.approx(10 * 0.5 + 4 * 0.1)
    assert row["zone_differs_by_grade"] is True


def test_land_only_difference_between_grades_flags_the_zone():
    # The same people at both grades, but at grade 01 the zone also holds
    # an empty block worth 0.02 sq mi of BG1's land (0.2% of 10 sq mi).
    xw = _crosswalk(
        [("k", BG1, 600, 600, 1.0, 0.500), ("01", BG1, 600, 600, 1.0, 0.502)]
    )
    bgs = _bgs(**{BG1: (1000.0, 200.0, 180.0, 40.0)})
    row = t.zone_rollup(xw, bgs, LAND).row(0, named=True)
    assert row["zone_differs_by_grade"] is True
    assert row["land_sq_mi"] == pytest.approx(10 * 0.501)
    # Under the served 0.001 sq mi precision the zone is the same area.
    tiny = _crosswalk(
        [("k", BG1, 600, 600, 1.0, 0.50000), ("01", BG1, 600, 600, 1.0, 0.50005)]
    )
    assert t.zone_rollup(tiny, bgs, LAND)["zone_differs_by_grade"][0] is False


def _level(rows: list[tuple]) -> pl.DataFrame:
    """Crosswalk rows of one district level: (school, grade, block group,
    population, block group population, share of population)."""
    return pl.DataFrame(
        [
            ("601", school, "elementary", grade, bg, n, total, share, share)
            for school, grade, bg, n, total, share in rows
        ],
        schema={
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            "zone_level": pl.Utf8,
            "grade_level": pl.Utf8,
            "block_group_geoid": pl.Utf8,
            "num_population": pl.Int64,
            "num_block_group_population": pl.Int64,
            "pct_of_block_group_population": pl.Float64,
            "pct_of_block_group_area": pl.Float64,
        },
        orient="row",
    )


def _overcount(rows: list[tuple]) -> float:
    out = t.level_overcount(_level(rows))
    assert out.height == 1
    return out["pct_level_overcounted"][0]


def test_zones_partitioning_their_homes_overcount_nothing():
    # Two K-1 schools split BG1 60/40 at every grade; one holds all of BG2.
    rows = [
        (school, g, BG1, n, 600, n / 600)
        for g in ("k", "01")
        for school, n in (("0101", 360), ("0102", 240))
    ] + [("0102", g, BG2, 400, 400, 1.0) for g in ("k", "01")]
    assert _overcount(rows) == 0.0


def test_split_grade_schools_over_the_same_homes_count_them_twice():
    # A K primary and a grade-1 school both draw all of BG1 and BG2.
    rows = [
        ("0101", "k", BG1, 600, 600, 1.0),
        ("0101", "k", BG2, 400, 400, 1.0),
        ("0102", "01", BG1, 600, 600, 1.0),
        ("0102", "01", BG2, 400, 400, 1.0),
    ]
    assert _overcount(rows) == 0.5
    # Only BG2 is shared (0101 also draws BG1 at both grades): the 400
    # people there are counted twice out of 600 + 400 + 400 summed.
    partial = [
        ("0101", "k", BG1, 600, 600, 1.0),
        ("0101", "01", BG1, 600, 600, 1.0),
        ("0101", "k", BG2, 400, 400, 1.0),
        ("0102", "01", BG2, 400, 400, 1.0),
    ]
    # 0101 holds BG2 at one of its two grades (weight 0.5): summed 600 +
    # 200 + 400 = 1200, covered 1000, so 200 / 1200.
    assert _overcount(partial) == pytest.approx(round(200 / 1200, 4))


def test_a_phased_rezoning_counts_each_home_once():
    # BG1 moves from 0101 to 0102 at grade 01 (0101 keeps it at k only;
    # each school serves both grades elsewhere): held once, in parts.
    rows = [
        ("0101", "k", BG1, 600, 600, 1.0),
        ("0102", "01", BG1, 600, 600, 1.0),
        ("0101", "k", BG2, 200, 400, 0.5),
        ("0101", "01", BG2, 200, 400, 0.5),
        ("0102", "k", BG2, 200, 400, 0.5),
        ("0102", "01", BG2, 200, 400, 0.5),
    ]
    assert _overcount(rows) == 0.0


def test_water_only_block_group_adds_no_land():
    xw = _crosswalk([("k", BG1, 600, 600, 1.0, 1.0), ("k", BG2, 0, 0, None, None)])
    bgs = _bgs(**{BG1: (1000.0, 200.0, 180.0, 40.0), BG2: (0.0, 14.0, 0.0, 14.0)})
    row = t.zone_rollup(xw, bgs, LAND).row(0, named=True)
    assert row["land_sq_mi"] == pytest.approx(10.0)
    assert row["pop_all"] == pytest.approx(1000.0)


def test_weight_basis_fails_when_acs_people_would_be_lost():
    xw = _crosswalk([("k", BG2, 0, 0, None, 0.5)])
    bgs = _bgs(**{BG2: (35.0, 30.0, 0.0, 14.0)})
    with pytest.raises(t.ZonePopulationError, match="no 2020 weight"):
        t.weight_basis(xw, bgs)
    ok = _bgs(**{BG2: (0.0, 14.0, 0.0, 14.0)})
    assert t.weight_basis(xw, ok) == {"none": {"block_groups": 1, "acs_population": 0}}


# =============================================================================
# Whole areas, served rows and withholding
# =============================================================================
def _estimate(**values: float) -> pl.DataFrame:
    base = {
        **{k: [v] for k, v in ZONE.items()},
        "zone_differs_by_grade": [False],
        "pop_all": [1000.0],
        "pop_all_var": [400.0],
        "pop_5_17": [200.0],
        "pop_5_17_var": [100.0],
        "land_sq_mi": [2.5],
        "pct_level_overcounted": [0.0],
    }
    base.update({k: [v] for k, v in values.items()})
    return pl.DataFrame(base)


def _published(code_col: str, code: str, all_moe: float | None) -> pl.DataFrame:
    return pl.DataFrame(
        {
            code_col: [code],
            "pop_all": [1100.0],
            "pop_all_moe": [all_moe],
            "pop_5_17": [210.0],
            "pop_5_17_moe": [25.0],
        },
        schema_overrides={"pop_all_moe": pl.Float64},
    )


def test_whole_district_zone_serves_published_figures_with_controlled_margin():
    sources = pl.DataFrame(
        {
            **{k: [v] for k, v in ZONE.items()},
            "estimate_source": ["school_district"],
            "area_key": ["601"],
        }
    )
    out, check = t.area_estimates(
        _estimate(),
        sources,
        _published("district_code", "601", None),
        _published("county_fips", "13001", 40.0),
    )
    row = out.row(0, named=True)
    assert row["estimate_source"] == "school_district"
    assert row["pop_all"] == 1100.0 and row["pop_all_var"] is None
    assert row["pop_5_17"] == 210.0 and row["pop_5_17_var"] == pytest.approx(625.0)
    assert row["land_sq_mi"] == 2.5  # land stays the crosswalk's
    assert check["all"]["zones"] == 1
    assert check["all"]["max_abs_relative_error"] == pytest.approx(100 / 1100, abs=1e-4)


def _served_input(**values: float) -> pl.DataFrame:
    """An area_estimates output: the roll-up plus its estimate_source."""
    return _estimate(**values).with_columns(
        pl.lit("block_groups").alias("estimate_source")
    )


def test_served_rows_derive_density_and_withhold_uncertain_estimates():
    long = t.to_long(_served_input(pop_5_17=30.0, pop_5_17_var=1600.0), 2027)
    served, withheld = t.withhold_uncertain(long)
    by = {r["age_bracket"]: r for r in served.iter_rows(named=True)}
    assert by["all"]["num_population"] == 1000
    assert by["all"]["num_population_moe"] == 20
    assert by["all"]["population_per_sq_mi"] == pytest.approx(400.0)
    assert by["all"]["population_per_sq_mi_moe"] == pytest.approx(8.0)
    # 5-17: 30 +/- 40, so the estimate, margin and densities go; land stays.
    assert by["5_17"]["num_population"] is None
    assert by["5_17"]["num_population_moe"] is None
    assert by["5_17"]["population_per_sq_mi"] is None
    assert by["5_17"]["land_area_sq_mi"] == 2.5
    assert withheld["counts"] == {"all": 0, "5_17": 1}
    assert withheld["zones"]["5_17"] == ["601/0101/elementary"]


def test_controlled_margin_is_served_null_not_withheld():
    long = t.to_long(_served_input(pop_all_var=None), 2027)
    served, withheld = t.withhold_uncertain(long)
    row = served.filter(pl.col("age_bracket") == "all").row(0, named=True)
    assert row["num_population"] == 1000 and row["num_population_moe"] is None
    assert row["population_per_sq_mi_moe"] is None
    assert withheld["counts"]["all"] == 0


# =============================================================================
# Run checks
# =============================================================================
def _two_school_district(published_total: float, *, extension: bool = False):
    """A district whose grade k is split between schools 0101 (BG1) and 0102
    (BG2); returns district_totals' inputs."""
    xw = pl.DataFrame(
        {
            "district_code": ["601", "601"],
            "school_code": ["0101", "0102"],
            "zone_level": ["elementary", "elementary"],
            "grade_level": ["k", "k"],
            "block_group_geoid": [BG1, BG2],
            "num_population": [600, 400],
            "num_block_group_population": [600, 400],
            "pct_of_block_group_population": [1.0, 1.0],
        }
    )
    bgs = _bgs(**{BG1: (620.0, 50.0, 90.0, 20.0), BG2: (410.0, 40.0, 70.0, 20.0)})
    keys = xw.select("district_code", "school_code", "zone_level")
    sources = keys.with_columns(pl.lit("block_groups").alias("estimate_source"))
    served = keys.with_columns(
        pl.lit("all").alias("age_bracket"),
        pl.Series("num_population", [620, 410]),
    )
    districts = pl.DataFrame({"district_code": ["601"], "pop_all": [published_total]})
    universe = pl.DataFrame(
        {
            "district_code": ["601"],
            "grade_level": ["k"],
            "universe_pop": [1000],
            "extension": [extension],
        }
    )
    return xw, bgs, sources, served, districts, universe


def test_district_totals_pass_when_zones_add_to_the_published_total():
    result = t.district_totals(*_two_school_district(1030.0))
    assert result["tested_grades"] == 1
    assert result["tested_gap_max_abs"] == pytest.approx(0.0)


def test_district_totals_fail_on_a_large_gap():
    with pytest.raises(t.ZonePopulationError, match="far from their district"):
        t.district_totals(*_two_school_district(900.0))


def test_district_totals_report_extension_grades_without_testing_them():
    result = t.district_totals(*_two_school_district(900.0, extension=True))
    assert result["tested_grades"] == 0
    assert [r["grade"] for r in result["extension_grades_not_tested"]] == ["k"]


def _polygons(tmp_path, monkeypatch, area_sq_mi: float) -> None:
    folder = tmp_path / "year=2027"
    folder.mkdir()
    pl.DataFrame(
        {
            "district_code": ["601", "601"],
            "school_code": ["0101", "0101"],
            "grade_low": ["k", "03"],
            "grade_high": ["02", "05"],
            "area_sq_mi": [area_sq_mi, 1.0],
        }
    ).write_parquet(folder / "zones.parquet")
    monkeypatch.setattr(t, "ZONES_DIR", tmp_path)


def _served_land(land: float) -> tuple[pl.DataFrame, pl.DataFrame]:
    xw = pl.DataFrame(
        {**{k: [v, v] for k, v in ZONE.items()}, "grade_level": ["k", "04"]}
    )
    served = pl.DataFrame(
        {
            **{k: [v] for k, v in ZONE.items()},
            "age_bracket": ["all"],
            "land_area_sq_mi": [land],
        }
    )
    return xw, served


def test_land_within_its_polygon_passes(tmp_path, monkeypatch):
    _polygons(tmp_path, monkeypatch, 5.0)
    result = t.land_vs_polygon(*_served_land(5.2), 2027)
    # The bound is the largest grade's polygon area: k's 5.0, not 4's 1.0.
    assert result["ratio_max"] == pytest.approx(1.04)


def test_land_far_beyond_its_polygon_fails(tmp_path, monkeypatch):
    _polygons(tmp_path, monkeypatch, 5.0)
    with pytest.raises(t.ZonePopulationError, match="above its polygon"):
        t.land_vs_polygon(*_served_land(6.0), 2027)


def test_census_age_check_counts_differences(tmp_path, monkeypatch):
    pl.DataFrame(
        {
            "district_code": ["601", "601", "602", "602"],
            "age_bracket": ["all", "5_17", "all", "5_17"],
            "population_count": [1100, 210, 500, 90],
        }
    ).write_parquet(tmp_path / "districts.parquet")
    monkeypatch.setattr(t, "CENSUS_AGE_GOLD", tmp_path)
    districts = pl.DataFrame(
        {
            "district_code": ["601", "602"],
            "pop_all": [1100.0, 501.0],
            "pop_5_17": [210.0, 90.0],
        }
    )
    result = t.census_age_check(districts)
    assert result["all"]["differing"] == 1
    assert result["all"]["max_abs_difference"] == 1.0
    assert result["5_17"]["differing"] == 0


# =============================================================================
# Contract
# =============================================================================
def test_limitations_quote_the_run_figures():
    text = t.limitations(
        {
            "school_year": "2026-27",
            "withheld_all": 0,
            "withheld_5_17": 2,
            "uncertain_all": 0,
            "uncertain_5_17": 7,
            "controlled": 295,
        }
    )
    assert "no rows for all ages and 2 rows for ages 5-17)" in text
    assert "no rows for all ages and 7 rows for ages 5-17 with a margin" in text
    assert "those all-ages rows have none (295 zones)" in text
    assert "the 2026-27 school year" in text


def test_usage_gives_the_pooled_density_formula():
    assert "SUM(num_population) / SUM(land_area_sq_mi)" in t.USAGE
    assert "never average population_per_sq_mi" in t.USAGE
    assert "whose pct_level_overcounted is 0" in t.USAGE


def test_served_rows_carry_the_levels_overcount():
    long = t.to_long(_served_input(pct_level_overcounted=0.25), 2027)
    assert long["pct_level_overcounted"].to_list() == [0.25, 0.25]
