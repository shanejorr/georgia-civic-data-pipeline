"""Download: fill the school attendance-zone bronze from ``sources.yaml``.

For each district (optionally filtered), calls each zone source's and each
second copy's adapter ``download`` (plus the statewide NCES SABS 2015-16 file
the validator compares against) through the shared paced, cached
:class:`Fetcher`, then rewrites the git-tracked ``fetch_log.yaml`` and the
generated checksum section of
``data/bronze/education/school_zones/school_attendance_zones/bronze-data-structure.md``
(every file under the bronze dir, plus the census reference files the zones
are clipped to, pinned by relative path).

Usage (from the repo root)::

    uv run python -m \\
        src.etl.education.school_zones.school_attendance_zones.download \\
        [--district 667 ...] [--tier A] [--force]
"""

from __future__ import annotations

import argparse
import hashlib
import logging
from pathlib import Path

from src.etl.census.reference.school_districts import download as districts_dl
from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._fetch import Fetcher
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    get_adapter,
)

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/education/school_zones/school_attendance_zones")
DOC = BRONZE_DIR / "bronze-data-structure.md"
BEGIN = "<!-- BEGIN GENERATED CHECKSUMS (download.py) -->"
END = "<!-- END GENERATED CHECKSUMS -->"

# Census reference inputs every zone depends on, pinned into this topic's
# freshness gate by path relative to BRONZE_DIR.
REFERENCE_FILES = [
    Path("../../../census/reference/school_districts") / districts_dl.layer_file(layer)
    for layer in ("unsd", "elsd", "scsd")
]
DATA_SUFFIXES = {
    ".json", ".geojson", ".kml", ".kmz", ".zip", ".pdf", ".png", ".jpg", ".jpeg",
    ".gif", ".webp", ".tif", ".tiff", ".html", ".xml", ".csv", ".xlsx", ".xls",
    ".txt", ".pbf", ".pptx", ".docx", ".svg", ".shp", ".shx", ".dbf", ".prj",
    ".img",  # a slide-deck image, PNG or JPEG
}  # fmt: skip


def _sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_checksums() -> int:
    """Rewrite the generated checksum section of the bronze doc."""
    files = sorted(
        p
        for p in BRONZE_DIR.rglob("*")
        if p.is_file() and p.suffix.lower() in DATA_SUFFIXES
    )
    rows = [f"| {p.relative_to(BRONZE_DIR).as_posix()} | {_sha(p)} |" for p in files]
    rows += [
        f"| {ref.as_posix()} | {_sha(BRONZE_DIR / ref)} |" for ref in REFERENCE_FILES
    ]
    block = "\n".join(
        [BEGIN, "", "| File | SHA-256 |", "|------|---------|", *rows, "", END]
    )
    text = DOC.read_text()
    if BEGIN in text and END in text:
        head, rest = text.split(BEGIN, 1)
        _, tail = rest.split(END, 1)
        text = head + block + tail
    else:
        text = text.rstrip() + "\n\n## File Checksums\n\n" + block + "\n"
    DOC.write_text(text)
    return len(rows)


SABS_DIR = BRONZE_DIR / "_nces_sabs_1516"
SABS_URL = "https://nces.ed.gov/opengis/rest/services/K12_School_Locations/SABS_1516/MapServer/0"
SABS_FIELDS = "ncessch,schnam,leaid,gslo,gshi,level,defacto,openEnroll,MultiBdy"
SABS_PAGE = 250


def download_sabs(fetcher: Fetcher) -> None:
    """The NCES School Attendance Boundary Survey 2015-16 polygons for Georgia
    (historical; compared zone by zone, never published)."""
    if list(SABS_DIR.glob("page*.geojson")) and not fetcher.force:
        return
    from src.etl.education.school_zones.school_attendance_zones.adapters import (
        arcgis_rest,
    )

    ids = fetcher.request(
        SABS_URL + "/query",
        params={"where": "leaid like '13%'", "returnIdsOnly": "true", "f": "json"},
    ).json()["objectIds"]
    ids = sorted(ids)
    for k in range(0, len(ids), SABS_PAGE):
        chunk = ids[k : k + SABS_PAGE]
        fetcher.fetch(
            SABS_URL + "/query",
            SABS_DIR / f"page{k // SABS_PAGE:03d}.geojson",
            method="POST",
            request_desc=f"Georgia (leaid 13*) objectIds {chunk[0]}..{chunk[-1]}",
            validate=arcgis_rest._check_features,
            data={
                "objectIds": ",".join(str(x) for x in chunk),
                "outFields": SABS_FIELDS,
                "outSR": "4326",
                "returnGeometry": "true",
                "f": "geojson",
            },
        )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--district", action="append", default=[], help="district code(s)")
    ap.add_argument("--tier", action="append", default=[], help="tier(s), e.g. A")
    ap.add_argument("--force", action="store_true", help="re-fetch cached files")
    args = ap.parse_args()

    districts = reg.load_sources()
    fetcher = Fetcher(BRONZE_DIR, force=args.force)
    for code, district in sorted(districts.items()):
        if args.district and code not in args.district:
            continue
        if args.tier and district.tier not in args.tier:
            continue
        if district.pending or district.blocker:
            continue
        for source in (*district.zones, *district.copies):
            adapter = get_adapter(source.adapter)
            try:
                adapter.download(district, source, BRONZE_DIR / code, fetcher)
            finally:
                fetcher.write_log()
    try:
        download_sabs(fetcher)
    finally:
        fetcher.write_log()
    n = write_checksums()
    logger.info(f"{fetcher.fetched} file(s) fetched; checksum table lists {n} files")


if __name__ == "__main__":
    main()
