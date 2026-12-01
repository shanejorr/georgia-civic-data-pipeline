"""Transform OASIS Mapping Tool tract exports into deaths_all_causes_tract.

Deaths of Georgia residents from all causes, by 2020 census tract of
residence, summed over OASIS's five fixed 5-year windows (2001-2005 through
2021-2025), with the average age at death of those deaths, from the Georgia
Department of Public Health's OASIS Mapping Tool (``docs/health-data-sources.md``
A1, "And ``health/oasis/deaths_all_causes_tract``").

Bronze: the shared ``data/bronze/health/oasis/maps_mortality/`` (this
topic's ``topic-status.yaml`` ``bronze:`` list), ``deaths_*.xlsx`` and
``avg_age_*.xlsx``; the ``ypll75_*.xlsx`` files feed the sibling
``premature_death_ypll_tract`` and are read here only for the
complementary suppression (its YPLL checks and the county-total check).
Everything the tract topics share lives in
``src/etl/health/oasis/_tract_maps.py`` (written with this transform; the
sibling imports it): the window pins, the checked reader, the tracts
dimension check, the ``0-4`` and ``*`` markers, the deaths pins and the shared
prose and quality checks. This module adds what is the topic's own.

Measure-family verdict (§2a; the shared structure report's family 1): one
event, the death of a tract resident in the window, and two statistics of
it: the count and the average age at death, a same-event variant whose N is
the count (their suppression is the same cell for cell, checked). YPLL 75
measures years lost, a second family, in the sibling topic.

Design (decided in the 2026-10-28 run, reversible; each is a judgment item
in the run report):

- **Key metric ``avg_age_at_death``** (``score``, 0-120 years), with
  ``num_deaths`` (``count``) its ``metric_component`` denominator: the
  ``avg_score`` + ``num_tested`` pattern. A raw tract death count is not
  comparable across tracts with no tract population published. OASIS's own
  definition warns that the all-cause average "doesn't have much utility
  since it is so heavily influenced by the age distribution of the area
  studied" and is "NOT Life Expectancy": ``limitations`` opens with that, and
  the run report flags it.
- **Tract rows only** (``county_fips`` NULL, ``tract_geoid`` set). No county
  or state row: a sum of tracts would leave out the ``0-4`` cells, and beside
  OASIS's own county totals would reveal them ("never undo a publisher's
  suppression", ``src/etl/health/CLAUDE.md``).
- **``year`` is each window's end year** (2005, 2010, 2015, 2020, 2025), the
  platform convention for pooled windows; ``year_meaning`` names the windows
  and says each row covers all five years. OASIS's windows are back to back
  and share no year, so the five rows of a tract are a trend at 5-year steps.
  The contract ``year_window`` (``tm.YEAR_WINDOW``) declares it: MCP and
  Data Talk name each figure's window, allow a trend across windows, and
  answer a year inside one with that window; ``year_gaps`` stays empty.
- **Suppression inherited:** ``0-4`` deaths -> ``num_deaths`` NULL; ``*``
  average age (fewer than 5 deaths) -> NULL. Each has a ``null_meaning``, the
  run checks the two sets are the same cell for cell, and a quality check
  keeps it so on gold. ``0-4`` includes true zeros (the statewide residual
  is smaller than the number of cells in four windows; bronze report), so a
  NULL never means "at least one death". No residual is computed anywhere.
- **Complementary suppression (decision 8, Shane 2026-10-29; extended
  2026-10-30 by the orchestrator to complete its intent, never undo a
  publisher's suppression):** OASIS's county deaths (the county OASIS
  topics, summed over a window) equal the sum of the county's tracts (all
  734 county-windows with no ``0-4`` tract, checked every run), so in a
  county-window with any ``0-4`` tract the county total minus the published
  tracts gives the hidden tracts' total: one ``0-4`` tract is given away,
  and several can still be pinned (DeKalb 2001-2005: two tracts, 8 deaths
  left over, so 4 each; McIntosh 2001-2005: 1 death, whose age the YPLL
  residual gives). Every such county-window (61, 2001-2025: 13/10/12/13/13
  by window) gets one complementary tract, picked without looking at its
  deaths: among the published tracts with 20 or more deaths, the one with
  the smallest ``_tract_maps.pick_hash`` (SHA-256 of window end year and
  GEOID); a county-window with no such tract uses the same hash among tracts
  with 9 or more (5 + 4; the fallback windows are on the manifest). It is
  NULL in deaths and average age, the same tract as in
  ``premature_death_ypll_tract`` (``_tract_maps.secondary_suppression`` /
  ``apply_secondary``). The hash pick (orchestrator decision, 2026-10-30)
  replaced a fewest-deaths pick that a reader who knows the rule could use
  to narrow 17 of the 61 county-windows.
  ``_tract_maps.check_county_residuals`` proves it every run against the
  county topics' window totals (their gold, which must be built first);
  recorded per window as masked values, with a ``null_meaning``, a
  ``limitations`` sentence and the quality check
  ``no_lone_null_tract_in_a_county``. No ``0-4`` tract is its county's only
  tract, and every county-window with one has a published tract of 9 or
  more deaths (the run stops otherwise). The served prose says the extra
  NULL holds 5 or more deaths, never how it is picked.
- **2025:** the 2021-2025 window holds 2025, added to OASIS on 2026-07-29;
  OASIS adds a year once its data are closed out for statistical purposes
  (OASIS FAQ) and marks none provisional. Its sums are in line with earlier
  windows (published deaths 438,388 -> 506,154).
- **Earlier windows on 2020 tracts:** OASIS's Mapping Tool switched to 2020
  tract boundaries on 2023-12-01 (OASIS Latest Updates) for every window.
  OASIS does not say how it placed 2001-2019 deaths on 2020 tracts; every
  count is a whole number and every window lists all 2,796 2020 tracts, so
  each death sits in one tract (no proportional crosswalk; our reading).
  Tracts with no 2020 residents carry deaths in some windows (Long County's
  13183980000: 20 deaths in 2001-2005), consistent with geocoded addresses.

Probe pinned (``_tract_maps.DEATHS_PINS``): the 2021-2025 deaths file has
2,796 tracts, 15 ``0-4`` cells and published deaths summing to 506,154 (the
catalog's figure); every window's marker count and published sum is pinned.

Reading: ``_tract_maps.read_export`` (openpyxl; ``read_bronze_file`` takes the
title row as the header and maps ``*`` to NULL, so the marker could not be
told from an empty cell). It records each file and its read-loss accounting
(raw = rows in the data block, parsed = tract rows kept; any difference
stops the run). Bronze row accounting: per window, 2,796 tract rows in each
of the two files join one-to-one into 2,796 gold rows (bronze = gold).

Dedup tie-break: a documented no-op. Each window is one gold year and each
file lists every tract once (checked), so no key repeats; ``sort_col`` is
``num_deaths`` (a published count would win over a NULL).

§4b: no mask for impossible values; the one mask is the complementary
suppression (above). Every value is a number on its step (whole deaths,
average age to 0.1) or exactly its marker, deaths >= 5 where published, and
an average age outside 0-120 years stops the run (``AGE_MAX``) instead of
being masked: these exports are pinned, so a bad value means a bad pull.
Extremes are conceivable, preserved and pinned on the served cells
(``LOWEST_AVG_AGE``, ``HIGHEST_AVG_AGE``): 12.0 years on 7 deaths in a tract
of Chattahoochee County, where much of the Fort Benning army post lies
(2021-2025; served again since the 2026-10-30 extension of decision 8, whose
complementary tracts have 9 or more deaths), and 87.8 on 308 deaths in a
Fulton County tract (2006-2010).

Quality checks (§15b): the shared ``tract_rows_only`` and
``every_tract_in_every_window``; ``deaths_and_average_age_suppressed_together``
(co-null), ``published_deaths_at_least_five`` (OASIS's marker rule) and
``average_age_to_one_decimal`` (structural) and ``no_lone_null_tract_in_a_county``
(the complementary suppression). No partition or component reconciliation
applies (two columns, no categoricals).

Usage:
    uv run python -m src.etl.health.oasis.deaths_all_causes_tract.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _tract_maps as tm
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

TOPIC = "deaths_all_causes_tract"
BRONZE_DIR = tm.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/deaths_all_causes_tract")
TRACTS_DIM = tm.TRACTS_DIM

COUNT = "num_deaths"
KEY_METRIC = "avg_age_at_death"
METRIC_COLUMNS = [COUNT, KEY_METRIC]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    COUNT,
    KEY_METRIC,
    "detail_level",
]
TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    COUNT: pl.Int64,
    KEY_METRIC: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "tract_geoid"]
DEDUP_KEYS = {"tract": NATURAL_KEYS}

# No one has lived past 122, so an average age at death above 120 is
# impossible: the run stops (a pinned export with such a value is a bad pull).
AGE_MAX = 120

# =============================================================================
# 2. Documented extremes (§4b: extreme-but-conceivable, preserved + pinned)
# =============================================================================

# The run stops if either moves; the prose reads them from here and gold.
# Lowest on a served cell: since decision 8's extension (2026-10-30) picks
# complementary tracts of 9+ deaths, the 2021-2025 tract 13053020203 (12.0 on
# 7 deaths) is served again; before it, 13053020201 (16.8 on 6, 2001-2005).
LOWEST_AVG_AGE = {
    "year": 2025,
    "tract_geoid": "13053020203",
    KEY_METRIC: 12.0,
    COUNT: 7,
    "where": (
        "a tract of Chattahoochee County, where much of the Fort Benning army post lies"
    ),
}
HIGHEST_AVG_AGE = {
    "year": 2010,
    "tract_geoid": "13121009607",
    KEY_METRIC: 87.8,
    COUNT: 308,
    "where": "a Fulton County tract",
}

# Bronze columns read but not stored (reason recorded on the manifest).
NOT_IN_GOLD = {
    "title row": (
        "names the measure and window, checked against the file name; the "
        "window becomes year"
    ),
    "trailer": (
        "suppression note (checked; carried by null_meaning), Created: stamp "
        "(pinned date, on the manifest note export_created), copyright and "
        "citation (in the contract source)"
    ),
    "ypll75_*.xlsx": (
        "YPLL 75, a second measure family (premature_death_ypll_tract); read "
        "only for the complementary suppression and its county-total check"
    ),
}

# =============================================================================
# 3. Read + build
# =============================================================================


def read_bronze(manifest: TransformManifest) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Read and check both measures; one gold-shaped row per window x tract,
    and the complementary-suppression cells (decision 8; YPLL is read only
    for its tie-break)."""
    # The whole directory's file set is pinned, YPLL included: a new window
    # or measure must go through /bronze-data-structure and the pins first.
    tm.check_file_set(tm.MEASURES)
    deaths = tm.read_measure(tm.DEATHS, manifest)
    avg_age = tm.read_measure(tm.AVG_AGE, manifest)
    for frame, what in ((deaths, "deaths"), (avg_age, "average age")):
        tm.check_tracts(frame, what, TRACTS_DIM)
    tm.check_window_pins(deaths, tm.DEATHS_PINS, "deaths")
    tm.check_window_pins(avg_age, tm.AVG_AGE_MARKER_COUNTS, "average age")
    # OASIS hides the average exactly where deaths are '0-4' (fewer than 5):
    # the two NULL sets must be the same cells, or the export changed.
    tm.check_same_suppression(deaths, avg_age, "deaths '0-4' vs average age '*'")
    ypll = tm.read_measure(tm.YPLL75, manifest)
    tm.check_tracts(ypll, "ypll75", TRACTS_DIM)
    secondary, stats = tm.secondary_suppression(deaths, ypll, TRACTS_DIM)
    manifest.add_note("complementary_suppression", stats)
    # Decision 8 proved against OASIS's county totals (the county topics'
    # gold, summed over each window): stops the run if a residual could give
    # a '0-4' tract away.
    residuals = tm.check_county_residuals(
        deaths, ypll, secondary, tm.county_window_totals()
    )
    manifest.add_note(
        "complementary_suppression_county_check",
        residuals
        | {
            "county_totals_from": [
                str(tm.COUNTY_DEATHS_GOLD),
                str(tm.COUNTY_YPLL_GOLD),
            ]
        },
    )

    for (year,), part in deaths.group_by("year", maintain_order=True):
        manifest.record_bronze(int(year), part.height)

    # Both files list every tract once per window (checked), so the join is
    # one-to-one; a count is whole by the reader's step check.
    joined = deaths.select(
        "year", "tract_geoid", pl.col("value").cast(pl.Int64).alias(COUNT)
    ).join(
        avg_age.select("year", "tract_geoid", pl.col("value").alias(KEY_METRIC)),
        on=NATURAL_KEYS,
        how="inner",
        validate="1:1",
    )
    if joined.height != deaths.height:
        raise RuntimeError(f"join kept {joined.height} of {deaths.height} rows")
    return (
        joined.with_columns(
            pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
            pl.lit("tract").alias("detail_level"),
        ),
        secondary,
    )


