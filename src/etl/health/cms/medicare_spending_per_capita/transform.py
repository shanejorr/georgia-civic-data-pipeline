"""Transform CMS Medicare Geographic Variation into medicare_spending_per_capita.

One row per calendar year x place (Georgia, or one of its 159 counties) x
age bracket x service: what Original Medicare (fee-for-service) paid for its
beneficiaries' care, per beneficiary and in total, standardized (CMS removes
geographic differences in Medicare's payment rates) and actual. Key metric:
standardized payment per capita (``standardized_payment_per_capita``,
``currency``), per Original Medicare beneficiary with Parts A and B, counted
for each month entitled (``num_om_beneficiaries``), not per Medicare
enrollee. Catalog entry C4 of ``docs/health-data-sources.md``.

Bronze: the shared directory ``data/bronze/health/cms/geographic_variation/``
(this topic's ``topic-status.yaml`` ``bronze:`` field), read through
``src/etl/health/cms/_geographic_variation.py``, which the four C4 topics
share (the two JSON files and the release metadata, the keys, GA-UNKNOWN,
the age levels, the ``*`` / ``NA`` cast, the service-prefix map, the Medicare
Advantage facts and the shared prose). Release ``2014-2024 Original Medicare
Geographic Variation Public Use File.csv`` (published May 2026).

Measure-family verdict (§2a; the shared structure doc's Measure-Family
Assessment, SPLIT REQUIRED): this topic is family 1, Medicare payment. The
key metric, its same-event variants (actual per capita; standardized and
actual amounts; each service's share of the total; per-user payment) and its
denominator ``num_om_beneficiaries`` (criterion 2) all measure the dollars
Original Medicare paid for the year's care. Use (users, volume),
readmissions and ER visits are the sibling topics; the enrollment mix
(Medicare Advantage share, age, sex, race, dual share) is context served by
``health/cms/medicare_enrollment``; the PQI preventable-admission rates are
another family, published for Georgia's state rows only (``NA`` on every
county row), not built.
Every release column is either read here or listed by family in
``NOT_IN_GOLD`` (checked each run, noted on the manifest).

Judgment calls (2026-10-28, non-interactive batch; evidence from the
2014-2024 release):

- **Grain and service list.** One row per year x geography x
  ``age_bracket`` x ``service``: CMS's 17 categories with per-service
  payment figures (inpatient ... treatments), CMS's "other Part B services"
  (amounts only), and ``all`` (CMS's TOT_MDCR_* totals): 19 values. The 18
  categories partition the total: actual amounts add to it within $11 on
  every one of the 503 place-years where all 18 are published (2014-2023
  within $3; 2024 runs $7-$11 over, consistent with each component being cut
  to whole dollars), and standardized within $11 except Washington County
  2024 (below). Outpatient dialysis facilities are their own category, not
  part of hospital outpatient (without them the sum falls short by $0.3M to
  $445M a year). So ``service`` needs no ``non_additive`` entry for the
  amounts (the ``all`` row is the total), but ``num_om_beneficiaries``
  repeats on every service row and is declared ``non_additive`` across
  ``service``.
- **Washington County 2024, standardized.** The 18 standardized amounts add
  to $42,494 (0.23%) less than CMS's standardized total ($18,170,311), and
  the shares to 0.9978; each service's amount, per capita and share agree
  with each other and with the total. Which side is off can't be told from
  the file, so both are served as published (not a §4b mask: no value is
  impossible); the case is pinned (``KNOWN_SUM_EXCEPTIONS``; a re-pull that
  changes it stops the run), excluded from the two standardized sum checks,
  and named in ``limitations``.
- **Per capita = amount / num_om_beneficiaries** (verified, so
  ``pooled_rates`` is declared for both per-capita columns): every published
  per-capita figure equals its amount divided by BENES_OM_CNT within
  1 cent + $1 / beneficiaries (CMS rounds both to the cent and the dollar).
  ``num_om_beneficiaries`` is the key metric's ``metric_component``
  denominator, as ``per_pupil_expenditure`` tags ``fte_enrollment``: the
  per-capita figure is an average over those beneficiaries, and CMS
  publishes the count. No numerator is tagged: the amounts are currency,
  and a ``metric_component`` is a count.
- **Other Part B services.** CMS publishes only the two amounts; this topic
  computes the row's per capita (amount / beneficiaries, to the cent) and
  share (amount / the all-services amount, to 4 places) with CMS's own
  formulas, so the 18 rows' per-capita figures and shares add up like the
  amounts. Our calculation, said in the column descriptions and
  ``limitations``; per-user stays NULL (no users published).
- **Shares.** CMS's ``_PCT`` columns are the service's amount / the
  place's all-services amount (verified within 0.00005); ``proportion``.
  The ``all`` row's share is 1 by definition (set here, as the payer-share
  topics do).
- **Per-user payment stays, as a variant.** It is the same payment divided
  by the service's users rather than by all beneficiaries (criterion 4); it
  answers "what does Medicare pay per hospice patient". Its denominator
  (users, BENES_<svc>_CNT) belongs to the utilization family and is not
  served here, so no ``pooled_rates`` entry: ``usage`` says per-user figures
  pool as SUM(amount) / SUM(users) and are never averaged. CMS writes 0 per
  user where no beneficiary used the service (0 users: IRF 7, LTCH 119 and
  outpatient dialysis 3 place-years); a per-user average over nobody is
  undefined, so those cells are NULL (§4b, ``_null_per_user_without_users``,
  recorded on the manifest; the amounts and per-capita zeros there are real
  and kept). Per user is never below per capita (users <= beneficiaries;
  checked).
- **State age brackets kept** as ``age_bracket`` (``all``, ``under_65``,
  ``65_plus``), state rows only: CMS publishes them, they differ (2024
  standardized per capita: $13,092 under 65, $12,322 at 65 and over), and
  the ``all`` total keeps every pinned query and county comparison as is
  (precedent: the immunization topics' statewide-only race and age
  columns). The brackets partition ``all``: beneficiaries exactly, amounts
  within $1 (checked).
- **Population-Based Payment reduction left out** (TOT_PBPMT_RDCTN_AMT /
  _PCC): the part of actual payment CMS routed to ACOs and other
  population-based payment programs instead of to providers. It is already
  inside actual payment (methods paper, "Payment Reduction"), so it adds no
  spending; it is all-services and actual only (NULL on 18 of 19 service
  rows and on every standardized figure), ``NA`` before 2017, and small
  (0.16% of Georgia's actual payment in 2024, at most 1.8% of a county's).
  It says who was paid, not what care cost; an additive column later if
  wanted.
- **Georgia's row is CMS's own**, not a sum: it equals the 159 counties
  plus GA-UNKNOWN's few beneficiaries. The gap is noted on the manifest per
  run but never printed in the contract: it is, in effect, CMS's suppressed
  GA-UNKNOWN row (``gv.state_row_sentence`` words it, and stops the run if
  it ever reaches 11 beneficiaries).
- **No residual of a suppressed service.** CMS's suppression is not
  complementary: 754 of 1,782 place-year-brackets have exactly one service
  suppressed, which ``all`` minus the other 17 would reveal. Gold stores no
  residual, and ``usage``, the ``service`` description and the suppressed
  columns' ``null_meaning`` say a suppressed service is never filled in that
  way.
- **What "standardized" removes.** CMS's dictionary: "adjusted for
  geographic differences in payment rates"; its standardization method
  (CMS, MMRR 2013) also leaves out the extra payments teaching and
  safety-net hospitals receive (IME, DSH): Fulton 2024 inpatient
  standardized / actual is 0.72, more than local wages explain. Prices
  only, not health status: the methods paper's health-status clause reads
  as legacy wording (no risk-adjusted column, and Georgia's standardized /
  actual ratio is nearly the same under 65 and at 65 and over), so the
  prose keeps "prices only".

Conventions (``src/etl/health/CLAUDE.md``): key columns ``year``,
``county_fips``, ``tract_geoid`` (always NULL); state rows (``county_fips``
NULL) and county rows, ``states.parquet`` / ``counties.parquet``. ``year`` is
the calendar year of service. Suppression is inherited: CMS's ``*`` (fewer
than 11 users) is NULL, the service's whole row of figures together
(checked), never backed out of the total or computed from other cells. CMS's
``NA`` occurs in none of the columns read (checked), so every NULL is
suppression, an undefined per-user figure, or a figure CMS does not publish
for that service. Zeros are real (services nobody used).

Dedup tie-break: a documented no-op. The helper asserts (YEAR, BENE_GEO_CD,
BENE_AGE_LVL) unique and the per-year row counts; ``sort_col`` =
``num_om_beneficiaries`` would keep the larger population if a key ever
repeated with equal metrics.

§4b masks: per-user payment NULL where the service had no users (above).

Quality checks authored (§15b): services add to ``all`` (actual and
standardized, $1 per component; Washington 2024 standardized pinned out),
shares add to 1 (same exception), per capita = amount / beneficiaries,
share = amount / all-services amount, the ``all`` share is 1, per user at
least per capita, a published per user above 0 (keeps the §4b mask), per
user NULL on ``all`` and other-Part-B rows, a
service's figures NULL together, the total never NULL, payments
non-negative, one beneficiary count per place-year, age brackets add to
``all``; plus the helper's shared checks (years, no tracts, every county
every year, the state rows for each bracket, brackets state-only).

Usage:
    uv run python -m src.etl.health.cms.medicare_spending_per_capita.transform
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict
from pathlib import Path

import polars as pl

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

TOPIC = "medicare_spending_per_capita"
BRONZE_DIR = gv.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/medicare_spending_per_capita")
KEEP_AGE_BRACKETS = True  # state under-65 / 65-plus rows served (docstring)

# =============================================================================
# 2. Gold measures and their CMS columns
# =============================================================================

KEY_METRIC = "standardized_payment_per_capita"
ACTUAL_PC = "actual_payment_per_capita"
STD_AMT = "standardized_payment_amount"
ACTUAL_AMT = "actual_payment_amount"
STD_PCT = "pct_of_total_standardized_payment"
ACTUAL_PCT = "pct_of_total_actual_payment"
STD_PU = "standardized_payment_per_user"
ACTUAL_PU = "actual_payment_per_user"
OM = gv.NUM_OM_BENEFICIARIES
USERS = "_users"  # BENES_<svc>_CNT, read for the per-user mask only

# Gold measure -> CMS column suffix after "<PREFIX>_".
MEASURE_SUFFIXES: dict[str, str] = {
    KEY_METRIC: "MDCR_STDZD_PYMT_PC",
    ACTUAL_PC: "MDCR_PYMT_PC",
    STD_AMT: "MDCR_STDZD_PYMT_AMT",
    ACTUAL_AMT: "MDCR_PYMT_AMT",
    STD_PCT: "MDCR_STDZD_PYMT_PCT",
    ACTUAL_PCT: "MDCR_PYMT_PCT",
    STD_PU: "MDCR_STDZD_PYMT_PER_USER",
    ACTUAL_PU: "MDCR_PYMT_PER_USER",
}
# What CMS publishes for the total and for other Part B services.
TOTAL_MEASURES = {KEY_METRIC, ACTUAL_PC, STD_AMT, ACTUAL_AMT}
OTHER_MEASURES = {STD_AMT, ACTUAL_AMT}

PER_CAPITA = {KEY_METRIC: STD_AMT, ACTUAL_PC: ACTUAL_AMT}  # rate -> amount
SHARES = {STD_PCT: STD_AMT, ACTUAL_PCT: ACTUAL_AMT}
PER_USER = {STD_PU: STD_AMT, ACTUAL_PU: ACTUAL_AMT}

SERVICE_VALUES = [
    gv.SERVICE_ALL,
    *[s.value for s in gv.SERVICES],
    gv.OTHER_PART_B.value,
]
CATEGORY_VALUES = SERVICE_VALUES[1:]  # the 18 that partition the total
# CMS column prefix -> gold service value (TOT_MDCR_* is the total).
SERVICE_PREFIX_MAP: dict[str, str] = {
    gv.TOTAL_PREFIX: gv.SERVICE_ALL,
    **{s.prefix: s.value for s in [*gv.SERVICES, gv.OTHER_PART_B]},
}

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_COLUMNS = [*gv.key_columns(KEEP_AGE_BRACKETS), gv.SERVICE_COLUMN]
METRIC_COLUMNS = [
    KEY_METRIC,
    ACTUAL_PC,
    STD_AMT,
    ACTUAL_AMT,
    STD_PCT,
    ACTUAL_PCT,
    STD_PU,
    ACTUAL_PU,
    OM,
]
STANDARD_COLUMNS = [*KEY_COLUMNS, *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES: dict[str, pl.DataType] = {
    **gv.key_types(KEEP_AGE_BRACKETS),
    gv.SERVICE_COLUMN: pl.Utf8,
    **{c: pl.Float64 for c in METRIC_COLUMNS if c != OM},
    OM: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = list(KEY_COLUMNS)
GROUP_KEYS = ["year", "county_fips", gv.AGE_COLUMN]  # one place-year-bracket

# =============================================================================
# 4. Tolerances, pinned source cases, columns left out
# =============================================================================

# Components vs the total: one dollar per component (CMS rounds each amount
# to whole dollars; 2024 cuts them, so its components run $7-$11 under).
SUM_TOLERANCE = len(CATEGORY_VALUES)
# Shares (4 decimals each) vs 1.
SHARE_SUM_TOLERANCE = 0.001
# Published share vs amount / total: rounding to 4 decimals.
SHARE_TOLERANCE = 0.0001
# Per capita / per user vs amount / count: a cent of rounding on the rate
# plus up to a dollar on the amount, spread over the count.
RATE_CENT = 0.01
# Age brackets vs 'all': dollars rounded separately in each row.
AGE_AMOUNT_TOLERANCE = 1.0
# Data Talk's narrator keeps limitations up to the last full stop before this
# character (src/datatalk/answerer._truncate_at_sentence): the first
# LEAD_SENTENCES (Original Medicare only, the Medicare Advantage share,
# standardized vs actual, suppression) must end before it.
DATATALK_LIMITATIONS_CUT = 500
LEAD_SENTENCES = 4

# Place-years whose service amounts don't add to CMS's total (beyond
# SUM_TOLERANCE): (year, county_fips, column) -> the gap, total minus the sum
# of the 18. Pinned so a re-pull that changes them stops the run.
KNOWN_SUM_EXCEPTIONS: dict[tuple[int, str, str], float] = {
    (2024, "13303", STD_AMT): 42494.0,
}

# Every other release column, by why it stays out (module docstring). A new
# or renamed CMS column stops the run instead of silently staying in bronze.
_USE = re.compile(
    r"^(BENES_(?!TOTAL_|WTH_PTAPTB_|OM_|MA_|ER_)\w+_(CNT|PCT)"
    r"|(?!ER_)\w+_PER_1000_BENES)$"
)
NOT_IN_GOLD_RULES: dict[str, re.Pattern] = {
    "family_2_service_use_medicare_service_utilization": _USE,
    "family_3_readmissions_medicare_readmissions": re.compile(
        r"^ACUTE_HOSP_READMSN_(CNT|PCT)$"
    ),
    "family_4_er_visits_medicare_er_visits": re.compile(
        r"^(BENES_ER_VISITS_(CNT|PCT)|ER_VISITS_PER_1000_BENES)$"
    ),
    "enrollment_and_beneficiary_mix_context": re.compile(
        r"^(BENES_(TOTAL|WTH_PTAPTB|MA)_CNT|MA_PRTCPTN_RATE|BENE_AVG_AGE"
        r"|BENE_\w+_PCT)$"
    ),
    "population_based_payment_reduction_already_in_actual_payment": re.compile(
        r"^TOT_PBPMT_RDCTN_(AMT|PCC)$"
    ),
    "pqi_preventable_admissions_separate_family_state_rows_only": re.compile(
        r"^PQI\d\d_\w+$"
    ),
}

# =============================================================================
# 5. Source columns and the long frame
# =============================================================================


def service_column_maps(headers: list[str]) -> dict[str, dict[str, str | None]]:
    """``{service value: {gold measure: CMS column or None}}`` for the reshape.

    ``all`` reads TOT_MDCR_* (per capita and amounts only); the 17 services
    read all eight; other Part B services its two amounts. Every column name
    goes through ``gv.source_column`` (CMS's exceptions, and a hard stop if
    a column is missing), so a rename can never NULL a gold column.
    """

    def col(prefix: str, measure: str) -> str:
        return gv.source_column(f"{prefix}_{MEASURE_SUFFIXES[measure]}", headers)

    maps: dict[str, dict[str, str | None]] = {}
    maps[gv.SERVICE_ALL] = {
        m: (col(gv.TOTAL_PREFIX, m) if m in TOTAL_MEASURES else None)
        for m in MEASURE_SUFFIXES
    }
    for svc in gv.SERVICES:
        maps[svc.value] = {m: col(svc.prefix, m) for m in MEASURE_SUFFIXES}
    other = gv.OTHER_PART_B
    maps[other.value] = {
        m: (col(other.prefix, m) if m in OTHER_MEASURES else None)
        for m in MEASURE_SUFFIXES
    }
    for svc in [*gv.SERVICES, other]:
        users = svc.users_column
        maps[svc.value][USERS] = gv.source_column(users, headers) if users else None
    maps[gv.SERVICE_ALL][USERS] = None
    for cmap in maps.values():
        cmap[OM] = gv.OM_BENEFICIARIES_SOURCE
    return maps


def check_source_columns(
    headers: list[str], maps: dict[str, dict[str, str | None]]
) -> dict[str, list[str]]:
    """Every release column is read here or left out by exactly one rule.

    Returns the left-out columns by reason (noted on the manifest). Rename
    coverage (§4.1) for the columns left out.
    """
    read = {c for cmap in maps.values() for c in cmap.values() if c}
    read |= set(gv.ID_COLUMNS)
    left_out: dict[str, list[str]] = {k: [] for k in NOT_IN_GOLD_RULES}
    unaccounted = []
    for col in headers:
        rules = [k for k, rx in NOT_IN_GOLD_RULES.items() if rx.match(col)]
        if col in read:
            # the users columns are read for the mask and are also family 2's
            if rules and col not in {m[USERS] for m in maps.values()}:
                raise ValueError(f"{col} is read here and matches {rules}")
            continue
        if len(rules) != 1:
            unaccounted.append((col, rules))
            continue
        left_out[rules[0]].append(col)
    if unaccounted:
        raise ValueError(f"release columns not accounted for once: {unaccounted}")
    return left_out


def cast_long(
    long: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Cast the measures; ``NA`` must not occur in any of them."""
    types = {m: pl.Float64 for m in MEASURE_SUFFIXES}
    types[OM] = pl.Int64
    types[USERS] = pl.Int64
    typed, counts = gv.cast_values(
        long,
        types,
        manifest,
        note_key="source_markers_by_service",
        by=["detail_level", gv.SERVICE_COLUMN],
    )
    not_produced = counts.filter(pl.col("not_produced") > 0)
    if not_produced.height:
        raise ValueError(
            "CMS 'NA' (not produced) in a column read here; the null_meaning "
            f"says every NULL is suppression: {not_produced}"
        )
    return typed, counts


