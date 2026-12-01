"""Download ACS 5-year B17001 + race iterations (Poverty Status) into bronze.

Feeds ``census/acs/poverty`` — the share of people below the federal poverty
line by race/ethnicity at state / county / school-district / tract grain,
vintages 2020-2024 (census-merge.md [see git history] §5.2, decision D9).

Racial splits follow the §6a iteration-table convention (same as
median_household_income): `white` maps to iteration H (White alone, NOT
Hispanic), `hispanic` to I (any race), and the remaining groups to their
race-ALONE iterations (B-G), which INCLUDE Hispanic members. Rows overlap,
so the split counts do NOT sum to the `all` row — a documented, source-
forced deviation (the Census publishes no non-Hispanic poverty iterations
except White), never "fixed" at transform time.

Pinned variables (each with its 90%% MOE sibling), verified against
https://api.census.gov/data/2024/acs/acs5/variables.json (2026-08): per
table, _001 (universe: population for whom poverty status is determined —
excludes most group quarters) and _002 (income below poverty level) — 36
value variables, one request per (vintage, level).

Usage:
    uv run python -m src.etl.census.acs.poverty.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/poverty")

# Iteration table -> canonical demographic key (§6a convention).
DEMOGRAPHIC_BY_TABLE: dict[str, str] = {
    "B17001": "all",  # Total population with poverty status determined
    "B17001B": "black",  # Black alone (incl. Hispanic members)
    "B17001C": "native_american",  # AIAN alone (incl. Hispanic members)
    "B17001D": "asian",  # Asian alone (incl. Hispanic members)
    "B17001E": "pacific_islander",  # NHPI alone (incl. Hispanic members)
    "B17001F": "other",  # Some other race alone (incl. Hispanic members)
    "B17001G": "multiracial",  # Two or more races (incl. Hispanic members)
    "B17001H": "white",  # White alone, NOT Hispanic
    "B17001I": "hispanic",  # Hispanic or Latino (any race)
}

# Per iteration: _001 = universe (poverty status determined), _002 = below
# poverty level.
VARIABLES: tuple[str, ...] = tuple(
    f"{table}_{cell}{suffix}"
    for table in DEMOGRAPHIC_BY_TABLE
    for cell in ("001", "002")
    for suffix in ("E", "M")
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
        title="census/acs/poverty",
        script="src/etl/census/acs/poverty/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B17001 + race iterations "
                "B17001B-I (Poverty Status in the Past 12 Months): per "
                "iteration the poverty universe (_001) and below-poverty "
                "count (_002) with MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "Iteration mapping is pinned in DEMOGRAPHIC_BY_TABLE "
            "(download.py) per the census-merge.md [see git history] §6a "
            "convention: white=H "
            "(not Hispanic), hispanic=I, B-G race-alone iterations include "
            "Hispanic members - split counts do NOT sum to the all row.",
            "Universe: population for whom poverty status is determined - "
            "excludes most group quarters (dorms, prisons), which is "
            "material in some counties.",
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
