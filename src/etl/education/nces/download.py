"""Download NCES CCD directory and EDGE geocode files for Georgia into bronze.

Feeds the education **dimension enrichment** (schools + districts directory
attributes: addresses, grade spans, school level, locale, county FIPS,
lat/long, charter/active flags) — this source never becomes its own fact
topic (`education/nces/ccd_directory` is a ``retired: true`` bronze-only
tombstone in ``topic-status.yaml``, like ``enrollment_by_subgroup_programs``).

Every file comes straight from NCES; each national file is filtered to
Georgia with all columns kept verbatim (strings), and the national zip's
sha256 is recorded in ``_provenance.md``.

**The snapshot** (the dimensions' current state):

1. **CCD school and LEA directory files** (component 029), latest school
   year: names, location addresses, phone, website, operational status,
   school type, charter flag, grade span and school level. Listed at
   https://nces.ed.gov/ccd/files.asp.
2. **EDGE public school and public LEA geocode files**, latest release:
   latitude/longitude, county FIPS and NCES urban-centric locale, which the
   CCD directory files have not carried since SY 2014-15. Listed at
   https://nces.ed.gov/programs/edge/Geographic/SchoolLocations. The
   pipe-delimited ``.TXT`` has no header row; its columns are named from the
   header row of the same zip's ``.xlsx`` (the publisher's own names).
3. **CCD school characteristics file** (component 129), latest year it is
   published: the ``VIRTUAL`` flag the school-zones inventory reads.

The three sources can sit on different school years: NCES posts the
directory files first (a preliminary ``0a`` release) and the EDGE geocodes
and the characteristics file months later. A school new in the directory
year has no geocode until EDGE catches up.

**The history** (``HISTORY_YEARS``, SY 2003-04 on — the first year with
school rows in education gold — through the year before the snapshot): the
school and LEA files of every earlier year, plus that year's EDGE geocodes
from SY 2014-15 on, used only as a lookup of last-known attributes for
dimension rows the snapshot no longer lists. Three layouts:

- SY 2003-04 to 2006-07: fixed-width "universe" files with no header row,
  read with NCES's record layout for the year (``.txt``, URL recorded); the
  school files come in three parts by state, and Georgia is in the A-I part.
- SY 2007-08 to 2013-14: tab-delimited universe files with a header row.
  These carry coordinates, county and locale themselves.
- SY 2014-15 on: the directory component (029) plus that year's EDGE
  geocodes (2014-15: the EDGE "GEOIDS" files listed on the CCD page; the
  2015-16 school file is published as ``.xlsx`` only, so it is read from
  there).

CCD rows are filtered to ``FIPST == "13"``, EDGE rows to ``OPSTFIPS == "13"``
(2014-15 GEOIDS: ``FIPST``). Files not in UTF-8 are read as Windows-1252.

Outputs (``data/bronze/education/nces/ccd_directory/``), year suffixes in
NCES's school-year notation (``2526`` = SY 2025-26 = repo-convention year
2026):

- ``nces_ccd_{school,lea}_directory_ga_{year}.csv`` (SY 2014-15 on, incl.
  the snapshot)
- ``nces_ccd_{school,lea}_universe_ga_{year}.csv`` (SY 2003-04 to 2013-14)
- ``nces_edge_geocode_{school,lea}_ga_{year}.csv`` (2015-16 on) and
  ``nces_edge_geoids_{school,lea}_ga_1415.csv``
- ``nces_ccd_school_characteristics_ga_{CHARACTERISTICS_YEAR}.csv``
- ``_provenance.md`` — URLs, retrieval date, checksums

Usage:
    uv run python -m src.etl.education.nces.download [--zip-cache DIR]

``--zip-cache`` reuses national zips already downloaded to DIR (by file name)
and saves new ones there; the bronze is the same either way.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import logging
import re
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import polars as pl
import requests

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/education/nces/ccd_directory")

# Latest CCD directory release: SY 2025-26 preliminary (0a), NCES 2026-022,
# released 2026-07-14. Bump (with the URLs) when NCES posts a newer school
# year, or swap in the final (1a) files for the same year; the year it
# replaces then joins HISTORY.
CCD_YEAR = "2526"
CCD_SCHOOL_ZIP_URL = "https://nces.ed.gov/ccd/data/zip/ccd_sch_029_2526_w_0a_050626.zip"
CCD_LEA_ZIP_URL = "https://nces.ed.gov/ccd/data/zip/ccd_lea_029_2526_w_0a_050626.zip"

# Latest EDGE public school and LEA geocodes: 2024-25 (posted 2025-12). The
# 2025-26 files are announced on the EDGE page but not posted (404 on
# 2026-10-26).
EDGE_YEAR = "2425"
EDGE_SCHOOL_ZIP_URL = (
    "https://nces.ed.gov/programs/edge/data/EDGE_GEOCODE_PUBLICSCH_2425.zip"
)
EDGE_LEA_ZIP_URL = (
    "https://nces.ed.gov/programs/edge/data/EDGE_GEOCODE_PUBLICLEA_2425.zip"
)

# Latest CCD school characteristics file: SY 2024-25 (1a). The 2025-26
# preliminary release has the directory component only.
CHARACTERISTICS_YEAR = "2425"
CCD_CHARACTERISTICS_ZIP_URL = (
    "https://nces.ed.gov/ccd/Data/zip/ccd_sch_129_2425_w_1a_073025.zip"
)

_CCD = "https://nces.ed.gov/ccd/data/zip/"
_CCD_DATA = "https://nces.ed.gov/ccd/Data/zip/"
_LAYOUT = "https://nces.ed.gov/ccd/data/txt/"
_EDGE = "https://nces.ed.gov/programs/edge/data/"

# Every earlier school year: (year, school zip URL, school record layout URL,
# LEA zip URL, LEA record layout URL). A layout is given only for the
# fixed-width SY 2003-04 to 2006-07 files. Each year's newest release on the
# CCD files page (https://nces.ed.gov/ccd/files.asp).
HISTORY: list[tuple[str, str, str | None, str, str | None]] = [
    (
        "0304",
        _CCD + "sc031aai_dat.zip",
        _LAYOUT + "psu031alay.txt",
        _CCD + "ag031b_dat.zip",
        _LAYOUT + "pau031blay.txt",
    ),
    (
        "0405",
        _CCD + "sc041bai_dat.zip",
        _LAYOUT + "psu041blay.txt",
        _CCD + "ag041c_dat.zip",
        _LAYOUT + "pau041clay.txt",
    ),
    (
        "0506",
        _CCD + "sc051aai_dat.zip",
        _LAYOUT + "psu051alay.txt",
        _CCD + "ag051a_dat.zip",
        _LAYOUT + "pau051alay.txt",
    ),
    (
        "0607",
        _CCD + "sc061cai_dat.zip",
        _LAYOUT + "psu061clay.txt",
        _CCD + "ag061c_dat.zip",
        _LAYOUT + "pau061clay.txt",
    ),
    ("0708", _CCD + "sc071b_txt.zip", None, _CCD + "ag071b_txt.zip", None),
    ("0809", _CCD + "sc081b_txt.zip", None, _CCD + "ag081a_txt.zip", None),
    ("0910", _CCD + "sc092a_txt.zip", None, _CCD + "ag092a_txt.zip", None),
    ("1011", _CCD + "sc102a_txt.zip", None, _CCD + "ag102a_txt.zip", None),
    ("1112", _CCD + "sc111a_supp_txt.zip", None, _CCD + "ag111a_txt.zip", None),
    ("1213", _CCD + "sc122a_txt.zip", None, _CCD + "ag121a_supp_txt.zip", None),
    ("1314", _CCD + "sc132a_txt.zip", None, _CCD + "ag131a_supp_txt.zip", None),
    (
        "1415",
        _CCD + "ccd_sch_029_1415_w_0216601a_txt.zip",
        None,
        _CCD + "ccd_lea_029_1415_w_0216161ar_txt.zip",
        None,
    ),
    (
        "1516",
        _CCD + "ccd_sch_029_1516_w_2a_011717_csv.zip",
        None,
        _CCD + "ccd_lea_029_1516_w_1a_011717_csv.zip",
        None,
    ),
    (
        "1617",
        _CCD + "ccd_sch_029_1617_w_1a_11212017_csv.zip",
        None,
        _CCD + "ccd_lea_029_1617_w_1a_11212017_csv.zip",
        None,
    ),
    (
        "1718",
        _CCD_DATA + "ccd_sch_029_1718_w_1a_083118.zip",
        None,
        _CCD_DATA + "ccd_lea_029_1718_w_1a_083118.zip",
        None,
    ),
    (
        "1819",
        _CCD + "ccd_sch_029_1819_w_1a_091019.zip",
        None,
        _CCD_DATA + "ccd_lea_029_1819_l_1a_091019.zip",
        None,
    ),
    (
        "1920",
        _CCD_DATA + "ccd_sch_029_1920_w_1a_082120.zip",
        None,
        _CCD_DATA + "ccd_lea_029_1920_w_1a_082120.zip",
        None,
    ),
    (
        "2021",
        _CCD_DATA + "ccd_sch_029_2021_w_1a_080621.zip",
        None,
        _CCD_DATA + "ccd_lea_029_2021_w_1a_080621.zip",
        None,
    ),
    (
        "2122",
        _CCD_DATA + "ccd_sch_029_2122_w_1a_071722.zip",
        None,
        _CCD_DATA + "ccd_lea_029_2122_w_1a_071722.zip",
        None,
    ),
    (
        "2223",
        _CCD + "ccd_sch_029_2223_w_1a_083023.zip",
        None,
        _CCD + "ccd_lea_029_2223_w_1a_083023.zip",
        None,
    ),
    (
        "2324",
        _CCD_DATA + "ccd_sch_029_2324_w_1a_073124.zip",
        None,
        _CCD_DATA + "ccd_lea_029_2324_w_1a_073124.zip",
        None,
    ),
    (
        "2425",
        _CCD_DATA + "ccd_sch_029_2425_w_1a_073025.zip",
        None,
        _CCD_DATA + "ccd_lea_029_2425_w_1a_073025.zip",
        None,
    ),
]
HISTORY_YEARS = [year for year, *_ in HISTORY]
# The last year of the universe files; the directory component (029) and
# separate EDGE geocodes start the year after.
LAST_UNIVERSE_YEAR = "1314"
# SY 2014-15 geocodes: the EDGE "GEOIDS" files (headed CSV) on the CCD page.
EDGE_GEOIDS_YEAR = "1415"
EDGE_GEOIDS_SCHOOL_ZIP_URL = _CCD + "EDGE_GEOIDS_201415_PUBLIC_SCHOOL_csv.zip"
EDGE_GEOIDS_LEA_ZIP_URL = _CCD + "EDGE_GEOIDS_201415_PUBLIC_LEA_csv.zip"

TIMEOUT = 600
# Pause between requests to the same host (read-only, paced fetching).
REQUEST_PAUSE_SECONDS = 1.0


def school_directory_file(year: str) -> str:
    return f"nces_ccd_school_directory_ga_{year}.csv"


def lea_directory_file(year: str) -> str:
    return f"nces_ccd_lea_directory_ga_{year}.csv"


def school_universe_file(year: str) -> str:
    return f"nces_ccd_school_universe_ga_{year}.csv"


def lea_universe_file(year: str) -> str:
    return f"nces_ccd_lea_universe_ga_{year}.csv"


def edge_school_file(year: str) -> str:
    if year == EDGE_GEOIDS_YEAR:
        return f"nces_edge_geoids_school_ga_{year}.csv"
    return f"nces_edge_geocode_school_ga_{year}.csv"


def edge_lea_file(year: str) -> str:
    if year == EDGE_GEOIDS_YEAR:
        return f"nces_edge_geoids_lea_ga_{year}.csv"
    return f"nces_edge_geocode_lea_ga_{year}.csv"


def school_characteristics_file(year: str) -> str:
    return f"nces_ccd_school_characteristics_ga_{year}.csv"


def is_universe_year(year: str) -> bool:
    """SY 2003-04 to 2013-14: one universe file per level, geocodes inside."""
    return int(year) <= int(LAST_UNIVERSE_YEAR)


def school_file(year: str) -> str:
    """The school-level CCD file of a year (universe or directory)."""
    if is_universe_year(year):
        return school_universe_file(year)
    return school_directory_file(year)


def lea_file(year: str) -> str:
    """The LEA-level CCD file of a year (universe or directory)."""
    if is_universe_year(year):
        return lea_universe_file(year)
    return lea_directory_file(year)


@dataclass(frozen=True)
class Source:
    """One national NCES file, filtered to Georgia into one bronze CSV."""

    out_name: str
    url: str
    description: str
    # "ccd": a headed CSV or tab-delimited TXT filtered on FIPST; "fixed": a
    # fixed-width file read with the record layout at ``layout_url``;
    # "edge": an EDGE geocode file (headerless pipe-delimited TXT named from
    # the zip's xlsx header row, or the xlsx alone), filtered on OPSTFIPS;
    # "edge_geoids": the headed 2014-15 GEOIDS CSV, filtered on FIPST.
    kind: str
    layout_url: str | None = None


def sources() -> list[Source]:
    """The snapshot files, then every history year's files."""
    out = [
        Source(
            school_directory_file(CCD_YEAR),
            CCD_SCHOOL_ZIP_URL,
            f"NCES CCD school directory (029), SY {_sy(CCD_YEAR)}",
            "ccd",
        ),
        Source(
            lea_directory_file(CCD_YEAR),
            CCD_LEA_ZIP_URL,
            f"NCES CCD LEA directory (029), SY {_sy(CCD_YEAR)}",
            "ccd",
        ),
        Source(
            edge_school_file(EDGE_YEAR),
            EDGE_SCHOOL_ZIP_URL,
            f"NCES EDGE public school geocodes, {_sy(EDGE_YEAR)}",
            "edge",
        ),
        Source(
            edge_lea_file(EDGE_YEAR),
            EDGE_LEA_ZIP_URL,
            f"NCES EDGE public LEA geocodes, {_sy(EDGE_YEAR)}",
            "edge",
        ),
        Source(
            school_characteristics_file(CHARACTERISTICS_YEAR),
            CCD_CHARACTERISTICS_ZIP_URL,
            f"NCES CCD school characteristics (129), SY {_sy(CHARACTERISTICS_YEAR)}",
            "ccd",
        ),
    ]
    for year, sch_url, sch_layout, lea_url, lea_layout in HISTORY:
        what = "universe" if is_universe_year(year) else "directory (029)"
        kind = "fixed" if sch_layout else "ccd"
        out += [
            Source(
                school_file(year),
                sch_url,
                f"NCES CCD school {what}, SY {_sy(year)}",
                kind,
                sch_layout,
            ),
            Source(
                lea_file(year),
                lea_url,
                f"NCES CCD LEA {what}, SY {_sy(year)}",
                kind,
                lea_layout,
            ),
        ]
        if is_universe_year(year) or year == EDGE_YEAR:
            continue
        if year == EDGE_GEOIDS_YEAR:
            urls = (EDGE_GEOIDS_SCHOOL_ZIP_URL, EDGE_GEOIDS_LEA_ZIP_URL)
            kind, label = "edge_geoids", "EDGE GEOIDS"
        else:
            urls = (
                f"{_EDGE}EDGE_GEOCODE_PUBLICSCH_{year}.zip",
                f"{_EDGE}EDGE_GEOCODE_PUBLICLEA_{year}.zip",
            )
            kind, label = "edge", "EDGE"
        out += [
            Source(
                edge_school_file(year),
                urls[0],
                f"NCES {label} public school geocodes, {_sy(year)}",
                kind,
            ),
            Source(
                edge_lea_file(year),
                urls[1],
                f"NCES {label} public LEA geocodes, {_sy(year)}",
                kind,
            ),
        ]
    return out


