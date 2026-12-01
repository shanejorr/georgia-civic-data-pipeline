"""Transform CDC PLACES' prevention measures into prevention_services.

Model-based estimates of how many adults in each Georgia county and 2020
census tract use preventive health care, and how many lack health insurance:
CDC PLACES' seven Prevention measures (``categoryid`` PREVENT), 2025 release.

- ``lack_of_health_insurance`` (ACCESS2): adults aged 18-64 with no current
  health insurance, BRFSS 2023. The one measure where higher is worse.
- ``taking_blood_pressure_medication`` (BPMED): adults told they have high
  blood pressure who take medicine for it, BRFSS 2023.
- ``annual_checkup`` (CHECKUP): routine checkup in the past year, BRFSS 2023.
- ``cholesterol_screening`` (CHOLSCREEN): cholesterol checked in the past 5
  years, BRFSS 2023.
- ``colorectal_cancer_screening`` (COLON_SCREEN): adults aged 45-75 screened
  within the recommended interval, BRFSS 2022.
- ``dental_visit`` (DENTAL): dentist or dental clinic in the past year,
  BRFSS 2022.
- ``mammography`` (MAMMOUSE): women aged 50-74 with a mammogram in the past 2
  years, BRFSS 2022.

Bronze: the shared ``data/bronze/health/cdc_places/places/`` (this topic has
no bronze directory of its own; its ``topic-status.yaml`` entry lists that
one in ``bronze:``), the 2025 release's tract (``cwsq-ngmh``) and county
(``swc5-untb``) CSVs, Georgia rows (structure doc there; catalog entry B1 of
``docs/health-data-sources.md``).

Shared helper: everything the PLACES category topics share is in
``src/etl/health/cdc_places/_places.py`` (written by the sibling
``chronic_conditions`` build; this transform reuses it unchanged): the
release pin, the 40-measure vocabulary with CDC names, populations and BRFSS
years (checked against every bronze row), the all-string read with its
stop-the-run guards (columns, Georgia/BRFSS/percent, codes, footnotes,
NULL/non-numeric/off-scale values, duplicates, geography against both
dimensions), the category filter, the crude + age-adjusted pivot and /100
scaling, the full-grid coverage check, and the contract's column
declarations, quality checks, ``non_additive``, ``year_meaning``,
``limitations`` and ``usage`` prose. This file pins its category's measures
and years, adds the prevention definitions to the prose, and runs the
standard pipeline.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED into one topic per CDC category; this is family 2, "adult used
a preventive service / has insurance"): every row is one modeled estimate of
the share of a measure's population with the measure. ``measure`` is a grain
categorical with no total (``non_additive``: shares of different measures
over different populations never add); the confidence bounds and the
age-adjusted estimate are same-event variants of the crude estimate
(criterion 4). Lack of insurance sits in CDC's Prevention category, so it is
kept here (the catalog keeps CDC's categories).

Key metric (§4c) and layout, shared by every PLACES topic (``_places``):
wide, one row per ``year`` x geography x ``measure``. Key metric
``pct_adults``, the crude prevalence (``proportion``, CDC's percent / 100),
with its published 95% interval (``pct_adults_ci_lower`` / ``_ci_upper``);
``pct_adults_age_adjusted`` and its interval beside it on county rows only
(NULL on tract rows, with a ``null_meaning``: CDC publishes age-adjusted
prevalence for counties only). Why crude: tracts carry only crude prevalence
and tract detail is the reason PLACES exists, so an age-adjusted key metric
would be NULL on 95% of rows; a ``prevalence_type`` grain column instead
would have no total and double every county row. No ``metric_component``
(modeled estimates; CDC publishes no counts, and the Census populations in
bronze are context, not denominators) and no ``pooled_rates``.

Conventions (``src/etl/health/CLAUDE.md``):

- Key columns ``year``, ``county_fips``, ``tract_geoid``; exactly one
  geography is set per row (county rows -> ``counties.parquet``, tract rows
  -> ``tracts.parquet`` via ``HEALTH_DETAIL_LEVEL_FILES``). No state row: the
  source has none and modeled prevalences are never aggregated into one.
- ``year`` is the BRFSS survey year each estimate is modeled from (2023 for
  four measures, 2022 for the three BRFSS asks every other year), all from
  the one 2025 release; ``year_meaning`` says so and that a single-year
  filter drops measures. The ``year`` description does not pair "N-year"
  with "overlap" (Data Talk's ACS survey wording).
- Model-based: ``limitations`` and ``usage`` say "estimate"; CDC's caution
  against program evaluation and against comparing releases is stated.
- Not carried into gold: ``totalpopulation`` / ``totalpop18plus`` (the
  dimensions carry population), ``geolocation``, names and labels.

Filters: the other five PLACES categories' rows (sibling topics) are
recorded per year as ``other_places_category``; each county's age-adjusted
row becomes the age-adjusted columns of its crude row and is recorded as
``age_adjusted_row_pivoted_into_crude_row``, so bronze = gold + filtered per
year.

Dedup tie-break: a documented no-op. The shared reader stops on any duplicate
geography x measure x value type, so every gold key is built once (the
collision guard and the grain-uniqueness check confirm); ``sort_col`` =
``pct_adults`` would keep the higher published estimate if a key repeated.

§4b masks: none. Every Georgia estimate and bound is in [0, 100] percent and
every estimate lies inside its own interval (the reader stops on an
off-scale value; a quality check keeps the interval rule). Extremes are real
model output, preserved: the per-measure ranges are on the manifest
(``prevention_measure_ranges``).

Quality checks (§15b): the shared PLACES set (``_places.quality_checks``):
crude and age-adjusted estimates inside their 95% intervals; age-adjusted
columns present on every county row and NULL on every tract row; the crude
estimate and interval on every row; one geography key per row (no state
row); each measure in its BRFSS year; every county with all 7 measures; every
published tract (2,784, none of the 12 water / special-use tracts) with all 7
measures; year >= 2000. No prevention-specific invariant exists beyond these
(no measure is a subset or complement of another).

Usage:
    uv run python -m src.etl.health.cdc_places.prevention_services.transform
"""

