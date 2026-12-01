"""Block rules of the digitized zone builds: a traced map keeps its line
through a block where the line cuts off a wide piece (``snap``), and a street
list divides a block whose listed streets go to two schools (``streets``).
Synthetic blocks near Macon; no gold."""

import numpy as np
import polars as pl
import pytest
import shapely

from src.etl.education.school_zones._digitize import snap, streets
from src.utils.geo.crs import area_m2

# About 2.8 km east-west by 3.3 km north-south.
BIG = shapely.box(-83.63, 32.80, -83.60, 32.83)
SMALL = shapely.box(-83.60, 32.80, -83.59, 32.83)


@pytest.fixture
def two_blocks(monkeypatch):
    geoms = np.array([BIG, SMALL], dtype=object)
    df = pl.DataFrame({"population": [500, 100]})
    monkeypatch.setattr(snap.ref, "blocks", lambda: (df, geoms))
    monkeypatch.setattr(
        snap.ref, "district_block_mask", lambda *a, **k: np.array([True, True])
    )


def _km2(g):
    return area_m2(np.array([g], dtype=object))[0] / 1e6


def test_wide_piece_keeps_the_traced_line(two_blocks):
    pocket = shapely.box(-83.63, 32.80, -83.62, 32.81)  # about 0.9 x 1.1 km
    strip = shapely.box(-83.63, 32.8297, -83.60, 32.83)  # about 33 m wide
    a = shapely.difference(shapely.union(BIG, SMALL), shapely.union(pocket, strip))
    classes = {"A": a, "B": pocket, "C": strip}
    whole, _ = snap.snap_to_blocks(classes, "999", "elementary", split_width_m=None)
    kept, stats = snap.snap_to_blocks(classes, "999", "elementary")
    # Whole blocks: the big block goes to A, the pocket is lost.
    assert _km2(whole["B"]) == 0
    # Keeping the line: the pocket stays B; the thin strip is noise and goes
    # to the block's majority.
    assert _km2(shapely.symmetric_difference(kept["B"], pocket)) < 0.001
    assert _km2(kept["C"]) == 0
    assert stats["blocks_keeping_line"] == 1
    zones = np.array([kept[n] for n in "ABC"], dtype=object)
    assert all(shapely.is_valid(zones))
    assert shapely.coverage_is_valid(zones)
    total = shapely.union_all(zones)
    assert _km2(shapely.symmetric_difference(total, shapely.union(BIG, SMALL))) < 1e-6


def test_street_list_block_divided_between_its_streets():
    block = shapely.box(-83.63, 32.80, -83.62, 32.81)
    north = shapely.LineString([(-83.63, 32.81), (-83.62, 32.81)])
    south = shapely.LineString([(-83.63, 32.80), (-83.62, 32.80)])
    edges = [
        {"FULLNAME": "Arnold Rd", "TFIDL": "", "TFIDR": "F1"},
        {"FULLNAME": "Mill Rd", "TFIDL": "F1", "TFIDR": ""},
    ]
    rows = [
        streets.Row("Arnold Rd", {"elementary": "SRE"}),
        streets.Row("Mill Rd", {"elementary": "RSE"}),
    ]
    args = (
        rows,
        edges,
        np.array([north, south], dtype=object),
        {"F1": "B1"},
        {"F1": None},
        {"B1": block},
        ["elementary"],
    )
    whole_ids, whole, _ = streets.assign_blocks(*args, split_frontage_m=None)
    assert len(whole["elementary"]) == 1  # one school takes the whole block
    ids, built, stats = streets.assign_blocks(*args)
    assert stats["blocks_divided_elementary"] == 1
    assert ids["elementary"] == {}
    sre, rse = built["elementary"]["SRE"], built["elementary"]["RSE"]
    assert sre.contains(shapely.Point(-83.625, 32.809))
    assert rse.contains(shapely.Point(-83.625, 32.801))
    assert _km2(shapely.symmetric_difference(shapely.union(sre, rse), block)) < 1e-6
    assert shapely.coverage_is_valid(np.array([sre, rse], dtype=object))
