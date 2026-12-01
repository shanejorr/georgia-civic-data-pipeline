"""Transform DHS OHSS new-LPR tables into a Georgia gold series.

Source: the DHS Office of Homeland Security Statistics (OHSS) counts of people
obtaining lawful permanent resident (LPR, "green card") status. Bronze holds 19
workbooks: 18 "New LPRs by State, County, Country of Birth, and Major Class of
Admission (Top 200 Counties)" tables, one per federal fiscal year FY2007-FY2024,
and the Yearbook of Immigration Statistics 2024 LPR workbook, of which two
sheets are read: `Table 4` (new LPRs by state, FY2015-FY2024) and
`LPRSuppTable 1` (state x region/country of birth, FY2024).

Measure family (data-cleaning-standards §2a): **ONE** (structure doc verdict
SINGLE TOPIC). Every table counts the same event, a person obtaining LPR
status, at county x country x class, state x year, or state x country grain.
Two `unit: count` columns carry that one count (the topic IS the headcount):
`num_new_lprs` is OHSS's published cells or exact sums of them, and
`num_new_lprs_estimated`, the KEY metric (Shane 2026-09-24), is the same
figure plus a platform estimate on each county all-country x all-class total,
which OHSS never publishes (see "County-total estimate" below). The estimate
is a same-event variant, not a second family. Neither has components.

Gold shape (topic guidance, Shane 2026-09-23)
---------------------------------------------
`year` (federal fiscal year, no `month`) x `county_fips` x `country_of_birth` x
`region_of_birth` x `class_of_admission`.

- **County rows** exist only for the Georgia counties in each year's top-200
  list (4-7 a year; the seven that ever appear are Chatham, Clayton, Cobb,
  DeKalb, Forsyth, Fulton and Gwinnett). A county missing from a year's list is
  "not among the 200 largest U.S. counties that year", not zero, so no row is
  ever emitted for it. `EXPECTED_GEORGIA_COUNTIES` pins the county-years.
  Within a published county-year, every country x class combination is
  emitted, a complete 29 x 17 = 493-row grid. OHSS lists only combinations with
  at least one admission (bronze-data-structure.md; the per-county row counts
  are of the same size in the D and rounded eras, and the rounded era's share
  of 0 cells, 67-68%, is close to the D era's share of 1-4 cells), so a
  combination it does not list had none. Its gold value is an exact 0.
- **State rows**: Table 4 for FY2015-FY2024 with `country_of_birth`,
  `region_of_birth` and `class_of_admission` all `all`, plus the FY2024 state x
  country rows from the COUNTRY block of `LPRSuppTable 1` and the FY2024 state x
  region rows from its REGION block (below). The state country split never
  comes from summing counties, because the county set is not representative.
  The Table 4 FY2024 total (35,100) is not re-derived from the country rows,
  which sum to 35,190 because of rounding. OHSS publishes no state class
  breakdown.
- **Categorical budget**: `country_of_birth` has 28 values + `all` = 29 and
  `class_of_admission` has 16 + `all` = 17. 29 x 17 = 493 <= ~3,000, so the full
  16-class detail is kept and no coarser `class_group` is needed.
  `region_of_birth` is state-only (county rows carry `all`), so the county grid
  is unchanged.

`region_of_birth` (contract 1.1.0; mirrors `naturalizations`)
-------------------------------------------------------------
The REGION block of `LPRSuppTable 1` is a second, coarser partition of the
same FY2024 state total (its 7 Georgia cells sum exactly to 35,100). The
served country vocabulary cannot rebuild it: `other` (7,290) spans every
region. It is served for symmetry with `naturalizations`, from the shared
`_countries.REGION_OF_BIRTH_MAP` (strict), with the same conventions: the two
axes are NEVER crossed (OHSS publishes no country x region cross), so a
country row carries `region_of_birth = 'all'` and a region row
`country_of_birth = 'all'`; region rows are state rows with class `all`
(OHSS publishes no region x class or county x region cell); every county row
and every earlier state row carries `region_of_birth = 'all'`. `unknown` is on
both axes and is the same OHSS `Unknown` row (50). OHSS's `North America`
holds Mexico, Central America and the Caribbean as well as Canada, so it is
not the ACS `northern_america`. No `dependent_filters` are declared, as in
`naturalizations`: each axis' `all` pin keeps the other axis queryable alone.

Categoricals
------------
- `country_of_birth` comes from the shared `dhs_ohss/_countries.py` vocabulary
  (imported unchanged; also used by `naturalizations`). It has 26 named
  countries plus `other` and `unknown`, and an unseen OHSS label stops the run.
  The effective per-label map is recorded on the manifest, so the `other`
  bucket is auditable.
- `region_of_birth` uses the shared `_countries.REGION_OF_BIRTH_MAP` (7 OHSS
  world regions, strict; the same enum as `naturalizations`).
- `class_of_admission` covers the 16 OHSS major classes, with whitespace
  collapsed before mapping: `Immediate Relatives -  Parents` has two spaces in
  every FY2007-FY2019 file. `CLASS_OF_ADMISSION_MAP` is strict.
- County names resolve to FIPS through the shared `add_county_fips`. An
  unresolved Georgia name stops the run.

Disclosure eras and how every county cell is valued
---------------------------------------------------
Each county workbook's era is detected from its own prose rows (title and
footnotes) and then confirmed from its content:

- C1 (FY2007-FY2019; "('D' signifies data withheld ...)" above the header) and
  C2 (FY2020-FY2022; "D Data withheld to limit disclosure." below the data):
  exact counts, with cells of 1-3 withheld as `D`. That is 61-65% of cells, and
  the smallest published value is 4. `D` becomes NULL through a
  `strict=False` cast, and any other non-numeric value is an error.
- C3 (FY2023-FY2024; "round table cells to the nearest 10"): every cell is
  rounded to the nearest 10 and there is no `D`. A published `0` means 0-4.

A gold county cell is the sum of the OHSS cells mapped into it. That is one
cell for a named country x class, and several for an `all` total or the
`other`/`unknown` buckets. `num_new_lprs` publishes it only when that sum is
exact (`num_new_lprs_estimated` copies every value these rules publish and
fills only the county `all` x `all` total, below):

1. no OHSS cell -> 0 (an exact zero, see above);
2. any constituent withheld (`D`) -> NULL. This covers a single `D` cell and
   every sum containing one, because the sum of the published cells would
   understate the count. As a result every FY2007-FY2022 county `all` x `all`
   total is NULL in `num_new_lprs`, as the guidance requires;
3. **two or more constituents, any of them a rounded 0 (C3) -> NULL.** This
   extends the guidance, which calls FY2023+ sums "exact to rounding". That
   premise does not hold at county grain: 62-83% of Georgia's FY2023-FY2024
   county cells are rounded 0s (`county_year_profile`), and most of those
   cells are 1-4 people. `rounding_bias_check` applies OHSS's FY2023 rounding rule to
   the exact FY2022 Georgia cells (the last withheld-era year) and records how
   far the summed rounded cells fall below the true county totals, which the
   `D` bounds pin. They fall short in every county. The same "never present
   the undercounted sum as the count" rule therefore applies. A single
   rounded cell, 0 included, is OHSS's own figure and is published as is;
4. otherwise -> the sum.

State rows are OHSS's own figures (Table 4) or single Supplemental Table 1
cells. The state `other` bucket sums about 140 rounded country cells. It is
published because at state grain only 17 of 167 Georgia cells are 0, and the
whole COUNTRY block reconciles to OHSS's total within 0.3%. The
`state_country_rows_reconcile` check bounds it.

Every NULL is tallied by year, reason and cell kind on the manifest
(`null_tally`). So are each county-year's listed, `D` and rounded-0 cells and
its published-cell sum (`county_year_profile`).

County-total estimate (`num_new_lprs_estimated`; Shane 2026-09-24)
-----------------------------------------------------------------
Under the rules above no county ever has an all-country x all-class total:
FY2007-FY2022 totals contain `D` cells, and FY2023-FY2024 totals are sums of
rounded cells that understate. OHSS publishes no county total anywhere else
(its profiles stop at state, CBSA and country). The key metric therefore
carries a platform estimate on exactly those rows (`add_estimate_column`):

- `num_new_lprs` non-NULL -> the same value (state rows, published county
  cells, exact county sums);
- county `all` x `all` -> the county-year estimate, rounded to an integer;
- anything else -> NULL. Withheld single cells and partial subtotals (one
  country x all classes, the buckets, all countries x one class) are never
  estimated: that would undercut OHSS's small-cell protection, and it is not
  validated.

Calibration (`calibrate`), on every Georgia county cell of the withheld eras
(C1+C2, FY2007-FY2022): the frequencies of the exact published values 4-20
are fitted by a quadratic in log(value) on the log scale
(`numpy.polyfit(log v, log count, 2)`), extrapolated to 1, 2 and 3, and
`mean_withheld` = sum v f(v) / sum f(v) over v = 1-3 (about 1.55). With nD
withheld cells and n4 exact 4s, E[true | rounded 0] = (mean_withheld nD +
4 n4) / (nD + n4) (about 1.81; a listed rounded 0 is 1-4). For r >= 10,
E[true | rounded r] is the mean of the exact withheld-era cells in
[r - 5, r + 4] (half-up rounding) when at least 20 exist, else r - 0.5
(about 7.85 for 10, 18.7 for 20, 29.1 for 30).

Estimate (`estimate_county_totals`): withheld era, the published cells +
mean_withheld x D; rounded era, the sum over the county-year's LISTED cells
of E[true | published value] (an unlisted combination is a true zero).

Hard-fail guards, all recorded on the manifest (`county_total_estimate`,
with the calibration, the E[true | r] table and every county-year's
published sum, `D` / rounded-0 counts, estimate and bounds):

- worst-case bounds: withheld era [published + D, published + 3D]; rounded
  era the sum over listed cells of [1, 4] for a 0 and [r - 5, r + 4]
  otherwise. Every estimate, before and after rounding, lies inside.
- leave-one-year-out (`leave_one_year_out`), re-run every time: for each
  withheld-era year from FY2015 (FY2015-FY2022), calibrate on the other
  withheld-era years, round the year's cells as OHSS does from FY2023 (half
  up to 10; a `D` -> 0), estimate each county total from those rounded
  cells, and compare with the year's best estimate (published +
  mean_withheld x D, same calibration). Every held-out estimate must fall in
  its [published + D, published + 3D] bracket and within 7% of the best
  estimate. Measured 2026-09-24: 46/46 inside, median absolute error 0.9%,
  max 5.1%, while the raw rounded sums ran 5.8%-28.6% low.
- the estimated county totals of a year stay at or below the Table 4 state
  total, and `EXPECTED_ESTIMATES` / `EXPECTED_COUNTY_SHARE_OF_STATE` pin the
  validated figures (FY2024 Gwinnett 7,576; the FY2023 and FY2024 counties at
  67.7% and 60.8% of the state total).

The estimate discloses nothing OHSS withholds: it fills only county totals,
from the county-year's count of `D` markers (public in OHSS's own file) and a
statewide calibration constant, and it never values a single withheld cell.

Parse assertions (every figure the structure doc publishes)
-----------------------------------------------------------
`EXPECTED_FILE_PROFILE` pins each county workbook's national data rows, state x
county combinations and `D` cells. `EXPECTED_GEORGIA_COUNTIES` pins each
Georgia county-year's published-cell sum and `D` count, which includes the six
FY2024 check values. The Table 4 Georgia and U.S. series, the Supplemental Table
1 Georgia totals, its country-row count, sum, zero cells and top-15 countries
are pinned too, as are the validated county-total estimates (above). A
mismatch stops the run. Read loss: each workbook sheet is
read whole (`pl.read_excel`, all-string), and its data-row count is reconciled
to the pinned profile through `manifest.record_read_loss`.

Dedup tie-break
---------------
No two bronze sources emit the same gold key: one county workbook per fiscal
year, Table 4 only for state totals, and Supplemental Table 1 only for state x
country and state x region rows (a region row carries country `all` and a
country row region `all`, so the two blocks never share a key). Its `Total`
rows are cross-checks, never emitted. If two sources
ever collided, the Yearbook's series of record wins:
`deduplicate_by_levels(..., sort_col="source_rank")` ranks Table 4 above
Supplemental Table 1. It runs after the collision guard as a safety net and
must remove nothing.

§4b: no masks. Every value is a non-negative published count. The NULLs above
are OHSS's withholding or sums that are not counts, not impossible values.

Disclosure: exempt by name in
`IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`. These are
OHSS-published aggregates, already withheld or rounded by DHS. The contract
says `suppressed_to_null=True` (a NULL is OHSS's withholding) and
`zero_is_real_until_year` = the last withheld-era year (FY2022, derived from
the detected eras): through it every published 0 is an exact county zero (an
unlisted combination; OHSS's smallest published cell is 4 and a `D` is NULL),
and from FY2023 a county or state 0 may be 0-4. State rows publish no 0 before
FY2023 (asserted, and a quality check).

Quality checks authored (§15b): the complete county grid; the exact
county-year set; the country and class partitions at county grain (a
published total equals its parts, and a NULL part forces a NULL total); state
rows carry class `all` only; Table 4's Georgia series pinned exactly; state
country rows reconcile to the state total within rounding; NULLs only where
the rules above allow; rounded-era values are multiples of 10; withheld-era
county values are never 1-3; and the published county leaf cells (named
country or bucket x a single class) of a year sum to no more than that year's
state total (the subset hierarchy). The bound is taken over the leaf cells,
not the county `all` totals, which are NULL in every year under rules 2-3.
Region of birth: never crossed with country; region rows are state rows with
class `all`; a year's state rows carry both breakdowns complete or neither;
the region rows reconcile to the state total within rounding; `unknown` is
equal on both axes; and no state 0 before FY2023 (the zero-semantics era).
For the estimate column: it equals `num_new_lprs` wherever that is non-NULL;
it is non-NULL on every state row and every county all x all row, and NULL
on every other row where `num_new_lprs` is NULL; a year's county all x all
estimates sum to no more than the state total; and a county-year's all x all
estimate is at least the sum of its published leaf cells.

Usage:
    uv run python -m src.etl.immigration.dhs_ohss.new_permanent_residents.transform
"""

from __future__ import annotations

import logging
import re
import statistics
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import fastexcel
import numpy as np
import polars as pl

from src.etl.immigration.dhs_ohss._countries import (
    ALL,
    COUNTRY_OF_BIRTH_VALUES,
    OTHER,
    REGION_OF_BIRTH_MAP,
    REGION_OF_BIRTH_PARTS,
    UNKNOWN,
    is_total_label,
    served_country_map,
)
from src.utils.crosswalks import add_county_fips
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    detect_era_by_columns,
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

TOPIC = "new_permanent_residents"
BRONZE_DIR = Path("data/bronze/immigration/dhs_ohss/new_permanent_residents")
GOLD_DIR = Path("data/gold/immigration/new_permanent_residents")
SOURCE_URL = (
    "https://ohss.dhs.gov/topics/immigration/lawful-permanent-residents/"
    "lpr-state-county-country-birth-and-major-class"
)
YEARBOOK_URL = "https://ohss.dhs.gov/topics/immigration/yearbook/2024"

GEORGIA = "Georgia"
WITHHELD = "D"

# County workbooks: the five bronze columns (all eras) -> working names. The
# header row is located by its `State of Residence` cell, never by position.
COUNTY_RENAMES: dict[str, str] = {
    "State of Residence": "state",
    "County of Residence": "county_name",
    "Country of Birth": "country_raw",
    "Major Class of Admission": "class_raw",
    "Admissions": "admissions",
}
COUNTY_LAYOUT = "top_200_counties"
LAYOUT_SIGNATURES: dict[str, list[str]] = {COUNTY_LAYOUT: list(COUNTY_RENAMES)}

