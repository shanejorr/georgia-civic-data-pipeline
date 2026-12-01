"""Download the 2020-vintage Georgia block group reference data into bronze.

Feeds the global **block groups dimension**
(`data/gold/_dimensions/block_groups.parquet`, built by
``src/etl/build_block_groups_dimension.py``) — this source never becomes a
fact topic (``census/reference/block_groups`` is a ``retired: true``
bronze-only tombstone in ``topic-status.yaml``, like ``census/reference/tracts``).

One source: the **2020 Decennial Census P.L. 94-171** (``2020/dec/pl``):
``NAME``, ``P1_001N`` (total population), ``H1_001N`` (housing units) and
``H1_002N`` (occupied housing units = households) for every Georgia block
group (7,446). Land area comes from the 2020 TIGER/Line blocks the block
groups are made of (``census/reference/blocks``), summed by the builder.

Outputs (``data/bronze/census/reference/block_groups/``):

- ``dec_pl_2020_block_groups.json`` — verbatim API response (row 0 = header)
- ``_provenance.md``                — URL, retrieval date, checksums

Usage:
    uv run python -m src.etl.census.reference.block_groups.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/block_groups")

DEC_PL_DATASET = "2020/dec/pl"
DEC_PL_VARS = ("NAME", "P1_001N", "H1_001N", "H1_002N")
DEC_PL_FILE = "dec_pl_2020_block_groups.json"
GEOGRAPHY = ("block group:*", ("state:13", "county:*", "tract:*"))


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    _api.download_json_if_missing(
        BRONZE_DIR / DEC_PL_FILE,
        lambda: _api.fetch(DEC_PL_DATASET, DEC_PL_VARS, *GEOGRAPHY),
        force=args.force,
    )
    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/block_groups",
        script="src/etl/census/reference/block_groups/download.py",
        sources=[
            (
                DEC_PL_FILE,
                "2020 Decennial Census P.L. 94-171: NAME, P1_001N (total "
                "population), H1_001N (housing units), H1_002N (occupied "
                "housing units) for every Georgia block group",
                f"{_api.API_ROOT}/{DEC_PL_DATASET}",
            ),
        ],
        notes=[
            "Block group GEOID = state(2) + county(3) + tract(6) + block "
            "group(1): 12 digits.",
            "Land area is summed from the 2020 TIGER/Line blocks "
            "(census/reference/blocks) by the dimension builder.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
