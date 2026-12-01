"""Shared logic for the OASIS county YPLL topics (``premature_death_ypll_*``).

Years of potential life lost before age 75 (YPLL 75) by underlying cause,
one gold table per rankable cause list (``premature_death_ypll_nchs_rankable``,
``premature_death_ypll_georgia_rankable``; decided by Shane 2026-10-27,
``src/etl/health/CLAUDE.md`` "OASIS" -> "YPLL"). Same rows as the death cause
topics: Georgia and its 159 counties x ``demographic`` (``all``, the seven
platform race groups, ``race_unknown``, ``male``, ``female``) x cause (the
list's categories, ``all`` and the computed ``all_other_causes``), 2000 on.

Gold columns (every YPLL topic): the YPLL rate per 100,000 residents under 75
(key metric, ``rate_per_population``, no ``metric_component``), the years
lost (``num_ypll_75``, ``count`` in half-years; never a ``metric_component``:
years come in clumps, not as independent events) and OASIS's population
under 75 (``num_population_under_75``), the rate's denominator
(``pooled_rates``). OASIS publishes no age-adjusted YPLL rate.

The OASIS rate-topic helper (:mod:`src.etl.health.oasis._rate_topic`) does
the reading, the summary-row and race x ethnicity cross-checks, the race
mapping, the cause map, the ``race_unknown`` and ``all_other_causes``
residuals, geography and the per-year export; it is used here as it is,
never edited (other topics use it at the same time). Its gold layout and
population are the death topics' (all ages, a crude and an age-adjusted
rate), so this module adds what YPLL needs:

1. **Measures.** :class:`YpllMeasures` stands in for the helper's
   ``RateMeasures`` in the helper functions that read only ``count_col``,
   ``columns`` and ``rate_cols`` (``add_race_unknown``,
   ``add_residual_cause``, ``CodeTally``, ``assert_pins``). Responses are
   decoded with OASIS's ``Deaths`` too (:data:`READ_COLUMNS`), for checks
   only: deaths are a different measure family (the death cause topics) and
   never reach a YPLL table.
2. **Checks against deaths** (:func:`check_against_deaths`, every row, every
   year; the run stops otherwise): YPLL is 0 where there are no deaths and
   never above 74.5 years per death; it comes in half-years; OASIS's
   ``-5`` on the YPLL rate (withheld) falls exactly on rows with 1-4 deaths,
   and no rate is published on 1-4 deaths (``-2`` or ``-3`` take the place
   of ``-5`` on a few of them). So the rate is withheld on 1-4 *deaths*,
   whatever the years lost, including 0.
3. **Population under 75** (:func:`read_population_under_75`): OASIS's
   population module, ``age-sex`` (all, male, female) and ``age-race-eth``
   (the seven race groups) responses, the 17 age groups under 75 summed.
   Checked every year: the age groups are exactly OASIS's 21 plus its total,
   they add up to the ``All Detailed Ages`` row, every place and group has
   all 17 under 75, the two responses' totals agree, and the race groups
   and the sexes add up to all. :func:`check_ypll_rate` then proves it is the
   rate's denominator: YPLL / population under 75 x 100,000 reproduces every
   published YPLL rate (2000-2025, every place, group and cause: exactly;
   2024 Georgia 10,454,609, Fulton 1,028,058 and Appling 17,214, pinned).
4. **No rate on no population under 75** (the helper's decision 7, decided by
   Shane 2026-10-28, applied to this denominator):
   :func:`mask_no_population_rate` NULLs the YPLL rate wherever
   ``num_population_under_75`` is 0, where OASIS shows 0 (its ``null``). The
   years stay as published (0). The run stops if such a row carries a
   published rate beside years lost, or a rate other than 0. Rows with years
   lost and no population under 75 keep OASIS's own ``-2`` (already NULL),
   counted on the manifest note :data:`NO_POPULATION_EVENTS_NOTE`. Each
   NULLed cell is a §4b masked-value event per year
   (:data:`NO_POPULATION_REASON`); :func:`no_population_masked` sums them
   for :func:`ypll_rate_null_meaning` and :func:`no_population_check` keeps
   the mask enforced.
5. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3, every OASIS topic with race rows). The YPLL
   topics mask the same county-years as the death cause topics, measured on
   deaths: :func:`death_unknown_shares` takes each place-year's
   ``race_unknown`` share of all-cause deaths from the ``Deaths`` decoded
   beside YPLL in the same responses (the check-only column; a YPLL table
   has no deaths), and :func:`mask_unknown_race` NULLs every race group's
   years lost and rate on every cause of a place-year above
   ``rt.UNKNOWN_RACE_SHARE_MAX`` through ``_rate_topic``'s shared mask
   (``num_population_under_75``, the all, sex and ``race_unknown`` rows
   kept; Georgia is never masked). Recorded with
   ``rt.record_unknown_race_mask``; the masked place-years are listed in
   :func:`race_mask_checks`, the contract's equivalent of
   ``rt.unknown_race_check`` (the share cannot be recomputed from a table
   without deaths), and :func:`race_counties_bounded_check` keeps the race
   groups' county years lost tested.
6. **Shared prose and pins.** The all-cause rows are every death in either
   list, so their YPLL figures (:data:`ALL_CAUSES_YPLL_PINS`), the race
   series breaks (:data:`RACE_BREAK_YPLL_PINS`, :func:`race_break_ypll_prose`),
   the dementia shift (Alzheimer's disease is the same series in both lists:
   :data:`DEMENTIA_SHIFT_ALZHEIMERS_YPLL`), the second dementia move into
   senile degeneration of the brain, 2014-2025
   (:func:`dementia_second_move_ypll_sentence`, pinned by
   :func:`dementia_second_move_ypll_pins`) and the residual's jumps
   (:func:`residual_spike_ypll_sentence`) are worded and pinned here; the
   topic adds its own list's figures. :data:`RATE_CODE_REASONS` words OASIS's
   codes for the YPLL rate (its ``-3``: the deaths, not the years, exceed the
   population under 75).

What a sibling wires (``premature_death_ypll_nchs_rankable`` is the worked
example): a :class:`YpllTopic` with its ``rt.CauseList``; the run
``rt.check_bronze_years`` -> :func:`build_gold` -> pins and facts ->
:func:`mask_unknown_race` -> served facts -> ``rt.export_by_year``;
:func:`ypll_rate_null_meaning` with ``no_population=`` from
:func:`no_population_masked`, and :func:`race_mask_null_meaning` on the
rate and the years lost; :func:`no_population_check` and
:func:`shared_quality_checks` (with the masked place-years) among its
quality checks; :func:`race_mask_lead` inside Data Talk's cut and
:func:`race_mask_sentence` after :func:`race_break_ypll_prose`;
:data:`ALL_CAUSES_YPLL_PINS`, :data:`RACE_BREAK_YPLL_PINS`,
:func:`dementia_shift_ypll_pins`, :func:`dementia_second_move_ypll_pins`
and :func:`residual_spike_ypll_pins` among its pins; the prose sentences below; and
:func:`check_limitations_cut` on its ``limitations``.

Helper internals used (read-only): ``rt._read_breakdown``, ``rt._map_causes``,
``rt._record_demographic_slice`` and ``rt._require_equal``, so the YPLL
topics read, map and cross-check exactly as the death topics do.
"""

from __future__ import annotations

import gc
import logging
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _rate_topic as rt
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    harmonize_columns,
    null_aggregate_geography,
)
from src.utils.validators import HEALTH_DOMAIN_CONFIG

logger = logging.getLogger(__name__)

# =============================================================================
# Constants
# =============================================================================

MORTALITY_DIR = rt.OASIS_ROOT / "dtt_mortality"
MORTALITY_MODULE = "mortality"

YPLL_MEASURE = "Years of Potential Life Lost (YPLL) 75"
YPLL_RATE_MEASURE = "YPLL Rate"
DEATHS_MEASURE = "Deaths"
YPLL_COL = "num_ypll_75"  # the tract topic's name for the same measure
YPLL_RATE_COL = "ypll_rate_per_100k"
POPULATION_UNDER_75_COL = "num_population_under_75"
# Deaths are decoded for the checks against them only (never in gold).
DEATHS_CHECK_COL = "_deaths_check_only"
CODE = rt.CODE
GEO = rt.GEO

YPLL_PER = 100_000  # OASIS's YPLL rate is per 100,000 (Georgia 2024 reproduces)
AGE_LIMIT = 75
# OASIS counts each death at the middle of its year of age, 75 - (age + 0.5):
# an infant death adds 74.5 years, a death at 75 or over none.
MAX_YEARS_PER_DEATH = 74.5

# OASIS's detailed age groups (the population module's age list). Under 75:
# the 17 groups summed into the YPLL rate's denominator.
UNDER_75_AGES: tuple[str, ...] = (
    "<1 year",
    "1-4 years",
    "5-9 years",
    "10-14 years",
    "15-17 years",
    "18-19 years",
    "20-24 years",
    "25-29 years",
    "30-34 years",
    "35-39 years",
    "40-44 years",
    "45-49 years",
    "50-54 years",
    "55-59 years",
    "60-64 years",
    "65-69 years",
    "70-74 years",
)
OVER_75_AGES: tuple[str, ...] = ("75-79 years", "80-84 years", "85+ years")
ALL_AGES = "All Detailed Ages"
# The population responses whose age rows give the population under 75, and
# the demographic list each crosses age with.
AGE_BREAKDOWNS: dict[str, tuple[str, ...]] = {
    "age-sex": ("Sex",),
    "age-race-eth": ("Race", "Ethnicity"),
}
POPULATION_READ_COL = "_population"

