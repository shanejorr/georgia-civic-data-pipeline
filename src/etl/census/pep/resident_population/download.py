"""Download the PEP city and town files for ``census/pep/resident_population``.

The topic serves the Census Bureau's July 1 resident population estimates,
2000 to 2025, for the state, its 159 counties and every incorporated city and
town. The three "subcounty" files below carry all three geographies (summary
levels 040 state, 050 county and 162 incorporated place, plus the parts of
places in counties, 157, and consolidated-city rows, 170/172), so one family
of files feeds every level:

- 2000-2009: the 2000s intercensal city and town estimates (national file).
- 2010-2019: the 2010s intercensal city and town estimates (national file,
  released November 2024).
- 2020-2025: Vintage 2025 postcensal estimates (Georgia file).

The ``places`` dimension (``src/etl/build_places_dimension.py``) reads the same
files for place names and the place-in-county parts.

Every file is kept verbatim under the publisher's own name, beside its
file-layout PDF. A new PEP vintage restates 2020 on, so it is a new pinned
Vintage file that replaces ``sub-est2025_13.csv``, not an append.

Usage:
    uv run python -m src.etl.census.pep.resident_population.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.pep._download import POPEST, PinnedFile, download_all

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/pep/resident_population")

VINTAGE = 2025

_GEO = ("SUMLEV", "STATE", "COUNTY", "PLACE", "NAME")

FILES: tuple[PinnedFile, ...] = (
    PinnedFile(
        name=f"sub-est{VINTAGE}_13.csv",
        url=f"{POPEST}/datasets/2020-{VINTAGE}/cities/totals/sub-est{VINTAGE}_13.csv",
        description=(
            f"Vintage {VINTAGE}: Annual Estimates of the Resident Population for "
            "Incorporated Places, Minor Civil Divisions, Counties and the State, "
            f"April 1, 2020 to July 1, {VINTAGE} (Georgia file)"
        ),
        required_columns=(
            *_GEO,
            *(f"POPESTIMATE{y}" for y in range(2020, VINTAGE + 1)),
        ),
    ),
    PinnedFile(
        name=f"SUB-EST{VINTAGE}.pdf",
        url=f"{POPEST}/technical-documentation/file-layouts/2020-{VINTAGE}/SUB-EST{VINTAGE}.pdf",
        description=f"File layout for SUB-EST{VINTAGE}",
    ),
    PinnedFile(
        name="sub-est2020int.csv",
        url=f"{POPEST}/datasets/2010-2020/intercensal/cities/sub-est2020int.csv",
        description=(
            "Intercensal Estimates of the Resident Population for Incorporated "
            "Places, Minor Civil Divisions, Counties and States, April 1, 2010 "
            "to July 1, 2020 (national file)"
        ),
        required_columns=(
            *_GEO,
            *(f"POPESTIMATE{y}" for y in range(2010, 2020)),
        ),
    ),
    PinnedFile(
        name="sub-est2020int.pdf",
        url=f"{POPEST}/technical-documentation/file-layouts/2010-2020/intercensal/cities/sub-est2020int.pdf",
        description="File layout for SUB-EST2020INT",
    ),
    PinnedFile(
        name="sub-est00int.csv",
        url=f"{POPEST}/datasets/2000-2010/intercensal/cities/sub-est00int.csv",
        description=(
            "Intercensal Estimates of the Resident Population for Incorporated "
            "Places, Minor Civil Divisions, Counties and States, April 1, 2000 "
            "to July 1, 2010 (national file)"
        ),
        required_columns=(
            *_GEO,
            *(f"POPESTIMATE{y}" for y in range(2000, 2010)),
        ),
    ),
    PinnedFile(
        name="sub-est00int.pdf",
        url=f"{POPEST}/technical-documentation/file-layouts/2000-2010/intercensal/cities/sub-est00int.pdf",
        description="File layout for SUB-EST00INT",
    ),
)


def download(*, force: bool = False) -> None:
    download_all(BRONZE_DIR, FILES, force=force)
    _api.write_provenance(
        BRONZE_DIR,
        title="census/pep/resident_population",
        script="src/etl/census/pep/resident_population/download.py",
        sources=[(f.name, f.description, f.url) for f in FILES],
        notes=[
            "Keyless file pulls from www2.census.gov - the CENSUS_API_KEY "
            "line above is the shared writer's boilerplate and does not apply "
            "to this directory.",
            f"Vintage {VINTAGE} restates 2020-{VINTAGE}; a new vintage replaces "
            f"sub-est{VINTAGE}_13.csv rather than appending to it. The two "
            "intercensal files are final.",
            "Georgia rows: STATE == '13'. The two intercensal files are "
            "national and kept whole.",
            "The files are Latin-1 encoded; read them with encoding='latin-1' / "
            "'utf8-lossy', never re-encode the bronze file.",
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