# =============================================================================
# 6. Derived figures, cross-checks, the §4b mask
# =============================================================================


def _all_amount(column: str) -> pl.Expr:
    """The place-year-bracket's all-services value of ``column``."""
    return (
        pl.col(column)
        .filter(pl.col(gv.SERVICE_COLUMN) == gv.SERVICE_ALL)
        .first()
        .over(GROUP_KEYS)
    )


def add_derived(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Other Part B per capita and share (CMS's formulas), the 'all' share = 1.

    Our calculation from published amounts, rounded as CMS rounds (cents,
    4 decimals). Counts noted (``derived_cells``).
    """
    other = pl.col(gv.SERVICE_COLUMN) == gv.OTHER_PART_B.value
    is_all = pl.col(gv.SERVICE_COLUMN) == gv.SERVICE_ALL
    exprs = []
    for rate, amount in PER_CAPITA.items():
        exprs.append(
            pl.when(other)
            .then((pl.col(amount) / pl.col(OM)).round(2))
            .otherwise(pl.col(rate))
            .alias(rate)
        )
    for share, amount in SHARES.items():
        exprs.append(
            pl.when(is_all)
            .then(pl.lit(1.0))
            .when(other)
            .then((pl.col(amount) / _all_amount(amount)).round(4))
            .otherwise(pl.col(share))
            .alias(share)
        )
    out = df.with_columns(exprs)
    manifest.add_note(
        "derived_cells",
        {
            "other_part_b_per_capita_and_share": int(
                out.filter(other).select(pl.col(KEY_METRIC).is_not_null().sum()).item()
            ),
            "all_row_share_set_to_1": int(out.filter(is_all).height),
            "formula": "per capita = amount / num_om_beneficiaries (round 2); "
            "share = amount / all-services amount (round 4)",
        },
    )
    return out


def _group_sums(df: pl.DataFrame, column: str) -> pl.DataFrame:
    """Per place-year-bracket: the 'all' value, the 18 categories' sum and
    how many of them are published (one grouped scan)."""
    cat = pl.col(gv.SERVICE_COLUMN) != gv.SERVICE_ALL
    return df.group_by(GROUP_KEYS).agg(
        pl.col(column).filter(~cat).first().alias("_all"),
        pl.col(column).filter(cat).sum().alias("_sum"),
        pl.col(column).filter(cat).count().alias("_n"),
    )


def check_partition(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """The 18 categories add to the total (amounts) and to 1 (shares).

    Where all 18 are published. Any gap beyond tolerance that is not pinned
    in KNOWN_SUM_EXCEPTIONS (or a pinned one that changed) stops the run.
    """
    summary = {}
    found: dict[tuple[int, str, str], float] = {}
    for column, tol in [
        (STD_AMT, SUM_TOLERANCE),
        (ACTUAL_AMT, SUM_TOLERANCE),
        (STD_PCT, SHARE_SUM_TOLERANCE),
        (ACTUAL_PCT, SHARE_SUM_TOLERANCE),
    ]:
        sums = _group_sums(df, column).filter(pl.col("_n") == len(CATEGORY_VALUES))
        target = pl.col("_all") if column in (STD_AMT, ACTUAL_AMT) else pl.lit(1.0)
        sums = sums.with_columns((target - pl.col("_sum")).alias("_gap"))
        over = sums.filter(pl.col("_gap").abs() > tol + 1e-9)
        for row in over.iter_rows(named=True):
            key_col = STD_AMT if column in (STD_AMT, STD_PCT) else ACTUAL_AMT
            key = (int(row["year"]), str(row["county_fips"]), key_col)
            if key not in KNOWN_SUM_EXCEPTIONS:
                raise ValueError(f"{column}: services don't add up: {row}")
            if column in (STD_AMT, ACTUAL_AMT):
                found[key] = float(row["_gap"])
        within = sums.filter(pl.col("_gap").abs() <= tol + 1e-9)
        summary[column] = {
            "place_years_checked": sums.height,
            "within_tolerance": within.height,
            "tolerance": tol,
            "gap_min": float(within["_gap"].min()),
            "gap_max": float(within["_gap"].max()),
            "outside_tolerance": over.select(*GROUP_KEYS, "_gap").to_dicts(),
        }
    if found != KNOWN_SUM_EXCEPTIONS:
        raise ValueError(
            f"pinned sum exceptions changed: found {found}, pinned "
            f"{KNOWN_SUM_EXCEPTIONS}; re-check the source and the prose"
        )
    manifest.add_note("services_add_to_total", summary)


def check_rates(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Published per capita = amount / beneficiaries, per user = amount /
    users, share = amount / total, per user >= per capita. Stops otherwise."""
    summary = {}
    published = pl.col(gv.SERVICE_COLUMN) != gv.OTHER_PART_B.value
    for rate, amount in PER_CAPITA.items():
        rows = df.filter(published & pl.col(rate).is_not_null())
        excess = (pl.col(amount) / pl.col(OM) - pl.col(rate)).abs() - (
            RATE_CENT + 1.0 / pl.col(OM)
        )
        worst = rows.select(excess.max()).item()
        if worst > 0:
            raise ValueError(f"{rate} is not {amount} / {OM}: excess {worst}")
        summary[rate] = {"rows": rows.height, "max_excess_vs_tolerance": worst}
    for rate, amount in PER_USER.items():
        rows = df.filter(pl.col(rate).is_not_null() & (pl.col(USERS) > 0))
        excess = (pl.col(amount) / pl.col(USERS) - pl.col(rate)).abs() - (
            RATE_CENT + 1.0 / pl.col(USERS)
        )
        worst = rows.select(excess.max()).item()
        if worst > 0:
            raise ValueError(f"{rate} is not {amount} / users: excess {worst}")
        summary[rate] = {"rows": rows.height, "max_excess_vs_tolerance": worst}
    for share, amount in SHARES.items():
        rows = df.with_columns(
            (pl.col(amount) / _all_amount(amount) - pl.col(share)).abs().alias("_d")
        ).filter(
            published
            & (pl.col(gv.SERVICE_COLUMN) != gv.SERVICE_ALL)
            & pl.col(share).is_not_null()
        )
        worst = rows["_d"].max()
        if worst > SHARE_TOLERANCE:
            raise ValueError(f"{share} is not {amount} / total: {worst}")
        summary[share] = {"rows": rows.height, "max_abs_diff": worst}
    for pu, pc in [(STD_PU, KEY_METRIC), (ACTUAL_PU, ACTUAL_PC)]:
        # Users = 0 rows carry CMS's placeholder 0 per user (masked later).
        below = df.filter(
            (pl.col(USERS) > 0) & (pl.col(pu) < pl.col(pc) - RATE_CENT)
        ).height
        if below:
            raise ValueError(f"{pu} below {pc} on {below} rows")
    manifest.add_note("published_rates_match_their_parts", summary)


def check_co_suppression(df: pl.DataFrame) -> None:
    """CMS suppresses a service's figures together: within a row the amount,
    per capita and share columns are all NULL or all published, and the
    users count is suppressed exactly when they are."""
    cols = [KEY_METRIC, ACTUAL_PC, STD_AMT, ACTUAL_AMT, STD_PCT, ACTUAL_PCT]
    nulls = pl.sum_horizontal([pl.col(c).is_null() for c in cols])
    mixed = df.filter((nulls > 0) & (nulls < len(cols)))
    if mixed.height:
        raise ValueError(f"partly suppressed rows: {mixed.head(5)}")
    svc = df.filter(
        ~pl.col(gv.SERVICE_COLUMN).is_in([gv.SERVICE_ALL, gv.OTHER_PART_B.value])
    )
    off = svc.filter(pl.col(STD_AMT).is_null() != pl.col(USERS).is_null())
    if off.height:
        raise ValueError(f"users and payment suppressed apart: {off.head(5)}")


def check_age_partition(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """State under_65 + 65_plus = all: beneficiaries exactly, amounts within
    AGE_AMOUNT_TOLERANCE (where all three are published)."""
    state = df.filter(pl.col("detail_level") == "state")
    summary = {}
    is_all = pl.col(gv.AGE_COLUMN) == gv.AGE_ALL
    for col, tol in [
        (OM, 0.0),
        (STD_AMT, AGE_AMOUNT_TOLERANCE),
        (ACTUAL_AMT, AGE_AMOUNT_TOLERANCE),
    ]:
        piv = state.group_by("year", gv.SERVICE_COLUMN).agg(
            pl.col(col).filter(is_all).first().alias("a"),
            pl.col(col).filter(~is_all).sum().alias("p"),
            pl.col(col).filter(~is_all).count().alias("n"),
        )
        piv = piv.filter(pl.col("a").is_not_null() & (pl.col("n") == 2))
        gap = (piv["a"] - piv["p"]).abs()
        if gap.max() > tol + 1e-9:
            raise ValueError(f"{col}: age brackets don't add to 'all' ({gap.max()})")
        summary[col] = {"cells": piv.height, "max_abs_gap": float(gap.max())}
    manifest.add_note("age_brackets_add_to_all", summary)


def _null_per_user_without_users(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """§4b: per-user payment NULL where the service had no users.

    CMS publishes 0 per user when no Original Medicare beneficiary in the
    place used the service (users = 0; 0 is never suppressed): an average
    over nobody is undefined, and $0 would read as free care. The amount
    and per-capita zeros on those rows are real and kept.
    """
    no_users = pl.col(USERS) == 0
    for column in PER_USER:
        hit = df.filter(no_users & pl.col(column).is_not_null())
        if hit.height:
            nonzero = hit.filter(pl.col(column) != 0).height
            if nonzero:
                raise ValueError(f"{column}: {nonzero} nonzero values with 0 users")
            manifest.record_masked(
                column,
                hit.height,
                "per-user payment over zero users (CMS shows 0): undefined",
                years=sorted(hit["year"].unique().to_list()),
            )
            manifest.add_note(
                f"masked_{column}_by_service",
                hit.group_by(gv.SERVICE_COLUMN)
                .len()
                .sort(gv.SERVICE_COLUMN)
                .to_dicts(),
            )
    return df.with_columns(
        [pl.when(no_users).then(None).otherwise(pl.col(c)).alias(c) for c in PER_USER]
    )


def note_zero_user_standardized(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Record the place-years with no users but a standardized amount
    (preserved: CMS can price a stay Medicare paid nothing for)."""
    rows = df.filter((pl.col(USERS) == 0) & (pl.col(STD_AMT) > 0))
    manifest.add_note(
        "standardized_amount_with_zero_users",
        rows.select(
            "year", "county_fips", gv.SERVICE_COLUMN, STD_AMT, KEY_METRIC, ACTUAL_AMT
        ).to_dicts(),
    )


# =============================================================================
# 7. Facts for the prose
# =============================================================================


def spending_facts(df: pl.DataFrame) -> dict:
    """Georgia's total per capita, first and latest year, and the latest
    year's county range, for the description (data-derived)."""
    total = df.filter(
        (pl.col(gv.SERVICE_COLUMN) == gv.SERVICE_ALL)
        & (pl.col(gv.AGE_COLUMN) == gv.AGE_ALL)
    )
    state = total.filter(pl.col("detail_level") == "state").sort("year")
    first, last = state.row(0, named=True), state.row(-1, named=True)
    county = total.filter(
        (pl.col("detail_level") == "county") & (pl.col("year") == last["year"])
    )
    return {
        "first_year": int(first["year"]),
        "first_std": float(first[KEY_METRIC]),
        "last_year": int(last["year"]),
        "last_std": float(last[KEY_METRIC]),
        "last_actual": float(last[ACTUAL_PC]),
        "county_min": float(county[KEY_METRIC].min()),
        "county_max": float(county[KEY_METRIC].max()),
    }


def _usd(x: float) -> str:
    return f"${x:,.0f}"


# =============================================================================
# 8. Contract
# =============================================================================

_SUPPRESSED_MEANING = (
    f"Suppressed by CMS ('*'): fewer than {gv.MIN_CELL} Original Medicare "
    "beneficiaries in the place used the service that year, so CMS withholds "
    "all of the service's figures for that place and year. Never filled in "
    "from the total or other services: a suppressed service is never "
    "computed as 'all' minus the other services."
)


def _exception_sentence() -> str:
    (year, fips, _), gap = next(iter(KNOWN_SUM_EXCEPTIONS.items()))
    return (
        f"One source inconsistency is served as published: in {year} the "
        f"standardized service amounts of Washington County ({fips}) add to "
        f"{_usd(gap)} less than CMS's standardized total, so its shares add to "
        "slightly under 1."
    )


def build_limitations(
    facts: gv.MedicareAdvantageFacts,
    release: gv.Release,
    om_gap: dict,
) -> str:
    # Data Talk keeps only the text before the last full stop under 500
    # characters: the Original Medicare scope, the Medicare Advantage share,
    # standardized vs actual and suppression come first, with no decimal
    # point before them.
    parts = [
        gv.ORIGINAL_MEDICARE_LEAD,
        gv.ma_share_sentence(facts),
        "Standardized figures remove geographic price differences; actual is "
        "what Medicare paid.",
        f"Figures on under {gv.MIN_CELL} users are suppressed (NULL).",
        "Per-capita figures divide by those beneficiaries "
        f"({OM}), not by all Medicare enrollees or residents.",
        gv.POPULATION_SENTENCE,
        gv.SUPPRESSION_SENTENCE,
        "Per-user payment is NULL where no beneficiary used the service (CMS "
        "shows 0 over zero users), and on the 'all' and "
        "'other_part_b_services' rows, which CMS publishes no per-user "
        "figure for.",
        "For 'other_part_b_services' CMS publishes only the amounts: its per "
        "capita and share are our calculation (amount / num_om_beneficiaries; "
        "amount / the all-services amount), CMS's own formulas for the other "
        "services; the 'all' row's share is 1 by definition.",
        "Standardized figures adjust for prices only (CMS's dictionary: "
        "adjusted for geographic differences in payment rates; the file has "
        "no risk-adjusted figure), so places with sicker or older "
        "beneficiaries still spend more per capita.",
        gv.state_row_sentence(om_gap),
        gv.UNKNOWN_COUNTY_SENTENCE,
        _exception_sentence(),
        "Payments CMS routed to accountable care organizations instead of "
        "providers (its Population-Based Payment reduction, from 2017) are "
        "already inside actual payment and are not shown separately.",
        gv.AGE_BRACKET_SENTENCE,
        gv.release_sentence(release),
        "tract_geoid is always NULL.",
    ]
    lead = " ".join(parts[:LEAD_SENTENCES]).replace("%%", "%")
    if len(lead) >= DATATALK_LIMITATIONS_CUT:
        raise ValueError(
            f"limitations lead is {len(lead)} characters; Data Talk keeps only "
            f"the sentences ending before {DATATALK_LIMITATIONS_CUT}: shorten it"
        )
    return " ".join(parts)


def build_usage() -> str:
    return (
        "Star-schema fact table at state and county grain: state rows have "
        "county_fips NULL, county rows join the counties dimension on "
        "county_fips; tract_geoid is always NULL. Pin service = 'all' for "
        "total spending and age_bracket = 'all' to compare places. Compare "
        f"places with {KEY_METRIC} (prices evened out); use {ACTUAL_PC} for "
        "what Medicare actually paid. Per-capita figures are per Original "
        "Medicare (fee-for-service) beneficiary with Parts A and B, counted "
        "for each month entitled "
        f"({OM}), not per Medicare enrollee or resident: never multiply them "
        "by total Medicare enrollment or population. For several counties, "
        "pool per capita "
        f"as SUM({STD_AMT}) / SUM({OM}) (or the actual pair) within one "
        "service, year and age bracket, never an average of county figures. "
        f"{OM} repeats on every service row of a place: never add it across "
        "services. The 18 services other than 'all' add up to 'all' (amounts "
        "and per capita), but a suppressed service is never filled in as "
        "'all' minus the other services: CMS withholds it because fewer than "
        f"{gv.MIN_CELL} beneficiaries used it. A service's share for several "
        "places is "
        "SUM(its amount) / SUM(the 'all' amount). Per-user payment pools as "
        "SUM(amount) / SUM(users of the service); users are not in this table, "
        "so never average per-user figures. Never add standardized and actual "
        "figures to each other. Read directly with DuckDB over Parquet."
    )


def _service_description() -> str:
    parts = [f"'{s.value}' ({s.definition})" for s in gv.SERVICES]
    other = gv.OTHER_PART_B
    return (
        "Type of service Medicare paid for: 'all' (every service, CMS's "
        "TOT_MDCR_* totals), " + "; ".join(parts) + f"; and '{other.value}' "
        f"({other.definition}; CMS publishes only its amounts). The 18 "
        "services other than 'all' do not overlap and add up to 'all'; a "
        "suppressed service is never filled in as 'all' minus the others."
    )


_STD = (
    "standardized: CMS removes geographic differences in Medicare's payment "
    "rates (local wages and other input prices) and the extra payments "
    "teaching and safety-net hospitals receive, so places compare on the "
    "care used, not on prices"
)
_ACTUAL = "actual: what Medicare paid, at the place's own payment rates"
_PER = (
    "per Original Medicare beneficiary with Parts A and B, counted for each "
    "month entitled "
    f"({OM}), not per Medicare enrollee or resident"
)
_OTHER_CALC = (
    " On 'other_part_b_services' rows it is our calculation, CMS's formula "
    "applied to the published amount."
)
_PU_NULL = (
    "NULL on 'all' and 'other_part_b_services' rows (CMS publishes no "
    "per-user figure for them); where CMS suppresses the service (fewer "
    f"than {gv.MIN_CELL} users; never filled in from other figures); and "
    "where no beneficiary used the service "
    "(CMS shows 0 per user over zero users, an undefined average)."
)
_PU_MASK = (
    " Where no beneficiary used the service CMS publishes 0 per user; those "
    "cells are NULL here, since an average over nobody is undefined (the "
    "amount and per-capita zeros there are kept)."
)


def _service_column() -> dict:
    return {
        "name": gv.SERVICE_COLUMN,
        "type": "string",
        "nullable": False,
        "validValues": SERVICE_VALUES,
        "example": gv.SERVICE_ALL,
        "short_description": "Type of service ('all' = total Medicare spending).",
        "description": _service_description(),
    }


def _per_capita_columns(facts: dict) -> list[dict]:
    return [
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "currency",
            "key_metric": True,
            "label": "Standardized Medicare Spending per Beneficiary",
            "example": round(facts["last_std"], 2),
            "null_meaning": _SUPPRESSED_MEANING,
            "short_description": (
                "Original Medicare spending per fee-for-service beneficiary, "
                "with geographic price differences removed (dollars)."
            ),
            "description": (
                "Medicare payment per beneficiary for the service in the year, "
                f"in dollars, {_STD}; {_PER} (CMS "
                "<SERVICE>_MDCR_STDZD_PYMT_PC; TOT_MDCR_STDZD_PYMT_PC on 'all' "
                f"rows). Equals {STD_AMT} / {OM}. For several places pool as "
                f"SUM({STD_AMT}) / SUM({OM}), never an average." + _OTHER_CALC
            ),
        },
        {
            "name": ACTUAL_PC,
            "type": "float64",
            "unit": "currency",
            "label": "Actual Medicare Spending per Beneficiary",
            "null_meaning": _SUPPRESSED_MEANING,
            "description": (
                f"Medicare payment per beneficiary, in dollars, {_ACTUAL}; "
                f"{_PER} (CMS <SERVICE>_MDCR_PYMT_PC). Equals "
                f"{ACTUAL_AMT} / {OM}; pool as SUM({ACTUAL_AMT}) / SUM({OM})."
                + _OTHER_CALC
            ),
        },
    ]


def _amount_and_share_columns() -> list[dict]:
    care = (
        "Total Medicare payment for the place's Original Medicare "
        "beneficiaries' care of this type in the year, in dollars, "
    )
    return [
        {
            "name": STD_AMT,
            "type": "float64",
            "unit": "currency",
            "label": "Standardized Medicare Spending (Total)",
            "null_meaning": _SUPPRESSED_MEANING,
            "description": (
                f"{care}{_STD} (CMS <SERVICE>_MDCR_STDZD_PYMT_AMT). The "
                "services add up to 'all'. Never add it to the actual amount."
            ),
        },
        {
            "name": ACTUAL_AMT,
            "type": "float64",
            "unit": "currency",
            "label": "Actual Medicare Spending (Total)",
            "null_meaning": _SUPPRESSED_MEANING,
            "description": (
                f"{care}{_ACTUAL} (CMS <SERVICE>_MDCR_PYMT_AMT). Includes "
                "payments CMS routed to accountable care organizations instead "
                "of providers (from 2017). The services add up to 'all'."
            ),
        },
        {
            "name": STD_PCT,
            "type": "float64",
            "unit": "proportion",
            "label": "Share of Standardized Spending",
            "null_meaning": _SUPPRESSED_MEANING,
            "description": (
                "The service's share of the place's total standardized "
                "Original Medicare payment, 0-1 (0.30 = 30%%; CMS "
                "<SERVICE>_MDCR_STDZD_PYMT_PCT, amount / the all-services "
                "amount). 1 on 'all' rows." + _OTHER_CALC
            ),
        },
        {
            "name": ACTUAL_PCT,
            "type": "float64",
            "unit": "proportion",
            "label": "Share of Actual Spending",
            "null_meaning": _SUPPRESSED_MEANING,
            "description": (
                "The service's share of the place's total actual Original "
                "Medicare payment, 0-1 (CMS <SERVICE>_MDCR_PYMT_PCT). 1 on 'all' rows."
                + _OTHER_CALC
            ),
        },
    ]


def _per_user_and_count_columns() -> list[dict]:
    return [
        {
            "name": STD_PU,
            "type": "float64",
            "unit": "currency",
            "label": "Standardized Medicare Spending per User",
            "null_meaning": _PU_NULL,
            "description": (
                "Medicare payment per Original Medicare (fee-for-service) "
                "beneficiary who used the service (not Medicare Advantage "
                "enrollees), in "
                f"dollars, {_STD} (CMS <SERVICE>_MDCR_STDZD_PYMT_PER_USER; "
                "FQHC_RHC_MDCR_STDZD_PYMT_PU). The amount divided by the "
                "service's users, not by all beneficiaries, so it is always at "
                "least the per-capita figure. Users are not in this table: pool "
                "as SUM(amount) / SUM(users), never an average." + _PU_MASK
            ),
        },
        {
            "name": ACTUAL_PU,
            "type": "float64",
            "unit": "currency",
            "label": "Actual Medicare Spending per User",
            "null_meaning": _PU_NULL,
            "description": (
                "Medicare payment per Original Medicare (fee-for-service) "
                "beneficiary who used the service (not Medicare Advantage "
                "enrollees), in "
                f"dollars, {_ACTUAL} (CMS <SERVICE>_MDCR_PYMT_PER_USER)." + _PU_MASK
            ),
        },
        gv.om_beneficiaries_column(
            metric_component="denominator",
            extra=(
                "The denominator of every per-capita figure here. The same "
                "count repeats on every service row of a place and year: never "
                "add it across services."
            ),
        ),
    ]


def build_columns(release: gv.Release, facts: dict) -> list[dict]:
    """The contract declaration, in STANDARD_COLUMNS order."""
    return [
        *gv.key_column_declarations(release, KEEP_AGE_BRACKETS),
        _service_column(),
        *_per_capita_columns(facts),
        *_amount_and_share_columns(),
        *_per_user_and_count_columns(),
    ]


def _q(name: str, description: str, query: str, dimension: str = "accuracy") -> dict:
    return {
        "name": name,
        "description": description,
        "dimension": dimension,
        "query": query,
        "mustBe": 0,
    }


def _pinned_exclusion(column: str) -> str:
    """SQL excluding KNOWN_SUM_EXCEPTIONS for ``column``'s family."""
    cells = [(y, f) for (y, f, c) in KNOWN_SUM_EXCEPTIONS if c == column]
    return "".join(
        f" AND NOT (year = {y} AND county_fips IS NOT DISTINCT FROM '{f}')"
        for y, f in cells
    )


_GROUP_SQL = ", ".join(GROUP_KEYS)
_SVC = gv.SERVICE_COLUMN


def _partition_checks() -> list[dict]:
    """Services add to 'all'; shares add to 1 and equal amount / total."""
    n_cat = len(CATEGORY_VALUES)
    checks = []
    for amount, share, label in [
        (STD_AMT, STD_PCT, "standardized"),
        (ACTUAL_AMT, ACTUAL_PCT, "actual"),
    ]:
        excl = _pinned_exclusion(amount)
        pinned = " (Washington County 2024 is a pinned source exception)."
        checks += [
            _q(
                f"services_add_to_all_{label}",
                f"The {n_cat} services other than 'all' add up to the 'all' "
                f"{amount} within ${SUM_TOLERANCE} (CMS rounds each amount to "
                "whole dollars), wherever all are published"
                + (pinned if excl else "."),
                f"SELECT COUNT(*) FROM (SELECT {_GROUP_SQL},"
                f" MAX(CASE WHEN {_SVC} = 'all' THEN {amount} END) AS total,"
                f" SUM(CASE WHEN {_SVC} <> 'all' THEN {amount} END) AS parts,"
                f" COUNT(CASE WHEN {_SVC} <> 'all' THEN {amount} END) AS n"
                f" FROM {{object}} GROUP BY {_GROUP_SQL})"
                f" WHERE n = {n_cat} AND ABS(total - parts) > {SUM_TOLERANCE}" + excl,
            ),
            _q(
                f"service_shares_add_to_one_{label}",
                f"The {n_cat} services' {share} add to 1 within "
                f"{SHARE_SUM_TOLERANCE} wherever all are published"
                + (pinned if excl else "."),
                f"SELECT COUNT(*) FROM (SELECT {_GROUP_SQL},"
                f" SUM(CASE WHEN {_SVC} <> 'all' THEN {share} END) AS s,"
                f" COUNT(CASE WHEN {_SVC} <> 'all' THEN {share} END) AS n"
                f" FROM {{object}} GROUP BY {_GROUP_SQL})"
                f" WHERE n = {n_cat} AND ABS(s - 1) > {SHARE_SUM_TOLERANCE}" + excl,
            ),
            _q(
                f"share_is_amount_over_all_{label}",
                f"{share} = {amount} / the place's 'all' {amount} (within "
                f"{SHARE_TOLERANCE}; CMS rounds shares to 4 decimals).",
                f"SELECT COUNT(*) FROM (SELECT {share}, {amount},"
                f" MAX(CASE WHEN {_SVC} = 'all' THEN {amount} END)"
                f" OVER (PARTITION BY {_GROUP_SQL}) AS total FROM {{object}})"
                f" WHERE {share} IS NOT NULL AND total > 0"
                f" AND ABS({share} - {amount} / total) > {SHARE_TOLERANCE}",
            ),
        ]
    return checks


def _rate_checks() -> list[dict]:
    """Per capita = amount / beneficiaries; per user >= per capita."""
    checks = [
        _q(
            f"{rate}_is_amount_over_beneficiaries",
            f"{rate} = {amount} / {OM} within a cent plus $1 / {OM} (CMS "
            "rounds the rate to the cent and the amount to the dollar).",
            f"SELECT COUNT(*) FROM {{object}} WHERE {rate} IS NOT NULL"
            f" AND ({OM} IS NULL OR {OM} <= 0 OR ABS({rate} - {amount} / {OM})"
            f" > {RATE_CENT} + 1.0 / {OM})",
        )
        for rate, amount in PER_CAPITA.items()
    ]
    checks += [
        _q(
            f"{pu}_at_least_per_capita",
            f"{pu} >= {pc} (less a cent): users are some of the beneficiaries, "
            "so payment per user is never below payment per beneficiary.",
            f"SELECT COUNT(*) FROM {{object}} WHERE {pu} < {pc} - {RATE_CENT}",
        )
        for pu, pc in [(STD_PU, KEY_METRIC), (ACTUAL_PU, ACTUAL_PC)]
    ]
    return checks


def _structural_checks() -> list[dict]:
    """Co-null rules, completeness, signs, the repeated count, age brackets."""
    n_svc = len(SERVICE_VALUES)
    payments = [KEY_METRIC, ACTUAL_PC, STD_AMT, ACTUAL_AMT, STD_PU, ACTUAL_PU]
    published = [KEY_METRIC, ACTUAL_PC, STD_AMT, ACTUAL_AMT, STD_PCT, ACTUAL_PCT]
    return [
        _q(
            "all_row_share_is_one",
            "The 'all' row's shares are 1 by definition.",
            f"SELECT COUNT(*) FROM {{object}} WHERE {_SVC} = 'all'"
            f" AND ({STD_PCT} IS DISTINCT FROM 1 OR {ACTUAL_PCT} IS DISTINCT FROM 1)",
            "consistency",
        ),
        _q(
            "per_user_not_on_all_or_other_rows",
            "CMS publishes no per-user figure for 'all' or 'other_part_b_services'.",
            f"SELECT COUNT(*) FROM {{object}} WHERE {_SVC} IN ('all',"
            f" '{gv.OTHER_PART_B.value}') AND ({STD_PU} IS NOT NULL"
            f" OR {ACTUAL_PU} IS NOT NULL)",
            "consistency",
        ),
        _q(
            "service_figures_suppressed_together",
            "CMS suppresses a service's figures together: per capita, amount "
            "and share (standardized and actual) are all NULL or all published, "
            "and per-user payment is NULL wherever they are.",
            "SELECT COUNT(*) FROM {object} WHERE "
            + " + ".join(f"({c} IS NULL)::INT" for c in published)
            + " NOT IN (0, 6)"
            f" OR ({STD_AMT} IS NULL AND ({STD_PU} IS NOT NULL"
            f" OR {ACTUAL_PU} IS NOT NULL))",
            "consistency",
        ),
        _q(
            "total_never_null",
            "CMS publishes the all-services figures for Georgia and every "
            "county (only GA-UNKNOWN, left out, is suppressed).",
            f"SELECT COUNT(*) FROM {{object}} WHERE {_SVC} = 'all' AND ("
            + " OR ".join(f"{c} IS NULL" for c in payments[:4])
            + ")",
            "completeness",
        ),
        _q(
            "payments_non_negative",
            "Medicare payments and their per-capita and per-user figures are "
            "never negative.",
            "SELECT COUNT(*) FROM {object} WHERE "
            + " OR ".join(f"{c} < 0" for c in payments),
        ),
        _q(
            "per_user_positive_where_published",
            "A published per-user payment is above 0: CMS's placeholder 0 over "
            "zero users is NULLed (§4b mask), so a 0 here means the mask was "
            "undone.",
            f"SELECT COUNT(*) FROM {{object}} WHERE {STD_PU} <= 0 OR {ACTUAL_PU} <= 0",
        ),
        _q(
            "beneficiaries_same_on_every_service_row",
            f"{OM} is the place's count, repeated on all {n_svc} service rows, "
            f"never NULL and at least {gv.MIN_CELL}.",
            f"SELECT COUNT(*) FROM (SELECT {_GROUP_SQL}, COUNT(*) AS rows_,"
            f" COUNT(DISTINCT {OM}) AS d, COUNT({OM}) AS n, MIN({OM}) AS lo"
            f" FROM {{object}} GROUP BY {_GROUP_SQL})"
            f" WHERE rows_ <> {n_svc} OR d <> 1 OR n <> {n_svc}"
            f" OR lo < {gv.MIN_CELL}",
            "consistency",
        ),
        _age_partition_check(),
    ]


def _age_partition_check() -> dict:
    age = gv.AGE_COLUMN
    parts = []
    for alias, col in [("b", OM), ("s", STD_AMT), ("a", ACTUAL_AMT)]:
        parts += [
            f"MAX(CASE WHEN {age} = 'all' THEN {col} END) AS {alias}_all",
            f"SUM(CASE WHEN {age} <> 'all' THEN {col} END) AS {alias}_parts",
            f"COUNT(CASE WHEN {age} <> 'all' THEN {col} END) AS {alias}_n",
        ]
    tol = AGE_AMOUNT_TOLERANCE
    return _q(
        "age_brackets_add_to_all",
        f"On Georgia's rows under_65 + 65_plus = all: {OM} exactly, the "
        f"amounts within ${tol:.0f} (CMS rounds each row), wherever all three "
        "are published.",
        f"SELECT COUNT(*) FROM (SELECT year, {_SVC}, "
        + ", ".join(parts)
        + f" FROM {{object}} WHERE county_fips IS NULL GROUP BY year, {_SVC})"
        " WHERE b_all <> b_parts"
        f" OR (s_n = 2 AND s_all IS NOT NULL AND ABS(s_all - s_parts) > {tol})"
        f" OR (a_n = 2 AND a_all IS NOT NULL AND ABS(a_all - a_parts) > {tol})",
    )


def topic_quality_checks() -> list[dict]:
    """The topic's cross-column invariants (§15b)."""
    return [*_partition_checks(), *_rate_checks(), *_structural_checks()]


def build_description(release: gv.Release, facts: dict) -> str:
    return (
        "How much Original Medicare (fee-for-service) pays for the care of "
        "beneficiaries living in Georgia and each of its "
        f"{gv.NUM_GEORGIA_COUNTIES} counties, per beneficiary and in total, "
        "for all care and by type of service (hospital inpatient and "
        "outpatient, skilled nursing, home health, hospice, physician visits, "
        "procedures, tests, imaging, equipment, dialysis and more), from CMS's "
        "Medicare Geographic Variation data. The headline is standardized "
        "spending per beneficiary, with geographic price differences removed "
        "so places compare on the care used: statewide "
        f"{_usd(facts['first_std'])} in {facts['first_year']} and "
        f"{_usd(facts['last_std'])} in {facts['last_year']} (actual "
        f"{_usd(facts['last_actual'])}), and "
        f"{_usd(facts['county_min'])}-{_usd(facts['county_max'])} across "
        f"counties in {facts['last_year']}. Per Original Medicare beneficiary, "
        "not per Medicare enrollee: Medicare Advantage enrollees are not "
        f"covered. Calendar years {release.first_year}-{release.last_year}; "
        "Georgia also by age (under 65, 65 and over)."
    )


def build_non_additive() -> list[dict]:
    """``num_om_beneficiaries`` across services; standardized vs actual."""
    return [
        {
            "column": gv.SERVICE_COLUMN,
            "metrics": [OM],
            "reason": (
                f"{OM} is the place's count of Original Medicare "
                "beneficiaries, repeated on every service row: the same "
                "people, so it never adds across services. (The payment "
                "amounts do add: the services other than 'all' sum to 'all'.)"
            ),
        },
        {
            "column": STD_AMT,
            "with": [ACTUAL_AMT],
            "reason": (
                "The standardized and actual amounts are the same payments "
                "measured two ways: never add them."
            ),
        },
        {
            "column": KEY_METRIC,
            "with": [ACTUAL_PC],
            "reason": (
                "Standardized and actual spending per beneficiary are the same "
                "payments measured two ways: never add them."
            ),
        },
    ]


def emit_contract(
    release: gv.Release,
    ma: gv.MedicareAdvantageFacts,
    facts: dict,
    om_gap: dict,
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=build_description(release, facts),
        title="Medicare Spending per Beneficiary (CMS)",
        summary=(
            "Original Medicare spending per fee-for-service beneficiary in "
            "Georgia and its counties, standardized and actual, by type of "
            "service."
        ),
        columns=build_columns(release, facts),
        source=gv.source_citation(release),
        source_url=gv.SOURCE_URL,
        update_frequency="annual",
        year_range=(release.first_year, release.last_year),
        limitations=build_limitations(ma, release, om_gap),
        usage=build_usage(),
        quality_checks=[
            *topic_quality_checks(),
            *gv.shared_quality_checks(release, KEEP_AGE_BRACKETS),
        ],
        # CMS's '*' is NULL; a published 0 is a service nobody used.
        suppressed_to_null=True,
        zero_is_real=True,
        # Per capita = amount / beneficiaries on every published row
        # (check_rates): places pool as a ratio of sums.
        pooled_rates=[
            {"column": KEY_METRIC, "numerator": STD_AMT, "denominator": OM},
            {"column": ACTUAL_PC, "numerator": ACTUAL_AMT, "denominator": OM},
        ],
        non_additive=build_non_additive(),
        search_aliases={
            "en": [
                "medicare costs",
                "medicare payments",
                "how much medicare pays",
                "medicare spending per person",
                "health care costs",
                "medical spending",
                "price-adjusted spending",
                "cost per patient",
                "hospital costs",
                "medicare expenditures",
            ],
            "es": [
                "costos de medicare",
                "pagos de medicare",
                "gasto de medicare",
                "gasto por persona",
                "cuánto paga medicare",
                "gasto médico",
                "costos de salud",
                "costo por paciente",
                "costos hospitalarios",
                "gasto ajustado",
            ],
        },
    )


# =============================================================================
# 9. Pipeline
# =============================================================================


def build_gold(
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, gv.Release, gv.MedicareAdvantageFacts]:
    """Read, key, reshape, type, derive and check; collision guard, dedup,
    geography nulling, the §4b mask."""
    raw, release = gv.read_geographic_variation(manifest, BRONZE_DIR)
    maps = service_column_maps(release.headers)
    manifest.add_note(
        "source_columns_not_in_gold", check_source_columns(release.headers, maps)
    )
    keyed = gv.add_keys(raw, manifest, keep_age_brackets=KEEP_AGE_BRACKETS)
    ma = gv.medicare_advantage_facts(keyed)
    manifest.add_note("medicare_advantage_context", asdict(ma))

    long = gv.unpivot_services(keyed, [*KEY_COLUMNS[:-1], "detail_level"], maps)
    # The reshape names each block by its gold value; record the CMS column
    # prefix each came from (SERVICE_PREFIX_MAP) as the bronze side.
    prefixes = {v: k for k, v in SERVICE_PREFIX_MAP.items()}
    manifest.record_categorical(
        column=gv.SERVICE_COLUMN,
        map_dict=SERVICE_PREFIX_MAP,
        bronze_series=long[gv.SERVICE_COLUMN].replace_strict(prefixes),
        gold_series=long[gv.SERVICE_COLUMN],
    )
    typed, _ = cast_long(long, manifest)
    derived = add_derived(typed, manifest)
    check_co_suppression(derived)
    check_rates(derived, manifest)
    check_partition(derived, manifest)
    check_age_partition(derived, manifest)
    note_zero_user_standardized(derived, manifest)
    masked = _null_per_user_without_users(derived, manifest)

    combined = pl.concat(
        harmonize_columns(
            [masked.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["county_fips", gv.SERVICE_COLUMN],
    )
    # Tie-break: a no-op by construction (the helper asserts one source row
    # per year x place x age level); were a key repeated, keep the larger
    # beneficiary count.
    combined = deduplicate_by_levels(
        combined,
        gv.dedup_keys(KEEP_AGE_BRACKETS, [gv.SERVICE_COLUMN]),
        sort_col=OM,
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined, release, ma


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    combined, release, ma = build_gold(manifest)
    # Georgia minus its counties: manifest only (it is, in effect, CMS's
    # suppressed GA-UNKNOWN row, never printed in the contract).
    total_rows = pl.col(gv.SERVICE_COLUMN) == gv.SERVICE_ALL
    for col in (STD_AMT, ACTUAL_AMT):
        gv.note_state_vs_counties(combined, col, manifest, total_rows)
    om_gap = gv.note_state_vs_counties(combined, OM, manifest, total_rows)
    facts = spending_facts(combined)
    manifest.add_note("spending_facts", facts)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", gv.SERVICE_COLUMN])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(release, ma, facts, om_gap)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
