"""Zone maps published as plain images (PNG/JPG), or as a scanned PDF page.

The image is fetched as published (a PDF page is rendered with pypdfium2 at
``dpi``), cropped to the map frame, each pixel classified by nearest legend
colour, the classes polygonized in pixel coordinates, the map georeferenced by
registering the classes' combined outer edge against the TIGER district
boundary (``_digitize.georef.register_outline`` — so the map must show the
whole district), and the zones snapped to 2020 census blocks. The
registration RMSE is ``positional_rmse_m``.

``sources.yaml`` zone entry::

    - id: png_2023
      adapter: raster_image
      url: https://.../SchoolZonesMap.png      # or a .pdf (page, dpi)
      publisher: district
      currency_status: current_stated
      boundary_vintage: "..."
      levels: [elementary]
      zip_member: ppt/media/image3.png  # the map inside a .pptx/.zip (optional)
      crop: [x0, y0, x1, y1]          # pixel box of the map frame (optional)
      downsample: 4                   # classify every n-th pixel of big images
      background: [255, 255, 255]     # flatten a transparent PNG onto it (optional)
      mask_boxes: [[x0, y0, x1, y1]]  # legend/inset pixels to ignore (optional)
      palette: {Mulberry Creek: [255, 190, 190], Park: [190, 210, 255]}
      tolerance: 40
      min_pixels: 30
      close: 4                        # pixels: gap closing for the outer edge
      max_gap_m: 500                  # a block no zone touches goes to the
                                      # nearest zone within this distance
      accuracy_class: approximate_reconstruction   # for illustrative maps

A map that draws zones as coloured *outlines* with no fill (Coffee) takes an
outline entry instead of ``palette``: the zones are the regions between the
lines (``_digitize.raster.outline_regions``), each named by a seed pixel::

      outlines: {Broxton magenta: [200, 10, 245], ...}   # every line colour
      outline_tolerance: 70
      thick_dark: 4          # dark lines at least this wide (a county line)
      dark_max: 100
      seal: 2                # pixels: close antialiasing gaps in the lines
      absorb: 12             # pixels: lines and specks go to the nearest zone
      seeds: {Broxton: [[x, y]], ...}   # original-image pixels inside each zone

``gaps`` names areas the map draws but assigns to no school (Douglas County's
2025 elementary map keeps the closed Burnett Elementary's zone as an
unlabelled face). A gap is seeded (or given a palette colour) and traced and
snapped like a zone, so its blocks are not handed to its neighbours, then left
out of the output (as ``vector_pdf``'s ``gap: true``)::

      gaps: [Former Burnett zone]   # names among the seeds or palette

A zone drawn only as a closed outline over other zones' fills (Coweta's 2021
'Northgate High School OPTION 2' map: a red line around the new Northgate zone,
over the old zones' colours) takes ``outline_fill``: every pixel inside the
closed line of that colour, the line included, is that palette zone::

      outline_fill: {Northgate: {colour: [255, 0, 0], tolerance: 130, close: 2}}

On a greyscale map whose zone greys are also the colours of roads and label
halos (McDuffie's 2013 exhibit), ``line_px`` recolours lines narrower than
about ``2 * line_px + 1`` pixels drawn across another zone's fill to that zone
(``_digitize.raster.recolour_crossing_lines``; ``line_window``, default 7
pixels), and ``fill_boxes`` reads the pixels of a label that hides a zone's fill
as that zone (``{zone: [[x0, y0, x1, y1]]}``). Both apply after ``min_pixels``
and never drop a classified pixel, so the outline registration is unchanged::

      line_px: 2
      fill_boxes: {Thomson Area Schools: [[628, 710, 846, 731]]}

A map page that is itself a GeoPDF (the same 2025 Douglas map: a raster page
with ``/VP`` ``/Measure`` control points) can be placed by those control
points instead of by its outline: ``georef: geopdf`` takes each pixel back to
its point on the page (``dpi``, ``crop``, ``downsample``) and through the
viewport's control-point fit (``geopdf.viewports``, ``geopdf.fit``; ``viewport``
names one, else the largest; ``max_fit_rmse_m``, default 5) to
longitude/latitude. ``positional_rmse_m`` is then, as for every traced map
(and ``raster_geopdf``), the traced outer edge's trimmed RMS distance from the
TIGER line (``_digitize.accuracy``); the notes keep the fit residual
(``georeference_fit_rmse_m``) and the same distance (``outline_rmse_m``).
``snap: false`` keeps the traced lines as drawn instead of snapping the zones
to 2020 blocks (as in ``raster_geopdf``): zones follow the map's lines, pixel
staircase included. The strips left between the traced outer edge and the
TIGER line, and pixel seams between zones, then go to the nearest zone
(``_gapfill.fill_gaps``, as ``geopdf``'s strokes mode does), so the zones tile
the district; a declared gap keeps its area. A left-over piece wider than
``sliver_m`` (mean width, 2 x area / perimeter; default 150 m) is an error: a
zone the seeds missed, not a sliver::

      georef: geopdf                # default: outline (registration)
      viewport: County              # optional /VP /Name
      snap: false                   # default: true

An outline map drawn over a black road base, whose roads are as heavy as its
county line (Murray's 2026 map: red zone lines, black roads), cannot close its
regions with ``thick_dark``. ``georef: boundary`` places it by its drawn
district line instead: the pixels of ``boundary_colour`` (opened by
``boundary_open`` pixels, so only the heavy line is left) are registered to
the TIGER district line, and every pixel outside the TIGER district then
walls the regions, so only the zone lines divide the district::

      georef: boundary
      boundary_colour: [160, 160, 160]
      boundary_tolerance: 25
      boundary_open: 3
"""

