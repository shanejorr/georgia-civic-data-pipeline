"""Download USCIS bronze data.

Topics:

- ``daca_recipients`` — USCIS's **Active DACA Recipients** series: point-in-time
  counts of people holding Deferred Action for Childhood Arrivals, by state of
  residence, core-based statistical area, country of birth, sex, age, marital
  status and month of DACA expiration. USCIS posts one file per federal fiscal
  quarter (snapshot dates Dec 31 / Mar 31 / Jun 30 / Sep 30) and, before FY2020,
  at irregular month-ends. The format changed over time — PDF (2017–2023),
  companion CSVs for some quarters (2017–2023), xlsx from FY2024 Q1 on.

  **Links are read from the USCIS data listing at run time.** The listing
  (``…/immigration-and-citizenship-data?query=Active DACA``) is paged; every
  page is scraped until one yields no matching file, and each file link's
  visible title is kept for ``_provenance.md``. The listing mixes two DACA
  series and this downloader keeps only one:

  - **kept — the active-recipient population**: ``active_daca_recipients_*``,
    ``Active DACA Recipients – <date>``, ``Approximate Active DACA
    Recipients`` (including the ``Demographics`` companions of early 2019),
    ``DACA_Population_Data_*``, ``Current_DACA_Pop_Rounded_*`` (the
    by-expiration-month CSV that accompanies a PDF quarter) and
    ``DACA_Population_Receipts_since_Injunction_*`` (2019–2020 files that
    carry the population tables first and an I-821D receipts table after);
  - **excluded — Form I-821D performance/receipts data**:
    ``daca_performancedata_*``, ``DACA_FY19_Q*``, ``DACA_fy2014_qtr*``,
    ``I821d_*``, the 2012–2015 monthly/quarterly receipt reports,
    ``DACA_Receipts_Since_Injunction_*``, ``Approximate_DACA_Pending_*``,
    ``DACA_Expiration_Data_*``, renewal, military, termination and FOIA files.
    Those count applications and adjudications, a different event from the
    population stock, and would need their own topic.

  Where a quarter offers both a PDF and a CSV, both are taken; xlsx quarters
  offer nothing else. Bronze filenames are the publisher's own basenames,
  URL-decoded (USCIS never overwrites a quarter's file; new quarters are new
  URLs, and revisions get a ``_v1`` suffix). One basename is served from two
  paths with different content (``Current_DACA_Pop_Rounded_FY22.csv`` under
  ``/document/data/`` is the June 30, 2022 table, under ``/document/reports/``
  the December 31, 2021 table): the ``/data/`` copy keeps the bare name and
  the other gains a ``_reports`` suffix.

  One file the listing omits is pinned in :data:`SUPPLEMENTAL`: the
  April 30, 2019 recipients table, whose Demographics/Pending/Receipts
  companions are listed but whose main file is not. USCIS posted no active-
  recipients file for FY2023 Q3 (June 30, 2023) at all.

Bronze output::

    data/bronze/immigration/uscis/daca_recipients/

Usage::

    uv run python -m src.etl.immigration.uscis.download
    uv run python -m src.etl.immigration.uscis.download --topics daca_recipients
    uv run python -m src.etl.immigration.uscis.download --force
"""

from __future__ import annotations

import argparse
import html as html_lib
import logging
import re
import urllib.parse
from collections.abc import Callable

import requests

from src.etl.immigration import _download

logger = logging.getLogger(__name__)

BRONZE_ROOT = _download.BRONZE_ROOT / "uscis"

USCIS = "https://www.uscis.gov"
LISTING_URL = f"{USCIS}/tools/reports-and-studies/immigration-and-citizenship-data"
LISTING_QUERY = "Active DACA"
ITEMS_PER_PAGE = 100
MAX_PAGES = 20

