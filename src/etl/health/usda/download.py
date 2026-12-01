"""Download USDA ERS food access and food environment files for the health domain.

All files are national, kept as served (``docs/health-data-sources.md`` G3).
Data zips keep the name the server gives them (``Content-Disposition``); the
reference-guide pages are HTML snapshots under dated names, since ERS edits
them in place.

Topics (``data/bronze/health/usda/{topic}/``):

- ``food_access_sram`` (shared: feeds ``food_access`` and
  ``low_income_low_access_tracts``): ``2025-sram-fara-data.zip``, the 2025
  SNAP-authorized Retailer Access Map (SRAM) machine-readable download (SNAP
  stores as of June 2025, 2020 census tracts): three CSVs (general tract
  characteristics, straight-line distance, driving distance), a variable
  lookup CSV for each, and a read-me. Plus
  ``sram_reference_guide_{YYYY-MM-DD}.html``, the SRAM Reference Guide page
  (every variable's definition).
- ``food_access_2019``: ``2019_Food_Access_Research_Atlas_Data.zip``, the 2019
  Large Retailer Access Map (LRAM, formerly the Food Access Research Atlas;
  supermarkets as of 2019, 2010 census tracts): one CSV, a variable lookup and
  a read-me. Plus ``lram_reference_guide_{YYYY-MM-DD}.html``.
- ``food_environment_atlas`` (shared: one topic per measure family, picked
  from the atlas): ``2025-food-environment-atlas-data.zip``, the Food
  Environment Atlas CSV download (July 2025 update): ``StateAndCountyData.csv``
  (long format, one row per county x variable), ``VariableList.csv`` and a
  read-me. The atlas's XLSX download carries the same data in wide sheets and
  is not pulled.

The XLSX versions of the SRAM and LRAM data (107 MB and 82 MB) hold the same
data as the zips and are not pulled.

Usage:
    uv run python -m src.etl.health.usda.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/usda/download.py"
SUB_DIR = dl.BRONZE_ROOT / "usda"
TOPICS = ("food_access_sram", "food_access_2019", "food_environment_atlas")

ERS = "https://www.ers.usda.gov"
FARA_PAGE = f"{ERS}/data-products/food-access-research-atlas/download-the-data"
FARA_DOCS = f"{ERS}/data-products/food-access-research-atlas/documentation"
FEA_PAGE = (
    f"{ERS}/data-products/food-environment-atlas/"
    "data-access-and-documentation-downloads"
)

# URLs as linked on the ERS pages (the ``?v=`` is ERS's cache key).
SRAM_ZIP = (
    "2025-sram-fara-data.zip",
    f"{ERS}/media/29395/2025-snap-authorized-retailer-access-map-sram-data.zip?v=70104",
)
SRAM_GUIDE = (
    "sram_reference_guide",
    f"{FARA_DOCS}/snap-authorized-retailer-access-map-reference-guide",
)
LRAM_ZIP = (
    "2019_Food_Access_Research_Atlas_Data.zip",
    f"{ERS}/media/5627/2019-large-retailer-access-map-lram-formerly-known-as-the-"
    "food-access-research-atlas-fara-data.zip?v=91309",
)
LRAM_GUIDE = (
    "lram_reference_guide",
    f"{FARA_DOCS}/large-retailer-access-map-reference-guide",
)
FEA_ZIP = (
    "2025-food-environment-atlas-data.zip",
    f"{ERS}/media/5570/food-environment-atlas-csv-files.zip?v=17848",
)


def _snapshot(sess, stem: str, url: str, out, force: bool) -> None:
    """Save an HTML page once under ``{stem}_{date}.html`` (dated snapshot)."""
    existing = sorted(out.glob(f"{stem}_????-??-??.html"))
    if existing and not force:
        logger.info("exists, skipping: %s", existing[-1])
        return
    dl.download(sess, url, out / f"{stem}_{dl.today()}.html", force=True)


def food_access_sram(force: bool) -> None:
    out = SUB_DIR / "food_access_sram"
    sess = dl.session()
    dl.download(sess, SRAM_ZIP[1], out / SRAM_ZIP[0], force=force)
    _snapshot(sess, *SRAM_GUIDE, out, force)
    dl.write_provenance(
        out,
        topic="health/usda/food_access_sram",
        script=SCRIPT,
        sources=[
            dl.Source(
                SRAM_ZIP[0],
                "USDA ERS Food Access Research Atlas, 2025 SNAP-authorized "
                "Retailer Access Map (SRAM) data, machine-readable ZIP (3 data "
                "CSVs, 3 variable lookups, read-me), kept zipped as served",
                SRAM_ZIP[1],
            ),
            dl.Source(
                f"{SRAM_GUIDE[0]}_????-??-??.html",
                "USDA ERS, SRAM Reference Guide (variable definitions), HTML page "
                "as served, dated snapshot",
                SRAM_GUIDE[1],
            ),
        ],
        landing_page=FARA_PAGE,
        coverage=(
            "2025 SRAM: SNAP-authorized stores as of June 2025; 2020 census tracts, "
            "50 states and DC (national file; Georgia tracts are GEOIDs 13*)"
        ),
        citation=(
            "Rhone, Alana, et al. Food Access Research Atlas: SNAP-authorized "
            "Retailer Access Map (SRAM) data, U.S. Department of Agriculture, "
            "Economic Research Service, 2026."
        ),
        notes=[
            "The download page showed 'Last Updated 7/27/2026'; the zip's "
            "members are dated 2026-07-23.",
            "Shared directory: feeds health/usda/food_access and "
            "health/usda/low_income_low_access_tracts.",
            "The 107 MB XLSX version of the same data is not pulled.",
        ],
    )


def food_access_2019(force: bool) -> None:
    out = SUB_DIR / "food_access_2019"
    sess = dl.session()
    dl.download(sess, LRAM_ZIP[1], out / LRAM_ZIP[0], force=force)
    _snapshot(sess, *LRAM_GUIDE, out, force)
    dl.write_provenance(
        out,
        topic="health/usda/food_access_2019",
        script=SCRIPT,
        sources=[
            dl.Source(
                LRAM_ZIP[0],
                "USDA ERS, 2019 Large Retailer Access Map (LRAM, formerly the Food "
                "Access Research Atlas) data, machine-readable ZIP (data CSV, "
                "variable lookup, read-me), kept zipped as served",
                LRAM_ZIP[1],
            ),
            dl.Source(
                f"{LRAM_GUIDE[0]}_????-??-??.html",
                "USDA ERS, LRAM Reference Guide (variable definitions), HTML page "
                "as served, dated snapshot",
                LRAM_GUIDE[1],
            ),
        ],
        landing_page=FARA_PAGE,
        coverage=(
            "2019 LRAM: supermarkets as of 2019; 2010 census tracts, 50 states and "
            "DC (national file); population from the 2010 Census and ACS 2014-2018"
        ),
        citation=(
            "Rhone, Alana, et al. Food Access Research Atlas (2019 Large Retailer "
            "Access Map), U.S. Department of Agriculture, Economic Research "
            "Service."
        ),
        notes=[
            "The download page showed 'Last Updated 4/27/2021'. ERS expects an "
            "LRAM update in winter 2026-27; it would be a new file, not a "
            "replacement of this one.",
            "The 82 MB XLSX version of the same data is not pulled.",
        ],
    )


def food_environment_atlas(force: bool) -> None:
    out = SUB_DIR / "food_environment_atlas"
    sess = dl.session()
    dl.download(sess, FEA_ZIP[1], out / FEA_ZIP[0], force=force)
    dl.write_provenance(
        out,
        topic="health/usda/food_environment_atlas",
        script=SCRIPT,
        sources=[
            dl.Source(
                FEA_ZIP[0],
                "USDA ERS Food Environment Atlas, CSV download (StateAndCountyData, "
                "VariableList, read-me), kept zipped as served",
                FEA_ZIP[1],
            ),
        ],
        landing_page=FEA_PAGE,
        coverage=(
            "Current (July 2025) Food Environment Atlas: 300+ state and county "
            "indicators in mixed years (national file)"
        ),
        citation=(
            "U.S. Department of Agriculture, Economic Research Service, Food "
            "Environment Atlas (data download, July 2025)."
        ),
        notes=[
            "The page showed 'Last Updated 7/30/2025'. Shared directory: feeds one "
            "topic per measure family (stores, assistance programs, prices, ...).",
            "The XLSX version (same data in wide sheets) is not pulled.",
        ],
    )


RUNNERS = {
    "food_access_sram": food_access_sram,
    "food_access_2019": food_access_2019,
    "food_environment_atlas": food_environment_atlas,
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
