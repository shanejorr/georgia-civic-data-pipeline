"""Transform OASIS tract YPLL 75 into premature_death_ypll_tract.

Years of potential life lost before age 75 (YPLL 75) by Georgia residents,
all causes, for each of the 2,796 2020 census tracts of residence, in five
fixed 5-year windows (2001-2005 through 2021-2025), as the Georgia
Department of Public Health's OASIS Mapping Tool exports them
(``docs/health-data-sources.md`` A1, "Tract exports").

Bronze: the shared directory ``data/bronze/health/oasis/maps_mortality``
(``topic-status.yaml`` lists it in this topic's ``bronze:`` field), one Save
Data workbook per measure and window. This topic reads ``ypll75_*.xlsx``
(the metric) and ``deaths_*.xlsx`` (only to find the tracts the small-cell
mask covers); ``avg_age_*.xlsx`` belongs to the sibling topic
``deaths_all_causes_tract``. Reading, the window and tract pins, the deaths
pins, the complementary suppression and the shared tract prose are the
sibling's helper ``src/etl/health/oasis/_tract_maps.py``; this file adds the
YPLL pins, the YPLL-against-deaths checks, the small-cell mask and the YPLL
prose.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 2): YPLL 75 counts years of life lost,
not deaths, so it is its own family; deaths and average age at death are
family 1 (``deaths_all_causes_tract``). One metric column.

Key metric (§4c): ``num_ypll_75`` (``unit: count``; decided by Shane
2026-10-27): no tract rate is published, so the years themselves are the
headline. OASIS counts each death at the middle of its year of age, so values
end in .0 or .5 (an infant death adds 74.5); the validator has no
whole-number rule for counts. **Never a ``metric_component``** (decided
2026-10-27): Data Talk's Poisson comparison would treat each lost year as an
independent event, and years come in clumps. No ``pooled_rates`` (no rate).

Decisions (each with its reason):

1. **Rows: tract rows only.** No county or state rows: summing tracts would
   leave out the masked cells and so understate the total, and a state row
   beside them would let the masked cells' sum be read off as a residual
   (``src/etl/health/CLAUDE.md``, "never undo a publisher's suppression").
   ``county_fips`` is NULL on every row (the health two-FK layout: exactly
   one geography key; the tracts dimension gives the county).
2. **``year`` is each window's end year** (2005, 2010, 2015, 2020, 2025),
   the platform convention for pooled periods; ``year_meaning`` names the
   windows (the helper's ``year_description`` / ``year_meaning``). The
   windows are consecutive and share no years. The contract ``year_window``
   (``tm.YEAR_WINDOW``) declares them: MCP and Data Talk name each figure's
   window, allow a trend across windows, and answer a year inside one with
   that window (``src/etl/health/CLAUDE.md``, Year semantics).
3. **Small-cell mask (decided by Shane, 2026-10-27).** YPLL is NULL wherever
   the tract's deaths are ``0-4`` in the same window: OASIS publishes YPLL
   there, and on so few deaths it can reveal one person's age at death
   (2021-2025: one such tract shows 0.5 years, a single death at 74). The
   published values masked per window (11 / 4 / 5 / 5 / 5) are recorded with
   ``record_masked`` (one event per window) and the note
   ``ypll_mask_by_window``; the cells carry a ``null_meaning``, and
   ``limitations`` says tract YPLL no longer sums to the state. The deaths
   count stays out of gold (the sibling topic serves it): ``null_meaning``
   and ``limitations`` state the mask.
4. **OASIS's own ``0-4`` YPLL cells** (12 / 10 / 10 / 10 / 10, pinned) all
   fall in tracts whose deaths are ``0-4`` (checked every run: the run stops
   otherwise), so the mask already covers them. They are provably 0 (the
   published tract YPLL sums equal OASIS's Georgia YPLL exactly, below), but
   they are NULL like the rest of the masked cells, and the contract never
   says which masked cells are zero.
5. **Reconciliation, checked every run:** before the mask, the published
   tract YPLL sums to OASIS's Georgia YPLL 75 exactly in every window
   (``YPLL_PINS``, through ``_tract_maps.check_window_pins``). The Georgia
   figures (``STATE_YPLL_75``) are the Data Table Tool's Georgia row of
   "All NCHS Rankable Causes" (every death) in
   ``data/bronze/health/oasis/dtt_mortality``, summed over each window's five
   years when this transform was written (2026-10-28); they are pinned here,
   not re-read, since that directory is not in this topic's ``bronze:``
   list. After the mask the sums fall short; no state figure or residual is
   stored.
6. **Tracts with no 2020 residents** (12 water and special-use tracts,
   ``...980000`` / ``...990000``) keep YPLL where OASIS placed 5 or more
   residents' deaths in them in a window (1 / 2 / 1 / 0 / 0 tracts; 1 / 2 /
   0 / 0 / 0 under decision 7's first rule, whose complementary cell took
   the 2011-2015 one; the prose reads the figures from gold); they are in
   the tracts dimension.
7. **Complementary suppression (decision 8, Shane 2026-10-29; extended
   2026-10-30 by the orchestrator to complete its intent, never undo a
   publisher's suppression).** OASIS's county YPLL and deaths (the county
   topics, summed over a window) equal the sums of the county's tracts as
   OASIS publishes them (734 county-windows with no ``0-4`` tract, checked
   every run), so in a county-window with any masked tract the county total
   minus the published tracts gives the masked tracts' total: one masked
   tract is given away (48 county-windows; Clayton 2021-2025: 0.5 years),
   and several can still be read (McIntosh 2001-2005 and Chatham 2016-2020:
   one death left over, whose age the YPLL residual gives). Every such
   county-window (61, 13/10/12/13/13 by window) gets one complementary
   tract, picked without looking at its deaths: among the published tracts
   with 20 or more deaths, the one with the smallest
   ``_tract_maps.pick_hash`` (SHA-256 of window end year and GEOID), else
   the same among tracts with 9 or more (5 + 4; fallback windows on the
   manifest). It is NULL too, the same tract as in
   ``deaths_all_causes_tract`` (``_tract_maps.secondary_suppression`` /
   ``apply_secondary``). The hash pick (orchestrator decision, 2026-10-30)
   replaced a fewest-deaths pick that a reader who knows the rule could use
   to narrow 17 of the 61 county-windows.
   ``_tract_maps.check_county_residuals`` proves it every run against the
   county topics' window totals (their gold, built first); recorded per
   window as masked values, with a ``null_meaning``, a ``limitations``
   sentence and the quality check ``no_lone_null_tract_in_a_county``. The
   served prose says the extra NULL holds 5 or more deaths, never how it is
   picked.

Reading (``_tract_maps.read_measure``): every workbook's title, header,
trailer note and ``Created:`` stamp; one row per Georgia tract, sorted and
equal to the tracts dimension's GEOIDs (``check_tracts``); every value a
non-negative half-year (YPLL) or whole number (deaths) or exactly ``0-4``;
the exact file set of the directory (``check_file_set``). Read loss is
recorded per file by the helper (raw = the data block's rows). This topic
adds: YPLL never above 74.5 years per death (4 deaths where deaths are
``0-4``), and the per-window counts on the manifest.

Dedup tie-break: a documented no-op. Each window is one workbook with one
row per tract (checked), so no (year, tract) key repeats; ``sort_col`` is the
key metric (a published value would win) and the collision guard runs first.

§4b masks: none for impossible values (every published YPLL is a
non-negative half-year within 74.5 years per death). The masks are the
platform's small-cell rule (decision 3) and the complementary suppression
(decision 7), each recorded with ``record_masked``.
Extreme-but-conceivable values are preserved (the largest, 6,023.5 years in
2021-2025, is a tract with hundreds of deaths).

Quality checks (§15b): the helper's ``shared_quality_checks`` (tract rows
only; every tract once in every pinned window) plus YPLL in half-year steps,
every published YPLL above 0 (a tract with 5+ deaths and none before 75
would show OASIS's ``0-4``, and the run stops on that) and no county-window
with exactly one NULL tract (decision 7). No partition, co-null or
component shape applies: one metric, no categorical.

Review fix (data-review-claude Fix 1, 2026-10-28): ``null_meaning`` says a
NULL can stand for 0 or more (OASIS's own ``0-4`` YPLL cells are 0), without
saying which cells are 0 (decision 4).

Usage:
    uv run python -m src.etl.health.oasis.premature_death_ypll_tract.transform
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

TOPIC = "premature_death_ypll_tract"
BRONZE_DIR = tm.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/premature_death_ypll_tract")

KEY_METRIC = "num_ypll_75"
METRIC_COLUMNS = [KEY_METRIC]
STANDARD_COLUMNS = ["year", "county_fips", "tract_geoid", KEY_METRIC, "detail_level"]
TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    KEY_METRIC: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid"]
DEDUP_KEYS = {"tract": ["year", "tract_geoid"]}

# OASIS counts each death at the middle of its year of age: 75 - (age + 0.5),
# so one death adds at most 74.5 years (an infant).
MAX_YEARS_PER_DEATH = 74.5
# Where deaths are '0-4', at most 4 deaths lie behind the YPLL.
MAX_SMALL_CELL_DEATHS = 4

# OASIS's Georgia YPLL 75 per window end year: the Data Table Tool's Georgia
# row of "All NCHS Rankable Causes" (every death) in health/oasis/dtt_mortality,
# summed over the window's five years (read 2026-10-28; decision 5).
STATE_YPLL_75 = {
    2005: 3_380_215.0,
    2010: 3_482_170.5,
    2015: 3_514_062.5,
    2020: 3_946_201.0,
    2025: 4_426_981.5,
}
# ypll75_*.xlsx per window: OASIS's '0-4' cells (bronze report) and the sum of
# the published cells, which equals Georgia's YPLL (the '0-4' cells are 0).
YPLL_MARKER_COUNTS = {2005: 12, 2010: 10, 2015: 10, 2020: 10, 2025: 10}
YPLL_PINS = {
    year: tm.WindowPin(YPLL_MARKER_COUNTS[year], STATE_YPLL_75[year])
    for year in tm.YEARS
}

# =============================================================================
# 2. Reading and checks
# =============================================================================


def read_windows(manifest: TransformManifest) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Every window's tracts: YPLL (unmasked) with the deaths cell beside it,
    and the complementary-suppression cells (decision 7).

    Columns: ``year``, ``tract_geoid``, ``num_ypll_75`` (NULL where OASIS
    shows '0-4'), ``ypll_small`` (that marker), ``deaths`` (NULL where
    '0-4') and ``deaths_small``.
    """
    # The directory must hold exactly the three measures' pinned windows.
    tm.check_file_set()
    ypll = tm.read_measure(tm.YPLL75, manifest)
    deaths = tm.read_measure(tm.DEATHS, manifest)
    tm.check_tracts(ypll, "ypll75")
    tm.check_tracts(deaths, "deaths")
    # Marker counts, and the published sums: YPLL's equal Georgia's (decision 5).
    tm.check_window_pins(ypll, YPLL_PINS, "ypll75")
    tm.check_window_pins(deaths, tm.DEATHS_PINS, "deaths")
    # Gold rows come from the YPLL exports (one per tract); the deaths
    # exports only locate the mask, so only YPLL rows count as bronze rows.
    for (year,), part in ypll.group_by("year", maintain_order=True):
        manifest.record_bronze(year, part.height)
    secondary, stats = tm.secondary_suppression(deaths, ypll)
    manifest.add_note("complementary_suppression", stats)
    # Decision 7 proved against OASIS's county totals (the county topics'
    # gold, summed over each window): stops the run if a residual could give
    # a masked tract away.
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
    keys = ["year", "tract_geoid"]
    frame = ypll.select(
        *keys,
        pl.col("value").alias(KEY_METRIC),
        pl.col("suppressed").alias("ypll_small"),
    ).join(
        deaths.select(
            *keys,
            pl.col("value").alias("deaths"),
            pl.col("suppressed").alias("deaths_small"),
        ),
        on=keys,
        how="inner",
        validate="1:1",
    )
    return frame, secondary


