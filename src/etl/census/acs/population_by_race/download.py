"""Download ACS 5-year B03002 (Hispanic or Latino Origin by Race) into bronze.

Feeds ``census/acs/population_by_race`` — population counts by the canonical
race/ethnicity vocabulary at state / county / school-district / tract grain,
vintages 2020-2024 (census-merge.md [see git history] §5.2 / §6, decision D9).

The variable list is PINNED here (never discovered at runtime): the nine
B03002 cells that map 1:1 onto the demographics vocabulary — total,
"Not Hispanic, X alone" for the seven race groups, and "Hispanic or Latino"
— each with its 90%% margin-of-error sibling (§7.3). Verified against
https://api.census.gov/data/2024/acs/acs5/variables.json (2026-08).

Outputs: ``data/bronze/census/acs/population_by_race/acs5_{vintage}_{level}_b1.json``
(raw API JSON, row 0 = header) + ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.population_by_race.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/population_by_race")

# B03002 estimate cells -> canonical demographic keys (design doc §6). The
# "Not Hispanic" iterations keep race categories mutually exclusive; the
# non-all cells partition _001 exactly.
DEMOGRAPHIC_BY_VARIABLE: dict[str, str] = {
    "B03002_001": "all",  # Total population
    "B03002_003": "white",  # Not Hispanic - White alone
    "B03002_004": "black",  # Not Hispanic - Black alone
    "B03002_005": "native_american",  # Not Hispanic - AIAN alone
    "B03002_006": "asian",  # Not Hispanic - Asian alone
    "B03002_007": "pacific_islander",  # Not Hispanic - NHPI alone
    "B03002_008": "other",  # Not Hispanic - Some other race alone
    "B03002_009": "multiracial",  # Not Hispanic - Two or more races
    "B03002_012": "hispanic",  # Hispanic or Latino (any race)
}

# Estimate + MOE pair per cell, one API request per (vintage, level).
VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in DEMOGRAPHIC_BY_VARIABLE for suffix in ("E", "M")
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
        title="census/acs/population_by_race",
        script="src/etl/census/acs/population_by_race/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B03002 (Hispanic or Latino Origin "
                "by Race): 9 pinned estimate cells + MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "One file per (vintage, level); single request batch "
            f"({len(get_vars)} get= variables incl. NAME).",
            "Variable semantics are pinned in DEMOGRAPHIC_BY_VARIABLE "
            "(download.py) - B03002 'Not Hispanic, X alone' cells keep the "
            "race categories mutually exclusive; cells partition the total "
            "exactly.",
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
