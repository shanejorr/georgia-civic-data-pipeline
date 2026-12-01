"""Transform the PEP characteristics files into resident_population_by_age_sex_race.

One row per July 1 estimate year x geography (state + 159 counties) x race
and Hispanic origin (``demographic``) x five-year age group (``age_bracket``)
x sex, carrying the Census Bureau's estimated number of residents
(``population``, the key metric). All three breakdowns carry an ``all`` total
and are crossed, so every combination is one row (456 rows per geography and
year: 8 x 19 x 3).

Measure-family verdict (§2a, from the structure doc): SINGLE TOPIC. Every
row is the same count over a different cell of one population (a subset
hierarchy). The sibling ``census/pep/resident_population`` serves the totals
for the state, counties and cities; this topic's ``all``/``all``/``all`` rows
equal its state and county rows (checked by that topic's transform).

Sources (bronze-data-structure.md), one series per July 1
(``src/etl/census/pep/_population.py``):

- 2000-2009: ``co-est00int-alldata-13.csv`` (counties) and
  ``st-est00int-alldata.csv`` (state).
- 2010-2019: ``cc-est2020int-alldata-13.csv`` and ``sc-est2020int-alldata6.csv``.
- 2020-2025: ``cc-est2025-alldata-13.csv`` and ``sc-est2025-alldata6.csv``.

Method:

- Each file is reduced to its published CELLS: 18 five-year age groups x 7
  race groups x 2 sexes per geography and year. Counties: the AGEGRP group
  rows and the ``NH{WA,BA,IA,AA,NA,TOM}_{MALE,FEMALE}`` and ``H_{MALE,FEMALE}``
  columns. State: the Georgia rows with SEX 1/2, ORIGIN 1 (by RACE) or 2
  (Hispanic, any race), single-year AGE grouped into the five-year groups
  (85 = 85 and over); the 2000s state file already has AGEGRP.
- The 2000s county file splits 0-4 into age 0 (AGEGRP 0) and 1-4 (AGEGRP 1);
  the two are added into ``under_5`` (recorded on the manifest).
- Every ``all`` row (age, sex, race, and their combinations) is the exact sum
  of the cells, recorded as derived rows. The transform then hard-fails unless
  each rebuilt total equals the published one: the county files' total age
  row and ``TOT_*`` columns, and the state files' SEX 0 and ORIGIN 0 rows.
- YEAR codes are pinned per file; the April 1 codes and the 2000s file's July
  1, 2010 code are dropped (recorded as filtered rows).

Conventions (src/etl/census/CLAUDE.md, "Non-ACS sub_topics"):

- Detail levels: state and county. Unlike the older PEP topics this table
  carries no always-NULL ``district_code`` / ``tract_geoid`` columns: the
  source has neither geography, and an always-NULL column helps no one.
- All-Utf8 reads (zero-padded FIPS), strict integer casts: the source is
  verified all-integer with no suppression, so a non-numeric cell is schema
  drift and must hard-fail.
- No §4b mask: nothing in the source is impossible (non-negative integers that
  add up exactly). Published zeros are real modeled estimates.
- Dedup tie-break is a documented no-op: the pinned year maps give each July 1
  exactly one series, so a second row per natural key cannot occur.

Usage:
    uv run python -m src.etl.census.pep.resident_population_by_age_sex_race.transform
"""

from __future__ import annotations

