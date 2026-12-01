"""Download Georgia Board of Health Care Workforce sources for the health domain.

Topics (``data/bronze/health/workforce/{topic}/``; ``docs/health-data-sources.md``
C2):

- ``physicians_by_specialty``: ``physician_data.zip``, the data download
  behind the board's Physician Workforce Tableau dashboard (State of Georgia
  Physician Workforce, on prod.insights.georgia.gov, listed on
  https://gdac.georgia.gov/health-0). The dashboard's own Tableau download is
  turned off; the zip is the target of a URL action in the dashboard, served
  from ``data.insights.georgia.gov``. Saved as served (not extracted): it holds
  physician counts by survey period (2019-20, 2021-22, 2023-24) x county x
  specialty x demographics x Medicaid/Medicare acceptance.

  Plus the board's earlier "Physicians by Specialty by County" reports, PDFs
  listed on
  https://healthcareworkforce.georgia.gov/main-publications-reports/data-publications/physicians-specialty-county
  and saved under the name the server gives each (``Content-Disposition``):
  2006, 2008, 2013, 2015 and 2017 (number of physicians, rate per 100,000
  and rank by county for five to eight core specialties). The page's 2010
  entry is a different product, the 2010 "Primary Care/Core Specialties"
  profile (state, MSA/non-MSA and Primary Care Service Area figures, maps;
  no county table); it is kept as served.

  Not pulled: the page's "2000" link returns 404 (checked 2026-10-24; re-add
  it to :data:`PHYSICIAN_FILES` if the board fixes it); "1998"
  (``PRIMARY 98.pdf``) is 1998 data only, before the 2000 start; the "2020"
  and "2024" rate-and-rank PDFs cover survey cycles the zip already holds.

Usage:
    uv run python -m src.etl.health.workforce.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/workforce/download.py"
SUB_DIR = dl.BRONZE_ROOT / "workforce"
TOPICS = ("physicians_by_specialty",)

DASHBOARD = (
    "https://prod.insights.georgia.gov/views/StateofGeorgiaPhysicianWorkforce/"
    "PhysicianWorkforceOverview"
)
LANDING_PAGE = (
    f"https://gdac.georgia.gov/health-0 (Physician Workforce dashboard, {DASHBOARD}; "
    "the zip is the dashboard's data-download link)"
)
PDF_PAGE = (
    "https://healthcareworkforce.georgia.gov/main-publications-reports/"
    "data-publications/physicians-specialty-county"
)
DOC_ROOT = "https://healthcareworkforce.georgia.gov/document"
PDF_DESC = (
    "Georgia Board of Health Care Workforce (formerly Board for Physician "
    "Workforce), Physicians by Specialty by County report, {year}, PDF as served"
)
# served file name -> (URL, description)
PHYSICIAN_FILES = {
    "physician_data.zip": (
        "https://data.insights.georgia.gov/dch/healthcare_workforce/physician/physician_data.zip",
        "Georgia Board of Health Care Workforce, Physician Workforce dashboard data "
        "download (zip of CSVs), kept zipped as served",
    ),
    "2006 Specialty by County Spreadsheet.pdf": (
        f"{DOC_ROOT}/document/2006-specialty-county-spreadsheetpdf/download",
        PDF_DESC.format(year=2006),
    ),
    "Physicians by County_Specialty2008.pdf": (
        f"{DOC_ROOT}/publication/2008/download",
        PDF_DESC.format(year=2008),
    ),
    "Physician Workforce Primary Care Core Specialties 2010.pdf": (
        f"{DOC_ROOT}/publication/physician-workforce-primary-carecore-specialties-2010/download",
        "Georgia Board for Physician Workforce, Georgia's Physician Workforce: "
        "Primary Care/Core Specialties, 2010 (the page's 2010 entry; a profile "
        "with state, MSA and PCSA figures and maps, no county table), PDF as "
        "served",
    ),
    "2013 Rate and Rank Data.pdf": (
        f"{DOC_ROOT}/publication/2013/download",
        PDF_DESC.format(year=2013),
    ),
    "2015 Rate and Rank Data.pdf": (
        f"{DOC_ROOT}/publication/2015/download",
        PDF_DESC.format(year=2015),
    ),
    "2017 Physicians Rate and Rank Report.pdf": (
        f"{DOC_ROOT}/publication/2017/download",
        PDF_DESC.format(year=2017),
    ),
}


def physicians_by_specialty(force: bool) -> None:
    out = SUB_DIR / "physicians_by_specialty"
    sess = dl.session()
    for name, (url, _) in PHYSICIAN_FILES.items():
        dl.download(sess, url, out / name, force=force)
    dl.write_provenance(
        out,
        topic="health/workforce/physicians_by_specialty",
        script=SCRIPT,
        sources=[
            dl.Source(name, desc, url) for name, (url, desc) in PHYSICIAN_FILES.items()
        ],
        landing_page=f"{LANDING_PAGE}; the PDFs on {PDF_PAGE}",
        coverage=(
            "Actively licensed physicians practicing in Georgia, from license-renewal "
            "surveys: county PDF reports for 2006, 2008, 2013, 2015 and 2017 (2010: "
            "state/PCSA profile only); the zip "
            "for survey periods 2019-2020, 2021-2022 and 2023-2024; county x "
            "specialty"
        ),
        citation=(
            "Georgia Board of Health Care Workforce, Physician Workforce data "
            "(State of Georgia Physician Workforce dashboard)."
        ),
        notes=[
            "The zip URL was found in the dashboard's Tableau session (a URL "
            "action); the zip's members were last modified 2025-04-28 (server "
            "Last-Modified: 2025-04-28).",
            "The zip is stored unextracted; the transform reads its CSVs from the "
            "archive.",
            "PDFs keep the file name the server sends (Content-Disposition). The "
            "page's 2000 link returned 404 on 2026-10-24; its 1998 PDF (1998 data) "
            "and its 2020 and 2024 rate-and-rank PDFs (cycles in the zip) are not "
            "pulled.",
        ],
    )


RUNNERS = {"physicians_by_specialty": physicians_by_specialty}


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
