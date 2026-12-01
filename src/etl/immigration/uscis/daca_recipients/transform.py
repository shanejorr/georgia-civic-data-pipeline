"""Transform USCIS's "Active DACA Recipients" reports into a Georgia gold series.

Source: U.S. Citizenship and Immigration Services' point-in-time counts of
people holding Deferred Action for Childhood Arrivals, published on the USCIS
Immigration and Citizenship Data listing. 50 bronze files (29 PDF, 10 CSV, 11
xlsx) cover 37 snapshot dates from 2017-09-04 to 2026-06-30. Every release has
the same six population tables - state or territory of residence, core-based
statistical area (CBSA), country of birth, sex, age, marital status - plus a
month-of-expiration table. Gold carries ONE number per snapshot: the Georgia row
of the State or Territory of Residence table.

Measure family (data-cleaning-standards §2a): **ONE**. The metric is the count
of people holding an active DACA grant on the snapshot date (a stock).
`num_active_recipients` is the key metric and the only metric. Two things in
the bronze are a different event and are never read: the `Number with Renewal
Pending` column of the 2019-2020 expiration tables, and the I-821D receipts,
renewals-pending and initials-pending tables that open the era-3 files. Both
count applications, not the population.

Grain: `year` (federal fiscal year) x `quarter` (fiscal quarter, `q1`-`q4`),
state rows only (`county_fips` NULL). Each row also carries its snapshot date,
`as_of_date` (contract 1.1.0): an attribute of the row, determined by
(`year`, `quarter`), so it is excluded from the grain. The other breakdowns
are published nationally only, with no Georgia cross, so they are not in this
table:
country of birth, sex, age, marital status and expiration month. The one
Georgia CBSA row (`Atlanta-Sandy Springs-Roswell, GA`) is not published either,
because the immigration domain has no CBSA key. `limitations` says so.

Where the number comes from
---------------------------
Five layouts, one layout config per era (`ERA_LAYOUTS`). Each config drives one
of two table-scoped scanners, one for PDF text and one for CSV/xlsx cell grids:

- era 1 (2017-09-04 to 2018-11-30): "Approximate Active DACA Recipients:"
  single-column PDF tables. `daca_population_data.csv` and
  `DACA_Population_Data_August_31_2018.csv` stack the whole PDF in one sheet.
- era 2 (2019-01-31, 2019-02-28, 2019-04-30): split releases. A one-page file
  carries only the expiration table and is skipped. The `Demographics` file
  carries the State table in the era-1 layout. Era 2 differs from era 1 in
  packaging only, so its label comes from USCIS's own `Demographics` filename
  token or from the renewal-pending expiration signature.
- era 3 (2019-06-30 to 2020-09-30): four I-821D application tables and then the
  population tables. The scanner reads only the State-headed section.
- era 4 (2020-12-31 to 2023-09-30): "Count of Active DACA Recipients / By State
  or Territory", printed as two label/count pairs side by side. The text
  scanner takes the number immediately after the word Georgia on its own
  line, which reads either pair.
- era 5 (2023-12-31 onward): xlsx. The `...State` sheet is chosen by suffix,
  never by its drifting FY token.

"Georgia" is also a country of birth, and the Country of Birth table precedes
the State table in every file. Every lookup is therefore scoped to the section
whose heading names the State table, and it must find exactly one Georgia row
and exactly one total row there, or the transform stops. Total labels carry
footnote digits (`TOTAL 1`, `TOTAL1`). They are stripped before the number is
read, so `TOTAL 1  589,660` never becomes `1,589,660`.

**Source preference.** Where a snapshot has a CSV or xlsx companion carrying
the State table, the companion is read (xlsx > CSV > PDF) and the PDF is read
as a cross-check. The companions are the 2017-09-04 and 2018-08-31 CSVs and
the 2021-09-30 full-table CSV. The two readings must agree exactly or the
transform stops. The seven era-4 expiration-only CSVs and the three era-2
expiration-only PDFs carry no State table. They are read, classified and
skipped with that reason. Every one of the 50 files is accounted for on the
manifest (`file_accounting`).

**Every value is asserted.** `EXPECTED_SERIES` pins the Georgia figure AND the
national total of every snapshot, transcribed from the bronze structure doc's
snapshot inventory. A parsed value that differs, or a snapshot with no expected
entry, stops the transform. Reading the national total out of the same State
table is what catches a misread row: a Georgia value can look plausible, but a
wrong total cannot survive both checks. Georgia's share of the national total
must also stay inside `GEORGIA_SHARE_BOUNDS`.

Year representation and the dedup tie-break
-------------------------------------------
`year` is the **federal fiscal year** (domain rule for legal-status topics) and
`quarter` is the fiscal quarter the snapshot date falls in: a December 31
snapshot is FY N+1 q1. The mapping is `FISCAL_QUARTER_BY_MONTH`. It is checked
against USCIS's own labels wherever a filename carries one (`fy2026_q3`,
`FY23_qtr1`).

The nine releases before 2019-06-30 fall on irregular month-ends. Each is placed
in the fiscal quarter that contains it. Three fiscal quarters then hold two
snapshots. **The later snapshot wins**, because it is the one nearest the
quarter's end, so it is the reading a quarter-end series should carry. The
earlier snapshot is dropped explicitly, before the collision guard, and
recorded on the manifest (`superseded_snapshots` plus a `record_filtered`
event):

- FY2018 q2: 2018-01-31 (21,410) is superseded by 2018-03-31 (21,880).
- FY2019 q2: 2019-01-31 (21,650) is superseded by 2019-02-28 (21,480).
- FY2019 q3: 2019-04-30 (21,360) is superseded by 2019-06-30 (21,110).

`deduplicate_by_levels(..., sort_col="as_of_ordinal")` encodes the same rule
(highest snapshot date wins) and runs after the guard as a safety net. It is a
no-op here. The as-of date of every published row is the `as_of_date` column;
the full list is also in `limitations`, and the irregular early ones in the
`quarter` description.

The series has two gaps, and both are breaks (quarter absent, never zero):
FY2018 q1, because there was no 2017-12-31 release, and FY2023 q3, because
USCIS never published 2023-06-30. `EXPECTED_GAPS` pins both. Two contract
quality checks enforce the same rule at every standalone validation:
`known_gaps_not_published` keeps both gaps absent, and
`quarter_coverage_matches_releases` requires exactly one row for every fiscal
quarter of `EXPECTED_SERIES` and no row anywhere else.

Suppression, masks, quality checks
----------------------------------
USCIS withholds cells under 10 as `D`. The count is cast with `strict=False`,
so a `D` becomes NULL, and any other non-numeric value is an error. Georgia's
row is never `D` in any release, so no served cell is NULL. The contract
therefore says `suppressed_to_null=False` and `zero_is_real=True`, and the
column's `null_meaning` still states what a NULL would mean. There are no §4b
masks: every value is a published, exactly asserted figure. Authored quality
checks: `county_fips` is always NULL (state grain), every count is a multiple
of 10 (USCIS rounds to 10, or to 100 in 2017), both known gaps are absent,
the (year, quarter) cells are exactly the release calendar, and each row's
`as_of_date` falls in its (year, quarter) and is that quarter's pinned
release date. There
is no partition, component or co-null shape, because the table has a single
metric and no categorical total.

Disclosure control: exempt by name in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`. These are
USCIS's own published aggregates, already rounded and suppressed, and they are
published only at state grain.

Read-loss accounting: CSVs go through `read_bronze_file(..., return_loss=True)`.
Their only "lost" rows are line breaks inside quoted title and header cells.
The transform counts those breaks and requires them to equal raw - parsed
exactly, then records the loss with that note. xlsx sheets are read whole by
the immigration domain's shared `_readers.xlsx_sheet_grid` (raw == parsed by
construction; `read_bronze_file` reads only a workbook's first sheet). PDFs
are read by `_readers.pdf_layout_lines` (`pdftotext -layout`); they have no
row structure, so their completeness is proven by the expected-series
assertion.

Usage:
    uv run python -m src.etl.immigration.uscis.daca_recipients.transform
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.immigration._readers import (
    pdf_layout_lines,
    require_pdftotext,
    xlsx_sheet_grid,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files, read_bronze_file
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "daca_recipients"
BRONZE_DIR = Path("data/bronze/immigration/uscis/daca_recipients")
GOLD_DIR = Path("data/gold/immigration/daca_recipients")
BRONZE_EXTENSIONS = [".pdf", ".csv", ".xlsx"]

SOURCE_URL = (
    "https://www.uscis.gov/tools/reports-and-studies/immigration-and-citizenship-data"
    "?ddt_mon=&ddt_yr=&query=Active%20DACA&items_per_page=100&page=0"
)

# =============================================================================
# 2. Normalization maps
# =============================================================================

# Snapshot month -> federal fiscal quarter. FY N runs Oct 1 of N-1 to Sep 30
# of N, so October-December is q1 and the fiscal year is the NEXT calendar
# year (see cast_readings). Keyed by the zero-padded month of the "As of"
# date; recorded on the manifest as the `quarter` categorical.
FISCAL_QUARTER_BY_MONTH: dict[str, str] = {
    "10": "q1",
    "11": "q1",
    "12": "q1",
    "01": "q2",
    "02": "q2",
    "03": "q2",
    "04": "q3",
    "05": "q3",
    "06": "q3",
    "07": "q4",
    "08": "q4",
    "09": "q4",
}
QUARTER_VALUES = ["q1", "q2", "q3", "q4"]
# Last day of each fiscal quarter, used to name the snapshots that are NOT
# quarter-ends (the pre-FY2019-q3 month-end releases).
QUARTER_END_MONTH_DAY: dict[str, tuple[int, int]] = {
    "q1": (12, 31),
    "q2": (3, 31),
    "q3": (6, 30),
    "q4": (9, 30),
}

# "As of" month spellings vary (September / Sep. / Sept.); the first three
# letters identify the month.
MONTHS = {
    m: i
    for i, m in enumerate(
        "jan feb mar apr may jun jul aug sep oct nov dec".split(), start=1
    )
}

# =============================================================================
# 3. Output schema
# =============================================================================

METRIC_COLUMNS = ["num_active_recipients"]
# `as_of_date` follows the key columns (the domain's column-order prefix is
# year, month/quarter, county_fips) and is excluded from the contract grain.
STANDARD_COLUMNS = [
    "year",
    "quarter",
    "county_fips",
    "as_of_date",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "quarter": pl.Utf8,
    "county_fips": pl.Utf8,
    "as_of_date": pl.Date,
    "num_active_recipients": pl.Int64,
    "detail_level": pl.Utf8,
}
# Contract version: 1.1.0 added `as_of_date` (additive, minor).
CONTRACT_VERSION = "1.1.0"
NATURAL_KEYS = ["year", "quarter", "county_fips"]
STATE_KEYS = ["year", "quarter"]

# =============================================================================
# 4. The expected series (the parse assertion)
# =============================================================================

# as-of date -> (Georgia row, national total), from the "Snapshot inventory
# (all 50 files)" table of bronze-data-structure.md. Every parsed snapshot
# must match both numbers exactly; a snapshot missing here stops the run, so
# a refresh cannot publish a value nobody has read against the source.
EXPECTED_SERIES: dict[date, tuple[int, int]] = {
    date(2017, 9, 4): (21_600, 689_800),
    date(2018, 1, 31): (21_410, 682_750),
    date(2018, 3, 31): (21_880, 693_850),
    date(2018, 5, 31): (22_150, 702_250),
    date(2018, 8, 31): (22_180, 699_350),
    date(2018, 11, 30): (21_910, 688_860),
    date(2019, 1, 31): (21_650, 679_740),
    date(2019, 2, 28): (21_480, 673_340),
    date(2019, 4, 30): (21_360, 669_080),
    date(2019, 6, 30): (21_110, 660_880),
    date(2019, 9, 30): (20_900, 652_880),
    date(2019, 12, 31): (20_810, 649_070),
    date(2020, 3, 31): (20_610, 643_560),
    date(2020, 6, 30): (20_640, 645_610),
    date(2020, 9, 30): (20_480, 640_760),
    date(2020, 12, 31): (20_380, 636_390),
    date(2021, 3, 31): (19_790, 616_030),
    date(2021, 6, 30): (18_960, 590_070),
    date(2021, 9, 30): (19_630, 611_030),
    date(2021, 12, 31): (19_700, 611_470),
    date(2022, 3, 31): (19_800, 611_270),
    date(2022, 6, 30): (19_460, 594_120),
    date(2022, 9, 30): (19_310, 589_660),
    date(2022, 12, 31): (19_040, 580_310),
    date(2023, 3, 31): (19_050, 578_680),
    date(2023, 9, 30): (17_910, 544_690),
    date(2023, 12, 31): (17_430, 530_110),
    date(2024, 3, 31): (16_970, 528_300),
    date(2024, 6, 30): (17_590, 535_030),
    date(2024, 9, 30): (17_680, 537_730),
    date(2024, 12, 31): (17_540, 533_280),
    date(2025, 3, 31): (17_290, 525_210),
    date(2025, 6, 30): (17_120, 515_570),
    date(2025, 9, 30): (16_800, 505_940),
    date(2025, 12, 31): (16_470, 495_320),
    date(2026, 3, 31): (15_180, 455_170),
    date(2026, 6, 30): (14_070, 436_350),
}

# Georgia runs 3.1-3.3% of the national stock in every release. The band is a
# second, independent guard on the expected table itself (a transcription typo
# there would otherwise be enforced rather than caught).
GEORGIA_SHARE_BOUNDS = (0.028, 0.036)

# Fiscal quarters inside the series' span with no release. Pinned so the
# limitations prose and the data cannot disagree about where the series breaks.
EXPECTED_GAPS: dict[tuple[int, str], str] = {
    (2018, "q1"): "no release dated between 2017-09-04 and 2018-01-31",
    (2023, "q3"): "USCIS never published a June 30, 2023 release",
}

# =============================================================================
# 5. Era layouts and the table-scoped scanners
# =============================================================================

APPROX_TITLE = "Approximate Active DACA Recipients"
COUNT_TITLE = "Count of Active DACA Recipients"
# The State table's heading, in both templates ("State of Residence" 2017,
# "State or Territory of Residence" 2018-2020, "By State or Territory" 2020+).
STATE_HEADING = re.compile(
    r"State (?:or Territory )?of Residence|By State or Territory", re.I
)
# How many rows below a table title may hold its heading (title, breakdown,
# "As of" and column-header rows).
HEADING_WINDOW = 6
# A count cell: USCIS's `D` suppression marker, a comma-grouped number, or a
# bare integer (xlsx cells, sub-1,000 counts).
COUNT_TOKEN = r"D\b|\d{1,3}(?:,\d{3})+|\d+"
# PDF text: the count printed right after the word Georgia on the same line.
# Reads either pair of the era-4 two-column layout.
GEORGIA_IN_TEXT = re.compile(rf"(?<![\w-])Georgia\s+({COUNT_TOKEN})(?![\d,])")
# PDF text: a total row. `(?:\s?\d\b)?` swallows a footnote digit (`TOTAL 1`,
# `TOTAL1`) so the count after it is read, not the footnote.
TOTAL_IN_TEXT = re.compile(
    rf"^\s*(?:grand\s+)?total\b(?:\s?\d\b)?\s+({COUNT_TOKEN})(?![\d,])", re.I
)
# Grid cell: a total label once footnote digits are stripped.
TOTAL_LABEL = re.compile(r"^(?:grand\s+)?total$", re.I)
FOOTNOTE_DIGITS = re.compile(r"\s*\d+$")
# "As of September 30, 2022" / "As of Dec. 31, 2020" as a heading line on
# its own. Note lines ("... on or after Sep. 30, 2021 as of Sep. 30, 2021.")
# never start with it, which matters: one era-4 note carries the wrong year.
AS_OF = re.compile(r"^\W*As of\s+([A-Za-z]+)\.?\s+(\d{1,2}),\s*(\d{4})\W*$", re.I)
# USCIS's own fiscal-quarter label in a filename (`fy2026_q3`, `FY23_qtr1`).
FILENAME_FISCAL_QUARTER = re.compile(r"fy(\d{4}|\d{2})_?q(?:tr)?([1-4])", re.I)
# Signatures of the tables this topic does NOT read. Era 3's application tables
# and the expiration-only files are recognised by them.
RECEIPTS_SIGNATURE = "I-821D Receipts"
RENEWAL_SIGNATURE = "Number with Renewal"
EXPIRATION_SIGNATURE = re.compile(
    r"Month/Year Current DACA|Month of Current DACA Expiration", re.I
)


@dataclass(frozen=True)
class EraLayout:
    """What distinguishes one era's tables: the title that opens every table."""

    title: str
    note: str


