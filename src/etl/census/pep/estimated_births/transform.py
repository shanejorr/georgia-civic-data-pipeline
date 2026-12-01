"""Transform the PEP Vintage 2025 county totals file into estimated births.

One row per estimate year x geography (state + county) carrying the Census
Bureau's estimate of births (``BIRTHS{Y}``) and the published births per
1,000 residents (``RBIRTH{Y}``, the key metric).

Shared bronze: this topic has no bronze directory of its own. Its
``topic-status.yaml`` entry names ``census/pep/net_international_migration``,
whose pinned national file also carries every other component of change; the
births/deaths columns are profiled in that directory's
``bronze-data-structure.md`` ("Addendum (2026-10-24): births, deaths and
natural change (H4)"). The file is read in place, never copied or modified,
and the pin (vintage, filename, URL) is imported from that topic's
``download.py`` so the two transforms can never read different vintages.

Measure-family verdict (§2a, from the addendum's family table): this is
family 1 of the source - births during the estimate year. The rate is a
same-event variant of the count (criterion 4). Deaths are a different event (the
sibling topic ``census/pep/deaths``), natural change is births minus deaths
(a net of two events, not built), and every other column family (migration,
residuals, population totals, group quarters) stays out.

Conventions (src/etl/census/CLAUDE.md "Non-ACS sub_topics" + the addendum):

- ONE pinned vintage. Every PEP vintage restates the whole series, so the
  transform reads exactly the pinned Vintage 2025 file - never a ``co-est*``
  glob - and names the vintage in the contract. A new vintage replaces this
  gold wholesale; it never appends.
- ``year`` = estimate year: Y covers July 1, Y-1 to June 30, Y. ``BIRTHS2020``
  is the partial April 1 - June 30, 2020 period (29,838 Georgia births vs
  ~121,000-126,000 in full years) with no published rate, and is dropped;
  2021-2025 are served.
- Detail levels: state (``SUMLEV`` 040, ``COUNTY`` 000) and county
  (``SUMLEV`` 050) only. ``district_code`` and ``tract_geoid`` are NULL on
  every row - the source has no sub-county geography.
- All-Utf8 read (``infer_schema_length=0``) so the zero-padded FIPS codes
  survive; ``utf8-lossy`` because the national file carries one Latin-1 byte
  ("Dona Ana County", New Mexico) that the Georgia filter drops anyway.
- Metric casts use ``strict=True`` deliberately (same rationale as the
  net_international_migration and ACS transforms): the source is verified
  all-numeric with no suppression markers, so a non-numeric cell is schema
  drift and must hard-fail rather than silently NULL.
- Key metric + components (§4c): the per-1,000 rate (``rate_per_population``)
  is the headline, and ``num_births`` is tagged its ``numerator`` ALONE; no
  denominator column is served (the same decision as the sibling
  ``census/pep/deaths``). The rate's denominator (the mean of the two July 1
  ``POPESTIMATE`` values bracketing the period) is not a column in the
  source - §4c flags only published components - and two consumers would
  mis-scale a derived one today: Data Talk's analysis dispatches a
  ``rate_per_population`` key metric with both components to its
  Poisson-offset fit, which reports per 100,000 (``analysis/stats.py``
  ``per=100_000``; ``analysis/catalog.py`` warns a per-1,000 metric comes
  back 100x its own scale), and MCP ``aggregate(weighted_rate)`` returns
  SUM(num) / SUM(den) with no per-1,000 factor (births per person, labelled
  per 1,000). Numerator-only downgrades the analysis to a comparison of the
  published rate values (WLS). net_international_migration does serve a
  derived ``avg_population``, but its signed rate never reaches the Poisson
  fit. The denominator is still used at build time: ``check_rate_reproduces``
  hard-fails unless every published rate equals BIRTHS * 1000 /
  mean(POPESTIMATE) within 1e-6 (observed max ~5.4e-9).
- No §4b mask: births are non-negative counts (12 to 12,501 per county, no
  zeros), the rates are 4.46-21.88 per 1,000, the published rate reproduces
  from the count and the average population, and the 159 county rows sum
  exactly to the state row in every year.
- No categorical columns, so no ``record_categorical`` calls; the manifest
  carries the Georgia filter, the dropped partial-period column, the
  county-sum-vs-state cross-check and the rate-reproduction check as notes
  instead.
- Dedup tie-break (``sort_col``) is a documented no-op: the vintage pin makes
  a second row per natural key structurally impossible.

Quality checks authored (§15b): the strict county->state partition for
births, the one-state-row + 159-county-rows shape, the population each row's
rate implies (num_births * 1000 / rate) partitioning to the state row's
within 1 person (rates coherent across geographies and paired with the right
year, without serving the denominator), rate zero exactly when the count is
zero, metrics never NULL, and the two always-NULL geography columns.

Usage:
    uv run python -m src.etl.census.pep.estimated_births.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.census._readers import require_columns
from src.etl.census.pep.net_international_migration.download import (
    BRONZE_DIR,
    CSV_FILE,
    CSV_URL,
    ESTIMATE_YEARS,
    VINTAGE,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import read_bronze_file
from src.utils.transformers import (
    CENSUS_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    CENSUS_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# Not ``births``: topic names are unique across main_topics, and
# health/oasis/births (DPH OASIS vital records) holds that name.
TOPIC = "estimated_births"
GOLD_DIR = Path("data/gold/census/estimated_births")

ERA = f"vintage_{VINTAGE}"

GEORGIA_STATE_FIPS = "13"
SUMLEV_STATE = "040"
SUMLEV_COUNTY = "050"
# Any other summary level in a Georgia row is schema drift (the file is
# documented as states + counties only).
KNOWN_SUMLEVS = (SUMLEV_STATE, SUMLEV_COUNTY)
NUM_GEORGIA_COUNTIES = 159

# The 2020 column is the partial April 1 - June 30, 2020 period and has no
# published rate; every later estimate year is a full July-June period.
PARTIAL_PERIOD_YEAR = 2020
SERVED_YEARS: tuple[int, ...] = tuple(
    y for y in ESTIMATE_YEARS if y > PARTIAL_PERIOD_YEAR
)

GEOGRAPHY_SOURCE_COLUMNS = ["SUMLEV", "STATE", "COUNTY"]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "num_births",
    "birth_rate_per_1k",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "num_births": pl.Int64,
    "birth_rate_per_1k": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["num_births", "birth_rate_per_1k"]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid"]

# deduplicate_by_levels keys: the two grains this source publishes.
DEDUP_KEYS = {"state": ["year"], "county": ["year", "county_fips"]}

# Build-time tolerance for reproducing the published rate from
# BIRTHS * 1000 / mean(POPESTIMATE{Y-1}, POPESTIMATE{Y}): the source prints
# ~10 significant digits and the observed maximum deviation is ~5.4e-9, so
# 1e-6 is two orders of magnitude of headroom.
RATE_TOLERANCE = 0.000001

# Contract tolerance for the implied-population partition (people): the
# county populations implied by count / rate sum to the state row's within
# 0.0045 in every year (rates printed to ~10 significant digits); 1.0 is
# ~200x headroom yet catches any mis-paired rate.
IMPLIED_POPULATION_TOLERANCE = 1.0

QUALITY_CHECKS = [
    {
        "name": "county_births_sum_to_state_row_per_year",
        "description": (
            "Strict partition: the 159 county num_births values sum EXACTLY "
            "to the state row (county_fips IS NULL) in every estimate year - "
            "the Census publishes the state total as the sum of its counties "
            "(no tolerance; NULL-guarded, though the source publishes no "
            "NULLs). Pivot-style, never a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    MAX(CASE WHEN county_fips IS NULL THEN num_births END)"
            "      AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL THEN num_births END)"
            "      AS county_sum,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND num_births IS NULL THEN 1 END) AS null_counties"
            "  FROM {object}"
            "  GROUP BY year"
            ") WHERE state_total IS NOT NULL AND null_counties = 0"
            "  AND county_sum IS NOT NULL AND county_sum <> state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_state_row_and_159_county_rows_per_year",
        "description": (
            "Shape the partition checks assume: every estimate year carries "
            "exactly one state row (county_fips IS NULL) and exactly 159 "
            "county rows, so a missing or duplicated geography surfaces as a "
            "failure instead of a silently skipped year."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS n_state,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL THEN 1 END) AS n_county"
            "  FROM {object}"
            "  GROUP BY year"
            f") WHERE n_state <> 1 OR n_county <> {NUM_GEORGIA_COUNTIES}"
        ),
        "mustBe": 0,
    },
    {
        "name": "implied_population_partitions_to_state_row",
        "description": (
            "Rate/count coherence without the (unserved) denominator: each "
            "row's implied average population, num_births * 1000 / "
            "birth_rate_per_1k, summed over the 159 counties equals the state "
            "row's within 1 person in every year (observed maximum gap "
            "0.0045). The Census divides each count by the mean of the two "
            "July 1 population estimates and the county estimates sum to the "
            "state's, so a rate paired with the wrong year or geography "
            "breaks the partition. Pivot-style, NULL- and zero-guarded."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    MAX(CASE WHEN county_fips IS NULL THEN num_births * 1000.0"
            "        / NULLIF(birth_rate_per_1k, 0) END) AS state_pop,"
            "    SUM(CASE WHEN county_fips IS NOT NULL THEN num_births * 1000.0"
            "        / NULLIF(birth_rate_per_1k, 0) END) AS county_pop,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND (num_births IS NULL OR birth_rate_per_1k IS NULL"
            "               OR birth_rate_per_1k = 0) THEN 1 END) AS unusable"
            "  FROM {object}"
            "  GROUP BY year"
            ") WHERE state_pop IS NOT NULL AND county_pop IS NOT NULL"
            "  AND unusable = 0"
            f"  AND ABS(county_pop - state_pop) > {IMPLIED_POPULATION_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_zero_iff_count_zero",
        "description": (
            "The rate is the count over a positive population, so it is 0 "
            "exactly when num_births is 0 and positive otherwise (no Georgia "
            "row is 0 in the served vintage; a mismatch means a mis-paired "
            "column)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_births IS NOT NULL AND birth_rate_per_1k IS NOT NULL"
            "   AND (num_births = 0) <> (birth_rate_per_1k = 0)"
        ),
        "mustBe": 0,
    },
    {
        "name": "metrics_never_null",
        "description": (
            "PEP publishes a complete point estimate for every county and "
            "year with no suppression, so a NULL in any metric column can "
            "only be a transform defect (a mis-paired column, a failed cast) "
            "and fails validation."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_births IS NULL"
            "    OR birth_rate_per_1k IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "district_code_always_null",
        "description": (
            "Structural fact: the source publishes no school-district "
            "geography, so district_code is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE district_code IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: the source publishes no census-tract "
            "geography, so tract_geoid is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

# Written from scratch (no ACS boilerplate: no 5-year periods, no MOEs, no
# district/tract rows). The caveats most likely to mislead lead, because Data
# Talk grounds on a 500-char sentence-truncated prefix of this text: the
# July-June year, the vintage restatement, and the provisional recent years.
LIMITATIONS = (
    "year is the ESTIMATE year, covering July 1 of the prior year through "
    "June 30 (2025 = births from July 1, 2024 to June 30, 2025), so these "
    "are not calendar-year birth counts and will not match calendar-year "
    "vital statistics. County figures for 2025 and half of 2024 are the "
    "state total spread by each county's 2023 pattern, not local counts. "
    "Every vintage restates the whole series: this table "
    f"serves Population Estimates Program Vintage {VINTAGE} only (released "
    "March 2026), a future vintage will revise 2021-2025, and values must "
    "never be mixed with or differenced against an earlier vintage. Births "
    "come from National Center for Health Statistics birth records, placed "
    "by the mother's county of residence; the newest full-detail records "
    "Vintage 2025 uses are for calendar year 2023, so estimate years 2024 "
    "and 2025 (July 2023 onward) rest partly on provisional NCHS data and "
    "the Census Bureau's own short-term projections, and are the most "
    "likely to change in the next vintage. From January 2024 on, the Census "
    "spread the provisional statewide totals across counties using each "
    "county's 2023 pattern, so county values for estimate year 2025 (and the "
    "January-June 2024 half of 2024) follow the statewide trend, not local "
    "births: never read a county's 2024-to-2025 change as a local trend. "
    "The partial April-June 2020 "
    "period is not served. Rates are per 1,000 residents, computed by the "
    "Census on the average of the beginning and ending July 1 population "
    "estimates. That average population is not served as a column (each "
    "row's is num_births x 1,000 / birth_rate_per_1k), and county rates must "
    "never be averaged: a rate for several counties together is their "
    "summed births x 1,000 over their summed average populations. PEP "
    "publishes point estimates "
    "only: there are no margins of error, no suppression, and no NULLs. "
    "Counties reflect "
    "boundaries as of January 1, 2025; there is no school-district or tract "
    "geography. The state row is published separately, and the 159 county "
    "counts sum exactly to it in every year."
)


# The in-code schema declaration (STANDARD_COLUMNS minus detail_level, in
# parquet order); projected verbatim into the contract's properties.
COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": SERVED_YEARS[-1],
        "description": (
            "Estimate year: covers July 1 of the prior year through June 30 "
            "of this year (2025 = July 1, 2024 to June 30, 2025), not a "
            f"calendar year. All years are from PEP Vintage {VINTAGE}, which "
            "restates every earlier year; the partial April-June 2020 period "
            "is not served."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (state 13 + county). Populated only on "
            "county-level rows; NULL on the state row."
        ),
    },
    {
        "name": "district_code",
        "type": "string",
        "description": (
            "Always NULL: the Population Estimates Program publishes no "
            "school-district geography. Kept for the census domain's "
            "standard key shape."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: the Population Estimates Program publishes no "
            "census-tract geography. Kept for the census domain's standard "
            "key shape."
        ),
    },
    {
        "name": "num_births",
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "label": "Number of Births",
        "example": 12501,
        "null_meaning": (
            "Never NULL in the served vintage: PEP publishes a complete "
            "point estimate for every geography and year with no suppression."
        ),
        "short_description": (
            "Babies born to residents during the July-June estimate year."
        ),
        "description": (
            "Births during the estimate year (July 1 to June 30), as "
            "published (BIRTHS in the source): live births to mothers "
            "resident in the geography, from National Center for Health "
            "Statistics birth records, with the most recent periods resting "
            "partly on provisional data and Census Bureau projections. An "
            "estimate, revised by each new vintage; not a calendar-year "
            "count. The numerator of birth_rate_per_1k."
        ),
    },
    {
        "name": "birth_rate_per_1k",
        "type": "float64",
        "unit": "rate_per_population",
        "key_metric": True,
        "label": "Birth Rate per 1,000",
        "example": 11.42030249,
        "null_meaning": (
            "Never NULL in the served vintage: PEP publishes the rate for "
            "every geography in every full estimate year."
        ),
        "short_description": (
            "Births per 1,000 residents during the July-June estimate year."
        ),
        "description": (
            "Birth rate per 1,000 residents, served verbatim from the source "
            "(RBIRTH): num_births divided by the average of the beginning and "
            "ending July 1 population estimates (not served), times 1,000. "
            "Comparable across counties of different sizes, which the raw "
            "count is not. An estimate with no margin of error published; "
            "the per-1,000 scale is in the name, so 11.2 means 11.2 births "
            "per 1,000 residents (about 1.1%%)."
        ),
    },
]


def read_vintage(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Read the pinned national CSV and return Georgia's rows with geography keys.

    Every column comes back Utf8 (zero-padded FIPS codes survive); typing
    happens in ``unpivot_years``. ``record_file`` keeps the national row
    count for comparison with the bronze doc; the per-year bronze counts
    recorded later are the Georgia rows - the input the gold is built from.
    """
    df, loss = read_bronze_file(
        path, infer_schema_length=0, return_loss=True, encoding="utf8-lossy"
    )
    manifest.record_read_loss(VINTAGE, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, VINTAGE, ERA, df.height, df.columns)

    # Hard-fail on a missing pinned column (a silently NULLed metric is the
    # most common data-loss bug). The population columns span one extra year
    # back because year Y's denominator averages Y-1 and Y.
    expected = (
        GEOGRAPHY_SOURCE_COLUMNS
        + [f"POPESTIMATE{y}" for y in ESTIMATE_YEARS]
        + [f"BIRTHS{y}" for y in SERVED_YEARS]
        + [f"RBIRTH{y}" for y in SERVED_YEARS]
    )
    require_columns(df, expected, path.name)

    # National file: keep Georgia only. Recorded as a manifest note rather
    # than a per-year filter event because the drop happens once, on the
    # wide file, before any year exists as a row.
    georgia = df.filter(pl.col("STATE") == GEORGIA_STATE_FIPS)
    dropped = df.height - georgia.height
    other_states = sorted(
        df.filter(pl.col("STATE") != GEORGIA_STATE_FIPS)["STNAME"].unique()
    )
    logger.info(
        f"{path.name}: kept {georgia.height} Georgia rows of {df.height:,} "
        f"(dropped {dropped:,} rows from {len(other_states)} other states, "
        f"e.g. {other_states[:3]})"
    )
    manifest.add_note(
        "georgia_filter",
        {
            "state_fips": GEORGIA_STATE_FIPS,
            "national_rows": df.height,
            "georgia_rows": georgia.height,
            "dropped_other_state_rows": dropped,
        },
    )

    unknown = sorted(
        georgia.filter(~pl.col("SUMLEV").is_in(KNOWN_SUMLEVS))["SUMLEV"].unique()
    )
    if unknown:
        raise ValueError(f"{path.name}: unexpected SUMLEV in Georgia rows: {unknown}")

    # county_fips = STATE + COUNTY on county rows (SUMLEV 050); the state row
    # (SUMLEV 040, COUNTY 000) gets NULL. district_code / tract_geoid are NULL
    # everywhere: the source has no sub-county geography.
    is_county = pl.col("SUMLEV") == SUMLEV_COUNTY
    null_str = pl.lit(None, dtype=pl.Utf8)
    return georgia.with_columns(
        pl.when(is_county)
        .then(pl.col("STATE") + pl.col("COUNTY"))
        .otherwise(null_str)
        .alias("county_fips"),
        null_str.alias("district_code"),
        null_str.alias("tract_geoid"),
        pl.when(is_county)
        .then(pl.lit("county"))
        .otherwise(pl.lit("state"))
        .alias("detail_level"),
    )


