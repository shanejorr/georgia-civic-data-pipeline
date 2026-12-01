"""Download ACS 5-year B15003 (Educational Attainment, 25+) into bronze.

Feeds ``census/acs/educational_attainment`` — the population 25 and over
collapsed to six attainment buckets with each bucket's share of adults, at
state / county / school-district / tract grain, vintages 2020-2024
(census-merge.md [see git history] §5.2, decision D9).

Pinned variables: the universe total (B15003_001) plus the 24 detailed
attainment cells (002-025), each with its MOE sibling — 50 value variables,
pulled in two ≤48-variable batches per (vintage, level). Verified against
https://api.census.gov/data/2024/acs/acs5/variables.json (2026-08).

Bucket collapse (transform-time, MOEs via sqrt-sum-of-squares):

- less_than_hs: 002-016  (no schooling ... 12th grade no diploma)
- hs_grad:      017 (regular diploma) + 018 (GED or alternative)
- some_college: 019 (<1 year) + 020 (1+ years, no degree)
- associate:    021
- bachelors:    022
- graduate:     023 (master's) + 024 (professional) + 025 (doctorate)

Usage:
    uv run python -m src.etl.census.acs.educational_attainment.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/educational_attainment")


def _cells(lo: int, hi: int) -> list[str]:
    return [f"B15003_{i:03d}" for i in range(lo, hi + 1)]


# Attainment bucket -> the B15003 cells summed into it.
BUCKET_CELLS: dict[str, list[str]] = {
    "less_than_hs": _cells(2, 16),
    "hs_grad": _cells(17, 18),
    "some_college": _cells(19, 20),
    "associate": _cells(21, 21),
    "bachelors": _cells(22, 22),
    "graduate": _cells(23, 25),
}

# The 25+ universe total (the rate denominator).
TOTAL_CELL = "B15003_001"

_ALL_CELLS: list[str] = [TOTAL_CELL] + [
    c for cells in BUCKET_CELLS.values() for c in cells
]

VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in _ALL_CELLS for suffix in ("E", "M")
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

    _api.write_provenance(
        BRONZE_DIR,
        title="census/acs/educational_attainment",
        script="src/etl/census/acs/educational_attainment/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b{1,2}.json",
                "ACS 5-year detailed table B15003 (Educational Attainment "
                "for the Population 25 Years and Over): universe total + 24 "
                "attainment cells with MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography, two request batches per "
                "(vintage, level)",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            f"{len(VARIABLES)} value variables in {len(batches)} batches "
            "(API cap 50 per request).",
            "Bucket membership is pinned in BUCKET_CELLS (download.py); "
            "hs_grad includes GED/alternative credentials; universe is the "
            "population 25 years and over.",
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
