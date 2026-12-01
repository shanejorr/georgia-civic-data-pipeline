"""Shared logic for HRSA's shortage-area topics.

Used by ``health/hrsa/hpsa_designations`` (Health Professional Shortage Areas)
and ``health/hrsa/mua_designations`` (Medically Underserved Areas and
Populations). Both publish one row per county (x discipline, for HPSAs) x
year, rebuilt from HRSA's designation and withdrawal dates, with the share of
the county's residents living in a geographic designation as the key metric
and a coverage status beside it (``src/etl/health/CLAUDE.md``, "Shortage
areas"; docs C1). What lives here:

1. **Years and as-of dates** (``as_of_dates``, ``active_by_year``,
   ``check_status_matches_dates``): year Y is the designations in effect on
   December 31 of Y, from ``FIRST_YEAR`` (2000, the health domain floor) to
   the year before the file's build date; the build year is the build date
   itself. A designation is in effect on date D when it was designated on or
   before D and not withdrawn on or before D (``Proposed For Withdrawal`` is
   still designated: HRSA has not withdrawn it).
2. **2020 Census population atoms** (``read_population_atoms``): every
   Georgia resident (2020 Census, P.L. 94-171 ``P1_001N`` per block, from
   ``census/reference/blocks``) placed in one piece of a 2020 block x 2010
   tract overlap (from the block relationship file in
   ``census/reference/relationship_2010_2020``). A block split between
   2010 tracts is split by land area (``AREALAND_INT / AREALAND_2020``); a
   populated block with no land goes whole to the 2010 tract its area lies in.
   The atoms sum to the 2020 Census count, 10,711,908, and carry the 2020
   block's county and 2020 tract.
3. **Tract vintage per designation** (``read_tract_codes``,
   ``designation_tract_vintage``): HRSA still lists some designations on 2010
   tracts. A designation with any code that is a 2010 tract and not a 2020
   tract is read entirely as 2010 tracts; one with any 2020-only code as 2020
   tracts; one whose codes are all valid in both vintages as 2010 tracts when
   it ended before 2020 (it cannot have used 2020 tracts), and otherwise as
   the caller decides (``ambiguous_vintage``; the run stops without one). A
   code in neither vintage, or a designation mixing 2010-only and 2020-only
   codes, stops the run.
4. **Covered residents** (``tract_component_atoms``, ``union_population``):
   a tract component covers the atoms of its tract in its own vintage whose
   2020 block lies in the component's county (atoms across a county line,
   from 2010-2020 boundary corrections, are left out and returned for the
   manifest). The covered population of a group (county x year, x
   discipline) is the union of its designations' atoms, so a resident named
   by two designations counts once. A designation's own population (HRSA's
   figure, repeated on each county row of a multi-county designation) is
   never used, split or summed.
5. **County subdivisions** (``read_block_county_subdivisions``,
   ``csd_component_atoms``): a county subdivision component covers the 2020
   blocks of that subdivision, whole. Georgia's subdivisions are census
   county divisions (CCDs). No Census file lists each Georgia block's CCD
   (the 2020 Block Assignment Files cover only minor civil divisions, and
   the TIGER block layer has no subdivision code), so each 2020 block is
   placed in the 2020 CCD containing its TIGER interior point
   (``census/reference/blocks``, ``census/reference/county_subdivisions``).
   2020 blocks nest within county subdivisions, so the assignment is exact;
   the run checks that every block lands in one CCD of its own county, that
   each CCD's land and water area equal its blocks', and that its blocks add
   up to the CCD's published 2020 population. HRSA's 10-digit codes are read
   as 2020 CCDs: Georgia's 586 CCD codes are the same in 2010 and 2020, the
   lines moved little between them, and the designations predate both. A
   code that is not a 2020 CCD of its component's county stops the run.
6. **Coverage status** (``coverage_statuses``, ``coverage_status_expr``): the
   widest kind of designation in the county, in this order: a geographic
   designation of the whole county; a population-group designation of the
   whole county (low-income residents, for HPSAs); a geographic or
   population designation of some tracts or subdivisions; facility
   designations only (HPSAs; MUA/P has no facility designations, so its
   topic passes ``facilities=False`` / ``facility=None`` and has no such
   tier); none.
7. **Shared prose** (``share_method_text``, ``history_text``,
   ``vintage_text``, ``subdivision_text``): the sentences both contracts use
   for the calculation.

Each topic supplies: reading and pinning its own HRSA file(s) (headers,
vocabularies, Georgia filter on the component's county FIPS); the mapping of
its designation types to geographic / population / facility and of its
component types to county / tract / subdivision; its status labels (the
population-group tier's name, and whether a facility tier exists); its tract
vintage decision for designations whose codes are valid in both vintages
(``ambiguous_vintage``); its own counts, scores and prose; and its
``topic-status.yaml`` ``bronze:`` list naming the census reference
directories read here (``relationship_2010_2020``, ``blocks``,
``county_subdivisions``).
"""

from __future__ import annotations

import io
import json
import logging
import zipfile
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl
import pyogrio
import shapely

logger = logging.getLogger(__name__)

# =============================================================================
# Constants
# =============================================================================

FIRST_YEAR = 2000  # health domain floor (src/etl/health/CLAUDE.md, Year semantics)
GEORGIA_STATE_FIPS = "13"
NUM_GEORGIA_COUNTIES = 159
GEORGIA_POPULATION_2020 = 10_711_908  # 2020 Census (P.L. 94-171), Georgia
NUM_BLOCKS_2020 = 232_717
NUM_TRACTS_2020 = 2_796

RELATIONSHIP_DIR = Path("data/bronze/census/reference/relationship_2010_2020")
BLOCKS_DIR = Path("data/bronze/census/reference/blocks")
TRACT_RELATIONSHIP_FILE = RELATIONSHIP_DIR / "tab20_tract20_tract10_st13.txt"
BLOCK_RELATIONSHIP_ZIP = RELATIONSHIP_DIR / "TAB2010_TAB2020_ST13.zip"
BLOCK_RELATIONSHIP_MEMBER = "tab2010_tab2020_st13_ga.txt"
BLOCK_POPULATION_GLOB = "dec_pl_2020_blocks_*.json"
TRACTS_DIMENSION = Path("data/gold/_dimensions/tracts.parquet")
COUNTIES_DIMENSION = Path("data/gold/_dimensions/counties.parquet")

