"""Transform: school attendance zone x 2020 census tract crosswalk.

For every school zone of the ``school_attendance_zones`` geometry topic and
every grade it assigns, the 2020 census tracts it covers, with population and
land-area shares. It rolls tract data (the census topics' 2020
``tract_geoid``) up to zones, and lists a tract's zones at a grade.

Weights are 2020 P.L. 94-171 block populations on 2020 TIGER block polygons
(the reference block layer). The universe of a district at a grade is the
blocks whose interior point today's TIGER/Line outline (plus any extension
serving the grade) holds, and, where no standard district's outline holds it,
the blocks the 2020 Block Assignment File gives the district: an area
annexed since 2020 counts toward its current district, as a point lookup
answers, and every block counts toward one district. Grade by grade, every
zone row of the district serving the grade takes part, whatever its level (a
child in one grade attends one school), and each school's zone is the union
of its rows serving the grade (a school can have two, as in Savannah's
phase-in). Every block of the universe is then assigned like this:

- The district's substantive gap at the grade (its uncovered area, opened by
  ``GAP_OPENING_M`` so the slivers a source's line leaves along the TIGER
  outline drop out, in the parts where people live; net of a block's water)
  competes like a zone.
- A block that two or more of these (schools' zones or the gap) each cover by
  more than 1% of its area (measured in EPSG:5070 metres) is *straddling*. It
  is split between them by area, its people apportioned in whole persons by
  largest remainder, so counts stay integers and still add up to the block;
  the gap's part counts toward no zone.
- Otherwise the block goes whole to the school (or the gap) whose area holds
  its 2020 interior point.
- A block whose interior point lies outside the district's TIGER container
  (the 2020 block runs past the line) goes whole to the zone covering most of
  it, if one covers at least 1%. This is an *edge* block.
- Any other block counts toward no zone.

Rows are per school, grade and tract. A row with nobody in it covering less
than 0.1% of the tract's land (a zone line and a tract line metres apart) is
dropped. The manifest counts blocks by rule and the people in documented
same-grade overlaps between schools. A tract's totals are sums over all of
its blocks, so a tract is fully covered at a grade when its rows' populations
add up to its total: the contract's ``tract_population_shares_sum_to_one``
check.

The zones must have been validated after they were last written, and that
validation must have passed. Their sha256 and validation time are pinned in
the manifest.

Usage:
    uv run python -m \
        src.etl.education.school_zones.school_attendance_zone_tracts.transform
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import logging
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import polars as pl
import shapely

from src.etl.education.school_zones._vintages import (
    CENSUS_YEAR,
    ZONE_SCHOOL_YEAR,
    ZONE_YEAR,
)
from src.etl.education.school_zones.school_attendance_zones import _reference as ref
from src.etl.education.school_zones.school_attendance_zones._levels import (
    GRADES,
    LEVELS,
    grades_between,
    level_of_grade,
)
from src.etl.education.school_zones.school_attendance_zones.transform import (
    GOLD_DIR as ZONES_GOLD_DIR,
)
from src.etl.education.school_zones.school_attendance_zones.transform import (
    ZONES_FILE,
)
from src.utils.geo.crs import area_m2, to_equal_area
from src.utils.geo.geoparquet import read_geoparquet
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, export_to_parquet
from src.utils.validators import run_topic_validation

logger = logging.getLogger(__name__)

TOPIC = "school_attendance_zone_tracts"
BRONZE_DIR = Path("data/bronze/education/school_zones/school_attendance_zone_tracts")
GOLD_DIR = Path("data/gold/education/school_attendance_zone_tracts")
ZONES_PATH = ZONES_GOLD_DIR / f"year={ZONE_YEAR}" / ZONES_FILE
ZONES_VALIDATION = ZONES_GOLD_DIR / "_validation.json"

# A zone covering more than this share of a block's area makes it a candidate
# for a straddling split (two or more candidates split the block).
STRADDLE_MIN_SHARE = 0.01
# A district's uncovered area is opened by this radius (metres) before it
# competes with the zones for a block: strips narrower than twice it are the
# slivers a source's line leaves along the TIGER outline, not assignment gaps.
GAP_OPENING_M = 50.0
# ... and a part of it counts only where people live: its blocks' interior
# points hold at least this many 2020 residents per km² (a withheld new
# school's area does; marsh, a lake or a training range no source zones does
# not, and must not take people from the zoned blocks beside it).
GAP_MIN_DENSITY_PER_KM2 = 25.0
# A row with nobody in it covering less than this share of its tract's land is
# a zone line and a tract line a few metres apart, and is dropped.
SLIVER_TRACT_LAND_SHARE = 0.001

STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "zone_level",
    "grade_level",
    "tract_geoid",
    "num_population",
    "num_tract_population",
    "pct_of_tract_population",
    "pct_of_tract_area",
    "pct_of_zone_population",
    "is_largest_zone_for_tract",
    "detail_level",
]
METRIC_COLUMNS: list[str] = [
    "num_population",
    "num_tract_population",
    "pct_of_tract_population",
    "pct_of_tract_area",
    "pct_of_zone_population",
]
ZONE_KEY: list[str] = ["district_code", "school_code", "grade_level"]


class CrosswalkError(RuntimeError):
    """Raised when the zones are stale or the weights are inconsistent."""


# =============================================================================
# Inputs
# =============================================================================
def zones_provenance() -> dict:
    """The zones' sha256 and validation time; fails unless the zones were
    validated after they were written and the validation passed."""
    if not ZONES_PATH.exists() or not ZONES_VALIDATION.exists():
        raise CrosswalkError(
            "zones gold or its _validation.json is missing — run "
            "src.etl.education.school_zones.school_attendance_zones.transform"
        )
    report = json.loads(ZONES_VALIDATION.read_text())
    validated = dt.datetime.fromisoformat(report["timestamp"])
    written = dt.datetime.fromtimestamp(ZONES_PATH.stat().st_mtime, tz=dt.UTC)
    if not report.get("passed"):
        raise CrosswalkError("the zones' last validation failed")
    if validated < written:
        raise CrosswalkError(
            f"zones written {written.isoformat()} after their last validation "
            f"{validated.isoformat()} — re-run the zones transform"
        )
    return {
        "zones_file": ZONES_PATH.as_posix(),
        "zones_sha256": hashlib.sha256(ZONES_PATH.read_bytes()).hexdigest(),
        "zones_validated_at": report["timestamp"],
    }


# =============================================================================
# Block weights
# =============================================================================
def _coverage_matrices(
    zones: list, bgeoms: np.ndarray, bx: np.ndarray, by: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """``(share, inside)`` over (block, zone): the share of each block's area a
    zone covers (measured in EPSG:5070 metres), and whether it holds the
    block's interior point."""
    n, m = len(bgeoms), len(zones)
    share = np.zeros((n, m))
    inside = np.zeros((n, m), dtype=bool)
    tree = shapely.STRtree(bgeoms)
    for j, z in enumerate(zones):
        shapely.prepare(z)
        cand = tree.query(z, predicate="intersects")
        if not len(cand):
            continue
        inside[cand, j] = shapely.intersects_xy(z, bx[cand], by[cand])
        share[cand, j] = inside[cand, j]
        # Blocks the zone's edge crosses get their covered share measured.
        edge = cand[shapely.intersects(z.boundary, bgeoms[cand])]
        if len(edge):
            block_area = area_m2(bgeoms[edge])
            inter = area_m2(shapely.intersection(bgeoms[edge], z))
            with np.errstate(invalid="ignore", divide="ignore"):
                share[edge, j] = np.where(
                    block_area > 0,
                    np.clip(inter / block_area, 0.0, 1.0),
                    inside[edge, j],
                )
    return share, inside


