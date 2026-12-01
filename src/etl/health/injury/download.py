"""Download NHTSA FARS national files for the health domain's injury topics.

Topics (``data/bronze/health/injury/{topic}/``; ``docs/health-data-sources.md``
F2):

- ``traffic_fatalities``: ``FARS{YYYY}NationalCSV.zip``, the Fatality Analysis
  Reporting System's national CSV archive for each data year 2000-2024, as
  served from NHTSA's static file server (about 7.5 MB for 2000, 30-35 MB
  from 2015 on). Each zip holds the year's crash (``accident.csv``), vehicle,
  person and auxiliary files for every state; the transform reads the Georgia
  rows (``STATE`` 13) of ``accident.csv`` from the archive. Kept zipped and
  national, as served.

  The latest year is NHTSA's **Annual Report File** (preliminary): the
  2024 file served since the 2026-04-01 release is the ARF, which becomes
  final a year later (2023 is the latest Final File). When NHTSA re-releases
  a year as final, re-pull it with ``--force`` (the zip name does not change).

  Never use the FARS CrashAPI: it blocks scripted requests. These static zips
  are the supported bulk download.

A later year is added by extending :data:`YEARS` once its zip returns 200.

Usage:
    uv run python -m src.etl.health.injury.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/injury/download.py"
SUB_DIR = dl.BRONZE_ROOT / "injury"
TOPICS = ("traffic_fatalities",)

FARS_ROOT = "https://static.nhtsa.gov/nhtsa/downloads/FARS"
LANDING_PAGE = "https://www.nhtsa.gov/file-downloads?p=nhtsa/downloads/FARS/"
YEARS = range(2000, 2025)
ARF_YEARS = (2024,)  # served as the preliminary Annual Report File


def _url(year: int | str) -> str:
    return f"{FARS_ROOT}/{year}/National/FARS{year}NationalCSV.zip"


def traffic_fatalities(force: bool) -> None:
    out = SUB_DIR / "traffic_fatalities"
    sess = dl.session()
    for year in YEARS:
        dl.download(sess, _url(year), out / f"FARS{year}NationalCSV.zip", force=force)
    dl.write_provenance(
        out,
        topic="health/injury/traffic_fatalities",
        script=SCRIPT,
        sources=[
            dl.Source(
                "FARS????NationalCSV.zip",
                "NHTSA Fatality Analysis Reporting System (FARS), national CSV "
                "archive per data year (accident, vehicle, person and auxiliary "
                "files, all states), kept zipped as served",
                _url("{YYYY}"),
            )
        ],
        landing_page=LANDING_PAGE,
        coverage=(
            f"Data years {YEARS[0]}-{YEARS[-1]}; every fatal motor-vehicle crash "
            "on a U.S. public road (all states; Georgia is STATE 13). "
            f"{', '.join(map(str, ARF_YEARS))}: Annual Report File (preliminary); "
            "earlier years: Final File"
        ),
        citation=(
            "National Highway Traffic Safety Administration, Fatality Analysis "
            "Reporting System (FARS), national CSV files."
        ),
        notes=[
            "`{YYYY}` in the URL is the data year in the file name.",
            "Server Last-Modified: 2026-02-04 for 2000-2020 (a re-post), "
            "2026-06-24 for 2021, and 2026-04-01 for 2022-2024 (2024 is the ARF "
            "release); corrected 2026-10-28 from HEAD requests.",
            "The 2025 zip returned 404 on 2026-10-24; the FARS CrashAPI is not "
            "used (it blocks scripted requests).",
        ],
    )


RUNNERS = {"traffic_fatalities": traffic_fatalities}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--topics", help=f"comma list of {TOPICS}")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for topic in dl.parse_topics(args.topics, TOPICS):
        RUNNERS[topic](args.force)


if __name__ == "__main__":
    main()
