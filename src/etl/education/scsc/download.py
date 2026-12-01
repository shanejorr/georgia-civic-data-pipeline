"""Download the SCSC accountability data and CPF documents into bronze.

One downloader for the ``education/scsc`` sub_topic. It fetches:

1. **The data zip** (``DATA_ZIP_URL``), the "Data Download" of the Georgia
   Data Analytics Center's SCSC Accountability Dashboard
   (``DASHBOARD_URL``). The link is not an ``<a href>`` on the dashboard; it
   sits in the dashboard page's HTML. The zip holds five CSVs under
   ``scsc_data/``; each topic's CSV is extracted **unchanged** into its
   bronze dir (``TOPIC_MEMBERS``). ``scsc_operations_data.csv`` and
   ``scsc_enrollment_data.csv`` are not extracted: no topic reads them yet,
   and an extra CSV in a topic dir fails the freshness gate as UNANALYZED.
   The zip itself is kept in ``_reference/`` so a later topic can extract
   its member from the same bytes.
2. **The CPF framework and report PDFs** (``REFERENCE_DOCS``), from the CPF
   page (``CPF_PAGE_URL``), into ``_reference/``: the framework version that
   governed each school year 2019-20 to 2025-26, the all-schools CPF report
   for each school year 2019-20 to 2024-25, and the 2024-25 accountability
   presentation. They document the measures, point scales and designation
   rules the transforms rely on. ``_reference/`` starts with an underscore,
   so ``scripts/sync_topic_status.py`` never treats it as a topic.

Fetching is read-only and paced: at most one request per second per host
(``REQUEST_DELAY``). Only the exact URLs below are requested;
``data.insights.georgia.gov`` denies directory listing by design and is never
crawled.

Every fetch is recorded in ``_reference/_fetch_log.json`` (URL, HTTP
``Last-Modified``, retrieval time in UTC, SHA-256, size), and each run
rewrites ``_provenance.md`` in every topic dir and in ``_reference/`` from
that log, so a re-run that fetches nothing keeps the original retrieval
facts. Existing files are skipped unless ``--force`` is passed.

Outputs (``data/bronze/education/scsc/``):

- ``state_charter_academic_comparison/scsc_academic_data.csv``
- ``state_charter_financial_performance/scsc_financial_data.csv``
- ``state_charter_accountability_designations/scsc_school_summary_data.csv``
- ``_reference/scsc_data.zip`` and the PDFs named in ``REFERENCE_DOCS``
- ``_provenance.md`` in each of the four dirs; ``_reference/_fetch_log.json``

Usage:
    uv run python -m src.etl.education.scsc.download [--force]
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import time
import zipfile
from pathlib import Path
from urllib.parse import urlparse

import requests

from src.etl.education.scsc import SOURCE_URL

logger = logging.getLogger(__name__)

BRONZE_ROOT = Path("data/bronze/education/scsc")
REFERENCE_DIR = BRONZE_ROOT / "_reference"
FETCH_LOG = REFERENCE_DIR / "_fetch_log.json"
SCRIPT = "src/etl/education/scsc/download.py"

CPF_PAGE_URL = SOURCE_URL
DASHBOARD_URL = "https://prod.insights.georgia.gov/views/StateCharterSchoolsCommission/DB-AllSchools"
DATA_ZIP_URL = "https://data.insights.georgia.gov/doe/scsc/scsc_data.zip"
DATA_ZIP_NAME = "scsc_data.zip"
ZIP_PREFIX = "scsc_data/"

# Topic id -> the zip member it is built from (extracted under its own name).
TOPIC_MEMBERS: dict[str, str] = {
    "state_charter_academic_comparison": "scsc_academic_data.csv",
    "state_charter_financial_performance": "scsc_financial_data.csv",
    "state_charter_accountability_designations": "scsc_school_summary_data.csv",
}
# Zip members no topic reads yet (recorded in provenance, never extracted).
UNUSED_MEMBERS = ("scsc_enrollment_data.csv", "scsc_operations_data.csv")

_DOC = "https://scsc.georgia.gov/document"
# (bronze file name, description as the CPF page labels it, URL). URLs are the
# CPF page's own links, copied verbatim.
REFERENCE_DOCS: list[tuple[str, str, str]] = [
    (
        "scsc_cpf_framework_2019-20.pdf",
        "SCSC Comprehensive Performance Framework - 2019-20 Version "
        '(also labelled "New Version", adopted 2020-01-29)',
        f"{_DOC}/document/scsc-comprehensive-performance-framework-standard-version/download",
    ),
    (
        "scsc_cpf_framework_2020-21.pdf",
        "SCSC Comprehensive Performance Framework 2020-21 Version",
        f"{_DOC}/comprehensive-performance-framework/comprehensive-performance-framework-2020-21-evaluation/download",
    ),
    (
        "scsc_cpf_framework_2021-22.pdf",
        "SCSC Comprehensive Performance Framework 2021-22 Version",
        f"{_DOC}/comprehensive-performance-framework/scsccomprehensive-performance-framework2021-2022sypdf/download",
    ),
    (
        "scsc_cpf_framework_2022-23.pdf",
        "SCSC Comprehensive Performance Framework 2022-23 Version",
        f"{_DOC}/document/scsccomprehensive-performance-framework2022-23sypdf-0/download",
    ),
    (
        "scsc_cpf_framework_2023-24.pdf",
        "SCSC Comprehensive Performance Framework 2023-24 Version",
        f"{_DOC}/document/scsccomprehensive-performance-framework2023-2024sypdf-0/download",
    ),
    (
        "scsc_cpf_framework_2024-25.pdf",
        "SCSC Comprehensive Performance Framework 2024-25 Version",
        "https://scsc.georgia.gov/media/11261/download",
    ),
    (
        "scsc_cpf_framework_2025-26.pdf",
        "SCSC Comprehensive Performance Framework 2025-26 Version",
        f"{_DOC}/document/scsccpf2025-2026sypdf/download",
    ),
    (
        "scsc_cpf_report_all_schools_2019-20.pdf",
        "2019-20 CPF Report (Annual CPF Results - All Schools)",
        f"{_DOC}/annual-cpf-reports-all-schools/2019-20-cpf-report-results-all-schools/download",
    ),
    (
        "scsc_cpf_report_all_schools_2020-21.pdf",
        "2020-21 CPF Report (Annual CPF Results - All Schools)",
        f"{_DOC}/annual-cpf-reports-all-schools/2020-21-cpf-report-results-all-schools/download",
    ),
    (
        "scsc_cpf_report_all_schools_2021-22.pdf",
        "2021-22 CPF Report (Annual CPF Results - All Schools)",
        f"{_DOC}/document/scsccpf2021-2022syallschools/download",
    ),
    (
        "scsc_cpf_report_all_schools_2022-23.pdf",
        "2022-23 CPF Report (Annual CPF Results - All Schools)",
        f"{_DOC}/document/all-schools-cpf-2023pdf/download",
    ),
    (
        "scsc_cpf_report_all_schools_2023-24.pdf",
        "2023-24 CPF Report (Annual CPF Results - All Schools)",
        f"{_DOC}/document/all-schools-cpf-2023-24pdf/download",
    ),
    (
        "scsc_cpf_report_all_schools_2024-25.pdf",
        "2024-25 CPF Report (Annual CPF Results - All Schools)",
        f"{_DOC}/document/all-schools-cpf-2024-2025pdf/download",
    ),
    (
        "scsc_accountability_presentation_2024-25.pdf",
        "2024-2025 Accountability Presentation (the 2024-25 performance highlights)",
        f"{_DOC}/document/2024-2025-accountability-presentation/download",
    ),
]

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/128.0.0.0 Safari/537.36"
)
REQUEST_DELAY = 1.0  # seconds between requests to the same host (1 req/s/host)
TIMEOUT = 300

_last_request: dict[str, float] = {}


def _pace(url: str) -> None:
    """Sleep so one host never sees more than one request per REQUEST_DELAY."""
    host = urlparse(url).netloc
    wait = _last_request.get(host, 0.0) + REQUEST_DELAY - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _last_request[host] = time.monotonic()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _fetch(sess: requests.Session, url: str, dest: Path, *, pdf: bool) -> dict:
    """GET ``url`` into ``dest`` (via a ``.part`` file) and return its log entry."""
    _pace(url)
    resp = sess.get(url, timeout=TIMEOUT)
    resp.raise_for_status()
    body = resp.content
    kind, magic = ("PDF", b"%PDF") if pdf else ("zip", b"PK")
    if not body.startswith(magic):
        content_type = resp.headers.get("content-type")
        raise RuntimeError(f"{url} did not return a {kind} ({content_type})")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(body)
    tmp.rename(dest)
    logger.info("downloaded %s (%d bytes)", dest.name, len(body))
    return {
        "url": url,
        "last_modified": resp.headers.get("Last-Modified"),
        "retrieved_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sha256": _sha256(dest),
        "bytes": dest.stat().st_size,
    }


def _extract(zip_path: Path, member: str, dest: Path, *, force: bool) -> None:
    """Copy one zip member's bytes to ``dest`` unchanged."""
    if dest.exists() and not force:
        logger.info("exists, skipping: %s", dest)
        return
    with zipfile.ZipFile(zip_path) as zf:
        data = zf.read(ZIP_PREFIX + member)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)
    logger.info("extracted %s -> %s", member, dest)


