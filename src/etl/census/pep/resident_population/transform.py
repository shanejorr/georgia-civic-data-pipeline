"""Transform the PEP city and town files into resident_population.

One row per July 1 estimate year x geography: the state, its 159 counties,
and every incorporated city and town (``place_fips``, FK to the places
dimension), carrying the Census Bureau's estimated number of residents
(``population``, the key metric).

Measure-family verdict (§2a, from the structure doc): SINGLE TOPIC, one
count. The sibling ``census/pep/resident_population_by_age_sex_race`` serves
the same July 1 population for the state and counties by age, sex and race;
its all-ages, both-sexes, all-races rows must equal this topic's state and
county rows (checked here when that topic's gold is present).

Sources (bronze-data-structure.md), one series per July 1
(``src/etl/census/pep/_population.py``):

- 2000-2009: ``sub-est00int.csv`` (2000s intercensal, national file).
- 2010-2019: ``sub-est2020int.csv`` (2010s intercensal, national file).
- 2020-2025: ``sub-est2025_13.csv`` (Vintage 2025, Georgia file).

Method:

- Georgia rows (``STATE == '13'``) at summary levels 040 (state), 050
  (county) and 162 (incorporated place) only. 157 (place-in-county parts and
  county remainders), 170 (consolidated city) and 172 (places within a
  consolidated city) would double-count; they are dropped and recorded as
  filtered rows. The 162 rows for Athens-Clarke and Augusta-Richmond are the
  consolidated governments' balances (the user's decision: the balance is the
  city), so the towns inside them that kept their own charters are not
  counted twice.
- The ``POPESTIMATE{YYYY}`` columns of each file's served years are
  unpivoted; the April 1 columns and the 2000s file's July 1, 2010 column are
  not served (2010 comes from the 2010s series).
- A place that changed code (Macon city -> Macon-Bibb County) is two places;
  the places dimension links them. A place has rows only for the years its
  files carry it.

Conventions (src/etl/census/CLAUDE.md, "Non-ACS sub_topics"):

- Detail levels: state, county, place. ``county_fips`` is set on county rows
  and ``place_fips`` on place rows; no always-NULL ``district_code`` /
  ``tract_geoid`` (the source has neither geography).
- All-Utf8 reads (zero-padded codes), strict integer casts: the source is
  verified all-integer with no suppression.
- No §4b mask: every value is a positive integer, and counties add up
  exactly to the state.
- Dedup tie-break is a documented no-op: each July 1 comes from one file.

Usage:
    uv run python -m src.etl.census.pep.resident_population.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.census._readers import require_columns
from src.etl.census.pep import _population as pop
from src.etl.census.pep.resident_population.download import BRONZE_DIR, FILES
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

TOPIC = "resident_population"
GOLD_DIR = Path("data/gold/census/resident_population")
SIBLING_GOLD = Path("data/gold/census/resident_population_by_age_sex_race")
PLACES_DIM = Path("data/gold/_dimensions/places.parquet")

SERIES_FILES: tuple[tuple[str, pop.Series], ...] = (
    ("sub-est00int.csv", pop.SERIES[0]),
    ("sub-est2020int.csv", pop.SERIES[1]),
    (f"sub-est{pop.VINTAGE}_13.csv", pop.SERIES[2]),
)
assert {f for f, _ in SERIES_FILES} <= {f.name for f in FILES}

SUMLEV_LEVEL = {"040": "state", "050": "county", "162": "place"}
# Summary levels present but not served (they would double-count).
SUMLEV_DROPPED = {
    "157": "part of a place in one county, or a county's unincorporated remainder",
    "170": "consolidated city (the whole government; its balance is the 162 row)",
    "172": "place within a consolidated city",
}

# Places per year, by series (structure doc): checked in the contract.
PLACES_2000S = 535
PLACES_LATER = 538
NUM_COUNTIES = 159

STANDARD_COLUMNS = ["year", "county_fips", "place_fips", "population", "detail_level"]
TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "place_fips": pl.Utf8,
    "population": pl.Int64,
    "detail_level": pl.Utf8,
}
METRIC_COLUMNS = ["population"]
NATURAL_KEYS = ["year", "county_fips", "place_fips"]
DEDUP_KEYS = {
    "state": ["year"],
    "county": ["year", "county_fips"],
    "place": ["year", "place_fips"],
}

QUALITY_CHECKS = [
    {
        "name": "counties_sum_to_state",
        "description": (
            "Strict partition: the 159 county rows add up EXACTLY to the state "
            "row (both geography columns NULL) in every year."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year,"
            " MAX(CASE WHEN county_fips IS NULL AND place_fips IS NULL THEN "
            "population END) AS state_row,"
            " SUM(CASE WHEN county_fips IS NOT NULL THEN population END) AS county_sum,"
            " COUNT(CASE WHEN county_fips IS NOT NULL THEN 1 END) AS n_counties"
            " FROM {object} GROUP BY year)"
            f" WHERE state_row IS NULL OR n_counties <> {NUM_COUNTIES} OR county_sum "
            "<> state_row"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_state_row_per_year",
        "description": "Shape: exactly one state row in every year.",
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year,"
            " COUNT(CASE WHEN county_fips IS NULL AND place_fips IS NULL THEN 1 END) "
            "AS n"
            " FROM {object} GROUP BY year) WHERE n <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "places_per_year",
        "description": (
            f"Shape: {PLACES_2000S} cities and towns in each 2000s year (2000s "
            f"intercensal series) and {PLACES_LATER} from 2010 on (2010s "
            "intercensal and Vintage 2025 series), as the structure doc counts."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(place_fips) AS n"
            " FROM {object} GROUP BY year)"
            f" WHERE n <> CASE WHEN year < 2010 THEN {PLACES_2000S} ELSE "
            f"{PLACES_LATER} END"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_geography_column_per_row",
        "description": (
            "county_fips and place_fips are never both set: a row is the "
            "state, a county, or a place."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND "
            "place_fips IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "places_smaller_than_state",
        "description": (
            "Every city or town has at least one resident and fewer people "
            "than the state in the same year."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} p JOIN (SELECT year, population AS state_pop"
            " FROM {object} WHERE county_fips IS NULL AND place_fips IS NULL) s"
            " ON p.year = s.year"
            " WHERE p.place_fips IS NOT NULL AND (p.population < 1 OR p.population >= "
            "s.state_pop)"
        ),
        "mustBe": 0,
    },
    {
        "name": "population_never_null",
        "description": (
            "PEP publishes every estimate with no suppression, so a NULL "
            "population can only be a transform defect."
        ),
        "dimension": "completeness",
        "query": "SELECT COUNT(*) FROM {object} WHERE population IS NULL",
        "mustBe": 0,
    },
]

LIMITATIONS = (
    pop.OPENING
    + "Figures can step at 2010 and 2020, where one series hands over to the "
    "next: for cities mostly new boundaries (Chamblee 9,907 to 27,000 in "
    "2010), for any place a revised census base (Tattnall County +5.8% in "
    "2020); do not read those changes as growth. Never add cities to get a "
    "county or the state: cities span counties and leave out unincorporated "
    "areas. "
    + pop.SERIES_LIMITATIONS
    + "City and town boundaries: each series estimates every year on the "
    "boundaries in force near its end (2000-2009 on 2010 boundaries, "
    "2010-2019 on 2020 boundaries, 2020 on, on January 1, 2025 boundaries). "
    "Annexations therefore never show inside a series but can show between "
    "them: 64 of 530 cities differ by more than 5% between the two series' "
    "July 1, 2010 figures (Chamblee 9,907 vs 27,000). For the same reason a "
    "city that incorporated during a series has figures for that series' "
    "earlier years (the area that became the city: Tucker, incorporated "
    "2016, has figures from 2010), and a city that dissolved during a series "
    "has none for that series at all (Ranger and Sunny Side end in 2019; "
    "Macon city, Payne, Helena and McRae end in 2009). A city whose "
    "government changed code is two places (Macon city through 2009, "
    "Macon-Bibb County from 2010); the places dimension links them. "
    "Athens-Clarke and Augusta-Richmond are served as the consolidated "
    "governments' balance, which leaves out the towns inside them with their "
    "own charters (Winterville and part of Bogart; Hephzibah and part of "
    "Blythe); the county rows are the whole county. Incorporated cities and "
    "towns only: unincorporated communities (census designated places such "
    "as Evans or Martinez) are not included. A city can span counties "
    "(Atlanta is in Fulton and DeKalb); the place_counties lookup table "
    "lists each place's counties. Counties keep their boundaries, and the "
    "159 counties add up exactly to the state in every year."
)

COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": pop.LAST_YEAR,
        "description": (
            "Estimate year: the population on July 1 of this year. "
            f"{pop.FIRST_YEAR}-2019 are final intercensal estimates; "
            f"2020-{pop.LAST_YEAR} are Vintage {pop.VINTAGE} postcensal "
            "estimates."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "example": "13121",
        "description": (
            "5-digit county FIPS code (state 13 + county). Set on county rows; "
            "NULL on the state row and on city and town rows."
        ),
    },
    {
        "name": "place_fips",
        "type": "string",
        "example": "1304000",
        "description": (
            "7-digit Census place code of a city or town (state 13 + 5-digit "
            "place code; FK to the places dimension). Set on city and town "
            "rows; NULL on the state and county rows."
        ),
    },
    {
        "name": "population",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "label": "Population",
        "example": 529110,
        "null_meaning": (
            "Never NULL: PEP publishes every estimate, with no suppression."
        ),
        "short_description": "Estimated number of residents on July 1.",
        "description": (
            "Estimated resident population on July 1 of the year, as published "
            "by the Census Bureau's Population Estimates Program: everyone "
            "whose usual home is in the area, including people in group "
            "quarters such as dorms, prisons and nursing homes. Modeled from "
            "the census, births, deaths and migration; no margin of error is "
            "published."
        ),
    },
]


def read_series(
    name: str, series: pop.Series, manifest: TransformManifest
) -> pl.DataFrame:
    """One file -> tidy rows (year, county_fips, place_fips, population)."""
    path = BRONZE_DIR / name
    df, loss = read_bronze_file(
        path, infer_schema_length=0, return_loss=True, encoding="utf8-lossy"
    )
    manifest.record_read_loss(
        series.first_year, path.name, loss["raw_rows"], loss["parsed_rows"]
    )
    manifest.record_file(path, series.first_year, series.key, df.height, df.columns)
    pop_cols = [f"POPESTIMATE{y}" for y in series.years]
    require_columns(df, ["SUMLEV", "STATE", "COUNTY", "PLACE", *pop_cols], path.name)

    ga = df.filter(pl.col("STATE") == pop.GEORGIA_STATE_FIPS)
    manifest.add_note(
        f"{name}_georgia_filter", {"file_rows": df.height, "georgia_rows": ga.height}
    )
    unknown = set(ga["SUMLEV"].unique()) - set(SUMLEV_LEVEL) - set(SUMLEV_DROPPED)
    if unknown:
        raise ValueError(f"{name}: unexpected summary levels {sorted(unknown)}")
    dropped = ga.filter(~pl.col("SUMLEV").is_in(list(SUMLEV_LEVEL)))
    for sumlev, n in dropped.group_by("SUMLEV").len().iter_rows():
        for year in series.years:
            manifest.record_filtered(
                year, n, f"SUMLEV {sumlev}: {SUMLEV_DROPPED[sumlev]}"
            )
    kept = ga.filter(pl.col("SUMLEV").is_in(list(SUMLEV_LEVEL))).with_columns(
        detail_level=pl.col("SUMLEV").replace_strict(SUMLEV_LEVEL)
    )
    manifest.record_categorical(
        "detail_level", SUMLEV_LEVEL, kept["SUMLEV"], kept["detail_level"]
    )
    for year in series.years:
        manifest.record_bronze(year, ga.height)

    null_str = pl.lit(None, dtype=pl.Utf8)
    kept = kept.with_columns(
        pl.when(pl.col("detail_level") == "county")
        .then(pl.col("STATE") + pl.col("COUNTY"))
        .otherwise(null_str)
        .alias("county_fips"),
        pl.when(pl.col("detail_level") == "place")
        .then(pl.col("STATE") + pl.col("PLACE"))
        .otherwise(null_str)
        .alias("place_fips"),
    )
    return pl.concat(
        [
            kept.select(
                pl.lit(year, dtype=pl.Int32).alias("year"),
                "county_fips",
                "place_fips",
                pl.col(f"POPESTIMATE{year}")
                .cast(pl.Int64, strict=True)
                .alias("population"),
                "detail_level",
            )
            for year in series.years
        ]
    )


def check_against_sibling(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """State and county totals must equal the age/sex/race topic's totals."""
    if not SIBLING_GOLD.exists():
        logger.warning(
            f"{SIBLING_GOLD} not built; skipping the cross-topic total check"
        )
        manifest.add_note(
            "sibling_total_check",
            {"status": "skipped", "reason": "sibling gold not built"},
        )
        return
    sib = (
        pl.read_parquet(SIBLING_GOLD / "**/*.parquet", hive_partitioning=True)
        .filter(
            (pl.col("demographic") == "all")
            & (pl.col("age_bracket") == "all")
            & (pl.col("sex") == "all")
        )
        .select(
            pl.col("year").cast(pl.Int32),
            "county_fips",
            pl.col("population").alias("sibling"),
        )
    )
    mine = df.filter(pl.col("detail_level") != "place").select(
        "year", "county_fips", "population"
    )
    j = mine.join(
        sib, on=["year", "county_fips"], how="full", coalesce=True, nulls_equal=True
    )
    off = j.filter(
        pl.col("population").is_null()
        | pl.col("sibling").is_null()
        | (pl.col("population") != pl.col("sibling"))
    )
    manifest.add_note(
        "sibling_total_check",
        {
            "status": "pass" if off.height == 0 else "fail",
            "rows_compared": j.height,
            "differences": off.height,
        },
    )
    if off.height:
        raise ValueError(
            f"state/county totals differ from {SIBLING_GOLD.name} on {off.height} "
            f"rows: {off.head(5).rows()}"
        )
    logger.info(
        f"State and county totals equal {SIBLING_GOLD.name}'s on all {j.height} rows"
    )


