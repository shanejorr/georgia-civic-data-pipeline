"""Build the global census block groups dimension table.

Produces data/gold/_dimensions/block_groups.parquet from the bronze reference
pull at data/bronze/census/reference/block_groups/ (2020 Decennial P.L.
94-171 names, population, housing units and households) and the land area of
the 2020 TIGER/Line blocks each block group is made of (the block layer,
data/gold/education/_geometries/census_blocks_2020.parquet, built from
census/reference/blocks): one row per 2020-vintage Georgia block group.

Health gates: exactly 7,446 block groups, the same set as the block layer;
population and housing units equal the block layer's sums per block group;
population sums to each tract's tracts-dimension population and to the
state total; every containing tract is in the tracts dimension.

Refresh the bronze first when needed:
    uv run python -m src.etl.census.reference.block_groups.download

Usage:
    uv run python -m src.etl.build_block_groups_dimension
"""

import json
import logging
import re
from pathlib import Path

import polars as pl

from src.utils.dimension_contract_emitter import (
    GA_BLOCK_GROUP_COUNT,
    emit_block_groups_contract,
)

logger = logging.getLogger(__name__)

BRONZE_FILE = Path(
    "data/bronze/census/reference/block_groups/dec_pl_2020_block_groups.json"
)
BLOCKS_LAYER = Path("data/gold/education/_geometries/census_blocks_2020.parquet")
TRACTS_DIM = Path("data/gold/_dimensions/tracts.parquet")

OUTPUT_DIR = Path("data/gold/_dimensions")
OUTPUT_FILE = OUTPUT_DIR / "block_groups.parquet"

GA_POPULATION_2020 = 10_711_908
# Georgia's 2020 P.L. 94-171 state totals (H1_001N, H1_002N; API 2026-10-04).
GA_HOUSING_UNITS_2020 = 4_410_956
GA_HOUSEHOLDS_2020 = 4_020_808
SQ_M_PER_SQ_MI = 2_589_988.110336
_GEOID_PATTERN = re.compile(r"^13\d{10}$")

COLUMN_ORDER = [
    "block_group_geoid",
    "block_group_name",
    "tract_geoid",
    "county_fips",
    "land_area_sq_mi",
    "population_2020",
    "housing_units_2020",
    "households_2020",
]


class DimensionBuildError(RuntimeError):
    """Raised when the freshly built dimension fails its health assertions."""


def _read_dec_pl() -> pl.DataFrame:
    rows = json.loads(BRONZE_FILE.read_text())
    header, data = rows[0], rows[1:]
    df = pl.DataFrame(data, schema=dict.fromkeys(header, pl.Utf8), orient="row")
    return df.select(
        (
            pl.col("state") + pl.col("county") + pl.col("tract") + pl.col("block group")
        ).alias("block_group_geoid"),
        # "Block Group 2, Census Tract 9501, Appling County, Georgia" -> drop
        # the state: every row is Georgia.
        pl.col("NAME").str.strip_suffix(", Georgia").alias("block_group_name"),
        pl.col("P1_001N").cast(pl.Int64, strict=True).alias("population_2020"),
        pl.col("H1_001N").cast(pl.Int64, strict=True).alias("housing_units_2020"),
        pl.col("H1_002N").cast(pl.Int64, strict=True).alias("households_2020"),
    )