# Decision 4: the reason on each masked-value event (also how
# no_population_masked finds them again), and the manifest note counting the
# rows with years lost and no population under 75, whose rate OASIS codes.
NO_POPULATION_REASON = (
    "no residents under 75 in the group (num_population_under_75 0): OASIS "
    "shows a YPLL rate of 0 (its null, zero), but a rate on no population is "
    "undefined; NULL, years lost kept as published (0)"
)
NO_POPULATION_EVENTS_NOTE = "no_population_under_75_rows_with_years_lost"

# Decision 5: the race mask NULLs these columns on the race groups' rows.
RACE_MASK_COLUMNS = [YPLL_RATE_COL, YPLL_COL]
SHARE_COL = "unknown_share"

# =============================================================================
# Topic specification
# =============================================================================


@dataclass(frozen=True)
class YpllMeasures:
    """The two YPLL measures and their gold columns.

    Stands in for the helper's ``RateMeasures`` where a helper function reads
    only ``count_col``, ``columns`` and ``rate_cols``: the years lost are the
    count the residuals subtract, the YPLL rate the one rate column.
    """

    count: str = YPLL_MEASURE
    rate: str = YPLL_RATE_MEASURE
    count_col: str = YPLL_COL
    rate_col: str = YPLL_RATE_COL
    per: int = YPLL_PER

    @property
    def columns(self) -> dict[str, str]:
        """OASIS measure -> gold column."""
        return {self.count: self.count_col, self.rate: self.rate_col}

    @property
    def rate_cols(self) -> tuple[str, ...]:
        return (self.rate_col,)


YPLL_MEASURES = YpllMeasures()


# The measures decoded from each response: YPLL, its rate and the check-only
# deaths (decision 1).
READ_COLUMNS: dict[str, str] = {
    **YPLL_MEASURES.columns,
    DEATHS_MEASURE: DEATHS_CHECK_COL,
}


@dataclass(frozen=True)
class _DecodedMeasures:
    """The decoded measures as the helper's checks read them: ``count_col``
    (YPLL) is what the summary-row and race x ethnicity checks add up,
    ``columns`` what County Summary must match the Georgia row on."""

    count_col: str = YPLL_COL

    @property
    def columns(self) -> dict[str, str]:
        return READ_COLUMNS


@dataclass(frozen=True)
class _ReadView:
    """What the helper's reading and row-accounting functions read from a
    topic (``rt._read_breakdown``, ``rt.check_summary_rows``,
    ``rt.record_year``): module, bronze directory, decoded measures and the
    cause list."""

    module: str
    bronze_dir: Path
    measures: _DecodedMeasures
    causes: rt.CauseList


@dataclass(frozen=True)
class YpllTopic:
    """One county YPLL topic: its rankable cause list (mutually exclusive,
    with the ``all_other_causes`` residual) and the shared gold layout."""

    causes: rt.CauseList
    bronze_dir: Path = MORTALITY_DIR
    module: str = MORTALITY_MODULE
    measures: YpllMeasures = YPLL_MEASURES
    first_year: int = rt.FIRST_YEAR

    def __post_init__(self) -> None:
        if not (self.causes.exclusive and self.causes.residual):
            raise ValueError("a YPLL topic reads a rankable list with a residual")

    @property
    def read_view(self) -> _ReadView:
        return _ReadView(
            module=self.module,
            bronze_dir=self.bronze_dir,
            measures=_DecodedMeasures(),
            causes=self.causes,
        )

    @property
    def keys(self) -> list[str]:
        """Grain of one year's frame before geography mapping."""
        return [GEO, "demographic", "cause"]

    @property
    def metric_columns(self) -> list[str]:
        """Key metric (the YPLL rate), years lost, population under 75."""
        return [YPLL_RATE_COL, YPLL_COL, POPULATION_UNDER_75_COL]

    @property
    def natural_keys(self) -> list[str]:
        return ["year", "county_fips", "tract_geoid", "demographic", "cause"]

    @property
    def standard_columns(self) -> list[str]:
        """Gold column order (``detail_level`` last; export drops it)."""
        return [*self.natural_keys, *self.metric_columns, "detail_level"]

    @property
    def target_types(self) -> dict[str, pl.DataType]:
        return {
            "year": pl.Int32,
            "county_fips": pl.Utf8,
            "tract_geoid": pl.Utf8,
            "demographic": pl.Utf8,
            "cause": pl.Utf8,
            YPLL_RATE_COL: pl.Float64,
            YPLL_COL: pl.Float64,  # half-years
            POPULATION_UNDER_75_COL: pl.Int64,
            "detail_level": pl.Utf8,
        }

    @property
    def dedup_keys(self) -> dict[str, list[str]]:
        return {
            "state": ["year", "demographic", "cause"],
            "county": ["year", "county_fips", "demographic", "cause"],
        }


# =============================================================================
# Population under 75 (OASIS population module, age rows)
# =============================================================================


def _under_75_rows(
    frame: pl.DataFrame, groups: Sequence[str], where: str
) -> pl.DataFrame:
    """Per place and ``groups`` cell: the population under 75 (summed age
    rows), after checking the age list and that the ages add up to the
    ``All Detailed Ages`` row."""
    ages = set(frame["Age"].unique())
    expected = {*UNDER_75_AGES, *OVER_75_AGES, ALL_AGES}
    if ages != expected:
        raise ValueError(f"{where}: age groups {sorted(ages ^ expected)} differ")
    cell = [GEO, *groups]
    pop = pl.col(POPULATION_READ_COL)
    sums = frame.group_by(cell).agg(
        total=pop.filter(pl.col("Age") == ALL_AGES).sum(),
        ages=pop.filter(pl.col("Age") != ALL_AGES).sum(),
        under=pop.filter(pl.col("Age").is_in(UNDER_75_AGES)).sum(),
        n_under=pl.col("Age").is_in(UNDER_75_AGES).sum(),
    )
    bad = sums.filter(
        (pl.col("total") != pl.col("ages")) | (pl.col("n_under") != len(UNDER_75_AGES))
    )
    if bad.height:
        raise ValueError(
            f"{where}: age rows do not add up to {ALL_AGES}, or an age group "
            f"under {AGE_LIMIT} is missing: {bad.head(5)}"
        )
    return sums.select(*cell, pl.col("under").alias(POPULATION_UNDER_75_COL))


def read_population_under_75(
    year: int, checks: dict[str, int]
) -> tuple[pl.DataFrame, int]:
    """OASIS's population under 75 per place and platform group (decision 3).

    ``all``, ``male`` and ``female`` from the ``age-sex`` response; the seven
    race groups from ``age-race-eth``; ``race_unknown`` has none. Checks (the
    run stops otherwise): no coded cell; the ages add up to the all-ages row
    and every cell has the 17 age groups under 75; the two responses' ``all``
    agree; the race groups add up to ``all``, and so do male and female.
    Returns ``Geography``, ``demographic``, ``num_population_under_75``
    (Int64) and the decoded rows read.
    """
    rules = rt.page_rules(rt.POPULATION_DIR, rt.POPULATION_MODULE)
    cols = {rt.POPULATION_MEASURE: POPULATION_READ_COL}
    read = 0
    parts: dict[str, pl.DataFrame] = {}
    for breakdown, groups in AGE_BREAKDOWNS.items():
        (path,) = rt.response_files(
            rt.POPULATION_DIR, rt.POPULATION_MODULE, year, breakdown, None
        )
        frame, _ = rt.decode_file(path, rules, cols, year=year)
        read += frame.height
        coded = frame.filter(pl.col(POPULATION_READ_COL + CODE).is_not_null())
        if coded.height:
            raise ValueError(f"{path.name}: coded population cells {coded.head(5)}")
        frame = frame.filter(~pl.col("is_summary")).drop(
            "is_summary", POPULATION_READ_COL + CODE
        )
        under = _under_75_rows(frame, groups, path.name)
        rows = rt.sex_rows(under) if breakdown == "age-sex" else rt.race_eth_rows(under)
        parts[breakdown] = rows.select(GEO, "demographic", POPULATION_UNDER_75_COL)
        del frame
    sexes, races = parts["age-sex"], parts["age-race-eth"]
    checks["population_under_75_all_agrees"] = checks.get(
        "population_under_75_all_agrees", 0
    ) + rt._require_equal(
        sexes.filter(pl.col("demographic") == "all"),
        races.filter(pl.col("demographic") == "all"),
        [GEO, "demographic"],
        [POPULATION_UNDER_75_COL],
        "age-sex vs age-race-eth population under 75 (all)",
        f"population {year}",
    )
    pop = pl.concat([sexes, races.filter(pl.col("demographic") != "all")])
    wide = pop.pivot(on="demographic", index=GEO, values=POPULATION_UNDER_75_COL)
    bad = wide.filter(
        (pl.sum_horizontal(rt.KNOWN_RACE_GROUPS) != pl.col("all"))
        | (pl.sum_horizontal(rt.SEX_GROUPS) != pl.col("all"))
    )
    if bad.height:
        raise ValueError(
            f"{year}: population under 75 groups do not add to the total: {bad.head()}"
        )
    checks["population_under_75_groups_add_to_total"] = (
        checks.get("population_under_75_groups_add_to_total", 0) + wide.height
    )
    return pop.with_columns(pl.col(POPULATION_UNDER_75_COL).cast(pl.Int64)), read


