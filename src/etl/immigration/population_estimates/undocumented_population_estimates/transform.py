"""Transform four modeled estimates of Georgia's undocumented population into gold.

Source: four independent estimators of the size of the undocumented (their
term: *unauthorized*) immigrant population, each a residual or
status-assignment model over Census Bureau survey data:

- **Pew Research Center** (`pew`): the state-trends detail table of the
  2025-08-21 report, 1990-2023 (no 2020), with a 90% margin of error.
- **Migration Policy Institute** (`mpi`): the mid-2023 topline workbook, state
  sheet plus a counties sheet (287 national rows, ten Georgia counties).
- **Center for Migration Studies of New York** (`cms`): the State and National
  Data Tool's undocumented file, data year 2024.
- **DHS Office of Homeland Security Statistics** (`dhs_ohss`): two report
  editions (January 2021 and April 2024), Table 3 and Appendix Table A2-1.

Measure family (data-cleaning-standards §2a): **ONE**. Every value is the same
stock, the undocumented population resident in a place at a reference date,
modeled by a different estimator. `estimated_population` (unit count) is the key
metric. Pew's margin of error `estimated_population_moe` is a same-event
companion statistic (criterion 4). `estimator` is a categorical with **no
`all` total**: the four are alternative answers to one question and must never
be summed, so the serving layer treats it as a required single-select.

Gold shape (topic guidance, Shane 2026-09-23):

- `year` x `county_fips` x `estimator`, no `month`. `year` is each estimator's
  OWN reference year (Pew survey year, MPI mid-2023, CMS data year 2024 from
  the filename, DHS January 1). It is neither a federal fiscal year nor an event
  year. `ESTIMATORS` holds each one's reference date, rounding, term and
  citation, and the contract's `estimator` description and `limitations` are
  written from it.
- State rows for all four. County rows only under `estimator = mpi`: MPI's ten
  Georgia counties (a partial set; the other 149 counties are "not published
  by MPI", not zero). County names resolve to FIPS through the shared
  `add_county_fips`, and an unresolved Georgia name stops the run.
- No cross-estimator grid: a year an estimator did not publish has no row (Pew
  2020 and DHS 2021 among them).
- National rows (Pew `U.S. total`, MPI `United States`, CMS `NATIONWIDE`, DHS
  `Total` / `All other states` / `Other or Unknown`) are read only as parse
  cross-checks and never reach gold.

How each value is read (`transform_file` dispatches by format, and the layout
is detected from content):

- **Pew** (xlsx, one sheet). The header row is located by its `State` cell,
  not by row number. The estimate block runs to the `Margin of error (plus or
  minus)` super-header and the MOE block follows it. Two-digit year headers map
  through the explicit `PEW_YEAR_HEADERS`, and an unseen token stops the run.
  Each MOE column pairs with the estimate column at the same position, and
  their header labels must match. `'90` has no MOE column, so its MOE is NULL.
  Note, source and publication prose rows are dropped by requiring every
  estimate cell to hold a number or Pew's own `<5,000`-style marker (Montana
  and Vermont carry those; Georgia never does, and a marker on its row stops
  the run).
- **MPI** (xlsx, two sheets). The reference year comes from the sheet titles
  ("Mid-2023"), which must agree. Rows are kept only if the count cell is
  numeric (both sheets end in prose). Each Georgia value is cross-checked
  against MPI's own share-of-national column: |count - share x U.S.| <= 1,000.
  The share columns stay out of gold.
- **CMS** (CSV + JSON codebook). The codebook is read first. The labels the
  transform relies on are asserted (`CMS_CODEBOOK_EXPECTED`), and the CSV's
  codebook coverage is recorded. The headline is `yrsusa_tot`, not `entry_tot`:
  that one is a smaller universe of recent entrants (130,000 against 502,000
  for Georgia) which the codebook labels only "Total". `yrsusa_tot` must equal
  `age_tot` and `sex_tot` and match the sum of its five `yrsusa_catp*` bands to
  within their rounding. The `liminal` and `natz` files count other
  populations and are not read. CMS's demographic breakdowns (sex, age,
  region and country of birth, years in the U.S.) are served by the sibling
  topic `undocumented_population_characteristics`, which reads the same CSV.
- **DHS** (PDF, `pdftotext -layout` via the domain's shared
  `_readers.pdf_layout_lines`). Each table is located by its heading line
  (`Table 3`, `Table A2-1`), then its `State` header row, then its single
  `Georgia` row. A title marked "(in thousands)" is scaled by 1,000. `***`
  means "not available" and yields no row. The edition is identified by the
  `January YYYY-January YYYY` coverage on its cover page.

The DHS tie-break (the only estimator with more than one reading per cell)
----------------------------------------------------------------------------
Four DHS tables publish overlapping Georgia years, and Appendix Table A2-1
carries revised duplicate columns (`2010*` re-based to the 2010 Census,
`2015**` and `2018**` under the updated methodology). The rule, encoded as an
integer `source_precedence`, picks one value per year:

1. the **newer edition** wins (the April 2024 report republishes every year
   from 2000, so it supplies all 18 DHS years). Its revised columns are series
   breaks, not corrections: the unrevised value continues the years before it
   and the revised value starts the new basis, which `limitations` states;
2. within an edition, **Appendix Table A2-1** is the series of record (Table 3
   is a top-states cross-check);
3. within the appendix, the **revised (starred) column** wins over the
   unrevised one.

The selection runs explicitly, before the collision guard, because the
readings are different published figures, not duplicates. Every reading that
loses is recorded on the manifest (`dhs_readings`, and `record_filtered` per
reading). Readings whose value differs from the chosen one are also listed in
`dhs_superseded_values`: 2010 460,000 -> 430,000, 2015 390,000 -> 370,000, and
2018 380,000 (the 2021 edition, and the unrevised 2024 column) -> 390,000.
Every Table 3 value must equal its own edition's chosen appendix value, or the
run stops. `deduplicate_by_levels(..., sort_col="source_precedence")` encodes
the same rule and runs after the guard as a safety net that removes nothing.
Pew, MPI and CMS have exactly one reading per cell, so no tie-break applies to
them (`source_precedence` is 0).

Every gold value is asserted
----------------------------
`EXPECTED_GEORGIA` pins all 53 gold cells (value and MOE), transcribed from
bronze-data-structure.md and read against the bronze. A parsed value that
differs, or a cell with no expected entry, stops the transform. The
`coverage_matches_publications` quality check enforces the same cell set at
every standalone validation.

§4b: no masks. Every value is a non-negative published count. Pew's `<5,000`
and `<10,000` markers and DHS's `***` never occur on a Georgia row, and would
stop the run or be dropped with a record if they did.

Suppression and disclosure: none by this platform. Every value is the
estimator's published aggregate, and the topic is listed in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]` (modeled
estimates, not records of people). Hence `suppressed_to_null=False` and
`zero_is_real=True`.

Quality checks authored (§15b): county rows only for MPI; the MOE only for Pew
(present from 1995 on, absent for 1990); the key metric never NULL; each
estimator's rounding
grid; MPI's county rows sum to no more than its state row, which must exist;
and the exact published (estimator, year, county) cell set.

NULL-rate warning (expected): the MOE exists only for Pew, so
`estimated_population_moe` is wholly NULL in 1990 (no Pew MOE), 2020 (DHS
only) and 2024 (CMS only) and 11 of 12 rows NULL in 2023 (MPI's state and
county rows). The validator's null-rate-spike check flags those years as a
warning; the `null_meaning` and `moe_only_pew` check document the cause.

Read-loss accounting: the CMS CSV goes through
`read_bronze_file(..., return_loss=True)`. The xlsx sheets are read whole,
headerless and all-string, through the domain's shared
`src.etl.immigration._readers.xlsx_sheet_grids`, so raw == parsed by
construction (the shared reader reads only a
workbook's first sheet, with row 0 as the header). PDFs have no row structure,
and their completeness is proven by the pinned values and the Table 3 x
appendix cross-check.

Usage:
    uv run python -m \
        src.etl.immigration.population_estimates.undocumented_population_estimates.transform
"""

from __future__ import annotations

import json
import logging
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.etl.immigration._readers import (
    pdf_layout_lines,
    require_pdftotext,
    xlsx_sheet_grids,
)
from src.utils.crosswalks import add_county_fips
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "undocumented_population_estimates"
BRONZE_DIR = Path(
    "data/bronze/immigration/population_estimates/undocumented_population_estimates"
)
GOLD_DIR = Path("data/gold/immigration/undocumented_population_estimates")
# The one official (federal) series. The other three publishers are named in
# `source` and cited in full in `limitations`.
SOURCE_URL = "https://ohss.dhs.gov/topics/immigration/illegal/population-estimates"

GEORGIA = "Georgia"
GEORGIA_STATE_FIPS = "13"

PEW, MPI, CMS, DHS = "pew", "mpi", "cms", "dhs_ohss"
ESTIMATOR_VALUES = sorted([PEW, MPI, CMS, DHS])

# Bronze layout (detected from file content) -> gold `estimator`. Recorded on
# the manifest as the `estimator` categorical.
PEW_LAYOUT = "pew_state_trends_xlsx"
MPI_LAYOUT = "mpi_topline_xlsx"
CMS_LAYOUT = "cms_state_tool_csv"
DHS_LAYOUT = "dhs_ohss_report_pdf"
ESTIMATOR_BY_LAYOUT: dict[str, str] = {
    PEW_LAYOUT: PEW,
    MPI_LAYOUT: MPI,
    CMS_LAYOUT: CMS,
    DHS_LAYOUT: DHS,
}


