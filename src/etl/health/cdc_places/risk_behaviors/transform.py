"""Transform CDC PLACES' health risk behavior measures into risk_behaviors.

Model-based estimates of how many adults in each Georgia county and 2020
census tract binge drink, smoke cigarettes, get no leisure-time physical
activity or sleep too little: CDC PLACES' four Health Risk Behaviors measures
(``categoryid`` RISKBEH), 2025 release. Every measure covers all adults 18
and older.

- ``binge_drinking`` (BINGE): 5 or more drinks (men) or 4 or more (women) on
  at least one occasion in the past 30 days, BRFSS 2023.
- ``current_cigarette_smoking`` (CSMOKING): at least 100 cigarettes in their
  lifetime and smoking now, every day or some days, BRFSS 2023.
- ``no_leisure_time_physical_activity`` (LPA): no physical activity or
  exercise outside their regular job in the past month, BRFSS 2023.
- ``short_sleep_duration`` (SLEEP): usually less than 7 hours of sleep in 24
  hours, BRFSS 2022 (a question BRFSS asks every other year).

Bronze: the shared ``data/bronze/health/cdc_places/places/`` (this topic has
no bronze directory of its own; its ``topic-status.yaml`` entry lists that
one in ``bronze:``), the 2025 release's tract (``cwsq-ngmh``) and county
(``swc5-untb``) CSVs, Georgia rows (structure doc there; catalog entry B1 of
``docs/health-data-sources.md``).

Shared helper: everything the PLACES category topics share is in
``src/etl/health/cdc_places/_places.py`` (reused unchanged): the release pin,
the 40-measure vocabulary with CDC names, populations and BRFSS years
(checked against every bronze row), the all-string read with its
stop-the-run guards (columns, Georgia/BRFSS/percent, codes, footnotes,
NULL/non-numeric/off-scale values, duplicates, geography against both
dimensions), the category filter, the crude + age-adjusted pivot and /100
scaling, the full-grid coverage check, and the contract's column
declarations, quality checks, ``non_additive``, ``year_meaning``,
``limitations``, ``usage`` and RISKBEH prose (``CATEGORY_PROSE``). This file
pins its category's measures, years and row counts, adds the risk-behavior
definitions to the prose, and runs the standard pipeline.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED into one topic per CDC category; this is family 3, "adult
health-risk behavior"): every row is one modeled estimate of the share of
adults with the measure's behavior. ``measure`` is a grain categorical with
no total (``non_additive``: an adult can both smoke and binge drink, so the
shares never add); the confidence bounds and the age-adjusted estimate are
same-event variants of the crude estimate (criterion 4).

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
  three measures, 2022 for short_sleep_duration, a question BRFSS asks every
  other year), all from the one 2025 release; ``year_meaning`` says so and
  that a single-year filter drops a measure. The ``year`` description does
  not pair "N-year" with "overlap" (Data Talk's ACS survey wording).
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
(``risk_behavior_measure_ranges``), and so is how age adjustment moves each
measure in the county rows (``age_adjustment_direction``), the evidence for
the shared ``CATEGORY_PROSE['RISKBEH'].older`` wording.

Quality checks (§15b): the shared PLACES set (``_places.quality_checks``):
crude and age-adjusted estimates inside their 95% intervals; age-adjusted
columns present on every county row and NULL on every tract row; the crude
estimate and interval on every row; one geography key per row (no state
row); each measure in its BRFSS year; every county with all 4 measures; every
published tract (2,784, none of the 12 water / special-use tracts) with all 4
measures; year >= 2000. No risk-behavior invariant exists beyond these: the
four behaviors are independent events (no measure is a subset, complement
or partition of another), so there is no sum or ordering to check.

Usage:
    uv run python -m src.etl.health.cdc_places.risk_behaviors.transform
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

TOPIC = "risk_behaviors"
CATEGORY_ID = "RISKBEH"  # CDC's "Health Risk Behaviors" category
BRONZE_DIR = places.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/risk_behaviors")

# This topic's measures as the 2025 release serves them: CDC id -> (gold
# value, BRFSS year). Pinned here so a change to the shared vocabulary that
# would rename or re-date a served value stops this run.
EXPECTED_MEASURES: dict[str, tuple[str, int]] = {
    "BINGE": ("binge_drinking", 2023),
    "CSMOKING": ("current_cigarette_smoking", 2023),
    "LPA": ("no_leisure_time_physical_activity", 2023),
    "SLEEP": ("short_sleep_duration", 2022),
}
# Gold rows per detail level and per year: 2,784 tracts x 4 measures (the
# structure doc's 11,136 RISKBEH tract rows); 159 counties x 4 measures (the
# 1,272 county bronze rows are crude + age-adjusted pairs). One measure
# (short_sleep_duration) is 2022, three are 2023.
EXPECTED_ROWS_BY_LEVEL = {"tract": 2784 * 4, "county": 159 * 4}
EXPECTED_ROWS_BY_YEAR = {2022: (2784 + 159) * 1, 2023: (2784 + 159) * 3}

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

# CDC's PLACES measure definitions for the four risk behaviors
# (https://www.cdc.gov/places/measure-definitions/health-risk-behaviors.html),
# in plain words. Every measure is self-reported in BRFSS and is of all adults.
MEASURE_DEFINITIONS: dict[str, str] = {
    "binge_drinking": (
        "adults who report 5 or more drinks (men) or 4 or more drinks (women) "
        "on at least one occasion in the past 30 days, of all adults, drinkers "
        "or not; it does not convey how often or how much an adult binge drinks"
    ),
    "current_cigarette_smoking": (
        "adults who report having smoked at least 100 cigarettes in their "
        "lifetime and now smoke every day or some days, of all adults; "
        "cigarettes only (e-cigarettes and other tobacco are not counted), and "
        "it does not convey how many cigarettes an adult smokes"
    ),
    "no_leisure_time_physical_activity": (
        "adults who answered no to taking part in any physical activity or "
        "exercise, such as running, golf, gardening or walking for exercise, "
        "outside their regular job in the past month, of all adults; activity "
        "at work does not count"
    ),
    "short_sleep_duration": (
        "adults who report usually sleeping less than 7 hours in a 24-hour "
        "period, of all adults; it does not convey sleep quality or how sleep "
        "varies, for example between weekdays and weekends"
    ),
}

DIRECTION_TEXT = (
    "For every measure, a higher share means more of the area's adults report "
    "the risk behavior."
)

TOPIC_LIMITATIONS = (
    " Risk behaviors rest on self-reports in a telephone survey, which can "
    "understate behaviors such as drinking and smoking. "
    "current_cigarette_smoking counts cigarettes only, not e-cigarettes or "
    "other tobacco; no_leisure_time_physical_activity counts only activity "
    "outside work. short_sleep_duration is from BRFSS 2022 and the other "
    "three from BRFSS 2023 (see year_meaning)."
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


def check_gold(df: pl.DataFrame) -> None:
    """Stop unless each measure has its pinned year and the pinned row counts."""
    expected_years = {value: [year] for value, year in EXPECTED_MEASURES.values()}
    observed_years = dict(
        df.group_by("measure").agg(pl.col("year").unique().sort()).iter_rows()
    )
    if observed_years != expected_years:
        raise ValueError(
            f"year per measure {observed_years} differs from the pins {expected_years}"
        )
    by_level = dict(df.group_by("detail_level").len().iter_rows())
    by_year = dict(df.group_by("year").len().iter_rows())
    if by_level != EXPECTED_ROWS_BY_LEVEL or by_year != EXPECTED_ROWS_BY_YEAR:
        raise ValueError(
            f"row counts {by_level} / {by_year} differ from the pinned "
            f"{EXPECTED_ROWS_BY_LEVEL} / {EXPECTED_ROWS_BY_YEAR}"
        )
    logger.info(f"Gold rows match the bronze counts: {by_level} / {by_year}")


def note_measure_ranges(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Per-measure ranges and how age adjustment moves each measure.

    Extremes are model output preserved as published (no §4b case: every
    value is a possible share); the ranges let the review see them. The
    age-adjustment direction (county rows: age-adjusted minus crude) is the
    evidence for the shared RISKBEH ``older`` prose in the age-adjusted
    column's description.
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
    manifest.add_note("risk_behavior_measure_ranges", ranges.to_dicts())
    for row in ranges.iter_rows(named=True):
        logger.info(
            f"{row['measure']:<34} {row['detail_level']:<6} {row['year']} "
            f"rows={row['rows']:>5} {KEY_METRIC} {row['min']:.3f}-{row['max']:.3f} "
            f"(median {row['median']:.3f})"
        )
    gap = pl.col(places.AGE_ADJUSTED_METRIC) - pl.col(KEY_METRIC)
    direction = (
        df.filter(pl.col("detail_level") == "county")
        .group_by("measure")
        .agg(
            gap.median().round(3).alias("median_adjusted_minus_crude"),
            (gap > 0).sum().alias("counties_adjusted_above_crude"),
            (gap < 0).sum().alias("counties_adjusted_below_crude"),
        )
        .sort("measure")
    )
    manifest.add_note("age_adjustment_direction", direction.to_dicts())
    for row in direction.iter_rows(named=True):
        logger.info(
            f"Age adjustment, {row['measure']}: median adjusted - crude "
            f"{row['median_adjusted_minus_crude']:+.3f}; adjusted above crude in "
            f"{row['counties_adjusted_above_crude']} counties, below in "
            f"{row['counties_adjusted_below_crude']}"
        )


# =============================================================================
# 5. Contract
# =============================================================================


def _columns() -> list[dict]:
    """The shared PLACES declaration, with the risk-behavior definitions added."""
    cols = places.column_specs(CATEGORY_ID)
    by_name = {c["name"]: c for c in cols}
    # One sentence per measure: the definitions carry their own ';'.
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
    years = sorted(EXPECTED_ROWS_BY_YEAR)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Model-based estimates of how many adults binge drink, smoke "
            "cigarettes, get no leisure-time physical activity or sleep less "
            "than 7 hours, in every Georgia county and census tract, from CDC "
            "PLACES (2025 release): the crude share of adults with its 95% "
            "confidence interval for four measures (binge drinking in the past "
            "30 days; current cigarette smoking; no physical activity or "
            "exercise outside work in the past month; usually less than 7 hours "
            "of sleep), plus the age-adjusted share for counties. Modeled from "
            "the Behavioral Risk Factor Surveillance System survey, 2023 for "
            "three measures and 2022 for short sleep."
        ),
        title="Health Risk Behaviors Among Adults",
        summary=(
            "Estimated share of adults who binge drink, smoke cigarettes, get no "
            "leisure-time physical activity or sleep less than 7 hours, by "
            "county and tract."
        ),
        columns=_columns(),
        source=places.source_text(CATEGORY_ID),
        source_url=places.SOURCE_URL,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=places.limitations(CATEGORY_ID, coverage) + TOPIC_LIMITATIONS,
        usage=places.usage(CATEGORY_ID) + TOPIC_USAGE,
        quality_checks=places.quality_checks(CATEGORY_ID),
        # By-measure examples: the derived `year = <latest>` example would
        # drop short_sleep_duration (BRFSS 2022).
        example_queries=places.example_queries(TOPIC, CATEGORY_ID),
        non_additive=places.non_additive(CATEGORY_ID),
        year_meaning=YEAR_MEANING,
        # Unpinned queries default to the 159 county rows (the census
        # tract-grain precedent), not the 11,136 tract rows.
        default_detail="counties",
        # CDC suppresses nothing in Georgia's 2025 rows (the reader stops on a
        # footnoted estimate), and no estimate is 0: NULL only means
        # "age-adjusted is county-only" (null_meaning), never "suppressed".
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "smoking",
                "tobacco use",
                "binge drinking",
                "drinking too much",
                "physical inactivity",
                "lack of exercise",
                "not enough sleep",
                "sleep deprivation",
                "unhealthy habits",
                "health risks",
            ],
            "es": [
                "fumar",
                "tabaquismo",
                "consumo excesivo de alcohol",
                "beber en exceso",
                "inactividad física",
                "falta de ejercicio",
                "dormir poco",
                "privación de sueño",
                "hábitos poco saludables",
                "riesgos de salud",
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
    check_gold(gold)
    coverage = places.check_coverage(gold, CATEGORY_ID, manifest)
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