# =============================================================================
# Checks against deaths, the rate proof, the no-population mask
# =============================================================================


def check_against_deaths(frame: pl.DataFrame, where: str) -> dict[str, int]:
    """Stop unless YPLL and its rate fit OASIS's deaths (decision 2).

    ``frame``: the published rows (Georgia and counties x all, race groups
    and sexes x causes; no residual) with the decoded deaths. Returns counts
    for the manifest and prose: rows with 1-4 deaths, those with no year lost
    (withheld rate beside 0 years), and rows with 5+ deaths and no year lost
    (a published rate of 0).
    """
    d, y, r = pl.col(DEATHS_CHECK_COL), pl.col(YPLL_COL), pl.col(YPLL_RATE_COL)
    code = pl.col(YPLL_RATE_COL + CODE)
    if frame.filter(pl.col(DEATHS_CHECK_COL + CODE).is_not_null() | d.is_null()).height:
        raise ValueError(f"{where}: coded or NULL deaths")
    problems = {
        "years lost without deaths": (d == 0) & (y != 0),
        f"more than {MAX_YEARS_PER_DEATH} years per death": y > d * MAX_YEARS_PER_DEATH,
        "years lost not in half-years": (y * 2) != (y * 2).round(0),
        "rate withheld (-5) without 1-4 deaths": (code == -5) & ~d.is_between(1, 4),
        "rate published on 1-4 deaths": d.is_between(1, 4) & r.is_not_null(),
    }
    for what, cond in problems.items():
        bad = frame.filter(cond.fill_null(False))
        if bad.height:
            raise ValueError(f"{where}: {what} on {bad.height} rows: {bad.head(5)}")
    small = d.is_between(1, 4)
    return {
        "rows_with_1_4_deaths": int(frame.select(small.sum()).item()),
        "rows_with_1_4_deaths_and_no_year_lost": int(
            frame.select((small & (y == 0)).sum()).item()
        ),
        "rows_with_5_plus_deaths_and_no_year_lost": int(
            frame.select(((d >= 5) & (y == 0)).sum()).item()
        ),
        "rate_withheld_codes_on_1_4_deaths": {
            str(k): int(v)
            for k, v in frame.filter(small)[YPLL_RATE_COL + CODE]
            .value_counts()
            .drop_nulls()
            .iter_rows()
        },
    }


def check_ypll_rate(frame: pl.DataFrame) -> int:
    """Stop unless YPLL / population under 75 x 100,000 = every published
    YPLL rate (decision 3: the population is the rate's denominator, so
    ``pooled_rates`` is true). Every published rate has a population under
    75 above 0 (decision 4 NULLs OASIS's 0; the run stops on any left).
    Returns the rows checked."""
    rows = frame.filter(pl.col(YPLL_RATE_COL).is_not_null())
    no_pop = rows.filter(pl.col(POPULATION_UNDER_75_COL).fill_null(0) <= 0)
    if no_pop.height:
        raise ValueError(
            f"YPLL rate on {no_pop.height} rows without a population under 75 "
            f"(mask_no_population_rate not applied?): {no_pop.head(5)}"
        )
    calc = pl.col(YPLL_COL) * YPLL_PER / pl.col(POPULATION_UNDER_75_COL)
    bad = rows.filter(
        (calc - pl.col(YPLL_RATE_COL)).abs()
        > 1e-6 * pl.max_horizontal(1.0, pl.col(YPLL_RATE_COL))
    )
    if bad.height:
        raise ValueError(
            f"YPLL rate is not YPLL / population under 75 on {bad.height} rows: "
            f"{bad.head(5)}"
        )
    return rows.height


def mask_no_population_rate(
    frame: pl.DataFrame, where: str
) -> tuple[pl.DataFrame, dict[str, int], int]:
    """NULL the YPLL rate wherever ``num_population_under_75`` is 0
    (decision 4).

    OASIS shows such a group's rate as 0 (its ``null``, zero); a rate on no
    population is undefined. Years lost stay as published. Stops, masking
    nothing, if a row with no population under 75 carries a published rate
    beside years lost, or a published rate other than 0. Rows with years
    lost and no population under 75 whose rate OASIS codes (``-2``, already
    NULL) are counted, not masked. ``race_unknown`` (no population) is
    untouched. Returns the frame, the cells NULLed per rate column (for the
    helper's ``YearCounts``) and the rows with years lost and no population.
    """
    no_pop = pl.col(POPULATION_UNDER_75_COL) == 0
    rate = pl.col(YPLL_RATE_COL)
    zero_display = (pl.col(YPLL_COL) == 0) & (rate.is_null() | (rate == 0))
    unexpected = frame.filter(no_pop & rate.is_not_null() & ~zero_display)
    if unexpected.height:
        raise ValueError(
            f"{where}: {unexpected.height} rows with no population under 75 "
            "carry a published YPLL rate beside years lost or a rate other "
            f"than 0; not masked, report it: {unexpected.head(5)}"
        )
    masked = int(frame.select((no_pop & rate.is_not_null()).sum()).item() or 0)
    with_years = int(frame.select((no_pop & (pl.col(YPLL_COL) > 0)).sum()).item() or 0)
    frame = frame.with_columns(
        pl.when(no_pop).then(None).otherwise(rate).alias(YPLL_RATE_COL)
    )
    return frame, {YPLL_RATE_COL: masked}, with_years


def record_no_population_mask(
    manifest: TransformManifest, year: int, counts: rt.YearCounts
) -> None:
    """One masked-value event per year, and the years-lost note."""
    for col, n in counts.no_population_masked.items():
        manifest.record_masked(col, n, NO_POPULATION_REASON, years=[year])
    if counts.no_population_with_events:
        manifest.notes.setdefault(NO_POPULATION_EVENTS_NOTE, {})[str(year)] = (
            counts.no_population_with_events
        )


def no_population_masked(manifest: TransformManifest) -> int:
    """YPLL rate cells NULLed by decision 4, from the manifest's events."""
    return sum(
        int(e["count"])
        for e in manifest.masked_values
        if e["reason"] == NO_POPULATION_REASON and e["column"] == YPLL_RATE_COL
    )


def served_no_population(gold: pl.DataFrame, *, residual: str) -> dict:
    """Decision 4's rows as served: no residents under 75 and no year lost.
    The race mask NULLs the years lost of those in its county-years, so the
    null_meaning figure and :func:`no_population_sentence` are taken after it
    (round-2 review); :func:`check_served_no_population` ties the two parts
    to the mask's count."""
    no_pop = gold.filter(
        (pl.col(POPULATION_UNDER_75_COL) == 0) & (pl.col("cause") != residual)
    )
    return {
        "no_population_rows": no_pop.filter(pl.col(YPLL_COL) == 0).height,
        "no_population_race_masked": no_pop[YPLL_COL].null_count(),
    }


def check_served_no_population(f: Mapping) -> None:
    """Every row decision 4 NULLed is served with 0 years lost or, in the race
    mask's county-years, NULL years lost: nothing else."""
    served = f["no_population_rows"] + f["no_population_race_masked"]
    if served != f["no_population_masked"]:
        raise ValueError(
            f"no-population rows: mask {f['no_population_masked']}, served "
            f"{f['no_population_rows']} with no year lost + "
            f"{f['no_population_race_masked']} race-masked"
        )


def no_population_check() -> dict:
    """Contract quality check keeping decision 4 enforced."""
    return {
        "name": "no_rate_without_population_under_75",
        "description": (
            f"No YPLL rate where the group has no residents under 75 "
            f"({POPULATION_UNDER_75_COL} 0): OASIS shows 0 there, which is "
            "undefined, so the rate is NULL (our mask)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {POPULATION_UNDER_75_COL} = 0 "
            f"AND {YPLL_RATE_COL} IS NOT NULL"
        ),
        "mustBe": 0,
    }


# =============================================================================
# Race rows where race or ethnicity is mostly unknown (decision 5)
# =============================================================================


def death_unknown_shares(frame: pl.DataFrame, where: str) -> pl.DataFrame:
    """Each place's ``race_unknown`` share of its all-cause deaths (decision
    5): all minus the seven race groups' deaths, over all, on cause ``all``,
    from the check-only deaths decoded beside YPLL (the death cause topics'
    figures: the same responses). A place whose deaths are 0 gets a NULL
    share (never masked). Stops unless each place has one ``all`` row and
    the seven race rows. Returns ``Geography``, ``deaths_all``,
    ``deaths_race_unknown``, ``unknown_share``."""
    rows = frame.filter(pl.col("cause") == "all")
    deaths = pl.col(DEATHS_CHECK_COL)
    total = pl.col("demographic") == "all"
    known = pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)
    sums = rows.group_by(GEO).agg(
        deaths_all=deaths.filter(total).sum(),
        n_all=total.sum(),
        known=deaths.filter(known).sum(),
        n_known=known.sum(),
    )
    bad = sums.filter(
        (pl.col("n_all") != 1) | (pl.col("n_known") != len(rt.KNOWN_RACE_GROUPS))
    )
    if bad.height:
        raise ValueError(f"{where}: all-cause death rows incomplete: {bad.head(5)}")
    unknown = pl.col("deaths_all") - pl.col("known")
    return sums.select(
        GEO,
        pl.col("deaths_all").cast(pl.Int64),
        unknown.cast(pl.Int64).alias("deaths_race_unknown"),
        pl.when(pl.col("deaths_all") > 0)
        .then(unknown / pl.col("deaths_all"))
        .otherwise(None)
        .alias(SHARE_COL),
    )


