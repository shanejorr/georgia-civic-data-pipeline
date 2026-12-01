"""ZIP code to Georgia county allocation through 2020 ZCTAs (shared helper).

Health sources that give only a ZIP code (patients' home ZIPs, practice and
facility ZIPs) are placed in Georgia counties through the Census Bureau's 2020
ZIP Code Tabulation Areas (ZCTAs), the areal stand-ins for ZIP codes. Built for
``health/hrsa/health_center_patients`` (which owns it); meant to be reused by
``health/cms/medicare_clinicians`` and ``health/samhsa/treatment_facilities``.
The source, checks and rules are in the bronze report of
``data/bronze/census/reference/zcta/`` ("ETL Considerations"); a topic using
this module lists ``census/reference/zcta`` and ``census/reference/blocks`` in
its ``topic-status.yaml`` ``bronze:`` field.

How the table is built. 2020 ZCTAs are aggregations of 2020 tabulation
blocks, so every Georgia block lies wholly in one ZCTA or in none. Each block's
TIGER interior point (``census/reference/blocks/tl_2020_13_tabblock20.zip``,
attributes only) is placed in the ZCTA polygon containing it (a shapely
STRtree over the ZCTAs read from the national TIGER zip with a box around
Georgia, never the whole 528 MB file). Block population is the 2020 Census
P.L. 94-171 count (``_shortage.read_block_population``: the 159 county API
responses, checked against the tracts dimension), cross-checked block by block
against the TIGER layer's ``POP20``. Summing blocks by ZCTA x county gives each
ZCTA's residents in each Georgia county exactly.

``share = county part's 2020 population / the ZCTA's whole 2020 population``
(DHC ``P1_001N`` of the ZCTA nationally, ``dec_dhc_2020_zcta_national.json``).
The national denominator keeps the out-of-state residents of the three
ZCTAs that cross the state line out of Georgia: their Georgia shares sum to
0.99878 (30165, Rome), 0.99657 (30741, Rossville) and 0.00939 (36855, Five
Points, Alabama); every other Georgia ZCTA's shares sum to exactly 1. The
three ZCTAs with no residents (30090, 31062, 31213) have no population share:
each lies in one county, and falls back to it with share 1.

Checks on every run (any failure stops the run):

- no block's interior point lies in two ZCTAs, and every placed point lies
  strictly inside its ZCTA; 230,701 blocks in exactly one ZCTA and 2,016 in
  none, holding 17 residents;
- every block's P.L. 94-171 population equals its TIGER ``POP20``;
- each ZCTA's block population equals its Georgia part's published 2020 DHC
  count (``dec_dhc_2020_zcta_ga_parts.json``), for all 752;
- the same 752 ZCTAs from the blocks, the 2020 ZCTA-to-county relationship
  file (``tab20_zcta520_county20_natl.txt``, read as text; a byte-order mark
  starts its first header) and the DHC file;
- each ZCTA x county's land and water area equal its blocks' (all 1,333
  pairs), and each county's area in no ZCTA equals its blocks in no ZCTA (23
  counties);
- the ZCTAs with a part in another state (relationship file) are exactly the
  three whose national population exceeds their Georgia part, and their
  Georgia shares are the pinned ones; the zero-resident ZCTAs are the pinned
  three, each in one county;
- every Georgia ZCTA passes ``is_georgia_zip``.

What it offers:

- ``normalize_zip(expr)``: a raw ZIP string to 5 digits (strip; left-pad
  1-5 digits with zeros, for ZIPs that lost their leading zeros; the first 5
  of a ZIP+4, with or without the hyphen); anything else is NULL.
- ``is_georgia_zip(expr)``: a normalized ZIP is a Georgia ZIP: prefix 300-319,
  398 or 399, or ``36855`` (the one other-state ZCTA with Georgia residents);
  False for NULL.
- ``read_zip_county(manifest)``: builds and checks the table once; returns a
  ``ZipCounty``. Records every file read on the manifest and a
  ``zip_county_allocation`` note.
- ``ZipCounty.shares``: one row per Georgia ZCTA x Georgia county with
  residents (plus the three zero-resident fallbacks): ``zcta``,
  ``county_fips``, ``population`` (the county part's 2020 residents),
  ``zcta_population`` (the ZCTA's national 2020 residents), ``share``.
- ``ZipCounty.georgia_share()``: ``zcta``, ``georgia_share`` (the sum of its
  shares; 1 - it is the share living in another state).
- ``ZipCounty.largest_county()``: the one-county rule for practices and
  facilities: ``zcta``, ``county_fips``, the Georgia county holding most of
  the ZCTA's 2020 residents (ties to the lower FIPS; the zero-resident ZCTAs
  their one county).
- ``ZipCounty.national_zctas``: every 2020 ZCTA code in the national DHC file
  (a ZIP outside it is not a ZCTA: a PO box, single-organization, retired or
  newer ZIP).
- ``allocate(df, zip_col, value_cols, shares)``: splits each row's values
  across counties by its ZCTA's shares (unrounded Float64; inner join).
- ``allocation_text(noun)``, ``CROSS_STATE_GEORGIA_SHARE``,
  ``ZERO_RESIDENT_ZCTAS``: shared prose and pins.

HRSA's ZIP Code to ZCTA crosswalk (opt-in; Shane, 2026-10-30). A ZIP that is
not a 2020 ZCTA (a PO box, single-organization, retired or newer ZIP) has no
area or population of its own. ``health/hrsa/health_center_patients`` and
``health/samhsa/treatment_facilities`` place such a Georgia ZIP through HRSA
GeoCare Navigator's crosswalk (``health/reference/hrsa_zip_zcta_crosswalk``,
in their ``bronze:`` lists), which assigns every ZIP to the ZCTA around its
ZIP point (the points are Esri's "USA ZIP Code Points", via HRSA; HRSA states
no reuse terms). The ZIP then takes that ZCTA's shares or largest county.
**Never for CMS clinician addresses** (``medicare_clinicians``): a PO box on a
billing address says where mail goes, not where care is given, so
``read_zip_county`` and ``largest_county`` never consult the crosswalk.

- ``read_zip_zcta_crosswalk(manifest, zip_county)``: reads and checks every
  edition (``HRSA_XWALK_EDITIONS``). The run stops if a usable edition maps
  a Georgia ZIP to a ZCTA outside Georgia's 2020 ZCTA set, maps a ZIP that
  is itself a 2020 ZCTA anywhere but to itself, or differs from its pins.
  The 2021 edition is on 2019 TIGER ZCTAs (2010-based) and fails both tests
  (``HRSA_XWALK_UNUSABLE``, checked every run), so it is never used.
- ``ZipZctaCrosswalk.edition_for(year)``: the data year's own edition, else
  the nearest usable one (ties to the earlier): 2022 for 2021 and before.
- ``resolve_zcta(df, zip_col, year_col, zip_county, crosswalk)``: adds
  ``zcta`` (the ZIP itself when it is a Georgia 2020 ZCTA, else the year's
  edition's ZCTA, else NULL) and ``zcta_source`` (``zcta``,
  ``hrsa_crosswalk`` or NULL, unplaced).
- ``crosswalk_text()``: one shared sentence on the method.
"""

