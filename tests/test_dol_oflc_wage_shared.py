"""Tests for the DOL OFLC wage-offer helpers (dol_oflc/_wage_shared.py).

The three wage topics (h2a_wage_offers, h2b_wage_offers, h1b_wage_offers)
share the position weighting, the gold shape, the wage-row selection and the
quality checks; each rule gets a small hand-built case here.
"""

from __future__ import annotations

import duckdb
import polars as pl
import pytest

from src.etl.immigration.dol_oflc import _wage_shared as ws
from src.utils.transformers import TransformManifest


def _apps(rows: list[tuple]) -> pl.DataFrame:
    """year, county_fips, occ, wage (str), unit, certified, case."""
    return pl.DataFrame(
        rows,
        schema={
            "year": pl.Int32,
            "county_fips": pl.Utf8,
            "occ": pl.Utf8,
            "wage_raw": pl.Utf8,
            "unit": pl.Utf8,
            "_certified": pl.Int64,
            "case": pl.Utf8,
        },
        orient="row",
    )


def _manifest(tmp_path) -> TransformManifest:
    return TransformManifest(topic="t", bronze_dir=tmp_path, gold_dir=tmp_path)


# 159 county codes (13001, 13003, ...) standing in for the counties dimension,
# which lives in gold and so is absent in CI.
COUNTY_FIPS = [f"13{2 * i + 1:03d}" for i in range(159)]


@pytest.fixture(autouse=True)
def _counties(monkeypatch):
    monkeypatch.setattr(ws, "georgia_county_fips", lambda: COUNTY_FIPS)


class TestPositionWeighting:
    def test_mean_is_weighted_by_positions(self):
        kept = pl.DataFrame(
            {
                "year": [2025, 2025],
                "occ": ["a", "a"],
                "_wage": [10.0, 20.0],
                "_certified": [3, 1],
                "case": ["x", "y"],
            }
        )
        pos = ws.expand_positions(kept, "_wage", "_certified", "case")
        assert pos.height == 4
        out = pos.group_by("occ").agg(
            ws.wage_aggs(ws.MEAN, "_wage", "case", "w", "n", "a")
        )
        row = out.row(0, named=True)
        assert row["w"] == pytest.approx(12.5)  # (3*10 + 20) / 4, not 15
        assert (row["n"], row["a"]) == (4, 2)

    def test_median_is_the_median_position(self):
        kept = pl.DataFrame(
            {
                "year": [2025] * 3,
                "occ": ["a"] * 3,
                "_wage": [50_000.0, 90_000.0, 200_000.0],
                "_certified": [1, 1, 5],
                "case": ["x", "y", "z"],
            }
        )
        pos = ws.expand_positions(kept, "_wage", "_certified", "case")
        out = pos.select(ws.wage_aggs(ws.MEDIAN, "_wage", "case", "w", "n", "a"))
        assert out["w"].item() == 200_000.0  # 7 positions: the 4th is at 200k
        assert out["a"].item() == 3

    def test_zero_positions_drop_out_and_negative_weights_stop(self):
        kept = pl.DataFrame(
            {"_wage": [1.0, 2.0], "_certified": [0, 2], "case": ["x", "y"]}
        )
        assert ws.expand_positions(kept, "_wage", "_certified", "case").height == 2
        bad = kept.with_columns(pl.lit(-1).alias("_certified"))
        with pytest.raises(ValueError, match="negative"):
            ws.expand_positions(bad, "_wage", "_certified", "case")


