"""Transform CMS Medicare Geographic Variation into medicare_readmissions.

How often Original Medicare (fee-for-service) beneficiaries in Georgia and
each of its 159 counties go back into the hospital within 30 days of leaving
it, 2014-2024: CMS's all-cause 30-day hospital readmission rate and the
number of readmissions, by the beneficiaries' county of residence. Catalog
entry C4 of ``docs/health-data-sources.md`` (not the hospital-level
``health/cms/hospital_readmissions`` of D3, a different measure).

Bronze: the shared directory ``data/bronze/health/cms/geographic_variation/``
(this topic's ``topic-status.yaml`` ``bronze:`` field), read through
``src/etl/health/cms/_geographic_variation.py``, which the four C4 topics
share (reading and checking the two JSON files and the release metadata, the
keys and geography, the GA-UNKNOWN drop, the age levels, ``*`` / ``NA``
casting, the Medicare Advantage facts and the shared prose and quality
checks). Release ``2014-2024 Original Medicare Geographic Variation Public
Use File.csv``. Nothing was added to the helper.

Measure-family verdict (§2a; the shared structure doc's Measure-Family
Assessment, SPLIT REQUIRED, family 3 "30-day hospital readmission"): the key
metric ``readmission_rate`` (CMS ``ACUTE_HOSP_READMSN_PCT``) and its
numerator ``num_readmissions`` (``ACUTE_HOSP_READMSN_CNT``, criterion 2).
Every other release column is listed by family on the manifest
(``source_columns_not_in_gold``; an unclassified column stops the run): ER
visits and service volume (siblings), payment, service users, the
enrollment context, the beneficiary mix and the PQI preventable-admission
rates. ``num_om_beneficiaries`` (BENES_OM_CNT) is **not** served: it is the
denominator of the siblings' per-capita and per-1,000 figures, not of this
rate, so it fits no membership criterion here.

Key metric (§4c): ``readmission_rate``, ``proportion`` (0-1; max 0.4167),
CMS's published figure, never recomputed. Methods paper ("Utilization
Measures"): the number of readmissions within 30 days of discharge divided by
the total number of admissions where the beneficiary was discharged alive;
data dictionary: readmissions within 30 days of an acute hospital stay during
the calendar year, "regardless of whether the readmission was planned or
unplanned". All-cause and not risk-adjusted (the file has no adjusted
figure). **Numerator only:** CMS publishes the readmission count
(``metric_component: numerator``) but not the admissions it divides by, and
none is derived or served (the platform rule for an unpublished
denominator). So MCP ``aggregate(weighted_rate)`` refuses, Data Talk's
analysis falls back to WLS on the published rates, and no ``pooled_rates``
is declared; ``usage`` says a several-county rate cannot be computed here.
This run checks on every published cell that the count really is the rate's
numerator: some whole number of admissions ``n`` gives
``num_readmissions / n`` within the rate's 4-decimal rounding (stops
otherwise; the admissions are never written anywhere).

Judgment calls (2026-10-28, non-interactive batch; evidence from the
2014-2024 release):

- **State age brackets kept** as ``age_bracket`` (``all``, ``under_65``,
  ``65_plus``), Georgia's rows only, as in ``medicare_spending_per_capita``
  (``medicare_service_utilization`` drops them): the readmission rate differs
  sharply by age (2024: 26.2% under 65, 17.4% at 65 and over), the ``all``
  total keeps every pinned query and county comparison unchanged, and the
  brackets partition ``all`` (readmissions exactly; the ``all`` rate lies
  between the bracket rates; both checked).
- **Suppression is on the readmission count.** The dictionary suppresses a
  figure built on fewer than 11 beneficiaries or users; here the count and
  the rate are ``*`` together on 38 county rows (small counties; Taliaferro
  in seven years) and every published count is at least 11, so a NULL means
  the county had too few readmissions to publish (possibly none). Inherited
  as is: never filled in from Georgia minus the other counties. Georgia's
  rows are never suppressed.
- **Georgia minus its counties is never computed into prose or the
  manifest** for readmissions: with counties suppressed it would come close
  to revealing them. Only the beneficiary gap (the helper's
  ``state_row_sentence`` check, GA-UNKNOWN under 11) is noted, and a hard
  check confirms Georgia's count is at least the published counties' sum.
- ``year`` is the calendar year of the first (index) hospital stay (the
  dictionary's reference period); its description is this topic's own, the
  other key declarations are the helper's (``age_bracket`` reworded for
  counts and rates).

Conventions (``src/etl/health/CLAUDE.md``): key columns ``year``,
``county_fips``, ``tract_geoid`` (always NULL), ``age_bracket``; state rows
(``county_fips`` NULL) and county rows, ``states.parquet`` /
``counties.parquet``. GA-UNKNOWN 13000 (fully suppressed) is dropped and
recorded. CMS's ``NA`` (not produced) occurs in neither column (checked; the
null_meaning says so). A 0 never occurs (CMS suppresses counts under 11), so
``zero_is_real`` stays at its default.

Dedup tie-break: a documented no-op. The helper asserts (YEAR, BENE_GEO_CD,
BENE_AGE_LVL) unique and each year's rows complete; ``sort_col`` is the key
metric (a published rate would beat a NULL) were a key ever repeated.

§4b masks: none. Every value is a number or a marker (anything else stops the
run), every rate is within [0, 1] and every count at least 11; the extremes
are conceivable and kept (Baker County 2023: 20 readmissions, 0.4167; Dooly
County 2024: 11, 0.0866).

Quality checks authored (§15b): count and rate suppressed together; a
published count is at least 11; the count and rate agree (a whole number of
admissions); Georgia's rows never suppressed; the age brackets' readmissions
add up to ``all`` and the ``all`` rate lies between theirs; Georgia's count
at least the published counties' sum; plus the helper's shared checks (years
within the release, no tract rows, every county every year, Georgia's three
age rows every year, brackets state-only). One cross-check needs another
family's columns and runs in the transform only (noted, a breach warns):
readmissions never exceed the place's inpatient stays.

Usage:
    uv run python -m src.etl.health.cms.medicare_readmissions.transform
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict
from decimal import ROUND_HALF_UP, Decimal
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

TOPIC = "medicare_readmissions"
BRONZE_DIR = gv.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/medicare_readmissions")
# Georgia's <65 / >=65 rows are served as age_bracket (state rows only).
KEEP_AGE_BRACKETS = True

AGE = gv.AGE_COLUMN
KEY_METRIC = "readmission_rate"
NUMERATOR = "num_readmissions"

# =============================================================================
# 2. Source columns
# =============================================================================

# Gold column -> CMS column. gv.source_column checks each exists, and
# readmission_sources() that no other readmission column was added.
SOURCE_COLUMNS: dict[str, str] = {
    KEY_METRIC: "ACUTE_HOSP_READMSN_PCT",
    NUMERATOR: "ACUTE_HOSP_READMSN_CNT",
}
FAMILY_PATTERN = re.compile(r"ACUTE_HOSP_READMSN_.*")

# Every other source column, by family (the shared structure doc's
# Measure-Family Assessment). Classified by rule so a new or renamed CMS
# column that fits no rule stops the run instead of staying silently in
# bronze. Checked in order; the first match wins (ER before the per-1,000
# volume rule, which would otherwise take ER_VISITS_PER_1000_BENES).
_ENROLLMENT = {
    "BENES_TOTAL_CNT",
    "BENES_WTH_PTAPTB_CNT",
    gv.OM_BENEFICIARIES_SOURCE,
    "BENES_MA_CNT",
    "MA_PRTCPTN_RATE",
}
FAMILY_RULES: list[tuple[str, re.Pattern]] = [
    ("er_visits_medicare_er_visits", re.compile(r".*ER_VISITS.*")),
    (
        "service_volume_medicare_service_utilization",
        re.compile(r".+_PER_1000_BENES"),
    ),
    (
        "original_medicare_beneficiary_mix",
        re.compile(r"BENE_(AVG_AGE|FEML_PCT|MALE_PCT|RACE_[A-Z]+_PCT|DUAL_PCT)"),
    ),
    ("payment_medicare_spending_per_capita", re.compile(r".*_MDCR_.*|TOT_PBPMT_.*")),
    ("service_users_not_built", re.compile(r"BENES_.+_(CNT|PCT)")),
    (
        "pqi_preventable_admissions_separate_family_state_rows_only",
        re.compile(r"PQI.*"),
    ),
]
# The inpatient stays rate (utilization family), read only for a
# plausibility note: readmissions are inpatient stays themselves.
IP_STAYS_SOURCE = "IP_CVRD_STAYS_PER_1000_BENES"

# =============================================================================
# 3. Gold schema
# =============================================================================

KEY_COLUMNS = gv.key_columns(KEEP_AGE_BRACKETS)
METRIC_COLUMNS = [KEY_METRIC, NUMERATOR]
STANDARD_COLUMNS = [*KEY_COLUMNS, *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES: dict[str, pl.DataType] = {
    **gv.key_types(KEEP_AGE_BRACKETS),
    KEY_METRIC: pl.Float64,
    NUMERATOR: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = list(KEY_COLUMNS)

# CMS publishes the rate to 4 decimals: the true ratio lies within half a
# unit of the last place. EPS absorbs float error at the interval's ends.
RATE_HALF_STEP = 0.00005
EPS = 1e-6
# The same two numbers as SQL literals (Python prints them as 5e-05, 1e-06).
RATE_HALF_STEP_SQL = f"{RATE_HALF_STEP:.5f}"
EPS_SQL = f"{EPS:.6f}"
# The 'all' rate lies between the two bracket rates up to their rounding.
BETWEEN_TOLERANCE = 0.0001
# Data Talk's narrator keeps limitations up to the last full stop before this
# character (src/datatalk/answerer._truncate_at_sentence, which also needs
# that stop past half of it): the first LEAD_SENTENCES (Original Medicare
# only, the Medicare Advantage share, all-cause and unadjusted, suppression)
# must end before it.
DATATALK_LIMITATIONS_CUT = 500
LEAD_SENTENCES = 5

# =============================================================================
# 4. Source columns and reading
# =============================================================================


def readmission_sources(headers: list[str]) -> dict[str, str]:
    """Gold column -> CMS column; rename coverage (§4.1).

    The release's readmission columns must be exactly SOURCE_COLUMNS: an
    unmatched one would silently stay in bronze, a missing one would NULL a
    gold column.
    """
    sources = {
        gold: gv.source_column(src, headers) for gold, src in SOURCE_COLUMNS.items()
    }
    published = {c for c in headers if FAMILY_PATTERN.fullmatch(c)}
    if published != set(sources.values()):
        raise ValueError(
            "readmission columns not matched: unmatched "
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


def select_family(keyed: pl.DataFrame, sources: dict[str, str]) -> pl.DataFrame:
    """The gold keys, the county name (for the prose) and the two CMS columns."""
    return keyed.select(
        *KEY_COLUMNS,
        "detail_level",
        pl.col("BENE_GEO_DESC").str.strip_prefix("GA-").alias("_place"),
        *[pl.col(src).alias(gold) for gold, src in sources.items()],
    )


# =============================================================================
# 5. Cross-checks (hard failures unless noted)
# =============================================================================


def check_suppression(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Count and rate are suppressed together; a published count is >= 11;
    Georgia's rows are never suppressed."""
    split = df.filter(pl.col(KEY_METRIC).is_null() != pl.col(NUMERATOR).is_null())
    small = df.filter(pl.col(NUMERATOR) < gv.MIN_CELL)
    state_null = df.filter(
        (pl.col("detail_level") == "state") & pl.col(KEY_METRIC).is_null()
    )
    manifest.add_note(
        "suppression_consistency",
        {
            "count_and_rate_suppressed_apart": split.height,
            "published_counts_below_min_cell": small.height,
            "smallest_published_count": int(df[NUMERATOR].min()),
            "state_rows_suppressed": state_null.height,
        },
    )
    if split.height or small.height or state_null.height:
        raise ValueError(
            f"{split.height} rows with count and rate suppressed apart, "
            f"{small.height} published counts under {gv.MIN_CELL}, "
            f"{state_null.height} suppressed Georgia rows"
        )


