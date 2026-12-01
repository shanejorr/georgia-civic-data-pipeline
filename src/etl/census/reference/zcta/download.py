"""Download the 2020 ZIP Code Tabulation Areas (ZCTAs) and their population into bronze.

Feeds the health topics that place ZIP-coded records in Georgia counties
(``health/hrsa/health_center_patients``, ``health/cms/medicare_clinicians``,
``health/samhsa/treatment_facilities``). HUD's USPS ZIP-county crosswalk needs
an API token, so it is not used. 2020 ZCTAs are aggregations of 2020
tabulation blocks, so each Georgia block's ZCTA is exact: the block's TIGER
interior point (``census/reference/blocks``) falls in exactly one ZCTA polygon
or in none, and summing the blocks' 2020 population gives each ZCTA's
population per county. ``census/reference/zcta`` is a ``retired: true``
bronze-only tombstone in ``topic-status.yaml``.

Four sources, all 2020 vintage:

1. **TIGER/Line 2020 ZCTA5 polygons** (``tl_2020_us_zcta520.zip``, national;
   the Census Bureau publishes no state file): 33,791 ZCTAs with land and
   water area. Kept as served (about 528 MB). Read it with a bounding box
   around Georgia (``pyogrio`` ``bbox=``), not whole.
2. **2020 ZCTA to 2020 county relationship file**
   (``tab20_zcta520_county20_natl.txt``, national, pipe-delimited): land and
   water area of every ZCTA x county overlap. A cross-check of the block
   assignment's areas; it carries no population.
3. **2020 Census DHC population of each ZCTA's Georgia part** from the Census
   data API (``2020/dec/dhc``, summary level 871, ``zip code tabulation area
   (or part)`` in state 13): ``NAME`` and ``P1_001N``, one request. The block
   sums must reproduce it.
4. **2020 Census DHC population of every ZCTA** (``2020/dec/dhc``, summary
   level 860, national): ``NAME`` and ``P1_001N``, one request. A ZCTA that
   crosses the state line has people outside Georgia; this total is the
   denominator that keeps their share out of Georgia's counties.

Outputs (``data/bronze/census/reference/zcta/``): the two files as served,
``dec_dhc_2020_zcta_ga_parts.json`` and ``dec_dhc_2020_zcta_national.json``
(verbatim API responses) and ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.reference.zcta.download [--force]
"""

from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

import requests

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/zcta")

ZCTA_FILE = "tl_2020_us_zcta520.zip"
ZCTA_URL = f"https://www2.census.gov/geo/tiger/TIGER2020/ZCTA520/{ZCTA_FILE}"

REL_COUNTY_FILE = "tab20_zcta520_county20_natl.txt"
REL_COUNTY_URL = (
    f"https://www2.census.gov/geo/docs/maps-data/data/rel2020/zcta520/{REL_COUNTY_FILE}"
)

DHC_DATASET = "2020/dec/dhc"
DHC_VARS = ("NAME", "P1_001N")
GA_PARTS_FILE = "dec_dhc_2020_zcta_ga_parts.json"
NATIONAL_FILE = "dec_dhc_2020_zcta_national.json"

# At most one request per second per host.
PACE_S = 1.0
CHUNK_BYTES = 1 << 20


def _stream_to_file(url: str, path: Path) -> None:
    """Stream a large file to disk, retrying, and check its length.

    The national ZCTA zip is about 528 MB: streamed in 1 MB chunks to a
    ``.part`` file and renamed only when the byte count matches the server's
    ``Content-Length``, so a cut connection never leaves a truncated zip.
    """
    tmp = path.with_suffix(path.suffix + ".part")
    last_error: Exception | None = None
    for attempt in range(1, _api.MAX_ATTEMPTS + 1):
        try:
            with requests.get(url, stream=True, timeout=_api.TIMEOUT_S) as resp:
                if resp.status_code != 200:
                    raise _api.CensusAPIError(f"HTTP {resp.status_code} for {url}")
                expected = int(resp.headers.get("Content-Length", "-1"))
                written = 0
                with tmp.open("wb") as fh:
                    for chunk in resp.iter_content(chunk_size=CHUNK_BYTES):
                        fh.write(chunk)
                        written += len(chunk)
            if expected >= 0 and written != expected:
                raise _api.CensusAPIError(
                    f"{url}: got {written:,} bytes, expected {expected:,}"
                )
            tmp.replace(path)
            return
        except (
            requests.ConnectionError,
            requests.Timeout,
            requests.exceptions.ChunkedEncodingError,
            _api.CensusAPIError,
        ) as exc:
            last_error = exc
            tmp.unlink(missing_ok=True)
            if attempt == _api.MAX_ATTEMPTS:
                break
            delay = _api.BACKOFF_BASE_S * 2 ** (attempt - 1)
            logger.warning(
                f"{path.name}: attempt {attempt}/{_api.MAX_ATTEMPTS} failed "
                f"({exc}); retrying in {delay:.0f}s"
            )
            time.sleep(delay)
    raise _api.CensusAPIError(
        f"{path.name}: failed after {_api.MAX_ATTEMPTS} attempts ({last_error})"
    )


