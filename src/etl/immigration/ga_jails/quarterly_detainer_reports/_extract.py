"""Read the § 42-4-16 quarterly jail reports out of their source documents.

There are no bronze *columns* here. The bronze is 323 filings that 91 Georgia
sheriffs and county governments each laid out their own way, in five file
formats, and this module is the parser that turns each one into the five
statutory counts of O.C.G.A. § 42-4-16(a)(1)-(5).

Two extraction paths, because the corpus has two kinds of document:

* **Machine-readable text** - PDFs with a text layer (`pdftotext -layout`),
  saved HTML pages, Excel workbooks, and one Word document. These parse
  deterministically and reliably, and the transform *asserts* that the parse
  agrees with the verified readings (see below).
* **Scans and photographs** - 162 of the 296 PDFs carry no text layer, and
  four filings are standalone JPGs. Tesseract reads these, but not well
  enough to publish: the bronze structure doc's ETL consideration 2 records
  the failure mode, and it reproduces here - Appling's 42 KB JPG OCRs its five
  statutory values as ``aad``, ``1``, ``"``, an empty cell and ``b``. For
  these the OCR text is **advisory only**; the published figures come from
  ``readings.csv``, transcribed from the rendered page by a vision pass.

Label matching is by **full label**, never by keyword. Hartwell Municipal
Jail's form opens ``Number of Criminal Aliens Booked: 1``, which a parser
keyed on "booked" would publish as that jail's quarterly booking total
(bronze structure doc, ETL consideration 14). Patterns are tried
most-specific-first for the same reason: (a)(4) is matched before (a)(3)
because its label contains the word "Responses", and "Total Number of Inmates
Booked" before "Total Number of Inmates".

Usage (diagnostic - the transform imports the functions):

    uv run python -m src.etl.immigration.ga_jails.quarterly_detainer_reports._extract
"""

from __future__ import annotations

import html as html_module
import logging
import re
import shutil
import subprocess
import zipfile
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/immigration/ga_jails/quarterly_detainer_reports")

# Rendered pages + OCR text are cached here so a re-run does not re-render 296
# PDFs. Gitignored; delete it to force a fresh render.
CACHE_DIR = Path(".detainer-extract-cache")

# =============================================================================
# The five statutory fields
# =============================================================================

# Gold column <- O.C.G.A. § 42-4-16 paragraph.
FIELD_BOOKED = "num_inmates_booked"  # (a)(1)
FIELD_INQUIRIES = "num_lesc_inquiries"  # (a)(2)
FIELD_RESPONSES = "num_lesc_responses"  # (a)(3)
FIELD_ILLEGAL = "num_responses_illegal_alien"  # (a)(4)
FIELD_DETAINERS = "num_detainers"  # (a)(5)

STATUTORY_FIELDS = [
    FIELD_BOOKED,
    FIELD_INQUIRIES,
    FIELD_RESPONSES,
    FIELD_ILLEGAL,
    FIELD_DETAINERS,
]

# `alien` as OCR and county typists render it: Bartow prints "illegal allen",
# scans turn the l/i pair into almost anything. The canonical spelling is
# covered by the same class.
_ALIEN = r"a[l1i]{1,2}[ei]n"

