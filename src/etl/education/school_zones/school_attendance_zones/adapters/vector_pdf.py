"""Vector PDF zone maps with no georeferencing (VersaTrans, Word, Illustrator).

The zones are filled — or, on some routing-software plots, stroked — vector
paths in page coordinates, but the page carries no map coordinates. They are
read with pdfplumber (``geopdf``'s path flattening), then georeferenced by
registering the zones' combined outer edge against the TIGER district
boundary (``_digitize.georef.register_outline``: a fitted affine transform,
reported as ``positional_rmse_m``), and snapped to 2020 census blocks
(``_digitize.snap``). This needs a map of the whole district — or of one part
of a district made of separate pieces (``register_part_at``: Bryan's South
Bryan map, the district being North and South Bryan either side of Fort
Stewart); a map of part of one piece cannot be registered by its outline.

Stroked zones (a VersaTrans plot that draws each zone as its own coloured
outline) can need ``chain``: the export splits a zone's outline into several
subpaths (and drops the pieces outside the map frame), and one colour may also
draw another feature (Colquitt's red is both Sunset's zone and the county
line). With ``chain`` the colour's subpaths are joined end to end, open ends
closed across gaps up to ``max_gap`` page units, the linework polygonized, and
the zone is the smallest face containing its label (the first word of
``label``, default the zone name, as printed on the page; or ``label_at``, a
page point in pdfplumber's top-down coordinates).

A spec with ``gap: true`` is a drawn area that belongs to no school (Colquitt's
'UNASSIGNED' pocket): it is traced and snapped like a zone, so its blocks are
not handed to its neighbours, and then left out — a gap.

``register: roads`` refines the outline fit by the map's road network, for a
map whose drawn district outline is generalised but whose roads are exact: the
``road_strokes`` paths are fitted to the TIGER/Line 2020 EDGES roads of
``counties`` (fetched into bronze) by iterative closest point
(``georef.register_points``); ``positional_rmse_m`` is then the road fit's.

``sources.yaml`` zone entry::

    - id: vector_pdf
      adapter: vector_pdf
      url: https://.../map.pdf
      publisher: district
      currency_status: current_presumed
      boundary_vintage: "..."
      levels: [elementary]
      fills:                      # or strokes: (closed stroke paths)
        - {rgb: [1.0, 0.922, 0.844], name: HUNT ELEM}
      color_tolerance: 0.015
      close: 3                    # page units: gap closing for the outer edge
      register_part_at: [-81.26, 31.85]   # optional: the district piece shown
      chain: true                 # strokes: join subpaths (or per spec)
      max_gap: 80                 # page units bridged when chaining
      register: roads             # optional, with road_strokes + counties
      road_strokes: [{rgb: [0.804, 0.471, 0.176], width: 0.72}]
      counties: ["13071"]
      max_road_rmse_m: 60
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import shapely

from src.etl.education.school_zones._digitize import georef, snap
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

name = "vector_pdf"
TIGER = "https://www2.census.gov/geo/tiger/TIGER2020"


def _path(bronze_dir: Path, source: ZoneSource) -> Path:
    return bronze_dir / f"{source.id}.pdf"


def _edges_path(bronze_dir: Path, source: ZoneSource, fips: str) -> Path:
    return bronze_dir / f"{source.id}__tl_2020_{fips}_edges.zip"


def _check_zip(content: bytes) -> None:
    if not content.startswith(b"PK"):
        raise FetchError("not a zip archive")


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    fetcher.fetch(
        source.params["url"], _path(bronze_dir, source), validate=geopdf._check_pdf
    )
    if source.params.get("register") == "roads":
        for fips in source.params["counties"]:
            fetcher.fetch(
                f"{TIGER}/EDGES/tl_2020_{fips}_edges.zip",
                _edges_path(bronze_dir, source, fips),
                validate=_check_zip,
            )


def _polylines(path_cmds, height: float) -> list[list[tuple[float, float]]]:
    """Every subpath of a pdfplumber path (top-down y) as a polyline in PDF
    user space — two-point pieces included, closed subpaths closed."""
    out: list[list[tuple[float, float]]] = []
    line: list[tuple[float, float]] = []

    def pt(p):
        # Rounded: an export's subpaths meet at the same point up to float noise.
        return (round(float(p[0]), 3), round(height - float(p[1]), 3))

    for cmd in path_cmds:
        op = cmd[0]
        if op == "m":
            if len(line) >= 2:
                out.append(line)
            line = [pt(cmd[1])]
        elif op == "l":
            line.append(pt(cmd[1]))
        elif op == "c" and line:
            p0 = np.array(line[-1])
            c1, c2, p3 = (np.array(pt(p)) for p in cmd[1:4])
            for t in np.linspace(0, 1, geopdf.BEZIER_STEPS + 1)[1:]:
                b = (
                    (1 - t) ** 3 * p0
                    + 3 * (1 - t) ** 2 * t * c1
                    + 3 * (1 - t) * t**2 * c2
                    + t**3 * p3
                )
                line.append((float(b[0]), float(b[1])))
        elif op == "h" and line:
            line.append(line[0])
    if len(line) >= 2:
        out.append(line)
    return out


def _label_box(page, spec: dict, height: float):
    """The zone label's box in PDF user space (a point for ``label_at``)."""
    if spec.get("label_at"):
        x, y = spec["label_at"]
        return shapely.Point(float(x), height - float(y))
    word = str(spec.get("label") or spec["name"]).split()[0]
    words = [
        w
        for w in page.extract_words(extra_attrs=["non_stroking_color", "size"])
        if w["text"] == word
    ]
    if not words:
        raise RegistryError(f"label {word!r} ({spec['name']}) not found on the page")
    # The zone's own label is printed in its colour (a road may share the word);
    # otherwise the largest print.
    w = max(
        words,
        key=lambda w: (
            geopdf._matches(w.get("non_stroking_color"), spec["rgb"], 0.02),
            float(w.get("size") or 0),
        ),
    )
    return shapely.box(w["x0"], height - w["bottom"], w["x1"], height - w["top"])


