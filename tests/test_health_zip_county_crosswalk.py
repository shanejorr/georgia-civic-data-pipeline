"""Pure-function tests for HRSA's ZIP-to-ZCTA crosswalk path.

No bronze and no gold (CI has neither): the edition rule, the per-edition
checks, ``resolve_zcta``, the patients' allocation accounting and the
facilities' placement pins, on small in-memory inputs.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from src.etl.health import _zip_county as zc
from src.etl.health.hrsa.health_center_patients import transform as hcp
from src.etl.health.samhsa.treatment_facilities import transform as tf
from src.utils.transformers import TransformManifest

COLUMNS = zc.HRSA_XWALK_COLUMNS


def _xwalk_df(rows: list[tuple[str, str, str, str, str, str]]) -> pl.DataFrame:
    return pl.DataFrame(rows, schema=COLUMNS, orient="row")


def _shares(rows: list[tuple[str, str, int, int]]) -> pl.DataFrame:
    """(zcta, county_fips, population, zcta_population) -> the shares table."""
    return pl.DataFrame(
        rows,
        schema={
            "zcta": pl.Utf8,
            "county_fips": pl.Utf8,
            "population": pl.Int64,
            "zcta_population": pl.Int64,
        },
        orient="row",
    ).with_columns((pl.col("population") / pl.col("zcta_population")).alias("share"))


def _zip_county(rows) -> zc.ZipCounty:
    shares = _shares(rows)
    return zc.ZipCounty(shares=shares, national_zctas=frozenset(shares["zcta"]))


def _crosswalk(rows: list[tuple[int, str, str]]) -> zc.ZipZctaCrosswalk:
    """(edition, zip, zcta) -> a crosswalk over those editions."""
    mapping = pl.DataFrame(
        [(e, z, c, "Post Office or large volume customer") for e, z, c in rows],
        schema={
            "edition": pl.Int32,
            "zip": pl.Utf8,
            "zcta": pl.Utf8,
            "zip_type": pl.Utf8,
        },
        orient="row",
    )
    return zc.ZipZctaCrosswalk(
        mapping=mapping, editions=tuple(sorted({e for e, _, _ in rows}))
    )


# --- the edition rule --------------------------------------------------------


@pytest.mark.parametrize(
    ("year", "expected"),
    [
        (2005, 2022),
        (2021, 2022),
        (2022, 2022),
        (2023, 2023),
        (2025, 2025),
        (2030, 2025),
    ],
)
def test_nearest_edition_own_else_nearest(year, expected):
    assert zc.nearest_edition(year, (2022, 2023, 2024, 2025)) == expected


def test_nearest_edition_ties_go_to_the_earlier():
    assert zc.nearest_edition(2023, (2022, 2024)) == 2022


def test_nearest_edition_needs_an_edition():
    with pytest.raises(ValueError, match="No usable"):
        zc.nearest_edition(2024, ())


def test_unusable_editions_are_never_offered():
    assert set(zc.HRSA_XWALK_UNUSABLE) == {2021}
    assert set(zc.HRSA_XWALK_UNUSABLE) <= set(zc.HRSA_XWALK_EDITIONS)
    assert set(zc.HRSA_XWALK_PINS) == set(zc.HRSA_XWALK_EDITIONS)


# --- per-edition checks ------------------------------------------------------

GA_ZCTAS = frozenset({"30060", "31015", "36855"})
NATIONAL = GA_ZCTAS | {"10001"}
MATCH, SPATIAL = zc.JOIN_MATCH, zc.JOIN_SPATIAL
AREA, PO = "Zip Code Area", "Post Office or large volume customer"


def _clean_rows():
    return [
        ("30060", "Marietta", "GA", AREA, "30060", MATCH),
        ("31015", "Cordele", "GA", AREA, "31015", MATCH),
        ("31010", "Cordele", "GA", PO, "31015", SPATIAL),
        ("30061", "Marietta", "GA", PO, "30060", SPATIAL),
        ("36855", "Five Points", "AL", AREA, "36855", MATCH),
        ("10001", "New York", "NY", AREA, "10001", MATCH),
    ]


def test_check_edition_clean():
    f = zc.check_crosswalk_edition(_xwalk_df(_clean_rows()), 2025, GA_ZCTAS, NATIONAL)
    assert (f["georgia_zips"], f["non_zcta"], f["placed"]) == (5, 2, 2)
    assert f["outside"] == [] and f["contradicts"] == []
    assert sorted(f["mapping"].select("zip", "zcta").rows()) == [
        ("30061", "30060"),
        ("31010", "31015"),
    ]


def test_check_edition_reports_a_zcta_outside_georgias_set():
    rows = _clean_rows() + [("30475", "Vidalia", "GA", PO, "30475", MATCH)]
    f = zc.check_crosswalk_edition(_xwalk_df(rows), 2021, GA_ZCTAS, NATIONAL)
    assert [r[0] for r in f["outside"]] == ["30475"]
    assert f["placed"] == 2  # the outside ZIP is not placed


def test_check_edition_reports_a_contradicted_zcta_zip():
    rows = _clean_rows()
    rows[1] = ("31015", "Cordele", "GA", AREA, "30060", SPATIAL)
    f = zc.check_crosswalk_edition(_xwalk_df(rows), 2021, GA_ZCTAS, NATIONAL)
    assert [r[0] for r in f["contradicts"]] == ["31015"]


@pytest.mark.parametrize(
    "bad",
    [
        ("31010", "Cordele", "GA", PO, "31015", SPATIAL),  # repeated Georgia ZIP
        ("31011", "Cordele", "GA", PO, "3101", SPATIAL),  # ZCTA not 5 digits
        ("31012", "Cordele", "GA", PO, "31015", MATCH),  # join type disagrees
        ("31013", "Cordele", "AL", PO, "31015", SPATIAL),  # Georgia ZIP, other state
        ("31014", "Cordele", "GA", "Unique", "31015", SPATIAL),  # unknown ZIP type
    ],
)
def test_check_edition_stops_on_a_malformed_georgia_row(bad):
    with pytest.raises(ValueError, match="HRSA crosswalk 2025"):
        zc.check_crosswalk_edition(
            _xwalk_df(_clean_rows() + [bad]), 2025, GA_ZCTAS, NATIONAL
        )


# --- resolve_zcta ------------------------------------------------------------

ZIP_COUNTY = _zip_county(
    [
        ("30060", "13067", 100, 100),  # Cobb
        ("31015", "13081", 90, 100),  # Crisp 90%
        ("31015", "13093", 10, 100),  # Dooly 10%
    ]
)
CROSSWALK = _crosswalk(
    [
        (2022, "31010", "31015"),
        (2025, "31010", "31015"),
        (2025, "30061", "30060"),  # only in the 2025 edition
    ]
)


def test_resolve_zcta_sources_and_editions():
    df = pl.DataFrame(
        {
            "year": [2010, 2010, 2024, 2025, 2025],
            "zip": ["30060", "31010", "30061", "30061", "39887"],
        },
        schema={"year": pl.Int32, "zip": pl.Utf8},
    )
    out = zc.resolve_zcta(df, "zip", "year", ZIP_COUNTY, CROSSWALK)
    assert out.height == df.height
    assert out.select("zip", "zcta", "zcta_source", "xwalk_edition").rows() == [
        ("30060", "30060", zc.ZCTA_SOURCE_ZCTA, None),
        ("31010", "31015", zc.ZCTA_SOURCE_CROSSWALK, 2022),
        # 2024 uses the 2025 edition here (nearest), which lists 30061
        ("30061", "30060", zc.ZCTA_SOURCE_CROSSWALK, 2025),
        ("30061", "30060", zc.ZCTA_SOURCE_CROSSWALK, 2025),
        ("39887", None, None, None),  # in neither source: unplaced
    ]


def test_crosswalk_never_overrides_a_zcta_zip():
    xw = _crosswalk([(2025, "30060", "31015")])  # a (bad) row for a ZCTA ZIP
    df = pl.DataFrame(
        {"year": [2025], "zip": ["30060"]}, schema={"year": pl.Int32, "zip": pl.Utf8}
    )
    out = zc.resolve_zcta(df, "zip", "year", ZIP_COUNTY, xw)
    assert out.select("zcta", "zcta_source").row(0) == ("30060", zc.ZCTA_SOURCE_ZCTA)


def test_read_zip_county_never_reads_the_crosswalk():
    """The clinicians' rule: no crosswalk inside read_zip_county or largest_county."""
    import inspect

    for fn in (zc.read_zip_county, zc.ZipCounty.largest_county, zc.allocate):
        assert "crosswalk" not in inspect.getsource(fn).lower()


