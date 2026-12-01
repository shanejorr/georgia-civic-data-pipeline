"""Shared reader for DPH's HIV Surveillance Summary Report PDFs (catalog B4).

The Georgia DPH HIV Epidemiology Unit publishes one "HIV Surveillance Summary
Report, Georgia" a year (data years 2019-2024, one PDF each, pinned to the
downloader's ``HIV_REPORTS``). Both HIV topics read the shared bronze
``health/dph/hiv_surveillance`` (structure doc there) through this module:

- ``health/dph/hiv_new_diagnoses`` (new HIV diagnoses in the year)
- ``health/dph/people_living_with_hiv`` (people with diagnosed HIV)

It knows the report layout, not the topics' gold shapes. Each transform picks
its measures, pins its own expected figures and records its own manifest
entries.

Interface (keep it stable; both transforms import it):

- :func:`report_paths` -> ``{data year: Path}``, the six PDFs, checked against
  the downloader's ``HIV_REPORTS`` (a missing or an extra PDF stops the run).
- :func:`report_lines` -> the report's ``pdftotext -layout`` lines (the
  immigration domain's shared ``pdf_layout_lines``; call
  :func:`require_pdftotext` once first).
- :func:`parse_county_table` -> :class:`CountyTable`: every row of the county
  table (Table 29 in 2019-2022, Table 35 in 2023-2024, found by content, not
  by page or number) with all four measures, as a DataFrame (one row per
  printed row: the 2023-2024 "Georgia (Total)" row, 18 public health
  districts, 159 counties), plus the candidate-line count for read-loss
  accounting. Columns: ``row_number``, ``level`` (``state`` / ``district`` /
  ``county``), ``label`` (as printed; a wrapped label joined), ``district_id``
  (``"1-1"`` ... ``"10"``; the county's district on county rows),
  ``county_name`` (the bare name, " County" / " Co." and the footnote digit
  stripped), ``footnote`` (the digit glued to a label, e.g. Stewart's ``4``),
  and per measure in :data:`COUNTY_MEASURES` (``diagnoses``, ``pwh``):
  ``{m}_n_raw`` / ``{m}_rate_raw`` (the printed tokens), ``{m}_n`` (Int64,
  NULL where ``<5``), ``{m}_n_censored`` (``<5``), ``{m}_rate`` (Float64, NULL
  where DPH printed ``-`` / ``--`` / ``---``) and ``{m}_rate_not_calculated``.
- :func:`district_county_sums` -> per district: the printed district count,
  the sum of its counties' printed counts and how many of them are ``<5``,
  for the district-vs-counties cross-check.
- :func:`table_titles` / :func:`find_table` / :func:`read_state_table`: the
  state-level tables (Table 1 diagnoses; Table 5 (2019-2022) / Table 8
  (2023-2024) people with HIV; and their by-group siblings), as
  :class:`StateTableRow` (section heading, row label, raw value tokens).
  Values are left as printed: one 2023 count is misprinted (Table 8 cisgender
  men "491,74"), so each transform strictly parses only the rows it uses.
- :func:`read_population_table` -> the general population by race and
  ethnicity (Table 30 / 31 / 37, from OASIS), ``{printed label: N}``.
- :data:`STATE_RACE_LABELS` / :data:`POPULATION_RACE_LABELS`: printed race
  and ethnicity labels -> the platform's ``demographic`` keys. DPH's groups
  are CDC's mutually exclusive race/ethnicity: Hispanic or Latino of any
  race, and every other group non-Hispanic (the population table says so
  outright; the surveillance tables say "Any Race" for Hispanic only). The
  2019-2021 tables print the combined ``Asian/Native Hawaiian/Pacific
  Islander`` bucket (``asian_pacific_islander``, §5b); 2022-2024 print
  ``Asian`` and ``Native Hawaiian/Pacific Islander`` separately.
- :func:`parse_count` / :func:`parse_rate`: strict token parsers.

Usage::

    from src.etl.health.dph._hiv import (
        parse_county_table, report_lines, report_paths, require_pdftotext,
    )

    require_pdftotext()
    paths = report_paths()
    table = parse_county_table(report_lines(paths[2024]), 2024)
    counties = table.rows.filter(pl.col("level") == "county")
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.etl.health.dph.download import HIV_PAGE, HIV_REPORTS
from src.etl.immigration._readers import pdf_layout_lines, require_pdftotext
from src.utils.crosswalks import add_county_fips
from src.utils.demographics import CANONICAL_DEMOGRAPHICS
from src.utils.transformers import TransformManifest

__all__ = [
    "BRONZE_DIR",
    "COUNTY_MEASURES",
    "CountyTable",
    "DISTRICT_IDS",
    "NUM_GEORGIA_COUNTIES",
    "POPULATION_RACE_LABELS",
    "STATE_LABEL",
    "STATE_RACE_LABELS",
    "StateTableRow",
    "TableTitle",
    "district_county_sums",
    "find_table",
    "parse_count",
    "parse_county_table",
    "parse_rate",
    "read_population_table",
    "read_state_table",
    "report_lines",
    "report_paths",
    "require_pdftotext",
    "table_titles",
]

BRONZE_DIR = Path("data/bronze/health/dph/hiv_surveillance")
NUM_GEORGIA_COUNTIES = 159

# The 18 public health districts in printed order, by their number (names
# change between reports: 3-1 Cobb/Douglas -> Cobb-Douglas, 3-4 East Metro
# (Lawrenceville) -> GNR, ...). District rows are cross-checks only: no
# health gold row is keyed by district (health CLAUDE.md).
DISTRICT_IDS: tuple[str, ...] = (
    "1-1", "1-2", "2", "3-1", "3-2", "3-3", "3-4", "3-5", "4",
    "5-1", "5-2", "6", "7", "8-1", "8-2", "9-1", "9-2", "10",
)  # fmt: skip
STATE_LABEL = "Georgia (Total)"  # the county table's first row, 2023-2024 only

# The county table's four printed measures, as (measure, count, rate):
# new diagnoses N and rate per 100,000, people with HIV N and rate.
COUNTY_MEASURES: tuple[str, ...] = ("diagnoses", "pwh")

CENSORED_COUNT = "<5"  # "Values of 1-4 are censored" (never 0: zero prints 0)
RATE_NOT_CALCULATED = frozenset({"-", "--", "---"})  # 2019 / 2020-2021 / 2022+

_COUNT = r"<5|\d{1,3}(?:,\d{3})+|\d+"
_RATE = r"-{1,3}|\d{1,3}(?:,\d{3})+\.\d|\d+\.\d"
_COUNT_RE = re.compile(rf"^(?:{_COUNT})$")
_RATE_RE = re.compile(rf"^(?:{_RATE})$")
# A county-table row: an optional label, then N, rate, N, rate. The label is
# empty on the 2019 wrapped 3-4 district (its numbers sit on a line of their
# own between "3-4 East Metro" and "(Lawrenceville)").
_ROW_RE = re.compile(
    rf"^\s*(?P<label>(?:\S.*?)?)\s+(?P<dn>{_COUNT})\s+(?P<dr>{_RATE})"
    rf"\s+(?P<pn>{_COUNT})\s+(?P<pr>{_RATE})\s*$"
)
_DISTRICT_RE = re.compile(r"^(?P<id>\d{1,2}(?:-\d)?)\s+\S")
# "Bartow County", "Stewart County4", "Bartow Co.", "Stewart Co.4"
_COUNTY_RE = re.compile(
    r"^(?P<name>[A-Z][A-Za-z.' ]*?)\s+(?:County|Co\.)(?P<footnote>\d)?$"
)
# A line holding four or more value-like tokens: inside the table block every
# such line must parse as a row, so a row the regex misses stops the run.
_VALUE_TOKEN_RE = re.compile(rf"^(?:{_COUNT}|{_RATE})$")
_MIN_TOKENS_FOR_ROW = 4


def report_paths() -> dict[int, Path]:
    """``{data year: path}`` of the reports, exactly the downloader's set."""
    expected = {name: year for year, (name, _url) in HIV_REPORTS.items()}
    present = {p.name for p in BRONZE_DIR.glob("*.pdf")}
    if present != set(expected):
        raise FileNotFoundError(
            f"{BRONZE_DIR}: PDFs differ from the downloader's HIV_REPORTS "
            f"(missing {sorted(set(expected) - present)}, unexpected "
            f"{sorted(present - set(expected))})"
        )
    by_year = sorted(expected.items(), key=lambda kv: kv[1])
    return {year: BRONZE_DIR / name for name, year in by_year}


