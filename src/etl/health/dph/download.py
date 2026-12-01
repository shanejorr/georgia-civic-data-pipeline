"""Download Georgia DPH immunization and HIV surveillance reports (health domain).

Immunization (``docs/health-data-sources.md`` B5). The DPH Immunization
Program publishes its annual coverage studies (from the GRITS registry) as
self-contained HTML reports on S3, linked from
https://dph.georgia.gov/immunizations/immunization-data, one per report year
and age group. Each report embeds its tables as JSON inside the HTML. The
reports are saved as served, under their S3 object names.

Topics (``data/bronze/health/dph/{topic}/``):

- ``child_immunization_coverage``: ``Child Immunization Report {YYYY}.html``,
  report years 2018-2025 (children 19-35 months).
- ``adolescent_immunization_coverage``:
  ``Adolescent Immunization Report {YYYY}.html``, report years 2018-2025
  (adolescents 13-17).

A later report year is added by extending :data:`YEARS` (the DPH page links
one report per year; check it for a new year before extending).

HIV (``docs/health-data-sources.md`` B4):

- ``hiv_surveillance`` (shared: feeds ``hiv_new_diagnoses`` and
  ``people_living_with_hiv``): the HIV Epidemiology Unit's annual "HIV
  Surveillance Summary Report, Georgia" PDFs for data years 2019-2024, linked
  from the HIV case surveillance page, saved under the name the server gives
  each (``Content-Disposition``; DPH's names are irregular, so each is listed
  in :data:`HIV_REPORTS`). The county table (new diagnoses and persons living
  with HIV, counts and rates) is at the end of each report. A new year is a
  new entry: DPH re-issues corrected reports under new URLs and names (the
  2019-2021 reports are "fixed error" re-issues of 2023-12-07).

Usage:
    uv run python -m src.etl.health.dph.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/dph/download.py"
SUB_DIR = dl.BRONZE_ROOT / "dph"
TOPICS = (
    "child_immunization_coverage",
    "adolescent_immunization_coverage",
    "hiv_surveillance",
)

S3_ROOT = "https://immunizationstudyreports.s3.us-east-1.amazonaws.com"
LANDING_PAGE = "https://dph.georgia.gov/immunizations/immunization-data"
YEARS = range(2018, 2026)
# topic -> (S3 folder, report name prefix, population)
REPORTS = {
    "child_immunization_coverage": (
        "Child Report",
        "Child Immunization Report",
        "children 19-35 months",
    ),
    "adolescent_immunization_coverage": (
        "Adolescent Report",
        "Adolescent Immunization Report",
        "adolescents 13-17",
    ),
}


def _url(folder: str, name: str) -> str:
    """The S3 URL as DPH links it (spaces as ``+``)."""
    return f"{S3_ROOT}/{folder.replace(' ', '+')}/{name.replace(' ', '+')}"


def _reports(topic: str, force: bool) -> None:
    folder, prefix, population = REPORTS[topic]
    out = SUB_DIR / topic
    sess = dl.session()
    for year in YEARS:
        name = f"{prefix} {year}.html"
        dl.download(sess, _url(folder, name), out / name, force=force)
    dl.write_provenance(
        out,
        topic=f"health/dph/{topic}",
        script=SCRIPT,
        sources=[
            dl.Source(
                f"{prefix} ????.html",
                f"Georgia DPH Immunization Program, annual coverage report for "
                f"{population} (GRITS registry), one HTML file per report year, "
                "tables embedded as JSON",
                _url(folder, f"{prefix} {{YYYY}}.html"),
            )
        ],
        landing_page=LANDING_PAGE,
        coverage=f"Report years {YEARS[0]}-{YEARS[-1]}; {population}; Georgia",
        citation=(
            "Georgia Department of Public Health, Immunization Program, "
            f"{prefix} (annual)."
        ),
        notes=[
            "One report per year, saved under its S3 object name; `{YYYY}` in the "
            "URL is the report year in the file name.",
            "The 16 report links (8 child, 8 adolescent, 2018-2025) were checked "
            "against the DPH page on 2026-10-24.",
        ],
    )


HIV_PAGE = (
    "https://dph.georgia.gov/epidemiology/hiv-epidemiology-unit/"
    "hiv-case-surveillance-and-care-continuum"
)
HIV_DOC_ROOT = "https://dph.georgia.gov/document/document"
# data year -> (served file name, URL as linked on HIV_PAGE)
HIV_REPORTS = {
    2024: (
        "HIV_EPI_2024_GA_HIV_Surveillance_Summary_202604.pdf",
        f"{HIV_DOC_ROOT}/hivepi2024gahivsurveillancesummary202604pdf/download",
    ),
    2023: (
        "HIV Surveillance Summary Report, Georgia, 2023_updated on 3.13.26_ally.pdf",
        f"{HIV_DOC_ROOT}/hivepisurveillancesummaryga202320250323pdf/download",
    ),
    2022: (
        "HIV_EPI_2022_HIV_Surveillance_Summary_20240318.pdf",
        f"{HIV_DOC_ROOT}/hivepi2022hivsurveillancesummary20240318pdf/download",
    ),
    2021: (
        "HIV_EPI_2021_GA_HIV_Surveillance_Summary_20231207_fixed error.pdf",
        f"{HIV_DOC_ROOT}/hivepi2021gahivsurveillancesummary20231207fixed-errorpdf/download",
    ),
    2020: (
        "HIV_EPI_2020_GA_HIV_Surveillance_Summary_120723_Fixed error.pdf",
        f"{HIV_DOC_ROOT}/hivepi2020gahivsurveillancesummary120723fixed-errorpdf/download",
    ),
    2019: (
        "HIV_EPI_2019_GA_HIV_Surveillance_Summary_12072023_fixed error.pdf",
        f"{HIV_DOC_ROOT}/hivepi2019gahivsurveillancesummary12072023fixed-errorpdf/download",
    ),
}


def hiv_surveillance(force: bool) -> None:
    out = SUB_DIR / "hiv_surveillance"
    sess = dl.session()
    for name, url in HIV_REPORTS.values():
        dl.download(sess, url, out / name, force=force)
    years = sorted(HIV_REPORTS)
    dl.write_provenance(
        out,
        topic="health/dph/hiv_surveillance",
        script=SCRIPT,
        sources=[
            dl.Source(
                name,
                f"Georgia DPH HIV Epidemiology Unit, HIV Surveillance Summary "
                f"Report, Georgia, {year} (PDF as served)",
                url,
            )
            for year, (name, url) in sorted(HIV_REPORTS.items())
        ],
        landing_page=HIV_PAGE,
        coverage=(
            f"Data years {years[0]}-{years[-1]}; new HIV diagnoses and persons "
            "living with HIV in Georgia, state, public health district and county"
        ),
        citation=(
            "Georgia Department of Public Health, HIV Epidemiology Unit, HIV "
            "Surveillance Summary Report, Georgia (annual)."
        ),
        notes=[
            "File names are DPH's (Content-Disposition), irregular across years.",
            "Shared directory: feeds health/dph/hiv_new_diagnoses and "
            "health/dph/people_living_with_hiv.",
            "Server Last-Modified: 2024 report 2026-04-28; 2023 report re-issued "
            "2026-03-13; 2022 2024-03-18; 2019-2021 'fixed error' re-issues "
            "2023-12-08.",
        ],
    )


def child_immunization_coverage(force: bool) -> None:
    _reports("child_immunization_coverage", force)


def adolescent_immunization_coverage(force: bool) -> None:
    _reports("adolescent_immunization_coverage", force)


RUNNERS = {
    "child_immunization_coverage": child_immunization_coverage,
    "adolescent_immunization_coverage": adolescent_immunization_coverage,
    "hiv_surveillance": hiv_surveillance,
}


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