# --- patients: allocation accounting ----------------------------------------


def _cells(rows):
    """(year, zip, insurance, status, patients) -> transform cells."""
    return pl.DataFrame(
        [
            (y, hcp.AWARDEE, "1", hcp.GEORGIA, z, hcp.ZIP_ROW, ins, None, st, p)
            for y, z, ins, st, p in rows
        ],
        schema={
            "year": pl.Int32,
            "program": pl.Utf8,
            "awardee_id": pl.Utf8,
            "state": pl.Utf8,
            "zip": pl.Utf8,
            "zip_code_type": pl.Utf8,
            "insurance": pl.Utf8,
            "cell": pl.Utf8,
            "status": pl.Utf8,
            "patients": pl.Int64,
        },
        orient="row",
    )


def test_allocate_cells_places_crosswalk_zips_and_counts_the_rest():
    cells = _cells(
        [
            (2025, "30060", "all", hcp.NUMERIC, 50),
            (2025, "31010", "all", hcp.NUMERIC, 100),  # PO box -> 31015
            (2025, "39887", "all", hcp.NUMERIC, 7),  # neither source
            (2025, "31010", "all", hcp.SUPPRESSED, None),  # suppressed: unplaced
        ]
    )
    by_county, acc = hcp.allocate_cells(cells, ZIP_COUNTY, CROSSWALK)
    got = dict(by_county.select("county_fips", "allocated").rows())
    assert got == pytest.approx({"13067": 50.0, "13081": 90.0, "13093": 10.0})
    row = acc.row(0, named=True)
    assert row["georgia_zip_patients"] == 157
    assert row["non_zcta_patients"] == 107
    assert row["crosswalk_patients"] == 100
    assert row["unplaced_zip_patients"] == 7
    assert row["placed"] == pytest.approx(150.0)


