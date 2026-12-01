"""Transform DPH's HIV surveillance reports into people_living_with_hiv.

People with diagnosed HIV living in Georgia at the end of each year, and that
count per 100,000 residents, statewide and for each of the 159 counties, plus
statewide by race and ethnicity, 2019-2024, from the Georgia Department of
Public Health HIV Epidemiology Unit's annual "HIV Surveillance Summary
Report, Georgia".

Bronze: the shared ``data/bronze/health/dph/hiv_surveillance/`` (this topic's
``topic-status.yaml`` entry has ``bronze: [health/dph/hiv_surveillance]``):
six PDFs, one per data year, pinned to the downloader's ``HIV_REPORTS``
(structure doc there; catalog entry B4 of ``docs/health-data-sources.md``).
Read through the shared ``src/etl/health/dph/_hiv.py`` (written for both HIV
topics with ``hiv_new_diagnoses``): the county table, the state
people-with-HIV table and the general-population table of each report.

Measure-family verdict (§2a): the structure doc's Measure-Family Assessment
splits the source into two topics; this is family 2, prevalence (a person
with diagnosed HIV living in Georgia in the year). New diagnoses (family 1)
are the sibling ``hiv_new_diagnoses``. The count is the rate's numerator
(criterion 2); the race rows are a mutually exclusive split of the same
count (criterion 3).

Key metric (§4c): ``people_with_hiv_per_100k`` (``rate_per_population``),
with ``num_people_with_hiv`` (``count``) as its only ``metric_component``
(numerator). DPH prints no county population, so no population column is
derived or tagged as a denominator (a tagged per-100k denominator would also
hit the known MCP weighted_rate / Data Talk Poisson per-N bug). Flagging the
published numerator alone is §4c's rule; Data Talk then compares rate values
(WLS) instead of fitting a count model.

Rows (per year): the Georgia row, the 159 county rows, and statewide race
and ethnicity rows (6 groups + ``race_unknown`` in 2019-2021, 7 + 1 in
2022-2024): 167 rows a year in 2019-2021, 168 in 2022-2024, 1,005 in all.
2022 already splits Asian and Native Hawaiian/Pacific Islander (only
2019-2021 combine them).

Design decisions (judgment items; the run report lists them):

1. **County rows** are the county table (Table 29 in 2019-2022, Table 35 in
   2023-2024, found by content): DPH's count and published rate as printed.
   ``<5`` (1-4 people) -> count and rate NULL; ``-`` / ``--`` / ``---`` ->
   rate NULL (not calculated). Webster County's 2020 count of 3, printed
   uncensored with a rate (115.6), is kept as DPH publishes it (decided by
   Shane, 2026-10-27; pinned, any other uncensored 1-4 count stops the run);
   its rate is NULLed under decision 2.
2. **One rate rule for every year** (``_hiv.null_rates_under_rule``, as in
   the sibling ``hiv_new_diagnoses``; decided by Shane, 2026-10-28). DPH's
   footnote 2 says every year "Rates are not calculated when numerator is
   <12"; 2022-2024 apply it, but the 2019-2021 reports print county rates on
   counts under 12 anyway: 20 cells (6, 7 and 7 counties; Webster 2020's 3
   and 5-11 elsewhere). Those rates are NULLed so every year follows DPH's
   stated rule and a small county's series does not end in 2022 only
   because DPH changed practice; the counts stay. Pinned cell by cell
   (``EXPECTED_SMALL_COUNT_RATES``), recorded with
   ``manifest.record_masked`` and listed under the manifest note
   ``rates_on_counts_under_12_nulled``. The race rows (our calculation)
   already follow the rule. No PWH rate is printed on a censored count.
3. **The Georgia row** takes its count from the state people-with-HIV table
   (Table 5 in 2019-2022, Table 8 in 2023-2024; equal to the county table's
   "Georgia (Total)" row in 2023-2024, asserted) and its rate from that
   "Georgia (Total)" row in 2023-2024 (published). 2019-2022 print no
   statewide rate, so it is **our calculation**: count x 100,000 / the
   report's own Georgia population (the general-population table, Table 30
   / 31, OASIS estimates from DPH's OHIP: the rate denominator the methods
   name), rounded to 0.1 as DPH prints. The method reproduces the printed
   2023 (591.1) and 2024 (598.3) rates exactly, and the county rates imply
   populations summing to within 0.25% of that total every year (the
   counties without a rate account for the gap); both on the manifest.
   County rows never sum to the state (834 to 1,238 people a year are
   assigned to no county), so the state row is never derived from counties.
4. **Race and ethnicity, statewide only**, on the ``demographic`` FK: DPH's
   groups are CDC's mutually exclusive categories (Hispanic or Latino of any
   race; every other group non-Hispanic), the platform's convention, so no
   topic-specific column is needed (unlike the immunization topics, whose
   race groups include Hispanic people). 2019-2021 print Asian and Native
   Hawaiian/Pacific Islander combined (``asian_pacific_islander``);
   2022-2024 print them separately (``asian``, ``pacific_islander``): each
   year carries one convention, never both (§5a), and no rollup is built.
   ``race_unknown`` = the state count minus the race groups (DPH: "a small
   number of cases with missing information"; 755-936 a year), so the groups
   add up (health CLAUDE.md, Demographics); no cell is suppressed at state
   level, so the residual reveals nothing. Race rates are **our
   calculation**: count x 100,000 / the group's population in the same
   report's general-population table (asian_pacific_islander divides by
   Asian plus Native Hawaiian/Pacific Islander), rounded to 0.1, withheld
   (NULL) under 12 people as DPH withholds its own (2024 Pacific Islander:
   10), for ``multiracial`` before 2023 (no multiracial population printed)
   and for ``race_unknown``. DPH publishes no race rate to check against.
5. **Left out** (state-only breakdowns whose rows would all have a NULL key
   metric, since the report prints no population for them): gender identity,
   birth sex (2023-2024), current age group (bins change in 2023),
   transmission category (unadjusted and imputation-adjusted), and the
   people ever classified stage 3 (a subset count). A state-level sibling
   topic with a share-of-people-with-HIV key metric could serve them.
   District rows (18 a year) have no geography key (health CLAUDE.md) and
   are cross-checks only.
6. **Districts vs counties**: each district equals the sum of its counties
   where none is ``<5`` (and exceeds it by 1-4 per censored county), except
   five 2019 districts that differ by one (1-1, 4, 8-1 and 9-2 one above,
   5-1 one below), pinned. No residual over a censored county is recorded.

Extraction: ``pdftotext -layout`` lines via ``_hiv`` (the immigration
domain's ``pdf_layout_lines``). Read-loss accounting: a PDF has no row count,
so raw = candidate table lines, parsed = rows parsed (equal, or the parser
stops), per report, as in ``physicians_by_specialty``. Layout era by content:
state row present (2023-2024), "Co." labels (2022), "County" labels
(2019-2021); race convention by the labels printed.

County names -> FIPS: ``_hiv.resolve_county_fips`` (the counties dimension;
" County" / " Co." and Stewart's footnote digit stripped by the parser); 159
counties a year asserted.

Dedup tie-break: a documented no-op. Every (year, county) and (year,
demographic) is built once from one report, as the collision guard and the
grain-uniqueness check confirm; ``sort_col="num_people_with_hiv"`` would keep
the larger count if a key ever repeated.

§4b masks: none. Every count is a non-negative integer, every rate
non-negative, and Webster 2020's count is a decided keep, not a defect. (The
rate-rule NULLs of decision 2 are a harmonization to DPH's stated rule, not
§4b, but are recorded the same way.)

Multiracial caveat: the multiracial rate (our calculation, 2023-2024) is the
highest race rate, perhaps because case reports and the Census-based
population classify race differently (our reading, not DPH's; 2023: 5.7% of
people with HIV, 2.1% of the population). ``limitations`` says so inside
Data Talk's cut; the run checks both facts (``check_multiracial_caveat``)
and the cut (``_check_data_talk_cut``).

Quality checks authored (§15b): 159 county rows and one Georgia row a year;
county rows carry only ``demographic = 'all'``; race groups plus
``race_unknown`` sum to the Georgia count; one Asian/Pacific Islander
convention per year (combined through 2021, split from 2022); a NULL count
has a NULL rate; a published count of 1-4 only at the pinned Webster cell;
in every year and on every row, a published rate only on a count of 12 or
more (or a real 0); every count of 12+ has a rate except the documented race
gaps; county counts sum to less than the state; zero count exactly when the
rate is zero; year >= 2000; tract_geoid always NULL.

Usage:
    uv run python -m src.etl.health.dph.people_living_with_hiv.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.health.dph._hiv import (
    BRONZE_DIR,
    NUM_GEORGIA_COUNTIES,
    POPULATION_RACE_LABELS,
    RATE_MIN_COUNT,
    SOURCE_URL,
    STATE_RACE_LABELS,
    CountyTable,
    StateTableRow,
    check_district_sums,
    county_fips_declaration,
    district_county_sums,
    find_table,
    null_rates_under_rule,
    parse_count,
    parse_county_table,
    per_100k,
    read_population_table,
    read_state_table,
    report_lines,
    report_paths,
    require_pdftotext,
    resolve_county_fips,
    shared_quality_checks,
    tract_geoid_declaration,
)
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

TOPIC = "people_living_with_hiv"
GOLD_DIR = Path("data/gold/health/people_living_with_hiv")

ALL = "all"
RACE_UNKNOWN = "race_unknown"

# State people-with-HIV totals as printed (Table 5 / 8; the structure doc's
# Summary). The county table's 2023-2024 "Georgia (Total)" row must match.
STATE_PWH_TOTALS: dict[int, int] = {
    2019: 58_594, 2020: 59_949, 2021: 61_518,
    2022: 63_984, 2023: 65_195, 2024: 66_898,
}  # fmt: skip
# DPH's printed statewide rates (county table "Georgia (Total)", 2023-2024):
# the published rate is kept, and our method must reproduce it exactly.
PUBLISHED_STATE_RATES: dict[int, float] = {2023: 591.1, 2024: 598.3}
# Districts whose printed PWH total differs from their (uncensored) county sum.
DISTRICT_PINNED_DIFFS: dict[int, dict[str, int]] = {
    2019: {"1-1": 1, "4": 1, "5-1": -1, "8-1": 1, "9-2": 1},
}
# Uncensored PWH counts of 1-4 (a decided keep: Shane, 2026-10-27).
UNCENSORED_SMALL_COUNTS: dict[tuple[int, str], int] = {(2020, "Webster"): 3}
# FIPS of each pinned county above, for the contract check that allows a
# 1-4 count only there (checked against the dimension in build_gold).
UNCENSORED_SMALL_COUNT_FIPS: dict[str, str] = {"Webster": "13307"}
# County rates DPH printed on counts under 12 (2019-2021; none from 2022),
# NULLed under DPH's stated rule (decision 2). Pinned cell by cell; the
# per-year tally is quoted in LIMITATIONS, so a change stops the run.
EXPECTED_SMALL_COUNT_RATES: dict[int, tuple[str, ...]] = {
    2019: ("Baker", "Glascock", "Quitman", "Schley", "Taliaferro", "Towns"),
    2020: (
        "Baker", "Glascock", "Quitman", "Schley", "Taliaferro", "Towns",
        "Webster",
    ),
    2021: ("Baker", "Clay", "Glascock", "Pike", "Schley", "Taliaferro", "Towns"),
}  # fmt: skip
_SMALL_TALLIES = [str(len(v)) for _, v in sorted(EXPECTED_SMALL_COUNT_RATES.items())]
SMALL_COUNT_TALLY = f"{', '.join(_SMALL_TALLIES[:-1])} and {_SMALL_TALLIES[-1]}"
# The multiracial caveat in LIMITATIONS: the multiracial rate is the highest
# race rate in every year it has one, and in this year multiracial people
# are these shares (%, to 0.1) of people with HIV and of the population.
# Checked against the run (check_multiracial_caveat).
MULTIRACIAL_SHARE_YEAR = 2023
MULTIRACIAL_PCT_OF_PWH = 5.7
MULTIRACIAL_PCT_OF_POPULATION = 2.1
# State total minus the 18 district rows: people with HIV assigned to no
# county or district. Quoted in LIMITATIONS: a change stops the run.
UNASSIGNED_PWH: dict[int, int] = {
    2019: 911, 2020: 875, 2021: 980, 2022: 908, 2023: 1_238, 2024: 834,
}  # fmt: skip

# The race groups each report prints (§5a/§5b: combined Asian/Pacific
# Islander through 2021, split from 2022; never both in a year).
COMBINED_RACES = (
    "black", "white", "hispanic", "native_american",
    "asian_pacific_islander", "multiracial",
)  # fmt: skip
SPLIT_RACES = (
    "black", "white", "hispanic", "asian", "native_american",
    "pacific_islander", "multiracial",
)  # fmt: skip
EXPECTED_RACES: dict[int, tuple[str, ...]] = {
    2019: COMBINED_RACES, 2020: COMBINED_RACES, 2021: COMBINED_RACES,
    2022: SPLIT_RACES, 2023: SPLIT_RACES, 2024: SPLIT_RACES,
}  # fmt: skip
# Served enum order: the total first (the serving layer's default pin).
DEMOGRAPHIC_ORDER = [
    ALL, "black", "white", "hispanic", "asian", "pacific_islander",
    "asian_pacific_islander", "native_american", "multiracial", RACE_UNKNOWN,
]  # fmt: skip
# Population-table groups a race row divides by (the combined bucket sums
# the two printed populations).
POPULATION_COMPONENTS: dict[str, tuple[str, ...]] = {
    "asian_pacific_islander": ("asian", "pacific_islander"),
}
# Missing race (DPH's methods: "<2 percent" of cases).
MAX_RACE_UNKNOWN_SHARE = 0.02
# The state table's column percent is printed to 0.1 (0 decimals in 2019's
# Total row): half a unit plus float slack. It checks the parse of each race
# count against the printed total.
PCT_TOLERANCE = 0.05 + 1e-9
# Except in 2019 and 2020, whose breakdown sections do not reconcile with the
# printed total (age groups sum to 111 and 112 more people; the percents
# divide by a base about 0.2% above the total, e.g. 2019 Black 39,848 = 67.9%,
# not 68.0%): pinned looser tolerance, the deviation recorded.
PCT_TOLERANCE_BY_YEAR: dict[int, float] = {2019: 0.25, 2020: 0.25}
# County rates x their counts imply populations that sum to within this band
# of the population table's Georgia total (counties without a rate are the
# only gap; rounding of the printed rate the rest).
IMPLIED_POPULATION_BAND = (0.995, 1.0005)

# State people-with-HIV table: the all-persons table, not a by-group sibling.
PWH_TABLE_INCLUDE = ("WITHHIV", "EVERSTAGE3")
PWH_TABLE_EXCLUDE = (
    "MALE", "CISGENDER", "TRANSGENDER", "BLACK", "WHITE", "HISPANIC", "LATINO",
)  # fmt: skip
PWH_TABLE_RACE_SECTIONS = ("Race/Ethnicity", "Race and Ethnicity")
PWH_TABLE_COLUMNS = 4  # PWH N, %, ever stage 3 N, %
# The county table's column header sits within this many lines above its
# first row (2019: a title, blank lines and a two-line header).
HEADER_SEARCH_LINES = 15

# =============================================================================
# 2. Gold schema
# =============================================================================

COUNT = "num_people_with_hiv"
RATE = "people_with_hiv_per_100k"
METRIC_COLUMNS = [COUNT, RATE]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    "demographic",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    COUNT: pl.Int64,
    RATE: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "demographic"]
DEDUP_KEYS = {
    "county": ["year", "county_fips", "demographic"],
    "state": ["year", "demographic"],
}

# =============================================================================
# 3. Contract prose
# =============================================================================

# Data Talk reads only the start of `limitations`, cut at the last full stop
# before character 500: the must-see caveats come first, in whole sentences,
# and the lead must end before then (checked in _check_data_talk_cut()).
LIMITATIONS_LEAD = (
    "People in correctional facilities and Stewart County's immigration "
    "detention facility are included and can inflate those counties' rates. "
    "County rows sum to less than the state: 834 to 1,238 people a year are "
    "assigned to no county. Statewide 2019-2022 and all race rates are our "
    "calculation. The multiracial rate is the highest race rate, perhaps "
    "because case reports and Census-based population figures classify race "
    f"differently ({MULTIRACIAL_SHARE_YEAR}: {MULTIRACIAL_PCT_OF_PWH}% of "
    f"people with HIV, {MULTIRACIAL_PCT_OF_POPULATION}% of residents): read "
    "it with care."
)
LIMITATIONS = (
    LIMITATIONS_LEAD
    + " "
    # --- below Data Talk's cut ---
    + "Rates are per 100,000 residents. Counts are DPH's surveillance counts "
    "of people diagnosed with HIV by "
    "December 31 of the year, not known to have died, whose most recent "
    "address is in Georgia, wherever they were diagnosed ('persons living "
    "with HIV' in 2019-2020, 'persons with HIV' in 2021, 'people with HIV' "
    "from 2022; treated as one measure). DPH censors counts of 1 to 4 "
    "(printed '<5'): count and rate are NULL, never 0, and are never backed "
    "out of a total. Webster County's 2020 count of 3 was printed "
    "uncensored and is kept as published; the rate printed with it is NULL "
    "under the rule that follows. DPH calculates no rate on a count under 12 "
    "(its stated rule, printed '-', '--' or '---'), applied in its reports "
    "from 2022; the 2019-2021 reports printed county rates on counts under "
    f"12 anyway ({SMALL_COUNT_TALLY} counties), and those are NULL here "
    "too, so every year follows the same rule. Our calculation, from DPH's "
    "counts and population: count x 100,000 / the "
    "report's own Georgia population (its general-population table, OASIS "
    "estimates for the year, the denominator DPH's methods name), rounded "
    "to 0.1 as DPH prints; it reproduces DPH's printed 2023 (591.1) and 2024 "
    "(598.3) statewide rates exactly. Race rows are statewide only and use "
    "the group's population from the same table; DPH publishes no race rate. "
    "A race rate is withheld under 12 people (DPH's rule), for multiracial "
    "before 2023 (no multiracial population printed) and for race_unknown "
    "(the statewide count minus the race groups: people with no race "
    "recorded). In the 2019 and 2020 reports DPH's breakdowns do not "
    "reconcile exactly with its printed total (the age groups sum to about "
    "110 more people), so race_unknown is approximate in those years. Race "
    "in surveillance comes from case reports, population "
    "race from Census-based estimates. 2019-2021 combine Asian and Native "
    "Hawaiian/Pacific Islander (asian_pacific_islander); 2022-2024 split "
    "them (asian, pacific_islander): never add or compare across the "
    "change. Each report is a snapshot (DPH does not revise earlier years) "
    "and is re-issued when corrected (2019-2021 in December 2023; 2023 in "
    "March 2026). tract_geoid is always NULL."
)

USAGE = (
    "Star-schema fact table at state and county grain. Join the counties "
    "dimension on county_fips (NULL on state rows); tract_geoid is always "
    "NULL. Pin demographic = 'all' for totals: county rows carry only 'all', "
    "and the race rows are statewide. Within a year the race groups and "
    "race_unknown add up to the Georgia count. No county population is "
    "published, so county rates cannot be pooled across counties or years: "
    "compare the "
    "published rates, never an average of county rates as a state figure "
    "(use the Georgia row). In a small county a few people move the rate a "
    "lot. Read directly with DuckDB over Parquet."
)

_COUNT_NULL = (
    "1 to 4 people, censored by DPH (printed '<5'); a zero is printed and served as 0."
)
_RATE_NULL = (
    "No rate. County rows: DPH calculates none under 12 people, so the "
    f"county had 1 to 11 (or a censored 1 to 4, {COUNT} NULL). The "
    "2019-2021 rates DPH printed on counts under 12 are NULL here too, so "
    "every year follows the same rule. Race rows: withheld under 12 people "
    "(DPH's rule), multiracial before 2023 (DPH printed no multiracial "
    "population) and race_unknown (no population). Never a zero."
)

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2024,
        "description": (
            "Calendar year of the count: people diagnosed with HIV by "
            "December 31 of the year, not known to have died, whose most "
            "recent address on record is in Georgia (DPH's annual HIV "
            "Surveillance Summary Report for the year)."
        ),
    },
    county_fips_declaration(),
    tract_geoid_declaration(),
    {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "validValues": DEMOGRAPHIC_ORDER,
        "example": "black",
        "short_description": "Race and ethnicity (statewide rows only), or all.",
        "description": (
            "Race and ethnicity (FK to the demographics dimension, category "
            "race), statewide rows only; county rows are all. hispanic is "
            "Hispanic or Latino of any race; black, white, asian, "
            "pacific_islander, asian_pacific_islander, native_american and "
            "multiracial are non-Hispanic (CDC's mutually exclusive "
            "categories, as DPH prints them). asian_pacific_islander is "
            "2019-2021 only, when DPH combined Asian and Native "
            "Hawaiian/Pacific Islander; asian and pacific_islander are "
            "2022-2024 only. race_unknown is the statewide count minus the "
            "race groups (no race recorded), so the groups add up to all."
        ),
    },
    {
        "name": COUNT,
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "label": "People with HIV",
        "example": 16975,
        "null_meaning": _COUNT_NULL,
        "description": (
            "People with diagnosed HIV whose most recent address is in the "
            "county (or Georgia) at the end of the year, as DPH prints them: "
            "the county table's N on county rows; the state people-with-HIV "
            "table (Table 5 in 2019-2022, Table 8 in 2023-2024) on state "
            "rows, its total equal to the county table's Georgia (Total) in "
            "2023-2024; race_unknown is the total minus the race groups. "
            "Includes people in correctional facilities and the Stewart "
            "County immigration detention facility. County rows add up to "
            "less than the state row. The numerator of "
            f"{RATE}."
        ),
    },
    {
        "name": RATE,
        "type": "float64",
        "unit": "rate_per_population",
        "key_metric": True,
        "label": "People with HIV per 100,000 Residents",
        "example": 598.3,
        "null_meaning": _RATE_NULL,
        "short_description": (
            "People with diagnosed HIV per 100,000 residents. NULL under 12 "
            "people (DPH's rule; the rates DPH's 2019-2021 reports printed on "
            "smaller counts are removed). Georgia 2019-2022 and race rows: our "
            "calculation from DPH's counts and population."
        ),
        "description": (
            "People with diagnosed HIV per 100,000 residents, to 0.1. County "
            "rows: DPH's published rate (its OHIP population estimate for "
            "the year as denominator), NULL on every count under 12 (DPH's "
            "stated rule; the rates its 2019-2021 reports printed on such "
            "counts are removed, so every year follows one rule). Georgia "
            "row: DPH's printed "
            "rate in 2023 and 2024; for 2019-2022, which print none, our "
            "calculation, the count x 100,000 / the report's printed Georgia "
            "population (its general-population table), a method that "
            "reproduces the 2023 and 2024 printed rates exactly. Race rows: "
            "our calculation the same way with the group's printed "
            "population (asian_pacific_islander: Asian plus Native "
            "Hawaiian/Pacific Islander). Correctional and immigration "
            "detention facilities inflate some county rates (Stewart "
            "County)."
        ),
    },
]


# §15b invariants. From _hiv's shared set, the three that fit this shape (the
# others assume 160 rows a year, no published count of 1-4 and a rate on every
# state row: this topic has race rows, Webster 2020's 3 and race_unknown).
_SHARED_CHECK_NAMES = (
    "zero_count_exactly_when_rate_zero",
    "year_not_before_2000",
    "tract_geoid_always_null",
)
_SHARED_CHECKS = [
    c for c in shared_quality_checks(COUNT, RATE) if c["name"] in _SHARED_CHECK_NAMES
]
_FIRST_SPLIT_YEAR = min(y for y, r in EXPECTED_RACES.items() if r == SPLIT_RACES)
_FIRST_MULTIRACIAL_POPULATION_YEAR = 2023
# Race rows with no printed population (no rate by construction).
_NO_POPULATION = (
    f"demographic = '{RACE_UNKNOWN}' OR (demographic = 'multiracial' AND "
    f"year < {_FIRST_MULTIRACIAL_POPULATION_YEAR})"
)
QUALITY_CHECKS: list[dict] = [
    *_SHARED_CHECKS,
    {
        "name": "one_georgia_row_and_159_county_rows_per_year",
        "description": (
            "Each year has exactly one Georgia all-races row and one row "
            f"for each of the {NUM_GEORGIA_COUNTIES} counties (DPH's "
            "county table prints every county)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(*) FILTER (WHERE county_fips IS NULL AND demographic"
            f" = '{ALL}') AS s, COUNT(DISTINCT county_fips) AS c,"
            " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS cr"
            " FROM {object} GROUP BY year)"
            f" WHERE s <> 1 OR c <> {NUM_GEORGIA_COUNTIES}"
            f" OR cr <> {NUM_GEORGIA_COUNTIES}"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rows_all_races_only",
        "description": (
            f"Race rows are statewide only: every county row has demographic = '{ALL}'."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL"
            f" AND demographic <> '{ALL}'"
        ),
        "mustBe": 0,
    },
    {
        "name": "race_groups_sum_to_georgia_count",
        "description": (
            "Each year the statewide race groups plus race_unknown add up "
            f"exactly to the Georgia {COUNT} (race_unknown is the "
            "remainder; groups are mutually exclusive)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year,"
            f" SUM({COUNT}) FILTER (WHERE demographic <> '{ALL}') AS g,"
            f" MAX({COUNT}) FILTER (WHERE demographic = '{ALL}') AS t"
            " FROM {object} WHERE county_fips IS NULL GROUP BY year)"
            " WHERE g IS DISTINCT FROM t"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_asian_pacific_islander_convention_per_year",
        "description": (
            "asian_pacific_islander (combined) appears only before "
            f"{_FIRST_SPLIT_YEAR} and asian / pacific_islander only from "
            f"{_FIRST_SPLIT_YEAR}, so no year carries both (§5a)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (demographic = 'asian_pacific_islander' AND year >="
            f" {_FIRST_SPLIT_YEAR}) OR (demographic IN ('asian',"
            f" 'pacific_islander') AND year < {_FIRST_SPLIT_YEAR})"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_count_1_to_4_only_at_pinned_cell",
        "description": (
            f"DPH censors counts of 1-4 ('<5', NULL here), so {COUNT} is "
            "never 1-4 except the pinned cells DPH printed uncensored and "
            "that are kept as published (Webster County 2020: 3)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 4"
            " AND NOT ("
            + " OR ".join(
                f"(year = {y} AND county_fips = '{UNCENSORED_SMALL_COUNT_FIPS[name]}')"
                for (y, name) in sorted(UNCENSORED_SMALL_COUNTS)
            )
            + ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "null_count_has_null_rate",
        "description": (
            f"Where {COUNT} is NULL (censored, '<5'), {RATE} is NULL too: "
            "no rate reveals a censored count."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} IS NULL AND"
            f" {RATE} IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_only_on_counts_of_12_or_more",
        "description": (
            f"In every year and on every row, a published {RATE} implies a "
            f"{COUNT} of {RATE_MIN_COUNT} or more (DPH's stated rule; the "
            "rates its 2019-2021 reports printed on smaller counts are NULL), "
            "or a real 0 with rate 0 (none so far)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {RATE} IS NOT NULL AND"
            f" NOT COALESCE({COUNT} = 0 OR {COUNT} >= {RATE_MIN_COUNT}, FALSE)"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_present_on_counts_of_12_or_more",
        "description": (
            f"Every row with {COUNT} of {RATE_MIN_COUNT} or more has a "
            "rate, except race rows with no printed population "
            "(race_unknown; multiracial before 2023)."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} >="
            f" {RATE_MIN_COUNT} AND {RATE} IS NULL AND NOT ({_NO_POPULATION})"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_counts_below_georgia_count",
        "description": (
            f"The county {COUNT} values of a year sum to less than the "
            "Georgia count (censored counties and people assigned to no "
            "county are missing from them)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year,"
            f" SUM({COUNT}) FILTER (WHERE county_fips IS NOT NULL) AS c,"
            f" MAX({COUNT}) FILTER (WHERE county_fips IS NULL AND"
            f" demographic = '{ALL}') AS s FROM {{object}} GROUP BY year)"
            " WHERE c >= s"
        ),
        "mustBe": 0,
    },
]


# =============================================================================
# 4. Reading one report
# =============================================================================


def detect_layout(table: CountyTable) -> str:
    """The county table's layout era, from its content (not the year)."""
    rows = table.rows
    if (rows["level"] == "state").any():
        return "table_with_georgia_total_row"
    county_labels = rows.filter(pl.col("level") == "county")["label"]
    if county_labels.str.contains(r"\bCo\.\d?$").all():
        return "co_labels_no_state_row"
    if county_labels.str.contains(r"\bCounty\d?$").all():
        return "county_labels_no_state_row"
    raise ValueError("County table: unrecognized layout (mixed county labels)")