def check_count_matches_rate(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """The count is the rate's numerator: some whole number of admissions n
    has num_readmissions / n within the rate's 4-decimal rounding.

    n lies in [count / (rate + half step), count / (rate - half step)]; an
    interval holding no integer means count and rate disagree. Only the
    pass/fail tally is noted: the admissions are not published and never
    written anywhere.
    """
    cells = df.filter(pl.col(KEY_METRIC).is_not_null())
    if (cells[KEY_METRIC] <= RATE_HALF_STEP).any():
        raise ValueError("a published rate is too small to check against its count")
    num = pl.col(NUMERATOR).cast(pl.Float64)
    lo = num / (pl.col(KEY_METRIC) + RATE_HALF_STEP)
    hi = num / (pl.col(KEY_METRIC) - RATE_HALF_STEP)
    bad = cells.filter((hi + EPS).floor() < (lo - EPS).ceil())
    manifest.add_note(
        "count_matches_rate_check",
        {
            "check": (
                "a whole number of admissions n gives num_readmissions / n "
                "within the rate's 4-decimal rounding"
            ),
            "cells_checked": cells.height,
            "cells_without_a_whole_admissions_count": bad.height,
        },
    )
    if bad.height:
        raise ValueError(
            f"{bad.height} rates do not fit their readmission counts: "
            f"{bad.select(*NATURAL_KEYS, KEY_METRIC, NUMERATOR).head(5)}"
        )


def _state_brackets(df: pl.DataFrame) -> pl.DataFrame:
    """Georgia's rows pivoted: one row per year, '<metric>|<bracket>' columns."""
    return (
        df.filter(pl.col("detail_level") == "state")
        .group_by("year")
        .agg(
            *[
                pl.col(c).filter(pl.col(AGE) == a).first().alias(f"{c}|{a}")
                for c in METRIC_COLUMNS
                for a in gv.AGE_VALUES
            ]
        )
        .sort("year")
    )


def check_age_partition(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Under 65 + 65 and over = all for readmissions (exactly), and the 'all'
    rate lies between the two bracket rates (it pools them)."""
    all_, under, over = gv.AGE_VALUES
    wide = _state_brackets(df)
    count_off = wide.filter(
        pl.col(f"{NUMERATOR}|{all_}")
        != pl.col(f"{NUMERATOR}|{under}") + pl.col(f"{NUMERATOR}|{over}")
    )
    lo = pl.min_horizontal(f"{KEY_METRIC}|{under}", f"{KEY_METRIC}|{over}")
    hi = pl.max_horizontal(f"{KEY_METRIC}|{under}", f"{KEY_METRIC}|{over}")
    rate_off = wide.filter(
        (pl.col(f"{KEY_METRIC}|{all_}") < lo - BETWEEN_TOLERANCE)
        | (pl.col(f"{KEY_METRIC}|{all_}") > hi + BETWEEN_TOLERANCE)
    )
    manifest.add_note(
        "age_bracket_partition",
        {
            "years": wide.height,
            "years_counts_not_adding_up": count_off.height,
            "years_all_rate_outside_brackets": rate_off.height,
        },
    )
    if count_off.height or rate_off.height or wide.height != df["year"].n_unique():
        raise ValueError(
            f"age brackets do not partition 'all': counts {count_off}, rates {rate_off}"
        )


def check_state_vs_counties(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Georgia's readmissions are at least its published counties' sum.

    Pass/fail only: Georgia minus the counties includes the suppressed
    counties, so no figure of it is noted or printed.
    """
    county = (
        df.filter(pl.col("detail_level") == "county")
        .group_by("year")
        .agg(pl.col(NUMERATOR).sum().alias("_counties"))
    )
    state = df.filter(
        (pl.col("detail_level") == "state") & (pl.col(AGE) == gv.AGE_ALL)
    ).select("year", NUMERATOR)
    joined = state.join(county, on="year", how="inner")
    below = joined.filter(pl.col(NUMERATOR) < pl.col("_counties"))
    manifest.add_note(
        "state_at_least_published_counties",
        {"years_checked": joined.height, "years_state_below_counties": below.height},
    )
    if below.height or joined.height != df["year"].n_unique():
        raise ValueError(
            "Georgia's readmissions below its counties' sum in "
            f"{below['year'].to_list()}"
        )


def check_inpatient_stays(
    df: pl.DataFrame, keyed: pl.DataFrame, manifest: TransformManifest
) -> None:
    """Noted, not a hard check: readmissions are inpatient stays, so a place's
    readmissions never exceed its inpatient stays (IP stays per 1,000 x
    beneficiaries / 1,000; utilization family, not served). A breach warns."""
    stays = keyed.select(
        *KEY_COLUMNS,
        (
            pl.col(IP_STAYS_SOURCE).cast(pl.Float64, strict=False)
            * pl.col(gv.OM_BENEFICIARIES_SOURCE).cast(pl.Float64, strict=False)
            / 1000.0
        ).alias("_ip_stays"),
    )
    joined = df.join(stays, on=KEY_COLUMNS, how="left", nulls_equal=True)
    if joined.height != df.height:
        raise ValueError("inpatient stays join changed the row count")
    both = joined.filter(
        pl.col(NUMERATOR).is_not_null() & pl.col("_ip_stays").is_not_null()
    )
    above = both.filter(pl.col(NUMERATOR) > pl.col("_ip_stays").round(0))
    share = both.select((pl.col(NUMERATOR) / pl.col("_ip_stays")).max()).item()
    manifest.add_note(
        "readmissions_vs_inpatient_stays",
        {
            "cells_compared": both.height,
            "readmissions_above_inpatient_stays": above.height,
            "max_readmissions_per_inpatient_stay": round(float(share), 4),
        },
    )
    if above.height:
        logger.warning(f"{above.height} places with more readmissions than IP stays")


# =============================================================================
# 6. Facts for the prose (data-derived)
# =============================================================================


def state_facts(df: pl.DataFrame, keyed: pl.DataFrame) -> dict:
    """Georgia's rates (first and last year, by bracket) and its Original
    Medicare population (all ages and under 65), first and last year."""
    wide = _state_brackets(df)
    first, last = wide.row(0, named=True), wide.row(-1, named=True)
    om = (
        keyed.filter(pl.col("detail_level") == "state")
        .select(
            "year",
            AGE,
            pl.col(gv.OM_BENEFICIARIES_SOURCE).cast(pl.Int64, strict=True).alias("om"),
        )
        .sort("year")
    )

    def om_of(year: int, bracket: str) -> int:
        row = om.filter((pl.col("year") == year) & (pl.col(AGE) == bracket))
        return int(row["om"].item())

    all_, under, over = gv.AGE_VALUES
    facts = {"first_year": int(first["year"]), "last_year": int(last["year"])}
    for tag, row in (("first", first), ("last", last)):
        for bracket in gv.AGE_VALUES:
            facts[f"{tag}_rate_{bracket}"] = float(row[f"{KEY_METRIC}|{bracket}"])
        facts[f"{tag}_readmissions"] = int(row[f"{NUMERATOR}|{all_}"])
        facts[f"{tag}_om"] = om_of(int(row["year"]), all_)
        facts[f"{tag}_om_{under}"] = om_of(int(row["year"]), under)
    if not facts[f"last_rate_{under}"] > facts[f"last_rate_{over}"]:
        raise ValueError(
            "the under-65 rate is no longer the higher: re-check the prose"
        )
    if not facts["last_om"] < facts["first_om"]:
        raise ValueError("Georgia's Original Medicare population no longer shrank")
    return facts


def suppression_facts(df: pl.DataFrame, counts: pl.DataFrame) -> dict:
    """Suppressed county rows: total, per year, the counties most often hit."""
    suppressed = df.filter(pl.col(KEY_METRIC).is_null())
    by_county = (
        suppressed.group_by("_place")
        .len()
        .sort(["len", "_place"], descending=[True, False])
    )
    return {
        "county_rows": suppressed.height,
        "counties": by_county.height,
        "by_year": {
            str(y): int(n)
            for y, n in suppressed.group_by("year").len().sort("year").iter_rows()
        },
        "top": [
            (str(r["_place"]), int(r["len"]))
            for r in by_county.head(3).iter_rows(named=True)
        ],
        "not_produced": int(counts["not_produced"].sum()),
    }


# =============================================================================
# 7. Contract
# =============================================================================


def _pct1(x: float) -> str:
    """0.1735 -> '17.4%%': one decimal, rounded half up from CMS's 4-decimal
    figure (as Data Talk rounds percents; float formatting would give 17.3).
    The contract prose escapes a literal %."""
    pct = (Decimal(str(x)) * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{pct}%%"


def _fmt(x: float) -> str:
    return f"{x:,.0f}"


def _top_counties(top: list[tuple[str, int]]) -> str:
    """[('Taliaferro', 7), ('Chattahoochee', 6)] -> 'Taliaferro in 7 years,
    Chattahoochee 6'."""
    (name, n), *rest = top
    return ", ".join([f"{name} in {n} years", *(f"{c} {k}" for c, k in rest)])


# The helper's POPULATION_SENTENCE names num_om_beneficiaries, a column this
# table does not serve: the same definition, for the hospital stays counted.
POPULATION_SENTENCE = (
    "Who is covered: CMS counts the hospital stays of beneficiaries with Part "
    "A, Part B and Original Medicare for every month they were entitled, new "
    "enrollees and people who died during the year included; anyone in "
    "Medicare Advantage at any point in the year, or with Part A or Part B "
    "alone, is left out."
)


def build_limitations(
    release: gv.Release,
    ma: gv.MedicareAdvantageFacts,
    om_gap: dict,
    facts: dict,
    supp: dict,
) -> str:
    # Data Talk keeps only the sentences ending before character 500: Original
    # Medicare only, the Medicare Advantage share, all-cause and unadjusted,
    # counts falling with Original Medicare, and suppression first
    # (LEAD_SENTENCES, checked below).
    _, under, over = gv.AGE_VALUES
    last = facts["last_year"]
    parts = [
        gv.ORIGINAL_MEDICARE_LEAD,
        gv.ma_share_sentence(ma),
        "All-cause (planned or not), not risk-adjusted.",
        "Counts fall as Original Medicare shrinks: compare years by the rate.",
        "Small counties may be NULL.",
        "readmission_rate is CMS's figure: readmissions within 30 days of "
        "discharge from an acute care hospital stay divided by the admissions "
        "where the patient was discharged alive. CMS does not publish those "
        "admissions, so no combined rate for several counties can be computed "
        "here (never average county rates).",
        f"{NUMERATOR} counts readmissions, not people.",
        "Counted by where beneficiaries live, not where they were treated: "
        "these are not CMS's hospital readmission measures (Care Compare, the "
        "Hospital Readmissions Reduction Program), which count only unplanned "
        "readmissions, are risk-adjusted and are reported by hospital, for "
        "specific conditions or hospital-wide.",
        "Georgia's Original Medicare population shrank as Medicare Advantage "
        f"grew ({_fmt(facts['first_om'])} beneficiaries in "
        f"{facts['first_year']}, {_fmt(facts['last_om'])} in {last}; under "
        f"65, {_fmt(facts[f'first_om_{under}'])} and "
        f"{_fmt(facts[f'last_om_{under}'])}), so a change over time can "
        "reflect who remains in Original Medicare as well as care; the "
        "readmission counts fall with it, so compare years by the rate.",
        "Beneficiaries under 65 (entitled by disability or end-stage renal "
        "disease) are readmitted more often: in "
        f"{last}, {_pct1(facts[f'last_rate_{under}'])} under 65 and "
        f"{_pct1(facts[f'last_rate_{over}'])} at 65 and over in Georgia. "
        "age_bracket 'under_65' and '65_plus' exist for Georgia only; county "
        "rows are 'all'.",
        POPULATION_SENTENCE,
        gv.SUPPRESSION_SENTENCE
        + " CMS suppresses the count and the rate together where a county had "
        "too few readmissions (every published count is at least "
        f"{gv.MIN_CELL}): {supp['county_rows']} county rows in this release, "
        f"in {supp['counties']} small counties (most often "
        + _top_counties(supp["top"])
        + "); Georgia's rows are never suppressed.",
        gv.UNKNOWN_COUNTY_SENTENCE,
        gv.state_row_sentence(om_gap)
        + " The county readmission counts also leave out suppressed counties, "
        "so they never add up to more than Georgia's.",
        gv.release_sentence(release),
        "tract_geoid is always NULL.",
    ]
    text = " ".join(parts)
    _check_lead(parts, text)
    return text


def _check_lead(parts: list[str], text: str) -> None:
    """Data Talk's cut (the last '.' before the limit, past half of it) keeps
    the whole lead and falls at a sentence end, not a decimal point."""
    lead = " ".join(parts[:LEAD_SENTENCES]).replace("%%", "%")
    served = text.replace("%%", "%")
    dot = served[:DATATALK_LIMITATIONS_CUT].rfind(".")
    if (
        len(lead) >= DATATALK_LIMITATIONS_CUT
        or dot + 1 < len(lead)
        or dot <= DATATALK_LIMITATIONS_CUT // 2
        or served[dot + 1 : dot + 2] not in ("", " ")
    ):
        raise ValueError(
            f"limitations lead is {len(lead)} characters, or Data Talk's cut "
            f"before character {DATATALK_LIMITATIONS_CUT} falls mid-sentence: "
            "shorten the lead"
        )


def build_usage() -> str:
    return (
        "Star-schema fact table at state and county grain: state rows have "
        "county_fips NULL, county rows join the counties dimension on "
        "county_fips; tract_geoid is always NULL. Pin age_bracket = 'all' to "
        "compare places (county rows are 'all' only; 'under_65' and "
        "'65_plus' are Georgia's own rows, and they add up to 'all'). Compare "
        f"places and years with {KEY_METRIC}, CMS's published share "
        "(readmissions / admissions where the patient was discharged alive); "
        f"{NUMERATOR} is its numerator and follows the size of the Original "
        "Medicare population. A combined rate for several counties would be "
        "SUM(readmissions) / SUM(admissions), and CMS does not publish the "
        "admissions: it cannot be computed from this table, so never average "
        "or add county rates; for Georgia use the state row. The counties' "
        f"{NUMERATOR} never add up to more than Georgia's (they leave out "
        "suppressed counties and beneficiaries CMS places in no county): "
        "never fill a suppressed county in as Georgia minus the others. Read "
        "directly with DuckDB "
        "over Parquet."
    )


def build_key_columns(release: gv.Release) -> list[dict]:
    """The helper's key declarations, with this topic's year and age wording."""
    cols = gv.key_column_declarations(release, KEEP_AGE_BRACKETS)
    if [c["name"] for c in cols] != KEY_COLUMNS:
        raise ValueError("helper key declarations changed order")
    cols[0] = {
        **cols[0],
        "description": (
            "Calendar year of the first (index) hospital stay, "
            f"{release.first_year}-{release.last_year} (CMS's {release.label} "
            "release): CMS counts readmissions within 30 days of acute "
            "hospital stays during the year."
        ),
    }
    cols[-1] = {
        **cols[-1],
        "description": (
            "Beneficiary age group (CMS BENE_AGE_LVL): 'all' (every age), "
            "'under_65' (entitled by disability or end-stage renal disease) "
            "and '65_plus'. CMS publishes the two brackets for Georgia only; "
            "county rows are 'all'. The brackets partition 'all': their "
            "readmissions add up to it exactly and its rate lies between "
            "theirs. Pin 'all' to compare places."
        ),
    }
    return cols


def build_columns(release: gv.Release, facts: dict, null_meaning: str) -> list[dict]:
    return [
        *build_key_columns(release),
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "label": "30-Day Readmission Rate",
            "example": facts[f"last_rate_{gv.AGE_ALL}"],
            "null_meaning": null_meaning,
            "short_description": (
                "Hospital readmissions within 30 days as a share of hospital "
                "admissions, all causes (Original Medicare)."
            ),
            "description": (
                "CMS's all-cause 30-day hospital readmission rate "
                "(ACUTE_HOSP_READMSN_PCT, as published, 4 decimals, 0-1): "
                "inpatient readmissions within 30 days of discharge from an "
                "acute care hospital stay during the year, divided by the "
                "admissions where the beneficiary was discharged alive (CMS "
                "methods paper). All-cause: planned and unplanned readmissions "
                "both count. Not adjusted for patients' health or risk, and not "
                "CMS's hospital-level readmission measure (Care Compare). For "
                "the place's Original Medicare (fee-for-service) beneficiaries "
                "only. CMS does not publish the admissions, so a rate for "
                "several counties cannot be computed here: never average "
                "county rates; use the Georgia row for the state."
            ),
        },
        {
            "name": NUMERATOR,
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "label": "Readmissions",
            "example": facts["last_readmissions"],
            "null_meaning": null_meaning,
            "description": (
                "Inpatient readmissions within 30 days of discharge from an "
                "acute care hospital stay during the year, planned or "
                "unplanned (CMS ACUTE_HOSP_READMSN_CNT): readmissions, not "
                "people (one person can be readmitted more than once). The "
                f"numerator of {KEY_METRIC}; the admissions it divides by are "
                "not published. It follows the size of the place's Original "
                "Medicare population, which shrank as Medicare Advantage grew: "
                "compare places and years by the rate."
            ),
        },
    ]


def build_quality_checks(release: gv.Release) -> list[dict]:
    return [
        *_suppression_quality_checks(),
        *_consistency_quality_checks(),
        *gv.shared_quality_checks(release, KEEP_AGE_BRACKETS),
    ]


def _suppression_quality_checks() -> list[dict]:
    """Co-suppression, the published-count floor, Georgia never suppressed."""
    return [
        {
            "name": "count_and_rate_suppressed_together",
            "description": (
                "CMS suppresses the readmission count and rate together: one "
                "is NULL exactly when the other is."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({KEY_METRIC} IS NULL)"
                f" <> ({NUMERATOR} IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": f"{NUMERATOR}_at_least_{gv.MIN_CELL}",
            "description": (
                f"CMS suppresses figures built on fewer than {gv.MIN_CELL}, so "
                f"a published readmission count is at least {gv.MIN_CELL}."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {NUMERATOR} < {gv.MIN_CELL}"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_rows_never_suppressed",
            "description": (
                "Georgia's rows (every age bracket) are published every year."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL"
                f" AND ({KEY_METRIC} IS NULL OR {NUMERATOR} IS NULL)"
            ),
            "mustBe": 0,
        },
    ]


def _consistency_quality_checks() -> list[dict]:
    """Count vs rate, the age partition, Georgia vs its counties."""
    all_, under, over = gv.AGE_VALUES

    def pivot(col: str, bracket: str) -> str:
        return f"MAX(CASE WHEN {AGE} = '{bracket}' THEN {col} END)"

    return [
        {
            "name": "count_and_rate_agree",
            "description": (
                f"{NUMERATOR} is the rate's numerator: some whole number of "
                f"admissions n gives {NUMERATOR} / n within the rate's "
                "4-decimal rounding (n between count / (rate + 0.00005) and "
                "count / (rate - 0.00005))."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL"
                f" AND {NUMERATOR} IS NOT NULL"
                f" AND ({KEY_METRIC} <= {RATE_HALF_STEP_SQL}"
                f" OR FLOOR({NUMERATOR} / ({KEY_METRIC} - {RATE_HALF_STEP_SQL})"
                f" + {EPS_SQL}) < CEIL({NUMERATOR} / ({KEY_METRIC}"
                f" + {RATE_HALF_STEP_SQL}) - {EPS_SQL}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "age_brackets_add_up_to_all",
            "description": (
                "Georgia's under-65 and 65-and-over readmissions add up to "
                "'all' exactly, and the 'all' rate lies between the two "
                f"bracket rates (within {BETWEEN_TOLERANCE} for rounding)."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year,"
                f" {pivot(NUMERATOR, all_)} AS n_all,"
                f" {pivot(NUMERATOR, under)} AS n_under,"
                f" {pivot(NUMERATOR, over)} AS n_over,"
                f" {pivot(KEY_METRIC, all_)} AS r_all,"
                f" {pivot(KEY_METRIC, under)} AS r_under,"
                f" {pivot(KEY_METRIC, over)} AS r_over"
                " FROM {object} WHERE county_fips IS NULL GROUP BY year)"
                " WHERE n_all <> n_under + n_over"
                f" OR r_all < LEAST(r_under, r_over) - {BETWEEN_TOLERANCE}"
                f" OR r_all > GREATEST(r_under, r_over) + {BETWEEN_TOLERANCE}"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_at_least_published_counties",
            "description": (
                "Georgia's readmissions (all ages) are never below the sum of "
                "its published counties' (the counties are part of the state; "
                "suppressed counties and GA-UNKNOWN only add to it)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year,"
                f" SUM({NUMERATOR}) FILTER (WHERE county_fips IS NULL"
                f" AND {AGE} = '{all_}') AS state,"
                f" SUM({NUMERATOR}) FILTER (WHERE county_fips IS NOT NULL) AS counties"
                " FROM {object} GROUP BY year) WHERE state < counties"
            ),
            "mustBe": 0,
        },
    ]


def emit_contract(
    release: gv.Release,
    ma: gv.MedicareAdvantageFacts,
    om_gap: dict,
    facts: dict,
    supp: dict,
) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    _, under, over = gv.AGE_VALUES
    null_meaning = (
        "Suppressed by CMS ('*', with the count and the rate together): the "
        "county had too few readmissions to publish (CMS hides figures built "
        f"on fewer than {gv.MIN_CELL}; every published count is at least "
        f"{gv.MIN_CELL}), possibly none. {supp['county_rows']} county rows in "
        "this release; never Georgia's rows. Never filled in from Georgia "
        "minus the other counties. "
        + (
            "CMS's 'NA' (not produced) never occurs in this column."
            if supp["not_produced"] == 0
            else f"Or not produced by CMS ('NA'): {supp['not_produced']} cells."
        )
    )
    last = facts["last_year"]
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "How often Original Medicare (fee-for-service) beneficiaries in "
            f"Georgia and each of its {gv.NUM_GEORGIA_COUNTIES} counties go "
            "back into the hospital within 30 days of leaving it: CMS's "
            "all-cause 30-day hospital readmission rate (readmissions divided "
            "by acute hospital admissions where the patient was discharged "
            "alive) and the number of readmissions, by where beneficiaries "
            "live. Statewide, the rate was "
            f"{_pct1(facts[f'first_rate_{gv.AGE_ALL}'])} in "
            f"{facts['first_year']} and {_pct1(facts[f'last_rate_{gv.AGE_ALL}'])} "
            f"in {last} ({_pct1(facts[f'last_rate_{under}'])} under 65, "
            f"{_pct1(facts[f'last_rate_{over}'])} at 65 and over). "
            f"{release.first_year}-{release.last_year}, from CMS's Medicare "
            "Geographic Variation public use file. Medicare Advantage members "
            f"are not counted ({round(ma.state_ma_rate * 100):.0f}%% of "
            f"Georgia's beneficiaries with Part A and B in {ma.year})."
        ),
        title="Medicare 30-Day Hospital Readmissions (CMS)",
        summary=(
            "All-cause 30-day hospital readmission rate (readmissions as a "
            "share of admissions), Original Medicare, Georgia and its counties."
        ),
        columns=build_columns(release, facts, null_meaning),
        source=gv.source_citation(release),
        source_url=gv.SOURCE_URL,
        update_frequency="annual",
        year_range=(release.first_year, release.last_year),
        limitations=build_limitations(release, ma, om_gap, facts, supp),
        usage=build_usage(),
        quality_checks=build_quality_checks(release),
        # CMS's '*' is NULL; a 0 never occurs (counts under 11 are '*').
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "hospital readmissions",
                "readmitted patients",
                "back in hospital",
                "repeat hospital stays",
                "hospital bounce-backs",
                "30-day returns",
                "medicare readmission",
            ],
            "es": [
                "reingresos hospitalarios",
                "readmisiones",
                "volver al hospital",
                "regreso al hospital",
                "reingreso en 30 días",
                "reingresos a hospitales",
                "pacientes de medicare readmitidos",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def build_gold(manifest: TransformManifest):
    """Read, key, select, type and check; collision guard, dedup, nulling."""
    raw, release = gv.read_geographic_variation(manifest, BRONZE_DIR)
    sources = readmission_sources(release.headers)
    manifest.add_note(
        "source_columns_not_in_gold",
        source_columns_not_in_gold(release.headers, set(sources.values())),
    )
    keyed = gv.add_keys(raw, manifest, keep_age_brackets=KEEP_AGE_BRACKETS)
    typed, counts = gv.cast_values(
        select_family(keyed, sources),
        {KEY_METRIC: pl.Float64, NUMERATOR: pl.Int64},
        manifest,
        note_key="source_markers",
        by=["detail_level"],
    )
    check_suppression(typed, manifest)
    check_count_matches_rate(typed, manifest)
    check_age_partition(typed, manifest)
    check_state_vs_counties(typed, manifest)
    check_inpatient_stays(typed, keyed, manifest)
    supp = suppression_facts(typed, counts)

    combined = pl.concat(
        harmonize_columns(
            [typed.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        diagnostic_cols=["county_fips", AGE],
    )
    # Tie-break: a no-op by construction (the helper asserts one bronze row
    # per year x place x age level); were a key repeated, keep the published
    # rate over a NULL, then the larger.
    combined = deduplicate_by_levels(
        combined, gv.dedup_keys(KEEP_AGE_BRACKETS), sort_col=KEY_METRIC
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined, keyed, release, supp


def om_beneficiaries_gap(keyed: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Georgia minus its counties in Original Medicare beneficiaries (manifest
    only), for gv.state_row_sentence's 'a handful' check. The count is not
    served here (it is not this rate's denominator)."""
    om = keyed.select(
        "year",
        AGE,
        "detail_level",
        pl.col(gv.OM_BENEFICIARIES_SOURCE)
        .cast(pl.Int64, strict=True)
        .alias(gv.NUM_OM_BENEFICIARIES),
    )
    return gv.note_state_vs_counties(om, gv.NUM_OM_BENEFICIARIES, manifest)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    combined, keyed, release, supp = build_gold(manifest)
    # No §4b mask: nothing is impossible on its scale (module docstring); the
    # cross-checks above stop the run if that changes.
    ma = gv.medicare_advantage_facts(keyed)
    manifest.add_note("medicare_advantage_facts", asdict(ma))
    om_gap = om_beneficiaries_gap(keyed, manifest)
    facts = state_facts(combined, keyed)
    manifest.add_note("state_facts", facts)
    manifest.add_note("suppression_facts", supp)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", AGE])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract(release, ma, om_gap, facts, supp)

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()
