"""Unit tests for the slide_zones adapter and its helpers.

No gold, no network: images, roads and base zones are synthetic.
"""

from __future__ import annotations

import numpy as np
import pytest
import shapely

from src.etl.education.school_zones._digitize import raster, roads
from src.etl.education.school_zones.school_attendance_zones._registry import (
    RegistryError,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    slide_zones,
)

GROUND = (240, 238, 234)
PINK = (244, 215, 217)  # current zone only
PURPLE = (228, 198, 214)  # both
LAVENDER = (223, 219, 235)  # new zone only


# --- vote_classes -----------------------------------------------------------


def test_vote_classes_sees_through_roads_and_markers():
    img = np.zeros((200, 300, 3), np.uint8)
    img[:, :] = GROUND
    img[:, 150:] = PURPLE
    img[100:103, :] = (255, 255, 255)  # a road across both fills
    rr, cc = np.ogrid[:200, :300]
    img[(rr - 50) ** 2 + (cc - 200) ** 2 < 30**2] = (250, 90, 78)  # a marker
    labels = raster.vote_classes(img, [GROUND, PURPLE], tolerance=18, window=15)
    assert (labels >= 0).all()  # markers and roads take the nearest class
    assert (labels[:, 5:145] == 0).mean() > 0.99
    assert (labels[:, 155:] == 1).mean() > 0.99


def _boundary_marker():
    img = np.zeros((200, 300, 3), np.uint8)
    img[:, :150] = GROUND
    img[:, 150:] = PURPLE
    rr, cc = np.ogrid[:200, :300]
    marker = (rr - 100) ** 2 + (cc - 150) ** 2 < 30**2  # on the boundary
    img[marker] = (250, 90, 78)
    return img, marker


def test_vote_classes_leaves_a_boundary_marker_hidden():
    img, marker = _boundary_marker()
    labels = raster.vote_classes(img, [GROUND, PURPLE], tolerance=18, window=15)
    assert (labels[marker] == -1).mean() > 0.6  # its rim votes with its sides


def test_vote_classes_splits_a_boundary_marker_by_nearest_side():
    img, marker = _boundary_marker()
    labels = raster.vote_classes(
        img, [GROUND, PURPLE], tolerance=18, window=15, straddle="nearest"
    )
    assert (labels[marker] >= 0).all()
    assert (labels[:, 120:145][marker[:, 120:145]] == 0).all()
    assert (labels[:, 155:180][marker[:, 155:180]] == 1).all()
    # A blob larger than max_blob is basemap, not a marker: it stays hidden,
    # unless declared by an ignore box.
    big = raster.vote_classes(
        img, [GROUND, PURPLE], tolerance=18, window=15, straddle="nearest", max_blob=100
    )
    assert (big[marker] == -1).mean() > 0.6
    declared = raster.vote_classes(
        img,
        [GROUND, PURPLE],
        tolerance=18,
        window=15,
        straddle="nearest",
        max_blob=100,
        ignore=marker,
    )
    assert (declared[marker] >= 0).all()


def test_vote_classes_splits_a_long_drawn_line_whatever_its_size():
    # A 6 px line between two fills, far larger than max_blob: its pixels go
    # to the nearer side; a large unclassified area stays hidden.
    img = np.zeros((300, 400, 3), np.uint8)
    img[:, :200] = PURPLE
    img[:, 200:] = LAVENDER
    img[:, 197:203] = (60, 60, 200)  # the line
    img[100:200, 150:250] = (60, 60, 200)  # a big area across both fills
    labels = raster.vote_classes(
        img,
        [PURPLE, LAVENDER],
        tolerance=18,
        window=5,
        straddle="nearest",
        max_blob=100,
        line_px=4,
    )
    assert (labels[:80, 190:210] >= 0).all()
    assert (labels[220:, 190:210] >= 0).all()
    assert (labels[120:180, 170:230] == -1).all()


