"""Transform CDC MIOV county rows into firearm_deaths.

Firearm deaths of every intent (suicide, homicide, unintentional injury,
legal intervention and undetermined intent) among the residents of each of
Georgia's 159 counties, calendar years 2019-2024: CDC's crude death rate per
100,000 (observed, or a Bayesian model estimate with its 95% credible
interval where the county had 1-9 deaths), the number of deaths, and CDC's
modeled-rate flag.

Bronze: the shared directory ``data/bronze/health/cdc_miov/miov_county/``
(``topic-status.yaml`` ``bronze: [health/cdc_miov/miov_county]``), one dated
Socrata snapshot of ``psx4-wq38`` (Georgia rows, every county x intent x
period) plus its metadata JSON (structure doc + catalog entry F1 of
``docs/health-data-sources.md``). Only the ``intent == "FA_Deaths"`` rows are
this topic; the other five intents feed the sibling topics
(``overdose_deaths``, ``suicide_deaths``, ``homicide_deaths``). Reading,
parsing, the source-pattern checks, the gold names and most contract pieces
are shared with them in ``src/etl/health/cdc_miov/_miov.py`` (used here as
is); this file picks the intent, pins its snapshot, checks the intent
against its two firearm subsets, and writes the firearm prose. The structure
mirrors ``overdose_deaths`` (the other single-intent MIOV topic); both call
the helper's cross-intent crude-rate check.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED into four topics, this one family 4): one event, a death from
a firearm injury of any intent. The key metric is the crude death rate;
``num_deaths`` is the deaths behind it (criterion 2 in substance; see
below); the credible-interval bounds and the modeled flag describe how the
same rate was produced (criterion 4).

Definition (CDC's MIOV data dictionary, ``Injury_DataDictionary.xlsx``, an
attachment of ``psx4-wq38`` on data.cdc.gov, read 2026-10-28; not in bronze):
"FA_Deaths - deaths from any type of firearm injury, including suicide,
homicide, unintentional injury, legal intervention, and undetermined
intent"; ``FA_Suicide`` and ``FA_Homicide`` are "deaths from firearm
suicide" / "firearm homicide".

Key metric (§4c): ``death_rate_per_100k`` (``rate_per_population``). No
``metric_component`` and no ``pooled_rates``: CDC publishes no population,
and on modeled rows the rate is a model estimate, not deaths / population
(the ``overdose_deaths`` / ``suicide_deaths`` precedent; health CLAUDE.md
"Injury deaths (CDC MIOV)"). ``limitations`` and ``usage`` say rates cannot
be pooled across counties from this table.

Design decisions (judgment items; the run report lists them):

1. **Trailing 12 months not served** (``_miov.drop_trailing_window``, the
   decision shared by the four MIOV topics): the 159 ``period == "TTM"``
   rows (window June 2025 to May 2026, read from ``ttm_date_range`` at run
   time) are recorded as filtered under 2026, the year the window ends, with
   a ``trailing_12_months_not_served`` note; ``year`` and ``limitations``
   name the window.
2. **Overlap with the sibling topics.** Firearm suicides and firearm
   homicides are served as ``method = 'firearm'`` subsets in
   ``suicide_deaths`` and ``homicide_deaths``; each such death is counted
   both there and here. ``limitations``, ``usage`` and the count's
   description say figures are never added across the MIOV topics, and no
   "other intents" residual (this total minus the two subsets) is served:
   it would back withheld 1-9 counts out of the published ones.
   ``compare_with_firearm_subsets`` checks the source on every run (hard
   failures; manifest note ``firearm_deaths_vs_firearm_suicides_plus_homicides``):
   where all three counts are published, firearm deaths are at least
   firearm suicides plus firearm homicides; each subset is at most this
   total; a subset count of 10 or more never sits under a withheld total;
   no firearm deaths means no firearm suicide or homicide; and an observed
   subset rate never exceeds the observed firearm rate (same county, same
   population). The 2026-10-24 snapshot: 172 county-years with all three
   counts published (85 of them all zero); of the 87 with any firearm
   death, firearm deaths equal the sum in 22 and exceed it in 65, by 1 to 10
   (6,603 against 6,413 deaths): the unintentional, legal-intervention and
   undetermined firearm deaths.
   ``limitations`` quotes those figures from the run, so they cannot go
   stale. Modeled rates come from separate model fits, so a subset rate
   served in a sibling topic can exceed this total's rate when either is
   modeled: in this snapshot Terrell County 2023 (firearm homicides 47.0,
   modeled, against 39.2 modeled here) and Columbia County 2019 (firearm
   suicides 7.4, modeled, against an observed 7.0 from 11 deaths). The run
   counts these over every published rate and pins the set
   (:data:`SUBSET_RATE_ABOVE_TOTAL`, checked by
   ``_miov.check_pinned_cases``); ``limitations`` names them. The sibling
   topics' ``limitations`` point back here (firearm suicides and homicides
   are also counted in this topic).
3. **Counts of 1-9 are NULL.** ``count_sup == "1-9"`` -> ``num_deaths``
   NULL with a ``null_meaning``; never backed out of anything. No state row
   is built by summing counties (it would undercount and hide the withheld
   cells; health CLAUDE.md "never undo a publisher's suppression"); CDC's
   separate MIOV State dataset (``fpsi-y8tj``, not read) has Georgia's
   totals, and ``limitations`` says so. ``zero_is_real`` stays true: CDC
   publishes 0 as a real zero (rate 0.0, observed). ``rate_modeled`` is
   true exactly on the NULL-count rows (a quality check), so no separate
   range flag is carried.
4. **``-999`` is NULL** in rate and interval (always together; only on 1-9
   rows): 43 county-years 2019-2024, counted per year on the manifest
   (``source_nulls``), with the shared ``null_meaning``. A sentinel, not a
   §4b impossible value. CDC's data dictionary labels ``-999`` "Unstable
   Rate": the shared ``_miov`` prose says CDC flags the modeled rate as
   unstable and does not publish it (reworded 2026-10-28 for all four MIOV
   topics; it said the model "gave no estimate").
5. **The modeled flag** (``rate_m``) is ``rate_modeled``, a boolean outside
   the grain (``exclude_from_grain``); the 95% credible interval is split
   into ``death_rate_per_100k_ci_lower`` / ``_ci_upper``, NULL on observed
   rates (CDC gives none) and on ``-999`` rows; their descriptions get a
   sentence naming them a model estimate's interval.
6. **Rates as published**: Socrata prints binary floats; the helper rounds
   to CDC's 0.1 after checking the difference is float noise only.
7. **Crude rates, one population**: ``_miov.implied_population_check``
   (shared with ``overdose_deaths``; it reads every intent of the snapshot)
   shows the populations implied by a county-year's observed rates agree
   across intents (manifest note ``implied_population_consistency``).
8. **Dated prose is pinned**: the snapshot date, the calendar years and
   their ``data_as_of`` (``check_snapshot_pins``), and the values the prose
   quotes (Fulton 2024 and the highest rate; ``check_documented_values``).
   A re-pull that moves any of them stops the run until pins and prose
   agree.

Dedup tie-break: a documented no-op. The snapshot holds each (county,
intent, period) once (checked on read), so every gold key is built once;
``sort_col`` = the key metric would keep the published rate over a NULL one
if a key ever repeated.

§4b masks: none. Every published count is 0 or 10-258, every rate 0-65.4
and every modeled rate inside its credible interval; nothing is impossible
on its scale. Extreme-but-conceivable, preserved and documented in the key
metric's description: Jefferson County (13163) 2022, 65.4 per 100,000 (10
deaths), the highest rate; ``check_documented_values`` stops the run if it
moves.

Quality checks authored (§15b): the helper's shared MIOV checks (rate inside
its credible interval; ``rate_modeled`` never NULL and true exactly where
the count is withheld; the interval exactly on published modeled rates, an
observed rate never NULL; published counts 0 or at least 10; zero deaths
exactly when the rate is 0; the full 159-county grid every year; year >=
2000; county rows only). No topic-specific shape remains inside the table:
one intent, no categorical, no subset or partition. The one cross-intent
invariant (firearm deaths >= firearm suicides + firearm homicides) spans
three topics' rows, which contract quality SQL (one table's ``{object}``)
cannot see; it is a stop-the-run check on the bronze instead (decision 2).

Usage:
    uv run python -m src.etl.health.cdc_miov.firearm_deaths.transform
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

TOPIC = "firearm_deaths"
BRONZE_DIR = _miov.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/firearm_deaths")

INTENT = "FA_Deaths"  # CDC: firearm deaths of any intent
INTENTS = [INTENT]
INTENT_MAP = {INTENT: INTENT}  # single-intent topic: no categorical
EVENT = _miov.INTENTS[INTENT]  # "firearm deaths of any intent"

# The firearm subsets served by the sibling topics (method = 'firearm'):
# read from the same snapshot only to check this total against them.
SUBSET_INTENTS = ("FA_Suicide", "FA_Homicide")
SUICIDE_TOPIC = "suicide_deaths"
HOMICIDE_TOPIC = "homicide_deaths"
SUBSET_LABELS = {"FA_Suicide": "firearm suicides", "FA_Homicide": "firearm homicides"}

# Every county-year whose published firearm suicide or homicide rate (served
# in the sibling topics) exceeds this total's published rate. Possible only
# where a rate is modeled (separate model fits; observed-vs-observed is a
# hard failure). limitations names them: a re-pull that changes the set
# stops the run until the pin and the prose agree.
SUBSET_RATE_ABOVE_TOTAL = {
    ("13273", 2023, "FA_Homicide"),  # Terrell: both modeled
    ("13073", 2019, "FA_Suicide"),  # Columbia: modeled subset, observed total
}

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
FULTON_2024 = {"county_fips": "13121", "year": 2024, COUNT: 250, KEY_METRIC: 23.2}
HIGHEST_RATE = {"county_fips": "13163", "year": 2022, COUNT: 10, KEY_METRIC: 65.4}

# =============================================================================
# 3. Contract prose
# =============================================================================

RATE_LABEL = "Firearm Death Rate (per 100,000)"
RATE_NOTE = (
    " Any intent: suicide, homicide, unintentional injury, legal "
    "intervention or undetermined. The highest is 65.4 (Jefferson County, "
    "13163, 2022: 10 deaths), preserved as published: a few deaths in a small "
    "county give a high observed rate."
)
COUNT_NOTE = (
    " Firearm suicides and firearm homicides are counted here and again, "
    f"as method 'firearm', in {SUICIDE_TOPIC} and {HOMICIDE_TOPIC}, "
    "so never add counts across the MIOV topics."
)
# Appended to the shared interval descriptions: the health domain says
# "estimate" wherever a figure is model-based (src/etl/health/CLAUDE.md).
CI_ESTIMATE_NOTE = (
    " The interval belongs to CDC's model estimate (rate_modeled true), not "
    "to an observed rate."
)


def description_text() -> str:
    return (
        "Firearm deaths of every intent (suicide, homicide, unintentional "
        "injury, legal intervention and undetermined) among the residents of "
        f"each of Georgia's 159 counties, {YEARS_TEXT}: CDC's crude death rate "
        "per 100,000 residents (the observed rate, or an estimate from CDC's "
        "Bayesian model with its 95% credible interval where the county had "
        "1-9 deaths) and the number of deaths, from CDC's Mapping Injury, "
        "Overdose, and Violence (MIOV) dashboard (National Vital Statistics "
        "System death records). Counts of 1-9 are withheld by CDC. Firearm "
        f"suicides and firearm homicides are also in {SUICIDE_TOPIC} and "
        f"{HOMICIDE_TOPIC}."
    )


def limitations_text(window: _miov.TtmWindow, cov: dict, subsets: dict) -> str:
    """Topic sentences first (Data Talk grounds on a 500-character prefix)."""
    with_deaths = (
        subsets["county_years_all_three_published"]
        - subsets["of_which_no_firearm_deaths"]
    )
    return (
        "Firearm deaths of every intent by county of residence: suicide, "
        "homicide, unintentional injury, legal intervention and undetermined "
        "intent. "
        f"{_miov.ESTIMATE_LEAD} Firearm suicides and firearm homicides are "
        "also served, as "
        f"method 'firearm', in {SUICIDE_TOPIC} and {HOMICIDE_TOPIC}: each is "
        "counted both there and here, so never add figures across the MIOV "
        "topics. This total covers more intents than firearm suicides plus "
        "firearm homicides: where all three counts are published "
        f"({subsets['county_years_all_three_published']} county-years, "
        f"{YEARS_TEXT}) it is never below their sum, and of the "
        f"{with_deaths} with any firearm death it exceeds the sum in "
        f"{subsets['firearm_deaths_above_sum']} (by "
        f"{subsets['excess_min']} to {subsets['excess_max']} deaths) and "
        f"equals it in {with_deaths - subsets['firearm_deaths_above_sum']}. "
        f"{subset_rate_sentence(subsets['subset_rate_above_firearm_rate'])} No "
        "figure for the other intents is served: where any of the three "
        "counts is withheld, it would back that count out of the others. "
        f"{_miov.SUPPRESSION_SENTENCE} "
        f"{_miov.MODEL_SENTENCE} {cov['rate_modeled_pct']}%% of county-years "
        f"had 1-9 deaths (a modeled estimate, or no rate on {cov['no_rate']}). "
        "So county counts do not add up to a Georgia total, and rates cannot "
        "be pooled or averaged across counties from this table: no "
        "population is published, and modeled estimates are not deaths "
        "divided by population. This county dataset has no Georgia row (CDC "
        "publishes state totals in its separate MIOV state dataset, "
        "data.cdc.gov fpsi-y8tj, which is not part of this table). "
        f"{_miov.CRUDE_SENTENCE} Final annual data as of "
        f"{EXPECTED_CALENDAR_AS_OF[:10]}. {_miov.trailing_window_sentence(window)} "
        "The intents covered are from CDC's MIOV data dictionary (not part of "
        "this source file), which also holds the cause-of-death definitions. "
        "No breakdown by intent, demographics or nonfatal firearm injuries in "
        "this table. tract_geoid is always NULL."
    )


USAGE = (
    f"Compare counties or follow one county over {YEARS_TEXT} with "
    f"{KEY_METRIC} (firearm deaths of every intent); where {FLAG} is true it "
    "is an estimate from CDC's model for a county with 1-9 deaths, best read "
    f"with its 95% credible interval ({_miov.CI_LOWER}, {_miov.CI_UPPER}). "
    "For firearm suicides or firearm homicides use method='firearm' in "
    f"{SUICIDE_TOPIC} or {HOMICIDE_TOPIC}; those deaths are also counted "
    "here, so never add figures across the MIOV topics. Do not add or "
    "average rates across counties (no population is published); there is "
    f"no Georgia total in this table. {COUNT} adds across counties only where "
    "none is NULL (1-9). Read directly with DuckDB over Parquet."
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


def _intent_value(intent: str, column: str) -> pl.Expr:
    """One intent's value in a county-year group (each key is unique on read)."""
    return pl.col(column).filter(pl.col("intent") == intent).first()


