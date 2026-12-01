"""Raster zone maps: build the image, classify its colours, polygonize classes.

``pdf_mosaic`` reassembles a map image a PDF stores as stacked strips (ArcMap
GeoPDF exports do), in page coordinates. pdfminer reports each strip's box but
not the sign of its transform, so the strips' row order is decided from the
data: neighbouring strips overlap by a row, and the orientation whose
overlapping rows agree is the drawn one.

``classify`` labels each pixel with the nearest legend colour (within a
tolerance; anything else — roads, labels, water, background — is -1), and
``clean`` drops specks. ``polygonize`` turns each class into polygons by row
runs (one rectangle per run, merged as a coverage), in pixel coordinates,
then maps them through a caller-supplied ``to_xy`` (pixel -> target CRS).
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import shapely
from scipy import ndimage


def pdf_mosaic(page, *, min_width: int = 1000) -> tuple[np.ndarray, dict]:
    """The page's strip-stored image as one RGB array plus its placement.

    Returns ``(rgb, placement)`` where ``placement`` holds ``x0`` and ``top``
    (pdfplumber page coordinates of pixel (0, 0)'s corner) and ``px`` (page
    units per pixel).
    """
    strips = [
        im
        for im in page.images
        if im["srcsize"][0] >= min_width and im.get("bits") == 8
    ]
    if not strips:
        raise ValueError("no image strips on the page")
    width = max(im["srcsize"][0] for im in strips)
    strips = [im for im in strips if im["srcsize"][0] == width]
    strips.sort(key=lambda im: im["top"])
    px = (strips[0]["x1"] - strips[0]["x0"]) / width
    top0 = strips[0]["top"]
    arrays = []
    for im in strips:
        sw, sh = im["srcsize"]
        data = im["stream"].get_data()
        arrays.append(
            np.frombuffer(data, dtype=np.uint8)[: sw * sh * 3].reshape(sh, sw, 3)
        )
    rows = [int(round((im["top"] - top0) / px)) for im in strips]
    height = max(r + a.shape[0] for r, a in zip(rows, arrays, strict=True))

    def build(flip: bool) -> tuple[np.ndarray, float]:
        out = np.zeros((height, width, 3), dtype=np.uint8)
        mismatch = []
        for r, a in zip(rows, arrays, strict=True):
            a = a[::-1] if flip else a
            if r > 0 and out[r].any():
                mismatch.append(
                    float(np.abs(out[r].astype(int) - a[0].astype(int)).mean())
                )
            out[r : r + a.shape[0]] = a
        return out, float(np.mean(mismatch)) if mismatch else 0.0

    upright, m_up = build(False)
    flipped, m_flip = build(True)
    rgb = flipped if m_flip < m_up else upright
    return rgb, {"x0": strips[0]["x0"], "top": top0, "px": px, "flipped": m_flip < m_up}


def classify(
    rgb: np.ndarray, palette: list[tuple[int, int, int]], tolerance: float = 30.0
) -> np.ndarray:
    """Per-pixel index of the nearest palette colour, or -1 beyond tolerance."""
    pal = np.asarray(palette, dtype=np.float32)
    flat = rgb.reshape(-1, 3).astype(np.float32)
    best = np.full(len(flat), -1, dtype=np.int16)
    best_d = np.full(len(flat), np.inf, dtype=np.float32)
    for i, colour in enumerate(pal):
        d = np.sqrt(((flat - colour) ** 2).sum(axis=1))
        better = d < best_d
        best[better], best_d[better] = i, d[better]
    best[best_d > tolerance] = -1
    return best.reshape(rgb.shape[:2])


def outline_regions(
    rgb: np.ndarray,
    outline_colours: list[tuple[int, int, int]],
    seeds: list[list[tuple[int, int]]],
    *,
    tolerance: float = 60,
    thick_dark: int = 0,
    dark_max: int = 90,
    seal: int = 1,
    wall: np.ndarray | None = None,
    absorb: int = 12,
    speck_px: int = 5000,
) -> np.ndarray:
    """Labels for zones drawn as coloured outlines with no fill.

    Outline pixels are those near any of ``outline_colours`` (plus, with
    ``thick_dark``, dark lines at least that many pixels wide, such as a black
    county line; thin black roads fall to the opening), dilated ``seal``
    pixels to close antialiasing gaps; ``wall`` pixels (masked boxes) count as
    outline. The regions are the 4-connected components of the rest; a region
    holding seeds of zone ``i`` (row, column pixel pairs in ``seeds[i]``) is
    labelled ``i``. Outline pixels, and small unseeded enclosed specks (label
    letters, icons), go to the nearest labelled pixel within ``absorb`` pixels,
    so the zones tile the district. A seed on an outline, in the exterior
    region, or sharing a region with another zone's seed means the outline
    leaks, and raises ``ValueError``.
    """
    line = classify(rgb, outline_colours, tolerance) >= 0
    if thick_dark:
        dark = rgb.max(axis=2) < dark_max
        line |= ndimage.binary_opening(dark, structure=np.ones((thick_dark,) * 2, bool))
    if seal:
        line = ndimage.binary_dilation(line, iterations=seal)
    if wall is not None:
        line |= wall
    comp, _ = ndimage.label(~line)
    edge = np.concatenate([comp[0], comp[-1], comp[:, 0], comp[:, -1]])
    exterior = set(np.unique(edge).tolist()) - {0}
    labels = np.full(comp.shape, -1, np.int32)
    owner: dict[int, int] = {}
    for i, points in enumerate(seeds):
        for r, c in points:
            region = int(comp[r, c])
            if region == 0:
                raise ValueError(f"seed {i} at pixel ({c}, {r}) is on an outline")
            if region in exterior:
                raise ValueError(
                    f"seed {i} at pixel ({c}, {r}) is outside the map: "
                    "the outline leaks"
                )
            if owner.setdefault(region, i) != i:
                raise ValueError(
                    f"seed {i} at pixel ({c}, {r}) shares a region with zone "
                    f"{owner[region]}: the outline between them leaks"
                )
    for region, i in owner.items():
        labels[comp == region] = i
    if absorb:
        sizes = np.bincount(comp.ravel())
        outside = np.isin(comp, list(exterior))
        speck = (sizes[comp] < speck_px) & (comp > 0)
        fill = (labels < 0) & ~outside & ((comp == 0) | speck)
        dist, (iy, ix) = ndimage.distance_transform_edt(labels < 0, return_indices=True)
        take = fill & (dist <= absorb)
        labels[take] = labels[iy[take], ix[take]]
    return labels


def recolour_crossing_lines(
    labels: np.ndarray, iterations: int, window: int
) -> np.ndarray:
    """Thin lines of one zone's colour drawn across another zone's fill take
    that zone.

    On a greyscale map the zone greys are also the colours of other ink: a dark
    road drawn across the lighter zone reads as the darker zone, and the
    antialiased rim of a white stream, road or label halo inside the darker
    zone reads as the lighter one. In small blocks such lines outvote the fill
    they are drawn on. A pixel of class ``i`` is thin when a binary opening
    (``iterations``) removes it: it lies in a part of the class narrower than
    about ``2 * iterations + 1`` pixels. A thin pixel takes class ``j`` when,
    in the ``window`` around it, ``j``'s solid (opened) fill outweighs that of
    every other class, ``i`` included: the line is drawn over ``j``'s fill. A
    thin part among its own zone's fill, or where no zone has solid fill (a
    dense street grid between white halos), keeps its class, and so does every
    solid pixel, so the line between two zones' fills does not move.
    """
    classes = [int(c) for c in np.unique(labels) if c >= 0]
    if len(classes) < 2:
        return labels.copy()
    core = np.stack(
        [ndimage.binary_opening(labels == c, iterations=iterations) for c in classes]
    )
    weight = np.stack(
        [ndimage.uniform_filter(k.astype(np.float32), window) for k in core]
    )
    best = np.asarray(classes)[weight.argmax(axis=0)]
    dominant = weight.max(axis=0) > 0
    thin = (labels >= 0) & ~core.any(axis=0)
    out = labels.copy()
    move = thin & dominant & (best != labels)
    out[move] = best[move]
    return out


def clean(labels: np.ndarray, min_pixels: int) -> np.ndarray:
    """Drop connected class components smaller than ``min_pixels``."""
    out = labels.copy()
    for cls in np.unique(labels):
        if cls < 0:
            continue
        comp, n = ndimage.label(labels == cls)
        if n == 0:
            continue
        sizes = ndimage.sum(np.ones_like(comp), comp, index=np.arange(1, n + 1))
        small = np.isin(comp, np.nonzero(sizes < min_pixels)[0] + 1)
        out[small] = -1
    return out


def polygonize(
    labels: np.ndarray, to_xy: Callable[[np.ndarray], np.ndarray]
) -> dict[int, object]:
    """Class index -> geometry, pixel corners mapped through ``to_xy``.

    ``to_xy`` takes an (n, 2) array of pixel-corner (col, row) coordinates and
    returns (n, 2) target coordinates.
    """
    out: dict[int, object] = {}
    for cls in np.unique(labels):
        if cls < 0:
            continue
        mask = labels == cls
        boxes = []
        for r in np.nonzero(mask.any(axis=1))[0]:
            row = mask[r].astype(np.int8)
            edges = np.diff(np.concatenate([[0], row, [0]]))
            starts = np.nonzero(edges == 1)[0]
            ends = np.nonzero(edges == -1)[0]
            boxes.extend(
                shapely.box(s, r, e, r + 1) for s, e in zip(starts, ends, strict=True)
            )
        # Runs of neighbouring rows meet at T-junctions (not a clean
        # coverage), so they are merged with a full union.
        pixel = shapely.union_all(np.array(boxes, dtype=object))
        out[int(cls)] = shapely.make_valid(
            shapely.transform(pixel, lambda c: to_xy(np.asarray(c)))
        )
    return out


def vote_classes(
    rgb: np.ndarray,
    palette: list[tuple[int, int, int]],
    *,
    tolerance: float = 18.0,
    window: int = 15,
    min_share: float = 0.2,
    ignore: np.ndarray | None = None,
    ring: int = 3,
    straddle: str = "hidden",
    max_blob: int | None = None,
    line_px: int = 0,
) -> np.ndarray:
    """Per-pixel class of translucent fills over a basemap.

    Each pixel takes the nearest ``palette`` colour within ``tolerance``; then
    every pixel takes the class most common in its ``window`` (roads, labels
    and hatching under a fill do not break it), or -1 where no class reaches
    ``min_share`` of the window. A blob still unclassified (an area marker, a
    callout, an ``ignore`` box) takes a class only when every classified pixel
    in a ``ring`` around it has that one class: a marker inside a zone is part
    of it, but a marker on a boundary is evidence for neither side and stays
    -1 (filling it from the nearest side would draw a boundary the map hides).
    ``straddle="nearest"`` fills such a blob from the nearest classified pixel
    instead (each side takes the part nearer to it), if it is smaller than
    ``max_blob`` pixels (a larger one is basemap, not a marker) or ``ignore``
    declares it. With ``line_px``, the parts of any such blob narrower than
    about ``2 * line_px`` are split the same way whatever its size: a drawn
    line, which a network of lines can make larger than ``max_blob``.
    """
    if straddle not in ("hidden", "nearest"):
        raise ValueError(f"straddle {straddle!r} is not hidden or nearest")
    labels = classify(rgb, palette, tolerance)
    if ignore is not None:
        labels[ignore] = -1
    shares = np.stack(
        [
            ndimage.uniform_filter((labels == i).astype(np.float32), window)
            for i in range(len(palette))
        ],
        axis=-1,
    )
    voted = shares.argmax(axis=-1).astype(np.int32)
    voted[shares.max(axis=-1) < min_share] = -1
    if ignore is not None:
        voted[ignore] = -1
    comp, n = ndimage.label(voted < 0)
    if n == 0:
        return voted
    grown = ndimage.grey_dilation(comp, size=(2 * ring + 1, 2 * ring + 1))
    around = (comp == 0) & (grown > 0)
    counts = np.zeros((n + 1, len(palette)), np.int64)
    np.add.at(counts, (grown[around], voted[around]), 1)
    single = (counts > 0).sum(axis=1) == 1
    fill = np.where(single, counts.argmax(axis=1), -1).astype(np.int32)
    fill[0] = -1
    unknown = comp > 0
    if straddle == "nearest":
        _, (rows, cols) = ndimage.distance_transform_edt(voted < 0, return_indices=True)
        near = voted[rows, cols]
        multi = (counts > 0).sum(axis=1) > 1
        touching = multi.copy()
        if max_blob is not None:
            touching &= np.bincount(comp.ravel(), minlength=n + 1) < max_blob
        mixed = unknown & touching[comp]
        if line_px:
            core = ndimage.binary_opening(unknown, iterations=line_px)
            mixed |= unknown & ~core & multi[comp]
        if ignore is not None:
            mixed |= unknown & ignore  # a declared marker, whatever it joins
        voted[unknown] = fill[comp[unknown]]
        voted[mixed] = near[mixed]
        return voted
    voted[unknown] = fill[comp[unknown]]
    return voted
