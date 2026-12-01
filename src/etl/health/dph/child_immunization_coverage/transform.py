"""Transform DPH's child immunization reports into child_immunization_coverage.

The share of Georgia children aged 19-35 months who are up to date on each
recommended vaccine, and on the combined 7-vaccine series, from the Georgia
Department of Public Health's annual coverage studies of the GRITS registry
(report years 2018-2025): statewide, by county, and statewide by race,
ethnicity, age band and insurance type.

Bronze: ``data/bronze/health/dph/child_immunization_coverage/Child
Immunization Report {YYYY}.html``, one R flexdashboard page per report year
(structure doc + catalog entry B5 of ``docs/health-data-sources.md``). The
expected files are pinned to the downloader's ``YEARS``; a missing or an extra
report stops the run. Each page embeds its figures as htmlwidget JSON, read by
the shared ``src/etl/health/dph/_immunization.py`` (written for both DPH
immunization topics; used here as is): the "Georgia Totals" plotly bar chart
(statewide coverage by vaccine, with the cohort N in its title) and six DT
tables (race, ethnicity, age, insurance, district, county). Every table's
headers, every label set and every caption's year and N are pinned; anything
else stops the run.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a child in the report's cohort being up to date on a
vaccine by 36 months. The ten coverage columns are same-event variants
(criterion 4: coverage of the same children on different vaccines), served
long by a ``vaccine`` grain categorical, and the cohort count is the
denominator every one of them divides by (criterion 2).

Key metric (§4c): ``pct_up_to_date`` (``proportion``), the published percent
up to date / 100. ``num_children`` (the published cohort count, "Total by
...") is its ``metric_component`` denominator. DPH publishes no numerator and
none is derived (count x percent would be our estimate from a rounded
percent); flagging the published denominator alone follows §4c ("flag only the
components the source actually publishes") and the precedent of
``attendance.chronically_absent_rate`` and the Milestones
``pct_proficient_learner_or_above`` (proportion + denominator only). The
count repeats on all ten vaccine rows of a group, so the contract declares
``vaccine`` ``non_additive`` for ``num_children``. ``vaccine`` has no total
value; ``seven_vaccine_series`` is listed first in its enum so it is the
serving layer's default pick.

Design (decided at transform time, 2026-10-28; see the report):

1. Geography: state rows (the bar chart plus the four statewide breakdown
   tables) and county rows (the county table, 159 counties via
   ``add_county_fips``). The UNKNOWN county (children with no Georgia
   address in GRITS, 44-48% of each year's cohort) cannot join the counties
   dimension and is dropped (``record_filtered``,
   ``county_unknown_no_georgia_address``); those children are in every state
   row, so county counts never add to the state. District rows (18 public
   health districts + Unknown) have no geography key (health CLAUDE.md:
   district-only tables are left out) and are dropped
   (``district_rows_no_geography_key``); both feed the cross-checks.
2. Race and ethnicity: DPH publishes them as two separate one-way tables,
   each a partition of the cohort (the race groups sum to N, and so do the
   ethnicity groups), and DPH's race groups include Hispanic children (a
   Hispanic White child is in race ``white`` and in ethnicity ``hispanic``).
   The demographics dimension's ``race`` category follows the platform
   convention (``hispanic`` of any race, the other groups non-Hispanic;
   health CLAUDE.md "Demographics"), which DPH's groups cannot honor: putting
   DPH's White-of-any-ethnicity under ``demographic='white'`` would mislabel
   it beside every other topic's non-Hispanic ``white``, and putting
   ``hispanic`` beside it in one category would break that category's mutual
   exclusivity (§5a). So, as the census topics do for race groups that
   include Hispanic members (``race_iteration``, census CLAUDE.md), the topic
   has no ``demographic`` FK: race and ethnicity are topic-specific
   categoricals, ``race`` and ``ethnicity`` (the education
   ``enrollment_*_gender_race_ethnicity`` topics name a topic-specific race
   column ``race`` too), each with an ``all`` total. Within each column the
   groups are mutually exclusive and sum to the total (asserted), so no
   ``non_additive`` is needed; the two columns are never crossed (a race row
   has ``ethnicity='all'``). Asian and Native Hawaiian / Other Pacific
   Islander are published as the split pair (§5b: no combined bucket).
3. Age band (``age_bracket``, the census topics' name for an age categorical)
   and insurance (``insurance_type``) are state-only categoricals with an
   ``all`` total, like race and ethnicity. At most one of the four breakdown
   columns is not ``all`` on any row, and county rows carry ``all`` on all
   four (quality checks). The child report's insurance table has no count
   column, so ``num_children`` is NULL on insurance rows (``null_meaning``),
   and ``any_public_insurance`` (at least one dose paid by public insurance)
   contains the ``only_public`` children and overlaps
   ``multiple_insurance_types``, but does not contain all of it: in DPH's
   adolescent report, which uses the same classification and publishes
   counts, Any Public is smaller than Only Public + Multiple every year. It
   is declared ``non_additive`` with ``values``. Its coverage has lain
   between theirs in every year and vaccine 2018-2025: an observed pattern,
   not a structural rule, kept as a quality check to catch a mis-mapped
   insurance label.
4. The DPH Flag (an asterisk when the county's registry count is at least
   20% off the expected population) is kept as ``population_mismatch_flag``,
   a boolean outside the row grain (``exclude_from_grain``, the
   ``is_non_compliant`` / ``met_ayp`` pattern): it marks which county rows
   DPH itself calls less reliable (52-88 counties a year), which
   ``limitations`` prose alone cannot say per row. True / false on county
   rows, NULL on state rows (DPH flags counties and districts only).

   Names shared with the sibling ``adolescent_immunization_coverage`` (its
   transform was written alongside this one): ``race`` / ``ethnicity`` and
   their values, ``insurance_type`` and its values, ``vaccine`` value style,
   ``pct_up_to_date``, ``population_mismatch_flag`` and the column order
   (metrics, then the flag). The cohort count is named for the cohort
   (``num_children`` here, ``num_adolescents`` there).
5. ``year`` is the report year; ``year_meaning`` names the cohort (born
   February 1 three years before through May 31 of the year before; up to
   date when every dose was correctly given by 36 months), checked against
   each report's methods text.
6. Small cells: DPH suppresses nothing (county cohorts from 20 children,
   some at 100.0%) and the health domain inherits each publisher's rule, so
   every figure is published as DPH publishes it. DPH says to read county and
   district figures as estimates; ``limitations`` says so.

Bronze row accounting: a report's bronze rows are its long-form observations
(10 chart bars + every table row x 10 vaccine columns = 1,990 a year); gold
keeps 1,790 (1 + 7 + 3 + 2 + 7 state groups and 159 counties, x 10 vaccines).
The 190 district observations and the 10 UNKNOWN county observations a year
are recorded as filtered, so bronze = gold + filtered per year.

Cross-checks asserted per report (hard failures; results on the manifest as
``cross_checks``): every table's caption and the chart title name the report
year and the same N; the race, ethnicity, age, district and county
(UNKNOWN included) counts each sum to N; each district's county counts sum to
the district's count; the count-weighted coverage of each counted breakdown
(race, ethnicity, age, district, county with UNKNOWN) reproduces the chart's
state coverage, and each district's counties reproduce the district, within
0.11 percentage point (both sides are rounded to 0.1 point); the chart's
plotted values equal its printed labels; the 7-vaccine series coverage is
never above any of its seven component vaccines' coverage on any row; any
public insurance lies between only public and multiple types; the methods
text gives the expected birth window, the N, and the 36-month rule; the same
159 county names every year.

Reading: ``read_bronze_file`` reads CSV/XLS/XLSX, not HTML, so the shared
parser reads each report; each DT table's ``to_frame`` returns the same
read-loss dict (a ragged widget raises), recorded per table as
``{file} [{section}]``. Casts are strict (``percent_to_proportion`` /
``count_from_display``, as in the EPA and PEP transforms): DPH suppresses
nothing, so a non-numeric cell is a source change and stops the run instead of
becoming a NULL the contract would then have to explain. One era (the same
template and methods text 2018-2025), pinned by the exact header lists, so no
era detection.

Dedup tie-break: a documented no-op. Each report covers one year and lists
every group once (asserted by the collision guard and the grain-uniqueness
check); ``sort_col="pct_up_to_date"`` (never NULL, unlike ``num_children``
on insurance rows) would keep the higher-coverage row if a key ever repeated.

§4b masks: none. Every percent is 0.0-100.0 with one decimal and every count
a positive integer (strict casts stop the run otherwise); 100.0% in small
counties is conceivable (a county of 20-60 children) and published as is.

Quality checks authored (§15b): ten vaccine rows per group with one count
across them, the one-breakdown-per-row and county-rows-at-totals shape, the
count NULL exactly on insurance rows, coverage never NULL, positive counts,
the race / ethnicity / age partitions of the state total, the count-weighted
breakdown coverage against the state total, county counts within the state
total, 159 counties every year, the series not above its components, any
public insurance between its parts, the flag on county rows only and constant
per county-year, year >= 2000, and tract_geoid always NULL.

Usage:
    uv run python -m src.etl.health.dph.child_immunization_coverage.transform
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

TOPIC = "child_immunization_coverage"
BRONZE_DIR = Path("data/bronze/health/dph") / TOPIC
GOLD_DIR = Path("data/gold/health") / TOPIC

REPORT_PREFIX = REPORTS[TOPIC][1]  # "Child Immunization Report"
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)
NUM_GEORGIA_COUNTIES = 159
TOTAL = "all"
ERA = "era_1"  # one report template 2018-2025 (structure doc)

# Report sections (the h1 of each flexdashboard section).
CHART_SECTION = "Georgia Totals"
RACE_SECTION = "Data by Race"
ETHNICITY_SECTION = "Data by Ethnicity"
AGE_SECTION = "Data by Age"
INSURANCE_SECTION = "Data by Insurance Coverage"
DISTRICT_SECTION = "Data by District"
COUNTY_SECTION = "Data by County"

# The UNKNOWN county / district: children with no Georgia address in GRITS.
UNKNOWN_COUNTY = "UNKNOWN"
UNKNOWN_DISTRICT = "Unknown"

# The 36-month rule and the cohort, as each report's methods text states them.
UP_TO_DATE_BY_MONTHS = 36

# Rounding tolerance: DPH prints percents to 0.1 point, so a count-weighted
# mean of rounded group values and a rounded total can differ by up to 0.05 +
# 0.05 point (0.001 as a proportion); a hair more absorbs float noise.
WEIGHTED_TOLERANCE = 0.0011

# =============================================================================
# 2. Source label maps (recorded on the manifest; any unmapped label stops)
# =============================================================================

# Table column header -> vaccine. Listed with the headline first: this order is
# the contract enum, so the serving layer's default pick is the 7-vaccine series.
VACCINE_HEADERS: dict[str, str] = {
    "7-Vaccine Series": "seven_vaccine_series",
    "DTaP": "dtap",
    "IPV": "ipv",
    "MMR": "mmr",
    "HiB": "hib",
    "HepB": "hepb",
    "Var": "varicella",
    "PCV": "pcv",
    "HepA": "hepa",
    "Rota": "rotavirus",
}
# Bar label in the "Georgia Totals" chart -> vaccine ("Pertussus" sic).
CHART_VACCINES: dict[str, str] = {
    "7-Vaccine Series (DTaP, IPV, MMR, Hib, HepB, Varicella, PCV)": (
        "seven_vaccine_series"
    ),
    "Diphtheria, Tetanus, & acellular Pertussus (DTaP)": "dtap",
    "Poliovirus (IPV)": "ipv",
    "Measles, Mumps, Rubella (MMR)": "mmr",
    "Haemophilus influenzae type b (Hib)": "hib",
    "Hepatitis B (HepB)": "hepb",
    "Varicella": "varicella",
    "Pneumococcal conjugate vaccine (PCV)": "pcv",
    "Hepatitis A (HepA)": "hepa",
    "Rotavirus": "rotavirus",
}
VACCINE_VALUES = list(VACCINE_HEADERS.values())
SERIES = "seven_vaccine_series"
# The 7-vaccine series is 4 DTaP, 3 IPV, 1 MMR, 3 Hib, 3 HepB, 1 varicella and
# 4 PCV (the same dose counts as the single-vaccine columns), so a child up to
# date on the series is up to date on each of these seven.
SERIES_COMPONENTS = ["dtap", "ipv", "mmr", "hib", "hepb", "varicella", "pcv"]

# DPH race groups (any ethnicity: they include Hispanic children). Values
# follow the demographics keys' spelling, but this is a topic-specific column.
RACE_MAP: dict[str, str] = {
    "White": "white",
    "Black or African-American": "black",
    "Asian": "asian",
    "American Indian or Alaska Native": "native_american",
    "Native Hawaiian or Other Pacific Islander": "pacific_islander",
    "Other Race": "other",
    "Unknown": "unknown",
}
ETHNICITY_MAP: dict[str, str] = {
    "Hispanic or Latino": "hispanic",
    "Not Hispanic or Latino": "not_hispanic",
    "Unknown": "unknown",
}
AGE_MAP: dict[str, str] = {
    "19 through 24 months": "19_24_months",
    "25 through 35 months": "25_35_months",
}
# Insurance paying for the child's vaccine doses (DPH's note under the table):
# public = Medicaid, PeachCare and American Indian / Alaska Native coverage;
# private = any other; "insured without vaccine coverage" = private insurance
# that does not cover vaccines without a copay or coinsurance; multiple = some
# doses private, some public; any public = at least one dose public. Values
# match the sibling adolescent topic's (same DPH labels).
ONLY_PUBLIC = "only_public"
MULTIPLE = "multiple_insurance_types"
ANY_PUBLIC = "any_public_insurance"
INSURANCE_MAP: dict[str, str] = {
    "Only Private": "only_private",
    "Only Public": "only_public",
    "Multiple Insurance Types": "multiple_insurance_types",
    "Only Insured without Vaccine Coverage": "only_insured_without_vaccine_coverage",
    "Uninsured": "uninsured",
    "Unknown": "unknown",
    "Any Public Insurance": ANY_PUBLIC,
}
# DPH's Flag column: "*" when the county's registry count is >= 20% off the
# expected population, "" otherwise.
FLAG_MAP: dict[str, str] = {"*": "true", "": "false"}

# Breakdown tables: section -> (label header, count header or None, gold
# column, label map). The insurance table has no count column in this report.
BREAKDOWNS: dict[str, tuple[str, str | None, str, dict[str, str]]] = {
    RACE_SECTION: ("Race", "Total by Race", "race", RACE_MAP),
    ETHNICITY_SECTION: ("Ethnicity", "Total by Ethnicity", "ethnicity", ETHNICITY_MAP),
    AGE_SECTION: ("Age", "Total by Age", "age_bracket", AGE_MAP),
    INSURANCE_SECTION: ("Insurance Type", None, "insurance_type", INSURANCE_MAP),
}
BREAKDOWN_COLUMNS = ["race", "ethnicity", "age_bracket", "insurance_type"]
# Tables with a count column: section -> (label header, count header). Each
# sums to the report's N (the county table with its UNKNOWN row included).
COUNTED_TABLES: dict[str, tuple[str, str]] = {
    RACE_SECTION: ("Race", "Total by Race"),
    ETHNICITY_SECTION: ("Ethnicity", "Total by Ethnicity"),
    AGE_SECTION: ("Age", "Total by Age"),
    DISTRICT_SECTION: ("District", "Total by District"),
    COUNTY_SECTION: ("County", "Total by County"),
}

# Exact headers per table (rename coverage, §4.1): a renamed, added or dropped
# column stops the run before any value is read.
EXPECTED_HEADERS: dict[str, list[str]] = {
    **{
        section: [label, *([count] if count else []), *VACCINE_HEADERS]
        for section, (label, count, _, _) in BREAKDOWNS.items()
    },
    DISTRICT_SECTION: ["District", "Total by District", "Flag", *VACCINE_HEADERS],
    COUNTY_SECTION: [
        "District",
        "County",
        "Total by County",
        "Flag",
        *VACCINE_HEADERS,
    ],
}

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_METRIC = "pct_up_to_date"
DENOMINATOR = "num_children"
FLAG = "population_mismatch_flag"
METRIC_COLUMNS = [KEY_METRIC, DENOMINATOR]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    *BREAKDOWN_COLUMNS,
    "vaccine",
    KEY_METRIC,
    DENOMINATOR,
    FLAG,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    **{c: pl.Utf8 for c in BREAKDOWN_COLUMNS},
    "vaccine": pl.Utf8,
    FLAG: pl.Boolean,
    KEY_METRIC: pl.Float64,
    DENOMINATOR: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", *BREAKDOWN_COLUMNS, "vaccine"]
DEDUP_KEYS = {
    "state": ["year", *BREAKDOWN_COLUMNS, "vaccine"],
    "county": ["year", "county_fips", *BREAKDOWN_COLUMNS, "vaccine"],
}

# =============================================================================
# 4. Quality checks (§15b) -- one scan each, pivots never self-joins
# =============================================================================

_GROUP = "year, county_fips, race, ethnicity, age_bracket, insurance_type"
_STATE_TOTAL = (
    "county_fips IS NULL AND race = 'all' AND ethnicity = 'all' "
    "AND age_bracket = 'all' AND insurance_type = 'all'"
)


def _only(column: str) -> str:
    """SQL: a state row broken out by ``column`` alone (the others at 'all')."""
    others = [c for c in BREAKDOWN_COLUMNS if c != column]
    return f"county_fips IS NULL AND {column} <> 'all' AND " + " AND ".join(
        f"{c} = 'all'" for c in others
    )


_COUNTED_AXES = ["race", "ethnicity", "age_bracket"]

_PARTITION_SUMS = ",\n".join(
    f"SUM(CASE WHEN {_only(c)} THEN num_children END) AS {c}_n" for c in _COUNTED_AXES
)
_WEIGHTED_MEANS = ",\n".join(
    f"SUM(CASE WHEN {_only(c)} THEN num_children * pct_up_to_date END) / "
    f"SUM(CASE WHEN {_only(c)} THEN num_children END) AS {c}_pct"
    for c in _COUNTED_AXES
)

QUALITY_CHECKS = [
    {
        "name": "ten_vaccine_rows_per_group",
        "description": (
            "Every published group (a county, or a statewide total or "
            "breakdown group) has exactly one row for each of the ten "
            "vaccines: DPH publishes all ten coverage figures for every "
            "group in every report."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GROUP}, COUNT(*) AS n, "
            f"COUNT(DISTINCT vaccine) AS v FROM {{object}} GROUP BY {_GROUP}) "
            "WHERE n <> 10 OR v <> 10"
        ),
        "mustBe": 0,
    },
    {
        "name": "num_children_same_on_every_vaccine_row",
        "description": (
            "num_children is the group's cohort count, the same on all ten "
            "vaccine rows of a group (or NULL on all ten, for insurance "
            "groups): it counts children evaluated, not children vaccinated."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GROUP} FROM {{object}} "
            f"GROUP BY {_GROUP} HAVING COUNT(DISTINCT num_children) > 1 "
            "OR COUNT(num_children) NOT IN (0, COUNT(*)))"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_breakdown_per_row",
        "description": (
            "DPH publishes one-way tables only: at most one of race, "
            "ethnicity, age_bracket and insurance_type is not 'all' on a row "
            "(they are never crossed)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            + " + ".join(f"CAST({c} <> 'all' AS INTEGER)" for c in BREAKDOWN_COLUMNS)
            + " > 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "breakdowns_statewide_only",
        "description": (
            "The race, ethnicity, age and insurance breakdowns are statewide "
            "only: every county row has all four at 'all'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND ("
            + " OR ".join(f"{c} <> 'all'" for c in BREAKDOWN_COLUMNS)
            + ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "num_children_null_only_on_insurance_rows",
        "description": (
            "The child report's insurance table has no count column, so "
            "num_children is NULL exactly on the insurance rows "
            "(insurance_type not 'all') and published everywhere else."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            "(num_children IS NULL) <> (insurance_type <> 'all')"
        ),
        "mustBe": 0,
    },
    {
        "name": "pct_up_to_date_never_null",
        "description": (
            "DPH suppresses nothing: every group has a coverage figure for "
            "every vaccine, so a NULL can only be a transform defect."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE pct_up_to_date IS NULL",
        "mustBe": 0,
    },
    {
        "name": "num_children_positive",
        "description": (
            "A published cohort count is at least 1 (the smallest county "
            "cohort is 20 children): a coverage share of no children cannot "
            "exist."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_children IS NOT NULL AND num_children < 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "breakdown_counts_sum_to_state_total",
        "description": (
            "Partition sums: for every year and vaccine, the race groups' "
            "counts, the ethnicity groups' counts and the two age bands' "
            "counts each sum exactly to the statewide total num_children "
            "(DPH's race groups include Hispanic children, so race and "
            "ethnicity are two separate partitions of the same children)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, vaccine, "
            f"MAX(CASE WHEN {_STATE_TOTAL} THEN num_children END) AS total,\n"
            f"{_PARTITION_SUMS}\nFROM {{object}} GROUP BY year, vaccine) WHERE "
            + " OR ".join(f"{c}_n IS NULL OR {c}_n <> total" for c in _COUNTED_AXES)
        ),
        "mustBe": 0,
    },
    {
        "name": "breakdown_coverage_reproduces_state_total",
        "description": (
            "For every year and vaccine, the count-weighted mean of the race "
            "groups' coverage (and of the ethnicity groups', and of the age "
            "bands') equals the statewide pct_up_to_date within 0.0011 (both "
            "sides are DPH's percents rounded to 0.1 point)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, vaccine, "
            f"MAX(CASE WHEN {_STATE_TOTAL} THEN pct_up_to_date END) AS total,\n"
            f"{_WEIGHTED_MEANS}\nFROM {{object}} GROUP BY year, vaccine) WHERE "
            + " OR ".join(
                f"{c}_pct IS NULL OR ABS({c}_pct - total) > {WEIGHTED_TOLERANCE}"
                for c in _COUNTED_AXES
            )
        ),
        "mustBe": 0,
    },
    {
        "name": "county_counts_within_state_total",
        "description": (
            "The 159 county counts sum to less than the statewide total for "
            "every year and vaccine: the children with no Georgia address in "
            "the registry (DPH's 'unknown' county) are in the state rows only."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, vaccine, "
            f"MAX(CASE WHEN {_STATE_TOTAL} THEN num_children END) AS total, "
            "SUM(CASE WHEN county_fips IS NOT NULL THEN num_children END) "
            "AS counties FROM {object} GROUP BY year, vaccine) "
            "WHERE counties IS NULL OR total IS NULL OR counties >= total"
        ),
        "mustBe": 0,
    },
    {
        "name": "all_159_counties_every_year",
        "description": (
            "DPH's county table lists all 159 Georgia counties in every "
            "report, so every year has 159 distinct county_fips."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT county_fips) AS c "
            f"FROM {{object}} GROUP BY year) WHERE c <> {NUM_GEORGIA_COUNTIES}"
        ),
        "mustBe": 0,
    },
    {
        "name": "series_not_above_its_component_vaccines",
        "description": (
            "A child up to date on the 7-vaccine series (4 DTaP, 3 IPV, 1 "
            "MMR, 3 Hib, 3 HepB, 1 varicella, 4 PCV) is up to date on each "
            "of those seven vaccines, so the series coverage is never above "
            "any of theirs for the same group (exact: rounding preserves "
            "order)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {_GROUP}, "
            f"MAX(CASE WHEN vaccine = '{SERIES}' THEN pct_up_to_date END) AS s, "
            "MIN(CASE WHEN vaccine IN ("
            + ", ".join(f"'{v}'" for v in SERIES_COMPONENTS)
            + f") THEN pct_up_to_date END) AS m FROM {{object}} GROUP BY {_GROUP}) "
            "WHERE s IS NOT NULL AND m IS NOT NULL AND s > m"
        ),
        "mustBe": 0,
    },
    {
        "name": "any_public_insurance_between_its_parts",
        "description": (
            f"Observed pattern, not a structural rule: in every report "
            f"2018-2025 and for every vaccine, the coverage of {ANY_PUBLIC} "
            f"(at least one dose paid by public insurance; it contains every "
            f"{ONLY_PUBLIC} child and overlaps {MULTIPLE}) lies between "
            f"{ONLY_PUBLIC}'s and {MULTIPLE}'s (within 0.001 for rounding). "
            "A failure means a mis-mapped insurance label or a change in "
            "DPH's classification: check the bronze before relaxing it."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, vaccine, "
            f"MAX(CASE WHEN insurance_type = '{ANY_PUBLIC}' THEN pct_up_to_date "
            f"END) AS a, MAX(CASE WHEN insurance_type = '{ONLY_PUBLIC}' "
            "THEN pct_up_to_date END) AS p, MAX(CASE WHEN insurance_type = "
            f"'{MULTIPLE}' THEN pct_up_to_date END) AS m FROM {{object}} "
            "WHERE county_fips IS NULL GROUP BY year, vaccine) "
            "WHERE a IS NULL OR p IS NULL OR m IS NULL "
            "OR a < LEAST(p, m) - 0.001 OR a > GREATEST(p, m) + 0.001"
        ),
        "mustBe": 0,
    },
    {
        "name": "population_mismatch_flag_on_county_rows_only",
        "description": (
            f"{FLAG} is true or false on every county row and NULL on every "
            "state row (DPH flags counties and districts, never the state)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} "
            f"WHERE ({FLAG} IS NULL) <> (county_fips IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "population_mismatch_flag_constant_per_county_year",
        "description": (
            f"{FLAG} describes the county's registry count for the year, so "
            "it is the same on all ten vaccine rows of a county-year."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips FROM {object} "
            "WHERE county_fips IS NOT NULL GROUP BY year, county_fips "
            f"HAVING COUNT(DISTINCT {FLAG}) > 1)"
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
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: DPH publishes state and county figures only, so "
            "tract_geoid is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

# =============================================================================
# 5. Contract prose
# =============================================================================


def _span(values: list, pct: bool = False) -> str:
    """'lo-hi' over the reports (as whole percents when ``pct``)."""
    lo, hi = min(values), max(values)
    return f"{lo * 100:.0f}-{hi * 100:.0f}%%" if pct else f"{lo:,}-{hi:,}"


def limitations_text(checks: dict[int, dict]) -> str:
    """Contract limitations, with the spans measured from this run's reports.

    Data Talk grounds on a 500-char prefix of this text: the county coverage
    gap, the estimate wording and the race/ethnicity overlap lead.
    """
    shares = [c["unknown_county_share"] for c in checks.values()]
    flagged = [c["flagged_counties"] for c in checks.values()]
    smallest = min(c["smallest_county_children"] for c in checks.values())
    return (
        "County rows cover only children with a Georgia address in the GRITS "
        f"registry: {_span(shares, pct=True)} of each year's children have "
        "none (DPH's UNKNOWN county) and count in the statewide rows only, "
        "so counties never add up to Georgia. DPH asks that county figures "
        f"be read as estimates and flags {_span(flagged)} counties a year "
        f"({FLAG}) whose registry count is 20%% or more off the expected "
        "number of children. Every race group includes Hispanic children "
        "and ethnicity is a separate table (not the platform's demographic "
        "codes, whose race groups are non-Hispanic); the race, ethnicity, "
        "age and insurance breakdowns are statewide only and never crossed. "
        "County counts are not county populations. "
        "num_children repeats on every vaccine row of a "
        "group: never add it across vaccines. The insurance rows have no "
        f"count (DPH publishes none), and {ANY_PUBLIC} overlaps {ONLY_PUBLIC} "
        f"and {MULTIPLE}. Figures count doses recorded in GRITS, not a "
        "survey: doses given out of state or never entered are missed, so "
        "coverage is understated where records are sparse (on the 7-vaccine "
        "series the unknown race and unknown ethnicity groups are below the "
        "statewide figure in every year), and DPH "
        "chose the 19-35 month ages to match CDC's National Immunization "
        "Survey (NIS-Child), whose survey estimates these are not. The "
        "cohort is the registry records DPH kept (records with no childhood "
        "vaccine, out-of-state, duplicate, test and birth-placeholder records "
        "and children who died removed). A county is the first complete "
        "Georgia address on the child's record; DPH notes that counties "
        "bordering other states may have children vaccinated out of state, "
        "and counties with much moving in and out (military bases) may show "
        "lower coverage because children leave before finishing their "
        "vaccines. DPH suppresses nothing: county cohorts as small as "
        f"{smallest} children are published as they are, some at 100%% "
        "coverage, so small counties swing from year to year. Percents are "
        "published to 0.1 point. The registry cohort shrank relative to "
        "births over 2018-2025 (about 1.37 times the births of its birth "
        "window in 2018 and 0.98 in 2025, our check against OASIS births), "
        "so each year counts a different mix of records and trends partly "
        "reflect registry cleaning, not only vaccination. All eight reports "
        "(2018-2025) use one "
        "method, all registry records; DPH's studies before 2018 sampled "
        "children and are not in this series. DPH regenerates the reports in "
        "place; these are as retrieved 2026-10-24. The public health "
        "district table is not served. tract_geoid is always NULL."
    )


USAGE = (
    "Star-schema fact table at state and county grain. Join the counties "
    "dimension on county_fips; tract_geoid is always NULL. Pick one vaccine "
    "(seven_vaccine_series is the headline: the combined 7-vaccine series). "
    "Pin race, ethnicity, age_bracket and insurance_type to 'all' except the "
    "one breakdown you want: they are never crossed, and county rows carry "
    "'all' on all four. The statewide row (all four at 'all', county_fips "
    "NULL) is the Georgia total; county rows never add up to it. To combine "
    "counties or groups, weight pct_up_to_date by num_children, "
    "SUM(pct_up_to_date * num_children) / SUM(num_children), which "
    "reproduces DPH's combined figure to within 0.1 percentage point "
    "(rounding); never average the shares unweighted, and never add "
    "num_children across vaccines. Read directly with DuckDB over Parquet."
)

YEAR_MEANING = (
    "year is the DPH report year. Its children are those aged 19 through 35 "
    "months during that year, born February 1 three years before through "
    "May 31 of the year before (2025: born 2022-02-01 to 2024-05-31), and a "
    f"child counts as up to date on a vaccine when every dose was correctly "
    f"given by {UP_TO_DATE_BY_MONTHS} months of age."
)

NON_ADDITIVE = [
    {
        "column": "vaccine",
        "metrics": [DENOMINATOR],
        "reason": (
            "num_children is the group's cohort count, repeated on each of "
            "the ten vaccine rows (the children evaluated, not the children "
            "vaccinated), so summed across vaccines it counts every child ten "
            "times."
        ),
    },
    {
        "column": "insurance_type",
        "values": [ANY_PUBLIC, ONLY_PUBLIC, MULTIPLE],
        "reason": (
            f"{ANY_PUBLIC} (at least one vaccine dose paid by public "
            f"insurance) contains every {ONLY_PUBLIC} child and overlaps "
            f"{MULTIPLE}: in DPH's adolescent report, which uses the same "
            "classification and publishes counts, it is smaller than "
            f"{ONLY_PUBLIC} plus {MULTIPLE} every year, so some children "
            "with multiple types had no publicly covered dose. Never add it "
            "to the others; the six other types do not overlap each other."
        ),
    },
]

_NO_NULLS = (
    "Never NULL: DPH publishes every figure for every group, with no suppression."
)


COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "DPH report year: the year the cohort of children was 19 through "
            "35 months old (see year_meaning for the birth window and the "
            "36-month rule)."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code, matched from DPH's county name through "
            "the counties dimension: the county of the first complete Georgia "
            "address on the child's registry record. NULL on statewide rows. "
            "Children with no Georgia address (DPH's 'unknown' county, 44-48% "
            "of each year's children) have no county row and are counted in "
            "the statewide rows only."
        ),
        "null_meaning": "Statewide row (Georgia as a whole).",
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: DPH publishes state and county figures only. Kept "
            "for the health domain's standard key shape."
        ),
        "null_meaning": "Always NULL (no tract figures in the source).",
    },
    {
        "name": "race",
        "type": "string",
        "nullable": False,
        "validValues": [TOTAL, *RACE_MAP.values()],
        "example": "black",
        "label": "Race",
        "short_description": (
            "DPH race group (any ethnicity: each includes Hispanic children); "
            "'all' is every child."
        ),
        "description": (
            "Child's race as recorded in GRITS, DPH's statewide race table "
            "(topic-specific, not the shared demographic axis): white, black "
            "(Black or African American), asian, native_american (American "
            "Indian or Alaska Native), pacific_islander (Native Hawaiian or "
            "Other Pacific Islander), other (Other Race) and unknown; 'all' is "
            "every child. Each race group includes Hispanic children (white "
            "is White of any ethnicity, not non-Hispanic White), so a race "
            "group is never added to or compared as a share with the "
            "ethnicity column's 'hispanic'. The groups are mutually exclusive "
            "and their counts sum to the 'all' total. DPH publishes no "
            "two-or-more-races group. Statewide rows only; every county row "
            "and every non-race statewide row is 'all'."
        ),
    },
    {
        "name": "ethnicity",
        "type": "string",
        "nullable": False,
        "validValues": [TOTAL, *ETHNICITY_MAP.values()],
        "example": "hispanic",
        "label": "Ethnicity",
        "short_description": (
            "Hispanic or Latino, not Hispanic, or unknown; 'all' is every child."
        ),
        "description": (
            "Child's ethnicity as recorded in GRITS, DPH's statewide "
            "ethnicity table: hispanic (Hispanic or Latino, of any race), "
            "not_hispanic and unknown; 'all' is every child. Separate from "
            "race (DPH never crosses them): a Hispanic child is also in one "
            "of the race groups. The three groups are mutually exclusive and "
            "sum to 'all'. Statewide rows only; every other row is 'all'."
        ),
    },
    {
        "name": "age_bracket",
        "type": "string",
        "nullable": False,
        "validValues": [TOTAL, *AGE_MAP.values()],
        "example": "25_35_months",
        "label": "Age Band",
        "short_description": (
            "Child's age band, 19-24 or 25-35 months; 'all' is every child."
        ),
        "description": (
            "Child's age band as DPH publishes it: 19_24_months (19 through "
            "24 months) or 25_35_months (25 through 35 months, about four in "
            "five children); 'all' is every child. The report does not say "
            "on which date age is measured. The two bands are mutually "
            "exclusive and sum to 'all'. Statewide rows only; every other row "
            "is 'all'."
        ),
    },
    {
        "name": "insurance_type",
        "type": "string",
        "nullable": False,
        "validValues": [TOTAL, *INSURANCE_MAP.values()],
        "example": ONLY_PUBLIC,
        "label": "Insurance Type",
        "short_description": (
            f"Who covered the child's vaccine doses; {ANY_PUBLIC} overlaps "
            f"{ONLY_PUBLIC} and {MULTIPLE}."
        ),
        "description": (
            "How the child's vaccine doses were covered, in DPH's words "
            f"(statewide insurance table): {ONLY_PUBLIC} (public insurance "
            "only: Medicaid, PeachCare, and insurance for American Indians "
            "and Alaska Natives), only_private (any non-public insurance), "
            f"{MULTIPLE} (some doses covered by private insurance and some by "
            "public), only_insured_without_vaccine_coverage (private "
            "insurance that does not cover vaccines without a copayment or "
            f"coinsurance), uninsured, unknown, and {ANY_PUBLIC} (at least "
            f"one dose covered by public insurance), which contains every "
            f"{ONLY_PUBLIC} child and overlaps {MULTIPLE} (in DPH's "
            "adolescent report, which publishes counts, some children with "
            "multiple types have no publicly covered dose): never add it to "
            "the others. "
            "'all' is every child. DPH publishes no child count for these "
            "groups (num_children is NULL). Statewide rows only; every other "
            "row is 'all'."
        ),
    },
    {
        "name": "vaccine",
        "type": "string",
        "nullable": False,
        "validValues": VACCINE_VALUES,
        "example": SERIES,
        "label": "Vaccine",
        "short_description": (
            "Vaccine, or the combined 7-vaccine series (the headline); pick "
            "one, there is no total."
        ),
        "description": (
            "What the child is up to date on, with the doses DPH requires by "
            "36 months: seven_vaccine_series (the combined series: 4 DTaP, 3 "
            "IPV, 1 MMR, 3 Hib, 3 HepB, 1 varicella and 4 PCV; the headline, "
            "and never above any of those seven), dtap (4 doses of diphtheria, "
            "tetanus and acellular pertussis), ipv (3 doses of inactivated "
            "polio), mmr (1 dose of measles, mumps and rubella), hib (3 doses "
            "of Haemophilus influenzae type b), hepb (3 doses of hepatitis "
            "B), varicella (1 dose of chickenpox vaccine), pcv (4 doses of "
            "pneumococcal conjugate), hepa (2 doses of hepatitis A) and "
            "rotavirus (2 or 3 doses). No total value: pick one vaccine."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": "Share Up to Date",
        "example": 0.752,
        "null_meaning": _NO_NULLS,
        "short_description": (
            "Share of the group's children aged 19-35 months up to date on "
            "the vaccine (all doses by 36 months)."
        ),
        "description": (
            "Share of the group's children (num_children) up to date on the "
            "vaccine: every required dose correctly given by 36 months of "
            "age, per the GRITS registry. DPH's published percent (one "
            "decimal) divided by 100, so 0.752 = 75.2%%. County figures are "
            "DPH estimates for the children with a Georgia address in the "
            "county; small counties (from 20 children) are published as is, "
            "including 1.0."
        ),
    },
    {
        "name": DENOMINATOR,
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "label": "Children",
        "example": 286826,
        "null_meaning": (
            "NULL on the insurance rows only: the child report's insurance "
            "table publishes coverage without a count of children."
        ),
        "description": (
            "Children in the group: the GRITS records of the report's birth "
            "window after DPH removed records with no childhood vaccine, "
            "out-of-state, duplicate, test and birth-placeholder records and "
            "those of children who died, as published ('Total by ...'; the "
            "Georgia total is the N in the report's chart title). The "
            "denominator of pct_up_to_date. The same count on all ten "
            "vaccine rows of a group, so never add it across vaccines. A "
            "county's count covers only children DPH assigned to it by "
            "address, not its population; the Georgia total (286,826 in "
            "2025) also holds the children with no Georgia address, so the "
            "counties never add up to it."
        ),
    },
    {
        "name": FLAG,
        "type": "boolean",
        "exclude_from_grain": True,
        "example": False,
        "label": "Population Mismatch Flag",
        "short_description": (
            "True when DPH flags the county: its registry count is 20%% or "
            "more off the expected number of children."
        ),
        "description": (
            "DPH's Flag (an asterisk in the report): true when the number of "
            "children the GRITS registry assigns to the county from addresses "
            "is at least 20%% more or fewer than the number of children aged "
            "19 through 35 months expected from that year's population data "
            "in DPH's OASIS, which DPH attributes to inaccurate or incomplete "
            "address data; false otherwise. A flagged county's figures are "
            "less reliable, and DPH asks that all county figures be read as "
            "estimates, flagged or not. Describes the county-year (the same "
            "on all ten vaccine rows), not part of the row's key."
        ),
        "null_meaning": "NULL on statewide rows: DPH flags counties only.",
    },
]


# =============================================================================
# 6. Per-report read
# =============================================================================


def _expected_files() -> list[tuple[int, Path]]:
    """Pinned (year, report) pairs; a missing or an unexpected report stops."""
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


def _check_methods(report: ImmunizationReport, year: int, n: int) -> dict:
    """The methods text states this year's cohort, N and the 36-month rule.

    ``year_meaning`` is written from these sentences; a report whose text
    moves the birth window or the rule stops the run so the prose is updated.
    """
    expected = {
        "cohort_year": f"aged 19 through 35 months old in {year}",
        "birth_window": (
            f"born between February 01, {year - 3} and May 31, {year - 1}"
        ),
        "records": f"resulting in {n:,} records",
        "up_to_date_rule": (f"correctly administered by {UP_TO_DATE_BY_MONTHS} months"),
    }
    missing = {k: v for k, v in expected.items() if v not in report.text}
    if missing:
        raise ValueError(f"{report.path.name}: methods text lacks {missing}")
    return {
        "birth_window": f"{year - 3}-02-01 to {year - 1}-05-31",
        "records": n,
    }


def read_tables(
    report: ImmunizationReport, year: int, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[str, pl.DataFrame], int]:
    """The chart and the six tables, typed checks done, plus the cohort N.

    Returns (chart frame, {section: all-Utf8 table}, N). Checks the section
    set, every header list, and that every caption and the chart title name
    the report year and one N; records each table's read loss.
    """
    name = report.path.name
    if set(report.charts) != {CHART_SECTION}:
        raise ValueError(f"{name}: charts {sorted(report.charts)} != [{CHART_SECTION}]")
    if set(report.tables) != set(EXPECTED_HEADERS):
        raise ValueError(
            f"{name}: tables {sorted(report.tables)} != {sorted(EXPECTED_HEADERS)}"
        )
    chart = report.charts[CHART_SECTION]
    n = chart_n(chart.title)
    if f"Georgia {year}, N = {n:,}" not in chart.title:
        raise ValueError(f"{name}: chart title {chart.title!r} names another year")

    tables: dict[str, pl.DataFrame] = {}
    for section, headers in EXPECTED_HEADERS.items():
        table = report.tables[section]
        df, loss = table.to_frame()
        manifest.record_read_loss(
            year, f"{name} [{section}]", loss["raw_rows"], loss["parsed_rows"]
        )
        # Rename coverage (§4.1): exact headers, so no column is silently lost.
        if list(df.columns) != headers:
            raise ValueError(f"{name} {section}: headers {df.columns} != {headers}")
        # Every caption names the report year and the chart's N.
        if not table.caption.endswith(f"Georgia {year}, N = {n:,}"):
            raise ValueError(f"{name} {section}: caption {table.caption!r}")
        tables[section] = df
    return chart.to_frame(), tables, n


def _unpivot(df: pl.DataFrame, index: list[str]) -> pl.DataFrame:
    """Wide vaccine columns -> one row per vaccine (header + display percent)."""
    return df.unpivot(
        index=index,
        on=list(VACCINE_HEADERS),
        variable_name="vaccine_header",
        value_name="pct_display",
    )


def _vaccine_and_pct(
    long: pl.DataFrame, manifest: TransformManifest | None = None
) -> pl.DataFrame:
    """Map the vaccine header and type the percent (strict: no suppression).

    Records the vaccine map on the manifest when given one (gold rows); the
    cross-checks' copies pass none.
    """
    out = long.with_columns(
        pl.col("vaccine_header").replace_strict(VACCINE_HEADERS).alias("vaccine"),
        percent_to_proportion("pct_display").alias(KEY_METRIC),
    )
    if manifest is not None:
        manifest.record_categorical(
            column="vaccine",
            map_dict=VACCINE_HEADERS,
            bronze_series=out["vaccine_header"],
            gold_series=out["vaccine"],
        )
    return out


def state_rows(
    chart: pl.DataFrame,
    tables: dict[str, pl.DataFrame],
    year: int,
    n: int,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Statewide rows: the chart's totals and the four one-way breakdowns."""
    # Chart: the printed label (text) is the published figure; the plotted
    # value must agree with it (checked), so either reads the same number.
    total = chart.with_columns(
        pl.col("label").replace_strict(CHART_VACCINES).alias("vaccine"),
        percent_to_proportion("text").alias(KEY_METRIC),
    )
    manifest.record_categorical(
        column="vaccine",
        map_dict=CHART_VACCINES,
        bronze_series=total["label"],
        gold_series=total["vaccine"],
    )
    if total["vaccine"].n_unique() != len(VACCINE_VALUES) or total.height != len(
        VACCINE_VALUES
    ):
        raise ValueError(f"{year}: chart bars {chart['label'].to_list()}")
    disagree = total.filter((pl.col("value") / 100.0).round(4) != pl.col(KEY_METRIC))
    if disagree.height:
        raise ValueError(f"{year}: chart values disagree with labels: {disagree}")
    frames = [
        total.select(
            *[pl.lit(TOTAL).alias(c) for c in BREAKDOWN_COLUMNS],
            "vaccine",
            KEY_METRIC,
            pl.lit(n, dtype=pl.Int64).alias(DENOMINATOR),
        )
    ]

    for section, (label, count, column, label_map) in BREAKDOWNS.items():
        df = tables[section]
        if (
            set(df[label].to_list()) != set(label_map)
            or df[label].n_unique() != df.height
        ):
            raise ValueError(f"{year} {section}: labels {df[label].to_list()}")
        index = [label, count] if count else [label]
        long = _vaccine_and_pct(_unpivot(df, index), manifest).with_columns(
            pl.col(label).replace_strict(label_map).alias(column),
            (
                count_from_display(count) if count else pl.lit(None, dtype=pl.Int64)
            ).alias(DENOMINATOR),
        )
        manifest.record_categorical(
            column=column,
            map_dict=label_map,
            bronze_series=long[label],
            gold_series=long[column],
        )
        frames.append(
            long.select(
                *[
                    (pl.col(c) if c == column else pl.lit(TOTAL)).alias(c)
                    for c in BREAKDOWN_COLUMNS
                ],
                "vaccine",
                KEY_METRIC,
                DENOMINATOR,
            )
        )
    return pl.concat(frames).with_columns(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit(None, dtype=pl.Boolean).alias(FLAG),
        pl.lit("state").alias("detail_level"),
    )


