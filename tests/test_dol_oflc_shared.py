"""Tests for the shared DOL OFLC helpers (dol_oflc/_oflc_shared.py).

The H-2A, H-2B and H-1B LCA transforms import these unchanged, so each rule
(fiscal-year window, one file per year, Georgia county resolution, the ZIP
fallback, SOC normalization, the all-string workbook reader) is pinned here
against small hand-built fixtures — never against gitignored gold.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path

import polars as pl
import pytest

from src.etl.immigration.dol_oflc import _oflc_shared as sh

# =============================================================================
# Fiscal year
# =============================================================================


class TestParseFiscalYearFilename:
    @pytest.mark.parametrize(
        ("name", "expected"),
        [
            ("H-2A_Disclosure_Data_FY2020.xlsx", (2020, None)),
            ("H-2A_Disclosure_Data_FY2025_Q4.xlsx", (2025, 4)),
            ("H-2A_Disclosure_Data_FY2026_Q3.xlsx", (2026, 3)),
            ("H-2B_Disclosure_FY2024_Q4.xlsx", (2024, 4)),
            ("H-2A_FY2020_AddendumB_Employment.xlsx", (2020, None)),
            ("LCA_Disclosure_Data_FY2026_Q3.xlsx", (2026, 3)),
            (Path("/x/y/H2B_Disclosure_Data_FY2020.xlsx"), (2020, None)),
        ],
    )
    def test_parses(self, name, expected):
        assert sh.parse_fiscal_year_filename(name) == expected

    def test_no_token_raises(self):
        with pytest.raises(sh.FiscalYearFilenameError):
            sh.parse_fiscal_year_filename("H-2A_Disclosure_Data.xlsx")

    def test_two_years_raise(self):
        with pytest.raises(sh.FiscalYearFilenameError):
            sh.parse_fiscal_year_filename("FY2024_to_FY2025.xlsx")

    def test_five_digit_year_is_not_a_token(self):
        with pytest.raises(sh.FiscalYearFilenameError):
            sh.parse_fiscal_year_filename("FY20251.xlsx")


class TestFiscalYearWindow:
    def test_full_year(self):
        assert sh.fiscal_year_window(2025) == (date(2024, 10, 1), date(2025, 9, 30))
        assert sh.fiscal_year_window(2025, 4) == (date(2024, 10, 1), date(2025, 9, 30))

    @pytest.mark.parametrize(
        ("quarter", "end"),
        [
            (1, date(2025, 12, 31)),
            (2, date(2026, 3, 31)),
            (3, date(2026, 6, 30)),
        ],
    )
    def test_partial_year(self, quarter, end):
        assert sh.fiscal_year_window(2026, quarter) == (date(2025, 10, 1), end)

    def test_bad_quarter(self):
        with pytest.raises(ValueError):
            sh.fiscal_year_window(2025, 5)


class TestFiscalYearExpr:
    def test_october_rolls_forward(self):
        df = pl.DataFrame(
            {
                "d": [
                    date(2024, 9, 30),
                    date(2024, 10, 1),
                    date(2024, 12, 31),
                    date(2025, 1, 1),
                    None,
                ]
            }
        )
        out = df.select(sh.fiscal_year_expr("d").alias("fy"))["fy"]
        assert out.dtype == pl.Int32
        assert out.to_list() == [2024, 2025, 2025, 2025, None]

    def test_datetime_input(self):
        df = pl.DataFrame({"d": [datetime(2019, 10, 1, 8, 8, 38)]})
        assert df.select(sh.fiscal_year_expr("d"))["d"].to_list() == [2020]


class TestSelectFiscalYearFiles:
    def test_one_per_year_sorted(self):
        files = sh.select_fiscal_year_files(
            [
                "H-2A_Disclosure_Data_FY2026_Q3.xlsx",
                "H-2A_Disclosure_Data_FY2020.xlsx",
                "H-2A_Disclosure_Data_FY2025_Q4.xlsx",
            ]
        )
        assert [(f.fiscal_year, f.quarter) for f in files] == [
            (2020, None),
            (2025, 4),
            (2026, 3),
        ]
        assert [f.is_partial for f in files] == [False, False, True]
        assert [f.label for f in files] == ["FY2020", "FY2025_Q4", "FY2026_Q3"]
        assert files[2].window == (date(2025, 10, 1), date(2026, 6, 30))

    def test_stacked_quarters_rejected(self):
        with pytest.raises(sh.DuplicateFiscalYearError):
            sh.select_fiscal_year_files(
                [
                    "H-2A_Disclosure_Data_FY2026_Q3.xlsx",
                    "H-2A_Disclosure_Data_FY2026_Q4.xlsx",
                ]
            )


class TestDecisionDateWindow:
    FY26Q3 = sh.FiscalYearFile(Path("H-2A_Disclosure_Data_FY2026_Q3.xlsx"), 2026, 3)

    def test_inside_passes_and_reports(self):
        df = pl.DataFrame(
            {"DECISION_DATE": [date(2025, 10, 31), date(2026, 6, 30), None]}
        )
        rep = sh.check_decision_date_window(df, self.FY26Q3)
        assert rep.rows == 3
        assert rep.null_dates == 1
        assert rep.min_date == date(2025, 10, 31)
        assert rep.max_date == date(2026, 6, 30)
        assert rep.as_dict()["window_end"] == "2026-06-30"

    def test_outside_raises(self):
        df = pl.DataFrame({"DECISION_DATE": [date(2026, 7, 1)]})
        with pytest.raises(sh.FiscalYearWindowError):
            sh.check_decision_date_window(df, self.FY26Q3)

    def test_before_start_raises(self):
        df = pl.DataFrame({"DECISION_DATE": [date(2025, 9, 30)]})
        with pytest.raises(sh.FiscalYearWindowError):
            sh.check_decision_date_window(df, self.FY26Q3)

    def test_datetime_is_truncated(self):
        fy20 = sh.FiscalYearFile(Path("x_FY2020.xlsx"), 2020, None)
        df = pl.DataFrame({"DECISION_DATE": [datetime(2020, 9, 30, 23, 59, 59)]})
        assert sh.check_decision_date_window(df, fy20).max_date == date(2020, 9, 30)

    def test_null_can_be_an_error(self):
        df = pl.DataFrame({"DECISION_DATE": [None]}, schema={"DECISION_DATE": pl.Date})
        with pytest.raises(sh.FiscalYearWindowError):
            sh.check_decision_date_window(df, self.FY26Q3, allow_null=False)

    def test_string_column_rejected(self):
        df = pl.DataFrame({"DECISION_DATE": ["2026-01-01"]})
        with pytest.raises(TypeError):
            sh.check_decision_date_window(df, self.FY26Q3)


# =============================================================================
# County
# =============================================================================


@pytest.fixture
def counties_dim(tmp_path: Path) -> Path:
    path = tmp_path / "counties.parquet"
    pl.DataFrame(
        {
            "county_fips": ["13001", "13071", "13089", "13121", "13189", "13267"],
            "county_name": [
                "Appling",
                "Colquitt",
                "DeKalb",
                "Fulton",
                "McDuffie",
                "Tattnall",
            ],
        }
    ).write_parquet(path)
    return path


class TestCounty:
    def test_normalize(self):
        raw = [
            "COLQUITT",
            "Colquitt",
            " tattnall  county ",
            "TATTNALL COUNTY",
            "FULTON(ATLANTA)",
            "MC DUFFIE",
            "",
            "   ",
            None,
        ]
        out = pl.DataFrame({"c": raw}).select(
            sh.normalize_worksite_county_expr("c").alias("k")
        )["k"]
        assert out.to_list() == [
            "COLQUITT",
            "COLQUITT",
            "TATTNALL",
            "TATTNALL",
            "FULTON",
            "MCDUFFIE",
            None,
            None,
            None,
        ]

    def test_add_fips(self, counties_dim):
        df = pl.DataFrame(
            {"WORKSITE_COUNTY": ["COLQUITT", "Tattnall County", "DE KALB", None]}
        )
        out = sh.add_georgia_county_fips(
            df, "WORKSITE_COUNTY", dimension_path=counties_dim
        )
        assert out.columns == ["WORKSITE_COUNTY", "county_fips"]
        assert out["county_fips"].to_list() == ["13071", "13267", "13089", None]

    def test_unmatched_fails_loudly(self, counties_dim):
        df = pl.DataFrame(
            {"WORKSITE_COUNTY": ["COLQUITT", "SPRINGFIELD", "SPRINGFIELD"]}
        )
        with pytest.raises(
            sh.UnmatchedGeorgiaCountyError, match="SPRINGFIELD.*\\(2\\)"
        ):
            sh.add_georgia_county_fips(
                df, "WORKSITE_COUNTY", dimension_path=counties_dim
            )


# =============================================================================
# ZIP
# =============================================================================


@pytest.fixture
def zip_crosswalk(tmp_path: Path) -> Path:
    """30000 is wholly Appling; 30001 straddles Colquitt (70) / Tattnall (30);
    30002 is an exact tie (lowest FIPS wins); '0' is a not-in-ZCTA row."""
    path = tmp_path / "crosswalk.parquet"
    pl.DataFrame(
        {
            "zip": ["30000", "30000", "30001", "30001", "30001", "30002", "30002", "0"],
            "county": [
                "13001",
                "13001",
                "13071",
                "13267",
                "13071",
                "13267",
                "13071",
                "13001",
            ],
            "population_2020": [10, 5, 40, 30, 30, 50, 50, 9],
        }
    ).write_parquet(path)
    return path


class TestZip:
    def test_normalize_zip5(self):
        raw = [
            "31768",
            "31768-1234",
            "317681234",
            "611",
            "3083",
            "31768.0",
            "317888",
            "ABCDE",
            "",
            None,
        ]
        out = pl.DataFrame({"z": raw}).select(sh.normalize_zip5_expr("z").alias("z"))
        assert out["z"].to_list() == [
            "31768",
            "31768",
            "31768",
            "00611",
            "03083",
            "31768",
            None,
            None,
            None,
            None,
        ]

    def test_lookup_dominant(self, zip_crosswalk):
        lk = sh.load_zip_county_lookup(zip_crosswalk)
        assert lk["zip"].to_list() == ["30000", "30001", "30002"]
        assert lk["zip_county_fips"].to_list() == ["13001", "13071", "13071"]
        assert lk["zip_county_share"].to_list() == pytest.approx([1.0, 0.7, 0.5])
        assert lk["zip_n_counties"].to_list() == [1, 2, 2]

    def test_recover_only_null_counties(self, zip_crosswalk):
        df = pl.DataFrame(
            {
                "WORKSITE_POSTAL_CODE": ["30001", "30001-9999", "39999", "30000", None],
                "county_fips": ["13267", None, None, None, None],
            }
        )
        out = sh.recover_county_from_zip(
            df,
            "WORKSITE_POSTAL_CODE",
            share_col="zip_share",
            path=zip_crosswalk,
        )
        assert out.columns == [
            "WORKSITE_POSTAL_CODE",
            "county_fips",
            "county_from_zip",
            "zip_share",
        ]
        # A source county is never overwritten, even where the ZIP disagrees.
        assert out["county_fips"].to_list() == ["13267", "13071", None, "13001", None]
        assert out["county_from_zip"].to_list() == [False, True, False, True, False]
        assert out["zip_share"].to_list() == pytest.approx([None, 0.7, None, 1.0, None])
        assert out.height == df.height


# =============================================================================
# SOC
# =============================================================================


def test_normalize_soc():
    raw = [
        "45-2092.00",
        "45-2092.02",
        " 45-2091 ",
        "4 7-2061.00",
        "452093",
        "45-2092.0",
        "N/A",
        None,
    ]
    out = pl.DataFrame({"s": raw}).select(sh.normalize_soc_code_expr("s").alias("s"))
    assert out["s"].to_list() == [
        "45-2092",
        "45-2092",
        "45-2091",
        "47-2061",
        None,
        None,
        None,
        None,
    ]


# =============================================================================
# Reader and parsers
# =============================================================================


@pytest.fixture
def workbook(tmp_path: Path) -> Path:
    xlsxwriter = pytest.importorskip("xlsxwriter")
    path = tmp_path / "H-2A_Disclosure_Data_FY2021.xlsx"
    wb = xlsxwriter.Workbook(str(path))
    ws = wb.add_worksheet("H-2A_Disclosure_FY2021Q4")
    date_fmt = wb.add_format({"num_format": "yyyy-mm-dd"})
    header = [
        "CASE_NUMBER",
        "DECISION_DATE",
        "TOTAL_WORKERS_H2A_CERTIFIED",
        "WORKSITE_POSTAL_CODE",
        "790A_addendum_a_attached",
        "TOTAL_WORKSITES_RECORDS",
        "ADDITIONAL_JOB_REQUIREMENTS",
    ]
    ws.write_row(0, 0, header)
    ws.write_row(1, 0, ["H-300-1", None, 12, 31768, "Y", 2])
    ws.write_datetime(1, 1, datetime(2021, 5, 28), date_fmt)
    ws.write_formula(1, 6, "=NOSUCHFN()", None, "#NAME?")
    ws.write_row(2, 0, ["H-300-2", None, None, 611, "N", 1, "none"])
    ws.write_datetime(2, 1, datetime(2020, 10, 1, 8, 8, 38), date_fmt)
    wb.close()
    return path


class TestReader:
    def test_projection_aliases_and_strings(self, workbook):
        sheet = sh.read_oflc_workbook(
            workbook,
            {
                "CASE_NUMBER": [],
                "DECISION_DATE": [],
                "TOTAL_WORKERS_H2A_CERTIFIED": [],
                "WORKSITE_POSTAL_CODE": [],
                "790A_ADDENDUM_A_ATTACHED": [],
                "TOTAL_WORKSITE_RECORDS": ["TOTAL_WORKSITES_RECORDS"],
                "ADDITIONAL_JOB_REQUIREMENTS": ["SPECIAL_REQUIREMENTS"],
                "ADDENDUM_C_ATTACHED": [],
            },
            optional=["ADDENDUM_C_ATTACHED"],
        )
        df = sheet.df
        assert sheet.sheet_name == "H-2A_Disclosure_FY2021Q4"
        assert sheet.sheet_rows == 2
        assert sheet.blank_rows_dropped == 0
        assert sheet.resolved_columns["790A_ADDENDUM_A_ATTACHED"] == (
            "790A_addendum_a_attached"
        )
        assert sheet.resolved_columns["TOTAL_WORKSITE_RECORDS"] == (
            "TOTAL_WORKSITES_RECORDS"
        )
        assert "ADDENDUM_C_ATTACHED" not in sheet.resolved_columns
        assert df.columns == [
            "CASE_NUMBER",
            "DECISION_DATE",
            "TOTAL_WORKERS_H2A_CERTIFIED",
            "WORKSITE_POSTAL_CODE",
            "790A_ADDENDUM_A_ATTACHED",
            "TOTAL_WORKSITE_RECORDS",
            "ADDITIONAL_JOB_REQUIREMENTS",
            "ADDENDUM_C_ATTACHED",
        ]
        assert all(dt == pl.Utf8 for dt in df.dtypes)
        assert df["ADDENDUM_C_ATTACHED"].to_list() == [None, None]
        # The #NAME? error cell does not abort the read.
        assert df["ADDITIONAL_JOB_REQUIREMENTS"].to_list()[1] == "none"

        parsed = df.select(
            sh.parse_excel_date_expr("DECISION_DATE").alias("d"),
            sh.parse_number_expr("TOTAL_WORKERS_H2A_CERTIFIED").alias("n"),
            sh.normalize_zip5_expr("WORKSITE_POSTAL_CODE").alias("z"),
        )
        assert parsed["d"].to_list() == [date(2021, 5, 28), date(2020, 10, 1)]
        assert parsed["n"].to_list() == [12.0, None]
        assert parsed["z"].to_list() == ["31768", "00611"]

    def test_missing_required_column(self, workbook):
        with pytest.raises(sh.MissingColumnError):
            sh.read_oflc_workbook(workbook, ["CASE_NUMBER", "WORKSITE_COUNTY"])

    def test_optional_must_be_declared(self, workbook):
        with pytest.raises(ValueError):
            sh.read_oflc_workbook(workbook, ["CASE_NUMBER"], optional=["X"])


def test_parse_excel_date_variants():
    raw = [
        "2025-08-18",
        "2019-10-01 08:08:38",
        "2020-05-29 09:19:21.980",
        "44835",
        "44835.5",
        "not a date",
        None,
    ]
    out = pl.DataFrame({"d": raw}).select(sh.parse_excel_date_expr("d").alias("d"))
    assert out["d"].to_list() == [
        date(2025, 8, 18),
        date(2019, 10, 1),
        date(2020, 5, 29),
        date(2022, 10, 1),
        date(2022, 10, 1),
        None,
        None,
    ]


def test_parse_number():
    out = pl.DataFrame({"n": ["12", " 1,955 ", "13.34", "", "#NAME?", None]}).select(
        sh.parse_number_expr("n").alias("n")
    )
    assert out["n"].to_list() == [12.0, 1955.0, 13.34, None, None, None]


# =============================================================================
# Certain-only county override
# =============================================================================

MACON, BIBB, APPLING, COLQUITT = "13193", "13021", "13001", "13071"
CLINCH, BROOKS, LOWNDES, ECHOLS = "13065", "13027", "13185", "13101"
FULTON, DEKALB, COBB = "13121", "13089", "13067"
JACKSON, BANKS, JEFFERSON = "13157", "13011", "13163"


@pytest.fixture
def override_crosswalk(tmp_path: Path) -> Path:
    """A miniature Census crosswalk with the review's real patterns.

    31216 Macon: wholly Bibb. 31643 Quitman: wholly Brooks (Homerville's ZIP
    is 31634, wholly Clinch). 31636 Lake Park: Lowndes 76.6% / Echols. 30328:
    USPS 'Atlanta', wholly Fulton, holds Sandy Springs and Atlanta. 30322:
    USPS 'Atlanta', wholly DeKalb. 31788 Moultrie: Colquitt 99.5% / Thomas.
    30529 Commerce: Jackson 90% / Banks. '' is a not-in-ZCTA row.
    """
    rows = [
        ("31216", BIBB, "Macon, GA", "Macon-Bibb County, GA", 900),
        ("31216", BIBB, "Macon, GA", None, 100),
        ("31643", BROOKS, "Quitman, GA", "Quitman city, GA", 500),
        ("31634", CLINCH, "Homerville, GA", "Homerville city, GA", 400),
        ("31636", LOWNDES, "Lake Park, GA", "Lake Park city, GA", 766),
        (
            "31636",
            ECHOLS,
            "Lake Park, GA",
            "Echols County consolidated government, GA",
            234,
        ),
        ("30328", FULTON, "Atlanta, GA", "Sandy Springs city, GA", 600),
        ("30328", FULTON, "Atlanta, GA", "Atlanta city, GA", 400),
        ("30322", DEKALB, "Atlanta, GA", "Atlanta city, GA", 300),
        ("31788", COLQUITT, "Moultrie, GA", "Moultrie city, GA", 995),
        ("31788", "13275", "Moultrie, GA", None, 5),
        ("30529", JACKSON, "Commerce, GA", "Commerce city, GA", 900),
        ("30529", BANKS, "Commerce, GA", None, 100),
        ("", APPLING, "[not in a ZCTA]", None, 7),
    ]
    path = tmp_path / "override_crosswalk.parquet"
    pl.DataFrame(
        rows,
        schema=["zip", "county", "zip_name", "place_name", "population_2020"],
        orient="row",
    ).write_parquet(path)
    return path


# (case, city, ZIP, stated county FIPS, certified)
OVERRIDE_ROWS = [
    ("A-macon", "Macon", "31216", MACON, 5),
    ("B-homerville-zip-typo", "Homerville", "31643", CLINCH, 200),
    ("C-lake-park-split", "Lake Park", "31636", APPLING, 180),
    ("D-lake-park-echols", "Lake Park", "31636", ECHOLS, 40),
    ("E-sandy-springs", "Sandy Springs", "30328", COBB, 3),
    ("F-atlanta-both-sides", "Atlanta", "30322", FULTON, 9),
    ("G-moultrie-99pct", "MOULTRIE", "31788", APPLING, 183),
    ("H-commerce-split", "Commerce", "30529", JEFFERSON, 60),
    ("I-null-county", "Macon", "31216", None, 7),
    ("J-zip-not-in-crosswalk", "Macon", "99999", MACON, 1),
    ("K-bad-zip", "Macon", "ABC", MACON, 1),
    ("L-normalized", "  macon. ", "31216-1234", MACON, 2),
    ("M-city-with-state", "Macon, GA", "31216", MACON, 4),
    ("N-already-right", "Macon", "31216", BIBB, 6),
]


@pytest.fixture
def override_input() -> pl.DataFrame:
    return pl.DataFrame(
        OVERRIDE_ROWS,
        schema={
            "CASE_NUMBER": pl.Utf8,
            "WORKSITE_CITY": pl.Utf8,
            "WORKSITE_POSTAL_CODE": pl.Utf8,
            "county_fips": pl.Utf8,
            "_certified": pl.Int64,
        },
        orient="row",
    ).with_columns(
        pl.lit(2025, dtype=pl.Int32).alias("year"),
        (pl.col("_certified") + 1).alias("_requested"),
        pl.col("county_fips").alias("WORKSITE_COUNTY"),
    )


def _by_case(out: pl.DataFrame) -> dict[str, dict]:
    return {r["CASE_NUMBER"]: r for r in out.iter_rows(named=True)}


class TestOverrideNormalizers:
    def test_place_text(self):
        raw = ["St. Mary's", " macon-bibb ", "Lake  Park", "O’Neal", "", None]
        out = pl.DataFrame({"c": raw}).select(
            sh.normalize_place_text_expr("c").alias("c")
        )["c"]
        assert out.to_list() == [
            "ST MARYS",
            "MACON BIBB",
            "LAKE PARK",
            "ONEAL",
            None,
            None,
        ]

    def test_usps_zip_city(self):
        raw = ["Macon, GA", "Savannah, GA (PO boxes)", "Five Points, AL", None]
        out = pl.DataFrame({"z": raw}).select(sh.usps_zip_city_expr("z").alias("z"))
        assert out["z"].to_list() == ["MACON", "SAVANNAH", "FIVE POINTS", None]

    def test_census_place_city(self):
        raw = [
            "Moultrie city, GA",
            "Dasher town, GA",
            "Appling CDP, GA",
            "Macon-Bibb County, GA",
            "Athens-Clarke County unified government (balance), GA",
            "Augusta-Richmond County consolidated government (balance), GA",
            "Cusseta-Chattahoochee County unified government, GA",
            "Echols County consolidated government, GA",
        ]
        out = pl.DataFrame({"p": raw}).select(sh.census_place_city_expr("p").alias("p"))
        assert out["p"].to_list() == [
            "MOULTRIE",
            "DASHER",
            "APPLING",
            "MACON",
            "ATHENS",
            "AUGUSTA",
            "CUSSETA",
            "ECHOLS COUNTY",
        ]

    def test_evidence(self, override_crosswalk):
        ev = sh.load_county_override_evidence(override_crosswalk)
        dom = {r["zip"]: r for r in ev.zip_dominant.iter_rows(named=True)}
        assert "" not in dom  # not-in-ZCTA rows are ignored
        assert dom["31216"]["dominant_county"] == BIBB
        assert dom["31216"]["dominant_share"] == 1.0
        assert dom["31216"]["usps_city"] == "MACON"
        assert dom["31636"]["dominant_county"] == LOWNDES
        assert dom["31636"]["dominant_share"] == pytest.approx(0.766)
        assert dom["31788"]["dominant_share"] == pytest.approx(0.995)
        places = set(ev.places.iter_rows())
        assert ("MACON", BIBB) in places
        assert ("ATLANTA", FULTON) in places and ("ATLANTA", DEKALB) in places
        assert ("ECHOLS COUNTY", ECHOLS) in places


class TestOverrideCertainCountyConflicts:
    def test_rows_and_order_preserved(self, override_input, override_crosswalk):
        out = sh.override_certain_county_conflicts(
            override_input, path=override_crosswalk
        )
        assert out.height == override_input.height
        assert out["CASE_NUMBER"].to_list() == override_input["CASE_NUMBER"].to_list()
        assert out.columns == [
            *override_input.columns,
            "county_override_status",
            "county_override_reason",
            "county_override_stated_fips",
            "county_override_zip_county_fips",
            "county_override_zip_share",
        ]
        assert (
            out["county_override_stated_fips"].to_list()
            == override_input["county_fips"].to_list()
        )

    def test_macon_31216_moves_to_bibb(self, override_input, override_crosswalk):
        rows = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )
        for case in ("A-macon", "L-normalized"):
            r = rows[case]
            assert r["county_fips"] == BIBB
            assert r["county_override_status"] == sh.COUNTY_OVERRIDDEN
            assert r["county_override_reason"] == sh.OVERRIDE_CITY_IS_USPS_ZIP_NAME
            assert r["county_override_stated_fips"] == MACON
            assert r["county_override_zip_county_fips"] == BIBB
            assert r["county_override_zip_share"] == 1.0

    def test_census_place_corroborates(self, override_input, override_crosswalk):
        r = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )["E-sandy-springs"]
        assert r["county_fips"] == FULTON
        assert r["county_override_status"] == sh.COUNTY_OVERRIDDEN
        assert r["county_override_reason"] == sh.OVERRIDE_CITY_IS_CENSUS_PLACE

    def test_99_to_100_pct_zip_is_enough(self, override_input, override_crosswalk):
        r = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )["G-moultrie-99pct"]
        assert r["county_fips"] == COLQUITT
        assert r["county_override_status"] == sh.COUNTY_OVERRIDDEN
        assert r["county_override_zip_share"] == pytest.approx(0.995)

    def test_zip_typo_city_matches_stated_county(
        self, override_input, override_crosswalk
    ):
        """Homerville with Quitman's ZIP: the county is right, the ZIP is not."""
        r = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )["B-homerville-zip-typo"]
        assert r["county_fips"] == CLINCH
        assert r["county_override_status"] == sh.COUNTY_KNOWN_CONFLICT
        assert r["county_override_reason"] == sh.CONFLICT_CITY_NOT_CORROBORATED
        assert r["county_override_zip_county_fips"] == BROOKS

    def test_split_zip_flagged_not_moved(self, override_input, override_crosswalk):
        rows = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )
        for case, stated, dominant, share in [
            ("C-lake-park-split", APPLING, LOWNDES, 0.766),
            ("H-commerce-split", JEFFERSON, JACKSON, 0.9),
        ]:
            r = rows[case]
            assert r["county_fips"] == stated
            assert r["county_override_status"] == sh.COUNTY_KNOWN_CONFLICT
            assert r["county_override_reason"] == sh.CONFLICT_ZIP_SPLIT
            assert r["county_override_zip_county_fips"] == dominant
            assert r["county_override_zip_share"] == pytest.approx(share)

    def test_stated_county_with_population_untouched(
        self, override_input, override_crosswalk
    ):
        rows = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )
        for case, county in [
            ("D-lake-park-echols", ECHOLS),  # Echols holds 23% of 31636
            ("N-already-right", BIBB),
        ]:
            r = rows[case]
            assert r["county_fips"] == county
            assert r["county_override_status"] is None
            assert r["county_override_reason"] is None
            assert r["county_override_zip_share"] is None

    def test_untestable_rows_untouched(self, override_input, override_crosswalk):
        rows = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )
        assert rows["I-null-county"]["county_fips"] is None
        for case in ("I-null-county", "J-zip-not-in-crosswalk", "K-bad-zip"):
            assert rows[case]["county_override_status"] is None
        assert rows["J-zip-not-in-crosswalk"]["county_fips"] == MACON
        assert rows["K-bad-zip"]["county_fips"] == MACON

    def test_no_fuzzy_city_match(self, override_input, override_crosswalk):
        r = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )["M-city-with-state"]
        assert r["county_fips"] == MACON
        assert r["county_override_status"] == sh.COUNTY_KNOWN_CONFLICT
        assert r["county_override_reason"] == sh.CONFLICT_CITY_NOT_CORROBORATED

    def test_city_on_both_sides_is_not_certain(
        self, override_input, override_crosswalk
    ):
        """Atlanta lies in Fulton and DeKalb: a DeKalb ZIP cannot overrule a
        stated Fulton, because a mistyped ZIP would look the same."""
        r = _by_case(
            sh.override_certain_county_conflicts(
                override_input, path=override_crosswalk
            )
        )["F-atlanta-both-sides"]
        assert r["county_fips"] == FULTON
        assert r["county_override_status"] == sh.COUNTY_KNOWN_CONFLICT
        assert r["county_override_reason"] == sh.CONFLICT_CITY_AMBIGUOUS

        loose = _by_case(
            sh.override_certain_county_conflicts(
                override_input,
                path=override_crosswalk,
                require_unambiguous_city=False,
            )
        )["F-atlanta-both-sides"]
        assert loose["county_fips"] == DEKALB
        assert loose["county_override_status"] == sh.COUNTY_OVERRIDDEN

    def test_prefix_and_evidence_reuse(self, override_input, override_crosswalk):
        ev = sh.load_county_override_evidence(override_crosswalk)
        out = sh.override_certain_county_conflicts(
            override_input, prefix="ovr", evidence=ev
        )
        assert "ovr_status" in out.columns
        assert (out["ovr_status"] == sh.COUNTY_OVERRIDDEN).sum() == 4


