"""Known-answer tests for the traced-map and copy-area fixes (review SZ-02, SZ-06,
SZ-12, SZ-13): GeoPDF frame boxes, thin crossing lines and label fills on a
greyscale map, a red outline over other fills, one-zone street lists, and zone
parts taken from a district's second copy."""

from __future__ import annotations

import datetime as dt
import types

import numpy as np
import pytest
import shapely
from PIL import Image

from src.etl.education.school_zones._digitize import raster
from src.etl.education.school_zones.school_attendance_zones import _copies
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    feeder_union,
    geopdf,
    raster_image,
    street_formats,
    street_list,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)


class _Stream:
    def __init__(self, data: bytes):
        self._data = data

    def get_data(self) -> bytes:
        return self._data


def _page(content: bytes):
    return types.SimpleNamespace(
        page_obj=types.SimpleNamespace(attrs={"Contents": _Stream(content)})
    )


# --- GeoPDF viewport box (SZ-12) ----------------------------------------------


def test_frame_bbox_restores_a_truncated_box_from_the_clip_rectangle():
    page = _page(
        b"q\r\n0 0 m 0 792 l 611.99705 792 l 611.99705 0 l 0 0 l h\r\nW* n\r\n"
        b"0 0 0 RG\r\n"
    )
    # As written (top-left, bottom-right) and truncated to whole points.
    assert geopdf.frame_bbox(page, [0.0, 792.0, 611.0, 0.0]) == [
        0.0,
        792.0,
        611.99705,
        0.0,
    ]
    inset = _page(
        b"590.39715 23.56384 m 21.5999 23.56384 l 21.5999 726.00376 l "
        b"590.39715 726.00376 l 590.39715 23.56384 l h W* n"
    )
    assert geopdf.frame_bbox(inset, [21.0, 726.0, 590.0, 23.0]) == [
        21.5999,
        726.00376,
        590.39715,
        23.56384,
    ]
    # The 're' form of a clip rectangle.
    rect = _page(b"10.4 20.7 100.2 50.1 re W n")
    assert geopdf.frame_bbox(rect, [10, 70, 110, 20]) == pytest.approx(
        [10.4, 70.8, 110.6, 20.7]
    )


def test_frame_bbox_keeps_boxes_it_cannot_confirm():
    page = _page(b"0 0 m 0 792 l 611.99705 792 l 611.99705 0 l h W* n")
    # A box written with decimals is taken as is (Gordon, Douglas, Emanuel).
    assert geopdf.frame_bbox(page, [0.0, 792.0, 611.5, 0.0]) == [0.0, 792.0, 611.5, 0.0]
    # No clip rectangle within a point above the box: unchanged.
    assert geopdf.frame_bbox(page, [0, 792, 600, 0]) == [0, 792, 600, 0]
    # Two candidate rectangles: ambiguous, unchanged.
    two = _page(
        b"0 0 m 0 792 l 611.2 792 l 611.2 0 l h W n "
        b"0 0 m 0 792 l 611.8 792 l 611.8 0 l h W n"
    )
    assert geopdf.frame_bbox(two, [0, 792, 611, 0]) == [0, 792, 611, 0]


def test_fit_with_the_restored_box_moves_the_far_edge_by_the_truncation():
    from pyproj import CRS

    vp = {
        "bbox": [0.0, 792.0, 611.0, 0.0],
        "lpts": [0, 1, 0, 0, 1, 0, 1, 1],
        "gpts": [33.4, -84.2, 33.9, -84.2, 33.9, -83.8, 33.4, -83.8],
        "crs": CRS.from_epsg(4269),
    }
    a_written, _ = geopdf.fit(vp)
    a_frame, _ = geopdf.fit({**vp, "bbox": [0.0, 792.0, 611.99705, 0.0]})
    x = np.array([[611.0, 400.0]])
    lon_w = (np.column_stack([x, [1.0]]) @ a_written.T)[0, 0]
    lon_f = (np.column_stack([x, [1.0]]) @ a_frame.T)[0, 0]
    # A page point at the written edge is the frame's east edge under the
    # truncated box, but about one point short of it under the true frame.
    assert lon_w == pytest.approx(-83.8)
    assert lon_f < lon_w


# --- greyscale traces (SZ-13) ---------------------------------------------------


