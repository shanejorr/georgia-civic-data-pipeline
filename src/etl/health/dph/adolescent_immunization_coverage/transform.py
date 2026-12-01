"""Transform DPH's Adolescent Immunization Reports into gold.

Topic ``health/dph/adolescent_immunization_coverage``: the share of Georgia
adolescents aged 13-17 up to date on each recommended vaccine and on DPH's
adolescent series, from all records of the five birth
years in the Georgia Registry of Immunization Transactions and Services
(GRITS), report years 2018-2025: statewide (all adolescents, and one-way
breakdowns by race, ethnicity, birth year and insurance type) and by county
(all adolescents only).

Bronze: ``data/bronze/health/dph/adolescent_immunization_coverage/Adolescent
Immunization Report {YYYY}.html``, one self-contained R flexdashboard page per
report year (structure doc + catalog entry B5 of
``docs/health-data-sources.md``). The tables are DT htmlwidgets and the
statewide figures a plotly bar chart, embedded as JSON and read with the
shared ``src/etl/health/dph/_immunization.py`` (``read_report``,
``DTTable.to_frame``, ``BarChart.to_frame``, ``chart_n``,
``percent_to_proportion``, ``count_from_display``), which the sibling
``child_immunization_coverage`` uses too. The expected files are pinned to the
downloader's ``YEARS``; a missing or extra report stops the run.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): every figure is the share of one cohort up to date on a
vaccine. The nine vaccine columns are same-event variants (criterion 4),
unpivoted to a ``vaccine`` grain categorical; the cohort count is the key
metric's published denominator (criterion 2).

Key metric (§4c): ``pct_up_to_date`` (``proportion``, DPH's percent / 100,
published to 0.1 percentage point), with ``vaccine`` a required single-select
whose alphabetical default, ``adolescent_series``, is the headline.
``num_adolescents`` ("Total by ...", and N in the Georgia Totals chart title
for the statewide all row) is its ``metric_component`` denominator. The number
up to date is never published, so no numerator is stored (a count rebuilt as
count x rounded percent would be our estimate presented as data).

Grain and breakdowns. Statewide rows carry one-way breakdowns, each crossed
with nothing else: four categoricals ``race``, ``ethnicity``, ``birth_year``,
``insurance_type``, each with an ``all`` total; a row has at most one of them
off ``all``, and the all-``all`` row is the Georgia total (from the chart).
County rows are all adolescents only (all four ``all``).

- Race / ethnicity: DPH reports race regardless of ethnicity (race-alone
  groups that include Hispanic adolescents, plus Other Race and Unknown) and
  ethnicity in a separate table; the cross is not published. The demographics
  dimension's race codes follow the platform convention (``hispanic`` of any
  race, the others non-Hispanic) and it has no not-Hispanic or ethnicity-
  unknown code, so mapping DPH's groups onto the shared ``demographic`` FK
  would mislabel Hispanic White adolescents as ``white``. Both axes are
  topic-specific categoricals instead (the census ``race_iteration``
  precedent), and the topic has no ``demographic`` column. Within ``race`` the
  seven groups split the cohort (they sum to N every year), so the column is
  additive. Asian / Pacific Islander: the split pair (``asian``,
  ``pacific_islander``), no combined bucket (§5b).
- Birth year: kept as published (a string, five per report, year-17 to
  year-13), the age at year end being year - birth_year. It follows one birth
  cohort across reports.
- Insurance type: "Any Public Insurance" (at least one dose publicly covered)
  overlaps "Only Public" and "Multiple Insurance Types"; the other six types
  split the cohort exactly. Declared ``non_additive``.

Geography. County names (capitals) -> FIPS via ``add_county_fips``; all 159
resolve, the name map is the ``county_fips`` categorical. DPH's UNKNOWN county
(no Georgia address in GRITS, 50-58% of each cohort) has no FIPS: its row is
left out of the county rows (``record_filtered``) and counted in every
statewide row. The district table is left out (health district is not a
geography level in this domain, src/etl/health/CLAUDE.md); it is read only to
check that its totals reconcile.

County flag. DPH stars a county whose GRITS count is at least 20% off the
expected population. Its note says "children aged 19 through 35 months" (a
template error carried from the child report): against an ACS estimate of
the county's 13-17 population (5/13 of ages 5-17, 2020-2024), the flag agrees
with "at least 20% off" for 154 of 159 counties in the 2024 report and only
130 when compared with children 19-35 months (checked 2026-10-28). Kept as
``is_population_mismatch`` (boolean, ``exclude_from_grain``: an attribute
of the county's row, not a breakdown), NULL on statewide rows.

Reconciliation (hard-fails, recorded as manifest note
``state_reconciliation``): for every year, the race, ethnicity, birth-year,
insurance (without Any Public), district and county (with UNKNOWN) totals all
equal N in the chart title and in every table caption; each partition's
count-weighted percent is within 0.1 percentage point of the chart's value
for every vaccine (both are rounded to 0.1 point); Only Public <= Any Public
<= Only Public + Multiple Insurance Types; and the methods text names the
cohort's birth dates, ages and record count.

Read loss: no CSV reader applies (``read_bronze_file`` reads CSV/XLS/XLSX);
each DT table's ``to_frame`` returns the census-reader style loss dict (a
ragged widget raises), recorded per table as ``{file} [{section}]``. Bronze
rows per year are table rows (201) plus one for the chart's statewide row;
gold rows = (bronze rows - 20 filtered) x 9 vaccines.

Casts are strict (``percent_to_proportion`` / ``count_from_display``): DPH
suppresses nothing (the smallest county cohort is 44), so a non-numeric cell
is a source change and stops the run; the contract says so
(``suppressed_to_null=False``).

Dedup tie-break: a documented no-op. One report per year, each row once
(asserted by the collision guard and grain uniqueness); were a key ever
repeated with equal metrics, ``sort_col="num_adolescents"`` keeps the larger
cohort.

§4b masks: none. Every percent is within 0-100 and every count positive
(checked; a violation stops the run), and the adolescent series never exceeds
any vaccine it contains that has the same dose count (Tdap, IPV, MMR,
varicella, MenACWY).

Quality checks authored (§15b): statewide partitions sum to the Georgia
count, partition count-weighted shares match the Georgia share within 0.1
point, Any Public Insurance between its bounds, county counts below the
state's, one cohort count per group across the nine vaccines, nine vaccines
per group, at most one breakdown per statewide row and none on county rows,
birth years within the cohort, 159 counties a year, the series bound, the
flag on county rows only and one value per county-year, metrics never
NULL, year >= 2000, no tract rows. Each was checked to fail on a tampered
copy of the gold (a race count +1, a flag flipped on one vaccine row, the
series above Tdap, a 1999 birth year, two breakdowns on one row, a county
dropped).

Usage:
    uv run python -m src.etl.health.dph.adolescent_immunization_coverage.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.dph._immunization import (
    ImmunizationReport,
    chart_n,
    count_from_display,
    percent_to_proportion,
    read_report,
)
from src.etl.health.dph.download import LANDING_PAGE, REPORTS, YEARS
from src.utils.crosswalks import add_county_fips
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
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
    HEALTH_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "adolescent_immunization_coverage"
BRONZE_DIR = Path("data/bronze/health/dph/adolescent_immunization_coverage")
GOLD_DIR = Path("data/gold/health/adolescent_immunization_coverage")
REPORT_PREFIX = REPORTS[TOPIC][1]  # "Adolescent Immunization Report"
ERA = "era_1"  # one structure and methods text, 2018-2025

FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
NUM_GEORGIA_COUNTIES = 159
OLDEST_AGE, YOUNGEST_AGE = 17, 13  # birth years = year - 17 ... year - 13
TOTAL = "all"

TOTALS_SECTION = "Georgia Totals"
RACE_SECTION = "Data by Race"
ETHNICITY_SECTION = "Data by Ethnicity"
BIRTH_YEAR_SECTION = "Data by Birth Year"
INSURANCE_SECTION = "Data by Insurance Coverage"
DISTRICT_SECTION = "Data by District"
COUNTY_SECTION = "Data by County"
EXPECTED_TABLES = {
    RACE_SECTION,
    ETHNICITY_SECTION,
    BIRTH_YEAR_SECTION,
    INSURANCE_SECTION,
    DISTRICT_SECTION,
    COUNTY_SECTION,
}

UNKNOWN_COUNTY = "UNKNOWN"
ANY_PUBLIC = "any_public_insurance"

# =============================================================================
# 2. Normalization maps
# =============================================================================

# Table header -> gold vaccine, in the tables' column order. "Var" is
# varicella; HepB is 3 doses in the vaccine list (methods text).
VACCINE_MAP: dict[str, str] = {
    "Adolescent Series": "adolescent_series",
    "Tdap": "tdap",
    "IPV": "ipv",
    "MMR": "mmr",
    "HepB": "hepb",
    "Var": "varicella",
    "MenACWY": "menacwy",
    "HPV": "hpv",
    "HepA": "hepa",
}
# Georgia Totals bar label -> gold vaccine (the chart's own order differs).
CHART_VACCINE_MAP: dict[str, str] = {
    "Adolescent Series (1 Tdap, 3 IPV, 2 MMR, 2 HepB, 2 Var, 1 MenACWY)": (
        "adolescent_series"
    ),
    "Tetanus, diphtheria, & acellular pertussis (Tdap)": "tdap",
    "Poliovirus (IPV)": "ipv",
    "Measles, mumps, rubella (MMR)": "mmr",
    "Hepatitis B (HepB)": "hepb",
    "Varicella (Var)": "varicella",
    "Meningococcal serogroup A, C, W, Y (MenACWY)": "menacwy",
    "Human papillomavirus (HPV)": "hpv",
    "Hepatitis A (HepA)": "hepa",
}
VACCINES = list(VACCINE_MAP.values())
# Vaccines in the series with the same dose count as in their own column
# (HepB is 2 doses in the series but 3 in its column): series <= each.
SERIES_COMPONENTS = ["tdap", "ipv", "mmr", "varicella", "menacwy"]

# DPH race groups: race regardless of ethnicity (Hispanic adolescents are in
# their race group). Topic-local keys on a topic column, never the shared
# demographic FK (module docstring).
RACE_MAP: dict[str, str] = {
    "American Indian or Alaska Native": "native_american",
    "Asian": "asian",
    "Black or African-American": "black",
    "Native Hawaiian or Other Pacific Islander": "pacific_islander",
    "Other Race": "other",
    "Unknown": "unknown",
    "White": "white",
}
ETHNICITY_MAP: dict[str, str] = {
    "Hispanic or Latino": "hispanic",
    "Not Hispanic or Latino": "not_hispanic",
    "Unknown": "unknown",
}
INSURANCE_MAP: dict[str, str] = {
    "Multiple Insurance Types": "multiple_insurance_types",
    "Only Insured without Vaccine Coverage": "only_insured_without_vaccine_coverage",
    "Only Private": "only_private",
    "Only Public": "only_public",
    "Uninsured": "uninsured",
    "Unknown": "unknown",
    "Any Public Insurance": ANY_PUBLIC,
}
# County flag: "*" = registry count at least 20% off the expected population.
FLAG_MAP: dict[str, bool] = {"*": True, "": False}

# Breakdown table -> (label header, count header, gold column, label map).
# Birth years are identity-mapped per report (validated against the cohort).
BREAKDOWNS: dict[str, tuple[str, str, str, dict[str, str] | None]] = {
    RACE_SECTION: ("Race", "Total by Race", "race", RACE_MAP),
    ETHNICITY_SECTION: ("Ethnicity", "Total by Ethnicity", "ethnicity", ETHNICITY_MAP),
    BIRTH_YEAR_SECTION: ("Birth Year", "Total by Birth Year", "birth_year", None),
    INSURANCE_SECTION: (
        "Insurance Type",
        "Total by Insurance Type",
        "insurance_type",
        INSURANCE_MAP,
    ),
}
BREAKDOWN_COLUMNS = ["race", "ethnicity", "birth_year", "insurance_type"]

# Exact header rows per table: rename coverage (§4.1) is an exact match.
EXPECTED_HEADERS: dict[str, list[str]] = {
    **{
        section: [label, count, *VACCINE_MAP]
        for section, (label, count, _, _) in BREAKDOWNS.items()
    },
    DISTRICT_SECTION: ["District", "Total by District", "Flag", *VACCINE_MAP],
    COUNTY_SECTION: ["District", "County", "Total by County", "Flag", *VACCINE_MAP],
}
# One era; the county table's signature still guards the header first.
ERA_SIGNATURES = {ERA: EXPECTED_HEADERS[COUNTY_SECTION]}

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_METRIC = "pct_up_to_date"
DENOMINATOR = "num_adolescents"
FLAG = "is_population_mismatch"
METRIC_COLUMNS = [KEY_METRIC, DENOMINATOR]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    *BREAKDOWN_COLUMNS,
    "vaccine",
    *METRIC_COLUMNS,
    FLAG,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    **dict.fromkeys(BREAKDOWN_COLUMNS, pl.Utf8),
    "vaccine": pl.Utf8,
    KEY_METRIC: pl.Float64,
    DENOMINATOR: pl.Int64,
    FLAG: pl.Boolean,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", *BREAKDOWN_COLUMNS, "vaccine"]
DEDUP_KEYS = {"county": NATURAL_KEYS, "state": NATURAL_KEYS}

# Published percents are rounded to 0.1 point (0.0005 as a proportion): a
# count-weighted mean of rounded group shares and the rounded state share can
# differ by at most 0.0005 + 0.0005.
ROUNDING_TOLERANCE = 0.001
FLOAT_EPS = 1e-9

_STATE = "county_fips IS NULL AND tract_geoid IS NULL"
_ALL_FOUR = " AND ".join(f"{c} = '{TOTAL}'" for c in BREAKDOWN_COLUMNS)
_GROUP = "year, county_fips, " + ", ".join(BREAKDOWN_COLUMNS)


def _partition_sum(column: str, exclude: tuple[str, ...] = ()) -> str:
    """SQL: the summed cohort count of one breakdown's rows (others at all)."""
    others = " AND ".join(f"{c} = '{TOTAL}'" for c in BREAKDOWN_COLUMNS if c != column)
    skip = "".join(f" AND {column} <> '{v}'" for v in exclude)
    return (
        f"COALESCE(SUM(CASE WHEN {column} <> '{TOTAL}'{skip} AND {others} "
        f"THEN {DENOMINATOR} END), -1)"
    )


