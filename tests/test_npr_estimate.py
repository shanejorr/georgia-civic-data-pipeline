"""Tests for the new_permanent_residents county-total estimate.

The estimate (`num_new_lprs_estimated`) fills the county all-country x
all-class totals OHSS never publishes. These tests pin its math on synthetic
cells: the log-quadratic calibration of the withheld (1-3) cells, the
E[true | rounded r] table, the worst-case bounds, the leave-one-year-out
guard, and which gold rows the estimate may fill.
"""

from __future__ import annotations

import numpy as np
import polars as pl
import pytest

from src.etl.immigration.dhs_ohss.new_permanent_residents import transform as t


def _cells(values: list[int | None], **cols) -> pl.DataFrame:
    """Listed cells of one county-year; None is a withheld `D`."""
    n = len(values)
    return pl.DataFrame(
        {
            "year": [cols.get("year", 2020)] * n,
            "era": [cols.get("era", "C1")] * n,
            "county_fips": [cols.get("county_fips", "13135")] * n,
            "county_name": [cols.get("county_name", "Gwinnett")] * n,
            "value": values,
            "is_withheld": [v is None for v in values],
            "is_rounded": [cols.get("is_rounded", False)] * n,
        },
        schema_overrides={"year": pl.Int32, "value": pl.Int64},
    )


def _power_law_cells(scale: float, k: float, n_withheld: int) -> pl.DataFrame:
    """Exact cells with count(v) = round(scale * v**-k) for v = 4..60, plus Ds."""
    values = [v for v in range(4, 61) for _ in range(round(scale * v**-k))]
    return _cells(values + [None] * n_withheld)


@pytest.fixture(scope="module")
def power_law() -> t.Calibration:
    return t.calibrate(_power_law_cells(1e5, 2.0, 5_000))


class TestRounding:
    def test_ohss_round_half_up_and_d_to_zero(self):
        s = pl.Series("v", [1, 2, 3, 4, 5, 14, 15, 24, 25, None], dtype=pl.Int64)
        got = pl.select(t.ohss_round(pl.lit(s))).to_series().to_list()
        assert got == [0, 0, 0, 0, 10, 10, 20, 20, 30, 0]

    @pytest.mark.parametrize(
        ("r", "window"), [(0, (1, 4)), (10, (5, 14)), (20, (15, 24)), (650, (645, 654))]
    )
    def test_rounding_window(self, r, window):
        assert t.rounding_window(r) == window

    @pytest.mark.parametrize("r", [-10, 5, 15, 3])
    def test_rounding_window_rejects_unrounded_values(self, r):
        with pytest.raises(ValueError):
            t.rounding_window(r)


class TestCalibration:
    def test_recovers_power_law_mean_of_withheld_cells(self, power_law):
        # A power law is a quadratic in log-log with a zero square term, so the
        # fit extrapolates it exactly: mean of 1-3 under v**-2.
        v = np.array([1, 2, 3])
        expected = float((v * v**-2.0).sum() / (v**-2.0).sum())
        assert power_law.mean_withheld == pytest.approx(expected, abs=1e-3)
        # Integer counts perturb the fit slightly; the extrapolation holds.
        assert power_law.log_quadratic[0] == pytest.approx(0.0, abs=1e-2)
        assert power_law.log_quadratic[1] == pytest.approx(-2.0, abs=1e-2)
        assert 1 < power_law.mean_withheld < 3

    def test_expected_rounded_zero_pools_withheld_and_exact_4s(self, power_law):
        n4 = int(np.count_nonzero(power_law.exact == 4))
        nd = power_law.n_withheld
        want = (power_law.mean_withheld * nd + 4 * n4) / (nd + n4)
        value, basis, support = power_law.expectation(0)
        assert value == pytest.approx(want)
        assert basis == "withheld_mean_pooled_with_exact_4s"
        assert support == nd + n4

    def test_window_mean_for_rounded_values(self, power_law):
        window = power_law.exact[(power_law.exact >= 5) & (power_law.exact <= 14)]
        value, basis, support = power_law.expectation(10)
        assert value == pytest.approx(window.mean())
        assert (basis, support) == ("window_mean", window.size)
        assert 5 <= value < 10  # a declining distribution sits low in [5, 14]

    def test_midpoint_when_window_is_thin(self, power_law):
        # No calibration cell above 60: the window for 100 is empty.
        assert power_law.expectation(100) == (99.5, "window_midpoint", 0)
        assert t.WINDOW_MIN_CELLS == 20

    def test_needs_every_calibration_value(self):
        cells = _cells([v for v in range(4, 21) if v != 17] * 30 + [None] * 10)
        with pytest.raises(ValueError, match="Calibration needs"):
            t.calibrate(cells)


