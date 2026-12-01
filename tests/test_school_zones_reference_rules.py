"""Reference-layer rules of the school-zone build: which 2020 blocks a
district serves at a grade (Fort Benning's secondary pieces, Fort Stewart's
grades 7-12), grade runs cut where an extension starts, and the ArcGIS page
check. Synthetic inputs; no gold or network."""

import json

import numpy as np
import polars as pl
import pytest
import shapely

from src.etl.education.school_zones import build_geometry_layers as layers
from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.etl.education.school_zones.school_attendance_zones._fetch import FetchError
from src.etl.education.school_zones.school_attendance_zones.adapters import arcgis_rest

UNIFIED = shapely.box(0, 0, 1, 1)
EXTENSION = shapely.box(1, 0, 2, 1)


def _outlines(census_id, geoid, low, high):
    return {
        "999": {
            "unified": UNIFIED,
            "district_census_id": census_id,
            "extensions": [
                {
                    "geometry": EXTENSION,
                    "grade_low": low,
                    "grade_high": high,
                    "tiger_geoid": geoid,
                }
            ],
        }
    }


@pytest.fixture(autouse=True)
def _clear_caches():
    ref.container.cache_clear()
    yield
    ref.container.cache_clear()


@pytest.mark.parametrize(
    ("unified", "geoid", "secondary"),
    [("01050", "1313053", "13053"), ("03870", "1313215", "13215")],
)
def test_secondary_blocks_count_for_high_school_only(
    monkeypatch, unified, geoid, secondary
):
    """The Block Assignment File tags Fort Benning's blocks with the
    secondary-only district's own id, not the serving district's."""
    rows = pl.DataFrame(
        {
            "district_census_id": [unified, None, None],
            "secondary_district_census_id": [None, secondary, "99999"],
            "county_fips": ["13053"] * 3,
        }
    )
    monkeypatch.setattr(ref, "blocks", lambda: (rows, np.empty(3)))
    monkeypatch.setattr(
        ref, "district_outlines", lambda: _outlines(unified, geoid, "09", "12")
    )
    assert ref.district_block_mask("999", "high").tolist() == [True, True, False]
    assert ref.district_block_mask("999", "middle").tolist() == [True, False, False]


def test_dodea_service_blocks_count_at_served_grades_and_county(monkeypatch):
    """Fort Stewart: Liberty serves grades 07-12 in the DoDEA district's part
    of Liberty County, not grade 6 and not the installation's other counties."""
    rows = pl.DataFrame(
        {
            "district_census_id": ["03300", "00003", "00003"],
            "secondary_district_census_id": [None, None, None],
            "county_fips": ["13179", "13179", "13183"],
        }
    )
    monkeypatch.setattr(ref, "blocks", lambda: (rows, np.empty(3)))
    monkeypatch.setattr(
        ref, "district_outlines", lambda: _outlines("03300", "1300003", "07", "12")
    )
    assert "1300003" in layers.DODEA_SERVICE
    assert ref.district_block_mask("999", "middle", "06").tolist() == [
        True,
        False,
        False,
    ]
    assert ref.district_block_mask("999", "middle", "07").tolist() == [
        True,
        True,
        False,
    ]
    assert ref.district_block_mask("999", "high").tolist() == [True, True, False]
    assert ref.district_block_mask("999", "elementary").tolist() == [
        True,
        False,
        False,
    ]


def test_container_and_grade_runs_follow_the_extension_grades(monkeypatch):
    monkeypatch.setattr(
        ref, "district_outlines", lambda: _outlines("03300", "1300003", "07", "12")
    )
    assert ref.container("999", "middle", "06").equals(UNIFIED)
    assert ref.container("999", "middle", "07").area == pytest.approx(2.0)
    assert ref.container("999", "middle").area == pytest.approx(2.0)
    assert ref.container("999", "elementary").equals(UNIFIED)
    assert ref.grade_runs("999", "middle", "06", "08") == [("06", "06"), ("07", "08")]
    assert ref.grade_runs("999", "high", "09", "12") == [("09", "12")]
    assert ref.grade_runs("999", "elementary", "k", "05") == [("k", "05")]


def test_arcgis_page_rejects_explicit_truncation():
    body = json.dumps({"features": [], "exceededTransferLimit": True}).encode()
    with pytest.raises(FetchError, match="truncated"):
        arcgis_rest._check_features(body)


def test_arcgis_page_must_return_every_requested_id_once():
    feats = [{"id": 1, "geometry": None}, {"id": 2, "geometry": None}]
    body = json.dumps({"features": feats}).encode()
    arcgis_rest._check_features(body, [1, 2])
    with pytest.raises(FetchError, match="3 requested"):
        arcgis_rest._check_features(body, [1, 2, 3])
    with pytest.raises(FetchError, match="other than"):
        arcgis_rest._check_features(body, [1, 5])
