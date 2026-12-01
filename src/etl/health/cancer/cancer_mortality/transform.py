"""Transform State Cancer Profiles' county death-rate exports into cancer_mortality.

Cancer death rates for Georgia and its 159 counties, pooled over 2020-2024:
NCI's age-adjusted death rate per 100,000 (2000 U.S. standard population)
with its 95% confidence interval and the average number of deaths per year,
by cancer site (all sites and 21 named sites, including two childhood
groups), race/ethnicity and sex.

Bronze: ``data/bronze/health/cancer/cancer_mortality/death_c{site}_r{race}
_s{sex}_a{age}.csv``, 336 State Cancer Profiles "Death Rate Report for
Georgia by County" CSV exports, one per form-valid site x race x sex
combination (structure doc + catalog entry B2 of
``docs/health-data-sources.md``). The expected file set is pinned to the
downloader's own ``combos("death")``; a missing or an extra file stops the
run. Each export is read by the shared ``src/etl/health/cancer/_scp.py``
(written with this transform, generic for the incidence exports too): title
lines, the ``County,FIPS`` header, the 161 data rows up to the first blank
line, cells stripped of spaces.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a death with cancer as the underlying cause. The
key metric is the age-adjusted death rate; its 95% confidence bounds are the
same rate's interval (criterion 4, a same-event statistic); the average
annual death count is the deaths the rate is built on (criterion 2 in
substance, but see the key-metric note). Cancer site, race/ethnicity and sex
are breakdown axes of the same deaths, not families.

Key metric (§4c): ``age_adjusted_death_rate_per_100k``
(``rate_per_population``). Per the health domain's decision (``src/etl/
health/CLAUDE.md``, "Age-adjusted key metrics have no ``metric_component``",
Shane 2026-10-27) the age-adjusted rate carries no ``metric_component``: the
deaths and the population compose a crude rate, not the age-adjusted one, and
NCI publishes no population. ``avg_annual_deaths`` sits beside it as a plain
``count``. No ``pooled_rates`` (no denominator is published).

Design decisions (judgment items; the run report lists them):

1. **One pooled window, ``year`` = 2024.** State Cancer Profiles serves only
   its latest county window (``year=0`` in the request), 2020-2024 in this
   pull; the title line's window is checked on every file (anything else
   stops the run). ``year`` is the window's end year (the convention the
   sibling ``cancer_incidence`` uses for its 2019-2023 window), named by
   ``year_meaning``; ``limitations`` says it is one pooled period, not an
   annual series, and that later releases' windows share four of its five
   years. The contract ``year_window`` (``YEAR_WINDOW``: 5 years, one
   window, so not overlapping) is the machine-readable form: MCP and Data
   Talk name the window, offer no trend, and answer a year inside it with
   the window, in health wording, never ACS survey wording (health
   CLAUDE.md "Year semantics"). The ``year`` description matches
   cancer_incidence's.
2. **Race on ``demographic``.** The form's race codes are mutually exclusive
   groups (non-Hispanic White, Black, American Indian/Alaska Native and
   Asian/Pacific Islander, plus Hispanic of any race) and ``00`` every race,
   the platform convention (health CLAUDE.md "Demographics"), so they map to
   the shared ``demographic`` FK through ``_scp.RACES`` (the census
   convention: a pinned code -> canonical key table, each key checked against
   ``CANONICAL_DEMOGRAPHICS``; the shared ``DEMOGRAPHIC_ALIASES`` carry none
   of these labels). Asian/Pacific Islander is the combined bucket ->
   ``asian_pacific_islander`` (§5b), never split. Statewide, the five groups'
   counts never exceed the all-races count (all sites, both sexes: 18,337 of
   18,342 deaths a year; the gap is unknown Hispanic origin and rounding), the
   evidence that they do not overlap; a quality check keeps it. No
   ``race_unknown`` residual: it would need suppressed cells, and rates do
   not subtract (health CLAUDE.md, "never undo a publisher's suppression").
3. **Sex on a ``sex`` categorical** (``all`` / ``male`` / ``female``, ``all``
   the total), because it is crossed with race in every file and the
   ``demographic`` FK carries one category per row (the SAHIE ``uninsured``
   precedent). The sex-specific sites (female: ``breast_female``, ``cervix``,
   ``uterus``, ``ovary``; male: ``prostate``) exist only for their own sex
   and have no ``sex='all'`` row; they are never relabelled ``all``. A
   ``dependent_filters`` pair (primary ``sex``, dependent ``cancer_site``)
   tells Data Talk's executor to re-pin ``sex`` to the site's own sex when one
   of them is asked for (``src/mcp/hierarchy.py``), and MCP explains an empty
   result the same way; the Data Explorer, which pins ``sex='all'`` by
   default, shows nothing for them until the visitor picks the sex (a
   judgment item).
4. **``cancer_site``**: the form's 22 mortality sites, snake_case
   (``_scp.SITES``, shared with ``cancer_incidence``), ``all`` (code 001) the
   total. ``non_additive`` for ``avg_annual_deaths``: the named sites are a
   selection (they do not cover every cancer), the two childhood groups hold
   deaths also counted under the named sites (leukemia, brain), and
   ``childhood_under_20`` contains ``childhood_under_15``. The childhood
   groups are rates per 100,000 children under 15 / under 20 (their only age
   codes, 016 / 015), said in the column description and ``limitations``.
5. **Suppression inherited.** NCI withholds the rate, its CI, the rank and
   the trend (``*``) and shows the count as ``3 or fewer`` wherever fewer
   than 16 deaths were recorded in the area, sex and race group over the
   window. Those cells are NULL with a ``null_meaning``, never estimated,
   never backed out of a total; the rows stay (a suppressed row says the
   group is small, which is information). Every file checks that the four
   metrics are withheld together (a quality check keeps it on gold). No
   published value is 0 (a published count is at least 3), so
   ``zero_is_real`` stays true: a 0 would be a real published value, never
   a withheld cell.
6. **Not served.** The recent 5-year trend (AAPC, its CI and the
   rising/stable/falling label): it is a statistic of the same deaths, so §2a
   would allow it (criterion 4), but (a) no contract unit fits a signed
   annual percent change (``ratio`` / ``count`` derive a ``>= 0`` check;
   ``signed_rate_per_population`` means per-N residents and would send it to
   the rate advisories and Data Talk's rate models; a unit-less metric is for
   unclassifiable columns), (b) it is the slope of annual rates over the
   joinpoint model's recent years, a different period from the pooled rate
   ("may differ for selected counties", NCI footnote), and (c) it has its own
   suppression regime (the coverage test: withheld on more Georgia rows than
   the rate, counted on the manifest as ``trend_withheld_where_rate_published``),
   so it stays in bronze; a signed-percent unit or a trend topic can bring it
   back. Kept out by Shane's decision 10 (2026-10-29): NCI's trend is served
   only where the platform has no yearly series (``cancer_incidence``), and
   ``limitations`` points to ``health/oasis/deaths_by_cause_detailed`` for
   cancer death trends (annual county deaths and age-adjusted rates for all
   cancers and 17 of the 21 sites here; :data:`OASIS_CAUSE_OF_SITE`, checked
   each run against that topic's contract by :func:`check_oasis_trend_pointer`).
   The direction label only restates the AAPC interval's sign. The
   CI*Rank columns (a derived ordering; the Georgia row's is a rank among
   states). The Healthy People 2030 flag: a comparison of the rate with a
   national target, published for 5 of 22 sites and derivable from the
   published rate (Yes exactly where the rate is below the objective; the
   few rows whose published rate equals the objective go either way, decided
   by NCI's unrounded rate; counts on the manifest), so the five objectives
   are stated in the key metric's description instead. The 2023 rural-urban
   class (a county attribute, not a fact). The US row (``00000``): no
   geography key for the nation; dropped and recorded as a filtered row.

Reading: ``read_bronze_file`` cannot skip a report's title lines or stop at
its footnotes, so the shared ``_scp.read_report`` parses each export (UTF-8,
the ``csv`` module, cells stripped) and ``ScpReport.to_frame`` returns the
same read-loss dict (raw = non-blank lines in the data block, parsed = CSV
records), recorded per file with ``record_read_loss``: the DPH immunization
pattern. Every cell stays a string until ``_scp.parse_number`` turns its
column's own marker into NULL and casts the rest strictly (the EPA / PEP /
DPH pattern): a cell that is neither a number nor the expected marker stops
the run instead of becoming a silent NULL.

Bronze row accounting: each file has 161 data rows (Georgia, the US, 159
counties); gold keeps 160 (the US row is ``record_filtered``,
``us_comparator_row_no_georgia_geography``), so bronze = gold + filtered.

Checks per file (hard failures): the file set, the report title, the window
2020-2024, the site label, the race/sex/age subtitle and the sort line against
the file-name codes; the 15 header cells by position (the 4th by pattern, its
objective pinned per site); 161 rows; row order Georgia, United States, then
159 distinct counties equal to the counties dimension, each named "<dimension
name> County"; every metric cell a number or its column's marker (strict
casts); rate, CI and count withheld together; the Healthy People flag ``*``
exactly where the rate is withheld and ``***`` exactly for sites with no
objective.

Dedup tie-break: a documented no-op. Every file is one site x race x sex and
lists each area once, so every key is built once (the collision guard and the
grain-uniqueness check confirm); ``sort_col`` = the key metric would keep the
published row over a suppressed one if a key ever repeated.

§4b masks: none. Every published rate and bound is positive and inside its
interval, and every count is at least 3; nothing is impossible on its scale.
Extreme-but-conceivable, preserved and documented in the key metric's
description: Charlton County (13049), Black men, all sites, 886.6 per 100,000
(95% CI 134.2-2,406.5, about 4 deaths a year), the highest published rate
(the next is 528.5): age adjustment of a very small group can give a large,
very uncertain rate, which NCI publishes with its interval.
``check_documented_extreme`` stops the run if it moves.

Quality checks authored (§15b): the rate inside its 95% CI; rate, CI and
count withheld together; published counts at least 3 and rates above 0; the
sex-specific sites carrying only their own sex; the full grid (336 rows per
geography, 160 geographies); counties within the state (a published county
implies a published state row, and the published county counts add to no
more than the state count, within rounding); the race groups within the
all-races count and male + female = both sexes (within rounding); every named
site, and childhood under 15, within all sites / childhood under 20 (within
rounding); year >= 2000; tract_geoid always NULL.

Usage:
    uv run python -m src.etl.health.cancer.cancer_mortality.transform
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from pathlib import Path

import polars as pl
import yaml

from src.etl.health.cancer._scp import (
    AGE_TITLE_SUFFIX,
    COUNT_SUPPRESSED,
    FEMALE_ONLY_SITES,
    MALE_ONLY_SITES,
    NO_OBJECTIVE,
    NOT_APPLICABLE,
    RACE_TITLE_LABELS,
    RACES,
    REPORT_TITLE,
    SEX_TITLE_LABELS,
    SEXES,
    SITE_AGE,
    SITE_FORM_LABELS,
    SITES,
    SUPPRESSED,
    header_mismatches,
    marker_counts,
    parse_number,
    read_report,
)
from src.etl.health.cancer.download import DEATH_PAGE, combos, file_name
from src.utils.demographics import CANONICAL_DEMOGRAPHICS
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

TOPIC = "cancer_mortality"
BRONZE_DIR = Path("data/bronze/health/cancer/cancer_mortality")
GOLD_DIR = Path("data/gold/health/cancer_mortality")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")

KIND = "death"
ERA = "scp_death_report"  # one export layout in every file
# The only window State Cancer Profiles serves for counties in this pull; a
# re-pull with a new window must update this pin and the dated prose.
EXPECTED_WINDOW = (2020, 2024)
YEAR = EXPECTED_WINDOW[1]  # window end year labels the pooled period
# The contract year_window: every figure pools the window's five years.
YEAR_WINDOW = {"years": EXPECTED_WINDOW[1] - EXPECTED_WINDOW[0] + 1}
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)

STATE_FIPS = "13000"
US_FIPS = "00000"
STATE_NAME = "Georgia"
US_NAME = "United States"
NUM_GEORGIA_COUNTIES = 159
DATA_ROWS = NUM_GEORGIA_COUNTIES + 2  # Georgia, United States, 159 counties
SORT_LINE = "Sorted by Rate"
US_ROW_REASON = "us_comparator_row_no_georgia_geography"

# =============================================================================
# 2. Source layout (pinned by position; see _scp.header_mismatches)
# =============================================================================

# (source name used in this transform, pinned header cell). The 4th header
# embeds the site's Healthy People 2030 objective ("of 25.1?", "of ***?").
_OBJECTIVE_HEADER = re.compile(
    r"Met Healthy People Objective of (?P<objective>\d+\.\d|\*\*\*)\?"
)
SOURCE_COLUMNS: list[tuple[str, str | re.Pattern[str]]] = [
    ("area_name", "County"),
    ("fips", "FIPS"),
    ("rural_urban", "2023 Rural-Urban Continuum Codes([rural urban note])"),
    ("met_objective", _OBJECTIVE_HEADER),
    ("rate", "Age-Adjusted Death Rate([rate note]) - deaths per 100,000"),
    ("rate_ci_lower", "Lower CI (Rate)"),
    ("rate_ci_upper", "Upper CI (Rate)"),
    ("ci_rank", "CI*Rank([rank note])"),
    ("ci_rank_lower", "Lower CI (CI*Rank)"),
    ("ci_rank_upper", "Upper CI (CI*Rank)"),
    ("avg_annual_count", "Average Annual Count"),
    ("recent_trend", "Recent Trend"),
    ("trend_aapc", "Recent 5-Year Trend ([trend note]) in Death Rates"),
    ("trend_aapc_ci_lower", "Lower 95% Confidence Interval"),
    ("trend_aapc_ci_upper", "Upper 95% Confidence Interval"),
]
SOURCE_NAMES = [name for name, _ in SOURCE_COLUMNS]
SOURCE_HEADER = [pin for _, pin in SOURCE_COLUMNS]
RATE_CELLS = ["rate", "rate_ci_lower", "rate_ci_upper"]
TREND_CELLS = [
    "recent_trend",
    "trend_aapc",
    "trend_aapc_ci_lower",
    "trend_aapc_ci_upper",
]
NOT_SERVED = [
    "rural_urban",
    "met_objective",
    "ci_rank",
    "ci_rank_lower",
    "ci_rank_upper",
    *TREND_CELLS,
]

# Healthy People 2030 objectives (deaths per 100,000) in the 4th header, per
# site; every other site's header reads "***". Pinned so the key metric's
# description, which states them, cannot go stale silently.
HP_OBJECTIVES: dict[str, str] = {
    "001": "122.7",
    "047": "25.1",
    "055": "15.3",
    "066": "16.9",
    "020": "8.9",
}

# The title line's site label: the form's label, except female breast, whose
# mortality title reads "Breast" (the form lists "Breast (Female)").
TITLE_SITE_LABELS: dict[str, str] = {**SITE_FORM_LABELS, "055": "Breast"}

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_METRIC = "age_adjusted_death_rate_per_100k"
CI_LOWER = f"{KEY_METRIC}_ci_lower"
CI_UPPER = f"{KEY_METRIC}_ci_upper"
COUNT = "avg_annual_deaths"
METRIC_COLUMNS = [KEY_METRIC, CI_LOWER, CI_UPPER, COUNT]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "demographic",
    "sex",
    "cancer_site",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    "sex": pl.Utf8,
    "cancer_site": pl.Utf8,
    KEY_METRIC: pl.Float64,
    CI_LOWER: pl.Float64,
    CI_UPPER: pl.Float64,
    COUNT: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = [
    "year",
    "county_fips",
    "tract_geoid",
    "demographic",
    "sex",
    "cancer_site",
]
DEDUP_KEYS = {
    "state": ["year", "demographic", "sex", "cancer_site"],
    "county": ["year", "county_fips", "demographic", "sex", "cancer_site"],
}

# Codes -> gold values (shared with cancer_incidence through _scp). Mortality
# has no in-situ breast site (400).
SITE_MAP = {code: SITES[code] for code in SITE_FORM_LABELS if code != "400"}
TOTAL = "all"
FEMALE_SITES = sorted(SITES[c] for c in FEMALE_ONLY_SITES if c in SITE_MAP)
MALE_SITES = sorted(SITES[c] for c in MALE_ONLY_SITES if c in SITE_MAP)
CHILDHOOD_UNDER_15 = SITES["516"]
CHILDHOOD_UNDER_20 = SITES["515"]
SITE_VALUES = [TOTAL, *sorted(v for v in SITE_MAP.values() if v != TOTAL)]
RACE_VALUES = [
    "all",
    "white",
    "black",
    "hispanic",
    "asian_pacific_islander",
    "native_american",
]
SEX_VALUES = ["all", "male", "female"]  # enum order: 'all' first (hierarchy carriers)
# Plain-language group names for generated prose.
RACE_PROSE = {
    "all": "all",
    "white": "non-Hispanic white",
    "black": "non-Hispanic Black",
    "hispanic": "Hispanic",
    "asian_pacific_islander": "non-Hispanic Asian/Pacific Islander",
    "native_american": "non-Hispanic American Indian/Alaska Native",
}

_NON_CANONICAL = set(RACES.values()) - set(CANONICAL_DEMOGRAPHICS)
if _NON_CANONICAL or set(RACES.values()) != set(RACE_VALUES):
    raise ValueError(f"_scp.RACES keys not canonical / not pinned: {_NON_CANONICAL}")

EXPECTED_ROWS_PER_GEOGRAPHY = len(combos(KIND))  # 336 site x race x sex files
NUM_GEOGRAPHIES = NUM_GEORGIA_COUNTIES + 1  # + the statewide row

# Rounding tolerances for checks on avg_annual_deaths (each published average
# is rounded to a whole death: at most 0.5 off per term).
ROUNDING = 0.5

# =============================================================================
# 4. Quality checks (§15b)
# =============================================================================

_GEO_GROUP = "year, county_fips"
_ALL_PUBLISHED = " AND ".join(f"{c} IS NOT NULL" for c in METRIC_COLUMNS)
_ALL_WITHHELD = " AND ".join(f"{c} IS NULL" for c in METRIC_COLUMNS)
_SITE_LIST = ", ".join(f"'{s}'" for s in FEMALE_SITES)


def _pivot_count(column: str, value: str) -> str:
    return f"MAX(CASE WHEN {column} = '{value}' THEN {COUNT} END)"


def _published_part_implies_published_whole(
    group_cols: str, part_filter: str, whole_filter: str
) -> str:
    """SQL counting groups where a part row is published, the whole row exists
    and the whole is withheld (NCI suppresses under 16 deaths, and a whole has
    at least as many deaths as any of its parts)."""
    return (
        f"SELECT COUNT(*) FROM (SELECT {group_cols},"
        f" COUNT(*) FILTER (WHERE {whole_filter}) AS has_whole,"
        f" COUNT(*) FILTER (WHERE {whole_filter} AND {COUNT} IS NOT NULL) AS whole_pub,"
        f" COUNT(*) FILTER (WHERE {part_filter} AND {COUNT} IS NOT NULL) AS part_pub"
        f" FROM {{object}} GROUP BY {group_cols})"
        " WHERE part_pub > 0 AND has_whole > 0 AND whole_pub = 0"
    )


QUALITY_CHECKS = [
    {
        "name": "rate_inside_its_confidence_interval",
        "description": (
            f"{CI_LOWER} <= {KEY_METRIC} <= {CI_UPPER} wherever the rate is "
            "published: NCI's 95% interval brackets its rate (both rounded to "
            "0.1, so equality is allowed)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {_ALL_PUBLISHED}"
            f" AND ({CI_LOWER} > {KEY_METRIC} OR {KEY_METRIC} > {CI_UPPER})"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_interval_and_count_withheld_together",
        "description": (
            "NCI's suppression (fewer than 16 deaths over the window in the "
            "area, sex and race group) withholds the rate, both bounds and "
            "the count together: on every row the four metrics are all "
            "published or all NULL."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE NOT (({_ALL_PUBLISHED})"
            f" OR ({_ALL_WITHHELD}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_count_at_least_3_and_rate_positive",
        "description": (
            f"A published {COUNT} is at least 3 (16 or more deaths over five "
            f"years, averaged and rounded) and a published {KEY_METRIC} is "
            "above 0: the source shows no zeros."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({COUNT} IS NOT NULL AND "
            f"{COUNT} < 3) OR ({KEY_METRIC} IS NOT NULL AND {KEY_METRIC} <= 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "sex_specific_sites_carry_their_own_sex",
        "description": (
            f"The female-only sites ({', '.join(FEMALE_SITES)}) have rows only "
            f"for sex 'female' and {', '.join(MALE_SITES)} only for 'male' "
            "(State Cancer Profiles publishes them for that sex only; no 'all' "
            "row)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE (cancer_site IN ({_SITE_LIST})"
            " AND sex <> 'female') OR (cancer_site IN ("
            + ", ".join(f"'{s}'" for s in MALE_SITES)
            + ") AND sex <> 'male')"
        ),
        "mustBe": 0,
    },
    {
        "name": "full_grid_per_geography",
        "description": (
            f"Every geography (the statewide row and each of the "
            f"{NUM_GEORGIA_COUNTIES} counties) has one row per form-valid "
            f"site x race x sex combination ({EXPECTED_ROWS_PER_GEOGRAPHY}), "
            "suppressed or not, in every year."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, COUNT(*) AS n"
            f" FROM {{object}} GROUP BY {_GEO_GROUP})"
            f" WHERE n <> {EXPECTED_ROWS_PER_GEOGRAPHY}"
        ),
        "mustBe": 0,
    },
    {
        "name": "every_county_and_the_state_each_year",
        "description": (
            f"{NUM_GEOGRAPHIES} geographies a year: the statewide row (NULL "
            f"county_fips) and all {NUM_GEORGIA_COUNTIES} counties."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT county_fips) AS c,"
            " COUNT(*) FILTER (WHERE county_fips IS NULL) AS s FROM {object}"
            f" GROUP BY year) WHERE c <> {NUM_GEORGIA_COUNTIES}"
            f" OR s <> {EXPECTED_ROWS_PER_GEOGRAPHY}"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_county_implies_published_state",
        "description": (
            "A county whose deaths in a group are published (16 or more) "
            "lies inside Georgia, whose deaths in the same group are at least "
            "as many, so the statewide row of that year, race, sex and site is "
            "published too."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, demographic, sex, cancer_site,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {COUNT} END) AS state_n,"
            f" COUNT(*) FILTER (WHERE county_fips IS NOT NULL AND {COUNT} IS NOT"
            " NULL) AS pub FROM {object}"
            " GROUP BY year, demographic, sex, cancer_site)"
            " WHERE pub > 0 AND state_n IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_counties_within_state_count",
        "description": (
            f"The published county {COUNT} values of a year, race, sex and "
            "site add to no more than the statewide value (counties split "
            "Georgia's residents; suppressed counties are left out), within "
            f"rounding ({ROUNDING} per published figure)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, demographic, sex, cancer_site,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {COUNT} END) AS state_n,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {COUNT} END) AS county_sum,"
            f" COUNT(*) FILTER (WHERE county_fips IS NOT NULL AND {COUNT} IS NOT"
            " NULL) AS pub FROM {object}"
            " GROUP BY year, demographic, sex, cancer_site)"
            f" WHERE state_n IS NOT NULL AND county_sum > state_n + {ROUNDING}"
            " * (pub + 1)"
        ),
        "mustBe": 0,
    },
    {
        "name": "race_groups_within_all_races_count",
        "description": (
            "The race groups do not overlap (non-Hispanic white, black, "
            "native_american and asian_pacific_islander, and hispanic of any "
            f"race): their published {COUNT} values add to no more than the "
            "'all' row's (which also counts unknown Hispanic origin), within "
            "rounding."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, sex, cancer_site,"
            f" {_pivot_count('demographic', 'all')} AS all_n,"
            f" SUM(CASE WHEN demographic <> 'all' THEN {COUNT} END) AS grp_sum,"
            f" COUNT(*) FILTER (WHERE demographic <> 'all' AND {COUNT} IS NOT"
            " NULL) AS pub FROM {object}"
            " GROUP BY year, county_fips, sex, cancer_site)"
            f" WHERE all_n IS NOT NULL AND grp_sum > all_n + {ROUNDING} * (pub + 1)"
        ),
        "mustBe": 0,
    },
    {
        "name": "male_plus_female_equals_both_sexes",
        "description": (
            f"Where all three are published, male + female {COUNT} equals the "
            "'all' (both sexes) value within rounding (at most 1)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic,"
            f" cancer_site, {_pivot_count('sex', 'all')} AS a,"
            f" {_pivot_count('sex', 'male')} AS m,"
            f" {_pivot_count('sex', 'female')} AS f FROM {{object}}"
            " GROUP BY year, county_fips, demographic, cancer_site)"
            " WHERE a IS NOT NULL AND m IS NOT NULL AND f IS NOT NULL"
            " AND ABS(a - m - f) > 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "named_sites_within_all_sites",
        "description": (
            f"No site's published {COUNT} exceeds the all-sites value of the "
            "same geography, year, race and sex (all sites contains every "
            "cancer death), within rounding (1)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, sex,"
            f" {_pivot_count('cancer_site', TOTAL)} AS all_n,"
            f" MAX(CASE WHEN cancer_site <> '{TOTAL}' THEN {COUNT} END) AS site_max"
            " FROM {object} GROUP BY year, county_fips, demographic, sex)"
            " WHERE all_n IS NOT NULL AND site_max > all_n + 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "childhood_under_15_within_under_20",
        "description": (
            f"{CHILDHOOD_UNDER_15} deaths are a subset of {CHILDHOOD_UNDER_20} "
            f"deaths: its published {COUNT} is not above the under-20 value, "
            "within rounding (1)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, sex,"
            f" {_pivot_count('cancer_site', CHILDHOOD_UNDER_15)} AS u15,"
            f" {_pivot_count('cancer_site', CHILDHOOD_UNDER_20)} AS u20"
            " FROM {object} GROUP BY year, county_fips, demographic, sex)"
            " WHERE u15 IS NOT NULL AND u20 IS NOT NULL AND u15 > u20 + 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_sex_implies_published_both_sexes",
        "description": (
            "Male or female deaths published (16 or more) means the both-sexes "
            "row of the same geography, year, race and site, which counts at "
            "least as many, is published too (where it exists: the "
            "sex-specific sites have none)."
        ),
        "dimension": "consistency",
        "query": _published_part_implies_published_whole(
            "year, county_fips, demographic, cancer_site", "sex <> 'all'", "sex = 'all'"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_race_group_implies_published_all_races",
        "description": (
            "A race group's deaths published (16 or more) means the all-races "
            "row of the same geography, year, sex and site, which counts at "
            "least as many, is published too."
        ),
        "dimension": "consistency",
        "query": _published_part_implies_published_whole(
            "year, county_fips, sex, cancer_site",
            "demographic <> 'all'",
            "demographic = 'all'",
        ),
        "mustBe": 0,
    },
    {
        "name": "published_site_implies_published_parent_site",
        "description": (
            "A named or childhood site's deaths published (16 or more) means "
            f"the '{TOTAL}' sites row of the same geography, year, race and sex "
            f"is published too, and a published {CHILDHOOD_UNDER_15} means a "
            f"published {CHILDHOOD_UNDER_20} (each whole counts at least as "
            "many deaths as its part)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT ("
            + _published_part_implies_published_whole(
                "year, county_fips, demographic, sex",
                f"cancer_site <> '{TOTAL}'",
                f"cancer_site = '{TOTAL}'",
            )
            + ") + ("
            + _published_part_implies_published_whole(
                "year, county_fips, demographic, sex",
                f"cancer_site = '{CHILDHOOD_UNDER_15}'",
                f"cancer_site = '{CHILDHOOD_UNDER_20}'",
            )
            + ")"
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
            "Structural fact: State Cancer Profiles publishes state and "
            "county rows only, so tract_geoid is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

# =============================================================================
# 5. Contract prose
# =============================================================================

WINDOW_TEXT = f"{EXPECTED_WINDOW[0]}-{EXPECTED_WINDOW[1]}"
NEXT_WINDOW_TEXT = f"{EXPECTED_WINDOW[0] + 1}-{EXPECTED_WINDOW[1] + 1}"

# Decision 10 (Shane, 2026-10-29): no NCI trend here; limitations points to
# OASIS's annual cancer deaths instead. cancer_site -> that topic's cause, for
# every site it has; the sites it lacks are named in the sentence.
# check_oasis_trend_pointer reads its contract each run and stops if a cause
# or the year span no longer fits the sentence.
OASIS_TREND_TOPIC = "health/oasis/deaths_by_cause_detailed"
OASIS_TREND_CONTRACT = Path("contracts/health/deaths_by_cause_detailed.odcs.yaml")
OASIS_TREND_YEARS = (2000, 2025)
OASIS_CAUSE_OF_SITE = {
    TOTAL: "cancers",
    "bladder": "bladder_cancer",
    "brain_and_other_nervous_system": "brain_cancer",
    "breast_female": "breast_cancer",
    "cervix": "cervical_cancer",
    "colon_and_rectum": "colorectal_cancer",
    "esophagus": "esophageal_cancer",
    "kidney_and_renal_pelvis": "kidney_cancer",
    "leukemia": "leukemia",
    "liver_and_bile_duct": "liver_cancer",
    "lung_and_bronchus": "lung_cancer",
    "melanoma_of_the_skin": "melanoma",
    "oral_cavity_and_pharynx": "oral_cancer",
    "ovary": "ovarian_cancer",
    "pancreas": "pancreatic_cancer",
    "prostate": "prostate_cancer",
    "stomach": "stomach_cancer",
    "uterus": "uterine_cancer",
}
OASIS_MISSING_SITES = [s for s in SITE_VALUES if s not in OASIS_CAUSE_OF_SITE]
OASIS_TREND_SENTENCE = (
    f"For trends use {OASIS_TREND_TOPIC} (Georgia DPH OASIS): annual county "
    f"deaths and age-adjusted death rates for {OASIS_TREND_YEARS[0]}-"
    f"{OASIS_TREND_YEARS[1]}, for all cancers and {len(OASIS_CAUSE_OF_SITE) - 1} "
    f"of the {len(SITE_VALUES) - 1} sites here (not "
    + ", ".join(OASIS_MISSING_SITES[:-1])
    + f" or {OASIS_MISSING_SITES[-1]})."
)


def check_oasis_trend_pointer(manifest: TransformManifest) -> None:
    """The trend sentence still fits ``deaths_by_cause_detailed``'s contract:
    every mapped cause is in its ``cause`` enum with rows in every year of
    :data:`OASIS_TREND_YEARS` (its ``value_coverage``). Stops the run
    otherwise: re-check the sentence."""
    contract = yaml.safe_load(OASIS_TREND_CONTRACT.read_text())
    cause = next(c for c in contract["schema"][0]["properties"] if c["name"] == "cause")
    coverage = next(
        p["value"]
        for p in cause.get("customProperties", [])
        if p["property"] == "value_coverage"
    )
    spans = {
        v["value"]: (v["first_year"], v["last_year"], v.get("missing_years"))
        for v in coverage
    }
    want = (*OASIS_TREND_YEARS, None)
    off = {
        site: spans.get(c)
        for site, c in OASIS_CAUSE_OF_SITE.items()
        if spans.get(c) != want
    }
    manifest.add_note(
        "oasis_trend_pointer",
        {
            "topic": OASIS_TREND_TOPIC,
            "years": list(OASIS_TREND_YEARS),
            "cause_of_site": OASIS_CAUSE_OF_SITE,
            "sites_without_a_cause": OASIS_MISSING_SITES,
            "causes_not_fitting": off,
        },
    )
    if off or len(OASIS_MISSING_SITES) != 4:
        raise ValueError(
            f"{OASIS_TREND_TOPIC} no longer fits the trend sentence: {off}, "
            f"missing sites {OASIS_MISSING_SITES}"
        )


YEAR_MEANING = (
    f"year is the last year of State Cancer Profiles' pooled window: {YEAR} = "
    f"all cancer deaths of Georgia residents in {WINDOW_TEXT} together. Each "
    "rate is the age-adjusted death rate over those five years and "
    "avg_annual_deaths the average deaths per year over them, so no figure is "
    f"for {YEAR} alone. A later release ({NEXT_WINDOW_TEXT}) would share four "
    "of these five years."
)

_SUPPRESSED_NULL = (
    "Suppressed by NCI (State Cancer Profiles shows '*'): fewer than 16 deaths "
    f"were recorded over {WINDOW_TEXT} in this area, sex and race group. Never "
    "a zero, and never estimated or filled in here."
)

# Extreme-but-conceivable (§4b): preserved as published and documented; the
# run stops if the highest published rate moves (check_documented_extreme).
EXTREME_RATE = {
    "county_fips": "13049",
    "demographic": "black",
    "sex": "male",
    "cancer_site": TOTAL,
    KEY_METRIC: 886.6,
    CI_LOWER: 134.2,
    CI_UPPER: 2406.5,
    COUNT: 4,
}
EXTREME_RATE_NOTE = (
    " Small groups can show very high, very uncertain rates: the highest, "
    f"{EXTREME_RATE[KEY_METRIC]} (95%% CI {EXTREME_RATE[CI_LOWER]}-"
    f"{EXTREME_RATE[CI_UPPER]:,}), is Black men in Charlton County, all sites, "
    f"about {EXTREME_RATE[COUNT]} deaths a year, preserved as NCI publishes it; "
    "read such rates with their intervals."
)

_HP_TEXT = (
    "Healthy People 2030 objectives, not served as a column: all sites 122.7, "
    "lung_and_bronchus 25.1, breast_female 15.3, prostate 16.9 and "
    "colon_and_rectum 8.9 deaths per 100,000; NCI counts an area as meeting "
    "one when its rate is below it (its objectives are age-adjusted by slightly "
    "different methods)."
)

USAGE = (
    "Star-schema fact table at state and county grain, one pooled window "
    f"({WINDOW_TEXT}, year {YEAR}). Join the counties dimension on county_fips "
    "(NULL on the statewide row); tract_geoid is always NULL. Pin demographic, "
    "sex and cancer_site to 'all' for the overall cancer death rate. For "
    f"{', '.join(FEMALE_SITES)} pin sex='female', for {', '.join(MALE_SITES)} "
    "sex='male': they have no 'all' row. Pick one cancer_site: sites do not "
    "add up (only 'all' covers every cancer death). Age-adjusted rates never "
    "add or average across rows, and no population is published, so a "
    "combined rate for several counties or groups cannot be computed from "
    "this table: use the statewide row for Georgia, and compare places or "
    "groups by their own rates and 95% confidence intervals. "
    "avg_annual_deaths adds across counties or race groups only where none is "
    "NULL (suppressed). Read directly with DuckDB over Parquet."
)


def limitations_text(coverage: dict) -> str:
    """``limitations``, with the measured suppression shares filled in.

    Data Talk grounds on a 500-character prefix: the pooled-window and
    suppression statements come first.
    """
    empty_groups = coverage["race_groups_with_no_county_rate"]
    empty_text = (
        " and every county row for "
        + " and ".join(f"{RACE_PROSE[g]} ({g})" for g in empty_groups)
        + " residents"
        if empty_groups
        else ""
    )
    return (
        "One pooled period, not an annual series: every figure covers Georgia "
        f"residents' cancer deaths in {WINDOW_TEXT} together (year {YEAR} labels "
        "the window; rates and counts are five-year averages). State Cancer "
        "Profiles serves only its latest window, and the next "
        f"({NEXT_WINDOW_TEXT}) shares four of its five years with this one, so "
        "never read two windows as year-to-year change. NCI withholds the "
        "rate, its 95% confidence interval and the count wherever fewer than "
        "16 deaths were recorded over the five years in the area, sex and race "
        "group: NULL here, never estimated or backed out of a total "
        f"({coverage['county_rows_withheld_pct']}%% of county rows{empty_text}). "
        "Deaths come from the National Center for Health Statistics' national "
        "death file (National Vital Statistics System public-use file), by the "
        "decedent's county of residence and underlying cause of death; NCI "
        "computes the rates with SEER*Stat, age-adjusted to the 2000 U.S. "
        "standard population in 20 age groups (under 1, 1-4, 5-9, ..., 85-89, "
        "90 and over), over NCI's modified Census population estimates. They "
        "cover the same deaths as Georgia DPH's OASIS death figures (the "
        "state's own vital records, published as annual counts and rates with "
        "OASIS's own population estimates and cause groupings), so the two do "
        "not match exactly; OASIS gives single years, this table cancer sites "
        "by race and sex in every county. The childhood groups are rates per "
        "100,000 children under 15 (childhood_under_15) or under 20 "
        "(childhood_under_20), not per 100,000 residents of all ages, and "
        "their deaths are also counted under the named sites they belong to "
        f"(a child's leukemia death is in leukemia too). {', '.join(FEMALE_SITES)} "
        f"are published for females only and {', '.join(MALE_SITES)} for males "
        "only, as rates per 100,000 women or men (no sex='all' row). Race "
        "groups: white, black, native_american and asian_pacific_islander (one "
        "combined group) are non-Hispanic; hispanic is any race; 'all' also "
        "counts deaths of unknown Hispanic origin, so the five groups' counts "
        "can add to slightly less than 'all'. avg_annual_deaths is the "
        "five-year total divided by five and rounded: a shown 3 can mean 16 or "
        "more deaths over the five years. Rates are rounded to 0.1 per 100,000. "
        "Not served: NCI's recent 5-year trend (average annual percent change) "
        "and its direction, the CI*Rank ranks, the Healthy People 2030 "
        "objective flag, the county rural-urban class and the national row. "
        f"{OASIS_TREND_SENTENCE} tract_geoid is always NULL."
    )


COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": YEAR,
        "description": (
            f"End year of the pooled five-year window: {YEAR} = deaths in "
            f"{WINDOW_TEXT}. Every figure covers those five years together, "
            f"not {YEAR} alone (see year_meaning)."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code as published (FK to the counties "
            "dimension): the decedent's county of residence. NULL on the "
            "statewide row."
        ),
        "null_meaning": "Statewide row (Georgia as a whole).",
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: State Cancer Profiles publishes state and county "
            "figures only. Kept for the health domain's standard key shape."
        ),
        "null_meaning": "Always NULL (no tract figures in the source).",
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": RACE_VALUES,
        "example": "black",
        "label": "Race/Ethnicity",
        "short_description": (
            "Race/ethnicity: non-Hispanic groups and Hispanic of any race; "
            "'all' is everyone."
        ),
        "description": (
            "Race/ethnicity of the decedent (FK to the demographics "
            "dimension). Mutually exclusive groups: white, black, "
            "native_american (American Indian/Alaska Native) and "
            "asian_pacific_islander (Asian and Pacific Islander combined, as "
            "NCI publishes it; never split) are non-Hispanic; hispanic is "
            "Hispanic of any race. 'all' is every death, including those of "
            "unknown Hispanic origin. Sex is on the sex column."
        ),
    },
    {
        "name": "sex",
        "type": "string",
        "nullable": False,
        "validValues": SEX_VALUES,
        "example": "female",
        "label": "Sex",
        "short_description": (
            "Sex: all, male or female; sex-specific sites have only their own sex."
        ),
        "description": (
            "Sex: 'male', 'female', or 'all' (both sexes). Male + female = "
            "all for the counts, within rounding. The sex-specific sites "
            f"({', '.join(FEMALE_SITES)}: female; {', '.join(MALE_SITES)}: "
            "male) are published for that sex only and have no 'all' row."
        ),
    },
    {
        "name": "cancer_site",
        "type": "string",
        "nullable": False,
        "validValues": SITE_VALUES,
        "example": "lung_and_bronchus",
        "label": "Cancer Site",
        "short_description": (
            "Cancer site of the underlying cause of death; 'all' is every "
            "cancer. Sites overlap - pick one."
        ),
        "description": (
            "Primary cancer site of the underlying cause of death, as State "
            "Cancer Profiles groups it: 'all' (all cancer sites, the total), "
            "bladder, brain_and_other_nervous_system, breast_female, cervix, "
            "colon_and_rectum, esophagus, kidney_and_renal_pelvis, leukemia, "
            "liver_and_bile_duct, lung_and_bronchus, melanoma_of_the_skin, "
            "non_hodgkin_lymphoma, oral_cavity_and_pharynx, ovary, pancreas, "
            "prostate, stomach, thyroid, uterus (corpus and uterus, NOS), and "
            f"two childhood groups, {CHILDHOOD_UNDER_15} and "
            f"{CHILDHOOD_UNDER_20} (all cancer sites among children under 15 / "
            "under 20; their rates are per 100,000 children of those ages, and "
            "the under-20 group contains the under-15 one). The named sites do "
            "not cover every cancer and the childhood groups overlap them, so "
            "sites never add up: only 'all' is the total. "
            f"{', '.join(FEMALE_SITES)} exist for sex 'female' only and "
            f"{', '.join(MALE_SITES)} for 'male' only."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "rate_per_population",
        "key_metric": True,
        "label": "Age-Adjusted Cancer Death Rate (per 100,000)",
        "example": 31.1,
        "null_meaning": _SUPPRESSED_NULL,
        "short_description": (
            f"Cancer deaths per 100,000 residents a year, {WINDOW_TEXT}, "
            "age-adjusted to the 2000 U.S. standard population."
        ),
        "description": (
            "Deaths per 100,000 residents per year with the cancer site as the "
            f"underlying cause, over {WINDOW_TEXT} together, age-adjusted to the "
            "2000 U.S. standard population (20 age groups), as NCI publishes it "
            "(rounded to 0.1). Age adjustment makes places with older or "
            "younger populations comparable; it is not the share of residents "
            "who died. For the sex-specific sites it is per 100,000 women or "
            "men, for the childhood groups per 100,000 children under 15 or "
            "under 20. Rates never add or average across rows (no population "
            f"is published to weight them).{EXTREME_RATE_NOTE} {_HP_TEXT}"
        ),
    },
    {
        "name": CI_LOWER,
        "type": "float64",
        "unit": "rate_per_population",
        "label": "Death Rate 95% CI Lower Bound",
        "example": 30.7,
        "null_meaning": _SUPPRESSED_NULL,
        "description": (
            f"Lower bound of the 95% confidence interval of {KEY_METRIC}, as "
            "NCI publishes it (rounded to 0.1): the range in which the rate "
            "would fall from chance variation in so few deaths. Wide for small "
            "counties and groups; two places whose intervals do not overlap "
            "differ by more than chance."
        ),
    },
    {
        "name": CI_UPPER,
        "type": "float64",
        "unit": "rate_per_population",
        "label": "Death Rate 95% CI Upper Bound",
        "example": 31.6,
        "null_meaning": _SUPPRESSED_NULL,
        "description": (
            f"Upper bound of the 95% confidence interval of {KEY_METRIC}, as "
            "NCI publishes it (rounded to 0.1)."
        ),
    },
    {
        "name": COUNT,
        "type": "int64",
        "unit": "count",
        "label": "Average Annual Deaths",
        "example": 3978,
        "null_meaning": (
            "Suppressed by NCI (State Cancer Profiles shows '3 or fewer'): "
            f"fewer than 16 deaths over {WINDOW_TEXT} in this area, sex and race "
            "group. Never a zero; never backed out of a total."
        ),
        "description": (
            "Average number of deaths per year from the cancer site over "
            f"{WINDOW_TEXT} (the five-year total divided by five, rounded to a "
            "whole number), as NCI publishes it: not a single year's deaths "
            "and not the five-year total. A shown 3 can mean 16 or more deaths "
            "over the five years. The deaths behind the rate, but not its "
            "numerator in the arithmetic sense: the rate is age-adjusted. Adds "
            "across counties or race groups only where none is suppressed; "
            "never across cancer sites."
        ),
    },
]

NON_ADDITIVE = [
    {
        "column": "cancer_site",
        "metrics": [COUNT],
        "reason": (
            "'all' is every cancer death; the named sites are a selection that "
            "does not cover every cancer, the childhood groups "
            f"({CHILDHOOD_UNDER_15}, {CHILDHOOD_UNDER_20}) hold deaths also "
            "counted under the named sites (a child's leukemia death is in "
            f"leukemia too), and {CHILDHOOD_UNDER_20} contains "
            f"{CHILDHOOD_UNDER_15}. A sum across sites is not a total: use "
            "'all'."
        ),
    }
]

DEPENDENT_FILTERS = [
    {
        "primary": "sex",
        "dependent": "cancer_site",
        "note": (
            f"cancer_site {', '.join(FEMALE_SITES)} exist only for sex "
            f"'female' and {', '.join(MALE_SITES)} only for sex 'male' (no "
            "'all' row): set sex to the site's own sex."
        ),
    }
]

# =============================================================================
# 6. Per-file read
# =============================================================================


# Every marker the exports use, counted per source column for the manifest.
_MARKERS = [SUPPRESSED, COUNT_SUPPRESSED, NOT_APPLICABLE, NO_OBJECTIVE]


def _flatten(counts: dict[str, dict[str, int]]) -> Counter:
    return Counter({f"{c} {m}": n for c, ms in counts.items() for m, n in ms.items()})


def _expected_files() -> list[Path]:
    """Pinned file set: the downloader's form-valid combos; any drift stops."""
    expected = {BRONZE_DIR / file_name(KIND, c) for c in combos(KIND)}
    present = set(BRONZE_DIR.glob(f"{KIND}_*.csv"))
    missing = sorted(p.name for p in expected - present)
    extra = sorted(p.name for p in present - expected)
    if missing or extra:
        raise FileNotFoundError(
            f"{BRONZE_DIR}: exports differ from the downloader's combos "
            f"(missing {missing}, unexpected {extra})"
        )
    if YEAR < FIRST_HEALTH_YEAR:
        raise ValueError(f"window ends before {FIRST_HEALTH_YEAR}: {YEAR}")
    return sorted(expected)


