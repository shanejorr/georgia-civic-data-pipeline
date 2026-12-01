"""Known-answer tests for the Infofinder decoder: even-odd only within one
``Polygons[]`` entry; separate entries unioned when they are parts of a zone,
refused when they are two drawings of it, unless the set picks entries."""

from __future__ import annotations

import datetime as dt
import json

import pytest
import shapely

from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    infofinder,
)
from src.utils.geo.crs import area_m2


def _encode(coords: list[tuple[float, float]], precision: float = 1e6) -> str:
    """[(lon, lat), ...] → Google encoded polyline (lat first, as Infofinder)."""
    out, plat, plng = [], 0, 0
    for lon, lat in coords:
        ilat, ilng = round(lat * precision), round(lon * precision)
        for delta in (ilat - plat, ilng - plng):
            v = ~(delta << 1) if delta < 0 else delta << 1
            while v >= 0x20:
                out.append(chr((0x20 | (v & 0x1F)) + 63))
                v >>= 5
            out.append(chr(v + 63))
        plat, plng = ilat, ilng
    return "".join(out)


def _ring(x0: float, y0: float, x1: float, y1: float) -> str:
    return _encode([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])


def _area(g) -> float:
    return float(area_m2([g])[0])


# A ~1.9 km x 2.2 km square in Columbus, and a near-duplicate redrawing of it
# (its east edge moved ~20 m out): the case that cancelled Muscogee's zones
# to slivers.
A = (-84.98, 32.46, -84.96, 32.48)
A2 = (-84.98, 32.46, -84.9598, 32.48)


def test_encoder_round_trips():
    coords = [(-84.98, 32.46), (-84.96, 32.46), (-84.96, 32.48)]
    assert infofinder.decode_polyline(_encode(coords)) == coords


def test_shell_and_hole_in_one_entry_is_even_odd():
    entry = '["' + _ring(*A) + '","' + _ring(-84.975, 32.465, -84.965, 32.475) + '"]'
    g = infofinder.school_geometry([entry], "test")
    assert g.geom_type == "Polygon" and len(g.interiors) == 1
    full = shapely.box(*A)
    hole = shapely.box(-84.975, 32.465, -84.965, 32.475)
    assert _area(g) == pytest.approx(_area(full) - _area(hole), rel=1e-6)
    assert not g.contains(shapely.Point(-84.97, 32.47))  # inside the hole
    assert g.contains(shapely.Point(-84.978, 32.47))


def test_two_near_duplicate_entries_are_refused_not_cancelled():
    entries = [_ring(*A), _ring(*A2)]
    # The old rule (every ring of every entry even-odd) leaves a sliver.
    rings = [infofinder.decode_polyline(e) for e in entries]
    assert _area(infofinder.rings_to_geometry(rings)) < 0.02 * _area(shapely.box(*A))
    with pytest.raises(RegistryError, match="entries 0 and 1 overlap"):
        infofinder.school_geometry(entries, "test")
    # A set that names the current drawing gets exactly it.
    picked = infofinder.school_geometry(entries, "test", pick=[1])
    assert _area(shapely.symmetric_difference(picked, shapely.box(*A2))) < 1.0
    # Naming both reads them as one zone (the union: A2 holds A), never
    # even-odd.
    both = infofinder.school_geometry(entries, "test", pick=[0, 1])
    assert _area(both) == pytest.approx(_area(shapely.box(*A2)), rel=1e-6)


def test_disjoint_and_touching_entries_are_parts_of_one_zone():
    left = _ring(-84.98, 32.46, -84.97, 32.47)
    right = _ring(-84.97, 32.46, -84.96, 32.47)  # shares an edge with left
    island = _ring(-84.90, 32.40, -84.89, 32.41)
    g = infofinder.school_geometry([left, right, island], "test")
    assert _area(g) == pytest.approx(
        _area(shapely.box(-84.98, 32.46, -84.96, 32.47))
        + _area(shapely.box(-84.90, 32.40, -84.89, 32.41)),
        rel=1e-6,
    )
    # Digitizing slop: a 1 m overlap along a 1.1 km edge (~1,100 m², 0.1% of
    # the smaller part) is under the share tolerance and is unioned.
    slop = _ring(-84.97001, 32.46, -84.96, 32.47)
    g2 = infofinder.school_geometry([left, slop], "test")
    assert _area(g2) == pytest.approx(
        _area(shapely.box(-84.98, 32.46, -84.96, 32.47)), rel=1e-6
    )