ERA_LAYOUTS: dict[str, EraLayout] = {
    "era_1": EraLayout(
        APPROX_TITLE,
        "single-column PDF tables; CSV companions stack the whole PDF",
    ),
    "era_2": EraLayout(
        APPROX_TITLE,
        "split release: expiration-only file + era-1-layout Demographics file",
    ),
    "era_3": EraLayout(
        APPROX_TITLE,
        "I-821D application tables first, then the era-1 population tables",
    ),
    "era_4": EraLayout(
        COUNT_TITLE,
        "two label/count pairs per line; CSV companions (one full-table)",
    ),
    "era_5": EraLayout(COUNT_TITLE, "xlsx, one table per sheet"),
}
# Companion preference when several files carry one snapshot's State table.
SOURCE_PREFERENCE: dict[str, int] = {"xlsx": 0, "csv": 1, "pdf": 2}


def _clean(cell: str | None) -> str:
    """Collapse whitespace, including the CSVs' latin-1 no-break spaces.

    The CSVs are read as `utf8-lossy`, so a latin-1 \\xa0 arrives as U+FFFD.
    Neither ever falls inside a label or a number this transform matches.
    """
    return re.sub(r"[\s\ufffd\xa0]+", " ", cell or "").strip()


def detect_era(path: Path, text: str) -> str:
    """Era by table signature, most specific first (never by date)."""
    if path.suffix.lower() == ".xlsx":
        return "era_5"
    if COUNT_TITLE.lower() in text.lower():
        return "era_4"
    if APPROX_TITLE.lower() not in text.lower():
        raise ValueError(f"{path.name}: neither DACA table template found")
    if RECEIPTS_SIGNATURE in text:
        return "era_3"
    # Era-2 Demographics files are laid out exactly like era 1. Only USCIS's
    # split packaging tells them apart, so the label is provenance only.
    if RENEWAL_SIGNATURE in text or "Demographics" in path.name:
        return "era_2"
    return "era_1"