class TestCountyTotals:
    def test_withheld_era_estimate_and_bounds(self, power_law):
        est = t.estimate_county_totals(_cells([4, 10, 7, None, None]), power_law)
        row = est.row(0, named=True)
        assert row["published_cell_sum"] == 21
        assert row["withheld_cells"] == 2
        assert row["estimate"] == pytest.approx(21 + 2 * power_law.mean_withheld)
        assert (row["lower_bound"], row["upper_bound"]) == (23, 27)

    def test_rounded_era_estimate_and_bounds(self, power_law):
        cells = _cells([0, 0, 10, 20], era="C3", is_rounded=True)
        row = t.estimate_county_totals(cells, power_law).row(0, named=True)
        e = power_law.expected_true
        assert row["rounded_zero_cells"] == 2
        assert row["estimate"] == pytest.approx(2 * e(0) + e(10) + e(20))
        # [1, 4] per rounded 0, [r - 5, r + 4] otherwise.
        assert (row["lower_bound"], row["upper_bound"]) == (
            1 + 1 + 5 + 15,
            4 + 4 + 14 + 24,
        )
        assert row["lower_bound"] <= row["estimate"] <= row["upper_bound"]

    def test_bounds_guard_fails_loudly(self, power_law):
        est = t.estimate_county_totals(_cells([4, None]), power_law)
        t.assert_within_bounds(est, "estimate", "ok")
        for outside in (pl.col("upper_bound") + 1, pl.col("lower_bound") - 0.5):
            with pytest.raises(ValueError, match="worst-case bounds"):
                t.assert_within_bounds(
                    est.with_columns(outside.alias("estimate")), "estimate", "bad"
                )

    def test_expected_true_table_shape(self, power_law):
        table = t.expected_true_table(power_law, [20, 0, 10, 0, 20, 20, 100])
        assert [r["rounded_value"] for r in table] == [0, 10, 20, 100]
        assert [r["rounded_era_cells"] for r in table] == [2, 1, 3, 1]
        assert set(table[0]) == {
            "rounded_value",
            "true_range",
            "expected_true",
            "basis",
            "calibration_cells",
            "rounded_era_cells",
        }
        assert table[0]["true_range"] == [1, 4]
        assert table[-1]["basis"] == "window_midpoint"
        for row in table:
            lo, hi = row["true_range"]
            assert lo <= row["expected_true"] <= hi


def _synthetic_years(seed: int = 7) -> pl.DataFrame:
    """Withheld-era cells for 2013-2016 x two counties, drawn from v**-2."""
    rng = np.random.default_rng(seed)
    support = np.arange(1, 301)
    p = support**-2.0 / (support**-2.0).sum()
    frames = []
    for year in range(2013, 2017):
        for fips, name in (("13121", "Fulton"), ("13135", "Gwinnett")):
            drawn = rng.choice(support, size=6_000, p=p)
            values = [None if v <= 3 else int(v) for v in drawn]
            frames.append(_cells(values, year=year, county_fips=fips, county_name=name))
    return pl.concat(frames).drop("is_rounded")


class TestLeaveOneYearOut:
    def test_passes_on_a_stable_distribution(self):
        result = t.leave_one_year_out(_synthetic_years())
        assert result["years"] == [2015, 2016]
        assert result["county_years"] == 4
        assert result["inside_bracket"] == 4
        assert result["max_abs_error"] <= t.MAX_HELDOUT_ERROR
        # The raw sum of rounded cells understates: most cells round to 0.
        assert result["rounded_sum_error_range"][1] < 0

    def test_fails_when_error_exceeds_threshold(self, monkeypatch):
        monkeypatch.setattr(t, "MAX_HELDOUT_ERROR", 0.0)
        with pytest.raises(ValueError, match="Leave-one-year-out"):
            t.leave_one_year_out(_synthetic_years())


class TestEstimateColumn:
    def test_fills_only_county_all_by_all(self):
        frame = pl.DataFrame(
            {
                "year": [2024, 2024, 2024, 2024, 2024],
                "county_fips": [None, "13135", "13135", "13135", "13135"],
                "country_of_birth": ["all", "all", "all", "india", "mexico"],
                "class_of_admission": ["all", "all", "diversity", "all", "other"],
                "num_new_lprs": [35_100, None, None, None, 10],
                "detail_level": ["state", "county", "county", "county", "county"],
            },
            schema_overrides={"year": pl.Int64},
        )
        estimates = pl.DataFrame(
            {
                "year": [2024],
                "county_fips": ["13135"],
                t.ESTIMATE_COLUMN: [7_576],
            },
            schema_overrides={"year": pl.Int32},
        )
        out = t.add_estimate_column(frame, estimates)[t.ESTIMATE_COLUMN].to_list()
        # state = published; county all x all = estimate; partial subtotals
        # stay NULL; a published county cell is copied unchanged.
        assert out == [35_100, 7_576, None, None, 10]

    def test_missing_county_estimate_fails(self):
        frame = pl.DataFrame(
            {
                "year": [2024],
                "county_fips": ["13121"],
                "country_of_birth": ["all"],
                "class_of_admission": ["all"],
                "num_new_lprs": [None],
                "detail_level": ["county"],
            },
            schema_overrides={"num_new_lprs": pl.Int64},
        )
        empty = pl.DataFrame(
            {"year": [], "county_fips": [], t.ESTIMATE_COLUMN: []},
            schema={
                "year": pl.Int32,
                "county_fips": pl.Utf8,
                t.ESTIMATE_COLUMN: pl.Int64,
            },
        )
        with pytest.raises(ValueError, match="without an estimate"):
            t.add_estimate_column(frame, empty)
