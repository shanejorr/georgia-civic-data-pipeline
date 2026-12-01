"""Download ACS 5-year B27020 (Health Insurance by Citizenship Status) into bronze.

Feeds ``census/acs/health_insurance_by_citizenship`` — the civilian
noninstitutionalized population by citizenship status (native; foreign-born
naturalized; foreign-born noncitizen) and health insurance coverage (with
coverage: private / public; no coverage), at state / county / school-district
/ tract grain, vintages 2020-2024 (D9).

All 17 B27020 cells are PINNED here (never discovered at runtime), each with
its 90%% MOE sibling — 34 value variables, one request batch per (vintage,
level). Verified against every vintage's ``groups/B27020.json`` on
2026-09-23: cell ids are identical 2020-2024; the only drift is cosmetic —
vintages 2020-2022 say "Native Born" / "Foreign Born" and 2023-2024
"Native" / "Foreign-born" in the labels.

Usage:
    uv run python -m src.etl.census.acs.health_insurance_by_citizenship.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/acs/health_insurance_by_citizenship")

# Cell -> Census label (2024 wording). Universe: civilian noninstitutionalized
# population. 002 (native) + 007 (foreign-born) = 001; 008 + 013 = 007; within
# each citizenship group, "with coverage" + "no coverage" partition the group,
# while private + public do NOT partition "with coverage" (a person can hold
# both).
B27020_CELLS: dict[str, str] = {
    "B27020_001": "Total:",
    "B27020_002": "Native:",
    "B27020_003": "Native: With health insurance coverage",
    "B27020_004": "Native: With health insurance coverage: "
    "With private health insurance",
    "B27020_005": "Native: With health insurance coverage: With public coverage",
    "B27020_006": "Native: No health insurance coverage",
    "B27020_007": "Foreign-born:",
    "B27020_008": "Foreign-born: Naturalized:",
    "B27020_009": "Foreign-born: Naturalized: With health insurance coverage",
    "B27020_010": "Foreign-born: Naturalized: With health insurance coverage: "
    "With private health insurance",
    "B27020_011": "Foreign-born: Naturalized: With health insurance coverage: "
    "With public coverage",
    "B27020_012": "Foreign-born: Naturalized: No health insurance coverage",
    "B27020_013": "Foreign-born: Noncitizen:",
    "B27020_014": "Foreign-born: Noncitizen: With health insurance coverage",
    "B27020_015": "Foreign-born: Noncitizen: With health insurance coverage: "
    "With private health insurance",
    "B27020_016": "Foreign-born: Noncitizen: With health insurance coverage: "
    "With public coverage",
    "B27020_017": "Foreign-born: Noncitizen: No health insurance coverage",
}

VARIABLES: tuple[str, ...] = tuple(
    f"{var}{suffix}" for var in B27020_CELLS for suffix in ("E", "M")
)


def download(levels: list[str], *, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    get_vars = ("NAME", *VARIABLES)
    assert len(get_vars) <= 50, "single-batch topic outgrew the API cap"
    for vintage in VINTAGES:
        dataset = f"{vintage}/acs/acs5"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            _api.download_json_if_missing(
                BRONZE_DIR / bronze_file_name(vintage, level),
                lambda d=dataset, f=for_clause, i=in_clauses: _api.fetch(
                    d, get_vars, f, i
                ),
                force=force,
            )

    _api.write_provenance(
        BRONZE_DIR,
        title="census/acs/health_insurance_by_citizenship",
        script="src/etl/census/acs/health_insurance_by_citizenship/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b1.json",
                "ACS 5-year detailed table B27020 (Health Insurance Coverage "
                "Status and Type by Citizenship Status; civilian "
                "noninstitutionalized population): all 17 cells + MOE "
                f"siblings, vintages {VINTAGES[0]}-{VINTAGES[-1]}, at state / "
                "county / unified school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "One file per (vintage, level); single request batch "
            f"({len(get_vars)} get= variables incl. NAME).",
            "Cell semantics are pinned in B27020_CELLS (download.py). "
            "Private + public coverage overlap (a person may hold both) and "
            "do not partition 'with coverage'; coverage vs no coverage does "
            "partition each citizenship group.",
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