def _checksum_table(directory: Path) -> str:
    rows = [
        f"| {p.name} | {_sha256(p)} |"
        for p in sorted(directory.iterdir())
        if p.is_file() and p.suffix not in {".md", ".json", ".part"}
    ]
    return "| File | SHA-256 |\n|------|---------|\n" + "\n".join(rows)


def _zip_members(zip_path: Path) -> list[tuple[str, int]]:
    with zipfile.ZipFile(zip_path) as zf:
        return [(i.filename, i.file_size) for i in zf.infolist() if not i.is_dir()]


def _write_topic_provenance(topic: str, member: str, zip_entry: dict) -> None:
    topic_dir = BRONZE_ROOT / topic
    members = _zip_members(REFERENCE_DIR / DATA_ZIP_NAME)
    member_rows = "\n".join(f"| `{name}` | {size:,} |" for name, size in members)
    text = f"""# education/scsc/{topic} — Source Provenance

Regenerated by `{SCRIPT}`.

## Source

| File | Source | URL |
|------|--------|-----|
| {member} | Member `{ZIP_PREFIX}{member}` of the SCSC Accountability Dashboard \
data download, extracted unchanged | {DATA_ZIP_URL} |

- **Publisher**: State Charter Schools Commission of Georgia (SCSC), Comprehensive
  Performance Framework (CPF) results, published through the Georgia Data Analytics
  Center (GDAC).
- **Listed on**: the "Data Download" link of GDAC's SCSC Accountability Dashboard,
  {DASHBOARD_URL} (linked from https://gdac.georgia.gov/education and from the CPF
  page, {CPF_PAGE_URL}). The link is not an `<a href>`; it is in the dashboard
  page's HTML.
- **Zip `Last-Modified`**: {zip_entry["last_modified"]}
- **Zip SHA-256**: `{zip_entry["sha256"]}` ({zip_entry["bytes"]:,} bytes); a copy is
  kept at `../_reference/{DATA_ZIP_NAME}`.
- **Retrieved**: {zip_entry["retrieved_utc"]} (UTC)
- **Method**: scripted fetch (re-runnable; existing files are skipped, pass `--force`
  to re-download).
- **Reference documents**: the CPF framework that governed each year and the
  all-schools CPF reports are in `../_reference/` (see its `_provenance.md`).

## Zip contents

| Member | Bytes |
|--------|------:|
{member_rows}

Only `{member}` is extracted here. `scsc_operations_data.csv` and
`scsc_enrollment_data.csv` are not ingested by any topic yet (enrollment duplicates
topics already served; operations is a later topic); the other two CSVs feed the
sibling `education/scsc` topics.

## File Checksums

{_checksum_table(topic_dir)}

Note: `_provenance.md` and `bronze-data-structure.md` are documentation
artifacts, excluded from ingestion.
"""
    (topic_dir / "_provenance.md").write_text(text)
    logger.info("wrote %s/_provenance.md", topic_dir)


