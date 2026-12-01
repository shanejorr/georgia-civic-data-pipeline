"""Unit tests for the school attendance-zone build (no gold, no network).

Covers the grade-band logic, the source-registry parser, the feeder-grade
walk used by test E, and the geometry cleaning helpers.
"""

from __future__ import annotations

import numpy as np
import pytest
import shapely

from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._levels import (
    GradeError,
    grades_between,
    level_of_grade,
    span_for_level,
    split_span,
)
from src.etl.education.school_zones.school_attendance_zones.transform import (
    _as_multipolygon,
    _drop_small_pieces,
)
from src.etl.education.school_zones.school_attendance_zones.validate import (
    _next_grade_zones,
)


@pytest.mark.parametrize(
    ("low", "high", "expected"),
    [
        ("pk", "05", [("elementary", "k", "05")]),  # pre-K is not zoned
        ("k", "08", [("elementary", "k", "05"), ("middle", "06", "08")]),
        ("04", "06", [("elementary", "04", "05"), ("middle", "06", "06")]),
        ("pk", "k", [("elementary", "k", "k")]),
        ("pk", "pk", []),  # pre-K center: no zoned grade
        (
            "pk",
            "12",
            [("elementary", "k", "05"), ("middle", "06", "08"), ("high", "09", "12")],
        ),
        (None, None, []),
    ],
)
def test_split_span(low, high, expected):
    assert split_span(low, high) == expected


def test_level_helpers():
    assert span_for_level("k", "08", "middle") == ("06", "08")
    assert span_for_level("09", "12", "middle") is None
    assert level_of_grade("pk") is None
    assert level_of_grade("06") == "middle"
    assert grades_between("k", "02") == ["k", "01", "02"]
    with pytest.raises(GradeError):
        grades_between("05", "k")
    with pytest.raises(GradeError):
        grades_between("k", "13")


def _write(tmp_path, text: str):
    p = tmp_path / "sources.yaml"
    p.write_text(text)
    return p


def test_load_sources_parses_entries(tmp_path):
    path = _write(
        tmp_path,
        """
districts:
  "630":
    name: Clay County
    tier: N
    terms: {redistribution: allowed, summary: TIGER}
    zones:
    - {id: outline, adapter: district_outline, levels: [elementary, middle]}
    expected_schools: {elementary: ["0204"], middle: ["0104"]}
    levels_not_offered:
      high: {reason: no high school, receiving_district_code: "720",
             receiving_school_code: "0201"}
  "707":
    name: Newton County
    tier: D
    blocker: gated layer
    best_lead: records request
  "667":
    name: Gwinnett County
    tier: A
    pending: not yet
  "669":
    name: Hall County
    tier: N
    terms: {redistribution: allowed, summary: TIGER}
    zones:
    - {id: outline, adapter: district_outline, levels: [high]}
    gap_reason: annexed since 2022
""",
    )
    d = reg.load_sources(path)
    assert d["669"].gap_reason == "annexed since 2022"
    assert d["630"].gap_reason is None
    clay = d["630"]
    assert clay.zoned and clay.zones[0].levels == ("elementary", "middle")
    assert clay.levels_not_offered[0].receiving_school_code == "0201"
    assert not d["707"].zoned and d["707"].blocker == "gated layer"
    assert not d["667"].zoned  # pending: no terms needed yet


@pytest.mark.parametrize(
    "bad",
    [
        '"1": {name: x, tier: Q}',
        '"1": {name: x, tier: N, terms: {redistribution: maybe}}',
        '"1": {name: x, tier: N, terms: {redistribution: allowed}, '
        "zones: [{adapter: district_outline, levels: [primary]}]}",
        '"1": {name: x, tier: N, terms: {redistribution: allowed}, '
        "zones: [{levels: [high]}]}",
        '"1": {name: x, tier: N, terms: {redistribution: allowed}, '
        'grade_corrections: {"0101": {grades: ["06", "07"]}}}',
    ],
)
def test_load_sources_rejects_bad_entries(tmp_path, bad):
    path = _write(tmp_path, "districts:\n  " + bad + "\n")
    with pytest.raises(reg.RegistryError):
        reg.load_sources(path)