TRACT_RELATIONSHIP_ROWS = 3_719
BLOCK_RELATIONSHIP_ROWS = 346_508
TRACT_RELATIONSHIP_COLUMNS = [
    "OID_TRACT_20", "GEOID_TRACT_20", "NAMELSAD_TRACT_20", "AREALAND_TRACT_20",
    "AREAWATER_TRACT_20", "MTFCC_TRACT_20", "FUNCSTAT_TRACT_20", "OID_TRACT_10",
    "GEOID_TRACT_10", "NAMELSAD_TRACT_10", "AREALAND_TRACT_10",
    "AREAWATER_TRACT_10", "MTFCC_TRACT_10", "FUNCSTAT_TRACT_10",
    "AREALAND_PART", "AREAWATER_PART",
]  # fmt: skip
BLOCK_RELATIONSHIP_COLUMNS = [
    "STATE_2010", "COUNTY_2010", "TRACT_2010", "BLK_2010", "BLKSF_2010",
    "AREALAND_2010", "AREAWATER_2010", "BLOCK_PART_FLAG_O", "STATE_2020",
    "COUNTY_2020", "TRACT_2020", "BLK_2020", "BLKSF_2020", "AREALAND_2020",
    "AREAWATER_2020", "BLOCK_PART_FLAG_R", "AREALAND_INT", "AREAWATER_INT",
]  # fmt: skip
# Only these are read from the 24 MB block file (memory: a few hundred MB peak).
BLOCK_RELATIONSHIP_USED = [
    "STATE_2010", "COUNTY_2010", "TRACT_2010", "STATE_2020", "COUNTY_2020",
    "TRACT_2020", "BLK_2020", "AREALAND_2020", "AREAWATER_2020",
    "AREALAND_INT", "AREAWATER_INT",
]  # fmt: skip
BLOCK_POPULATION_HEADER = ["P1_001N", "P3_001N", "state", "county", "tract", "block"]

# County subdivisions: 2020 TIGER CCD polygons, the published 2020 CCD counts,
# and the 2020 TIGER block layer's interior points and areas (no geometry).
CSD_DIR = Path("data/bronze/census/reference/county_subdivisions")
CSD_ZIP = CSD_DIR / "tl_2020_13_cousub.zip"
CSD_POPULATION_FILE = CSD_DIR / "dec_pl_2020_county_subdivisions.json"
CSD_POPULATION_HEADER = ["NAME", "P1_001N", "state", "county", "county subdivision"]
CSD_COLUMNS = ["STATEFP", "COUNTYFP", "COUSUBFP", "GEOID", "CLASSFP", "ALAND", "AWATER"]
CSD_CLASS = "Z5"  # census county division (no minor civil divisions in Georgia)
NUM_COUNTY_SUBDIVISIONS_2020 = 586
BLOCK_TIGER_ZIP = BLOCKS_DIR / "tl_2020_13_tabblock20.zip"
BLOCK_TIGER_COLUMNS = ["GEOID20", "ALAND20", "AWATER20", "INTPTLAT20", "INTPTLON20"]

# A designation whose codes are all valid in both vintages and that ended
# before this date is read as 2010 tracts: 2020 tracts did not exist yet.
AMBIGUOUS_VINTAGE_CUTOFF = date(2020, 1, 1)
VINTAGE_2010 = "2010"
VINTAGE_2020 = "2020"

WEIGHT_TOLERANCE = 1e-9  # a block's piece weights must sum to 1
POPULATION_TOLERANCE = 1e-4  # atoms vs block and state totals (people)

# Coverage status tiers, widest first; the topic names the population tier.
TIER_WHOLE_GEOGRAPHIC = "whole_county"
TIER_PART = "part_of_county"
TIER_FACILITIES = "facilities_only"
TIER_NONE = "none"


# =============================================================================
# 1. Years and as-of dates
# =============================================================================


def as_of_dates(build_date: date, first_year: int = FIRST_YEAR) -> pl.DataFrame:
    """One row per gold year: ``year`` (Int32) and its ``as_of`` date.

    Years ``first_year`` .. build year - 1 are December 31; the build year is
    the file's build date (the latest state HRSA publishes).
    """
    if build_date.year <= first_year:
        raise ValueError(f"Build date {build_date} is not after {first_year}")
    years = list(range(first_year, build_date.year + 1))
    as_of = [date(y, 12, 31) for y in years[:-1]] + [build_date]
    return pl.DataFrame(
        {"year": years, "as_of": as_of},
        schema={"year": pl.Int32, "as_of": pl.Date},
    )


def active_by_year(
    designations: pl.DataFrame,
    as_of: pl.DataFrame,
    *,
    id_col: str,
    start_col: str,
    end_col: str,
) -> pl.DataFrame:
    """``(year, id_col)`` for every designation in effect on each as-of date.

    In effect on D: ``start_col <= D`` and (``end_col`` is NULL or
    ``end_col > D``); a designation withdrawn on D is no longer in effect on
    D. ``designations`` has one row per designation.
    """
    if designations[id_col].n_unique() != designations.height:
        raise ValueError(f"active_by_year needs one row per {id_col}")
    return (
        designations.select(id_col, start_col, end_col)
        .join(as_of, how="cross")
        .filter(
            (pl.col(start_col) <= pl.col("as_of"))
            & (pl.col(end_col).is_null() | (pl.col(end_col) > pl.col("as_of")))
        )
        .select("year", id_col)
        .sort("year", id_col)
    )