def as_of_date(rows: list[list[str]], name: str) -> date:
    """The document's single snapshot date, from its "As of" heading lines."""
    found: set[date] = set()
    for row in rows:
        for cell in row:
            for line in cell.splitlines():
                m = AS_OF.match(_clean(line))
                if m:
                    month = MONTHS[m.group(1)[:3].lower()]
                    found.add(date(int(m.group(3)), month, int(m.group(2))))
    if len(found) != 1:
        raise ValueError(f"{name}: expected one 'As of' date, found {sorted(found)}")
    return found.pop()


def state_sections(rows: list[list[str]], title: str) -> list[list[list[str]]]:
    """Rows of every table section whose heading names the State table.

    A section runs from one table title to the next. Scoping every lookup to
    it is what keeps the Country of Birth table's `Georgia` row (the country,
    10 or D) out of reach.
    """
    starts = [i for i, row in enumerate(rows) if _clean(row[0]).startswith(title)]
    bounds = zip(starts, [*starts[1:], len(rows)])
    return [
        rows[a:b]
        for a, b in bounds
        if any(
            STATE_HEADING.search(" ".join(_clean(c) for c in row))
            for row in rows[a : a + HEADING_WINDOW]
        )
    ]


def scan_text(sections: list[list[list[str]]]) -> tuple[list[str], list[str]]:
    """Georgia and total counts from PDF text lines (one cell per row)."""
    georgia, totals = [], []
    for section in sections:
        for (line,) in section:
            if m := GEORGIA_IN_TEXT.search(line):
                georgia.append(m.group(1))
            if m := TOTAL_IN_TEXT.match(line):
                totals.append(m.group(1))
    return georgia, totals


def scan_grid(sections: list[list[list[str]]]) -> tuple[list[str], list[str]]:
    """Georgia and total counts from a CSV/xlsx cell grid.

    The count is the cell right of its label, which holds for the single
    pair (eras 1, 5 Sex/Age), the two side-by-side pairs (era 4 CSV, era 5)
    and the 2017 label/number/percent triple. The xlsx total row puts its
    count in the right-hand pair's column, so a total takes the first
    non-empty cell to its right.
    """
    georgia, totals = [], []
    for section in sections:
        for row in section:
            cells = [_clean(c) for c in row]
            for j, label in enumerate(cells[:-1]):
                if label == "Georgia":
                    georgia.append(cells[j + 1])
                if TOTAL_LABEL.match(FOOTNOTE_DIGITS.sub("", label)):
                    totals.append(next((c for c in cells[j + 1 :] if c), ""))
    return georgia, totals


# =============================================================================
# 6. Readers (one per bronze format)
# =============================================================================


