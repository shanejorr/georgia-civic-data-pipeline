"""GeoPDF maps whose zones are vector fills — read without PyMuPDF.

ArcMap/ArcGIS Pro "GeoPDF" exports carry the map's georeferencing in the page
dictionary: ``/VP`` is a list of viewports, each with a ``/BBox`` on the page
and a ``/Measure`` dictionary (``/Subtype /GEO``) holding ``/LPTS`` (control
points in the viewport's unit square, relative to the BBox as written) and
``/GPTS`` (the same points as latitude/longitude), plus ``/GCS`` (the map's
projected CRS as WKT). Page coordinates map to that projected CRS by an affine
transform, fitted here to the control points by least squares; the fit's
residual is recorded. ``positional_rmse_m`` of a fills-mode zone is that
residual (rounded to 0.1 m): how consistently the file's own control points
place the page, not how far the map maker's lines lie from the ground — a
fill's outer edge cannot be measured against TIGER as a traced map's is,
since fills run past the county line under the map's clip path. A
strokes-mode zone reports the distance of the map's drawn county line from
TIGER instead (``stroke_rmse``). Coordinates then go to longitude/latitude on the map's
datum (NAD83), relabeled OGC:CRS84 like the TIGER layers. ArcMap 9.x writes the
``/BBox`` truncated to whole points; such a box is restored from the data
frame's clip rectangle in the page content (``frame_bbox``), which otherwise
shifts a county map by up to a point (about 40 m on Rockdale's 2010 maps).

Zones are the filled paths of given fill colours, read with pdfplumber
(pdfminer) — curves as drawn, Béziers flattened, even-odd holes — kept only
inside the chosen viewport (city insets repeat the fills at other scales).
PyMuPDF is not used (AGPL; this code ships in the public mirror).

``sources.yaml`` zone entry::

    - id: geopdf
      adapter: geopdf
      url: https://.../map.pdf
      viewport: County_75000        # the /VP /Name (default: the largest)
      publisher: district
      currency_status: current_presumed
      boundary_vintage: "..."
      levels: [elementary, middle, high]
      fills:                        # fill colour (RGB 0-1) -> zone
        - {rgb: [0.62, 0.84, 0.76], name: SWAINSBORO}
        - {rgb: [0.62, 0.64, 0.93], name: TWIN CITY, levels: [elementary]}
      color_tolerance: 0.015        # per channel
      exclude_page_boxes: [[2200, 360, 2448, 620]]   # legend (x0, top, x1, bottom)

Strokes mode. A map that draws the zones only as boundary *lines* of one
colour, with no fills (Douglas County's 2019 middle and high maps), takes
``strokes`` and ``labels`` instead of ``fills``. The stroked paths of that
colour inside the viewport (less ``exclude_page_boxes``: legend swatches and
insets) are georeferenced like fills, then polygonized together with the TIGER
district outline, since the map's own outer line may be incomplete:

1. The linework is noded in EPSG:5070 metres. Each free end of a line (a
   line that stops short under a label or road shield, or just inside the
   county line) is bridged to the nearest point of any *other* line, the
   district outline included, if it lies within ``max_gap_m``; a bridge that
   lands inside a line runs 1 m past it so the two cross. Ends farther away
   stay loose, and polygonizing ignores them.
2. The faces inside the district are named by the label points: each label
   must fall inside exactly one face, and a face holding two labels is an
   error (the line between them leaks).
3. A face with no label is a sliver when its mean width (2 x area /
   perimeter) is under ``sliver_m``: the strip between the map's drawn county
   line and the TIGER line, or a junction left by a bridge. Slivers go to the
   nearest zone (``_gapfill.fill_gaps``: split midway between neighbours), so
   the zones tile the district exactly. Any wider face with no label is an
   error: every zone must be named.

The notes record the bridges, the slivers handed out, and how far the drawn
county line lies from TIGER where the map draws it (``drawn_outline_*``)::

    - id: geopdf_ms
      adapter: geopdf
      url: https://.../Middle_Districts_sites.pdf
      viewport: County
      levels: [middle]
      strokes:
        rgb: [0.451, 0.298, 0.0]    # line colour (RGB 0-1)
        tolerance: 0.01             # per channel (default color_tolerance)
        width: 5.04                 # optional: line width in points (+-0.05)
      max_gap_m: 150                # bridge free line ends up to this far
      sliver_m: 150                 # unlabelled faces narrower than this
      exclude_page_boxes: [[3440, 1480, 3900, 2150]]
      labels:                       # one point inside each zone
        - {name: Chapel Hill Middle, at: [-84.7175, 33.6963]}   # lon, lat
        - {name: Turner Middle, page_at: [2800, 390]}  # or (x, top) on the page

One map per school. A district that publishes one GeoPDF per school (each
drawing only that school's zone as a fill, Effingham's 2022 elementary set)
takes ``pdfs``: a list of per-PDF entries, each with its own ``url`` and
``fills`` (and optionally ``viewport``, ``exclude_page_boxes``); every other
key is shared. Each PDF is stored in bronze as ``<source id>__<slug>.pdf``.

A broken georeference. Some ArcMap exports write the projected coordinates,
not latitude/longitude, into ``/GPTS`` (as northing, easting pairs) and an ESRI
class id in place of the ``/GCS`` WKT. ``crs`` (an EPSG code such as
``EPSG:2239``, Georgia East in US feet) then names the projected CRS and
``gpts: projected`` reads the control points as such. Four corner points fit
exactly under any CRS, so the residual cannot check the choice; the Georgia
bounds check, the pre-clip report and a comparison of the drawn lines with an
independent layer (for Effingham, the county's unchanged lines, a median 1 m
apart) do::

    - id: pdf_2022
      adapter: geopdf
      crs: EPSG:2239
      gpts: projected
      pdfs:
        - url: https://.../1_BES_PRO_2022.pdf
          fills: [{rgb: [0.757, 0.953, 0.969], name: BLANDFORD}]
        - url: https://.../1_EES_PRO_2022.pdf
          fills: [{rgb: [0.757, 0.953, 0.969], name: EBENEZER}]
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import shapely
from pyproj import CRS, Transformer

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
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "geopdf"
BEZIER_STEPS = 8
GEORGIA = (-85.7, 30.3, -80.7, 35.1)
GRID_M = 0.01  # strokes mode: precision grid of the noded linework (metres)
OVERSHOOT_M = 1.0  # a bridge landing inside a line runs this far past it
OUTLINE_WINDOW_M = 250.0  # drawn county line: TIGER samples this close to a line


def _path(bronze_dir: Path, source: ZoneSource) -> Path:
    return bronze_dir / f"{source.id}.pdf"


def _pdf_path(bronze_dir: Path, source: ZoneSource, spec: dict) -> Path:
    """Bronze path of one PDF of a ``pdfs`` source, named by its first zone."""
    import re

    slug = re.sub(r"[^a-z0-9]+", "_", spec["fills"][0]["name"].lower()).strip("_")
    return bronze_dir / f"{source.id}__{slug}.pdf"


def _check_pdf(content: bytes) -> None:
    if not content.startswith(b"%PDF"):
        raise FetchError(f"not a PDF: {content[:60]!r}")


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    if source.params.get("pdfs"):
        for spec in source.params["pdfs"]:
            fetcher.fetch(
                spec["url"], _pdf_path(bronze_dir, source, spec), validate=_check_pdf
            )
        return
    fetcher.fetch(source.params["url"], _path(bronze_dir, source), validate=_check_pdf)


def _text(value) -> str:
    """A PDF string (bytes, maybe UTF-16 with BOM) as text."""
    if isinstance(value, bytes):
        if value.startswith(b"\xfe\xff"):
            return value[2:].decode("utf-16-be").rstrip("\x00")
        if value.startswith(b"\xff\xfe"):
            return value[2:].decode("utf-16-le").rstrip("\x00")
        return value.decode("latin-1")
    return str(value or "")


_NUM = rb"(-?\d+(?:\.\d+)?|-?\.\d+)"
_PT = _NUM + rb"\s+" + _NUM
# A clip path that is a closed rectangle: "x y m x y l x y l x y l [x y l] [h] W n"
# (or W*), or "x y w h re W n".
_CLIP_POLY = re.compile(
    rb"(" + _PT + rb"\s+m(?:\s+" + _PT + rb"\s+l){3,4}\s*(?:h\s*)?)W\*?\s*n"
)
_CLIP_RE = re.compile(
    _NUM + rb"\s+" + _NUM + rb"\s+" + _NUM + rb"\s+" + _NUM + rb"\s+re\s+W\*?\s*n"
)


def _clip_rectangles(page) -> list[tuple[float, float, float, float]]:
    """Axis-aligned rectangular clip paths in the page's content streams, as
    ``(x0, y0, x1, y1)`` in PDF user space (y up)."""
    from pdfminer.pdftypes import resolve1

    streams = resolve1(page.page_obj.attrs.get("Contents"))
    streams = streams if isinstance(streams, list) else [streams]
    data = b"\n".join(resolve1(s).get_data() for s in streams if s is not None)
    out = []
    for m in _CLIP_POLY.finditer(data):
        nums = [float(v) for v in re.findall(_NUM, m.group(1))]
        xs, ys = nums[0::2], nums[1::2]
        if len({round(x, 4) for x in xs}) == 2 and len({round(y, 4) for y in ys}) == 2:
            out.append((min(xs), min(ys), max(xs), max(ys)))
    for m in _CLIP_RE.finditer(data):
        x, y, w, h = (float(v) for v in m.groups())
        out.append((min(x, x + w), min(y, y + h), max(x, x + w), max(y, y + h)))
    return out


def frame_bbox(page, bbox: list[float]) -> list[float]:
    """The viewport ``bbox`` at full precision, when the PDF wrote it truncated.

    ArcMap 9.x writes the ``/VP /BBox`` as whole points, truncated (Rockdale's
    2010-11 maps: ``[0, 792, 611, 0]`` for a data frame drawn to 611.997, and
    ``[21, 726, 590, 23]`` for one drawn from 21.600 to 590.397). The control
    points sit at the frame's corners, so the truncation stretches or shifts
    the whole map by up to a point: about 40 m east on a county map of
    Rockdale. The frame itself is drawn as the page's clip rectangle at full
    precision; when the box as written is all whole numbers and exactly one
    rectangular clip path lies within one point above each of its edges (what
    truncation leaves), that rectangle replaces it, in the box's own corner
    order. Otherwise the box is returned as written (a box written with
    decimals is taken as is).
    """
    if not all(float(v).is_integer() for v in bbox):
        return list(bbox)
    x1, y1, x2, y2 = bbox
    lo = (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
    hits = {
        r
        for r in _clip_rectangles(page)
        if all(0.0 <= a - b < 1.0 for a, b in zip(r, lo, strict=True))
    }
    if len(hits) != 1:
        return list(bbox)
    rx0, ry0, rx1, ry1 = hits.pop()
    return [
        rx0 if x1 <= x2 else rx1,
        ry0 if y1 <= y2 else ry1,
        rx1 if x1 <= x2 else rx0,
        ry1 if y1 <= y2 else ry0,
    ]


def viewports(page, params: dict | None = None) -> list[dict]:
    """The page's georeferenced viewports: name, bbox, control points, CRS.

    ``params`` may override a broken georeference: ``crs`` (the projected CRS)
    and ``gpts: projected`` (control points as northing, easting pairs). A
    ``/BBox`` written as truncated whole points is restored from the frame's
    clip rectangle (``frame_bbox``); ``bbox_written`` keeps the box as written.
    """
    from pdfminer.pdftypes import resolve1

    out = []
    for vp in resolve1(page.page_obj.attrs.get("VP")) or []:
        vp = resolve1(vp)
        measure = resolve1(vp.get("Measure"))
        if not measure or _text(getattr(measure.get("Subtype"), "name", "")) not in (
            "GEO",
            "",
        ):
            continue
        gcs = resolve1(measure.get("GCS")) or {}
        wkt = _text(resolve1(gcs.get("WKT")))
        epsg = resolve1(gcs.get("EPSG"))
        override = (params or {}).get("crs")
        if override:
            crs = CRS.from_user_input(override)
        elif epsg:
            crs = CRS.from_epsg(int(epsg))
        else:
            try:
                crs = CRS.from_wkt(wkt)
            except Exception as exc:
                raise RegistryError(
                    f"GeoPDF /GCS is not a CRS ({wkt[:60]!r}): set crs (and gpts: "
                    "projected if /GPTS holds projected coordinates)"
                ) from exc
        written = [float(v) for v in resolve1(vp.get("BBox"))]
        out.append(
            {
                "name": _text(vp.get("Name")),
                "bbox": frame_bbox(page, written),
                "bbox_written": written,
                "lpts": [float(v) for v in resolve1(measure.get("LPTS"))],
                "gpts": [float(v) for v in resolve1(measure.get("GPTS"))],
                "crs": crs,
                "gpts_kind": (params or {}).get("gpts", "latlon"),
            }
        )
    return out


def fit(vp: dict) -> tuple[np.ndarray, float]:
    """Affine page -> projected CRS from the viewport's control points.

    Returns ``(A, rmse_m)`` with ``[X, Y] = A @ [x, y, 1]`` (``A`` in the CRS's
    unit, the residual in metres). Four corner points, as ArcMap writes them,
    fit exactly under any CRS: a zero residual does not confirm the CRS.
    """
    x1, y1, x2, y2 = vp["bbox"]
    lp = np.array(vp["lpts"]).reshape(-1, 2)
    gp = np.array(vp["gpts"]).reshape(-1, 2)  # (lat, lon), or (northing, easting)
    page_xy = np.column_stack([x1 + lp[:, 0] * (x2 - x1), y1 + lp[:, 1] * (y2 - y1)])
    crs = vp["crs"]
    if vp.get("gpts_kind") == "projected":
        px, py = gp[:, 1], gp[:, 0]
    else:
        to_proj = Transformer.from_crs(crs.geodetic_crs, crs, always_xy=True)
        px, py = to_proj.transform(gp[:, 1], gp[:, 0])
    design = np.column_stack([page_xy, np.ones(len(page_xy))])
    coef, *_ = np.linalg.lstsq(design, np.column_stack([px, py]), rcond=None)
    resid = design @ coef - np.column_stack([px, py])
    # The residual is in the CRS's unit (US feet for Georgia East): metres here.
    to_m = float(crs.axis_info[0].unit_conversion_factor) if crs.axis_info else 1.0
    return coef.T, float(np.sqrt(np.mean(np.sum(resid**2, axis=1)))) * to_m


def pick_viewport(vps: list[dict], want: str | None) -> dict | None:
    """The viewport named ``want``, else (no name given) the largest one."""
    if want:
        return next((v for v in vps if v["name"] == want), None)
    return max(
        vps,
        key=lambda v: abs(
            (v["bbox"][2] - v["bbox"][0]) * (v["bbox"][3] - v["bbox"][1])
        ),
    )


def lonlat_function(vp: dict, affine: np.ndarray):
    """PDF user-space points (an (n, 2) array, y up) -> ``(lon, lat)`` arrays on
    the viewport's datum, through the control-point fit ``affine``."""
    to_geo = Transformer.from_crs(vp["crs"], vp["crs"].geodetic_crs, always_xy=True)

    def to_lonlat(arr: np.ndarray):
        proj = np.column_stack([arr, np.ones(len(arr))]) @ affine.T
        return to_geo.transform(proj[:, 0], proj[:, 1])

    return to_lonlat


