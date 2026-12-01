"""Download DHS Office of Homeland Security Statistics (OHSS) bronze data.

OHSS (formerly the Office of Immigration Statistics) publishes the official
administrative counts of people gaining a legal status. Two bronze topics
come from it, both as Excel workbooks whose links are read from the OHSS
pages at run time (the file paths under ``/system/files/`` and
``/sites/default/files/`` carry OHSS's own upload month and release stamp and
change on every re-issue):

- ``new_permanent_residents`` — "New LPRs by State, County, Country of Birth,
  and Major Class of Admission (Top 200 Counties)", one workbook per fiscal
  year, every year the landing page offers (FY2007 onward), plus the
  Yearbook of Immigration Statistics *Lawful Permanent Residents* workbook,
  whose Table 4 gives new LPRs by state of residence for the yearbook's
  ten-year window.
- ``naturalizations`` — the Yearbook *Naturalizations* workbook: Table 23
  (persons naturalized by state of residence, ten fiscal years) and the
  supplemental tables (state × region/country of birth for the yearbook
  year).

**Yearbook edition.** The yearbook index lists one page per edition; the
newest edition is used unless ``--yearbook YYYY`` pins one. A new edition
lands as new files (OHSS names them by fiscal year), which the
bronze-freshness gate then flags as unanalyzed until the structure doc is
re-run — the same workflow as every other bronze topic.

**Filenames are the publisher's own.** OHSS names are stable and
self-describing (``LPR_USA_Counties_2007_Top_200_D.xlsx``,
``2026_0604_ohss_yearbook_naturalizations_fy2024.xlsx``); the ``YYYY_MMDD``
prefix on the newer files is OHSS's release stamp. OHSS keeps previously
posted files "as originally approved and published", so a name is never
overwritten in place and no retrieval-date stamp is added.

**Fiscal years.** Everything here is by **federal fiscal year** (October 1 –
September 30); the county workbooks' "2024" is FY2024.

Bronze outputs::

    data/bronze/immigration/dhs_ohss/new_permanent_residents/
    data/bronze/immigration/dhs_ohss/naturalizations/

Usage::

    uv run python -m src.etl.immigration.dhs_ohss.download
    uv run python -m src.etl.immigration.dhs_ohss.download \
        --topics new_permanent_residents,naturalizations
    uv run python -m src.etl.immigration.dhs_ohss.download --yearbook 2024
    uv run python -m src.etl.immigration.dhs_ohss.download --force
"""

from __future__ import annotations

import argparse
import html as html_lib
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from urllib.parse import unquote, urljoin

import requests

from src.etl.immigration import _download

logger = logging.getLogger(__name__)

BRONZE_ROOT = _download.BRONZE_ROOT / "dhs_ohss"
SCRIPT = "src/etl/immigration/dhs_ohss/download.py"

OHSS_ORIGIN = "https://ohss.dhs.gov"
LPR_COUNTY_PAGE = (
    f"{OHSS_ORIGIN}/topics/immigration/lawful-permanent-residents/"
    "lpr-state-county-country-birth-and-major-class"
)
YEARBOOK_INDEX = f"{OHSS_ORIGIN}/topics/immigration/yearbook"

CITATION = (
    "U.S. Department of Homeland Security, Office of Homeland Security "
    "Statistics (OHSS), {what}; analyzed by Georgia Civic Data."
)

_ANCHOR_RE = re.compile(r'<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>', re.S | re.I)
_TAG_RE = re.compile(r"<[^>]+>")
# The county workbooks: LPR_USA_Counties_2007_Top_200_D.xlsx,
# lpr_usa_counties_2019_top_200_d.xlsx, plcy_lpr_counties_top_200_fy2022_d.xlsx,
# 2025_0828_ohss_lpr_counties_top_200_fy2023.xlsx ...
_COUNTY_FILE_RE = re.compile(r"lpr_(?:usa_)?counties_.*top_200.*\.xlsx$", re.I)
_COUNTY_FY_RE = re.compile(r"(?:fy|counties_)(20\d{2})", re.I)
_YEARBOOK_EDITION_RE = re.compile(r"/topics/immigration/yearbook/(\d{4})$")


@dataclass(frozen=True)
class Link:
    """One download link on an OHSS page: absolute URL, decoded basename, text."""

    url: str
    name: str
    text: str


