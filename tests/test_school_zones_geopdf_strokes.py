"""Unit tests for the geopdf adapter's strokes mode and raster_image's gaps.

No gold, no network: the district outline, the block snap and the fetch log
are replaced by synthetic stand-ins; the GeoPDF is a tiny hand-written file.
"""

from __future__ import annotations

import datetime as dt
import io

import numpy as np
import pytest
import shapely
from pyproj import Transformer

from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    geopdf,
    raster_image,
)
from src.utils.geo.crs import from_equal_area, to_equal_area

FETCHED = dt.date(2026, 9, 28)
BROWN = [0.451, 0.298, 0.0]


def _district(zone: ZoneSource) -> District:
    return District(
        district_code="999",
        name="Test County",
        tier="C",
        terms={"redistribution": "unstated"},
        zones=(zone,),
        expected_schools={},
    )


# --- stroke_zones: pure line work ---------------------------------------------


@pytest.fixture
def square():
    """A 2 km square district (EPSG:5070 metres, SW corner at the origin of
    ``xy``) and a helper that turns local metre coordinates into lon/lat."""
    x0, y0 = shapely.get_coordinates(to_equal_area(shapely.Point(-84.7, 33.7)))[0]

    def ll(geom):
        return from_equal_area(shapely.transform(geom, lambda c: c + [x0, y0]))

    return ll(shapely.box(0, 0, 2000, 2000)), ll


def _lines(ll):
    return [
        # A divider stopping 40 m short of the district line at both ends.
        ll(shapely.LineString([(1000, 40), (1000, 1960)])),
        # A line broken for 50 m under a label, stopping 40 m short at the east.
        ll(shapely.LineString([(1000, 1000), (1450, 1000)])),
        ll(shapely.LineString([(1500, 1000), (1960, 1000)])),
        # The map's own county line, drawn 20 m inside TIGER's (a sliver).
        ll(shapely.LineString([(20, 20), (20, 1980)])),
    ]


def _labels(ll, names=("A", "B", "C")):
    at = {"A": (500, 1000), "B": (1500, 1500), "C": (1500, 500)}
    return [(n, ll(shapely.Point(*at[n]))) for n in names]


def test_stroke_zones_bridge_gaps_and_tile_the_district(square):
    container, ll = square
    zones, stats = geopdf.stroke_zones(_lines(ll), _labels(ll), container)
    assert sorted(zones) == ["A", "B", "C"]
    areas = {n: to_equal_area(g).area for n, g in zones.items()}
    assert areas["A"] == pytest.approx(2.0e6, rel=1e-3)  # sliver included
    assert areas["B"] == pytest.approx(1.0e6, rel=1e-3)
    assert areas["C"] == pytest.approx(1.0e6, rel=1e-3)
    geoms = np.array(list(zones.values()), dtype=object)
    assert shapely.coverage_is_valid(geoms)
    union = shapely.union_all(geoms)
    assert to_equal_area(union.symmetric_difference(container)).area < 1.0
    assert stats["loose_ends"] == 0
    assert stats["bridges"] >= 5
    assert stats["bridge_max_m"] == pytest.approx(50.0, abs=0.1)
    assert stats["sliver_faces"] >= 1
    assert stats["sliver_km2"] == pytest.approx(0.04, rel=0.05)  # 20 m x 2 km


def test_stroke_zones_join_a_near_miss(square):
    """A line ending a millimetre short of another is joined, not left loose."""
    container, ll = square
    lines = [
        ll(shapely.LineString([(1000, 0), (1000, 2000)])),
        ll(shapely.LineString([(0, 1000), (999.999, 1000)])),
    ]
    labels = [
        ("NW", ll(shapely.Point(500, 1500))),
        ("SW", ll(shapely.Point(500, 500))),
        ("E", ll(shapely.Point(1500, 1000))),
    ]
    zones, stats = geopdf.stroke_zones(lines, labels, container)
    assert sorted(zones) == ["E", "NW", "SW"]
    assert stats["loose_ends"] == 0


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"max_gap_m": 30.0}, "leaks"),  # the 40-50 m gaps stay open
        ({"labels": ("A", "B")}, "no label"),  # zone C unnamed
        ({"outside": True}, "in no face"),
    ],
)
def test_stroke_zones_fail_loudly(square, change, message):
    container, ll = square
    labels = _labels(ll, change.get("labels", ("A", "B", "C")))
    if change.get("outside"):
        labels.append(("D", ll(shapely.Point(-300, 500))))
    with pytest.raises(ValueError, match=message):
        geopdf.stroke_zones(
            _lines(ll),
            labels,
            container,
            max_gap_m=change.get("max_gap_m", 150.0),
        )