def _flatten(path_cmds, page_height: float) -> list[list[tuple[float, float]]]:
    """pdfplumber path commands (top-down y) -> rings in PDF user space."""
    rings: list[list[tuple[float, float]]] = []
    ring: list[tuple[float, float]] = []

    def pt(p):
        return (float(p[0]), page_height - float(p[1]))

    for cmd in path_cmds:
        op = cmd[0]
        if op == "m":
            if len(ring) >= 3:
                rings.append(ring)
            ring = [pt(cmd[1])]
        elif op == "l":
            ring.append(pt(cmd[1]))
        elif op == "c" and ring:
            p0 = np.array(ring[-1])
            c1, c2, p3 = (np.array(pt(p)) for p in cmd[1:4])
            for t in np.linspace(0, 1, BEZIER_STEPS + 1)[1:]:
                b = (
                    (1 - t) ** 3 * p0
                    + 3 * (1 - t) ** 2 * t * c1
                    + 3 * (1 - t) * t**2 * c2
                    + t**3 * p3
                )
                ring.append((float(b[0]), float(b[1])))
        elif op == "h":
            if len(ring) >= 3:
                rings.append(ring)
            ring = []
    if len(ring) >= 3:
        rings.append(ring)
    return rings


def _rings_to_geometry(rings, to_lonlat):
    polys = []
    for ring in rings:
        arr = np.array(ring)
        lon, lat = to_lonlat(arr)
        if len(lon) >= 3:
            polys.append(
                shapely.make_valid(shapely.Polygon(np.column_stack([lon, lat])))
            )
    if not polys:
        return None
    geom = polys[0]
    for p in polys[1:]:  # even-odd: a ring inside another is a hole
        geom = shapely.symmetric_difference(geom, p)
    return shapely.make_valid(geom)


