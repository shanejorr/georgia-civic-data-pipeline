"""Download NES-D owner nativity / citizenship (``absnesdo``) into bronze.

Feeds ``census/nesd/nonemployer_owners_by_nativity`` — owners of nonemployer
firms (sole proprietors, gig workers, other businesses with no paid
employees) by whether the owner was born in the U.S. (question ``O11``,
``USBORN``) and whether the owner is a U.S. citizen (``O12``,
``USCITIZEN``), from the Census Bureau's *Nonemployer Statistics by
Demographics* (NES-D) owner-characteristics dataset on the data API,
reference years 2022 and 2023, for the state and its counties.

Everything is PINNED here (never discovered at runtime) — the question codes,
their owner-characteristic (``OWNCHAR``) codes, and the industry sectors —
because the dataset's ``variables.json`` lists NO code values for ``QDESC``
or ``OWNCHAR``; they were discovered once with a labelled query on
2026-09-23 and are pinned below. Each response is checked against the pins
before it is saved, so a code-list change fails fast instead of landing
silently in bronze.

Query shape (one request per year × level × question):

    {year}/absnesdo?get=NAME,GEO_ID,NAICS2022,NAICS2022_LABEL,QDESC_LABEL,
        OWNCHAR,OWNCHAR_LABEL,OWNER_SEX,OWNER_ETH,OWNER_RACE,OWNER_VET,
        OWNNOPD,OWNNOPD_PCT,YEAR&for=…&QDESC={O11|O12}&INDLEVEL=2

``INDLEVEL=2`` selects ``NAICS2022=00`` (all sectors) plus the 2-digit
sectors in one call (both years use the ``NAICS2022`` variable — verified).
The other owner axes (sex, ethnicity, race, veteran status) default to
their ``000`` totals and are pulled so the file proves it. Counties publish
the all-sectors total only; sectors appear at state grain.

``_api.fetch`` has no slot for non-geography predicates, so this module
builds the same request itself through the shared retry / key helpers.

Outputs (``data/bronze/census/nesd/nonemployer_owners_by_nativity/``):
``absnesdo_{year}_{level}_{qdesc}.json`` (raw API JSON, row 0 = header) +
``_provenance.md``.

Usage:
    uv run python -m src.etl.census.nesd.nonemployer_owners_by_nativity.download \
        [--levels counties,states] [--force]
"""

from __future__ import annotations

import argparse
import logging
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

from src.etl.census import _api

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/nesd/nonemployer_owners_by_nativity")

YEARS: tuple[int, ...] = (2022, 2023)
LEVELS: tuple[str, ...] = ("states", "counties")

# Question code -> QDESC_LABEL (discovered 2026-09-23, pinned).
QUESTIONS: dict[str, str] = {
    "O11": "USBORN",
    "O12": "USCITIZEN",
}

# Question -> {OWNCHAR code: OWNCHAR_LABEL}. Each question's two answer rows
# partition its own "Total reporting" row; the two questions OVERLAP (a
# naturalized owner is "not born in the U.S." and "a citizen" at once).
OWNCHAR_BY_QUESTION: dict[str, dict[str, str]] = {
    "O11": {
        "EH": "Owner was born in the U.S.",
        "EI": "Owner was not born in the U.S.",
        "EJ": "Total reporting",
    },
    "O12": {
        "EL": "Owner is a citizen of the U.S.",
        "EM": "Owner is not a citizen of the U.S.",
        "EN": "Total reporting",
    },
}

# Sectors NES-D publishes (NAICS2022 code -> label; INDLEVEL=2). Sectors 55
# (management of companies), 92 (public administration), 95 and 99 exist in
# the NAICS list but are not published for nonemployers.
SECTORS: dict[str, str] = {
    "00": "Total for all sectors",
    "11": "Agriculture, forestry, fishing and hunting",
    "21": "Mining, quarrying, and oil and gas extraction",
    "22": "Utilities",
    "23": "Construction",
    "31-33": "Manufacturing",
    "42": "Wholesale trade",
    "44-45": "Retail trade",
    "48-49": "Transportation and warehousing",
    "51": "Information",
    "52": "Finance and insurance",
    "53": "Real estate and rental and leasing",
    "54": "Professional, scientific, and technical services",
    "56": "Administrative and support and waste management and remediation services",
    "61": "Educational services",
    "62": "Health care and social assistance",
    "71": "Arts, entertainment, and recreation",
    "72": "Accommodation and food services",
    "81": "Other services (except public administration)",
}
INDLEVEL = "2"

# get= variables. QDESC and INDLEVEL are predicates and are appended to the
# response by the API itself, so they are NOT listed here (listing them
# would duplicate the column in the header row).
GET_VARS: tuple[str, ...] = (
    "NAME",
    "GEO_ID",
    "NAICS2022",
    "NAICS2022_LABEL",
    "QDESC_LABEL",
    "OWNCHAR",
    "OWNCHAR_LABEL",
    "OWNER_SEX",
    "OWNER_ETH",
    "OWNER_RACE",
    "OWNER_VET",
    "OWNNOPD",
    "OWNNOPD_PCT",
    "YEAR",
)
_TOTAL_AXES = ("OWNER_SEX", "OWNER_ETH", "OWNER_RACE", "OWNER_VET")


def bronze_file_name(year: int, level: str, qdesc: str) -> str:
    return f"absnesdo_{year}_{level}_{qdesc}.json"


