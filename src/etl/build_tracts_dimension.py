"""Build the global census tracts dimension table.

Produces data/gold/_dimensions/tracts.parquet from the bronze reference pull
at data/bronze/census/reference/tracts/ (2020 Decennial P.L. 94-171 names +
population, 2020 Gazetteer land area): one row per 2020-vintage Georgia
census tract with its 11-digit GEOID, display name, containing county, land
area, and 2020 Census population.

Refresh the bronze first when needed:
    uv run python -m src.etl.census.reference.tracts.download

Usage:
    uv run python -m src.etl.build_tracts_dimension
"""

import json
import logging
import re
from pathlib import Path

import polars as pl

from src.utils.crosswalks import load_counties_dimension
from src.utils.dimension_contract_emitter import emit_tracts_contract

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/census/reference/tracts")
DEC_PL_FILE = BRONZE_DIR / "dec_pl_2020_tracts.json"
GAZETTEER_FILE = BRONZE_DIR / "2020_gaz_tracts_13.txt"

OUTPUT_DIR = Path("data/gold/_dimensions")
OUTPUT_FILE = OUTPUT_DIR / "tracts.parquet"

GA_TRACT_COUNT = 2796
GA_COUNTY_COUNT = 159
GA_POPULATION_2020 = 10_711_908
_GEOID_PATTERN = re.compile(r"^13\d{9}$")

COLUMN_ORDER = [
    "tract_geoid",
    "tract_name",
    "county_fips",
    "county_name",
    "land_area_sq_mi",
    "population_2020",
]


class DimensionBuildError(RuntimeError):
    """Raised when the freshly built dimension fails its health assertions."""


def _read_dec_pl() -> pl.DataFrame:
    """Read the P.L. 94-171 API response (row 0 = header) into a DataFrame."""
    rows = json.loads(DEC_PL_FILE.read_text())
    header, data = rows[0], rows[1:]
    df = pl.DataFrame(
        [dict(zip(header, row)) for row in data],
        schema=dict.fromkeys(header, pl.Utf8),
    )
    expected = {"NAME", "P1_001N", "state", "county", "tract"}
    missing = expected - set(df.columns)
    if missing:
        raise DimensionBuildError(
            f"tracts: dec/pl bronze missing expected columns {sorted(missing)}"
        )
    return df


def _read_gazetteer() -> pl.DataFrame:
    """Read the Gazetteer tracts file (tab-delimited; padded column names)."""
    df = pl.read_csv(GAZETTEER_FILE, separator="\t", infer_schema_length=0)
    df = df.rename({c: c.strip() for c in df.columns})
    for needed in ("GEOID", "ALAND_SQMI"):
        if needed not in df.columns:
            raise DimensionBuildError(
                f"tracts: gazetteer missing column {needed!r} (have {df.columns})"
            )
    return df.select(
        pl.col("GEOID").str.strip_chars().alias("tract_geoid"),
        pl.col("ALAND_SQMI")
        .str.strip_chars()
        .cast(pl.Float64, strict=True)
        .alias("land_area_sq_mi"),
    )


def build_tracts_dimension() -> pl.DataFrame:
    """Assemble the tracts dimension from the two bronze sources."""
    dec_pl = _read_dec_pl().select(
        (pl.col("state") + pl.col("county") + pl.col("tract")).alias("tract_geoid"),
        # NAME is "Census Tract 111, Fulton County, Georgia" (comma-separated
        # in 2020 dec/pl) — keep the tract part only; the county context
        # lives in county_fips / county_name. Tract numbers never contain
        # commas, and a semicolon split also holds if the API ever reverts
        # to the older "; " separator.
        pl.col("NAME")
        .str.split(",")
        .list.get(0)
        .str.split(";")
        .list.get(0)
        .str.strip_chars()
        .alias("tract_name"),
        (pl.col("state") + pl.col("county")).alias("county_fips"),
        pl.col("P1_001N").cast(pl.Int64, strict=True).alias("population_2020"),
    )

    gazetteer = _read_gazetteer()
    joined = dec_pl.join(gazetteer, on="tract_geoid", how="inner")
    if not (joined.height == dec_pl.height == gazetteer.height):
        raise DimensionBuildError(
            "tracts: dec/pl and gazetteer do not align 1:1 — "
            f"dec/pl {dec_pl.height}, gazetteer {gazetteer.height}, "
            f"joined {joined.height}"
        )

    counties = load_counties_dimension().select("county_fips", "county_name")
    df = joined.join(counties, on="county_fips", how="left")
    orphans = df.filter(pl.col("county_name").is_null())
    if orphans.height > 0:
        raise DimensionBuildError(
            "tracts: county_fips values missing from the counties dimension: "
            f"{sorted(orphans['county_fips'].unique().to_list())}"
        )

    return df.select(COLUMN_ORDER).sort("tract_geoid")


