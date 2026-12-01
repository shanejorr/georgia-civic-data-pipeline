"""Street-list reconstructions: reading the listings' notes (segments between
cross streets, locators, highway halves), same-named streets elsewhere, and
ranged rows that overlap one TIGER side (review findings SZ-05, SZ-09, SZ-10,
SZ-11, SZ-34)."""

from __future__ import annotations

import numpy as np
import pytest
import shapely

from src.etl.education.school_zones._digitize import streets
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    street_formats,
    street_list,
)

LON, LAT = -84.0, 33.0


# ── synthetic TIGER street networks ────────────────────────────────────────
def _street(name, xs, y, first_node, *, addresses=None, prefix="e"):
    """A west-to-east street along latitude ``y`` through longitudes ``xs``:
    edges (with nodes ``first_node...``) and, per edge, a block on each side."""
    edges, geoms, faces, blocks = [], [], {}, {}
    for k in range(len(xs) - 1):
        lo, hi = addresses[k] if addresses else (None, None)
        north, south = f"{prefix}{k}n", f"{prefix}{k}s"
        edges.append(
            {
                "FULLNAME": name,
                "ALTNAMES": [],
                "TFIDL": north,
                "TFIDR": south,
                "LFROMADD": lo,
                "LTOADD": hi,
                "RFROMADD": lo,
                "RTOADD": hi,
                "TNIDF": first_node + k,
                "TNIDT": first_node + k + 1,
            }
        )
        geoms.append(shapely.LineString([(xs[k], y), (xs[k + 1], y)]))
        faces[north], faces[south] = north.upper(), south.upper()
        blocks[north.upper()] = shapely.box(xs[k], y, xs[k + 1], y + 0.004)
        blocks[south.upper()] = shapely.box(xs[k], y - 0.004, xs[k + 1], y)
    return edges, geoms, faces, blocks


def _assign(rows, parts, network=None, **kw):
    edges, geoms, faces, blocks = [], [], {}, {}
    for e, g, f, b in parts:
        edges += e
        geoms += g
        faces |= f
        blocks |= b
    zones, _, stats = streets.assign_blocks(
        rows,
        edges,
        np.array(geoms, dtype=object),
        faces,
        dict.fromkeys(faces),
        blocks,
        ["elementary"],
        split_frontage_m=None,
        network=network,
        **kw,
    )
    return {b: code for code, bl in zones["elementary"].items() for b in bl}, stats


def _main_rd():
    """Main Rd, four edges west to east, crossed by Oak St, Elm St and Pine St
    at its 2nd, 3rd and 4th nodes."""
    xs = [LON + 0.01 * k for k in range(5)]
    part = _street("Main Rd", xs, LAT, 1)
    feats = {n: {("Main Rd", "road")} for n in range(1, 6)}
    for n, cross in ((2, "Oak St"), (3, "Elm St"), (4, "Pine St")):
        feats[n].add((cross, "road"))
    feats[3].add(("Bear Crk", "water"))
    return part, streets.Network(feats, frozenset({5}))


def test_split_road_is_cut_at_the_named_cross_streets():
    part, net = _main_rd()
    rows = [
        streets.Row("Main Rd", {"elementary": "P"}, between=("Oak St", "Elm St")),
        streets.Row("Main Rd", {"elementary": "Q"}, between=("Elm", "Pine St")),
    ]
    got, stats = _assign(rows, [part], net)
    assert got["E1N"] == got["E1S"] == "P"
    assert got["E2N"] == got["E2S"] == "Q"
    assert stats["rows_note_read"] == 2
    # Without the network the notes are not read: the two rows credit neither.
    got, _ = _assign(rows, [part])
    assert got == {}


