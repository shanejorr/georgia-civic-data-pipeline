"""Pull OASIS Mapping Tool census-tract exports into bronze (``health/oasis/maps_*``).

The Data Table Tool has no tract geography; the Mapping Tool
(``https://oasis.state.ga.us/gis/TrendableMaps/ags*.aspx``) draws 2020 census
tracts in fixed 5-year windows and, once a map is drawn, offers a Save Data
button that returns the map's values as an Excel file. This extractor repeats
what a browser does on the ASP.NET form (``docs/health-data-sources.md``,
"Tract exports"):

1. GET the page (session cookie, ``__VIEWSTATE`` / ``__EVENTVALIDATION``);
2. POST "Get Map!" with Mapping Unit = Census Tract, Aggregation = 5-Year
   Aggregates, the measure, and the latest year (the server draws the latest
   window, "2021-2025", and the time list now offers every window); every
   other control stays at the page's default (all causes, races, sexes, ages);
3. for an earlier window, choose it in that time list and POST "Get Map!"
   again from the drawn map's form;
4. POST "Save Data" from the drawn map's form; the response is the ``.xlsx``.

Each file is saved as served (the workbook's own "Created:" stamp makes the
bytes differ between pulls, so a file on disk is never re-pulled without
``--force``) and checked: its title names the window, and it has one row per
2020 tract (2,796).

Pulled: the mortality map's deaths, YPLL 75 and average age at death, and the
overdose-death map's deaths, for 2001-2005 through 2021-2025 (the 1996-2000
window is before the 2000 start).

Usage:
    uv run python -m src.etl.health.oasis.maps [--force]
"""

from __future__ import annotations

import argparse
import logging
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path

import openpyxl

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/oasis/maps.py"
BASE = "https://oasis.state.ga.us/gis/TrendableMaps/"
OASIS_DIR = dl.BRONZE_ROOT / "oasis"
WINDOW_END_YEARS = (2005, 2010, 2015, 2020, 2025)
TRACT_COUNT = 2796
TIMEOUT_S = 900


@dataclass(frozen=True)
class MapExport:
    page: str  # e.g. agsMortTrend.aspx
    topic: str  # bronze directory name
    measure: str  # drpMeasure value
    slug: str  # file-name part
    cause: str = "all causes"  # the page's default cause selection


EXPORTS = (
    MapExport("agsMortTrend.aspx", "maps_mortality", "Deaths", "deaths"),
    MapExport(
        "agsMortTrend.aspx",
        "maps_mortality",
        "Years of Potential Life Lost (YPLL) 75",
        "ypll75",
    ),
    MapExport("agsMortTrend.aspx", "maps_mortality", "Average Age at Death", "avg_age"),
    MapExport(
        "agsDrugODTrend.aspx",
        "maps_mortalitydrugoverdoses",
        "Deaths",
        "od_deaths",
        "all drug overdoses",
    ),
)


class _Form(HTMLParser):
    """Collects an ASP.NET form's hidden fields, selects and submit buttons."""

    def __init__(self) -> None:
        super().__init__()
        self.hidden: list[tuple[str, str]] = []
        self.selects: dict[str, list[tuple[str, bool]]] = {}
        self.submits: dict[str, str] = {}
        self._select: str | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input":
            kind = a.get("type", "text")
            if kind == "hidden" and a.get("name"):
                self.hidden.append((a["name"], a.get("value") or ""))
            elif kind == "submit" and a.get("name"):
                self.submits[a["name"]] = a.get("value") or ""
        elif tag == "select" and a.get("name"):
            self._select = a["name"]
            self.selects[self._select] = []
        elif tag == "option" and self._select:
            self.selects[self._select].append((a.get("value") or "", "selected" in a))

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None


def _parse(html: str) -> _Form:
    form = _Form()
    form.feed(html)
    return form


def form_data(form: _Form, overrides: dict[str, str], button: str) -> list[tuple]:
    """The fields a browser posts: hidden fields, each select's selected
    options (its first option when none is marked), the overrides, and the
    clicked button. The page's data-source picker is not part of the form."""
    data = [(k, v) for k, v in form.hidden]
    for name, options in form.selects.items():
        if name == "datasource":
            continue
        if name in overrides:
            data.append((name, overrides[name]))
            continue
        chosen = [v for v, sel in options if sel] or [options[0][0]] if options else []
        data += [(name, v) for v in chosen]
    data.append((button, form.submits[button]))
    return data


def window_label(end_year: int) -> str:
    return f"{end_year - 4}-{end_year}"


def check_export(content: bytes, window: str) -> tuple[str, int]:
    """Title and tract-row count of an export; raises if either is wrong."""
    wb = openpyxl.load_workbook(BytesIO(content), read_only=True)
    rows = list(wb[wb.sheetnames[0]].iter_rows(values_only=True))
    title = str(rows[0][0] or "")
    tracts = sum(
        1
        for r in rows
        if r and isinstance(r[0], str) and re.fullmatch(r"13\d{9}", r[0])
    )
    if window not in title or "Census Tract" not in title:
        raise ValueError(f"unexpected title {title!r} for window {window}")
    if tracts != TRACT_COUNT:
        raise ValueError(f"{tracts} tract rows, expected {TRACT_COUNT}")
    return title, tracts


