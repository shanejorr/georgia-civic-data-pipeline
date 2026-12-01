"""Build the reference geometry layers the school attendance-zone build uses.

Writes three GeoParquet files under ``data/gold/education/_geometries/`` from
the Census reference bronze (``data/bronze/census/reference/``):

``school_district_boundaries.parquet``
    One row per boundary piece, keyed by ``district_code`` through the
    districts dimension's ``district_census_id``:

    - ``unified`` — the TIGER/Line unified school district outline of each of
      the 180 standard districts (grades pk-12).
    - ``secondary_extension`` — territory where a standard district serves
      only some grades (``grade_low``-``grade_high``), over a Department of
      Defense district. On Fort Benning (Fort Moore) the Department of
      Defense runs the K-8 schools and Muscogee and Chattahoochee counties
      serve high school, so TIGER carries those two pieces (grades 09-12) in
      its secondary-only file. Fort Stewart's own schools teach PK-6 and its
      grades 7-12 attend Liberty County's schools, but TIGER files Fort
      Stewart as a unified PK-12 district with no secondary piece, so the
      Liberty County part of it is added here (``DODEA_SERVICE``) as Liberty's
      extension for grades 07-12. A zone may cover an extension only at the
      grades it serves.
    - ``dodea`` — Department of Defense school districts (Fort Stewart's
      unified district, Fort Benning's K-8 district). No Georgia public
      school district serves their other grades there, so the lookup can say
      so.

``census_tract_boundaries.parquet``
    The 2,796 2020 census tracts, matching the tracts dimension.

``census_blocks_2020.parquet``
    The 232,717 2020 census blocks with 2020 P.L. 94-171 population (total,
    18 and over, under 18), housing units, interior point, and the school
    district each block was tabulated in (the 2020 Block Assignment File).
    Build input for the zone x tract crosswalk and block snapping; not served.

TIGER coordinates are NAD83 and are relabeled as OGC:CRS84 without a datum
shift (about a metre in Georgia; see ``src/utils/geo/crs.py``).

Refresh the bronze first when needed:
    uv run python -m src.etl.census.reference.school_districts.download
    uv run python -m src.etl.census.reference.tract_boundaries.download
    uv run python -m src.etl.census.reference.blocks.download

Usage:
    uv run python -m src.etl.education.school_zones.build_geometry_layers
"""

from __future__ import annotations

import io
import json
import logging
import zipfile
from pathlib import Path

import numpy as np
import polars as pl
import pyogrio
import shapely

from src.etl.census.reference.blocks import download as blocks_dl
from src.etl.census.reference.school_districts import download as districts_dl
from src.etl.census.reference.tract_boundaries import download as tracts_dl
from src.utils.geo.crs import SQ_M_PER_SQ_MI, area_sq_mi
from src.utils.geo.geoparquet import write_geoparquet

logger = logging.getLogger(__name__)

DISTRICTS_DIM = Path("data/gold/education/_dimensions/districts.parquet")
TRACTS_DIM = Path("data/gold/_dimensions/tracts.parquet")
OUTPUT_DIR = Path("data/gold/education/_geometries")
DISTRICTS_OUT = OUTPUT_DIR / "school_district_boundaries.parquet"
TRACTS_OUT = OUTPUT_DIR / "census_tract_boundaries.parquet"
BLOCKS_OUT = OUTPUT_DIR / "census_blocks_2020.parquet"

GA_STANDARD_DISTRICTS = 180
GA_TRACT_COUNT = 2796
GA_BLOCK_COUNT = 232_717
GA_POPULATION_2020 = 10_711_908

# TIGER secondary-only pieces served (grades 09-12) by a standard district,
# keyed by TIGER GEOID -> the serving district's census id. Asserted against
# the TIGER names at build time.
SECONDARY_EXTENSIONS = {
    "1313053": ("01050", "Chattahoochee County for Fort Benning"),
    "1313215": ("03870", "Muscogee County for Fort Benning"),
}