def fetch_question(
    year: int,
    level: str,
    qdesc: str,
    get_vars: Sequence[str] = GET_VARS,
) -> list[list]:
    """One ``absnesdo`` call with the QDESC + INDLEVEL predicates → rows.

    Mirrors ``_api.fetch`` (same retry policy, key handling, payload check)
    with the two extra predicate parameters that ``fetch`` cannot express.
    """
    dataset = f"{year}/absnesdo"
    for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
    label = f"{dataset}?get=<{len(get_vars)} vars>&for={for_clause}&QDESC={qdesc}"
    params: list[tuple[str, str]] = [
        ("get", ",".join(get_vars)),
        ("for", for_clause),
    ]
    params.extend(("in", clause) for clause in in_clauses)
    params.append(("QDESC", qdesc))
    params.append(("INDLEVEL", INDLEVEL))
    params.append(("key", _api.census_api_key()))
    resp = _api._retrying_get(f"{_api.API_ROOT}/{dataset}", params, label)
    try:
        rows = resp.json()
    except ValueError as exc:
        raise _api.CensusAPIError(f"{label}: response is not JSON ({exc})") from exc
    if not isinstance(rows, list) or len(rows) < 2 or not isinstance(rows[0], list):
        raise _api.CensusAPIError(f"{label}: unexpected payload shape")
    return rows


def check_pins(rows: list[list], year: int, level: str, qdesc: str) -> None:
    """Fail fast if a response carries codes outside the pinned lists."""
    header = rows[0]
    data = [dict(zip(header, r)) for r in rows[1:]]
    where = f"{year}/{level}/{qdesc}"
    expected = OWNCHAR_BY_QUESTION[qdesc]
    ownchar = Counter((d["OWNCHAR"], d["OWNCHAR_LABEL"]) for d in data)
    bad = [k for k in ownchar if k[0] not in expected or expected[k[0]] != k[1]]
    if bad:
        raise _api.CensusAPIError(f"{where}: unpinned OWNCHAR rows {bad}")
    sectors = Counter((d["NAICS2022"], d["NAICS2022_LABEL"]) for d in data)
    bad = [k for k in sectors if k[0] not in SECTORS or SECTORS[k[0]] != k[1]]
    if bad:
        raise _api.CensusAPIError(f"{where}: unpinned NAICS2022 sectors {bad}")
    qlabels = {d["QDESC_LABEL"] for d in data}
    if qlabels != {QUESTIONS[qdesc]}:
        raise _api.CensusAPIError(
            f"{where}: QDESC_LABEL {qlabels} != {QUESTIONS[qdesc]}"
        )
    axes = {tuple(d[a] for a in _TOTAL_AXES) for d in data}
    if axes != {("000",) * len(_TOTAL_AXES)}:
        raise _api.CensusAPIError(f"{where}: non-total owner axes present {axes}")
    years = {d["YEAR"] for d in data}
    if years != {str(year)}:
        raise _api.CensusAPIError(f"{where}: YEAR column {years} != {year}")
    logger.info(
        f"{where}: {len(data)} rows, {len(sectors)} sector(s), "
        f"OWNCHAR {dict(Counter(d['OWNCHAR'] for d in data))}"
    )


def download(levels: list[str], *, force: bool = False) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    for year in YEARS:
        for level in levels:
            for qdesc in QUESTIONS:

                def _fetch(y=year, lv=level, q=qdesc) -> list[list]:
                    rows = fetch_question(y, lv, q)
                    check_pins(rows, y, lv, q)
                    return rows

                _api.download_json_if_missing(
                    BRONZE_DIR / bronze_file_name(year, level, qdesc),
                    _fetch,
                    force=force,
                )

    _api.write_provenance(
        BRONZE_DIR,
        title="census/nesd/nonemployer_owners_by_nativity",
        script="src/etl/census/nesd/nonemployer_owners_by_nativity/download.py",
        sources=[
            (
                "absnesdo_{year}_{level}_{qdesc}.json",
                "Census Nonemployer Statistics by Demographics (NES-D), Owner "
                "Characteristics of Nonemployer Firms (absnesdo): number of "
                "owners (OWNNOPD) and percent (OWNNOPD_PCT) by question O11 "
                "USBORN / O12 USCITIZEN, all sectors + 2-digit NAICS sectors "
                f"(INDLEVEL=2), reference years {YEARS[0]}-{YEARS[-1]}, at "
                "state / county geography",
                f"{_api.API_ROOT}/{{year}}/absnesdo",
            ),
        ],
        notes=[
            "One file per (year, level, question); predicates QDESC={O11|O12} "
            "and INDLEVEL=2 are appended to each file's header by the API.",
            "Code lists are pinned in download.py (QUESTIONS, "
            "OWNCHAR_BY_QUESTION, SECTORS) - variables.json publishes no "
            "QDESC/OWNCHAR values, so they were discovered once with a "
            "labelled query (2026-09-23) and every response is checked "
            "against the pins before it is saved.",
            "Counties publish the all-sectors total (NAICS2022=00) only; the "
            "2-digit sectors appear at state grain.",
            "Owner counts are rounded by the publisher on a magnitude scale "
            "(observed: <100 to the nearest 10; 100-999 to 50; 1,000-9,999 to "
            "100; 10,000-99,999 to 500; 100,000+ to 1,000), so answer rows "
            "sum to 'Total reporting' only within rounding. Rows failing "
            "disclosure review are omitted rather than flagged - a county "
            "with no 'not born in the U.S.' row was withheld, not zero.",
            "The other owner axes (OWNER_SEX/ETH/RACE/VET) are pulled at their "
            "'000' totals so each file proves no demographic cross is mixed in.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--levels",
        default=",".join(LEVELS),
        help="comma-separated gold level names to pull (states, counties)",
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