def _write_reference_provenance(log: dict) -> None:
    sources = [
        (DATA_ZIP_NAME, "SCSC Accountability Dashboard data download (GDAC)")
    ] + [(name, desc) for name, desc, _ in REFERENCE_DOCS]
    table = "\n".join(
        f"| {name} | {desc} | {log[name]['url']} | {log[name]['last_modified']} "
        f"| {log[name]['retrieved_utc']} |"
        for name, desc in sources
    )
    text = f"""# education/scsc/_reference — Source Provenance

Regenerated by `{SCRIPT}`. Not a topic: the SCSC data download as fetched, and the
Comprehensive Performance Framework (CPF) documents the `education/scsc` topics'
bronze docs and contracts cite.

## Sources

| File | Source | URL | `Last-Modified` | Retrieved (UTC) |
|------|--------|-----|-----------------|-----------------|
{table}

- **Listed on**: the CPF page, {CPF_PAGE_URL} ("Comprehensive Performance Reports"
  table and the 2024-2025 Performance Highlights), and GDAC's SCSC Accountability
  Dashboard, {DASHBOARD_URL} (the data zip).
- **Method**: scripted fetch, at most one request per second per host
  (re-runnable; existing files are skipped, pass `--force` to re-download).
- **Framework versions**: the CPF page pairs each school year's results with the
  framework version that governed it; the file names here carry that school year.
  The 2019-20 framework is the "New Version" adopted 2020-01-29 (the CPF page: it
  took effect for 2019-20, and 2018-19 was scored under both versions). The 2025-26
  framework governs a year with no results yet; it is kept for the measure changes
  it announces.
- `_fetch_log.json` holds the same facts machine-readably; the downloader rewrites
  every `_provenance.md` from it.

## File Checksums

{_checksum_table(REFERENCE_DIR)}
"""
    (REFERENCE_DIR / "_provenance.md").write_text(text)
    logger.info("wrote %s/_provenance.md", REFERENCE_DIR)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download and re-extract existing files"
    )
    args = parser.parse_args()

    REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    log: dict = json.loads(FETCH_LOG.read_text()) if FETCH_LOG.exists() else {}
    sess = requests.Session()
    sess.headers["User-Agent"] = USER_AGENT

    targets = [(DATA_ZIP_NAME, DATA_ZIP_URL, False)] + [
        (name, url, True) for name, _, url in REFERENCE_DOCS
    ]
    for name, url, pdf in targets:
        dest = REFERENCE_DIR / name
        if dest.exists() and name in log and not args.force:
            logger.info("exists, skipping: %s", name)
            continue
        log[name] = _fetch(sess, url, dest, pdf=pdf)
        FETCH_LOG.write_text(json.dumps(log, indent=2, sort_keys=True) + "\n")

    zip_path = REFERENCE_DIR / DATA_ZIP_NAME
    names = {name for name, _ in _zip_members(zip_path)}
    expected = {ZIP_PREFIX + m for m in (*TOPIC_MEMBERS.values(), *UNUSED_MEMBERS)}
    if names != expected:
        raise SystemExit(
            f"zip members changed: unexpected {sorted(names - expected)}, "
            f"missing {sorted(expected - names)}; review before extracting"
        )
    for topic, member in TOPIC_MEMBERS.items():
        _extract(zip_path, member, BRONZE_ROOT / topic / member, force=args.force)
        _write_topic_provenance(topic, member, log[DATA_ZIP_NAME])
    _write_reference_provenance(log)
    logger.info("Bronze written to %s", BRONZE_ROOT)


if __name__ == "__main__":
    main()
