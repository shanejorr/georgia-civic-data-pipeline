"""Download ACS 5-year B06011 + the S0501 median-household-income row into bronze.

Feeds ``census/acs/median_household_income_by_nativity`` — median household
income by the householder's nativity / citizenship at state / county grain,
vintages 2020-2024 (D9). Two Census datasets land in ONE bronze directory, but
only the second is transformed to this topic's gold. The B06011
individual-median files were collected and checksummed but not transformed at
first (Shane, 2026-09-23 — the household median is the standard measure and
carries the naturalized / noncitizen split); since 2026-09-25 they feed the
separate topic ``census/acs/median_income_by_nativity``, which reads them from
this directory. The directory was renamed from ``median_income_by_nativity`` on
2026-09-23 to name the family that becomes gold.

1. **B06011** (detailed table, ``{v}/acs/acs5``): *Median Income in the Past
   12 Months by Place of Birth in the United States* — median income of the
   population 15 years and over with income, for all five B06011 cells
   (total; born in state of residence; born in other state; native, born
   outside the U.S.; foreign born). Pulled at all four levels →
   ``acs5_{vintage}_{level}_b1.json``.
2. **S0501** (subject table, ``{v}/acs/acs5/subject``): *Selected
   Characteristics of the Native and Foreign-Born Populations* — the single
   "Median Household income (dollars)" row, columns C01-C05 (total, native,
   foreign born, naturalized citizen, not a U.S. citizen). Subject tables
   return NULL at tract grain and for some school districts, so this is
   pulled at states + counties only → ``acs5subject_{vintage}_{level}_b1.json``.

Variables are PINNED here (never discovered at runtime), each with its 90%%
MOE sibling. Verified against every vintage's ``groups/B06011.json`` and
``subject/groups/S0501.json`` on 2026-09-23: the B06011 cell ids are stable
2020-2024, and the S0501 median household income row is ``_101`` in every
vintage. Because subject-table row numbers DO shift between vintages in
general, the S0501 row is pinned PER VINTAGE and selected by LABEL: the
downloader re-reads the vintage's public group metadata and fails fast if the
pinned cell's label is no longer the median-household-income row.

Usage:
    uv run python -m src.etl.census.acs.median_household_income_by_nativity.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/median_household_income_by_nativity")

# ---- B06011 (detailed table; population 15+ with income; individual median)
# Cell -> Census label (2024 wording; identical 2020-2024).
B06011_CELLS: dict[str, str] = {
    "B06011_001": "Median income in the past 12 months --!!Total:",
    "B06011_002": "Born in state of residence",
    "B06011_003": "Born in other state of the United States",
    "B06011_004": "Native; born outside the United States",
    "B06011_005": "Foreign born",
}
B06011_VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in B06011_CELLS for suffix in ("E", "M")
)
B06011_LEVELS: tuple[str, ...] = ("states", "counties", "districts", "tracts")

# ---- S0501 (subject table; household median, nativity/citizenship columns)
S0501_DATASET_SUFFIX = "acs/acs5/subject"
S0501_LEVELS: tuple[str, ...] = ("states", "counties")
# Column id -> column header (2024 wording; 2020-2022 spell "Foreign born"
# without the hyphen — compared hyphen-insensitively below).
S0501_COLUMNS: dict[str, str] = {
    "C01": "Total",
    "C02": "Native",
    "C03": "Foreign-born",
    "C04": "Foreign-born; Naturalized citizen",
    "C05": "Foreign-born; Not a U.S. citizen",
}
# The row is selected by LABEL (below) and pinned per vintage because subject
# table rows are renumbered between vintages; 2020-2024 all use _101.
S0501_MEDIAN_HH_INCOME_ROW: dict[int, str] = {
    2020: "101",
    2021: "101",
    2022: "101",
    2023: "101",
    2024: "101",
}
S0501_ROW_LABEL_SUFFIX = "!!Households!!Median Household income (dollars)"


def s0501_variables(vintage: int) -> tuple[str, ...]:
    row = S0501_MEDIAN_HH_INCOME_ROW[vintage]
    return tuple(
        f"S0501_{col}_{row}{suffix}" for col in S0501_COLUMNS for suffix in ("E", "M")
    )


def subject_file_name(vintage: int, level: str, batch: int = 1) -> str:
    """Bronze basename for the S0501 pull (distinct from the B06011 files)."""
    return f"acs5subject_{vintage}_{level}_b{batch}.json"


def _normalize(label: str) -> str:
    return label.replace("Foreign-born", "Foreign born")


def verify_s0501_row(vintage: int) -> None:
    """Assert the pinned S0501 row IS the median-household-income row.

    Reads the vintage's public (keyless) group metadata. Fails fast rather
    than silently pulling a renumbered row.
    """
    url = f"{_api.API_ROOT}/{vintage}/{S0501_DATASET_SUFFIX}/groups/S0501.json"
    variables = json.loads(_api.http_get_bytes(url))["variables"]
    row = S0501_MEDIAN_HH_INCOME_ROW[vintage]
    for col, header in S0501_COLUMNS.items():
        var = f"S0501_{col}_{row}E"
        label = variables.get(var, {}).get("label", "")
        expected_prefix = f"Estimate!!{_normalize(header)}!!"
        if not (
            _normalize(label).startswith(expected_prefix)
            and label.endswith(S0501_ROW_LABEL_SUFFIX)
        ):
            raise _api.CensusAPIError(
                f"S0501 vintage {vintage}: pinned {var} is not the median "
                f"household income row for column {header!r} (label={label!r})"
            )
    logger.info(f"S0501 {vintage}: row _{row} label verified (median household income)")


def download(levels: list[str], *, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    b06011_get = ("NAME", *B06011_VARIABLES)
    assert len(b06011_get) <= 50, "single-batch table outgrew the API cap"
    for vintage in VINTAGES:
        dataset = f"{vintage}/acs/acs5"
        for level in levels:
            if level not in B06011_LEVELS:
                continue
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            _api.download_json_if_missing(
                BRONZE_DIR / bronze_file_name(vintage, level),
                lambda d=dataset, f=for_clause, i=in_clauses: _api.fetch(
                    d, b06011_get, f, i
                ),
                force=force,
            )

    for vintage in VINTAGES:
        wanted = [lv for lv in levels if lv in S0501_LEVELS]
        if not wanted:
            continue
        dataset = f"{vintage}/{S0501_DATASET_SUFFIX}"
        s0501_get = ("NAME", *s0501_variables(vintage))
        verified = False
        for level in wanted:
            path = BRONZE_DIR / subject_file_name(vintage, level)
            if path.exists() and not force:
                logger.info(f"skip (exists): {path.name}")
                continue
            if not verified:
                verify_s0501_row(vintage)
                verified = True
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            _api.download_json_if_missing(
                path,
                lambda d=dataset, g=s0501_get, f=for_clause, i=in_clauses: (
                    _api.fetch(d, g, f, i)
                ),
                force=force,
            )

    _api.write_provenance(
        BRONZE_DIR,
        title="census/acs/median_household_income_by_nativity",
        script="src/etl/census/acs/median_household_income_by_nativity/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B06011 (Median Income in the Past "
                "12 Months by Place of Birth in the United States; population "
                "15+ with income): all 5 cells + MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
            (
                "acs5subject_{vintage}_{level}_b1.json",
                "ACS 5-year subject table S0501 (Selected Characteristics of "
                "the Native and Foreign-Born Populations): the 'Median "
                "Household income (dollars)' row, columns C01-C05 (total, "
                "native, foreign born, naturalized citizen, not a U.S. "
                f"citizen) + MOE siblings, vintages {VINTAGES[0]}-"
                f"{VINTAGES[-1]}, at state / county geography only",
                f"{_api.API_ROOT}/{{vintage}}/{S0501_DATASET_SUFFIX}",
            ),
        ],
        notes=[
            "Two datasets in one directory: B06011 files use the standard "
            "acs5_ prefix; S0501 files use the acs5subject_ prefix.",
            "B06011 is an INDIVIDUAL median (population 15 years and over "
            "with income); S0501 row 101 is a HOUSEHOLD median (householder "
            "nativity/citizenship). Both are in the vintage's inflation-"
            "adjusted dollars.",
            "The S0501 row is pinned per vintage in S0501_MEDIAN_HH_INCOME_ROW "
            "and selected by LABEL - verify_s0501_row() re-checks the public "
            "group metadata before each pull. Verified 2026-09-23: _101 in "
            "every vintage 2020-2024.",
            "S0501 is pulled at states + counties only (subject tables return "
            "NULL at tract grain and for some school districts).",
            "Only the S0501 files are transformed to this topic's gold (the "
            "household median). The B06011 files feed the separate topic "
            "census/acs/median_income_by_nativity (the individual median).",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--levels",
        default="states,counties,districts,tracts",
        help="comma-separated gold level names to pull (S0501: states/counties only)",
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