def test_onward_beyond_and_county_line_notes():
    part, net = _main_rd()
    rows = [
        streets.Row("Main Rd", {"elementary": "P"}, between=("Oak St", "Elm St")),
        # 'Tallapoosa Side from Roy Brown Rd': the street beyond Elm St, away
        # from the P segment.
        streets.Row("Main Rd", {"elementary": "Q"}, between=("Elm St", None)),
    ]
    got, _ = _assign(rows, [part], net)
    assert got["E1N"] == "P" and got["E2N"] == got["E3N"] == "Q"
    rows = [
        streets.Row("Main Rd", {"elementary": "P"}, beyond=("W", "Bridge")),
        streets.Row("Main Rd", {"elementary": "Q"}, between=("Pine St", "Co. line")),
    ]
    got, _ = _assign(rows, [part], net)
    assert got["E0N"] == got["E1N"] == "P"  # west of the creek crossing
    assert got["E3N"] == "Q"  # Pine St to the county-line node


def test_unread_note_on_a_split_street_credits_only_where_the_rest_agrees():
    part, net = _main_rd()
    rows = [
        streets.Row("Main Rd", {"elementary": "P"}, between=("Oak St", "Elm St")),
        # A landmark no feature names: may mean any part of Main Rd.
        streets.Row("Main Rd", {"elementary": "Q"}, between=("Elm St", "the curve")),
    ]
    got, _ = _assign(rows, [part], net)
    assert set(got.values()) == {"P"}


def test_same_named_street_in_another_area_is_left_out():
    """One 'Oak Ln' row; TIGER has two Oak Ln 9 km apart, one among the
    row's school's streets and one among another school's."""
    xs_a = [LON, LON + 0.01]
    xs_b = [LON + 0.1, LON + 0.11]
    oak_a = _street("Oak Ln", xs_a, LAT, 1, prefix="a")
    oak_b = _street("Oak Ln", xs_b, LAT, 10, prefix="b")
    pa = _street("Pa St", xs_a, LAT + 0.008, 20, prefix="p")
    qa = _street("Qa St", xs_b, LAT + 0.008, 30, prefix="q")
    rows = [
        streets.Row("Oak Ln", {"elementary": "P"}),
        streets.Row("Pa St", {"elementary": "P"}),
        streets.Row("Qa St", {"elementary": "Q"}),
    ]
    got, stats = _assign(rows, [oak_a, oak_b, pa, qa], streets.Network({}))
    assert got["A0N"] == got["A0S"] == "P"
    assert got["B0N"] == got["B0S"] == "Q"  # not a P exclave
    assert stats["street_parts_not_credited_elementary"] == 1
    assert stats["streets_partly_not_credited_elementary"] == ["Oak Ln"]


def test_highway_halves_split_at_the_start_of_their_numbering():
    """'Hwy 9 N' and 'Hwy 9 S' rows with the same numbers: each credits only
    its half (numbers rise away from where they start, in town)."""
    ys = [LAT + 0.01 * k for k in range(-2, 3)]
    edges, geoms, faces, blocks = [], [], {}, {}
    numbers = [(501, 999), (1, 499), (1, 499), (501, 999)]
    for k in range(4):
        lo, hi = numbers[k]
        south = k < 2
        a, b = (ys[k + 1], ys[k]) if south else (ys[k], ys[k + 1])
        edges.append(
            {
                "FULLNAME": "State Rte 9",
                "TFIDL": f"w{k}",
                "TFIDR": f"e{k}",
                "LFROMADD": str(lo),
                "LTOADD": str(hi),
                "RFROMADD": str(lo + 1),
                "RTOADD": str(hi + 1),
                "TNIDF": 100 + (k + 1 if south else k),
                "TNIDT": 100 + (k if south else k + 1),
            }
        )
        geoms.append(shapely.LineString([(LON, a), (LON, b)]))
        lo_y, hi_y = sorted((a, b))
        faces[f"w{k}"], faces[f"e{k}"] = f"W{k}", f"E{k}"
        blocks[f"W{k}"] = shapely.box(LON - 0.004, lo_y, LON, hi_y)
        blocks[f"E{k}"] = shapely.box(LON, lo_y, LON + 0.004, hi_y)
    rows = [
        streets.Row("Hwy 9 N", {"elementary": "NORTH"}, low=1, high=999),
        streets.Row("Hwy 9 S", {"elementary": "SOUTH"}, low=1, high=999),
    ]
    assert rows[0].heading == "N" and rows[0].key == "HWY 9"
    got, _ = _assign(rows, [(edges, geoms, faces, blocks)], streets.Network({}))
    assert {got[f"W{k}"] for k in (0, 1)} == {"SOUTH"}
    assert {got[f"W{k}"] for k in (2, 3)} == {"NORTH"}


