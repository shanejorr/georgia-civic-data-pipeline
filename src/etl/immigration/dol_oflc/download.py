"""Download DOL OFLC program disclosure data (the work-visa programs).

The Office of Foreign Labor Certification (OFLC) publishes, for every labor
certification program it runs, a public **disclosure file**: one row per
application (case) with the employer, the job, the worksite, the number of
workers requested and certified, and the determination. Everything is listed
on one page, https://www.dol.gov/agencies/eta/foreign-labor/performance,
which this script reads at run time; **no file URL is hardcoded**. Links are
selected by regular expressions on the program, the file kind, the federal
fiscal year and the quarter, and DOL's own basenames are kept (they carry the
fiscal year and quarter).

Topics (one bronze directory each under ``data/bronze/immigration/dol_oflc/``):

- ``h2a_certifications`` — H-2A temporary agricultural labor certifications
  (Forms ETA-9142A / ETA-790A): the disclosure file, the two Addendum B
  worksite files (additional places of employment; additional housing), their
  record layouts, and the selected-statistics PDFs.
- ``h2b_certifications`` — H-2B temporary non-agricultural labor
  certifications (Form ETA-9142B): the disclosure file, Appendix A (additional
  worksites, with ``WORKSITE_COUNTY`` and per-worksite worker counts), both
  record layouts, and the selected-statistics PDFs. Appendix C (foreign labor
  recruiters) and Appendix D (employer-clients of job contractors) carry no
  worksite geography and are not collected.
- ``h1b_lca_positions`` — Labor Condition Applications for H-1B, H-1B1 and
  E-3 positions (Form ETA-9035): the disclosure files, the ``LCA_Worksites``
  files (one row per worksite with ``WORKSITE_COUNTY``), record layouts, and
  selected statistics. **Opt-in only** (name it in ``--topics``): each
  disclosure file is 55–290 MB and a full pull is about 2.5 GB. Run it alone.

Fiscal years and the cumulative rule
------------------------------------
Files are organized by **federal fiscal year** (Oct 1 – Sep 30) and start at
:data:`FIRST_FISCAL_YEAR` (FY2020), the first year of the FLAG-era record
layouts; the page says the FY2020+ layouts differ substantially from earlier
years. The page states that "each data set is cumulative for the fiscal year,
containing unique records identified by the applicable OFLC case number
based on the most recent date a case determination decision was issued", so
for a cumulative kind only the **newest quarter listed per fiscal year** is
taken (an annual file with no quarter token counts as Q4). For a finished
year that is the Q4 / full-year file; for the current year it is the
"Latest Quarterly Updates" file, which the page says covers determinations
issued from October 1 through the end of that quarter.

**LCA disclosure files are the exception.** For finished years the page lists
all four quarters, and they are **not** a clean cumulative series: measured on
the data 2026-09-23, FY2020, FY2022 and FY2024 are four disjoint quarterly
slices (zero case overlap), FY2025 is four slices in which a few hundred
cases re-determined ``Certified`` → ``Certified - Withdrawn`` recur in later
quarters, and FY2021 Q2/Q3 and FY2023 Q2 are year-to-date files that restate
the earlier quarters. The current-year file
(``LCA_Disclosure_Data_FY2026_Q3.xlsx``) is year-to-date, as the page says.
The LCA disclosure kind is therefore marked ``cumulative=False``: every listed
quarter of a finished year is taken, and the current year's single
year-to-date file is taken as listed. A fiscal year is the **union of its
files deduplicated by ``CASE_NUMBER``, keeping the latest ``DECISION_DATE``**
— that rule reproduces DOL's published application counts for every year
(see the topic's ``bronze-data-structure.md``). When FY2026 finishes, DOL will
replace the year-to-date file with quarterly files — one of them under the
**same basename** at a different URL — which the re-issue check below
reports. ``LCA_Worksites`` is one file per year and is treated as cumulative.

Idempotence and re-issued files
-------------------------------
Existing files are skipped; ``--force`` re-downloads (which invalidates the
checksum table in ``bronze-data-structure.md``). Two warnings help a re-run
after DOL updates the page:

- a bronze file whose basename is now listed at a **different URL** than the
  one recorded in the previous ``_provenance.md`` (the publisher re-issued
  it, e.g. a year-to-date file replaced by a same-named quarterly slice);
- a bronze file that is **no longer selected** (superseded, e.g. FY2026 Q3
  once the Q4 file is posted). Nothing is deleted — retiring a bronze file is
  a deliberate act.

dol.gov transport quirks
------------------------
The HTML page answers only over HTTP/2 to a browser identity;
:func:`src.etl.immigration._download.get_text` falls back to ``curl --http2``
on the 403. The file URLs are served over HTTP/1.1 to the same browser
identity, but only as a *navigation from the listing page*: Akamai returns
403 to a request that looks like a direct address-bar navigation to a file
(``Sec-Fetch-Site: none`` and no ``Referer``) and to every ``HEAD``. Sending
the ``Referer`` of the performance page with ``Sec-Fetch-Site: same-origin``
— exactly what a browser sends when the link is clicked — is served. That is
:data:`FILE_HEADERS`. ``Range`` requests are honored (206).

One more: Akamai's Bot Manager issues its session cookie (``bm_s``/``bm_so``)
on a successful response to a **PDF** path and refuses the ``.xlsx`` paths
(403) to a session that has no cookie yet. A browser gets the cookie from the
page itself, but here the page is fetched by curl in a separate process, so
:func:`warm_session` first asks for one byte of a listed record-layout PDF;
every download after that is served.

Usage::

    uv run python -m src.etl.immigration.dol_oflc.download
    uv run python -m src.etl.immigration.dol_oflc.download \\
        --topics h2a_certifications,h2b_certifications
    uv run python -m src.etl.immigration.dol_oflc.download \\
        --topics h1b_lca_positions            # large; run alone
    uv run python -m src.etl.immigration.dol_oflc.download --force
"""

