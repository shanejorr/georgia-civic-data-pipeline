"""Transform CMS Medicare Monthly Enrollment into medicare_enrollment.

One row per calendar year x month x place (Georgia, or one of its 159
counties): how many Medicare beneficiaries live there, how many get their
Medicare through Original Medicare (fee-for-service) and how many through
Medicare Advantage and other health plans, and the key metric, the Medicare
Advantage share (``pct_medicare_advantage``). Catalog entry C3 of
``docs/health-data-sources.md``.

Bronze: the shared directory ``data/bronze/health/cms/medicare_monthly_
enrollment/`` (this topic's ``topic-status.yaml`` ``bronze:`` field), read
through ``src/etl/health/cms/_medicare_enrollment.py``, which this topic and
``health/cms/medicare_dual_eligibles`` share (reading the API pages and the
release metadata, the year/month keys, the geography, the count parsing,
the shared column declarations, quality checks and prose). Release
``Medicare Monthly Enrollment Data_July 2026.csv``: January 2013 - July 2026.

Measure-family verdict (§2a; the shared structure doc's Measure-Family
Assessment, SPLIT REQUIRED): this topic is family 1, enrollment by delivery
system. ``num_beneficiaries`` (TOT_BENES) is the key metric's denominator,
``num_beneficiaries_ma`` (MA_AND_OTH_BENES) its numerator (criterion 2), and
``num_beneficiaries_original_medicare`` (ORGNL_MDCR_BENES) the complementary
partition of the same enrollment (criterion 4). Families 2 (dual
eligibility) and 3 (Part D / low-income subsidy) are other topics.
Left out of this family, recorded on the manifest (``source_columns_not_in_
gold``):

- The Part A / Part B variants (A_B_*, A_*, B_*): same-event variants of the
  delivery-system split restricted to Part A and/or B enrollees; TOT_BENES is
  everyone with Part A, Part B or both, and the variants add nothing the
  headline needs.
- **The demographic counts (sex, race, age band, aged/disabled and ESRD)**,
  decided 2026-10-28: CMS publishes them only as partitions of TOT_BENES,
  never crossed with Original Medicare / Medicare Advantage, so on every
  demographic row the key metric and both delivery-system counts would be
  NULL. The Data Explorer charts only the key metric and MCP/Data Talk pin
  ``demographic = 'all'`` by default, so the rows would be invisible on the
  headline and would invite "Medicare Advantage share among Black
  beneficiaries" questions the data cannot answer. They also need three axes
  (race + sex on ``demographic``; age band and entitlement as categoricals).
  A sibling topic whose key metric is each group's share of beneficiaries
  can serve them (a judgment item for Shane).

Key metric (§4c): ``pct_medicare_advantage`` = MA_AND_OTH_BENES / TOT_BENES,
unit ``proportion``, our calculation from the published counts, with
``num_beneficiaries_ma`` (numerator) and ``num_beneficiaries`` (denominator)
as its ``metric_component`` counts. Denominator TOT_BENES, not Original + MA:
it is the published total, and the two differ only on annual rows, by at
most 1 (rounding).

Month (decided here, 2026-10-28, and kept in the shared helper): a ``month``
grain categorical, ``"01"``-``"12"`` for CMS's monthly counts and ``"all"``
for CMS's annual "Year" row, after the health domain's geography prefix
(``year``, ``county_fips``, ``tract_geoid``; HEALTH_DOMAIN_CONFIG only fixes
the prefix). The annual row is person-years (methodology PDF), which this
run checks equals the mean of the year's twelve monthly counts within 0.5 on
every place and column (``check_annual_is_month_average``): average monthly
enrollment, never December and never a sum of months. Kept, not dropped:
CMS publishes it, it is the figure annual comparisons want, and as the
``all`` total it is what every serving surface pins by default. 2026 is
partial (January-July) and has no annual row; nothing builds one (quality
check ``annual_row_only_in_complete_years``). Counts are stocks, so
``month`` is ``non_additive``.

Conventions (``src/etl/health/CLAUDE.md``): key columns ``year``,
``county_fips``, ``tract_geoid`` (always NULL; CMS has no tracts); state rows
(``county_fips`` NULL) and county rows, written to ``states.parquet`` /
``counties.parquet`` by ``HEALTH_DETAIL_LEVEL_FILES``. ``year`` is the
calendar year; the series starts in 2013, after the domain's 2000 floor.
Suppression is inherited: CMS's ``*`` (1-10 beneficiaries, or
counter-suppressed) is NULL and never backed out of a total; none of this
topic's three counts is suppressed on a served row in this release (only
the Unknown county 13999, which is dropped and recorded as filtered). Zeros
would be real (none occur).

Dedup tie-break: a documented no-op. The helper asserts (YEAR, MONTH,
BENE_FIPS_CD) unique across the pages and every year x month has one state
row and 159 county rows; ``sort_col=num_beneficiaries`` would keep the
larger total if a key ever repeated with equal metrics.

§4b masks: none. Every count is a whole number or ``*`` (anything else stops
the run), Original + MA equals the total exactly on monthly rows and within
1 on annual rows (checked), so the share is within [0, 1].

Quality checks authored (§15b): Original + MA = total (exact on monthly
rows, within 1 on annual rows), the key metric equals numerator /
denominator, the key metric is NULL only when a component is, the
delivery-system counts are never NULL, and each count's annual row is the
average of its twelve months; plus the helper's shared checks (year from
2013, no tract rows, one state row and 159 counties per year x month, an
annual row only in complete years, every complete year has 13 month values,
the total never NULL).

Usage:
    uv run python -m src.etl.health.cms.medicare_enrollment.transform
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

TOPIC = "medicare_enrollment"
BRONZE_DIR = me.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/medicare_enrollment")

# =============================================================================
# 2. Source column map (coverage checked by the helper's select_counts)
# =============================================================================

KEY_METRIC = "pct_medicare_advantage"
DENOMINATOR = me.NUM_BENEFICIARIES  # TOT_BENES
ORIGINAL = "num_beneficiaries_original_medicare"
NUMERATOR = "num_beneficiaries_ma"

# Bronze count column -> gold name: family 1's three counts.
SOURCE_RENAMES: dict[str, str] = {
    me.TOTAL_SOURCE: DENOMINATOR,
    "ORGNL_MDCR_BENES": ORIGINAL,
    "MA_AND_OTH_BENES": NUMERATOR,
}

# The other 50 count columns, by why they stay out of this topic (module
# docstring). Checked against the release headers so a new or renamed column
# stops the run instead of silently staying in bronze.
NOT_IN_GOLD: dict[str, list[str]] = {
    "demographic_partitions_of_total_no_delivery_system_split": [
        "AGED_TOT_BENES",
        "AGED_ESRD_BENES",
        "AGED_NO_ESRD_BENES",
        "DSBLD_TOT_BENES",
        "DSBLD_ESRD_AND_ESRD_ONLY_BENES",
        "DSBLD_NO_ESRD_BENES",
        "MALE_TOT_BENES",
        "FEMALE_TOT_BENES",
        "WHITE_TOT_BENES",
        "BLACK_TOT_BENES",
        "API_TOT_BENES",
        "HSPNC_TOT_BENES",
        "NATIND_TOT_BENES",
        "OTHR_TOT_BENES",
        "AGE_LT_25_BENES",
        "AGE_25_TO_44_BENES",
        "AGE_45_TO_64_BENES",
        "AGE_65_TO_69_BENES",
        "AGE_70_TO_74_BENES",
        "AGE_75_TO_79_BENES",
        "AGE_80_TO_84_BENES",
        "AGE_85_TO_89_BENES",
        "AGE_90_TO_94_BENES",
        "AGE_GT_94_BENES",
    ],
    "family_2_dual_eligibility_medicare_dual_eligibles": [
        "DUAL_TOT_BENES",
        "FULL_DUAL_TOT_BENES",
        "PART_DUAL_TOT_BENES",
        "NODUAL_TOT_BENES",
        "QMB_ONLY_BENES",
        "QMB_PLUS_BENES",
        "SLMB_ONLY_BENES",
        "SLMB_PLUS_BENES",
        "QDWI_QI_BENES",
        "OTHR_FULL_DUAL_MDCD_BENES",
    ],
    "part_a_b_variants_of_this_family": [
        "A_B_TOT_BENES",
        "A_B_ORGNL_MDCR_BENES",
        "A_B_MA_AND_OTH_BENES",
        "A_TOT_BENES",
        "A_ORGNL_MDCR_BENES",
        "A_MA_AND_OTH_BENES",
        "B_TOT_BENES",
        "B_ORGNL_MDCR_BENES",
        "B_MA_AND_OTH_BENES",
    ],
    "family_3_part_d_and_low_income_subsidy": [
        "PRSCRPTN_DRUG_TOT_BENES",
        "PRSCRPTN_DRUG_PDP_BENES",
        "PRSCRPTN_DRUG_MAPD_BENES",
        "PRSCRPTN_DRUG_DEEMED_ELIGIBLE_FULL_LIS_BENES",
        "PRSCRPTN_DRUG_FULL_LIS_BENES",
        "PRSCRPTN_DRUG_PARTIAL_LIS_BENES",
        "PRSCRPTN_DRUG_NO_LIS_BENES",
    ],
}

# =============================================================================
# 3. Gold schema
# =============================================================================

COUNT_COLUMNS = [DENOMINATOR, ORIGINAL, NUMERATOR]
METRIC_COLUMNS = [KEY_METRIC, *COUNT_COLUMNS]
STANDARD_COLUMNS = [*me.KEY_COLUMNS, *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES: dict[str, pl.DataType] = {
    **me.KEY_TYPES,
    KEY_METRIC: pl.Float64,
    **{c: pl.Int64 for c in COUNT_COLUMNS},
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = me.NATURAL_KEYS

# Key metric vs numerator / denominator: computed in-transform, so it
# reproduces up to float rounding.
SHARE_TOLERANCE = 1e-9

# Original + MA vs the total: exact on monthly rows; CMS rounds each annual
# person-year count on its own, so annual rows may be off by 1.
MONTHLY_IDENTITY_TOLERANCE = 0
ANNUAL_IDENTITY_TOLERANCE = 1

_COMPONENTS_PUBLISHED = f"{NUMERATOR} IS NOT NULL AND {DENOMINATOR} IS NOT NULL"

TOPIC_QUALITY_CHECKS = [
    {
        "name": "delivery_systems_sum_to_total",
        "description": (
            f"{ORIGINAL} + {NUMERATOR} = {DENOMINATOR}: every beneficiary is in "
            "Original Medicare or in Medicare Advantage and other health plans. "
            "Exact on monthly rows; within 1 on month = 'all' rows, where CMS "
            "rounds each person-year count on its own."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {DENOMINATOR} IS NOT NULL"
            f" AND {ORIGINAL} IS NOT NULL AND {NUMERATOR} IS NOT NULL"
            f" AND ABS({DENOMINATOR} - ({ORIGINAL} + {NUMERATOR})) > CASE"
            f" WHEN month = 'all' THEN {ANNUAL_IDENTITY_TOLERANCE}"
            f" ELSE {MONTHLY_IDENTITY_TOLERANCE} END"
        ),
        "mustBe": 0,
    },
    {
        "name": "key_metric_is_ma_over_total",
        "description": (
            f"{KEY_METRIC} equals {NUMERATOR} / {DENOMINATOR} (within "
            f"{SHARE_TOLERANCE})."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL"
            f" AND {_COMPONENTS_PUBLISHED} AND ({DENOMINATOR} <= 0 OR"
            f" ABS({KEY_METRIC} - {NUMERATOR}::DOUBLE / {DENOMINATOR})"
            f" > {SHARE_TOLERANCE})"
        ),
        "mustBe": 0,
    },
    {
        "name": "key_metric_null_only_when_components_missing",
        "description": (
            f"{KEY_METRIC} is NULL exactly when {NUMERATOR} or {DENOMINATOR} "
            "is NULL (CMS suppression) or the total is 0: it is never left "
            "blank where both counts are published, and never filled in "
            "where one is suppressed."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE ({KEY_METRIC} IS NULL) <>"
            f" ({NUMERATOR} IS NULL OR {DENOMINATOR} IS NULL OR {DENOMINATOR} = 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "delivery_system_counts_never_null",
        "description": (
            "CMS publishes the Original Medicare and Medicare Advantage counts "
            "on every state and county row of the current release (only the "
            "dropped Unknown county is suppressed)."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {ORIGINAL} IS NULL"
            f" OR {NUMERATOR} IS NULL"
        ),
        "mustBe": 0,
    },
]

# =============================================================================
# 4. Derivations and cross-checks
# =============================================================================


def check_source_columns() -> None:
    """Every release column is either read here or listed in NOT_IN_GOLD.

    Rename coverage (§4.1) for the columns left out: a new or renamed CMS
    column stops the run so its family is decided, never silently ignored.
    """
    headers = me.read_release(BRONZE_DIR).headers
    accounted = set(me.ID_COLUMNS) | set(SOURCE_RENAMES)
    accounted |= {c for cols in NOT_IN_GOLD.values() for c in cols}
    unknown = [c for c in headers if c not in accounted]
    missing = sorted(accounted - set(headers))
    if unknown or missing:
        raise ValueError(
            f"release columns changed: unaccounted {unknown}, missing {missing}"
        )


def add_key_metric(df: pl.DataFrame) -> pl.DataFrame:
    """MA share = MA and other health plans / total, NULL if either is NULL.

    A total of 0 would leave the share undefined (NULL); none occurs (the
    smallest county total is 435).
    """
    return df.with_columns(
        pl.when(pl.col(DENOMINATOR) > 0)
        .then(pl.col(NUMERATOR) / pl.col(DENOMINATOR))
        .otherwise(None)
        .alias(KEY_METRIC)
    )


def check_identities(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Original + MA = total (exact monthly, within 1 annual); the annual
    rows are the average of their months. Hard failures, noted."""
    annual = pl.col("month") == me.MONTH_ALL
    me.check_identity(
        df.filter(~annual),
        DENOMINATOR,
        [ORIGINAL, NUMERATOR],
        MONTHLY_IDENTITY_TOLERANCE,
        manifest,
        "delivery_system_identity_monthly",
    )
    me.check_identity(
        df.filter(annual),
        DENOMINATOR,
        [ORIGINAL, NUMERATOR],
        ANNUAL_IDENTITY_TOLERANCE,
        manifest,
        "delivery_system_identity_annual",
    )
    me.check_annual_is_month_average(df, COUNT_COLUMNS, manifest)


