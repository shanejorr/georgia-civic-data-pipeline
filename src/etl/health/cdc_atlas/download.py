"""Download CDC heart disease and stroke mortality (atlas) Georgia rows.

Topics (``data/bronze/health/cdc_atlas/{topic}/``; ``docs/health-data-sources.md`` A3):

- ``heart_disease_mortality``: the seven 3-year-window datasets "Heart
  Disease Mortality Data Among US Adults (35+) by State/Territory and County
  - {window}" (2015-2017 through 2022-2024; data.cdc.gov has no 2020-2022
  window: CDC posted that one only as an ArcGIS Living Atlas layer, not
  pulled).
- ``stroke_mortality``: the seven matching "Stroke Mortality Data ..."
  datasets.
- ``heart_stroke_trends`` (shared bronze; feeds both topics above):
  ``7b9s-s8ck``, "Rates and Trends in Heart Disease and Stroke Mortality
  Among US Adults (35+) by County, Age Group, Race/Ethnicity, and Sex -
  2000-2019".

All from data.cdc.gov (Socrata), Georgia rows only
(``$where=locationabbr='GA'``: the state row(s) and every county), one CSV
per dataset as the API serves it (every column, ordered by ``:id``), plus
each dataset's Socrata metadata JSON as served. Each window's dataset title
is checked against the expected window before anything is written. Files
are named by condition and window, e.g. ``heart_disease_2022_2024_mri7-5jtw.csv``
and ``heart_disease_2022_2024_metadata_mri7-5jtw.json``. The window
datasets are fixed releases (a new window is a new dataset id: add it to
the table below).

Usage:
    uv run python -m src.etl.health.cdc_atlas.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import json
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/cdc_atlas/download.py"
SUB_DIR = dl.BRONZE_ROOT / "cdc_atlas"
TOPICS = ("heart_disease_mortality", "stroke_mortality", "heart_stroke_trends")

GA_WHERE = "locationabbr='GA'"
HEART_TITLE = (
    "Heart Disease Mortality Data Among US Adults (35+) by State/Territory and "
    "County – {w}"
)
STROKE_TITLE = (
    "Stroke Mortality Data Among US Adults (35+) by State/Territory and County – {w}"
)
# window -> Socrata id (names checked against metadata 2026-10-23)
HEART_WINDOWS = {
    "2022-2024": "mri7-5jtw",
    "2021-2023": "th8y-thx5",
    "2019-2021": "55yu-xksw",
    "2018-2020": "jiwm-ppbh",
    "2017-2019": "s6p7-fvbw",
    "2016-2018": "6x7h-usvx",
    "2015-2017": "mfvi-hkb9",
}
STROKE_WINDOWS = {
    "2022-2024": "y5ii-knwc",
    "2021-2023": "cpdh-8cna",
    "2019-2021": "vutr-sfkh",
    "2018-2020": "g5fg-bgtw",
    "2017-2019": "ua33-yiiu",
    "2016-2018": "tqwu-4a7k",
    "2015-2017": "v246-z5tb",
}
TRENDS_ID = "7b9s-s8ck"
TRENDS_TITLE = (
    "Rates and Trends in Heart Disease and Stroke Mortality Among US Adults (35+) "
    "by County, Age Group, Race/Ethnicity, and Sex – 2000-2019"
)
ATLAS_PAGE = "https://www.cdc.gov/heart-disease-stroke-atlas/about/"
CITATION = (
    "Centers for Disease Control and Prevention, Division for Heart Disease and "
    "Stroke Prevention, Interactive Atlas of Heart Disease and Stroke data "
    "(data.cdc.gov)."
)
COMMON_NOTES = [
    "One request per dataset with `$limit` above the Georgia row count (counted "
    "first) and `$order=:id`, so each file is complete and stable; the row count "
    "is checked after writing.",
    "Each dataset's title in its metadata was checked against the window in the "
    "file name before the data was saved.",
    "Some views carry Socrata computed-region or geocoded columns; the CSV export "
    "keeps the columns each view serves, unchanged, so columns differ slightly "
    "between windows.",
]


def _pull(
    sess, out, stem: str, dataset: str, title: str, force: bool
) -> list[dl.Source]:
    meta_path = out / f"{stem}_metadata_{dataset}.json"
    csv_path = out / f"{stem}_{dataset}.csv"
    dl.socrata_metadata(sess, dataset, meta_path, force=force)
    served = json.loads(meta_path.read_bytes()).get("name")
    if served != title:
        raise RuntimeError(f"{dataset}: title is {served!r}, expected {title!r}")
    dl.socrata_csv(sess, dataset, csv_path, where=GA_WHERE, force=force)
    return [
        dl.Source(
            csv_path.name,
            f"{title} (`{dataset}`): Georgia rows (`{GA_WHERE}`), every column as "
            "the Socrata API serves it",
            dl.socrata_csv_url_for(csv_path, dataset, GA_WHERE),
            method="scripted fetch, Socrata API (Georgia filter in the query)",
        ),
        dl.Source(
            meta_path.name,
            f"Socrata metadata for `{dataset}`: columns, descriptions, update times",
            dl.socrata_metadata_url(dataset),
            method="scripted fetch, Socrata API",
        ),
    ]


def _windows(
    topic: str, prefix: str, windows: dict[str, str], title: str, force: bool
) -> None:
    out = SUB_DIR / topic
    sess = dl.session()
    sources: list[dl.Source] = []
    for window, dataset in windows.items():
        stem = f"{prefix}_{window.replace('-', '_')}"
        sources += _pull(sess, out, stem, dataset, title.format(w=window), force)
    condition = "heart disease" if prefix == "heart_disease" else "stroke"
    dl.write_provenance(
        out,
        topic=f"health/cdc_atlas/{topic}",
        script=SCRIPT,
        sources=sources,
        landing_page=ATLAS_PAGE,
        coverage=(
            f"Georgia and its 159 counties; {condition} death rates among adults "
            "35+, age-standardized and spatially smoothed, by sex and "
            "race/ethnicity, for seven overlapping 3-year windows (2015-2017, "
            "2016-2018, 2017-2019, 2018-2020, 2019-2021, 2021-2023, 2022-2024; "
            "data.cdc.gov has no 2020-2022 window)"
        ),
        citation=CITATION,
        notes=[
            *COMMON_NOTES,
            "Older undated releases (`48mw-5apu` heart, `kgsi-35re` stroke) are "
            "intentionally not pulled.",
        ],
    )


def heart_disease_mortality(force: bool) -> None:
    _windows(
        "heart_disease_mortality", "heart_disease", HEART_WINDOWS, HEART_TITLE, force
    )


def stroke_mortality(force: bool) -> None:
    _windows("stroke_mortality", "stroke", STROKE_WINDOWS, STROKE_TITLE, force)


def heart_stroke_trends(force: bool) -> None:
    out = SUB_DIR / "heart_stroke_trends"
    sources = _pull(
        dl.session(),
        out,
        "heart_stroke_trends_2000_2019",
        TRENDS_ID,
        TRENDS_TITLE,
        force,
    )
    dl.write_provenance(
        out,
        topic="health/cdc_atlas/heart_stroke_trends",
        script=SCRIPT,
        sources=sources,
        landing_page=ATLAS_PAGE,
        coverage=(
            "Georgia's 159 counties, 2000-2019; heart disease and stroke death "
            "rates among adults 35+ by age group, race/ethnicity and sex, with "
            "95% credible intervals (feeds both atlas topics)"
        ),
        citation=CITATION,
        notes=COMMON_NOTES,
    )


RUNNERS = {
    "heart_disease_mortality": heart_disease_mortality,
    "stroke_mortality": stroke_mortality,
    "heart_stroke_trends": heart_stroke_trends,
}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--topics", help=f"comma list of {TOPICS}")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for topic in dl.parse_topics(args.topics, TOPICS):
        RUNNERS[topic](args.force)


if __name__ == "__main__":
    main()
