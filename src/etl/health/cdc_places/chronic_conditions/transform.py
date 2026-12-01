"""Transform CDC PLACES' health-outcome estimates into chronic_conditions.

CDC PLACES' model-based estimates of the share of adults with each of 12
chronic conditions (CDC's "Health Outcomes" category, ``categoryid``
``HLTHOUT``) for every Georgia county and 2020 census tract, from the 2025
release: crude prevalence with its 95% confidence interval on every row, and
age-adjusted prevalence with its interval on county rows.

Bronze: the shared ``data/bronze/health/cdc_places/places/`` directory
(``topic-status.yaml`` ``bronze: [health/cdc_places/places]``), files
``places_tract_2025_release_cwsq-ngmh.csv`` and
``places_county_2025_release_swc5-untb.csv`` (structure doc + catalog entry B1
of ``docs/health-data-sources.md``). Everything the PLACES category topics
share (reading, guards, release pin, measure vocabulary, reshaping, contract
pieces) lives in ``src/etl/health/cdc_places/_places.py``, written with this
transform; this file picks the category, pins its measures, years and row
counts, and emits the contract.

Measure-family verdict (§2a; the shared structure doc's Measure-Family
Assessment, SPLIT REQUIRED into one topic per PLACES category): this topic is
family 1, "adult has a chronic condition or outcome". Every row is one
estimate of one measure in one place; crude and age-adjusted prevalence are
two statistics of the same estimate (criterion 4, same-event variants), and
each 95% bound is a statistic of its estimate (criterion 4). ``measure`` is a
grain categorical with no total.

Key metric (§4c): ``pct_adults``, crude prevalence (``proportion``). It is the
only statistic CDC publishes at the tract level, which is why PLACES is on the
platform, so it is non-NULL on every row and tract and county rows compare on
one statistic; it estimates the actual share of an area's adults (burden).
``pct_adults_age_adjusted`` is the statistic for comparing counties with
different age structures, and ``usage`` says so. No ``metric_component`` (CDC
publishes no counts per estimate), no ``pooled_rates``, and no population
columns (``totalpopulation`` / ``totalpop18plus`` stay in bronze: the tracts
dimension carries 2020 population, and an estimate times a population is not
a published count). No state row: none in the source, and modeled shares are
never pooled or averaged into one.

Design decisions (orchestrator, 2026-10-28; judgment items in the run report):

1. **Wide crude + age-adjusted.** One row per year x geography x measure:
   ``pct_adults`` / ``_ci_lower`` / ``_ci_upper`` and
   ``pct_adults_age_adjusted`` / ``_ci_lower`` / ``_ci_upper``, all
   ``proportion`` (CDC's percent / 100, rounded to 3 decimals: CDC publishes
   one decimal of a percent). The age-adjusted trio is NULL on tract rows
   (CDC publishes it for counties only), with a ``null_meaning``. Each county
   age-adjusted source row is folded into its crude row's columns and
   recorded as filtered (``age_adjusted_row_pivoted_into_crude_row``).
2. **``measure``**: descriptive snake_case values for CDC's measureids
   (``_places.MEASURES``, one vocabulary for all 40 measures), in CDC's
   measureid order, which also puts a 2023 measure (``arthritis``) first as
   the default single-select. CDC's id, full name (naming the adults it
   covers) and BRFSS year are in the column description. ``non_additive``:
   declared on ``measure`` with no ``metrics`` scope although there are no
   count columns, because the shares themselves never add (one adult can
   count in several measures, and the measures cover different adults:
   ``all_teeth_lost`` adults 65+, ``high_cholesterol`` adults ever
   screened), so MCP flags a sum across measures and Data Talk splits one
   per measure, and there is no total to pin.
3. **``year``** = the BRFSS survey year each estimate is modeled from, as
   served: 2023 for 11 measures, 2022 for ``all_teeth_lost`` (asked every
   other year). ``year_meaning`` says all rows come from the 2025 release
   and that measures are compared by filtering on ``measure``, not ``year``.
   The year per measure is pinned here (``EXPECTED_MEASURE_YEARS``), checked
   on every bronze row (``_places``) and on gold (``check_gold``), and kept
   as a quality check. The ``year`` description never pairs "N-year" with
   "overlap" (that would trigger Data Talk's ACS survey wording).

Reading: ``_places.read_release`` reads both files all-string with
``read_bronze_file(..., return_loss=True)`` (read loss recorded per file),
records each file and its bronze rows per data year, and stops the run on:
a missing release file, a changed column set, any non-Georgia / non-BRFSS /
non-percent row, an unknown categoryid, measureid or datavaluetypeid, a
measure whose category, CDC labels or year differ from its pin, an
age-adjusted tract row, any non-NULL footnote (CDC's suppression marker;
none in this release), a NULL / non-numeric / off-scale (0-100) estimate or
bound, a duplicate geography x measure x value type, a tract GEOID or county
FIPS outside its dimension (or a tract whose county differs from the tracts
dimension, or a county name that differs from the counties dimension).
Other categories' rows are recorded as filtered (``other_places_category``),
so bronze = gold + filtered per year.

Coverage (``_places.check_coverage``, stops on any difference): all 159
counties x 12 measures; 2,784 of the 2,796 tracts (the 12 special-use / water
tracts have no estimate) x 12 measures, less one documented gap: tract
``13053020206`` (Fort Benning area, Chattahoochee County) has no
``all_teeth_lost`` estimate (no row; a missing estimate, never a zero). Gold:
1,908 county rows + 33,407 tract rows = 35,315; year 2022 2,942, 2023 32,373
(``EXPECTED_ROWS_*``, checked).

Dedup tie-break: a documented no-op. One release, and each file lists each
geography x measure x value type once (a repeat stops the run before the
pivot), so every gold key is built once (the collision guard and the
grain-uniqueness check confirm); ``sort_col`` = the key metric would keep the
higher crude estimate if a key ever repeated after the guards.

§4b masks: none. Every estimate and bound is a number in 0-100 and every
interval brackets its estimate (three tract stroke intervals have a bound
equal to the estimate at one decimal: rounding, preserved). An impossible
value stops the run in ``_places`` instead of being masked silently.

Quality checks authored (§15b, from ``_places.quality_checks``): crude and
age-adjusted estimates inside their own 95% intervals; the age-adjusted trio
NULL on every tract row and present on every county row; the crude trio on
every row (no suppression in this release); exactly one geography key per
row (no state row); the expected BRFSS year per measure; the full county
grid (159 x 12); the full tract grid (2,784 tracts x 12, the special-use
tracts absent, the one documented gap); year >= 2000.

Usage:
    uv run python -m src.etl.health.cdc_places.chronic_conditions.transform
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

import polars as pl

from src.etl.health.cdc_places import _places as places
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

TOPIC = "chronic_conditions"
CATEGORY_ID = "HLTHOUT"  # CDC's "Health Outcomes" category
BRONZE_DIR = places.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/chronic_conditions")

# The category's measures and the BRFSS year of each in the 2025 release:
# TEETHLOST is a question BRFSS asks every other year (2022).
EXPECTED_MEASURE_YEARS: dict[str, int] = {
    "ARTHRITIS": 2023,
    "BPHIGH": 2023,
    "CANCER": 2023,
    "CASTHMA": 2023,
    "CHD": 2023,
    "COPD": 2023,
    "DEPRESSION": 2023,
    "DIABETES": 2023,
    "HIGHCHOL": 2023,
    "OBESITY": 2023,
    "STROKE": 2023,
    "TEETHLOST": 2022,
}
# 159 counties x 12; 2,784 tracts x 12 less the one documented gap.
EXPECTED_ROWS_BY_LEVEL = {"county": 1_908, "tract": 33_407}
EXPECTED_ROWS_BY_YEAR = {2022: 2_942, 2023: 32_373}

# =============================================================================
# 2. Gold schema (shared by every PLACES category topic)
# =============================================================================

KEY_METRIC = places.KEY_METRIC
METRIC_COLUMNS = places.METRIC_COLUMNS
STANDARD_COLUMNS = places.STANDARD_COLUMNS
TARGET_TYPES = places.TARGET_TYPES
NATURAL_KEYS = places.NATURAL_KEYS
DEDUP_KEYS = places.DEDUP_KEYS

# =============================================================================
# 3. Pipeline steps
# =============================================================================


def check_measure_pins() -> None:
    """The helper's vocabulary for this category must equal this topic's pins."""
    pinned = {m.measure_id: m.year for m in places.measures_in(CATEGORY_ID)}
    if pinned != EXPECTED_MEASURE_YEARS:
        raise ValueError(
            f"{CATEGORY_ID} measures/years in _places {pinned} differ from this "
            f"topic's pins {EXPECTED_MEASURE_YEARS}"
        )


def build_gold(manifest: TransformManifest) -> pl.DataFrame:
    """Read + guard bronze, keep the category, reshape, guard keys, dedup."""
    source = places.read_release(manifest)
    category = places.select_category(source, CATEGORY_ID, manifest)
    gold = places.to_gold(category, CATEGORY_ID, manifest)
    gold = pl.concat(harmonize_columns([gold], STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        gold,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (each file lists each geography x
    # measure x value type once; a repeat stops the run in _places). Were a
    # key ever repeated, keep the higher crude estimate.
    gold = deduplicate_by_levels(gold, DEDUP_KEYS, sort_col=KEY_METRIC)
    # County rows carry no tract and tract rows no county (one key per row).
    return null_aggregate_geography(
        gold,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def check_gold(df: pl.DataFrame) -> None:
    """Stop unless gold has the pinned year per measure and the pinned counts."""
    values = places.measure_map(CATEGORY_ID)
    expected_years = {values[mid]: y for mid, y in EXPECTED_MEASURE_YEARS.items()}
    years = df.group_by("measure").agg(pl.col("year").unique().sort())
    observed_years = dict(years.iter_rows())
    wrong = {m: ys for m, ys in observed_years.items() if ys != [expected_years.get(m)]}
    if wrong or set(observed_years) != set(expected_years):
        raise ValueError(f"year per measure off its pins: {wrong or observed_years}")
    by_level = dict(df.group_by("detail_level").len().iter_rows())
    by_year = dict(df.group_by("year").len().iter_rows())
    if by_level != EXPECTED_ROWS_BY_LEVEL or by_year != EXPECTED_ROWS_BY_YEAR:
        raise ValueError(
            f"row counts {by_level} / {by_year} differ from the pinned "
            f"{EXPECTED_ROWS_BY_LEVEL} / {EXPECTED_ROWS_BY_YEAR}"
        )


# =============================================================================
# 4. Contract
# =============================================================================


def emit_contract(coverage: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    years = sorted(EXPECTED_ROWS_BY_YEAR)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "CDC PLACES model-based estimates of the share of adults with each "
            "of 12 chronic conditions and health outcomes, for every Georgia "
            "county and census tract: arthritis, high blood pressure, cancer "
            "(other than non-melanoma skin cancer), current asthma, coronary "
            "heart disease, COPD, depression, diagnosed diabetes, high "
            "cholesterol (among adults ever screened), obesity, stroke, and "
            "all teeth lost (among adults 65 and older). Crude prevalence with "
            "its 95% confidence interval for counties and tracts, and "
            "age-adjusted prevalence with its interval for counties, from "
            "CDC's 2025 release (BRFSS 2023 survey data; 2022 for teeth lost). "
            "Estimates from a statistical model, not survey counts."
        ),
        title="Chronic Conditions Among Adults",
        summary=(
            "CDC PLACES estimates of the share of adults with diabetes, "
            "obesity, high blood pressure and 9 other chronic conditions, by "
            "Georgia county and census tract."
        ),
        columns=places.column_specs(CATEGORY_ID),
        source=places.source_text(CATEGORY_ID),
        source_url=places.SOURCE_URL,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=places.limitations(CATEGORY_ID, coverage),
        usage=places.usage(CATEGORY_ID),
        quality_checks=places.quality_checks(CATEGORY_ID),
        # By-measure examples: the derived `year = <latest>` example would
        # drop the measures of the earlier BRFSS year.
        example_queries=places.example_queries(TOPIC, CATEGORY_ID),
        non_additive=places.non_additive(CATEGORY_ID),
        year_meaning=places.year_meaning(CATEGORY_ID),
        # No suppression in this release (a footnoted estimate stops the
        # run), so NULL never means "suppressed" here: only the age-adjusted
        # trio is NULL, on tract rows, by design (null_meaning says so). A 0
        # would be a real estimate rounded to 0.0%.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "chronic disease",
                "diabetes",
                "hypertension",
                "obesity",
                "asthma",
                "COPD",
                "heart disease",
                "stroke",
                "adults with cancer",
                "CDC PLACES",
            ],
            "es": [
                "enfermedades crónicas",
                "diabetes",
                "hipertensión",
                "obesidad",
                "asma",
                "EPOC",
                "enfermedad del corazón",
                "derrame cerebral",
                "cáncer en adultos",
                "CDC PLACES",
            ],
        },
    )


# =============================================================================
# 5. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    started = time.monotonic()
    check_measure_pins()
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    combined = build_gold(manifest)
    check_gold(combined)
    coverage = places.check_coverage(combined, CATEGORY_ID, manifest)
    # No §4b mask: nothing in the source is impossible on its scale (module
    # docstring); _places stops the run on an off-scale or non-numeric value.

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "measure", KEY_METRIC])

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
    logger.info(
        f"{TOPIC} transform complete: {combined.height:,} rows in "
        f"{time.monotonic() - started:.1f}s"
    )


if __name__ == "__main__":
    main()
