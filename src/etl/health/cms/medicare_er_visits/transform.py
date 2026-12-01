"""Transform CMS Medicare Geographic Variation into medicare_er_visits.

Hospital emergency room (ER) visits by Original Medicare (fee-for-service)
beneficiaries in Georgia and each of its 159 counties, per 1,000
beneficiaries a year, 2014-2024, with the visit count and the beneficiary
count beside the rate. Catalog entry C4 of ``docs/health-data-sources.md``.

Bronze: the shared directory ``data/bronze/health/cms/geographic_variation/``
(this topic's ``topic-status.yaml`` ``bronze:`` field), read through
``src/etl/health/cms/_geographic_variation.py``, which the four C4 topics
share (reading and checking the two JSON files and the release metadata, the
keys and geography (``age_bracket`` kept), the GA-UNKNOWN drop, ``*`` / ``NA``
casting, the Medicare Advantage facts and the shared prose and quality
checks). Release ``2014-2024 Original Medicare Geographic Variation Public
Use File.csv``. Nothing was added to the helper for this topic.

What CMS counts (data dictionary; methods paper, "Utilization" and its
footnote 9): ``BENES_ER_VISITS_CNT`` is the "total count of inpatient or
hospital outpatient Emergency Room (ER) visits" despite its ``BENES_``
prefix: a count of visits, not of people. ``ER_VISITS_PER_1000_BENES`` is
those visits per 1,000 Original Medicare beneficiaries (``BENES_OM_CNT``).
"Both inpatient and outpatient visits are counted": a visit counts whether
the person went home or was admitted.

Measure-family verdict (§2a; the shared structure doc's Measure-Family
Assessment, SPLIT REQUIRED, family 4 "Emergency room visits"): one event, an
ER visit. The key metric is the published rate per 1,000 (criterion 1);
``BENES_ER_VISITS_CNT`` (``num_er_visits``) and ``BENES_OM_CNT``
(``num_om_beneficiaries``) are its published numerator and denominator
(criterion 2). **``BENES_ER_VISITS_PCT`` is left out as a second family:**
the dictionary defines it as the "percentage of Original Medicare
beneficiaries who had at least one ER visit during the year", a count of
people, not visits (it differs from visits / beneficiaries by up to 0.94 and
is never above it: checked each run, ``er_share_cross_check``). The share of
beneficiaries with an ER visit and visits per 1,000 are both headline-worthy
and neither is a component, subset or variant of the other (the key-metric
test), and CMS publishes no count of the people it is built on. It follows
the utilization sibling's precedent, which left its per-service users and
users share out for the same reason (people vs volume; OASIS's
deduplicated people measures also stay in bronze). Proposed home: the users
share sibling ``health/cms/medicare_service_users`` that topic proposes, as
an ``er`` row with the share and no users count (a judgment item). Recorded
on the manifest (``source_columns_not_in_gold``) with every other family.

How it differs from ``medicare_service_utilization`` (no figure is
duplicated): that topic serves CMS's 23 per-1,000 volume columns of 17
services (one row per place x year x ``age_bracket`` x ``service`` x
``volume_unit``) and excludes ``ER_VISITS_PER_1000_BENES`` by name
(``volume_sources``); this topic serves only the ER visit rate and its two
counts, one row per place, year and age bracket. Both divide by the same
``num_om_beneficiaries``. The events overlap without the figures repeating:
the ER doctor's visit is an evaluation and management event there (RBCS
"Emergency Department Services", methods paper Appendix 2), and an ER visit
that ends with the person going home is billed as hospital outpatient care,
so it is most likely among the outpatient visits too (inferred; CMS does not say). The
prose says never to add ER visits to those. Checked 2026-10-28, not each
run: on every state and county row the ER rate is below the outpatient visit
rate, and the ER rate equals another series' rate in only 2 of 40,480
all-ages place-year x service x unit pairs (FQHC/RHC visits, Toombs 2017 and Hart
2018 (13279, 13147): equal visit counts by coincidence).

Shape: one row per year x place x ``age_bracket``. Key columns ``year``,
``county_fips``, ``tract_geoid`` (always NULL), ``age_bracket``; state rows
(``county_fips`` NULL) and county rows, written to ``states.parquet`` /
``counties.parquet`` (``src/etl/health/CLAUDE.md``, "Fact table key
columns"). ``year`` is the calendar year of service; 2014 is after the 2000
floor. 1,782 rows: 33 Georgia rows (``all``, ``under_65``, ``65_plus`` each
year) and 1,749 county rows (``all`` only).

Key metric (§4c): ``er_visits_per_1000_beneficiaries``
(``rate_per_population``, the per-N factor in the name), CMS's published
rate, never recomputed. ``num_er_visits`` is its ``metric_component``
numerator and ``num_om_beneficiaries`` its denominator, both published
counts (``health/workforce/physicians_by_specialty``'s precedent for a
per-N rate with both parts published). The run checks on every published
cell that rate x beneficiaries / 1,000 equals the published visit count
within the rate's 4-decimal precision (``check_rate_arithmetic``; the
largest gap is half the rate's last digit, as rounding gives) and stops
otherwise, so the two counts really are the rate's parts.

**No ``pooled_rates``.** The rate pools as SUM(num_er_visits) x 1,000 /
SUM(num_om_beneficiaries), and ``usage`` and the column description say so
with the x 1,000. The key metric's two ``metric_component`` counts already
give MCP ``aggregate(weighted_rate)`` that ratio of sums, so a
``pooled_rates`` entry would add nothing there; and its consumers (MCP
``weighted_rate``, Data Talk's pooled card, ``pooled.pool``) do not apply a
rate's per-N factor, so a declaration would add a Data Talk card printing
visits per beneficiary (0.56) under a per-1,000 label. Reconsider once the
per-N factor is handled (the known platform bug, handled separately; MCP
``weighted_rate`` and Data Talk's Poisson analysis already return it per
beneficiary through the components).

Age brackets (Shane's decision 9, 2026-10-29: one rule across the four C4
topics): Georgia's under-65 and 65-and-over rows are kept as ``age_bracket``
(``all``, ``under_65``, ``65_plus``), state rows only, as in
``medicare_spending_per_capita``, ``medicare_readmissions`` and
``medicare_service_utilization``; county rows are ``all`` (CMS has no
county age split). The brackets partition 'all' exactly in visits and
beneficiaries (checked in :func:`trend_facts` and as a contract quality
check), and the 'all' rate lies between theirs. ``age_bracket`` has its
``all`` total, so it is not ``non_additive``.

Suppression is inherited: CMS's ``*`` (a figure built on fewer than 11
beneficiaries or fewer than 11 beneficiaries with an ER visit) is NULL, never
filled in, and ``NA`` (not produced) would be
NULL too. In this release neither occurs on a served row: every ``*`` in
these three columns (11 per column, one a year) is on the dropped
GA-UNKNOWN row. The ``null_meaning`` names the two markers separately and
says how many served cells carry each (zero). A 0 would be a real 0 (no
visits); none occurs.

Dedup tie-break: a documented no-op. The helper asserts (YEAR, BENE_GEO_CD,
BENE_AGE_LVL) unique and each year's rows complete, and one row per place,
year and age bracket comes out; ``sort_col`` is the key metric (a published
rate would beat a NULL) were a key ever repeated.

Trend caveats in ``limitations`` (after Data Talk's 500-character cut, which
keeps the Original Medicare scope, the Medicare Advantage share, visits not
people, and Georgia vs its counties; checked each run against
``src/datatalk/answerer._truncate_at_sentence``): Georgia's rate fell about
a fifth from 2019 to 2020, the first year of the COVID-19 pandemic, and is
still below its 2019 level in 2024; and beneficiaries under 65, whose rate
is far higher, fell from about a fifth to under a tenth of Original Medicare
beneficiaries, which pulls the all-ages rate down. ``trend_facts`` reads the
figures from the data and stops the run if the wording no longer fits.

§4b masks: none. Every value is a number or a marker (anything else stops
the run), nothing is negative, and the extremes are conceivable and kept
(Clinch County 2015: 1,394 visits per 1,000, 1,340 visits by 961
beneficiaries; Liberty County 2022: 315 per 1,000, 1,328 visits by 4,212
beneficiaries).

Quality checks authored (§15b): the rate equals visits x 1,000 /
beneficiaries within the rate's precision; the rate and its visit count are
published or NULL together; Georgia's rows never suppressed; Georgia's
all-ages visits and beneficiaries at least the sum of its published
counties' (counties are part of the state; GA-UNKNOWN only adds); Georgia's
age brackets add up to 'all' (visits and beneficiaries exactly);
``num_om_beneficiaries`` never NULL and at least 11; plus the helper's
shared checks (years within the release, no tract rows, every county every
year, Georgia's three age rows every year, brackets state-only). The
cross-check on a column not served runs in the transform only (the ER share
at most visits per beneficiary).

Usage:
    uv run python -m src.etl.health.cms.medicare_er_visits.transform
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict
from pathlib import Path

import polars as pl

from src.datatalk.answerer import _truncate_at_sentence
from src.etl.health.cms import _geographic_variation as gv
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

TOPIC = "medicare_er_visits"
BRONZE_DIR = gv.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/medicare_er_visits")
# Georgia's <65 / >=65 rows are served as age_bracket (state rows only; county
# rows are 'all'), as in the other three C4 topics (decision 9, 2026-10-29).
KEEP_AGE_BRACKETS = True
AGE = gv.AGE_COLUMN

KEY_METRIC = "er_visits_per_1000_beneficiaries"
NUMERATOR = "num_er_visits"
DENOMINATOR = gv.NUM_OM_BENEFICIARIES

# CMS column -> gold column. gv.source_column checks each against the release
# headers, so a renamed CMS column stops the run instead of NULLing gold.
RATE_SOURCE = "ER_VISITS_PER_1000_BENES"
VISITS_SOURCE = "BENES_ER_VISITS_CNT"  # a count of visits, despite BENES_
SHARE_SOURCE = "BENES_ER_VISITS_PCT"  # people with 1+ visit: not served
SOURCES = {
    RATE_SOURCE: KEY_METRIC,
    VISITS_SOURCE: NUMERATOR,
    gv.OM_BENEFICIARIES_SOURCE: DENOMINATOR,
}
# Every ER column CMS publishes: a new one stops the run (rename coverage).
ER_COLUMNS = {RATE_SOURCE, VISITS_SOURCE, SHARE_SOURCE}

# The trend sentences in limitations hold while Georgia's rate in the
# pandemic year is at least this far below the year before ("fell") and the
# last year is still below the pre-pandemic year; under-65 beneficiaries'
# rate is above 65-and-over's in every year and their share of beneficiaries
# fell. Outside that, the run stops: re-check the prose.
PANDEMIC_YEAR = 2020
MIN_PANDEMIC_DROP = 0.10

# rate x beneficiaries / 1,000 must equal the published visit count up to
# the rate's 4-decimal precision: a rate rounded to 0.0001 moves the implied
# count by at most 0.00005 x beneficiaries / 1,000 (largest seen: exactly
# that, on county rows), plus slack.
COUNT_TOLERANCE_BASE = 0.01
COUNT_TOLERANCE_PER_1000_BENES = 0.0001
# Data Talk's narrator keeps limitations up to the last full stop before this
# character (src/datatalk/answerer._truncate_at_sentence): the first
# LEAD_SENTENCES (Original Medicare scope, the Medicare Advantage share,
# visits not people, Georgia vs its counties) must survive the cut whole.
DATATALK_LIMITATIONS_CUT = 500
LEAD_SENTENCES = 4

# Every other source column, by family (the shared structure doc's
# Measure-Family Assessment). Classified by rule so a new or renamed CMS
# column that fits no rule stops the run instead of staying silently in
# bronze. Checked in order; the first match wins.
_ENROLLMENT = {
    "BENES_TOTAL_CNT",
    "BENES_WTH_PTAPTB_CNT",
    "BENES_MA_CNT",
    "MA_PRTCPTN_RATE",
}
FAMILY_RULES: list[tuple[str, re.Pattern]] = [
    (
        "er_visit_share_of_beneficiaries_people_second_family",
        re.compile(re.escape(SHARE_SOURCE)),
    ),
    ("readmissions_medicare_readmissions", re.compile(r"ACUTE_HOSP_READMSN_.*")),
    ("original_medicare_beneficiary_mix", re.compile(r"BENE_(AVG_AGE|.+_PCT)")),
    ("payment_medicare_spending_per_capita", re.compile(r".*_MDCR_.*|TOT_PBPMT_.*")),
    (
        "volume_per_1000_medicare_service_utilization",
        re.compile(r".+_PER_1000_BENES"),
    ),
    ("service_users_second_family", re.compile(r"BENES_.+_(CNT|PCT)")),
    (
        "pqi_preventable_admissions_separate_family_state_rows_only",
        re.compile(r"PQI.*"),
    ),
]

# =============================================================================
# 2. Gold schema
# =============================================================================

KEY_COLUMNS = gv.key_columns(KEEP_AGE_BRACKETS)
METRIC_COLUMNS = [KEY_METRIC, NUMERATOR, DENOMINATOR]
STANDARD_COLUMNS = [*KEY_COLUMNS, *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES: dict[str, pl.DataType] = {
    **gv.key_types(KEEP_AGE_BRACKETS),
    KEY_METRIC: pl.Float64,
    NUMERATOR: pl.Int64,
    DENOMINATOR: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = list(KEY_COLUMNS)

# =============================================================================
# 3. Source columns
# =============================================================================


def check_sources(headers: list[str]) -> dict[str, list[str]]:
    """Rename coverage (§4.1) and the columns left out, by family.

    Each served source column must exist (``gv.source_column`` raises), the
    release's ER columns must be exactly :data:`ER_COLUMNS`, and every other
    column must fall in a known family; returns those families for the
    manifest's ``source_columns_not_in_gold``.
    """
    for col in SOURCES:
        gv.source_column(col, headers)
    er_cols = {c for c in headers if "ER_VISITS" in c}
    if er_cols != ER_COLUMNS:
        raise ValueError(
            f"ER columns changed: unmatched {sorted(er_cols - ER_COLUMNS)}, "
            f"missing {sorted(ER_COLUMNS - er_cols)}"
        )
    out: dict[str, list[str]] = {}
    unknown = []
    for col in headers:
        if col in gv.ID_COLUMNS or col in SOURCES:
            continue
        if col in _ENROLLMENT:
            out.setdefault("enrollment_context_medicare_enrollment", []).append(col)
            continue
        family = next((f for f, rx in FAMILY_RULES if rx.fullmatch(col)), None)
        if family is None:
            unknown.append(col)
        else:
            out.setdefault(family, []).append(col)
    if unknown:
        raise ValueError(f"release columns in no known family: {unknown}")
    return out


# =============================================================================
# 4. Cross-checks (hard failures unless noted)
# =============================================================================


def _implied_visits() -> pl.Expr:
    """rate x beneficiaries / 1,000: the visit count the rate implies."""
    return pl.col(KEY_METRIC) * pl.col(DENOMINATOR) / 1000.0


def check_rate_arithmetic(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Every published rate x num_om_beneficiaries / 1,000 equals the
    published visit count within the rate's 4-decimal precision.

    That is what makes ``num_er_visits`` and ``num_om_beneficiaries`` the
    rate's numerator and denominator (their ``metric_component`` tags and the
    pooling formula). A larger gap means the rate has other parts than the
    ones served beside it: stop.
    """
    cells = df.filter(
        pl.col(KEY_METRIC).is_not_null()
        & pl.col(NUMERATOR).is_not_null()
        & pl.col(DENOMINATOR).is_not_null()
    ).with_columns(
        (_implied_visits() - pl.col(NUMERATOR)).abs().alias("_gap"),
        (
            COUNT_TOLERANCE_BASE
            + COUNT_TOLERANCE_PER_1000_BENES * pl.col(DENOMINATOR) / 1000.0
        ).alias("_tol"),
    )
    over = cells.filter(pl.col("_gap") > pl.col("_tol"))
    manifest.add_note(
        "rate_arithmetic_check",
        {
            "check": (
                "er_visits_per_1000_beneficiaries x num_om_beneficiaries / 1000 "
                "= num_er_visits within the rate's 4-decimal precision"
            ),
            "cells_checked": cells.height,
            "cells_with_a_part_missing": df.height - cells.height,
            "max_gap_visits": round(float(cells["_gap"].max()), 6),
            "max_gap_in_rate_last_digits": round(
                float(
                    cells.select(
                        (
                            pl.col("_gap")
                            / (COUNT_TOLERANCE_PER_1000_BENES * pl.col(DENOMINATOR))
                            * 1000.0
                        ).max()
                    ).item()
                ),
                4,
            ),
            "cells_over_tolerance": over.height,
        },
    )
    if over.height:
        raise ValueError(
            f"{over.height} rates are not num_er_visits x 1000 / "
            f"num_om_beneficiaries: "
            f"{over.select(*NATURAL_KEYS, *METRIC_COLUMNS).head(5)}"
        )