def county_rows(
    tables: dict[str, pl.DataFrame], year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """County rows (UNKNOWN dropped and recorded), names still unresolved."""
    df = tables[COUNTY_SECTION]
    unknown = df.filter(pl.col("County") == UNKNOWN_COUNTY)
    if unknown.height != 1 or unknown["District"][0] != UNKNOWN_DISTRICT:
        raise ValueError(f"{year}: expected one UNKNOWN county row, got {unknown}")
    # Children with no Georgia address in GRITS: no county to key them to.
    # They stay in every statewide row; the 10 vaccine observations are dropped.
    manifest.record_filtered(
        year, len(VACCINE_HEADERS), "county_unknown_no_georgia_address"
    )
    logger.info(
        f"{year}: dropped county UNKNOWN ({unknown['Total by County'][0]} "
        "children with no Georgia address) from county rows"
    )
    counties = df.filter(pl.col("County") != UNKNOWN_COUNTY)
    long = _vaccine_and_pct(
        _unpivot(counties, ["County", "Total by County", "Flag"]), manifest
    )
    if set(long["Flag"].unique().to_list()) - set(FLAG_MAP):
        raise ValueError(f"{year}: unexpected Flag values {long['Flag'].unique()}")
    long = long.with_columns(
        pl.col("Flag").replace_strict(FLAG_MAP).alias("_flag_str"),
        count_from_display("Total by County").alias(DENOMINATOR),
    )
    manifest.record_categorical(
        column=FLAG,
        map_dict=FLAG_MAP,
        bronze_series=long["Flag"],
        gold_series=long["_flag_str"],
    )
    return long.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.col("County").alias("county_name"),
        *[pl.lit(TOTAL).alias(c) for c in BREAKDOWN_COLUMNS],
        "vaccine",
        (pl.col("_flag_str") == "true").alias(FLAG),
        KEY_METRIC,
        DENOMINATOR,
        pl.lit("county").alias("detail_level"),
    )


