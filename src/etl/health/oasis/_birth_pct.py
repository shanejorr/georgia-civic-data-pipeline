"""Shared logic for the OASIS Births percent topics: a percent of births.

OASIS's Births page (``dtt_birth``) publishes, beside the number of births,
pairs of measures "N births with X" and "Percent of births with X": low and
very low birthweight and preterm (``birth_outcomes``, built 2026-10-29 with
this module, the worked example), prenatal care (``prenatal_care``), tobacco
use (``maternal_tobacco_use``) and breastfeeding (``breastfeeding``). Each
such topic headlines OASIS's percent as a proportion, with its two counts
beside it. This module holds what they share and ``_births.py`` (reading,
summary cross-checks, the one-way race and mother's-age rows, the race
residual, the race recording break, finishing and export) does not; it reads
through the public functions of ``_births``, ``_rate_topic`` and ``_payer``
and never edits them.

Rows (:class:`BirthPctTopic`): Georgia and its 159 counties x one-way
breakdowns, never crossed (OASIS's requests never cross them): the totals;
``demographic`` (the mother's race: ``all``, seven platform race groups,
``race_unknown``); ``mother_age`` (nine groups); and, optionally, ``payer``
(``_payer.PAYER_CODES``: the principal payer for the delivery recorded on the
birth certificate). Each row has at most one of the three away from ``all``.
A topic with several measures adds a categorical (``category_col``: one row
per measure); a one-measure topic has none.

What the data shows, each checked on every run (the run stops otherwise):

1. **The percent is the group's own births.** OASIS's percent is 100 x the
   measure's count / the births of the same place, year and group, on every
   breakdown (race, mother's age, payer and SES alike: unlike OASIS's payer
   and SES *rates*, which divide by the whole place's population). So
   payer percents are valid and served; SES percents are valid too but stay
   in bronze until the demographics dimension has an SES category (each run
   proves them, :func:`build_year`).
2. **Except where OASIS leaves births out of its denominator.** OASIS's
   birth percents exclude records whose value is unknown (its definitions;
   catalog "Percents exclude unknowns"). Where a year has such records, the
   implied denominator (count x 100 / percent) is the group's births minus
   a whole number of births: a :class:`PercentMeasure` lists those years in
   ``inexact_years``, and :func:`prove_percent` proves every other year
   exact (1e-9) and every listed year's gap whole, at least 1 and at most the
   births. A listed year with no gap, or an unlisted year with one, stops
   the run, so the prose naming them stays true. Where the gap is small
   (birth outcomes: at most 132 of Georgia's births), the topic may keep the
   two counts as the percent's ``metric_component``s and say so; where it is
   large (the prenatal-care measures probably), it should not.
3. **Withheld percents.** OASIS codes the percent ``-5`` exactly on rows
   with 1-4 births with the measure (NULL in gold); ``pct_codes`` lists any
   other code a topic expects (``-4``, too many records missing, on the
   prenatal-care measures). Counts are never coded unless ``count_codes``
   says so (then NULL with the code tallied); births are never coded,
   NULL or fractional.
4. **No births, no percent** (our mask, the form of the rate topics'
   no-population rule for a percent of births): where the group had no
   births at all in the place, OASIS shows a percent of 0 (its ``null``);
   a percent of no births is undefined, so it is NULL, counted per measure
   and year on the manifest (:data:`NO_BIRTHS_REASON`). The run stops if
   such a row has a count or a percent other than 0.
5. **race_unknown** (``_births.add_race_unknown``) carries both counts and
   no percent: OASIS publishes none for it (it mixes unknown ethnicity with,
   2008-2016, non-Hispanic births of unknown race), and a percent computed
   from the counts would be a percent OASIS never showed.
6. **Payer** (when served): the page's payer list is ``_payer``'s pinned
   list; OASIS's All Payors row equals the ``none`` response on every
   measure, and the seven payers add up to it on every count (checked every
   year). The payer is recorded only from 2008 (:data:`PAYER_ERAS`):
   2000-2004 every birth is Medicaid or unknown, 2005-2006 every birth is
   unknown, 2007 is the revised certificate's transition year; Medicare and
   PeachCare have births only in a few years. So (Shane, 2026-10-29) payer
   rows are served only where a payer can be recorded
   (:func:`payers_served`, checked on gold by :func:`check_payer_eras`):
   none before 2008 (decision 5c, matching ``births_by_payer``), Medicare
   only in 2013-2014 and PeachCare only in 2013, 2014 and 2016 (decision
   5a; their dropped rows have 0 births in every place, checked on bronze).
7. **OASIS's 20%-missing rule, per row** (Shane, 2026-10-29, decision 4;
   :func:`mask_missing_share`, run by the topic on finished gold): where more
   than 20% of a row's births have an unknown value for the measure (births
   minus the implied denominator), the percent and its count are NULL, the
   row and ``num_births`` kept; ``race_unknown``'s count is NULL where an
   input of it is. A 0% or withheld percent implies no denominator; in
   known-status mode it is masked too where its breakdown's bound proves it
   over 20% unknown (:func:`bounded_unknown_births`, the orchestrator's
   extension of 2026-10-30), and otherwise stays as published. A 0-of-0
   row (decision 8: no birth of known status, so all of its births are
   unknown) has its count NULL too (the orchestrator's ruling of 2026-10-30,
   round 2: every count over 20% unknown is NULL), tallied apart
   (``zero_of_zero_rows``).
8. **Known-status mode** (``known_status``; prenatal care, tobacco use and
   breastfeeding): the percent divides by births whose item is recorded in
   (nearly) every year, so the proof check is the row's own
   (:func:`_known_status_proof_check`) and the shared wording names that
   denominator; :func:`mask_no_known_status` (``zero_of_zero``) NULLs a 0%
   that OASIS's other rows prove rests on no birth of known status, and
   :func:`mask_missing_share` its count (decision 7).
9. **The race mask by the births share** (Shane, 2026-10-29, decision 3;
   the orchestrator's scope ruling of 2026-10-30; :func:`mask_unknown_race`):
   where ``race_unknown`` is more than 20% of a place-year's births (the
   births topic's rule on the same births), every race group's percent,
   count and ``num_births`` are NULL on every measure, so ``num_births``
   equals the births topic's, NULLs included; ``race_unknown``, the all,
   mother's age and payer rows are kept.
10. **Where a NULL may be** (the 2026-10-30 reviews): the shared checks bound
    every NULL count and birth count to a mask (:func:`births_null_check`,
    :func:`count_null_check`, pinned to the masks' tallies, and
    :func:`bounded_missing_check`), and the add-up prose
    (:func:`add_up_sentence`, the race, mother's age and payer sentences)
    says where the masks break the sums. Where a mask NULLs a part of a sum
    the exact add-up checks skip it; the round-2 reviews' bounded form
    (:func:`_partition_bounded`, :func:`_counties_bounded`) keeps it tested:
    the total minus the published parts lies between 0 and the births the
    NULL parts hold.

What a sibling wires (``birth_outcomes`` is the worked example):

- a :class:`BirthPctTopic` (its :class:`PercentMeasure`s with their
  ``inexact_years``, the category and gold column names, whether payer is
  served, the codes it expects);
- the run: ``_births.check_bronze_years``, ``_births.check_page_mother_ages``,
  :func:`check_page_payers`, :func:`build_gold`, its pins and checks on
  OASIS's figures, then the masks in this order: (``zero_of_zero``)
  :func:`mask_no_known_status`, :func:`mask_unknown_race`,
  :func:`mask_missing_share` (the bound needs every other count), and the
  prose's facts on the served gold; its pins
  (:func:`state_pin`, :func:`county_pin`, :func:`assert_pins`, including
  ``_births.RACE_BREAK_PINS``), :func:`check_payer_eras`, its facts
  (:func:`race_break_facts` for ``_births.race_break_prose``,
  :func:`gap_facts`), ``_births.export_by_year`` with ``topic.layout``;
- the contract: :func:`demographic_column`, :func:`mother_age_column` and
  :func:`payer_column` (with the 20%-missing mask's facts, so the add-up
  sentence is qualified only where it NULLs a count), :func:`percent_column`
  (with the race mask's facts where the counts are its components),
  :func:`count_column`, :func:`births_column` (with the race mask's facts),
  :func:`quality_checks` (with both masks' facts and the years served), and
  the shared sentences (:func:`mother_age_sentence` with the facts).

Not here: what a measure means and its own breaks (the topic's prose and
pins), and whether its counts are the percent's components (decision 2).
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import SimpleNamespace

import polars as pl

from src.etl.health.oasis import _births as bh
from src.etl.health.oasis import _payer as pay
from src.etl.health.oasis import _rate_topic as rt
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# =============================================================================
# Constants
# =============================================================================

GEO = bh.GEO
CODE = bh.CODE
BIRTHS = bh.BIRTHS_COL  # num_births: every live birth of the place and group
MOTHER_AGE = bh.MOTHER_AGE_COL
PAYER_COL = pay.PAYER_COL
WITHHELD = -5  # OASIS: a percent on 1-4 events, suppressed (shown as *)
SES_BREAKDOWN = "ses"
SES_DIM = "SES Vulnerability"
SES_TOTAL = bh.LIST_TOTALS[SES_DIM][0]
NUM_PLACES = 160  # Georgia + 159 counties

# Decision 4: the reason on each masked-value event (and how no_births_masked
# finds them again).
NO_BIRTHS_REASON = (
    "no births to the group in the place (num_births 0): OASIS shows a percent "
    "of 0 (its null, zero), but a percent of no births is undefined; NULL, "
    "counts kept as published (0)"
)

# Decision 6: the payers with births in each year (Georgia's rows; every
# other payer has 0 births in every place). From PAYERS_FROM the revised
# (2003) certificate's payers are recorded; Medicare and PeachCare, which it
# has no box for (our reading), have births only in these years.
MEDICAID_ONLY_TO = 2004  # 2000-2004: Medicaid or unknown
UNKNOWN_ONLY = (2005, 2006)  # every birth unknown payer
PAYERS_FROM = 2008  # first full year of the revised certificate (mid-2007)
CERTIFICATE_PAYERS = ("medicaid", "private_insurance", "self_pay", "other", "unknown")
MEDICARE_YEARS = (2013, 2014)
PEACHCARE_YEARS = (2013, 2014, 2016)


def payers_recorded(year: int) -> set[str]:
    """The payers with births in ``year`` (decision 6)."""
    if year <= MEDICAID_ONLY_TO:
        return {"medicaid", "unknown"}
    if year in UNKNOWN_ONLY:
        return {"unknown"}
    return (
        set(CERTIFICATE_PAYERS)
        | ({"medicare"} if year in MEDICARE_YEARS else set())
        | ({"peachcare"} if year in PEACHCARE_YEARS else set())
    )


PAYER_ERAS = {
    "medicaid_or_unknown_only": [2000, MEDICAID_ONLY_TO],
    "unknown_only": list(UNKNOWN_ONLY),
    "transition_year": PAYERS_FROM - 1,
    "certificate_payers_from": PAYERS_FROM,
    "medicare_years": list(MEDICARE_YEARS),
    "peachcare_years": list(PEACHCARE_YEARS),
}


def payers_served(year: int) -> tuple[str, ...]:
    """The payer rows a topic carries in ``year`` (Shane, 2026-10-29, decisions
    5c and 5a; the rule: drop a row where no value can exist): none before
    :data:`PAYERS_FROM` (matching ``births_by_payer``; earlier years record a
    payer for few or no births), then the payers that can be recorded that
    year, in ``_payer.PAYERS`` order: medicare and peachcare only in their
    few years (the 2003 certificate has no box for either, our reading; in
    every other year every place has 0 births of either, checked on bronze).
    """
    if year < PAYERS_FROM:
        return ()
    recorded = payers_recorded(year)
    return tuple(p for p in pay.PAYERS if p in recorded)


PAYERS_BEFORE_2008_REASON = (
    f"payer_rows_before_{PAYERS_FROM}_not_served (decision 5c: 2000-"
    f"{MEDICAID_ONLY_TO} record only medicaid or unknown, {UNKNOWN_ONLY[0]}-"
    f"{UNKNOWN_ONLY[1]} no payer, {PAYERS_FROM - 1} is the revised "
    "certificate's transition; births_by_payer starts in 2008 too)"
)
PAYERS_NOT_RECORDED_REASON = (
    "payer_rows_that_cannot_be_recorded (decision 5a: medicare outside "
    f"{', '.join(map(str, MEDICARE_YEARS))}, peachcare outside "
    f"{', '.join(map(str, PEACHCARE_YEARS))}; 0 births in every place, checked)"
)


# =============================================================================
# Topic specification
# =============================================================================


@dataclass(frozen=True)
class PercentMeasure:
    """One OASIS count + percent pair and its gold code.

    ``value``: the code on the topic's category column (a one-measure topic:
    any short name). ``label``: plain words for prose ("low birthweight (under
    2,500 grams)"). ``inexact_years``: the years whose percent leaves births
    of unknown value out of its denominator (decision 2; proved every run).
    """

    value: str
    count: str
    percent: str
    label: str
    inexact_years: tuple[int, ...] = ()

    @property
    def n(self) -> str:
        """The count's column while reading (wide frame)."""
        return f"{self.value}__n"

    @property
    def pct(self) -> str:
        """The percent's column while reading (wide frame)."""
        return f"{self.value}__pct"