# Over the county-year frame of _firearm_county_years (fa = FA_Deaths,
# fs = FA_Suicide, fh = FA_Homicide; _n counts, _r observed rates).
_ALL_THREE = pl.all_horizontal(pl.col("fa_n", "fs_n", "fh_n").is_not_null())
_EXCESS = pl.col("fa_n") - pl.col("fs_n") - pl.col("fh_n")
# Each would contradict limitations; hard failures.
_SUBSET_CHECKS = {
    "county-year missing one of the three intents": pl.col("_intents") != 3,
    "firearm deaths below firearm suicides + firearm homicides": (
        _ALL_THREE & (_EXCESS < 0)
    ),
    "a firearm suicide or homicide count above firearm deaths": (
        (pl.col("fs_n") > pl.col("fa_n")) | (pl.col("fh_n") > pl.col("fa_n"))
    ),
    "a subset count of 10 or more under a withheld firearm total": (
        pl.col("fa_n").is_null() & ((pl.col("fs_n") >= 10) | (pl.col("fh_n") >= 10))
    ),
    "no firearm deaths but a firearm suicide or homicide": (
        (pl.col("fa_n") == 0)
        & ((pl.col("fs_n").fill_null(1) != 0) | (pl.col("fh_n").fill_null(1) != 0))
    ),
    "an observed subset rate above the observed firearm rate": (
        (pl.col("fs_r") > pl.col("fa_r")) | (pl.col("fh_r") > pl.col("fa_r"))
    ),
}


