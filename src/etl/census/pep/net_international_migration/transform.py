"""Transform the PEP Vintage 2025 county totals file into net_international_migration.

One row per estimate year x geography (state + county) carrying the Census
Bureau's modeled net international migration as a SIGNED count
(``INTERNATIONALMIG{Y}``), the average July 1 population the published rate
divides by (derived from ``POPESTIMATE{Y-1}`` and ``POPESTIMATE{Y}``), and the
published per-1,000 rate (``RINTERNATIONALMIG{Y}``, the key metric).

Measure-family verdict (§2a, re-confirmed from the structure doc): SINGLE
TOPIC. The rate is a same-event variant of the count (criterion 4) and the
average population is its denominator component (criterion 2); every other
column family in the file (births, deaths, domestic migration, residuals,
population totals, group quarters) measures a different event and stays out.

Conventions (src/etl/census/CLAUDE.md "Non-ACS sub_topics" +
bronze-data-structure.md):

- ONE pinned vintage. Every PEP vintage restates the whole series, so the
  transform reads exactly ``download.CSV_FILE`` (Vintage 2025) - never a
  ``co-est*`` glob - and names the vintage in the contract. A new vintage
  replaces this file and its gold wholesale; it never appends.
- ``year`` = estimate year: Y covers July 1, Y-1 to June 30, Y. The 2020
  column is the partial April-June 2020 period with no published rate and is
  dropped; 2021-2025 are served.
- Detail levels: state (``SUMLEV`` 040, ``COUNTY`` 000) and county
  (``SUMLEV`` 050) only. ``district_code`` and ``tract_geoid`` are NULL on
  every row - the source has no sub-county geography.
- All-Utf8 read (``infer_schema_length=0``) so the zero-padded FIPS codes
  survive; ``utf8-lossy`` because the national file carries one Latin-1 byte
  ("Dona Ana County", New Mexico - byte 0xF1) that is filtered out anyway.
- Metric casts use ``strict=True`` deliberately (same rationale as the ACS
  transforms): the source is verified all-numeric with no suppression
  markers, so a non-numeric cell is schema drift and must hard-fail rather
  than silently NULL.
- Signed values are real data: negative counts and rates are net
  out-migration (Bacon County 2025: -2 / -0.18 per 1,000). Nothing is
  clipped, abs'd, or NULLed - the ``signed_count`` /
  ``signed_rate_per_population`` units derive no range check. No §4b mask
  applies: nothing in the file is impossible on a signed scale, the published
  rate reproduces from count / avg_population to ~1e-9, and the 159 county
  rows sum exactly to the state row every year.
- No categorical columns, so no ``record_categorical`` calls; the manifest
  carries the Georgia filter, the dropped partial-period columns, and the
  county-sum-vs-state cross-check as notes instead.
- Dedup tie-break (``sort_col``) is a documented no-op: the vintage pin makes
  a second row per natural key structurally impossible.

Usage:
    uv run python -m src.etl.census.pep.net_international_migration.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.census.acs._acs import require_columns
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

TOPIC = "net_international_migration"
GOLD_DIR = Path("data/gold/census/net_international_migration")

ERA = f"vintage_{VINTAGE}"

GEORGIA_STATE_FIPS = "13"
SUMLEV_STATE = "040"
SUMLEV_COUNTY = "050"
# Any other summary level in a Georgia row is schema drift (the file is
# documented as states + counties only).
KNOWN_SUMLEVS = (SUMLEV_STATE, SUMLEV_COUNTY)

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
    "net_international_migration",
    "avg_population",
    "net_international_migration_rate_per_1k",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "net_international_migration": pl.Int64,
    "avg_population": pl.Float64,
    "net_international_migration_rate_per_1k": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [
    "net_international_migration",
    "avg_population",
    "net_international_migration_rate_per_1k",
]
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid"]

# deduplicate_by_levels keys: the two grains this source publishes.
DEDUP_KEYS = {"state": ["year"], "county": ["year", "county_fips"]}

# Tolerance for reproducing the published rate from count / avg_population:
# the source prints ~9 significant digits, and the observed maximum absolute
# deviation is ~5e-9, so 1e-6 is two orders of magnitude of headroom.
RATE_TOLERANCE = 0.000001

QUALITY_CHECKS = [
    {
        "name": "county_counts_sum_to_state_row_per_year",
        "description": (
            "Strict partition: the 159 county net_international_migration "
            "values sum EXACTLY to the state row (county_fips IS NULL) in "
            "every estimate year - the Census publishes the state total as "
            "the sum of its counties (no tolerance; NULL-guarded, though the "
            "source publishes no NULLs). Pivot-style, never a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    MAX(CASE WHEN county_fips IS NULL"
            "        THEN net_international_migration END) AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL"
            "        THEN net_international_migration END) AS county_sum,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND net_international_migration IS NULL THEN 1 END)"
            "      AS null_counties"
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
            "Shape the partition check assumes: every estimate year carries "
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
            ") WHERE n_state <> 1 OR n_county <> 159"
        ),
        "mustBe": 0,
    },
    {
        "name": "rate_reproduces_from_count_and_avg_population",
        "description": (
            "Component reconciliation: the published per-1,000 rate equals "
            "net_international_migration * 1000 / avg_population within "
            "1e-6 on every row (the source computes it exactly this way, "
            "from the mean of the beginning and ending July 1 populations), "
            "and avg_population is strictly positive. Guards the derived "
            "denominator against a mis-paired population year."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE net_international_migration_rate_per_1k IS NOT NULL"
            "   AND net_international_migration IS NOT NULL"
            "   AND avg_population IS NOT NULL"
            "   AND (avg_population <= 0"
            "        OR ABS(net_international_migration_rate_per_1k"
            "               - net_international_migration * 1000.0"
            f"                 / avg_population) > {RATE_TOLERANCE})"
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
            " WHERE net_international_migration IS NULL"
            "    OR avg_population IS NULL"
            "    OR net_international_migration_rate_per_1k IS NULL"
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

# Written from scratch (not the ACS boilerplate: no 5-year periods, no MOEs,
# no district/tract rows). The analytically dangerous caveats lead because
# Data Talk grounds on a 500-char sentence-truncated prefix of this text.
LIMITATIONS = (
    "Net international migration is a MODELED estimate, not a count: the "
    "Census Bureau's Population Estimates Program (PEP) derives it from "
    "survey, administrative, and immigration-court records. Every vintage "
    "restates the whole series: this table serves Vintage 2025 only "
    "(released March 2026), a future vintage will revise 2021-2025, and "
    "values must never be mixed with or differenced against an earlier "
    "vintage. year is the ESTIMATE year, covering July 1 of the prior year "
    "through June 30 (2025 = July 1, 2024 to June 30, 2025); the partial "
    "April-June 2020 period is not served. The method changes between "
    "vintages: Vintage 2024 first added humanitarian migrants, and Vintage "
    "2025 changed the emigration inputs for estimate year 2025 and, for "
    "estimate years 2022-2024, places humanitarian migrants by county using "
    "EOIR immigration-court address records (the same EOIR data behind this "
    "platform's immigration eoir_case_outcomes topic), so county values for "
    "those years partly reflect where court filings list an address. "
    "Negative values are real net out-migration (more residents left for "
    "abroad than arrived), not errors or suppression, and occur in 6 to 27 "
    "counties per year (Bacon County 2025: -2 people, -0.18 per 1,000). "
    "Rates are per 1,000 residents, computed on the average of the beginning "
    "and ending July 1 populations, served here as avg_population - a "
    "derived column that can end in .5 and is not itself a published "
    "estimate. PEP publishes point estimates only: there are no margins of "
    "error, no suppression, and no NULLs. Counties reflect boundaries as of "
    "January 1, 2025; there is no school-district or tract geography. The "
    "state row is published separately, and the 159 county values sum "
    "exactly to it in every year."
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
            f"2025). All years are from PEP Vintage {VINTAGE}, which "
            "restates every earlier year; the partial April-June 2020 "
            "period is not served."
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
        "name": "net_international_migration",
        "type": "int64",
        "unit": "signed_count",
        "metric_component": "numerator",
        "example": 52,
        "null_meaning": (
            "Never NULL in the served vintage: PEP publishes a "
            "complete point estimate for every geography and year "
            "with no suppression."
        ),
        "short_description": (
            "People who moved in from abroad minus people who left, "
            "net; negative means more left than arrived."
        ),
        "description": (
            "Net international migration during the estimate year "
            "(July 1 to June 30), as published: arrivals from abroad "
            "minus departures to abroad, including U.S.-born and "
            "foreign-born movers, moves to and from Puerto Rico, and "
            "Armed Forces movement. A SIGNED count: negative values "
            "are real net out-migration and are served as published "
            "(never clipped or NULLed). Modeled by the Census Bureau, "
            "not enumerated; the numerator of "
            "net_international_migration_rate_per_1k."
        ),
    },
    {
        "name": "avg_population",
        "type": "float64",
        "unit": "count",
        "metric_component": "denominator",
        "example": 18942.5,
        "null_meaning": (
            "Never NULL in the served vintage: both July 1 population "
            "estimates it averages are always published."
        ),
        "description": (
            "DERIVED denominator of the rate: the mean of the July 1 "
            "resident population estimates ending the prior and the "
            "current estimate year (POPESTIMATE of year-1 and year in "
            f"the Vintage {VINTAGE} source), which is exactly the "
            "population the Census Bureau divides by to compute the "
            "published per-1,000 rate. Not itself a published "
            "estimate; kept as a float (it ends in .5 when the two "
            "estimates differ by an odd number) so the rate "
            "reproduces exactly. Use it to compute population-weighted "
            "rates across counties (sum of counts / sum of "
            "avg_population * 1000), never sum it as a headcount."
        ),
    },
    {
        "name": "net_international_migration_rate_per_1k",
        "type": "float64",
        "unit": "signed_rate_per_population",
        "key_metric": True,
        "label": "Net International Migration Rate per 1,000",
        "example": 2.745149795,
        "null_meaning": (
            "Never NULL in the served vintage: PEP publishes the rate "
            "for every geography in every full estimate year."
        ),
        "short_description": (
            "Net international migration per 1,000 residents; "
            "negative means net out-migration."
        ),
        "description": (
            "Net international migration rate per 1,000 residents, "
            "served verbatim from the source (RINTERNATIONALMIG): "
            "net_international_migration divided by avg_population, "
            "times 1,000. A SIGNED rate: negative values are real net "
            "out-migration. Modeled, with no margin of error "
            "published; comparable across counties of different "
            "sizes, which the raw count is not."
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
        + [f"INTERNATIONALMIG{y}" for y in SERVED_YEARS]
        + [f"RINTERNATIONALMIG{y}" for y in SERVED_YEARS]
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

    Per served year Y: the signed count, the rate's denominator - the mean of
    the July 1 populations ending estimate years Y-1 and Y (layout PDF), kept
    Float64 so the published rate reproduces exactly (a .5 average is real,
    not rounded) - and the published per-1,000 rate, served verbatim.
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
                pl.col(f"INTERNATIONALMIG{year}")
                .cast(pl.Int64, strict=True)
                .alias("net_international_migration"),
                (
                    (
                        pl.col(f"POPESTIMATE{year - 1}").cast(pl.Int64, strict=True)
                        + pl.col(f"POPESTIMATE{year}").cast(pl.Int64, strict=True)
                    )
                    / 2
                )
                .cast(pl.Float64)
                .alias("avg_population"),
                pl.col(f"RINTERNATIONALMIG{year}")
                .cast(pl.Float64, strict=True)
                .alias("net_international_migration_rate_per_1k"),
                pl.col("detail_level"),
            )
        )
    return pl.concat(frames)


def record_partition_cross_check(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Note the per-year county-sum vs state-row comparison for the data review.

    The same invariant is enforced at validation time by the contract's
    ``county_counts_sum_to_state_row_per_year`` quality SQL; this note makes
    the actual figures reviewable without re-deriving them.
    """
    count = pl.col("net_international_migration")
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
        f"Dropping INTERNATIONALMIG{PARTIAL_PERIOD_YEAR} (partial April-June "
        f"{PARTIAL_PERIOD_YEAR} period, no rate published); serving {SERVED_YEARS}"
    )
    manifest.add_note(
        "dropped_partial_period_columns",
        {
            "year": PARTIAL_PERIOD_YEAR,
            "columns": [f"INTERNATIONALMIG{PARTIAL_PERIOD_YEAR}"],
            "reason": (
                "April 1 - June 30, 2020 partial period; no rate published. "
                f"POPESTIMATE{PARTIAL_PERIOD_YEAR} is still read as the "
                f"denominator input for estimate year {PARTIAL_PERIOD_YEAR + 1}."
            ),
        },
    )
    long = unpivot_years(georgia, manifest)

    combined = pl.concat(harmonize_columns([long], STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is a no-op by construction (one pinned vintage yields exactly
    # one row per key); the explicit sort_col keeps the decision documented.
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="net_international_migration"
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # No §4b mask: negative values are real net out-migration and nothing in
    # the source is impossible on a signed scale (module docstring).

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

    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Net international migration - the number of people who moved "
            "into a geography from abroad minus the number who left for "
            "abroad - as modeled by the U.S. Census Bureau's Population "
            f"Estimates Program (PEP), Vintage {VINTAGE}, for Georgia and each "
            f"of its 159 counties, estimate years {SERVED_YEARS[0]}-"
            f"{SERVED_YEARS[-1]} (each covering July 1 of the prior year "
            "through June 30). Served as a signed count (negative = net "
            "out-migration), the average July 1 population the rate divides "
            "by, and the published rate per 1,000 residents (the headline "
            "metric). The component covers non-U.S.-born migration, U.S.-born "
            "movement to and from abroad, moves to and from Puerto Rico, and "
            "Armed Forces movement."
        ),
        title="Net International Migration (Census PEP)",
        summary=(
            "Yearly net migration from abroad into each Georgia county - signed "
            "count and rate per 1,000 residents, Census Population Estimates "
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
            "district_code and tract_geoid are always NULL. Read directly "
            "with DuckDB over Parquet."
        ),
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # PEP has no suppression and every zero is a real net flow of zero.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "net migration",
                "international migration",
                "immigration",
                "immigrants",
                "migrants",
                "moving from abroad",
                "arrivals from abroad",
                "migration rate",
                "newcomers from abroad",
            ],
            "es": [
                "migración neta",
                "migración internacional",
                "inmigración",
                "inmigrantes",
                "migrantes",
                "llegadas del extranjero",
                "tasa de migración",
                "recién llegados",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("net_international_migration transform complete")


if __name__ == "__main__":
    main()