from __future__ import annotations

import argparse
import html as html_lib
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit, urlunsplit

import requests

from src.etl.immigration import _download as shared

logger = logging.getLogger(__name__)

BRONZE_ROOT = shared.BRONZE_ROOT / "dol_oflc"

PERFORMANCE_URL = "https://www.dol.gov/agencies/eta/foreign-labor/performance"

# First federal fiscal year collected: the FLAG-era record layouts.
FIRST_FISCAL_YEAR = 2020

# What a browser sends when a link on the performance page is clicked. Akamai
# refuses the file paths without it (see the module docstring).
FILE_HEADERS: dict[str, str] = {
    "Referer": PERFORMANCE_URL,
    "Sec-Fetch-Site": "same-origin",
}

_MAGIC: dict[str, bytes] = {".xlsx": b"PK\x03\x04", ".pdf": b"%PDF"}

_ANCHOR_RE = re.compile(r'<a\s[^>]*?href="([^"]+)"[^>]*>(.*?)</a>', re.I | re.S)
_TAG_RE = re.compile(r"<[^>]+>")
_FY_RE = re.compile(r"FY_?(\d{4}|\d{2})(?:_Q([1-4]))?", re.I)
_WINDOW_RE = re.compile(
    r"cover determinations issued between\s+(\w+ \d{1,2}, \d{4})\s+and\s+"
    r"(\w+ \d{1,2}, \d{4})",
    re.I,
)
_PROVENANCE_ROW_RE = re.compile(
    r"^\| ([^|]+?) \| [^|]* \| (https?://[^|\s]+) \|$", re.M
)


@dataclass(frozen=True)
class Kind:
    """One family of files within a program, matched on DOL's basename.

    Attributes:
        label: Human description for ``_provenance.md``.
        pattern: Regex matched against the URL-decoded basename.
        cumulative: Quarterly releases restate the fiscal year to date, so
            only the newest quarter listed per fiscal year is taken. ``False``
            keeps every listed quarter (disjoint slices).
    """

    label: str
    pattern: re.Pattern[str]
    cumulative: bool = True


@dataclass(frozen=True)
class Topic:
    topic: str
    program: str
    description: str
    kinds: tuple[Kind, ...]
    not_collected: tuple[str, ...] = ()


@dataclass(frozen=True)
class Listed:
    """A file link on the performance page."""

    name: str  # DOL's basename, URL-decoded
    url: str


@dataclass(frozen=True)
class Selected:
    kind: Kind
    fiscal_year: int
    quarter: int | None  # None = annual file with no quarter token
    name: str
    url: str

    @property
    def effective_quarter(self) -> int:
        return 4 if self.quarter is None else self.quarter


def _kind(label: str, pattern: str, *, cumulative: bool = True) -> Kind:
    return Kind(label, re.compile(pattern, re.I), cumulative)


_FY = r"FY_?\d{2,4}(?:_Q[1-4])?"