class TestOverrideFacts:
    @pytest.fixture
    def overridden(self, override_input, override_crosswalk) -> pl.DataFrame:
        return sh.override_certain_county_conflicts(
            override_input, path=override_crosswalk
        )

    def test_counts(self, overridden):
        assert sh.county_override_counts(overridden) == {2025: (4, 5)}

    def test_facts(self, overridden):
        import json

        facts = sh.county_override_facts(overridden, [2024, 2025])
        json.dumps(facts)  # manifest-ready
        assert facts["by_year"]["2024"]["overrides"] == 0
        t = facts["totals"]
        assert t == facts["by_year"]["2025"]
        assert t["overrides"] == 4
        assert t["override_positions_certified"] == 5 + 3 + 183 + 2
        assert t["override_positions_requested"] == 6 + 4 + 184 + 3
        assert t["overrides_zip_wholly_in_county"] == 3
        assert t["overrides_zip_99_to_100_pct"] == 1
        # Distinct ZIPs, not applications: A-macon and L-normalized share 31216.
        assert t["override_zips"] == 3
        assert t["override_zips_wholly_in_county"] == 2
        assert t["override_zips_99_to_100_pct"] == 1
        assert t["known_conflicts"] == 5
        assert t["known_conflict_positions_certified"] == 200 + 180 + 9 + 60 + 4
        assert t["known_conflicts_by_reason"] == {
            sh.CONFLICT_CITY_AMBIGUOUS: 1,
            sh.CONFLICT_CITY_NOT_CORROBORATED: 2,
            sh.CONFLICT_ZIP_SPLIT: 2,
        }
        first = facts["overrides"][0]
        assert first == {
            "fiscal_year": 2025,
            "case_number": "A-macon",
            "stated_county": MACON,
            "stated_county_fips": MACON,
            "new_county_fips": BIBB,
            "worksite_postal_code": "31216",
            "worksite_city": "Macon",
            "positions_certified": 5,
            "positions_requested": 6,
            "zip_share_in_new_county": 1.0,
            "city_matched_on": sh.OVERRIDE_CITY_IS_USPS_ZIP_NAME,
        }
        split = next(
            k
            for k in facts["known_conflicts"]
            if k["case_number"] == "C-lake-park-split"
        )
        assert split["stated_county_fips"] == APPLING
        assert split["zip_dominant_county_fips"] == LOWNDES
        assert split["handling"].startswith("known-conflict, not overridden")

    def test_prose(self, overridden):
        facts = sh.county_override_facts(overridden, [2025])
        text = sh.county_override_prose(facts, "application", examples="Appling")
        assert "(Appling)" in text
        assert "4 Georgia applications (193 positions certified)" in text
        assert "FY2025 4" in text
        assert (
            "they sit in 3 ZIP codes, 2 wholly inside the new county and 1 at "
            "least 99% inside it." in text
        )
        assert "Another 5 applications (453 positions certified)" in text
        assert (
            "falls short of certain: in 2 the ZIP straddles a county line, in 2 "
            "the city does not match the ZIP (the ZIP itself may be mistyped) and "
            "in 1 the city lies on both sides of the county line. Their county "
            "may be wrong." in text
        )
        col = sh.county_override_column_prose(facts, "LCA")
        assert "(4 LCAs)" in col and "5 LCAs that fail" in col

    def test_prose_without_conflicts(self, override_crosswalk):
        df = pl.DataFrame(
            {
                "year": [2021],
                "CASE_NUMBER": ["x"],
                "WORKSITE_CITY": ["Macon"],
                "WORKSITE_POSTAL_CODE": ["31216"],
                "WORKSITE_COUNTY": ["MACON"],
                "county_fips": [MACON],
                "_certified": [1],
                "_requested": [1],
            }
        )
        out = sh.override_certain_county_conflicts(df, path=override_crosswalk)
        text = sh.county_override_prose(sh.county_override_facts(out, [2021]))
        assert "1 Georgia application (1 position certified)" in text
        assert "Another" not in text

    def test_exempt_rows_untouched(self, override_input, override_crosswalk):
        exempt = {"A-macon", "C-lake-park-split"}
        df = override_input.with_columns(
            pl.col("CASE_NUMBER").is_in(list(exempt)).alias("_settled")
        )
        out = sh.override_certain_county_conflicts(
            df, path=override_crosswalk, exempt_col="_settled"
        )
        rows = _by_case(out)
        for case in exempt:
            assert rows[case]["county_override_status"] is None
            assert rows[case]["county_fips"] == rows[case]["WORKSITE_COUNTY"]
        assert sh.county_override_counts(out) == {2025: (3, 4)}

    def test_prose_after_address(self, overridden):
        facts = sh.county_override_facts(overridden, [2025])
        text = sh.county_override_prose(facts, after_address=True)
        assert text.startswith(
            "Where the address could not settle it, DOL's own worksite county is "
            "sometimes impossible"
        )


