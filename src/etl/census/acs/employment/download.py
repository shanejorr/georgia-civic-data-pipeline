"""Download ACS 5-year B23025 (Employment Status) into bronze.

Feeds ``census/acs/employment`` — the unemployment rate (unemployed share of
the civilian labor force) at state / county / school-district / tract grain,
vintages 2020-2024 (census-merge.md [see git history] §5.2, decision D9). Universe:
population 16 years and over. ACS unemployment is NOT the official BLS LAUS
county series — related, not equivalent (documented in limitations).

Pinned variables (each with its 90%% MOE sibling), verified against
https://api.census.gov/data/2024/acs/acs5/variables.json (2026-08):

- B23025_003: In labor force > Civilian labor force  (rate denominator)
- B23025_005: ... Civilian labor force > Unemployed  (rate numerator)

Usage:
    uv run python -m src.etl.census.acs.employment.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/employment")

# Component -> variable id; the transform derives unemployment_rate = 005/003.
COMPONENT_VARIABLES: dict[str, str] = {
    "civilian_labor_force": "B23025_003",
    "unemployed": "B23025_005",
}

VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in COMPONENT_VARIABLES.values() for suffix in ("E", "M")
)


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
        title="census/acs/employment",
        script="src/etl/census/acs/employment/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B23025 (Employment Status for the "
                "Population 16 Years and Over): civilian labor force + "
                "unemployed cells with MOEs, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "Universe: population 16 years and over; the rate denominator is "
            "the CIVILIAN labor force (armed forces excluded).",
            "ACS unemployment is a 5-year survey average - related to but "
            "NOT the official BLS LAUS county unemployment series.",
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