def check_column_order(lines: list[str], table: CountyTable, year: int) -> str:
    """The county table's header prints new diagnoses left of people with HIV.

    ``_hiv`` reads each row as N, rate, N, rate with diagnoses first, as every
    report prints them; this is the PDF's column-coverage check (a report
    that swapped the two families would otherwise load diagnoses as people
    with HIV). The nearest header line above the first row must name
    "Diagnoses" left of "PWH" / "PLWH". Returns that header line.
    """
    window = lines[max(0, table.first_line - HEADER_SEARCH_LINES) : table.first_line]
    for line in reversed(window):
        dx = re.search(r"diagnoses", line, re.IGNORECASE)
        pwh = re.search(r"\bP(?:L)?WH\b", line)
        if dx and pwh:
            if dx.start() > pwh.start():
                raise ValueError(
                    f"{year}: county table header puts PWH first: {line!r}"
                )
            return " ".join(line.split())
    raise ValueError(f"{year}: no county-table header naming diagnoses and PWH")


def county_rows(
    table: CountyTable, year: int, manifest: TransformManifest
) -> pl.DataFrame:
    """The 159 county rows: DPH's PWH count and rate as printed, checked."""
    rows = table.rows.filter(pl.col("level") == "county")
    # A censored count never carries a printed rate in this measure.
    if rows.filter(pl.col("pwh_n_censored") & pl.col("pwh_rate").is_not_null()).height:
        raise ValueError(f"{year}: a '<5' PWH count carries a rate")

    # Uncensored 1-4 counts: only the pinned (decided) cells.
    small = rows.filter(pl.col("pwh_n").is_between(1, 4))
    found = {(year, r["county_name"]): r["pwh_n"] for r in small.to_dicts()}
    expected = {k: v for k, v in UNCENSORED_SMALL_COUNTS.items() if k[0] == year}
    if found != expected:
        raise ValueError(f"{year}: uncensored 1-4 counts {found} != pinned {expected}")

    # Rates printed on counts under 12 (2019-2021) are NULLed in build_gold
    # (null_small_count_rates, decision 2); every count of 12+ has a rate.
    missing = rows.filter(
        (pl.col("pwh_n") >= RATE_MIN_COUNT) & pl.col("pwh_rate").is_null()
    )
    if missing.height:
        raise ValueError(
            f"{year}: counts of 12+ without a rate: {missing['label'].to_list()}"
        )

    manifest.notes.setdefault("county_table_markers", {})[str(year)] = {
        "pwh_n_censored_lt5": int(rows["pwh_n_censored"].sum()),
        "pwh_rate_not_calculated": int(rows["pwh_rate_not_calculated"].sum()),
        "rate_markers_printed": sorted(
            set(rows.filter(pl.col("pwh_rate_not_calculated"))["pwh_rate_raw"])
        ),
        "counties_with_footnote": rows.filter(pl.col("footnote").is_not_null())
        .select("label", "footnote")
        .to_dicts(),
    }
    return rows.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        "county_name",
        pl.lit(ALL).alias("demographic"),
        pl.col("pwh_n").alias(COUNT),
        pl.col("pwh_rate").alias(RATE),
        pl.lit("county").alias("detail_level"),
    )


