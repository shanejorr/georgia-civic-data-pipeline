"""Download Georgia Department of Corrections (GDC) bronze data.

Topics:

- ``deportation_detainers`` — the "O.C.G.A. 42-1-11.4 Monthly Report –
  Detainers for Deportation", GDC's monthly count of current inmates who have
  an active immigration detainer, broken down by country of citizenship and
  by offense. It is a Tableau dashboard exported to PDF and published at one
  fixed URL that GDC **overwrites every month**:

      https://gdc.georgia.gov/document/document/hb-1105-monthly-report/download

  Two things follow from the overwrite:

  1. **Bronze filenames carry the report's own "Data as of" date**, read from
     page 1 of the PDF after download (``gdc_deportation_detainers_2026-08-31.pdf``).
     An undated name would change content under a fixed checksum. A re-run in
     a later month fetches the live file, reads its date, and adds it only if
     that dated file is not already on disk — so the directory grows by one
     file per month and nothing already archived is touched.
  2. **Earlier months are recovered from the Wayback Machine.** The CDX index
     lists every distinct capture of the URL (one row per content digest);
     each capture's original bytes are fetched through the ``id_`` raw URL,
     dated the same way, and kept under the same naming rule. Two captures
     with the same as-of date are the same monthly release captured twice;
     the first is kept and the second recorded as a duplicate in
     ``_provenance.md`` (with its Wayback timestamp), never written.

  The CDX ``digest`` is the base32 SHA-1 of the archived bytes, so a capture
  whose digest matches a file already in bronze is recognised without being
  downloaded again. Only unknown captures are fetched, which keeps the
  monthly re-run cheap and idempotent.

Every month this run archives from the live URL gets a line in
``_live_fetch_log.jsonl`` beside the PDFs (file, URL, served-as name, fetch
date; append-only). ``_provenance.md`` is regenerated from each run, and once
GDC has overwritten a month the live fetch no longer lists it, so the log is
what keeps that month's source row: it travels with the PDFs to R2, where the
scheduled capture (``scripts/capture_gdc_bronze.sh``) and a later refresh
both pick it up. It is not a data file, so the bronze freshness gate ignores
it.

The Internet Archive is treated as a best-effort source: if the CDX lookup
or a capture download fails, the failure is logged, the rest of the topic
completes (the live file and whatever captures succeeded), ``_provenance.md``
is still written, and the process exits non-zero so the gap is visible.

Bronze output::

    data/bronze/immigration/gdc/deportation_detainers/

Usage::

    uv run python -m src.etl.immigration.gdc.download
    uv run python -m src.etl.immigration.gdc.download --topics deportation_detainers
    uv run python -m src.etl.immigration.gdc.download --force
    uv run python -m src.etl.immigration.gdc.download --bronze-root DIR
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import logging
import re
import shutil
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
import requests

from src.etl.immigration import _download

logger = logging.getLogger(__name__)

BRONZE_ROOT = _download.BRONZE_ROOT / "gdc"

LIVE_URL = "https://gdc.georgia.gov/document/document/hb-1105-monthly-report/download"
LANDING_PAGE = "https://gdc.georgia.gov/organization/about-gdc/research-and-reports"
STEM = "gdc_deportation_detainers"
LIVE_FETCH_LOG = "_live_fetch_log.jsonl"

# "Data as of: 8/31/2026 5:03:14 AM" on page 1. Tableau's PDF export has
# erratic inter-word spacing (the December 2025 release reads
# "Dataasof:12/31/20255:55:30AM"), so whitespace is optional throughout.
_AS_OF_RE = re.compile(r"Data\s*as\s*of:?\s*(\d{1,2})/(\d{1,2})/(\d{4})")
_PDF_MAGIC = b"%PDF"


@dataclass
class Report:
    """One monthly release and how it reached bronze."""

    as_of: dt.date
    name: str
    origin: str  # "live" | "wayback"
    url: str
    outcome: str  # "new" | "existing" | "duplicate" | "known"
    wayback_timestamp: str = ""
    served_as: str = ""


def read_as_of(path: Path) -> dt.date:
    """The report's "Data as of" date, from page 1 of the PDF."""
    with pdfplumber.open(path) as pdf:
        text = pdf.pages[0].extract_text(x_tolerance=1.5, y_tolerance=3) or ""
    match = _AS_OF_RE.search(text)
    if match is None:
        raise RuntimeError(f"no 'Data as of' date found on page 1 of {path.name}")
    month, day, year = (int(g) for g in match.groups())
    return dt.date(year, month, day)


