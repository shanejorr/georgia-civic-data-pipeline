"""Fill the gaps between parcel-built zones by nearest zone.

A zone built by dissolving parcels by their school attribute (Marietta's
parcel layer) leaves out everything that is not a parcel: streets, rail and
water. Those gaps carry no addresses, so they are assigned to the nearest
zone, meeting midway across a street: points are sampled along every zone's
boundary and the gaps are split by the edges of those points' Voronoi cells.

Parcel layers rarely form a clean coverage (neighbouring parcels meet with
mismatched vertices), so the result is rebuilt from one noded set of lines —
every zone boundary, the district outline and the Voronoi edges inside the
gaps — polygonized into faces; each face is labelled by the zone containing
it (a gap face by its nearest boundary sample) and the faces are dissolved per
zone. Neighbouring zones then share identical edges, and the outline's own
lon/lat coordinates bound the result, so clipping to the district changes
nothing. Only the Voronoi step, which just decides who owns a street, uses a
locally equidistant space (longitude scaled by the cosine of the latitude).
"""

from __future__ import annotations

from collections import defaultdict

import numpy as np
import shapely
from scipy.spatial import cKDTree

SAMPLE_DEG = 1e-4  # about 10 m


def fill_gaps(zones: dict[str, object], container) -> dict[str, object]:
    """``zones`` (name -> lon/lat geometry) grown to tile ``container``."""
    names = sorted(zones)
    geoms = [
        shapely.intersection(shapely.make_valid(zones[n]), container) for n in names
    ]
    gaps = shapely.difference(container, shapely.union_all(geoms))
    k = float(np.cos(np.radians(shapely.centroid(container).y)))

    points, labels = [], []
    for i, g in enumerate(geoms):
        coords = shapely.get_coordinates(
            shapely.segmentize(shapely.boundary(g), SAMPLE_DEG)
        )
        points.append(coords)
        labels.append(np.full(len(coords), i))
    pts = np.vstack(points) * [k, 1.0]
    lab = np.concatenate(labels)
    _, keep = np.unique(np.round(pts, 7), axis=0, return_index=True)
    keep.sort()
    pts, lab = pts[keep], lab[keep]

    lines = [shapely.boundary(g) for g in geoms] + [shapely.boundary(container)]
    if not gaps.is_empty:
        extent = shapely.transform(
            shapely.buffer(container, 0.01), lambda c: c * [k, 1]
        )
        edges = shapely.voronoi_polygons(
            shapely.multipoints(pts), extend_to=extent, only_edges=True
        )
        edges = shapely.transform(edges, lambda c: c / [k, 1])
        lines.append(shapely.intersection(edges, gaps))
    noded = shapely.union_all(np.array(lines, dtype=object))
    faces = shapely.get_parts(shapely.polygonize(shapely.get_parts(noded)))
    inner = shapely.point_on_surface(faces)
    inside = shapely.contains(container, inner)
    faces, inner = faces[inside], inner[inside]

    owner = np.full(len(faces), -1)
    tree = shapely.STRtree(np.array(geoms, dtype=object))
    face_idx, zone_idx = tree.query(inner, predicate="within")
    owner[face_idx] = zone_idx
    free = owner < 0
    if free.any():
        _, nearest = cKDTree(pts).query(shapely.get_coordinates(inner[free]) * [k, 1])
        owner[free] = lab[nearest]

    by_zone: dict[int, list] = defaultdict(list)
    for face, i in zip(faces, owner, strict=True):
        by_zone[int(i)].append(face)
    return {
        n: shapely.coverage_union_all(np.array(by_zone.get(i, []), dtype=object))
        for i, n in enumerate(names)
    }
