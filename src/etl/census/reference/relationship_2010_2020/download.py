"""Download the Census Bureau's 2010-to-2020 relationship files for Georgia into bronze.

Feeds the HRSA shortage-area topics (``health/hrsa/hpsa_designations`` and
``mua_designations``): some designations still name 2010 census tracts, and
their share of a county's residents is weighted by 2020 Census population
through these files (``src/etl/health/CLAUDE.md``, "Shortage areas").
``census/reference/relationship_2010_2020`` is a ``retired: true`` bronze-only
tombstone in ``topic-status.yaml``.

Two files, both published by the Census Bureau for the 2020 Census:

1. **2020 Census Tract to 2010 Census Tract Relationship File, Georgia**
   (``tab20_tract20_tract10_st13.txt``): one row per 2020 tract x 2010 tract
   overlap, with land and water areas of each tract and of the overlap.
2. **2010 Tabulation Block to 2020 Tabulation Block Relationship File,
   Georgia** (``TAB2010_TAB2020_ST13.zip``): the same at block level, so 2020
   block populations (``census/reference/blocks``) can be assigned to 2010
   tracts.

Outputs (``data/bronze/census/reference/relationship_2010_2020/``): the two
files as served and ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.reference.relationship_2010_2020.download [--force]
"""

from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/relationship_2010_2020")

REL_ROOT = "https://www2.census.gov/geo/docs/maps-data/data/rel2020"
TRACT_FILE = "tab20_tract20_tract10_st13.txt"
TRACT_URL = f"{REL_ROOT}/tract/{TRACT_FILE}"
BLOCK_FILE = "TAB2010_TAB2020_ST13.zip"
BLOCK_URL = f"{REL_ROOT}/t10t20/{BLOCK_FILE}"
# At most one request per second per host.
PACE_S = 1.0


def _download_binary(name: str, url: str, force: bool) -> bool:
    path = BRONZE_DIR / name
    if path.exists() and not force:
        logger.info(f"skip (exists): {path.name}")
        return False
    path.write_bytes(_api.http_get_bytes(url))
    logger.info(f"wrote {path.name}")
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    if _download_binary(TRACT_FILE, TRACT_URL, args.force):
        time.sleep(PACE_S)
    _download_binary(BLOCK_FILE, BLOCK_URL, args.force)

    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/relationship_2010_2020",
        script="src/etl/census/reference/relationship_2010_2020/download.py",
        sources=[
            (
                TRACT_FILE,
                "2020 Census Tract to 2010 Census Tract Relationship File, Georgia",
                TRACT_URL,
            ),
            (
                BLOCK_FILE,
                "2010 Tabulation Block to 2020 Tabulation Block Relationship "
                "File, Georgia",
                BLOCK_URL,
            ),
        ],
        notes=[
            "Pipe-delimited text; one row per overlap of a 2010 and a 2020 "
            "geography, with the land and water area of the overlap.",
            "2010 tract GEOID = state(2) + county(3) + tract(6), the form "
            "HRSA's designation files use for pre-2020 tracts.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
