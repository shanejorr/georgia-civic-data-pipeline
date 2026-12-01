"""Download ACS 5-year B08111 (Means of Transportation to Work by
Citizenship Status), cells 001-005 only, into bronze.

Feeds ``census/acs/workers_by_citizenship`` - workers 16 years and over
(residence geography) split native / foreign-born, and the foreign-born by
citizenship (naturalized vs not a U.S. citizen). Only the five citizenship
totals are collected; the means-of-transportation cells (006-035) are
deliberately NOT pulled, and the workplace-geography twin table B08511 was
excluded on review (docs-temp expansion plan). State / county / unified
school district / tract grain, vintages 2020-2024 (design decision D9).

Five pinned estimate cells (E + M pairs = 10 value variables, one request
per (vintage, level)). Cell ids are identical in every vintage; verified
against each vintage's ``groups/B08111.json`` on 2026-09-23 and re-verified
at run time by :func:`verify_pinned_labels`.

Outputs: ``data/bronze/census/acs/workers_by_citizenship/``
``acs5_{vintage}_{level}_b1.json``
(raw API JSON, row 0 = header) + ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.workers_by_citizenship.download \
        [--levels counties,states] [--force] [--skip-label-check]
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

TABLE = "B08111"
BRONZE_DIR = Path("data/bronze/census/acs/workers_by_citizenship")
GROUPS_URL = f"{_api.API_ROOT}/{{vintage}}/acs/acs5/groups/{TABLE}.json"

# Pinned B08111 estimate cells -> Census label (the "Estimate!!" prefix
# dropped; "!!" separates hierarchy levels; a trailing ":" marks a subtotal
# that the following indented cells partition). Identical ids in every
# vintage 2020-2024 (verified against each vintage's groups/B08111.json,
# 2026-09-23); label wording differs only by the "Foreign born"/"Foreign-born"
# hyphen, which verify_pinned_labels() ignores.
LABEL_BY_CELL: dict[str, str] = {
    "B08111_001": "Total:",
    "B08111_002": "Total:!!Native",
    "B08111_003": "Total:!!Foreign born:",
    "B08111_004": "Total:!!Foreign born:!!Naturalized U.S. citizen",
    "B08111_005": "Total:!!Foreign born:!!Not a U.S. citizen",
}
assert len(LABEL_BY_CELL) == 5

# Estimate + MOE pair per cell, batched at the API's per-request cap.
VARIABLES: tuple[str, ...] = tuple(
    f"{cell}{suffix}" for cell in LABEL_BY_CELL for suffix in ("E", "M")
)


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
        dataset = f"{vintage}/acs/acs5"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            for i, batch in enumerate(batches, start=1):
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
        title="census/acs/workers_by_citizenship",
        script="src/etl/census/acs/workers_by_citizenship/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b{n}.json",
                "ACS 5-year detailed table B08111 (Means of Transportation to Work by "
                "Citizenship Status): the 5 citizenship-total cells 001-005 + MOE "
                f"siblings (no transportation-mode cells), vintages {VINTAGES[0]}-"
                f"{VINTAGES[-1]}, at state / county / unified school district / "
                "tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            f"{len(VARIABLES)} value variables ({len(LABEL_BY_CELL)} estimate "
            f"cells + MOE siblings) in {len(batches)} request batch(es) per "
            "(vintage, level); every batch repeats NAME and the geography "
            "columns.",
            "Cell semantics are pinned in LABEL_BY_CELL (download.py): 002 "
            "(native) + 003 (foreign-born) partition 001 (workers 16+); 004 "
            "(naturalized) + 005 (not a citizen) partition 003. Universe is "
            "workers by place of RESIDENCE; the workplace-geography table "
            "B08511 is not collected.",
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
        help="do not verify pinned labels against the live group metadata first",
    )
    args = parser.parse_args()
    levels = [lv.strip() for lv in args.levels.split(",") if lv.strip()]
    unknown = [lv for lv in levels if lv not in _api.LEVEL_GEOGRAPHY]
    if unknown:
        raise SystemExit(
            f"unknown or unsupported level(s) {unknown}; "
            f"valid: {list(_api.LEVEL_GEOGRAPHY)}"
        )
    download(levels, force=args.force, check_labels=not args.skip_label_check)


if __name__ == "__main__":
    main()