def test_trace_zone_a_line_between_two_fills_of_the_zone_is_inside_it():
    img = np.zeros((300, 400, 3), np.uint8)
    img[:, :] = GROUND
    img[50:250, 50:200] = PURPLE  # both
    img[50:250, 200:350] = LAVENDER  # new only
    img[40:260, 197:203] = (60, 60, 200)  # the current zone's outline
    spec = {
        "fills": {"ground": GROUND, "both": PURPLE, "new": LAVENDER},
        "zone_fills": ["both", "new"],
        "window": 5,
    }
    zone, guess = slide_zones.trace_zone(
        img, spec, "test", markers="nearest", guessed=True
    )
    assert zone.geom_type == "Polygon"
    assert zone.area == pytest.approx(200 * 300, rel=0.03)
    # Only the line is a guess, not the visible fills.
    assert guess.area < 12 * 220


# --- trace_zone ---------------------------------------------------------------


def test_trace_zone_unions_fills_and_drops_specks():
    img = np.zeros((300, 300, 3), np.uint8)
    img[:, :] = GROUND
    img[50:250, 50:150] = PURPLE  # both
    img[50:250, 150:250] = LAVENDER  # new only
    img[10:20, 280:290] = LAVENDER  # a speck
    spec = {
        "fills": {"ground": GROUND, "current": PINK, "both": PURPLE, "new": LAVENDER},
        "zone_fills": ["both", "new"],
        "min_share_of_zone": 0.05,
    }
    zone = slide_zones.trace_zone(img, spec, "test")
    assert zone.geom_type == "Polygon"
    assert zone.area == pytest.approx(200 * 200, rel=0.05)


def test_trace_zone_rejects_unknown_fill_names():
    img = np.zeros((50, 50, 3), np.uint8)
    spec = {"fills": {"ground": GROUND}, "zone_fills": ["both"]}
    with pytest.raises(RegistryError, match="not fills"):
        slide_zones.trace_zone(img, spec, "test")


# --- roads: search and refine -------------------------------------------------


def _road_scene():
    """TIGER-like road points (Web Mercator) and a screenshot of them drawn
    with a known north-up, horizontally stretched placement."""
    rng = np.random.default_rng(7)
    x0, y0 = -9_050_000.0, 3_805_000.0
    lines = [
        shapely.LineString([(x0, y0), (x0 + 12000, y0 + 9000)]),
        shapely.LineString([(x0 + 2000, y0 + 11000), (x0 + 9000, y0 - 1000)]),
        shapely.LineString([(x0 - 1000, y0 + 4000), (x0 + 13000, y0 + 5000)]),
        shapely.LineString(
            [(x0 + 6000, y0 + 12000), (x0 + 6500, y0 + 6000), (x0 + 11000, y0)]
        ),
    ]
    for _ in range(25):  # local streets
        cx, cy = x0 + rng.uniform(0, 12000), y0 + rng.uniform(0, 10000)
        a = rng.uniform(0, np.pi)
        lines.append(
            shapely.LineString([(cx, cy), (cx + 700 * np.cos(a), cy + 700 * np.sin(a))])
        )
    pts = shapely.get_coordinates(shapely.segmentize(np.array(lines), 10.0))
    sx, sy = 13.2, 12.0  # Web Mercator metres per pixel (stretched 1.1)
    tx, ty = x0 - 500.0, y0 + 11000.0
    affine = np.array([[sx, 0.0, tx], [0.0, -sy, ty]])
    h, w = 1000, 1050
    img = np.zeros((h, w, 3), np.uint8)
    img[:, :] = (236, 236, 230)
    inv = np.linalg.inv(np.vstack([affine, [0, 0, 1]]))
    uv = (np.column_stack([pts, np.ones(len(pts))]) @ inv.T)[:, :2]
    inside = (uv[:, 0] >= 1) & (uv[:, 0] < w - 1) & (uv[:, 1] >= 1) & (uv[:, 1] < h - 1)
    for u, v in uv[inside].astype(int):
        img[v - 1 : v + 2, u - 1 : u + 2] = (255, 255, 255)
    return pts, img, affine


def _gcps(truth, uvs):
    inv = roads.transformer(roads.WEB_MERCATOR, roads.LONLAT)
    out = []
    for u, v in uvs:
        x, y = truth @ np.array([u, v, 1.0])
        out.append([[u, v], list(inv.transform(x, y))])
    return out