def mask_unknown_race(
    gold: pl.DataFrame, shares: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """Decision 5 on the finished gold: every race group's years lost and
    rate NULL on every cause of a place-year whose deaths' unknown share
    (``shares``, from :func:`build_gold`) is above
    ``rt.UNKNOWN_RACE_SHARE_MAX``, through ``_rate_topic``'s shared mask. Rows,
    ``num_population_under_75`` and the all, sex and race_unknown rows kept.
    Records the mask (``rt.record_unknown_race_mask``) and the note
    ``unknown_race_mask``; stops if Georgia would be masked (the prose says
    never). Returns the frame and the mask's figures (``place_years`` lists
    the masked place-years for :func:`race_mask_checks`)."""
    keys = ["year", "county_fips"]
    masked, over, cells = rt.mask_unknown_race(
        gold, shares.select(*keys, SHARE_COL), columns=RACE_MASK_COLUMNS
    )
    rt.record_unknown_race_mask(manifest, over, cells)
    if over.filter(pl.col("county_fips").is_null()).height:
        raise ValueError("Georgia's race rows are masked: revisit the prose")
    by_year = dict(over.group_by("year").len().sort("year").iter_rows())
    facts = {
        "place_years": over.height,
        "counties": over["county_fips"].n_unique(),
        "place_years_by_year": {str(y): int(n) for y, n in by_year.items()},
        "cells": {c: int(sum(v.values())) for c, v in cells.items()},
        "masked": [[int(y), c] for y, c in over.select(keys).iter_rows()],
    }
    manifest.add_note(
        "unknown_race_mask",
        facts
        | {
            "measured_on": (
                "OASIS's deaths, all causes (race_unknown deaths / all deaths), "
                "decoded beside YPLL in the same responses: the death cause "
                "topics' share, so the same county-years"
            )
        },
    )
    return masked, facts


def year_runs(years) -> str:
    """Years as prose runs: 2000-2006 and 2013."""
    runs: list[list[int]] = []
    for year in sorted(int(y) for y in years):
        if runs and year == runs[-1][-1] + 1:
            runs[-1].append(year)
        else:
            runs.append([year])
    parts = [str(r[0]) if len(r) == 1 else f"{r[0]}-{r[-1]}" for r in runs]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def race_mask_lead(m: Mapping, *, or_ethnicity: bool = False) -> str:
    """Decision 5 in a clause for inside Data Talk's cut (no full stop; ``m``:
    :func:`mask_unknown_race`'s figures). ``or_ethnicity``: say "unknown race
    or ethnicity" (the share counts both), where the topic's cut has room."""
    unknown = "unknown race or ethnicity" if or_ethnicity else "unknown race"
    return (
        f"Race groups are NULL in {m['place_years']} county-years "
        f"({year_runs(m['place_years_by_year'])}) with over 20% {unknown}"
    )


def race_mask_sentence(m: Mapping) -> str:
    """Decision 5 in full (after Data Talk's cut, after
    :func:`race_break_ypll_prose`)."""
    years = year_runs(m["place_years_by_year"])
    return (
        "Where race or ethnicity is unknown for more than 20% of a place-year's "
        "deaths (race_unknown / all, all causes: OASIS's death counts, as in the "
        "deaths_by_cause topics), the race groups' years lost and rates for that "
        "place and year are NULL (our mask, OASIS's own 20% threshold for "
        "missing items): each group would miss its share of the unknowns, so "
        "its figures run low and its trend follows the recording, not the "
        "group. The all, sex and race_unknown rows and the population under 75 "
        "are kept, so the unknown share stays visible. It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, {years}, "
        "never Georgia), the death topics' own, on every cause: in those years "
        "a race group's county years lost can add up to less than Georgia's "
        "race row, which counts every county."
    )


def race_mask_null_meaning(m: Mapping) -> str:
    """The ``null_meaning`` clause for a masked column (decision 5)."""
    return (
        "NULL on the race groups' rows (hispanic and the six non-Hispanic "
        f"groups) of {m['place_years']:,} county-years where race or ethnicity "
        "is unknown for more than 20% of the county-year's deaths (race_unknown "
        "/ all, all causes, OASIS's death counts): our mask, OASIS's own 20% "
        "threshold for missing items; the all, sex and race_unknown rows and "
        "the population under 75 are kept."
    )


COUNTIES_SENTENCE = (
    "Counties add up to Georgia, except a race group's years lost in a year "
    "the race mask NULLs some of its county rows."
)


# =============================================================================
# One year, the whole topic
# =============================================================================


def build_year(
    topic: YpllTopic,
    year: int,
    manifest: TransformManifest,
    rules,
    checks: dict[str, int],
) -> tuple[pl.DataFrame, rt.YearCounts, dict[str, int], pl.DataFrame]:
    """One year's rows at the platform grain (``Geography`` still a name).

    The death topics' reading (``rt._read_breakdown``: summary rows and race
    x ethnicity identities cross-checked, on YPLL), groups, cause map and
    residuals; then the checks against deaths (dropped after), the population
    under 75 and the no-population mask. Columns: ``Geography``,
    ``demographic``, ``cause``, the two measures with their ``__code``
    columns, ``num_population_under_75``. Returns the frame, the helper's row
    accounting, the deaths-check counts and each place's unknown-race share
    of its deaths (:func:`death_unknown_shares`, decision 5).
    """
    counts = rt.YearCounts()
    view = topic.read_view
    values = list(READ_COLUMNS.values())
    code_cols = [c + CODE for c in values]
    keep = [GEO, "Cause"]
    cols = [*keep, "demographic", *values, *code_cols]

    def read(breakdown: str) -> pl.DataFrame:
        return rt._read_breakdown(view, rules, year, breakdown, checks, counts)

    none = read("none").with_columns(pl.lit("all").alias("demographic")).select(cols)
    race_eth, sex = read("race-eth"), read("sex")
    races = rt.race_eth_rows(race_eth).select(cols)
    counts.unused_race_eth_rows += race_eth.height - races.height
    sexes = rt.sex_rows(sex).select(cols)
    rt._record_demographic_slice(manifest, race_eth, sex)
    del race_eth, sex
    # The race x ethnicity "All Races x All Ethnicities" and sex "All Sexes"
    # rows repeat the `none` request: cross-check (all three measures), then
    # keep `none`'s copy.
    for name, rows in (
        ("race_eth_all_equals_none", races),
        ("sex_all_equals_none", sexes),
    ):
        dup = rows.filter(pl.col("demographic") == "all")
        checks[name] = checks.get(name, 0) + rt._require_equal(
            dup.select(keep + values),
            none.select(keep + values),
            keep,
            values,
            f"{name} {year}",
            f"{topic.module} {year}",
        )
        counts.duplicate_total_rows += dup.height
    frame = pl.concat(
        [
            none,
            races.filter(pl.col("demographic") != "all"),
            sexes.filter(pl.col("demographic") != "all"),
        ]
    )
    frame = rt._map_causes(frame, topic.causes, manifest, year)
    death_checks = check_against_deaths(frame, f"{topic.module} {year}")
    shares = death_unknown_shares(frame, f"{topic.module} {year}")
    frame = frame.drop(DEATHS_CHECK_COL, DEATHS_CHECK_COL + CODE)
    before = frame.height
    frame = rt.add_race_unknown(frame, topic.keys, YPLL_MEASURES)
    counts.race_unknown_rows = frame.height - before
    before = frame.height
    frame = rt.add_residual_cause(frame, topic.keys, YPLL_MEASURES, topic.causes)
    counts.residual_rows = frame.height - before
    population, counts.population_rows = read_population_under_75(year, checks)
    frame = frame.join(population, on=[GEO, "demographic"], how="left")
    unmatched = frame.filter(
        pl.col(POPULATION_UNDER_75_COL).is_null()
        & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    if unmatched.height:
        raise ValueError(f"{year}: no population under 75 for {unmatched.head(5)}")
    frame, counts.no_population_masked, counts.no_population_with_events = (
        mask_no_population_rate(frame, f"{topic.module} {year}")
    )
    record_no_population_mask(manifest, year, counts)
    return frame, counts, death_checks, shares


def finish_year(
    topic: YpllTopic, frame: pl.DataFrame, tally: rt.CodeTally
) -> tuple[pl.DataFrame, int]:
    """One year's rows (with ``year`` and geography) as gold.

    Years lost must be published on every row (OASIS codes no YPLL count; the
    residuals and prose rely on it). Rate codes are tallied, the rate proved,
    the ``__code`` columns dropped; then the gold layout (harmonize), the
    collision guard, the dedup and geography nulling. Dedup tie-break: a
    no-op by construction (each key is built once); were a key ever
    repeated, the row with more years lost (the published one) is kept.
    Returns the gold rows and the rates proved.
    """
    coded = frame.filter(pl.col(YPLL_COL + CODE).is_not_null()).height
    nulls = frame[YPLL_COL].null_count()
    if coded or nulls:
        raise ValueError(
            f"{coded} coded / {nulls} NULL {YPLL_COL}: the prose says OASIS "
            "publishes every YPLL figure; revisit it."
        )
    tally.add(frame)
    proved = check_ypll_rate(frame)
    frame = frame.drop([c + CODE for c in YPLL_MEASURES.columns.values()])
    columns = topic.standard_columns
    (frame,) = harmonize_columns([frame.select(columns)], columns, topic.target_types)
    assert_no_natural_key_collisions(
        frame, natural_keys=topic.natural_keys, metric_cols=topic.metric_columns
    )
    frame = deduplicate_by_levels(frame, topic.dedup_keys, sort_col=YPLL_COL)
    frame = null_aggregate_geography(
        frame,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return frame, proved


def build_gold(
    topic: YpllTopic, years: Sequence[int], manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[str, dict[str, int]], pl.DataFrame]:
    """Every year read, checked and finished before the next is read (the
    helper's ``build_gold`` pattern: one response in memory at a time, only
    the finished gold rows of earlier years kept).

    Notes: ``summary_row_checks``, ``source_nulls`` and ``code_totals`` (the
    rate's OASIS codes per year and in total), ``ypll_rate_reproduced_rows``
    and ``deaths_checks`` (per year). Returns the gold frame (concatenated
    without a rechunk), the code totals per rate column, and each
    place-year's unknown-race share of its deaths (``year``, ``county_fips``,
    the two death counts, ``unknown_share``: :func:`mask_unknown_race`'s
    input; the transform applies the mask after its pins).
    """
    rules = rt.page_rules(topic.bronze_dir, topic.module)
    fips = rt.county_fips_map(topic.bronze_dir)
    checks: dict[str, int] = {}
    tally = rt.CodeTally(YPLL_MEASURES)
    proved = 0
    death_checks: dict[str, dict] = {}
    parts, share_parts = [], []
    for year in years:
        frame, counts, death_checks[str(year)], shares = build_year(
            topic, year, manifest, rules, checks
        )
        shares, _ = rt.attach_geography(shares, fips)
        share_parts.append(
            shares.select(
                pl.lit(year, dtype=pl.Int32).alias("year"),
                "county_fips",
                "deaths_all",
                "deaths_race_unknown",
                SHARE_COL,
            )
        )
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        rt.record_year(manifest, topic.read_view, year, counts, skipped)
        part, n = finish_year(topic, frame, tally)
        proved += n
        logger.info(
            f"{year}: {part.height:,} rows from {len(counts.files)} responses "
            f"({counts.bronze_rows:,} decoded rows)"
        )
        parts.append(part)
        del frame, part
        gc.collect()
    manifest.add_note("summary_row_checks", checks)
    manifest.add_note("deaths_checks", death_checks)
    manifest.add_note("source_nulls", tally.by_year)
    manifest.add_note("ypll_rate_reproduced_rows", proved)
    codes = tally.codes()
    manifest.add_note("code_totals", codes)
    gold = pl.concat(parts, how="vertical", rechunk=False)
    return gold, codes, pl.concat(share_parts)


# =============================================================================
# Pins (shared by both rankable lists: their `all` rows are every death)
# =============================================================================

# The catalog's probes (docs/health-data-sources.md, A1 "YPLL units"):
# Georgia, Fulton and Appling 2024, all causes; the population under 75
# reproduces OASIS's rate exactly. Rates compare at 0.1.
ALL_CAUSES_YPLL_PINS: list[dict] = [
    rt.state_pin(
        2024,
        "all",
        **{
            YPLL_COL: 811_127,
            YPLL_RATE_COL: 7_758.6,
            POPULATION_UNDER_75_COL: 10_454_609,
        },
    ),
    {
        "county_fips": "13121",  # Fulton
        "year": 2024,
        "demographic": "all",
        "cause": "all",
        YPLL_COL: 68_503.5,
        YPLL_RATE_COL: 6_663.4,
        POPULATION_UNDER_75_COL: 1_028_058,
    },
    {
        "county_fips": "13001",  # Appling
        "year": 2024,
        "demographic": "all",
        "cause": "all",
        POPULATION_UNDER_75_COL: 17_214,
    },
]

# =============================================================================
# Shared prose
# =============================================================================

YPLL_SENTENCE = (
    "Each death before 75 adds 75 minus the age at death, counted at the "
    "middle of the year of age (74.5 years for an infant death), so values end "
    "in .0 or .5; deaths at 75 or older add nothing."
)
RATE_SENTENCE = (
    f"{YPLL_RATE_COL} is OASIS's YPLL rate: years lost per 100,000 residents "
    f"under 75 of the place and group ({YPLL_COL} / {POPULATION_UNDER_75_COL} "
    "x 100,000 reproduces every published rate). OASIS publishes no "
    "age-adjusted YPLL rate, so part of a difference between places or "
    "groups can come from their age mix under 75."
)
POPULATION_SENTENCE = (
    f"{POPULATION_UNDER_75_COL} is OASIS's own population under 75 (its "
    "population module, the 17 age groups under 75 summed) for the place, "
    "year and group; the race groups' populations add to all, as do male and "
    "female."
)
WITHHELD_SENTENCE = (
    "OASIS publishes every YPLL figure, however small, and withholds the rate "
    "wherever the place and group had 1-4 deaths in the cause (NULL here), "
    "even when none of them was before 75; the platform adds no small-cell "
    "suppression of its own and never recomputes a withheld rate."
)
NO_POPULATION_SENTENCE = (
    "A group with no residents under 75 in a place "
    f"({POPULATION_UNDER_75_COL} 0) has no rate (NULL): OASIS shows 0 there, "
    "but a rate on no population is undefined and would rank as the lowest "
    "(our mask; the years lost stay 0)."
)


def no_population_sentence(f: Mapping) -> str:
    """:data:`NO_POPULATION_SENTENCE`, its years-lost clause fitted to the race
    mask where it NULLs a no-population row's years lost (``f``:
    :func:`served_no_population`'s figures)."""
    if not f["no_population_race_masked"]:
        return NO_POPULATION_SENTENCE
    old = "(our mask; the years lost stay 0)."
    new = "(our mask; the years lost stay 0 unless the race mask NULLs them)."
    if NO_POPULATION_SENTENCE.count(old) != 1:
        raise ValueError(f"no-population sentence changed: {NO_POPULATION_SENTENCE}")
    return NO_POPULATION_SENTENCE.replace(old, new)


NOT_EVENTS_SENTENCE = (
    f"{YPLL_COL} counts years, not deaths, and the years come in clumps (one "
    "infant death adds 74.5), so they are not independent events: don't test "
    "differences in them as if they were."
)
NOT_SERVED_SENTENCE = (
    "Not served: OASIS's SES-vulnerability rows (its SES rates divide by the "
    "whole place's population), age and education breakdowns, and the death "
    "counts and rates (the deaths_by_cause topics)."
)

# What a code means on the YPLL rate (OASIS's NEG_TIPS, worded for YPLL; the
# helper's wording for any other code).
RATE_CODE_REASONS: dict[int, str] = {
    **rt.RATE_CODE_REASONS,
    -2: (
        "the population under 75 OASIS divides by is zero, though the group "
        "lost years (a death under 75 in a group OASIS's estimates place no "
        "one under 75 in)"
    ),
    # OASIS's -3 ("numerator greater than denominator") fires where the
    # group's deaths in the cause exceed its population under 75, not its
    # years lost: 166 rows whose years exceed a positive population carry -5,
    # though -3 outranks -5 (the Georgia YPLL topic's data-review-claude Fix 1).
    -3: (
        "the group's deaths in the cause exceed its population under 75, the "
        "rate's denominator (OASIS: numerator greater than denominator)"
    ),
    -5: (
        "OASIS withholds the rate where the place and group had 1-4 deaths in "
        "the cause, whatever the years lost (shown as * on OASIS)"
    ),
}


def ypll_rate_null_meaning(
    codes: dict[str, int],
    *,
    residual: str,
    no_population: int,
    withheld_without_years: int,
) -> str:
    """``null_meaning`` of the YPLL rate, worded from the codes present, the
    cells NULLed by decision 4 (``no_population``) and the withheld rows
    that lost no year (``withheld_without_years``: rows with 1-4 deaths, all
    at 75 or over, from :func:`check_against_deaths`)."""
    parts = []
    for code in sorted((int(c) for c in codes), reverse=True):
        reason = RATE_CODE_REASONS.get(code)
        if reason is None:
            raise ValueError(f"no wording for OASIS code {code}")
        rows = f"code {code}, {codes[str(code)]:,} rows"
        if code == -5:
            rows += f", {withheld_without_years:,} of them with no year lost"
        parts.append(f"{reason} ({rows})")
    if no_population:
        parts.append(
            "no residents under 75 in the group (population under 75 of 0) and "
            "no year lost, where OASIS shows 0: a rate on no population is "
            f"undefined (our mask, {no_population:,} rows)"
        )
    return (
        "No rate: "
        + "; ".join(parts)
        + " (row counts are totals over all years). race_unknown rows never "
        "have one (there is no population for unknown race or ethnicity), and "
        f"{residual} rows are our residual of years lost only; OASIS publishes "
        "no rate for them. Never recompute a withheld rate from the years."
    )


def check_limitations_cut(limitations: str, needles: Sequence[str]) -> str:
    """Stop unless every ``needle`` falls inside what Data Talk reads of
    ``limitations`` (``_truncate_at_sentence`` at 500 characters, cut at the
    last full stop: so no decimal point may sit in those sentences). Returns
    the cut text."""
    from src.datatalk.answerer import _truncate_at_sentence

    cut = _truncate_at_sentence(limitations, 500)
    missing = [n for n in needles if n not in cut]
    if missing:
        raise ValueError(f"limitations: {missing} fall outside Data Talk's cut")
    return cut


# -----------------------------------------------------------------------------
# Race series breaks (all-cause rows: the same deaths in both lists)
# -----------------------------------------------------------------------------

# The figures race_break_ypll_prose quotes, Georgia's all-cause rows as OASIS
# publishes them (the death topics' breaks, RACE_BREAK_DEATH_PINS, seen in
# years lost): a re-pull that moves one stops the run.
RACE_BREAK_YPLL_PINS: list[dict] = [
    rt.state_pin(2008, "multiracial", **{YPLL_COL: 2_672}),
    rt.state_pin(2009, "multiracial", **{YPLL_COL: 320}),
    rt.state_pin(2012, "multiracial", **{YPLL_COL: 5_563.5}),
    rt.state_pin(2024, "multiracial", **{YPLL_RATE_COL: 1_255.4}),
    rt.state_pin(2005, "native_american", **{YPLL_RATE_COL: 11_764.3}),
    rt.state_pin(2008, "native_american", **{YPLL_RATE_COL: 1_097.7}),
    rt.state_pin(2005, "asian", **{YPLL_COL: 7_507.5}),
    rt.state_pin(2006, "asian", **{YPLL_COL: 2_767.5}),
    rt.state_pin(2007, "asian", **{YPLL_COL: 6_511}),
]


def race_break_ypll_facts(gold: pl.DataFrame) -> dict:
    """The ranges :func:`race_break_ypll_prose` quotes, from Georgia's
    all-cause rows (put them in the topic's prose facts)."""
    state = gold.filter(
        pl.col("county_fips").is_null() & (pl.col("cause") == "all")
    ).select("year", "demographic", YPLL_COL, YPLL_RATE_COL)

    def _years(demographic: str, first: int, last: int | None = None) -> pl.Series:
        span = pl.col("year") >= first
        if last is not None:
            span = span & (pl.col("year") <= last)
        return state.filter((pl.col("demographic") == demographic) & span)[YPLL_COL]

    multiracial_early = _years("multiracial", rt.FIRST_YEAR, 2007)
    unknown_early = _years(rt.RACE_UNKNOWN, rt.FIRST_YEAR, 2006)
    # The prose says multiracial has had the lowest rate of the race groups
    # every year since RACE_BREAKS_STABLE_FROM, and how far below the next.
    ranked = (
        state.filter(
            pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)
            & (pl.col("year") >= rt.RACE_BREAKS_STABLE_FROM)
            & pl.col(YPLL_RATE_COL).is_not_null()
        )
        .sort("year", YPLL_RATE_COL)
        .group_by("year", maintain_order=True)
        .agg(
            lowest=pl.col("demographic").first(),
            ratio=pl.col(YPLL_RATE_COL).get(0) / pl.col(YPLL_RATE_COL).get(1),
        )
    )
    if set(ranked["lowest"]) != {"multiracial"}:
        raise ValueError(f"multiracial is not the lowest rate every year: {ranked}")
    return {
        "multiracial_lowest_rate_max_ratio_to_next": ranked["ratio"].max(),
        "multiracial_ypll_2000_2007": [
            multiracial_early.min(),
            multiracial_early.max(),
        ],
        "race_unknown_ypll_2000_2006": [unknown_early.min(), unknown_early.max()],
        "race_unknown_ypll_max_since_2007": _years(rt.RACE_UNKNOWN, 2007).max(),
    }


def race_break_ypll_prose(f: dict) -> str:
    """:data:`rt.RACE_SENTENCE` (worded for years lost), Hispanic
    under-reporting, and the race series breaks in years lost with their
    pinned figures (``f``: :func:`race_break_ypll_facts`). Long: after Data
    Talk's cut, behind a short lead naming ``rt.RACE_BREAKS_STABLE_FROM``."""
    pin = {(p["year"], p["demographic"]): p for p in RACE_BREAK_YPLL_PINS}
    mr_lo, mr_hi = f["multiracial_ypll_2000_2007"]
    ru_lo, ru_hi = f["race_unknown_ypll_2000_2006"]
    all_races = ALL_CAUSES_YPLL_PINS[0][YPLL_RATE_COL]
    return (
        "Race groups follow the platform convention from OASIS's race x "
        "ethnicity cross: hispanic is Hispanic of any race; white, black, "
        "asian, native_american (American Indian or Alaska Native), "
        "pacific_islander (Native Hawaiian or Other Pacific Islander) and "
        "multiracial are non-Hispanic. race_unknown is our calculation, all "
        "minus those seven (unknown ethnicity, or non-Hispanic of unknown "
        "race), so the race groups' years lost add up to all wherever the race "
        "mask (below) leaves them; it has no population and so no rate. "
        "Hispanic ethnicity is under-reported on "
        "death certificates, so hispanic figures may be low. The smaller race "
        "groups' series break in ways that look like changes in how race was "
        "recorded, not in mortality (our reading; the deaths_by_cause topics "
        "show the same breaks in deaths): Georgia's multiracial years lost "
        f"were {fmt_years(mr_lo)}-{fmt_years(mr_hi)} a year in 2000-2007, then "
        f"{fmt_years(pin[(2008, 'multiracial')][YPLL_COL])} in 2008, "
        f"{fmt_years(pin[(2009, 'multiracial')][YPLL_COL])} in 2009 and "
        f"{fmt_years(pin[(2012, 'multiracial')][YPLL_COL])} in 2012; "
        "native_american's YPLL rate went from "
        f"{pin[(2005, 'native_american')][YPLL_RATE_COL]:,} (2005) to "
        f"{pin[(2008, 'native_american')][YPLL_RATE_COL]:,} (2008); asian years "
        f"lost went {fmt_years(pin[(2005, 'asian')][YPLL_COL])}, "
        f"{fmt_years(pin[(2006, 'asian')][YPLL_COL])}, "
        f"{fmt_years(pin[(2007, 'asian')][YPLL_COL])} in 2005-2007; and "
        f"{fmt_years(ru_lo)}-{fmt_years(ru_hi)} years a year in 2000-2006 are "
        "race_unknown (mostly unknown ethnicity), against at most "
        f"{fmt_years(f['race_unknown_ypll_max_since_2007'])} since, so the "
        "non-Hispanic groups are undercounted then. Since "
        f"{rt.RACE_BREAKS_STABLE_FROM} multiracial has had Georgia's lowest "
        "all-cause YPLL rate of any race group every year, at most "
        f"{math.ceil(f['multiracial_lowest_rate_max_ratio_to_next'] * 100)}% of "
        "the next lowest "
        f"(2024: {pin[(2024, 'multiracial')][YPLL_RATE_COL]:,} against "
        f"{all_races:,} for all races), probably because death certificates "
        "record more than "
        "one race far less often than population estimates do (our reading): "
        "don't compare them with other groups, and don't read the small "
        f"groups' changes before {rt.RACE_BREAKS_STABLE_FROM} as trends."
    )


def fmt_years(value: float) -> str:
    """Years lost as prose: whole values without a decimal, halves with one."""
    return f"{int(value):,}" if value == int(value) else f"{value:,.1f}"


# -----------------------------------------------------------------------------
# Dementia coding shift, 2014-2016 (the helper's caveat, in years lost)
# -----------------------------------------------------------------------------

# Georgia's alzheimers_disease years lost in rt.DEMENTIA_SHIFT_YEARS (2013,
# 2016), all groups: the same series in both rankable lists.
DEMENTIA_SHIFT_ALZHEIMERS_YPLL = (861.5, 1_753.5)


def dementia_shift_ypll_pins(
    counterparts: Mapping[str, tuple[float, float]],
) -> list[dict]:
    """Pins of Georgia's years lost in ``rt.DEMENTIA_SHIFT_YEARS`` for
    ``alzheimers_disease`` and each counterpart cause."""
    series = {"alzheimers_disease": DEMENTIA_SHIFT_ALZHEIMERS_YPLL, **counterparts}
    return [
        rt.state_pin(year, "all", cause, **{YPLL_COL: value})
        for cause, values in series.items()
        for year, value in zip(rt.DEMENTIA_SHIFT_YEARS, values, strict=True)
    ]


def dementia_shift_facts(gold: pl.DataFrame) -> dict:
    """Georgia's all-cause years lost in ``rt.DEMENTIA_SHIFT_YEARS``, for the
    shares :func:`dementia_shift_ypll_lead` quotes."""
    rows = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("demographic") == "all")
        & (pl.col("cause") == "all")
        & pl.col("year").is_in(rt.DEMENTIA_SHIFT_YEARS)
    ).sort("year")
    return {"all_causes_ypll_dementia_years": rows[YPLL_COL].to_list()}