def check_districts(table: CountyTable, year: int, manifest: TransformManifest) -> None:
    """Districts vs their counties, and the people assigned to no district."""
    sums = district_county_sums(table.rows, "pwh")
    result = check_district_sums(sums, "pwh", DISTRICT_PINNED_DIFFS.get(year))
    unassigned = STATE_PWH_TOTALS[year] - int(sums["district_n"].sum())
    if unassigned != UNASSIGNED_PWH[year]:
        raise ValueError(
            f"{year}: {unassigned} PWH in no district, pinned {UNASSIGNED_PWH[year]}: "
            "update LIMITATIONS"
        )
    result["state_total_minus_district_rows"] = unassigned
    manifest.notes.setdefault("district_cross_checks", {})[str(year)] = result


def state_pwh_rows(
    lines: list[str], year: int
) -> tuple[int, list[StateTableRow], dict]:
    """The state people-with-HIV table: (Georgia total, race rows, table info)."""
    title = find_table(
        lines, "people with HIV (state)", PWH_TABLE_INCLUDE, PWH_TABLE_EXCLUDE
    )
    if str(year) not in title.text:
        raise ValueError(f"{year}: state PWH table title {title.text!r} lacks the year")
    rows = read_state_table(lines, title)
    total_row = rows[0]
    if total_row.label != "Total" or len(total_row.tokens) != PWH_TABLE_COLUMNS:
        raise ValueError(f"{year}: state PWH table starts with {total_row}")
    total = parse_count(total_row.tokens[0])
    if total != STATE_PWH_TOTALS[year]:
        raise ValueError(f"{year}: state PWH total {total} != {STATE_PWH_TOTALS[year]}")
    race = [r for r in rows if r.section in PWH_TABLE_RACE_SECTIONS]
    info = {
        "table_number": title.number,
        "title": title.text,
        "rows_read": len(rows),
        "race_section_rows": len(race),
        "section_sums_vs_total": section_sums(rows[1:]),
    }
    return total, race, info