# =============================================================================
# Certain county from the worksite street address
# =============================================================================


class TestStreetCore:
    @pytest.mark.parametrize(
        ("street", "core"),
        [
            ("1 Ravinia Dr", "1 RAVINIA DR"),
            ("3225 CUMBERLAND BLVD SE STE 700", "3225 CUMBERLAND BLVD"),
            ("6425 Powers Ferry Road NW", "6425 POWERS FERRY RD"),
            ("1201 West Peachtree Street", "1201 W PEACHTREE ST"),
            ("1600 Clifton Road NE Building 18", "1600 CLIFTON RD"),
            ("1600 E Clifton Rd NE", "1600 E CLIFTON RD"),  # leading E kept
            ("100 Main St. #4", "100 MAIN ST"),
            ("614 Mt Pleasant Church Rd", "614 MT PLEASANT CHURCH RD"),
            ("614 Mount Pleasant Church Road", "614 MT PLEASANT CHURCH RD"),
            ("12 First Avenue", "12 1ST AVE"),
            ("2255 Cumberland Pkwy SE (Report to Work)", "2255 CUMBERLAND PKWY"),
            ("10 Oak St (rear", "10 OAK ST"),
            ("PO Box 123", None),
            ("Highway 19", None),
            ("7", None),
            (None, None),
            # Unit words, APARTMENT among them; a floor's ordinal goes with FLOOR.
            ("1110 HAMMOND DRIVE APARTMENT 441", "1110 HAMMOND DR"),
            ("6655 TOWN SQUARE FLR 4", "6655 TOWN SQ"),
            ("6655 Town Square, Floors 3 & 4", "6655 TOWN SQ"),
            ("101 MARIETTA ST NW 23RD FLOOR", "101 MARIETTA ST"),
            ("2475 NORTHWINDS PARKWAY SECOND FLOOR", "2475 NORTHWINDS PKWY"),
            ("1200 ABERNATHY ROAD STE.1000", "1200 ABERNATHY RD"),
            # A designator with no value right after the house number is a street.
            ("8328 OFFICE PARK DRIVE", "8328 OFFICE PARK DR"),
            # A unit block (or a stray #) before the house number.
            ("SUITE 200 1105 LAKEWOOD PARKWAY", "1105 LAKEWOOD PKWY"),
            ("APT # 314 50 STONEVIEW TRAIL", "50 STONEVIEW TRL"),
            ("BLDG. 200 1 AFLAC PARKWAY", "1 AFLAC PKWY"),
            ("SUITE 100-301 4901 OLDE TOWNE PARKWAY", "4901 OLDE TOWNE PKWY"),
            ("Floor 3rd%2520floor, 5985 State Bridge Road", "5985 STATE BRIDGE RD"),
            ("#400 1725 WINDWARD CONCOURSE", "1725 WINDWARD CONCOURSE"),
            ("# 4508 7461 BLACKMON RD", "7461 BLACKMON RD"),
            ("#1100 ABERNATHY ROAD SUITE 1700", "1100 ABERNATHY RD"),
            # A unit letter between the house number and the street.
            ("551 APT G NORTH RIDGE ROAD", "551 N RDG RD"),
            ("6205 BUILDING A PEACHTREE DUNWOODY ROAD", "6205 PEACHTREE DUNWOODY RD"),
            # A leading name.
            ("HOME OFFICE: 123 MAIN ST", "123 MAIN ST"),
            ("(HOME OFFICE) 1520 WYNRIDGE POINT", "1520 WYNRIDGE PT"),
            ("ACCENTURE 75 5TH ST NW #1100", "75 5TH ST"),
            ("A-1 CONSULTING INC. 11950 JONES BRIDGE ROAD", "11950 JONES BRIDGE RD"),
            ("3H SYSTEMS LLC, 5400 LAUREL SPRINGS PKWY", "5400 LAUREL SPRINGS PKWY"),
            ("7TH & 8TH FLOOR 100 GALLERIA PKWY SE", "100 GALLERIA PKWY"),
            ("17TH ST NW 200 17TH STREET NW", "200 17TH ST"),
            # Glued, zero-led, list-marked; numbered streets, a ZIP, a repeat.
            ("1001WINDWARD CONCOURSE", "1001 WINDWARD CONCOURSE"),
            ("740W PEACHTREE ST. NE", "740 W PEACHTREE ST"),
            ("1036A CURRAN ST NW", "1036A CURRAN ST"),
            ("04305 JEFFERSON COURT", "4305 JEFFERSON CT"),
            ("1. 5565 GLENRIDGE CONN NE", "5565 GLENRIDGE CONN"),
            ("1235 15 STREET", "1235 15 ST"),
            ("84 5 TH ST NW", "84 5TH ST"),
            ("30339 - 3100 CUMBERLAND BLVD SE", "3100 CUMBERLAND BLVD"),
            ("1 1 VERIZON PLACE", "1 VERIZON PL"),
            # Coordinates end the line.
            ("837 SEVEN OAKS RD . 31.484930 -83.222749", "837 SEVEN OAKS RD"),
            ("123 MAIN ST 31.10.18N", "123 MAIN ST"),
            # A ZIP before the house number, a label before another number.
            ("Big Lake Planting Inc 31730 9422 Mt Olive Rd", "9422 MT OLIVE RD"),
            ("Atlanta Concourse, 4 Concourse Pkwy NE", "4 CONCOURSE PKWY"),
            # A farm label closed by punctuation is dropped; without it the
            # number is the address's.
            ("Home Field: 201 Melrose Rd. (30.66879 N, 83.12070 W)", "201 MELROSE RD"),
            ("Packing House and field-764 Lawson Road", "764 LAWSON RD"),
            (
                "One Fail Swoop Farms, LLC - Fields\n2984 Lecounte Road",
                "2984 LECOUNTE RD",
            ),
            ("UNIVERSITY OF WEST GEORGIA 116 BACK CAMPUS DR.", "116 BACK CAMPUS DR"),
            ("WILLIAMS BUILDING 2877 BRANDYWINE RD", "2877 BRANDYWINE RD"),
        ],
    )
    def test_core(self, street, core):
        assert sh.street_core(street) == core

    def test_parts_keep_the_quadrant(self):
        assert sh.street_parts("3446 Lake Drive SW (report to work)") == (
            "3446 LAKE DR",
            "SW",
        )
        assert sh.street_parts("1 Ravinia Dr") == ("1 RAVINIA DR", None)

    @pytest.mark.parametrize(
        ("street", "matched", "ok"),
        [
            ("6425 Powers Ferry Rd", "6425 POWERS FERRY RD NW", True),
            (
                "2255 Cumberland Pkwy SE (Report to Work)",
                "2255 CUMBERLAND PKWY SE",
                True,
            ),
            ("3446 Lake Drive SW (report to work)", "3446 LAKE DR SE", False),
            ("1386 US HWY 1 SOUTH", "1386 US HWY 1 N", False),
            ("1600 Clifton Road NE", "1600 E CLIFTON RD NE", False),
            ("12 Main St", "14 MAIN ST", False),
            ("PO Box 3", "PO BOX 3", False),
            ("10 Executive Park East", "10 EXECUTIVE PARK E NE", True),
            ("1 Main St N E", "1 MAIN ST NE", True),
            ("5 Oak St North West", "5 OAK ST NW", True),
            ("972 Hwy 376", "972 STATE RTE 376", True),
            ("9131 GA-52", "9131 STATE RTE 52", True),
            ("5500 Sr-33", "5500 STATE RTE 33", True),
            ("2339 GA Hwy 91", "2339 STATE RTE 91", True),
            ("100 Hwy 19", "100 US HWY 19", True),
            ("100 State Rte 19", "100 US HWY 19", False),
            ("SUITE 19 1375 PEACHTREE STREET NE", "1375 PEACHTREE ST NE", True),
            ("1110 HAMMOND DRIVE APARTMENT 441", "1110 HAMMOND DR", True),
            ("HOME OFFICE - 8650 HALFORD WAY", "8650 HALFORD WAY", True),
            ("33W 14TH ST", "33W 14TH ST", True),
            ("740W PEACHTREE ST NW", "740 W PEACHTREE ST NW", True),
            ("1036A CURRAN ST NW", "1036A CURRAN ST NW", True),
            ("1036A CURRAN ST NW", "1036 CURRAN ST NW", False),
            ("13824-14982 SR 112", "14982 STATE RTE 112", False),
            ("NEAR 100 MAIN ST", "100 MAIN ST", False),
        ],
    )
    def test_streets_match(self, street, matched, ok):
        assert sh.streets_match(street, matched) is ok

    def test_two_quadrants_on_one_side(self):
        # "NW NE" names two quadrants: only an identical spelling is the same.
        assert (
            sh.street_match_kind("740 W Peachtree St NW NE", "740 W PEACHTREE ST NW")
            == "quadrant_differs"
        )

    def test_quadrant_differs_kind(self):
        assert (
            sh.street_match_kind("2455 Paces Ferry Rd NW", "2455 PACES FERRY RD SE")
            == "quadrant_differs"
        )
        assert sh.street_match_kind("12 Main St", "14 MAIN ST") is None


