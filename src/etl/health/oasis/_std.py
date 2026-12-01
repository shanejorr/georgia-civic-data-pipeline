"""Shared logic for the OASIS sexually transmitted infection (STD) module.

OASIS's STD Data Table Tool page (``/dtt/std``; shared bronze
``data/bronze/health/oasis/dtt_std``, one response per year and breakdown,
2000-2023) feeds two topics: ``sexually_transmitted_infections`` (built
2026-10-29, the first user) and ``congenital_syphilis``. Every response
selects all 12 causes of the page's ``Sexually Transmitted Diseases`` list:
the STI total (``All STD Except Congenital Syphilis``), its 10 categories,
and ``Congenital Syphilis`` (a separate group: its "rate" divides by live
births, so it is its own topic). Each topic keeps its own causes
(``labels=``) and records the others as filtered.

The module is a rate module like mortality, so it reuses the rate-topic
helper's public pieces (``_rate_topic``: decoding, the race and sex rows,
OASIS's population, the no-population mask, geography, the crude-rate proof,
the rate ``null_meaning`` wording, pins), but it cannot use
``_rate_topic.build_gold``: that stops on any coded count by design (every
death count is published), and OASIS **suppresses STD counts**. What this
module adds, with the evidence for each:

1. **Count suppression** (OASIS's definitions page ``DefSTD.html``, "STD
   Data Suppression Rules", checked 2026-10-29): ``-6`` (NA4) the group has
   fewer than 100 residents in the place, so the number and its rates are
   hidden at every geography level, the state included; ``-7`` (NA5) fewer
   than 5 cases, the number hidden at county (and district) level. Georgia's
   own counts of 1-4 are shown (LGV 2004: 1). In bronze a ``-6`` count
   appears only where there is at least one case (a group with under 100
   residents and no cases shows 0), and every ``-7`` count carries a ``-5``
   rate. Both are NULL in gold (:data:`COUNT_CODE_REASONS`,
   :func:`count_null_meaning`).
2. **Checks only on published cells.** OASIS's summary rows and identities
   are cross-checked wherever every cell they compare is published; a coded
   cell is never assumed (:func:`read_breakdown`, :func:`check_identities`;
   cells compared and skipped are counted on the manifest note
   ``summary_row_checks``). ``County Summary`` is the sum of the counties,
   hidden counts included, and Georgia's row also counts cases placed in no
   county (manifest note ``cases_in_no_county``: Georgia minus ``County
   Summary`` per cause, all groups); each
   ``Selected Races/Ethnicities/Sexes Total`` equals its ``All ...`` row;
   ``Selected Causes Total`` is the sum of the 10 STI categories (neither the
   STI total nor congenital syphilis: OASIS's "subcategories" rule), which
   falls 0-17 short of the STI total in 2000-2014 and equals it from 2015
   (Georgia; the STI topic checks it).
3. **race_unknown reveals nothing OASIS's table does not** (the domain rule
   "never undo a publisher's suppression"; Shane's looser rule,
   2026-10-29). The rate helper's residual (``all`` minus the seven platform
   groups) is NULL only where OASIS hides one of the eight counts it
   subtracts (``all``, ``hispanic`` or a non-Hispanic race), so the
   subtraction never prints a hidden count. Where OASIS hides its own
   unknown-ethnicity or non-Hispanic unknown-race cell (``-6``: no
   population) beside the eight shown counts, the residual is still given:
   it is a sum of published counts, and OASIS's identities (``All =
   Hispanic + Not Hispanic + Unknown``, ``Not Hispanic`` = the races' sum)
   give the same figure from its own table (3,087 STI values, 8 congenital
   syphilis values the strict rule withheld). It can be 1-4 in a county.
   :func:`race_unknown_rows` checks the two routes agree wherever both
   exist; the manifest's ``derived_rows`` counts the NULL rows
   (``race_unknown_null``) and those published beside a hidden unknown cell
   (``race_unknown_beside_hidden_unknown_cells``).
4. **Unknown sex** has no platform demographic: those cases (at most 1.5% of
   Georgia's a year) are only in ``all``, so ``male + female`` can fall short
   of ``all`` (:data:`UNKNOWN_SEX_SENTENCE`; the identity ``All Sexes = Male +
   Female + Unknown`` is checked where published).
5. **Race groups the case reports did not record** (:data:`UNRECORDED`;
   rows dropped, Shane's rule of 2026-10-29: drop a row when no value can
   exist). OASIS shows 0 STI cases of every kind, in every place, for
   non-Hispanic pacific_islander in 2000-2007 and multiracial in 2000-2007
   and 2009 (multiracial: 3 in 2008, 37 in 2010), with rates of 0, though
   3,492-4,924 non-Hispanic Georgians were Pacific Islander and
   68,636-136,447 multiracial in those years (OASIS's population module),
   enough for dozens of cases a year at Georgia's rates. The category was not
   in use on case reports those years (our reading: no value was recorded,
   so none is withheld; the hospital topics drop their race rows before
   2016 for the same reason). :func:`unrecorded_drops` gives the drops;
   :func:`build_gold`'s ``drop`` hook (:func:`apply_drops`) proves every
   count of the rows is 0 and drops them, recorded as filtered rows; a topic
   whose own statewide zeros prove it checks no other race group has a
   statewide zero year (:func:`check_no_other_statewide_zero`).
6. **Layout.** :class:`Layout` gives the gold columns (the rate helper's,
   with a topic-named category column instead of ``cause``);
   :func:`build_gold` reads, checks and finishes one year at a time (one
   response decoded at a time), and :func:`export_by_year` writes them.
7. **Another denominator, no age-adjusted rate** (added 2026-10-29 for
   ``congenital_syphilis``; the defaults keep the STI topic's layout and
   gold byte for byte). ``Layout.denominator`` names the crude rate's
   denominator column (``num_births`` there: OASIS divides congenital
   syphilis by live births, DefSTD.html "STD Rate"), read by the
   ``population`` callable of :func:`build_gold`; ``no_denominator`` lists
   the groups with no published denominator (``race_unknown``; for births
   also ``male`` / ``female``: the births module has no sex breakdown), whose
   published rates the topic proves its own way; ``no_denominator_reason``
   words the no-denominator mask (the rate helper's decision 7 on that
   column). ``adjusted=False`` drops the age-adjusted rate from gold after
   proving OASIS never publishes it (:func:`check_no_adjusted_rate`: coded,
   or 0 on no cases). :func:`check_crude_rate` proves count / denominator x
   per on every row with a denominator.
8. **Rows that cannot exist are dropped** (Shane, 2026-10-29): a category in
   years it could not be recorded (the STI topic's retired syphilis stages;
   decision 5's race groups). ``build_gold(drop=...)`` drops them per year,
   after the platform rows are built and before the denominator, the
   no-denominator mask and the code tallies, so every count and
   ``null_meaning`` covers the kept rows only; :func:`apply_drops` stops
   the run unless every dropped count is 0 (``race_unknown`` may be NULL by
   its own rule) and records the rows as filtered, per year and reason.
9. **The unknown share of a place-year** (decision 3 of 2026-10-29, the
   race mask at 20%): :func:`unknown_share_bounds` measures ``race_unknown``
   ÷ ``all`` from OASIS's race x ethnicity table of one cause and place:
   all 32 cells (the eight race rows, All Races included, by the four
   ethnicity columns, All Ethnicities included), each published cell at its
   value and each hidden one in its box (``-7``: 1-4; ``-6``: at least 1),
   tied by OASIS's identities (every race row is the sum of its three
   ethnicity cells, every ethnicity column the sum of its seven race cells;
   :func:`check_identities` proves them on every fully published row and
   column). Where ``race_unknown`` is published the share is exact; elsewhere
   a small integer program gives its exact range over that table (review fix
   of 2026-10-30, second round: the first read only 11 of the 32 cells). A
   place-year whose total OASIS hides (``all`` 1-4, or ``-6``) is assessed
   too: it is masked where every table the cells allow has more than 20%
   unknown (for example ``race_unknown`` at least 1 while ``all`` is at most
   4). The mask applies only where the share is surely above 20%; one whose
   range straddles 20% is left unmasked (counted on the manifest), and a
   place-year with no case has no share. **The joint program** (third
   review round of 2026-10-30, the orchestrator's ruling: any identity
   OASIS's tables satisfy counts toward proving the share): a place-year
   the place's own table leaves straddling is bounded again on
   :class:`JointProgram`, one integer program for the year over the race x
   ethnicity tables of Georgia, the 159 counties and County Summary, tied by
   each table's identities, County Summary = the counties' sum and Georgia
   >= County Summary per cell (:func:`check_county_summary` proves both on
   published cells), and, for the STI total, its 10 categories per place
   and cell (the total equals their sum from :data:`STI_PARTS_EXACT_FROM`,
   is at least it before; :func:`check_parts_identity` proves it on every
   fully published cell each run). The County Summary rows reach the topic
   through ``build_gold``'s ``on_year`` hook
   (:data:`COUNTY_SUMMARY_RACE_ETH`). The program's matrix is no longer
   totally unimodular, so it is solved as an integer program (``milp``).
   The bounds use published cells only, so the mask reveals nothing
   OASIS's tables do not, and no bound of a hidden total is written out.

What ``congenital_syphilis`` wires: ``Layout(category=None,
denominator="num_births", adjusted=False, no_denominator=(race_unknown,
male, female), ...)`` with its own measures (:func:`measures`), ``labels=
{CONGENITAL: ...}``, a births ``population`` callable
(``_infant.read_births``), the count codes' wording (``count_null_meaning``
``reasons=``: its ``-6`` is fewer than 100 live births) and its own prose.
Whether the unrecorded race years apply to its few cases is its own check:
a statewide 0 is ordinary there, so the evidence is the STI total in the
same responses (``build_gold(on_year=...)`` with :func:`sti_total_by_race`,
then :func:`check_unrecorded_evidence`); :func:`apply_drops` proves its own
rows of those years are 0 before dropping them.
"""

from __future__ import annotations

import gc
import logging
from collections import Counter
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

import numpy as np
import polars as pl
from scipy import sparse
from scipy.optimize import Bounds, LinearConstraint, milp

from src.etl.health.oasis import _rate_topic as rt
from src.utils.demographics import DEMOGRAPHIC_ALIASES
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
)
from src.utils.validators import HEALTH_DOMAIN_CONFIG

logger = logging.getLogger(__name__)

# =============================================================================
# 1. The module
# =============================================================================