def test_recolour_crossing_lines_moves_thin_lines_to_the_fill_they_cross():
    labels = np.full((40, 40), -1, dtype=np.int16)
    labels[:, :20] = 0
    labels[:, 20:] = 1
    labels[10, 25:38] = 0  # a 1-pixel road of zone 0's grey across zone 1
    labels[30, 2:15] = 1  # a 1-pixel rim of zone 1's grey inside zone 0
    out = raster.recolour_crossing_lines(labels, 1, 7)
    assert (out[10, 25:38] == 1).all()
    assert (out[30, 2:15] == 0).all()
    # The line between the two fills does not move.
    assert (out[:, 18] == 0).all() and (out[:, 21] == 1).all()
    # A thin piece where no zone has solid fill keeps its class.
    sparse = np.full((20, 20), -1, dtype=np.int16)
    sparse[5, 2:18] = 0
    sparse[15, 2:18] = 1
    assert (raster.recolour_crossing_lines(sparse, 1, 7) == sparse).all()


def _png(tmp_path, rgb: np.ndarray):
    path = tmp_path / "map.png"
    Image.fromarray(rgb.astype(np.uint8)).save(path)
    return path


def test_trace_pixels_recolours_lines_and_fills_label_boxes(tmp_path):
    rgb = np.full((60, 60, 3), 213, dtype=np.uint8)  # light zone
    rgb[:, :30] = 140  # dark zone on the left
    rgb[40, 35:58] = 140  # a dark road across the light zone
    rgb[10:16, 5:28] = 255  # a white label on the dark zone
    params = {
        "palette": {"Dark": [140, 140, 140], "Light": [213, 213, 213]},
        "tolerance": 20,
        "min_pixels": 5,
    }
    path = _png(tmp_path, rgb)
    plain = raster_image.trace_pixels(path, params)
    assert plain["Dark"].intersects(shapely.box(36, 40, 56, 41))
    assert not plain["Dark"].contains(shapely.box(6, 11, 26, 15))
    fixed = raster_image.trace_pixels(
        path, {**params, "line_px": 1, "fill_boxes": {"Dark": [[5, 10, 28, 16]]}}
    )
    assert fixed["Light"].contains(shapely.box(36, 40, 56, 41))
    assert fixed["Dark"].contains(shapely.box(6, 11, 26, 15))
    # Recolouring and filling never drop a classified pixel: same outer edge.
    assert shapely.union_all(list(fixed.values())).equals(
        shapely.union_all(list(plain.values())).union(shapely.box(5, 10, 28, 16))
    )
    with pytest.raises(RegistryError):
        raster_image.trace_pixels(
            path, {**params, "fill_boxes": {"Nope": [[0, 0, 1, 1]]}}
        )


def test_outline_fill_takes_the_inside_of_a_closed_line(tmp_path):
    rgb = np.full((50, 50, 3), 0, dtype=np.uint8)
    rgb[:, :] = (219, 202, 209)  # the old zone's fill everywhere
    rgb[10:40, 10] = rgb[10:40, 39] = (255, 0, 0)
    rgb[10, 10:40] = rgb[39, 10:40] = (255, 0, 0)  # a red square outline
    inside = raster_image._outline_interior(
        rgb, {"colour": [255, 0, 0], "tolerance": 60}
    )
    assert inside[25, 25] and inside[10, 20] and not inside[5, 5]
    rgb[25, 39] = (219, 202, 209)  # a gap of 1 pixel: closed by close=1
    assert raster_image._outline_interior(
        rgb, {"colour": [255, 0, 0], "tolerance": 60, "close": 1}
    )[25, 25]
    rgb[20:30, 39] = (219, 202, 209)  # a wide gap: the line does not close
    with pytest.raises(RegistryError):
        raster_image._outline_interior(
            rgb, {"colour": [255, 0, 0], "tolerance": 60, "close": 1}
        )
    params = {
        "palette": {"New": [188, 214, 213], "Old": [219, 202, 209]},
        "tolerance": 14,
        "min_pixels": 5,
        "outline_fill": {"New": {"colour": [255, 0, 0], "tolerance": 60, "close": 0}},
    }
    rgb[20:30, 39] = (255, 0, 0)
    path = _png(tmp_path, rgb)
    zones = raster_image.trace_pixels(path, params)
    assert zones["New"].contains(shapely.box(12, 12, 38, 38))
    assert not zones["Old"].intersects(shapely.box(12, 12, 38, 38))