@dataclass(frozen=True)
class Estimator:
    """What a user needs to read one estimator's figure correctly."""

    publisher: str
    term: str
    reference: str
    rounding: str
    citation: str


ESTIMATORS: dict[str, Estimator] = {
    PEW: Estimator(
        publisher="Pew Research Center",
        term="unauthorized immigrant",
        # Pew, "Methodology A: Unauthorized immigrant estimates" (2025-08-21):
        # each estimate is as of its survey's reference date.
        reference=(
            "July 1 of each year for 2005-2023 (American Community Survey),"
            " March 1 for 1995-2003 (Current Population Survey) and Census Day,"
            " April 1, for 1990 (decennial census, via Warren and Warren 2013),"
            " each the date of the survey the estimate comes from (Pew,"
            " Methodology A, 2025); Pew publishes no 2020 estimate"
        ),
        rounding=(
            "rounded to the nearest 5,000 below 100,000, 10,000 from 100,000 "
            "to 250,000, 25,000 from 250,000 to 1 million and 50,000 above; the "
            "only estimator with a margin of error "
            "(plus or minus, 90% confidence), published for every year except "
            "1990"
        ),
        citation=(
            "Pew Research Center, report of 2025-08-21 on the U.S. unauthorized "
            "immigrant population reaching a record 14 million in 2023, detailed "
            "table 'Unauthorized immigrant population for states (and margins of "
            "error), 1990-2023' "
            "(https://www.pewresearch.org/race-and-ethnicity/2025/08/21/u-s-"
            "unauthorized-immigrant-population-reached-a-record-14-million-in-"
            "2023/)"
        ),
    ),
    MPI: Estimator(
        publisher="Migration Policy Institute (MPI)",
        term="unauthorized immigrant",
        reference=(
            "mid-2023: MPI analysis of the 2019-23 American Community Survey and "
            "the 2023 (with 2008) Survey of Income and Program Participation, "
            "weighted to 2023 population estimates by Jennifer Van Hook (Penn "
            "State)"
        ),
        rounding="rounded to the nearest 1,000",
        citation=(
            "Migration Policy Institute, 'National and State Estimates' and "
            "'National and County Estimates of the Unauthorized Immigrant "
            "Population, Mid-2023' (workbook MPI-2023_Unauthorized_Profiles-"
            "State-County-Topline_Estimates-FINAL.xlsx, uploaded 2025-10, "
            "retrieved 2026-09-23; "
            "https://www.migrationpolicy.org/data-tool/unauthorized-immigrants)"
        ),
    ),
    CMS: Estimator(
        publisher="Center for Migration Studies of New York (CMS)",
        term="undocumented",
        reference=(
            "data year 2024 as labeled by the CMS State and National Data Tool "
            "(the underlying American Community Survey vintage is not stated)"
        ),
        rounding="rounded to the nearest 1,000",
        citation=(
            "Center for Migration Studies of New York, State and National Data "
            "Tool, undocumented population by state, data year 2024 "
            "(https://data.cmsny.org/data/undoc_2024.csv); method: Robert "
            "Warren (2021), Journal on Migration and Human Security, "
            "https://journals.sagepub.com/doi/10.1177/2331502421993746"
        ),
    ),
    DHS: Estimator(
        publisher="DHS Office of Homeland Security Statistics (OHSS)",
        term="unauthorized immigrant",
        reference=(
            "January 1 of each year; no January 2021 estimate (DHS: limitations "
            "of the 2020 American Community Survey); the series changes basis "
            "at 2010, 2015 and 2018 (see limitations)"
        ),
        rounding=(
            "rounded to the nearest 10,000 in both Table 3 and Appendix Table "
            "A2-1 (the appendix displays thousands; gold stores persons); the "
            "two agree for every Georgia year"
        ),
        citation=(
            "Bryan Baker and Robert Warren, 'Estimates of the Unauthorized "
            "Immigrant Population Residing in the United States: January "
            "2018-January 2022', OHSS, April 2024 (Table 3, Appendix Table "
            "A2-1), superseding Bryan Baker, '... January 2015-January 2018', "
            "DHS, January 2021 "
            "(https://ohss.dhs.gov/topics/immigration/illegal/population-"
            "estimates)"
        ),
    ),
}

# =============================================================================
# 2. Normalization maps and layout signatures
# =============================================================================

# Pew's two-digit year headers, mapped explicitly (no century arithmetic). An
# unseen header token stops the transform.
PEW_YEAR_HEADERS: dict[str, int] = {
    "'23": 2023,
    "'22": 2022,
    "'21": 2021,
    "'19": 2019,
    "'18": 2018,
    "'17": 2017,
    "'16": 2016,
    "'15": 2015,
    "'14": 2014,
    "'13": 2013,
    "'12": 2012,
    "'11": 2011,
    "'10": 2010,
    "'09": 2009,
    "'08": 2008,
    "'07": 2007,
    "'06": 2006,
    "'05": 2005,
    "'03": 2003,
    "'00": 2000,
    "'98": 1998,
    "'95": 1995,
    "'90": 1990,
}
PEW_TITLE = "Unauthorized immigrant population for states"
PEW_MOE_SUPERHEADER = "Margin of error"
PEW_NATIONAL = "U.S. total"
# Pew's published "fewer than" cells for small states; never on Georgia's row.
PEW_BELOW_MARKER = re.compile(r"^<\d{1,3}(?:,\d{3})*$")
STATES_PLUS_DC = 51

MPI_STATES_SHEET = "U.S. and States"
MPI_COUNTIES_SHEET = "U.S. and Counties"
MPI_COUNT_HEADER = "Number of Unauthorized Immigrants"
MPI_SHARE_MARKER = "Share of the Total"
MPI_NATIONAL = "United States"
MPI_REFERENCE_YEAR = re.compile(r"\bMid-(\d{4})\b")
# A single Georgia county, e.g. "Gwinnett County, Georgia". MPI's composites
# (MSAs, "Counties", "suburban Denver") never match.
MPI_GEORGIA_COUNTY = re.compile(r"^(?P<name>[A-Za-z][A-Za-z .'-]*) County, Georgia$")
# |published count - share x U.S.| tolerance: the count is rounded to 1,000
# (at most 500 off) and the share is computed from unrounded figures.
MPI_SHARE_TOLERANCE = 1_000

# CMS names its files by population and data year (`undoc_2024`); the bronze
# copies carry a `cms_` prefix.
CMS_FILE = re.compile(
    r"^cms_(?P<population>[a-z]+)_(?P<year>\d{4})\.(?P<ext>csv|json)$"
)
CMS_UNDOCUMENTED = "undoc"
CMS_EXCLUDED_POPULATIONS: dict[str, str] = {
    "liminal": (
        "liminally legal subset (DACA, TPS, parole, SIJS, U/T visa, pending "
        "asylum) - a different population, also present as lim_* columns "
        "inside the undocumented file; not in this table"
    ),
    "natz": (
        "lawful permanent residents eligible to naturalize - not undocumented "
        "at all; not in this table"
    ),
}
CMS_ID_COLUMNS = ["statefips", "statename"]
CMS_NATIONAL = "NATIONWIDE"
CMS_HEADLINE = "yrsusa_tot"
CMS_HEADLINE_PARTS = [f"yrsusa_catp{i}" for i in range(1, 6)]
# Universe totals that must equal the headline (same all-ages population).
CMS_UNIVERSE_TOTALS = ["age_tot", "sex_tot"]
# Codebook labels this transform relies on. Asserted before the CSV is read,
# so a recoded CMS release stops the run instead of shifting meaning silently.
CMS_CODEBOOK_EXPECTED: dict[str, str] = {
    "yrsusa_tot": "Total",
    "yrsusa_catp1": "Less than 5 years",
    "yrsusa_catp2": "5 to 9 years",
    "yrsusa_catp3": "10 to 14 years",
    "yrsusa_catp4": "15 to 19 years",
    "yrsusa_catp5": "20 years and over",
    "age_tot": "Total",
    "sex_tot": "Total",
    # Read only to document why it is NOT the headline: a smaller universe
    # (recent entrants, per the bronze structure doc) that the codebook labels
    # only "Total"; its five entry-period bands sum to it.
    "entry_tot": "Total",
}
CMS_HEADLINE_NOT = "entry_tot"

# DHS: an edition is identified by its cover-page coverage ("January
# 2018-January 2022"); its end year ranks the editions (newer wins).
DHS_COVERAGE = re.compile(r"January (\d{4})\s*[–-]\s*January (\d{4})")
DHS_SIGNATURE = "Unauthorized Immigrant Population"


@dataclass(frozen=True)
class DhsEdition:
    published: str
    authors: str


