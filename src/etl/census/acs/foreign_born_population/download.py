"""Download ACS 5-year B05002 (Place of Birth by Nativity and Citizenship
Status) into bronze.

Feeds ``census/acs/foreign_born_population`` - the total population split
native / foreign-born, the foreign-born by citizenship (naturalized vs not a
U.S. citizen) and, within each citizenship status, by world region of birth
(Europe, Asia, Africa, Oceania, Latin America, Northern America), plus the
native population's place-of-birth detail (state of residence, other state
by Census region, born outside the U.S. to American parents / in Puerto Rico
/ in U.S. Island Areas). State / county / unified school district / tract
grain, vintages 2020-2024 (design decision D9).

All 27 estimate cells of the table are pinned (E + M pairs = 54 value
variables, two <=48-variable batches per (vintage, level)). Cell ids are
identical in every vintage; verified against each vintage's
``groups/B05002.json`` on 2026-09-23 and re-verified at run time by
:func:`verify_pinned_labels`.

Outputs: ``data/bronze/census/acs/foreign_born_population/``
``acs5_{vintage}_{level}_b{1,2}.json``
(raw API JSON, row 0 = header) + ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.foreign_born_population.download \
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

TABLE = "B05002"
BRONZE_DIR = Path("data/bronze/census/acs/foreign_born_population")
GROUPS_URL = f"{_api.API_ROOT}/{{vintage}}/acs/acs5/groups/{TABLE}.json"

# Pinned B05002 estimate cells -> Census label (the "Estimate!!" prefix
# dropped; "!!" separates hierarchy levels; a trailing ":" marks a subtotal
# that the following indented cells partition). Identical ids in every
# vintage 2020-2024 (verified against each vintage's groups/B05002.json,
# 2026-09-23); label wording differs only by the "Foreign born"/"Foreign-born"
# hyphen, which verify_pinned_labels() ignores.
LABEL_BY_CELL: dict[str, str] = {
    "B05002_001": "Total:",
    "B05002_002": "Total:!!Native:",
    "B05002_003": "Total:!!Native:!!Born in state of residence",
    "B05002_004": "Total:!!Native:!!Born in other state in the United States:",
    "B05002_005": (
        "Total:!!Native:!!Born in other state in the United States:!!Northeast"
    ),
    "B05002_006": (
        "Total:!!Native:!!Born in other state in the United States:!!Midwest"
    ),
    "B05002_007": "Total:!!Native:!!Born in other state in the United States:!!South",
    "B05002_008": "Total:!!Native:!!Born in other state in the United States:!!West",
    "B05002_009": "Total:!!Native:!!Born outside the United States:",
    "B05002_010": "Total:!!Native:!!Born outside the United States:!!Puerto Rico",
    "B05002_011": (
        "Total:!!Native:!!Born outside the United States:!!U.S. Island Areas"
    ),
    "B05002_012": (
        "Total:!!Native:!!Born outside the United States:!!"
        "Born abroad of American parent(s)"
    ),
    "B05002_013": "Total:!!Foreign-born:",
    "B05002_014": "Total:!!Foreign-born:!!Naturalized U.S. citizen",
    "B05002_015": "Total:!!Foreign-born:!!Naturalized U.S. citizen!!Europe",
    "B05002_016": "Total:!!Foreign-born:!!Naturalized U.S. citizen!!Asia",
    "B05002_017": "Total:!!Foreign-born:!!Naturalized U.S. citizen!!Africa",
    "B05002_018": "Total:!!Foreign-born:!!Naturalized U.S. citizen!!Oceania",
    "B05002_019": "Total:!!Foreign-born:!!Naturalized U.S. citizen!!Latin America",
    "B05002_020": "Total:!!Foreign-born:!!Naturalized U.S. citizen!!Northern America",
    "B05002_021": "Total:!!Foreign-born:!!Not a U.S. citizen",
    "B05002_022": "Total:!!Foreign-born:!!Not a U.S. citizen!!Europe",
    "B05002_023": "Total:!!Foreign-born:!!Not a U.S. citizen!!Asia",
    "B05002_024": "Total:!!Foreign-born:!!Not a U.S. citizen!!Africa",
    "B05002_025": "Total:!!Foreign-born:!!Not a U.S. citizen!!Oceania",
    "B05002_026": "Total:!!Foreign-born:!!Not a U.S. citizen!!Latin America",
    "B05002_027": "Total:!!Foreign-born:!!Not a U.S. citizen!!Northern America",
}
assert len(LABEL_BY_CELL) == 27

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
        title="census/acs/foreign_born_population",
        script="src/etl/census/acs/foreign_born_population/download.py",
        sources=[
            (
                "acs5_{vintage}_{level}_b{n}.json",
                "ACS 5-year detailed table B05002 (Place of Birth by Nativity and "
                "Citizenship Status): all 27 estimate cells + MOE siblings, "
                f"vintages {VINTAGES[0]}-{VINTAGES[-1]}, at state / county / "
                "unified school district / tract geography",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            f"{len(VARIABLES)} value variables ({len(LABEL_BY_CELL)} estimate "
            f"cells + MOE siblings) in {len(batches)} request batch(es) per "
            "(vintage, level); every batch repeats NAME and the geography "
            "columns.",
            "Cell semantics are pinned in LABEL_BY_CELL (download.py): 002 "
            "(native) + 013 (foreign-born) partition 001; 014 (naturalized) + "
            "021 (not a citizen) partition 013; the six region cells partition "
            "each citizenship subtotal.",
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