def read_pdf(path: Path) -> list[list[str]]:
    """`pdftotext -layout` lines (shared `_readers`), one single-cell row each.

    Every PDF has a real text layer (bronze structure doc: no OCR anywhere),
    and `-layout` keeps each era-4 pair on one line.
    """
    return [[line] for line in pdf_layout_lines(path)]


def read_csv_grid(path: Path) -> tuple[list[list[str]], dict]:
    """A stacked-table CSV as a cell grid (header row included) + its read loss.

    Read all-string (`infer_schema_length=0`) and `utf8-lossy` (the files are
    latin-1 with no-break spaces). The first physical row is a table title,
    so the parsed header is put back on top as row 0. The loss is recorded by
    the caller once the snapshot's fiscal year is known.
    """
    df, loss = read_bronze_file(
        path, infer_schema_length=0, return_loss=True, encoding="utf8-lossy"
    )
    header = ["" if re.fullmatch(r"_duplicated_\d+", c) else c for c in df.columns]
    rows = [header, *([c or "" for c in r] for r in df.iter_rows())]
    # The raw count is physical non-blank lines, so every line break inside a
    # quoted cell (multi-line titles like "Count\n(rounded)") reads as a lost
    # row. Require the two to match exactly before calling the loss benign.
    embedded = sum(cell.count("\n") for row in rows for cell in row)
    lost = loss["raw_rows"] - loss["parsed_rows"]
    if lost != embedded:
        raise ValueError(
            f"{path.name}: raw-parsed = {lost} rows but only {embedded} line "
            "breaks sit inside quoted cells - a real read loss; investigate"
        )
    loss["note"] = (
        f"all {lost} 'lost' physical lines are line breaks inside quoted "
        "title/header cells (counted and matched exactly); no record dropped"
    )
    return rows, loss


def read_xlsx_state_sheet(path: Path) -> tuple[str, list[list[str]]]:
    """The State sheet of an era-5 workbook, chosen by its `State` suffix.

    Sheet names drift (`Demographics - FY23 State` inside an FY2024 workbook,
    `Demographics_FY26_State`), so the FY token is never used. The shared
    `read_bronze_file` reads only a workbook's first sheet (the expiration
    table), so the sheet comes from the immigration `_readers.xlsx_sheet_grid`:
    exactly one match, whole and all-string, raw == parsed by construction.
    """
    name, grid = xlsx_sheet_grid(
        path, lambda sheet: sheet.strip().lower().endswith("state")
    )
    return name, [[c or "" for c in r] for r in grid]


# =============================================================================
# 7. transform_file(): detect era, locate the State table, record provenance
# =============================================================================


def transform_file(
    path: Path, manifest: TransformManifest, accounting: dict[str, dict]
) -> dict | None:
    """One Georgia State-table reading from a bronze file, or None if it has none.

    Returns the raw (string) Georgia count, the raw national total, the as-of
    date and the file's era and format. Casting, fiscal-quarter derivation and
    assertion happen once, vectorized, in `main()`.
    """
    fmt = path.suffix.lower().lstrip(".")
    loss = None
    if fmt == "pdf":
        rows = read_pdf(path)
    elif fmt == "csv":
        rows, loss = read_csv_grid(path)
    else:
        sheet, rows = read_xlsx_state_sheet(path)
    text = "\n".join(" ".join(_clean(c) for c in row) for row in rows)
    era = detect_era(path, text)
    snapshot = as_of_date(rows, path.name)
    fiscal_year = snapshot.year + (snapshot.month >= 10)
    if loss is not None:
        manifest.record_read_loss(
            fiscal_year,
            path.name,
            loss["raw_rows"],
            loss["parsed_rows"],
            note=loss["note"],
        )
    manifest.record_file(
        path=path,
        year=fiscal_year,
        era=era,
        bronze_rows=len(rows),
        bronze_columns=[_clean(c) for c in rows[0]] if fmt != "pdf" else [],
    )

    sections = state_sections(rows, ERA_LAYOUTS[era].title)
    if not sections:
        # Expiration-only releases (era 2's one-page PDFs, era 4's
        # Current_DACA_Pop_* CSVs): nothing to read for a Georgia row.
        if not EXPIRATION_SIGNATURE.search(text):
            raise ValueError(f"{path.name}: no State table and no expiration table")
        accounting[path.name] = {
            "era": era,
            "as_of_date": snapshot.isoformat(),
            "role": "skipped",
            "reason": "expiration-month table only (national); no State table",
        }
        logger.info(f"{path.name}: {era}, as of {snapshot} - expiration-only, skipped")
        return None

    scan = scan_text if fmt == "pdf" else scan_grid
    georgia, totals = scan(sections)
    if len(georgia) != 1 or len(totals) != 1:
        raise ValueError(
            f"{path.name}: the State table must hold exactly one Georgia row and "
            f"one total row; found Georgia={georgia}, total={totals}"
        )
    manifest.record_bronze(year=fiscal_year, count=1)
    accounting[path.name] = {
        "era": era,
        "as_of_date": snapshot.isoformat(),
        "format": fmt,
        **({"sheet": sheet} if fmt == "xlsx" else {}),
    }
    logger.info(
        f"{path.name}: {era}, as of {snapshot} - Georgia {georgia[0]}, "
        f"total {totals[0]}"
    )
    return {
        "file": path.name,
        "format": fmt,
        "era": era,
        "as_of_date": snapshot,
        "georgia_raw": georgia[0],
        "total_raw": totals[0],
    }


# =============================================================================
# 8. Assemble, assert, and pick one reading per fiscal quarter
# =============================================================================


def cast_readings(readings: pl.DataFrame) -> pl.DataFrame:
    """Counts to Int64 (`D` -> NULL), plus fiscal year, quarter and ordinal.

    `strict=False` is what turns USCIS's `D` into NULL. Any OTHER value that
    fails to cast is a parse error, not suppression, and stops the run.
    """
    month = pl.col("as_of_date").dt.month()
    as_of_month = month.cast(pl.Utf8).str.zfill(2)
    df = readings.with_columns(
        *[
            pl.col(f"{c}_raw")
            .str.replace_all(",", "")
            .cast(pl.Int64, strict=False)
            .alias(c)
            for c in ("georgia", "total")
        ],
        (pl.col("as_of_date").dt.year() + (month >= 10).cast(pl.Int32))
        .cast(pl.Int32)
        .alias("year"),
        as_of_month.alias("as_of_month"),
        # Strict: every month has a quarter, so an unmapped value is a bug.
        as_of_month.replace_strict(FISCAL_QUARTER_BY_MONTH).alias("quarter"),
        pl.col("as_of_date")
        .dt.strftime("%Y%m%d")
        .cast(pl.Int64)
        .alias("as_of_ordinal"),
    )
    bad = df.filter(
        (pl.col("georgia").is_null() & (pl.col("georgia_raw") != "D"))
        | pl.col("total").is_null()
    )
    if bad.height:
        raise ValueError(f"Unparseable counts (not the D marker):\n{bad}")
    return df


