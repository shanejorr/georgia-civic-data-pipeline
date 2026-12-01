"""Place a web-map screenshot by control points and its basemap roads.

A zone map pasted into a slide deck is a screenshot of a street basemap with
no coordinates, scale, legend or whole-district outline. It is placed in Web
Mercator (EPSG:3857), where a north-up basemap differs from the world only by
scale and offset per axis (a pasted screenshot is rarely at its true aspect
ratio), in two steps:

1. ``fit_control_points``: road junctions read off the image (pixel column and
   row) and located on TIGER/Line 2020 EDGES by their street names give a
   north-up similarity (three or more points: one scale) or, for a stretched
   screenshot, a north-up fit with a scale per axis (``axes``, three or more).
2. ``refine`` (optional, for sharp images): affine iterative closest point
   from that fit to the TIGER road points, the image's light road lines found
   by local contrast (``road_pixels``), keeping the closest share of pairs
   (road pixels include label halos and the basemap draws roads TIGER lacks).
   A small, faint screenshot gives too few true road pixels for this; its
   control-point fit stands.

A global search over scale, stretch and offset was tried and dropped: on
screenshots dominated by zone fills and labels it locked onto wrong scales.

``Placement.rmse_m`` is in ground metres (Web Mercator metres times the cosine
of the latitude): the road fit's trimmed RMS when refined, else the control
points' residual RMS, never less than one image pixel.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely
from scipy import ndimage
from scipy.spatial import cKDTree

from src.utils.geo.crs import transformer

WEB_MERCATOR = "EPSG:3857"
LONLAT = "EPSG:4326"
ROAD_CLASSES = ("S1100", "S1200", "S1400")  # primary, secondary, local roads


@dataclass
class Placement:
    affine: np.ndarray  # 2x3: [X, Y] = A @ [u, v, 1] (EPSG:3857)
    rmse_m: float  # trimmed road-fit RMS, ground metres
    within_10m: float | None  # share of road pixels within 10 m of a TIGER road
    pairs: int

    def to_lonlat(self, uv: np.ndarray) -> np.ndarray:
        uv = np.asarray(uv, dtype=float)
        xy = np.column_stack([uv, np.ones(len(uv))]) @ self.affine.T
        lon, lat = transformer(WEB_MERCATOR, LONLAT).transform(xy[:, 0], xy[:, 1])
        return np.column_stack([lon, lat])


def road_pixels(rgb: np.ndarray, *, lift: float = 5.0, min_px: int = 60) -> np.ndarray:
    """(n, 2) pixel centres (column, row) of the basemap's road lines.

    A road is brighter than its surroundings (a white or pale street on a grey
    or tinted ground) or drawn yellow/orange (a highway); specks smaller than
    ``min_px`` pixels are dropped.
    """
    rgb = rgb.astype(float)
    gray = rgb.mean(axis=2)
    ground = ndimage.median_filter(gray, size=15)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    road = ((gray - ground) > lift) | ((r - b > 35) & (g - b > 20) & (r > 200))
    lab, _ = ndimage.label(road, structure=np.ones((3, 3), bool))
    sizes = np.bincount(lab.ravel())
    keep = (sizes[lab] > min_px) & (lab > 0)
    rows, cols = np.nonzero(keep)
    return np.column_stack([cols + 0.5, rows + 0.5])


def tiger_road_points(
    paths: list[Path], classes: tuple[str, ...] = ROAD_CLASSES, step_m: float = 10.0
) -> np.ndarray:
    """TIGER EDGES road lines of ``classes`` as Web Mercator points every
    ``step_m`` (Web Mercator) metres."""
    from pyogrio import raw

    geoms = []
    for p in paths:
        meta, _, geom, fields = raw.read(p, columns=["MTFCC"])
        mtfcc = dict(zip(list(meta["fields"]), fields, strict=True))["MTFCC"]
        geoms += [
            g
            for g, m in zip(shapely.from_wkb(geom), mtfcc, strict=True)
            if m in classes
        ]
    tr = transformer(LONLAT, WEB_MERCATOR)

    def _wm(c: np.ndarray) -> np.ndarray:
        x, y = tr.transform(c[:, 0], c[:, 1])
        return np.column_stack([x, y])

    wm = shapely.transform(np.array(geoms, dtype=object), _wm)
    return shapely.get_coordinates(shapely.segmentize(wm, step_m))


def _ground(lat: float) -> float:
    """Ground metres per Web Mercator metre at ``lat``."""
    return float(np.cos(np.radians(lat)))


def fit_control_points(
    gcps: list, *, fit: str = "similarity"
) -> tuple[np.ndarray, np.ndarray]:
    """North-up placement from ``gcps`` ([[u, v], [lon, lat]] pairs).

    ``similarity``: X = s*u + tx, Y = -s*v + ty; ``axes``: X = sx*u + tx,
    Y = -sy*v + ty (a pasted screenshot is rarely at its true aspect). Either
    takes three or more points. Returns the 2x3 Web Mercator affine and each
    point's residual in ground metres.
    """
    uv = np.array([g[0] for g in gcps], dtype=float)
    lonlat = np.array([g[1] for g in gcps], dtype=float)
    x, y = transformer(LONLAT, WEB_MERCATOR).transform(lonlat[:, 0], lonlat[:, 1])
    n = len(uv)
    if n < 3:
        raise ValueError(f"a {fit} fit needs three or more control points")
    if fit == "similarity":
        a = np.zeros((2 * n, 3))
        a[0::2, 0], a[0::2, 1] = uv[:, 0], 1.0
        a[1::2, 0], a[1::2, 2] = -uv[:, 1], 1.0
        (sc, tx, ty), *_ = np.linalg.lstsq(
            a, np.ravel(np.column_stack([x, y])), rcond=None
        )
        affine = np.array([[sc, 0.0, tx], [0.0, -sc, ty]])
    elif fit == "axes":
        (sx, tx), *_ = np.linalg.lstsq(
            np.column_stack([uv[:, 0], np.ones(n)]), x, rcond=None
        )
        (sy, ty), *_ = np.linalg.lstsq(
            np.column_stack([-uv[:, 1], np.ones(n)]), y, rcond=None
        )
        affine = np.array([[sx, 0.0, tx], [0.0, -sy, ty]])
    else:
        raise ValueError(f"fit {fit!r} is not similarity or axes")
    return affine, control_residuals(affine, gcps)


def control_residuals(affine: np.ndarray, gcps: list) -> np.ndarray:
    """Each control point's distance, in ground metres, from where ``affine``
    puts its pixel."""
    uv = np.array([g[0] for g in gcps], dtype=float)
    lonlat = np.array([g[1] for g in gcps], dtype=float)
    x, y = transformer(LONLAT, WEB_MERCATOR).transform(lonlat[:, 0], lonlat[:, 1])
    moved = np.column_stack([uv, np.ones(len(uv))]) @ np.asarray(affine).T
    k = _ground(float(lonlat[:, 1].mean()))
    return np.hypot(moved[:, 0] - x, moved[:, 1] - y) * k


def pixel_metres(affine: np.ndarray, lat: float) -> float:
    """Ground metres per image pixel under ``affine`` at ``lat``."""
    return float(np.sqrt(abs(np.linalg.det(np.asarray(affine)[:, :2])))) * _ground(lat)


def refine(
    uv: np.ndarray,
    roads_wm: np.ndarray,
    start: np.ndarray,
    *,
    keeps: tuple[float, ...] = (0.5, 0.6),
    max_iter: int = 200,
) -> Placement:
    """Affine iterative closest point from ``start`` to the TIGER road points."""
    tree = cKDTree(roads_wm)
    design = np.column_stack([uv, np.ones(len(uv))])
    affine = np.asarray(start, dtype=float).copy()
    for keep in keeps:
        for _ in range(max_iter):
            d, j = tree.query(design @ affine.T)
            sel = d <= np.quantile(d, keep)
            coef, *_ = np.linalg.lstsq(design[sel], roads_wm[j[sel]], rcond=None)
            new = coef.T
            change = float(np.abs(new - affine).max())
            affine = new
            if change < 1e-4:
                break
    moved = design @ affine.T
    d, _ = tree.query(moved)
    lat = float(transformer(WEB_MERCATOR, LONLAT).transform(*moved.mean(axis=0))[1])
    k = _ground(lat)
    kept = np.sort(d)[: max(3, int(len(d) * keeps[-1]))]
    return Placement(
        affine=affine,
        rmse_m=round(float(np.sqrt(np.mean(kept**2))) * k, 1),
        within_10m=round(float((d * k < 10.0).mean()), 3),
        pairs=len(kept),
    )
