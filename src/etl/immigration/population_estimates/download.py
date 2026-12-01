"""Download modeled estimates of Georgia's undocumented population.

Topics:

- ``undocumented_population_estimates`` — **four estimators in one folder**,
  each a residual/assignment model over Census survey data, each with its own
  term and reference date (the platform term is *undocumented*):

  ====  ==========================  ======================  =======================
  Est.  Publisher's term            Reference               Geography
  ====  ==========================  ======================  =======================
  Pew   "unauthorized immigrant"    1990–2023 (see below)   states (+ 90% MOE)
  MPI   "unauthorized immigrant"    mid-2023                states + top counties
  CMS   "undocumented"              data year 2024          states (+ liminal, natz)
  DHS   "unauthorized immigrant"    Jan 1, 2015–2022        top-10 states
  ====  ==========================  ======================  =======================

  Pew's reference dates: July 1 for 2005–2023 (ACS), March 1 for 1995–2003
  (CPS), April 1 for 1990 (census). The CMS undocumented file
  (``cms_undoc_2024.*``) also feeds the sibling topic
  ``undocumented_population_characteristics``, which reads it from this
  directory (shared bronze; no separate download).

  Sources, and how each is reached:

  - **Pew Research Center** — the state-trends detailed table of the
    2025-08-21 report. The workbook URL is release-dated by Pew and stable; a
    new Pew release is a new post with a new file, so it is a constant here.
  - **Migration Policy Institute (MPI)** — the 2023 U.S./state/county topline
    workbook. MPI's data-tool pages do not link the file; the URL was found
    once and is pinned. Its name carries the reference year, not a release
    date, and the server's ``Last-Modified`` (2026-06-12) post-dates the
    ``/2025/10/`` upload path, so it may be revised in place: the bronze name
    gets the retrieval date appended and a re-run keeps a new copy only when
    the bytes changed.
  - **Center for Migration Studies of New York (CMS)** — ``data.cmsny.org``
    is a JavaScript app that loads one static CSV per population type
    (undocumented, liminally legal, eligible to naturalize) and, per CSV, a
    JSON *label lookup* that maps the CSV's coded column names to their
    meaning. The CSV names are read from the app's bundle at run time so a
    new data year is picked up automatically; the lookups are the only
    codebook and are archived beside the CSVs. The JSON path answers only to
    a same-site ``Referer`` (a hotlink check on the static host, not an
    access control — the app itself sends the same header), which this
    downloader sends for those three requests. The methodology page
    (``about.html``) is saved dated by retrieval.
  - **DHS Office of Homeland Security Statistics (OHSS)** — the two most
    recent editions of *Estimates of the Unauthorized Immigrant Population
    Residing in the United States* (January 2015–January 2018, published
    January 2021; January 2018–January 2022, published April 2024). Both are
    fixed publications with stable URLs. The 2018–2022 edition's appendix
    restates a revised 2000–2022 state series, which is why the thirteen
    older per-year reports on the same landing page are not collected.

Bronze output::

    data/bronze/immigration/population_estimates/undocumented_population_estimates/

Usage::

    uv run python -m src.etl.immigration.population_estimates.download
    uv run python -m src.etl.immigration.population_estimates.download \\
        --topics undocumented_population_estimates
    uv run python -m src.etl.immigration.population_estimates.download --force
"""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import re
from collections.abc import Callable
from pathlib import Path

import requests

from src.etl.immigration import _download

logger = logging.getLogger(__name__)

BRONZE_ROOT = _download.BRONZE_ROOT / "population_estimates"

PEW_LANDING = (
    "https://www.pewresearch.org/race-and-ethnicity/2025/08/21/"
    "u-s-unauthorized-immigrant-population-reached-a-record-14-million-in-2023/"
)
PEW_URL = (
    "https://www.pewresearch.org/wp-content/uploads/sites/20/2025/08/"
    "RE_2025.08.21_Unauthorized-immigrants_detailed-tables_state-trends.xlsx"
)

