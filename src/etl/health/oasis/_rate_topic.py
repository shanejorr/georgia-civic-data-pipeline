"""Shared logic for OASIS rate topics: reading, demographics, residuals, prose.

An OASIS *rate topic* (docs/health-data-sources.md, "Rows with counts but no
rates" -> "Rate topic"; ``src/etl/health/CLAUDE.md`` "OASIS") is one Data
Table Tool module whose headline is a population rate (deaths, overdose and
dementia deaths, hospital discharges, ER visits, overdose visits, dementia
discharges and ER visits), as one gold table per cause grouping:

- rows: Georgia and its 159 counties (Rural / Non-Rural and any other place
  in the geography list are skipped), calendar years from 2000;
- ``demographic``: ``all``; the platform race groups built from OASIS's
  race x ethnicity cross (``hispanic`` of any race; non-Hispanic ``white``,
  ``black``, ``asian``, ``native_american``, ``pacific_islander``,
  ``multiracial``) plus ``race_unknown`` (the total minus the seven groups,
  so they add up; never a rate: there is no population for it); ``male`` and
  ``female``;
- ``cause``: the cause list's categories, its ``all`` total and, for a list
  of mutually exclusive categories that does not cover every event, a
  computed residual (``all_other_causes``);
- metrics: the age-adjusted rate (key metric, no ``metric_component``), the
  crude rate, the event count and the population (OASIS's own population
  module, the crude rate's denominator: ``pooled_rates``).

This module holds everything such a topic shares; a transform supplies its
module, measures, cause list, pins and prose, and calls :func:`build_gold`,
which reads, checks and finishes one year at a time (one bronze file in
memory at a time), then :func:`export_by_year`.

Decisions implemented here (each states its evidence where it is checked):

1. **Decoding** goes through :func:`src.etl.health.oasis._dtt.decode` (never
   re-implemented): ``null`` is zero, a negative code is a reason for no
   value. Only the measures a topic names are kept (column projection); a
   value that is still negative after decoding stops the run.
2. **Cell codes -> NULL.** Every code becomes NULL in gold and is counted
   per column, code and year (:func:`code_counts`); :func:`rate_null_meaning`
   words the column's ``null_meaning`` from the codes actually present.
   OASIS hides rates, never counts, in the modules checked so far; a coded
   count would be NULL too, and every residual that needs it NULL
   (:func:`add_race_unknown`, :func:`add_residual_cause`): a residual never
   undoes a publisher's suppression.
3. **Summary rows** (``County Summary``, ``Selected ... Total``; flagged by
   the decoder) are cross-checks only and never reach gold
   (:func:`check_summary_rows`): ``County Summary`` must equal the
   ``Georgia`` row (counts and rates); each ``Selected Races/Ethnicities/
   Sexes Total`` must equal its list's ``All ...`` row; for a mutually
   exclusive cause list, ``Selected Causes Total`` must equal the sum of the
   selected categories (the list's own total, ``CauseParentFirstItem``, is
   not part of it); for a nested list (:meth:`CauseList.nested`), the sum of
   the selected *listed* causes, the groups and the total left out (OASIS
   Detailed, every response 2000-2025). A response selecting several causes
   must carry the row unless ``CauseList.selected_total`` is False (infant
   deaths, ACSC and ADRD add none). The state row is OASIS's ``Georgia``
   geography row, an ordinary row of the geography list, not a summary.
4. **Breakdowns** come from one request each (``none``, ``race-eth``,
   ``sex``); the ``all`` rows come from ``none``, and the race x ethnicity
   ``All Races x All Ethnicities`` and sex ``All Sexes`` rows must equal them
   (cross-check). Within race x ethnicity, OASIS's identities must hold
   (``All = Hispanic + Not Hispanic + Unknown`` ethnicity; ``Not Hispanic`` of
   all races = the sum of the races' ``Not Hispanic`` cells), which makes
   ``race_unknown`` exactly the unknown-ethnicity deaths plus the
   non-Hispanic deaths of unknown race.
5. **Population** is OASIS's population module (``dtt_population``), read
   for the same year, place and group; :func:`check_crude_rate` stops the run
   unless count / population x the rate's per-N reproduces every published
   crude rate (2024: exactly, 224,551 race x ethnicity rows).
6. **Geography**: county names map to FIPS through the page's own
   ``geographies.json``, cross-checked name by name against the counties
   dimension.
7. **No rate on no population** (decided by Shane, 2026-10-28, for every
   OASIS rate topic). OASIS writes ``null`` (zero) for every measure of a
   group with no residents in a place, so it shows a population of 0, no
   events and rates of 0. A rate on no population is undefined, and a 0
   would rank as the lowest rate, so :func:`mask_no_population_rates`
   (called by :func:`build_year` after the population join) sets both the
   crude and the age-adjusted rate NULL wherever ``num_population`` is 0.
   The count stays as published (0). The run stops, rather than masking, if
   a row with no population has events and a published rate, or a published
   rate other than 0. Where events do occur with no population, OASIS codes
   the rate itself (``-2``, already NULL): those rows are counted on the
   manifest (note ``no_population_rows_with_events``), not masked. Each
   NULLed cell is a §4b masked-value event on the manifest, per rate column
   and year (reason :data:`NO_POPULATION_REASON`); :func:`no_population_masked`
   sums them for :func:`rate_null_meaning` (``no_population=``), and
   :func:`no_population_check` is the contract quality check that keeps the
   mask enforced. :func:`check_crude_rate` stops on any crude rate without a
   population, so a frame that skipped the mask cannot pass it.

8. **Column order.** :func:`decode_file` returns ``Geography``, then the
   row dimensions in the page's rule order (a dimension filled from the
   request, such as the Cause of a one-cause batch with no Cause header, at
   its rule position), then ``is_summary`` and the measures, so a year's
   batches always concatenate.

What a sibling wires (the three ``deaths_by_cause_*`` topics are the worked
examples: ``nchs_rankable`` exclusive with a residual, ``detailed`` nested):

- **The topic.** A :class:`RateTopic`: module file prefix and bronze
  directory, :class:`RateMeasures` (:data:`DEATH_MEASURES` for the
  mortality module) and an optional :class:`CauseList`, either mutually
  exclusive categories with a computed residual (the NCHS and Georgia
  rankable lists) or nested groups built with :meth:`CauseList.nested`
  (OASIS Detailed; the discharge, ER, preventable-condition and infant-death
  detailed lists nest the same way). The topic gives the gold layout
  (``standard_columns``, ``target_types``, ``metric_columns``,
  ``natural_keys``, ``dedup_keys``); alias them as the transform's own
  constants.
- **The run.** :func:`check_bronze_years` against the topic's pinned years;
  for a nested list :func:`check_page_cause_tree`; then :func:`build_gold`
  (per year: :func:`build_year`, :func:`attach_geography`,
  :func:`record_year`, :func:`finish_year` with a :class:`CodeTally`), the
  topic's pins and facts on the gold frame, and :func:`export_by_year`
  (one year's sort at a time: ``export_to_parquet`` sorts a full copy, which
  pushed a 3.8-million-row run past 3.5 GB).
- **Decision 7.** ``no_population=`` on each rate column's
  :func:`rate_null_meaning` (from :func:`no_population_masked`),
  :func:`no_population_check` among its quality checks, and
  :data:`NO_POPULATION_SENTENCE` in ``limitations``; its own
  ``zero_..._zero_rates``-style check must not expect a 0 rate on a row
  with no population.
- **Nested lists.** :func:`cause_hierarchy_checks` among the quality checks
  (listed causes never exceed their group, complete groups add up, groups
  never exceed ``all``), and ``cause`` declared ``non_additive``.
- **Pooled figures.** ``pooled_min_count=pooled_min_count(<events>)`` in
  ``write_data_dictionary`` (:func:`pooled_min_count`): OASIS withholds a
  rate on 1-4 events, so no pooled figure may rest on fewer than 5.
- **Pins.** :func:`assert_pins` on every figure the prose quotes
  (:func:`state_pin` builds a Georgia pin). A death cause topic adds
  :data:`ALL_CAUSES_DEATH_PINS` and :data:`RACE_BREAK_DEATH_PINS` (the
  all-causes rows are the same deaths in every cause list), puts
  :func:`race_break_death_facts` in its facts and
  :func:`race_break_death_prose` in ``limitations`` after Data Talk's cut,
  with a short lead naming :data:`RACE_BREAKS_STABLE_FROM` inside the cut.
  It caveats the 2014-2016 dementia coding shift after the cut
  (:func:`dementia_shift_lead`, continued with the counterpart its list
  shows, pinned by :func:`dementia_shift_pins`), then the second move into
  senile degeneration of the brain, 2014-2025
  (:func:`dementia_second_move_sentence` naming the cause that holds G31.1
  in its list, pinned by :func:`dementia_second_move_pins`) and, with a
  residual, the residual's one-year jumps (:func:`residual_spike_sentence`,
  pinned by :func:`residual_spike_pins`).
- **Prose for other count columns.** :func:`population_sentence` words
  :data:`POPULATION_SENTENCE` for another count column, and
  :func:`no_population_sentence` (``adjusted_coded=True``) words decision 7
  for modules where OASIS codes the age-adjusted rate itself (``-2``) on a
  group with no residents, so only the crude rate is masked.

Not here (each sibling adds it when it needs it): the population under 75 of
the YPLL topics (age rows of the population module), payer topics (a share,
no population), and modules without a cause list or whose summary rows
differ (births and ACSC repeat the value block; infant, ACSC and ADRD modules
add no cause total).
"""

from __future__ import annotations

import gc
import gzip
import json
import logging
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _dtt
from src.utils.crosswalks import load_counties_dimension
from src.utils.demographics import DEMOGRAPHIC_ALIASES, normalize_demographic_column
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
# Constants
# =============================================================================

OASIS_ROOT = Path("data/bronze/health/oasis")
POPULATION_DIR = OASIS_ROOT / "dtt_population"
POPULATION_MODULE = "population"
POPULATION_MEASURE = "Population"
POPULATION_COL = "num_population"
FIRST_YEAR = 2000  # no health topic before 2000 (src/etl/health/CLAUDE.md)

STATE = "Georgia"
COUNTY_SUMMARY = "County Summary"
GEO = "Geography"
CODE = "__code"  # suffix of the per-measure cell-code column while reading

# Breakdowns a rate topic reads, one request each (never crossed).
BREAKDOWNS: tuple[str, ...] = ("none", "race-eth", "sex")

# OASIS's "All ..." row and "Selected ... Total" row of each demographic list.
LIST_TOTALS: dict[str, tuple[str, str]] = {
    "Race": ("All Races", "Selected Races Total"),
    "Ethnicity": ("All Ethnicities", "Selected Ethnicities Total"),
    "Sex": ("All Sexes", "Selected Sexes Total"),
}
SELECTED_CAUSES = "Selected Causes Total"

# Race x ethnicity cell -> label normalized through DEMOGRAPHIC_ALIASES. The
# platform convention: Hispanic of any race; every other group non-Hispanic.
# OASIS's race-only groups (which include Hispanic people) and its
# ethnicity-only rows stay in bronze.
RACE_ETH_LABELS: dict[tuple[str, str], str] = {
    ("All Races", "All Ethnicities"): "All Races",
    ("All Races", "Hispanic"): "Hispanic",
    ("White", "Not Hispanic"): "White",
    ("Black or African-American", "Not Hispanic"): "Black or African-American",
    ("Asian", "Not Hispanic"): "Asian",
    ("American Indian or Alaska Native", "Not Hispanic"): (
        "American Indian or Alaska Native"
    ),
    ("Native Hawaiian or Other Pacific Islander", "Not Hispanic"): (
        "Native Hawaiian or Other Pacific Islander"
    ),
    ("Multiracial", "Not Hispanic"): "Multiracial",
}
OASIS_RACES: tuple[str, ...] = (
    "White",
    "Black or African-American",
    "Asian",
    "American Indian or Alaska Native",
    "Native Hawaiian or Other Pacific Islander",
    "Multiracial",
    "Unknown",
)
RACE_UNKNOWN_LABEL = "Race Unknown"
SEX_LABELS: tuple[str, ...] = ("Male", "Female")