def test_exclusions_need_reasons(tmp_path):
    p = tmp_path / "exclusions.yaml"
    p.write_text('"601":\n  "0101": {name: x}\n')
    with pytest.raises(reg.RegistryError):
        reg.load_exclusions(p)


def test_exclusions_load_rule_and_judgment_entries(tmp_path):
    p = tmp_path / "exclusions.yaml"
    p.write_text(
        '"601":\n'
        '  "0101": {name: a, rule: charter, reason: "rule-based: charter"}\n'
        '  "0102": {name: b, rule: "charter, virtual", reason: "rule-based"}\n'
        '  "0103": {name: c, category: magnet_or_choice,\n'
        '           reason: "Magnet school: students apply.", evidence: e}\n'
        '  "0104": {name: d, rule: charter, reason: has its own zone, zoned: true}\n'
    )
    ex = reg.load_exclusions(p)["601"]
    assert reg.no_zone_category(ex["0101"]) == "charter"
    assert reg.no_zone_reason(ex["0101"]) == reg.RULE_REASON["charter"]
    # Several rules: the first decides (the order InventorySchool.rules gives).
    assert reg.exclusion_rules(ex["0102"]) == ("charter", "virtual")
    assert reg.no_zone_category(ex["0102"]) == "charter"
    assert reg.no_zone_category(ex["0103"]) == "magnet_or_choice"
    assert reg.no_zone_reason(ex["0103"]) == "Magnet school: students apply."


@pytest.mark.parametrize(
    "bad",
    [
        # A judgment entry (no rule:) needs a category from the enum.
        "{name: x, reason: Alternative program.}",
        "{name: x, category: boarding, reason: Alternative program.}",
        # A rule entry takes its category from the rule.
        '{name: x, rule: charter, category: charter, reason: "rule-based: charter"}',
        '{name: x, rule: nces_magnet, reason: "rule-based: nces_magnet"}',
        # A judgment reason is published as written: one finished sentence.
        "{name: x, category: alternative, reason: alternative program}",
        "{name: x, category: alternative, reason: Alternative program}",
    ],
)
def test_load_exclusions_rejects_bad_entries(tmp_path, bad):
    p = tmp_path / "exclusions.yaml"
    p.write_text(f'"601":\n  "0101": {bad}\n')
    with pytest.raises(reg.RegistryError):
        reg.load_exclusions(p)


def test_seeder_carries_judgment_entries_through_unchanged(tmp_path, monkeypatch):
    """``seed_registry`` rewrites exclusions.yaml whole: every hand-entered
    key (``category``, ``reason``, ``evidence``, ``zoned``) must survive it."""
    from src.etl.education.school_zones.school_attendance_zones import seed_registry

    before = reg.load_exclusions()
    exclusions = tmp_path / "exclusions.yaml"
    sources = tmp_path / "sources.yaml"
    exclusions.write_text(reg.EXCLUSIONS_FILE.read_text())
    sources.write_text("version: 1\ndistricts: {}\n")
    monkeypatch.setattr(reg, "EXCLUSIONS_FILE", exclusions)
    monkeypatch.setattr(reg, "SOURCES_FILE", sources)
    # No dimension (CI has no gold): the seeder adds nothing, drops nothing.
    monkeypatch.setattr(seed_registry, "standard_districts", lambda: {})
    monkeypatch.setattr(seed_registry, "load_inventory", lambda: {})
    seed_registry.seed()
    assert reg.load_exclusions(exclusions) == before
    assert exclusions.read_text().startswith(seed_registry.EXCLUSIONS_HEADER)