# Disclosure era, detected from the sheet's prose rows (title + footnotes),
# most specific first; exactly one must match. C3 is the rounded era.
ERA_SIGNATURES: dict[str, str] = {
    "C3": "round table cells to the nearest 10",
    "C2": "d data withheld to limit disclosure",
    "C1": "'d' signifies data withheld to limit disclosure",
}
ROUNDED_ERAS = frozenset({"C3"})

# County-total estimate (`num_new_lprs_estimated`; module docstring).
ESTIMATE_COLUMN = "num_new_lprs_estimated"
ROUNDING_BASE = 10  # C3: every cell rounded to the nearest 10, half up
WITHHELD_VALUES = (1, 2, 3)  # what a C1/C2 `D` cell can hold
CALIBRATION_VALUES = tuple(range(4, 21))  # exact values the frequency fit uses
WINDOW_MIN_CELLS = 20  # fewer exact cells in a rounding window -> its midpoint
VALIDATION_FIRST_YEAR = 2015  # leave-one-year-out: withheld-era years from here
MAX_HELDOUT_ERROR = 0.07  # hard fail above this absolute held-out error
LIMITATIONS_LEAD_CHARS = 500  # Data Talk reads only this much of `limitations`
# The fiscal year in each county filename (`..._2007_Top...`, `..._fy2021...`)
# and title (`...: 2007`, `...: Fiscal Year 2019`); the two must agree.
FILENAME_YEAR = re.compile(r"(?:counties_|_fy)(\d{4})(?=[_.])")
TITLE_YEAR = re.compile(r":\s*(?:Fiscal Year\s+)?(\d{4})\s*$")

# Yearbook sheets, addressed by name.
TABLE4_SHEET = "Table 4"
TABLE4_HEADER = "State or territory of residence"
TABLE4_TITLE_YEARS = re.compile(r"FISCAL YEARS (\d{4}) TO (\d{4})")
TABLE4_NATIONAL = "Total"
SUPP_SHEET = "LPRSuppTable 1"
SUPP_HEADER = "Region and country of birth"
SUPP_TITLE_YEAR = re.compile(r"FISCAL YEAR (\d{4})\s*$")
SUPP_BLOCKS = ("REGION", "COUNTRY")

# =============================================================================
# 2. Normalization maps
# =============================================================================

# OHSS major class of admission (whitespace-collapsed) -> gold value, in OHSS's
# table order. `Other` is OHSS's residual (special immigrants incl. Afghan and
# Iraqi SIVs, cancellation of removal, parolees ...), not a class of its own.
CLASS_OF_ADMISSION_MAP: dict[str, str] = {
    "Immediate Relatives - Spouses": "immediate_relative_spouse",
    "Immediate Relatives - Parents": "immediate_relative_parent",
    "Immediate Relatives - Children": "immediate_relative_child",
    "Family Preference 1st": "family_preference_1st",
    "Family Preference 2nd": "family_preference_2nd",
    "Family Preference 3rd": "family_preference_3rd",
    "Family Preference 4th": "family_preference_4th",
    "Employment Preference 1st": "employment_preference_1st",
    "Employment Preference 2nd": "employment_preference_2nd",
    "Employment Preference 3rd Skilled": "employment_preference_3rd_skilled",
    "Employment Preference 3rd Unskilled": "employment_preference_3rd_unskilled",
    "Employment Preference 4th": "employment_preference_4th",
    "Employment Preference 5th": "employment_preference_5th",
    "Diversity Program": "diversity",
    "Refugee and Asylee Adjustments": "refugee_asylee_adjustment",
    "Other": "other",
}
CLASS_OF_ADMISSION_VALUES: list[str] = [ALL, *CLASS_OF_ADMISSION_MAP.values()]
COUNTRY_VALUES: list[str] = [ALL, *COUNTRY_OF_BIRTH_VALUES]
REGION_OF_BIRTH_VALUES: list[str] = [ALL, *REGION_OF_BIRTH_PARTS]
BUCKETS = frozenset({OTHER, UNKNOWN})
GRID_SIZE = len(COUNTRY_VALUES) * len(CLASS_OF_ADMISSION_VALUES)
CATEGORICAL_BUDGET = 3_000  # domain rule: product of (values + 1) <= ~3,000

# =============================================================================
# 3. Output schema
# =============================================================================

# Contract version: 1.1.0 added `region_of_birth` (a new categorical whose
# 'all' value carries every 1.0.0 row unchanged - additive).
CONTRACT_VERSION = "1.1.0"
METRIC_COLUMNS = ["num_new_lprs", ESTIMATE_COLUMN]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "country_of_birth",
    "region_of_birth",
    "class_of_admission",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "country_of_birth": pl.Utf8,
    "region_of_birth": pl.Utf8,
    "class_of_admission": pl.Utf8,
    "num_new_lprs": pl.Int64,
    ESTIMATE_COLUMN: pl.Int64,
    "detail_level": pl.Utf8,
    "source_rank": pl.Int8,
}
NATURAL_KEYS = [
    "year",
    "county_fips",
    "country_of_birth",
    "region_of_birth",
    "class_of_admission",
]
LEVEL_KEYS = {
    "county": NATURAL_KEYS,
    "state": ["year", "country_of_birth", "region_of_birth", "class_of_admission"],
}
# The county grid is country x class; county rows carry region_of_birth 'all'.
GRID_KEYS = ["year", "county_fips", "country_of_birth", "class_of_admission"]
# Dedup safety net: the Yearbook's series of record wins (see docstring).
SOURCE_RANK = {
    "county_workbook": 0,
    "supp_region_block": 1,
    "supp_table_1": 2,
    "table_4": 3,
}

# =============================================================================
# 4. Expected values (from bronze-data-structure.md; the parse assertion)
# =============================================================================

# FY -> (disclosure era, national data rows, state x county combos, D cells).
EXPECTED_FILE_PROFILE: dict[int, tuple[str, int, int, int]] = {
    2007: ("C1", 80_222, 200, 49_307),
    2008: ("C1", 81_701, 200, 50_306),
    2009: ("C1", 81_881, 200, 49_731),
    2010: ("C1", 80_292, 200, 49_732),
    2011: ("C1", 79_360, 200, 49_108),
    2012: ("C1", 77_324, 200, 47_829),
    2013: ("C1", 80_512, 200, 50_486),
    2014: ("C1", 79_332, 200, 49_444),
    2015: ("C1", 77_893, 200, 48_054),
    2016: ("C1", 82_103, 200, 49_918),
    2017: ("C1", 80_732, 199, 49_245),
    2018: ("C1", 79_514, 200, 48_933),
    2019: ("C1", 80_199, 200, 49_157),
    2020: ("C2", 70_183, 200, 45_125),
    2021: ("C2", 67_364, 200, 43_903),
    2022: ("C2", 82_458, 200, 51_523),
    2023: ("C3", 83_440, 200, 0),
    2024: ("C3", 78_785, 200, 0),
}
# FY -> Georgia county -> (sum of published cells, D cells). The FY2024 sums
# are the structure doc's check values.
EXPECTED_GEORGIA_COUNTIES: dict[int, dict[str, tuple[int, int]]] = {
    2007: {
        "Chatham": (708, 138),
        "Clayton": (688, 137),
        "Cobb": (2_659, 325),
        "DeKalb": (3_602, 317),
        "Fulton": (3_515, 353),
        "Gwinnett": (5_624, 335),
    },
    2008: {
        "Clayton": (753, 117),
        "Cobb": (2_729, 296),
        "DeKalb": (3_834, 359),
        "Fulton": (3_581, 372),
        "Gwinnett": (5_449, 354),
    },
    2009: {
        "Clayton": (727, 128),
        "Cobb": (2_822, 301),
        "DeKalb": (4_971, 336),
        "Fulton": (3_557, 367),
        "Gwinnett": (5_424, 334),
    },
    2010: {
        "Clayton": (552, 129),
        "Cobb": (2_297, 294),
        "DeKalb": (4_668, 323),
        "Fulton": (3_070, 400),
        "Gwinnett": (4_415, 307),
    },
    2011: {
        "Cobb": (2_375, 322),
        "DeKalb": (5_212, 346),
        "Fulton": (3_303, 387),
        "Gwinnett": (4_906, 329),
    },
    2012: {
        "Cobb": (2_189, 288),
        "DeKalb": (5_357, 305),
        "Fulton": (3_426, 394),
        "Gwinnett": (4_413, 354),
    },
    2013: {
        "Cobb": (2_265, 288),
        "DeKalb": (4_424, 329),
        "Fulton": (3_226, 374),
        "Gwinnett": (4_280, 347),
    },
    2014: {
        "Cobb": (2_234, 303),
        "DeKalb": (4_202, 337),
        "Fulton": (3_166, 369),
        "Gwinnett": (4_330, 302),
    },
    2015: {
        "Chatham": (570, 140),
        "Clayton": (570, 112),
        "Cobb": (2_218, 263),
        "DeKalb": (4_514, 320),
        "Fulton": (3_363, 389),
        "Gwinnett": (4_743, 316),
    },
    2016: {
        "Chatham": (707, 182),
        "Clayton": (756, 126),
        "Cobb": (2_404, 291),
        "DeKalb": (4_915, 316),
        "Fulton": (3_664, 391),
        "Gwinnett": (5_837, 336),
    },
    2017: {
        "Chatham": (669, 141),
        "Cobb": (2_045, 294),
        "DeKalb": (4_789, 329),
        "Fulton": (3_409, 386),
        "Gwinnett": (4_997, 324),
    },
    2018: {
        "Chatham": (958, 166),
        "Cobb": (2_099, 254),
        "DeKalb": (4_734, 304),
        "Fulton": (2_908, 367),
        "Gwinnett": (5_199, 360),
    },
    2019: {
        "Chatham": (1_386, 151),
        "Cobb": (2_306, 281),
        "DeKalb": (3_431, 330),
        "Fulton": (3_633, 348),
        "Gwinnett": (5_569, 316),
    },
    2020: {
        "Chatham": (784, 112),
        "Cobb": (1_542, 259),
        "DeKalb": (2_471, 293),
        "Forsyth": (453, 105),
        "Fulton": (2_472, 345),
        "Gwinnett": (3_569, 302),
    },
    2021: {
        "Chatham": (1_005, 132),
        "Clayton": (527, 86),
        "Cobb": (1_492, 264),
        "DeKalb": (1_801, 279),
        "Forsyth": (1_113, 129),
        "Fulton": (2_920, 298),
        "Gwinnett": (3_309, 287),
    },
    2022: {
        "Chatham": (1_257, 149),
        "Cobb": (1_978, 299),
        "DeKalb": (2_423, 307),
        "Forsyth": (1_955, 136),
        "Fulton": (3_985, 363),
        "Gwinnett": (5_015, 342),
    },
    2023: {
        "Chatham": (900, 0),
        "Cobb": (2_710, 0),
        "DeKalb": (3_150, 0),
        "Forsyth": (810, 0),
        "Fulton": (4_010, 0),
        "Gwinnett": (6_520, 0),
    },
    2024: {
        "Chatham": (860, 0),
        "Cobb": (2_820, 0),
        "DeKalb": (3_680, 0),
        "Forsyth": (870, 0),
        "Fulton": (4_060, 0),
        "Gwinnett": (7_280, 0),
    },
}
# Yearbook Table 4: Georgia and the national `Total` row, FY2015-FY2024.
EXPECTED_TABLE4_GEORGIA: dict[int, int] = {
    2015: 25_920,
    2016: 29_570,
    2017: 26_240,
    2018: 26_730,
    2019: 27_250,
    2020: 18_280,
    2021: 20_030,
    2022: 26_310,
    2023: 29_470,
    2024: 35_100,
}
EXPECTED_TABLE4_US: dict[int, int] = {
    2015: 1_051_030,
    2016: 1_183_510,
    2017: 1_127_170,
    2018: 1_096_610,
    2019: 1_031_770,
    2020: 707_360,
    2021: 740_000,
    2022: 1_018_350,
    2023: 1_172_910,
    2024: 1_364_090,
}
# LPRSuppTable 1, Georgia column (FY2024): both `Total` rows, the COUNTRY
# block's row count / sum / zero cells, and the doc's top 15 countries.
EXPECTED_SUPP = {
    "year": 2024,
    "total": 35_100,
    "country_rows": 167,
    "country_sum": 35_190,
    "zero_cells": 17,
}
# LPRSuppTable 1 REGION block, Georgia column (FY2024); sums to the total.
EXPECTED_SUPP_REGIONS: dict[str, int] = {
    "Africa": 5_360,
    "Asia": 12_120,
    "Europe": 1_390,
    "North America": 12_110,
    "Oceania": 90,
    "South America": 3_980,
    "Unknown": 50,
}
EXPECTED_SUPP_TOP15: dict[str, int] = {
    "Mexico": 4_540,
    "India": 2_900,
    "Vietnam": 2_180,
    "Jamaica": 2_060,
    "Cuba": 1_490,
    "Nigeria": 1_430,
    "China, People's Republic": 1_290,
    "Colombia": 1_200,
    "Afghanistan": 1_060,
    "Brazil": 1_060,
    "Dominican Republic": 870,
    "Korea, South": 870,
    "El Salvador": 860,
    "Venezuela": 730,
    "Ethiopia": 600,
}
# County-total estimates (rounded) computed 2026-09-24 and reproduced
# independently by the orchestrator within 2 (it measured FY2022 Gwinnett at
# ~5,545), +/- ESTIMATE_PIN_TOLERANCE; and the estimated county totals' share
# of the Table 4 state total (in FY2023-FY2024 the six counties below).
EXPECTED_ESTIMATES: dict[tuple[int, str], int] = {
    (2022, "Gwinnett"): 5_547,
    (2024, "Gwinnett"): 7_576,
    (2024, "Fulton"): 4_443,
    (2024, "DeKalb"): 4_014,
    (2024, "Cobb"): 3_157,
    (2024, "Forsyth"): 1_074,
}
ESTIMATE_PIN_TOLERANCE = 2
EXPECTED_COUNTY_SHARE_OF_STATE: dict[int, float] = {2023: 0.677, 2024: 0.608}

# =============================================================================
# 5. Small helpers
# =============================================================================


def _clean(cell: object) -> str:
    """Collapse whitespace (incl. no-break spaces) in a cell; '' for None."""
    return re.sub(r"[\s\xa0]+", " ", str(cell) if cell is not None else "").strip()


def _clean_expr(expr: pl.Expr) -> pl.Expr:
    """`_clean` as a native polars string expression."""
    return expr.str.replace_all(r"[\s\xa0]+", " ").str.strip_chars()


def read_sheet(path: Path, sheet: str | None = None) -> pl.DataFrame:
    """One sheet (the first, or `sheet` by name), headerless and all-string."""
    if sheet is None:
        return pl.read_excel(path, sheet_id=1, has_header=False, infer_schema_length=0)
    return pl.read_excel(
        path, sheet_name=sheet, has_header=False, infer_schema_length=0
    )


def header_index(grid: pl.DataFrame, label: str, path: Path) -> int:
    """Row index of the one row whose first cell is `label`."""
    first = grid.get_column(grid.columns[0]).to_list()
    hits = [i for i, v in enumerate(first) if _clean(v) == label]
    if len(hits) != 1:
        raise ValueError(f"{path.name}: expected one {label!r} header row, {hits}")
    return hits[0]


def fiscal_year_of(path: Path, title: str) -> int:
    """Fiscal year from the filename and the title row; the two must agree."""
    by_name = FILENAME_YEAR.search(path.name.lower())
    by_title = TITLE_YEAR.search(title)
    if not by_name or not by_title or by_name[1] != by_title[1]:
        raise ValueError(
            f"{path.name}: filename and title fiscal years disagree or are "
            f"missing ({by_name and by_name[1]} vs {by_title and by_title[1]})"
        )
    return int(by_name[1])