def report_lines(path: Path) -> list[str]:
    """The report's ``pdftotext -layout -nopgbrk`` lines."""
    return pdf_layout_lines(path)


def parse_count(token: str) -> int | None:
    """A printed count: ``<5`` -> None (censored 1-4); else the integer."""
    if not _COUNT_RE.match(token):
        raise ValueError(f"Not a count token: {token!r}")
    return None if token == CENSORED_COUNT else int(token.replace(",", ""))


def parse_rate(token: str) -> float | None:
    """A printed rate: ``-`` / ``--`` / ``---`` -> None; else the float."""
    if not _RATE_RE.match(token):
        raise ValueError(f"Not a rate token: {token!r}")
    return None if token in RATE_NOT_CALCULATED else float(token.replace(",", ""))


# =============================================================================
# County table
# =============================================================================


@dataclass(frozen=True)
class CountyTable:
    """The parsed county table and the line accounting behind it."""

    rows: pl.DataFrame
    candidate_lines: int  # lines in the table block holding a row's values
    first_line: int
    last_line: int


def _classify(label: str) -> tuple[str, str | None, str | None, str | None]:
    """(level, district_id, county_name, footnote) of a printed row label."""
    if label == STATE_LABEL:
        return "state", None, None, None
    county = _COUNTY_RE.match(label)
    if county:
        return "county", None, county.group("name").strip(), county.group("footnote")
    district = _DISTRICT_RE.match(label)
    if district:
        return "district", district.group("id"), None, None
    raise ValueError(f"County table: unrecognized row label {label!r}")


