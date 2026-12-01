"""Tests for the immigration domain's shared bronze readers (immigration/_readers.py).

`daca_recipients` reads its PDFs and its era-5 workbooks through these, so each
rule (whole headerless all-string sheets, exactly-one sheet selection,
`pdftotext -layout` lines, the poppler guard) is pinned here against small
hand-built fixtures - never against gitignored bronze.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import xlsxwriter

from src.etl.immigration import _readers as rd

# =============================================================================
# Workbooks
# =============================================================================


@pytest.fixture
def workbook(tmp_path: Path) -> Path:
    """Three sheets; the table of interest is neither first nor at row 0."""
    path = tmp_path / "daca_like.xlsx"
    wb = xlsxwriter.Workbook(str(path))
    exp = wb.add_worksheet("Expiration")
    exp.write_row(0, 0, ["Month of Current DACA Expiration", "Count"])
    state = wb.add_worksheet("Demographics - FY23 State")
    state.write(0, 0, "Count of Active DACA Recipients")
    state.write(1, 0, "By State or Territory")
    # Row 2 left blank on purpose; numbers stored as numbers.
    state.write_row(3, 0, ["Georgia", 14070, "Texas", 81450])
    state.write_row(4, 0, ["TOTAL 1", None, None, 436350])
    country = wb.add_worksheet("Demographics_FY26_Country")
    country.write_row(0, 0, ["Georgia", 10])
    wb.close()
    return path


def _is_state(name: str) -> bool:
    return name.strip().lower().endswith("state")


class TestXlsxSheetGrid:
    def test_selects_the_one_matching_sheet(self, workbook: Path) -> None:
        name, grid = rd.xlsx_sheet_grid(workbook, _is_state)
        assert name == "Demographics - FY23 State"
        # Headerless: the title row is row 0, not a header.
        assert grid[0][0] == "Count of Active DACA Recipients"

    def test_all_string_and_none_for_empty(self, workbook: Path) -> None:
        _, grid = rd.xlsx_sheet_grid(workbook, _is_state)
        georgia = next(row for row in grid if row[0] == "Georgia")
        assert georgia[1] == "14070"  # a number cell arrives as a string
        assert all(v is None or isinstance(v, str) for row in grid for v in row)
        total = next(row for row in grid if row[0] == "TOTAL 1")
        assert total[1] is None and total[3] == "436350"

    def test_keeps_blank_rows(self, workbook: Path) -> None:
        # Whole-sheet read: raw == parsed, the blank row 2 included.
        _, grid = rd.xlsx_sheet_grid(workbook, _is_state)
        assert len(grid) == 5
        assert all(v is None for v in grid[2])

    def test_no_match_raises(self, workbook: Path) -> None:
        with pytest.raises(ValueError, match="exactly one matching sheet"):
            rd.xlsx_sheet_grid(workbook, lambda n: n.endswith("Age"))

    def test_two_matches_raise(self, workbook: Path) -> None:
        with pytest.raises(ValueError, match="exactly one matching sheet"):
            rd.xlsx_sheet_grid(workbook, lambda n: n.startswith("Demographics"))


class TestXlsxSheetGrids:
    def test_every_sheet_in_workbook_order(self, workbook: Path) -> None:
        grids = rd.xlsx_sheet_grids(workbook)
        assert list(grids) == [
            "Expiration",
            "Demographics - FY23 State",
            "Demographics_FY26_Country",
        ]
        assert grids["Demographics_FY26_Country"] == [["Georgia", "10"]]

    def test_select_filters(self, workbook: Path) -> None:
        grids = rd.xlsx_sheet_grids(workbook, _is_state)
        assert list(grids) == ["Demographics - FY23 State"]


# =============================================================================
# PDFs
# =============================================================================


def _minimal_pdf(lines: list[str]) -> bytes:
    """A one-page PDF with a real text layer, xref offsets computed exactly."""
    ops = ["BT", "/F1 12 Tf", "14 TL", "72 720 Td"]
    for line in lines:
        ops += [f"({line}) Tj", "T*"]
    ops.append("ET")
    stream = "\n".join(ops).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % i + body + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)
    out += b"".join(b"%010d 00000 n \n" % off for off in offsets)
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\n" % (len(objects) + 1)
    out += b"startxref\n%d\n%%%%EOF\n" % xref
    return bytes(out)


needs_pdftotext = pytest.mark.skipif(
    shutil.which(rd.PDFTOTEXT) is None, reason="pdftotext (poppler) not installed"
)


class TestPdfLayoutLines:
    @needs_pdftotext
    def test_reads_the_text_layer_line_by_line(self, tmp_path: Path) -> None:
        path = tmp_path / "report.pdf"
        path.write_bytes(
            _minimal_pdf(["As of June 30, 2026", "Georgia 14,070", "TOTAL 1 436,350"])
        )
        lines = [ln.strip() for ln in rd.pdf_layout_lines(path) if ln.strip()]
        assert lines == ["As of June 30, 2026", "Georgia 14,070", "TOTAL 1 436,350"]

    @needs_pdftotext
    def test_unreadable_pdf_raises(self, tmp_path: Path) -> None:
        path = tmp_path / "broken.pdf"
        path.write_bytes(b"not a pdf")
        with pytest.raises(Exception):  # noqa: B017 - poppler's exit code varies
            rd.pdf_layout_lines(path)


class TestRequirePdftotext:
    def test_missing_binary_raises(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(rd.shutil, "which", lambda _name: None)
        with pytest.raises(RuntimeError, match="pdftotext"):
            rd.require_pdftotext()

    def test_present_binary_passes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(rd.shutil, "which", lambda name: f"/usr/bin/{name}")
        rd.require_pdftotext()