def _matches(color, rgb, tol: float) -> bool:
    if not isinstance(color, (list, tuple)) or len(color) != 3:
        return False
    return all(abs(float(a) - float(b)) <= tol for a, b in zip(color, rgb, strict=True))


# --- strokes mode ------------------------------------------------------------


def _bridges(chains: list, max_gap_m: float) -> tuple[list, list[float], int]:
    """Bridge the free ends of noded, merged ``chains`` (metres).

    A free end is a chain endpoint no other chain shares. It is joined to the
    nearest point of any other chain (or of a bridge already made) within
    ``max_gap_m``: exactly, where that point is the other chain's own end;
    otherwise the bridge runs ``OVERSHOOT_M`` past it, across the other line,
    so that noding splits the line there (a near miss of a millimetre
    included). Returns ``(bridges, lengths, loose_ends)``.
    """

    def key(xy) -> tuple[float, float]:
        return (round(float(xy[0]), 2), round(float(xy[1]), 2))

    ends: dict[tuple[float, float], list[tuple[int, np.ndarray]]] = {}
    for i, chain in enumerate(chains):
        if chain.is_closed:
            continue
        for xy in (chain.coords[0], chain.coords[-1]):
            ends.setdefault(key(xy), []).append((i, np.array(xy)))
    free = sorted((k, owners[0]) for k, owners in ends.items() if len(owners) == 1)
    targets = list(chains)
    bridges: list = []
    lengths: list[float] = []
    joined: set[tuple[float, float]] = set()
    loose = 0
    for k, (own, p) in free:
        if k in joined:
            continue  # another end's bridge already landed on it
        end = shapely.Point(p)
        tree = shapely.STRtree(np.array(targets, dtype=object))
        near = [
            int(j)
            for j in tree.query(end, predicate="dwithin", distance=max_gap_m)
            if int(j) != own
        ]
        if not near:
            loose += 1
            continue
        j = min(near, key=lambda n: shapely.distance(end, targets[n]))
        line = targets[j]
        q = np.array(shapely.shortest_line(end, line).coords[-1])
        gap = float(np.hypot(*(q - p)))
        line_ends = [] if line.is_closed else [line.coords[0], line.coords[-1]]
        if gap >= GRID_M and any(np.hypot(*(q - e)) < 1e-6 for e in line_ends):
            joined.add(key(q))  # landed on the other chain's end: join exactly
            points = [p, q]
        elif gap >= 1e-6:
            step = (q - p) / gap
            points = [p, q, q + step * OVERSHOOT_M]
        else:  # on the line already: cross it square, through the end
            s = shapely.line_locate_point(line, end)
            a, b = (
                np.array(shapely.line_interpolate_point(line, s + d).coords[0])
                for d in (-0.5, 0.5)
            )
            t = (b - a) / max(float(np.hypot(*(b - a))), 1e-9)
            step = np.array([-t[1], t[0]])
            points = [p - step * OVERSHOOT_M, p, p + step * OVERSHOOT_M]
        bridge = shapely.LineString(points)
        bridges.append(bridge)
        lengths.append(gap)
        targets.append(bridge)
    return bridges, lengths, loose