def check_co_null(df: pl.DataFrame) -> None:
    """The rate and its visit count are published or suppressed together,
    and the beneficiary count is always published (the quality checks hold
    the same in the contract)."""
    split = df.filter(pl.col(KEY_METRIC).is_null() != pl.col(NUMERATOR).is_null())
    no_benes = df.filter(pl.col(DENOMINATOR).is_null())
    if split.height or no_benes.height:
        raise ValueError(
            f"{split.height} rows with the rate and visit count suppressed "
            f"apart, {no_benes.height} rows without beneficiaries"
        )


def _number(col: str) -> pl.Expr:
    """A raw Utf8 column as Float64, CMS's markers as NULL."""
    return (
        pl.when(pl.col(col).is_in([gv.SUPPRESSED, gv.NOT_PRODUCED]))
        .then(None)
        .otherwise(pl.col(col))
        .cast(pl.Float64, strict=True)
    )


def check_er_share(keyed: pl.DataFrame, manifest: TransformManifest) -> None:
    """Noted, not a hard check: CMS's share of beneficiaries with an ER visit
    (``BENES_ER_VISITS_PCT``, not served) is never above visits per
    beneficiary (each person with a visit made at least one), and differs
    from it: evidence that it counts people, the second family left out.

    A breach (share above visits per beneficiary) warns.
    """
    rows = keyed.select(
        _number(SHARE_SOURCE).alias("_share"),
        (_number(VISITS_SOURCE) / _number(gv.OM_BENEFICIARIES_SOURCE)).alias(
            "_per_bene"
        ),
    ).drop_nulls()
    above = rows.filter(pl.col("_share") > pl.col("_per_bene") + 0.00005)
    diff = rows.select((pl.col("_per_bene") - pl.col("_share")).abs())
    manifest.add_note(
        "er_share_cross_check",
        {
            "column": SHARE_SOURCE,
            "meaning": (
                "share of Original Medicare beneficiaries with at least one ER "
                "visit in the year (data dictionary): people, not visits"
            ),
            "rows_compared": rows.height,
            "share_above_visits_per_beneficiary": above.height,
            "max_gap_from_visits_per_beneficiary": round(
                float(diff.to_series().max()), 4
            ),
            "min_gap_from_visits_per_beneficiary": round(
                float(diff.to_series().min()), 4
            ),
        },
    )
    if above.height:
        logger.warning("ER share above visits per beneficiary on %s rows", above.height)