def _wrapped_label(lines: list[str], i: int, label: str) -> tuple[str, list[int]]:
    """Join a district label wrapped around its numbers (3-4, 2019-2021).

    2019 prints "3-4 East Metro" / the numbers alone / "(Lawrenceville)";
    2020-2021 print "3-4 East Metro" / "(Lawrenceville)  185 ...". The
    label-only line above (and a parenthetical line below) are joined; their
    line numbers are returned so the block scan does not flag them.
    """
    used: list[int] = []
    j = i - 1
    while j >= 0 and not lines[j].strip():
        j -= 1
    head = lines[j].strip() if j >= 0 else ""
    if not _DISTRICT_RE.match(head) or _ROW_RE.match(lines[j]):
        raise ValueError(f"Line {i}: values with no label and no district above")
    used.append(j)
    parts = [head] + ([label] if label else [])
    if not label:
        k = i + 1
        while k < len(lines) and not lines[k].strip():
            k += 1
        tail = lines[k].strip() if k < len(lines) else ""
        if tail.startswith("(") and tail.endswith(")"):
            parts.append(tail)
            used.append(k)
    return " ".join(parts), used


def parse_county_table(lines: list[str], year: int) -> CountyTable:
    """Every row of the county table, in printed order, all four measures.

    Found by content: the rows are the lines whose label is the state row, a
    district or a county and that carry four value tokens (N, rate, N, rate);
    no other table in the report has such a line. Checks: 18 districts in
    :data:`DISTRICT_IDS` order, each followed by at least one county; 159
    distinct counties; the state row (2023-2024) first; and no line inside
    the block with four or more value tokens left unparsed.
    """
    records: list[dict] = []
    wrapped_lines: set[int] = set()
    for i, line in enumerate(lines):
        match = _ROW_RE.match(line)
        if match is None:
            continue
        label = " ".join(match.group("label").split())
        try:
            if not label or label.startswith("("):
                label, used = _wrapped_label(lines, i, label)
                wrapped_lines.update(used)
            level, district_id, county_name, footnote = _classify(label)
        except ValueError:
            # A four-value line of another table (e.g. a values-only line in
            # a state table): skipped here; inside the county table's block
            # the scan below stops the run on it instead.
            continue
        records.append(
            {
                "line": i,
                "level": level,
                "label": label,
                "district_id": district_id,
                "county_name": county_name,
                "footnote": footnote,
                "diagnoses_n_raw": match.group("dn"),
                "diagnoses_rate_raw": match.group("dr"),
                "pwh_n_raw": match.group("pn"),
                "pwh_rate_raw": match.group("pr"),
            }
        )
    if not records:
        raise ValueError(f"{year}: county table not found")
    first, last = records[0]["line"], records[-1]["line"]
    row_lines = {r["line"] for r in records}
    for i in range(first, last + 1):
        if i in row_lines or i in wrapped_lines:
            continue
        tokens = lines[i].split()
        # A letter-spaced title repeated on a continuation page ("... P E R
        # 1 0 0 , 0 0 0") is mostly one-character tokens, never a data row.
        if sum(len(t) == 1 for t in tokens) * 2 > len(tokens):
            continue
        if sum(bool(_VALUE_TOKEN_RE.match(t)) for t in tokens) >= _MIN_TOKENS_FOR_ROW:
            raise ValueError(f"{year}: unparsed table line {i}: {lines[i]!r}")
    _assign_districts(records, year)
    rows = _typed_rows(records)
    return CountyTable(rows, len(records), first, last)