def _drawn_outline(lines_m: list, outline_m, window_m: float) -> dict:
    """How far the map's own county line lies from TIGER, where it is drawn:
    TIGER boundary samples (25 m apart) within ``window_m`` of a drawn line."""
    samples = shapely.points(
        shapely.get_coordinates(shapely.segmentize(outline_m, 25.0))
    )
    d = shapely.distance(samples, shapely.union_all(lines_m))
    near = np.sort(d[d <= window_m])
    if len(near) < 20:
        return {"drawn_outline_share": round(float(len(near) / len(d)), 3)}
    trimmed = near[: max(20, int(len(near) * 0.8))]
    return {
        "drawn_outline_share": round(float(len(near) / len(d)), 3),
        "drawn_outline_median_m": round(float(np.median(near)), 1),
        "drawn_outline_rmse_m": round(float(np.sqrt(np.mean(trimmed**2))), 1),
    }


def stroke_zones(
    lines: list,
    labels: list[tuple[str, object]],
    container,
    *,
    max_gap_m: float = 150.0,
    sliver_m: float = 150.0,
) -> tuple[dict[str, object], dict]:
    """Zones from boundary lines: ``lines`` (lon/lat LineStrings), ``labels``
    (``(name, lon/lat Point)``, one or more per zone) and the district
    ``container`` (lon/lat). Returns ``({name: lon/lat geometry}, stats)``;
    the zones tile the container. Raises ``ValueError`` on a label outside
    every face, a face with two labels, or a face with none wider than
    ``sliver_m``."""
    from src.utils.geo.crs import from_equal_area, to_equal_area

    district = to_equal_area(shapely.make_valid(container))
    outline = shapely.boundary(district)
    lines_m = [
        g
        for g in to_equal_area(np.array(lines, dtype=object))
        if not g.is_empty and g.length > 0
    ]
    if not lines_m:
        raise ValueError("no boundary lines")
    noded = shapely.set_precision(
        shapely.union_all(np.array([*lines_m, outline], dtype=object)), GRID_M
    )
    chains = list(shapely.get_parts(shapely.line_merge(noded)))
    bridges, lengths, loose = _bridges(chains, max_gap_m)
    work = shapely.set_precision(
        shapely.union_all(np.array(chains + bridges, dtype=object)), GRID_M
    )
    faces = shapely.get_parts(shapely.polygonize(shapely.get_parts(work)))
    faces = faces[shapely.contains(district, shapely.point_on_surface(faces))]

    at = to_equal_area(np.array([p for _, p in labels], dtype=object))
    owner: dict[int, list[str]] = {}
    for (label, _), point in zip(labels, at, strict=True):
        hit = np.nonzero(shapely.contains(faces, point))[0]
        if len(hit) == 0:
            lon, lat = shapely.get_coordinates(from_equal_area(point))[0]
            raise ValueError(
                f"label {label!r} at ({lon:.5f}, {lat:.5f}) is in no face: on a "
                "line, or outside the district"
            )
        owner.setdefault(int(hit[0]), []).append(label)
    for i, names in owner.items():
        if len(names) > 1:
            raise ValueError(
                f"one face holds labels {names}: the line between them leaks "
                f"(or a gap wider than max_gap_m {max_gap_m:g} m stays open)"
            )
    width = 2 * shapely.area(faces) / np.maximum(shapely.length(faces), 1e-9)
    slivers = [i for i in range(len(faces)) if i not in owner and width[i] < sliver_m]
    wide = [i for i in range(len(faces)) if i not in owner and width[i] >= sliver_m]
    if wide:
        i = max(wide, key=lambda k: faces[k].area)
        lon, lat = shapely.get_coordinates(
            from_equal_area(shapely.point_on_surface(faces[i]))
        )[0]
        raise ValueError(
            f"{len(wide)} face(s) with no label, the largest "
            f"{faces[i].area / 1e6:.2f} km2 around ({lon:.5f}, {lat:.5f}): "
            "add a label (a zone the map leaves unnamed) or check for a stray line"
        )
    by_name: dict[str, list] = {}
    for i, names in owner.items():
        by_name.setdefault(names[0], []).append(faces[i])
    zones = {
        n: from_equal_area(shapely.union_all(np.array(parts, dtype=object)))
        for n, parts in by_name.items()
    }
    zones = _gapfill.fill_gaps(zones, container)
    stats = {
        "stroke_lines": len(lines_m),
        "bridges": len(lengths),
        "bridge_max_m": round(max(lengths), 1) if lengths else 0.0,
        "loose_ends": loose,
        "faces": int(len(faces)),
        "sliver_faces": len(slivers),
        "sliver_km2": round(float(sum(faces[i].area for i in slivers)) / 1e6, 4),
        **_drawn_outline(lines_m, outline, OUTLINE_WINDOW_M),
    }
    return zones, stats