from __future__ import annotations

import io
import json
import logging
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import openpyxl
import polars as pl
import pyogrio
import shapely

from src.etl.health.hrsa._shortage import read_block_population

logger = logging.getLogger(__name__)

# =============================================================================
# Constants and pins (from the zcta bronze report's structural checks)
# =============================================================================

GEORGIA_STATE_FIPS = "13"
NUM_GEORGIA_COUNTIES = 159

ZCTA_DIR = Path("data/bronze/census/reference/zcta")
ZCTA_ZIP = ZCTA_DIR / "tl_2020_us_zcta520.zip"
RELATIONSHIP_FILE = ZCTA_DIR / "tab20_zcta520_county20_natl.txt"
DHC_GA_PARTS = ZCTA_DIR / "dec_dhc_2020_zcta_ga_parts.json"
DHC_NATIONAL = ZCTA_DIR / "dec_dhc_2020_zcta_national.json"
BLOCK_TIGER_ZIP = Path("data/bronze/census/reference/blocks/tl_2020_13_tabblock20.zip")
COUNTIES_DIMENSION = Path("data/gold/_dimensions/counties.parquet")

# Georgia's extent plus 0.5 degrees: every ZCTA with a Georgia block meets it.
GEORGIA_BBOX = (-86.2, 29.8, -80.2, 35.5)
ZCTA_COLUMNS = ["ZCTA5CE20", "GEOID20"]
BLOCK_TIGER_COLUMNS = [
    "GEOID20", "ALAND20", "AWATER20", "INTPTLAT20", "INTPTLON20", "POP20",
]  # fmt: skip
RELATIONSHIP_COLUMNS = [
    "OID_ZCTA5_20", "GEOID_ZCTA5_20", "NAMELSAD_ZCTA5_20", "AREALAND_ZCTA5_20",
    "AREAWATER_ZCTA5_20", "MTFCC_ZCTA5_20", "CLASSFP_ZCTA5_20",
    "FUNCSTAT_ZCTA5_20", "OID_COUNTY_20", "GEOID_COUNTY_20",
    "NAMELSAD_COUNTY_20", "AREALAND_COUNTY_20", "AREAWATER_COUNTY_20",
    "MTFCC_COUNTY_20", "CLASSFP_COUNTY_20", "FUNCSTAT_COUNTY_20",
    "AREALAND_PART", "AREAWATER_PART",
]  # fmt: skip
DHC_GA_PARTS_HEADER = [
    "NAME", "P1_001N", "state", "zip code tabulation area (or part)",
]  # fmt: skip
DHC_NATIONAL_HEADER = ["NAME", "P1_001N", "zip code tabulation area"]

NUM_BLOCKS_2020 = 232_717
NUM_GEORGIA_ZCTAS = 752
NUM_BLOCKS_IN_A_ZCTA = 230_701
NUM_BLOCKS_IN_NO_ZCTA = 2_016
RESIDENTS_IN_NO_ZCTA = 17
NUM_ZCTA_COUNTY_PAIRS = 1_333
NUM_COUNTIES_WITH_LAND_IN_NO_ZCTA = 23
RELATIONSHIP_ROWS = 47_863
NUM_NATIONAL_ZCTAS = 33_774  # DHC; TIGER's 17 Island Areas ZCTAs are not in it

# Georgia share of the three ZCTAs that cross the state line (5 decimals).
CROSS_STATE_GEORGIA_SHARE = {"30165": 0.99878, "30741": 0.99657, "36855": 0.00939}
# 2020 ZCTAs with no residents at all (each in one county): share 1 there.
ZERO_RESIDENT_ZCTAS = ("30090", "31062", "31213")

GEORGIA_ZIP_PREFIXES = tuple(str(p) for p in range(300, 320)) + ("398", "399")
# The one other-state ZCTA with Georgia residents (Five Points, AL; Troup).
OTHER_STATE_ZCTAS_WITH_GEORGIA_RESIDENTS = ("36855",)

SHARE_TOLERANCE = 1e-12


# =============================================================================
# ZIP normalization and the Georgia-ZIP test
# =============================================================================


def normalize_zip(expr: pl.Expr) -> pl.Expr:
    """A raw ZIP string to its 5-digit ZIP; NULL when it is not a ZIP.

    Strips whitespace; 1-5 digits are left-padded with zeros (spreadsheets
    drop the leading zeros of New England and New Jersey ZIPs, and a ``4103 ``
    with a trailing space is ``04103``); a ZIP+4 (9 digits, with or without
    the hyphen) keeps its first 5. Anything else (``-``, letters, 6-8 digits,
    an empty string) is NULL, so the caller counts it rather than guessing.
    """
    s = expr.cast(pl.Utf8).str.strip_chars()
    return (
        pl.when(s.str.contains(r"^\d{1,5}$"))
        .then(s.str.zfill(5))
        .when(s.str.contains(r"^\d{5}-?\d{4}$"))
        .then(s.str.slice(0, 5))
        .otherwise(None)
    )


def is_georgia_zip(zip5: pl.Expr) -> pl.Expr:
    """A normalized ZIP is Georgia's: prefix 300-319, 398 or 399, or 36855.

    Normalize first (``normalize_zip``): a 4-digit ``3101`` (New Hampshire's
    ``03101`` without its zero) would otherwise read as Georgia. ``36855`` is
    an Alabama ZCTA with 13 Georgia residents (Troup County), kept so they
    are counted; its allocation leaves the rest out of state. A NULL ZIP is
    not Georgia's (False, never NULL).
    """
    return (
        zip5.str.slice(0, 3).is_in(GEORGIA_ZIP_PREFIXES)
        | zip5.is_in(OTHER_STATE_ZCTAS_WITH_GEORGIA_RESIDENTS)
    ).fill_null(False)


