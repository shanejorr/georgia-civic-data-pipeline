"""Tests for the shared deportation_data helpers (deportation_data/_shared.py).

The disclosure-control helper is the piece every immigration transform relies
on, so each of its rules gets its own test with a hand-built county frame.
"""

from __future__ import annotations

from datetime import date

import polars as pl
import pytest

from src.etl.immigration.deportation_data import _shared as sh

# =============================================================================
# Vocabularies
# =============================================================================


class TestCitizenship:
    def test_named_other_unknown(self):
        raw = pl.Series(
            "c",
            [
                "Mexico",
                " GUATEMALA ",
                "China, Peoples Republic of",
                "Latvia",
                "UNKNOWN",
                None,
            ],
        )
        out = (
            pl.DataFrame({"c": raw})
            .select(sh.citizenship_key_expr("c").alias("k"))["k"]
            .to_list()
        )
        assert out == ["mexico", "guatemala", "china", "other", "unknown", "unknown"]

    def test_effective_map_covers_every_observed_value(self):
        raw = pl.Series("c", ["MEXICO", "LATVIA", "LATVIA", "UNKNOWN"])
        m = sh.effective_map(raw, sh.citizenship_key_expr("c"))
        assert m == {"MEXICO": "mexico", "LATVIA": "other", "UNKNOWN": "unknown"}

    def test_vocabulary_has_twenty_two_named_countries(self):
        named = set(sh.CITIZENSHIP_COUNTRIES.values())
        assert len(named) == 22
        assert sh.CITIZENSHIP_VALUES[-2:] == ["other", "unknown"]


# =============================================================================
# Calendar keys and time frames
# =============================================================================


class TestCalendar:
    def test_parse_datetime_nulls_impossible_text(self):
        df = pl.DataFrame(
            {"d": ["2024-03-05 10:11:12", "2022-10-01", "06/14/0002 03:10 PM", None]}
        )
        out = df.select(sh.parse_datetime("d").alias("d"))["d"].to_list()
        assert out == [date(2024, 3, 5), date(2022, 10, 1), None, None]

    def test_add_calendar_keys(self):
        df = pl.DataFrame({"d": [date(2022, 10, 1), date(2026, 8, 6)]})
        out = sh.add_calendar_keys(df, "d")
        assert out["year"].dtype == pl.Int32
        assert out["year"].to_list() == [2022, 2026]
        assert out["month"].to_list() == ["10", "08"]

    def test_state_time_frame_partial_years(self):
        tf = sh.state_time_frame((date(2022, 10, 1), date(2023, 2, 15)))
        months = tf.filter(pl.col("month") != "all").sort(["year", "month"])
        assert months["month"].to_list() == ["10", "11", "12", "01", "02"]
        assert tf.filter(pl.col("month") == "all")["year"].sort().to_list() == [
            2022,
            2023,
        ]

    def test_county_time_frame_is_annual(self):
        tf = sh.county_time_frame((date(2022, 10, 1), date(2024, 1, 1)))
        assert tf["year"].to_list() == [2022, 2023, 2024]
        assert set(tf["month"].to_list()) == {"all"}


class _Manifest:
    def __init__(self):
        self.filtered: list[tuple[int, int, str]] = []

    def record_filtered(self, year, count, reason):
        self.filtered.append((year, count, reason))


class TestCoverage:
    def test_filter_to_coverage_records_each_drop(self):
        m = _Manifest()
        df = pl.DataFrame(
            {
                "d": [
                    date(2021, 12, 1),
                    date(2022, 10, 1),
                    date(2026, 8, 6),
                    date(2026, 9, 4),
                    None,
                ]
            }
        )
        kept = sh.filter_to_coverage(df, "d", sh.ICE_COVERAGE, m)
        assert kept["d"].to_list() == [date(2022, 10, 1), date(2026, 8, 6)]
        reasons = {r for _, _, r in m.filtered}
        assert any("before coverage start" in r for r in reasons)
        assert any("after coverage end" in r for r in reasons)
        assert any("missing" in r for r in reasons)
        assert sum(n for _, n, _ in m.filtered) == 3