MPI_LANDING = "https://www.migrationpolicy.org/data-tool/unauthorized-immigrants"
MPI_URL = (
    "https://mpi-production.sbx.so/sites/default/files/content-media/2025/10/"
    "MPI-2023_Unauthorized_Profiles-State-County-Topline_Estimates-FINAL.xlsx"
)
MPI_STEM = "MPI-2023_Unauthorized_Profiles-State-County-Topline_Estimates-FINAL"

CMS_APP = "https://data.cmsny.org/"
CMS_ABOUT = "https://data.cmsny.org/about.html"
CMS_FALLBACK_NAMES = ("undoc_2024", "liminal_2024", "natz_2024")
_CMS_BUNDLE_RE = re.compile(r'src="\./(assets/main-[^"]+\.js)"')
_CMS_CSV_RE = re.compile(r"data/((?:undoc|liminal|natz)_\d{4})\.csv")

DHS_LANDING = "https://ohss.dhs.gov/topics/immigration/illegal/population-estimates"
DHS_REPORTS: tuple[tuple[str, str, str], ...] = (
    (
        "2024_0418_ohss_estimates-of-the-unauthorized-immigrant-population-residing-"
        "in-the-united-states-january-2018-january-2022.pdf",
        "DHS OHSS — Estimates of the Unauthorized Immigrant Population Residing in "
        "the United States: January 2018–January 2022 (Baker & Warren, April 2024; "
        "Table 3 top-10 states 2018–2020 and 2022; Appendix Table A2 revised "
        "state series 2000 and 2005–2022 in thousands)",
        "https://ohss.dhs.gov/sites/default/files/2024-06/2024_0418_ohss_estimates-of-"
        "the-unauthorized-immigrant-population-residing-in-the-united-states-"
        "january-2018%25E2%2580%2593january-2022.pdf",
    ),
    (
        "unauthorized_immigrant_population_estimates_2015_-_2018.pdf",
        "DHS OHSS — Estimates of the Unauthorized Immigrant Population Residing in "
        "the United States: January 2015–January 2018 (Baker, January 2021; Table 3 "
        "top states 2015–2018; Appendix Table A2-1 revised state series 2000 and "
        "2005–2018 in thousands)",
        "https://ohss.dhs.gov/sites/default/files/2023-12/"
        "unauthorized_immigrant_population_estimates_2015_-_2018.pdf",
    ),
)


def _download_dated(
    sess: requests.Session,
    url: str,
    bronze_dir: Path,
    stem: str,
    suffix: str,
    force: bool,
) -> str | None:
    """Fetch ``url`` as ``{stem}_{today}{suffix}`` unless an identical capture exists.

    For a file the publisher may revise in place, the retrieval date is the
    release stamp. A re-run on a later day compares the new bytes with the
    newest existing ``{stem}_*{suffix}`` and drops the download when nothing
    changed, so the directory gains a file exactly when the publisher did.
    Returns the bronze filename now representing the source, or None on failure.
    """
    dest = bronze_dir / f"{stem}_{dt.date.today().isoformat()}{suffix}"
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("exists, skipping: %s", dest.name)
        return dest.name
    tmp = dest.with_name(dest.name + ".new")
    if not _download.download(sess, url, tmp, force=True):
        return None
    new_sha = _download.sha256(tmp)
    siblings = sorted(
        (p for p in bronze_dir.glob(f"{stem}_*{suffix}") if p != dest), reverse=True
    )
    if siblings and not force and _download.sha256(siblings[0]) == new_sha:
        logger.info(
            "%s unchanged since %s; not adding a capture", stem, siblings[0].name
        )
        tmp.unlink()
        return siblings[0].name
    tmp.rename(dest)
    logger.info("archived %s", dest.name)
    return dest.name