def test_next_grade_zones_crosses_level_bands_only():
    rows = [
        ("1", "a", "elementary", "k", "02"),  # K-2 primary: feeds within its band
        ("1", "b", "elementary", "03", "05"),
        ("1", "c", "middle", "06", "08"),
        ("1", "d", "middle", "06", "08"),
        ("1", "e", "high", "09", "12"),
        ("2", "f", "elementary", "k", "05"),
    ]
    feeds = _next_grade_zones(rows)
    assert 0 not in feeds
    assert feeds[1] == ("06", [2, 3])
    assert feeds[2] == ("09", [4])
    assert 4 not in feeds  # grade 12 has no next grade
    assert feeds[5] == ("06", [])  # no middle zone in district 2


def test_geometry_cleaning_helpers():
    square = shapely.box(-84.4, 33.7, -84.39, 33.71)
    sliver = shapely.box(-84.3, 33.7, -84.3 + 1e-6, 33.7 + 1e-6)  # well under 1 m²
    multi = _drop_small_pieces(shapely.union(square, sliver))
    assert multi.geom_type == "MultiPolygon" and len(multi.geoms) == 1
    assert _as_multipolygon(shapely.Polygon()) is None
    mixed = shapely.GeometryCollection([square, shapely.LineString([(0, 0), (1, 1)])])
    assert _as_multipolygon(mixed).equals(shapely.MultiPolygon([square]))


def test_infofinder_polyline_decoding():
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        infofinder,
    )

    # Google's reference polyline, at the usual 1e5 precision.
    ref = "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
    assert infofinder.decode_polyline(ref, 1e5) == [
        (-120.2, 38.5),
        (-120.95, 40.7),
        (-126.453, 43.252),
    ]
    # A multi-part entry is a JSON array of encoded rings inside the string.
    parts = infofinder._encoded_rings([ref, '["' + ref + '","' + ref + '"]', ""])
    assert parts == [ref, ref, ref]
    # Backslash is a polyline character and arrives unescaped in the literal.
    raw = '["ab\\cd","ef"]'
    assert infofinder._encoded_rings([raw]) == ["ab\\cd", "ef"]


def test_kml_placemark_geometry_with_hole():
    import xml.etree.ElementTree as ET

    from src.etl.education.school_zones.school_attendance_zones.adapters import kml

    doc = ET.fromstring(
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document><Folder>'
        "<name>Elementary Schools</name><Placemark><name>Live Oak </name>"
        "<Polygon><outerBoundaryIs><LinearRing><coordinates>"
        "-84.3,31.5,0 -84.2,31.5,0 -84.2,31.6,0 -84.3,31.6,0 -84.3,31.5,0"
        "</coordinates></LinearRing></outerBoundaryIs><innerBoundaryIs><LinearRing>"
        "<coordinates>-84.26,31.54 -84.24,31.54 -84.24,31.56 -84.26,31.56 -84.26,31.54"
        "</coordinates></LinearRing></innerBoundaryIs></Polygon></Placemark>"
        "</Folder></Document></kml>"
    )
    folders = kml._folders(doc)
    (pm,) = folders["Elementary Schools"]
    assert kml._text(pm, "name") == "Live Oak"  # non-breaking space trimmed
    geom = kml.placemark_geometry(pm)
    assert len(geom.interiors) == 1
    assert geom.area == pytest.approx(0.01 - 0.0004)


def test_mapline_redacts_author_fields():
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        mapline,
    )

    doc = {
        "CreatedBy": "A Person",
        "DataSource": {
            "Headers": [{"CreatedBy": "A Person", "Label": "Name"}],
            "Records": {
                "0": "Id,CreatedBy,ModifiedBy,hdr_1",
                "1": [["r1", "A Person", "A Person", "EAST ZONE"]],
            },
        },
    }
    out = mapline.redact(doc)
    assert "A Person" not in str(out)
    assert out["DataSource"]["Records"]["1"][0] == ["r1", "", "", "EAST ZONE"]