def _is_pdf(path: Path) -> bool:
    with path.open("rb") as fh:
        return fh.read(len(_PDF_MAGIC)) == _PDF_MAGIC


def _wayback_digest(path: Path) -> str:
    """The Wayback CDX ``digest`` form (base32 SHA-1) of a file's bytes."""
    sha1 = hashlib.sha1()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            sha1.update(chunk)
    return base64.b32encode(sha1.digest()).decode()


def _place(
    tmp: Path, bronze_dir: Path, force: bool, written: set[Path]
) -> tuple[Path, str]:
    """Move a downloaded report to its as-of-dated bronze name.

    Returns ``(dest, outcome)``; ``outcome`` is ``new`` (written),
    ``existing`` (a byte-identical file was already there) or ``duplicate``
    (a different file already carries this as-of date — the first one wins).
    With ``force`` an existing file is replaced once per run; a second file
    for the same date in the same run is still a duplicate.
    """
    if not _is_pdf(tmp):
        raise RuntimeError(f"{tmp.name} is not a PDF (got an error page?)")
    as_of = read_as_of(tmp)
    dest = bronze_dir / f"{STEM}_{as_of.isoformat()}.pdf"
    if dest.exists() and (not force or dest in written):
        same = _download.sha256(dest) == _download.sha256(tmp)
        tmp.unlink()
        return dest, "existing" if same else "duplicate"
    shutil.move(tmp, dest)  # not Path.replace: the temp dir may be another filesystem
    written.add(dest)
    logger.info("archived %s (as of %s)", dest.name, as_of)
    return dest, "new"


def _fetch_to_temp(sess: requests.Session, url: str, tmpdir: Path) -> Path | None:
    tmp = tmpdir / "report.pdf"
    if not _download.download(sess, url, tmp, force=True):
        return None
    return tmp


def fetch_live(
    sess: requests.Session, bronze_dir: Path, force: bool, written: set[Path]
) -> Report | None:
    """Fetch the currently published report and archive it under its as-of date."""
    served_as = ""
    try:
        head = sess.head(LIVE_URL, allow_redirects=True, timeout=_download.PAGE_TIMEOUT)
        match = re.search(
            r'filename\*?="?([^";]+)"?', head.headers.get("Content-Disposition", "")
        )
        served_as = match.group(1).strip() if match else ""
    except requests.RequestException:
        pass
    with tempfile.TemporaryDirectory() as td:
        tmp = _fetch_to_temp(sess, LIVE_URL, Path(td))
        if tmp is None:
            return None
        dest, outcome = _place(tmp, bronze_dir, force, written)
    return Report(
        as_of=dt.date.fromisoformat(dest.stem.rsplit("_", 1)[-1]),
        name=dest.name,
        origin="live",
        url=LIVE_URL,
        outcome=outcome,
        served_as=served_as,
    )


def fetch_wayback(
    sess: requests.Session, bronze_dir: Path, force: bool, written: set[Path]
) -> tuple[list[Report], bool]:
    """Archive every distinct Wayback capture of the live URL. Returns (reports, ok)."""
    try:
        captures = _download.wayback_captures(LIVE_URL, sess=sess)
    except (requests.RequestException, ValueError) as exc:
        logger.error("Wayback CDX lookup failed (%s); skipping archived captures", exc)
        return [], False
    logger.info(
        "Wayback Machine lists %d distinct capture(s) of %s", len(captures), LIVE_URL
    )

    known = {
        _wayback_digest(p): p
        for p in bronze_dir.glob(f"{STEM}_*.pdf")
        if p.is_file() and not p.name.endswith(".part")
    }
    reports: list[Report] = []
    ok = True
    for cap in captures:
        ts, digest = cap["timestamp"], cap.get("digest", "")
        raw_url = _download.wayback_raw_url(ts, LIVE_URL)
        if digest in known and not force:
            dest = known[digest]
            logger.info(
                "capture %s already archived as %s (digest match)", ts, dest.name
            )
            reports.append(
                Report(
                    as_of=dt.date.fromisoformat(dest.stem.rsplit("_", 1)[-1]),
                    name=dest.name,
                    origin="wayback",
                    url=raw_url,
                    outcome="known",
                    wayback_timestamp=ts,
                )
            )
            continue
        with tempfile.TemporaryDirectory() as td:
            tmp = _fetch_to_temp(sess, raw_url, Path(td))
            if tmp is None:
                ok = False
                continue
            try:
                dest, outcome = _place(tmp, bronze_dir, force, written)
            except RuntimeError as exc:
                logger.error("capture %s: %s", ts, exc)
                ok = False
                continue
        if outcome == "new":
            known[_wayback_digest(dest)] = dest
        reports.append(
            Report(
                as_of=dt.date.fromisoformat(dest.stem.rsplit("_", 1)[-1]),
                name=dest.name,
                origin="wayback",
                url=raw_url,
                outcome=outcome,
                wayback_timestamp=ts,
            )
        )
    return reports, ok