class TestGoldShape:
    def _gold(self):
        pos = ws.expand_positions(
            pl.DataFrame(
                {
                    "year": pl.Series([2025, 2025, 2025], dtype=pl.Int32),
                    "county_fips": ["13001", None, "13003"],
                    "occ": ["a", "a", "b"],
                    "_wage": [10.0, 30.0, 20.0],
                    "_certified": [1, 1, 2],
                    "case": ["x", "y", "z"],
                }
            ),
            "_wage",
            "_certified",
            "case",
        )
        aggs = ws.wage_aggs(ws.MEAN, "_wage", "case", "w", "n", "apps")
        return ws.build_wage_gold(
            pos, [2025], "occ", ["all", "a", "b", "c"], aggs, ["n", "apps"]
        )

    def test_complete_grids_and_null_wage_only_on_empty_cells(self):
        gold = self._gold()
        state = gold.filter(pl.col("county_fips").is_null())
        county = gold.filter(pl.col("county_fips").is_not_null())
        assert state.height == 4 and county.height == 159
        c = state.filter(pl.col("occ") == "c").row(0, named=True)
        assert (c["w"], c["n"], c["apps"]) == (None, 0, 0)
        empty = county.filter(pl.col("n") == 0)
        assert empty["w"].null_count() == empty.height == 157
        assert set(county["occ"].unique().to_list()) == {"all"}

    def test_unplaced_counts_at_state_grain_only(self):
        gold = self._gold()
        all_state = gold.filter(
            pl.col("county_fips").is_null() & (pl.col("occ") == "all")
        ).row(0, named=True)
        assert all_state["n"] == 4 and all_state["w"] == pytest.approx(20.0)
        assert gold.filter(pl.col("county_fips").is_not_null())["n"].sum() == 3

    def test_quality_checks_pass_on_the_gold_and_catch_a_bad_pin(self):
        gold = self._gold()
        con = duckdb.connect()
        con.register("g", gold.drop("detail_level"))
        checks = ws.wage_quality_checks(
            categorical="occ",
            n_parts=3,
            wage_col="w",
            n_col="n",
            apps_col="apps",
            stat=ws.MEAN,
            state_pins={2025: (20.0, 4, 3)},
            unplaced={2025: (1, 1)},
            wage_bounds=(7.25, 100.0),
            wage_label="an hourly wage",
        )
        for check in checks:
            got = con.sql(check["query"].replace("{object}", "g")).fetchone()[0]
            assert got == 0, check["name"]
        bad = ws.wage_quality_checks(
            categorical="occ",
            n_parts=3,
            wage_col="w",
            n_col="n",
            apps_col="apps",
            stat=ws.MEAN,
            state_pins={2025: (19.99, 4, 3)},
            unplaced={2025: (0, 0)},
            wage_bounds=(7.25, 100.0),
            wage_label="an hourly wage",
        )
        failing = {
            c["name"]
            for c in bad
            if con.sql(c["query"].replace("{object}", "g")).fetchone()[0] != 0
        }
        # With no unplaced position claimed, the county composition check
        # runs too - and the lone unplaced $30 offer breaks it.
        assert failing == {
            "state_totals_pinned",
            "county_positions_reconcile_to_state",
            "county_wage_consistent_with_state",
        }


class TestCountyWageConsistency:
    """The Georgia wage vs the 159 county wages, in fully placed years only."""

    def _gold(self, stat: str, county_2: str | None):
        pos = ws.expand_positions(
            pl.DataFrame(
                {
                    "year": pl.Series([2025] * 3, dtype=pl.Int32),
                    "county_fips": ["13001", county_2, "13003"],
                    "occ": ["a", "a", "b"],
                    "_wage": [10.0, 30.0, 20.0],
                    "_certified": [1, 1, 2],
                    "case": ["x", "y", "z"],
                }
            ),
            "_wage",
            "_certified",
            "case",
        )
        aggs = ws.wage_aggs(stat, "_wage", "case", "w", "n", "apps")
        return ws.build_wage_gold(
            pos, [2025], "occ", ["all", "a", "b"], aggs, ["n", "apps"]
        )

    def _failures(self, gold, stat, unplaced, tamper=None):
        if tamper is not None:
            gold = gold.with_columns(
                pl.when(pl.col("county_fips").is_not_null() & (pl.col("n") > 0))
                .then(pl.lit(tamper))
                .otherwise(pl.col("w"))
                .alias("w")
            )
        con = duckdb.connect()
        con.register("g", gold.drop("detail_level"))
        state = gold.filter(pl.col("county_fips").is_null() & (pl.col("occ") == "all"))
        row = state.row(0, named=True)
        checks = ws.wage_quality_checks(
            categorical="occ",
            n_parts=2,
            wage_col="w",
            n_col="n",
            apps_col="apps",
            stat=stat,
            state_pins={2025: (row["w"], row["n"], row["apps"])},
            unplaced=unplaced,
            wage_bounds=(1.0, 100.0),
            wage_label="an hourly wage",
        )
        check = next(
            c for c in checks if c["name"] == "county_wage_consistent_with_state"
        )
        assert "has a an" not in " ".join(c["description"] for c in checks)
        return con.sql(check["query"].replace("{object}", "g")).fetchone()[0]

    @pytest.mark.parametrize("stat", [ws.MEAN, ws.MEDIAN])
    def test_passes_when_placed_and_catches_a_bad_county_path(self, stat):
        gold = self._gold(stat, "13005")
        assert self._failures(gold, stat, {2025: (0, 0)}) == 0
        # County wages off the Georgia figure (a wrong column or weight on the
        # county path) break the tie to it.
        assert self._failures(gold, stat, {2025: (0, 0)}, tamper=90.0) == 1

    def test_skips_years_with_unplaced_positions(self):
        gold = self._gold(ws.MEAN, None)
        assert self._failures(gold, ws.MEAN, {2025: (1, 1)}, tamper=90.0) == 0