# --- geopdf.extract on a tiny synthetic GeoPDF ---------------------------------

# Page units are points; the viewport maps the 200 pt page onto a 2 km square
# of UTM zone 16N (EPSG:26916), 10 m per point.
UTM_X0, UTM_Y0, SIDE_M = 730_000.0, 3_730_000.0, 2_000.0


def _corners_latlon() -> list[float]:
    """GPTS for the LPTS below: SW, NW, NE, SE as (lat, lon)."""
    to_geo = Transformer.from_crs("EPSG:26916", "EPSG:4269", always_xy=True)
    out: list[float] = []
    for dx, dy in ((0, 0), (0, SIDE_M), (SIDE_M, SIDE_M), (SIDE_M, 0)):
        lon, lat = to_geo.transform(UTM_X0 + dx, UTM_Y0 + dy)
        out += [lat, lon]
    return out


def _container():
    to_geo = Transformer.from_crs("EPSG:26916", "EPSG:4269", always_xy=True)
    square = shapely.segmentize(
        shapely.box(UTM_X0, UTM_Y0, UTM_X0 + SIDE_M, UTM_Y0 + SIDE_M), 50.0
    )
    return shapely.transform(
        square, lambda c: np.column_stack(to_geo.transform(c[:, 0], c[:, 1]))
    )


def _corners_projected() -> list[float]:
    """The same corners as a broken ArcMap export writes them: (northing,
    easting) in the projected CRS."""
    out: list[float] = []
    for dx, dy in ((0, 0), (0, SIDE_M), (SIDE_M, SIDE_M), (SIDE_M, 0)):
        out += [UTM_Y0 + dy, UTM_X0 + dx]
    return out


def _write_geopdf(path, content: bytes, *, broken: bool = False) -> None:
    corners = _corners_projected() if broken else _corners_latlon()
    gpts = " ".join(f"{v:.9f}" for v in corners).encode()
    gcs = (
        b"<< /Type /GEOGCS /WKT ({B286C06B-0879-11D2-AACA-00C04FA33C20}) >>"
        if broken
        else b"<< /Type /PROJCS /EPSG 26916 >>"
    )
    measure = (
        b"<< /Type /Measure /Subtype /GEO /Bounds [0 0 0 1 1 1 1 0] "
        b"/LPTS [0 1 0 0 1 0 1 1] /GPTS [" + gpts + b"] /GCS " + gcs + b" >>"
    )
    objs = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R "
        b"/VP [<< /Type /Viewport /Name (County) /BBox [0 200 200 0] /Measure "
        + measure
        + b" >>] >>",
        b"<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objs, start=1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % i + obj + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(
        b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n"
        % (len(objs) + 1, xref)
    )
    path.write_bytes(out.getvalue())


# Brown boundary strokes (PDF y up): a divider ending 30 m short of the south
# edge, and an east-west line with a 50 m gap; a legend swatch at the top right.
STROKES = (
    b"q 0.451 0.298 0 RG 5.04 w\n"
    b"100 3 m 100 200 l S\n"
    b"100 100 m 145 100 l S\n150 100 m 200 100 l S\n"
    b"160 190 m 190 190 l S\nQ\n"
)
# A filled triangle (a path, as ArcMap writes fills; a `re` rectangle would be
# a pdfplumber rect, which fills mode does not read).
FILL = b"q 0.62 0.84 0.76 rg 20 20 m 80 20 l 20 80 l h f Q\n"