def test_control_points_fit_a_stretched_screenshot_exactly():
    _, _, truth = _road_scene()
    gcps = _gcps(truth, [(100, 120), (900, 150), (180, 880)])
    affine, resid = roads.fit_control_points(gcps, fit="axes")
    assert np.abs(affine - truth).max() < 1e-3
    assert resid.max() < 0.01
    _, resid = roads.fit_control_points(gcps)  # one scale cannot
    assert resid.max() > 50.0
    with pytest.raises(ValueError, match="three or more"):
        roads.fit_control_points(gcps[:2], fit="axes")


def test_road_refine_recovers_the_stretch_a_similarity_misses():
    pts, img, truth = _road_scene()
    gcps = _gcps(truth, [(300, 300), (700, 320), (500, 700)])
    start, resid = roads.fit_control_points(gcps)  # one scale: no stretch
    assert resid.max() > 50.0
    fit = roads.refine(roads.road_pixels(img, min_px=20), pts, start)
    corners = np.array([[0.0, 0.0, 1.0], [1050.0, 1000.0, 1.0]])
    err = np.abs(corners @ fit.affine.T - corners @ truth.T).max()
    assert err < 30.0  # Web Mercator metres at the image corners
    assert fit.rmse_m < 10.0
    assert roads.control_residuals(fit.affine, gcps).max() < 30.0


# --- assemble -----------------------------------------------------------------


def _base():
    return {
        "A": shapely.box(0, 0, 2000, 2000),
        "B": shapely.box(2000, 0, 4000, 2000),
    }


def _image(zone, traced, frame=None, **kw):
    return {
        "zone": zone,
        "traced": traced,
        "frame": frame if frame is not None else shapely.box(-500, -500, 4500, 2500),
        **kw,
    }


def test_assemble_moves_a_real_gain_and_ignores_a_drawing_sliver():
    # B's new zone takes a 600 m strip of A and differs from the base line by
    # 30 m along the south edge of A (a drawing difference, not a change).
    traced_b = shapely.union(
        shapely.box(1400, 1000, 4000, 2000), shapely.box(2000, 0, 4000, 1000)
    )
    traced_b = shapely.union(traced_b, shapely.box(1000, -30, 2000, 0))
    zones, report = slide_zones.assemble(_base(), [_image("B", traced_b)])
    assert zones["B"].area == pytest.approx(2000 * 2000 + 600 * 1000, rel=1e-6)
    assert zones["A"].area == pytest.approx(2000 * 2000 - 600 * 1000, rel=1e-6)
    assert report["images"][0]["gain_km2"] == pytest.approx(0.6, abs=1e-3)
    # Every base line the deck agrees with stands exactly.
    assert shapely.equals(
        shapely.intersection(zones["A"], shapely.box(0, 0, 1400, 2000)),
        shapely.box(0, 0, 1400, 2000),
    )


def test_assemble_new_school_takes_its_whole_zone():
    zones, _ = slide_zones.assemble(
        _base(), [_image("C", shapely.box(1500, 500, 2500, 1500))]
    )
    assert zones["C"].area == pytest.approx(1e6)
    assert zones["A"].area == pytest.approx(4e6 - 0.5e6)
    assert zones["B"].area == pytest.approx(4e6 - 0.5e6)


def test_assemble_routes_an_unclaimed_loss():
    base = _base() | {"M": shapely.box(0, 2000, 4000, 3000)}
    # A's full map drops its north-west 500 m; no map gains it; it goes to M.
    traced_a = shapely.box(0, 0, 2000, 1500)
    zones, report = slide_zones.assemble(
        base,
        [
            _image(
                "A",
                traced_a,
                frame=shapely.box(-10, -10, 2010, 2010),
                mode="full",
                loss_to="M",
            )
        ],
    )
    assert zones["A"].area == pytest.approx(2000 * 1500)
    assert zones["M"].area == pytest.approx(4000 * 1000 + 2000 * 500)
    assert report["images"][0]["unclaimed_to"] == ["M"]


