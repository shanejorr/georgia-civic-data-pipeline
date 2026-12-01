"""Shared bronze readers for immigration files the shared reader cannot open.

``src.utils.readers.read_bronze_file`` reads CSV / XLS / XLSX, and an XLSX only
through its FIRST sheet with row 0 as the header. Two kinds of immigration
bronze need more than that, and this module reads them one way for the whole
domain:

- **PDF reports with a real text layer** (USCIS Active DACA Recipients, the
  DHS OHSS undocumented-population reports): :func:`pdf_layout_lines` returns
  ``pdftotext -layout`` lines. ``-layout`` keeps a printed table row on one
  line (side-by-side label/count pairs included), which is what the
  table-scoped line scanners in the transforms rely on. ``pdftotext`` comes
  from poppler-utils, a system package; call :func:`require_pdftotext` once at
  the top of ``main()`` so a missing binary fails before any file is read.
- **Workbooks whose table is not the first sheet, or not at row 0**
  (USCIS's era-5 DACA workbooks, the MPI and CMS estimate workbooks):
  :func:`xlsx_sheet_grid` (the one sheet a predicate selects) and
  :func:`xlsx_sheet_grids` (every selected sheet) read whole sheets headerless
  and all-string, so no header guess or dtype inference can drop or coerce a
  cell. Empty cells are ``None``.

Read-loss accounting: a whole-sheet all-string read keeps every row, so raw ==
parsed by construction; a PDF has no row structure, so a transform proves
completeness another way (DACA pins every value it reads). Say which applies
on the manifest.
"""

from __future__ import annotations

import shutil
import subprocess
from collections.abc import Callable
from pathlib import Path

import fastexcel

PDFTOTEXT = "pdftotext"
PDFTOTEXT_TIMEOUT_S = 120

Grid = list[list[str | None]]


def require_pdftotext() -> None:
    """Fail fast when poppler's ``pdftotext`` is not on PATH."""
    if shutil.which(PDFTOTEXT) is None:
        raise RuntimeError("pdftotext (poppler-utils) is required to read the PDFs")


def pdf_layout_lines(path: Path, *, timeout: int = PDFTOTEXT_TIMEOUT_S) -> list[str]:
    """The PDF's text as ``pdftotext -layout -nopgbrk`` lines.

    ``-nopgbrk`` drops the form feed between pages, so a table that runs onto
    the next page reads as one block of lines. Raises
    ``subprocess.CalledProcessError`` on an unreadable PDF.
    """
    proc = subprocess.run(
        [PDFTOTEXT, "-layout", "-nopgbrk", str(path), "-"],
        capture_output=True,
        text=True,
        check=True,
        timeout=timeout,
    )
    return proc.stdout.splitlines()


def _sheet_grid(workbook: fastexcel.ExcelReader, name: str) -> Grid:
    """One whole sheet, headerless and all-string."""
    df = workbook.load_sheet(name, header_row=None, dtypes="string").to_polars()
    return [list(row) for row in df.iter_rows()]


def xlsx_sheet_grids(
    path: Path, select: Callable[[str], bool] | None = None
) -> dict[str, Grid]:
    """Every sheet ``select`` accepts (all sheets by default), in workbook order."""
    workbook = fastexcel.read_excel(str(path))
    return {
        name: _sheet_grid(workbook, name)
        for name in workbook.sheet_names
        if select is None or select(name)
    }


def xlsx_sheet_grid(path: Path, select: Callable[[str], bool]) -> tuple[str, Grid]:
    """The ONE sheet ``select`` accepts, as ``(sheet name, grid)``.

    Select by a stable part of the name (a suffix, a table number), never by a
    token the publisher rewrites between releases. Raises ``ValueError``
    unless exactly one sheet matches, so a renamed or added sheet stops the
    run instead of being skipped or read twice.
    """
    workbook = fastexcel.read_excel(str(path))
    names = [name for name in workbook.sheet_names if select(name)]
    if len(names) != 1:
        raise ValueError(
            f"{path.name}: expected exactly one matching sheet, got {names} "
            f"(sheets: {workbook.sheet_names})"
        )
    return names[0], _sheet_grid(workbook, names[0])