from __future__ import annotations

import logging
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

TOPIC = "prevention_services"
CATEGORY_ID = "PREVENT"
BRONZE_DIR = places.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/prevention_services")

# This topic's measures as the 2025 release serves them: CDC id -> (gold
# value, BRFSS year). Pinned here so a change to the shared vocabulary that
# would rename or re-date a served value stops this run.
EXPECTED_MEASURES: dict[str, tuple[str, int]] = {
    "ACCESS2": ("lack_of_health_insurance", 2023),
    "BPMED": ("taking_blood_pressure_medication", 2023),
    "CHECKUP": ("annual_checkup", 2023),
    "CHOLSCREEN": ("cholesterol_screening", 2023),
    "COLON_SCREEN": ("colorectal_cancer_screening", 2022),
    "DENTAL": ("dental_visit", 2022),
    "MAMMOUSE": ("mammography", 2022),
}
# Gold rows per detail level: 2,784 tracts x 7 measures; 159 counties x 7
# measures (the 2,226 county bronze rows are crude + age-adjusted pairs).
EXPECTED_ROWS = {"tract": 2784 * 7, "county": 159 * 7}

# =============================================================================
# 2. Gold schema (shared PLACES shape)
# =============================================================================

KEY_METRIC = places.KEY_METRIC
METRIC_COLUMNS = places.METRIC_COLUMNS
STANDARD_COLUMNS = places.STANDARD_COLUMNS
TARGET_TYPES = places.TARGET_TYPES
NATURAL_KEYS = places.NATURAL_KEYS
DEDUP_KEYS = places.DEDUP_KEYS

# =============================================================================
# 3. Topic prose (added to the shared PLACES prose)
# =============================================================================

# CDC's PLACES measure definitions for the seven prevention measures
# (https://www.cdc.gov/places/measure-definitions/), in plain words. Every
# measure is self-reported in BRFSS.
MEASURE_DEFINITIONS: dict[str, str] = {
    "lack_of_health_insurance": (
        "adults aged 18-64 with no current health insurance coverage, of all "
        "adults aged 18-64 (the measure leaves out adults 65 and older, nearly "
        "all of whom have Medicare). The one measure where higher is worse; CDC "
        "notes it may underestimate the lack of insurance"
    ),
    "taking_blood_pressure_medication": (
        "adults who have been told they have high blood pressure and currently "
        "take medicine for it, of adults told they have high blood pressure "
        "(not of all adults); it counts only people who recall the diagnosis"
    ),
    "annual_checkup": (
        "adults with a routine checkup by a doctor in the past year (not an "
        "exam for a specific injury, illness or condition), of all adults"
    ),
    "cholesterol_screening": (
        "adults who had their cholesterol checked in the past 5 years, of all "
        "adults; CDC notes the validity of this self-report can be low"
    ),
    "colorectal_cancer_screening": (
        "adults aged 45-75 with a recommended colorectal cancer screening test "
        "within its interval (for example a colonoscopy in the past 10 years or "
        "a stool test in the past year), of adults aged 45-75. The range follows "
        "the U.S. Preventive Services Task Force's 2021 change (screening from "
        "45, previously 50), so it does not compare with estimates for ages "
        "50-75 from before the change"
    ),
    "dental_visit": (
        "adults who visited a dentist or dental clinic in the past year, for any "
        "reason, of all adults"
    ),
    "mammography": (
        "women aged 50-74 with a mammogram in the past 2 years, of women aged "
        "50-74 (the Task Force's 2024 recommendation starts screening at 40; "
        "this measure still covers 50-74)"
    ),
}