@pytest.fixture
def geopdf_env(tmp_path, monkeypatch):
    bronze = tmp_path / "999"
    bronze.mkdir()
    monkeypatch.setattr(geopdf.ref, "container", lambda code, level: _container())
    monkeypatch.setattr(geopdf, "retrieved_on", lambda rel: FETCHED)
    return bronze


def _zone(**params) -> ZoneSource:
    base = {
        "url": "https://example.org/map.pdf",
        "viewport": "County",
        "currency_status": "current_presumed",
        "boundary_vintage": "test map",
    }
    return ZoneSource(
        id="geopdf_test", adapter="geopdf", levels=("middle",), params=base | params
    )


def test_geopdf_strokes_extract(geopdf_env):
    _write_geopdf(geopdf_env / "geopdf_test.pdf", STROKES + FILL)
    source = _zone(
        strokes={"rgb": BROWN, "tolerance": 0.01, "width": 5.04},
        exclude_page_boxes=[[155, 5, 195, 15]],  # the legend swatch
        labels=[
            {"name": "West Middle", "page_at": [50, 100]},  # (x, top)
            {"name": "North Middle", "page_at": [150, 50]},
            {"name": "South Middle", "page_at": [150, 150]},
        ],
    )
    raws = geopdf.extract(_district(source), source, geopdf_env, None)
    assert sorted(r.source_school_name for r in raws) == [
        "North Middle",
        "South Middle",
        "West Middle",
    ]
    by_name = {r.source_school_name: r for r in raws}
    areas = {n: to_equal_area(r.geometry).area for n, r in by_name.items()}
    assert areas["West Middle"] == pytest.approx(2.0e6, rel=0.01)
    assert areas["North Middle"] == pytest.approx(1.0e6, rel=0.01)
    assert areas["South Middle"] == pytest.approx(1.0e6, rel=0.01)
    r = by_name["West Middle"]
    assert r.zone_level == "middle" and r.method == "geopdf_vector"
    assert r.retrieved_on == FETCHED
    assert r.notes["georeference_fit_rmse_m"] < 0.5
    assert r.notes["loose_ends"] == 0
    assert r.notes["stroke_lines"] == 3  # the legend swatch is excluded


def test_geopdf_strokes_labels_by_lonlat(geopdf_env):
    _write_geopdf(geopdf_env / "geopdf_test.pdf", STROKES)
    to_geo = Transformer.from_crs("EPSG:26916", "EPSG:4269", always_xy=True)

    def at(x_m, y_m):
        return list(to_geo.transform(UTM_X0 + x_m, UTM_Y0 + y_m))

    source = _zone(
        strokes={"rgb": BROWN},
        exclude_page_boxes=[[155, 5, 195, 15]],
        labels=[
            {"name": "W", "at": at(500, 1000)},
            {"name": "NE", "at": at(1500, 1500), "levels": ["middle"]},
            {"name": "SE", "at": at(1500, 500)},
        ],
    )
    raws = geopdf.extract(_district(source), source, geopdf_env, None)
    assert sorted(r.source_school_name for r in raws) == ["NE", "SE", "W"]


def test_geopdf_strokes_leak_is_an_error(geopdf_env):
    _write_geopdf(geopdf_env / "geopdf_test.pdf", STROKES)
    source = _zone(
        strokes={"rgb": BROWN},
        max_gap_m=20,  # the 50 m gap stays open: North and South share a face
        exclude_page_boxes=[[155, 5, 195, 15]],
        labels=[
            {"name": "W", "page_at": [50, 100]},
            {"name": "N", "page_at": [150, 50]},
            {"name": "S", "page_at": [150, 150]},
        ],
    )
    with pytest.raises(RegistryError, match="leaks"):
        geopdf.extract(_district(source), source, geopdf_env, None)


