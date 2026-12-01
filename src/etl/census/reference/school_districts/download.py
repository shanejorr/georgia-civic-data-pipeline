"""Download Census TIGER/Line school district boundaries for Georgia into bronze.

Feeds the school attendance-zone build (``education/school_zones``): the
district outline every zone is clipped to, the Tier N one-school-per-grade
zones, the coverage math, and the API's "which district is this point in"
answer. It never becomes a fact topic (``census/reference/school_districts``
is a ``retired: true`` bronze-only tombstone in ``topic-status.yaml``, the
same pattern as ``census/reference/tracts``).

Georgia's school districts are all *unified*; the elementary-only (ELSD) and
secondary-only (SCSD) files are downloaded too so the geometry-layer build can
assert they hold no Georgia district that should be used instead.

Outputs (``data/bronze/census/reference/school_districts/``):

- ``tl_{YEAR}_13_unsd.zip`` — unified school districts (the one used)
- ``tl_{YEAR}_13_elsd.zip`` / ``tl_{YEAR}_13_scsd.zip`` — checked, expected empty
- ``_provenance.md`` — URLs, retrieval date, checksums

Usage:
    uv run python -m src.etl.census.reference.school_districts.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/school_districts")

# Latest TIGER/Line vintage published when this was written (TIGER2026 was
# not yet released on 2026-09-27). Bump when a newer vintage appears, then
# rebuild the geometry layers.
TIGER_YEAR = 2025
TIGER_ROOT = f"https://www2.census.gov/geo/tiger/TIGER{TIGER_YEAR}"
LAYERS = {
    "unsd": "unified school districts",
    "elsd": "elementary school districts (expected: no Georgia features)",
    "scsd": "secondary school districts (expected: no Georgia features)",
}


def layer_file(layer: str) -> str:
    return f"tl_{TIGER_YEAR}_13_{layer}.zip"


def layer_url(layer: str) -> str:
    return f"{TIGER_ROOT}/{layer.upper()}/{layer_file(layer)}"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    for layer in LAYERS:
        path = BRONZE_DIR / layer_file(layer)
        if path.exists() and not args.force:
            logger.info(f"skip (exists): {path.name}")
            continue
        path.write_bytes(_api.http_get_bytes(layer_url(layer)))
        logger.info(f"wrote {path.name}")

    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/school_districts",
        script="src/etl/census/reference/school_districts/download.py",
        sources=[
            (layer_file(layer), f"TIGER/Line {TIGER_YEAR} {desc}", layer_url(layer))
            for layer, desc in LAYERS.items()
        ],
        notes=[
            f"TIGER/Line {TIGER_YEAR} is the latest vintage published at retrieval.",
            "GEOID = state FIPS (13) + 5-digit LEA code; the LEA code is the "
            "districts dimension's `district_census_id`.",
            "Coordinates are NAD83 (EPSG:4269) longitude/latitude.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
