"""Shared reader for NCI/CDC State Cancer Profiles county report exports (B2).

State Cancer Profiles serves each county table as a CSV "report", not a plain
CSV: a few title lines, a ``County,FIPS,...`` header, 161 data rows (Georgia
``13000``, the United States ``00000`` and the 159 counties), a blank line,
then footnotes. This module turns one saved export into its parts, so the two
cancer topics read their bronze the same way:

- ``health/cancer/cancer_incidence`` (``incd_*.csv``)
- ``health/cancer/cancer_mortality`` (``death_*.csv``)

It is report-agnostic: it knows the export layout, the file-name codes and the
cell markers, not either report's columns. Each transform pins the header it
expects (by position: the incidence export repeats the CI header names, and the
mortality export's 4th header embeds the site's Healthy People objective) and
the title labels per code.

Interface (keep it stable; both transforms import it):

- :func:`parse_file_name` -> :class:`FileCodes` (``kind`` ``death``/``incd``,
  ``site``, ``race``, ``sex``, ``age``, ``stage`` or None), the codes the
  downloader requested (``src/etl/health/cancer/download.py``).
- :func:`read_report` -> :class:`ScpReport`: the title, the site label and the
  pooled ``window`` ``(start, end)`` from the second title line, the
  race/sex/age ``subtitle``, the header cells, and the data rows with every
  cell stripped of spaces.
- :meth:`ScpReport.to_frame` ``(names)`` -> ``(all-Utf8 DataFrame with the
  caller's column names by position, read-loss dict)`` for
  ``TransformManifest.record_read_loss``.
- :func:`header_mismatches` -> the positions where a header differs from the
  pinned one (each pin an exact string or a compiled pattern).
- :func:`parse_number` -> a polars expression: listed markers become NULL,
  anything else is cast strictly (a new marker stops the run).
- :func:`marker_counts` -> how many cells of each column hold each marker.
- :func:`strip_footnotes` -> an area name without its source-footnote suffix
  (incidence: ``"Upson County(7)"``, ``"US (SEER+NPCR) &sect; (1)"``).
- Code maps (file-name code -> gold value): :data:`SITES` (``cancer_site``,
  ``all`` the total), :data:`RACES` (the platform ``demographic`` keys),
  :data:`SEXES` (``sex``), :data:`STAGES` (incidence ``stage``), plus the
  subtitle labels :data:`RACE_TITLE_LABELS` / :data:`SEX_TITLE_LABELS` /
  :data:`AGE_TITLE_SUFFIX` and the form's site groups re-exported from the
  downloader (:data:`FEMALE_ONLY_SITES`, :data:`MALE_ONLY_SITES`,
  :data:`SITE_AGE`).
- Markers: :data:`SUPPRESSED` (``*``), :data:`COUNT_SUPPRESSED`
  (``3 or fewer``), :data:`NOT_APPLICABLE` (``N/A``), :data:`NO_OBJECTIVE`
  (``***``).

Usage::

    from src.etl.health.cancer._scp import read_report

    report = read_report(path)
    df, loss = report.to_frame(SOURCE_NAMES)
"""

from __future__ import annotations

import csv
import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.etl.health.cancer.download import (
    FEMALE_ONLY_SITES,
    MALE_ONLY_SITES,
    REPORT_TITLE,
    SITE_AGE,
)
from src.etl.health.cancer.download import SITES as SITE_FORM_LABELS

__all__ = [
    "AGE_TITLE_SUFFIX",
    "COUNT_SUPPRESSED",
    "FEMALE_ONLY_SITES",
    "FileCodes",
    "MALE_ONLY_SITES",
    "NOT_APPLICABLE",
    "NO_OBJECTIVE",
    "RACES",
    "RACE_TITLE_LABELS",
    "REPORT_TITLE",
    "SEXES",
    "SEX_TITLE_LABELS",
    "SITES",
    "SITE_AGE",
    "SITE_FORM_LABELS",
    "STAGES",
    "SUPPRESSED",
    "ScpReport",
    "header_mismatches",
    "marker_counts",
    "parse_file_name",
    "parse_number",
    "read_report",
    "strip_footnotes",
]

# =============================================================================
# Cell markers (footnotes of every export)
# =============================================================================

#: Rate, CIs, ranks, trend, Healthy People flag withheld: fewer than 16 cases
#: (incidence) or deaths (mortality) in the area-sex-race cell over the window.
SUPPRESSED = "*"
#: Average Annual Count withheld (always beside a ``*`` rate).
COUNT_SUPPRESSED = "3 or fewer"
#: Not applicable: the US row's ranks, the state/US rural-urban class, a
#: county that shows a rate but is not ranked.
NOT_APPLICABLE = "N/A"
#: Mortality Healthy People flag (and its header) for a site with no objective.
NO_OBJECTIVE = "***"

