"""Download CDC Mapping Injury, Overdose, and Violence (MIOV) Georgia rows.

Topics (``data/bronze/health/cdc_miov/{topic}/``; ``docs/health-data-sources.md`` F1):

- ``miov_county`` (shared bronze; feeds ``overdose_deaths``,
  ``suicide_deaths``, ``homicide_deaths`` and ``firearm_deaths``): Socrata
  ``psx4-wq38`` ("Mapping Injury, Overdose, and Violence - County"),
  Georgia rows only (``$where=st_geoid='13'``): every county x intent x
  period (2019-2024 annual plus a trailing 12 months).
- ``miov_tract_group`` (shared bronze; feeds the later ``..._tract_group``
  topics): Socrata ``4day-mt2f`` ("Mapping Injury, Overdose, and Violence -
  Census Tract"), Georgia rows only (``$where=st_geoid='13'``): every tract
  group x intent x period (2022-2024 plus a trailing 12 months).

Each directory holds one CSV as the API serves it (every column, ordered by
``:id``) plus the dataset's Socrata metadata JSON as served. Both datasets
are edited in place (the trailing 12 months roll forward, annual rows are
replaced when finalized), so each pull is a dated snapshot:
``{stem}_{dataset}_YYYY-MM-DD.csv`` (UTC retrieval date). A re-run skips a
directory that already holds a snapshot unless ``--force`` is passed; the
``data_as_of`` and ``ttm_date_range`` values found in the file go into the
provenance notes.

Usage:
    uv run python -m src.etl.health.cdc_miov.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/cdc_miov/download.py"
SUB_DIR = dl.BRONZE_ROOT / "cdc_miov"
TOPICS = ("miov_county", "miov_tract_group")

GA_WHERE = "st_geoid='13'"
# topic -> (Socrata id, expected name, file stem, description of the geography)
DATASETS = {
    "miov_county": (
        "psx4-wq38",
        "Mapping Injury, Overdose, and Violence - County",
        "miov_county",
        "Georgia counties",
    ),
    "miov_tract_group": (
        "4day-mt2f",
        "Mapping Injury, Overdose, and Violence - Census Tract",
        "miov_tract_group",
        "Georgia census-tract groups (merged 2020 tracts of at least 10,000 people)",
    ),
}
MIOV_PAGE = "https://www.cdc.gov/injury-violence-data/data-vis/index.html"


def _as_of_notes(path) -> list[str]:
    """Distinct period / data_as_of / ttm_date_range combinations, with row counts."""
    combos: collections.Counter = collections.Counter()
    geos = set()
    with path.open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            combos[
                (row["period"], row["data_as_of"][:10], row.get("ttm_date_range", ""))
            ] += 1
            geos.add(row["geoid"])
    parts = [
        f"`{p}` as of {a}" + (f" ({t})" if t else "") + f": {n} rows"
        for (p, a, t), n in sorted(combos.items())
    ]
    return [
        f"`{path.name}`: {sum(combos.values())} rows, {len(geos)} distinct `geoid`. "
        "Period, `data_as_of` and `ttm_date_range` in the file: "
        + "; ".join(parts)
        + "."
    ]


def _pull(topic: str, force: bool) -> None:
    dataset, name, stem, geo = DATASETS[topic]
    out = SUB_DIR / topic
    existing = sorted(out.glob(f"{stem}_{dataset}_????-??-??.csv"))
    if existing and not force:
        logger.info("exists, skipping: %s", existing[-1])
    else:
        sess = dl.session()
        stamp = dl.today()
        meta_path = out / f"{stem}_metadata_{dataset}_{stamp}.json"
        dl.socrata_metadata(sess, dataset, meta_path, force=True)
        served = json.loads(meta_path.read_bytes()).get("name")
        if served != name:
            raise RuntimeError(
                f"{dataset}: dataset is now {served!r}, expected {name!r}"
            )
        dl.socrata_csv(
            sess,
            dataset,
            out / f"{stem}_{dataset}_{stamp}.csv",
            where=GA_WHERE,
            force=True,
        )
    csvs = sorted(out.glob(f"{stem}_{dataset}_????-??-??.csv"))
    notes = [
        "One request per snapshot with `$limit` above the Georgia row count "
        "(counted first) and `$order=:id`; the row count is checked after "
        "writing. The URL shown is the latest snapshot's.",
        "The dataset is edited in place; the date in each file name is the UTC "
        "retrieval date. Re-pull to add a snapshot (`--force`).",
        "Counts of 1-9 deaths are served as the string `1-9` in `count_sup`, with "
        "a modeled rate (`rate_m=1`) and a credible interval in `rate_m_ci`.",
    ]
    for p in csvs:
        notes += _as_of_notes(p)
    dl.write_provenance(
        out,
        topic=f"health/cdc_miov/{topic}",
        script=SCRIPT,
        sources=[
            dl.Source(
                f"{stem}_{dataset}_????-??-??.csv",
                f"CDC Injury Center, {name} (`{dataset}`): {geo}, every intent and "
                f"period, Georgia rows (`{GA_WHERE}`), every column as the Socrata "
                "API serves it",
                dl.socrata_csv_url_for(csvs[-1], dataset, GA_WHERE),
                method="scripted fetch, Socrata API (Georgia filter in the query)",
            ),
            dl.Source(
                f"{stem}_metadata_{dataset}_????-??-??.json",
                f"Socrata metadata for `{dataset}`: columns, descriptions, "
                "update times",
                dl.socrata_metadata_url(dataset),
                method="scripted fetch, Socrata API",
            ),
        ],
        landing_page=MIOV_PAGE,
        coverage=(
            f"{geo}; deaths and crude rates per 100,000 for drug overdose "
            "(unintentional or undetermined), suicide, firearm suicide, homicide, "
            "firearm homicide and all firearm deaths; annual periods plus a "
            "provisional trailing 12 months"
        ),
        citation=(
            "Centers for Disease Control and Prevention, National Center for "
            "Injury Prevention and Control, Mapping Injury, Overdose, and "
            "Violence (data.cdc.gov)."
        ),
        notes=notes,
    )


def miov_county(force: bool) -> None:
    _pull("miov_county", force)


def miov_tract_group(force: bool) -> None:
    _pull("miov_tract_group", force)


RUNNERS = {"miov_county": miov_county, "miov_tract_group": miov_tract_group}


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