def check_filename_quarters(accounting: dict[str, dict]) -> dict:
    """Derived fiscal quarter vs USCIS's own `fyNN_qN` filename label."""
    checked = {}
    for name, info in accounting.items():
        m = FILENAME_FISCAL_QUARTER.search(name)
        if not m:
            continue
        snap = date.fromisoformat(info["as_of_date"])
        derived = (
            snap.year + (snap.month >= 10),
            FISCAL_QUARTER_BY_MONTH[f"{snap.month:02d}"],
        )
        fy = int(m.group(1))
        labelled = (fy if fy > 99 else 2000 + fy, f"q{m.group(2)}")
        if derived != labelled:
            raise ValueError(
                f"{name}: as of {snap} derives FY{derived[0]} {derived[1]}, but "
                f"USCIS labels it FY{labelled[0]} {labelled[1]}"
            )
        checked[name] = f"FY{labelled[0]} {labelled[1]} (as of {snap})"
    logger.info(f"Filename fiscal-quarter labels agree for {len(checked)} files")
    return checked


def resolve_companions(
    df: pl.DataFrame, manifest: TransformManifest, accounting: dict[str, dict]
) -> pl.DataFrame:
    """One reading per snapshot: the preferred format; the others must agree.

    xlsx > CSV > PDF (Shane's guidance: prefer the xlsx and the full-table
    CSV). The PDF is still read and compared, so a companion that drifted
    from its PDF stops the run instead of being silently preferred.
    """
    ranked = df.with_columns(
        pl.col("format").replace_strict(SOURCE_PREFERENCE).alias("_rank")
    ).sort(["as_of_date", "_rank"])
    disagree = (
        ranked.group_by("as_of_date")
        .agg(
            pl.col("georgia").n_unique().alias("g"),
            pl.col("total").n_unique().alias("t"),
        )
        .filter((pl.col("g") > 1) | (pl.col("t") > 1))
    )
    if disagree.height:
        detail = ranked.join(disagree, on="as_of_date").select(
            "file", "georgia", "total"
        )
        raise ValueError(
            "Companion files disagree with their PDF for snapshot(s) "
            f"{disagree['as_of_date'].to_list()}:\n{detail}"
        )
    preferred = ranked.unique(subset="as_of_date", keep="first", maintain_order=True)
    companions = ranked.join(preferred.select("file"), on="file", how="anti")
    for row in companions.iter_rows(named=True):
        source = preferred.filter(pl.col("as_of_date") == row["as_of_date"])["file"][0]
        accounting[row["file"]].update(
            role="cross_check",
            reason=f"same snapshot as {source} (preferred format); values agree",
        )
        accounting[source].setdefault("cross_checked_against", []).append(row["file"])
        manifest.record_filtered(
            year=row["year"],
            count=1,
            reason=(
                f"{row['file']}: cross-check reading of the {row['as_of_date']} "
                f"snapshot; {source} supplies it (Georgia {row['georgia']} in both)"
            ),
        )
    logger.info(
        f"Companion cross-checks: {companions.height} PDF reading(s) agree with "
        "their CSV/xlsx companion"
    )
    return preferred.drop("_rank")


def assert_expected_series(df: pl.DataFrame) -> None:
    """Every snapshot must match EXPECTED_SERIES exactly and sit in the share band."""
    problems = []
    for row in df.iter_rows(named=True):
        expected = EXPECTED_SERIES.get(row["as_of_date"])
        if expected is None:
            problems.append(
                f"{row['as_of_date']} ({row['file']}): no expected value - read "
                "the new snapshot against the source and add it to EXPECTED_SERIES"
            )
            continue
        if (row["georgia"], row["total"]) != expected:
            problems.append(
                f"{row['as_of_date']} ({row['file']}): parsed Georgia "
                f"{row['georgia']} / total {row['total']}, expected {expected}"
            )
        share = (row["georgia"] or 0) / row["total"]
        if not GEORGIA_SHARE_BOUNDS[0] <= share <= GEORGIA_SHARE_BOUNDS[1]:
            problems.append(
                f"{row['as_of_date']}: Georgia share {share:.4f} outside "
                f"{GEORGIA_SHARE_BOUNDS}"
            )
    missing = sorted(set(EXPECTED_SERIES) - set(df["as_of_date"].to_list()))
    if missing:
        problems.append(f"expected snapshots not found in bronze: {missing}")
    if problems:
        raise ValueError("Snapshot assertion failed:\n  " + "\n  ".join(problems))
    logger.info(
        f"All {df.height} snapshots match EXPECTED_SERIES (Georgia and national "
        "total) exactly"
    )


def drop_superseded_snapshots(
    df: pl.DataFrame, manifest: TransformManifest, accounting: dict[str, dict]
) -> tuple[pl.DataFrame, list[dict]]:
    """Keep the LATEST snapshot in each fiscal quarter; record the others.

    Only the pre-2019-06-30 month-end releases can share a fiscal quarter.
    The later one is nearer the quarter's end, so it is the reading a
    quarter-end series should carry. Done explicitly, before the collision
    guard, because two snapshots are two real readings, not a duplicate.
    """
    latest = pl.col("as_of_ordinal") == pl.col("as_of_ordinal").max().over(STATE_KEYS)
    dropped = df.filter(~latest).sort("as_of_date")
    kept = df.filter(latest)
    superseded = []
    for row in dropped.iter_rows(named=True):
        winner = kept.filter(
            (pl.col("year") == row["year"]) & (pl.col("quarter") == row["quarter"])
        ).row(0, named=True)
        reason = (
            f"FY{row['year']} {row['quarter']} holds two snapshots; the later "
            f"{winner['as_of_date']} ({winner['file']}, Georgia "
            f"{winner['georgia']}) supersedes {row['as_of_date']} "
            f"(Georgia {row['georgia']})"
        )
        manifest.record_filtered(year=row["year"], count=1, reason=reason)
        accounting[row["file"]].update(role="superseded", reason=reason)
        superseded.append(
            {
                "fiscal_year": row["year"],
                "quarter": row["quarter"],
                "dropped_as_of_date": row["as_of_date"].isoformat(),
                "dropped_file": row["file"],
                "dropped_georgia": row["georgia"],
                "kept_as_of_date": winner["as_of_date"].isoformat(),
                "kept_file": winner["file"],
                "kept_georgia": winner["georgia"],
            }
        )
        logger.info(reason)
    return kept, superseded


def series_gaps(df: pl.DataFrame) -> list[tuple[int, str]]:
    """Fiscal quarters between the first and last row that have no row."""
    have = set(df.select("year", "quarter").iter_rows())
    first, last = min(have), max(have)
    span = [
        (y, q)
        for y in range(first[0], last[0] + 1)
        for q in QUARTER_VALUES
        if first <= (y, q) <= last
    ]
    return [yq for yq in span if yq not in have]


# =============================================================================
# 9. Contract
# =============================================================================


def snapshot_list(df: pl.DataFrame) -> str:
    """'FY2017 q4 = 2017-09-04; ...' for every published row, in order."""
    return "; ".join(
        f"FY{r['year']} {r['quarter']} = {r['as_of_date'].isoformat()}"
        for r in df.sort("as_of_date").iter_rows(named=True)
    )