# Label patterns, in match order. The list is ordered by specificity, not by
# statute order: a line is classified by the FIRST pattern that matches, so
# (a)(4) ("...Responses from LESC indicating...") has to be tried before
# (a)(3) ("...Responses Received from LESC"), and the longer booked labels
# before the shorter ones.
#
# Every wording in the bronze structure doc's "Label wording, by frequency"
# table appears here, plus the Family B / G / H variants. Matching is done on
# a normalized line (lowercased, punctuation and runs of whitespace collapsed)
# so OCR's punctuation damage does not defeat an otherwise correct read.
LABEL_PATTERNS: list[tuple[str, str]] = [
    # ---- (a)(4) responses indicating the inmate is an illegal alien --------
    (FIELD_ILLEGAL, r"responses?\b.*\bindicat\w*\b.*\billegal " + _ALIEN),
    (FIELD_ILLEGAL, r"responses?\b.*\bindicat\w*\b.*\bforeign.?born\b"),
    (FIELD_ILLEGAL, r"responses?\b.*\bfrom lesc\b.*\billegal"),
    (FIELD_ILLEGAL, r"immigration alien quer\w+ response as illegal " + _ALIEN),
    (FIELD_ILLEGAL, r"\billegal " + _ALIEN + r"\b.*\bresponses?\b"),
    (FIELD_ILLEGAL, r"responses?\s*\(illegal\)"),
    (FIELD_ILLEGAL, r"\bconfirmed illegal\b"),
    # ---- (a)(5) immigration detainers issued by ICE ------------------------
    (FIELD_DETAINERS, r"\bimmigration detainers?\b"),
    (FIELD_DETAINERS, r"\bice detainers?\b"),
    (FIELD_DETAINERS, r"\bdetainers?\b.*\bissued\b"),
    (FIELD_DETAINERS, r"\bdetainers?\b.*\busdhs\b"),
    (FIELD_DETAINERS, r"\bdetainers?\b.*\b(placed|lodged)\b"),
    (FIELD_DETAINERS, r"\bdetainers?\b.*\bimmigration (and|&) customs\b"),
    (FIELD_DETAINERS, r"\bdetainers?\s*/\s*confirmations?\b"),
    (FIELD_DETAINERS, r"\bholds? placed by ice\b"),
    (FIELD_DETAINERS, r"\bice holds?\b"),
    (FIELD_DETAINERS, r"\bdetainers?\b(?!.*\breceived from\b)"),
    (FIELD_ILLEGAL, r"\bundocumented aliens?\b"),
    (FIELD_ILLEGAL, r"responses?\b.*\bhere illegally\b"),
    (FIELD_ILLEGAL, r"^confirmations?\b"),
    # ---- (a)(2) inquiries made to the LESC ---------------------------------
    (FIELD_INQUIRIES, r"\binquir\w+\b.*\blaw enforcement support cent\w*\b"),
    (FIELD_INQUIRIES, r"\binquir\w+\b.*\bmade to lesc\b"),
    (FIELD_INQUIRIES, r"\blesc inquir\w+\b"),
    (FIELD_INQUIRIES, r"\binquir\w+\b.*\bto lesc\b"),
    (FIELD_INQUIRIES, r"\binquiries to lesc\b"),
    (FIELD_INQUIRIES, r"\bimmigration alien quer\w+\b"),
    (FIELD_INQUIRIES, r"\b(ice|lesc) inquir\w+\b"),
    (FIELD_INQUIRIES, r"^inquir\w+\b"),
    (FIELD_INQUIRIES, r"^(total )?number of inquir\w+"),
    (FIELD_INQUIRIES, r"^# of lesc inquir\w+"),
    # ---- (a)(3) responses received from the LESC ---------------------------
    (FIELD_RESPONSES, r"\bresponses?\b.*\breceived\b.*\blesc\b"),
    (FIELD_RESPONSES, r"\bresponses?\b.*\bfrom lesc\b"),
    (FIELD_RESPONSES, r"\bresponses?\b.*\breceived\b"),
    (FIELD_RESPONSES, r"^responses?\b"),
    (FIELD_RESPONSES, r"^(total )?number of responses?\b"),
    (FIELD_RESPONSES, r"^# of lesc responses?\b"),
    # ---- (a)(1) total inmates booked ---------------------------------------
    # `booked into fcj` is Forsyth's wording; the date-range wording is
    # Family B's jail-management-system printout; `people booked` is Houston's.
    (FIELD_BOOKED, r"\b(total )?number of inmates booked\b"),
    (
        FIELD_BOOKED,
        r"\b(total )?number of (people|persons|individuals|detainees) booked\b",
    ),
    (FIELD_BOOKED, r"\btotal number of inmates\b"),
    (FIELD_BOOKED, r"\btotal (number of )?inmates? booked\b"),
    (FIELD_BOOKED, r"\binmates? booked\b"),
    (FIELD_BOOKED, r"\bbooked into fcj\b"),
    (FIELD_BOOKED, r"\btotal bookings?\b"),
    (FIELD_BOOKED, r"^persons booked\b"),
]