@dataclass(frozen=True)
class BirthPctTopic:
    """What a births percent topic supplies, and its gold layout."""

    measures: tuple[PercentMeasure, ...]
    category_col: str | None  # one row per measure; None for one measure
    pct_col: str  # key metric (proportion)
    count_col: str  # births with the measure (numerator)
    payer: bool = True
    count_codes: frozenset[int] = frozenset()  # codes OASIS may put on a count
    pct_codes: frozenset[int] = frozenset({WITHHELD})
    # Known-status mode: the percent divides by the births whose item is
    # recorded ("births of known <known_status>", e.g. "tobacco status"), not
    # by num_births, in (nearly) every year. The proof check is then the row's
    # own (a whole number of births between the count and num_births), and
    # the shared wording names the denominator. "" for a births denominator.
    known_status: str = ""
    # The 0-of-0 mask (:func:`mask_no_known_status`): NULL a 0% that OASIS's
    # other rows prove rests on no birth of known status. Known-status mode
    # only; the topic calls the mask on its gold.
    zero_of_zero: bool = False

    def __post_init__(self) -> None:
        if self.category_col is None and len(self.measures) != 1:
            raise ValueError("several measures need a category column")
        if WITHHELD not in self.pct_codes:
            raise ValueError("pct_codes must include -5 (1-4 events)")
        if self.zero_of_zero and not self.known_status:
            raise ValueError("the 0-of-0 mask needs known-status mode")

    @property
    def measure_columns(self) -> dict[str, str]:
        """OASIS measure -> wide column (the projection read from bronze)."""
        out = {bh.BIRTHS_MEASURE: BIRTHS}
        for m in self.measures:
            out[m.count] = m.n
            out[m.percent] = m.pct
        return out

    @property
    def wide_counts(self) -> list[str]:
        """Count columns of the wide frame, births first (``_births`` reads
        Georgia's unknown-race births from the first)."""
        return [BIRTHS, *(m.n for m in self.measures)]

    @property
    def values(self) -> list[str]:
        return [m.value for m in self.measures]

    @property
    def breakdown_cols(self) -> list[str]:
        return ["demographic", MOTHER_AGE, *([PAYER_COL] if self.payer else [])]

    @property
    def natural_keys(self) -> list[str]:
        cat = [self.category_col] if self.category_col else []
        return ["year", "county_fips", "tract_geoid", *self.breakdown_cols, *cat]

    @property
    def metric_columns(self) -> list[str]:
        return [self.pct_col, self.count_col, BIRTHS]

    @property
    def target_types(self) -> dict[str, pl.DataType]:
        keys = {k: pl.Utf8 for k in self.natural_keys} | {"year": pl.Int32}
        return keys | {
            self.pct_col: pl.Float64,
            self.count_col: pl.Int64,
            BIRTHS: pl.Int64,
            "detail_level": pl.Utf8,
        }

    @property
    def layout(self) -> bh.Layout:
        return bh.Layout(
            natural_keys=tuple(self.natural_keys),
            metric_columns=tuple(self.metric_columns),
            target_types=self.target_types,
            # Tie-break (a no-op: each key is built once): the published
            # births win, were a key ever repeated.
            sort_col=BIRTHS,
        )

    def slices_in(self, year: int) -> int:
        """Rows per place and measure in ``year``: the demographics, the
        mother's ages and the payers served that year (:func:`payers_served`;
        each total once)."""
        payers = len(payers_served(year)) if self.payer else 0
        return len(bh.DEMOGRAPHICS) + len(bh.AGE_GROUPS) + payers

    def rows_in(self, year: int) -> int:
        return NUM_PLACES * self.slices_in(year) * len(self.measures)


def check_page_payers() -> list[str]:
    """The Births page's payer list is ``_payer``'s pinned list (decision 6)."""
    return pay.check_page_payers(
        SimpleNamespace(bronze_dir=bh.BIRTH_DIR, module=bh.MODULE)
    )


# =============================================================================
# The percent (decisions 1-4)
# =============================================================================


@dataclass
class ProofTally:
    """What :func:`prove_percent` saw, over every year (manifest note)."""

    exact: dict[str, int] = field(default_factory=dict)
    inexact: dict[str, dict[str, int]] = field(default_factory=dict)
    max_gap_births: dict[str, int] = field(default_factory=dict)
    max_gap_points: dict[str, float] = field(default_factory=dict)
    georgia_gap: dict[str, dict[str, int]] = field(default_factory=dict)
    georgia_points: dict[str, float] = field(default_factory=dict)
    withheld: dict[str, int] = field(default_factory=dict)
    ses_rows_proved: int = 0

    def add(self, m: PercentMeasure, year: int, stats: dict) -> None:
        v = m.value
        self.exact[v] = self.exact.get(v, 0) + stats["exact"]
        self.withheld[v] = self.withheld.get(v, 0) + stats["withheld"]
        if stats["inexact"]:
            per = self.inexact.setdefault(v, {})
            per[str(year)] = per.get(str(year), 0) + stats["inexact"]
            self.max_gap_births[v] = max(
                self.max_gap_births.get(v, 0), stats["max_gap_births"]
            )
            self.max_gap_points[v] = max(
                self.max_gap_points.get(v, 0.0), stats["max_gap_points"]
            )
        if stats["georgia_gap"] is not None:
            self.georgia_gap.setdefault(v, {})[str(year)] = stats["georgia_gap"]
            self.georgia_points[v] = max(
                self.georgia_points.get(v, 0.0), stats["georgia_points"]
            )

    def check_years(self, topic: BirthPctTopic, years: Sequence[int]) -> None:
        """Decision 2: each listed inexact year has a gap somewhere, so the
        prose naming the years stays true (unlisted years stop in
        :func:`prove_percent`)."""
        for m in topic.measures:
            seen = {int(y) for y in self.inexact.get(m.value, {})}
            missing = sorted((set(m.inexact_years) & set(years)) - seen)
            if missing:
                raise ValueError(
                    f"{m.value}: no births left out of OASIS's denominator in "
                    f"{missing}; update inexact_years and the prose."
                )

    def note(self) -> dict:
        return {
            "exact_rows": self.exact,
            "inexact_rows_by_year": self.inexact,
            "max_births_left_out_of_a_row": self.max_gap_births,
            "max_gap_percentage_points": {
                k: round(v, 4) for k, v in self.max_gap_points.items()
            },
            "georgia_births_left_out": self.georgia_gap,
            "georgia_max_gap_percentage_points": {
                k: round(v, 4) for k, v in self.georgia_points.items()
            },
            "withheld_rows": self.withheld,
            "ses_rows_proved": self.ses_rows_proved,
        }


def _check_births(frame: pl.DataFrame, where: str) -> None:
    """Births are never coded, NULL, fractional or negative."""
    bad = frame.filter(
        pl.col(BIRTHS + CODE).is_not_null()
        | pl.col(BIRTHS).is_null()
        | (pl.col(BIRTHS) != pl.col(BIRTHS).round(0))
        | (pl.col(BIRTHS) < 0)
    )
    if bad.height:
        raise ValueError(f"{where}: births coded, NULL or fractional: {bad.head(5)}")


def _check_cells(
    frame: pl.DataFrame, topic: BirthPctTopic, m: PercentMeasure, where: str
) -> None:
    """Decisions 3-4 on one measure's cells: only the expected codes; a count
    NULL exactly where coded, whole and at most the births; -5 exactly on 1-4
    births with the measure; no births means a count and percent of 0."""
    n, p = m.n, m.pct
    births = pl.col(BIRTHS)
    count_code, pct_code = pl.col(n + CODE), pl.col(p + CODE)
    codes = set(frame[n + CODE].drop_nulls().unique().to_list())
    if (
        codes - set(topic.count_codes)
        or frame.filter(count_code.is_null() != pl.col(n).is_not_null()).height
    ):
        raise ValueError(f"{where}: {m.count} codes {codes} (or NULL without one)")
    codes = set(frame[p + CODE].drop_nulls().unique().to_list())
    if codes - set(topic.pct_codes):
        raise ValueError(f"{where}: {m.percent} codes {codes}: word them in the prose")
    published_n = pl.col(n).is_not_null()
    bad = frame.filter(
        published_n
        & (
            (pl.col(n) > births)
            | (pl.col(n) != pl.col(n).round(0))
            | ((pct_code == WITHHELD).fill_null(False) != pl.col(n).is_between(1, 4))
            | (pct_code.is_not_null() & (pct_code != WITHHELD))
        )
    )
    if bad.height:
        raise ValueError(
            f"{where}: {m.value}: count above births, fractional, or -5 not "
            f"exactly on 1-4 births: {bad.head(5)}"
        )
    no_births = frame.filter(
        (births == 0)
        & ((pl.col(n).fill_null(0) != 0) | (pl.col(p).is_not_null() & (pl.col(p) != 0)))
    )
    if no_births.height:
        raise ValueError(f"{where}: no births but a count or percent: {no_births}")


def prove_percent(
    frame: pl.DataFrame,
    topic: BirthPctTopic,
    m: PercentMeasure,
    year: int,
    where: str,
) -> dict:
    """Decisions 1-3 on one measure of a wide frame (any breakdown); stop on
    any departure. Returns the rows proved exact, the inexact rows with the
    widest gap (births and percentage points), Georgia's own gap (its total
    row, when the frame has one) and the withheld rows."""
    n, p = m.n, m.pct
    births = pl.col(BIRTHS)
    if "demographic" in frame.columns:
        # race_unknown is our residual: counts only, never a percent (decision 5).
        residual = pl.col("demographic") == rt.RACE_UNKNOWN
        if frame.filter(residual & pl.col(p).is_not_null()).height:
            raise ValueError(f"{where}: race_unknown carries a percent")
        frame = frame.filter(~residual)
    _check_cells(frame, topic, m, where)
    pct_code = pl.col(p + CODE)
    proof = frame.filter(pl.col(p).is_not_null() & (births > 0)).with_columns(
        _calc=pl.col(n) * 100.0 / births
    )
    exact = (pl.col("_calc") - pl.col(p)).abs() <= 1e-9 * pl.max_horizontal(
        1.0, pl.col(p)
    )
    off = proof.filter(~exact)
    stats = {
        "exact": proof.height - off.height,
        "inexact": off.height,
        "max_gap_births": 0,
        "max_gap_points": 0.0,
        "georgia_gap": None,
        "georgia_points": 0.0,
        "withheld": frame.filter(pct_code == WITHHELD).height,
    }
    if off.height and year not in m.inexact_years:
        raise ValueError(
            f"{where}: {m.value}: the percent is not 100 x count / births on "
            f"{off.height} rows ({year} is not an inexact year): {off.head(5)}"
        )
    if off.height:
        gaps = off.with_columns(
            _gap=births - pl.col(n) * 100.0 / pl.col(p),
            _points=pl.col(p) - pl.col("_calc"),
        )
        wrong = gaps.filter(
            (pl.col(p) <= 0)
            | ((pl.col("_gap") - pl.col("_gap").round(0)).abs() > 1e-6)
            | (pl.col("_gap") < 1 - 1e-6)
            | (pl.col("_gap") > births - pl.col(n) + 1e-6)
        )
        if wrong.height:
            raise ValueError(
                f"{where}: {m.value}: OASIS's denominator is not births minus a "
                f"whole number of births: {wrong.head(5)}"
            )
        stats["max_gap_births"] = int(round(gaps["_gap"].max()))
        stats["max_gap_points"] = float(gaps["_points"].max())
    state = proof.filter(_total_row(frame) & (pl.col(GEO) == rt.STATE))
    if state.height == 1:
        row = state.row(0, named=True)
        stats["georgia_gap"] = int(round(row[BIRTHS] - row[n] * 100.0 / row[p]))
        stats["georgia_points"] = float(row[p] - row["_calc"])
    return stats


def _total_row(frame: pl.DataFrame) -> pl.Expr:
    """The row of the place's totals (every breakdown column present at
    ``all``)."""
    cond = pl.lit(True)
    for col in ("demographic", MOTHER_AGE, PAYER_COL):
        if col in frame.columns:
            cond = cond & (pl.col(col) == "all")
    return cond


def mask_no_births(
    frame: pl.DataFrame, topic: BirthPctTopic
) -> tuple[pl.DataFrame, dict[str, int]]:
    """Decision 4: NULL every percent where the group had no births (OASIS's
    0; :func:`prove_percent` has checked it is 0 with no count). Returns the
    frame and the cells NULLed per measure."""
    none = pl.col(BIRTHS) == 0
    masked = {
        m.value: int(frame.select((none & pl.col(m.pct).is_not_null()).sum()).item())
        for m in topic.measures
    }
    frame = frame.with_columns(
        [
            pl.when(none).then(None).otherwise(pl.col(m.pct)).alias(m.pct)
            for m in topic.measures
        ]
    )
    return frame, masked


# =============================================================================
# The 0-of-0 mask (known-status mode; breastfeeding data-review Fix 1)
# =============================================================================


def no_known_reason(topic: BirthPctTopic) -> str:
    """The reason on each masked-value event of :func:`mask_no_known_status`."""
    return (
        f"no birth of known {topic.known_status} in the group, provable from "
        "OASIS's other rows (the place's known-status births, count / percent "
        "of its total row, are all in the breakdown's other groups): OASIS "
        "shows 0, but 0 of 0 is undefined; NULL, counts kept as published"
    )


def place_key() -> pl.Expr:
    """county_fips with Georgia's NULL as '13' (a join key)."""
    return pl.col("county_fips").fill_null("13")


def breakdown_expr(topic: BirthPctTopic) -> pl.Expr:
    """The one-way breakdown a row belongs to (NULL on the place's totals)."""
    out = pl.lit(None, dtype=pl.Utf8)
    for col in topic.breakdown_cols:  # one-way: at most one is not 'all'
        out = pl.when(pl.col(col) != "all").then(pl.lit(col)).otherwise(out)
    return out


def totals(gold: pl.DataFrame, topic: BirthPctTopic) -> pl.DataFrame:
    """Each place's totals rows (every breakdown at 'all'; one per measure)."""
    cond = pl.lit(True)
    for col in topic.breakdown_cols:
        cond = cond & (pl.col(col) == "all")
    return gold.filter(cond)


def known_status_bound(gold: pl.DataFrame, topic: BirthPctTopic) -> pl.DataFrame:
    """Per year, place, measure and breakdown, the most births of known status
    the breakdown's 0% groups can have together: the total row's known-status
    births (count / percent, whole on every row) minus each other group's
    lower bound: count / percent where the percent is positive (exact),
    otherwise its count (a withheld group's 1-4 births with the measure,
    race_unknown's and a no-births group's 0 are all of known status). The
    groups partition the place's births, so a bound of 0 proves every 0%
    group has none. Stops on a negative bound (the partition would not
    hold). Published figures only; no withheld percent is recomputed."""
    n, pct = topic.count_col, topic.pct_col
    cat = [topic.category_col] if topic.category_col else []
    lower = (
        pl.when(pl.col(pct) > 0)
        .then((pl.col(n) / pl.col(pct)).round(0))
        .otherwise(pl.col(n).cast(pl.Float64))
    )
    keys = ["year", "_place", *cat, "_bd"]
    sums = (
        gold.with_columns(_place=place_key(), _bd=breakdown_expr(topic))
        .filter(pl.col("_bd").is_not_null())
        .group_by(keys)
        .agg(lower.sum().alias("_lower"))
    )
    known = (
        totals(gold, topic)
        .filter(pl.col(pct) > 0)
        .select(
            "year",
            place_key().alias("_place"),
            *cat,
            (pl.col(n) / pl.col(pct)).round(0).alias("_known"),
        )
    )
    out = sums.join(known, on=["year", "_place", *cat], how="left").with_columns(
        _bound=pl.col("_known") - pl.col("_lower")
    )
    if out.filter(pl.col("_bound") < 0).height:
        raise ValueError(
            "known-status births of a breakdown exceed the total's: "
            f"{out.filter(pl.col('_bound') < 0).head(5)}"
        )
    return out


