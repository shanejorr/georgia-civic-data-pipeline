"""Download the 2020 block household counts behind the block-group crosswalk.

Feeds ``education/school_zones/school_attendance_zone_block_groups``: the
crosswalk weighs each zone's part of a 2020 block group by population (the
P.L. 94-171 block counts the tract crosswalk uses, read through the block
layer) and by households, the 2020 P.L. 94-171 ``H1_002N`` (occupied housing
units) of every block, fetched here. One request per county (159):
``dec_pl_2020_block_households_{county}.json``. Block GEOID = state +
county + tract + block; the block group is its first 12 digits.

The zones, the 2020 block layer and its population come from gold
(``school_attendance_zones`` and ``data/gold/education/_geometries/``) and
their own bronze, not from here.

Usage:
    uv run python -m \\
        src.etl.education.school_zones.school_attendance_zone_block_groups.download \\
        [--force]
"""

from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

from src.etl.census import _api
from src.etl.census.reference.blocks import download as blocks_dl
from src.etl.education.school_zones._vintages import CENSUS_YEAR, HOUSEHOLDS_COLUMN

logger = logging.getLogger(__name__)

BRONZE_DIR = Path(
    "data/bronze/education/school_zones/school_attendance_zone_block_groups"
)
DATASET = f"{CENSUS_YEAR}/dec/pl"
VARIABLES = ("H1_002N",)


def households_file(county: str) -> str:
    return f"dec_pl_{CENSUS_YEAR}_block_households_{county}.json"


def download(*, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    for county in blocks_dl.county_codes():
        fetched = _api.download_json_if_missing(
            BRONZE_DIR / households_file(county),
            lambda c=county: _api.fetch(
                DATASET, VARIABLES, "block:*", ("state:13", f"county:{c}", "tract:*")
            ),
            force=force,
        )
        if fetched:
            time.sleep(blocks_dl.PACE_S)
    _api.write_provenance(
        BRONZE_DIR,
        title="education/school_zones/school_attendance_zone_block_groups",
        script=(
            "src/etl/education/school_zones/school_attendance_zone_block_groups/"
            "download.py"
        ),
        sources=[
            (
                households_file("{county}"),
                f"{CENSUS_YEAR} Decennial Census P.L. 94-171: H1_002N (occupied "
                "housing units = households) for every block, one file per county "
                "(159)",
                f"{_api.API_ROOT}/{DATASET}",
            ),
        ],
        notes=[
            "Summed by block group these equal the block groups dimension's "
            f"{HOUSEHOLDS_COLUMN} (H1_002N at block-group level).",
            f"Counts carry the {CENSUS_YEAR} Census disclosure-avoidance noise "
            "below the state; housing-unit totals (not occupancy) are held exact.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    download(force=parser.parse_args().force)


if __name__ == "__main__":
    main()