def _grade_weights(
    share: np.ndarray,
    inside: np.ndarray,
    outside_district: np.ndarray,
    gap_share: np.ndarray | None = None,
    gap_inside: np.ndarray | None = None,
) -> tuple[np.ndarray, dict[str, int]]:
    """Per-(block, school) weights for one grade's schools, and block counts by
    how each block was assigned.

    ``gap_share`` / ``gap_inside`` describe the district's substantive gap at
    this grade (uncovered land, not reconstruction slivers: see
    :func:`substantive_gap`). The gap takes part in the straddling test as if
    it were a zone, so a block that a zone and a gap each cover by more than
    1% is split between them by area, and a block whose interior point lies
    in the gap goes to the gap, whichever side its point falls on. The gap's
    part counts toward no zone.

    ``outside_district`` marks blocks whose interior point lies outside the
    district's TIGER container: only those may go to the zone covering most
    of them (the edge rule). Any other block whose point is in no zone is a
    gap."""
    n, m = share.shape
    if gap_share is None:
        gap_share = np.zeros(n)
        gap_inside = np.zeros(n, dtype=bool)
    share_g = np.column_stack([share, gap_share])
    inside_g = np.column_stack([inside, gap_inside])
    weights = np.zeros((n, m + 1))
    cand = share_g > STRADDLE_MIN_SHARE
    straddle = cand.sum(axis=1) >= 2
    if straddle.any():
        s = np.where(cand[straddle], share_g[straddle], 0.0)
        weights[straddle] = s / s.sum(axis=1, keepdims=True)
    rest = ~straddle
    has_point = rest & inside_g.any(axis=1)
    # Two schools both holding the point (a documented same-grade overlap)
    # and not straddling: the one covering more of the block wins.
    pick = np.argmax(np.where(inside_g, share_g + 1.0, 0.0), axis=1)
    weights[has_point, pick[has_point]] = 1.0
    edge = rest & ~has_point & outside_district & cand[:, :m].any(axis=1)
    pick_edge = np.argmax(share, axis=1)
    weights[edge, pick_edge[edge]] = 1.0
    in_gap = weights[:, m] > 0
    stats = {
        "straddling": int((straddle & ~in_gap).sum()),
        "straddling_gap": int((straddle & in_gap).sum()),
        "interior_point": int((has_point & ~in_gap).sum()),
        "gap_point": int((has_point & in_gap).sum()),
        "edge": int(edge.sum()),
        "gap": int((rest & ~has_point & ~edge).sum()),
        "overlap_point": int((inside.sum(axis=1) >= 2).sum()),
    }
    return weights, stats


