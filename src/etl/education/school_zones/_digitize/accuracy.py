"""Positional accuracy of a digitized zone set, measured against TIGER.

A traced zone set's outer edge should follow the district line, so the
distance from points sampled along that edge to the TIGER district boundary
is an independent check of the whole digitization (georeferencing, pixel
staircase and tracing together), measured before snapping. Points farther
than ``window_m`` from the TIGER line are ignored, and the RMS is taken over
the closest 80% of the rest (a trimmed RMS), so shorelines and masked edges
where a map's fill stops short of the legal line on purpose do not count.
"""

from __future__ import annotations

import numpy as np
import shapely

from src.utils.geo.crs import to_equal_area

SAMPLE_M = 25.0
TRIM = 0.8


def outline_rmse(
    traced_union, container, *, window_m: float = 1000.0, close_m: float = 50.0
) -> float | None:
    """RMS distance (m) of the traced outer edge from the TIGER line.

    Thin gaps between traced classes (a map's border lines, road casings) are
    closed first (a buffer out and back by ``close_m``) and only exterior
    rings are kept, so the edge measured is the outer one.
    """
    closed = (
        to_equal_area(shapely.make_valid(traced_union)).buffer(close_m).buffer(-close_m)
    )
    exteriors = [shapely.Polygon(p.exterior) for p in shapely.get_parts(closed)]
    edge = shapely.boundary(shapely.union_all(exteriors))
    line = to_equal_area(shapely.boundary(container))
    pts = shapely.points(shapely.get_coordinates(shapely.segmentize(edge, SAMPLE_M)))
    if len(pts) == 0:
        return None
    d = shapely.distance(pts, line)
    d = np.sort(d[d <= window_m])
    if len(d) < 20:
        return None
    # Trimmed: the closest 80% of samples. Stretches where a map's fill stops
    # at a shoreline or a mask rather than the legal line are not error.
    d = d[: max(20, int(len(d) * TRIM))]
    return round(float(np.sqrt(np.mean(d**2))), 1)