DHS_EDITIONS: dict[int, DhsEdition] = {
    2018: DhsEdition(published="January 2021", authors="Bryan Baker"),
    2022: DhsEdition(published="April 2024", authors="Bryan Baker and Robert Warren"),
}
DHS_TABLES: dict[str, re.Pattern] = {
    "Table 3": re.compile(r"^\s*Table 3\.?\s*$"),
    "Table A2-1": re.compile(r"^\s*Table A2-1\.?\s*$"),
}
DHS_APPENDIX = "Table A2-1"
DHS_STATE_HEADER = re.compile(r"^\s*State\s+(?P<cols>\d{4}\**(?:\s+\d{4}\**)*)\s*$")
DHS_VALUE = r"(?:[\d,]+|\*{3})"
DHS_GEORGIA_ROW = re.compile(
    rf"^\s*Georgia(?:\s*\.)*\s+(?P<vals>{DHS_VALUE}(?:\s+{DHS_VALUE})*)\s*$"
)
DHS_NOT_AVAILABLE = "***"
DHS_SECTION_END = re.compile(r"^\s*Source:")

# =============================================================================
# 3. Output schema
# =============================================================================

METRIC_COLUMNS = ["estimated_population", "estimated_population_moe"]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "estimator",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "estimator": pl.Utf8,
    "estimated_population": pl.Int64,
    "estimated_population_moe": pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "estimator"]
LEVEL_KEYS = {
    "state": ["year", "estimator"],
    "county": ["year", "county_fips", "estimator"],
}

# =============================================================================
# 4. The expected cells (the parse assertion)
# =============================================================================

# Pew Georgia row: year -> (estimate, MOE). From the bronze structure doc's
# Georgia table ('90-'23) and its MOE summary, read against the workbook.
PEW_GEORGIA: dict[int, tuple[int, int | None]] = {
    1990: (35_000, None),
    1995: (55_000, 85_000),
    1998: (120_000, 80_000),
    2000: (170_000, 95_000),
    2003: (275_000, 90_000),
    2005: (375_000, 20_000),
    2006: (400_000, 25_000),
    2007: (425_000, 20_000),
    2008: (425_000, 20_000),
    2009: (425_000, 20_000),
    2010: (400_000, 20_000),
    2011: (400_000, 25_000),
    2012: (400_000, 20_000),
    2013: (400_000, 20_000),
    2014: (375_000, 25_000),
    2015: (375_000, 20_000),
    2016: (400_000, 20_000),
    2017: (375_000, 20_000),
    2018: (375_000, 25_000),
    2019: (350_000, 25_000),
    2021: (350_000, 25_000),
    2022: (400_000, 30_000),
    2023: (450_000, 30_000),
}
# MPI mid-2023: the state figure and the ten Georgia counties (by FIPS).
MPI_GEORGIA: dict[str | None, int] = {
    None: 479_000,
    "13135": 121_000,  # Gwinnett
    "13067": 55_000,  # Cobb
    "13089": 47_000,  # DeKalb
    "13121": 35_000,  # Fulton
    "13139": 27_000,  # Hall
    "13063": 17_000,  # Clayton
    "13057": 16_000,  # Cherokee
    "13313": 14_000,  # Whitfield
    "13117": 12_000,  # Forsyth
    "13051": 8_000,  # Chatham
}
MPI_YEAR = 2023
CMS_GEORGIA: dict[int, int] = {2024: 502_000}
# DHS: the newest edition's Appendix Table A2-1, revised columns preferred.
DHS_GEORGIA: dict[int, int] = {
    2000: 220_000,
    2005: 470_000,
    2006: 490_000,
    2007: 490_000,
    2008: 460_000,
    2009: 480_000,
    2010: 430_000,
    2011: 440_000,
    2012: 400_000,
    2013: 390_000,
    2014: 410_000,
    2015: 370_000,
    2016: 400_000,
    2017: 400_000,
    2018: 390_000,
    2019: 360_000,
    2020: 360_000,
    2022: 340_000,
}
# (estimator, year, county_fips) -> (estimated_population, moe)
EXPECTED_GEORGIA: dict[tuple[str, int, str | None], tuple[int, int | None]] = {
    **{(PEW, y, None): v for y, v in PEW_GEORGIA.items()},
    **{(MPI, MPI_YEAR, f): (v, None) for f, v in MPI_GEORGIA.items()},
    **{(CMS, y, None): (v, None) for y, v in CMS_GEORGIA.items()},
    **{(DHS, y, None): (v, None) for y, v in DHS_GEORGIA.items()},
}


# =============================================================================
# 5. Small parsing helpers
# =============================================================================


def _clean(cell: object) -> str:
    """Collapse whitespace (incl. no-break spaces) in a cell; '' for None."""
    return re.sub(r"[\s\xa0]+", " ", str(cell) if cell is not None else "").strip()


def _to_int(cell: object) -> int | None:
    """A published integer count ('450000', '450,000', '450000.0'), else None.

    Pew's '<5,000' / '<10,000' markers and any prose return None, so callers
    decide whether a non-number is a dropped row or an error.
    """
    text = _clean(cell).replace(",", "")
    if re.fullmatch(r"\d+(?:\.0+)?", text):
        return int(float(text))
    return None


def _to_float(cell: object) -> float | None:
    try:
        return float(_clean(cell))
    except ValueError:
        return None


def _reading(
    layout: str,
    path: Path,
    year: int,
    value: int,
    table: str,
    column: str,
    *,
    moe: int | None = None,
    county_label: str | None = None,
    county_fips: str | None = None,
    edition: int | None = None,
    appendix: bool = False,
    revised: bool = False,
) -> dict:
    """One Georgia figure as read from one bronze table cell."""
    return {
        "layout": layout,
        "year": year,
        "county_label": county_label,
        "county_fips": county_fips,
        "value": value,
        "moe": moe,
        "file": path.name,
        "source_table": table,
        "source_column": column,
        "edition": edition,
        "appendix": appendix,
        "revised": revised,
    }


# =============================================================================
# 6. Layout readers (one per estimator)
# =============================================================================


PewPair = tuple[str, int, int | None]  # (year header, estimate col, MOE col)


def _pew_columns(path: Path, grid: list[list[str | None]]) -> tuple[int, int, list]:
    """Header row, `State` column and the (header, estimate, MOE) column pairs.

    The header row is found by its `State` cell, the MOE block by its
    `Margin of error (plus or minus)` super-header one row above. The i-th MOE
    column pairs with the i-th estimate column (position), and their labels
    must agree (polars would suffix the MOE copy `'23_1`).
    """
    h, state_col = next(
        (
            (i, j)
            for i, row in enumerate(grid)
            for j, cell in enumerate(row[:-1])
            if _clean(cell) == "State" and _clean(row[j + 1]) in PEW_YEAR_HEADERS
        ),
        (None, None),
    )
    if h is None:
        raise ValueError(f"{path.name}: no 'State' header row followed by a year")
    header = [_clean(c) for c in grid[h]]
    moe_starts = [
        j
        for row in grid[:h]
        for j, cell in enumerate(row)
        if _clean(cell).startswith(PEW_MOE_SUPERHEADER)
    ]
    if len(moe_starts) != 1:
        raise ValueError(f"{path.name}: expected one MOE super-header, {moe_starts}")
    est_cols = [j for j in range(state_col + 1, moe_starts[0]) if header[j]]
    moe_cols = [j for j in range(moe_starts[0], len(header)) if header[j]]
    unknown = [
        header[j] for j in est_cols + moe_cols if header[j] not in PEW_YEAR_HEADERS
    ]
    duplicated = len({header[j] for j in est_cols}) != len(est_cols)
    if unknown or duplicated or len(moe_cols) > len(est_cols):
        raise ValueError(
            f"{path.name}: malformed year headers (unmapped {unknown}, "
            f"duplicated {duplicated}, {len(moe_cols)} MOE vs {len(est_cols)})"
        )
    pairs: list[PewPair] = []
    for i, ej in enumerate(est_cols):
        mj = moe_cols[i] if i < len(moe_cols) else None
        if mj is not None and header[mj] != header[ej]:
            raise ValueError(
                f"{path.name}: MOE column {i} is {header[mj]!r} but estimate "
                f"column {i} is {header[ej]!r}"
            )
        pairs.append((header[ej], ej, mj))
    return h, state_col, pairs


def _pew_data_rows(
    path: Path, grid: list[list[str | None]], h: int, state_col: int, pairs: list
) -> tuple[list, list[str]]:
    """The U.S. + 51 state rows; the dropped prose rows' labels.

    A data row needs a label and, in every estimate cell, a number or Pew's own
    below-threshold marker ('<5,000': Montana and Vermont). That drops the
    blank spacer rows and the Note/Source/Publication prose.
    """
    data, dropped = [], []
    for row in grid[h + 1 :]:
        label = _clean(row[state_col])
        if label and all(
            _to_int(row[ej]) is not None or PEW_BELOW_MARKER.match(_clean(row[ej]))
            for _, ej, _ in pairs
        ):
            data.append(row)
        elif any(_clean(c) for c in row):
            dropped.append(label or _clean(next(c for c in row if _clean(c)))[:40])
    labels = [_clean(r[state_col]) for r in data]
    if PEW_NATIONAL not in labels or len(labels) != STATES_PLUS_DC + 1:
        raise ValueError(
            f"{path.name}: expected {PEW_NATIONAL!r} + {STATES_PLUS_DC} states, "
            f"got {len(labels)} data rows"
        )
    logger.info(
        f"Pew: {len(data)} data rows ({PEW_NATIONAL} + {STATES_PLUS_DC}); "
        f"dropped {len(dropped)} prose rows, e.g. {dropped[:4]}"
    )
    return data, dropped


