"""Zones traced from a slide deck's per-school maps, placed by their roads.

Some districts publish an adopted rezoning only as a slide deck: one slide
per school with a screenshot of the district's routing map, the school's
current zone and its new zone drawn over each other as translucent fills on a
street basemap, with no coordinates, scale or legend (Effingham County's
"Final 26 Elementary School Redistricting", a published Google Slides deck).
The deck's embedded images are fetched at their original size.

Each image is traced and placed on its own:

1. every pixel is classified into the image's ``fills`` (name -> RGB: the
   basemap ground, current zone only, both, new zone only ...), voting in a
   ``window`` so roads, labels and hatching under a fill do not break it
   (``_digitize.raster.vote_classes``; ``ignore_boxes`` are the bounding
   boxes of round markers to skip, each masked as its inscribed ellipse).
   A numbered marker or callout inside one fill takes that fill. One on a
   boundary hides the line: by default (``markers: nearest``) each side takes
   the part of the marker nearer to it, and the pixels this split adds to the
   zone are kept as a guess (see below); ``markers: hidden`` leaves it out.
   A marker that only touches a zone line the image draws beside it, not
   under it, would be split all the same: its ``ignore_boxes`` entry names
   the fill it lies in as a fifth element (``[x0, y0, x1, y1, current]``),
   and it takes that fill, read rather than guessed. A
   drawn line (unclassified and narrower than about ``2 * LINE_PX`` pixels)
   is split the same way, so a line between two fills of one zone is inside
   it;
2. the school's new zone is the union of the ``zone_fills``: specks dropped,
   holes filled, polygonized in pixels;
3. the image is placed by control points (``_digitize.roads``): ``gcps``,
   road junctions read off the image (pixel column, row) and located on the
   TIGER/Line 2020 EDGES of ``counties`` by their street names, give a north-up
   ``fit``: ``similarity`` (one scale, the default) or ``axes`` (a scale per
   axis, for a screenshot pasted at the wrong aspect).
   ``refine: roads`` then fits the image's own road lines to TIGER by
   iterative closest point (``refine_keeps``: the shares of closest pairs kept
   in each pass, default 0.5 then 0.6), for an image sharp enough to show them.
   ``refine: current_zone`` instead fits the edge of the school's current zone
   as the slide draws it (``current_fills``) to the same school's zone in the
   base layer (``current_zone`` names another school, default ``zone``): for a
   faint basemap whose current lines are those of the base. The control points
   must stay within ``max_gcp_shift_m`` (default 80) of the refined fit, and a
   control point more than ``max_gcp_residual_m`` (default 60) off the start is
   refused. ``within`` ([lon0, lat0, lon1, lat1]) clips the image's zone to a
   box, for a move drawn only on the losing school's map. Every image's zone is
   clipped to the district.

The images overlap and each covers only part of the district, so the new
zones are applied to a ``base_copy`` (the district's older layer, one of its
``second_copies``) rather than tiled from scratch. The base is made a coverage
first: where its per-school maps overlap along a shared line (by under 4 m in
Effingham's), the strip goes to the first school by name. Every move appears on the
receiving school's map as part of its new zone, so by default an image gives
gains only: a gain is where the image's new zone lies outside its school's
base zone, and it is taken from every other zone, or only from the zones
listed in ``gain_from`` (for a map that also draws the school's current zone
against neighbours the change leaves alone). An image with ``mode:
full`` also gives losses: where the school's base zone, inside the image
frame, lies outside the new zone. A loss no gain claims goes to ``loss_to``
(an area the receiving school's map does not bound, such as Meldrim on Sand
Hill's map) or else to the neighbouring zone with the longest shared edge.

Differences narrower than twice ``min_change_m`` (default 40 m) are the two
drawings disagreeing along an unchanged line, not a change: they are opened
away (``buffer(-r).buffer(+r)``), and what survives is grown back by
``grow_m`` inside the original difference, so a real change keeps its full
shape. A move needs both maps where both show it: a gain is dropped where the
base owner's own image still shows the area as its new zone (the report's
``disputed_km2``). A deck puts its numbered markers on the areas that move,
often across a line, so the split of a marker is a guess that stands only
where no other map draws the area: a guessed gain is dropped where any other
school's image shows or guesses it as that school's (``overruled_km2``; what
is kept is ``guessed_km2``). A guess never disputes another image's gain.
Two schools' gains overlapping by more than
``max_conflict_km2`` (default 0.05) stop the build. The base lines stand
wherever the deck agrees with them, so unchanged edges keep their vector
precision. Detached slivers of a zone left over (narrower than twice
``min_change_m``) go to the neighbour sharing the longest edge; a larger
piece of a school's old zone that the changes cut off and surround with one
other school (a thick drawn line between two parts of that school's new zone)
goes to it, unless the piece's own school's map still shows it as its own.

A new school's zone (``Creekside`` in 2026-27) is a gain from nothing: listed
under the district's ``held_new_schools`` while the schools dimension lacks
the school, its area is withheld as a gap by the transform.

``positional_rmse_m`` of a zone is the worst of the base's own error and the
placements of the images that changed it (its own and those whose gains or
losses touched it): the road fit's trimmed RMS where refined by roads, the
fit's own trimmed residual against the base where refined by current zone (a
consistency measure, not an independent one), else the control points'
residual RMS, never less than one image pixel. A zone no image changed keeps
the base's line and so its method, accuracy class, error, source and dates.

``sources.yaml`` zone entry::

    - id: deck_2026_27
      adapter: slide_zones
      url: https://docs.google.com/presentation/d/e/.../pub   # the deck
      levels: [elementary]
      publisher: district
      currency_status: current_stated
      boundary_vintage: "..."
      base_copy: county_gis_elementary     # a second_copies id
      currency: {SANDHILL: stale_known_changes}   # optional per-zone override
      counties: ["13103"]
      images:
        - zone: SPRINGFIELD                 # the base layer's name for S
          slide: 25
          url: https://lh7-us.googleusercontent.com/docs/...=s0
          fills: {ground: [239, 238, 235], current: [244, 215, 217],
                  both: [228, 198, 214], new: [223, 219, 235]}
          zone_fills: [both, new]
          mode: gain                        # or full (gains and losses)
          loss_to: MARLOW                   # optional, with mode: full
          gain_from: [GUYTON]               # optional: gains only from these
          min_share_of_zone: 0.01           # drop smaller traced pieces
          markers: nearest                  # the default, or hidden (step 1)
          gcps:                             # [[column, row], [lon, lat]]
            - [[795, 1343], [-81.31872, 32.3663]]    # SR 21 x SR 119
            - [[225, 1711], [-81.39265, 32.33032]]   # SR 17 x SR 119
            - [[1272, 1652], [-81.25759, 32.33562]]  # SR 21 x Ebenezer Rd
          refine: roads                     # optional
"""