def _earlier_sources(
    bronze_dir: Path, listed: set[tuple[str, str]]
) -> list[tuple[str, str, str]]:
    """Source rows of the previous ``_provenance.md`` this run would drop.

    A month fetched live in an earlier run is neither the live file now (GDC
    has overwritten it) nor, unless the Wayback Machine captured it, a
    capture, so regenerating from this run alone would erase where the file
    came from. Rows for files still on disk are carried forward unless this
    run lists the same ``(file, url)``; a row whose file is gone is dropped.
    """
    path = bronze_dir / "_provenance.md"
    if not path.is_file():
        return []
    sources_block = path.read_text().split("## File Checksums", 1)[0]
    rows: list[tuple[str, str, str]] = []
    for line in sources_block.splitlines():
        cells = line.strip().strip("|").split("|")
        if len(cells) < 3:
            continue
        name, url = cells[0].strip(), cells[-1].strip()
        if not name.startswith(f"{STEM}_") or (name, url) in listed:
            continue
        if (bronze_dir / name).is_file():
            rows.append((name, "|".join(cells[1:-1]).strip(), url))
    return rows


def _live_source_text(served_as: str, fetched: str) -> str:
    return (
        "GDC — live monthly report (Tableau PDF export; the URL is "
        "overwritten each month"
        + (f"; served as `{served_as}`" if served_as else "")
        + f"; fetched {fetched})"
    )


def _log_live_fetch(bronze_dir: Path, live: Report, fetched: str) -> None:
    """Append a month newly archived from the live URL to the fetch log."""
    entry = {
        "file": live.name,
        "url": live.url,
        "served_as": live.served_as,
        "fetched": fetched,
        "sha256": _download.sha256(bronze_dir / live.name),
    }
    with (bronze_dir / LIVE_FETCH_LOG).open("a") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _logged_live_sources(
    bronze_dir: Path, listed: set[tuple[str, str]]
) -> list[tuple[str, str, str]]:
    """Source rows from the live fetch log for files still on disk.

    The first entry per file wins (the log is append-only and a file is never
    rewritten without ``--force``); files this run already lists are skipped.
    """
    path = bronze_dir / LIVE_FETCH_LOG
    if not path.is_file():
        return []
    rows: list[tuple[str, str, str]] = []
    seen: set[str] = set()
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        name, url = entry["file"], entry["url"]
        if name in seen or (name, url) in listed or not (bronze_dir / name).is_file():
            continue
        seen.add(name)
        rows.append(
            (name, _live_source_text(entry.get("served_as", ""), entry["fetched"]), url)
        )
    return rows