# Department of Defense unified districts whose upper grades a standard
# district serves where TIGER has no secondary-only piece: TIGER GEOID ->
# (serving district's census id, county FIPS of the part it serves, grade_low,
# grade_high). Fort Stewart: "There are no middle or high schools on the
# installation. Children in grades 7-12 attend school in the local community"
# (MilitaryINSTALLATIONS, Fort Stewart education page); its four schools teach
# K-6, and the Coastal Regional Commission's Liberty County middle and high
# zones cover the installation's housing, all in Liberty County.
DODEA_SERVICE = {
    "1300003": ("03300", "13179", "07", "12"),
}

_TIGER_GRADE = {"PK": "pk", "KG": "k"}


class GeometryLayerError(RuntimeError):
    """Raised when a reference layer fails its build assertions."""


def _grade(value: str | None) -> str | None:
    if value is None:
        return None
    return _TIGER_GRADE.get(value, value)


def _read_tiger(zip_path: Path) -> tuple[pl.DataFrame, np.ndarray]:
    """Read a TIGER shapefile zip → (attributes, valid MultiPolygons)."""
    _meta, table = pyogrio.read_arrow(f"/vsizip/{zip_path}")
    geom_col = "wkb_geometry" if "wkb_geometry" in table.column_names else "geometry"
    geoms = shapely.from_wkb(table.column(geom_col).to_numpy(zero_copy_only=False))
    attrs = pl.from_arrow(table.drop_columns([geom_col]))
    bad = ~shapely.is_valid(geoms)
    if bad.any():
        logger.info(f"{zip_path.name}: repairing {int(bad.sum())} invalid polygons")
        geoms[bad] = [_as_multipolygon(shapely.make_valid(g)) for g in geoms[bad]]
    geoms = np.array([_as_multipolygon(g) for g in geoms], dtype=object)
    return attrs, geoms


def _as_multipolygon(g):
    if g.geom_type == "MultiPolygon":
        return g
    if g.geom_type == "Polygon":
        return shapely.MultiPolygon([g])
    polys = [
        p for p in shapely.get_parts(g) if p.geom_type in ("Polygon", "MultiPolygon")
    ]
    return shapely.MultiPolygon(
        [q for p in polys for q in (p.geoms if p.geom_type == "MultiPolygon" else [p])]
    )


def _bbox_columns(geoms: np.ndarray) -> dict[str, np.ndarray]:
    b = shapely.bounds(geoms)
    return {
        "bbox_xmin": b[:, 0],
        "bbox_ymin": b[:, 1],
        "bbox_xmax": b[:, 2],
        "bbox_ymax": b[:, 3],
    }


# ── school district boundaries ────────────────────────────────────────────