def state_share_facts(df: pl.DataFrame, coverage: me.Coverage) -> dict:
    """Georgia's annual MA share: the first year at or above half, and the
    latest complete year's share, for the description (data-derived)."""
    state = (
        df.filter(pl.col("county_fips").is_null() & (pl.col("month") == me.MONTH_ALL))
        .select("year", KEY_METRIC)
        .sort("year")
    )
    over_half = state.filter(pl.col(KEY_METRIC) >= 0.5)
    latest = state.filter(pl.col("year") == coverage.annual_years[-1])
    if latest.height != 1 or over_half.height == 0:
        raise ValueError("state annual MA share missing; description needs it")
    first = over_half.row(0, named=True)
    facts = {
        "first_year_at_least_half": int(first["year"]),
        "first_year_share": float(first[KEY_METRIC]),
        "first_annual_year_share": float(state[KEY_METRIC][0]),
        "latest_year": int(latest["year"][0]),
        "latest_share": float(latest[KEY_METRIC][0]),
    }
    return facts


def _pct(x: float) -> str:
    """0.5536 -> '55.4%%' (the contract prose escapes a literal %)."""
    return f"{x * 100:.1f}%%"


# =============================================================================
# 5. Contract
# =============================================================================


def _last_month_name(coverage: me.Coverage) -> str:
    """The release's last month: 'July' for the partial 2026, else December."""
    if coverage.partial_year is None:
        return me.MONTH_NAMES[-1]
    return me.MONTH_NAMES[int(coverage.partial_months[-1]) - 1]


