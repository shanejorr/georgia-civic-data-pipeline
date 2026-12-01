"""Download CDC PLACES (2025 release) Georgia rows for the health domain.

Topics (``data/bronze/health/cdc_places/{topic}/``; ``docs/health-data-sources.md`` B1):

- ``places`` (shared bronze; feeds the PLACES category topics
  ``chronic_conditions``, ``prevention_services``, ``risk_behaviors``,
  ``health_related_social_needs`` and, if wanted, disability and health
  status): the 2025 release's census-tract (``cwsq-ngmh``) and county
  (``swc5-untb``) datasets from data.cdc.gov (Socrata), Georgia rows only
  (``$where=stateabbr='GA'`` in the query), one CSV each as the API serves
  it (every column, ordered by ``:id``), plus each dataset's Socrata
  metadata JSON as served (column descriptions, release, update times).

  The place (``eav7-hnsx``) and ZCTA (``qnzd-25i4``) datasets are skipped
  (no place or ZCTA dimension), and so are past releases (CDC says releases
  are not comparable). A future release is a new dataset id: add it as new
  files named for its release, so history accumulates.

Usage:
    uv run python -m src.etl.health.cdc_places.download [--topics places] [--force]
"""

from __future__ import annotations

import argparse
import json
import logging

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/cdc_places/download.py"
SUB_DIR = dl.BRONZE_ROOT / "cdc_places"
TOPICS = ("places",)

RELEASE = "2025"
GA_WHERE = "stateabbr='GA'"
# level -> (Socrata id, expected name)
DATASETS = {
    "tract": (
        "cwsq-ngmh",
        "PLACES: Local Data for Better Health, Census Tract Data, 2025 release",
    ),
    "county": (
        "swc5-untb",
        "PLACES: Local Data for Better Health, County Data, 2025 release",
    ),
}
PLACES_PAGE = "https://www.cdc.gov/places/"


def places(force: bool) -> None:
    out = SUB_DIR / "places"
    sess = dl.session()
    sources = []
    for level, (dataset, name) in DATASETS.items():
        stem = f"places_{level}_{RELEASE}_release"
        meta_path = out / f"{stem}_metadata_{dataset}.json"
        dl.socrata_metadata(sess, dataset, meta_path, force=force)
        served = json.loads(meta_path.read_bytes()).get("name")
        if served != name:
            raise RuntimeError(
                f"{dataset}: dataset is now {served!r}, expected {name!r}"
            )
        csv_path = out / f"{stem}_{dataset}.csv"
        dl.socrata_csv(sess, dataset, csv_path, where=GA_WHERE, force=force)
        sources += [
            dl.Source(
                csv_path.name,
                f"CDC PLACES, {level} data, {RELEASE} release (`{dataset}`): "
                "Georgia rows (`stateabbr='GA'`), every column, as the Socrata "
                "API serves them",
                dl.socrata_csv_url_for(csv_path, dataset, GA_WHERE),
                method="scripted fetch, Socrata API (Georgia filter in the query)",
            ),
            dl.Source(
                meta_path.name,
                f"Socrata metadata for `{dataset}` ({name}): columns, "
                "descriptions, attribution, update times",
                dl.socrata_metadata_url(dataset),
                method="scripted fetch, Socrata API",
            ),
        ]
    dl.write_provenance(
        out,
        topic="health/cdc_places/places",
        script=SCRIPT,
        sources=sources,
        landing_page=PLACES_PAGE,
        coverage=(
            "Georgia census tracts (2020 vintage) and counties; PLACES 2025 "
            "release (BRFSS 2023 for most measures, 2022 for some; see each "
            "row's `year`); 40 model-based adult measures with 95% CIs: crude "
            "prevalence for tracts, crude and age-adjusted prevalence for counties"
        ),
        citation=(
            "Centers for Disease Control and Prevention, PLACES: Local Data for "
            "Better Health, 2025 release (data.cdc.gov)."
        ),
        notes=[
            "One request per dataset with `$limit` above the Georgia row count "
            "(counted first with `$select=count(*)`) and `$order=:id`, so the "
            "file is complete and stable; the row count is checked after writing.",
            "Socrata adds computed-region columns to some views; the CSV export "
            "carries the columns the API serves for the view, unchanged.",
            "Place (`eav7-hnsx`) and ZCTA (`qnzd-25i4`) datasets and past "
            "releases are intentionally not pulled.",
        ],
    )


RUNNERS = {"places": places}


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