from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import shapely
from PIL import Image

from src.etl.education.school_zones._digitize import accuracy, georef, raster, snap
from src.etl.education.school_zones.school_attendance_zones import _gapfill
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
from src.etl.education.school_zones.school_attendance_zones.adapters import geopdf
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "raster_image"
MAGIC = {
    b"\x89PNG": ".png",
    b"\xff\xd8\xff": ".jpg",
    b"%PDF": ".pdf",
    b"GIF8": ".gif",
    b"PK\x03\x04": ".zip",  # a .pptx slide deck (zip_member names the map)
}


def _suffix(params: dict) -> str:
    return (
        params.get("suffix")
        or Path(params["url"].split("?")[0]).suffix.lower()
        or ".png"
    )


def _path(bronze_dir: Path, source: ZoneSource) -> Path:
    return bronze_dir / f"{source.id}{_suffix(source.params)}"


def _check_image(content: bytes) -> None:
    if not any(content.startswith(m) for m in MAGIC):
        raise FetchError(f"not an image or PDF: {content[:40]!r}")


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    fetcher.fetch(
        source.params["url"], _path(bronze_dir, source), validate=_check_image
    )


def load_image(path: Path, params: dict) -> np.ndarray:
    """RGB array of the map image (a PDF page rendered at ``dpi``)."""
    data = path.read_bytes()
    if params.get("zip_member"):
        # A slide deck (.pptx) or other zip: the map is one image inside it.
        import zipfile

        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            data = zf.read(params["zip_member"])
    if data.startswith(b"%PDF"):
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(data)
        page = pdf[int(params.get("page", 0))]
        img = page.render(scale=float(params.get("dpi", 150)) / 72.0).to_pil()
    else:
        img = Image.open(io.BytesIO(data))
    if params.get("background"):
        # Transparent pixels keep arbitrary RGB (often black), so a black zone
        # fill would read as background: flatten onto a known colour first.
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (*params["background"], 255))
        img = Image.alpha_composite(bg, img)
    rgb = np.asarray(img.convert("RGB"))
    if params.get("crop"):
        x0, y0, x1, y1 = params["crop"]
        rgb = rgb[y0:y1, x0:x1]
    step = int(params.get("downsample", 1))
    return rgb[::step, ::step] if step > 1 else rgb


def zone_names(params: dict) -> list[str]:
    """The zone names an entry traces: its palette's, or its seeds' (outline mode)."""
    return list(params.get("palette") or params["seeds"])


def _mask(shape: tuple[int, int], params: dict) -> np.ndarray:
    """``mask_boxes`` (original-image pixels) on the cropped, downsampled grid."""
    return _boxes(shape, params, params.get("mask_boxes") or [])