def _write_provenance(
    bronze_dir: Path, live: Report | None, captures: list[Report], wayback_ok: bool
) -> None:
    today = dt.date.today().isoformat()
    on_disk = sorted(p.name for p in bronze_dir.glob(f"{STEM}_*.pdf"))
    sources: list[tuple[str, str, str]] = []
    notes: list[str] = []

    if live is not None:
        sources.append((live.name, _live_source_text(live.served_as, today), LIVE_URL))
        if live.outcome != "new":
            notes.append(
                f"The live file fetched on {today} carries as-of date {live.as_of} "
                "and is "
                + (
                    "byte-identical to"
                    if live.outcome == "existing"
                    else "a different byte stream from"
                )
                + f" the archived `{live.name}`; the archived file was kept."
            )
    else:
        notes.append(
            f"The live fetch of {LIVE_URL} FAILED on {today}; no new month was added."
        )

    kept = [c for c in captures if c.outcome in ("new", "known", "existing")]
    dups = [c for c in captures if c.outcome == "duplicate"]
    for c in sorted(kept, key=lambda r: r.wayback_timestamp):
        sources.append(
            (
                c.name,
                f"Wayback Machine capture `{c.wayback_timestamp}` of the GDC URL "
                "(original bytes via the `id_` raw URL)",
                c.url,
            )
        )
    sources.extend(_logged_live_sources(bronze_dir, {(s[0], s[2]) for s in sources}))
    sources.extend(_earlier_sources(bronze_dir, {(s[0], s[2]) for s in sources}))
    for c in dups:
        notes.append(
            f"Wayback capture `{c.wayback_timestamp}` carries as-of date {c.as_of}, "
            "the same "
            f"month as `{c.name}`, with different bytes; the earlier capture was "
            "kept and "
            f"this one was not written ({c.url})."
        )
    if not wayback_ok:
        notes.append(
            "The Wayback Machine lookup or a capture download FAILED on this run; "
            "re-run "
            "the downloader to pick up any capture missing from the table above."
        )
    notes.append(
        "`Data as of` timestamps in the reports are early-morning Eastern times on the "
        "as-of date (for example 8/31/2026 5:03:14 AM); the date alone names the file."
    )
    notes.append(
        "The report counts *current inmates* of GDC facilities with an active "
        "deportation detainer on the as-of date — a stock, not a monthly flow."
    )
    if on_disk:
        notes.append(
            "Months on disk: "
            + ", ".join(n.rsplit("_", 1)[-1][:-4] for n in on_disk)
            + "."
        )

    dates = [n.rsplit("_", 1)[-1][:-4] for n in on_disk]
    coverage = (
        f"monthly as-of snapshots from {min(dates)} to {max(dates)} ({len(dates)} "
        "months on disk; "
        "months not captured by the Wayback Machine before this collection began are "
        "gone — "
        "GDC keeps no archive)"
        if dates
        else "no files on disk"
    )
    _download.write_provenance(
        bronze_dir,
        topic="deportation_detainers",
        script="src/etl/immigration/gdc/download.py",
        sources=sources,
        landing_page=(
            f"{LANDING_PAGE} (links the download URL directly; the document node "
            f"{LIVE_URL.rsplit('/download', 1)[0]} redirects to it)"
        ),
        coverage=coverage,
        citation=(
            "Georgia Department of Corrections, O.C.G.A. § 42-1-11.4 Monthly Report — "
            "Detainers for Deportation (monthly PDF; earlier months via the Internet "
            "Archive's Wayback Machine); compiled by Georgia Civic Data."
        ),
        release_stamp=(
            'the report\'s own "Data as of" date, read from page 1 of the PDF after '
            "download. GDC overwrites the file in place every month, so the date is "
            "what "
            "makes each bronze file immutable; two captures with the same date are one "
            "release and only the first is kept."
        ),
        notes=notes,
    )


def fetch_deportation_detainers(
    sess: requests.Session, force: bool, root: Path = BRONZE_ROOT
) -> bool:
    """``deportation_detainers``: the live report plus every Wayback capture."""
    bronze_dir = root / "deportation_detainers"
    bronze_dir.mkdir(parents=True, exist_ok=True)
    written: set[Path] = set()
    live = fetch_live(sess, bronze_dir, force, written)
    if live is not None and live.outcome == "new":
        _log_live_fetch(bronze_dir, live, dt.date.today().isoformat())
    captures, wayback_ok = fetch_wayback(sess, bronze_dir, force, written)
    _write_provenance(bronze_dir, live, captures, wayback_ok)
    return live is not None and wayback_ok


TOPICS: dict[str, Callable[[requests.Session, bool, Path], bool]] = {
    "deportation_detainers": fetch_deportation_detainers,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topics", help="comma-separated topic ids (default: all)")
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-fetch and replace archived months (invalidates bronze checksums)",
    )
    parser.add_argument(
        "--bronze-root",
        type=Path,
        default=BRONZE_ROOT,
        help=(
            "directory holding the topic folders (default: %(default)s); the "
            "scheduled capture points this outside the repo"
        ),
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    session = _download.session()
    failed = [
        topic
        for topic in _download.parse_topics(args.topics, list(TOPICS))
        if not TOPICS[topic](session, args.force, args.bronze_root)
    ]
    if failed:
        raise SystemExit(f"incomplete topics (see log): {failed}")
    logger.info("done")


if __name__ == "__main__":
    main()