def off_quarter_end(df: pl.DataFrame) -> pl.DataFrame:
    """Published rows whose snapshot is NOT the fiscal quarter's last day."""
    end = pl.col("quarter").replace_strict(
        {q: md[0] * 100 + md[1] for q, md in QUARTER_END_MONTH_DAY.items()},
        return_dtype=pl.Int64,
    )
    as_md = pl.col("as_of_date").dt.month().cast(pl.Int64) * 100 + pl.col(
        "as_of_date"
    ).dt.day().cast(pl.Int64)
    return df.filter(as_md != end).sort("as_of_date")


def build_limitations(
    published: pl.DataFrame, superseded: list[dict], gaps: list[tuple[int, str]]
) -> str:
    gap_text = "; ".join(f"FY{y} {q} ({EXPECTED_GAPS[(y, q)]})" for y, q in gaps)
    peak = published.sort("georgia", "as_of_date").row(-1, named=True)
    last = published.sort("as_of_date").row(-1, named=True)
    superseded_text = "; ".join(
        f"FY{s['fiscal_year']} {s['quarter']}: {s['dropped_as_of_date']} "
        f"superseded by {s['kept_as_of_date']}"
        for s in superseded
    )
    return " ".join(
        [
            "year is the FEDERAL FISCAL YEAR (October 1 - September 30), the"
            " reverse of the calendar-year enforcement topics in this domain:"
            " FY N runs from October 1 of N-1, so a December 31 snapshot is"
            " FY N+1 q1 (2025-12-31 is FY2026 q1). Figures match USCIS's"
            " published Active DACA Recipients reports for the same date.",
            "The count is a point-in-time STOCK - the people holding an active"
            " DACA grant on one day - not a flow over the quarter. Never sum"
            " quarters; a fiscal year's figure is one of its quarters, and the"
            " latest is the usual choice.",
            "Snapshot (as-of) date of every row, also served as the as_of_date"
            " column: " + snapshot_list(published) + ".",
            "Before 2019-06-30 USCIS released at irregular month-ends. Each is"
            " placed in the fiscal quarter that contains it, and where two fell"
            " in one quarter the later is kept: " + superseded_text + ". The"
            " 2017-09-04 release (FY2017 q4) is 26 days short of the quarter's"
            " end and is rounded to the nearest 100, not 10.",
            "The series breaks at " + gap_text + ". Those quarters are ABSENT,"
            " not zero; a chart must not interpolate across them.",
            "Georgia statewide only. USCIS publishes DACA recipients by state"
            " of residence (at the time of the most recent DACA application),"
            " not by county, so county_fips is always NULL. USCIS also publishes"
            " a row for the Atlanta-Sandy Springs-Roswell, GA metro area (CBSA);"
            " it is not included, because this domain has no CBSA geography key."
            " The releases' country-of-birth, sex, age, marital-status and"
            " expiration-month tables are national only (no Georgia"
            " breakdown), so they are not here.",
            "Counts are rounded by USCIS to the nearest 10 and cells under 10"
            " are withheld as 'D'; Georgia's row has never been withheld. The"
            " active population excludes people who have since become lawful"
            " permanent residents or citizens. The I-821D application tables"
            " (receipts, renewals and initials pending) that share some"
            " 2019-2020 releases count applications, not recipients, and are"
            f" excluded. Georgia's count falls from a peak of {peak['georgia']:,}"
            f" ({peak['as_of_date']}) to {last['georgia']:,} ({last['as_of_date']}),"
            " in step with the national total; the decline is in USCIS's"
            " published figures, not a processing artefact.",
        ]
    )


def contract_columns(published: pl.DataFrame) -> list[dict]:
    irregular = "; ".join(
        f"FY{r['year']} {r['quarter']} = {r['as_of_date'].isoformat()}"
        for r in off_quarter_end(published).iter_rows(named=True)
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2026,
            "description": (
                "Federal fiscal year of the snapshot (October 1 - September 30)."
                " FY N runs from October 1 of calendar year N-1, so a December 31"
                " snapshot belongs to the NEXT calendar year's fiscal year"
                " (2025-12-31 is FY2026 q1). USCIS labels its releases this way."
            ),
        },
        {
            "name": "quarter",
            "type": "string",
            "nullable": False,
            "validValues": QUARTER_VALUES,
            "example": "q3",
            "short_description": (
                "Federal fiscal quarter of the snapshot (q1 = Oct-Dec, as of Dec 31)."
            ),
            "description": (
                "Federal fiscal quarter the snapshot date falls in: q1 ="
                " October-December (as of December 31), q2 = January-March"
                " (March 31), q3 = April-June (June 30), q4 = July-September"
                " (September 30). The count is a stock on that one day, not a"
                " quarterly flow, and there is no annual total. Every row is as"
                " of its quarter's last day (the as_of_date column gives the"
                " exact date) except USCIS's irregular early"
                " month-end releases, each placed in the fiscal quarter that"
                " contains it: " + irregular + ". FY2018 q1 and FY2023 q3 have"
                " no release and no row."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": None,
            "description": (
                "Always NULL: USCIS publishes DACA recipients by state of"
                " residence, not by county, so this dataset is Georgia statewide"
                " only. Kept for the immigration domain's shared key shape."
            ),
        },
        {
            "name": "as_of_date",
            "type": "date",
            "nullable": False,
            "exclude_from_grain": True,
            "example": "2026-06-30",
            "label": "As-of Date",
            "short_description": "The day USCIS took the count (the snapshot date).",
            "description": (
                "The snapshot date: the day on which USCIS counted the active"
                " recipients, from the report's 'As of' heading. The fiscal"
                " quarter's last day (December 31, March 31, June 30, September"
                " 30) except USCIS's irregular early month-end releases: "
                + irregular
                + ". Determined by year and quarter, so it is an attribute of"
                " the row, not a breakdown; use it to place the point on a"
                " calendar time axis."
            ),
        },
        {
            "name": "num_active_recipients",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 14070,
            "label": "Active DACA Recipients",
            "short_description": (
                "Georgia residents holding an active DACA grant on the snapshot date."
            ),
            "null_meaning": (
                "withheld by USCIS as 'D' (fewer than 10 recipients; disclosure"
                " standards not met) - has never happened for Georgia"
            ),
            "description": (
                "Approximate number of people holding an active Deferred Action"
                " for Childhood Arrivals (DACA) grant on the snapshot date whose"
                " state of residence, at the time of their most recent DACA"
                " application, is Georgia: the Georgia row of the State or"
                " Territory of Residence table in USCIS's Active DACA Recipients"
                " report. USCIS counts individuals whose DACA expires on or after"
                " the snapshot date and excludes those who have since become"
                " lawful permanent residents or citizens. A point-in-time stock:"
                " never sum across quarters. Rounded by USCIS to the nearest 10"
                " (to the nearest 100 in the 2017-09-04 release, FY2017 q4)."
            ),
        },
    ]


