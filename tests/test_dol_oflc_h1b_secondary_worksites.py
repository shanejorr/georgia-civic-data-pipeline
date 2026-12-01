"""Tests for h1b_lca_secondary_worksites (2026-09-26).

Certified H-1B LCAs whose first worksite is outside Georgia but that list a
Georgia worksite: the first-worksite split against h1b_lca_positions, the
count-in-every-listed-county rule and its pinned county-minus-state gap, and
the geocode file shared with the sibling.
"""

from __future__ import annotations

import polars as pl
import pytest

from src.etl.immigration._grid import ALL
from src.etl.immigration.dol_oflc import geocode_worksites as gw
from src.etl.immigration.dol_oflc._oflc_shared import GEOCODE_COLUMNS, GEOCODE_FILENAME
from src.etl.immigration.dol_oflc.h1b_lca_secondary_worksites import transform as t
from src.utils.transformers import TransformManifest

FULTON, GWINNETT = "13121", "13135"


def _sites() -> pl.DataFrame:
    """A: two counties (2 positions); B: two rows, one county; C: unplaced."""
    return pl.DataFrame(
        {
            "year": [2025] * 5,
            "CASE_NUMBER": ["A", "A", "B", "B", "C"],
            "county_fips": [FULTON, GWINNETT, FULTON, FULTON, None],
            "occupation_group": ["software_developers"] * 4 + ["other"],
            "visa_class": ["h1b"] * 5,
            "_certified": [2, 2, 1, 1, 3],
        },
        schema_overrides={"year": pl.Int32},
    )


class TestCountyGrain:
    def test_an_lca_counts_once_per_county_and_once_statewide(self):
        tally = t.tally_county_grain(_sites(), [2025])["2025"]
        assert tally == {
            "lcas_in_two_or_more_counties": 1,
            "extra_lca_county_pairs": 1,
            "extra_positions": 2,
            "lcas_with_no_placed_county": 1,
            "positions_with_no_placed_county": 3,
        }
        # county sum - state = extra pairs - unplaced, per metric.
        assert t.county_gaps({"county_grain": {"2025": tally}}) == {2025: (0, -1)}

    def test_state_rows_count_each_lca_once(self):
        years = pl.DataFrame({"year": [2025]}, schema={"year": pl.Int32})
        state = t.build_state_rows(t.lca_frame(_sites()), years)
        assert state.height == t.STATE_CELLS_PER_YEAR == 7 * 5
        total = state.filter(
            (pl.col("occupation_group") == ALL) & (pl.col("visa_class") == ALL)
        ).row(0, named=True)
        assert (total["num_applications"], total["num_positions_certified"]) == (3, 6)

    def test_county_rows_count_every_listed_county(self, monkeypatch):
        monkeypatch.setattr(t, "georgia_county_fips", lambda: [FULTON, GWINNETT])
        years = pl.DataFrame({"year": [2025]}, schema={"year": pl.Int32})
        county = t.build_county_rows(t.county_pairs(_sites()), years)
        got = {
            r["county_fips"]: (r["num_applications"], r["num_positions_certified"])
            for r in county.iter_rows(named=True)
        }
        assert got == {FULTON: (2, 3), GWINNETT: (1, 2)}


class TestFirstWorksiteSplit:
    def _certified(self, first_states):
        return pl.DataFrame(
            {
                "year": [2025] * len(first_states),
                "CASE_NUMBER": [f"c{i}" for i in range(len(first_states))],
                "_first_state": first_states,
                "_certified": [1] * len(first_states),
            },
            schema_overrides={"year": pl.Int32},
        )

    def _georgia_rows(self, n):
        return pl.DataFrame(
            {"year": [2025] * n, "CASE_NUMBER": [f"c{i}" for i in range(n)]},
            schema_overrides={"year": pl.Int32},
        )

    def _manifest(self, tmp_path):
        return TransformManifest(topic="t", bronze_dir=tmp_path, gold_dir=tmp_path)

    def test_lcas_with_a_georgia_first_worksite_belong_to_the_sibling(self, tmp_path):
        facts = {"coverage": {}}
        out = t.secondary_sites(
            2025,
            self._certified(["GA", "NJ", "TX"]),
            self._georgia_rows(3),
            self._manifest(tmp_path),
            facts,
        )
        assert sorted(out["CASE_NUMBER"].to_list()) == ["c1", "c2"]
        assert facts["coverage"]["2025"]["of_them_first_worksite_in_georgia"] == 1

    def test_a_blank_first_worksite_state_stops_the_run(self, tmp_path):
        with pytest.raises(ValueError, match="no first-worksite state"):
            t.secondary_sites(
                2025,
                self._certified(["NJ", None]),
                self._georgia_rows(2),
                self._manifest(tmp_path),
                {"coverage": {}},
            )

    def test_a_georgia_spelling_variant_stops_the_run(self, tmp_path):
        with pytest.raises(ValueError, match="spellings"):
            t.secondary_sites(
                2025,
                self._certified([" GA", "NJ"]),
                self._georgia_rows(2),
                self._manifest(tmp_path),
                {"coverage": {}},
            )


class TestSharedGeocodes:
    def _write(self, directory, keys):
        directory.mkdir(parents=True, exist_ok=True)
        pl.DataFrame(
            {
                c: [k if c == "address_key" else None for k in keys]
                for c in GEOCODE_COLUMNS
            },
            schema={c: pl.Utf8 for c in GEOCODE_COLUMNS},
        ).write_csv(directory / GEOCODE_FILENAME)

    def test_both_files_are_read(self, tmp_path, monkeypatch):
        self._write(tmp_path / "sib", ["A|X|30303"])
        self._write(tmp_path / "own", ["B|Y|30303"])
        monkeypatch.setattr(t, "SIBLING_BRONZE_DIR", tmp_path / "sib")
        monkeypatch.setattr(t, "BRONZE_DIR", tmp_path / "own")
        assert sorted(t.load_geocodes()["address_key"]) == ["A|X|30303", "B|Y|30303"]

    def test_an_address_in_both_files_stops_the_run(self, tmp_path, monkeypatch):
        self._write(tmp_path / "sib", ["A|X|30303"])
        self._write(tmp_path / "own", ["A|X|30303"])
        monkeypatch.setattr(t, "SIBLING_BRONZE_DIR", tmp_path / "sib")
        monkeypatch.setattr(t, "BRONZE_DIR", tmp_path / "own")
        with pytest.raises(ValueError, match="both"):
            t.load_geocodes()

    def test_the_geocoder_knows_the_sibling(self):
        assert t.TOPIC in gw.TOPICS
        assert gw.GEOCODE_SIBLINGS[t.TOPIC] == "h1b_lca_positions"
        assert set(gw.GEOCODE_SIBLINGS.values()) <= set(gw.TOPICS)


def test_fy2026_is_not_read():
    assert t.EXCLUDED_YEAR not in t.FISCAL_YEARS
    assert t.WORKSITES_NOT_READ not in t.WORKSITES_FILES.values()
    assert t.STATE_CELLS_PER_YEAR <= t.CATEGORICAL_BUDGET
