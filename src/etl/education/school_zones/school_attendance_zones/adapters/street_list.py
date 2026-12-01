"""Zones rebuilt from a district's published street listing (``_digitize.streets``).

Download: the listing as published (a CSV listing keeps only its
``keep_columns``: street and school-code columns, never the driver, stop or
note columns that can hold names or house addresses), and for each county of
the district the TIGER/Line 2020 EDGES and FACES files (plus the state's 2020
PLACE file when rows name a town). Extract: the listing is parsed by its format
(``street_formats``), each row matched to TIGER street sides (its note, such as
'from Hwy 136 to McCarter Rd' or 'Off Lytle Rd.', read against the EDGES
network of named roads, water and railroads: ``_digitize.streets``), each 2020
block given to the school with the most matched frontage (nearest assigned
block otherwise), and the zones built as unions of blocks. The zone names are
the listing's school codes; ``aliases.yaml`` maps them to schools.

``sources.yaml`` zone entry::

    - id: street_list
      adapter: street_list
      url: https://.../street_listing.pdf
      extra_urls: [https://.../part_2.pdf]  # further files of one listing
      format: troup_pdf
      counties: ["13285"]
      towns: true                   # rows or notes name a town: fetch the PLACE
                                    # file (a row town that is no 2020 place
                                    # becomes a note)
      alt_names: true               # also match TIGER's alternate street names
                                    # (FEATNAMES: GA 52 over Fort Mountain, whose
                                    # primary name is State Rte 2), in rows and notes
      row_towns: {E Villanow St.: LaFayette}  # a row without a town that means
                                    # one TIGER 2020 place (the same street name
                                    # runs on outside it); needs towns: true
      codes: {elementary: [BWE, ...], middle: [LCM, ...], high: [THS, ...]}
      code_fixes: {GNMS: GNM}       # typos in the listing
      unlisted_code: EC              # a listing of one zone's streets only: every
                                    # TIGER street it does not name is this code
      street_aliases: {Casaloma Dr: Casa Loma Dr}  # reviewed: a listed name
                                    # that is TIGER's street under another spelling
      drop_directionals: true       # the listing leaves out the quadrant TIGER
                                    # appends ('Abbott Rd' for 'Abbott Rd SW')
      keep_columns: [0, 1]          # CSV: the only columns written to bronze
      xlsx_keep_columns: [0]        # XLSX: kept per sheet, written as CSV rows
                                    # [sheet, *cells] (Gordon's bus road list,
                                    # whose notes name house numbers)
      strip_house_numbers: true     # XLSX: cut kept cells at '#123' qualifiers
      pdf_line_pattern: '^(?P<zone>[EW]) (?P<street>.+?) (?P<low>[0-9]+)-'
                                    # PDF: a regex over each text line; only its
                                    # named groups of matching lines are written
                                    # to bronze, as CSV rows (Lee's bus-route
                                    # street tables, whose stop column names
                                    # house-number pickup points)
      pdf_columns: [0, 118, 432, 531, 588]  # PDF: the left edge (points) of each
                                    # column; every text line becomes a CSV row
                                    # of its words by column (Clarke's street
                                    # index)
      pdf_drop_pattern: '^\\d{1,4}$'   # PDF: a line with a cell matching it
                                    # is not kept (a row naming individual houses)
      file_suffix: .xlsx            # a URL with no file extension
      publisher: district
      currency_status: current_stated
      boundary_vintage: "..."
      levels: [elementary, middle, high]
"""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path

import numpy as np
import shapely

from src.etl.education.school_zones._digitize import streets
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
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    street_formats,
)
from src.etl.education.school_zones.school_attendance_zones.adapters.base import (
    RawZone,
)

name = "street_list"
TIGER = "https://www2.census.gov/geo/tiger/TIGER2020"


def _list_paths(bronze_dir: Path, source: ZoneSource) -> list[tuple[str, Path]]:
    """``(url, bronze path)`` for each file of the listing, the primary first."""
    urls = [source.params["url"], *(source.params.get("extra_urls") or [])]
    out = []
    for i, url in enumerate(urls):
        stem = source.id if i == 0 else f"{source.id}_{i + 1}"
        if (
            "format=csv" in url
            or source.params.get("xlsx_keep_columns")
            or source.params.get("pdf_line_pattern")
            or source.params.get("pdf_columns")
        ):
            suffix = ".csv"
        else:
            suffix = (
                source.params.get("file_suffix")
                or Path(url.split("?")[0]).suffix.lower()
                or ".pdf"
            )
        out.append((url, bronze_dir / f"{stem}{suffix}"))
    return out


