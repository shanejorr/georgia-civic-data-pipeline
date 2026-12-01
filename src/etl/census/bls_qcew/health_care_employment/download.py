"""Download BLS QCEW annual averages for health care (NAICS 62) into bronze.

Feeds ``census/bls_qcew/health_care_employment`` (docs/health-data-sources.md
section H5). This is a **Bureau of Labor Statistics** source, not a Census
Bureau one - the first non-Census-Bureau source under ``census`` (decided
2026-10-23), so this module uses plain paced ``requests`` through the health
download helpers, never the Census-only ``_api.py``.

What: the Quarterly Census of Employment and Wages (QCEW) annual averages -
establishments, average employment, total and taxable wages, average weekly
wage, average annual pay, location quotients and over-the-year changes - by
ownership (total covered, federal, state, local government, private), for
NAICS sector 62 (Health care and social assistance) and its four 3-digit
subsectors: 621 Ambulatory health care services, 622 Hospitals, 623 Nursing
and residential care facilities, 624 Social assistance. The subsectors are
kept because sector 62 includes social assistance (624, child day care,
food banks, ...), which is not health care: 621 + 622 + 623 is the health
care part. Each is one more small file per year, so they cost little.

Which slice: the QCEW "industry slice" - one file per (year, industry) with
every area in the country (U.S., states, counties, MSAs). One request per
industry-year (~1.2 MB each). The alternative "area slice" would need 160
requests per year (Georgia + 159 counties), each carrying every industry -
~30x the requests and more bytes. The national industry file is kept whole,
as served; Georgia rows are ``area_fips`` 13000 (state) and 13001-13321
(counties).

Two eras, because the open-data CSV API only serves recent years:

- **2014-2025, API**: ``https://data.bls.gov/cew/data/api/{year}/a/industry/{code}.csv``
  (checked 2026-10-23: 2013 and earlier return 404; 2026 not yet out).
  Saved as ``qcew_api_{year}_a_industry_{code}.csv``.
- **2000-2013, bulk files**: ``https://data.bls.gov/cew/data/files/{year}/csv/{year}_annual_by_industry.zip``
  (60-150 MB per year; one CSV per industry inside). The zip is downloaded
  to ``data/_scratch/census/bls_qcew/`` and only the five industry members
  are copied out byte for byte, under the publisher's member file name
  (e.g. ``2000.annual 62 Health care and social assistance.csv``); the zip is
  then deleted. The bulk member layout has five extra ``*_title`` columns
  and names the establishment count ``annual_avg_estabs_count`` (the API:
  ``annual_avg_estabs``).

Usage:
    uv run python -m src.etl.census.bls_qcew.health_care_employment.download \
        [--force] [--keep-zips]
"""

from __future__ import annotations

import argparse
import logging
import re
import zipfile
from pathlib import Path

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

TOPIC = "census/bls_qcew/health_care_employment"
BRONZE_DIR = Path("data/bronze/census/bls_qcew/health_care_employment")
SCRATCH_DIR = Path("data/_scratch/census/bls_qcew")

LANDING_PAGE = "https://www.bls.gov/cew/downloadable-data-files.htm"
API_ROOT = "https://data.bls.gov/cew/data/api"
FILES_ROOT = "https://data.bls.gov/cew/data/files"

INDUSTRIES: dict[str, str] = {
    "62": "Health care and social assistance",
    "621": "Ambulatory health care services",
    "622": "Hospitals",
    "623": "Nursing and residential care facilities",
    "624": "Social assistance",
}
BULK_YEARS: tuple[int, ...] = tuple(range(2000, 2014))
API_YEARS: tuple[int, ...] = tuple(range(2014, 2026))


def api_url(year: int, code: str) -> str:
    return f"{API_ROOT}/{year}/a/industry/{code}.csv"


def api_file(year: int, code: str) -> str:
    return f"qcew_api_{year}_a_industry_{code}.csv"


def bulk_url(year: int) -> str:
    return f"{FILES_ROOT}/{year}/csv/{year}_annual_by_industry.zip"


def bulk_member(year: int, code: str) -> str:
    """The publisher's member file name for one industry-year."""
    return f"{year}.annual {code} {INDUSTRIES[code]}.csv"


def _check_header(path: Path, year: int, code: str) -> None:
    with path.open("rb") as fh:
        header = fh.readline().decode("utf-8").strip()
        first = fh.readline().decode("utf-8").strip()
    cols = [c.strip('"') for c in header.split(",")]
    for col in ("area_fips", "own_code", "industry_code", "year", "annual_avg_emplvl"):
        if col not in cols:
            raise RuntimeError(f"{path.name}: column {col} missing")
    row = dict(zip(cols, (v.strip('"') for v in first.split(","))))
    if row["year"] != str(year) or row["industry_code"] != code:
        raise RuntimeError(
            f"{path.name}: first row is {row['year']}/{row['industry_code']}"
        )