def _assign_districts(records: list[dict], year: int) -> None:
    """Give each county its district; check the table's shape in place."""
    district: str | None = None
    districts: list[str] = []
    counties: set[str] = set()
    for pos, r in enumerate(records):
        if r["level"] == "state":
            if pos != 0:
                raise ValueError(f"{year}: state row not first")
        elif r["level"] == "district":
            district = r["district_id"]
            districts.append(district)
        else:
            if district is None:
                raise ValueError(f"{year}: county {r['label']!r} before any district")
            name = r["county_name"].lower()
            if name in counties:
                raise ValueError(f"{year}: county {r['label']!r} printed twice")
            counties.add(name)
            r["district_id"] = district
    if tuple(districts) != DISTRICT_IDS:
        raise ValueError(f"{year}: districts {districts} != {list(DISTRICT_IDS)}")
    if len(counties) != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"{year}: {len(counties)} counties, expected 159")
    per_district = {d: 0 for d in DISTRICT_IDS}
    for r in records:
        if r["level"] == "county":
            per_district[r["district_id"]] += 1
    empty = [d for d, n in per_district.items() if n == 0]
    if empty:
        raise ValueError(f"{year}: districts with no county rows: {empty}")


def _typed_rows(records: list[dict]) -> pl.DataFrame:
    """Raw tokens -> typed counts / rates with censoring flags (vectorized)."""
    df = pl.DataFrame(records, infer_schema_length=None).with_row_index(
        "row_number", offset=1
    )
    exprs: list[pl.Expr] = []
    for m in COUNTY_MEASURES:
        n_raw, r_raw = pl.col(f"{m}_n_raw"), pl.col(f"{m}_rate_raw")
        censored = n_raw == CENSORED_COUNT
        not_calc = r_raw.is_in(list(RATE_NOT_CALCULATED))
        # Tokens were validated by the row regex, so the strict casts only
        # see digits (thousands commas removed) or NULL.
        exprs += [
            pl.when(censored)
            .then(None)
            .otherwise(n_raw)
            .str.replace_all(",", "")
            .cast(pl.Int64, strict=True)
            .alias(f"{m}_n"),
            censored.alias(f"{m}_n_censored"),
            pl.when(not_calc)
            .then(None)
            .otherwise(r_raw)
            .str.replace_all(",", "")
            .cast(pl.Float64, strict=True)
            .alias(f"{m}_rate"),
            not_calc.alias(f"{m}_rate_not_calculated"),
        ]
    return df.with_columns(exprs).with_columns(pl.col("row_number").cast(pl.Int32))


def district_county_sums(rows: pl.DataFrame, measure: str) -> pl.DataFrame:
    """Per district: printed count vs the sum of its counties' printed counts.

    ``censored_counties`` is how many of its counties print ``<5`` (then the
    sum is a floor, not comparable); ``diff`` = district - county sum.
    """
    n, censored = f"{measure}_n", f"{measure}_n_censored"
    counties = (
        rows.filter(pl.col("level") == "county")
        .group_by("district_id")
        .agg(
            pl.col(n).sum().alias("county_sum"),
            pl.col(censored).sum().cast(pl.Int64).alias("censored_counties"),
            pl.len().alias("counties"),
        )
    )
    districts = rows.filter(pl.col("level") == "district").select(
        "district_id", "label", pl.col(n).alias("district_n")
    )
    return (
        districts.join(counties, on="district_id", how="left")
        .with_columns((pl.col("district_n") - pl.col("county_sum")).alias("diff"))
        .sort(
            pl.col("district_id").replace_strict(
                {d: i for i, d in enumerate(DISTRICT_IDS)}, return_dtype=pl.Int32
            )
        )
    )


# =============================================================================
# State tables (by gender identity, race and ethnicity, age, transmission)
# =============================================================================


@dataclass(frozen=True)
class TableTitle:
    """A table title: its line, printed number and squashed text.

    ``text`` is the title upper-cased with all whitespace removed (2023-2024
    letter-space their titles: "TA B L E 8 . P E O P L E ..."), joined with
    its continuation lines.
    """

    line: int
    number: int
    text: str


@dataclass(frozen=True)
class StateTableRow:
    """One printed row of a state table: section heading, label, raw values."""

    section: str | None
    label: str
    tokens: tuple[str, ...]
    line: int


_SQUASH_RE = re.compile(r"\s+")
_TITLE_RE = re.compile(r"^TABLE(\d+)\.")
_WIDE_GAP_RE = re.compile(r"\S\s{3,}\S")
_TITLE_CONTINUATION_LINES = 3


def _squash(line: str) -> str:
    return _SQUASH_RE.sub("", line).upper()