def _partition_mean(column: str, exclude: tuple[str, ...] = ()) -> str:
    """SQL: one breakdown's count-weighted share (others at all)."""
    others = " AND ".join(f"{c} = '{TOTAL}'" for c in BREAKDOWN_COLUMNS if c != column)
    cond = f"{column} <> '{TOTAL}'" + "".join(
        f" AND {column} <> '{v}'" for v in exclude
    )
    return (
        f"SUM(CASE WHEN {cond} AND {others} THEN {DENOMINATOR} * {KEY_METRIC} END)"
        f" / SUM(CASE WHEN {cond} AND {others} THEN {DENOMINATOR} END)"
    )


_PARTITIONS = [
    ("race", ()),
    ("ethnicity", ()),
    ("birth_year", ()),
    ("insurance_type", (ANY_PUBLIC,)),
]
_STATE_TOTAL_N = f"MAX(CASE WHEN {_ALL_FOUR} THEN {DENOMINATOR} END)"
_STATE_TOTAL_PCT = f"MAX(CASE WHEN {_ALL_FOUR} THEN {KEY_METRIC} END)"


def _insurance(value: str) -> str:
    return (
        f"MAX(CASE WHEN insurance_type = '{value}' AND race = '{TOTAL}' AND "
        f"ethnicity = '{TOTAL}' AND birth_year = '{TOTAL}' THEN {DENOMINATOR} END)"
    )


