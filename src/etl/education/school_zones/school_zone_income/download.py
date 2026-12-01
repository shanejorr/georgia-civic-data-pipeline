"""Download the ACS income tables behind ``school_zone_income``.

Feeds ``education/school_zones/school_zone_income``: household income of all
households in each school attendance zone. A zone that is its whole school
district (or, failing that, its whole county) takes that district's (county's)
own published figures; every other zone is rolled up from 2020 census block
groups through the ``school_attendance_zone_block_groups`` crosswalk (read
from gold by the transform, not fetched here). There the zone median is
interpolated from the zone's household income distribution and the zone mean
is aggregate income over households, so the inputs are each block group's
distribution and aggregate, not its median (a median cannot be added).

Pinned variables (each with its 90% MOE sibling), verified against the
release's ``groups/B19001.json`` on the Census API (2026-10-03), one request
per geography, the same variables in each (``{v}``: the release,
``_vintages.ACS_END_YEAR``):

- ``acs5_{v}_block_groups_b1.json``: all 7,446 Georgia block groups.
- ``acs5_{v}_districts_b1.json``: Georgia's school districts (all unified:
  180 standard districts, Fort Stewart's DoDEA district and the "Remainder
  of Georgia" balance).
- ``acs5_{v}_counties_b1.json``: the 159 counties.

- B19001 ``_001``-``_017``: households by 16 income brackets (under $10,000
  to $200,000 or more; ``_001`` = all households).
- B19025 ``_001``: aggregate household income.
- B19013 ``_001``: the published median: served for whole-district and
  whole-county zones; for block groups a check input only (the transform
  compares its own interpolation against it).

All households only: at block-group level the Census publishes no
race-of-householder income brackets or medians (every B19001B-I and
B19013B-I cell is null; comparison of 2026-10-03), and this topic serves no
demographic breakdown.

Only that one release is pulled: the latest ACS 5-year release before the
school year the zones are in effect for (``_vintages.ZONE_YEAR``).

Usage:
    uv run python -m src.etl.education.school_zones.school_zone_income.download \\
        [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import bronze_file_name
from src.etl.education.school_zones._vintages import ACS_END_YEAR, ACS_SPAN
from src.etl.education.school_zones._zone_rollup import ACS_GEOGRAPHIES

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/education/school_zones/school_zone_income")

# B19001 cells _002.._017: the 16 income brackets, as [lower, upper) dollars
# (the top bracket is open-ended).
BRACKETS: tuple[tuple[int, int | None], ...] = (
    (0, 10_000),
    (10_000, 15_000),
    (15_000, 20_000),
    (20_000, 25_000),
    (25_000, 30_000),
    (30_000, 35_000),
    (35_000, 40_000),
    (40_000, 45_000),
    (45_000, 50_000),
    (50_000, 60_000),
    (60_000, 75_000),
    (75_000, 100_000),
    (100_000, 125_000),
    (125_000, 150_000),
    (150_000, 200_000),
    (200_000, None),
)

CELLS: tuple[str, ...] = (
    *(f"B19001_{i:03d}" for i in range(1, len(BRACKETS) + 2)),
    "B19025_001",
    "B19013_001",
)
VARIABLES: tuple[str, ...] = tuple(f"{c}{k}" for c in CELLS for k in ("E", "M"))
BRONZE_FILES: dict[str, str] = {
    level: bronze_file_name(ACS_END_YEAR, level) for level in ACS_GEOGRAPHIES
}
BRONZE_FILE = BRONZE_FILES["block_groups"]


def download(*, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    get_vars = ("NAME", *VARIABLES)
    assert len(get_vars) <= 50, "request outgrew the API cap"
    for level, (for_clause, in_clauses) in ACS_GEOGRAPHIES.items():
        _api.download_json_if_missing(
            BRONZE_DIR / BRONZE_FILES[level],
            lambda f=for_clause, i=in_clauses: _api.fetch(
                f"{ACS_END_YEAR}/acs/acs5", get_vars, f, i
            ),
            force=force,
        )
    _api.write_provenance(
        BRONZE_DIR,
        title="education/school_zones/school_zone_income",
        script="src/etl/education/school_zones/school_zone_income/download.py",
        sources=[
            (
                BRONZE_FILES[level],
                "ACS 5-year detailed tables B19001 (Household Income in the Past "
                "12 Months, 16 brackets), B19025 (Aggregate Household Income) "
                "and B19013 (Median Household Income), all households: "
                f"estimate + 90% MOE, Georgia {label}, vintage {ACS_END_YEAR} "
                f"({ACS_SPAN})",
                f"{_api.API_ROOT}/{ACS_END_YEAR}/acs/acs5",
            )
            for level, label in (
                ("block_groups", "block groups"),
                ("districts", "school districts (unified)"),
                ("counties", "counties"),
            )
        ],
        notes=[
            f"Dollars are {ACS_END_YEAR} inflation-adjusted dollars.",
            "ACS annotation sentinels (e.g. -666666666, -222222222) are NULLed "
            "at transform time.",
            "The block-group-to-zone crosswalk is read from gold "
            "(education/school_attendance_zone_block_groups), not fetched here.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    download(force=parser.parse_args().force)


if __name__ == "__main__":
    main()