import itertools
import logging
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.etl.census._readers import require_columns
from src.etl.census.pep import _population as pop
from src.etl.census.pep.resident_population_by_age_sex_race.download import (
    BRONZE_DIR,
    FILES,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
from src.utils.transformers import (
    CENSUS_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    CENSUS_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

TOPIC = "resident_population_by_age_sex_race"
GOLD_DIR = Path("data/gold/census/resident_population_by_age_sex_race")

TOTAL = "all"

# Five-year age groups, in order. Codes match population_by_age's style
# (``under_5``, ``65_plus``): ``{lo}_{hi}`` inclusive, ``85_plus`` open.
AGE_BRACKETS: tuple[str, ...] = (
    "under_5",
    *(f"{lo}_{lo + 4}" for lo in range(5, 85, 5)),
    "85_plus",
)
assert len(AGE_BRACKETS) == 18

# Race and Hispanic origin: the county files' column prefixes. Hispanic is of
# any race; the six race groups are non-Hispanic. Mutually exclusive and
# exhaustive (PEP has no "some other race" group).
COUNTY_RACE_PREFIXES: dict[str, str] = {
    "NHWA": "white",
    "NHBA": "black",
    "NHIA": "native_american",
    "NHAA": "asian",
    "NHNA": "pacific_islander",
    "NHTOM": "multiracial",
    "H": "hispanic",
}
RACE_GROUPS: tuple[str, ...] = tuple(COUNTY_RACE_PREFIXES.values())

COUNTY_SEX_SUFFIXES: dict[str, str] = {"MALE": "male", "FEMALE": "female"}
SEXES: tuple[str, ...] = ("male", "female")

# State files: RACE codes for ORIGIN 1 (not Hispanic); ORIGIN 2 is Hispanic of
# any race.
STATE_RACE_CODES: dict[str, str] = {
    "1": "white",
    "2": "black",
    "3": "native_american",
    "4": "asian",
    "5": "pacific_islander",
    "6": "multiracial",
}
STATE_SEX_CODES: dict[str, str] = {"1": "male", "2": "female"}
ORIGIN_NOT_HISPANIC = "1"
ORIGIN_HISPANIC = "2"

# The newer county files' AGEGRP: 0 total, 1 = 0-4, ..., 18 = 85+. The 2000s
# county file: 99 total, 0 = age 0, 1 = 1-4, 2 = 5-9, ..., 18 = 85+ (0 and 1
# are added into under_5). The 2000s STATE file uses the newer coding.
AGEGRP_NEW: dict[str, str] = {str(i + 1): b for i, b in enumerate(AGE_BRACKETS)}
AGEGRP_2000S_COUNTY: dict[str, str] = {
    "0": "under_5",
    "1": "under_5",
    **{str(i + 1): b for i, b in enumerate(AGE_BRACKETS) if i > 0},
}


@dataclass(frozen=True)
class SourceEra:
    """One series' pinned county and state files and their codes."""

    series: pop.Series
    county_file: str
    county_year_codes: dict[str, int]  # YEAR code -> July 1 year served
    county_total_agegrp: str
    county_agegrp_map: dict[str, str]
    state_file: str
    state_age_column: str  # "AGE" (single years) or "AGEGRP"


def _codes(first_code: int, series: pop.Series) -> dict[str, int]:
    return {str(first_code + i): y for i, y in enumerate(series.years)}


S2000, S2010, S2020 = pop.SERIES
ERAS: tuple[SourceEra, ...] = (
    # 2000s: YEAR 2 = July 1, 2000 ... 11 = July 1, 2009. Dropped: 1 (April 1,
    # 2000 base), 12 (April 1, 2010 census), 13 (July 1, 2010: the 2010s
    # series serves that date).
    SourceEra(
        S2000,
        "co-est00int-alldata-13.csv",
        _codes(2, S2000),
        "99",
        AGEGRP_2000S_COUNTY,
        "st-est00int-alldata.csv",
        "AGEGRP",
    ),
    # 2010s: YEAR 2 = July 1, 2010 ... 11 = July 1, 2019. Dropped: 1 (April 1,
    # 2010 base), 12 (April 1, 2020 census).
    SourceEra(
        S2010,
        "cc-est2020int-alldata-13.csv",
        _codes(2, S2010),
        "0",
        AGEGRP_NEW,
        "sc-est2020int-alldata6.csv",
        "AGE",
    ),
    # Vintage 2025: YEAR 2 = July 1, 2020 ... 7 = July 1, 2025. Dropped: 1
    # (April 1, 2020 base).
    SourceEra(
        S2020,
        "cc-est2025-alldata-13.csv",
        _codes(2, S2020),
        "0",
        AGEGRP_NEW,
        "sc-est2025-alldata6.csv",
        "AGE",
    ),
)
assert tuple(y for e in ERAS for y in e.county_year_codes.values()) == pop.SERVED_YEARS
assert {f.name for f in FILES} >= {e.county_file for e in ERAS} | {
    e.state_file for e in ERAS
}

AXES = ("demographic", "age_bracket", "sex")
CELL_COLUMNS = ["year", "county_fips", *AXES, "population", "detail_level"]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "demographic",
    "age_bracket",
    "sex",
    "population",
    "detail_level",
]
TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "demographic": pl.Utf8,
    "age_bracket": pl.Utf8,
    "sex": pl.Utf8,
    "population": pl.Int64,
    "detail_level": pl.Utf8,
}
METRIC_COLUMNS = ["population"]
NATURAL_KEYS = ["year", "county_fips", *AXES]
DEDUP_KEYS = {
    "state": ["year", *AXES],
    "county": ["year", "county_fips", *AXES],
}

ROWS_PER_GEOGRAPHY_YEAR = (
    (len(RACE_GROUPS) + 1) * (len(AGE_BRACKETS) + 1) * (len(SEXES) + 1)
)
NUM_COUNTIES = 159