# =============================================================================
# File-name codes -> gold values
# =============================================================================

_FILE_NAME_RE = re.compile(
    r"^(?P<kind>death|incd)_c(?P<site>\d{3})_r(?P<race>\d{2})_s(?P<sex>\d)"
    r"_a(?P<age>\d{3})(?:_st(?P<stage>\d{3}))?\.csv$"
)

#: The form's ``cancer`` code -> ``cancer_site`` value. ``001`` (all cancer
#: sites) is the total, ``all``; the named sites are a selection that overlap
#: (the childhood sites hold deaths/cases also counted under the named sites,
#: and ``childhood_under_20`` contains ``childhood_under_15``).
SITES: dict[str, str] = {
    "001": "all",
    "071": "bladder",
    "076": "brain_and_other_nervous_system",
    "055": "breast_female",
    "400": "breast_female_in_situ",
    "057": "cervix",
    "516": "childhood_under_15",
    "515": "childhood_under_20",
    "020": "colon_and_rectum",
    "017": "esophagus",
    "072": "kidney_and_renal_pelvis",
    "090": "leukemia",
    "035": "liver_and_bile_duct",
    "047": "lung_and_bronchus",
    "053": "melanoma_of_the_skin",
    "086": "non_hodgkin_lymphoma",
    "003": "oral_cavity_and_pharynx",
    "061": "ovary",
    "040": "pancreas",
    "066": "prostate",
    "018": "stomach",
    "080": "thyroid",
    "058": "uterus",
}

#: The form's ``race`` code -> the platform's ``demographic`` key. ``00`` is
#: every race (Hispanic included); ``07``/``28``/``38``/``48`` are non-Hispanic
#: groups and ``05`` is Hispanic of any race, so the five groups are mutually
#: exclusive (§5a). ``48`` is the combined Asian / Pacific Islander bucket
#: (§5b): never ``asian``.
RACES: dict[str, str] = {
    "00": "all",
    "07": "white",
    "28": "black",
    "38": "native_american",
    "48": "asian_pacific_islander",
    "05": "hispanic",
}

#: The form's ``sex`` code -> ``sex`` value (``all`` = both sexes).
SEXES: dict[str, str] = {"0": "all", "1": "male", "2": "female"}

#: Incidence ``stage`` code -> ``stage`` value (``all`` = all stages).
STAGES: dict[str, str] = {"999": "all", "211": "late"}

#: Race label in the export's subtitle line, per code (both reports).
RACE_TITLE_LABELS: dict[str, str] = {
    "00": "All Races (includes Hispanic)",
    "07": "White Non-Hispanic",
    "28": "Black Non-Hispanic",
    "38": "American Indian/Alaska Native Non-Hispanic",
    "48": "Asian/Pacific Islander Non-Hispanic",
    "05": "Hispanic (any race)",
}

#: Sex label in the export's subtitle line, per code (both reports).
SEX_TITLE_LABELS: dict[str, str] = {"0": "Both Sexes", "1": "Male", "2": "Female"}

#: Age suffix of the subtitle line, per age code: all ages adds ", All Ages";
#: the childhood ages (their site's only age) add nothing.
AGE_TITLE_SUFFIX: dict[str, str] = {"001": ", All Ages", "016": "", "015": ""}

_WINDOW_RE = re.compile(r"^(?P<label>.+), (?P<start>\d{4})-(?P<end>\d{4})$")
_FOOTNOTE_SUFFIX_RE = re.compile(r"(?:\s*(?:\(\d+\)|&sect;))+$")


@dataclass(frozen=True)
class FileCodes:
    """The codes in a bronze file name (the request's own parameters)."""

    kind: str
    site: str
    race: str
    sex: str
    age: str
    stage: str | None


def parse_file_name(path: Path) -> FileCodes:
    """``death_c047_r00_s0_a001.csv`` -> its codes; any other name raises."""
    m = _FILE_NAME_RE.match(path.name)
    if m is None:
        raise ValueError(f"{path.name}: not a State Cancer Profiles export name")
    return FileCodes(**m.groupdict())


