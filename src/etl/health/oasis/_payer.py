"""Shared logic for OASIS payer topics: each payer's share of the events.

An OASIS *payer topic* (``..._by_payer``; docs/health-data-sources.md, "Rows
with counts but no rates" -> "Payer topic"; ``src/etl/health/CLAUDE.md``,
"Demographics") holds the payer rows of one Data Table Tool module that offers
a payer list (hospital discharges, ER visits, the overdose and dementia
hospital modules, births). ``hospital_discharges_by_payer`` (built
2026-10-28) is the first user; ``er_visits_by_payer`` and ``births_by_payer``
are meant to reuse it unchanged. One gold table per module:

- rows: Georgia and its 159 counties x calendar year x ``cause`` (when the
  module has a cause list; the same list and codes as the module's rate
  topic) x ``payer``;
- ``payer``: the seven payers OASIS lists (:data:`PAYERS`), which never
  overlap and add up to OASIS's All Payors. **No ``all`` row** (Shane,
  2026-10-29, decision 5b): its share is always 1 and its count is the
  all-payer denominator already on every payer row, so payer has no total;
- metrics: the payer's **share** of the events (key metric, ``unit:
  proportion``), the payer's count (its ``metric_component`` numerator) and
  the all-payer count of the same place, year and cause (denominator).

**The share (decided by Shane, 2026-10-27, binding).** The payer's count /
the all-payer count for the same place, year and cause. The denominator is
every event, unknown payer included, so the payers' shares add to 1; a zero
denominator gives NULL. The share is our calculation (OASIS publishes the
counts), so ``limitations`` says so. No rate columns: OASIS's payer "rates"
divide every payer's count by the whole place's population (checked 2024 for
discharges, ER visits, dementia discharges and births), so they are not
rates of anything.

**Payers in years they could not be recorded have no rows** (Shane,
2026-10-29, decision 5a, by decision 1's rule: drop a row when no value can
exist). A topic passes its :class:`~_hospital.DropRule` s
(:func:`peachcare_rules`, :func:`birth_payer_rules`, and the cause topic's
uncodable cause) as ``PayerTopic.drop``; :func:`build_gold` proves every
dropped row has no events and records it as filtered.

Decisions implemented here (each checked on every run, the run stopping
otherwise):

1. **Decoding** goes through the rate-topic helper's public reader
   (``_rate_topic.response_files`` / ``decode_file`` / ``page_rules``, which
   wrap ``_dtt.decode``): ``null`` is zero, a negative value is a code. Only
   the module's count measure is kept.
2. **Pinned payer list.** The page's option file (``payor.json``) and every
   request must list exactly :data:`PAYER_CODES`'s labels, in order
   (:func:`check_page_payers`); a response row with any other label stops the
   run (:func:`map_payers`). Every OASIS module with a payer list had the same
   eight labels when pulled (2026-10-25/26), and the discharge module has them
   in every year 2000-2025.
3. **OASIS never suppresses a payer count** (discharges: 0 coded or NULL
   cells in 3,352,986): a coded, NULL or fractional count stops the run
   (:func:`check_counts`). So nothing here can undo a suppression.
4. **Summary rows are cross-checks only** (:func:`check_summary_rows`):
   ``County Summary`` equals ``Georgia``; ``Selected Payors Total`` equals
   ``All Payors``; the seven payers add up to ``All Payors`` exactly in every
   place and cause (the partition the share relies on); ``Selected Causes
   Total`` equals the sum of the selected categories (a mutually exclusive
   list) or of the selected listed causes (a nested list), per payer.
5. **The denominator is the rate topic's counts.** OASIS's ``All Payors``
   row must equal the module's ``none`` (no breakdown) response for the same
   place, year and cause (:func:`check_all_payers_match_none`), so the payer
   topic's all-payer count repeats the rate topic's counts exactly; each
   topic's description says never to add across the two. The ``All Payors``
   row itself is then dropped (decision 5b).
6. **Gold layout and finish** follow the rate topics: Georgia is OASIS's own
   ``Georgia`` row (``_rate_topic.attach_geography``), county names map to
   FIPS through the page's ``geographies.json`` checked against the counties
   dimension (``_rate_topic.county_fips_map``), each year is read, checked
   and finished before the next, and gold is exported a year at a time.

What a sibling wires (``hospital_discharges_by_payer`` is the worked
example):

- a :class:`PayerTopic`: module file prefix, bronze directory, a
  :class:`PayerMeasure` (the OASIS count measure and its gold names), the
  module's cause list (``None`` for births) and the first year;
- the run: ``_rate_topic.check_bronze_years(topic, years)``,
  :func:`check_page_payers`, for a nested list
  ``_rate_topic.check_page_cause_tree(topic)`` (both read only
  ``bronze_dir``, ``module``, ``causes`` and ``first_year``, which a
  :class:`PayerTopic` carries), :func:`build_gold`, the topic's pins
  (:func:`assert_pins`) and facts, and :func:`export_by_year`;
- the contract: :func:`payer_column`, :func:`share_column`,
  :func:`count_column`, :func:`total_column` (in that order after ``cause``),
  :func:`share_quality_checks` (plus :func:`cause_hierarchy_checks` for a
  nested list), :func:`payer_non_additive`, :func:`payer_partition` (the
  contract ``partitions`` declaration: no total row, the payers' shares add
  up to 1, so every consumer shows the payer mix), ``suppressed_to_null=False``
  (nothing is suppressed), and :func:`limitations_lead` at the start of
  ``limitations`` (Data Talk reads only about 500 characters).

Not here: anything module-specific (pinned figures, the coding shifts a
module shows, its cause glosses and coverage prose), which the topic adds.
"""

from __future__ import annotations

import gc
import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _rate_topic as rt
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

PAYER_COL = "payer"  # gold column
PAYER_DIM = "Payor"  # OASIS's row dimension (and request field)
PAYER_BREAKDOWN = "payer"  # file-name part of the payer requests
NONE_BREAKDOWN = "none"
PAYER_TOTAL_LABEL = "All Payors"
SELECTED_PAYERS = "Selected Payors Total"

# OASIS label -> gold code, in the page's order (payor.json; decision 2).
PAYER_CODES: dict[str, str] = {
    PAYER_TOTAL_LABEL: "all",
    "Medicaid payors": "medicaid",
    "Medicare payors": "medicare",
    "Private Insurance": "private_insurance",
    "Self-Pay payors": "self_pay",
    "Peachcare payors": "peachcare",
    "All other payors": "other",
    "Unknown payors": "unknown",
}
PAYER_VALUES: list[str] = list(PAYER_CODES.values())  # all first (ACSC's enum)
PAYERS: tuple[str, ...] = tuple(c for c in PAYER_VALUES if c != "all")  # the seven