def _partition_check(axis: str, n_parts: int) -> dict:
    """Quality check: an axis's non-``all`` values add up to its ``all`` row."""
    others = [c for c in ("year", "county_fips", *AXES) if c != axis]
    group = ", ".join(others)
    return {
        "name": f"{axis}_groups_sum_to_all",
        "description": (
            f"Partition: within every group of the other columns, the {n_parts} "
            f"{axis} values other than 'all' add up EXACTLY to the {axis} = "
            "'all' row (no tolerance; the Census publishes whole-person counts "
            "that add up)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {group},"
            f" MAX(CASE WHEN {axis} = 'all' THEN population END) AS total,"
            f" SUM(CASE WHEN {axis} <> 'all' THEN population END) AS parts,"
            f" COUNT(CASE WHEN {axis} <> 'all' THEN 1 END) AS n_parts"
            f" FROM {{object}} GROUP BY {group})"
            f" WHERE total IS NULL OR n_parts <> {n_parts} OR parts <> total"
        ),
        "mustBe": 0,
    }


QUALITY_CHECKS = [
    {
        "name": "counties_sum_to_state_every_cell",
        "description": (
            "Strict partition: for every year, race group, age group and sex "
            "(totals included), the 159 county rows add up EXACTLY to the state "
            "row (county_fips IS NULL). The state rows come from the Census "
            "Bureau's state files and the county rows from its county files, so "
            "this checks one against the other."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, demographic, age_bracket, sex,"
            " MAX(CASE WHEN county_fips IS NULL THEN population END) AS state_row,"
            " SUM(CASE WHEN county_fips IS NOT NULL THEN population END) AS county_sum,"
            " COUNT(CASE WHEN county_fips IS NOT NULL THEN 1 END) AS n_counties"
            " FROM {object} GROUP BY year, demographic, age_bracket, sex)"
            f" WHERE state_row IS NULL OR n_counties <> {NUM_COUNTIES}"
            " OR county_sum <> state_row"
        ),
        "mustBe": 0,
    },
    _partition_check("demographic", len(RACE_GROUPS)),
    _partition_check("age_bracket", len(AGE_BRACKETS)),
    _partition_check("sex", len(SEXES)),
    {
        "name": "every_combination_present",
        "description": (
            f"Shape: every geography and year carries all {ROWS_PER_GEOGRAPHY_YEAR} "
            "combinations of race group, age group and sex (8 x 19 x 3, totals "
            "included), so a missing cell surfaces as a failure."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, COUNT(*) AS n"
            " FROM {object} GROUP BY year, county_fips)"
            f" WHERE n <> {ROWS_PER_GEOGRAPHY_YEAR}"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_state_and_159_counties_per_year",
        "description": (
            "Shape: every year has exactly one state (county_fips IS NULL) and "
            "159 counties."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(DISTINCT county_fips) AS n_counties,"
            " COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS n_state_rows"
            " FROM {object} GROUP BY year)"
            f" WHERE n_counties <> {NUM_COUNTIES}"
            f" OR n_state_rows <> {ROWS_PER_GEOGRAPHY_YEAR}"
        ),
        "mustBe": 0,
    },
    {
        "name": "population_never_null",
        "description": (
            "PEP publishes every cell with no suppression, so a NULL population "
            "can only be a transform defect."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE population IS NULL",
        "mustBe": 0,
    },
]

LIMITATIONS = (
    pop.OPENING + "Figures can step at 2019-2020, where the 2010s series hands over to "
    "Vintage 2025 and its revised census base (Tattnall County +5.8%, the "
    "state's under-5 count +2.9%); do not read that change as growth. Age is "
    "in five-year groups only, so 'under 18' cannot be computed exactly. "
    + pop.SERIES_LIMITATIONS
    + "For under-5 the Vintage 2025 base is 4.6% above the 2020 Census count "
    "(643,356 vs 614,906 statewide), so under-5 figures step up about 3% from "
    "2019 to 2020 while other age groups move smoothly across 2019-2020. "
    "Race and ethnicity follow the 1997 federal standard: Hispanic or Latino "
    "(of any race) and six non-Hispanic groups (White, Black, American Indian "
    "and Alaska Native, Asian, Native Hawaiian and Other Pacific Islander, two "
    "or more races) that add up to the total. There is no 'some other race' "
    "group, so these groups differ slightly from the ACS population_by_race "
    "topic's. A future vintage on the 2024 federal standard (with a Middle "
    "Eastern or North African group) will change the race groups. Age comes "
    "in five-year groups only, so 'under 18' cannot be computed exactly (age "
    "18 falls inside 15-19); bands on five-year lines (65 and over) can be "
    "summed from the groups. Small counties have small cells (often 0 for "
    "smaller race groups at older ages); every cell is a model estimate and "
    "small ones are less reliable. Race is self-reported in the census and "
    "carried forward by the model. State and county only: the Census Bureau "
    "publishes no age, sex or race estimates for cities and towns (the "
    "sibling resident_population topic has city and town totals). The state "
    "and county totals equal resident_population's."
)

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": pop.LAST_YEAR,
        "description": (
            "Estimate year: the population on July 1 of this year. "
            f"{pop.FIRST_YEAR}-2019 are final intercensal estimates; "
            f"2020-{pop.LAST_YEAR} are Vintage {pop.VINTAGE} postcensal "
            "estimates."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (state 13 + county). Populated on county "
            "rows; NULL on the state rows."
        ),
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": [TOTAL, *RACE_GROUPS],
        "example": "black",
        "description": (
            "Race and Hispanic origin: 'hispanic' (Hispanic or Latino, of any "
            "race), the non-Hispanic race groups 'white', 'black', "
            "'native_american' (American Indian and Alaska Native), 'asian', "
            "'pacific_islander' (Native Hawaiian and Other Pacific Islander), "
            "'multiracial' (two or more races), or 'all'. The seven groups do "
            "not overlap and add up to 'all'."
        ),
    },
    {
        "name": "age_bracket",
        "type": "string",
        "nullable": False,
        "validValues": [TOTAL, *AGE_BRACKETS],
        "example": "65_69",
        "description": (
            "Five-year age group: 'under_5', '5_9', '10_14', ..., '80_84', "
            "'85_plus', or 'all' (all ages). The 18 groups do not overlap and "
            "add up to 'all'. Sum groups for wider bands that start and end on "
            "five-year lines (65 and over = '65_69' through '85_plus'); 'under "
            "18' cannot be made exactly, as age 18 is inside '15_19'."
        ),
    },
    {
        "name": "sex",
        "type": "string",
        "nullable": False,
        "validValues": [TOTAL, *SEXES],
        "example": "female",
        "description": "Sex: 'male', 'female', or 'all' (both). Male + female = all.",
    },
    {
        "name": "population",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "label": "Population",
        "example": 12345,
        "null_meaning": ("Never NULL: PEP publishes every cell, with no suppression."),
        "short_description": (
            "Estimated number of residents on July 1 in this age, sex and race group."
        ),
        "description": (
            "Estimated resident population on July 1 of the year in the row's "
            "race group, age group and sex (any of them may be 'all'), as "
            "published by the Census Bureau's Population Estimates Program. "
            "Modeled from the census, births, deaths and migration; no margin "
            "of error is published. Totals ('all' rows) are exact sums of the "
            "published cells and equal the Census Bureau's own totals."
        ),
    },
]