def _geocodes(rows: list[tuple]) -> pl.DataFrame:
    """Geocode-file rows from (street, city, zip5, match, match_type,
    matched_address, state_fips, county_fips3)."""
    frame = pl.DataFrame(
        [r[:3] for r in rows],
        schema=["street", "city", "zip5"],
        orient="row",
    )
    keys = sh.worksite_address_parts(frame, "street", "city", "zip5")
    out = []
    for key, r in zip(keys.iter_rows(named=True), rows, strict=True):
        street, city, zip5, match, mtype, matched, state, county = r
        out.append(
            {
                "address_key": key["address_key"],
                "geocode_id": "x",
                "street": key["street"],
                "city": key["city"],
                "zip5": key["zip5"],
                "match": match,
                "match_type": mtype,
                "matched_address": matched,
                "coordinates": None,
                "tiger_line_id": None,
                "tiger_side": None,
                "state_fips": state,
                "county_fips3": county,
                "tract": None,
                "block": None,
                "benchmark": sh.GEOCODER_BENCHMARK,
                "vintage": sh.GEOCODER_VINTAGE,
                "geocoded_on": "2026-09-24",
            }
        )
    return pl.DataFrame(out, schema={c: pl.Utf8 for c in sh.GEOCODE_COLUMNS})


class TestClassifyGeocodes:
    def test_reasons(self):
        g = _geocodes(
            [
                (
                    "1 Ravinia Dr",
                    "Atlanta",
                    "30346",
                    "Match",
                    "Exact",
                    "1 RAVINIA DR, ATLANTA, GA, 30346",
                    "13",
                    "089",
                ),
                (
                    "6425 Powers Ferry Rd",
                    "Atlanta",
                    "30339",
                    "Match",
                    "Non_Exact",
                    "6425 POWERS FERRY RD NW, ATLANTA, GA, 30339",
                    "13",
                    "121",
                ),
                (
                    "1600 Clifton Road NE",
                    "Atlanta",
                    "30307",
                    "Match",
                    "Non_Exact",
                    "1600 E CLIFTON RD NE, ATLANTA, GA, 30307",
                    "13",
                    "089",
                ),
                (
                    "1510 Clifton Road",
                    "Atlanta",
                    "30332",
                    "Match",
                    "Non_Exact",
                    "1510 CLIFTON RD NE, ATLANTA, GA, 30322",
                    "13",
                    "089",
                ),
                ("PO Box 1", "Moultrie", "31768", "No_Match", None, None, None, None),
                ("5 Oak St", "Tie", "31768", "Tie", None, None, None, None),
                (
                    "9 Line Rd",
                    "Lakeland",
                    "31635",
                    "Match",
                    "Exact",
                    "9 LINE RD, LAKELAND, GA, 31635",
                    "12",
                    "001",
                ),
                (
                    "545 Tarva Rd",
                    "Albany",
                    "31721",
                    "Match",
                    "Exact",
                    "545 TARVA RD, ALBANY, GA, 31721",
                    "13",
                    "095",
                ),
                (
                    "2455 Paces Ferry Rd NW",
                    "Atlanta",
                    "30339",
                    "Match",
                    "Non_Exact",
                    "2455 PACES FERRY RD SE, ATLANTA, GA, 30339",
                    "13",
                    "067",
                ),
            ]
        )
        got = dict(
            sh.classify_geocodes(g)
            .select(pl.col("address_key").str.split("|").list.first(), "address_reason")
            .iter_rows()
        )
        assert got == {
            "1 RAVINIA DR": sh.ADDRESS_EXACT,
            "6425 POWERS FERRY RD": sh.ADDRESS_STREET_VERIFIED,
            "1600 CLIFTON ROAD NE": sh.ADDRESS_STREET_DIFFERS,
            "1510 CLIFTON ROAD": sh.ADDRESS_ZIP_DIFFERS,
            "PO BOX 1": sh.ADDRESS_NO_MATCH,
            "5 OAK ST": sh.ADDRESS_NO_MATCH,
            "9 LINE RD": sh.ADDRESS_OUTSIDE_GEORGIA,
            "545 TARVA RD": sh.ADDRESS_EXCLUDED,
            "2455 PACES FERRY RD NW": sh.ADDRESS_QUADRANT_DIFFERS,
        }
        weak = sh.classify_geocodes(g).filter(
            pl.col("geocode_weak_county_fips").is_not_null()
        )
        assert weak["geocode_weak_county_fips"].to_list() == ["13067"]
        certain = sh.classify_geocodes(g).filter(
            pl.col("geocode_county_fips").is_not_null()
        )
        assert sorted(certain["geocode_county_fips"]) == ["13089", "13121"]