DIRECTION_TEXT = (
    "Direction differs: for lack_of_health_insurance higher is worse; for the "
    "six service measures higher means more of the measure's adults got the "
    "service."
)

TOPIC_LIMITATIONS = (
    " Prevention measures rest on self-reports in a telephone survey, which "
    "can run higher than medical records for screenings and checkups (CDC "
    "notes cholesterol screening's validity can be low). Each measure also has "
    "its own time window (see measure); colorectal_cancer_screening uses the "
    "2021 screening ages, 45-75, so it is not comparable with older estimates "
    "for ages 50-75. lack_of_health_insurance is PLACES' modeled estimate from "
    "BRFSS answers; Census Bureau uninsured figures (the American Community "
    "Survey and SAHIE) come from different surveys and models and will not "
    "match it."
)

TOPIC_USAGE = " " + DIRECTION_TEXT

YEAR_MEANING = places.year_meaning(CATEGORY_ID)

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def check_measure_pins() -> None:
    """Stop unless the shared vocabulary still serves this topic's pins."""
    served = {m.measure_id: (m.value, m.year) for m in places.measures_in(CATEGORY_ID)}
    if served != EXPECTED_MEASURES:
        raise ValueError(
            f"PLACES {CATEGORY_ID} measures differ from this topic's pins: "
            f"served {served}, pinned {EXPECTED_MEASURES}"
        )
    mismatch = set(MEASURE_DEFINITIONS) ^ {v for v, _ in served.values()}
    if mismatch:
        raise ValueError(f"MEASURE_DEFINITIONS out of step with measures: {mismatch}")