# Active-recipient population files, matched on the URL-decoded basename.
# USCIS numbered the January/February 2019 attachments (``1_…``, ``5._…``);
# the optional leading ordinal keeps them in.
INCLUDE_RE = re.compile(
    r"""^(\d+\.?_)?(
        active[ _]?daca[ _]?recipients |
        approximate[ _]active[ _]daca[ _](recipients|receipts) |
        daca_population_data |
        current_daca_pop\.?_rounded |
        daca_population_receipts_since_injunction
    )""",
    re.I | re.X,
)
_ANCHOR_RE = re.compile(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_FILE_PATH = "/sites/default/files/document/"

SUPPLEMENTAL: tuple[tuple[str, str], ...] = (
    (
        f"{USCIS}/sites/default/files/document/data/"
        "Approximate_Active_DACA_Recipients_-_Apr_30_2019.pdf",
        "Approximate Active DACA Recipients - Apr. 30, 2019 (not linked from the "
        "listing, which carries only that month's Demographics, Pending and Receipts "
        "files; URL follows the listed files' naming)",
    ),
)


def _listing_page(sess: requests.Session, page: int) -> str:
    params = {
        "ddt_mon": "",
        "ddt_yr": "",
        "query": LISTING_QUERY,
        "items_per_page": str(ITEMS_PER_PAGE),
        "page": str(page),
    }
    resp = sess.get(LISTING_URL, params=params, timeout=_download.PAGE_TIMEOUT)
    resp.raise_for_status()
    return resp.text


def _file_links(page_html: str) -> dict[str, str]:
    """``{absolute url: visible title}`` for every document link on a listing page."""
    out: dict[str, str] = {}
    for match in _ANCHOR_RE.finditer(page_html):
        href = html_lib.unescape(match.group(1)).strip()
        if _FILE_PATH not in href:
            continue
        url = href if href.startswith("http") else USCIS + href
        text = " ".join(html_lib.unescape(_TAG_RE.sub(" ", match.group(2))).split())
        out.setdefault(url, text)
    return out


def basename(url: str) -> str:
    return urllib.parse.unquote(url.rsplit("/", 1)[-1])


def scrape_listing(sess: requests.Session) -> tuple[dict[str, str], int]:
    """All active-recipient links on the listing: ``(links, excluded_daca_count)``."""
    kept: dict[str, str] = {}
    excluded: set[str] = set()
    for page in range(MAX_PAGES):
        links = _file_links(_listing_page(sess, page))
        matched = 0
        for url, text in links.items():
            name = basename(url)
            if INCLUDE_RE.match(name):
                if url not in kept:
                    kept[url] = text
                    matched += 1
            elif re.search(r"daca|821d", name, re.I):
                excluded.add(url)
        logger.info(
            "listing page %d: %d document links, %d new active-recipient files",
            page,
            len(links),
            matched,
        )
        if matched == 0:
            break
    else:
        logger.warning("stopped after %d listing pages; more may exist", MAX_PAGES)
    if not kept:
        raise RuntimeError(
            f"no active-recipient files found on {LISTING_URL} — layout changed?"
        )
    return kept, len(excluded)


def bronze_names(urls: list[str]) -> dict[str, str]:
    """``{url: bronze filename}`` — publisher basenames, `/data/` wins a collision."""
    ordered = sorted(
        urls, key=lambda u: (basename(u).lower(), "/document/data/" not in u, u)
    )
    taken: dict[str, str] = {}
    names: dict[str, str] = {}
    for url in ordered:
        name = basename(url)
        if name in taken and taken[name] != url:
            parent = url.rsplit("/", 2)[-2]
            stem, suffix = name.rsplit(".", 1)
            name = f"{stem}_{parent}.{suffix}"
        taken[name] = url
        names[url] = name
    return names


def fetch_daca_recipients(sess: requests.Session, force: bool) -> bool:
    """``daca_recipients``: every active-recipient file listed, plus SUPPLEMENTAL."""
    bronze_dir = BRONZE_ROOT / "daca_recipients"
    bronze_dir.mkdir(parents=True, exist_ok=True)

    links, excluded = scrape_listing(sess)
    for url, text in SUPPLEMENTAL:
        links.setdefault(url, text)
    names = bronze_names(list(links))

    ok = True
    sources: list[tuple[str, str, str]] = []
    for url in sorted(links, key=lambda u: names[u].lower()):
        name = names[url]
        if not _download.download(sess, url, bronze_dir / name, force=force):
            ok = False
            continue
        sources.append((name, f"USCIS — {links[url]}", url))

    collisions = sorted(n for u, n in names.items() if n != basename(u))
    notes = [
        f"{len(sources)} files on disk; the listing also offered {excluded} "
        "DACA/I-821D "
        "links from the Form I-821D performance and receipts series, which were "
        "excluded on purpose (applications and adjudications are a different event "
        "from the population stock).",
        "Snapshot cadence: irregular month-ends 2017-09-04 through 2019-04-30, then "
        "federal fiscal quarter-ends (Dec 31, Mar 31, Jun 30, Sep 30) from 2019-06-30 "
        "on. No file exists for FY2023 Q3 (2023-06-30), for 2017-12-31, or for "
        "2018-12-31 (USCIS posted 2018-11-30 instead).",
        "Formats by era: PDF only 2017–2020 with CSV companions for 2017-09-04 and "
        "2018-08-31; PDF 2020-12-31 through FY2023 Q4 with a by-expiration-month CSV "
        "companion for most quarters (a full-table CSV for 2021-09-30); xlsx from "
        "FY2024 Q1 (2023-12-31) on. USCIS marks revised quarterly files `_v1`.",
        "Files under `/document/data/` and `/document/reports/` are the same series; "
        "the "
        "path is an artefact of how USCIS attached each quarter's release."
        + (
            " Basename collisions resolved by suffixing the non-`/data/` copy: "
            + ", ".join(f"`{n}`" for n in collisions)
            + " (the `/reports/` `Current_DACA_Pop_Rounded_FY22.csv` is the December "
            "31, "
            "2021 table; the `/data/` one is June 30, 2022)."
            if collisions
            else ""
        ),
        "`Approximate Active DACA Receipts - March 31, 2020.pdf` is titled "
        "*Recipients* "
        "inside; the `Receipts` in the filename is USCIS's typo, kept verbatim.",
    ]
    _download.write_provenance(
        bronze_dir,
        topic="daca_recipients",
        script="src/etl/immigration/uscis/download.py",
        sources=sources,
        landing_page=(
            f"{LISTING_URL}?ddt_mon=&ddt_yr=&query=Active%20DACA"
            "&items_per_page=100&page=0 "
            "(scraped page by page at run time)"
        ),
        coverage=(
            "point-in-time snapshots of the active DACA population from 2017-09-04 to "
            "2026-06-30 (FY2026 Q3), by state/territory, CBSA, country of birth, sex, "
            "age, marital status and month of DACA expiration; the series keeps "
            "growing "
            "by one file per federal fiscal quarter"
        ),
        citation=(
            "U.S. Citizenship and Immigration Services, Active DACA Recipients "
            "(quarterly), Immigration and Citizenship Data; compiled by Georgia "
            "Civic Data."
        ),
        release_stamp=None,
        notes=notes,
    )
    return ok


TOPICS: dict[str, Callable[[requests.Session, bool], bool]] = {
    "daca_recipients": fetch_daca_recipients,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topics", help="comma-separated topic ids (default: all)")
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-fetch existing files (invalidates bronze checksums)",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    session = _download.session()
    failed = [
        topic
        for topic in _download.parse_topics(args.topics, list(TOPICS))
        if not TOPICS[topic](session, args.force)
    ]
    if failed:
        raise SystemExit(f"incomplete topics (see log): {failed}")
    logger.info("done")


if __name__ == "__main__":
    main()
