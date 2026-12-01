"""Download ACS 5-year B06009 (Place of Birth by Educational Attainment) into bronze.

Feeds ``census/acs/educational_attainment_by_nativity`` — the population 25
years and over by place of birth (born in state of residence; born in other
state; native, born outside the U.S.; foreign born) and educational
attainment (five bands from less than high school to graduate/professional
degree), at state / county / school-district / tract grain, vintages
2020-2024 (D9).

The full 30-cell B06009 group is PINNED here (never discovered at runtime),
each cell with its 90%% MOE sibling — 60 value variables in two ≤48-variable
request batches per (vintage, level). Verified against every vintage's
``groups/B06009.json`` on 2026-09-23: cell ids and labels are identical
2020-2024.

Usage:
    uv run python -m src.etl.census.acs.educational_attainment_by_nativity.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/educational_attainment_by_nativity")

_ATTAINMENT = (
    "Less than high school graduate",
    "High school graduate (includes equivalency)",
    "Some college or associate's degree",
    "Bachelor's degree",
    "Graduate or professional degree",
)
_PLACE_OF_BIRTH = (
    ("Born in state of residence", 7),
    ("Born in other state in the United States", 13),
    ("Native; born outside the United States", 19),
    ("Foreign born", 25),
)


def _block(start: int, place: str) -> dict[str, str]:
    cells = {f"B06009_{start:03d}": f"{place}:"}
    for i, band in enumerate(_ATTAINMENT, start=1):
        cells[f"B06009_{start + i:03d}"] = f"{place}: {band}"
    return cells


# Cell -> Census label. Universe: population 25 years and over. The four
# place-of-birth subtotals (007, 013, 019, 025) partition 001; the five
# attainment cells partition each subtotal (and 002-006 partition 001).
B06009_CELLS: dict[str, str] = {
    "B06009_001": "Total:",
    **{f"B06009_{i:03d}": band for i, band in enumerate(_ATTAINMENT, start=2)},
}
for _place, _start in _PLACE_OF_BIRTH:
    B06009_CELLS.update(_block(_start, _place))
assert len(B06009_CELLS) == 30, "B06009 pin drifted"

VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in B06009_CELLS for suffix in ("E", "M")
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
        title="census/acs/educational_attainment_by_nativity",
        script="src/etl/census/acs/educational_attainment_by_nativity/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b{1,2}.json",
                "ACS 5-year detailed table B06009 (Place of Birth by "
                "Educational Attainment in the United States; population 25+): "
                "the full 30-cell group + MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography, two request batches per "
                "(vintage, level)",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            f"{len(VARIABLES)} value variables in {len(batches)} batches "
            "(API cap 50 per request); batch 1 = cells 001-024, batch 2 = "
            "cells 025-030 (the foreign-born block).",
            "Cell semantics are pinned in B06009_CELLS (download.py): four "
            "place-of-birth subtotals partition the total; five attainment "
            "bands partition each subtotal.",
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