from __future__ import annotations

import io
import re
from pathlib import Path

import numpy as np
import shapely
from PIL import Image
from scipy import ndimage

from src.etl.education.school_zones._digitize import raster, roads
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
from src.utils.geo.crs import from_equal_area, to_equal_area

name = "slide_zones"
TIGER = "https://www2.census.gov/geo/tiger/TIGER2020"
MAGIC = (b"\x89PNG", b"\xff\xd8\xff", b"GIF8", b"RIFF")
BORDER_PX = 3  # an image's frame, shrunk: its edge pixels are not evidence
MARKER_PX = 4  # edge this close to a marker (a small unclassified blob) is not evidence
MARKER_MAX_SHARE = 0.03  # larger unclassified blobs are basemap, not markers
MIN_PIECE_KM2 = 0.005  # changes smaller than this are dropped
LINE_PX = 6  # a drawn line is narrower than about 2 x this many pixels


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _image_path(bronze_dir: Path, source: ZoneSource, img: dict) -> Path:
    return bronze_dir / f"{source.id}__slide{img['slide']}_{_slug(img['zone'])}.img"


def _edges_path(bronze_dir: Path, source: ZoneSource, fips: str) -> Path:
    return bronze_dir / f"{source.id}__tl_2020_{fips}_edges.zip"


def _check_image(content: bytes) -> None:
    if not content.startswith(MAGIC):
        raise FetchError(f"not an image: {content[:40]!r}")


def _check_zip(content: bytes) -> None:
    if not content.startswith(b"PK"):
        raise FetchError("not a zip archive")


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    for img in source.params["images"]:
        fetcher.fetch(
            img["url"], _image_path(bronze_dir, source, img), validate=_check_image
        )
    for fips in source.params["counties"]:
        fetcher.fetch(
            f"{TIGER}/EDGES/tl_2020_{fips}_edges.zip",
            _edges_path(bronze_dir, source, fips),
            validate=_check_zip,
        )


def load_rgb(path: Path) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(path.read_bytes())).convert("RGB"))


def _ellipse(shape: tuple[int, int], box) -> np.ndarray:
    """The ellipse inscribed in ``box`` ([x0, y0, x1, y1]): the box's corners
    still show the map."""
    x0, y0, x1, y1 = box[:4]
    rows, cols = np.ogrid[: shape[0], : shape[1]]
    cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
    return ((cols + 0.5 - cx) / rx) ** 2 + ((rows + 0.5 - cy) / ry) ** 2 <= 1.0