def _check_titles(report, name: str) -> str:
    """Pin the title lines against the file-name codes; return the objective."""
    codes = report.codes
    expected_subtitle = (
        f"{RACE_TITLE_LABELS[codes.race]}, {SEX_TITLE_LABELS[codes.sex]}"
        f"{AGE_TITLE_SUFFIX[codes.age]}"
    )
    problems = []
    if codes.kind != KIND:
        problems.append(f"kind {codes.kind}")
    if report.title != REPORT_TITLE[KIND]:
        problems.append(f"title {report.title!r}")
    # The window is the only place the period is stated; anything but the
    # pinned 2020-2024 means a new release, which needs this transform updated.
    if report.window != EXPECTED_WINDOW:
        problems.append(f"window {report.window} != {EXPECTED_WINDOW}")
    if report.site_label != TITLE_SITE_LABELS[codes.site]:
        problems.append(f"site label {report.site_label!r}")
    if report.subtitle != expected_subtitle:
        problems.append(f"subtitle {report.subtitle!r} != {expected_subtitle!r}")
    if codes.age != SITE_AGE.get(codes.site, "001"):
        problems.append(f"age code {codes.age} for site {codes.site}")
    if report.sort_line != SORT_LINE:
        problems.append(f"sort line {report.sort_line!r}")
    mismatches = header_mismatches(report.header, SOURCE_HEADER)
    if mismatches:
        problems.append(f"header cells off their pins {mismatches}")
    if problems:
        raise ValueError(f"{name}: {'; '.join(problems)}")
    objective = _OBJECTIVE_HEADER.fullmatch(report.header[3]).group("objective")
    if objective != HP_OBJECTIVES.get(codes.site, NO_OBJECTIVE):
        raise ValueError(f"{name}: Healthy People objective {objective!r} not pinned")
    return objective