def _project_csv(content: bytes, keep: list[int]) -> bytes:
    """The listing with only the ``keep`` columns (by position)."""
    rows = csv.reader(io.StringIO(content.decode("utf-8-sig")))
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    for row in rows:
        w.writerow([row[i] if i < len(row) else "" for i in keep])
    return out.getvalue().encode()


# A cell's house-number qualifier ('PINE LN (#105 & #115)'): the listing's
# note on individual addresses, never written to bronze.
_HOUSE_NUMBERS = re.compile(r"\s*\(?\s*#\s*\d.*$")


def _project_xlsx(
    content: bytes, keep: list[int], strip_numbers: bool = False
) -> bytes:
    """A workbook as CSV rows ``[worksheet name, *kept cells]``: only the
    ``keep`` columns (by position) of each sheet, cached values, empty rows
    dropped; ``strip_numbers`` cuts each cell at a house-number qualifier."""
    import openpyxl

    wb = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            cells = [
                "" if i >= len(row) or row[i] is None else str(row[i]) for i in keep
            ]
            if strip_numbers:
                cells = [_HOUSE_NUMBERS.sub("", c) for c in cells]
            if any(c.strip() for c in cells):
                w.writerow([ws.title, *cells])
    return out.getvalue().encode()


def _project_pdf(content: bytes, pattern: str) -> bytes:
    """A PDF table as CSV rows of the named groups of ``pattern`` (in their
    order in the pattern), one per text line it matches; nothing else of the
    file is kept."""
    import pdfplumber

    regex = re.compile(pattern)
    names = list(regex.groupindex)
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            for line in (page.extract_text() or "").splitlines():
                m = regex.match(line.strip())
                if m:
                    w.writerow([(m.group(n) or "").strip() for n in names])
    return out.getvalue().encode()


def _project_pdf_columns(
    content: bytes, edges: list[float], drop: str | None = None
) -> tuple[bytes, int]:
    """A PDF table as CSV rows, one per text line: its words grouped into
    columns by their left edge (``edges``, the left edge of each column in
    points). A line with a cell matching ``drop`` is left out; returns the
    CSV and the number of lines left out."""
    import pdfplumber

    drop_re = re.compile(drop) if drop else None
    out = io.StringIO()
    w = csv.writer(out, lineterminator="\n")
    dropped = 0
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            lines: dict[int, list[dict]] = {}
            for word in page.extract_words():
                lines.setdefault(round(word["top"]), []).append(word)
            for top in sorted(lines):
                cells = [""] * len(edges)
                for word in sorted(lines[top], key=lambda x: x["x0"]):
                    col = max(i for i, e in enumerate(edges) if word["x0"] >= e - 2)
                    cells[col] = f"{cells[col]} {word['text']}".strip()
                if drop_re and any(drop_re.search(c) for c in cells):
                    dropped += 1
                    continue
                w.writerow(cells)
    return out.getvalue().encode(), dropped


def _tiger_path(bronze_dir: Path, source: ZoneSource, kind: str, fips: str) -> Path:
    return bronze_dir / f"{source.id}__tl_2020_{fips}_{kind}.zip"


def _check_zip(content: bytes) -> None:
    if not content.startswith(b"PK"):
        raise FetchError("not a zip archive")


