"""Download Small Area Health Insurance Estimates (SAHIE) into bronze.

Feeds ``census/sahie/uninsured`` (docs/health-data-sources.md section H1):
the Census Bureau's model-based annual estimates of the number and percent
of people insured and uninsured, by age, sex, income-to-poverty ratio and
(state only) race / Hispanic origin, for Georgia and its 159 counties.

Source: the SAHIE time-series endpoint of the Census data API,
``https://api.census.gov/data/timeseries/healthins/sahie``, one request per
(year, level) with the ``time={year}`` predicate. The endpoint serves
**2006-2024** (checked 2026-10-23); every year is pulled (the 2000-on rule:
the source's first year). 2006-2007 are the CPS-era series with fewer
categories (counties: IPR 0-1 only); SAHIE's ACS-based method starts in
2008, so the transform must treat 2006-2007 as a separate era or drop them.

Variables (``GET_VARS``, pinned from ``variables.json``):

- The five estimate families, each with all four statistics the API offers
  (``_PT`` point estimate, ``_MOE`` 90%% margin of error, ``_LB90`` /
  ``_UB90`` 90%% confidence bounds) - 20 variables:
  ``NIPR`` people in the demographic group and income range (the universe),
  ``NUI`` number uninsured, ``NIC`` number insured, ``PCTUI`` percent
  uninsured, ``PCTIC`` percent insured. The full set is kept because the
  bounds are published separately from the MOE and the transform may serve
  either; the universe (``NIPR``) is the denominator of both percents.
- The four category axes, code and description: ``AGECAT``/``AGE_DESC``,
  ``IPRCAT``/``IPR_DESC``, ``SEXCAT``/``SEX_DESC``, ``RACECAT``/``RACE_DESC``.
  Naming a category variable in ``get=`` returns every category the API has
  for it (without it, only code 0 comes back); all four are named, so each
  file holds every age x income x sex (x race at state) cell published.
- ``NAME``, ``GEOCAT`` (040 state / 050 county), ``GEOID``, ``YEAR``.

Category codes are pinned (``CATEGORIES``) and every response is checked
against them before it is saved, along with the YEAR column and the county
count. Note: ``variables.json`` swaps the labels of ``NIPR_LB90`` and
``NIPR_UB90`` ("Upper"/"Lower"); the names follow the other families
(LB = lower).

One file per (year, level), ``sahie_{year}_{level}.json`` (raw API JSON,
row 0 = header): a county year is up to ~18,000 rows x 37 columns, so a
single all-years file would be ~250,000 rows; per-year files keep each
request small and let a new release append one file per level.

Usage:
    uv run python -m src.etl.census.sahie.uninsured.download \
        [--levels states,counties] [--force]
"""

from __future__ import annotations

import argparse
import logging
from collections import Counter
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

TOPIC = "census/sahie/uninsured"
BRONZE_DIR = Path("data/bronze/census/sahie/uninsured")
DATASET = "timeseries/healthins/sahie"

YEARS: tuple[int, ...] = tuple(range(2006, 2025))
LEVELS: tuple[str, ...] = ("states", "counties")
N_COUNTIES = 159

MEASURES: tuple[str, ...] = ("NIPR", "NUI", "NIC", "PCTUI", "PCTIC")
STATS: tuple[str, ...] = ("PT", "MOE", "LB90", "UB90")

GET_VARS: tuple[str, ...] = (
    "NAME",
    "GEOCAT",
    "GEOID",
    "YEAR",
    "AGECAT",
    "AGE_DESC",
    "IPRCAT",
    "IPR_DESC",
    "SEXCAT",
    "SEX_DESC",
    "RACECAT",
    "RACE_DESC",
    *(f"{m}_{s}" for m in MEASURES for s in STATS),
)

# Category code -> description, as served (discovered 2026-10-23, pinned).
# Codes nest/overlap: ages are overlapping bands, income ranges are
# cumulative ("<= 200%" contains "<= 138%"), and 0 is the total on each axis.
CATEGORIES: dict[str, dict[str, str]] = {
    "AGECAT": {
        "0": "Under 65 years",
        "1": "18 to 64 years",
        "2": "40 to 64 years",
        "3": "50 to 64 years",
        "4": "Under 19 years",
        "5": "21 to 64 years",
        "6": "21 to 29 years",
    },
    "IPRCAT": {
        "0": "All Incomes",
        "1": "<= 200% of Poverty",
        "2": "<= 250% of Poverty",
        "3": "<= 138% of Poverty",
        "4": "<= 400% of Poverty",
        "5": "138% to 400% of Poverty",
    },
    "SEXCAT": {"0": "Both Sexes", "1": "Male Only", "2": "Female Only"},
    "RACECAT": {
        "0": "All Races",
        "1": "White alone, not Hispanic or Latino",
        "2": "Black or African American alone, not Hispanic or Latino",
        "3": "Hispanic or Latino (any race)",
        "4": "American Indian and Alaska Native alone, not Hispanic or Latino",
        "5": "Asian alone, not Hispanic or Latino",
        "6": "Native Hawaiian and Other Pacific Islander alone, not Hispanic or Latino",
        "7": "Two or More Races, not Hispanic or Latino",
    },
}
_DESC = {
    "AGECAT": "AGE_DESC",
    "IPRCAT": "IPR_DESC",
    "SEXCAT": "SEX_DESC",
    "RACECAT": "RACE_DESC",
}
GEOCAT = {"states": "040", "counties": "050"}


