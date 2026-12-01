"""Transform CDC atlas stroke death rates into stroke_mortality.

Stroke (cerebrovascular disease) death rates among adults 35 and older for
Georgia and each of its 159 counties, by race/ethnicity and sex, over CDC's
seven data.cdc.gov 3-year windows (2015-2017 through 2022-2024; data.cdc.gov
has no 2020-2022 dataset; CDC posted that window only as an ArcGIS Living
Atlas layer, not read here): the age-standardized death rate per 100,000, spatially
smoothed on county rows, as CDC's Division for Heart Disease and Stroke
Prevention publishes it for its Interactive Atlas of Heart Disease and Stroke
(``docs/health-data-sources.md`` A3).

Bronze: ``data/bronze/health/cdc_atlas/stroke_mortality/``, one Georgia CSV
and one Socrata metadata JSON per window dataset
(``stroke_{start}_{end}_{id}.csv``). Everything the two atlas topics share
lives in ``src/etl/health/cdc_atlas/_atlas.py`` (written with the sibling
``heart_disease_mortality``; both import it): the window pins
(dataset id -> window, cross-checked with the downloader), the exact file set,
the reader and its checks (header with the 20 columns read required by name
and order, Georgia filter, constants ``NVSS`` / ``Cardiovascular Diseases`` /
``per 100,000 population`` / ``Sex`` / ``Race/Ethnicity`` and this topic's
``Stroke Mortality`` / ``T6``, the metadata's title, description lead and
ICD-10 codes, CDC's center year, location codes, the per-level
``data_value_type`` pins, race era, the suppression pattern, a strict numeric
parse to 0.1, the FIPS / "<name> County" check against the counties
dimension), the race and sex maps, the gold schema, ``to_gold`` (collision
guard, dedup, geography nulling), all of the contract prose (every figure in
it read from gold or bronze: ``null_meaning`` with CDC's reliability rules,
``year_meaning``, the release notes, the multiracial and suppression
sentences, ``usage``) and the shared quality checks, plus the documented
extremes check (``_atlas.check_documented_extremes``). This module adds only
what is stroke's own: its extremes pins (the zeros and the highest rate),
its quality check on the never-published groups, the OASIS cause name and
the run.

Measure-family verdict (§2a; the structure doc's assessment, SINGLE TOPIC):
one event, a stroke death (ICD-10 I60-I69, CDC's "Stroke Mortality",
``topicid`` T6) of an adult 35+, and one metric, its rate. No ischemic /
hemorrhagic subtypes, counts or intervals are in the window files.

Design (decided with the caller; the sibling reads alike):

- **Every window is served**, years 2017-2021, 2023 and 2024. ``year`` is the
  window's END year, the platform convention for pooled periods (cancer,
  ACS), not CDC's center-year label (bronze ``year`` = first window year +
  1); the file -> window -> center-year map is pinned in ``_atlas`` and any
  other file, title or center year stops the run. ``year_meaning`` names
  every window and says CDC labels it by its center year (2023 for
  2022-2024). ``limitations`` opens (inside Data Talk's ~500-character cut,
  asserted below) with the modeled estimates for adults 35+ and the shared
  years of consecutive windows. The contract ``year_window``
  (``_atlas.YEAR_WINDOW``, 3 years, overlapping) makes MCP and Data Talk name
  each rate's window and never trend the windows as annual change, in
  health wording (the ``source`` names no "N-Year Estimates" product, so it
  is never called a survey estimate; ``src/etl/health/CLAUDE.md``, Year
  semantics).
- **Rows:** Georgia (``locationid`` 13, ``data_value_type`` "Age-adjusted,
  3-year Average Rate": age-standardized, NOT smoothed) and the 159 counties
  ("Age-adjusted, Spatially Smoothed, 3-year Average Rate"), every sex x race
  cell CDC lists; ``county_fips`` NULL on the Georgia row, ``tract_geoid``
  always NULL. Bronze = gold: 23,040 rows (4 x 2,880 + 3 x 3,840), nothing
  filtered (checked).
- **Race on the ``demographic`` FK** (category race) with ``all``: Hispanic of
  any race plus non-Hispanic groups, so the groups are mutually exclusive
  (§5a). Evidence (a judgment item; the window files never say
  "non-Hispanic"): CDC's own Preventing Chronic Disease article 23_0339
  (2024, DHDSP authors, https://www.cdc.gov/pcd/issues/2024/23_0339.htm)
  describes the atlas's 2018-2020 Black and White rates as non-Hispanic
  (caller's research; not re-read in this run); the shared trends dataset's
  description (``heart_stroke_trends`` bronze metadata) lists "non-Hispanic"
  White, Black, AIAN and Asian/Pacific Islander groups and Hispanic; the
  atlas's own race filters read "white (non-Hispanic)", "black
  (non-Hispanic)" (Esri ArcNews, spring 2014). Years 2017-2020 (windows 2015-2017
  to 2018-2020): six groups, "Asian and Pacific Islander" combined ->
  ``asian_pacific_islander`` (§5b), "American Indian and Alaskan Native" ->
  ``native_american``. From 2021 (2019-2021): eight groups, ``asian`` and
  ``pacific_islander`` apart, "More than one race" -> ``multiracial``,
  "American Indian or Alaska Native" -> ``native_american``. Never both
  Asian/Pacific Islander conventions in one year: the shared quality check
  ``race_groups_follow_each_years_convention`` is the
  ``people_living_with_hiv`` ``one_asian_pacific_islander_convention_per_year``
  check and more (exact group set and all three sexes per year). The change
  is probably CDC's move from bridged-race to single-race population
  estimates (our inference from the group lists; CDC does not say), so
  race-specific rates are not directly comparable across 2020 -> 2021;
  ``limitations`` and the ``demographic`` description say so. Native
  American and Pacific Islander rates are withheld on every Georgia and
  county row in every year: rows kept, NULL (a topic quality check pins it,
  because the prose states it).
- **``sex``** is its own categorical (``all`` / ``male`` / ``female``, ``all``
  the total), crossed with race as the files are (the cancer precedent): the
  full grid, 160 places x 3 sexes x 6 or 8 race groups.
- **Key metric** ``age_adjusted_death_rate_per_100k`` (``_atlas.KEY_METRIC``,
  the sibling's and ``cancer_mortality``'s name; ``rate_per_population``, the
  per-N factor in the name): CDC's age-standardized (counties: smoothed)
  stroke death rate per 100,000 adults 35+. CDC publishes no confidence or
  credible interval (only ``data_value``), so no interval columns. No
  ``metric_component`` and no ``pooled_rates``: no deaths or population are
  published, and a smoothed rate is not deaths / population (health
  CLAUDE.md, "Age-adjusted key metrics have no metric_component").
- **Suppression inherited:** CDC's "~ Insufficient Data" cells
  (``data_value`` empty exactly where ``data_value_footnote_symbol`` is
  ``~``; any other footnote or mismatch stops the run, in ``_atlas``) stay
  NULL with a ``null_meaning`` (``_atlas.NULL_MEANING``) quoting CDC's
  reliability rules from its statistical methods page
  (https://www.cdc.gov/heart-disease-stroke-atlas/statistical-methods/index.html;
  the list itself read from the page's Wayback copy, since the live page's
  list items do not extract): a smoothed county rate needs,
  over the 3 years, at least one of >= 20 deaths in the county and its
  adjacent counties, >= 16 deaths in the county, or >= 5,000 population-years
  in the county, AND >= 6 population-years in each age group with a death,
  more population-years than deaths in each age group, and >= 100
  population-years; an unsmoothed county rate needs >= 100 population-years
  and >= 20 deaths (taken to cover the unsmoothed Georgia row: the page
  states it for counties). Never filled in, never backed out. Because the two
  rules differ,
  a county multiracial rate can be published where Georgia's is withheld
  (2021, 2023, 2024; data-derived in ``limitations``).
- **Zeros (§4b, extreme-but-conceivable, preserved):** seven published
  smoothed rates are exactly 0.0, all small Hispanic or multiracial groups
  (``ZERO_RATE_CELLS``), and 14 more are between 0 and 5. A group with no or
  almost no stroke deaths over three years can get a 0 smoothed estimate, so
  they are not impossible; they are kept as published, named in the key
  metric's description and ``limitations``, and pinned (the run stops if the
  set of zero cells changes, and a quality check keeps it on gold).
  ``zero_is_real=True``: suppression is NULL, never 0. Keeping vs NULLing the
  zeros is a judgment item. The highest rate (``HIGHEST_RATE``, Black men in
  Turner County, 2021-2023: 406.8) is documented and pinned the same way
  (the prose naming it is generated from gold).
- **Method between releases (researched):** CDC's statistical methods page
  describes one unversioned method (direct age-standardization to the 2000
  U.S. standard population; Local Empirical Bayes smoothing over adjacent
  counties; the reliability rules above); no change in standardization or
  smoothing between releases was found. Visible breaks: the race groups
  (above); the 2022-2024 dataset description gives its data source as
  "National Vital Statistics System and U.S. Census Bureau", the earlier
  ones NVSS alone (the heart disease descriptions all say NVSS); the rows of
  the five windows through 2019-2021 were last updated on data.cdc.gov in
  January-February 2025 (Socrata ``rowsUpdatedAt``; whether values changed
  cannot be told). ``_atlas.release_notes`` reads both from the metadata.
  Years 2020, 2021, 2023 and 2024 (windows 2018-2020 through 2022-2024)
  include COVID-19 pandemic years (2020-2022; ``_atlas.covid_sentence``).
- **Not in this table:** CDC's 2000-2019 trends file
  (``health/cdc_atlas/heart_stroke_trends``), a different product.
  OASIS's raw all-age cerebrovascular deaths
  (``health/oasis/deaths_by_cause_nchs_rankable``) are not comparable head to
  head (all ages, single years, unsmoothed); ``limitations`` says so.

Dedup tie-break: a documented no-op (in ``_atlas.to_gold``). Each window file
lists every location x sex x race once (checked) and each window is one gold
year, so no key repeats; ``sort_col`` is the rate (a published rate would win
over a withheld one).

§4b masks: none. Every rate is a number >= 0 published to 0.1 (checked); the
zeros and the highest rate are preserved and documented (above).

Quality checks (§15b): the shared set from ``_atlas.shared_quality_checks``
(one state + 159 county rows per year x demographic x sex; tract_geoid NULL;
the pinned end years; each year's race convention with all three sexes; the
all-race both-sexes rate published everywhere; a group's rate only where the
all-race rate is; a sex's rate only where the both-sexes rate is; rates to
0.1) plus two of this topic's: Native American and Pacific Islander rates
never published, and zero rates only at the seven documented cells
(``_atlas.extremes_quality_check``). Rates do
not add or bracket (each is age-standardized and, for counties, smoothed on
its own), so no partition or component check applies.

The prose this module once overrode (data-review-claude's fixes: the
multiracial sentence, the 2020-2022 wording, the COVID-19 years; and the
release notes, reliability rules, county-where-Georgia-withheld sentence,
race inference and "estimate" usage) moved into ``_atlas`` on 2026-10-28,
data-driven, and now serves both topics.

Usage:
    uv run python -m src.etl.health.cdc_atlas.stroke_mortality.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.cdc_atlas import _atlas
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    export_to_parquet,
    validate_output,
)
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "stroke_mortality"
SPEC = _atlas.topic_spec(TOPIC)
# Spelled out (not SPEC.bronze_dir) so the freshness gate can read it from source.
BRONZE_DIR = Path("data/bronze/health/cdc_atlas/stroke_mortality")
if BRONZE_DIR != SPEC.bronze_dir:
    raise ValueError(f"BRONZE_DIR {BRONZE_DIR} != atlas spec {SPEC.bronze_dir}")
GOLD_DIR = Path("data/gold/health/stroke_mortality")
RETRIEVED = "2026-10-24"  # bronze _provenance.md
# OASIS's NCHS rankable cause for the same ICD-10 codes (I60-I69; docs A1/A3),
# gold value cerebrovascular_diseases in deaths_by_cause_nchs_rankable.
OASIS_CAUSE = "cerebrovascular diseases"

KEY_METRIC = _atlas.KEY_METRIC
METRIC_COLUMNS = _atlas.METRIC_COLUMNS
CATEGORICALS = _atlas.CATEGORICALS
STANDARD_COLUMNS = _atlas.STANDARD_COLUMNS
EXPECTED_ROWS = 23_040  # 4 windows x 2,880 + 3 x 3,840 (structure doc)

# Bronze columns read but not stored (reason recorded on the manifest).
NOT_IN_GOLD = {
    "locationdesc": "county name: in the counties dimension (checked against it)",
    "geographiclevel": "drives detail_level (state / county)",
    "data_value_type": (
        "the method label by level (state unsmoothed, county smoothed), "
        "pinned per level and described in the contract"
    ),
    "data_value_footnote_symbol, data_value_footnote": (
        "'~' / 'Insufficient Data' exactly where data_value is empty: the "
        "NULL rate and its null_meaning carry it"
    ),
    "year": "CDC's center year: gold year is the window's end year",
    "y_lat, x_lon, geocoded_column, georeference": "centroids",
    "locationabbr, datasource, class, topic, topicid, data_value_unit, "
    "stratificationcategory1, stratificationcategory2": "constants (checked)",
}

# =============================================================================
# 2. Documented extremes (§4b: extreme-but-conceivable, preserved + pinned)
# =============================================================================

# The seven published smoothed rates of exactly 0, (year, county_fips,
# demographic, sex) -> county name. A small group with no or almost no stroke
# deaths over three years can get a 0 estimate, so they are kept as CDC
# publishes them; the run stops if the set of zero cells changes, since the
# prose below names them.
ZERO_RATE_CELLS: dict[tuple[int, str, str, str], str] = {
    (2017, "13051", "hispanic", "male"): "Chatham",  # 2015-2017
    (2017, "13127", "hispanic", "all"): "Glynn",  # 2015-2017
    (2018, "13051", "hispanic", "male"): "Chatham",  # 2016-2018
    (2020, "13153", "hispanic", "male"): "Houston",  # 2018-2020
    (2024, "13051", "multiracial", "all"): "Chatham",  # 2022-2024
    (2024, "13071", "hispanic", "male"): "Colquitt",  # 2022-2024
    (2024, "13153", "hispanic", "male"): "Houston",  # 2022-2024
}
ZERO_RATE_TEXT = (
    "seven rates are exactly 0 (Hispanic men in Chatham County, 2017 and 2018, "
    "Houston County, 2020 and 2024, and Colquitt County, 2024; Hispanic "
    "residents of Glynn County, 2017; multiracial residents of Chatham County, "
    "2024)"
)
# The highest published rate (Black men in Turner County, 2021-2023), judged
# conceivable and kept; the run stops if it moves.
HIGHEST_RATE = {
    "year": 2023,
    "county_fips": "13287",
    "demographic": "black",
    "sex": "male",
    KEY_METRIC: 406.8,
}

# =============================================================================
# 3. Quality checks (shared + stroke's own, §15b)
# =============================================================================

TOPIC_QUALITY_CHECKS = [
    {
        "name": "native_american_and_pacific_islander_rates_never_published",
        "description": (
            "CDC withholds the native_american and pacific_islander rates on "
            "every Georgia and county row in every year (too few stroke "
            "deaths and people); the contract prose says so, so a published "
            "one must update it."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE demographic IN "
            f"('native_american', 'pacific_islander') AND {KEY_METRIC} IS NOT NULL"
        ),
        "mustBe": 0,
    },
    _atlas.extremes_quality_check(ZERO_RATE_CELLS),
]

# =============================================================================
# 4. Contract
# =============================================================================


def emit_contract(gold: pl.DataFrame, extremes: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    first, last = SPEC.windows[0], SPEC.windows[-1]
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Stroke death rates among adults 35 and older in Georgia and each "
            "of its 159 counties, by race/ethnicity and sex, for CDC's 3-year "
            f"windows {first.label} through {last.label}: deaths per 100,000 a "
            "year, age-standardized and, for counties, spatially smoothed, "
            "from CDC's Interactive Atlas of Heart Disease and Stroke "
            "(National Vital Statistics System deaths)."
        ),
        title="Stroke Death Rates",
        summary=(
            "Stroke deaths per 100,000 adults 35+ (age-standardized, smoothed "
            "3-year averages) in Georgia and each county, by race and sex, "
            f"{first.label} to {last.label}."
        ),
        columns=_atlas.column_declarations(
            SPEC,
            example_rate=_atlas.state_rate(gold, last.year, "all"),
            gold=gold,
            extremes=extremes,
        ),
        source=_atlas.source_text(SPEC, RETRIEVED),
        source_url=_atlas.SOURCE_URL,
        update_frequency="annual",
        year_range=(first.year, last.year),
        limitations=_atlas.limitations(
            SPEC, gold, oasis_cause=OASIS_CAUSE, extremes=extremes
        ),
        usage=_atlas.usage_text(SPEC),
        quality_checks=_atlas.shared_quality_checks(SPEC) + TOPIC_QUALITY_CHECKS,
        year_meaning=_atlas.year_meaning(SPEC),
        year_window=_atlas.YEAR_WINDOW,
        # CDC's withheld rates are NULL; the seven published zeros are real
        # (documented extremes), never a withheld cell.
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "stroke deaths",
                "dying of stroke",
                "cerebrovascular disease",
                "stroke mortality",
                "death from stroke",
                "cardiovascular deaths",
                "CDC stroke atlas",
            ],
            "es": [
                "muertes por derrame",
                "derrame cerebral",
                "accidente cerebrovascular",
                "ACV",
                "mortalidad por derrame",
                "defunciones por derrame",
                "muerte por derrame",
                "enfermedad cerebrovascular",
                "enfermedades cardiovasculares",
            ],
        },
    )


# =============================================================================
# 5. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    manifest.add_note("not_in_gold", NOT_IN_GOLD)
    manifest.add_note(
        "year_convention",
        "year = the window's end year; CDC's year column is the center year",
    )

    raw = _atlas.read_topic(SPEC, manifest)
    gold = _atlas.to_gold(raw, manifest)
    # Bronze = gold: the Georgia filter drops nothing and no key repeats.
    bronze_rows = sum(manifest.tracker.bronze_rows_by_year.values())
    filtered = manifest.tracker.filtered_events
    if not bronze_rows == raw.height == gold.height == EXPECTED_ROWS or filtered:
        raise ValueError(
            f"Bronze {bronze_rows}, read {raw.height}, gold {gold.height} rows "
            f"(expected {EXPECTED_ROWS}); filtered {filtered}"
        )

    # No §4b mask: the zeros and the highest rate are preserved and pinned.
    extremes = _atlas.check_documented_extremes(
        SPEC,
        gold,
        zero_cells=ZERO_RATE_CELLS,
        zero_text=ZERO_RATE_TEXT,
        highest=HIGHEST_RATE,
    )
    _atlas.add_manifest_notes(manifest, gold, extremes)
    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        # Expected at 2021: the single-race era adds Pacific Islander (always
        # withheld) and multiracial (mostly withheld) cells.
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

    emit_contract(gold, extremes)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height} rows")


if __name__ == "__main__":
    main()
