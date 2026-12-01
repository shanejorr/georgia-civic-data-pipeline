"""Download 2020 Census blocks for Georgia (polygons + population) into bronze.

Feeds the school attendance-zone build: the population weights of the zone x
tract crosswalk (``education/school_zones/school_attendance_zone_tracts``),
block snapping for digitized zones, and the population-agreement and
zone-population-vs-enrollment tests. ``census/reference/blocks`` is a
``retired: true`` bronze-only tombstone in ``topic-status.yaml``.

Three sources, all 2020 vintage:

1. **TIGER/Line 2020 tabulation blocks** (``tl_2020_13_tabblock20.zip``):
   block polygons with interior points, land area, and ``POP20``.
2. **2020 P.L. 94-171 block counts** from the Census data API
   (``2020/dec/pl``), one request per county (159): ``P1_001N`` (total
   population, cross-checked against ``POP20``) and ``P3_001N`` (population
   18 and over; under-18 = P1 - P3).
3. **2020 Block Assignment File** (``BlockAssign_ST13_GA.zip``): the school
   district each block was tabulated in (``SDUNI``). Blocks are assigned to
   districts through it rather than by overlaying the latest TIGER district
   outline, whose edges do not follow 2020 block edges exactly.

Outputs (``data/bronze/census/reference/blocks/``):

- ``tl_2020_13_tabblock20.zip``
- ``BlockAssign_ST13_GA.zip``
- ``dec_pl_2020_blocks_{county}.json`` x 159 (verbatim API responses)
- ``_provenance.md``

Usage:
    uv run python -m src.etl.census.reference.blocks.download [--force]
"""

from __future__ import annotations

import argparse
import json
import logging
import time
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/blocks")
TRACTS_BRONZE = Path("data/bronze/census/reference/tracts/dec_pl_2020_tracts.json")

BLOCK_FILE = "tl_2020_13_tabblock20.zip"
BLOCK_URL = f"https://www2.census.gov/geo/tiger/TIGER2020/TABBLOCK20/{BLOCK_FILE}"
BAF_FILE = "BlockAssign_ST13_GA.zip"
BAF_URL = f"https://www2.census.gov/geo/docs/maps-data/data/baf2020/{BAF_FILE}"

DEC_PL_DATASET = "2020/dec/pl"
DEC_PL_VARS = ("P1_001N", "P3_001N")
# At most one request per second per host.
PACE_S = 1.0


def county_codes() -> list[str]:
    """The 159 Georgia county codes, read from the tracts reference bronze."""
    rows = json.loads(TRACTS_BRONZE.read_text())
    idx = rows[0].index("county")
    codes = sorted({row[idx] for row in rows[1:]})
    if len(codes) != 159:
        raise RuntimeError(f"expected 159 Georgia counties, found {len(codes)}")
    return codes


def pl_file(county: str) -> str:
    return f"dec_pl_2020_blocks_{county}.json"


def _download_binary(name: str, url: str, force: bool) -> None:
    path = BRONZE_DIR / name
    if path.exists() and not force:
        logger.info(f"skip (exists): {path.name}")
        return
    path.write_bytes(_api.http_get_bytes(url))
    logger.info(f"wrote {path.name}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    _download_binary(BLOCK_FILE, BLOCK_URL, args.force)
    _download_binary(BAF_FILE, BAF_URL, args.force)

    for county in county_codes():
        fetched = _api.download_json_if_missing(
            BRONZE_DIR / pl_file(county),
            lambda c=county: _api.fetch(
                DEC_PL_DATASET,
                DEC_PL_VARS,
                "block:*",
                ("state:13", f"county:{c}", "tract:*"),
            ),
            force=args.force,
        )
        if fetched:
            time.sleep(PACE_S)

    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/blocks",
        script="src/etl/census/reference/blocks/download.py",
        sources=[
            (BLOCK_FILE, "TIGER/Line 2020 tabulation blocks, Georgia", BLOCK_URL),
            (BAF_FILE, "2020 Census Block Assignment Files, Georgia", BAF_URL),
            (
                "dec_pl_2020_blocks_{county}.json",
                "2020 Decennial Census P.L. 94-171: P1_001N (total population) "
                "and P3_001N (18 and over) for every block, one file per county",
                f"{_api.API_ROOT}/{DEC_PL_DATASET}",
            ),
        ],
        notes=[
            "Block GEOID = state(2) + county(3) + tract(6) + block(4).",
            "P1_001N must equal TIGER POP20 for every block; the geometry-layer "
            "build asserts it.",
            "Coordinates are NAD83 (EPSG:4269) longitude/latitude.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