# =============================================================================
# The table
# =============================================================================


@dataclass(frozen=True)
class ZipCounty:
    """The checked ZCTA x county allocation table (see the module docstring)."""

    shares: pl.DataFrame
    national_zctas: frozenset[str]
    facts: dict = field(default_factory=dict)

    def georgia_share(self) -> pl.DataFrame:
        """``zcta``, ``georgia_share``: the sum of each ZCTA's county shares."""
        return (
            self.shares.group_by("zcta")
            .agg(pl.col("share").sum().alias("georgia_share"))
            .sort("zcta")
        )

    def largest_county(self) -> pl.DataFrame:
        """``zcta``, ``county_fips``: the Georgia county with most residents.

        Ties go to the lower county FIPS (deterministic); the zero-resident
        ZCTAs keep their one county.
        """
        return (
            self.shares.sort(
                ["zcta", "population", "county_fips"],
                descending=[False, True, False],
            )
            .group_by("zcta", maintain_order=True)
            .first()
            .select("zcta", "county_fips")
        )


def _read_dhc(path: Path, header: list[str], manifest) -> pl.DataFrame:
    """A Census API JSON response (first row the header, values text)."""
    rows = json.loads(path.read_text())
    if rows[0] != header:
        raise ValueError(f"{path.name}: unexpected header {rows[0]}")
    df = pl.DataFrame(rows[1:], schema=header, orient="row")
    manifest.record_file(path, 2020, "dec_dhc_2020", df.height, header)
    return df


def _read_relationship(manifest) -> pl.DataFrame:
    """The national ZCTA-to-county relationship file, every column text."""
    data = RELATIONSHIP_FILE.read_bytes()
    text = data.decode("utf-8-sig")  # a byte-order mark starts the first header
    lines = text.splitlines()
    header = lines[0].split("|")
    if header != RELATIONSHIP_COLUMNS:
        raise ValueError(f"{RELATIONSHIP_FILE.name}: unexpected header {header}")
    raw_rows = sum(1 for line in lines[1:] if line)
    df = pl.read_csv(
        io.StringIO(text), separator="|", infer_schema=False, quote_char=None
    )
    manifest.record_read_loss(2020, RELATIONSHIP_FILE.name, raw_rows, df.height)
    if raw_rows != RELATIONSHIP_ROWS or df.height != RELATIONSHIP_ROWS:
        raise ValueError(
            f"{RELATIONSHIP_FILE.name}: {raw_rows:,} lines, {df.height:,} rows "
            f"read (expected {RELATIONSHIP_ROWS:,})"
        )
    manifest.record_file(
        RELATIONSHIP_FILE, 2020, "rel2020_zcta_county", df.height, header
    )
    return df.select(
        pl.col("GEOID_ZCTA5_20").alias("zcta"),
        pl.col("GEOID_COUNTY_20").alias("county_fips"),
        pl.col("AREALAND_PART").cast(pl.Int64, strict=True).alias("land"),
        pl.col("AREAWATER_PART").cast(pl.Int64, strict=True).alias("water"),
    )


def _read_zcta_polygons(manifest) -> tuple[np.ndarray, np.ndarray]:
    """ZCTA codes and polygons meeting the box around Georgia."""
    _meta, table = pyogrio.read_arrow(f"/vsizip/{ZCTA_ZIP}", bbox=GEORGIA_BBOX)
    geom_col = "wkb_geometry" if "wkb_geometry" in table.column_names else "geometry"
    attrs = pl.from_arrow(table.drop_columns([geom_col]))
    missing = sorted(set(ZCTA_COLUMNS) - set(attrs.columns))
    if missing:
        raise ValueError(f"{ZCTA_ZIP.name}: missing columns {missing}")
    if (
        attrs["GEOID20"].n_unique() != attrs.height
        or not (attrs["GEOID20"] == attrs["ZCTA5CE20"]).all()
        or attrs["GEOID20"].str.contains(r"^\d{5}$").not_().any()
    ):
        raise ValueError(f"{ZCTA_ZIP.name}: ZCTA codes not unique 5-digit codes")
    geoms = shapely.from_wkb(table.column(geom_col).to_numpy(zero_copy_only=False))
    manifest.record_file(
        ZCTA_ZIP, 2020, "tiger_zcta5_bbox", attrs.height, attrs.columns
    )
    return attrs["GEOID20"].to_numpy(), geoms


def _read_blocks(manifest) -> pl.DataFrame:
    """Georgia's 2020 blocks: interior point, land, water, population.

    Population is the P.L. 94-171 count (``read_block_population``, checked
    against the tracts dimension); the TIGER layer's ``POP20`` must equal it
    on every block.
    """
    population = read_block_population(manifest)
    _meta, table = pyogrio.read_arrow(
        f"/vsizip/{BLOCK_TIGER_ZIP}", read_geometry=False, columns=BLOCK_TIGER_COLUMNS
    )
    blocks = pl.from_arrow(table).select(
        pl.col("GEOID20").alias("block_geoid"),
        pl.col("ALAND20").cast(pl.Int64, strict=True).alias("land"),
        pl.col("AWATER20").cast(pl.Int64, strict=True).alias("water"),
        pl.col("INTPTLON20").cast(pl.Float64, strict=True).alias("lon"),
        pl.col("INTPTLAT20").cast(pl.Float64, strict=True).alias("lat"),
        pl.col("POP20").cast(pl.Int64, strict=True).alias("pop20"),
    )
    manifest.record_file(
        BLOCK_TIGER_ZIP,
        2020,
        "tiger_block_interior_points",
        blocks.height,
        BLOCK_TIGER_COLUMNS,
    )
    blocks = blocks.join(population, on="block_geoid", how="full", coalesce=True)
    off = blocks.filter(
        pl.col("population").is_null()
        | pl.col("pop20").is_null()
        | (pl.col("population") != pl.col("pop20"))
    )
    if blocks.height != NUM_BLOCKS_2020 or off.height:
        raise ValueError(
            f"TIGER blocks vs P.L. 94-171 blocks: {blocks.height:,} blocks, "
            f"{off.height} differ in population: {off.head(5).to_dicts()}"
        )
    return blocks.drop("pop20").with_columns(
        pl.col("block_geoid").str.slice(0, 5).alias("county_fips")
    )