RACE_UNKNOWN = "race_unknown"
KNOWN_RACE_GROUPS: tuple[str, ...] = (
    "hispanic",
    "white",
    "black",
    "asian",
    "native_american",
    "pacific_islander",
    "multiracial",
)
RACE_GROUPS: tuple[str, ...] = (*KNOWN_RACE_GROUPS, RACE_UNKNOWN)
SEX_GROUPS: tuple[str, ...] = ("male", "female")
DEMOGRAPHICS: tuple[str, ...] = ("all", *RACE_GROUPS, *SEX_GROUPS)

# Plain-language reasons for OASIS's cell codes in a rate column
# (_dtt.NEG_CODES, from the page's NEG_TIPS), for null_meaning prose.
RATE_CODE_REASONS: dict[int, str] = {
    -1: "OASIS has no population for the selected race",
    -2: "the population OASIS divides by is zero",
    -3: "the count exceeds the population OASIS divides by",
    -4: "over 20%% of records are missing the needed field",
    -5: "OASIS withholds rates based on 1-4 events (shown as * on OASIS)",
    -6: "the population is under 100",
    -7: "there are fewer than 5 cases",
    -8: "too many records have missing, unknown or invalid entries",
}

# OASIS withholds a rate or percent on 1-4 events (-5). The contract's
# ``pooled_min_count`` carries that rule to pooled figures, so MCP
# ``weighted_rate`` and Data Talk give no figure combined from 1-4 events.
OASIS_MIN_EVENTS = 5


def pooled_min_count(events: str, measure: str = "rates") -> dict[str, object]:
    """The contract's ``pooled_min_count`` for an OASIS topic whose pooled
    figure's numerator counts ``events`` ("deaths", "stays", "births with
    the outcome"): OASIS withholds ``measure`` (rates, percents) based on
    1-4 of them. Only for a topic whose OASIS rate or percent carries the
    -5 code on exactly those rows, and whose pooled numerator is that count
    (not YPLL, whose numerator is years, nor a payer share, which is our
    calculation)."""
    return {
        "count": OASIS_MIN_EVENTS,
        "reason": (
            f"OASIS withholds {measure} based on 1-4 {events} (shown as * on "
            f"OASIS), so no figure combined from fewer than "
            f"{OASIS_MIN_EVENTS} {events} is given."
        ),
    }


# What a code means on an age-adjusted rate, where it differs. -2 there: an
# age group of the place and group has no population, even one with no
# events, so the crude rate can exist (Camden's non-Hispanic Asian residents,
# 2024: 6 deaths at ages 50-84, population 969, none under 1).
ADJUSTED_CODE_NOTES: dict[int, str] = {
    -2: (
        " in one of the place and group's age groups, so a crude rate can "
        "exist where this one does not"
    ),
    -3: " in one of the place and group's age groups",
}

# Decision 7: the reason on each masked-value event (also how
# no_population_masked finds them again), and the manifest note counting the
# rows with events and no population, whose rates OASIS codes itself.
NO_POPULATION_REASON = (
    "no residents in the group (num_population 0): OASIS shows a rate of 0 "
    "(its null, zero), but a rate on no population is undefined; NULL, count "
    "kept as published (0)"
)
NO_POPULATION_EVENTS_NOTE = "no_population_rows_with_events"

# =============================================================================
# Topic specification
# =============================================================================


@dataclass(frozen=True)
class RateMeasures:
    """The three OASIS measures a rate topic keeps, and their gold columns.

    ``per`` is the rates' per-N factor (OASIS: per 100,000); it must be the
    factor the rate column names spell (``..._per_100k``).
    """

    count: str  # OASIS measure, e.g. "Deaths"
    crude: str  # e.g. "Death Rate"
    adjusted: str  # e.g. "Age-Adjusted Death Rate"
    count_col: str  # e.g. "num_deaths"
    crude_col: str  # e.g. "death_rate_per_100k"
    adjusted_col: str  # e.g. "age_adjusted_death_rate_per_100k"
    per: int = 100_000

    @property
    def columns(self) -> dict[str, str]:
        """OASIS measure -> gold column (the projection read from bronze)."""
        return {
            self.count: self.count_col,
            self.crude: self.crude_col,
            self.adjusted: self.adjusted_col,
        }

    @property
    def rate_cols(self) -> tuple[str, str]:
        return (self.adjusted_col, self.crude_col)


@dataclass(frozen=True)
class CauseList:
    """One OASIS cause grouping (the request's ``CauseSource``).

    ``codes`` maps every OASIS label of the list to its gold code, the list's
    own total (``total_label``, the request's ``CauseParentFirstItem``) to
    ``"all"``. ``exclusive`` says the categories never overlap, so OASIS's
    ``Selected Causes Total`` must equal their sum; ``residual`` names the
    computed row for events in no category (None: no residual).

    A **nested** list (build it with :meth:`nested`) sets ``groups``: each
    group's gold code -> the gold codes of the causes listed under it (empty
    for a group with none). Every category is a group or a listed cause,
    exactly once. The groups never overlap, nor do a group's listed causes,
    but a group may hold more than its listed causes; ``complete_groups``
    names the groups whose listed causes add up to them exactly. OASIS's
    ``Selected Causes Total`` is then the sum of the selected listed causes
    (groups and total left out), and :func:`cause_hierarchy_checks` gives
    the contract checks.

    ``selected_total``: OASIS adds a ``Selected Causes Total`` row whenever
    several causes are selected (False for modules that add none: infant
    deaths, ACSC, ADRD); the run stops on a response missing it.
    """

    source: str  # e.g. "NCHS Rankable Causes"
    slug: str  # file-name part, e.g. "nchs" (_dtt.CAUSE_SOURCE_SLUGS)
    total_label: str  # e.g. "All NCHS Rankable Causes"
    codes: dict[str, str]
    exclusive: bool = True
    residual: str | None = "all_other_causes"
    groups: dict[str, tuple[str, ...]] | None = None
    complete_groups: tuple[str, ...] = ()
    selected_total: bool = True

    def __post_init__(self) -> None:
        if self.codes.get(self.total_label) != "all":
            raise ValueError(f"{self.source}: {self.total_label!r} must map to 'all'")
        if len(set(self.codes.values())) != len(self.codes):
            raise ValueError(f"{self.source}: two labels share a gold code")
        if self.residual and not self.exclusive:
            raise ValueError("a residual cause needs mutually exclusive categories")
        if self.groups is None:
            if self.complete_groups:
                raise ValueError(f"{self.source}: complete_groups needs groups")
            return
        if self.exclusive or self.residual:
            raise ValueError(f"{self.source}: a nested list is not exclusive")
        placed = [c for g, listed in self.groups.items() for c in (g, *listed)]
        categories = [c for c in self.codes.values() if c != "all"]
        if len(placed) != len(set(placed)) or sorted(placed) != sorted(categories):
            raise ValueError(
                f"{self.source}: every category must be a group or a listed "
                "cause, exactly once"
            )
        stray = set(self.complete_groups) - {g for g, c in self.groups.items() if c}
        if stray:
            raise ValueError(f"{self.source}: complete groups without causes {stray}")

    @classmethod
    def nested(
        cls,
        source: str,
        slug: str,
        total_label: str,
        tree: Mapping[str, Sequence[tuple[str, str]]],
        *,
        complete_groups: Sequence[str] = (),
        selected_total: bool = True,
    ) -> CauseList:
        """A nested list from the page's tree: ``{group label: [(label, code),
        ...]}`` in the page's order, each group's first entry the group itself
        and the rest the causes listed under it (as the page's cause list
        shows them; :func:`check_page_cause_tree` checks it)."""
        codes = {
            total_label: "all",
            **{label: code for members in tree.values() for label, code in members},
        }
        groups = {
            members[0][1]: tuple(code for _, code in members[1:])
            for members in tree.values()
        }
        return cls(
            source=source,
            slug=slug,
            total_label=total_label,
            codes=codes,
            exclusive=False,
            residual=None,
            groups=groups,
            complete_groups=tuple(complete_groups),
            selected_total=selected_total,
        )

    @property
    def valid_values(self) -> list[str]:
        """The gold ``cause`` enum: ``all``, the categories in OASIS's order,
        then the residual. Authored on the contract (``validValues``): the
        emitter infers an enum only up to 20 values, and without one the
        contract declares no ``all`` total, so consumers cannot pin it."""
        rest = [c for c in self.codes.values() if c != "all"]
        return ["all", *rest, *([self.residual] if self.residual else [])]

    @property
    def labels(self) -> dict[str, str]:
        """Gold code -> OASIS label."""
        return {code: label for label, code in self.codes.items()}

    @property
    def listed_codes(self) -> tuple[str, ...]:
        """A nested list's listed causes (no groups, no total), in order."""
        return tuple(c for listed in (self.groups or {}).values() for c in listed)

    @property
    def listed_labels(self) -> list[str]:
        """OASIS labels of the listed causes (what ``Selected Causes Total``
        adds up for a nested list)."""
        labels = self.labels
        return [labels[c] for c in self.listed_codes]


@dataclass(frozen=True)
class RateTopic:
    """What a sibling transform supplies to read its module, and its gold
    layout (every OASIS rate topic has the same columns)."""

    module: str  # file-name prefix and page script name, e.g. "mortality"
    bronze_dir: Path  # e.g. data/bronze/health/oasis/dtt_mortality
    measures: RateMeasures
    causes: CauseList | None
    first_year: int = FIRST_YEAR

    @property
    def keys(self) -> list[str]:
        """Grain of one year's frame before geography mapping."""
        return [GEO, "demographic", *(["cause"] if self.causes else [])]

    @property
    def metric_columns(self) -> list[str]:
        """Key metric (the age-adjusted rate), crude rate, count, population."""
        m = self.measures
        return [m.adjusted_col, m.crude_col, m.count_col, POPULATION_COL]

    @property
    def natural_keys(self) -> list[str]:
        cause = ["cause"] if self.causes else []
        return ["year", "county_fips", "tract_geoid", "demographic", *cause]

    @property
    def standard_columns(self) -> list[str]:
        """Gold column order (``detail_level`` last; export drops it)."""
        return [*self.natural_keys, *self.metric_columns, "detail_level"]

    @property
    def target_types(self) -> dict[str, pl.DataType]:
        m = self.measures
        return {
            "year": pl.Int32,
            "county_fips": pl.Utf8,
            "tract_geoid": pl.Utf8,
            "demographic": pl.Utf8,
            **({"cause": pl.Utf8} if self.causes else {}),
            m.adjusted_col: pl.Float64,
            m.crude_col: pl.Float64,
            m.count_col: pl.Int64,
            POPULATION_COL: pl.Int64,
            "detail_level": pl.Utf8,
        }

    @property
    def dedup_keys(self) -> dict[str, list[str]]:
        cause = ["cause"] if self.causes else []
        return {
            "state": ["year", "demographic", *cause],
            "county": ["year", "county_fips", "demographic", *cause],
        }