def check_status_matches_dates(
    designations: pl.DataFrame,
    build_date: date,
    *,
    id_col: str,
    status_col: str,
    start_col: str,
    end_col: str,
    active_statuses: set[str],
    withdrawn_status: str,
) -> dict[str, int]:
    """Stop unless the dates reproduce HRSA's current status on the build date.

    Every designation with an ``active_statuses`` status must be in effect on
    the build date by its dates (designated on or before it, no withdrawal
    date), and every ``withdrawn_status`` one must carry a withdrawal date on
    or before it, never before its designation date. So the latest year,
    rebuilt from dates, is exactly HRSA's current list. Returns the counts.
    """
    d = designations
    bad_active = d.filter(
        pl.col(status_col).is_in(sorted(active_statuses))
        & (
            pl.col(start_col).is_null()
            | (pl.col(start_col) > build_date)
            | pl.col(end_col).is_not_null()
        )
    )
    bad_withdrawn = d.filter(
        (pl.col(status_col) == withdrawn_status)
        & (
            pl.col(end_col).is_null()
            | (pl.col(end_col) > build_date)
            | (pl.col(end_col) < pl.col(start_col))
        )
    )
    other = d.filter(
        ~pl.col(status_col).is_in(sorted(active_statuses | {withdrawn_status}))
    )
    if bad_active.height or bad_withdrawn.height or other.height:
        raise ValueError(
            "Designation status and dates disagree: "
            f"active without a clean start/end {bad_active[id_col].to_list()[:10]}, "
            f"withdrawn without a valid date {bad_withdrawn[id_col].to_list()[:10]}, "
            f"unknown status {other[status_col].unique().to_list()}"
        )
    return {
        s: int(d.filter(pl.col(status_col) == s).height)
        for s in sorted(active_statuses | {withdrawn_status})
    }


# =============================================================================
# 2. 2020 Census population atoms
# =============================================================================


def _expected_counties() -> list[str]:
    counties = pl.read_parquet(COUNTIES_DIMENSION, columns=["county_fips"])
    fips = sorted(counties["county_fips"].to_list())
    if len(fips) != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {len(fips)} counties")
    return fips


def read_block_population(manifest) -> pl.DataFrame:
    """2020 Census population per Georgia block (``block_geoid``, ``population``).

    Reads the 159 P.L. 94-171 API responses in ``census/reference/blocks``
    (one per county, ``P1_001N`` = total population), as served. Stops unless
    there is exactly one file per county of the counties dimension, every
    header is the expected one, every block appears once, every value is a
    whole number, and the blocks add up to the 2020 Census count and to the
    tracts dimension's ``population_2020`` for every tract.
    """
    counties = _expected_counties()
    paths = sorted(BLOCKS_DIR.glob(BLOCK_POPULATION_GLOB))
    found = [p.stem.rsplit("_", 1)[1] for p in paths]
    expected = [c[2:] for c in counties]
    if found != expected:
        raise ValueError(
            f"Block population files do not match the counties dimension: "
            f"missing {sorted(set(expected) - set(found))}, "
            f"extra {sorted(set(found) - set(expected))}"
        )
    frames = []
    for path in paths:
        rows = json.loads(path.read_text())
        if rows[0] != BLOCK_POPULATION_HEADER:
            raise ValueError(f"{path.name}: unexpected header {rows[0]}")
        df = pl.DataFrame(rows[1:], schema=BLOCK_POPULATION_HEADER, orient="row")
        county = path.stem.rsplit("_", 1)[1]
        if set(df["state"].unique()) != {GEORGIA_STATE_FIPS} or set(
            df["county"].unique()
        ) != {county}:
            raise ValueError(f"{path.name}: rows from another state or county")
        frames.append(df)
    raw = pl.concat(frames)
    blocks = raw.select(
        (pl.col("state") + pl.col("county") + pl.col("tract") + pl.col("block")).alias(
            "block_geoid"
        ),
        pl.col("P1_001N").cast(pl.Int64, strict=True).alias("population"),
    )
    manifest.record_file(
        BLOCKS_DIR / "dec_pl_2020_blocks_{county}.json",
        2020,
        "pl_94_171_blocks",
        raw.height,
        BLOCK_POPULATION_HEADER,
    )
    if (
        blocks.height != NUM_BLOCKS_2020
        or blocks["block_geoid"].n_unique() != NUM_BLOCKS_2020
        or blocks["block_geoid"].str.len_chars().unique().to_list() != [15]
        or blocks["population"].min() < 0
        or blocks["population"].sum() != GEORGIA_POPULATION_2020
    ):
        raise ValueError(
            f"Block populations: {blocks.height:,} rows, "
            f"{blocks['block_geoid'].n_unique():,} blocks, total "
            f"{blocks['population'].sum():,} (expected {NUM_BLOCKS_2020:,} "
            f"blocks, {GEORGIA_POPULATION_2020:,} people)"
        )
    tracts = pl.read_parquet(
        TRACTS_DIMENSION, columns=["tract_geoid", "population_2020"]
    )
    by_tract = blocks.group_by(
        pl.col("block_geoid").str.slice(0, 11).alias("tract_geoid")
    ).agg(pl.col("population").sum())
    check = tracts.join(by_tract, on="tract_geoid", how="full", coalesce=True)
    mismatch = check.filter(
        pl.col("population").is_null()
        | pl.col("population_2020").is_null()
        | (pl.col("population") != pl.col("population_2020"))
    )
    if tracts.height != NUM_TRACTS_2020 or mismatch.height:
        raise ValueError(
            "Block populations do not add up to the tracts dimension's "
            f"population_2020: {mismatch.head(10).to_dicts()}"
        )
    return blocks


def _read_pipe_file(
    data: bytes,
    expected_columns: list[str],
    expected_rows: int,
    name: str,
    manifest,
    columns: list[str] | None = None,
) -> pl.DataFrame:
    """Read a pipe-delimited Census relationship file, every column a string."""
    text = data.decode("utf-8-sig")  # the files start with a byte-order mark
    lines = text.splitlines()
    header = lines[0].split("|")
    if header != expected_columns:
        raise ValueError(f"{name}: unexpected header {header}")
    raw_rows = sum(1 for line in lines[1:] if line)
    df = pl.read_csv(
        io.BytesIO(data),
        separator="|",
        infer_schema=False,
        columns=columns,
        quote_char=None,
    )
    manifest.record_read_loss(2020, name, raw_rows, df.height)
    if raw_rows != expected_rows or df.height != expected_rows:
        raise ValueError(
            f"{name}: {raw_rows:,} data lines, {df.height:,} rows read "
            f"(expected {expected_rows:,})"
        )
    manifest.record_file(Path(name), 2020, "rel2020", df.height, header)
    return df