def test_assemble_gain_only_images_never_shrink_their_school():
    traced_a = shapely.box(0, 0, 2000, 1500)  # a partial view of A
    zones, _ = slide_zones.assemble(_base(), [_image("A", traced_a)])
    assert zones["A"].area == pytest.approx(4e6)


def test_assemble_maps_claiming_each_other_leave_the_base_and_never_overlap():
    # Each map claims a strip of the other's base zone that the other's own
    # map still draws as its own: both moves are disputed, the base line
    # stands and no overlap is ever returned.
    zones, _ = slide_zones.assemble(
        _base(),
        [
            _image("A", shapely.box(0, 0, 2600, 2000)),
            _image("B", shapely.box(1800, 0, 4000, 2000)),
        ],
    )
    names = sorted(zones)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            assert shapely.intersection(zones[a], zones[b]).area < 1.0
    assert zones["A"].area == pytest.approx(4e6)
    assert zones["B"].area == pytest.approx(4e6)


def test_assemble_drops_a_gain_the_losing_school_still_draws():
    # B's map takes a 600 m strip of A, but A's own map still draws the west
    # 400 m of it as A's new zone: only the east 200 m moves.
    zones, report = slide_zones.assemble(
        _base(),
        [
            _image("A", shapely.box(0, 0, 1800, 2000)),
            _image("B", shapely.box(1400, 0, 4000, 2000)),
        ],
    )
    assert zones["B"].area == pytest.approx(4e6 + 200 * 2000, rel=1e-6)
    assert report["images"][1]["disputed_km2"] == pytest.approx(0.8, abs=1e-3)


def test_assemble_a_guess_yields_to_a_map_that_shows_the_area():
    # B's gain [1400, 2000] is partly a split marker ([1400, 1700]); C's map
    # shows [1400, 1700] as C's, so B's guess there is overruled and C takes it.
    base = _base()
    zones, report = slide_zones.assemble(
        base,
        [
            _image(
                "B",
                shapely.box(1400, 0, 4000, 2000),
                guessed=shapely.box(1400, 0, 1700, 2000),
            ),
            _image("C", shapely.box(1300, 0, 1700, 2000)),
        ],
    )
    assert report["images"][0]["overruled_km2"] == pytest.approx(0.6, abs=1e-3)
    assert report["images"][0]["guessed_km2"] == pytest.approx(0.0, abs=1e-3)
    assert zones["C"].area == pytest.approx(400 * 2000, rel=1e-6)
    assert zones["B"].area == pytest.approx(4e6 + 300 * 2000, rel=1e-6)


def test_assemble_two_guesses_leave_the_base():
    # B and C both guess [1500, 1700] (neither map shows it): both are dropped
    # there and A keeps it; each keeps what its map shows.
    zones, report = slide_zones.assemble(
        _base(),
        [
            _image(
                "B",
                shapely.box(1500, 0, 4000, 2000),
                guessed=shapely.box(1500, 0, 1700, 2000),
            ),
            _image(
                "C",
                shapely.box(1300, 0, 1700, 2000),
                guessed=shapely.box(1500, 0, 1700, 2000),
            ),
        ],
    )
    assert zones["C"].area == pytest.approx(200 * 2000, rel=1e-6)
    assert zones["A"].area == pytest.approx(4e6 - 200 * 2000 - 300 * 2000, rel=1e-6)
    assert report["images"][0]["overruled_km2"] == pytest.approx(0.4, abs=1e-3)


def test_assemble_a_guess_stands_where_no_other_map_draws():
    zones, report = slide_zones.assemble(
        _base(),
        [
            _image(
                "B",
                shapely.box(1400, 0, 4000, 2000),
                guessed=shapely.box(1400, 0, 1700, 2000),
            )
        ],
    )
    assert zones["B"].area == pytest.approx(4e6 + 600 * 2000, rel=1e-6)
    assert report["images"][0]["guessed_km2"] == pytest.approx(0.6, abs=1e-3)


def test_assemble_conflicting_gains_stop_the_build():
    # Two new schools' maps both show the same 0.4 km2 as their own.
    with pytest.raises(RegistryError, match="same area to different schools"):
        slide_zones.assemble(
            _base(),
            [
                _image("C", shapely.box(1000, 0, 1600, 2000)),
                _image("D", shapely.box(1400, 0, 2200, 2000)),
            ],
        )