@dataclass(frozen=True)
class ScpReport:
    """One State Cancer Profiles county export, split into its parts."""

    path: Path
    codes: FileCodes
    title: str
    site_label: str
    window: tuple[int, int]
    subtitle: str
    sort_line: str
    header: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    raw_rows: int

    def to_frame(self, names: Sequence[str]) -> tuple[pl.DataFrame, dict]:
        """All-Utf8 frame of the data rows, columns named by position.

        ``names`` must give one name per header cell (the caller has pinned
        the header). Returns the read-loss dict ``{"raw_rows", "parsed_rows",
        "format"}``: raw = non-blank physical lines between the header and the
        first blank line, parsed = CSV records (equal: no field spans lines).
        """
        if len(names) != len(self.header):
            raise ValueError(
                f"{self.path.name}: {len(names)} names for {len(self.header)} "
                "header cells"
            )
        ragged = [i for i, r in enumerate(self.rows) if len(r) != len(self.header)]
        if ragged:
            raise ValueError(
                f"{self.path.name}: {len(ragged)} rows do not have "
                f"{len(self.header)} cells (first at data row {ragged[0]})"
            )
        df = pl.DataFrame(
            [list(col) for col in zip(*self.rows, strict=True)] if self.rows else None,
            schema={n: pl.Utf8 for n in names},
            orient="col",
        )
        loss = {
            "raw_rows": self.raw_rows,
            "parsed_rows": df.height,
            "format": "scp_report_csv",
        }
        return df, loss


def read_report(path: Path) -> ScpReport:
    """Read one saved export (UTF-8; the server's ISO-8859-1 label is wrong).

    Title lines are the non-blank lines before the ``County,FIPS`` header:
    the report title, ``"<site label>, <start>-<end>"``, the race/sex/age
    subtitle and ``Sorted by ...``. Data rows run from the header to the first
    blank line; footnotes after it are ignored.
    """
    lines = path.read_bytes().decode("utf-8").splitlines()
    try:
        h = next(i for i, ln in enumerate(lines) if ln.startswith("County,FIPS"))
    except StopIteration:
        raise ValueError(f"{path.name}: no 'County,FIPS' header line") from None
    titles = [ln.strip() for ln in lines[:h] if ln.strip()]
    if len(titles) != 4:
        raise ValueError(f"{path.name}: expected 4 title lines, found {titles}")
    title, site_window, subtitle, sort_line = (t.strip('"') for t in titles)
    m = _WINDOW_RE.match(site_window)
    if m is None:
        raise ValueError(f"{path.name}: no '<site>, YYYY-YYYY' title: {site_window!r}")
    end = next((i for i in range(h + 1, len(lines)) if not lines[i].strip()), None)
    if end is None:
        raise ValueError(f"{path.name}: data block not followed by a blank line")
    block = lines[h:end]
    records = list(csv.reader(block))
    header = tuple(c.strip() for c in records[0])
    rows = tuple(tuple(c.strip() for c in r) for r in records[1:])
    return ScpReport(
        path=path,
        codes=parse_file_name(path),
        title=title,
        site_label=m.group("label"),
        window=(int(m.group("start")), int(m.group("end"))),
        subtitle=subtitle,
        sort_line=sort_line,
        header=header,
        rows=rows,
        raw_rows=len(block) - 1,
    )


def header_mismatches(
    header: Sequence[str], expected: Sequence[str | re.Pattern[str]]
) -> list[tuple[int, str, str]]:
    """``(position, found, expected)`` for every header cell off its pin.

    A pin is an exact string or a compiled pattern (``fullmatch``); a length
    difference is reported at the first missing or extra position.
    """
    out: list[tuple[int, str, str]] = []
    for i in range(max(len(header), len(expected))):
        found = header[i] if i < len(header) else "<missing>"
        pin = expected[i] if i < len(expected) else None
        if pin is None:
            out.append((i, found, "<none>"))
        elif isinstance(pin, re.Pattern):
            if pin.fullmatch(found) is None:
                out.append((i, found, pin.pattern))
        elif found != pin:
            out.append((i, found, pin))
    return out


def parse_number(
    column: str, markers: Collection[str], dtype: pl.DataType = pl.Float64
) -> pl.Expr:
    """``markers`` -> NULL, every other cell cast strictly to ``dtype``.

    The markers are masked BEFORE the cast, so a cell that is neither a
    listed marker nor a number (a new marker, a stray label) raises instead
    of becoming a silent NULL.
    """
    col = pl.col(column)
    return (
        pl.when(col.is_in(list(markers)))
        .then(pl.lit(None, dtype=pl.Utf8))
        .otherwise(col)
        .cast(dtype, strict=True)
        .alias(column)
    )


def marker_counts(
    df: pl.DataFrame, columns: Sequence[str], markers: Sequence[str]
) -> dict[str, dict[str, int]]:
    """``{column: {marker: cells}}`` (markers with no cell are left out)."""
    counts = df.select(
        [(pl.col(c) == m).sum().alias(f"{c}\x00{m}") for c in columns for m in markers]
    ).row(0, named=True)
    out: dict[str, dict[str, int]] = {}
    for key, n in counts.items():
        if n:
            c, m = key.split("\x00")
            out.setdefault(c, {})[m] = int(n)
    return out


def strip_footnotes(name: str) -> str:
    """An area name without its trailing source footnotes (``(7)``, ``&sect;``)."""
    return _FOOTNOTE_SUFFIX_RE.sub("", name).strip()
