"""Transform NCI State Cancer Profiles incidence exports into cancer_incidence.

New invasive cancer cases in Georgia and each of its 159 counties over the
pooled window 2019-2023: the age-adjusted incidence rate per 100,000 with its
95% confidence interval, the average annual case count, and either the recent
5-year trend of the rate (all-stage rows) or the share of cases diagnosed at
late stage (late-stage rows), by cancer site, race/ethnicity, sex and stage.
Georgia's rows are the Georgia Comprehensive Cancer Registry's data (SEER
November 2025 submission) as State Cancer Profiles serves them.

Bronze: ``data/bronze/health/cancer/cancer_incidence/incd_c{site}_r{race}_s
{sex}_a{age}_st{stage}.csv``, 606 report CSVs, one per form-valid site x race x
sex x stage combination (structure doc + catalog entry B2 of
``docs/health-data-sources.md``). The expected file set is pinned to the
downloader's own combination list (``download.combos("incd")``); a missing or
an extra file stops the run.

Reading: each file is a report (title lines, a ``County,FIPS`` header, 161
data rows, footnotes), read by the shared ``src/etl/health/cancer/_scp.py``
(written by the sibling ``cancer_mortality`` transform; used here as is):
``read_report`` -> ``ScpReport.to_frame`` (all-Utf8, columns named by
position, because the incidence header repeats the two CI header names;
read-loss dict recorded per file), ``header_mismatches`` against the pinned
header of each era, ``parse_number`` (listed markers -> NULL, anything else
cast strictly, so a new marker stops the run), ``marker_counts`` (the marker
inventory, recorded on the manifest) and ``strip_footnotes`` (area names, for
the FIPS <-> name check). Every file's title lines are checked against its
name's codes (site label and stage, race/sex/age subtitle, window).

Eras (column signature, ``detect_era_by_columns``): ``all_stages`` (stage
code 999, 14 columns, ending in the recent trend and its CI) and
``late_stage`` (stage 211, 11 columns, ending in Percent of Cases with Late
Stage). The era must agree with the file name's stage code.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC): one event, a new cancer diagnosis.

- The 95% CI bounds of the rate are statistics of the rate itself
  (criterion 4).
- ``avg_annual_cases`` is the count of the same diagnoses (criterion 4; not a
  ``metric_component``, below).
- ``stage`` is a subset hierarchy (criterion 3): late-stage diagnoses are a
  subset of all diagnoses, served as a grain categorical with ``all`` the
  total, not a separate topic (splitting it would force a join for the
  obvious share). ``pct_of_all_stage_cases`` is that share as State Cancer Profiles
  publishes it (late-stage cases / all cases), a same-event subset share
  (criteria 3 and 4), on late-stage rows only.
- The recent trend (Joinpoint AAPC and its 95% CI) is a statistic of the same
  event, the change of this very incidence rate over the most recent five
  data years (criterion 4). The key-metric choice is not arbitrary (the rate
  is the headline; the trend describes it), and with one pooled window the
  published trend is the only trend information the table can carry, so it
  is kept, on all-stage rows only. The publisher's ``Recent Trend`` label
  (rising / stable / falling) is not stored: it follows exactly from the
  AAPC CI (above 0 / straddling 0 / below 0; checked on every row), and a
  string column would become part of the grain.
- Not in gold: CI*Rank and its CI (an ordering among the counties shown,
  computed on a different age grouping; ``N/A`` for 99 county rows that show
  a rate), and the 2023 USDA rural-urban class (a county attribute, constant
  per county across files, checked: it belongs in the counties dimension).

Key metric (§4c): ``age_adjusted_incidence_rate_per_100k`` (``rate_per_population``),
as published. Per the health domain's decision (``src/etl/health/CLAUDE.md``,
"Age-adjusted key metrics have no metric_component"), ``avg_annual_cases``
carries no ``metric_component``: it composes a crude rate, not the
age-adjusted one, and the population is not published, so there is no
``pooled_rates`` either. Places do not pool from this table; the state row
is Georgia's published rate.

Conventions (``src/etl/health/CLAUDE.md``):

- Key columns ``year``, ``county_fips``, ``tract_geoid``; state row (FIPS
  ``13000``) and 159 county rows per combination, ``tract_geoid`` always NULL
  (``HEALTH_DOMAIN_CONFIG``), written via ``HEALTH_DETAIL_LEVEL_FILES``.
- ``year`` = 2023, the END year of the pooled 2019-2023 window, the platform
  convention for pooled windows (ACS 5-year vintages are labelled by their
  end year); ``year_meaning`` names the window and ``limitations`` says it is
  one pooled period, not an annual series. The contract ``year_window``
  (``YEAR_WINDOW``: 5 years, one window, so not overlapping) is the
  machine-readable form: MCP and Data Talk name the window, offer no trend,
  and answer a year inside it (2021) with the window, never in survey
  wording. The ``year`` description matches cancer_mortality's
  (``src/etl/health/CLAUDE.md``, "Year semantics").
- The US comparator row (FIPS ``00000``) is dropped (one per file,
  ``record_filtered``, ``us_comparator_row``): it is not a Georgia geography
  and the platform has no national detail level.
- Small cells: State Cancer Profiles suppresses any area-race-sex cell with
  fewer than 16 cases over the window (rate, CIs and trend ``*``, count
  ``3 or fewer``); inherited as NULL with a ``null_meaning``, never backed out
  of a total. Zeros are never published (a county with no cases is
  suppressed), so a NULL can be a zero.

Demographics: ``RACES`` (``_scp``) maps the form's race codes to the
platform keys, cross-checked here against ``DEMOGRAPHIC_ALIASES`` (the
generic label of each group) and ``CANONICAL_DEMOGRAPHICS``. The groups are
mutually exclusive (§5a): non-Hispanic white, black, American Indian/Alaska
Native (``native_american``) and Asian/Pacific Islander, plus Hispanic of any
race; ``all`` includes everyone. Asian and Pacific Islander are one bucket in
every file and the source never publishes them apart, so it is
``asian_pacific_islander`` (§5b), never ``asian``. The groups do not add up
to ``all``: other and unknown races are only in ``all`` (statewide, all
sites: the groups' counts are 99.3% of all). Sex is crossed with race in the
source, so it is its own grain categorical (``all`` / ``male`` / ``female``),
as in ``census/sahie/uninsured``.

Dedup tie-break: a documented no-op. Each file is a unique site x race x sex
x stage combination (pinned file set, titles checked) listing each county
once, so no key repeats (the collision guard and the grain check assert it);
``sort_col=avg_annual_cases`` would keep the published count if one ever
did.

§4b mask: ``cancer_site = 'childhood_under_20'`` (code 515). In every one of
its 2,880 Georgia and county cells the rate, both CI bounds and the average
annual count equal the under-15 (516) file's, while the US rows differ
(under 15: 16.4 per 100,000 and 9,945 cases a year; under 20: 18.4 and
15,199). Under-20 counts cannot equal under-15 counts (cases at ages 15-19
add to them), and the Georgia figures (15.9 per 100,000, 329 cases a year)
imply about 2.1 million children, Georgia's under-15 population, not its
roughly 2.8 million under 20: the 515 figures are a copy of 516's. They are
NULLed (rows kept, ``record_masked`` per column); the run stops if a
re-pull no longer shows the copy, so the mask is reconsidered then. The 515
trend columns differ from 516's (and appear where 516's are suppressed,
consistent with more cases) and are kept as published. No other mask:
every rate lies inside its CI, every AAPC inside its CI, counts are at
least 3, late-stage figures never exceed all-stage ones, and the late-stage
share is 5.1-100%. Extreme-but-conceivable values are preserved: rates up to
1,039.1 per 100,000 (all sites, Black men, Terrell County, 23 cases a
year) and 978.5 (Hispanic men, Oconee County, 3 cases a year), AAPCs from
-49.7% to +57.3% a year, all small-population cells with wide CIs.

Quality checks authored (§15b): one state + 159 county rows per combination;
``tract_geoid`` always NULL; sex-specific sites only in their sex; late stage
only for the 18 staged sites; rate, CI and count suppressed together; rate
inside its CI; published counts at least 3; trend columns NULL together and
AAPC inside its CI; trend only on all-stage rows and only beside a published
rate; ``pct_of_all_stage_cases`` only on late-stage rows and suppressed with their
rate; late-stage rate and count never above all-stage, and published only
where all-stage is; the late-stage share matching the counts' ratio within
their rounding; male + female counts equal both sexes within 1; county
counts never above the state's beyond rounding; the race groups' counts
adding up to no more than 'all' (within rounding) and published only where
'all' is; each named site's count no more than all sites' (breast in situ
excepted: it is not in 'all'); the 515 mask holding; year >= 2000.

Usage:
    uv run python -m src.etl.health.cancer.cancer_incidence.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.cancer._scp import (
    AGE_TITLE_SUFFIX,
    COUNT_SUPPRESSED,
    FEMALE_ONLY_SITES,
    MALE_ONLY_SITES,
    NOT_APPLICABLE,
    RACE_TITLE_LABELS,
    RACES,
    REPORT_TITLE,
    SEX_TITLE_LABELS,
    SEXES,
    SITES,
    STAGES,
    SUPPRESSED,
    ScpReport,
    header_mismatches,
    marker_counts,
    parse_number,
    read_report,
    strip_footnotes,
)
from src.etl.health.cancer.download import (
    INCD_PAGE,
    LATE_STAGE_SITES,
    combos,
    file_name,
)
from src.utils.demographics import CANONICAL_DEMOGRAPHICS, DEMOGRAPHIC_ALIASES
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

TOPIC = "cancer_incidence"
BRONZE_DIR = Path("data/bronze/health/cancer/cancer_incidence")
GOLD_DIR = Path("data/gold/health/cancer_incidence")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")

REPORT_KIND = "incd"
# The pooled window every file must carry; a new release changes it, and the
# run stops so year, year_meaning and the dated prose are revisited.
WINDOW = (2019, 2023)
# year = the window's END year (platform convention for pooled windows).
YEAR = WINDOW[1]
# The contract year_window: every figure pools the window's five years.
YEAR_WINDOW = {"years": WINDOW[1] - WINDOW[0] + 1}
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md)

STATE_FIPS = "13000"
US_FIPS = "00000"
NUM_GEORGIA_COUNTIES = 159
ROWS_PER_FILE = NUM_GEORGIA_COUNTIES + 2  # Georgia + US + counties
SORT_LINE = "Sorted by Rate"

# =============================================================================
# 2. Title pins and code maps
# =============================================================================

# Site label in each file's second title line, per site code (the export's
# own wording, which differs from the form's for breast: "Breast (Female)"
# on the form is "Breast" in the report).
SITE_TITLE_LABELS: dict[str, str] = {
    "001": "All Cancer Sites",
    "071": "Bladder",
    "076": "Brain & ONS",
    "055": "Breast",
    "400": "Breast (in situ)",
    "057": "Cervix",
    "516": "Childhood (Ages <15, All Sites)",
    "515": "Childhood (Ages <20, All Sites)",
    "020": "Colon & Rectum",
    "017": "Esophagus",
    "072": "Kidney & Renal Pelvis",
    "090": "Leukemia",
    "035": "Liver & Bile Duct",
    "047": "Lung & Bronchus",
    "053": "Melanoma of the Skin",
    "086": "Non-Hodgkin Lymphoma",
    "003": "Oral Cavity & Pharynx",
    "061": "Ovary",
    "040": "Pancreas",
    "066": "Prostate",
    "018": "Stomach",
    "080": "Thyroid",
    "058": "Uterus (Corpus & Uterus, NOS)",
}
# Stage suffix of the site label: "Lung & Bronchus (All Stages^)".
STAGE_TITLE_LABELS: dict[str, str] = {"999": "All Stages^", "211": "Late Stage^"}

if set(SITE_TITLE_LABELS) != set(SITES) or set(STAGE_TITLE_LABELS) != set(STAGES):
    raise RuntimeError("Title pins out of step with the _scp code maps")

# The race keys go on the demographics FK through _scp's pinned code table.
# Cross-check each against DEMOGRAPHIC_ALIASES on the group's generic label
# (the export's "... Non-Hispanic" labels are not aliases) and the canonical
# set, so a wrong key fails at import, not in the FK check.
RACE_ALIAS_LABELS: dict[str, str] = {
    "00": "ALL",
    "07": "WHITE",
    "28": "BLACK",
    "38": "AMERICAN INDIAN/ALASKA NATIVE",
    "48": "ASIAN/PACIFIC ISLANDER",
    "05": "HISPANIC",
}
_RACE_MISMATCH = {
    code: (RACES[code], DEMOGRAPHIC_ALIASES.get(label))
    for code, label in RACE_ALIAS_LABELS.items()
    if DEMOGRAPHIC_ALIASES.get(label) != RACES[code]
    or RACES[code] not in CANONICAL_DEMOGRAPHICS
}
if _RACE_MISMATCH or set(RACE_ALIAS_LABELS) != set(RACES):
    raise RuntimeError(
        f"_scp RACES disagrees with DEMOGRAPHIC_ALIASES: {_RACE_MISMATCH}"
    )

# Bronze label -> gold value maps, recorded on the manifest (the labels are
# checked against each file name's codes, so a label stands for its code).
SITE_MAP = {SITE_TITLE_LABELS[c]: SITES[c] for c in SITES}
STAGE_MAP = {STAGE_TITLE_LABELS[c]: STAGES[c] for c in STAGES}
RACE_MAP = {RACE_TITLE_LABELS[c]: RACES[c] for c in RACES}
SEX_MAP = {SEX_TITLE_LABELS[c]: SEXES[c] for c in SEXES}

CHILDHOOD_UNDER_15 = SITES["516"]
CHILDHOOD_UNDER_20 = SITES["515"]
FEMALE_SITES = sorted(SITES[c] for c in FEMALE_ONLY_SITES)
MALE_SITES = sorted(SITES[c] for c in MALE_ONLY_SITES)
STAGED_SITES = sorted(SITES[c] for c in LATE_STAGE_SITES)
UNSTAGED_SITES = sorted(set(SITES.values()) - set(STAGED_SITES))
STAGE_ALL, STAGE_LATE = STAGES["999"], STAGES["211"]
SITE_ALL = SITES["001"]
BREAST_IN_SITU = SITES["400"]  # in situ only: not part of SITE_ALL

# =============================================================================
# 3. Bronze headers (pinned by position) and source column names
# =============================================================================

_COMMON_HEADER = [
    "County",
    "FIPS",
    "2023 Rural-Urban Continuum Codes([rural urban note])",
    "Age-Adjusted Incidence Rate([rate note]) - cases per 100,000",
    "Lower 95% Confidence Interval",
    "Upper 95% Confidence Interval",
    "CI*Rank([rank note])",
    "Lower CI (CI*Rank)",
    "Upper CI (CI*Rank)",
    "Average Annual Count",
]
_COMMON_NAMES = [
    "area_name",
    "fips",
    "rural_urban",
    "rate",
    "rate_ci_low",
    "rate_ci_high",
    "rank",
    "rank_ci_low",
    "rank_ci_high",
    "avg_count",
]
# All-stage files end in the recent trend: its label, AAPC and the AAPC's
# CI, whose header names repeat the rate CI's (hence names by position).
ALL_STAGES_HEADER = _COMMON_HEADER + [
    "Recent Trend",
    "Recent 5-Year Trend ([trend note]) in Incidence Rates",
    "Lower 95% Confidence Interval",
    "Upper 95% Confidence Interval",
]
ALL_STAGES_NAMES = _COMMON_NAMES + [
    "trend_label",
    "aapc",
    "aapc_ci_low",
    "aapc_ci_high",
]
# Late-stage files end in the late-stage share instead (no trend).
LATE_STAGE_HEADER = _COMMON_HEADER + ["Percent of Cases with Late Stage"]
LATE_STAGE_NAMES = _COMMON_NAMES + ["pct_late"]

ERA_ALL, ERA_LATE = "all_stages", "late_stage"
# Most specific first; a header cell only one era has decides it.
ERA_SIGNATURES = {
    ERA_LATE: ["Percent of Cases with Late Stage"],
    ERA_ALL: ["Recent Trend"],
}
ERA_LAYOUT = {
    ERA_ALL: (ALL_STAGES_HEADER, ALL_STAGES_NAMES),
    ERA_LATE: (LATE_STAGE_HEADER, LATE_STAGE_NAMES),
}
ERA_STAGE_CODE = {ERA_ALL: "999", ERA_LATE: "211"}

TREND_LABELS = {"rising", "stable", "falling"}
RURAL_URBAN_VALUES = {"Rural", "Urban"}
# Source columns read but not stored (reason recorded on the manifest).
NOT_IN_GOLD = {
    "rank, rank_ci_low, rank_ci_high (CI*Rank)": (
        "an ordering among the counties shown, computed on a different age "
        "grouping (19 groups); N/A for the state, the US and 99 county rows "
        "that show a rate"
    ),
    "rural_urban (2023 Rural-Urban Continuum Codes)": (
        "a county attribute (USDA 2023 rural/urban), the same in every file: "
        "it belongs in the counties dimension"
    ),
    "trend_label (Recent Trend)": (
        "rising/stable/falling follows exactly from the AAPC CI (lower > 0 / "
        "straddles 0 / upper < 0), checked on every row"
    ),
    "US (SEER+NPCR) row (FIPS 00000)": "national comparator, not a Georgia geography",
}

# Parsing: markers each column may hold (anything else stops the run).
RATE_SOURCE = ["rate", "rate_ci_low", "rate_ci_high"]
TREND_SOURCE = ["aapc", "aapc_ci_low", "aapc_ci_high"]
MARKER_COLUMNS = [
    "rate",
    "rate_ci_low",
    "rate_ci_high",
    "rank",
    "rank_ci_low",
    "rank_ci_high",
    "avg_count",
    "trend_label",
    "aapc",
    "aapc_ci_low",
    "aapc_ci_high",
    "pct_late",
    "rural_urban",
]
MARKERS = [SUPPRESSED, COUNT_SUPPRESSED, NOT_APPLICABLE]

# =============================================================================
# 4. Gold schema
# =============================================================================

KEY_METRIC = "age_adjusted_incidence_rate_per_100k"
RATE_CI_LOW = f"{KEY_METRIC}_ci_lower"
RATE_CI_HIGH = f"{KEY_METRIC}_ci_upper"
CASES = "avg_annual_cases"
# The late-stage row's share of the all-stage total (§16 pct_of_<denominator>).
PCT_LATE = "pct_of_all_stage_cases"
AAPC = "recent_trend_aapc"
AAPC_CI_LOW = f"{AAPC}_ci_lower"
AAPC_CI_HIGH = f"{AAPC}_ci_upper"
RATE_COLUMNS = [KEY_METRIC, RATE_CI_LOW, RATE_CI_HIGH]
TREND_COLUMNS = [AAPC, AAPC_CI_LOW, AAPC_CI_HIGH]
# The cells the 515 copy affects (§4b mask).
MASKED_COLUMNS = [*RATE_COLUMNS, CASES]

METRIC_COLUMNS = [*RATE_COLUMNS, CASES, PCT_LATE, *TREND_COLUMNS]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "demographic",
    "sex",
    "cancer_site",
    "stage",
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
    "stage": pl.Utf8,
    **{c: pl.Float64 for c in [*RATE_COLUMNS, PCT_LATE, *TREND_COLUMNS]},
    CASES: pl.Int64,
    "detail_level": pl.Utf8,
}
CATEGORICALS = ["demographic", "sex", "cancer_site", "stage"]
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", *CATEGORICALS]
DEDUP_KEYS = {
    "county": ["year", "county_fips", *CATEGORICALS],
    "state": ["year", *CATEGORICALS],
}

# Rounding tolerances. The late-stage share is computed by the publisher from
# exact counts; the published average annual counts are rounded integers, so
# late / all can differ from it by up to about 1 / all (+ the share's own
# rounding to 0.1 percentage point).
PCT_LATE_ROUNDING = 0.0005
# Male + female vs both sexes: three counts each rounded to the integer.
SEX_SUM_TOLERANCE = 1
# Each county count is rounded by up to 0.5 and the state count by 0.5.
COUNTY_SUM_SLACK = 0.5 * (NUM_GEORGIA_COUNTIES + 1)
# Five race-group counts and the 'all' count, each rounded by up to 0.5.
RACE_SUM_SLACK = 3

# =============================================================================
# 5. Quality checks (§15b)
# =============================================================================


def _in_list(values: list[str]) -> str:
    return ", ".join(f"'{v}'" for v in values)


_CELL = "year, county_fips, demographic, sex, cancer_site"
_STAGE_PIVOT = (
    f"SELECT {_CELL},"
    f" MAX(CASE WHEN stage = '{STAGE_ALL}' THEN {KEY_METRIC} END) AS rate_all,"
    f" MAX(CASE WHEN stage = '{STAGE_LATE}' THEN {KEY_METRIC} END) AS rate_late,"
    f" MAX(CASE WHEN stage = '{STAGE_ALL}' THEN {CASES} END) AS cases_all,"
    f" MAX(CASE WHEN stage = '{STAGE_LATE}' THEN {CASES} END) AS cases_late,"
    f" MAX(CASE WHEN stage = '{STAGE_LATE}' THEN {PCT_LATE} END) AS pct_late,"
    f" COUNT(CASE WHEN stage = '{STAGE_LATE}' THEN 1 END) AS n_late"
    f" FROM {{object}} WHERE cancer_site IN ({_in_list(STAGED_SITES)})"
    f" GROUP BY {_CELL}"
)

QUALITY_CHECKS = [
    {
        "name": "one_state_and_159_county_rows_per_combination",
        "description": (
            "Every demographic x sex x cancer_site x stage combination has one "
            "Georgia row and one row for each of the 159 counties (State "
            "Cancer Profiles lists every county in every file; suppressed "
            "cells are NULL, never missing rows)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, demographic, sex, cancer_site,"
            " stage FROM {object} GROUP BY year, demographic, sex, cancer_site,"
            f" stage HAVING COUNT(*) <> {NUM_GEORGIA_COUNTIES + 1}"
            f" OR COUNT(county_fips) <> {NUM_GEORGIA_COUNTIES})"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": "State Cancer Profiles reports by county: no tract rows.",
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "sex_specific_sites_only_in_their_sex",
        "description": (
            f"{', '.join(FEMALE_SITES)} have only female rows and "
            f"{', '.join(MALE_SITES)} only male rows (no both-sexes row): the "
            "form offers those sites in one sex only."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            f" (cancer_site IN ({_in_list(FEMALE_SITES)}) AND sex <> 'female')"
            f" OR (cancer_site IN ({_in_list(MALE_SITES)}) AND sex <> 'male')"
        ),
        "mustBe": 0,
    },
    {
        "name": "late_stage_only_for_staged_sites",
        "description": (
            f"stage = '{STAGE_LATE}' exists only for the 18 sites the form "
            f"stages (not {', '.join(UNSTAGED_SITES)})."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE stage = '{STAGE_LATE}'"
            f" AND cancer_site IN ({_in_list(UNSTAGED_SITES)})"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_ci_and_count_suppressed_together",
        "description": (
            f"{KEY_METRIC}, its two CI bounds and {CASES} are NULL together: "
            "State Cancer Profiles suppresses them together (fewer than 16 "
            "cases), and the childhood_under_20 mask NULLs all four."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({KEY_METRIC} IS NULL)"
            f" <> ({RATE_CI_LOW} IS NULL) OR ({KEY_METRIC} IS NULL)"
            f" <> ({RATE_CI_HIGH} IS NULL) OR ({KEY_METRIC} IS NULL)"
            f" <> ({CASES} IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_inside_its_95_ci",
        "description": f"{RATE_CI_LOW} <= {KEY_METRIC} <= {RATE_CI_HIGH}.",
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL"
            f" AND ({KEY_METRIC} < {RATE_CI_LOW} OR {KEY_METRIC} > {RATE_CI_HIGH})"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_count_at_least_3",
        "description": (
            f"A published {CASES} is at least 3: smaller cells (fewer than 16 "
            "cases in five years) are suppressed ('3 or fewer')."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {CASES} IS NOT NULL AND {CASES} < 3"
        ),
        "mustBe": 0,
    },
    {
        "name": "trend_columns_null_together_and_aapc_inside_its_ci",
        "description": (
            f"{AAPC} and its two CI bounds are NULL together, and "
            f"{AAPC_CI_LOW} <= {AAPC} <= {AAPC_CI_HIGH}."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({AAPC} IS NULL)"
            f" <> ({AAPC_CI_LOW} IS NULL) OR ({AAPC} IS NULL)"
            f" <> ({AAPC_CI_HIGH} IS NULL) OR ({AAPC} IS NOT NULL"
            f" AND ({AAPC} < {AAPC_CI_LOW} OR {AAPC} > {AAPC_CI_HIGH}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "trend_only_on_all_stage_rows_beside_a_rate",
        "description": (
            f"The trend columns are NULL on stage = '{STAGE_LATE}' rows (the "
            "late-stage report has no trend), and a trend is published only "
            "beside a published rate (except childhood_under_20, whose rate "
            "is masked and whose trend is kept)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {AAPC} IS NOT NULL AND"
            f" (stage = '{STAGE_LATE}' OR ({KEY_METRIC} IS NULL"
            f" AND cancer_site <> '{CHILDHOOD_UNDER_20}'))"
        ),
        "mustBe": 0,
    },
    {
        "name": "late_stage_share_only_on_late_rows_with_their_rate",
        "description": (
            f"{PCT_LATE} is NULL on stage = '{STAGE_ALL}' rows, and on "
            f"stage = '{STAGE_LATE}' rows it is NULL exactly where the "
            "late-stage rate is suppressed."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE (stage = '{STAGE_ALL}' AND"
            f" {PCT_LATE} IS NOT NULL) OR (stage = '{STAGE_LATE}' AND"
            f" ({PCT_LATE} IS NULL) <> ({KEY_METRIC} IS NULL))"
        ),
        "mustBe": 0,
    },
    {
        "name": "late_stage_within_all_stages",
        "description": (
            "Late-stage diagnoses are a subset of all diagnoses: for each "
            "place, race, sex and staged site the late-stage rate and count "
            "never exceed the all-stage ones, and a late-stage figure is "
            "published only where the all-stage one is."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM ({_STAGE_PIVOT}) WHERE n_late = 1 AND"
            " ((rate_late IS NOT NULL AND rate_all IS NULL)"
            " OR rate_late > rate_all OR cases_late > cases_all)"
        ),
        "mustBe": 0,
    },
    {
        "name": "late_stage_share_matches_counts",
        "description": (
            f"{PCT_LATE} (the publisher's late-stage share of all cases) "
            f"equals the late-stage {CASES} / the all-stage {CASES} within "
            f"the counts' rounding: 1 / all-stage count + {PCT_LATE_ROUNDING}."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM ({_STAGE_PIVOT}) WHERE pct_late IS NOT NULL"
            " AND cases_late IS NOT NULL AND cases_all IS NOT NULL AND"
            " ABS(pct_late - cases_late * 1.0 / cases_all)"
            f" > 1.0 / cases_all + {PCT_LATE_ROUNDING}"
        ),
        "mustBe": 0,
    },
    {
        "name": "male_plus_female_cases_equal_both_sexes",
        "description": (
            f"Male + female {CASES} equals the both-sexes count within "
            f"{SEX_SUM_TOLERANCE} (three rounded averages), wherever all "
            "three are published. Age-adjusted rates do not add this way."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic,"
            " cancer_site, stage,"
            f" MAX(CASE WHEN sex = 'all' THEN {CASES} END) AS c_all,"
            f" MAX(CASE WHEN sex = 'male' THEN {CASES} END) AS c_male,"
            f" MAX(CASE WHEN sex = 'female' THEN {CASES} END) AS c_female"
            " FROM {object} GROUP BY year, county_fips, demographic,"
            " cancer_site, stage) WHERE c_all IS NOT NULL AND c_male IS NOT NULL"
            " AND c_female IS NOT NULL AND"
            f" ABS(c_male + c_female - c_all) > {SEX_SUM_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_cases_within_state_cases",
        "description": (
            f"For every combination, the published county {CASES} add up to "
            f"no more than the state's plus rounding ({COUNTY_SUM_SLACK:g}: "
            "0.5 per rounded count). Suppressed counties are left out, so "
            "the sum is usually below the state."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, demographic, sex, cancer_site,"
            " stage,"
            f" SUM(CASE WHEN county_fips IS NOT NULL THEN {CASES} END) AS cs,"
            f" MAX(CASE WHEN county_fips IS NULL THEN {CASES} END) AS st"
            " FROM {object} GROUP BY year, demographic, sex, cancer_site,"
            f" stage) WHERE cs IS NOT NULL AND st IS NOT NULL"
            f" AND cs > st + {COUNTY_SUM_SLACK}"
        ),
        "mustBe": 0,
    },
    {
        "name": "race_groups_within_all_races",
        "description": (
            "The five race groups are mutually exclusive and leave out other "
            "and unknown races, so for every place, sex, site and stage their "
            f"published {CASES} add up to no more than demographic = 'all' plus "
            f"rounding ({RACE_SUM_SLACK}: six rounded averages), and a group "
            "is published only where 'all' is."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, sex, cancer_site,"
            " stage,"
            f" MAX(CASE WHEN demographic = 'all' THEN {CASES} END) AS c_all,"
            f" SUM(CASE WHEN demographic <> 'all' THEN {CASES} END) AS c_groups,"
            f" COUNT(CASE WHEN demographic <> 'all' THEN {CASES} END) AS n_groups"
            " FROM {object} GROUP BY year, county_fips, sex, cancer_site, stage)"
            " WHERE n_groups > 0 AND (c_all IS NULL"
            f" OR c_groups > c_all + {RACE_SUM_SLACK})"
        ),
        "mustBe": 0,
    },
    {
        "name": "named_sites_within_all_sites",
        "description": (
            f"On stage = '{STAGE_ALL}' rows, every named site's {CASES} is no "
            f"more than cancer_site = '{SITE_ALL}' for the same place, race "
            f"and sex, and is published only where '{SITE_ALL}' is "
            f"({BREAST_IN_SITU} excepted: in situ cases are not in '{SITE_ALL}')."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, sex,"
            f" MAX(CASE WHEN cancer_site = '{SITE_ALL}' THEN {CASES} END) AS c_all,"
            f" MAX(CASE WHEN cancer_site NOT IN ('{SITE_ALL}', '{BREAST_IN_SITU}')"
            f" THEN {CASES} END) AS c_site FROM {{object}} WHERE stage = '{STAGE_ALL}'"
            " GROUP BY year, county_fips, demographic, sex)"
            " WHERE c_site IS NOT NULL AND (c_all IS NULL OR c_site > c_all)"
        ),
        "mustBe": 0,
    },
    {
        "name": "childhood_under_20_figures_masked",
        "description": (
            f"The §4b mask holds: {CHILDHOOD_UNDER_20} has no rate, CI or "
            "count (the publisher's figures repeat the under-15 ones)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE cancer_site ="
            f" '{CHILDHOOD_UNDER_20}' AND ("
            + " OR ".join(f"{c} IS NOT NULL" for c in MASKED_COLUMNS)
            + ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "year_on_or_after_2000",
        "description": "The health domain publishes nothing before 2000.",
        "dimension": "consistency",
        "query": (f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_HEALTH_YEAR}"),
        "mustBe": 0,
    },
]

# =============================================================================
# 6. Contract prose
# =============================================================================

WINDOW_TEXT = f"{WINDOW[0]}-{WINDOW[1]}"

YEAR_MEANING = (
    f"year {YEAR} labels the pooled five-year diagnosis window {WINDOW_TEXT}: "
    "every figure describes cancers diagnosed over those five years (the rate "
    "per 100,000 person-years, age-adjusted; the count an average per year), "
    f"not {YEAR} alone. The trend columns describe how the annual rate "
    "changed over the most recent five data years. State Cancer Profiles "
    "serves only the latest window for counties; its next release "
    f"({WINDOW[0] + 1}-{WINDOW[1] + 1}) will share four of these five years, "
    "so two releases are never annual change."
)

_SUPPRESSED = (
    "Suppressed by State Cancer Profiles: fewer than 16 cases in the "
    f"area-race-sex cell over {WINDOW_TEXT} (the count is shown as '3 or "
    "fewer'). The cell can hold zero cases: no zero is ever published."
)
_MASK_NOTE = (
    f"NULL on every {CHILDHOOD_UNDER_20} row: the publisher's under-20 Georgia "
    "and county figures repeat the under-15 figures (masked, see the "
    "description)."
)
MASK_DESCRIPTION = (
    f"§4b mask: on every {CHILDHOOD_UNDER_20} row (code 515: 2,880 Georgia "
    "and county rows, 110 of them with published figures) this column is "
    "NULL. In all of them the published rate, CI and average "
    f"annual count equal the {CHILDHOOD_UNDER_15} (516) row's, while the US "
    "rows differ (under 15: 16.4 per 100,000 and 9,945 cases a year; under "
    "20: 18.4 and 15,199). Under-20 counts cannot equal under-15 counts, and "
    "the Georgia figures (15.9 per 100,000, 329 cases a year) imply about "
    "2.1 million children, Georgia's under-15 population, not its roughly "
    "2.8 million under 20, so the 515 figures are a copy of 516's."
)

LIMITATIONS = (
    f"One pooled period, not an annual series: every row describes cancers "
    f"diagnosed in {WINDOW_TEXT} (year {YEAR} is the window's end year), the "
    "only county window State Cancer Profiles serves. The next release's "
    "window will overlap this one in four of five years, so two releases "
    "are never year-over-year change; the published 5-year trend "
    f"({AAPC}) is the table's only trend information. Rates are "
    "age-adjusted to the 2000 U.S. standard population and use the "
    "population of the group (per 100,000 women for breast, cervix, ovary "
    "and uterus, per 100,000 men for prostate, children for the childhood "
    "sites). Rates cover invasive cancers only, except bladder (invasive and "
    "in situ) and breast_female_in_situ (in situ only). Counts under 16 "
    "cases in five years are suppressed (rate, CI, count and trend NULL; "
    "about 85% of county cells across all combinations, most race-specific "
    "cells for rare sites and every American Indian/Alaska Native county "
    "cell except a few for all sites), and a suppressed cell can be zero, so "
    "county rows do not add up to the state row. Small published counts carry "
    "wide confidence intervals: compare places with them. The population "
    "behind each rate is not published, so county rates cannot be pooled "
    "into a regional rate here; the state row is Georgia's published rate. "
    "Race groups are non-Hispanic white, black, American Indian/Alaska "
    "Native and Asian/Pacific Islander (combined, never split), plus "
    "Hispanic of any race; they do not add up to 'all' (other and unknown "
    "races are only in 'all'). Trends come from NCI's Joinpoint on a "
    "different malignancy standard than the rates, and for some counties a "
    "different span of years (publisher footnotes). The childhood under 20 "
    f"rates and counts are withheld here ({CHILDHOOD_UNDER_20} NULL): the "
    "publisher's figures for it repeat the under-15 ones. The U.S. "
    "comparator row, the CI*Rank county ranks and the rural-urban class are "
    "not in this table. tract_geoid is always NULL."
)

USAGE = (
    "Star-schema fact table at state and county grain. Join the counties "
    "dimension on county_fips (NULL on the Georgia row) and the demographics "
    "dimension on demographic; tract_geoid is always NULL. Pin every grain "
    "column: demographic = 'all', sex = 'all', cancer_site = 'all' and "
    "stage = 'all' are the totals. Sex-specific sites have no sex = 'all' "
    f"row: use 'female' for {', '.join(FEMALE_SITES)} and 'male' for "
    f"{', '.join(MALE_SITES)}. stage = 'late' exists for 18 sites; never add "
    f"it to 'all', and read {PCT_LATE} on the late row for the late-stage "
    "share. Never sum or average rates across places, sites, races or sexes: "
    "for Georgia read the state row. avg_annual_cases is the publisher's "
    f"rounded average per year over {WINDOW_TEXT}: 5 times it only "
    "approximates the window's total (a published 3 stands for 16 or more "
    "cases), and the exact five-year count is not in this table. Compare "
    f"two places with the CI bounds ({RATE_CI_LOW}, {RATE_CI_HIGH}): "
    f"overlapping intervals are no clear difference. {AAPC} is a fraction "
    "(-0.029 = falling 2.9% a year); its CI decides rising (above 0), "
    "falling (below 0) or stable. Read directly with DuckDB over Parquet."
)

NON_ADDITIVE = [
    {
        "column": "cancer_site",
        "reason": (
            "The sites overlap: 'all' (all cancer sites) contains the named "
            "invasive sites, the childhood sites hold children's cases that "
            "are also counted under their named sites (leukemia, brain and "
            "other nervous system, ...), and childhood_under_20 contains "
            "childhood_under_15; breast_female_in_situ counts in situ cases "
            "outside the invasive sites. A sum across sites is not a total: "
            "'all' is."
        ),
    },
    {
        "column": "stage",
        "reason": (
            "'late' (regional and distant) is a subset of 'all' (every "
            "stage), so adding the two counts late-stage cases twice; 'all' "
            "is the total."
        ),
    },
]

DEPENDENT_FILTERS = [
    {
        "primary": "cancer_site",
        "dependent": "sex",
        "note": (
            f"Sex-specific sites have no sex 'all' row: {', '.join(FEMALE_SITES)} "
            f"are published for 'female' only and {', '.join(MALE_SITES)} for "
            "'male' only; every other site has 'all', 'male' and 'female'."
        ),
    },
    {
        "primary": "cancer_site",
        "dependent": "stage",
        "note": (
            f"stage 'late' exists only for the 18 staged sites; "
            f"{', '.join(UNSTAGED_SITES)} have stage 'all' only."
        ),
    },
]

_CANCER_SITE_DESCRIPTION = (
    "Primary cancer site, State Cancer Profiles' list: 'all' = all cancer "
    "sites (the total); bladder (invasive and in situ); "
    "brain_and_other_nervous_system; breast_female (invasive, women); "
    "breast_female_in_situ (in situ only, women; not in 'all'); cervix; "
    "childhood_under_15 and childhood_under_20 (all sites, children under 15 "
    "/ under 20, rates age-adjusted over those ages); colon_and_rectum; "
    "esophagus; kidney_and_renal_pelvis; leukemia; liver_and_bile_duct; "
    "lung_and_bronchus; melanoma_of_the_skin; non_hodgkin_lymphoma; "
    "oral_cavity_and_pharynx; ovary; pancreas; prostate; stomach; thyroid; "
    "uterus (corpus and uterus, NOS). Invasive cancers only except bladder "
    "and breast in situ. The sites overlap ('all' contains the named sites; "
    "the childhood rows hold cases also counted under named sites): never add "
    f"across sites. {CHILDHOOD_UNDER_20} has trend figures only (its rate and "
    "count are withheld; see the rate's description)."
)

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": YEAR,
        "description": (
            f"End year of the pooled five-year window: {YEAR} = cancers "
            f"diagnosed in {WINDOW_TEXT}. Every figure covers those five years "
            f"together, not {YEAR} alone (see year_meaning)."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit FIPS code of the county of residence at diagnosis, as "
            "State Cancer Profiles lists it. NULL on the Georgia (state) row."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: State Cancer Profiles reports by county. Kept for "
            "the health domain's standard key shape."
        ),
    },
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "example": "black",
        "short_description": (
            "Race/ethnicity: 'all', non-Hispanic white, black, American "
            "Indian/Alaska Native, Asian/Pacific Islander, or Hispanic."
        ),
        "description": (
            "Race and ethnicity (FK to the demographics dimension), State "
            "Cancer Profiles' groups: 'all' is every race, Hispanic included; "
            "'white', 'black', 'native_american' (American Indian/Alaska "
            "Native) and 'asian_pacific_islander' (Asian and Pacific Islander "
            "as one group: the source never splits them) are non-Hispanic; "
            "'hispanic' is Hispanic of any race. The five groups are mutually "
            "exclusive but do not add up to 'all': people of other or unknown "
            "race are only in 'all' (statewide, all sites, the groups' counts "
            "are 99.3%% of all). Crossed with sex, which is its own column."
        ),
    },
    {
        "name": "sex",
        "type": "string",
        "nullable": False,
        "validValues": list(SEXES.values()),
        "example": "female",
        "short_description": "Sex: 'all' (both sexes), 'male' or 'female'.",
        "description": (
            "Sex: 'all' (both sexes), 'male', 'female', crossed with every "
            "race group. Sex-specific sites have only their own sex and no "
            f"'all' row: {', '.join(FEMALE_SITES)} are 'female' (rates per "
            f"100,000 women), {', '.join(MALE_SITES)} is 'male' (per 100,000 "
            "men). Male + female average annual counts equal 'all' within 1 "
            "(rounding); age-adjusted rates do not combine that way."
        ),
    },
    {
        "name": "cancer_site",
        "type": "string",
        "nullable": False,
        # 23 values: above the auto-fill cardinality cap, so pinned here (the
        # form's order, 'all' first) to keep the enum, filter and total.
        "validValues": list(SITES.values()),
        "example": "lung_and_bronchus",
        "short_description": "Cancer site; 'all' is all cancer sites.",
        "description": _CANCER_SITE_DESCRIPTION,
    },
    {
        "name": "stage",
        "type": "string",
        "nullable": False,
        "validValues": list(STAGES.values()),
        "example": STAGE_ALL,
        "short_description": "Stage at diagnosis: 'all' stages or 'late' only.",
        "description": (
            f"Stage at diagnosis: '{STAGE_ALL}' = every stage (including "
            f"unknown); '{STAGE_LATE}' = late stage only (regional or distant "
            f"spread), a subset of '{STAGE_ALL}', published for the 18 staged "
            f"sites (not {', '.join(UNSTAGED_SITES)}). Staging is SEER's "
            "Combined Summary Stage / NPCR's Merged Summary Stage (publisher "
            f"footnote). Never add '{STAGE_LATE}' to '{STAGE_ALL}'."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "rate_per_population",
        "key_metric": True,
        "label": "Age-Adjusted Incidence Rate per 100,000",
        "example": 54.4,
        "null_meaning": f"{_SUPPRESSED} {_MASK_NOTE}",
        "short_description": (
            "New cancer cases per 100,000 people a year, age-adjusted, "
            f"{WINDOW_TEXT} average."
        ),
        "description": (
            "New cancers diagnosed per 100,000 people per year, age-adjusted "
            f"to the 2000 U.S. standard population, over {WINDOW_TEXT}, as "
            "State Cancer Profiles publishes it (Georgia Comprehensive Cancer "
            "Registry data, SEER November 2025 submission). The population "
            "is the group's: women for the female-only sites, men for "
            "prostate, children of the ages for the childhood sites. On "
            f"stage = '{STAGE_LATE}' rows it is the rate of late-stage "
            "diagnoses. In small groups one or two cases move it a lot: "
            f"read it with {RATE_CI_LOW} and {RATE_CI_HIGH}. Never average "
            f"it across places. {MASK_DESCRIPTION}"
        ),
    },
    {
        "name": RATE_CI_LOW,
        "type": "float64",
        "unit": "rate_per_population",
        "label": "Rate Lower 95% CI",
        "null_meaning": f"{_SUPPRESSED} {_MASK_NOTE}",
        "description": (
            f"Lower bound of the 95% confidence interval of {KEY_METRIC}, as "
            "published (intervals are asymmetric, so it is not the rate "
            f"minus a margin). {MASK_DESCRIPTION}"
        ),
    },
    {
        "name": RATE_CI_HIGH,
        "type": "float64",
        "unit": "rate_per_population",
        "label": "Rate Upper 95% CI",
        "null_meaning": f"{_SUPPRESSED} {_MASK_NOTE}",
        "description": (
            f"Upper bound of the 95% confidence interval of {KEY_METRIC}, as "
            f"published. {MASK_DESCRIPTION}"
        ),
    },
    {
        "name": CASES,
        "type": "int64",
        "unit": "count",
        "label": "Average Annual Cases",
        "example": 6916,
        "null_meaning": f"{_SUPPRESSED} {_MASK_NOTE}",
        "description": (
            f"Average number of new cases per year over {WINDOW_TEXT} (the "
            "five-year total / 5, rounded by the publisher), as published; "
            "at least 3 when shown (a shown 3 means 16 or more cases in "
            f"five years). On stage = '{STAGE_LATE}' rows, late-stage cases. "
            f"Not a component of {KEY_METRIC} (an age-adjusted rate; the "
            "population is not published). Adds across counties and sexes, "
            f"never across sites or stages. {MASK_DESCRIPTION}"
        ),
    },
    {
        "name": PCT_LATE,
        "type": "float64",
        "unit": "proportion",
        "label": "Share of Cases Diagnosed at Late Stage",
        "example": 0.67,
        "null_meaning": (
            f"Not applicable on stage = '{STAGE_ALL}' rows (always NULL "
            f"there). On '{STAGE_LATE}' rows, suppressed with the late-stage "
            "rate (fewer than 16 late-stage cases in five years)."
        ),
        "description": (
            "Share of all the site's cases (every stage) that were diagnosed "
            "at late stage (regional or distant spread), 0-1: the late-stage "
            f"row's cases over the stage = '{STAGE_ALL}' row's for the same "
            "place, group and site, as State Cancer Profiles publishes it "
            "(Percent of Cases with Late Stage / 100). On stage = "
            f"'{STAGE_LATE}' rows only. Equals the late-stage {CASES} / the "
            f"all-stage {CASES} within the counts' rounding."
        ),
    },
    {
        "name": AAPC,
        "type": "float64",
        "label": "Recent 5-Year Trend (Annual Percent Change)",
        "example": -0.029,
        "null_meaning": (
            f"Always NULL on stage = '{STAGE_LATE}' rows (the late-stage "
            "report has no trend). Otherwise withheld by the publisher: with "
            "the rate (suppressed cell), or where the rate is shown but the "
            "trend is not (too few cases for a stable trend)."
        ),
        "description": (
            "Recent 5-year trend of the annual incidence rate: the average "
            "annual percent change (AAPC) from NCI's Joinpoint regression, as "
            "a signed fraction (the published percent / 100: -0.029 = falling "
            "2.9%% a year). State Cancer Profiles calls a trend rising when "
            f"the 95% CI ({AAPC_CI_LOW}, {AAPC_CI_HIGH}) is above 0, falling "
            "when below 0, and stable otherwise; that label is not stored "
            "because it follows exactly from the CI (checked on every row). "
            "Trends use a different malignancy standard than the rates and, "
            "for some counties, a different span of years (publisher "
            f"footnotes). On stage = '{STAGE_ALL}' rows only. No unit: a "
            "signed annual percent change has none in the platform "
            f"vocabulary. For {CHILDHOOD_UNDER_20} the trend is kept as "
            "published (it differs from the under-15 trend), though the rate "
            "is withheld."
        ),
    },
    {
        "name": AAPC_CI_LOW,
        "type": "float64",
        "label": "Trend Lower 95% CI",
        "null_meaning": f"NULL with {AAPC}.",
        "description": (
            f"Lower bound of the 95% confidence interval of {AAPC}, as a "
            "signed fraction (published percent / 100). Above 0 = rising."
        ),
    },
    {
        "name": AAPC_CI_HIGH,
        "type": "float64",
        "label": "Trend Upper 95% CI",
        "null_meaning": f"NULL with {AAPC}.",
        "description": (
            f"Upper bound of the 95% confidence interval of {AAPC}, as a "
            "signed fraction (published percent / 100). Below 0 = falling."
        ),
    },
]

# =============================================================================
# 7. Bronze file set and per-file reading
# =============================================================================


def expected_files() -> list[str]:
    """The downloader's form-valid incidence combinations, as file names."""
    return sorted(file_name(REPORT_KIND, c) for c in combos(REPORT_KIND))