def _state_gap_text(gap: dict) -> str:
    """'0 to 3 on monthly rows and -13 to -1 on annual rows'."""
    parts = []
    for kind in ("monthly", "annual"):
        if kind in gap:
            parts.append(f"{gap[kind]['min']} to {gap[kind]['max']} on {kind} rows")
    return " and ".join(parts)


def build_limitations(
    coverage: me.Coverage, state_gap: dict, reassignment: dict[str, int]
) -> str:
    # Data Talk's narrator keeps this only up to the last full stop before
    # character 500 (answerer._truncate_at_sentence): coverage, what the
    # default month = 'all' row is and the partial year come first, short
    # (the sibling medicare_dual_eligibles opens the same way).
    parts = [
        f"Georgia and its {me.NUM_GEORGIA_COUNTIES} counties (where beneficiaries "
        f"live), monthly from January {coverage.first_year} to "
        f"{_last_month_name(coverage)} {coverage.last_year}.",
        me.annual_row_lead(coverage),
        f"{KEY_METRIC} is our calculation, {NUMERATOR} / {DENOMINATOR}, from "
        "CMS's published counts.",
        me.person_year_detail_sentence(coverage),
        "'Medicare Advantage and other health plans' is CMS's category: "
        "Medicare Advantage plus other private health plans that CMS's data "
        "dictionary does not list (in CMS enrollment reporting the term "
        "usually covers plans such as Medicare cost plans and PACE), so it is "
        "not Medicare Advantage alone and can differ from Medicare "
        "Advantage-only counts.",
        f"Original Medicare plus Medicare Advantage equals the total exactly on "
        f"monthly rows and within {ANNUAL_IDENTITY_TOLERANCE} on annual rows "
        "(CMS rounds each person-year count).",
        "The total counts everyone with Medicare Part A, Part B or both, aged "
        "and disabled.",
        "CMS publishes sex, race, age and entitlement counts only for all "
        "beneficiaries, never split by Original Medicare and Medicare "
        "Advantage, so they are not in this table.",
        me.release_sentence(coverage),
        me.SUPPRESSION_SENTENCE
        + " No served row has a suppressed count in this release.",
        me.UNKNOWN_COUNTY_SENTENCE.rstrip(".")
        + f" (state minus the sum of counties: {_state_gap_text(state_gap)}, "
        "from that and from rounding each place's person-years on its own).",
        me.county_reassignment_sentence(reassignment),
        "Counts are of people enrolled, not events: the same people are counted "
        "in every month, so months never add up.",
        "tract_geoid is always NULL.",
    ]
    return " ".join(p for p in parts if p)


