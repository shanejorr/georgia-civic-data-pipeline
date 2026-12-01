"""Download Refugee Processing Center (RPC) bronze data for the immigration domain.

The State Department's Refugee Processing Center (Bureau of Population,
Refugees, and Migration) publishes the U.S. Refugee Admissions Program's
arrival counts. One bronze topic comes from it:

- ``refugee_arrivals`` — "Refugee Arrivals by State and Nationality": the
  count of refugees resettled in each state, by nationality, for a federal
  fiscal year. The PDF-era reports in this directory (FY2021 on) also feed the
  sibling topic ``refugee_arrivals_monthly`` (calendar months), which reads
  them from here (shared bronze; no separate download).

Two kinds of file, both saved under the publisher's own filename:

1. **Fiscal-year-end reports** from https://www.rpc.state.gov/archives —
   Excel for the older years (``FY 2012 Arrivals by State and Nationality.xls``
   … ``FY 2020 … .xlsx``) and PDF from FY2021 on (``FY 2021 Arrivals by
   State and Nationality as of 30 Sep 2021.pdf``). The links are read from
   the archives page at run time; every "Arrivals by State and Nationality"
   fiscal-year file is taken, in whatever format the archive offers. The
   "Amerasian & SIV" reports, the Region-by-Month reports and the Reports to
   Congress on the same page are deliberately not collected.
2. **The latest fiscal-year-to-date report** for the current fiscal year
   (``Refugee Arrivals by State and Nationality as of 31 August, 2026.pdf``).
   The RPC site links it only from a JavaScript-rendered widget, not from any
   static HTML, so it cannot be scraped from the site. It is found two ways:
   :data:`LATEST_REPORT_URL` pins the newest URL known when this module was
   last edited, and the Wayback Machine CDX index is queried for every
   archived URL in the ``…as of <date>.pdf`` family; the candidate with the
   newest as-of date wins. The file is fetched from rpc.state.gov itself
   (falling back to the Wayback ``id_`` raw bytes only if the live URL is
   gone). Once the archives page lists that fiscal year's year-end file the
   monthly report is superseded and no longer fetched.

The monthly report's as-of date is in its filename, so each month's file is
its own immutable bronze artifact; a new month lands as a new file that the
bronze-freshness gate flags as unanalyzed until the structure doc is re-run.

**Fiscal years.** Every RPC figure is by **federal fiscal year** (October 1 –
September 30). FY2024's year-end file is the ``as of 30 Oct 2024_updated``
re-issue, the version the archive itself links.

Bronze outputs::

    data/bronze/immigration/state_rpc/refugee_arrivals/

Usage::

    uv run python -m src.etl.immigration.state_rpc.download
    uv run python -m src.etl.immigration.state_rpc.download --topics refugee_arrivals
    uv run python -m src.etl.immigration.state_rpc.download --no-latest
    uv run python -m src.etl.immigration.state_rpc.download --force
"""

from __future__ import annotations

import argparse
import datetime as dt
import html as html_lib
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import quote, unquote, urljoin

import requests

from src.etl.immigration import _download

logger = logging.getLogger(__name__)

BRONZE_ROOT = _download.BRONZE_ROOT / "state_rpc"
SCRIPT = "src/etl/immigration/state_rpc/download.py"

RPC_ORIGIN = "https://www.rpc.state.gov"
ARCHIVES_PAGE = f"{RPC_ORIGIN}/archives"
LANDING_PAGE = f"{RPC_ORIGIN}/admissions-and-arrivals"

# The newest fiscal-year-to-date report known when this module was last
# edited. Update by hand when the CDX lookup cannot see a newer month.
LATEST_REPORT_URL = (
    f"{RPC_ORIGIN}/documents/Refugee%20Arrivals%20by%20State%20and%20Nationality"
    "%20as%20of%2031%20August,%202026.pdf"
)
# CDX prefix (unencoded; the CDX API matches on the canonical URL).
LATEST_FAMILY_PREFIX = (
    "rpc.state.gov/documents/Refugee Arrivals by State and Nationality as of "
)

CITATION = (
    "U.S. Department of State, Bureau of Population, Refugees, and Migration, "
    "Refugee Processing Center, Refugee Arrivals by State and Nationality "
    "(fiscal-year reports); analyzed by Georgia Civic Data."
)

