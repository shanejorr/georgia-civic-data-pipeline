"""Pinned whole-table ACS 5-year pulls for the multi-table census downloaders.

Some ACS topics bronze several whole tables at once (every estimate cell of
each table with its MOE sibling): ``health_insurance_by_type`` (nine B/C27
tables), ``disability_status`` (B18101, C18108 and the S1810 subject table),
``disability_by_type`` (B18102-B18107) and ``nursing_facility_population``
(B26103). Listing hundreds of cell labels in each downloader would bury the
pins, so a table is pinned here by three facts, all checked against the
dataset's ``groups/{table}.json`` before any data request:

- its cell ids (a detailed table's ``{table}_001`` .. ``{table}_{n:03d}``; a
  subject table's ``{table}_C{c:02d}_{r:03d}`` grid),
- a SHA-256 digest (first 16 hex chars) of its sorted ``(cell id, label)``
  pairs, so any label rewording in a vintage fails the pull instead of
  landing silently (verified identical in every vintage 2020-2024 on
  2026-10-23 for every table pinned by the callers),
- the dataset path (``acs/acs5`` detailed, ``acs/acs5/subject`` subject).

Request batches never mix tables: each table's E+M variable list is split at
``_api.MAX_VARS_PER_REQUEST`` on its own, and batches are numbered in table
order, so every bronze file holds one table. :func:`batch_plan` returns the
``(batch, table, first variable, last variable)`` map the downloaders write
into ``_provenance.md``.
"""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

DETAILED = "acs/acs5"
SUBJECT = "acs/acs5/subject"


@dataclass(frozen=True)
class PinnedTable:
    """One whole ACS table pinned by its cell ids and label digest."""

    table: str
    cells: tuple[str, ...]
    label_digest: str
    dataset: str = DETAILED
    description: str = ""

    @property
    def variables(self) -> tuple[str, ...]:
        return tuple(f"{c}{s}" for c in self.cells for s in ("E", "M"))

    @property
    def batches(self) -> list[list[str]]:
        return _api.chunk_variables(list(self.variables))


def detailed(table: str, n_cells: int, digest: str, description: str) -> PinnedTable:
    """A detailed (B/C) table whose cells run ``_001`` .. ``_{n_cells:03d}``."""
    cells = tuple(f"{table}_{i:03d}" for i in range(1, n_cells + 1))
    return PinnedTable(table, cells, digest, DETAILED, description)


def subject(
    table: str, n_cols: int, n_rows: int, digest: str, description: str
) -> PinnedTable:
    """A subject (S) table whose cells are the ``C01..Cnn`` x ``001..nnn`` grid."""
    cells = tuple(
        f"{table}_C{c:02d}_{r:03d}"
        for c in range(1, n_cols + 1)
        for r in range(1, n_rows + 1)
    )
    return PinnedTable(table, cells, digest, SUBJECT, description)


def _label_digest(items: Sequence[tuple[str, str]]) -> str:
    return hashlib.sha256(json.dumps(sorted(items)).encode()).hexdigest()[:16]


def verify_table(vintage: int, pinned: PinnedTable) -> None:
    """Stop unless the live table has exactly the pinned cells and labels."""
    url = f"{_api.API_ROOT}/{vintage}/{pinned.dataset}/groups/{pinned.table}.json"
    live = json.loads(_api.http_get_bytes(url))["variables"]
    if pinned.dataset == SUBJECT:
        pattern = re.compile(rf"^{pinned.table}_C\d\d_\d{{3}}E$")
    else:
        pattern = re.compile(rf"^{pinned.table}_\d{{3}}E$")
    items = [(k[:-1], v["label"]) for k, v in live.items() if pattern.match(k)]
    live_cells = {cell for cell, _ in items}
    if live_cells != set(pinned.cells):
        raise _api.CensusAPIError(
            f"{pinned.table} {vintage}: cell ids drifted "
            f"(missing {sorted(set(pinned.cells) - live_cells)[:5]}, "
            f"extra {sorted(live_cells - set(pinned.cells))[:5]})"
        )
    digest = _label_digest(items)
    if digest != pinned.label_digest:
        raise _api.CensusAPIError(
            f"{pinned.table} {vintage}: label digest {digest} != pinned "
            f"{pinned.label_digest} (labels reworded; re-verify and re-pin)"
        )
    logger.info(f"{pinned.table} {vintage}: {len(live_cells)} cells + labels verified")


def batch_plan(
    tables: Sequence[PinnedTable],
) -> list[tuple[int, PinnedTable, list[str]]]:
    """``(batch number, table, variables)`` for every request batch, in order."""
    plan: list[tuple[int, PinnedTable, list[str]]] = []
    for pinned in tables:
        for batch in pinned.batches:
            plan.append((len(plan) + 1, pinned, batch))
    return plan


def pull(
    bronze_dir: Path,
    tables: Sequence[PinnedTable],
    *,
    vintages: Sequence[int],
    levels: Sequence[str],
    file_name: Callable[[int, str, int], str],
    force: bool = False,
    verify: bool = True,
) -> None:
    """Fetch every (vintage, level, batch) of ``tables`` as raw API JSON.

    All ``tables`` must share one dataset (detailed or subject) so the batch
    numbering is one sequence per file-name family.
    """
    datasets = {t.dataset for t in tables}
    if len(datasets) != 1:
        raise ValueError(f"one dataset per pull, got {sorted(datasets)}")
    bronze_dir.mkdir(parents=True, exist_ok=True)
    plan = batch_plan(tables)
    for vintage in vintages:
        if verify:
            for pinned in tables:
                verify_table(vintage, pinned)
        dataset = f"{vintage}/{tables[0].dataset}"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            for batch_no, _pinned, batch in plan:
                get_vars = ("NAME", *batch)
                _api.download_json_if_missing(
                    bronze_dir / file_name(vintage, level, batch_no),
                    lambda d=dataset, g=get_vars, f=for_clause, i=in_clauses: (
                        _api.fetch(d, g, f, i)
                    ),
                    force=force,
                )


def provenance_notes(tables: Sequence[PinnedTable], file_pattern: str) -> list[str]:
    """One note line mapping each batch number to its table and cell range."""
    lines = []
    for batch_no, pinned, batch in batch_plan(tables):
        lines.append(
            f"{file_pattern.format(b=batch_no)}: {pinned.table} "
            f"{batch[0]}..{batch[-1]} ({len(batch)} variables + NAME)"
        )
    return lines