TOPICS: dict[str, Topic] = {
    "h2a_certifications": Topic(
        topic="h2a_certifications",
        program="H-2A",
        description=(
            "H-2A temporary agricultural labor certifications (Forms ETA-9142A and "
            "ETA-790A): one row per application with employer, job, first worksite "
            "(city/state/ZIP/county), housing location, and the workers requested "
            "and certified"
        ),
        kinds=(
            _kind(
                "disclosure data (Forms ETA-9142A/ETA-790A; one row per application)",
                rf"^H-?2A_Disclosure_Data_{_FY}\.xlsx$",
            ),
            _kind(
                "Addendum B — additional places of employment (one row per extra "
                "worksite; city/state/ZIP/county and workers)",
                rf"^H-?2A_(FY\d{{4}}_)?Addendum_?B_Employ(ment)?(_Record)?(_{_FY})?\.xlsx$",
            ),
            _kind(
                "Addendum B — additional housing locations (one row per extra "
                "housing site; city/state/ZIP/county, units, occupancy)",
                rf"^H-?2A_(FY\d{{4}}_)?Addendum_?B_Housing(_{_FY})?\.xlsx$",
            ),
            _kind(
                "record layout for the disclosure data (PDF)",
                rf"^H-?2A_Record_Layout_{_FY}\.pdf$",
            ),
            _kind(
                "record layout for Addendum B — employment (PDF)",
                rf"^H-?2A_Addendum_B_Employment_Record_Layout_{_FY}\.pdf$",
            ),
            _kind(
                "record layout for Addendum B — housing (PDF)",
                rf"^H-?2A_Addendum_B_Housing_Record_Layout_{_FY}\.pdf$",
            ),
            _kind(
                "selected statistics — OFLC's own fiscal-year summary, incl. "
                "positions certified by state of employment (PDF)",
                rf"^H-?2A_Selected[_ ]Statistics_{_FY}\.pdf$",
            ),
        ),
        not_collected=(
            "H-2A Addendum A (crop or agricultural activity and wage per job "
            "order; a work *state* only, no county) and its record layouts — "
            "FY2025 is split into `old_form` (ETA-790A v2) and `New_Form` (v3) "
            "files after the Farmworker Protection Final Rule.",
        ),
    ),
    "h2b_certifications": Topic(
        topic="h2b_certifications",
        program="H-2B",
        description=(
            "H-2B temporary non-agricultural labor certifications (Form ETA-9142B): "
            "one row per application with employer, job, first worksite "
            "(city/state/ZIP/county), and the workers requested and certified"
        ),
        kinds=(
            _kind(
                "disclosure data (Form ETA-9142B; one row per application)",
                rf"^H-?2B_Disclosure(_Data)?_{_FY}\.xlsx$",
            ),
            _kind(
                "Appendix A — additional worksites (one row per extra worksite; "
                "city/state/county, MSA, crew, workers, dates, wage)",
                rf"^H-?2B_(FY\d{{4}}_)?Appendix_A(_{_FY})?\.xlsx$",
            ),
            _kind(
                "record layout for the disclosure data (PDF)",
                rf"^H-?2B_Record_Layout_{_FY}\.pdf$",
            ),
            _kind(
                "record layout for Appendix A (PDF)",
                rf"^H-?2B_Appendix_A_Record_Layout_{_FY}\.pdf$",
            ),
            _kind(
                "selected statistics — OFLC's own fiscal-year summary, incl. "
                "positions certified by state of employment (PDF)",
                rf"^H-?2B_Selected[_ ]Statistics_{_FY}\.pdf$",
            ),
        ),
        not_collected=(
            "H-2B Appendix C (foreign labor recruiters: recruiter names and "
            "addresses, no worksite) and Appendix D (employer-clients of job "
            "contractors: client business name, address, NAICS and point of "
            "contact — a client's address, not a worksite), with their record "
            "layouts.",
        ),
    ),
    "h1b_lca_positions": Topic(
        topic="h1b_lca_positions",
        program="LCA (H-1B, H-1B1, E-3)",
        description=(
            "Labor Condition Applications (Form ETA-9035) for H-1B, H-1B1 and E-3 "
            "positions: one row per application with employer, job, wage, primary "
            "worksite (city/state/ZIP/county) and the worker positions requested"
        ),
        kinds=(
            _kind(
                "disclosure data (Form ETA-9035; one row per application). Finished "
                "years are four quarterly files (mostly disjoint slices; some "
                "restate earlier quarters) to be unioned and deduplicated by case "
                "number; the current year is one year-to-date file",
                r"^LCA_Disclosure_Data_FY\d{4}_Q[1-4]\.xlsx$",
                cumulative=False,
            ),
            _kind(
                "worksites (one row per worksite listed on the application; "
                "city/state/ZIP/county, workers placed, wage)",
                rf"^LCA_(FY\d{{4}}_)?Worksites(_{_FY})?\.xlsx$",
            ),
            _kind(
                "record layout for the disclosure data (PDF)",
                rf"^LCA_Record_Layout_{_FY}\.pdf$",
            ),
            _kind(
                "record layout for the worksites file (PDF)",
                rf"^LCA_Worksites?_Record_Layout_{_FY}\.pdf$",
            ),
            _kind(
                "selected statistics — OFLC's own fiscal-year summary, incl. "
                "positions certified by state of employment (PDF)",
                rf"^LCA_Selected[_ ]Statistics_{_FY}\.pdf$",
            ),
        ),
        not_collected=(
            "LCA Appendix A (additional employer information for H-1B dependent "
            "or willful-violator employers; no worksite) and its record layouts.",
        ),
    ),
}