# =============================================================================
# 7. Cross-checks (hard failures; results on the manifest)
# =============================================================================


def _weighted(long: pl.DataFrame, by: list[str]) -> pl.DataFrame:
    """Count-weighted coverage per ``by`` group (vaccine always included)."""
    return long.group_by([*by, "vaccine"]).agg(
        (
            (pl.col(DENOMINATOR) * pl.col(KEY_METRIC)).sum() / pl.col(DENOMINATOR).sum()
        ).alias("weighted"),
        pl.col(DENOMINATOR).sum().alias("n"),
    )


def _typed_counted(df: pl.DataFrame, label: str, count: str) -> pl.DataFrame:
    """A counted table, long by vaccine, with typed coverage and count."""
    return _vaccine_and_pct(_unpivot(df, [label, count])).with_columns(
        count_from_display(count).alias(DENOMINATOR)
    )


def _check_counts(n: int, tables: dict[str, pl.DataFrame]) -> list[str]:
    """Each counted table sums to N; each district's counties to the district."""
    problems = []
    for section, (_, count) in COUNTED_TABLES.items():
        total = int(tables[section].select(count_from_display(count).sum()).item())
        if total != n:
            problems.append(f"{section} counts sum to {total:,}, not N {n:,}")
    county_by_district = (
        tables[COUNTY_SECTION]
        .group_by("District")
        .agg(count_from_display("Total by County").sum().alias("counties"))
    )
    nested = (
        tables[DISTRICT_SECTION]
        .select("District", count_from_display("Total by District").alias("district"))
        .join(county_by_district, on="District", how="full", coalesce=True)
    )
    bad = nested.filter(
        pl.col("counties").is_null()
        | pl.col("district").is_null()
        | (pl.col("counties") != pl.col("district"))
    )
    if bad.height:
        problems.append(f"district counts differ from their counties: {bad}")
    return problems


