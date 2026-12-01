"""Shared reader for the Georgia DPH immunization coverage reports (catalog B5).

The DPH Immunization Program publishes one self-contained HTML report a year
per age group (``Child Immunization Report {YYYY}.html``,
``Adolescent Immunization Report {YYYY}.html``). Each is an R flexdashboard
page whose tables are DT htmlwidgets and whose "Georgia Totals" figure is a
plotly bar chart, both embedded as JSON in
``<script type="application/json" data-for="htmlwidget-...">`` tags. This
module turns one report into its widgets, keyed by the heading of the page
section that holds them, so the two topics read their bronze the same way:

- ``health/dph/child_immunization_coverage``
- ``health/dph/adolescent_immunization_coverage``

It is report-agnostic: it knows the widget formats, not the tables' columns.
Each transform pins the sections, headers and labels it expects.

Interface (keep it stable; both transforms import it):

- :func:`read_report` -> :class:`ImmunizationReport` (``tables``: DT tables by
  section heading; ``charts``: plotly bar charts by section heading;
  ``text``: the page's visible text, for methods-text checks).
- :meth:`DTTable.to_frame` -> ``(all-Utf8 DataFrame named by the table's
  header cells, read-loss dict)`` for ``TransformManifest.record_read_loss``.
- :meth:`BarChart.to_frame` -> ``label`` / ``value`` / ``text`` rows.
- :func:`chart_n` -> the ``N = 1,014,890`` count in a chart or caption title.
- :func:`percent_to_proportion` / :func:`count_from_display` -> polars
  expressions for the display strings (``"65.0%"`` -> 0.65,
  ``"1,014,890"`` -> 1014890).

Usage::

    from src.etl.health.dph._immunization import read_report

    report = read_report(path)
    county, loss = report.tables["Data by County"].to_frame()
    totals = report.charts["Georgia Totals"]
"""

from __future__ import annotations

import html as html_lib
import json
import re
from dataclasses import dataclass
from pathlib import Path

import polars as pl

# A widget's JSON payload. The id is random per render; the section it sits in
# is what identifies it.
_WIDGET_RE = re.compile(
    r'<script type="application/json" data-for="(htmlwidget-[^"]+)">(.*?)</script>',
    re.S,
)
# flexdashboard page sections: <div id="data-by-county" class="section level1"
# ...>\n<h1>Data by County</h1>. Anchored on the section div so the "<h1>"
# string inside the DataTables print-button JavaScript is never taken for one.
_SECTION_RE = re.compile(
    r'<div id="[^"]*" class="section level1"[^>]*>\s*<h1>(.*?)</h1>', re.S
)
_TH_RE = re.compile(r"<th[^>]*>(.*?)</th>", re.S)
_TAG_RE = re.compile(r"<[^>]+>")
_N_RE = re.compile(r"N\s*=\s*([\d,]+)")


def _strip_tags(fragment: str) -> str:
    """Visible text of an HTML fragment: tags removed, entities decoded."""
    text = html_lib.unescape(_TAG_RE.sub(" ", fragment))
    return re.sub(r"\s+", " ", text).strip()


@dataclass(frozen=True)
class DTTable:
    """One DT (DataTables) htmlwidget: header cells and column-major data."""

    section: str
    headers: tuple[str, ...]
    columns: tuple[tuple[object, ...], ...]
    caption: str

    def to_frame(self) -> tuple[pl.DataFrame, dict]:
        """All-Utf8 DataFrame named by the header cells, plus a read-loss dict.

        Every cell is kept as its display string (``"65.0%"``, ``"1,897"``,
        and integer cells such as a birth year as ``"2008"``); typing happens
        in the transform. The widget's columns must all be the same length
        (``raw_rows`` is the longest), so a ragged widget fails here rather
        than silently dropping cells.
        """
        lengths = {len(col) for col in self.columns}
        raw_rows = max(lengths, default=0)
        if len(lengths) > 1:
            raise ValueError(
                f"{self.section!r}: ragged DT widget, column lengths {sorted(lengths)}"
            )
        if len(set(self.headers)) != len(self.headers):
            raise ValueError(f"{self.section!r}: duplicate headers {self.headers}")
        df = pl.DataFrame(
            {
                name: [None if v is None else str(v) for v in col]
                for name, col in zip(self.headers, self.columns, strict=True)
            },
            schema=dict.fromkeys(self.headers, pl.Utf8),
        )
        return df, {"raw_rows": raw_rows, "parsed_rows": df.height, "format": "dt"}