def detect_disclosure_era(path: Path, prose: list[str]) -> str:
    """C1 / C2 / C3 from the sheet's title and footnote text (one must match)."""
    text = " ".join(prose).lower()
    eras = [era for era, signature in ERA_SIGNATURES.items() if signature in text]
    if len(eras) != 1:
        raise ValueError(f"{path.name}: disclosure era signature {eras} in {prose}")
    return eras[0]


def class_of_admission_map(labels: list[str]) -> dict[str, str]:
    """Effective {raw label: gold value} for the observed labels (strict).

    Runs of whitespace are collapsed first (`Immediate Relatives -  Parents`,
    FY2007-FY2019), so every raw spelling is a key the manifest can audit.
    """
    unknown = [lab for lab in labels if _clean(lab) not in CLASS_OF_ADMISSION_MAP]
    if unknown:
        raise ValueError(f"Unmapped class-of-admission labels: {unknown}")
    return {lab: CLASS_OF_ADMISSION_MAP[_clean(lab)] for lab in labels}


# =============================================================================
# 6. County workbooks (one file at a time; Georgia kept, everything else logged)
# =============================================================================


def _parse_admissions(data: pl.DataFrame, era: str, path: Path) -> pl.DataFrame:
    """`Admissions` -> Int64 with D -> NULL; confirm the era from the content.

    Withheld eras (C1/C2) must carry `D` and a smallest published value of 4
    (cells of 1-3 are the `D` ones); the rounded era (C3) must carry no `D`
    and only multiples of 10. Anything non-numeric other than `D` stops the run.
    """
    raw = pl.col("admissions").str.strip_chars()
    parsed = data.with_columns(
        raw.cast(pl.Int64, strict=False).alias("value"),
        (raw == WITHHELD).alias("is_withheld"),
    )
    bad = parsed.filter(pl.col("value").is_null() & ~pl.col("is_withheld"))
    if bad.height:
        raise ValueError(f"{path.name}: non-numeric Admissions {bad.head(5)}")
    values = parsed["value"].drop_nulls()
    n_withheld = int(parsed["is_withheld"].sum())
    if era in ROUNDED_ERAS:
        consistent = n_withheld == 0 and (values % 10 == 0).all()
    else:
        consistent = n_withheld > 0 and values.min() == 4
    if not consistent:
        raise ValueError(
            f"{path.name}: content contradicts era {era} (D cells {n_withheld}, "
            f"min {values.min()}, all multiples of 10 {(values % 10 == 0).all()})"
        )
    # A rounded 0 stands for 0-4 people: sub-threshold, like a D (docstring).
    return parsed.with_columns(
        ((pl.col("value") == 0) & pl.lit(era in ROUNDED_ERAS)).alias("is_rounded_zero")
    )


def _check_file_profile(
    data: pl.DataFrame, year: int, era: str, path: Path, manifest: TransformManifest
) -> None:
    """National rows, state x county combos and D cells vs the structure doc."""
    exp_era, exp_rows, exp_combos, exp_d = EXPECTED_FILE_PROFILE[year]
    # Whole-sheet read: the pinned data-row count is the raw expectation.
    manifest.record_read_loss(year, path.name, exp_rows, data.height)
    got = (
        era,
        data.height,
        data.select("state", "county_name").unique().height,
        int(data["is_withheld"].sum()),
    )
    if got != (exp_era, exp_rows, exp_combos, exp_d):
        raise ValueError(
            f"{path.name}: (era, rows, combos, D) {got} != expected "
            f"{(exp_era, exp_rows, exp_combos, exp_d)}"
        )


def _keep_georgia(
    data: pl.DataFrame, year: int, path: Path, manifest: TransformManifest
) -> pl.DataFrame:
    """Georgia rows only; the dropped rows are logged and recorded by kind."""
    is_ga = pl.col("state") == GEORGIA
    dropped = data.filter(~is_ga)
    kinds = {
        "independent_city": int(dropped["county_name"].str.ends_with(" City").sum()),
        "unknown_state": int((dropped["state"] == "Unknown").sum()),
    }
    sample = dropped["state"].unique().sort().head(5).to_list()
    logger.info(
        f"FY{year}: dropped {dropped.height:,} non-Georgia rows "
        f"(e.g. {sample}; independent-city rows {kinds['independent_city']:,}, "
        f"'Unknown' state rows {kinds['unknown_state']:,})"
    )
    manifest.record_filtered(
        year,
        dropped.height,
        "non-Georgia rows (other states and territories, incl. "
        f"{kinds['independent_city']} independent-city and "
        f"{kinds['unknown_state']} 'Unknown'/'Unknown' rows)",
    )
    return data.filter(is_ga)


def read_county_file(
    path: Path, manifest: TransformManifest
) -> tuple[int, pl.DataFrame]:
    """Georgia's cells from one Top-200-counties workbook, era-tagged."""
    grid = read_sheet(path)
    h = header_index(grid, "State of Residence", path)
    body = grid.slice(h + 1)
    body.columns = [_clean(c) for c in grid.row(h)]
    # Rename coverage: all five bronze columns must be present by name.
    if detect_era_by_columns(body, LAYOUT_SIGNATURES) != COUNTY_LAYOUT:
        raise ValueError(
            f"{path.name}: header {body.columns} lacks {list(COUNTY_RENAMES)}"
        )
    body = body.select(list(COUNTY_RENAMES)).rename(COUNTY_RENAMES)
    # Data rows carry both a county and a country; the title, blank and
    # footnote rows (text in column A only) are the sheet's prose.
    is_data = pl.col("county_name").is_not_null() & pl.col("country_raw").is_not_null()
    prose = [
        _clean(v) for v in grid.get_column(grid.columns[0]).head(h).drop_nulls()
    ] + [_clean(v) for v in body.filter(~is_data)["state"].drop_nulls()]
    era = detect_disclosure_era(path, prose)
    year = fiscal_year_of(path, prose[0])
    data = _parse_admissions(
        body.filter(is_data).with_columns(
            pl.col("state", "county_name").str.strip_chars()
        ),
        era,
        path,
    )
    _check_file_profile(data, year, era, path, manifest)
    manifest.record_file(path, year, era, data.height, list(COUNTY_RENAMES))
    manifest.record_bronze(year, data.height)
    georgia = _keep_georgia(data, year, path, manifest)
    logger.info(
        f"FY{year} ({era}): {georgia.height:,} Georgia cells in "
        f"{georgia['county_name'].n_unique()} counties"
    )
    return year, georgia.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.lit(era).alias("era"),
        "county_name",
        "country_raw",
        "class_raw",
        "value",
        "is_withheld",
        "is_rounded_zero",
    )