# Canonical labels for the OCR fallback (see `skeleton`). Tried only when no
# regex matched, because a scanned form's text layer swaps l/i/1 and o/0 inside
# words - `TotaI Number of lnmates Booked` is Chatham's actual text layer.
CANONICAL_LABELS: list[tuple[str, str]] = [
    (
        FIELD_ILLEGAL,
        "number of responses from lesc indicating inmate is an illegal alien",
    ),
    (FIELD_ILLEGAL, "total number of lesc responses indicating illegal alien"),
    (FIELD_DETAINERS, "total number of immigration detainers issued by usdhs"),
    (FIELD_DETAINERS, "total number of immigration detainers issued"),
    (FIELD_DETAINERS, "total number of ice detainers issued"),
    (
        FIELD_INQUIRIES,
        "number of inquiries made to law enforcement support center lesc",
    ),
    (FIELD_INQUIRIES, "total number of lesc inquiries"),
    (FIELD_RESPONSES, "number of responses received from lesc"),
    (FIELD_RESPONSES, "total number of lesc responses received"),
    (FIELD_BOOKED, "number of inmates booked"),
    (FIELD_BOOKED, "total number of inmates booked"),
]

# Labels that LOOK like a statutory row and are not. Checked before
# LABEL_PATTERNS; a line matching one of these is discarded outright rather
# than mis-assigned.
#
# - "criminal aliens booked" is Hartwell's non-statutory denominator.
# - "foreign born" is Cherokee's extra row.
# - "warrants for removal" is Forsyth's extra column.
# - The § 42-4-16(a)(1) through (5) compliance heading repeats the word
#   "compliance", not a field, but sidebar prose can echo a label.
DECOY_PATTERNS: list[str] = [
    r"\bcriminal aliens? booked\b",
    r"^(?!.*respons).*\bforeign.?born (inmates?|nationals?)\b",
    r"^(?!.*respons).*\bforeign nationals? booked\b",
    r"\bplace of birth\b",
    r"\bmonthly jail booking\b",
    r"\barrest report\b",
    r"\bwarrants? for removal\b",
    r"\bcountry of citizenship\b",
    r"\bhome country\b",
    r"\bo\.?c\.?g\.?a\.?\b.*\bthrough\b",
    r"\bunder penalty of law\b",
    r"\bcertify compliance\b",
    r"\btaken into (ice )?custody\b",
    r"\bpicked up by ice\b",
    r"\byear to date\b",
    r"\bannual total\b",
    r"\bnotification of advanced release\b",
    # The § 42-4-16(a) recitation. Several counties reprint the statute above
    # their own numbers, and its paragraphs read exactly like field labels -
    # `(4) The total number of responses as provided for in paragraph (3) of
    # this subsection ...` would otherwise publish 3 as the illegal-alien
    # count. These phrases appear only in the recitation, never in a data row.
    r"\bof this subsection\b",
    r"\bparagraph \(\d\)",
    r"\bmunicipal detention facility\b",
    r"\bas such term is\b",
    r"\bshall prepare and post\b",
    r"\bsworn affidavit\b",
    r"\bmost recent quarter:",
]

_DECOY_RE = re.compile("|".join(DECOY_PATTERNS))
_COMPILED_LABELS = [(field_, re.compile(pat)) for field_, pat in LABEL_PATTERNS]

# =============================================================================
# Normalization
# =============================================================================

# OCR renders the checkbox glyphs many ways; these are the observed forms of a
# TICKED box. An unticked box is a bare square, an empty pair of brackets, or
# the letter O/C/D that Tesseract substitutes for one.
_CHECKED_MARKS = ("☒", "☑", "▣", "■", "[x]", "(x)", "xx")

_NUMBER_RE = re.compile(r"(?<![\w.])(\d{1,3}(?:,\d{3})+|\d+)(?!\w)")

# A leading list marker - `(1) `, `1. `, `5) `, `• 3. ` - is the paragraph
# number, never the value. Stripping it before number extraction is what stops
# Houston's `1. The total number of people booked ... was 1,620` from being
# read as 1 and Carroll's reprinted statute from being read at all.
_LIST_MARKER_RE = re.compile(r"^\s*[•\-\*]?\s*[\(\[]?(\d{1,2})[\)\].:]\s+")