def _sy(year: str) -> str:
    """``"2526"`` -> ``"2025-26"``."""
    return f"20{year[:2]}-{year[2:]}"


def _member(zf: zipfile.ZipFile, suffix: str, *, required: bool = True) -> str | None:
    """The zip's single member ending in ``suffix`` (case-insensitive, at any
    depth; supplementary files such as an LEA locale supplement excluded)."""
    names = [
        n
        for n in zf.namelist()
        if n.lower().endswith(suffix) and "SUPPLEMENT" not in n.upper()
    ]
    if len(names) > 1 or (required and not names):
        raise RuntimeError(f"expected one {suffix} member, found {names}")
    return names[0] if names else None


def _text(raw: bytes) -> str:
    """Decode a published file: UTF-8, else Windows-1252 (older releases)."""
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


def _read_ccd(zf: zipfile.ZipFile) -> tuple[pl.DataFrame, str]:
    member = _member(zf, ".csv", required=False) or _member(zf, ".txt")
    text = _text(zf.read(member))
    if member.lower().endswith(".txt"):
        # Tab-delimited, unquoted: keep the header and the GA lines before
        # parsing (a few other states' lines carry a stray tab), and fail if a
        # GA line has the wrong field count.
        header, *lines = text.replace("\r", "").split("\n")
        names = header.split("\t")
        fipst = names.index("FIPST")
        ga = [line for line in lines if line.split("\t")[fipst : fipst + 1] == ["13"]]
        ragged = [line for line in ga if line.count("\t") != len(names) - 1]
        if ragged:
            raise RuntimeError(f"{len(ragged)} GA lines with a stray tab in {member}")
        df = pl.read_csv(
            "\n".join([header, *ga]).encode(),
            separator="\t",
            quote_char=None,
            infer_schema_length=0,
        )
    else:
        df = pl.read_csv(text.encode(), infer_schema_length=0)
    return df.filter(pl.col("FIPST") == "13"), member


