"""Download the ACS 5-year disability-type tables (B18102-B18107) into bronze.

Feeds ``census/acs/disability_by_type`` (docs/health-data-sources.md section
H3): the civilian noninstitutionalized population with each of the six ACS
disability types, by sex and age, at state / county / unified school
district / tract grain, vintages 2020-2024 (D9). Six whole tables, every
estimate cell with its 90%% MOE sibling:

- B18102  Sex by Age by Hearing Difficulty (39 cells; all ages)
- B18103  Sex by Age by Vision Difficulty (39; all ages)
- B18104  Sex by Age by Cognitive Difficulty (33; ages 5+)
- B18105  Sex by Age by Ambulatory Difficulty (33; ages 5+)
- B18106  Sex by Age by Self-Care Difficulty (33; ages 5+)
- B18107  Sex by Age by Independent Living Difficulty (27; ages 18+)

The universes differ by table (the age floor), and the types overlap: one
person can report several difficulties, so counts never sum across tables.

Pins (``TABLES``): cell ids + a digest of every (cell, label) pair per
table, verified against each vintage's ``groups/{table}.json`` before any
data request. Verified 2026-10-23: ids and labels identical 2020-2024.

Batches never mix tables (408 value variables -> 12 batches per (vintage,
level): each table takes two); the batch -> table map is written into
``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.disability_by_type.download \
        [--levels counties,states] [--force] [--skip-label-check]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs import _table_pull as tp
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

TOPIC = "census/acs/disability_by_type"
BRONZE_DIR = Path("data/bronze/census/acs/disability_by_type")

TABLES: tuple[tp.PinnedTable, ...] = (
    tp.detailed("B18102", 39, "9e0208cbb1ccd2a2", "Sex by Age by Hearing Difficulty"),
    tp.detailed("B18103", 39, "1a15d2b36ae1db9e", "Sex by Age by Vision Difficulty"),
    tp.detailed("B18104", 33, "c0f498bf2834afcb", "Sex by Age by Cognitive Difficulty"),
    tp.detailed(
        "B18105", 33, "e7b7d0b9fa750689", "Sex by Age by Ambulatory Difficulty"
    ),
    tp.detailed("B18106", 33, "05c391b62072f74e", "Sex by Age by Self-Care Difficulty"),
    tp.detailed(
        "B18107", 27, "9ca06b33ce921a63", "Sex by Age by Independent Living Difficulty"
    ),
)


def download(levels: list[str], *, force: bool = False, verify: bool = True) -> None:
    tp.pull(
        BRONZE_DIR,
        TABLES,
        vintages=VINTAGES,
        levels=levels,
        file_name=lambda v, lv, b: bronze_file_name(v, lv, batch=b),
        force=force,
        verify=verify,
    )
    n_batches = len(tp.batch_plan(TABLES))
    _api.write_provenance(
        BRONZE_DIR,
        title=TOPIC,
        script="src/etl/census/acs/disability_by_type/download.py",
        sources=[
            (
                f"acs5_{{vintage}}_{{level}}_b{{1..{n_batches}}}.json",
                "ACS 5-year detailed tables "
                + ", ".join(f"{t.table} ({t.description})" for t in TABLES)
                + f": every estimate cell + MOE sibling, vintages {VINTAGES[0]}-"
                f"{VINTAGES[-1]}, at state / county / unified school district / "
                "tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            f"One file per (vintage, level, batch); {n_batches} batches, each "
            "holding one table's variables only:",
            *tp.provenance_notes(TABLES, "b{b}"),
            "Cell ids and labels are pinned in download.py (cell count + label "
            "digest per table) and verified against every vintage's "
            "groups/{table}.json before the data requests.",
            "Disability types overlap (a person may report several) and the "
            "table universes differ by age floor (all ages; 5+; 18+).",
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
    parser.add_argument(
        "--skip-label-check",
        action="store_true",
        help="skip the groups/{table}.json pin verification",
    )
    args = parser.parse_args()
    levels = [lv.strip() for lv in args.levels.split(",") if lv.strip()]
    unknown = [lv for lv in levels if lv not in _api.LEVEL_GEOGRAPHY]
    if unknown:
        raise SystemExit(
            f"unknown level(s) {unknown}; valid: {list(_api.LEVEL_GEOGRAPHY)}"
        )
    download(levels, force=args.force, verify=not args.skip_label_check)


if __name__ == "__main__":
    main()