def read_tract_codes(manifest) -> tuple[set[str], set[str]]:
    """Georgia's 2010 and 2020 tract GEOIDs from the tract relationship file.

    Returns ``(codes_2010, codes_2020)``. The 2020 set must be the tracts
    dimension exactly; the 2010 set is every 2010 tract touching a Georgia
    2020 tract (1,969 in Georgia plus three NC/SC tracts on the border).
    """
    df = _read_pipe_file(
        TRACT_RELATIONSHIP_FILE.read_bytes(),
        TRACT_RELATIONSHIP_COLUMNS,
        TRACT_RELATIONSHIP_ROWS,
        TRACT_RELATIONSHIP_FILE.name,
        manifest,
    )
    codes_2020 = set(df["GEOID_TRACT_20"].to_list())
    codes_2010 = set(df["GEOID_TRACT_10"].to_list())
    dim = set(pl.read_parquet(TRACTS_DIMENSION, columns=["tract_geoid"])["tract_geoid"])
    if codes_2020 != dim:
        raise ValueError(
            "The tract relationship file's 2020 tracts are not the tracts dimension"
        )
    if len(codes_2010) != 1_972 or sum(c.startswith("13") for c in codes_2010) != 1_969:
        raise ValueError(
            f"Expected 1,969 Georgia 2010 tracts (+3 NC/SC), found {len(codes_2010):,}"
        )
    return codes_2010, codes_2020


def read_population_atoms(manifest) -> pl.DataFrame:
    """Every 2020 resident placed in a 2020 block x 2010 tract piece.

    Columns: ``tract_geoid_2010``, ``block_geoid`` (2020), ``tract_geoid_2020``,
    ``county_fips`` (the 2020 block's county), ``population`` (Float64, 2020
    Census, split by land share where a block straddles 2010 tracts). One row
    per (2010 tract, 2020 block); the atoms sum to 10,711,908 and to each
    block's population. Stops if the block relationship file and the block
    populations disagree on the set of 2020 blocks, or a block's areas do not
    add up.
    """
    blocks = read_block_population(manifest)
    with zipfile.ZipFile(BLOCK_RELATIONSHIP_ZIP) as zf:
        if zf.namelist() != [BLOCK_RELATIONSHIP_MEMBER]:
            raise ValueError(f"{BLOCK_RELATIONSHIP_ZIP.name}: members {zf.namelist()}")
        data = zf.read(BLOCK_RELATIONSHIP_MEMBER)
    rel = _read_pipe_file(
        data,
        BLOCK_RELATIONSHIP_COLUMNS,
        BLOCK_RELATIONSHIP_ROWS,
        BLOCK_RELATIONSHIP_MEMBER,
        manifest,
        columns=BLOCK_RELATIONSHIP_USED,
    )
    del data
    area_cols = ["AREALAND_2020", "AREAWATER_2020", "AREALAND_INT", "AREAWATER_INT"]
    rel = rel.select(
        (pl.col("STATE_2010") + pl.col("COUNTY_2010") + pl.col("TRACT_2010")).alias(
            "tract_geoid_2010"
        ),
        (
            pl.col("STATE_2020")
            + pl.col("COUNTY_2020")
            + pl.col("TRACT_2020")
            + pl.col("BLK_2020")
        ).alias("block_geoid"),
        *[pl.col(c).cast(pl.Int64, strict=True) for c in area_cols],
    )
    pieces = rel.group_by("tract_geoid_2010", "block_geoid").agg(
        pl.col("AREALAND_2020").first(),
        pl.col("AREAWATER_2020").first(),
        pl.col("AREALAND_2020").n_unique().alias("_n_land"),
        pl.col("AREALAND_INT").sum().alias("land_int"),
        pl.col("AREAWATER_INT").sum().alias("water_int"),
    )
    if pieces["_n_land"].max() != 1:
        raise ValueError("A 2020 block has two different land areas")
    # Each block's pieces must add back to its whole land (and total) area.
    per_block = pieces.group_by("block_geoid").agg(
        pl.col("AREALAND_2020").first(),
        pl.col("AREAWATER_2020").first(),
        pl.col("land_int").sum(),
        pl.col("water_int").sum(),
    )
    unbalanced = per_block.filter(
        (pl.col("land_int") != pl.col("AREALAND_2020"))
        | (pl.col("water_int") != pl.col("AREAWATER_2020"))
        | ((pl.col("AREALAND_2020") + pl.col("AREAWATER_2020")) == 0)
    )
    if unbalanced.height:
        raise ValueError(f"Block areas do not add up: {unbalanced.head(5).to_dicts()}")
    rel_blocks = set(per_block["block_geoid"].to_list())
    pop_blocks = set(blocks["block_geoid"].to_list())
    if rel_blocks != pop_blocks:
        raise ValueError(
            f"Block sets differ: {len(rel_blocks - pop_blocks)} only in the "
            f"relationship file, {len(pop_blocks - rel_blocks)} only in the "
            "population files"
        )
    # Weight: the piece's share of the block's land; a block with no land goes
    # by total area (each such populated block lies in one 2010 tract).
    atoms = (
        pieces.join(blocks, on="block_geoid", how="left")
        .with_columns(
            pl.when(pl.col("AREALAND_2020") > 0)
            .then(pl.col("land_int") / pl.col("AREALAND_2020"))
            .otherwise(
                (pl.col("land_int") + pl.col("water_int"))
                / (pl.col("AREALAND_2020") + pl.col("AREAWATER_2020"))
            )
            .alias("weight")
        )
        .with_columns(
            (pl.col("population") * pl.col("weight")).alias("population"),
            pl.col("block_geoid").str.slice(0, 11).alias("tract_geoid_2020"),
            pl.col("block_geoid").str.slice(0, 5).alias("county_fips"),
        )
    )
    weights = atoms.group_by("block_geoid").agg(pl.col("weight").sum())
    if (weights["weight"] - 1).abs().max() > WEIGHT_TOLERANCE:
        raise ValueError("A block's piece weights do not sum to 1")
    # Populated blocks whose people are split between two or more 2010 tracts.
    split = (
        atoms.filter(pl.col("weight") > 0)
        .group_by("block_geoid")
        .len()
        .filter(pl.col("len") > 1)
    )
    populated_split = blocks.join(split, on="block_geoid", how="semi").filter(
        pl.col("population") > 0
    )
    zero_land_split = atoms.filter(
        (pl.col("AREALAND_2020") == 0)
        & (pl.col("weight") < 1)
        & (pl.col("population") > 0)
    ).height
    if zero_land_split:
        raise ValueError(f"{zero_land_split} populated no-land blocks are split")
    total = atoms["population"].sum()
    if abs(total - GEORGIA_POPULATION_2020) > POPULATION_TOLERANCE:
        raise ValueError(f"Atoms sum to {total}, not {GEORGIA_POPULATION_2020:,}")
    manifest.add_note(
        "population_atoms",
        {
            "atoms": atoms.height,
            "blocks": len(pop_blocks),
            "population": GEORGIA_POPULATION_2020,
            "populated_blocks_split_between_2010_tracts": populated_split.height,
            "people_in_split_blocks": int(populated_split["population"].sum()),
            "populated_blocks_with_no_land": int(
                blocks.join(
                    per_block.filter(pl.col("AREALAND_2020") == 0),
                    on="block_geoid",
                    how="semi",
                )
                .filter(pl.col("population") > 0)
                .height
            ),
        },
    )
    return atoms.select(
        "tract_geoid_2010",
        "block_geoid",
        "tract_geoid_2020",
        "county_fips",
        "population",
    ).sort("block_geoid", "tract_geoid_2010")