def _check_weighted(
    state_total: pl.DataFrame, tables: dict[str, pl.DataFrame]
) -> tuple[dict[str, float], list[str]]:
    """Count-weighted coverage reproduces the chart total and each district.

    Every counted table against the chart's statewide figure, and each
    district's counties against the district, within the rounding tolerance.
    """
    problems = []
    max_diff: dict[str, float] = {}
    for section, (label, count) in COUNTED_TABLES.items():
        long = _typed_counted(tables[section], label, count)
        diff = _weighted(long, []).join(state_total, on="vaccine")
        worst = float((diff["weighted"] - diff["total"]).abs().max())
        max_diff[section] = round(worst, 6)
        if worst > WEIGHTED_TOLERANCE or diff.height != len(VACCINE_VALUES):
            problems.append(f"{section} weighted coverage off the chart by {worst}")
    county_long = _typed_counted(
        tables[COUNTY_SECTION].drop("Flag"), "County", "Total by County"
    ).join(tables[COUNTY_SECTION].select("County", "District"), on="County")
    district_pct = _typed_counted(
        tables[DISTRICT_SECTION].drop("Flag"), "District", "Total by District"
    ).select("District", "vaccine", pl.col(KEY_METRIC).alias("district_pct"))
    by_district = _weighted(county_long, ["District"]).join(
        district_pct, on=["District", "vaccine"], how="full", coalesce=True
    )
    worst = float((by_district["weighted"] - by_district["district_pct"]).abs().max())
    max_diff["counties_within_district"] = round(worst, 6)
    if worst > WEIGHTED_TOLERANCE or by_district.null_count().sum_horizontal().item():
        problems.append(f"county coverage off its district by {worst}")
    return max_diff, problems