def build_block_groups_dimension() -> pl.DataFrame:
    pl_df = _read_dec_pl()
    blocks = pl.read_parquet(
        BLOCKS_LAYER,
        columns=["block_geoid", "population", "housing_units", "land_area_m2"],
    )
    layer = blocks.group_by(
        pl.col("block_geoid").str.slice(0, 12).alias("block_group_geoid")
    ).agg(
        pl.col("population").sum().alias("_layer_population"),
        pl.col("housing_units").sum().alias("_layer_housing_units"),
        pl.col("land_area_m2").sum().alias("_land_m2"),
    )
    joined = pl_df.join(layer, on="block_group_geoid", how="full", coalesce=True)
    unmatched = joined.filter(
        pl.col("population_2020").is_null() | pl.col("_layer_population").is_null()
    )
    if unmatched.height:
        raise DimensionBuildError(
            f"block groups: P.L. and block layer differ on {unmatched.height} "
            f"block groups, e.g. {unmatched['block_group_geoid'].to_list()[:5]}"
        )
    mismatch = joined.filter(
        (pl.col("population_2020") != pl.col("_layer_population"))
        | (pl.col("housing_units_2020") != pl.col("_layer_housing_units"))
    )
    if mismatch.height:
        raise DimensionBuildError(
            f"block groups: P.L. counts differ from the block layer's sums on "
            f"{mismatch.height} block groups, e.g. {mismatch.head(3).rows()}"
        )
    df = joined.with_columns(
        pl.col("block_group_geoid").str.slice(0, 11).alias("tract_geoid"),
        pl.col("block_group_geoid").str.slice(0, 5).alias("county_fips"),
        (pl.col("_land_m2") / SQ_M_PER_SQ_MI).round(3).alias("land_area_sq_mi"),
    )
    return df.select(COLUMN_ORDER).sort("block_group_geoid")


def _assert_health(df: pl.DataFrame) -> None:
    if df.height != GA_BLOCK_GROUP_COUNT:
        raise DimensionBuildError(
            f"block groups: {df.height} rows, expected {GA_BLOCK_GROUP_COUNT}"
        )
    if df["block_group_geoid"].is_duplicated().any():
        raise DimensionBuildError("block groups: duplicate GEOIDs")
    bad = [v for v in df["block_group_geoid"].to_list() if not _GEOID_PATTERN.match(v)]
    if bad:
        raise DimensionBuildError(f"block groups: malformed GEOIDs {bad[:5]}")
    if df["population_2020"].sum() != GA_POPULATION_2020:
        raise DimensionBuildError(
            f"block groups: population sums to {df['population_2020'].sum()}, "
            f"expected {GA_POPULATION_2020}"
        )
    for col, total in (
        ("housing_units_2020", GA_HOUSING_UNITS_2020),
        ("households_2020", GA_HOUSEHOLDS_2020),
    ):
        if df[col].sum() != total:
            raise DimensionBuildError(
                f"block groups: {col} sums to {df[col].sum()}, expected {total}"
            )
    tracts = pl.read_parquet(TRACTS_DIM, columns=["tract_geoid", "population_2020"])
    by_tract = df.group_by("tract_geoid").agg(pl.col("population_2020").sum())
    check = by_tract.join(tracts, on="tract_geoid", how="full", coalesce=True)
    off = check.filter(
        pl.col("population_2020").is_null()
        | pl.col("population_2020_right").is_null()
        | (pl.col("population_2020") != pl.col("population_2020_right"))
    )
    if off.height:
        raise DimensionBuildError(
            f"block groups: tract populations differ from the tracts dimension "
            f"on {off.height} tracts, e.g. {off.head(3).rows()}"
        )
    if df.filter(pl.col("households_2020") > pl.col("housing_units_2020")).height:
        raise DimensionBuildError("block groups: households exceed housing units")


def main() -> None:
    """Build and export the block groups dimension table."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    df = build_block_groups_dimension()
    _assert_health(df)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df.write_parquet(OUTPUT_FILE)
    logger.info(f"Wrote {df.height} block groups to {OUTPUT_FILE}")

    contract = emit_block_groups_contract()
    logger.info(f"Emitted block groups dimension contract to {contract}")

    from src.utils import contract_reader
    from src.utils.validators import check_contract_quality_sql

    result = check_contract_quality_sql(
        OUTPUT_FILE, contract_reader.load_contract(contract)
    )
    if result.status == "fail":
        raise DimensionBuildError(
            f"block groups: contract quality checks failed — "
            f"{result.details or [result.message]}"
        )
    logger.info(f"block_groups.parquet: {result.message}")


if __name__ == "__main__":
    main()