def dementia_shift_ypll_lead(f: dict) -> str:
    """The caveat's first sentence and the start of the second; the topic
    continues it with ``, while ...`` (its counterpart) and ends it. After
    Data Talk's cut. ``f``: :func:`dementia_shift_facts`."""
    (first, last) = rt.DEMENTIA_SHIFT_YEARS
    d_before, d_after = rt.DEMENTIA_SHIFT_ALZHEIMERS
    y_before, y_after = DEMENTIA_SHIFT_ALZHEIMERS_YPLL
    all_before, all_after = f["all_causes_ypll_dementia_years"]
    return (
        f"Dementia deaths moved between causes in {first + 1}-{last} (our "
        "reading: a change in how they were coded, not in how many people "
        "died): Georgia's alzheimers_disease deaths nearly doubled, from "
        f"{d_before:,} in {first} to {d_after:,} in {last} (deaths_by_cause "
        "topics). Most dementia deaths are at 75 and over and add no years, so "
        "the shift is small in years lost: alzheimers_disease went from "
        f"{fmt_years(y_before)} to {fmt_years(y_after)} years "
        f"({y_before / all_before:.1%} and {y_after / all_after:.1%} of "
        "Georgia's years lost)"
    )


# The second dementia move, 2014-2025 (rt.dementia_second_move_clause):
# Georgia's alzheimers_disease years lost in rt.DEMENTIA_SECOND_MOVE_RATE_YEARS
# (2018, 2025), all groups, the same series in both lists. They do not fall
# as its deaths do: few of the moved deaths were before 75.
DEMENTIA_SECOND_MOVE_ALZHEIMERS_YPLL = (2_155.5, 2_302)