def _place_blocks(blocks: pl.DataFrame, codes: np.ndarray, geoms) -> pl.DataFrame:
    """Each block's ZCTA (NULL for none), by its interior point."""
    points = shapely.points(blocks["lon"].to_numpy(), blocks["lat"].to_numpy())
    block_idx, zcta_idx = shapely.STRtree(geoms).query(points, predicate="intersects")
    hits = np.bincount(block_idx, minlength=blocks.height)
    if (hits > 1).any():
        raise ValueError(f"{int((hits > 1).sum())} block points lie in two ZCTAs")
    inside = shapely.within(points[block_idx], geoms[zcta_idx])
    if not inside.all():
        raise ValueError(f"{int((~inside).sum())} block points lie on a ZCTA edge")
    used = np.unique(zcta_idx)
    bad = ~shapely.is_valid(geoms[used]) | shapely.is_empty(geoms[used])
    if bad.any():
        raise ValueError(f"Invalid or empty ZCTA polygons: {codes[used][bad][:5]}")
    zcta = np.full(blocks.height, None, dtype=object)
    zcta[block_idx] = codes[zcta_idx]
    placed = blocks.with_columns(pl.Series("zcta", zcta, dtype=pl.Utf8))
    in_one = int((hits == 1).sum())
    none = placed.filter(pl.col("zcta").is_null())
    if (
        in_one != NUM_BLOCKS_IN_A_ZCTA
        or none.height != NUM_BLOCKS_IN_NO_ZCTA
        or none["population"].sum() != RESIDENTS_IN_NO_ZCTA
    ):
        raise ValueError(
            f"Blocks in one ZCTA {in_one:,}, in none {none.height:,} holding "
            f"{none['population'].sum()} residents (expected "
            f"{NUM_BLOCKS_IN_A_ZCTA:,} / {NUM_BLOCKS_IN_NO_ZCTA:,} / "
            f"{RESIDENTS_IN_NO_ZCTA})"
        )
    return placed


def _check_areas(placed: pl.DataFrame, rel_ga: pl.DataFrame) -> pl.DataFrame:
    """ZCTA x county and no-ZCTA areas equal the relationship file's."""
    by_blocks = placed.group_by("zcta", "county_fips").agg(
        pl.col("land").sum(), pl.col("water").sum()
    )
    rel = rel_ga.with_columns(
        pl.when(pl.col("zcta") == "").then(None).otherwise(pl.col("zcta")).alias("zcta")
    )
    pairs = rel.filter(pl.col("zcta").is_not_null())
    no_zcta = rel.filter(pl.col("zcta").is_null())
    if (
        pairs.height != NUM_ZCTA_COUNTY_PAIRS
        or no_zcta.height != NUM_COUNTIES_WITH_LAND_IN_NO_ZCTA
    ):
        raise ValueError(
            f"{RELATIONSHIP_FILE.name}: {pairs.height} Georgia ZCTA x county "
            f"pairs and {no_zcta.height} no-ZCTA county rows (expected "
            f"{NUM_ZCTA_COUNTY_PAIRS} and {NUM_COUNTIES_WITH_LAND_IN_NO_ZCTA})"
        )
    check = by_blocks.join(
        rel, on=["zcta", "county_fips"], how="full", coalesce=True, nulls_equal=True,
        suffix="_rel",
    )  # fmt: skip
    off = check.filter(
        pl.col("land").is_null()
        | pl.col("land_rel").is_null()
        | (pl.col("land") != pl.col("land_rel"))
        | (pl.col("water") != pl.col("water_rel"))
    )
    if off.height:
        raise ValueError(
            f"{off.height} ZCTA x county (or no-ZCTA) areas differ from their "
            f"blocks': {off.head(5).to_dicts()}"
        )
    return pairs


def _shares(
    placed: pl.DataFrame, ga_parts: pl.DataFrame, national: pl.DataFrame
) -> pl.DataFrame:
    """County shares of each ZCTA's national population, with fallbacks."""
    parts = (
        placed.filter(pl.col("zcta").is_not_null())
        .group_by("zcta", "county_fips")
        .agg(pl.col("population").sum())
    )
    by_zcta = parts.group_by("zcta").agg(pl.col("population").sum().alias("ga_pop"))
    check = by_zcta.join(ga_parts, on="zcta", how="full", coalesce=True)
    off = check.filter(
        pl.col("ga_pop").is_null()
        | pl.col("published").is_null()
        | (pl.col("ga_pop") != pl.col("published"))
    )
    if off.height or by_zcta.height != NUM_GEORGIA_ZCTAS:
        raise ValueError(
            f"ZCTA block populations differ from {DHC_GA_PARTS.name}: "
            f"{off.head(5).to_dicts()} ({by_zcta.height} ZCTAs from blocks)"
        )
    with_nat = by_zcta.join(national, on="zcta", how="left")
    if (
        with_nat["zcta_population"].null_count()
        or (with_nat["zcta_population"] < with_nat["ga_pop"]).any()
    ):
        raise ValueError(f"A Georgia ZCTA is missing from {DHC_NATIONAL.name}")
    zero = sorted(with_nat.filter(pl.col("zcta_population") == 0)["zcta"].to_list())
    if zero != sorted(ZERO_RESIDENT_ZCTAS):
        raise ValueError(f"Zero-resident ZCTAs {zero}, expected {ZERO_RESIDENT_ZCTAS}")
    shares = parts.join(
        with_nat.select("zcta", "zcta_population"), on="zcta", how="left"
    )
    zero_counties = (
        shares.filter(pl.col("zcta").is_in(ZERO_RESIDENT_ZCTAS))
        .group_by("zcta")
        .agg(pl.col("county_fips").n_unique().alias("n"))
    )
    if (zero_counties["n"] != 1).any():
        raise ValueError(f"A zero-resident ZCTA spans counties: {zero_counties}")
    # A part with no residents carries share 0 and is dropped; a zero-resident
    # ZCTA (no denominator) keeps its one county at share 1, the fallback.
    zero_rows = pl.col("zcta").is_in(ZERO_RESIDENT_ZCTAS)
    return (
        shares.filter(zero_rows | (pl.col("population") > 0))
        .with_columns(
            pl.when(zero_rows)
            .then(1.0)
            .otherwise(pl.col("population") / pl.col("zcta_population"))
            .alias("share")
        )
        .select("zcta", "county_fips", "population", "zcta_population", "share")
        .sort("zcta", "county_fips")
    )


