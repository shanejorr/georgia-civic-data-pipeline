"""Download the 2020 Census TIGER/Line tract polygons for Georgia into bronze.

Feeds the ``census_tract_boundaries`` geometry layer used by the school
attendance-zone lookup (a point's ``tract_geoid``) and the zone x tract
crosswalk. The polygons are the same 2020 vintage as the tracts dimension
(2,796 tracts), which is built from ``census/reference/tracts``.
``census/reference/tract_boundaries`` is a ``retired: true`` bronze-only
tombstone in ``topic-status.yaml``.

Outputs (``data/bronze/census/reference/tract_boundaries/``):

- ``tl_2020_13_tract.zip`` — 2020 tracts, Georgia
- ``_provenance.md``

Usage:
    uv run python -m src.etl.census.reference.tract_boundaries.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/tract_boundaries")
TRACT_FILE = "tl_2020_13_tract.zip"
TRACT_URL = f"https://www2.census.gov/geo/tiger/TIGER2020/TRACT/{TRACT_FILE}"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    path = BRONZE_DIR / TRACT_FILE
    if path.exists() and not args.force:
        logger.info(f"skip (exists): {path.name}")
    else:
        path.write_bytes(_api.http_get_bytes(TRACT_URL))
        logger.info(f"wrote {path.name}")

    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/tract_boundaries",
        script="src/etl/census/reference/tract_boundaries/download.py",
        sources=[(TRACT_FILE, "TIGER/Line 2020 census tracts, Georgia", TRACT_URL)],
        notes=[
            "Expected coverage: 2,796 Georgia census tracts (matches the tracts "
            "dimension).",
            "Coordinates are NAD83 (EPSG:4269) longitude/latitude.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