def read_pew(
    path: Path, sheet: str, grid: list[list[str | None]], notes: dict
) -> list[dict]:
    """Georgia's estimate and MOE for every Pew year column."""
    h, state_col, pairs = _pew_columns(path, grid)
    data, dropped = _pew_data_rows(path, grid, h, state_col, pairs)
    georgia = [r for r in data if _clean(r[state_col]) == GEORGIA]
    if len(georgia) != 1:
        raise ValueError(f"{path.name}: expected one Georgia row, got {len(georgia)}")
    row = georgia[0]

    readings = []
    for label, ej, mj in pairs:
        value = _to_int(row[ej])
        moe = _to_int(row[mj]) if mj is not None else None
        # Georgia is never below Pew's threshold; a marker here is an error.
        if value is None or (mj is not None and moe is None):
            raise ValueError(
                f"{path.name}: Georgia {label} is not numeric "
                f"(estimate {row[ej]!r}, MOE {row[mj] if mj is not None else None!r})"
            )
        readings.append(
            _reading(
                PEW_LAYOUT, path, PEW_YEAR_HEADERS[label], value, sheet, label, moe=moe
            )
        )
    national = next(r for r in data if _clean(r[state_col]) == PEW_NATIONAL)
    notes["pew"] = {
        "sheet": sheet,
        "header_pairing": [
            {
                "year": PEW_YEAR_HEADERS[lbl],
                "header": lbl,
                "estimate_col": ej,
                "moe_col": mj,
            }
            for lbl, ej, mj in pairs
        ],
        "no_moe_column": [lbl for lbl, _, mj in pairs if mj is None],
        "data_rows": len(data),
        "prose_rows_dropped": dropped,
        "national_row_not_in_gold": {
            PEW_YEAR_HEADERS[lbl]: _to_int(national[ej]) for lbl, ej, _ in pairs
        },
    }
    return readings


def _mpi_sheet(path: Path, name: str, grid: list[list[str | None]]) -> dict:
    """One MPI sheet: its reference year, numeric rows and the U.S. row."""
    title = _clean(grid[0][0]) if grid and grid[0] else ""
    m = MPI_REFERENCE_YEAR.search(title)
    if not m:
        raise ValueError(f"{path.name} / {name}: no 'Mid-YYYY' in title {title!r}")
    h = next((i for i, r in enumerate(grid) if _clean(r[0]) == "State"), None)
    if h is None:
        raise ValueError(f"{path.name} / {name}: no 'State' header row")
    header = [_clean(c) for c in grid[h]]
    cols = {
        "count": header.index(MPI_COUNT_HEADER),
        "share": next(j for j, c in enumerate(header) if MPI_SHARE_MARKER in c),
        "county": header.index("County") if "County" in header else None,
    }
    rows, dropped = [], 0
    for r in grid[h + 1 :]:
        count = _to_int(r[cols["count"]])
        if count is None:
            # The sheet ends in blank rows and a methodology/source block.
            dropped += any(_clean(c) for c in r)
            continue
        rows.append(
            {
                "state": _clean(r[0]),
                "county": _clean(r[cols["county"]])
                if cols["county"] is not None
                else "",
                "count": count,
                "share": _to_float(r[cols["share"]]),
            }
        )
    # The U.S. row names itself in `State` on the states sheet and in
    # `County` (State blank) on the counties sheet.
    national = [
        r
        for r in rows
        if MPI_NATIONAL in (r["state"], r["county"] if not r["state"] else "")
    ]
    if len(national) != 1:
        raise ValueError(f"{path.name} / {name}: expected one {MPI_NATIONAL} row")
    return {
        "year": int(m.group(1)),
        "title": title,
        "rows": rows,
        "prose_rows_dropped": dropped,
        "national": national[0]["count"],
    }


def _check_mpi_share(row: dict, national: int, where: str) -> float:
    """The published count must agree with MPI's own share of the U.S. figure."""
    implied = row["share"] * national
    if abs(row["count"] - implied) > MPI_SHARE_TOLERANCE:
        raise ValueError(
            f"MPI {where}: count {row['count']:,} vs share x U.S. {implied:,.0f} "
            f"(tolerance {MPI_SHARE_TOLERANCE:,}) - misread row or column"
        )
    return round(row["count"] - implied, 1)


def _resolve_mpi_counties(
    path: Path, ga_rows: list[dict], manifest: TransformManifest
) -> dict[str, str]:
    """Georgia county label -> 5-digit FIPS via the shared crosswalk.

    Only single counties ("Gwinnett County, Georgia") are accepted; a
    composite or a name missing from the counties dimension stops the run.
    """
    bad = [r["county"] for r in ga_rows if not MPI_GEORGIA_COUNTY.match(r["county"])]
    if bad or not ga_rows:
        raise ValueError(f"{path.name}: Georgia county rows not single counties: {bad}")
    labels = pl.DataFrame({"county_label": [r["county"] for r in ga_rows]})
    resolved = add_county_fips(labels, "county_label")
    unresolved = resolved.filter(pl.col("county_fips").is_null())["county_label"]
    if unresolved.len() or resolved.height != labels.height:
        raise ValueError(
            f"{path.name}: Georgia county names not in the counties dimension: "
            f"{unresolved.to_list()}"
        )
    manifest.record_categorical(
        column="county_fips",
        map_dict=dict(resolved.iter_rows()),
        bronze_series=resolved["county_label"],
        gold_series=resolved["county_fips"],
    )
    return dict(resolved.iter_rows())


def read_mpi(
    path: Path,
    sheets: dict[str, list[list[str | None]]],
    manifest: TransformManifest,
    notes: dict,
) -> list[dict]:
    """MPI's Georgia state figure and its Georgia counties (names -> FIPS)."""
    states = _mpi_sheet(path, MPI_STATES_SHEET, sheets[MPI_STATES_SHEET])
    counties = _mpi_sheet(path, MPI_COUNTIES_SHEET, sheets[MPI_COUNTIES_SHEET])
    if states["year"] != counties["year"] or states["national"] != counties["national"]:
        raise ValueError(f"{path.name}: the two sheets disagree on year or U.S. total")
    year = states["year"]

    ga_state = [r for r in states["rows"] if r["state"] == GEORGIA]
    if len(ga_state) != 1:
        raise ValueError(f"{path.name}: expected one Georgia state row")
    state_gap = _check_mpi_share(ga_state[0], states["national"], "Georgia state")
    readings = [
        _reading(
            MPI_LAYOUT,
            path,
            year,
            ga_state[0]["count"],
            MPI_STATES_SHEET,
            MPI_COUNT_HEADER,
        )
    ]

    ga_rows = [r for r in counties["rows"] if r["state"] == GEORGIA]
    fips = _resolve_mpi_counties(path, ga_rows, manifest)
    county_notes = []
    for r in ga_rows:
        gap = _check_mpi_share(r, counties["national"], r["county"])
        readings.append(
            _reading(
                MPI_LAYOUT,
                path,
                year,
                r["count"],
                MPI_COUNTIES_SHEET,
                MPI_COUNT_HEADER,
                county_label=r["county"],
                county_fips=fips[r["county"]],
            )
        )
        county_notes.append(
            {
                "county": r["county"],
                "county_fips": fips[r["county"]],
                "estimate": r["count"],
                "published_share_of_us": r["share"],
                "count_minus_share_x_us": gap,
            }
        )
    county_sum = sum(r["count"] for r in ga_rows)
    notes["mpi"] = {
        "reference_year": year,
        "sheet_titles": [states["title"], counties["title"]],
        "us_total": states["national"],
        "georgia_state": ga_state[0]["count"],
        "georgia_state_share_of_us": ga_state[0]["share"],
        "georgia_state_count_minus_share_x_us": state_gap,
        "georgia_counties": county_notes,
        "georgia_county_sum": county_sum,
        "georgia_county_sum_share_of_state": round(
            county_sum / ga_state[0]["count"], 4
        ),
        "national_county_rows": len(counties["rows"]) - 1,
        "prose_rows_dropped": {
            MPI_STATES_SHEET: states["prose_rows_dropped"],
            MPI_COUNTIES_SHEET: counties["prose_rows_dropped"],
        },
        "share_columns": (
            "cross-check only; proportions of the national figure, not in gold"
        ),
    }
    logger.info(
        f"MPI mid-{year}: Georgia {ga_state[0]['count']:,}; {len(ga_rows)} counties "
        f"sum {county_sum:,} ({county_sum / ga_state[0]['count']:.0%} of the state); "
        f"dropped prose rows: {states['prose_rows_dropped']} (states sheet), "
        f"{counties['prose_rows_dropped']} (counties sheet)"
    )
    return readings