def _check_share_sums(shares: pl.DataFrame, cross_state: set[str]) -> None:
    """Each ZCTA's shares sum to 1, but the three cross-state ZCTAs' pins."""
    sums = shares.group_by("zcta").agg(pl.col("share").sum().alias("s"))
    pinned = {
        z: round(s, 5)
        for z, s in sums.filter(pl.col("zcta").is_in(list(cross_state))).rows()
    }
    rest = sums.filter(~pl.col("zcta").is_in(list(cross_state)))
    if (
        pinned != CROSS_STATE_GEORGIA_SHARE
        or ((rest["s"] - 1.0).abs() > SHARE_TOLERANCE).any()
    ):
        raise ValueError(
            f"Georgia shares {pinned} (expected {CROSS_STATE_GEORGIA_SHARE}); "
            f"{rest.filter((pl.col('s') - 1.0).abs() > SHARE_TOLERANCE).height} "
            "other ZCTAs do not sum to 1"
        )


def _read_populations(manifest) -> tuple[pl.DataFrame, pl.DataFrame]:
    """DHC 2020 populations: each ZCTA's Georgia part, and every ZCTA's whole."""
    ga_parts_raw = _read_dhc(DHC_GA_PARTS, DHC_GA_PARTS_HEADER, manifest)
    if set(ga_parts_raw["state"]) != {GEORGIA_STATE_FIPS}:
        raise ValueError(f"{DHC_GA_PARTS.name}: rows outside Georgia")
    ga_parts = ga_parts_raw.select(
        pl.col("zip code tabulation area (or part)").alias("zcta"),
        pl.col("P1_001N").cast(pl.Int64, strict=True).alias("published"),
    )
    national = _read_dhc(DHC_NATIONAL, DHC_NATIONAL_HEADER, manifest).select(
        pl.col("zip code tabulation area").alias("zcta"),
        pl.col("P1_001N").cast(pl.Int64, strict=True).alias("zcta_population"),
    )
    if (
        national.height != NUM_NATIONAL_ZCTAS
        or national["zcta"].n_unique() != national.height
    ):
        raise ValueError(f"{DHC_NATIONAL.name}: {national.height} rows, not unique")
    return ga_parts, national


def _check_cross_state(shares: pl.DataFrame, rel: pl.DataFrame) -> set[str]:
    """The ZCTAs with a part in another state, by geography and by population."""
    georgia = shares["zcta"].unique().to_list()
    by_geography = set(
        rel.filter(
            pl.col("zcta").is_in(georgia)
            & ~pl.col("county_fips").str.starts_with(GEORGIA_STATE_FIPS)
        )["zcta"]
    )
    by_population = set(
        shares.filter(pl.col("zcta_population") > 0)
        .group_by("zcta")
        .agg(pl.col("population").sum(), pl.col("zcta_population").first())
        .filter(pl.col("zcta_population") > pl.col("population"))["zcta"]
    )
    if not (by_geography == by_population == set(CROSS_STATE_GEORGIA_SHARE)):
        raise ValueError(
            f"Cross-state ZCTAs: relationship {sorted(by_geography)}, population "
            f"{sorted(by_population)}, expected {sorted(CROSS_STATE_GEORGIA_SHARE)}"
        )
    return by_geography


def _note(manifest, shares: pl.DataFrame) -> dict:
    """The manifest note on the table: rule, checks and counts."""
    facts = {
        "georgia_zctas": shares["zcta"].n_unique(),
        "zcta_county_rows": shares.height,
        "zctas_in_more_than_one_county": int(
            shares.group_by("zcta").len().filter(pl.col("len") > 1).height
        ),
        "blocks_in_a_zcta": NUM_BLOCKS_IN_A_ZCTA,
        "blocks_in_no_zcta": NUM_BLOCKS_IN_NO_ZCTA,
        "residents_in_no_zcta": RESIDENTS_IN_NO_ZCTA,
        "cross_state_georgia_share": CROSS_STATE_GEORGIA_SHARE,
        "zero_resident_zctas_fallback_county": dict(
            shares.filter(pl.col("zcta").is_in(ZERO_RESIDENT_ZCTAS))
            .select("zcta", "county_fips")
            .rows()
        ),
    }
    manifest.add_note(
        "zip_county_allocation",
        {
            "rule": (
                "each 2020 block -> the 2020 ZCTA containing its TIGER interior "
                "point; share = the ZCTA's 2020 residents in a Georgia county / "
                "the ZCTA's whole (national) 2020 residents (DHC P1_001N); the "
                "zero-resident ZCTAs go whole (share 1) to their one county"
            ),
            "checks": (
                "no block in two ZCTAs and every point strictly inside; "
                "230,701 blocks in one ZCTA, 2,016 in none holding 17 residents; "
                "P.L. 94-171 block population = TIGER POP20 on every block; "
                "each ZCTA's blocks = its published DHC Georgia part (752); the "
                "same 752 ZCTAs in blocks, relationship file and DHC; ZCTA x "
                "county land and water = their blocks' (1,333 pairs) and no-ZCTA "
                "land and water per county (23); cross-state ZCTAs pinned; share "
                "sums 1 elsewhere"
            ),
            **facts,
        },
    )
    return facts


def read_zip_county(manifest) -> ZipCounty:
    """Build and check the ZCTA x county table (module docstring). ~20 s."""
    counties = set(pl.read_parquet(COUNTIES_DIMENSION)["county_fips"].to_list())
    if len(counties) != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {len(counties)} counties")
    codes, geoms = _read_zcta_polygons(manifest)
    placed = _place_blocks(_read_blocks(manifest), codes, geoms)
    del geoms

    rel = _read_relationship(manifest)
    pairs = _check_areas(
        placed, rel.filter(pl.col("county_fips").str.starts_with(GEORGIA_STATE_FIPS))
    )
    ga_parts, national = _read_populations(manifest)
    lists = {
        "blocks": set(placed["zcta"].drop_nulls()),
        "relationship": set(pairs["zcta"]),
        "dhc": set(ga_parts["zcta"]),
    }
    if len({frozenset(v) for v in lists.values()}) != 1 or not (
        len(lists["dhc"]) == NUM_GEORGIA_ZCTAS == ga_parts.height
    ):
        raise ValueError(
            f"Georgia ZCTA lists differ: { {k: len(v) for k, v in lists.items()} }"
        )

    shares = _shares(placed, ga_parts, national)
    _check_share_sums(shares, _check_cross_state(shares, rel))
    if not set(shares["county_fips"]) <= counties:
        raise ValueError("A share's county is not in the counties dimension")
    not_ga = shares.filter(~is_georgia_zip(pl.col("zcta")))
    if not_ga.height:
        raise ValueError(f"Georgia ZCTAs failing is_georgia_zip: {not_ga['zcta']}")
    facts = _note(manifest, shares)
    logger.info(
        f"ZIP-county table: {facts['georgia_zctas']} Georgia ZCTAs, "
        f"{shares.height} ZCTA x county rows; checks passed"
    )
    return ZipCounty(
        shares=shares, national_zctas=frozenset(national["zcta"]), facts=facts
    )