def _anchors(page: str, base: str) -> list[Link]:
    out: list[Link] = []
    for match in _ANCHOR_RE.finditer(page):
        href = html_lib.unescape(match.group(1)).strip()
        text = " ".join(html_lib.unescape(_TAG_RE.sub(" ", match.group(2))).split())
        url = urljoin(base, href)
        out.append(Link(url=url, name=unquote(url.rsplit("/", 1)[-1]), text=text))
    return out


def _county_fiscal_year(name: str) -> int:
    match = _COUNTY_FY_RE.search(name)
    if not match:
        raise RuntimeError(f"cannot read a fiscal year from {name!r}")
    return int(match.group(1))


def county_workbook_links(page: str) -> list[Link]:
    """Every Top-200-counties workbook linked on the LPR county page, by FY."""
    seen: dict[str, Link] = {}
    for link in _anchors(page, LPR_COUNTY_PAGE):
        if _COUNTY_FILE_RE.search(link.name):
            seen.setdefault(link.url, link)
    links = sorted(seen.values(), key=lambda link: _county_fiscal_year(link.name))
    if not links:
        raise RuntimeError(
            f"no Top-200-counties workbook links found on {LPR_COUNTY_PAGE} — "
            "the page layout may have changed"
        )
    return links


def newest_yearbook_edition(sess: requests.Session) -> int:
    """The newest edition year listed on the yearbook index page."""
    page = _download.get_text(sess, YEARBOOK_INDEX)
    years = {
        int(m.group(1))
        for link in _anchors(page, YEARBOOK_INDEX)
        if (m := _YEARBOOK_EDITION_RE.search(link.url))
    }
    if not years:
        raise RuntimeError(f"no yearbook edition links found on {YEARBOOK_INDEX}")
    return max(years)


def yearbook_workbook_link(page: str, edition: int, family: str) -> Link:
    """The ``.xlsx`` data-tables workbook for one table family on a yearbook page.

    ``family`` is the token OHSS puts in the workbook name
    (``lawful_permanent_residents``, ``naturalizations``).
    """
    page_url = f"{YEARBOOK_INDEX}/{edition}"
    pattern = re.compile(rf"yearbook_{family}_fy\d{{4}}\.xlsx$", re.I)
    matches = [link for link in _anchors(page, page_url) if pattern.search(link.name)]
    if not matches:
        raise RuntimeError(
            f"no yearbook_{family} workbook link on {page_url} — not yet "
            "published for this edition, or the page layout changed"
        )
    return matches[0]


def _fetch_all(
    sess: requests.Session, links: list[Link], bronze_dir, force: bool
) -> bool:
    ok = True
    for link in links:
        ok &= _download.download(sess, link.url, bronze_dir / link.name, force=force)
    return ok


def fetch_new_permanent_residents(
    sess: requests.Session, edition: int, force: bool
) -> bool:
    """``new_permanent_residents``: county Top-200 workbooks + yearbook LPR tables."""
    topic = "new_permanent_residents"
    bronze_dir = BRONZE_ROOT / topic
    bronze_dir.mkdir(parents=True, exist_ok=True)

    county_links = county_workbook_links(_download.get_text(sess, LPR_COUNTY_PAGE))
    years = [_county_fiscal_year(link.name) for link in county_links]
    yearbook_page_url = f"{YEARBOOK_INDEX}/{edition}"
    yearbook = yearbook_workbook_link(
        _download.get_text(sess, yearbook_page_url),
        edition,
        "lawful_permanent_residents",
    )

    if not _fetch_all(sess, [*county_links, yearbook], bronze_dir, force):
        return False

    sources = [
        (
            link.name,
            f"OHSS — {link.text} (new LPRs by state, county, country of birth "
            "and major class of admission, top 200 counties, "
            f"FY{_county_fiscal_year(link.name)})",
            link.url,
        )
        for link in county_links
    ] + [
        (
            yearbook.name,
            f"OHSS — Yearbook of Immigration Statistics {edition}, Lawful "
            f"Permanent Residents data tables (Tables 1–12 and LPR supplemental "
            f"tables; Table 4 = new LPRs by state or territory of residence, "
            f"FY{edition - 9}–FY{edition})",
            yearbook.url,
        )
    ]
    _download.write_provenance(
        bronze_dir,
        topic=topic,
        script=SCRIPT,
        sources=sources,
        landing_page=(
            f"{LPR_COUNTY_PAGE} (county workbooks); {yearbook_page_url} (yearbook)"
        ),
        coverage=(
            f"County workbooks: federal fiscal years {min(years)}–{max(years)}, "
            "one workbook per year, the 200 U.S. counties with the most new LPRs "
            "in that year. Yearbook Table 4: state totals, federal fiscal years "
            f"{edition - 9}–{edition}. All years are federal fiscal years "
            "(October 1 – September 30)."
        ),
        citation=CITATION.format(
            what=(
                "New LPRs by State, County, Country of Birth, and Major Class of "
                f"Admission (Top 200 Counties), FY{min(years)}–FY{max(years)}, and "
                f"Yearbook of Immigration Statistics {edition}, Table 4"
            )
        ),
        notes=[
            "Filenames are OHSS's own; the `YYYY_MMDD` prefix on the FY2020+ "
            "files is OHSS's release stamp (the FY2007–FY2019 names carry "
            "none). OHSS keeps previously posted files as originally published, "
            "so no retrieval-date stamp is added.",
            "The Yearbook workbook is the whole LPR table set; only Table 4 "
            "(and LPR Supplemental Table 1, state × region/country of birth "
            "for the yearbook year) are in scope for this topic.",
            "Disclosure control changes by era: the FY2007–FY2022 county "
            "workbooks withhold cells of 1–3 as `D` and publish exact counts "
            "otherwise; the FY2023+ county workbooks and the yearbook tables "
            "round every cell to the nearest 10 (a published 0 is 0–4). See "
            "the workbook footnotes and the structure doc.",
        ],
    )
    return True