def read_cms(
    path: Path, year: int, manifest: TransformManifest, notes: dict
) -> list[dict]:
    """CMS's Georgia headline, read through the JSON codebook."""
    codebook_path = path.with_suffix(".json")
    codebook: dict[str, str] = json.loads(codebook_path.read_text(encoding="utf-8"))
    manifest.record_file(codebook_path, year, "cms_codebook_json", len(codebook), [])
    wrong = {
        code: codebook.get(code)
        for code, label in CMS_CODEBOOK_EXPECTED.items()
        if codebook.get(code) != label
    }
    if wrong:
        raise ValueError(f"{codebook_path.name}: codebook labels changed: {wrong}")

    df, loss = read_bronze_file(path, infer_schema_length=0, return_loss=True)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, year, CMS_LAYOUT, df.height, df.columns)
    needed = [*CMS_ID_COLUMNS, *CMS_CODEBOOK_EXPECTED]
    missing = [c for c in needed if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name}: columns missing from the CSV: {missing}")

    georgia = df.filter(pl.col("statefips").str.strip_chars() == GEORGIA_STATE_FIPS)
    if georgia.height != 1 or georgia["statename"][0].strip() != GEORGIA:
        raise ValueError(f"{path.name}: expected one statefips 13 (Georgia) row")
    # Rename through the codebook: every code this transform reads, labeled.
    ga = {code: _to_int(georgia[code][0]) for code in CMS_CODEBOOK_EXPECTED}
    if any(v is None for v in ga.values()):
        raise ValueError(f"{path.name}: non-numeric Georgia cell in {ga}")
    headline = ga[CMS_HEADLINE]
    unequal = {c: ga[c] for c in CMS_UNIVERSE_TOTALS if ga[c] != headline}
    parts_sum = sum(ga[c] for c in CMS_HEADLINE_PARTS)
    # Each band is rounded to 1,000, so the sum may miss by 500 per band.
    if unequal or abs(parts_sum - headline) > 500 * len(CMS_HEADLINE_PARTS):
        raise ValueError(
            f"{path.name}: Georgia {CMS_HEADLINE}={headline:,} disagrees with "
            f"universe totals {unequal} or its bands (sum {parts_sum:,})"
        )
    national = df.filter(pl.col("statefips").str.strip_chars() == CMS_NATIONAL)
    notes["cms"] = {
        "data_year": year,
        "headline_code": CMS_HEADLINE,
        "georgia_renamed_through_codebook": {
            f"{code} ({codebook[code]})": ga[code] for code in CMS_CODEBOOK_EXPECTED
        },
        "georgia_band_sum": parts_sum,
        "why_not_entry_tot": (
            f"{CMS_HEADLINE_NOT} = {ga[CMS_HEADLINE_NOT]:,} is a smaller universe "
            "(recent entrants; the codebook labels it only 'Total' and its "
            "entry-period bands, 'Before 1990' included, sum to it), not the "
            f"{headline:,} total population"
        ),
        "codebook_keys_without_csv_column": sorted(set(codebook) - set(df.columns)),
        "csv_columns_without_codebook_entry": sorted(
            set(df.columns) - set(codebook) - set(CMS_ID_COLUMNS)
        ),
        "nationwide_row_not_in_gold": (
            _to_int(national[CMS_HEADLINE][0]) if national.height == 1 else None
        ),
        "demographic_breakdowns": (
            "not in this table: sex, age, region and country of birth and years "
            "in the U.S. are served by the sibling topic "
            "undocumented_population_characteristics (same CSV; its 'all' row is "
            "this headline); race, liminal status and the socio-economic "
            "families remain unpublished"
        ),
    }
    logger.info(f"CMS data year {year}: Georgia {CMS_HEADLINE} = {headline:,}")
    return [_reading(CMS_LAYOUT, path, year, headline, path.name, CMS_HEADLINE)]


def _dhs_table(lines: list[str], table: str, path: Path) -> dict:
    """Locate one DHS table by heading and pull its State header + Georgia row."""
    starts = [i for i, line in enumerate(lines) if DHS_TABLES[table].match(line)]
    if len(starts) != 1:
        raise ValueError(f"{path.name}: expected one {table!r} heading, got {starts}")
    start = starts[0]
    end = next(
        (i for i in range(start + 1, len(lines)) if DHS_SECTION_END.match(lines[i])),
        None,
    )
    if end is None:
        raise ValueError(f"{path.name}: {table} has no closing 'Source:' line")
    section = lines[start + 1 : end]
    title = next(_clean(line) for line in section if _clean(line))
    if not re.search(r"States? of Residence", title):
        raise ValueError(f"{path.name}: {table} title is not a state table: {title!r}")
    headers = [
        (i, m) for i, line in enumerate(section) if (m := DHS_STATE_HEADER.match(line))
    ]
    if len(headers) != 1:
        raise ValueError(f"{path.name}: {table} needs one 'State' header row")
    h, header = headers[0]
    georgia = [m for line in section[h + 1 :] if (m := DHS_GEORGIA_ROW.match(line))]
    if len(georgia) != 1:
        raise ValueError(
            f"{path.name}: {table} needs one Georgia row, got {len(georgia)}"
        )
    columns = header.group("cols").split()
    values = georgia[0].group("vals").split()
    if len(columns) != len(values):
        raise ValueError(
            f"{path.name}: {table} {len(columns)} columns, {len(values)} values"
        )
    return {
        "title": title,
        "multiplier": 1_000 if "(in thousands)" in title else 1,
        "columns": columns,
        "values": values,
    }


def read_dhs(path: Path, lines: list[str], notes: dict) -> tuple[int, list[dict]]:
    """Every Georgia figure in one DHS edition's Table 3 and Appendix A2-1."""
    cover = " ".join(_clean(line) for line in lines[:60])
    m = DHS_COVERAGE.search(cover)
    if not m or DHS_SIGNATURE.lower() not in cover.lower():
        raise ValueError(f"{path.name}: not a DHS unauthorized-population report")
    edition = int(m.group(2))
    if edition not in DHS_EDITIONS:
        raise ValueError(
            f"{path.name}: DHS edition ending January {edition} is not in "
            "DHS_EDITIONS - document it (publication date, authors) first"
        )
    if DHS_EDITIONS[edition].published.lower() not in cover.lower():
        raise ValueError(
            f"{path.name}: cover does not show {DHS_EDITIONS[edition].published}"
        )
    readings, unavailable = [], []
    for table in DHS_TABLES:
        parsed = _dhs_table(lines, table, path)
        for column, token in zip(parsed["columns"], parsed["values"]):
            year = int(column[:4])
            if token == DHS_NOT_AVAILABLE:
                # `***` = "Estimates are not available": no row, never zero.
                unavailable.append({"table": table, "column": column})
                continue
            readings.append(
                _reading(
                    DHS_LAYOUT,
                    path,
                    year,
                    int(token.replace(",", "")) * parsed["multiplier"],
                    table,
                    column,
                    edition=edition,
                    appendix=table == DHS_APPENDIX,
                    revised="*" in column,
                )
            )
        logger.info(
            f"DHS edition {edition} {table}: Georgia {len(parsed['values'])} "
            f"columns {parsed['columns'][0]}..{parsed['columns'][-1]} "
            f"(x{parsed['multiplier']:,})"
        )
    appendix_years = {r["year"] for r in readings if r["appendix"]}
    if max(appendix_years) != edition:
        raise ValueError(
            f"{path.name}: appendix ends {max(appendix_years)}, not {edition}"
        )
    notes.setdefault("dhs_editions", {})[str(edition)] = {
        "file": path.name,
        "published": DHS_EDITIONS[edition].published,
        "authors": DHS_EDITIONS[edition].authors,
        "coverage": m.group(0),
        "georgia_not_available_cells": unavailable,
    }
    return edition, readings


# =============================================================================
# 7. transform_file(): classify, detect the layout, read
# =============================================================================


def transform_file(
    path: Path, manifest: TransformManifest, accounting: dict, notes: dict
) -> list[dict]:
    """Georgia readings from one bronze file ([] for files not read as data)."""
    suffix = path.suffix.lower()
    cms = CMS_FILE.match(path.name)
    if cms and cms["population"] in CMS_EXCLUDED_POPULATIONS:
        accounting[path.name] = {
            "role": "excluded_population",
            "reason": CMS_EXCLUDED_POPULATIONS[cms["population"]],
        }
        return []
    if cms and cms["ext"] == "json":
        accounting[path.name] = {
            "role": "codebook",
            "reason": "read with its CSV",
        }
        return []
    if suffix == ".html":
        accounting[path.name] = {
            "role": "documentation",
            "reason": "CMS methodology page; cited in limitations",
        }
        return []

    if suffix == ".xlsx":
        # Every sheet, headerless and all-string: both workbooks need more than
        # the first sheet and put their headers below row 0.
        sheets = xlsx_sheet_grids(path)
        if {MPI_STATES_SHEET, MPI_COUNTIES_SHEET} <= set(sheets):
            layout, readings = MPI_LAYOUT, read_mpi(path, sheets, manifest, notes)
        elif len(sheets) == 1 and _clean(
            next(iter(sheets.values()))[0][0]
        ).lower().startswith(PEW_TITLE.lower()):
            ((sheet, grid),) = sheets.items()
            layout, readings = PEW_LAYOUT, read_pew(path, sheet, grid, notes)
        else:
            raise ValueError(f"{path.name}: unrecognized workbook {list(sheets)}")
        # Whole sheets read all-string: raw == parsed by construction.
        manifest.record_file(
            path,
            max(r["year"] for r in readings),
            layout,
            sum(len(g) for g in sheets.values()),
            list(sheets),
        )
    elif cms and cms["population"] == CMS_UNDOCUMENTED and cms["ext"] == "csv":
        layout, readings = CMS_LAYOUT, read_cms(path, int(cms["year"]), manifest, notes)
    elif suffix == ".pdf":
        # Both DHS reports have a real text layer.
        lines = pdf_layout_lines(path)
        edition, readings = read_dhs(path, lines, notes)
        layout = DHS_LAYOUT
        manifest.record_file(path, edition, layout, len(lines), [])
    else:
        raise ValueError(f"{path.name}: no reader for this bronze file")

    years = sorted({r["year"] for r in readings})
    accounting[path.name] = {
        "role": "data",
        "layout": layout,
        "estimator": ESTIMATOR_BY_LAYOUT[layout],
        "georgia_readings": len(readings),
        "years": f"{years[0]}-{years[-1]}" if len(years) > 1 else str(years[0]),
    }
    return readings