class TestCountyPlacementProse:
    FACTS = {
        "address_placement": {
            "totals": {"overridden": 3, "placed": 2},
            "overrides": [
                {"fiscal_year": 2025, "case_number": "x", "positions_certified": 4},
                {"fiscal_year": 2025, "case_number": "gone", "positions_certified": 0},
                {"fiscal_year": 2024, "case_number": "x", "positions_certified": 1},
            ],
        },
        "county_overrides": {
            "totals": {"overrides": 1, "known_conflicts": 2},
            "overrides": [
                {"fiscal_year": 2025, "case_number": "y", "positions_certified": 2}
            ],
            "known_conflicts": [
                {"fiscal_year": 2025, "case_number": "z", "positions_certified": 5},
                {"fiscal_year": 2025, "case_number": "w", "positions_certified": 0},
            ],
        },
    }

    def test_counts_match_on_year_and_case(self):
        kept = pl.DataFrame(
            {"year": [2025, 2025, 2025], "case": ["x", "y", "z"]},
            schema={"year": pl.Int32, "case": pl.Utf8},
        )
        got = ws.placement_in_table(self.FACTS, kept, "case")
        assert got == {
            "address_overrides": {"applications": 1, "positions_certified": 4},
            "zip_overrides": {"applications": 1, "positions_certified": 2},
            "zip_known_conflicts": {"applications": 1, "positions_certified": 5},
        }

    def test_prose_attributes_the_sibling_counts(self):
        placement = {
            "address_overrides": {"applications": 1, "positions_certified": 4},
            "zip_overrides": {"applications": 0, "positions_certified": 0},
            "zip_known_conflicts": {"applications": 2, "positions_certified": 5},
        }
        text = ws.county_placement_prose("sib_topic", self.FACTS, placement)
        assert "the counts in the next sentences are that topic's" in text
        assert "(see sib_topic' limitations)" in text
        assert "(see limitations)" not in text
        assert (
            "replaced DOL's county on 1 application and the ZIP rule on 0 applications"
            in text
        )
        assert "2 applications failing the ZIP test" in text


