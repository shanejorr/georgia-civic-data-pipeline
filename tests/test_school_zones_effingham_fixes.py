"""Effingham (651) fixes: a marker declared inside one fill, and the 2026-27
registry entries (the deck's SES Area #3 detail slide, Creekside ES published).

No gold, no network: the images are synthetic; the registry is read from
``sources.yaml`` and ``aliases.yaml``.
"""

from __future__ import annotations

import numpy as np
import pytest
import shapely

from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._registry import (
    RegistryError,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    slide_zones,
)

PURPLE = (228, 198, 214)  # the school's 2026-27 zone
PINK = (244, 215, 217)  # current zone only: leaving it
MARKER = (250, 90, 78)
BOX = [152, 70, 212, 130]  # a round marker beside the line, on the pink side


def _tangent_marker() -> np.ndarray:
    """Purple | drawn line | pink, with a marker in the pink that touches the
    line but does not cross it (Effingham's EES marker 5)."""
    img = np.zeros((200, 300, 3), np.uint8)
    img[:, :148] = PURPLE
    img[:, 148:152] = (250, 250, 250)  # the zone line
    img[:, 152:] = PINK
    rr, cc = np.ogrid[:200, :300]
    img[(rr - 100) ** 2 + (cc - 182) ** 2 <= 30**2] = MARKER
    return img


def _spec(box, zone_fills) -> dict:
    return {
        "fills": {"zone": PURPLE, "current": PINK},
        "zone_fills": zone_fills,  # the default 15 px vote window, as in 651
        "ignore_boxes": [box],
    }


def _marker_area(geom) -> float:
    return shapely.intersection(geom, shapely.Point(182, 100).buffer(29)).area


def test_an_undeclared_tangent_marker_is_split_toward_the_line():
    # The nearest split gives the purple zone the marker's side facing the
    # line, as a guess: the error the declaration fixes.
    zone, guess = slide_zones.trace_zone(
        _tangent_marker(), _spec(BOX, ["zone"]), "t", markers="nearest", guessed=True
    )
    assert _marker_area(zone) > 50
    assert _marker_area(guess) > 50


def test_a_declared_marker_takes_its_fill_and_is_not_a_guess():
    img = _tangent_marker()
    zone, guess = slide_zones.trace_zone(
        img, _spec([*BOX, "current"], ["zone"]), "t", markers="nearest", guessed=True
    )
    assert _marker_area(zone) < 1.0
    assert zone.bounds[2] <= 153
    current, cguess = slide_zones.trace_zone(
        img,
        _spec([*BOX, "current"], ["current"]),
        "t",
        markers="nearest",
        guessed=True,
    )
    disk = shapely.Point(182, 100).buffer(29).area
    assert _marker_area(current) > 0.99 * disk
    assert _marker_area(cguess) < 1.0  # read from the image, not guessed


def test_a_declared_marker_holds_in_hidden_mode_too():
    zone = slide_zones.trace_zone(
        _tangent_marker(), _spec([*BOX, "current"], ["current"]), "t"
    )
    assert _marker_area(zone) > 0.99 * shapely.Point(182, 100).buffer(29).area


def test_a_declared_marker_must_name_a_fill():
    with pytest.raises(RegistryError, match="fifth element"):
        slide_zones.trace_zone(
            _tangent_marker(), _spec([*BOX, "nope"], ["zone"]), "t", markers="nearest"
        )


# --- the 651 registry ---------------------------------------------------------


@pytest.fixture(scope="module")
def effingham():
    return reg.load_sources()["651"]


def test_creekside_is_published_not_held(effingham):
    assert "CREEKSIDE" not in effingham.held_new_schools
    spec = effingham.schools_since_snapshot["0391"]
    assert spec["grades"] == ["pk", "05"]
    lon, lat = spec["point"]
    assert -81.30 < lon < -81.24 and 32.25 < lat < 32.30
    assert reg.load_aliases()["651"]["CREEKSIDE"] == ("0391",)
    assert "withheld" not in effingham.level_notes["elementary"]


def test_deck_carries_the_area_3_detail_slide_and_the_marker_5_fill(effingham):
    deck = next(s for s in effingham.zones if s.id == "deck_2026_27")
    images = deck.params["images"]
    ses3 = [i for i in images if i["slide"] == 30]
    assert [i["zone"] for i in ses3] == ["SPRINGFIELD"]
    assert ses3[0]["fit"] == "axes" and len(ses3[0]["gcps"]) >= 3
    for img in images:
        if img["slide"] == 18:
            declared = [b for b in img["ignore_boxes"] if len(b) == 5]
            assert declared == [[612, 797, 746, 930, "current"]]