_ANCHOR_RE = re.compile(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
_TAG_RE = re.compile(r"<[^>]+>")
# "FY 2012 Arrivals by State and Nationality.xls",
# "FY 2023 Refugee Arrivals by State and Nationality as of 30 Sep 2023.pdf",
# "FY 2024 Arrivals by State and Nationality as of 30 Oct 2024_updated.pdf".
# The word order "by State and Nationality" is what excludes the Amerasian &
# SIV reports ("by Nationality and State").
_YEAR_END_RE = re.compile(
    r"^FY\s?(\d{4}) (?:Refugee )?Arrivals by State and Nationality.*\.(xlsx?|pdf)$",
    re.I,
)
_AS_OF_RE = re.compile(r"as of (.+?)(?:_updated.*)?\.pdf$", re.I)
_DATE_FORMATS = (
    "%d %b %Y",  # 30 Sep 2024
    "%d %B %Y",  # 30 September 2024
    "%d %b, %Y",  # 31 Aug, 2026
    "%d %B, %Y",  # 31 August, 2026
    "%b %d, %Y",  # Aug 31, 2026
    "%B %d, %Y",  # August 31, 2026
    "%B %d %Y",  # August 31 2026
)


@dataclass(frozen=True)
class YearEndFile:
    """One fiscal-year-end report linked from the archives page."""

    fiscal_year: int
    name: str  # publisher's basename, URL-decoded
    url: str  # absolute, URL-encoded


@dataclass(frozen=True)
class MonthlyCandidate:
    """One ``…as of <date>.pdf`` URL, from the pinned constant or the CDX index."""

    as_of: dt.date
    name: str
    url: str
    wayback_timestamp: str | None = None


def _encode_path_url(url: str) -> str:
    """Absolute URL with the path percent-encoded (spaces, commas, ampersands)."""
    origin, _, path = url.partition("/documents/")
    return f"{origin}/documents/{quote(unquote(path), safe='/')}"


def parse_as_of(name: str) -> dt.date | None:
    """The as-of date in a monthly report's filename, in any of RPC's spellings."""
    match = _AS_OF_RE.search(unquote(name))
    if not match:
        return None
    text = " ".join(match.group(1).replace(",", ", ").split())
    for fmt in _DATE_FORMATS:
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    logger.warning("unparsed as-of date in %r", name)
    return None


def fiscal_year_of(day: dt.date) -> int:
    """Federal fiscal year containing ``day`` (FY starts October 1)."""
    return day.year + 1 if day.month >= 10 else day.year


def year_end_files(page: str) -> list[YearEndFile]:
    """Every fiscal-year-end 'Arrivals by State and Nationality' link, by FY."""
    found: dict[int, YearEndFile] = {}
    for match in _ANCHOR_RE.finditer(page):
        href = html_lib.unescape(match.group(1)).strip()
        url = urljoin(ARCHIVES_PAGE, href)
        name = unquote(url.rsplit("/", 1)[-1])
        m = _YEAR_END_RE.match(name)
        if not m:
            continue
        fy = int(m.group(1))
        if fy in found and found[fy].name != name:
            raise RuntimeError(
                f"two year-end files for FY{fy} on {ARCHIVES_PAGE}: "
                f"{found[fy].name!r} and {name!r} — pick one by hand"
            )
        found[fy] = YearEndFile(fy, name, _encode_path_url(url))
    if not found:
        raise RuntimeError(
            f"no 'Arrivals by State and Nationality' links found on {ARCHIVES_PAGE} "
            "— the page layout may have changed"
        )
    return [found[fy] for fy in sorted(found)]


def _cdx_candidates(sess: requests.Session) -> list[MonthlyCandidate]:
    """Every distinct monthly-report URL the Wayback Machine has captured."""
    params = {
        "url": LATEST_FAMILY_PREFIX + "*",
        "output": "json",
        "fl": "timestamp,original,statuscode",
        "filter": "statuscode:200",
        "collapse": "urlkey",
        "limit": "500",
    }
    try:
        resp = sess.get(_download.WAYBACK_CDX, params=params, timeout=120)
        resp.raise_for_status()
        rows = resp.json() if resp.text.strip() else []
    except (requests.RequestException, ValueError) as exc:
        logger.warning("Wayback CDX lookup failed (%s); using the pinned URL only", exc)
        return []
    out: list[MonthlyCandidate] = []
    for timestamp, original, _status in rows[1:]:
        name = unquote(original.rsplit("/", 1)[-1])
        as_of = parse_as_of(name)
        if as_of is None:
            continue
        out.append(MonthlyCandidate(as_of, name, _encode_path_url(original), timestamp))
    return out


def latest_monthly(sess: requests.Session) -> MonthlyCandidate:
    """The monthly report with the newest as-of date: pinned URL vs CDX index."""
    pinned_name = unquote(LATEST_REPORT_URL.rsplit("/", 1)[-1])
    pinned_as_of = parse_as_of(pinned_name)
    if pinned_as_of is None:
        raise RuntimeError(
            f"LATEST_REPORT_URL has no parseable as-of date: {pinned_name}"
        )
    candidates = [MonthlyCandidate(pinned_as_of, pinned_name, LATEST_REPORT_URL)]
    candidates += _cdx_candidates(sess)
    best = max(candidates, key=lambda c: c.as_of)
    if best.as_of > pinned_as_of:
        logger.info(
            "Wayback CDX shows a newer monthly report (%s) than LATEST_REPORT_URL "
            "(%s); update the constant",
            best.as_of,
            pinned_as_of,
        )
    return best


def _fetch_monthly(
    sess: requests.Session, cand: MonthlyCandidate, bronze_dir, force: bool
) -> tuple[bool, str]:
    """Download the monthly report; returns ``(ok, url actually fetched)``."""
    dest = bronze_dir / cand.name
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest.name)
        return True, cand.url
    if _download.download(sess, cand.url, dest, force=force):
        return True, cand.url
    if cand.wayback_timestamp:
        raw = _download.wayback_raw_url(cand.wayback_timestamp, cand.url)
        logger.info("live URL failed; fetching the Wayback capture %s", raw)
        return _download.download(sess, raw, dest, force=force), raw
    return False, cand.url


