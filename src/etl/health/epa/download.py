"""Download EPA AirData annual AQI files for the health domain.

Topics (``data/bronze/health/epa/{topic}/``; ``docs/health-data-sources.md``
G1):

- ``air_quality_days``: ``annual_aqi_by_county_{YYYY}.zip``, EPA AirData's
  pre-generated annual Air Quality Index summary by county, one zip per year
  2000-2025, as served (national: every county with an AQI monitor). Each zip
  holds one CSV of the same name: days with AQI, days by AQI category,
  maximum / 90th percentile / median AQI, and days each pollutant was the
  main one. Kept zipped and national, as served; Georgia is ``State`` =
  "Georgia" (names, not FIPS codes).

  EPA also lists a file for the current year (2026 on 2026-10-24), built from
  a partial year of data and regenerated as data arrive; it is left out until
  the year is complete. EPA regenerates the whole series in place (every file
  was "As of 2026-06-25" when pulled), so a refresh re-pulls with ``--force``.

A later year is added by extending :data:`YEARS` once the year is complete.

Usage:
    uv run python -m src.etl.health.epa.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/epa/download.py"
SUB_DIR = dl.BRONZE_ROOT / "epa"
TOPICS = ("air_quality_days",)

AIRDATA_ROOT = "https://aqs.epa.gov/aqsweb/airdata"
LANDING_PAGE = f"{AIRDATA_ROOT}/download_files.html"
YEARS = range(2000, 2026)


def _name(year: int | str) -> str:
    return f"annual_aqi_by_county_{year}.zip"


def air_quality_days(force: bool) -> None:
    out = SUB_DIR / "air_quality_days"
    sess = dl.session()
    for year in YEARS:
        dl.download(
            sess, f"{AIRDATA_ROOT}/{_name(year)}", out / _name(year), force=force
        )
    dl.write_provenance(
        out,
        topic="health/epa/air_quality_days",
        script=SCRIPT,
        sources=[
            dl.Source(
                "annual_aqi_by_county_????.zip",
                "U.S. EPA AirData pre-generated file: annual AQI by county (one "
                "CSV per zip, all monitored U.S. counties), kept zipped as served",
                f"{AIRDATA_ROOT}/{_name('{YYYY}')}",
            )
        ],
        landing_page=LANDING_PAGE,
        coverage=(
            f"Calendar years {YEARS[0]}-{YEARS[-1]}; counties with AQI monitors "
            "only (national file)"
        ),
        citation=(
            "U.S. Environmental Protection Agency, Air Quality System, AirData "
            "pre-generated files: Annual Summary Data, AQI by County."
        ),
        notes=[
            "`{YYYY}` in the URL is the calendar year in the file name.",
            "The download page listed every file 'As of 2026-06-25' when pulled; "
            "the partial-year 2026 file is not pulled.",
        ],
    )


RUNNERS = {"air_quality_days": air_quality_days}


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