# (case, street, city, ZIP, DOL county) against the override crosswalk
ADDRESS_ROWS = [
    ("a-impossible", "1 Emory Dr", "Atlanta", "30322", FULTON),  # Fulton 0%
    ("b-sliver", "10 Main St", "Moultrie", "31788", "13275"),  # Thomas 0.5%
    ("c-plausible", "5 Lake Rd", "Lake Park", "31636", LOWNDES),  # Lowndes 76.6%
    ("d-confirmed", "7 Mercer Rd", "Macon", "31216", BIBB),
    ("e-blank", "8 Mercer Rd", "Macon", "31216", None),
    ("f-no-match", "PO Box 9", "Macon", "31216", MACON),
    ("g-zip-unknown", "3 Far Rd", "Macon", "99999", MACON),
    ("h-no-street", None, "Macon", "31216", MACON),
]
ADDRESS_GEOCODES = [
    (
        "1 Emory Dr",
        "Atlanta",
        "30322",
        "Match",
        "Exact",
        "1 EMORY DR, ATLANTA, GA, 30322",
        "13",
        "089",
    ),
    (
        "10 Main St",
        "Moultrie",
        "31788",
        "Match",
        "Exact",
        "10 MAIN ST, MOULTRIE, GA, 31788",
        "13",
        "071",
    ),
    (
        "5 Lake Rd",
        "Lake Park",
        "31636",
        "Match",
        "Exact",
        "5 LAKE RD, LAKE PARK, GA, 31636",
        "13",
        "101",
    ),
    (
        "7 Mercer Rd",
        "Macon",
        "31216",
        "Match",
        "Exact",
        "7 MERCER RD, MACON, GA, 31216",
        "13",
        "021",
    ),
    (
        "8 Mercer Rd",
        "Macon",
        "31216",
        "Match",
        "Exact",
        "8 MERCER RD, MACON, GA, 31216",
        "13",
        "021",
    ),
    ("PO Box 9", "Macon", "31216", "No_Match", None, None, None, None),
    (
        "3 Far Rd",
        "Macon",
        "99999",
        "Match",
        "Exact",
        "3 FAR RD, MACON, GA, 99999",
        "13",
        "021",
    ),
]


class TestPlaceByCertainAddress:
    @pytest.fixture
    def rows(self) -> pl.DataFrame:
        return pl.DataFrame(
            ADDRESS_ROWS,
            schema=[
                "CASE_NUMBER",
                "street",
                "WORKSITE_CITY",
                "WORKSITE_POSTAL_CODE",
                "county_fips",
            ],
            orient="row",
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.lit(10).alias("_certified"),
            pl.lit(11).alias("_requested"),
        )

    @pytest.fixture
    def placed(self, rows, override_crosswalk) -> pl.DataFrame:
        return sh.place_by_certain_address(
            rows,
            _geocodes(ADDRESS_GEOCODES),
            street_col="street",
            path=override_crosswalk,
        )

    def test_statuses(self, placed, rows):
        assert placed.height == rows.height
        assert placed["CASE_NUMBER"].to_list() == rows["CASE_NUMBER"].to_list()
        got = {
            r["CASE_NUMBER"]: (r["address_status"], r["county_fips"])
            for r in placed.iter_rows(named=True)
        }
        assert got == {
            "a-impossible": (sh.ADDRESS_OVERRIDDEN, DEKALB),
            "b-sliver": (sh.ADDRESS_OVERRIDDEN, COLQUITT),
            "c-plausible": (sh.ADDRESS_DISPUTED, LOWNDES),
            "d-confirmed": (sh.ADDRESS_CONFIRMED, BIBB),
            "e-blank": (sh.ADDRESS_PLACED, BIBB),
            "f-no-match": (sh.ADDRESS_UNCERTAIN, MACON),
            "g-zip-unknown": (sh.ADDRESS_DISPUTED, MACON),
            "h-no-street": (sh.ADDRESS_UNCERTAIN, MACON),
        }
        rows_ = _by_case(placed)
        assert rows_["h-no-street"]["address_reason"] == sh.ADDRESS_NO_ADDRESS
        assert rows_["a-impossible"]["address_stated_zip_share"] == 0.0
        assert rows_["b-sliver"]["address_stated_zip_share"] == pytest.approx(0.005)
        assert rows_["g-zip-unknown"]["address_stated_zip_share"] is None
        assert rows_["c-plausible"]["address_geocode_fips"] == ECHOLS

    def test_settled(self, placed):
        settled = dict(
            placed.select("CASE_NUMBER", sh.address_settled_expr()).iter_rows()
        )
        assert {k for k, v in settled.items() if v} == {
            "a-impossible",
            "b-sliver",
            "d-confirmed",
            "e-blank",
        }

    def test_missing_geocode_raises(self, rows, override_crosswalk):
        with pytest.raises(sh.MissingGeocodeError, match="1 Georgia worksite"):
            sh.place_by_certain_address(
                rows,
                _geocodes(ADDRESS_GEOCODES[1:]),
                street_col="street",
                path=override_crosswalk,
            )

    def test_counts_facts_prose(self, placed, override_crosswalk):
        import json

        assert sh.address_placement_counts(placed) == {2025: (2, 1, 1, 2, 2)}
        facts = sh.address_placement_facts(placed, [2025])
        json.dumps(facts)
        t = facts["totals"]
        assert (t["rows"], t["certain"], t["overridden"], t["placed"]) == (8, 6, 2, 1)
        assert t["overridden_positions_certified"] == 20
        assert t["disputed"] == 2
        assert t["overridden_by_corroboration"] == {sh.CORROBORATED_BY_ZIP: 2}
        assert t["uncertain_by_reason"] == {
            sh.ADDRESS_NO_ADDRESS: 1,
            sh.ADDRESS_NO_MATCH: 1,
        }
        assert {o["case_number"] for o in facts["overrides"]} == {
            "a-impossible",
            "b-sliver",
        }
        assert "WORKSITE_ADDRESS" not in json.dumps(facts)
        text = sh.address_placement_prose(facts, "LCA")
        assert "matched 6 LCAs (75%) to the same street address" in text
        assert "For 1 of them the address lies in DOL's county." in text
        assert "For 2 LCAs (20 positions certified; FY2025 2)" in text
        assert "gives a county to 1 LCA DOL left blank" in text
        assert "For 2 LCAs (20 positions certified) the address points" in text
        assert "(or the ZIP is not in the Census crosswalk)" in text
        assert "the geocoder alone cannot tell which" in text
        assert "property records" not in text  # no confirmation in this data
        assert "set aside" not in text  # no exclusion in this data
        agreement = sh.zip_rule_address_agreement(
            placed, evidence=sh.load_county_override_evidence(override_crosswalk)
        )
        # a-impossible: Fulton has no one in 30322, which is wholly DeKalb; the
        # ZIP rule would have flagged it (city Atlanta is on both sides) and
        # the address agrees with the ZIP's county.
        assert agreement["rows_where_zip_rule_would_act"] == 1
        assert agreement["crosstab"][0]["address"] == "address_agrees_with_zip_county"

    def test_distance_corroborates(self, rows, override_crosswalk):
        """Far inside its county, the address alone is enough; near the line not."""
        geocodes = _geocodes(ADDRESS_GEOCODES)
        keys = dict(
            zip(
                geocodes["street"].to_list(),
                geocodes["address_key"].to_list(),
                strict=True,
            )
        )
        asked: list[pl.DataFrame] = []

        def county_distances(pairs: pl.DataFrame) -> pl.DataFrame:
            asked.append(pairs)
            far = {keys["5 LAKE RD"]: 620.0, keys["3 FAR RD"]: 499.0}
            return pairs.with_columns(
                pl.col("address_key")
                .replace_strict(far, default=0.0)
                .alias("distance_m")
            )

        out = _by_case(
            sh.place_by_certain_address(
                rows,
                geocodes,
                street_col="street",
                county_distances=county_distances,
                path=override_crosswalk,
            )
        )
        # Measured to DOL's county, only where the address disagrees with it.
        pairs = dict(asked[0].select("address_key", "county_fips").iter_rows())
        assert pairs[keys["5 LAKE RD"]] == LOWNDES
        assert keys["7 MERCER RD"] not in pairs  # confirmed: nothing to measure
        far = out["c-plausible"]
        assert far["address_status"] == sh.ADDRESS_OVERRIDDEN
        assert far["county_fips"] == ECHOLS
        assert far["address_corroboration"] == sh.CORROBORATED_BY_DISTANCE
        assert far["address_dol_county_distance_m"] == 620.0
        near = out["g-zip-unknown"]
        assert near["address_status"] == sh.ADDRESS_DISPUTED
        assert near["county_fips"] == MACON
        assert out["a-impossible"]["address_corroboration"] == sh.CORROBORATED_BY_ZIP
        assert out["f-no-match"]["address_dol_county_distance_m"] is None

    def test_quadrant_conflict_overrides_on_zip_only(self, override_crosswalk):
        rows = pl.DataFrame(
            {
                "CASE_NUMBER": ["q-impossible", "q-plausible"],
                "street": ["1 Emory Dr NW", "5 Lake Rd NW"],
                "WORKSITE_CITY": ["Atlanta", "Lake Park"],
                "WORKSITE_POSTAL_CODE": ["30322", "31636"],
                "county_fips": [FULTON, LOWNDES],
            }
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.lit(1).alias("_certified"),
            pl.lit(1).alias("_requested"),
        )
        geocodes = _geocodes(
            [
                (
                    "1 Emory Dr NW",
                    "Atlanta",
                    "30322",
                    "Match",
                    "Non_Exact",
                    "1 EMORY DR SE, ATLANTA, GA, 30322",
                    "13",
                    "089",
                ),
                (
                    "5 Lake Rd NW",
                    "Lake Park",
                    "31636",
                    "Match",
                    "Non_Exact",
                    "5 LAKE RD SE, LAKE PARK, GA, 31636",
                    "13",
                    "101",
                ),
            ]
        )
        out = _by_case(
            sh.place_by_certain_address(
                rows,
                geocodes,
                street_col="street",
                county_distances=lambda p: p.with_columns(
                    pl.lit(9_999.0).alias("distance_m")
                ),
                path=override_crosswalk,
            )
        )
        # Fulton holds none of 30322: the ZIP test carries the weak match.
        assert out["q-impossible"]["address_status"] == sh.ADDRESS_OVERRIDDEN
        assert out["q-impossible"]["county_fips"] == DEKALB
        # Lowndes holds 76.6% of 31636: distance alone never carries it.
        assert out["q-plausible"]["address_status"] == sh.ADDRESS_UNCERTAIN
        assert out["q-plausible"]["county_fips"] == LOWNDES


class TestDistanceNeedsZipPopulation:
    """Distance alone never moves an LCA into a county the ZIP rules out."""

    def test_distance_only_override_needs_the_address_county_in_the_zip(
        self, override_crosswalk
    ):
        rows = pl.DataFrame(
            {
                "CASE_NUMBER": ["blocked", "allowed", "unknown-zip"],
                "street": ["110 Industrial Blvd", "5 Lake Rd", "9 Elm St"],
                "WORKSITE_CITY": ["Macon", "Lake Park", "Macon"],
                "WORKSITE_POSTAL_CODE": ["31216", "31636", "99999"],
                # Bibb holds all of 31216; Lowndes 76.6% of 31636.
                "county_fips": [BIBB, LOWNDES, BIBB],
            }
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.lit(1).alias("_certified"),
            pl.lit(1).alias("_requested"),
        )
        geocodes = _geocodes(
            [
                # Lands on a same-named street in Macon County, which holds
                # none of 31216 (the Eatonton / Gray failure).
                (
                    "110 Industrial Blvd",
                    "Macon",
                    "31216",
                    "Match",
                    "Exact",
                    "110 INDUSTRIAL BLVD, MACON, GA, 31216",
                    "13",
                    "193",
                ),
                # Echols holds 23.4% of 31636: distance may carry it.
                (
                    "5 Lake Rd",
                    "Lake Park",
                    "31636",
                    "Match",
                    "Exact",
                    "5 LAKE RD, LAKE PARK, GA, 31636",
                    "13",
                    "101",
                ),
                # A ZIP outside the crosswalk cannot rule a county out.
                (
                    "9 Elm St",
                    "Macon",
                    "99999",
                    "Match",
                    "Exact",
                    "9 ELM ST, MACON, GA, 99999",
                    "13",
                    "193",
                ),
            ]
        )
        placed = sh.place_by_certain_address(
            rows,
            geocodes,
            street_col="street",
            county_distances=lambda p: p.with_columns(
                pl.lit(17_004.0).alias("distance_m")
            ),
            path=override_crosswalk,
        )
        out = _by_case(placed)
        assert out["blocked"]["address_status"] == sh.ADDRESS_DISPUTED
        assert out["blocked"]["county_fips"] == BIBB
        assert out["blocked"]["address_corroboration"] is None
        assert out["allowed"]["address_status"] == sh.ADDRESS_OVERRIDDEN
        assert out["allowed"]["county_fips"] == ECHOLS
        assert out["allowed"]["address_corroboration"] == sh.CORROBORATED_BY_DISTANCE
        assert out["unknown-zip"]["address_status"] == sh.ADDRESS_OVERRIDDEN
        assert out["unknown-zip"]["county_fips"] == MACON
        facts = sh.address_placement_facts(placed, [2025])
        assert facts["totals"]["disputed_far_but_zip_rules_out_address_county"] == 1
        assert "in a county where none of the ZIP's residents live" in (
            sh.address_placement_prose(facts, "LCA")
        )

    def test_clayton_airport_confirmations_normalize(self):
        for street in (
            "2077 Convention Center Concourse",
            "4820 Massachusetts Blvd.",
            "4849 MASSACHUSETTS BLVD",
        ):
            assert sh._CONFIRMATION_COUNTY[(sh.street_core(street), "30337")] == (
                "13063"
            )