def mask_no_known_status(
    gold: pl.DataFrame, topic: BirthPctTopic, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[str, int]]:
    """§4b: NULL OASIS's 0 percent on every group with births whose
    breakdown's bound (:func:`known_status_bound`) is 0: none of its births
    had a known status, so 0 of 0 is undefined, as for the no-births rows.
    Counts are kept here (OASIS's figures are checked on them);
    :func:`mask_missing_share` NULLs them (all of the row's births are of
    unknown status). Recorded per year on the manifest; returns gold and the
    cells by breakdown. Run before :func:`mask_missing_share`, whose NULLs
    would loosen the bound."""
    n, pct = topic.count_col, topic.pct_col
    cat = [topic.category_col] if topic.category_col else []
    keys = ["year", "_place", *cat, "_bd"]
    bound = known_status_bound(gold, topic).select(*keys, "_bound")
    frame = gold.with_columns(_place=place_key(), _bd=breakdown_expr(topic)).join(
        bound, on=keys, how="left"
    )
    undefined = (
        (pl.col("_bound") == 0)
        & (pl.col(BIRTHS) > 0)
        & (pl.col(n) == 0)
        & (pl.col(pct) == 0)
        & (pl.col("demographic") != rt.RACE_UNKNOWN)
    ).fill_null(False)
    frame = frame.with_columns(_undefined=undefined)
    by_year = dict(
        frame.filter(pl.col("_undefined")).group_by("year").len().iter_rows()
    )
    by_breakdown = dict(
        sorted(frame.filter(pl.col("_undefined")).group_by("_bd").len().iter_rows())
    )
    reason = no_known_reason(topic)
    for year, k in sorted(by_year.items()):
        manifest.record_masked(pct, k, reason, years=[year])
    logger.info(f"no known-status births: {sum(by_year.values())} percents NULLed")
    frame = frame.with_columns(
        pl.when(pl.col("_undefined")).then(None).otherwise(pl.col(pct)).alias(pct)
    )
    return frame.select(gold.columns), by_breakdown


def _bound_rows_sql(topic: BirthPctTopic) -> str:
    """SQL over every row of a breakdown (``p`` percent, ``b`` births, ``k``
    count, ``d`` demographic) with ``bound``: :func:`known_status_bound`
    rebuilt on gold, the place's known-status births (count / percent of its
    total row) minus the breakdown's groups' lower bounds (count / percent
    where positive, else the count). A count a mask NULLed counts 0 (true:
    a group has at least 0 births of known status), which can only raise the
    bound, so a bound read here never proves more than the transform's did
    and every place-year is tested (the round-2 rework: since the 0-of-0
    rows' counts are NULL, skipping place-years with a NULL count would skip
    exactly the rows these checks are for). NULL where the total's percent
    is not positive."""
    pct, n = topic.pct_col, topic.count_col
    bd = (
        "CASE "
        + " ".join(f"WHEN {c} <> 'all' THEN '{c}'" for c in topic.breakdown_cols)
        + " END"
    )
    place = "COALESCE(county_fips, 'state')"
    cat = topic.category_col
    c_sel = f", {cat} AS c" if cat else ", 'x' AS c"
    c_grp = ", 4" if cat else ""
    lower = f"CASE WHEN {pct} > 0 THEN ROUND({n} / {pct}) ELSE COALESCE({n}, 0) END"
    all_rows = " AND ".join(f"{c} = 'all'" for c in topic.breakdown_cols)
    return (
        "SELECT r.p, r.b, r.k, r.d, t.known - s.lower_sum AS bound FROM (SELECT "
        f"year AS y, {place} AS place, {bd} AS bd{c_sel}, {pct} AS p, {BIRTHS} AS "
        f"b, {n} AS k, demographic AS d FROM {{object}}) r JOIN (SELECT year AS y, "
        f"{place} AS place, {bd} AS bd{c_sel}, SUM({lower}) AS lower_sum FROM "
        f"{{object}} WHERE {bd} IS NOT NULL GROUP BY 1, 2, 3{c_grp}) s ON r.y = "
        "s.y AND r.place = s.place AND r.bd = s.bd AND r.c = s.c LEFT JOIN "
        f"(SELECT year AS y, {place} AS place{c_sel}, CASE WHEN {pct} > 0 THEN "
        f"ROUND({n} / {pct}) END AS known FROM {{object}} WHERE {all_rows}) t ON "
        "r.y = t.y AND r.place = t.place AND r.c = t.c"
    )


