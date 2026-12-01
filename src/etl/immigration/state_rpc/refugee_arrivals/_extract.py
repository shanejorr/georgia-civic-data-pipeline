"""Bronze readers for the RPC "Arrivals by State and Nationality" reports.

Private helper of `transform.py` (kept in its own module because the topic
needs three readers for one table: Excel sheets, Tableau PDF text layers and
OCR of image / Type 3 font PDFs). Every reader returns the same `Report`:
the report's period, its column header and its printed rows (state,
nationality, month cells, `Grand Total` cell), each row verified against its
own month cells. Mapping labels to the gold vocabulary, the Georgia gates and
the gold grid live in `transform.py`.

Layouts (bronze-data-structure.md, "Eras"):

- X1 / X2 (FY2012-FY2020, Excel): column A state (on the state's total row
  only), column B nationality, column C `FY 20xx`, column D cumulative total.
- P1 / P3 / P4 (FY2021, FY2023, FY2025, FY2026 YTD): Tableau PDFs whose text
  layer is read positionally. Tableau draws the crosstab as one canvas and
  overlays each page's header and footer on it, so the text layer holds
  invisible copies of the neighbouring page's rows ABOVE the column header and
  BELOW the first footer line. Only the band between the two is read, and rows
  are de-duplicated on (state, nationality, values) as a second guard.
- P1-image / P2 (FY2022 page images, FY2024 Type 3 fonts with no Unicode
  map): no usable text layer, so pages are rendered at 300 dpi and read with
  tesseract (`--psm 6`, TSV word boxes). Only the pages up to the end of the
  target state's block are read (states are alphabetical; the block ends at
  the next state's `Total` row, found at run time). Every row must reconcile
  (its month cells sum to its `Grand Total`); a row that does not is re-read
  cell by cell with digit-only OCR, and stays `doubtful` unless exactly one
  reading reconciles.
"""

from __future__ import annotations

import csv
import hashlib
import io
import itertools
import json
import logging
import os
import re
import subprocess
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from statistics import median

import pdfplumber
import polars as pl
from PIL import Image, ImageOps

from src.utils.readers import read_bronze_file
from src.utils.transformers import detect_era_by_columns

logger = logging.getLogger(__name__)

# =============================================================================
# Shared vocabulary of the report layout
# =============================================================================

# Fiscal-year month columns in printed order. A report prints only the months
# with at least one arrival nationally (FY2026 has no `Oct`), so the set is
# always read from the header, never assumed.
MONTHS: tuple[str, ...] = (
    "Oct",
    "Nov",
    "Dec",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
)
TOTAL = "Total"  # the `Grand Total` column, and the state-total row label
NATIONAL = "Grand Total"  # the national row's label (state column)
NUM_RE = re.compile(r"^\d{1,3}(?:,\d{3})*$")
MONTH_NAMES = {
    m: i
    for i, m in enumerate(
        "january february march april may june july august september october "
        "november december".split(),
        start=1,
    )
}
# "October 1, 2020 through September 30, 2021" (PDF titles, FY2015+ Excel);
# "Fiscal Year 2012 as of September 30, 2012" (FY2012-FY2014 Excel).
PERIOD_RE = re.compile(
    r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})\s+through\s+([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})"
)
AS_OF_TITLE_RE = re.compile(
    r"Fiscal Year\s+(\d{4})\s+as of\s+([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})"
)
# Footer data-pull stamp: "Data as of 10/5/2021 12:47:17 PM". FY2026's font
# draws the time's colons with a private-use glyph (U+E353), so the time is
# any non-space run, and its separators are normalized to ':'.
DATA_AS_OF_RE = re.compile(
    r"Data\s+as\s+of\s+(\d{1,2}/\d{1,2}/\d{4})\s+(\S+)\s*([AP]M)"
)

# Excel eras by the sub-header row (the row that names `Nationality`): FY2020
# alone labels column D `Cumulative Total` on one row. Most specific first.
EXCEL_ERA_SIGNATURES: dict[str, list[str]] = {
    "X2": ["Nationality", "Cumulative Total"],
    "X1": ["Nationality", "Total"],
}
# PDF eras by the state column's header and the reading route (text layer or
# OCR). The header names the state concept: affiliate state (FY2021-FY2023)
# or actual destination state (FY2024+; FY2025 truncates it).
PDF_ERAS: dict[tuple[str, str], str] = {
    ("text", "Affiliate State Name"): "P1",
    ("ocr", "Affiliate State Name"): "P1-image",
    ("ocr", "Actual Destination State Name"): "P2",
    ("text", "Actual Destin.."): "P3",
    ("text", "Actual Destination State Name"): "P4",
}


def _to_int(text: str) -> int:
    return int(text.replace(",", ""))


def _parse_date(month: str, day: str, year: str) -> date:
    return date(int(year), MONTH_NAMES[month.lower()], int(day))