def test_geocode_county_distances(tmp_path):
    """Distances from points to a square county, in meters (0 inside it)."""
    duckdb = pytest.importorskip("duckdb")
    con = duckdb.connect()
    try:
        con.sql("LOAD spatial")
    except duckdb.Error:
        pytest.skip("DuckDB spatial extension unavailable")
    shp_dir = tmp_path / "tl_test_county20"
    shp_dir.mkdir()
    # A 0.1-degree square county around (-84.0, 33.0).
    con.sql(
        f"""COPY (SELECT '13999' AS GEOID20,
                  ST_GeomFromText('POLYGON((-84.05 32.95, -83.95 32.95,
                  -83.95 33.05, -84.05 33.05, -84.05 32.95))') AS geom)
            TO '{shp_dir}/tl_test_county20.shp' WITH (FORMAT GDAL, DRIVER
            'ESRI Shapefile', SRS 'EPSG:4269')"""
    )
    con.close()
    import zipfile

    zpath = tmp_path / "tl_test_county20.zip"
    with zipfile.ZipFile(zpath, "w") as z:
        for f in shp_dir.iterdir():
            z.write(f, f.name)
    # ~0.0107 degrees of longitude is ~1 km at 33N.
    geocodes = pl.DataFrame(
        {
            "address_key": ["inside", "one_km_east", "no_point"],
            "coordinates": ["-84.0,33.0", "-83.9393,33.0", None],
        }
    )
    pairs = pl.DataFrame(
        {
            "address_key": ["inside", "one_km_east", "no_point"],
            "county_fips": ["13999"] * 3,
        }
    )
    out = dict(
        sh.geocode_county_distances(geocodes, pairs, zpath)
        .select("address_key", "distance_m")
        .iter_rows()
    )
    assert set(out) == {"inside", "one_km_east"}
    assert out["inside"] == 0.0
    assert 900 < out["one_km_east"] < 1_150


class TestRecordsLists:
    def test_keys_normalize_like_addresses(self):
        assert (
            sh.street_core("1015 Windward Ridge Parkway"),
            "30005",
        ) in sh._CONFIRMATION_COUNTY
        assert ("1725 WINDWARD CONCOURSE", "30005") in sh._EXCLUSION_KEYS
        # One entry covers every spelling DOL used for the Eatonton plant.
        for street in ("110 Industrial Boulevard", "110 Industrial Blvd."):
            assert (sh.street_core(street), "31024") in sh._EXCLUSION_KEYS

    def test_confirmation_overrides_a_disputed_row(self, override_crosswalk):
        """Records are a second sign: a plausible DOL county within 500 m yields."""
        rows = pl.DataFrame(
            {
                "CASE_NUMBER": ["r1", "x1"],
                "street": ["4080 McGinnis Ferry Rd", "545 Tarva Rd"],
                "WORKSITE_CITY": ["Alpharetta", "Albany"],
                "WORKSITE_POSTAL_CODE": ["30005", "31721"],
                "county_fips": [FULTON, None],
            }
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.lit(1).alias("_certified"),
            pl.lit(1).alias("_requested"),
        )
        geocodes = _geocodes(
            [
                (
                    "4080 McGinnis Ferry Rd",
                    "Alpharetta",
                    "30005",
                    "Match",
                    "Exact",
                    "4080 MCGINNIS FERRY RD, ALPHARETTA, GA, 30005",
                    "13",
                    "117",
                ),
                (
                    "545 Tarva Rd",
                    "Albany",
                    "31721",
                    "Match",
                    "Exact",
                    "545 TARVA RD, ALBANY, GA, 31721",
                    "13",
                    "095",
                ),
            ]
        )
        out = _by_case(
            sh.place_by_certain_address(
                rows,
                geocodes,
                street_col="street",
                county_distances=lambda p: p.with_columns(
                    pl.lit(6.0).alias("distance_m")
                ),
                path=override_crosswalk,
            )
        )
        # 30005 is not in the miniature crosswalk: only the records can carry it.
        assert out["r1"]["address_status"] == sh.ADDRESS_OVERRIDDEN
        assert out["r1"]["county_fips"] == "13117"
        assert out["r1"]["address_corroboration"] == sh.CORROBORATED_BY_RECORDS
        # An excluded address never places a blank county.
        assert out["x1"]["address_status"] == sh.ADDRESS_UNCERTAIN
        assert out["x1"]["address_reason"] == sh.ADDRESS_EXCLUDED
        assert out["x1"]["county_fips"] is None

    def test_confirmation_county_drift_stops(self):
        geocodes = _geocodes(
            [
                (
                    "4080 McGinnis Ferry Rd",
                    "Alpharetta",
                    "30005",
                    "Match",
                    "Exact",
                    "4080 MCGINNIS FERRY RD, ALPHARETTA, GA, 30005",
                    "13",
                    "121",
                ),
            ]
        )
        with pytest.raises(ValueError, match="CONFIRMATIONS county differs"):
            sh.classify_geocodes(geocodes)


FORSYTH = "13117"


def _no_match(street: str, city: str, zip5: str) -> tuple:
    return (street, city, zip5, "No_Match", None, None, None, None)