def test_a_lone_highway_directional_is_a_street_name():
    """Troup's 'N Highway 29' and 'S Highway 29' (both Hogansville ES) name
    one town street each; only a listing naming both halves of one highway
    reads them as halves."""
    assert streets.highway_heading("N HIGHWAY 29") == "N"
    assert streets.highway_heading("Hwy 138 NE") is None
    assert streets.highway_heading("N 3rd Ave") is None
    assert streets.highway_heading("Hwy 411 N (Even)") == "N"


def test_ranged_rows_overlapping_one_side_go_to_the_dominant_school():
    """Troup's Dennis Smith Rd: '#1 to #1056' Rosemont and '#1066 to #1736'
    West Point on a TIGER side numbered 300-1098: Rosemont covers most of it.
    Rockdale-style overlapping rows of two schools that each cover much of the
    side give it to neither."""
    part = _street(
        "Dennis Smith Rd", [LON, LON + 0.01], LAT, 1, addresses=[(300, 1098)]
    )
    rows = [
        streets.Row("Dennis Smith Rd", {"elementary": "RES"}, low=1, high=1056),
        streets.Row("Dennis Smith Rd", {"elementary": "WPE"}, low=1066, high=1736),
    ]
    got, _ = _assign(rows, [part])
    assert got == {"E0N": "RES", "E0S": "RES"}
    rows = [
        streets.Row("Dennis Smith Rd", {"elementary": "A"}, low=280, high=900),
        streets.Row("Dennis Smith Rd", {"elementary": "B"}, low=500, high=1200),
    ]
    got, _ = _assign(rows, [part])
    assert got == {}


# ── note and range parsing ─────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("text", "want"),
    [
        ("from Hwy 136 to McCarter Rd", {"between": ("Hwy 136", "McCarter Rd")}),
        ("Btw.  Hwy 151 and Cordell Rd.", {"between": ("Hwy 151", "Cordell Rd")}),
        ("(Schmitt Rd-Hwy 2A)", {"between": ("Schmitt Rd", "Hwy 2A")}),
        ("North of James St.-Maple", {"between": ("James St", "Maple")}),
        ("(North of Hwy 136)", {"beyond": ("N", "Hwy 136")}),
        ("( E of Railroad tracks )", {"beyond": ("E", "Railroad tracks")}),
        ("(Tallapoosa Side from Roy Brown Rd)", {"between": ("Roy Brown Rd", None)}),
        ("Off Stegall St, Rossville", {"near": ("Stegall St", "Rossville")}),
        ("(Meet @ Ball Park Rd)", {"near": ("Ball Park Rd",)}),
        ("(1845 to 4500)", {"low": 1845, "high": 4500}),
        ("(401 and above)", {"low": 401, "high": 10**6}),
        ("(HOUSE #'S 401-599)", {"low": 401, "high": 599}),
        ("(Odd)", {"parity": "odd"}),
        ("E side, odd numbers  ?", {"note": "E side; odd numbers ?"}),
        ("(GA-120 to Tallapoosa River)", {"between": ("GA-120", "Tallapoosa River")}),
    ],
)
def test_qualifier_reads_listing_notes(text, want):
    got = street_formats.qualifier(text)
    for k, v in want.items():
        assert got.get(k) == v, (text, got)