@dataclass
class YearCounts:
    """Row accounting for one year, recorded on the manifest by the caller."""

    bronze_rows: int = 0
    summary_rows: int = 0
    unused_race_eth_rows: int = 0
    duplicate_total_rows: int = 0
    skipped_geography_rows: int = 0
    race_unknown_rows: int = 0
    residual_rows: int = 0
    population_rows: int = 0
    files: list[tuple[str, str, int]] = field(default_factory=list)  # name, bd, rows
    # Decision 7 (mask_no_population_rates): rate column -> cells NULLed, and
    # rows with events and no population (rates coded by OASIS, not masked).
    no_population_masked: dict[str, int] = field(default_factory=dict)
    no_population_with_events: int = 0


# =============================================================================
# Reading bronze (one file at a time)
# =============================================================================


def page_script(bronze_dir: Path, module: str) -> _dtt.PageScript:
    """The page script saved beside the responses, parsed."""
    js = (bronze_dir / "config" / "js" / f"wq.page.{module}.js").read_text(
        encoding="utf-8-sig"
    )
    return _dtt.parse_page_script(js)


def page_rules(bronze_dir: Path, module: str) -> tuple[_dtt.RowDimRule, ...]:
    """Row-dimension rules from the page script saved beside the responses."""
    return page_script(bronze_dir, module).row_dims


def response_files(
    bronze_dir: Path, module: str, year: int, breakdown: str, slug: str | None
) -> list[Path]:
    """The responses of one year and breakdown (every cause and geo batch)."""
    batch = rf"_{re.escape(slug)}_c\d\d(?:_g\d\d)?" if slug else ""
    pattern = re.compile(
        rf"^{re.escape(module)}_{year}{batch}_{re.escape(breakdown)}\.json\.gz$"
    )
    files = sorted(
        p for p in (bronze_dir / str(year)).glob("*.json.gz") if pattern.match(p.name)
    )
    if not files:
        raise FileNotFoundError(
            f"No {module} {year} {breakdown} responses ({slug or 'no causes'}) in "
            f"{bronze_dir / str(year)}"
        )
    return files


def decode_file(
    path: Path,
    rules: Sequence[_dtt.RowDimRule],
    measure_cols: dict[str, str],
    *,
    year: int,
    fill_dims: Sequence[str] = (),
) -> tuple[pl.DataFrame, dict]:
    """Decode one response with its request into a frame (measures projected).

    One column per row dimension (``Geography``, ``Race``, ...), ``is_summary``,
    and per kept measure its value (Float64; NULL where a code explains why)
    and ``<col>__code``. ``fill_dims`` lists dimensions a caller needs even when
    the request selected one value (OASIS then shows no header for them): the
    value comes from the request. The dimensions come in one order whatever
    the request (decision 8): ``Geography``, then the page's rule order, a
    filled one at its rule position, so the batches of a year concatenate
    (Georgia Rankable's one-cause Legal Intervention batch has no Cause
    header). Returns the frame and the request body.
    """
    stem = path.name.removesuffix(".json.gz")
    request = json.loads(path.with_name(f"{stem}.request.json").read_bytes())
    if [str(t) for t in request["Times"]] != [str(year)]:
        raise ValueError(f"{path.name}: request Times {request['Times']} != {year}")
    missing = [m for m in measure_cols if m not in request["Measure"]]
    if missing:
        raise ValueError(f"{path.name}: measures {missing} not in the request")
    rows = _dtt.decode(request, json.loads(gzip.decompress(path.read_bytes())), rules)
    dims = _dtt.row_dims(rules, request)
    data: dict[str, list] = {d: [] for d in dims}
    data["is_summary"] = []
    for col in measure_cols.values():
        data[col], data[col + CODE] = [], []
    for row in rows:
        for d in dims:
            data[d].append(row.headers[d])
        data["is_summary"].append(row.is_summary)
        for measure, col in measure_cols.items():
            cell = row.cells[measure]
            data[col].append(None if cell.value is None else float(cell.value))
            data[col + CODE].append(cell.code)
    schema = (
        {d: pl.Utf8 for d in dims}
        | {"is_summary": pl.Boolean}
        | {
            name: (pl.Int64 if name.endswith(CODE) else pl.Float64)
            for col in measure_cols.values()
            for name in (col, col + CODE)
        }
    )
    frame = pl.DataFrame(data, schema=schema)
    negative = frame.select(
        pl.sum_horizontal([(pl.col(c) < 0).sum() for c in measure_cols.values()])
    ).item()
    if negative:
        raise ValueError(f"{path.name}: {negative} negative values left after decoding")
    by_dim = {r.name: r.payload_key for r in rules}
    fills = {}
    for dim in fill_dims:
        if dim in dims:
            continue
        values = request.get(by_dim.get(dim, ""), [])
        if len(values) != 1:
            raise ValueError(f"{path.name}: cannot fill {dim} from {values!r}")
        fills[dim] = pl.lit(values[0])
    if not fills:
        return frame, request
    frame = frame.with_columns(**fills)
    ordered = [d for d in (GEO, *(r.name for r in rules)) if d in frame.columns]
    frame = frame.select(ordered + [c for c in frame.columns if c not in ordered])
    return frame, request


# =============================================================================
# Cross-checks on summary rows and identities
# =============================================================================


def _mismatch(left: pl.DataFrame, right: pl.DataFrame, on: list[str], cols: list[str]):
    """Rows where ``cols`` differ between ``left`` and ``right`` (NULL-aware)."""
    joined = left.join(right, on=on, how="full", suffix="_r", coalesce=True)
    bad = pl.lit(False)
    for c in cols:
        a, b = pl.col(c), pl.col(f"{c}_r")
        differs = (a.is_null() != b.is_null()) | (
            a.is_not_null() & ((a - b).abs() > 1e-9 * pl.max_horizontal(1.0, a.abs()))
        )
        bad = bad | differs
    return joined.filter(bad)


def _require_equal(
    left: pl.DataFrame,
    right: pl.DataFrame,
    on: list[str],
    cols: list[str],
    what: str,
    where: str,
) -> int:
    """Stop the run unless ``left`` and ``right`` agree; returns rows compared."""
    if left.height != right.height:
        raise ValueError(f"{where}: {what}: {left.height} rows vs {right.height}")
    bad = _mismatch(left, right, on, cols)
    if bad.height:
        raise ValueError(f"{where}: {what} differs on {bad.height} rows: {bad.head(5)}")
    return left.height


def check_summary_rows(
    frame: pl.DataFrame,
    topic: RateTopic,
    where: str,
    checks: dict[str, int],
) -> None:
    """Cross-check OASIS's summary rows of one response; stop on any mismatch.

    Adds the number of rows compared to ``checks`` (per check name), which the
    caller writes to the manifest (decision 3 in the module docstring).
    """
    count = topic.measures.count_col
    values = list(topic.measures.columns.values())
    dims = [c for c in frame.columns if c in (GEO, "Race", "Ethnicity", "Sex", "Cause")]
    others = [d for d in dims if d != GEO]
    # County Summary: OASIS's total over the selected places = the Georgia row.
    if (frame[GEO] == COUNTY_SUMMARY).any():
        n = _require_equal(
            frame.filter(pl.col(GEO) == COUNTY_SUMMARY).select(others + values),
            frame.filter(pl.col(GEO) == STATE).select(others + values),
            others,
            values,
            "County Summary vs Georgia",
            where,
        )
        checks["county_summary_equals_georgia"] = (
            checks.get("county_summary_equals_georgia", 0) + n
        )
    # Selected Races / Ethnicities / Sexes Total = the list's own "All ..." row.
    for dim, (total, selected) in LIST_TOTALS.items():
        if dim not in frame.columns or not (frame[dim] == selected).any():
            continue
        rest = [d for d in dims if d != dim]
        n = _require_equal(
            frame.filter(pl.col(dim) == selected).select(rest + [count]),
            frame.filter(pl.col(dim) == total).select(rest + [count]),
            rest,
            [count],
            f"{selected} vs {total}",
            where,
        )
        key = f"selected_total_equals_all_{dim.lower()}"
        checks[key] = checks.get(key, 0) + n
    causes = topic.causes
    if not causes or "Cause" not in frame.columns:
        return
    has_total = bool((frame["Cause"] == SELECTED_CAUSES).any())
    if not has_total:
        # One cause selected (filled from the request) has no total row.
        if causes.selected_total and frame["Cause"].n_unique() > 1:
            raise ValueError(f"{where}: several causes and no {SELECTED_CAUSES} row")
        return
    rest = [d for d in dims if d != "Cause"]
    total = frame.filter(pl.col("Cause") == SELECTED_CAUSES).select(rest + [count])
    if causes.exclusive:
        # Selected Causes Total = the sum of the selected categories.
        summed = (
            frame.filter(~pl.col("Cause").is_in([SELECTED_CAUSES, causes.total_label]))
            .group_by(rest)
            .agg(pl.col(count).sum())
        )
        n = _require_equal(
            total,
            summed,
            rest,
            [count],
            "Selected Causes Total vs the sum of the selected causes",
            where,
        )
        checks["selected_causes_total_equals_sum"] = (
            checks.get("selected_causes_total_equals_sum", 0) + n
        )
    elif causes.groups is not None:
        # Nested: the sum of the selected listed causes, groups and total left
        # out (a batch of groups alone sums to 0).
        listed = (
            frame.filter(pl.col("Cause").is_in(causes.listed_labels))
            .group_by(rest)
            .agg(pl.col(count).sum().alias("_listed"))
        )
        joined = total.join(listed, on=rest, how="left").with_columns(
            pl.col("_listed").fill_null(0)
        )
        bad = joined.filter(pl.col(count) != pl.col("_listed"))
        if bad.height:
            raise ValueError(
                f"{where}: {SELECTED_CAUSES} is not the sum of the selected listed "
                f"causes on {bad.height} rows: {bad.head(5)}"
            )
        key = "selected_causes_total_equals_sum_of_listed_causes"
        checks[key] = checks.get(key, 0) + joined.height


def check_race_eth_identities(
    frame: pl.DataFrame, keys: list[str], count_col: str, where: str
) -> int:
    """OASIS's race x ethnicity cells add up; stop otherwise.

    ``All = Hispanic + Not Hispanic + Unknown`` (all races) and ``Not
    Hispanic`` of all races = the sum of each race's ``Not Hispanic``. Together
    they make ``race_unknown`` (the total minus the seven platform groups) the
    unknown-ethnicity count plus the non-Hispanic count of unknown race.
    Returns the number of (place, cause) cells checked.
    """
    cells = frame.filter(~pl.col("is_summary")).with_columns(
        k=pl.col("Race") + "|" + pl.col("Ethnicity")
    )
    wide = cells.pivot(on="k", index=keys, values=count_col)
    nh = [pl.col(f"{r}|Not Hispanic") for r in OASIS_RACES]
    first = pl.col("All Races|All Ethnicities") - (
        pl.col("All Races|Hispanic")
        + pl.col("All Races|Not Hispanic")
        + pl.col("All Races|Unknown")
    )
    second = pl.col("All Races|Not Hispanic") - pl.sum_horizontal(nh)
    bad = wide.filter((first != 0) | (second != 0))
    if bad.height:
        raise ValueError(
            f"{where}: race x ethnicity cells do not add up: {bad.head(5)}"
        )
    return wide.height


# =============================================================================
# Nested cause lists (CauseList.nested)
# =============================================================================