def bronze_file_name(year: int, level: str) -> str:
    return f"sahie_{year}_{level}.json"


def fetch_year(year: int, level: str) -> list[list]:
    """One SAHIE call with the ``time`` predicate -> rows (row 0 = header).

    Mirrors ``_api.fetch`` (same retry policy, key handling, payload check)
    with the ``time`` predicate that ``fetch`` cannot express (the
    ``nesd`` downloader's precedent).
    """
    for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
    label = f"{DATASET}?get=<{len(GET_VARS)} vars>&for={for_clause}&time={year}"
    params: list[tuple[str, str]] = [("get", ",".join(GET_VARS)), ("for", for_clause)]
    params.extend(("in", clause) for clause in in_clauses)
    params.append(("time", str(year)))
    params.append(("key", _api.census_api_key()))
    resp = _api._retrying_get(f"{_api.API_ROOT}/{DATASET}", params, label)
    try:
        rows = resp.json()
    except ValueError as exc:
        raise _api.CensusAPIError(f"{label}: response is not JSON ({exc})") from exc
    if not isinstance(rows, list) or len(rows) < 2 or not isinstance(rows[0], list):
        raise _api.CensusAPIError(f"{label}: unexpected payload shape")
    check_pins(rows, year, level)
    return rows


def check_pins(rows: list[list], year: int, level: str) -> None:
    """Fail fast on an unpinned category, wrong year, or missing geography."""
    header = rows[0]
    data = [dict(zip(header, r)) for r in rows[1:]]
    where = f"{year}/{level}"
    for cat, codes in CATEGORIES.items():
        seen = Counter((d[cat], d[_DESC[cat]]) for d in data)
        bad = [k for k in seen if codes.get(k[0]) != k[1]]
        if bad:
            raise _api.CensusAPIError(f"{where}: unpinned {cat} values {bad}")
    years = {d["YEAR"] for d in data}
    if years != {str(year)}:
        raise _api.CensusAPIError(f"{where}: YEAR column {years} != {year}")
    geocats = {d["GEOCAT"] for d in data}
    if geocats != {GEOCAT[level]}:
        raise _api.CensusAPIError(f"{where}: GEOCAT {geocats} != {GEOCAT[level]}")
    if level == "counties":
        n = len({d["county"] for d in data})
        if n != N_COUNTIES:
            raise _api.CensusAPIError(f"{where}: {n} counties, expected {N_COUNTIES}")
    logger.info(f"{where}: {len(data)} rows; categories within pins")


def download(levels: list[str], *, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    for year in YEARS:
        for level in levels:
            _api.download_json_if_missing(
                BRONZE_DIR / bronze_file_name(year, level),
                lambda y=year, lv=level: fetch_year(y, lv),
                force=force,
            )

    _api.write_provenance(
        BRONZE_DIR,
        title=TOPIC,
        script="src/etl/census/sahie/uninsured/download.py",
        sources=[
            (
                "sahie_{year}_{level}.json",
                "Census Small Area Health Insurance Estimates (SAHIE), time-series "
                "API: number in group (NIPR), number uninsured (NUI), number "
                "insured (NIC), percent uninsured (PCTUI) and percent insured "
                "(PCTIC), each with point estimate, MOE and 90% bounds, by every "
                "published AGECAT x IPRCAT x SEXCAT (x RACECAT at state) "
                f"category, years {YEARS[0]}-{YEARS[-1]}, Georgia state and "
                "counties",
                f"{_api.API_ROOT}/{DATASET}?get={','.join(GET_VARS)}"
                "&for={state:13 | county:*&in=state:13}&time={year}",
            ),
        ],
        notes=[
            "One file per (year, level); the API appends the `time`, `state` "
            "(and `county`) columns to each header.",
            "Category codes are pinned in download.py (CATEGORIES) and every "
            "response is checked against them, the YEAR column, GEOCAT and (for "
            "counties) the 159-county count before it is saved.",
            "2006-2007 are the CPS-based SAHIE series (fewer categories; not "
            "comparable with the ACS-based 2008+ series). Race categories are "
            "published at state level only; 2021+ adds RACECAT 4-7.",
            "Age and income categories overlap (nested bands; cumulative "
            "income-to-poverty ranges): never sum across them.",
            "Percents are on a 0-100 scale as published.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--levels",
        default=",".join(LEVELS),
        help="comma-separated levels to pull (states, counties)",
    )
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    args = parser.parse_args()
    levels = [lv.strip() for lv in args.levels.split(",") if lv.strip()]
    unknown = [lv for lv in levels if lv not in LEVELS]
    if unknown:
        raise SystemExit(f"unknown level(s) {unknown}; valid: {list(LEVELS)}")
    download(levels, force=args.force)


if __name__ == "__main__":
    main()
