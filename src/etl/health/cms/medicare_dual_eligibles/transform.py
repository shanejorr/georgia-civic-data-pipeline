"""Transform CMS Medicare Monthly Enrollment into medicare_dual_eligibles.

Medicare beneficiaries who are also enrolled in Medicaid (dual eligibles), for
Georgia and its 159 counties, monthly from January 2013 to the release month
plus CMS's annual person-year figure for each complete year, split by CMS's
dual-status groups. Key metric: each group's share of all Medicare
beneficiaries in the place (``dual_status = 'all'``: the share who are dual
eligible).

Bronze: the shared ``data/bronze/health/cms/medicare_monthly_enrollment``
directory (``bronze:`` field of this topic's ``topic-status.yaml`` entry),
read through ``src/etl/health/cms/_medicare_enrollment.py``, the helper this
topic shares with ``health/cms/medicare_enrollment`` (catalog entry C3 of
``docs/health-data-sources.md``). Helper functions used: ``read_enrollment``,
``add_keys`` (year, month, geography, Unknown county dropped),
``select_counts`` (``*`` -> NULL), ``check_identity``,
``check_annual_is_month_average`` (with ``ANNUAL_AVERAGE_TOLERANCE``),
``note_state_vs_counties``, ``key_column_declarations``,
``beneficiaries_column``, ``month_non_additive``, ``shared_quality_checks``
and the prose pieces (``annual_row_lead``, ``person_year_detail_sentence``,
``january_reassignment_example`` with ``county_reassignment_sentence``,
``release_sentence``, ``SUPPRESSION_SENTENCE``, ``UNKNOWN_COUNTY_SENTENCE``,
``month_usage_sentence``, ``source_citation``). The lead, detail and
reassignment pieces were added to it on 2026-10-28, after the data reviews,
for both topics.

Measure-family verdict (§2a; the shared report's Measure-Family table, family
2): every metric counts beneficiaries enrolled in both Medicare and Medicaid
in a month, a subset hierarchy of one event (criterion 3). Verified on every
row where all are published: the six program groups sum to DUAL_TOT_BENES;
full = QMB_PLUS + SLMB_PLUS + OTHR_FULL_DUAL_MDCD; partial = QMB_ONLY +
SLMB_ONLY + QDWI_QI; full + partial = DUAL_TOT; DUAL_TOT + NODUAL_TOT =
TOT_BENES. Exact on monthly rows, within 1 on annual person-year rows (2 for
the six-group sum: rounding). The run stops if any identity breaks. Every
dual count's annual row is also the mean of its year's 12 months (within the
helper's 0.5 rounding tolerance, wherever all 13 are published): person-years
are average monthly enrollment.

Decisions (2026-10-28):

1. Month: the helper's ``month`` categorical, ``"01"``-``"12"`` plus
   ``"all"`` for CMS's annual "Year" row (person-years: months enrolled / 12,
   neither December nor a sum of months), never synthesized for the partial
   release year, after the geography FKs (health key prefix ``year``,
   ``county_fips``, ``tract_geoid``), ``non_additive`` (a stock). Matches the
   sibling topic, which settled it in the helper. The annual row is checked
   to be the mean of the 12 months for every dual count, so a person-year
   share is a share of average monthly enrollment.
2. Shape: long. One categorical ``dual_status`` whose ``all`` row is every
   dual eligible, then ``full_dual`` / ``partial_dual`` and the six program
   groups (QMB Plus, SLMB Plus, other full-benefit Medicaid; QMB Only, SLMB
   Only, QDWI/QI), with one count column ``num_dual_eligible``. Tidy (§9: no
   category in a column name), and it puts every group's share on the key
   metric, so the Data Explorer and Data Talk can chart and compare any
   group; a wide table would give a share only to the column chosen as key
   metric. One categorical rather than a nested pair (subtotal x group)
   because a pair leaves combinations empty (``all`` x ``qmb_plus``), which
   the serving layer's pins would hit. The values overlap (subtotals contain
   groups), so ``dual_status`` is ``non_additive``. The six groups are kept:
   they are the Medicare Savings Program detail people ask about (QMB counts)
   and are in the same subset hierarchy.
3. Key metric ``pct_of_beneficiaries`` (``proportion``) =
   ``num_dual_eligible`` / ``num_beneficiaries`` (TOT_BENES), our
   calculation from published counts (§16 ``pct_of_<denominator>``; said in
   ``limitations``), with ``num_dual_eligible`` the ``metric_component``
   numerator and ``num_beneficiaries`` the denominator (repeated on every
   ``dual_status`` row of a place and period). On ``month = 'all'`` rows it is
   a share of person-years. NODUAL_TOT_BENES (= TOT - DUAL) is read only for
   the identity check and left out of gold: it is a residual of two served
   columns.
4. Suppression: CMS hides counts of 1-10 and counter-suppresses with ``*``;
   NULL in gold (``null_meaning``), and the share is NULL wherever its count
   is. Nothing is backed out of a total (no full minus known groups). CMS's
   counter-suppression leaves at least two cells hidden within each subtotal's
   groups wherever any is hidden (checked: a lone hidden group would be
   recoverable by subtraction from the served subtotal), so serving the
   published subtotals reveals nothing. State rows have no suppression;
   ``all`` / ``full_dual`` / ``partial_dual`` are never suppressed on served
   county rows in this release (checked). The state row is not the sum of
   counties (Unknown county, suppression, rounding): ``limitations`` gives the
   gap. ``zero_is_real=True``: a published 0 is a real zero (SLMB Plus has 0s;
   the smallest positive published value is 11).

Geography and keys: the helper's ``add_keys``. State row (``county_fips`` and
``tract_geoid`` NULL) and 159 county rows per period; the Unknown county
``13999`` is dropped and recorded (``unknown_county_13999``); CMS publishes no
tracts.

Dedup tie-break: a documented no-op. The helper asserts (YEAR, MONTH,
BENE_FIPS_CD) unique across pages and the unpivot gives one row per
``dual_status``; were a key ever doubled, the published (non-NULL) count
would win (``sort_col="num_dual_eligible"``).

§4b masks: none. Every count is a non-negative integer or ``*``, every dual
count is at most the total (checked), so every share is in [0, 1].

Quality checks (§15b): the key metric as numerator / denominator with the
co-null rule; the four sums (full + partial = all, each subtotal's three
groups, the six groups = all; exact monthly, rounding tolerance annual); the
annual row as the mean of its 12 months per ``dual_status``; the
counter-suppression rule; each monthly state row at least the sum of its
published counties (catches a state page and county pages from different
releases); ``all`` / ``full_dual`` / ``partial_dual`` never
NULL; the denominator constant across a period's nine ``dual_status`` rows;
one state row and 159 counties per year x month x ``dual_status``; plus the
helper's shared checks (year from 2013, no tract rows, ``all`` only in
complete years, complete years complete, ``num_beneficiaries`` never NULL).
The helper's ``every_month_has_state_and_all_counties`` and
``annual_average_quality_check`` assume one row per place and month, so this
topic authors per-``dual_status`` versions instead.

Prose guard: the suppression facts ``limitations`` states in words (which
years and counties hold most hidden QMB Plus / SLMB Plus cells, the other
groups under 1%) are re-checked each run (``check_prose_facts``); a re-pull
that changes them stops the run until the prose is updated. The same goes
for the 2016-2018 program-group shift (``program_shift_facts``: QMB Plus up,
other full-benefit Medicaid down) and the helper's December-to-January
county example; their figures are read from the data.

``limitations`` opens with what Data Talk's narrator must see (it keeps the
text only up to the last full stop before character 500): coverage, what the
default ``month = 'all'`` row is, the partial year and the program-group
suppression, in the same order as the sibling topic.

Usage:
    uv run python -m src.etl.health.cms.medicare_dual_eligibles.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.cms import _medicare_enrollment as me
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

TOPIC = "medicare_dual_eligibles"
BRONZE_DIR = me.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/medicare_dual_eligibles")

# =============================================================================
# 2. The dual_status categorical (gold value -> CMS column), in enum order
# =============================================================================

DUAL_STATUS_SOURCES: dict[str, str] = {
    "all": "DUAL_TOT_BENES",
    "full_dual": "FULL_DUAL_TOT_BENES",
    "partial_dual": "PART_DUAL_TOT_BENES",
    "qmb_plus": "QMB_PLUS_BENES",
    "slmb_plus": "SLMB_PLUS_BENES",
    "other_full_dual": "OTHR_FULL_DUAL_MDCD_BENES",
    "qmb_only": "QMB_ONLY_BENES",
    "slmb_only": "SLMB_ONLY_BENES",
    "qdwi_qi": "QDWI_QI_BENES",
}
# Recorded on the manifest as the dual_status map (CMS column -> gold value).
SOURCE_TO_STATUS = {src: status for status, src in DUAL_STATUS_SOURCES.items()}
DUAL_STATUS_VALUES = list(DUAL_STATUS_SOURCES)
FULL_GROUPS = ["qmb_plus", "slmb_plus", "other_full_dual"]
PARTIAL_GROUPS = ["qmb_only", "slmb_only", "qdwi_qi"]
SUBTOTAL_GROUPS = {"full_dual": FULL_GROUPS, "partial_dual": PARTIAL_GROUPS}
HEADLINE_STATUSES = ["all", "full_dual", "partial_dual"]  # never suppressed
# Read only for the TOT = DUAL + NODUAL identity; not served (a residual).
NODUAL_SOURCE = "NODUAL_TOT_BENES"

# Bronze -> wide intermediate names for the helper's select_counts. The dual
# columns keep their CMS names until the unpivot names them by dual_status.
COUNT_RENAMES: dict[str, str] = {
    me.TOTAL_SOURCE: me.NUM_BENEFICIARIES,
    **{src: src for src in DUAL_STATUS_SOURCES.values()},
    NODUAL_SOURCE: NODUAL_SOURCE,
}

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_METRIC = "pct_of_beneficiaries"
NUMERATOR = "num_dual_eligible"
DENOMINATOR = me.NUM_BENEFICIARIES

METRIC_COLUMNS = [KEY_METRIC, NUMERATOR, DENOMINATOR]
STANDARD_COLUMNS = [*me.KEY_COLUMNS, "dual_status", *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES: dict[str, pl.DataType] = {
    **me.KEY_TYPES,
    "dual_status": pl.Utf8,
    KEY_METRIC: pl.Float64,
    NUMERATOR: pl.Int64,
    DENOMINATOR: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = [*me.NATURAL_KEYS, "dual_status"]
DEDUP_KEYS = {level: [*keys, "dual_status"] for level, keys in me.DEDUP_KEYS.items()}

SHARE_TOLERANCE = 1e-9
# Identities hold exactly on monthly counts; CMS rounds person-years, so annual
# rows are off by up to 1 (2 for a six-term sum). Observed in the July 2026
# release: exactly these maxima.
ANNUAL_TOLERANCE = 1
ANNUAL_SIX_GROUP_TOLERANCE = 2

# Facts the limitations prose states about suppression (check_prose_facts):
# most hidden qmb_plus / slmb_plus county cells fall in these years, and the
# other groups are hidden on under this share of county rows.
HEAVY_SUPPRESSION_YEARS = (2013, 2017)
MINOR_GROUP_MAX_SUPPRESSED = 0.01

# The program-group shift the limitations prose dates (data review,
# 2026-10-28): from the first to the second year, statewide annual qmb_plus
# rose and other_full_dual fell, while full_dual and all moved far less; CMS
# documents no cause. Read from the data on every run (program_shift_facts).
PROGRAM_SHIFT_YEARS = (2016, 2018)

# The helper's per-month completeness check assumes one row per place and
# month; this topic has one per dual_status, so it gets its own version.
REPLACED_SHARED_CHECK = "every_month_has_state_and_all_counties"

# =============================================================================
# 4. Quality checks (§15b)
# =============================================================================


def _pivot_sql() -> str:
    """One scan: each place x period's nine dual_status counts as columns."""
    cases = ", ".join(
        f"MAX(CASE WHEN dual_status = '{s}' THEN {NUMERATOR} END) AS {s}_n"
        for s in DUAL_STATUS_VALUES
    )
    return (
        f"SELECT year, county_fips, month, {cases}"
        " FROM {object} GROUP BY year, county_fips, month"
    )