def build_usage(coverage: me.Coverage) -> str:
    partial = ""
    if coverage.partial_year is not None:
        partial = f" {coverage.partial_year} is only available by month (no 'all' row)."
    return (
        "Star-schema fact table at state and county grain: state rows have "
        "county_fips NULL, county rows join the counties dimension on "
        "county_fips; tract_geoid is always NULL. "
        + me.month_usage_sentence()
        + partial
        + " For several counties, pool the key metric as "
        f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one year and month, "
        "never an average of county shares; for a trend use month = 'all' "
        "(or the same month each year). "
        f"{ORIGINAL} and {NUMERATOR} split {DENOMINATOR}, so never add the "
        "total to either. Read directly with DuckDB over Parquet."
    )


def build_columns(coverage: me.Coverage, facts: dict) -> list[dict]:
    null_meaning = (
        "Suppressed by CMS (1-10 beneficiaries, or counter-suppressed so a "
        "suppressed count can't be recovered). No served row has one in the "
        "current release."
    )
    return [
        *me.key_column_declarations(coverage),
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "label": "Share in Medicare Advantage and Other Health Plans",
            "example": round(facts["latest_share"], 4),
            "null_meaning": (
                "NULL only where CMS suppresses the Medicare Advantage count or "
                "the total (none in the current release)."
            ),
            "short_description": (
                "Share of Medicare beneficiaries in Medicare Advantage and "
                "other health plans rather than Original Medicare."
            ),
            "description": (
                "Share of the place's Medicare beneficiaries enrolled in "
                "Medicare Advantage and other health plans rather than "
                f"Original Medicare: our calculation, {NUMERATOR} / "
                f"{DENOMINATOR}, on the 0-1 scale (0.55 = 55%%). On month = "
                "'all' rows it is a share of person-years (average monthly "
                "enrollment). 'Other health plans' are other private plans "
                "CMS counts with Medicare Advantage, so this is not Medicare "
                "Advantage alone. For several counties, pool as "
                f"SUM({NUMERATOR}) / SUM({DENOMINATOR}) within one year and "
                "month."
            ),
        },
        me.beneficiaries_column(
            metric_component="denominator",
            extra=(
                f"The denominator of {KEY_METRIC}; equals {ORIGINAL} + "
                f"{NUMERATOR} (within 1 on annual rows)."
            ),
        ),
        {
            "name": ORIGINAL,
            "type": "int64",
            "unit": "count",
            "label": "Original Medicare Beneficiaries",
            "null_meaning": null_meaning,
            "description": (
                "Beneficiaries in Original Medicare (fee-for-service; CMS "
                "ORGNL_MDCR_BENES): enrolled in the month, or person-years on "
                "the month = 'all' row. With "
                f"{NUMERATOR} it splits {DENOMINATOR} (exactly on monthly "
                "rows, within 1 on annual rows). Never sum across months."
            ),
        },
        {
            "name": NUMERATOR,
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "label": "Medicare Advantage and Other Health Plan Beneficiaries",
            "null_meaning": null_meaning,
            "description": (
                "Beneficiaries in Medicare Advantage and other health plans "
                "(CMS MA_AND_OTH_BENES): enrolled in the month, or "
                "person-years on the month = 'all' row. The numerator of "
                f"{KEY_METRIC}. Never sum across months."
            ),
        },
    ]