class TestSelectWageApplications:
    ROWS = [
        (2025, "13001", "a", "15.00", "Hour", 10, "c1"),
        (2025, "13001", "a", "$1,700.00", "Month", 6, "c2"),  # genuine monthly
        (2025, "13003", "b", "16.08", "Month", 4, "c3"),  # hourly slip
        (2025, "13003", "b", "5.00", "Hour", 2, "c4"),  # below the floor
        (2025, "13003", "b", "14.00", "Hour", 0, "c5"),  # nothing certified
    ]

    def test_filters_pins_and_facts(self, tmp_path):
        kept, facts = ws.select_wage_applications(
            _apps(self.ROWS),
            _manifest(tmp_path),
            wage_raw_col="wage_raw",
            unit_col="unit",
            unit="Hour",
            floor=7.25,
            floor_reason="below the minimum wage",
            expected={2025: (2, 10, 1, 2)},
            hourly_like_max=100.0,
        )
        assert kept["case"].to_list() == ["c1"]
        assert kept["_wage"].to_list() == [15.0]
        tally = facts["by_year"]["2025"]
        assert tally["certified_positions"] == 22
        split = facts["other_unit_split"]
        assert split["genuine_unit"]["applications"] == 1
        assert split["hourly_like"]["positions"] == 4
        assert facts["masked_rows"] == [
            {"fiscal_year": 2025, "wage": 5.0, "positions": 2}
        ]

    def test_a_drift_from_the_pins_stops_the_run(self, tmp_path):
        with pytest.raises(ValueError, match="pinned"):
            ws.select_wage_applications(
                _apps(self.ROWS),
                _manifest(tmp_path),
                wage_raw_col="wage_raw",
                unit_col="unit",
                unit="Hour",
                floor=7.25,
                floor_reason="below the minimum wage",
                expected={2025: (2, 10, 0, 0)},
            )

    def test_an_unparseable_in_unit_wage_stops_the_run(self, tmp_path):
        rows = [(2025, "13001", "a", "n/a", "Hour", 3, "c1")]
        with pytest.raises(ValueError, match="unparseable"):
            ws.select_wage_applications(
                _apps(rows),
                _manifest(tmp_path),
                wage_raw_col="wage_raw",
                unit_col="unit",
                unit="Hour",
                floor=7.25,
                floor_reason="below the minimum wage",
                expected={},
            )


def test_demote_unpublished_categoricals(tmp_path):
    manifest = _manifest(tmp_path)
    s = pl.Series(["x"])
    manifest.record_categorical("case_status", {"x": "y"}, s, pl.Series(["y"]))
    manifest.record_categorical("occ", {"x": "y"}, s, pl.Series(["y"]))
    ws.demote_unpublished_categoricals(manifest, ["occ"])
    assert list(manifest.categorical_mappings) == ["occ"]
    assert "case_status" in manifest.notes["sibling_categoricals_not_published"]


class TestPartialWindow:
    def _kept(self):
        from datetime import date

        return pl.DataFrame(
            {
                "year": [2024, 2024, 2025, 2025, 2026],
                "_decision_date": [
                    date(2023, 11, 1),  # inside Oct-Jun
                    date(2024, 8, 1),  # after June: outside
                    date(2025, 3, 1),
                    date(2025, 9, 1),
                    date(2026, 2, 1),  # the partial year itself: ignored
                ],
                "_wage": [12.0, 10.0, 16.0, 14.0, 99.0],
                "_certified": [1, 1, 1, 1, 1],
            }
        )

    def test_window_minus_full_year_per_complete_year(self):
        bias = ws.partial_window_bias(self._kept(), ws.MEAN, 2026, (6, 30))
        assert bias["by_year"]["2024"]["difference"] == 1.0  # 12 vs 11
        assert bias["by_year"]["2025"]["difference"] == 1.0  # 16 vs 15
        assert "2026" not in bias["by_year"]
        text = ws.partial_window_prose(bias, ws.MEAN, 2026, lambda v: f"${v:.2f}")
        assert "above" in text and "reads high" in text

    def test_mixed_directions_say_so(self):
        bias = {
            "by_year": {"2024": {}, "2025": {}},
            "min_difference": -0.05,
            "max_difference": 0.02,
        }
        text = ws.partial_window_prose(bias, ws.MEAN, 2026, lambda v: f"${v:.2f}")
        assert "no consistent direction" in text and "$0.05 below" in text


def test_half_cents_round_up():
    frame = pl.DataFrame({"w": [17.06, 17.07], "c": ["a", "b"]})
    out = frame.select(ws.wage_aggs(ws.MEAN, "w", "c", "avg", "n", "a"))
    assert out["avg"].item() == 17.07  # 17.065 exactly -> half up