def build_gold(source: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Category rows -> gold rows: pivot, harmonize, guard, dedup, geography."""
    rows = places.select_category(source, CATEGORY_ID, manifest)
    # The dropped rows are the sibling PLACES topics' categories (sample logged).
    others = source.filter(pl.col("categoryid") != CATEGORY_ID)
    logger.info(
        f"Dropped {others.height:,} rows of categories "
        f"{sorted(others['categoryid'].unique())}, e.g. measures "
        f"{sorted(others['measureid'].unique())[:5]}"
    )
    wide = places.to_gold(rows, CATEGORY_ID, manifest)
    combined = pl.concat(
        harmonize_columns(
            [wide.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["detail_level"],
    )
    # Tie-break: a no-op by construction (the shared reader stops on any
    # duplicate geography x measure x value type); were a key ever repeated,
    # keep the row with the higher published crude estimate, not an arbitrary one.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    # County rows keep tract_geoid NULL and tract rows county_fips NULL; the
    # shared domain rules keep the transform and the validator in agreement.
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def check_expected_rows(df: pl.DataFrame) -> None:
    """Gold rows per level equal the bronze-derived counts (structure doc)."""
    got = dict(df.group_by("detail_level").len().iter_rows())
    if got != EXPECTED_ROWS:
        raise ValueError(f"gold rows per level {got} != expected {EXPECTED_ROWS}")
    logger.info(f"Gold rows per level match the bronze counts: {got}")


def note_measure_ranges(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-measure and per-level range of the key metric, for the review.

    Extremes are model output preserved as published (no §4b case: every
    value is a possible share); the ranges let the review see them.
    """
    ranges = (
        df.group_by("measure", "detail_level", "year")
        .agg(
            pl.len().alias("rows"),
            pl.col(KEY_METRIC).min().alias("min"),
            pl.col(KEY_METRIC).median().alias("median"),
            pl.col(KEY_METRIC).max().alias("max"),
            pl.col(places.AGE_ADJUSTED_METRIC).median().alias("age_adjusted_median"),
        )
        .sort("measure", "detail_level")
    )
    manifest.add_note("prevention_measure_ranges", ranges.to_dicts())
    for row in ranges.iter_rows(named=True):
        logger.info(
            f"{row['measure']:<34} {row['detail_level']:<6} {row['year']} "
            f"rows={row['rows']:>5} {KEY_METRIC} {row['min']:.3f}-{row['max']:.3f} "
            f"(median {row['median']:.3f})"
        )


# =============================================================================
# 5. Contract
# =============================================================================


def _columns() -> list[dict]:
    """The shared PLACES declaration, with the prevention definitions added."""
    cols = places.column_specs(CATEGORY_ID)
    by_name = {c["name"]: c for c in cols}
    # One sentence (or two) per measure: the definitions carry their own ';'.
    definitions = " ".join(f"{v}: {d}." for v, d in MEASURE_DEFINITIONS.items())
    by_name["measure"]["description"] += f" Definitions: {definitions}"
    by_name[KEY_METRIC]["description"] += " " + DIRECTION_TEXT
    if [c["name"] for c in cols] != [
        c for c in STANDARD_COLUMNS if c != "detail_level"
    ]:
        raise ValueError("column declaration out of step with STANDARD_COLUMNS")
    return cols


def emit_contract(coverage: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Model-based estimates of how many adults use preventive health care, "
            "and how many lack health insurance, in every Georgia county and "
            "census tract, from CDC PLACES (2025 release): the crude share with "
            "its 95% confidence interval for seven measures (lack of health "
            "insurance among adults aged 18-64; taking blood pressure medication "
            "among adults with high blood pressure; a routine checkup in the past "
            "year; cholesterol screening in the past 5 years; colorectal cancer "
            "screening among adults aged 45-75; a dental visit in the past year; "
            "a mammogram in the past 2 years among women aged 50-74), plus the "
            "age-adjusted share for counties. Modeled from the Behavioral Risk "
            "Factor Surveillance System survey, 2023 for four measures and 2022 "
            "for three."
        ),
        title="Preventive Care and Health Insurance Among Adults",
        summary=(
            "Estimated share of adults with checkups, screenings, dental visits "
            "or blood pressure medication, or without health insurance, by "
            "county and tract."
        ),
        columns=_columns(),
        source=places.source_text(CATEGORY_ID),
        source_url=places.SOURCE_URL,
        update_frequency="annual",
        year_range=(2022, 2023),
        limitations=places.limitations(CATEGORY_ID, coverage) + TOPIC_LIMITATIONS,
        usage=places.usage(CATEGORY_ID) + TOPIC_USAGE,
        quality_checks=places.quality_checks(CATEGORY_ID),
        # By-measure examples: the derived `year = <latest>` example would
        # drop the measures of the earlier BRFSS year.
        example_queries=places.example_queries(TOPIC, CATEGORY_ID),
        non_additive=places.non_additive(CATEGORY_ID),
        year_meaning=YEAR_MEANING,
        # Unpinned queries default to the 159 county rows (the census
        # tract-grain precedent), not the 19,488 tract rows.
        default_detail="counties",
        # CDC suppresses nothing in Georgia's 2025 rows (the reader stops on a
        # footnoted estimate), and no estimate is 0: NULL only means
        # "age-adjusted is county-only" (null_meaning), never "suppressed".
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "uninsured adults",
                "no health insurance",
                "annual checkup",
                "doctor checkup",
                "mammograms",
                "colon cancer screening",
                "cholesterol screening",
                "dental visits",
                "blood pressure medication",
                "preventive care",
            ],
            "es": [
                "adultos sin seguro",
                "sin seguro médico",
                "asegurados y sin seguro",
                "chequeo anual",
                "chequeo médico",
                "mamografías",
                "detección cáncer de colon",
                "examen de colesterol",
                "visitas al dentista",
                "cuidado preventivo de salud",
            ],
        },
    )


# =============================================================================
# 6. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    check_measure_pins()
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # Both release files, all 40 measures, every shared guard.
    source = places.read_release(manifest)
    gold = build_gold(source, manifest)
    coverage = places.check_coverage(gold, CATEGORY_ID, manifest)
    check_expected_rows(gold)
    note_measure_ranges(gold, manifest)
    # No §4b mask: nothing is impossible on its scale (module docstring).

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(gold, required_non_null=["year", "measure", *places.CRUDE_TRIO])

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold, GOLD_DIR, STANDARD_COLUMNS, detail_level_files=HEALTH_DETAIL_LEVEL_FILES
    )
    manifest.write(GOLD_DIR)

    emit_contract(coverage)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height:,} rows")


if __name__ == "__main__":
    main()