def build_district_boundaries() -> tuple[pl.DataFrame, np.ndarray]:
    dims = pl.read_parquet(DISTRICTS_DIM).filter(pl.col("district_type") == "standard")
    by_census_id = dict(
        zip(dims["district_census_id"], dims["district_code"], strict=True)
    )
    vintage = str(districts_dl.TIGER_YEAR)

    rows: list[dict] = []
    geoms: list = []

    unsd, unsd_geoms = _read_tiger(
        districts_dl.BRONZE_DIR / districts_dl.layer_file("unsd")
    )
    for rec, geom in zip(unsd.iter_rows(named=True), unsd_geoms, strict=True):
        census_id = rec["GEOID"][2:]
        code = by_census_id.get(census_id)
        dodea = rec.get("SDTYP") == "B"
        if code is None and not dodea:
            raise GeometryLayerError(
                f"TIGER unified district {rec['GEOID']} {rec['NAME']!r} matches no "
                "standard district and is not flagged as a DoDEA district"
            )
        rows.append(
            {
                "district_code": None if dodea else code,
                "district_census_id": census_id,
                "nces_lea_id": rec["GEOID"],
                "boundary_type": "dodea" if dodea else "unified",
                "grade_low": _grade(rec["LOGRADE"]),
                "grade_high": _grade(rec["HIGRADE"]),
                "tiger_geoid": rec["GEOID"],
                "tiger_name": rec["NAME"],
                "tiger_vintage": vintage,
                "land_area_sq_mi": rec["ALAND"] / SQ_M_PER_SQ_MI,
            }
        )
        geoms.append(geom)

    for layer in ("elsd", "scsd"):
        attrs, layer_geoms = _read_tiger(
            districts_dl.BRONZE_DIR / districts_dl.layer_file(layer)
        )
        for rec, geom in zip(attrs.iter_rows(named=True), layer_geoms, strict=True):
            ext = SECONDARY_EXTENSIONS.get(rec["GEOID"])
            if ext is not None:
                census_id, expected_name = ext
                if layer != "scsd" or rec["NAME"] != expected_name:
                    raise GeometryLayerError(
                        f"TIGER {layer} {rec['GEOID']} is {rec['NAME']!r}, expected "
                        f"{expected_name!r} in the secondary-only file"
                    )
                btype, code = "secondary_extension", by_census_id[census_id]
            elif rec.get("SDTYP") == "B":
                btype, code, census_id = "dodea", None, rec["GEOID"][2:]
            else:
                raise GeometryLayerError(
                    f"unexpected Georgia feature in the TIGER {layer} file: "
                    f"{rec['GEOID']} {rec['NAME']!r} — decide how it maps "
                    "before building"
                )
            rows.append(
                {
                    "district_code": code,
                    "district_census_id": census_id,
                    "nces_lea_id": "13" + census_id,
                    "boundary_type": btype,
                    "grade_low": _grade(rec["LOGRADE"]),
                    "grade_high": _grade(rec["HIGRADE"]),
                    "tiger_geoid": rec["GEOID"],
                    "tiger_name": rec["NAME"],
                    "tiger_vintage": vintage,
                    "land_area_sq_mi": rec["ALAND"] / SQ_M_PER_SQ_MI,
                }
            )
            geoms.append(geom)

    rows, geoms = _add_dodea_service(rows, geoms, by_census_id, vintage)
    geom_arr = np.array(geoms, dtype=object)
    df = pl.DataFrame(rows).with_columns(
        pl.Series("area_sq_mi", area_sq_mi(geom_arr)),
        *[pl.Series(k, v) for k, v in _bbox_columns(geom_arr).items()],
    )

    unified = df.filter(pl.col("boundary_type") == "unified")
    missing = set(dims["district_code"]) - set(unified["district_code"])
    if unified.height != GA_STANDARD_DISTRICTS or missing:
        raise GeometryLayerError(
            f"expected {GA_STANDARD_DISTRICTS} unified outlines, got {unified.height}; "
            f"standard districts without one: {sorted(missing)}"
        )
    if unified["district_code"].is_duplicated().any():
        raise GeometryLayerError(
            "a standard district has more than one unified outline"
        )
    ext = df.filter(pl.col("boundary_type") == "secondary_extension")
    if ext.height != len(SECONDARY_EXTENSIONS) + len(DODEA_SERVICE):
        raise GeometryLayerError(
            f"expected {len(SECONDARY_EXTENSIONS) + len(DODEA_SERVICE)} extensions, "
            f"got {ext.height}"
        )
    return df, geom_arr