def _firearm_county_years(raw: pl.DataFrame) -> pl.DataFrame:
    """One row per county-year: the three firearm intents side by side.

    Calendar years only; counts NULL where CDC withholds them (1-9); ``_r``
    rates kept only where observed (rate_m 0), ``_p`` every published rate
    (observed or modeled; NULL on ``-999``), ``_m`` the modeled flag.
    """
    rate = pl.col("rate").cast(pl.Float64, strict=True)
    modeled = pl.col("rate_m").cast(pl.Float64, strict=True) == 1.0
    staged = raw.filter(
        ~pl.col("is_trailing") & pl.col("intent").is_in([INTENT, *SUBSET_INTENTS])
    ).with_columns(
        # '1-9' -> NULL; every other count is digits and casts exactly.
        pl.when(pl.col("count_sup") == _miov.COUNT_SUPPRESSED)
        .then(None)
        .otherwise(pl.col("count_sup"))
        .cast(pl.Int64, strict=True)
        .alias("_n"),
        # Observed rates only (rate_m 0): same population, so comparable.
        pl.when(~modeled).then(rate).otherwise(None).alias("_r"),
        # Every published rate, as the topics serve it (-999 -> NULL).
        pl.when(rate == _miov.SENTINEL).then(None).otherwise(rate).alias("_p"),
        modeled.alias("_m"),
    )
    fs, fh = SUBSET_INTENTS
    return staged.group_by("geoid", "year").agg(
        pl.col("name").first(),
        _intent_value(INTENT, "_n").alias("fa_n"),
        _intent_value(fs, "_n").alias("fs_n"),
        _intent_value(fh, "_n").alias("fh_n"),
        _intent_value(INTENT, "_r").alias("fa_r"),
        _intent_value(fs, "_r").alias("fs_r"),
        _intent_value(fh, "_r").alias("fh_r"),
        _intent_value(INTENT, "_p").alias("fa_p"),
        _intent_value(fs, "_p").alias("fs_p"),
        _intent_value(fh, "_p").alias("fh_p"),
        _intent_value(INTENT, "_m").alias("fa_m"),
        _intent_value(fs, "_m").alias("fs_m"),
        _intent_value(fh, "_m").alias("fh_m"),
        pl.len().alias("_intents"),
    )