# The LCA pull is ~2.5 GB and is meant to run alone.
DEFAULT_TOPICS: tuple[str, ...] = ("h2a_certifications", "h2b_certifications")


# --- page parsing -----------------------------------------------------------


def _normalize_url(href: str) -> str:
    """Absolute URL for a page href; collapses ``//media/`` to ``/media/``."""
    url = urljoin(PERFORMANCE_URL, html_lib.unescape(href).strip())
    parts = urlsplit(url)
    path = re.sub(r"/{2,}", "/", parts.path)
    return urlunsplit((parts.scheme, parts.netloc, path, parts.query, ""))


def page_listing(page_html: str) -> list[Listed]:
    """Every ``.xlsx``/``.pdf`` link on the page, deduplicated by basename.

    A basename listed twice at different URLs keeps the first and is logged.
    """
    seen: dict[str, Listed] = {}
    for match in _ANCHOR_RE.finditer(page_html):
        url = _normalize_url(match.group(1))
        name = unquote(urlsplit(url).path.rsplit("/", 1)[-1])
        if not name.lower().endswith((".xlsx", ".pdf")):
            continue
        if name in seen:
            if seen[name].url != url:
                logger.warning(
                    "%s is listed at two URLs; keeping %s, ignoring %s",
                    name,
                    seen[name].url,
                    url,
                )
            continue
        seen[name] = Listed(name, url)
    return list(seen.values())


def latest_window(page_html: str) -> tuple[str, str] | None:
    """The coverage window the page states for its latest quarterly files."""
    text = " ".join(html_lib.unescape(_TAG_RE.sub(" ", page_html)).split())
    match = _WINDOW_RE.search(text)
    return (match.group(1), match.group(2)) if match else None


def parse_fiscal_year(name: str) -> tuple[int, int | None] | None:
    """``(fiscal_year, quarter)`` from a DOL basename; ``None`` if absent."""
    match = _FY_RE.search(name)
    if not match:
        return None
    year = int(match.group(1))
    if year < 100:
        year += 2000
    quarter = int(match.group(2)) if match.group(2) else None
    return year, quarter


def select_files(listing: list[Listed], topic: Topic) -> list[Selected]:
    """Apply the topic's kinds, the fiscal-year floor and the cumulative rule."""
    chosen: list[Selected] = []
    for kind in topic.kinds:
        per_year: dict[int, list[Selected]] = {}
        for item in listing:
            if not kind.pattern.match(item.name):
                continue
            parsed = parse_fiscal_year(item.name)
            if parsed is None:
                logger.warning("no fiscal year in %s; skipped", item.name)
                continue
            year, quarter = parsed
            if year < FIRST_FISCAL_YEAR:
                continue
            per_year.setdefault(year, []).append(
                Selected(kind, year, quarter, item.name, item.url)
            )
        for year in sorted(per_year):
            files = sorted(per_year[year], key=lambda s: s.effective_quarter)
            if kind.cumulative:
                newest = files[-1]
                for older in files[:-1]:
                    logger.info(
                        "%s superseded by %s (cumulative); not selected",
                        older.name,
                        newest.name,
                    )
                chosen.append(newest)
            else:
                chosen.extend(files)
    return chosen