def dementia_second_move_ypll_pins() -> list[dict]:
    """Pins of :func:`dementia_second_move_ypll_sentence`: Georgia's
    alzheimers_disease years lost in ``rt.DEMENTIA_SECOND_MOVE_RATE_YEARS``."""
    return [
        rt.state_pin(year, "all", "alzheimers_disease", **{YPLL_COL: value})
        for year, value in zip(
            rt.DEMENTIA_SECOND_MOVE_RATE_YEARS,
            DEMENTIA_SECOND_MOVE_ALZHEIMERS_YPLL,
            strict=True,
        )
    ]


def dementia_second_move_ypll_sentence(holder: str) -> str:
    """The second move's caveat in years lost (after Data Talk's cut, after
    :func:`dementia_shift_ypll_lead`'s sentence). ``holder``: the cause of the
    topic's list that holds G31.1."""
    (r0, r1), (v0, v1) = (
        rt.DEMENTIA_SECOND_MOVE_RATE_YEARS,
        DEMENTIA_SECOND_MOVE_ALZHEIMERS_YPLL,
    )
    y0 = rt.DEMENTIA_SECOND_MOVE_YEARS[0]
    return (
        f"{rt.dementia_second_move_clause(holder)}. Few of these deaths were "
        "before 75, so years lost barely show it (alzheimers_disease: "
        f"{fmt_years(v0)} years in {r0}, {fmt_years(v1)} in {r1}), but don't "
        f"read alzheimers_disease or {holder} as a trend after {y0}."
    )


