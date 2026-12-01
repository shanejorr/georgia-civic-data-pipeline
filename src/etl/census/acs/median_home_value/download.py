"""Download ACS 5-year B25077 (Median Home Value) into bronze.

Feeds ``census/acs/median_home_value`` — the median value of owner-occupied
housing units at state / county / school-district / tract grain, vintages
2020-2024 (census-merge.md [see git history] §5.2, decision D9). Universe:
OWNER-OCCUPIED housing units (renters' housing is invisible here — documented
in the topic's limitations).

Pinned variables: B25077_001E (median value, dollars) + B25077_001M (90%%
MOE). Verified against
https://api.census.gov/data/2024/acs/acs5/variables.json (2026-08).
Tract-level medians in thin markets are frequently unpublishable — the API
returns the -666666666 annotation sentinel; top-coded medians appear as the
jam value 2000001 ("$2,000,000 or more").

Usage:
    uv run python -m src.etl.census.acs.median_home_value.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/median_home_value")

VARIABLES: tuple[str, ...] = ("B25077_001E", "B25077_001M")


def download(levels: list[str], *, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    get_vars = ("NAME", *VARIABLES)
    for vintage in VINTAGES:
        dataset = f"{vintage}/acs/acs5"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            _api.download_json_if_missing(
                BRONZE_DIR / bronze_file_name(vintage, level),
                lambda d=dataset, f=for_clause, i=in_clauses: _api.fetch(
                    d, get_vars, f, i
                ),
                force=force,
            )

    _api.write_provenance(
        BRONZE_DIR,
        title="census/acs/median_home_value",
        script="src/etl/census/acs/median_home_value/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B25077 (Median Value, "
                "owner-occupied housing units): estimate + MOE, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "Universe: owner-occupied housing units only.",
            "Top-coded medians appear as the jam value 2000001 "
            "($2,000,000 or more) - preserved and documented, not masked.",
            "Unpublishable thin-market medians arrive as the -666666666 "
            "annotation sentinel - NULLed at transform time.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--levels",
        default="states,counties,districts,tracts",
        help="comma-separated gold level names to pull",
    )
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()
    levels = [lv.strip() for lv in args.levels.split(",") if lv.strip()]
    unknown = [lv for lv in levels if lv not in _api.LEVEL_GEOGRAPHY]
    if unknown:
        raise SystemExit(
            f"unknown level(s) {unknown}; valid: {list(_api.LEVEL_GEOGRAPHY)}"
        )
    download(levels, force=args.force)


if __name__ == "__main__":
    main()