def _ignore(shape: tuple[int, int], img: dict) -> np.ndarray:
    """The round markers inside ``ignore_boxes``, each its box's inscribed
    ellipse."""
    out = np.zeros(shape, dtype=bool)
    for box in img.get("ignore_boxes") or []:
        out |= _ellipse(shape, box)
    return out


def _labels(rgb: np.ndarray, img: dict, straddle: str = "hidden") -> np.ndarray:
    """Per-pixel fill index (``vote_classes``). An ``ignore_boxes`` entry with
    a fifth element, a fill name, is a marker the image shows wholly inside
    that fill (the zone line visibly passes beside it, not under it): it takes
    that fill whatever the markers mode, read from the image, not guessed."""
    names = list(img["fills"])
    labels = raster.vote_classes(
        rgb,
        [tuple(img["fills"][n]) for n in names],
        tolerance=float(img.get("tolerance", 18)),
        window=int(img.get("window", 15)),
        min_share=float(img.get("min_share", 0.2)),
        ignore=_ignore(rgb.shape[:2], img),
        straddle=straddle,
        max_blob=int(MARKER_MAX_SHARE * rgb.shape[0] * rgb.shape[1]),
        line_px=LINE_PX,
    )
    for box in img.get("ignore_boxes") or []:
        if len(box) == 4:
            continue
        if len(box) != 5 or box[4] not in names:
            raise RegistryError(
                f"ignore box {box}: a fifth element must name one of the fills {names}"
            )
        labels[_ellipse(rgb.shape[:2], box)] = names.index(box[4])
    return labels


def _markers(img: dict, where: str) -> str:
    mode = img.get("markers", "nearest")
    if mode not in ("nearest", "hidden"):
        raise RegistryError(f"{where}: markers {mode!r} is not nearest or hidden")
    return mode


def trace_zone(
    rgb: np.ndarray,
    img: dict,
    where: str,
    key: str = "zone_fills",
    markers: str = "hidden",
    guessed: bool = False,
):
    """The image's new zone (``zone_fills``, or the fills named by ``key``) as a
    polygon in pixel coordinates; a marker or drawn line on the zone's edge is
    left out (``markers="hidden"``) or split with its neighbours
    (``"nearest"``). With ``guessed``, also the part of it that only the split
    gives: pixels the image does not show as the zone's fill, nor enclosed by
    it."""
    names = list(img["fills"])
    unknown = sorted(set(img[key]) - set(names))
    if unknown:
        raise RegistryError(f"{where}: {key} {unknown} are not fills")
    idx = [names.index(n) for n in img[key]]
    hidden = _labels(rgb, img)
    labels = hidden if markers == "hidden" else _labels(rgb, img, markers)
    zone = np.isin(labels, idx)
    zone = ndimage.binary_opening(zone, iterations=int(img.get("open_px", 3)))
    comp, n = ndimage.label(zone)
    if n == 0:
        raise RegistryError(f"{where}: no pixels of {img[key]}")
    sizes = ndimage.sum(np.ones_like(comp), comp, index=np.arange(1, n + 1))
    keep = np.nonzero(sizes >= float(img.get("min_share_of_zone", 0.01)) * sizes.sum())[
        0
    ]
    zone = ndimage.binary_fill_holes(np.isin(comp, keep + 1))
    poly = raster.polygonize(np.where(zone, 0, -1).astype(np.int32), lambda c: c)[0]
    if not guessed:
        return poly
    guess = zone & ~ndimage.binary_fill_holes(np.isin(hidden, idx))
    if not guess.any():
        return poly, shapely.Polygon()
    return poly, raster.polygonize(
        np.where(guess, 0, -1).astype(np.int32), lambda c: c
    )[0]


def _frame(rgb: np.ndarray):
    h, w = rgb.shape[:2]
    b = BORDER_PX
    return shapely.box(b, b, w - b, h - b)


def _road_points(bronze_dir: Path, source: ZoneSource) -> np.ndarray:
    return roads.tiger_road_points(
        [_edges_path(bronze_dir, source, f) for f in source.params["counties"]]
    )


def _image_uv(rgb: np.ndarray, img: dict) -> np.ndarray:
    uv = roads.road_pixels(rgb)
    return uv[:: int(img.get("road_step", 3))]


