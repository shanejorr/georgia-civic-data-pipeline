"""Tests for src/etl/census/acs/_acs.py — the shared ACS transform helpers.

The MOE math and sentinel handling are the error-prone core every census
topic reuses, so they get dedicated coverage (incl. the negative-radicand
fallback of the Census proportion-MOE formula).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import polars as pl
import pytest

from src.etl.census.acs import _acs


class FakeManifest:
    def __init__(self) -> None:
        self.masked: list[tuple[str, int, str]] = []
        self.filtered: list[tuple[int, int, str]] = []

    def record_masked(self, column, count, reason, years=None):  # noqa: ANN001
        self.masked.append((column, count, reason))

    def record_filtered(self, year, count, reason):  # noqa: ANN001
        self.filtered.append((year, count, reason))


# --- read_acs_bronze ---------------------------------------------------------


def test_read_acs_bronze_parses_header_row_json(tmp_path):  # noqa: ANN001
    path = tmp_path / "acs5_2024_counties_b1.json"
    path.write_text(
        json.dumps(
            [
                ["NAME", "B03002_001E", "state", "county"],
                ["Fulton County, Georgia", "1000000", "13", "121"],
                ["Appling County, Georgia", "18500", "13", "001"],
            ]
        )
    )
    df, loss = _acs.read_acs_bronze(path)
    assert df.height == 2
    assert df.schema == {
        "NAME": pl.Utf8,
        "B03002_001E": pl.Utf8,
        "state": pl.Utf8,
        "county": pl.Utf8,
    }
    assert loss == {"raw_rows": 2, "parsed_rows": 2, "format": "json"}


def test_read_acs_bronze_counts_malformed_rows_as_loss(tmp_path):  # noqa: ANN001
    path = tmp_path / "bad.json"
    path.write_text(
        json.dumps(
            [
                ["NAME", "B03002_001E", "state"],
                ["Georgia", "10000000", "13"],
                ["truncated-row", "1"],
            ]
        )
    )
    df, loss = _acs.read_acs_bronze(path)
    assert df.height == 1
    assert loss == {"raw_rows": 2, "parsed_rows": 1, "format": "json"}


def test_require_columns_raises_on_missing_pinned_variable():
    df = pl.DataFrame({"B03002_001E": ["1"], "state": ["13"]})
    with pytest.raises(ValueError, match="B03002_012E"):
        _acs.require_columns(df, ["B03002_001E", "B03002_012E"], "f.json")


# --- assemble_geography ------------------------------------------------------


def test_assemble_geography_one_fk_per_level():
    base = {"state": ["13"], "county": ["121"], "tract": ["011100"]}
    counties = _acs.assemble_geography(pl.DataFrame(base), "counties")
    assert counties["county_fips"].to_list() == ["13121"]
    assert counties["district_code"].to_list() == [None]
    assert counties["tract_geoid"].to_list() == [None]
    assert counties["detail_level"].to_list() == ["county"]

    tracts = _acs.assemble_geography(pl.DataFrame(base), "tracts")
    assert tracts["tract_geoid"].to_list() == ["13121011100"]
    assert tracts["county_fips"].to_list() == [None]

    states = _acs.assemble_geography(pl.DataFrame({"state": ["13"]}), "states")
    assert states["county_fips"].to_list() == [None]
    assert states["tract_geoid"].to_list() == [None]
    assert states["detail_level"].to_list() == ["state"]


def test_assemble_geography_districts_carries_raw_sdu():
    df = pl.DataFrame({"state": ["13"], "school district (unified)": ["01380"]})
    out = _acs.assemble_geography(df, "districts")
    assert out["_sdu_code"].to_list() == ["01380"]
    assert out["district_code"].to_list() == [None]  # mapped later
    assert out["detail_level"].to_list() == ["district"]


# --- sentinels ---------------------------------------------------------------


def test_null_sentinels_masks_and_records():
    manifest = FakeManifest()
    df = pl.DataFrame(
        {"population_count": [1000, -666666666, -555555555, 0]},
        schema={"population_count": pl.Int64},
    )
    out = _acs.null_sentinels(df, ["population_count"], manifest, 2024)
    assert out["population_count"].to_list() == [1000, None, None, 0]
    assert manifest.masked == [
        (
            "population_count",
            2,
            "ACS annotation sentinel (suppressed/inapplicable/controlled)",
        )
    ]


def test_null_sentinels_noop_records_nothing():
    manifest = FakeManifest()
    df = pl.DataFrame({"x": [1, 2]}, schema={"x": pl.Int64})
    out = _acs.null_sentinels(df, ["x"], manifest, 2024)
    assert out["x"].to_list() == [1, 2]
    assert manifest.masked == []


# --- MOE math ----------------------------------------------------------------


def test_moe_sum_is_sqrt_sum_of_squares():
    df = pl.DataFrame({"a": [3.0, None], "b": [4.0, 5.0]})
    out = df.with_columns(_acs.moe_sum("a", "b").alias("moe"))
    assert out["moe"][0] == pytest.approx(5.0)
    assert out["moe"][1] is None  # NULL propagates — never understate


def test_moe_sum_zero_estimate_rule_keeps_only_largest_zero_margin():
    # Census rule (opt-in via estimates=): every non-zero-estimate margin
    # enters the quadrature sum; of the zero-estimate cells only the LARGEST
    # margin does. Default (no estimates=) stays the plain sqrt-sum-of-squares.
    df = pl.DataFrame(
        {
            "e1": [0, 0, 5, None, 0],
            "e2": [0, 0, 0, 0, 0],
            "e3": [0, 7, 7, 7, 7],
            "m1": [14, 14, 3, 3, 14],
            "m2": [9, 9, 9, 9, None],
            "m3": [14, 4, 4, 4, 4],
        }
    )
    out = df.with_columns(
        _acs.moe_sum("m1", "m2", "m3", estimates=["e1", "e2", "e3"]).alias("moe"),
        _acs.moe_sum("m1", "m2", "m3").alias("naive"),
    )
    # all member estimates zero -> just the largest zero-cell margin
    assert out["moe"][0] == pytest.approx(14.0)
    # e3 non-zero (4) + the largest of the two zero-cell margins (14, not 9)
    assert out["moe"][1] == pytest.approx(math.sqrt(4**2 + 14**2))
    # e1/e3 non-zero (3, 4) + the single zero cell (9)
    assert out["moe"][2] == pytest.approx(math.sqrt(3**2 + 4**2 + 9**2))
    # a NULL estimate cannot be classified: its margin enters in full
    assert out["moe"][3] == pytest.approx(math.sqrt(3**2 + 9**2 + 4**2))
    # a NULL margin still NULLs the aggregate (never understate)
    assert out["moe"][4] is None
    # default path unchanged: every margin in quadrature
    assert out["naive"][0] == pytest.approx(math.sqrt(14**2 + 9**2 + 14**2))
    assert out["naive"][4] is None


def test_moe_sum_rejects_non_parallel_estimates():
    with pytest.raises(ValueError, match="parallel"):
        _acs.moe_sum("m1", "m2", estimates=["e1"])


AW_GA = 19  # Georgia's 2021-2024 average weight (_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA)


def _ratio(df: pl.DataFrame, avg_weight: float = AW_GA) -> pl.Series:
    return df.select(
        _acs.moe_ratio(
            pl.col("num"),
            pl.col("den"),
            pl.col("mn"),
            pl.col("md"),
            avg_weight=avg_weight,
        ).alias("moe_p")
    )["moe_p"]


def _old_moe_ratio(
    num: pl.Expr, den: pl.Expr, moe_num: pl.Expr, moe_den: pl.Expr
) -> pl.Expr:
    """The pre-boundary-model moe_ratio, verbatim: the interior-row reference."""
    p = num / den
    fallback = (moe_num.pow(2) + p.pow(2) * moe_den.pow(2)).sqrt() / den
    primary = (moe_num.pow(2) - p.pow(2) * moe_den.pow(2)).sqrt() / den
    return (
        pl.when(den.is_null() | (den == 0))
        .then(None)
        .when((moe_num * den) <= (num * moe_den))
        .then(fallback)
        .otherwise(primary)
    )


def _boundary(den: float, aw: float) -> float:
    r = min(2.3 * aw / den, 0.5)
    return 1.645 * math.sqrt(r * (1 - r) * aw / den)


def test_moe_ratio_requires_keyword_avg_weight():
    df = pl.DataFrame({"num": [1.0], "den": [4.0], "mn": [1.0], "md": [1.0]})
    with pytest.raises(TypeError):
        df.select(
            _acs.moe_ratio(pl.col("num"), pl.col("den"), pl.col("mn"), pl.col("md"))
        )
    with pytest.raises(TypeError):
        df.select(
            _acs.moe_ratio(
                pl.col("num"), pl.col("den"), pl.col("mn"), pl.col("md"), AW_GA
            )
        )


def test_moe_ratio_primary_formula():
    # ACS handbook shape: p=0.25, MOE_num=10, MOE_den=20, den=400.
    df = pl.DataFrame({"num": [100.0], "den": [400.0], "mn": [10.0], "md": [20.0]})
    expected = math.sqrt(10.0**2 - 0.25**2 * 20.0**2) / 400.0
    assert _ratio(df)[0] == pytest.approx(expected)


def test_moe_ratio_negative_radicand_falls_back_to_plus_form():
    # MOE_num^2 < p^2 * MOE_den^2 → the '+' fallback per Census guidance.
    df = pl.DataFrame({"num": [300.0], "den": [400.0], "mn": [5.0], "md": [50.0]})
    p = 300.0 / 400.0
    expected = math.sqrt(5.0**2 + p**2 * 50.0**2) / 400.0
    assert _ratio(df)[0] == pytest.approx(expected)


def test_moe_ratio_full_share_takes_boundary_model_not_zero_radicand_fallback():
    # num == den with equal margins (p = 1): the '-' form collapses to 0.0
    # and the old '+' fallback served sqrt(2) * 447 / 782 = 0.81 on the
    # Telfair tract 9501.01 hispanic cell (2022). A 100% estimate now takes
    # the Census 0%/100% model like a 0% one; a one-person cell still lands
    # above 1.0, which the caller's mask NULLs.
    df = pl.DataFrame(
        {
            "num": [782.0, 1.0],
            "den": [782.0, 1.0],
            "mn": [447.0, 4.0],
            "md": [447.0, 4.0],
        }
    )
    out = _ratio(df)
    assert out[0] == pytest.approx(_boundary(782, AW_GA))
    assert out[0] == pytest.approx(0.0589, abs=5e-5)
    assert out[1] == pytest.approx(1.645 * math.sqrt(0.25 * AW_GA))
    assert out[1] > 1.0


def test_moe_ratio_zero_radicand_branch_is_exact_under_float_rounding():
    # True radicand exactly zero (n*b == a*d) but the Float64 evaluation of
    # a^2 - (n/d)^2 * b^2 rounds to a tiny POSITIVE number, which let the
    # subtraction form run and serve a ~1e-08 margin (poverty gold, tract
    # 13089023437 white 2022 and tract 13077170405 native_american 2024).
    # The branch must be decided on the exact product comparison instead.
    df = pl.DataFrame(
        {
            "num": [9.0, 10.0],
            "den": [21.0, 11.0],
            "mn": [9.0, 20.0],
            "md": [21.0, 22.0],
        }
    )
    # Guard the premise: the rounded radicand is positive on these inputs.
    rounded = df.with_columns(
        (
            pl.col("mn").pow(2)
            - (pl.col("num") / pl.col("den")).pow(2) * pl.col("md").pow(2)
        ).alias("r")
    )
    assert (rounded["r"] > 0).all()
    out = _ratio(df)
    # DeKalb tract cell: the '+' fallback, 0.606092, not 5.7e-09.
    assert out[0] == pytest.approx(math.sqrt(81 + (9 / 21) ** 2 * 441) / 21)
    assert out[0] == pytest.approx(0.606092, abs=1e-6)
    # Coweta tract cell: the fallback exceeds 1.0, so the caller's mask NULLs it.
    assert out[1] == pytest.approx(math.sqrt(400 + (10 / 11) ** 2 * 484) / 11)
    assert out[1] > 1.0


def test_moe_ratio_null_on_zero_or_null_denominator():
    df = pl.DataFrame(
        {
            "num": [1.0, 1.0, 0.0, 0.0],
            "den": [0.0, None, 0.0, None],
            "mn": [1.0, 1.0, 1.0, 1.0],
            "md": [1.0, 1.0, 1.0, 1.0],
        }
    )
    assert _ratio(df).to_list() == [None, None, None, None]


# --- 0% / 100% boundary model ------------------------------------------------


def test_average_person_weight_pins_every_served_vintage():
    assert _acs.ACS5_AVERAGE_PERSON_WEIGHT_GA == {
        2020: 18,
        2021: 19,
        2022: 19,
        2023: 19,
        2024: 19,
    }
    assert set(_acs.VINTAGES) <= set(_acs.ACS5_AVERAGE_PERSON_WEIGHT_GA)
    # A new vintage must be pinned by hand, never defaulted.
    with pytest.raises(KeyError):
        _acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[2025]


def test_moe_boundary_proportion_census_worked_example():
    # Census VRE documentation worked example: New Mexico, AW 13, a
    # percentage base of 6,000 estimated at 0% -> MOE 0.5% (one decimal).
    df = pl.DataFrame({"den": [6000]})
    out = df.select(_acs.moe_boundary_proportion(pl.col("den"), 13).alias("m"))["m"]
    assert out[0] == pytest.approx(0.00539, abs=5e-6)
    assert round(100 * out[0], 1) == 0.5


def test_moe_boundary_proportion_georgia_example():
    # 266 foreign-born residents, 0 uninsured (2024 S2701 tract cell): the
    # Census publishes +/-16.3 points; the old formula gave 14 / 266.
    df = pl.DataFrame({"den": [266.0]})
    out = df.select(_acs.moe_boundary_proportion(pl.col("den"), AW_GA).alias("m"))["m"]
    assert out[0] == pytest.approx(0.1629, abs=5e-5)
    assert out[0] == pytest.approx(_boundary(266, AW_GA))
    via_ratio = _ratio(
        pl.DataFrame({"num": [0.0], "den": [266.0], "mn": [14.0], "md": [60.0]})
    )
    assert via_ratio[0] == pytest.approx(0.1629, abs=5e-5)
    assert 14 / 266 == pytest.approx(0.0526, abs=5e-5)  # the old, half-width value


def test_moe_boundary_proportion_caps_r_at_half_for_small_bases():
    # 2.3 * 19 / Y exceeds 0.5 below Y = 87.4, so R is capped at 0.5.
    dens = [50.0, 87.0, 88.0, 12.0, 13.0]
    df = pl.DataFrame({"den": dens})
    out = df.select(_acs.moe_boundary_proportion(pl.col("den"), AW_GA).alias("m"))["m"]
    for got, y in zip(out, dens):
        assert got == pytest.approx(_boundary(y, AW_GA))
    assert out[0] == pytest.approx(1.645 * math.sqrt(0.25 * AW_GA / 50))
    uncapped_r = 2.3 * AW_GA / 50
    assert uncapped_r > 0.5  # the cap binds: 0.874 would give a narrower margin
    assert out[0] > 1.645 * math.sqrt(uncapped_r * (1 - uncapped_r) * AW_GA / 50)
    assert 2.3 * AW_GA / 30 > 1  # below ~44 people R(1 - R) would go negative
    # Capped bases of <= 12 people exceed 1.0 (the caller's mask NULLs them).
    assert out[3] > 1.0
    assert out[4] < 1.0


def test_moe_boundary_proportion_null_on_empty_base():
    df = pl.DataFrame({"den": [0.0, None, -5.0]})
    out = df.select(_acs.moe_boundary_proportion(pl.col("den"), AW_GA).alias("m"))["m"]
    assert out.to_list() == [None, None, None]


def test_moe_ratio_full_share_is_symmetric_with_zero_share():
    # MOE(p) = MOE(1 - p): a 100% cell gets the same margin as a 0% cell of
    # the same base, whatever the component margins are.
    df = pl.DataFrame(
        {
            "num": [0.0, 266.0, 0.0, 6000.0],
            "den": [266.0, 266.0, 6000.0, 6000.0],
            "mn": [14.0, 60.0, 30.0, 900.0],
            "md": [60.0, 60.0, 900.0, 900.0],
        }
    )
    out = _ratio(df)
    assert out[0] == pytest.approx(out[1])
    assert out[2] == pytest.approx(out[3])
    assert out[2] == pytest.approx(_boundary(6000, AW_GA))


def test_moe_ratio_boundary_uses_the_weight_passed():
    df = pl.DataFrame({"num": [0.0], "den": [266.0], "mn": [14.0], "md": [60.0]})
    assert _ratio(df, avg_weight=18)[0] == pytest.approx(_boundary(266, 18))
    assert _ratio(df, avg_weight=18)[0] < _ratio(df, avg_weight=19)[0]


def test_moe_ratio_boundary_keeps_null_component_margin_null():
    # A controlled/masked component margin never gains a fabricated margin,
    # even where the model itself would not need it.
    df = pl.DataFrame(
        {
            "num": [0.0, 500.0, 0.0],
            "den": [500.0, 500.0, 500.0],
            "mn": [None, 30.0, 12.0],
            "md": [40.0, None, None],
        }
    )
    assert _ratio(df).to_list() == [None, None, None]


def test_moe_ratio_interior_rows_unchanged_from_the_old_formula():
    # Every 0 < p < 1 row keeps the approximation bit-for-bit, both branches
    # included; only p in {0, 1} moved to the model.
    rows = {
        "num": [100.0, 300.0, 9.0, 10.0, 1.0, 5999.0, 3.0, 450.0, None, 7.0],
        "den": [400.0, 400.0, 21.0, 11.0, 2.0, 6000.0, 1000.0, 452.0, 50.0, 8.0],
        "mn": [10.0, 5.0, 9.0, 20.0, 2.0, 80.0, 4.0, 91.3, 3.0, None],
        "md": [20.0, 50.0, 21.0, 22.0, 2.0, 80.0, 60.0, 90.0, 3.0, 5.0],
    }
    df = pl.DataFrame(rows)
    new = _ratio(df)
    old = df.select(
        _old_moe_ratio(pl.col("num"), pl.col("den"), pl.col("mn"), pl.col("md"))
    ).to_series()
    assert new.to_list() == old.to_list()

    boundary = pl.DataFrame(
        {
            "num": [0.0, 40.0],
            "den": [40.0, 40.0],
            "mn": [12.0, 30.0],
            "md": [30.0, 30.0],
        }
    )
    assert (
        _ratio(boundary).to_list()
        != boundary.select(
            _old_moe_ratio(pl.col("num"), pl.col("den"), pl.col("mn"), pl.col("md"))
        )
        .to_series()
        .to_list()
    )


def test_moe_boundary_proportion_sql_matches_the_polars_helper():
    duckdb = pytest.importorskip("duckdb")
    dens = [6, 13, 50, 87, 88, 266, 782, 6000, 250000]
    years = [2020, 2021, 2024]
    rows = [(y, d) for y in years for d in dens]
    con = duckdb.connect()
    con.execute("CREATE TABLE t (year INTEGER, den BIGINT)")
    con.executemany("INSERT INTO t VALUES (?, ?)", rows)
    got = con.execute(
        f"SELECT year, den, {_acs.moe_boundary_proportion_sql('den')} FROM t"
        " ORDER BY year, den"
    ).fetchall()
    for year, den, moe in got:
        aw = _acs.ACS5_AVERAGE_PERSON_WEIGHT_GA[year]
        want = pl.DataFrame({"den": [den]}).select(
            _acs.moe_boundary_proportion(pl.col("den"), aw)
        )[0, 0]
        assert moe == pytest.approx(want, rel=1e-12)
    assert "WHEN 2020 THEN 18" in _acs.average_weight_sql()
    assert "WHEN 2024 THEN 19" in _acs.average_weight_sql()


def test_null_moe_over_one_masks_degenerate_cells():
    manifest = FakeManifest()
    df = pl.DataFrame({"rate_moe": [0.2, 1.5, None]})
    out = _acs.null_moe_over_one(df, ["rate_moe"], manifest, 2022)
    assert out["rate_moe"].to_list() == [0.2, None, None]
    assert manifest.masked[0][:2] == ("rate_moe", 1)


# --- SDU mapping -------------------------------------------------------------


def test_sdu_to_district_code_maps_and_drops(monkeypatch):  # noqa: ANN001
    mapping = pl.DataFrame(
        {
            "district_census_id": ["00060", "00090"],
            "district_code": ["601", "602"],
        }
    )
    monkeypatch.setattr(_acs, "load_standard_district_map", lambda: mapping)
    manifest = FakeManifest()
    df = pl.DataFrame(
        {
            "_sdu_code": ["00060", "00090", "99997"],  # 99997 = census-only SDU
            "value": [1, 2, 3],
        }
    )
    out = _acs.sdu_to_district_code(df, manifest, 2024)
    assert out.sort("district_code")["district_code"].to_list() == ["601", "602"]
    assert "_sdu_code" not in out.columns
    assert manifest.filtered[0][0] == 2024
    assert manifest.filtered[0][1] == 1
    assert "99997" in manifest.filtered[0][2]


def test_sdu_to_district_code_caps_drops(monkeypatch):  # noqa: ANN001
    mapping = pl.DataFrame({"district_census_id": ["00060"], "district_code": ["601"]})
    monkeypatch.setattr(_acs, "load_standard_district_map", lambda: mapping)
    df = pl.DataFrame({"_sdu_code": [f"9{i:04d}" for i in range(7)]})
    with pytest.raises(ValueError, match="cap 5"):
        _acs.sdu_to_district_code(df, FakeManifest(), 2024)


@pytest.mark.data
def test_load_standard_district_map_is_unique_on_live_dim():
    """The real districts dimension supports the 1:1 standard-district map."""
    if not Path("data/gold/education/_dimensions/districts.parquet").exists():
        pytest.skip("local gold not hydrated: districts dimension absent")
    mapping = _acs.load_standard_district_map()
    assert mapping.height >= 175  # ~180 standard districts
    assert mapping["district_census_id"].n_unique() == mapping.height
    assert mapping["district_code"].n_unique() == mapping.height


def test_subject_bronze_file_name_uses_the_subject_prefix():
    from src.etl.census.acs._acs import bronze_file_name, subject_bronze_file_name

    assert (
        subject_bronze_file_name(2024, "counties", 1)
        == "acs5subject_2024_counties_b1.json"
    )
    assert subject_bronze_file_name(2020, "states") == "acs5subject_2020_states_b1.json"
    # The two families must stay distinguishable by name in a shared directory.
    assert subject_bronze_file_name(2024, "counties") != bronze_file_name(
        2024, "counties"
    )


# --- census-level reader (src/etl/census/_readers.py) ------------------------


def test_acs_reexports_the_census_level_reader():
    """_acs keeps its established names; the implementation is census-level."""
    from src.etl.census import _readers

    assert _acs.read_acs_bronze is _readers.read_census_api_json
    assert _acs.require_columns is _readers.require_columns


# --- merge_batches -----------------------------------------------------------


class BatchManifest(FakeManifest):
    def __init__(self) -> None:
        super().__init__()
        self.read_loss: list[tuple[int, str, int, int]] = []
        self.files: list[tuple[str, int, str, int, list[str]]] = []

    def record_read_loss(self, year, file, raw_rows, parsed_rows):  # noqa: ANN001
        if parsed_rows < raw_rows:
            self.read_loss.append((year, file, raw_rows, parsed_rows))

    def record_file(self, path, year, era, bronze_rows, bronze_columns):  # noqa: ANN001
        self.files.append((Path(path).name, year, era, bronze_rows, bronze_columns))


def _write_batch(tmp_path: Path, name: str, rows: list[list[str]]) -> Path:
    path = tmp_path / name
    path.write_text(json.dumps(rows))
    return path


def _county_batches(tmp_path: Path) -> list[Path]:
    """Two county batches; batch 2 lists the geographies in a different order."""
    b1 = _write_batch(
        tmp_path,
        "acs5_2024_counties_b1.json",
        [
            ["NAME", "X_001E", "X_001M", "state", "county"],
            ["Appling County, Georgia", "10", "2", "13", "001"],
            ["Fulton County, Georgia", "30", "4", "13", "121"],
        ],
    )
    b2 = _write_batch(
        tmp_path,
        "acs5_2024_counties_b2.json",
        [
            ["NAME", "X_002E", "X_002M", "state", "county"],
            ["Fulton County, Georgia", "31", "5", "13", "121"],
            ["Appling County, Georgia", "11", "3", "13", "001"],
        ],
    )
    return [b1, b2]


def test_merge_batches_joins_on_geography_not_row_position(tmp_path):  # noqa: ANN001
    manifest = BatchManifest()
    out = _acs.merge_batches(_county_batches(tmp_path), 2024, "counties", manifest)
    assert out.columns == [
        "NAME",
        "X_001E",
        "X_001M",
        "state",
        "county",
        "X_002E",
        "X_002M",
    ]
    fulton = out.filter(pl.col("county") == "121").row(0, named=True)
    assert (fulton["X_001E"], fulton["X_002E"]) == ("30", "31")
    appling = out.filter(pl.col("county") == "001").row(0, named=True)
    assert (appling["X_001E"], appling["X_002E"]) == ("10", "11")
    # Every file recorded once, in path order, with the default "acs5" label.
    assert [(f[0], f[1], f[2], f[3]) for f in manifest.files] == [
        ("acs5_2024_counties_b1.json", 2024, "acs5", 2),
        ("acs5_2024_counties_b2.json", 2024, "acs5", 2),
    ]
    assert manifest.files[1][4] == ["NAME", "X_002E", "X_002M", "state", "county"]
    assert manifest.read_loss == []


def test_merge_batches_single_batch_passes_through(tmp_path):  # noqa: ANN001
    manifest = BatchManifest()
    b1 = _county_batches(tmp_path)[0]
    out = _acs.merge_batches([b1], 2024, "counties", manifest)
    assert out.height == 2
    assert len(manifest.files) == 1


def test_merge_batches_uses_the_level_join_keys(tmp_path):  # noqa: ANN001
    """Tracts join on state + county + tract: the same tract code in two
    counties is two geographies, not a collision."""
    header = ["NAME", "state", "county", "tract"]
    b1 = _write_batch(
        tmp_path,
        "acs5_2024_tracts_b1.json",
        [
            [*header[:1], "X_001E", *header[1:]],
            ["Tract 1; Appling", "1", "13", "001", "000100"],
            ["Tract 1; Fulton", "2", "13", "121", "000100"],
        ],
    )
    b2 = _write_batch(
        tmp_path,
        "acs5_2024_tracts_b2.json",
        [
            [*header[:1], "X_002E", *header[1:]],
            ["Tract 1; Fulton", "20", "13", "121", "000100"],
            ["Tract 1; Appling", "10", "13", "001", "000100"],
        ],
    )
    out = _acs.merge_batches([b1, b2], 2024, "tracts", BatchManifest())
    fulton = out.filter(pl.col("county") == "121").row(0, named=True)
    assert (fulton["X_001E"], fulton["X_002E"]) == ("2", "20")


def test_merge_batches_hard_fails_on_a_lost_row(tmp_path):  # noqa: ANN001
    b1, _ = _county_batches(tmp_path)
    b2 = _write_batch(
        tmp_path,
        "acs5_2024_counties_b2.json",
        [
            ["NAME", "X_002E", "state", "county"],
            ["Fulton County, Georgia", "31", "13", "121"],
        ],
    )
    manifest = BatchManifest()
    with pytest.raises(ValueError, match="batch join lost rows"):
        _acs.merge_batches([b1, b2], 2024, "counties", manifest)
    assert manifest.files == []  # nothing recorded for a rejected merge


def test_merge_batches_hard_fails_on_a_name_mismatch(tmp_path):  # noqa: ANN001
    b1, _ = _county_batches(tmp_path)
    b2 = _write_batch(
        tmp_path,
        "acs5_2024_counties_b2.json",
        [
            ["NAME", "X_002E", "state", "county"],
            ["Fulton County, Georgia", "31", "13", "121"],
            ["Bacon County, Georgia", "11", "13", "001"],
        ],
    )
    with pytest.raises(ValueError, match="NAME mismatch"):
        _acs.merge_batches([b1, b2], 2024, "counties", BatchManifest())


def test_merge_batches_rejects_duplicate_geographies(tmp_path):  # noqa: ANN001
    b1, _ = _county_batches(tmp_path)
    b2 = _write_batch(
        tmp_path,
        "acs5_2024_counties_b2.json",
        [
            ["NAME", "X_002E", "state", "county"],
            ["Fulton County, Georgia", "31", "13", "121"],
            ["Fulton County, Georgia", "31", "13", "121"],
        ],
    )
    with pytest.raises(pl.exceptions.ComputeError):
        _acs.merge_batches([b1, b2], 2024, "counties", BatchManifest())


def test_merge_batches_requires_name_and_join_keys(tmp_path):  # noqa: ANN001
    b1, _ = _county_batches(tmp_path)
    b2 = _write_batch(
        tmp_path,
        "acs5_2024_counties_b2.json",
        [["NAME", "X_002E", "state"], ["Fulton County, Georgia", "31", "13"]],
    )
    with pytest.raises(ValueError, match=r"\['county'\]"):
        _acs.merge_batches([b1, b2], 2024, "counties", BatchManifest())


def test_merge_batches_expected_batch_count(tmp_path):  # noqa: ANN001
    paths = _county_batches(tmp_path)
    with pytest.raises(ValueError, match="expected 3 batch files"):
        _acs.merge_batches(paths, 2024, "counties", BatchManifest(), expected_batches=3)
    out = _acs.merge_batches(
        paths, 2024, "counties", BatchManifest(), expected_batches=2
    )
    assert out.height == 2


def test_merge_batches_rejects_an_empty_batch_list():
    with pytest.raises(ValueError, match="no batch files for counties 2024"):
        _acs.merge_batches([], 2024, "counties", BatchManifest())


def test_merge_batches_per_batch_columns(tmp_path):  # noqa: ANN001
    paths = _county_batches(tmp_path)
    out = _acs.merge_batches(
        paths,
        2024,
        "counties",
        BatchManifest(),
        batch_columns=[["X_001E", "X_001M"], ["X_002E", "X_002M"]],
    )
    assert out.height == 2
    # A pinned variable missing from ITS batch file hard-fails, naming the file.
    with pytest.raises(ValueError, match=r"acs5_2024_counties_b2\.json.*X_003E"):
        _acs.merge_batches(
            paths,
            2024,
            "counties",
            BatchManifest(),
            batch_columns=[["X_001E"], ["X_003E"]],
        )
    with pytest.raises(ValueError, match="1 batch column lists for 2 batch files"):
        _acs.merge_batches(
            paths, 2024, "counties", BatchManifest(), batch_columns=[["X_001E"]]
        )


def test_merge_batches_fixed_era_label(tmp_path):  # noqa: ANN001
    manifest = BatchManifest()
    _acs.merge_batches(
        _county_batches(tmp_path), 2024, "counties", manifest, era="b16005"
    )
    assert [f[2] for f in manifest.files] == ["b16005", "b16005"]


def test_merge_batches_era_callable_sees_the_merged_frame(tmp_path):  # noqa: ANN001
    seen: list[list[str]] = []

    def detect(merged: pl.DataFrame) -> str:
        seen.append(merged.columns)
        return "era_2022_plus" if "X_002E" in merged.columns else "era_old"

    manifest = BatchManifest()
    _acs.merge_batches(
        _county_batches(tmp_path), 2024, "counties", manifest, era=detect
    )
    assert len(seen) == 1 and "X_001E" in seen[0] and "X_002E" in seen[0]
    assert [f[2] for f in manifest.files] == ["era_2022_plus", "era_2022_plus"]

    def reject(merged: pl.DataFrame) -> str:
        raise ValueError("no era signature matches")

    manifest = BatchManifest()
    with pytest.raises(ValueError, match="no era signature"):
        _acs.merge_batches(
            _county_batches(tmp_path), 2024, "counties", manifest, era=reject
        )
    assert manifest.files == []  # a rejected era records no file


def test_merge_batches_records_read_loss_per_file(tmp_path):  # noqa: ANN001
    b1, _ = _county_batches(tmp_path)
    b2 = _write_batch(
        tmp_path,
        "acs5_2024_counties_b2.json",
        [
            ["NAME", "X_002E", "state", "county"],
            ["Fulton County, Georgia", "31", "13", "121"],
            ["Appling County, Georgia", "11", "13", "001"],
            ["truncated"],
        ],
    )
    manifest = BatchManifest()
    _acs.merge_batches([b1, b2], 2024, "counties", manifest)
    assert manifest.read_loss == [(2024, "acs5_2024_counties_b2.json", 3, 2)]
