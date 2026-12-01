"""Snap digitized zones to 2020 census blocks.

A zone traced from a picture has pixel-staircase edges, a few metres of
georeferencing error, and holes where roads, labels or water covered the
colour fill. Zone lines on such maps almost always follow roads and streams,
which is what census block edges follow too, so each block of the district is
given to the class covering most of it; a block no class touches (water, a
label) goes to the nearest class within ``max_gap_m``. The zones are then the
union of their blocks — gap- and overlap-free, on Census geography.

A block keeps the traced line instead where the map draws a real piece of it
as another zone: a part of the block at least ``split_width_m`` wide (after
closing the small holes roads and labels leave in the fill) goes to that zone
and the rest to the block's majority. Registration error moves a line by tens
of metres, so a thinner piece is noise along a line the block edge already
follows; a wider one is a pocket or a line through a large rural block that
whole-block snapping would move by up to kilometres.

``snap_to_blocks`` also reports the displacement: the area each snapped zone
takes from what the map drew as another zone, and the 2020 population living
in blocks the traced line split (where a second zone held at least
``1 - split_threshold`` of the block). It also counts, per zone, the 2020
residents assigned on thin evidence: in blocks no traced colour touches (given
to the nearest zone within ``max_gap_m``) and in whole blocks whose winning
class covers under half of the block (the rest is road, label or water holes,
or other classes). ``notes`` turns the statistics into one zone's notes.
"""

from __future__ import annotations

import numpy as np
import shapely

from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.utils.geo.crs import area_m2, from_equal_area, to_equal_area

# Holes in a traced fill narrower than twice this (roads, labels) are closed
# before a block's minority piece is measured.
HOLE_M = 25.0
# A kept piece of a split block smaller than this (m²) is dropped.
MIN_PIECE_M2 = 1_000.0
# Grid (degrees) the zone lines of a split result are noded on.
NODE_GRID = 1e-7


def _split_block(block, block_ea, owner: int, candidates: list[int], closed_ea, r):
    """``{class: lon/lat piece}`` for a block the traced line divides, or {}:
    each other class's part of the block at least ``2 r`` wide, the rest to
    ``owner``."""
    pieces: dict[int, object] = {}
    taken = None
    for j in candidates:
        part = shapely.intersection(block_ea, closed_ea[j])
        if part.is_empty:
            continue
        # The part's wide core (an opening), grown back over the part within
        # ``r`` of it: the core's rounded corners return, thin arms stay out.
        core = shapely.buffer(shapely.buffer(part, -r), r)
        if core.is_empty:
            continue
        core = shapely.intersection(part, shapely.buffer(core, r))
        if taken is not None:
            core = shapely.difference(core, taken)
        if core.is_empty or core.area < MIN_PIECE_M2:
            continue
        piece = shapely.intersection(block, from_equal_area(core))
        piece = _polygonal(piece)
        if piece is None or area_m2(np.array([piece], dtype=object))[0] < MIN_PIECE_M2:
            continue
        pieces[j] = piece
        taken = core if taken is None else shapely.union(taken, core)
    if not pieces:
        return {}
    rest = _polygonal(
        shapely.difference(block, shapely.union_all(list(pieces.values())))
    )
    if rest is not None:
        pieces[owner] = rest
    return pieces