# -----------------------------------------------------------------------------
# The residual's one-year jumps (the helper's caveat, in years lost)
# -----------------------------------------------------------------------------


def residual_spike_ypll_pins(residual: str, ypll: Mapping[int, float]) -> list[dict]:
    """Pins of Georgia's residual years lost in each spike year and the years
    on either side (``ypll``: year -> years lost, all groups)."""
    need = {y + d for y in rt.RESIDUAL_SPIKE_YEARS for d in (-1, 0, 1)}
    if set(ypll) != need:
        raise ValueError(f"residual spike pins need years {sorted(need)}")
    return [rt.state_pin(y, "all", residual, **{YPLL_COL: v}) for y, v in ypll.items()]


def residual_spike_ypll_sentence(residual: str, ypll: Mapping[int, float]) -> str:
    """One sentence on the residual's jumps in years lost (pinned ``ypll``;
    after Data Talk's cut)."""
    years = rt.RESIDUAL_SPIKE_YEARS
    excess = [ypll[y] - (ypll[y - 1] + ypll[y + 1]) / 2 for y in years]
    if min(excess) <= 0:
        raise ValueError(f"{residual}: not a jump in every spike year: {excess}")
    lo, hi = (int(round(x / 100) * 100) for x in (min(excess), max(excess)))
    spikes = [f"{y} ({fmt_years(ypll[y])})" for y in years]
    return (
        f"Georgia's {residual} years lost jump for one year in "
        f"{', '.join(spikes[:-1])} and {spikes[-1]}, about {lo:,} to {hi:,} "
        "years above the average of the years before and after, as its deaths "
        "do (deaths_by_cause topics): in OASIS's Detailed list those extra "
        "deaths are in none of its 15 cause groups, mostly ill-defined or "
        "unknown causes (ICD-10 R codes), probably deaths whose cause was "
        "still pending (our reading; OASIS documents no reason)."
    )


# =============================================================================
# Quality checks every YPLL topic carries (§15b)
# =============================================================================

NUM_PLACES = 160  # Georgia + 159 counties
TOLERANCE = 0.001  # sums of half-years are exact; a guard for float sums


def rows_per_year(causes: rt.CauseList) -> int:
    """Places x groups x (the list's codes, ``all`` included, + residual)."""
    return NUM_PLACES * len(rt.DEMOGRAPHICS) * (len(causes.codes) + 1)


def _sum_check(
    name: str,
    description: str,
    *,
    group: str,
    total: str,
    parts: str,
    col: str,
    n: int | None = None,
    where: str = "",
    skip_null: bool = False,
) -> dict:
    """Per ``group``, ``col`` on the rows matching ``total`` equals its sum
    over the rows matching ``parts`` (one scan, conditional aggregation;
    ``n``: the parts must be exactly that many rows). ``skip_null``: leave
    out the groups with a NULL ``col`` (the race mask, decision 5; its own
    checks hold it both ways)."""
    count = f", COUNT(CASE WHEN {parts} THEN 1 END) AS n" if n is not None else ""
    nulls = f", COUNT(CASE WHEN {col} IS NULL THEN 1 END) AS nulls" if skip_null else ""
    broken = (
        "total IS NULL OR parts IS NULL OR "
        + (f"n <> {n} OR " if n is not None else "")
        + f"ABS(total - parts) > {TOLERANCE}"
    )
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {group}, "
            f"SUM(CASE WHEN {total} THEN {col} END) AS total, "
            f"SUM(CASE WHEN {parts} THEN {col} END) AS parts{count}{nulls} "
            f"FROM {{object}} {where} GROUP BY {group}) "
            + (f"WHERE nulls = 0 AND ({broken})" if skip_null else f"WHERE {broken}")
        ),
        "mustBe": 0,
    }


def _in(values: Sequence[str]) -> str:
    return "demographic IN (" + ", ".join(f"'{v}'" for v in values) + ")"


def _masked_place_years(masked: Sequence[Sequence]) -> str:
    """SQL for the masked place-years as a table ``m(y, c)``."""
    if not masked:
        return "(SELECT NULL::INTEGER AS y, NULL::VARCHAR AS c WHERE FALSE) m"
    rows = ", ".join(f"({int(y)}, '{c}')" for y, c in masked)
    return f"(VALUES {rows}) m(y, c)"


def race_mask_checks(masked: Sequence[Sequence]) -> list[dict]:
    """Decision 5 both ways, the YPLL topics' equivalent of
    ``rt.unknown_race_check`` and its converse: no race group's years lost
    or rate in a masked place-year, and years lost NULL nowhere else.
    ``masked``: the place-years (year, county FIPS) :func:`mask_unknown_race`
    masked, listed in the query because the share is measured on deaths,
    which this table does not hold."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    join = (
        f"FROM {{object}} f LEFT JOIN {_masked_place_years(masked)} "
        "ON f.year = m.y AND f.county_fips = m.c"
    )
    hit = f"m.y IS NOT NULL AND f.demographic IN ({groups})"
    return [
        {
            "name": "race_groups_masked_where_race_mostly_unknown",
            "description": (
                "No race group's years lost or rate in the county-years whose "
                "deaths (all causes) are more than 20% race_unknown (our mask; "
                "the run measures the share on OASIS's deaths, which this table "
                "does not hold, and lists those county-years here)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) {join} WHERE {hit} AND (f.{YPLL_COL} IS NOT "
                f"NULL OR f.{YPLL_RATE_COL} IS NOT NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "years_lost_null_only_where_race_mostly_unknown",
            "description": (
                f"{YPLL_COL} is NULL only on the race groups' rows of those "
                "county-years (the race mask)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) {join} WHERE f.{YPLL_COL} IS NULL AND NOT ({hit})"
            ),
            "mustBe": 0,
        },
    ]


def race_counties_bounded_check() -> dict:
    """Decision 5 keeps the race groups' county years lost tested: per race
    group, year and cause, Georgia's years lost minus the unmasked counties'
    lie between 0 and the masked counties' known-race years lost (all minus
    race_unknown), so they match (within :data:`TOLERANCE`) where no county
    is masked; every county row present."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    y = YPLL_COL
    county = "f.county_fips IS NOT NULL"
    hidden = f"{county} AND f.{y} IS NULL"
    return {
        "name": "race_group_counties_bounded_by_georgia",
        "description": (
            "For each race group, year and cause, Georgia's years lost minus the "
            "unmasked counties' are at least 0 and at most the masked counties' "
            "known-race years lost (all minus race_unknown): 0 where the race "
            "mask NULLs no county, so the race groups' counties add up to "
            "Georgia there."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT f.year, f.demographic, f.cause, "
            f"SUM(CASE WHEN f.county_fips IS NULL THEN f.{y} END) AS state, "
            f"COALESCE(SUM(CASE WHEN {county} THEN f.{y} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {hidden} THEN k.known END), 0) AS hidden, "
            f"COUNT(CASE WHEN {hidden} AND k.known IS NULL THEN 1 END) AS open, "
            f"COUNT(CASE WHEN {county} THEN 1 END) AS n "
            "FROM {object} f LEFT JOIN (SELECT year, county_fips, cause, "
            f"SUM(CASE WHEN demographic = 'all' THEN {y} END) - "
            f"SUM(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {y} END) "
            "AS known FROM {object} WHERE county_fips IS NOT NULL "
            "GROUP BY year, county_fips, cause) k ON f.year = k.year AND "
            "f.county_fips = k.county_fips AND f.cause = k.cause "
            f"WHERE f.demographic IN ({groups}) "
            "GROUP BY f.year, f.demographic, f.cause) "
            f"WHERE state IS NULL OR open > 0 OR n <> {NUM_PLACES - 1} OR "
            f"state - shown < -{TOLERANCE} OR state - shown > hidden + {TOLERANCE}"
        ),
        "mustBe": 0,
    }