def subset_rates_above_total(wide: pl.DataFrame) -> list[dict]:
    """County-years where a published subset rate exceeds this total's rate.

    Over every published rate (observed or modeled), as the topics serve
    them; observed-vs-observed is already a hard failure, so each case has a
    modeled rate on at least one side (separate model fits).
    """
    cases = []
    for intent, pre in zip(SUBSET_INTENTS, ("fs", "fh"), strict=True):
        hits = wide.filter(pl.col(f"{pre}_p") > pl.col("fa_p"))
        for row in hits.sort("year", "geoid").iter_rows(named=True):
            cases.append(
                {
                    "county_fips": row["geoid"],
                    "county": row["name"],
                    "year": int(row["year"]),
                    "intent": intent,
                    "subset_rate": row[f"{pre}_p"],
                    "subset_modeled": bool(row[f"{pre}_m"]),
                    "subset_count": row[f"{pre}_n"],
                    "firearm_rate": row["fa_p"],
                    "firearm_modeled": bool(row["fa_m"]),
                    "firearm_count": row["fa_n"],
                }
            )
    found = {(c["county_fips"], c["year"], c["intent"]) for c in cases}
    _miov.check_pinned_cases(
        found,
        SUBSET_RATE_ABOVE_TOTAL,
        what="Subset rates above the firearm rate",
        pin="SUBSET_RATE_ABOVE_TOTAL",
    )
    return sorted(cases, key=lambda c: (-c["year"], c["county_fips"]))