def test_troup_ranges_read_hyphens_one_sided_and_interleaved_numbers():
    r = street_formats._range
    assert r("#4400-4410") == (4400, 4410, None)
    assert r("#1-18,20,22") == (1, 22, None)
    assert r("All to #923 @Mooty Bridge Road") == (0, 923, None)
    assert r("Kia Pkwy to #1129 @I-85") == (0, 1129, None)
    # 'Road #1066' woven together by the overflowing cell.
    assert r("R #o10a6d6 @ Flat Shoals Church Rd to #1736 @County Line") == (
        1066,
        1736,
        None,
    )
    assert r("Only 1 address in Troup County #99 Rest in Harris County") == (
        99,
        99,
        None,
    )


@pytest.mark.parametrize(
    ("phrase", "name", "score"),
    [
        ("Chick. Ave", "Chickamauga Ave", 2),
        ("North Marbletop", "N Marble Top Rd", 2),
        ("Jones L", "Jones Ln", 2),
        ("GA-120", "State Rte 120", 3),
        ("193", "State Rte 193", 3),
        ("W Hwy 136", "State Rte 136", 3),
        ("Alt 52", "State Rte 52 Alt", 3),
        ("Coggings Rd", "Coggins Rd", 1),
        ("Lookout Mtn", "Lookout Mountain", 3),
        ("Oak St", "Elm St", 0),
        ("Hwy 27", "State Rte 136", 0),
    ],
)
def test_feature_names_match_abbreviations(phrase, name, score):
    assert streets.feature_match(phrase, name) == score


def test_walker_and_haralson_rows_keep_their_notes(tmp_path):
    walker = tmp_path / "walker.csv"
    walker.write_text(
        "ROAD NAME,,,\n"
        "Hwy 27          Kay Conley to Farming Rock Rd.,SRE,SRM,LHS\n"
        "Church St. Off Dewberry Rd.,SCE,RMS,RHS\n"
        "Kensington Rd.    (North of Hwy 136),SRE,SRM,LHS\n"
    )
    codes = {
        "elementary": ["SRE", "SCE"],
        "middle": ["SRM", "RMS"],
        "high": ["LHS", "RHS"],
    }
    rows, _ = street_formats.walker_csv(walker, {"codes": codes})
    assert [r.key for r in rows] == ["HWY 27", "CH ST", "KENSINGTON RD"]
    assert rows[0].between == ("Kay Conley", "Farming Rock Rd")
    assert rows[1].near == ("Dewberry Rd",)
    assert rows[2].beyond == ("N", "Hwy 136")
    haralson = tmp_path / "haralson.csv"
    haralson.write_text(
        "26-27 Street Listing,\n"
        "JACKSONVILLE RD (GA-120 to Tallapoosa River),B-7\n"
        "BOWDON ST- Tallapoosa (Hwy 78 to Hwy 120),T-9\n"
        "BEECH CREEK RD (N. of Bridge B7) (S. of Bridge T11),NOTE\n"
    )
    rows, stats = street_formats.haralson_csv(haralson, {})
    assert stats == {"rows_dropped_unreadable": 0}
    assert rows[0].between == ("GA-120", "Tallapoosa River")
    assert rows[1].street == "BOWDON ST" and rows[1].near == ("Tallapoosa",)
    assert rows[1].between == ("Hwy 78", "Hwy 120")
    assert [(r.schools["elementary"], r.beyond) for r in rows[2:]] == [
        ("B", ("N", "Bridge")),
        ("T", ("S", "Bridge")),
    ]


def test_a_row_town_that_is_not_a_2020_place_becomes_a_locator():
    rows = [
        streets.Row("COLLEGE ST", {"elementary": "RES"}, city="Mountville"),
        streets.Row("JACKSON ST", {"elementary": "EKES"}, city="LaGange"),
        streets.Row("OAK ST", {"elementary": "HGV"}, city="Hogansville"),
    ]
    street_list._place_towns(rows, {"LaGrange", "Hogansville", "West Point"})
    assert (rows[0].city, rows[0].near) == (None, ("Mountville",))
    assert rows[1].city == "LaGrange"
    assert rows[2].city == "Hogansville"