def check_page_cause_tree(topic: RateTopic) -> dict[str, list[str]]:
    """Stop unless the page's cause list is the topic's nested list exactly.

    The page's option file (its catalog's ``causes``, e.g.
    ``config/data/causes.json``) keys each group to its entries: the group
    itself first, then the causes listed under it, after the total's own
    entry. Groups, members and order must match the :class:`CauseList`.
    Returns the page's hierarchy as OASIS labels, for the manifest.
    """
    causes = topic.causes
    if causes is None or causes.groups is None:
        raise ValueError(f"{topic.module}: check_page_cause_tree needs a nested list")
    path = (
        topic.bronze_dir
        / "config"
        / page_script(topic.bronze_dir, topic.module).catalog["causes"]
    )
    page = json.loads(path.read_text(encoding="utf-8-sig"))[causes.source]
    served = {g: [item["value"] for item in items] for g, items in page.items()}
    labels = causes.labels
    pinned = {causes.total_label: [causes.total_label]} | {
        labels[g]: [labels[g], *(labels[c] for c in listed)]
        for g, listed in causes.groups.items()
    }
    if served != pinned or list(served) != list(pinned):
        raise ValueError(
            f"{causes.source}: the page's list differs from the topic's tree; "
            f"update the tree, the codes and the prose. Page: {served}"
        )
    return served


def _group_sums(groups: Mapping[str, Sequence[str]], count_col: str) -> str:
    """SQL: per place, year, demographic and group, the group's events
    (``total``) and its listed causes' (``listed``, ``n`` rows), via a code ->
    group map."""
    pairs = ", ".join(
        f"('{code}', '{group}')"
        for group, children in groups.items()
        for code in (group, *children)
    )
    return (
        "SELECT year, county_fips, demographic, h.grp, "
        f"SUM(CASE WHEN cause = h.grp THEN {count_col} END) AS total, "
        f"SUM(CASE WHEN cause <> h.grp THEN {count_col} END) AS listed, "
        "COUNT(CASE WHEN cause <> h.grp THEN 1 END) AS n "
        f"FROM {{object}} JOIN (VALUES {pairs}) AS h(code, grp) ON cause = h.code "
        "GROUP BY year, county_fips, demographic, h.grp"
    )


def cause_hierarchy_checks(
    causes: CauseList, measures: RateMeasures, event: str
) -> list[dict]:
    """Contract quality checks of a nested list, on every place, year and
    demographic: a group's listed causes add to no more than it (so none
    exceeds it); the ``complete_groups`` add up exactly; the groups add to no
    more than ``all``, every group present. ``event`` is the plural noun
    ("deaths")."""
    if causes.groups is None:
        raise ValueError(f"{causes.source}: cause_hierarchy_checks needs groups")
    count = measures.count_col
    with_children = {g: c for g, c in causes.groups.items() if c}
    complete = {g: causes.groups[g] for g in causes.complete_groups}
    groups_in = ", ".join(f"'{g}'" for g in causes.groups)
    checks = [
        {
            "name": "listed_causes_never_exceed_their_group",
            "description": (
                "In every place, year and demographic, the causes listed in a "
                f"group add to no more than the group's {event} (so none "
                "exceeds it): they never overlap, and the group may hold more."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({_group_sums(with_children, count)}) WHERE "
                "total IS NULL OR listed IS NULL OR listed > total"
            ),
            "mustBe": 0,
        }
    ]
    if complete:
        checks.append(
            {
                "name": "complete_groups_add_up",
                "description": (
                    f"The causes listed in {', '.join(complete)} add up to the "
                    "group exactly (their 'all other' cause is the rest of it)."
                ),
                "dimension": "consistency",
                "query": (
                    f"SELECT COUNT(*) FROM ({_group_sums(complete, count)}) WHERE "
                    "total IS NULL OR listed IS NULL OR listed <> total"
                ),
                "mustBe": 0,
            }
        )
    checks.append(
        {
            "name": "groups_never_exceed_all",
            "description": (
                f"The {len(causes.groups)} groups add to no more than cause = "
                f"'all' (they never overlap; some {event} are in none of them)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                f"SUM(CASE WHEN cause = 'all' THEN {count} END) AS total, "
                f"SUM(CASE WHEN cause IN ({groups_in}) THEN {count} END) AS grps, "
                f"COUNT(CASE WHEN cause IN ({groups_in}) THEN 1 END) AS n "
                "FROM {object} GROUP BY year, county_fips, demographic) "
                "WHERE total IS NULL OR grps IS NULL OR grps > total "
                f"OR n <> {len(causes.groups)}"
            ),
            "mustBe": 0,
        }
    )
    return checks


# =============================================================================
# Building the platform rows
# =============================================================================


def _normalize_demographic(frame: pl.DataFrame, label_col: str) -> pl.DataFrame:
    return frame.with_columns(
        normalize_demographic_column(label_col).alias("demographic")
    ).drop(label_col)


def race_eth_rows(frame: pl.DataFrame) -> pl.DataFrame:
    """The seven platform race groups (and the ``all`` cell, for cross-checks)."""
    pairs = pl.DataFrame(
        {
            "Race": [r for r, _ in RACE_ETH_LABELS],
            "Ethnicity": [e for _, e in RACE_ETH_LABELS],
            "_label": list(RACE_ETH_LABELS.values()),
        }
    )
    picked = frame.join(pairs, on=["Race", "Ethnicity"], how="inner")
    return _normalize_demographic(picked.drop("Race", "Ethnicity"), "_label")


def sex_rows(frame: pl.DataFrame) -> pl.DataFrame:
    """``male`` / ``female`` (and the ``All Sexes`` row, for cross-checks)."""
    picked = frame.filter(pl.col("Sex").is_in([LIST_TOTALS["Sex"][0], *SEX_LABELS]))
    return _normalize_demographic(picked, "Sex")


def add_race_unknown(
    frame: pl.DataFrame, keys: list[str], measures: RateMeasures
) -> pl.DataFrame:
    """Append ``race_unknown`` = the ``all`` count minus the seven race groups.

    Count only: rates and population NULL (OASIS has no population for unknown
    race or ethnicity). NULL wherever the total or any group's count is NULL
    (coded): never a residual that reveals a suppressed cell.
    """
    count = measures.count_col
    group = [k for k in keys if k != "demographic"]
    parts = frame.filter(pl.col("demographic").is_in(["all", *KNOWN_RACE_GROUPS]))
    resid = parts.group_by(group).agg(
        pl.when(
            pl.col(count).is_null().any() | (pl.len() != 1 + len(KNOWN_RACE_GROUPS))
        )
        .then(None)
        .otherwise(
            pl.col(count).filter(pl.col("demographic") == "all").sum()
            - pl.col(count).filter(pl.col("demographic") != "all").sum()
        )
        .alias(count)
    )
    resid = resid.with_columns(
        pl.lit(RACE_UNKNOWN).alias("demographic"),
        *[pl.lit(None, dtype=pl.Float64).alias(c) for c in measures.rate_cols],
        *[
            pl.lit(None, dtype=pl.Int64).alias(c + CODE)
            for c in measures.columns.values()
        ],
    )
    return pl.concat([frame, resid.select(frame.columns)], how="vertical_relaxed")


def add_residual_cause(
    frame: pl.DataFrame, keys: list[str], measures: RateMeasures, causes: CauseList
) -> pl.DataFrame:
    """Append the residual cause = the ``all`` count minus every category.

    Count only (OASIS publishes no rate for it); NULL wherever the total or
    any category's count is NULL. Population is attached later, as on every
    row of the place and group.
    """
    count = measures.count_col
    group = [k for k in keys if k != "cause"]
    n_causes = len(causes.codes)
    resid = frame.group_by(group).agg(
        pl.when(pl.col(count).is_null().any() | (pl.len() != n_causes))
        .then(None)
        .otherwise(
            pl.col(count).filter(pl.col("cause") == "all").sum()
            - pl.col(count).filter(pl.col("cause") != "all").sum()
        )
        .alias(count)
    )
    negative = resid.filter(pl.col(count) < 0)
    if negative.height:
        raise ValueError(
            f"{causes.source}: categories exceed the total on {negative.height} "
            f"rows (not mutually exclusive?): {negative.head(5)}"
        )
    resid = resid.with_columns(
        pl.lit(causes.residual).alias("cause"),
        *[pl.lit(None, dtype=pl.Float64).alias(c) for c in measures.rate_cols],
        *[
            pl.lit(None, dtype=pl.Int64).alias(c + CODE)
            for c in measures.columns.values()
        ],
    )
    return pl.concat([frame, resid.select(frame.columns)], how="vertical_relaxed")


# =============================================================================
# One year
# =============================================================================


def _read_breakdown(
    topic: RateTopic,
    rules,
    year: int,
    breakdown: str,
    checks: dict[str, int],
    counts: YearCounts,
) -> pl.DataFrame:
    """Every batch of one breakdown, cross-checked, summaries dropped."""
    fill = ["Cause"] if topic.causes else []
    frames = []
    slug = topic.causes.slug if topic.causes else None
    for path in response_files(topic.bronze_dir, topic.module, year, breakdown, slug):
        frame, request = decode_file(
            path, rules, topic.measures.columns, year=year, fill_dims=fill
        )
        if topic.causes and request.get("CauseSource") != topic.causes.source:
            raise ValueError(f"{path.name}: CauseSource {request.get('CauseSource')}")
        counts.bronze_rows += frame.height
        counts.files.append((f"{year}/{path.name}", breakdown, frame.height))
        check_summary_rows(frame, topic, path.name, checks)
        if breakdown == "race-eth":
            # Identities hold on the non-summary cells (summary rows checked above).
            keys = [GEO, *(["Cause"] if topic.causes else [])]
            checks["race_eth_identities"] = checks.get(
                "race_eth_identities", 0
            ) + check_race_eth_identities(
                frame.filter(~pl.col("is_summary")),
                keys,
                topic.measures.count_col,
                path.name,
            )
        summary = frame["is_summary"].sum()
        counts.summary_rows += summary
        frames.append(frame.filter(~pl.col("is_summary")).drop("is_summary"))
    return pl.concat(frames, how="vertical")


def _map_causes(frame: pl.DataFrame, causes: CauseList, manifest, year: int):
    unknown = sorted(set(frame["Cause"].unique()) - set(causes.codes))
    if unknown:
        raise ValueError(f"{year}: causes not in the {causes.source} map: {unknown}")
    missing = sorted(set(causes.codes) - set(frame["Cause"].unique()))
    if missing:
        raise ValueError(f"{year}: {causes.source} causes missing: {missing}")
    mapped = frame.with_columns(
        pl.col("Cause").replace_strict(causes.codes).alias("cause")
    )
    manifest.record_categorical("cause", causes.codes, mapped["Cause"], mapped["cause"])
    return mapped.drop("Cause")