def fetch_refugee_arrivals(sess: requests.Session, latest: bool, force: bool) -> bool:
    """``refugee_arrivals``: every year-end report + the latest FY-to-date report."""
    topic = "refugee_arrivals"
    bronze_dir = BRONZE_ROOT / topic
    bronze_dir.mkdir(parents=True, exist_ok=True)

    files = year_end_files(_download.get_text(sess, ARCHIVES_PAGE))
    ok = True
    for f in files:
        ok &= _download.download(sess, f.url, bronze_dir / f.name, force=force)

    sources = [
        (
            f.name,
            f"RPC — Refugee Arrivals by State and Nationality, FY{f.fiscal_year} "
            f"year-end ({f.name.rsplit('.', 1)[-1].lower()})",
            f.url,
        )
        for f in files
    ]
    notes = [
        "Filenames are the publisher's own (spaces and all); the archive "
        "keeps one file per fiscal year under a fixed name, and the "
        "`as of <date>` in the FY2021+ names is RPC's own as-of date.",
        "FY2024's year-end file is the `as of 30 Oct 2024_updated` re-issue, "
        "the version the archives page links.",
        "Not collected from the same page: the `Amerasian & SIV Arrivals by "
        "Nationality and State` reports, the `Arrivals by Region by Month` "
        "reports, and the Reports to Congress.",
    ]
    coverage_end = f"FY{files[-1].fiscal_year} year-end"

    if latest:
        cand = latest_monthly(sess)
        fy = fiscal_year_of(cand.as_of)
        if fy <= files[-1].fiscal_year:
            logger.info(
                "latest monthly report (%s, FY%d) is superseded by the archive's "
                "FY%d year-end file; not fetching it",
                cand.name,
                fy,
                files[-1].fiscal_year,
            )
        else:
            fetched, url = _fetch_monthly(sess, cand, bronze_dir, force)
            ok &= fetched
            sources.append(
                (
                    cand.name,
                    f"RPC — Refugee Arrivals by State and Nationality, FY{fy} "
                    f"fiscal-year-to-date as of {cand.as_of.isoformat()} (pdf)",
                    url,
                )
            )
            coverage_end = f"FY{fy} through {cand.as_of.isoformat()}"
            notes.append(
                "The fiscal-year-to-date report is not linked from any static "
                "HTML on rpc.state.gov (the site renders its document list "
                "with JavaScript). It was located from `LATEST_REPORT_URL` "
                "and the Wayback Machine CDX index of the `…as of <date>.pdf` "
                "URL family, and fetched from the live site. It is cumulative "
                "for the fiscal year and is superseded by the archive's "
                "year-end file once that is posted."
            )

    _download.write_provenance(
        bronze_dir,
        topic=topic,
        script=SCRIPT,
        sources=sources,
        landing_page=f"{ARCHIVES_PAGE} (year-end reports); {LANDING_PAGE}",
        coverage=(
            f"Federal fiscal years FY{files[0].fiscal_year} through {coverage_end} "
            "(October 1 – September 30). One report per fiscal year, national, "
            "every state × nationality."
        ),
        citation=CITATION,
        notes=notes,
    )
    return ok


TOPICS: dict[str, Callable[[requests.Session, bool, bool], bool]] = {
    "refugee_arrivals": fetch_refugee_arrivals,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--topics", help="comma-separated topic ids to fetch (default: all)"
    )
    parser.add_argument(
        "--no-latest",
        action="store_true",
        help="skip the fiscal-year-to-date monthly report; year-end files only",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-download files that already exist (invalidates bronze checksums)",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    wanted = _download.parse_topics(args.topics, list(TOPICS))
    sess = _download.session()
    failed = [t for t in wanted if not TOPICS[t](sess, not args.no_latest, args.force)]
    if failed:
        raise SystemExit(f"failed topics: {failed}")
    logger.info("done: %d topic(s)", len(wanted))


if __name__ == "__main__":
    main()