# =============================================================================
# 8. The DHS tie-break and the parse assertion
# =============================================================================


def source_precedence(r: dict) -> int:
    """Newer edition > appendix over Table 3 > revised column (DHS only)."""
    if r["edition"] is None:
        return 0
    return r["edition"] * 100 + int(r["appendix"]) * 10 + int(r["revised"])


def _describe(r: dict) -> str:
    edition = DHS_EDITIONS[r["edition"]].published
    return (
        f"{edition} edition {r['source_table']} column {r['source_column']} "
        f"= {r['value']:,}"
    )


def _why_not_selected(r: dict, winner: dict) -> str:
    """Which precedence step put a DHS reading below the published one."""
    parts = []
    if r["edition"] != winner["edition"]:
        parts.append("older edition")
    if not r["appendix"]:
        parts.append("Table 3 cross-check")
    elif winner["revised"] and not r["revised"]:
        parts.append("unrevised column; the revised column is published")
    return ", ".join(parts)


def resolve_dhs(
    readings: list[dict], manifest: TransformManifest, notes: dict
) -> list[dict]:
    """Pick one DHS reading per year; record every other one.

    Also the Table 3 cross-check: each Table 3 value must equal its own
    edition's chosen appendix value for that year (revised column preferred).
    """
    by_year: dict[int, list[dict]] = defaultdict(list)
    for r in readings:
        r["source_precedence"] = source_precedence(r)
        by_year[r["year"]].append(r)

    mismatches = []
    for r in readings:
        if r["appendix"]:
            continue
        same_edition = [
            a
            for a in by_year[r["year"]]
            if a["appendix"] and a["edition"] == r["edition"]
        ]
        best = max(same_edition, key=source_precedence, default=None)
        if best is None or best["value"] != r["value"]:
            mismatches.append(f"{_describe(r)} vs {best and _describe(best)}")
    if mismatches:
        raise ValueError(
            "DHS Table 3 disagrees with its appendix:\n  " + "\n  ".join(mismatches)
        )

    selected, log, superseded = [], [], []
    for year in sorted(by_year):
        ranked = sorted(by_year[year], key=source_precedence, reverse=True)
        winner = ranked[0]
        if (
            len(ranked) > 1
            and source_precedence(ranked[1]) == winner["source_precedence"]
        ):
            raise ValueError(f"DHS {year}: two readings share the top precedence")
        selected.append(winner)
        log.append({"year": year, "role": "selected", "reading": _describe(winner)})
        for r in ranked[1:]:
            role = "confirms" if r["value"] == winner["value"] else "superseded"
            why = _why_not_selected(r, winner)
            reason = (
                f"dhs_ohss {year}: not published - {_describe(r)} "
                f"({why}; value {'equal' if role == 'confirms' else 'differs'}). "
                f"Published: {_describe(winner)}"
            )
            manifest.record_filtered(year=year, count=1, reason=reason)
            log.append(
                {"year": year, "role": role, "reading": _describe(r), "why": why}
            )
            if role == "superseded":
                superseded.append(
                    {
                        "year": year,
                        "superseded_value": r["value"],
                        "superseded_source": _describe(r),
                        "published_value": winner["value"],
                        "published_source": _describe(winner),
                        "why": why,
                    }
                )
    notes["dhs_readings"] = log
    notes["dhs_superseded_values"] = superseded
    for s in superseded:
        logger.info(
            f"DHS {s['year']}: {s['superseded_value']:,} superseded by "
            f"{s['published_value']:,} ({s['why']})"
        )
    return selected


def assert_expected(gold: pl.DataFrame) -> None:
    """Every gold cell must match EXPECTED_GEORGIA exactly, and vice versa."""
    got = {
        (r["estimator"], r["year"], r["county_fips"]): (
            r["estimated_population"],
            r["estimated_population_moe"],
        )
        for r in gold.iter_rows(named=True)
    }
    problems = [
        f"{key}: parsed {got.get(key)}, expected {want}"
        for key, want in EXPECTED_GEORGIA.items()
        if got.get(key) != want
    ]
    problems += [
        f"{key}: parsed {v} with no expected entry"
        for key, v in got.items()
        if key not in EXPECTED_GEORGIA
    ]
    if problems:
        raise ValueError("Expected-cell assertion failed:\n  " + "\n  ".join(problems))
    logger.info(f"All {len(got)} gold cells match EXPECTED_GEORGIA exactly")


# =============================================================================
# 9. Gold assembly
# =============================================================================


def build_gold(readings: list[dict], manifest: TransformManifest) -> pl.DataFrame:
    """Selected readings -> gold rows, guarded, deduped, geography-nulled."""
    # Layout -> estimator (strict: an unmapped layout is a bug), the metric
    # renames and the detail level (a county row is exactly one with a FIPS).
    df = pl.DataFrame(readings, infer_schema_length=None).with_columns(
        pl.col("layout").replace_strict(ESTIMATOR_BY_LAYOUT).alias("estimator"),
        pl.col("value").alias("estimated_population"),
        pl.col("moe").alias("estimated_population_moe"),
        pl.when(pl.col("county_fips").is_null())
        .then(pl.lit("state"))
        .otherwise(pl.lit("county"))
        .alias("detail_level"),
    )
    manifest.record_categorical(
        column="estimator",
        map_dict=ESTIMATOR_BY_LAYOUT,
        bronze_series=df["layout"],
        gold_series=df["estimator"],
    )
    combined = harmonize_columns(
        [df.select([*STANDARD_COLUMNS, "source_precedence"])],
        STANDARD_COLUMNS,
        TARGET_TYPES,
    )[0]

    # Guard, then dedup. Tie-break: highest source_precedence wins (newer DHS
    # edition > appendix > revised column) - the rule resolve_dhs already
    # applied explicitly, so this is a safety net and removes nothing.
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    before = combined.height
    combined = deduplicate_by_levels(
        combined, LEVEL_KEYS, sort_col="source_precedence"
    ).drop("source_precedence")
    if combined.height != before:
        raise ValueError(f"dedup removed {before - combined.height} rows; expected 0")
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # §4b: no masks - every value is a published count, asserted exactly.
    assert_expected(combined)
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        # Expected: the MOE exists only for Pew, so years carried by other
        # estimators alone (2020, 2024) or dominated by MPI rows (2023) and
        # Pew 1990 are mostly or wholly NULL. Documented in the contract.
        logger.warning(
            f"NULL-rate spikes (structural, MOE is Pew-only): {spikes.details}"
        )
    validate_output(
        combined,
        required_non_null=["year", "estimator", "estimated_population", "detail_level"],
        log_only=False,
    )
    return combined


# =============================================================================
# 10. Contract
# =============================================================================


def _years_text(years: list[int]) -> str:
    """'1990, 1995, 2005-2019, 2021-2023' from a sorted year list."""
    runs: list[list[int]] = []
    for y in sorted(years):
        if runs and y == runs[-1][-1] + 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    return ", ".join(
        f"{r[0]}-{r[-1]}" if len(r) > 2 else ", ".join(map(str, r)) for r in runs
    )


def _state_years_and_latest(
    gold: pl.DataFrame,
) -> tuple[dict[str, list[int]], dict[str, int]]:
    """Each estimator's published state years and its latest state figure."""
    state = gold.filter(pl.col("county_fips").is_null()).sort("year")
    years = {
        e: state.filter(pl.col("estimator") == e)["year"].to_list()
        for e in ESTIMATOR_VALUES
    }
    latest = {
        e: state.filter(pl.col("estimator") == e)["estimated_population"][-1]
        for e in ESTIMATOR_VALUES
    }
    return years, latest


# Pew's method eras (workbook Source line and notes; reference dates from Pew's
# Methodology A, 2025-08-21): the 1990 figure is from the decennial census
# (April 1), 1995-2003 from the Current Population Survey (March 1), 2005
# onward from the American Community Survey (July 1).
PEW_CPS_YEARS = (1995, 2003)
PEW_ACS_FIRST_YEAR = 2005


def _pew_eras_text(gold: pl.DataFrame) -> str:
    """Pew's method-era caution, with the CPS-era margins read from gold."""
    cps = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("estimator") == PEW)
        & pl.col("year").is_between(*PEW_CPS_YEARS)
    ).sort("year")
    moe = cps["estimated_population_moe"]
    est = cps["estimated_population"]
    spans_zero = [
        f"{y} ({v:,} plus or minus {m:,})"
        for y, v, m in cps.select(
            "year", "estimated_population", "estimated_population_moe"
        ).iter_rows()
        if m is not None and m >= v
    ]
    zero = (
        f"; the 90% interval includes zero for {', '.join(spans_zero)}"
        if spans_zero
        else ""
    )
    return (
        "Pew's series changes data source twice: 1990 comes from the decennial"
        " census (as of April 1),"
        f" {PEW_CPS_YEARS[0]}-{PEW_CPS_YEARS[1]} from the Current Population"
        f" Survey (March 1), and {PEW_ACS_FIRST_YEAR} onward from the American"
        " Community Survey (July 1). Pew describes its 1990-2023 estimates as"
        " internally consistent and comparable across years (Methodology A),"
        " but the reference date moves with the source and the CPS-era"
        " estimates are far less precise, so read a change across 1990-1995 or"
        " 2003-2005 with care. The CPS-era margins for Georgia are wide: plus or"
        f" minus {moe.min():,}-{moe.max():,} on estimates of {est.min():,}-"
        f"{est.max():,}{zero}."
    )


