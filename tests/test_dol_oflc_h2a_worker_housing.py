"""Tests for the pure helpers of the h2a_worker_housing transform.

Each rule the transform relies on - the case-status map, the exact Georgia
state filters, the per-job-order county detector, the blank-county reasons,
strict capacity parsing, exact-repeat detection, the TOTAL_HOUSING_RECORDS
classes, the override-record renaming and the authored value checks - gets a
small hand-built case here. Nothing reads bronze.
"""

from __future__ import annotations

import duckdb
import polars as pl
import pytest

from src.etl.immigration.dol_oflc.h2a_worker_housing import transform as t


def _sites(rows: list[dict]) -> pl.DataFrame:
    base = {
        "year": 2026,
        "CASE_NUMBER": "H-1",
        "source": "addendum",
        "housing_street": "1 MAIN ST",
        "housing_city": "Moultrie",
        "housing_postal_code": "31768",
        "housing_county": "COLQUITT",
        "_units": 1,
        "_beds": 10,
        "_copied_county": False,
    }
    return pl.DataFrame(
        [{**base, **r} for r in rows],
        schema={
            "year": pl.Int32,
            "CASE_NUMBER": pl.Utf8,
            "source": pl.Utf8,
            "housing_street": pl.Utf8,
            "housing_city": pl.Utf8,
            "housing_postal_code": pl.Utf8,
            "housing_county": pl.Utf8,
            "_units": pl.Int64,
            "_beds": pl.Int64,
            "_copied_county": pl.Boolean,
        },
    )


class TestStatus:
    def test_maps_prefix_whitespace_and_expired(self):
        raw = [
            "Determination Issued - Certification",
            "Determination Issued - Certification ",
            "Determination Issued - Certification (Expired)",
            "Determination Issued - Partial Certification (Expired)",
            "Determination Issued - Withdrawn",
            "Determination Issued - Denied",
        ]
        out = pl.DataFrame({"CASE_STATUS": raw}).select(t.status_expr())
        assert out.to_series().to_list() == [
            "certified",
            "certified",
            "certified",
            "partially_certified",
            "withdrawn",
            "denied",
        ]

    def test_unknown_status_stops(self):
        with pytest.raises(pl.exceptions.InvalidOperationError):
            pl.DataFrame({"CASE_STATUS": ["Determination Issued - Pending"]}).select(
                t.status_expr()
            )

    def test_only_certified_statuses_are_kept(self):
        assert t.KEPT_STATUSES == ["certified", "partially_certified"]


class TestGeorgiaFilter:
    def test_exact_match_kept(self):
        df = pl.DataFrame({"S": ["GA", "FL", None, "GA"]})
        assert t._filter_state(df, "S", "GA", "x").height == 2

    @pytest.mark.parametrize("variant", ["Ga", " GA", "GEORGIA"])
    def test_main_file_variant_stops(self, variant):
        df = pl.DataFrame({"S": ["GA", variant]})
        with pytest.raises(ValueError, match="variants"):
            t._filter_state(df, "S", "GA", "x")

    @pytest.mark.parametrize("variant", ["GA", "Georgia", "GEORGIA "])
    def test_addendum_variant_stops(self, variant):
        df = pl.DataFrame({"S": ["GEORGIA", variant]})
        with pytest.raises(ValueError, match="variants"):
            t._filter_state(df, "S", "GEORGIA", "x")


def _addendum(rows: list[tuple[str, str, str, str]]) -> pl.DataFrame:
    return pl.DataFrame(
        rows,
        schema={
            "CASE_NUMBER": pl.Utf8,
            "PHYSICAL_LOCATION_STATE": pl.Utf8,
            "PHYSICAL_LOCATION_POSTAL_CODE": pl.Utf8,
            "PHYSICAL_LOCATION_COUNTY": pl.Utf8,
        },
        orient="row",
    )


class TestCountyPerJobOrder:
    def test_copied_county_detected(self):
        rows = [
            (case, "GEORGIA", z, "PEACH")
            for case in ("A", "B")
            for z in ("31008", "31030", "31069")
        ]
        out = t.county_per_job_order_share(_addendum(rows))
        assert out["job_orders_with_3plus_zips_in_a_state"] == 2
        assert out["share"] == 1.0
        assert out["county_is_per_job_order"] is True

    def test_spread_counties_are_per_site(self):
        rows = [
            ("A", "GEORGIA", "31008", "PEACH"),
            ("A", "GEORGIA", "31030", "PEACH"),
            ("A", "GEORGIA", "31069", "HOUSTON"),
            ("B", "GEORGIA", "31768", "COLQUITT"),
            ("B", "GEORGIA", "31794", "TIFT"),
            ("B", "GEORGIA", "31620", "COOK"),
            # fewer than 3 ZIPs: not in the measure
            ("C", "GEORGIA", "31768", "COLQUITT"),
        ]
        out = t.county_per_job_order_share(_addendum(rows))
        assert out["job_orders_with_3plus_zips_in_a_state"] == 2
        assert out["share"] == 0.0
        assert out["county_is_per_job_order"] is False

    def test_no_measurable_job_order(self):
        out = t.county_per_job_order_share(
            _addendum([("A", "GEORGIA", "31768", "COLQUITT")])
        )
        assert out["share"] is None
        assert out["county_is_per_job_order"] is False