_LAYOUT_VAR = re.compile(r"^[A-Z][A-Z0-9_]*$")

# Positions the NCES record layouts misstate, corrected (checked against the
# field's declared length and its neighbours' positions): 2003-04 LEA BOUND03
# is printed at METMIC03's column 281 (column 284 is the gap between
# LOCALE03 and GSLO03, where 2004-05 puts BOUND04); UG03 starts at 302, not
# 303 (7 columns to 308); four 4-column enrollment counts are printed one
# column short.
LAYOUT_FIXES: dict[str, dict[str, tuple[int, int]]] = {
    "pau031blay.txt": {"BOUND03": (284, 284), "UG03": (302, 308)},
    "psu041blay.txt": {"HI06M04": (875, 878), "AM12U04": (1243, 1246)},
    "psu051alay.txt": {"HI06M05": (875, 878), "AM12U05": (1243, 1246)},
}


def parse_layout(
    text: str, fixes: dict[str, tuple[int, int]] | None = None
) -> list[tuple[str, int, int]]:
    """``(name, start, end)`` of every variable in an NCES record layout.

    A variable line reads ``NAME START END LENGTH TYPE description``
    (whitespace or tabs between; lengths may carry a ``*`` for one explicit
    decimal place). Sub-fields written ``+NAME`` are skipped; a name listed
    twice keeps its first position. ``fixes`` replaces misprinted positions
    (``LAYOUT_FIXES``).
    """
    fixes = fixes or {}
    fields: list[tuple[str, int, int]] = []
    seen: set[str] = set()
    for line in text.replace("\r", "").splitlines():
        t = line.split()
        if (
            len(t) >= 5
            and _LAYOUT_VAR.match(t[0])
            and t[1].replace(",", "").isdigit()
            and t[2].replace(",", "").isdigit()
            and t[4] in ("AN", "N")
            and t[0] not in seen
        ):
            seen.add(t[0])
            start, end = (int(v.replace(",", "")) for v in t[1:3])
            fields.append((t[0], *fixes.get(t[0], (start, end))))
    if not fields:
        raise RuntimeError("no variables found in the record layout")
    return fields