def check_values(gold: pl.DataFrame) -> None:
    """Stop on any value OASIS's own rules make impossible (no §4b mask)."""
    small = gold.filter(pl.col(COUNT) < 5)
    if small.height:
        raise RuntimeError(f"published deaths under 5: {small.head(5).rows()}")
    bad_age = gold.filter((pl.col(KEY_METRIC) < 0) | (pl.col(KEY_METRIC) > AGE_MAX))
    if bad_age.height:
        raise RuntimeError(f"average age outside 0-{AGE_MAX}: {bad_age.head(5).rows()}")


def check_documented_extremes(gold: pl.DataFrame) -> None:
    """Stop unless the lowest and highest average ages are the pinned cells."""
    published = gold.filter(pl.col(KEY_METRIC).is_not_null())
    for pin, row in (
        (LOWEST_AVG_AGE, published.sort(KEY_METRIC, *NATURAL_KEYS).row(0, named=True)),
        (
            HIGHEST_AVG_AGE,
            published.sort(
                KEY_METRIC, *NATURAL_KEYS, descending=[True, False, False]
            ).row(0, named=True),
        ),
    ):
        got = {k: row[k] for k in ("year", "tract_geoid", KEY_METRIC, COUNT)}
        want = {k: pin[k] for k in got}
        if got != want:
            raise RuntimeError(f"documented extreme moved: {got} != pinned {want}")