def _current_edge(rgb: np.ndarray, img: dict, where: str) -> np.ndarray:
    """Points every 2 px along the image's current-zone edge, leaving out the
    image border (a zone the frame cuts is not drawn there) and the edge around
    markers (small unclassified blobs, and ``ignore_boxes``: a marker on the
    boundary hides the line)."""
    region = trace_zone(rgb, img, where, key="current_fills")
    h, w = rgb.shape[:2]
    m = 3 * BORDER_PX
    pts = shapely.get_coordinates(shapely.segmentize(shapely.boundary(region), 2.0))
    inner = (
        (pts[:, 0] > m) & (pts[:, 0] < w - m) & (pts[:, 1] > m) & (pts[:, 1] < h - m)
    )
    comp, n = ndimage.label(_labels(rgb, img) < 0)
    sizes = np.bincount(comp.ravel())
    small = np.nonzero(sizes < MARKER_MAX_SHARE * comp.size)[0]
    marker = np.isin(comp, small[small > 0]) | _ignore(rgb.shape[:2], img)
    hidden = ndimage.binary_dilation(marker, iterations=MARKER_PX)
    rows = np.clip(pts[:, 1].astype(int), 0, h - 1)
    cols = np.clip(pts[:, 0].astype(int), 0, w - 1)
    return pts[inner & ~hidden[rows, cols]]


def _base_points(geom_ll) -> np.ndarray:
    tr = roads.transformer(roads.LONLAT, roads.WEB_MERCATOR)

    def _wm(c: np.ndarray) -> np.ndarray:
        x, y = tr.transform(c[:, 0], c[:, 1])
        return np.column_stack([x, y])

    wm = shapely.transform(shapely.boundary(geom_ll), _wm)
    return shapely.get_coordinates(shapely.segmentize(wm, 10.0))


def place(
    rgb: np.ndarray, img: dict, road_pts, where: str, base_ll: dict | None = None
) -> roads.Placement:
    gcps = img.get("gcps") or []
    try:
        affine, resid = roads.fit_control_points(gcps, fit=img.get("fit", "similarity"))
    except ValueError as exc:
        raise RegistryError(f"{where}: {exc}") from exc
    limit = float(img.get("max_gcp_residual_m", 60))
    if resid.max() > limit:
        raise RegistryError(
            f"{where}: control point {int(resid.argmax())} is {resid.max():.0f} m "
            f"off the fit (limit {limit:g} m)"
        )
    lat = float(np.mean([g[1][1] for g in gcps]))
    floor = roads.pixel_metres(affine, lat)
    refine = img.get("refine")
    if refine not in (None, "roads", "current_zone"):
        raise RegistryError(f"{where}: refine {refine!r} is not roads or current_zone")
    if refine is None:
        rms = float(np.sqrt(np.mean(resid**2)))
        return roads.Placement(
            affine=affine,
            rmse_m=round(max(rms, floor), 1),
            within_10m=None,
            pairs=len(gcps),
        )
    if refine == "roads":
        keeps = tuple(float(k) for k in img.get("refine_keeps", (0.5, 0.6)))
        placement = roads.refine(_image_uv(rgb, img), road_pts, affine, keeps=keeps)
    else:
        # The deck draws each school's current zone: fit its edge to the same
        # school's zone in the base layer.
        zone = img.get("current_zone", img["zone"])
        if not base_ll or zone not in base_ll:
            raise RegistryError(f"{where}: no base zone {zone!r} to place by")
        keeps = tuple(float(k) for k in img.get("refine_keeps", (0.5, 0.7)))
        placement = roads.refine(
            _current_edge(rgb, img, where),
            _base_points(base_ll[zone]),
            affine,
            keeps=keeps,
        )
        placement.within_10m = None
    shift = roads.control_residuals(placement.affine, gcps)
    cap = float(img.get("max_gcp_shift_m", 80))
    if shift.max() > cap:
        raise RegistryError(
            f"{where}: the {refine} fit moves control point {int(shift.argmax())} "
            f"{shift.max():.0f} m (limit {cap:g} m)"
        )
    placement.rmse_m = round(max(placement.rmse_m, floor), 1)
    return placement


def _within(geom, bbox):
    """``geom`` (lon/lat) clipped to ``bbox`` ([lon0, lat0, lon1, lat1])."""
    return geom if not bbox else shapely.intersection(geom, shapely.box(*bbox))


def _clean(diff, min_change_m: float, grow_m: float):
    """``diff`` (EPSG:5070) without the parts narrower than 2 x
    ``min_change_m``; what survives is grown back ``grow_m`` inside ``diff``."""
    diff = shapely.make_valid(diff)
    if diff.is_empty:
        return diff
    core = shapely.buffer(shapely.buffer(diff, -min_change_m), min_change_m)
    if core.is_empty:
        return core
    kept = shapely.intersection(shapely.buffer(core, grow_m), diff)
    parts = [
        p
        for p in shapely.get_parts(shapely.make_valid(kept))
        if p.geom_type == "Polygon" and p.area >= MIN_PIECE_KM2 * 1e6
    ]
    return shapely.union_all(parts) if parts else shapely.Polygon()


