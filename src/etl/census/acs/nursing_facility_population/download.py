"""Download ACS 5-year B26103 (Group Quarters Type, 3 Types) into bronze.

**Retired 2026-10-27:** no topic is built from this bronze (state level only, so
no county grain); ``census/acs/nursing_facility_population`` is tracked
``retired: true``. It was meant to feed that topic (docs/health-data-sources.md
section H5): the group-quarters population split institutional (adult
correctional; nursing/skilled-nursing facilities) and noninstitutional
(college/university student housing), plus the household population.

**State level only.** B26103 is in every 2020-2024 ACS 5-year release, but
the API returns ``null`` for every cell at county, unified school district
and tract level in all five vintages (checked 2026-10-23 with live pulls of
all 16 variables): the Census publishes this table for the state only. The
nursing-facility cell (``_005``) and the total, group-quarters, student
housing and household cells are controlled (MOE ``-555555555``, no sampling
error); the institutional, correctional and noninstitutional subtotals carry
small MOEs (13-55). So this downloader pulls ``states`` only; the
other levels are refused rather than saved as all-null files. County and
tract nursing-facility counts exist only in the 2020 Decennial Census
(DHC table P18 / PCT19), outside the ACS-5-year-only rule of this domain.

All 8 B26103 cells (E + M = 16 variables) are pinned with a label digest,
verified against each vintage's ``groups/B26103.json`` (identical 2020-2024).

Outputs: ``acs5_{vintage}_states_b1.json`` + ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.nursing_facility_population.download \
        [--force] [--skip-label-check]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs import _table_pull as tp
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

TOPIC = "census/acs/nursing_facility_population"
BRONZE_DIR = Path("data/bronze/census/acs/nursing_facility_population")

TABLES: tuple[tp.PinnedTable, ...] = (
    tp.detailed("B26103", 8, "9c7807d9eed808ec", "Group Quarters Type (3 Types)"),
)

# Levels the Census publishes B26103 for (the others return all-null cells).
PUBLISHED_LEVELS: tuple[str, ...] = ("states",)


def download(*, force: bool = False, verify: bool = True) -> None:
    tp.pull(
        BRONZE_DIR,
        TABLES,
        vintages=VINTAGES,
        levels=PUBLISHED_LEVELS,
        file_name=lambda v, lv, b: bronze_file_name(v, lv, batch=b),
        force=force,
        verify=verify,
    )
    _api.write_provenance(
        BRONZE_DIR,
        title=TOPIC,
        script="src/etl/census/acs/nursing_facility_population/download.py",
        sources=[
            (
                "acs5_{vintage}_states_b1.json",
                "ACS 5-year detailed table B26103 (Group Quarters Type (3 "
                "Types); universe: total population): all 8 cells + MOE "
                f"siblings, vintages {VINTAGES[0]}-{VINTAGES[-1]}, Georgia state",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "State level only: the API returns null for every B26103 cell at "
            "county, unified school district and tract level in all five "
            "vintages (checked 2026-10-23), so those levels are not pulled.",
            "Controlled cells (MOE -555555555, no sampling error): _001 total, "
            "_002 group quarters, _005 nursing facilities, _007 student housing, "
            "_008 household population. _003 / _004 / _006 carry small MOEs.",
            "Cell ids and labels are pinned in download.py (cell count + label "
            "digest) and verified against every vintage's groups/B26103.json.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    parser.add_argument(
        "--skip-label-check",
        action="store_true",
        help="skip the groups/B26103.json pin verification",
    )
    args = parser.parse_args()
    download(force=args.force, verify=not args.skip_label_check)


if __name__ == "__main__":
    main()
