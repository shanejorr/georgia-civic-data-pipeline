"""Download the Census Community Resilience Estimates (CRE) into bronze.

Feeds ``census/cre/community_resilience`` (docs/health-data-sources.md
section H5): the Census Bureau's estimates of the population with 0, 1-2 or
3+ of ten social-vulnerability risk factors (income-to-poverty, household
composition, disability, crowding, no vehicle, broadband, health insurance,
age 65+, employment, ...), by county and tract, with margins of error.

Source: the CRE datasets page
(https://www.census.gov/programs-surveys/community-resilience-estimates/data/datasets.html)
lists one set of flat CSVs per edition on www2.census.gov. Editions 2016
through 2024 are offered (2016-2018 and 2020 were (re)posted 2026-05-28;
2024 released 2026-01-29); every edition is pulled (the 2000-on rule).
Each edition's national county file and national tract file are kept whole,
as served (all states; Georgia is ``STATE == 13`` - the files carry no
Georgia-only variant), with the edition's file-layout PDF beside them.
Publisher file names are kept verbatim. Keyless file downloads (no Census
API key); the Census data API's ``{year}/cre`` endpoint serves the same
estimates but the CSVs are the canonical published product.

Not pulled: the combined ``CRE_{yy}.csv`` (state + county + tract in one),
the state / national / CBSA files, and the rankings workbooks (derived).

Outputs (``data/bronze/census/cre/community_resilience/``):
``CRE_{yy}_County.csv``, ``CRE_{yy}_Tract.csv``,
``cre_file_layout_{year}.pdf`` for each edition, + ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.cre.community_resilience.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

TOPIC = "census/cre/community_resilience"
BRONZE_DIR = Path("data/bronze/census/cre/community_resilience")

LANDING_PAGE = (
    "https://www.census.gov/programs-surveys/community-resilience-estimates/"
    "data/datasets.html"
)
_DATA = "https://www2.census.gov/programs-surveys/demo/datasets/community-resilience"
_DOCS = (
    "https://www2.census.gov/programs-surveys/demo/technical-documentation/"
    "community-resilience"
)

EDITIONS: tuple[int, ...] = tuple(range(2016, 2025))
LEVEL_FILES: tuple[str, ...] = ("County", "Tract")


def data_file(edition: int, level: str) -> str:
    return f"CRE_{edition % 100:02d}_{level}.csv"


def layout_file(edition: int) -> str:
    return f"cre_file_layout_{edition}.pdf"


def files() -> list[tuple[str, str]]:
    """(bronze file name, verbatim URL) for every pinned file."""
    out = []
    for ed in EDITIONS:
        for level in LEVEL_FILES:
            name = data_file(ed, level)
            out.append((name, f"{_DATA}/{ed}/{name}"))
        out.append((layout_file(ed), f"{_DOCS}/{ed}/{layout_file(ed)}"))
    return out


def download(*, force: bool = False) -> None:
    sess = dl.session()
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    for name, url in files():
        dl.download(sess, url, BRONZE_DIR / name, force=force)

    first, last = EDITIONS[0], EDITIONS[-1]
    dl.write_provenance(
        BRONZE_DIR,
        topic=TOPIC,
        script="src/etl/census/cre/community_resilience/download.py",
        sources=[
            dl.Source(
                "CRE_*_County.csv",
                f"Community Resilience Estimates, editions {first}-{last}: national "
                "county file (all states), as served",
                f"{_DATA}/{{edition}}/CRE_{{yy}}_County.csv",
            ),
            dl.Source(
                "CRE_*_Tract.csv",
                f"Community Resilience Estimates, editions {first}-{last}: national "
                "tract file (all states), as served",
                f"{_DATA}/{{edition}}/CRE_{{yy}}_Tract.csv",
            ),
            dl.Source(
                "cre_file_layout_*.pdf",
                "CRE file layout (column definitions), one per edition",
                f"{_DOCS}/{{edition}}/cre_file_layout_{{edition}}.pdf",
            ),
        ],
        landing_page=LANDING_PAGE,
        coverage=(
            f"Editions {first}-{last} (all offered); county and tract, all states "
            "(Georgia: STATE 13). Keyless www2.census.gov file downloads."
        ),
        citation=(
            "U.S. Census Bureau, Community Resilience Estimates "
            f"({first}-{last} editions)."
        ),
        notes=[
            "Files are kept whole and byte-for-byte as served; publisher file "
            "names are kept verbatim.",
            "An edition's tract geography follows its ACS base: check each "
            "edition's tract vintage before joining to the 2020 tracts dimension.",
        ],
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()
    download(force=args.force)


if __name__ == "__main__":
    main()
