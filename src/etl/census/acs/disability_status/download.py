"""Download the ACS 5-year disability-status tables into bronze.

Feeds ``census/acs/disability_status`` (docs/health-data-sources.md section
H3): the civilian noninstitutionalized population with and without a
disability, at state / county / unified school district / tract grain,
vintages 2020-2024 (D9). Three whole tables, every estimate cell with its
90%% MOE sibling:

- B18101  Sex by Age by Disability Status (39 cells: 2 sexes x 6 ages x
          with / no disability, plus subtotals)
- C18108  Age by Number of Disabilities (13 cells: 3 ages x one type / two
          or more types / no disability)
- S1810   Disability Characteristics, the SUBJECT table (207 cells: columns
          C01 Total, C02 With a disability, C03 Percent with a disability;
          69 rows - sex, race and Hispanic origin, age, and each disability
          type by detailed age). Its published percents and margins let the
          transform serve the Census's own rates instead of re-deriving them.

Pins (``DETAILED_TABLES``, ``SUBJECT_TABLES``): cell ids + a digest of every
(cell, label) pair per table, verified against each vintage's
``groups/{table}.json`` before any data request. Verified 2026-10-23: ids
and labels identical 2020-2024 for all three tables; C18108 and S1810 are
published at tract level in every vintage.

Batches never mix tables: detailed files ``acs5_{vintage}_{level}_b{1..3}``
(B18101 b1-b2, C18108 b3); subject files
``acs5subject_{vintage}_{level}_b{1..9}``. The batch -> table map is written
into ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.disability_status.download \
        [--levels counties,states] [--force] [--skip-label-check]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs import _table_pull as tp
from src.etl.census.acs._acs import VINTAGES, bronze_file_name, subject_bronze_file_name

logger = logging.getLogger(__name__)

TOPIC = "census/acs/disability_status"
BRONZE_DIR = Path("data/bronze/census/acs/disability_status")

DETAILED_TABLES: tuple[tp.PinnedTable, ...] = (
    tp.detailed("B18101", 39, "2581d7bc94c59ce0", "Sex by Age by Disability Status"),
    tp.detailed("C18108", 13, "b902a77e3390093f", "Age by Number of Disabilities"),
)
SUBJECT_TABLES: tuple[tp.PinnedTable, ...] = (
    tp.subject("S1810", 3, 69, "83cc8ae51f7710e8", "Disability Characteristics"),
)


def download(levels: list[str], *, force: bool = False, verify: bool = True) -> None:
    tp.pull(
        BRONZE_DIR,
        DETAILED_TABLES,
        vintages=VINTAGES,
        levels=levels,
        file_name=lambda v, lv, b: bronze_file_name(v, lv, batch=b),
        force=force,
        verify=verify,
    )
    tp.pull(
        BRONZE_DIR,
        SUBJECT_TABLES,
        vintages=VINTAGES,
        levels=levels,
        file_name=lambda v, lv, b: subject_bronze_file_name(v, lv, batch=b),
        force=force,
        verify=verify,
    )
    n_det = len(tp.batch_plan(DETAILED_TABLES))
    n_sub = len(tp.batch_plan(SUBJECT_TABLES))
    span = f"vintages {VINTAGES[0]}-{VINTAGES[-1]}"
    geo = "at state / county / unified school district / tract geography"
    _api.write_provenance(
        BRONZE_DIR,
        title=TOPIC,
        script="src/etl/census/acs/disability_status/download.py",
        sources=[
            (
                f"acs5_{{vintage}}_{{level}}_b{{1..{n_det}}}.json",
                "ACS 5-year detailed tables "
                + ", ".join(f"{t.table} ({t.description})" for t in DETAILED_TABLES)
                + f": every estimate cell + MOE sibling, {span}, {geo}",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
            (
                f"acs5subject_{{vintage}}_{{level}}_b{{1..{n_sub}}}.json",
                "ACS 5-year subject table S1810 (Disability Characteristics): "
                "every estimate cell (C01 total, C02 with a disability, C03 "
                f"percent with a disability) + MOE sibling, {span}, {geo}",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5/subject",
            ),
        ],
        notes=[
            "One file per (vintage, level, batch); each batch holds one table's "
            "variables only:",
            *tp.provenance_notes(DETAILED_TABLES, "acs5_..._b{b}"),
            *tp.provenance_notes(SUBJECT_TABLES, "acs5subject_..._b{b}"),
            "Cell ids and labels are pinned in download.py (cell count + label "
            "digest per table) and verified against every vintage's "
            "groups/{table}.json before the data requests.",
            "S1810 C03 cells are percents on a 0-100 scale as published.",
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