QUALITY_CHECKS: list[dict] = [
    {
        "name": "county_fips_always_null",
        "description": (
            "Structural: USCIS publishes this series by state of residence "
            "only, so every row is the Georgia statewide row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "counts_rounded_to_ten",
        "description": (
            "USCIS rounds every published count to the nearest 10 (to 100 in "
            "the 2017-09-04 release), so a value that is not a multiple of 10 "
            "is a misread cell (a footnote digit, a wrong row), not data."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_active_recipients IS NOT NULL "
            "AND num_active_recipients % 10 <> 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "known_gaps_not_published",
        "description": (
            "The fiscal quarters with no USCIS release ("
            + "; ".join(f"FY{y} {q}: {why}" for (y, q), why in EXPECTED_GAPS.items())
            + ") must have no row - the series breaks there, with no zero and "
            "no interpolated value."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE "
        + " OR ".join(
            f"(year = {y} AND quarter = '{q}')" for y, q in sorted(EXPECTED_GAPS)
        ),
        "mustBe": 0,
    },
]


def fiscal_quarter_of(snap: date) -> tuple[int, str]:
    """Federal fiscal (year, quarter) containing a snapshot date."""
    return snap.year + (snap.month >= 10), FISCAL_QUARTER_BY_MONTH[f"{snap.month:02d}"]


# `as_of_date` -> its federal fiscal (year, quarter), in SQL, independent of
# FISCAL_QUARTER_BY_MONTH: October-December is q1 of the NEXT calendar year.
_SQL_MONTH = "EXTRACT(month FROM as_of_date)"
AS_OF_IN_QUARTER_CHECK: dict = {
    "name": "as_of_date_in_fiscal_quarter",
    "description": (
        "Each row's as_of_date falls inside its own federal fiscal (year, "
        "quarter): October-December is q1 of the next calendar year, "
        "January-March q2, April-June q3, July-September q4."
    ),
    "dimension": "consistency",
    "query": (
        "SELECT COUNT(*) FROM {object} WHERE as_of_date IS NULL "
        f"OR year <> EXTRACT(year FROM as_of_date) + CASE WHEN {_SQL_MONTH} >= 10 "
        "THEN 1 ELSE 0 END "
        f"OR quarter <> CASE WHEN {_SQL_MONTH} >= 10 THEN 'q1' "
        f"WHEN {_SQL_MONTH} <= 3 THEN 'q2' WHEN {_SQL_MONTH} <= 6 THEN 'q3' "
        "ELSE 'q4' END"
    ),
    "mustBe": 0,
}


def as_of_release_check() -> dict:
    """Authored SQL pinning each quarter's as_of_date to its release date.

    The expected date of a fiscal quarter is the LATEST `EXPECTED_SERIES`
    snapshot inside it (the later-snapshot-wins rule), so a row carrying a
    superseded snapshot's date, any date USCIS did not publish, or no date
    at all, fails.
    """
    latest: dict[tuple[int, str], date] = {}
    for snap in EXPECTED_SERIES:
        cell = fiscal_quarter_of(snap)
        latest[cell] = max(snap, latest.get(cell, snap))
    values = ", ".join(
        f"({y}, '{q}', DATE '{d.isoformat()}')" for (y, q), d in sorted(latest.items())
    )
    return {
        "name": "as_of_date_matches_release",
        "description": (
            "Each row's as_of_date is its fiscal quarter's published USCIS "
            "release date (the later snapshot where a quarter held two), pinned "
            "from the expected series."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} AS g LEFT JOIN "
            f"(VALUES {values}) AS e(year, quarter, as_of_date) "
            "ON g.year = e.year AND g.quarter = e.quarter "
            # IS DISTINCT FROM, not <>: a NULL gold date must fail here too.
            "WHERE e.as_of_date IS NULL "
            "OR g.as_of_date IS DISTINCT FROM e.as_of_date"
        ),
        "mustBe": 0,
    }


def quarter_coverage_check() -> dict:
    """Authored SQL pinning the exact (year, quarter) grid gold must hold.

    The expected cells are the fiscal quarters of `EXPECTED_SERIES` (one per
    quarter with a release, later snapshot winning), so this is independent of
    what the transform happened to read. Every cell must hold exactly one row,
    and no other cell may appear: a dropped published quarter, a duplicate, or
    a filled-in gap all fail. The grid must equal the first-to-last span minus
    `EXPECTED_GAPS`, the same rule `series_gaps()` enforces at run time.
    """
    cells = sorted({fiscal_quarter_of(d) for d in EXPECTED_SERIES})
    span = [
        (y, q)
        for y in range(cells[0][0], cells[-1][0] + 1)
        for q in QUARTER_VALUES
        if cells[0] <= (y, q) <= cells[-1]
    ]
    if set(span) - set(EXPECTED_GAPS) != set(cells) or set(cells) & set(EXPECTED_GAPS):
        raise ValueError(
            "EXPECTED_SERIES quarters and EXPECTED_GAPS do not partition the "
            f"FY{cells[0][0]} {cells[0][1]} - FY{cells[-1][0]} {cells[-1][1]} span"
        )
    values = ", ".join(f"({y}, '{q}')" for y, q in cells)
    return {
        "name": "quarter_coverage_matches_releases",
        "description": (
            f"Exactly one row for each of the {len(cells)} fiscal quarters with "
            f"a USCIS release from FY{cells[0][0]} {cells[0][1]} to "
            f"FY{cells[-1][0]} {cells[-1][1]}, and no row for any other quarter "
            "(the known gaps included): a missing published quarter, a "
            "duplicate, or a filled-in gap fails."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.n FROM "
            f"(VALUES {values}) AS e(year, quarter) FULL OUTER JOIN (SELECT year, "
            "quarter, COUNT(*) AS n FROM {object} GROUP BY year, quarter) AS g "
            "ON e.year = g.year AND e.quarter = g.quarter) "
            "WHERE extra OR n IS NULL OR n <> 1"
        ),
        "mustBe": 0,
    }


def emit_contract(
    published: pl.DataFrame, superseded: list[dict], gaps: list[tuple[int, str]]
) -> None:
    """Write the ODCS contract; every date and gap is derived from the data."""
    by_date = published.sort("as_of_date")
    first, last = by_date.row(0, named=True), by_date.row(-1, named=True)
    gap_names = " and ".join(f"FY{y} {q}" for y, q in gaps)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="Active DACA Recipients in Georgia",
        summary=(
            "Georgia residents holding an active DACA grant, as counted by USCIS "
            "on irregular release dates from September 2017 to April 2019 and at "
            f"federal fiscal quarter-ends since; {gap_names} have no release."
        ),
        description=(
            "Number of Georgia residents holding Deferred Action for Childhood "
            "Arrivals (DACA) on each snapshot date, from U.S. Citizenship and "
            "Immigration Services' Active DACA Recipients reports: the Georgia "
            "row of the State or Territory of Residence table, one row per "
            "federal fiscal quarter with a release, from "
            f"FY{first['year']} {first['quarter']} (as of {first['as_of_date']}) "
            f"to FY{last['year']} {last['quarter']} (as of {last['as_of_date']}); "
            f"{gap_names} have no release. Before June 2019 USCIS released at "
            "irregular month-ends, each placed in the fiscal quarter containing "
            "it. A point-in-time stock, rounded by USCIS to the nearest 10."
        ),
        usage=(
            "Star-schema fact table at Georgia statewide grain only (county_fips "
            "is always NULL). Filter or order by year (federal fiscal year) and "
            "quarter; chart the rows as points in time, leaving the missing "
            "quarters as gaps. Read directly with DuckDB over Parquet."
        ),
        columns=contract_columns(published),
        source=(
            "U.S. Citizenship and Immigration Services (USCIS) - Active DACA "
            "Recipients reports, Immigration and Citizenship Data"
        ),
        source_url=SOURCE_URL,
        update_frequency="quarterly",
        year_range=(first["year"], last["year"]),
        limitations=build_limitations(published, superseded, gaps),
        # Georgia is never 'D', so no served cell is a suppression NULL.
        suppressed_to_null=False,
        zero_is_real=True,
        quality_checks=[
            *QUALITY_CHECKS,
            quarter_coverage_check(),
            AS_OF_IN_QUARTER_CHECK,
            as_of_release_check(),
        ],
        default_detail="states",
        version=CONTRACT_VERSION,
        non_additive=[
            {
                "column": "quarter",
                "reason": (
                    "Each quarter is a point-in-time count of active recipients: the "
                    "same people are counted in every snapshot, so quarters never add "
                    "up to a yearly total."
                ),
            }
        ],
        search_aliases={
            "en": [
                "dreamers",
                "DACA holders",
                "deferred action",
                "childhood arrivals",
                "undocumented youth",
                "immigrant youth",
                "young migrants",
                "DACA beneficiaries",
                "immigration relief",
                "deportation protection",
            ],
            "es": [
                "dreamers",
                "soñadores",
                "beneficiarios de DACA",
                "acción diferida",
                "llegados en la infancia",
                "jóvenes indocumentados",
                "jóvenes inmigrantes",
                "jóvenes migrantes",
                "alivio de inmigración",
                "protección contra deportación",
            ],
        },
    )


def record_provenance_notes(
    manifest: TransformManifest,
    published: pl.DataFrame,
    superseded: list[dict],
    gaps: list[tuple[int, str]],
    filename_labels: dict,
    accounting: dict[str, dict],
) -> None:
    """Per-snapshot provenance, the dropped/skipped files and the exclusions."""
    manifest.add_note(
        "snapshot_series",
        [
            {
                "fiscal_year": r["year"],
                "quarter": r["quarter"],
                "as_of_date": r["as_of_date"].isoformat(),
                "georgia": r["georgia"],
                "national_total_parse_check": r["total"],
                "source_file": r["file"],
                "era": r["era"],
                "cross_checked_against": accounting[r["file"]].get(
                    "cross_checked_against", []
                ),
            }
            for r in published.sort("as_of_date").iter_rows(named=True)
        ],
    )
    manifest.add_note("superseded_snapshots", superseded)
    manifest.add_note(
        "series_gaps",
        {f"FY{y} {q}": EXPECTED_GAPS[(y, q)] for y, q in gaps},
    )
    manifest.add_note("filename_fiscal_quarter_labels_agree", filename_labels)
    manifest.add_note("file_accounting", dict(sorted(accounting.items())))
    manifest.add_note(
        "not_published",
        {
            "atlanta_cbsa_row": (
                "Atlanta-Sandy Springs-Roswell, GA (CBSA table) - the immigration "
                "domain has no CBSA key; named in limitations"
            ),
            "national_only_tables": (
                "country of birth, sex, age, marital status, expiration month - "
                "no Georgia cross exists"
            ),
            "application_tables": (
                "Number with Renewal Pending (2019-2020 expiration tables) and "
                "the era-3 I-821D receipts/pending tables - application counts"
            ),
            "d_suppressed_georgia_cells": int(published["georgia"].null_count()),
            "read_loss_by_format": (
                "csv: read_bronze_file, loss reconciled to quoted line breaks; "
                "xlsx: whole-sheet read, raw == parsed; pdf: no row structure, "
                "completeness proven by EXPECTED_SERIES"
            ),
        },
    )
    manifest.add_note(
        "era_layouts", {era: layout.note for era, layout in ERA_LAYOUTS.items()}
    )


# =============================================================================
# 10. Pipeline
# =============================================================================


def read_all_files(
    manifest: TransformManifest, accounting: dict[str, dict]
) -> pl.DataFrame:
    """Every bronze file through transform_file(); the readings, cast."""
    raw = []
    for path in list_bronze_files(BRONZE_DIR, extensions=BRONZE_EXTENSIONS):
        reading = transform_file(path, manifest, accounting)
        if reading is not None:
            raw.append(reading)
    readings = cast_readings(pl.DataFrame(raw))
    manifest.record_categorical(
        column="quarter",
        map_dict=FISCAL_QUARTER_BY_MONTH,
        bronze_series=readings["as_of_month"],
        gold_series=readings["quarter"],
    )
    return readings


def build_gold(published: pl.DataFrame) -> pl.DataFrame:
    """The published snapshots as gold rows, guarded, deduped and checked."""
    # Gold shape: Georgia statewide rows.
    combined = harmonize_columns(
        [
            published.with_columns(
                pl.col("georgia").alias("num_active_recipients"),
                pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
                pl.lit("state").alias("detail_level"),
            ).select([*STANDARD_COLUMNS, "as_of_ordinal"])
        ],
        STANDARD_COLUMNS,
        TARGET_TYPES,
    )[0]

    # Guard, then dedup. Tie-break: highest as_of_ordinal (the later
    # snapshot) wins - the rule drop_superseded_snapshots already applied
    # explicitly, so this is a safety net and removes nothing.
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    combined = deduplicate_by_levels(
        combined, {"state": STATE_KEYS}, sort_col="as_of_ordinal"
    ).drop("as_of_ordinal")
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # §4b: no masks - every value is a published figure asserted exactly.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(
        combined,
        required_non_null=["year", "quarter", "as_of_date", "detail_level"],
        log_only=False,
    )
    suppressed = combined["num_active_recipients"].null_count()
    if suppressed:
        raise ValueError(
            f"{suppressed} Georgia value(s) are 'D'; the contract says "
            "suppressed_to_null=False - revisit before publishing"
        )
    return combined


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    require_pdftotext()
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read every bronze file; classify it and pull its Georgia reading.
    accounting: dict[str, dict] = {}
    readings = read_all_files(manifest, accounting)
    filename_labels = check_filename_quarters(accounting)

    # 2. One reading per snapshot, asserted against the expected series; then
    #    one snapshot per fiscal quarter (later wins, module docstring).
    snapshots = resolve_companions(readings, manifest, accounting)
    assert_expected_series(snapshots)
    published, superseded = drop_superseded_snapshots(snapshots, manifest, accounting)
    for row in published.iter_rows(named=True):
        accounting[row["file"]].update(
            role="published",
            fiscal_year=row["year"],
            quarter=row["quarter"],
        )
    gaps = series_gaps(published)
    if set(gaps) != set(EXPECTED_GAPS):
        raise ValueError(f"Series gaps {gaps} differ from EXPECTED_GAPS")

    # 3-4. Gold shape, collision guard, dedup safety net, geography nulling.
    combined = build_gold(published)

    # 5. Manifest, export.
    record_provenance_notes(
        manifest, published, superseded, gaps, filename_labels, accounting
    )
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 6. Contract.
    emit_contract(published, superseded, gaps)

    # 7. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