def check_bronze_files() -> list[Path]:
    """The pinned file set exactly: a missing or extra export stops the run."""
    found = sorted(p.name for p in BRONZE_DIR.glob("*.csv"))
    expected = expected_files()
    missing = sorted(set(expected) - set(found))
    extra = sorted(set(found) - set(expected))
    if missing or extra:
        raise ValueError(f"Bronze file set: missing {missing[:5]}, extra {extra[:5]}")
    return [BRONZE_DIR / name for name in expected]


def check_titles(report: ScpReport) -> None:
    """Every title line agrees with the file name's codes and the window."""
    c = report.codes
    name = report.path.name
    site_label = f"{SITE_TITLE_LABELS[c.site]} ({STAGE_TITLE_LABELS[c.stage]})"
    subtitle = (
        f"{RACE_TITLE_LABELS[c.race]}, {SEX_TITLE_LABELS[c.sex]}"
        f"{AGE_TITLE_SUFFIX[c.age]}"
    )
    problems = [
        (what, got, want)
        for what, got, want in [
            ("kind", c.kind, REPORT_KIND),
            ("title", report.title, REPORT_TITLE[REPORT_KIND]),
            ("site/stage", report.site_label, site_label),
            ("subtitle", report.subtitle, subtitle),
            ("window", report.window, WINDOW),
            ("sort line", report.sort_line, SORT_LINE),
        ]
        if got != want
    ]
    if problems:
        raise ValueError(f"{name}: title lines off their pins: {problems}")