def check_ypll_against_deaths(frame: pl.DataFrame) -> dict[int, dict]:
    """Stop unless YPLL fits its deaths; return the per-window counts.

    OASIS's '0-4' YPLL cells must all lie in '0-4' deaths tracts (the mask
    and null_meaning assume it), and no tract's YPLL may exceed 74.5 years
    per death.
    """
    outside = frame.filter(pl.col("ypll_small") & ~pl.col("deaths_small"))
    if outside.height:
        raise ValueError(
            f"{outside.height} YPLL '0-4' cell(s) in tracts with 5+ deaths: "
            f"{outside.select('year', 'tract_geoid').head(5).rows()}"
        )
    cap = pl.col("deaths").fill_null(MAX_SMALL_CELL_DEATHS) * MAX_YEARS_PER_DEATH
    over = frame.filter(pl.col(KEY_METRIC) > cap)
    if over.height:
        raise ValueError(f"YPLL above 74.5 years per death: {over.head(5).rows()}")
    stats = (
        frame.group_by("year")
        .agg(
            deaths_0_4_tracts=pl.col("deaths_small").sum(),
            ypll_0_4_cells=pl.col("ypll_small").sum(),
            ypll_published_on_0_4_deaths=(
                pl.col("deaths_small") & pl.col(KEY_METRIC).is_not_null()
            ).sum(),
            max_years_per_death=(pl.col(KEY_METRIC) / pl.col("deaths")).max().round(2),
        )
        .sort("year")
    )
    return {row.pop("year"): row for row in stats.iter_rows(named=True)}