def test_etstack_grade_runs_split_by_level():
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        etstack,
    )

    assert etstack._grade("K") == "k" and etstack._grade("PK") is None
    assert etstack._grade("KK") == "k" and etstack._grade("KG") == "k"
    assert etstack._grade("5") == "05"
    assert etstack._runs(["05", "06", "07", "08"]) == [
        ("elementary", "05", "05"),
        ("middle", "06", "08"),
    ]
    assert etstack._runs(["k", "01", "03"]) == [
        ("elementary", "k", "01"),
        ("elementary", "03", "03"),
    ]


def test_findmyschool_envelope_round_trip():
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        findmyschool,
    )

    body = {"point": {"lat": 33.86, "lng": -83.41}, "district": "1303960", "grade": 0}
    sealed = findmyschool.seal(body)["data"]
    assert len(sealed) > 4 and sealed[4:].startswith("U2FsdGVkX1")  # "Salted__"
    assert findmyschool.unseal(sealed) == body
    assert findmyschool._level_list("KK", "5") == ["elementary"]
    assert findmyschool._level_list("PK", "08") == ["elementary", "middle"]
    assert findmyschool._level_list("", "") == []


def test_busplanner_form_state_and_contact_fields():
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        busplanner,
    )

    page = (
        '<input type="hidden" name="__VIEWSTATE" id="__VIEWSTATE" value="a&amp;b" />'
        '<input type="hidden" name="ctl00$MainContent$hfSchoolBounary" '
        'id="MainContent_hfSchoolBounary" />'
        '<select name="ctl00$cbDefaultDatabase" id="x">'
        '<option value="db1">2026-2027</option></select>'
        '<select name="ctl00$MainContent$cbSchool" id="y">'
        '<option selected="selected" value="00000000-0000-0000-0000-000000000000">'
        "--Select--</option>"
        '<option value="g1">Parker Mathis (Alternative &amp; Journey)</option></select>'
    )
    form = busplanner._form_state(page)
    assert form["__VIEWSTATE"] == "a&b"
    assert form["ctl00$MainContent$hfSchoolBounary"] == ""
    assert form["ctl00$cbDefaultDatabase"] == "db1"  # first option when none selected
    assert busplanner._options(page, busplanner.SELECT) == [
        ("g1", "Parker Mathis (Alternative & Journey)")
    ]
    record = {"Name": "X", "ContactName": "A Person", "ContactPhone": "1"}
    assert busplanner._strip([record]) == [{"Name": "X"}]
    assert [busplanner._grade(g) for g in ("3K", "PK", "KK", "5")] == [
        None,
        None,
        "k",
        "05",
    ]


def test_gapfill_shares_a_street_between_neighbours():
    from src.etl.education.school_zones.school_attendance_zones import _gapfill

    container = shapely.box(-84.50, 33.90, -84.49, 33.91)
    west = shapely.box(-84.50, 33.90, -84.4952, 33.91)  # a street gap between
    east = shapely.box(-84.4948, 33.90, -84.49, 33.91)
    out = _gapfill.fill_gaps({"W": west, "E": east}, container)
    arr = np.array([out["W"], out["E"]], dtype=object)
    assert shapely.coverage_is_valid(arr)
    assert shapely.union_all(arr).symmetric_difference(container).area < 1e-12
    # The street is split midway: each side gains about half of it.
    assert out["W"].area == pytest.approx(out["E"].area, rel=1e-3)
    assert out["W"].contains(west) and out["E"].contains(east)


def test_geopdf_fit_and_flatten():
    from pyproj import CRS

    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        geopdf,
    )

    vp = {
        "bbox": [0.0, 1000.0, 1000.0, 0.0],  # as written: top-left, bottom-right
        "lpts": [0, 1, 0, 0, 1, 0, 1, 1],
        "gpts": [33.0, -84.0, 33.1, -84.0, 33.1, -83.9, 33.0, -83.9],
        "crs": CRS.from_epsg(26917),
    }
    affine, rmse = geopdf.fit(vp)
    assert rmse < 60  # a UTM grid is not exactly aligned with lat/lon corners
    # Page commands are top-down (pdfplumber): y = 1000 - top.
    rings = geopdf._flatten(
        [("m", (0, 0)), ("l", (10, 0)), ("c", (10, 5), (5, 10), (0, 10)), ("h",)],
        page_height=1000.0,
    )
    assert len(rings) == 1 and rings[0][0] == (0.0, 1000.0)
    assert len(rings[0]) == 2 + geopdf.BEZIER_STEPS