# --- one-zone street lists (SZ-02) ----------------------------------------------


def test_qualified_rows_reads_ranges_sides_and_house_numbers():
    s = {"high": "Northgate"}
    (r,) = street_formats.qualified_rows("Abby Ct", "", s)
    assert (r.low, r.high, r.parity) == (None, None, None)
    (r,) = street_formats.qualified_rows(
        "Lower Fayetteville Rd", "From Highway 154 to Fischer Road (3967-5439)", s
    )
    assert (r.low, r.high) == (3967, 5439)
    a, b = street_formats.qualified_rows(
        "Forrest Dr", "237-251 (ODD NUMBERS ONLY) & 242-244 (EVEN NUMBERS ONLY)", s
    )
    assert (a.low, a.high, a.parity) == (237, 251, "odd")
    assert (b.low, b.high, b.parity) == (242, 244, "even")
    (r,) = street_formats.qualified_rows(
        "Hwy 34 E", "From Interstate 85 to Shenandoah Blvd (EVEN NUMBERS)", s
    )
    assert (r.low, r.high, r.parity) == (None, None, "even")  # 85 is a road
    rows = street_formats.qualified_rows(
        "Forest Cir", "East Side of Shenandoah Blvd (8, 17, 22)", s
    )
    assert [(x.low, x.high) for x in rows] == [(8, 8), (17, 17), (22, 22)]
    (r,) = street_formats.qualified_rows("Fischer Rd", "EXCLUDING (2-18--EVEN ONLY)", s)
    assert (r.low, r.parity) == (None, None)
    assert r.schools == s and r.schools is not s


def test_unlisted_rows_give_every_other_street_the_other_code():
    from src.etl.education.school_zones._digitize.streets import Row

    rows = [Row(street="Oak Hil Blvd", schools={"high": "NG"})]
    edges = [
        {"FULLNAME": "Oak Hill Blvd"},
        {"FULLNAME": "Summer Grove Pkwy"},
        {"FULLNAME": "Summer Grove Pkwy"},
        {"FULLNAME": None},
    ]
    params = {
        "unlisted_code": "Other",
        "drop_directionals": True,
        "street_aliases": {"Oak Hil Blvd": "Oak Hill Blvd"},
    }
    out = street_list._unlisted_rows(rows, edges, params, ["high"])
    assert [(r.street, r.schools) for r in out] == [
        ("Summer Grove Pkwy", {"high": "Other"})
    ]


# --- areas from a second copy (SZ-02, SZ-06) -------------------------------------


def _raw(name, geom, level="high", **kw):
    return RawZone(
        source_id="src",
        zone_level=level,
        source_school_name=name,
        geometry=geom,
        method=kw.get("method", "official_gis"),
        accuracy_class="authoritative_vector",
        boundary_vintage="old",
        currency_status="current_presumed",
        source_url="u",
        source_publisher="county",
        retrieved_on=dt.date(2026, 1, 1),
        positional_rmse_m=kw.get("rmse"),
        notes={},
    )


def _district(code="999", copies=(), zones=()):
    return District(
        district_code=code,
        name="Test",
        tier="A",
        terms={},
        zones=tuple(zones),
        expected_schools={},
        copies=tuple(copies),
    )


@pytest.fixture
def copies(monkeypatch, tmp_path):
    zones = {}
    monkeypatch.setattr(_copies, "_ZONES", zones)
    return zones


def test_copy_area_cuts_to_bbox_and_near(copies, tmp_path):
    d = _district(copies=[ZoneSource("list", "street_list", ("high",), {})])
    big = shapely.box(-84.8, 33.3, -84.6, 33.5)
    copies[("999", "list", str(tmp_path))] = {("high", "NG"): _raw("NG", big)}
    copies[("999", "map", str(tmp_path))] = {
        ("high", "NG"): _raw("NG", shapely.box(-84.8, 33.3, -84.7, 33.5), rmse=97.0)
    }
    spec = {
        "copy": "list",
        "level": "high",
        "zone": "NG",
        "bbox": [-84.8, 33.3, -84.6, 33.4],
    }
    assert _copies.copy_area(d, spec, tmp_path).equals(
        shapely.box(-84.8, 33.3, -84.6, 33.4)
    )
    near = {
        **spec,
        "near": {"copy": "map", "level": "high", "zone": "NG", "buffer_m": 300},
    }
    area = _copies.copy_area(d, near, tmp_path)
    xmin, _, xmax, _ = area.bounds
    assert xmin == pytest.approx(-84.8) and -84.7 < xmax < -84.69  # ~300 m east
    with pytest.raises(RegistryError):
        _copies.copy_area(d, {**spec, "zone": "Nope"}, tmp_path)
    with pytest.raises(RegistryError):
        _copies.copy_area(d, {k: v for k, v in spec.items() if k != "bbox"}, tmp_path)