def build_year(
    topic: RateTopic,
    year: int,
    manifest: TransformManifest,
    rules,
    checks: dict[str, int],
) -> tuple[pl.DataFrame, YearCounts]:
    """One year's rows at the platform grain (``Geography`` still a name).

    Columns: ``Geography``, ``demographic``, ``cause`` (when the module has
    causes), the three measures with their ``__code`` columns, and
    ``num_population``. Summary rows, OASIS's own race groups and the
    duplicate total rows are cross-checks only (``YearCounts``). Rates are
    NULL wherever ``num_population`` is 0 (decision 7: masked here, the
    masked-value events recorded on ``manifest``).
    """
    counts = YearCounts()
    m = topic.measures
    values = list(m.columns.values())
    code_cols = [c + CODE for c in values]
    keep = [GEO, *(["Cause"] if topic.causes else [])]

    none = _read_breakdown(topic, rules, year, "none", checks, counts)
    none = none.select(keep + values + code_cols).with_columns(
        pl.lit("all").alias("demographic")
    )
    race_eth = _read_breakdown(topic, rules, year, "race-eth", checks, counts)
    sex = _read_breakdown(topic, rules, year, "sex", checks, counts)

    races = race_eth_rows(race_eth).select(keep + ["demographic"] + values + code_cols)
    counts.unused_race_eth_rows += race_eth.height - races.height
    sexes = sex_rows(sex).select(keep + ["demographic"] + values + code_cols)
    _record_demographic_slice(manifest, race_eth, sex)
    # The race x ethnicity "All Races x All Ethnicities" and sex "All Sexes"
    # rows repeat the `none` request: cross-check, then keep `none`'s copy.
    for name, rows in (
        ("race_eth_all_equals_none", races),
        ("sex_all_equals_none", sexes),
    ):
        dup = rows.filter(pl.col("demographic") == "all")
        checks[name] = checks.get(name, 0) + _require_equal(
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
            none.select(keep + ["demographic"] + values + code_cols),
            races.filter(pl.col("demographic") != "all"),
            sexes.filter(pl.col("demographic") != "all"),
        ],
        how="vertical",
    )
    if topic.causes:
        frame = _map_causes(frame, topic.causes, manifest, year)
    keys = topic.keys
    before = frame.height
    frame = add_race_unknown(frame, keys, m)
    counts.race_unknown_rows = frame.height - before
    if topic.causes and topic.causes.residual:
        before = frame.height
        frame = add_residual_cause(frame, keys, m, topic.causes)
        counts.residual_rows = frame.height - before
    population, counts.population_rows = read_population(year, checks)
    frame = frame.join(population, on=[GEO, "demographic"], how="left")
    unmatched = frame.filter(
        pl.col(POPULATION_COL).is_null() & (pl.col("demographic") != RACE_UNKNOWN)
    )
    if unmatched.height:
        raise ValueError(f"{year}: no OASIS population for {unmatched.head(5)}")
    frame, counts.no_population_masked, counts.no_population_with_events = (
        mask_no_population_rates(frame, m, f"{topic.module} {year}")
    )
    record_no_population_mask(manifest, year, counts)
    return frame, counts


def _record_demographic_slice(manifest, race_eth: pl.DataFrame, sex: pl.DataFrame):
    """Record the effective DEMOGRAPHIC_ALIASES slice (transform-topic 4.3a).

    The race x ethnicity pairs are first turned into labels (RACE_ETH_LABELS);
    ``Race Unknown`` labels the computed residual.
    """
    labels = sorted(set(RACE_ETH_LABELS.values()) | {RACE_UNKNOWN_LABEL})
    sex_labels = [LIST_TOTALS["Sex"][0], *SEX_LABELS]
    slice_ = {lab: DEMOGRAPHIC_ALIASES[lab.upper()] for lab in labels + sex_labels}
    bronze = pl.Series([*labels, *sex_labels])
    manifest.record_categorical(
        "demographic", slice_, bronze, bronze.replace_strict(slice_)
    )


# =============================================================================
# The whole topic, one year at a time (build_gold, export_by_year)
# =============================================================================


def check_bronze_years(topic: RateTopic, expected: Sequence[int]) -> tuple[int, ...]:
    """Years bronze holds from ``topic.first_year``; stop unless they are the
    topic's pinned span (its dated prose names the newest year)."""
    years = tuple(
        sorted(
            int(p.name)
            for p in topic.bronze_dir.iterdir()
            if p.is_dir() and p.name.isdigit() and int(p.name) >= topic.first_year
        )
    )
    if years != tuple(expected):
        raise ValueError(
            f"Bronze years {years[0]}-{years[-1]} ({len(years)}) differ from the "
            f"pinned {expected[0]}-{expected[-1]}: update the pinned years and "
            "the dated prose."
        )
    return years


def record_year(
    manifest: TransformManifest,
    topic: RateTopic,
    year: int,
    counts: YearCounts,
    skipped: int,
) -> None:
    """Row accounting: decoded rows in, every row not carried to gold named."""
    manifest.record_bronze(year, counts.bronze_rows)
    for name, breakdown, rows in counts.files:
        manifest.record_file(
            Path(name), year, breakdown, rows, list(topic.measures.columns)
        )
    manifest.record_filtered(
        year, counts.summary_rows, "oasis_summary_rows_cross_check_only"
    )
    manifest.record_filtered(
        year,
        counts.unused_race_eth_rows,
        "oasis_race_eth_cells_not_a_platform_group (race-only groups including "
        "Hispanic people, ethnicity-only and unknown cells; the unknown cells "
        "are counted in race_unknown)",
    )
    manifest.record_filtered(
        year,
        counts.duplicate_total_rows,
        "race_eth_and_sex_all_rows_duplicate_the_none_request (cross-checked)",
    )
    manifest.record_filtered(year, skipped, "not_georgia_or_a_county")
    residual = topic.causes.residual if topic.causes else None
    derived = manifest.notes.setdefault("derived_rows", {})
    derived[str(year)] = {
        RACE_UNKNOWN: counts.race_unknown_rows,
        **({residual: counts.residual_rows} if residual else {}),
        "population_rows_read": counts.population_rows,
    }


class CodeTally:
    """OASIS rate codes over the years: per year (manifest ``source_nulls``)
    and in total (``code_totals``, which :func:`rate_null_meaning` words),
    plus the crude rates :func:`check_crude_rate` reproduced."""

    def __init__(self, measures: RateMeasures) -> None:
        self.rate_cols = list(measures.rate_cols)
        self.by_year: dict[str, dict[str, dict[str, int]]] = {
            c: {} for c in self.rate_cols
        }
        self.totals: dict[str, Counter] = {c: Counter() for c in self.rate_cols}
        self.crude_rows = 0

    def add(self, frame: pl.DataFrame) -> None:
        for col, per_year in code_counts_by_year(frame, self.rate_cols).items():
            self.by_year[col].update(per_year)
        for col, codes in code_counts(frame, self.rate_cols).items():
            self.totals[col].update(codes)

    def codes(self) -> dict[str, dict[str, int]]:
        """``{rate column: {code: rows}}`` over all years, codes ascending."""
        return {
            col: {k: int(v) for k, v in sorted(c.items(), key=lambda kv: int(kv[0]))}
            for col, c in self.totals.items()
        }

    def record(self, manifest: TransformManifest) -> dict[str, dict[str, int]]:
        """Notes ``source_nulls``, ``crude_rate_reproduced_rows`` and
        ``code_totals``; returns the totals."""
        manifest.add_note("source_nulls", self.by_year)
        manifest.add_note("crude_rate_reproduced_rows", self.crude_rows)
        codes = self.codes()
        manifest.add_note("code_totals", codes)
        return codes


