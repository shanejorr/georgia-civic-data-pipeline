"""Build the global places (cities and towns) dimension and its county bridge.

Produces two lookup tables:

- ``data/gold/_dimensions/places.parquet``: one row per Georgia incorporated
  place (city, town or consolidated government) the Census Bureau's
  Population Estimates Program has estimated since 2000, keyed by the 7-digit
  ``place_fips`` (state 13 + 5-digit place code).
- ``data/gold/_dimensions/place_counties.parquet``: one row per place and
  county it lies in (55 places span more than one county), with the share of
  the place's population living in that county.

Sources:

- The PEP city and town files in ``data/bronze/census/pep/resident_population/``
  (the same files the ``resident_population`` topic serves): names, codes,
  which years each place has estimates, and the place-in-county parts
  (SUMLEV 157; PLACE 99990, a county's unincorporated remainder, is not a place).
- The 2025 Census Gazetteer (``data/bronze/census/reference/place_gazetteer/``):
  land area and internal point for every place in Vintage 2025.

Rules:

- Places are SUMLEV 162 rows, keyed by place code. A place's attributes come
  from the latest file it appears in; ``active`` is true when it is in Vintage
  2025.
- The two consolidated-city balances (Athens-Clarke, Augusta-Richmond) ARE the
  city: their 162 rows exclude the towns inside them that kept their own
  charters (Winterville, part of Bogart; Hephzibah, part of Blythe).
- ``consolidated_county_fips``: for the eight consolidated city-county
  governments, the county they govern (pinned in ``CONSOLIDATED`` and checked
  against the data: the place holds at least 97% of that county's people).
- ``successor_place_fips`` (pinned in ``SUCCESSORS``): the place that took over
  a dissolved or merged place's area.

Usage:
    uv run python -m src.etl.build_places_dimension
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.census.pep import _population as pop
from src.utils.dimension_contract_emitter import (
    PLACE_TYPES,
    emit_place_counties_contract,
    emit_places_contract,
)

logger = logging.getLogger(__name__)

PEP_DIR = Path("data/bronze/census/pep/resident_population")
GAZETTEER = Path("data/bronze/census/reference/place_gazetteer/2025_gaz_place_13.txt")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")

OUTPUT_DIR = Path("data/gold/_dimensions")
PLACES_FILE = OUTPUT_DIR / "places.parquet"
PLACE_COUNTIES_FILE = OUTPUT_DIR / "place_counties.parquet"

# The city and town files, oldest first, with the July 1 years each serves
# (one series per year; src/etl/census/pep/_population.py).
PEP_FILES: tuple[tuple[str, pop.Series], ...] = (
    ("sub-est00int.csv", pop.SERIES[0]),
    ("sub-est2020int.csv", pop.SERIES[1]),
    (f"sub-est{pop.VINTAGE}_13.csv", pop.SERIES[2]),
)
COUNTY_BALANCE_PLACE = "99990"

# Consolidated city-county governments -> the county each governs. Checked
# against the data in _check_consolidated.
CONSOLIDATED: dict[str, str] = {
    "1303440": "13059",  # Athens-Clarke County unified government (balance)
    "1304204": "13245",  # Augusta-Richmond County consolidated government (balance)
    "1319000": "13215",  # Columbus city (Columbus Consolidated Government)
    "1321017": "13053",  # Cusseta-Chattahoochee County unified government
    "1326156": "13101",  # Echols County consolidated government
    "1332528": "13239",  # Georgetown-Quitman County unified government
    "1349008": "13021",  # Macon-Bibb County
    "1381128": "13307",  # Webster County unified government
}

# Dissolved or merged places -> the place that took over their area.
SUCCESSORS: dict[str, str] = {
    "1337816": "1349100",  # Helena city -> McRae-Helena city (2015 merger)
    "1349084": "1349100",  # McRae city -> McRae-Helena city
    "1349000": "1349008",  # Macon city -> Macon-Bibb County (2014 consolidation)
    "1359584": "1349008",  # Payne city -> Macon-Bibb County (dissolved into it)
}

# Name suffix (Census legal description) -> place_type, longest first.
NAME_SUFFIXES: tuple[tuple[str, str], ...] = (
    (" unified government (balance)", "consolidated_government"),
    (" consolidated government (balance)", "consolidated_government"),
    (" unified government", "consolidated_government"),
    (" consolidated government", "consolidated_government"),
    (" city", "city"),
    (" town", "town"),
)
# Places whose Census name carries no legal suffix.
NO_SUFFIX_TYPES: dict[str, str] = {
    "1349008": "consolidated_government"
}  # Macon-Bibb County

COLUMN_ORDER = [
    "place_fips",
    "place_name",
    "place_type",
    "county_fips",
    "consolidated_county_fips",
    "active",
    "first_year",
    "last_year",
    "successor_place_fips",
    "land_area_sq_mi",
    "latitude",
    "longitude",
]
BRIDGE_COLUMNS = [
    "place_fips",
    "county_fips",
    "is_primary_county",
    "population_share",
    "share_year",
]


class DimensionBuildError(RuntimeError):
    """Raised when the freshly built dimension fails its health assertions."""


def _read_pep(name: str) -> pl.DataFrame:
    df = pl.read_csv(PEP_DIR / name, infer_schema_length=0, encoding="utf8-lossy")
    return df.filter(pl.col("STATE") == pop.GEORGIA_STATE_FIPS)


def _name_and_type(full: pl.Series, codes: pl.Series) -> pl.DataFrame:
    """Split the Census name into the plain name and a place_type."""
    names, types = [], []
    for name, code in zip(full.to_list(), codes.to_list(), strict=True):
        for suffix, ptype in NAME_SUFFIXES:
            if name.endswith(suffix):
                base = name[: -len(suffix)]
                if "government" in suffix:
                    base = name.removesuffix(" (balance)")
                names.append(base)
                types.append(ptype)
                break
        else:
            if code not in NO_SUFFIX_TYPES:
                raise DimensionBuildError(
                    f"place {code} {name!r}: no known name suffix"
                )
            names.append(name)
            types.append(NO_SUFFIX_TYPES[code])
    return pl.DataFrame({"place_name": names, "place_type": types})


def _places_by_file() -> tuple[pl.DataFrame, pl.DataFrame]:
    """Every place row and every place-in-county part, tagged by file order."""
    places, parts = [], []
    for order, (name, series) in enumerate(PEP_FILES):
        df = _read_pep(name)
        last = f"POPESTIMATE{series.last_year}"
        p = df.filter(pl.col("SUMLEV") == "162").select(
            (pl.col("STATE") + pl.col("PLACE")).alias("place_fips"),
            pl.col("NAME").alias("census_name"),
            pl.lit(order).alias("file_order"),
            pl.lit(series.first_year).alias("series_first"),
            pl.lit(series.last_year).alias("series_last"),
            pl.col(last).cast(pl.Int64, strict=True).alias("place_population"),
        )
        q = df.filter(
            (pl.col("SUMLEV") == "157") & (pl.col("PLACE") != COUNTY_BALANCE_PLACE)
        ).select(
            (pl.col("STATE") + pl.col("PLACE")).alias("place_fips"),
            (pl.col("STATE") + pl.col("COUNTY")).alias("county_fips"),
            pl.lit(order).alias("file_order"),
            pl.lit(series.last_year).alias("share_year"),
            pl.col(last).cast(pl.Int64, strict=True).alias("part_population"),
        )
        missing_parts = set(p["place_fips"]) - set(q["place_fips"])
        if missing_parts:
            raise DimensionBuildError(
                f"{name}: places with no county part: {sorted(missing_parts)}"
            )
        sums = q.group_by("place_fips").agg(pl.col("part_population").sum())
        off = p.join(sums, on="place_fips").filter(
            pl.col("place_population") != pl.col("part_population")
        )
        if off.height:
            raise DimensionBuildError(
                f"{name}: county parts do not add up to the place: {off.head(3).rows()}"
            )
        places.append(p)
        parts.append(q)
    return pl.concat(places), pl.concat(parts)


def build() -> tuple[pl.DataFrame, pl.DataFrame]:
    rows, parts = _places_by_file()
    latest_order = rows.group_by("place_fips").agg(
        pl.col("file_order").max().alias("latest")
    )
    years = rows.group_by("place_fips").agg(
        pl.col("series_first").min().alias("first_year"),
        pl.col("series_last").max().alias("last_year"),
    )
    latest = rows.join(latest_order, on="place_fips").filter(
        pl.col("file_order") == pl.col("latest")
    )
    latest = latest.with_columns(
        _name_and_type(latest["census_name"], latest["place_fips"])
    ).join(years, on="place_fips")
    newest = len(PEP_FILES) - 1

    # The bridge: each place's county parts in the latest file it appears in.
    bridge = (
        parts.join(latest.select("place_fips", "latest"), on="place_fips")
        .filter(pl.col("file_order") == pl.col("latest"))
        .with_columns(
            (
                pl.col("part_population")
                / pl.col("part_population").sum().over("place_fips")
            ).alias("population_share")
        )
    )
    # The primary county holds the largest share (ties broken by county code,
    # so the choice is deterministic).
    primary = (
        bridge.sort(
            ["place_fips", "population_share", "county_fips"],
            descending=[False, True, False],
        )
        .group_by("place_fips", maintain_order=True)
        .first()
        .select("place_fips", pl.col("county_fips").alias("primary_county"))
    )
    bridge = bridge.join(primary, on="place_fips").with_columns(
        (pl.col("county_fips") == pl.col("primary_county")).alias("is_primary_county")
    )

    gaz = _read_gazetteer()
    places = (
        latest.join(primary, on="place_fips")
        .join(gaz, on="place_fips", how="left")
        .with_columns(
            pl.col("primary_county").alias("county_fips"),
            pl.col("place_fips")
            .replace_strict(CONSOLIDATED, default=None, return_dtype=pl.Utf8)
            .alias("consolidated_county_fips"),
            (pl.col("latest") == newest).alias("active"),
            pl.col("place_fips")
            .replace_strict(SUCCESSORS, default=None, return_dtype=pl.Utf8)
            .alias("successor_place_fips"),
            pl.col("first_year").cast(pl.Int32),
            pl.col("last_year").cast(pl.Int32),
        )
        .select(COLUMN_ORDER)
        .sort("place_fips")
    )
    bridge = (
        bridge.with_columns(pl.col("share_year").cast(pl.Int32))
        .select(BRIDGE_COLUMNS)
        .sort("place_fips", "county_fips")
    )
    return places, bridge


def _read_gazetteer() -> pl.DataFrame:
    gaz = pl.read_csv(
        GAZETTEER, separator="|", infer_schema_length=0, encoding="utf8-lossy"
    )
    gaz = gaz.rename({c: c.strip() for c in gaz.columns})
    return (
        gaz.select(
            pl.col("GEOID").alias("place_fips"),
            pl.col("ALAND_SQMI").cast(pl.Float64, strict=True).alias("land_area_sq_mi"),
            pl.col("INTPTLAT").cast(pl.Float64, strict=True).alias("latitude"),
            pl.col("INTPTLONG").cast(pl.Float64, strict=True).alias("longitude"),
            pl.col("LSAD"),
        )
        .filter(pl.col("LSAD") != "57")
        .drop("LSAD")
    )  # 57 = census designated place


def _check(places: pl.DataFrame, bridge: pl.DataFrame) -> None:
    if places["place_fips"].is_duplicated().any():
        raise DimensionBuildError("places: duplicate place_fips")
    if not places["place_fips"].str.contains(r"^13\d{5}$").all():
        raise DimensionBuildError("places: malformed place_fips")
    if set(places["place_type"]) - set(PLACE_TYPES):
        raise DimensionBuildError(
            f"places: unknown place_type {set(places['place_type']) - set(PLACE_TYPES)}"
        )
    active = places.filter(pl.col("active"))
    newest = _read_pep(PEP_FILES[-1][0]).filter(pl.col("SUMLEV") == "162")
    if active.height != newest.height:
        raise DimensionBuildError(
            f"places: {active.height} active, Vintage {pop.VINTAGE} has {newest.height}"
        )
    no_gaz = active.filter(pl.col("land_area_sq_mi").is_null())["place_fips"].to_list()
    if no_gaz:
        raise DimensionBuildError(
            f"places: active places missing from the Gazetteer: {no_gaz}"
        )
    if places.filter(
        ~pl.col("active") & pl.col("land_area_sq_mi").is_not_null()
    ).height:
        raise DimensionBuildError("places: an inactive place has Gazetteer attributes")
    gaz_ids = set(_read_gazetteer()["place_fips"])
    if gaz_ids != set(active["place_fips"]):
        raise DimensionBuildError(
            f"places: Gazetteer incorporated places differ from Vintage {pop.VINTAGE}: "
            f"{sorted(gaz_ids ^ set(active['place_fips']))}"
        )
    for code, successor in SUCCESSORS.items():
        row = places.filter(pl.col("place_fips") == code)
        if row.height != 1 or row["active"][0]:
            raise DimensionBuildError(
                f"places: successor source {code} must be an inactive place"
            )
        if not places.filter(
            (pl.col("place_fips") == successor) & pl.col("active")
        ).height:
            raise DimensionBuildError(
                f"places: successor {successor} must be an active place"
            )
    counties = set(
        pl.read_parquet(COUNTIES_DIM, columns=["county_fips"])["county_fips"]
    )
    if set(bridge["county_fips"]) - counties or set(places["county_fips"]) - counties:
        raise DimensionBuildError(
            "places: a county code is not in the counties dimension"
        )
    if set(bridge["place_fips"]) != set(places["place_fips"]):
        raise DimensionBuildError("place_counties: place set differs from places")
    shares = bridge.group_by("place_fips").agg(
        pl.col("population_share").sum(), pl.col("is_primary_county").sum()
    )
    if shares.filter(
        ((pl.col("population_share") - 1).abs() > 1e-9)
        | (pl.col("is_primary_county") != 1)
    ).height:
        raise DimensionBuildError(
            "place_counties: shares must add up to 1 with one primary county per place"
        )
    _check_consolidated(places, bridge)


def _check_consolidated(places: pl.DataFrame, bridge: pl.DataFrame) -> None:
    """Each pinned consolidated government holds >= 97% of its county's people,
    and no other place holds more than 95% of any county."""
    cty = (
        _read_pep(PEP_FILES[-1][0])
        .filter(pl.col("SUMLEV") == "050")
        .select(
            (pl.col("STATE") + pl.col("COUNTY")).alias("county_fips"),
            pl.col(f"POPESTIMATE{pop.VINTAGE}").cast(pl.Int64).alias("county_pop"),
        )
    )
    plc = (
        _read_pep(PEP_FILES[-1][0])
        .filter(pl.col("SUMLEV") == "162")
        .select(
            (pl.col("STATE") + pl.col("PLACE")).alias("place_fips"),
            pl.col(f"POPESTIMATE{pop.VINTAGE}").cast(pl.Int64).alias("place_pop"),
        )
    )
    share = (
        bridge.filter(pl.col("share_year") == pop.VINTAGE)
        .join(plc, on="place_fips")
        .join(cty, on="county_fips")
        .with_columns(
            (
                pl.col("population_share") * pl.col("place_pop") / pl.col("county_pop")
            ).alias("of_county")
        )
    )
    big = set(share.filter(pl.col("of_county") > 0.95)["place_fips"])
    if big != set(CONSOLIDATED):
        raise DimensionBuildError(
            "places: consolidated governments differ from the data: "
            f"{sorted(big ^ set(CONSOLIDATED))}"
        )
    for code, county in CONSOLIDATED.items():
        hit = share.filter(
            (pl.col("place_fips") == code) & (pl.col("county_fips") == county)
        )
        if hit.height != 1 or hit["of_county"][0] < 0.97:
            raise DimensionBuildError(f"places: {code} does not govern {county}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    places, bridge = build()
    _check(places, bridge)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    places.write_parquet(PLACES_FILE)
    bridge.write_parquet(PLACE_COUNTIES_FILE)
    logger.info(
        f"Wrote {places.height} places ({places['active'].sum()} active) to "
        f"{PLACES_FILE} "
        f"and {bridge.height} place-county rows to {PLACE_COUNTIES_FILE}"
    )

    from src.utils import contract_reader
    from src.utils.validators import check_contract_quality_sql

    for path, emit in (
        (PLACES_FILE, emit_places_contract),
        (PLACE_COUNTIES_FILE, emit_place_counties_contract),
    ):
        contract = emit()
        result = check_contract_quality_sql(
            path, contract_reader.load_contract(contract)
        )
        if result.status == "fail":
            raise DimensionBuildError(
                f"{path.name}: contract quality checks failed — "
                f"{result.details or [result.message]}"
            )
        logger.info(f"{path.name}: {result.message} ({contract})")


if __name__ == "__main__":
    main()
