"""GeoPDF maps whose zone fills are an embedded raster (ArcMap "Image" layer).

The zones sit in an image stored as horizontal strips under the vector roads
and labels, in a page that carries its own georeferencing (``/VP`` ->
``/Measure`` ``/GEO``). The strips are reassembled (``_digitize.raster``),
each pixel is classified by nearest legend colour, the classes are
polygonized in page coordinates and mapped to longitude/latitude through the
viewport's control-point fit (as in ``geopdf``), then snapped to 2020 census
blocks (``_digitize.snap``). ``positional_rmse_m`` is the RMS distance of the
traced outer edge from the TIGER district line (``_digitize.accuracy``).

``sources.yaml`` zone entry::

    - id: geopdf_raster
      adapter: raster_geopdf
      url: https://.../map.pdf
      publisher: district
      currency_status: current_stated
      boundary_vintage: "..."
      levels: [elementary]
      palette:                      # legend colour (RGB 0-255) -> zone
        Carnesville: [176, 232, 160]
        Lavonia: [240, 208, 152]
      tolerance: 30                 # colour distance
      downsample: 4                 # classify every n-th pixel
      min_pixels: 50                # drop specks (after downsampling)

One map per school (Effingham's 2018-19 middle and high maps each colour only
their own school's zone) takes ``pdfs``: per-PDF entries with their own
``url`` and ``palette``; every other key is shared. Each PDF is traced on its
own and the traced zones are then snapped to 2020 blocks together, so they
tile the district as one set. A broken georeference is overridden as in
``geopdf`` (``crs``, ``gpts: projected``).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely
from pyproj import Transformer

from src.etl.education.school_zones._digitize import accuracy, raster, snap
from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.etl.education.school_zones.school_attendance_zones._fetch import (
    retrieved_on,
)
from src.etl.education.school_zones.school_attendance_zones._registry import (
    District,
    RegistryError,
    ZoneSource,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import geopdf
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "raster_geopdf"


def _path(bronze_dir: Path, source: ZoneSource) -> Path:
    return bronze_dir / f"{source.id}.pdf"


def _pdf_path(bronze_dir: Path, source: ZoneSource, spec: dict) -> Path:
    import re

    slug = re.sub(r"[^a-z0-9]+", "_", next(iter(spec["palette"])).lower()).strip("_")
    return bronze_dir / f"{source.id}__{slug}.pdf"


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    if source.params.get("pdfs"):
        for spec in source.params["pdfs"]:
            fetcher.fetch(
                spec["url"],
                _pdf_path(bronze_dir, source, spec),
                validate=geopdf._check_pdf,
            )
        return
    fetcher.fetch(
        source.params["url"], _path(bronze_dir, source), validate=geopdf._check_pdf
    )


def trace(path: Path, params: dict) -> tuple[dict[str, object], dict]:
    """Traced class geometries (lon/lat, before snapping) and diagnostics."""
    import pdfplumber

    palette = params["palette"]
    names = list(palette)
    ds = int(params.get("downsample", 4))
    with pdfplumber.open(path) as pdf:
        page = pdf.pages[int(params.get("page", 0))]
        vps = geopdf.viewports(page, params)
        want = params.get("viewport")
        vp = (
            next(v for v in vps if v["name"] == want)
            if want
            else max(
                vps,
                key=lambda v: abs(
                    (v["bbox"][2] - v["bbox"][0]) * (v["bbox"][3] - v["bbox"][1])
                ),
            )
        )
        affine, fit_rmse = geopdf.fit(vp)
        to_geo = Transformer.from_crs(vp["crs"], vp["crs"].geodetic_crs, always_xy=True)
        rgb, place = raster.pdf_mosaic(page)
        height = float(page.height)
    labels = raster.classify(
        rgb[::ds, ::ds],
        [tuple(palette[n]) for n in names],
        float(params.get("tolerance", 30)),
    )
    labels = raster.clean(labels, int(params.get("min_pixels", 50)))
    step = place["px"] * ds

    def to_xy(c: np.ndarray) -> np.ndarray:
        page_x = place["x0"] + c[:, 0] * step
        page_y = height - (place["top"] + c[:, 1] * step)
        proj = np.column_stack([page_x, page_y, np.ones(len(c))]) @ affine.T
        lon, lat = to_geo.transform(proj[:, 0], proj[:, 1])
        return np.column_stack([lon, lat])

    polys = raster.polygonize(labels, to_xy)
    traced = {names[i]: g for i, g in polys.items()}
    return traced, {
        "georeference_fit_residual": round(fit_rmse, 6),
        "strips_flipped": place["flipped"],
        "pixel_page_units": step,
    }


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    if params.get("pdfs"):
        shared = {k: v for k, v in params.items() if k != "pdfs"}
        runs = [
            ({**shared, **spec}, _pdf_path(bronze_dir, source, spec))
            for spec in params["pdfs"]
        ]
    else:
        runs = [(params, _path(bronze_dir, source))]
    traced: dict[str, object] = {}
    diags: dict[str, dict] = {}
    paths: dict[str, Path] = {}
    urls: dict[str, str] = {}
    for run_params, path in runs:
        if not path.exists():
            raise RegistryError(
                f"{district.district_code} {source.id}: no bronze — run download.py"
            )
        repeated = set(run_params["palette"]) & set(traced)
        if repeated:
            raise RegistryError(
                f"{district.district_code} {source.id}: {sorted(repeated)} "
                "named in more than one PDF"
            )
        one, diag = trace(path, run_params)
        limit = float(run_params.get("max_fit_rmse_m", 5.0))
        if diag["georeference_fit_residual"] > limit:
            raise RegistryError(
                f"{district.district_code} {source.id}: {path.name} control points "
                f"fit to {diag['georeference_fit_residual']:.1f} m (limit {limit:g} m)"
            )
        missing = set(run_params["palette"]) - set(one)
        if missing:
            raise RegistryError(
                f"{district.district_code} {source.id}: no pixels of "
                f"{sorted(missing)} in {path.name}"
            )
        traced.update(one)
        for name in one:
            diags[name], paths[name], urls[name] = diag, path, run_params["url"]
    level0 = source.levels[0]
    container = ref.container(district.district_code, level0)
    rmse = accuracy.outline_rmse(shapely.union_all(list(traced.values())), container)
    zones, stats = (
        snap.snap_to_blocks(traced, district.district_code, level0)
        if params.get("snap", True)
        else (traced, {})
    )
    out: list[RawZone] = []
    for zone_name, geom in sorted(zones.items()):
        rel = paths[zone_name].relative_to(bronze_dir.parent).as_posix()
        for level in source.levels:
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=zone_name,
                    geometry=geom,
                    method=params.get("method", "raster_digitized"),
                    accuracy_class=params.get(
                        "accuracy_class", "derived_from_official_map"
                    ),
                    boundary_vintage=params["boundary_vintage"],
                    currency_status=params["currency_status"],
                    source_url=urls[zone_name],
                    source_publisher=params.get("publisher", "district"),
                    retrieved_on=retrieved_on(rel),
                    positional_rmse_m=rmse,
                    notes={
                        **diags[zone_name],
                        **snap.notes(stats, zone_name),
                    },
                )
            )
    return out