def map_county_cells(cells: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Country, class and county-FIPS recodes (all strict), recorded."""
    country_map = served_country_map(cells["country_raw"].unique().sort())
    class_map = class_of_admission_map(cells["class_raw"].unique().sort().to_list())
    names = cells.select("county_name").unique()
    fips = add_county_fips(names, "county_name")
    unresolved = fips.filter(pl.col("county_fips").is_null())["county_name"]
    if unresolved.len():
        raise ValueError(f"Georgia county names not in the dimension: {unresolved}")
    mapped = cells.join(fips, on="county_name", how="left").with_columns(
        pl.col("country_raw")
        .replace_strict(country_map, return_dtype=pl.Utf8)
        .alias("country_of_birth"),
        pl.col("class_raw")
        .replace_strict(class_map, return_dtype=pl.Utf8)
        .alias("class_of_admission"),
    )
    manifest.record_categorical(
        "country_of_birth",
        country_map,
        mapped["country_raw"],
        mapped["country_of_birth"],
    )
    manifest.record_categorical(
        "class_of_admission",
        class_map,
        mapped["class_raw"],
        mapped["class_of_admission"],
    )
    manifest.record_categorical(
        "county_fips",
        dict(fips.iter_rows()),
        mapped["county_name"],
        mapped["county_fips"],
    )
    return mapped


def assert_county_profile(cells: pl.DataFrame) -> list[dict]:
    """Per county-year sums and D counts must equal EXPECTED_GEORGIA_COUNTIES."""
    profile = (
        cells.group_by("year", "era", "county_name", "county_fips")
        .agg(
            pl.len().alias("listed_cells"),
            pl.col("is_withheld").sum().alias("withheld_cells"),
            pl.col("is_rounded_zero").sum().alias("rounded_zero_cells"),
            pl.col("value").sum().alias("published_cell_sum"),
        )
        .sort("year", "county_name")
    )
    got = {
        (r["year"], r["county_name"]): (r["published_cell_sum"], r["withheld_cells"])
        for r in profile.iter_rows(named=True)
    }
    want = {
        (y, c): v
        for y, counties in EXPECTED_GEORGIA_COUNTIES.items()
        for c, v in counties.items()
    }
    if got != want:
        diff = sorted(
            f"{k}: parsed {got.get(k)}, expected {want.get(k)}"
            for k in set(got) | set(want)
            if got.get(k) != want.get(k)
        )
        raise ValueError(
            "Georgia county-year profile mismatch:\n  " + "\n  ".join(diff)
        )
    logger.info(f"All {len(got)} Georgia county-years match the structure doc")
    return profile.to_dicts()


# =============================================================================
# 7. County grid: rollups, buckets and the publish rule
# =============================================================================

_CELL_AGGS = [
    pl.col("value").sum().alias("published_sum"),
    pl.len().alias("n_cells"),
    pl.col("is_withheld").sum().alias("n_withheld"),
    pl.col("is_rounded_zero").sum().alias("n_rounded_zero"),
]


def aggregate_levels(cells: pl.DataFrame) -> pl.DataFrame:
    """Each gold cell's constituents: base cells plus the three `all` levels."""
    base = ["year", "county_fips"]
    levels = [
        (["country_of_birth", "class_of_admission"], {}),
        (["country_of_birth"], {"class_of_admission": ALL}),
        (["class_of_admission"], {"country_of_birth": ALL}),
        ([], {"country_of_birth": ALL, "class_of_admission": ALL}),
    ]
    frames = [
        cells.group_by(base + by)
        .agg(_CELL_AGGS)
        .with_columns(pl.lit(v).alias(k) for k, v in fixed.items())
        .select(*GRID_KEYS, "published_sum", "n_cells", "n_withheld", "n_rounded_zero")
        for by, fixed in levels
    ]
    return pl.concat(frames)


def build_county_grid(cells: pl.DataFrame) -> pl.DataFrame:
    """Complete 29 x 17 grid per published county-year, valued by the rule.

    Rule (module docstring): no OHSS cell -> 0; a withheld constituent -> NULL;
    two or more constituents including a rounded 0 -> NULL; else the sum.
    """
    county_years = cells.select("year", "era", "county_fips").unique()
    grid = county_years.join(
        pl.DataFrame({"country_of_birth": COUNTRY_VALUES}), how="cross"
    ).join(pl.DataFrame({"class_of_admission": CLASS_OF_ADMISSION_VALUES}), how="cross")
    levels = aggregate_levels(cells)
    orphans = levels.join(grid, on=GRID_KEYS, how="anti")
    if orphans.height:
        raise ValueError(f"Aggregated cells outside the grid: {orphans.head(5)}")
    null_reason = (
        pl.when((pl.col("n_withheld") > 0) & (pl.col("n_cells") == 1))
        .then(pl.lit("withheld_cell"))
        .when(pl.col("n_withheld") > 0)
        .then(pl.lit("sum_with_withheld_cell"))
        .when((pl.col("n_cells") >= 2) & (pl.col("n_rounded_zero") > 0))
        .then(pl.lit("sum_with_rounded_zero_cell"))
    )
    cell_kind = (
        pl.when(
            (pl.col("country_of_birth") == ALL) | (pl.col("class_of_admission") == ALL)
        )
        .then(pl.lit("all_total"))
        .when(pl.col("country_of_birth").is_in(list(BUCKETS)))
        .then(pl.lit("other_unknown_bucket"))
        .otherwise(pl.lit("named_country_x_class"))
    )
    # Unlisted combinations (no join partner) have no OHSS cell: exact 0.
    valued = (
        grid.join(levels, on=GRID_KEYS, how="left")
        .with_columns(
            pl.col("published_sum", "n_cells", "n_withheld", "n_rounded_zero")
            .fill_null(0)
            .cast(pl.Int64),
        )
        .with_columns(
            null_reason.alias("null_reason"),
            cell_kind.alias("cell_kind"),
            pl.when(null_reason.is_null())
            .then(pl.col("published_sum"))
            .alias("num_new_lprs"),
            pl.lit(ALL).alias("region_of_birth"),
            pl.lit("county").alias("detail_level"),
            pl.lit(SOURCE_RANK["county_workbook"], dtype=pl.Int8).alias("source_rank"),
        )
    )
    if valued.height != county_years.height * GRID_SIZE:
        raise ValueError(f"County grid has {valued.height} rows, not a full grid")
    return valued


def county_top_country(cells: pl.DataFrame) -> dict:
    """The latest county year's leading country by published cells (limitations)."""
    year = cells["year"].max()
    latest = cells.filter(pl.col("year") == year)
    top = (
        latest.group_by("country_raw")
        .agg(pl.col("value").sum())
        .sort("value", descending=True)
        .row(0)
    )
    return {
        "year": int(year),
        "counties": latest["county_name"].n_unique(),
        "published_cell_sum": int(latest["value"].sum()),
        "top_country": list(top),
    }


def null_tally(grid: pl.DataFrame) -> list[dict]:
    """NULLed county cells by year, era, reason and cell kind (manifest)."""
    return (
        grid.filter(pl.col("null_reason").is_not_null())
        .group_by("year", "era", "null_reason", "cell_kind")
        .agg(pl.len().alias("cells"))
        .sort("year", "null_reason", "cell_kind")
        .to_dicts()
    )


def rounding_bias_check(cells: pl.DataFrame) -> dict:
    """Apply the FY2023 rounding rule to the last withheld-era year's cells.

    The exact cells plus the D bounds (1-3 each) pin each county's true total
    to [published + D, published + 3D]; rounding every cell to the nearest 10
    (a D, 1-3, rounds to 0) gives what the rounded era's sum would show. This
    is the evidence for rule 3 of the publish rule.
    """
    year = cells.filter(~pl.col("era").is_in(list(ROUNDED_ERAS)))["year"].max()
    rows = (
        cells.filter(pl.col("year") == year)
        .group_by("county_name")
        .agg(
            pl.col("value").sum().alias("published"),
            pl.col("is_withheld").sum().alias("withheld"),
            ohss_round(pl.col("value")).sum().alias("rounded_sum"),
        )
        .with_columns(
            (pl.col("published") + pl.col("withheld")).alias("true_min"),
            (pl.col("published") + 3 * pl.col("withheld")).alias("true_max"),
        )
        .with_columns(
            (pl.col("rounded_sum") / pl.col("true_max") - 1).round(3).alias("gap_max"),
            (pl.col("rounded_sum") / pl.col("true_min") - 1).round(3).alias("gap_min"),
        )
        .sort("county_name")
    )
    if not (rows["rounded_sum"] < rows["true_min"]).all():
        # The publish rule's rule 3 (and the limitations text) rest on this.
        raise ValueError(f"Rounded sums no longer understate every county: {rows}")
    return {
        "year": int(year),
        "rule": "round every cell to the nearest 10 (half up); D (1-3) -> 0",
        "counties": rows.to_dicts(),
        "rounded_sum_below_true_min_in_every_county": True,
        "shortfall_range": [
            float(-rows["gap_min"].max()),
            float(-rows["gap_max"].min()),
        ],
    }


# =============================================================================
# 8. County-total estimate (`num_new_lprs_estimated`; module docstring)
# =============================================================================

COUNTY_YEAR_KEYS = ["year", "era", "county_fips", "county_name"]


def ohss_round(expr: pl.Expr) -> pl.Expr:
    """OHSS's FY2023+ disclosure rounding: nearest 10, half up; a `D` -> 0."""
    half = ROUNDING_BASE // 2
    return (expr.fill_null(0) + half) // ROUNDING_BASE * ROUNDING_BASE


def rounding_window(r: int) -> tuple[int, int]:
    """The true counts a LISTED cell published as `r` can hold (half up).

    OHSS lists only combinations with at least one admission, so a listed 0
    is 1-4; any other r is r - 5 to r + 4.
    """
    if r < 0 or r % ROUNDING_BASE:
        raise ValueError(f"{r} is not a value rounded to the nearest {ROUNDING_BASE}")
    half = ROUNDING_BASE // 2
    return (1, half - 1) if r == 0 else (r - half, r + half - 1)


@dataclass(frozen=True)
class Calibration:
    """Expected true size of a withheld (`D`) or rounded county cell.

    Built by `calibrate` from withheld-era cells: `exact` is the sorted array
    of exact published values (all >= 4) and `n_withheld` the `D` count.
    """

    exact: np.ndarray
    n_withheld: int
    log_quadratic: tuple[float, float, float]
    fitted_withheld_frequency: dict[int, float]
    mean_withheld: float

    def window_cells(self, r: int) -> np.ndarray:
        """The exact calibration cells a listed cell published as `r` spans."""
        lo, hi = rounding_window(r)
        return self.exact[
            np.searchsorted(self.exact, lo) : np.searchsorted(
                self.exact, hi, side="right"
            )
        ]

    def expectation(self, r: int) -> tuple[float, str, int]:
        """(E[true | listed cell published as r], basis, supporting cells).

        r = 0: the `D` cells (1-3, at `mean_withheld`) pooled with the exact 4s,
        (mean_withheld nD + 4 n4) / (nD + n4). r >= 10: the mean of the exact
        cells in the rounding window when there are at least WINDOW_MIN_CELLS
        of them, else the window midpoint (r - 0.5).
        """
        cells = self.window_cells(r)
        if r == 0:
            n = self.n_withheld + cells.size
            return (
                (self.mean_withheld * self.n_withheld + float(cells.sum())) / n,
                "withheld_mean_pooled_with_exact_4s",
                n,
            )
        if cells.size >= WINDOW_MIN_CELLS:
            return float(cells.mean()), "window_mean", int(cells.size)
        lo, hi = rounding_window(r)
        return (lo + hi) / 2, "window_midpoint", int(cells.size)

    def expected_true(self, r: int) -> float:
        return self.expectation(r)[0]


def calibrate(cells: pl.DataFrame) -> Calibration:
    """Fit the cell-size calibration on withheld-era cells (module docstring).

    `cells` carries `value` (NULL for a `D`) and `is_withheld`. The
    frequencies of the exact values 4-20 are fitted by a quadratic in
    log(value) on the log scale and extrapolated to 1, 2 and 3;
    `mean_withheld` is the mean of 1-3 under those fitted frequencies.
    """
    exact = np.sort(cells.filter(~pl.col("is_withheld"))["value"].to_numpy())
    values = np.array(CALIBRATION_VALUES)
    counts = np.array([np.count_nonzero(exact == v) for v in values])
    if not exact.size or exact.min() < values.min() or (counts == 0).any():
        raise ValueError(
            f"Calibration needs exact cells >= {values.min()} with every value "
            f"{values.min()}-{values.max()} present; counts {counts.tolist()}"
        )
    coef = np.polyfit(np.log(values), np.log(counts), 2)
    withheld = np.array(WITHHELD_VALUES)
    freq = np.exp(np.polyval(coef, np.log(withheld)))
    return Calibration(
        exact=exact,
        n_withheld=int(cells["is_withheld"].sum()),
        log_quadratic=tuple(float(c) for c in coef),
        fitted_withheld_frequency={int(v): float(f) for v, f in zip(withheld, freq)},
        mean_withheld=float((withheld * freq).sum() / freq.sum()),
    )


def cell_expectations(cells: pl.DataFrame, cal: Calibration) -> pl.DataFrame:
    """Each listed cell's expected true value and worst-case bounds.

    `cells` carries `value`, `is_withheld` and `is_rounded`. An exact cell is
    itself; a `D` is `mean_withheld` within [1, 3]; a rounded cell r is
    E[true | r] within `rounding_window(r)`.
    """
    if cells.filter(pl.col("is_rounded") & pl.col("is_withheld")).height:
        raise ValueError("A cell cannot be both rounded and withheld")
    rounded = cells.filter(pl.col("is_rounded"))["value"].unique().to_list()
    windows = {r: rounding_window(r) for r in rounded}

    def by_rounded_value(mapping: dict[int, float]) -> pl.Expr:
        return pl.col("value").replace_strict(
            mapping, default=None, return_dtype=pl.Float64
        )

    def valued(rounded_expr: pl.Expr, withheld: float) -> pl.Expr:
        return (
            pl.when(pl.col("is_rounded"))
            .then(rounded_expr)
            .when(pl.col("is_withheld"))
            .then(pl.lit(withheld))
            .otherwise(pl.col("value").cast(pl.Float64))
        )

    return cells.with_columns(
        valued(
            by_rounded_value({r: cal.expected_true(r) for r in rounded}),
            cal.mean_withheld,
        ).alias("expected"),
        valued(
            by_rounded_value({r: float(w[0]) for r, w in windows.items()}),
            float(min(WITHHELD_VALUES)),
        ).alias("lower"),
        valued(
            by_rounded_value({r: float(w[1]) for r, w in windows.items()}),
            float(max(WITHHELD_VALUES)),
        ).alias("upper"),
    )


def estimate_county_totals(cells: pl.DataFrame, cal: Calibration) -> pl.DataFrame:
    """Per county-year: published sum, `D` / rounded-0 counts, estimate, bounds.

    The estimate is the sum of the listed cells' expected values: published +
    mean_withheld x D in the withheld era, the sum of E[true | r] in the
    rounded era. The bounds sum the cells' worst cases the same way.
    """
    return (
        cell_expectations(cells, cal)
        .group_by(COUNTY_YEAR_KEYS)
        .agg(
            pl.len().alias("listed_cells"),
            pl.col("value").sum().alias("published_cell_sum"),
            pl.col("is_withheld").sum().cast(pl.Int64).alias("withheld_cells"),
            (pl.col("is_rounded") & (pl.col("value") == 0))
            .sum()
            .cast(pl.Int64)
            .alias("rounded_zero_cells"),
            pl.col("expected").sum().alias("estimate"),
            pl.col("lower").sum().cast(pl.Int64).alias("lower_bound"),
            pl.col("upper").sum().cast(pl.Int64).alias("upper_bound"),
        )
        .sort("year", "county_fips")
    )


def assert_within_bounds(estimates: pl.DataFrame, column: str, what: str) -> None:
    """Hard fail when any estimate leaves its worst-case bounds."""
    outside = estimates.filter(
        ~pl.col(column).is_between(pl.col("lower_bound"), pl.col("upper_bound"))
    )
    if outside.height:
        raise ValueError(f"{what}: {column} outside its worst-case bounds:\n{outside}")


def leave_one_year_out(cells: pl.DataFrame) -> dict:
    """Validate the rounded-era estimator on held-out withheld-era years.

    For each withheld-era year Y from VALIDATION_FIRST_YEAR: calibrate on the
    other withheld-era years, round Y's cells as OHSS does from FY2023 (half
    up to the nearest 10, a `D` -> 0), estimate each county total from those
    rounded cells, and compare it with Y's best estimate from the exact cells
    (published + mean_withheld x D, same calibration) and with the
    [published + D, published + 3D] bracket. Hard fails when a held-out
    estimate leaves its bracket or errs by more than MAX_HELDOUT_ERROR.
    """
    withheld_era = cells.filter(~pl.col("era").is_in(list(ROUNDED_ERAS)))
    years = sorted(
        y for y in withheld_era["year"].unique().to_list() if y >= VALIDATION_FIRST_YEAR
    )
    frames, calibrations = [], []
    for year in years:
        cal = calibrate(withheld_era.filter(pl.col("year") != year))
        held = withheld_era.filter(pl.col("year") == year)
        best = estimate_county_totals(
            held.with_columns(pl.lit(False).alias("is_rounded")), cal
        )
        simulated = estimate_county_totals(
            held.with_columns(
                ohss_round(pl.col("value")).alias("value"),
                pl.lit(False).alias("is_withheld"),
                pl.lit(True).alias("is_rounded"),
            ),
            cal,
        )
        frames.append(
            best.select(
                *COUNTY_YEAR_KEYS,
                "published_cell_sum",
                "withheld_cells",
                pl.col("estimate").alias("best_estimate"),
                "lower_bound",
                "upper_bound",
            ).join(
                simulated.select(
                    *COUNTY_YEAR_KEYS,
                    pl.col("published_cell_sum").alias("rounded_cell_sum"),
                    pl.col("estimate").alias("heldout_estimate"),
                ),
                on=COUNTY_YEAR_KEYS,
            )
        )
        calibrations.append(
            {
                "year": year,
                "mean_withheld": round(cal.mean_withheld, 6),
                "expected_true_rounded_0": round(cal.expected_true(0), 6),
                "expected_true_rounded_10": round(cal.expected_true(10), 6),
            }
        )
    table = pl.concat(frames).with_columns(
        (pl.col("heldout_estimate") / pl.col("best_estimate") - 1).alias("error"),
        (pl.col("rounded_cell_sum") / pl.col("best_estimate") - 1).alias(
            "rounded_sum_error"
        ),
        pl.col("heldout_estimate")
        .is_between(pl.col("lower_bound"), pl.col("upper_bound"))
        .alias("inside_bracket"),
    )
    abs_error = table["error"].abs()
    result = {
        "rule": (
            "for each withheld-era year from FY"
            f"{VALIDATION_FIRST_YEAR}: calibrate on the other withheld-era"
            " years; round the year's cells half up to the nearest 10 (a D"
            " -> 0); estimate each county total from the rounded cells;"
            " compare with published + mean_withheld x D (same calibration)"
            " and with the [published + D, published + 3D] bracket"
        ),
        "years": years,
        "county_years": table.height,
        "inside_bracket": int(table["inside_bracket"].sum()),
        "median_abs_error": round(float(abs_error.median()), 6),
        "max_abs_error": round(float(abs_error.max()), 6),
        "max_abs_error_allowed": MAX_HELDOUT_ERROR,
        "rounded_sum_error_range": [
            round(float(table["rounded_sum_error"].min()), 6),
            round(float(table["rounded_sum_error"].max()), 6),
        ],
        "calibration_by_heldout_year": calibrations,
        "county_years_table": table.with_columns(
            pl.col("best_estimate", "heldout_estimate").round(2),
            pl.col("error", "rounded_sum_error").round(5),
        ).to_dicts(),
    }
    if not table["inside_bracket"].all() or result["max_abs_error"] > (
        MAX_HELDOUT_ERROR
    ):
        bad = table.filter(
            ~pl.col("inside_bracket") | (pl.col("error").abs() > MAX_HELDOUT_ERROR)
        )
        raise ValueError(f"Leave-one-year-out validation failed:\n{bad}")
    logger.info(
        f"Leave-one-year-out: {result['inside_bracket']}/{table.height} held-out"
        f" county totals inside their bracket, median |error|"
        f" {result['median_abs_error']:.1%}, max {result['max_abs_error']:.1%}"
    )
    return result


def expected_true_table(cal: Calibration, rounded_values: list[int]) -> list[dict]:
    """E[true | r] for each published rounded value, with its cell counts."""
    rows = []
    for r, n in sorted(Counter(rounded_values).items()):
        value, basis, support = cal.expectation(r)
        rows.append(
            {
                "rounded_value": r,
                "true_range": list(rounding_window(r)),
                "expected_true": round(value, 6),
                "basis": basis,
                "calibration_cells": support,
                "rounded_era_cells": n,
            }
        )
    return rows


def _estimates_vs_state(estimates: pl.DataFrame, state: pl.DataFrame) -> list[dict]:
    """Per year with a state total: the estimated county totals' sum and share."""
    totals = state.filter(
        (pl.col("country_of_birth") == ALL)
        & (pl.col("region_of_birth") == ALL)
        & (pl.col("class_of_admission") == ALL)
    ).select(pl.col("year").cast(pl.Int32), pl.col("num_new_lprs").alias("state"))
    rows = (
        estimates.group_by("year")
        .agg(
            pl.len().alias("counties"),
            pl.col(ESTIMATE_COLUMN).sum().alias("county_estimates_sum"),
        )
        .join(totals, on="year")
        .with_columns(
            (pl.col("county_estimates_sum") / pl.col("state")).round(4).alias("share")
        )
        .sort("year")
    )
    over = rows.filter(pl.col("county_estimates_sum") > pl.col("state"))
    if over.height:
        raise ValueError(f"Estimated county totals exceed the state total:\n{over}")
    return rows.to_dicts()


def _assert_pinned_estimates(estimates: pl.DataFrame, vs_state: list[dict]) -> None:
    """The validated estimates and shares (EXPECTED_ESTIMATES) must hold."""
    got = {
        (r["year"], r["county_name"]): r[ESTIMATE_COLUMN]
        for r in estimates.iter_rows(named=True)
    }
    shares = {r["year"]: r["share"] for r in vs_state}
    off = [
        f"{k}: {got.get(k)} vs {v:,}"
        for k, v in EXPECTED_ESTIMATES.items()
        if got.get(k) is None or abs(got[k] - v) > ESTIMATE_PIN_TOLERANCE
    ] + [
        f"FY{y} share {shares.get(y)} vs {v}"
        for y, v in EXPECTED_COUNTY_SHARE_OF_STATE.items()
        if shares.get(y) is None or round(shares[y], 3) != v
    ]
    if off:
        raise ValueError("County-total estimates moved: " + "; ".join(off))


def county_total_estimates(
    cells: pl.DataFrame, state: pl.DataFrame
) -> tuple[pl.DataFrame, dict]:
    """Calibrate, estimate every county-year total, and run every guard.

    Returns the per county-year table (with the rounded ESTIMATE_COLUMN) and
    the manifest note: the calibration, the E[true | r] table, every
    county-year's estimate and bounds, the leave-one-year-out table and the
    comparison with the state totals.
    """
    rounded = pl.col("era").is_in(list(ROUNDED_ERAS))
    cal = calibrate(cells.filter(~rounded))
    estimates = estimate_county_totals(
        cells.with_columns(rounded.alias("is_rounded")), cal
    ).with_columns(
        pl.col("estimate")
        .round(0, mode="half_away_from_zero")
        .cast(pl.Int64)
        .alias(ESTIMATE_COLUMN)
    )
    for column in ("estimate", ESTIMATE_COLUMN):
        assert_within_bounds(estimates, column, "county-year estimates")
    validation = leave_one_year_out(cells)
    vs_state = _estimates_vs_state(estimates, state)
    _assert_pinned_estimates(estimates, vs_state)
    exact = cal.exact
    note = {
        "column": ESTIMATE_COLUMN,
        "applies_to": (
            "county rows with country_of_birth = 'all' and class_of_admission"
            " = 'all' only; every other non-NULL value is num_new_lprs"
        ),
        "calibration": {
            "cells": "every Georgia county cell of the withheld eras (C1+C2)",
            "years": sorted(cells.filter(~rounded)["year"].unique().to_list()),
            "exact_cells": int(exact.size),
            "withheld_cells_nD": cal.n_withheld,
            "exact_4_cells_n4": int(np.count_nonzero(exact == 4)),
            "frequency_of_exact_value": {
                str(v): int(np.count_nonzero(exact == v)) for v in CALIBRATION_VALUES
            },
            "log_frequency_quadratic_in_log_value": list(cal.log_quadratic),
            "fitted_frequency": {
                str(v): round(f, 2) for v, f in cal.fitted_withheld_frequency.items()
            },
            "mean_withheld": round(cal.mean_withheld, 6),
            "expected_true_rounded_0": round(cal.expected_true(0), 6),
            "window_min_cells": WINDOW_MIN_CELLS,
        },
        "rounded_era_years": sorted(cells.filter(rounded)["year"].unique().to_list()),
        "expected_true_by_rounded_value": expected_true_table(
            cal, cells.filter(rounded)["value"].to_list()
        ),
        "county_years": estimates.with_columns(pl.col("estimate").round(3)).to_dicts(),
        "bounds_check": {
            "rule": (
                "withheld era [published + D, published + 3D]; rounded era the"
                " sum over listed cells of [1, 4] for a 0, [r - 5, r + 4] else"
            ),
            "county_years": estimates.height,
            "all_inside": True,
        },
        "leave_one_year_out": validation,
        "county_estimates_vs_state_total": vs_state,
        "pinned_estimates_tolerance": ESTIMATE_PIN_TOLERANCE,
    }
    logger.info(
        f"County-total estimates: mean_withheld {cal.mean_withheld:.4f},"
        f" E[true|0] {cal.expected_true(0):.4f}, {estimates.height} county-years"
        " inside their bounds"
    )
    return estimates, note


def add_estimate_column(frame: pl.DataFrame, estimates: pl.DataFrame) -> pl.DataFrame:
    """ESTIMATE_COLUMN: the published figure, or the county-year estimate.

    num_new_lprs non-NULL -> itself (state rows, published county cells, exact
    county sums); county all x all -> the county-year estimate; anything else
    -> NULL (withheld cells and partial subtotals are never estimated).
    """
    headline = (
        (pl.col("detail_level") == "county")
        & (pl.col("country_of_birth") == ALL)
        & (pl.col("class_of_admission") == ALL)
    )
    keyed = estimates.select(
        pl.col("year").cast(frame.schema["year"]),
        "county_fips",
        pl.col(ESTIMATE_COLUMN).alias("_county_estimate"),
    )
    out = (
        frame.join(keyed, on=["year", "county_fips"], how="left")
        .with_columns(
            pl.when(pl.col("num_new_lprs").is_not_null())
            .then(pl.col("num_new_lprs"))
            .when(headline)
            .then(pl.col("_county_estimate"))
            .cast(pl.Int64)
            .alias(ESTIMATE_COLUMN)
        )
        .drop("_county_estimate")
    )
    missing = out.filter(headline & pl.col(ESTIMATE_COLUMN).is_null())
    if missing.height or out.height != frame.height:
        raise ValueError(f"County totals without an estimate: {missing.head(5)}")
    return out


# =============================================================================
# 9. Yearbook: Table 4 (state totals) and LPRSuppTable 1 (state x country)
# =============================================================================


def read_table4(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia's Table 4 row: one state total per fiscal year."""
    grid = read_sheet(path, TABLE4_SHEET)
    h = header_index(grid, TABLE4_HEADER, path)
    titles = " ".join(_clean(v) for v in grid.get_column(grid.columns[0]).head(h))
    span = TABLE4_TITLE_YEARS.search(titles)
    years = [int(_clean(c)) for c in grid.row(h)[1:]]
    if not span or years != list(range(int(span[1]), int(span[2]) + 1)):
        raise ValueError(f"{path.name} {TABLE4_SHEET}: year headers {years} vs title")
    label_col = _clean_expr(pl.col(grid.columns[0]))
    rows = {}
    for label in (GEORGIA, TABLE4_NATIONAL):
        hit = grid.filter(label_col == label)
        if hit.height != 1:
            raise ValueError(f"{path.name} {TABLE4_SHEET}: {hit.height} {label} rows")
        rows[label] = dict(zip(years, (int(_clean(v)) for v in hit.row(0)[1:])))
    if rows[GEORGIA] != EXPECTED_TABLE4_GEORGIA or rows[TABLE4_NATIONAL] != (
        EXPECTED_TABLE4_US
    ):
        raise ValueError(f"{path.name} {TABLE4_SHEET}: values differ: {rows}")
    manifest.record_file(path, max(years), TABLE4_SHEET, grid.height, [TABLE4_HEADER])
    for year in years:
        manifest.record_bronze(year, 1)
    logger.info(f"{TABLE4_SHEET}: Georgia FY{years[0]}-FY{years[-1]} matches the doc")
    return pl.DataFrame(
        {
            "year": years,
            "num_new_lprs": [rows[GEORGIA][y] for y in years],
        }
    ).with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit(ALL).alias("country_of_birth"),
        pl.lit(ALL).alias("region_of_birth"),
        pl.lit(ALL).alias("class_of_admission"),
        pl.lit("state").alias("detail_level"),
        pl.lit(SOURCE_RANK["table_4"], dtype=pl.Int8).alias("source_rank"),
    )


def _supp_blocks(labels: list[str], values: list[str | None], path: Path) -> dict:
    """The REGION and COUNTRY blocks of the Georgia column, split by label row.

    A block runs from its label row to the next label row or the first row
    with no Georgia value (the footnotes). Each block opens with a `Total`.
    """
    starts = {b: [i for i, lab in enumerate(labels) if lab == b] for b in SUPP_BLOCKS}
    if any(len(v) != 1 for v in starts.values()):
        raise ValueError(f"{path.name} {SUPP_SHEET}: block label rows {starts}")
    blocks = {}
    for block, (i,) in starts.items():
        rows = []
        for lab, val in zip(labels[i + 1 :], values[i + 1 :]):
            if lab in SUPP_BLOCKS or val is None:
                break
            rows.append((lab, int(_clean(val))))
        if not rows or not is_total_label(rows[0][0]):
            raise ValueError(f"{path.name}: {block} block does not open with Total")
        blocks[block] = {"total": rows[0][1], "rows": rows[1:]}
    return blocks


def serve_regions(
    regions: pl.DataFrame, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """The 7 REGION-block cells -> region_of_birth rows (country, class 'all')."""
    unmapped = sorted(set(regions["label"]) - set(REGION_OF_BIRTH_MAP))
    if unmapped:
        raise ValueError(f"{SUPP_SHEET}: unmapped region labels {unmapped}")
    region_map = {lab: REGION_OF_BIRTH_MAP[lab] for lab in regions["label"]}
    mapped = regions.with_columns(
        pl.col("label")
        .replace_strict(region_map, return_dtype=pl.Utf8)
        .alias("region_of_birth")
    )
    manifest.record_categorical(
        "region_of_birth", region_map, mapped["label"], mapped["region_of_birth"]
    )
    if sorted(mapped["region_of_birth"]) != sorted(REGION_OF_BIRTH_PARTS):
        raise ValueError(f"{SUPP_SHEET}: region rows incomplete: {mapped}")
    return mapped.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit(ALL).alias("country_of_birth"),
        "region_of_birth",
        pl.lit(ALL).alias("class_of_admission"),
        pl.col("value").alias("num_new_lprs"),
        pl.lit("state").alias("detail_level"),
        pl.lit(SOURCE_RANK["supp_region_block"], dtype=pl.Int8).alias("source_rank"),
    )


def read_supp_table1(
    path: Path, manifest: TransformManifest, notes: dict
) -> pl.DataFrame:
    """Georgia x country and x region of birth (FY2024): both blocks, served.

    The COUNTRY block gives the state x country rows (region 'all'), the
    REGION block the state x region rows (country 'all'); never crossed.
    """
    grid = read_sheet(path, SUPP_SHEET)
    h = header_index(grid, SUPP_HEADER, path)
    title = " ".join(_clean(v) for v in grid.get_column(grid.columns[0]).head(h))
    year_match = SUPP_TITLE_YEAR.search(title)
    header = [_clean(c) for c in grid.row(h)]
    if not year_match or header.count(GEORGIA) != 1:
        raise ValueError(f"{path.name} {SUPP_SHEET}: title/Georgia column not found")
    year = int(year_match[1])
    body = grid.slice(h + 1)
    labels = [_clean(v) for v in body.get_column(grid.columns[0]).to_list()]
    blocks = _supp_blocks(
        labels, body.get_column(grid.columns[header.index(GEORGIA)]).to_list(), path
    )
    countries = pl.DataFrame(
        blocks["COUNTRY"]["rows"], schema=["country_raw", "value"], orient="row"
    )
    regions = pl.DataFrame(
        blocks["REGION"]["rows"], schema=["label", "value"], orient="row"
    )
    _assert_supp(year, blocks, countries, path)
    country_map = served_country_map(countries["country_raw"].to_list())
    served = countries.with_columns(
        pl.col("country_raw")
        .replace_strict(country_map, return_dtype=pl.Utf8)
        .alias("country_of_birth")
    )
    manifest.record_categorical(
        "country_of_birth",
        country_map,
        served["country_raw"],
        served["country_of_birth"],
    )
    manifest.record_file(path, year, SUPP_SHEET, grid.height, header[:2])
    manifest.record_bronze(year, countries.height + regions.height)
    notes["supp_table_1"] = {
        "year": year,
        "georgia_region_block_total": blocks["REGION"]["total"],
        "georgia_country_block_total": blocks["COUNTRY"]["total"],
        "georgia_country_rows": countries.height,
        "georgia_country_rows_sum": int(countries["value"].sum()),
        "georgia_zero_cells": int((countries["value"] == 0).sum()),
        "top_country": list(countries.sort("value", descending=True).row(0)),
        "georgia_region_rows": regions.height,
        "georgia_region_rows_sum": int(regions["value"].sum()),
        "region_block": (
            "served as region_of_birth rows (country_of_birth and"
            " class_of_admission 'all'); never crossed with country"
        ),
    }
    rows = served.group_by("country_of_birth").agg(pl.col("value").sum())
    if sorted(rows["country_of_birth"]) != sorted(COUNTRY_OF_BIRTH_VALUES):
        raise ValueError(f"{SUPP_SHEET}: served values incomplete: {rows}")
    country_rows = rows.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        "country_of_birth",
        pl.lit(ALL).alias("region_of_birth"),
        pl.lit(ALL).alias("class_of_admission"),
        pl.col("value").alias("num_new_lprs"),
        pl.lit("state").alias("detail_level"),
        pl.lit(SOURCE_RANK["supp_table_1"], dtype=pl.Int8).alias("source_rank"),
    )
    return pl.concat([country_rows, serve_regions(regions, year, manifest)])


