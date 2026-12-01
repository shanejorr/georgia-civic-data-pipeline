"""Download ACS 5-year B17025 (Poverty Status by Nativity) into bronze.

Feeds ``census/acs/poverty_by_nativity`` — the population for whom poverty
status is determined, split below / at-or-above the poverty level and by
nativity (native: born in / outside the U.S.; foreign born: naturalized
citizen / not a citizen), at state / county / school-district / tract grain,
vintages 2020-2024 (D9).

All 15 B17025 cells are PINNED here (never discovered at runtime), each with
its 90%% MOE sibling — 30 value variables, one request batch per (vintage,
level). Verified against every vintage's ``groups/B17025.json`` on
2026-09-23: cell ids and labels are identical 2020-2024.

Usage:
    uv run python -m src.etl.census.acs.poverty_by_nativity.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/poverty_by_nativity")

# Cell -> Census label (identical 2020-2024). Universe: population for whom
# poverty status is determined. 002 + 009 = 001; within each poverty status
# block, native (born in U.S. + born outside U.S.) + foreign born
# (naturalized + not a citizen) partition the block exactly.
B17025_CELLS: dict[str, str] = {
    "B17025_001": "Total:",
    "B17025_002": "Income in the past 12 months below poverty level:",
    "B17025_003": "Below poverty level: Native:",
    "B17025_004": "Below poverty level: Native: Born in the United States",
    "B17025_005": "Below poverty level: Native: Born outside the United States",
    "B17025_006": "Below poverty level: Foreign born:",
    "B17025_007": "Below poverty level: Foreign born: Naturalized citizen",
    "B17025_008": "Below poverty level: Foreign born: Not a citizen",
    "B17025_009": "Income in the past 12 months at or above poverty level:",
    "B17025_010": "At or above poverty level: Native:",
    "B17025_011": "At or above poverty level: Native: Born in the United States",
    "B17025_012": "At or above poverty level: Native: Born outside the United States",
    "B17025_013": "At or above poverty level: Foreign born:",
    "B17025_014": "At or above poverty level: Foreign born: Naturalized citizen",
    "B17025_015": "At or above poverty level: Foreign born: Not a citizen",
}

VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in B17025_CELLS for suffix in ("E", "M")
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
        title="census/acs/poverty_by_nativity",
        script="src/etl/census/acs/poverty_by_nativity/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B17025 (Poverty Status in the Past "
                "12 Months by Nativity): all 15 cells + MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "One file per (vintage, level); single request batch "
            f"({len(get_vars)} get= variables incl. NAME).",
            "Cell semantics are pinned in B17025_CELLS (download.py); the "
            "below / at-or-above blocks partition the total, and the "
            "nativity leaves partition each block.",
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