def section_sums(rows: list[StateTableRow]) -> dict[str, int | str]:
    """Each section's count sum, for the manifest (lenient: not served).

    Evidence for the 2019-2020 sections that do not reconcile with the total;
    a section holding an unparseable count (2023 cisgender men "491,74") is
    reported as such.
    """
    sums: dict[str, int | str] = {}
    for row in rows:
        key = row.section or "(none)"
        try:
            value = parse_count(row.tokens[0])
        except ValueError:
            sums[key] = f"unparseable count {row.tokens[0]!r} ({row.label})"
            continue
        if isinstance(sums.get(key, 0), int):
            sums[key] = sums.get(key, 0) + (value or 0)
    return sums


def race_rows(
    race: list[StateTableRow],
    total: int,
    population: dict[str, int],
    year: int,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Statewide race rows (+ race_unknown) with our calculated rates."""
    labels = [r.label for r in race]
    codes = [STATE_RACE_LABELS.get(label) for label in labels]
    manifest.record_categorical(
        column="demographic",
        map_dict={
            lab: STATE_RACE_LABELS[lab] for lab in labels if lab in STATE_RACE_LABELS
        }
        | {"Total": ALL},
        bronze_series=pl.Series([*labels, "Total"]),
        gold_series=pl.Series([*codes, ALL]),
    )
    if None in codes or tuple(codes) != EXPECTED_RACES[year]:
        raise ValueError(
            f"{year}: race rows {labels} -> {codes} != {EXPECTED_RACES[year]}"
        )

    records: list[dict] = []
    tolerance = PCT_TOLERANCE_BY_YEAR.get(year, PCT_TOLERANCE)
    max_dev = 0.0
    for row, code in zip(race, codes, strict=True):
        if len(row.tokens) != PWH_TABLE_COLUMNS:
            raise ValueError(f"{year}: race row {row.label!r} tokens {row.tokens}")
        count = parse_count(row.tokens[0])
        if count is None:
            raise ValueError(f"{year}: censored statewide race count {row.label!r}")
        # The printed column percent checks the parse: count / total, to the
        # printed 0.1 (2019-2020: DPH's base differs slightly; pinned).
        dev = abs(count * 100 / total - float(row.tokens[1]))
        if dev > tolerance:
            raise ValueError(
                f"{year}: {row.label!r} {count} is not {row.tokens[1]}% of {total}"
            )
        max_dev = max(max_dev, dev)
        records.append({"demographic": code, COUNT: count})
    if (year in PCT_TOLERANCE_BY_YEAR) != (max_dev > PCT_TOLERANCE):
        raise ValueError(f"{year}: percent deviation {max_dev:.3f} vs the pinned years")

    unknown = total - sum(r[COUNT] for r in records)
    if not 0 <= unknown <= MAX_RACE_UNKNOWN_SHARE * total:
        raise ValueError(f"{year}: race_unknown {unknown} outside 0-2% of {total}")
    records.append({"demographic": RACE_UNKNOWN, COUNT: unknown})

    withheld = add_race_rates(records, population)
    manifest.notes.setdefault("race_rows", {})[str(year)] = {
        "rows": [dict(r) for r in records],
        "race_unknown": unknown,
        "rates_withheld": withheld,
        "max_abs_percent_deviation_from_count_over_total": round(max_dev, 4),
    }
    return pl.DataFrame(
        [{k: v for k, v in r.items() if k != "population"} for r in records],
        schema={"demographic": pl.Utf8, COUNT: pl.Int64, RATE: pl.Float64},
    )


def add_race_rates(records: list[dict], population: dict[str, int]) -> dict[str, str]:
    """Our rate on each race record, in place; returns why any was withheld.

    count x 100,000 / the group's printed population, to 0.1 as DPH prints;
    NULL under 12 people (DPH's rule for its own rates) or where the report
    prints no population for the group.
    """
    withheld: dict[str, str] = {}
    for r in records:
        pop = race_population(r["demographic"], population)
        r["population"] = pop
        if pop is None:
            withheld[r["demographic"]] = "no population printed"
            r[RATE] = None
        elif r[COUNT] < RATE_MIN_COUNT:
            withheld[r["demographic"]] = f"count {r[COUNT]} under {RATE_MIN_COUNT}"
            r[RATE] = None
        else:
            r[RATE] = per_100k(r[COUNT], pop)
    return withheld


def race_population(code: str, population: dict[str, int]) -> int | None:
    """The printed population a race row divides by (None: not printed)."""
    if code == RACE_UNKNOWN:
        return None
    parts = POPULATION_COMPONENTS.get(code, (code,))
    if any(p not in population for p in parts):
        return None
    return sum(population[p] for p in parts)


def read_population(
    lines: list[str], year: int, manifest: TransformManifest
) -> dict[str, int]:
    """The general-population table as ``{demographic key: N}``, checked."""
    title, printed = read_population_table(lines)
    unmapped = sorted(set(printed) - set(POPULATION_RACE_LABELS))
    if unmapped:
        raise ValueError(f"{year}: unmapped population labels {unmapped}")
    population = {POPULATION_RACE_LABELS[k]: v for k, v in printed.items()}
    if len(population) != len(printed):
        raise ValueError(f"{year}: two population labels map to one group")
    groups = sum(v for k, v in population.items() if k != ALL)
    # With a multiracial row (2023-2024) the groups partition the population
    # exactly (so OASIS's groups are mutually exclusive, AIAN non-Hispanic);
    # before it they fall short by the unprinted multiracial population.
    if "multiracial" in population and groups != population[ALL]:
        raise ValueError(
            f"{year}: population groups {groups} != total {population[ALL]}"
        )
    if groups > population[ALL]:
        raise ValueError(f"{year}: population groups exceed the total")
    manifest.notes.setdefault("population_tables", {})[str(year)] = {
        "table_number": title.number,
        "printed": printed,
        "groups_sum": groups,
        "total_minus_groups": population[ALL] - groups,
    }
    return population


def check_denominator(
    table: CountyTable,
    year: int,
    population: dict[str, int],
    manifest: TransformManifest,
) -> dict:
    """Evidence that the population table's total is DPH's rate denominator.

    The county rates imply populations (count x 100,000 / rate) that sum to
    within :data:`IMPLIED_POPULATION_BAND` of the total; where DPH prints a
    statewide rate (2023-2024), count x 100,000 / total reproduces it exactly,
    for people with HIV and for new diagnoses alike.
    """
    counties = table.rows.filter(
        (pl.col("level") == "county") & (pl.col("pwh_rate") > 0)
    )
    implied = counties.select(
        (pl.col("pwh_n") * 100_000 / pl.col("pwh_rate")).sum()
    ).item()
    ratio = implied / population[ALL]
    low, high = IMPLIED_POPULATION_BAND
    if not low <= ratio <= high:
        raise ValueError(f"{year}: implied county population ratio {ratio:.5f}")
    evidence: dict = {
        "population_total": population[ALL],
        "counties_with_rate": counties.height,
        "implied_population_of_counties_with_rate": round(implied),
        "implied_over_total": round(ratio, 5),
    }
    state = table.rows.filter(pl.col("level") == "state")
    if state.height:
        st = state.row(0, named=True)
        for measure in ("pwh", "diagnoses"):
            ours = per_100k(st[f"{measure}_n"], population[ALL])
            if ours != st[f"{measure}_rate"]:
                raise ValueError(
                    f"{year}: {measure} {st[f'{measure}_n']} / population "
                    f"{population[ALL]} -> {ours}, printed {st[f'{measure}_rate']}"
                )
            evidence[f"printed_state_{measure}_rate_reproduced"] = ours
    elif year in PUBLISHED_STATE_RATES:
        raise ValueError(f"{year}: no Georgia (Total) row, but a rate is pinned")
    manifest.notes.setdefault("rate_denominator_evidence", {})[str(year)] = evidence
    return evidence


def state_all_row(
    table: CountyTable, year: int, total: int, population: dict[str, int]
) -> pl.DataFrame:
    """The Georgia all-races row: Table 5/8 count; printed or our rate."""
    state = table.rows.filter(pl.col("level") == "state")
    if state.height:
        st = state.row(0, named=True)
        if st["pwh_n"] != total:
            raise ValueError(f"{year}: Georgia (Total) {st['pwh_n']} != table {total}")
        if st["pwh_rate"] != PUBLISHED_STATE_RATES[year]:
            raise ValueError(
                f"{year}: Georgia (Total) rate {st['pwh_rate']} not pinned"
            )
        # Published: kept as printed (check_denominator showed ours equals it).
        rate = st["pwh_rate"]
    else:
        # 2019-2022 print no statewide rate: our calculation (LIMITATIONS).
        rate = per_100k(total, population[ALL])
    return pl.DataFrame(
        {"demographic": [ALL], COUNT: [total], RATE: [rate]},
        schema={"demographic": pl.Utf8, COUNT: pl.Int64, RATE: pl.Float64},
    )


def read_report(year: int, path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """One report -> its county rows (by name) and state rows, with checks."""
    lines = report_lines(path)
    table = parse_county_table(lines, year)
    layout = detect_layout(table)
    header = check_column_order(lines, table, year)
    total, race, pwh_info = state_pwh_rows(lines, year)
    population = read_population(lines, year, manifest)

    # A PDF has no row count: raw = candidate table lines, parsed = rows
    # parsed (the parser raises on any unparsed line inside the table).
    manifest.record_read_loss(year, path.name, table.candidate_lines, table.rows.height)
    bronze_rows = table.rows.height + 1 + len(race)
    manifest.record_file(
        path,
        year,
        layout,
        bronze_rows,
        ["row label", "PWH N", "PWH Rate/100,000", "state table PWH N (Total, race)"],
    )
    manifest.record_bronze(year, bronze_rows)
    levels = dict(table.rows.group_by("level").len().iter_rows())
    manifest.record_filtered(year, levels["district"], "district_rows_no_geography_key")
    if levels.get("state"):
        manifest.record_filtered(
            year,
            levels["state"],
            "county_table_georgia_total_row_checked_against_state_table",
        )

    counties = county_rows(table, year, manifest)
    check_districts(table, year, manifest)
    evidence = check_denominator(table, year, population, manifest)
    state = pl.concat(
        [
            state_all_row(table, year, total, population),
            race_rows(race, total, population, year, manifest),
        ]
    ).with_columns(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.lit(None, dtype=pl.Utf8).alias("county_name"),
        pl.lit("state").alias("detail_level"),
    )
    manifest.notes.setdefault("reports", {})[str(year)] = {
        "file": path.name,
        "layout": layout,
        "county_table_lines": [table.first_line, table.last_line],
        "county_table_header": header,
        "county_table_rows": levels,
        "state_pwh_table": pwh_info,
        "state_total": total,
        "state_rate": float(state.filter(pl.col("demographic") == ALL)[RATE].item()),
        "state_rate_source": (
            "printed (county table Georgia (Total))"
            if levels.get("state")
            else "our calculation: total x 100,000 / population table Total"
        ),
        "implied_over_total": evidence["implied_over_total"],
    }
    logger.info(
        f"{year}: {layout}; 159 counties, {levels['district']} districts; state "
        f"{total:,} ({state.height - 1} race rows incl. race_unknown)"
    )
    return pl.concat([counties, state.select(counties.columns)], how="vertical")


# =============================================================================
# 5. Gold assembly
# =============================================================================


def build_gold(frames: list[pl.DataFrame], manifest: TransformManifest) -> pl.DataFrame:
    """Rows -> county FIPS, harmonized, collision-guarded, deduplicated."""
    rows = pl.concat(frames, how="vertical")
    counties = resolve_county_fips(
        rows.filter(pl.col("detail_level") == "county"), manifest
    )
    # The pinned uncensored cells' FIPS (used by a contract check) must be
    # what the dimension resolves for those names.
    pinned = dict(
        counties.filter(pl.col("county_name").is_in(list(UNCENSORED_SMALL_COUNT_FIPS)))
        .select("county_name", "county_fips")
        .unique()
        .iter_rows()
    )
    if pinned != UNCENSORED_SMALL_COUNT_FIPS or {
        name for _, name in UNCENSORED_SMALL_COUNTS
    } != set(UNCENSORED_SMALL_COUNT_FIPS):
        raise ValueError(
            f"UNCENSORED_SMALL_COUNT_FIPS {UNCENSORED_SMALL_COUNT_FIPS} != {pinned}"
        )
    counties = null_small_count_rates(counties, manifest)
    state = rows.filter(pl.col("detail_level") == "state").with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips")
    )
    combined = pl.concat(
        [counties.drop("county_name"), state.drop("county_name")], how="diagonal"
    ).with_columns(pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"))
    combined = pl.concat(
        harmonize_columns(
            [combined.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (each year's rows come from one
    # report, each key built once); keep the larger count if a key repeated.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=COUNT)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    check_row_counts(combined)
    return combined.sort("year", "county_fips", "demographic", nulls_last=False)


def null_small_count_rates(
    counties: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Decision 2: DPH's <12 rate rule applied to every year (pinned cells).

    The county rows' printed rates on counts of 1-11 (2019-2021 only) go
    NULL through ``_hiv.null_rates_under_rule``, the sibling's call; the
    counts stay. The cells must be exactly :data:`EXPECTED_SMALL_COUNT_RATES`.
    """
    printed = counties.filter(
        pl.col(COUNT).is_between(1, RATE_MIN_COUNT - 1) & pl.col(RATE).is_not_null()
    ).sort("year", "county_name")
    found = {
        year: tuple(group["county_name"])
        for (year,), group in printed.group_by("year", maintain_order=True)
    }
    if found != EXPECTED_SMALL_COUNT_RATES:
        raise ValueError(
            f"Rates on counts under 12 moved: {found}. Update "
            "EXPECTED_SMALL_COUNT_RATES and the prose."
        )
    # The printed values, for review (the counts are published, so neither
    # the count nor the rate reveals a censored cell).
    manifest.notes["rates_on_counts_under_12_nulled"] = {
        str(year): group.select(
            "county_name", "county_fips", pl.col(COUNT), pl.col(RATE)
        ).to_dicts()
        for (year,), group in printed.group_by("year", maintain_order=True)
    }
    # A NULL county count is always a printed '<5' (county_rows already
    # stops the run if one carries a rate, so nothing is NULLed for it).
    flagged = counties.with_columns(pl.col(COUNT).is_null().alias("_censored"))
    masked = null_rates_under_rule(
        flagged, COUNT, RATE, manifest, censored_col="_censored"
    )
    return masked.drop("_censored")


def check_multiracial_caveat(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """The facts LIMITATIONS_LEAD states about the multiracial rate.

    It is the highest race rate in every year it has one, and in
    :data:`MULTIRACIAL_SHARE_YEAR` multiracial people are the pinned shares
    of people with HIV (gold counts) and of the population (the report's
    general-population table).
    """
    race = gold.filter(
        pl.col("county_fips").is_null()
        & ~pl.col("demographic").is_in([ALL, RACE_UNKNOWN])
        & pl.col(RATE).is_not_null()
    )
    tops = (
        race.sort(RATE, descending=True).group_by("year", maintain_order=True).first()
    )
    multi_years = set(race.filter(pl.col("demographic") == "multiracial")["year"])
    top_years = set(tops.filter(pl.col("demographic") == "multiracial")["year"])
    year = MULTIRACIAL_SHARE_YEAR
    state = dict(
        gold.filter(pl.col("county_fips").is_null() & (pl.col("year") == year))
        .select("demographic", COUNT)
        .iter_rows()
    )
    pwh_pct = round(state["multiracial"] * 100 / state[ALL], 1)
    pop = {
        r["demographic"]: r["population"]
        for r in manifest.notes["race_rows"][str(year)]["rows"]
    }
    total_pop = manifest.notes["rate_denominator_evidence"][str(year)][
        "population_total"
    ]
    pop_pct = round(pop["multiracial"] * 100 / total_pop, 1)
    if (
        not multi_years
        or top_years != multi_years
        or (pwh_pct, pop_pct) != (MULTIRACIAL_PCT_OF_PWH, MULTIRACIAL_PCT_OF_POPULATION)
    ):
        raise ValueError(
            f"Multiracial caveat moved: highest race rate in {sorted(top_years)} "
            f"of {sorted(multi_years)}; {year} shares {pwh_pct}% of PWH, "
            f"{pop_pct}% of the population. Update LIMITATIONS_LEAD."
        )
    manifest.notes["multiracial_caveat"] = {
        "highest_race_rate_years": sorted(top_years),
        "share_year": year,
        "pct_of_people_with_hiv": pwh_pct,
        "pct_of_population": pop_pct,
    }


def check_row_counts(df: pl.DataFrame) -> None:
    """159 county rows + 1 + race rows (+ race_unknown) per year, as pinned."""
    got = dict(df.group_by("year").len().iter_rows())
    expected = {
        y: NUM_GEORGIA_COUNTIES + 1 + len(r) + 1 for y, r in EXPECTED_RACES.items()
    }
    if got != expected:
        raise ValueError(f"Rows per year {got} != expected {expected}")


# =============================================================================
# 6. Contract
# =============================================================================


def _check_data_talk_cut() -> None:
    """Data Talk's narrator keeps `limitations` only up to the last full stop
    before character 500 (`src/datatalk/answerer._truncate_at_sentence`,
    mirrored here, not imported: it pulls in the API). The cut must end at
    the end of LIMITATIONS_LEAD's last sentence (a decimal point such as
    "5.7" is a full stop to it) and keep the must-see caveats."""
    cap = 500
    cut = LIMITATIONS[:cap]
    dot = cut.rfind(".")
    kept = (
        LIMITATIONS
        if len(LIMITATIONS) <= cap
        else (cut[: dot + 1] if dot > cap // 2 else cut.rstrip() + "…")
    )
    missing = [
        phrase
        for phrase in (
            "correctional facilities",
            "Stewart County",
            "less than the state",
            "our calculation",
            "multiracial",
        )
        if phrase not in kept
    ]
    if kept != LIMITATIONS_LEAD or missing:
        raise ValueError(
            f"Data Talk's 500-character cut of limitations ({len(kept)} chars) "
            f"is not LIMITATIONS_LEAD ({len(LIMITATIONS_LEAD)}) or drops "
            f"{missing}; shorten LIMITATIONS_LEAD."
        )


def emit_contract(years: list[int]) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    _check_data_talk_cut()
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "People with diagnosed HIV living in Georgia at the end of each "
            "year, and that count per 100,000 residents, statewide and for "
            "each of the 159 counties, plus statewide by race and ethnicity, "
            f"{years[0]}-{years[-1]}, from the Georgia Department of Public "
            "Health's annual HIV Surveillance Summary Reports."
        ),
        title="People Living with HIV",
        summary=(
            "People with diagnosed HIV per 100,000 residents in each Georgia "
            "county and statewide (with statewide race and ethnicity), "
            f"{years[0]}-{years[-1]}."
        ),
        columns=COLUMNS,
        source=(
            "Georgia Department of Public Health, HIV Epidemiology Unit: HIV "
            "Surveillance Summary Report, Georgia, 2019-2024 (PDF; county "
            "table, state people-with-HIV table and general-population "
            "table), retrieved 2026-10-24"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        # DPH censors 1-4 as '<5' (NULL here); a printed 0 is a real zero.
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "HIV prevalence",
                "living with HIV",
                "HIV positive",
                "HIV patients",
                "AIDS cases",
                "HIV by race",
                "how many have HIV",
                "infectious disease",
                "HIV burden",
            ],
            "es": [
                "prevalencia de VIH",
                "vivir con VIH",
                "personas con VIH",
                "VIH positivo",
                "casos de SIDA",
                "VIH por raza",
                "cuántos tienen VIH",
                "enfermedad infecciosa",
                "enfermedades infecciosas",
                "carga del VIH",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    require_pdftotext()
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    paths = report_paths()
    if sorted(paths) != sorted(EXPECTED_RACES):
        raise ValueError(
            f"Report years {sorted(paths)} != pinned {sorted(EXPECTED_RACES)}"
        )
    frames = [read_report(year, path, manifest) for year, path in paths.items()]
    manifest.add_note(
        "row_accounting",
        (
            "bronze rows per report = county table rows (18 districts + 159 "
            "counties, + Georgia (Total) in 2023-2024) + the state PWH table's "
            "Total and race rows; gold = 159 counties + the Georgia row + the "
            "race rows + race_unknown (derived: total minus the race groups), so "
            "bronze - filtered + 1 = gold. Population-table rows are rate "
            "denominators, recorded under population_tables, not rows."
        ),
    )
    manifest.add_note(
        "not_in_gold",
        {
            "district rows": "no geography key (health CLAUDE.md); cross-checks only",
            "state gender identity, birth sex, current age group, transmission "
            "category (unadjusted and adjusted)": (
                "counts and column percents only, no population printed, so the "
                "key metric would be NULL on every row; candidate state-level "
                "sibling with a share-of-people-with-HIV key metric"
            ),
            "people with HIV ever stage 3 (AIDS)": "state-only subset count, no rate",
            "column percents": "derivable from the counts; used to check the parse",
            "new diagnoses": "sibling topic hiv_new_diagnoses",
            "state table misprint not read": (
                "2023 Table 8 cisgender men printed '491,74'"
            ),
        },
    )

    combined = build_gold(frames, manifest)
    # No §4b mask: every count is a non-negative integer and every rate
    # non-negative; Webster 2020's uncensored 3 is a decided keep. The
    # rate-rule NULLs (decision 2) were applied in build_gold.
    check_multiracial_caveat(combined, manifest)
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "demographic"])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(sorted(combined["year"].unique().to_list()))

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