class TestBlankReason:
    def test_reasons_in_order(self):
        sites = _sites(
            [
                {"housing_county": "PEACH COUNTY", "_copied_county": True},
                {"housing_county": "HAMPDEN"},
                {"housing_county": None},
                {"housing_county": " "},
                {"housing_county": "COLQUITT"},
                # a copied row that is also blank is a copy first
                {"housing_county": None, "_copied_county": True},
            ]
        )
        out = sites.select(t.blank_reason_expr()).to_series().to_list()
        assert out == [
            t.BLANK_JOB_ORDER_COUNTY,
            t.BLANK_NOT_GEORGIA,
            t.BLANK_DOL,
            t.BLANK_DOL,
            None,
            t.BLANK_JOB_ORDER_COUNTY,
        ]

    def test_not_a_georgia_county_names_are_not_georgia_counties(self, gold_root):
        from src.utils.crosswalks import add_county_fips

        df = pl.DataFrame({"k": list(t.NOT_A_GEORGIA_COUNTY)})
        out = add_county_fips(
            df, "k", dimension_path=gold_root / "_dimensions" / "counties.parquet"
        )
        assert out["county_fips"].null_count() == df.height


class TestParseCapacity:
    def _raw(self, units, occ):
        return pl.DataFrame(
            {
                "year": [2025],
                "CASE_NUMBER": ["H-1"],
                "source": ["main"],
                "TOTAL_UNITS": [units],
                "TOTAL_OCCUPANCY": [occ],
            }
        )

    def test_parses_integers(self):
        out = t.parse_capacity(self._raw("1,200", "0"))
        assert out.select("_units", "_beds").row(0) == (1200, 0)
        assert "TOTAL_UNITS" not in out.columns

    @pytest.mark.parametrize(
        ("units", "occ"), [(None, "5"), ("1", None), ("1.5", "5"), ("1", "-2")]
    )
    def test_blank_fractional_or_negative_stops(self, units, occ):
        with pytest.raises(ValueError, match="unit or occupancy"):
            t.parse_capacity(self._raw(units, occ))


class TestHousingRecordsClass:
    def test_classes(self):
        df = pl.DataFrame({"thr": [3.0, 2.0, 5.0, 1.0, None], "n": [2, 2, 2, 2, 0]})
        out = df.select(
            t._housing_records_class(pl.col("thr"), pl.col("n"))
        ).to_series()
        assert out.to_list() == [
            "addendum_rows_plus_1",
            "equals_addendum_rows",
            "more_than_addendum_rows_plus_1",
            "fewer_than_addendum_rows",
            "blank",
        ]


class TestRepeatedListings:
    def test_counts_extra_listings_and_beds(self):
        sites = _sites(
            [
                # primary site repeated once in the addendum (case H-1)
                {"source": "main", "_beds": 40, "_units": 4},
                {"housing_street": "1 Main St.", "_beds": 40, "_units": 4},
                # two identical addendum rows (case H-2), different city spelling
                {"CASE_NUMBER": "H-2", "housing_city": "MOULTRIE"},
                {"CASE_NUMBER": "H-2", "housing_city": "Moultrie "},
                # same address, different capacity: not a repeat
                {"CASE_NUMBER": "H-2", "_beds": 12},
                # same listing on another job order: not a repeat
                {"CASE_NUMBER": "H-3"},
            ]
        )
        out = t.repeated_listings(sites)["2026"]
        assert out["extra_listings"] == 2
        assert out["extra_beds"] == 50
        assert out["extra_units"] == 5
        assert out["repeats_primary_listings"] == 1
        assert out["repeats_primary_beds"] == 40
        assert out["job_orders"] == 2
        assert t.repeated_listings(sites)["2020"]["extra_listings"] == 0


class TestRenameMetricKeys:
    def test_renames_nested_keys_only(self):
        record = {
            "totals": {"override_positions_certified": 5, "overrides": 1},
            "overrides": [
                {"worksite_city": "positions_certified", "positions_requested": 2}
            ],
        }
        assert t._rename_metric_keys(record) == {
            "totals": {"override_beds": 5, "overrides": 1},
            "overrides": [{"housing_city": "positions_certified", "units": 2}],
        }


def _run(check: dict, gold: pl.DataFrame) -> int:
    con = duckdb.connect()
    con.register("gold", gold.to_arrow())
    return con.execute(check["query"].replace("{object}", "gold")).fetchone()[0]


class TestValueChecks:
    def _gold(self, rows: list[tuple]) -> pl.DataFrame:
        return pl.DataFrame(
            rows,
            schema={
                "year": pl.Int32,
                "county_fips": pl.Utf8,
                "num_housing_beds": pl.Int64,
                "num_housing_units": pl.Int64,
                "num_housing_sites": pl.Int64,
                "num_applications": pl.Int64,
            },
            orient="row",
        )

    def test_clean_rows_pass(self):
        gold = self._gold(
            [
                (2025, None, 30, 3, 3, 2),
                (2025, "13071", 30, 3, 3, 2),
                (2025, "13001", 0, 0, 0, 0),
            ]
        )
        for check in t._value_checks():
            assert _run(check, gold) == 0, check["name"]

    @pytest.mark.parametrize(
        ("row", "name"),
        [
            ((2025, "13071", 30, 3, 1, 2), "sites_at_least_applications"),
            ((2025, "13071", 0, 0, 2, 1), "empty_cells_are_empty"),
            ((2025, "13071", 10, 1, 0, 0), "empty_cells_are_empty"),
            ((2025, "13071", 0, 2, 0, 0), "empty_cells_are_empty"),
        ],
    )
    def test_violations_caught(self, row, name):
        check = next(c for c in t._value_checks() if c["name"] == name)
        assert _run(check, self._gold([row])) == 1
