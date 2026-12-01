"""The vintages the school-zone fact topics are built on, named once.

The four zone fact topics (``school_attendance_zone_tracts``,
``school_attendance_zone_block_groups``, ``school_zone_income``,
``school_zone_population``), the roll-up code they share and their downloads
take every year they print, fetch or read from here, so a refresh changes one
constant and every description, file name and URL follows.
``tests/test_school_zones_vintages.py`` fails on a year typed out in those
files.

- ``ZONE_YEAR``: the school year the zones are in effect for, as its ending
  calendar year; ``school_year`` prints it (2027 -> "2026-27"). It is not a
  second copy: it is the ``school_attendance_zones`` geometry topic's
  ``YEAR``, the partition that topic writes, so the next zone year is a bump
  there. ``school_zone_income`` and ``school_zone_population`` print the
  year their crosswalk rows carry, which is this one once the crosswalks
  are rebuilt.
- ``ACS_END_YEAR``: the Census API vintage of the ACS 5-year release the
  income and population topics download, the last year of its period
  (``acs_span``: 2024 -> "2020-2024"); income is in that year's dollars.
  The 2021-2025 release (December 2026) is 2025.
- ``CENSUS_YEAR``: the decennial census of the reference blocks, tracts and
  block groups and of their P.L. 94-171 counts, which weigh every zone. The
  dimensions name their count columns for it (``population_2020``).

This module is not imported by the geometry topic, which keeps its own
literals (``docs/school-attendance-zones.md``, Refreshing).
"""

from __future__ import annotations

from src.etl.education.school_zones.school_attendance_zones.transform import (
    YEAR as ZONE_YEAR,
)

ACS_END_YEAR = 2024
CENSUS_YEAR = 2020


def acs_span(end_year: int, sep: str = "-") -> str:
    """The period of the ACS 5-year release ending in ``end_year``."""
    return f"{end_year - 4}{sep}{end_year}"


def school_year(year: int) -> str:
    """A school year from its ending calendar year, as "2026-27"."""
    return f"{year - 1}-{year % 100:02d}"


ACS_SPAN = acs_span(ACS_END_YEAR)
ZONE_SCHOOL_YEAR = school_year(ZONE_YEAR)
# The block_groups dimension's census count columns.
POPULATION_COLUMN = f"population_{CENSUS_YEAR}"
HOUSEHOLDS_COLUMN = f"households_{CENSUS_YEAR}"
