"""Download ACS 5-year B19013 + race iterations (Median Household Income).

Feeds ``census/acs/median_household_income`` — median household income by
race/ethnicity of householder at state / county / school-district / tract
grain, vintages 2020-2024 (census-merge.md [see git history] §5.2, decision D9).

Racial splits follow the §6a iteration-table convention: the Census
publishes no "not Hispanic" income split except for White, so `white` maps
to iteration H (White alone, NOT Hispanic), `hispanic` to I (any race), and
the remaining groups to their race-ALONE iterations (B-G), which INCLUDE
Hispanic members — a small definitional drift from population_by_race's
B03002 vocabulary that the topic's limitations document rather than hide.
Rows overlap; income never sums anyway (medians).

Pinned variables (each with its 90%% MOE sibling), verified against
https://api.census.gov/data/2024/acs/acs5/variables.json (2026-08):
B19013_001 (all households) + B19013B-I _001 (race-of-householder
iterations) — 18 value variables, one request per (vintage, level).

Usage:
    uv run python -m src.etl.census.acs.median_household_income.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/median_household_income")

# Iteration table -> canonical demographic key (§6a convention).
DEMOGRAPHIC_BY_TABLE: dict[str, str] = {
    "B19013": "all",  # All households
    "B19013B": "black",  # Black alone householder (incl. Hispanic members)
    "B19013C": "native_american",  # AIAN alone (incl. Hispanic members)
    "B19013D": "asian",  # Asian alone (incl. Hispanic members)
    "B19013E": "pacific_islander",  # NHPI alone (incl. Hispanic members)
    "B19013F": "other",  # Some other race alone (incl. Hispanic members)
    "B19013G": "multiracial",  # Two or more races (incl. Hispanic members)
    "B19013H": "white",  # White alone, NOT Hispanic
    "B19013I": "hispanic",  # Hispanic or Latino householder (any race)
}

VARIABLES: tuple[str, ...] = tuple(
    f"{table}_001{suffix}" for table in DEMOGRAPHIC_BY_TABLE for suffix in ("E", "M")
)


def download(levels: list[str], *, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    get_vars = ("NAME", *VARIABLES)
    assert len(get_vars) <= 50, "single-batch topic outgrew the API cap"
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
        title="census/acs/median_household_income",
        script="src/etl/census/acs/median_household_income/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B19013 + race-of-householder "
                "iterations B19013B-I (Median Household Income in the Past "
                "12 Months, inflation-adjusted dollars): estimate + MOE per "
                f"iteration, vintages {VINTAGES[0]}-{VINTAGES[-1]}, at "
                "state / county / unified school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "Iteration mapping is pinned in DEMOGRAPHIC_BY_TABLE "
            "(download.py) per the census-merge.md [see git history] §6a "
            "convention: white=H "
            "(not Hispanic), hispanic=I, B-G race-alone iterations include "
            "Hispanic members.",
            "Dollar figures are inflation-adjusted to each vintage's end "
            "year - cross-vintage comparisons are in different dollars.",
            "Top-coded medians appear as the jam value 250001 ($250,000 or "
            "more) - preserved, not masked; annotation sentinels "
            "(e.g. -666666666) are NULLed at transform time.",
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
