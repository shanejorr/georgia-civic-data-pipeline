"""Download the ACS population tables behind ``school_zone_population``.

Feeds ``education/school_zones/school_zone_population``: the population, all
ages and ages 5-17, of each school attendance zone. A zone that is its whole
school district (or, failing that, its whole county) takes that district's
(county's) own published figures; every other zone is rolled up from 2020
census block groups through the ``school_attendance_zone_block_groups``
crosswalk (read from gold by the transform, not fetched here), the rule
``school_zone_income`` uses.

Pinned variables (each with its 90% MOE sibling), from B01001 (Sex by Age),
one request per geography, the same variables in each:

- ``B01001_001``: total population (the ``all`` age bracket);
- the six 5-17 cells, male ``_004``-``_006`` and female ``_028``-``_030``
  (5 to 9, 10 to 14, 15 to 17 years), summed into ``5_17`` at transform
  time. The cell map is ``census/acs/population_by_age``'s ``BRACKET_CELLS``,
  imported, so the two topics' brackets cannot drift apart.

Every pinned cell's label is checked against the release's
``groups/B01001.json`` on the Census API before anything is fetched; a
mismatch stops the download (labels verified 2026-10-07). Files (``{v}``: the
release, ``_vintages.ACS_END_YEAR``):

- ``acs5_{v}_block_groups_b1.json``: all 7,446 Georgia block groups.
- ``acs5_{v}_districts_b1.json``: Georgia's school districts (all unified:
  the standard districts, Fort Stewart's DoDEA district and the "Remainder
  of Georgia" balance).
- ``acs5_{v}_counties_b1.json``: the 159 counties.

Only that one release is pulled: the latest ACS 5-year release before the
school year the zones are in effect for (``_vintages.ZONE_YEAR``).

Usage:
    uv run python -m src.etl.education.school_zones.school_zone_population.download \\
        [--force]
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import bronze_file_name
from src.etl.census.acs.population_by_age.download import BRACKET_CELLS
from src.etl.education.school_zones._vintages import ACS_END_YEAR, ACS_SPAN
from src.etl.education.school_zones._zone_rollup import ACS_GEOGRAPHIES

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/education/school_zones/school_zone_population")

TABLE = "B01001"
# Served age bracket -> the B01001 cells summed into it.
AGE_BRACKET_CELLS: dict[str, list[str]] = {
    bracket: BRACKET_CELLS[bracket] for bracket in ("all", "5_17")
}
CELLS: tuple[str, ...] = tuple(c for cells in AGE_BRACKET_CELLS.values() for c in cells)
# The label each pinned cell's estimate must carry in the vintage's groups file.
CELL_LABELS: dict[str, str] = {
    "B01001_001": "Estimate!!Total:",
    "B01001_004": "Estimate!!Total:!!Male:!!5 to 9 years",
    "B01001_005": "Estimate!!Total:!!Male:!!10 to 14 years",
    "B01001_006": "Estimate!!Total:!!Male:!!15 to 17 years",
    "B01001_028": "Estimate!!Total:!!Female:!!5 to 9 years",
    "B01001_029": "Estimate!!Total:!!Female:!!10 to 14 years",
    "B01001_030": "Estimate!!Total:!!Female:!!15 to 17 years",
}
VARIABLES: tuple[str, ...] = tuple(f"{c}{k}" for c in CELLS for k in ("E", "M"))
BRONZE_FILES: dict[str, str] = {
    level: bronze_file_name(ACS_END_YEAR, level) for level in ACS_GEOGRAPHIES
}


class LabelDriftError(ValueError):
    """Raised when a pinned cell's live label differs from the pinned one."""


def verify_labels(variables: dict[str, dict]) -> None:
    """Every pinned cell carries its pinned estimate label, and its margin
    the matching ``Margin of Error`` label, in ``variables`` (the groups
    file's ``variables`` object); else stop."""
    if set(CELL_LABELS) != set(CELLS):
        raise LabelDriftError("CELL_LABELS does not cover exactly the pinned cells")
    bad = []
    for cell, label in CELL_LABELS.items():
        moe_label = label.replace("Estimate!!", "Margin of Error!!", 1)
        for var, want in ((f"{cell}E", label), (f"{cell}M", moe_label)):
            got = variables.get(var, {}).get("label")
            if got != want:
                bad.append(f"{var}: pinned {want!r}, live {got!r}")
    if bad:
        raise LabelDriftError(f"{TABLE} {ACS_END_YEAR} label drift: {bad}")


def download(*, force: bool = False) -> None:
    url = f"{_api.API_ROOT}/{ACS_END_YEAR}/acs/acs5/groups/{TABLE}.json"
    verify_labels(json.loads(_api.http_get_bytes(url))["variables"])
    logger.info(f"{TABLE} {ACS_END_YEAR}: {len(CELL_LABELS)} cell labels verified")
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    get_vars = ("NAME", *VARIABLES)
    assert len(get_vars) <= _api.MAX_VARS_PER_REQUEST, "request outgrew the API cap"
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
        title="education/school_zones/school_zone_population",
        script="src/etl/education/school_zones/school_zone_population/download.py",
        sources=[
            (
                BRONZE_FILES[level],
                "ACS 5-year detailed table B01001 (Sex by Age): total population "
                "(_001) and the six 5-17 cells (male _004-_006, female "
                f"_028-_030), estimate + 90% MOE, Georgia {label}, vintage "
                f"{ACS_END_YEAR} ({ACS_SPAN})",
                f"{_api.API_ROOT}/{ACS_END_YEAR}/acs/acs5",
            )
            for level, label in (
                ("block_groups", "block groups"),
                ("districts", "school districts (unified)"),
                ("counties", "counties"),
            )
        ],
        notes=[
            f"Cell labels checked against {url} before every fetch.",
            "ACS annotation sentinels (e.g. -555555555, a controlled estimate's "
            "margin) are NULLed at transform time.",
            "The block-group-to-zone crosswalk, the block_groups dimension "
            "(land area) and the zone polygons are read from gold, not "
            "fetched here.",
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
