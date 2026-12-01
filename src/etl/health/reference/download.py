"""Download the health reference files (counties dimension, ZIP placement).

Bronze only: three directories feed planned attributes of the global
counties dimension (``docs/health-data-sources.md``, data-model decisions 2
and 3), and one is a lookup the ZIP-coded health transforms read; none is a
fact topic. Each is tracked ``approved: false, retired: true`` in
``topic-status.yaml``, like ``census/reference/tracts``.

Topics (``data/bronze/health/reference/{topic}/``):

- ``county_health_districts``: DPH's ``GA_Counties`` ArcGIS layer, the
  county -> public health district map (159 rows: ``FIPS``, ``HDIST``,
  ``DISTNAME``), queried with ``returnGeometry=false``, plus the layer's
  metadata (field list, edit dates). Dated file names: the layer is edited
  in place.
- ``nchs_urban_rural``: the NCHS Urban-Rural Classification Scheme 2023 CSV
  (national, kept whole).
- ``forhp_rural``: HRSA FORHP's rural-areas workbook. hrsa.gov returns 403 to
  scripted requests, so it is a **manual download**: save the file from a
  browser into the directory under its served name; this script only checks
  it is there and records it.
- ``hrsa_zip_zcta_crosswalk``: HRSA GeoCare Navigator's ZIP Code to ZCTA
  Crosswalk, every edition offered (2021-2025), as served. It maps every
  ZIP, PO box and single-organization ZIPs included, to a ZCTA; the
  ZIP-to-county helper (``src/etl/health/_zip_county.py``) reads it to place
  non-ZCTA ZIPs for ``health/hrsa/health_center_patients`` and
  ``health/samhsa/treatment_facilities`` (Shane, 2026-10-30), never for CMS
  clinician addresses. HRSA states no reuse terms, and the workbooks credit
  their ZIP points to Esri (provenance notes).

Usage:
    uv run python -m src.etl.health.reference.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import json
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/reference/download.py"
SUB_DIR = dl.BRONZE_ROOT / "reference"
TOPICS = (
    "county_health_districts",
    "nchs_urban_rural",
    "forhp_rural",
    "hrsa_zip_zcta_crosswalk",
)

GA_COUNTIES_LAYER = (
    "https://services6.arcgis.com/t7DA9BjRElflTVpw/arcgis/rest/services/"
    "GA_Counties/FeatureServer/0"
)
GA_COUNTIES_QUERY = (
    f"{GA_COUNTIES_LAYER}/query?where=1=1&outFields=*&returnGeometry=false&f=json"
)
NCHS_CSV = (
    "https://ftp.cdc.gov/pub/Health_Statistics/NCHS/Datasets/OAE/urbanrural/"
    "NCHSUR2023_3156.csv"
)
NCHS_PAGE = "https://www.cdc.gov/nchs/data-analysis-tools/urban-rural.html"
FORHP_FILE = "rural-health-areas-data-set.xlsx"
FORHP_URL = (
    "https://www.hrsa.gov/sites/default/files/hrsa/rural-health/about/" + FORHP_FILE
)
FORHP_PAGE = "https://www.hrsa.gov/rural-health/about-us/what-is-rural/data-files"

# HRSA GeoCare Navigator (formerly UDS Mapper) ZIP Code to ZCTA crosswalks:
# every edition the Resources page offers (checked 2026-10-30).
HRSA_XWALK_ROOT = "https://data.hrsa.gov/DataDownload/GeoCareNavigator"
HRSA_XWALK_PAGE = "https://data.hrsa.gov/GeoCareNavigator/Resources"
HRSA_XWALK_YEARS = (2021, 2022, 2023, 2024, 2025)
# Server Last-Modified of each edition (HEAD, 2026-10-30).
HRSA_XWALK_LAST_MODIFIED = {
    2021: "2025-07-18",
    2022: "2025-07-18",
    2023: "2025-07-18",
    2024: "2026-02-13",
    2025: "2026-10-23",
}
ESRI_ZIP_POINTS_ITEM = (
    "https://www.arcgis.com/home/item.html?id=dc123f738bf846779c49db6472f82a4b"
)


def hrsa_xwalk_file(year: int) -> str:
    """The served file name of one crosswalk edition."""
    return f"ZIPCodetoZCTACrosswalk{year}UDS.xlsx"


def county_health_districts(force: bool) -> None:
    out = SUB_DIR / "county_health_districts"
    sess = dl.session()
    existing = sorted(out.glob("ga_counties_????-??-??.json"))
    if existing and not force:
        logger.info("exists, skipping: %s", existing[-1])
    else:
        stamp = dl.today()
        resp = dl.get(sess, GA_COUNTIES_QUERY)
        body = resp.json()
        features = body.get("features", [])
        if len(features) != 159 or body.get("exceededTransferLimit"):
            raise RuntimeError(
                f"GA_Counties: expected 159 features, got {len(features)}"
            )
        dl.write_bytes_atomic(out / f"ga_counties_{stamp}.json", resp.content)
        meta = dl.get(sess, f"{GA_COUNTIES_LAYER}?f=json")
        json.loads(meta.content)  # fail loudly on an HTML error page
        dl.write_bytes_atomic(out / f"ga_counties_layer_{stamp}.json", meta.content)
    dl.write_provenance(
        out,
        topic="health/reference/county_health_districts",
        script=SCRIPT,
        sources=[
            dl.Source(
                "ga_counties_????-??-??.json",
                "Georgia DPH `GA_Counties` feature layer: attribute query, all "
                "159 counties, all fields, no geometry",
                GA_COUNTIES_QUERY,
            ),
            dl.Source(
                "ga_counties_layer_????-??-??.json",
                "The layer's metadata (fields, aliases, edit dates)",
                f"{GA_COUNTIES_LAYER}?f=json",
            ),
        ],
        landing_page=f"{GA_COUNTIES_LAYER} (ArcGIS Online, owner: Georgia DPH)",
        coverage="Current county -> public health district assignment (18 districts)",
        citation="Georgia Department of Public Health, GA_Counties feature layer.",
        notes=[
            "The date in each file name is the retrieval date: the layer is "
            "edited in place, so each pull is a dated snapshot.",
            "`editingInfo` in the layer metadata gives the last data and "
            "schema edit times (epoch milliseconds).",
        ],
    )


def nchs_urban_rural(force: bool) -> None:
    out = SUB_DIR / "nchs_urban_rural"
    dl.download(dl.session(), NCHS_CSV, out / "NCHSUR2023_3156.csv", force=force)
    dl.write_provenance(
        out,
        topic="health/reference/nchs_urban_rural",
        script=SCRIPT,
        sources=[
            dl.Source(
                "NCHSUR2023_3156.csv",
                "NCHS Urban-Rural Classification Scheme for Counties, 2023 "
                "(national file, kept whole)",
                NCHS_CSV,
            )
        ],
        landing_page=NCHS_PAGE,
        coverage="2023 scheme (six levels); every U.S. county",
        citation=(
            "National Center for Health Statistics, 2023 NCHS Urban-Rural "
            "Classification Scheme for Counties."
        ),
        notes=[
            "Georgia rows: `STFIPS == 13`; county code `CTYFIPS`; class `CODE2023`."
        ],
    )


def forhp_rural(force: bool) -> None:  # noqa: ARG001 - manual source
    out = SUB_DIR / "forhp_rural"
    out.mkdir(parents=True, exist_ok=True)
    path = out / FORHP_FILE
    if not path.exists():
        logger.warning(
            "MANUAL DOWNLOAD NEEDED: hrsa.gov refuses scripted requests (403). "
            "Open %s in a browser, download the 'County and Census Tract Excel "
            "file' (%s) and save it as %s, then re-run this script.",
            FORHP_PAGE,
            FORHP_URL,
            path,
        )
        return
    dl.write_provenance(
        out,
        topic="health/reference/forhp_rural",
        script=SCRIPT,
        sources=[
            dl.Source(
                FORHP_FILE,
                "HRSA Federal Office of Rural Health Policy, rural areas data "
                "set: sheets `Data Dictionary`, `County_Eligibility` (2023 "
                "counties) and `Census_Tract_Eligibility` (2020 census tracts, "
                "flag `FORHP_Rural`)",
                FORHP_URL,
                method="manual download (hrsa.gov returns 403 to scripted requests)",
            )
        ],
        landing_page=FORHP_PAGE,
        coverage=(
            "FORHP rural definition, last updated September 11, 2025 (labels "
            "corrected January 2026, no values changed); every U.S. county and "
            "2020 census tract, plus territories"
        ),
        citation=(
            "Health Resources and Services Administration, FORHP rural areas data set."
        ),
    )


def hrsa_zip_zcta_crosswalk(force: bool) -> None:
    out = SUB_DIR / "hrsa_zip_zcta_crosswalk"
    sess = dl.session()
    for year in HRSA_XWALK_YEARS:
        name = hrsa_xwalk_file(year)
        dl.download(sess, f"{HRSA_XWALK_ROOT}/{name}", out / name, force=force)
    modified = "; ".join(
        f"{y} edition {d}" for y, d in HRSA_XWALK_LAST_MODIFIED.items()
    )
    dl.write_provenance(
        out,
        topic="health/reference/hrsa_zip_zcta_crosswalk",
        script=SCRIPT,
        sources=[
            dl.Source(
                "ZIPCodetoZCTACrosswalk????UDS.xlsx",
                "HRSA GeoCare Navigator (formerly UDS Mapper) ZIP Code to ZCTA "
                "Crosswalk, one workbook per edition (2021-2025): a ZIP sheet "
                "(`Zip to ZCTA` 2021, `ZiptoZCTA` 2022-2024, `ZIPtoZCTA` "
                "2025: every U.S. ZIP code, PO box and single-organization "
                "ZIPs included, with the ZCTA it is assigned to and how) and "
                "sheet `Sources and Data Notes`",
                f"{HRSA_XWALK_ROOT}/ZIPCodetoZCTACrosswalk{{YYYY}}UDS.xlsx "
                f"({{YYYY}} = {', '.join(map(str, HRSA_XWALK_YEARS))})",
            )
        ],
        landing_page=HRSA_XWALK_PAGE,
        coverage=(
            "Editions 2021-2025 (every edition the Resources page offers); "
            "every U.S. ZIP code of each edition, national, kept whole"
        ),
        citation=(
            "Health Resources and Services Administration, GeoCare Navigator, "
            "ZIP Code to ZCTA Crosswalk (editions 2021-2025). ZIP Code points: "
            "Esri, U.S. ZIP Code Points, via HRSA."
        ),
        notes=[
            f"Server `Last-Modified`: {modified}.",
            "**Reuse terms: HRSA states none.** The Resources page attaches no "
            'terms to the crosswalk rows (its shared "Data Usage Terms & '
            'Conditions" dialog is an empty template, filled only for other '
            "files), and the workbooks carry no license statement "
            "(checked 2026-10-29).",
            "**The ZIP points are Esri's.** Each workbook's `Sources and Data "
            'Notes` sheet credits its ZIP Code points to the "U.S. ZIP Code '
            f'Points Feature Layer by esri_dm" ({ESRI_ZIP_POINTS_ITEM}), which '
            "Esri licenses under the Esri Master License Agreement, and its "
            "ZCTAs to Census TIGER/Line. The sheet also names each edition's "
            "ZIP and ZCTA vintages.",
            "Used by decision of Shane (2026-10-30), knowing those terms are "
            "unclear, to place non-ZCTA ZIPs (PO box, single-organization and "
            "retired ZIPs) for `health/hrsa/health_center_patients` and "
            "`health/samhsa/treatment_facilities` only. Never for CMS "
            "clinician addresses (`health/cms/medicare_clinicians`): a PO box "
            "on a billing address says where mail goes, not where care is "
            "given.",
            "The 2021 edition is built on 2019 TIGER ZCTAs (2010-based), so "
            "it disagrees with the 2020 ZCTAs the transforms use; it is kept "
            "as served and checked, but never used (bronze report).",
        ],
    )


RUNNERS = {
    "county_health_districts": county_health_districts,
    "nchs_urban_rural": nchs_urban_rural,
    "forhp_rural": forhp_rural,
    "hrsa_zip_zcta_crosswalk": hrsa_zip_zcta_crosswalk,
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