# =============================================================================
# Cube + grid
# =============================================================================


class TestCubeAndGrid:
    def _events(self):
        return pl.DataFrame(
            {
                "year": [2024, 2024, 2024, 2024],
                "month": ["01", "01", "02", "02"],
                "demographic": ["male", "female", "male", None],
                "flag": [1, 0, 1, 1],
            },
            schema={
                "year": pl.Int32,
                "month": pl.Utf8,
                "demographic": pl.Utf8,
                "flag": pl.Int64,
            },
        )

    def test_cube_produces_every_marginal(self):
        cube = sh.cube_aggregate(
            self._events(),
            ["year"],
            ["month", "demographic"],
            [pl.len().alias("n"), pl.col("flag").sum().alias("f")],
        )

        def get(mo, de):
            return cube.filter((pl.col("month") == mo) & (pl.col("demographic") == de))

        assert (
            get("all", "all")["n"].item() == 4
        )  # the NULL-gender row counts toward all
        assert get("all", "male")["n"].item() == 2
        assert get("02", "all")["n"].item() == 2
        assert get("02", "male")["f"].item() == 1
        # NULL demographic never becomes its own row.
        assert cube.filter(pl.col("demographic").is_null()).height == 0

    def test_grid_fill_and_orphan_guard(self):
        tf = sh.state_time_frame((date(2024, 1, 1), date(2024, 2, 1)))
        grid = sh.complete_grid(tf, {"demographic": ["all", "female", "male"]})
        assert grid.height == (2 + 1) * 3
        cube = sh.cube_aggregate(
            self._events(), ["year"], ["month", "demographic"], [pl.len().alias("n")]
        )
        filled = sh.fill_grid(grid, cube, ["year", "month", "demographic"], ["n"])
        assert filled.height == grid.height
        assert (
            filled.filter(
                (pl.col("month") == "02") & (pl.col("demographic") == "female")
            )["n"].item()
            == 0
        )
        bad = cube.with_columns(pl.lit("unknown").alias("demographic")).head(1)
        with pytest.raises(ValueError, match="outside the grid"):
            sh.fill_grid(grid, bad, ["year", "month", "demographic"], ["n"])

    def test_county_grid_covers_all_counties(self):
        counties = [f"131{i:02d}" for i in range(159)]
        grid = sh.complete_grid(
            sh.county_time_frame((date(2023, 1, 1), date(2024, 1, 1))),
            {"demographic": ["all"]},
            counties,
        )
        assert grid.height == 159 * 2


# =============================================================================
# Disclosure control
# =============================================================================


def _county_frame(values: dict[str, list], years=None, counties=None, extra=None):
    n = len(next(iter(values.values())))
    data = {
        "detail_level": ["county"] * n,
        "year": years or [2024] * n,
        "county_fips": counties or [f"131{i:02d}" for i in range(n)],
    }
    data.update(extra or {})
    data.update(values)
    return pl.DataFrame(data)


