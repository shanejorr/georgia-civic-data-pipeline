"""Download SAMHSA sources for the health domain.

Topics (``data/bronze/health/samhsa/{topic}/``; ``docs/health-data-sources.md``
C6.4):

- ``treatment_facilities``: SAMHSA's National Directories of treatment
  facilities, the Excel editions, one substance-use (SU) and one mental-health
  (MH) workbook per directory year, kept as served (national, every state; the
  transform filters to Georgia and maps ZIP to county). The 2025 directories
  (published March 2026) list facilities that answered the 2024 National
  Substance Use and Mental Health Services Survey (N-SUMHSS); each earlier
  directory is the survey of the year before. Each workbook has a facility
  sheet (name, address, ZIP, phone, intake phones, and the facility's services
  as a coded string) and a service-code reference sheet. The phone columns
  are the facilities' business numbers, not personal data (data-model
  decision 9 does not list SAMHSA), so the files are kept whole. The PDF
  editions repeat the same listings and code key and are not pulled.
  Directories 2022 to 2025 are the ones SAMHSA lists on its National
  Directories page; the FindTreatment.gov API is not used (its reuse terms are
  unverified).

Usage:
    uv run python -m src.etl.health.samhsa.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import logging
from urllib.parse import unquote

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/samhsa/download.py"
SUB_DIR = dl.BRONZE_ROOT / "samhsa"
TOPICS = ("treatment_facilities",)

REPORTS_ROOT = "https://www.samhsa.gov/data/sites/default/files/reports"
DIRECTORIES_PAGE = (
    "https://www.samhsa.gov/data/data-we-collect/"
    "n-sumhss-national-substance-use-and-mental-health-services-survey/"
    "national-directories"
)
# (directory year, kind, URL path under REPORTS_ROOT), verbatim from the
# National Directories page and its per-year pages (checked 2026-10-24).
DIRECTORY_FILES = (
    (2025, "SU", "rpt57009/2025_SU_Facilities_for_All_City_All.xlsx"),
    (2025, "MH", "rpt57010/2025_MH_Facilities_for_All_City_All.xlsx"),
    (2024, "SU", "rpt53015/National%20Directory%20SU%202024_Final.xlsx"),
    (2024, "MH", "rpt53016/National%20Directory%20MH%202024_Final.xlsx"),
    (2023, "SU", "rpt41907/national-directory-su-facilities-2023.xlsx"),
    (2023, "MH", "rpt41908/national-directory-mh-facilities-2023.xlsx"),
    (
        2022,
        "SU",
        "rpt35993/SA%20facilites/SU%20Directory/National_Directory_SA_Facilities_2022.xlsx",
    ),
    (
        2022,
        "MH",
        "rpt35992/MH%20facilities/MH%20Directory/National_Directory_MH_Facilities_2022.xlsx",
    ),
)
KIND_NAME = {
    "SU": "National Directory of Drug and Alcohol Use Treatment Facilities",
    "MH": "National Directory of Mental Health Treatment Facilities",
}


def _file_name(path: str) -> str:
    """The publisher's file name, URL-decoded (2024 names contain spaces)."""
    return unquote(path.rsplit("/", 1)[1])


def treatment_facilities(force: bool) -> None:
    out = SUB_DIR / "treatment_facilities"
    sess = dl.session()
    for _year, _kind, path in DIRECTORY_FILES:
        dl.download(sess, f"{REPORTS_ROOT}/{path}", out / _file_name(path), force=force)
    dl.write_provenance(
        out,
        topic="health/samhsa/treatment_facilities",
        script=SCRIPT,
        sources=[
            dl.Source(
                _file_name(path),
                f"SAMHSA {year} {KIND_NAME[kind]}, Excel edition (N-SUMHSS "
                f"{year - 1}), all states, as served",
                f"{REPORTS_ROOT}/{path}",
            )
            for year, kind, path in DIRECTORY_FILES
        ],
        landing_page=DIRECTORIES_PAGE,
        coverage=(
            "Directory years 2022 to 2025 (facility responses to the N-SUMHSS of "
            "the year before), substance-use and mental-health directories, every "
            "state and territory"
        ),
        citation=(
            "Substance Abuse and Mental Health Services Administration, National "
            "Directory of Drug and Alcohol Use Treatment Facilities and National "
            "Directory of Mental Health Treatment Facilities (N-SUMHSS). Public "
            "domain."
        ),
        notes=[
            "Files are byte for byte as served. The phone and intake-phone "
            "columns are facilities' business numbers, kept as served "
            "(data-model decision 9 does not list SAMHSA).",
            "Each directory year's landing page: "
            f"{DIRECTORIES_PAGE}/{{year}}. The PDF editions (same listings) are "
            "not pulled; each workbook carries the service-code reference.",
            "SAMHSA lists directories from 2022 on; earlier N-SSATS / N-MHSS "
            "directories are not on the page.",
        ],
    )


RUNNERS = {"treatment_facilities": treatment_facilities}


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