def _series_above_components(
    state_total: pl.DataFrame, tables: dict[str, pl.DataFrame]
) -> int:
    """Rows (every table row and the chart) whose series beats a component."""
    over = sum(
        df.select(
            [percent_to_proportion(h).alias(v) for h, v in VACCINE_HEADERS.items()]
        )
        .filter(
            pl.col(SERIES) > pl.min_horizontal([pl.col(c) for c in SERIES_COMPONENTS])
        )
        .height
        for df in tables.values()
    )
    chart = dict(state_total.iter_rows())
    return over + int(chart[SERIES] > min(chart[c] for c in SERIES_COMPONENTS))


def _any_public_outside_parts(tables: dict[str, pl.DataFrame]) -> int:
    """Vaccines whose Any Public coverage falls outside Only Public / Multiple.

    An observed pattern in every report 2018-2025, not a structural rule
    (Any Public contains Only Public but only part of Multiple): it guards
    against a mis-mapped insurance label. A failure on a new report means
    checking the bronze before relaxing the check.
    """
    ins = (
        _unpivot(tables[INSURANCE_SECTION], ["Insurance Type"])
        .pipe(_vaccine_and_pct)
        .pivot(on="Insurance Type", index="vaccine", values=KEY_METRIC)
    )
    lo = pl.min_horizontal("Only Public", "Multiple Insurance Types") - 0.001
    hi = pl.max_horizontal("Only Public", "Multiple Insurance Types") + 0.001
    any_public = pl.col("Any Public Insurance")
    return ins.filter((any_public < lo) | (any_public > hi)).height