MODULE = "std"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_std"
CAUSE_SOURCE = "Sexually Transmitted Diseases"
SLUG = "sexuallytran"  # _dtt.cause_source_slug(CAUSE_SOURCE)
# The page offers 1998-2023 (timeSTD.json); bronze holds 2000 on. A new year
# stops the run (check_bronze_years) until the dated prose is updated.
EXPECTED_YEARS: tuple[int, ...] = tuple(range(2000, 2024))
SOURCE_URL = "https://oasis.state.ga.us/dtt/std"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefSTD.html"
ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDISTD.html"

# The cause list as the responses label it (the request spells the total
# "All STD except ..."; the response capitalizes "Except").
STI_TOTAL = "All STD Except Congenital Syphilis"
STI_CATEGORIES: tuple[str, ...] = (
    "Chancroid",
    "Chlamydia",
    "Gonorrhea",
    "LGV",
    "Syphilis, primary",
    "Syphilis, secondary",
    "Syphilis, early non-primary non-secondary",
    "Syphilis, late latency",
    "Syphilis, unknown latency",
    "Syphilis, neuro-",
)
CONGENITAL = "Congenital Syphilis"
ALL_CAUSES: tuple[str, ...] = (STI_TOTAL, *STI_CATEGORIES, CONGENITAL)
SELECTED_CAUSES = rt.SELECTED_CAUSES

COUNT_MEASURE = "Sexually Transmitted Infections"
CRUDE_MEASURE = "Sexually Transmitted Infection Rate"
ADJUSTED_MEASURE = "Age-Adjusted Sexually Transmitted Infection Rate"

# OASIS's count codes in this module (DefSTD.html "STD Data Suppression
# Rules"; _dtt.NEG_CODES), worded for a count column's null_meaning.
COUNT_CODE_REASONS: dict[int, str] = {
    -6: (
        "the group has fewer than 100 residents in the place and at least one "
        "case: OASIS hides the number and its rates at every level, the state "
        "included"
    ),
    -7: (
        "a county had 1-4 cases: OASIS hides county counts under 5 (Georgia's "
        "own small counts are shown)"
    ),
}

# Race x ethnicity cells race_unknown is built from (the rate helper's
# residual) and the two OASIS cells it equals (decision 3).
RACE_ALL = "All Races|All Ethnicities"
RACE_HISPANIC = "All Races|Hispanic"
NH_RACES = tuple(f"{r}|Not Hispanic" for r in rt.OASIS_RACES if r != "Unknown")
UNKNOWN_ETHNICITY = "All Races|Unknown"
UNKNOWN_RACE_NH = "Unknown|Not Hispanic"
NH_ALL = "All Races|Not Hispanic"
# OASIS's whole race x ethnicity table of one cause and place (decision 9):
# eight race rows (All Races first) by four ethnicity columns (All
# Ethnicities first), as "Race|Ethnicity".
RACE_ROWS: tuple[str, ...] = ("All Races", *rt.OASIS_RACES)
ETHNICITIES: tuple[str, ...] = (
    "All Ethnicities",
    "Hispanic",
    "Not Hispanic",
    "Unknown",
)
TABLE_CELLS: tuple[str, ...] = tuple(f"{r}|{e}" for r in RACE_ROWS for e in ETHNICITIES)
# Decision 9's joint program: the key under which build_gold's on_year hook
# gets the race x ethnicity County Summary rows, and the first year whose
# STI total equals the sum of its 10 categories cell by cell (before, it is
# at least that sum: cases in no listed category).
COUNTY_SUMMARY_RACE_ETH = "race-eth County Summary"
STI_PARTS_EXACT_FROM = 2015

# Decision 5: race groups OASIS shows with no STI case of any kind anywhere
# (Georgia, all STIs, 0) -> years. Pinned: apply_drops and the topics' own
# checks stop the run if a re-pull changes the set.
UNRECORDED: dict[str, tuple[int, ...]] = {
    "pacific_islander": tuple(range(2000, 2008)),
    "multiracial": (*range(2000, 2008), 2009),
}
UNRECORDED_REASON = (
    "race group not recorded on STD case reports that year: OASIS shows 0 STI "
    "cases of every kind in every place (Georgia, all STIs: 0) and rates of 0, "
    "a category not in use rather than a measurement (our reading); rows "
    "dropped (no value can exist)"
)


@dataclass(frozen=True)
class RowDrop:
    """Rows of one value of ``column`` (``demographic`` or the topic's
    category) in years it could not be recorded (decision 8): dropped, after
    proving each count is 0."""

    column: str
    value: str
    years: tuple[int, ...]
    reason: str


def unrecorded_drops() -> list[RowDrop]:
    """Decision 5's race-group years as drops."""
    return [
        RowDrop("demographic", demo, years, f"{demo}: {UNRECORDED_REASON}")
        for demo, years in UNRECORDED.items()
    ]


def measures(count_col: str, crude_col: str, adjusted_col: str) -> rt.RateMeasures:
    """The module's three measures with a topic's gold column names."""
    return rt.RateMeasures(
        count=COUNT_MEASURE,
        crude=CRUDE_MEASURE,
        adjusted=ADJUSTED_MEASURE,
        count_col=count_col,
        crude_col=crude_col,
        adjusted_col=adjusted_col,
    )


@dataclass(frozen=True)
class Layout:
    """A topic's gold layout: the rate helper's columns (key metric, crude
    rate, count, population), with ``category`` (e.g. ``infection``) in place
    of ``cause``, or no category column.

    Decision 7: ``denominator`` is the crude rate's denominator column
    (OASIS's population by default); ``no_denominator`` the groups without
    one; ``no_denominator_reason`` the mask's wording where it is 0;
    ``denominator_label`` names its manifest note; ``adjusted=False`` leaves
    the age-adjusted rate out of gold (the crude rate is then the key
    metric)."""

    measures: rt.RateMeasures
    category: str | None = "infection"
    denominator: str = rt.POPULATION_COL
    adjusted: bool = True
    no_denominator: tuple[str, ...] = (rt.RACE_UNKNOWN,)
    no_denominator_reason: str = rt.NO_POPULATION_REASON
    denominator_label: str = "population"

    @property
    def _cat(self) -> list[str]:
        return [self.category] if self.category else []

    @property
    def rate_columns(self) -> tuple[str, ...]:
        """The gold rate columns (the rate helper's order: adjusted, crude)."""
        m = self.measures
        return m.rate_cols if self.adjusted else (m.crude_col,)

    @property
    def measure_columns(self) -> list[str]:
        """The gold columns of OASIS's measures (rates, then the count)."""
        return [*self.rate_columns, self.measures.count_col]

    @property
    def metric_columns(self) -> list[str]:
        return [*self.measure_columns, self.denominator]

    @property
    def natural_keys(self) -> list[str]:
        return ["year", "county_fips", "tract_geoid", "demographic", *self._cat]

    @property
    def standard_columns(self) -> list[str]:
        return [*self.natural_keys, *self.metric_columns, "detail_level"]

    @property
    def target_types(self) -> dict[str, pl.DataType]:
        return {
            "year": pl.Int32,
            "county_fips": pl.Utf8,
            "tract_geoid": pl.Utf8,
            "demographic": pl.Utf8,
            **{c: pl.Utf8 for c in self._cat},
            **dict.fromkeys(self.rate_columns, pl.Float64),
            self.measures.count_col: pl.Int64,
            self.denominator: pl.Int64,
            "detail_level": pl.Utf8,
        }

    @property
    def dedup_keys(self) -> dict[str, list[str]]:
        return {
            "state": ["year", "demographic", *self._cat],
            "county": ["year", "county_fips", "demographic", *self._cat],
        }


@dataclass
class YearCounts(rt.YearCounts):
    """The rate helper's row accounting plus this module's own rows."""

    other_cause_rows: int = 0  # causes another topic keeps
    unknown_sex_rows: int = 0  # OASIS's Unknown sex (no platform group)
    # Decision 3: NULL rows (a count it subtracts is hidden), and rows given
    # though OASIS hides its own unknown-ethnicity or unknown-race cell.
    race_unknown_null: int = 0
    race_unknown_beside_hidden_unknown: int = 0
    no_county: dict[str, int] = field(default_factory=dict)  # per cause label


# =============================================================================
# 2. Reading and cross-checking one response
# =============================================================================


def _same(a: pl.Expr, b: pl.Expr) -> pl.Expr:
    """Both NULL, or equal (relative 1e-9)."""
    return (a.is_null() & b.is_null()) | (
        a.is_not_null()
        & b.is_not_null()
        & ((a - b).abs() <= 1e-9 * pl.max_horizontal(pl.lit(1.0), a.abs()))
    )


def _require_same(
    left: pl.DataFrame,
    right: pl.DataFrame,
    on: list[str],
    cols: list[str],
    what: str,
) -> int:
    """Stop unless ``left`` and ``right`` match row for row on ``cols``
    (values and codes, NULL-aware); returns the rows compared."""
    if left.height != right.height:
        raise ValueError(f"{what}: {left.height} rows vs {right.height}")
    joined = left.join(right, on=on, how="full", suffix="_r", coalesce=True)
    ok = pl.all_horizontal([_same(pl.col(c), pl.col(f"{c}_r")) for c in cols])
    bad = joined.filter(~ok)
    if bad.height:
        raise ValueError(f"{what}: differs on {bad.height} rows: {bad.head(5)}")
    return left.height


def _add(checks: dict[str, int], key: str, n: int) -> None:
    checks[key] = checks.get(key, 0) + int(n)


