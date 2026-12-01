"""Tests for the shared geometry utilities (src/utils/geo/).

Synthetic geometry only — no gold. They pin the properties the school-zone
validator and the API rely on: longitude-first axis order through every
writer, byte-deterministic GeoParquet, and a lossless shapefile field mapping.
"""

from __future__ import annotations

import datetime as dt
import io
import json

import numpy as np
import polars as pl
import pytest
import shapely

from src.utils.geo import checks, crs, export, geoparquet

# Two adjacent squares near Atlanta (lon, lat) — longitude is negative and
# latitude positive, so any axis swap is detectable.
WEST = shapely.box(-84.40, 33.70, -84.35, 33.75)
EAST = shapely.box(-84.35, 33.70, -84.30, 33.75)


def _frame() -> tuple[pl.DataFrame, np.ndarray]:
    df = pl.DataFrame(
        {
            "year": pl.Series([2027, 2027], dtype=pl.Int32),
            "district_code": ["761", "761"],
            "school_code": ["0102", "0101"],
            "zone_level": ["elementary", "elementary"],
            "grade_low": ["k", "k"],
            "grade_high": ["05", "05"],
            "source_school_name": ["East ES", "West ES"],
            "positional_rmse_m": [None, 4.5],
            "retrieved_on": [dt.date(2026, 9, 28), dt.date(2026, 9, 28)],
            "source_url": ["https://example.org/" + "x" * 300, "https://example.org/a"],
        }
    )
    return df, np.array([EAST, WEST], dtype=object)


def test_geoparquet_round_trip_and_sorting(tmp_path):
    df, geoms = _frame()
    path = tmp_path / "zones.parquet"
    geoparquet.write_geoparquet(
        df, geoms, path, sort_by=["district_code", "school_code"]
    )
    attrs, back = geoparquet.read_geoparquet(path)
    assert attrs["school_code"].to_list() == ["0101", "0102"]
    assert back[0].equals(WEST) and back[1].equals(EAST)
    meta = geoparquet.read_geo_metadata(str(path))
    col = meta["columns"]["geometry"]
    assert col["encoding"] == "WKB"
    assert col["crs"]["id"] == {"authority": "OGC", "code": "CRS84"}
    assert col["bbox"] == pytest.approx([-84.40, 33.70, -84.30, 33.75])


def test_geoparquet_is_byte_deterministic(tmp_path):
    df, geoms = _frame()
    a, b = tmp_path / "a.parquet", tmp_path / "b.parquet"
    geoparquet.write_geoparquet(df, geoms, a, sort_by=["school_code"])
    # Same rows in a different input order must give identical bytes.
    geoparquet.write_geoparquet(df.reverse(), geoms[::-1], b, sort_by=["school_code"])
    assert a.read_bytes() == b.read_bytes()


def test_geoparquet_rejects_foreign_crs():
    geo = geoparquet.geo_metadata(np.array([WEST], dtype=object))
    geo["columns"]["geometry"]["crs"] = {"id": {"authority": "EPSG", "code": 3857}}
    with pytest.raises(geoparquet.GeoParquetError):
        geoparquet.check_geo_metadata(geo)


def test_shapefile_round_trip_keeps_lon_lat_and_attributes():
    df, geoms = _frame()
    data = export.shapefile_zip_bytes(
        df, geoms, layer_prefix="zones", layer_by="zone_level"
    )
    layers = export.read_shapefile_zip(data)
    assert list(layers) == ["zones_elementary"]
    attrs, back = layers["zones_elementary"]
    assert set(attrs.columns) >= {
        "district_code",
        "school_code",
        "grade_low",
        "source_url",
    }
    # Axis order: every x is a Georgia longitude, every y a Georgia latitude.
    for g in back:
        xmin, ymin, xmax, ymax = g.bounds
        assert -86 < xmin < xmax < -80 and 30 < ymin < ymax < 35.1
    by_school = dict(zip(attrs["school_code"].to_list(), back, strict=True))
    assert by_school["0101"].symmetric_difference(WEST).area < 1e-12
    # dBASE text is capped at 254 bytes: a longer value is cut and marked
    # (export.dbf_text); the mapping is otherwise lossless.
    long_url = df.filter(pl.col("school_code") == "0102")["source_url"][0]
    got = attrs.filter(pl.col("school_code") == "0102")["source_url"][0]
    assert got == export.dbf_text(long_url)
    assert got.endswith("...") and len(got.encode()) == export.DBF_MAX_TEXT


def test_shapefile_field_names_fit_dbase():
    assert all(
        len(v) <= export.DBF_MAX_FIELD_NAME for v in export.SHAPEFILE_FIELD_MAP.values()
    )
    assert len(set(export.SHAPEFILE_FIELD_MAP.values())) == len(
        export.SHAPEFILE_FIELD_MAP
    )
    with pytest.raises(export.ExportError):
        export.shapefile_field_name("a_column_name_nobody_mapped")


def test_geojson_is_lon_lat_and_counterclockwise():
    df, geoms = _frame()
    fc = json.loads(export.geojson_bytes(df, geoms))
    ring = fc["features"][0]["geometry"]["coordinates"][0]
    assert all(-86 < x < -80 and 30 < y < 35.1 for x, y in ring)
    assert shapely.LinearRing(ring).is_ccw
    assert fc["features"][0]["properties"]["retrieved_on"] == "2026-09-28"


def test_geoparquet_export_bytes_round_trip():
    df, geoms = _frame()
    body, media, ext = export.export_bytes("geoparquet", df, geoms, layer_prefix="z")
    assert ext == "parquet" and "parquet" in media
    attrs, back = geoparquet.read_geoparquet(io.BytesIO(body))
    assert attrs.height == 2 and back[0].equals(EAST)


def test_equal_area_and_checks():
    area = crs.area_sq_mi(np.array([WEST], dtype=object))[0]
    # 0.05 x 0.05 degrees at 33.7N is about 4.6 km x 5.6 km, roughly 10 sq mi.
    assert 9.0 < area < 11.0
    inside = shapely.Point(-84.37, 33.72)
    edge = shapely.Point(-84.35, 33.72)
    assert checks.covers(np.array([WEST, WEST]), np.array([inside, edge])).all()
    dist = checks.point_distance_outside_m(
        np.array([shapely.Point(-84.34, 33.72)]), np.array([WEST])
    )[0]
    assert 800 < dist < 1000  # 0.01 degree of longitude at 33.7N is about 926 m
    out = checks.outside_area_m2(np.array([WEST.union(EAST)]), np.array([WEST]))[0]
    assert out == pytest.approx(crs.area_m2(np.array([EAST]))[0], rel=1e-6)
    assert checks.invalid_reasons(
        np.array([WEST, shapely.Point(0, 0), shapely.Polygon()], dtype=object)
    ) == [(1, "geometry type Point"), (2, "empty geometry")]


def test_geoparquet_read_inside_year_partition(tmp_path):
    """A file under ``year=YYYY/`` keeps its own ``year`` column (no hive
    partition is inferred from the directory name)."""
    df, geoms = _frame()
    path = tmp_path / "year=2027" / "zones.parquet"
    geoparquet.write_geoparquet(df, geoms, path)
    attrs, _ = geoparquet.read_geoparquet(path)
    assert attrs["year"].dtype == pl.Int32
    assert attrs["year"].to_list() == [2027, 2027]
