"""Known-answer tests for the school-zone vendor decoders, on saved responses.

Each fixture under ``tests/fixtures/school_zones/`` is a small extract of the
zones bronze as fetched (2026-09-28), redacted to the fields the decoder reads
(no phone numbers, e-mail addresses, contact names or bell times):

- ``etstack/614`` — Brooks County's ETStack ``eligibleSchools`` response and
  the ``bySGP`` boundary responses of two schools (K-5 and 6-8), verbatim.
- ``findmyschool/715`` — three schools of Polk's Find My School search
  (name, grades, code, zone feature only) and its empty SABS lookups.
- ``busplanner/702`` — one Monroe County SchoolInfo postback, decoded, with
  the school-position record dropped.
- ``agol_webmap/628`` — Cherokee's web map item with its elementary layer cut
  to two features (attributes cut to ``SchoolName`` and ``Shape_area``).
- ``xyz_tiles/727`` — a 2x2 block of Stephens County's GuideK12 z14 zone
  tiles, verbatim PNGs.
- ``feeder_union/664`` — Gordon's saved TIGERweb I-75 line, cut to its two
  carriageways through the county.
- ``arcgis_rest/642`` — Dawson's verbatim GeoJSON page, with the layer's id
  list as ``download`` now saves it (rebuilt from the logged request
  "query objectIds 1..4 (4)").

Expected values come from the saved responses themselves, independently of
the decoder where the response allows it (the vendor's own area fields, the
XYZ tile math, an OpenSSL-made envelope). CI-safe: no gold, no network.
"""

from __future__ import annotations

import base64
import datetime as dt
import io
import json
import shutil
import types
import zipfile
from pathlib import Path

import numpy as np
import pytest
import shapely
from PIL import Image
from pyproj import Geod

from src.etl.education.school_zones._digitize import raster
from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones import adapters
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    agol_webmap,
    arcgis_rest,
    busplanner,
    etstack,
    feeder_union,
    findmyschool,
    xyz_tiles,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)
from src.utils.geo.crs import area_m2

FIX = Path(__file__).parent / "fixtures" / "school_zones"
GEOD = Geod(ellps="WGS84")
SQFT_M2 = 0.09290304
FETCHED = dt.date(2026, 9, 28)


@pytest.fixture(autouse=True)
def _fixed_retrieval_dates(monkeypatch):
    """The fixtures are not in the fetch log: give every file one date."""
    for mod in (etstack, findmyschool, busplanner, agol_webmap, arcgis_rest):
        monkeypatch.setattr(mod, "retrieved_on", lambda rel: FETCHED)


def _district(code: str, *sources: reg.ZoneSource) -> reg.District:
    return reg.District(
        district_code=code,
        name="fixture",
        tier="A",
        terms={},
        zones=sources,
        expected_schools={},
    )


def _km2(geom) -> float:
    return float(area_m2(np.array([geom], dtype=object))[0]) / 1e6


def _geod_km2(points: list[tuple[float, float]]) -> float:
    lons, lats = zip(*points, strict=True)
    return abs(GEOD.polygon_area_perimeter(lons, lats)[0]) / 1e6


# ── ETStack ────────────────────────────────────────────────────────────────


def test_etstack_groups_grades_by_boundary_and_keeps_the_saved_ring():
    src = reg.ZoneSource(
        id="etstack",
        adapter="etstack",
        levels=("elementary", "middle"),
        params={
            "app_url": "https://webquery-brooks.etstack.io/",
            "boundary_vintage": "v",
            "currency_status": "current_presumed",
        },
    )
    folder = FIX / "etstack/614"
    zones = etstack.extract(_district("614", src), src, folder, None)
    got = {
        (z.source_school_name, z.zone_level, z.grade_low, z.grade_high) for z in zones
    }
    # Six K-5 responses share one boundary: one zone, K-5. The other schools
    # in eligibleSchools have no saved boundary and give no zone.
    assert got == {
        ("NORTH BROOKS ELEMENTARY SCHOOL", "elementary", "k", "05"),
        ("BROOKS COUNTY MIDDLE SCHOOL", "middle", "06", "08"),
    }
    by_name = {z.source_school_name: z for z in zones}
    for name, path in (
        ("NORTH BROOKS ELEMENTARY SCHOOL", "sgp__0001__K.json"),
        ("BROOKS COUNTY MIDDLE SCHOOL", "sgp__0003__06.json"),
    ):
        att = json.loads((folder / "etstack" / path).read_bytes())["value"][
            "attendance"
        ]
        pts = [(p["x"], p["y"]) for b in att for p in b["points"]]
        assert _km2(by_name[name].geometry) == pytest.approx(_geod_km2(pts), rel=1e-3)
        assert all(z.grades_within_school_span for z in zones)
    assert _km2(by_name["NORTH BROOKS ELEMENTARY SCHOOL"].geometry) == pytest.approx(
        837.87, abs=0.05
    )