def unpivot_years(georgia: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Wide year-suffixed columns -> one tidy row per (estimate year, geography).

    Per served year Y: the births count and the published per-1,000 rate,
    both verbatim. ``_avg_population`` (the mean of the July 1 populations
    ending estimate years Y-1 and Y, the rate's denominator per the layout
    PDF) rides along only for ``check_rate_reproduces`` and is never exported.
    """
    frames: list[pl.DataFrame] = []
    for year in SERVED_YEARS:
        # Each Georgia row of the wide file yields exactly one gold row per
        # served year, so the per-year bronze count is the Georgia row count.
        manifest.record_bronze(year, georgia.height)
        frames.append(
            georgia.select(
                pl.lit(year, dtype=pl.Int32).alias("year"),
                pl.col("county_fips"),
                pl.col("district_code"),
                pl.col("tract_geoid"),
                pl.col(f"BIRTHS{year}").cast(pl.Int64, strict=True).alias("num_births"),
                pl.col(f"RBIRTH{year}")
                .cast(pl.Float64, strict=True)
                .alias("birth_rate_per_1k"),
                pl.col("detail_level"),
                (
                    (
                        pl.col(f"POPESTIMATE{year - 1}").cast(pl.Int64, strict=True)
                        + pl.col(f"POPESTIMATE{year}").cast(pl.Int64, strict=True)
                    )
                    / 2
                ).alias("_avg_population"),
            )
        )
    return pl.concat(frames)


def check_rate_reproduces(
    long: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Hard-fail unless every published rate equals count * 1000 / avg population.

    The Census computes RBIRTH exactly this way (layout PDF; addendum), so a
    deviation beyond rounding means a column paired with the wrong year. The
    maximum deviation per year goes on the manifest; the helper column is
    dropped before anything else sees the frame.
    """
    deviation = (
        pl.col("birth_rate_per_1k")
        - pl.col("num_births") * 1000.0 / pl.col("_avg_population")
    ).abs()
    per_year = (
        long.group_by("year")
        .agg(
            deviation.max().alias("max_abs_deviation"),
            (pl.col("_avg_population") <= 0).sum().alias("nonpositive_population"),
        )
        .sort("year")
    )
    note = {
        int(r["year"]): {
            "max_abs_deviation": float(r["max_abs_deviation"]),
            "nonpositive_population": int(r["nonpositive_population"]),
        }
        for r in per_year.iter_rows(named=True)
    }
    manifest.add_note(
        "rate_reproduces_from_count_and_avg_population",
        {"tolerance": RATE_TOLERANCE, "per_year": note},
    )
    bad = {
        y: v
        for y, v in note.items()
        if v["nonpositive_population"] or v["max_abs_deviation"] > RATE_TOLERANCE
    }
    if bad:
        raise ValueError(
            "RBIRTH does not reproduce from BIRTHS * 1000 / mean(POPESTIMATE) "
            f"within {RATE_TOLERANCE}: {bad}"
        )
    worst = max(v["max_abs_deviation"] for v in note.values())
    logger.info(
        f"Published rate reproduces from count / avg population in all "
        f"{len(note)} years (max deviation {worst:.2e})"
    )
    return long.drop("_avg_population")


def record_partition_cross_check(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Note the per-year county-sum vs state-row comparison for the data review.

    The same invariant is enforced at validation time by the contract's
    ``county_births_sum_to_state_row_per_year`` quality SQL; this note makes
    the actual figures reviewable without re-deriving them.
    """
    is_county = pl.col("detail_level") == "county"
    per_year = (
        df.group_by("year")
        .agg(
            pl.col("num_births").filter(is_county).sum().alias("county_sum"),
            pl.col("num_births").filter(~is_county).first().alias("state_row"),
            is_county.sum().alias("num_counties"),
        )
        .sort("year")
    )
    note: dict[int, dict] = {}
    for row in per_year.iter_rows(named=True):
        state_row = row["state_row"]
        note[int(row["year"])] = {
            "county_sum": int(row["county_sum"]),
            "state_row": None if state_row is None else int(state_row),
            "num_counties": int(row["num_counties"]),
            "match": state_row is not None and row["county_sum"] == state_row,
        }
    mismatched = [year for year, v in note.items() if not v["match"]]
    if mismatched:
        logger.warning(f"County births do not sum to the state row: {mismatched}")
    else:
        logger.info(
            f"County births sum exactly to the state row in all {len(note)} years"
        )
    manifest.add_note("county_sum_vs_state_row", note)


def note_partial_period(georgia: pl.DataFrame, manifest: TransformManifest) -> None:
    """Log + note the dropped partial April-June 2020 births column."""
    # The state row alone (summing every Georgia row would count each birth
    # twice: once on its county row and once on the state row).
    partial_births = int(
        georgia.filter(pl.col("detail_level") == "state")[
            f"BIRTHS{PARTIAL_PERIOD_YEAR}"
        ].cast(pl.Int64, strict=True)[0]
    )
    logger.info(
        f"Dropping BIRTHS{PARTIAL_PERIOD_YEAR} (partial April-June "
        f"{PARTIAL_PERIOD_YEAR} period, no rate published; Georgia state row "
        f"{partial_births:,}); serving {SERVED_YEARS}"
    )
    manifest.add_note(
        "dropped_partial_period_columns",
        {
            "year": PARTIAL_PERIOD_YEAR,
            "columns": [f"BIRTHS{PARTIAL_PERIOD_YEAR}"],
            "georgia_state_row_value": partial_births,
            "reason": (
                "April 1 - June 30, 2020 partial period; no rate published. "
                f"POPESTIMATE{PARTIAL_PERIOD_YEAR} is still read as the "
                f"denominator input for estimate year {PARTIAL_PERIOD_YEAR + 1}."
            ),
        },
    )


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Births - babies born to mothers living in a geography - as "
            "estimated by the U.S. Census Bureau's Population Estimates "
            f"Program (PEP), Vintage {VINTAGE}, for Georgia and each of its "
            f"{NUM_GEORGIA_COUNTIES} counties, estimate years "
            f"{SERVED_YEARS[0]}-{SERVED_YEARS[-1]} "
            "(each covering July 1 of the prior year through June 30, not a "
            "calendar year). Served as a count and the published birth rate "
            "per 1,000 residents (the headline metric). Births are one of the "
            "components of population change PEP adds to its population "
            "base; they come from National Center for Health Statistics "
            "birth records by the mother's county of residence."
        ),
        title="Estimated Births (Census PEP)",
        summary=(
            "Yearly births in Georgia and each county - count and rate per "
            f"1,000 residents, Census Population Estimates Vintage {VINTAGE}."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Census Bureau, Population Estimates Program, Vintage "
            f"{VINTAGE} county totals (CO-EST{VINTAGE}-ALLDATA)"
        ),
        source_url=CSV_URL,
        update_frequency="annual",
        year_range=(SERVED_YEARS[0], SERVED_YEARS[-1]),
        limitations=LIMITATIONS,
        # Override the derived usage prose: it would advertise joins on
        # district_code and tract_geoid, which are NULL on every row here.
        usage=(
            "Star-schema fact table at state and county grain. Join the "
            "counties dimension on county_fips (NULL on the state row); "
            "district_code and tract_geoid are always NULL. Counts add "
            "across counties (the 159 sum exactly to the state row); rates "
            "do not, and the population a combined rate needs is not served "
            "here, so never average county rates. Read directly with DuckDB "
            "over Parquet."
        ),
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # PEP has no suppression; every published value is a real estimate.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "births",
                "birth",
                "babies",
                "babies born",
                "newborns",
                "birth rate",
                "number of births",
                "births per 1,000",
                "PEP",
            ],
            "es": [
                "nacimientos",
                "bebés",
                "bebés nacidos",
                "recién nacidos",
                "tasa de natalidad",
                "natalidad",
                "número de nacimientos",
                "nacimientos por 1,000",
                "PEP",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # Exactly the pinned vintage file - never a co-est* glob, because every
    # vintage restates the whole series and two vintages must never be
    # concatenated (see the module docstring).
    path = BRONZE_DIR / CSV_FILE
    if not path.exists():
        raise FileNotFoundError(f"pinned Vintage {VINTAGE} file missing: {path}")
    logger.info(
        f"Processing {path.name} (Vintage {VINTAGE}, shared bronze; serving "
        f"estimate years {SERVED_YEARS[0]}-{SERVED_YEARS[-1]})"
    )
    georgia = read_vintage(path, manifest)
    note_partial_period(georgia, manifest)
    long = check_rate_reproduces(unpivot_years(georgia, manifest), manifest)

    combined = pl.concat(harmonize_columns([long], STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is a no-op by construction (one pinned vintage yields exactly
    # one row per key); the explicit sort_col keeps the decision documented.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="num_births")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # No §4b mask: births are non-negative counts and nothing in the source
    # is impossible on its scale (module docstring).

    record_partition_cross_check(combined, manifest)
    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")

    validate_output(combined, required_non_null=["year"])
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=CENSUS_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract()

    run_topic_validation(GOLD_DIR)
    logger.info("estimated_births transform complete")


if __name__ == "__main__":
    main()