def _chained_zone(parts: list, label, max_gap: float, name: str):
    """The face of the joined linework that the label marks: the smallest face
    holding the label's centre, else the face under most of the label (a long
    label runs past a small zone's outline)."""
    lines = [shapely.LineString(p) for p in parts if len(set(p)) >= 2]
    merged = shapely.line_merge(shapely.union_all(lines))
    pieces = list(shapely.get_parts(merged))
    ends: dict[tuple[float, float], int] = {}
    for piece in pieces:
        if piece.is_closed:
            continue
        for xy in (piece.coords[0], piece.coords[-1]):
            key = (round(xy[0], 3), round(xy[1], 3))
            ends[key] = ends.get(key, 0) + 1
    open_ends = [np.array(k) for k, n in ends.items() if n == 1]
    bridges = []
    while len(open_ends) >= 2:
        a = open_ends.pop(0)
        d = [float(np.hypot(*(a - b))) for b in open_ends]
        k = int(np.argmin(d))
        if d[k] > max_gap:
            continue
        b = open_ends.pop(k)
        bridges.append(shapely.LineString([a, b]))
    faces = list(shapely.get_parts(shapely.polygonize(pieces + bridges)))
    holding = [f for f in faces if f.contains(label.centroid)]
    if holding:
        return min(holding, key=lambda f: f.area)
    under = [(shapely.intersection(f, label).area, f) for f in faces]
    under = [(a, f) for a, f in under if a > 0]
    if not under:
        raise RegistryError(f"no closed outline of {name!r} around its label")
    return max(under, key=lambda t: t[0])[1]


def page_zones(path: Path, params: dict) -> dict[str, object]:
    """Zone name -> polygon in PDF page coordinates (y up)."""
    import pdfplumber

    tol = float(params.get("color_tolerance", 0.015))
    specs = [(s, "fill", "non_stroking_color") for s in params.get("fills") or []] + [
        (s, "stroke", "stroking_color") for s in params.get("strokes") or []
    ]
    out: dict[str, object] = {}
    with pdfplumber.open(path) as pdf:
        page = pdf.pages[int(params.get("page", 0))]
        height = float(page.height)
        objs = page.curves + page.rects
        for spec, flag, key in specs:
            if flag == "stroke" and spec.get("chain", params.get("chain", False)):
                parts = [
                    line
                    for c in page.curves + page.lines + page.rects
                    if c.get(flag) and geopdf._matches(c.get(key), spec["rgb"], tol)
                    for line in _polylines(c.get("path") or _rect_path(c), height)
                ]
                if not parts:
                    raise RegistryError(
                        f"no {flag} of colour {spec['rgb']} ({spec['name']})"
                    )
                out[spec["name"]] = _chained_zone(
                    parts,
                    _label_box(page, spec, height),
                    float(params.get("max_gap", 80)),
                    spec["name"],
                )
                continue
            parts = []
            for c in objs:
                if not c.get(flag) or not geopdf._matches(c.get(key), spec["rgb"], tol):
                    continue
                rings = geopdf._flatten(c.get("path") or _rect_path(c), height)
                polys = [shapely.Polygon(r) for r in rings if len(r) >= 3]
                if polys:
                    geom = polys[0]
                    for p in polys[1:]:
                        geom = shapely.symmetric_difference(geom, p)
                    parts.append(shapely.make_valid(geom))
            if not parts:
                raise RegistryError(
                    f"no {flag} of colour {spec['rgb']} ({spec['name']})"
                )
            out[spec["name"]] = shapely.union_all(parts)
    return out


def _rect_path(c) -> list:
    return [
        ("m", (c["x0"], c["top"])),
        ("l", (c["x1"], c["top"])),
        ("l", (c["x1"], c["bottom"])),
        ("l", (c["x0"], c["bottom"])),
        ("h",),
    ]