def as_coverage(zones: dict[str, object]) -> dict[str, object]:
    """``zones`` rebuilt from one noded set of their boundaries, so every shared
    edge has the same vertices on both sides (a split block's pieces meet
    whole neighbouring blocks at points the neighbours lack). The lines are
    snap-rounded to 1e-7 degrees (about 1 cm; TIGER vertices lie on that grid),
    which also closes the slivers
    between nearly coincident edges; each face goes to the zone containing it
    (or, for a face too thin to hold its own point, the zone covering most of
    it)."""
    names = [n for n, g in zones.items() if not g.is_empty]
    geoms = [zones[n] for n in names]
    lines = shapely.set_precision(
        shapely.union_all([shapely.boundary(g) for g in geoms]), NODE_GRID
    )
    # Rounding can make lines cross between vertices: node them again.
    lines = shapely.union_all(shapely.get_parts(lines))
    faces = shapely.get_parts(shapely.polygonize(shapely.get_parts(lines)))
    reps = shapely.point_on_surface(faces)
    label = np.full(len(faces), -1)
    for i, g in enumerate(geoms):
        shapely.prepare(g)
        hit = (label < 0) & shapely.contains(g, reps)
        label[hit] = i
    for f in np.flatnonzero(label < 0):
        cover = shapely.area(shapely.intersection(faces[f], geoms))
        if cover.max() > 0.01 * shapely.area(faces[f]):
            label[f] = int(cover.argmax())
    parts: list[list] = [list(faces[label == i]) for i in range(len(names))]
    # Polygonize can drop a sliver bounded by a pinched ring: one of a square
    # metre or more goes back to the zone it came from (smaller ones are
    # rounding crumbs, and re-adding them would unmatch the shared edges).
    lost = shapely.get_parts(
        shapely.difference(shapely.union_all(geoms), shapely.union_all(faces))
    )
    lost = [p for p in lost if isinstance(p, shapely.Polygon) and not p.is_empty]
    if lost:
        lost_m2 = area_m2(np.array(lost, dtype=object))
        for piece, m2 in zip(lost, lost_m2, strict=True):
            if m2 >= 1.0:
                cover = shapely.area(shapely.intersection(piece, geoms))
                parts[int(cover.argmax())].append(piece)
    out = dict(zones)
    for i, n in enumerate(names):
        # Snap-rounded again: where two parts of a zone touch, a vertex of one
        # on the other's edge becomes a vertex of both, so the zone stays
        # valid when projected (an unshared touch can cross by a rounding).
        out[n] = (
            shapely.set_precision(shapely.union_all(parts[i]), NODE_GRID)
            if parts[i]
            else shapely.Polygon()
        )
    return out


def _polygonal(geom):
    """The polygon parts of ``geom`` (overlay output can carry lines), or None."""
    parts = [
        p
        for p in shapely.get_parts(geom)
        if isinstance(p, shapely.Polygon) and not p.is_empty
    ]
    return shapely.MultiPolygon(parts) if parts else None