def _assert_tracts_health(df: pl.DataFrame) -> None:
    """Hard gates for the freshly built dimension."""
    if df.height != GA_TRACT_COUNT:
        raise DimensionBuildError(
            f"tracts: expected {GA_TRACT_COUNT} rows, got {df.height}"
        )
    dupes = df.filter(pl.col("tract_geoid").is_duplicated())
    if dupes.height > 0:
        raise DimensionBuildError(
            f"tracts: duplicate GEOIDs: {dupes['tract_geoid'].to_list()[:10]}"
        )
    bad_geoids = [
        v for v in df["tract_geoid"].to_list() if not v or not _GEOID_PATTERN.match(v)
    ]
    if bad_geoids:
        raise DimensionBuildError(f"tracts: malformed GEOIDs: {bad_geoids[:10]}")
    prefix_mismatch = df.filter(
        pl.col("county_fips") != pl.col("tract_geoid").str.slice(0, 5)
    )
    if prefix_mismatch.height > 0:
        raise DimensionBuildError(
            "tracts: county_fips does not match the GEOID prefix for: "
            f"{prefix_mismatch['tract_geoid'].to_list()[:10]}"
        )
    county_count = df["county_fips"].n_unique()
    if county_count != GA_COUNTY_COUNT:
        raise DimensionBuildError(
            f"tracts: expected tracts in all {GA_COUNTY_COUNT} counties, "
            f"found {county_count}"
        )
    empty_names = df.filter(
        pl.col("tract_name").is_null() | (pl.col("tract_name").str.len_chars() == 0)
    )
    if empty_names.height > 0:
        raise DimensionBuildError(
            f"tracts: empty names for: {empty_names['tract_geoid'].to_list()[:10]}"
        )
    negative_area = df.filter(pl.col("land_area_sq_mi") < 0)
    if negative_area.height > 0:
        raise DimensionBuildError(
            "tracts: negative land area for: "
            f"{negative_area['tract_geoid'].to_list()[:10]}"
        )
    population_total = df["population_2020"].sum()
    if population_total != GA_POPULATION_2020:
        raise DimensionBuildError(
            f"tracts: population_2020 sums to {population_total}, "
            f"expected {GA_POPULATION_2020} (GA 2020 Census total)"
        )


def main() -> None:
    """Build and export the tracts dimension table."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    df = build_tracts_dimension()
    _assert_tracts_health(df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df.write_parquet(OUTPUT_FILE)
    logger.info(f"Wrote {df.height} tracts to {OUTPUT_FILE}")

    # Emit the git-tracked ODCS contract for the global tracts dimension.
    contract = emit_tracts_contract()
    logger.info(f"Emitted tracts dimension contract to {contract}")

    # Run the contract's own quality SQL against the parquet just written.
    from src.utils import contract_reader
    from src.utils.validators import check_contract_quality_sql

    result = check_contract_quality_sql(
        OUTPUT_FILE, contract_reader.load_contract(contract)
    )
    if result.status == "fail":
        raise DimensionBuildError(
            f"tracts: contract quality checks failed — "
            f"{result.details or [result.message]}"
        )
    logger.info(f"tracts.parquet: {result.message}")


if __name__ == "__main__":
    main()