def _base_zones(district: District, source: ZoneSource, bronze_dir: Path, ctx):
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        get_adapter,
    )

    want = source.params["base_copy"]
    base_source = next((c for c in district.copies if c.id == want), None)
    if base_source is None:
        raise RegistryError(
            f"{district.district_code} {source.id}: base_copy {want!r} is not "
            "among the district's second_copies"
        )
    level = source.levels[0]
    out: dict[str, object] = {}
    meta: dict[str, RawZone] = {}
    for raw_zone in get_adapter(base_source.adapter).extract(
        district, base_source, bronze_dir, ctx
    ):
        if raw_zone.zone_level == level:
            prev = out.get(raw_zone.source_school_name)
            out[raw_zone.source_school_name] = (
                raw_zone.geometry
                if prev is None
                else shapely.union(prev, raw_zone.geometry)
            )
            meta.setdefault(raw_zone.source_school_name, raw_zone)
    return out, meta


def assemble(
    base: dict[str, object],
    images: list[dict],
    *,
    min_change_m: float = 40.0,
    grow_m: float = 60.0,
    max_conflict_km2: float = 0.05,
) -> tuple[dict[str, object], dict]:
    """Apply the images' changes to ``base`` (all EPSG:5070).

    ``images``: dicts with ``zone``, ``mode`` (full|gain), ``traced`` (the
    image's new zone), ``frame`` (the image's footprint) and optionally
    ``guessed`` (the part of ``traced`` only the split of edge markers gives)
    and ``gain_from`` (the only zones it may take area from). A move needs
    both maps: where the base owner's own image still shows an area as its
    new zone, another school's gain there is dropped (the maps disagree, and
    the base line stands); a guessed gain is also dropped where any other
    school's image shows or guesses the area as its own. Two schools' gains overlapping
    by more than ``max_conflict_km2`` are an error. Returns the new zones and
    a report: per image the gain, disputed, overruled, guessed and loss km2,
    the lost area no gain claimed and where it went, the gain conflicts, and
    which images touched each zone.
    """
    zones = _coverage({n: shapely.make_valid(g) for n, g in base.items()})
    base_cov = dict(zones)
    for i, im in enumerate(images):
        unknown = sorted(set(im.get("gain_from") or []) - set(zones))
        if unknown:
            raise RegistryError(
                f"image {i} ({im['zone']}): gain_from {unknown} is no zone"
            )
    gains: list[tuple[str, object, int]] = []
    losses: list[tuple[str, object, int]] = []
    report: dict = {"images": [], "touched": {}}
    for i, im in enumerate(images):
        own = zones.get(im["zone"], shapely.Polygon())
        gain = shapely.difference(im["traced"], own)
        if im.get("gain_from"):
            gain = shapely.intersection(
                gain, shapely.union_all([zones[z] for z in im["gain_from"]])
            )
        gain = _clean(gain, min_change_m, grow_m)
        loss = shapely.Polygon()
        if im.get("mode", "gain") == "full":
            loss = _clean(
                shapely.difference(
                    shapely.intersection(own, im["frame"]), im["traced"]
                ),
                min_change_m,
                grow_m,
            )
        gains.append((im["zone"], gain, i))
        losses.append((im["zone"], loss, i))
        report["images"].append(
            {
                "zone": im["zone"],
                "gain_km2": round(gain.area / 1e6, 3),
                "loss_km2": round(loss.area / 1e6, 3),
            }
        )
    # The split of an edge marker is a guess: it never disputes another gain.
    seen = [
        shapely.difference(im["traced"], im.get("guessed", shapely.Polygon()))
        for im in images
    ]
    # A move needs the losing school's own map not to claim the area still.
    base_owner_claims = {
        i: shapely.intersection(seen[i], zones.get(im["zone"], shapely.Polygon()))
        for i, im in enumerate(images)
    }
    checked = []
    for n, g, i in gains:
        entry = report["images"][i]
        if g.is_empty:
            entry.update(disputed_km2=0.0, overruled_km2=0.0, guessed_km2=0.0)
            checked.append((n, g, i))
            continue
        disputed = shapely.union_all(
            [
                shapely.intersection(g, claim)
                for j, claim in base_owner_claims.items()
                if images[j]["zone"] != n and not claim.is_empty
            ]
        )
        # A guessed gain yields to any other school's map that shows the area,
        # or guesses it too (then neither map shows it, and the base stands).
        guessed = shapely.intersection(g, images[i].get("guessed", shapely.Polygon()))
        overruled = shapely.intersection(
            guessed,
            shapely.union_all([im["traced"] for im in images if im["zone"] != n]),
        )
        kept = _clean(
            shapely.difference(g, shapely.union(disputed, overruled)),
            min_change_m,
            grow_m,
        )
        entry["disputed_km2"] = round(shapely.difference(disputed, kept).area / 1e6, 3)
        entry["overruled_km2"] = round(
            shapely.difference(overruled, kept).area / 1e6, 3
        )
        entry["guessed_km2"] = round(shapely.intersection(guessed, kept).area / 1e6, 3)
        checked.append((n, kept, i))
    gains = checked
    conflicts = []
    for a_i, (na, ga, ia) in enumerate(gains):
        for nb, gb, ib in gains[a_i + 1 :]:
            if na == nb or ga.is_empty or gb.is_empty:
                continue
            ov = shapely.intersection(ga, gb).area
            if ov > 1.0:
                conflicts.append((ia, na, ib, nb, round(ov / 1e6, 4)))
    report["conflicts"] = conflicts
    big = [c for c in conflicts if c[4] > max_conflict_km2]
    if big:
        raise RegistryError(
            "two images give the same area to different schools "
            f"(image, zone, image, zone, km2): {big}"
        )
    touched: dict[str, set[int]] = {}
    for n, g, i in gains:
        if g.is_empty:
            continue
        touched.setdefault(n, set()).add(i)
        for other in list(zones):
            # A shared edge is not a change: only area taken counts.
            if other != n and shapely.intersection(zones[other], g).area > 1.0:
                touched.setdefault(other, set()).add(i)
                zones[other] = shapely.difference(zones[other], g)
        zones[n] = shapely.union(zones.get(n, shapely.Polygon()), g)
    claimed = shapely.union_all([g for _, g, _ in gains if not g.is_empty])
    for n, lost, i in losses:
        if lost.is_empty:
            continue
        touched.setdefault(n, set()).add(i)
        rest = shapely.difference(lost, claimed)
        zones[n] = shapely.difference(zones[n], lost)
        entry = report["images"][i]
        entry["unclaimed_loss_km2"] = round(rest.area / 1e6, 3)
        for piece in shapely.get_parts(shapely.make_valid(rest)):
            if piece.geom_type != "Polygon" or piece.area < 1.0:
                continue
            if images[i].get("loss_to"):
                to = images[i]["loss_to"]
                if to not in zones:
                    raise RegistryError(f"image {i} ({n}): loss_to {to!r} is no zone")
                zones[to] = shapely.union(zones[to], piece)
                touched.setdefault(to, set()).add(i)
                entry.setdefault("unclaimed_to", []).append(to)
                continue
            edge = shapely.boundary(piece)
            shared = {
                o: shapely.intersection(
                    edge, shapely.buffer(shapely.boundary(g), 1.0)
                ).length
                for o, g in zones.items()
                if o != n and not g.is_empty
            }
            to = max(shared, key=shared.get) if shared else None
            if to is None or shared[to] <= 0:
                raise RegistryError(
                    f"image {i} ({n}): a lost piece of {piece.area / 1e6:.3f} km2 "
                    "touches no other zone"
                )
            zones[to] = shapely.union(zones[to], piece)
            touched.setdefault(to, set()).add(i)
            entry.setdefault("unclaimed_to", []).append(to)
    report["touched"] = {n: sorted(v) for n, v in touched.items()}
    # The base was made a coverage: any overlap now is the changes' error.
    overlaps = []
    names = sorted(zones)
    for a_i, a in enumerate(names):
        for b in names[a_i + 1 :]:
            ov = shapely.intersection(zones[a], zones[b]).area
            if ov > 1.0:
                overlaps.append((a, b, round(ov / 1e6, 4)))
    if overlaps:
        raise RegistryError(f"assembled zones overlap: {overlaps}")
    zones = {n: _polygonal(g) for n, g in zones.items()}
    report["slivers_absorbed"] = 0
    for _ in range(5):  # a sliver handed on can leave its receiver a new one
        zones, moved = _absorb_slivers(zones, 2 * min_change_m)
        report["slivers_absorbed"] += moved
        if not moved:
            break
    own_claims = {
        n: shapely.union_all(
            [seen[i] for i, im in enumerate(images) if im["zone"] == n]
        )
        for n in zones
    }
    zones, report["enclaves_absorbed"] = _absorb_enclaves(zones, base_cov, own_claims)
    # Sealing cracks can leave centimetre overlaps: the result is a coverage.
    zones = _coverage(zones)
    return {n: g for n, g in zones.items() if not g.is_empty}, report