def test_assemble_gain_from_takes_only_from_the_named_zones():
    base = _base() | {"M": shapely.box(0, 2000, 4000, 3000)}
    # B's map draws its zone 300 m into both A and M; only A's part moves.
    traced_b = shapely.union(
        shapely.box(1700, 0, 4000, 2000), shapely.box(2000, 1700, 4000, 2300)
    )
    zones, _ = slide_zones.assemble(base, [_image("B", traced_b, gain_from=["A"])])
    assert zones["B"].area == pytest.approx(4e6 + 300 * 2000, rel=1e-6)
    assert zones["M"].area == pytest.approx(4000 * 1000, rel=1e-6)
    with pytest.raises(RegistryError, match="gain_from"):
        slide_zones.assemble(base, [_image("B", traced_b, gain_from=["Z"])])


def test_assemble_a_shared_edge_does_not_touch_a_zone():
    # B gains from A only; M only shares an edge with the gain.
    base = _base() | {"M": shapely.box(0, 2000, 4000, 3000)}
    _, report = slide_zones.assemble(
        base, [_image("B", shapely.box(1400, 0, 4000, 2000))]
    )
    assert report["touched"] == {"A": [0], "B": [0]}


def test_assemble_makes_an_overlapping_base_a_coverage():
    # Per-school maps overlap by 2 m along their shared line; no image changes
    # anything, and the result still has no overlap.
    base = {"A": shapely.box(0, 0, 2002, 2000), "B": shapely.box(2000, 0, 4000, 2000)}
    zones, _ = slide_zones.assemble(base, [])
    assert shapely.intersection(zones["A"], zones["B"]).area < 1e-6
    assert zones["A"].area + zones["B"].area == pytest.approx(8e6)


def test_to_lonlat_drops_zero_area_crumbs():
    # A ring whose two vertices nearly meet: valid in metres, pinched after
    # reprojection.
    x0, y0 = 1_380_000.0, 1_130_000.0
    ring = [
        (x0, y0),
        (x0 + 2000, y0),
        (x0 + 2000, y0 + 1000),
        (x0 + 1000, y0 + 1000),
        (x0 + 1000.0000001, y0 + 1000.0000001),
        (x0 + 1000, y0 + 2000),
        (x0, y0 + 2000),
    ]
    out = slide_zones._to_lonlat(shapely.Polygon(ring))
    assert out.is_valid
    for part in shapely.get_parts(out):
        assert slide_zones.to_equal_area(part).area >= 1.0


def test_assemble_gives_a_cut_off_piece_to_the_school_around_it():
    # B's map shows two new areas in A separated by a 100 m line it draws but
    # does not fill: the line's piece of A is cut off and surrounded by B.
    traced_b = shapely.union(
        shapely.box(2000, 0, 4000, 2000),
        shapely.union(
            shapely.box(1000, 0, 1450, 2000), shapely.box(1550, 0, 2000, 2000)
        ),
    )
    zones, report = slide_zones.assemble(_base(), [_image("B", traced_b)])
    assert zones["A"].geom_type == "Polygon"
    assert zones["B"].area == pytest.approx(4e6 + 1000 * 2000, rel=1e-6)
    assert report["enclaves_absorbed"] == [{"from": "A", "to": "B", "km2": 0.2}]


def test_assemble_keeps_a_cut_off_piece_its_own_map_still_shows():
    traced_b = shapely.union(
        shapely.box(2000, 0, 4000, 2000),
        shapely.union(
            shapely.box(1000, 0, 1450, 2000), shapely.box(1550, 0, 2000, 2000)
        ),
    )
    zones, report = slide_zones.assemble(
        _base(),
        [
            _image("B", traced_b),
            _image(
                "A",
                shapely.union(
                    shapely.box(0, 0, 1000, 2000), shapely.box(1450, 0, 1550, 2000)
                ),
            ),
        ],
    )
    assert report["enclaves_absorbed"] == []
    assert zones["A"].area == pytest.approx(1000 * 2000 + 100 * 2000, rel=1e-6)