def test_cell_counts_kinds():
    cells = _cells(
        [
            (2025, "30060", "all", hcp.NUMERIC, 50),
            (2025, "31010", "all", hcp.NUMERIC, 100),
            (2025, "39887", "all", hcp.NUMERIC, 7),
        ]
    )
    kinds = dict(
        hcp.cell_counts(cells, ZIP_COUNTY, CROSSWALK).select("kind", "patients").rows()
    )
    assert kinds == {"georgia_zcta": 50, "crosswalk_zip": 100, "unplaced_zip": 7}


# --- facilities: placement pins ----------------------------------------------

PIN_COUNTY = _zip_county(
    [
        ("31792", "13275", 100, 100),  # Thomas
        ("30458", "13031", 100, 100),  # Bulloch
        ("30060", "13067", 100, 100),  # Cobb
    ]
)
COUNTIES = pl.DataFrame(
    {
        "county_fips": ["13275", "13031", "13067"],
        "county_name": ["Thomas", "Bulloch", "Cobb"],
    }
)


def _listings(zips: list[tuple[int, str]]) -> pl.DataFrame:
    return pl.DataFrame(
        [(y, "SU", f"{y}-SU-{i}", z) for i, (y, z) in enumerate(zips)],
        schema={
            "year": pl.Int32,
            "kind": pl.Utf8,
            "listing_id": pl.Utf8,
            "zip5": pl.Utf8,
        },
        orient="row",
    )


def _manifest(tmp_path: Path) -> TransformManifest:
    return TransformManifest(topic=tf.TOPIC, bronze_dir=tmp_path, gold_dir=tmp_path)


def test_place_listings_through_the_crosswalk(tmp_path):
    xw = _crosswalk(
        [(2022, "31799", "31792"), (2022, "30459", "30458"), (2022, "30061", "30060")]
    )
    listings = _listings(
        [(2021, "31799"), (2022, "30459"), (2024, "30061"), (2024, "30060")]
    )
    placed, facts = tf.place_listings(
        listings, PIN_COUNTY, xw, COUNTIES, _manifest(tmp_path)
    )
    assert placed["county_fips"].to_list() == ["13275", "13031", "13067", "13067"]
    assert facts["listings_by_crosswalk"] == 3
    assert facts["listings_by_zcta"] == 1


def test_place_listings_stops_when_a_pin_moves(tmp_path):
    xw = _crosswalk(
        [(2022, "31799", "30458"), (2022, "30459", "30458"), (2022, "30061", "30060")]
    )
    listings = _listings([(2022, "31799"), (2022, "30459"), (2022, "30061")])
    with pytest.raises(ValueError, match="no longer places the pinned ZIPs"):
        tf.place_listings(listings, PIN_COUNTY, xw, COUNTIES, _manifest(tmp_path))


def test_place_listings_stops_on_an_unplaced_listing(tmp_path):
    xw = _crosswalk([(2022, "31799", "31792")])
    listings = _listings([(2022, "39887")])
    with pytest.raises(ValueError, match="neither a Georgia 2020 ZCTA"):
        tf.place_listings(listings, PIN_COUNTY, xw, COUNTIES, _manifest(tmp_path))


def test_crosswalk_pins_are_the_former_hand_pins():
    assert {
        z: (p.zcta, p.county_fips) for z, p in tf.CROSSWALK_PLACEMENT_PINS.items()
    } == {
        "31799": ("31792", "13275"),
        "30459": ("30458", "13031"),
        "30061": ("30060", "13067"),
    }