def check_county_summary(
    frame: pl.DataFrame, count: str, where: str, checks: dict[str, int]
) -> pl.DataFrame:
    """``County Summary`` against Georgia and the counties (decision 2).

    Unlike mortality's, this module's ``County Summary`` is the sum of the
    159 counties, hidden counts included, and Georgia's row also counts cases
    placed in no county: wherever both are published, ``County Summary`` <=
    ``Georgia``, and ``County Summary`` >= the published county counts plus
    one per hidden county count, equal when none is hidden. Returns, per
    row-dimension values, Georgia minus ``County Summary`` (``no_county``:
    the cases placed in no county)."""
    dims = [c for c in frame.columns if c in ("Race", "Ethnicity", "Sex", "Cause")]
    geo = pl.col(rt.GEO)
    summary = frame.filter(geo == rt.COUNTY_SUMMARY).select(dims + [count])
    state = frame.filter(geo == rt.STATE).select(dims + [pl.col(count).alias("_ga")])
    counties = (
        frame.filter(~geo.is_in([rt.STATE, rt.COUNTY_SUMMARY]))
        .group_by(dims)
        .agg(
            pl.col(count).sum().alias("_pub"),
            pl.col(count).null_count().alias("_hidden"),
            pl.len().alias("_n"),
        )
    )
    joined = summary.join(state, on=dims, how="full", coalesce=True).join(
        counties, on=dims, how="full", coalesce=True
    )
    if joined.height != summary.height or joined.filter(pl.col("_n") != 159).height:
        raise ValueError(f"{where}: County Summary, Georgia or a county row missing")
    both = pl.col(count).is_not_null() & pl.col("_ga").is_not_null()
    bad = joined.filter(
        both
        & (
            (pl.col(count) > pl.col("_ga"))
            | (pl.col(count) < pl.col("_pub") + pl.col("_hidden"))
            | ((pl.col("_hidden") == 0) & (pl.col(count) != pl.col("_pub")))
        )
    )
    if bad.height:
        raise ValueError(
            f"{where}: County Summary is not the counties' sum within Georgia on "
            f"{bad.height} rows: {bad.head(5)}"
        )
    _add(
        checks, "county_summary_is_counties_within_georgia", joined.filter(both).height
    )
    _add(checks, "county_summary_skipped_coded", joined.filter(~both).height)
    return joined.filter(both).select(
        *dims, (pl.col("_ga") - pl.col(count)).cast(pl.Int64).alias("no_county")
    )


def check_summary_rows(
    frame: pl.DataFrame, measures: rt.RateMeasures, where: str, checks: dict[str, int]
) -> pl.DataFrame:
    """OASIS's summary rows of one response (decision 2); stop on a mismatch.

    ``County Summary`` (:func:`check_county_summary`, whose ``no_county``
    frame is returned); each ``Selected ... Total`` = its list's ``All ...``
    row, counts and codes alike; ``Selected Causes Total`` = the sum of the
    10 STI categories wherever all 11 counts are published (cells with a
    coded count are counted as skipped, never assumed)."""
    count = measures.count_col
    dims = [c for c in frame.columns if c in ("Race", "Ethnicity", "Sex", "Cause")]
    no_county = check_county_summary(frame, count, where, checks)
    for dim, (total, selected) in rt.LIST_TOTALS.items():
        if dim not in frame.columns:
            continue
        rest = [rt.GEO, *(d for d in dims if d != dim)]
        cols = [count, count + rt.CODE]
        _add(
            checks,
            f"selected_total_equals_all_{dim.lower()}",
            _require_same(
                frame.filter(pl.col(dim) == selected).select(rest + cols),
                frame.filter(pl.col(dim) == total).select(rest + cols),
                rest,
                cols,
                f"{where}: {selected} vs {total}",
            ),
        )
    rest = [rt.GEO, *(d for d in dims if d != "Cause")]
    total = frame.filter(pl.col("Cause") == SELECTED_CAUSES).select(
        rest + [pl.col(count).alias("_total")]
    )
    parts = (
        frame.filter(pl.col("Cause").is_in(STI_CATEGORIES))
        .group_by(rest)
        .agg(
            pl.col(count).sum().alias("_parts"),
            pl.col(count).null_count().alias("_coded"),
            pl.len().alias("_n"),
        )
    )
    joined = total.join(parts, on=rest, how="full", coalesce=True)
    if joined.filter(pl.col("_n") != len(STI_CATEGORIES)).height or (
        joined.height != total.height
    ):
        raise ValueError(f"{where}: a place or group lacks a cause or the total row")
    full = pl.col("_total").is_not_null() & (pl.col("_coded") == 0)
    bad = joined.filter(full & (pl.col("_total") != pl.col("_parts")))
    if bad.height:
        raise ValueError(
            f"{where}: {SELECTED_CAUSES} is not the sum of the 10 STI categories "
            f"on {bad.height} rows: {bad.head(5)}"
        )
    _add(checks, "selected_causes_total_equals_sum", joined.filter(full).height)
    _add(checks, "selected_causes_total_skipped_coded", joined.filter(~full).height)
    return no_county


def check_identities(
    frame: pl.DataFrame, breakdown: str, count_col: str, where: str, checks: dict
) -> None:
    """OASIS's own identities on the non-summary cells, where every cell is
    published (decision 2); stop otherwise.

    race-eth, the whole table (decision 9 bounds the unknown share on it):
    every race row (All Races and the seven races, Unknown race included) is
    the sum of its Hispanic, Not Hispanic and Unknown ethnicity cells, and
    every ethnicity column (All Ethnicities included) is the sum of its seven
    race cells. sex: ``All Sexes = Male + Female + Unknown``. Counted per
    identity, place and cause.
    """
    if breakdown == "race-eth":
        wide = frame.with_columns(k=pl.col("Race") + "|" + pl.col("Ethnicity")).pivot(
            on="k", index=[rt.GEO, "Cause"], values=count_col
        )
        missing = [c for c in TABLE_CELLS if c not in wide.columns]
        if missing:
            raise ValueError(f"{where}: race x ethnicity cells {missing} missing")
        identities = {
            "race_eth_rows_add_up": [
                (f"{r}|{ETHNICITIES[0]}", [f"{r}|{e}" for e in ETHNICITIES[1:]])
                for r in RACE_ROWS
            ],
            "race_eth_columns_add_up": [
                (f"{RACE_ROWS[0]}|{e}", [f"{r}|{e}" for r in RACE_ROWS[1:]])
                for e in ETHNICITIES
            ],
        }
    elif breakdown == "sex":
        wide = frame.pivot(on="Sex", index=[rt.GEO, "Cause"], values=count_col)
        identities = {
            "sex_parts_add_to_all": [("All Sexes", ["Male", "Female", "Unknown"])]
        }
    else:
        return
    for name, sums in identities.items():
        for total_cell, parts in sums:
            total = pl.col(total_cell)
            published = total.is_not_null() & pl.all_horizontal(
                [pl.col(p).is_not_null() for p in parts]
            )
            bad = wide.filter(published & (total != pl.sum_horizontal(parts)))
            if bad.height:
                raise ValueError(
                    f"{where}: {name} ({total_cell}) fails on {bad.height}: "
                    f"{bad.head()}"
                )
            _add(checks, name, wide.filter(published).height)
            _add(checks, f"{name}_skipped_coded", wide.filter(~published).height)


def read_breakdown(
    year: int,
    breakdown: str,
    measures: rt.RateMeasures,
    rules: Sequence,
    checks: dict[str, int],
    counts: YearCounts,
    summaries: dict[str, pl.DataFrame] | None = None,
) -> pl.DataFrame:
    """One year's response for ``breakdown`` (one file: every cause in one
    batch), cross-checked, summary rows dropped. ``summaries``, if given,
    receives the response's ``County Summary`` rows of OASIS's causes (keyed
    by ``breakdown``; decision 9's joint program reads the race x ethnicity
    ones)."""
    (path,) = rt.response_files(BRONZE_DIR, MODULE, year, breakdown, SLUG)
    frame, request = rt.decode_file(
        path, rules, measures.columns, year=year, fill_dims=["Cause"]
    )
    where = path.name
    if request.get("CauseSource") != CAUSE_SOURCE:
        raise ValueError(f"{where}: CauseSource {request.get('CauseSource')}")
    causes = set(frame["Cause"].unique()) - {SELECTED_CAUSES}
    if causes != set(ALL_CAUSES):
        raise ValueError(f"{where}: causes {sorted(causes ^ set(ALL_CAUSES))} differ")
    counts.bronze_rows += frame.height
    counts.files.append((f"{year}/{path.name}", breakdown, frame.height))
    no_county = check_summary_rows(frame, measures, where, checks)
    if breakdown == "none":
        # Georgia minus County Summary per cause: cases placed in no county.
        counts.no_county = dict(no_county.select("Cause", "no_county").iter_rows())
    cells = frame.filter(~pl.col("is_summary")).drop("is_summary")
    check_identities(cells, breakdown, measures.count_col, where, checks)
    counts.summary_rows += frame.height - cells.height
    if summaries is not None:
        summaries[breakdown] = frame.filter(
            (pl.col(rt.GEO) == rt.COUNTY_SUMMARY) & pl.col("Cause").is_in(ALL_CAUSES)
        ).drop("is_summary")
    return cells


# =============================================================================
# 3. Platform rows
# =============================================================================


def race_unknown_rows(
    race_eth: pl.DataFrame, measures: rt.RateMeasures
) -> tuple[pl.DataFrame, int, int]:
    """``race_unknown`` per place and cause (decision 3), count only.

    The rate helper's residual (``all`` minus the seven platform groups),
    given wherever those eight counts are published and NULL where OASIS
    hides one of them, so it never prints a hidden count (Shane's looser
    rule, 2026-10-29). Where OASIS's own unknown-ethnicity and non-Hispanic
    unknown-race cells are both published the residual must equal their sum
    (the two routes agree). Returns the rows, the NULL rows, and the rows
    given though OASIS hides one of those two unknown cells."""
    count = measures.count_col
    needed = [RACE_ALL, RACE_HISPANIC, *NH_RACES, UNKNOWN_ETHNICITY, UNKNOWN_RACE_NH]
    wide = (
        race_eth.with_columns(k=pl.col("Race") + "|" + pl.col("Ethnicity"))
        .filter(pl.col("k").is_in(needed))
        .pivot(on="k", index=[rt.GEO, "Cause"], values=count)
    )
    residual = pl.col(RACE_ALL) - pl.col(RACE_HISPANIC) - pl.sum_horizontal(NH_RACES)
    eight = pl.all_horizontal(
        [pl.col(c).is_not_null() for c in (RACE_ALL, RACE_HISPANIC, *NH_RACES)]
    )
    both = pl.all_horizontal(
        [pl.col(c).is_not_null() for c in (UNKNOWN_ETHNICITY, UNKNOWN_RACE_NH)]
    )
    wide = wide.with_columns(
        _resid=pl.when(eight).then(residual),
        _unknown=pl.col(UNKNOWN_ETHNICITY) + pl.col(UNKNOWN_RACE_NH),
    )
    bad = wide.filter(
        eight
        & ((both & (pl.col("_resid") != pl.col("_unknown"))) | (pl.col("_resid") < 0))
    )
    if bad.height:
        raise ValueError(f"race_unknown: the two routes differ: {bad.head(5)}")
    null_rows = wide.filter(~eight).height
    beside_hidden = wide.filter(eight & ~both).height
    out = wide.select(
        rt.GEO,
        "Cause",
        pl.lit(rt.RACE_UNKNOWN).alias("demographic"),
        pl.col("_resid").alias(count),
        *[pl.lit(None, dtype=pl.Float64).alias(c) for c in measures.rate_cols],
        *[
            pl.lit(None, dtype=pl.Int64).alias(c + rt.CODE)
            for c in measures.columns.values()
        ],
    )
    return out, null_rows, beside_hidden