def pull(export: MapExport, end_year: int, *, force: bool) -> Path:
    window = window_label(end_year)
    dest = OASIS_DIR / export.topic / f"{export.slug}_{window}.xlsx"
    if dest.exists() and not force:
        logger.info("exists, skipping: %s", dest)
        return dest
    sess = dl.session()
    url = BASE + export.page
    page = _parse(dl.get(sess, url, timeout=TIMEOUT_S).text)
    overrides = {
        "drpMappingUnit": "Census Tract",
        "drpTimeRange": "FiveZero Aggregate",
        "lstTime": str(WINDOW_END_YEARS[-1]),
        "drpMeasure": export.measure,
    }
    drawn = dl.request(
        sess,
        "POST",
        url,
        data=form_data(page, overrides, "imgSubmit"),
        timeout=TIMEOUT_S,
    )
    drawn_form = _parse(drawn.text)
    # The first draw lists the 5-year windows in the time list (the latest is
    # selected); an earlier window is chosen there and drawn again.
    windows = [v for v, _ in drawn_form.selects.get("lstTime", [])]
    if window not in windows:
        raise RuntimeError(f"{export.page}: window {window} not offered: {windows}")
    if window != windows[0]:
        redraw = {**overrides, "lstTime": window}
        drawn = dl.request(
            sess,
            "POST",
            url,
            data=form_data(drawn_form, redraw, "imgSubmit"),
            timeout=TIMEOUT_S,
        )
        drawn_form = _parse(drawn.text)
    if "ImgSaveData" not in drawn_form.submits:
        raise RuntimeError(f"{export.page} {window}: no Save Data button after Get Map")
    saved = dl.request(
        sess,
        "POST",
        url,
        data=form_data(drawn_form, {}, "ImgSaveData"),
        timeout=TIMEOUT_S,
    )
    if "spreadsheetml" not in saved.headers.get("content-type", ""):
        raise RuntimeError(
            f"{export.page} {window}: Save Data did not return a workbook"
        )
    title, tracts = check_export(saved.content, window)
    dl.write_bytes_atomic(dest, saved.content)
    logger.info("%s: %s (%d tracts)", dest.name, title, tracts)
    return dest


def write_provenance(topic: str) -> None:
    out = OASIS_DIR / topic
    exports = [e for e in EXPORTS if e.topic == topic]
    page = exports[0].page
    dl.write_provenance(
        out,
        topic=f"health/oasis/{topic}",
        script=SCRIPT,
        sources=[
            dl.Source(
                f"{e.slug}_*.xlsx",
                f"OASIS Mapping Tool Save Data export: {e.measure}, by 2020 census "
                f"tract of residence, 5-year aggregate, {e.cause}, all races, "
                "ethnicities, sexes and ages",
                BASE + e.page,
                method="scripted ASP.NET form post (Get Map!, then Save Data)",
            )
            for e in exports
        ],
        landing_page=BASE + page,
        coverage=(
            "Fixed 5-year windows 2001-2005 through 2021-2025 (the window is in "
            "each file name and title row); all 2,796 2020 census tracts"
        ),
        citation=(
            "Online Analytical Statistical Information System (OASIS), Mapping "
            "Tool, Georgia Department of Public Health, Office of Health "
            "Indicators for Planning (OHIP)."
        ),
        notes=[
            "Selections: Mapping Unit = Census Tract; Aggregation = 5-Year "
            "Aggregates; time = the window (chosen from the window list the first "
            "Get Map draws); Measure as above; every other control at the page default "
            "(cause: all causes for mortality, all drug overdoses for the overdose "
            "map; all races, ethnicities, sexes, ages; education all).",
            "Each workbook: a title row, a header row, one row per tract GEOID, "
            "then source and citation lines (with the file's creation time, so "
            "the bytes differ between pulls). Counts under 5 are shown as `0-4`; "
            "an average age at death on fewer than 5 deaths as `*`.",
            "The served file name carries a timestamp "
            "(`dph_mt_Number_of_Deaths_by_Census_Tract_of_Residence__All_…xlsx`); "
            "bronze uses `{measure}_{window}.xlsx`.",
        ],
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    failures = []
    for export in EXPORTS:
        for end_year in WINDOW_END_YEARS:
            try:
                pull(export, end_year, force=args.force)
            except Exception as exc:  # noqa: BLE001 - report and continue
                logger.error("%s %s: %s", export.slug, end_year, exc)
                failures.append((export.slug, end_year))
    for topic in sorted({e.topic for e in EXPORTS}):
        write_provenance(topic)
    if failures:
        raise SystemExit(f"failed: {failures}")


if __name__ == "__main__":
    main()