def _boxes(shape: tuple[int, int], params: dict, boxes) -> np.ndarray:
    """Pixel boxes ``[x0, y0, x1, y1]`` of the original image on the cropped,
    downsampled grid."""
    out = np.zeros(shape, dtype=bool)
    ox, oy = (params.get("crop") or [0, 0])[:2]
    step = int(params.get("downsample", 1))
    for x0, y0, x1, y1 in boxes:
        out[
            max(0, (y0 - oy) // step) : max(0, (y1 - oy) // step),
            max(0, (x0 - ox) // step) : max(0, (x1 - ox) // step),
        ] = True
    return out


def _index(names: list[str], name: str) -> int:
    if name not in names:
        raise RegistryError(f"{name!r} is not a palette name")
    return names.index(name)


def _outline_interior(rgb: np.ndarray, spec: dict) -> np.ndarray:
    """Pixels inside a closed line of ``spec['colour']`` (the line included),
    after closing gaps of ``close`` pixels in it."""
    from scipy import ndimage

    line = (
        raster.classify(rgb, [tuple(spec["colour"])], float(spec.get("tolerance", 60)))
        >= 0
    )
    close = int(spec.get("close", 2))
    if close:
        line = ndimage.binary_closing(
            line, structure=np.ones((3, 3), bool), iterations=close
        )
    inside = ndimage.binary_fill_holes(line)
    if inside.sum() < 2 * line.sum():
        raise RegistryError(
            f"outline_fill: the {spec['colour']} line does not close (raise its "
            "tolerance or close)"
        )
    return inside


def trace_pixels(
    path: Path, params: dict, wall: np.ndarray | None = None
) -> dict[str, object]:
    """Zone name -> polygon in pixel coordinates (of the cropped image).
    ``wall``: further pixels that bound the regions in outline mode."""
    rgb = load_image(path, params)
    names = zone_names(params)
    masked = _mask(rgb.shape[:2], params)
    if wall is not None:
        masked = masked | wall
    if "seeds" in params:
        ox, oy = (params.get("crop") or [0, 0])[:2]
        step = int(params.get("downsample", 1))
        labels = raster.outline_regions(
            rgb,
            [tuple(c) for c in params["outlines"].values()],
            [
                [((y - oy) // step, (x - ox) // step) for x, y in params["seeds"][n]]
                for n in names
            ],
            tolerance=float(params.get("outline_tolerance", 60)),
            thick_dark=int(params.get("thick_dark", 0)),
            dark_max=int(params.get("dark_max", 90)),
            seal=int(params.get("seal", 1)),
            wall=masked,
            absorb=int(params.get("absorb", 12)),
            speck_px=int(params.get("speck_px", 5000)),
        )
    else:
        labels = raster.classify(
            rgb,
            [tuple(params["palette"][n]) for n in names],
            float(params.get("tolerance", 40)),
        )
        labels[masked] = -1
        for name, spec in (params.get("outline_fill") or {}).items():
            labels[_outline_interior(rgb, spec) & ~masked] = _index(names, name)
    labels = raster.clean(labels, int(params.get("min_pixels", 30)))
    if "seeds" not in params:
        # After clean: recolouring and filling never drop a classified pixel,
        # so the classes' outer edge (the outline registration) is unchanged.
        if params.get("line_px"):
            labels = raster.recolour_crossing_lines(
                labels, int(params["line_px"]), int(params.get("line_window", 7))
            )
        for name, boxes in (params.get("fill_boxes") or {}).items():
            labels[_boxes(labels.shape, params, boxes)] = _index(names, name)
    polys = raster.polygonize(labels, lambda c: c)
    return {names[i]: g for i, g in polys.items()}


def _geopdf_placement(path: Path, params: dict, where: str):
    """Pixel -> lon/lat through the PDF page's own georeferencing.

    Returns ``(to_lonlat, fit_rmse_m)``. ``to_lonlat`` takes an (n, 2) array of
    pixel corners (column, row) of the cropped, downsampled image: each goes
    back to its rendered pixel, to PDF user space (pypdfium2 renders the crop
    box at ``dpi``, pixel (0, 0) at its top-left corner), and through the
    viewport's control-point fit (``geopdf.fit``) to longitude/latitude.
    """
    import pdfplumber
    import pypdfium2 as pdfium

    with path.open("rb") as fh:
        if not fh.read(4).startswith(b"%PDF") or params.get("zip_member"):
            raise RegistryError(f"{where}: georef geopdf needs a PDF page")
    page_no = int(params.get("page", 0))
    with pdfplumber.open(path) as pdf:
        vps = geopdf.viewports(pdf.pages[page_no])
    want = params.get("viewport")
    vp = geopdf.pick_viewport(vps, want) if vps else None
    if vp is None:
        raise RegistryError(
            f"{where}: no GEO viewport {want!r} (has {[v['name'] for v in vps]})"
        )
    affine, fit_rmse = geopdf.fit(vp)
    if fit_rmse > float(params.get("max_fit_rmse_m", 5.0)):
        raise RegistryError(f"{where}: GeoPDF control points fit to {fit_rmse:.1f} m")
    doc = pdfium.PdfDocument(str(path))
    try:
        page = doc[page_no]
        if page.get_rotation():
            raise RegistryError(f"{where}: georef geopdf on a rotated page")
        left, _, _, top = page.get_cropbox()
    finally:
        doc.close()
    page_to_lonlat = geopdf.lonlat_function(vp, affine)
    unit = 72.0 / float(params.get("dpi", 150))  # page units per rendered pixel
    ox, oy = (params.get("crop") or [0, 0])[:2]
    step = int(params.get("downsample", 1))

    def to_lonlat(c) -> np.ndarray:
        c = np.asarray(c, dtype=float)
        x = left + (ox + c[:, 0] * step) * unit
        y = top - (oy + c[:, 1] * step) * unit
        lon, lat = page_to_lonlat(np.column_stack([x, y]))
        return np.column_stack([lon, lat])

    return to_lonlat, fit_rmse


def _boundary_placement(path: Path, params: dict, container, where: str):
    """``georef: boundary``: register the map's drawn district line to the
    TIGER line. Returns ``(registration, wall)``: ``wall`` marks the pixels
    (cropped, downsampled grid) outside the TIGER district."""
    from PIL import ImageDraw
    from scipy import ndimage

    from src.utils.geo.crs import to_equal_area

    rgb = load_image(path, params)
    line = (
        raster.classify(
            rgb,
            [tuple(params["boundary_colour"])],
            float(params.get("boundary_tolerance", 25)),
        )
        >= 0
    ) & ~_mask(rgb.shape[:2], params)
    k = int(params.get("boundary_open", 3))
    if k > 1:
        line = ndimage.binary_opening(line, structure=np.ones((k, k), bool))
    rows, cols = np.nonzero(line)
    if len(rows) < 100:
        raise RegistryError(f"{where}: too few boundary_colour pixels to register")
    pick = np.linspace(0, len(rows) - 1, min(len(rows), 40_000)).astype(int)
    uv = np.column_stack([cols[pick], rows[pick]]).astype(float) + 0.5
    try:
        reg = georef.register_outline(
            uv, container, y_down=True, max_rmse_m=float(params.get("max_rmse_m", 400))
        )
    except ValueError as exc:
        raise RegistryError(f"{where}: {exc}") from exc
    # The TIGER district in pixel coordinates, rasterized: outside is wall.
    lin = reg.affine[:, :2]
    inv = np.linalg.inv(lin)

    def to_pixels(xy):
        return (np.asarray(xy) - reg.affine[:, 2]) @ inv.T

    shape = shapely.transform(to_equal_area(container), to_pixels)
    canvas = Image.new("1", (rgb.shape[1], rgb.shape[0]), 0)
    draw = ImageDraw.Draw(canvas)
    for poly in shapely.get_parts(shape):
        draw.polygon([tuple(c) for c in poly.exterior.coords], fill=1)
        for hole in poly.interiors:
            draw.polygon([tuple(c) for c in hole.coords], fill=0)
    wall = ~np.asarray(canvas, dtype=bool)
    return reg, wall


def fill_slivers(
    traced: dict[str, object], container, sliver_m: float, where: str
) -> tuple[dict[str, object], dict]:
    """``snap: false``: hand the uncovered strips inside ``container`` to the
    nearest zone so the zones tile it. Declared gaps are among ``traced`` and
    keep their area. Raises on a left-over piece wider than ``sliver_m``."""
    from src.utils.geo.crs import to_equal_area

    container = shapely.make_valid(container)
    rest = shapely.difference(container, shapely.union_all(list(traced.values())))
    pieces = [
        p
        for p in shapely.get_parts(to_equal_area(rest))
        if isinstance(p, shapely.Polygon) and p.area > 0
    ]
    wide = [p for p in pieces if 2 * p.area / max(p.length, 1e-9) >= sliver_m]
    if wide:
        big = max(wide, key=lambda p: p.area)
        raise RegistryError(
            f"{where}: {len(wide)} uncovered piece(s) wider than sliver_m "
            f"{sliver_m:g} m, the largest {big.area / 1e6:.3f} km2: a zone the "
            "seeds missed, not a sliver"
        )
    zones = _gapfill.fill_gaps(traced, container) if pieces else traced
    return zones, {
        "edge_slivers": len(pieces),
        "edge_sliver_km2": round(float(sum(p.area for p in pieces)) / 1e6, 4),
    }


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    path = _path(bronze_dir, source)
    if not path.exists():
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    gaps = set(params.get("gaps") or [])
    if gaps - set(zone_names(params)):
        raise RegistryError(
            f"{district.district_code} {source.id}: gaps "
            f"{sorted(gaps - set(zone_names(params)))} are not seeds or palette names"
        )
    level0 = source.levels[0]
    where = f"{district.district_code} {source.id}"
    placement = params.get("georef", "outline")
    wall = None
    if placement == "boundary":
        boundary_reg, wall = _boundary_placement(
            path, params, ref.container(district.district_code, level0), where
        )
    pixels = trace_pixels(path, params, wall)
    missing = set(zone_names(params)) - set(pixels)
    if missing:
        raise RegistryError(
            f"{district.district_code} {source.id}: no pixels of {sorted(missing)}"
        )
    if placement == "boundary":

        def to_lonlat(c):
            return boundary_reg.to_lonlat(np.asarray(c))

        rmse = boundary_reg.rmse_m
        notes = {
            "georeference": "boundary",
            "registration_pairs": boundary_reg.pairs,
        }
    elif placement == "geopdf":
        to_lonlat, fit_rmse = _geopdf_placement(path, params, where)
        rmse = None  # the outer edge against TIGER, below
        notes: dict = {
            "georeference": "geopdf",
            "georeference_fit_rmse_m": round(fit_rmse, 3),
        }
    elif placement == "outline":
        close = float(params.get("close", 4))
        union = shapely.union_all(list(pixels.values())).buffer(close).buffer(-close)
        try:
            reg = georef.register_outline(
                georef.outer_edge_points(union, 1.0),
                ref.container(district.district_code, level0),
                y_down=True,
                max_rmse_m=float(params.get("max_rmse_m", 400)),
            )
        except ValueError as exc:
            raise RegistryError(f"{where}: {exc}") from exc

        def to_lonlat(c):
            return reg.to_lonlat(np.asarray(c))

        rmse = reg.rmse_m
        notes = {"registration_pairs": reg.pairs}
    else:
        raise RegistryError(
            f"{where}: georef {placement!r} is not outline, boundary or geopdf"
        )
    traced = {
        n: shapely.make_valid(shapely.transform(g, to_lonlat))
        for n, g in pixels.items()
    }
    if placement == "geopdf":
        # The drawn outer edge against the TIGER line: a check on the map's own
        # placement (the fit residual only measures the control points).
        notes["outline_rmse_m"] = accuracy.outline_rmse(
            shapely.union_all(list(traced.values())),
            ref.container(district.district_code, level0),
        )
        # The measure every traced row reports (the fit is in the notes).
        rmse = notes["outline_rmse_m"]
    if gaps:
        notes["gaps"] = sorted(gaps)
    stats = None
    if params.get("snap", True):
        zones, stats = snap.snap_to_blocks(
            traced,
            district.district_code,
            level0,
            max_gap_m=float(params.get("max_gap_m", 500)),
        )
    else:
        zones, fill = fill_slivers(
            traced,
            ref.container(district.district_code, level0),
            float(params.get("sliver_m", 150)),
            where,
        )
        notes.update(fill)
    rel = path.relative_to(bronze_dir.parent).as_posix()
    out: list[RawZone] = []
    for zone_name, geom in sorted(zones.items()):
        if zone_name in gaps:
            continue  # traced so its blocks stay out of the neighbours; a gap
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
                    source_url=params["url"],
                    source_publisher=params.get("publisher", "district"),
                    retrieved_on=retrieved_on(rel),
                    positional_rmse_m=rmse,
                    notes={
                        **notes,
                        **(snap.notes(stats, zone_name) if stats else {}),
                    },
                )
            )
    return out