def table_titles(lines: list[str]) -> list[TableTitle]:
    """Every table title in the body (table-of-contents lines skipped).

    A title continues onto the following non-blank lines that have no wide
    gap (header and data lines are column-aligned with wide gaps). A title
    any of whose lines carries a dot leader ("....") is a contents entry.
    """
    titles: list[TableTitle] = []
    for i, line in enumerate(lines):
        match = _TITLE_RE.match(_squash(line))
        if match is None:
            continue
        raw = [line]
        for nxt in lines[i + 1 : i + 1 + _TITLE_CONTINUATION_LINES]:
            if not nxt.strip() or _WIDE_GAP_RE.search(nxt.strip()):
                break
            raw.append(nxt)
        if any("...." in part for part in raw):
            continue
        titles.append(TableTitle(i, int(match.group(1)), "".join(map(_squash, raw))))
    return titles


def find_table(
    lines: list[str],
    wanted: str,
    include: tuple[str, ...],
    exclude: tuple[str, ...] = (),
) -> TableTitle:
    """The one body table whose squashed title has every ``include`` substring
    and none of ``exclude`` (upper-case, no spaces); raises unless exactly one.

    ``wanted`` names the table in the error message.
    """
    hits = [
        t
        for t in table_titles(lines)
        if all(s in t.text for s in include) and not any(s in t.text for s in exclude)
    ]
    if len(hits) != 1:
        raise ValueError(
            f"Expected one {wanted} table, found {[(t.number, t.text) for t in hits]}"
        )
    return hits[0]


_LABEL_VALUES_RE = re.compile(r"^\s*(?P<label>\S.*?)(?:\s{2,}(?P<values>\S.*?))?\s*$")
_FOOTNOTE_ONLY_RE = re.compile(r"^\s*\d\s*$")  # a stray superscript on its own line
_TRAILING_FOOTNOTE_RE = re.compile(r"(?<=[A-Za-z)])\d$")  # "Heterosexual contact2"


def read_state_table(lines: list[str], title: TableTitle) -> list[StateTableRow]:
    """Rows of a state table, from its ``Total`` row to its footnotes.

    Section headings (label-only lines: "Gender Identity", "Race/Ethnicity",
    ...) are carried on the rows below them; a footnote digit glued to a
    label is stripped. Stops at the first line starting with ``*`` (the
    footnotes) or the next table title. Values stay raw tokens.
    """
    rows: list[StateTableRow] = []
    section: str | None = None
    started = False
    for i in range(title.line + 1, len(lines)):
        line = lines[i]
        stripped = line.strip()
        if _TITLE_RE.match(_squash(line)):
            break
        if not stripped or _FOOTNOTE_ONLY_RE.match(line):
            continue
        if stripped.startswith("*"):
            break
        match = _LABEL_VALUES_RE.match(line)
        label = _TRAILING_FOOTNOTE_RE.sub("", match.group("label")).strip()
        values = match.group("values")
        if not started:
            if label == "Total" and values:
                started = True
            else:
                continue  # header lines above the Total row
        if values and any(ch.isdigit() for ch in values):
            rows.append(StateTableRow(section, label, tuple(values.split()), i))
        else:
            section = " ".join(stripped.split())
            section = _TRAILING_FOOTNOTE_RE.sub("", section).strip()
    if not rows:
        raise ValueError(f"Table {title.number}: no rows from line {title.line}")
    return rows


# =============================================================================
# General population by race and ethnicity (OASIS)
# =============================================================================

_POP_ROW_RE = re.compile(
    r"^\s*(?P<label>\S.*?)\s{2,}(?P<n>\d{1,3}(?:,\d{3})+|\d+)(?:\s+\S+)*\s*$"
)


def read_population_table(lines: list[str]) -> tuple[TableTitle, dict[str, int]]:
    """``{printed label: population}`` from the general-population table.

    The table (Table 30 in 2019-2021, 31 in 2022, 37 in 2023-2024) prints
    OASIS's Georgia resident population for the data year by race and
    ethnicity, with a ``Total`` row (first in 2022-2024, last before). The
    percent beside each count (2021-2024) is ignored. Reads until the source
    note ("Source:" / "* Percentages ...").
    """
    title = find_table(lines, "general population", ("GENERALPOPULATION",))
    values: dict[str, int] = {}
    for line in lines[title.line + 1 :]:
        stripped = line.strip()
        if stripped.startswith(("Source", "*", "HIV/AIDS")) or _TITLE_RE.match(
            _squash(line)
        ):
            break
        match = _POP_ROW_RE.match(line)
        if match is None:
            continue
        label = " ".join(match.group("label").split())
        if label in values:
            raise ValueError(f"Population table: {label!r} printed twice")
        values[label] = int(match.group("n").replace(",", ""))
    if "Total" not in values:
        raise ValueError(f"Population table (line {title.line}): no Total row")
    return title, values


# =============================================================================
# Race and ethnicity labels -> the platform's demographic keys
# =============================================================================