# =============================================================================
# 3. Tract vintage per designation
# =============================================================================


def designation_tract_vintage(
    components: pl.DataFrame,
    *,
    id_col: str,
    code_col: str,
    end_col: str,
    codes_2010: set[str],
    codes_2020: set[str],
    ambiguous_vintage: str | None = None,
) -> pl.DataFrame:
    """The tract vintage of each designation with tract components.

    ``components`` has one row per tract component (``id_col``, ``code_col``,
    and the designation's ``end_col`` withdrawal date, NULL if current).
    Returns one row per designation: ``id_col``, ``vintage`` ("2010" /
    "2020"), ``rule`` and the counts of its codes by class (``n_codes``,
    ``n_2010_only``, ``n_2020_only``, ``n_both``). Rules, in order: a code in
    neither vintage, or 2010-only and 2020-only codes in one designation,
    stop the run; any 2020-only code -> 2020; any 2010-only code -> 2010;
    all codes valid in both and ended before 2020 -> 2010; otherwise
    ``ambiguous_vintage`` (the run stops when it is None).
    """
    c2010 = sorted(codes_2010 - codes_2020)
    c2020 = sorted(codes_2020 - codes_2010)
    both = sorted(codes_2010 & codes_2020)
    classed = components.with_columns(
        pl.when(pl.col(code_col).is_in(c2010))
        .then(pl.lit("2010_only"))
        .when(pl.col(code_col).is_in(c2020))
        .then(pl.lit("2020_only"))
        .when(pl.col(code_col).is_in(both))
        .then(pl.lit("both"))
        .otherwise(pl.lit("neither"))
        .alias("_class")
    )
    neither = classed.filter(pl.col("_class") == "neither")
    if neither.height:
        raise ValueError(
            "Tract codes in neither the 2010 nor the 2020 tracts: "
            f"{neither.select(id_col, code_col).head(10).to_dicts()}"
        )
    per = classed.group_by(id_col).agg(
        pl.len().alias("n_codes"),
        (pl.col("_class") == "2010_only").sum().alias("n_2010_only"),
        (pl.col("_class") == "2020_only").sum().alias("n_2020_only"),
        (pl.col("_class") == "both").sum().alias("n_both"),
        pl.col(end_col).first().alias("_end"),
        pl.col(end_col).n_unique().alias("_n_end"),
    )
    if per["_n_end"].max() != 1:
        raise ValueError("A designation has two withdrawal dates")
    mixed = per.filter((pl.col("n_2010_only") > 0) & (pl.col("n_2020_only") > 0))
    if mixed.height:
        raise ValueError(
            f"Designations mixing 2010-only and 2020-only tract codes: "
            f"{mixed[id_col].to_list()}"
        )
    ended_early = pl.col("_end").is_not_null() & (
        pl.col("_end") < AMBIGUOUS_VINTAGE_CUTOFF
    )
    per = per.with_columns(
        pl.when(pl.col("n_2020_only") > 0)
        .then(pl.lit("2020_only_code"))
        .when(pl.col("n_2010_only") > 0)
        .then(pl.lit("2010_only_code"))
        .when(ended_early)
        .then(pl.lit("all_codes_both_ended_before_2020"))
        .otherwise(pl.lit("all_codes_both_current_after_2020"))
        .alias("rule")
    )
    undecided = per.filter(pl.col("rule") == "all_codes_both_current_after_2020")
    if undecided.height and ambiguous_vintage not in (VINTAGE_2010, VINTAGE_2020):
        raise ValueError(
            "Designations whose tract codes are all valid in both vintages and "
            "that were in effect in 2020 or later need a vintage decision "
            f"(ambiguous_vintage): {undecided[id_col].to_list()}"
        )
    return (
        per.with_columns(
            pl.when(pl.col("rule") == "2020_only_code")
            .then(pl.lit(VINTAGE_2020))
            .when(
                pl.col("rule").is_in(
                    ["2010_only_code", "all_codes_both_ended_before_2020"]
                )
            )
            .then(pl.lit(VINTAGE_2010))
            .otherwise(pl.lit(ambiguous_vintage))
            .alias("vintage")
        )
        .select(
            id_col, "vintage", "rule", "n_codes", "n_2010_only", "n_2020_only", "n_both"
        )
        .sort(id_col)
    )