def _stroke_lines(page, params: dict, frame, height: float, to_lonlat) -> list:
    """The ``strokes`` colour's paths inside the viewport, as lon/lat lines."""
    # vector_pdf imports this module, so its path reader is imported late.
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        vector_pdf,
    )

    spec = params["strokes"]
    tol = float(spec.get("tolerance", params.get("color_tolerance", 0.015)))
    keep = frame
    for x0, top, x1, bottom in params.get("exclude_page_boxes") or []:
        keep = shapely.difference(
            keep, shapely.box(x0, height - bottom, x1, height - top)
        )
    out = []
    for c in page.curves + page.lines + page.rects:
        if not c.get("stroke") or not _matches(
            c.get("stroking_color"), spec["rgb"], tol
        ):
            continue
        width = float(c.get("linewidth") or 0)
        if "width" in spec and abs(width - float(spec["width"])) > 0.05:
            continue
        for points in vector_pdf._polylines(
            c.get("path") or vector_pdf._rect_path(c), height
        ):
            if len(set(points)) < 2:
                continue
            piece = shapely.intersection(shapely.LineString(points), keep)
            for part in shapely.get_parts(shapely.line_merge(piece)):
                if part.geom_type == "LineString" and part.length > 0:
                    out.append(
                        shapely.transform(
                            part, lambda xy: np.column_stack(to_lonlat(np.asarray(xy)))
                        )
                    )
    return out


