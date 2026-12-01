"""Transform CDC atlas heart disease death rates into heart_disease_mortality.

Heart disease death rates among adults 35 and older for Georgia and each of
its 159 counties, by race/ethnicity and sex, over CDC's seven data.cdc.gov
3-year windows (2015-2017 through 2022-2024; data.cdc.gov has no 2020-2022
dataset; CDC posted that window only as an ArcGIS Living Atlas layer, not
read here): the age-standardized death rate per 100,000, spatially smoothed on
county rows, as CDC's Division for Heart Disease and Stroke Prevention
publishes it for its Interactive Atlas of Heart Disease and Stroke
(``docs/health-data-sources.md`` A3).

Bronze: ``data/bronze/health/cdc_atlas/heart_disease_mortality/``, one Georgia
CSV and one Socrata metadata JSON per window dataset
(``heart_disease_{start}_{end}_{id}.csv``). Everything the two atlas topics
share lives in ``src/etl/health/cdc_atlas/_atlas.py`` (written with this
transform; the sibling ``stroke_mortality`` imports it): the window pins
(dataset id -> window, cross-checked with the downloader), the exact file
set, the reader and its checks (header, Georgia filter, constants, the
metadata's title / description / ICD-10 codes, CDC's center year, location
codes and level labels, race era, the suppression pattern, a strict numeric
parse, the FIPS/name check against the counties dimension), the race and sex
maps, the gold schema, ``to_gold``, all of the contract prose (every figure
in it read from gold or bronze), the shared quality checks and the
documented-extremes check. This module adds only what is the topic's own
(title, OASIS cause name, its extremes pins and the run).

Measure-family verdict (§2a; the structure doc's assessment, SINGLE TOPIC):
one event, a heart disease death (ICD-10 I00-I09, I11, I13, I20-I51) of an
adult 35+, and one metric, its rate. The window files carry no subtype or
any-mention measures, no counts and no interval.

Design (each choice and its reason):

- **Every window is served**, years 2017-2021, 2023 and 2024. ``year`` is the
  window's END year, the platform convention for pooled periods (cancer,
  ACS), not CDC's center-year label; ``year_meaning`` names every window and
  says CDC labels it by its center year. ``limitations`` opens (inside Data
  Talk's ~500-character cut) with the two things a reader must know: the
  rates are modeled estimates (age-standardized; county rates spatially
  smoothed) for adults 35+, and the windows share two of their three years,
  so they are not an annual series. The contract ``year_window``
  (``_atlas.YEAR_WINDOW``, 3 years, overlapping) makes MCP and Data Talk name
  each rate's window and never trend the windows as annual change
  (``src/etl/health/CLAUDE.md``, Year semantics); the ``year`` description
  still never pairs an "N-year" phrase with the word for shared years, the
  ACS survey wording rule.
- **Method between releases:** every window's dataset description opens
  with the same method ("3-year average. Rates are age-standardized. County
  rates are spatially smoothed.", checked per file) and names NVSS as its
  data source, and every window's metadata gives the same ICD-10 codes; the
  unit and the per-level method labels (``data_value_type``: state
  "Age-adjusted, 3-year Average Rate", county "... Spatially Smoothed ...")
  are the same too. CDC's statistical methods page names one age standard
  (2000 U.S. population) and one smoother (Local Empirical Bayes). The one
  change found is the race groups (next item). The rows of the five windows
  through 2019-2021 were last updated on data.cdc.gov in January-February
  2025 (2015-2017 to 2018-2020 on 2025-02-11, 2019-2021 on 2025-01-30;
  Socrata ``rowsUpdatedAt``, read by ``_atlas.release_notes``); we cannot
  tell whether their values changed then. Overlapping windows move smoothly: the
  median county change of the all-race rate between windows one year apart
  is 3.0-3.7% before the race change and 4.7% into 2019-2021 (which adds
  2021, a COVID-19 year: Georgia's rate rose 345.0 -> 357.2), and 4.6%
  from 2021-2023 to 2022-2024.
- **Rows:** Georgia (``locationid`` 13, unsmoothed) and the 159 counties
  (smoothed), every sex x race cell CDC lists, withheld rates NULL. The
  Georgia rate is CDC's own, not built from counties.
- **Race on the ``demographic`` FK** (category race) with ``all``: Hispanic of
  any race plus non-Hispanic groups (CDC's atlas labels them "White
  (Non-Hispanic)", "Black (non-Hispanic)"; the trends dataset's description
  says the same; the window files themselves do not), so the groups are
  mutually exclusive (§5a). The 2015-2017 to 2018-2020 windows (years
  2017-2020) carry CDC's four bridged-race groups, "Asian and Pacific
  Islander" combined -> ``asian_pacific_islander`` (§5b); from 2019-2021
  (year 2021) the six single-race groups -> ``asian``, ``pacific_islander``,
  ``multiracial`` apart. Never both in one year (quality check), as in
  ``people_living_with_hiv``. The era is read from each file's own labels and
  checked against the pinned first single-race year.
- **``sex``** is its own column (``all``/``male``/``female``), crossed with race
  as the files are (as in the cancer topics).
- **Key metric** ``age_adjusted_death_rate_per_100k`` (``rate_per_population``),
  the name ``cancer_mortality`` uses. No ``metric_component`` and no
  ``pooled_rates``: no deaths or population are published, and a smoothed
  rate is not deaths / population. No interval is published either.
- **Suppression inherited:** CDC's "~ Insufficient Data" cells are NULL with a
  ``null_meaning`` quoting CDC's reliability rules (``_atlas.NULL_MEANING``),
  never filled in. No zero is published in this topic (pinned:
  ``ZERO_RATE_CELLS`` is empty, and the ``no_rate_is_zero`` quality check
  keeps it on gold). American Indian/Alaska Native rates are published only
  for Georgia and Rabun County, Native Hawaiian/Pacific Islander only for
  Georgia (both-sexes, 2021, 2023 and 2024); the prose reads where from gold.
- **Not in this table:** CDC's 2000-2019 trends file
  (``health/cdc_atlas/heart_stroke_trends``) is a different product (a
  Bayesian spatiotemporal model, annual, age bands 35-64 and 65+ with no 35+
  total, a 2010 standard, race not crossed with sex, credible intervals): it
  could be its own topic, never mixed into this series. OASIS's raw
  all-age heart disease deaths (``deaths_by_cause_nchs_rankable``) are not
  comparable head to head; ``limitations`` says so.

Dedup tie-break: a documented no-op. Each window file lists every location
x sex x race once (checked) and each window is one gold year, so no key
repeats; ``sort_col`` is the rate (a published rate would win).

§4b: no mask. Every rate is a positive number published to 0.1 (checked).
Extreme-but-conceivable values are preserved and documented: the lowest,
multiracial women in Cobb County, 2022-2024: 3.3 (Georgia's multiracial
rate, 40.6 against 346.4 for all races, is the lowest of any group's,
probably death certificates recording more than one race less often than
population estimates do; one county multiracial rate, DeKalb County men,
2019-2021, 368.4, is above its county's all-race rate); and the highest,
Black men in Clinch County, 2019-2021: 1,813.6 (``HIGHEST_RATE``, pinned:
the run stops if it moves).

Quality checks (§15b): the shared set from ``_atlas.shared_quality_checks``
(one state + 159 county rows per year x demographic x sex; tract_geoid
NULL; the pinned years; each year's race convention with all three sexes;
the all-race both-sexes rate published everywhere; a group's rate only where
the all-race rate is; a sex's rate only where the both-sexes rate is; rates
to 0.1) plus ``no_rate_is_zero`` (``_atlas.extremes_quality_check``). Sex
and race rates do not bracket the totals (each is
age-standardized and smoothed on its own: 103 of 3,738 cells fall outside
the male-female range), so no such check is authored.

Usage:
    uv run python -m src.etl.health.cdc_atlas.heart_disease_mortality.transform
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

TOPIC = "heart_disease_mortality"
SPEC = _atlas.topic_spec(TOPIC)
# Spelled out (not SPEC.bronze_dir) so the freshness gate can read it from source.
BRONZE_DIR = Path("data/bronze/health/cdc_atlas/heart_disease_mortality")
if BRONZE_DIR != SPEC.bronze_dir:
    raise ValueError(f"BRONZE_DIR {BRONZE_DIR} != atlas spec {SPEC.bronze_dir}")
GOLD_DIR = Path("data/gold/health/heart_disease_mortality")
RETRIEVED = "2026-10-24"  # bronze _provenance.md
# NCHS rankable cause in OASIS for the same ICD-10 codes (docs A1/A3).
OASIS_CAUSE = "Diseases of heart"

KEY_METRIC = _atlas.KEY_METRIC
METRIC_COLUMNS = _atlas.METRIC_COLUMNS
CATEGORICALS = _atlas.CATEGORICALS
STANDARD_COLUMNS = _atlas.STANDARD_COLUMNS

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

# No published rate is 0 (the prose says so; the run stops if one appears).
ZERO_RATE_CELLS: dict[tuple[int, str, str, str], str] = {}
ZERO_RATE_TEXT = ""
# The highest published rate (Black men in Clinch County, 2019-2021), judged
# conceivable and kept; the run stops if it moves.
HIGHEST_RATE = {
    "year": 2021,
    "county_fips": "13065",
    "demographic": "black",
    "sex": "male",
    KEY_METRIC: 1813.6,
}

TOPIC_QUALITY_CHECKS = [_atlas.extremes_quality_check(ZERO_RATE_CELLS)]

# =============================================================================
# 3. Contract
# =============================================================================


def emit_contract(gold: pl.DataFrame, extremes: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    first, last = SPEC.windows[0], SPEC.windows[-1]
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Heart disease death rates among adults 35 and older in Georgia "
            "and each of its 159 counties, by race/ethnicity and sex, for "
            f"CDC's 3-year windows {first.label} through {last.label}: deaths "
            "per 100,000 a year, age-standardized and, for counties, "
            "spatially smoothed, from CDC's Interactive Atlas of Heart "
            "Disease and Stroke (National Vital Statistics System deaths)."
        ),
        title="Heart Disease Death Rates",
        summary=(
            "Heart disease deaths per 100,000 adults 35+ (age-standardized, "
            "smoothed 3-year averages) in Georgia and each county, by race "
            f"and sex, {first.label} to {last.label}."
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
        # CDC's withheld rates are NULL; no zero is published here.
        suppressed_to_null=True,
        search_aliases={
            "en": [
                "heart disease deaths",
                "heart attack deaths",
                "cardiovascular deaths",
                "cardiac deaths",
                "dying of heart disease",
                "heart disease mortality",
                "death from heart disease",
                "heart health",
                "cardiovascular disease",
                "CDC heart atlas",
            ],
            "es": [
                "muertes del corazón",
                "enfermedad cardíaca",
                "enfermedades cardiovasculares",
                "infartos",
                "ataque al corazón",
                "mortalidad cardíaca",
                "defunciones cardíacas",
                "muerte por infarto",
                "salud del corazón",
                "enfermedad del corazón",
            ],
        },
    )


# =============================================================================
# 4. Pipeline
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
    # No §4b mask: the extremes are preserved and pinned.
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
