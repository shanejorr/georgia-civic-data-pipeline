"""Georeference a map without control points by registering its outline.

On a district zone map the zones together tile the district, so the outer
edge of the traced zones is the district boundary as the map draws it.
``register_outline`` fits a transform from map coordinates (pixels or PDF
page units) to EPSG:5070 metres by iterative closest point against the TIGER
district boundary:

1. Start from the bounding-box alignment (scale and offset per axis; image
   rows grow downward, so ``y_down`` flips the vertical axis).
2. Repeat: move the map's edge points with the current transform, pair each
   with its nearest TIGER boundary point, keep the closest ``keep`` share of
   pairs (map generalisation, insets and deliberately different stretches are
   outliers), and solve the affine transform by least squares.
3. Stop when the transform settles.

The result maps map coordinates to longitude/latitude. The reported RMSE is
the root-mean-square distance of the kept pairs after the last fit, in
metres: an honest measure of how well the drawn outline lies on TIGER's
(generalised maps score worse, as they should). A registration whose RMSE
exceeds ``max_rmse_m`` is refused.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import shapely
from scipy.spatial import cKDTree

from src.utils.geo.crs import EQUAL_AREA_CRS, STORAGE_CRS, to_equal_area, transformer

SAMPLE_M = 50.0


@dataclass
class Registration:
    affine: np.ndarray  # 2x3: [X, Y] = A @ [u, v, 1] (EPSG:5070)
    rmse_m: float
    pairs: int
    iterations: int

    def to_lonlat(self, uv: np.ndarray) -> np.ndarray:
        xy = np.column_stack([uv, np.ones(len(uv))]) @ self.affine.T
        lon, lat = transformer(EQUAL_AREA_CRS, STORAGE_CRS).transform(
            xy[:, 0], xy[:, 1]
        )
        return np.column_stack([lon, lat])


def _solve(src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    design = np.column_stack([src, np.ones(len(src))])
    coef, *_ = np.linalg.lstsq(design, dst, rcond=None)
    return coef.T


def register_outline(
    edge_uv: np.ndarray,
    district,
    *,
    y_down: bool,
    keep: float = 0.8,
    max_iter: int = 60,
    max_rmse_m: float = 250.0,
) -> Registration:
    """Fit map coordinates ``edge_uv`` (points on the traced outer edge) to the
    TIGER ``district`` polygon (lon/lat)."""
    target = to_equal_area(shapely.boundary(district))
    tpts = shapely.get_coordinates(shapely.segmentize(target, SAMPLE_M))
    tree = cKDTree(tpts)
    u, v = edge_uv[:, 0], edge_uv[:, 1]
    x0, y0, x1, y1 = (
        tpts[:, 0].min(),
        tpts[:, 1].min(),
        tpts[:, 0].max(),
        tpts[:, 1].max(),
    )
    su = (x1 - x0) / (u.max() - u.min())
    sv = (y1 - y0) / (v.max() - v.min())
    if y_down:
        affine = np.array([[su, 0, x0 - su * u.min()], [0, -sv, y1 + sv * v.min()]])
    else:
        affine = np.array([[su, 0, x0 - su * u.min()], [0, sv, y0 - sv * v.min()]])
    design = np.column_stack([edge_uv, np.ones(len(edge_uv))])
    rmse, n, it = np.inf, 0, 0
    for it in range(1, max_iter + 1):
        moved = design @ affine.T
        d, j = tree.query(moved)
        cut = np.quantile(d, keep)
        sel = d <= cut
        new = _solve(edge_uv[sel], tpts[j[sel]])
        change = np.abs(new - affine).max()
        affine = new
        rmse, n = float(np.sqrt(np.mean(d[sel] ** 2))), int(sel.sum())
        if change < 1e-6 * max(1.0, np.abs(affine).max()):
            break
    moved = design @ affine.T
    d, _ = tree.query(moved)
    d = np.sort(d)[: max(3, int(len(d) * keep))]
    rmse = float(np.sqrt(np.mean(d**2)))
    if rmse > max_rmse_m:
        raise ValueError(
            f"outline registration did not converge: RMSE {rmse:.0f} m > {max_rmse_m} m"
        )
    return Registration(affine=affine, rmse_m=round(rmse, 1), pairs=n, iterations=it)


def outer_edge_points(geom, step: float) -> np.ndarray:
    """Points every ``step`` map units along the exterior rings of ``geom``
    (a union of traced zones in map coordinates), holes excluded."""
    rings = [
        shapely.LineString(p.exterior.coords)
        for p in shapely.get_parts(shapely.make_valid(geom))
        if p.geom_type == "Polygon"
    ]
    return shapely.get_coordinates(shapely.segmentize(shapely.union_all(rings), step))


def register_points(
    points_uv: np.ndarray,
    target_xy: np.ndarray,
    start: Registration,
    *,
    keeps: tuple[float, ...] = (0.6, 0.8),
    max_iter: int = 80,
    max_rmse_m: float = 60.0,
) -> Registration:
    """Refine a registration by iterative closest point between two point sets.

    Used where a map's drawn district outline is too generalised to register it
    well but the map carries the road network (a VersaTrans plot): the map's
    road points (``points_uv``, map units) are fitted to TIGER road points
    (``target_xy``, EPSG:5070 metres) starting from ``start`` (the outline fit).
    Each pass keeps the closest ``keep`` share of pairs; the first, looser pass
    pulls the fit in, the second settles it. The RMSE is that of the kept
    pairs of the last pass.
    """
    tree = cKDTree(target_xy)
    design = np.column_stack([points_uv, np.ones(len(points_uv))])
    affine = start.affine.copy()
    it = 0
    for keep in keeps:
        for it in range(1, max_iter + 1):
            d, j = tree.query(design @ affine.T)
            sel = d <= np.quantile(d, keep)
            new = _solve(points_uv[sel], target_xy[j[sel]])
            change = np.abs(new - affine).max()
            affine = new
            if change < 1e-4:
                break
    d, _ = tree.query(design @ affine.T)
    kept = np.sort(d)[: max(3, int(len(d) * keeps[-1]))]
    rmse = float(np.sqrt(np.mean(kept**2)))
    if rmse > max_rmse_m:
        raise ValueError(
            f"road registration did not converge: RMSE {rmse:.0f} m > {max_rmse_m} m"
        )
    return Registration(
        affine=affine, rmse_m=round(rmse, 1), pairs=len(kept), iterations=it
    )