def stroke_rmse(stats: dict, fit_rmse: float) -> float:
    """``positional_rmse_m`` of a strokes-mode map: the trimmed RMS distance of
    its drawn county line from TIGER (``drawn_outline_rmse_m``, the edge
    distance every traced map reports), never less than the control-point fit;
    the fit alone where the map draws too little of its county line."""
    drawn = stats.get("drawn_outline_rmse_m")
    fit = round(fit_rmse, 1)
    return fit if drawn is None else max(float(drawn), fit)


def _stroke_raw_zones(
    district: District,
    source: ZoneSource,
    lines: list,
    labels: list[tuple[str, object]],
    rel: str,
    fit_rmse: float,
) -> list[RawZone]:
    params = source.params
    where = f"{district.district_code} {source.id}"
    if not lines:
        raise RegistryError(
            f"{where}: no stroke of colour {params['strokes']['rgb']} in the viewport"
        )
    if not labels:
        raise RegistryError(f"{where}: strokes mode needs labels")
    try:
        zones, stats = stroke_zones(
            lines,
            labels,
            ref.container(district.district_code, source.levels[0]),
            max_gap_m=float(params.get("max_gap_m", 150)),
            sliver_m=float(params.get("sliver_m", 150)),
        )
    except ValueError as exc:
        raise RegistryError(f"{where}: {exc}") from exc
    levels_of = {str(s["name"]): s.get("levels") for s in params.get("labels") or []}
    out: list[RawZone] = []
    for zone_name, geom in sorted(zones.items()):
        for level in levels_of.get(zone_name) or source.levels:
            if level not in source.levels:
                continue
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=zone_name,
                    geometry=geom,
                    method=params.get("method", "geopdf_vector"),
                    accuracy_class=params.get(
                        "accuracy_class", "derived_from_official_map"
                    ),
                    boundary_vintage=params["boundary_vintage"],
                    currency_status=params["currency_status"],
                    source_url=params["url"],
                    source_publisher=params.get("publisher", "district"),
                    retrieved_on=retrieved_on(rel),
                    positional_rmse_m=stroke_rmse(stats, fit_rmse),
                    notes={"georeference_fit_rmse_m": round(fit_rmse, 3), **stats},
                )
            )
    return out