class TestCountyPins:
    """ADDRESS_COUNTY_PINS: records settle an address the geocoder cannot match."""

    def test_keys_normalize_like_addresses(self):
        pin = sh._PIN_COUNTY
        for street in (
            "5400 LAUREL SPRINGS PARKWAY SUITE 204",
            "5400 Laurel Springs Pkwy (Petitioner Office)",
            "3H SYSTEMS LLC, 5400 LAUREL SPRINGS PKWY",
        ):
            assert pin[(sh.records_street_core(street), "30024")] == FORSYTH
        for street in (
            "ECOVUE SOLUTIONS, LLC; 6110 MCFARLAND STATION DR",
            "ECOVUE SOLUTIONS, LLC; 6110 MC FARLAND STATION DR",
            "6110 McFarland Station Drive Unit 503",
        ):
            assert pin[(sh.records_street_core(street), "30004")] == FORSYTH
        # A name with no house number, or another house number, never matches.
        assert (
            sh.records_street_core("ECOVUE SOLUTIONS, LLC, MCFARLAND STATION DR")
            is None
        )
        assert (
            sh.records_street_core("YADDALA CONSULTING LLC; 110 MCFARLAND STATION DR"),
            "30004",
        ) not in pin
        # The ZIP is part of the key.
        assert ("5400 LAUREL SPRINGS PKWY", "30044") not in pin

    def test_records_street_core(self):
        assert sh.records_street_core(None) is None
        assert sh.records_street_core("PO BOX 12") is None
        assert sh.records_street_core("#400 1725 WINDWARD CONCOURSE") == (
            "1725 WINDWARD CONCOURSE"
        )
        assert sh.records_street_core("5445 Mc Ginnis Village Pl") == (
            "5445 MCGINNIS VILLAGE PL"
        )
        # An ordinary street is read exactly as street_core reads it.
        assert sh.records_street_core("1 Ravinia Dr NE") == sh.street_core(
            "1 Ravinia Dr NE"
        )

    def test_pins_place_confirm_and_override(self, override_crosswalk):
        rows = pl.DataFrame(
            {
                "CASE_NUMBER": ["blank", "same", "other", "named", "free"],
                "street": [
                    "5400 Laurel Springs Pkwy Ste 704",
                    "5400 LAUREL SPRINGS PARKWAY",
                    "5400 Laurel Springs Pkwy",
                    "ECOVUE SOLUTIONS, LLC, 6110 MCFARLAND STATION DR",
                    "PO Box 9",
                ],
                "WORKSITE_CITY": [
                    "Suwanee",
                    "Suwanee",
                    "Suwanee",
                    "Alpharetta",
                    "Macon",
                ],
                "WORKSITE_POSTAL_CODE": ["30024", "30024", "30024", "30004", "31216"],
                "county_fips": [None, FORSYTH, "13135", FULTON, MACON],
            }
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.Series("_certified", [1, 2, 3, 4, 5]),
            pl.Series("_requested", [1, 2, 3, 4, 5]),
        )
        geocodes = _geocodes(
            [
                _no_match("5400 Laurel Springs Pkwy Ste 704", "Suwanee", "30024"),
                _no_match("5400 LAUREL SPRINGS PARKWAY", "Suwanee", "30024"),
                # A match to another street is not the address: the pin stands.
                (
                    "5400 Laurel Springs Pkwy",
                    "Suwanee",
                    "30024",
                    "Match",
                    "Non_Exact",
                    "5400 LAUREL OAK DR, SUWANEE, GA, 30024",
                    "13",
                    "135",
                ),
                _no_match(
                    "ECOVUE SOLUTIONS, LLC, 6110 MCFARLAND STATION DR",
                    "Alpharetta",
                    "30004",
                ),
                _no_match("PO Box 9", "Macon", "31216"),
            ]
        )
        measured: list[pl.DataFrame] = []

        def distances(pairs: pl.DataFrame) -> pl.DataFrame:
            measured.append(pairs)
            return pairs.with_columns(pl.lit(9_999.0).alias("distance_m"))

        placed = sh.place_by_certain_address(
            rows,
            geocodes,
            street_col="street",
            county_distances=distances,
            path=override_crosswalk,
        )
        out = _by_case(placed)
        got = {
            k: (r["address_status"], r["county_fips"], r["address_reason"])
            for k, r in out.items()
        }
        pinned = sh.ADDRESS_PINNED
        assert got == {
            "blank": (sh.ADDRESS_PLACED, FORSYTH, pinned),
            "same": (sh.ADDRESS_CONFIRMED, FORSYTH, pinned),
            "other": (sh.ADDRESS_OVERRIDDEN, FORSYTH, pinned),
            "named": (sh.ADDRESS_OVERRIDDEN, FORSYTH, pinned),
            "free": (sh.ADDRESS_UNCERTAIN, MACON, sh.ADDRESS_NO_MATCH),
        }
        assert out["other"]["address_corroboration"] == sh.CORROBORATED_BY_PIN
        assert out["other"]["address_geocode_fips"] == FORSYTH
        assert out["other"]["address_stated_fips"] == "13135"
        # A pin is never measured from a geocoded point (there is none).
        assert out["other"]["address_dol_county_distance_m"] is None
        assert not measured
        settled = dict(
            placed.select("CASE_NUMBER", sh.address_settled_expr()).iter_rows()
        )
        assert {k for k, v in settled.items() if v} == {
            "blank",
            "same",
            "other",
            "named",
        }
        assert sh.address_placement_counts(placed) == {2025: (2, 1, 1, 0, 1)}

    def test_facts_and_prose(self, override_crosswalk):
        import json

        rows = pl.DataFrame(
            {
                "CASE_NUMBER": ["p-moved", "p-blank", "p-same", "geo"],
                "street": [
                    "6110 McFarland Station Dr",
                    "6110 McFarland Station Dr",
                    "6110 McFarland Station Dr",
                    "1 Emory Dr",
                ],
                "WORKSITE_CITY": ["Alpharetta"] * 3 + ["Atlanta"],
                "WORKSITE_POSTAL_CODE": ["30004"] * 3 + ["30322"],
                "county_fips": [FULTON, None, FORSYTH, FULTON],
            }
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.Series("_certified", [10, 20, 30, 40]),
            pl.Series("_requested", [10, 20, 30, 40]),
        )
        geocodes = _geocodes(
            [
                _no_match("6110 McFarland Station Dr", "Alpharetta", "30004"),
                ADDRESS_GEOCODES[0],  # 1 Emory Dr -> DeKalb, Fulton impossible
            ]
        )
        placed = sh.place_by_certain_address(
            rows, geocodes, street_col="street", path=override_crosswalk
        )
        assert sh.address_placement_counts(placed) == {2025: (2, 1, 1, 0, 0)}
        facts = sh.address_placement_facts(placed, [2025])
        json.dumps(facts)
        t = facts["totals"]
        assert (t["pinned"], t["pinned_moved"], t["pinned_filled"]) == (3, 1, 1)
        assert t["pinned_agrees"] == 1
        assert t["pinned_positions_certified"] == 60
        assert t["pinned_moved_positions_certified"] == 10
        assert t["certain"] == 1  # the pins are not geocoder matches
        assert t["overridden_by_corroboration"] == {
            sh.CORROBORATED_BY_PIN: 1,
            sh.CORROBORATED_BY_ZIP: 1,
        }
        assert facts["pinned_by_year_county"] == [
            {
                "fiscal_year": 2025,
                "evidence": "address_records",
                "stated_county_fips": FORSYTH,
                "pinned_county_fips": FORSYTH,
                "rows": 1,
                "positions_certified": 30,
            },
            {
                "fiscal_year": 2025,
                "evidence": "address_records",
                "stated_county_fips": FULTON,
                "pinned_county_fips": FORSYTH,
                "rows": 1,
                "positions_certified": 10,
            },
            {
                "fiscal_year": 2025,
                "evidence": "address_records",
                "stated_county_fips": None,
                "pinned_county_fips": FORSYTH,
                "rows": 1,
                "positions_certified": 20,
            },
        ]
        assert {o["case_number"] for o in facts["overrides"]} == {"p-moved", "geo"}
        text = sh.address_placement_prose(facts, "LCA")
        # The geocoder sentences count the geocoder's rows only.
        assert "For 0 of them the address lies in DOL's county." in text
        assert "For 1 LCA (40 positions certified; FY2025 1)" in text
        assert "gives a county to" not in text  # the only blank was pinned
        assert (
            "3 LCAs (60 positions certified) are at addresses the geocoder cannot "
            "match (or matches in a county the records contradict) whose county "
            "the county's own tax-parcel and address-point records settle, and "
            "take that county: 1 (10 positions) moves from the county DOL gave, 1 "
            "fills a county DOL left blank, and 1 confirms DOL's county."
        ) in text
        column = sh.address_column_prose(facts, "LCA")
        assert "the address's county replaces DOL's (1 LCA)" in column
        assert "it also fills 0 counties DOL left blank" in column
        assert "(3 LCAs: 1 moved from DOL's county, 1 filled" in column

    def test_prose_without_pins_is_unchanged(self, override_crosswalk):
        rows = pl.DataFrame(
            ADDRESS_ROWS,
            schema=[
                "CASE_NUMBER",
                "street",
                "WORKSITE_CITY",
                "WORKSITE_POSTAL_CODE",
                "county_fips",
            ],
            orient="row",
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.lit(10).alias("_certified"),
            pl.lit(11).alias("_requested"),
        )
        placed = sh.place_by_certain_address(
            rows,
            _geocodes(ADDRESS_GEOCODES),
            street_col="street",
            path=override_crosswalk,
        )
        facts = sh.address_placement_facts(placed, [2025])
        assert facts["totals"]["pinned"] == 0
        assert facts["pinned_by_year_county"] == []
        for text in (
            sh.address_placement_prose(facts, "LCA"),
            sh.address_column_prose(facts, "LCA"),
        ):
            assert "tax-parcel" not in text

    def test_certain_geocode_in_the_pinned_county_confirms(self, override_crosswalk):
        """With a certain match the pin is a records confirmation, not a pin."""
        rows = pl.DataFrame(
            {
                "CASE_NUMBER": ["near"],
                "street": ["6110 McFarland Station Dr"],
                "WORKSITE_CITY": ["Alpharetta"],
                "WORKSITE_POSTAL_CODE": ["30004"],
                "county_fips": [FULTON],
            }
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.lit(1).alias("_certified"),
            pl.lit(1).alias("_requested"),
        )
        geocodes = _geocodes(
            [
                (
                    "6110 McFarland Station Dr",
                    "Alpharetta",
                    "30004",
                    "Match",
                    "Exact",
                    "6110 MCFARLAND STATION DR, ALPHARETTA, GA, 30004",
                    "13",
                    "117",
                ),
            ]
        )
        classified = sh.classify_geocodes(geocodes).row(0, named=True)
        assert classified["address_reason"] == sh.ADDRESS_EXACT
        assert classified["geocode_records_confirm"] is True
        assert classified["geocode_pinned_county_fips"] is None
        out = _by_case(
            sh.place_by_certain_address(
                rows,
                geocodes,
                street_col="street",
                county_distances=lambda p: p.with_columns(
                    pl.lit(50.0).alias("distance_m")
                ),
                path=override_crosswalk,
            )
        )["near"]
        assert (out["address_status"], out["county_fips"]) == (
            sh.ADDRESS_OVERRIDDEN,
            FORSYTH,
        )
        assert out["address_corroboration"] == sh.CORROBORATED_BY_RECORDS

    def test_certain_geocode_elsewhere_stops_the_run(self):
        geocodes = _geocodes(
            [
                (
                    "5400 Laurel Springs Pkwy",
                    "Suwanee",
                    "30024",
                    "Match",
                    "Exact",
                    "5400 LAUREL SPRINGS PKWY, SUWANEE, GA, 30024",
                    "13",
                    "135",
                ),
            ]
        )
        with pytest.raises(ValueError, match="ADDRESS_SITE_PINS county differs"):
            sh.classify_geocodes(geocodes)

    def test_pin_overrules_an_excluded_geocode(self):
        """An excluded geocode is not certain, so its pin applies."""
        geocodes = _geocodes(
            [
                (
                    "#400 1725 Windward Concourse",
                    "Alpharetta",
                    "30005",
                    "Match",
                    "Exact",
                    "1725 WINDWARD CONCOURSE, ALPHARETTA, GA, 30005",
                    "13",
                    "121",
                ),
            ]
        )
        got = sh.classify_geocodes(geocodes).row(0, named=True)
        assert got["address_reason"] == sh.ADDRESS_PINNED
        assert got["geocode_county_fips"] is None
        assert got["geocode_pinned_county_fips"] == FORSYTH

    def test_bad_entries_stop_the_import(self, monkeypatch):
        sh._check_records_lists()
        monkeypatch.setitem(
            sh.ADDRESS_COUNTY_PINS, ("PO Box 1", "30024"), (FORSYTH, "x")
        )
        with pytest.raises(ValueError, match="unusable key"):
            sh._check_records_lists()
        monkeypatch.delitem(sh.ADDRESS_COUNTY_PINS, ("PO Box 1", "30024"))
        monkeypatch.setitem(sh._PIN_COUNTY, ("4080 MCGINNIS FERRY RD", "30005"), FULTON)
        monkeypatch.setitem(
            sh._ADDRESS_PIN_COUNTY, ("4080 MCGINNIS FERRY RD", "30005"), FULTON
        )
        monkeypatch.setitem(
            sh.ADDRESS_COUNTY_PINS, ("4080 McGinnis Ferry Rd", "30005"), (FULTON, "x")
        )
        with pytest.raises(ValueError, match="disagree"):
            sh._check_records_lists()


class TestStreetLineReading:
    """read_street_line / street_parts / geocoder_street (2026-09-26 parser)."""

    @pytest.mark.parametrize(
        "street",
        [
            # A range or list of sites, or a bare suite: no single house number.
            "13824-14982 SR 112",
            "300-700 NORTH POINT PKWY",
            "1 & 3 EDISON DRIVE",
            "3401/3450 ATLANTA INDUSTRIAL PARKWAY",
            "1110 - 400 GALLERIA PKWY SE",
            "400-1725 WINDWARD CONCOURSE",
            "4333 4408 3474 3475 3236 4516 COFFEE RD",
            "TERMINUS 100 3280 PEACHTREE RD",
            # A numeric unit value between two numbers, or no other number.
            "110 SUITE 2975 GATEWAY DRIVE",
            "BUILDING 12 CORPORATE SQUARE BLVD NE",
            # Another place, a mailing address, a route, a distance.
            "NEAR 100 MAIN ST",
            "C/O ACME 100 MAIN ST",
            "P.O.BOX 70 101-A MERCER DR.",
            "US HIGHWAY 82 WEST",
            "T&R FARM ANTIOCH RD. 10 MILES SOUTH OF HOMERVILLE",
            # Coordinates, a zero house number, a unit alone.
            "31.582036 -82.253635",
            "31°09'11.7''N 84°18'13 W",
            "31.10.18N 82.43.15W",
            "0 REGAN",
            "APT 412",
            # Joined lists, a route after a number, a MT street after a number.
            "1525 AND 1505 WINDWARD CONCOURSE",
            "170 and 200 17th Street NW",
            "ATL20 21 1435 Hwy 54 W",
            "1000-1098 Mt. Moriah Rd",
            # Field and shed labels, a measure, a state route, letter-O typos.
            "Field 1: Radford Road, Quitman",
            "FIELD 1- HWY 376 E AND CARTER RD.",
            "SHED 6285, PASTURE 6021, DANNYS 600",
            "Moody Altman Field 20 Acres Lat: 31.5",
            "Georgia 133 N (Gay N Field)",
            "16OO  Peachtree Street, NW",
            "1OO TECHNOLOGY DRIVE",
        ],
    )
    def test_unreadable_lines(self, street):
        assert sh.read_street_line(street) is None
        assert sh.street_core(street) is None

    @pytest.mark.parametrize(
        ("street", "sent"),
        [
            ("BLDG. 200 1 AFLAC PARKWAY", "1 AFLAC PARKWAY"),
            ("#400 1725 WINDWARD CONCOURSE", "1725 WINDWARD CONCOURSE"),
            ("1001WINDWARD CONCOURSE", "1001 WINDWARD CONCOURSE"),
            ("551 APT G NORTH RIDGE ROAD", "551 NORTH RIDGE ROAD"),
            ("ACCENTURE 75 5TH ST NW #1100", "75 5TH ST NW #1100"),
            ("04305 JEFFERSON COURT", "4305 JEFFERSON COURT"),
            # Every other line is sent as written, so its geocode stays put.
            (
                "1725 Windward Concourse, Suite 400",
                "1725 Windward Concourse, Suite 400",
            ),
            (
                "2255 Cumberland Pkwy SE (Report to Work)",
                "2255 Cumberland Pkwy SE (Report to Work)",
            ),
            ("9131 GA-52", "9131 GA-52"),
            ("13824-14982 SR 112", "13824-14982 SR 112"),
            ("PO Box 123", "PO Box 123"),
            (None, None),
        ],
    )
    def test_geocoder_street(self, street, sent):
        assert sh.geocoder_street(street) == sent

    def test_the_address_key_is_the_sent_street(self):
        frame = pl.DataFrame(
            {
                "s": ["BLDG. 200 1 Aflac Parkway", "1 Aflac Parkway", None],
                "c": ["Columbus", "Columbus", "Columbus"],
                "z": ["31999", "31999-0001", "31999"],
            }
        )
        parts = sh.worksite_address_parts(frame, "s", "c", "z")
        assert parts["address_key"].to_list() == [
            "1 AFLAC PARKWAY|COLUMBUS|31999",
            "1 AFLAC PARKWAY|COLUMBUS|31999",
            None,
        ]
        assert parts["street"].to_list() == ["1 AFLAC PARKWAY", "1 AFLAC PARKWAY", None]

    def test_records_keys_read_the_same_way(self):
        # The floor-ordinal rule folds the "2nd Floor" spellings into one key.
        assert sh.records_street_core("2 Ravinia Dr NE 2nd Floor") == "2 RAVINIA DR"
        assert (sh.records_street_core("2 Ravinia Dr 2nd Floor"), "30346") in (
            sh._PIN_COUNTY
        )
        assert sh.records_street_core("Floor 1, 5985 State Bridge Road") == (
            "5985 STATE BRIDGE RD"
        )


