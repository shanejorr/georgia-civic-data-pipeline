"""Download ACS 5-year B01001 (Sex by Age) into bronze.

Feeds ``census/acs/population_by_age`` — population counts collapsed to six
school-age-aware brackets (decided: **no sex split** — cells are summed over
sex at transform time; census-merge.md [see git history] §5.2), at state / county /
school-district / tract grain, vintages 2020-2024 (D9).

Pinned variables: the total (B01001_001) plus the 23 male (003-025) and 23
female (027-049) age cells, each with its MOE sibling — 94 value variables,
pulled in two ≤48-variable batches per (vintage, level). The male/female
subtotals (002/026) are deliberately NOT pulled (no sex split is served).
Verified against https://api.census.gov/data/2024/acs/acs5/variables.json
(2026-08).

S0101 companion pull (Shane, 2026-09-24): for the three brackets S0101 (Age
and Sex) publishes as its own rows - Under 5, 18 to 24, 65 and over - the
subject table's Total-column estimate and PUBLISHED margin are pulled too
(``acs5subject_{vintage}_{level}_b1.json``). The transform serves that
margin for those brackets: summing B01001 cell margins ignores the
correlation the population controls create and ran up to ~6x the published
margin at county level. Cells are pinned by id and re-verified by label
against ``groups/S0101.json`` on every run (ids identical 2020-2024).

Bracket collapse (transform-time; MOEs via sqrt-sum-of-squares except where
S0101 publishes the bracket):

- under_5: M 003 + F 027
- 5_17:    M 004-006 + F 028-030   (5-9, 10-14, 15-17)
- 18_24:   M 007-010 + F 031-034   (18-19, 20, 21, 22-24)
- 25_44:   M 011-014 + F 035-038   (25-29, 30-34, 35-39, 40-44)
- 45_64:   M 015-019 + F 039-043   (45-49, 50-54, 55-59, 60-61, 62-64)
- 65_plus: M 020-025 + F 044-049   (65-66, 67-69, 70-74, 75-79, 80-84, 85+)
- all:     001

Usage:
    uv run python -m src.etl.census.acs.population_by_age.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name, subject_bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/population_by_age")


def _cells(lo: int, hi: int) -> list[str]:
    return [f"B01001_{i:03d}" for i in range(lo, hi + 1)]


# Bracket -> the B01001 cells summed into it (male range + female range).
BRACKET_CELLS: dict[str, list[str]] = {
    "under_5": _cells(3, 3) + _cells(27, 27),
    "5_17": _cells(4, 6) + _cells(28, 30),
    "18_24": _cells(7, 10) + _cells(31, 34),
    "25_44": _cells(11, 14) + _cells(35, 38),
    "45_64": _cells(15, 19) + _cells(39, 43),
    "65_plus": _cells(20, 25) + _cells(44, 49),
    "all": _cells(1, 1),
}

_ALL_CELLS: list[str] = [c for cells in BRACKET_CELLS.values() for c in cells]

VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in _ALL_CELLS for suffix in ("E", "M")
)


# S0101 (Age and Sex) Total-column cells that publish a served bracket, with
# the full label each must carry (checked against groups/S0101.json).
SUBJECT_TABLE = "S0101"
SUBJECT_CELLS: dict[str, str] = {
    "under_5": "S0101_C01_002",
    "18_24": "S0101_C01_023",
    "65_plus": "S0101_C01_030",
}
SUBJECT_LABELS: dict[str, str] = {
    "S0101_C01_002": "Estimate!!Total!!Total population!!AGE!!Under 5 years",
    "S0101_C01_023": (
        "Estimate!!Total!!Total population!!SELECTED AGE CATEGORIES!!18 to 24 years"
    ),
    "S0101_C01_030": (
        "Estimate!!Total!!Total population!!SELECTED AGE CATEGORIES!!65 years and over"
    ),
}
SUBJECT_VARIABLES: tuple[str, ...] = tuple(
    f"{cell}{suffix}" for cell in SUBJECT_CELLS.values() for suffix in ("E", "M")
)


def verify_subject_labels(vintage: int) -> None:
    """Every pinned S0101 cell id still carries its pinned label, or stop."""
    url = f"{_api.API_ROOT}/{vintage}/acs/acs5/subject/groups/{SUBJECT_TABLE}.json"
    live = json.loads(_api.http_get_bytes(url))["variables"]
    bad = [
        f"{cell}E: pinned {label!r}, live {live.get(f'{cell}E', {}).get('label')!r}"
        for cell, label in SUBJECT_LABELS.items()
        if live.get(f"{cell}E", {}).get("label") != label
    ]
    if bad:
        raise ValueError(f"{SUBJECT_TABLE} {vintage} label drift: {bad}")
    logger.info(
        f"{SUBJECT_TABLE} {vintage}: {len(SUBJECT_LABELS)} cell labels verified"
    )


def download_subject(levels: list[str], *, force: bool = False) -> None:
    """S0101's published estimate + margin for the three brackets it carries."""
    for vintage in VINTAGES:
        verify_subject_labels(vintage)
        dataset = f"{vintage}/acs/acs5/subject"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            _api.download_json_if_missing(
                BRONZE_DIR / subject_bronze_file_name(vintage, level),
                lambda d=dataset, f=for_clause, i_=in_clauses: _api.fetch(
                    d, ("NAME", *SUBJECT_VARIABLES), f, i_
                ),
                force=force,
            )


def download(levels: list[str], *, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    batches = _api.chunk_variables(list(VARIABLES))
    for vintage in VINTAGES:
        dataset = f"{vintage}/acs/acs5"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            for i, batch in enumerate(batches, start=1):
                get_vars = ("NAME", *batch)
                _api.download_json_if_missing(
                    BRONZE_DIR / bronze_file_name(vintage, level, batch=i),
                    lambda d=dataset, g=get_vars, f=for_clause, i_=in_clauses: (
                        _api.fetch(d, g, f, i_)
                    ),
                    force=force,
                )

    download_subject(levels, force=force)

    _api.write_provenance(
        BRONZE_DIR,
        title="census/acs/population_by_age",
        script="src/etl/census/acs/population_by_age/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b{1,2}.json",
                "ACS 5-year detailed table B01001 (Sex by Age): total + 46 "
                "sex-by-age cells with MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography, two request batches per "
                "(vintage, level)",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
            (
                "acs5subject_{vintage}_{level}_b1.json",
                "ACS 5-year subject table S0101 (Age and Sex): Total-column "
                "estimate + published MOE for Under 5 (C01_002), 18 to 24 "
                "(C01_023) and 65 and over (C01_030), same vintages and "
                "geographies; ids verified by label against groups/S0101.json",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5/subject",
            ),
        ],
        notes=[
            f"{len(VARIABLES)} value variables in {len(batches)} batches "
            "(API cap 50 per request).",
            "Bracket membership is pinned in BRACKET_CELLS (download.py); "
            "cells are summed over sex at transform time - no sex split is "
            "served (design decision, census-merge.md [see git history] §5.2).",
            "S0101 supplies the published margin for the under_5, 18_24 and "
            "65_plus brackets (the transform checks its estimate equals the "
            "B01001 bracket sum); the other brackets use sqrt-sum-of-squares.",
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
