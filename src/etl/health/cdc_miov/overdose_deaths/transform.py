"""Transform CDC MIOV county rows into overdose_deaths.

Unintentional or undetermined drug overdose deaths among the residents of
each of Georgia's 159 counties, calendar years 2019-2024: CDC's crude death
rate per 100,000 (observed, or a Bayesian model estimate with its 95%
credible interval where the county had 1-9 deaths), the number of deaths,
and CDC's modeled-rate flag.

Bronze: the shared directory ``data/bronze/health/cdc_miov/miov_county/``
(``topic-status.yaml`` ``bronze: [health/cdc_miov/miov_county]``), one dated
Socrata snapshot of ``psx4-wq38`` (Georgia rows, every county x intent x
period) plus its metadata JSON (structure doc + catalog entry F1 of
``docs/health-data-sources.md``). Only the ``intent == "Drug_OD"`` rows are
this topic; the other five intents feed the sibling topics
(``suicide_deaths``, ``homicide_deaths``, ``firearm_deaths``). Reading,
parsing, the source-pattern checks, the gold names and most contract pieces
are shared with them in ``src/etl/health/cdc_miov/_miov.py`` (written with
``suicide_deaths`` the same day; used here as is); this file picks the
intent, pins its snapshot, and writes the overdose prose.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED into four topics, this one family 1): one event, an
unintentional or undetermined drug overdose death. The key metric is the
crude death rate; ``num_deaths`` is its numerator in substance (criterion 2;
see below); the credible-interval bounds and the modeled flag describe how
the same rate was produced (criterion 4).

Key metric (§4c): ``death_rate_per_100k`` (``rate_per_population``). No
``metric_component`` and no ``pooled_rates``: CDC publishes no population,
and on modeled rows the rate is a model estimate, not deaths / population,
so tagging ``num_deaths`` as the numerator would have Data Talk test the
rate as a Poisson count ratio it is not (and a derived population
denominator is a known mishandled pattern). ``limitations`` and ``usage``
say rates cannot be pooled across counties from this table.

Design decisions (judgment items; the run report lists them):

1. **Trailing 12 months not served** (``_miov.drop_trailing_window``, the
   decision shared by the four MIOV topics): ``period == "TTM"`` rows
   (Drug_OD's window April 2025 to March 2026, as of 2026-10-13) are left
   out of gold. ``year`` is the calendar year in the health domain and the
   window is neither 2025 nor 2026; CDC replaces the rows monthly, so a
   served copy would go stale while sitting as the latest point of a series
   of final years; and a no-total ``period_type`` would force a
   single-select in the Data Explorer. The dropped rows are recorded as
   filtered under the year the window ends (2026), with a
   ``trailing_12_months_not_served`` note (window, data_as_of, rows);
   ``year`` and ``limitations`` name the window.
2. **Counts of 1-9 are NULL.** ``count_sup == "1-9"`` -> ``num_deaths``
   NULL with a ``null_meaning``; never backed out of anything. No state row
   is built by summing counties (it would undercount and hide the
   suppressed cells; health CLAUDE.md "never undo a publisher's
   suppression"). ``zero_is_real`` stays true: CDC publishes 0 as a real
   zero (rate 0.0, observed). The NULL is unambiguous (``1-9`` is the
   county file's only non-number), so no separate range flag is carried:
   ``rate_modeled`` is true exactly on those rows (a quality check).
3. **``-999`` is NULL** in rate and interval (always together; only on 1-9
   rows): CDC's MIOV data dictionary labels it "Unstable Rate", a modeled
   rate CDC flags as unstable and does not publish (the shared ``_miov``
   wording). 30 Drug_OD county-years 2019-2024, counted per year on the
   manifest (``source_nulls``), with a ``null_meaning``. A sentinel, not a
   §4b impossible value.
4. **The modeled flag** (``rate_m``, a float string) is ``rate_modeled``, a
   boolean outside the grain (``exclude_from_grain``; the DPH immunization
   Flag precedent). The 95% credible interval is split into
   ``death_rate_per_100k_ci_lower`` / ``_ci_upper`` (``rate_per_population``),
   NULL on observed rates (CDC gives none) and on ``-999`` rows; their
   descriptions get a sentence naming them a model estimate's interval.
5. **Rates as published.** Socrata prints binary floats
   (``9.699999999999999``); the helper rounds to CDC's 0.1 after checking
   the difference is float noise only.
6. **Crude rates, one population.** The rates are crude per 100,000 (not
   age-adjusted): ``_miov.implied_population_check`` (written here, moved to
   the helper 2026-10-28 and shared with ``firearm_deaths``) shows that
   wherever a county-year has two or more intents with observed rates, the
   populations they imply agree (manifest note
   ``implied_population_consistency``).
7. **OASIS** (``limitations``): MIOV counts unintentional and undetermined
   overdoses by county of residence; Georgia DPH's OASIS counts all four
   intents (adds drug suicides and assaults), publishes age-adjusted rates,
   drug types and demographics, and has final 2025. The two also process
   death records separately, so MIOV is usually a little lower but not
   always: Fulton 2024 MIOV 222, OASIS 229 (catalog F1); Fulton 2021 MIOV
   263, OASIS 255 (OASIS bronze; data-review-claude Fix 1). MIOV values
   pinned below. Never compared head to head.
   MIOV's ICD-10 definition is in CDC's data dictionary, not in bronze, so
   none is claimed here; OASIS's case definition is cited as OASIS's.
8. **Dated prose is pinned.** The snapshot date, the calendar years and
   their ``data_as_of`` are pinned (``check_snapshot_pins``); a re-pull
   that changes any of them stops the run (the cancer precedent). So are
   the values the prose quotes (Fulton 2024 and 2021, the highest rate;
   ``check_documented_values``). The trailing window is read from the data
   at run time by the helper, so its prose cannot go stale.

Dedup tie-break: a documented no-op. The snapshot holds each (county,
intent, period) once (checked on read), so every gold key is built once;
``sort_col`` = the key metric would keep the published rate over a NULL one
if a key ever repeated.

§4b masks: none. Every count is 0 or 10-302, every rate 0-76.4 and inside
its credible interval; nothing is impossible on its scale.
Extreme-but-conceivable, preserved and documented in the key metric's
description: Crisp County (13081) 2023, 76.4 per 100,000 (15 deaths), the
highest rate; ``check_documented_values`` stops the run if it moves.

Quality checks authored (§15b): the helper's shared MIOV checks (rate inside
its credible interval; ``rate_modeled`` never NULL and true exactly where
the count is withheld; the interval exactly on published modeled rates, an
observed rate never NULL; published counts 0 or at least 10; zero deaths
exactly when the rate is 0; the full 159-county grid every year; year >=
2000; county rows only). No topic-specific shape remains: one intent, no
categorical, no subset or partition.

Usage:
    uv run python -m src.etl.health.cdc_miov.overdose_deaths.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.cdc_miov import _miov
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

TOPIC = "overdose_deaths"
BRONZE_DIR = _miov.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/overdose_deaths")

INTENT = "Drug_OD"  # CDC: unintentional or undetermined drug overdose
INTENTS = [INTENT]
INTENT_MAP = {INTENT: INTENT}  # single-intent topic: no categorical
EVENT = _miov.INTENTS[INTENT]  # "unintentional or undetermined drug overdose deaths"

# The snapshot this transform's dated prose was written against. CDC edits
# the dataset in place: a re-pull stops the run until pins and prose agree.
EXPECTED_SNAPSHOT = "2026-10-24"
CALENDAR_YEARS = (2019, 2020, 2021, 2022, 2023, 2024)
EXPECTED_CALENDAR_AS_OF = "2026-05-14T00:00:00.000"
YEARS_TEXT = f"{CALENDAR_YEARS[0]}-{CALENDAR_YEARS[-1]}"

# =============================================================================
# 2. Gold schema (shared with the sibling MIOV topics; no categorical here)
# =============================================================================

KEY_METRIC = _miov.KEY_METRIC
COUNT = _miov.COUNT
FLAG = _miov.FLAG
METRIC_COLUMNS = _miov.METRIC_COLUMNS
STANDARD_COLUMNS = _miov.standard_columns(None)
TARGET_TYPES = _miov.target_types(None)
NATURAL_KEYS = _miov.natural_keys(None)
DEDUP_KEYS = _miov.dedup_keys(None)

# Values the prose quotes, pinned so a re-pull cannot leave them stale.
_DOC_KEYS = ["county_fips", "year", COUNT, KEY_METRIC]
FULTON_2024 = {"county_fips": "13121", "year": 2024, COUNT: 222, KEY_METRIC: 20.6}
OASIS_FULTON_2024 = 229  # catalog F1 (OASIS, all four intents); not in this bronze
# MIOV above OASIS (data-review-claude Fix 1): MIOV is not always the lower
# count. OASIS 255 is `dtt_mortalitydrugoverdoses` 2021, Fulton, "Drug
# Overdoses Without F-Codes" deaths (checked 2026-10-28); not read here.
FULTON_2021 = {"county_fips": "13121", "year": 2021, COUNT: 263, KEY_METRIC: 24.8}
OASIS_FULTON_2021 = 255
HIGHEST_RATE = {"county_fips": "13081", "year": 2023, COUNT: 15, KEY_METRIC: 76.4}

# =============================================================================
# 3. Contract prose
# =============================================================================

RATE_LABEL = "Unintentional or Undetermined Overdose Death Rate (per 100,000)"
RATE_NOTE = (
    " The highest is 76.4 (Crisp County, 13081, 2023: 15 deaths), preserved as "
    "published."
)
COUNT_NOTE = (
    " Not every drug overdose death: CDC's measure leaves out drug suicides "
    "and assaults (see limitations)."
)
# Appended to the shared interval descriptions: the health domain says
# "estimate" wherever a figure is model-based (src/etl/health/CLAUDE.md).
CI_ESTIMATE_NOTE = (
    " The interval belongs to CDC's model estimate (rate_modeled true), not "
    "to an observed rate."
)


def description_text() -> str:
    return (
        "Unintentional or undetermined drug overdose deaths among the "
        f"residents of each of Georgia's 159 counties, {YEARS_TEXT}: CDC's "
        "crude death rate per 100,000 residents (the observed rate, or an "
        "estimate from CDC's Bayesian model with its 95% credible interval "
        "where the county had 1-9 deaths) and the number of deaths, from "
        "CDC's Mapping Injury, Overdose, and Violence (MIOV) dashboard "
        "(National Vital Statistics System death records). Counts of 1-9 are "
        "withheld by CDC."
    )


def limitations_text(window: _miov.TtmWindow, cov: dict) -> str:
    """Topic sentences first (Data Talk grounds on a 500-character prefix)."""
    return (
        "Unintentional or undetermined drug overdose deaths only, by county of "
        "residence: not every drug overdose death. "
        f"{_miov.ESTIMATE_LEAD} Georgia DPH's OASIS drug "
        "overdose deaths also count drug suicides and assaults, and the two "
        "sources process death records separately, so the counts differ: "
        f"usually a little lower here (Fulton 2024: {FULTON_2024[COUNT]} here, "
        f"{OASIS_FULTON_2024} in OASIS) but not always (Fulton 2021: "
        f"{FULTON_2021[COUNT]} here, {OASIS_FULTON_2021} in OASIS). Never "
        "compare the two head to head or mix them in one series. "
        f"{_miov.SUPPRESSION_SENTENCE} "
        f"{_miov.MODEL_SENTENCE} {cov['rate_modeled_pct']}%% of county-years "
        f"had 1-9 deaths (a modeled estimate, or no rate on {cov['no_rate']}). "
        "So county counts do not add up to a Georgia total (no statewide row "
        "is published, and none is built here), and rates cannot be pooled "
        "or averaged across counties from this table: no population is "
        "published, and modeled estimates are not deaths divided by "
        f"population. {_miov.CRUDE_SENTENCE} Final annual data as of "
        f"{EXPECTED_CALENDAR_AS_OF[:10]}. {_miov.trailing_window_sentence(window)} "
        "CDC's measure counts deaths whose intent was unintentional or "
        "undetermined (its cause-of-death codes are in CDC's data dictionary, "
        "not in this source file). OASIS's case definition (underlying cause "
        "X40-X44, X60-X64, X85, Y10-Y14) adds intentional self-poisoning and "
        "assault by drugs, and OASIS publishes age-adjusted rates, drug types "
        "(opioids, fentanyl, heroin, methadone) and demographics, with final "
        "calendar 2025. No drug types, demographics or nonfatal overdose "
        "visits in this table. tract_geoid is always NULL."
    )


USAGE = (
    f"Compare counties or follow one county over {YEARS_TEXT} with "
    f"{KEY_METRIC}; where {FLAG} is true it is an estimate from CDC's model "
    "for a county with 1-9 deaths, best read with its 95% credible interval "
    f"({_miov.CI_LOWER}, {_miov.CI_UPPER}). Do not add or average rates "
    "across counties (no population is published); there is no Georgia total "
    f"in this table. {COUNT} adds across counties only where none is NULL "
    "(1-9). Never set beside OASIS overdose deaths as one series. Read "
    "directly with DuckDB over Parquet."
)


# =============================================================================
# 4. Pipeline steps
# =============================================================================


def check_snapshot_pins(snapshot: _miov.Snapshot, raw: pl.DataFrame) -> None:
    """Stop when the snapshot, its calendar years or their date moved.

    The contract's dated prose (limitations, the pinned values) names this
    snapshot; a re-pull must update the pins and the prose together.
    """
    calendar = raw.filter(~pl.col("is_trailing"))
    years = tuple(sorted(calendar["year"].unique().to_list()))
    as_of = sorted(calendar["data_as_of"].unique().to_list())
    if (
        snapshot.retrieved != EXPECTED_SNAPSHOT
        or years != CALENDAR_YEARS
        or as_of != [EXPECTED_CALENDAR_AS_OF]
    ):
        raise ValueError(
            f"Snapshot moved: {snapshot.retrieved} (pinned {EXPECTED_SNAPSHOT}), "
            f"calendar years {years} (pinned {CALENDAR_YEARS}), data_as_of "
            f"{as_of} (pinned {EXPECTED_CALENDAR_AS_OF}). Update pins and prose."
        )


def build_gold(
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, _miov.Snapshot, _miov.TtmWindow]:
    """Read the shared snapshot, keep Drug_OD calendar years, type, dedup."""
    snapshot = _miov.latest_snapshot()
    raw = _miov.read_snapshot(snapshot, manifest)
    check_snapshot_pins(snapshot, raw)
    _miov.implied_population_check(raw, manifest)
    family = _miov.select_intents(raw, INTENTS, manifest)
    # Provisional trailing 12 months out (module docstring, decision 1).
    annual, window = _miov.drop_trailing_window(family, INTENTS, manifest)
    typed = _miov.map_intents(
        _miov.parse_values(annual, manifest), None, INTENT_MAP, manifest
    )
    combined = pl.concat(
        harmonize_columns(
            [typed.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (one snapshot, each county-year once,
    # checked on read); were a key ever repeated, keep the published rate.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    # County rows only; applied for the domain's rule shape (nothing to null).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined, snapshot, window


def check_documented_values(gold: pl.DataFrame) -> None:
    """Stop if a value the prose quotes (Fulton 2024 and 2021, the top rate) moved."""

    def _row(pin: dict) -> list[dict]:
        return (
            gold.filter(
                (pl.col("county_fips") == pin["county_fips"])
                & (pl.col("year") == pin["year"])
            )
            .select(_DOC_KEYS)
            .to_dicts()
        )

    fulton, fulton_2021 = _row(FULTON_2024), _row(FULTON_2021)
    top = gold.sort(KEY_METRIC, descending=True, nulls_last=True).select(_DOC_KEYS)
    if (
        fulton != [FULTON_2024]
        or fulton_2021 != [FULTON_2021]
        or top.row(0, named=True) != HIGHEST_RATE
    ):
        raise ValueError(
            f"Documented values moved: Fulton 2024 {fulton}, Fulton 2021 "
            f"{fulton_2021}, highest rate {top.row(0, named=True)}. Update "
            "FULTON_2024 / FULTON_2021 / HIGHEST_RATE and the prose."
        )


def column_specs(window: _miov.TtmWindow) -> list[dict]:
    """The shared MIOV declarations, worded for overdose deaths."""
    columns = _miov.column_declarations(
        event=EVENT,
        years=CALENDAR_YEARS,
        window=window,
        categorical_column=None,
        rate_label=RATE_LABEL,
        rate_example=FULTON_2024[KEY_METRIC],
        count_example=FULTON_2024[COUNT],
        count_note=COUNT_NOTE,
        rate_note=RATE_NOTE,
    )
    for col in columns:
        if col["name"] in (_miov.CI_LOWER, _miov.CI_UPPER):
            col["description"] += CI_ESTIMATE_NOTE
    return columns


def emit_contract(snapshot: _miov.Snapshot, window: _miov.TtmWindow, cov: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title="Unintentional or Undetermined Drug Overdose Deaths",
        summary=(
            "Unintentional or undetermined drug overdose death rates per "
            f"100,000 and deaths, by Georgia county, {YEARS_TEXT} (CDC MIOV)."
        ),
        columns=column_specs(window),
        source=(
            f"{_miov.source_text(snapshot)}; final annual data as of "
            f"{EXPECTED_CALENDAR_AS_OF[:10]}"
        ),
        source_url=_miov.SOURCE_URL,
        update_frequency="annual",
        year_range=(CALENDAR_YEARS[0], CALENDAR_YEARS[-1]),
        limitations=limitations_text(window, cov),
        usage=USAGE,
        quality_checks=_miov.shared_quality_checks(
            rows_per_year=_miov.NUM_GEORGIA_COUNTIES
        ),
        # CDC withholds counts of 1-9 and some modeled rates (-999): NULL
        # means withheld. A published 0 is a real zero (observed rate 0.0).
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "accidental overdoses",
                "unintentional overdose deaths",
                "overdose mortality",
                "dying of overdose",
                "deaths from drugs",
                "drug death counts",
                "CDC overdose map",
                "MIOV",
                "drug poisoning deaths",
                "overdose crisis",
            ],
            "es": [
                "sobredosis accidentales",
                "muertes por sobredosis",
                "mortalidad por sobredosis",
                "defunciones por sobredosis",
                "muerte por sobredosis",
                "morir de sobredosis",
                "muertes por drogas",
                "mapa de sobredosis CDC",
                "envenenamiento por drogas",
                "crisis de sobredosis",
            ],
        },
    )


# =============================================================================
# 5. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    combined, snapshot, window = build_gold(manifest)
    # No §4b mask: nothing in the source is impossible on its scale (module
    # docstring); the strict casts and source-pattern checks stop otherwise.
    cov = _miov.coverage(combined)
    manifest.add_note("coverage", cov)
    check_documented_values(combined)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "county_fips", FLAG])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(snapshot, window, cov)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