def _add_dodea_service(
    rows: list[dict], geoms: list, by_census_id: dict[str, str], vintage: str
) -> tuple[list[dict], list]:
    """Append ``DODEA_SERVICE`` extensions: the DoDEA district's outline cut
    to the served county (the union of its 2020 tracts)."""
    tracts, tract_geoms = _read_tiger(tracts_dl.BRONZE_DIR / tracts_dl.TRACT_FILE)
    county_of = (tracts["STATEFP"] + tracts["COUNTYFP"]).to_numpy()
    for geoid, (census_id, county, low, high) in DODEA_SERVICE.items():
        base = [
            (r, g)
            for r, g in zip(rows, geoms, strict=True)
            if r["tiger_geoid"] == geoid and r["boundary_type"] == "dodea"
        ]
        if len(base) != 1:
            raise GeometryLayerError(f"DoDEA district {geoid} not found in TIGER")
        rec, dodea = base[0]
        county_geom = shapely.coverage_union_all(tract_geoms[county_of == county])
        piece = _as_multipolygon(shapely.intersection(dodea, county_geom))
        if piece is None:
            raise GeometryLayerError(f"DoDEA district {geoid} misses county {county}")
        rows.append(
            {
                "district_code": by_census_id[census_id],
                "district_census_id": census_id,
                "nces_lea_id": "13" + census_id,
                "boundary_type": "secondary_extension",
                "grade_low": low,
                "grade_high": high,
                "tiger_geoid": geoid,
                "tiger_name": rec["tiger_name"],
                "tiger_vintage": vintage,
                # The DoDEA district's land, in proportion to the area kept.
                "land_area_sq_mi": rec["land_area_sq_mi"]
                * float(area_sq_mi(np.array([piece]))[0])
                / float(area_sq_mi(np.array([dodea]))[0]),
            }
        )
        geoms.append(piece)
    return rows, geoms


# ── tracts ────────────────────────────────────────────────────────────────


def build_tract_boundaries() -> tuple[pl.DataFrame, np.ndarray]:
    attrs, geoms = _read_tiger(tracts_dl.BRONZE_DIR / tracts_dl.TRACT_FILE)
    df = pl.DataFrame(
        {
            "tract_geoid": attrs["GEOID"],
            "county_fips": attrs["STATEFP"] + attrs["COUNTYFP"],
            "land_area_sq_mi": attrs["ALAND"].cast(pl.Float64) / SQ_M_PER_SQ_MI,
            "area_sq_mi": area_sq_mi(geoms),
            **_bbox_columns(geoms),
        }
    )
    dim = set(pl.read_parquet(TRACTS_DIM)["tract_geoid"].to_list())
    got = set(df["tract_geoid"].to_list())
    if df.height != GA_TRACT_COUNT or got != dim:
        raise GeometryLayerError(
            f"tract polygons ({df.height}) do not match the tracts dimension: "
            f"{len(got - dim)} extra, {len(dim - got)} missing"
        )
    return df, geoms


# ── blocks ────────────────────────────────────────────────────────────────


def _read_block_assignment(member: str) -> dict[str, str]:
    with zipfile.ZipFile(blocks_dl.BRONZE_DIR / blocks_dl.BAF_FILE) as zf:
        text = zf.read(member).decode("utf-8")
    df = pl.read_csv(io.StringIO(text), separator="|", infer_schema_length=0)
    return {
        b: d
        for b, d in zip(df["BLOCKID"], df["DISTRICT"], strict=True)
        if d is not None
    }


def _read_block_population() -> pl.DataFrame:
    frames = []
    for county in blocks_dl.county_codes():
        rows = json.loads(
            (blocks_dl.BRONZE_DIR / blocks_dl.pl_file(county)).read_text()
        )
        header, data = rows[0], rows[1:]
        frames.append(pl.DataFrame(data, schema=header, orient="row"))
    df = pl.concat(frames)
    return df.select(
        (pl.col("state") + pl.col("county") + pl.col("tract") + pl.col("block")).alias(
            "block_geoid"
        ),
        pl.col("P1_001N").cast(pl.Int64).alias("population"),
        pl.col("P3_001N").cast(pl.Int64).alias("population_18_plus"),
    )


