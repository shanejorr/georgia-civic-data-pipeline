"""Coordinate reference systems, reprojection, and equal-area measurement.

Every geometry this platform stores is longitude/latitude on the WGS84 datum,
declared as ``OGC:CRS84`` (EPSG:4326 with longitude-first axis order). Areas
and distances are measured in the CONUS Albers equal-area projection
(EPSG:5070). Census TIGER/Line inputs arrive in NAD83 (EPSG:4269); the NAD83
to WGS84 difference is about a metre in Georgia, below every tolerance used
here, so TIGER coordinates are relabeled rather than transformed (the same
null transform GDAL and the Census Bureau apply).

Every transformer is built with ``always_xy=True``: coordinates go in and come
out as (x, y) = (longitude, latitude), whatever axis order the CRS declares.
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np
import shapely
from pyproj import CRS, Transformer

STORAGE_CRS = "OGC:CRS84"
EQUAL_AREA_CRS = "EPSG:5070"
SQ_M_PER_SQ_MI = 2_589_988.110336


@lru_cache(maxsize=32)
def transformer(src: str, dst: str) -> Transformer:
    """A cached, longitude-first transformer between two CRSs."""
    return Transformer.from_crs(
        CRS.from_user_input(src), CRS.from_user_input(dst), always_xy=True
    )


def project(geoms, src: str, dst: str):
    """Reproject shapely geometries (scalar or array) from ``src`` to ``dst``."""
    tr = transformer(src, dst)

    def _fn(coords: np.ndarray) -> np.ndarray:
        if len(coords) == 1:
            # pyproj tries its scalar fast path first; hand it true scalars so
            # a one-element array is not implicitly converted (NumPy warning).
            x, y = tr.transform(float(coords[0, 0]), float(coords[0, 1]))
            return np.array([[x, y]])
        x, y = tr.transform(coords[:, 0], coords[:, 1])
        return np.column_stack([x, y])

    return shapely.transform(geoms, _fn)


def to_equal_area(geoms, src: str = STORAGE_CRS):
    """Reproject lon/lat geometries to EPSG:5070 (metres, equal area)."""
    return project(geoms, src, EQUAL_AREA_CRS)


def from_equal_area(geoms, dst: str = STORAGE_CRS):
    """Reproject EPSG:5070 geometries back to lon/lat."""
    return project(geoms, EQUAL_AREA_CRS, dst)


def area_m2(geoms) -> np.ndarray:
    """Area in square metres of lon/lat geometries."""
    return shapely.area(to_equal_area(geoms))


def area_sq_mi(geoms) -> np.ndarray:
    """Area in square miles of lon/lat geometries."""
    return area_m2(geoms) / SQ_M_PER_SQ_MI


def crs84_projjson() -> dict:
    """PROJJSON for OGC:CRS84, the CRS recorded in GeoParquet metadata."""
    return CRS.from_user_input(STORAGE_CRS).to_json_dict()