# ── Find My School ─────────────────────────────────────────────────────────

# Made with the OpenSSL command line, independently of the adapter:
#   echo -n '<json>' | openssl enc -aes-256-cbc -md md5 -salt -pass pass:Xy7q -base64 -A
# Find My School's envelope is the passphrase followed by that text.
OPENSSL_ENVELOPE = (
    "Xy7q"
    "U2FsdGVkX192fx3nklRUQH2P2FbHLStBmipIozIRL5nojUBxU4p240bSfSR3cLoQS+7So3AB9am"
    "RbKDhs9JhYVEJO/2Nj0Z792xXIauCS9CFMElVRurrOh0Tizfwqbi2aG/oJNOQLMteMnCQTkERBA=="
)


def test_findmyschool_unseals_an_openssl_envelope():
    assert findmyschool.unseal(OPENSSL_ENVELOPE) == {
        "district": "1304200",
        "schools": [{"name": "Cherokee Elementary School", "gradeFrom": "PK"}],
    }


def test_findmyschool_seal_is_openssl_compatible():
    sealed = findmyschool.seal({"a": 1})["data"]
    blob = base64.b64decode(sealed[4:])
    assert blob[:8] == b"Salted__"
    assert findmyschool.unseal(sealed) == {"a": 1}


def _fms_source(**extra) -> reg.ZoneSource:
    return reg.ZoneSource(
        id="findmyschool",
        adapter="findmyschool",
        levels=("elementary", "middle"),
        params={
            "client": "",
            "boundary_vintage": "v",
            "currency_status": "current_presumed",
            **extra,
        },
    )


def test_findmyschool_extract_reads_the_saved_search():
    src = _fms_source()
    zones = findmyschool.extract(
        _district("715", src), src, FIX / "findmyschool/715", None
    )
    got = {z.source_school_name: z for z in zones}
    # Cedartown High has no zone feature in the response: no zone.
    assert {(n, z.zone_level) for n, z in got.items()} == {
        ("Cherokee Elementary School", "elementary"),
        ("Cedartown Middle School", "middle"),
    }
    saved = {
        s["name"]: s["feature"]["geometry"]
        for s in json.loads(
            (FIX / "findmyschool/715/findmyschool__schools_grade0.json").read_bytes()
        )
        if s.get("feature")
    }
    for name, z in got.items():
        ring = saved[name]["coordinates"][0]
        assert _km2(z.geometry) == pytest.approx(
            _geod_km2([tuple(p) for p in ring]), rel=1e-3
        )
    assert _km2(got["Cherokee Elementary School"].geometry) == pytest.approx(
        150.41, abs=0.05
    )


def test_findmyschool_refuses_a_vendor_copy_of_sabs(tmp_path):
    folder = tmp_path / "715"
    shutil.copytree(FIX / "findmyschool/715", folder)
    schools = json.loads((folder / "findmyschool__schools_grade0.json").read_bytes())
    cherokee = next(s for s in schools if s["name"] == "Cherokee Elementary School")
    (folder / "findmyschool__sabs1516.geojson").write_text(
        json.dumps(
            {
                "type": "FeatureCollection",
                "features": [
                    {"type": "Feature", **{"geometry": cherokee["feature"]["geometry"]}}
                ],
            }
        )
    )
    src = _fms_source()
    with pytest.raises(reg.RegistryError, match="copies an NCES SABS polygon"):
        findmyschool.extract(_district("715", src), src, folder, None)
    allowed = _fms_source(sabs_copies_allowed=["Cherokee Elementary School"])
    assert findmyschool.extract(_district("715", allowed), allowed, folder, None)


# ── BusPlanner ─────────────────────────────────────────────────────────────

BP_FILE = (
    FIX / "busplanner/702/busplanner/school__bde2e54c-fe84-4a81-9b31-7aae200099cf.json"
)