# A line naming a month, a quarter or a bare year states the reporting
# period; its trailing number is a date, never a count. Twiggs' heading
# `MONTH: Apr. 2026 thru June 2026` sits directly under a statutory label.
_PERIOD_LINE_RE = re.compile(
    r"\b(month|quarter|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\w*\b"
)

# Character confusions Tesseract and flattened-PDF text layers make inside
# words. Both the observed line and the canonical label go through this, so a
# consistent substitution cancels out: `TotaI Number of lnmates` and `Total
# Number of Inmates` reduce to the same skeleton.
_SKELETON_MAP = str.maketrans(
    {
        "l": "i",
        "1": "i",
        "|": "i",
        "!": "i",
        "0": "o",
        "5": "s",
        "$": "s",
        "6": "b",
        "9": "g",
        "q": "g",
        "2": "z",
        "4": "a",
        "3": "e",
        "7": "t",
        "8": "b",
    }
)


def skeleton(text: str) -> str:
    """OCR-tolerant form of a label: confusable characters folded, rest dropped."""
    return re.sub(r"[^a-z]", "", text.lower().translate(_SKELETON_MAP))


def normalize(text: str) -> str:
    """Lowercase, strip punctuation noise, collapse whitespace.

    Applied to a single line before label matching. Keeps digits, letters and
    the few separators that carry meaning (``/`` in "Detainers /
    Confirmations", ``&`` in "Immigration & Customs Enforcement", ``(`` for
    "(LESC)"), so a pattern can still anchor on them.
    """
    text = html_module.unescape(text)
    text = text.replace("’", "'").replace("‘", "'")
    text = text.replace("“", '"').replace("”", '"')
    text = text.lower()
    # OCR frequently reads a lowercase L as a 1 inside a word, and § as $.
    text = re.sub(r"[^a-z0-9/&()'\s.,:-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def parse_int(token: str) -> int | None:
    """Parse ``1,234`` / ``12`` into an int, or None."""
    try:
        return int(token.replace(",", ""))
    except (TypeError, ValueError):
        return None


def trailing_number(line: str) -> int | None:
    """The last standalone integer on a line, which is where the value sits.

    Every layout in the corpus puts the count to the RIGHT of its label - a
    table's ``#`` column, a colon, or a run of dot leaders. Taking the last
    number rather than the first is what stops ``O.C.G.A. § 42-4-16(a)(1)
    through (5)`` style label noise and ``Quarter 1 (January...)`` from being
    read as a value.
    """
    matches = _NUMBER_RE.findall(line)
    if not matches:
        return None
    return parse_int(matches[-1])


# =============================================================================
# Text acquisition, per file format
# =============================================================================


def _run(cmd: list[str], **kwargs) -> str:
    """Run a command, returning stdout ('' on failure)."""
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, timeout=300, check=False, **kwargs
        )
    except (subprocess.TimeoutExpired, OSError) as exc:  # pragma: no cover
        logger.warning("command failed: %s (%s)", " ".join(cmd[:2]), exc)
        return ""
    return proc.stdout or ""


def pdf_text_layer(path: Path) -> str:
    """`pdftotext -layout` output, preserving the column geometry."""
    return _run(["pdftotext", "-layout", "-nopgbrk", str(path), "-"])


def render_page(path: Path, dpi: int = 300) -> Path | None:
    """Render page 1 of a PDF (or copy an image) to a grayscale PNG.

    The PNG is what the vision verification pass reads, and what OCR runs on.
    Cached under ``CACHE_DIR/rendered``.
    """
    out_dir = CACHE_DIR / "rendered"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{path.stem}.png"
    if target.exists():
        return target
    if path.suffix.lower() == ".pdf":
        _run(
            [
                "pdftoppm",
                "-r",
                str(dpi),
                "-gray",
                "-png",
                "-singlefile",
                "-f",
                "1",
                "-l",
                "1",
                str(path),
                str(target.with_suffix("")),
            ]
        )
        return target if target.exists() else None
    if path.suffix.lower() in {".jpg", ".jpeg", ".png", ".gif", ".tif", ".tiff"}:
        try:
            from PIL import Image

            with Image.open(path) as img:
                img.convert("L").save(target)
        except Exception as exc:  # pragma: no cover - Pillow is a hard dep
            logger.warning("could not render %s: %s", path.name, exc)
            return None
        return target
    return None