# Decision 5b (Shane, 2026-10-29): a payer topic has no all row.
TOTAL_ROW_REASON = (
    "payer_all_row_dropped (decision 5b, Shane 2026-10-29): its share is always "
    "1 and its count is the all-payer denominator already on every payer row, "
    "so payer has no total"
)

# Decision 5a (Shane, 2026-10-29): payers in years they could not be recorded.
# OASIS's hospital data records no PeachCare stay or visit before 2006 (the
# program began in 1998): 0 in every place and cause, so its rows are dropped.
PEACHCARE_RECORDED_FROM = 2006
PEACHCARE_REASON = (
    "payer_not_recorded (decision 5a, Shane 2026-10-29): OASIS's hospital data "
    "records no PeachCare stay or visit before 2006 (0 in every place and cause, "
    "though the program began in 1998), so peachcare's rows of those years are "
    "dropped, not served as zeros"
)
# The 2003 standard birth certificate has no Medicare or PeachCare box: births
# carry them only in these years (0 in every place in every other year).
BIRTH_PAYERS_RECORDED_IN: dict[str, tuple[int, ...]] = {
    "medicare": (2013, 2014),
    "peachcare": (2013, 2014, 2016),
}
BIRTH_PAYER_REASON = (
    "payer_not_recorded (decision 5a, Shane 2026-10-29): the birth certificate "
    "has no box for this payer, and no birth in any place carries it this year, "
    "so its rows are dropped, not served as zeros"
)


def peachcare_rules(years: Sequence[int]) -> tuple[hosp.DropRule, ...]:
    """PeachCare's rows of ``years`` before :data:`PEACHCARE_RECORDED_FROM`
    (the hospital modules)."""
    early = tuple(y for y in years if y < PEACHCARE_RECORDED_FROM)
    return (
        (hosp.DropRule(PAYER_COL, "peachcare", early, PEACHCARE_REASON),)
        if early
        else ()
    )


def birth_payer_rules(years: Sequence[int]) -> tuple[hosp.DropRule, ...]:
    """Medicare's and PeachCare's rows of ``years`` outside
    :data:`BIRTH_PAYERS_RECORDED_IN` (births)."""
    return tuple(
        hosp.DropRule(
            PAYER_COL, payer, hosp.years_except(years, kept), BIRTH_PAYER_REASON
        )
        for payer, kept in BIRTH_PAYERS_RECORDED_IN.items()
    )


# What each payer covers, from OASIS's definitions (DefMorb.html, "Payor":
# "the primary entity responsible for payment of services"; the same list on
# every module's page).
PAYER_GLOSS: dict[str, str] = {
    "medicaid": "Medicaid (Title XIX)",
    "medicare": (
        "Medicare: people 65 and older, some disabled people under 65, and people "
        "with end-stage kidney disease"
    ),
    "private_insurance": (
        "OASIS: Private Insurance, which includes Blue Cross/Blue Shield, HMO and "
        "other managed care, commercial insurance, PPO and POS plans and the State "
        "Health Benefit Plan"
    ),
    "self_pay": (
        "OASIS: Self-Pay: no proof of insurance, patients filing their own claims "
        "or paying their own bills, Hill-Burton and charity cases"
    ),
    "peachcare": (
        "PeachCare for Kids, Georgia's Children's Health Insurance Program, for "
        "children through 18 who do not qualify for Medicaid"
    ),
    "other": "OASIS: All other payors (all other plans)",
    "unknown": "OASIS: Unknown payors (no payer recorded)",
}


# =============================================================================
# Topic specification
# =============================================================================


@dataclass(frozen=True)
class PayerMeasure:
    """The OASIS count measure a payer topic reads, and its gold columns.

    ``count`` is the OASIS measure ("Hospital Discharges"); ``count_col`` its
    gold column, the payer's count ("num_discharges"); ``share_col`` the key
    metric ("pct_of_discharges", ``pct_of_<denominator>`` per the canonical
    vocabulary). The all-payer count is ``<count_col>_all_payers``.
    """

    count: str
    count_col: str
    share_col: str

    @property
    def total_col(self) -> str:
        return f"{self.count_col}_all_payers"

    @property
    def columns(self) -> dict[str, str]:
        """OASIS measure -> gold column (the projection read from bronze)."""
        return {self.count: self.count_col}


@dataclass(frozen=True)
class PayerTopic:
    """What a payer transform supplies, and its gold layout.

    Carries ``module``, ``bronze_dir``, ``causes`` and ``first_year``, the
    attributes ``_rate_topic.check_bronze_years`` and
    ``_rate_topic.check_page_cause_tree`` read, so both take a PayerTopic.
    ``check_none`` cross-checks the All Payors rows against the module's
    ``none`` responses (decision 5). ``drop``: the rows of a payer (or cause)
    in years it could not be recorded (decisions 1 and 5a).
    """

    module: str  # file-name prefix and page script name, e.g. "discharge"
    bronze_dir: Path
    measure: PayerMeasure
    causes: rt.CauseList | None = None
    first_year: int = rt.FIRST_YEAR
    check_none: bool = True
    drop: tuple[hosp.DropRule, ...] = ()

    def payers_in(self, year: int) -> tuple[str, ...]:
        """The payers with rows in ``year`` (the seven less those dropped)."""
        gone = {r.value for r in self.drop if r.column == PAYER_COL and r.applies(year)}
        return tuple(p for p in PAYERS if p not in gone)

    def causes_in(self, year: int) -> int:
        """The causes with rows in ``year`` (1 for a topic without causes)."""
        if not self.causes:
            return 1
        gone = {r.value for r in self.drop if r.column == "cause" and r.applies(year)}
        return len(self.causes.codes) - len(gone)

    def rows_in(self, year: int, places: int = 160) -> int:
        """Gold rows of ``year``: places x causes x payers."""
        return places * self.causes_in(year) * len(self.payers_in(year))

    @property
    def keys(self) -> list[str]:
        """Grain of one year's frame before geography mapping."""
        return [rt.GEO, *(["cause"] if self.causes else []), PAYER_COL]

    @property
    def metric_columns(self) -> list[str]:
        """Key metric (the share), the payer's count, the all-payer count."""
        m = self.measure
        return [m.share_col, m.count_col, m.total_col]

    @property
    def natural_keys(self) -> list[str]:
        cause = ["cause"] if self.causes else []
        return ["year", "county_fips", "tract_geoid", *cause, PAYER_COL]

    @property
    def standard_columns(self) -> list[str]:
        """Gold column order (``detail_level`` last; export drops it)."""
        return [*self.natural_keys, *self.metric_columns, "detail_level"]

    @property
    def target_types(self) -> dict[str, pl.DataType]:
        m = self.measure
        return {
            "year": pl.Int32,
            "county_fips": pl.Utf8,
            "tract_geoid": pl.Utf8,
            **({"cause": pl.Utf8} if self.causes else {}),
            PAYER_COL: pl.Utf8,
            m.share_col: pl.Float64,
            m.count_col: pl.Int64,
            m.total_col: pl.Int64,
            "detail_level": pl.Utf8,
        }

    @property
    def dedup_keys(self) -> dict[str, list[str]]:
        cause = ["cause"] if self.causes else []
        return {
            "state": ["year", *cause, PAYER_COL],
            "county": ["year", "county_fips", *cause, PAYER_COL],
        }