QUALITY_CHECKS = [
    {
        "name": "statewide_breakdowns_sum_to_georgia",
        "description": (
            "Per year and vaccine, the race groups, the ethnicity groups, the "
            "five birth years and the insurance types other than "
            "any_public_insurance each sum exactly to the Georgia all row's "
            "num_adolescents (DPH's N): every adolescent is in one group of "
            "each breakdown (exact on all source years)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, vaccine, "
            f"{_STATE_TOTAL_N} AS total, "
            + ", ".join(
                f"{_partition_sum(col, ex)} AS s_{col}" for col, ex in _PARTITIONS
            )
            + f" FROM {{object}} WHERE {_STATE} GROUP BY year, vaccine) WHERE "
            "total IS NULL OR "
            + " OR ".join(f"s_{col} <> total" for col, _ in _PARTITIONS)
        ),
        "mustBe": 0,
    },
    {
        "name": "statewide_breakdown_shares_match_georgia",
        "description": (
            "Per year and vaccine, each breakdown's count-weighted share (race, "
            "ethnicity, birth year, insurance types other than "
            "any_public_insurance) is within 0.001 (0.1 percentage point) of "
            "the Georgia all row's share: both are DPH's percents rounded to "
            "0.1 point, so they can differ by at most that much."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, vaccine, "
            f"{_STATE_TOTAL_PCT} AS total, "
            + ", ".join(
                f"{_partition_mean(col, ex)} AS m_{col}" for col, ex in _PARTITIONS
            )
            + f" FROM {{object}} WHERE {_STATE} GROUP BY year, vaccine) WHERE "
            "total IS NULL OR "
            + " OR ".join(
                f"m_{col} IS NULL OR ABS(m_{col} - total) > "
                f"{ROUNDING_TOLERANCE + FLOAT_EPS}"
                for col, _ in _PARTITIONS
            )
        ),
        "mustBe": 0,
    },
    {
        "name": "any_public_insurance_between_its_parts",
        "description": (
            "Per year and vaccine, only_public <= any_public_insurance <= "
            "only_public + multiple_insurance_types: an adolescent with a "
            "publicly covered dose has only public coverage or a mix."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, vaccine, "
            f"{_insurance(ANY_PUBLIC)} AS any_public, "
            f"{_insurance('only_public')} AS only_public, "
            f"{_insurance('multiple_insurance_types')} AS multiple "
            f"FROM {{object}} WHERE {_STATE} GROUP BY year, vaccine) WHERE "
            "any_public IS NULL OR only_public IS NULL OR multiple IS NULL OR "
            "any_public < only_public OR any_public > only_public + multiple"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_counts_below_georgia",
        "description": (
            "Per year and vaccine, the county rows' num_adolescents sum to less "
            "than the Georgia all row's: adolescents with no Georgia address "
            "(DPH's UNKNOWN county) are in the statewide rows only."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, vaccine, "
            f"SUM(CASE WHEN county_fips IS NOT NULL THEN {DENOMINATOR} END) AS c, "
            f"MAX(CASE WHEN {_STATE} AND {_ALL_FOUR} THEN {DENOMINATOR} END) AS s "
            "FROM {object} GROUP BY year, vaccine) "
            "WHERE c IS NULL OR s IS NULL OR c >= s"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_cohort_count_and_nine_vaccines_per_group",
        "description": (
            "Every group (year, geography, breakdown values) has exactly the "
            "nine vaccine rows, all with the same num_adolescents: the vaccines "
            "are shares of one cohort."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GROUP}, COUNT(*) AS n, "
            f"COUNT(DISTINCT vaccine) AS v, MIN({DENOMINATOR}) AS lo, "
            f"MAX({DENOMINATOR}) AS hi FROM {{object}} GROUP BY {_GROUP}) "
            f"WHERE n <> {len(VACCINES)} OR v <> {len(VACCINES)} OR lo <> hi"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_breakdown_per_row",
        "description": (
            "Structural fact: DPH's breakdowns are one-way, so a statewide row "
            "has at most one of race, ethnicity, birth_year and insurance_type "
            "off 'all', and county rows have all four at 'all'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE ("
            + " + ".join(
                f"CASE WHEN {c} <> '{TOTAL}' THEN 1 ELSE 0 END"
                for c in BREAKDOWN_COLUMNS
            )
            + ") > CASE WHEN county_fips IS NULL THEN 1 ELSE 0 END"
        ),
        "mustBe": 0,
    },
    {
        "name": "birth_years_within_cohort",
        "description": (
            "birth_year is 'all' or one of the report year's five birth years, "
            f"year - {OLDEST_AGE} to year - {YOUNGEST_AGE}, and each year "
            "publishes all five."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT (SELECT COUNT(*) FROM {object} WHERE birth_year <> 'all' AND "
            f"(TRY_CAST(birth_year AS INTEGER) IS NULL OR "
            f"TRY_CAST(birth_year AS INTEGER) < year - {OLDEST_AGE} OR "
            f"TRY_CAST(birth_year AS INTEGER) > year - {YOUNGEST_AGE})) + "
            "(SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT birth_year) AS b "
            "FROM {object} WHERE birth_year <> 'all' GROUP BY year) "
            f"WHERE b <> {OLDEST_AGE - YOUNGEST_AGE + 1})"
        ),
        "mustBe": 0,
    },
    {
        "name": "every_county_every_year",
        "description": (
            f"Each year has county rows for all {NUM_GEORGIA_COUNTIES} Georgia "
            "counties (DPH lists every county every year)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT county_fips) AS c "
            "FROM {object} GROUP BY year) "
            f"WHERE c <> {NUM_GEORGIA_COUNTIES}"
        ),
        "mustBe": 0,
    },
    {
        "name": "series_at_most_its_same_dose_vaccines",
        "description": (
            "The adolescent series share is at most each share of Tdap, IPV, "
            "MMR, varicella and MenACWY in the same group (being up to date on "
            "the series requires each with the same doses; rounding to 0.1 "
            "point preserves the order). HepB is left out: the series needs 2 "
            "doses, the hepb row 3."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GROUP}, "
            f"MAX(CASE WHEN vaccine = 'adolescent_series' THEN {KEY_METRIC} END) "
            "AS series, "
            f"MIN(CASE WHEN vaccine IN ("
            + ", ".join(f"'{v}'" for v in SERIES_COMPONENTS)
            + f") THEN {KEY_METRIC} END) AS lowest "
            f"FROM {{object}} GROUP BY {_GROUP}) "
            f"WHERE series IS NULL OR lowest IS NULL OR series > lowest + {FLOAT_EPS}"
        ),
        "mustBe": 0,
    },
    {
        "name": "flag_on_county_rows_only",
        "description": (
            f"{FLAG} is set (true or false) on every county row and NULL on "
            "every statewide row: DPH flags counties only."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            f"(county_fips IS NULL) <> ({FLAG} IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "flag_constant_per_county_year",
        "description": (
            f"{FLAG} is one value per county and year: DPH flags the county, "
            "so its nine vaccine rows agree."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, "
            f"COUNT(DISTINCT {FLAG}) AS f FROM {{object}} "
            "WHERE county_fips IS NOT NULL GROUP BY year, county_fips) WHERE f <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "metrics_never_null",
        "description": (
            "DPH publishes every count and percent with no suppression, so a "
            "NULL metric can only be a transform defect."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL "
            f"OR {DENOMINATOR} IS NULL OR {DENOMINATOR} < 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "year_not_before_2000",
        "description": "Health topics start in calendar year 2000 (the domain floor).",
        "dimension": "consistency",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_HEALTH_YEAR}",
        "mustBe": 0,
    },
    {
        "name": "no_tract_rows",
        "description": (
            "Structural fact: DPH publishes statewide and county figures only, "
            "so tract_geoid is always NULL."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

# =============================================================================
# 4. Per-report read
# =============================================================================


def _expected_files() -> list[tuple[int, Path]]:
    """Pinned (year, report) pairs; a missing or an unexpected report stops the run."""
    expected = {BRONZE_DIR / f"{REPORT_PREFIX} {y}.html": y for y in YEARS}
    present = set(BRONZE_DIR.glob("*.html"))
    missing = sorted(p.name for p in set(expected) - present)
    extra = sorted(p.name for p in present - set(expected))
    if missing or extra:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: reports differ from the downloader's YEARS "
            f"(missing {missing}, unexpected {extra})"
        )
    if min(YEARS) < FIRST_HEALTH_YEAR:
        raise ValueError(f"YEARS starts before {FIRST_HEALTH_YEAR}: {min(YEARS)}")
    return sorted((y, p) for p, y in expected.items())


def _check_methods(report: ImmunizationReport, year: int, n: int) -> None:
    """The methods text names this cohort: birth dates, ages and record count.

    Pins the year semantics (``year`` = the year the cohort is aged 13-17)
    and the cohort size to DPH's own words, so a report whose text changes
    stops the run instead of silently changing what ``year`` means.
    """
    text = report.text
    expected = [
        f"adolescents who were aged {YOUNGEST_AGE} through {OLDEST_AGE} years "
        f"in {year}",
        f"born between January 01, {year - OLDEST_AGE} and December 31, "
        f"{year - YOUNGEST_AGE}",
        f"resulting in {n:,} records",
        "if all doses of a vaccine were correctly by 18 years",
        "Any Public Insurance indicates at least one vaccine dose was covered by "
        "public insurance",
    ]
    missing = [phrase for phrase in expected if phrase not in text]
    if missing:
        raise ValueError(f"{report.path.name}: methods text changed: {missing}")


def _table(
    report: ImmunizationReport,
    section: str,
    year: int,
    n: int,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """One DT table, all-Utf8, header and caption N checked, read recorded."""
    table = report.tables[section]
    df, loss = table.to_frame()
    label = f"{report.path.name} [{section}]"
    manifest.record_read_loss(year, label, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(Path(label), year, ERA, df.height, df.columns)
    manifest.record_bronze(year, df.height)
    if df.columns != EXPECTED_HEADERS[section]:
        raise ValueError(
            f"{label}: header {df.columns} != expected {EXPECTED_HEADERS[section]}"
        )
    if chart_n(table.caption) != n:
        raise ValueError(f"{label}: caption N {chart_n(table.caption)} != chart N {n}")
    return df


def _long(
    df: pl.DataFrame, index: list[str], manifest: TransformManifest
) -> pl.DataFrame:
    """Unpivot the nine vaccine percent columns to vaccine / pct_up_to_date."""
    long = df.unpivot(
        index=index, on=list(VACCINE_MAP), variable_name="vaccine_raw", value_name="pct"
    ).with_columns(
        pl.col("vaccine_raw").replace_strict(VACCINE_MAP).alias("vaccine"),
        percent_to_proportion("pct").alias(KEY_METRIC),
    )
    manifest.record_categorical(
        column="vaccine",
        map_dict=VACCINE_MAP,
        bronze_series=long["vaccine_raw"],
        gold_series=long["vaccine"],
    )
    return long.drop("vaccine_raw", "pct")


def read_state_total(
    report: ImmunizationReport, year: int, manifest: TransformManifest
) -> tuple[pl.DataFrame, int]:
    """The Georgia all row per vaccine (chart text) and N (chart title).

    The chart text ("65.0%") is the value the tables print; it is asserted
    equal to the plotted number so the two never disagree.
    """
    chart = report.charts[TOTALS_SECTION]
    n = chart_n(chart.title)
    frame = chart.to_frame()
    manifest.record_file(
        Path(f"{report.path.name} [{TOTALS_SECTION}]"),
        year,
        ERA,
        1,
        frame["label"].to_list(),
    )
    manifest.record_bronze(year, 1)
    out = frame.with_columns(
        pl.col("label").replace_strict(CHART_VACCINE_MAP).alias("vaccine"),
        percent_to_proportion("text").alias(KEY_METRIC),
    )
    manifest.record_categorical(
        column="vaccine",
        map_dict=CHART_VACCINE_MAP,
        bronze_series=out["label"],
        gold_series=out["vaccine"],
    )
    off = out.filter(
        (pl.col(KEY_METRIC) - (pl.col("value") / 100).round(4)).abs() > FLOAT_EPS
    )
    if off.height or sorted(out["vaccine"]) != sorted(VACCINES):
        raise ValueError(
            f"{report.path.name}: Georgia Totals text/value mismatch {off}"
        )
    state = out.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        *[pl.lit(TOTAL).alias(c) for c in BREAKDOWN_COLUMNS],
        "vaccine",
        KEY_METRIC,
        pl.lit(n, dtype=pl.Int64).alias(DENOMINATOR),
    )
    return state, n


def read_breakdown(
    report: ImmunizationReport,
    section: str,
    year: int,
    n: int,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """One statewide breakdown table -> long rows with the other three at 'all'."""
    label_col, count_col, gold_col, label_map = BREAKDOWNS[section]
    df = _table(report, section, year, n, manifest)
    if label_map is None:
        # Birth years: the five years of this report's cohort, identity-mapped.
        label_map = {
            str(y): str(y) for y in range(year - OLDEST_AGE, year - YOUNGEST_AGE + 1)
        }
        if sorted(df[label_col]) != sorted(label_map):
            raise ValueError(
                f"{report.path.name}: birth years {df[label_col].to_list()}"
            )
    keyed = df.with_columns(
        pl.col(label_col).replace_strict(label_map).alias(gold_col),
        count_from_display(count_col).alias(DENOMINATOR),
    )
    manifest.record_categorical(
        column=gold_col,
        map_dict=label_map,
        bronze_series=keyed[label_col],
        gold_series=keyed[gold_col],
    )
    keyed = keyed.with_columns(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        *[pl.lit(TOTAL).alias(c) for c in BREAKDOWN_COLUMNS if c != gold_col],
    )
    return _long(keyed, ["year", *BREAKDOWN_COLUMNS, DENOMINATOR], manifest)


def read_county(
    report: ImmunizationReport, year: int, n: int, manifest: TransformManifest
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """County table -> (long county rows keyed by FIPS, the wide UNKNOWN row).

    UNKNOWN (no Georgia address in GRITS) has no FIPS: it leaves the county
    rows here and is returned for the reconciliation and the manifest.
    """
    df = _table(report, COUNTY_SECTION, year, n, manifest)
    if detect_era_by_columns(df, ERA_SIGNATURES) != ERA:
        raise ValueError(f"{report.path.name}: county table matches no era")
    df = df.with_columns(count_from_display("Total by County").alias(DENOMINATOR))
    unknown = df.filter(pl.col("County") == UNKNOWN_COUNTY)
    counties = df.filter(pl.col("County") != UNKNOWN_COUNTY)
    if unknown.height != 1 or counties.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(
            f"{report.path.name}: {unknown.height} UNKNOWN and "
            f"{counties.height} county rows"
        )
    manifest.record_filtered(year, unknown.height, "county_unknown_no_georgia_address")
    logger.info(
        f"{year}: dropped the UNKNOWN county row ({unknown[DENOMINATOR][0]:,} of "
        f"{n:,} adolescents) from the county rows; it stays in the statewide rows"
    )
    counties = counties.with_columns(
        pl.col("Flag").replace_strict(FLAG_MAP, return_dtype=pl.Boolean).alias(FLAG),
        pl.lit(year, dtype=pl.Int32).alias("year"),
        *[pl.lit(TOTAL).alias(c) for c in BREAKDOWN_COLUMNS],
    )
    manifest.record_categorical(
        column=FLAG,
        map_dict=FLAG_MAP,
        bronze_series=counties["Flag"],
        gold_series=counties[FLAG],
    )
    index = ["year", "County", *BREAKDOWN_COLUMNS, DENOMINATOR, FLAG]
    return _long(counties, index, manifest), unknown


def read_district(
    report: ImmunizationReport, year: int, n: int, manifest: TransformManifest
) -> pl.DataFrame:
    """District table: read for the reconciliation only, then left out."""
    df = _table(report, DISTRICT_SECTION, year, n, manifest)
    manifest.record_filtered(year, df.height, "district_table_not_a_geography_level")
    logger.info(
        f"{year}: left out the {df.height} district rows (health district is not "
        f"a geography level), e.g. {df['District'].head(3).to_list()}"
    )
    return df.with_columns(count_from_display("Total by District").alias(DENOMINATOR))


# =============================================================================
# 5. Reconciliation and cross-checks
# =============================================================================


def _wide_long(df: pl.DataFrame) -> pl.DataFrame:
    """A wide table's rows as vaccine / count / share (reconciliation only)."""
    return df.unpivot(
        index=[DENOMINATOR], on=list(VACCINE_MAP), variable_name="v", value_name="pct"
    ).select(
        pl.col("v").replace_strict(VACCINE_MAP).alias("vaccine"),
        DENOMINATOR,
        percent_to_proportion("pct").alias(KEY_METRIC),
    )


def reconcile(
    year: int,
    n: int,
    state: pl.DataFrame,
    partitions: dict[str, pl.DataFrame],
) -> dict:
    """Every partition sums to N and its weighted share matches the chart.

    ``partitions`` maps a name to rows with ``vaccine``, ``num_adolescents``
    and ``pct_up_to_date`` (one row per group and vaccine). Raises on a count
    that does not sum to N or a weighted share more than
    ``ROUNDING_TOLERANCE`` from the state's; returns the largest deviation per
    partition for the manifest.
    """
    state_pct = state.select("vaccine", pl.col(KEY_METRIC).alias("state_pct"))
    deviations = {}
    for name, rows in partitions.items():
        per_vaccine = (
            rows.group_by("vaccine")
            .agg(
                pl.col(DENOMINATOR).sum().alias("n"),
                (
                    (pl.col(DENOMINATOR) * pl.col(KEY_METRIC)).sum()
                    / pl.col(DENOMINATOR).sum()
                ).alias("mean"),
            )
            .join(state_pct, on="vaccine", how="full", coalesce=True)
        )
        bad_n = per_vaccine.filter(pl.col("n") != n)
        worst = per_vaccine.select(
            (pl.col("mean") - pl.col("state_pct")).abs().max()
        ).item()
        if bad_n.height or per_vaccine.height != len(VACCINES) or worst is None:
            raise ValueError(f"{year} {name}: counts do not sum to N={n:,}: {bad_n}")
        if worst > ROUNDING_TOLERANCE + FLOAT_EPS:
            raise ValueError(f"{year} {name}: weighted share {worst:.4f} off the chart")
        deviations[name] = round(worst, 6)
    return deviations


def check_insurance_bounds(year: int, insurance: pl.DataFrame) -> None:
    """Only Public <= Any Public <= Only Public + Multiple Insurance Types."""
    counts = dict(
        insurance.filter(pl.col("vaccine") == "adolescent_series")
        .select("insurance_type", DENOMINATOR)
        .iter_rows()
    )
    any_public, only_public = counts[ANY_PUBLIC], counts["only_public"]
    if (
        not only_public
        <= any_public
        <= only_public + counts["multiple_insurance_types"]
    ):
        raise ValueError(f"{year}: Any Public Insurance outside its bounds: {counts}")


def read_year(path: Path, year: int, manifest: TransformManifest) -> dict:
    """Read and check one report; return its statewide and county rows.

    Returns ``{"state": long statewide rows, "county": long county rows (county
    name, not yet FIPS), "note": per-year reconciliation facts}``.
    """
    report = read_report(path)
    if set(report.tables) != EXPECTED_TABLES or set(report.charts) != {TOTALS_SECTION}:
        raise ValueError(
            f"{path.name}: sections changed: tables {sorted(report.tables)}, "
            f"charts {sorted(report.charts)}"
        )
    state, n = read_state_total(report, year, manifest)
    _check_methods(report, year, n)
    breakdowns = {s: read_breakdown(report, s, year, n, manifest) for s in BREAKDOWNS}
    county, unknown = read_county(report, year, n, manifest)
    district = read_district(report, year, n, manifest)

    insurance = breakdowns[INSURANCE_SECTION]
    check_insurance_bounds(year, insurance)
    unknown_long = _wide_long(unknown)
    partitions = {
        "race": breakdowns[RACE_SECTION],
        "ethnicity": breakdowns[ETHNICITY_SECTION],
        "birth_year": breakdowns[BIRTH_YEAR_SECTION],
        "insurance_without_any_public": insurance.filter(
            pl.col("insurance_type") != ANY_PUBLIC
        ),
        "district": _wide_long(district),
        "county_with_unknown": pl.concat(
            [county.select("vaccine", DENOMINATOR, KEY_METRIC), unknown_long]
        ),
    }
    deviations = reconcile(year, n, state, partitions)
    unknown_n = unknown[DENOMINATOR][0]
    county_n = county.filter(pl.col("vaccine") == "adolescent_series")
    note = {
        "n": n,
        "partitions_sum_to_n": sorted(partitions),
        "max_weighted_share_deviation": deviations,
        "unknown_county_adolescents": unknown_n,
        "unknown_county_share": round(unknown_n / n, 4),
        "unknown_county_adolescent_series": unknown_long.filter(
            pl.col("vaccine") == "adolescent_series"
        )[KEY_METRIC][0],
        "flagged_counties": int(county_n[FLAG].sum()),
        "smallest_county_adolescents": int(county_n[DENOMINATOR].min()),
    }
    state_rows = pl.concat([state, *breakdowns.values()], how="diagonal_relaxed")
    return {"state": state_rows, "county": county, "note": note}


def resolve_county_fips(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """DPH county name (capitals) -> 5-digit FIPS via the counties dimension.

    Any unresolved name stops the run; the effective name -> FIPS map is
    recorded as the ``county_fips`` categorical for the unmapped guard.
    """
    names = df.select(pl.col("County").unique().sort())
    resolved = add_county_fips(names, "County")
    unresolved = resolved.filter(pl.col("county_fips").is_null())["County"]
    if unresolved.len() or resolved.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(
            f"county names not in the counties dimension: {unresolved.to_list()} "
            f"({resolved.height} names)"
        )
    name_to_fips = dict(resolved.iter_rows())
    out = df.join(resolved, on="County", how="left")
    manifest.record_categorical(
        column="county_fips",
        map_dict=name_to_fips,
        bronze_series=out["County"],
        gold_series=out["county_fips"],
    )
    logger.info(f"Resolved {len(name_to_fips)} county names to FIPS")
    return out.drop("County")


def check_value_ranges(df: pl.DataFrame) -> None:
    """Hard-fail on an impossible value (no §4b mask is needed today).

    Shares outside 0-1 or a cohort count below 1 would be publication errors;
    none occur in 2018-2025, so the run stops if a refreshed report has one
    rather than serving it or masking it unreviewed.
    """
    bad = df.filter(
        (pl.col(KEY_METRIC) < 0) | (pl.col(KEY_METRIC) > 1) | (pl.col(DENOMINATOR) < 1)
    )
    if bad.height:
        raise ValueError(f"impossible values (§4b review needed): {bad.head(10)}")


# =============================================================================
# 6. Contract
# =============================================================================


def _span(values: list[float], pct: bool = False) -> str:
    lo, hi = min(values), max(values)
    if pct:
        return f"{lo * 100:.0f}-{hi * 100:.0f}%%"
    return f"{lo:,}-{hi:,}"


def limitations_text(notes: dict[int, dict]) -> str:
    """Contract limitations; coverage first (Data Talk grounds on its start)."""
    shares = [v["unknown_county_share"] for v in notes.values()]
    flagged = [v["flagged_counties"] for v in notes.values()]
    smallest = min(v["smallest_county_adolescents"] for v in notes.values())
    return (
        "County figures cover only adolescents with a Georgia address in the "
        "GRITS immunization registry: DPH could assign no county to "
        f"{_span(shares, pct=True)} of each year's cohort (its UNKNOWN county, "
        "left out of the county rows and counted in every statewide row), so "
        "county counts are not county populations and the counties never add "
        "up to Georgia. DPH flags "
        f"{min(flagged)}-{max(flagged)} counties a year (is_population_mismatch) "
        "whose registry count is at least 20%% off the expected adolescent "
        "population (its note says children 19-35 months, a template error: by "
        "our check the flags fit the adolescent population) and asks that all "
        "county figures be read as estimates. Figures count doses recorded in "
        "GRITS, not a survey: doses given out of state or never entered are "
        "missed, so coverage can be understated where records are sparse (the "
        "race unknown and ethnicity unknown groups are far lower than the "
        "rest), and it is not CDC's NIS-Teen survey estimate. The statewide "
        "count (num_adolescents) is GRITS records, not Georgia's adolescent "
        "population: it runs about 1.4 to 1.6 times the Census estimate of "
        "Georgians aged 13-17 (our comparison with the ACS 2020-2024 "
        "population aged 5-17 times 5/13), likely because records of "
        "adolescents who moved away stay in the registry (our reading; DPH "
        "does not say), so the shares are of registry records and can run "
        "below a survey of residents. Race is DPH's "
        "race regardless of ethnicity "
        "(Hispanic adolescents are in their race group, other or unknown) and "
        "ethnicity is a separate breakdown; they are not the platform's "
        "demographic codes, and the breakdowns are statewide only and never "
        "crossed. Consecutive report years share four of their five birth "
        "years; birth_year follows one cohort. The 2025 report has about "
        "95,000 fewer records than 2024 (-8.6%%; earlier years moved -1.1%% "
        "to +1.5%%), mostly records with no Georgia county, while DPH's "
        "methods text is unchanged, so 2024-2025 changes in counts, and part "
        "of the statewide coverage rise, may reflect registry cleanup rather "
        "than vaccination. The adolescent series is 1 Tdap, 3 IPV, 2 MMR, 2 "
        "HepB, 2 varicella and 1 MenACWY per DPH's methods and chart (the "
        "report's table notes say 3 HepB) and leaves out HPV and HepA. HepA "
        "coverage climbs across the series as cohorts born after routine "
        "childhood hepatitis A vaccination began reach 13-17 (our reading; DPH "
        "does not say). DPH suppresses nothing: groups as small as "
        f"{smallest} adolescents are published as they are, and a 0 is a real "
        "0. Percents are published to 0.1 point. Reports before 2018 sampled "
        "7th graders in schools and are not in this series."
    )


USAGE = (
    "Star-schema fact table at state and county grain. Pick one vaccine "
    "(adolescent_series is the headline); every vaccine row of a group "
    "repeats the same num_adolescents, so never sum counts across vaccines. "
    "County rows have race, ethnicity, birth_year and insurance_type all at "
    "'all' and carry county_fips (join the counties dimension); statewide rows "
    "have NULL county_fips and at most one of those four columns off 'all', so "
    "pin the other three to 'all' when breaking down by one. num_adolescents "
    "counts GRITS registry records (statewide about 1.4 to 1.6 times "
    "Georgia's Census population aged 13-17), so never present it as the "
    "number of adolescents living in Georgia or a county. Within race, "
    "ethnicity or birth_year the groups add up to the statewide registry "
    "count; within insurance_type, any_public_insurance overlaps only_public "
    "and multiple_insurance_types. To combine counties, weight each share by "
    "num_adolescents (an estimate: the shares are rounded and the number up "
    "to date is not published); the result covers only registry records with "
    "a Georgia county, not the statewide figure. Read directly with DuckDB "
    "over Parquet."
)

YEAR_MEANING = (
    "year is the DPH report year. Its adolescents are those aged 13 through "
    "17 during that year, born January 1 seventeen years before through "
    "December 31 thirteen years before (2025: born 2008-01-01 to "
    "2012-12-31), and an adolescent counts as up to date on a vaccine when "
    "every dose was correctly given by 18 years of age (DPH's rule)."
)

NON_ADDITIVE = [
    {
        "column": "insurance_type",
        "values": [
            "any_public_insurance",
            "only_public",
            "multiple_insurance_types",
        ],
        "reason": (
            "any_public_insurance (at least one dose covered by public "
            "insurance) overlaps only_public and multiple_insurance_types, so "
            "it is never added to the other types. The six other types "
            "(only_private, only_public, only_insured_without_vaccine_coverage, "
            "multiple_insurance_types, uninsured, unknown) split the cohort and "
            "add up to the 'all' row."
        ),
    },
    {
        "column": "vaccine",
        "metrics": [DENOMINATOR],
        "reason": (
            "Every vaccine row of a group repeats the group's num_adolescents: "
            "the vaccines are shares of one cohort, so a sum across vaccines "
            "counts each adolescent once per vaccine."
        ),
    },
]

_STATEWIDE_ONLY = (
    "Statewide rows only; 'all' on county rows and on the Georgia total. "
    "One-way: a row with a value here has the other three breakdowns at 'all'."
)


def _flag_column(flagged: list[int]) -> dict:
    """The county flag declaration (its count range comes from the run)."""
    return {
        "name": FLAG,
        "type": "boolean",
        "exclude_from_grain": True,
        "label": "Population Mismatch",
        "example": True,
        "null_meaning": "NULL on statewide rows: DPH flags counties only.",
        "description": (
            "True when DPH marks the county (*) because the adolescents it "
            "assigned to the county from GRITS addresses are at least 20%% "
            "more or fewer than the expected adolescent population (from "
            "DPH's OASIS population data for the year); false otherwise. "
            f"{min(flagged)}-{max(flagged)} of 159 counties a year, rising "
            "over time, mostly counties whose registry count falls short as "
            "more records lack an address. DPH's note names children aged "
            "19 through 35 months, a template error carried from its child "
            "report: by our check the flags fit the adolescent population. "
            "DPH asks that all county "
            "figures be read as estimates, flagged or not."
        ),
    }


# Every column but the county flag, in STANDARD_COLUMNS order (the flag,
# last, takes its count range from the run: _flag_column).
BASE_COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "Report year: the cohort is every adolescent aged 13 to 17 in "
            "that calendar year, born January 1 of year minus 17 through "
            "December 31 of year minus 13 (2025: born 2008-2012), five birth "
            "years in all. Up to date means every dose was given by age 18 "
            "and recorded in GRITS; the report does not state the date of "
            "its registry extract."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code, from DPH's county name. NULL on "
            "statewide rows. DPH assigns the county from the first complete "
            "Georgia address in GRITS; adolescents with none (its UNKNOWN "
            "county) are in the statewide rows only."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: DPH reports statewide and by county. Kept for the "
            "health domain's standard key shape."
        ),
    },
    {
        "name": "race",
        "type": "string",
        "nullable": False,
        "label": "Race",
        "short_description": "DPH race group, regardless of ethnicity.",
        "description": (
            "Race as DPH reports it, regardless of ethnicity: white, black "
            "(Black or African-American), asian, pacific_islander (Native "
            "Hawaiian or Other Pacific Islander), native_american (American "
            "Indian or Alaska Native), other (Other Race) or unknown; 'all' = "
            "every adolescent. Hispanic adolescents are counted in their race "
            "group (often other or unknown), so 'white' includes Hispanic "
            "White adolescents: these are not the platform's demographic "
            "codes, whose race groups are non-Hispanic. The seven groups add "
            f"up to the Georgia count. {_STATEWIDE_ONLY}"
        ),
    },
    {
        "name": "ethnicity",
        "type": "string",
        "nullable": False,
        "label": "Ethnicity",
        "short_description": "Hispanic or Latino ethnicity, as DPH reports it.",
        "description": (
            "hispanic (Hispanic or Latino, of any race), not_hispanic or "
            "unknown; 'all' = every adolescent. Not crossed with race. The "
            f"three groups add up to the Georgia count. {_STATEWIDE_ONLY}"
        ),
    },
    {
        "name": "birth_year",
        "type": "string",
        "nullable": False,
        "label": "Birth Year",
        "short_description": "Birth year of the adolescents (five per report).",
        "description": (
            "Calendar year of birth, as a 4-digit string: five per report, "
            "year minus 17 (the oldest) to year minus 13; 'all' = all five. "
            "Age at the end of the report year is year minus birth_year, and "
            "the same birth year follows one cohort across reports. The five "
            f"add up to the Georgia count. {_STATEWIDE_ONLY}"
        ),
    },
    {
        "name": "insurance_type",
        "type": "string",
        "nullable": False,
        "label": "Insurance Type",
        "short_description": "Who covered the adolescent's vaccine doses.",
        "description": (
            "How the adolescent's recorded vaccine doses were covered, in "
            "DPH's words: only_public (public insurance only: Medicaid, "
            "PeachCare, and insurance for American Indians and Alaska "
            "Natives), only_private (any non-public insurance), "
            "only_insured_without_vaccine_coverage (private insurance that "
            "does not cover vaccines without a copayment or coinsurance), "
            "multiple_insurance_types (some doses covered by private "
            "insurance and some by public), uninsured, unknown, and "
            "any_public_insurance (at least one dose covered by public "
            "insurance), which overlaps only_public and "
            "multiple_insurance_types: never add it to the others. The six "
            "other types add up to the Georgia count. any_public_insurance "
            "is smaller than only_public plus multiple_insurance_types every "
            "year, so some adolescents with multiple types had no publicly "
            "covered dose (DPH's definition names only private-and-public "
            f"mixes). {_STATEWIDE_ONLY}"
        ),
    },
    {
        "name": "vaccine",
        "type": "string",
        "nullable": False,
        "label": "Vaccine",
        "short_description": ("Vaccine or series (adolescent_series is the headline)."),
        "description": (
            "What the adolescent is up to date on. adolescent_series: 1 dose "
            "Tdap, 3 IPV, 2 MMR, 2 HepB, 2 varicella and 1 MenACWY (DPH's "
            "methods and chart; its table notes say 3 HepB), not including "
            "HPV or HepA. Each vaccine: tdap (tetanus, diphtheria, acellular "
            "pertussis, 1 dose), menacwy (meningococcal A, C, W, Y "
            "conjugate, 1), hpv (human papillomavirus, 2 or 3 by age at the "
            "first dose), ipv (polio, 3), mmr (measles, mumps, rubella, 2), "
            "hepb (hepatitis B, 3 doses, more than the series asks), "
            "varicella (2) and hepa (hepatitis A, 2). Pick one: every "
            "vaccine row repeats the group's num_adolescents."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Share Up to Date",
        "example": 0.65,
        "null_meaning": ("Never NULL: DPH publishes every share, with no suppression."),
        "short_description": "Share of the adolescents up to date on the vaccine.",
        "description": (
            "Share of the group's adolescents up to date on the vaccine "
            "(every dose given by age 18 and recorded in GRITS), DPH's "
            "published percent divided by 100, on the 0-1 scale (0.65 = "
            "65%%), published to 0.1 point. The number up to date is not "
            "published; num_adolescents times this share is our estimate, "
            "good to about 0.05%% of the group."
        ),
    },
    {
        "name": DENOMINATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "label": "Adolescents in the registry",
        "example": 1014890,
        "null_meaning": "Never NULL: DPH publishes every count.",
        "description": (
            "Adolescents in the group: GRITS records of the five birth "
            "years after DPH removed records with no childhood or adolescent "
            "vaccine, out-of-state, duplicate, test and birth-placeholder "
            "records and those of adolescents who died, as published "
            "('Total by ...'; the Georgia total is the N in the report's "
            "chart title). The denominator of pct_up_to_date. Repeated on "
            "every vaccine row of a group. A count of registry records, not "
            "of Georgia's adolescents: the statewide count runs about 1.4 to "
            "1.6 times the Census estimate of Georgians aged 13-17 (our "
            "comparison with the ACS 2020-2024 population aged 5-17 times "
            "5/13), likely because records of adolescents who moved away stay "
            "in the registry (our reading; DPH does not say). A county's count "
            "covers only adolescents DPH assigned to it by address, not its "
            "population."
        ),
    },
]


def contract_columns(notes: dict[int, dict]) -> list[dict]:
    """The column declaration, in STANDARD_COLUMNS order (minus detail_level)."""
    flagged = [v["flagged_counties"] for v in notes.values()]
    return [*BASE_COLUMNS, _flag_column(flagged)]


def emit_contract(years: list[int], notes: dict[int, dict]) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "The share of Georgia adolescents aged 13-17 who are up to date on "
            "each recommended vaccine (Tdap, MenACWY, HPV, polio, MMR, hepatitis "
            "B, varicella, hepatitis A) and on DPH's adolescent series, from all "
            "records of the cohort's five birth years in the Georgia Registry of "
            "Immunization Transactions and Services (GRITS), report years "
            f"{years[0]}-{years[-1]}. Statewide, for all adolescents and one "
            "breakdown at a time by race, ethnicity, birth year and how the "
            "doses were covered (insurance type); by county for all adolescents, "
            "with DPH's flag for counties whose registry count is far from the "
            "expected population. The headline is the adolescent series share."
        ),
        title="Adolescent Immunization Coverage",
        summary=(
            "Share of Georgia adolescents aged 13-17 up to date on each "
            "recommended vaccine, by county and statewide by race, ethnicity, "
            "birth year and insurance."
        ),
        columns=contract_columns(notes),
        source=(
            "Georgia Department of Public Health, Immunization Program, "
            "Adolescent Immunization Report (annual, from the Georgia Registry "
            "of Immunization Transactions and Services, GRITS), report years "
            f"{years[0]}-{years[-1]}"
        ),
        source_url=LANDING_PAGE,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=limitations_text(notes),
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        non_additive=NON_ADDITIVE,
        year_meaning=YEAR_MEANING,
        # DPH suppresses nothing; a 0 is a real 0.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "teen vaccines",
                "teen shots",
                "adolescent vaccination",
                "HPV vaccine",
                "Tdap booster",
                "meningitis vaccine",
                "vaccines by insurance",
                "uninsured teens",
                "GRITS registry",
                "teen immunizations",
            ],
            "es": [
                "vacunas de adolescentes",
                "vacuna del VPH",
                "vacunación adolescente",
                "vacunas para jóvenes",
                "vacuna Tdap",
                "vacuna contra meningitis",
                "inmunización adolescente",
                "vacunas por seguro",
                "asegurados y sin seguro",
                "registro GRITS",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def build_gold(years: list[dict], manifest: TransformManifest) -> pl.DataFrame:
    """Key the statewide and county rows, guard collisions, dedup, null geography."""
    state = pl.concat([y["state"] for y in years], how="diagonal_relaxed").with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )
    county = resolve_county_fips(
        pl.concat([y["county"] for y in years]), manifest
    ).with_columns(pl.lit("county").alias("detail_level"))
    frames = harmonize_columns(
        [
            state.with_columns(pl.lit(None, dtype=pl.Utf8).alias("tract_geoid")),
            county.with_columns(pl.lit(None, dtype=pl.Utf8).alias("tract_geoid")),
        ],
        STANDARD_COLUMNS,
        TARGET_TYPES,
    )
    combined = pl.concat([f.select(STANDARD_COLUMNS) for f in frames])
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (one report per year, each row
    # once); were a key repeated with equal metrics, keep the larger cohort.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=DENOMINATOR)
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    per_year = {
        year: read_year(path, year, manifest) for year, path in _expected_files()
    }
    notes = {year: y["note"] for year, y in per_year.items()}
    manifest.add_note("state_reconciliation", notes)
    manifest.add_note(
        "row_accounting",
        "bronze rows per year = 201 table rows (race 7, ethnicity 3, birth year "
        "5, insurance 7, district 19, county 160) + 1 Georgia Totals chart row; "
        "filtered = 19 district rows + 1 UNKNOWN county row; gold = (202 - 20) "
        f"x {len(VACCINES)} vaccines = 1,638 rows per year.",
    )

    combined = build_gold(list(per_year.values()), manifest)
    # No §4b mask: nothing in the source is impossible on its scale (module
    # docstring); check_value_ranges hard-fails if a refresh changes that.
    check_value_ranges(combined)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "vaccine", *METRIC_COLUMNS])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(sorted(per_year), notes)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
