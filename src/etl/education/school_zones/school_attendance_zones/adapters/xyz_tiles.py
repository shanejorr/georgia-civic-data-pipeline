"""Web Mercator XYZ map tiles that draw one zone each (GuideK12 SchoolSearch).

A district's lookup renders each school's attendance zone as map tiles on a
transparent background, in a colour the request names::

    GET {tile_url with z, x, y}?req={"mode":"school_map_tile",
        "school_carto":[{"ids":[<id>],"color":"#ff0000","opacity":1,
        "zone_type":"attendance"}]}

The tiles are already georeferenced by the XYZ scheme (EPSG:3857), so no
control points are needed: every tile covering the district outline is
fetched (paced) and stored as fetched, one zip per zone; extract mosaics
them, keeps the pixels of the requested colour, polygonizes them through the
tile math and snaps the zones to 2020 census blocks (``_digitize``).

``sources.yaml`` zone entry::

    - id: guidek12_tiles
      adapter: xyz_tiles
      tile_url: https://app.guidek12.com/stephenscountyga/school_search/2026/map/{z}/{x}/{y}.png
      req: '{"mode":"school_map_tile","school_carto":[{"ids":[{id}],
             "color":"#ff0000","opacity":1,"zone_type":"attendance"}]}'
      zoom: 14
      fill_rgb: [255, 0, 0]
      zones: {"2": Liberty, "4": Toccoa}
      levels: [elementary]
"""

from __future__ import annotations

import io
import math
import zipfile
from pathlib import Path

import numpy as np
import shapely
from PIL import Image

from src.etl.education.school_zones._digitize import accuracy, raster, snap
from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.etl.education.school_zones.school_attendance_zones._fetch import (
    FetchError,
    retrieved_on,
)
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "xyz_tiles"
TILE = 256


def _tile(lon: float, lat: float, z: int) -> tuple[int, int]:
    n = 2**z
    x = int((lon + 180.0) / 360.0 * n)
    y = int((1.0 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2.0 * n)
    return x, y


def tile_range(bounds, z: int) -> tuple[int, int, int, int]:
    xmin, ymin, xmax, ymax = bounds
    x0, y1 = _tile(xmin, ymin, z)
    x1, y0 = _tile(xmax, ymax, z)
    return x0, y0, x1, y1


def _zip_path(bronze_dir: Path, source: ZoneSource, zone_id: str) -> Path:
    return bronze_dir / f"{source.id}__zone{zone_id}.zip"


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    params = source.params
    z = int(params["zoom"])
    bounds = ref.container(district.district_code, source.levels[0]).bounds
    x0, y0, x1, y1 = tile_range(bounds, z)
    for zone_id in params["zones"]:
        dest = _zip_path(bronze_dir, source, str(zone_id))
        if dest.exists() and not fetcher.force:
            continue
        req = params["req"].replace("{id}", str(zone_id))
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    url = params["tile_url"].format(z=z, x=x, y=y)
                    resp = fetcher.request(url, params={"req": req})
                    if not resp.content.startswith(b"\x89PNG"):
                        raise FetchError(f"{url}: not a PNG tile")
                    zf.writestr(f"{z}/{x}/{y}.png", resp.content)
        fetcher.save(
            dest,
            buf.getvalue(),
            url=params["tile_url"],
            request_desc=(
                f"zone {zone_id}: {(x1 - x0 + 1) * (y1 - y0 + 1)} tiles z{z} "
                f"x {x0}-{x1} y {y0}-{y1}, req={req}; stored as fetched in a zip"
            ),
            content_type="application/zip",
        )


def _mosaic(path: Path) -> tuple[np.ndarray, int, int, int]:
    with zipfile.ZipFile(path) as zf:
        names = [n for n in zf.namelist() if n.endswith(".png")]
        keys = [tuple(int(v) for v in n[:-4].split("/")) for n in names]
        z = keys[0][0]
        xs = [k[1] for k in keys]
        ys = [k[2] for k in keys]
        x0, y0 = min(xs), min(ys)
        w = (max(xs) - x0 + 1) * TILE
        h = (max(ys) - y0 + 1) * TILE
        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        for n, (_, x, y) in zip(names, keys, strict=True):
            img = Image.open(io.BytesIO(zf.read(n))).convert("RGBA")
            r, c = (y - y0) * TILE, (x - x0) * TILE
            rgba[r : r + TILE, c : c + TILE] = np.asarray(img)
    return rgba, z, x0, y0


def _to_lonlat(z: int, x0: int, y0: int):
    n = TILE * 2**z

    def f(c: np.ndarray) -> np.ndarray:
        gx = x0 * TILE + c[:, 0]
        gy = y0 * TILE + c[:, 1]
        lon = gx / n * 360.0 - 180.0
        lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * gy / n))))
        return np.column_stack([lon, lat])

    return f


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    fill = tuple(params.get("fill_rgb", (255, 0, 0)))
    traced: dict[str, object] = {}
    rel = None
    for zone_id, zone_name in params["zones"].items():
        path = _zip_path(bronze_dir, source, str(zone_id))
        if not path.exists():
            raise RegistryError(
                f"{district.district_code} {source.id}: no bronze — run download.py"
            )
        rel = rel or path.relative_to(bronze_dir.parent).as_posix()
        rgba, z, x0, y0 = _mosaic(path)
        labels = raster.classify(
            rgba[..., :3], [fill], float(params.get("tolerance", 60))
        )
        labels[rgba[..., 3] < 128] = -1
        labels = raster.clean(labels, int(params.get("min_pixels", 20)))
        polys = raster.polygonize(labels, _to_lonlat(z, x0, y0))
        if 0 not in polys:
            raise RegistryError(
                f"{district.district_code}: zone {zone_id} drew no pixels"
            )
        traced[zone_name] = polys[0]
    level0 = source.levels[0]
    container = ref.container(district.district_code, level0)
    rmse = accuracy.outline_rmse(shapely.union_all(list(traced.values())), container)
    zones, stats = snap.snap_to_blocks(traced, district.district_code, level0)
    out: list[RawZone] = []
    for zone_name, geom in sorted(zones.items()):
        for level in source.levels:
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=zone_name,
                    geometry=geom,
                    method=params.get("method", "tile_digitized"),
                    accuracy_class=params.get(
                        "accuracy_class", "derived_from_official_map"
                    ),
                    boundary_vintage=params["boundary_vintage"],
                    currency_status=params["currency_status"],
                    source_url=params["tile_url"],
                    source_publisher=params.get("publisher", "vendor"),
                    retrieved_on=retrieved_on(rel),
                    positional_rmse_m=rmse,
                    notes=snap.notes(stats, zone_name),
                )
            )
    return out