def _tolerance_sql(annual: int) -> str:
    return f"(CASE WHEN month = '{me.MONTH_ALL}' THEN {annual} ELSE 0 END)"


def _sum_check(name: str, total: str, parts: list[str], annual: int, what: str) -> dict:
    cols = [f"{s}_n" for s in (total, *parts)]
    not_null = " AND ".join(f"{c} IS NOT NULL" for c in cols)
    parts_sum = " + ".join(f"{p}_n" for p in parts)
    return {
        "name": name,
        "description": (
            f"{what} Exact on monthly rows; within {annual} on month = 'all' "
            "rows, where CMS rounds person-years. Checked where every count "
            "involved is published."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM ({_pivot_sql()}) WHERE {not_null}"
            f" AND ABS({total}_n - ({parts_sum})) > {_tolerance_sql(annual)}"
        ),
        "mustBe": 0,
    }


def _hidden_count_sql(groups: list[str]) -> str:
    return " + ".join(f"CAST({g}_n IS NULL AS INTEGER)" for g in groups)


def _share_and_sum_checks() -> list[dict]:
    """The key metric's formula and the dual hierarchy's four sums."""
    return [
        {
            "name": "key_metric_is_count_over_beneficiaries",
            "description": (
                f"{KEY_METRIC} = {NUMERATOR} / {DENOMINATOR} (within "
                f"{SHARE_TOLERANCE}), NULL exactly where {NUMERATOR} is NULL "
                f"(suppressed); {DENOMINATOR} is positive."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({KEY_METRIC} IS NULL)"
                f" <> ({NUMERATOR} IS NULL) OR {DENOMINATOR} IS NULL"
                f" OR {DENOMINATOR} <= 0 OR ({KEY_METRIC} IS NOT NULL AND"
                f" ABS({KEY_METRIC} - {NUMERATOR}::DOUBLE / {DENOMINATOR})"
                f" > {SHARE_TOLERANCE})"
            ),
            "mustBe": 0,
        },
        _sum_check(
            "full_plus_partial_equals_all",
            "all",
            ["full_dual", "partial_dual"],
            ANNUAL_TOLERANCE,
            "Full-benefit plus partial-benefit dual eligibles equal all dual "
            "eligibles.",
        ),
        _sum_check(
            "full_dual_groups_sum_to_full_dual",
            "full_dual",
            FULL_GROUPS,
            ANNUAL_TOLERANCE,
            "QMB Plus + SLMB Plus + other full-benefit Medicaid = full-benefit "
            "dual eligibles.",
        ),
        _sum_check(
            "partial_dual_groups_sum_to_partial_dual",
            "partial_dual",
            PARTIAL_GROUPS,
            ANNUAL_TOLERANCE,
            "QMB Only + SLMB Only + QDWI/QI = partial-benefit dual eligibles.",
        ),
        _sum_check(
            "six_program_groups_sum_to_all",
            "all",
            FULL_GROUPS + PARTIAL_GROUPS,
            ANNUAL_SIX_GROUP_TOLERANCE,
            "The six program groups partition all dual eligibles.",
        ),
    ]


