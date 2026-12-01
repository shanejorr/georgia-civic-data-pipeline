"""Download the ACS 5-year health-insurance-by-type tables into bronze.

Feeds ``census/acs/health_insurance_by_type`` (docs/health-data-sources.md
section H2): how the civilian noninstitutionalized population is covered -
employer-based, direct-purchase, Medicare, Medicaid/means-tested, TRICARE,
VA - plus coverage status by income-to-poverty ratio, at state / county /
unified school district / tract grain, vintages 2020-2024 (D9).

Nine whole tables, every estimate cell with its 90%% MOE sibling:

- B27010  Types of Health Insurance Coverage by Age (66 cells: one type only,
          by type; two or more types, by combination; no coverage; 4 ages)
- C27004  Employer-Based Health Insurance by Sex by Age (21)
- C27005  Direct-Purchase Health Insurance by Sex by Age (21)
- C27006  Medicare Coverage by Sex by Age (21)
- C27007  Medicaid/Means-Tested Public Coverage by Sex by Age (21)
- C27008  TRICARE/Military Health Coverage by Sex by Age (21)
- C27009  VA Health Care by Sex by Age (21)
- C27016  Health Insurance Coverage Status by Ratio of Income to Poverty
          Level by Age (51; universe: poverty status determined)
- C27017  Private Health Insurance by Ratio of Income to Poverty Level by
          Age (51; universe: poverty status determined)

The C27004-C27009 "with X" cells each count everyone holding that type,
alone or with others, so they overlap across tables (a person with employer
and Medicare coverage is in both C27004 and C27006); B27010 is the one table
that partitions people by their exact combination.

Pins (``TABLES``): cell ids + a digest of every (cell, label) pair per
table, verified against each vintage's ``groups/{table}.json`` before any
data request (``_table_pull.verify_table``). Verified 2026-10-23: ids and
labels identical 2020-2024 for all nine tables. The C ("collapsed") tables
are published at every level including tract in all five vintages (checked
with live tract pulls 2020 and 2024; no gaps).

Batches never mix tables (588 value variables -> 15 batches per
(vintage, level)); the batch -> table map is written into
``_provenance.md``.

Outputs: ``data/bronze/census/acs/health_insurance_by_type/``
``acs5_{vintage}_{level}_b{1..15}.json`` (raw API JSON, row 0 = header) +
``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.health_insurance_by_type.download \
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

TOPIC = "census/acs/health_insurance_by_type"
BRONZE_DIR = Path("data/bronze/census/acs/health_insurance_by_type")

TABLES: tuple[tp.PinnedTable, ...] = (
    tp.detailed(
        "B27010", 66, "fde660f1d82de02f", "Types of Health Insurance Coverage by Age"
    ),
    tp.detailed(
        "C27004",
        21,
        "0d1f7e541398e5e5",
        "Employer-Based Health Insurance by Sex by Age",
    ),
    tp.detailed(
        "C27005",
        21,
        "d74961861d4fb150",
        "Direct-Purchase Health Insurance by Sex by Age",
    ),
    tp.detailed("C27006", 21, "4ac75f59daa4e416", "Medicare Coverage by Sex by Age"),
    tp.detailed(
        "C27007",
        21,
        "d6c9d4dd28805914",
        "Medicaid/Means-Tested Public Coverage by Sex by Age",
    ),
    tp.detailed(
        "C27008",
        21,
        "db80a723e9348f99",
        "TRICARE/Military Health Coverage by Sex by Age",
    ),
    tp.detailed("C27009", 21, "b86f0f2b4d35f738", "VA Health Care by Sex by Age"),
    tp.detailed(
        "C27016",
        51,
        "ff28fca7e9745b3c",
        "Health Insurance Coverage Status by Ratio of Income to Poverty Level by Age",
    ),
    tp.detailed(
        "C27017",
        51,
        "9b1ce289d7818086",
        "Private Health Insurance by Ratio of Income to Poverty Level by Age",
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
        script="src/etl/census/acs/health_insurance_by_type/download.py",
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
            "Cell ids and labels are pinned in download.py (TABLES: cell count + "
            "label digest per table) and verified against every vintage's "
            "groups/{table}.json before the data requests.",
            "C27004-C27009 count everyone holding a coverage type alone or in "
            "combination - they overlap across tables. B27010 partitions people "
            "by exact combination (one type only / two or more / none).",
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
