"""Transform CDC MIOV county rows into homicide_deaths.

Homicide deaths among the residents of each of Georgia's 159 counties, by
calendar year (2019-2024), all methods and by firearm: CDC's crude death rate
per 100,000 (observed, or an estimate from CDC's Bayesian model with its 95%
credible interval where the county had 1-9 deaths), the number of deaths, and
CDC's modeled-rate flag.

Bronze: the shared directory ``data/bronze/health/cdc_miov/miov_county/``
(``topic-status.yaml`` ``bronze: [health/cdc_miov/miov_county]``), one dated
Socrata snapshot of ``psx4-wq38`` (Georgia rows, every county x intent x
period) plus its metadata JSON (structure doc + catalog entry F1 of
``docs/health-data-sources.md``). This topic is the ``All_Homicide`` and
``FA_Homicide`` rows; the other intents feed the sibling topics
(``overdose_deaths``, ``suicide_deaths``, ``firearm_deaths``). Reading,
parsing, the stop-the-run guards and the contract pieces the four topics
share are in ``src/etl/health/cdc_miov/_miov.py`` (used here as is); this
file picks the intents, maps them to ``method``, pins the values its prose
quotes and writes the homicide prose. It follows ``suicide_deaths``, the
sibling with the same all/firearm subset shape.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED into four topics, this one family 3): one event, a homicide
death. Firearm homicide is a subset of all homicide (criterion 3), carried as
``method`` (``all``, ``firearm``). The key metric is the crude death rate;
``num_deaths`` is the deaths behind it; the credible-interval bounds and the
modeled flag describe how the same rate was produced (criterion 4).

Key metric (§4c): ``death_rate_per_100k`` (``rate_per_population``). No
``metric_component`` and no ``pooled_rates``: CDC publishes no population
(none is derived here: a derived, unpublished denominator must never sit
beside a per-N rate as a component), and on modeled rows the rate is a model
estimate, not deaths / population. ``limitations`` and ``usage`` say rates
cannot be combined across counties from this table.

Homicide facts checked in bronze (2026-10-24 snapshot, 2026-10-28):
``All_Homicide`` and ``FA_Homicide`` are the only homicide intents; each has
all 159 counties in every period (2019-2024 and TTM), no county-year absent.
Of the 1,908 calendar-year rows, 1,160 have ``1-9`` deaths (598 all, 562
firearm; 85-106 per intent and year), 18 of those have ``-999`` (11 all, 7
firearm), 537 are published zeros (241 all, 296 firearm), and published
counts run 10-205 (Fulton, all, 2022). No firearm count of 10 or more sits
beside a withheld all-homicide count, and no county with zero homicides has
a firearm homicide.

Design decisions (judgment items; the run report lists them):

1. **Trailing 12 months not served** (matching the siblings; the reasoning
   is in the ``_miov`` docstring). The 318 ``TTM`` rows (window June 2025
   to May 2026, read from ``ttm_date_range`` at run time) are recorded as
   filtered under 2026 (the year the window ends) with a
   ``trailing_12_months_not_served`` note, and ``limitations`` / the
   ``year`` description name the window.
2. **``method``** (``all``: every homicide, the total; ``firearm``:
   homicides by firearm, a subset) from ``intent`` via ``METHOD_MAP``,
   recorded on the manifest. ``non_additive`` for ``num_deaths``: a sum
   across the two counts firearm homicides twice. No non-firearm residual is
   computed: where either count is ``1-9`` it would back a withheld count
   out of the total. Firearm homicides are also counted in
   ``firearm_deaths`` (firearm deaths of every intent); ``limitations`` says
   so, and that figures never add across the MIOV topics.
3. **Counts of 1-9 are NULL** (``null_meaning``), never backed out of
   anything; no Georgia row (the county file has none, and a sum of counties
   would need the withheld counts). ``zero_is_real`` stays true: a
   published 0 is a real zero (rate 0.0, observed).
4. **``-999`` is NULL** in the rate and both interval bounds (always
   together, checked): CDC's MIOV data dictionary labels it "Unstable
   Rate", a modeled rate CDC flags as unstable and does not publish (the
   shared ``_miov`` wording). 18 county-years here, counted per intent and
   year on the manifest (``source_nulls``). A sentinel, not a §4b
   impossible value.
5. **``rate_modeled``**: CDC's flag as a boolean outside the grain
   (``exclude_from_grain``, the DPH immunization Flag precedent). The
   interval is split into ``death_rate_per_100k_ci_lower`` / ``_ci_upper``,
   NULL on observed rates (CDC gives none) and on ``-999`` rows.
6. **Rates as published**: the CSV prints binary floats; each is rounded to
   CDC's 0.1 after checking the difference is float noise (manifest
   ``rate_float_noise_rounded``).
7. **A modeled firearm rate above its all-homicide rate (differs from
   suicide).** Observed firearm rates never exceed the observed
   all-homicide rate (same county, same population; a quality check).
   Modeled rates come from separate model fits, and here one firearm
   estimate does exceed its all-homicide estimate: Terrell County (13273)
   2023, firearm 47.0 (95% credible interval 21.3-103.7) against all 45.5
   (21.0-98.8), both from 1-9 deaths. Two estimates from separate fits, the
   firearm figure inside the all-homicide interval: not impossible, so no
   §4b mask; preserved, and said in ``limitations``. The set of such
   county-years is pinned (``FIREARM_ABOVE_ALL``, checked by
   ``_miov.check_pinned_cases``): a re-pull that changes it stops the run
   until the prose is updated (suicide's equivalent stops on any). No
   quality check orders modeled rates.
8. **Residence, not occurrence**: MIOV counts deaths by the victim's county
   of residence (the metadata's "by county of residence"), so
   ``limitations`` says police crime counts, which count homicides where
   they happen, are not comparable.
9. **Dated prose is pinned**: the values the prose quotes (Fulton 2024, the
   highest rate overall, a model estimate, and the highest observed rate)
   stop the run if a re-pull moves them.

Dedup tie-break: a documented no-op. The snapshot holds each (county,
intent, period) once (checked on read), so every gold key is built once;
``sort_col`` = the key metric would keep a published rate over a NULL one if
a key ever repeated.

§4b masks: none. Every published count is 0 or 10-205, every rate 0-47.0,
every modeled rate inside its credible interval; nothing is impossible on
its scale. Extreme-but-conceivable, preserved and documented in the key
metric's description: the highest rate overall (``HIGHEST_RATE``, a model
estimate) and the highest observed rate (``HIGHEST_OBSERVED``); and the one
firearm estimate above its all-homicide estimate (decision 7).

Quality checks authored (§15b): the shared MIOV set (``_miov``: the rate
inside its credible interval; count withheld exactly where the rate is
modeled; intervals exactly on published modeled rates; published counts 0
or at least 10; rate 0 exactly with 0 deaths; the full 318-row county x
method grid every year; year >= 2000; county rows only) plus the subset
pair (``_miov.subset_quality_checks``): firearm deaths within all homicide
deaths (published counts, a 10+ firearm count implies a published total,
zero total implies zero firearm) and observed firearm rates within observed
all-homicide rates.

Usage:
    uv run python -m src.etl.health.cdc_miov.homicide_deaths.transform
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

TOPIC = "homicide_deaths"
BRONZE_DIR = _miov.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/homicide_deaths")

# Bronze intent -> gold method. 'all' is the total; firearm is its subset.
METHOD = "method"
METHOD_TOTAL = "all"
METHOD_FIREARM = "firearm"
METHOD_MAP = {"All_Homicide": METHOD_TOTAL, "FA_Homicide": METHOD_FIREARM}
INTENTS = list(METHOD_MAP)
METHOD_VALUES = [METHOD_TOTAL, METHOD_FIREARM]  # enum order: the total first
EVENT = "homicide deaths"
# Firearm deaths of every intent; its firearm homicides are this topic's
# method = 'firearm' rows (limitations says so).
FIREARM_TOPIC = "firearm_deaths"

# =============================================================================
# 2. Gold schema (shared with the sibling MIOV topics, plus method)
# =============================================================================

KEY_METRIC = _miov.KEY_METRIC
CI_LOWER = _miov.CI_LOWER
CI_UPPER = _miov.CI_UPPER
COUNT = _miov.COUNT
FLAG = _miov.FLAG
METRIC_COLUMNS = _miov.METRIC_COLUMNS
STANDARD_COLUMNS = _miov.standard_columns(METHOD)
TARGET_TYPES = _miov.target_types(METHOD)
NATURAL_KEYS = _miov.natural_keys(METHOD)
DEDUP_KEYS = _miov.dedup_keys(METHOD)
ROWS_PER_YEAR = _miov.NUM_GEORGIA_COUNTIES * len(METHOD_VALUES)

# Values the prose quotes, pinned so a re-pull cannot leave them stale.
_DOC_KEYS = ["county_fips", "year", METHOD, COUNT, KEY_METRIC]
FULTON_2024 = {
    "county_fips": "13121",
    "year": 2024,
    METHOD: METHOD_TOTAL,
    COUNT: 181,
    KEY_METRIC: 16.8,
}
# The highest rate overall is a model estimate (1-9 deaths, count withheld).
HIGHEST_RATE_COUNTY = "Terrell County"
HIGHEST_RATE = {
    "county_fips": "13273",
    "year": 2023,
    METHOD: METHOD_FIREARM,
    COUNT: None,
    KEY_METRIC: 47.0,
    CI_LOWER: 21.3,
    CI_UPPER: 103.7,
}
HIGHEST_OBSERVED_COUNTY = "Bibb County"
HIGHEST_OBSERVED = {
    "county_fips": "13021",
    "year": 2022,
    METHOD: METHOD_TOTAL,
    COUNT: 59,
    KEY_METRIC: 37.8,
}
# Every county-year whose firearm rate exceeds its all-homicide rate
# (separate model fits; decision 7). limitations quotes it.
FIREARM_ABOVE_ALL_COUNTY = "Terrell County"
FIREARM_ABOVE_ALL = [
    {
        "county_fips": "13273",
        "year": 2023,
        "firearm_rate": 47.0,
        "all_rate": 45.5,
        "firearm_modeled": True,
        "all_modeled": True,
        "firearm_rate_inside_all_interval": True,
    }
]

# =============================================================================
# 3. Contract prose
# =============================================================================

METHOD_COLUMN = {
    "name": METHOD,
    "type": "string",
    "nullable": False,
    "validValues": METHOD_VALUES,
    "example": METHOD_FIREARM,
    "label": "Method",
    "short_description": (
        "'all' is every homicide; 'firearm' is homicides by firearm, a subset "
        "of 'all'. Never add the two."
    ),
    "description": (
        "Method of homicide, as CDC groups it: 'all' (every homicide death, "
        "any method: the total) or 'firearm' (homicides by firearm, which are "
        "also counted in 'all'). Never add the two. No other method is "
        "published, and a non-firearm figure ('all' minus 'firearm') is not "
        "served: it would need, or narrow, the counts CDC withholds."
    ),
}

NON_ADDITIVE = [
    {
        "column": METHOD,
        "metrics": [COUNT],
        "reason": (
            "'firearm' homicides are a subset of 'all' homicides (every "
            "firearm homicide is also in 'all'), so a sum across the two "
            "counts them twice. Use 'all' for every homicide."
        ),
    }
]


def _above_all_sentence() -> str:
    """The modeled firearm estimates above their all-homicide estimates."""
    cases = "; ".join(
        f"{FIREARM_ABOVE_ALL_COUNTY}, {c['year']}: {c['firearm_rate']} against "
        f"{c['all_rate']}"
        for c in FIREARM_ABOVE_ALL
    )
    n = len(FIREARM_ABOVE_ALL)
    return (
        " A modeled firearm rate and a modeled all-homicide rate come from "
        "separate model fits, so a firearm estimate can exceed the "
        "all-homicide estimate for the same county and year: in this release "
        f"{'one does' if n == 1 else f'{n} do'} ({cases}, both from 1 to 9 "
        "deaths, the firearm figure inside the all-homicide estimate's "
        "credible interval). Observed firearm rates never exceed observed "
        "all-homicide rates."
    )


def limitations_text(cov: dict, window: _miov.TtmWindow) -> str:
    """Topic sentences first (Data Talk grounds on a 500-character prefix)."""
    return (
        "Homicide deaths by the victim's county of residence, not where the "
        "homicide happened, calendar years only. "
        + _miov.ESTIMATE_LEAD
        + " "
        + _miov.CRUDE_SENTENCE
        + " "
        + _miov.SUPPRESSION_SENTENCE
        + " "
        + _miov.MODEL_SENTENCE
        + f" Here {cov['rate_modeled_pct']}%% of rows have 1 to 9 deaths "
        f"({cov['no_rate']} of them with no rate at all): most counties' "
        "figures are model estimates, so compare them by their credible "
        "intervals. "
        "'firearm' homicides are a subset of 'all' (never add the two) and "
        f"are also counted in {FIREARM_TOPIC} (firearm deaths of every "
        "intent), so never add figures across the MIOV topics. This county "
        "dataset has no Georgia row: a sum of counties with a withheld count "
        "is an undercount (CDC publishes Georgia's totals in "
        "its separate MIOV state dataset, data.cdc.gov fpsi-y8tj, which is "
        "not part of this table). "
        + _miov.trailing_window_sentence(window)
        + _above_all_sentence()
        + " Not comparable with police crime counts, which count homicides "
        "where they happen and by their own definitions. CDC's data "
        "dictionary (not part of this source file) gives the cause-of-death "
        "codes; Georgia DPH's OASIS also publishes assault (homicide) deaths, "
        "with age-adjusted rates and demographics, from the state's own "
        "records and population estimates: compare places within one source "
        "only. No demographics, methods other than firearm, or nonfatal "
        "assaults in this table."
    )


USAGE = (
    "Star-schema fact table at county grain, calendar years. Join the "
    "counties dimension on county_fips; tract_geoid is always NULL. Pin "
    "method='all' for every homicide or 'firearm' for firearm homicides (a "
    "subset of 'all': never add the two). Where rate_modeled is true the "
    "rate is CDC's model estimate (1-9 deaths, count withheld), not deaths / "
    "population: read it with its 95% credible interval, and treat two "
    "counties whose intervals overlap as not clearly different. Rates never "
    "add or average across counties or years, and no population is "
    "published, so a combined rate for several counties cannot be computed "
    "from this table. num_deaths adds across counties or years only where "
    "none is NULL (withheld): a sum with NULLs is an undercount. Read "
    "directly with DuckDB over Parquet."
)


def description_text(years: list[int]) -> str:
    return (
        "Homicide deaths among the residents of each of Georgia's 159 "
        f"counties, {years[0]}-{years[-1]}, all methods and by firearm: CDC's "
        "crude death rate per 100,000 residents (the observed rate, or an "
        "estimate from CDC's Bayesian model, with its 95% credible interval, "
        "where the county had 1-9 deaths) and the number of deaths, from "
        "CDC's Mapping Injury, Overdose, and Violence (MIOV) dashboard "
        "(National Vital Statistics System death records). Counts of 1-9 "
        "are withheld by CDC."
    )


# =============================================================================
# 4. Pipeline steps
# =============================================================================


def build_gold(
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, _miov.Snapshot, _miov.TtmWindow]:
    """Read the shared snapshot, keep the homicide intents' calendar years,
    type, map method, guard, dedup."""
    snapshot = _miov.latest_snapshot(BRONZE_DIR)
    raw = _miov.read_snapshot(snapshot, manifest)
    family = _miov.select_intents(raw, INTENTS, manifest)
    annual, window = _miov.drop_trailing_window(family, INTENTS, manifest)
    typed = _miov.map_intents(
        _miov.parse_values(annual, manifest), METHOD, METHOD_MAP, manifest
    )
    combined = pl.concat(
        harmonize_columns(
            [typed.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (one snapshot, each county x intent
    # x year once, checked on read); were a key repeated, keep the published rate.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    # County rows only; applied for the domain's rule shape (nothing to null).
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined, snapshot, window


def note_modeled_subset(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """How firearm rates compare with all-homicide rates, by how each was made.

    Observed-vs-observed is a quality check; the modeled comparisons are
    only noted (separate model fits carry no guarantee; ``limitations``).
    The county-years where the firearm rate exceeds the all-homicide rate
    must equal the pinned ``FIREARM_ABOVE_ALL``, which the prose quotes.
    """
    wide = gold.pivot(
        on=METHOD,
        index=["year", "county_fips"],
        values=[KEY_METRIC, FLAG, CI_LOWER, CI_UPPER],
    )
    fa_r, all_r = f"{KEY_METRIC}_{METHOD_FIREARM}", f"{KEY_METRIC}_{METHOD_TOTAL}"
    fa_m, all_m = f"{FLAG}_{METHOD_FIREARM}", f"{FLAG}_{METHOD_TOTAL}"
    all_lo, all_hi = f"{CI_LOWER}_{METHOD_TOTAL}", f"{CI_UPPER}_{METHOD_TOTAL}"
    both = wide.filter(pl.col(fa_r).is_not_null() & pl.col(all_r).is_not_null())
    result = {}
    for label, cond in {
        "both_observed": ~pl.col(fa_m) & ~pl.col(all_m),
        "firearm_modeled_all_observed": pl.col(fa_m) & ~pl.col(all_m),
        "both_modeled": pl.col(fa_m) & pl.col(all_m),
        "firearm_observed_all_modeled": ~pl.col(fa_m) & pl.col(all_m),
    }.items():
        sub = both.filter(cond)
        result[label] = {
            "county_years": sub.height,
            "firearm_rate_above_all_rate": sub.filter(
                pl.col(fa_r) > pl.col(all_r)
            ).height,
        }
    above = (
        both.filter(pl.col(fa_r) > pl.col(all_r))
        .sort("year", "county_fips")
        .select(
            "county_fips",
            "year",
            pl.col(fa_r).alias("firearm_rate"),
            pl.col(all_r).alias("all_rate"),
            pl.col(fa_m).alias("firearm_modeled"),
            pl.col(all_m).alias("all_modeled"),
            # An observed all-homicide rate has no interval: False, not NULL.
            pl.col(fa_r)
            .is_between(pl.col(all_lo), pl.col(all_hi))
            .fill_null(False)
            .alias("firearm_rate_inside_all_interval"),
        )
        .to_dicts()
    )
    manifest.add_note(
        "firearm_vs_all_homicide_rates",
        {"by_how_each_rate_was_made": result, "firearm_rate_above_all_rate": above},
    )
    # limitations quotes these cases: a re-pull that changes them must
    # update FIREARM_ABOVE_ALL and the prose.
    _miov.check_pinned_cases(
        above,
        FIREARM_ABOVE_ALL,
        what="Firearm rates above all-homicide rates",
        pin="FIREARM_ABOVE_ALL",
    )
    logger.info(f"Firearm vs all-homicide rates: {result}; above: {above}")


def check_documented_values(gold: pl.DataFrame) -> None:
    """Stop if a value the prose quotes (Fulton 2024, the highest rate
    overall, the highest observed rate) moved."""
    fulton = (
        gold.filter(
            (pl.col("county_fips") == FULTON_2024["county_fips"])
            & (pl.col("year") == FULTON_2024["year"])
            & (pl.col(METHOD) == FULTON_2024[METHOD])
        )
        .select(_DOC_KEYS)
        .to_dicts()
    )
    # Ties break on method, 'all' first (sorted before 'firearm').
    by_rate = [KEY_METRIC, METHOD]
    order = {"descending": [True, False], "nulls_last": True}
    top = (
        gold.sort(by_rate, **order)
        .select(*_DOC_KEYS, CI_LOWER, CI_UPPER)
        .head(1)
        .to_dicts()
    )
    top_observed = (
        gold.filter(~pl.col(FLAG))
        .sort(by_rate, **order)
        .select(_DOC_KEYS)
        .head(1)
        .to_dicts()
    )
    if (
        fulton != [FULTON_2024]
        or top != [HIGHEST_RATE]
        or top_observed != [HIGHEST_OBSERVED]
    ):
        raise ValueError(
            f"Documented values moved: Fulton 2024 {fulton}, highest rate "
            f"{top}, highest observed rate {top_observed}. Update FULTON_2024 "
            "/ HIGHEST_RATE / HIGHEST_OBSERVED and the prose."
        )


def emit_contract(
    cov: dict, years: list[int], snapshot: _miov.Snapshot, window: _miov.TtmWindow
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    rate_note = (
        f" The highest is a model estimate, {HIGHEST_RATE[KEY_METRIC]} "
        f"({HIGHEST_RATE_COUNTY}, {HIGHEST_RATE['county_fips']}, "
        f"{HIGHEST_RATE['year']}, firearm homicides: 1 to 9 deaths, 95% "
        f"credible interval {HIGHEST_RATE[CI_LOWER]}-{HIGHEST_RATE[CI_UPPER]}); "
        f"the highest observed rate is {HIGHEST_OBSERVED[KEY_METRIC]} "
        f"({HIGHEST_OBSERVED_COUNTY}, {HIGHEST_OBSERVED['county_fips']}, "
        f"{HIGHEST_OBSERVED['year']}: {HIGHEST_OBSERVED[COUNT]} deaths). Both "
        "preserved as published: a few deaths in a small county give a high "
        "rate. A modeled firearm rate can exceed the same county's modeled "
        "all-homicide rate (separate model fits; see limitations). Fulton "
        f"County, {FULTON_2024['year']}: {FULTON_2024[KEY_METRIC]} "
        f"({FULTON_2024[COUNT]} deaths)."
    )
    columns = _miov.column_declarations(
        event=EVENT,
        years=years,
        window=window,
        categorical_column=METHOD_COLUMN,
        rate_label="Homicide Death Rate (per 100,000)",
        rate_example=FULTON_2024[KEY_METRIC],
        count_example=FULTON_2024[COUNT],
        rate_note=rate_note,
        count_note=(
            " Firearm homicides are also counted in 'all': never add the two methods."
        ),
    )
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(years),
        title="Homicide Deaths",
        summary=(
            "Homicide and firearm homicide death rates per 100,000 and deaths, "
            f"by Georgia county, {years[0]}-{years[-1]} (CDC MIOV)."
        ),
        columns=columns,
        source=_miov.source_text(snapshot),
        source_url=_miov.SOURCE_URL,
        update_frequency="annual",
        year_range=(years[0], years[-1]),
        limitations=limitations_text(cov, window),
        usage=USAGE,
        quality_checks=[
            *_miov.shared_quality_checks(
                rows_per_year=ROWS_PER_YEAR, categorical=METHOD
            ),
            *_miov.subset_quality_checks(
                column=METHOD,
                whole=METHOD_TOTAL,
                part=METHOD_FIREARM,
                part_noun="firearm homicide deaths",
                whole_noun="homicide deaths",
                name_noun="homicides",
            ),
        ],
        non_additive=NON_ADDITIVE,
        # CDC withholds counts of 1-9 (range) and some modeled rates (-999):
        # NULL means withheld. A published 0 is a real zero (rate 0.0).
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "murders",
                "killings",
                "gun homicides",
                "firearm homicides",
                "violent deaths",
                "people killed",
                "homicide mortality",
                "death by homicide",
                "dying from violence",
                "assault deaths",
            ],
            "es": [
                "asesinatos",
                "homicidios con armas",
                "muertes violentas",
                "muertes por homicidio",
                "mortalidad por homicidio",
                "defunciones por homicidio",
                "muerte por violencia",
                "violencia armada",
                "personas asesinadas",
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
    # docstring); the strict casts and read guards stop the run otherwise.
    note_modeled_subset(combined, manifest)
    cov = _miov.coverage(combined, METHOD)
    manifest.add_note("coverage", cov)
    check_documented_values(combined)
    years = sorted(combined["year"].unique().to_list())

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "county_fips", METHOD, FLAG])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(cov, years, snapshot, window)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
