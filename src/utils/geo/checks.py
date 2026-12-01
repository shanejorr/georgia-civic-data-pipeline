"""Geometry validity and containment checks shared by the validator and tests.

All measurements are taken in EPSG:5070 (metres) after reprojecting lon/lat
inputs, so tolerances read in metres and square metres.
"""

from __future__ import annotations

import numpy as np
import shapely

from src.utils.geo.crs import area_m2, to_equal_area


def invalid_reasons(geoms: np.ndarray) -> list[tuple[int, str]]:
    """(row, reason) for every geometry that is null, empty, invalid, or not a
    (Multi)Polygon."""
    out: list[tuple[int, str]] = []
    for i, g in enumerate(geoms):
        if g is None:
            out.append((i, "null geometry"))
        elif g.is_empty:
            out.append((i, "empty geometry"))
        elif g.geom_type not in ("Polygon", "MultiPolygon"):
            out.append((i, f"geometry type {g.geom_type}"))
        elif not g.is_valid:
            out.append((i, shapely.is_valid_reason(g)))
    return out


def in_lonlat_range(
    geoms: np.ndarray, bounds=(-180.0, -90.0, 180.0, 90.0)
) -> np.ndarray:
    """Boolean per geometry: its bounding box lies within ``bounds``."""
    b = shapely.bounds(geoms)
    xmin, ymin, xmax, ymax = bounds
    return (b[:, 0] >= xmin) & (b[:, 1] >= ymin) & (b[:, 2] <= xmax) & (b[:, 3] <= ymax)


def outside_area_m2(geoms: np.ndarray, containers: np.ndarray) -> np.ndarray:
    """Area (m²) of each geometry lying outside its row-aligned container.

    The difference is taken in the geometries' own lon/lat coordinates — where
    clipping happened — and only the remainder is projected to measure it.
    Projecting first would bend each long straight edge slightly and report
    centimetre slivers along every clipped boundary as "outside".
    """
    return area_m2(shapely.difference(geoms, containers))


def point_distance_outside_m(points: np.ndarray, polygons: np.ndarray) -> np.ndarray:
    """Distance (m) from each point to its row-aligned polygon; 0 when covered."""
    p = to_equal_area(points)
    g = to_equal_area(polygons)
    return shapely.distance(p, g)


def covers(polygons: np.ndarray, points: np.ndarray) -> np.ndarray:
    """Row-aligned ``polygon.covers(point)`` (a point on the edge passes)."""
    return shapely.covers(polygons, points)
