"""Transform CDC PLACES' social-needs measures into health_related_social_needs.

Model-based estimates of how many adults in each Georgia county and 2020
census tract face health-related social needs: CDC PLACES' seven
Health-Related Social Needs measures (``categoryid`` SOCLNEED), 2025 release,
all modeled from BRFSS 2023.

- ``lack_of_social_emotional_support`` (EMOTIONSPT): sometimes, rarely or
  never gets the social and emotional support needed (current).
- ``food_insecurity`` (FOODINSECU): food bought did not last and no money to
  get more, always, usually or sometimes in the past 12 months.
- ``received_food_stamps`` (FOODSTAMP): received food stamps (SNAP) in the
  past 12 months.
- ``housing_insecurity`` (HOUSINSECU): not able to pay the mortgage, rent or
  utility bills in the past 12 months.
- ``lack_of_reliable_transportation`` (LACKTRPT): lack of reliable
  transportation kept the adult from appointments, work or daily needs in the
  past 12 months.
- ``loneliness`` (LONELINESS): always, usually or sometimes feels lonely
  (current).
- ``utility_shutoff_threat`` (SHUTUTILITY): an electric, gas, oil or water
  company threatened to shut off service in the past 12 months.

All seven come from BRFSS's optional Social Determinants and Health Equity
module, which CDC models only for states that asked it (Georgia did in 2023:
CDC's "BRFSS Modules Used by State", 2023). Every measure covers all adults 18
and older and has one BRFSS year (2023), so the topic has a single ``year``.

Bronze: the shared ``data/bronze/health/cdc_places/places/`` (this topic has
no bronze directory of its own; its ``topic-status.yaml`` entry lists that
one in ``bronze:``), the 2025 release's tract (``cwsq-ngmh``) and county
(``swc5-untb``) CSVs, Georgia rows (structure doc there; catalog entry B1 of
``docs/health-data-sources.md``). SOCLNEED is published at tract level in
this release: 19,488 tract rows (2,784 tracts x 7, crude only) and 2,226
county rows (159 counties x 7 x crude + age-adjusted), no footnotes.

Shared helper: everything the PLACES category topics share is in
``src/etl/health/cdc_places/_places.py`` (reused unchanged): the release pin,
the 40-measure vocabulary with CDC names, populations and BRFSS years
(checked against every bronze row), the all-string read with its
stop-the-run guards (columns, Georgia/BRFSS/percent, codes, footnotes,
NULL/non-numeric/off-scale values, duplicates, geography against both
dimensions), the category filter, the crude + age-adjusted pivot and /100
scaling, the full-grid coverage check, and the contract's column
declarations, quality checks, ``non_additive``, ``year_meaning``,
``limitations`` and ``usage`` prose (``CATEGORY_PROSE["SOCLNEED"]``). This
file pins its category's measures and year, adds the social-needs
definitions and caveats to the prose, and runs the standard pipeline.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED into one topic per CDC category; this is family 4, "adult
health-related social need"): every row is one modeled estimate of the share
of adults with the measure. ``measure`` is a grain categorical with no total
(``non_additive``: shares of different needs never add, and one adult can
face several); the confidence bounds and the age-adjusted estimate are
same-event variants of the crude estimate (criterion 4). Receiving food
stamps is help received rather than an unmet need, but CDC files it in this
category and the catalog keeps CDC's categories; the prose states its
direction.

Key metric (§4c) and layout, shared by every PLACES topic (``_places``):
wide, one row per ``year`` x geography x ``measure``. Key metric
``pct_adults``, the crude prevalence (``proportion``, CDC's percent / 100),
with its published 95% interval (``pct_adults_ci_lower`` / ``_ci_upper``);
``pct_adults_age_adjusted`` and its interval beside it on county rows only
(NULL on tract rows, with a ``null_meaning``: CDC publishes age-adjusted
prevalence for counties only). Why crude: tracts carry only crude prevalence
and tract detail is the reason PLACES exists, so an age-adjusted key metric
would be NULL on 95% of rows. No ``metric_component`` (modeled estimates; CDC
publishes no counts, and the Census populations in bronze are context, not
denominators) and no ``pooled_rates``.

Conventions (``src/etl/health/CLAUDE.md``):

- Key columns ``year``, ``county_fips``, ``tract_geoid``; exactly one
  geography is set per row (county rows -> ``counties.parquet``, tract rows
  -> ``tracts.parquet`` via ``HEALTH_DETAIL_LEVEL_FILES``). No state row: the
  source has none and modeled prevalences are never aggregated into one.
- ``year`` is the BRFSS survey year the estimates are modeled from (2023 for
  all seven), from the one 2025 release; ``year_meaning`` says so. The
  ``year`` description does not pair "N-year" with "overlap" (Data Talk's ACS
  survey wording).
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
model output, preserved (tract food stamps up to 75.1%, food insecurity up to
67.7%): the per-measure ranges are on the manifest
(``social_need_measure_ranges``).

Quality checks (§15b): the shared PLACES set (``_places.quality_checks``):
crude and age-adjusted estimates inside their 95% intervals; age-adjusted
columns present on every county row and NULL on every tract row; the crude
estimate and interval on every row; one geography key per row (no state
row); each measure in its BRFSS year (2023); every county with all 7
measures; every published tract (2,784, none of the 12 water / special-use
tracts) with all 7 measures; year >= 2000. No social-needs-specific
invariant exists beyond these: no measure is a subset or complement of
another (housing_insecurity's "utility bills" overlaps
utility_shutoff_threat, but neither implies the other, so no inequality
holds between the two shares).

Usage:
    uv run python -m src.etl.health.cdc_places.health_related_social_needs.transform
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

TOPIC = "health_related_social_needs"
CATEGORY_ID = "SOCLNEED"  # CDC's "Health-Related Social Needs" category
BRONZE_DIR = places.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/health_related_social_needs")

# This topic's measures as the 2025 release serves them: CDC id -> (gold
# value, BRFSS year). Pinned here so a change to the shared vocabulary that
# would rename or re-date a served value stops this run. All seven are
# BRFSS 2023 (the Social Determinants and Health Equity module).
EXPECTED_MEASURES: dict[str, tuple[str, int]] = {
    "EMOTIONSPT": ("lack_of_social_emotional_support", 2023),
    "FOODINSECU": ("food_insecurity", 2023),
    "FOODSTAMP": ("received_food_stamps", 2023),
    "HOUSINSECU": ("housing_insecurity", 2023),
    "LACKTRPT": ("lack_of_reliable_transportation", 2023),
    "LONELINESS": ("loneliness", 2023),
    "SHUTUTILITY": ("utility_shutoff_threat", 2023),
}
# Gold rows per detail level: 2,784 tracts x 7 measures (19,488 tract bronze
# rows, crude only); 159 counties x 7 measures (the 2,226 county bronze rows
# are crude + age-adjusted pairs). One year, so per level = per level x year.
EXPECTED_ROWS = {"tract": 2784 * 7, "county": 159 * 7}
YEAR = 2023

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

# CDC's PLACES measure definitions for the seven social-needs measures
# (https://www.cdc.gov/places/measure-definitions/health-related-social-needs.html),
# in plain words. Every measure is a BRFSS self-report and covers all adults.
MEASURE_DEFINITIONS: dict[str, str] = {
    "lack_of_social_emotional_support": (
        "adults who say they sometimes, rarely or never get the social and "
        "emotional support they need, of all adults (current, not a past-year "
        "window; 'sometimes' counts, so the share is large)"
    ),
    "food_insecurity": (
        "adults who say the food they bought always, usually or sometimes did "
        "not last and they had no money to get more, in the past 12 months, of "
        "all adults. One survey question, not the U.S. Department of "
        "Agriculture's household food security scale, so it does not match "
        "USDA's food insecurity rates"
    ),
    "received_food_stamps": (
        "adults who say they received food stamps (SNAP, the Supplemental "
        "Nutrition Assistance Program, on an EBT card) in the past 12 months, "
        "of all adults. Help received, a marker of low income, not an unmet "
        "need; a self-report, so it does not match SNAP program counts"
    ),
    "housing_insecurity": (
        "adults who say they were not able to pay their mortgage, rent or "
        "utility bills at some time in the past 12 months, of all adults. CDC "
        "notes it is not a full measure of housing instability: it leaves out "
        "housing quality, crowding, safety and frequent moves"
    ),
    "lack_of_reliable_transportation": (
        "adults who say a lack of reliable transportation kept them from "
        "medical appointments, meetings, work or getting things needed for "
        "daily living in the past 12 months, of all adults"
    ),
    "loneliness": (
        "adults who say they always, usually or sometimes feel lonely, of all "
        "adults (current, not a past-year window; 'sometimes' counts, so the "
        "share is large)"
    ),
    "utility_shutoff_threat": (
        "adults who say an electric, gas, oil or water company threatened to "
        "shut off their service at some time in the past 12 months, of all "
        "adults"
    ),
}

DIRECTION_TEXT = (
    "Direction: for every measure higher means more adults report the "
    "hardship, except received_food_stamps, where higher means more adults got "
    "SNAP benefits: a marker of low income, but help received, not an unmet "
    "need."
)

TOPIC_LIMITATIONS = (
    " All seven measures come from BRFSS's optional Social Determinants and "
    "Health Equity module, which CDC models only for states that asked it "
    "(Georgia did in 2023); a release for a year Georgia skips the module "
    "would have none of these measures. Each rests on one self-reported survey "
    "question with its own wording and time window (see measure), so the "
    "estimates do not match other sources: food_insecurity is one question, "
    "not USDA's household food security scale (or estimates built on it); "
    "received_food_stamps is adults' own report, not SNAP caseloads from "
    "program records; housing_insecurity counts only being unable to pay the "
    "mortgage, rent or utility bills (not homelessness or housing quality) "
    "and overlaps utility_shutoff_threat, since a missed utility bill can lead "
    "to a shut-off threat."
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
    """Gold rows per level equal the bronze-derived counts, all in one year."""
    got = dict(df.group_by("detail_level").len().iter_rows())
    if got != EXPECTED_ROWS:
        raise ValueError(f"gold rows per level {got} != expected {EXPECTED_ROWS}")
    years = sorted(df["year"].unique())
    if years != [YEAR]:
        raise ValueError(f"gold years {years} != expected [{YEAR}]")
    logger.info(f"Gold rows per level match the bronze counts: {got}, year {YEAR}")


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
    manifest.add_note("social_need_measure_ranges", ranges.to_dicts())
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
    """The shared PLACES declaration, with the social-needs definitions added."""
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
            "Model-based estimates of how many adults face health-related social "
            "needs in every Georgia county and census tract, from CDC PLACES "
            "(2025 release): the crude share with its 95% confidence interval for "
            "seven measures (lack of social and emotional support; food "
            "insecurity; receiving food stamps, or SNAP; housing insecurity, "
            "meaning being unable to pay the mortgage, rent or utility bills; "
            "lack of reliable transportation; loneliness; a utility company's "
            "threat to shut off service), plus the age-adjusted share for "
            "counties. Five measures cover the past 12 months; loneliness and "
            "emotional support are current. Modeled from the Behavioral Risk "
            "Factor Surveillance System survey, 2023, whose optional social "
            "determinants module Georgia asked that year."
        ),
        title="Health-Related Social Needs Among Adults",
        summary=(
            "Estimated share of adults facing food or housing insecurity, "
            "utility shut-off threats, transportation barriers or loneliness, "
            "by county and tract."
        ),
        columns=_columns(),
        source=places.source_text(CATEGORY_ID),
        source_url=places.SOURCE_URL,
        update_frequency="annual",
        year_range=(YEAR, YEAR),
        limitations=places.limitations(CATEGORY_ID, coverage) + TOPIC_LIMITATIONS,
        usage=places.usage(CATEGORY_ID) + TOPIC_USAGE,
        quality_checks=places.quality_checks(CATEGORY_ID),
        # By-measure examples, the same three every PLACES topic serves.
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
                "food insecurity",
                "housing insecurity",
                "loneliness",
                "social isolation",
                "no transportation",
                "utility shutoff",
                "social determinants of health",
                "SDOH",
                "can't pay rent",
                "food stamps",
            ],
            "es": [
                "inseguridad alimentaria",
                "inseguridad de vivienda",
                "soledad",
                "aislamiento social",
                "falta de transporte",
                "corte de servicios",
                "determinantes sociales de salud",
                "no poder pagar renta",
                "cupones de alimentos",
                "hambre",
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