def _check_rows(df: pl.DataFrame, name: str, county_names: pl.DataFrame) -> None:
    """161 rows: Georgia, the US, then the 159 counties of the dimension.

    ``county_names`` is the counties dimension as ``fips`` / ``expected_name``
    ("<dimension name> County"), so a FIPS read from the wrong column or row
    shows up as a name mismatch.
    """
    if df.height != DATA_ROWS:
        raise ValueError(f"{name}: {df.height} data rows, expected {DATA_ROWS}")
    head = df.select("area_name", "fips").head(2).rows()
    if head != [(STATE_NAME, STATE_FIPS), (US_NAME, US_FIPS)]:
        raise ValueError(f"{name}: first rows {head}, expected Georgia then the US")
    counties = df.slice(2).select("fips", "area_name")
    fips = counties["fips"]
    if fips.n_unique() != NUM_GEORGIA_COUNTIES or set(fips) != set(
        county_names["fips"]
    ):
        raise ValueError(f"{name}: county FIPS differ from the counties dimension")
    wrong = counties.join(county_names, on="fips", how="left").filter(
        pl.col("area_name") != pl.col("expected_name")
    )
    if wrong.height:
        raise ValueError(
            f"{name}: county names off the dimension: {wrong.head(5).rows()}"
        )


def _check_markers(df: pl.DataFrame, name: str) -> None:
    """The publisher withholds rate, both CI bounds and the count together."""
    rate_withheld = pl.col("rate") == SUPPRESSED
    bad = df.filter(
        (rate_withheld != (pl.col("rate_ci_lower") == SUPPRESSED))
        | (rate_withheld != (pl.col("rate_ci_upper") == SUPPRESSED))
        | (rate_withheld != (pl.col("avg_annual_count") == COUNT_SUPPRESSED))
        # The flag is '*' exactly where the rate is; '***' only where the
        # site has no objective and the rate is shown.
        | (rate_withheld != (pl.col("met_objective") == SUPPRESSED))
    )
    if bad.height:
        sample = bad.select("fips", *RATE_CELLS, "avg_annual_count", "met_objective")
        raise ValueError(
            f"{name}: {bad.height} rows withhold only some of rate / CI / count "
            f"/ flag: {sample.head(3).rows()}"
        )