def _read_fixed(
    zf: zipfile.ZipFile, layout: str, layout_name: str
) -> tuple[pl.DataFrame, str]:
    """GA records of a fixed-width universe file (state FIPS in columns 1-2),
    each field sliced by the layout and stripped of its padding."""
    fields = parse_layout(layout, LAYOUT_FIXES.get(layout_name))
    member = _member(zf, ".txt", required=False) or _member(zf, ".dat")
    lines = [
        line
        for line in _text(zf.read(member)).replace("\r", "").split("\n")
        if line[:2] == "13"
    ]
    lrecl = max(end for _, _, end in fields)
    short = [line for line in lines if len(line) < lrecl]
    if short:
        raise RuntimeError(f"{len(short)} records shorter than the layout ({lrecl})")
    df = pl.DataFrame(
        {name: [line[s - 1 : e].strip() for line in lines] for name, s, e in fields}
    )
    return df, member


def _xlsx_rows(raw: bytes) -> list[list[str]]:
    """Every row of an xlsx's first sheet, cells as text (a numeric cell as
    Python's shortest round-trip form, an empty cell as "")."""
    wb = openpyxl.load_workbook(io.BytesIO(raw), read_only=True)
    rows = [
        ["" if v is None else str(v) for v in row]
        for row in wb.worksheets[0].iter_rows(values_only=True)
    ]
    wb.close()
    return rows