def download_api(sess, *, force: bool) -> None:
    for year in API_YEARS:
        for code in INDUSTRIES:
            dest = BRONZE_DIR / api_file(year, code)
            dl.download(sess, api_url(year, code), dest, force=force)
            _check_header(dest, year, code)


def download_bulk(sess, *, force: bool, keep_zips: bool) -> None:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    for year in BULK_YEARS:
        targets = {code: BRONZE_DIR / bulk_member(year, code) for code in INDUSTRIES}
        if not force and all(
            p.exists() and p.stat().st_size > 0 for p in targets.values()
        ):
            logger.info("exists, skipping: %s bulk members", year)
            continue
        zip_path = SCRATCH_DIR / f"{year}_annual_by_industry.zip"
        dl.download(sess, bulk_url(year), zip_path, force=force)
        with zipfile.ZipFile(zip_path) as zf:
            names = zf.namelist()
            for code, dest in targets.items():
                pattern = re.compile(rf"(^|/){re.escape(bulk_member(year, code))}$")
                matches = [n for n in names if pattern.search(n)]
                if len(matches) != 1:
                    raise RuntimeError(
                        f"{zip_path.name}: want one {code} member, got {matches}"
                    )
                dl.write_bytes_atomic(dest, zf.read(matches[0]))
                _check_header(dest, year, code)
                logger.info("extracted %s (%d bytes)", dest.name, dest.stat().st_size)
        if not keep_zips:
            zip_path.unlink()


def download(*, force: bool = False, keep_zips: bool = False) -> None:
    sess = dl.session()
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    download_api(sess, force=force)
    download_bulk(sess, force=force, keep_zips=keep_zips)

    codes = "/".join(INDUSTRIES)
    dl.write_provenance(
        BRONZE_DIR,
        topic=TOPIC,
        script="src/etl/census/bls_qcew/health_care_employment/download.py",
        sources=[
            dl.Source(
                "qcew_api_*_a_industry_*.csv",
                f"BLS QCEW open-data CSV API, annual averages, industry slice "
                f"(all U.S. areas), NAICS {codes}, {API_YEARS[0]}-{API_YEARS[-1]}",
                f"{API_ROOT}/{{year}}/a/industry/{{code}}.csv",
                "scripted fetch, BLS QCEW open-data API",
            ),
            dl.Source(
                "*.annual 62* *.csv",
                f"BLS QCEW bulk annual averages by industry, NAICS {codes}, "
                f"{BULK_YEARS[0]}-{BULK_YEARS[-1]}: the five industry members of "
                "each year's zip, copied out byte for byte (zip not kept)",
                f"{FILES_ROOT}/{{year}}/csv/{{year}}_annual_by_industry.zip",
                "scripted fetch, member extracted from bulk zip",
            ),
        ],
        landing_page=LANDING_PAGE,
        coverage=(
            f"Annual averages {BULK_YEARS[0]}-{API_YEARS[-1]}; every U.S. area as "
            "served (Georgia: area_fips 13000 state, 13001-13321 counties); NAICS "
            f"{codes}; all ownership codes."
        ),
        citation=(
            "U.S. Bureau of Labor Statistics, Quarterly Census of Employment and "
            "Wages (QCEW), annual averages."
        ),
        notes=[
            "Source agency is the Bureau of Labor Statistics (not the Census "
            "Bureau); no API key is involved.",
            "Bulk-era members are named as inside the zip "
            "({year}.annual {code} {industry title}.csv). Their layout adds "
            "area_title / own_title / industry_title / agglvl_title / size_title "
            "and names the establishment columns annual_avg_estabs_count / "
            "lq_annual_avg_estabs_count / oty_annual_avg_estabs_count_*; the API "
            "files use annual_avg_estabs / lq_annual_avg_estabs / "
            "oty_annual_avg_estabs_*.",
            "Undisclosed rows carry disclosure_code 'N': employment and wage "
            "columns are 0 there (not a real zero) while the establishment "
            "count is still published. The 2000 files have no 'N' rows at all "
            "(undisclosed rows are absent: 94 Georgia rows in the NAICS 62 file "
            "vs ~385 from 2001 on).",
        ],
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    parser.add_argument(
        "--keep-zips",
        action="store_true",
        help="keep the bulk zips in data/_scratch/census/bls_qcew/",
    )
    args = parser.parse_args()
    download(force=args.force, keep_zips=args.keep_zips)


if __name__ == "__main__":
    main()