def _rate_phrase(rate: float, modeled: bool, count: int | None) -> str:
    """'47.0 (modeled)' / '7.0 (observed, 11 deaths)'."""
    if modeled:
        return f"{rate:.1f} (modeled)"
    return f"{rate:.1f} (observed, {count} deaths)"


def subset_rate_sentence(cases: list[dict]) -> str:
    """The limitations sentence naming every subset rate above the total."""

    def one(c: dict) -> str:
        subset = _rate_phrase(c["subset_rate"], c["subset_modeled"], c["subset_count"])
        total = _rate_phrase(
            c["firearm_rate"], c["firearm_modeled"], c["firearm_count"]
        )
        return (
            f"{c['county']} {c['year']}, {SUBSET_LABELS[c['intent']]} {subset} "
            f"against {total} here"
        )

    named = "; ".join(one(c) for c in cases)
    return (
        "Modeled rates come from separate model fits, so a modeled firearm "
        f"suicide or homicide rate in {SUICIDE_TOPIC} or {HOMICIDE_TOPIC} can "
        f"exceed this total's rate (in {len(cases)} county-years: {named}); "
        "observed rates never do."
    )


def compare_with_firearm_subsets(
    raw: pl.DataFrame, manifest: TransformManifest
) -> dict:
    """Check firearm deaths against firearm suicides + firearm homicides.

    Hard failures (:data:`_SUBSET_CHECKS`): the total below the subsets'
    sum, a subset above the total, a subset of 10 or more under a withheld
    total, a zero total with any subset death, an observed subset rate above
    the observed firearm rate, or no county-year where the total exceeds the
    sum (``limitations`` says it does); and a set of published subset rates
    above the total's rate other than :data:`SUBSET_RATE_ABOVE_TOTAL`.
    Returns the summary ``limitations`` quotes, also recorded as a manifest
    note.
    """
    wide = _firearm_county_years(raw)
    counts = wide.select(
        [e.fill_null(False).sum().alias(name) for name, e in _SUBSET_CHECKS.items()]
    ).row(0, named=True)
    broken = {k: v for k, v in counts.items() if v}
    if broken:
        raise ValueError(f"Firearm subsets inconsistent with firearm deaths: {broken}")

    published = wide.filter(_ALL_THREE).with_columns(_EXCESS.alias("_excess"))
    above = published.filter(pl.col("_excess") > 0)
    if not above.height:
        raise ValueError("Firearm deaths never exceed firearm suicides + homicides")
    summary = {
        "county_years_compared": wide.height,
        "county_years_all_three_published": published.height,
        "of_which_no_firearm_deaths": published.filter(pl.col("fa_n") == 0).height,
        "firearm_deaths_equal_sum": published.filter(pl.col("_excess") == 0).height,
        "firearm_deaths_above_sum": above.height,
        "excess_min": int(above["_excess"].min()),
        "excess_max": int(above["_excess"].max()),
        "firearm_deaths_total": int(published["fa_n"].sum()),
        "firearm_suicides_plus_homicides_total": int(
            (published["fs_n"] + published["fh_n"]).sum()
        ),
        # Published rates (observed or modeled), as the topics serve them.
        "subset_rate_above_firearm_rate": subset_rates_above_total(wide),
        "checks_passed": list(_SUBSET_CHECKS),
        "note": (
            "Calendar years, counties where FA_Deaths, FA_Suicide and "
            "FA_Homicide counts are all published (none 1-9). The excess is "
            "firearm deaths of other intents (unintentional, legal "
            "intervention, undetermined; CDC's MIOV data dictionary). Not "
            "served: it would back withheld counts out where any is 1-9."
        ),
    }
    manifest.add_note("firearm_deaths_vs_firearm_suicides_plus_homicides", summary)
    logger.info(
        f"Firearm deaths vs firearm suicides + homicides: "
        f"{summary['county_years_all_three_published']} county-years with all "
        f"three published; equal {summary['firearm_deaths_equal_sum']}, above "
        f"{summary['firearm_deaths_above_sum']} (by {summary['excess_min']}-"
        f"{summary['excess_max']})"
    )
    return summary