# Decision 9: the race x ethnicity table as an integer program. Variables are
# the 32 cells (TABLE_CELLS order); the identities are equalities.
def _identity_matrix() -> np.ndarray:
    index = {c: i for i, c in enumerate(TABLE_CELLS)}
    rows = []
    sums = [
        (f"{r}|{ETHNICITIES[0]}", [f"{r}|{e}" for e in ETHNICITIES[1:]])
        for r in RACE_ROWS
    ] + [
        (f"{RACE_ROWS[0]}|{e}", [f"{r}|{e}" for r in RACE_ROWS[1:]])
        for e in ETHNICITIES
    ]
    for total, parts in sums:
        row = np.zeros(len(TABLE_CELLS))
        row[index[total]] = 1.0
        for p in parts:
            row[index[p]] = -1.0
        rows.append(row)
    return np.array(rows)


def _cell_vector(*cells: str) -> np.ndarray:
    out = np.zeros(len(TABLE_CELLS))
    for c in cells:
        out[TABLE_CELLS.index(c)] += 1.0
    return out


_IDENTITIES = _identity_matrix()
_IDENTITY_CONSTRAINT = LinearConstraint(_IDENTITIES, 0.0, 0.0)
# race_unknown = all - hispanic - the six non-Hispanic races = OASIS's
# unknown-ethnicity cell + its non-Hispanic unknown-race cell (the identities).
_R = _cell_vector(UNKNOWN_ETHNICITY, UNKNOWN_RACE_NH)
_A = _cell_vector(RACE_ALL)
_INF = float("inf")


def _cell_box(value: float | None, code: int | None) -> tuple[float, float]:
    """A count cell's range: published, its value; ``-7`` 1-4 (a county's
    1-4 cases); ``-6`` at least 1 (a case in a group under 100 residents or
    births). Any other code stops the run (none occurs in this module)."""
    if value is not None:
        return float(value), float(value)
    if code == -7:
        return 1.0, 4.0
    if code == -6:
        return 1.0, _INF
    raise ValueError(f"unexpected OASIS count code {code} in a race x ethnicity cell")


def _milp_min(
    objective: np.ndarray,
    constraint: LinearConstraint,
    lo: np.ndarray,
    hi: np.ndarray,
    where: str,
):
    """The smallest ``objective · x`` over whole-number ``x`` within ``[lo,
    hi]`` that meet ``constraint`` (OASIS's identities); None where it is
    unbounded below. Cells no filling can fit stop the run."""
    whole = np.ones(len(lo))
    res = milp(
        objective, constraints=constraint, bounds=Bounds(lo, hi), integrality=whole
    )
    if res.status == 0:
        return round(res.fun)
    if res.status in (3, 4):  # unbounded, or "infeasible or unbounded"
        feasible = milp(
            np.zeros(len(lo)),
            constraints=constraint,
            bounds=Bounds(lo, hi),
            integrality=whole,
        )
        if feasible.status == 0:
            return None
    raise ValueError(f"{where}: OASIS's race x ethnicity cells are inconsistent")


def _table_min(objective: np.ndarray, lo: np.ndarray, hi: np.ndarray, where: str):
    """:func:`_milp_min` over one place's race x ethnicity table."""
    return _milp_min(objective, _IDENTITY_CONSTRAINT, lo, hi, where)


def _share_threshold(threshold: float) -> Fraction:
    """``threshold`` as a fraction (0.2 -> 1/5), so "share > threshold" is
    the whole-number test ``den x race_unknown - num x all >= 1``."""
    return Fraction(threshold).limit_denominator(10_000)


def table_bounds(
    values: Sequence[float | None],
    codes: Sequence[int | None],
    threshold: float = rt.UNKNOWN_RACE_SHARE_MAX,
    where: str = "",
) -> dict:
    """Decision 9 for one place: the exact range of ``race_unknown`` and
    where its share of ``all`` lies against ``threshold``, over every
    whole-number filling of the hidden cells of OASIS's race x ethnicity
    table (``values`` and ``codes`` in :data:`TABLE_CELLS` order) that meets
    its identities.

    Returns ``all_count`` (published ``all``, else None), ``r_lo``/``r_hi``
    (``race_unknown``'s range), ``share_lo``/``share_hi`` (where ``all`` is
    published and above 0; else None), and ``status``: ``no_cases``
    (``all`` published 0: no share), ``over`` (every filling's share is above
    ``threshold``), ``within`` (every filling's is at most ``threshold``) or
    ``straddles``. Where OASIS hides ``all`` the status still holds over every
    filling (``all`` in its own box), and ``share_lo``/``share_hi`` are None.
    The constraint matrix is a pair of laminar families (row sums, column
    sums), so it is totally unimodular and the integer program's optimum is
    the linear program's; ``milp`` is used either way.
    """
    boxes = [_cell_box(v, c) for v, c in zip(values, codes, strict=True)]
    lo = np.array([b[0] for b in boxes])
    hi = np.array([b[1] for b in boxes])
    frac = _share_threshold(threshold)
    # k = den x race_unknown - num x all: the share is above threshold iff
    # k >= 1 (whole numbers), at most threshold iff k <= 0.
    k_vec = frac.denominator * _R - frac.numerator * _A
    a_published = values[TABLE_CELLS.index(RACE_ALL)] is not None
    if np.all(lo == hi):
        if np.any(_IDENTITIES @ lo != 0):
            raise ValueError(f"{where}: OASIS's race x ethnicity identities fail")
        r_lo = r_hi = round(float(_R @ lo))
        k_lo = k_hi = round(float(k_vec @ lo))
    else:
        r_lo = _table_min(_R, lo, hi, where)
        neg = _table_min(-_R, lo, hi, where)
        r_hi = None if neg is None else -neg
        if a_published:
            a = float(lo[TABLE_CELLS.index(RACE_ALL)])
            k_lo = frac.denominator * r_lo - frac.numerator * a
            k_hi = (
                None if r_hi is None else frac.denominator * r_hi - frac.numerator * a
            )
        else:
            k_lo = _table_min(k_vec, lo, hi, where)
            neg = _table_min(-k_vec, lo, hi, where)
            k_hi = None if neg is None else -neg
    all_count = float(lo[TABLE_CELLS.index(RACE_ALL)]) if a_published else None
    if all_count == 0:
        status = "no_cases"
    elif k_lo is not None and k_lo >= 1:
        status = "over"
    elif k_hi is not None and k_hi <= 0:
        status = "within"
    else:
        status = "straddles"
    share = all_count is not None and all_count > 0
    return {
        "all_count": all_count,
        "r_lo": r_lo,
        "r_hi": r_hi,
        "share_lo": r_lo / all_count if share else None,
        "share_hi": r_hi / all_count if share and r_hi is not None else None,
        "status": status,
    }


def check_parts_identity(
    race_eth: pl.DataFrame,
    count_col: str,
    cause: str,
    parts: Sequence[str],
    exact: bool,
    where: str = "",
) -> int:
    """Decision 9's infection identity, proved on OASIS's published cells:
    each race x ethnicity cell of ``cause`` equals the sum of that cell over
    ``parts`` (``exact``) or is at least that sum, wherever all of them are
    published; stops the run otherwise. Returns the cells compared."""
    rows = race_eth.filter(pl.col("Cause").is_in([cause, *parts])).with_columns(
        k=pl.col("Race") + "|" + pl.col("Ethnicity")
    )
    wide = rows.filter(pl.col("k").is_in(TABLE_CELLS)).pivot(
        on="Cause", index=[rt.GEO, "k"], values=count_col
    )
    missing = [c for c in (cause, *parts) if c not in wide.columns]
    if missing:
        raise ValueError(f"{where}: causes {missing} missing")
    published = wide.drop_nulls([cause, *parts])
    total, summed = pl.col(cause), pl.sum_horizontal(list(parts))
    bad = published.filter((total != summed) if exact else (total < summed))
    if bad.height:
        rule = "equal to" if exact else "at least"
        raise ValueError(
            f"{where}: {cause} is not {rule} the sum of its parts on "
            f"{bad.height} cells: {bad.head(5)}"
        )
    return published.height


@dataclass(frozen=True)
class JointProgram:
    """Decision 9's joint program for one year (second fix round of
    2026-10-30): OASIS's race x ethnicity tables of ``tables`` (the cause
    first, then its parts) for every place of ``places``, each cell in its
    box (:func:`_cell_box`), tied by every identity the run proves on
    published cells: each table's 12 row and column identities; per place
    and cell, the cause = the sum of its parts (``parts_exact``) or at least
    it; and, where ``County Summary`` is a place, per table and cell, County
    Summary = the counties' sum and Georgia >= County Summary (Georgia also
    counts cases placed in no county). Variables are ordered place, table,
    cell."""

    places: tuple[str, ...]
    tables: tuple[str, ...]
    lo: np.ndarray
    hi: np.ndarray
    constraint: LinearConstraint
    where: str

    def var(self, place: str, table: int, cell: str) -> int:
        p = self.places.index(place)
        return (p * len(self.tables) + table) * len(TABLE_CELLS) + TABLE_CELLS.index(
            cell
        )

    def k_range(
        self, place: str, threshold: float
    ) -> tuple[int | None, int | None, float | None]:
        """``den x race_unknown - num x all`` of ``place``'s cause table
        (:func:`table_bounds`' test of the share against ``threshold``):
        its smallest and largest value over every whole-number filling of
        the year's hidden cells (None where unbounded), and ``all`` where
        published (else None)."""
        frac = _share_threshold(threshold)
        obj = np.zeros(len(self.lo))
        obj[self.var(place, 0, UNKNOWN_ETHNICITY)] += frac.denominator
        obj[self.var(place, 0, UNKNOWN_RACE_NH)] += frac.denominator
        obj[self.var(place, 0, RACE_ALL)] -= frac.numerator
        where = f"{self.where} {place}"
        k_lo = _milp_min(obj, self.constraint, self.lo, self.hi, where)
        neg = _milp_min(-obj, self.constraint, self.lo, self.hi, where)
        a = self.var(place, 0, RACE_ALL)
        all_count = float(self.lo[a]) if self.lo[a] == self.hi[a] else None
        return k_lo, None if neg is None else -neg, all_count