def test_busplanner_decodes_a_postback_hidden_field():
    """The page writes the boundary JSON with ``"`` as ``^``, HTML-escaped
    inside a hidden input; ``decode`` restores the saved document."""
    saved = json.loads(BP_FILE.read_bytes())
    encoded = json.dumps(saved["hfSchoolBounary"]).replace('"', "^")
    escaped = encoded.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    page = (
        '<input type="hidden" name="ctl00$MainContent$hfSchoolBounary" '
        f'id="MainContent_hfSchoolBounary" value="{escaped}" />'
        '<input type="hidden" name="ctl00$MainContent$hfSchoolPosition" '
        'id="MainContent_hfSchoolPosition" value="[[{^Address^:^1 Main St^,'
        '^ContactName^:^A Person^,^ContactPhone^:^x^}]]" />'
    )
    doc = busplanner.decode(page)
    assert doc["hfSchoolBounary"] == saved["hfSchoolBounary"]
    # Contact fields never reach bronze.
    assert doc["hfSchoolPosition"] == [[{"Address": "1 Main St"}]]
    assert doc["hfSchoolInfo"] is None


def test_busplanner_extract_reads_the_saved_boundary():
    src = reg.ZoneSource(
        id="busplanner",
        adapter="busplanner",
        levels=("elementary",),
        params={
            "base_url": "https://monroe.mybusplanner.com",
            "boundary_vintage": "v",
            "currency_status": "current_stated",
        },
    )
    zones = busplanner.extract(_district("702", src), src, FIX / "busplanner/702", None)
    assert [(z.source_school_name, z.zone_level) for z in zones] == [
        ("T.G. Scott Elementary School", "elementary")
    ]
    pts = [
        (p["Longitude"], p["Latitude"])
        for grp in json.loads(BP_FILE.read_bytes())["hfSchoolBounary"]
        for b in grp
        for p in b["Points"]
    ]
    assert _km2(zones[0].geometry) == pytest.approx(_geod_km2(pts), rel=1e-3)
    assert _km2(zones[0].geometry) == pytest.approx(334.83, abs=0.05)


# ── ArcGIS Online web map ──────────────────────────────────────────────────


def test_agol_webmap_reprojects_web_mercator_to_the_sources_own_areas():
    """Cherokee's features carry ``Shape_area`` in the source's square feet:
    the decoded Web Mercator rings, in lon/lat, have that area."""
    src = reg.ZoneSource(
        id="agol_webmap",
        adapter="agol_webmap",
        levels=("elementary",),
        params={
            "item_id": "58b441751a054c8db039b4e6021b7330",
            "publisher": "district",
            "boundary_vintage": "v",
            "currency_status": "current_presumed",
            "layers": [
                {
                    "title": "Elementary Schoo lBoundaries",
                    "level": "elementary",
                    "name_field": "SchoolName",
                }
            ],
        },
    )
    folder = FIX / "agol_webmap/628"
    zones = agol_webmap.extract(_district("628", src), src, folder, None)
    doc = json.loads((folder / "agol_webmap__item_data.json").read_bytes())
    feats = doc["operationalLayers"][0]["featureCollection"]["layers"][0]["featureSet"][
        "features"
    ]
    sq_ft = {
        f["attributes"]["SchoolName"]: f["attributes"]["Shape_area"] for f in feats
    }
    assert sorted(z.source_school_name for z in zones) == ["Liberty", "Oak Grove"]
    for z in zones:
        assert _km2(z.geometry) == pytest.approx(
            sq_ft[z.source_school_name] * SQFT_M2 / 1e6, rel=2e-3
        )
        xmin, ymin, xmax, ymax = z.geometry.bounds
        assert -84.7 < xmin < xmax < -84.4 and 34.0 < ymin < ymax < 34.3


# ── XYZ tiles ──────────────────────────────────────────────────────────────

XYZ_ZIP = FIX / "xyz_tiles/727/guidek12_tiles__zone2.zip"


def _tile_bounds(z: int, x: int, y: int) -> tuple[float, float, float, float]:
    n = 2**z

    def lat(yy: float) -> float:
        return float(np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * yy / n)))))

    return x / n * 360 - 180, lat(y + 1), (x + 1) / n * 360 - 180, lat(y)


def test_xyz_tiles_trace_lands_on_the_tile_grid():
    rgba, z, x0, y0 = xyz_tiles._mosaic(XYZ_ZIP)
    assert (z, x0, y0) == (14, 4394, 6512) and rgba.shape == (512, 512, 4)
    labels = raster.classify(rgba[..., :3], [(255, 0, 0)], 60.0)
    labels[rgba[..., 3] < 128] = -1
    polys = raster.polygonize(labels, xyz_tiles._to_lonlat(z, x0, y0))
    traced = polys[0]
    # Inside the 2x2 block, by independent tile math.
    w, s, _, _ = _tile_bounds(z, x0, y0 + 1)
    _, _, e, n = _tile_bounds(z, x0 + 1, y0)
    xmin, ymin, xmax, ymax = traced.bounds
    assert w - 1e-9 <= xmin < xmax <= e + 1e-9 and s - 1e-9 <= ymin < ymax <= n + 1e-9
    # Its area is the filled pixels' ground area (Web Mercator pixel size
    # times the scale factor at this latitude).
    filled = int((labels == 0).sum())
    pixel_m = 40075016.686 / (256 * 2**z) * np.cos(np.radians((ymin + ymax) / 2))
    assert _km2(traced) == pytest.approx(filled * pixel_m**2 / 1e6, rel=0.02)
    # The block holds an edge: part of it is the zone, part is not.
    assert 0 < filled < labels.size