@dataclass(frozen=True)
class BarChart:
    """One plotly bar chart with a single trace: a value per label."""

    section: str
    title: str
    labels: tuple[str, ...]
    values: tuple[float, ...]
    texts: tuple[str, ...]

    def to_frame(self) -> pl.DataFrame:
        """``label`` (Utf8), ``value`` (Float64, as plotted), ``text`` (Utf8)."""
        return pl.DataFrame(
            {
                "label": list(self.labels),
                "value": [float(v) for v in self.values],
                "text": list(self.texts),
            },
            schema={"label": pl.Utf8, "value": pl.Float64, "text": pl.Utf8},
        )


@dataclass(frozen=True)
class ImmunizationReport:
    """Every table and bar chart in one report, keyed by section heading."""

    path: Path
    tables: dict[str, DTTable]
    charts: dict[str, BarChart]
    text: str


def _bar_chart(section: str, x: dict) -> BarChart:
    traces = x.get("data") or []
    if len(traces) != 1 or traces[0].get("type") != "bar":
        raise ValueError(f"{section!r}: expected one plotly bar trace, got {traces!r}")
    trace = traces[0]
    title = x.get("layout", {}).get("title")
    if isinstance(title, dict):
        title = title.get("text")
    # A horizontal bar chart carries its labels on y and values on x.
    horizontal = trace.get("orientation") == "h"
    labels = trace["y"] if horizontal else trace["x"]
    values = trace["x"] if horizontal else trace["y"]
    texts = trace.get("text") or [None] * len(values)
    if not (len(labels) == len(values) == len(texts)):
        raise ValueError(f"{section!r}: bar trace lengths differ")
    return BarChart(
        section=section,
        title=_strip_tags(title or ""),
        labels=tuple(labels),
        values=tuple(values),
        texts=tuple(texts),
    )


def read_report(path: Path) -> ImmunizationReport:
    """Parse one DPH immunization report into its widgets.

    Each widget is keyed by the heading of the ``section level1`` div it sits
    in. A section holding two widgets of one kind, or a widget that is
    neither a DT table (``x.container``) nor a plotly chart (``x.layout``),
    raises: the transforms pin their sections and must never guess.
    """
    page = Path(path).read_text(encoding="utf-8")
    sections = [
        (m.start(), _strip_tags(m.group(1))) for m in _SECTION_RE.finditer(page)
    ]
    tables: dict[str, DTTable] = {}
    charts: dict[str, BarChart] = {}
    for m in _WIDGET_RE.finditer(page):
        before = [name for pos, name in sections if pos < m.start()]
        if not before:
            raise ValueError(
                f"{Path(path).name}: widget {m.group(1)} before any section"
            )
        section = before[-1]
        x = json.loads(m.group(2))["x"]
        if "container" in x:
            if section in tables:
                raise ValueError(f"{Path(path).name}: two tables in {section!r}")
            tables[section] = DTTable(
                section=section,
                headers=tuple(_strip_tags(h) for h in _TH_RE.findall(x["container"])),
                columns=tuple(tuple(col) for col in x["data"]),
                caption=_strip_tags(x.get("caption") or ""),
            )
        elif "layout" in x:
            if section in charts:
                raise ValueError(f"{Path(path).name}: two charts in {section!r}")
            charts[section] = _bar_chart(section, x)
        else:
            raise ValueError(
                f"{Path(path).name}: unrecognized widget in {section!r}: "
                f"{sorted(x)[:8]}"
            )
    visible = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S)
    visible = re.sub(r"<img\b[^>]*>", " ", visible)
    return ImmunizationReport(
        path=Path(path), tables=tables, charts=charts, text=_strip_tags(visible)
    )


def chart_n(title: str) -> int:
    """The cohort count in a chart or caption title (``"..., N = 1,014,890"``)."""
    found = _N_RE.findall(title)
    if len(found) != 1:
        raise ValueError(f"expected one 'N = ...' in title, found {found}: {title!r}")
    return int(found[0].replace(",", ""))


def percent_to_proportion(column: str, *, strict: bool = True) -> pl.Expr:
    """``"65.0%"`` -> 0.65: strip ``%``, divide by 100, round to 4 decimals.

    The reports print percentages to one decimal (0.001 as a proportion), so
    rounding to 4 decimals only removes float noise from the division
    (72.7 / 100 = 0.7270000000000001). ``strict`` (default) makes a cell that
    is not a number raise instead of becoming NULL: the reports suppress
    nothing, so a non-numeric cell is a source change.
    """
    return (
        pl.col(column)
        .str.strip_chars()
        .str.strip_suffix("%")
        .cast(pl.Float64, strict=strict)
        .truediv(100.0)
        .round(4)
    )


def count_from_display(column: str, *, strict: bool = True) -> pl.Expr:
    """``"1,014,890"`` -> 1014890 (Int64): thousands commas removed."""
    return (
        pl.col(column)
        .str.strip_chars()
        .str.replace_all(",", "", literal=True)
        .cast(pl.Int64, strict=strict)
    )