# =============================================================================
# Allocation and prose
# =============================================================================


def allocate(
    df: pl.DataFrame, zip_col: str, value_cols: list[str], shares: pl.DataFrame
) -> pl.DataFrame:
    """Split each row's values across Georgia counties by its ZCTA's shares.

    Inner join of the normalized ZIP in ``zip_col`` on ``shares.zcta``; adds
    ``county_fips`` and ``share`` and multiplies every value column by the
    share (Float64, unrounded; a NULL stays NULL). A row whose ZIP is not a
    Georgia ZCTA drops out, so count those first.
    """
    return df.join(
        shares.select(pl.col("zcta").alias(zip_col), "county_fips", "share"),
        on=zip_col,
        how="inner",
    ).with_columns(
        (pl.col(c).cast(pl.Float64) * pl.col("share")).alias(c) for c in value_cols
    )


def allocation_text(noun: str) -> str:
    """One sentence on the method, for a contract's limitations or usage."""
    return (
        f"{noun} are placed in counties by ZIP code through the Census "
        "Bureau's 2020 ZIP Code Tabulation Areas (ZCTAs): a ZIP's figure is "
        "split among the Georgia counties its 2020 residents live in, in "
        "proportion to their 2020 Census population, and the part matching "
        "residents in another state (ZCTAs 30165, 30741 and 36855 cross the "
        "state line) is left out."
    )


# =============================================================================
# HRSA's ZIP Code to ZCTA crosswalk (non-ZCTA ZIPs; patients and facilities)
# =============================================================================

HRSA_XWALK_DIR = Path("data/bronze/health/reference/hrsa_zip_zcta_crosswalk")
HRSA_XWALK_EDITIONS = (2021, 2022, 2023, 2024, 2025)
# Headers upper-cased (2021-2023 spell ``zcta`` / ``zip_join_type`` in lower case).
HRSA_XWALK_COLUMNS = [
    "ZIP_CODE",
    "PO_NAME",
    "STATE",
    "ZIP_TYPE",
    "ZCTA",
    "ZIP_JOIN_TYPE",
]
HRSA_XWALK_NOTES_SHEET = "Sources and Data Notes"
# The notes sheet must still credit the ZIP points to Esri's layer (the
# attribution and terms caveat the topics state).
ESRI_ZIP_POINTS_ITEM_ID = "dc123f738bf846779c49db6472f82a4b"
JOIN_MATCH, JOIN_SPATIAL = "Zip matches ZCTA", "Spatial join to ZCTA"
GEORGIA_ZIP_TYPES = frozenset({"Zip Code Area", "Post Office or large volume customer"})
ZCTA_SOURCE_ZCTA, ZCTA_SOURCE_CROSSWALK = "zcta", "hrsa_crosswalk"


@dataclass(frozen=True)
class XwalkPin:
    """One edition's pinned shape (bronze report of the crosswalk directory)."""

    sheet: str
    rows: int  # data rows of the ZIP sheet, national
    georgia_zips: int  # ZIPs passing ``is_georgia_zip`` (36855 included)
    non_zcta: int  # of those, ZIPs that are not Georgia 2020 ZCTAs
    placed: int  # of those, mapped to a Georgia 2020 ZCTA


HRSA_XWALK_PINS = {
    2021: XwalkPin("Zip to ZCTA", 41_091, 952, 200, 195),
    2022: XwalkPin("ZiptoZCTA", 41_061, 951, 199, 199),
    2023: XwalkPin("ZiptoZCTA", 41_062, 951, 199, 199),
    2024: XwalkPin("ZiptoZCTA", 41_061, 951, 199, 199),
    2025: XwalkPin("ZIPtoZCTA", 41_044, 951, 199, 199),
}
# Editions never used, with what makes them unusable (checked every run, so
# a re-issued edition stops the run until it is looked at again). The 2021
# edition uses 2019 TIGER ZCTAs (2010-based): it maps 21 Georgia ZIPs that are
# 2020 ZCTAs to another ZCTA and 5 Georgia ZIPs (30164, 30438, 30475, 30903,
# 31304) to ZCTAs retired in 2020; 30475, 30903 and 31304 hold UDS patients.
HRSA_XWALK_UNUSABLE = {
    2021: {"contradicts_a_2020_zcta": 21, "outside_georgia_zctas": 5}
}


def nearest_edition(year: int, editions: Iterable[int]) -> int:
    """The year's own edition, else the nearest (ties to the earlier)."""
    eds = sorted(editions)
    if not eds:
        raise ValueError("No usable crosswalk edition")
    return min(eds, key=lambda e: (abs(e - year), e))