def build_gold(manifest: TransformManifest) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Read, harmonize, guard, dedup, null geography, then the complementary
    suppression (decision 8). Returns gold and the secondary cells."""
    rows, secondary = read_bronze(manifest)
    combined = pl.concat(harmonize_columns([rows], STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (one row per window x tract, checked
    # by the reader); were a key repeated, the published count would win.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=COUNT)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    check_values(combined)
    combined = tm.apply_secondary(combined, secondary, [COUNT, KEY_METRIC], manifest)
    check_documented_extremes(combined)
    return combined, secondary


# =============================================================================
# 4. Manifest notes and gold-derived figures for the prose
# =============================================================================


def zero_population_tracts() -> set[str]:
    """Tracts with no residents in the 2020 Census (water, special use)."""
    dim = pl.read_parquet(TRACTS_DIM, columns=["tract_geoid", "population_2020"])
    return set(dim.filter(pl.col("population_2020") == 0)["tract_geoid"])


def window_stats(gold: pl.DataFrame, secondary: pl.DataFrame) -> pl.DataFrame:
    """Per window: OASIS's '0-4' cells (and how many lie in no-resident
    tracts), the complementary cells, published deaths and the
    deaths-weighted mean of the tract averages (our calculation, over
    published tracts)."""
    empty = zero_population_tracts()
    second = secondary.select("year", "tract_geoid", pl.lit(True).alias("_second"))
    marked = gold.join(second, on=["year", "tract_geoid"], how="left")
    oasis = pl.col(COUNT).is_null() & pl.col("_second").is_null()
    return (
        marked.group_by("year")
        .agg(
            suppressed=oasis.sum(),
            secondary=pl.col("_second").fill_null(False).sum(),
            suppressed_no_residents=(
                oasis & pl.col("tract_geoid").is_in(list(empty))
            ).sum(),
            published_deaths=pl.col(COUNT).sum(),
            weighted_mean_age=(pl.col(KEY_METRIC) * pl.col(COUNT)).sum()
            / pl.col(COUNT).filter(pl.col(KEY_METRIC).is_not_null()).sum(),
            min_age=pl.col(KEY_METRIC).min(),
            max_age=pl.col(KEY_METRIC).max(),
        )
        .sort("year")
    )


def add_manifest_notes(manifest: TransformManifest, stats: pl.DataFrame) -> None:
    manifest.add_note("not_in_gold", NOT_IN_GOLD)
    manifest.add_note(
        "year_convention",
        "year = the window's end year; each row is a 5-year total (deaths) or "
        "the average over the window's deaths (age)",
    )
    manifest.add_note(
        "suppression",
        {
            "rule": (
                "OASIS '0-4' deaths -> num_deaths NULL; '*' average age -> "
                "avg_age_at_death NULL; same cells, checked; never filled in. "
                "Complementary suppression (decision 8, extended 2026-10-30) "
                "NULLs both on one more tract in every county-window with a "
                "'0-4' tract: the smallest _tract_maps.pick_hash among the "
                "published tracts with 20+ deaths (else 9+)."
            ),
            "by_window": {
                str(r["year"]): {
                    "suppressed_cells": r["suppressed"],
                    "complementary_cells": r["secondary"],
                    "in_tracts_with_no_2020_residents": r["suppressed_no_residents"],
                }
                for r in stats.iter_rows(named=True)
            },
        },
    )
    manifest.add_note(
        "window_summary",
        {
            str(r["year"]): {
                "published_deaths": r["published_deaths"],
                "deaths_weighted_mean_age_our_calculation": round(
                    r["weighted_mean_age"], 2
                ),
                "min_avg_age": r["min_age"],
                "max_avg_age": r["max_age"],
            }
            for r in stats.iter_rows(named=True)
        },
    )
    manifest.add_note(
        "documented_extremes",
        {"lowest": LOWEST_AVG_AGE, "highest": HIGHEST_AVG_AGE},
    )


# =============================================================================
# 5. Contract prose
# =============================================================================


def _window_of(year: int) -> str:
    return next(w.label for w in tm.WINDOWS if w.year == year)


def limitations(stats: pl.DataFrame, secondary_stats: dict) -> str:
    """The contract ``limitations``; the must-see caveats come first.

    Data Talk reads only what ``_truncate_at_sentence(limitations, 500)``
    keeps: the 5-year totals, the age-structure caveat, tract rows only and
    both kinds of NULL ('0-4' and the complementary cells) all end before
    character 500 (``check_limitations_cut``).
    """
    last = stats.row(-1, named=True)
    low, high = LOWEST_AVG_AGE, HIGHEST_AVG_AGE
    return (
        "Deaths of a 2020 census tract's residents from all causes, summed over "
        f"a fixed 5-year window (year {tm.WINDOWS[-1].year} = "
        f"{tm.WINDOWS[-1].label}), not one year. Average age at death mostly "
        "reflects the tract's age mix (young adults, a nursing home), not only "
        "its mortality risk; it is not life expectancy. Tract rows only: no "
        "county or Georgia rows. Deaths and average age are NULL where OASIS "
        "shows '0-4' (under 5 deaths) and in one more tract (5+ deaths) in "
        "some counties, to shield '0-4' tracts from county totals. "
        # --- Data Talk's cut ends above. ---
        "OASIS's own definition says the average age at death is not life "
        "expectancy and, for all causes, is heavily influenced by the age "
        "distribution of the area. Tract averages run from "
        f"{low[KEY_METRIC]:.1f} years ({low[COUNT]} deaths in {low['where']}, "
        f"{_window_of(low['year'])}) to {high[KEY_METRIC]:.1f} "
        f"({high[COUNT]} deaths in {high['where']}, "
        f"{_window_of(high['year'])}). "
        f"{tm.NOT_SUMMABLE_SENTENCE} '0-4' means 0 to 4, so a NULL does not "
        f"mean at least one death: {last['suppressed_no_residents']} of the "
        f"{last['suppressed']} '0-4' tracts of {tm.WINDOWS[-1].label} had no "
        "residents in the 2020 Census (water or special-use areas). "
        f"{tm.secondary_sentence(secondary_stats)} "
        f"{tm.CONFIDENTIALITY_SENTENCE} {tm.NO_TRACT_RATES_SENTENCE} "
        "A death rate would need a tract population, our own calculation. "
        "The windows share no year, so a tract's five rows are a trend at "
        "five-year steps, but tract populations change between windows (some "
        "tracts that are populous now had under 5 deaths in 2001-2005), so a "
        "change in deaths can reflect growth, a new facility such as a nursing "
        "home or prison, or how OASIS placed older records on 2020 tracts. "
        f"{tm.GEOGRAPHY_SENTENCE} "
        f"{tm.RESIDENCE_SENTENCE} {tm.NEWEST_WINDOW_SENTENCE} "
        f"{tm.COUNTY_TOPICS_SENTENCE} county_fips is always NULL: the tracts "
        "dimension gives each tract's county."
    )


USAGE = (
    "Join the tracts dimension on tract_geoid for the tract's name, county "
    "and 2020 population. Compare tracts by avg_age_at_death only beside "
    "their age mix (the population's ages, for example from ACS tract age "
    "tables): a low average marks a young population as much as early "
    "deaths. Follow one tract over the five windows (year 2005 to 2025) to "
    "see change. To combine tracts, weight each average by its deaths: "
    "SUM(avg_age_at_death * num_deaths) / SUM(num_deaths) over rows where "
    "both are published, our calculation from averages rounded to 0.1 year, "
    "never a plain average of tract averages; it leaves out the '0-4' tracts. "
    "num_deaths is a 5-year total: divide by 5 for a yearly average. Never "
    "add tracts into a county or Georgia total (the '0-4' tracts are left "
    "out); use the county OASIS topics for county figures. Read directly with "
    "DuckDB over Parquet."
)


def column_declarations(gold: pl.DataFrame, n_secondary: int) -> list[dict]:
    """The column declaration, in STANDARD_COLUMNS order (minus detail_level)."""
    latest = tm.WINDOWS[-1].year
    example = (
        gold.filter((pl.col("year") == latest) & pl.col(KEY_METRIC).is_not_null())
        .sort("tract_geoid")
        .row(0, named=True)
    )
    return [
        *tm.key_column_declarations(example["tract_geoid"]),
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": example[COUNT],
            "null_meaning": (
                f"{tm.COUNT_NULL_MEANING} {tm.secondary_null_meaning(n_secondary)}"
            ),
            "description": (
                "Deaths of the tract's residents from all causes, summed over "
                "the 5-year window (OASIS's count; divide by 5 for a yearly "
                "average). NULL where OASIS shows '0-4' (fewer than 5, possibly "
                "none), and in one more tract (5 or more deaths) of some "
                "counties, our complementary suppression to shield the '0-4' "
                "tracts from county totals. The deaths avg_age_at_death "
                "averages over. No tract "
                "population is published, so counts are not comparable across "
                "tracts of different sizes."
            ),
            "short_description": (
                "Deaths of residents, all causes, in the 5-year window"
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "score",
            "value_min": 0,
            "value_max": AGE_MAX,
            "key_metric": True,
            "example": example[KEY_METRIC],
            "null_meaning": (
                "OASIS shows '*': the average age is not published on fewer "
                "than 5 deaths. Exactly the tracts and windows whose num_deaths "
                "is NULL: OASIS's '0-4' cells, and the "
                f"{n_secondary} complementary cells (our mask) where both are "
                "withheld to shield the '0-4' tracts from county totals."
            ),
            "description": (
                "Average age at death, in years to 0.1, of the tract's residents "
                "who died in the window, all causes (OASIS: the sum of the ages "
                "at death divided by the number of deaths). It mostly reflects "
                "the tract's age structure: a tract of young adults (a military "
                "post, a college) averages low, one around a nursing home high. "
                "Not life expectancy. NULL where OASIS shows '*' (fewer than 5 "
                "deaths), and on the complementary cells (5 or more deaths, "
                "our mask; see num_deaths). An average outside 0-120 years "
                "would stop the run."
            ),
            "short_description": (
                "Average age at death of the tract's residents who died in the "
                "window; reflects the tract's age mix, not life expectancy"
            ),
        },
    ]


TOPIC_QUALITY_CHECKS = [
    {
        "name": "deaths_and_average_age_suppressed_together",
        "description": (
            "OASIS hides the average age ('*') exactly where it shows deaths as "
            "'0-4', and the complementary suppression NULLs both: num_deaths "
            "and avg_age_at_death are NULL on the same rows."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE (num_deaths IS NULL) <> (avg_age_at_death IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_deaths_at_least_five",
        "description": (
            "OASIS shows fewer than 5 deaths as '0-4' (NULL here), so every "
            "published count is 5 or more."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            "WHERE num_deaths IS NOT NULL AND num_deaths < 5"
        ),
        "mustBe": 0,
    },
    {
        "name": "average_age_to_one_decimal",
        "description": "OASIS publishes the average age at death to 0.1 year.",
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE avg_age_at_death IS NOT NULL "
            "AND ABS(avg_age_at_death * 10 - ROUND(avg_age_at_death * 10)) > 1e-6"
        ),
        "mustBe": 0,
    },
]


def check_limitations_cut(text: str) -> None:
    """Data Talk sees limitations cut at the last full stop before 500
    characters: the window, age-mix, tract-rows and both-NULLs sentences must
    survive it (``src/etl/health/CLAUDE.md``)."""
    from src.datatalk.answerer import _truncate_at_sentence

    cut = _truncate_at_sentence(text, 500)
    for needle in ("not one year", "not life expectancy", "Tract rows only", "5+"):
        if needle not in cut:
            raise ValueError(f"limitations: {needle!r} falls outside Data Talk's cut")


def emit_contract(
    gold: pl.DataFrame, stats: pl.DataFrame, secondary_stats: dict, n_secondary: int
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    first, last = tm.WINDOWS[0], tm.WINDOWS[-1]
    text = limitations(stats, secondary_stats)
    check_limitations_cut(text)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Deaths of Georgia residents from all causes by 2020 census tract "
            f"of residence, summed over OASIS's fixed 5-year windows "
            f"{first.label} through {last.label}, with the average age at death "
            "of those deaths, from the Georgia Department of Public Health's "
            "OASIS Mapping Tool. Tract rows only; fewer than 5 deaths show as "
            "'0-4' (NULL here), one more tract (5 or more deaths) is NULL in "
            "some counties to shield the '0-4' tracts from county totals, and "
            "no tract rates are published."
        ),
        title="Deaths and Average Age at Death by Census Tract",
        summary=(
            "Deaths of residents and their average age at death for each "
            f"Georgia census tract, all causes, in 5-year windows {first.label} "
            f"to {last.label}."
        ),
        columns=column_declarations(gold, n_secondary),
        source=tm.source_text("deaths and average age at death"),
        source_url=tm.SOURCE_URL,
        update_frequency="annual",
        year_range=(first.year, last.year),
        limitations=text,
        usage=USAGE,
        quality_checks=[
            *tm.shared_quality_checks(),
            *TOPIC_QUALITY_CHECKS,
            tm.lone_null_check(COUNT),
        ],
        year_meaning=tm.year_meaning(),
        year_window=tm.YEAR_WINDOW,
        # OASIS's '0-4' and '*' cells are NULL; no zero is published (true
        # zeros are inside '0-4', which null_meaning says).
        suppressed_to_null=True,
        search_aliases={
            "en": [
                "deaths by neighborhood",
                "number of deaths",
                "death counts",
                "people dying",
                "neighborhood mortality",
                "average age at death",
                "lifespan",
                "how long people live",
                "small area deaths",
            ],
            "es": [
                "muertes por vecindario",
                "número de muertes",
                "defunciones",
                "muerte",
                "mortalidad por vecindario",
                "edad promedio al morir",
                "edad al morir",
                "longevidad",
                "cuánto tiempo viven",
            ],
        },
    )


# =============================================================================
# 6. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    gold, secondary = build_gold(manifest)
    stats = window_stats(gold, secondary)
    add_manifest_notes(manifest, stats)

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(gold, required_non_null=["year", "tract_geoid"])

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold, GOLD_DIR, STANDARD_COLUMNS, detail_level_files=HEALTH_DETAIL_LEVEL_FILES
    )
    manifest.write(GOLD_DIR)

    emit_contract(
        gold,
        stats,
        manifest.notes["complementary_suppression"],
        secondary.height,
    )

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height} rows")


if __name__ == "__main__":
    main()
