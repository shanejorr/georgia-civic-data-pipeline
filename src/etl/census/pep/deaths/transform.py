"""Transform the PEP Vintage 2025 county totals file into deaths.

One row per estimate year x geography (state + county) carrying the Census
Bureau's all-cause death count (``DEATHS{Y}``) and its published crude death
rate per 1,000 residents (``RDEATH{Y}``, the key metric).

Shared bronze: this topic has no bronze directory of its own. Its
``topic-status.yaml`` entry lists ``bronze: [census/pep/net_international_migration]``,
and it reads the same pinned national file that topic holds
(``co-est2025-alldata.csv``), profiled for births/deaths in the "Addendum
(2026-10-24): births, deaths and natural change (H4)" section of that
directory's ``bronze-data-structure.md``. The vintage, file name and URL are
imported from that topic's ``download.py`` so the pin lives in one place.

Measure-family verdict (§2a): the shared report's verdict is SPLIT (births
and deaths are different events); this topic is its family 2, deaths only.
The rate is a same-event variant of the count (criterion 4) and the count is
the rate's numerator (criterion 2). Births, natural change (births minus
deaths, a derived net of two events), migration, population totals and group
quarters stay out.

Conventions (src/etl/census/CLAUDE.md "Non-ACS sub_topics" + the addendum),
mirroring ``census/pep/net_international_migration``:

- ONE pinned vintage. Every PEP vintage restates the whole series, so the
  transform reads exactly ``CSV_FILE`` (Vintage 2025), never a ``co-est*``
  glob, and names the vintage in the contract.
- ``year`` = estimate year: Y covers July 1, Y-1 to June 30, Y. The 2020
  column is the partial April-June 2020 period with no published rate and is
  dropped; 2021-2025 are served.
- Detail levels: state (``SUMLEV`` 040, ``COUNTY`` 000) and county
  (``SUMLEV`` 050) only. ``district_code`` and ``tract_geoid`` are NULL on
  every row.
- All-Utf8 read (``infer_schema_length=0``) so zero-padded FIPS codes
  survive; ``utf8-lossy`` because the national file carries one Latin-1 byte
  outside Georgia ("Dona Ana County", New Mexico).
- Metric casts use ``strict=True`` deliberately (as in the NIM and ACS
  transforms): the source is verified all-numeric with no suppression
  markers, so a non-numeric cell is schema drift and must hard-fail rather
  than silently NULL.
- No categorical columns, so no ``record_categorical`` calls; the manifest
  carries the Georgia filter, the dropped partial-period columns, the
  county-sum-vs-state cross-check and the rate-reproduction check as notes.

metric_component decision (§4c): ``num_deaths`` is tagged ``numerator``
ALONE; no denominator column is served. The rate's denominator (the mean of
the two July 1 ``POPESTIMATE`` values bracketing the period) is not a column
in the source, and two consumers would mis-scale a derived one today:
Data Talk's analysis dispatches a ``rate_per_population`` key metric with
both components to its Poisson-offset fit, which reports per 100,000
(``analysis/stats.py`` ``per=100_000``; ``analysis/catalog.py`` warns that a
per-1,000 metric would come back 100x the column's own scale), and MCP
``aggregate(weighted_rate)`` returns SUM(num) / SUM(den) with no per-1,000
factor. Numerator-only is the §4c form for a rate whose denominator is not
published and downgrades the analysis to a comparison of the published rate
values (WLS). The net international migration topic does carry a derived
``avg_population`` denominator, but its signed rate never reaches the
Poisson fit. The denominator is still used here at build time: every
published rate is checked against DEATHS * 1000 / mean(POPESTIMATE) (max
deviation ~5e-9; hard-fails above 1e-6), so a mis-paired year cannot pass.

Dedup tie-break (``sort_col``) is a documented no-op: the vintage pin makes
a second row per natural key structurally impossible.

No §4b mask: deaths are non-negative counts (Georgia county minimum 21) and
the rates positive (3.57-24.60 per 1,000); a negative value would fail the
contract's derived ``>= 0`` range checks rather than be silently masked.

Quality checks (§15b): the 159 county counts sum exactly to the state row
(strict partition); one state row + 159 county rows per year; the population
each row's rate implies (num_deaths * 1000 / rate) partitions to the state
row's within 1 person (rates are coherent across geographies and paired with
the right year, without serving the denominator); rate is 0 exactly when the
count is 0; metrics never NULL; district_code / tract_geoid always NULL.

Methodology source for the limitations (vital-records lag):
https://www2.census.gov/programs-surveys/popest/technical-documentation/methodology/2020-2025/methods-statement-v2025.pdf

Usage:
    uv run python -m src.etl.census.pep.deaths.transform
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

TOPIC = "deaths"
GOLD_DIR = Path("data/gold/census/deaths")

ERA = f"vintage_{VINTAGE}"

GEORGIA_STATE_FIPS = "13"
SUMLEV_STATE = "040"
SUMLEV_COUNTY = "050"
# Any other summary level in a Georgia row is schema drift (the file is
# documented as states + counties only).
KNOWN_SUMLEVS = (SUMLEV_STATE, SUMLEV_COUNTY)
NUM_COUNTIES = 159

# The 2020 column is the partial April 1 - June 30, 2020 period and has no
# published rate; every later estimate year is a full July-June period.
PARTIAL_PERIOD_YEAR = 2020
SERVED_YEARS: tuple[int, ...] = tuple(
    y for y in ESTIMATE_YEARS if y > PARTIAL_PERIOD_YEAR
)

GEOGRAPHY_SOURCE_COLUMNS = ["SUMLEV", "STATE", "COUNTY", "STNAME"]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "num_deaths",
    "death_rate_per_1k",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "num_deaths": pl.Int64,
    "death_rate_per_1k": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["num_deaths", "death_rate_per_1k"]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid"]

# deduplicate_by_levels keys: the two grains this source publishes.
DEDUP_KEYS = {"state": ["year"], "county": ["year", "county_fips"]}

# Build-time tolerance for reproducing the published rate from
# DEATHS * 1000 / mean(POPESTIMATE{Y-1}, POPESTIMATE{Y}): the source prints
# ~10 significant digits and the observed maximum deviation is ~5.5e-9, so
# 1e-6 is two orders of magnitude of headroom.
RATE_TOLERANCE = 0.000001

# Contract tolerance for the implied-population partition (people): the
# county populations implied by count / rate sum to the state row's within
# 0.0041 in every year (rates printed to ~10 significant digits); 1.0 is
# ~250x headroom yet catches any mis-paired rate.
IMPLIED_POPULATION_TOLERANCE = 1.0

QUALITY_CHECKS = [
    {
        "name": "county_counts_sum_to_state_row_per_year",
        "description": (
            "Strict partition: the 159 county num_deaths values sum EXACTLY "
            "to the state row (county_fips IS NULL) in every estimate year - "
            "the Census publishes the state total as the sum of its counties "
            "(no tolerance; NULL-guarded, though the source publishes no "
            "NULLs). Pivot-style, never a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    MAX(CASE WHEN county_fips IS NULL THEN num_deaths END)"
            "      AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL THEN num_deaths END)"
            "      AS county_sum,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND num_deaths IS NULL THEN 1 END) AS null_counties"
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
            f") WHERE n_state <> 1 OR n_county <> {NUM_COUNTIES}"
        ),
        "mustBe": 0,
    },
    {
        "name": "implied_population_partitions_to_state_row",
        "description": (
            "Rate/count coherence without the (unserved) denominator: each "
            "row's implied average population, num_deaths * 1000 / "
            "death_rate_per_1k, summed over the 159 counties equals the state "
            "row's within 1 person in every year (observed maximum gap "
            "0.004). The Census divides each count by the mean of the two "
            "July 1 population estimates and the county estimates sum to the "
            "state's, so a rate paired with the wrong year or geography "
            "breaks the partition. Pivot-style, NULL- and zero-guarded."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    MAX(CASE WHEN county_fips IS NULL THEN num_deaths * 1000.0"
            "        / NULLIF(death_rate_per_1k, 0) END) AS state_pop,"
            "    SUM(CASE WHEN county_fips IS NOT NULL THEN num_deaths * 1000.0"
            "        / NULLIF(death_rate_per_1k, 0) END) AS county_pop,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND (num_deaths IS NULL OR death_rate_per_1k IS NULL"
            "               OR death_rate_per_1k = 0) THEN 1 END) AS unusable"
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
            "exactly when num_deaths is 0 and positive otherwise (no Georgia "
            "row is 0 in the served vintage; a mismatch means a mis-paired "
            "column)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE num_deaths IS NOT NULL AND death_rate_per_1k IS NOT NULL"
            "   AND (num_deaths = 0) <> (death_rate_per_1k = 0)"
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
            " WHERE num_deaths IS NULL OR death_rate_per_1k IS NULL"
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

# Written for this topic. The analytically dangerous caveats lead (the
# July-June year and the difference from Georgia's own death records)
# because Data Talk grounds on a 500-char sentence-truncated prefix.
LIMITATIONS = (
    "These are the deaths the Census Bureau's Population Estimates Program "
    "(PEP) uses to estimate population change, not Georgia's official death "
    "statistics. year is the ESTIMATE year, July 1 of the prior year to June "
    "30 (2025 = July 2024-June 2025), not a calendar year, so counts differ "
    "from Georgia's own calendar-year death records (DPH OASIS) and CDC "
    "WONDER. County figures for 2025 and half of 2024 are the state total "
    "spread by each county's 2023 pattern, not local counts. "
    "PEP also differs from the state's records in its inputs: it takes "
    "deaths by county of residence from National Center for Health "
    "Statistics (NCHS) records, and for recent months it uses NCHS "
    "provisional state totals and its own short-term projections instead of "
    "final records. Vintage 2025's full-detail death records end with "
    "calendar 2023. From January 2024 on, the Census spread the provisional "
    "statewide totals across counties using each county's 2023 pattern, so "
    "county values for estimate year 2025 (and the January-June 2024 half "
    "of 2024) follow the statewide trend, not local deaths: never read a "
    "county's 2024-to-2025 change as a local trend. The next vintage will "
    "revise these years most. Every vintage restates the whole "
    "series: this table serves Vintage 2025 only (released March 2026), a "
    "future vintage will revise 2021-2025, and values must never be mixed "
    "with or differenced against an earlier vintage. The partial April-June "
    "2020 period is not served. Deaths are from all causes. The rate is a "
    "CRUDE rate (not age-adjusted): deaths per 1,000 residents, computed by "
    "the Census on the average of the beginning and ending July 1 population "
    "estimates, so counties with older populations show higher rates; use "
    "age-adjusted rates (OASIS) to compare mortality risk. That average "
    "population is not served as a column (each row's is num_deaths x 1,000 "
    "/ death_rate_per_1k), and county rates must never be averaged: a rate "
    "for several counties together is their summed deaths x 1,000 over their "
    "summed average populations. In 2021-2024, small counties' rates swing "
    "from year to year on a few deaths. "
    "PEP publishes point estimates only: there are no margins of error, no "
    "suppression and no NULLs, and every zero would be real. Counties reflect "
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
            "Estimate year: covers July 1 of the prior year through "
            "June 30 of this year (2025 = July 1, 2024 to June 30, "
            f"2025), not a calendar year. All years are from PEP Vintage "
            f"{VINTAGE}, which restates every earlier year; the partial "
            "April-June 2020 period is not served."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (state 13 + county). Populated "
            "only on county-level rows; NULL on the state row."
        ),
    },
    {
        "name": "district_code",
        "type": "string",
        "description": (
            "Always NULL: the Population Estimates Program publishes "
            "no school-district geography. Kept for the census "
            "domain's standard key shape."
        ),
    },
    {
        "name": "tract_geoid",
        "type": "string",
        "description": (
            "Always NULL: the Population Estimates Program publishes "
            "no census-tract geography. Kept for the census domain's "
            "standard key shape."
        ),
    },
    {
        "name": "num_deaths",
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "example": 195,
        "null_meaning": (
            "Never NULL in the served vintage: PEP publishes a "
            "complete point estimate for every geography and year "
            "with no suppression."
        ),
        "short_description": (
            "Residents who died during the estimate year (July 1 to "
            "June 30), all causes."
        ),
        "description": (
            "Deaths of residents from all causes during the estimate "
            "year (July 1 to June 30), as published by the Census "
            "Bureau's Population Estimates Program (DEATHS), which "
            "builds them from NCHS death records by county of "
            "residence, with provisional totals and projections for "
            "the most recent months; from January 2024 on, county "
            "values are the statewide total spread by each county's "
            "2023 pattern. Not Georgia's official calendar-"
            "year death count. The numerator of death_rate_per_1k; its "
            "population denominator is not served."
        ),
    },
    {
        "name": "death_rate_per_1k",
        "type": "float64",
        "unit": "rate_per_population",
        "key_metric": True,
        "label": "Death Rate per 1,000",
        "example": 10.29431173,
        "null_meaning": (
            "Never NULL in the served vintage: PEP publishes the rate "
            "for every geography in every full estimate year."
        ),
        "short_description": (
            "Deaths per 1,000 residents during the estimate year "
            "(crude, not age-adjusted)."
        ),
        "description": (
            "Crude death rate per 1,000 residents, served verbatim "
            "from the source (RDEATH): num_deaths divided by the "
            "average of the July 1 population estimates that begin "
            "and end the estimate year, times 1,000. Not age-adjusted, "
            "so it runs higher where the population is older. "
            "Comparable across counties of different sizes, which the "
            "raw count is not; no margin of error is published. Never "
            "average it across counties: a combined rate needs the "
            "counties' populations, which this table does not serve."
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
    # back because they feed the build-time rate check for year Y (Y-1, Y).
    expected = (
        GEOGRAPHY_SOURCE_COLUMNS
        + [f"POPESTIMATE{y}" for y in ESTIMATE_YEARS]
        + [f"DEATHS{y}" for y in SERVED_YEARS]
        + [f"RDEATH{y}" for y in SERVED_YEARS]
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

    Per served year Y: the death count and the published per-1,000 rate,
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
                pl.col(f"DEATHS{year}").cast(pl.Int64, strict=True).alias("num_deaths"),
                pl.col(f"RDEATH{year}")
                .cast(pl.Float64, strict=True)
                .alias("death_rate_per_1k"),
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

    The Census computes RDEATH exactly this way (layout PDF; addendum), so a
    deviation beyond rounding means a column paired with the wrong year. The
    maximum deviation per year goes on the manifest; the helper column is
    dropped before anything else sees the frame.
    """
    deviation = (
        pl.col("death_rate_per_1k")
        - pl.col("num_deaths") * 1000.0 / pl.col("_avg_population")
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
            "RDEATH does not reproduce from DEATHS * 1000 / mean(POPESTIMATE) "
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
    ``county_counts_sum_to_state_row_per_year`` quality SQL; this note makes
    the actual figures reviewable without re-deriving them.
    """
    count = pl.col("num_deaths")
    is_county = pl.col("detail_level") == "county"
    per_year = (
        df.group_by("year")
        .agg(
            count.filter(is_county).sum().alias("county_sum"),
            count.filter(~is_county).first().alias("state_row"),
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
        logger.warning(f"County counts do not sum to the state row: {mismatched}")
    else:
        logger.info(
            f"County counts sum exactly to the state row in all {len(note)} years"
        )
    manifest.add_note("county_sum_vs_state_row", note)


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
        f"Processing {path.name} (Vintage {VINTAGE}; serving estimate years "
        f"{SERVED_YEARS[0]}-{SERVED_YEARS[-1]})"
    )
    georgia = read_vintage(path, manifest)
    logger.info(
        f"Dropping DEATHS{PARTIAL_PERIOD_YEAR} (partial April-June "
        f"{PARTIAL_PERIOD_YEAR} period, no rate published); serving {SERVED_YEARS}"
    )
    manifest.add_note(
        "dropped_partial_period_columns",
        {
            "year": PARTIAL_PERIOD_YEAR,
            "columns": [f"DEATHS{PARTIAL_PERIOD_YEAR}"],
            "reason": (
                "April 1 - June 30, 2020 partial period; no rate published. "
                f"POPESTIMATE{PARTIAL_PERIOD_YEAR} is still read for the "
                f"estimate-year {PARTIAL_PERIOD_YEAR + 1} rate check."
            ),
        },
    )
    long = check_rate_reproduces(unpivot_years(georgia, manifest), manifest)

    combined = pl.concat(harmonize_columns([long], STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is a no-op by construction (one pinned vintage yields exactly
    # one row per key); the explicit sort_col keeps the decision documented.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="num_deaths")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # No §4b mask: nothing in the source is impossible (module docstring).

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
    # ALWAYS LAST: validate the gold just written against the contract just
    # emitted; raises GoldValidationError (non-zero exit) on any failure.
    run_topic_validation(GOLD_DIR)
    logger.info("deaths transform complete")


def emit_contract() -> None:
    """Emit the ODCS contract from the in-code column declaration."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Deaths from all causes - the number of residents who died - as "
            "used by the U.S. Census Bureau's Population Estimates Program "
            f"(PEP), Vintage {VINTAGE}, for Georgia and each of its 159 "
            f"counties, estimate years {SERVED_YEARS[0]}-{SERVED_YEARS[-1]} "
            "(each covering July 1 of the prior year through June 30, not a "
            "calendar year). Served as the death count and the published "
            "crude death rate per 1,000 residents (the headline metric). "
            "PEP builds the counts from National Center for Health "
            "Statistics death records to estimate population change; they "
            "differ from Georgia's own calendar-year death records."
        ),
        title="Deaths (Census PEP)",
        summary=(
            "Yearly deaths from all causes in each Georgia county - count and "
            "crude rate per 1,000 residents, Census Population Estimates "
            f"Vintage {VINTAGE}."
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
        # PEP has no suppression and every zero would be a real zero.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "deaths",
                "death",
                "dying",
                "mortality",
                "death rate",
                "mortality rate",
                "people who died",
                "deaths per 1,000",
                "PEP",
                "population estimates program",
            ],
            "es": [
                "muertes",
                "muerte",
                "defunciones",
                "mortalidad",
                "tasa de mortalidad",
                "tasa de muertes",
                "fallecimientos",
                "personas fallecidas",
                "muertes por 1,000",
                "PEP",
            ],
        },
    )


if __name__ == "__main__":
    main()