def pdf_page_count(path: Path) -> int:
    """Number of pages in a PDF (1 on failure)."""
    info = _run(["pdfinfo", str(path)])
    match = re.search(r"^Pages:\s+(\d+)", info, re.MULTILINE)
    return int(match.group(1)) if match else 1


def ocr_text(path: Path) -> str:
    """Tesseract's read of the rendered page, cached.

    ``--psm 6`` ("a single uniform block of text") keeps a label and its value
    on one output line far more often than the default segmentation, which is
    the whole game for this corpus: the documented failure mode is a value
    landing on a different line from its label.
    """
    cache = CACHE_DIR / "ocr"
    cache.mkdir(parents=True, exist_ok=True)
    cached = cache / f"{path.stem}.txt"
    if cached.exists():
        return cached.read_text(encoding="utf-8", errors="replace")
    if not shutil.which("tesseract"):  # pragma: no cover
        return ""
    pieces: list[str] = []
    pages = pdf_page_count(path) if path.suffix.lower() == ".pdf" else 1
    for page in range(1, min(pages, 4) + 1):
        rendered = _render_specific_page(path, page)
        if rendered is None:
            continue
        pieces.append(_run(["tesseract", str(rendered), "-", "--psm", "6"]))
    text = "\n".join(pieces)
    cached.write_text(text, encoding="utf-8")
    return text


def _render_specific_page(path: Path, page: int) -> Path | None:
    """Render one page of a PDF (page 1 is what ``render_page`` returns)."""
    if path.suffix.lower() != ".pdf":
        return render_page(path)
    if page == 1:
        return render_page(path)
    out_dir = CACHE_DIR / "rendered"
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"{path.stem}_p{page}.png"
    if target.exists():
        return target
    _run(
        [
            "pdftoppm",
            "-r",
            "300",
            "-gray",
            "-png",
            "-singlefile",
            "-f",
            str(page),
            "-l",
            str(page),
            str(path),
            str(target.with_suffix("")),
        ]
    )
    return target if target.exists() else None


