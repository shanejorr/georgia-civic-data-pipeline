"""Download ACS 5-year B14003 (School Enrollment by Type) into bronze.

Feeds ``census/acs/school_enrollment`` — the share of SCHOOL-AGE children
(3-17) enrolled in public school, private school, or not enrolled, at
state / county / school-district / tract grain, vintages 2020-2024
(census-merge.md [see git history] §5.2, decision D9). **Scoped to ages 3-17 by
decision** (the B14003 universe is population 3+, but adult enrollment
would dominate the not_enrolled bucket and muddy the headline share).

Pinned variables (each with its 90%% MOE sibling), verified against
https://api.census.gov/data/2024/acs/acs5/groups/B14003.json (2026-08):
the 3-4 / 5-9 / 10-14 / 15-17 age cells of each sex x enrollment-type
branch — 48 value variables, one request per (vintage, level). Cells are
summed over sex (and over the four age cells) at transform time.

Usage:
    uv run python -m src.etl.census.acs.school_enrollment.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/school_enrollment")


def _cells(lo: int, hi: int) -> list[str]:
    return [f"B14003_{i:03d}" for i in range(lo, hi + 1)]


# school_type -> the B14003 age-3-17 cells summed into it
# (male range + female range; ages 3-4, 5-9, 10-14, 15-17).
TYPE_CELLS: dict[str, list[str]] = {
    "public": _cells(4, 7) + _cells(32, 35),
    "private": _cells(13, 16) + _cells(41, 44),
    "not_enrolled": _cells(22, 25) + _cells(50, 53),
}

_ALL_CELLS: list[str] = [c for cells in TYPE_CELLS.values() for c in cells]

VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in _ALL_CELLS for suffix in ("E", "M")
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
        title="census/acs/school_enrollment",
        script="src/etl/census/acs/school_enrollment/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B14003 (Sex by School Enrollment "
                "by Type of School by Age): the ages-3-17 cells of every "
                "sex x type branch with MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "Scoped to school ages 3-17 by decision (B14003's full universe "
            "is population 3+; adult enrollment would dominate "
            "not_enrolled).",
            "Cell membership is pinned in TYPE_CELLS (download.py); cells "
            "are summed over sex and the four age bands at transform time. "
            "public/private counts include enrollment at any school level "
            "(nursery through college) for 15-17-year-olds enrolled in "
            "college early - the Census type split is public/private, not "
            "K-12-specific.",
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