def _assert_supp(year: int, blocks: dict, countries: pl.DataFrame, path: Path) -> None:
    """Both Georgia totals, the COUNTRY block shape, the 7 regions, the top 15."""
    got = {
        "year": year,
        "total": blocks["COUNTRY"]["total"],
        "country_rows": countries.height,
        "country_sum": int(countries["value"].sum()),
        "zero_cells": int((countries["value"] == 0).sum()),
    }
    region_total = blocks["REGION"]["total"]
    region_values = dict(blocks["REGION"]["rows"])
    region_sum = sum(v for _, v in blocks["REGION"]["rows"])
    top = {
        lab: v
        for lab, v in countries.iter_rows()
        if lab in EXPECTED_SUPP_TOP15  # labels as OHSS prints them
    }
    if (
        got != EXPECTED_SUPP
        or region_total != EXPECTED_SUPP["total"]
        or region_sum != EXPECTED_SUPP["total"]
        or region_values != EXPECTED_SUPP_REGIONS
        or len(blocks["REGION"]["rows"]) != len(EXPECTED_SUPP_REGIONS)
        or top != EXPECTED_SUPP_TOP15
    ):
        raise ValueError(
            f"{path.name} {SUPP_SHEET}: {got} (region total {region_total}, "
            f"region sum {region_sum}, regions {region_values}) or top 15 {top} "
            "differ from the doc"
        )


def read_yearbook(path: Path, manifest: TransformManifest, notes: dict) -> pl.DataFrame:
    """State rows: Table 4 totals plus the FY2024 state x country rows."""
    table4 = read_table4(path, manifest)
    supp = read_supp_table1(path, manifest, notes)
    t4_same_year = table4.filter(pl.col("year") == notes["supp_table_1"]["year"])
    if t4_same_year["num_new_lprs"].to_list() != [
        notes["supp_table_1"]["georgia_country_block_total"]
    ]:
        raise ValueError("Table 4 and LPRSuppTable 1 Georgia totals disagree")
    return pl.concat([table4, supp], how="diagonal_relaxed")


# =============================================================================
# 10. Gold assembly
# =============================================================================


def build_gold(county: pl.DataFrame, state: pl.DataFrame) -> pl.DataFrame:
    """County grid + state rows, guarded, deduped, geography-nulled, checked."""
    frames = harmonize_columns(
        [
            county.select(*STANDARD_COLUMNS, "source_rank"),
            state.select(*STANDARD_COLUMNS, "source_rank"),
        ],
        [*STANDARD_COLUMNS, "source_rank"],
        TARGET_TYPES,
    )
    combined = pl.concat(frames)
    # Guard, then dedup. Tie-break: highest source_rank wins (Table 4 >
    # Supplemental Table 1 > county workbook). No two sources share a key, so
    # this is a safety net that must remove nothing.
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    before = combined.height
    combined = deduplicate_by_levels(combined, LEVEL_KEYS, sort_col="source_rank").drop(
        "source_rank"
    )
    if combined.height != before:
        raise ValueError(f"dedup removed {before - combined.height} rows; expected 0")
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # §4b: no masks - every value is a non-negative published count or sum.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(
        combined,
        required_non_null=[
            "year",
            "country_of_birth",
            "region_of_birth",
            "class_of_admission",
            "detail_level",
        ],
        log_only=False,
    )
    return combined


# =============================================================================
# 11. Contract
# =============================================================================


def _years_text(years: list[int]) -> str:
    """'FY2007-FY2010, FY2015-FY2016, FY2021' from a year list."""
    runs: list[list[int]] = []
    for y in sorted(set(years)):
        if runs and y == runs[-1][-1] + 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    return ", ".join(f"FY{r[0]}-FY{r[-1]}" if len(r) > 1 else f"FY{r[0]}" for r in runs)


def _county_coverage_text(profile: list[dict]) -> str:
    """Each Georgia county and the fiscal years it is in the top 200."""
    by_county: dict[str, list[int]] = {}
    for r in profile:
        by_county.setdefault(r["county_name"], []).append(r["year"])
    return "; ".join(
        f"{name} ({r['county_fips']}): {_years_text(by_county[name])}"
        for name, r in sorted({r["county_name"]: r for r in profile}.items())
    )


def build_limitations(profile: list[dict], notes: dict, eras: dict) -> str:
    """Contract `limitations`: estimate, scope, disclosure, vocabulary, source.

    The estimate lead comes first and must fit in LIMITATIONS_LEAD_CHARS:
    Data Talk reads only that much, and a reader must not mistake an
    estimate for OHSS's count.
    """
    lead = _estimate_lead(notes)
    if len(lead) > LIMITATIONS_LEAD_CHARS:
        raise ValueError(f"limitations lead is {len(lead)} chars: {lead}")
    return " ".join(
        [
            lead,
            *_scope_limitations(profile, notes),
            *_disclosure_limitations(notes, eras),
            _estimate_method(notes, eras),
            *VOCABULARY_LIMITATIONS,
        ]
    )