def html_text(path: Path) -> str:
    """Visible text of a saved page, with tables flattened to ``label | v | v``.

    The HTML publishers keep the numbers in a real ``<table>``, and three of
    them accumulate several quarters as extra columns, so a row has to survive
    as a row: the pipe-joined cells let the multi-period reader pick the Nth
    value off the same line the label is on.
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(
        path.read_text(encoding="utf-8", errors="replace"), "html.parser"
    )
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    lines: list[str] = []
    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
            if any(cells):
                lines.append(" | ".join(cells))
        table.decompose()

    remainder = soup.get_text("\n", strip=True)
    lines.extend(ln for ln in remainder.splitlines() if ln.strip())
    return "\n".join(lines)


def xlsx_text(path: Path) -> str:
    """Cell text of every worksheet, one row per line, pipe-joined.

    ``data_only=True`` so the cached result of the few SUM formulas in the
    older Bartow workbooks is visible rather than the formula string.
    """
    import openpyxl

    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    lines: list[str] = []
    for sheet in workbook.worksheets:
        for row in sheet.iter_rows(values_only=True):
            cells = ["" if v is None else str(v).strip() for v in row]
            if any(cells):
                lines.append(" | ".join(c for c in cells if c))
    workbook.close()
    return "\n".join(lines)


def docx_text(path: Path) -> str:
    """Paragraph and table text of a .docx, straight from the document XML."""
    with zipfile.ZipFile(path) as archive:
        xml = archive.read("word/document.xml").decode("utf-8", errors="replace")
    xml = re.sub(r"</w:(p|tr)>", "\n", xml)
    xml = re.sub(r"</w:tc>", " | ", xml)
    text = re.sub(r"<[^>]+>", "", xml)
    return "\n".join(
        html_module.unescape(ln).strip() for ln in text.splitlines() if ln.strip()
    )


# A PDF text layer this short is a scan's stray artifacts, not the document.
_TEXT_LAYER_MIN_CHARS = 40


def has_exact_text(path: Path) -> bool:
    """True when the document's text is exact rather than OCR'd.

    HTML, XLSX and DOCX always are. A PDF is only if it carries a real text
    layer - which is not the same as being born digital: several counties post
    a scan that someone has already run OCR over, so the "text layer" is the
    same damaged characters (`TotaI Number of lnmates Booked`). Those are
    listed in the transform's PARSER_BLIND rather than detected here.
    """
    suffix = path.suffix.lower()
    if suffix in {".html", ".htm", ".xlsx", ".docx"}:
        return True
    if suffix != ".pdf":
        return False
    return len(re.sub(r"\W", "", pdf_text_layer(path))) >= _TEXT_LAYER_MIN_CHARS


@lru_cache(maxsize=None)
def document_text(path_str: str) -> tuple[str, str]:
    """Best available text for a document, and how it was obtained.

    Returns ``(text, method)`` where method is one of ``pdftotext``, ``ocr``,
    ``html``, ``xlsx``, ``docx``. A PDF whose text layer yields fewer than
    ~40 word characters is a scan and falls through to OCR - the same rule the
    acquisition sweep used, so ``text_extraction`` in ``report_index.csv``
    stays comparable.
    """
    path = Path(path_str)
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        text = pdf_text_layer(path)
        if len(re.sub(r"\W", "", text)) >= _TEXT_LAYER_MIN_CHARS:
            return text, "pdftotext"
        return ocr_text(path), "ocr"
    if suffix in {".html", ".htm"}:
        return html_text(path), "html"
    if suffix == ".xlsx":
        return xlsx_text(path), "xlsx"
    if suffix == ".docx":
        return docx_text(path), "docx"
    if suffix in {".jpg", ".jpeg", ".png", ".gif", ".tif", ".tiff"}:
        return ocr_text(path), "ocr"
    return "", "unreadable"


# =============================================================================
# Parsing
# =============================================================================


@dataclass
class FieldRead:
    """One statutory count, with the line it came from."""

    value: int | None
    evidence: str


@dataclass
class ParsedReport:
    """Everything the parser could read out of one filing period."""

    file: str
    method: str
    values: dict[str, int | None] = field(default_factory=dict)
    evidence: dict[str, str] = field(default_factory=dict)
    stated_year: int | None = None
    stated_quarter: int | None = None
    period_evidence: str = ""
    notes: list[str] = field(default_factory=list)

    @property
    def complete(self) -> bool:
        return all(self.values.get(f) is not None for f in STATUTORY_FIELDS)


_CANONICAL_SKELETONS = [(f, skeleton(label)) for f, label in CANONICAL_LABELS]


def matches_any_label(line: str) -> bool:
    """True if a normalized line looks like a statutory label at all.

    Used to decide whether a following line is a continuation of the label
    above it (safe to take a value from) or the next label (not safe) - the
    documented OCR failure is exactly this pairing going wrong.
    """
    return any(pattern.search(line) for _, pattern in _COMPILED_LABELS)


def classify_line(line: str) -> str | None:
    """Which statutory field, if any, a normalized line labels."""
    if not line or _DECOY_RE.search(line):
        return None
    for field_, pattern in _COMPILED_LABELS:
        if pattern.search(line):
            return field_
    return _classify_by_skeleton(line)


def _classify_by_skeleton(line: str) -> str | None:
    """OCR fallback: fuzzy-match the line against the canonical labels.

    Only reached when no regex matched. A ratio of 0.86 was the lowest value
    at which no non-label line in the corpus was claimed by a field.
    """
    import difflib

    observed = skeleton(line)
    if len(observed) < 12:
        return None
    best_field, best_ratio = None, 0.0
    for field_, canon in _CANONICAL_SKELETONS:
        if canon in observed:
            return field_
        ratio = difflib.SequenceMatcher(None, observed, canon).ratio()
        if ratio > best_ratio:
            best_field, best_ratio = field_, ratio
    return best_field if best_ratio >= 0.86 else None


def parse_values(text: str, *, column: int = 0) -> dict[str, FieldRead]:
    """Read the five statutory counts out of a document's text.

    ``column`` picks which value to take when a line carries several - the
    accumulated HTML tables put one quarter per column, so column 0 is the
    first displayed period, column 1 the second, and so on. For every other
    layout there is one value per line and ``column`` is ignored.

    A label whose line carries no number is looked up on the following two
    lines, but ONLY if those lines are bare numbers: that is the standard
    form's flattened variant (label column and value column extracted as
    separate blocks), and requiring a bare number stops the parser from
    stealing the next label's value, which is the documented OCR failure.
    """
    out: dict[str, FieldRead] = {}
    raw_lines = [ln for ln in text.splitlines()]
    normalized = [normalize(ln) for ln in raw_lines]

    for idx, norm in enumerate(normalized):
        field_ = classify_line(norm)
        if field_ is None or field_ in out:
            continue

        raw = raw_lines[idx]
        # A pipe-joined table row: label in cell 0, one value per period cell.
        if "|" in raw:
            cells = [c.strip() for c in raw.split("|")]
            values = [trailing_number(c) for c in cells[1:]]
            values = [v for v in values if v is not None]
            if values:
                pick = values[column] if column < len(values) else None
                if pick is not None:
                    out[field_] = FieldRead(pick, raw.strip())
                    continue
        else:
            value = trailing_number(_LIST_MARKER_RE.sub("", raw))
            if value is not None:
                out[field_] = FieldRead(value, raw.strip())
                continue

        # No value on the label's own line. Look at the next two lines and take
        # a value only from a line that does not itself label a field - a bare
        # number (the flattened two-column form, and the .docx table's `| 12`
        # cell) or the tail of a wrapped label ("... Enforcement Division 19").
        for offset in (1, 2):
            if idx + offset >= len(raw_lines):
                break
            candidate = raw_lines[idx + offset].strip()
            if not candidate:
                continue
            bare = candidate.lstrip("|").strip()
            if re.fullmatch(r"\d{1,3}(?:,\d{3})*|\d+", bare):
                out[field_] = FieldRead(
                    parse_int(bare), f"{raw.strip()} -> {candidate}"
                )
                break
            candidate_norm = normalized[idx + offset]
            if matches_any_label(candidate_norm) or _PERIOD_LINE_RE.search(
                candidate_norm
            ):
                break
            value = trailing_number(candidate)
            if value is not None and candidate.rstrip().endswith(
                str(value).replace(",", "")[-1]
            ):
                out[field_] = FieldRead(value, f"{raw.strip()} -> {candidate}")
            break

    return out


# --- period ------------------------------------------------------------------

_YEAR_RE = re.compile(r"calendar year\s*:?\s*(20\d{2})")
_DATE_RANGE_RE = re.compile(
    r"from\s+(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})\s+to\s+(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})"
)
_MONTH_RANGE_RE = re.compile(
    r"\b(january|february|march|april|may|june|july|august|september|october|"
    r"november|december)\s+\d{1,2},?\s*(20\d{2}).{0,40}?\b(january|february|"
    r"march|april|may|june|july|august|september|october|november|december)\s+"
    r"\d{1,2},?\s*(20\d{2})"
)
_MONTHS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}


def quarter_of_month(month: int) -> int:
    return (month - 1) // 3 + 1


def _as_date(year: str | int, month: str | int, day: str | int):
    """Parse a loose (year, month, day) triple into a date, or None."""
    from datetime import date

    try:
        y, m, d = int(year), int(month), int(day)
    except (TypeError, ValueError):
        return None
    if y < 100:
        y += 2000
    if not (2020 <= y <= 2030 and 1 <= m <= 12):
        return None
    try:
        return date(y, m, min(max(d, 1), 28))
    except ValueError:
        return None


def _quarter_of_range(start, end) -> tuple[int, int] | None:
    """Place a printed reporting window on the calendar quarter it covers.

    The **midpoint**, not either endpoint, because both endpoints lie: Bartow
    writes its quarters half-open (`July 1, 2024 through October 1, 2024` is
    Q3, but the end date is in Q4 - reading the end date is what shifted five
    of its eight filings by a quarter in `report_index.csv`), and Gwinnett's
    windows are offset from the calendar entirely (`March 31, 2025, through
    June 28, 2025` is Q2, but the start date is in Q1). The midpoint of both
    is unambiguous.
    """
    if start is None:
        return None
    if end is None or end < start:
        return start.year, quarter_of_month(start.month)
    middle = start + (end - start) / 2
    return middle.year, quarter_of_month(middle.month)


def parse_period(text: str) -> tuple[int | None, int | None, str]:
    """Resolve (year, quarter) from a document's own text.

    Preference order is the one the acquisition sweep settled on and the
    bronze structure doc records (ETL consideration 4): a printed date range
    beats the ``Calendar Year`` field, which beats a ticked checkbox, which
    beats a heading. The URL path is never consulted - WordPress serves from
    the *upload* month, which mislabelled a run of filings by a full year.
    """
    lowered = normalize(text.replace("\n", " \n "))
    flat = " ".join(lowered.split())

    match = _DATE_RANGE_RE.search(flat)
    if match:
        start = _as_date(match.group(3), match.group(1), match.group(2))
        end = _as_date(match.group(6), match.group(4), match.group(5))
        placed = _quarter_of_range(start, end)
        if placed:
            return placed[0], placed[1], f"date_range:{match.group(0)}"

    match = _MONTH_RANGE_RE.search(flat)
    if match:
        start = _as_date(match.group(2), _MONTHS[match.group(1)], 1)
        end = _as_date(match.group(4), _MONTHS[match.group(3)], 28)
        placed = _quarter_of_range(start, end)
        if placed:
            return placed[0], placed[1], f"month_range:{match.group(0)}"

    year_match = _YEAR_RE.search(flat)
    year = int(year_match.group(1)) if year_match else None

    quarter = checked_quarter(text)
    evidence = []
    if year_match:
        evidence.append(f"calendar_year:{year}")
    if quarter:
        evidence.append(f"checkbox:q{quarter}")
    return year, quarter, "|".join(evidence)


def checked_quarter(text: str) -> int | None:
    """Which of the four quarter checkboxes is ticked, if the glyph survived.

    Only a single unambiguous tick counts. A flattened PDF routinely loses the
    glyph entirely, and OCR turns an empty box into ``O``/``C``/``D``/``1``,
    so a "best guess" here would be worse than none: the caller falls back to
    ``report_index.csv``, which recorded the sweep's resolved quarter and the
    field it came from.
    """
    found: set[int] = set()
    for line in text.splitlines():
        lowered = line.lower()
        quarter_match = re.search(r"quarter\s*([1-4])\b", lowered)
        if not quarter_match:
            continue
        prefix = line[: quarter_match.start()]
        if any(mark in prefix.lower() for mark in _CHECKED_MARKS):
            found.add(int(quarter_match.group(1)))
    return found.pop() if len(found) == 1 else None


def parse_report(path: Path, *, column: int = 0) -> ParsedReport:
    """Parse one bronze document into a ``ParsedReport``."""
    text, method = document_text(str(path))
    report = ParsedReport(file=path.name, method=method)
    if not text.strip():
        report.notes.append("no text extracted")
        return report

    reads = parse_values(text, column=column)
    for field_ in STATUTORY_FIELDS:
        read = reads.get(field_)
        report.values[field_] = read.value if read else None
        report.evidence[field_] = read.evidence if read else ""

    year, quarter, evidence = parse_period(text)
    report.stated_year = year
    report.stated_quarter = quarter
    report.period_evidence = evidence
    return report


# =============================================================================
# Diagnostic entry point
# =============================================================================


def _main() -> None:  # pragma: no cover - developer tool
    import csv
    import sys

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    index = BRONZE_DIR / "report_index.csv"
    rows = list(csv.DictReader(index.open()))
    writer = csv.writer(sys.stdout)
    writer.writerow(["file", "method", "year", "quarter", *STATUTORY_FIELDS, "notes"])
    for row in rows:
        parsed = parse_report(BRONZE_DIR / row["file"])
        writer.writerow(
            [
                parsed.file,
                parsed.method,
                parsed.stated_year,
                parsed.stated_quarter,
                *[parsed.values.get(f) for f in STATUTORY_FIELDS],
                ";".join(parsed.notes),
            ]
        )


if __name__ == "__main__":  # pragma: no cover
    _main()