def _read(path: Path, year: int, era: str, manifest: TransformManifest) -> pl.DataFrame:
    df, loss = read_bronze_file(
        path, infer_schema_length=0, return_loss=True, encoding="utf8-lossy"
    )
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, year, era, df.height, df.columns)
    return df


def _to_int(col: str) -> pl.Expr:
    return pl.col(col).cast(pl.Int64, strict=True)


def county_cells(
    era: SourceEra, manifest: TransformManifest
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Return (cells, published totals) for one series' county file.

    Cells: one row per (year, county, race group, age group, sex). Published
    totals: per (year, county), the total age row's TOT_POP and race-sex
    columns, used only to check the rebuilt totals.
    """
    path = BRONZE_DIR / era.county_file
    df = _read(path, era.series.first_year, era.series.key, manifest)
    cell_cols = [f"{p}_{s}" for p in COUNTY_RACE_PREFIXES for s in COUNTY_SEX_SUFFIXES]
    total_cols = ["TOT_POP", "TOT_MALE", "TOT_FEMALE"]
    require_columns(
        df,
        ["SUMLEV", "STATE", "COUNTY", "YEAR", "AGEGRP", *cell_cols, *total_cols],
        path.name,
    )

    if set(df["SUMLEV"].unique()) != {"050"} or set(df["STATE"].unique()) != {
        pop.GEORGIA_STATE_FIPS
    }:
        raise ValueError(f"{path.name}: expected Georgia county rows (SUMLEV 050) only")
    counties = df["COUNTY"].n_unique()
    if counties != NUM_COUNTIES:
        raise ValueError(f"{path.name}: {counties} counties, expected {NUM_COUNTIES}")

    # Pinned YEAR map: unmapped codes are the April 1 base/census columns (and
    # the 2000s file's July 1, 2010, served from the 2010s series instead).
    all_codes = set(df["YEAR"].unique())
    dropped_codes = sorted(all_codes - set(era.county_year_codes), key=int)
    missing_codes = set(era.county_year_codes) - all_codes
    if missing_codes:
        raise ValueError(f"{path.name}: YEAR codes missing: {sorted(missing_codes)}")
    dropped = df.filter(~pl.col("YEAR").is_in(list(era.county_year_codes)))
    df = df.filter(pl.col("YEAR").is_in(list(era.county_year_codes))).with_columns(
        year=pl.col("YEAR").replace_strict(
            era.county_year_codes, return_dtype=pl.Int32
        ),
        county_fips=pl.col("STATE") + pl.col("COUNTY"),
    )
    manifest.add_note(
        f"{era.county_file}_dropped_year_codes",
        {
            "codes": dropped_codes,
            "rows": dropped.height,
            "reason": (
                "April 1 base/census dates, or July 1, 2010 served by the 2010s series"
            ),
        },
    )
    manifest.record_filtered(
        era.series.first_year,
        dropped.height,
        f"{era.county_file}: YEAR codes {dropped_codes} not served",
    )

    agegrp_codes = set(df["AGEGRP"].unique())
    expected_codes = set(era.county_agegrp_map) | {era.county_total_agegrp}
    if agegrp_codes != expected_codes:
        raise ValueError(
            f"{path.name}: AGEGRP codes {sorted(agegrp_codes)} != "
            f"{sorted(expected_codes)}"
        )

    totals = df.filter(pl.col("AGEGRP") == era.county_total_agegrp).select(
        "year", "county_fips", *[_to_int(c).alias(c) for c in [*total_cols, *cell_cols]]
    )

    groups = df.filter(pl.col("AGEGRP") != era.county_total_agegrp).with_columns(
        age_bracket=pl.col("AGEGRP").replace_strict(era.county_agegrp_map)
    )
    # Keys carry the file and code system: AGEGRP 1 means 1-4 in the 2000s
    # county file but 0-4 elsewhere, and the state files use single-year AGE
    # codes, so bare numeric keys would overwrite each other in the manifest.
    key = f"{era.county_file}: AGEGRP "
    manifest.record_categorical(
        "age_bracket",
        {key + k: v for k, v in era.county_agegrp_map.items()},
        groups.select(pl.lit(key) + pl.col("AGEGRP")).to_series(),
        groups["age_bracket"],
    )
    for year in era.series.years:
        manifest.record_bronze(year, groups.filter(pl.col("year") == year).height)

    long = pl.concat(
        [
            groups.select(
                "year",
                "county_fips",
                pl.lit(f"{prefix}_{suffix}").alias("source_column"),
                pl.lit(race).alias("demographic"),
                "age_bracket",
                pl.lit(sex).alias("sex"),
                _to_int(f"{prefix}_{suffix}").alias("population"),
            )
            for prefix, race in COUNTY_RACE_PREFIXES.items()
            for suffix, sex in COUNTY_SEX_SUFFIXES.items()
        ]
    )
    col_map = {
        f"{p}_{s}": f"{r} / {x}"
        for p, r in COUNTY_RACE_PREFIXES.items()
        for s, x in COUNTY_SEX_SUFFIXES.items()
    }
    manifest.record_categorical(
        "demographic",
        {
            f"{p}_{s}": r
            for p, r in COUNTY_RACE_PREFIXES.items()
            for s in COUNTY_SEX_SUFFIXES
        },
        long["source_column"],
        long["demographic"],
    )
    manifest.record_categorical(
        "sex",
        {
            f"{p}_{s}": x
            for p in COUNTY_RACE_PREFIXES
            for s, x in COUNTY_SEX_SUFFIXES.items()
        },
        long["source_column"],
        long["sex"],
    )
    manifest.add_note(f"{era.county_file}_cell_columns", col_map)

    # The 2000s file's age 0 and 1-4 rows share 'under_5': add them (an
    # aggregation of two published cells, never a dedup).
    n_before = long.height
    cells = long.group_by("year", "county_fips", *AXES).agg(pl.col("population").sum())
    if n_before != cells.height:
        manifest.add_note(
            f"{era.county_file}_under_5_aggregation",
            {
                "rows_before": n_before,
                "rows_after": cells.height,
                "reason": "AGEGRP 0 (age 0) + AGEGRP 1 (ages 1-4) = under_5",
            },
        )
    return cells.with_columns(pl.lit("county").alias("detail_level")), totals


def state_cells(
    era: SourceEra, manifest: TransformManifest
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Return (cells, published totals) for one series' state file (Georgia).

    Cells: one row per (year, race group, age group, sex). Published totals:
    per (year, age group, demographic) the SEX 0 rows, and per (year, age
    group, sex) the ORIGIN 0 rows summed over race, used only to check the
    rebuilt totals.
    """
    path = BRONZE_DIR / era.state_file
    df = _read(path, era.series.first_year, era.series.key, manifest)
    pop_cols = [f"POPESTIMATE{y}" for y in era.series.years]
    require_columns(
        df,
        ["STATE", "SEX", "ORIGIN", "RACE", era.state_age_column, *pop_cols],
        path.name,
    )
    ga = df.filter(pl.col("STATE") == pop.GEORGIA_STATE_FIPS)
    manifest.add_note(
        f"{era.state_file}_georgia_filter",
        {"national_rows": df.height, "georgia_rows": ga.height},
    )

    if era.state_age_column == "AGE":
        ages = ga["AGE"].cast(pl.Int32, strict=True)
        if set(ages.unique()) != set(range(86)):
            raise ValueError(f"{path.name}: AGE values are not 0-85")
        ga = ga.with_columns(
            age_bracket=pl.col("AGE")
            .cast(pl.Int32)
            .floordiv(5)
            .clip(upper_bound=17)
            .replace_strict(dict(enumerate(AGE_BRACKETS)), return_dtype=pl.Utf8)
        )
        key = f"{era.state_file}: AGE "
        manifest.record_categorical(
            "age_bracket",
            {key + str(a): AGE_BRACKETS[min(a // 5, 17)] for a in range(86)},
            ga.select(pl.lit(key) + pl.col("AGE")).to_series(),
            ga["age_bracket"],
        )
    else:
        # 2000s state file: AGEGRP 0 = total, 1-18 = the five-year groups.
        ga = ga.filter(pl.col("AGEGRP") != "0").with_columns(
            age_bracket=pl.col("AGEGRP").replace_strict(AGEGRP_NEW)
        )
        key = f"{era.state_file}: AGEGRP "
        manifest.record_categorical(
            "age_bracket",
            {key + k: v for k, v in AGEGRP_NEW.items()},
            ga.select(pl.lit(key) + pl.col("AGEGRP")).to_series(),
            ga["age_bracket"],
        )
        if "RACE" in ga.columns:
            ga = ga.filter(pl.col("RACE") != "0")  # 0 = all races (a published total)

    long = pl.concat(
        [
            ga.select(
                pl.lit(year, dtype=pl.Int32).alias("year"),
                "SEX",
                "ORIGIN",
                "RACE",
                "age_bracket",
                _to_int(f"POPESTIMATE{year}").alias("population"),
            )
            for year in era.series.years
        ]
    )

    # Published totals for the check: SEX 0 (both sexes) by origin-race, and
    # ORIGIN 0 (all origins) by sex.
    sex_total = (
        long.filter((pl.col("SEX") == "0") & (pl.col("ORIGIN") != "0"))
        .with_columns(demographic=_state_demographic())
        .group_by("year", "age_bracket", "demographic")
        .agg(pl.col("population").sum())
    )
    origin_total = (
        long.filter((pl.col("ORIGIN") == "0") & (pl.col("SEX") != "0"))
        .with_columns(sex=pl.col("SEX").replace_strict(STATE_SEX_CODES))
        .group_by("year", "age_bracket", "sex")
        .agg(pl.col("population").sum())
    )

    cells_src = long.filter(
        (pl.col("SEX") != "0") & (pl.col("ORIGIN") != "0")
    ).with_columns(
        demographic=_state_demographic(),
        sex=pl.col("SEX").replace_strict(STATE_SEX_CODES),
    )
    manifest.record_categorical(
        "demographic",
        {
            **{
                f"ORIGIN {ORIGIN_NOT_HISPANIC} RACE {k}": v
                for k, v in STATE_RACE_CODES.items()
            },
            **{
                f"ORIGIN {ORIGIN_HISPANIC} RACE {k}": "hispanic"
                for k in STATE_RACE_CODES
            },
        },
        cells_src.select(pl.format("ORIGIN {} RACE {}", "ORIGIN", "RACE")).to_series(),
        cells_src["demographic"],
    )
    manifest.record_categorical(
        "sex", STATE_SEX_CODES, cells_src["SEX"], cells_src["sex"]
    )

    # Single years of age (and Hispanic of every race) collapse into the
    # five-year, seven-group cells: a sum of published cells.
    cells = cells_src.group_by("year", *AXES).agg(pl.col("population").sum())
    for year in era.series.years:
        manifest.record_bronze(year, cells.filter(pl.col("year") == year).height)
    manifest.add_note(
        f"{era.state_file}_aggregation",
        {
            "georgia_rows": ga.height,
            "cells_per_year": cells.height // len(era.series.years),
            "reason": (
                "single years of age summed into five-year groups; Hispanic of every "
                "race summed"
            ),
        },
    )
    cells = cells.with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )
    return cells, pl.concat(
        [
            sex_total.with_columns(kind=pl.lit("sex_total")),
            origin_total.with_columns(kind=pl.lit("origin_total")),
        ],
        how="diagonal",
    )


def _state_demographic() -> pl.Expr:
    return (
        pl.when(pl.col("ORIGIN") == ORIGIN_HISPANIC)
        .then(pl.lit("hispanic"))
        .when(pl.col("ORIGIN") == ORIGIN_NOT_HISPANIC)
        .then(pl.col("RACE").replace_strict(STATE_RACE_CODES))
        .otherwise(pl.lit(None, dtype=pl.Utf8))
    )


def add_totals(cells: pl.DataFrame) -> pl.DataFrame:
    """Every combination of 'all' over the three axes, summed from the cells."""
    expected = len(RACE_GROUPS) * len(AGE_BRACKETS) * len(SEXES)
    per_geo = cells.group_by("year", "county_fips").len()
    if per_geo["len"].min() != expected or per_geo["len"].max() != expected:
        raise ValueError(f"expected {expected} cells per geography and year")
    frames = [cells]
    for k in range(1, len(AXES) + 1):
        for totaled in itertools.combinations(AXES, k):
            kept = [a for a in AXES if a not in totaled]
            frames.append(
                cells.group_by("year", "county_fips", "detail_level", *kept)
                .agg(pl.col("population").sum())
                .with_columns([pl.lit(TOTAL).alias(a) for a in totaled])
                .select(CELL_COLUMNS)
            )
    return pl.concat([f.select(CELL_COLUMNS) for f in frames])


def check_county_totals(
    gold: pl.DataFrame, totals: pl.DataFrame, era: SourceEra
) -> None:
    """Rebuilt county totals must equal the file's own total age row."""
    g = gold.filter(
        (pl.col("detail_level") == "county") & (pl.col("age_bracket") == TOTAL)
    )
    checks = {
        "TOT_POP": (TOTAL, TOTAL),
        "TOT_MALE": (TOTAL, "male"),
        "TOT_FEMALE": (TOTAL, "female"),
        **{
            f"{p}_{s}": (r, x)
            for p, r in COUNTY_RACE_PREFIXES.items()
            for s, x in COUNTY_SEX_SUFFIXES.items()
        },
    }
    bad = []
    for col, (race, sex) in checks.items():
        rebuilt = g.filter(
            (pl.col("demographic") == race) & (pl.col("sex") == sex)
        ).select("year", "county_fips", pl.col("population").alias("rebuilt"))
        j = totals.select("year", "county_fips", col).join(
            rebuilt, on=["year", "county_fips"], how="full", coalesce=True
        )
        n = j.filter(
            pl.col(col).is_null()
            | pl.col("rebuilt").is_null()
            | (pl.col(col) != pl.col("rebuilt"))
        ).height
        if n:
            bad.append((col, n))
    if bad:
        raise ValueError(
            f"{era.county_file}: rebuilt totals differ from the published total row: "
            f"{bad}"
        )


def check_state_totals(
    gold: pl.DataFrame, published: pl.DataFrame, era: SourceEra
) -> None:
    """Rebuilt state totals must equal the state file's SEX 0 / ORIGIN 0 rows."""
    st = gold.filter(pl.col("detail_level") == "state")
    sex_rebuilt = st.filter(
        (pl.col("sex") == TOTAL)
        & (pl.col("age_bracket") != TOTAL)
        & (pl.col("demographic") != TOTAL)
    )
    sex_pub = published.filter(pl.col("kind") == "sex_total").select(
        "year", "age_bracket", "demographic", "population"
    )
    origin_rebuilt = st.filter(
        (pl.col("demographic") == TOTAL)
        & (pl.col("age_bracket") != TOTAL)
        & (pl.col("sex") != TOTAL)
    )
    origin_pub = published.filter(pl.col("kind") == "origin_total").select(
        "year", "age_bracket", "sex", "population"
    )
    for name, rebuilt, pub, keys in [
        ("SEX 0", sex_rebuilt, sex_pub, ["year", "age_bracket", "demographic"]),
        ("ORIGIN 0", origin_rebuilt, origin_pub, ["year", "age_bracket", "sex"]),
    ]:
        j = pub.join(
            rebuilt.select(*keys, pl.col("population").alias("rebuilt")),
            on=keys,
            how="full",
            coalesce=True,
        )
        n = j.filter(
            pl.col("population").is_null()
            | pl.col("rebuilt").is_null()
            | (pl.col("population") != pl.col("rebuilt"))
        ).height
        if n or j.height == 0:
            raise ValueError(
                f"{era.state_file}: rebuilt totals differ from the published {name} "
                f"rows ({n} cells)"
            )
    logger.info(
        f"{era.state_file}: rebuilt totals equal the published SEX 0 and ORIGIN 0 rows"
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames: list[pl.DataFrame] = []
    for era in ERAS:
        logger.info(f"{era.series.label}: {era.county_file} + {era.state_file}")
        c_cells, c_totals = county_cells(era, manifest)
        s_cells, s_totals = state_cells(era, manifest)
        era_gold = add_totals(
            pl.concat([c_cells.select(CELL_COLUMNS), s_cells.select(CELL_COLUMNS)])
        )
        check_county_totals(era_gold, c_totals, era)
        check_state_totals(era_gold, s_totals, era)
        n_cells = c_cells.height + s_cells.height
        for year in era.series.years:
            n_year = era_gold.filter(pl.col("year") == year).height
            n_cells_year = (
                c_cells.filter(pl.col("year") == year).height
                + s_cells.filter(pl.col("year") == year).height
            )
            manifest.record_derived(
                year,
                n_year - n_cells_year,
                "'all' totals (age, sex, race and their combinations) summed from "
                "published cells",
            )
        logger.info(f"{era.series.key}: {n_cells:,} cells -> {era_gold.height:,} rows")
        frames.append(era_gold)

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is a no-op by construction (each July 1 comes from one series
    # via the pinned YEAR maps); the explicit sort_col keeps it documented.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="population")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # No §4b mask: every value is a non-negative integer and the partitions
    # add up exactly (module docstring).

    spike = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike.details}")
    validate_output(combined, required_non_null=["year", "population"])
    combined = combined.sort("year", "detail_level", "county_fips", *AXES)
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=CENSUS_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="Population by Age, Sex, and Race (Census Estimates)",
        summary=(
            "Yearly July 1 population of Georgia and each county by five-year "
            "age group, sex, and race and ethnicity, from the Census Bureau's "
            f"official estimates, {pop.FIRST_YEAR}-{pop.LAST_YEAR}."
        ),
        description=(
            "The U.S. Census Bureau's official estimates of how many people "
            "lived in Georgia and each of its 159 counties on July 1 of each "
            f"year, {pop.FIRST_YEAR} to {pop.LAST_YEAR}, by five-year age group, "
            "sex, and race and Hispanic origin, crossed: every combination is "
            "one row ('Black women aged 65 to 69 in Dougherty County'), and "
            "each breakdown has an 'all' total. From the Population Estimates "
            "Program (PEP): final intercensal estimates for 2000-2019 and the "
            f"Vintage {pop.VINTAGE} estimates for 2020 on. Use this topic for "
            "annual state and county population by age, sex or race; use "
            "resident_population for city and town totals, and the ACS "
            "population_by_age and population_by_race topics to compare with "
            "school districts or census tracts."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Census Bureau, Population Estimates Program: county and state "
            "characteristics files (CO-EST00INT-ALLDATA, ST-EST00INT-ALLDATA, "
            "CC-EST2020INT-ALLDATA, SC-EST2020INT-ALLDATA6, "
            f"CC-EST{pop.VINTAGE}-ALLDATA, "
            f"SC-EST{pop.VINTAGE}-ALLDATA6)"
        ),
        source_url="https://www.census.gov/programs-surveys/popest.html",
        update_frequency="annual",
        year_range=(pop.FIRST_YEAR, pop.LAST_YEAR),
        limitations=LIMITATIONS,
        usage=(
            "Star-schema fact table at state and county grain. Join the "
            "counties dimension on county_fips (NULL on state rows) and the "
            "demographics dimension on demographic. Every breakdown has an "
            "'all' total: pin the ones you are not breaking down to 'all' (a "
            "county's total population is demographic = 'all', age_bracket = "
            "'all', sex = 'all'), and never add an 'all' row to its parts."
        ),
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "official population estimates",
                "population pyramid",
                "age and sex breakdown",
                "racial and ethnic makeup",
                "how many older adults",
                "how many children",
                "men and women",
                "Hispanic or Latino population",
                "annual population by race",
            ],
            "es": [
                "estimaciones oficiales de población",
                "pirámide de población",
                "población por edad y sexo",
                "composición racial y étnica",
                "personas mayores",
                "cuántos niños",
                "hombres y mujeres",
                "población hispana o latina",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