def test_reassign_moves_the_area_and_relabels_both_rows(copies, tmp_path):
    d = _district()
    copies[("999", "map", str(tmp_path))] = {
        ("high", "NG"): _raw("NG", shapely.box(0, 0, 10, 6), rmse=97.0)
    }
    ng = _raw("Northgate", shapely.box(0, 5, 10, 10))
    ec = _raw("East Coweta", shapely.box(0, 0, 10, 5))
    other = _raw("Newnan", shapely.box(10, 0, 20, 10))
    source = ZoneSource(
        "county_gis",
        "arcgis_rest",
        ("high",),
        {
            "reassign": [
                {
                    "from": "East Coweta",
                    "to": "Northgate",
                    "copy": "map",
                    "level": "high",
                    "zone": "NG",
                    "bbox": [0, 3, 20, 20],
                    "method": "raster_digitized",
                    "boundary_vintage": "new",
                }
            ]
        },
    )
    out = _copies.reassign(d, source, [ng, ec, other], tmp_path)
    assert out[0].geometry.equals(shapely.box(0, 3, 10, 10))
    assert out[1].geometry.equals(shapely.box(0, 0, 10, 3))
    assert out[2].geometry.equals(shapely.box(10, 0, 20, 10))  # untouched
    for z in (ng, ec):
        assert z.method == "raster_digitized" and z.boundary_vintage == "new"
        assert z.positional_rmse_m == 97.0
        assert z.notes["reassigned_from_copy"] == "map"
    assert other.method == "official_gis" and other.boundary_vintage == "old"
    # Without a reassign the zones pass through.
    plain = ZoneSource("county_gis", "arcgis_rest", ("high",), {})
    assert _copies.reassign(d, plain, [other], tmp_path) == [other]
    bad = ZoneSource(
        "x",
        "arcgis_rest",
        ("high",),
        {"reassign": [{**source.params["reassign"][0], "to": "Nobody"}]},
    )
    with pytest.raises(RegistryError):
        _copies.reassign(d, bad, [ng, ec], tmp_path)


def test_feeder_union_cuts_a_part_within_and_outside_an_area(
    copies, tmp_path, monkeypatch
):
    base = ZoneSource("geopdf", "fake", ("elementary",), {})
    copies[("999", "list", str(tmp_path))] = {
        ("middle", "AMS"): _raw("AMS", shapely.box(0, 0, 4, 10), level="middle")
    }
    zones = [
        _raw("Red Bud", shapely.box(0, 0, 10, 10), level="elementary"),
        _raw("Tolbert", shapely.box(-10, 0, 0, 10), level="elementary"),
    ]
    fake = types.SimpleNamespace(extract=lambda *a: [z for z in zones])
    from src.etl.education.school_zones.school_attendance_zones import adapters

    monkeypatch.setattr(adapters, "get_adapter", lambda name: fake)
    source = ZoneSource(
        "feeders",
        "feeder_union",
        ("middle",),
        {
            "from_source": "geopdf",
            "boundary_vintage": "v",
            "currency_status": "current_presumed",
            "areas": {
                "newtown": {
                    "copy": "list",
                    "level": "middle",
                    "zone": "AMS",
                    "bbox": [-1, -1, 11, 11],
                }
            },
            "unions": [
                {
                    "name": "Ashworth MS",
                    "level": "middle",
                    "parts": ["Tolbert", {"part": "Red Bud", "within": "newtown"}],
                },
                {
                    "name": "Red Bud MS",
                    "level": "middle",
                    "parts": [{"part": "Red Bud", "outside": "newtown"}],
                },
            ],
        },
    )
    d = _district(zones=[base])
    out = {
        z.source_school_name: z.geometry
        for z in feeder_union.extract(d, source, tmp_path, None)
    }
    assert out["Ashworth MS"].equals(shapely.box(-10, 0, 4, 10))
    assert out["Red Bud MS"].equals(shapely.box(4, 0, 10, 10))
