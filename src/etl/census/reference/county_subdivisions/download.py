"""Download Georgia's 2020 county subdivisions into bronze.

Feeds the HRSA shortage-area topics (``health/hrsa/hpsa_designations`` and
``mua_designations``): some designations name county subdivisions, and their
share of a county's residents is weighted by 2020 Census population. Georgia's
county subdivisions are census county divisions (CCDs). The 2020 Block
Assignment Files cover only minor civil divisions, so no Census file lists the
CCD of each Georgia block; ``src/etl/health/hrsa/_shortage.py`` places each
2020 block in a CCD by its TIGER interior point (``census/reference/blocks``),
which is exact because 2020 blocks nest within county subdivisions.
``census/reference/county_subdivisions`` is a ``retired: true`` bronze-only
tombstone in ``topic-status.yaml``.

Two sources, both 2020 vintage:

1. **TIGER/Line 2020 county subdivisions, Georgia**
   (``tl_2020_13_cousub.zip``): the 586 CCD polygons with land and water
   area. Each CCD's land and water area equal the sums of its blocks', which
   the assignment checks.
2. **2020 P.L. 94-171 county subdivision counts** from the Census data API
   (``2020/dec/pl``), one request: ``NAME`` and ``P1_001N`` (total
   population) for every Georgia county subdivision. The assignment checks
   that its blocks add up to each published count.

HRSA's subdivision codes are the 10-digit GEOID (state + county + CCD code).
Georgia's 586 CCD codes are the same in 2010 and 2020 (the bronze report has
the vintage check), so the 2010 layer is not kept.

Outputs (``data/bronze/census/reference/county_subdivisions/``): the zip as
served, ``dec_pl_2020_county_subdivisions.json`` (the verbatim API response)
and ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.reference.county_subdivisions.download [--force]
"""

from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/county_subdivisions")

COUSUB_FILE = "tl_2020_13_cousub.zip"
COUSUB_URL = f"https://www2.census.gov/geo/tiger/TIGER2020/COUSUB/{COUSUB_FILE}"

DEC_PL_DATASET = "2020/dec/pl"
DEC_PL_VARS = ("NAME", "P1_001N")
POPULATION_FILE = "dec_pl_2020_county_subdivisions.json"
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
    if _download_binary(COUSUB_FILE, COUSUB_URL, args.force):
        time.sleep(PACE_S)
    _api.download_json_if_missing(
        BRONZE_DIR / POPULATION_FILE,
        lambda: _api.fetch(
            DEC_PL_DATASET,
            DEC_PL_VARS,
            "county subdivision:*",
            ("state:13", "county:*"),
        ),
        force=args.force,
    )

    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/county_subdivisions",
        script="src/etl/census/reference/county_subdivisions/download.py",
        sources=[
            (
                COUSUB_FILE,
                "TIGER/Line 2020 county subdivisions, Georgia",
                COUSUB_URL,
            ),
            (
                POPULATION_FILE,
                "2020 Decennial Census P.L. 94-171: NAME and P1_001N (total "
                "population) for every Georgia county subdivision, one request",
                f"{_api.API_ROOT}/{DEC_PL_DATASET}",
            ),
        ],
        notes=[
            "County subdivision GEOID = state(2) + county(3) + county "
            "subdivision(5), the 10-digit form HRSA's designation files use.",
            "Georgia's county subdivisions are census county divisions (CCDs, "
            "class Z5). 2020 blocks nest within them: the HRSA shortage-area "
            "helper places each block by its TIGER interior point "
            "(census/reference/blocks) and checks land, water and population "
            "against these files.",
            "Coordinates are NAD83 (EPSG:4269) longitude/latitude.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