def build_blocks() -> tuple[pl.DataFrame, np.ndarray]:
    attrs, geoms = _read_tiger(blocks_dl.BRONZE_DIR / blocks_dl.BLOCK_FILE)
    sduni = _read_block_assignment("BlockAssign_ST13_GA_SDUNI.txt")
    sdsec = _read_block_assignment("BlockAssign_ST13_GA_SDSEC.txt")
    base = pl.DataFrame(
        {
            "block_geoid": attrs["GEOID20"],
            "tract_geoid": attrs["GEOID20"].str.slice(0, 11),
            "county_fips": attrs["GEOID20"].str.slice(0, 5),
            "pop20": attrs["POP20"].cast(pl.Int64),
            "housing_units": attrs["HOUSING20"].cast(pl.Int64),
            "land_area_m2": attrs["ALAND20"].cast(pl.Int64),
            "water_area_m2": attrs["AWATER20"].cast(pl.Int64),
            "intpt_lon": attrs["INTPTLON20"].cast(pl.Float64),
            "intpt_lat": attrs["INTPTLAT20"].cast(pl.Float64),
        }
    ).with_row_index("__row")
    pop = _read_block_population()
    df = base.join(pop, on="block_geoid", how="left").sort("__row")
    if df["population"].null_count():
        raise GeometryLayerError(
            f"{df['population'].null_count()} TIGER blocks have no P.L. 94-171 row"
        )
    if df.height != GA_BLOCK_COUNT or pop.height != GA_BLOCK_COUNT:
        raise GeometryLayerError(
            f"expected {GA_BLOCK_COUNT} blocks; TIGER {df.height}, P.L. {pop.height}"
        )
    mismatch = df.filter(pl.col("population") != pl.col("pop20"))
    if mismatch.height:
        raise GeometryLayerError(
            f"P1_001N differs from TIGER POP20 for {mismatch.height} blocks, e.g. "
            f"{mismatch['block_geoid'].head(5).to_list()}"
        )
    tract_sums = df.group_by("tract_geoid").agg(pl.col("population").sum())
    dim = pl.read_parquet(TRACTS_DIM).select("tract_geoid", "population_2020")
    diff = tract_sums.join(dim, on="tract_geoid", how="full", coalesce=True).filter(
        pl.col("population").fill_null(-1) != pl.col("population_2020").fill_null(-1)
    )
    if diff.height or df["population"].sum() != GA_POPULATION_2020:
        raise GeometryLayerError(
            f"block population does not add up to the tracts dimension ({diff.height} "
            f"tracts differ; total {df['population'].sum()} vs {GA_POPULATION_2020})"
        )

    df = df.with_columns(
        pl.col("block_geoid")
        .replace_strict(sduni, default=None)
        .alias("district_census_id"),
        pl.col("block_geoid")
        .replace_strict(sdsec, default=None)
        .alias("secondary_district_census_id"),
        (pl.col("population") - pl.col("population_18_plus")).alias(
            "population_under_18"
        ),
    )
    b = _bbox_columns(geoms)
    df = df.with_columns(*[pl.Series(k, v) for k, v in b.items()])
    return (
        df.select(
            "block_geoid",
            "tract_geoid",
            "county_fips",
            "district_census_id",
            "secondary_district_census_id",
            "population",
            "population_18_plus",
            "population_under_18",
            "housing_units",
            "land_area_m2",
            "water_area_m2",
            "intpt_lon",
            "intpt_lat",
            *b.keys(),
        ),
        geoms,
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    df, geoms = build_district_boundaries()
    write_geoparquet(
        df,
        geoms,
        DISTRICTS_OUT,
        sort_by=["boundary_type", "district_code", "tiger_geoid"],
    )
    logger.info(
        f"Wrote {df.height} district boundary pieces to {DISTRICTS_OUT} "
        f"({DISTRICTS_OUT.stat().st_size / 1e6:.1f} MB)"
    )

    df, geoms = build_tract_boundaries()
    write_geoparquet(df, geoms, TRACTS_OUT, sort_by=["tract_geoid"])
    logger.info(
        f"Wrote {df.height} tracts to {TRACTS_OUT} "
        f"({TRACTS_OUT.stat().st_size / 1e6:.1f} MB)"
    )

    df, geoms = build_blocks()
    write_geoparquet(df, geoms, BLOCKS_OUT, sort_by=["block_geoid"])
    unassigned = df.filter(pl.col("district_census_id").is_null())
    logger.info(
        f"Wrote {df.height} blocks to {BLOCKS_OUT} "
        f"({BLOCKS_OUT.stat().st_size / 1e6:.1f} MB); "
        f"{unassigned.height} blocks ({unassigned['population'].sum()} people) have no "
        "unified district in the 2020 Block Assignment File"
    )


if __name__ == "__main__":
    main()