def _apportion(weights: np.ndarray, pop: np.ndarray) -> np.ndarray:
    """Whole persons per (block, zone): ``pop * weights`` rounded by largest
    remainder so each block's row sums to its covered population."""
    exact = weights * pop[:, None]
    base = np.floor(exact)
    covered = weights.sum(axis=1) > 0
    short = np.where(covered, pop - base.sum(axis=1), 0).astype(int)
    if short.any():
        order = np.argsort(-(exact - base), axis=1, kind="stable")
        for i in np.flatnonzero(short > 0):
            base[i, order[i, : short[i]]] += 1
    return base.astype(np.int64)


@lru_cache(maxsize=1)
def block_owners() -> np.ndarray:
    """Per block of the reference layer, the standard district whose TIGER
    unified outline holds its 2020 interior point (None where none does: a
    Department of Defense district, water past the state line)."""
    bdf, _ = ref.blocks()
    x, y = bdf["intpt_lon"].to_numpy(), bdf["intpt_lat"].to_numpy()
    owners = np.full(len(x), None, dtype=object)
    for code, rec in ref.district_outlines().items():
        geom = rec["unified"]
        xmin, ymin, xmax, ymax = geom.bounds
        near = np.flatnonzero((x >= xmin) & (x <= xmax) & (y >= ymin) & (y <= ymax))
        hit = near[shapely.contains_xy(geom, x[near], y[near])]
        owners[hit] = code
    return owners


def block_universe(district: str, level: str, grade: str) -> np.ndarray:
    """Blocks a district's zones are weighed over at ``grade``.

    The 2020 Block Assignment File's blocks for the district (and its
    extension at this grade), except those whose interior point today's TIGER
    outline gives another standard district, plus the blocks whose point lies
    in the district's own TIGER outline though the file gives them another
    district. An area whose district line moved after 2020 (Atlanta's Emory
    annexation from DeKalb) thus counts toward the district whose zones cover
    it, as a point lookup there answers, and every block still counts toward
    one district only (the unified outlines do not overlap)."""
    owners = block_owners()
    baf = ref.district_block_mask(district, level, grade)
    elsewhere = (owners != None) & (owners != district)  # noqa: E711
    return (baf & ~elsewhere) | (owners == district)


def substantive_gap(container, zones_union, bx, by, pop):
    """The part of a district a grade's zones leave uncovered where people
    live (a withheld new school's area, a placement area, a closed school's
    former zone), in EPSG:5070 metres: the container less the zones, opened
    by ``GAP_OPENING_M`` so the slivers a source's line leaves along the
    TIGER outline and between parcels (reconstruction noise, not assignment
    gaps) drop out, keeping the parts whose blocks' interior points (``bx``,
    ``by`` with ``pop``) hold at least ``GAP_MIN_DENSITY_PER_KM2``."""
    gap = shapely.difference(container, zones_union)
    if gap.is_empty:
        return None
    gap = to_equal_area(np.array([gap], dtype=object))[0]
    gap = shapely.buffer(shapely.buffer(gap, -GAP_OPENING_M), GAP_OPENING_M)
    parts = [g for g in shapely.get_parts(gap) if not g.is_empty]
    if not parts:
        return None
    pts = to_equal_area(shapely.points(bx, by))
    tree = shapely.STRtree(pts)
    kept = []
    for part in parts:
        hit = tree.query(part, predicate="contains")
        people = float(pop[hit].sum()) if len(hit) else 0.0
        if people >= GAP_MIN_DENSITY_PER_KM2 * part.area / 1e6:
            kept.append(part)
    return shapely.union_all(kept) if kept else None