def download(district: District, source: ZoneSource, bronze_dir: Path, fetcher) -> None:
    params = source.params
    keep = params.get("keep_columns")
    xlsx_keep = params.get("xlsx_keep_columns")
    pdf_pattern = params.get("pdf_line_pattern")
    pdf_columns = params.get("pdf_columns")
    for url, dest in _list_paths(bronze_dir, source):
        if pdf_columns:
            if fetcher.force or not dest.exists():
                resp = fetcher.request(url)
                if not resp.content.startswith(b"%PDF"):
                    raise FetchError(f"{url}: not a PDF")
                body, dropped = _project_pdf_columns(
                    resp.content, pdf_columns, params.get("pdf_drop_pattern")
                )
                fetcher.save(
                    dest,
                    body,
                    url=url,
                    request_desc=(
                        f"PDF table; each text line's words kept as CSV columns "
                        f"(left edges {pdf_columns})"
                        + (
                            f"; {dropped} line(s) matching pdf_drop_pattern (rows "
                            "listing individual houses) left out"
                            if dropped
                            else ""
                        )
                    ),
                    content_type="text/csv",
                )
        elif pdf_pattern:
            if fetcher.force or not dest.exists():
                resp = fetcher.request(url)
                if not resp.content.startswith(b"%PDF"):
                    raise FetchError(f"{url}: not a PDF")
                fetcher.save(
                    dest,
                    _project_pdf(resp.content, pdf_pattern),
                    url=url,
                    request_desc=(
                        "PDF table; only the named groups of pdf_line_pattern "
                        f"({', '.join(re.compile(pdf_pattern).groupindex)}) of each "
                        "matching text line kept, never its other columns"
                    ),
                    content_type="text/csv",
                )
        elif xlsx_keep is not None:
            if fetcher.force or not dest.exists():
                resp = fetcher.request(url)
                fetcher.save(
                    dest,
                    _project_xlsx(
                        resp.content,
                        xlsx_keep,
                        strip_numbers=bool(params.get("strip_house_numbers")),
                    ),
                    url=url,
                    request_desc=(
                        f"XLSX workbook; only columns {xlsx_keep} of each sheet kept "
                        "(the sheet name first), never its note columns"
                        + (
                            "; house-number qualifiers removed"
                            if params.get("strip_house_numbers")
                            else ""
                        )
                    ),
                    content_type="text/csv",
                )
        elif keep is None:
            fetcher.fetch(url, dest)
        elif fetcher.force or not dest.exists():
            resp = fetcher.request(url)
            fetcher.save(
                dest,
                _project_csv(resp.content, keep),
                url=url,
                request_desc=f"CSV export; only columns {keep} kept (street, codes)",
                content_type="text/csv",
            )
    for fips in params["counties"]:
        for kind in ("edges", "faces"):
            fetcher.fetch(
                f"{TIGER}/{kind.upper()}/tl_2020_{fips}_{kind}.zip",
                _tiger_path(bronze_dir, source, kind, fips),
                validate=_check_zip,
            )
    if params.get("alt_names"):
        for fips in params["counties"]:
            fetcher.fetch(
                f"{TIGER}/FEATNAMES/tl_2020_{fips}_featnames.zip",
                _tiger_path(bronze_dir, source, "featnames", fips),
                validate=_check_zip,
            )
    if params.get("towns"):
        fetcher.fetch(
            f"{TIGER}/PLACE/tl_2020_13_place.zip",
            _tiger_path(bronze_dir, source, "place", "13"),
            validate=_check_zip,
        )


def _read(
    path: Path, columns: list[str], geometry: bool = True
) -> tuple[list[dict], np.ndarray | None]:
    from pyogrio import raw

    meta, _, geom, fields = raw.read(path, columns=columns, read_geometry=geometry)
    names = list(meta["fields"])  # the layer's order, not the requested one
    rows = [dict(zip(names, vals, strict=True)) for vals in zip(*fields, strict=True)]
    return rows, shapely.from_wkb(geom) if geometry else None


def _network(
    all_edges: list[tuple[dict, list[str]]], face_block: dict[str, str]
) -> streets.Network:
    """The named features (roads, water, railroads; with their TIGER alternate
    names when read) meeting at each node, and the county-line nodes: the
    ends of an edge with a face outside the counties read."""
    features: dict[int, set[tuple[str, str]]] = {}
    line: set[int] = set()
    for r, alt in all_edges:
        ends = (int(r["TNIDF"]), int(r["TNIDT"]))
        if any(str(r[f"TFID{s}"] or "") not in face_block for s in ("L", "R")):
            line.update(ends)
        kind = (
            "road"
            if r["ROADFLG"] == "Y"
            else "water"
            if r["HYDROFLG"] == "Y"
            else "rail"
            if r["RAILFLG"] == "Y"
            else None
        )
        names = [n for n in [r["FULLNAME"], *alt] if n]
        if kind is None or not names:
            continue
        for n in ends:
            features.setdefault(n, set()).update((name, kind) for name in names)
    return streets.Network(features, frozenset(line))