@dataclass
class PayerYearCounts:
    """Row accounting for one year, recorded on the manifest."""

    bronze_rows: int = 0
    summary_rows: int = 0
    none_rows_checked: int = 0
    total_rows: int = 0  # the all rows dropped (decision 5b)
    files: list[tuple[str, int]] = field(default_factory=list)  # name, rows


# =============================================================================
# Checks on the page, the requests and the responses
# =============================================================================


def check_page_payers(topic: PayerTopic) -> list[str]:
    """Stop unless the page's payer list is :data:`PAYER_CODES`, in order.

    Reads the option file the page script names (``WQ.catalog.payors``,
    ``config/data/payor.json``). Returns the labels, for the manifest.
    """
    catalog = rt.page_script(topic.bronze_dir, topic.module).catalog
    path = topic.bronze_dir / "config" / catalog["payors"]
    served = [
        item["value"] for item in json.loads(path.read_text(encoding="utf-8-sig"))
    ]
    if served != list(PAYER_CODES):
        raise ValueError(
            f"{topic.module}: the page's payer list changed: {served}; update "
            "PAYER_CODES, the glosses and the prose."
        )
    return served


def _assert_equal(
    left: pl.DataFrame,
    right: pl.DataFrame,
    on: list[str],
    col: str,
    what: str,
    where: str,
) -> int:
    """Stop unless ``left`` and ``right`` hold the same keys and values of
    ``col``; returns the rows compared."""
    if left.height != right.height:
        raise ValueError(f"{where}: {what}: {left.height} rows vs {right.height}")
    joined = left.join(right, on=on, how="full", suffix="_r", coalesce=True)
    bad = joined.filter(
        pl.col(col).is_null()
        | pl.col(f"{col}_r").is_null()
        | (pl.col(col) != pl.col(f"{col}_r"))
    )
    if bad.height:
        raise ValueError(f"{where}: {what} differs on {bad.height} rows: {bad.head(5)}")
    return left.height


def check_request(request: dict, topic: PayerTopic, where: str) -> None:
    """The request selects every payer, stratified, and the topic's causes."""
    if request.get(PAYER_DIM) != list(PAYER_CODES) or not request.get("stratifyPayor"):
        raise ValueError(
            f"{where}: request payers {request.get(PAYER_DIM)} (stratified: "
            f"{request.get('stratifyPayor')}) are not the pinned list"
        )
    if topic.causes and request.get("CauseSource") != topic.causes.source:
        raise ValueError(f"{where}: CauseSource {request.get('CauseSource')}")


def check_counts(frame: pl.DataFrame, count: str, where: str) -> None:
    """Decision 3: every count published, whole and >= 0."""
    coded = frame.filter(pl.col(count + rt.CODE).is_not_null()).height
    nulls = frame[count].null_count()
    bad = frame.filter(
        pl.col(count).is_not_null()
        & ((pl.col(count) != pl.col(count).round(0)) | (pl.col(count) < 0))
    ).height
    if coded or nulls or bad:
        raise ValueError(
            f"{where}: {coded} coded, {nulls} NULL and {bad} fractional or negative "
            f"{count}: OASIS was found to publish every payer count; revisit "
            "the payer decisions (suppression, residuals, prose)."
        )


def check_summary_rows(
    frame: pl.DataFrame, topic: PayerTopic, where: str, checks: dict[str, int]
) -> None:
    """Decision 4 on one decoded response (summary rows still in); stop on any
    mismatch. Adds the rows compared to ``checks`` per check name."""
    count = topic.measure.count_col
    has_cause = "Cause" in frame.columns
    if PAYER_DIM not in frame.columns:
        raise ValueError(f"{where}: no {PAYER_DIM} row dimension")
    labels = set(frame[PAYER_DIM].unique())
    expected = set(PAYER_CODES) | {SELECTED_PAYERS}
    if labels != expected:
        raise ValueError(
            f"{where}: payer labels {sorted(labels ^ expected)} differ from the "
            "pinned list: update PAYER_CODES and the prose"
        )

    def _add(name: str, n: int) -> None:
        checks[name] = checks.get(name, 0) + n

    dims = [d for d in ("Cause", PAYER_DIM) if d in frame.columns]
    # County Summary: OASIS's total over the selected places = the Georgia row.
    if (frame[rt.GEO] == rt.COUNTY_SUMMARY).any():
        _add(
            "county_summary_equals_georgia",
            _assert_equal(
                frame.filter(pl.col(rt.GEO) == rt.COUNTY_SUMMARY).select(
                    dims + [count]
                ),
                frame.filter(pl.col(rt.GEO) == rt.STATE).select(dims + [count]),
                dims,
                count,
                "County Summary vs Georgia",
                where,
            ),
        )
    # The payer partition, wide: Selected Payors Total = All Payors = the sum
    # of the seven payers, in every place and cause (summary causes included).
    index = [rt.GEO, *(["Cause"] if has_cause else [])]
    wide = frame.pivot(on=PAYER_DIM, index=index, values=count)
    seven = [label for label in PAYER_CODES if label != PAYER_TOTAL_LABEL]
    bad = wide.filter(
        (pl.col(SELECTED_PAYERS) != pl.col(PAYER_TOTAL_LABEL))
        | (pl.sum_horizontal(seven) != pl.col(PAYER_TOTAL_LABEL))
    )
    if bad.height:
        raise ValueError(
            f"{where}: the seven payers do not add up to {PAYER_TOTAL_LABEL} (or "
            f"{SELECTED_PAYERS} differs from it) on {bad.height} rows: {bad.head(5)}"
        )
    _add("payers_add_up_to_all_payors", wide.height)
    if has_cause and topic.causes:
        _check_selected_causes(frame, topic.causes, count, where, _add)