def _suppression_and_shape_checks() -> list[dict]:
    """Counter-suppression, the never-suppressed totals and the table's shape."""
    statuses = ", ".join(f"'{s}'" for s in HEADLINE_STATUSES)
    return [
        {
            "name": "never_one_hidden_group_per_subtotal",
            "description": (
                "CMS's counter-suppression: within full_dual's three groups, and "
                "within partial_dual's three, either none or at least two counts "
                "are suppressed, so no hidden count can be recovered by "
                "subtracting the published groups from the published subtotal."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({_pivot_sql()}) WHERE"
                f" ({_hidden_count_sql(FULL_GROUPS)}) = 1"
                f" OR ({_hidden_count_sql(PARTIAL_GROUPS)}) = 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "dual_totals_never_suppressed",
            "description": (
                "All, full-benefit and partial-benefit dual eligibles are "
                "published on every state and county row in this release; "
                "only the six program groups are suppressed. A release that "
                "suppresses one stops the run, so the prose saying so is "
                "revisited."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE dual_status IN ({statuses})"
                f" AND {NUMERATOR} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "monthly_state_at_least_published_counties",
            "description": (
                "Each monthly state row is at least the sum of its published county "
                "rows, per dual_status: the dropped Unknown county and suppressed "
                "county cells only add to the state. Annual rows are exempt "
                "(person-year rounding)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT s.year, s.month, s.dual_status,"
                f" MAX(s.{NUMERATOR}) AS state_n, SUM(c.{NUMERATOR}) AS county_n"
                " FROM {object} s JOIN {object} c ON c.year = s.year"
                " AND c.month = s.month AND c.dual_status = s.dual_status"
                " AND c.county_fips IS NOT NULL"
                " WHERE s.county_fips IS NULL AND s.month <> 'all'"
                " GROUP BY s.year, s.month, s.dual_status) WHERE state_n < county_n"
            ),
            "mustBe": 0,
        },
        {
            "name": "one_denominator_and_nine_statuses_per_place_period",
            "description": (
                "Each place x year x month has exactly the nine dual_status rows "
                f"and one {DENOMINATOR} shared by all of them (the total is the "
                "denominator of every group's share)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, month,"
                " COUNT(*) AS n_rows, COUNT(DISTINCT dual_status) AS n_status,"
                f" COUNT(DISTINCT {DENOMINATOR}) AS n_denominators"
                " FROM {object} GROUP BY year, county_fips, month)"
                f" WHERE n_rows <> {len(DUAL_STATUS_VALUES)}"
                f" OR n_status <> {len(DUAL_STATUS_VALUES)} OR n_denominators <> 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "every_month_and_status_has_state_and_all_counties",
            "description": (
                "Each year x month x dual_status has exactly one state row and "
                f"one row for each of the {me.NUM_GEORGIA_COUNTIES} counties."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, month, dual_status,"
                " COUNT(*) FILTER (WHERE county_fips IS NULL) AS states,"
                " COUNT(DISTINCT county_fips) AS counties"
                " FROM {object} GROUP BY year, month, dual_status)"
                f" WHERE states <> 1 OR counties <> {me.NUM_GEORGIA_COUNTIES}"
            ),
            "mustBe": 0,
        },
    ]


def _annual_average_check() -> dict:
    """The helper's annual-is-average check, per dual_status.

    ``me.annual_average_quality_check`` groups by year and county only, which
    fits one row per place and month; here each dual_status has its own.
    """
    tolerance = me.ANNUAL_AVERAGE_TOLERANCE
    return {
        "name": f"{NUMERATOR}_annual_is_average_of_months",
        "description": (
            f"The month = 'all' {NUMERATOR} is CMS's person-year count, which "
            "equals the average of the year's twelve monthly counts: within "
            f"{tolerance} (CMS rounds to whole numbers) for every place, "
            "dual_status and complete year where all thirteen are published."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, dual_status,"
            f" MAX(CASE WHEN month = 'all' THEN {NUMERATOR} END) AS annual,"
            f" AVG(CASE WHEN month <> 'all' THEN {NUMERATOR} END) AS month_avg,"
            f" COUNT(CASE WHEN month <> 'all' THEN {NUMERATOR} END) AS months"
            " FROM {object} GROUP BY year, county_fips, dual_status)"
            " WHERE annual IS NOT NULL AND months = 12"
            f" AND ABS(annual - month_avg) > {tolerance + 1e-6}"
        ),
        "mustBe": 0,
    }


def topic_quality_checks() -> list[dict]:
    return [
        *_share_and_sum_checks(),
        _annual_average_check(),
        *_suppression_and_shape_checks(),
    ]


def quality_checks(coverage: me.Coverage) -> list[dict]:
    shared = me.shared_quality_checks(coverage)
    if REPLACED_SHARED_CHECK not in {c["name"] for c in shared}:
        raise ValueError(
            f"The helper no longer has {REPLACED_SHARED_CHECK!r}; re-check which "
            "shared checks fit this topic's one-row-per-dual_status shape"
        )
    kept = [c for c in shared if c["name"] != REPLACED_SHARED_CHECK]
    return kept + topic_quality_checks()


# =============================================================================
# 5. Source checks (on the wide, typed frame; stop the run with rows named)
# =============================================================================


def _src(status: str) -> str:
    return DUAL_STATUS_SOURCES[status]


def check_source_identities(wide: pl.DataFrame, manifest: TransformManifest) -> None:
    """The dual hierarchy, verified before relying on it (helper check_identity).

    Monthly rows must add exactly; annual person-year rows within rounding.
    Each identity is noted on the manifest (``identity_*``).
    """
    monthly = wide.filter(pl.col("month") != me.MONTH_ALL)
    annual = wide.filter(pl.col("month") == me.MONTH_ALL)
    identities = [
        (
            "full_plus_partial",
            _src("all"),
            [_src("full_dual"), _src("partial_dual")],
            ANNUAL_TOLERANCE,
        ),
        (
            "full_dual_groups",
            _src("full_dual"),
            [_src(g) for g in FULL_GROUPS],
            ANNUAL_TOLERANCE,
        ),
        (
            "partial_dual_groups",
            _src("partial_dual"),
            [_src(g) for g in PARTIAL_GROUPS],
            ANNUAL_TOLERANCE,
        ),
        (
            "six_groups",
            _src("all"),
            [_src(g) for g in FULL_GROUPS + PARTIAL_GROUPS],
            ANNUAL_SIX_GROUP_TOLERANCE,
        ),
        (
            "total_is_dual_plus_nondual",
            DENOMINATOR,
            [_src("all"), NODUAL_SOURCE],
            ANNUAL_TOLERANCE,
        ),
    ]
    for name, total, parts, annual_tolerance in identities:
        me.check_identity(
            monthly, total, parts, 0, manifest, f"identity_{name}_monthly"
        )
        me.check_identity(
            annual, total, parts, annual_tolerance, manifest, f"identity_{name}_annual"
        )
    logger.info("Dual hierarchy holds: exact monthly, within rounding annually")


def check_suppression_pattern(wide: pl.DataFrame, manifest: TransformManifest) -> None:
    """What the gold relies on about CMS's suppression; stops if it changes.

    - ``all`` / ``full_dual`` / ``partial_dual`` and the total are published on
      every served row (their prose says so);
    - within each subtotal's three groups, never exactly one hidden (else the
      served subtotal would reveal it by subtraction);
    - every dual count is at most the total (the share is in [0, 1]).
    """
    hidden_one = {
        subtotal: pl.sum_horizontal([pl.col(_src(g)).is_null() for g in groups]) == 1
        for subtotal, groups in SUBTOTAL_GROUPS.items()
    }
    checks = {
        **{f"{s}_suppressed": pl.col(_src(s)).is_null() for s in HEADLINE_STATUSES},
        "total_suppressed": pl.col(DENOMINATOR).is_null(),
        **{f"{k}_single_hidden_group": v for k, v in hidden_one.items()},
        "dual_count_above_total": pl.any_horizontal(
            [pl.col(src) > pl.col(DENOMINATOR) for src in DUAL_STATUS_SOURCES.values()]
        ),
        "nonpositive_total": pl.col(DENOMINATOR) <= 0,
    }
    counts = wide.select([e.fill_null(False).sum().alias(k) for k, e in checks.items()])
    result = {k: int(v) for k, v in counts.row(0, named=True).items()}
    manifest.add_note("suppression_pattern_violations", result)
    bad = {k: v for k, v in result.items() if v}
    if bad:
        raise ValueError(f"CMS suppression pattern changed: {bad}")

    # Per-group suppression on county rows, for the prose and the review.
    county = wide.filter(pl.col("detail_level") == "county")
    shares = {
        status: round(county[_src(status)].null_count() / county.height, 4)
        for status in DUAL_STATUS_VALUES
    }
    manifest.add_note("county_rows_suppressed_share", shares)


def suppressed_by_year(wide: pl.DataFrame) -> dict[str, dict[int, int]]:
    """Suppressed county cells per program group and year (for the prose)."""
    county = wide.filter(pl.col("detail_level") == "county")
    by_year = (
        county.group_by("year")
        .agg(
            [
                pl.col(_src(s)).null_count().alias(s)
                for s in FULL_GROUPS + PARTIAL_GROUPS
            ]
        )
        .sort("year")
    )
    return {
        s: dict(zip(by_year["year"].to_list(), by_year[s].to_list(), strict=True))
        for s in FULL_GROUPS + PARTIAL_GROUPS
    }


def check_prose_facts(wide: pl.DataFrame, county_suppressed: dict[str, float]) -> None:
    """Stop if the suppression prose in ``limitations`` no longer fits the data.

    The prose says qmb_plus / slmb_plus suppression falls mostly in
    ``HEAVY_SUPPRESSION_YEARS`` and in small counties (hidden cells sit in
    counties with fewer dual eligibles than published ones, by median), and
    that the other groups are hidden on under 1% of county rows. A re-pull
    that changes any of it must update the prose.
    """
    county = wide.filter(pl.col("detail_level") == "county")
    first, last = HEAVY_SUPPRESSION_YEARS
    problems = []
    for status in ("qmb_plus", "slmb_plus"):
        hidden = county.filter(pl.col(_src(status)).is_null())
        shown = county.filter(pl.col(_src(status)).is_not_null())
        if hidden.is_empty():
            problems.append(f"{status}: no hidden county cells any more")
            continue
        early = hidden.filter(pl.col("year").is_between(first, last)).height
        if early * 2 <= hidden.height:
            problems.append(
                f"{status}: {early}/{hidden.height} hidden in {first}-{last}"
            )
        if hidden[_src("all")].median() >= shown[_src("all")].median():
            problems.append(f"{status}: hidden cells are not in smaller counties")
    for status in ("other_full_dual", "qmb_only", "slmb_only", "qdwi_qi"):
        if county_suppressed[status] >= MINOR_GROUP_MAX_SUPPRESSED:
            problems.append(f"{status}: hidden on {county_suppressed[status]:.2%}")
    if problems:
        raise ValueError(f"Suppression prose in limitations is stale: {problems}")


def program_shift_facts(wide: pl.DataFrame) -> dict[str, list[int]]:
    """Statewide annual qmb_plus and other_full_dual in ``PROGRAM_SHIFT_YEARS``.

    For the prose's program-group sentence. Stops the run if a value is
    missing, or if qmb_plus no longer rises or other_full_dual no longer
    falls between the two years (the sentence would be stale).
    """
    state = wide.filter(
        (pl.col("detail_level") == "state") & (pl.col("month") == me.MONTH_ALL)
    )
    facts: dict[str, list[int]] = {}
    for status in ("qmb_plus", "other_full_dual"):
        values = [
            state.filter(pl.col("year") == year)[_src(status)].to_list()
            for year in PROGRAM_SHIFT_YEARS
        ]
        if any(len(v) != 1 or v[0] is None for v in values):
            raise ValueError(f"{status}: no statewide annual {PROGRAM_SHIFT_YEARS}")
        facts[status] = [int(v[0]) for v in values]
    qmb, other = facts["qmb_plus"], facts["other_full_dual"]
    if not (qmb[1] > qmb[0] and other[1] < other[0]):
        raise ValueError(f"Program-group shift prose in limitations is stale: {facts}")
    return facts


# =============================================================================
# 6. Reshape
# =============================================================================


def to_long(wide: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """One row per dual_status: its count, the total, and the share.

    The unpivot turns each CMS dual column into a ``dual_status`` row
    (recorded categorical: CMS column -> value). The share is computed only
    where the count is published, so a suppressed count leaves a NULL share.
    """
    long = wide.unpivot(
        on=list(DUAL_STATUS_SOURCES.values()),
        index=[*me.KEY_COLUMNS, "detail_level", DENOMINATOR],
        variable_name="cms_column",
        value_name=NUMERATOR,
    ).with_columns(
        pl.col("cms_column")
        .replace_strict(SOURCE_TO_STATUS, return_dtype=pl.Utf8)
        .alias("dual_status")
    )
    manifest.record_categorical(
        column="dual_status",
        map_dict=SOURCE_TO_STATUS,
        bronze_series=long["cms_column"],
        gold_series=long["dual_status"],
    )
    return long.with_columns(
        pl.when(pl.col(NUMERATOR).is_not_null())
        .then(pl.col(NUMERATOR) / pl.col(DENOMINATOR))
        .otherwise(None)
        .alias(KEY_METRIC)
    )


def build_gold(wide: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Unpivot, type, guard, dedup and null the aggregate geography."""
    long = to_long(wide, manifest)
    combined = pl.concat(
        harmonize_columns(
            [long.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["county_fips", "month", "dual_status"],
    )
    # Tie-break: a no-op by construction (bronze keys are unique and the
    # unpivot makes one row per dual_status); a doubled key would keep the
    # published (non-NULL) count over a suppressed twin.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=NUMERATOR)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    order = {s: i for i, s in enumerate(DUAL_STATUS_VALUES)}
    return combined.sort(
        "year",
        "month",
        pl.col("county_fips").is_not_null(),
        "county_fips",
        pl.col("dual_status").replace_strict(order, return_dtype=pl.Int32),
    )


# =============================================================================
# 7. Contract
# =============================================================================

STATUS_DESCRIPTIONS = {
    "all": "every dual eligible (CMS DUAL_TOT_BENES)",
    "full_dual": (
        "full-benefit dual eligibles, with Medicare and full Medicaid benefits "
        "(FULL_DUAL_TOT_BENES) = qmb_plus + slmb_plus + other_full_dual"
    ),
    "partial_dual": (
        "partial-benefit dual eligibles, for whom Medicaid pays only Medicare "
        "premiums and/or cost sharing through a Medicare Savings Program "
        "(PART_DUAL_TOT_BENES) = qmb_only + slmb_only + qdwi_qi"
    ),
    "qmb_plus": "Qualified Medicare Beneficiaries with full-benefit Medicaid",
    "slmb_plus": (
        "Specified Low-Income Medicare Beneficiaries with full-benefit Medicaid"
    ),
    "other_full_dual": (
        "other full-benefit Medicaid enrollees with Medicare, in neither the QMB "
        "nor the SLMB group"
    ),
    "qmb_only": (
        "Qualified Medicare Beneficiaries without other Medicaid (income up to "
        "100%% of the federal poverty level; Medicaid pays their Part A premiums, "
        "if any, and Part B premiums)"
    ),
    "slmb_only": (
        "Specified Low-Income Medicare Beneficiaries without other Medicaid "
        "(income 100-120%% of poverty; Medicaid pays the Part B premium)"
    ),
    "qdwi_qi": (
        "Qualified Disabled and Working Individuals (Medicaid pays the Part A "
        "premium) plus Qualifying Individuals (income 120-135%% of poverty; "
        "Medicaid pays the Part B premium)"
    ),
}

DUAL_STATUS_NON_ADDITIVE = {
    "column": "dual_status",
    "reason": (
        "The values nest: 'all' is every dual eligible, full_dual and "
        "partial_dual split it, and the six program groups split those again "
        "(full_dual = qmb_plus + slmb_plus + other_full_dual; partial_dual = "
        "qmb_only + slmb_only + qdwi_qi). Adding across dual_status counts the "
        "same people two or three times, and num_beneficiaries repeats on every "
        "row. Add only full_dual + partial_dual, or one subtotal's three groups, "
        "and only where none is suppressed."
    ),
}

_SUPPRESSED_NULL = (
    "NULL where CMS suppressed the count (shown as * in the source): counts of "
    "1 to 10 are hidden, and some others are hidden too (counter-suppression) "
    "so a hidden count can't be worked out from the published ones. Only the "
    "six program groups on county rows; all, full_dual and partial_dual, and "
    "every state row, are always published. A published 0 is a real zero."
)


def contract_columns(coverage: me.Coverage, example_share: float) -> list[dict]:
    status_list = "; ".join(f"'{s}' = {d}" for s, d in STATUS_DESCRIPTIONS.items())
    return [
        *me.key_column_declarations(coverage),
        {
            "name": "dual_status",
            "type": "string",
            "nullable": False,
            "validValues": DUAL_STATUS_VALUES,
            "example": "all",
            "short_description": (
                "Which dual eligibles: 'all', full- or partial-benefit, or one "
                "of six Medicare Savings Program / Medicaid groups."
            ),
            "description": (
                "CMS's Medicare-Medicaid dual-status group: "
                f"{status_list}. 'all' is every dual eligible, not every Medicare "
                "beneficiary (that total is num_beneficiaries). Values nest, "
                "so never add across them."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "label": "Share of Medicare Beneficiaries",
            "example": example_share,
            "null_meaning": (
                f"NULL where {NUMERATOR} is suppressed by CMS (1-10 people, or "
                "counter-suppressed): only the six program groups on county "
                "rows."
            ),
            "short_description": (
                "Share of all Medicare beneficiaries in the place who are in "
                "this dual-eligible group (dual_status 'all': share who are "
                "dual eligible)."
            ),
            "description": (
                f"Our calculation, {NUMERATOR} / {DENOMINATOR}, on the 0-1 scale "
                "(0.19 = 19%%): the share of all Medicare beneficiaries in the "
                "place who are enrolled in Medicaid too, in the dual_status "
                "group. On month = 'all' rows it is a share of person-years. "
                "For several counties or periods, pool as "
                f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) over rows of one "
                "dual_status where the count is published; never average "
                "county shares."
            ),
        },
        {
            "name": NUMERATOR,
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "label": "Dual-Eligible Beneficiaries",
            "example": 371685,
            "null_meaning": _SUPPRESSED_NULL,
            "description": (
                "Medicare beneficiaries enrolled in Medicaid too, in the "
                "dual_status group, as published by CMS: enrolled in the "
                "month, or person-years on month = 'all' rows. The numerator of "
                f"{KEY_METRIC}. A count of people, so never sum it across months "
                "or across dual_status values (they nest)."
            ),
        },
        me.beneficiaries_column(
            metric_component="denominator",
            extra=(
                "The same value on all nine dual_status rows of a place and "
                f"period: the denominator of {KEY_METRIC}, so never sum it "
                "across dual_status."
            ),
        ),
    ]


def program_shift_sentence(facts: dict[str, list[int]]) -> str:
    """The dated program-group warning, with :func:`program_shift_facts`."""
    first, last = PROGRAM_SHIFT_YEARS
    qmb, other = facts["qmb_plus"], facts["other_full_dual"]
    return (
        "Do not compare the full-benefit program groups (qmb_plus, slmb_plus, "
        f"other_full_dual) across {first + 1}: statewide annual qmb_plus went "
        f"from {qmb[0]:,} in {first} to {qmb[1]:,} in {last} while "
        f"other_full_dual fell from {other[0]:,} to {other[1]:,}, a shift "
        "between the groups whose cause CMS does not document; full_dual and "
        "all were far less affected."
    )


def build_limitations(
    coverage: me.Coverage,
    county_suppressed: dict[str, float],
    state_gap: dict,
    reassignment: dict[str, int],
    program_shift: dict[str, list[int]],
) -> str:
    def pct(status: str) -> str:
        return f"{county_suppressed[status] * 100:.0f}%%"

    monthly, annual = state_gap["monthly"], state_gap["annual"]
    # Data Talk's narrator keeps this only up to the last full stop before
    # character 500 (answerer._truncate_at_sentence): coverage, what the
    # default month = 'all' row is, the partial year and the program-group
    # suppression come first, short (the sibling medicare_enrollment opens
    # the same way).
    return " ".join(
        part
        for part in [
            "Medicare beneficiaries also enrolled in Medicaid, Georgia and its "
            f"{me.NUM_GEORGIA_COUNTIES} counties, monthly from January "
            f"{coverage.first_year} to {coverage.release_label}.",
            me.annual_row_lead(coverage),
            "CMS suppresses small counts of the six program groups on some "
            "county rows (never all, full_dual or partial_dual).",
            f"{KEY_METRIC} is our calculation, {NUMERATOR} / {DENOMINATOR}, "
            "from CMS's published counts.",
            me.person_year_detail_sentence(coverage),
            me.SUPPRESSION_SENTENCE,
            f"By group, qmb_plus is suppressed on {pct('qmb_plus')} of county "
            f"rows and slmb_plus on {pct('slmb_plus')} (mostly "
            f"{HEAVY_SUPPRESSION_YEARS[0]}-{HEAVY_SUPPRESSION_YEARS[1]} and in "
            "small counties), the other groups on under 1%%, so a sum of "
            "program groups across counties is a floor, and the subtotals "
            "(full_dual, partial_dual) are never rebuilt from their groups.",
            me.UNKNOWN_COUNTY_SENTENCE,
            "For all dual eligibles the state row minus the 159 counties is "
            f"{monthly['min']} to {monthly['max']} in monthly rows and "
            f"{annual['min']} to {annual['max']} in annual rows (person-year "
            "rounding).",
            me.county_reassignment_sentence(reassignment),
            "The groups nest (full_dual + partial_dual = all; full_dual = "
            "qmb_plus + slmb_plus + other_full_dual; partial_dual = qmb_only + "
            "slmb_only + qdwi_qi), exactly in monthly rows and within 1-2 in "
            "annual rows.",
            program_shift_sentence(program_shift),
            "Dual status follows Medicaid enrollment, so it moves with "
            "Medicaid policy: Georgia's dual eligibles "
            "rose while federal continuous-enrollment rules kept people on "
            "Medicaid (March 2020 to March 2023) and fell after renewals "
            "resumed in 2023.",
            me.release_sentence(coverage),
            "tract_geoid is always NULL.",
        ]
        if part
    )


def build_usage() -> str:
    return (
        "Star-schema fact table with Georgia (state) rows and county rows; join "
        "the counties dimension on county_fips (tract_geoid is always NULL). "
        "Pin dual_status ('all' = every dual eligible) and month. "
        f"{me.month_usage_sentence()} Never sum across dual_status: the values "
        "nest, and num_beneficiaries repeats on every row. For several counties "
        f"or periods, pool the share as SUM({NUMERATOR}) / SUM({DENOMINATOR}) "
        f"over rows of one dual_status where {NUMERATOR} is published (all, "
        "full_dual and partial_dual always are), never an average of county "
        "shares. Read directly with DuckDB over Parquet."
    )


def emit_contract(
    gold: pl.DataFrame,
    coverage: me.Coverage,
    county_suppressed: dict[str, float],
    state_gap: dict,
    reassignment: dict[str, int],
    program_shift: dict[str, list[int]],
) -> None:
    latest = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("dual_status") == "all")
        & (pl.col("month") != me.MONTH_ALL)
    ).sort("year", "month")
    example_share = round(float(latest[KEY_METRIC][-1]), 4)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Medicare beneficiaries in Georgia and each of its 159 counties who "
            "are also enrolled in Medicaid (dual eligibles), by CMS's "
            "dual-status groups: full-benefit and partial-benefit dual "
            "eligibles, and the six Medicare Savings Program and Medicaid "
            "groups within them (QMB Plus, SLMB Plus, other full-benefit "
            "Medicaid; QMB Only, SLMB Only, QDWI/QI). Monthly from January "
            f"{coverage.first_year} through the {coverage.release_label} "
            "release, plus CMS's annual person-year figure for "
            f"{coverage.annual_years[0]}-{coverage.annual_years[-1]}. The "
            "headline is each group's share of all Medicare beneficiaries in "
            "the place; for dual_status 'all', the share who are dual eligible."
        ),
        title="Medicare-Medicaid Dual Eligibles (CMS)",
        summary=(
            "Medicare beneficiaries also enrolled in Medicaid, full and partial "
            "and by program group, monthly by Georgia county, with their share."
        ),
        columns=contract_columns(coverage, example_share),
        source=me.source_citation(coverage),
        source_url=me.SOURCE_URL,
        update_frequency="monthly",
        year_range=(coverage.first_year, coverage.last_year),
        limitations=build_limitations(
            coverage, county_suppressed, state_gap, reassignment, program_shift
        ),
        usage=build_usage(),
        quality_checks=quality_checks(coverage),
        non_additive=[me.month_non_additive(), DUAL_STATUS_NON_ADDITIVE],
        # CMS hides 1-10 with '*' (NULL here); a published 0 is a real zero.
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "both medicare and medicaid",
                "duals",
                "medicare savings program",
                "QMB",
                "SLMB",
                "low-income medicare",
                "full-benefit duals",
                "dual insurance",
                "medicare beneficiaries on medicaid",
            ],
            "es": [
                "doble elegibilidad",
                "elegibles duales",
                "medicare y medicaid",
                "beneficiarios duales",
                "programa de ahorros medicare",
                "QMB",
                "medicare de bajos ingresos",
                "seguro dual",
                "asegurados duales",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    raw = me.read_enrollment(manifest)
    keyed, coverage = me.add_keys(raw, manifest)
    wide = me.select_counts(keyed, COUNT_RENAMES, manifest)

    check_source_identities(wide, manifest)
    # Person-years = average monthly enrollment: the annual row of every count
    # is its 12 months' mean (stops the run otherwise).
    me.check_annual_is_month_average(
        wide, [DENOMINATOR, *DUAL_STATUS_SOURCES.values()], manifest
    )
    check_suppression_pattern(wide, manifest)
    manifest.add_note("county_suppressed_cells_by_year", suppressed_by_year(wide))
    # State minus the counties, noted for each never-suppressed dual count;
    # the all-duals range goes into the limitations prose.
    gaps = {
        s: me.note_state_vs_counties(wide, _src(s), manifest) for s in HEADLINE_STATUSES
    }
    state_gap = gaps["all"]
    county_suppressed = manifest.notes["county_rows_suppressed_share"]
    check_prose_facts(wide, county_suppressed)
    # The dated sentences' figures (each stops the run if its claim is stale).
    program_shift = program_shift_facts(wide)
    manifest.add_note("program_group_shift_state_annual", program_shift)
    reassignment = me.january_reassignment_example(wide)
    manifest.add_note("january_reassignment_example", reassignment)

    gold = build_gold(wide.drop(NODUAL_SOURCE), manifest)
    # No §4b mask: every count is a whole number or '*', and every dual count
    # is at most the total (check_suppression_pattern), so shares are in [0, 1].

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        gold, required_non_null=["year", "month", "dual_status", DENOMINATOR]
    )

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold, GOLD_DIR, STANDARD_COLUMNS, detail_level_files=HEALTH_DETAIL_LEVEL_FILES
    )
    manifest.write(GOLD_DIR)

    emit_contract(
        gold, coverage, county_suppressed, state_gap, reassignment, program_shift
    )

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {gold.height:,} rows")


if __name__ == "__main__":
    main()