def warm_session(sess: requests.Session, listing: list[Listed]) -> None:
    """Obtain Akamai's bot-manager cookie before the first ``.xlsx`` download.

    One ``Range`` request for the first byte of a listed record-layout PDF is
    enough (see the module docstring). Logs a warning, never raises: the
    downloads themselves report any 403.
    """
    pdfs = [item for item in listing if item.name.lower().endswith(".pdf")]
    pdf = next((p for p in pdfs if "record_layout" in p.name.lower()), None) or (
        pdfs[0] if pdfs else None
    )
    if pdf is None:
        logger.warning("no PDF listed on the page; cannot warm the session")
        return
    try:
        resp = sess.get(
            pdf.url, headers={"Range": "bytes=0-0"}, timeout=shared.PAGE_TIMEOUT
        )
        resp.close()
        status: object = resp.status_code
    except requests.RequestException as exc:
        status = exc
    if status not in (200, 206) or not sess.cookies:
        logger.warning(
            "session warm-up via %s gave %s with %d cookie(s); .xlsx downloads "
            "may be refused",
            pdf.name,
            status,
            len(sess.cookies),
        )
    else:
        logger.info("session warmed via %s (HTTP %s)", pdf.name, status)


# --- bronze ---------------------------------------------------------------


def _recorded_urls(bronze_dir: Path) -> dict[str, str]:
    """``{basename: url}`` from the previous run's ``_provenance.md`` sources table."""
    provenance = bronze_dir / "_provenance.md"
    if not provenance.exists():
        return {}
    return {
        m.group(1).strip(): m.group(2)
        for m in _PROVENANCE_ROW_RE.finditer(provenance.read_text())
    }


def _has_magic(path: Path) -> bool:
    expected = _MAGIC.get(path.suffix.lower())
    if expected is None:
        return True
    with path.open("rb") as fh:
        return fh.read(len(expected)) == expected


def _coverage_text(selected: list[Selected], window: tuple[str, str] | None) -> str:
    years = sorted({s.fiscal_year for s in selected})
    newest = max(
        (s for s in selected if s.name.lower().endswith(".xlsx")),
        key=lambda s: (s.fiscal_year, s.effective_quarter),
    )
    newest_is_full_year = newest.quarter in (None, 4)
    finished = [y for y in years if y < newest.fiscal_year or newest_is_full_year]
    parts = []
    if finished:
        parts.append(
            f"federal fiscal years FY{finished[0]}–FY{finished[-1]} "
            f"(October 1, {finished[0] - 1} through September 30, {finished[-1]}), "
            "complete"
        )
    if newest.fiscal_year not in finished:
        span = (
            f"{window[0]} through {window[1]}"
            if window
            else (
                f"October 1, {newest.fiscal_year - 1} through the end of "
                f"Q{newest.quarter}"
            )
        )
        parts.append(
            f"FY{newest.fiscal_year} through Q{newest.quarter} ({span}), a partial "
            "year that later releases will supersede"
        )
    return "; plus ".join(parts) + ". Fiscal years are federal (Oct 1 – Sep 30)."


def _describe(sel: Selected) -> str:
    if sel.kind.cumulative:
        when = (
            f"FY{sel.fiscal_year} full year"
            if sel.effective_quarter == 4
            else (
                f"FY{sel.fiscal_year} through Q{sel.quarter} (cumulative, partial year)"
            )
        )
    else:
        when = f"FY{sel.fiscal_year} Q{sel.quarter}"
    return f"{sel.kind.label} — {when}"


