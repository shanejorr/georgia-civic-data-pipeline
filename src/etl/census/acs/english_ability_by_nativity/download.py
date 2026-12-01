"""Download ACS 5-year C16002 + B16005 (limited English / language) into bronze.

Feeds ``census/acs/english_ability_by_nativity`` — TWO detailed tables in one
bronze directory, at state / county / school-district / tract grain, vintages
2020-2024 (D9). Only the second (B16005, batches 2-3) is transformed to gold;
the C16002 household files (batch 1) are collected and checksummed, not
transformed (Shane, 2026-09-23 — C16002 has no nativity axis). The directory
was renamed from ``limited_english_households`` on 2026-09-23 to name the
family that becomes gold.

1. **C16002** *Household Language by Household Limited English Speaking
   Status* — HOUSEHOLDS by household language group (English only; Spanish;
   other Indo-European; Asian and Pacific Island; other) and whether the
   household is limited English speaking. All 14 cells → request batch 1.
2. **B16005** *Nativity by Language Spoken at Home by Ability to Speak
   English for the Population 5 Years and Over* — PERSONS by nativity
   (native / foreign born), language group, and English ability ("very
   well" / "well" / "not well" / "not at all"). The full 45-cell group →
   request batches 2-3.

Tables are kept in separate batches on purpose (batch 1 = C16002 only,
batches 2-3 = B16005 only) so a later topic split needs no re-download.

All cells are PINNED here (never discovered at runtime), each with its 90%%
MOE sibling — 28 + 90 = 118 value variables. Verified against every
vintage's ``groups/C16002.json`` and ``groups/B16005.json`` on 2026-09-23:
cell ids and labels are identical 2020-2024.

Usage:
    uv run python -m src.etl.census.acs.english_ability_by_nativity.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/english_ability_by_nativity")

# ---- C16002: households (universe: households). 002 + 003 + 006 + 009 +
# 012 = 001; within each non-English group, limited + not limited = group.
C16002_CELLS: dict[str, str] = {
    "C16002_001": "Total:",
    "C16002_002": "English only",
    "C16002_003": "Spanish:",
    "C16002_004": "Spanish: Limited English speaking household",
    "C16002_005": "Spanish: Not a limited English speaking household",
    "C16002_006": "Other Indo-European languages:",
    "C16002_007": "Other Indo-European languages: Limited English speaking household",
    "C16002_008": "Other Indo-European languages: "
    "Not a limited English speaking household",
    "C16002_009": "Asian and Pacific Island languages:",
    "C16002_010": "Asian and Pacific Island languages: "
    "Limited English speaking household",
    "C16002_011": "Asian and Pacific Island languages: "
    "Not a limited English speaking household",
    "C16002_012": "Other languages:",
    "C16002_013": "Other languages: Limited English speaking household",
    "C16002_014": "Other languages: Not a limited English speaking household",
}

# ---- B16005: persons 5+ (universe: population 5 years and over).
# 002 (native) + 024 (foreign born) = 001; within each nativity block,
# "speak only English" + the four language groups partition the block, and
# the four ability cells partition each language group.
_LANGUAGE_GROUPS = (
    "Speak Spanish",
    "Speak other Indo-European languages",
    "Speak Asian and Pacific Island languages",
    "Speak other languages",
)
_ABILITIES = (
    'Speak English "very well"',
    'Speak English "well"',
    'Speak English "not well"',
    'Speak English "not at all"',
)


def _b16005_block(start: int, nativity: str) -> dict[str, str]:
    cells = {
        f"B16005_{start:03d}": f"{nativity}:",
        f"B16005_{start + 1:03d}": f"{nativity}: Speak only English",
    }
    i = start + 2
    for group in _LANGUAGE_GROUPS:
        cells[f"B16005_{i:03d}"] = f"{nativity}: {group}:"
        i += 1
        for ability in _ABILITIES:
            cells[f"B16005_{i:03d}"] = f"{nativity}: {group}: {ability}"
            i += 1
    return cells


B16005_CELLS: dict[str, str] = {
    "B16005_001": "Total:",
    **_b16005_block(2, "Native"),  # 002-023
    **_b16005_block(24, "Foreign born"),  # 024-045
}
assert len(B16005_CELLS) == 45, "B16005 pin drifted"

C16002_VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in C16002_CELLS for suffix in ("E", "M")
)
B16005_VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in B16005_CELLS for suffix in ("E", "M")
)

# Request batches, 1-indexed in the filename: b1 = C16002; b2, b3 = B16005.
BATCHES: list[list[str]] = [
    list(C16002_VARIABLES),
    *_api.chunk_variables(list(B16005_VARIABLES)),
]


def download(levels: list[str], *, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    for vintage in VINTAGES:
        dataset = f"{vintage}/acs/acs5"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            for i, batch in enumerate(BATCHES, start=1):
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
        title="census/acs/english_ability_by_nativity",
        script="src/etl/census/acs/english_ability_by_nativity/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table C16002 (Household Language by "
                "Household Limited English Speaking Status; universe: "
                "households): all 14 cells + MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county / unified "
                "school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
            (
                "acs5_{vintage}_{level}_b{2,3}.json",
                "ACS 5-year detailed table B16005 (Nativity by Language "
                "Spoken at Home by Ability to Speak English for the "
                "Population 5 Years and Over; universe: persons 5+): the full "
                f"45-cell group + MOE siblings, vintages {VINTAGES[0]}-"
                f"{VINTAGES[-1]}, same geographies, two request batches",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            f"{len(C16002_VARIABLES)} C16002 + {len(B16005_VARIABLES)} B16005 "
            f"value variables in {len(BATCHES)} batches per (vintage, level); "
            "batch 1 holds C16002 only, batches 2-3 hold B16005 only.",
            "C16002 counts HOUSEHOLDS; B16005 counts PERSONS 5 years and over "
            "- two universes, kept as separate batches so the tables can be "
            "split into separate topics without re-downloading.",
            "Only the B16005 files (batches 2-3) are transformed to gold. The "
            "C16002 batch-1 files are collected, not transformed (Shane, "
            "2026-09-23).",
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