def test_xyz_tiles_mosaic_places_each_tile_by_its_name():
    with zipfile.ZipFile(XYZ_ZIP) as zf:
        tile = np.asarray(
            Image.open(io.BytesIO(zf.read("14/4395/6513.png"))).convert("RGBA")
        )
    rgba, *_ = xyz_tiles._mosaic(XYZ_ZIP)
    assert np.array_equal(rgba[256:, 256:], tile)


# ── Feeder union ───────────────────────────────────────────────────────────


def test_feeder_union_cuts_a_part_along_the_saved_tigerweb_line(monkeypatch):
    """Gordon's Belwood ES splits at I-75: a zone straddling the saved line,
    cut ``east``, keeps only the side east of the interstate."""
    box = shapely.box(-84.99, 34.45, -84.88, 34.55)

    def base_extract(district, source, bronze_dir, ctx):
        return [
            RawZone(
                source_id="base",
                zone_level="elementary",
                source_school_name=name,
                geometry=geom,
                method="geopdf_vector",
                accuracy_class="derived_from_official_map",
                boundary_vintage="v",
                currency_status="current_presumed",
                source_url="https://example.invalid/map.pdf",
                source_publisher="district",
                retrieved_on=FETCHED,
            )
            for name, geom in (
                ("Belwood", box),
                ("Fairmount", shapely.box(-84.8, 34.5, -84.7, 34.6)),
            )
        ]

    monkeypatch.setitem(
        adapters.ADAPTERS, "stub_base", types.SimpleNamespace(extract=base_extract)
    )
    monkeypatch.setattr(feeder_union, "retrieved_on", lambda rel: FETCHED)
    base = reg.ZoneSource(id="base", adapter="stub_base", levels=("elementary",))
    src = reg.ZoneSource(
        id="feeders",
        adapter="feeder_union",
        levels=("middle",),
        params={
            "from_source": "base",
            "boundary_vintage": "v",
            "currency_status": "current_presumed",
            "lines": {"i75": {"where": "NAME LIKE 'I- 75%'"}},
            "unions": [
                {
                    "name": "Red Bud MS",
                    "level": "middle",
                    "parts": [
                        "Fairmount",
                        {"part": "Belwood", "line": "i75", "side": "east"},
                    ],
                }
            ],
        },
    )
    (zone,) = feeder_union.extract(
        _district("664", base, src), src, FIX / "feeder_union/664", None
    )
    line = feeder_union._line(FIX / "feeder_union/664/feeders__line_i75.geojson")
    for lat in (34.46, 34.50, 34.54):
        crossing = shapely.intersection(
            line, shapely.LineString([(-85, lat), (-84.8, lat)])
        )
        x_road = max(p.x for p in shapely.get_parts(crossing))
        assert zone.geometry.contains(shapely.Point(x_road + 0.005, lat))
        assert not zone.geometry.contains(shapely.Point(x_road - 0.01, lat))
    east = shapely.difference(zone.geometry, shapely.box(-84.8, 34.5, -84.7, 34.6))
    west = shapely.difference(box, east)
    assert _km2(east) + _km2(west) == pytest.approx(_km2(box), rel=1e-4)
    assert 0.2 < _km2(east) / _km2(box) < 0.8


# ── ArcGIS REST ────────────────────────────────────────────────────────────


def _arcgis_source() -> reg.ZoneSource:
    return reg.ZoneSource(
        id="county_gis",
        adapter="arcgis_rest",
        levels=("elementary",),
        params={
            "publisher": "county",
            "boundary_vintage": "v",
            "currency_status": "current_presumed",
            "layers": [
                {
                    "url": "https://services7.arcgis.com/x/FeatureServer/5",
                    "level": "elementary",
                    "name_field": "NAME",
                }
            ],
        },
    )


def _arcgis_copy(tmp_path) -> Path:
    folder = tmp_path / "642"
    shutil.copytree(FIX / "arcgis_rest/642", folder)
    return folder