def joint_program(
    race_eth: pl.DataFrame,
    count_col: str,
    cause: str,
    places: Sequence[str],
    *,
    parts: Sequence[str] = (),
    parts_exact: bool = False,
    summary: pl.DataFrame | None = None,
    counties: Collection[str] = (),
    where: str = "",
) -> JointProgram:
    """Build :class:`JointProgram` from one year's race x ethnicity cells
    (``race_eth`` as :func:`read_breakdown` returns it, every cause, plus
    ``summary``, its ``County Summary`` rows, when that is among
    ``places``); ``counties`` are the counties County Summary adds up (every
    one must be in ``places``; the topics pass all 159 from
    ``rt.county_fips_map``). Every cell of every place and table must be
    present exactly once."""
    tables = (cause, *parts)
    has_summary = rt.COUNTY_SUMMARY in places
    if has_summary:
        if summary is None or rt.STATE not in places:
            raise ValueError(f"{where}: County Summary needs its rows and Georgia")
        if not counties or not set(counties) <= set(places):
            raise ValueError(f"{where}: County Summary needs its counties")
    frames = [race_eth] + ([summary] if has_summary else [])
    cols = [rt.GEO, "Cause", "Race", "Ethnicity", count_col, count_col + rt.CODE]
    cells = (
        pl.concat([f.select(cols) for f in frames])
        .with_columns(k=pl.col("Race") + "|" + pl.col("Ethnicity"))
        .filter(
            pl.col(rt.GEO).is_in(list(places))
            & pl.col("Cause").is_in(list(tables))
            & pl.col("k").is_in(TABLE_CELLS)
        )
    )
    n_cells, n_tables = len(TABLE_CELLS), len(tables)
    n = len(places) * n_tables * n_cells
    index = cells.select(
        (
            (
                pl.col(rt.GEO).replace_strict(
                    {p: i for i, p in enumerate(places)}, return_dtype=pl.Int64
                )
                * n_tables
                + pl.col("Cause").replace_strict(
                    {t: i for i, t in enumerate(tables)}, return_dtype=pl.Int64
                )
            )
            * n_cells
            + pl.col("k").replace_strict(
                {c: i for i, c in enumerate(TABLE_CELLS)}, return_dtype=pl.Int64
            )
        ).alias("i"),
        count_col,
        count_col + rt.CODE,
    )
    if index.height != n or index["i"].n_unique() != n:
        raise ValueError(f"{where}: {index.height} cells for a {n}-cell program")
    lo, hi = np.empty(n), np.empty(n)
    for i, value, code in index.iter_rows():
        lo[i], hi[i] = _cell_box(value, code)
    # Each table's 12 identities.
    blocks = [sparse.kron(sparse.identity(len(places) * n_tables), _IDENTITIES)]
    lb = [np.zeros(blocks[0].shape[0])]
    ub = [np.zeros(blocks[0].shape[0])]
    if parts:
        # Per place and cell: the cause minus its parts, 0 (or >= 0).
        unit = sparse.identity(n_cells)
        link = sparse.hstack([unit] + [-unit] * len(parts))
        block = sparse.kron(sparse.identity(len(places)), link)
        blocks.append(block)
        lb.append(np.zeros(block.shape[0]))
        top = 0.0 if parts_exact else _INF
        ub.append(np.full(block.shape[0], top))
    if has_summary:
        # Per table and cell: County Summary minus the counties, 0; Georgia
        # minus County Summary, >= 0.
        rows, colidx, data = [], [], []

        def var(place: str, t: int, c: int) -> int:
            return (places.index(place) * n_tables + t) * n_cells + c

        r = 0
        for t in range(n_tables):
            for c in range(n_cells):
                rows += [r] * (1 + len(counties))
                colidx += [var(rt.COUNTY_SUMMARY, t, c)]
                colidx += [var(q, t, c) for q in counties]
                data += [1.0] + [-1.0] * len(counties)
                rows += [r + 1, r + 1]
                colidx += [var(rt.STATE, t, c), var(rt.COUNTY_SUMMARY, t, c)]
                data += [1.0, -1.0]
                r += 2
        blocks.append(sparse.coo_matrix((data, (rows, colidx)), shape=(r, n)))
        lb.append(np.zeros(r))
        ub.append(np.tile([0.0, _INF], r // 2))
    constraint = LinearConstraint(
        sparse.vstack(blocks).tocsr(), np.concatenate(lb), np.concatenate(ub)
    )
    return JointProgram(tuple(places), tables, lo, hi, constraint, where)


def _settle_jointly(
    out: list[dict],
    straddling: Sequence[str],
    race_eth: pl.DataFrame,
    count_col: str,
    cause: str,
    threshold: float,
    *,
    parts: Sequence[str],
    parts_exact: bool,
    summary: pl.DataFrame | None,
    counties: Collection[str],
) -> None:
    """:func:`unknown_share_bounds`' second step, in place on ``out``: each
    straddling place bounded again on the year's :class:`JointProgram` (one
    program for Georgia, the counties and County Summary when ``summary`` is
    given; else one per place)."""
    kw = {"parts": parts, "parts_exact": parts_exact, "counties": sorted(counties)}
    where = f"joint bounds {cause}"
    if summary is not None:
        places = (rt.STATE, *sorted(counties), rt.COUNTY_SUMMARY)
        year_program = joint_program(
            race_eth, count_col, cause, places, summary=summary, where=where, **kw
        )
        programs = {p: year_program for p in straddling if p in places}
    else:
        programs = {
            p: joint_program(race_eth, count_col, cause, (p,), where=where, **kw)
            for p in straddling
        }
    frac = _share_threshold(threshold)
    for row in out:
        program = programs.get(row[rt.GEO])
        if program is None:
            continue
        k_lo, k_hi, a = program.k_range(row[rt.GEO], threshold)
        if a != row["all_count"]:
            raise ValueError(f"{where} {row[rt.GEO]}: all {a} vs {row['all_count']}")
        r_lo = r_hi = None
        if a is not None:
            # k = den x race_unknown - num x all, with all fixed.
            r_lo = (k_lo + frac.numerator * a) / frac.denominator
            if k_hi is not None:
                r_hi = (k_hi + frac.numerator * a) / frac.denominator
            own_hi = row["r_hi"]
            if r_lo < row["r_lo"] or (
                own_hi is not None and (r_hi is None or r_hi > own_hi)
            ):
                raise ValueError(
                    f"{where} {row[rt.GEO]}: joint range {r_lo}-{r_hi} wider than "
                    f"the table's {row['r_lo']}-{own_hi}"
                )
        if k_lo is not None and k_lo >= 1:
            status = "over"
        elif k_hi is not None and k_hi <= 0:
            status = "within"
        else:
            status = "straddles"
        share = a is not None and a > 0
        row.update(
            r_lo=r_lo,
            r_hi=r_hi,
            share_lo=r_lo / a if share else None,
            share_hi=r_hi / a if share and r_hi is not None else None,
            status=status,
            bound="joint",
        )


def unknown_share_bounds(
    race_eth: pl.DataFrame,
    count_col: str,
    cause: str,
    threshold: float = rt.UNKNOWN_RACE_SHARE_MAX,
    *,
    parts: Sequence[str] = (),
    parts_exact: bool = False,
    summary: pl.DataFrame | None = None,
    counties: Collection[str] = (),
) -> pl.DataFrame:
    """Each place's unknown share of ``cause`` (decision 9): ``race_unknown``
    ÷ ``all``, from OASIS's whole race x ethnicity table of the place
    (:func:`table_bounds`, one place at a time), then, for the places that
    range leaves straddling ``threshold``, from the year's
    :class:`JointProgram` when ``parts`` or ``summary`` is given (``parts``:
    the causes whose cells add up to ``cause``'s, ``parts_exact`` or at
    most; ``summary``: the race x ethnicity County Summary rows, with
    ``counties`` the 159 county names, so one program ties Georgia, the
    counties and County Summary together).

    Where the eight counts ``race_unknown`` subtracts are published the range
    is the published residual's share (checked). ``race_eth`` is one year's
    race x ethnicity response as :func:`read_breakdown` returns it (summary
    rows dropped), every cell of :data:`TABLE_CELLS` present for every
    place. Returns ``Geography``, ``all_count`` (NULL where OASIS hides it),
    ``share_lo``, ``share_hi`` (NULL where ``all`` is hidden or 0),
    ``status`` (``no_cases``, ``over``, ``within``, ``straddles``; see
    :func:`table_bounds`) and ``bound`` (``table``, or ``joint`` where the
    joint program gave the range; it never widens the table's, checked).
    """
    rows = race_eth.filter(pl.col("Cause") == cause).with_columns(
        k=pl.col("Race") + "|" + pl.col("Ethnicity")
    )
    values = rows.pivot(on="k", index=rt.GEO, values=count_col)
    codes = rows.pivot(on="k", index=rt.GEO, values=count_col + rt.CODE)
    missing = [c for c in TABLE_CELLS if c not in values.columns]
    if missing:
        raise ValueError(f"unknown_share_bounds {cause}: cells {missing} missing")
    wide = values.select(rt.GEO, *TABLE_CELLS).join(
        codes.select(rt.GEO, *TABLE_CELLS).rename(
            {c: c + "#code" for c in TABLE_CELLS}
        ),
        on=rt.GEO,
        how="inner",
    )
    if wide.height != values.height:
        raise ValueError(f"unknown_share_bounds {cause}: code rows missing")
    eight = (RACE_ALL, RACE_HISPANIC, *NH_RACES)
    out = []
    for row in wide.iter_rows(named=True):
        where = f"unknown_share_bounds {cause} {row[rt.GEO]}"
        b = table_bounds(
            [row[c] for c in TABLE_CELLS],
            [row[c + "#code"] for c in TABLE_CELLS],
            threshold,
            where,
        )
        if all(row[c] is not None for c in eight):
            resid = row[RACE_ALL] - row[RACE_HISPANIC] - sum(row[c] for c in NH_RACES)
            if b["r_lo"] != resid or b["r_hi"] != resid:
                raise ValueError(
                    f"{where}: bounds {b} differ from the residual {resid}"
                )
        out.append({rt.GEO: row[rt.GEO], **b, "bound": "table"})
    straddling = [r[rt.GEO] for r in out if r["status"] == "straddles"]
    if straddling and (parts or summary is not None):
        _settle_jointly(
            out,
            straddling,
            race_eth,
            count_col,
            cause,
            threshold,
            parts=parts,
            parts_exact=parts_exact,
            summary=summary,
            counties=counties,
        )
    schema = {
        rt.GEO: pl.Utf8,
        "all_count": pl.Float64,
        "share_lo": pl.Float64,
        "share_hi": pl.Float64,
        "status": pl.Utf8,
        "bound": pl.Utf8,
    }
    return pl.DataFrame(
        [{k: r[k] for k in schema} for r in out], schema=schema, orient="row"
    )


SHARE_STATUSES = ("no_cases", "over", "within", "straddles")


def unknown_share_outcomes(bounds: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    """The place-years to mask (``status`` ``over``: the unknown share is
    surely above the threshold) from :func:`unknown_share_bounds` rows (with
    ``year`` and ``county_fips``), and the place-years by outcome: ``exact``
    (``race_unknown`` known, a single share), ``masked``, ``kept`` (surely
    at most the threshold), ``undetermined`` (the range straddles it: left
    unmasked), ``no_cases`` (``all`` 0: no share), ``total_hidden`` (the
    same three outcomes where OASIS hides ``all``) and ``joint`` (the same
    three for the place-years the joint program re-bounded: every one the
    place's own table left straddling)."""
    status = pl.col("status")
    hidden = pl.col("all_count").is_null()
    unknown = set(bounds["status"].unique()) - set(SHARE_STATUSES)
    if unknown:
        raise ValueError(f"unknown share statuses {unknown}")
    joint = pl.col("bound") == "joint"
    tally = bounds.select(
        exact=((pl.col("share_lo") == pl.col("share_hi")) & ~hidden).sum(),
        masked=(status == "over").sum(),
        kept=(status == "within").sum(),
        undetermined=(status == "straddles").sum(),
        no_cases=(status == "no_cases").sum(),
        hidden_masked=((status == "over") & hidden).sum(),
        hidden_kept=((status == "within") & hidden).sum(),
        hidden_undetermined=((status == "straddles") & hidden).sum(),
        joint_masked=((status == "over") & joint).sum(),
        joint_kept=((status == "within") & joint).sum(),
        joint_undetermined=((status == "straddles") & joint).sum(),
    ).row(0, named=True)
    out = {
        k: int(v) for k, v in tally.items() if not k.startswith(("hidden_", "joint_"))
    }
    for group in ("total_hidden", "joint"):
        prefix = "hidden_" if group == "total_hidden" else "joint_"
        out[group] = {
            k.removeprefix(prefix): int(v)
            for k, v in tally.items()
            if k.startswith(prefix)
        }
    masked = bounds.filter(status == "over").select("year", "county_fips")
    return masked, out


def mask_race_groups(
    frame: pl.DataFrame, place_years: pl.DataFrame, columns: Sequence[str]
) -> tuple[pl.DataFrame, pl.DataFrame, dict[str, dict[int, int]]]:
    """``rt.mask_unknown_race`` on an explicit set of place-years (``year``,
    ``county_fips``): NULL ``columns`` on the seven known race groups' rows
    there. Returns the frame, the place-years matched and the cells NULLed
    per column and year (non-NULL before)."""
    shares = place_years.select(
        "year", "county_fips", pl.lit(1.0).alias("unknown_share")
    )
    masked, over, cells = rt.mask_unknown_race(
        frame, shares, columns=columns, threshold=0.5
    )
    return masked, over.select("year", "county_fips"), cells


def platform_rows(
    none: pl.DataFrame,
    race_eth: pl.DataFrame,
    sex: pl.DataFrame,
    measures: rt.RateMeasures,
    checks: dict[str, int],
    counts: YearCounts,
    where: str,
) -> pl.DataFrame:
    """One year's rows at the platform grain, every cause still an OASIS
    label in ``Cause`` (``Geography`` still a name).

    ``all`` from the ``none`` response; the seven race groups from race x
    ethnicity and ``race_unknown`` (decision 3); ``male`` / ``female`` (the
    Unknown sex rows are counted, decision 4). The race x ethnicity ``All
    Races x All Ethnicities`` and sex ``All Sexes`` rows must equal ``none``
    (values and codes)."""
    values = list(measures.columns.values())
    cols = [rt.GEO, "Cause", "demographic", *values, *(c + rt.CODE for c in values)]
    base = none.with_columns(pl.lit("all").alias("demographic")).select(cols)
    races = rt.race_eth_rows(race_eth).select(cols)
    sexes = rt.sex_rows(sex).select(cols)
    counts.unused_race_eth_rows += race_eth.height - races.height
    counts.unknown_sex_rows += sex.filter(pl.col("Sex") == "Unknown").height
    duplicates = (("race_eth_all_equals_none", races), ("sex_all_equals_none", sexes))
    for name, rows in duplicates:
        dup = rows.filter(pl.col("demographic") == "all")
        _add(
            checks,
            name,
            _require_same(
                dup.select(cols[:2] + cols[3:]),
                base.select(cols[:2] + cols[3:]),
                [rt.GEO, "Cause"],
                cols[3:],
                f"{where}: {name}",
            ),
        )
        counts.duplicate_total_rows += dup.height
    unknown, counts.race_unknown_null, counts.race_unknown_beside_hidden_unknown = (
        race_unknown_rows(race_eth, measures)
    )
    counts.race_unknown_rows = unknown.height
    return pl.concat(
        [
            base,
            races.filter(pl.col("demographic") != "all"),
            unknown.select(cols),
            sexes.filter(pl.col("demographic") != "all"),
        ],
        how="vertical",
    )


def record_demographic_slice(manifest: TransformManifest) -> None:
    """The effective DEMOGRAPHIC_ALIASES slice (transform-topic 4.3a): the
    race x ethnicity labels, ``Race Unknown`` (the residual) and the sexes."""
    labels = sorted(
        {*rt.RACE_ETH_LABELS.values(), rt.RACE_UNKNOWN_LABEL}
        | {rt.LIST_TOTALS["Sex"][0], *rt.SEX_LABELS}
    )
    slice_ = {lab: DEMOGRAPHIC_ALIASES[lab.upper()] for lab in labels}
    bronze = pl.Series(labels)
    manifest.record_categorical(
        "demographic", slice_, bronze, bronze.replace_strict(slice_)
    )


def keep_causes(
    frame: pl.DataFrame, labels: Mapping[str, str], counts: YearCounts
) -> pl.DataFrame:
    """Only the topic's causes; the decoded rows of the others (another
    topic's) are counted as filtered."""
    keep = frame.filter(pl.col("Cause").is_in(list(labels)))
    counts.other_cause_rows += frame.height - keep.height
    return keep


def map_causes(
    frame: pl.DataFrame,
    labels: Mapping[str, str],
    layout: Layout,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Map the topic's causes (``labels``: OASIS label -> gold code; the
    frames were already cut to them by :func:`keep_causes`) to
    ``layout.category``."""
    if not layout.category:
        return frame.drop("Cause")
    mapped = frame.with_columns(
        pl.col("Cause").replace_strict(dict(labels)).alias(layout.category)
    )
    manifest.record_categorical(
        layout.category, dict(labels), mapped["Cause"], mapped[layout.category]
    )
    return mapped.drop("Cause")


# =============================================================================
# 4. One year, the whole topic
# =============================================================================


class CodeTally:
    """OASIS cell codes on the gold rows, per column: per year (manifest
    ``source_nulls``) and in total (``code_totals``, worded into each
    column's ``null_meaning``); counts included (they are coded here)."""

    def __init__(self, columns: Sequence[str]) -> None:
        self.columns = list(columns)
        self.by_year: dict[str, dict[str, dict[str, int]]] = {c: {} for c in columns}
        self.totals: dict[str, Counter] = {c: Counter() for c in columns}
        self.crude_rows = 0

    def add(self, frame: pl.DataFrame) -> None:
        for col, per_year in rt.code_counts_by_year(frame, self.columns).items():
            self.by_year[col].update(per_year)
        for col, codes in rt.code_counts(frame, self.columns).items():
            self.totals[col].update(codes)

    def record(self, manifest: TransformManifest) -> dict[str, dict[str, int]]:
        manifest.add_note("source_nulls", self.by_year)
        manifest.add_note("crude_rate_reproduced_rows", self.crude_rows)
        codes = {
            col: {k: int(v) for k, v in sorted(c.items(), key=lambda kv: int(kv[0]))}
            for col, c in self.totals.items()
        }
        manifest.add_note("code_totals", codes)
        return codes


def check_crude_rate(frame: pl.DataFrame, layout: Layout) -> int:
    """``_rate_topic.check_crude_rate`` on ``layout.denominator`` (decision
    7): count / denominator x per reproduces every published crude rate of
    the groups that have a denominator; the ``no_denominator`` groups must
    have none (their rates, if any, are the topic's to prove). Returns the
    rates checked."""
    without = pl.col("demographic").is_in(list(layout.no_denominator))
    stray = frame.filter(without & pl.col(layout.denominator).is_not_null())
    if stray.height:
        raise ValueError(f"{layout.denominator} on a no-denominator group: {stray}")
    rows = frame.filter(~without)
    if layout.denominator != rt.POPULATION_COL:
        rows = rows.rename({layout.denominator: rt.POPULATION_COL})
    return rt.check_crude_rate(rows, layout.measures)


def check_no_adjusted_rate(frame: pl.DataFrame, layout: Layout, seen: Counter) -> None:
    """Decision 7, ``adjusted=False``: stop unless OASIS publishes no
    age-adjusted rate on these rows (each is coded, or 0 on a row with no
    cases: OASIS's zero display); tallies what it shows in ``seen``."""
    m = layout.measures
    adj, code = pl.col(m.adjusted_col), pl.col(m.adjusted_col + rt.CODE)
    shown = frame.filter(adj.is_not_null() & ~((adj == 0) & (pl.col(m.count_col) == 0)))
    if shown.height:
        raise ValueError(f"{m.adjusted_col}: OASIS publishes it here: {shown.head()}")
    kinds = frame.select(
        pl.when(code.is_not_null())
        .then(code.cast(pl.Utf8))
        .when(adj.is_not_null())
        .then(pl.lit("0 (no cases)"))
        .otherwise(pl.lit("none (our residual)"))
        .alias("k")
    )["k"]
    seen.update(kinds.to_list())


def mask_no_denominator(
    frame: pl.DataFrame, layout: Layout, where: str
) -> tuple[pl.DataFrame, dict[str, int], int]:
    """The rate helper's no-population mask (its decision 7) on
    ``layout.denominator``: rates NULL where it is 0. Returns the frame, the
    gold rate cells NULLed per column and the rows with events and none."""
    renamed = layout.denominator != rt.POPULATION_COL
    if renamed:
        frame = frame.rename({layout.denominator: rt.POPULATION_COL})
    frame, masked, with_events = rt.mask_no_population_rates(
        frame, layout.measures, where
    )
    if renamed:
        frame = frame.rename({rt.POPULATION_COL: layout.denominator})
    return frame, {c: masked[c] for c in layout.rate_columns}, with_events


def record_no_denominator_mask(
    manifest: TransformManifest, layout: Layout, year: int, counts: YearCounts
) -> None:
    """``_rate_topic.record_no_population_mask`` with the layout's reason."""
    if layout.no_denominator_reason == rt.NO_POPULATION_REASON:
        rt.record_no_population_mask(manifest, year, counts)
        return
    for col, n in counts.no_population_masked.items():
        manifest.record_masked(col, n, layout.no_denominator_reason, years=[year])
    if counts.no_population_with_events:
        manifest.notes.setdefault(rt.NO_POPULATION_EVENTS_NOTE, {})[str(year)] = (
            counts.no_population_with_events
        )


def finish_year(frame: pl.DataFrame, layout: Layout, tally: CodeTally) -> pl.DataFrame:
    """One year's rows (with ``year`` and geography) as gold.

    Counts are whole wherever published; every published crude rate has a
    published count and equals count / denominator x per
    (:func:`check_crude_rate`). Codes are tallied and dropped, then
    the gold layout, the collision guard, the dedup and geography nulling.
    Every key includes ``year``, so per-year guard and dedup are the full
    checks. Dedup tie-break: a no-op by construction (each key is built
    once); were a key ever repeated, the row with the larger (published)
    count would be kept.
    """
    m = layout.measures
    count = m.count_col
    fraction = frame.filter(
        pl.col(count).is_not_null() & (pl.col(count) != pl.col(count).round(0))
    )
    if fraction.height:
        raise ValueError(f"non-integer {count}: {fraction.head()}")
    orphan = frame.filter(pl.col(m.crude_col).is_not_null() & pl.col(count).is_null())
    if orphan.height:
        raise ValueError(f"published crude rate with a hidden count: {orphan.head()}")
    tally.add(frame)
    tally.crude_rows += check_crude_rate(frame, layout)
    frame = frame.drop([c + rt.CODE for c in m.columns.values()]).with_columns(
        pl.col(count).cast(pl.Int64)
    )
    columns = layout.standard_columns
    (frame,) = harmonize_columns([frame.select(columns)], columns, layout.target_types)
    assert_no_natural_key_collisions(
        frame, natural_keys=layout.natural_keys, metric_cols=layout.metric_columns
    )
    frame = deduplicate_by_levels(frame, layout.dedup_keys, sort_col=count)
    return null_aggregate_geography(
        frame,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def record_year(
    manifest: TransformManifest,
    measures: rt.RateMeasures,
    year: int,
    counts: YearCounts,
    skipped: int,
    denominator_label: str = "population",
) -> None:
    """Row accounting: decoded rows in, every row not carried to gold named."""
    manifest.record_bronze(year, counts.bronze_rows)
    for name, breakdown, rows in counts.files:
        manifest.record_file(Path(name), year, breakdown, rows, list(measures.columns))
    for n, reason in (
        (counts.summary_rows, "oasis_summary_rows_cross_check_only"),
        (
            counts.unused_race_eth_rows,
            "oasis_race_eth_cells_not_a_platform_group (race-only groups "
            "including Hispanic people, ethnicity-only and unknown cells; the "
            "unknown cells make up race_unknown)",
        ),
        (
            counts.duplicate_total_rows,
            "race_eth_and_sex_all_rows_duplicate_the_none_request (cross-checked)",
        ),
        (
            counts.unknown_sex_rows,
            "oasis_unknown_sex_rows (no platform demographic; those cases are in "
            "all only)",
        ),
        (counts.other_cause_rows, "causes_kept_by_another_topic"),
        (skipped, "not_georgia_or_a_county"),
    ):
        manifest.record_filtered(year, n, reason)
    manifest.notes.setdefault("derived_rows", {})[str(year)] = {
        rt.RACE_UNKNOWN: counts.race_unknown_rows,
        "race_unknown_null": counts.race_unknown_null,
        "race_unknown_beside_hidden_unknown_cells": (
            counts.race_unknown_beside_hidden_unknown
        ),
        f"{denominator_label}_rows_read": counts.population_rows,
    }
    manifest.notes.setdefault("cases_in_no_county", {})[str(year)] = counts.no_county


def build_gold(
    years: Sequence[int],
    layout: Layout,
    labels: Mapping[str, str],
    manifest: TransformManifest,
    population: Callable[[int, dict], tuple[pl.DataFrame, int]] = rt.read_population,
    on_year: Callable[[int, Mapping[str, pl.DataFrame]], None] | None = None,
    drop: Callable[[int, pl.DataFrame], pl.DataFrame] | None = None,
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """Every year read, checked and finished before the next is read.

    Per year: the three responses (:func:`read_breakdown`; ``on_year``, if
    given, sees them with every cause, before :func:`keep_causes`, plus the
    race x ethnicity ``County Summary`` rows under
    :data:`COUNTY_SUMMARY_RACE_ETH`), the
    platform rows (:func:`platform_rows`), the topic's causes
    (:func:`map_causes`), ``drop`` (decision 8, if given: the year and the
    rows, returning the rows kept; :func:`apply_drops`), the denominator
    (``population``: OASIS's
    population module by default, joined on place and group, returning
    ``layout.denominator``; the ``no_denominator`` groups have none), the
    no-denominator mask (decision 7), geography, then :func:`finish_year`.
    Writes the notes ``summary_row_checks`` and the code tallies (and,
    without an age-adjusted rate, ``age_adjusted_rate_not_published``);
    returns the gold frame and the code totals per gold measure column.
    """
    m = layout.measures
    rules = rt.page_rules(BRONZE_DIR, MODULE)
    fips = rt.county_fips_map(BRONZE_DIR)
    checks: dict[str, int] = {}
    tally = CodeTally(layout.measure_columns)
    adjusted_seen: Counter = Counter()
    record_demographic_slice(manifest)
    parts = []
    for year in years:
        counts = YearCounts()
        where = f"{MODULE} {year}"
        summaries: dict[str, pl.DataFrame] = {}
        read = {
            bd: read_breakdown(year, bd, m, rules, checks, counts, summaries)
            for bd in rt.BREAKDOWNS
        }
        if on_year is not None:
            on_year(year, {**read, COUNTY_SUMMARY_RACE_ETH: summaries["race-eth"]})
        del summaries
        frames = {bd: keep_causes(f, labels, counts) for bd, f in read.items()}
        del read
        frame = platform_rows(
            frames["none"], frames["race-eth"], frames["sex"], m, checks, counts, where
        )
        del frames
        frame = map_causes(frame, labels, layout, manifest)
        if drop is not None:
            frame = drop(year, frame)
        if not layout.adjusted:
            check_no_adjusted_rate(frame, layout, adjusted_seen)
        pop, counts.population_rows = population(year, checks)
        frame = frame.join(pop, on=[rt.GEO, "demographic"], how="left")
        unmatched = frame.filter(
            pl.col(layout.denominator).is_null()
            & ~pl.col("demographic").is_in(list(layout.no_denominator))
        )
        if unmatched.height:
            raise ValueError(f"{year}: no {layout.denominator} for {unmatched.head(5)}")
        frame, counts.no_population_masked, counts.no_population_with_events = (
            mask_no_denominator(frame, layout, where)
        )
        record_no_denominator_mask(manifest, layout, year, counts)
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        record_year(manifest, m, year, counts, skipped, layout.denominator_label)
        part = finish_year(frame, layout, tally)
        logger.info(f"{year}: {part.height:,} rows ({counts.bronze_rows:,} decoded)")
        parts.append(part)
        del frame, part
        gc.collect()
    manifest.add_note("summary_row_checks", checks)
    if not layout.adjusted:
        manifest.add_note(
            "age_adjusted_rate_not_published",
            {
                "measure": m.adjusted,
                "rows_by_oasis_code": dict(sorted(adjusted_seen.items())),
            },
        )
    codes = tally.record(manifest)
    return pl.concat(parts, how="vertical", rechunk=False), codes


def export_by_year(
    gold: pl.DataFrame, gold_dir: Path, layout: Layout, years: Sequence[int]
) -> None:
    """``export_to_parquet`` one year at a time (a year's sort, not the
    whole frame's)."""
    for year in years:
        export_to_parquet(
            gold.filter(pl.col("year") == year),
            gold_dir,
            layout.standard_columns,
            detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
        )


# =============================================================================
# 5. Race groups not recorded (decision 5)
# =============================================================================


def sti_total_by_race(
    frames: Mapping[str, pl.DataFrame], measures: rt.RateMeasures
) -> dict[str, int | None]:
    """Georgia's STI total (:data:`STI_TOTAL`) per platform race group from
    one year's responses as :func:`build_gold` reads them (its ``on_year``
    hook): decision 5's evidence for a topic that keeps no STI cause."""
    count = measures.count_col
    rows = rt.race_eth_rows(
        frames["race-eth"].filter(
            (pl.col(rt.GEO) == rt.STATE) & (pl.col("Cause") == STI_TOTAL)
        )
    )
    return dict(rows.select("demographic", count).iter_rows())


def check_unrecorded_evidence(
    totals: Mapping[int, Mapping[str, int | None]],
) -> dict[str, list[int]]:
    """Stop unless the race-group years whose Georgia STI total is 0 (from
    :func:`sti_total_by_race`, per year) are exactly :data:`UNRECORDED`;
    returns them, per group."""
    found: dict[str, list[int]] = {}
    for year in sorted(totals):
        for demo in rt.KNOWN_RACE_GROUPS:
            n = totals[year].get(demo)
            if n is None:
                raise ValueError(f"{year} {demo}: Georgia's STI total is hidden")
            if n == 0:
                found.setdefault(demo, []).append(year)
    if found != {k: list(v) for k, v in UNRECORDED.items()}:
        raise ValueError(
            f"race groups with no STI case statewide: {found}, pinned "
            f"{UNRECORDED}: update UNRECORDED and the prose."
        )
    return found


def apply_drops(
    frame: pl.DataFrame,
    year: int,
    drops: Sequence[RowDrop],
    count_col: str,
    manifest: TransformManifest,
    tally: dict[str, int] | None = None,
) -> pl.DataFrame:
    """Decision 8: drop each :class:`RowDrop`'s rows of ``year`` from one
    year's platform rows, after proving every count is 0 (``race_unknown``
    may be NULL by its own rule, decision 3); each drop is recorded as
    filtered rows with its reason, and counted in ``tally`` (reason ->
    rows) when given."""
    for d in drops:
        if year not in d.years:
            continue
        hit = pl.col(d.column) == d.value
        rows = frame.filter(hit)
        bad = rows.filter(
            (pl.col(count_col) != 0)
            | (pl.col(count_col).is_null() & (pl.col("demographic") != rt.RACE_UNKNOWN))
        )
        if not rows.height or bad.height:
            raise ValueError(
                f"{d.column}={d.value} {year}: {rows.height} rows, counts not all 0 "
                f"on {bad.height}: {bad.head(5)}; re-pin the drop"
            )
        frame = frame.filter(~hit)
        manifest.record_filtered(year, rows.height, d.reason)
        if tally is not None:
            tally[d.reason] = tally.get(d.reason, 0) + rows.height
    return frame


def check_no_other_statewide_zero(
    gold: pl.DataFrame, layout: Layout, total_value: str = "all"
) -> None:
    """Decision 5's other half, for a topic whose statewide zeros prove it
    (STI): after the drops, no race group has a year whose Georgia count
    (``total_value`` of the category) is 0, so :data:`UNRECORDED` is every
    unrecorded group-year. Run before the race mask (decision 3)."""
    count = layout.measures.count_col
    cat = layout.category
    zero = gold.filter(
        pl.col("county_fips").is_null()
        & pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)
        & ((pl.col(cat) == total_value) if cat else pl.lit(True))
        & (pl.col(count) == 0)
    )
    if zero.height:
        raise ValueError(
            "race groups with no STI case statewide outside UNRECORDED: "
            f"{zero.select('demographic', 'year').rows()}; update UNRECORDED"
        )


def masked_count(manifest: TransformManifest, column: str, reason_part: str) -> int:
    """Cells of ``column`` NULLed by masks whose reason contains
    ``reason_part`` (from the manifest's events, for ``null_meaning``)."""
    return sum(
        int(e["count"])
        for e in manifest.masked_values
        if e["column"] == column and reason_part in e["reason"]
    )


STATE_KEY = "Georgia"  # the state row's place in a place-year list


def place_years_sql(place_years: Sequence[Sequence]) -> str:
    """SQL table ``m(y, c)`` listing place-years ((year, county FIPS or None
    for Georgia)) compactly: one row a year, ``c`` the year's places
    separated by spaces (Georgia as :data:`STATE_KEY`). Join it with
    :data:`LISTED_JOIN`."""
    by_year: dict[int, list[str]] = {}
    for year, county in place_years:
        by_year.setdefault(int(year), []).append(county or STATE_KEY)
    if not by_year:
        return "(SELECT NULL::INTEGER AS y, NULL::VARCHAR AS c WHERE FALSE) m"
    rows = ", ".join(
        f"({y}, '{' '.join(sorted(places))}')" for y, places in sorted(by_year.items())
    )
    return f"(VALUES {rows}) m(y, c)"


# The join condition: a row of {object} f matches m where its place is listed
# for its year (m.y NULL otherwise).
LISTED_JOIN = (
    "f.year = m.y AND list_contains(string_split(m.c, ' '), "
    f"COALESCE(f.county_fips, '{STATE_KEY}'))"
)


def race_mask_checks(
    place_years: Sequence[Sequence],
    *,
    listed: str,
    columns: Sequence[str],
    count: str,
    names: tuple[str, str],
    descriptions: tuple[str, str],
    keys: Sequence[str] = (),
    hidden_by_oasis: bool = True,
) -> list[dict]:
    """Decision 3's race mask both ways on gold, the list of place-years in
    the query (the share is measured on OASIS's whole tables, which gold
    does not hold; ``_ypll.race_mask_checks``' pattern):

    1. no known race group's ``columns`` in a masked place-year;
    2. a known race group's ``count`` NULL outside the masked place-years
       only where OASIS hides it, so the same row's (``year``, place,
       ``keys``) race_unknown, which subtracts it, is NULL too
       (``hidden_by_oasis``); without it (births: never hidden), nowhere.

    ``listed`` says what ``place_years`` are: ``masked``, or ``kept`` (every
    other place-year of the table is masked; shorter where most are)."""
    if listed not in ("masked", "kept"):
        raise ValueError(f"listed: {listed}")
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    masked = "m.y IS NOT NULL" if listed == "masked" else "m.y IS NULL"
    join = (
        f"FROM {{object}} f LEFT JOIN {place_years_sql(place_years)} ON {LISTED_JOIN}"
    )
    shown = " OR ".join(f"f.{c} IS NOT NULL" for c in columns)
    race = f"f.demographic IN ({groups})"
    converse = f"{race} AND NOT ({masked}) AND f.{count} IS NULL"
    if hidden_by_oasis:
        same = " ".join(f"AND u.{k} = f.{k}" for k in keys)
        join_u = (
            f" LEFT JOIN {{object}} u ON u.year = f.year AND u.county_fips IS NOT "
            f"DISTINCT FROM f.county_fips {same} AND u.demographic = "
            f"'{rt.RACE_UNKNOWN}'"
        )
        converse_query = (
            f"SELECT COUNT(*) {join}{join_u} WHERE {converse} AND u.{count} IS NOT NULL"
        )
    else:
        converse_query = f"SELECT COUNT(*) {join} WHERE {converse}"
    return [
        {
            "name": names[0],
            "description": descriptions[0],
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) {join} WHERE {masked} AND {race} AND ({shown})",
            "mustBe": 0,
        },
        {
            "name": names[1],
            "description": descriptions[1],
            "dimension": "consistency",
            "query": converse_query,
            "mustBe": 0,
        },
    ]


# =============================================================================
# 6. Pins and shared prose
# =============================================================================


def assert_pins(gold: pl.DataFrame, pins: Sequence[dict], layout: Layout) -> None:
    """``_rate_topic.assert_pins`` with the topic's category column (pins
    name it as the column, e.g. ``{"infection": "chlamydia"}``)."""
    cat = layout.category
    if not cat:
        rt.assert_pins(gold, pins, layout.measures)
        return
    renamed = [{("cause" if k == cat else k): v for k, v in p.items()} for p in pins]
    rt.assert_pins(gold.rename({cat: "cause"}), renamed, layout.measures)


def pin(
    county_fips: str | None, year: int, demographic: str, category: dict, **values
) -> dict:
    """A pin for :func:`assert_pins`; ``category`` is ``{column: value}``."""
    return {
        "county_fips": county_fips,
        "year": year,
        "demographic": demographic,
        **category,
        **values,
    }


def count_null_meaning(
    codes: Mapping[str, int],
    *,
    race_unknown_null: int,
    masks: Sequence[tuple[str, int]] = (),
    reasons: Mapping[int, str] = COUNT_CODE_REASONS,
) -> str:
    """``null_meaning`` of a count column: OASIS's codes present (row counts
    over all years; ``reasons`` words each, :data:`COUNT_CODE_REASONS` by
    default), the race_unknown rule's NULLs, and the topic's masks
    (``(wording, cells)``)."""
    parts = []
    for code in sorted((int(c) for c in codes), reverse=True):
        reason = reasons.get(code)
        if reason is None:
            raise ValueError(f"no wording for OASIS count code {code}")
        parts.append(f"{reason} (code {code}, {codes[str(code)]:,} rows)")
    parts.append(
        "race_unknown wherever OASIS hides a count it subtracts (all, hispanic "
        "or a non-Hispanic race; our rule, so it never reveals a hidden count; "
        f"{race_unknown_null:,} rows)"
    )
    parts.extend(f"{text} (our mask, {n:,} rows)" for text, n in masks if n)
    return "No count: " + "; ".join(parts) + " (row counts are totals over all years)."


CASES_SENTENCE = (
    "Counts are new cases (incidence) reported to DPH, by county of residence: "
    "a person diagnosed twice, or with two infections, counts each time "
    "(OASIS's definitions)."
)
SUPPRESSION_SENTENCE = (
    "OASIS hides a county's count of 1-4 cases (code -7) and, at every level, "
    "the count of a group with fewer than 100 residents in the place that has "
    "a case (-6), with their rates (NULL here); it shows Georgia's own small "
    "counts and withholds every rate on 1-4 cases. The platform adds no "
    "disclosure suppression of its own and computes nothing OASIS's own table "
    "does not already give; its one quality mask, on race groups (below), can "
    "NULL a published count, 0 included."
)
GEOCODING_SENTENCE = (
    "From 2005 OASIS places cases by geocoded address; 2000-2004 use the "
    "county the case report states (OASIS's data issues page), so county "
    "series can shift between 2004 and 2005."
)
GRADY_SENTENCE = (
    "Grady Memorial Hospital began reporting chlamydia and gonorrhea in 2016 "
    "(OASIS), so part of that year's rise is reporting, not infection."
)
UNKNOWN_SEX_SENTENCE = (
    "Cases of unknown sex have no platform group: they count in all only, so "
    "male + female can fall short of all."
)
RACE_SENTENCE = (
    "Race groups follow the platform convention from OASIS's race x ethnicity "
    "cross: hispanic is Hispanic of any race; white, black, asian, "
    "native_american (American Indian or Alaska Native), pacific_islander "
    "(Native Hawaiian or Other Pacific Islander) and multiracial are "
    "non-Hispanic. race_unknown is our calculation, the total minus those "
    "seven (unknown ethnicity, or non-Hispanic of unknown race), so the race "
    "groups add up to all wherever every count is published; it has no "
    "population and so no rate, and it is "
    "NULL wherever OASIS hides a count it subtracts (all, hispanic or a "
    "non-Hispanic race). Where OASIS hides only its own unknown race or "
    "ethnicity cells, race_unknown is still given (its own table gives the "
    "same figure), so in a county it can be 1-4."
)