def check_against_places_dimension(df: pl.DataFrame) -> None:
    """Each place's years must be exactly the dimension's first_year-last_year."""
    dim = pl.read_parquet(PLACES_DIM, columns=["place_fips", "first_year", "last_year"])
    span = (
        df.filter(pl.col("detail_level") == "place")
        .group_by("place_fips")
        .agg(
            pl.col("year").min().alias("lo"),
            pl.col("year").max().alias("hi"),
            pl.col("year").n_unique().alias("n"),
        )
    )
    j = span.join(dim, on="place_fips", how="full", coalesce=True)
    off = j.filter(
        pl.col("lo").is_null()
        | pl.col("first_year").is_null()
        | (pl.col("lo") != pl.col("first_year"))
        | (pl.col("hi") != pl.col("last_year"))
        | (pl.col("n") != pl.col("hi") - pl.col("lo") + 1)
    )
    if off.height:
        raise ValueError(
            f"place years disagree with the places dimension: {off.head(5).rows()}"
        )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    frames = [read_series(name, series, manifest) for name, series in SERIES_FILES]
    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is a no-op by construction (each July 1 is read from exactly
    # one file); the explicit sort_col keeps the decision documented.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="population")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    check_against_places_dimension(combined)
    check_against_sibling(combined, manifest)

    spike = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike.details}")
    validate_output(combined, required_non_null=["year", "population"])
    combined = combined.sort("year", "detail_level", "county_fips", "place_fips")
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
        title="Population (Census Estimates)",
        summary=(
            "Yearly July 1 population of Georgia, each county, and each city "
            "and town, from the Census Bureau's official estimates, "
            f"{pop.FIRST_YEAR}-{pop.LAST_YEAR}."
        ),
        description=(
            "The U.S. Census Bureau's official estimates of how many people "
            "lived in Georgia, each of its 159 counties, and each of its "
            "incorporated cities and towns on July 1 of each year, "
            f"{pop.FIRST_YEAR} to {pop.LAST_YEAR}. One number per place and "
            "year, from the Population Estimates Program (PEP): final "
            "intercensal estimates for 2000-2019 and the Vintage "
            f"{pop.VINTAGE} estimates for 2020 on. Use this topic for 'how many "
            "people live in' a city, town or county and how that has changed. "
            "For the state and counties by age, sex or race, use "
            "resident_population_by_age_sex_race; for school districts or "
            "census tracts, use the ACS population_by_age and "
            "population_by_race topics."
        ),
        columns=COLUMNS,
        source=(
            "U.S. Census Bureau, Population Estimates Program: city and town "
            f"population files (SUB-EST00INT, SUB-EST2020INT, SUB-EST{pop.VINTAGE})"
        ),
        source_url="https://www.census.gov/programs-surveys/popest.html",
        update_frequency="annual",
        year_range=(pop.FIRST_YEAR, pop.LAST_YEAR),
        limitations=LIMITATIONS,
        usage=(
            "Star-schema fact table at state, county and city/town grain. Join "
            "the counties dimension on county_fips (county rows) and the "
            "places dimension on place_fips (city and town rows). Never add "
            "cities to get a county or the state: cities cover only part of "
            "each county and can span counties."
        ),
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "city population",
                "town population",
                "county population",
                "how many people live in",
                "population growth",
                "official population estimate",
                "number of residents",
                "inhabitants",
                "July 1 population",
            ],
            "es": [
                "población de la ciudad",
                "población del pueblo",
                "población del condado",
                "cuántas personas viven en",
                "crecimiento de la población",
                "estimación oficial de población",
                "número de habitantes",
                "habitantes",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows")


if __name__ == "__main__":
    main()