def emit_contract(
    coverage: me.Coverage, facts: dict, state_gap: dict, reassignment: dict[str, int]
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    last = _last_month_name(coverage)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How many people on Medicare live in Georgia and each of its "
            f"{me.NUM_GEORGIA_COUNTIES} counties, and how they get their "
            "Medicare: Original Medicare (fee-for-service) or Medicare "
            "Advantage and other private health plans. The headline is the "
            "Medicare Advantage share, the share of beneficiaries in Medicare "
            "Advantage and other health plans: statewide "
            f"{_pct(facts['first_annual_year_share'])} in {coverage.first_year}, "
            f"past half from {facts['first_year_at_least_half']} "
            f"({_pct(facts['first_year_share'])}) and "
            f"{_pct(facts['latest_share'])} in {facts['latest_year']}. "
            f"Monthly counts from January {coverage.first_year} to {last} "
            f"{coverage.last_year} and CMS's annual figures (person-years, "
            "i.e. average monthly enrollment) for "
            f"{coverage.annual_years[0]}-{coverage.annual_years[-1]}, from "
            "CMS's Medicare Monthly Enrollment data."
        ),
        title="Medicare Enrollment and Medicare Advantage Share (CMS)",
        summary=(
            "Medicare beneficiaries in Georgia and its counties by month, and "
            "the share in Medicare Advantage and other health plans."
        ),
        columns=build_columns(coverage, facts),
        source=me.source_citation(coverage),
        source_url=me.SOURCE_URL,
        update_frequency="monthly",
        year_range=(coverage.first_year, coverage.last_year),
        limitations=build_limitations(coverage, state_gap, reassignment),
        usage=build_usage(coverage),
        quality_checks=[
            *TOPIC_QUALITY_CHECKS,
            *[me.annual_average_quality_check(c) for c in COUNT_COLUMNS],
            *me.shared_quality_checks(coverage),
        ],
        # CMS's '*' is NULL; a 0 would be a real count (none occur).
        suppressed_to_null=True,
        zero_is_real=True,
        non_additive=[
            me.month_non_additive(),
            {
                "column": DENOMINATOR,
                "with": [ORIGINAL, NUMERATOR],
                "reason": (
                    "The total is Original Medicare plus Medicare Advantage "
                    "and other health plans: adding it to either counts those "
                    "beneficiaries twice."
                ),
            },
        ],
        search_aliases={
            "en": [
                "medicare part C",
                "medicare enrollees",
                "seniors on medicare",
                "original medicare",
                "medicare beneficiaries",
                "private medicare plans",
                "fee-for-service medicare",
                "MA plans",
                "medicare insurance",
                "medicare health plans",
            ],
            "es": [
                "afiliados a medicare",
                "personas mayores con medicare",
                "medicare original",
                "beneficiarios de medicare",
                "planes privados de medicare",
                "medicare advantage",
                "parte C de medicare",
                "seguro de medicare",
                "planes de salud medicare",
                "asegurados de medicare",
            ],
        },
    )