def _absorb_enclaves(
    zones: dict[str, object], base: dict[str, object], own_claims: dict[str, object]
) -> tuple[dict[str, object], list[dict]]:
    """A piece of a school's base zone that the changes cut off from it and
    surround with one other school's zone (apart from the district edge and
    gaps) goes to that school: typically a thick drawn line between two parts
    of the other school's new zone, which its map shows as a line, not a fill.
    It stays where the piece's own school's map shows it as that school's new
    zone (the maps disagree, and the base stands), and a detached part the
    base already had is never moved. Returns the zones and what moved."""
    moved: list[dict] = []
    for name in sorted(zones):
        if name not in base:
            continue
        parts = sorted(shapely.get_parts(zones[name]), key=lambda p: -p.area)
        base_parts = sorted(shapely.get_parts(base[name]), key=lambda p: -p.area)
        base_detached = (
            shapely.union_all(base_parts[1:]) if len(base_parts) > 1 else None
        )
        claim = own_claims.get(name)
        keep = parts[:1]
        for part in parts[1:]:
            leftover = shapely.intersection(part, base[name]).area >= 0.99 * part.area
            was_detached = (
                base_detached is not None
                and shapely.intersection(part, base_detached).area > 0.5 * part.area
            )
            claimed = (
                claim is not None
                and shapely.intersection(part, claim).area > 0.1 * part.area
            )
            if not leftover or was_detached or claimed:
                keep.append(part)
                continue
            edge = shapely.buffer(shapely.boundary(part), 1.0)
            shared = {
                o: shapely.intersection(edge, shapely.boundary(g)).length
                for o, g in zones.items()
                if o != name and not g.is_empty
            }
            around = [o for o, length in shared.items() if length > 0]
            if len(around) != 1:
                keep.append(part)
                continue
            to = around[0]
            zones[to] = _polygonal(shapely.union(zones[to], part))
            moved.append({"from": name, "to": to, "km2": round(part.area / 1e6, 3)})
        zones[name] = shapely.union_all(keep)
    return zones, moved


