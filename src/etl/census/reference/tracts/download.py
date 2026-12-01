"""Download the 2020-vintage Georgia tract reference data into bronze.

Feeds the global **tracts dimension** (`data/gold/_dimensions/tracts.parquet`,
built by ``src/etl/build_tracts_dimension.py``) — this source never becomes a
fact topic (``census/reference/tracts`` is a ``retired: true`` bronze-only
tombstone in ``topic-status.yaml``, like ``education/nces/ccd_directory``).

Two sources, one boundary vintage (2020 — the era every served ACS 5-year
vintage 2020–2024 uses, census-merge.md [see git history] §7.1/D9):

1. **2020 Decennial Census P.L. 94-171** (``2020/dec/pl``): ``NAME`` +
   ``P1_001N`` (total population) for every Georgia tract — the dimension's
   ``tract_name`` / ``population_2020`` columns and the GEOID components.
2. **2020 Census Gazetteer tracts file for Georgia** (``2020_gaz_tracts_13.txt``):
   land area (``ALAND_SQMI``) per tract GEOID.

Outputs (``data/bronze/census/reference/tracts/``):

- ``dec_pl_2020_tracts.json``   — verbatim API response (row 0 = header)
- ``2020_gaz_tracts_13.txt``    — verbatim Gazetteer file
- ``_provenance.md``            — URLs, retrieval date, checksums

Usage:
    uv run python -m src.etl.census.reference.tracts.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/tracts")

DEC_PL_DATASET = "2020/dec/pl"
DEC_PL_VARS = ("NAME", "P1_001N")
DEC_PL_FILE = "dec_pl_2020_tracts.json"

GAZETTEER_URL = (
    "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/"
    "2020_Gazetteer/2020_gaz_tracts_13.txt"
)
GAZETTEER_FILE = "2020_gaz_tracts_13.txt"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    for_clause, in_clauses = _api.LEVEL_GEOGRAPHY["tracts"]
    _api.download_json_if_missing(
        BRONZE_DIR / DEC_PL_FILE,
        lambda: _api.fetch(DEC_PL_DATASET, DEC_PL_VARS, for_clause, in_clauses),
        force=args.force,
    )

    gaz_path = BRONZE_DIR / GAZETTEER_FILE
    if gaz_path.exists() and not args.force:
        logger.info(f"skip (exists): {gaz_path.name}")
    else:
        gaz_path.write_bytes(_api.http_get_bytes(GAZETTEER_URL))
        logger.info(f"wrote {gaz_path.name}")

    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/tracts",
        script="src/etl/census/reference/tracts/download.py",
        sources=[
            (
                DEC_PL_FILE,
                "2020 Decennial Census P.L. 94-171 redistricting data "
                "(NAME, P1_001N for every GA tract)",
                f"{_api.API_ROOT}/{DEC_PL_DATASET}",
            ),
            (
                GAZETTEER_FILE,
                "2020 Census Gazetteer tracts file, Georgia (land/water area)",
                GAZETTEER_URL,
            ),
        ],
        notes=[
            "2020-vintage tract boundaries — the era used by every served "
            "ACS 5-year vintage (2020-2024, census-merge.md [see git history] D9).",
            "Expected coverage: 2,796 Georgia census tracts.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