def finish_year(
    topic: RateTopic, frame: pl.DataFrame, tally: CodeTally
) -> pl.DataFrame:
    """One year's rows (from :func:`build_year` and :func:`attach_geography`,
    with ``year``) as gold.

    Counts must be whole and never coded or NULL (OASIS publishes every count
    in the modules checked so far; the residuals and the prose rely on it, so
    the run stops otherwise). Rate codes are tallied, crude rates proved,
    the ``__code`` columns dropped; then the gold layout (harmonize), the
    collision guard, the dedup and geography nulling. Every key includes
    ``year``, so the guard and dedup per year are the full checks. Dedup
    tie-break: a no-op by construction (each key is built once); were a key
    ever repeated, the row with the larger (published) count is kept.
    """
    count = topic.measures.count_col
    fraction = frame.filter(
        pl.col(count).is_not_null() & (pl.col(count) != pl.col(count).round(0))
    )
    if fraction.height:
        raise ValueError(f"non-integer {count}: {fraction.head()}")
    coded = frame.filter(pl.col(count + CODE).is_not_null()).height
    nulls = frame[count].null_count()
    if coded or nulls:
        raise ValueError(
            f"{coded} coded / {nulls} NULL {count}: the prose says OASIS "
            "publishes every count; revisit it."
        )
    tally.add(frame)
    tally.crude_rows += check_crude_rate(frame, topic.measures)
    frame = frame.drop([c + CODE for c in topic.measures.columns.values()])
    frame = frame.with_columns(pl.col(count).cast(pl.Int64))
    columns = topic.standard_columns
    (frame,) = harmonize_columns([frame.select(columns)], columns, topic.target_types)
    assert_no_natural_key_collisions(
        frame, natural_keys=topic.natural_keys, metric_cols=topic.metric_columns
    )
    frame = deduplicate_by_levels(frame, topic.dedup_keys, sort_col=count)
    return null_aggregate_geography(
        frame,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def build_gold(
    topic: RateTopic, years: Sequence[int], manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """Every year read, checked and finished before the next is read.

    Per year: :func:`build_year` (one response in memory at a time; summary
    rows, identities, residuals, population, decision 7),
    :func:`attach_geography`, :func:`record_year`, :func:`finish_year`. Only
    the finished gold rows of earlier years stay in memory. Writes the notes
    ``summary_row_checks`` and the :class:`CodeTally` notes. Returns the gold
    frame (the years concatenated without a rechunk, so no second copy) and
    the code totals per rate column.
    """
    rules = page_rules(topic.bronze_dir, topic.module)
    fips = county_fips_map(topic.bronze_dir)
    checks: dict[str, int] = {}
    tally = CodeTally(topic.measures)
    parts = []
    for year in years:
        frame, counts = build_year(topic, year, manifest, rules, checks)
        frame, skipped = attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        record_year(manifest, topic, year, counts, skipped)
        part = finish_year(topic, frame, tally)
        logger.info(
            f"{year}: {part.height:,} rows from {len(counts.files)} responses "
            f"({counts.bronze_rows:,} decoded rows)"
        )
        parts.append(part)
        del frame, part
        gc.collect()
    manifest.add_note("summary_row_checks", checks)
    codes = tally.record(manifest)
    return pl.concat(parts, how="vertical", rechunk=False), codes


def export_by_year(
    gold: pl.DataFrame, gold_dir: Path, topic: RateTopic, years: Sequence[int]
) -> None:
    """``export_to_parquet`` one year at a time.

    It sorts the whole frame it gets (a full copy); every file is one year's,
    so the bytes are the same as one call (checked on the pilot's 52 files),
    at a year's memory.
    """
    for year in years:
        export_to_parquet(
            gold.filter(pl.col("year") == year),
            gold_dir,
            topic.standard_columns,
            detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
        )


# =============================================================================
# Population (OASIS population module)
# =============================================================================


def read_population(year: int, checks: dict[str, int]) -> tuple[pl.DataFrame, int]:
    """OASIS's population for each place and platform group (all ages).

    The crude rates' denominators: :func:`check_crude_rate` proves it.
    ``race_unknown`` has none. Also checks that the seven race groups'
    populations add to the total and male + female does (OASIS's population
    has no unknown race, ethnicity or sex), so ``num_population`` partitions
    like the counts. Returns the frame and the population rows read.
    """
    rules = page_rules(POPULATION_DIR, POPULATION_MODULE)
    cols = {POPULATION_MEASURE: POPULATION_COL}
    read = 0
    parts = []
    for breakdown in BREAKDOWNS:
        (path,) = response_files(
            POPULATION_DIR, POPULATION_MODULE, year, breakdown, None
        )
        frame, _ = decode_file(path, rules, cols, year=year)
        read += frame.height
        coded = frame.filter(pl.col(POPULATION_COL + CODE).is_not_null())
        if coded.height:
            raise ValueError(f"{path.name}: coded population cells {coded.head(5)}")
        frame = frame.filter(~pl.col("is_summary")).drop(
            "is_summary", POPULATION_COL + CODE
        )
        if breakdown == "none":
            parts.append(frame.with_columns(pl.lit("all").alias("demographic")))
        elif breakdown == "race-eth":
            parts.append(race_eth_rows(frame).filter(pl.col("demographic") != "all"))
        else:
            parts.append(sex_rows(frame).filter(pl.col("demographic") != "all"))
    pop = pl.concat([p.select(GEO, "demographic", POPULATION_COL) for p in parts])
    wide = pop.pivot(on="demographic", index=GEO, values=POPULATION_COL)
    bad = wide.filter(
        (pl.sum_horizontal(KNOWN_RACE_GROUPS) != pl.col("all"))
        | (pl.sum_horizontal(SEX_GROUPS) != pl.col("all"))
    )
    if bad.height:
        raise ValueError(
            f"{year}: population groups do not add to the total: {bad.head()}"
        )
    checks["population_groups_add_to_total"] = (
        checks.get("population_groups_add_to_total", 0) + wide.height
    )
    return pop.with_columns(pl.col(POPULATION_COL).cast(pl.Int64)), read


# =============================================================================
# No rate on no population (decision 7)
# =============================================================================


def mask_no_population_rates(
    frame: pl.DataFrame, measures: RateMeasures, where: str
) -> tuple[pl.DataFrame, dict[str, int], int]:
    """NULL both rates wherever ``num_population`` is 0 (decision 7).

    OASIS shows such a group's rates as 0 (its ``null``, zero); a rate on no
    population is undefined. The count is left as published. Stops the run,
    masking nothing, if a row with no population carries a published rate
    beside events (or a coded or NULL count), or a published rate other
    than 0: neither is OASIS's zero display. Rows with events and no
    population whose rates OASIS codes (``-2``, already NULL) are counted,
    not masked; their codes stay in the ``__code`` columns. Rows without a
    population (``race_unknown``) are untouched.

    Returns the frame, the cells NULLed per rate column, and the rows with
    events and no population.
    """
    count = measures.count_col
    rates = measures.rate_cols
    no_pop = pl.col(POPULATION_COL) == 0
    published = pl.any_horizontal([pl.col(c).is_not_null() for c in rates])
    zero_display = (pl.col(count) == 0) & pl.all_horizontal(
        [pl.col(c).is_null() | (pl.col(c) == 0) for c in rates]
    )
    unexpected = frame.filter(no_pop & published & ~zero_display.fill_null(False))
    if unexpected.height:
        raise ValueError(
            f"{where}: {unexpected.height} rows with no population carry a "
            f"published rate beside events or a rate other than 0; not masked, "
            f"report it: {unexpected.head(5)}"
        )
    masked = {
        c: int(frame.select((no_pop & pl.col(c).is_not_null()).sum()).item() or 0)
        for c in rates
    }
    with_events = int(frame.select((no_pop & (pl.col(count) > 0)).sum()).item() or 0)
    frame = frame.with_columns(
        [pl.when(no_pop).then(None).otherwise(pl.col(c)).alias(c) for c in rates]
    )
    return frame, masked, with_events


def record_no_population_mask(
    manifest: TransformManifest, year: int, counts: YearCounts
) -> None:
    """One masked-value event per rate column and year, and the events note."""
    for col, n in counts.no_population_masked.items():
        manifest.record_masked(col, n, NO_POPULATION_REASON, years=[year])
    if counts.no_population_with_events:
        manifest.notes.setdefault(NO_POPULATION_EVENTS_NOTE, {})[str(year)] = (
            counts.no_population_with_events
        )


def no_population_masked(
    manifest: TransformManifest, measures: RateMeasures
) -> dict[str, int]:
    """Cells NULLed by decision 7 per rate column, from the manifest's events
    (what :func:`rate_null_meaning` quotes as ``no_population=``)."""
    out = dict.fromkeys(measures.rate_cols, 0)
    for event in manifest.masked_values:
        if event["reason"] == NO_POPULATION_REASON and event["column"] in out:
            out[event["column"]] += int(event["count"])
    return out


def no_population_check(measures: RateMeasures) -> dict:
    """Contract quality check keeping decision 7 enforced: no rate on a row
    with no population."""
    crude, adjusted = measures.crude_col, measures.adjusted_col
    return {
        "name": "no_rate_without_population",
        "description": (
            f"No rate where the group has no residents ({POPULATION_COL} 0): "
            "OASIS shows 0 there, which is undefined, so both rates are NULL "
            "(our mask)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {POPULATION_COL} = 0 AND "
            f"({crude} IS NOT NULL OR {adjusted} IS NOT NULL)"
        ),
        "mustBe": 0,
    }


# =============================================================================
# Race rows where race or ethnicity is mostly unknown (Shane, 2026-10-29)
# =============================================================================

# Decision 3: where more than this share of a place-year's events has unknown
# race or ethnicity, the known race groups' figures for that place-year are
# NULL. OASIS's own threshold for missing birth items (its -4 code).
UNKNOWN_RACE_SHARE_MAX = 0.20
UNKNOWN_RACE_REASON = (
    "race or ethnicity unknown for more than 20% of the place-year's events "
    "(race_unknown / all on the topic's place-year total): each known race "
    "group's count and rate are NULL, row and population kept (our mask)"
)
UNKNOWN_RACE_NOTE = "unknown_race_masked_place_years"
UNKNOWN_RACE_SENTENCE = (
    "Where race or ethnicity is unknown for more than 20% of a place-year's "
    "{events} (race_unknown / all), the race groups' counts and rates for that "
    "place and year are NULL (our mask, OASIS's own 20% threshold for missing "
    "items): each group's count would miss its share of the unknowns, so its "
    "rate runs low and its trend follows the recording, not the group. The "
    "all, sex and race_unknown rows are kept, so the unknown share stays "
    "visible."
)


def unknown_race_shares(
    frame: pl.DataFrame,
    *,
    count: str,
    total: pl.Expr | None = None,
    keys: Sequence[str] = ("year", "county_fips"),
) -> pl.DataFrame:
    """Each place-year's unknown share: ``race_unknown`` ÷ ``all`` of ``count``.

    ``total`` selects the rows holding the topic's place-year total (for
    example ``pl.col("cause") == "all"``); every one of ``keys`` and
    ``demographic`` must then identify one row. Place-years whose
    ``race_unknown`` or ``all`` count is NULL, or whose total is 0, get a NULL
    share (never masked). Returns ``keys`` + ``unknown_share``.
    """
    rows = frame.filter(pl.col("demographic").is_in(["all", RACE_UNKNOWN]))
    if total is not None:
        rows = rows.filter(total)
    dupes = rows.group_by([*keys, "demographic"]).len().filter(pl.col("len") > 1)
    if dupes.height:
        raise ValueError(
            f"unknown_race_shares: {dupes.height} place-years have more than one "
            f"total row; narrow `total`: {dupes.head(5)}"
        )
    wide = rows.group_by(list(keys)).agg(
        pl.col(count).filter(pl.col("demographic") == "all").first().alias("_all"),
        pl.col(count)
        .filter(pl.col("demographic") == RACE_UNKNOWN)
        .first()
        .alias("_unknown"),
    )
    return wide.select(
        *keys,
        pl.when(pl.col("_all") > 0)
        .then(pl.col("_unknown") / pl.col("_all"))
        .otherwise(None)
        .alias("unknown_share"),
    )


def mask_unknown_race(
    frame: pl.DataFrame,
    shares: pl.DataFrame,
    *,
    columns: Sequence[str],
    keys: Sequence[str] = ("year", "county_fips"),
    threshold: float = UNKNOWN_RACE_SHARE_MAX,
) -> tuple[pl.DataFrame, pl.DataFrame, dict[str, dict[int, int]]]:
    """NULL ``columns`` on the known race groups' rows of every place-year
    whose ``unknown_share`` (from :func:`unknown_race_shares`, or a topic's
    own definition with the same shape) is above ``threshold``.

    The ``all``, sex and ``race_unknown`` rows are never touched, and neither
    is any column not named (keep ``num_population``). Georgia rows (NULL
    ``county_fips``) are matched like any other place.

    Returns the frame, the masked place-years (``keys`` + ``unknown_share``),
    and the cells NULLed per column and year (non-NULL before the mask).
    """
    over = shares.filter(pl.col("unknown_share") > threshold)
    flag = "_unknown_race_mask"
    marked = frame.join(
        over.select(*keys, pl.lit(True).alias(flag)),
        on=list(keys),
        how="left",
        nulls_equal=True,
    )
    hit = pl.col(flag).fill_null(False) & pl.col("demographic").is_in(KNOWN_RACE_GROUPS)
    cells: dict[str, dict[int, int]] = {}
    for col in columns:
        per_year = (
            marked.filter(hit & pl.col(col).is_not_null())
            .group_by("year")
            .len()
            .sort("year")
        )
        cells[col] = {int(y): int(n) for y, n in per_year.iter_rows()}
    masked = marked.with_columns(
        [pl.when(hit).then(None).otherwise(pl.col(c)).alias(c) for c in columns]
    ).drop(flag)
    if masked.height != frame.height:
        raise ValueError("mask_unknown_race changed the row count")
    return masked.select(frame.columns), over.sort(list(keys)), cells


def record_unknown_race_mask(
    manifest: TransformManifest,
    over: pl.DataFrame,
    cells: Mapping[str, Mapping[int, int]],
) -> None:
    """One masked-value event per column (with its years), and the masked
    place-years per year in a manifest note."""
    for col, per_year in cells.items():
        total = sum(per_year.values())
        manifest.record_masked(col, total, UNKNOWN_RACE_REASON, years=list(per_year))
    if over.height:
        manifest.notes[UNKNOWN_RACE_NOTE] = {
            str(y): int(n)
            for y, n in over.group_by("year").len().sort("year").iter_rows()
        }


def unknown_race_check(
    count: str,
    columns: Sequence[str],
    *,
    total_where: str = "TRUE",
    threshold: float = UNKNOWN_RACE_SHARE_MAX,
) -> dict:
    """Contract quality check keeping decision 3 enforced: no known race
    group's figure where the place-year's unknown share (``race_unknown`` ÷
    ``all`` of ``count`` on the rows ``total_where`` selects) is above
    ``threshold``. For topics that measure the share as
    :func:`unknown_race_shares` does."""
    groups = ", ".join(f"'{g}'" for g in KNOWN_RACE_GROUPS)
    published = " OR ".join(f"f.{c} IS NOT NULL" for c in columns)
    return {
        "name": "race_groups_masked_where_race_mostly_unknown",
        "description": (
            f"No race group's figures where race or ethnicity is unknown for "
            f"more than {threshold:.0%} of the place-year's total (our mask)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} f JOIN ("
            f"SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {count} END) AS t_all, "
            f"MAX(CASE WHEN demographic = '{RACE_UNKNOWN}' THEN {count} END) "
            f"AS t_unknown FROM {{object}} WHERE {total_where} "
            "GROUP BY year, county_fips) t ON f.year = t.year AND "
            "f.county_fips IS NOT DISTINCT FROM t.county_fips "
            f"WHERE t.t_all > 0 AND t.t_unknown > {threshold} * t.t_all "
            f"AND f.demographic IN ({groups}) AND ({published})"
        ),
        "mustBe": 0,
    }


# =============================================================================
# Geography, codes, crude-rate proof
# =============================================================================


def county_fips_map(bronze_dir: Path) -> dict[str, str]:
    """County name -> FIPS from the page's ``geographies.json``, cross-checked.

    Every one of the 159 counties must be there, and each FIPS must name the
    same county in the counties dimension. Georgia and Rural / Non-Rural are
    not counties (OASIS lists Rural with Appling's FIPS).
    """
    geos = json.loads((bronze_dir / "config" / "data" / "geographies.json").read_text())
    entries = {
        g["value"]: g["fips"]
        for g in geos["Counties"]
        if g["value"] not in (STATE, "Rural", "Nonrural")
    }
    dim = load_counties_dimension()
    names = dict(zip(dim["county_fips"], dim["county_name"], strict=True))
    wrong = {n: f for n, f in entries.items() if names.get(f) != n}
    if wrong or len(entries) != dim.height:
        raise ValueError(
            f"geographies.json vs counties dimension: {len(entries)} counties, "
            f"mismatched {wrong}"
        )
    return entries


def attach_geography(
    frame: pl.DataFrame, fips: dict[str, str]
) -> tuple[pl.DataFrame, int]:
    """``Geography`` -> ``county_fips`` / ``tract_geoid`` / ``detail_level``.

    Georgia is the state row (both keys NULL); anything else that is not a
    county (Rural, Non-Rural, Unknown Georgia County) is dropped and counted.
    """
    known = frame[GEO].is_in([STATE, *fips])
    skipped = int((~known).sum())
    out = frame.filter(known).with_columns(
        pl.col(GEO).replace_strict(fips, default=None).alias("county_fips"),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.when(pl.col(GEO) == STATE)
        .then(pl.lit("state"))
        .otherwise(pl.lit("county"))
        .alias("detail_level"),
    )
    return out.drop(GEO), skipped


def code_counts(
    frame: pl.DataFrame, columns: Sequence[str]
) -> dict[str, dict[str, int]]:
    """OASIS cell codes on the gold rows: ``{column: {code: rows}}``."""
    out: dict[str, dict[str, int]] = {}
    for col in columns:
        vc = frame.filter(pl.col(col + CODE).is_not_null())[col + CODE].value_counts()
        out[col] = {str(k): int(v) for k, v in sorted(vc.iter_rows())}
    return out


def code_counts_by_year(frame: pl.DataFrame, columns: Sequence[str]) -> dict:
    """``{column: {year: {code: rows}}}`` for the manifest's ``source_nulls``."""
    out: dict[str, dict[str, dict[str, int]]] = {}
    for col in columns:
        sub = (
            frame.filter(pl.col(col + CODE).is_not_null())
            .group_by("year", col + CODE)
            .len()
        )
        per: dict[str, dict[str, int]] = {}
        for year, code, n in sorted(sub.iter_rows()):
            per.setdefault(str(year), {})[str(code)] = int(n)
        out[col] = per
    return out


def check_crude_rate(frame: pl.DataFrame, measures: RateMeasures) -> int:
    """Stop unless count / population x per = every published crude rate.

    Proves the population column is the crude rate's denominator (decision
    5), so ``pooled_rates`` is true. Every published crude rate has a
    population above 0 (decision 7 NULLs OASIS's 0 on no population; the
    run stops on any left). Returns the rows checked.
    """
    count, crude = measures.count_col, measures.crude_col
    rows = frame.filter(pl.col(crude).is_not_null())
    no_pop = rows.filter(pl.col(POPULATION_COL).fill_null(0) <= 0)
    if no_pop.height:
        raise ValueError(
            f"crude rate on {no_pop.height} rows without a population "
            f"(mask_no_population_rates not applied?): {no_pop.head(5)}"
        )
    calc = pl.col(count) * measures.per / pl.col(POPULATION_COL)
    bad = rows.filter(
        (calc - pl.col(crude)).abs() > 1e-6 * pl.max_horizontal(1.0, pl.col(crude))
    )
    if bad.height:
        raise ValueError(
            f"crude rate is not count / population on {bad.height} rows: {bad.head(5)}"
        )
    return rows.height


def state_pin(year: int, demographic: str, cause: str | None = "all", **values) -> dict:
    """A pin on Georgia's row for :func:`assert_pins` (``cause=None`` for a
    topic without causes)."""
    keys = {"county_fips": None, "year": year, "demographic": demographic}
    return keys | ({"cause": cause} if cause is not None else {}) | values


def assert_pins(
    gold: pl.DataFrame, pins: Sequence[dict], measures: RateMeasures
) -> None:
    """Stop the run unless each pinned row has its documented values.

    A pin is ``{"county_fips": ... | None, "year", "demographic", "cause"?,
    <col>: value, ...}``; rate values are compared rounded to OASIS's one
    decimal, counts exactly.
    """
    for pin in pins:
        keys = {k: v for k, v in pin.items() if k in ("year", "demographic", "cause")}
        cond = pl.lit(True)
        for k, v in keys.items():
            cond = cond & (pl.col(k) == v)
        fips = pin["county_fips"]
        cond = cond & (
            pl.col("county_fips").is_null()
            if fips is None
            else pl.col("county_fips") == fips
        )
        rows = gold.filter(cond)
        if rows.height != 1:
            raise ValueError(f"pin {pin}: {rows.height} rows")
        row = rows.row(0, named=True)
        for col, want in pin.items():
            if col in keys or col == "county_fips":
                continue
            got = row[col]
            if col in measures.rate_cols:
                got = None if got is None else round(got, 1)
            if got != want:
                raise ValueError(f"pin {pin}: {col} is {got}, documented {want}")


# =============================================================================
# Shared prose (every OASIS rate topic)
# =============================================================================

SOURCE = (
    "Georgia Department of Public Health, Office of Health Indicators for "
    "Planning (OHIP), OASIS Data Table Tool"
)
SOURCE_URL_ROOT = "https://oasis.state.ga.us/dtt/"
POPULATION_SOURCE = (
    "population: OASIS population module (Census Bureau estimates as OASIS "
    "publishes them)"
)

AGE_ADJUSTED_SENTENCE = (
    "Age-adjusted rates are OASIS's: weighted averages of age-specific rates "
    "with the year 2000 U.S. standard million as weights, so places and groups "
    "with different age mixes compare fairly; they never add or average across "
    "rows."
)
SUPPRESSION_SENTENCE = (
    "OASIS publishes every count, however small, and withholds rates based on "
    "1-4 events (NULL here); the platform adds no suppression of its own and "
    "never recomputes a withheld rate."
)
RACE_SENTENCE = (
    "Race groups follow the platform convention from OASIS's race x ethnicity "
    "cross: hispanic is Hispanic of any race; white, black, asian, "
    "native_american (American Indian or Alaska Native), pacific_islander "
    "(Native Hawaiian or Other Pacific Islander) and multiracial are "
    "non-Hispanic. race_unknown is our calculation, the total minus those "
    "seven (unknown ethnicity, or non-Hispanic of unknown race), so the race "
    "groups add up to all; it has no population and so no rate."
)


def population_sentence(
    count_col: str = "num_deaths", *, per: int = 100_000, qualifier: str = ""
) -> str:
    """:data:`POPULATION_SENTENCE` for a topic whose count column is
    ``count_col`` (the hospital and ER topics' local copies); ``qualifier``
    follows "each published crude rate" (e.g. ``", in every setting"``)."""
    return (
        f"{POPULATION_COL} is OASIS's own population (its population module) "
        "for the place, year and group, the denominator of every crude rate "
        f"({count_col} / {POPULATION_COL} x {per:,} reproduces each published "
        f"crude rate{qualifier}); the race groups' populations add to all, as "
        "do male and female."
    )


def no_population_sentence(*, adjusted_coded: bool = False) -> str:
    """:data:`NO_POPULATION_SENTENCE`, or (``adjusted_coded``) its wording for
    modules where OASIS codes the age-adjusted rate itself (``-2``) on a group
    with no residents and shows only the crude rate as 0, so decision 7 masks
    the crude rate alone (the hospital and ER modules)."""
    shows = (
        "OASIS shows a crude rate of 0 there (and withholds the age-adjusted "
        "rate itself)"
        if adjusted_coded
        else "OASIS shows 0 there"
    )
    return (
        f"A group with no residents in a place ({POPULATION_COL} 0) has no rate "
        f"(NULL): {shows}, but a rate on no population is undefined and would "
        "rank as the lowest (our mask; the count stays 0)."
    )


POPULATION_SENTENCE = population_sentence()
NO_POPULATION_SENTENCE = no_population_sentence()
NOT_SERVED_SENTENCE = (
    "Not served: OASIS's SES-vulnerability rows (its SES 'rates' divide by the "
    "whole place's population), age and education breakdowns, and the "
    "significance-flag and percent measures."
)


def rate_null_meaning(
    codes: dict[str, int],
    *,
    adjusted: bool,
    residual: str | None,
    event: str,
    no_population: int = 0,
) -> str:
    """``null_meaning`` of a rate column, worded from the codes present.

    ``no_population``: the column's cells NULLed by decision 7 (from
    :func:`no_population_masked`); worded only when above 0. The masked
    rows are those with no residents *and* no events: a row with population
    0 and an event keeps OASIS's own ``-2`` (17 such rows in Georgia
    Rankable, one death each), listed with the codes.
    """
    parts = []
    for code in sorted((int(c) for c in codes), reverse=True):
        reason = RATE_CODE_REASONS.get(code)
        if reason is None:
            raise ValueError(f"no wording for OASIS code {code}")
        if adjusted and code in ADJUSTED_CODE_NOTES:
            reason += ADJUSTED_CODE_NOTES[code]
        parts.append(f"{reason} (code {code}, {codes[str(code)]:,} rows)")
    if no_population:
        parts.append(
            f"no residents in the group (population 0) and no {event}, where "
            "OASIS shows 0: a rate on no population is undefined (our mask, "
            f"{no_population:,} rows)"
        )
    text = "No rate: " + "; ".join(parts) + " (row counts are totals over all years)."
    text += (
        " race_unknown rows never have one (there is no population for unknown "
        "race or ethnicity)."
    )
    if residual:
        text += (
            f" {residual} rows are our residual of {event} only; OASIS "
            "publishes no rate for them."
        )
    if adjusted:
        text += " Never recompute a withheld rate from the counts."
    return text


# =============================================================================
# Death cause topics (mortality module): shared measures, pins and prose
# =============================================================================

DEATH_MEASURES = RateMeasures(
    count="Deaths",
    crude="Death Rate",
    adjusted="Age-Adjusted Death Rate",
    count_col="num_deaths",
    crude_col="death_rate_per_100k",
    adjusted_col="age_adjusted_death_rate_per_100k",
)
_DEATHS = DEATH_MEASURES.count_col
_DEATH_RATE = DEATH_MEASURES.crude_col
_AA_DEATH_RATE = DEATH_MEASURES.adjusted_col

# Every cause list's `all` row is every death (each topic's review checked it
# against the others in every place, year and group), so these all-causes
# pins hold in each: Georgia 2024 and Cobb 2024, the catalog's probes
# (docs/health-data-sources.md, OASIS). Rates compare at OASIS's 0.1.
ALL_CAUSES_DEATH_PINS: list[dict] = [
    state_pin(
        2024, "all", **{_DEATHS: 96_886, _DEATH_RATE: 864.7, _AA_DEATH_RATE: 762.2}
    ),
    {
        "county_fips": "13067",
        "year": 2024,
        "demographic": "all",
        "cause": "all",
        _DEATHS: 4_952,
    },
]

# Breaks in the smaller race groups' series (all-cause rows, Georgia, as OASIS
# publishes them) that race_break_death_prose quotes (the pilot's
# data-review-claude Fix 2): a re-pull that moves one stops the run.
RACE_BREAK_DEATH_PINS: list[dict] = [
    state_pin(2007, "multiracial", **{_DEATHS: 10}),
    state_pin(2008, "multiracial", **{_DEATHS: 253}),
    state_pin(2009, "multiracial", **{_DEATHS: 8}),
    state_pin(2012, "multiracial", **{_DEATHS: 325}),
    state_pin(2024, "multiracial", **{_AA_DEATH_RATE: 102.2}),
    state_pin(2005, "native_american", **{_AA_DEATH_RATE: 1227.8}),
    state_pin(2008, "native_american", **{_AA_DEATH_RATE: 89.3}),
    state_pin(2005, "asian", **{_DEATHS: 404}),
    state_pin(2006, "asian", **{_DEATHS: 191}),
    state_pin(2007, "asian", **{_DEATHS: 417}),
]
# The first year from which no break is quoted (multiracial still jumps from
# 2014 to 2015, and settles from 2015). A topic's short lead inside Data
# Talk's cut names it ("... recording breaks before 2015, not trends.").
RACE_BREAKS_STABLE_FROM = 2015


def race_break_death_facts(gold: pl.DataFrame) -> dict:
    """The ranges :func:`race_break_death_prose` quotes, from Georgia's
    all-cause rows (put them in the topic's ``prose_facts``)."""
    by_group = gold.filter(
        pl.col("county_fips").is_null() & (pl.col("cause") == "all")
    ).select("year", "demographic", _DEATHS)

    def _deaths(demographic: str, first: int, last: int | None = None) -> pl.Series:
        years = pl.col("year") >= first
        if last is not None:
            years = years & (pl.col("year") <= last)
        return by_group.filter((pl.col("demographic") == demographic) & years)[_DEATHS]

    multiracial_early = _deaths("multiracial", FIRST_YEAR, 2007)
    unknown_early = _deaths(RACE_UNKNOWN, FIRST_YEAR, 2006)
    return {
        "multiracial_deaths_2000_2007": [
            multiracial_early.min(),
            multiracial_early.max(),
        ],
        "race_unknown_deaths_2000_2006": [unknown_early.min(), unknown_early.max()],
        "race_unknown_deaths_max_since_2007": _deaths(RACE_UNKNOWN, 2007).max(),
    }


def race_break_death_prose(f: dict) -> str:
    """:data:`RACE_SENTENCE`, Hispanic under-reporting, and the race series
    breaks with their pinned figures (``f``: :func:`race_break_death_facts`).
    Long: it belongs after Data Talk's cut, behind a short lead."""
    pin = {(p["year"], p["demographic"]): p for p in RACE_BREAK_DEATH_PINS}
    mr_lo, mr_hi = f["multiracial_deaths_2000_2007"]
    ru_lo, ru_hi = f["race_unknown_deaths_2000_2006"]
    all_races = ALL_CAUSES_DEATH_PINS[0][_AA_DEATH_RATE]
    stable = RACE_BREAKS_STABLE_FROM
    return (
        f"{RACE_SENTENCE} Hispanic ethnicity is under-reported on death "
        "certificates, so hispanic counts and rates may be low. The smaller race "
        "groups' series break in ways that look like changes in how race was "
        "recorded, not in mortality (our reading): Georgia's multiracial deaths "
        f"were {mr_lo}-{mr_hi} a year in 2000-2007, then "
        f"{pin[(2008, 'multiracial')][_DEATHS]} in 2008, "
        f"{pin[(2009, 'multiracial')][_DEATHS]} in 2009 and "
        f"{pin[(2012, 'multiracial')][_DEATHS]} in 2012; native_american's "
        "age-adjusted rate fell from "
        f"{pin[(2005, 'native_american')][_AA_DEATH_RATE]:,} (2005) to "
        f"{pin[(2008, 'native_american')][_AA_DEATH_RATE]:,} (2008); asian deaths "
        f"went {pin[(2005, 'asian')][_DEATHS]}, {pin[(2006, 'asian')][_DEATHS]}, "
        f"{pin[(2007, 'asian')][_DEATHS]} in 2005-2007; and {ru_lo:,}-{ru_hi:,} "
        "deaths a year in 2000-2006 are race_unknown (mostly unknown "
        f"ethnicity), against at most {f['race_unknown_deaths_max_since_2007']:,} "
        "since, so the non-Hispanic groups are undercounted then. Multiracial "
        "rates stay far below every other group's (Georgia 2024, all causes: "
        f"{pin[(2024, 'multiracial')][_AA_DEATH_RATE]} against {all_races} for "
        "all races), probably because death certificates record more than one "
        "race far less often than population estimates do (our reading): don't "
        "compare them with other groups, and don't read the small groups' "
        f"changes before {stable} as trends."
    )


# Dementia coding shift, 2014-2016 (caveat decided by Shane, 2026-10-28; the
# Detailed review's Judgment Call 1). alzheimers_disease (G30) is the same
# series in every cause list; each topic pins and words the counterpart its
# list shows (unspecified dementia's category, or the residual holding it).
# Georgia, all groups, in DEMENTIA_SHIFT_YEARS.
DEMENTIA_SHIFT_YEARS = (2013, 2016)
DEMENTIA_SHIFT_ALZHEIMERS = (2_042, 4_017)


def dementia_shift_pins(counterparts: Mapping[str, tuple[int, int]]) -> list[dict]:
    """Pins of Georgia's deaths in :data:`DEMENTIA_SHIFT_YEARS` for
    ``alzheimers_disease`` and each counterpart cause (cause -> the two
    years' deaths)."""
    series = {"alzheimers_disease": DEMENTIA_SHIFT_ALZHEIMERS, **counterparts}
    return [
        state_pin(year, "all", cause, **{_DEATHS: n})
        for cause, values in series.items()
        for year, n in zip(DEMENTIA_SHIFT_YEARS, values, strict=True)
    ]


def dementia_shift_lead() -> str:
    """The caveat's first clause; the topic continues it with ``, while ...``
    (its counterpart) and ends the sentence. After Data Talk's cut."""
    (first, last), (before, after) = DEMENTIA_SHIFT_YEARS, DEMENTIA_SHIFT_ALZHEIMERS
    return (
        f"Dementia deaths moved between causes in {first + 1}-{last} (our "
        "reading: a change in how they were coded, not in how many people "
        f"died): Georgia's alzheimers_disease nearly doubled, from {before:,} in "
        f"{first} to {after:,} in {last}"
    )


# The second dementia move, 2014-2025 (dementia_deaths' data-review-claude
# Fix 1; Shane asked the cause and YPLL topics to caveat it too, 2026-10-29):
# deaths also moved into senile degeneration of the brain (G31.1) while
# alzheimers_disease and unspecified dementia fell; the three together held
# steady. Only dementia_deaths lists G31.1 on its own, and its transform pins
# DEMENTIA_SECOND_MOVE_SENILE and the Alzheimer's rates
# (tests/test_health_oasis_dementia_caveat.py keeps the two in step). A cause
# topic pins alzheimers_disease's age-adjusted rate (the same series in every
# list) and the deaths of the cause that holds G31.1 in its own list.
# Georgia, all groups.
DEMENTIA_SECOND_MOVE_YEARS = (2013, 2025)
DEMENTIA_SECOND_MOVE_SENILE = (5, 3_947)  # G31.1 deaths in those years
DEMENTIA_SECOND_MOVE_RATE_YEARS = (2018, 2025)
DEMENTIA_SECOND_MOVE_ALZHEIMERS_RATE = (47.8, 30.9)  # age-adjusted, per 100,000


def dementia_second_move_pins(
    holders: Mapping[str, tuple[int, int]] | None = None,
) -> list[dict]:
    """Pins of :func:`dementia_second_move_sentence`: alzheimers_disease's
    age-adjusted rate in :data:`DEMENTIA_SECOND_MOVE_RATE_YEARS`, and Georgia's
    deaths in :data:`DEMENTIA_SECOND_MOVE_YEARS` of each cause that holds
    G31.1 in the topic's list (``holders``: cause -> the two years' deaths)."""
    alzheimers = [
        state_pin(year, "all", "alzheimers_disease", **{_AA_DEATH_RATE: rate})
        for year, rate in zip(
            DEMENTIA_SECOND_MOVE_RATE_YEARS,
            DEMENTIA_SECOND_MOVE_ALZHEIMERS_RATE,
            strict=True,
        )
    ]
    held = [
        state_pin(year, "all", cause, **{_DEATHS: n})
        for cause, values in (holders or {}).items()
        for year, n in zip(DEMENTIA_SECOND_MOVE_YEARS, values, strict=True)
    ]
    return alzheimers + held


def dementia_second_move_clause(holder: str, rise: str = "") -> str:
    """The second move's shared middle, from "dementia deaths also moved" to
    the Alzheimer's rate; ``holder`` names the cause of the topic's list that
    holds G31.1, ``rise`` (optional) follows it inside the parentheses."""
    (y0, y1), (s0, s1) = DEMENTIA_SECOND_MOVE_YEARS, DEMENTIA_SECOND_MOVE_SENILE
    (r0, r1) = DEMENTIA_SECOND_MOVE_RATE_YEARS
    (a0, a1) = DEMENTIA_SECOND_MOVE_ALZHEIMERS_RATE
    return (
        f"From {y0 + 1} on, dementia deaths also moved into senile degeneration "
        f"of the brain (G31.1, in {holder} here{rise}): {s0} Georgia deaths in "
        f"{y0}, {s1:,} in {y1} (dementia_deaths), while alzheimers_disease's "
        f"age-adjusted death rate fell from {a0} ({r0}) to {a1} ({r1}) and "
        "unspecified dementia fell too; the three together held steady, so "
        "this is probably coding as well (our reading)"
    )


def dementia_second_move_sentence(
    holder: str, holder_deaths: tuple[int, int] | None = None
) -> str:
    """The second move's caveat for a death cause topic: one sentence, after
    Data Talk's cut, after :func:`dementia_shift_lead`'s. ``holder_deaths``:
    the holder's Georgia deaths in :data:`DEMENTIA_SECOND_MOVE_YEARS` (pinned
    by :func:`dementia_second_move_pins`), quoted when given."""
    y0, y1 = DEMENTIA_SECOND_MOVE_YEARS
    rise = ""
    if holder_deaths is not None:
        h0, h1 = holder_deaths
        rise = f", whose deaths rose from {h0:,} in {y0} to {h1:,} in {y1}"
    return (
        f"{dementia_second_move_clause(holder, rise)}: don't read "
        f"alzheimers_disease or {holder} as a trend after {y0}."
    )


# One-year jumps of a rankable list's residual (all_other_causes): in OASIS
# Detailed the extra deaths are in none of its 15 groups (that topic pins
# them). Why is undocumented; the sentence says so.
RESIDUAL_SPIKE_YEARS = (2008, 2012, 2015)


def residual_spike_pins(residual: str, deaths: Mapping[int, int]) -> list[dict]:
    """Pins of Georgia's residual deaths in each spike year and the years on
    either side (``deaths``: year -> deaths, all of them)."""
    need = {y + d for y in RESIDUAL_SPIKE_YEARS for d in (-1, 0, 1)}
    if set(deaths) != need:
        raise ValueError(f"residual spike pins need years {sorted(need)}")
    return [state_pin(y, "all", residual, **{_DEATHS: n}) for y, n in deaths.items()]


def residual_spike_sentence(residual: str, deaths: Mapping[int, int]) -> str:
    """One sentence on the residual's jumps (figures from the pinned
    ``deaths``; after Data Talk's cut)."""
    excess = [
        deaths[y] - (deaths[y - 1] + deaths[y + 1]) / 2 for y in RESIDUAL_SPIKE_YEARS
    ]
    if min(excess) <= 0:
        raise ValueError(f"{residual}: not a jump in every spike year: {excess}")
    lo, hi = (int(round(x / 100) * 100) for x in (min(excess), max(excess)))
    spikes = [f"{y} ({deaths[y]:,})" for y in RESIDUAL_SPIKE_YEARS]
    return (
        f"Georgia's {residual} jumps for one year in {', '.join(spikes[:-1])} and "
        f"{spikes[-1]}, about {lo:,} to {hi:,} deaths above the average of the "
        "years before and after: in OASIS's Detailed list "
        "(deaths_by_cause_detailed) the extra deaths are in none of its 15 cause "
        "groups, mostly ill-defined or unknown causes (ICD-10 R codes), probably "
        "deaths whose cause was still pending (our reading; OASIS documents no "
        "reason)."
    )