def _dhs_revisions_text(notes: dict) -> str:
    """'2010 460,000 -> 430,000 (was in: ...)' per superseded DHS value."""
    grouped: dict[tuple[int, int, int], list[str]] = defaultdict(list)
    for s in notes["dhs_superseded_values"]:
        key = (s["year"], s["superseded_value"], s["published_value"])
        grouped[key].append(s["superseded_source"].rsplit(" = ", 1)[0])
    return "; ".join(
        f"{year} {old:,} -> {new:,} (was in: {', '.join(sources)})"
        for (year, old, new), sources in sorted(grouped.items())
    )


def _mpi_counties_text(notes: dict) -> str:
    mpi = notes["mpi"]
    counties = ", ".join(
        f"{c['county'].removesuffix(', Georgia')} {c['estimate']:,}"
        for c in mpi["georgia_counties"]
    )
    return (
        f"County rows: only MPI publishes counties - {mpi['national_county_rows']}"
        " county or county-group estimates nationally (smallest 1,000), among"
        f" them ten single Georgia counties: {counties}. They sum to"
        f" {mpi['georgia_county_sum']:,},"
        f" {mpi['georgia_county_sum_share_of_state']:.0%} of MPI's Georgia figure"
        f" of {mpi['georgia_state']:,}. The other 149 Georgia counties are NOT"
        " PUBLISHED by MPI - not zero - and county rows exist only for estimator"
        " = mpi (mid-2023). MPI's state figure minus the ten counties is spread"
        " over those 149 counties and cannot be assigned to any one of them."
    )


def build_limitations(gold: pl.DataFrame, notes: dict) -> str:
    years, latest = _state_years_and_latest(gold)
    lo = min(latest, key=latest.get)
    hi = max(latest, key=latest.get)
    per_estimator = " ".join(
        f"{e} = {ESTIMATORS[e].publisher}: term '{ESTIMATORS[e].term}'; reference "
        f"date {ESTIMATORS[e].reference}; {ESTIMATORS[e].rounding}; years "
        f"{_years_text(years[e])}. Source: {ESTIMATORS[e].citation}."
        for e in [PEW, MPI, CMS, DHS]
    )
    return " ".join(
        [
            "These are four independent MODELED ESTIMATES of one quantity - the"
            " undocumented immigrant population living in Georgia - not counts of"
            " people. Each estimator uses its own method (residual or legal-status"
            " assignment over Census Bureau survey data), its own reference date"
            " and its own rounding, so ALWAYS filter to one estimator: never sum,"
            " average or chain values across estimators, and never read a change"
            " between two estimators' figures as a change in the population. The"
            f" latest Georgia figures range from {latest[lo]:,} ({lo}, {years[lo][-1]})"
            f" to {latest[hi]:,} ({hi}, {years[hi][-1]}):"
            + ", ".join(
                f" {e} {latest[e]:,} ({years[e][-1]})" for e in [PEW, MPI, CMS, DHS]
            )
            + ".",
            "year is each estimator's OWN reference year - neither a federal fiscal"
            " year nor an event year - and there is no month. The reference dates"
            " differ: DHS counts the population on January 1; Pew's figures are"
            " as of July 1 from 2005 (March 1 for 1995-2003, April 1 for 1990);"
            " MPI describes mid-2023; and CMS labels its release data year 2024."
            " DHS 2022 is January 1, 2022, 18 months before Pew's July 1, 2023"
            " figure and MPI's mid-2023 one.",
            "No cross-estimator grid is filled: a year an estimator did not publish"
            " has no row (Pew publishes no 2020 estimate, DHS none for January"
            " 2021, MPI and CMS one year each). A missing year is absent, not zero;"
            " never interpolate across it or borrow another estimator's value.",
            per_estimator,
            "Terms: Pew, MPI and DHS say 'unauthorized immigrant'; CMS says"
            " 'undocumented', the term used here. Definitions differ at the"
            " margins: MPI counts people holding a liminal status (DACA,"
            " humanitarian parole, TPS) and pending asylum applicants as"
            " unauthorized (workbook note); DHS counts TPS and DACA beneficiaries,"
            " people awaiting removal proceedings and parolees not yet admitted as"
            " unauthorized (report definitions); CMS's undocumented estimate"
            " contains the people it flags with a liminal status (DACA, TPS,"
            " parole, SIJS, U/T visa, pending asylum).",
            "Margin of error: only Pew publishes one (plus or minus, 90%"
            " confidence), in estimated_population_moe; it is NULL for MPI, CMS,"
            " DHS and Pew 1990. The other estimates are uncertain too, by amounts"
            " their publishers do not quantify here. Pew revised its 2022 estimate"
            " (American Community Survey supplemented for immigrants added to"
            " Census Bureau population estimates), so it differs from Pew's"
            " earlier publications.",
            _pew_eras_text(gold),
            "DHS revisions and series breaks: gold carries the April 2024"
            " edition's Appendix Table A2-1, which republishes 2000-2022 on three"
            " successive bases and prints each break year twice - the unrevised"
            " value continues the years before it, and the revised value (used"
            " here) starts the new basis: 2010* re-based to the 2010 Census,"
            " 2015** revised for DHS's updated methodology, and 2018** revised"
            " again for the April 2024 edition's update. Gold's DHS series"
            " therefore changes basis between 2009 and 2010, 2014 and 2015, and"
            " 2017 and 2018: a change across those years mixes population change"
            " with re-basing, so for a like-for-like change across a break"
            " compare against the unrevised value. Unrevised (superseded) values,"
            f" recorded in the transform manifest: {_dhs_revisions_text(notes)}."
            " Table 3 of each edition is read as a cross-check and agrees with"
            " its edition's appendix in every year.",
            _mpi_counties_text(notes),
            "Georgia only: the national figures (Pew U.S. total, MPI United"
            " States, CMS NATIONWIDE, DHS Total and 'All other states' / 'Other or"
            " Unknown') are used only as parse cross-checks, and other states are"
            " not included. Also not included: CMS's demographic breakdowns of"
            " its estimate and its separate liminal-status and"
            " naturalization-eligible populations;"
            " MPI's share-of-national columns; DHS's country-of-birth and"
            " age/sex tables. Every value is the estimator's own published"
            " aggregate; this platform applies no suppression or adjustment.",
        ]
    )


def contract_columns() -> list[dict]:
    per_estimator = "; ".join(
        f"{e} = {ESTIMATORS[e].publisher} (reference: {ESTIMATORS[e].reference}; "
        f"{ESTIMATORS[e].rounding})"
        for e in [PEW, MPI, CMS, DHS]
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2023,
            "description": (
                "The estimator's own reference year - not a federal fiscal year"
                " and not an event year. Pew: the survey year, as of July 1 from"
                " 2005 (March 1 for 1995-2003, April 1 for 1990); MPI:"
                " mid-2023; CMS: data year 2024 as labeled by CMS; DHS: January 1"
                " of the year. Years an estimator did not publish have no row."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13135",
            "description": (
                "5-digit county FIPS. NULL on the Georgia statewide rows (all four"
                " estimators). Set only on MPI's mid-2023 county rows, which cover"
                " the ten Georgia counties MPI publishes; the other 149 counties"
                " are not published by MPI (not zero), and no other estimator"
                " publishes counties."
            ),
        },
        {
            "name": "estimator",
            "type": "string",
            "nullable": False,
            "validValues": ESTIMATOR_VALUES,
            "example": PEW,
            "label": "Estimator",
            "short_description": (
                "Who produced the estimate (pew, mpi, cms, dhs_ohss); pick one -"
                " never sum across estimators."
            ),
            "description": (
                "The organization whose model produced the estimate. There is no"
                " 'all' total: the four are alternative estimates of the same"
                " population and must never be summed or averaged. "
                + per_estimator
                + "."
            ),
        },
        {
            "name": "estimated_population",
            "type": "int64",
            "nullable": False,
            "unit": "count",
            "key_metric": True,
            "example": 450000,
            "label": "Estimated Undocumented Population",
            "short_description": (
                "Modeled estimate of undocumented immigrants living in Georgia"
                " (or the county) at the estimator's reference date."
            ),
            "description": (
                "The estimator's published estimate of the undocumented"
                " (unauthorized) immigrant population resident in Georgia, or in"
                " the county on MPI county rows, at its reference date. A modeled"
                " stock, rounded by the estimator (Pew to 5,000-50,000 depending on"
                " size; MPI and CMS to 1,000; DHS to 10,000); values are persons."
                " Never NULL: a row exists only"
                " where the estimator published a figure."
            ),
        },
        {
            "name": "estimated_population_moe",
            "type": "int64",
            "unit": "count",
            "example": 30000,
            "label": "Margin of Error (90%)",
            "null_meaning": (
                "not published by this estimator: only Pew publishes a margin of"
                " error (MPI, CMS and DHS do not), and Pew publishes none for 1990"
            ),
            "description": (
                "Pew's margin of error for estimated_population, plus or minus,"
                " in persons, at 90% confidence (the estimate +/- this value is"
                " Pew's 90% interval). Pew rows from 1995 on only; NULL for every"
                " other estimator. Never the headline metric."
            ),
        },
    ]