def _place_towns(rows: list[streets.Row], places: set[str]) -> None:
    """A row's town that is not a 2020 place: a misspelt one is corrected
    ('LaGange'), any other (an unincorporated community, 'Mountville') becomes
    a locator, so the row is not lost to the side-by-side town test."""
    import difflib

    upper = {p.upper(): p for p in places}
    for r in rows:
        if not r.city or r.city.upper() in upper:
            continue
        close = difflib.get_close_matches(r.city.upper(), list(upper), n=1, cutoff=0.85)
        if close:
            r.city = upper[close[0]]
        else:
            r.near = (*r.near, r.city)
            r.city = None


def _unlisted_rows(
    rows: list[streets.Row], edges: list[dict], params: dict, levels: list[str]
) -> list[streets.Row]:
    """``unlisted_code``: a listing of one zone's streets (Coweta's Northgate
    'Option 2' list) says nothing of the others, so every TIGER street name it
    does not list (after ``street_aliases``) gets a row for the code given: a
    block then goes to the zone its frontage is mostly on."""
    drop = bool(params.get("drop_directionals"))

    def key(name: str | None) -> str:
        return streets.normalize(name, drop_directionals=drop)

    aliases = {key(k): key(v) for k, v in (params.get("street_aliases") or {}).items()}
    listed = {aliases.get(key(r.street), key(r.street)) for r in rows}
    out: dict[str, streets.Row] = {}
    for e in edges:
        k = key(e.get("FULLNAME"))
        if k and k not in listed and k not in out:
            out[k] = streets.Row(
                street=e["FULLNAME"],
                schools={lv: params["unlisted_code"] for lv in levels},
            )
    return list(out.values())