def _estimate_facts(notes: dict) -> dict:
    """The estimate's headline numbers, from the manifest note."""
    est = notes["county_total_estimate"]
    loyo = est["leave_one_year_out"]
    e_true = {
        r["rounded_value"]: r["expected_true"]
        for r in est["expected_true_by_rounded_value"]
    }
    shares = [r["share"] for r in est["county_estimates_vs_state_total"]]
    # The held-out comparison is against published + mean_withheld x D, itself
    # an estimate: the truth is only bracketed. Report the bracket's width and
    # whether the error runs larger for the smaller half of counties.
    rows = sorted(loyo["county_years_table"], key=lambda r: r["best_estimate"])
    half = len(rows) // 2
    small = [abs(r["error"]) for r in rows[:half]]
    large = [abs(r["error"]) for r in rows[half:]]
    return {
        "mean_withheld": est["calibration"]["mean_withheld"],
        "e0": e_true[0],
        "e10": e_true[10],
        "e20": e_true[20],
        "years": _years_text(loyo["years"]),
        "calibration_years": _years_text(est["calibration"]["years"]),
        "rounded_years": _years_text(est["rounded_era_years"]),
        "n": loyo["county_years"],
        "inside": loyo["inside_bracket"],
        "median": loyo["median_abs_error"],
        "max": loyo["max_abs_error"],
        "raw_lo": -loyo["rounded_sum_error_range"][1],
        "raw_hi": -loyo["rounded_sum_error_range"][0],
        "share_lo": min(shares),
        "share_hi": max(shares),
        "bracket_half": statistics.median(
            (r["upper_bound"] - r["lower_bound"]) / 2 / r["best_estimate"] for r in rows
        ),
        # The bracket is lopsided (1.55 per 'D' sits near the bottom of 1-3).
        "truth_below": statistics.median(
            (r["best_estimate"] - r["lower_bound"]) / r["best_estimate"] for r in rows
        ),
        "truth_above": statistics.median(
            (r["upper_bound"] - r["best_estimate"]) / r["best_estimate"] for r in rows
        ),
        "small_worse": statistics.mean(small) > statistics.mean(large),
    }


def _estimate_lead(notes: dict) -> str:
    """The leading sentences: which values are estimates, how, how accurate."""
    f = _estimate_facts(notes)
    skew = ", larger for small counties" if f["small_worse"] else ""
    return (
        f"{ESTIMATE_COLUMN} (the key metric) equals OHSS's num_new_lprs on"
        " every row except a county's all-country/all-class total. OHSS never"
        " publishes that total, so there it is a PLATFORM ESTIMATE: exact"
        " cells plus an expected size per withheld (1-3) cell,"
        " or from FY2023 each rounded cell's expected size. In held-out"
        f" {f['years']} tests it was within about {f['median']:.0%} (median;"
        f" {f['max']:.0%} at worst{skew}) of the exact cells' implied total;"
        f" the truth may be about {f['truth_below']:.0%} lower to"
        f" {f['truth_above']:.0%} higher."
    )


def _estimate_method(notes: dict, eras: dict) -> str:
    """The estimate's method and validation in full (after the disclosure)."""
    f = _estimate_facts(notes)
    withheld = _years_text([y for y, e in eras.items() if e not in ROUNDED_ERAS])
    rounded = _years_text([y for y, e in eras.items() if e in ROUNDED_ERAS])
    return (
        f"How the county totals in {ESTIMATE_COLUMN} are estimated (county rows"
        " with country_of_birth and class_of_admission = 'all' only;"
        " num_new_lprs is NULL there). The frequencies of Georgia's exact"
        f" {f['calibration_years']} county cells of 4-20 people, fitted by a"
        " quadratic on the log-log scale and extrapolated to 1-3, put the"
        f" average withheld cell at {f['mean_withheld']:.2f} people. {withheld}:"
        f" the published cells plus {f['mean_withheld']:.2f} per 'D' cell; the"
        " true total lies between the published cells plus 1 and plus 3 per"
        f" 'D' cell (about {f['truth_below']:.0%} below to"
        f" {f['truth_above']:.0%} above the estimate at the median; from FY2023"
        " the hard bounds are wider)."
        f" {rounded}: each cell OHSS lists is replaced by its expected true"
        " count - the average of the exact calibration cells that round to the"
        f" same value, counting a withheld cell as {f['mean_withheld']:.2f} (the"
        " midpoint where too few calibration cells share the value) -"
        f" ({f['e0']:.2f} for a 0, which is 1-4 people; {f['e10']:.2f} for a"
        f" 10; {f['e20']:.1f} for a 20), and those are summed. Validation:"
        f" each {f['years']} year was held out, its exact cells were rounded as"
        " OHSS rounds them from FY2023 (a 'D' to 0), and each county total was"
        " re-estimated from the rounded cells with a calibration on the other"
        f" years. {f['inside']} of {f['n']} estimates fell inside the range the"
        f" withheld cells allow; the median error was {f['median']:.1%} and the"
        f" largest {f['max']:.1%}, against that year's own published-plus-"
        f"{f['mean_withheld']:.2f}-per-'D' total - itself an estimate, so this"
        " measures the reconstruction from rounded cells, not error against a"
        " known true total - while the raw sums of the"
        f" rounded cells ran {f['raw_lo']:.0%}-{f['raw_hi']:.0%} low. The"
        " estimated county totals stay below the state total in every year"
        f" with one ({f['share_lo']:.0%}-{f['share_hi']:.0%} of it). They are"
        " this platform's estimates, not OHSS figures; cite them as estimates."
        " Withheld cells and partial county subtotals are never estimated."
    )


def _scope_limitations(profile: list[dict], notes: dict) -> list[str]:
    """Fiscal year, the two grains, the top-200 county set."""
    supp = notes["supp_table_1"]
    latest = notes["county_top_country"]
    return [
        "year is the FEDERAL FISCAL YEAR (October 1 - September 30; FY2024 ="
        " 2023-10-01 to 2024-09-30), as OHSS publishes it; there is no month."
        " These figures match OHSS's published fiscal-year tables, not"
        " calendar-year counts.",
        "Two grains from two OHSS products. STATE rows (county_fips NULL):"
        " Georgia's total new LPRs FY2015-FY2024 from the Yearbook of"
        " Immigration Statistics 2024, Table 4 (country_of_birth,"
        " region_of_birth and class_of_admission = 'all'), plus a"
        " country-of-birth breakdown and, separately, a world-region-of-birth"
        f" breakdown for FY{supp['year']} only, from Supplemental Table 1. OHSS"
        " publishes no state class-of-admission breakdown, so state rows never"
        " carry a class other than 'all'. Earlier state totals (FY2007-FY2014)"
        " are in older Yearbook editions that were not collected.",
        "COUNTY rows come from OHSS's 'Top 200 Counties' tables: only the 200"
        " U.S. counties with the most new LPRs each year appear, recomputed"
        " every year, and Georgia has 4-7 of them. A Georgia county with no"
        " rows in a year was NOT AMONG THE 200 LARGEST U.S. COUNTIES THAT"
        " YEAR - it is not zero, and no row is emitted for it. The other 152"
        " Georgia counties never appear. Georgia counties and their years: "
        + _county_coverage_text(profile)
        + ". County lines therefore have gaps, and a county-level sum across"
        " counties is not a Georgia total.",
        "County breakdowns do not represent the state: in"
        f" FY{latest['year']} the {latest['counties']} counties' published"
        f" cells put {latest['top_country'][0]} first"
        f" ({latest['top_country'][1]:,}), while the statewide Supplemental"
        f" Table 1 puts {supp['top_country'][0]} first"
        f" ({supp['top_country'][1]:,}), because the leading countries'"
        " new LPRs are spread differently across counties above and below"
        " the top-200 cut. Use the state rows for a statewide country"
        " breakdown.",
    ]


def _disclosure_limitations(notes: dict, eras: dict) -> list[str]:
    """How each disclosure era and the state rows are valued."""
    bias = notes["rounding_bias_check"]
    until = notes["zero_is_real_until_year"]
    supp = notes["supp_table_1"]
    latest = notes["county_top_country"]
    latest_estimated = sum(
        r[ESTIMATE_COLUMN]
        for r in notes["county_total_estimate"]["county_years"]
        if r["year"] == latest["year"]
    )
    lo, hi = bias["shortfall_range"]
    d_share = [
        d / rows
        for era, rows, _, d in EXPECTED_FILE_PROFILE.values()
        if era not in ROUNDED_ERAS
    ]
    withheld = _years_text([y for y, e in eras.items() if e not in ROUNDED_ERAS])
    rounded = _years_text([y for y, e in eras.items() if e in ROUNDED_ERAS])
    return [
        f"Disclosure, {withheld} (county rows): OHSS withholds every cell of"
        f" 1-3 people as 'D' ({min(d_share):.0%}-{max(d_share):.0%} of cells"
        " nationally) and publishes exact counts otherwise. A withheld cell"
        " is NULL. A country x class combination OHSS does not list had no"
        " admissions and is 0. Every"
        " 'all' total and every 'other'/'unknown' bucket is a sum of OHSS"
        " cells, and it is NULL when any of those cells is withheld, because"
        " the published cells would understate it. As a result num_new_lprs"
        " is NULL on the county all-country/all-class total in every one of"
        f" these years; {ESTIMATE_COLUMN} carries a platform estimate there.",
        f"Disclosure, {rounded} (county rows): OHSS rounds every cell to the"
        " nearest 10 and withholds nothing, so a published 0 means 0-4 people"
        " (OHSS lists only combinations with at least one admission). A"
        " single cell is OHSS's rounded figure. A sum of two or more cells"
        " that includes a rounded 0 is NULL, because summing rounded county"
        " cells systematically understates the count: most county cells are"
        " 1-4 people rounded to 0. Applying the FY2023 rounding rule to the"
        f" exact FY{bias['year']} Georgia cells gives county sums"
        f" {lo:.0%}-{hi:.0%} below the true totals. For the same reason"
        " num_new_lprs is NULL on every county all-country/all-class total in"
        f" these years too ({ESTIMATE_COLUMN} estimates it), and on most"
        " partial 'all' totals, which are never estimated. A published sum of"
        " several rounded cells carries OHSS's rounding (up to +/-5 per cell)."
        " For example, the"
        f" FY{latest['year']} cells of the {latest['counties']} counties sum"
        f" to {latest['published_cell_sum']:,}, but that is not their count"
        " of new LPRs; their estimated totals sum to"
        f" {latest_estimated:,}.",
        "State figures are OHSS's own, rounded to the nearest 10 (a 0 means"
        f" 0-4). The FY{supp['year']} state country rows are Supplemental Table"
        " 1 cells; 'other' sums the non-served countries and OHSS's own"
        " residual row. Those rows sum to"
        f" {supp['georgia_country_rows_sum']:,}, against OHSS's published"
        f" total of {supp['georgia_country_block_total']:,} ('Totals may not"
        " sum due to rounding'): the 'all' row is OHSS's total, never the sum."
        f" The FY{supp['year']} region rows are single Supplemental Table 1"
        f" cells and sum to {supp['georgia_region_rows_sum']:,}.",
        f"Zeros: through FY{until} every published 0 is an exact zero: a county"
        " country x class combination OHSS does not list (its smallest"
        " published cell is 4 and a withheld cell is NULL). State figures are"
        " rounded to the nearest 10 in every year, but none is 0 through"
        f" FY{until}. From FY{until + 1} county cells are rounded to the nearest"
        " 10 too, so a county or state 0 may be 0-4 people.",
    ]


VOCABULARY_LIMITATIONS: list[str] = [
    "country_of_birth serves 26 named countries: the union of Georgia's"
    " 20 leading countries of birth among FY2024 new LPRs statewide,"
    " FY2024 naturalizations statewide, and new LPRs in Georgia's"
    " top-200 counties FY2007-FY2024 (together 75-80% of each ranking)."
    " 'other' holds every other country, including the country of"
    " Georgia (the Caucasus nation), dissolved states recorded as they"
    " stood at birth (Soviet Union, Czechoslovakia, Serbia and"
    " Montenegro, Netherlands Antilles), and OHSS's residual row of"
    " countries with fewer than 100 new LPRs nationally. 'unknown' = an"
    " unknown country, stateless, or the FY2007 'Non-quota immigrant'"
    " code. The same vocabulary serves the naturalizations topic. 'china'"
    " is OHSS's \"China, People's Republic\" (mainland only): Hong Kong"
    " and Taiwan are separate OHSS countries in 'other'. Likewise"
    " 'united_kingdom' leaves out Guernsey, Jersey and the Isle of Man,"
    " which OHSS lists separately. The census"
    " foreign_born_by_country_of_birth topic's china and united_kingdom"
    " include them, so compare with care.",
    "region_of_birth is OHSS's world-region breakdown of the same state"
    " total, FY2024 only, published separately from the country breakdown"
    " and never crossed with it: country rows carry region_of_birth = 'all'"
    " and region rows carry country_of_birth = 'all', so never sum across"
    " both axes. Region rows are state rows with class_of_admission = 'all';"
    " county rows always carry region_of_birth = 'all'. OHSS's North America"
    " includes Mexico, Central America and the Caribbean as well as Canada"
    " (it is not the ACS 'Northern America'). 'unknown' appears on both axes"
    " and is the same people. The naturalizations topic serves the same"
    " region vocabulary.",
    "class_of_admission is OHSS's 16 major classes. The skilled/unskilled"
    " split of the employment third preference is detail beyond Yearbook"
    " Table 6. 'other' is OHSS's residual (special immigrants including"
    " Afghan and Iraqi special immigrant visas, cancellation of removal,"
    " parolees, and others), not a class of its own.",
    "People are counted at their state and county of residence as"
    " recorded by OHSS when they obtained LPR status, whether they"
    " adjusted status inside the U.S. or were admitted from abroad. These"
    " are OHSS-published aggregates. This platform applies no"
    " suppression of its own: a NULL is OHSS's withholding, or a sum that"
    " would not be a count. Its only estimated values are the county"
    f" all-country/all-class totals in {ESTIMATE_COLUMN}; it also sums OHSS"
    " cells into the 'all' totals and the 'other'/'unknown' buckets, and"
    " fills combinations OHSS does not list with 0.",
    "Source: U.S. Department of Homeland Security, Office of Homeland"
    " Security Statistics (OHSS), New LPRs by State, County, Country of"
    " Birth, and Major Class of Admission (Top 200 Counties), FY2007-FY2024"
    f" ({SOURCE_URL}), and Yearbook of Immigration Statistics 2024, Table 4"
    f" and Supplemental Table 1 ({YEARBOOK_URL}).",
]


NULL_MEANING = (
    "County rows only; never NULL on state rows. Withheld by OHSS: the cell was"
    " published as 'D' (1-3 people, FY2007-FY2022). Or the value would be a sum"
    " of OHSS cells (an 'all' total or the 'other'/'unknown' bucket) that"
    " includes a withheld cell or, from FY2023, a cell rounded to 0 (0-4"
    " people), so the true count is unknown and the sum of the published cells"
    " would understate it. That is the case for every county"
    f" all-country/all-class total; {ESTIMATE_COLUMN} carries a platform"
    " estimate there."
)
ESTIMATE_NULL_MEANING = (
    "County rows only, and never on a county's all-country/all-class total"
    " (a platform estimate there) or on state rows. Elsewhere NULL exactly"
    " where num_new_lprs is NULL: a cell OHSS withheld as 'D' (1-3 people,"
    " FY2007-FY2022), or a partial county subtotal (one country or the"
    " 'other'/'unknown' bucket across all classes, all countries in one class,"
    " or a bucket x class sum) that includes a withheld cell or, from FY2023, a"
    " cell rounded to 0 (0-4 people). These are never estimated, so OHSS's"
    " small-cell protection holds."
)