def test_geopdf_fills_unchanged_and_exclusive(geopdf_env):
    """A fills entry reads the same file as before strokes mode existed."""
    _write_geopdf(geopdf_env / "geopdf_test.pdf", STROKES + FILL)
    source = _zone(fills=[{"rgb": [0.62, 0.84, 0.76], "name": "GREEN"}])
    (raw,) = geopdf.extract(_district(source), source, geopdf_env, None)
    assert raw.source_school_name == "GREEN"
    assert to_equal_area(raw.geometry).area == pytest.approx(
        600.0 * 600.0 / 2, rel=0.01
    )
    assert set(raw.notes) == {"georeference_fit_rmse_m"}
    both = _zone(
        fills=[{"rgb": [0.62, 0.84, 0.76], "name": "GREEN"}],
        strokes={"rgb": BROWN},
        labels=[{"name": "W", "page_at": [50, 100]}],
    )
    with pytest.raises(RegistryError, match="not both"):
        geopdf.extract(_district(both), both, geopdf_env, None)


BLUE_FILL = b"q 0.2 0.4 0.9 rg 120 120 m 180 120 l 180 180 l h f Q\n"


def test_geopdf_one_map_per_school_with_a_broken_georeference(geopdf_env):
    """``pdfs`` reads one GeoPDF per school; ``crs`` and ``gpts: projected``
    place an ArcMap export whose /GPTS hold projected coordinates."""
    source = _zone(
        crs="EPSG:26916",
        gpts="projected",
        pdfs=[
            {
                "url": "https://example.org/green.pdf",
                "fills": [{"rgb": [0.62, 0.84, 0.76], "name": "GREEN"}],
            },
            {
                "url": "https://example.org/blue.pdf",
                "fills": [{"rgb": [0.2, 0.4, 0.9], "name": "BLUE"}],
            },
        ],
    )
    for spec, fill in zip(source.params["pdfs"], (FILL, BLUE_FILL), strict=True):
        _write_geopdf(
            geopdf._pdf_path(geopdf_env, source, spec), STROKES + fill, broken=True
        )
    raws = geopdf.extract(_district(source), source, geopdf_env, None)
    by = {r.source_school_name: r for r in raws}
    assert set(by) == {"GREEN", "BLUE"}
    # The same placement as the well-formed GeoPDF: 10 m per point.
    assert to_equal_area(by["GREEN"].geometry).area == pytest.approx(
        600.0 * 600.0 / 2, rel=0.01
    )
    assert by["BLUE"].source_url == "https://example.org/blue.pdf"
    assert by["GREEN"].notes["georeference_fit_rmse_m"] < 0.01
    # Without the override the class id is refused, with a hint.
    plain = _zone(pdfs=source.params["pdfs"])
    with pytest.raises(RegistryError, match="set crs"):
        geopdf.extract(_district(plain), plain, geopdf_env, None)


# --- raster_image: gaps -----------------------------------------------------------


@pytest.fixture
def raster_env(tmp_path, monkeypatch):
    from PIL import Image

    from src.etl.education.school_zones._digitize import georef

    # A 60 x 40 map: a red frame and two red lines make three regions.
    rgb = np.full((40, 60, 3), 255, dtype=np.uint8)
    rgb[:2, :] = rgb[-2:, :] = rgb[:, :2] = rgb[:, -2:] = (200, 0, 0)
    rgb[:, 19:21] = rgb[:, 39:41] = (200, 0, 0)
    bronze = tmp_path / "999"
    bronze.mkdir()
    Image.fromarray(rgb).save(bronze / "png_test.png")
    x0, y0 = shapely.get_coordinates(to_equal_area(shapely.Point(-84.7, 33.7)))[0]
    reg = georef.Registration(
        affine=np.array([[10.0, 0.0, x0], [0.0, -10.0, y0]]),
        rmse_m=1.0,
        pairs=4,
        iterations=1,
    )
    monkeypatch.setattr(raster_image.georef, "register_outline", lambda *a, **k: reg)
    monkeypatch.setattr(
        raster_image.snap, "snap_to_blocks", lambda traced, *a, **k: (traced, {})
    )
    monkeypatch.setattr(raster_image.ref, "container", lambda code, level: None)
    monkeypatch.setattr(raster_image, "retrieved_on", lambda rel: FETCHED)
    return bronze


def _raster_zone(**params) -> ZoneSource:
    base = {
        "url": "https://example.org/map.png",
        "currency_status": "current_presumed",
        "boundary_vintage": "test map",
        "outlines": {"red": [200, 0, 0]},
        "seal": 0,
        "absorb": 3,
        "min_pixels": 10,
        "seeds": {"West": [[10, 20]], "Old zone": [[30, 20]], "East": [[50, 20]]},
    }
    return ZoneSource(
        id="png_test",
        adapter="raster_image",
        levels=("elementary",),
        params=base | params,
    )


