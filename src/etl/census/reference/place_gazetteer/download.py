"""Download the Census Gazetteer place file for the global ``places`` dimension.

Bronze-only (``census/reference/place_gazetteer`` is a tombstone entry in
``topic-status.yaml``): the 2025 Gazetteer file for Georgia's places gives each
incorporated place its land area and internal point. The 2025 Gazetteer is on
January 1, 2025 boundaries, the boundaries PEP Vintage 2025 uses. Names, codes
and counties come from the PEP city and town files in
``data/bronze/census/pep/resident_population/`` instead
(``src/etl/build_places_dimension.py``).

Columns (record layout:
https://www.census.gov/programs-surveys/geography/technical-documentation/records-layout/gaz-record-layouts.html):
USPS, GEOID (7-digit state + place code), ANSICODE, NAME, LSAD, FUNCSTAT,
ALAND, AWATER (square meters), ALAND_SQMI, AWATER_SQMI (square miles),
INTPTLAT, INTPTLONG (plus GEOIDFQ from 2024). The 2025 file is
pipe-delimited (earlier years were tab-delimited).

Usage:
    uv run python -m src.etl.census.reference.place_gazetteer.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.pep._download import PinnedFile, download_all

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/place_gazetteer")

GAZETTEER_YEAR = 2025
_GAZ = (
    "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/"
    f"{GAZETTEER_YEAR}_Gazetteer"
)

FILES: tuple[PinnedFile, ...] = (
    PinnedFile(
        name=f"{GAZETTEER_YEAR}_gaz_place_13.txt",
        url=f"{_GAZ}/{GAZETTEER_YEAR}_gaz_place_13.txt",
        description=(
            f"{GAZETTEER_YEAR} Census Gazetteer File, places, Georgia (pipe-delimited)"
        ),
    ),
)

REQUIRED_COLUMNS = (
    "GEOID",
    "NAME",
    "LSAD",
    "FUNCSTAT",
    "ALAND_SQMI",
    "INTPTLAT",
    "INTPTLONG",
)


def _check_gazetteer_header(path: Path) -> None:
    first = path.read_text(encoding="latin-1").splitlines()[0]
    header = [c.strip() for c in first.split("|" if "|" in first else "\t")]
    missing = [c for c in REQUIRED_COLUMNS if c not in header]
    if missing:
        raise RuntimeError(f"{path.name}: expected columns missing: {missing}")


def download(*, force: bool = False) -> None:
    download_all(BRONZE_DIR, FILES, force=force)
    _check_gazetteer_header(BRONZE_DIR / FILES[0].name)
    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/place_gazetteer",
        script="src/etl/census/reference/place_gazetteer/download.py",
        sources=[(f.name, f.description, f.url) for f in FILES],
        notes=[
            "Keyless file pull from www2.census.gov - the CENSUS_API_KEY line "
            "above is the shared writer's boilerplate and does not apply to "
            "this directory.",
            "Bronze-only: feeds the places dimension's land area and internal "
            "point. Every place type is listed (incorporated places and census "
            "designated places); the dimension keeps the incorporated places "
            "PEP estimates.",
            "The last column name carries trailing spaces in some Gazetteer "
            "years; strip header names when reading.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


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