def coverage_check() -> dict:
    """Authored SQL pinning the exact published cell set (no grid filling)."""
    values = ", ".join(
        f"('{e}', {y}, {'NULL' if f is None else repr(f)})"
        for (e, y, f) in sorted(
            EXPECTED_GEORGIA, key=lambda k: (k[0], k[1], k[2] or "")
        )
    )
    return {
        "name": "coverage_matches_publications",
        "description": (
            f"Exactly one row for each of the {len(EXPECTED_GEORGIA)} published"
            " (estimator, year, county) cells and no other row: a dropped"
            " publication, a duplicate, or a filled-in year an estimator did not"
            " publish (Pew 2020, DHS 2021, any cross-estimator grid) fails."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT e.estimator IS NULL AS extra, g.n FROM "
            f"(VALUES {values}) AS e(estimator, year, county_fips) FULL OUTER JOIN "
            "(SELECT estimator, year, county_fips, COUNT(*) AS n FROM {object} "
            "GROUP BY estimator, year, county_fips) AS g ON e.estimator = "
            "g.estimator AND e.year = g.year AND e.county_fips IS NOT DISTINCT "
            "FROM g.county_fips) WHERE extra OR n IS NULL OR n <> 1"
        ),
        "mustBe": 0,
    }


QUALITY_CHECKS: list[dict] = [
    {
        "name": "county_rows_only_mpi",
        "description": (
            "Structural: only MPI publishes county estimates, so every county"
            " row belongs to estimator = mpi."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL "
            f"AND estimator <> '{MPI}'"
        ),
        "mustBe": 0,
    },
    {
        "name": "moe_only_pew",
        "description": (
            "Co-null: only Pew publishes a margin of error, so "
            "estimated_population_moe is NULL for every other estimator."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE estimated_population_moe IS "
            f"NOT NULL AND estimator <> '{PEW}'"
        ),
        "mustBe": 0,
    },
    {
        "name": "pew_moe_published_from_1995",
        "description": (
            "Pew publishes a margin of error for every year from 1995 and none"
            " for 1990, so a Pew row from 1995 on with a NULL MOE, or a Pew"
            " 1990 row with a non-NULL MOE, is a misread MOE column."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE estimator = '{PEW}' "
            "AND ((year >= 1995 AND estimated_population_moe IS NULL) OR "
            "(year < 1995 AND estimated_population_moe IS NOT NULL))"
        ),
        "mustBe": 0,
    },
    {
        "name": "estimated_population_never_null",
        "description": (
            "A row exists only where the estimator published a Georgia figure;"
            " there is no suppression, so the key metric is never NULL."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE estimated_population IS NULL",
        "mustBe": 0,
    },
    {
        "name": "rounding_matches_estimator",
        "description": (
            "Each estimator's rounding grid: Pew estimates are multiples of"
            " 5,000, of 10,000 from 100,000 to 250,000, of 25,000 from 250,000"
            " and of 50,000 from 1,000,000 (true of every state value in the"
            " workbook); DHS values are multiples of 10,000; MPI and CMS values"
            " and Pew margins of error are multiples of 1,000. A value off the"
            " grid is a misread cell, not data."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            f"(estimator = '{PEW}' AND (estimated_population % 5000 <> 0 OR "
            "(estimated_population >= 100000 AND estimated_population < 250000 "
            "AND estimated_population % 10000 <> 0) OR "
            "(estimated_population >= 250000 AND estimated_population % 25000 "
            "<> 0) OR "
            "(estimated_population >= 1000000 AND estimated_population % 50000 "
            "<> 0))) OR "
            f"(estimator = '{DHS}' AND estimated_population % 10000 <> 0) OR "
            f"(estimator <> '{PEW}' AND estimated_population % 1000 <> 0) OR "
            "(estimated_population_moe IS NOT NULL AND "
            "estimated_population_moe % 1000 <> 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "mpi_counties_within_state_total",
        "description": (
            "MPI's county rows are a partial set of Georgia counties, so in"
            " every year with county rows an MPI state row must exist and the"
            " counties must sum to no more than it."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, "
            "MAX(CASE WHEN county_fips IS NULL THEN estimated_population END) AS st, "
            "SUM(CASE WHEN county_fips IS NOT NULL THEN estimated_population END) "
            "AS co "
            f"FROM {{object}} WHERE estimator = '{MPI}' GROUP BY year) "
            "WHERE co IS NOT NULL AND (st IS NULL OR co > st)"
        ),
        "mustBe": 0,
    },
    coverage_check(),
]


def emit_contract(gold: pl.DataFrame, notes: dict) -> None:
    years = gold["year"]
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="Undocumented Immigrant Population Estimates",
        summary=(
            "Four modeled estimates of Georgia's undocumented immigrant"
            " population (Pew, MPI, CMS, DHS), 1990-2024, plus ten Georgia"
            " counties from MPI."
        ),
        description=(
            "Modeled estimates of the undocumented (unauthorized) immigrant"
            " population living in Georgia from four independent estimators -"
            " Pew Research Center (1990-2023, with a 90% margin of error), the"
            " Migration Policy Institute (mid-2023, statewide and ten counties),"
            " the Center for Migration Studies of New York (data year 2024) and"
            " the DHS Office of Homeland Security Statistics (January 1 of 2000"
            " and 2005-2022 except 2021, revised series). One row per estimator"
            " and reference"
            " year; the estimator is always a filter, never summed."
        ),
        usage=(
            "Star-schema fact table. Always filter estimator (a required"
            " single-select: the four are alternative estimates of one quantity)."
            " State rows have county_fips NULL; county rows exist only for"
            " estimator = 'mpi' in 2023. Chart one estimator's rows as points in"
            " time and leave its unpublished years as gaps. Read directly with"
            " DuckDB over Parquet."
        ),
        columns=contract_columns(),
        source=(
            "Pew Research Center; Migration Policy Institute; Center for"
            " Migration Studies of New York; DHS Office of Homeland Security"
            " Statistics"
        ),
        source_url=SOURCE_URL,
        update_frequency="irregular",
        year_range=(int(years.min()), int(years.max())),
        limitations=build_limitations(gold, notes),
        # Every value is a published aggregate; nothing is withheld here.
        suppressed_to_null=False,
        zero_is_real=True,
        quality_checks=QUALITY_CHECKS,
        default_detail="states",
        non_additive=[
            {
                "column": "estimator",
                "reason": (
                    "The estimators give alternative estimates of the same population, "
                    "never parts of it, so adding (or averaging) them is meaningless."
                ),
            }
        ],
        search_aliases={
            "en": [
                "how many undocumented",
                "unauthorized immigrants",
                "undocumented migrants",
                "unauthorized population",
                "pew estimates",
                "MPI estimates",
                "DHS estimates",
            ],
            "es": [
                "cuántos indocumentados",
                "inmigrantes sin papeles",
                "migrantes indocumentados",
                "población indocumentada",
                "estimaciones de pew",
                "estimaciones del MPI",
                "estimaciones del DHS",
            ],
        },
    )


# =============================================================================
# 11. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    require_pdftotext()
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read every bronze file (documentation .md excluded); classify each.
    accounting: dict[str, dict] = {}
    notes: dict = {}
    readings: list[dict] = []
    for path in sorted(
        p for p in BRONZE_DIR.iterdir() if p.is_file() and p.suffix != ".md"
    ):
        readings.extend(transform_file(path, manifest, accounting, notes))
    for r in readings:
        r.setdefault("source_precedence", source_precedence(r))
    by_year = defaultdict(int)
    for r in readings:
        by_year[r["year"]] += 1
    for year, n in sorted(by_year.items()):
        manifest.record_bronze(year=year, count=n)

    # 2. The DHS tie-break (module docstring): one reading per year.
    dhs = [r for r in readings if r["layout"] == DHS_LAYOUT]
    selected = [r for r in readings if r["layout"] != DHS_LAYOUT]
    selected += resolve_dhs(dhs, manifest, notes)

    # 3-4. Gold shape, collision guard, dedup safety net, geography nulling,
    #      exact assertion against EXPECTED_GEORGIA.
    gold = build_gold(selected, manifest)

    # 5. Manifest, export.
    manifest.add_note("file_accounting", dict(sorted(accounting.items())))
    for key in sorted(notes):
        manifest.add_note(key, notes[key])
    manifest.add_note(
        "read_loss_by_format",
        "csv: read_bronze_file(return_loss=True); xlsx: whole sheets, "
        "all-string (_readers.xlsx_sheet_grids), raw == parsed; pdf: no row "
        "structure - completeness proven by EXPECTED_GEORGIA and the Table 3 x "
        "appendix cross-check",
    )
    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 6. Contract.
    emit_contract(gold, notes)

    # 7. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height} rows")


if __name__ == "__main__":
    main()