def _download_binary(name: str, url: str, force: bool, *, stream: bool) -> bool:
    path = BRONZE_DIR / name
    if path.exists() and not force:
        logger.info(f"skip (exists): {path.name}")
        return False
    if stream:
        _stream_to_file(url, path)
    else:
        path.write_bytes(_api.http_get_bytes(url))
    logger.info(f"wrote {path.name} ({path.stat().st_size:,} bytes)")
    return True


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()

    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    # www2.census.gov: the two files, paced.
    if _download_binary(ZCTA_FILE, ZCTA_URL, args.force, stream=True):
        time.sleep(PACE_S)
    _download_binary(REL_COUNTY_FILE, REL_COUNTY_URL, args.force, stream=False)

    # api.census.gov: two requests, paced.
    if _api.download_json_if_missing(
        BRONZE_DIR / GA_PARTS_FILE,
        lambda: _api.fetch(
            DHC_DATASET,
            DHC_VARS,
            "zip code tabulation area (or part):*",
            ("state:13",),
        ),
        force=args.force,
    ):
        time.sleep(PACE_S)
    _api.download_json_if_missing(
        BRONZE_DIR / NATIONAL_FILE,
        lambda: _api.fetch(DHC_DATASET, DHC_VARS, "zip code tabulation area:*"),
        force=args.force,
    )

    _api.write_provenance(
        BRONZE_DIR,
        title="census/reference/zcta",
        script="src/etl/census/reference/zcta/download.py",
        sources=[
            (
                ZCTA_FILE,
                "TIGER/Line 2020 ZIP Code Tabulation Areas (ZCTA5), national "
                "(no state file is published)",
                ZCTA_URL,
            ),
            (
                REL_COUNTY_FILE,
                "2020 ZCTA to 2020 County Relationship File, national",
                REL_COUNTY_URL,
            ),
            (
                GA_PARTS_FILE,
                "2020 Census Demographic and Housing Characteristics File "
                "(DHC): NAME and P1_001N (total population) for every ZCTA's "
                "Georgia part (summary level 871, zip code tabulation area "
                "(or part) in state 13), one request",
                f"{_api.API_ROOT}/{DHC_DATASET}",
            ),
            (
                NATIONAL_FILE,
                "2020 Census DHC: NAME and P1_001N for every ZCTA in the "
                "nation (summary level 860), one request",
                f"{_api.API_ROOT}/{DHC_DATASET}",
            ),
        ],
        notes=[
            "ZCTA GEOID = the 5-digit code (GEOID20 = ZCTA5CE20). ZCTAs are "
            "the Census Bureau's areal approximations of USPS ZIP Code "
            "service areas, built from 2020 tabulation blocks; PO box and "
            "single-organization ZIPs often have no ZCTA.",
            "2020 blocks nest within ZCTAs: each Georgia block's ZCTA is the "
            "polygon holding its TIGER interior point "
            "(census/reference/blocks), and its 2020 population "
            "(tl_2020_13_tabblock20 POP20) gives each ZCTA's population per "
            "county. The bronze report checks the assignment against the "
            "relationship file's areas and the DHC populations.",
            "The ZCTA zip is national: read it with a bounding box around "
            "Georgia (pyogrio bbox=) to keep memory low.",
            "Coordinates are NAD83 (EPSG:4269) longitude/latitude.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


if __name__ == "__main__":
    main()