# =============================================================================
# 4. Covered residents
# =============================================================================


def tract_component_atoms(
    components: pl.DataFrame,
    atoms: pl.DataFrame,
    *,
    id_col: str,
    code_col: str,
    county_col: str = "county_fips",
) -> tuple[pl.DataFrame, pl.DataFrame]:
    """The population atoms each tract component covers.

    ``components``: one row per tract component with ``id_col``,
    ``code_col``, ``county_col`` (the component's county) and ``vintage``.
    A 2020-vintage code covers the atoms of that 2020 tract, a 2010-vintage
    code the atoms of that 2010 tract; only atoms whose 2020 block lies in
    the component's county are kept. Returns ``(covered, dropped)``:
    ``covered`` = ``id_col``, ``county_fips``, ``block_geoid``,
    ``tract_geoid_2010``, ``population``; ``dropped`` = the atoms of a
    component's tract lying in another county (2010-2020 county boundary
    corrections), per component with their population. Stops if a code's
    first five digits are not its component's county, or if a component
    covers no atom at all.
    """
    if components.filter(pl.col(code_col).str.slice(0, 5) != pl.col(county_col)).height:
        raise ValueError("A tract code's county is not its component's county")
    out = []
    for vintage, atom_col in (
        (VINTAGE_2020, "tract_geoid_2020"),
        (VINTAGE_2010, "tract_geoid_2010"),
    ):
        comp = components.filter(pl.col("vintage") == vintage).select(
            id_col,
            pl.col(code_col).alias(atom_col),
            pl.col(county_col).alias("_component_county"),
            "vintage",
            code_col,
        )
        out.append(comp.join(atoms, on=atom_col, how="inner"))
    joined = pl.concat(out, how="diagonal_relaxed")
    reached = joined.select(id_col, code_col).unique()
    missing = components.join(reached, on=[id_col, code_col], how="anti")
    if missing.height:
        raise ValueError(
            f"Tract components covering no 2020 block: {missing.head(10).to_dicts()}"
        )
    in_county = pl.col("county_fips") == pl.col("_component_county")
    covered = joined.filter(in_county).select(
        id_col, "county_fips", "block_geoid", "tract_geoid_2010", "population"
    )
    dropped = (
        joined.filter(~in_county)
        .group_by(id_col, code_col, "_component_county", "county_fips")
        .agg(pl.col("population").sum())
        .sort(id_col, code_col)
    )
    return covered, dropped


def _read_csd_polygons() -> tuple[pl.DataFrame, np.ndarray]:
    """Georgia's 2020 CCDs from the TIGER zip: attributes and polygons."""
    _meta, table = pyogrio.read_arrow(f"/vsizip/{CSD_ZIP}")
    geom_col = "wkb_geometry" if "wkb_geometry" in table.column_names else "geometry"
    geoms = shapely.from_wkb(table.column(geom_col).to_numpy(zero_copy_only=False))
    attrs = pl.from_arrow(table.drop_columns([geom_col]))
    missing = sorted(set(CSD_COLUMNS) - set(attrs.columns))
    if missing:
        raise ValueError(f"{CSD_ZIP.name}: missing columns {missing}")
    attrs = attrs.select(CSD_COLUMNS).with_columns(
        pl.col("ALAND", "AWATER").cast(pl.Int64, strict=True)
    )
    counties = set(_expected_counties())
    if (
        attrs.height != NUM_COUNTY_SUBDIVISIONS_2020
        or attrs["GEOID"].n_unique() != attrs.height
        or not (
            attrs["GEOID"] == attrs["STATEFP"] + attrs["COUNTYFP"] + attrs["COUSUBFP"]
        ).all()
        or attrs["GEOID"].str.len_chars().unique().to_list() != [10]
        or set(attrs["STATEFP"]) != {GEORGIA_STATE_FIPS}
        or set(attrs["CLASSFP"]) != {CSD_CLASS}
        or set(attrs["GEOID"].str.slice(0, 5)) != counties
    ):
        raise ValueError(
            f"{CSD_ZIP.name}: expected {NUM_COUNTY_SUBDIVISIONS_2020} Georgia "
            f"census county divisions covering the 159 counties, found "
            f"{attrs.height} rows, classes {sorted(set(attrs['CLASSFP']))}"
        )
    if (~shapely.is_valid(geoms)).any() or shapely.is_empty(geoms).any():
        raise ValueError(f"{CSD_ZIP.name}: invalid or empty polygons")
    return attrs, geoms