def cross_check_year(
    year: int,
    n: int,
    state: pl.DataFrame,
    tables: dict[str, pl.DataFrame],
    manifest: TransformManifest,
) -> dict:
    """Sums, weighted means, nesting and ordering checks for one report.

    Raises on any failure; returns the measured results (also the manifest
    note ``cross_checks_{year}``, and the spans in ``limitations``). The
    district table is read here only (it has no geography key in gold).
    """
    state_total = state.filter(
        pl.all_horizontal([pl.col(c) == TOTAL for c in BREAKDOWN_COLUMNS])
    ).select("vaccine", pl.col(KEY_METRIC).alias("total"))
    problems = _check_counts(n, tables)
    max_diff, weighted_problems = _check_weighted(state_total, tables)
    problems += weighted_problems
    series_rows = _series_above_components(state_total, tables)
    if series_rows:
        problems.append(f"{series_rows} row(s) with the series above a component")
    outside = _any_public_outside_parts(tables)
    if outside:
        problems.append(f"any public outside its parts for {outside} vaccine(s)")

    named = tables[COUNTY_SECTION].with_columns(
        count_from_display("Total by County").alias("n")
    )
    unknown_n = int(named.filter(pl.col("County") == UNKNOWN_COUNTY)["n"].item())
    named = named.filter(pl.col("County") != UNKNOWN_COUNTY)
    results = {
        "n": n,
        "unknown_county_children": unknown_n,
        "unknown_county_share": round(unknown_n / n, 4),
        "districts": tables[DISTRICT_SECTION].height,
        "max_weighted_coverage_diff": max_diff,
        "series_above_component_rows": series_rows,
        "any_public_outside_parts": outside,
        "flagged_counties": int((named["Flag"] == "*").sum()),
        "smallest_county_children": int(named["n"].min()),
    }
    manifest.add_note(f"cross_checks_{year}", results)
    if problems:
        raise ValueError(f"{year} cross-checks failed: {problems}")
    logger.info(
        f"{year}: cross-checks pass (N {n:,}; unknown county {unknown_n:,}; "
        f"max weighted diff {max(max_diff.values()):.4f})"
    )
    return results