def _read_edge(zf: zipfile.ZipFile) -> tuple[pl.DataFrame, str]:
    xlsx = _member(zf, ".xlsx")
    txt = _member(zf, ".txt", required=False)
    if txt is None:
        rows = _xlsx_rows(zf.read(xlsx))
        df = pl.DataFrame(rows[1:], schema=rows[0], orient="row")
        member = xlsx
    else:
        wb = openpyxl.load_workbook(io.BytesIO(zf.read(xlsx)), read_only=True)
        header = next(
            wb.worksheets[0].iter_rows(min_row=1, max_row=1, values_only=True)
        )
        wb.close()
        df = pl.read_csv(
            _text(zf.read(txt)).encode(),
            separator="|",
            has_header=False,
            new_columns=[str(c) for c in header],
            infer_schema_length=0,
        )
        member = f"{txt} (header from {xlsx})"
    return df.filter(pl.col("OPSTFIPS") == "13"), member


def _read_edge_geoids(zf: zipfile.ZipFile) -> tuple[pl.DataFrame, str]:
    member = _member(zf, ".csv")
    df = pl.read_csv(_text(zf.read(member)).encode(), infer_schema_length=0)
    return df.filter(pl.col("FIPST") == "13"), member


def _get(url: str, cache: Path | None) -> tuple[bytes, bool]:
    """A URL's bytes, from ``cache`` (by file name) when there; returns
    (bytes, fetched)."""
    cached = cache / url.rsplit("/", 1)[-1] if cache else None
    if cached is not None and cached.exists():
        return cached.read_bytes(), False
    resp = requests.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    if cached is not None:
        cached.write_bytes(resp.content)
    return resp.content, True