def read_block_county_subdivisions(manifest, atoms: pl.DataFrame) -> pl.DataFrame:
    """Every 2020 block's 2020 county subdivision (``block_geoid``, ``csd_geoid``).

    Each block goes to the census county division containing its TIGER
    interior point (2020 blocks nest within county subdivisions, and the
    interior point lies inside its block). Stops unless the blocks are the
    atoms' blocks, every block lands in exactly one CCD of its own county,
    each CCD's land and water area equal the sums of its blocks' (so the
    blocks tile it exactly), and each CCD's residents in ``atoms`` add up to
    its published 2020 P.L. 94-171 count. Peak memory about 0.4 GB.
    """
    csd, geoms = _read_csd_polygons()
    _meta, table = pyogrio.read_arrow(
        f"/vsizip/{BLOCK_TIGER_ZIP}", read_geometry=False, columns=BLOCK_TIGER_COLUMNS
    )
    blocks = pl.from_arrow(table).select(
        pl.col("GEOID20").alias("block_geoid"),
        pl.col("ALAND20").cast(pl.Int64, strict=True).alias("land"),
        pl.col("AWATER20").cast(pl.Int64, strict=True).alias("water"),
        pl.col("INTPTLON20").cast(pl.Float64, strict=True).alias("lon"),
        pl.col("INTPTLAT20").cast(pl.Float64, strict=True).alias("lat"),
    )
    del table
    if (
        blocks.height != NUM_BLOCKS_2020
        or blocks["block_geoid"].n_unique() != NUM_BLOCKS_2020
        or set(blocks["block_geoid"]) != set(atoms["block_geoid"])
    ):
        raise ValueError(
            f"{BLOCK_TIGER_ZIP.name}: {blocks.height:,} blocks, not the "
            f"{NUM_BLOCKS_2020:,} blocks of the population atoms"
        )
    points = shapely.points(blocks["lon"].to_numpy(), blocks["lat"].to_numpy())
    block_idx, csd_idx = shapely.STRtree(geoms).query(points, predicate="intersects")
    del points
    hits = np.bincount(block_idx, minlength=blocks.height)
    if (hits != 1).any():
        raise ValueError(
            f"Block interior points in no CCD: {int((hits == 0).sum())}, in "
            f"more than one: {int((hits > 1).sum())}"
        )
    order = np.argsort(block_idx)
    assigned = blocks.with_columns(
        pl.Series("csd_geoid", csd["GEOID"].to_numpy()[csd_idx[order]])
    )
    wrong_county = assigned.filter(
        pl.col("block_geoid").str.slice(0, 5) != pl.col("csd_geoid").str.slice(0, 5)
    )
    if wrong_county.height:
        raise ValueError(
            f"{wrong_county.height} blocks fall in another county's CCD: "
            f"{wrong_county.head(5).select('block_geoid', 'csd_geoid').to_dicts()}"
        )
    tiles = (
        assigned.group_by("csd_geoid")
        .agg(pl.col("land").sum(), pl.col("water").sum(), pl.len().alias("blocks"))
        .join(
            csd.select(pl.col("GEOID").alias("csd_geoid"), "ALAND", "AWATER"),
            on="csd_geoid",
            how="full",
            coalesce=True,
        )
    )
    untiled = tiles.filter(
        pl.col("blocks").is_null()
        | (pl.col("land") != pl.col("ALAND"))
        | (pl.col("water") != pl.col("AWATER"))
    )
    if untiled.height:
        raise ValueError(
            f"{untiled.height} CCDs' areas differ from their blocks': "
            f"{untiled.head(5).to_dicts()}"
        )
    rows = json.loads(CSD_POPULATION_FILE.read_text())
    if rows[0] != CSD_POPULATION_HEADER:
        raise ValueError(f"{CSD_POPULATION_FILE.name}: unexpected header {rows[0]}")
    published = pl.DataFrame(rows[1:], schema=CSD_POPULATION_HEADER, orient="row")
    published = published.select(
        (pl.col("state") + pl.col("county") + pl.col("county subdivision")).alias(
            "csd_geoid"
        ),
        pl.col("P1_001N").cast(pl.Int64, strict=True).alias("published"),
    )
    block_csd = assigned.select("block_geoid", "csd_geoid").sort("block_geoid")
    by_csd = (
        atoms.join(block_csd, on="block_geoid", how="inner")
        .group_by("csd_geoid")
        .agg(pl.col("population").sum())
        .join(published, on="csd_geoid", how="full", coalesce=True)
    )
    off = by_csd.filter(
        pl.col("population").is_null()
        | pl.col("published").is_null()
        | ((pl.col("population") - pl.col("published")).abs() > POPULATION_TOLERANCE)
    )
    if (
        published.height != NUM_COUNTY_SUBDIVISIONS_2020
        or published["published"].sum() != GEORGIA_POPULATION_2020
        or off.height
    ):
        raise ValueError(
            f"CCD populations differ from the published 2020 counts: "
            f"{off.head(5).to_dicts()} ({published.height} published rows)"
        )
    manifest.record_file(
        CSD_ZIP, 2020, "tiger_county_subdivisions", csd.height, CSD_COLUMNS
    )
    manifest.record_file(
        CSD_POPULATION_FILE,
        2020,
        "pl_94_171_county_subdivisions",
        published.height,
        CSD_POPULATION_HEADER,
    )
    manifest.record_file(
        BLOCK_TIGER_ZIP,
        2020,
        "tiger_block_interior_points",
        blocks.height,
        BLOCK_TIGER_COLUMNS,
    )
    manifest.add_note(
        "block_county_subdivisions",
        {
            "county_subdivisions": csd.height,
            "blocks": blocks.height,
            "rule": "2020 block -> the 2020 CCD containing its TIGER interior point",
            "checks": (
                "one CCD per block, in the block's county; CCD land and water "
                "area = sum of its blocks'; CCD 2020 residents = published "
                "P1_001N, all 586"
            ),
        },
    )
    return block_csd


def csd_component_atoms(
    components: pl.DataFrame,
    atoms: pl.DataFrame,
    block_csd: pl.DataFrame,
    *,
    id_col: str,
    code_col: str,
    county_col: str = "county_fips",
) -> pl.DataFrame:
    """The population atoms each county subdivision component covers.

    ``components``: one row per subdivision component with ``id_col``,
    ``code_col`` (the 10-digit subdivision GEOID: state, county, CCD) and
    ``county_col``. ``block_csd`` is :func:`read_block_county_subdivisions`;
    a subdivision's blocks count whole (every atom of each block). Returns
    ``covered`` shaped like :func:`tract_component_atoms`'s. Stops if a code
    is not a 2020 CCD, lies in another county than its component, or covers
    no atom, so every subdivision component is weighted.
    """
    if components.filter(pl.col(code_col).str.slice(0, 5) != pl.col(county_col)).height:
        raise ValueError("A subdivision code's county is not its component's county")
    unknown = components.filter(~pl.col(code_col).is_in(block_csd["csd_geoid"]))
    if unknown.height:
        raise ValueError(
            "Subdivision codes that are not 2020 county subdivisions: "
            f"{unknown.select(id_col, code_col).to_dicts()}"
        )
    joined = (
        components.select(
            id_col,
            pl.col(code_col).alias("csd_geoid"),
            pl.col(county_col).alias("_component_county"),
        )
        .join(block_csd, on="csd_geoid", how="inner")
        .join(atoms, on="block_geoid", how="inner")
    )
    if joined.filter(pl.col("county_fips") != pl.col("_component_county")).height:
        raise ValueError("A subdivision's blocks lie outside its county")
    reached = joined.select(id_col, "csd_geoid").unique()
    if reached.height != components.select(id_col, code_col).unique().height:
        raise ValueError("A subdivision component covers no 2020 block")
    return joined.select(
        id_col, "county_fips", "block_geoid", "tract_geoid_2010", "population"
    )