def test_absorb_slivers_keeps_a_part_with_no_neighbour():
    zones = {
        "A": shapely.MultiPolygon(
            [shapely.box(0, 0, 2000, 2000), shapely.box(5000, 0, 5030, 300)]
        ),
        "B": shapely.box(2000, 0, 4000, 2000),
    }
    out, moved = slide_zones._absorb_slivers(zones, 80.0)
    assert moved == 0
    assert out["A"].area == pytest.approx(4e6 + 30 * 300)


def test_assemble_returns_polygons_only():
    base = _base()
    # A gain whose edge runs along the base line leaves a zero-width sliver.
    traced_b = shapely.box(1000, 0, 4000, 2000)
    zones, _ = slide_zones.assemble(base, [_image("B", traced_b)])
    for g in zones.values():
        assert g.geom_type in ("Polygon", "MultiPolygon")


def test_assemble_hands_detached_slivers_to_the_neighbour():
    base = _base()
    # B's map claims a 30 m wide island deep inside A: too thin to be a change,
    # and a real 600 m gain; the island never reaches the result.
    traced_b = shapely.union(
        shapely.box(1400, 0, 4000, 2000), shapely.box(500, 1000, 530, 1300)
    )
    zones, report = slide_zones.assemble(base, [_image("B", traced_b)])
    assert zones["A"].geom_type == "Polygon"
    assert zones["B"].geom_type == "Polygon"
    assert zones["A"].area == pytest.approx(4e6 - 0.6 * 2000 * 1000 / 1, rel=1e-6)


def test_within_clips_a_gain_to_its_area():
    geom = shapely.box(-81.5, 32.0, -81.3, 32.2)
    clipped = slide_zones._within(geom, [-81.45, 32.05, -81.4, 32.1])
    assert clipped.bounds == pytest.approx((-81.45, 32.05, -81.4, 32.1))
    assert slide_zones._within(geom, None) is geom


def test_place_by_current_zone_fits_the_base_zone():
    """A screenshot of a school's current zone is placed by fitting its edge
    to the same school's zone in the base layer, from rough control points."""
    from PIL import Image, ImageDraw

    inv = roads.transformer(roads.WEB_MERCATOR, roads.LONLAT)
    truth = np.array([[12.0, 0.0, -9_050_000.0], [0.0, -11.0, 3_805_000.0]])
    # An irregular zone (a notch and a diagonal edge, as real zones have).
    ring = [
        (150, 100),
        (650, 100),
        (650, 300),
        (520, 300),
        (520, 380),
        (600, 500),
        (150, 500),
        (230, 300),
    ]
    pic = Image.new("RGB", (800, 600), GROUND)
    ImageDraw.Draw(pic).polygon(ring, fill=PURPLE)
    ImageDraw.Draw(pic).rectangle([300, 200, 380, 260], fill=PINK)  # current only
    img = np.asarray(pic)

    def ll(u, v):
        return list(inv.transform(*(truth @ np.array([u, v, 1.0]))))

    zone = shapely.Polygon([ll(u, v) for u, v in ring])
    spec = {
        "zone": "A",
        "fills": {"ground": GROUND, "both": PURPLE, "current": PINK},
        "zone_fills": ["both"],
        "current_fills": ["both", "current"],
        # Rough points, 10-15 px off.
        "gcps": [
            [[160, 110], ll(150, 100)],
            [[662, 92], ll(650, 100)],
            [[590, 512], ll(600, 500)],
        ],
        "fit": "axes",
        "refine": "current_zone",
        "max_gcp_residual_m": 1000,
        "max_gcp_shift_m": 1000,
    }
    placement = slide_zones.place(img, spec, None, "test", {"A": zone})
    corners = np.array([[150.0, 100.0, 1.0], [650.0, 500.0, 1.0]])
    err = np.abs(corners @ placement.affine.T - corners @ truth.T).max()
    assert err < 24.0  # Web Mercator metres: within two pixels (raster edges)
    with pytest.raises(RegistryError, match="no base zone"):
        slide_zones.place(img, spec, None, "test", {})