def check_crosswalk_edition(
    df: pl.DataFrame,
    edition: int,
    georgia_zctas: set[str] | frozenset[str],
    national_zctas: set[str] | frozenset[str],
) -> dict:
    """Check one edition's Georgia rows against the 2020 ZCTAs; return facts.

    ``df`` has the upper-cased ``HRSA_XWALK_COLUMNS`` (all text). Georgia rows
    are the ZIPs passing ``is_georgia_zip``. Always raises on a malformed
    Georgia row (a repeated ZIP, a ZCTA that is not 5 digits, an unknown ZIP
    or join type, a join type that disagrees with ZIP = ZCTA, a Georgia-prefix
    ZIP filed under another state). The two vintage tests are returned, not
    raised: ``outside`` (a Georgia ZIP mapped to a ZCTA outside Georgia's 2020
    set) and ``contradicts`` (a ZIP that is itself a 2020 ZCTA mapped
    elsewhere); the caller stops on them for a usable edition.
    """
    ga = df.filter(is_georgia_zip(pl.col("ZIP_CODE")))
    name = f"HRSA crosswalk {edition}"
    if ga["ZIP_CODE"].n_unique() != ga.height:
        raise ValueError(f"{name}: a Georgia ZIP repeats")
    bad_zcta = ga.filter(~pl.col("ZCTA").str.contains(r"^\d{5}$").fill_null(False))
    bad_type = ga.filter(~pl.col("ZIP_TYPE").is_in(sorted(GEORGIA_ZIP_TYPES)))
    bad_join = ga.filter(
        ~pl.col("ZIP_JOIN_TYPE").is_in([JOIN_MATCH, JOIN_SPATIAL])
        | (
            (pl.col("ZIP_JOIN_TYPE") == JOIN_MATCH)
            != (pl.col("ZIP_CODE") == pl.col("ZCTA"))
        )
    )
    bad_state = ga.filter(
        ~pl.col("ZIP_CODE").is_in(OTHER_STATE_ZCTAS_WITH_GEORGIA_RESIDENTS)
        & (pl.col("STATE") != "GA")
    )
    if bad_zcta.height or bad_type.height or bad_join.height or bad_state.height:
        raise ValueError(
            f"{name}: Georgia rows with a malformed ZCTA ({bad_zcta.height}), an "
            f"unknown ZIP type ({bad_type.height}), a join type that disagrees "
            f"with ZIP = ZCTA ({bad_join.height}) or another state "
            f"({bad_state.height}): "
            f"{pl.concat([bad_zcta, bad_type, bad_join, bad_state]).head(5).rows()}"
        )
    is_ga_zcta = pl.col("ZIP_CODE").is_in(sorted(georgia_zctas))
    in_set = pl.col("ZCTA").is_in(sorted(georgia_zctas))
    outside = ga.filter(~in_set)
    contradicts = ga.filter(
        pl.col("ZIP_CODE").is_in(sorted(national_zctas))
        & (pl.col("ZCTA") != pl.col("ZIP_CODE"))
    )
    non_zcta = ga.filter(~is_ga_zcta)
    cols = ["ZIP_CODE", "PO_NAME", "ZIP_TYPE", "ZCTA", "ZIP_JOIN_TYPE"]
    return {
        "georgia_zips": ga.height,
        "non_zcta": non_zcta.height,
        "placed": non_zcta.filter(in_set).height,
        "non_zcta_by_zip_type": dict(
            non_zcta.group_by("ZIP_TYPE").len().sort("ZIP_TYPE").rows()
        ),
        "outside": outside.select(cols).sort("ZIP_CODE").rows(),
        "contradicts": contradicts.select(cols).sort("ZIP_CODE").rows(),
        "mapping": non_zcta.filter(in_set).select(
            pl.lit(edition, dtype=pl.Int32).alias("edition"),
            pl.col("ZIP_CODE").alias("zip"),
            pl.col("ZCTA").alias("zcta"),
            pl.col("ZIP_TYPE").alias("zip_type"),
        ),
    }


@dataclass(frozen=True)
class ZipZctaCrosswalk:
    """The checked crosswalk: Georgia ZIPs that are not 2020 ZCTAs -> ZCTA."""

    mapping: pl.DataFrame  # edition, zip, zcta, zip_type (usable editions)
    editions: tuple[int, ...]  # usable editions
    facts: dict = field(default_factory=dict)

    def edition_for(self, year: int) -> int:
        """The edition placing ``year``'s ZIPs (own, else the nearest usable)."""
        return nearest_edition(year, self.editions)

    def zip_to_zcta(self, years: Iterable[int]) -> pl.DataFrame:
        """``year``, ``zip``, ``zcta``, ``edition`` for each year's edition."""
        frames = [
            self.mapping.filter(pl.col("edition") == self.edition_for(y))
            .with_columns(pl.lit(y, dtype=pl.Int32).alias("year"))
            .select("year", "zip", "zcta", "edition")
            for y in sorted(set(years))
        ]
        if not frames:
            return pl.DataFrame(
                schema={
                    "year": pl.Int32, "zip": pl.Utf8, "zcta": pl.Utf8,
                    "edition": pl.Int32,
                }
            )  # fmt: skip
        return pl.concat(frames)


def _declared_rows(path: Path, sheet: str) -> int:
    """Data rows the sheet's dimension declares (header excluded)."""
    wb = openpyxl.load_workbook(path, read_only=True)
    try:
        return wb[sheet].max_row - 1
    finally:
        wb.close()


def _read_xwalk_edition(edition: int, manifest) -> tuple[pl.DataFrame, str]:
    """One edition's ZIP sheet (text, headers upper-cased) and its notes."""
    pin = HRSA_XWALK_PINS[edition]
    path = HRSA_XWALK_DIR / f"ZIPCodetoZCTACrosswalk{edition}UDS.xlsx"
    df = pl.read_excel(
        path, sheet_name=pin.sheet, engine="calamine", infer_schema_length=0
    )
    df.columns = [c.strip().upper() for c in df.columns]
    if df.columns != HRSA_XWALK_COLUMNS:
        raise ValueError(f"{path.name}: unexpected header {df.columns}")
    declared = _declared_rows(path, pin.sheet)
    manifest.record_read_loss(edition, f"{path.name}:{pin.sheet}", declared, df.height)
    if declared != df.height or df.height != pin.rows:
        raise ValueError(
            f"{path.name}: {df.height:,} rows read, {declared:,} declared, "
            f"{pin.rows:,} pinned"
        )
    manifest.record_file(
        path, edition, f"hrsa_zip_zcta_crosswalk_{edition}", df.height, df.columns
    )
    notes = pl.read_excel(
        path,
        sheet_name=HRSA_XWALK_NOTES_SHEET,
        engine="calamine",
        infer_schema_length=0,
        has_header=False,
    )
    cells = [" ".join(str(v).split()) for row in notes.rows() for v in row if v]
    text = " ".join(cells)
    if "esri_dm" not in text or ESRI_ZIP_POINTS_ITEM_ID not in text:
        raise ValueError(f"{path.name}: the notes no longer credit Esri's ZIP points")
    # The cell stating the edition's ZCTA (and ZIP) vintage, for the manifest.
    vintage = next((c for c in cells if "vintage" in c.lower()), "")[:400]
    return df.with_columns(pl.col(c).str.strip_chars() for c in df.columns), vintage