def test_hole_drawn_as_its_own_entry_is_refused():
    with pytest.raises(RegistryError, match="hole drawn as its own entry"):
        infofinder.school_geometry(
            [_ring(*A), _ring(-84.975, 32.465, -84.965, 32.475)], "test"
        )


def test_pick_must_name_a_drawing():
    with pytest.raises(RegistryError, match="name no drawing"):
        infofinder.school_geometry([_ring(*A)], "test", pick=[3])


def _bronze(tmp_path, schools: list[dict]):
    d = tmp_path / "999"
    d.mkdir()
    client = {
        "schools": [
            {"schoolId": i, "schoolName": f"School {s['SchoolCode']}"}
            for i, s in enumerate(schools)
        ]
    }
    (d / "infofinder__client.json").write_text(json.dumps(client))
    doc = {
        "RedistrictId": 1,
        "RedistrictName": "TEST",
        "Schools": [{**s, "SchoolId": i} for i, s in enumerate(schools)],
    }
    (d / "infofinder__set001.json").write_text(json.dumps(doc))
    return d


def _source(**set_extra) -> ZoneSource:
    return ZoneSource(
        id="infofinder",
        adapter="infofinder",
        levels=("elementary",),
        params={
            "client_id": "X",
            "currency_status": "current_presumed",
            "boundary_vintage": "test",
            "sets": [{"id": 1, "level": "elementary", **set_extra}],
            "skip_codes": {"0300": "closed"},
        },
    )


def test_extract_applies_entries_and_skip_codes(tmp_path, monkeypatch):
    monkeypatch.setattr(infofinder, "retrieved_on", lambda rel: dt.date(2026, 10, 1))
    district = District(
        district_code="999", name="Test", tier="A", terms={}, zones=(),
        expected_schools={},
    )  # fmt: skip
    bronze = _bronze(
        tmp_path,
        [
            {"SchoolCode": "0100", "Polygons": [_ring(*A), _ring(*A2)]},
            {"SchoolCode": "0200", "Polygons": [_ring(-84.90, 32.40, -84.89, 32.41)]},
            {"SchoolCode": "0300", "Polygons": [_ring(*A)]},
        ],
    )
    # Unpicked near-duplicates stop the build.
    with pytest.raises(RegistryError, match="999 set 1 school 0100"):
        infofinder.extract(district, _source(), bronze, None)
    raws = infofinder.extract(district, _source(entries={"0100": [1]}), bronze, None)
    by = {r.notes["infofinder_school_code"]: r for r in raws}
    assert set(by) == {"0100", "0200"}  # 0300 skipped
    assert by["0100"].notes["entries"] == [1]
    picked = by["0100"].geometry
    assert _area(shapely.symmetric_difference(picked, shapely.box(*A2))) < 1
    # A pick for a school the set does not draw is a registry error.
    with pytest.raises(RegistryError, match=r"\['0999'\]"):
        infofinder.extract(
            district, _source(entries={"0100": [1], "0999": [0]}), bronze, None
        )


def test_set_may_carry_its_own_vintage_and_currency(tmp_path, monkeypatch):
    monkeypatch.setattr(infofinder, "retrieved_on", lambda rel: dt.date(2026, 10, 1))
    district = District(
        district_code="999", name="Test", tier="A", terms={}, zones=(),
        expected_schools={},
    )  # fmt: skip
    bronze = _bronze(tmp_path, [{"SchoolCode": "0200", "Polygons": [_ring(*A)]}])
    (raw,) = infofinder.extract(
        district,
        _source(boundary_vintage="set vintage", currency_status="current_stated"),
        bronze,
        None,
    )
    assert raw.boundary_vintage == "set vintage"
    assert raw.currency_status == "current_stated"