def extract(
    district: District, source: ZoneSource, bronze_dir: Path, ctx
) -> list[RawZone]:
    params = source.params
    paths = [path for _, path in _list_paths(bronze_dir, source)]
    if not all(path.exists() for path in paths):
        raise RegistryError(
            f"{district.district_code} {source.id}: no bronze — run download.py"
        )
    rows: list[streets.Row] = []
    parse_stats: dict[str, int] = {}
    for path in paths:
        file_rows, stats = street_formats.FORMATS[params["format"]](path, params)
        rows += file_rows
        for k, v in stats.items():
            parse_stats[k] = parse_stats.get(k, 0) + v
    row_towns = {
        streets.normalize(k): v for k, v in (params.get("row_towns") or {}).items()
    }
    if row_towns and not params.get("towns"):
        raise RegistryError(
            f"{district.district_code} {source.id}: row_towns needs towns: true"
        )
    for r in rows:
        if r.city is None and r.key in row_towns:
            r.city = row_towns[r.key]
    list_path = paths[0]
    edges, edge_geoms = [], []
    all_edges: list[tuple[dict, list[str]]] = []
    face_block: dict[str, str] = {}
    face_place: dict[str, str | None] = {}
    places: dict[str, str] = {}
    if params.get("towns"):
        prow, _ = _read(
            _tiger_path(bronze_dir, source, "place", "13"), ["PLACEFP", "NAME"]
        )
        places = {r["PLACEFP"]: r["NAME"] for r in prow}
    for fips in params["counties"]:
        e, g = _read(
            _tiger_path(bronze_dir, source, "edges", fips),
            [
                "TLID",
                "FULLNAME",
                "TFIDL",
                "TFIDR",
                "LFROMADD",
                "LTOADD",
                "RFROMADD",
                "RTOADD",
                "ZIPL",
                "ZIPR",
                "ROADFLG",
                "HYDROFLG",
                "RAILFLG",
                "TNIDF",
                "TNIDT",
            ],
        )
        keep = [i for i, r in enumerate(e) if r["ROADFLG"] == "Y" and r["FULLNAME"]]
        alt: dict[int, list[str]] = {}
        if params.get("alt_names"):
            names, _ = _read(
                _tiger_path(bronze_dir, source, "featnames", fips),
                ["TLID", "FULLNAME"],
                geometry=False,
            )
            for r in names:
                if r["FULLNAME"]:
                    alt.setdefault(int(r["TLID"]), []).append(r["FULLNAME"])
            for i in keep:
                e[i]["ALTNAMES"] = [
                    n for n in alt.get(int(e[i]["TLID"]), []) if n != e[i]["FULLNAME"]
                ]
        all_edges += [(r, alt.get(int(r["TLID"]), [])) for r in e]
        edges += [e[i] for i in keep]
        edge_geoms += list(g[keep])
        f, _ = _read(
            _tiger_path(bronze_dir, source, "faces", fips),
            ["TFID", "STATEFP20", "COUNTYFP20", "TRACTCE20", "BLOCKCE20", "PLACEFP"],
        )
        for r in f:
            tfid = str(r["TFID"])
            face_block[tfid] = (
                r["STATEFP20"] + r["COUNTYFP20"] + r["TRACTCE20"] + r["BLOCKCE20"]
            )
            face_place[tfid] = places.get(r["PLACEFP"]) if r["PLACEFP"] else None
    network = _network(all_edges, face_block)
    _place_towns(rows, set(places.values()))
    bdf, bgeoms = ref.blocks()
    block_pop = dict(
        zip(bdf["block_geoid"].to_list(), bdf["population"].to_list(), strict=True)
    )
    levels = [lv for lv in source.levels]
    if params.get("unlisted_code"):
        rows += _unlisted_rows(rows, edges, params, levels)
    out: list[RawZone] = []
    rel = list_path.relative_to(bronze_dir.parent).as_posix()
    for level in levels:
        mask = ref.district_block_mask(district.district_code, level, outline=True)
        dblocks = dict(
            zip(bdf["block_geoid"].to_numpy()[mask], bgeoms[mask], strict=True)
        )
        zones, built, stats = streets.assign_blocks(
            rows,
            edges,
            np.array(edge_geoms, dtype=object),
            {k: v for k, v in face_block.items()},
            face_place,
            dblocks,
            [level],
            split_frontage_m=params.get("split_frontage_m", 100.0),
            drop_directionals=bool(params.get("drop_directionals")),
            street_aliases=params.get("street_aliases"),
            network=network,
        )
        district_pop = int(sum(block_pop.get(g, 0) for g in dblocks))
        for code, geom in sorted(built[level].items()):
            # Blocks no listed street credits, given this school by proximity.
            near = stats[f"by_proximity_{level}"].get(code) or []
            out.append(
                RawZone(
                    source_id=source.id,
                    zone_level=level,
                    source_school_name=code,
                    geometry=geom,
                    method=params.get("method", "street_list_reconstructed"),
                    accuracy_class=params.get(
                        "accuracy_class", "approximate_reconstruction"
                    ),
                    boundary_vintage=params["boundary_vintage"],
                    currency_status=params["currency_status"],
                    source_url=params["url"],
                    source_publisher=params.get("publisher", "district"),
                    retrieved_on=retrieved_on(rel),
                    notes={
                        **parse_stats,
                        "rows": stats["rows"],
                        "rows_matched": stats["rows_matched"],
                        "unmatched_street_count": len(stats["unmatched_streets"]),
                        "unmatched_streets": stats["unmatched_streets"][:200],
                        f"blocks_by_frontage_{level}": stats[
                            f"blocks_by_frontage_{level}"
                        ],
                        f"blocks_divided_{level}": stats[f"blocks_divided_{level}"],
                        "rows_with_note": stats["rows_with_note"],
                        "rows_note_read": stats["rows_note_read"],
                        f"street_parts_not_credited_{level}": stats[
                            f"street_parts_not_credited_{level}"
                        ],
                        f"streets_partly_not_credited_{level}": stats[
                            f"streets_partly_not_credited_{level}"
                        ][:200],
                        "blocks": stats["blocks"],
                        "population": district_pop,
                        "blocks_by_proximity": len(near),
                        "population_by_proximity": int(
                            sum(block_pop.get(g, 0) for g, _ in near)
                        ),
                        "max_proximity_distance_m": max(
                            (m for _, m in near), default=0.0
                        ),
                    },
                )
            )
    return out