def fetch(source: Source, cache: Path | None = None) -> tuple[pl.DataFrame, str, str]:
    """Download one national zip; return (GA rows, zip sha256, member read)."""
    raw, fetched = _get(source.url, cache)
    if fetched:
        time.sleep(REQUEST_PAUSE_SECONDS)
    sha256 = hashlib.sha256(raw).hexdigest()
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        if source.kind == "fixed":
            layout, fetched = _get(source.layout_url, cache)
            if fetched:
                time.sleep(REQUEST_PAUSE_SECONDS)
            layout_name = source.layout_url.rsplit("/", 1)[-1]
            ga, member = _read_fixed(zf, _text(layout), layout_name)
            member += f" (layout {layout_name})"
        elif source.kind == "edge":
            ga, member = _read_edge(zf)
        elif source.kind == "edge_geoids":
            ga, member = _read_edge_geoids(zf)
        else:
            ga, member = _read_ccd(zf)
    if ga.height == 0:
        raise RuntimeError(f"no Georgia rows in {source.url}")
    return ga, sha256, member


def write_provenance(rows: list[tuple[Source, int, str, str]]) -> None:
    """Write ``_provenance.md`` (regenerated each run)."""
    today = dt.date.today().isoformat()
    source_rows = "\n".join(
        f"| {s.out_name} | {s.description} | {n} | {s.url} |" for s, n, _, _ in rows
    )
    zip_rows = "\n".join(
        f"| {s.url.rsplit('/', 1)[-1]} | {member} | {sha} |"
        for s, _, sha, member in rows
    )
    layouts = sorted({s.layout_url for s, *_ in rows if s.layout_url})
    layout_rows = "\n".join(f"- <{u}>" for u in layouts)
    checksum_rows = "\n".join(
        f"| {p.name} | {hashlib.sha256(p.read_bytes()).hexdigest()} |"
        for p in sorted(BRONZE_DIR.iterdir())
        if p.suffix == ".csv"
    )
    text = f"""# ccd_directory — Source Provenance

Regenerated by `src/etl/education/nces/download.py` on {today}.

## Snapshot

- **CCD directory**: SY {_sy(CCD_YEAR)} (NCES file-name year `{CCD_YEAR}`;
  repo-convention year 20{CCD_YEAR[2:]}).
- **EDGE geocodes**: {_sy(EDGE_YEAR)}, the newest EDGE public school and LEA
  files posted as of the retrieval date.
- **School characteristics**: SY {_sy(CHARACTERISTICS_YEAR)}.
- **History** (last-known attributes lookup): SY {_sy(HISTORY_YEARS[0])} to
  {_sy(HISTORY_YEARS[-1])}.

## Sources

All files are published by the National Center for Education Statistics.
Each national file is filtered to Georgia (`FIPST == "13"` for CCD files and
the 2014-15 EDGE GEOIDS files, `OPSTFIPS == "13"` for EDGE geocode files)
with every column kept verbatim; fixed-width files are split into the
columns of their record layout and each field's padding stripped.

| File | Source | GA rows | URL |
|------|--------|---------|-----|
{source_rows}

- **Retrieved**: {today} (UTC), scripted fetch (re-runnable).
- Catalogs: <https://nces.ed.gov/ccd/files.asp> (CCD) and
  <https://nces.ed.gov/programs/edge/Geographic/SchoolLocations> (EDGE).
- Record layouts of the fixed-width files (positions the layouts misprint
  are corrected by `LAYOUT_FIXES` in the download script):
{layout_rows}

## National zip checksums (pre-filter provenance)

| Zip | Member read | SHA-256 |
|-----|-------------|---------|
{zip_rows}

## File Checksums

| File | SHA-256 |
|------|---------|
{checksum_rows}

Note: `_provenance.md` and `bronze-data-structure.md` are documentation
artifacts, excluded from ingestion.
"""
    (BRONZE_DIR / "_provenance.md").write_text(text)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--zip-cache",
        type=Path,
        default=None,
        help="reuse national zips (and record layouts) saved here; save new ones",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    if args.zip_cache:
        args.zip_cache.mkdir(parents=True, exist_ok=True)

    rows: list[tuple[Source, int, str, str]] = []
    for source in sources():
        logger.info(f"Fetching {source.description}")
        ga, zip_sha, member = fetch(source, args.zip_cache)
        logger.info(f"  {ga.height} GA rows -> {source.out_name}")
        ga.write_csv(BRONZE_DIR / source.out_name)
        rows.append((source, ga.height, zip_sha, member))

    write_provenance(rows)
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