def race_counties_exact_check() -> dict:
    """The exact form of :func:`race_counties_bounded_check`, summed over the
    seven race groups (``_hospital.race_counties_exact_check`` within
    :data:`TOLERANCE`): per year and cause, Georgia's race groups' years lost
    minus the unmasked counties' race groups' equal the masked counties'
    known-race years lost (all minus race_unknown), and match where no county
    is masked."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    y = YPLL_COL
    race = f"f.demographic IN ({groups})"
    masked = "m.county_fips IS NOT NULL"
    return {
        "name": "race_groups_masked_counties_exact",
        "description": (
            "For each year and cause: Georgia's race groups' years lost minus the "
            "unmasked counties' race groups' equal the masked counties' "
            "known-race years lost (all minus race_unknown) exactly, and 0 where "
            "the race mask NULLs no county."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT f.year, f.cause, "
            f"SUM(CASE WHEN f.county_fips IS NULL AND {race} THEN f.{y} END) "
            "AS state, "
            f"COALESCE(SUM(CASE WHEN f.county_fips IS NOT NULL AND {race} "
            f"THEN f.{y} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {masked} AND f.demographic = 'all' "
            f"THEN f.{y} END), 0) - COALESCE(SUM(CASE WHEN {masked} AND "
            f"f.demographic = '{rt.RACE_UNKNOWN}' THEN f.{y} END), 0) "
            "AS hidden, "
            f"COUNT(CASE WHEN {race} THEN 1 END) AS n "
            "FROM {object} f LEFT JOIN (SELECT DISTINCT year, county_fips FROM "
            f"{{object}} WHERE county_fips IS NOT NULL AND demographic IN "
            f"({groups}) AND {y} IS NULL) m ON f.year = m.year AND "
            "f.county_fips = m.county_fips GROUP BY f.year, f.cause) "
            f"WHERE n > 0 AND (state IS NULL OR ABS(state - shown - hidden) > "
            f"{TOLERANCE})"
        ),
        "mustBe": 0,
    }


def shared_quality_checks(
    causes: rt.CauseList, *, race_masked: Sequence[Sequence]
) -> list[dict]:
    """The checks every county YPLL topic carries: the rate proof and the
    mask, zero years, half-years, the residuals' shape, the partitions
    (causes, race groups, sexes, counties) of years lost and of the
    population under 75, the race mask both ways and the bound on the race
    groups' counties (``race_masked``: :func:`mask_unknown_race`'s
    ``masked``), the grid and the structural facts."""
    known = list(rt.KNOWN_RACE_GROUPS)
    race_parts = [*known, rt.RACE_UNKNOWN]
    residual = causes.residual
    n_categories = len(causes.codes) - 1
    rate, ypll, pop = YPLL_RATE_COL, YPLL_COL, POPULATION_UNDER_75_COL
    per_year = rows_per_year(causes)
    by_place = "year, county_fips, cause"
    by_group = "year, demographic, cause"
    has_pop = "WHERE demographic <> 'race_unknown'"
    return [
        {
            "name": "ypll_rate_is_ypll_over_population_under_75",
            "description": (
                f"{rate} = {ypll} / {pop} x 100,000 wherever published and the "
                "population under 75 is positive (the pooled_rates declaration)."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {rate} IS NOT NULL AND "
                f"{pop} > 0 AND ABS({rate} - {ypll} * 100000.0 / {pop}) > "
                f"1e-6 * GREATEST(1, {rate})"
            ),
            "mustBe": 0,
        },
        no_population_check(),
        {
            "name": "no_year_lost_zero_rate",
            "description": (
                "A group with no year lost has a rate of 0 where published "
                "(NULL where OASIS withholds it on 1-4 deaths or the group has "
                "no residents under 75)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {ypll} = 0 AND "
                f"COALESCE({rate}, 0) <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "ypll_in_half_years",
            "description": (
                "Years lost come in half-years (each death counted at the "
                "middle of its year of age) and are never negative."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {ypll} < 0 OR "
                f"{ypll} * 2 <> ROUND({ypll} * 2)"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_unknown_has_no_population_or_rate",
            "description": "race_unknown is years lost only: no population, no rate.",
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic = 'race_unknown' "
                f"AND ({pop} IS NOT NULL OR {rate} IS NOT NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": f"{residual}_has_no_rate",
            "description": f"{residual} is our residual of years lost: no rate.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE cause = '{residual}' AND "
                f"{rate} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_present_except_race_unknown",
            "description": f"Every row but race_unknown carries {pop}.",
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic <> "
                f"'race_unknown' AND {pop} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_same_on_every_cause",
            "description": f"{pop} is the place and group's, the same on every cause.",
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                f"COUNT(DISTINCT {pop}) AS n FROM {{object}} "
                "GROUP BY year, county_fips, demographic) WHERE n > 1"
            ),
            "mustBe": 0,
        },
        _sum_check(
            "causes_add_to_all",
            f"The {n_categories} categories plus {residual} add up to cause = "
            "'all' in years lost, for every place, year and group (rows the "
            "race mask NULLs left out).",
            group="year, county_fips, demographic",
            total="cause = 'all'",
            parts="cause <> 'all'",
            col=ypll,
            n=n_categories + 1,
            skip_null=True,
        ),
        _sum_check(
            "race_groups_add_to_all",
            "The seven race groups plus race_unknown add up to all in years lost "
            "(county-years the race mask NULLs left out).",
            group=by_place,
            total="demographic = 'all'",
            parts=_in(race_parts),
            col=ypll,
            n=len(race_parts),
            skip_null=True,
        ),
        _sum_check(
            "sexes_add_to_all",
            "male + female = all in years lost (OASIS has no unknown sex).",
            group=by_place,
            total="demographic = 'all'",
            parts=_in(rt.SEX_GROUPS),
            col=ypll,
            n=len(rt.SEX_GROUPS),
        ),
        _sum_check(
            "race_group_populations_add_to_all",
            "The seven race groups' populations under 75 add up to all's.",
            group=by_place,
            total="demographic = 'all'",
            parts=_in(known),
            col=pop,
        ),
        _sum_check(
            "sex_populations_add_to_all",
            "male + female populations under 75 = all's.",
            group=by_place,
            total="demographic = 'all'",
            parts=_in(rt.SEX_GROUPS),
            col=pop,
        ),
        _sum_check(
            "counties_add_to_georgia",
            "County years lost add up to Georgia's row (groups the race mask "
            "NULLs left out: race_group_counties_bounded_by_georgia bounds "
            "them).",
            group=by_group,
            total="county_fips IS NULL",
            parts="county_fips IS NOT NULL",
            col=ypll,
            n=NUM_PLACES - 1,
            skip_null=True,
        ),
        race_counties_bounded_check(),
        race_counties_exact_check(),
        *race_mask_checks(race_masked),
        _sum_check(
            "county_populations_add_to_georgia",
            "County populations under 75 add up to Georgia's for every group but "
            "race_unknown (the race mask keeps them), so the pooled rate of all "
            "counties is Georgia's for all, male and female, and for a race group "
            "in a year the race mask NULLs none of its county rows.",
            group=by_group,
            total="county_fips IS NULL",
            parts="county_fips IS NOT NULL",
            col=pop,
            where=has_pop,
        ),
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x {len(rt.DEMOGRAPHICS)} "
                f"groups x {len(causes.codes) + 1} causes = {per_year:,} rows."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n FROM {object} "
                f"GROUP BY year) WHERE n <> {per_year}"
            ),
            "mustBe": 0,
        },
        {
            "name": "tract_geoid_always_null",
            "description": "State and county rows only.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "year_from_2000",
            "description": "No health topic goes back before 2000.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE year < 2000",
            "mustBe": 0,
        },
    ]
