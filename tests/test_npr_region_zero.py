"""Tests for new_permanent_residents' region rows and zero-semantics era (1.1.0).

`serve_regions` turns LPRSuppTable 1's REGION block into state x region rows
that never cross country or class; `zero_exact_through` derives the
`null_semantics.zero_is_real_until_year` boundary from the disclosure eras and
refuses a state 0 inside it. Pinned against small hand-built frames, never
gitignored gold.
"""

from __future__ import annotations

import polars as pl
import pytest

from src.etl.immigration.dhs_ohss.new_permanent_residents import transform as t
from src.utils.transformers import TransformManifest

REGION_CELLS = {
    "Africa": 5_360,
    "Asia": 12_120,
    "Europe": 1_390,
    "North America": 12_110,
    "Oceania": 90,
    "South America": 3_980,
    "Unknown": 50,
}


@pytest.fixture
def manifest(tmp_path) -> TransformManifest:
    return TransformManifest(topic="npr_test", bronze_dir=tmp_path, gold_dir=tmp_path)


def _regions(cells: dict[str, int]) -> pl.DataFrame:
    return pl.DataFrame(list(cells.items()), schema=["label", "value"], orient="row")


class TestServeRegions:
    def test_rows_are_state_region_only(self, manifest):
        out = t.serve_regions(_regions(REGION_CELLS), 2024, manifest)
        assert out.height == 7
        assert out["county_fips"].is_null().all()
        assert set(out["country_of_birth"]) == {t.ALL}
        assert set(out["class_of_admission"]) == {t.ALL}
        assert sorted(out["region_of_birth"]) == sorted(t.REGION_OF_BIRTH_VALUES[1:])
        assert int(out["num_new_lprs"].sum()) == 35_100

    def test_columns_cover_the_gold_schema(self, manifest):
        out = t.serve_regions(_regions(REGION_CELLS), 2024, manifest)
        gold_cols = [c for c in t.STANDARD_COLUMNS if c != t.ESTIMATE_COLUMN]
        assert set(gold_cols) <= set(out.columns)

    def test_unmapped_label_fails_closed(self, manifest):
        cells = {**REGION_CELLS, "Antarctica": 0}
        with pytest.raises(ValueError, match="unmapped region labels"):
            t.serve_regions(_regions(cells), 2024, manifest)

    def test_missing_region_fails(self, manifest):
        cells = {k: v for k, v in REGION_CELLS.items() if k != "Oceania"}
        with pytest.raises(ValueError, match="region rows incomplete"):
            t.serve_regions(_regions(cells), 2024, manifest)


def _gold(rows: list[tuple[int, str | None, int]]) -> pl.DataFrame:
    return pl.DataFrame(
        rows, schema=["year", "county_fips", "num_new_lprs"], orient="row"
    ).with_columns(pl.col("num_new_lprs").alias(t.ESTIMATE_COLUMN))


ERAS = {2021: "C2", 2022: "C2", 2023: "C3", 2024: "C3"}


class TestZeroExactThrough:
    def test_last_withheld_era_year(self):
        gold = _gold([(2022, "13135", 0), (2022, None, 26_310), (2024, None, 0)])
        # A county 0 through FY2022 is exact; a state 0 from FY2023 is allowed.
        assert t.zero_exact_through(ERAS, gold) == 2022

    def test_state_zero_inside_the_exact_era_fails(self):
        gold = _gold([(2022, None, 0)])
        with pytest.raises(ValueError, match="State 0 at or before FY2022"):
            t.zero_exact_through(ERAS, gold)

    def test_interleaved_eras_fail(self):
        eras = {2021: "C3", 2022: "C2"}
        with pytest.raises(ValueError, match="interleave"):
            t.zero_exact_through(eras, _gold([(2022, "13135", 4)]))