# =============================================================================
# 8. Pipeline
# =============================================================================


def read_year(
    path: Path, year: int, manifest: TransformManifest
) -> tuple[pl.DataFrame, pl.DataFrame, dict]:
    """One report -> (state rows, county rows by name, cross-check results)."""
    report = read_report(path)
    chart, tables, n = read_tables(report, year, manifest)

    # Bronze rows: long-form observations (bars + table rows x vaccines), so
    # bronze = gold + filtered reconciles per year.
    table_rows = sum(df.height for df in tables.values())
    bronze_obs = chart.height + table_rows * len(VACCINE_HEADERS)
    manifest.record_file(
        path,
        year,
        ERA,
        chart.height + table_rows,
        sorted({h for headers in EXPECTED_HEADERS.values() for h in headers}),
    )
    manifest.record_bronze(year, bronze_obs)
    manifest.add_note(f"methods_{year}", _check_methods(report, year, n))

    state = state_rows(chart, tables, year, n, manifest)
    checks = cross_check_year(year, n, state, tables, manifest)

    # District rows: no geography key in gold (health CLAUDE.md); they feed
    # the cross-checks above only.
    districts = tables[DISTRICT_SECTION]["District"]
    manifest.record_filtered(
        year,
        districts.len() * len(VACCINE_HEADERS),
        "district_rows_no_geography_key",
    )
    logger.info(
        f"{year}: dropped {districts.len()} district rows x "
        f"{len(VACCINE_HEADERS)} vaccines (e.g. {districts.head(3).to_list()})"
    )
    return state, county_rows(tables, year, manifest), checks