def mask_small_death_tracts(
    frame: pl.DataFrame, manifest: TransformManifest, counts: dict[int, dict]
) -> pl.DataFrame:
    """NULL YPLL wherever the tract's deaths are '0-4' in the same window.

    The platform's small-cell rule (decided by Shane, 2026-10-27): OASIS
    publishes YPLL there, which can reveal one person's age at death. OASIS's
    own '0-4' YPLL cells are already NULL and lie in those tracts.
    """
    for year, row in counts.items():
        manifest.record_masked(
            KEY_METRIC,
            row["ypll_published_on_0_4_deaths"],
            "small-cell rule (decided by Shane 2026-10-27): YPLL that OASIS "
            "publishes for a tract whose deaths are '0-4' in the same window is "
            "NULLed (it can reveal one person's age at death); OASIS's own "
            "'0-4' YPLL cells, all in those tracts, are NULL as published",
            years=[year],
        )
    return frame.with_columns(
        pl.when(pl.col("deaths_small"))
        .then(None)
        .otherwise(pl.col(KEY_METRIC))
        .alias(KEY_METRIC)
    )


# =============================================================================
# 3. Gold assembly
# =============================================================================


def build_gold(frame: pl.DataFrame) -> pl.DataFrame:
    """Tract rows in the gold layout: harmonize, guard, dedup, null geography."""
    rows = frame.select(
        "year",
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        "tract_geoid",
        KEY_METRIC,
        pl.lit("tract").alias("detail_level"),
    )
    combined = pl.concat(harmonize_columns([rows], STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (one workbook row per tract and
    # window, checked); were a key ever repeated, the published value wins.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=KEY_METRIC)
    # Tract rows keep only tract_geoid (HEALTH_DOMAIN_CONFIG: one geography
    # key per row; county_fips is already NULL and stays so).
    return null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def gold_facts(
    gold: pl.DataFrame, counts: dict[int, dict], secondary: pl.DataFrame
) -> dict:
    """Figures the contract prose quotes, read from the gold just built."""
    dim = pl.read_parquet(tm.TRACTS_DIM, columns=["tract_geoid", "population_2020"])
    zero_population = dim.filter(pl.col("population_2020") == 0)[
        "tract_geoid"
    ].to_list()
    nulls = dict(
        gold.group_by("year")
        .agg(pl.col(KEY_METRIC).is_null().sum())
        .sort("year")
        .iter_rows()
    )
    second = dict(secondary.group_by("year").len().iter_rows())
    expected = {
        year: row["deaths_0_4_tracts"] + second.get(year, 0)
        for year, row in counts.items()
    }
    if nulls != expected:
        raise ValueError(
            f"NULL cells per window {nulls} != the masked tracts {expected}"
        )
    zero_pop_served = dict(
        gold.filter(
            pl.col("tract_geoid").is_in(zero_population)
            & pl.col(KEY_METRIC).is_not_null()
        )
        .group_by("year")
        .len()
        .sort("year")
        .iter_rows()
    )
    top = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    return {
        "nulls_by_year": nulls,
        "small_cell_nulls_by_year": {
            year: row["deaths_0_4_tracts"] for year, row in counts.items()
        },
        "secondary_by_year": {year: second.get(year, 0) for year in tm.YEARS},
        "secondary_cells": secondary.height,
        "zero_population_tracts": len(zero_population),
        "zero_population_tracts_with_ypll_by_year": zero_pop_served,
        "largest": {k: top[k] for k in ("year", "tract_geoid", KEY_METRIC)},
    }


# =============================================================================
# 4. Contract prose
# =============================================================================

WINDOWS_TEXT = f"{tm.WINDOWS[0].label} to {tm.WINDOWS[-1].label}"
# The helper's GEOGRAPHY_SENTENCE argues from whole-number death counts, which
# YPLL (half-years) is not; this topic states the boundary fact alone.
GEOGRAPHY_SENTENCE = (
    "Every window is on 2020 census tracts: OASIS's Mapping Tool has used 2020 "
    f"tract boundaries since {tm.TRACTS_SINCE}, for its earlier windows too "
    "(OASIS does not say how it placed earlier deaths on 2020 tracts)."
)


def _in_window_order(by_year: dict[int, int]) -> str:
    """``{2005: 23, ...}`` -> ``"23, 14, 15, 15 and 15"``."""
    values = [str(by_year.get(year, 0)) for year in tm.YEARS]
    return ", ".join(values[:-1]) + f" and {values[-1]}"


def limitations_text(facts: dict) -> str:
    """Contract limitations; the first three sentences sit inside Data Talk's
    ~500-character cut (``check_limitations_cut``)."""
    # Every NULL per window: the small-cell mask and the complementary cells.
    nulls = facts["nulls_by_year"]
    served = {
        y: n for y, n in facts["zero_population_tracts_with_ypll_by_year"].items() if n
    }
    zero_pop = (
        f"The {facts['zero_population_tracts']} tracts with no 2020 residents "
        "(water and special-use areas) still hold the deaths OASIS placed in "
        "them; YPLL is shown where they had 5 or more deaths ("
        + ", ".join(
            f"{n} tract{'s' if n > 1 else ''} in {window}"
            for window, n in (
                (w.label, served[w.year]) for w in tm.WINDOWS if w.year in served
            )
        )
        + ")."
        if served
        else ""
    )
    return " ".join(
        s
        for s in [
            "Years of potential life lost before age 75 (YPLL 75), summed over "
            "a 5-year window for each census tract's residents: a total, not a "
            "rate, so tracts with more people show more years lost.",
            "YPLL is NULL wherever the tract had fewer than 5 deaths in the "
            "window and in one more tract (5 or more deaths) of some counties, "
            "to shield them from county totals (our masks, "
            f"{min(nulls.values())}-{max(nulls.values())} tracts per window); "
            "tracts no longer add up to Georgia.",
            "For YPLL rates, use the county topic premature_death_ypll_nchs_rankable.",
            # Detail, after Data Talk's cut.
            "Each death before 75 adds 75 minus the age at death, counted at "
            "the middle of the year of age (74.5 years for an infant death), "
            "so values end in .0 or .5; deaths at 75 or older add nothing.",
            tm.WINDOW_SENTENCE,
            "The windows share no years, but a tract's total can change "
            "between windows because its population grew, shrank or aged, not "
            "only because early deaths became more or less common.",
            tm.TRACT_ROWS_SENTENCE,
            "The mask is the platform's: OASIS publishes YPLL for tracts with "
            "1-4 deaths, where it can reveal one person's age at death. Before "
            "the mask the tracts add up exactly to OASIS's Georgia YPLL 75; no "
            "state figure or residual that would reveal the masked tracts is "
            "stored.",
            tm.secondary_sentence(facts["complementary_suppression"]),
            tm.RESIDENCE_SENTENCE,
            GEOGRAPHY_SENTENCE,
            zero_pop,
            tm.NO_TRACT_RATES_SENTENCE,
            "All causes, all ages, races and sexes: the tract export is "
            "served at the Mapping Tool's defaults, with no breakdown.",
            "Not comparable head to head with the county YPLL topics, which "
            "are single years by cause, with rates.",
            tm.NEWEST_WINDOW_SENTENCE,
        ]
        if s
    )


USAGE = (
    "Filter by tract_geoid (join the tracts dimension for the tract's county "
    "and name) and compare windows with year. num_ypll_75 is a total, so a "
    "fair comparison between tracts needs a population you supply; for rates "
    "use the county YPLL topics. A sum over tracts leaves out the NULL "
    "(masked) tracts and so falls short of the true total; never compute the "
    "masked tracts as a residual."
)


def null_meaning(facts: dict) -> str:
    return (
        # Review fix (data-review-claude Fix 1): OASIS's own '0-4' YPLL cells
        # are 0 and NULL here too, so a NULL may hide 0; never say which.
        "The tract had fewer than 5 deaths in the window (OASIS shows them as "
        "'0-4'), so YPLL is withheld (our mask; "
        f"{_in_window_order(facts['small_cell_nulls_by_year'])} tracts in the "
        "windows "
        f"{WINDOWS_TEXT}): OASIS publishes YPLL for some of these tracts, and "
        "on so few deaths it can reveal one person's age at death. Never "
        "filled in: a NULL can stand for 0 (no deaths before 75) or more, so "
        "never read it as 0 or as a positive value. "
        f"{tm.secondary_null_meaning(facts['secondary_cells'])}"
    )


def column_declarations(facts: dict) -> list[dict]:
    """Columns in STANDARD_COLUMNS order (minus detail_level)."""
    return [
        *tm.key_column_declarations(facts["largest"]["tract_geoid"]),
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "count",
            "key_metric": True,
            "label": "Years of Potential Life Lost Before 75",
            "short_description": (
                "Years of life lost to deaths before age 75 in the tract over "
                "the 5-year window (a total, not a rate)."
            ),
            "null_meaning": null_meaning(facts),
            "description": (
                "Years of potential life lost before age 75 (YPLL 75), as "
                "OASIS publishes it: for each death of a tract resident before "
                "75 in the window, 75 minus the age at death counted at the "
                "middle of the year of age (74.5 for an infant death), summed "
                "over the window's deaths from all causes. Half-year values; "
                "a total, not a rate. NULL where the tract had fewer than 5 "
                "deaths in the window (our small-cell mask), and in one more "
                "tract (5 or more deaths) of some counties, our complementary "
                "suppression to shield the masked tracts from county totals."
            ),
        },
    ]


YPLL_QUALITY_CHECKS = [
    {
        "name": "ypll_in_half_years",
        "description": (
            "YPLL is in half-year steps: OASIS counts each death at the middle "
            "of its year of age."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL "
            f"AND {KEY_METRIC} * 2 <> ROUND({KEY_METRIC} * 2)"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_ypll_positive",
        "description": (
            "Every YPLL served is above 0: OASIS shows a tract's 0 as '0-4', "
            "and every such cell lies in a tract with 0-4 deaths (NULL here)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL "
            f"AND {KEY_METRIC} <= 0"
        ),
        "mustBe": 0,
    },
]


def check_limitations_cut(limitations: str) -> None:
    """Data Talk sees limitations cut at the last full stop before 500
    characters: the total-not-rate, both-masks and county-rate sentences
    must survive it (``src/etl/health/CLAUDE.md``)."""
    from src.datatalk.answerer import _truncate_at_sentence

    cut = _truncate_at_sentence(limitations, 500)
    needles = (
        "not a rate",
        "NULL wherever",
        "5 or more deaths",
        "no longer add up",
        "premature_death_ypll_nchs_rankable",
    )
    for needle in needles:
        if needle not in cut:
            raise ValueError(f"limitations: {needle!r} falls outside Data Talk's cut")


def emit_contract(facts: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    limitations = limitations_text(facts)
    check_limitations_cut(limitations)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Years of potential life lost before age 75 (YPLL 75) by Georgia "
            f"residents, all causes, for each of Georgia's {tm.TRACT_COUNT:,} "
            "census tracts (2020 boundaries) of residence, in 5-year windows "
            f"from {WINDOWS_TEXT}, from the Georgia Department of Public "
            "Health's OASIS Mapping Tool: each death before 75 adds 75 minus "
            "the age at death. Totals, not rates; NULL where a tract had fewer "
            "than 5 deaths in a window, and in one more tract (5 or more "
            "deaths) of some counties to shield the masked tracts from county "
            "totals."
        ),
        title="Years of Life Lost Before 75 by Census Tract",
        summary=(
            "Years of potential life lost before age 75 in each Georgia census "
            f"tract, all causes, 5-year totals from {WINDOWS_TEXT} (not rates)."
        ),
        columns=column_declarations(facts),
        source=tm.source_text(
            "Years of Potential Life Lost (YPLL) 75 (Deaths read only for the "
            "small-cell mask)"
        ),
        source_url=tm.SOURCE_URL,
        update_frequency="every 5 years (one new window)",
        year_range=(tm.YEARS[0], tm.YEARS[-1]),
        limitations=limitations,
        usage=USAGE,
        quality_checks=[
            *tm.shared_quality_checks(),
            *YPLL_QUALITY_CHECKS,
            tm.lone_null_check(KEY_METRIC),
        ],
        year_meaning=tm.year_meaning(),
        year_window=tm.YEAR_WINDOW,
        # A NULL is the small-cell mask; no YPLL served is 0.
        suppressed_to_null=True,
        search_aliases={
            "en": [
                "years of life lost",
                "YPLL",
                "premature deaths",
                "early deaths by neighborhood",
                "dying young",
                "premature mortality",
                "lifespan lost",
                "neighborhood death burden",
            ],
            "es": [
                "años de vida perdidos",
                "YPLL",
                "muertes prematuras",
                "muertes por vecindario",
                "defunciones prematuras",
                "mortalidad prematura",
                "muerte temprana",
                "morir joven",
            ],
        },
    )


# =============================================================================
# 5. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    windows, secondary = read_windows(manifest)
    counts = check_ypll_against_deaths(windows)
    windows = mask_small_death_tracts(windows, manifest, counts)
    # Decision 7: the complementary cells, the same tracts as the sibling's.
    windows = tm.apply_secondary(windows, secondary, [KEY_METRIC], manifest)
    manifest.add_note(
        "ypll_mask_by_window",
        {
            str(year): row
            | {
                "complementary_cells": int(
                    secondary.filter(pl.col("year") == year).height
                ),
            }
            for year, row in counts.items()
        },
    )
    manifest.add_note(
        "deaths_file_use",
        "deaths_*.xlsx is read only to find the tracts whose deaths are '0-4' "
        "(the mask); deaths are served by health/oasis/deaths_all_causes_tract. "
        "avg_age_*.xlsx is not read (its windows are checked by check_file_set).",
    )
    manifest.add_note(
        "state_reconciliation",
        "Before the mask, published tract YPLL sums to OASIS's Georgia YPLL 75 "
        "exactly in every window (YPLL_PINS / STATE_YPLL_75, from "
        "health/oasis/dtt_mortality: the Georgia row of All NCHS Rankable "
        "Causes summed over the window's five years). No state row or residual "
        "is stored.",
    )

    gold = build_gold(windows)
    facts = gold_facts(gold, counts, secondary) | {
        "complementary_suppression": manifest.notes["complementary_suppression"]
    }
    manifest.add_note(
        "documented_figures",
        {
            "nulls_by_year": {str(y): n for y, n in facts["nulls_by_year"].items()},
            "complementary_by_year": {
                str(y): n for y, n in facts["secondary_by_year"].items()
            },
            "zero_population_tracts": facts["zero_population_tracts"],
            "zero_population_tracts_with_ypll_by_year": {
                str(y): n
                for y, n in facts["zero_population_tracts_with_ypll_by_year"].items()
            },
            "largest": facts["largest"],
        },
    )

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(gold, required_non_null=["year", "tract_geoid", "detail_level"])

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold, GOLD_DIR, STANDARD_COLUMNS, detail_level_files=HEALTH_DETAIL_LEVEL_FILES
    )
    manifest.write(GOLD_DIR)

    emit_contract(facts)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height:,} rows")


if __name__ == "__main__":
    main()