# =============================================================================
# 5. Facts for the prose (data-derived)
# =============================================================================


def _state_brackets(raw: pl.DataFrame) -> pl.DataFrame:
    """Georgia's rows by age level, typed: one row per year with each level's
    rate, visits and beneficiaries."""
    state = raw.filter(pl.col("_level") == "state").select(
        pl.col("YEAR").cast(pl.Int32, strict=True).alias("year"),
        pl.col("BENE_AGE_LVL").replace_strict(gv.AGE_MAP).alias("age"),
        pl.col(RATE_SOURCE).cast(pl.Float64, strict=True).alias("rate"),
        pl.col(VISITS_SOURCE).cast(pl.Int64, strict=True).alias("visits"),
        pl.col(gv.OM_BENEFICIARIES_SOURCE).cast(pl.Int64, strict=True).alias("benes"),
    )
    return state.pivot(on="age", index="year", values=["rate", "visits", "benes"]).sort(
        "year"
    )


def trend_facts(raw: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Georgia's pandemic drop and the under-65 mix shift, for limitations.

    From Georgia's three age levels (published every year). Checks the
    brackets partition 'all' exactly (visits, beneficiaries) and stops the
    run if the wording no longer fits (:data:`MIN_PANDEMIC_DROP`; the last
    year still below the year before the pandemic; under-65 rate above
    65-and-over's every year; the under-65 share fell).
    """
    w = _state_brackets(raw)
    for part in ("visits", "benes"):
        off = w.filter(
            pl.col(f"{part}_all")
            != pl.col(f"{part}_under_65") + pl.col(f"{part}_65_plus")
        )
        if off.height:
            raise ValueError(f"Georgia's age brackets do not partition {part}: {off}")
    by_year = {int(r["year"]): r for r in w.iter_rows(named=True)}
    first, last = min(by_year), max(by_year)
    pre, pan = by_year[PANDEMIC_YEAR - 1], by_year[PANDEMIC_YEAR]
    facts = {
        "first_year": first,
        "last_year": last,
        "first_rate": by_year[first]["rate_all"],
        "last_rate": by_year[last]["rate_all"],
        "last_visits": by_year[last]["visits_all"],
        "pre_pandemic_year": PANDEMIC_YEAR - 1,
        "pre_pandemic_rate": pre["rate_all"],
        "pandemic_year": PANDEMIC_YEAR,
        "pandemic_rate": pan["rate_all"],
        "pandemic_drop": round(1 - pan["rate_all"] / pre["rate_all"], 4),
        "last_under_65_rate": by_year[last]["rate_under_65"],
        "last_65_plus_rate": by_year[last]["rate_65_plus"],
        "first_under_65_share": round(
            by_year[first]["benes_under_65"] / by_year[first]["benes_all"], 4
        ),
        "last_under_65_share": round(
            by_year[last]["benes_under_65"] / by_year[last]["benes_all"], 4
        ),
        "under_65_rate_higher_every_year": bool(
            (w["rate_under_65"] > w["rate_65_plus"]).all()
        ),
    }
    fits = (
        facts["pandemic_drop"] >= MIN_PANDEMIC_DROP
        and facts["last_rate"] < facts["pre_pandemic_rate"]
        and facts["under_65_rate_higher_every_year"]
        and facts["last_under_65_share"] < facts["first_under_65_share"]
    )
    manifest.add_note("trend_facts", facts)
    if not fits:
        raise ValueError(
            f"trend facts {facts} no longer fit the limitations sentences: "
            "re-check the prose"
        )
    return facts


def county_facts(df: pl.DataFrame) -> dict:
    """The county range of the rate in the last year, for the description."""
    year = int(df["year"].max())
    rows = df.filter(
        (pl.col("year") == year)
        & pl.col("county_fips").is_not_null()
        & pl.col(KEY_METRIC).is_not_null()
    )
    return {
        "year": year,
        "min_rate": float(rows[KEY_METRIC].min()),
        "max_rate": float(rows[KEY_METRIC].max()),
        "counties": rows.height,
    }


def marker_facts(counts: pl.DataFrame) -> dict:
    """``*`` and ``NA`` on served rows per gold column (cast_values' table,
    summed over detail levels), and the served total of each."""
    per_column = counts.group_by("column").agg(
        pl.col("suppressed").sum(), pl.col("not_produced").sum()
    )
    out: dict = {
        str(r["column"]): {
            "suppressed": int(r["suppressed"]),
            "not_produced": int(r["not_produced"]),
        }
        for r in per_column.iter_rows(named=True)
    }
    out["total"] = {
        "suppressed": int(per_column["suppressed"].sum()),
        "not_produced": int(per_column["not_produced"].sum()),
    }
    return out


# =============================================================================
# 6. Contract
# =============================================================================


def _fmt(x: float) -> str:
    return f"{x:,.0f}"


def _pct(x: float) -> str:
    """0.1960 -> '20%%' (the contract prose escapes a literal %)."""
    return f"{round(x * 100):.0f}%%"


def _cells(n: int) -> str:
    return "none on a served row in this release" if n == 0 else f"{_fmt(n)} cells"


def _null_meaning(markers: dict, column: str, what: str) -> str:
    """The two CMS markers, each with how many served cells carry it."""
    m = markers[column]
    return (
        f"Suppressed by CMS ('*': {what} built on fewer than {gv.MIN_CELL} "
        f"beneficiaries or fewer than {gv.MIN_CELL} beneficiaries with an ER "
        f"visit): {_cells(m['suppressed'])}. Or not produced by CMS "
        f"('NA'): {_cells(m['not_produced'])}. Never filled in from other "
        "figures."
    )


def _suppression_sentence(markers: dict) -> str:
    n = markers["total"]["suppressed"] + markers["total"]["not_produced"]
    return gv.SUPPRESSION_SENTENCE + (
        " No served figure is suppressed in this release."
        if n == 0
        else f" {_fmt(n)} served cells are NULL in this release."
    )


def _pandemic_sentence(t: dict) -> str:
    return (
        f"Georgia's rate fell {_pct(t['pandemic_drop'])} from "
        f"{t['pre_pandemic_year']} to {t['pandemic_year']}, the first year of "
        f"the COVID-19 pandemic ({_fmt(t['pre_pandemic_rate'])} to "
        f"{_fmt(t['pandemic_rate'])} per 1,000), and was still below its "
        f"{t['pre_pandemic_year']} level in {t['last_year']} "
        f"({_fmt(t['last_rate'])})."
    )


def _age_mix_sentence(t: dict) -> str:
    return (
        "Trends also reflect who stays in Original Medicare: beneficiaries "
        "under 65 (entitled by disability or end-stage renal disease), whose "
        f"rate is higher ({_fmt(t['last_under_65_rate'])} vs "
        f"{_fmt(t['last_65_plus_rate'])} per 1,000 at 65 and over in "
        f"{t['last_year']}; higher in every year), fell from "
        f"{_pct(t['first_under_65_share'])} to {_pct(t['last_under_65_share'])} "
        f"of Georgia's Original Medicare beneficiaries between {t['first_year']} and "
        f"{t['last_year']}, which by itself pulls the all-ages rate down."
    )


def build_limitations(
    release: gv.Release,
    ma: gv.MedicareAdvantageFacts,
    om_gap: dict,
    trends: dict,
    markers: dict,
) -> str:
    # Data Talk keeps only the sentences ending before character 500: the
    # Original Medicare scope, the Medicare Advantage share, visits not
    # people, and Georgia vs its counties first (LEAD_SENTENCES, checked
    # below against Data Talk's own cut). No decimal point in the lead.
    parts = [
        gv.ORIGINAL_MEDICARE_LEAD,
        gv.ma_share_sentence(ma),
        "Rates count ER visits, not people, per 1,000 of those beneficiaries.",
        "Georgia's row is CMS's own figure, not a sum of its counties.",
        gv.POPULATION_SENTENCE,
        "An ER visit is a hospital emergency room visit whether the person "
        "went home or was admitted (CMS counts inpatient and outpatient ER "
        "visits); each repeat visit by the same person counts.",
        "The same visit can also appear in medicare_service_utilization, as a "
        "hospital outpatient visit (if the person went home) and as the ER "
        "doctor's evaluation and management event: never add ER visits to "
        "those.",
        _pandemic_sentence(trends),
        _age_mix_sentence(trends),
        _suppression_sentence(markers),
        gv.UNKNOWN_COUNTY_SENTENCE,
        gv.state_row_sentence(om_gap),
        gv.AGE_BRACKET_SENTENCE
        + " The two brackets' visits and beneficiaries add up to 'all' exactly.",
        "CMS also publishes the share of beneficiaries with at least one ER "
        "visit; it counts people, not visits, and is not in this table.",
        gv.release_sentence(release),
        "tract_geoid is always NULL.",
    ]
    text = " ".join(parts)
    lead = " ".join(parts[:LEAD_SENTENCES]).replace("%%", "%")
    served = text.replace("%%", "%")
    cut = _truncate_at_sentence(served, DATATALK_LIMITATIONS_CUT)
    # Data Talk's cut must keep the whole lead and end at a sentence end (a
    # full stop followed by a space), never a decimal point.
    if not cut.startswith(lead) or served[len(cut) : len(cut) + 1] not in ("", " "):
        raise ValueError(
            f"limitations lead is {len(lead)} characters, or Data Talk's cut "
            f"({len(cut)} characters) falls mid-sentence or before the lead's "
            "end: shorten the lead"
        )
    return text


def build_usage() -> str:
    return (
        "Star-schema fact table at state and county grain, one row per place, "
        "year and age bracket: state rows have county_fips NULL, county rows "
        "join the counties dimension on county_fips; tract_geoid is always "
        "NULL. Pin age_bracket = 'all' to compare places (county rows are "
        "'all' only; 'under_65' and '65_plus' are Georgia's own rows, and "
        "they add up to 'all'). "
        f"{KEY_METRIC} is CMS's rate, {NUMERATOR} x 1,000 / {DENOMINATOR}. "
        "For several counties, pool as "
        f"SUM({NUMERATOR}) * 1000.0 / SUM({DENOMINATOR}) within one year, "
        "over counties with both published, never a plain average of county "
        "rates; for Georgia use the state row. Counts add across counties. "
        "Never add ER visits to medicare_service_utilization's hospital "
        "outpatient visits or evaluation and management events: one ER visit "
        "counts in each. Read directly with DuckDB over Parquet."
    )


def build_key_columns(release: gv.Release) -> list[dict]:
    """The helper's key declarations, with this topic's age wording."""
    cols = gv.key_column_declarations(release, KEEP_AGE_BRACKETS)
    if [c["name"] for c in cols] != KEY_COLUMNS or cols[-1]["name"] != AGE:
        raise ValueError("helper key declarations changed order")
    cols[-1] = {
        **cols[-1],
        "description": (
            "Beneficiary age group (CMS BENE_AGE_LVL): 'all' (every age), "
            "'under_65' (entitled by disability or end-stage renal disease) "
            "and '65_plus'. CMS publishes the two brackets for Georgia only; "
            "county rows are 'all'. The brackets partition 'all': their visits "
            "and beneficiaries add up to it exactly and its rate lies between "
            "theirs. Pin 'all' to compare places."
        ),
    }
    return cols


def build_columns(release: gv.Release, t: dict, markers: dict) -> list[dict]:
    return [
        *build_key_columns(release),
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "label": "ER Visits per 1,000 Original Medicare Beneficiaries",
            "example": round(t["last_rate"], 4),
            "null_meaning": _null_meaning(markers, KEY_METRIC, "a rate"),
            "short_description": (
                "Hospital emergency room visits per 1,000 Original Medicare "
                "beneficiaries in the year."
            ),
            "description": (
                "Hospital emergency room (ER) visits by the place's Original "
                "Medicare (fee-for-service) beneficiaries in the year, per "
                f"1,000 of them: {NUMERATOR} x 1,000 / {DENOMINATOR} (CMS "
                "ER_VISITS_PER_1000_BENES, as published, 4 decimals; checked "
                "against the two counts on every row). Counts visits, not "
                "people: a visit counts whether the person went home or was "
                "admitted, and each repeat visit counts. Not per 1,000 "
                "Medicare enrollees: Medicare Advantage members are not "
                "counted. For several counties, pool as "
                f"SUM({NUMERATOR}) * 1000.0 / SUM({DENOMINATOR}), never an "
                "average of the county rates."
            ),
        },
        {
            "name": NUMERATOR,
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "label": "ER Visits",
            "example": t["last_visits"],
            "null_meaning": _null_meaning(markers, NUMERATOR, "a count"),
            "description": (
                "Hospital emergency room visits by the place's Original "
                "Medicare beneficiaries in the year, inpatient or outpatient "
                "(CMS BENES_ER_VISITS_CNT: despite its name, a count of "
                "visits, not of beneficiaries). The numerator of "
                f"{KEY_METRIC}. Adds across counties; never add it to "
                "medicare_service_utilization's outpatient visits or "
                "evaluation and management events, which count the same "
                "visits again."
            ),
        },
        gv.om_beneficiaries_column(
            metric_component="denominator",
            extra=f"The denominator of {KEY_METRIC}.",
        ),
    ]


def _rate_quality_checks() -> list[dict]:
    """The rate's arithmetic, joint suppression, Georgia's row."""
    tol = (
        f"{COUNT_TOLERANCE_BASE} + {COUNT_TOLERANCE_PER_1000_BENES} * "
        f"{DENOMINATOR} / 1000.0"
    )
    return [
        {
            "name": "rate_is_visits_per_1000_beneficiaries",
            "description": (
                f"{KEY_METRIC} x {DENOMINATOR} / 1,000 equals {NUMERATOR} "
                "within the rate's 4-decimal precision on every row with all "
                "three published."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL"
                f" AND {NUMERATOR} IS NOT NULL AND {DENOMINATOR} IS NOT NULL"
                f" AND ABS({KEY_METRIC} * {DENOMINATOR} / 1000.0 - {NUMERATOR})"
                f" > {tol}"
            ),
            "mustBe": 0,
        },
        {
            "name": "rate_and_visits_suppressed_together",
            "description": (
                f"{KEY_METRIC} and {NUMERATOR} are published or NULL together "
                "(CMS suppresses both on the same small cell)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({KEY_METRIC} IS NULL)"
                f" <> ({NUMERATOR} IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_row_never_suppressed",
            "description": (
                "Georgia's rate and visit count are published every year, in "
                "every age bracket (statewide counts are far above CMS's "
                "threshold of 11)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL"
                f" AND ({KEY_METRIC} IS NULL OR {NUMERATOR} IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_at_least_published_counties",
            "description": (
                f"Georgia's all-ages {NUMERATOR} and {DENOMINATOR} are never "
                "below the sum of its published counties' (the counties are "
                "part of the state; CMS's GA-UNKNOWN beneficiaries only add to "
                "it), per year."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, {NUMERATOR} AS v,"
                f" {DENOMINATOR} AS b FROM {{object}} WHERE county_fips IS NULL"
                f" AND {AGE} = '{gv.AGE_ALL}') s"
                f" JOIN (SELECT year, SUM({NUMERATOR}) AS v, SUM({DENOMINATOR})"
                " AS b FROM {object} WHERE county_fips IS NOT NULL GROUP BY year) c"
                " USING (year) WHERE c.v > s.v OR c.b > s.b"
            ),
            "mustBe": 0,
        },
        _age_partition_check(),
    ]


def _age_partition_check() -> dict:
    """Georgia's under-65 + 65-and-over = all: visits and beneficiaries
    exactly; the 'all' rate lies between the bracket rates (it pools them)."""
    all_, under, over = gv.AGE_VALUES

    def pivot(col: str, bracket: str) -> str:
        return f"MAX(CASE WHEN {AGE} = '{bracket}' THEN {col} END)"

    parts = ", ".join(
        f"{pivot(col, b)} AS {tag}_{i}"
        for col, tag in ((NUMERATOR, "v"), (DENOMINATOR, "b"), (KEY_METRIC, "r"))
        for i, b in enumerate((all_, under, over))
    )
    return {
        "name": "age_brackets_add_up_to_all",
        "description": (
            f"On Georgia's rows under_65 + 65_plus = all for {NUMERATOR} and "
            f"{DENOMINATOR} exactly, and the 'all' rate lies between the two "
            "bracket rates (within 0.0001 for rounding)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, {parts} FROM {{object}}"
            " WHERE county_fips IS NULL GROUP BY year)"
            " WHERE v_0 <> v_1 + v_2 OR b_0 <> b_1 + b_2"
            " OR r_0 < LEAST(r_1, r_2) - 0.0001 OR r_0 > GREATEST(r_1, r_2) + 0.0001"
        ),
        "mustBe": 0,
    }


def _denominator_quality_checks() -> list[dict]:
    """num_om_beneficiaries: always published, at least 11."""
    return [
        {
            "name": f"{DENOMINATOR}_never_null",
            "description": (
                "CMS publishes the Original Medicare beneficiary count on every "
                "state and county row (only the dropped GA-UNKNOWN row is "
                "suppressed)."
            ),
            "dimension": "completeness",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {DENOMINATOR} IS NULL",
            "mustBe": 0,
        },
        {
            "name": f"{DENOMINATOR}_at_least_11",
            "description": (
                f"CMS suppresses cells built on fewer than {gv.MIN_CELL} "
                f"beneficiaries, so a published count is at least {gv.MIN_CELL}."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {DENOMINATOR} < {gv.MIN_CELL}"
            ),
            "mustBe": 0,
        },
    ]


def build_quality_checks(release: gv.Release) -> list[dict]:
    return [
        *_rate_quality_checks(),
        *_denominator_quality_checks(),
        *gv.shared_quality_checks(release, KEEP_AGE_BRACKETS),
    ]


def build_description(
    release: gv.Release, ma: gv.MedicareAdvantageFacts, t: dict, c: dict
) -> str:
    return (
        "Hospital emergency room (ER) visits by Original Medicare "
        "(fee-for-service) beneficiaries in Georgia and each of its "
        f"{gv.NUM_GEORGIA_COUNTIES} counties, per 1,000 beneficiaries a year, "
        "with the visit and beneficiary counts. A visit counts whether the "
        "person went home or was admitted. Statewide, "
        f"{_fmt(t['first_rate'])} visits per 1,000 in {t['first_year']} and "
        f"{_fmt(t['last_rate'])} in {t['last_year']}; counties ranged from "
        f"{_fmt(c['min_rate'])} to {_fmt(c['max_rate'])} in {c['year']}. "
        f"{release.first_year}-{release.last_year}, from CMS's Medicare "
        "Geographic Variation public use file. Medicare Advantage members are "
        f"not counted ({_pct(ma.state_ma_rate)} of Georgia's beneficiaries "
        f"with Part A and B in {ma.year})."
    )


def emit_contract(
    release: gv.Release,
    ma: gv.MedicareAdvantageFacts,
    om_gap: dict,
    trends: dict,
    counties: dict,
    markers: dict,
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=build_description(release, ma, trends, counties),
        title="Medicare Emergency Room Visits per 1,000 Beneficiaries (CMS)",
        summary=(
            "Hospital emergency room visits per 1,000 Original Medicare "
            "beneficiaries in Georgia and its counties."
        ),
        columns=build_columns(release, trends, markers),
        source=gv.source_citation(release),
        source_url=gv.SOURCE_URL,
        update_frequency="annual",
        year_range=(release.first_year, release.last_year),
        limitations=build_limitations(release, ma, om_gap, trends, markers),
        usage=build_usage(),
        quality_checks=build_quality_checks(release),
        # CMS's '*' (and 'NA') are NULL; a 0 would be a real count (no visits).
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "seniors in the ER",
                "older adults ER visits",
                "medicare emergency room",
                "medicare ER use",
                "ER utilization",
                "hospital ER medicare",
                "emergency care seniors",
            ],
            "es": [
                "urgencias de medicare",
                "adultos mayores en emergencias",
                "uso de urgencias",
                "visitas a emergencias medicare",
                "sala de emergencias medicare",
                "urgencias en hospitales",
                "emergencias para mayores",
            ],
        },
        # No pooled_rates: the key metric's metric_component pair already
        # gives MCP weighted_rate SUM(visits) / SUM(beneficiaries), and no
        # pooled_rates consumer applies the per-1,000 factor (docstring).
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def build_gold(manifest: TransformManifest):
    """Read, key, select, type and check; collision guard, dedup, nulling."""
    raw, release = gv.read_geographic_variation(manifest, BRONZE_DIR)
    manifest.add_note("source_columns_not_in_gold", check_sources(release.headers))
    # Georgia's three age levels, for the trend facts (and their partition).
    trends = trend_facts(raw, manifest)
    keyed = gv.add_keys(raw, manifest, keep_age_brackets=KEEP_AGE_BRACKETS)
    check_er_share(keyed, manifest)

    selected = keyed.select(*KEY_COLUMNS, "detail_level", *SOURCES).rename(SOURCES)
    typed, counts = gv.cast_values(
        selected,
        {KEY_METRIC: pl.Float64, NUMERATOR: pl.Int64, DENOMINATOR: pl.Int64},
        manifest,
        note_key="source_markers",
        by=["detail_level"],
    )
    check_rate_arithmetic(typed, manifest)
    check_co_null(typed)

    combined = pl.concat(
        harmonize_columns(
            [typed.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["county_fips"],
    )
    # Tie-break: a no-op by construction (one bronze row per year x place x age,
    # checked by the helper); were a key repeated, keep the published rate
    # over a NULL, then the larger.
    combined = deduplicate_by_levels(
        combined, gv.dedup_keys(KEEP_AGE_BRACKETS), sort_col=KEY_METRIC
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined, keyed, release, counts, trends


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    combined, keyed, release, counts, trends = build_gold(manifest)
    # No §4b mask: nothing is impossible on its scale (module docstring); the
    # cross-checks above stop the run if that changes.
    ma = gv.medicare_advantage_facts(keyed)
    manifest.add_note("medicare_advantage_facts", asdict(ma))
    om_gap = gv.note_state_vs_counties(combined, DENOMINATOR, manifest)
    # Manifest only, never served: Georgia minus its counties is, in effect,
    # CMS's suppressed GA-UNKNOWN row.
    gv.note_state_vs_counties(combined, NUMERATOR, manifest)
    counties = county_facts(combined)
    markers = marker_facts(counts)
    manifest.add_note("county_facts", counties)
    manifest.add_note("marker_facts", markers)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", DENOMINATOR])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(release, ma, om_gap, trends, counties, markers)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