KEY_COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2024,
        "description": (
            "Federal fiscal year (October 1 - September 30) in which the"
            " people obtained lawful permanent resident status, as OHSS"
            " publishes it. County rows FY2007-FY2024; state totals"
            " FY2015-FY2024."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13135",
        "description": (
            "5-digit county FIPS. NULL on Georgia statewide rows. Set only"
            " for the Georgia counties in OHSS's top 200 U.S. counties by new"
            " LPRs that year (4-7 a year: Chatham, Clayton, Cobb, DeKalb,"
            " Forsyth, Fulton, Gwinnett). A county-year with no rows was not in"
            " the top 200 (not zero)."
        ),
    },
    {
        "name": "country_of_birth",
        "type": "string",
        "nullable": False,
        "validValues": COUNTRY_VALUES,
        "example": ALL,
        "label": "Country of Birth",
        "short_description": (
            "Country of birth: 26 leading countries, other, unknown, or all."
        ),
        "description": (
            "Country of birth as OHSS records it. 'all' = every country (the"
            " total). The 26 named countries are the union of Georgia's 20"
            " leading countries of birth in three OHSS rankings (FY2024 new"
            " LPRs and naturalizations statewide, and new LPRs in Georgia's"
            " top-200 counties FY2007-FY2024). 'other' = every other"
            " country, including the country of Georgia, dissolved states,"
            " and OHSS's residual row. 'unknown' = unknown, stateless, or the"
            " FY2007 'Non-quota immigrant' code. State rows carry the"
            " breakdown for FY2024 only. Country rows carry region_of_birth ="
            " 'all' (never crossed). 'china' is mainland China only (Hong"
            " Kong and Taiwan are in 'other') and 'united_kingdom' excludes the"
            " Crown Dependencies, unlike the census country-of-birth topic."
            " Shared with the naturalizations topic."
        ),
    },
    {
        "name": "region_of_birth",
        "type": "string",
        "nullable": False,
        "validValues": REGION_OF_BIRTH_VALUES,
        "example": ALL,
        "label": "Region of Birth",
        "short_description": "OHSS world region of birth, or all.",
        "description": (
            "OHSS world region of birth, Georgia statewide FY2024 only: africa,"
            " asia, europe, north_america (OHSS's North America: Canada,"
            " Mexico, Central America and the Caribbean - not the ACS"
            " 'Northern America'), oceania, south_america, unknown. 'all' ="
            " every region (the total; the only value on county rows and in"
            " every other year). Region rows carry country_of_birth = 'all'"
            " and class_of_admission = 'all': OHSS publishes regions and"
            " countries as two separate breakdowns of the same state total,"
            " never crossed, and no region x class or county breakdown."
            " 'unknown' here and country_of_birth = 'unknown' are the same"
            " people. Shared with the naturalizations topic."
        ),
    },
    {
        "name": "class_of_admission",
        "type": "string",
        "nullable": False,
        "validValues": CLASS_OF_ADMISSION_VALUES,
        "example": ALL,
        "label": "Class of Admission",
        "short_description": (
            "Legal channel of the green card (family, employment, diversity,"
            " refugee/asylee, other), or all."
        ),
        "description": (
            "OHSS major class of admission: immediate relatives of U.S."
            " citizens (spouse, parent, child), family preference 1st-4th,"
            " employment preference 1st-5th (3rd split skilled/unskilled),"
            " diversity visa program, refugee and asylee adjustments, and"
            " 'other' (OHSS's residual: special immigrants incl. Afghan and"
            " Iraqi SIVs, cancellation of removal, parolees, ...). 'all' = every"
            " class. County rows only; state rows are always 'all'."
        ),
    },
]


def contract_columns(notes: dict) -> list[dict]:
    """KEY_COLUMNS + the two metric columns (the estimate's figures from notes)."""
    f = _estimate_facts(notes)
    published = {
        "name": "num_new_lprs",
        "type": "int64",
        "unit": "count",
        "example": 35100,
        "label": "New Lawful Permanent Residents (OHSS)",
        "short_description": (
            "OHSS's count of people who obtained lawful permanent resident"
            " status (its published cells or exact sums of them); NULL on"
            " county all-country/all-class totals."
        ),
        "null_meaning": NULL_MEANING,
        "description": (
            "OHSS's published cells, or exact sums of them (0 where OHSS"
            " lists no admissions)."
            f" {ESTIMATE_COLUMN} (the key metric) is identical except on the"
            " county all-country/all-class totals, which are NULL here in every"
            " county-year and estimated there. Number of people who obtained"
            " lawful permanent resident status"
            " while living in Georgia (or the county). County rows"
            " FY2007-FY2022 are exact counts: cells of 1-3 are withheld (NULL),"
            " and a combination OHSS does not list is 0. County rows"
            " FY2023-FY2024 and all state rows are rounded by OHSS to the"
            " nearest 10, so a 0 there means 0-4. A county 'all' total or"
            " 'other'/'unknown' bucket is the sum of the OHSS cells in it,"
            " published only when no constituent is withheld or, from FY2023,"
            " rounded to 0. A FY2023+ sum of several rounded cells carries"
            " OHSS's rounding (up to +/-5 per cell). State totals are Yearbook"
            " Table 4; the FY2024 state country and region rows are"
            " Supplemental Table 1 cells ('other' sums many of them)."
        ),
    }
    estimated = {
        "name": ESTIMATE_COLUMN,
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "example": 35100,
        "label": "New Lawful Permanent Residents (county totals estimated)",
        "short_description": (
            "People who obtained lawful permanent resident status (a green"
            " card) in the fiscal year: OHSS's figures, except county"
            " all-country/all-class totals, which are platform estimates."
        ),
        "null_meaning": ESTIMATE_NULL_MEANING,
        "description": (
            "Number of people who obtained lawful permanent resident status"
            " while living in Georgia (or the county): the headline series. It"
            " equals num_new_lprs (OHSS's published cells, or exact sums of"
            " them) on every row except a county's all-country/all-class total,"
            " which OHSS"
            " never publishes and which is a PLATFORM ESTIMATE here, rounded to"
            f" a whole number. {f['calibration_years']}: the county's published"
            f" cells plus {f['mean_withheld']:.2f} per cell OHSS withheld as 'D'"
            f" (1-3 people). {f['rounded_years']}: each cell OHSS lists, rounded"
            " to the nearest 10, is replaced by its expected true count - the"
            f" average of Georgia's exact {f['calibration_years']} cells that"
            f" round to the same value, counting a withheld cell as"
            f" {f['mean_withheld']:.2f} ({f['e0']:.2f} for a 0, {f['e10']:.2f}"
            " for a 10) - then summed."
            f" Tested on held-out {f['years']} years, the estimate came within"
            f" about {f['median']:.0%} of the total the exact cells imply at the"
            f" median and {f['max']:.0%} at worst"
            + (", larger for smaller counties" if f["small_worse"] else "")
            + f"; the true total may be about {f['truth_below']:.0%} lower to"
            f" {f['truth_above']:.0%} higher (the published cells plus 1 to 3"
            " per withheld cell; the hard bounds are wider from FY2023)."
            " Withheld cells and partial county"
            " subtotals are NULL, as in num_new_lprs; they are never estimated."
            " State rows are Yearbook Table 4 and Supplemental Table 1 figures."
        ),
    }
    return [*KEY_COLUMNS, published, estimated]


def build_quality_checks(
    county_years: list[tuple[int, str]],
    first_rounded: int,
    supp: dict,
    zero_real_through: int,
) -> list[dict]:
    """The §15b invariants (module docstring). Thresholds come from the data."""
    return [
        *_county_shape_checks(county_years),
        _partition_check("country_of_birth", "class_of_admission"),
        _partition_check("class_of_admission", "country_of_birth"),
        *_state_checks(supp),
        *_region_checks(supp),
        *_value_checks(first_rounded),
        _zero_era_check(zero_real_through),
        *_estimate_checks(),
    ]


def zero_exact_through(eras: dict, gold: pl.DataFrame) -> int:
    """The last fiscal year in which every published 0 is an exact zero.

    It is the last withheld-era (C1/C2) year: there a county 0 is only ever an
    unlisted combination (the smallest published cell is 4, a `D` is NULL).
    Every rounded-era year must follow it, and no state row - OHSS-rounded in
    every year - may be 0 at or before it. Emitted as
    `null_semantics.zero_is_real_until_year`; stops the run otherwise.
    """
    withheld = [y for y, e in eras.items() if e not in ROUNDED_ERAS]
    rounded = [y for y, e in eras.items() if e in ROUNDED_ERAS]
    last = max(withheld)
    if rounded and min(rounded) <= last:
        raise ValueError(
            f"Disclosure eras interleave: withheld {withheld}, rounded {rounded}"
        )
    state_zeros = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("year") <= last)
        & ((pl.col("num_new_lprs") == 0) | (pl.col(ESTIMATE_COLUMN) == 0))
    )
    if state_zeros.height:
        raise ValueError(f"State 0 at or before FY{last} (may be 0-4):\n{state_zeros}")
    return last


def _zero_era_check(zero_real_through: int) -> dict:
    """No state 0 in the years null_semantics calls every 0 exact."""
    return {
        "name": "zeros_exact_through_withheld_era",
        "description": (
            f"null_semantics.zero_is_real_until_year = {zero_real_through}:"
            f" through FY{zero_real_through} every published 0 is an exact"
            " county zero (a combination OHSS does not list). State rows are"
            " OHSS-rounded in every year (a 0 would be 0-4), so none is 0 in"
            " those years."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND year <="
            f" {zero_real_through} AND (num_new_lprs = 0 OR {ESTIMATE_COLUMN} ="
            " 0)"
        ),
        "mustBe": 0,
    }