def _labels(params: dict, height: float, to_lonlat) -> list[tuple[str, object]]:
    out = []
    for spec in params.get("labels") or []:
        if "at" in spec:
            lon, lat = spec["at"]
        elif "page_at" in spec:
            x, top = spec["page_at"]
            # Two rows: pyproj's scalar fast path warns on a one-element array.
            xy = np.array([[x, height - top]] * 2, dtype=float)
            lon, lat = (float(v[0]) for v in to_lonlat(xy))
        else:
            raise RegistryError(f"label {spec.get('name')!r} needs at or page_at")
        out.append((str(spec["name"]), shapely.Point(float(lon), float(lat))))
    return out


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    if params.get("pdfs"):
        shared = {k: v for k, v in params.items() if k != "pdfs"}
        out: list[RawZone] = []
        for spec in params["pdfs"]:
            out += _extract_pdf(
                district,
                source,
                {**shared, **spec},
                _pdf_path(bronze_dir, source, spec),
                bronze_dir,
            )
        return out
    return _extract_pdf(district, source, params, _path(bronze_dir, source), bronze_dir)


def _extract_pdf(
    district: District, source: ZoneSource, params: dict, path: Path, bronze_dir: Path
) -> list[RawZone]:
    import pdfplumber

    if not path.exists():
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    rel = path.relative_to(bronze_dir.parent).as_posix()
    tol = float(params.get("color_tolerance", 0.015))
    with pdfplumber.open(path) as pdf:
        page = pdf.pages[int(params.get("page", 0))]
        vps = viewports(page, params)
        if not vps:
            raise RegistryError(
                f"{district.district_code}: {path.name} has no GEO viewport"
            )
        want = params.get("viewport")
        vp = pick_viewport(vps, want)
        if vp is None:
            raise RegistryError(
                f"{district.district_code}: no viewport {want!r} "
                f"(has {[v['name'] for v in vps]})"
            )
        affine, rmse = fit(vp)
        if rmse > float(params.get("max_fit_rmse_m", 5.0)):
            raise RegistryError(
                f"{district.district_code}: GeoPDF control points fit to {rmse:.1f} m"
            )
        to_lonlat = lonlat_function(vp, affine)
        x1, y1, x2, y2 = vp["bbox"]
        frame = shapely.box(min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        height = float(page.height) + float(page.bbox[1])
        if params.get("strokes"):
            if params.get("fills"):
                raise RegistryError(
                    f"{district.district_code} {source.id}: fills or strokes, not both"
                )
            return _stroke_raw_zones(
                district,
                source,
                _stroke_lines(page, params, frame, height, to_lonlat),
                _labels(params, height, to_lonlat),
                rel,
                rmse,
            )
        curves = [c for c in page.curves if c.get("fill")]
        out: list[RawZone] = []
        for spec in params.get("fills") or []:
            parts = []
            for c in curves:
                if not _matches(c.get("non_stroking_color"), spec["rgb"], tol):
                    continue
                # Keep fills centred in the chosen viewport (insets repeat them
                # elsewhere on the page). A fill may run past the frame, where
                # the map's clip path hides it; its geometry is kept whole.
                box = shapely.box(c["x0"], c["y0"], c["x1"], c["y1"])
                if not frame.contains(box.centroid):
                    continue
                if any(
                    x0 <= c["x0"]
                    and c["x1"] <= x1
                    and top <= c["top"]
                    and c["bottom"] <= bottom
                    for x0, top, x1, bottom in params.get("exclude_page_boxes") or []
                ):
                    continue  # a legend swatch, not a zone
                geom = _rings_to_geometry(_flatten(c["path"], height), to_lonlat)
                if geom is not None and not geom.is_empty:
                    parts.append(geom)
            if not parts:
                raise RegistryError(
                    f"{district.district_code} {source.id}: no fill of colour "
                    f"{spec['rgb']} ({spec['name']}) inside viewport {vp['name']!r}"
                )
            geom = shapely.union_all(parts)
            xmin, ymin, xmax, ymax = geom.bounds
            gx0, gy0, gx1, gy1 = GEORGIA
            if not (gx0 <= xmin and xmax <= gx1 and gy0 <= ymin and ymax <= gy1):
                raise RegistryError(
                    f"{district.district_code} {spec['name']}: georeferenced "
                    "outside Georgia"
                )
            for level in spec.get("levels") or source.levels:
                if level not in source.levels:
                    continue
                out.append(
                    RawZone(
                        source_id=source.id,
                        zone_level=level,
                        source_school_name=spec["name"],
                        geometry=geom,
                        method=params.get("method", "geopdf_vector"),
                        accuracy_class=params.get(
                            "accuracy_class", "derived_from_official_map"
                        ),
                        boundary_vintage=params["boundary_vintage"],
                        currency_status=params["currency_status"],
                        source_url=params["url"],
                        source_publisher=params.get("publisher", "district"),
                        retrieved_on=retrieved_on(rel),
                        # The PDF's own control-point fit (see module notes).
                        positional_rmse_m=round(rmse, 1),
                        notes={"georeference_fit_rmse_m": round(rmse, 3)},
                    )
                )
    return out
