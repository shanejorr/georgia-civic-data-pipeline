"""Transform CMS Medicare Geographic Variation into medicare_service_utilization.

How much care Original Medicare (fee-for-service) beneficiaries in Georgia
and each of its 159 counties use, by service, per 1,000 beneficiaries a year,
2014-2024: hospital inpatient stays and days, outpatient visits, skilled
nursing, rehabilitation, long-term care hospital and hospice stays and days,
home health episodes and visits, physician evaluation and management visits,
procedures, tests, imaging, durable medical equipment, dialysis, FQHC and
rural health clinic visits, ambulance and Part B treatments. Catalog entry C4
of ``docs/health-data-sources.md``.

Bronze: the shared directory ``data/bronze/health/cms/geographic_variation/``
(this topic's ``topic-status.yaml`` ``bronze:`` field), read through
``src/etl/health/cms/_geographic_variation.py``, which the four C4 topics
share (reading and checking the two JSON files and the release metadata, the
keys and geography (``age_bracket`` kept), the GA-UNKNOWN drop, the service
vocabulary, ``*`` / ``NA`` casting, the Medicare Advantage facts and the
shared prose and quality checks). Release ``2014-2024 Original Medicare
Geographic Variation Public Use File.csv``.

Measure-family verdict (§2a; the shared structure doc's Measure-Family
Assessment, SPLIT REQUIRED, family 2 "use of each service type"): this topic
serves the **volume** of use, CMS's ``<SVC>_..._PER_1000_BENES`` columns (23
of them across 17 services; ``ER_VISITS_PER_1000_BENES`` belongs to the
``medicare_er_visits`` sibling), plus ``BENES_OM_CNT``, the per-1,000
figures' denominator (criterion 2). Stays and days of one service, and home
health episodes and visits, are same-event variants (criterion 4): two
counts of the same care. **The users columns (``BENES_<SVC>_CNT``, users;
``BENES_<SVC>_PCT``, share of beneficiaries using the service) are left out
as a second family:**

- The key-metric test: the share of beneficiaries using a service and the
  volume per 1,000 are both headline-worthy and neither is a component,
  subset or variant of the other (the structure doc itself left the choice
  open: "share of beneficiaries using the service, or events per 1,000").
  One counts people (prevalence of use), the other counts stays, visits and
  events (volume); the health domain already keeps a people measure apart
  from its event measure (OASIS's deduplicated people stay in bronze).
- The coverage test: users are one figure per service (17), volume one per
  service x unit (23); stays and days rows would repeat the same users
  figure, and a users share beside a stays-per-1,000 key metric would be
  invisible to the Data Explorer, MCP defaults and Data Talk.
- As its own topic the users share has a published numerator (users) and
  denominator (``BENES_OM_CNT``): a proportion key metric with both
  ``metric_component`` counts. Proposed sibling:
  ``health/cms/medicare_service_users`` (a judgment item).

Recorded on the manifest (``source_columns_not_in_gold``) with the other
families: payment (``medicare_spending_per_capita``), readmissions and ER
visits (their siblings), enrollment context (C3's ``medicare_enrollment``
serves the Medicare Advantage share), the Original Medicare beneficiary mix,
and the PQI preventable-admission rates (another family, published for
Georgia's state rows only; ``NA`` on every county row).

Shape: long, one row per year x place x ``age_bracket`` x ``service`` x
``volume_unit``.
``service`` is the shared C4 vocabulary (``gv.SERVICES``, the same values the
spending sibling uses, so the two join on it); ``volume_unit`` (stays, days,
visits, episodes, events) is the unit the figure counts, fixed by the service
(``VOLUME_COLUMNS``): five services publish stays and days, home health
episodes and visits, three services visits, eight events. Neither has a
total: a sum across services or units is meaningless (different units; one
visit can count under several services), so both are ``non_additive``.
``volume_unit`` -> ``service`` is a ``dependent_filters`` pair, so Data Talk
re-pins the unit to the one a chosen service publishes (and MCP explains an
empty result), and the enum order makes the default pins a published pair
(``inpatient`` x ``stays``). Every year has every service x unit for Georgia
(each of its three age rows) and all 159 counties: a suppressed figure is a
NULL on a kept row. 40,986 rows: 759 Georgia rows and 40,227 county rows.

Key metric (§4c): ``volume_per_1000_beneficiaries`` (``rate_per_population``,
the per-N factor in the name), CMS's published rate, never recomputed. This
run checks on every published cell that rate x ``BENES_OM_CNT`` / 1,000 is a
whole number within the rate's 4-decimal precision (so the denominator really
is the Original Medicare count) and stops otherwise. **Denominator only:**
CMS publishes the denominator (``num_om_beneficiaries``, tagged
``metric_component: denominator``) but no numerator count, and none is
derived. MCP ``aggregate(weighted_rate)`` and Data Talk's Poisson analysis
need both components (and ignore a rate's per-N factor), so with the
denominator alone ``weighted_rate`` refuses and Data Talk's analysis stays
WLS, weighting each place's published rate by its beneficiaries (the same
precedent as the DPH immunization cohort counts). ``usage`` gives the pooled
formula, SUM(rate x num_om_beneficiaries) / SUM(num_om_beneficiaries). No
``pooled_rates`` (no published numerator).

Conventions (``src/etl/health/CLAUDE.md``): key columns ``year``,
``county_fips``, ``tract_geoid`` (always NULL); state rows (``county_fips``
NULL) and county rows, written to ``states.parquet`` / ``counties.parquet``.
``year`` is the calendar year of service; 2014 is after the 2000 floor.
GA-UNKNOWN 13000 (fully suppressed) is dropped.

Age brackets (Shane's decision 9, 2026-10-29: one rule across the four C4
topics): Georgia's under-65 and 65-and-over rows are kept as ``age_bracket``
(``all``, ``under_65``, ``65_plus``), state rows only, as in
``medicare_spending_per_capita``, ``medicare_readmissions`` and
``medicare_er_visits``; county rows are ``all`` (CMS has no county age
split). The brackets partition 'all': beneficiaries exactly, and each
service x unit's implied volume (rate x beneficiaries / 1,000, rounded to
the whole count CMS divided) exactly; the 'all' rate lies between the
bracket rates (:func:`check_age_partition` and a contract quality check).
CMS publishes every figure on the three Georgia rows. ``age_bracket`` has
its ``all`` total, so it is not ``non_additive``.
Suppression is inherited: CMS's ``*`` (fewer than 11 users of the service:
every figure of the service is suppressed together) is NULL, never filled in;
``NA`` (not produced) would be NULL too and never occurs in these columns.
A 0 is real: CMS publishes 0 users and suppresses only 1-10 (checked: every
0 rate has 0 users).

Dedup tie-break: a documented no-op. The helper asserts (YEAR, BENE_GEO_CD,
BENE_AGE_LVL) unique and each year's rows complete, and each service x unit
comes from exactly one source column (one row per place x year x age
bracket x service x unit); ``sort_col`` is the key metric (a
published rate would beat a NULL) were a key ever repeated.

Trend caveats in ``limitations`` (after Data Talk's 500-character cut, which
keeps the denominator, Medicare Advantage and never-add-across-units
sentences; checked each run): home health episodes change meaning in 2020
(PDGM, above), and Georgia's outpatient dialysis visits per 1,000 roughly
halve after 2020 while visits per dialysis user hold steady, which fits
people with end-stage renal disease being allowed into Medicare Advantage
from 2021 (21st Century Cures Act; likely, not confirmed by CMS).
``dialysis_facts`` reads the figures from the data and stops the run if the
wording ("roughly halved", "held steady") no longer fits.

§4b masks: none. Every value is a number or a marker (anything else stops the
run), no rate is negative, and the extremes are conceivable and kept (Miller
County 2024: 6,000 FQHC/RHC visits per 1,000, 312 users among 559
beneficiaries; outpatient dialysis up to 7,520 visits per 1,000 in a county
where few beneficiaries are on dialysis, since the rate is over all
beneficiaries).

Quality checks authored (§15b): days at least stays for each stay service;
a service's units suppressed together; every row a published service x unit
pair; every year has all 23 pairs, each with Georgia's three age rows and
159 counties; Georgia's rows never suppressed; Georgia's age brackets add up
to 'all'; ``num_om_beneficiaries`` never NULL, at least 11 and the same on
every row of a place, year and age bracket; plus the helper's shared checks
(years within the release, no tract rows, every county every year,
Georgia's three age rows every year, brackets state-only). Cross-checks
that need the users columns run in the transform only (users at most the
stays/visits/episodes/events count; noted, a breach warns).

Usage:
    uv run python -m src.etl.health.cms.medicare_service_utilization.transform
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

TOPIC = "medicare_service_utilization"
BRONZE_DIR = gv.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/medicare_service_utilization")
# Georgia's <65 / >=65 rows are served as age_bracket (state rows only; county
# rows are 'all'), as in the other three C4 topics (decision 9, 2026-10-29).
KEEP_AGE_BRACKETS = True
AGE = gv.AGE_COLUMN

SERVICE = gv.SERVICE_COLUMN
UNIT = "volume_unit"
KEY_METRIC = "volume_per_1000_beneficiaries"
DENOMINATOR = gv.NUM_OM_BENEFICIARIES

# =============================================================================
# 2. Source column map
# =============================================================================

STAYS, DAYS, VISITS, EPISODES, EVENTS = "stays", "days", "visits", "episodes", "events"
# Enum order: 'stays' first so the default pins (first values) are a
# published pair with the first service, inpatient; 'visits' before
# 'episodes' so a home health ask re-pins to visits (Data Talk takes a
# two-unit service's first unit in enum order): home health episodes break
# in 2020 (60-day episodes became 30-day periods, PDGM; UNIT_DEFINITIONS),
# visits are the continuous series. No other service has both units.
VOLUME_UNITS = [STAYS, DAYS, VISITS, EPISODES, EVENTS]
# Medicare's Patient-Driven Groupings Model: from January 2020 a home health
# "episode" is a 30-day period of care, before it a 60-day episode.
PDGM_YEAR = 2020
# From January 2021 people with end-stage renal disease may join Medicare
# Advantage (21st Century Cures Act). The limitations sentence on dialysis
# holds while Georgia's dialysis visits per 1,000 in the last year are this
# share of the year before ("roughly halved") and visits per dialysis user
# stay within this band ("held steady"); outside either, the run stops.
ESRD_MA_YEAR = 2021
DIALYSIS_RATE_RATIO = (0.35, 0.65)
DIALYSIS_PER_USER_RATIO = (0.85, 1.15)

# CMS service prefix -> {volume unit: regular source column name}, in CMS's
# column order. gv.source_column maps CMS's one irregular name
# (PRCDRS_EVNTS_... -> PRCDR_EVNTS_PER_1000_BENES) and checks every column
# exists. Units per the methods paper ("Utilization Measures").
VOLUME_COLUMNS: dict[str, dict[str, str]] = {
    "IP": {STAYS: "IP_CVRD_STAYS_PER_1000_BENES", DAYS: "IP_CVRD_DAYS_PER_1000_BENES"},
    "OP": {VISITS: "OP_VISITS_PER_1000_BENES"},
    "ASC": {EVENTS: "ASC_EVNTS_PER_1000_BENES"},
    "SNF": {
        STAYS: "SNF_CVRD_STAYS_PER_1000_BENES",
        DAYS: "SNF_CVRD_DAYS_PER_1000_BENES",
    },
    "IRF": {
        STAYS: "IRF_CVRD_STAYS_PER_1000_BENES",
        DAYS: "IRF_CVRD_DAYS_PER_1000_BENES",
    },
    "LTCH": {
        STAYS: "LTCH_CVRD_STAYS_PER_1000_BENES",
        DAYS: "LTCH_CVRD_DAYS_PER_1000_BENES",
    },
    "HH": {EPISODES: "HH_EPISODES_PER_1000_BENES", VISITS: "HH_VISITS_PER_1000_BENES"},
    "HOSPC": {
        STAYS: "HOSPC_CVRD_STAYS_PER_1000_BENES",
        DAYS: "HOSPC_CVRD_DAYS_PER_1000_BENES",
    },
    "EM": {EVENTS: "EM_EVNTS_PER_1000_BENES"},
    "PRCDRS": {EVENTS: "PRCDRS_EVNTS_PER_1000_BENES"},
    "TESTS": {EVENTS: "TESTS_EVNTS_PER_1000_BENES"},
    "IMGNG": {EVENTS: "IMGNG_EVNTS_PER_1000_BENES"},
    "DME": {EVENTS: "DME_EVNTS_PER_1000_BENES"},
    "OP_DLYS": {VISITS: "OP_DLYS_VISITS_PER_1000_BENES"},
    "FQHC_RHC": {VISITS: "FQHC_RHC_VISITS_PER_1000_BENES"},
    "AMBLNC": {EVENTS: "AMBLNC_EVNTS_PER_1000_BENES"},
    "TRTMNTS": {EVENTS: "TRTMNTS_EVNTS_PER_1000_BENES"},
}
STAY_SERVICES = [p for p, units in VOLUME_COLUMNS.items() if DAYS in units]

# What each unit counts (methods paper, "Utilization Measures").
UNIT_DEFINITIONS = {
    STAYS: (
        "covered stays: continuous, uninterrupted periods of care in one "
        "setting (Part A)"
    ),
    DAYS: "Medicare-covered days of care in those stays (Part A)",
    VISITS: (
        "visits (hospital outpatient department, home health, outpatient "
        "dialysis facility and FQHC/RHC visits)"
    ),
    EPISODES: (
        "home health episodes (periods of care): 60-day episodes through "
        f"{PDGM_YEAR - 1}, 30-day periods from {PDGM_YEAR} (Medicare's "
        "Patient-Driven Groupings Model), so episodes before and after "
        f"{PDGM_YEAR} are not comparable (about 1.6 times as many from "
        f"{PDGM_YEAR} for the same care); use visits for home health trends"
    ),
    EVENTS: (
        "events: each type of Part B service (an RBCS subcategory) a "
        "beneficiary received on one claim on one day"
    ),
}

# Every other source column, by family (the shared structure doc's
# Measure-Family Assessment). Classified by rule so a new or renamed CMS
# column that fits no rule stops the run instead of staying silently in
# bronze. Checked in order; the first match wins.
_ENROLLMENT = {
    "BENES_TOTAL_CNT",
    "BENES_WTH_PTAPTB_CNT",
    gv.OM_BENEFICIARIES_SOURCE,
    "BENES_MA_CNT",
    "MA_PRTCPTN_RATE",
}
FAMILY_RULES: list[tuple[str, re.Pattern]] = [
    ("er_visits_medicare_er_visits", re.compile(r".*ER_VISITS.*")),
    ("readmissions_medicare_readmissions", re.compile(r"ACUTE_HOSP_READMSN_.*")),
    ("original_medicare_beneficiary_mix", re.compile(r"BENE_(AVG_AGE|.+_PCT)")),
    ("payment_medicare_spending_per_capita", re.compile(r".*_MDCR_.*|TOT_PBPMT_.*")),
    ("service_users_second_family", re.compile(r"BENES_.+_(CNT|PCT)")),
    (
        "pqi_preventable_admissions_separate_family_state_rows_only",
        re.compile(r"PQI.*"),
    ),
]

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_COLUMNS = gv.key_columns(KEEP_AGE_BRACKETS)
METRIC_COLUMNS = [KEY_METRIC, DENOMINATOR]
STANDARD_COLUMNS = [*KEY_COLUMNS, SERVICE, UNIT, *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES: dict[str, pl.DataType] = {
    **gv.key_types(KEEP_AGE_BRACKETS),
    SERVICE: pl.Utf8,
    UNIT: pl.Utf8,
    KEY_METRIC: pl.Float64,
    DENOMINATOR: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = [*KEY_COLUMNS, SERVICE, UNIT]

# rate x beneficiaries / 1,000 must be a whole number up to the rate's
# 4-decimal precision: a rate off by under 0.0001 moves the implied count by
# under 0.0001 x beneficiaries / 1,000 (largest seen: 0.084 on Georgia's 2014
# SNF days, 948,452 beneficiaries; CMS's last digit is not always rounded half
# up), plus slack.
COUNT_TOLERANCE_BASE = 0.01
COUNT_TOLERANCE_PER_1000_BENES = 0.0001
# The 'all' rate lies between the two bracket rates up to their rounding.
AGE_RATE_TOLERANCE = 0.0001
# Data Talk's narrator keeps limitations up to the last full stop before this
# character (src/datatalk/answerer._truncate_at_sentence): the first
# LEAD_SENTENCES (the per-1,000 Original Medicare denominator, the Medicare
# Advantage share, never add across services or units) must end before it.
DATATALK_LIMITATIONS_CUT = 500
LEAD_SENTENCES = 3

# =============================================================================
# 4. Source columns and reshaping
# =============================================================================


def _service(prefix: str) -> gv.Service:
    return gv.SERVICES_BY_PREFIX[prefix]


def volume_sources(headers: list[str]) -> dict[tuple[str, str], str]:
    """``(service value, unit) -> CMS column``; rename coverage (§4.1).

    The services must be exactly the helper's 17 (in its order), and the
    columns exactly the release's ``*_PER_1000_BENES`` columns other than ER
    visits (a sibling's): an unmatched source column would silently stay in
    bronze, a missing one would NULL a gold row.
    """
    if list(VOLUME_COLUMNS) != [s.prefix for s in gv.SERVICES]:
        raise ValueError("VOLUME_COLUMNS services differ from the shared SERVICES list")
    sources = {
        (_service(prefix).value, unit): gv.source_column(name, headers)
        for prefix, units in VOLUME_COLUMNS.items()
        for unit, name in units.items()
    }
    published = {
        c for c in headers if c.endswith("_PER_1000_BENES") and "ER_VISITS" not in c
    }
    if set(sources.values()) != published or len(sources) != len(published):
        raise ValueError(
            "per-1,000 columns not matched: unmatched "
            f"{sorted(published - set(sources.values()))}, missing "
            f"{sorted(set(sources.values()) - published)}"
        )
    return sources


def source_columns_not_in_gold(
    headers: list[str], used: set[str]
) -> dict[str, list[str]]:
    """Every release column not read here, by family; an unknown one stops the run."""
    out: dict[str, list[str]] = {}
    unknown = []
    for col in headers:
        if col in gv.ID_COLUMNS or col in used:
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


def to_long(
    wide: pl.DataFrame,
    sources: dict[tuple[str, str], str],
    manifest: TransformManifest,
) -> pl.DataFrame:
    """Wide -> one row per place x year x service x unit (values still Utf8).

    One :func:`gv.unpivot_services` call per unit over the services that
    publish it, so a service never gets a row in a unit it does not have.
    Records ``service`` and ``volume_unit`` as categoricals keyed by the
    source column each row came from.
    """
    keys = [*KEY_COLUMNS, "detail_level", DENOMINATOR]
    frames = []
    for unit in VOLUME_UNITS:
        maps = {
            svc: {KEY_METRIC: src} for (svc, u), src in sources.items() if u == unit
        }
        frames.append(
            gv.unpivot_services(wide, keys, maps).with_columns(pl.lit(unit).alias(UNIT))
        )
    long = pl.concat(frames)
    source_of = {f"{svc}|{unit}": src for (svc, unit), src in sources.items()}
    long = long.with_columns(
        (pl.col(SERVICE) + "|" + pl.col(UNIT))
        .replace_strict(source_of, return_dtype=pl.Utf8)
        .alias("_source")
    )
    manifest.record_categorical(
        column=SERVICE,
        map_dict={src: svc for (svc, _), src in sources.items()},
        bronze_series=long["_source"],
        gold_series=long[SERVICE],
    )
    manifest.record_categorical(
        column=UNIT,
        map_dict={src: unit for (_, unit), src in sources.items()},
        bronze_series=long["_source"],
        gold_series=long[UNIT],
    )
    expected = wide.height * len(sources)
    if long.height != expected:
        raise ValueError(f"unpivot made {long.height} rows, expected {expected}")
    return long


# =============================================================================
# 5. Cross-checks (hard failures unless noted)
# =============================================================================


def _implied_count() -> pl.Expr:
    """CMS's unpublished numerator: rate x beneficiaries / 1,000."""
    return pl.col(KEY_METRIC) * pl.col(DENOMINATOR) / 1000.0


def check_denominator(long: pl.DataFrame, manifest: TransformManifest) -> None:
    """Every published rate x num_om_beneficiaries / 1,000 is a whole number.

    CMS computes each rate as a count of stays/days/visits/episodes/events
    over BENES_OM_CNT x 1,000 and publishes 4 decimals, so the implied
    count is within that precision of an integer. A larger gap would mean the
    rate has another denominator than the one served beside it (and the
    prose would be wrong): stop.
    """
    cells = long.filter(pl.col(KEY_METRIC).is_not_null()).with_columns(
        (_implied_count() - _implied_count().round(0)).abs().alias("_frac"),
        (
            COUNT_TOLERANCE_BASE
            + COUNT_TOLERANCE_PER_1000_BENES * pl.col(DENOMINATOR) / 1000.0
        ).alias("_tol"),
    )
    over = cells.filter(pl.col("_frac") > pl.col("_tol"))
    manifest.add_note(
        "per_1000_denominator_check",
        {
            "check": (
                "rate x num_om_beneficiaries / 1000 is a whole number "
                "within the rate's 4-decimal precision"
            ),
            "cells_checked": cells.height,
            "max_distance_from_whole_number": round(float(cells["_frac"].max()), 6),
            "cells_over_tolerance": over.height,
        },
    )
    if over.height:
        raise ValueError(
            f"{over.height} rates are not whole counts per BENES_OM_CNT: "
            f"{over.select(*NATURAL_KEYS, KEY_METRIC, DENOMINATOR).head(5)}"
        )


def check_users(
    long: pl.DataFrame, keyed: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Noted, not a hard check: each user had at least one stay, episode,
    visit or event, so the implied count is at least the published users
    (days excluded); where the rate is 0 the users count is 0 (a real 0).

    The users columns are another family and not served; a breach warns.
    """
    users_src = {s.value: s.users_column for s in gv.SERVICES}
    users = pl.concat(
        [
            keyed.select(
                *KEY_COLUMNS,
                pl.lit(svc).alias(SERVICE),
                pl.when(pl.col(col).is_in([gv.SUPPRESSED, gv.NOT_PRODUCED]))
                .then(None)
                .otherwise(pl.col(col))
                .cast(pl.Int64, strict=True)
                .alias("_users"),
            )
            for svc, col in users_src.items()
        ]
    )
    joined = long.filter(pl.col(UNIT) != DAYS).join(
        users, on=[*KEY_COLUMNS, SERVICE], how="left", nulls_equal=True
    )
    if joined.height != long.filter(pl.col(UNIT) != DAYS).height:
        raise ValueError("users join changed the row count")
    both = joined.filter(
        pl.col(KEY_METRIC).is_not_null() & pl.col("_users").is_not_null()
    )
    below = both.filter(_implied_count().round(0) < pl.col("_users"))
    zero = both.filter(pl.col(KEY_METRIC) == 0)
    suppressed_mismatch = joined.filter(
        pl.col(KEY_METRIC).is_null() != pl.col("_users").is_null()
    )
    manifest.add_note(
        "users_cross_check",
        {
            "cells_compared": both.height,
            "implied_count_below_users": below.height,
            "zero_rate_cells": zero.height,
            "zero_rate_cells_with_users_above_0": int((zero["_users"] > 0).sum()),
            "rate_and_users_suppressed_differently": suppressed_mismatch.height,
        },
    )
    if below.height or (zero["_users"] > 0).any() or suppressed_mismatch.height:
        logger.warning(
            "users cross-check: %s cells below users, %s zero rates with users, "
            "%s suppression mismatches",
            below.height,
            int((zero["_users"] > 0).sum()),
            suppressed_mismatch.height,
        )


def _pivot_units(long: pl.DataFrame) -> pl.DataFrame:
    """One row per year x place x service with each unit as a column."""
    return long.group_by(*KEY_COLUMNS, SERVICE).agg(
        *[
            pl.col(KEY_METRIC).filter(pl.col(UNIT) == u).first().alias(u)
            for u in VOLUME_UNITS
        ],
        pl.len().alias("_rows"),
        pl.col(KEY_METRIC).count().alias("_published"),
    )


def check_units(long: pl.DataFrame, manifest: TransformManifest) -> None:
    """Days >= stays for every stay service; a service's units are
    suppressed together (CMS suppresses a service on its users count)."""
    wide = _pivot_units(long)
    stay_values = [_service(p).value for p in STAY_SERVICES]
    fewer_days = wide.filter(
        pl.col(SERVICE).is_in(stay_values)
        & pl.col(STAYS).is_not_null()
        & pl.col(DAYS).is_not_null()
        & (pl.col(DAYS) < pl.col(STAYS))
    )
    split = wide.filter(
        (pl.col("_published") != 0) & (pl.col("_published") != pl.col("_rows"))
    )
    manifest.add_note(
        "unit_consistency",
        {
            "days_below_stays": fewer_days.height,
            "services_with_units_suppressed_apart": split.height,
            "min_days_per_stay": round(
                float(
                    wide.filter(pl.col(SERVICE).is_in(stay_values))
                    .select((pl.col(DAYS) / pl.col(STAYS)).min())
                    .item()
                ),
                4,
            ),
        },
    )
    if fewer_days.height or split.height:
        raise ValueError(
            f"{fewer_days.height} rows with fewer days than stays, {split.height} "
            "services with one unit suppressed and another published"
        )


def check_age_partition(long: pl.DataFrame, manifest: TransformManifest) -> None:
    """Georgia's under-65 + 65-and-over = all (decision 9): beneficiaries
    exactly, and each service x unit's implied volume (rate x beneficiaries
    / 1,000, rounded to the whole count CMS divided; :func:`check_denominator`
    holds it within the rate's precision of one) exactly; the 'all' rate lies
    between the two bracket rates (it pools them). Every Georgia figure is
    published (the bracket rows too); a NULL or a miss stops the run."""
    all_, under, over = gv.AGE_VALUES
    state = long.filter(pl.col("detail_level") == "state").with_columns(
        _implied_count().round(0).alias("_n")
    )
    if state[KEY_METRIC].null_count():
        raise ValueError("a Georgia row is suppressed: re-check the age partition")
    wide = state.group_by("year", SERVICE, UNIT).agg(
        *[
            pl.col(c).filter(pl.col(AGE) == a).first().alias(f"{tag}|{a}")
            for c, tag in ((KEY_METRIC, "r"), ("_n", "n"), (DENOMINATOR, "b"))
            for a in gv.AGE_VALUES
        ]
    )
    count_off = wide.filter(
        (pl.col(f"n|{all_}") != pl.col(f"n|{under}") + pl.col(f"n|{over}"))
        | (pl.col(f"b|{all_}") != pl.col(f"b|{under}") + pl.col(f"b|{over}"))
    )
    lo = pl.min_horizontal(f"r|{under}", f"r|{over}")
    hi = pl.max_horizontal(f"r|{under}", f"r|{over}")
    rate_off = wide.filter(
        (pl.col(f"r|{all_}") < lo - AGE_RATE_TOLERANCE)
        | (pl.col(f"r|{all_}") > hi + AGE_RATE_TOLERANCE)
    )
    expected = long["year"].n_unique() * len(_pairs())
    manifest.add_note(
        "age_bracket_partition",
        {
            "year_service_units": wide.height,
            "not_adding_up": count_off.height,
            "all_rate_outside_brackets": rate_off.height,
        },
    )
    if count_off.height or rate_off.height or wide.height != expected:
        raise ValueError(
            f"age brackets do not partition 'all': {count_off.head(5)}, "
            f"rates {rate_off.head(5)}"
        )


# =============================================================================
# 6. Facts for the prose (data-derived)
# =============================================================================


def state_facts(df: pl.DataFrame) -> dict:
    """Georgia's inpatient stays per 1,000 (all ages), first and last year."""
    state = df.filter(
        pl.col("county_fips").is_null()
        & (pl.col(AGE) == gv.AGE_ALL)
        & (pl.col(SERVICE) == _service("IP").value)
        & (pl.col(UNIT) == STAYS)
    ).sort("year")
    first, last = state.row(0, named=True), state.row(-1, named=True)
    return {
        "first_year": int(first["year"]),
        "first_ip_stays": float(first[KEY_METRIC]),
        "last_year": int(last["year"]),
        "last_ip_stays": float(last[KEY_METRIC]),
        "last_om_beneficiaries": int(last[DENOMINATOR]),
    }


def home_health_pdgm_facts(df: pl.DataFrame) -> dict:
    """Georgia's home health visits per episode by year (noted, not a check).

    The PDGM break: 60-day episodes through 2019, 30-day periods from 2020,
    so visits per episode about halve in 2020 (16.31 -> 8.85 in this
    release). Noted so a release that restates it is visible on the manifest.
    """
    hh = df.filter(
        pl.col("county_fips").is_null()
        & (pl.col(AGE) == gv.AGE_ALL)
        & (pl.col(SERVICE) == _service("HH").value)
    )
    wide = (
        hh.group_by("year")
        .agg(
            pl.col(KEY_METRIC).filter(pl.col(UNIT) == VISITS).first().alias("v"),
            pl.col(KEY_METRIC).filter(pl.col(UNIT) == EPISODES).first().alias("e"),
        )
        .sort("year")
    )
    return {
        "pdgm_year": PDGM_YEAR,
        "state_visits_per_episode": {
            str(r["year"]): round(r["v"] / r["e"], 2)
            for r in wide.iter_rows(named=True)
            if r["v"] is not None and r["e"]
        },
    }


def dialysis_facts(df: pl.DataFrame, keyed: pl.DataFrame) -> dict:
    """Georgia's outpatient dialysis visits per 1,000 and per dialysis user
    (all ages), the year before Medicare Advantage opened to ESRD patients and the last
    year, for the limitations sentence.

    Visits per user = rate x num_om_beneficiaries / 1,000 / CMS's dialysis
    users (BENES_OP_DLYS_CNT, Georgia's row: published every year). Stops
    the run if the wording no longer fits (DIALYSIS_RATE_RATIO,
    DIALYSIS_PER_USER_RATIO).
    """
    svc = _service("OP_DLYS")
    years = [ESRD_MA_YEAR - 1, int(df["year"].max())]
    rates = df.filter(
        pl.col("county_fips").is_null()
        & (pl.col(AGE) == gv.AGE_ALL)
        & (pl.col(SERVICE) == svc.value)
        & (pl.col(UNIT) == VISITS)
        & pl.col("year").is_in(years)
    ).select("year", KEY_METRIC, DENOMINATOR)
    users = keyed.filter(
        (pl.col("detail_level") == "state")
        & (pl.col(AGE) == gv.AGE_ALL)
        & pl.col("year").is_in(years)
    ).select("year", pl.col(svc.users_column).cast(pl.Int64, strict=True).alias("u"))
    rows = {
        int(r["year"]): r
        for r in rates.join(users, on="year", how="inner").iter_rows(named=True)
    }
    if sorted(rows) != years or any(r[KEY_METRIC] is None for r in rows.values()):
        raise ValueError(f"Georgia's dialysis rows for {years} are not all published")
    base, last = (rows[y] for y in years)

    def per_user(r: dict) -> float:
        return r[KEY_METRIC] * r[DENOMINATOR] / 1000.0 / r["u"]

    facts = {
        "base_year": years[0],
        "last_year": years[1],
        "base_rate": float(base[KEY_METRIC]),
        "last_rate": float(last[KEY_METRIC]),
        "base_visits_per_user": round(per_user(base), 1),
        "last_visits_per_user": round(per_user(last), 1),
    }
    facts["rate_ratio"] = round(facts["last_rate"] / facts["base_rate"], 4)
    facts["per_user_ratio"] = round(per_user(last) / per_user(base), 4)
    lo, hi = DIALYSIS_RATE_RATIO
    plo, phi = DIALYSIS_PER_USER_RATIO
    if not (lo <= facts["rate_ratio"] <= hi and plo <= facts["per_user_ratio"] <= phi):
        raise ValueError(
            f"dialysis facts {facts} no longer fit the limitations sentence "
            "('roughly halved', 'held steady'): re-check the prose"
        )
    return facts


def suppression_facts(counts: pl.DataFrame) -> dict:
    """Totals of ``*`` / ``NA`` on served rows, and the services most hit."""
    by_service = (
        counts.group_by(SERVICE)
        .agg(pl.col("suppressed").sum(), pl.col("not_produced").sum())
        .sort("suppressed", descending=True)
    )
    state = counts.filter(pl.col("detail_level") == "state")
    return {
        "suppressed": int(counts["suppressed"].sum()),
        "not_produced": int(counts["not_produced"].sum()),
        "state_suppressed": int(state["suppressed"].sum()),
        "top": [
            (str(r[SERVICE]), int(r["suppressed"]))
            for r in by_service.head(3).iter_rows(named=True)
        ],
    }


# =============================================================================
# 7. Contract
# =============================================================================


def _fmt(x: float) -> str:
    return f"{x:,.0f}"


def _pct(x: float) -> str:
    """0.5958 -> '60%%' (the contract prose escapes a literal %)."""
    return f"{round(x * 100):.0f}%%"


def _units_of(prefix: str) -> str:
    return " and ".join(VOLUME_COLUMNS[prefix])


def _service_list() -> str:
    """ "'inpatient' (stays and days) = hospital inpatient stays: .... ..."."""
    return " ".join(
        f"'{s.value}' ({_units_of(s.prefix)}) = {s.definition}." for s in gv.SERVICES
    )


def _pairs() -> list[str]:
    return [
        f"{_service(p).value}:{u}" for p, units in VOLUME_COLUMNS.items() for u in units
    ]


def _units_by_service_sentence() -> str:
    groups: dict[str, list[str]] = {}
    for prefix, units in VOLUME_COLUMNS.items():
        groups.setdefault(" and ".join(units), []).append(_service(prefix).value)
    return "; ".join(f"{u} for {', '.join(svcs)}" for u, svcs in groups.items())


def build_limitations(
    release: gv.Release,
    ma: gv.MedicareAdvantageFacts,
    om_gap: dict,
    supp: dict,
    dialysis: dict,
) -> str:
    # Data Talk keeps only the sentences ending before character 500: the
    # denominator, the Medicare Advantage caveat and the unit warning first
    # (LEAD_SENTENCES, checked below).
    parts = [
        "Rates are per 1,000 Original Medicare (fee-for-service) beneficiaries "
        "with Part A and B in every month they were entitled "
        "(num_om_beneficiaries), not per 1,000 Medicare enrollees.",
        gv.ma_share_sentence(ma),
        "Each service counts in its own unit (volume_unit), so never add "
        "figures across services or units.",
        gv.ORIGINAL_MEDICARE_SENTENCE,
        f"Units: {_units_by_service_sentence()}. Stays and days of one "
        "service (and home health episodes and visits) are two measures of "
        "the same care; one visit can also count under several services "
        "(the facility's outpatient visit and the doctor's E&M, procedure or "
        "imaging events).",
        f"Home health episodes are 60-day episodes through {PDGM_YEAR - 1} "
        f"and 30-day periods from {PDGM_YEAR} (Medicare's Patient-Driven "
        f"Groupings Model), so episodes per 1,000 jump about 60% in "
        f"{PDGM_YEAR} with no change in use: for home health trends across "
        f"{PDGM_YEAR}, use visits.",
        _dialysis_sentence(dialysis),
        "Rates are CMS's published figures (4 decimals), counted over every "
        "beneficiary, not only users, so a service few people use (dialysis, "
        "long-term care hospitals) can have a high rate in a county with a "
        "few heavy users.",
        gv.SUPPRESSION_SENTENCE
        + f" CMS suppresses all of a service's figures when fewer than "
        f"{gv.MIN_CELL} beneficiaries in the place used it: {_fmt(supp['suppressed'])} "
        "county cells here, mostly "
        + ", ".join(svc for svc, _ in supp["top"])
        + "; Georgia's row is never suppressed. A 0 is real (no user).",
        gv.UNKNOWN_COUNTY_SENTENCE,
        gv.state_row_sentence(om_gap),
        gv.AGE_BRACKET_SENTENCE
        + " The two brackets add up to 'all': beneficiaries, and each "
        "service's stays, days, visits, episodes or events (rate x "
        "beneficiaries / 1,000).",
        "CMS also publishes how many beneficiaries used each service and "
        "their share; those count people, not volume, and are not in this "
        "table.",
        gv.release_sentence(release),
        "tract_geoid is always NULL.",
    ]
    text = " ".join(p for p in parts if p)
    # Data Talk's cut: the last "." before the character limit. It must keep
    # the whole lead and fall at a sentence end, not a decimal point.
    lead = " ".join(parts[:LEAD_SENTENCES]).replace("%%", "%")
    served = text.replace("%%", "%")
    dot = served[:DATATALK_LIMITATIONS_CUT].rfind(".")
    if (
        len(lead) >= DATATALK_LIMITATIONS_CUT
        or dot + 1 < len(lead)
        or served[dot + 1 : dot + 2] not in ("", " ")
    ):
        raise ValueError(
            f"limitations lead is {len(lead)} characters, or Data Talk's cut "
            f"before character {DATATALK_LIMITATIONS_CUT} falls mid-sentence: "
            "shorten the lead"
        )
    return text


def _dialysis_sentence(d: dict) -> str:
    """The dialysis trend caveat, from :func:`dialysis_facts`."""
    return (
        "Georgia's outpatient dialysis visits per 1,000 Original Medicare "
        f"beneficiaries roughly halved after {d['base_year']} "
        f"({_fmt(d['base_rate'])} in {d['base_year']}, {_fmt(d['last_rate'])} "
        f"in {d['last_year']}) while visits per dialysis user held steady "
        f"({_fmt(d['base_visits_per_user'])} and "
        f"{_fmt(d['last_visits_per_user'])} a year): that fits people on "
        "dialysis being allowed to join Medicare Advantage from "
        f"{ESRD_MA_YEAR} (likely, not confirmed by CMS), so it reflects who "
        "stays in Original Medicare, not less dialysis per patient."
    )


def build_usage() -> str:
    return (
        "Star-schema fact table at state and county grain: state rows have "
        "county_fips NULL, county rows join the counties dimension on "
        "county_fips; tract_geoid is always NULL. Pin age_bracket = 'all' to "
        "compare places (county rows are 'all' only; 'under_65' and "
        "'65_plus' are Georgia's own rows, and they add up to 'all'). Pick "
        "one service and one volume_unit: each service publishes only its own unit(s) "
        f"({_units_by_service_sentence()}). Compare places or years within "
        "one service and unit; for home health trends across "
        f"{PDGM_YEAR} use visits (an episode is a 60-day episode through "
        f"{PDGM_YEAR - 1} and a 30-day period from {PDGM_YEAR}). For several "
        "counties, pool as "
        f"SUM({KEY_METRIC} * {DENOMINATOR}) / SUM({DENOMINATOR}) within one "
        "year, service and volume_unit over the counties with a published "
        "rate (a beneficiary-weighted average; CMS's rate is uses / "
        "beneficiaries x 1,000), never a plain average of county rates; for "
        f"Georgia use the state row. {DENOMINATOR} repeats on every service "
        "row of a place, year and age bracket: never sum it across services "
        "or units. "
        "Read directly with DuckDB over Parquet."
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
            "county rows are 'all'. The brackets partition 'all': their "
            "beneficiaries and each service's volume (rate x beneficiaries / "
            "1,000) add up to it exactly, and its rate lies between theirs. "
            "Pin 'all' to compare places."
        ),
    }
    return cols


def build_columns(
    release: gv.Release, facts: dict, supp: dict, null_meaning_key: str
) -> list[dict]:
    return [
        *build_key_columns(release),
        {
            "name": SERVICE,
            "type": "string",
            "nullable": False,
            "validValues": [s.value for s in gv.SERVICES],
            "example": _service("IP").value,
            "short_description": "Type of Medicare-covered service.",
            "description": (
                "Service category (CMS's 17 utilization categories, the "
                "same values as the spending topic), with the volume "
                f"unit(s) it is counted in. {_service_list()} Each service "
                "has only its own unit(s) (volume_unit). No total: services "
                "never add up."
            ),
        },
        {
            "name": UNIT,
            "type": "string",
            "nullable": False,
            "validValues": VOLUME_UNITS,
            "example": STAYS,
            "short_description": (
                "What the figure counts: stays, days, visits, episodes or events."
            ),
            "description": (
                "The unit the service's use is counted in, fixed by the "
                "service: "
                + "; ".join(f"'{u}' = {UNIT_DEFINITIONS[u]}" for u in VOLUME_UNITS)
                + f". By service: {_units_by_service_sentence()}. No total: "
                "never add across units (stays and days are two measures of "
                "the same care)."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "label": "Use per 1,000 Original Medicare Beneficiaries",
            "example": round(facts["last_ip_stays"], 4),
            "null_meaning": null_meaning_key,
            "short_description": (
                "Stays, days, visits, episodes or events (volume_unit) per "
                "1,000 Original Medicare beneficiaries in the year."
            ),
            "description": (
                "How much of the service the place's Original Medicare "
                "(fee-for-service) beneficiaries used in the year, per 1,000 "
                "of them, counted in volume_unit: the number of stays, days, "
                "visits, episodes or events divided by num_om_beneficiaries, "
                "times 1,000 (CMS's <service>_..._PER_1000_BENES, as "
                "published, 4 decimals). Over every beneficiary, not only "
                "those who used the service. Not per 1,000 Medicare "
                "enrollees: Medicare Advantage members are not counted. "
                "Compare only within one service and volume_unit. A 0 is "
                "real (nobody used the service). For several counties, pool "
                f"as SUM({KEY_METRIC} * {DENOMINATOR}) / SUM({DENOMINATOR})."
            ),
        },
        gv.om_beneficiaries_column(
            metric_component="denominator",
            extra=(
                f"The denominator of {KEY_METRIC} (CMS publishes no numerator "
                "count). It belongs to the place, year and age bracket and "
                "repeats on every service and volume_unit row: never sum it "
                "across them."
            ),
        ),
    ]


def build_quality_checks(release: gv.Release) -> list[dict]:
    return [
        *_unit_quality_checks(),
        *_denominator_quality_checks(),
        *gv.shared_quality_checks(release, KEEP_AGE_BRACKETS),
    ]


def _unit_quality_checks() -> list[dict]:
    """Service x unit shape: days >= stays, joint suppression, pairs, rows."""
    stay_values = ", ".join(f"'{_service(p).value}'" for p in STAY_SERVICES)
    pairs = ", ".join(f"'{p}'" for p in _pairs())
    n_pairs = len(_pairs())
    return [
        {
            "name": "days_at_least_stays",
            "description": (
                "For each service counted in stays and days, days per 1,000 "
                "are at least stays per 1,000 (every covered stay has at "
                f"least one covered day): {stay_values}."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, county_fips, {AGE}, service,"
                f" MAX(CASE WHEN {UNIT} = '{STAYS}' THEN {KEY_METRIC} END) AS stays,"
                f" MAX(CASE WHEN {UNIT} = '{DAYS}' THEN {KEY_METRIC} END) AS days"
                f" FROM {{object}} WHERE service IN ({stay_values})"
                f" GROUP BY year, county_fips, {AGE}, service)"
                " WHERE stays IS NOT NULL AND days IS NOT NULL AND days < stays"
            ),
            "mustBe": 0,
        },
        {
            "name": "service_units_suppressed_together",
            "description": (
                "CMS suppresses every figure of a service when fewer than 11 "
                "beneficiaries used it, so a service's units (stays and "
                "days; home health episodes and visits) are published or "
                "NULL together."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, county_fips, {AGE}, service,"
                f" COUNT(*) AS n, COUNT({KEY_METRIC}) AS published"
                f" FROM {{object}} GROUP BY year, county_fips, {AGE}, service)"
                " WHERE published <> 0 AND published <> n"
            ),
            "mustBe": 0,
        },
        {
            "name": "service_unit_pairs_published_by_cms",
            "description": (
                "Each row is a service in one of its own units "
                f"({_units_by_service_sentence()})."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE service || ':' || {UNIT}"
                f" NOT IN ({pairs})"
            ),
            "mustBe": 0,
        },
        {
            "name": "every_year_has_every_service_unit",
            "description": (
                f"Each year has all {n_pairs} service x volume_unit pairs, each "
                f"with exactly {len(gv.AGE_VALUES)} Georgia rows (one per "
                "age_bracket) and one row per county "
                f"({gv.NUM_GEORGIA_COUNTIES}); a suppressed figure is a NULL "
                "on a kept row."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year,"
                f" COUNT(DISTINCT service || ':' || {UNIT}) AS pairs,"
                " COUNT(*) FILTER (WHERE county_fips IS NULL) AS states,"
                " COUNT(*) FILTER (WHERE county_fips IS NOT NULL) AS counties"
                " FROM {object} GROUP BY year)"
                f" WHERE pairs <> {n_pairs} OR states <> {n_pairs * len(gv.AGE_VALUES)}"
                f" OR counties <> {n_pairs * gv.NUM_GEORGIA_COUNTIES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_at_least_published_counties",
            "description": (
                "Georgia's all-ages implied volume (rate x num_om_beneficiaries "
                "/ 1,000) is never below the sum of its published counties' "
                "implied volumes (the counties are part of the state; "
                "GA-UNKNOWN and suppressed counties only add to it), per "
                "year, service and volume_unit, within 1 for CMS's rounding."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, service, "
                f"{UNIT}, {KEY_METRIC} * {DENOMINATOR} / 1000.0 AS implied"
                " FROM {object} WHERE county_fips IS NULL"
                f" AND {AGE} = '{gv.AGE_ALL}') s JOIN"
                f" (SELECT year, service, {UNIT},"
                f" SUM({KEY_METRIC} * {DENOMINATOR} / 1000.0) AS implied"
                " FROM {object} WHERE county_fips IS NOT NULL"
                f" GROUP BY year, service, {UNIT}) c"
                f" USING (year, service, {UNIT}) WHERE c.implied > s.implied + 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_rates_never_suppressed",
            "description": (
                "Georgia's rows are published for every service, unit and "
                "age bracket (statewide users are far above CMS's threshold "
                "of 11)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL"
                f" AND {KEY_METRIC} IS NULL"
            ),
            "mustBe": 0,
        },
        _age_partition_check(),
    ]


def _age_partition_check() -> dict:
    """Georgia's under-65 + 65-and-over = all: beneficiaries and the implied
    volume (rounded to the whole count) exactly; the 'all' rate between."""
    all_, under, over = gv.AGE_VALUES

    def pivot(expr: str, bracket: str) -> str:
        return f"MAX(CASE WHEN {AGE} = '{bracket}' THEN {expr} END)"

    implied = f"ROUND({KEY_METRIC} * {DENOMINATOR} / 1000.0)"
    parts = ", ".join(
        f"{pivot(expr, b)} AS {tag}_{i}"
        for expr, tag in ((implied, "n"), (DENOMINATOR, "b"), (KEY_METRIC, "r"))
        for i, b in enumerate((all_, under, over))
    )
    tol = AGE_RATE_TOLERANCE
    return {
        "name": "age_brackets_add_up_to_all",
        "description": (
            f"On Georgia's rows under_65 + 65_plus = all for {DENOMINATOR} and, "
            "per service and volume_unit, for the implied volume (rate x "
            f"{DENOMINATOR} / 1,000, rounded to the whole count), exactly; the "
            f"'all' rate lies between the two bracket rates (within {tol})."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, service, {UNIT}, {parts}"
            " FROM {object} WHERE county_fips IS NULL"
            f" GROUP BY year, service, {UNIT})"
            " WHERE n_0 <> n_1 + n_2 OR b_0 <> b_1 + b_2"
            f" OR r_0 < LEAST(r_1, r_2) - {tol} OR r_0 > GREATEST(r_1, r_2) + {tol}"
        ),
        "mustBe": 0,
    }


def _denominator_quality_checks() -> list[dict]:
    """num_om_beneficiaries: always published, at least 11, one per place-year."""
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
        {
            "name": f"{DENOMINATOR}_same_on_every_row_of_a_place",
            "description": (
                "The beneficiary count belongs to the place, year and age "
                "bracket: it is the same on every service x volume_unit row."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, county_fips, {AGE},"
                f" MIN({DENOMINATOR}) AS lo, MAX({DENOMINATOR}) AS hi"
                f" FROM {{object}} GROUP BY year, county_fips, {AGE}) WHERE lo <> hi"
            ),
            "mustBe": 0,
        },
    ]


NON_ADDITIVE = [
    {
        "column": SERVICE,
        "reason": (
            "Services are different kinds of care counted in different units "
            "(stays, days, visits, episodes, events), and one visit can count "
            "under several services (the hospital's outpatient visit and the "
            "doctor's E&M, procedure, test or imaging events). num_om_"
            "beneficiaries repeats on every service row. A sum across services "
            "is not a total of anything: compare services side by side."
        ),
    },
    {
        "column": UNIT,
        "reason": (
            "Units count different things: stays and days (or home health "
            "episodes and visits) are two measures of the same care, so "
            "adding them double counts it, and num_om_beneficiaries repeats on "
            "each unit's row. Use one unit at a time."
        ),
    },
]


def dependent_filters() -> list[dict]:
    return [
        {
            "primary": UNIT,
            "dependent": SERVICE,
            "note": (
                "Each service is published only in its own unit(s): "
                f"{_units_by_service_sentence()}. Set volume_unit to one the "
                "service has."
            ),
        }
    ]


def emit_contract(
    release: gv.Release,
    ma: gv.MedicareAdvantageFacts,
    facts: dict,
    om_gap: dict,
    supp: dict,
    dialysis: dict,
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    null_meaning = (
        "Suppressed by CMS ('*'): fewer than 11 of the place's Original "
        "Medicare beneficiaries used the service that year (CMS then "
        f"suppresses all of the service's figures): {_fmt(supp['suppressed'])} "
        "county cells in this release, mostly "
        + ", ".join(f"{svc} ({_fmt(n)})" for svc, n in supp["top"])
        + "; never Georgia's row. "
        + (
            "CMS's 'NA' (not produced) never occurs in this column."
            if supp["not_produced"] == 0
            else f"Or not produced by CMS ('NA'): {_fmt(supp['not_produced'])} cells."
        )
    )
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How much care Original Medicare (fee-for-service) beneficiaries "
            f"in Georgia and each of its {gv.NUM_GEORGIA_COUNTIES} counties "
            "use, by service, per 1,000 beneficiaries a year: hospital "
            "inpatient stays and days, hospital outpatient visits, skilled "
            "nursing, inpatient rehabilitation, long-term care hospital and "
            "hospice stays and days, home health episodes and visits, "
            "evaluation and management visits, procedures, tests, imaging, "
            "durable medical equipment, ambulance and treatment events, and "
            "outpatient dialysis and FQHC/rural health clinic visits. "
            "Statewide, inpatient hospital stays were "
            f"{facts['first_ip_stays']:.0f} per 1,000 in {facts['first_year']} "
            f"and {facts['last_ip_stays']:.0f} in {facts['last_year']}. "
            f"{release.first_year}-{release.last_year}, from CMS's Medicare "
            "Geographic Variation public use file. Medicare Advantage members "
            f"are not counted ({_pct(ma.state_ma_rate)} of Georgia's "
            f"beneficiaries with Part A and B in {ma.year})."
        ),
        title="Medicare Use of Services per 1,000 Beneficiaries (CMS)",
        summary=(
            "Hospital stays, visits, tests and other services per 1,000 "
            "Original Medicare beneficiaries in Georgia and its counties."
        ),
        columns=build_columns(release, facts, supp, null_meaning),
        source=gv.source_citation(release),
        source_url=gv.SOURCE_URL,
        update_frequency="annual",
        year_range=(release.first_year, release.last_year),
        limitations=build_limitations(release, ma, om_gap, supp, dialysis),
        usage=build_usage(),
        quality_checks=build_quality_checks(release),
        # CMS's '*' (and 'NA') are NULL; a 0 is a real count (CMS publishes
        # 0 users and suppresses only 1-10; checked against the users).
        suppressed_to_null=True,
        zero_is_real=True,
        non_additive=NON_ADDITIVE,
        dependent_filters=dependent_filters(),
        search_aliases={
            "en": [
                "medicare utilization",
                "medicare hospital stays",
                "doctor visits",
                "home health visits",
                "hospice use",
                "skilled nursing stays",
                "imaging and tests",
                "dialysis visits",
                "ambulance use",
                "medical care use",
            ],
            "es": [
                "uso de servicios medicare",
                "estadías en hospitales",
                "visitas al médico",
                "atención domiciliaria",
                "hospicio",
                "enfermería especializada",
                "imágenes y pruebas",
                "diálisis",
                "ambulancias",
                "cuidado médico",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def build_gold(manifest: TransformManifest):
    """Read, key, reshape, type and check; collision guard, dedup, nulling."""
    raw, release = gv.read_geographic_variation(manifest, BRONZE_DIR)
    sources = volume_sources(release.headers)
    used = {*sources.values(), gv.OM_BENEFICIARIES_SOURCE}
    manifest.add_note(
        "source_columns_not_in_gold", source_columns_not_in_gold(release.headers, used)
    )
    keyed = gv.add_keys(raw, manifest, keep_age_brackets=KEEP_AGE_BRACKETS)

    # The denominator is per place and year: cast it on the wide rows, so its
    # markers are counted once per place, not once per service row.
    wide, _ = gv.cast_values(
        keyed,
        {gv.OM_BENEFICIARIES_SOURCE: pl.Int64},
        manifest,
        note_key="source_markers_om_beneficiaries",
        by=["detail_level"],
    )
    wide = wide.rename({gv.OM_BENEFICIARIES_SOURCE: DENOMINATOR})
    long = to_long(wide, sources, manifest)
    typed, counts = gv.cast_values(
        long,
        {KEY_METRIC: pl.Float64},
        manifest,
        note_key="source_markers",
        by=["detail_level", SERVICE, UNIT],
    )
    check_denominator(typed, manifest)
    check_units(typed, manifest)
    check_age_partition(typed, manifest)
    check_users(typed, keyed, manifest)

    combined = pl.concat(
        harmonize_columns(
            [typed.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["county_fips", SERVICE, UNIT],
    )
    # Tie-break: a no-op by construction (one bronze row per year x place, one
    # source column per service x unit); were a key repeated, keep the
    # published rate over a NULL, then the larger.
    combined = deduplicate_by_levels(
        combined, gv.dedup_keys(KEEP_AGE_BRACKETS, [SERVICE, UNIT]), sort_col=KEY_METRIC
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined, keyed, release, counts


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    combined, keyed, release, counts = build_gold(manifest)
    # No §4b mask: nothing is impossible on its scale (module docstring); the
    # cross-checks above stop the run if that changes.
    ma = gv.medicare_advantage_facts(keyed)
    manifest.add_note("medicare_advantage_facts", asdict(ma))
    om_gap = gv.note_state_vs_counties(
        combined,
        DENOMINATOR,
        manifest,
        filters=(pl.col(SERVICE) == _service("IP").value) & (pl.col(UNIT) == STAYS),
    )
    facts = state_facts(combined)
    supp = suppression_facts(counts)
    manifest.add_note("state_facts", facts)
    manifest.add_note("suppression_facts", supp)
    manifest.add_note("home_health_pdgm", home_health_pdgm_facts(combined))
    dialysis = dialysis_facts(combined, keyed)
    manifest.add_note("dialysis_after_esrd_medicare_advantage", dialysis)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", SERVICE, UNIT, DENOMINATOR])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(release, ma, facts, om_gap, supp, dialysis)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