def snap_to_blocks(
    classes: dict[str, object],
    district_code: str,
    level: str,
    *,
    max_gap_m: float = 500.0,
    split_threshold: float = 0.9,
    split_width_m: float | None = 200.0,
) -> tuple[dict[str, object], dict]:
    """``classes`` (name -> traced lon/lat geometry) as unions of 2020 blocks,
    split along the traced line where it cuts a block into pieces at least
    ``split_width_m`` wide (None: whole blocks only)."""
    bdf, bgeoms = ref.blocks()
    mask = ref.district_block_mask(district_code, level, outline=True)
    idx = np.nonzero(mask)[0]
    geoms = bgeoms[idx]
    pop = bdf["population"].to_numpy()[idx]
    names = sorted(classes)
    traced = [shapely.make_valid(classes[n]) for n in names]
    block_area = shapely.area(geoms)
    share = np.zeros((len(idx), len(names)))
    tree = shapely.STRtree(geoms)
    for j, g in enumerate(traced):
        hits = tree.query(g, predicate="intersects")
        if len(hits):
            share[hits, j] = shapely.area(
                shapely.intersection(geoms[hits], g)
            ) / np.where(block_area[hits] > 0, block_area[hits], 1)
    owner = share.argmax(axis=1)
    covered = share.max(axis=1) > 0
    free = np.nonzero(~covered)[0]
    if len(free):
        ea_blocks = to_equal_area(shapely.point_on_surface(geoms[free]))
        ea_traced = to_equal_area(np.array(traced, dtype=object))
        dists = np.column_stack([shapely.distance(ea_blocks, t) for t in ea_traced])
        nearest = dists.argmin(axis=1)
        close = dists.min(axis=1) <= max_gap_m
        owner[free[close]] = nearest[close]
        covered[free[close]] = True
    # Blocks the traced line divides into wide pieces keep the line.
    pieces: dict[int, list] = {j: [] for j in range(len(names))}
    kept_line = np.zeros(len(idx), dtype=bool)
    if split_width_m:
        multi = np.flatnonzero(covered & ((share > 0).sum(axis=1) >= 2))
        if len(multi):
            ea_traced = to_equal_area(np.array(traced, dtype=object))
            closed = [
                shapely.buffer(shapely.buffer(t, HOLE_M), -HOLE_M) for t in ea_traced
            ]
            ea_blocks = to_equal_area(geoms[multi])
            for b, b_ea in zip(multi, ea_blocks, strict=True):
                cands = [
                    j for j in range(len(names)) if j != owner[b] and share[b, j] > 0
                ]
                split = _split_block(
                    geoms[b], b_ea, int(owner[b]), cands, closed, split_width_m / 2
                )
                if split:
                    kept_line[b] = True
                    for j, piece in split.items():
                        pieces[j].append(piece)
    out: dict[str, object] = {}
    moved = 0.0
    for j, n in enumerate(names):
        sel = covered & (owner == j) & ~kept_line
        snapped = (
            shapely.coverage_union_all(geoms[sel]) if sel.any() else shapely.Polygon()
        )
        if pieces[j]:
            snapped = shapely.union_all([snapped, *pieces[j]])
        out[n] = snapped
    if kept_line.any():
        out = as_coverage(out)
    for j, n in enumerate(names):
        snapped = out[n]
        # Displacement: area given to this zone that the map drew as another
        # (filling holes left by roads and labels is not displacement).
        others = shapely.union_all([traced[k] for k in range(len(names)) if k != j])
        moved += float(area_m2(np.array([shapely.intersection(snapped, others)]))[0])
    # A split block: a second zone holds a real share of it (holes left by
    # roads and labels lower every share and are not a split).
    runner_up = (
        np.sort(share, axis=1)[:, -2] if share.shape[1] > 1 else np.zeros(len(idx))
    )
    split = covered & (runner_up >= 1 - split_threshold)
    # Residents assigned on thin evidence, per zone: blocks no class touches
    # (nearest zone) and whole blocks whose winning class covers under half.
    untouched = covered & (share.max(axis=1) == 0)
    under_half = covered & ~untouched & ~kept_line & (share.max(axis=1) < 0.5)
    inferred = {
        n: {
            "untouched": int(pop[untouched & (owner == j)].sum()),
            "under_half": int(pop[under_half & (owner == j)].sum()),
        }
        for j, n in enumerate(names)
    }
    stats = {
        "blocks": int(len(idx)),
        "blocks_unassigned": int((~covered).sum()),
        "blocks_split": int(split.sum()),
        "population_in_split_blocks": int(pop[split].sum()),
        "blocks_keeping_line": int(kept_line.sum()),
        "population_in_blocks_keeping_line": int(pop[kept_line].sum()),
        "population": int(pop.sum()),
        "area_moved_km2": round(moved / 1e6, 3),
        "population_untouched": int(pop[untouched].sum()),
        "population_under_half": int(pop[under_half].sum()),
        "inferred_by_zone": inferred,
    }
    return out, stats


def notes(stats: dict, name: str) -> dict:
    """``snap_to_blocks`` statistics as zone ``name``'s notes: the district
    figures prefixed ``snap_``, plus this zone's residents in untouched blocks
    and in blocks its class covers under half (``snap_zone_population_*``)."""
    out = {f"snap_{k}": v for k, v in stats.items() if k != "inferred_by_zone"}
    zone = (stats.get("inferred_by_zone") or {}).get(name)
    if zone is not None:
        out["snap_zone_population_untouched"] = zone["untouched"]
        out["snap_zone_population_under_half"] = zone["under_half"]
    return out