def detect_era(report: ScpReport) -> str:
    """Era by header signature, then the full header pinned by position."""
    # detect_era_by_columns needs unique names; the duplicated CI headers
    # are common to both eras, so de-duplicating loses nothing it checks.
    probe = pl.DataFrame(schema={h: pl.Utf8 for h in dict.fromkeys(report.header)})
    era = detect_era_by_columns(probe, ERA_SIGNATURES)
    if era is None:
        raise ValueError(f"{report.path.name}: unknown header {report.header}")
    # Rename coverage (§4.1): every header cell pinned, by position.
    mismatches = header_mismatches(report.header, ERA_LAYOUT[era][0])
    if mismatches:
        raise ValueError(f"{report.path.name}: header off its pin: {mismatches}")
    if ERA_STAGE_CODE[era] != report.codes.stage:
        raise ValueError(
            f"{report.path.name}: {era} header but stage code {report.codes.stage}"
        )
    return era


def read_file(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """One export -> its raw rows (all Utf8) tagged with its codes and labels."""
    report = read_report(path)
    check_titles(report)
    era = detect_era(report)
    raw, loss = report.to_frame(ERA_LAYOUT[era][1])
    manifest.record_read_loss(YEAR, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, YEAR, era, raw.height, list(report.header))
    manifest.record_bronze(YEAR, raw.height)
    if raw.height != ROWS_PER_FILE:
        raise ValueError(f"{path.name}: {raw.height} data rows, not {ROWS_PER_FILE}")
    c = report.codes
    return raw.with_columns(
        pl.lit(path.name).alias("file"),
        pl.lit(era).alias("era"),
        pl.lit(c.site).alias("site_code"),
        pl.lit(SITE_TITLE_LABELS[c.site]).alias("site_label"),
        pl.lit(STAGE_TITLE_LABELS[c.stage]).alias("stage_label"),
        pl.lit(RACE_TITLE_LABELS[c.race]).alias("race_label"),
        pl.lit(SEX_TITLE_LABELS[c.sex]).alias("sex_label"),
    )


# =============================================================================
# 8. Combined bronze -> gold columns
# =============================================================================


def drop_us_rows(raw: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Drop the US comparator row of every file (not a Georgia geography)."""
    us = raw.filter(pl.col("fips") == US_FIPS)
    us_names = {strip_footnotes(n) for n in us["area_name"].unique()}
    if us.height != raw["file"].n_unique() or us_names != {"US (SEER+NPCR)"}:
        raise ValueError(f"US rows: {us.height}, names {sorted(us_names)}")
    manifest.record_filtered(YEAR, us.height, "us_comparator_row")
    logger.info(
        f"Dropped {us.height} US comparator rows (FIPS {US_FIPS}), one per "
        f"file, e.g. {us.select('file', 'area_name', 'rate').head(2).rows()}"
    )
    return raw.filter(pl.col("fips") != US_FIPS)


def check_geography(raw: pl.DataFrame) -> None:
    """Georgia + the dimension's 159 counties in every file, names matching."""
    dim = pl.read_parquet(COUNTIES_DIM)
    if dim.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {dim.height} rows")
    per_file = raw.group_by("file").agg(pl.col("fips").sort().alias("fips"))
    want = sorted([STATE_FIPS, *dim["county_fips"].to_list()])
    off = per_file.filter(pl.col("fips") != pl.lit(want, dtype=pl.List(pl.Utf8)))
    if off.height:
        raise ValueError(f"{off.height} files lack the state + 159 counties")
    # FIPS <-> name: "Upson County(7)" -> "Upson" must be the dimension's name
    # (the shared footnote stripper applied once per distinct label).
    pairs = raw.select("fips", "area_name").unique()
    stripped = {n: strip_footnotes(n) for n in pairs["area_name"].unique()}
    names = pairs.with_columns(
        pl.col("area_name")
        .replace_strict(stripped)
        .str.replace(r" County$", "")
        .str.to_lowercase()
        .alias("name")
    )
    expected = dim.select(
        pl.col("county_fips").alias("fips"), pl.col("county_name").str.to_lowercase()
    ).vstack(pl.DataFrame({"fips": [STATE_FIPS], "county_name": ["georgia"]}))
    joined = names.join(expected, on="fips", how="left")
    bad = joined.filter(pl.col("name") != pl.col("county_name"))
    if bad.height or names.height != NUM_GEORGIA_COUNTIES + 1:
        raise ValueError(f"FIPS/name disagreements: {bad.head(5).rows()}")


def check_rural_urban(raw: pl.DataFrame, manifest: TransformManifest) -> None:
    """Rural-urban is a county attribute: one value per county, N/A for Georgia."""
    per = raw.group_by("fips").agg(pl.col("rural_urban").unique())
    state = per.filter(pl.col("fips") == STATE_FIPS)["rural_urban"].to_list()
    counties = per.filter(pl.col("fips") != STATE_FIPS)
    if state != [[NOT_APPLICABLE]] or counties["rural_urban"].list.len().max() != 1:
        raise ValueError("2023 rural-urban class varies within a county")
    values = counties["rural_urban"].list.first()
    if not set(values) <= RURAL_URBAN_VALUES:
        raise ValueError(f"Rural-urban values {sorted(set(values))}")
    manifest.add_note(
        "rural_urban_counties_not_in_gold", dict(values.value_counts().rows())
    )


def parse_metrics(raw: pl.DataFrame) -> pl.DataFrame:
    """Typed metrics: markers -> NULL, percents -> fractions (§4)."""
    late = pl.col("era") == ERA_LATE
    parsed = raw.with_columns(
        *(parse_number(c, [SUPPRESSED]) for c in RATE_SOURCE),
        parse_number("avg_count", [COUNT_SUPPRESSED], pl.Int64),
        # Trend cells exist only in all-stage files (NULL in late-stage ones).
        *(parse_number(c, [SUPPRESSED]) for c in TREND_SOURCE),
        parse_number("pct_late", [SUPPRESSED]),
    )
    # The pct_late / trend columns are NULL by construction outside their era.
    stray = parsed.filter(
        (late & pl.any_horizontal(pl.col(TREND_SOURCE).is_not_null()))
        | (~late & pl.col("pct_late").is_not_null())
    )
    if stray.height:
        raise ValueError(f"{stray.height} rows carry the other era's columns")
    return parsed.with_columns(
        pl.col("rate").alias(KEY_METRIC),
        pl.col("rate_ci_low").alias(RATE_CI_LOW),
        pl.col("rate_ci_high").alias(RATE_CI_HIGH),
        pl.col("avg_count").alias(CASES),
        # Published percents (0-100) -> 0-1 fractions (§4).
        (pl.col("pct_late") / 100.0).alias(PCT_LATE),
        (pl.col("aapc") / 100.0).alias(AAPC),
        (pl.col("aapc_ci_low") / 100.0).alias(AAPC_CI_LOW),
        (pl.col("aapc_ci_high") / 100.0).alias(AAPC_CI_HIGH),
    )


def check_trend_labels(parsed: pl.DataFrame) -> None:
    """The dropped Recent Trend label must follow exactly from the AAPC CI."""
    derived = (
        pl.when(pl.col("aapc_ci_low") > 0)
        .then(pl.lit("rising"))
        .when(pl.col("aapc_ci_high") < 0)
        .then(pl.lit("falling"))
        .when(pl.col("aapc_ci_low").is_not_null())
        .then(pl.lit("stable"))
        .otherwise(pl.lit(SUPPRESSED))
    )
    rows = parsed.filter(pl.col("era") == ERA_ALL)
    if not set(rows["trend_label"].unique()) <= TREND_LABELS | {SUPPRESSED}:
        raise ValueError(f"Trend labels {sorted(set(rows['trend_label']))}")
    bad = rows.filter(pl.col("trend_label") != derived)
    if bad.height:
        raise ValueError(
            f"{bad.height} Recent Trend labels disagree with the AAPC CI: "
            f"{bad.select('file', 'fips', 'trend_label', 'aapc_ci_low').head(3).rows()}"
        )


def map_categoricals(parsed: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Title labels -> gold categoricals, each recorded on the manifest."""
    maps = {
        "demographic": ("race_label", RACE_MAP),
        "sex": ("sex_label", SEX_MAP),
        "cancer_site": ("site_label", SITE_MAP),
        "stage": ("stage_label", STAGE_MAP),
    }
    out = parsed.with_columns(
        pl.col(src).replace_strict(mapping).alias(gold)
        for gold, (src, mapping) in maps.items()
    )
    for gold, (src, mapping) in maps.items():
        manifest.record_categorical(
            column=gold,
            map_dict=mapping,
            bronze_series=out[src],
            gold_series=out[gold],
        )
    return out


def to_gold_frame(parsed: pl.DataFrame) -> pl.DataFrame:
    """Keys + metrics in gold order; the state row keeps detail_level 'state'."""
    is_state = pl.col("fips") == STATE_FIPS
    rows = parsed.with_columns(
        pl.lit(YEAR, dtype=pl.Int32).alias("year"),
        # State row: county_fips NULLed by null_aggregate_geography below.
        pl.col("fips").alias("county_fips"),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.when(is_state)
        .then(pl.lit("state"))
        .otherwise(pl.lit("county"))
        .alias("detail_level"),
    )
    return pl.concat(
        harmonize_columns(
            [rows.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )


# =============================================================================
# 9. §4b mask: childhood under 20 (code 515) repeats under 15 (516)
# =============================================================================


def check_childhood_copy(gold: pl.DataFrame) -> int:
    """Every 515 rate/CI/count cell equals the 516 cell: else stop the run."""
    keys = ["county_fips", "demographic", "sex"]
    u20 = gold.filter(pl.col("cancer_site") == CHILDHOOD_UNDER_20)
    u15 = gold.filter(pl.col("cancer_site") == CHILDHOOD_UNDER_15)
    joined = u20.join(u15, on=keys, how="inner", suffix="_u15", nulls_equal=True)
    same = pl.all_horizontal(
        pl.col(c).eq_missing(pl.col(f"{c}_u15")) for c in MASKED_COLUMNS
    )
    differing = joined.filter(~same).height
    if joined.height != u20.height or differing:
        raise ValueError(
            f"childhood_under_20 no longer copies childhood_under_15 ({differing} "
            f"of {u20.height} cells differ): review the §4b mask"
        )
    return u20.height


def null_childhood_under_20(
    gold: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL the 515 rate, CI and count (a copy of 516); keep rows and trend."""
    rows = check_childhood_copy(gold)
    is_u20 = pl.col("cancer_site") == CHILDHOOD_UNDER_20
    for col in MASKED_COLUMNS:
        n = gold.filter(is_u20 & pl.col(col).is_not_null()).height
        manifest.record_masked(
            col,
            n,
            "childhood_under_20 (515) figures repeat childhood_under_15 (516) "
            f"in all {rows} Georgia/county cells; under-20 counts cannot "
            "equal under-15 counts (publisher copy)",
            years=[YEAR],
        )
    logger.warning(f"§4b: NULLed {MASKED_COLUMNS} on {rows} {CHILDHOOD_UNDER_20} rows")
    return gold.with_columns(
        pl.when(is_u20).then(pl.lit(None)).otherwise(pl.col(c)).alias(c)
        for c in MASKED_COLUMNS
    )


# =============================================================================
# 10. Pipeline
# =============================================================================


def read_bronze(manifest: TransformManifest) -> pl.DataFrame:
    """All 606 exports -> one raw frame (Georgia + counties), checked."""
    raw = pl.concat(
        [read_file(p, manifest) for p in check_bronze_files()], how="diagonal"
    )
    manifest.add_note(
        "bronze_marker_counts",
        marker_counts(raw, [c for c in MARKER_COLUMNS if c in raw.columns], MARKERS),
    )
    raw = drop_us_rows(raw, manifest)
    check_geography(raw)
    check_rural_urban(raw, manifest)
    return raw


def build_gold(raw: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    parsed = parse_metrics(raw)
    check_trend_labels(parsed)
    gold = to_gold_frame(map_categoricals(parsed, manifest))
    assert_no_natural_key_collisions(
        gold, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (each file is one unique combination
    # listing each county once); keep the published count if a key repeats.
    gold = deduplicate_by_levels(gold, DEDUP_KEYS, sort_col=CASES)
    gold = null_aggregate_geography(
        gold,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return gold.sort(
        "cancer_site", "stage", "demographic", "sex", "county_fips", nulls_last=False
    )


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "New cancer cases in Georgia and each of its 159 counties, "
            f"{WINDOW_TEXT} pooled: the age-adjusted incidence rate per "
            "100,000 with its 95% confidence interval, the average annual "
            "number of cases, and either the recent 5-year trend of the rate "
            "or the share of cases diagnosed at late stage, by cancer site "
            "(22 sites and all sites), race/ethnicity, sex and stage (all "
            "stages or late stage), from NCI and CDC's State Cancer Profiles "
            "(Georgia Comprehensive Cancer Registry data)."
        ),
        title="Cancer Incidence",
        summary=(
            "New cancer cases per 100,000 residents (age-adjusted) in each "
            f"Georgia county by site, race, sex and stage, {WINDOW_TEXT} "
            "average."
        ),
        columns=COLUMNS,
        source=(
            "National Cancer Institute and Centers for Disease Control and "
            "Prevention, State Cancer Profiles: Incidence Rate Report for "
            f"Georgia by County, {WINDOW_TEXT} (CSV exports, one per cancer "
            "site, race/ethnicity, sex and stage); Georgia rows from the "
            "Georgia Comprehensive Cancer Registry, SEER November 2025 "
            "submission. Retrieved 2026-10-24"
        ),
        source_url=INCD_PAGE,
        update_frequency="annual",
        year_range=(YEAR, YEAR),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        dependent_filters=DEPENDENT_FILTERS,
        non_additive=NON_ADDITIVE,
        year_meaning=YEAR_MEANING,
        year_window=YEAR_WINDOW,
        # Suppressed cells are NULL; no zero is ever published.
        suppressed_to_null=True,
        search_aliases={
            "en": [
                "new cancer cases",
                "cancer diagnoses",
                "cancer rates",
                "late stage cancer",
                "breast cancer",
                "lung cancer",
                "prostate cancer",
                "colon cancer",
                "cancer registry",
                "childhood cancer",
            ],
            "es": [
                "casos nuevos de cáncer",
                "diagnósticos de cáncer",
                "cáncer de mama",
                "cáncer de pulmón",
                "cáncer de próstata",
                "cáncer de colon",
                "cáncer en etapa tardía",
                "registro de cáncer",
                "cáncer infantil",
                "tasas de cáncer",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    manifest.add_note("not_in_gold", NOT_IN_GOLD)
    manifest.add_note(
        "window",
        f"{WINDOW_TEXT} pooled; year = {YEAR} (end year) on every row",
    )

    gold = build_gold(read_bronze(manifest), manifest)
    gold = null_childhood_under_20(gold, manifest)
    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(gold, required_non_null=["year", *CATEGORICALS])

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract()

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height} rows")


if __name__ == "__main__":
    main()