def _cms_csv_names(sess: requests.Session) -> list[str]:
    """The ``{population}_{year}`` CSV names the CMS app currently loads."""
    try:
        index = _download.get_text(sess, CMS_APP)
        bundle_path = _CMS_BUNDLE_RE.search(index)
        if bundle_path is None:
            raise RuntimeError("no main-*.js bundle reference on the index page")
        bundle = _download.get_text(sess, CMS_APP + bundle_path.group(1))
        names = sorted(set(_CMS_CSV_RE.findall(bundle)))
        if not names:
            raise RuntimeError(
                "no data/{population}_{year}.csv references in the bundle"
            )
        logger.info("CMS app bundle %s loads: %s", bundle_path.group(1), names)
        return names
    except (requests.RequestException, RuntimeError) as exc:
        logger.warning(
            "could not read the CMS app bundle (%s); falling back to %s",
            exc,
            CMS_FALLBACK_NAMES,
        )
        return list(CMS_FALLBACK_NAMES)


def fetch_undocumented_population_estimates(
    sess: requests.Session, force: bool
) -> bool:
    """``undocumented_population_estimates``: Pew, MPI, CMS and DHS OHSS files."""
    bronze_dir = BRONZE_ROOT / "undocumented_population_estimates"
    bronze_dir.mkdir(parents=True, exist_ok=True)
    sources: list[tuple[str, str, str]] = []
    notes: list[str] = []
    ok = True

    # --- Pew: release-dated filename, kept verbatim ---
    pew_name = PEW_URL.rsplit("/", 1)[-1]
    if _download.download(sess, PEW_URL, bronze_dir / pew_name, force=force):
        sources.append(
            (
                pew_name,
                "Pew Research Center — Unauthorized immigrant population for states "
                "(and margins of error), 1990–2023; detailed table of the 2025-08-21 "
                "report (one sheet, `States 1990-2023`)",
                PEW_URL,
            )
        )
    else:
        ok = False

    # --- MPI: retrieval-dated, sha-deduplicated ---
    mpi_name = _download_dated(sess, MPI_URL, bronze_dir, MPI_STEM, ".xlsx", force)
    if mpi_name:
        sources.append(
            (
                mpi_name,
                "Migration Policy Institute — National, State and County Estimates of "
                "the Unauthorized Immigrant Population, Mid-2023 (sheets `U.S. and "
                "States`, `U.S. and Counties`)",
                MPI_URL,
            )
        )
        notes.append(
            f"`{mpi_name}` = MPI's `{MPI_STEM}.xlsx` with the retrieval date appended: "
            "the name carries the reference year only, and the server reported "
            "`Last-Modified` 2026-06-12 against a `/2025/10/` upload path, so it may "
            "be "
            "revised in place. A re-run adds a new dated copy only when the bytes "
            "change."
        )
    else:
        ok = False

    # --- CMS: CSVs + JSON label lookups read from the app bundle, plus about page ---
    cms = _download.session()
    cms.headers["Referer"] = CMS_APP
    labels = {
        "undoc": "undocumented population",
        "liminal": "liminally legal population (DACA, TPS, parole, SIJS, U/T visa, "
        "pending asylum — a subset flagged within the undocumented estimate)",
        "natz": "population eligible to naturalize",
    }
    for name in _cms_csv_names(sess):
        pop, year = name.rsplit("_", 1)
        csv_name, json_name = f"cms_{name}.csv", f"cms_{name}.json"
        if _download.download(
            cms, f"{CMS_APP}data/{name}.csv", bronze_dir / csv_name, force=force
        ):
            sources.append(
                (
                    csv_name,
                    f"Center for Migration Studies — {labels.get(pop, pop)} by state, "
                    f"data year {year} (coded wide columns; one row per state plus a "
                    "`Nationwide` row)",
                    f"{CMS_APP}data/{name}.csv",
                )
            )
        else:
            ok = False
        if _download.download(
            cms, f"{CMS_APP}data/{name}.json", bronze_dir / json_name, force=force
        ):
            sources.append(
                (
                    json_name,
                    f"Center for Migration Studies — label lookup for `{csv_name}` "
                    "(column code → category label; the CSV's only codebook)",
                    f"{CMS_APP}data/{name}.json",
                )
            )
        else:
            ok = False
    about_name = _download_dated(
        cms, CMS_ABOUT, bronze_dir, "cms_about", ".html", force
    )
    if about_name:
        sources.append(
            (
                about_name,
                "Center for Migration Studies — 'About the data' methodology page of "
                "the "
                "State and National Data Tool, saved as served (retrieval-dated)",
                CMS_ABOUT,
            )
        )
    else:
        ok = False
    notes.append(
        "CMS files were requested with a same-site `Referer: https://data.cmsny.org/` "
        "header — the static host answers the `data/*.json` lookups only to requests "
        "the app itself would make; the CSVs need no header. CMS names its files by "
        "data year (`undoc_2024`); the bronze copies carry a `cms_` prefix and are "
        "otherwise the publisher's names."
    )

    # --- DHS OHSS: two fixed publications ---
    try:
        landing = _download.get_text(sess, DHS_LANDING)
    except requests.RequestException as exc:
        logger.warning("could not read %s (%s)", DHS_LANDING, exc)
        landing = ""
    for name, description, url in DHS_REPORTS:
        if landing and url.rsplit("/", 1)[-1] not in landing:
            logger.warning("%s is no longer linked from %s", name, DHS_LANDING)
        if _download.download(sess, url, bronze_dir / name, force=force):
            sources.append((name, description, url))
        else:
            ok = False
    notes.append(
        "`2024_0418_ohss_…january-2018-january-2022.pdf` keeps OHSS's filename with "
        "the "
        "en dash between the two Januaries replaced by a hyphen; the served URL "
        "encodes "
        "that dash twice (`%25E2%2580%2593`), and that double-encoded form is the one "
        "that resolves."
    )
    notes.append(
        "Not collected from the OHSS landing page: the thirteen older single-year "
        "reports (1990–2000 through January 2014). The 2018–2022 edition's Appendix "
        "Table A2 restates a revised state series back to 2000, which supersedes them."
    )
    notes.append(
        "Terms and reference dates: Pew and MPI say *unauthorized immigrant* (Pew: "
        "estimates as of July 1 from the ACS for 2005–2023, March 1 from the CPS for "
        "1995–2003, April 1 for 1990, no 2020; MPI: mid-2023); CMS says "
        "*undocumented* (data year 2024 per the tool; it also publishes *liminal* and "
        "*eligible to naturalize* populations); DHS OHSS says *unauthorized immigrant* "
        "as of January 1 of each year, 2015–2022 (no 2021 estimate). The platform term "
        "is *undocumented*."
    )

    _download.write_provenance(
        bronze_dir,
        topic="undocumented_population_estimates",
        script="src/etl/immigration/population_estimates/download.py",
        sources=sources,
        landing_page=(
            f"Pew {PEW_LANDING}; MPI {MPI_LANDING} (the workbook is not linked from "
            "MPI's "
            f"tool pages — its URL is pinned in the downloader); CMS {CMS_APP}; DHS "
            f"{DHS_LANDING}"
        ),
        coverage=(
            "Pew: 1990–2023 (24 estimate years, states); MPI: mid-2023 (states and the "
            "top counties, 10 in Georgia); CMS: data year 2024 (states); DHS OHSS: "
            "January 2015–January 2022 (top-10 states, Georgia included) plus a "
            "revised "
            "2000–2022 state appendix series"
        ),
        citation=(
            "Estimates of the unauthorized/undocumented immigrant population by Pew "
            "Research Center (2025), the Migration Policy Institute (2025), the Center "
            "for Migration Studies of New York (2024 data year), and the DHS Office of "
            "Homeland Security Statistics (2021, 2024); compiled by Georgia Civic Data."
        ),
        release_stamp=(
            "Pew, CMS and DHS files keep the publisher's own dated or vintaged names; "
            "the MPI workbook and the CMS about page, whose URLs are undated and may "
            "be "
            "revised in place, carry the retrieval date and are re-captured only when "
            "their bytes change."
        ),
        notes=notes,
    )
    return ok


TOPICS: dict[str, Callable[[requests.Session, bool], bool]] = {
    "undocumented_population_estimates": fetch_undocumented_population_estimates,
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