def _road_points(path: Path, params: dict) -> np.ndarray:
    """Points every ``road_step`` page units along the map's road strokes."""
    import pdfplumber

    tol = float(params.get("color_tolerance", 0.015))
    step = float(params.get("road_step", 2.0))
    lines = []
    with pdfplumber.open(path) as pdf:
        page = pdf.pages[int(params.get("page", 0))]
        height = float(page.height)
        for c in page.curves + page.lines:
            if not c.get("stroke"):
                continue
            width = round(float(c.get("linewidth") or 0), 2)
            for spec in params["road_strokes"]:
                if (
                    "width" in spec and abs(width - float(spec["width"])) > 0.01
                ) or not geopdf._matches(c.get("stroking_color"), spec["rgb"], tol):
                    continue
                lines += [
                    shapely.LineString(p)
                    for p in _polylines(c.get("path") or [], height)
                    if len(set(p)) >= 2
                ]
                break
    if not lines:
        raise RegistryError("register: roads — no road strokes matched road_strokes")
    return np.vstack(
        [shapely.get_coordinates(shapely.segmentize(g, step)) for g in lines]
    )


def _tiger_road_points(paths: list[Path], step_m: float = 30.0) -> np.ndarray:
    from pyogrio import raw

    from src.utils.geo.crs import to_equal_area

    geoms = []
    for p in paths:
        meta, _, geom, fields = raw.read(p, columns=["MTFCC"])
        mtfcc = dict(zip(list(meta["fields"]), fields, strict=True))["MTFCC"]
        geoms += [
            g
            for g, m in zip(shapely.from_wkb(geom), mtfcc, strict=True)
            if m and str(m).startswith("S1")
        ]
    ea = to_equal_area(np.array(geoms, dtype=object))
    return shapely.get_coordinates(shapely.segmentize(ea, step_m))


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    path = _path(bronze_dir, source)
    if not path.exists():
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    zones_page = page_zones(path, params)
    level0 = source.levels[0]
    close = float(params.get("close", 3))
    union = shapely.union_all(list(zones_page.values())).buffer(close).buffer(-close)
    step = float(params.get("edge_step", 1.0))
    container = ref.container(district.district_code, level0)
    if params.get("register_part_at"):
        at = shapely.Point(*params["register_part_at"])
        part = [g for g in shapely.get_parts(container) if g.contains(at)]
        if not part:
            raise RegistryError(
                f"{district.district_code} {source.id}: register_part_at "
                f"{params['register_part_at']} is in no part of the district"
            )
        container = part[0]
    notes: dict = {}
    try:
        reg = georef.register_outline(
            georef.outer_edge_points(union, step),
            container,
            y_down=False,
            max_rmse_m=float(params.get("max_rmse_m", 250)),
        )
        if params.get("register") == "roads":
            outline_rmse = reg.rmse_m
            reg = georef.register_points(
                _road_points(path, params),
                _tiger_road_points(
                    [
                        _edges_path(bronze_dir, source, fips)
                        for fips in params["counties"]
                    ]
                ),
                reg,
                max_rmse_m=float(params.get("max_road_rmse_m", 60)),
            )
            notes = {"registration": "roads", "outline_rmse_m": outline_rmse}
    except ValueError as exc:
        raise RegistryError(f"{district.district_code} {source.id}: {exc}") from exc
    traced = {
        n: shapely.make_valid(
            shapely.transform(g, lambda c: reg.to_lonlat(np.asarray(c)))
        )
        for n, g in zones_page.items()
    }
    zones, stats = snap.snap_to_blocks(traced, district.district_code, level0)
    rel = path.relative_to(bronze_dir.parent).as_posix()
    all_specs = (params.get("fills") or []) + (params.get("strokes") or [])
    level_of = {s["name"]: s.get("levels") for s in all_specs}
    gaps = {s["name"] for s in all_specs if s.get("gap")}
    out: list[RawZone] = []
    for zone_name, geom in sorted(zones.items()):
        if zone_name in gaps:
            continue
        for level in level_of.get(zone_name) or source.levels:
            if level not in source.levels:
                continue
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=zone_name,
                    geometry=geom,
                    method=params.get("method", "pdf_vector_georeferenced"),
                    accuracy_class=params.get(
                        "accuracy_class", "derived_from_official_map"
                    ),
                    boundary_vintage=params["boundary_vintage"],
                    currency_status=params["currency_status"],
                    source_url=params["url"],
                    source_publisher=params.get("publisher", "district"),
                    retrieved_on=retrieved_on(rel),
                    positional_rmse_m=reg.rmse_m,
                    notes={
                        "registration_pairs": reg.pairs,
                        **notes,
                        **({"gaps": sorted(gaps)} if gaps else {}),
                        **snap.notes(stats, zone_name),
                    },
                )
            )
    return out