def fetch_topic(
    sess: requests.Session,
    topic: Topic,
    listing: list[Listed],
    window: tuple[str, str] | None,
    force: bool,
) -> bool:
    """Download one topic's selection and write its ``_provenance.md``."""
    bronze_dir = BRONZE_ROOT / topic.topic
    bronze_dir.mkdir(parents=True, exist_ok=True)
    selected = select_files(listing, topic)
    if not selected:
        logger.error("%s: nothing matched on the page", topic.topic)
        return False
    logger.info("%s: %d files selected", topic.topic, len(selected))

    recorded = _recorded_urls(bronze_dir)
    failed: list[str] = []
    for sel in selected:
        dest = bronze_dir / sel.name
        previous = recorded.get(sel.name)
        if dest.exists() and previous and previous != sel.url and not force:
            logger.warning(
                "%s: publisher re-issued %s at %s (was %s); re-run with --force "
                "to replace it, then re-run /bronze-data-structure",
                topic.topic,
                sel.name,
                sel.url,
                previous,
            )
        if not shared.download(sess, sel.url, dest, force=force):
            failed.append(sel.name)
            continue
        if not _has_magic(dest):
            logger.error("%s is not a %s; removed", dest.name, dest.suffix)
            dest.unlink()
            failed.append(sel.name)

    selected_names = {s.name for s in selected}
    for path in sorted(bronze_dir.iterdir()):
        if path.suffix.lower() in _MAGIC and path.name not in selected_names:
            logger.warning(
                "%s: %s is no longer selected from the page (superseded or "
                "delisted); left in place — retire it deliberately",
                topic.topic,
                path.name,
            )

    if failed:
        logger.error("%s: %d file(s) failed: %s", topic.topic, len(failed), failed)
        return False

    shared.write_provenance(
        bronze_dir,
        topic=topic.topic,
        script="src/etl/immigration/dol_oflc/download.py",
        sources=[
            (sel.name, f"DOL OFLC {topic.program} — {_describe(sel)}", sel.url)
            for sel in selected
        ],
        landing_page=PERFORMANCE_URL,
        coverage=_coverage_text(selected, window),
        citation=(
            "U.S. Department of Labor, Employment and Training Administration, "
            f"Office of Foreign Labor Certification, {topic.program} program "
            "disclosure data and selected statistics (OFLC Performance Data); "
            "analyzed by Georgia Civic Data."
        ),
        notes=[
            f"What the program is: {topic.description}.",
            "Files are DOL's own basenames, selected from the performance page at "
            "run time by regex on program, file kind, fiscal year and quarter "
            f"(FY{FIRST_FISCAL_YEAR} onward, the FLAG-era record layouts).",
            "Cumulative rule: the page states each data set is cumulative for the "
            "fiscal year, so only the newest quarter listed per fiscal year is "
            "taken (Q4 or the annual file for finished years). Exception: LCA "
            "disclosure files, whose finished-year quarters are mostly disjoint "
            "slices but not consistently (FY2021 Q2/Q3 and FY2023 Q2 restate "
            "earlier quarters; FY2025 repeats re-determined cases), so all four "
            "are taken and a year is their union deduplicated by CASE_NUMBER on "
            "the latest DECISION_DATE; see the downloader docstring.",
            "Determinations are dated by DECISION_DATE; a file for a fiscal year "
            "holds the cases whose final determination was issued in that year "
            "(record-layout PDFs, 'Reporting Period'). A small share of "
            "determinations may change in later releases (appeals, "
            "redeterminations).",
            "Transport: the HTML page is served only over HTTP/2 to a browser "
            "identity (`_download.get_text` falls back to `curl --http2` on the "
            "403). File URLs are fetched with the same browser identity plus the "
            "page's `Referer` and `Sec-Fetch-Site: same-origin`, as a browser "
            "sends when the link is clicked; dol.gov refuses a header-less "
            "direct navigation and every HEAD. Akamai's bot-manager cookie is "
            "obtained from a one-byte Range request to a record-layout PDF "
            "before the first .xlsx download (a cookie-less session is refused "
            "on the .xlsx paths).",
            *(f"Not collected: {item}" for item in topic.not_collected),
        ],
    )
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--topics",
        help=(
            "comma-separated topic ids (default: "
            f"{','.join(DEFAULT_TOPICS)}; h1b_lca_positions must be named)"
        ),
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="re-download files that already exist (invalidates bronze checksums)",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    wanted = (
        shared.parse_topics(args.topics, list(TOPICS))
        if args.topics
        else list(DEFAULT_TOPICS)
    )

    sess = shared.session()
    logger.info("fetching %s", PERFORMANCE_URL)
    page_html = shared.get_text(sess, PERFORMANCE_URL)
    listing = page_listing(page_html)
    window = latest_window(page_html)
    logger.info(
        "page lists %d files; latest quarterly window: %s", len(listing), window
    )
    sess.headers.update(FILE_HEADERS)
    warm_session(sess, listing)

    failed = [
        topic
        for topic in wanted
        if not fetch_topic(sess, TOPICS[topic], listing, window, args.force)
    ]
    if failed:
        raise SystemExit(f"failed topics: {failed}")
    logger.info("done: %d topic(s)", len(wanted))


if __name__ == "__main__":
    main()