def union_population(
    active: pl.DataFrame,
    covered: pl.DataFrame,
    *,
    id_col: str,
    group_cols: list[str],
) -> pl.DataFrame:
    """Covered residents per group, each resident once.

    ``active``: one row per (``group_cols`` minus ``county_fips``, ``id_col``)
    in effect (e.g. ``year``, ``discipline``, id). ``covered``: the atoms
    each designation covers (``id_col``, ``county_fips``, ``block_geoid``,
    ``tract_geoid_2010``, ``population``). Returns ``group_cols`` +
    ``num_covered`` (Float64): the population of the union of the group's
    atoms, never a sum of designations' populations.
    """
    atom_key = ["block_geoid", "tract_geoid_2010"]
    return (
        active.join(covered, on=id_col, how="inner")
        .unique(subset=[*group_cols, *atom_key])
        .group_by(group_cols)
        .agg(pl.col("population").sum().alias("num_covered"))
        .sort(group_cols)
    )


# =============================================================================
# 5. Coverage status
# =============================================================================


def coverage_statuses(population_tier: str, *, facilities: bool = True) -> list[str]:
    """The status values, widest first; the topic names the population tier.

    ``facilities=False`` leaves out ``facilities_only``, for a program with
    no facility designations (MUA/P).
    """
    tiers = [TIER_WHOLE_GEOGRAPHIC, population_tier, TIER_PART]
    if facilities:
        tiers.append(TIER_FACILITIES)
    return [*tiers, TIER_NONE]


def coverage_status_expr(
    population_tier: str,
    *,
    whole_geographic: str = "has_whole_geographic",
    whole_population: str = "has_whole_population",
    part: str = "has_part",
    facility: str | None = "has_facility",
) -> pl.Expr:
    """The coverage status from boolean columns, widest designation first.

    ``whole_geographic``: a geographic designation of the whole county;
    ``whole_population``: a population-group designation of the whole
    county; ``part``: a geographic or population designation of some tracts
    or subdivisions; ``facility``: a facility designation (``None`` for a
    program with none, MUA/P: no ``facilities_only`` tier). A county with
    several gets the first that applies, in that order.
    """
    expr = (
        pl.when(pl.col(whole_geographic))
        .then(pl.lit(TIER_WHOLE_GEOGRAPHIC))
        .when(pl.col(whole_population))
        .then(pl.lit(population_tier))
        .when(pl.col(part))
        .then(pl.lit(TIER_PART))
    )
    if facility is not None:
        expr = expr.when(pl.col(facility)).then(pl.lit(TIER_FACILITIES))
    return expr.otherwise(pl.lit(TIER_NONE))


def fully_covered_by_parts(
    status_col: str, covered_col: str, population_col: str
) -> pl.Expr:
    """True where part-of-county designations cover every resident.

    Geographic tract (or subdivision) designations that name every resident
    of a county make it wholly designated though no single-county component
    says so; the topic then reports ``whole_county``, since "part of the
    county" would be false. (HPSA's one case, Hart County dental 2000-2006,
    came from stray components the HPSA transform drops; MUA has none.)
    """
    return (pl.col(status_col) == TIER_PART) & (
        pl.col(covered_col) == pl.col(population_col)
    )


# =============================================================================
# 6. Shared prose
# =============================================================================


def share_method_text(designation_noun: str) -> str:
    """How the key metric is calculated (both topics' limitations/descriptions)."""
    return (
        f"A county wholly in a geographic {designation_noun} counts as 1. Tract and "
        "county-subdivision designations are weighted by 2020 Census population: "
        "each resident of a covered 2020 census block counts once, however many "
        "designations name the block, and a resident is placed in the county of "
        "the 2020 block. HRSA's own designation population is never used: it is "
        "not split by county (a multi-county designation repeats it on each "
        "county)."
    )


def history_text(build_date: date, designation_noun: str) -> str:
    """How the years are rebuilt from dates."""
    return (
        f"Each year is rebuilt from HRSA's designation and withdrawal dates: the "
        f"{designation_noun}s in effect on December 31 (the latest year: on "
        f"{build_date:%B} {build_date.day}, {build_date.year}, the date HRSA built "
        "the file). A designation proposed for withdrawal is still designated. "
        "HRSA keeps withdrawn designations in its file but only each "
        "designation's current list of areas, so past years use today's lists; "
        "whether every old withdrawal is still in the file is not stated."
    )


def vintage_text() -> str:
    """How designations on 2010 census tracts are read."""
    return (
        "Some designations still list 2010 census tracts. A designation with any "
        "tract code that is a 2010 tract and not a 2020 tract is read entirely as "
        "2010 tracts, whose 2020 Census residents come from the Census Bureau's "
        "2010-to-2020 block relationship file (a 2020 block split between 2010 "
        "tracts is split by land area); the rest are read as 2020 tracts."
    )


def subdivision_text() -> str:
    """How county-subdivision designations are read."""
    return (
        "County-subdivision designations are read as 2020 census county "
        "divisions (Georgia's division codes are the same in 2010 and 2020), "
        "each 2020 census block counted in the division that contains it."
    )


def check_documented(found: dict, pinned: dict, what: str) -> None:
    """Stop the run when figures the prose quotes no longer hold."""
    stale = {k: (found.get(k), v) for k, v in pinned.items() if found.get(k) != v}
    if stale:
        raise ValueError(f"{what} changed (found, pinned): {stale}")