def _gap_columns(
    gap, sub_geoms: np.ndarray, bx: np.ndarray, by: np.ndarray, water: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """``(share, inside)`` of the substantive gap over the blocks. A block's
    water is taken to be the part the zones leave out (zone sources often
    stop at the shoreline), so the gap's share is net of the block's water
    fraction."""
    n = len(sub_geoms)
    share, inside = np.zeros(n), np.zeros(n, dtype=bool)
    if gap is None:
        return share, inside
    proj = to_equal_area(sub_geoms)
    shapely.prepare(gap)
    cand = shapely.STRtree(proj).query(gap, predicate="intersects")
    if not len(cand):
        return share, inside
    pts = to_equal_area(shapely.points(bx[cand], by[cand]))
    inside[cand] = shapely.contains(gap, pts)
    block_area = shapely.area(proj[cand])
    inter = shapely.area(shapely.intersection(proj[cand], gap))
    with np.errstate(invalid="ignore", divide="ignore"):
        raw = np.where(block_area > 0, np.clip(inter / block_area, 0.0, 1.0), 0.0)
    share[cand] = np.clip(raw - water[cand], 0.0, 1.0)
    # A point in the gap on water only (net share 0) is not the gap's.
    inside[cand] &= share[cand] > 0
    return share, inside


def district_rows(
    zdf: pl.DataFrame,
    zgeoms: np.ndarray,
    bdf: pl.DataFrame,
    bgeoms: np.ndarray,
    stats: dict[str, int],
    overlaps: dict[str, int],
    extra: dict[str, np.ndarray] | None = None,
    unit_col: str = "tract_geoid",
) -> list[dict]:
    """Crosswalk rows (before unit totals) for one district's zones.

    Rows are per zone, grade and ``unit_col`` (``bdf``'s column the blocks
    are grouped by: ``tract_geoid`` here, ``block_group_geoid`` for the
    ``school_attendance_zone_block_groups`` crosswalk). ``extra`` maps a name
    to a per-block integer count aligned with ``bdf`` (2020 households);
    each row then also carries that count in the zone part of the unit,
    apportioned exactly like persons (whole units by largest remainder).
    The tract crosswalk passes neither, so its rows are unchanged.

    Grade by grade, every zone row serving the grade takes part, whatever its
    level: a child in one grade attends one school, so a district whose
    grade 6 is taught in K-6 schools in one area and 6-8 schools in another
    (Savannah's Bloomingdale) splits each block once. A school's zone at a
    grade is the union of its rows serving it (Savannah's phase-in keeps
    rising 7th and 8th graders in West Chatham's old area as a separate
    7-8 zone), so a school's own overlapping polygons never split a block
    between themselves; its ``zone_level`` at the grade is that of those rows
    (the lower, where a school draws one grade at two levels).
    """
    district = zdf["district_code"][0]
    bx_all = bdf["intpt_lon"].to_numpy()
    by_all = bdf["intpt_lat"].to_numpy()
    pop_all = bdf["population"].to_numpy().astype(np.int64)
    land_all = bdf["land_area_m2"].to_numpy().astype(float)
    water_all = bdf["water_area_m2"].to_numpy().astype(float)
    with np.errstate(invalid="ignore", divide="ignore"):
        water_frac_all = np.where(
            land_all + water_all > 0, water_all / (land_all + water_all), 0.0
        )
    tracts_all = bdf[unit_col].to_numpy()
    schools = zdf["school_code"].to_list()
    levels = zdf["zone_level"].to_list()
    bands = [
        set(grades_between(lo, hi))
        for lo, hi in zdf.select("grade_low", "grade_high").iter_rows()
    ]
    # Grades with the same zone rows and the same container share one
    # computation (normally one per level's band).
    by_key: dict[tuple, list[str]] = defaultdict(list)
    for g in sorted({g for b in bands for g in b}, key=GRADES.index):
        level = level_of_grade(g) or "elementary"
        members = tuple(j for j, b in enumerate(bands) if g in b)
        ext = tuple(e["tiger_geoid"] for e in ref._extensions(district, level, g))
        by_key[(members, ext)].append(g)
    rows: list[dict] = []
    for (members, _), grades in by_key.items():
        g0 = grades[0]
        level0 = level_of_grade(g0) or "elementary"
        idx = np.flatnonzero(block_universe(district, level0, g0))
        sub_geoms = bgeoms[idx]
        bx, by = bx_all[idx], by_all[idx]
        pop, land = pop_all[idx], land_all[idx]
        container = ref.container(district, level0, g0)
        shapely.prepare(container)
        outside_district = ~shapely.intersects_xy(container, bx, by)
        by_school: dict[str, list[int]] = defaultdict(list)
        for j in members:
            by_school[schools[j]].append(j)
        names = sorted(by_school)
        geoms = [shapely.union_all(zgeoms[by_school[n]]) for n in names]
        share, inside = _coverage_matrices(geoms, sub_geoms, bx, by)
        gap = substantive_gap(container, shapely.union_all(geoms), bx, by, pop)
        gap_share, gap_inside = _gap_columns(
            gap, sub_geoms, bx, by, water_frac_all[idx]
        )
        w, s = _grade_weights(share, inside, outside_district, gap_share, gap_inside)
        for k, v in s.items():
            stats[k] += v * len(grades)
        multi = inside.sum(axis=1) >= 2
        if pop[multi].sum() > 0:
            overlaps[f"{district}|{grades[0]}-{grades[-1]}"] = int(pop[multi].sum())
        persons = _apportion(w, pop)[:, : len(names)]
        extra_units = {
            k: _apportion(w, v[idx].astype(np.int64))[:, : len(names)]
            for k, v in (extra or {}).items()
        }
        w = w[:, : len(names)]
        order = np.argsort(tracts_all[idx], kind="stable")
        for c, school in enumerate(names):
            hit = order[w[order, c] > 0]
            if not len(hit):
                continue
            tract = tracts_all[idx][hit]
            # Sequential sums over blocks in a fixed order: the output is
            # byte-reproducible (a parallel float sum is not).
            starts = np.flatnonzero(np.r_[True, tract[1:] != tract[:-1]])
            n_tract = np.add.reduceat(persons[hit, c], starts)
            land_tract = np.add.reduceat(land[hit] * w[hit, c], starts)
            extra_tract = {
                k: np.add.reduceat(v[hit, c], starts) for k, v in extra_units.items()
            }
            level = min((levels[j] for j in by_school[school]), key=LEVELS.index)
            for g in grades:
                for i, (t, n, area) in enumerate(
                    zip(tract[starts], n_tract, land_tract, strict=True)
                ):
                    row = {
                        "district_code": district,
                        "school_code": school,
                        "zone_level": level,
                        "grade_level": g,
                        unit_col: t,
                        "num_population": int(n),
                        "land_m2": float(area),
                    }
                    for k, sums in extra_tract.items():
                        row[k] = int(sums[i])
                    rows.append(row)
    stats["zone_rows"] += zdf.height
    return rows


# =============================================================================
# Assembly
# =============================================================================
def tract_totals(bdf: pl.DataFrame, unit_col: str = "tract_geoid") -> pl.DataFrame:
    """Population and land area per tract (or ``unit_col`` unit), summed over
    all of its blocks."""
    return (
        bdf.select(unit_col, "population", "land_area_m2")
        .sort(unit_col, maintain_order=True)
        .group_by(unit_col, maintain_order=True)
        .agg(
            pl.col("population").sum().cast(pl.Int64).alias("num_tract_population"),
            pl.col("land_area_m2").sum().cast(pl.Float64).alias("tract_land_m2"),
        )
    )


def largest_flags(df: pl.DataFrame, unit_col: str = "tract_geoid") -> pl.Series:
    """True where the zone holds the most of the tract's people at the row's
    grade (then land, then district and school code)."""
    ranked = (
        df.with_row_index("_row")
        .sort(
            ["num_population", "land_m2", "district_code", "school_code"],
            descending=[True, True, False, False],
        )
        .with_columns(
            (
                pl.col("_row").first().over([unit_col, "grade_level"]) == pl.col("_row")
            ).alias("_top")
        )
        .sort("_row")
    )
    return ranked["_top"].rename("is_largest_zone_for_tract")


def build(
    zones: pl.DataFrame,
    zgeoms: np.ndarray,
    extra: dict[str, np.ndarray] | None = None,
    unit_col: str = "tract_geoid",
) -> tuple[pl.DataFrame, dict, dict]:
    """The crosswalk rows, grouped by ``unit_col``: ``tract_geoid`` (this
    topic) or ``block_group_geoid`` (the block-group crosswalk; the tract-named
    total and share columns then hold the block group's). With ``extra``
    (per-block integer counts aligned with the block layer, see
    :func:`district_rows`) each row also carries their zone-part counts, and
    ``stats`` the amounts in dropped sliver rows."""
    bdf, bgeoms = ref.blocks()
    if unit_col == "block_group_geoid":
        bdf = bdf.with_columns(
            pl.col("block_geoid").str.slice(0, 12).alias("block_group_geoid")
        )
    elif unit_col != "tract_geoid":
        raise CrosswalkError(f"unknown unit column {unit_col!r}")
    stats: dict[str, int] = defaultdict(int)
    overlaps: dict[str, int] = {}
    rows: list[dict] = []
    groups = zones.with_row_index("_i").group_by(["district_code"], maintain_order=True)
    for (district,), g in groups:
        sub = g.drop("_i")
        rows += district_rows(
            sub,
            zgeoms[g["_i"].to_numpy()],
            bdf,
            bgeoms,
            stats,
            overlaps,
            extra,
            unit_col,
        )
        logger.info(f"{district}: {sub.height} zone rows")
    df = pl.DataFrame(rows).join(tract_totals(bdf, unit_col), on=unit_col, how="left")
    # A zone line and a tract line a few metres apart leave rows with nobody
    # in them: dropped below 0.1% of the tract's land.
    sliver = (pl.col("num_population") == 0) & (
        pl.col("land_m2") < SLIVER_TRACT_LAND_SHARE * pl.col("tract_land_m2")
    )
    stats["sliver_rows_dropped"] = int(df.select(sliver.sum()).item())
    for k in extra or {}:
        stats[f"sliver_dropped_{k}"] = int(df.filter(sliver)[k].sum())
    df = df.filter(~sliver)
    zone_pop = pl.col("num_population").sum().over(ZONE_KEY)
    df = df.with_columns(
        pl.lit(ZONE_YEAR, dtype=pl.Int32).alias("year"),
        pl.when(pl.col("num_tract_population") > 0)
        .then(pl.col("num_population") / pl.col("num_tract_population"))
        .alias("pct_of_tract_population"),
        pl.when(pl.col("tract_land_m2") > 0)
        .then((pl.col("land_m2") / pl.col("tract_land_m2")).clip(0.0, 1.0))
        .alias("pct_of_tract_area"),
        pl.when(zone_pop > 0)
        .then(pl.col("num_population") / zone_pop)
        .alias("pct_of_zone_population"),
        pl.lit("school").alias("detail_level"),
    )
    df = df.with_columns(largest_flags(df, unit_col))
    columns = [unit_col if c == "tract_geoid" else c for c in STANDARD_COLUMNS]
    return df.select(columns + list(extra or {})), dict(stats), overlaps


# =============================================================================
# Contract
# =============================================================================
QUALITY_CHECKS: list[dict] = [
    {
        "name": "tract_population_shares_sum_to_one",
        "description": (
            f"Check 9: where a tract's zones cover all of its {CENSUS_YEAR} population "
            "at a grade (its rows' num_population add up to "
            "num_tract_population), pct_of_tract_population adds to 1 "
            "(tolerance 1e-6), counted per (tract, grade_level)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT tract_geoid, grade_level, "
            "SUM(num_population) AS pop, MAX(num_tract_population) AS total, "
            "SUM(pct_of_tract_population) AS share FROM {object} "
            "GROUP BY tract_geoid, grade_level) "
            "WHERE total > 0 AND pop = total AND ABS(share - 1) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_population_never_exceeded",
        "description": (
            "No (tract, grade_level) assigns more people than the tract has: "
            "each block's people go to at most one zone per grade, across "
            "levels and districts."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT tract_geoid, grade_level FROM {object} "
            "GROUP BY tract_geoid, grade_level "
            "HAVING SUM(num_population) > MAX(num_tract_population))"
        ),
        "mustBe": 0,
    },
    {
        "name": "zone_population_shares_sum_to_one",
        "description": (
            "Check 9: pct_of_zone_population adds to 1 over each populated "
            "zone's tracts at a grade (tolerance 1e-6)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT district_code, school_code, grade_level, "
            "SUM(pct_of_zone_population) AS s, SUM(num_population) AS p "
            "FROM {object} GROUP BY district_code, school_code, grade_level) "
            "WHERE p > 0 AND ABS(s - 1) > 1e-6"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_share_identity",
        "description": (
            "pct_of_tract_population is num_population / num_tract_population "
            "wherever the tract has people, and NULL where it has none."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE (num_tract_population > 0 AND "
            "(pct_of_tract_population IS NULL OR ABS(pct_of_tract_population - "
            "num_population::DOUBLE / num_tract_population) > 1e-9)) OR "
            "(num_tract_population = 0 AND pct_of_tract_population IS NOT NULL) "
            "OR num_tract_population IS NULL OR num_population IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "zone_share_identity",
        "description": (
            "pct_of_zone_population is num_population over the zone's total at "
            "the row's grade (its rows summed) wherever the zone has people, "
            "and NULL where it has none."
        ),
        "dimension": "accuracy",
        "query": (
            "WITH z AS (SELECT district_code, school_code, grade_level, "
            "SUM(num_population) AS zp FROM {object} GROUP BY district_code, "
            "school_code, grade_level) SELECT COUNT(*) FROM {object} o "
            "JOIN z USING (district_code, school_code, grade_level) "
            "WHERE (z.zp > 0 AND (o.pct_of_zone_population IS NULL OR "
            "ABS(o.pct_of_zone_population - o.num_population::DOUBLE / z.zp) "
            "> 1e-9)) OR (z.zp = 0 AND o.pct_of_zone_population IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_largest_zone_per_tract_grade",
        "description": (
            "Exactly one row per (tract, grade_level) has "
            "is_largest_zone_for_tract true."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT tract_geoid, grade_level, "
            "SUM(CASE WHEN is_largest_zone_for_tract THEN 1 ELSE 0 END) AS n "
            "FROM {object} GROUP BY tract_geoid, grade_level) WHERE n <> 1"
        ),
        "mustBe": 0,
    },
]

_GRADE_REASON = (
    f"Every grade's rows assign the same {CENSUS_YEAR} residents again (a tract's "
    "people are counted once per grade), so a count summed across "
    "grade_level counts them up to 13 times. Pin one grade."
)
_TRACT_TOTAL_REASON = (
    f"num_tract_population is the tract's whole {CENSUS_YEAR} population, repeated on "
    "each zone's row for the tract, so summed across schools or districts it "
    "counts the tract again for every zone that touches it."
)

USAGE = (
    "Pin one grade_level: each row holds for that grade only, and a tract's "
    "zones at one grade split its people without overlap (across levels and "
    "districts). zone_level follows from the grade (k-05 elementary, 06-08 "
    "middle, 09-12 high in most districts; some districts differ), so to list "
    "a tract's middle-school zones pin a middle grade such as 07 rather than "
    "zone_level alone. To roll a tract count up to a zone at that grade, "
    "multiply each tract's count by pct_of_tract_population and add over the "
    "zone's rows; to roll up a tract rate, weight it by "
    "pct_of_zone_population. Never add num_tract_population across rows."
)

LIMITATIONS = (
    "A zone is a school's default assignment area, not its enrollment: "
    "students living in it can attend elsewhere by transfer or at charter, "
    "magnet and other choice schools, so these shares describe residents. "
    "Covers the districts whose zones were collected: a tract in a district "
    "without zones at a grade, or in a gap, has no rows there or rows whose "
    "population shares add to less than 1. Gaps include areas the zones "
    "topic leaves unassigned on purpose: new schools not yet in the schools "
    "dimension (their zones are withheld), placement areas whose students "
    "are placed among several schools, and closed schools' former areas "
    "that no published map reassigns; see the zones topic's coverage table. "
    "Some zones are known to predate an adopted boundary change "
    "(currency_status stale_known_changes on the zones topic) and carry that "
    f"error here. Weights are the {CENSUS_YEAR} census: the share of a tract in each "
    f"zone is frozen at April {CENSUS_YEAR}, so it misses growth since then, which is "
    "largest where new schools and rezonings are. A block that a zone line or "
    "a gap's edge crosses is split by area, assuming its people are spread "
    "evenly over its land. A block counts toward the district whose current "
    f"TIGER/Line outline holds its {CENSUS_YEAR} interior point (the {CENSUS_YEAR} "
    "Block Assignment File where no outline does), as a point lookup answers. "
    "Rows are school rows: every row has a district, school and tract."
)


def emit_contract() -> Path:
    grades = list(GRADES)
    return write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="School Attendance Zone Tracts",
        summary=(
            f"Which {CENSUS_YEAR} census tracts each Georgia school attendance zone "
            "covers at each grade, with population and land-area shares."
        ),
        description=(
            "A crosswalk between Georgia public school attendance zones (the "
            "school_attendance_zones geometry topic: the area whose residents "
            f"a school serves for a run of grades) and {CENSUS_YEAR} census tracts. "
            "One row per school, grade and tract its zone covers at that grade. "
            f"Population weights are {CENSUS_YEAR} Census P.L. 94-171 block "
            f"populations: each {CENSUS_YEAR} block counts toward the zone holding its "
            "interior point; a block that a zone line crosses (two or more schools' "
            "zones, or a zone and an unzoned gap, each covering over 1% of it) is "
            "split by area, in whole persons; a block whose interior point lies just "
            "outside today's district line goes to the zone covering most of "
            "it; any other block outside every zone is a gap. Use "
            "pct_of_tract_population to answer 'which zones cover this tract "
            "at this grade, and how much of it', and pct_of_zone_population "
            "to roll tract data (the census topics) up to a zone. year is the "
            f"school year the zones are in effect for ({ZONE_YEAR} = "
            f"{ZONE_SCHOOL_YEAR}); the population is the {CENSUS_YEAR} census. Zones "
            "are not official enrollment determinations; each zone's source, method, "
            "vintage and accuracy are on the zones topic."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": ZONE_YEAR,
                "description": (
                    "School year the zones are in effect for, as its ending "
                    f"calendar year ({ZONE_YEAR} = {ZONE_SCHOOL_YEAR}). The weights "
                    f"are {CENSUS_YEAR} census counts."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "nullable": False,
                "example": "667",
                "description": "GOSA district code (FK to the districts dimension).",
            },
            {
                "name": "school_code",
                "type": "string",
                "nullable": False,
                "example": "0177",
                "description": (
                    "4-digit GOSA school code (composite FK to the schools "
                    "dimension with district_code): the zone's school."
                ),
            },
            {
                "name": "zone_level",
                "type": "string",
                "nullable": False,
                "enum": list(LEVELS),
                "exclude_from_grain": True,
                "example": "elementary",
                "description": (
                    "The level of the school's zone at this grade on the zones "
                    "topic: elementary, middle or high. It follows from the "
                    "grade and the school (a 6-8 middle school's grade 6, a "
                    "K-6 school's grade 6 at elementary), so pin grade_level "
                    "first."
                ),
                "short_description": "Elementary, middle or high zone.",
            },
            {
                "name": "grade_level",
                "type": "string",
                "nullable": False,
                "enum": grades,
                "example": "k",
                "description": (
                    "The grade the row's shares hold for (k, 01-12; pre-K is "
                    "not zoned). A school's zone usually covers the same "
                    "tracts at every grade it assigns; it differs where the "
                    "zone differs by grade (a phased-in rezoning) or a "
                    "neighbour exists at only some grades."
                ),
                "short_description": "Grade (k, 01-12).",
            },
            {
                "name": "tract_geoid",
                "type": "string",
                "nullable": False,
                "example": "13121001100",
                "description": (
                    f"11-digit {CENSUS_YEAR} census tract GEOID (FK to the tracts "
                    "dimension), as used by the census topics."
                ),
            },
            {
                "name": "num_population",
                "type": "int64",
                "unit": "count",
                "metric_component": "numerator",
                "example": 1840,
                "description": (
                    f"{CENSUS_YEAR} census population of the tract living in the zone: "
                    "whole blocks by interior point, plus the zone's "
                    "area-weighted part of blocks a zone line crosses (in whole "
                    "persons)."
                ),
            },
            {
                "name": "num_tract_population",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 4312,
                "description": (
                    f"The tract's {CENSUS_YEAR} census population (all of its blocks), "
                    "repeated on each of its rows: never add it across rows."
                ),
            },
            {
                "name": "pct_of_tract_population",
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.4267,
                "null_meaning": f"The tract had no {CENSUS_YEAR} census population.",
                "description": (
                    f"Share of the tract's {CENSUS_YEAR} population living in this "
                    "zone at this grade (num_population / num_tract_population). "
                    "Across a tract's zones at one grade it adds to 1 when "
                    "the tract is fully zoned."
                ),
                "short_description": (
                    f"Share of the tract's {CENSUS_YEAR} population living in this "
                    "zone."
                ),
            },
            {
                "name": "pct_of_tract_area",
                "type": "float64",
                "unit": "proportion",
                "example": 0.3811,
                "null_meaning": "The tract has no land area (water only).",
                "description": (
                    f"Share of the tract's {CENSUS_YEAR} land area in this zone, from "
                    "the same block weights as the population."
                ),
            },
            {
                "name": "pct_of_zone_population",
                "type": "float64",
                "unit": "proportion",
                "example": 0.2104,
                "null_meaning": f"The zone had no {CENSUS_YEAR} census population.",
                "description": (
                    f"Share of the zone's {CENSUS_YEAR} population at this grade "
                    "living in this tract (adds to 1 over the zone's tracts at the "
                    "grade). Multiply a tract count by pct_of_tract_population, "
                    "or weight tract rates by this share, to roll tract data "
                    "up to the zone."
                ),
            },
            {
                "name": "is_largest_zone_for_tract",
                "type": "boolean",
                "exclude_from_grain": True,
                "example": True,
                "description": (
                    f"True for the zone holding the most of the tract's {CENSUS_YEAR} "
                    "population at this grade (ties go to more land area, "
                    "then the lower district and school code): exactly one "
                    "row per tract and grade."
                ),
            },
        ],
        source=(
            "School attendance zones (this platform's school_attendance_zones "
            "topic, built from district and vendor sources); U.S. Census "
            f"Bureau {CENSUS_YEAR} Census P.L. 94-171 block populations, TIGER/Line "
            f"{CENSUS_YEAR} blocks and tracts, and TIGER/Line school district outlines."
        ),
        source_url="https://www.census.gov/programs-surveys/decennial-census/about/rdo/summary-files.html",
        update_frequency="as zones change",
        year_range=(ZONE_YEAR, ZONE_YEAR),
        # Nothing is suppressed: a NULL share means a zero denominator (a tract
        # or zone with no 2020 population, a water-only tract).
        suppressed_to_null=False,
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        dependent_filters=[
            {
                "primary": "grade_level",
                "dependent": "zone_level",
                "note": (
                    "zone_level follows from grade_level: a level's rows exist "
                    "only at that level's grades (middle at 06-08 in most "
                    "districts), so pin a grade of the level wanted."
                ),
            }
        ],
        year_meaning=(
            f"Year {ZONE_YEAR} is the {ZONE_SCHOOL_YEAR} school year these attendance "
            "zones are in effect for, not when the people were counted: the "
            f"populations and shares come from the {CENSUS_YEAR} Census and its "
            f"{CENSUS_YEAR} blocks."
        ),
        non_additive=[
            {"column": "grade_level", "reason": _GRADE_REASON},
            {
                "column": "school_code",
                "reason": _TRACT_TOTAL_REASON,
                "metrics": ["num_tract_population"],
            },
            {
                "column": "district_code",
                "reason": _TRACT_TOTAL_REASON,
                "metrics": ["num_tract_population"],
            },
        ],
        search_aliases={
            "en": [
                "census tract crosswalk",
                "census data by zone",
                "neighborhoods in zone",
                "zone population share",
                "zone tract overlap",
                "census geography",
                "catchment census",
                "roll up census data",
            ],
            "es": [
                "tractos censales",
                "censo por zona",
                "barrios de la zona",
                "población de la zona",
                "correspondencia censal",
                "datos del censo",
                "geografía censal",
                "zonas y tractos",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    provenance = zones_provenance()
    zones, zgeoms = read_geoparquet(ZONES_PATH)
    df, stats, overlaps = build(zones, zgeoms)
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    manifest.record_gold_from_dataframe(df)
    manifest.compute_metric_stats(df, METRIC_COLUMNS)
    manifest.add_note("zones", provenance)
    manifest.add_note(
        "block_assignment_grade_counts",
        {
            **stats,
            "note": (
                "Blocks x grades: how each district's blocks were assigned, "
                "counted once per grade; straddling_gap and gap_point are "
                "blocks split with, or given whole to, a substantive gap; "
                "sliver_rows_dropped counts rows."
            ),
        },
    )
    manifest.add_note(
        "same_grade_school_overlaps",
        {
            "population_by_district_level_grades": overlaps,
            "note": (
                f"{CENSUS_YEAR} population in blocks whose interior point two schools' "
                "zones both hold at one grade (documented zone overlaps, "
                "school_attendance_zones sources.yaml overlap_exceptions): "
                "such a block is split between the schools by area."
            ),
        },
    )
    export_to_parquet(df, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)
    logger.info(f"Emitted contract {emit_contract()}")
    logger.info(f"{df.height} rows; block assignment {stats}")
    run_topic_validation(GOLD_DIR)


if __name__ == "__main__":
    main()