# State surveillance tables (Table 1 diagnoses, Table 5 / 8 people with HIV
# and their by-group siblings). Hispanic or Latino of any race; every other
# group non-Hispanic (CDC's mutually exclusive categories). The combined
# Asian/NHPI bucket (2019-2021) is never `asian` (§5b).
STATE_RACE_LABELS: dict[str, str] = {
    "Black/Non Hispanic": "black",
    "Black or African American/non-Hispanic": "black",
    "Black or African American, non-Hispanic": "black",
    "White/Non Hispanic": "white",
    "White/non-Hispanic": "white",
    "White, non-Hispanic": "white",
    "Hispanic/Latino, Any Race": "hispanic",
    "Hispanic or Latino, Any Race": "hispanic",
    "American Indian/Alaska Native": "native_american",
    "American Indian or Alaska Native": "native_american",
    "Asian/Native Hawaiian/Pacific Islander": "asian_pacific_islander",
    "Asian": "asian",
    "Native Hawaiian/Pacific Islander": "pacific_islander",
    "Native Hawaiian or Pacific Islander": "pacific_islander",
    "Multiple races": "multiracial",
    "Multiple Races": "multiracial",
}

# General-population table (OASIS). "Multiracial" is printed only in
# 2023-2024; before that the groups sum to less than the total.
POPULATION_RACE_LABELS: dict[str, str] = {
    "Total": "all",
    "White, Non-Hispanic": "white",
    "White, non-Hispanic": "white",
    "Black, Non-Hispanic": "black",
    "Black, non-Hispanic": "black",
    "Hispanic/Latino, Any Race": "hispanic",
    "Hispanic or Latino, Any Race": "hispanic",
    "Asian, Non-Hispanic": "asian",
    "Asian, non-Hispanic": "asian",
    "American Indian /Alaskan Native, Non-Hispanic": "native_american",
    "American Indian or Alaskan Native": "native_american",
    "Native Hawaiian/Pacific Islander, Non-Hispanic": "pacific_islander",
    "Multiracial": "multiracial",
}

_NON_CANONICAL = (
    set(STATE_RACE_LABELS.values()) | set(POPULATION_RACE_LABELS.values())
) - set(CANONICAL_DEMOGRAPHICS)
if _NON_CANONICAL:
    raise ValueError(f"_hiv race maps hold non-canonical keys: {_NON_CANONICAL}")


# =============================================================================
# Added 2026-10-28 with hiv_new_diagnoses (additive: nothing above changed but
# three imports). County FIPS, the population-scaled rate, DPH's <12 rate rule
# applied to every year (both topics), the shared contract prose and
# declarations, and the quality checks both topics can carry.
# =============================================================================

logger = logging.getLogger(__name__)

SOURCE_URL = HIV_PAGE
PER_100K = 100_000
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
CENSORED_MIN, CENSORED_MAX = 1, 4  # what "<5" stands for
# DPH's footnote 2, every year: "Rates are not calculated when the numerator
# is <12" (the 2019 methods: such rates "have relative standard errors greater
# than 30% and are considered unreliable").
RATE_MIN_COUNT = 12