def read_zip_zcta_crosswalk(manifest, zip_county: ZipCounty) -> ZipZctaCrosswalk:
    """Read and check every edition (module docstring); stop on any failure."""
    georgia = frozenset(zip_county.shares["zcta"])
    usable, mappings, facts = [], [], {}
    for edition in HRSA_XWALK_EDITIONS:
        df, vintage = _read_xwalk_edition(edition, manifest)
        f = check_crosswalk_edition(df, edition, georgia, zip_county.national_zctas)
        pin = HRSA_XWALK_PINS[edition]
        got = (f["georgia_zips"], f["non_zcta"], f["placed"])
        if got != (pin.georgia_zips, pin.non_zcta, pin.placed):
            raise ValueError(
                f"HRSA crosswalk {edition}: Georgia ZIPs, non-ZCTA ZIPs, placed "
                f"{got} differ from the pins {pin}"
            )
        bad = {
            "contradicts_a_2020_zcta": f["contradicts"],
            "outside_georgia_zctas": f["outside"],
        }
        if edition in HRSA_XWALK_UNUSABLE:
            counts = {k: len(v) for k, v in bad.items()}
            if counts != HRSA_XWALK_UNUSABLE[edition]:
                raise ValueError(
                    f"HRSA crosswalk {edition} (pinned unusable) changed: {counts}, "
                    f"pinned {HRSA_XWALK_UNUSABLE[edition]}; look at it again"
                )
        elif f["outside"] or f["contradicts"]:
            raise ValueError(
                f"HRSA crosswalk {edition} disagrees with the 2020 ZCTAs: "
                f"{ {k: v[:10] for k, v in bad.items()} }"
            )
        else:
            usable.append(edition)
            mappings.append(f["mapping"])
        facts[edition] = {
            "used": edition not in HRSA_XWALK_UNUSABLE,
            "zcta_and_zip_vintage": vintage,
            "georgia_zips": f["georgia_zips"],
            "non_zcta_georgia_zips": f["non_zcta"],
            "non_zcta_placed_in_a_georgia_2020_zcta": f["placed"],
            "non_zcta_by_zip_type": f["non_zcta_by_zip_type"],
            **{k: [r[0] for r in v] for k, v in bad.items()},
        }
    xwalk = ZipZctaCrosswalk(
        mapping=pl.concat(mappings), editions=tuple(usable), facts=facts
    )
    manifest.add_note(
        "hrsa_zip_zcta_crosswalk",
        {
            "rule": (
                "a Georgia ZIP that is not a Georgia 2020 ZCTA takes the ZCTA HRSA's "
                "ZIP Code to ZCTA crosswalk assigns it (the ZCTA around its ZIP "
                "point; points: Esri, via HRSA), from the data year's own edition, "
                "else the nearest usable one (ties to the earlier); a ZIP in neither "
                "source stays unplaced"
            ),
            "checks": (
                "per edition: header, rows and Georgia counts pinned; Georgia ZIPs "
                "unique, ZCTAs 5 digits, join type = (ZIP = ZCTA); every Georgia ZIP "
                "maps into Georgia's 2020 ZCTAs and every ZIP that is a 2020 ZCTA "
                "maps to itself (a usable edition stops the run otherwise); the "
                "notes still credit Esri's ZIP points"
            ),
            "usable_editions": list(usable),
            "unusable_editions": {
                str(e): "2019 TIGER ZCTAs (2010-based): fails both 2020 tests"
                for e in HRSA_XWALK_UNUSABLE
            },
            "editions": {str(e): v for e, v in facts.items()},
        },
    )
    logger.info(
        f"HRSA ZIP-ZCTA crosswalk: editions {usable} used "
        f"({xwalk.mapping.height} non-ZCTA Georgia ZIP rows); "
        f"{sorted(HRSA_XWALK_UNUSABLE)} on 2010 ZCTAs, not used"
    )
    return xwalk


def resolve_zcta(
    df: pl.DataFrame,
    zip_col: str,
    year_col: str,
    zip_county: ZipCounty,
    crosswalk: ZipZctaCrosswalk,
) -> pl.DataFrame:
    """Add ``zcta`` and ``zcta_source`` to rows carrying a normalized ZIP.

    ``zcta`` is the ZIP itself when it is a Georgia 2020 ZCTA
    (``zcta_source = 'zcta'``); otherwise the ZCTA the year's crosswalk
    edition assigns (``'hrsa_crosswalk'``, with ``xwalk_edition``); otherwise
    NULL (unplaced: a ZIP in neither source). Row count is unchanged.
    """
    georgia = sorted(set(zip_county.shares["zcta"]))
    years = df[year_col].drop_nulls().unique().to_list()
    xw = crosswalk.zip_to_zcta(years).rename(
        {
            "year": year_col,
            "zip": zip_col,
            "zcta": "_xw_zcta",
            "edition": "xwalk_edition",
        }
    )
    out = df.join(
        xw.with_columns(pl.col(year_col).cast(df.schema[year_col])),
        on=[year_col, zip_col],
        how="left",
    )
    if out.height != df.height:
        raise ValueError("The crosswalk repeats a ZIP within an edition")
    is_zcta = pl.col(zip_col).is_in(georgia)
    return out.with_columns(
        pl.when(is_zcta)
        .then(pl.col(zip_col))
        .otherwise(pl.col("_xw_zcta"))
        .alias("zcta"),
        pl.when(is_zcta)
        .then(pl.lit(ZCTA_SOURCE_ZCTA))
        .when(pl.col("_xw_zcta").is_not_null())
        .then(pl.lit(ZCTA_SOURCE_CROSSWALK))
        .otherwise(None)
        .alias("zcta_source"),
        pl.when(is_zcta)
        .then(None)
        .otherwise(pl.col("xwalk_edition"))
        .alias("xwalk_edition"),
    ).drop("_xw_zcta")


def crosswalk_text() -> str:
    """One sentence on placing non-ZCTA ZIPs, for limitations or descriptions."""
    return (
        "A ZIP code that is not a ZCTA (a PO box, single-organization or newer "
        "ZIP) is placed in the ZCTA that HRSA's ZIP Code to ZCTA crosswalk "
        "assigns it (the ZCTA around its ZIP point; the ZIP points are Esri's, "
        "via HRSA), and from there like any ZIP in that ZCTA."
    )