def _coverage(zones: dict[str, object]) -> dict[str, object]:
    """``zones`` without overlaps: a base drawn one map per school overlaps
    its neighbours along shared lines (Effingham's 2022 maps, by under 4 m);
    each overlap goes to the first school by name, so a lookup there names one
    school and every overlap after the changes is theirs."""
    out: dict[str, object] = {}
    taken = shapely.Polygon()
    for name in sorted(zones):
        piece = shapely.difference(_polygonal(zones[name]), taken)
        polys = [
            p
            for p in shapely.get_parts(shapely.make_valid(piece))
            if p.geom_type == "Polygon" and p.area > 0
        ]
        out[name] = shapely.union_all(polys) if polys else shapely.Polygon()
        taken = shapely.union(taken, out[name])
    return out


def _to_lonlat(geom):
    """``geom`` (EPSG:5070) in lon/lat and valid. Reprojection can pinch a
    ring where two vertices nearly meet; ``make_valid`` then leaves
    zero-area crumbs, which are dropped."""
    ll = shapely.make_valid(from_equal_area(geom))
    parts = [
        p
        for p in shapely.get_parts(ll)
        if p.geom_type == "Polygon" and to_equal_area(p).area >= 1.0
    ]
    return shapely.union_all(parts) if parts else ll


def _absorb_slivers(zones: dict[str, object], max_width_m: float) -> tuple[dict, int]:
    """Detached parts of a zone that are slivers (mean width under
    ``max_width_m`` or smaller than ``MIN_PIECE_KM2``), left where two drawings
    of one line disagree, go to the neighbouring zone sharing the longest edge.
    A zone's largest part is never moved."""
    moved = 0
    for name in sorted(zones):
        parts = sorted(shapely.get_parts(zones[name]), key=lambda p: -p.area)
        keep = parts[:1]
        for part in parts[1:]:
            width = 2 * part.area / max(part.length, 1e-9)
            if width >= max_width_m and part.area >= MIN_PIECE_KM2 * 1e6:
                keep.append(part)
                continue
            edge = shapely.buffer(shapely.boundary(part), 1.0)
            shared = {
                o: shapely.intersection(edge, shapely.boundary(g)).length
                for o, g in zones.items()
                if o != name and not g.is_empty
            }
            to = max(shared, key=shared.get) if shared else None
            if to is None or shared[to] <= 0:
                keep.append(part)  # no neighbour to take it: never drop area
                continue
            zones[to] = _polygonal(shapely.union(zones[to], part))
            moved += 1
        zones[name] = shapely.union_all(keep) if keep else shapely.Polygon()
    return zones, moved