def test_raster_image_gap_is_traced_but_left_out(raster_env):
    source = _raster_zone(gaps=["Old zone"])
    raws = raster_image.extract(_district(source), source, raster_env, None)
    assert sorted(r.source_school_name for r in raws) == ["East", "West"]
    assert all(r.notes["gaps"] == ["Old zone"] for r in raws)
    # The gap's area went to no one: West and East keep only their own
    # thirds (20 x 40 pixels of 10 m, lines split midway).
    for r in raws:
        assert to_equal_area(r.geometry).area == pytest.approx(20 * 40 * 100, rel=0.01)


def test_raster_image_without_gaps_is_unchanged(raster_env):
    source = _raster_zone()
    raws = raster_image.extract(_district(source), source, raster_env, None)
    assert sorted(r.source_school_name for r in raws) == ["East", "Old zone", "West"]
    assert all("gaps" not in r.notes for r in raws)


def test_raster_image_unknown_gap_is_an_error(raster_env):
    source = _raster_zone(gaps=["Nowhere"])
    with pytest.raises(RegistryError, match="not seeds or palette names"):
        raster_image.extract(_district(source), source, raster_env, None)


# --- raster_image: georef geopdf, snap false ---------------------------------------

# A raster-style page: red zone lines (a frame and a divider at x = 100 pt), no
# fills, georeferenced like the vector test page (10 m per point).
RED_LINES = b"q 0.784 0 0 RG 4 w\n2 2 196 196 re S\n100 0 m 100 200 l S\nQ\n"


@pytest.fixture
def geopdf_raster_env(tmp_path, monkeypatch):
    bronze = tmp_path / "999"
    bronze.mkdir()
    _write_geopdf(bronze / "pdf_test.pdf", RED_LINES)
    monkeypatch.setattr(raster_image.ref, "container", lambda code, level: _container())
    monkeypatch.setattr(raster_image, "retrieved_on", lambda rel: FETCHED)

    def no_snap(*a, **k):
        raise AssertionError("snap: false must not snap to blocks")

    monkeypatch.setattr(raster_image.snap, "snap_to_blocks", no_snap)
    monkeypatch.setattr(
        raster_image.georef,
        "register_outline",
        lambda *a, **k: pytest.fail("georef: geopdf must not register by outline"),
    )
    return bronze


def _geopdf_raster_zone(**params) -> ZoneSource:
    base = {
        "url": "https://example.org/map.pdf",
        "currency_status": "current_presumed",
        "boundary_vintage": "test map",
        "dpi": 72,  # one pixel per point
        "outlines": {"red": [200, 0, 0]},
        "seal": 1,
        "absorb": 8,
        "min_pixels": 10,
        "seeds": {"West": [[50, 100]], "East": [[150, 100]]},
        "georef": "geopdf",
        "snap": False,
    }
    return ZoneSource(
        id="pdf_test",
        adapter="raster_image",
        levels=("elementary",),
        params=base | params,
    )