def test_arcgis_extract_reads_every_listed_feature(tmp_path):
    src = _arcgis_source()
    folder = _arcgis_copy(tmp_path)
    zones = arcgis_rest.extract(_district("642", src), src, folder, None)
    page = json.loads((folder / "county_gis__layer0__page000.geojson").read_bytes())
    assert sorted(z.source_school_name for z in zones) == sorted(
        f["properties"]["NAME"] for f in page["features"]
    )
    areas = {z.source_school_name: round(_km2(z.geometry), 2) for z in zones}
    assert areas == {
        "Blacks Mill Elementary": 25.05,
        "Kilough Elementary": 58.70,
        "Riverview Elementary": 124.56,
        "Robinson Elementary": 346.45,
    }
    for f in page["features"]:
        ring = f["geometry"]["coordinates"][0]
        z = next(z for z in zones if z.source_school_name == f["properties"]["NAME"])
        if len(f["geometry"]["coordinates"]) == 1:
            assert _km2(z.geometry) == pytest.approx(
                _geod_km2([tuple(p) for p in ring]), rel=1e-3
            )
    skipped = arcgis_rest.SKIPPED[("642", "county_gis", 0)]
    assert skipped["null_geometry"] == 0 and skipped["null_name"] == {}


def test_arcgis_extract_refuses_a_page_missing_a_listed_feature(tmp_path):
    src = _arcgis_source()
    folder = _arcgis_copy(tmp_path)
    page_path = folder / "county_gis__layer0__page000.geojson"
    page = json.loads(page_path.read_bytes())
    page["features"] = page["features"][:-1]
    page_path.write_text(json.dumps(page))
    with pytest.raises(
        reg.RegistryError, match="read 3 features but the layer listed 4"
    ):
        arcgis_rest.extract(_district("642", src), src, folder, None)


def test_arcgis_extract_counts_null_geometry_and_null_names(tmp_path):
    src = _arcgis_source()
    folder = _arcgis_copy(tmp_path)
    page_path = folder / "county_gis__layer0__page000.geojson"
    page = json.loads(page_path.read_bytes())
    page["features"][0]["geometry"] = None
    page["features"][1]["properties"]["NAME"] = None
    page_path.write_text(json.dumps(page))
    zones = arcgis_rest.extract(_district("642", src), src, folder, None)
    assert len(zones) == 2
    skipped = arcgis_rest.SKIPPED[("642", "county_gis", 0)]
    assert skipped["null_geometry"] == 1
    assert skipped["null_name"] == {"elementary": 1}


def test_arcgis_extract_checks_old_bronze_against_the_logged_requests(
    tmp_path, monkeypatch
):
    """Bronze saved before the id list was kept: the pages must be exactly
    the logged requests, and hold every feature they asked for."""
    src = _arcgis_source()
    folder = _arcgis_copy(tmp_path)
    (folder / "county_gis__layer0__ids.json").unlink()
    log = {
        "642/county_gis__layer0__page000.geojson": {
            "request": "query objectIds 1..4 (4), outFields=NAME, outSR=4326, f=geojson"
        }
    }
    monkeypatch.setattr(arcgis_rest, "_cached_log", lambda: log)
    assert len(arcgis_rest.extract(_district("642", src), src, folder, None)) == 4
    # A page left from an earlier, larger download is refused.
    shutil.copy(
        folder / "county_gis__layer0__page000.geojson",
        folder / "county_gis__layer0__page002.geojson",
    )
    with pytest.raises(reg.RegistryError, match="not one contiguous download"):
        arcgis_rest.extract(_district("642", src), src, folder, None)


def test_arcgis_geojson_nested_shell_becomes_a_hole_but_crossing_parts_union():
    outer = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]]
    inner = [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]]
    island = [[4.5, 4.5], [5.5, 4.5], [5.5, 5.5], [4.5, 5.5], [4.5, 4.5]]
    nested = {"type": "MultiPolygon", "coordinates": [[outer], [inner]]}
    assert arcgis_rest.geojson_to_geometry(nested).area == pytest.approx(96)
    # An island inside the hole is land again (even-odd).
    three = {"type": "MultiPolygon", "coordinates": [[outer], [inner], [island]]}
    assert arcgis_rest.geojson_to_geometry(three).area == pytest.approx(97)
    side = [[8, 0], [14, 0], [14, 5], [8, 5], [8, 0]]
    crossing = {"type": "MultiPolygon", "coordinates": [[outer], [side]]}
    assert arcgis_rest.geojson_to_geometry(crossing).area == pytest.approx(120)
