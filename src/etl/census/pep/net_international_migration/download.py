"""Download the PEP Vintage 2025 county totals file (net international migration).

Feeds ``census/pep/net_international_migration`` — the Population Estimates
Program's county components of change, from which the topic serves net
international migration (``INTERNATIONALMIG{year}``, a signed count that can
be negative) and its per-1,000 rate (``RINTERNATIONALMIG{year}``) for the
state and its 159 counties.

Source (``src/etl/census/CLAUDE.md``, "Non-ACS sub_topics"): the flat
national CSV on www2.census.gov, PINNED per vintage. Every PEP vintage
restates the whole 2020-{vintage} series, so a new vintage is a new pinned
file, not an append — the publisher's filenames already carry the vintage
(``co-est2025-alldata.csv``) and are kept verbatim. The NATIONAL file is kept
whole (all states; Georgia is ``STATE == '13'``); the file-layout PDF that
documents its columns is saved beside it.

Both pulls are keyless file downloads (no Census API key involved).

Outputs (``data/bronze/census/pep/net_international_migration/``):

- ``co-est2025-alldata.csv``  — verbatim national county totals file
- ``CO-EST2025-ALLDATA.pdf``  — verbatim file-layout documentation
- ``_provenance.md``          — URLs, retrieval date, checksums

Usage:
    uv run python -m src.etl.census.pep.net_international_migration.download [--force]
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/pep/net_international_migration")

VINTAGE = 2025
_POPEST = "https://www2.census.gov/programs-surveys/popest"

# Pinned per vintage: the CSV and its file-layout PDF.
CSV_FILE = f"co-est{VINTAGE}-alldata.csv"
CSV_URL = f"{_POPEST}/datasets/2020-{VINTAGE}/counties/totals/{CSV_FILE}"
LAYOUT_FILE = f"CO-EST{VINTAGE}-ALLDATA.pdf"
LAYOUT_URL = (
    f"{_POPEST}/technical-documentation/file-layouts/2020-{VINTAGE}/{LAYOUT_FILE}"
)

# Estimate years in this vintage (a component value for year Y covers
# July 1, Y-1 to June 30, Y; 2020 is the partial April 1 - June 30 period).
ESTIMATE_YEARS: tuple[int, ...] = tuple(range(2020, VINTAGE + 1))

# The columns the topic serves. The rate has no 2020 value (partial period).
KEY_COLUMNS: tuple[str, ...] = (
    *(f"INTERNATIONALMIG{y}" for y in ESTIMATE_YEARS),
    *(f"RINTERNATIONALMIG{y}" for y in ESTIMATE_YEARS if y > 2020),
)


def _download_file(path: Path, url: str, *, force: bool) -> bool:
    if path.exists() and not force:
        logger.info(f"skip (exists): {path.name}")
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(_api.http_get_bytes(url))
    logger.info(f"wrote {path.name} ({path.stat().st_size:,} bytes)")
    return True


def _check_header(path: Path) -> None:
    """Fail fast if the pinned layout no longer carries the served columns."""
    with path.open("rb") as fh:
        header = fh.readline().decode("latin-1").strip().split(",")
    missing = [c for c in KEY_COLUMNS if c not in header]
    if missing:
        raise RuntimeError(f"{path.name}: expected columns missing: {missing}")
    for col in ("SUMLEV", "STATE", "COUNTY", "STNAME", "CTYNAME"):
        if col not in header:
            raise RuntimeError(f"{path.name}: geography column {col} missing")
    logger.info(f"{path.name}: {len(header)} columns; all key columns present")


def download(*, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = BRONZE_DIR / CSV_FILE
    _download_file(csv_path, CSV_URL, force=force)
    _check_header(csv_path)
    _download_file(BRONZE_DIR / LAYOUT_FILE, LAYOUT_URL, force=force)

    _api.write_provenance(
        BRONZE_DIR,
        title="census/pep/net_international_migration",
        script="src/etl/census/pep/net_international_migration/download.py",
        sources=[
            (
                CSV_FILE,
                f"Census Population Estimates Program, Vintage {VINTAGE}: "
                "Annual Resident Population Estimates, Estimated Components of "
                "Resident Population Change, and Rates of the Components of "
                "Resident Population Change for States and Counties, April 1, "
                f"2020 to July 1, {VINTAGE} (national file, all states)",
                CSV_URL,
            ),
            (
                LAYOUT_FILE,
                f"File layout (column definitions) for CO-EST{VINTAGE}-ALLDATA",
                LAYOUT_URL,
            ),
        ],
        notes=[
            "Keyless file pulls from www2.census.gov - the CENSUS_API_KEY "
            "line above is the shared writer's boilerplate and does not apply "
            "to this directory.",
            f"Vintage {VINTAGE} restates the whole 2020-{VINTAGE} series; a new "
            "vintage replaces this file rather than appending to it. The "
            "publisher's filename carries the vintage and is kept verbatim.",
            "Georgia rows: STATE == '13' (SUMLEV 040 state row with COUNTY "
            "'000', plus 159 SUMLEV 050 county rows).",
            "Served columns (KEY_COLUMNS in download.py): INTERNATIONALMIG2020-"
            f"{VINTAGE} (signed counts; 2020 is the partial April-June period) "
            f"and RINTERNATIONALMIG2021-{VINTAGE} (per-1,000 rates). Values "
            "can be negative.",
            "The CSV is Latin-1 encoded (non-ASCII county names such as "
            "'Doña Ana County'); read it with encoding='latin-1' / "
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
