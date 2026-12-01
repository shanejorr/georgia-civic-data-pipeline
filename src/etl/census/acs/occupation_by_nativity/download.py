"""Download ACS 5-year subject table S0501 (Selected Characteristics of the
Native and Foreign-Born Populations), the OCCUPATION rows, into bronze.

Feeds ``census/acs/occupation_by_nativity`` - the civilian employed
population 16 years and over and its distribution across the five major
occupation groups (management/business/science/arts; service; sales and
office; natural resources/construction/maintenance; production/
transportation/material moving) for the total, native, foreign-born,
naturalized-citizen and non-citizen populations (columns C01-C05). State
and county grain only, vintages 2020-2024 (design decision D9).

Rows are selected by LABEL - the "Civilian employed population 16 years and
over" universe row plus the five rows under "OCCUPATION" - not by cell
number: the ids are ``S0501_C0x_056E`` and ``_061E``-``_065E`` in every
vintage 2020-2024 (verified against each vintage's ``groups/S0501.json``
on 2026-09-23 and re-verified at run time by :func:`verify_pinned_labels`).
The CLASS OF WORKER rows (057-060) and INDUSTRY rows (066-078) are
deliberately NOT collected (industry was excluded on review). 30 estimate
cells + MOE siblings = 60 value variables, two <=48-variable batches per
(vintage, level).

Outputs: ``data/bronze/census/acs/occupation_by_nativity/``
``acs5subject_{vintage}_{level}_b{1,2}.json``
(raw API JSON, row 0 = header) + ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.occupation_by_nativity.download \
        [--levels counties,states] [--force] [--skip-label-check]
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES

logger = logging.getLogger(__name__)

TABLE = "S0501"
BRONZE_DIR = Path("data/bronze/census/acs/occupation_by_nativity")
GROUPS_URL = f"{_api.API_ROOT}/{{vintage}}/acs/acs5/subject/groups/{TABLE}.json"

# Subject-table estimates return NULL at tract geography and for many
# unified school districts (the ACS suppresses subject-table cells for small
# geographies), so only these two levels are collected.
LEVELS: tuple[str, ...] = ("states", "counties")

# S0501 column blocks (nativity / citizenship iterations). The C03-C05 header
# is spelled "Foreign born" in vintages 2020-2022 and "Foreign-born" from
# 2023; verify_pinned_labels() ignores that hyphen.
COLUMN_LABELS: dict[str, str] = {
    "C01": "Total",
    "C02": "Native",
    "C03": "Foreign-born",
    "C04": "Foreign-born; Naturalized citizen",
    "C05": "Foreign-born; Not a U.S. citizen",
}

# The civilian-employed universe row (056) and the five OCCUPATION rows
# (061-065). Rows 057-060 (class of worker) and 066-078 (industry) are
# intentionally absent.
# Row ids were selected by LABEL against every vintage's
# groups/S0501.json (2026-09-23): these rows sit at the same ids in all
# five vintages, and the run-time check refuses to download if that changes.
ROW_LABELS: dict[str, str] = {
    "056": "Civilian employed population 16 years and over",
    "061": (
        "Civilian employed population 16 years and over!!OCCUPATION!!"
        "Management, business, science, and arts occupations"
    ),
    "062": (
        "Civilian employed population 16 years and over!!OCCUPATION!!"
        "Service occupations"
    ),
    "063": (
        "Civilian employed population 16 years and over!!OCCUPATION!!"
        "Sales and office occupations"
    ),
    "064": (
        "Civilian employed population 16 years and over!!OCCUPATION!!"
        "Natural resources, construction, and maintenance occupations"
    ),
    "065": (
        "Civilian employed population 16 years and over!!OCCUPATION!!"
        "Production, transportation, and material moving occupations"
    ),
}

# Pinned cells: column x row, id -> full label (column header !! row label).
LABEL_BY_CELL: dict[str, str] = {
    f"{TABLE}_{col}_{row}": f"{col_label}!!{row_label}"
    for col, col_label in COLUMN_LABELS.items()
    for row, row_label in ROW_LABELS.items()
}
assert len(LABEL_BY_CELL) == len(COLUMN_LABELS) * len(ROW_LABELS)

# Estimate + MOE pair per cell, batched at the API's per-request cap.
VARIABLES: tuple[str, ...] = tuple(
    f"{cell}{suffix}" for cell in LABEL_BY_CELL for suffix in ("E", "M")
)


def subject_bronze_file_name(vintage: int, level: str, batch: int = 1) -> str:
    """Bronze basename for a SUBJECT-table pull - the ``acs5subject_`` prefix
    keeps these files distinguishable from detailed-table ``acs5_`` files."""
    return f"acs5subject_{vintage}_{level}_b{batch}.json"


def _normalize(label: str) -> str:
    """Hyphen-insensitive label compare: the Census re-spelled "Foreign born"
    / "foreign born" as "Foreign-born" / "foreign-born" between vintages
    without changing any cell."""
    return label.replace("Foreign born", "Foreign-born").replace(
        "foreign born", "foreign-born"
    )


def verify_pinned_labels(vintage: int, cells: dict[str, str]) -> None:
    """Refuse to download if the live group metadata contradicts the pins.

    The pinned lists are never discovered at runtime, but the Census does
    renumber cells between vintages (B05006 did in 2022), so every run
    checks each pinned id's label against ``groups/{TABLE}.json`` (a
    key-free metadata endpoint) and hard-fails on any mismatch, naming the
    offending cells. Pass ``--skip-label-check`` to bypass when the metadata
    endpoint is down.
    """
    url = GROUPS_URL.format(vintage=vintage)
    live = json.loads(_api.http_get_bytes(url))["variables"]
    mismatches = []
    for cell, label in cells.items():
        got = live.get(f"{cell}E", {}).get("label", "<missing>")
        if _normalize(got) != _normalize(f"Estimate!!{label}"):
            mismatches.append(f"{cell}E: pinned {label!r}, live {got!r}")
    if mismatches:
        raise _api.CensusAPIError(
            f"{TABLE} {vintage}: {len(mismatches)} pinned cell(s) do not match "
            "the live group metadata - re-pin per vintage before downloading:\n  "
            + "\n  ".join(mismatches)
        )
    logger.info(f"{TABLE} {vintage}: {len(cells)} pinned cell labels verified")


def download(
    levels: list[str], *, force: bool = False, check_labels: bool = True
) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    batches = _api.chunk_variables(list(VARIABLES))
    for vintage in VINTAGES:
        if check_labels:
            verify_pinned_labels(vintage, LABEL_BY_CELL)
        dataset = f"{vintage}/acs/acs5/subject"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            for i, batch in enumerate(batches, start=1):
                get_vars = ("NAME", *batch)
                _api.download_json_if_missing(
                    BRONZE_DIR / subject_bronze_file_name(vintage, level, batch=i),
                    lambda d=dataset, g=get_vars, f=for_clause, i_=in_clauses: (
                        _api.fetch(d, g, f, i_)
                    ),
                    force=force,
                )

    _api.write_provenance(
        BRONZE_DIR,
        title="census/acs/occupation_by_nativity",
        script="src/etl/census/acs/occupation_by_nativity/download.py",
        sources=[
            (
                "acs5subject_{vintage}_{level}_b{n}.json",
                "ACS 5-year subject table S0501 (Selected Characteristics of the "
                "Native and Foreign-Born Populations): the civilian employed "
                "population 16+ row and the 5 OCCUPATION rows x 5 nativity/"
                "citizenship columns (C01-C05) + MOE siblings, vintages "
                f"{VINTAGES[0]}-{VINTAGES[-1]}, at state / county geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5/subject",
            ),
        ],
        notes=[
            f"{len(VARIABLES)} value variables ({len(LABEL_BY_CELL)} estimate "
            f"cells = {len(COLUMN_LABELS)} nativity columns x {len(ROW_LABELS)} "
            f"rows, + MOE siblings) in {len(batches)} request batch(es) per "
            "(vintage, level); every batch repeats NAME and the geography "
            "columns.",
            "Rows were selected by label (ROW_LABELS in download.py), not by "
            "cell number; the ids happen to be identical in vintages "
            "2020-2024 and are re-verified against groups/S0501.json on every "
            "run.",
            "States and counties only: S0501 returns NULL estimates at tract "
            "geography and for many unified school districts.",
            "Row 056 (civilian employed population 16+) is a count; the five "
            "occupation rows are PERCENTS of that universe - see the structure "
            "doc. Class-of-worker and industry rows are not collected.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--levels",
        default="states,counties",
        help="comma-separated gold level names to pull",
    )
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    parser.add_argument(
        "--skip-label-check",
        action="store_true",
        help="do not verify pinned labels against the live group metadata first",
    )
    args = parser.parse_args()
    levels = [lv.strip() for lv in args.levels.split(",") if lv.strip()]
    unknown = [lv for lv in levels if lv not in LEVELS]
    if unknown:
        raise SystemExit(
            f"unknown or unsupported level(s) {unknown}; valid: {list(LEVELS)}"
        )
    download(levels, force=args.force, check_labels=not args.skip_label_check)


if __name__ == "__main__":
    main()