@pytest.mark.parametrize("downsample", [1, 2])
def test_raster_image_placed_by_geopdf_control_points(geopdf_raster_env, downsample):
    source = _geopdf_raster_zone(downsample=downsample)
    raws = raster_image.extract(_district(source), source, geopdf_raster_env, None)
    zones = {r.source_school_name: r for r in raws}
    assert sorted(zones) == ["East", "West"]
    to_geo = Transformer.from_crs("EPSG:26916", "EPSG:4269", always_xy=True)

    def at(x_m, y_m):
        return shapely.Point(*to_geo.transform(UTM_X0 + x_m, UTM_Y0 + y_m))

    # Each half of the 2 km square, placed where the control points put it.
    for name, x_m in (("West", 500), ("East", 1500)):
        geom = zones[name].geometry
        assert geom.contains(at(x_m, 1000)) and geom.contains(at(x_m, 100))
        assert to_equal_area(geom).area == pytest.approx(2.0e6, rel=0.03)
    assert not zones["West"].geometry.contains(at(1500, 1000))
    # The divider is drawn at x = 100 pt, 1000 m east in UTM: the zones meet
    # there, within a pixel (10 m per point, times the downsampling).
    to_utm = Transformer.from_crs("EPSG:4269", "EPSG:26916", always_xy=True)

    def utm_x(geom):
        c = shapely.get_coordinates(geom)
        return np.asarray(to_utm.transform(c[:, 0], c[:, 1])[0]) - UTM_X0

    assert utm_x(zones["West"].geometry).max() == pytest.approx(
        1000, abs=10 * downsample
    )
    assert utm_x(zones["East"].geometry).min() == pytest.approx(
        1000, abs=10 * downsample
    )
    assert utm_x(zones["West"].geometry).min() == pytest.approx(0, abs=1)
    r = zones["West"]
    # As for every traced map: the outer edge against TIGER; the fit is a note.
    assert r.positional_rmse_m == r.notes["outline_rmse_m"] < 20
    assert r.notes["georeference_fit_rmse_m"] == pytest.approx(0.0, abs=0.05)
    assert r.notes["georeference"] == "geopdf"
    # snap: false hands the edge strips to the nearest zone: the zones tile.
    union = shapely.union_all([z.geometry for z in raws])
    assert to_equal_area(shapely.difference(_container(), union)).area < 1.0
    assert not any(k.startswith("snap_") for k in r.notes)
    assert "registration_pairs" not in r.notes


def test_raster_image_unknown_georef_is_an_error(geopdf_raster_env):
    source = _geopdf_raster_zone(georef="tiepoints")
    with pytest.raises(RegistryError, match="outline, boundary or geopdf"):
        raster_image.extract(_district(source), source, geopdf_raster_env, None)


def test_raster_image_georef_geopdf_needs_a_pdf(raster_env):
    png = _raster_zone(georef="geopdf")  # a PNG has no GeoPDF viewport
    with pytest.raises(RegistryError, match="needs a PDF page"):
        raster_image.extract(_district(png), png, raster_env, None)


def test_raster_image_fill_slivers_rejects_a_missed_zone():
    """A wide uncovered piece is a zone the seeds missed, never a sliver."""
    square = _container()
    minx, miny, maxx, maxy = square.bounds
    half = shapely.box(minx, miny, (minx + maxx) / 2, maxy)
    with pytest.raises(RegistryError, match="wider than sliver_m"):
        raster_image.fill_slivers({"West": half}, square, 150.0, "999 test")
    # A thin strip is handed out.
    strip = shapely.box(minx, miny, maxx - (maxx - minx) * 0.005, maxy)
    zones, fill = raster_image.fill_slivers({"All": strip}, square, 150.0, "999 test")
    assert fill["edge_slivers"] == 1
    assert to_equal_area(shapely.difference(square, zones["All"])).area < 1.0


# --- raster_geopdf, several PDFs ---------------------------------------------


def test_raster_geopdf_refuses_a_name_in_two_pdfs(tmp_path, monkeypatch):
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        raster_geopdf,
    )

    pdfs = [
        {"url": "https://example.org/a.pdf", "palette": {"NORTH": [1, 2, 3]}},
        {
            "url": "https://example.org/b.pdf",
            "palette": {"SOUTH": [4, 5, 6], "NORTH": [1, 2, 3]},
        },
    ]
    source = ZoneSource(
        id="rg_test",
        adapter="raster_geopdf",
        levels=("middle",),
        params={"pdfs": pdfs},
    )
    for spec in pdfs:
        raster_geopdf._pdf_path(tmp_path, source, spec).write_bytes(b"%PDF-1.4")

    def fake_trace(path, params):
        box = shapely.box(-81.3, 32.1, -81.2, 32.2)
        return {n: box for n in params["palette"]}, {"georeference_fit_residual": 0.5}

    monkeypatch.setattr(raster_geopdf, "trace", fake_trace)
    with pytest.raises(RegistryError, match="named in more than one PDF"):
        raster_geopdf.extract(_district(source), source, tmp_path, None)