def test_outline_regions_fill_between_lines_and_catch_leaks():
    from src.etl.education.school_zones._digitize.raster import outline_regions

    # A white 40x40 map, a black frame, and a red line down the middle.
    rgb = np.full((40, 40, 3), 255, dtype=np.uint8)
    rgb[0:2, :] = rgb[-2:, :] = rgb[:, 0:2] = rgb[:, -2:] = 0
    rgb[:, 19:21] = (220, 0, 0)
    labels = outline_regions(
        rgb, [(220, 0, 0)], [[(20, 10)], [(20, 30)]], thick_dark=2, seal=0
    )
    assert labels[20, 10] == 0 and labels[20, 30] == 1
    assert labels[20, 19] in (0, 1)  # the line itself goes to a neighbour
    assert (labels[2:-2, 2:-2] >= 0).all()  # the zones tile the frame
    # A gap in the red line lets the two zones' seeds meet: a leak.
    rgb[10:14, 19:21] = 255
    with pytest.raises(ValueError, match="leaks"):
        outline_regions(
            rgb, [(220, 0, 0)], [[(20, 10)], [(20, 30)]], thick_dark=2, seal=0
        )


@pytest.mark.parametrize(
    ("raw", "key"),
    [
        ("1 st. Ave.", "1ST AVE"),
        ("First Avenue", "1ST AVE"),
        ("Canary Cr", "CANARY CIR"),
        ("Atcheson Crt", "ATCHESON CT"),
        ("Singer Tr.", "SINGER TRL"),
        ("State Route 136", "HWY 136"),
        ("US Hwy 27", "HWY 27"),
        ("Boys Mountain Road", "BOYS MTN RD"),
    ],
)
def test_street_name_normalization(raw, key):
    from src.etl.education.school_zones._digitize.streets import normalize

    assert normalize(raw) == key


def test_csv_listing_keeps_only_the_named_columns():
    from src.etl.education.school_zones.school_attendance_zones.adapters.street_list import (  # noqa: E501
        _project_csv,
    )

    raw = b"ROAD,E,M,H,DRIVER,STOP\r\nOak St,GE,LMS,LHS,A Person,12 Oak St\r\n"
    assert _project_csv(raw, [0, 1, 2, 3]) == b"ROAD,E,M,H\nOak St,GE,LMS,LHS\n"


def test_vector_pdf_chains_open_stroke_pieces():
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        vector_pdf,
    )

    # A zone outline split into two open pieces with a gap (the part outside a
    # map frame dropped), inside a county line drawn in the same colour.
    pieces = [
        [(0, 0), (10, 0), (10, 4)],
        [(10, 6), (10, 10), (0, 10), (0, 0)],
        [(-5, -5), (20, -5), (20, 20), (-5, 20), (-5, -5)],
    ]
    zone = vector_pdf._chained_zone(pieces, shapely.box(4, 4, 6, 6), 5.0, "Z")
    assert zone.equals(shapely.box(0, 0, 10, 10))
    # A long label that runs past a small zone still picks the zone under it.
    small = [[(0, 0), (2, 0), (2, 2), (0, 2), (0, 0)]]
    assert vector_pdf._chained_zone(small, shapely.box(1, 1, 9, 1.5), 5.0, "S").equals(
        shapely.box(0, 0, 2, 2)
    )