def _polygonal(geom):
    """The polygon parts of ``geom`` (differences leave lines and points), with
    zero-width cracks sealed (a 5 cm close and open, in EPSG:5070 metres)."""
    parts = [
        p
        for p in shapely.get_parts(shapely.make_valid(geom), return_index=False)
        for p in (shapely.get_parts(p) if p.geom_type.startswith("Multi") else [p])
        if p.geom_type == "Polygon" and p.area > 0
    ]
    if not parts:
        return shapely.Polygon()
    merged = shapely.union_all(parts)
    sealed = shapely.buffer(
        shapely.buffer(merged, 0.05, join_style="mitre"), -0.05, join_style="mitre"
    )
    return shapely.make_valid(sealed) if not sealed.is_empty else merged


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    where = f"{district.district_code} {source.id}"
    base_ll, base_meta = _base_zones(district, source, bronze_dir, ctx)
    road_pts = (
        _road_points(bronze_dir, source)
        if any(img.get("refine") == "roads" for img in params["images"])
        else None
    )
    images, fits = [], []
    for img in params["images"]:
        at = f"{where} slide {img['slide']} ({img['zone']})"
        path = _image_path(bronze_dir, source, img)
        if not path.exists():
            raise RegistryError(f"{at}: no bronze — run download.py")
        rgb = load_rgb(path)
        markers = _markers(img, at)
        traced_px, guessed_px = trace_zone(rgb, img, at, markers=markers, guessed=True)
        placement = place(rgb, img, road_pts, at, base_ll)

        def _placed(px, img=img, placement=placement):
            return to_equal_area(
                _within(
                    shapely.make_valid(shapely.transform(px, placement.to_lonlat)),
                    img.get("within"),
                )
            )

        images.append(
            {
                "zone": img["zone"],
                "mode": img.get("mode", "gain"),
                "loss_to": img.get("loss_to"),
                "gain_from": img.get("gain_from"),
                "traced": _placed(traced_px),
                # What only the split of edge markers put in the zone.
                "guessed": _placed(guessed_px),
                "frame": to_equal_area(
                    shapely.transform(_frame(rgb), placement.to_lonlat)
                ),
            }
        )
        fits.append(
            {
                "slide": img["slide"],
                "zone": img["zone"],
                "placement": img.get("refine") or "gcps",
                "rmse_m": placement.rmse_m,
                "control_points": len(img.get("gcps") or []),
            }
        )
    # A deck map runs past the district line (roads, the river); only the
    # district can change hands.
    container = to_equal_area(ref.container(district.district_code, source.levels[0]))
    for im in images:
        im["traced"] = shapely.intersection(im["traced"], container)
        im["guessed"] = shapely.intersection(im["guessed"], container)
    zones, report = assemble(
        {n: to_equal_area(g) for n, g in base_ll.items()},
        images,
        min_change_m=float(params.get("min_change_m", 40)),
        grow_m=float(params.get("grow_m", 60)),
        max_conflict_km2=float(params.get("max_conflict_km2", 0.05)),
    )
    rel = _image_path(bronze_dir, source, params["images"][0]).relative_to(
        bronze_dir.parent
    )
    out: list[RawZone] = []
    for zone_name, geom in sorted(zones.items()):
        idx = report["touched"].get(zone_name, [])
        base = base_meta.get(zone_name)
        rmses = [fits[i]["rmse_m"] for i in idx]
        if base is not None and base.positional_rmse_m is not None:
            rmses.append(base.positional_rmse_m)
        notes = {
            "base_copy": params["base_copy"],
            "images": [fits[i] for i in idx],
            "changes": [report["images"][i] for i in idx],
        }
        # A zone no image changed keeps the base's line, and so its method,
        # accuracy class and positional error.
        untouched = not idx and base is not None
        method = base.method if untouched else params.get("method", "raster_digitized")
        accuracy = (
            base.accuracy_class
            if untouched
            else params.get("accuracy_class", "derived_from_official_map")
        )
        currency = (params.get("currency") or {}).get(
            zone_name, params["currency_status"]
        )
        for level in source.levels:
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=zone_name,
                    geometry=_to_lonlat(geom),
                    method=method,
                    accuracy_class=accuracy,
                    # An untouched zone is the base map's, provenance and all.
                    boundary_vintage=(
                        base.boundary_vintage
                        if untouched
                        else params["boundary_vintage"]
                    ),
                    currency_status=base.currency_status if untouched else currency,
                    source_url=base.source_url if untouched else params["url"],
                    source_publisher=(
                        base.source_publisher
                        if untouched
                        else params.get("publisher", "district")
                    ),
                    retrieved_on=(
                        base.retrieved_on if untouched else retrieved_on(rel.as_posix())
                    ),
                    positional_rmse_m=max(rmses) if rmses else None,
                    notes=notes,
                )
            )
    return out