def resolve_county_fips(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """DPH county name (capitals) -> 5-digit FIPS via the counties dimension.

    Any unresolved name stops the run; the effective name -> FIPS map is
    recorded as the ``county_fips`` categorical for the unmapped guard.
    """
    names = df.select(pl.col("county_name").unique().sort())
    resolved = add_county_fips(names, "county_name")
    unresolved = resolved.filter(pl.col("county_fips").is_null())["county_name"]
    if unresolved.len() or resolved.height != names.height:
        raise ValueError(
            f"County names not in the counties dimension: {unresolved.to_list()}"
        )
    if resolved["county_fips"].n_unique() != NUM_GEORGIA_COUNTIES:
        raise ValueError(
            f"{resolved.height} names map to {resolved['county_fips'].n_unique()} FIPS"
        )
    name_to_fips = dict(resolved.iter_rows())
    out = df.join(resolved, on="county_name", how="left")
    manifest.record_categorical(
        column="county_fips",
        map_dict=name_to_fips,
        bronze_series=out["county_name"],
        gold_series=out["county_fips"],
    )
    logger.info(f"Resolved {len(name_to_fips)} DPH county names to FIPS")
    return out


def build_gold(
    states: list[pl.DataFrame],
    counties: list[pl.DataFrame],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Key the county rows, concatenate both levels, guard, dedup, null geography."""
    county = resolve_county_fips(pl.concat(counties), manifest)
    frames = [
        df.with_columns(pl.lit(None, dtype=pl.Utf8).alias("tract_geoid")).select(
            STANDARD_COLUMNS
        )
        for df in [*states, county]
    ]
    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (one report per year, each group
    # listed once); were a key ever repeated, keep the higher-coverage row.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def emit_contract(years: list[int], checks: dict[int, dict]) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "The share of Georgia children aged 19 through 35 months who are "
            "up to date on each recommended vaccine (DTaP, polio, MMR, Hib, "
            "hepatitis B, varicella, pneumococcal, hepatitis A, rotavirus) "
            "and on the combined 7-vaccine series, from the Georgia "
            "Department of Public Health's annual coverage studies of the "
            f"GRITS immunization registry, report years {years[0]}-{years[-1]}. "
            "Statewide and for all 159 counties, plus statewide breakdowns by "
            "race, ethnicity, age band and insurance type. A child is up to "
            "date when every dose was correctly given by 36 months of age. "
            "County figures cover only children with a Georgia address in the "
            "registry, about half of them."
        ),
        title="Child Immunization Coverage (19-35 Months)",
        summary=(
            "Share of Georgia children aged 19-35 months up to date on each "
            "vaccine and the 7-vaccine series, by county and statewide group."
        ),
        columns=COLUMNS,
        source=(
            "Georgia Department of Public Health, Immunization Program: "
            "Child Immunization Report (children 19-35 months, from the "
            "Georgia Registry of Immunization Transactions and Services, "
            "GRITS), report years 2018-2025, as retrieved 2026-10-24"
        ),
        source_url=LANDING_PAGE,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=limitations_text(checks),
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        non_additive=NON_ADDITIVE,
        year_meaning=YEAR_MEANING,
        # DPH suppresses nothing: no NULL stands for a withheld value.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "childhood vaccines",
                "baby shots",
                "toddler vaccination",
                "MMR vaccine",
                "DTaP vaccine",
                "chickenpox vaccine",
                "vaccines by insurance",
                "uninsured kids vaccines",
                "GRITS registry",
            ],
            "es": [
                "vacunas infantiles",
                "vacunas de bebés",
                "vacunación infantil",
                "vacuna triple viral",
                "vacuna DTaP",
                "vacuna de la varicela",
                "vacunas por seguro",
                "registro GRITS",
                "asegurados y sin seguro",
                "vacunas de niños",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    states: list[pl.DataFrame] = []
    counties: list[pl.DataFrame] = []
    checks: dict[int, dict] = {}
    for year, path in _expected_files():
        state, county, checks[year] = read_year(path, year, manifest)
        states.append(state)
        counties.append(county)
    # The same 159 county names in every report (structure doc).
    name_sets = {tuple(sorted(df["county_name"].unique())) for df in counties}
    if len(name_sets) != 1 or len(next(iter(name_sets))) != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"County name sets differ across reports: {len(name_sets)}")

    combined = build_gold(states, counties, manifest)
    # No §4b mask: nothing in the source is impossible on its scale (module
    # docstring); the strict casts and cross-checks stop the run otherwise.

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "vaccine", KEY_METRIC])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(sorted(combined["year"].unique().to_list()), checks)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