def zero_bound_check(topic: BirthPctTopic) -> dict:
    """:func:`mask_no_known_status` kept enforced on gold, the same bound
    (:func:`_bound_rows_sql`): no 0% with births is published where the
    breakdown's other groups hold all of the place's known-status births (0
    of 0: our masks NULL its percent and, since the orchestrator's ruling of
    2026-10-30, its count); no bound is negative. The other way round, a
    published count of 0 with births always has its percent
    (``percent_published_otherwise``) and the NULL counts are pinned to the
    masks' tallies (:func:`count_null_check`)."""
    pct, n = topic.pct_col, topic.count_col
    return {
        "name": "no_zero_percent_without_known_status",
        "description": (
            f"No group with births shows {pct} = 0 where the place's known-status "
            "births (count / percent of its total row) are all in the breakdown's "
            "other groups (count / percent where positive, else the count; a "
            "count our masks NULL counts 0, which only loosens the bound): such a "
            f"group has none (0 of 0), so its {pct} and {n} are NULL (our masks). "
            "No breakdown's lower bounds exceed the total."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM ({_bound_rows_sql(topic)}) WHERE bound < 0 OR (b "
            f"> 0 AND k = 0 AND p = 0 AND d <> '{rt.RACE_UNKNOWN}' AND bound = 0)"
        ),
        "mustBe": 0,
    }


# =============================================================================
# OASIS's 20%-missing rule, per row (Shane, 2026-10-29, decision 4)
# =============================================================================

# OASIS codes a whole year -4 where over 20% of its records lack the item; we
# apply the same threshold to each row: a quality mask, like OASIS's own
# small-count suppression (the value exists but is withheld), so the row and
# num_births stay.
MISSING_SHARE_MAX = 0.20
MISSING_REASON = (
    "over 20% of the row's births have an unknown value for the measure "
    "(num_births minus OASIS's denominator, count / percent: OASIS's own "
    "threshold for its -4 code, applied per row): percent and count NULL, "
    "num_births kept (our mask)"
)
MISSING_BOUND_REASON = (
    "a 0% or withheld percent whose group's births of known status OASIS's "
    "other rows bound (the place's known-status births, count / percent of "
    "its total row, minus the breakdown's other groups' lower bounds): over "
    "20% of the row's births are surely of unknown value (OASIS's own "
    "threshold, applied per row): percent and count NULL, num_births kept "
    "(our mask)"
)
MISSING_RESIDUAL_REASON = (
    "race_unknown's count is all minus the race groups: NULL where the all "
    "row's or a race group's count is NULL under the 20%-missing mask (a "
    "residual never rebuilds a withheld count)"
)
ZERO_OF_ZERO_COUNT_REASON = (
    "a 0-of-0 row (OASIS's 0% where its other rows prove the group had no "
    "birth of known status, its percent already NULL): every one of its births "
    "is of unknown value, over OASIS's 20% threshold, so the count is NULL "
    "too, num_births kept (our mask; the orchestrator's ruling of 2026-10-30)"
)
MISSING_NOTE = "missing_share_masked_rows"


def unknown_births(topic: BirthPctTopic) -> pl.Expr:
    """Births of the row with an unknown value: ``num_births`` minus OASIS's
    implied denominator (count / percent, a whole number: proved on every
    bronze row). NULL where the percent is not positive: a 0% or withheld
    percent implies no denominator of its own (in known-status mode
    :func:`bounded_unknown_births` bounds some of them)."""
    n, pct = topic.count_col, topic.pct_col
    return (
        pl.when(pl.col(pct) > 0)
        .then(pl.col(BIRTHS) - (pl.col(n) / pl.col(pct)).round(0))
        .otherwise(None)
    )


def bounded_unknown_births(topic: BirthPctTopic) -> pl.Expr:
    """Known-status mode, the orchestrator's decision 4 extension
    (2026-10-30): the fewest births of unknown value a 0% or withheld row can
    have, from its breakdown's bound (``_bound``, :func:`known_status_bound`:
    the most known-status births the breakdown's groups can hold beyond their
    lower bounds). A 0% row (count 0) has at most ``_bound`` births of known
    status, a withheld row (1-4 events, all of known status) at most its
    count + ``_bound``; the rest of its births are surely unknown. NULL on
    every other row (a positive percent is tested by :func:`unknown_births`;
    a 0-of-0 row's percent is already NULL, and :func:`mask_missing_share`
    NULLs its count apart)."""
    n, pct = topic.count_col, topic.pct_col
    zero = (pl.col(pct) == 0) & (pl.col(n) == 0)
    withheld = pl.col(pct).is_null() & pl.col(n).is_between(1, 4)
    return (
        pl.when(zero)
        .then(pl.col(BIRTHS) - pl.col("_bound"))
        .when(withheld)
        .then(pl.col(BIRTHS) - pl.col(n) - pl.col("_bound"))
        .otherwise(None)
    )


def mask_missing_share(
    gold: pl.DataFrame, topic: BirthPctTopic, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """Decision 4: where more than :data:`MISSING_SHARE_MAX` of a row's births
    have an unknown value for the measure, NULL its percent and count; the
    row and ``num_births`` stay. In known-status mode a 0% or withheld row is
    masked too where its breakdown's bound proves it over the threshold
    (:func:`bounded_unknown_births`; the orchestrator's extension of decision
    4, 2026-10-30). With the 0-of-0 mask (``zero_of_zero``) the count of
    every row whose percent :func:`mask_no_known_status` NULLed is NULL too:
    none of its births had a known status, so all are unknown (the
    orchestrator's ruling of 2026-10-30, round 2); those rows are tallied
    apart (``zero_of_zero_rows``), their percent being that mask's.
    ``race_unknown``'s count (all minus the race groups) is NULLed where the
    ``all`` row's or a race group's count now is. Run on
    finished gold, after the topic's pins, :func:`mask_no_known_status` and
    :func:`mask_unknown_race` (the bound needs every other count; the race
    mask's NULLs touch only race groups it already masked). Records per
    column and year on the manifest; returns gold and the facts the prose
    quotes."""
    n, pct = topic.count_col, topic.pct_col
    cat = [topic.category_col] if topic.category_col else []
    unknown = unknown_births(topic)
    tested = (unknown * (1 / MISSING_SHARE_MAX) > pl.col(BIRTHS)).fill_null(False)
    frame = gold.with_columns(_tested=tested)
    if topic.known_status:
        bkeys = ["year", "_place", *cat, "_bd"]
        bound = known_status_bound(gold, topic).select(*bkeys, "_bound")
        frame = frame.with_columns(_place=place_key(), _bd=breakdown_expr(topic))
        frame = frame.join(bound, on=bkeys, how="left")
        floor = bounded_unknown_births(topic)
        frame = frame.with_columns(
            _bounded=(
                ~pl.col("_tested")
                & (pl.col(BIRTHS) > 0)
                & (pl.col("demographic") != rt.RACE_UNKNOWN)
                & (floor * (1 / MISSING_SHARE_MAX) > pl.col(BIRTHS))
            ).fill_null(False)
        )
    else:
        frame = frame.with_columns(_bounded=pl.lit(False))
    # The 0-of-0 rows: OASIS's 0% NULLed by mask_no_known_status (the only
    # mask that leaves a NULL percent beside a count of 0 and births).
    zero = (
        (
            pl.col(pct).is_null()
            & (pl.col(n) == 0)
            & (pl.col(BIRTHS) > 0)
            & (pl.col("demographic") != rt.RACE_UNKNOWN)
        ).fill_null(False)
        if topic.zero_of_zero
        else pl.lit(False)
    )
    frame = frame.with_columns(_over=pl.col("_tested") | pl.col("_bounded"), _zero=zero)
    race_rows = pl.col(MOTHER_AGE) == "all"
    if topic.payer:
        race_rows = race_rows & (pl.col(PAYER_COL) == "all")
    keys = ["year", "county_fips", *cat]
    hit = (
        frame.filter(
            race_rows
            & pl.col("demographic").is_in(["all", *rt.KNOWN_RACE_GROUPS])
            & (pl.col("_over") | pl.col("_zero"))
        )
        .select(keys)
        .unique()
        .with_columns(_hit=pl.lit(True))
    )
    frame = frame.join(hit, on=keys, how="left", nulls_equal=True).with_columns(
        _resid=(
            race_rows
            & (pl.col("demographic") == rt.RACE_UNKNOWN)
            & pl.col("_hit").fill_null(False)
            & pl.col(n).is_not_null()
        )
    )
    if frame.height != gold.height:
        raise ValueError("mask_missing_share changed the row count")

    def per_year(flag: str, col: str) -> dict[int, int]:
        return {
            int(y): int(k)
            for y, k in frame.filter(pl.col(flag) & pl.col(col).is_not_null())
            .group_by("year")
            .len()
            .sort("year")
            .iter_rows()
        }

    resid_by_year = {
        int(y): int(k)
        for y, k in frame.filter(pl.col("_resid")).group_by("year").len().iter_rows()
    }
    over_rows = frame.filter(pl.col("_over"))
    zero_rows = frame.filter(pl.col("_zero"))
    bounded = frame.filter(pl.col("_bounded"))
    shares = frame.filter(pl.col("_tested")).select(
        (unknown / pl.col(BIRTHS)).alias("s"), pl.col(BIRTHS).alias("b")
    )
    slice_ = pl.lit("all")
    for col in reversed(topic.breakdown_cols):
        slice_ = pl.when(pl.col(col) != "all").then(pl.col(col)).otherwise(slice_)
    by_slice = dict(sorted(over_rows.group_by(slice_.alias("s")).len().iter_rows()))
    by_year = {
        str(y): k for y, k in sorted(over_rows.group_by("year").len().iter_rows())
    }
    totals_row = pl.all_horizontal([pl.col(c) == "all" for c in topic.breakdown_cols])
    facts = {
        "rows": over_rows.height,
        "tested_rows": frame.filter(pl.col("_tested")).height,
        "bounded_rows": bounded.height,
        "bounded_zero_rows": bounded.filter(pl.col(pct) == 0).height,
        "bounded_withheld_rows": bounded.filter(pl.col(pct).is_null()).height,
        "bounded_georgia_rows": bounded.filter(pl.col("county_fips").is_null()).height,
        "bounded_rows_by_slice": dict(
            sorted(bounded.group_by(slice_.alias("s")).len().iter_rows())
        ),
        "rows_by_year": by_year,
        "rows_by_slice": by_slice,
        "rows_by_measure": (
            dict(sorted(over_rows.group_by(cat[0]).len().iter_rows())) if cat else {}
        ),
        "georgia_rows": over_rows.filter(pl.col("county_fips").is_null()).height,
        "county_total_rows": over_rows.filter(
            pl.col("county_fips").is_not_null() & totals_row
        ).height,
        "unknown_share_max": float(shares["s"].max()) if shares.height else None,
        "zero_of_zero_rows": zero_rows.height,
        "zero_of_zero_rows_by_slice": dict(
            sorted(zero_rows.group_by(slice_.alias("s")).len().iter_rows())
        ),
        "race_unknown_counts_nulled": sum(resid_by_year.values()),
    }
    events = {
        flag: {col: per_year(flag, col) for col in (pct, n)}
        for flag in ("_tested", "_bounded")
    }
    zero_events = per_year("_zero", n)
    frame = frame.with_columns(
        pl.when(pl.col("_over")).then(None).otherwise(pl.col(pct)).alias(pct),
        pl.when(pl.col("_over") | pl.col("_zero") | pl.col("_resid"))
        .then(None)
        .otherwise(pl.col(n))
        .alias(n),
    )
    for flag, reason in (
        ("_tested", MISSING_REASON),
        ("_bounded", MISSING_BOUND_REASON),
    ):
        for col, years in events[flag].items():
            if years:
                manifest.record_masked(
                    col, sum(years.values()), reason, years=sorted(years)
                )
    if zero_events:
        manifest.record_masked(
            n,
            sum(zero_events.values()),
            ZERO_OF_ZERO_COUNT_REASON,
            years=sorted(zero_events),
        )
    if resid_by_year:
        manifest.record_masked(
            n,
            sum(resid_by_year.values()),
            MISSING_RESIDUAL_REASON,
            years=sorted(resid_by_year),
        )
    manifest.add_note(MISSING_NOTE, facts)
    logger.info(
        f"20%-missing mask: {facts['rows']:,} rows, "
        f"{facts['zero_of_zero_rows']:,} 0-of-0 counts, "
        f"{facts['race_unknown_counts_nulled']:,} race_unknown counts"
    )
    return frame.select(gold.columns), facts


def missing_share_check(topic: BirthPctTopic) -> dict:
    """Decision 4 on gold: no published percent whose row has more than 20% of
    its births of unknown value (num_births minus count / percent), and no
    percent without its count (the mask NULLs both)."""
    n, pct = topic.count_col, topic.pct_col
    k = round(1 / MISSING_SHARE_MAX)
    return {
        "name": "masked_where_over_20_percent_unknown",
        "description": (
            f"Where more than {MISSING_SHARE_MAX:.0%} of a row's births have an "
            f"unknown value for the measure ({BIRTHS} minus {n} / {pct}), {pct} "
            f"and {n} are NULL (our mask, OASIS's own threshold); a published "
            f"{pct} always has its {n}."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({pct} > 0 AND {n} IS NOT NULL "
            f"AND ({BIRTHS} - ROUND({n} / {pct})) * {k} > {BIRTHS}) OR ({n} IS "
            f"NULL AND {pct} IS NOT NULL)"
        ),
        "mustBe": 0,
    }


def _bounded_clause(facts: Mapping) -> str:
    """The bounded rows of the extension, in words ("" when none)."""
    b = facts.get("bounded_rows", 0)
    if not b:
        return ""
    parts = []
    if facts["bounded_zero_rows"]:
        parts.append(f"{facts['bounded_zero_rows']:,} at 0%")
    if facts["bounded_withheld_rows"]:
        parts.append(f"{facts['bounded_withheld_rows']:,} withheld")
    return (
        f"; {b:,} of them are 0% or withheld rows ({_and(parts)}), whose percent "
        "implies no denominator but whose births of known status OASIS's other "
        "rows bound: at most the place's known-status births (count / percent "
        "of its total row) less the breakdown's other groups'"
    )


def missing_sentence(facts: Mapping, *, known_status: bool = True) -> str:
    """Decision 4 in ``limitations``, with the masked rows. ``known_status``:
    the topic bounds 0% and withheld rows (the extension)."""
    untested = (
        "A 0% or a withheld percent implies no denominator, so it can't be "
        "tested unless OASIS's other rows bound it; unbounded, it stays as "
        "published."
        if known_status
        else "A 0% or a withheld percent implies no denominator, so it can't "
        "be tested and stays as published."
    )
    if not facts["rows"]:
        return (
            f"Our mask for rows with more than {MISSING_SHARE_MAX:.0%} of their "
            "births of unknown value for the measure (OASIS's own threshold, "
            "which it applies only to whole years) NULLs no row here: no row "
            "leaves that many births out of its denominator."
        )
    return (
        f"Where more than {MISSING_SHARE_MAX:.0%} of a row's births have an "
        "unknown value for the measure (OASIS leaves them out of its "
        "denominator), the percent and its count are NULL (our mask: OASIS's "
        "own 20% threshold, which it applies only to whole years); num_births "
        f"is kept. That covers {facts['rows']:,} rows"
        + (
            f" ({facts['county_total_rows']:,} county totals)"
            if facts["county_total_rows"]
            else ""
        )
        + _bounded_clause(facts)
        + f". {untested}"
    )


def zero_of_zero_clause(facts: Mapping) -> str:
    """The 0-of-0 rows' NULL counts (decision 7, the orchestrator's ruling of
    2026-10-30), as a sentence with a leading space ("" when none), for the
    count's ``null_meaning``; ``limitations`` says it in the topic's own 0-of-0
    sentence."""
    k = facts.get("zero_of_zero_rows", 0)
    if not k:
        return ""
    return (
        f" The count is NULL too on the {k:,} rows whose 0% is 0 of 0 (OASIS's "
        "other rows prove none of their births had a known status, so all of "
        "them are of unknown value; their percent is NULL by our 0-of-0 mask)."
    )


def missing_null_meaning(
    facts: Mapping, *, known_status: bool = True, clause: bool = False
) -> str:
    """Decision 4 in a percent's or count's ``null_meaning``. ``clause``: it
    follows a semicolon, so it starts lower-case."""
    text = _missing_null_meaning(facts, known_status=known_status)
    return text[0].lower() + text[1:] if clause else text


def _missing_null_meaning(facts: Mapping, *, known_status: bool) -> str:
    if not facts["rows"]:
        return (
            f"Our mask for rows with more than {MISSING_SHARE_MAX:.0%} of their "
            "births of unknown value NULLs no row here."
        )
    bounded = facts.get("bounded_rows", 0)
    return (
        f"Where more than {MISSING_SHARE_MAX:.0%} of the row's births have an "
        "unknown value for the measure, the percent and the count are NULL (our "
        f"mask, OASIS's own threshold; {facts['rows']:,} rows; num_births kept"
        + (
            f"; {bounded:,} of them 0% or withheld rows that OASIS's other rows bound"
            if bounded
            else ""
        )
        + "); "
        + (
            "a 0% or withheld percent no bound settles can't be tested and "
            "stays as published."
            if known_status
            else "a 0% can't be tested and stays as published."
        )
    )


def count_null_meaning(facts: Mapping, race: Mapping | None = None) -> str:
    """Decision 4 in the count's ``null_meaning`` (with its residual rule);
    ``race``: :func:`mask_unknown_race`'s facts (decision 3)."""
    return (
        missing_null_meaning(facts)
        + zero_of_zero_clause(facts)
        + " race_unknown's count (all minus the race groups) is NULL where the "
        "all row's or a race group's is under "
        + ("these masks." if facts.get("zero_of_zero_rows") else "that mask.")
        + (race_mask_null_meaning(race) if race else "")
    )


# =============================================================================
# Race rows where the mother's race is mostly unknown (Shane, 2026-10-29,
# decision 3; the orchestrator's scope ruling of 2026-10-30: every OASIS
# topic with race rows, the percent topics by the births topic's share)
# =============================================================================

# The births topic's rule on the same births: where race_unknown is more than
# this share of a place-year's births (mother_age and payer 'all'), every race
# group's percent, count and num_births are NULL. race_unknown, the all, the
# mother's age and the payer rows are kept, as in the births topic: with all
# seven groups NULL, race_unknown (all minus their sum) rebuilds none of them.
RACE_MASK_SHARE_MAX = rt.UNKNOWN_RACE_SHARE_MAX
RACE_MASK_REASON = (
    "the mother's race or ethnicity unknown for more than 20% of the "
    "place-year's births (race_unknown / all num_births, mother_age and payer "
    "'all': the births topic's rule on the same births): each race group's "
    "percent, count and num_births are NULL on every measure, row kept; the "
    "all, mother's age, payer and race_unknown rows untouched (our mask)"
)
RACE_MASK_NOTE = "race_mask"


def race_rows(topic: BirthPctTopic) -> pl.Expr:
    """The rows of the race breakdown and the totals (mother_age, and payer
    when served, at 'all')."""
    cond = pl.col(MOTHER_AGE) == "all"
    if topic.payer:
        cond = cond & (pl.col(PAYER_COL) == "all")
    return cond


def _race_rows_sql(topic: BirthPctTopic) -> str:
    return f"{MOTHER_AGE} = 'all'" + (
        f" AND {PAYER_COL} = 'all'" if topic.payer else ""
    )


def mask_unknown_race(
    gold: pl.DataFrame, topic: BirthPctTopic, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """Decision 3 (the births topic's share, :data:`RACE_MASK_SHARE_MAX`):
    NULL every race group's percent, count and ``num_births`` (every measure)
    of each place-year whose births are more than 20% ``race_unknown``
    (``_rate_topic.unknown_race_shares`` / ``mask_unknown_race`` on
    ``num_births``). Run after the pins and :func:`mask_no_known_status`,
    before :func:`mask_missing_share`. Recorded per column on the manifest;
    returns gold and the facts the prose quotes."""
    total = race_rows(topic)
    if topic.category_col:
        total = total & (pl.col(topic.category_col) == topic.measures[0].value)
    shares = rt.unknown_race_shares(gold, count=BIRTHS, total=total)
    columns = (topic.pct_col, topic.count_col, BIRTHS)
    gold, over, cells = rt.mask_unknown_race(
        gold, shares, columns=columns, threshold=RACE_MASK_SHARE_MAX
    )
    for col, years in cells.items():
        if years:
            manifest.record_masked(
                col, sum(years.values()), RACE_MASK_REASON, years=sorted(years)
            )
    by_year = dict(over.group_by("year").len().sort("year").iter_rows())
    facts = {
        "place_years": over.height,
        "place_years_by_year": {str(y): n for y, n in by_year.items()},
        "georgia_years": sorted(
            over.filter(pl.col("county_fips").is_null())["year"].to_list()
        ),
        "first_year": min(by_year) if by_year else None,
        "last_year": max(by_year) if by_year else None,
        "counties": over["county_fips"].drop_nulls().n_unique(),
        "share_max": float(over["unknown_share"].max()) if over.height else None,
        "cells": {c: sum(v.values()) for c, v in cells.items()},
    }
    manifest.add_note(RACE_MASK_NOTE, facts)
    logger.info(
        f"race mask: {facts['place_years']} place-years, "
        f"{facts['cells'][BIRTHS]:,} race-group rows"
    )
    return gold, facts


def race_mask_sentence(race: Mapping) -> str:
    """Decision 3 in ``limitations``."""
    if not race["place_years"]:
        return (
            "Our race mask (the births topic's: race groups NULL where the "
            "mother's race or ethnicity is unknown for more than 20% of a "
            "place-year's births) NULLs no row here: no place-year in these "
            "years is over 20%."
        )
    georgia = race["georgia_years"]
    return (
        "Where the mother's race or ethnicity is unknown for more than 20% of a "
        "place-year's births (race_unknown / all num_births, the births topic's "
        "rule on the same births), every race group's percent, count and "
        "num_births for that place and year are NULL (our mask, OASIS's own 20% "
        "threshold for missing items): each group's figures would rest only on "
        "the births whose race was recorded. The all, mother's age, payer and "
        "race_unknown rows are kept, so the unknown share stays visible. That "
        f"covers {race['place_years']:,} county-years ({race['first_year']}-"
        f"{race['last_year']}, {race['counties']} counties; "
        + (f"Georgia in {', '.join(map(str, georgia))}" if georgia else "never Georgia")
        + f"), {race['cells'][BIRTHS]:,} race-group rows."
    )


def race_pool_clause(race: Mapping) -> str:
    """Where the race mask leaves a race group's pool short (a clause with a
    leading semicolon): both counts are NULL in its county-years, so a pool
    across counties leaves them out."""
    return (
        f"; a race group's pool across counties in {race['first_year']}-"
        f"{race['last_year']} leaves out the {race['place_years']:,} county-years "
        "our race mask NULLs (both counts NULL there), so it covers fewer places "
        "than asked"
    )


def race_mask_null_meaning(race: Mapping) -> str:
    """Decision 3 in a column's ``null_meaning`` ("" when it NULLs nothing)."""
    if not race or not race["place_years"]:
        return ""
    return (
        " NULL on every race group's row of a place-year whose births are more "
        "than 20% race_unknown (our mask, the births topic's rule; "
        f"{race['place_years']:,} place-years)."
    )


def add_up_sentence(topic: BirthPctTopic, missing: Mapping, race: Mapping) -> str:
    """Where counts add up (counties to Georgia; race groups with race_unknown,
    mother's ages and payers to all), and where our masks break it."""
    parts = []
    zero = missing.get("zero_of_zero_rows", 0)
    if missing["rows"] or zero:
        totals = missing["county_total_rows"]
        resid = missing["race_unknown_counts_nulled"]
        parts.append(
            f"the 20%-missing mask {missing['rows']:,} counts"
            + (f", {totals:,} of them county totals" if totals else "")
            + (f", the 0-of-0 rows' {zero:,}" if zero else "")
            + (f", and {resid:,} race_unknown counts" if resid else "")
        )
    if race["place_years"]:
        counts = race["cells"][topic.count_col]
        births = race["cells"].get(BIRTHS, counts)
        parts.append(
            f"the race mask {counts:,} race-group counts and "
            + ("their num_births" if births == counts else f"{births:,} num_births")
            + f" in {race['place_years']:,} county-years"
        )
    payers = ", mother's ages and payers" if topic.payer else " and mother's ages"
    head = (
        "Counties add up to Georgia, and the race groups (with race_unknown)"
        f"{payers} to all, in both counts"
    )
    if not parts:
        return f"{head}."
    return (
        f"{head}, wherever every count is published. Our masks NULL some "
        f"({'; '.join(parts)}), so a sum across counties or groups falls short "
        "where they apply; never rebuild a masked count by subtraction."
    )


# =============================================================================
# One year
# =============================================================================


@dataclass
class ExtraCounts:
    """Rows read but not carried, beyond ``_births.BirthYearCounts``."""

    payer_total_rows: int = 0
    ses_rows: int = 0
    payer_rows_before_2008: int = 0
    payer_rows_not_recorded: int = 0


def _payer_rows(
    year: int,
    topic: BirthPctTopic,
    totals: pl.DataFrame,
    manifest: TransformManifest,
    checks: dict[str, int],
    counts: bh.BirthYearCounts,
    extra: ExtraCounts,
    rules,
) -> pl.DataFrame:
    """Decision 6: the seven payers' rows (``demographic`` and ``mother_age``
    'all'), after OASIS's All Payors row is checked against the ``none``
    totals on every measure and the payers against it on every count."""
    where = f"{bh.MODULE} {year} payer"
    measures = topic.measure_columns
    values = list(measures.values())
    body = bh.read_breakdown(
        year, pay.PAYER_BREAKDOWN, measures, topic.wide_counts, checks, counts, rules
    )
    body = pay.map_payers(body, manifest)
    total = body.filter(pl.col(PAYER_COL) == "all")
    checks["all_payers_equals_none"] = checks.get(
        "all_payers_equals_none", 0
    ) + bh.require_equal(
        total.select(GEO, *values),
        totals.select(GEO, *values),
        [GEO],
        values,
        "All Payors vs none",
        where,
    )
    extra.payer_total_rows += total.height
    parts = body.filter(pl.col(PAYER_COL) != "all")
    sums = parts.group_by(GEO).agg(
        pl.len().alias("_k"),
        *[pl.col(c).sum().alias(c) for c in topic.wide_counts],
        *[pl.col(c).null_count().alias(f"{c}_nulls") for c in topic.wide_counts],
    )
    joined = sums.join(
        total.select(GEO, *topic.wide_counts), on=GEO, how="full", suffix="_all"
    )
    bad = pl.col("_k").fill_null(0) != len(pay.PAYERS)
    for c in topic.wide_counts:
        bad = bad | (
            (pl.col(f"{c}_nulls") == 0)
            & pl.col(f"{c}_all").is_not_null()
            & (pl.col(c) != pl.col(f"{c}_all"))
        )
    if joined.filter(bad).height:
        raise ValueError(
            f"{where}: payers do not add to All Payors: {joined.filter(bad)}"
        )
    checks["payers_add_to_all_places"] = (
        checks.get("payers_add_to_all_places", 0) + joined.height
    )
    # Decisions 5c and 5a: only the payers that can be recorded this year.
    served = payers_served(year)
    if year < PAYERS_FROM:
        extra.payer_rows_before_2008 += parts.height
    else:
        unserved = parts.filter(~pl.col(PAYER_COL).is_in(served))
        recorded = unserved.filter(
            (pl.col(BIRTHS) != 0)
            | pl.any_horizontal([pl.col(m.n).fill_null(0) != 0 for m in topic.measures])
        )
        if recorded.height:
            raise ValueError(
                f"{where}: births of a payer outside its recorded years: "
                f"{recorded.head(5)}; update MEDICARE_YEARS / PEACHCARE_YEARS"
            )
        extra.payer_rows_not_recorded += unserved.height
    return parts.filter(pl.col(PAYER_COL).is_in(served)).with_columns(
        pl.lit("all").alias("demographic"), pl.lit("all").alias(MOTHER_AGE)
    )


def _prove_ses(
    year: int,
    topic: BirthPctTopic,
    totals: pl.DataFrame,
    checks: dict[str, int],
    counts: bh.BirthYearCounts,
    extra: ExtraCounts,
    tally: ProofTally,
    rules,
) -> None:
    """Decision 1 for SES: OASIS's SES percents divide by each SES group's own
    births (proved on every row). Not served.

    Read here, not through ``_births.read_breakdown``: OASIS's Selected SES
    Vulnerability Total is the sum of the five SES groups, which leave out
    births with no SES group, so it is below All Social Vulnerability Indexes
    in some places and years. Checked instead: the All row equals the ``none``
    totals on every measure, and Selected SES Vulnerability Total equals the
    five groups' sum on every count. The sum is NULL wherever a group's count
    is coded (OASIS's ``-4`` years of prenatal care), as OASIS's own Selected
    total is.
    """
    where = f"{bh.MODULE} {year} ses"
    measures = topic.measure_columns
    values = list(measures.values())
    (path,) = rt.response_files(bh.BIRTH_DIR, bh.MODULE, year, SES_BREAKDOWN, None)
    frame, _ = rt.decode_file(path, rules, measures, year=year)
    counts.bronze_rows += frame.height
    counts.files.append((f"{year}/{path.name}", SES_BREAKDOWN, frame.height))
    selected = bh.LIST_TOTALS[SES_DIM][1]
    body = frame.filter(~pl.col("is_summary"))
    counts.summary_rows += frame.height - body.height
    bh.require_equal(
        body.filter(pl.col(SES_DIM) == SES_TOTAL).select(GEO, *values),
        totals.select(GEO, *values),
        [GEO],
        values,
        "SES All vs none",
        where,
    )
    groups = body.filter(pl.col(SES_DIM) != SES_TOTAL)
    sums = groups.group_by(GEO).agg(
        pl.when(pl.col(c).is_null().any())
        .then(None)
        .otherwise(pl.col(c).sum())
        .alias(c)
        for c in topic.wide_counts
    )
    sel = frame.filter(
        (pl.col(SES_DIM) == selected) & (pl.col(GEO) != rt.COUNTY_SUMMARY)
    ).select(GEO, *topic.wide_counts)
    bh.require_equal(
        sums, sel, [GEO], topic.wide_counts, f"{selected} vs the five groups", where
    )
    checks["ses_selected_total_is_the_five_groups"] = (
        checks.get("ses_selected_total_is_the_five_groups", 0) + sel.height
    )
    _check_births(body, where)
    for m in topic.measures:
        stats = prove_percent(body, topic, m, year, where)
        tally.ses_rows_proved += stats["exact"] + stats["inexact"]
    extra.ses_rows += body.height


def build_year(
    year: int,
    topic: BirthPctTopic,
    manifest: TransformManifest,
    checks: dict[str, int],
    tally: ProofTally,
    rules,
) -> tuple[pl.DataFrame, bh.BirthYearCounts, ExtraCounts, dict[str, int]]:
    """One year's wide rows (``Geography`` still a name): the totals, race
    groups, mother's ages and payers, each percent proved (decisions 1-3) and
    masked on no births (decision 4). Returns the frame, the row accounting
    and the masked cells per measure."""
    where = f"{bh.MODULE} {year}"
    frame, counts = bh.build_one_way_year(
        year, topic.measure_columns, topic.wide_counts, manifest, checks, rules
    )
    frame = frame.with_columns(pl.lit("all").alias(PAYER_COL))
    totals = frame.filter(_total_row(frame))
    extra = ExtraCounts()
    if topic.payer:
        payers = _payer_rows(
            year, topic, totals, manifest, checks, counts, extra, rules
        )
        frame = pl.concat([frame, payers.select(frame.columns)], how="vertical")
    _prove_ses(year, topic, totals, checks, counts, extra, tally, rules)
    _check_births(frame, where)
    for m in topic.measures:
        tally.add(m, year, prove_percent(frame, topic, m, year, where))
    frame, masked = mask_no_births(frame, topic)
    return frame, counts, extra, masked


def to_long(frame: pl.DataFrame, topic: BirthPctTopic) -> pl.DataFrame:
    """One row per measure (geography attached): the category value, the
    percent / 100 and its code, the count and births."""
    keys = ["year", "county_fips", "tract_geoid", "detail_level", *topic.breakdown_cols]
    parts = []
    for m in topic.measures:
        cols = [
            *[pl.col(k) for k in keys],
            pl.col(m.pct).truediv(100.0).alias(topic.pct_col),
            pl.col(m.pct + CODE).alias(topic.pct_col + CODE),
            pl.col(m.n).alias(topic.count_col),
            pl.col(m.n + CODE).alias(topic.count_col + CODE),
            pl.col(BIRTHS),
        ]
        if topic.category_col:
            cols.append(pl.lit(m.value).alias(topic.category_col))
        parts.append(frame.select(cols))
    return pl.concat(parts, how="vertical")


def record_year(
    manifest: TransformManifest,
    year: int,
    topic: BirthPctTopic,
    counts: bh.BirthYearCounts,
    extra: ExtraCounts,
    masked: Mapping[str, int],
    skipped: int,
) -> None:
    """``_births.record_year`` plus the payer and SES rows not carried, the
    expansion to one row per measure, and the no-births mask."""
    bh.record_year(manifest, year, counts, list(topic.measure_columns), skipped)
    manifest.record_filtered(
        year,
        extra.payer_total_rows,
        "all_payors_rows_duplicate_the_none_request (cross-checked)",
    )
    manifest.record_filtered(
        year,
        extra.ses_rows,
        "ses_vulnerability_rows_not_served (percents proved valid; no SES "
        "demographic category yet)",
    )
    manifest.record_filtered(
        year, extra.payer_rows_before_2008, PAYERS_BEFORE_2008_REASON
    )
    manifest.record_filtered(
        year, extra.payer_rows_not_recorded, PAYERS_NOT_RECORDED_REASON
    )
    col = topic.category_col or topic.pct_col
    for value, n in masked.items():
        manifest.record_masked(
            topic.pct_col, n, f"{NO_BIRTHS_REASON} [{col}={value}]", years=[year]
        )


def no_births_masked(manifest: TransformManifest, topic: BirthPctTopic) -> int:
    """Cells NULLed by the no-births mask (manifest), all measures."""
    return sum(
        int(e["count"])
        for e in manifest.masked_values
        if e["column"] == topic.pct_col and e["reason"].startswith(NO_BIRTHS_REASON)
    )


def finish_year(
    frame: pl.DataFrame, topic: BirthPctTopic, tally: bh.CodeTally
) -> pl.DataFrame:
    """Codes tallied and dropped, counts cast whole, then gold
    (``_births.finish_year``: harmonize, collision guard, dedup, nulling)."""
    tally.add(frame)
    frame = frame.drop(topic.pct_col + CODE, topic.count_col + CODE).with_columns(
        pl.col(topic.count_col).cast(pl.Int64), pl.col(BIRTHS).cast(pl.Int64)
    )
    return bh.finish_year(frame, topic.layout)


def build_gold(
    topic: BirthPctTopic, years: Sequence[int], manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[str, int], ProofTally]:
    """Every year read, proved, masked and finished before the next. Returns
    gold, the percent's code totals and the proof tally (both on the
    manifest)."""
    rules = rt.page_rules(bh.BIRTH_DIR, bh.MODULE)
    fips = bh.county_fips_map()
    checks: dict[str, int] = {}
    proof = ProofTally()
    codes = bh.CodeTally([topic.pct_col])
    unknown_race: dict[int, int] = {}
    parts = []
    for year in years:
        frame, counts, extra, masked = build_year(
            year, topic, manifest, checks, proof, rules
        )
        unknown_race[year] = counts.unknown_race_births
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        long = to_long(frame, topic)
        record_year(manifest, year, topic, counts, extra, masked, skipped)
        part = finish_year(long, topic, codes)
        if part.height != topic.rows_in(year):
            raise ValueError(f"{year}: {part.height} rows, not {topic.rows_in(year)}")
        logger.info(f"{year}: {part.height:,} rows ({counts.bronze_rows:,} decoded)")
        parts.append(part)
    proof.check_years(topic, years)
    if topic.category_col:
        # The category is the OASIS count measure each gold row comes from.
        mapping = {m.count: m.value for m in topic.measures}
        manifest.record_categorical(
            topic.category_col,
            mapping,
            pl.Series(list(mapping)),
            pl.Series(list(mapping.values())),
        )
    bh.check_unknown_race_years(unknown_race)
    manifest.add_note("georgia_births_of_unknown_race", unknown_race)
    manifest.add_note("summary_row_checks", checks)
    manifest.add_note("percent_proof", proof.note())
    totals = codes.record(manifest)[topic.pct_col]
    return pl.concat(parts, how="vertical"), totals, proof


# =============================================================================
# Pins and facts
# =============================================================================


def state_pin(year: int, value: str | None = None, **values) -> dict:
    """A pin on Georgia's row; ``value`` the category value (None: every
    measure's row must match, e.g. a births pin). Breakdown keys
    (``demographic``, ``mother_age``, ``payer``) default to 'all'."""
    return {"county_fips": None, "year": year, "_value": value, **values}


def county_pin(fips: str, year: int, value: str | None = None, **values) -> dict:
    return {"county_fips": fips, "year": year, "_value": value, **values}


def assert_pins(gold: pl.DataFrame, pins: Sequence[dict], topic: BirthPctTopic) -> None:
    """Stop unless each pinned row has its documented values (the percent
    rounded to 4 decimals, counts exactly). ``_births.RACE_BREAK_PINS``
    (no category value) pass as they are: every measure's row must match."""
    breakdown = {c: "all" for c in topic.breakdown_cols}
    for pin in pins:
        keys = breakdown | {k: v for k, v in pin.items() if k in breakdown}
        cond = pl.col("year") == pin["year"]
        for k, v in keys.items():
            cond = cond & (pl.col(k) == v)
        fips = pin["county_fips"]
        cond = cond & (
            pl.col("county_fips").is_null()
            if fips is None
            else pl.col("county_fips") == fips
        )
        value = pin.get("_value")
        if value is not None:
            cond = cond & (pl.col(topic.category_col) == value)
        rows = gold.filter(cond)
        want_rows = (
            1 if value is not None or not topic.category_col else len(topic.measures)
        )
        if rows.height != want_rows:
            raise ValueError(f"pin {pin}: {rows.height} rows")
        for col, want in pin.items():
            if col in keys or col in ("county_fips", "year", "_value"):
                continue
            for got in rows[col].to_list():
                if col == topic.pct_col and got is not None:
                    got = round(got, 4)
                if got != want:
                    raise ValueError(f"pin {pin}: {col} is {got}, documented {want}")


def _one_measure_births(gold: pl.DataFrame, topic: BirthPctTopic) -> pl.DataFrame:
    """The births rows once (the first measure; births repeat on each) with
    payer at 'all': the shape ``_births``' race-break facts read."""
    out = gold
    if topic.category_col:
        out = out.filter(pl.col(topic.category_col) == topic.measures[0].value)
    if topic.payer:
        out = out.filter(pl.col(PAYER_COL) == "all")
    return out.select("year", "county_fips", "demographic", MOTHER_AGE, BIRTHS)


def race_break_facts(gold: pl.DataFrame, topic: BirthPctTopic) -> dict:
    """``_births.race_break_facts`` on this topic's births (the same births
    as every births topic), for ``_births.race_break_prose``."""
    return bh.race_break_facts(_one_measure_births(gold, topic))


def check_payer_eras(gold: pl.DataFrame, topic: BirthPctTopic) -> dict[str, list[str]]:
    """Decisions 6, 5c and 5a on gold: each year's payer rows are exactly
    :func:`payers_served` (none before :data:`PAYERS_FROM`), and every one of
    them has births in Georgia. Stop otherwise. Returns them (manifest)."""
    payers = _payer_births(gold, topic)
    served = {
        str(y): sorted(g[PAYER_COL].unique().to_list())
        for (y,), g in payers.group_by("year", maintain_order=True)
    }
    with_births = {
        str(y): sorted(g[PAYER_COL].to_list())
        for (y,), g in payers.filter(
            pl.col("county_fips").is_null() & (pl.col(BIRTHS) > 0)
        ).group_by("year", maintain_order=True)
    }
    years = sorted(int(y) for y in gold["year"].unique())
    want = {str(y): sorted(payers_served(y)) for y in years if payers_served(y)}
    if served != want or with_births != want:
        raise ValueError(
            f"payer rows {served} / with births {with_births}, expected {want}; "
            "update PAYER_ERAS"
        )
    return dict(sorted(served.items()))


def _payer_births(gold: pl.DataFrame, topic: BirthPctTopic) -> pl.DataFrame:
    out = gold.filter(pl.col(PAYER_COL) != "all")
    if topic.category_col:
        out = out.filter(pl.col(topic.category_col) == topic.measures[0].value)
    return out


def gap_facts(gold: pl.DataFrame, topic: BirthPctTopic) -> dict:
    """Rows with births and their share without a percent (1-4 births with
    the measure), and the no-births rows by slice (manifest, prose)."""
    with_births = gold.filter(
        (pl.col(BIRTHS) > 0) & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    no_births = gold.filter(pl.col(BIRTHS) == 0)
    slice_ = pl.lit("all")
    for col in reversed(topic.breakdown_cols):
        slice_ = pl.when(pl.col(col) != "all").then(pl.col(col)).otherwise(slice_)
    return {
        "rows_with_births": with_births.height,
        "rows_with_births_withheld": with_births[topic.pct_col].null_count(),
        "no_births_rows": no_births.height,
        "no_births_rows_by_slice": dict(
            sorted(no_births.group_by(slice_.alias("s")).len().iter_rows())
        ),
    }


# =============================================================================
# Contract columns
# =============================================================================


def demographic_column(topic: BirthPctTopic) -> dict:
    payer = " and payer" if topic.payer else ""
    return {
        "name": "demographic",
        "type": "string",
        "nullable": False,
        "example": "all",
        "description": (
            "The mother's race and ethnicity: all; hispanic (any race) and "
            "non-Hispanic white, black, asian, native_american (American Indian "
            "or Alaska Native), pacific_islander (Native Hawaiian or Other "
            "Pacific Islander) and multiracial, plus race_unknown (our "
            "calculation: all minus those seven; unknown ethnicity, or "
            "non-Hispanic of unknown race; counts only, no percent). The race "
            "groups' counts add up to all where every group's is published (our "
            "masks NULL some: limitations). A race group's row has mother_age"
            f"{payer} = 'all' (never crossed)."
        ),
    }


def counts_masked_in(missing: Mapping | None, values: Sequence[str]) -> bool:
    """Whether the 20%-missing mask (or its 0-of-0 counts) NULLs a count on a
    row of ``values`` (one breakdown's values; :func:`mask_missing_share`'s
    facts). ``missing`` None: unknown, so True (the cautious wording)."""
    if missing is None:
        return True
    hit = set(missing.get("rows_by_slice", {})) | set(
        missing.get("zero_of_zero_rows_by_slice", {})
    )
    return bool(hit & set(values))


def mother_age_column(topic: BirthPctTopic, missing: Mapping | None = None) -> dict:
    """``missing``: :func:`mask_missing_share`'s facts; where it NULLs no
    mother's age count the add-up sentence is unqualified (data-review-claude
    Fix 2 of birth_outcomes, 2026-10-30 round 2)."""
    payer = " and payer" if topic.payer else ""
    add_up = (
        "The groups' counts add up to all where every group's is published (our "
        "20%-missing mask NULLs some: limitations)."
        if counts_masked_in(missing, bh.AGE_GROUPS)
        else "The groups' counts add up to all."
    )
    return {
        "name": MOTHER_AGE,
        "type": "string",
        "nullable": False,
        "example": "all",
        "short_description": "Mother's age group at the birth",
        "description": (
            "The mother's age at the birth, OASIS's groups: all, 10_14, 15_17, "
            "18_19, 20_24, 25_29, 30_34, 35_39, 40_44 and 45_55 (to 55 "
            f"inclusive). {add_up} A mother's "
            f"age row has demographic{payer} = 'all' (never crossed)."
        ),
    }


# ``_payer.payer_description``'s add-up sentence ("The [seven] payers never
# overlap and add up to all."), qualified for our masks.
PAYERS_ADD_UP = re.compile(r"The ((?:\w+ )?)payers never overlap and add up to all\.")
PAYERS_ADD_UP_MASKED = (
    r"The \1payers never overlap; their counts add up to all where every "
    "payer's is published (our 20%-missing mask NULLs some: limitations)."
)


PAYERS_ADD_UP_COUNTS = r"The \1payers never overlap; their counts add up to all."


def payer_add_up(description: str, *, masked: bool = True) -> str:
    """``_payer.payer_description`` with its add-up sentence qualified for
    our masks (stops if the shared wording moved). ``masked`` False: the
    20%-missing mask NULLs no payer count here, so no qualifier."""
    out, n = PAYERS_ADD_UP.subn(
        PAYERS_ADD_UP_MASKED if masked else PAYERS_ADD_UP_COUNTS, description
    )
    if n != 1:
        raise ValueError("_payer's add-up sentence moved; reword PAYERS_ADD_UP")
    return out


def payer_column(
    topic: BirthPctTopic | None = None, missing: Mapping | None = None
) -> dict:
    """``topic`` in known-status mode: the payer's own births "of known ...".
    ``missing``: :func:`mask_missing_share`'s facts (the add-up qualifier
    only where it NULLs a payer's count)."""
    own = (
        f"that payer's own births of known {topic.known_status}"
        if topic is not None and topic.known_status
        else "that payer's own births"
    )
    return {
        "name": PAYER_COL,
        "type": "string",
        "nullable": False,
        "example": "all",
        "validValues": pay.PAYER_VALUES,
        "short_description": "Payer for the delivery (Medicaid, private, ...)",
        "description": (
            payer_add_up(
                pay.payer_description(
                    "for the delivery recorded on the birth certificate",
                    bh.DEFINITIONS_URL,
                ),
                masked=counts_masked_in(missing, pay.PAYERS),
            )
            + " Payer rows have demographic and mother_age = 'all' (never "
            f"crossed). A payer's percent divides by {own}. "
            f"Payer rows start in {PAYERS_FROM}, the revised birth certificate's "
            "first full year (as births_by_payer); medicare rows exist only in "
            f"{' and '.join(map(str, MEDICARE_YEARS))} and peachcare rows only in "
            f"{', '.join(map(str, PEACHCARE_YEARS[:-1]))} and "
            f"{PEACHCARE_YEARS[-1]}, the years either has births."
        ),
    }


def percent_column(
    topic: BirthPctTopic,
    *,
    label: str,
    short: str,
    what: str,
    codes: Mapping[str, int],
    masked: int,
    components: bool,
    example: str,
    race: Mapping | None = None,
) -> dict:
    """The key metric. ``what``: what the percent counts, ``codes``: OASIS's
    percent codes over all years, ``masked``: decision 4's cells,
    ``components``: whether the counts are its numerator and denominator
    (decision 2), ``example``: a sentence quoting pinned figures, ``race``:
    :func:`mask_unknown_race`'s facts (the pooling sentence names the
    county-years it leaves out; data-review-claude Fix 4 of birth_outcomes,
    2026-10-30 round 2)."""
    n = topic.count_col
    withheld = codes.get(str(WITHHELD), 0)
    other = {k: v for k, v in codes.items() if k != str(WITHHELD)}
    other_text = "".join(
        f" Code {k} ({rt.RATE_CODE_REASONS[int(k)]}): {v:,} rows."
        for k, v in other.items()
    )
    pool = (
        f"Combine places, years or groups as SUM({n}) / SUM({BIRTHS}) over rows "
        "where both are published, never an average of percents"
        + (race_pool_clause(race) if race and race["place_years"] else "")
        + "."
        if components
        else "Never average percents across rows."
    )
    if topic.known_status:
        description = (
            f"OASIS's percent of the group's live births {what}, as a "
            f"proportion: {n} over the group's births of known "
            f"{topic.known_status} (OASIS leaves births whose value is unknown "
            "out of its denominator and does not publish it), the same place, "
            "year and group (a mother's age group, race group or payer divides "
            f"by its own births), so at least {n} / {BIRTHS}. {pool} {example}"
        )
    else:
        description = (
            f"OASIS's percent of the group's live births {what}, as a "
            f"proportion: {n} / {BIRTHS}, the same place, year and group in "
            "both (a mother's age group, race group or payer divides by its own "
            f"births). {pool} {example}"
        )
    return {
        "name": topic.pct_col,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": label,
        "short_description": short,
        "null_meaning": (
            f"OASIS withholds the percent on 1-4 births with the measure (code "
            f"-5, {withheld:,} rows over all years); where the group had no "
            "births at all in the place (num_births 0), OASIS shows 0 but a "
            f"percent of no births is undefined (our mask, {masked:,} rows); "
            f"{RACE_UNKNOWN_NO_PERCENT}{other_text} Never recompute a withheld "
            "percent from the counts."
        ),
        "description": description.strip(),
    }


def count_column(topic: BirthPctTopic, what: str, *, numerator: bool) -> dict:
    """The births with the measure. ``what``: one sentence."""
    out = {
        "name": topic.count_col,
        "type": "int64",
        "unit": "count",
        # The 20%-missing mask (decision 4) and the race mask (decision 3)
        # NULL counts.
        "nullable": True,
        "description": (
            f"{what} OASIS publishes every count, however small. race_unknown is "
            "our subtraction from OASIS's counts."
        ),
    }
    if numerator:
        out["metric_component"] = "numerator"
    return out


def births_column(
    topic: BirthPctTopic,
    *,
    denominator: bool,
    also: str,
    race: Mapping | None = None,
) -> dict:
    """Every live birth of the place and group. ``also``: the topics that
    publish the same births. ``race``: :func:`mask_unknown_race`'s facts; where
    it NULLed births the column is nullable and says why."""
    per = f", repeated on every {topic.category_col} row" if topic.category_col else ""
    role = (
        f", including births whose {topic.known_status} is unknown, so not the "
        f"percent's denominator (the births of known {topic.known_status}, which "
        "OASIS does not publish)"
        if topic.known_status
        else ", the percent's denominator"
    )
    masked = bool(race and race["cells"][BIRTHS])
    out = {
        "name": BIRTHS,
        "type": "int64",
        "unit": "count",
        "nullable": masked,
        "description": (
            "Every live birth to mothers resident in the place, in the group "
            f"(OASIS's Births){role}{per}"
            + (f", so never sum it across {topic.category_col} values" if per else "")
            + f". The same figures as {also}. race_unknown is our subtraction."
        ),
    }
    if masked:
        out["null_meaning"] = (
            race_mask_null_meaning(race).strip()
            + " The all, mother's age, payer and race_unknown rows always carry it."
        )
    if denominator:
        out["metric_component"] = "denominator"
    return out


# =============================================================================
# Quality checks (§15b)
# =============================================================================


def _in(values: Sequence[str]) -> str:
    return ", ".join(f"'{v}'" for v in values)


def _measure_cond(topic: BirthPctTopic, m: PercentMeasure) -> str:
    return f"{topic.category_col} = '{m.value}'" if topic.category_col else "TRUE"


def _year_case(values: Mapping[int, int]) -> str:
    """``CASE`` on ``year`` giving each year's value (years grouped by value;
    the most common value is the ``ELSE``)."""
    by_value: dict[int, list[int]] = {}
    for year, v in values.items():
        by_value.setdefault(v, []).append(year)
    common = max(by_value, key=lambda v: len(by_value[v]))
    whens = " ".join(
        f"WHEN year IN ({', '.join(map(str, ys))}) THEN {v}"
        for v, ys in sorted(by_value.items())
        if v != common
    )
    return f"CASE {whens} ELSE {common} END" if whens else str(common)


def _partition(
    topic: BirthPctTopic,
    name: str,
    dim: str,
    parts: Sequence[str],
    col: str,
    expected: str | None = None,
) -> dict:
    """``col`` of the ``parts`` rows adds up to the ``all`` row's, per place,
    year (and measure), with every other breakdown at 'all', where the total
    and every part are published (the missing-share mask may NULL either).
    ``expected``: SQL for the number of parts (default ``len(parts)``)."""
    others = " AND ".join(f"{c} = 'all'" for c in topic.breakdown_cols if c != dim)
    cat = f", {topic.category_col}" if topic.category_col else ""
    expected = expected or str(len(parts))
    return {
        "name": name,
        "description": (
            f"{col}: the {dim} values {', '.join(parts)} add up to all in every "
            "place and year (where the total and every part are published)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, county_fips{cat}, "
            f"SUM(CASE WHEN {dim} = 'all' THEN {col} END) AS total, "
            f"SUM(CASE WHEN {dim} IN ({_in(parts)}) THEN {col} END) AS parts_, "
            f"COUNT(CASE WHEN {dim} IN ({_in(parts)}) THEN 1 END) AS n, "
            f"COUNT(CASE WHEN {dim} IN ({_in(parts)}) THEN {col} END) AS k "
            f"FROM {{object}} WHERE {others} GROUP BY year, county_fips{cat}) "
            f"WHERE n <> {expected} OR (k = n AND total IS NOT NULL AND "
            "total <> parts_)"
        ),
        "mustBe": 0,
    }


def _partition_bounded(
    topic: BirthPctTopic,
    name: str,
    dim: str,
    parts: Sequence[str],
    col: str,
    where: str = "TRUE",
) -> dict:
    """The bounded form of :func:`_partition` (the 2026-10-30 round-2
    reviews): where our masks NULL some parts' ``col``, the all row's minus
    the published parts' lies between 0 and the births those parts hold:
    their ``num_births`` where published, and where the race mask NULLs it
    too, the all row's births less the published parts' (the parts' births
    partition the all row's). Exactly 0 where every part is published, so it
    holds the exact check's sums as well; skipped where the total is NULL.
    ``where``: SQL limiting the rows (payers: their years)."""
    others = " AND ".join(f"{c} = 'all'" for c in topic.breakdown_cols if c != dim)
    cat = f", {topic.category_col}" if topic.category_col else ""
    is_part = f"{dim} IN ({_in(parts)})"
    return {
        "name": name,
        "description": (
            f"{col}: where our masks NULL some of the {dim} values' counts, the "
            "all row's minus the published ones lies between 0 and the births of "
            "the NULL ones (their num_births, or where the race mask NULLs it, "
            "the all row's births less the published parts'), in every place "
            "and year; exactly 0 where every one is published."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, county_fips{cat}, "
            f"SUM(CASE WHEN {dim} = 'all' THEN {col} END) AS total, "
            f"MAX(CASE WHEN {dim} = 'all' THEN {BIRTHS} END) AS total_b, "
            f"COALESCE(SUM(CASE WHEN {is_part} THEN {col} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {is_part} AND {col} IS NULL THEN {BIRTHS} "
            "END), 0) AS hidden_b, "
            f"COALESCE(SUM(CASE WHEN {is_part} THEN {BIRTHS} END), 0) AS parts_b "
            f"FROM {{object}} WHERE {others} AND ({where}) GROUP BY year, "
            f"county_fips{cat}) WHERE total IS NOT NULL AND (total_b IS NULL OR "
            "total - shown < 0 OR total - shown > hidden_b + total_b - parts_b)"
        ),
        "mustBe": 0,
    }


def _counties_bounded(topic: BirthPctTopic, col: str) -> dict:
    """The bounded form of the counties' add-up check (the 2026-10-30 round-2
    reviews): where our masks NULL some counties' ``col``, Georgia's minus
    the published counties' lies between 0 and the births those county rows
    hold: their ``num_births``, or where the race mask NULLs it, the
    county-year's births of known race (all minus race_unknown). Exactly 0
    where every county is published; skipped where Georgia's is NULL."""
    cat = [topic.category_col] if topic.category_col else []
    keys = ", ".join(f"f.{k}" for k in ["year", *topic.breakdown_cols, *cat])
    county = "f.county_fips IS NOT NULL"
    hidden = f"{county} AND f.{col} IS NULL"
    cap = f"COALESCE(f.{BIRTHS}, k.known)"
    return {
        "name": f"counties_bounded_by_georgia_{col}",
        "description": (
            f"County {col}: where our masks NULL some counties', Georgia's row "
            "minus the published counties' lies between 0 and the births of the "
            "NULL county rows (their num_births, or where the race mask NULLs "
            "it, the county-year's births of known race: all minus "
            "race_unknown); exactly 0 where every county's is published."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {keys}, "
            f"SUM(CASE WHEN f.county_fips IS NULL THEN f.{col} END) AS state, "
            f"COALESCE(SUM(CASE WHEN {county} THEN f.{col} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {hidden} THEN {cap} END), 0) AS hidden, "
            f"COUNT(CASE WHEN {hidden} AND {cap} IS NULL THEN 1 END) AS open "
            "FROM {object} f LEFT JOIN (SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {BIRTHS} END) - "
            f"MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {BIRTHS} END) "
            f"AS known FROM {{object}} WHERE county_fips IS NOT NULL AND "
            f"{_race_rows_sql(topic)} GROUP BY year, county_fips) k ON f.year = "
            f"k.year AND f.county_fips = k.county_fips GROUP BY {keys}) WHERE "
            "state IS NOT NULL AND (open > 0 OR state - shown < 0 OR state - "
            "shown > hidden)"
        ),
        "mustBe": 0,
    }


def quality_checks(
    topic: BirthPctTopic,
    max_gap: Mapping[str, int],
    *,
    missing: Mapping | None = None,
    race: Mapping | None = None,
    count_null_extra: str = "FALSE",
    years: Sequence[int] | None = None,
) -> list[dict]:
    """The checks every births percent topic shares (decisions 1-6, the
    partitions and the grid). ``max_gap``: per measure value, the most births
    a row's OASIS denominator leaves out in its inexact years
    (``ProofTally.max_gap_births``). ``missing`` and ``race``: the facts of
    :func:`mask_missing_share` and :func:`mask_unknown_race`, for the checks
    that bound where a count or num_births may be NULL; ``count_null_extra``:
    SQL for rows where a topic's count is NULL for its own reason (OASIS's
    -4 years); ``years``: the years the topic serves (the grid check's
    wording; default every bronze year). A topic adds its own measure
    checks."""
    masks = []
    if race is not None:
        masks += [race_mask_check(topic), births_null_check(topic)]
    if missing is not None and race is not None:
        masks.append(count_null_check(topic, missing, count_null_extra))
    return [
        _proof_check(topic, max_gap),
        *_percent_checks(topic),
        *_sum_checks(topic),
        *_structure_checks(topic, years or bh.EXPECTED_YEARS),
        missing_share_check(topic),
        *([bounded_missing_check(topic)] if topic.known_status else []),
        *([zero_bound_check(topic)] if topic.zero_of_zero else []),
        *masks,
    ]


def _race_masked_sql(topic: BirthPctTopic, alias: str = "f") -> tuple[str, str]:
    """(join, condition): a LEFT JOIN of each place-year's all and
    race_unknown births, and the SQL true on a race group's row of a
    place-year the race mask covers (race_unknown over 20% of births). The
    joined columns are all ``t_``-prefixed, so a caller's unqualified column
    names stay unambiguous."""
    groups = _in(rt.KNOWN_RACE_GROUPS)
    k = round(1 / RACE_MASK_SHARE_MAX)
    join = (
        "LEFT JOIN (SELECT year AS t_year, county_fips AS t_fips, "
        f"MAX(CASE WHEN demographic = 'all' THEN {BIRTHS} END) AS t_all, "
        f"MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {BIRTHS} END) AS "
        f"t_unknown FROM {{object}} WHERE {_race_rows_sql(topic)} GROUP BY year, "
        f"county_fips) t ON {alias}.year = t.t_year AND {alias}.county_fips IS NOT "
        "DISTINCT FROM t.t_fips"
    )
    cond = (
        f"({alias}.demographic IN ({groups}) AND t.t_all > 0 AND "
        f"t.t_unknown * {k} > t.t_all)"
    )
    return join, cond


def race_mask_check(topic: BirthPctTopic) -> dict:
    """Decision 3 kept enforced: no race group's percent, count or births
    where the place-year's births are more than 20% race_unknown."""
    return rt.unknown_race_check(
        BIRTHS,
        [topic.pct_col, topic.count_col, BIRTHS],
        total_where=_race_rows_sql(topic),
        threshold=RACE_MASK_SHARE_MAX,
    ) | {
        "description": (
            "No race group's percent, count or num_births where the mother's "
            "race or ethnicity is unknown for more than 20% of the place-year's "
            "births (race_unknown / all num_births; our mask, the births "
            "topic's rule)."
        )
    }


def births_null_check(topic: BirthPctTopic) -> dict:
    """The converse of :func:`race_mask_check`: num_births is NULL only on a
    race group's row of a place-year the race mask covers (OASIS publishes
    every birth count)."""
    join, cond = _race_masked_sql(topic)
    return {
        "name": "births_null_only_where_race_masked",
        "description": (
            f"{BIRTHS} is NULL only on a race group's row of a place-year whose "
            "births are more than 20% race_unknown (our race mask); OASIS "
            "publishes every other birth count."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} f {join} WHERE f.{BIRTHS} IS NULL "
            f"AND NOT {cond}"
        ),
        "mustBe": 0,
    }


def count_null_check(topic: BirthPctTopic, missing: Mapping, extra: str) -> dict:
    """Where the count may be NULL, pinned to the masks' own tallies: on a
    race group's row of a race-masked place-year; on exactly
    ``missing["rows"]`` + ``missing["zero_of_zero_rows"]`` other rows, each
    with births and no percent (the 20%-missing mask and the 0-of-0 rows'
    counts); on exactly ``missing["race_unknown_counts_nulled"]``
    race_unknown rows (its residual rule); and where ``extra`` holds (a
    topic's own reason). A regression that NULLed OASIS's published counts
    anywhere else changes a total and fails."""
    n, pct = topic.count_col, topic.pct_col
    join, cond = _race_masked_sql(topic)
    zero = missing.get("zero_of_zero_rows", 0)
    other = (
        f"f.{n} IS NULL AND f.demographic <> '{rt.RACE_UNKNOWN}' AND NOT {cond} "
        f"AND NOT ({extra})"
    )
    return {
        "name": "count_null_only_where_masked",
        "description": (
            f"{n} is NULL only where a mask applies: on race groups where over "
            "20% of the place-year's births have unknown race (the race mask), "
            f"on the {missing['rows']:,} rows with births and no percent where "
            "over 20% of the row's births have an unknown value (the "
            "20%-missing mask)"
            + (
                f" and the {zero:,} rows whose percent is 0 of 0 (no birth of known "
                "status, so all are unknown)"
                if zero
                else ""
            )
            + ", and on the "
            f"{missing['race_unknown_counts_nulled']:,} race_unknown rows where "
            "an input of it is NULL under that mask"
            + ("" if extra == "FALSE" else ", besides the topic's own NULL years")
            + "."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT (SELECT COUNT(*) FROM {{object}} f {join} WHERE {other} AND "
            f"(f.{pct} IS NOT NULL OR COALESCE(f.{BIRTHS}, 0) = 0)) + "
            f"ABS((SELECT COUNT(*) FROM {{object}} f {join} WHERE {other}) - "
            f"{missing['rows'] + zero}) + ABS((SELECT COUNT(*) FROM {{object}} WHERE "
            f"demographic = '{rt.RACE_UNKNOWN}' AND {n} IS NULL AND NOT ({extra})) "
            f"- {missing['race_unknown_counts_nulled']})"
        ),
        "mustBe": 0,
    }


def bounded_missing_check(topic: BirthPctTopic) -> dict:
    """The decision 4 extension on gold (known-status mode): no 0% or
    withheld row keeps its count where its breakdown's bound
    (:func:`_bound_rows_sql`, :func:`known_status_bound` rebuilt in SQL)
    proves over 20% of its births of unknown value. NULL counts take 0 there,
    which only loosens the bound, so every place-year is tested (the round-2
    rework; it used to skip place-years with a NULL count)."""
    pct, n = topic.pct_col, topic.count_col
    k = round(1 / MISSING_SHARE_MAX)
    return {
        "name": "masked_where_bound_proves_over_20_percent_unknown",
        "description": (
            f"A 0% or withheld row (1-4 events) keeps {pct} and {n} only where "
            "OASIS's other rows cannot prove over 20% of its births of unknown "
            "value: its births of known status are at most the place's (count / "
            "percent of its total row) less the breakdown's other groups' lower "
            "bounds (count / percent where positive, else the count; a count our "
            "masks NULL counts 0, which only loosens the bound). Our mask NULLs "
            "the rest."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM ({_bound_rows_sql(topic)}) WHERE b > 0 AND d <> "
            f"'{rt.RACE_UNKNOWN}' AND bound IS NOT NULL AND ((p = 0 AND k = 0 AND "
            f"(b - bound) * {k} > b) OR (p IS NULL AND k BETWEEN 1 AND 4 AND (b - "
            f"k - bound) * {k} > b))"
        ),
        "mustBe": 0,
    }


def _proof_check(topic: BirthPctTopic, max_gap: Mapping[str, int]) -> dict:
    """Decisions 1-2: the percent is the counts' ratio, exactly outside each
    measure's inexact years and bounded by its widest gap inside them (in
    known-status mode, :func:`_known_status_proof_check`)."""
    if topic.known_status:
        return _known_status_proof_check(topic)
    n, pct = topic.count_col, topic.pct_col
    exact_terms, inexact_terms = [], []
    for m in topic.measures:
        cond = _measure_cond(topic, m)
        years = ", ".join(map(str, m.inexact_years))
        if m.inexact_years:
            inexact_terms.append(
                f"({cond} AND year IN ({years}) AND ({pct} < {n} * 1.0 / {BIRTHS} "
                f"- 1e-12 OR ({pct} > 0 AND {n} / {pct} < {BIRTHS} - "
                f"{max_gap.get(m.value, 0)} - 1e-6)))"
            )
            exact_terms.append(f"({cond} AND year NOT IN ({years}))")
        else:
            exact_terms.append(f"({cond})")
    exact_sql = (
        f"(({' OR '.join(exact_terms)}) AND ABS({pct} - {n} * 1.0 / {BIRTHS}) > "
        f"1e-9 * GREATEST(1, {pct}))"
    )
    inexact_sql = " OR ".join(inexact_terms) or "FALSE"
    inexact_text = "; ".join(
        f"{m.value} in {', '.join(map(str, m.inexact_years))}"
        for m in topic.measures
        if m.inexact_years
    )
    return {
        "name": "percent_is_count_over_births",
        "description": (
            f"{pct} = {n} / {BIRTHS} wherever published (OASIS's percent / "
            "100; proved on every bronze row), except where OASIS's "
            "denominator leaves out births of unknown value"
            + (
                f" ({inexact_text}): there the percent is at least "
                f"{n} / {BIRTHS} and its denominator at most the measure's "
                "widest gap below births"
                if inexact_text
                else ""
            )
            + "."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {pct} IS NOT NULL AND "
            f"({BIRTHS} = 0 OR {exact_sql} OR {inexact_sql})"
        ),
        "mustBe": 0,
    }


def _known_status_proof_check(topic: BirthPctTopic) -> dict:
    """Known-status mode, decisions 1-2 on gold, row by row: where positive,
    the percent's implied denominator (count / percent) is a whole number of
    births between the count and num_births (OASIS's births of known status;
    proved on every bronze row), exactly num_births outside the measure's
    inexact years; a 0 percent has a count of 0."""
    n, pct = topic.count_col, topic.pct_col
    exact = [
        f"({_measure_cond(topic, m)} AND year NOT IN "
        f"({', '.join(map(str, m.inexact_years))}))"
        if m.inexact_years
        else f"({_measure_cond(topic, m)})"
        for m in topic.measures
    ]
    return {
        "name": "percent_is_count_over_known_status_births",
        "description": (
            f"{pct} = {n} / the group's births of known {topic.known_status} "
            "(OASIS's percent / 100, proved on every bronze row): where positive, "
            f"{n} / {pct} is a whole number of births between {n} and {BIRTHS} "
            f"(so {pct} >= {n} / {BIRTHS}); where 0, {n} is 0. In a year whose "
            f"denominator leaves no birth out, {pct} = {n} / {BIRTHS}."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {pct} IS NOT NULL AND ("
            f"{BIRTHS} = 0 OR ({pct} = 0 AND {n} <> 0) OR ({pct} > 0 AND ("
            f"{n} = 0 OR ABS({n} / {pct} - ROUND({n} / {pct})) > 1e-6 OR "
            f"{n} / {pct} > {BIRTHS} + 1e-6 OR {n} / {pct} < {n} - 1e-6)) OR "
            f"(({' OR '.join(exact)}) AND ABS({pct} - {n} * 1.0 / {BIRTHS}) > "
            f"1e-9 * GREATEST(1, {pct})))"
        ),
        "mustBe": 0,
    }


def _percent_checks(topic: BirthPctTopic) -> list[dict]:
    """Decisions 3-5 and the row shape: withheld on 1-4, published otherwise,
    none without births or on race_unknown, count <= births, one breakdown
    per row, births the same on every measure."""
    n, pct = topic.count_col, topic.pct_col
    # The 0-of-0 rows lose their count with their percent (the orchestrator's
    # ruling of 2026-10-30), so a published 0 always has its percent too.
    published = f"{n} IS NOT NULL AND ({n} = 0 OR {n} >= 5)"
    checks = [
        {
            "name": "percent_withheld_on_1_to_4_births",
            "description": "OASIS withholds the percent on 1-4 births: NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {n} BETWEEN 1 AND 4 AND "
                f"{pct} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "percent_published_otherwise",
            "description": (
                "Every row with births and a published count, other than 1-4 "
                "events, has the percent (race_unknown, our residual, has none; "
                "our masks NULL the percent with its count)."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {BIRTHS} > 0 AND "
                f"{published} AND demographic <> '{rt.RACE_UNKNOWN}' AND {pct} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_percent_without_births",
            "description": (
                "Where the group had no births (num_births 0) the percent is "
                "NULL (OASIS shows 0; our mask)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {BIRTHS} = 0 AND "
                f"{pct} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_unknown_has_no_percent",
            "description": "race_unknown carries counts only.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE demographic = "
                f"'{rt.RACE_UNKNOWN}' AND {pct} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "count_never_exceeds_births",
            "description": f"{n} <= {BIRTHS} on every row.",
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {n} > {BIRTHS}",
            "mustBe": 0,
        },
        {
            "name": "one_breakdown_per_row",
            "description": (
                f"OASIS's breakdowns are never crossed: at most one of "
                f"{', '.join(topic.breakdown_cols)} is not 'all'."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                + " + ".join(
                    f"CASE WHEN {c} <> 'all' THEN 1 ELSE 0 END"
                    for c in topic.breakdown_cols
                )
                + " > 1"
            ),
            "mustBe": 0,
        },
    ]
    if topic.category_col:
        cat = topic.category_col
        keys = ", ".join(["year", "county_fips", *topic.breakdown_cols])
        checks.append(
            {
                "name": f"births_same_on_every_{cat}",
                "description": (
                    f"{BIRTHS} is the group's every birth, the same on each "
                    f"{cat} row (or NULL on all of them: the race mask), and "
                    f"every {cat} is present."
                ),
                "dimension": "consistency",
                "query": (
                    f"SELECT COUNT(*) FROM (SELECT {keys}, COUNT(DISTINCT {BIRTHS}) "
                    f"AS k, COUNT({BIRTHS}) AS nb, COUNT(*) AS rows_ FROM {{object}} "
                    f"GROUP BY {keys}) WHERE k > 1 OR nb NOT IN (0, rows_) OR "
                    f"rows_ <> {len(topic.measures)}"
                ),
                "mustBe": 0,
            }
        )
    return checks


def _sum_checks(topic: BirthPctTopic) -> list[dict]:
    """Both counts: race groups, mother's ages and payers add up to all, and
    counties to Georgia, exactly where every part is published; the bounded
    forms (the 2026-10-30 round-2 reviews) where a mask NULLs some: the
    counties for both counts, the breakdowns for the count (only the race
    mask NULLs ``num_births``, all seven race groups at once, where the
    bound would be the sum itself)."""
    checks = []
    races = [*rt.KNOWN_RACE_GROUPS, rt.RACE_UNKNOWN]
    for col in (topic.count_col, BIRTHS):
        checks.append(
            _partition(
                topic, f"race_groups_add_to_all_{col}", "demographic", races, col
            )
        )
        checks.append(
            _partition(
                topic, f"mother_ages_add_to_all_{col}", MOTHER_AGE, bh.AGE_GROUPS, col
            )
        )
        if topic.payer:
            checks.append(
                _partition(
                    topic,
                    f"payers_add_to_all_{col}",
                    PAYER_COL,
                    pay.PAYERS,
                    col,
                    expected=_year_case(
                        {y: len(payers_served(y)) for y in bh.EXPECTED_YEARS}
                    ),
                )
            )
        cat = [topic.category_col] if topic.category_col else []
        group = ", ".join(["year", *topic.breakdown_cols, *cat])
        checks.append(
            {
                "name": f"counties_add_to_georgia_{col}",
                "description": (
                    f"County {col} adds up to Georgia's row (where Georgia's "
                    "and every county's are published)."
                ),
                "dimension": "consistency",
                "query": (
                    f"SELECT COUNT(*) FROM (SELECT {group}, "
                    f"SUM(CASE WHEN county_fips IS NULL THEN {col} END) AS state, "
                    f"SUM(CASE WHEN county_fips IS NOT NULL THEN {col} END) AS "
                    "counties, COUNT(CASE WHEN county_fips IS NOT NULL THEN "
                    f"{col} END) AS k FROM {{object}} GROUP BY {group}) WHERE "
                    "k = 159 AND state IS NOT NULL AND state <> counties"
                ),
                "mustBe": 0,
            }
        )
    n = topic.count_col
    checks += [
        _partition_bounded(
            topic, f"race_groups_bounded_by_all_{n}", "demographic", races, n
        ),
        _partition_bounded(
            topic, f"mother_ages_bounded_by_all_{n}", MOTHER_AGE, bh.AGE_GROUPS, n
        ),
    ]
    if topic.payer:
        checks.append(
            _partition_bounded(
                topic,
                f"payers_bounded_by_all_{n}",
                PAYER_COL,
                pay.PAYERS,
                n,
                where=f"year >= {PAYERS_FROM}",
            )
        )
    checks += [_counties_bounded(topic, col) for col in (n, BIRTHS)]
    return checks


def _structure_checks(topic: BirthPctTopic, years: Sequence[int]) -> list[dict]:
    """Payer rows (decisions 5c and 5a), the full grid (its row range worded
    over ``years``, the years served: data-review-claude Fix 3 of
    breastfeeding, 2026-10-30 round 2), tract_geoid NULL, 2000 on."""
    checks = []
    if topic.payer:
        checks.append(
            {
                "name": "payer_recording_eras",
                "description": (
                    f"No payer rows before {PAYERS_FROM}, the revised birth "
                    "certificate's first full year; medicare rows only in "
                    f"{', '.join(map(str, MEDICARE_YEARS))} and peachcare only in "
                    f"{', '.join(map(str, PEACHCARE_YEARS))}, the years either has "
                    "births."
                ),
                "dimension": "consistency",
                "query": (
                    f"SELECT COUNT(*) FROM {{object}} WHERE payer <> 'all' AND ("
                    f"year < {PAYERS_FROM} OR (payer = 'medicare' AND year NOT IN "
                    f"({', '.join(map(str, MEDICARE_YEARS))})) OR (payer = "
                    "'peachcare' AND year NOT IN "
                    f"({', '.join(map(str, PEACHCARE_YEARS))})))"
                ),
                "mustBe": 0,
            }
        )
    rows = {y: topic.rows_in(y) for y in bh.EXPECTED_YEARS}
    served = [rows[y] for y in years]
    eras = (
        f"payers served from {PAYERS_FROM}; medicare and peachcare only in their years"
        if min(years) < PAYERS_FROM
        else "medicare and peachcare only in their years"
    )
    grid = (
        f"{min(served):,}-{max(served):,} rows ({eras})"
        if len(set(served)) > 1
        else f"{served[0]:,} rows"
    )
    measures = len(topic.measures)
    checks += [
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x its slices x "
                f"{measures} measure{'s' if measures != 1 else ''}: {grid}."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS k FROM {object} "
                f"GROUP BY year) WHERE k <> {_year_case(rows)}"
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
    return checks


# =============================================================================
# Shared prose
# =============================================================================


def one_way_sentence(topic: BirthPctTopic) -> str:
    cols = topic.breakdown_cols
    listed = ", ".join(cols[:-1]) + f" and {cols[-1]}"
    return (
        f"{listed} are never crossed: a row breaks down by one of them, the "
        "others at 'all' (OASIS's requests never cross them)."
    )


PERCENT_SENTENCE = (
    "Each percent divides by the group's own births: a mother's age group, race "
    "group or payer by its births, not by all births in the place."
)


def percent_sentence(topic: BirthPctTopic) -> str:
    """:data:`PERCENT_SENTENCE`, naming the known-status denominator."""
    if not topic.known_status:
        return PERCENT_SENTENCE
    return (
        f"Each percent divides by the group's own births of known "
        f"{topic.known_status}: a mother's age group, race group or payer by its "
        "births, not by all births in the place."
    )


NO_BIRTHS_SENTENCE = (
    "Where a group had no births in a place (num_births 0) the percent is NULL: "
    "OASIS shows 0, but a percent of no births is undefined (our mask; the "
    "counts stay 0)."
)
PAYER_ERA_SENTENCE = (
    f"Payer rows start in {PAYERS_FROM}, as in births_by_payer: before the "
    "revised birth certificate (mid-2007, per OASIS) the payer was recorded "
    f"only as medicaid or unknown (2000-{MEDICAID_ONLY_TO}) or not at all "
    f"({UNKNOWN_ONLY[0]}-{UNKNOWN_ONLY[1]}), and {PAYERS_FROM - 1} is the "
    "transition. medicare rows exist only in "
    f"{' and '.join(map(str, MEDICARE_YEARS))} and peachcare rows only in "
    f"{', '.join(map(str, PEACHCARE_YEARS[:-1]))} and {PEACHCARE_YEARS[-1]}, the "
    "years either has births (the revised certificate has no box for either, "
    "our reading); in other years no birth could carry them, so those rows "
    "are not served."
)
SES_SENTENCE = (
    "Not served: OASIS's SES-vulnerability rows (their percents are valid, each "
    "dividing by the SES group's own births, but the platform has no SES group "
    "yet) and the mother's education."
)
# race_unknown is all minus the seven groups: outside _births.UNKNOWN_RACE_YEARS
# exactly OASIS's unknown-ethnicity cell, which has a percent; in them it also
# holds non-Hispanic births of unknown race, which have none (checked every
# run by _births.check_unknown_race_years; data-review-claude Fix 4 of
# maternal_tobacco_use). None is served, so the row means one thing.
RACE_UNKNOWN_NO_PERCENT = (
    "race_unknown has no percent (our residual; OASIS publishes one only for "
    "its unknown-ethnicity cell, not served, see limitations)."
)
RACE_SENTENCE = (
    "Race groups are the mother's race and ethnicity in the platform "
    "convention: hispanic is Hispanic of any race; white, black, asian, "
    "native_american (American Indian or Alaska Native), pacific_islander "
    "(Native Hawaiian or Other Pacific Islander) and multiracial are "
    "non-Hispanic. race_unknown is our calculation, the total minus those "
    "seven (unknown ethnicity, or non-Hispanic of unknown race), so the race "
    "groups' counts add up to all where every one is published (our masks NULL "
    "some, below); it has no percent: OASIS publishes one only "
    "for its unknown-ethnicity cell, which equals race_unknown except in "
    f"{bh.UNKNOWN_RACE_YEARS[0]}-{bh.UNKNOWN_RACE_YEARS[1]} (when race_unknown "
    "also holds non-Hispanic births of unknown race), so none is served, "
    "keeping one definition."
)
MOTHER_AGE_SENTENCE = (
    "mother_age is the mother's age at the birth in OASIS's groups (10_14, "
    "15_17, 18_19, then five-year groups to 40_44, and 45_55); the groups' "
    "counts add up to all where every one is published (our 20%-missing mask "
    "NULLs some, below)."
)


def mother_age_sentence(missing: Mapping | None = None) -> str:
    """:data:`MOTHER_AGE_SENTENCE`, unqualified where the 20%-missing mask
    NULLs no mother's age count (``missing``: its facts)."""
    if counts_masked_in(missing, bh.AGE_GROUPS):
        return MOTHER_AGE_SENTENCE
    return (
        "mother_age is the mother's age at the birth in OASIS's groups (10_14, "
        "15_17, 18_19, then five-year groups to 40_44, and 45_55); the groups' "
        "counts add up to all."
    )


SUPPRESSION_SENTENCE = (
    "OASIS publishes every count, however small, and withholds the percent on "
    "1-4 births with the measure (NULL here); the platform adds no small-cell "
    "suppression of its own (its masks, below, are quality masks) and never "
    "recomputes a withheld percent."
)


def inexact_sentence(topic: BirthPctTopic, proof: ProofTally, what: str) -> str:
    """Decision 2 in prose: the years whose percent leaves births out of its
    denominator, Georgia's births left out, and the widest gaps. ``what``:
    the unknown values, e.g. "birthweight or gestational age"."""
    groups: dict[str, list[str]] = {}
    for m in topic.measures:
        if not m.inexact_years:
            continue
        georgia = proof.georgia_gap.get(m.value, {})
        runs = []
        for run in _runs(m.inexact_years):
            gaps = [georgia.get(str(y), 0) for y in run]
            span = f"{run[0]}-{run[-1]}" if len(run) > 1 else str(run[0])
            n = f"{min(gaps):,}" + (f"-{max(gaps):,}" if max(gaps) != min(gaps) else "")
            each = " a year" if len(run) > 1 else ""
            runs.append(f"{span} (Georgia: {n} births{each})")
        groups.setdefault(_and(runs), []).append(m.value)
    if not groups:
        return ""
    parts = "; ".join(f"{_and(values)} in {years}" for years, values in groups.items())
    widest = max(proof.max_gap_points.values())
    georgia = max(proof.georgia_points.values())
    return (
        f"In some years OASIS leaves births with an unknown {what} out of the "
        f"percent's denominator: {parts}. There the percent is slightly above "
        f"{topic.count_col} / {BIRTHS}, by at most {georgia:.2f} percentage points "
        f"for Georgia and up to {widest:.1f} points in groups of a few births; in "
        "every other year the two are equal (proved on every row)."
    )


def _runs(years: Sequence[int]) -> list[list[int]]:
    """Runs of consecutive years."""
    runs: list[list[int]] = []
    for y in sorted(years):
        if runs and y == runs[-1][-1] + 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    return runs


def _and(items: Sequence[str]) -> str:
    """a, b and c."""
    items = list(items)
    return ", ".join(items[:-1]) + f" and {items[-1]}" if len(items) > 1 else items[0]
