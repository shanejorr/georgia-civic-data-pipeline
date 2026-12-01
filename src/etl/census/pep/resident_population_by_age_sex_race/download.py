"""Download the PEP characteristics files for ``resident_population_by_age_sex_race``.

The topic serves the Census Bureau's July 1 resident population estimates,
2000 to 2025, for the state and its 159 counties, by five-year age group, sex,
and race and Hispanic origin. Per era, a county file (Georgia) and a state
file (all states) are pulled; the transform serves the state file's figures
and checks that the counties add up to them.

- 2000-2009: the 2000s intercensal characteristics files.
- 2010-2019: the 2010s intercensal characteristics files.
- 2020-2025: Vintage 2025 postcensal characteristics files.

Every file is kept verbatim under the publisher's own name, beside its
file-layout PDF. A new PEP vintage restates 2020 on, so it is a new pinned
Vintage file that replaces the two 2025 files, not an append.

Usage:
    uv run python -m \
        src.etl.census.pep.resident_population_by_age_sex_race.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.pep._download import POPEST, PinnedFile, download_all

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/pep/resident_population_by_age_sex_race")

VINTAGE = 2025

_LAYOUTS = f"{POPEST}/technical-documentation/file-layouts"

# The race-by-Hispanic-origin columns every county file carries (NH = not
# Hispanic; WA/BA/IA/AA/NA = White/Black/American Indian and Alaska
# Native/Asian/Native Hawaiian and Other Pacific Islander alone; TOM = two or
# more races; H = Hispanic of any race).
_COUNTY_RACE = tuple(
    f"{g}_{s}"
    for g in ("TOT", "NHWA", "NHBA", "NHIA", "NHAA", "NHNA", "NHTOM", "H")
    for s in ("MALE", "FEMALE")
)

FILES: tuple[PinnedFile, ...] = (
    PinnedFile(
        name=f"cc-est{VINTAGE}-alldata-13.csv",
        url=f"{POPEST}/datasets/2020-{VINTAGE}/counties/asrh/cc-est{VINTAGE}-alldata-13.csv",
        description=(
            f"Vintage {VINTAGE}: Annual County Resident Population Estimates by "
            "Age, Sex, Race, and Hispanic Origin, April 1, 2020 to July 1, "
            f"{VINTAGE} (Georgia file)"
        ),
        required_columns=("SUMLEV", "STATE", "COUNTY", "YEAR", "AGEGRP", *_COUNTY_RACE),
    ),
    PinnedFile(
        name=f"CC-EST{VINTAGE}-ALLDATA.pdf",
        url=f"{_LAYOUTS}/2020-{VINTAGE}/CC-EST{VINTAGE}-ALLDATA.pdf",
        description=f"File layout for CC-EST{VINTAGE}-ALLDATA",
    ),
    PinnedFile(
        name=f"sc-est{VINTAGE}-alldata6.csv",
        url=f"{POPEST}/datasets/2020-{VINTAGE}/state/asrh/sc-est{VINTAGE}-alldata6.csv",
        description=(
            f"Vintage {VINTAGE}: Annual State Resident Population Estimates for "
            "6 Race Groups by Age, Sex, and Hispanic Origin, April 1, 2020 to "
            f"July 1, {VINTAGE} (national file)"
        ),
        required_columns=(
            "SUMLEV",
            "STATE",
            "SEX",
            "ORIGIN",
            "RACE",
            "AGE",
            *(f"POPESTIMATE{y}" for y in range(2020, VINTAGE + 1)),
        ),
    ),
    PinnedFile(
        name=f"SC-EST{VINTAGE}-ALLDATA6.pdf",
        url=f"{_LAYOUTS}/2020-{VINTAGE}/SC-EST{VINTAGE}-ALLDATA6.pdf",
        description=f"File layout for SC-EST{VINTAGE}-ALLDATA6",
    ),
    PinnedFile(
        name="cc-est2020int-alldata-13.csv",
        url=f"{POPEST}/datasets/2010-2020/intercensal/county/asrh/cc-est2020int-alldata-13.csv",
        description=(
            "Intercensal Estimates of the Resident Population by Age, Sex, Race, "
            "and Hispanic Origin for Counties, April 1, 2010 to July 1, 2020 "
            "(Georgia file)"
        ),
        required_columns=("SUMLEV", "STATE", "COUNTY", "YEAR", "AGEGRP", *_COUNTY_RACE),
    ),
    PinnedFile(
        name="CC-EST2020INT-ALLDATA.pdf",
        url=f"{_LAYOUTS}/2010-2020/intercensal/county/CC-EST2020INT-ALLDATA.pdf",
        description="File layout for CC-EST2020INT-ALLDATA",
    ),
    PinnedFile(
        name="sc-est2020int-alldata6.csv",
        url=f"{POPEST}/datasets/2010-2020/intercensal/state/asrh/sc-est2020int-alldata6.csv",
        description=(
            "Intercensal Estimates of the Resident Population for 6 Race Groups "
            "by Age, Sex, and Hispanic Origin for States, April 1, 2010 to "
            "July 1, 2020 (national file)"
        ),
        required_columns=(
            "SUMLEV",
            "STATE",
            "SEX",
            "ORIGIN",
            "RACE",
            "AGE",
            *(f"POPESTIMATE{y}" for y in range(2010, 2020)),
        ),
    ),
    PinnedFile(
        name="SC-EST2020INT-ALLDATA6.pdf",
        url=f"{_LAYOUTS}/2010-2020/intercensal/state/SC-EST2020INT-ALLDATA6.pdf",
        description="File layout for SC-EST2020INT-ALLDATA6",
    ),
    PinnedFile(
        name="co-est00int-alldata-13.csv",
        url=f"{POPEST}/datasets/2000-2010/intercensal/county/co-est00int-alldata-13.csv",
        description=(
            "Intercensal Estimates of the Resident Population by Five-Year Age "
            "Groups, Sex, Race, and Hispanic Origin for Counties, April 1, 2000 "
            "to July 1, 2010 (Georgia file)"
        ),
        required_columns=("SUMLEV", "STATE", "COUNTY", "YEAR", "AGEGRP", *_COUNTY_RACE),
    ),
    PinnedFile(
        name="co-est00int-alldata.pdf",
        url=f"{_LAYOUTS}/2000-2010/intercensal/county/co-est00int-alldata.pdf",
        description="File layout for CO-EST00INT-ALLDATA",
    ),
    PinnedFile(
        name="st-est00int-alldata.csv",
        url=f"{POPEST}/datasets/2000-2010/intercensal/state/st-est00int-alldata.csv",
        description=(
            "Intercensal Estimates of the Resident Population by Sex, Race, "
            "Hispanic Origin, and Age for States, April 1, 2000 to July 1, 2010 "
            "(national file)"
        ),
        # This file has no SUMLEV column; its rows are the nation and states.
        required_columns=(
            "STATE",
            "SEX",
            "ORIGIN",
            "RACE",
            "AGEGRP",
            *(f"POPESTIMATE{y}" for y in range(2000, 2010)),
        ),
    ),
    PinnedFile(
        name="st-est00int-alldata.pdf",
        url=f"{_LAYOUTS}/2000-2010/intercensal/state/st-est00int-alldata.pdf",
        description="File layout for ST-EST00INT-ALLDATA",
    ),
)


def download(*, force: bool = False) -> None:
    download_all(BRONZE_DIR, FILES, force=force)
    _api.write_provenance(
        BRONZE_DIR,
        title="census/pep/resident_population_by_age_sex_race",
        script="src/etl/census/pep/resident_population_by_age_sex_race/download.py",
        sources=[(f.name, f.description, f.url) for f in FILES],
        notes=[
            "Keyless file pulls from www2.census.gov - the CENSUS_API_KEY "
            "line above is the shared writer's boilerplate and does not apply "
            "to this directory.",
            f"Vintage {VINTAGE} restates 2020-{VINTAGE}; a new vintage replaces "
            "the two 2025 files rather than appending to them. The intercensal "
            "files are final.",
            "County files are Georgia only; the three state files are national "
            "and kept whole (Georgia: STATE == '13').",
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