def test_troup_code_cells_recover_overflowed_codes():
    from src.etl.education.school_zones.school_attendance_zones.adapters.street_formats import (  # noqa: E501
        _range,
        _split_code,
    )

    elem = {"CES", "CVES", "HHE", "RES", "FFE", "WPE"}
    assert _split_code("yCVES", elem) == ("CVES", "y")
    assert _split_code("5C,4E0S7", elem) == ("CES", "5,407")
    assert _split_code("sH FHaErm R", elem)[0] == "HHE"
    assert _split_code("CES", elem) == ("CES", "")
    assert _split_code("", elem) == (None, "")
    # Two codes of the same length in one cell: ambiguous, never guessed.
    assert _split_code("RFFES", {"RES", "FFE"})[0] is None
    assert _range("Start @Commerce Ave to #4892 @Wilson Rd Even") == (0, 4892, "even")
    assert _range("#2000 @ X to End") == (2000, 10**6, None)


def test_display_simplifies_a_group_that_is_not_a_clean_coverage():
    """Many official layers overlap slightly: their display copy is still
    simplified (only a clean coverage must stay one)."""
    import polars as pl

    from src.etl.education.school_zones.school_attendance_zones import transform

    xs = np.linspace(-81.30, -81.20, 400)
    wiggle = 32.30 + 0.00001 * np.sin(np.arange(400))
    a = shapely.Polygon(
        list(zip(xs, wiggle, strict=True)) + [(-81.20, 32.40), (-81.30, 32.40)]
    )
    b = shapely.Polygon(
        list(zip(xs, wiggle - 0.00003, strict=True))
        + [(-81.20, 32.20), (-81.30, 32.20)]
    )  # overlaps a by a few metres
    df = pl.DataFrame(
        {
            "district_code": ["999", "999"],
            "zone_level": ["elementary", "elementary"],
            "grade_low": ["k", "k"],
            "grade_high": ["05", "05"],
        }
    )
    out = transform.display_geometries(df, np.array([a, b], dtype=object))
    assert all(shapely.is_valid(out))
    assert shapely.get_num_coordinates(out[0]) < shapely.get_num_coordinates(a) / 2


def test_judgment_entry_can_stand_in_for_a_rule_entry(tmp_path, monkeypatch):
    """A school a rule excludes (here the NCES virtual flag) may carry a
    judgment entry instead, when the flag is wrong for it: the seeder leaves
    the entry alone, the transform's rule check accepts it, and what is
    published is the entry's own category and reason, never the rule's."""
    from src.etl.education.school_zones.school_attendance_zones import (
        _inventory as inventory,
    )
    from src.etl.education.school_zones.school_attendance_zones import (
        seed_registry,
        transform,
    )

    school = inventory.InventorySchool(
        district_code="699",
        school_code="0207",
        name="Flagged Virtual",
        grade_low="06",
        grade_high="12",
        latitude=None,
        longitude=None,
        nces_school_id=None,
        charter=False,
        nces_type=None,
        virtual=True,
        magnet=False,
    )
    assert school.rules() == ["virtual"]
    reason = "School within a residential program: it has no attendance zone."
    exclusions = tmp_path / "exclusions.yaml"
    sources = tmp_path / "sources.yaml"
    exclusions.write_text(
        '"699":\n  "0207":\n    name: Flagged Virtual\n'
        "    category: residential_or_treatment\n"
        f"    reason: '{reason}'\n    evidence: the NCES virtual flag is wrong\n"
    )
    sources.write_text("version: 1\ndistricts: {}\n")
    monkeypatch.setattr(reg, "EXCLUSIONS_FILE", exclusions)
    monkeypatch.setattr(reg, "SOURCES_FILE", sources)
    monkeypatch.setattr(seed_registry, "standard_districts", lambda: {})
    monkeypatch.setattr(seed_registry, "load_inventory", lambda: {"699": (school,)})
    monkeypatch.setattr(transform, "load_inventory", lambda: {"699": (school,)})

    seed_registry.seed()
    loaded = reg.load_exclusions(exclusions)
    entry = loaded["699"]["0207"]
    assert "rule" not in entry
    transform.check_rule_exclusions(loaded)  # listed: no error
    assert inventory.is_excluded(school, loaded)
    assert reg.no_zone_category(entry) == "residential_or_treatment"
    assert reg.no_zone_reason(entry) == reason