def _check_selected_causes(frame, causes: rt.CauseList, count: str, where, add):
    """``Selected Causes Total`` per place and payer: the sum of the selected
    categories (exclusive list) or of the selected listed causes (nested)."""
    rest = [rt.GEO, PAYER_DIM]
    has_total = bool((frame["Cause"] == rt.SELECTED_CAUSES).any())
    if not has_total:
        if causes.selected_total and frame["Cause"].n_unique() > 1:
            raise ValueError(f"{where}: several causes and no {rt.SELECTED_CAUSES}")
        return
    total = frame.filter(pl.col("Cause") == rt.SELECTED_CAUSES).select(rest + [count])
    if causes.groups is not None:
        parts = frame.filter(pl.col("Cause").is_in(causes.listed_labels))
        name = "selected_causes_total_equals_sum_of_listed_causes"
    else:
        parts = frame.filter(
            ~pl.col("Cause").is_in([rt.SELECTED_CAUSES, causes.total_label])
        )
        name = "selected_causes_total_equals_sum"
    summed = (
        parts.group_by(rest).agg(pl.col(count).sum().alias("_parts"))
        if parts.height
        else pl.DataFrame(schema={**{c: pl.Utf8 for c in rest}, "_parts": pl.Float64})
    )
    # A batch of groups alone selects no listed cause: its total is 0.
    joined = total.join(summed, on=rest, how="left").with_columns(
        pl.col("_parts").fill_null(0)
    )
    bad = joined.filter(pl.col(count) != pl.col("_parts"))
    if bad.height:
        raise ValueError(
            f"{where}: {rt.SELECTED_CAUSES} is not the sum of the selected causes "
            f"on {bad.height} rows: {bad.head(5)}"
        )
    add(name, joined.height)


def check_all_payers_match_none(
    topic: PayerTopic,
    year: int,
    rules,
    all_rows: pl.DataFrame,
    checks: dict[str, int],
) -> int:
    """Decision 5: OASIS's ``All Payors`` rows (``all_rows``: Geography,
    Cause?, the count) equal the module's ``none`` responses for the year,
    place by place and cause by cause. Returns the ``none`` rows read."""
    count = topic.measure.count_col
    slug = topic.causes.slug if topic.causes else None
    fill = ["Cause"] if topic.causes else []
    keys = [rt.GEO, *fill]
    parts = []
    read = 0
    for path in rt.response_files(
        topic.bronze_dir, topic.module, year, NONE_BREAKDOWN, slug
    ):
        frame, _ = rt.decode_file(
            path, rules, topic.measure.columns, year=year, fill_dims=fill
        )
        read += frame.height
        parts.append(frame.filter(~pl.col("is_summary")).select(keys + [count]))
    none = pl.concat(parts, how="vertical")
    n = _assert_equal(
        all_rows.select(keys + [count]),
        none,
        keys,
        count,
        f"{PAYER_TOTAL_LABEL} vs the none responses",
        f"{topic.module} {year}",
    )
    checks["all_payors_equals_none_response"] = (
        checks.get("all_payors_equals_none_response", 0) + n
    )
    return read


# =============================================================================
# One year
# =============================================================================