def _hp_flag_tally(df: pl.DataFrame, objective: str) -> Counter:
    """How the Healthy People flag relates to the published (rounded) rate.

    The flag is not served; the tally backs the prose that says it is
    derivable from the rate (Yes where the rate is below the objective).
    """
    flag = pl.col("met_objective")
    if objective == NO_OBJECTIVE:
        n = df.filter(~flag.is_in([NO_OBJECTIVE, SUPPRESSED])).height
        return Counter({"no_objective_site_with_flag": n})
    target = float(objective)
    rate = pl.col("rate").cast(pl.Float64)
    word = flag.str.to_lowercase()
    outcome = (
        pl.when(~flag.is_in(["Yes", "No"]))
        .then(pl.lit("unexpected_flag_") + flag)
        .when(rate == target)
        .then(pl.lit("tie_") + word)
        .when((flag == "Yes") == (rate < target))
        .then(word + pl.lit("_agrees_with_rate"))
        .otherwise(word + pl.lit("_disagrees_with_rate"))
    )
    counts = (
        df.filter(pl.col("rate") != SUPPRESSED)
        .select(outcome.alias("outcome"))
        .group_by("outcome")
        .len()
    )
    return Counter(dict(zip(counts["outcome"], counts["len"], strict=True)))


def read_file(
    path: Path,
    manifest: TransformManifest,
    county_names: pl.DataFrame,
    tallies: dict[str, Counter],
) -> pl.DataFrame:
    """Read one export; return its 160 Georgia rows (state + counties), typed.

    Records the file, its read loss and its 161 rows as bronze, and tallies the
    US row it drops (``main`` records it as filtered). Codes come from the file
    name (checked against the titles).
    """
    report = read_report(path)
    objective = _check_titles(report, path.name)
    df, loss = report.to_frame(SOURCE_NAMES)
    manifest.record_read_loss(YEAR, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, YEAR, ERA, df.height, list(report.header))
    manifest.record_bronze(YEAR, df.height)
    _check_rows(df, path.name, county_names)
    _check_markers(df, path.name)

    tallies["markers_all_rows"].update(
        _flatten(marker_counts(df, SOURCE_NAMES[2:], _MARKERS))
    )
    georgia = df.filter(pl.col("fips") != US_FIPS)
    tallies["markers_georgia_rows"].update(
        _flatten(marker_counts(georgia, SOURCE_NAMES[2:], _MARKERS))
    )
    tallies["healthy_people_flag"].update(_hp_flag_tally(georgia, objective))
    tallies["trend"]["trend_withheld_where_rate_published"] += georgia.filter(
        (pl.col("rate") != SUPPRESSED) & (pl.col("trend_aapc") == SUPPRESSED)
    ).height
    tallies["trend"]["trend_published_where_rate_withheld"] += georgia.filter(
        (pl.col("rate") == SUPPRESSED) & (pl.col("trend_aapc") != SUPPRESSED)
    ).height
    # The national comparator row has no Georgia geography key: dropped here,
    # recorded on the manifest once for all files in main().
    tallies["filtered"][US_ROW_REASON] += df.height - georgia.height

    codes = report.codes
    return georgia.select(
        pl.lit(YEAR, dtype=pl.Int32).alias("year"),
        pl.col("fips").alias("county_fips"),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.lit(codes.race).alias("race_code"),
        pl.lit(codes.sex).alias("sex_code"),
        pl.lit(codes.site).alias("site_code"),
        # Markers -> NULL first, then a strict cast: any other text stops.
        parse_number("rate", [SUPPRESSED]).alias(KEY_METRIC),
        parse_number("rate_ci_lower", [SUPPRESSED]).alias(CI_LOWER),
        parse_number("rate_ci_upper", [SUPPRESSED]).alias(CI_UPPER),
        parse_number("avg_annual_count", [COUNT_SUPPRESSED], pl.Int64).alias(COUNT),
        pl.when(pl.col("fips") == STATE_FIPS)
        .then(pl.lit("state"))
        .otherwise(pl.lit("county"))
        .alias("detail_level"),
    )