def resolve_county_fips(
    counties: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Bare ``county_name`` (:func:`parse_county_table`) -> ``county_fips``.

    Via the global counties dimension (``add_county_fips``). Records the
    name -> FIPS map as the ``county_fips`` categorical; an unresolved name,
    or a year (``year`` column) that does not resolve to 159 distinct
    counties, stops the run.
    """
    names = counties.select(pl.col("county_name").unique().sort())
    resolved = add_county_fips(names, "county_name")
    unresolved = resolved.filter(pl.col("county_fips").is_null())["county_name"]
    if unresolved.len() or resolved.height != names.height:
        raise ValueError(f"County names not in the dimension: {unresolved.to_list()}")
    out = counties.join(resolved, on="county_name", how="left")
    manifest.record_categorical(
        column="county_fips",
        map_dict=dict(resolved.iter_rows()),
        bronze_series=out["county_name"],
        gold_series=out["county_fips"],
    )
    per_year = out.group_by("year").agg(pl.col("county_fips").n_unique().alias("n"))
    if per_year.filter(pl.col("n") != NUM_GEORGIA_COUNTIES).height:
        raise ValueError("A year does not resolve to 159 distinct counties")
    return out


def per_100k(count: int, population: int) -> float:
    """``count`` per 100,000 of ``population``, rounded to DPH's 0.1.

    With Table 1's count (diagnoses) and the population table's ``Total``,
    this reproduces DPH's printed 2023 and 2024 "Georgia (Total)" rates
    exactly (22.1, 22.2).
    """
    return round(count * PER_100K / population, 1)


def check_district_sums(
    sums: pl.DataFrame, measure: str, pinned_diffs: dict[str, int] | None = None
) -> dict:
    """Pass/fail of :func:`district_county_sums` output, with no residuals.

    Where no county of a district is censored, the district must equal its
    county sum (``diff`` 0); where k are, ``diff`` must lie in [k, 4k].
    Raises otherwise. Returns pass counts only: a ``diff`` over censored
    counties is a residual that can reveal a ``<5`` cell, so it is never
    returned or recorded (health CLAUDE.md, "never undo a publisher's
    suppression").

    ``pinned_diffs`` (optional; added with ``people_living_with_hiv``):
    ``{district_id: diff}`` for districts with NO censored county whose
    printed total is known to differ from its county sum (2019 PWH: four
    districts 1 above, one 1 below). Each must still differ by exactly that
    (a stale pin stops the run); they are returned under
    ``pinned_differences`` (no censored cell is involved, so nothing leaks).
    """
    if sums["district_n"].null_count() or sums["counties"].null_count():
        raise ValueError(f"{measure}: a district row is censored or has no counties")
    pins = pinned_diffs or {}
    pinned = sums.filter(pl.col("district_id").is_in(list(pins)))
    if pinned.filter(pl.col("censored_counties") != 0).height or pinned.height != len(
        pins
    ):
        raise ValueError(
            f"{measure}: pinned districts {sorted(pins)} not all uncensored"
        )
    k = pl.col("censored_counties")
    expected = pl.col("district_id").replace_strict(
        pins, default=0, return_dtype=pl.Int64
    )
    bad = sums.filter(
        pl.when(k == 0)
        .then(pl.col("diff") != expected)
        .otherwise(~pl.col("diff").is_between(CENSORED_MIN * k, CENSORED_MAX * k))
    )
    if bad.height:
        raise ValueError(
            f"{measure}: districts {bad['district_id'].to_list()} do not match "
            "their counties (exactly, or within the censored counties' 1-4 each)"
        )
    exact = int((sums["censored_counties"] == 0).sum()) - len(pins)
    result = {
        "districts_checked": sums.height,
        "equal_to_county_sum": exact,
        "within_censored_bounds": sums.height - exact - len(pins),
    }
    if pins:
        result["pinned_differences"] = dict(sorted(pins.items()))
    return result


def null_rates_under_rule(
    df: pl.DataFrame,
    count_col: str,
    rate_col: str,
    manifest: TransformManifest,
    *,
    censored_col: str,
) -> pl.DataFrame:
    """NULL every rate on a count of 1-11, censored counts included.

    DPH's footnote 2 says rates are not calculated under 12; the 2022-2024
    reports follow it, the 2019-2021 reports print rates on smaller counts
    anyway (diagnoses: 5-11, and 2020 one on a censored count: Upson, ``<5``
    with 3.8, which reveals the count; people with HIV: 5-11, and Webster
    2020's uncensored 3). Both HIV topics apply DPH's stated rule to every
    year through this; each NULL is recorded on the manifest per year and
    reason. The small-count reason names the lowest count it NULLs (5-11
    for diagnoses, 3-11 for people with HIV).
    """
    small = pl.col(count_col).is_between(1, RATE_MIN_COUNT - 1)
    on_censored = pl.col(censored_col) & pl.col(rate_col).is_not_null()
    on_small = small & pl.col(rate_col).is_not_null()
    lowest = df.filter(on_small)[count_col].min()
    span = f"{lowest if lowest is not None else 1}-{RATE_MIN_COUNT - 1}"
    for reason, mask in (
        (
            "rate printed on a censored count (<5), which reveals the count; "
            f"DPH calculates no rate under {RATE_MIN_COUNT}",
            on_censored,
        ),
        (
            f"rate printed on a count of {span}: DPH's footnote "
            f"says rates are not calculated under {RATE_MIN_COUNT}, as applied "
            "from 2022; NULLed so every year follows one rule",
            on_small,
        ),
    ):
        hit = df.filter(mask)
        if hit.height:
            by_year = dict(hit.group_by("year").len().sort("year").iter_rows())
            manifest.record_masked(rate_col, hit.height, reason, years=sorted(by_year))
            manifest.notes.setdefault("rate_rule_masks", {})[reason] = {
                str(y): n for y, n in by_year.items()
            }
            logger.warning(f"NULLed {hit.height} {rate_col} values {by_year}: {reason}")
    return df.with_columns(
        pl.when(on_censored | on_small)
        .then(None)
        .otherwise(pl.col(rate_col))
        .alias(rate_col)
    )


CENSORING_SENTENCE = (
    "DPH censors counts of 1 to 4 (printed '<5': NULL here, never a zero or "
    "backed out of a total) and calculates no rate under 12 cases."
)
CORRECTIONAL_SENTENCE = (
    "People living in correctional facilities are included, which DPH warns "
    "may inflate rates where many inmates have HIV; in Stewart County many "
    "cases are associated with a federal immigration detention facility."
)
COUNTY_GAP_SENTENCE = (
    "County figures do not add up to the Georgia row: censored counts are "
    "missing from any county sum, and some cases are assigned to no county "
    "(DPH does not say why)."
)


def county_fips_declaration() -> dict:
    """The ``county_fips`` contract column of a state + county HIV topic."""
    return {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (FK to the counties dimension): the "
            "county of residence DPH assigns. NULL on the Georgia (state) row."
        ),
        "null_meaning": "The Georgia (state) row.",
    }


def tract_geoid_declaration() -> dict:
    """The always-NULL ``tract_geoid`` contract column."""
    return {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: DPH publishes these figures by county and for "
            "Georgia. Kept for the health domain's standard key shape."
        ),
        "null_meaning": "Always NULL (county and state rows only).",
    }


def shared_quality_checks(count_col: str, rate_col: str) -> list[dict]:
    """§15b checks a state + 159-county HIV topic carries, for its count and rate."""
    rows = NUM_GEORGIA_COUNTIES + 1
    return [
        {
            "name": "one_state_row_and_159_counties_every_year",
            "description": (
                f"Each year has {rows} rows: the Georgia row and all "
                f"{NUM_GEORGIA_COUNTIES} counties (DPH prints every county, "
                "censored or zero)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n,"
                " COUNT(DISTINCT county_fips) AS c,"
                " COUNT(*) FILTER (WHERE county_fips IS NULL) AS s"
                " FROM {object} GROUP BY year)"
                f" WHERE n <> {rows} OR c <> {NUM_GEORGIA_COUNTIES} OR s <> 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "published_count_never_1_to_4",
            "description": (
                f"A published {count_col} is 0 or at least 5: DPH censors 1 to 4."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {count_col} BETWEEN"
                f" {CENSORED_MIN} AND {CENSORED_MAX}"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_count_exactly_when_rate_zero",
            "description": (
                f"{rate_col} is 0 exactly where {count_col} is 0; every other "
                "published rate is above 0."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({count_col} = 0 AND"
                f" ({rate_col} IS NULL OR {rate_col} <> 0)) OR ({rate_col} = 0"
                f" AND ({count_col} IS NULL OR {count_col} <> 0))"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_row_never_censored",
            "description": f"The Georgia row always has {count_col} and {rate_col}.",
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND"
                f" ({count_col} IS NULL OR {rate_col} IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_sum_not_above_state",
            "description": (
                f"The published county {count_col} values of a year never sum "
                "above the Georgia row (counties miss censored and unassigned "
                "cases)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year,"
                f" SUM({count_col}) FILTER (WHERE county_fips IS NOT NULL) AS c,"
                f" MAX({count_col}) FILTER (WHERE county_fips IS NULL) AS s"
                " FROM {object} GROUP BY year) WHERE c > s"
            ),
            "mustBe": 0,
        },
        {
            "name": "year_not_before_2000",
            "description": (
                "Health topics start in calendar year 2000 (the domain floor)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_HEALTH_YEAR}"
            ),
            "mustBe": 0,
        },
        {
            "name": "tract_geoid_always_null",
            "description": "Structural fact: county and state rows only.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
    ]


def rate_rule_quality_check(count_col: str, rate_col: str) -> dict:
    """A rate exactly where the count is 0 or 12+ (:func:`null_rates_under_rule`)."""
    return {
        "name": "rate_exactly_where_count_zero_or_12_plus",
        "description": (
            f"{rate_col} is published exactly where {count_col} is 0 or at "
            f"least {RATE_MIN_COUNT} (DPH calculates no rate under "
            f"{RATE_MIN_COUNT}; censored counts have none)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({rate_col} IS NOT NULL) <>"
            f" COALESCE({count_col} = 0 OR {count_col} >= {RATE_MIN_COUNT}, FALSE)"
        ),
        "mustBe": 0,
    }


__all__ += [
    "CENSORING_SENTENCE",
    "CORRECTIONAL_SENTENCE",
    "COUNTY_GAP_SENTENCE",
    "PER_100K",
    "RATE_MIN_COUNT",
    "SOURCE_URL",
    "check_district_sums",
    "county_fips_declaration",
    "null_rates_under_rule",
    "per_100k",
    "rate_rule_quality_check",
    "resolve_county_fips",
    "shared_quality_checks",
    "tract_geoid_declaration",
]