def _region_checks(supp: dict) -> list[dict]:
    """region_of_birth: never crossed, state-only, complete, reconciled.

    Mirrors naturalizations' region checks, scoped to state rows (the county
    rows here also carry country_of_birth values, always with region 'all').
    """
    n_countries = len(COUNTRY_OF_BIRTH_VALUES)
    n_regions = len(REGION_OF_BIRTH_PARTS)
    # Each Supplemental Table 1 cell is rounded to 10 (error <= 5), as is the
    # total itself.
    tolerance = 5 * (supp["georgia_region_rows"] + 1)
    return [
        {
            "name": "country_and_region_never_crossed",
            "description": (
                "OHSS publishes country of birth and region of birth as two"
                " separate breakdowns of the state total: a country row carries"
                " region_of_birth = 'all' and a region row country_of_birth ="
                " 'all'."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE country_of_birth <>"
                f" '{ALL}' AND region_of_birth <> '{ALL}'"
            ),
            "mustBe": 0,
        },
        {
            "name": "region_rows_state_class_all",
            "description": (
                "Region of birth is published statewide only, with no class"
                " breakdown: every region_of_birth <> 'all' row is a state row"
                " with class_of_admission = 'all'."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE region_of_birth <> '{ALL}'"
                f" AND (county_fips IS NOT NULL OR class_of_admission <> '{ALL}')"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_breakdowns_complete_together",
            "description": (
                "A fiscal year's state rows carry either no breakdown or all"
                f" {n_countries} served country_of_birth values AND all"
                f" {n_regions} region_of_birth values (Supplemental Table 1"
                " publishes both blocks)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT CASE WHEN"
                f" country_of_birth <> '{ALL}' THEN country_of_birth END) AS nc,"
                f" COUNT(DISTINCT CASE WHEN region_of_birth <> '{ALL}' THEN"
                " region_of_birth END) AS nr FROM {object} WHERE county_fips IS"
                " NULL GROUP BY year) WHERE NOT ((nc = 0 AND nr = 0) OR"
                f" (nc = {n_countries} AND nr = {n_regions}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_region_rows_reconcile",
            "description": (
                "In a year with state region rows, they sum to OHSS's state"
                " total within rounding (5 per Supplemental Table 1 cell plus 5"
                f" for the total, {tolerance}). FY{supp['year']}:"
                f" {supp['georgia_region_rows_sum']:,} vs"
                f" {supp['georgia_region_block_total']:,}. The total is never"
                " replaced by the sum."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, MAX(CASE WHEN country_of_birth"
                f" = '{ALL}' AND region_of_birth = '{ALL}' THEN num_new_lprs END)"
                f" AS total, SUM(CASE WHEN region_of_birth <> '{ALL}' THEN"
                " num_new_lprs END) AS parts, COUNT(CASE WHEN region_of_birth <>"
                f" '{ALL}' THEN 1 END) AS n_parts FROM {{object}} WHERE"
                " county_fips IS NULL GROUP BY year) WHERE n_parts > 0 AND"
                f" (n_parts <> {n_regions} OR total IS NULL OR parts IS NULL OR"
                f" ABS(parts - total) > {tolerance})"
            ),
            "mustBe": 0,
        },
        {
            "name": "unknown_same_on_both_axes",
            "description": (
                "On state rows, country_of_birth = 'unknown' and region_of_birth"
                " = 'unknown' are the same OHSS 'Unknown' row (the same people),"
                " so in a year that has both they are equal."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, MAX(CASE WHEN country_of_birth"
                f" = '{UNKNOWN}' THEN num_new_lprs END) AS c, MAX(CASE WHEN"
                f" region_of_birth = '{UNKNOWN}' THEN num_new_lprs END) AS r"
                " FROM {object} WHERE county_fips IS NULL GROUP BY year) WHERE"
                " c IS NOT NULL AND r IS NOT NULL AND c <> r"
            ),
            "mustBe": 0,
        },
    ]


def _estimate_checks() -> list[dict]:
    """Where the estimate column may differ from num_new_lprs, and its bounds.

    Pivot / conditional aggregation only, never a self-join (§15b).
    """
    est = ESTIMATE_COLUMN
    headline = (
        f"county_fips IS NOT NULL AND country_of_birth = '{ALL}' AND"
        f" class_of_admission = '{ALL}'"
    )
    return [
        {
            "name": "estimate_equals_published_where_published",
            "description": (
                f"Wherever num_new_lprs is non-NULL, {est}"
                " equals it exactly: the estimate column never alters a published"
                " value."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_new_lprs IS NOT NULL AND"
                f" ({est} IS NULL OR {est} <> num_new_lprs)"
            ),
            "mustBe": 0,
        },
        {
            "name": "estimate_on_state_rows_and_county_totals",
            "description": (
                f"{est} is non-NULL on every state row and on every county"
                " all-country/all-class total (the platform estimate)."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {est} IS NULL AND"
                f" (county_fips IS NULL OR ({headline}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "estimate_only_on_county_totals",
            "description": (
                "Where num_new_lprs is NULL, only a county all-country/all-class"
                f" total carries a value in {est}: withheld cells and partial"
                " county subtotals stay NULL (never estimated)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_new_lprs IS NULL AND"
                f" {est} IS NOT NULL AND NOT ({headline})"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_total_estimates_within_state_total",
            "description": (
                "Subset hierarchy: in a year with a state total, the estimated"
                " county all-country/all-class totals sum to no more than the"
                " state all x all total."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, MAX(CASE WHEN county_fips IS"
                f" NULL AND country_of_birth = '{ALL}' AND region_of_birth ="
                f" '{ALL}' AND class_of_admission = '{ALL}' THEN {est} END) AS"
                f" st, SUM(CASE WHEN {headline} THEN"
                f" {est} END) AS counties FROM {{object}} GROUP BY year) WHERE st"
                " IS NOT NULL AND counties > st"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_total_estimate_covers_published_leaves",
            "description": (
                "Per county-year, the estimated all-country/all-class total is at"
                " least the sum of that county-year's published leaf cells"
                " (country_of_birth and class_of_admission both not 'all')."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, MAX(CASE WHEN"
                f" country_of_birth = '{ALL}' AND class_of_admission = '{ALL}'"
                f" THEN {est} END) AS total, SUM(CASE WHEN country_of_birth <>"
                f" '{ALL}' AND class_of_admission <> '{ALL}' THEN num_new_lprs"
                " END) AS leaves FROM {object} WHERE county_fips IS NOT NULL GROUP"
                " BY year, county_fips) WHERE total < COALESCE(leaves, 0)"
            ),
            "mustBe": 0,
        },
    ]


def _county_shape_checks(county_years: list[tuple[int, str]]) -> list[dict]:
    """Complete grid per county-year, and exactly the top-200 county-years."""
    cy_values = ", ".join(f"({y}, '{f}')" for y, f in sorted(county_years))
    return [
        {
            "name": "county_grid_complete",
            "description": (
                f"Every published county-year carries the complete {GRID_SIZE}-row"
                f" grid ({len(COUNTRY_VALUES)} country_of_birth x"
                f" {len(CLASS_OF_ADMISSION_VALUES)} class_of_admission values,"
                " 'all' included); an unlisted combination is 0, never missing."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, COUNT(*) AS n,"
                " COUNT(DISTINCT country_of_birth) AS c, COUNT(DISTINCT"
                " class_of_admission) AS k FROM {object} WHERE county_fips IS NOT"
                f" NULL GROUP BY year, county_fips) WHERE n <> {GRID_SIZE} OR"
                f" c <> {len(COUNTRY_VALUES)} OR k <> {len(CLASS_OF_ADMISSION_VALUES)}"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_years_match_top200_lists",
            "description": (
                "County rows exist for exactly the Georgia county-years in OHSS's"
                f" top-200 lists ({len(county_years)} county-years): a county"
                " absent from a year's list is never zero-filled, and no listed"
                " county-year is dropped."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.year IS"
                f" NULL AS missing FROM (VALUES {cy_values}) AS e(year, county_fips)"
                " FULL OUTER JOIN (SELECT DISTINCT year, county_fips FROM {object}"
                " WHERE county_fips IS NOT NULL) AS g ON e.year = g.year AND"
                " e.county_fips = g.county_fips) WHERE extra OR missing"
            ),
            "mustBe": 0,
        },
    ]


def _state_checks(supp: dict) -> list[dict]:
    """State rows: class 'all' only, Table 4 pinned, countries reconcile,
    and the county leaf cells stay within the state total."""
    t4_values = ", ".join(f"({y}, {v})" for y, v in EXPECTED_TABLE4_GEORGIA.items())
    # Each Supplemental Table 1 cell is rounded to 10 (error <= 5), as is the
    # total itself.
    tolerance = 5 * (supp["georgia_country_rows"] + 1)
    return [
        {
            "name": "state_rows_class_all",
            "description": (
                "OHSS publishes no state class-of-admission breakdown, so every"
                " state row has class_of_admission = 'all'."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND"
                f" class_of_admission <> '{ALL}'"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_totals_match_table4",
            "description": (
                "The state all x all x all rows are exactly Yearbook 2024 Table"
                " 4's Georgia series, FY2015-FY2024, with no other year."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.v IS NULL"
                " AS missing, g.v <> e.v AS differs FROM (VALUES"
                f" {t4_values}) AS e(year, v) FULL OUTER JOIN (SELECT year,"
                " num_new_lprs AS v FROM {object} WHERE county_fips IS NULL AND"
                f" country_of_birth = '{ALL}' AND region_of_birth = '{ALL}' AND"
                f" class_of_admission = '{ALL}') AS g ON e.year = g.year) WHERE"
                " extra OR missing OR differs"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_country_rows_reconcile",
            "description": (
                "In a year with state country rows, all"
                f" {len(COUNTRY_OF_BIRTH_VALUES)} served values are present and"
                " they sum to OHSS's state total within rounding (5 per"
                f" Supplemental Table 1 cell, {tolerance:,}). FY2024: 35,190 vs"
                " 35,100."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, MAX(CASE WHEN country_of_birth"
                f" = '{ALL}' AND region_of_birth = '{ALL}' THEN num_new_lprs END)"
                f" AS total, SUM(CASE WHEN country_of_birth <> '{ALL}' THEN"
                " num_new_lprs END) AS parts,"
                f" COUNT(CASE WHEN country_of_birth <> '{ALL}' THEN 1 END) AS"
                " n_parts FROM {object} WHERE county_fips IS NULL GROUP BY year)"
                f" WHERE n_parts > 0 AND (n_parts <> {len(COUNTRY_OF_BIRTH_VALUES)}"
                f" OR total IS NULL OR ABS(parts - total) > {tolerance})"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_leaves_within_state_total",
            "description": (
                "Subset hierarchy: in a year with a state total, the published"
                " county leaf cells (country_of_birth and class_of_admission"
                " both not 'all') sum to no more than the state all x all"
                " total. FY2024: 16,340 vs 35,100."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, MAX(CASE WHEN county_fips IS"
                f" NULL AND country_of_birth = '{ALL}' AND region_of_birth ="
                f" '{ALL}' AND class_of_admission = '{ALL}' THEN num_new_lprs END)"
                " AS st, SUM(CASE WHEN county_fips"
                f" IS NOT NULL AND country_of_birth <> '{ALL}' AND"
                f" class_of_admission <> '{ALL}' THEN num_new_lprs END) AS leaves"
                " FROM {object} GROUP BY year) WHERE st IS NOT NULL AND leaves > st"
            ),
            "mustBe": 0,
        },
    ]


def _value_checks(first_rounded: int) -> list[dict]:
    """Where NULL may occur, and each disclosure era's value grid."""
    named = ", ".join(f"'{v}'" for v in [ALL, *sorted(BUCKETS)])
    return [
        {
            "name": "nulls_only_where_withheld_or_inexact",
            "description": (
                "NULL only on county rows, and from"
                f" FY{first_rounded} (no 'D') only on sums: an 'all' total or the"
                " other/unknown bucket. A named country x class county cell"
                f" from FY{first_rounded} is a single OHSS cell and is never NULL;"
                " state rows are never NULL."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_new_lprs IS NULL AND"
                f" (county_fips IS NULL OR (year >= {first_rounded} AND"
                f" country_of_birth NOT IN ({named}) AND class_of_admission <>"
                f" '{ALL}'))"
            ),
            "mustBe": 0,
        },
        {
            "name": "rounded_values_multiple_of_10",
            "description": (
                "OHSS rounds every state cell, and every county cell from"
                f" FY{first_rounded}, to the nearest 10, so every such value (and"
                " every exact sum of them) is a multiple of 10."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_new_lprs IS NOT NULL AND"
                f" (county_fips IS NULL OR year >= {first_rounded}) AND"
                " num_new_lprs % 10 <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "withheld_era_never_1_to_3",
            "description": (
                f"Before FY{first_rounded} OHSS withholds every county cell of 1-3"
                " as 'D' (NULL here), so a published county value, or an exact sum"
                " of published cells, is 0 or at least 4."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND"
                f" year < {first_rounded} AND num_new_lprs BETWEEN 1 AND 3"
            ),
            "mustBe": 0,
        },
    ]


def _partition_check(axis: str, other_axis: str) -> dict:
    """County `all` on `axis` = the sum of its parts; a NULL part forces NULL.

    One scan with conditional aggregation (never a self-join), per
    (year, county, value of `other_axis`).
    """
    return {
        "name": f"county_{axis}_total_equals_parts",
        "description": (
            f"County rows: for each year, county and {other_axis}, a published"
            f" {axis} = 'all' total has no NULL part and equals the sum of its"
            f" {axis} parts exactly. A NULL part (withheld or inexact) makes the"
            " total NULL too."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, "
            f"{other_axis}, MAX(CASE WHEN {axis} = '{ALL}' THEN num_new_lprs END)"
            f" AS total, SUM(CASE WHEN {axis} <> '{ALL}' THEN num_new_lprs END)"
            f" AS parts, COUNT(CASE WHEN {axis} <> '{ALL}' AND num_new_lprs IS"
            " NULL THEN 1 END) AS null_parts FROM {object} WHERE county_fips IS"
            f" NOT NULL GROUP BY year, county_fips, {other_axis}) WHERE total IS"
            " NOT NULL AND (null_parts > 0 OR total <> COALESCE(parts, 0))"
        ),
        "mustBe": 0,
    }


def emit_contract(
    gold: pl.DataFrame, profile: list[dict], notes: dict, eras: dict
) -> None:
    years = gold["year"]
    county_years = [(r["year"], r["county_fips"]) for r in profile]
    first_rounded = min(y for y, e in eras.items() if e in ROUNDED_ERAS)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="New Lawful Permanent Residents",
        summary=(
            "Georgians who became lawful permanent residents (green card) by"
            " fiscal year: state totals, and top counties by country and class."
        ),
        description=(
            "Number of people who obtained lawful permanent resident (LPR, green"
            " card) status while living in Georgia, by federal fiscal year, from"
            " the DHS Office of Homeland Security Statistics (OHSS). Statewide"
            " totals FY2015-FY2024 (Yearbook of Immigration Statistics 2024,"
            " Table 4) with separate country-of-birth and world-region-of-birth"
            " breakdowns for FY2024 (Supplemental Table 1); and, for the 4-7"
            " Georgia counties among the 200 U.S."
            " counties with the most new LPRs each year, FY2007-FY2024 counts by"
            " country of birth and major class of admission (OHSS Top 200"
            " Counties tables). OHSS publishes no county all-country/all-class"
            f" total; the key metric {ESTIMATE_COLUMN} carries a platform"
            " estimate there and OHSS's figures (its cells, exact sums of them,"
            " or 0 where it lists none) everywhere else; num_new_lprs is the"
            " same series without the estimates."
        ),
        usage=(
            f"Star-schema fact table. {ESTIMATE_COLUMN} is the headline column;"
            " num_new_lprs is the same series without the estimates. State rows"
            " (county_fips NULL) are the complete statewide series - filter"
            " country_of_birth, region_of_birth and class_of_admission = 'all'"
            " for Georgia's total; the FY2024 state breakdown is by"
            " country_of_birth (region_of_birth = 'all') or by region_of_birth"
            " (country_of_birth = 'all'), never both. County rows exist only for"
            " the Georgia counties"
            " in each year's top-200 list; their country x class cells are"
            " OHSS's own, and their all-country/all-class totals are platform"
            f" estimates in {ESTIMATE_COLUMN} (NULL in num_new_lprs). Most"
            " partial county 'all' totals are NULL in both. Never add counties"
            " to get a state figure. Read directly with DuckDB over Parquet."
        ),
        columns=contract_columns(notes),
        source=(
            "DHS Office of Homeland Security Statistics (OHSS) - New LPRs by"
            " State, County, Country of Birth, and Major Class of Admission (Top"
            " 200 Counties); Yearbook of Immigration Statistics 2024. County"
            " all-country/all-class totals estimated by Georgia Civic Data"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(int(years.min()), int(years.max())),
        limitations=build_limitations(profile, notes, eras),
        # D -> NULL is OHSS's withholding. A 0 is exact through the last
        # withheld-era year (FY2022) and may be a rounded 0-4 from FY2023
        # (county and state); zero_is_real is then False for boolean readers.
        suppressed_to_null=True,
        zero_is_real=False,
        zero_is_real_until_year=notes["zero_is_real_until_year"],
        quality_checks=build_quality_checks(
            county_years,
            first_rounded,
            notes["supp_table_1"],
            notes["zero_is_real_until_year"],
        ),
        default_detail="states",
        version=CONTRACT_VERSION,
        non_additive=[
            {
                "column": "county_fips",
                "reason": (
                    "Only six counties are published, some only in some years, and "
                    "every county cell is rounded (a rounded 0 can hide 1-4 people), "
                    "so county rows never add up to a Georgia figure: use the "
                    "statewide row."
                ),
            }
        ],
        search_aliases={
            "en": [
                "green cards",
                "green card holders",
                "LPR",
                "permanent residency",
                "legal immigrants",
                "new migrants",
                "family-based immigration",
                "employment green cards",
                "marriage green cards",
                "immigrant visas",
            ],
            "es": [
                "tarjeta verde",
                "green card",
                "residencia permanente",
                "residentes legales",
                "residentes permanentes",
                "inmigrantes legales",
                "migrantes nuevos",
                "inmigración familiar",
                "green card por matrimonio",
                "visas de inmigrante",
            ],
        },
    )


# =============================================================================
# 12. Pipeline
# =============================================================================


def read_bronze(manifest: TransformManifest, notes: dict) -> tuple[list, pl.DataFrame]:
    """Every bronze workbook, classified by its sheets: county cells + state rows."""
    county_frames, years, state = [], [], None
    for path in list_bronze_files(BRONZE_DIR, extensions=[".xlsx"]):
        sheets = fastexcel.read_excel(path).sheet_names
        if {TABLE4_SHEET, SUPP_SHEET} <= set(sheets):
            state = read_yearbook(path, manifest, notes)
        elif len(sheets) == 1:
            year, georgia = read_county_file(path, manifest)
            years.append(year)
            county_frames.append(georgia)
        else:
            raise ValueError(f"{path.name}: unrecognized workbook {sheets}")
    if state is None or sorted(years) != sorted(EXPECTED_FILE_PROFILE):
        raise ValueError(f"County workbooks {sorted(years)} / yearbook missing")
    return county_frames, state


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if GRID_SIZE > CATEGORICAL_BUDGET:
        raise ValueError(f"Grid {GRID_SIZE} exceeds the categorical budget")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    notes: dict = {}

    # 1. Read: one county workbook at a time (Georgia kept), then the yearbook.
    county_frames, state = read_bronze(manifest, notes)
    cells = map_county_cells(pl.concat(county_frames), manifest)
    del county_frames
    profile = assert_county_profile(cells)
    eras = dict(cells.select("year", "era").unique().iter_rows())
    notes["rounding_bias_check"] = rounding_bias_check(cells)
    notes["county_top_country"] = county_top_country(cells)

    # 2. County-total estimates, calibrated and validated (hard-fail guards).
    estimates, notes["county_total_estimate"] = county_total_estimates(cells, state)

    # 3. County grid under the publish rule (docstring), the estimate column,
    #    then gold assembly.
    grid = build_county_grid(cells)
    gold = build_gold(
        add_estimate_column(grid, estimates), add_estimate_column(state, estimates)
    )
    notes["zero_is_real_until_year"] = zero_exact_through(eras, gold)

    # 4. Manifest, export.
    manifest.add_note(
        "categorical_budget",
        {
            "country_of_birth_values_with_all": len(COUNTRY_VALUES),
            "class_of_admission_values_with_all": len(CLASS_OF_ADMISSION_VALUES),
            "product": GRID_SIZE,
            "budget": CATEGORICAL_BUDGET,
            "decision": "full 16-class detail kept (no class_group)",
            "region_of_birth_values_with_all": len(REGION_OF_BIRTH_VALUES),
            "region_of_birth": (
                "state FY2024 only, never crossed with country or class; county"
                " rows carry 'all', so the county grid is unchanged"
            ),
        },
    )
    manifest.add_note("disclosure_era_by_year", {str(y): e for y, e in eras.items()})
    manifest.add_note("county_year_profile", profile)
    manifest.add_note("null_tally", null_tally(grid))
    for key in sorted(notes):
        manifest.add_note(key, notes[key])
    manifest.add_note(
        "read_loss_by_format",
        "xlsx: each sheet read whole (pl.read_excel, all-string); each county "
        "workbook's data rows reconciled to the structure doc's per-file count",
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

    # 5. Contract.
    emit_contract(gold, profile, notes, eras)

    # 6. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height:,} rows")


if __name__ == "__main__":
    main()