def fetch_naturalizations(sess: requests.Session, edition: int, force: bool) -> bool:
    """``naturalizations``: the yearbook Naturalizations workbook."""
    topic = "naturalizations"
    bronze_dir = BRONZE_ROOT / topic
    bronze_dir.mkdir(parents=True, exist_ok=True)

    yearbook_page_url = f"{YEARBOOK_INDEX}/{edition}"
    yearbook = yearbook_workbook_link(
        _download.get_text(sess, yearbook_page_url), edition, "naturalizations"
    )
    if not _fetch_all(sess, [yearbook], bronze_dir, force):
        return False

    _download.write_provenance(
        bronze_dir,
        topic=topic,
        script=SCRIPT,
        sources=[
            (
                yearbook.name,
                f"OHSS — Yearbook of Immigration Statistics {edition}, "
                "Naturalizations data tables (Tables 21–25 and Naturalizations "
                "supplemental tables; Table 23 = persons naturalized by state or "
                f"territory of residence, FY{edition - 9}–FY{edition}; "
                "Supplemental Table 1 = persons naturalized by state or "
                f"territory of residence and region and country of birth, FY{edition})",
                yearbook.url,
            )
        ],
        landing_page=yearbook_page_url,
        coverage=(
            f"Table 23: federal fiscal years {edition - 9}–{edition} by state. "
            f"Supplemental Table 1: federal fiscal year {edition} only, state × "
            "region/country of birth. All years are federal fiscal years "
            "(October 1 – September 30)."
        ),
        citation=CITATION.format(
            what=(
                f"Yearbook of Immigration Statistics {edition}, Table 23 and "
                "Naturalizations Supplemental Table 1"
            )
        ),
        notes=[
            "Filename is OHSS's own; its `YYYY_MMDD` prefix is OHSS's release "
            "stamp. OHSS keeps previously posted files as originally "
            "published, so no retrieval-date stamp is added.",
            "Every cell is rounded to the nearest 10 (a published 0 is 0–4); "
            "no cells are withheld. Table 23 counts persons aged 18 and over "
            "from N-400 data. See the workbook footnotes and the structure doc.",
        ],
    )
    return True


TOPICS: dict[str, Callable[[requests.Session, int, bool], bool]] = {
    "new_permanent_residents": fetch_new_permanent_residents,
    "naturalizations": fetch_naturalizations,
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--topics", help="comma-separated topic ids to fetch (default: all)"
    )
    parser.add_argument(
        "--yearbook",
        type=int,
        help="yearbook edition year to use (default: newest listed on the index)",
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
    edition = args.yearbook or newest_yearbook_edition(sess)
    logger.info("using Yearbook of Immigration Statistics edition %d", edition)

    failed = [t for t in wanted if not TOPICS[t](sess, edition, args.force)]
    if failed:
        raise SystemExit(f"failed topics: {failed}")
    logger.info("done: %d topic(s)", len(wanted))


if __name__ == "__main__":
    main()