def _clean(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


# =============================================================================
# The common result
# =============================================================================


@dataclass
class Row:
    """One printed row: a nationality, a state `Total`, or the national total.

    `values` holds the month cells and the `Total` (Grand Total) cell that
    were read as numbers; `damaged` holds OCR tokens in the number area that
    are not numbers (column -> raw token). `status` is `read` (reconciles as
    read), `reread` (reconciles after the cell re-read) or `doubtful`.
    """

    state: str
    nationality: str
    values: dict[str, int]
    page: int
    top: float
    bottom: float
    damaged: dict[str, str] = field(default_factory=dict)
    status: str = "read"
    reread: dict | None = None

    @property
    def kind(self) -> str:
        if self.state == NATIONAL and not self.nationality:
            return "national"
        return "state_total" if self.nationality == TOTAL else "nationality"

    @property
    def total(self) -> int | None:
        return self.values.get(TOTAL)

    def month_sum(self) -> int:
        return sum(v for k, v in self.values.items() if k != TOTAL)

    def reconciles(self) -> bool:
        """PDF rows: the month cells were all read and sum to the total."""
        return (
            not self.damaged
            and self.total is not None
            and self.month_sum() == self.total
        )


@dataclass
class Report:
    """What one bronze report contributes: its period and its printed rows."""

    path: Path
    era: str
    route: str  # excel | text | ocr
    fiscal_year: int
    period_start: date
    period_end: date
    header: list[str]
    month_columns: list[str]
    rows: list[Row]
    data_as_of: str | None = None
    complete: bool = True  # False when only some pages were read (OCR)
    pages_read: list[int] = field(default_factory=list)
    page_count: int | None = None
    stats: dict = field(default_factory=dict)

    @property
    def is_partial_year(self) -> bool:
        return self.period_end < date(self.fiscal_year, 9, 30)


def _fiscal_period(text: str, where: str) -> tuple[int, date, date]:
    """Fiscal year and data window from a report title."""
    if m := PERIOD_RE.search(text):
        start = _parse_date(*m.group(1, 2, 3))
        end = _parse_date(*m.group(4, 5, 6))
    elif m := AS_OF_TITLE_RE.search(text):
        fy = int(m.group(1))
        start, end = date(fy - 1, 10, 1), _parse_date(*m.group(2, 3, 4))
    else:
        raise ValueError(f"{where}: no fiscal-year period in the title")
    # FY N runs October 1 of N-1 to September 30 of N.
    if (start.month, start.day) != (10, 1) or not (
        start < end <= date(start.year + 1, 9, 30)
    ):
        raise ValueError(f"{where}: {start} - {end} is not a fiscal-year window")
    return start.year + 1, start, end


def _data_as_of(text: str) -> str | None:
    """The footer's data-pull stamp, as printed (`M/D/YYYY h:mm:ss AM`)."""
    m = DATA_AS_OF_RE.search(text)
    if m is None:
        return None
    clock = re.sub(r"[^\d]", ":", m.group(2))
    return f"{m.group(1)} {clock} {m.group(3)}"


# =============================================================================
# Row assembly (shared by the two PDF routes)
# =============================================================================


@dataclass
class Line:
    """One printed line, split into the state and nationality columns."""

    page: int
    top: float
    bottom: float
    state: str
    nationality: str
    values: dict[str, int]
    damaged: dict[str, str] = field(default_factory=dict)

    @property
    def has_numbers(self) -> bool:
        return bool(self.values or self.damaged)


def assemble_rows(lines: list[Line], stats: dict) -> list[Row]:
    """Carry the state forward and join labels to numbers across page breaks.

    Four line shapes besides a complete row, all seen in the bronze:

    - state label only (FY2025 `District of` / `Columbia`): the wrapped tail
      of a state name. The state keeps the label of its first line (the one
      used on every repeat of the row), so the tail is recorded and skipped.
    - nationality label only: printed at the foot of a page with its numbers
      on the next one. Either the next line repeats the label with its
      numbers (FY2021, FY2023: the continuation page reprints the row), and
      the label-only copy is dropped, or the next line has numbers and no
      label, and the label is attached to them.
    - numbers only, with no label pending: an error (a band filter failure).
    """
    rows: list[Row] = []
    state = ""
    pending: Line | None = None
    for ln in lines:
        if ln.state and not ln.nationality and not ln.has_numbers:
            stats.setdefault("state_label_tails", []).append(
                f"page {ln.page}: {ln.state!r} (tail of {state!r})"
            )
            continue
        if ln.state:
            state = ln.state
        if ln.nationality and not ln.has_numbers:
            if pending is not None:
                raise ValueError(
                    f"page {ln.page}: two label-only lines in a row "
                    f"({pending.nationality!r}, {ln.nationality!r})"
                )
            pending = ln
            continue
        if pending is not None:
            where = f"{pending.nationality!r} (page {pending.page})"
            if ln.nationality == pending.nationality:
                note = f"{where}: label repeated with its numbers on page {ln.page}"
            elif not ln.nationality and not ln.state:
                ln.nationality = pending.nationality
                note = f"{where}: numbers on page {ln.page} attached"
            else:
                raise ValueError(
                    f"{where}: label with no numbers, followed by "
                    f"{ln.state!r}/{ln.nationality!r} on page {ln.page}"
                )
            stats.setdefault("split_rows_joined", []).append(note)
            pending = None
        if not ln.nationality and not ln.state:
            raise ValueError(f"page {ln.page}: numbers with no label ({ln.values})")
        rows.append(
            Row(
                state=state,
                nationality=ln.nationality,
                values=dict(ln.values),
                page=ln.page,
                top=ln.top,
                bottom=ln.bottom,
                damaged=dict(ln.damaged),
            )
        )
    if pending is not None:
        raise ValueError(f"label {pending.nationality!r} never got its numbers")
    return rows


def drop_repeated_rows(rows: list[Row], stats: dict) -> list[Row]:
    """De-duplicate on (state, nationality, values); a conflict is an error.

    A crosstab has one row per (state, nationality), so a second row with the
    same key is a page-break repeat and must carry identical values.
    """
    seen: dict[tuple[str, str], Row] = {}
    kept: list[Row] = []
    dropped: list[str] = []
    for row in rows:
        key = (row.state, row.nationality)
        if key in seen:
            first = seen[key]
            if first.values != row.values:
                raise ValueError(
                    f"{key}: page {first.page} {first.values} vs page "
                    f"{row.page} {row.values} - not a page-break repeat"
                )
            dropped.append(f"{row.state}/{row.nationality} (page {row.page})")
            continue
        seen[key] = row
        kept.append(row)
    stats["page_break_duplicates_dropped"] = len(dropped)
    if dropped:
        stats["page_break_duplicates"] = dropped
    return kept


def check_reconciliation(report: Report) -> dict:
    """Every row's months sum to its total; state and national totals add up.

    Hard failures: a text layer or a spreadsheet cannot misread a digit, so
    any residual means the reader mis-assigned a row. Returns the facts for
    the manifest.
    """
    name = report.path.name
    rows = report.rows
    bad = [r for r in rows if report.route != "excel" and not r.reconciles()]
    if bad:
        raise ValueError(
            f"{name}: {len(bad)} row(s) whose months do not sum to their "
            f"total, e.g. {[(r.state, r.nationality, r.values) for r in bad[:3]]}"
        )
    national = [r for r in rows if r.kind == "national"]
    if len(national) != 1:
        raise ValueError(
            f"{name}: expected one national total row, got {len(national)}"
        )
    grand = national[0].total
    by_state: dict[str, int] = {}
    state_totals: dict[str, int] = {}
    for r in rows:
        if r.kind == "nationality":
            by_state[r.state] = by_state.get(r.state, 0) + (r.total or 0)
        elif r.kind == "state_total":
            state_totals[r.state] = r.total
    if state_totals:
        mismatched = {
            s: (t, by_state.get(s))
            for s, t in state_totals.items()
            if by_state.get(s) != t
        }
        if mismatched or set(by_state) != set(state_totals):
            raise ValueError(f"{name}: state total != sum of its rows: {mismatched}")
        if sum(state_totals.values()) != grand:
            raise ValueError(
                f"{name}: state totals sum to {sum(state_totals.values())}, "
                f"national total {grand}"
            )
    if sum(by_state.values()) != grand:
        raise ValueError(
            f"{name}: nationality rows sum to {sum(by_state.values())}, "
            f"national total {grand}"
        )
    return {
        "national_total": grand,
        "states": len(by_state),
        "state_total_rows": len(state_totals),
        "nationality_rows": sum(1 for r in rows if r.kind == "nationality"),
        "reconciled": (
            "every state total = sum of its nationality rows; state totals and "
            "nationality rows each sum to the national total"
            if state_totals
            else "no state total rows in this report; nationality rows sum to "
            "the national total"
        ),
    }


# =============================================================================
# Excel (eras X1, X2)
# =============================================================================


def read_excel_report(path: Path) -> tuple[Report, dict]:
    """One year-end workbook: every state's total row and nationality rows.

    Header rows are found by content (`Placement State` in column A, then the
    row that names `Nationality` in column B), not by position: FY2020 moves
    them two rows down. A row with column A filled is a state total, one with
    column B filled is a nationality row of the last state; the national
    `Total` row ends the table.
    """
    df, loss = read_bronze_file(path, return_loss=True)
    rows = [
        tuple(_clean(v) if v is not None else "" for v in r) for r in df.iter_rows()
    ]
    if df.width < 4:
        raise ValueError(f"{path.name}: expected 4 columns, got {df.width}")
    top = next((i for i, r in enumerate(rows) if r[0] == "Placement State"), None)
    sub = next((i for i, r in enumerate(rows) if r[1] == "Nationality"), None)
    if top is None or sub is None or sub < top:
        raise ValueError(f"{path.name}: no 'Placement State' / 'Nationality' header")
    subheader = list(rows[sub][:4])
    era = detect_era_by_columns(
        pl.DataFrame({c: [] for c in subheader if c}), EXCEL_ERA_SIGNATURES
    )
    if era is None:
        raise ValueError(f"{path.name}: unknown sub-header {subheader}")
    title = " ".join(r[0] for r in rows[:top] if r[0])
    fiscal_year, start, end = _fiscal_period(title, path.name)
    if subheader[2] != f"FY {fiscal_year}":
        raise ValueError(
            f"{path.name}: value column {subheader[2]!r}, title FY{fiscal_year}"
        )

    out: list[Row] = []
    state = ""
    blank = 0
    for i, (a, b, c, d) in enumerate(r[:4] for r in rows[sub + 1 :]):
        line = sub + 2 + i  # 1-based sheet row, for messages
        if not a and not b:
            if c or d:
                raise ValueError(f"{path.name} row {line}: values with no label")
            blank += 1
            continue
        if a and b:
            raise ValueError(f"{path.name} row {line}: both label columns filled")
        # Year-end files carry the fiscal year's value twice (C = FY, D =
        # cumulative); they are identical in every file, and must be. The
        # cast is strict on purpose: RPC suppresses nothing, so a non-numeric
        # cell is a layout change, not a withheld value.
        fy_value, cumulative = float(c), float(d)
        if fy_value != cumulative or not fy_value.is_integer():
            raise ValueError(f"{path.name} row {line}: FY {c!r} vs cumulative {d!r}")
        value = {TOTAL: int(fy_value)}
        if a == TOTAL:
            out.append(Row(NATIONAL, "", value, page=1, top=line, bottom=line))
            break
        if a:
            state = a
            out.append(Row(state, TOTAL, value, page=1, top=line, bottom=line))
        else:
            out.append(Row(state, b, value, page=1, top=line, bottom=line))
    else:
        raise ValueError(f"{path.name}: no national 'Total' row")

    report = Report(
        path=path,
        era=era,
        route="excel",
        fiscal_year=fiscal_year,
        period_start=start,
        period_end=end,
        header=["Placement State", *subheader[1:]],
        month_columns=[],
        rows=out,
        stats={"blank_rows_skipped": blank},
    )
    return report, loss


# =============================================================================
# Tableau PDFs with a text layer (eras P1, P3, P4)
# =============================================================================

WORD_OPTIONS = {
    "x_tolerance": 1.5,
    "y_tolerance": 3,
    "extra_attrs": ["fontname", "size"],
}
FOOTER_FONTS = ("Tahoma", "TableauLight")


def _cluster(words: list[dict], tol: float, key: str = "top") -> list[list[dict]]:
    """Words grouped into lines by vertical position, each line left to right."""
    lines: list[list[dict]] = []
    anchor = None
    for w in sorted(words, key=lambda w: w[key]):
        if anchor is not None and w[key] - anchor <= tol:
            lines[-1].append(w)
        else:
            lines.append([w])
            anchor = w[key]
    return [sorted(ln, key=lambda w: w["x0"]) for ln in lines]


@dataclass
class Layout:
    """Where one page's table sits: header, columns, label split, footer."""

    header_top: float
    footer_top: float
    columns: list[tuple[str, float]]  # (month or Total, x centre)
    split_x: float  # state column left of it, nationality column right of it
    spacing: float
    state_header: str = ""

    @property
    def months(self) -> list[str]:
        return [c for c, _ in self.columns if c != TOTAL]

    def column_of(self, centre: float, where: str) -> str:
        name, x = min(self.columns, key=lambda c: abs(c[1] - centre))
        if abs(x - centre) > 0.6 * self.spacing:
            raise ValueError(f"{where}: number at x={centre:.0f} is under no column")
        return name


def _header_columns(line: list[dict], centre, where: str) -> list[tuple[str, float]]:
    """Month columns and the Grand Total column from the header line."""
    months = [(w["text"], centre(w)) for w in line if w["text"] in MONTHS]
    names = [m for m, _ in months]
    if names != [m for m in MONTHS if m in names] or len(set(names)) != len(names):
        raise ValueError(f"{where}: month header out of fiscal order: {names}")
    totals = [w for w in line if w["text"] == TOTAL and centre(w) > months[-1][1]]
    if len(totals) != 1:
        raise ValueError(f"{where}: no Grand Total column header")
    return [*months, (TOTAL, centre(totals[0]))]


def _pa_x(page, nat_word: dict) -> float:
    """x of the header's `PA` (of `PA Nationality`): the nationality column.

    Read from the character stream (the header's characters are drawn
    together), because the text layer can merge `PA` into a neighbour
    (`Destin..PA` in FY2025) or interleave it with an invisible row.
    """
    chars = page.chars
    found = [
        c["x0"]
        for c, d in zip(chars, chars[1:], strict=False)
        if c["text"] == "P"
        and d["text"] == "A"
        and abs(c["top"] - nat_word["top"]) < 2
        and nat_word["x0"] - 4 * c["size"] < c["x0"] < nat_word["x0"]
    ]
    if not found:
        raise ValueError("no 'PA' before the Nationality header")
    return max(found)


def _text_layout(page, words: list[dict], page_no: int) -> Layout:
    where = f"page {page_no}"
    lines = _cluster(words, 3.0)
    header = next(
        (
            ln
            for ln in lines
            if any(w["text"].endswith("Nationality") for w in ln)
            and sum(w["text"] in MONTHS for w in ln) >= 3
        ),
        None,
    )
    if header is None:
        raise ValueError(f"{where}: no column header")
    header_top = min(w["top"] for w in header)
    columns = _header_columns(header, lambda w: (w["x0"] + w["x1"]) / 2, where)
    nat = next(w for w in header if w["text"].endswith("Nationality"))
    split_x = _pa_x(page, nat) - 1.0
    # The footer starts at the Doe v. Trump note ("Based on ...") or at the
    # first footer-font word, whichever is higher.
    footer = [
        min(w["top"] for w in ln)
        for ln in lines
        if min(w["top"] for w in ln) > header_top
        and (
            any(
                a["text"] == "Based" and b["text"] == "on"
                for a, b in zip(ln, ln[1:], strict=False)
            )
            or any(f in w["fontname"] for w in ln for f in FOOTER_FONTS)
        )
    ]
    if not footer:
        raise ValueError(f"{where}: no footer")
    spacing = min(b - a for (_, a), (_, b) in zip(columns, columns[1:], strict=False))
    # FY2025's text layer fuses the truncated state header with `PA`
    # (`Destin..PA`); the state header never ends in `PA` otherwise.
    state_header = re.sub(
        r"\s*PA$", "", " ".join(w["text"] for w in header if w["x0"] < split_x)
    )
    return Layout(header_top, min(footer), columns, split_x, spacing, state_header)


def _row_pitch(words: list[dict], layout: Layout) -> float:
    """Typical distance between rows: tops of nationality-column labels."""
    tops = sorted(
        {
            round(w["top"], 1)
            for w in words
            if abs(w["x0"] - layout.split_x - 1.0) < 1.5 and not NUM_RE.match(w["text"])
        }
    )
    gaps = [b - a for a, b in zip(tops, tops[1:], strict=False) if b - a > 1.5]
    return median(gaps) if gaps else 10.0


def _text_lines(page, words: list[dict], page_no: int) -> tuple[list[Line], Layout]:
    """The in-band lines of one page, split into state / nationality / cells."""
    layout = _text_layout(page, words, page_no)
    band = [
        w for w in words if layout.header_top + 3.0 < w["top"] < layout.footer_top - 1.0
    ]
    # A row's label and its numbers can sit up to ~3 pt apart (FY2026), while
    # a wrapped state name sits ~6 pt below its first line (FY2025, pitch
    # 9.5 pt): the line tolerance scales with the row pitch to keep both.
    tol = max(3.0, 0.3 * _row_pitch(band, layout))
    lines = []
    for ln in _cluster(band, tol):
        state, nat, values = [], [], {}
        for w in ln:
            if NUM_RE.match(w["text"]):
                col = layout.column_of((w["x0"] + w["x1"]) / 2, f"page {page_no}")
                if col in values:
                    raise ValueError(f"page {page_no}: two numbers under {col}")
                values[col] = _to_int(w["text"])
            elif w["x0"] < layout.split_x:
                state.append(w["text"])
            else:
                nat.append(w["text"])
        lines.append(
            Line(
                page=page_no,
                top=min(w["top"] for w in ln),
                bottom=max(w["bottom"] for w in ln),
                state=" ".join(state),
                nationality=" ".join(nat),
                values=values,
            )
        )
    return lines, layout


def _no_text_layer(page, words: list[dict]) -> bool:
    """A page whose text layer cannot carry the table: no text, or glyph codes.

    True for the FY2022 page images (no characters) and the FY2024 Type 3
    fonts (`(cid:28)`-style glyph codes). A page whose text DOES spell
    `Nationality` is never routed to OCR: if its header cannot be parsed the
    layout changed, and the reader raises instead.
    """
    return not any("Nationality" in w["text"] for w in words) and (
        not page.chars or all("(cid:" in w["text"] for w in words[:20])
    )


def read_text_pdf(path: Path) -> Report | None:
    """Every page of a Tableau PDF, band-filtered, assembled and de-duplicated.

    Returns None when a page has no usable text layer (`_no_text_layer`);
    the caller then reads the file by OCR and records why.
    """
    stats: dict = {}
    lines: list[Line] = []
    layouts: dict[int, Layout] = {}
    with pdfplumber.open(path) as pdf:
        page_count = len(pdf.pages)
        first_words = pdf.pages[0].extract_words(**WORD_OPTIONS)
        for page_no, page in enumerate(pdf.pages, start=1):
            words = page.extract_words(**WORD_OPTIONS)
            if _no_text_layer(page, words):
                logger.info("%s page %d: no usable text layer", path.name, page_no)
                return None
            page_lines, layouts[page_no] = _text_lines(page, words, page_no)
            if layouts[page_no].months != layouts[1].months:
                raise ValueError(f"{path.name} page {page_no}: month columns changed")
            lines.extend(page_lines)
    # Page 1 holds the title above the header (the canvas starts there, so no
    # invisible rows sit above it). FY2026's state-column header spans two
    # lines ("Actual Destination" / "State Name"), so the line just above the
    # header contributes its state-column words.
    first = layouts[1]
    title = " ".join(w["text"] for w in first_words if w["top"] < first.header_top - 3)
    above = sorted(
        (
            w
            for w in first_words
            if first.header_top - 15 < w["top"] < first.header_top - 3
            and w["x1"] < first.split_x
        ),
        key=lambda w: w["x0"],
    )
    state_header = " ".join([*(w["text"] for w in above), first.state_header])
    fiscal_year, start, end = _fiscal_period(title, path.name)
    footer_text = " ".join(w["text"] for w in first_words)
    rows = drop_repeated_rows(assemble_rows(lines, stats), stats)
    era = PDF_ERAS.get(("text", state_header))
    if era is None:
        raise ValueError(f"{path.name}: unknown state header {state_header!r}")
    return Report(
        path=path,
        era=era,
        route="text",
        fiscal_year=fiscal_year,
        period_start=start,
        period_end=end,
        header=[state_header, "PA Nationality", *first.months, "Grand Total"],
        month_columns=first.months,
        rows=rows,
        data_as_of=_data_as_of(footer_text),
        pages_read=list(range(1, page_count + 1)),
        page_count=page_count,
        stats=stats,
    )


# =============================================================================
# OCR (eras P1-image, P2)
# =============================================================================

OCR_DPI = 300
# Cell re-read variants, tried in order: (tesseract page-segmentation mode,
# upscale factor). psm 7 = one text line; psm 8 = one word. A whitelist of
# digits and the thousands comma keeps a damaged glyph from reading as `S`,
# `&` or `=`.
REREAD_VARIANTS: tuple[tuple[int, int], ...] = ((7, 2), (7, 1), (8, 2), (7, 3))
MAX_COMBINATIONS = 4096


def tesseract_version() -> str:
    out = subprocess.run(
        ["tesseract", "--version"], capture_output=True, text=True, check=True
    ).stdout
    return out.split()[1]


class OcrCache:
    """Rendered pages, page OCR and cell OCR for one bronze PDF, on disk.

    Keyed by the file's SHA-256, the page, the dpi and the tesseract
    version, so a changed bronze file or OCR engine never reuses a stale
    reading. The cache holds derived images and text only - never bronze.
    """

    def __init__(self, root: Path, pdf: Path, dpi: int = OCR_DPI) -> None:
        self.pdf = pdf
        self.dpi = dpi
        self.sha256 = hashlib.sha256(pdf.read_bytes()).hexdigest()
        self.version = tesseract_version()
        self.dir = root / self.sha256
        self.dir.mkdir(parents=True, exist_ok=True)
        self.hits = 0
        self.misses = 0
        self._cells: dict[int, dict[str, str]] = {}

    def _stem(self, page: int) -> str:
        return f"p{page:03d}_{self.dpi}dpi"

    def png(self, page: int) -> Path:
        path = self.dir / f"{self._stem(page)}.png"
        if not path.exists():
            self.misses += 1
            subprocess.run(
                [
                    "pdftoppm",
                    "-r",
                    str(self.dpi),
                    "-gray",
                    "-png",
                    "-singlefile",
                    "-f",
                    str(page),
                    "-l",
                    str(page),
                    str(self.pdf),
                    str(path.with_suffix("")),
                ],
                check=True,
                capture_output=True,
                timeout=300,
            )
        else:
            self.hits += 1
        return path

    def page_tsv(self, page: int) -> str:
        path = self.dir / f"{self._stem(page)}_tess{self.version}_psm6.tsv"
        if not path.exists():
            self.misses += 1
            out = subprocess.run(
                ["tesseract", str(self.png(page)), "stdout", "--psm", "6", "tsv"],
                check=True,
                capture_output=True,
                text=True,
                timeout=300,
            ).stdout
            path.write_text(out)
            return out
        self.hits += 1
        return path.read_text()

    def _cell_path(self, page: int) -> Path:
        return self.dir / f"{self._stem(page)}_tess{self.version}_cells.json"

    def cell(self, page: int, box: tuple[int, int, int, int], variant) -> str:
        """Digit-only OCR of one cell crop (cached per page)."""
        cells = self._cells.get(page)
        if cells is None:
            path = self._cell_path(page)
            cells = json.loads(path.read_text()) if path.exists() else {}
            self._cells[page] = cells
        key = f"{box}|psm{variant[0]}|x{variant[1]}"
        if key in cells:
            self.hits += 1
            return cells[key]
        self.misses += 1
        psm, scale = variant
        with Image.open(self.png(page)) as img:
            crop = img.crop(box)
        if scale != 1:
            crop = crop.resize((crop.width * scale, crop.height * scale), Image.LANCZOS)
        crop = ImageOps.expand(crop, border=20, fill=255)
        buf = io.BytesIO()
        crop.save(buf, format="PNG")
        text = (
            subprocess.run(
                [
                    "tesseract",
                    "stdin",
                    "stdout",
                    "--psm",
                    str(psm),
                    "-c",
                    "tessedit_char_whitelist=0123456789,",
                ],
                input=buf.getvalue(),
                capture_output=True,
                check=True,
                timeout=60,
            )
            .stdout.decode()
            .strip()
        )
        cells[key] = text
        self._cell_path(page).write_text(json.dumps(cells, indent=0, sort_keys=True))
        return text


def _tsv_lines(tsv: str) -> list[list[dict]]:
    """Tesseract TSV -> lines of words (x0, x1, top, bottom, text)."""
    lines: dict[tuple[int, int, int], list[dict]] = {}
    reader = csv.DictReader(io.StringIO(tsv), delimiter="\t", quoting=csv.QUOTE_NONE)
    for r in reader:
        if r["level"] != "5" or not (r["text"] or "").strip():
            continue
        left, top = int(r["left"]), int(r["top"])
        word = {
            "text": r["text"].strip(),
            "x0": left,
            "x1": left + int(r["width"]),
            "top": top,
            "bottom": top + int(r["height"]),
        }
        key = (int(r["block_num"]), int(r["par_num"]), int(r["line_num"]))
        lines.setdefault(key, []).append(word)
    ordered = sorted(lines.values(), key=lambda ws: min(w["top"] for w in ws))
    return [sorted(ws, key=lambda w: w["x0"]) for ws in ordered]


def _ocr_layout(lines: list[list[dict]], where: str) -> tuple[Layout, int, int]:
    """Header and footer line indexes and the column geometry of an OCR page."""
    idx = next(
        (
            i
            for i, ln in enumerate(lines)
            if any(w["text"].endswith("Nationality") for w in ln)
            and sum(w["text"] in MONTHS for w in ln) >= 3
        ),
        None,
    )
    if idx is None:
        raise ValueError(f"{where}: no column header in the OCR text")
    header = lines[idx]
    columns = _header_columns(header, lambda w: (w["x0"] + w["x1"]) / 2, where)
    pa = [w for w in header if w["text"].startswith("PA")]
    if len(pa) != 1:
        raise ValueError(f"{where}: no 'PA' in the OCR header")
    spacing = min(b - a for (_, a), (_, b) in zip(columns, columns[1:], strict=False))
    split_x = pa[0]["x0"] - 0.1 * spacing
    footer = next(
        (i for i, ln in enumerate(lines) if i > idx and ln[0]["text"] == "Based"),
        None,
    )
    if footer is None:
        raise ValueError(f"{where}: no footer in the OCR text")
    above = lines[idx - 1] if idx else []
    state_header = " ".join(
        w["text"]
        for w in [*above, *header]
        if w["x1"] < split_x and w["text"] != "Grand"
    )
    layout = Layout(
        header_top=min(w["top"] for w in header),
        footer_top=min(w["top"] for w in lines[footer]),
        columns=columns,
        split_x=split_x,
        spacing=spacing,
        state_header=state_header,
    )
    return layout, idx, footer


def _ocr_line(words: list[dict], layout: Layout, page: int) -> Line:
    """Split an OCR line: labels left of the first month column, cells right."""
    num_left = layout.columns[0][1] - 0.6 * layout.spacing
    state, nat, values, damaged = [], [], {}, {}
    for w in words:
        if w["x0"] < num_left:
            (state if w["x1"] < layout.split_x else nat).append(w["text"])
            continue
        col = min(layout.columns, key=lambda c: abs(c[1] - (w["x0"] + w["x1"]) / 2))[0]
        if NUM_RE.match(w["text"]) and col not in values and col not in damaged:
            values[col] = _to_int(w["text"])
        else:
            # Not a number, or a second token under one column: the cell is
            # damaged and must be re-read.
            damaged[col] = (damaged.get(col, "") + " " + w["text"]).strip()
            values.pop(col, None)
    return Line(
        page=page,
        top=min(w["top"] for w in words),
        bottom=max(w["bottom"] for w in words),
        state=" ".join(state),
        nationality=" ".join(nat),
        values=values,
        damaged=damaged,
    )


def _digits(text: str) -> int | None:
    token = text.replace(" ", "").strip(",")
    return _to_int(token) if NUM_RE.match(token) else None


def _reread(row: Row, layout: Layout, cache: OcrCache) -> None:
    """Re-read a row that does not reconcile; accept only a unique fit.

    Stage 1 re-reads the damaged cells (and a missing total) with digit-only
    OCR under each variant; every combination of the readings is tried and
    the row is accepted when exactly one set of values makes its months sum
    to its total. Stage 2 (no damaged token, or stage 1 failed) re-reads
    every cell and lets any cell whose readings disagree take any of them.
    Otherwise the row is `doubtful`: its total is not published.
    """
    pad = int(0.02 * cache.dpi)
    y0, y1 = int(row.top) - pad, int(row.bottom) + pad

    def readings(col: str) -> list[int | None]:
        x = dict(layout.columns)[col]
        box = (int(x - layout.spacing / 2), y0, int(x + layout.spacing / 2), y1)
        return [_digits(cache.cell(row.page, box, v)) for v in REREAD_VARIANTS]

    def fits(candidates: dict[str, list[int | None]]) -> list[dict[str, int]]:
        cols = list(candidates)
        options = [
            sorted(set(candidates[c]), key=lambda v: (v is None, v)) for c in cols
        ]
        n = 1
        for o in options:
            n *= len(o)
        if n > MAX_COMBINATIONS:
            return []
        found = []
        for combo in itertools.product(*options):
            values = {k: v for k, v in row.values.items() if k not in candidates}
            values.update(
                {c: v for c, v in zip(cols, combo, strict=True) if v is not None}
            )
            if (
                TOTAL in values
                and sum(v for k, v in values.items() if k != TOTAL) == values[TOTAL]
                and values not in found
            ):
                found.append(values)
        return found

    log: dict = {"primary": dict(row.values), "damaged": dict(row.damaged)}
    suspects = set(row.damaged) | ({TOTAL} if row.total is None else set())
    found: list[dict[str, int]] = []
    if suspects:
        cands = {c: [v for v in readings(c) if v is not None] for c in sorted(suspects)}
        log["stage1_readings"] = cands
        if all(cands.values()):
            found = fits(cands)
    if len(found) != 1:
        every = {c: readings(c) for c, _ in layout.columns}
        cands = {
            c: [row.values.get(c), *r]
            for c, r in every.items()
            if c in suspects or len({row.values.get(c), *r}) > 1
        }
        # A damaged cell or the total must hold a number.
        for c in suspects:
            cands[c] = [v for v in cands[c] if v is not None]
        log["stage2_readings"] = cands
        found = fits(cands) if all(cands.get(c) for c in suspects) else []
    log["reconciling_readings"] = len(found)
    row.reread = log
    if len(found) == 1:
        row.values, row.damaged, row.status = found[0], {}, "reread"
    else:
        row.status = "doubtful"


@dataclass
class _OcrScan:
    """What the page scan of an OCR'd report collected."""

    layouts: dict[int, Layout]
    block: list[Line]
    national: Line | None
    title: str
    footer: str


def _scan_ocr_pages(
    path: Path, cache: OcrCache, page_count: int, target_state: str
) -> _OcrScan:
    """OCR pages from page 1 until `target_state`'s block has ended.

    The block starts at the target state's `Total` row and ends at the next
    state's `Total` row (a continuation page repeats the state name on a
    nationality row, which does not end it). The page range is therefore
    found at run time; a block that has not ended by the last page stops the
    run. Page 1 also gives the title, the data-pull footer and the national
    total row.
    """
    scan = _OcrScan(layouts={}, block=[], national=None, title="", footer="")
    started = ended = False
    for page_no in range(1, page_count + 1):
        lines = _tsv_lines(cache.page_tsv(page_no))
        layout, head, foot = _ocr_layout(lines, f"{path.name} page {page_no}")
        scan.layouts[page_no] = layout
        if page_no == 1:
            scan.title = " ".join(w["text"] for ln in lines[:head] for w in ln)
            scan.footer = " ".join(w["text"] for ln in lines[foot:] for w in ln)
        for words in lines[head + 1 : foot]:
            ln = _ocr_line(words, layout, page_no)
            if ln.state == NATIONAL:
                scan.national = ln
                continue
            is_state_total = bool(ln.state) and ln.nationality == TOTAL
            if is_state_total and ln.state == target_state:
                started = True
            elif is_state_total and started:
                ended = True
                break
            if started:
                # Continuation rows repeat the state label; inside the block
                # it is always the target state (whatever OCR made of it).
                ln.state = target_state if ln.state else ""
                scan.block.append(ln)
        if ended:
            return scan
    raise ValueError(f"{path.name}: {target_state}'s block not found complete")


def read_ocr_pdf(path: Path, cache_root: Path, target_state: str) -> Report:
    """The national row and `target_state`'s block, OCR'd and reconciled.

    Every row that does not reconcile as read goes through `_reread`; the
    rows that stay doubtful are returned as such (the caller publishes the
    state total and NULLs them).
    """
    cache = OcrCache(cache_root, path)
    with pdfplumber.open(path) as pdf:
        page_count = len(pdf.pages)
    scan = _scan_ocr_pages(path, cache, page_count, target_state)
    stats: dict = {}
    rows = assemble_rows(scan.block, stats)
    if scan.national is not None:
        n = scan.national
        rows.insert(
            0, Row(NATIONAL, "", n.values, n.page, n.top, n.bottom, damaged=n.damaged)
        )
    for row in rows:
        if not row.reconciles():
            _reread(row, scan.layouts[row.page], cache)
    rows = drop_repeated_rows(rows, stats)
    fiscal_year, start, end = _fiscal_period(scan.title, path.name)
    first = scan.layouts[1]
    era = PDF_ERAS.get(("ocr", first.state_header))
    if era is None:
        raise ValueError(f"{path.name}: unknown state header {first.state_header!r}")
    stats["ocr"] = {
        "why": "no usable text layer (page images, or Type 3 glyph codes)",
        "engine": f"tesseract {cache.version}",
        "dpi": cache.dpi,
        "page_segmentation": "psm 6 (page), TSV word boxes",
        "reread_variants": [f"psm {p}, x{s}, digits only" for p, s in REREAD_VARIANTS],
        "bronze_sha256": cache.sha256,
        "cache_hits": cache.hits,
        "cache_misses": cache.misses,
    }
    return Report(
        path=path,
        era=era,
        route="ocr",
        fiscal_year=fiscal_year,
        period_start=start,
        period_end=end,
        header=[first.state_header, "PA Nationality", *first.months, "Grand Total"],
        month_columns=first.months,
        rows=rows,
        data_as_of=_data_as_of(scan.footer),
        complete=False,
        pages_read=sorted(scan.layouts),
        page_count=page_count,
        stats=stats,
    )


def ocr_cache_root(default: Path) -> Path:
    """The OCR cache directory (`REFUGEE_ARRIVALS_OCR_CACHE` overrides)."""
    return Path(os.environ.get("REFUGEE_ARRIVALS_OCR_CACHE") or default)


def parse_data_as_of(stamp: str | None) -> str | None:
    """`M/D/YYYY h:mm:ss AM` -> ISO date (the time is kept only in the raw)."""
    if not stamp:
        return None
    return datetime.strptime(stamp.split()[0], "%m/%d/%Y").date().isoformat()