def build_gold(
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, _miov.Snapshot, _miov.TtmWindow, dict]:
    """Read the shared snapshot, check the firearm subsets, keep FA_Deaths
    calendar years, type, dedup."""
    snapshot = _miov.latest_snapshot()
    raw = _miov.read_snapshot(snapshot, manifest)
    check_snapshot_pins(snapshot, raw)
    _miov.implied_population_check(raw, manifest)
    # Read before select_intents drops the subsets (sibling topics' rows).
    subsets = compare_with_firearm_subsets(raw, manifest)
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
    return combined, snapshot, window, subsets


def check_documented_values(gold: pl.DataFrame) -> None:
    """Stop if a value the prose quotes (Fulton 2024, the top rate) moved."""
    fulton = (
        gold.filter(
            (pl.col("county_fips") == FULTON_2024["county_fips"])
            & (pl.col("year") == FULTON_2024["year"])
        )
        .select(_DOC_KEYS)
        .to_dicts()
    )
    top = gold.sort(KEY_METRIC, descending=True, nulls_last=True).select(_DOC_KEYS)
    if fulton != [FULTON_2024] or top.row(0, named=True) != HIGHEST_RATE:
        raise ValueError(
            f"Documented values moved: Fulton 2024 {fulton}, highest rate "
            f"{top.row(0, named=True)}. Update FULTON_2024 / HIGHEST_RATE and "
            "the prose."
        )