def map_payers(frame: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """``Payor`` -> ``payer`` (decision 2: an unknown label stops the run)."""
    unknown = sorted(set(frame[PAYER_DIM].unique()) - set(PAYER_CODES))
    if unknown:
        raise ValueError(f"payer labels not in PAYER_CODES: {unknown}")
    mapped = frame.with_columns(
        pl.col(PAYER_DIM).replace_strict(PAYER_CODES).alias(PAYER_COL)
    )
    manifest.record_categorical(
        PAYER_COL, PAYER_CODES, mapped[PAYER_DIM], mapped[PAYER_COL]
    )
    return mapped.drop(PAYER_DIM)


def map_causes(
    frame: pl.DataFrame, causes: rt.CauseList, manifest: TransformManifest, year: int
) -> pl.DataFrame:
    """``Cause`` -> ``cause``; every label of the list present, none other."""
    seen = set(frame["Cause"].unique())
    unknown = sorted(seen - set(causes.codes))
    missing = sorted(set(causes.codes) - seen)
    if unknown or missing:
        raise ValueError(
            f"{year}: {causes.source}: causes not in the map {unknown}, missing "
            f"{missing}"
        )
    mapped = frame.with_columns(
        pl.col("Cause").replace_strict(causes.codes).alias("cause")
    )
    manifest.record_categorical("cause", causes.codes, mapped["Cause"], mapped["cause"])
    return mapped.drop("Cause")


def add_share(frame: pl.DataFrame, topic: PayerTopic) -> pl.DataFrame:
    """The all-payer count beside every payer row, and the share.

    ``total_col`` = the ``all`` row's count of the same place (and cause);
    ``share_col`` = count / total_col, NULL where total_col is 0 (a share of
    no events is undefined; the binding decision). The ``all`` row's share is
    then 1 wherever it has events.
    """
    m = topic.measure
    group = [k for k in topic.keys if k != PAYER_COL]
    totals = frame.filter(pl.col(PAYER_COL) == "all").select(
        group + [pl.col(m.count_col).alias(m.total_col)]
    )
    if totals.height != frame.select(group).unique().height:
        raise ValueError("a place and cause without exactly one all-payer row")
    out = frame.join(totals, on=group, how="left", validate="m:1")
    return out.with_columns(
        pl.when(pl.col(m.total_col) > 0)
        .then(pl.col(m.count_col) / pl.col(m.total_col))
        .otherwise(None)
        .alias(m.share_col)
    )


def read_year(
    topic: PayerTopic,
    year: int,
    manifest: TransformManifest,
    rules,
    checks: dict[str, int],
) -> tuple[pl.DataFrame, PayerYearCounts]:
    """One year's rows at the gold grain (``Geography`` still a name):
    Geography, cause?, payer, count, total, share. Every response checked
    (decisions 2-5), summary rows dropped."""
    counts = PayerYearCounts()
    m = topic.measure
    fill = ["Cause"] if topic.causes else []
    slug = topic.causes.slug if topic.causes else None
    frames = []
    for path in rt.response_files(
        topic.bronze_dir, topic.module, year, PAYER_BREAKDOWN, slug
    ):
        frame, request = rt.decode_file(
            path, rules, m.columns, year=year, fill_dims=fill
        )
        check_request(request, topic, path.name)
        counts.bronze_rows += frame.height
        counts.files.append((f"{year}/{path.name}", frame.height))
        check_counts(frame, m.count_col, path.name)
        check_summary_rows(frame, topic, path.name, checks)
        counts.summary_rows += int(frame["is_summary"].sum())
        frames.append(
            frame.filter(~pl.col("is_summary")).select(
                [rt.GEO, *fill, PAYER_DIM, m.count_col]
            )
        )
    frame = pl.concat(frames, how="vertical")
    if topic.check_none:
        counts.none_rows_checked = check_all_payers_match_none(
            topic,
            year,
            rules,
            frame.filter(pl.col(PAYER_DIM) == PAYER_TOTAL_LABEL),
            checks,
        )
    frame = map_payers(frame, manifest)
    if topic.causes:
        frame = map_causes(frame, topic.causes, manifest, year)
    frame = add_share(frame, topic)
    # Decision 5b: the all row's count is now every payer row's denominator.
    total = pl.col(PAYER_COL) == "all"
    counts.total_rows = frame.filter(total).height
    return frame.filter(~total), counts


def record_year(
    manifest: TransformManifest,
    topic: PayerTopic,
    year: int,
    counts: PayerYearCounts,
    skipped: int,
) -> None:
    """Row accounting: decoded payer rows in, every row not carried named."""
    manifest.record_bronze(year, counts.bronze_rows)
    for name, rows in counts.files:
        manifest.record_file(
            Path(name), year, PAYER_BREAKDOWN, rows, list(topic.measure.columns)
        )
    manifest.record_filtered(
        year, counts.summary_rows, "oasis_summary_rows_cross_check_only"
    )
    manifest.record_filtered(year, skipped, "not_georgia_or_a_county")
    manifest.record_filtered(year, counts.total_rows, TOTAL_ROW_REASON)
    if counts.none_rows_checked:
        manifest.notes.setdefault("none_rows_read_for_cross_check", {})[str(year)] = (
            counts.none_rows_checked
        )


def finish_year(topic: PayerTopic, frame: pl.DataFrame) -> pl.DataFrame:
    """One year's rows (with ``year`` and geography) as gold: harmonized,
    the collision guard, the dedup and geography nulling.

    Dedup tie-break: a no-op by construction (each key is built once from
    one response row); were a key ever repeated, the row with the larger
    (published) count would be kept, after the guard has stopped on any
    repeated key with different figures.
    """
    m = topic.measure
    frame = frame.with_columns(
        pl.col(m.count_col).cast(pl.Int64), pl.col(m.total_col).cast(pl.Int64)
    )
    columns = topic.standard_columns
    (frame,) = harmonize_columns([frame.select(columns)], columns, topic.target_types)
    assert_no_natural_key_collisions(
        frame, natural_keys=topic.natural_keys, metric_cols=topic.metric_columns
    )
    frame = deduplicate_by_levels(frame, topic.dedup_keys, sort_col=m.count_col)
    return null_aggregate_geography(
        frame,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def build_gold(
    topic: PayerTopic, years: Sequence[int], manifest: TransformManifest
) -> pl.DataFrame:
    """Every year read, checked and finished before the next is read; then
    the year's ``topic.drop`` rows dropped (each proved to have no events,
    recorded as filtered).

    Writes the manifest notes ``summary_row_checks`` and ``payer_labels``.
    Returns the gold frame (the years concatenated without a rechunk).
    """
    count = topic.measure.count_col
    drop = [
        hosp.DropRule(r.column, r.value, r.years, r.reason, (count, *r.zero))
        for r in topic.drop
    ]
    rules = rt.page_rules(topic.bronze_dir, topic.module)
    fips = rt.county_fips_map(topic.bronze_dir)
    checks: dict[str, int] = {}
    parts = []
    for year in years:
        frame, counts = read_year(topic, year, manifest, rules, checks)
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        record_year(manifest, topic, year, counts, skipped)
        part = finish_year(topic, frame)
        part, _ = hosp.drop_rules(part, drop, manifest, year=year)
        if part.height != topic.rows_in(year):
            raise ValueError(
                f"{year}: {part.height:,} gold rows, expected {topic.rows_in(year):,}"
            )
        logger.info(
            f"{year}: {part.height:,} rows from {len(counts.files)} responses "
            f"({counts.bronze_rows:,} decoded rows)"
        )
        parts.append(part)
        del frame, part
        gc.collect()
    manifest.add_note("summary_row_checks", checks)
    manifest.add_note("payer_labels", PAYER_CODES)
    gold = pl.concat(parts, how="vertical", rechunk=False)
    for column in {PAYER_COL, *(r.column for r in drop)}:
        hosp.prune_gold_values(manifest, column, gold)
    return gold


def export_by_year(
    gold: pl.DataFrame, gold_dir: Path, topic: PayerTopic, years: Sequence[int]
) -> None:
    """``export_to_parquet`` one year at a time (it sorts a full copy of what
    it gets; every file is one year's, so the bytes are the same)."""
    for year in years:
        export_to_parquet(
            gold.filter(pl.col("year") == year),
            gold_dir,
            topic.standard_columns,
            detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
        )


# =============================================================================
# Facts and pins
# =============================================================================


def state_pin(year: int, payer: str, cause: str | None = "all", **values) -> dict:
    """A pin on Georgia's row (``cause=None`` for a topic without causes)."""
    keys = {"county_fips": None, "year": year, PAYER_COL: payer}
    return keys | ({"cause": cause} if cause is not None else {}) | values


def assert_pins(gold: pl.DataFrame, pins: Sequence[dict], share_col: str) -> None:
    """Stop the run unless each pinned row has its documented values.

    A pin is ``{"county_fips": ... | None, "year", "payer", "cause"?, <col>:
    value, ...}``; the share is compared rounded to 4 decimals (0.01 of a
    percentage point), counts exactly.
    """
    for pin in pins:
        keys = {k: v for k, v in pin.items() if k in ("year", PAYER_COL, "cause")}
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
            if col == share_col and got is not None:
                got = round(got, 4)
            if got != want:
                raise ValueError(f"pin {pin}: {col} is {got}, documented {want}")


def state_shares(
    gold: pl.DataFrame, topic: PayerTopic, year: int
) -> dict[str, float | None]:
    """Georgia's share per payer in ``year`` (all causes when the topic has
    causes), in :data:`PAYERS` order; a payer with no rows that year is left
    out."""
    m = topic.measure
    cond = pl.col("county_fips").is_null() & (pl.col("year") == year)
    if topic.causes:
        cond = cond & (pl.col("cause") == "all")
    rows = dict(gold.filter(cond).select(PAYER_COL, m.share_col).iter_rows())
    return {p: rows[p] for p in PAYERS if p in rows}


def first_years_with_events(gold: pl.DataFrame, topic: PayerTopic) -> dict:
    """Per payer, the first year Georgia's count (all causes) is above 0: a
    payer that starts late was not recorded before (prose and pins)."""
    m = topic.measure
    cond = pl.col("county_fips").is_null() & (pl.col(m.count_col) > 0)
    if topic.causes:
        cond = cond & (pl.col("cause") == "all")
    firsts = gold.filter(cond).group_by(PAYER_COL).agg(pl.col("year").min())
    return dict(sorted(firsts.iter_rows()))


# =============================================================================
# County payer-coding blocks (the screen every payer topic runs)
# =============================================================================
#
# A county-year where one payer's share sits far from that county's usual
# level, mostly for a year or a few, probably reflects one hospital's (or
# birth facility's) payer coding, not the county's payer mix. Each topic keeps
# its own thresholds and pins the flagged set (a re-pull that changes it stops
# the run until the set and the prose are updated); the screen is shared.


def screen_rows(
    gold: pl.DataFrame, topic: PayerTopic, *, from_year: int | None = None
) -> pl.DataFrame:
    """The county payer rows the screen reads (``cause = 'all'`` where the
    topic has causes; never a total row; ``from_year`` on), each with ``med``,
    the county and payer's median share over those years."""
    share = topic.measure.share_col
    cond = pl.col("county_fips").is_not_null() & (pl.col(PAYER_COL) != "all")
    if topic.causes:
        cond = cond & (pl.col("cause") == "all")
    if from_year is not None:
        cond = cond & (pl.col("year") >= from_year)
    return gold.filter(cond).with_columns(
        med=pl.col(share).median().over("county_fips", PAYER_COL)
    )


def flag_coding_blocks(
    rows: pl.DataFrame,
    topic: PayerTopic,
    *,
    points: float,
    min_events: int,
    min_events_by_payer: Mapping[str, int] | None = None,
) -> pl.DataFrame:
    """``rows`` (:func:`screen_rows`) whose share is more than ``points`` from
    the county's median, in a county-year with at least ``min_events`` events
    (``min_events_by_payer`` overrides the floor for some payers)."""
    m = topic.measure
    floor: pl.Expr = pl.lit(min_events)
    for payer, n in (min_events_by_payer or {}).items():
        floor = pl.when(pl.col(PAYER_COL) == payer).then(n).otherwise(floor)
    return rows.filter(
        ((pl.col(m.share_col) - pl.col("med")).abs() > points)
        & (pl.col(m.total_col) >= floor)
    )


def blocks_by_year(
    flagged: pl.DataFrame, names: Mapping[str, str]
) -> dict[int, tuple[str, ...]]:
    """The flagged county-years as ``{year: (county names, sorted)}``."""
    found: dict[int, tuple[str, ...]] = {}
    for year, fips in flagged.select("year", "county_fips").unique().iter_rows():
        found[int(year)] = tuple(sorted({*found.get(int(year), ()), names[fips]}))
    return dict(sorted(found.items()))


def check_coding_blocks(
    found: Mapping[int, tuple[str, ...]], pinned: Mapping[int, tuple[str, ...]]
) -> None:
    """Stop unless the screen flags exactly the pinned county-years."""
    if dict(found) != dict(pinned):
        raise ValueError(
            f"payer coding blocks moved: {dict(found)}; update CODING_BLOCKS and "
            "the prose"
        )


def year_runs(years: Sequence[int]) -> list[tuple[int, int]]:
    """Consecutive runs of years: [2002, 2003, 2005] -> [(2002, 2003),
    (2005, 2005)]."""
    out: list[tuple[int, int]] = []
    for year in sorted(years):
        if out and year == out[-1][1] + 1:
            out[-1] = (out[-1][0], year)
        else:
            out.append((year, year))
    return out


def run_text(run: tuple[int, int]) -> str:
    """'2007' or '2007-2009'."""
    return str(run[0]) if run[0] == run[1] else f"{run[0]}-{run[1]}"


def blocks_by_county(
    blocks: Mapping[int, Sequence[str]],
) -> dict[str, list[tuple[int, int]]]:
    """A pinned ``{year: names}`` set by county: each county's runs of
    flagged years, counties sorted."""
    years: dict[str, list[int]] = {}
    for year, names in blocks.items():
        for name in names:
            years.setdefault(name, []).append(year)
    return {name: year_runs(ys) for name, ys in sorted(years.items())}


def zero_denominator_rows(gold: pl.DataFrame, topic: PayerTopic) -> dict[str, int]:
    """Rows (and place-cause-years) whose share is NULL: no events at all."""
    m = topic.measure
    zero = gold.filter(pl.col(m.total_col) == 0)
    group = ["year", "county_fips", *(["cause"] if topic.causes else [])]
    return {
        "rows": zero.height,
        "groups": zero.select(group).unique().height,
        "share_nulls": gold[m.share_col].null_count(),
    }


# =============================================================================
# Contract pieces (columns, checks, non_additive, prose)
# =============================================================================


def payer_description(
    recorded: str, definitions_url: str, *, total: bool = True
) -> str:
    """The ``payer`` column description. ``recorded``: who recorded the payer
    for what, e.g. "the hospital recorded for the stay". ``total``: the
    column has OASIS's All Payors as ``all`` (ACSC); a payer topic has none
    (decision 5b)."""
    gloss = "; ".join(f"{code} ({PAYER_GLOSS[code]})" for code in PAYERS)
    if total:
        return (
            f"The primary payer {recorded} (OASIS: the primary entity responsible "
            f"for payment): all (every one, OASIS's All Payors, the total); "
            f"{gloss}. The seven payers never overlap and add up to all. "
            f"Definitions: {definitions_url}."
        )
    return (
        f"The primary payer {recorded} (OASIS: the primary entity responsible for "
        f"payment): {gloss}. The payers never overlap and add up to every one "
        "(the all-payer count beside them); there is no total row. Definitions: "
        f"{definitions_url}."
    )


def payer_column(recorded: str, definitions_url: str) -> dict:
    """A payer topic's ``payer`` column: the seven payers, no total."""
    return {
        "name": PAYER_COL,
        "type": "string",
        "nullable": False,
        "example": "medicaid",
        "validValues": list(PAYERS),
        "short_description": "Primary payer (Medicaid, Medicare, private, ...)",
        "description": payer_description(recorded, definitions_url, total=False),
    }


def share_column(
    measure: PayerMeasure, event: str, label: str, null_meaning: str, example: str
) -> dict:
    """The key metric. ``event``: the plural noun ("stays"); ``label``: the
    column's display label; ``example``: a sentence quoting a pinned figure."""
    return {
        "name": measure.share_col,
        "type": "float64",
        "unit": "proportion",
        "key_metric": True,
        "label": label,
        "short_description": f"The payer's share of the {event} (our calculation)",
        "null_meaning": null_meaning,
        "description": (
            f"The payer's share of all {event} of the place, year and cause: "
            f"{measure.count_col} / {measure.total_col}, our calculation from "
            f"OASIS's counts. Unknown payer is in the denominator, so the "
            "payers' shares add up to 1. Combine "
            f"places or years within one payer and cause as SUM({measure.count_col})"
            f" / SUM({measure.total_col}), never an average of shares. {example}"
        ),
    }


def count_column(measure: PayerMeasure, event: str, what: str) -> dict:
    """The payer's count (the share's numerator). ``what``: one sentence on
    what an event is."""
    return {
        "name": measure.count_col,
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "nullable": False,
        "description": (
            f"{what} The {event} of the place, year and cause whose primary payer "
            "is this payer. OASIS publishes every count, however small; never "
            f"NULL. The payers add up to {measure.total_col}; never sum across "
            "causes."
        ),
    }


def total_column(measure: PayerMeasure, event: str) -> dict:
    """The all-payer count (the share's denominator)."""
    return {
        "name": measure.total_col,
        "type": "int64",
        "unit": "count",
        "metric_component": "denominator",
        "nullable": False,
        "description": (
            f"All {event} of the place, year and cause, every payer and unknown "
            f"payer included (OASIS's All Payors, the payers' {measure.count_col} "
            "summed), repeated on each payer's row as the share's denominator. "
            "Never sum it across payers or causes."
        ),
    }


def share_null_meaning(zero: Mapping[str, int], event: str) -> str:
    return (
        f"NULL only where the place had no {event} for the cause in the year "
        f"({zero['groups']:,} place-cause-years, {zero['rows']:,} rows, every "
        "payer row): a share of nothing is undefined (our rule; the counts stay "
        "0)."
    )


def payer_non_additive(measure: PayerMeasure, event: str) -> dict:
    """``payer`` is additive for the payer's count, not for the all-payer
    count, which repeats on every payer row."""
    return {
        "column": PAYER_COL,
        "reason": (
            f"{measure.total_col} is all {event} of the place, year and cause, "
            "repeated on every payer's row, so summed across payers it counts "
            f"the same {event} once per payer. {measure.count_col} adds up "
            f"across the payers to {measure.total_col}."
        ),
        "metrics": [measure.total_col],
    }


def payer_partition(topic: PayerTopic, event: str) -> dict:
    """The contract ``partitions`` entry (Shane, 2026-10-30): ``payer`` has
    no total row (decision 5b) because the payers partition the events, so
    the Data Explorer charts every payer, MCP pins none and Data Talk gives
    the full mix. The emitter's sum-to-1 check is authored here
    (``payer_shares_add_up_to_one`` in :func:`share_quality_checks`)."""
    m = topic.measure
    scope = "the place, year and cause" if topic.causes else "the place and year"
    return {
        "column": PAYER_COL,
        "share": m.share_col,
        "reason": (
            f"The payers never overlap and together are all {event} of {scope}, "
            f"unknown payer included: each payer's {m.share_col} is its "
            f"{m.count_col} over {m.total_col}, so across the payers the shares "
            f"add up to 1 and {m.count_col} adds up to {m.total_col}."
        ),
    }


def _group_sums(groups: Mapping[str, Sequence[str]], count_col: str) -> str:
    """SQL: per place, year, payer and group, the group's count (``total``)
    and its listed causes' (``listed``, ``n`` rows), via a code -> group map
    (the rate helper's query, grouped by payer instead of demographic)."""
    pairs = ", ".join(
        f"('{code}', '{group}')"
        for group, children in groups.items()
        for code in (group, *children)
    )
    return (
        f"SELECT year, county_fips, {PAYER_COL}, h.grp, "
        f"SUM(CASE WHEN cause = h.grp THEN {count_col} END) AS total, "
        f"SUM(CASE WHEN cause <> h.grp THEN {count_col} END) AS listed, "
        "COUNT(CASE WHEN cause <> h.grp THEN 1 END) AS n "
        f"FROM {{object}} JOIN (VALUES {pairs}) AS h(code, grp) ON cause = h.code "
        f"GROUP BY year, county_fips, {PAYER_COL}, h.grp"
    )


def cause_hierarchy_checks(
    causes: rt.CauseList, count_col: str, event: str
) -> list[dict]:
    """A nested list's contract checks, per place, year and payer (as
    ``_rate_topic.cause_hierarchy_checks`` per demographic): listed causes add
    to no more than their group, complete groups add up exactly, the groups
    add to no more than ``all``."""
    if causes.groups is None:
        raise ValueError(f"{causes.source}: cause_hierarchy_checks needs groups")
    with_children = {g: c for g, c in causes.groups.items() if c}
    complete = {g: causes.groups[g] for g in causes.complete_groups}
    groups_in = ", ".join(f"'{g}'" for g in causes.groups)
    checks = [
        {
            "name": "listed_causes_never_exceed_their_group",
            "description": (
                "In every place, year and payer, the causes listed in a group add "
                f"to no more than the group's {event}."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({_group_sums(with_children, count_col)}) "
                "WHERE total IS NULL OR listed IS NULL OR listed > total"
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
                    "group exactly, for every payer."
                ),
                "dimension": "consistency",
                "query": (
                    f"SELECT COUNT(*) FROM ({_group_sums(complete, count_col)}) "
                    "WHERE total IS NULL OR listed IS NULL OR listed <> total"
                ),
                "mustBe": 0,
            }
        )
    checks.append(
        {
            "name": "groups_never_exceed_all",
            "description": (
                f"The {len(causes.groups)} groups add to no more than cause = 'all' "
                f"for every payer (some {event} are in none of them)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, county_fips, {PAYER_COL}, "
                f"SUM(CASE WHEN cause = 'all' THEN {count_col} END) AS total, "
                f"SUM(CASE WHEN cause IN ({groups_in}) THEN {count_col} END) AS grps, "
                f"COUNT(CASE WHEN cause IN ({groups_in}) THEN 1 END) AS n "
                f"FROM {{object}} GROUP BY year, county_fips, {PAYER_COL}) "
                "WHERE total IS NULL OR grps IS NULL OR grps > total "
                f"OR n <> {len(causes.groups)}"
            ),
            "mustBe": 0,
        }
    )
    return checks


def share_quality_checks(topic: PayerTopic, event: str) -> list[dict]:
    """The share's contract checks: the formula, NULL exactly on a zero
    denominator, the denominator the same on every payer row, the payers
    adding up to it (counts, every payer of the year present) and to 1
    (shares), no total row, count <= denominator, counties adding up to
    Georgia, and no row of a ``topic.drop`` rule (decisions 1, 5a, 5b)."""
    m = topic.measure
    share, count, total = m.share_col, m.count_col, m.total_col
    cause = ", cause" if topic.causes else ""
    scope = "the place, year and cause" if topic.causes else "the place and year"
    payers = hosp.present_count_sql(PAYERS, topic.drop, PAYER_COL)
    checks = [
        {
            "name": "share_is_count_over_all_payers",
            "description": f"{share} = {count} / {total} wherever {total} > 0.",
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {total} > 0 AND ({share} IS "
                f"NULL OR ABS({share} - {count} * 1.0 / {total}) > 1e-12)"
            ),
            "mustBe": 0,
        },
        {
            "name": "share_null_only_without_events",
            "description": (
                f"{share} is NULL exactly where {total} is 0 (no {event} at all)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({share} IS NULL) <> "
                f"({total} = 0)"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_total_row",
            "description": (
                "payer has no all row: every row is one payer's, "
                f"and {total} carries the all-payer count."
            ),
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {PAYER_COL} = 'all'",
            "mustBe": 0,
        },
        {
            "name": "denominator_same_on_every_payer",
            "description": (
                f"{total} is all {event} of {scope}, the same on every payer row."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, county_fips{cause}, "
                f"COUNT(DISTINCT {total}) AS d FROM {{object}} "
                f"GROUP BY year, county_fips{cause}) WHERE d <> 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "payers_add_up_to_all_payers",
            "description": (
                f"The payers' {count} add up to {total} exactly (OASIS's unknown "
                "payer included), with every payer of the year present (the "
                "seven, less a payer in years it could not be recorded)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, county_fips{cause}, "
                f"MAX({total}) AS a, SUM({count}) AS p, COUNT(*) AS n "
                f"FROM {{object}} GROUP BY year, county_fips{cause}) "
                f"WHERE a IS NULL OR p IS NULL OR a <> p OR n <> {payers}"
            ),
            "mustBe": 0,
        },
        {
            # The partition's sum-to-1 check (payer_partition); by this name
            # the emitter keeps it instead of deriving its own.
            "name": f"{PAYER_COL}_shares_add_up_to_one",
            "description": f"Where there are {event}, the payers' shares add up to 1.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, county_fips{cause}, "
                f"SUM({share}) AS s FROM {{object}} WHERE {total} > 0 "
                f"GROUP BY year, county_fips{cause}) "
                "WHERE s IS NULL OR ABS(s - 1) > 1e-9"
            ),
            "mustBe": 0,
        },
        {
            "name": "count_never_exceeds_all_payers",
            "description": f"{count} <= {total} on every row.",
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {count} > {total}",
            "mustBe": 0,
        },
        {
            "name": "counties_add_to_georgia",
            "description": (
                f"County {count} add up to Georgia's row for every payer"
                f"{' and cause' if topic.causes else ''}."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year{cause}, {PAYER_COL}, "
                f"SUM(CASE WHEN county_fips IS NULL THEN {count} END) AS state, "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN {count} END) AS counties "
                f"FROM {{object}} GROUP BY year{cause}, {PAYER_COL}) "
                "WHERE state IS NULL OR counties IS NULL OR state <> counties"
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
            "name": f"year_from_{topic.first_year}",
            "description": "No health topic goes back before 2000.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {topic.first_year}"
            ),
            "mustBe": 0,
        },
    ]
    for column in dict.fromkeys(r.column for r in topic.drop):
        rules = [r for r in topic.drop if r.column == column]
        listed = "; ".join(f"{r.value} {r.span}" for r in rules)
        checks.append(
            hosp.dropped_rows_check(
                rules,
                f"no_{column}_rows_where_not_recordable",
                (
                    f"No rows of {listed}: no value could be recorded then, so "
                    "the rows are dropped, not served as zeros."
                ),
            )
        )
    return checks


def limitations_lead(event: str, scope: str, rate_topic: str) -> str:
    """The opening sentences of ``limitations``, written to end inside Data
    Talk's cut (``_truncate_at_sentence(text, 500)``; check it on each
    topic): our calculation, events not people, unknown payer in the
    denominator, and where rates live. ``event``: plural noun ("stays");
    ``scope``: what the events are ("inpatient stays of Georgia residents in
    Georgia's non-federal hospitals")."""
    return (
        f"Our calculation from OASIS's counts: each payer's share of {scope}, "
        f"the payer's {event} over all {event} of the place, year and cause. "
        f"These are {event}, not people. Unknown payer is in the denominator, so "
        "the payers' shares add up to 1. For rates, race or sex, use "
        f"{rate_topic}, which counts the same {event}: never add the two."
    )


CODING_CAUTION = (
    "The payer is the primary payer as recorded on each record, and coding "
    "shifts show as jumps between payers. OASIS counts HMO and other managed "
    "care under private insurance and does not say where Medicare Advantage or "
    "Medicaid managed-care plans fall (our caution)."
)
RATES_NOT_SERVED_SENTENCE = (
    "OASIS's payer 'rates' are not served: each divides a payer's count by the "
    "whole place's population, not by that payer's enrollees."
)