# =============================================================================
# 7. Gold assembly
# =============================================================================


def map_codes(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """File-name codes -> cancer_site / demographic / sex (shared _scp maps).

    ``replace_strict`` raises on an unmapped code; each recode is recorded on
    the manifest (``map_used`` is the code table, bronze values the codes).
    """
    code_maps = (
        ("site_code", "cancer_site", SITE_MAP),
        ("race_code", "demographic", RACES),
        ("sex_code", "sex", SEXES),
    )
    df = df.with_columns(
        pl.col(code).replace_strict(mapping).alias(gold)
        for code, gold, mapping in code_maps
    )
    for code, gold, mapping in code_maps:
        manifest.record_categorical(
            column=gold, map_dict=mapping, bronze_series=df[code], gold_series=df[gold]
        )
    return df.drop(code for code, _, _ in code_maps)


def build_gold(frames: list[pl.DataFrame], manifest: TransformManifest) -> pl.DataFrame:
    """Concatenate the files' rows, map codes, guard, dedup, null geography."""
    mapped = map_codes(pl.concat(frames), manifest)
    combined = pl.concat(
        harmonize_columns(
            [mapped.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (one file per site x race x sex, each
    # area once); were a key ever repeated, keep the published (higher) rate.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    # State rows carry FIPS 13000 in bronze: NULL county_fips per the domain.
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def note_coverage(df: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Published vs withheld rows, for the limitations prose and the review."""
    county = df.filter(pl.col("detail_level") == "county")
    state = df.filter(pl.col("detail_level") == "state")
    published = county.filter(pl.col(KEY_METRIC).is_not_null()).height
    by_race = (
        county.group_by("demographic")
        .agg(
            pl.col(KEY_METRIC).is_not_null().sum().alias("published"),
            pl.len().alias("rows"),
        )
        .sort("demographic")
    )
    empty = sorted(r["demographic"] for r in by_race.to_dicts() if r["published"] == 0)
    coverage = {
        "county_rows": county.height,
        "county_rows_published": published,
        "county_rows_withheld_pct": round(100 * (1 - published / county.height)),
        "state_rows": state.height,
        "state_rows_withheld": state.filter(pl.col(KEY_METRIC).is_null()).height,
        "county_rows_published_by_race": {
            r["demographic"]: r["published"] for r in by_race.to_dicts()
        },
        "race_groups_with_no_county_rate": empty,
    }
    manifest.add_note("coverage", coverage)
    logger.info(
        f"County rows published: {published:,} of {county.height:,}; state rows "
        f"withheld: {coverage['state_rows_withheld']} of {state.height}"
    )
    return coverage


def check_documented_extreme(df: pl.DataFrame) -> None:
    """Stop if EXTREME_RATE_NOTE no longer describes the highest rate.

    The note in the key metric's description names the highest published
    rate (preserved, §4b extreme-but-conceivable); a new release that moves
    it must update the prose.
    """
    top = df.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    if {k: top[k] for k in EXTREME_RATE} != EXTREME_RATE:
        raise ValueError(
            "EXTREME_RATE is stale: highest published rate is "
            f"{ {k: top[k] for k in EXTREME_RATE} }. Update the note."
        )


# =============================================================================
# 8. Contract
# =============================================================================


def emit_contract(coverage: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Cancer death rates for Georgia and each of its 159 counties, "
            f"pooled over {WINDOW_TEXT}: the age-adjusted death rate per "
            "100,000 residents (2000 U.S. standard population) with its 95% "
            "confidence interval, and the average number of deaths per year, "
            "by cancer site (all cancers, 19 named sites and two childhood "
            "groups), race/ethnicity (non-Hispanic white, black, American "
            "Indian/Alaska Native and Asian/Pacific Islander, and Hispanic) "
            "and sex, from the National Cancer Institute and CDC's State "
            "Cancer Profiles (deaths from the national death file). Small "
            "groups are suppressed by NCI (fewer than 16 deaths over the five "
            "years)."
        ),
        title="Cancer Death Rates",
        summary=(
            f"Age-adjusted cancer death rates per 100,000, {WINDOW_TEXT}, for "
            "Georgia and its counties by cancer site, race/ethnicity and sex."
        ),
        columns=COLUMNS,
        source=(
            "National Cancer Institute and Centers for Disease Control and "
            "Prevention, State Cancer Profiles: Death Rate Report for Georgia "
            "by County (deaths from the CDC National Center for Health "
            "Statistics' National Vital Statistics System; rates calculated by "
            f"NCI with SEER*Stat), {WINDOW_TEXT} pooled, as retrieved 2026-10-24"
        ),
        source_url=DEATH_PAGE,
        update_frequency="annual",
        year_range=(YEAR, YEAR),
        limitations=limitations_text(coverage),
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        non_additive=NON_ADDITIVE,
        dependent_filters=DEPENDENT_FILTERS,
        year_meaning=YEAR_MEANING,
        year_window=YEAR_WINDOW,
        # NCI suppresses small cells ('*', '3 or fewer'): NULL means withheld.
        # It never prints a 0 (a published count is at least 3), so a 0 would
        # be a real published value, never a withheld one.
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "cancer deaths",
                "cancer mortality",
                "dying of cancer",
                "cancer death toll",
                "lung cancer deaths",
                "breast cancer deaths",
                "prostate cancer deaths",
                "colon cancer deaths",
                "cancer fatalities",
            ],
            "es": [
                "muertes por cáncer",
                "mortalidad por cáncer",
                "defunciones por cáncer",
                "muerte por cáncer",
                "morir de cáncer",
                "mortalidad cáncer de pulmón",
                "cáncer de mama mortalidad",
            ],
        },
    )


# =============================================================================
# 9. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    # Bronze names counties "<name> County"; the dimension stores "<name>".
    county_names = pl.read_parquet(COUNTIES_DIM).select(
        pl.col("county_fips").alias("fips"),
        (pl.col("county_name") + pl.lit(" County")).alias("expected_name"),
    )

    tallies: dict[str, Counter] = {
        "markers_all_rows": Counter(),
        "markers_georgia_rows": Counter(),
        "healthy_people_flag": Counter(),
        "trend": Counter(),
        "filtered": Counter(),
    }
    paths = _expected_files()
    frames = [read_file(p, manifest, county_names, tallies) for p in paths]
    us_rows = tallies["filtered"][US_ROW_REASON]
    if us_rows != len(paths):
        raise ValueError(f"{us_rows} US rows dropped from {len(paths)} files")
    # One US comparator row per file, dropped: no Georgia geography key.
    manifest.record_filtered(YEAR, us_rows, US_ROW_REASON)
    logger.info(
        f"Read {len(paths)} exports ({len(paths) * DATA_ROWS:,} rows); dropped "
        f"{us_rows} US comparator rows (e.g. {US_NAME!r}, FIPS {US_FIPS})"
    )
    hp = tallies["healthy_people_flag"]
    if hp["no_objective_site_with_flag"] or any(k.startswith("unexpected") for k in hp):
        raise ValueError(f"Healthy People flag outside Yes/No/*/***: {dict(hp)}")
    manifest.add_note("bronze_marker_cells_all_rows", dict(tallies["markers_all_rows"]))
    manifest.add_note(
        "bronze_marker_cells_georgia_rows", dict(tallies["markers_georgia_rows"])
    )
    manifest.add_note(
        "healthy_people_flag_vs_published_rate",
        {
            **dict(hp),
            "note": (
                "Georgia rows of the 5 sites with an objective. The flag is "
                "not served: Yes exactly where the published rate is below "
                "the objective; rows whose published (rounded) rate equals it "
                "go either way."
            ),
            "objectives": HP_OBJECTIVES,
        },
    )
    manifest.add_note("trend_coverage_georgia_rows", dict(tallies["trend"]))
    manifest.add_note("source_columns_not_served", NOT_SERVED)

    combined = build_gold(frames, manifest)
    # No §4b mask: nothing in the source is impossible on its scale (module
    # docstring); the strict casts and per-file checks stop the run otherwise.
    coverage = note_coverage(combined, manifest)
    check_documented_extreme(combined)
    check_oasis_trend_pointer(manifest)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        combined, required_non_null=["year", "demographic", "sex", "cancer_site"]
    )

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(coverage)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