class TestSuppressCountyCells:
    def test_primary_nulls_zero_through_four_and_reports(self):
        df = _county_frame({"num": [0, 3, 5, 40]})
        out, s = sh.suppress_county_cells(df, count_cols=["num"])
        assert out["num"].to_list() == [None, None, 5, 40]
        assert s.cells_withheld["num"] == 2
        assert s.nonzero_cells_withheld["num"] == 1
        assert s.people_withheld["num"] == 3
        assert s.people_total["num"] == 48

    def test_state_rows_untouched(self):
        df = pl.DataFrame(
            {
                "detail_level": ["state", "county"],
                "year": [2024, 2024],
                "county_fips": [None, "13121"],
                "num": [2, 2],
            }
        )
        out, _ = sh.suppress_county_cells(df, count_cols=["num"])
        assert out.filter(pl.col("detail_level") == "state")["num"].item() == 2
        assert out.filter(pl.col("detail_level") == "county")["num"].item() is None

    def test_complement_rule_hides_small_remainder(self):
        # 98 of 100 declined -> two not declined is disclosive; 50 of 100 is fine.
        # A third county already NULL on num keeps the geography rule quiet.
        df = _county_frame(
            {"den": [100, 100, 100], "num": [98, 50, 2], "rate": [0.98, 0.5, 0.02]}
        )
        out, s = sh.suppress_county_cells(
            df, count_cols=["den", "num"], derived={"rate": ("num", "den")}
        )
        assert out["num"].to_list() == [None, 50, None]
        assert out["rate"].to_list() == [None, 0.5, None]
        assert out["den"].to_list() == [100, 100, 100]
        assert s.secondary_cells["num"] == 1

    def test_complement_rule_applies_to_bare_pairs(self):
        # Same pair published side by side with no rate column: the remainder
        # 100 - 98 is still derivable, so the numerator goes all the same.
        df = _county_frame({"den": [100, 100, 100], "num": [98, 50, 2]})
        out, s = sh.suppress_county_cells(
            df, count_cols=["den", "num"], complements=[("num", "den")]
        )
        assert out["num"].to_list() == [None, 50, None]
        assert out["den"].to_list() == [100, 100, 100]
        assert s.secondary_cells["num"] == 1

    def test_complement_pair_must_be_count_cols(self):
        df = _county_frame({"den": [100], "num": [98]})
        with pytest.raises(ValueError, match="complement pair"):
            sh.suppress_county_cells(
                df, count_cols=["den"], complements=[("num", "den")]
            )

    def test_dependent_rate_and_average_nulled_with_components(self):
        df = _county_frame(
            {
                "den": [3, 20, 0],
                "num": [1, 10, 0],
                "rate": [0.33, 0.5, None],
                "avg": [12.0, 30.0, None],
            }
        )
        out, _ = sh.suppress_county_cells(
            df,
            count_cols=["den", "num"],
            derived={"rate": ("num", "den"), "avg": (None, "den")},
        )
        assert out["rate"].to_list() == [None, 0.5, None]
        assert out["avg"].to_list() == [None, 30.0, None]

    def test_partition_rule_hides_the_total(self):
        # One county-year: total 30 = a 20 + b 7 + c 3. c is primary-suppressed;
        # the TOTAL goes (else 30 - 27 recovers c) and the parts stay.
        df = _county_frame(
            {"num": [30, 20, 7, 3]},
            counties=["13121"] * 4,
            extra={"custody": ["all", "a", "b", "c"]},
        )
        out, s = sh.suppress_county_cells(
            df, count_cols=["num"], partition_col="custody"
        )
        got = dict(zip(out["custody"], out["num"], strict=True))
        assert got == {"all": None, "a": 20, "b": 7, "c": None}
        assert s.secondary_cells["num"] == 1

    def test_partition_rule_hides_two_null_residual(self):
        # Two parts withheld (2 and 1) beside a published total and part:
        # 12 - 9 = 3 says "at least one person" about the withheld pair, so
        # the total goes and the published part stays.
        df = _county_frame(
            {"num": [12, 9, 2, 1]},
            counties=["13121"] * 4,
            extra={"custody": ["all", "a", "b", "c"]},
        )
        out, s = sh.suppress_county_cells(
            df, count_cols=["num"], partition_col="custody"
        )
        got = dict(zip(out["custody"], out["num"], strict=True))
        assert got == {"all": None, "a": 9, "b": None, "c": None}
        assert s.secondary_cells["num"] == 1

    def test_partition_rule_hides_total_even_for_zero_parts(self):
        # all = a = 20 with two zero parts: the zeros are withheld (0-4 rule)
        # and so is the total — a NULL total must never signal "1-4 combined",
        # so it goes whenever any part does, zeros included.
        df = _county_frame(
            {"num": [20, 20, 0, 0]},
            counties=["13121"] * 4,
            extra={"custody": ["all", "a", "b", "c"]},
        )
        out, s = sh.suppress_county_cells(
            df, count_cols=["num"], partition_col="custody"
        )
        got = dict(zip(out["custody"], out["num"], strict=True))
        assert got == {"all": None, "a": 20, "b": None, "c": None}
        assert s.secondary_cells["num"] == 1

    def test_partition_rule_total_survives_only_with_every_part(self):
        # Every part published (all >= 5): the total stays and equals their sum.
        df = _county_frame(
            {"num": [40, 20, 12, 8]},
            counties=["13121"] * 4,
            extra={"custody": ["all", "a", "b", "c"]},
        )
        out, s = sh.suppress_county_cells(
            df, count_cols=["num"], partition_col="custody"
        )
        got = dict(zip(out["custody"], out["num"], strict=True))
        assert got == {"all": 40, "a": 20, "b": 12, "c": 8}
        assert s.secondary_cells["num"] == 0

    def test_partition_rule_skipped_when_total_is_hidden(self):
        df = _county_frame(
            {"num": [4, 2, 2]},
            counties=["13121"] * 3,
            extra={"custody": ["all", "a", "b"]},
        )
        out, s = sh.suppress_county_cells(
            df, count_cols=["num"], partition_col="custody"
        )
        assert out["num"].to_list() == [None, None, None]
        assert s.secondary_cells["num"] == 0

    def test_geography_rule_hides_a_second_county(self):
        # Same year, three counties: one is primary-suppressed, so the smallest
        # published county is hidden too (the state total sits beside the file).
        df = _county_frame({"num": [2, 6, 50]})
        out, s = sh.suppress_county_cells(df, count_cols=["num"])
        assert out["num"].to_list() == [None, None, 50]
        assert s.secondary_cells["num"] == 1

    def test_geography_rule_not_triggered_with_two_nulls(self):
        df = _county_frame({"num": [2, 1, 6, 50]})
        out, s = sh.suppress_county_cells(df, count_cols=["num"])
        assert out["num"].to_list() == [None, None, 6, 50]
        assert s.secondary_cells["num"] == 0

    def test_geography_rule_is_per_year_and_part(self):
        df = _county_frame(
            {"num": [2, 6, 9, 9]},
            years=[2023, 2023, 2024, 2024],
            counties=["13001", "13003", "13001", "13003"],
        )
        out, _ = sh.suppress_county_cells(df, count_cols=["num"])
        assert out.sort(["year", "county_fips"])["num"].to_list() == [None, None, 9, 9]

    def test_component_not_in_count_cols_is_an_error(self):
        df = _county_frame({"den": [10], "rate": [0.5]})
        with pytest.raises(ValueError, match="count_cols"):
            sh.suppress_county_cells(
                df, count_cols=["den"], derived={"rate": ("num", "den")}
            )

    def test_summary_share(self):
        df = _county_frame({"num": [3, 0, 97]})
        _, s = sh.suppress_county_cells(df, count_cols=["num"])
        assert s.people_withheld["num"] == 3
        assert s.share_withheld("num") == pytest.approx(0.03)


class TestNullThinAverages:
    def test_thin_averages_are_nulled_at_any_grain(self):
        df = pl.DataFrame(
            {
                "detail_level": ["state", "state", "county"],
                "n": [1, 5, 4],
                "avg": [43.2, 30.0, 12.0],
            }
        )
        out, masked = sh.null_thin_averages(df, {"avg": "n"})
        assert out["avg"].to_list() == [None, 30.0, None]
        assert masked == {"avg": 2}

    def test_zero_n_is_left_to_the_transform(self):
        # N = 0 rows already carry a NULL average (nothing to average); the
        # helper only acts on 1..4.
        df = pl.DataFrame(
            {"n": [0], "avg": [None]}, schema={"n": pl.Int64, "avg": pl.Float64}
        )
        out, masked = sh.null_thin_averages(df, {"avg": "n"})
        assert masked == {"avg": 0}