BARTOW, WHITE_COUNTY = "13015", "13311"


class TestSitePins:
    """ADDRESS_SITE_PINS: the owner-name / map-location evidence standard."""

    def test_every_entry_carries_its_evidence(self):
        assert sh.ADDRESS_SITE_PINS
        for site in sh.ADDRESS_SITE_PINS.values():
            assert re.fullmatch(r"13\d{3}", site.county)
            assert site.parcel.strip() and site.layer.strip()
            assert site.corroboration.strip()
            assert site.found_by and set(site.found_by) <= set(sh.SITE_FOUND_BY)
        assert not sh._ADDRESS_PIN_COUNTY.keys() & sh._SITE_PIN_COUNTY.keys()
        assert sh._PIN_COUNTY == {**sh._ADDRESS_PIN_COUNTY, **sh._SITE_PIN_COUNTY}

    def test_keys_normalize_like_addresses(self):
        pin = sh._SITE_PIN_COUNTY
        for street in ("100 QCells Parkway", "100 Q Cells Pkwy", "100 QCell Pkwy."):
            assert pin[(sh.records_street_core(street), "30184")] == BARTOW
        for street in ("1 CNN CENTER NORTH WEST", "1 CNN Center , "):
            assert pin[(sh.records_street_core(street), "30303")] == FULTON
        assert pin[(sh.records_street_core("1364 Clifton Rd., NE"), "30322")] == DEKALB
        # The CNN Center name alone has no house number: never pinned.
        assert sh.records_street_core("ONE CNN CENTER") is None

    def test_classify_tells_the_standards_apart(self):
        geocodes = _geocodes(
            [
                _no_match("100 QCells Parkway", "White", "30184"),
                _no_match("2900 Westside Pkwy", "Alpharetta", "30004"),
                _no_match("12 Nowhere Ln", "White", "30184"),
            ]
        )
        got = {
            r["address_key"].split("|")[0]: r
            for r in sh.classify_geocodes(geocodes).iter_rows(named=True)
        }
        assert got["100 QCELLS PARKWAY"]["address_reason"] == sh.ADDRESS_SITE_PINNED
        assert got["100 QCELLS PARKWAY"]["geocode_pinned_county_fips"] == BARTOW
        assert got["2900 WESTSIDE PKWY"]["address_reason"] == sh.ADDRESS_PINNED
        assert got["2900 WESTSIDE PKWY"]["geocode_pinned_county_fips"] == FULTON
        assert got["12 NOWHERE LN"]["address_reason"] == sh.ADDRESS_NO_MATCH
        assert got["12 NOWHERE LN"]["geocode_pinned_county_fips"] is None

    def test_place_count_and_describe(self, override_crosswalk):
        import json

        rows = pl.DataFrame(
            {
                "CASE_NUMBER": ["white", "bartow", "blank", "clifton", "westside"],
                "street": [
                    "100 QCells Parkway",
                    "100 Qcells Pkwy",
                    "100 Q Cells Pkwy",
                    "1364 Clifton Road NE",
                    "2900 Westside Pkwy",
                ],
                "WORKSITE_CITY": ["White", "White", "White", "Atlanta", "Alpharetta"],
                "WORKSITE_POSTAL_CODE": ["30184", "30184", "30184", "30322", "30004"],
                "county_fips": [WHITE_COUNTY, BARTOW, None, FULTON, FORSYTH],
            }
        ).with_columns(
            pl.lit(2025, dtype=pl.Int32).alias("year"),
            pl.col("county_fips").alias("WORKSITE_COUNTY"),
            pl.Series("_certified", [1, 2, 3, 4, 5]),
            pl.Series("_requested", [1, 2, 3, 4, 5]),
        )
        geocodes = _geocodes(
            [
                _no_match(s, c, z)
                for s, c, z in rows.select(
                    "street", "WORKSITE_CITY", "WORKSITE_POSTAL_CODE"
                ).iter_rows()
            ]
        )
        placed = sh.place_by_certain_address(
            rows, geocodes, street_col="street", path=override_crosswalk
        )
        out = _by_case(placed)
        assert (out["white"]["address_status"], out["white"]["county_fips"]) == (
            sh.ADDRESS_OVERRIDDEN,
            BARTOW,
        )
        assert out["white"]["address_reason"] == sh.ADDRESS_SITE_PINNED
        assert out["white"]["address_corroboration"] == sh.CORROBORATED_BY_SITE_PIN
        assert out["bartow"]["address_status"] == sh.ADDRESS_CONFIRMED
        assert (out["blank"]["address_status"], out["blank"]["county_fips"]) == (
            sh.ADDRESS_PLACED,
            BARTOW,
        )
        assert (
            out["clifton"]["county_fips"],
            out["clifton"]["address_corroboration"],
        ) == (
            DEKALB,
            sh.CORROBORATED_BY_SITE_PIN,
        )
        assert out["westside"]["address_reason"] == sh.ADDRESS_PINNED
        assert out["westside"]["address_corroboration"] == sh.CORROBORATED_BY_PIN
        assert out["westside"]["county_fips"] == FULTON

        facts = sh.address_placement_facts(placed, [2025])
        json.dumps(facts)
        t = facts["totals"]
        assert (t["pinned"], t["pinned_moved"], t["pinned_filled"]) == (5, 3, 1)
        assert (t["site_pinned"], t["site_pinned_positions_certified"]) == (4, 10)
        assert (t["site_pinned_moved"], t["site_pinned_moved_positions_certified"]) == (
            2,
            5,
        )
        assert (t["site_pinned_filled"], t["site_pinned_agrees"]) == (1, 1)
        assert t["overridden_by_corroboration"] == {
            sh.CORROBORATED_BY_PIN: 1,
            sh.CORROBORATED_BY_SITE_PIN: 2,
        }
        assert {
            (r["evidence"], r["stated_county_fips"], r["pinned_county_fips"], r["rows"])
            for r in facts["pinned_by_year_county"]
        } == {
            ("site_parcel", WHITE_COUNTY, BARTOW, 1),
            ("site_parcel", BARTOW, BARTOW, 1),
            ("site_parcel", None, BARTOW, 1),
            ("site_parcel", FULTON, DEKALB, 1),
            ("address_records", FORSYTH, FULTON, 1),
        }
        assert "ADDRESS_SITE_PINS" in facts["rule"]
        text = sh.address_placement_prose(facts, "LCA")
        assert (
            "(4 at landmark sites whose county parcel is filed under another "
            "address and was found by owner name or map location, each confirmed "
            "by an independent source), and take that county: 3 (" in text
        )
        assert (
            "(5 LCAs: 3 moved from DOL's county, 1 filled where DOL left it blank; "
            "at 4 of them, landmark sites, a parcel found by owner name or map "
            "location and confirmed by an independent source)."
        ) in sh.address_column_prose(facts, "LCA")

    def test_a_certain_geocode_elsewhere_stops_the_run(self):
        geocodes = _geocodes(
            [
                (
                    "1364 Clifton Rd NE",
                    "Atlanta",
                    "30322",
                    "Match",
                    "Exact",
                    "1364 CLIFTON RD NE, ATLANTA, GA, 30322",
                    "13",
                    "121",
                ),
            ]
        )
        with pytest.raises(ValueError, match="ADDRESS_SITE_PINS county differs"):
            sh.classify_geocodes(geocodes)

    def test_a_certain_geocode_in_the_county_confirms(self):
        geocodes = _geocodes(
            [
                (
                    "1364 Clifton Rd NE",
                    "Atlanta",
                    "30322",
                    "Match",
                    "Exact",
                    "1364 CLIFTON RD NE, ATLANTA, GA, 30322",
                    "13",
                    "089",
                ),
            ]
        )
        got = sh.classify_geocodes(geocodes).row(0, named=True)
        assert got["address_reason"] == sh.ADDRESS_EXACT
        assert got["geocode_records_confirm"] is True
        assert got["geocode_pinned_county_fips"] is None

    @pytest.mark.parametrize(
        ("change", "message"),
        [
            ({"parcel": " "}, "parcel or layer"),
            ({"layer": ""}, "parcel or layer"),
            ({"found_by": ()}, "found_by"),
            ({"found_by": ("nominatim_house_number",)}, "found_by"),
            ({"corroboration": " "}, "independent corroboration"),
            ({"county": "1315"}, "Georgia county FIPS"),
        ],
    )
    def test_incomplete_evidence_stops_the_import(self, monkeypatch, change, message):
        import dataclasses

        key = ("100 Qcells Pkwy", "30184")
        site = dataclasses.replace(sh.ADDRESS_SITE_PINS[key], **change)
        monkeypatch.setitem(sh.ADDRESS_SITE_PINS, key, site)
        with pytest.raises(ValueError, match=message):
            sh._check_records_lists()

    def test_an_address_in_both_standards_stops_the_import(self, monkeypatch):
        key = ("100 QCELLS PKWY", "30184")
        monkeypatch.setitem(sh._ADDRESS_PIN_COUNTY, key, BARTOW)
        monkeypatch.setitem(
            sh.ADDRESS_COUNTY_PINS, ("100 Qcells Pkwy", "30184"), (BARTOW, "x")
        )
        with pytest.raises(ValueError, match="both pin standards"):
            sh._check_records_lists()


class TestGeocoderSiblingFile:
    """geocode_worksites keeps an address in exactly one of the two files."""

    @staticmethod
    def _write(path: Path, rows: list[tuple[str, str | None]]) -> None:
        from src.etl.immigration.dol_oflc import geocode_worksites as gw

        path.parent.mkdir(parents=True, exist_ok=True)
        pl.DataFrame(
            [
                {c: None for c in sh.GEOCODE_COLUMNS}
                | {
                    "address_key": key,
                    "geocode_id": gw.geocode_id(key),
                    "street": key.split("|")[0],
                    "match": "Match" if county else "No_Match",
                    "county_fips3": county,
                    "geocoded_on": "2026-09-24",
                }
                for key, county in rows
            ],
            schema={c: pl.Utf8 for c in sh.GEOCODE_COLUMNS},
        ).write_csv(path)

    def _setup(self, tmp_path, monkeypatch, child_answer: str):
        from types import SimpleNamespace

        from src.etl.immigration.dol_oflc import geocode_worksites as gw

        root = tmp_path / "dol_oflc"
        self._write(root / "parent" / sh.GEOCODE_FILENAME, [("A|X|30001", "121")])
        self._write(
            root / "child" / sh.GEOCODE_FILENAME,
            [("A|X|30001", child_answer), ("B|X|30002", "117")],
        )
        addresses = pl.DataFrame(
            {
                "address_key": ["A|X|30001", "B|X|30002"],
                "street": ["A", "B"],
                "city": ["X", "X"],
                "zip5": ["30001", "30002"],
            }
        )
        fake = SimpleNamespace(georgia_worksite_addresses=lambda: addresses)
        monkeypatch.setattr(gw, "BRONZE_ROOT", root)
        monkeypatch.setattr(gw, "GEOCODE_SIBLINGS", {"child": "parent"})
        monkeypatch.setattr(
            gw, "importlib", SimpleNamespace(import_module=lambda _: fake)
        )

        def no_request(rows):
            raise AssertionError(f"geocoder called for {rows}")

        monkeypatch.setattr(gw, "geocode", no_request)
        return gw, root

    def test_rows_the_sibling_now_answers_leave_the_file(self, tmp_path, monkeypatch):
        gw, root = self._setup(tmp_path, monkeypatch, child_answer="121")
        gw.run_topic("child", dry_run=True)  # a dry run writes nothing
        assert pl.read_csv(root / "child" / sh.GEOCODE_FILENAME).height == 2
        gw.run_topic("child", dry_run=False)
        kept = pl.read_csv(root / "child" / sh.GEOCODE_FILENAME, infer_schema=False)
        assert kept["address_key"].to_list() == ["B|X|30002"]

    def test_a_different_answer_stops_the_run(self, tmp_path, monkeypatch):
        gw, _root = self._setup(tmp_path, monkeypatch, child_answer="117")
        with pytest.raises(ValueError, match="different answers"):
            gw.run_topic("child", dry_run=False)