def column_specs(window: _miov.TtmWindow) -> list[dict]:
    """The shared MIOV declarations, worded for firearm deaths."""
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


def emit_contract(
    snapshot: _miov.Snapshot, window: _miov.TtmWindow, cov: dict, subsets: dict
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title="Firearm Deaths",
        summary=(
            "Firearm death rates per 100,000 (every intent) and deaths, by "
            f"Georgia county, {YEARS_TEXT} (CDC MIOV)."
        ),
        columns=column_specs(window),
        source=(
            f"{_miov.source_text(snapshot)}; final annual data as of "
            f"{EXPECTED_CALENDAR_AS_OF[:10]}"
        ),
        source_url=_miov.SOURCE_URL,
        update_frequency="annual",
        year_range=(CALENDAR_YEARS[0], CALENDAR_YEARS[-1]),
        limitations=limitations_text(window, cov, subsets),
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
                "gun deaths",
                "gun violence",
                "shooting deaths",
                "gunshot deaths",
                "firearm suicide",
                "gun suicides",
                "firearm homicides",
                "firearm mortality",
                "death by gun",
                "people dying from guns",
            ],
            "es": [
                "muertes por armas",
                "muerte por arma",
                "violencia con armas",
                "tiroteos",
                "suicidio con armas",
                "homicidios con armas",
                "defunciones por armas",
                "mortalidad por armas",
                "armas de fuego",
            ],
        },
    )


# =============================================================================
# 5. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    combined, snapshot, window, subsets = build_gold(manifest)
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

    emit_contract(snapshot, window, cov, subsets)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