# =============================================================================
# 6. Pipeline
# =============================================================================


def build_gold(manifest: TransformManifest) -> tuple[pl.DataFrame, me.Coverage]:
    """Read, key, type and derive; collision guard, dedup, geography nulling."""
    check_source_columns()
    manifest.add_note("source_columns_not_in_gold", NOT_IN_GOLD)
    raw = me.read_enrollment(manifest, BRONZE_DIR)
    keyed, coverage = me.add_keys(raw, manifest)
    counts = me.select_counts(keyed, SOURCE_RENAMES, manifest)
    check_identities(counts, manifest)
    combined = pl.concat(
        harmonize_columns(
            [add_key_metric(counts).select(STANDARD_COLUMNS)],
            STANDARD_COLUMNS,
            TARGET_TYPES,
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["county_fips", "month"],
    )
    # Tie-break: a no-op by construction (the helper asserts one row per
    # year x month x place); were a key ever repeated, keep the larger total.
    combined = deduplicate_by_levels(combined, me.DEDUP_KEYS, sort_col=DENOMINATOR)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined, coverage


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    combined, coverage = build_gold(manifest)
    # No §4b mask: nothing is impossible on its scale (module docstring); the
    # identity checks above hard-fail if that ever changes.
    state_gap = me.note_state_vs_counties(combined, DENOMINATOR, manifest)
    me.note_state_vs_counties(combined, NUMERATOR, manifest)
    facts = state_share_facts(combined, coverage)
    manifest.add_note("state_ma_share", facts)
    # The prose's December-to-January example (stops the run if it is stale).
    reassignment = me.january_reassignment_example(combined)
    manifest.add_note("january_reassignment_example", reassignment)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "month"])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(coverage, facts, state_gap, reassignment)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
