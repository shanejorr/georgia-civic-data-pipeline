"""Shared roll-up of ACS figures to school attendance zones.

The school-zone topics that put ACS estimates in zones through the
``school_attendance_zone_block_groups`` crosswalk (``school_zone_income``,
``school_zone_population``) share this code, so both apply the same rules:

- **Inputs**: the crosswalk is read only if its last validation passed after
  it was written (``load_crosswalk``; sha256 and validation time for the
  manifest). ``ACS_GEOGRAPHIES`` are the Census API clauses each topic's
  ``download.py`` pulls (block groups, school districts, counties) and
  ``ACS_KEYS`` the gold-side key each forms.
- **Grade weighting**: a row is a school's zone at one level, so a block
  group's weight in it is the mean of its crosswalk share over the level's
  grades the school serves, a grade where the zone misses the block group
  counting 0 (``zone_weights``); ``grade_variation`` flags zones whose block
  groups or 2020 population differ between grades.
- **Weighted sums and margins** in a fixed order (``group_starts``,
  ``weighted_sum``; ``weighted_var``: root sum of squares of the weighted
  margins with the Census zero-cell rule).
- **Whole districts and counties** (Shane, 2026-10-04): ``classify_zones``
  decides which zones take their district's or county's published figures
  instead of a block-group roll-up (``estimate_source``). A zone is its
  whole school district when, at every grade the school serves at the level,
  it is the district's only zone, no extension beyond the district's unified
  outline serves the grade, and it holds at least ``WHOLE_AREA_MIN_SHARE``
  of the 2020 population the crosswalk weighs the district over at the grade
  (``district_universe``); its whole county when, at every grade, at least
  that share of the county's 2020 population is in the zone and of the
  zone's in the county. District figures are preferred where both apply.
- **Level overcount** (2026-10-08): ``level_overcount`` gives, per district
  and zone level, the share of the level's zones' summed 2020 people (or
  households) counted more than once, from the topic's own zone shares:
  schools that split a level's grades hold the same homes. Both topics
  publish it on every zone row (population ``pct_level_overcounted``,
  income ``pct_level_households_overcounted``), with ``overcount_note``
  for the manifest and ``overcount_check`` for the contract.

Each topic's ``transform.py`` keeps its own statistics (income's brackets,
medians and means; population's age brackets, land area and density), and
its docstring records the topic's decisions.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import numpy as np
import polars as pl

from src.etl.census import _api
from src.etl.education.school_zones._vintages import CENSUS_YEAR
from src.etl.education.school_zones.school_attendance_zone_tracts import (
    transform as xw,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    GRADES,
    level_of_grade,
)

CROSSWALK_DIR = Path("data/gold/education/school_attendance_zone_block_groups")
CROSSWALK_VALIDATION = CROSSWALK_DIR / "_validation.json"
BLOCK_GROUPS_DIM = Path("data/gold/_dimensions/block_groups.parquet")

# A row of a zone topic: a school's zone at one level.
ZONE_KEY = ["district_code", "school_code", "zone_level"]
# A zone is its whole district (county) when it holds at least this share of
# the district's (county's) 2020 population at every grade it serves.
WHOLE_AREA_MIN_SHARE = 0.99
# estimate_source values, in order of preference.
SOURCES = ("school_district", "county", "block_groups")
# A district's zones at one level (the group a level overcount is for).
LEVEL_KEY = ["district_code", "zone_level"]
# A level's overcount share is rounded to this many decimals: a level that
# does not overcount computes to float noise under 1e-15, which rounds to 0;
# the smallest real overcount on 2026-10-08 is 0.0455 (Henry's elementary
# zones, by population).
OVERCOUNT_DECIMALS = 4

# Bronze level name -> Census API geography (for, in).
ACS_GEOGRAPHIES: dict[str, tuple[str, tuple[str, ...]]] = {
    "block_groups": ("block group:*", ("state:13", "county:*", "tract:*")),
    "districts": _api.LEVEL_GEOGRAPHY["districts"],
    "counties": _api.LEVEL_GEOGRAPHY["counties"],
}
# Per ACS level: the API geography columns and the gold-side key they form.
ACS_KEYS: dict[str, tuple[list[str], str]] = {
    "block_groups": (["state", "county", "tract", "block group"], "block_group_geoid"),
    "districts": (["state", "school district (unified)"], "district_census_id"),
    "counties": (["state", "county"], "county_fips"),
}


class ZoneRollupError(RuntimeError):
    """Raised when the crosswalk is stale or a zone cannot be classified."""


# =============================================================================
# Inputs
# =============================================================================
def crosswalk_provenance() -> tuple[Path, dict]:
    """The crosswalk's one year's parquet, its sha256 and validation time;
    fails unless its last validation passed after it was last written."""
    files = sorted(CROSSWALK_DIR.glob("year=*/schools.parquet"))
    if len(files) != 1 or not CROSSWALK_VALIDATION.exists():
        raise ZoneRollupError(
            f"expected one crosswalk year and its _validation.json under "
            f"{CROSSWALK_DIR} - run src.etl.education.school_zones."
            "school_attendance_zone_block_groups.transform"
        )
    path = files[0]
    report = json.loads(CROSSWALK_VALIDATION.read_text())
    validated = dt.datetime.fromisoformat(report["timestamp"])
    written = dt.datetime.fromtimestamp(path.stat().st_mtime, tz=dt.UTC)
    if not report.get("passed"):
        raise ZoneRollupError("the crosswalk's last validation failed")
    if validated < written:
        raise ZoneRollupError(
            f"crosswalk written {written.isoformat()} after its last validation "
            f"{validated.isoformat()} - re-run its transform"
        )
    return path, {
        "crosswalk_file": path.as_posix(),
        "crosswalk_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "crosswalk_validated_at": report["timestamp"],
    }


def load_crosswalk() -> tuple[pl.DataFrame, int, dict]:
    """The validated crosswalk, its single year and its provenance."""
    path, provenance = crosswalk_provenance()
    crosswalk = pl.read_parquet(path)
    years = crosswalk["year"].unique().to_list()
    if len(years) != 1:
        raise ZoneRollupError(f"crosswalk holds years {years}, expected one")
    unknown = set(crosswalk["grade_level"].unique()) - set(GRADES)
    if unknown:
        raise ZoneRollupError(f"crosswalk grades outside the vocabulary: {unknown}")
    return crosswalk, int(years[0]), provenance


# =============================================================================
# Grade weighting
# =============================================================================
def grade_variation(crosswalk: pl.DataFrame) -> pl.DataFrame:
    """Per school zone: grades the school serves at the level, and whether
    the zone's (block group, population) set differs between them."""
    return (
        crosswalk.sort("block_group_geoid")
        .group_by([*ZONE_KEY, "grade_level"], maintain_order=True)
        .agg(
            pl.concat_str(
                "block_group_geoid",
                pl.col("num_population").cast(pl.Utf8),
                separator=":",
            )
            .str.join(",")
            .alias("_set")
        )
        .group_by(ZONE_KEY)
        .agg(
            pl.len().alias("_n"),
            (pl.col("_set").n_unique() > 1).alias("zone_differs_by_grade"),
        )
    )


def zone_weights(shares: pl.DataFrame, variation: pl.DataFrame) -> pl.DataFrame:
    """Per school zone and block group, the share averaged over the level's
    grades the school serves (a grade where the zone misses the block group
    counts 0), with the zone's ``zone_differs_by_grade``."""
    return (
        shares.group_by([*ZONE_KEY, "block_group_geoid"])
        .agg(pl.col("share").sort().sum().alias("_share_sum"))
        .join(variation, on=ZONE_KEY)
        .with_columns((pl.col("_share_sum") / pl.col("_n")).alias("weight"))
        .select(*ZONE_KEY, "block_group_geoid", "weight", "zone_differs_by_grade")
    )


# =============================================================================
# Weighted sums and margins
# =============================================================================
def group_starts(keys: pl.DataFrame) -> np.ndarray:
    """Row offsets where each run of equal keys starts (keys pre-sorted)."""
    change = np.zeros(keys.height, dtype=bool)
    change[0] = True
    for col in keys.columns:
        values = keys[col].to_numpy()
        change[1:] |= values[1:] != values[:-1]
    return np.flatnonzero(change)


def weighted_sum(values: np.ndarray, w: np.ndarray, starts: np.ndarray) -> np.ndarray:
    return np.add.reduceat(np.nan_to_num(values) * w, starts)


def weighted_var(
    est: np.ndarray, moe: np.ndarray, w: np.ndarray, starts: np.ndarray
) -> np.ndarray:
    """Variance (MOE^2 units) of a weighted sum over each group's block groups:
    sum of (w x MOE)^2 over nonzero estimates plus, Census zero-cell rule,
    only the largest (w x MOE)^2 among the zero estimates. Rows with zero
    weight do not take part."""
    sq = (w * np.nan_to_num(moe)) ** 2
    part = w > 0
    nonzero = np.add.reduceat(np.where(part & (est != 0), sq, 0.0), starts)
    zero = np.maximum.reduceat(np.where(part & (est == 0), sq, 0.0), starts)
    return nonzero + zero


# =============================================================================
# Level overcount
# =============================================================================
def level_overcount(
    crosswalk: pl.DataFrame, shares: pl.DataFrame, size: str, name: str
) -> pl.DataFrame:
    """Per (district_code, zone_level): the share of the level's zones'
    summed 2020 ``size`` (the crosswalk's per-block-group count the topic's
    ``shares`` are shares of: ``num_block_group_population``,
    ``num_block_group_households``) that the sum counts more than once, as
    column ``name``.

    From the roll-up's own weights: in each block group, the level's zones
    together hold ``c`` (their grade-averaged shares, ``zone_weights``)
    while the homes they cover are ``u``, the largest share the level's
    zones hold at any one grade (at a grade they partition the block group).
    ``max(c - u, 0)`` of the block group's ``size`` is counted more than
    once: a K-2 primary and a 3-5 elementary drawing the same homes hold
    them twice, while a home in one school's zone for some grades and
    another's for the rest (a phased rezoning) is held once, in parts. The
    share is the overcount over ``c`` summed over block groups, weighted by
    their ``size``, so a sum over the level's zones double-counts exactly
    where it is above 0; a level with one zone is 0. Exact when the level's
    zones cover the same blocks at every grade; otherwise ``u`` is a lower
    bound and the share errs high. A level-wide share, not a per-zone one:
    the weights say how much a level's zones overcount together, not which
    zone's homes inside a shared block group are the doubled ones. Rounded
    to ``OVERCOUNT_DECIMALS``."""
    weights = zone_weights(shares, grade_variation(crosswalk))
    keys = [*LEVEL_KEY, "block_group_geoid"]
    held = weights.group_by(keys).agg(pl.col("weight").sort().sum().alias("_c"))
    covered = (
        shares.group_by([*LEVEL_KEY, "grade_level", "block_group_geoid"])
        .agg(pl.col("share").sort().sum().alias("_u"))
        .group_by(keys)
        .agg(pl.col("_u").max())
    )
    sizes = crosswalk.select("block_group_geoid", pl.col(size).alias("_p")).unique()
    if sizes["block_group_geoid"].is_duplicated().any():
        raise ZoneRollupError(f"crosswalk {size} differs within a block group")
    per_bg = (
        held.join(covered, on=keys)
        .join(sizes, on="block_group_geoid")
        .with_columns(
            (pl.col("_c") * pl.col("_p")).alias("_summed"),
            ((pl.col("_c") - pl.col("_u")).clip(lower_bound=0.0) * pl.col("_p")).alias(
                "_over"
            ),
        )
        .sort(keys)
    )
    return (
        per_bg.group_by(LEVEL_KEY, maintain_order=True)
        .agg(pl.col("_over").sum(), pl.col("_summed").sum())
        .select(
            *LEVEL_KEY,
            pl.when(pl.col("_summed") > 0)
            .then(pl.col("_over") / pl.col("_summed"))
            .otherwise(0.0)
            .round(OVERCOUNT_DECIMALS)
            .alias(name),
        )
    )


def overcount_note(
    overcount: pl.DataFrame, zones: pl.DataFrame, name: str, what: str
) -> dict:
    """Manifest: how many district levels (with two or more zones) overcount
    ``name`` (``level_overcount``; ``what`` is its count in words, as
    "population"), and the largest. ``zones`` holds one row per school zone
    (``ZONE_KEY``)."""
    counts = zones.group_by(LEVEL_KEY).agg(pl.len().alias("zones"))
    levels = overcount.join(counts, on=LEVEL_KEY)
    multi = levels.filter(pl.col("zones") >= 2)
    over = multi.filter(pl.col(name) > 0).sort(name, *LEVEL_KEY, descending=True)
    return {
        "levels_with_two_or_more_zones": multi.height,
        "overcounting": over.height,
        "overcounting_by_level": dict(
            over.group_by("zone_level").len().sort("zone_level").iter_rows()
        ),
        "single_zone_levels_overcounting": levels.filter(
            (pl.col("zones") == 1) & (pl.col(name) > 0)
        ).height,
        "smallest_overcount": float(over[name].min()) if over.height else None,
        "largest": [
            {"level": f"{d}/{lv}", "share": v}
            for d, lv, v in over.select(*LEVEL_KEY, name).head(10).iter_rows()
        ],
        "note": (
            f"{name} per district level: the share of its zones' summed "
            f"{CENSUS_YEAR} {what} counted more than once (split-grade schools' "
            "zones holding the same homes)."
        ),
    }


def overcount_check(name: str, rows: str) -> dict:
    """The contract quality check: ``name`` is one value per district and
    zone_level (on every one of its ``rows``, "zone row"), and 0 where the
    level has one zone."""
    return {
        "name": "overcount_is_the_levels",
        "description": (
            f"{name} is one value per district and zone_level (every {rows} of "
            "the level carries it), and 0 where the level has one zone."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, district_code, zone_level FROM "
            "{object} GROUP BY year, district_code, zone_level HAVING "
            f"COUNT(DISTINCT {name}) > 1 OR "
            f"(COUNT(DISTINCT school_code) = 1 AND MAX({name}) > 0))"
        ),
        "mustBe": 0,
    }


# =============================================================================
# Whole-district and whole-county zones
# =============================================================================
def zone_grade_population(crosswalk: pl.DataFrame) -> pl.DataFrame:
    """Per school zone and grade: the zone's 2020 population, and the number
    of schools with a zone in the district at that grade."""
    return (
        crosswalk.group_by([*ZONE_KEY, "grade_level"])
        .agg(pl.col("num_population").sum().alias("zone_pop"))
        .with_columns(
            pl.col("school_code")
            .n_unique()
            .over("district_code", "grade_level")
            .alias("schools_at_grade")
        )
    )


def district_universe(pairs: pl.DataFrame) -> pl.DataFrame:
    """Per (district_code, grade_level) in ``pairs``: the 2020 population of
    the blocks the crosswalk weighs the district's zones over at the grade
    (``block_universe``), and whether an extension beyond the district's
    unified outline serves the grade."""
    bdf, _ = xw.ref.blocks()
    pop = bdf["population"].to_numpy().astype(np.int64)
    rows = []
    for district, grade in pairs.sort("district_code", "grade_level").iter_rows():
        level = level_of_grade(grade) or "elementary"
        rows.append(
            (
                district,
                grade,
                int(pop[xw.block_universe(district, level, grade)].sum()),
                bool(xw.ref._extensions(district, level, grade)),
            )
        )
    return pl.DataFrame(
        rows,
        schema={
            "district_code": pl.Utf8,
            "grade_level": pl.Utf8,
            "universe_pop": pl.Int64,
            "extension": pl.Boolean,
        },
        orient="row",
    )


def classify_zones(
    crosswalk: pl.DataFrame,
    universe: pl.DataFrame,
    county_pop: pl.DataFrame,
    districts_published: set[str],
) -> tuple[pl.DataFrame, dict]:
    """Per school zone: ``estimate_source`` and ``area_key`` (the
    district_code or county FIPS whose published figures it takes; NULL for
    block_groups), and a summary for the manifest.

    ``universe`` holds ``universe_pop`` and ``extension`` per (district,
    grade) for at least every grade where one school's zone is the
    district's only one; ``county_pop`` the 2020 population per
    ``county_fips``."""
    per_grade = zone_grade_population(crosswalk)
    sole = per_grade.filter(pl.col("schools_at_grade") == 1).join(
        universe, on=["district_code", "grade_level"], how="left"
    )
    if sole["universe_pop"].null_count():
        raise ZoneRollupError("district universe missing for a sole-zone grade")
    over = sole.filter(pl.col("zone_pop") > pl.col("universe_pop"))
    if over.height:
        raise ZoneRollupError(
            f"zones holding more people than their district's universe (stale "
            f"reference layers?): {over.head(3).rows()}"
        )
    sole = sole.with_columns(
        (pl.col("zone_pop") / pl.col("universe_pop")).alias("district_share"),
        (
            ~pl.col("extension")
            & (pl.col("zone_pop") >= WHOLE_AREA_MIN_SHARE * pl.col("universe_pop"))
        ).alias("_whole"),
    )
    grades = per_grade.group_by(ZONE_KEY).agg(pl.len().alias("_grades"))
    whole_district = (
        sole.group_by(ZONE_KEY)
        .agg(
            pl.len().alias("_sole"),
            pl.col("_whole").all().alias("_all_whole"),
            pl.col("district_share").min().alias("district_share"),
            pl.col("extension").any().alias("extension"),
        )
        .join(grades, on=ZONE_KEY)
        .with_columns(
            (
                (pl.col("_sole") == pl.col("_grades"))
                & pl.col("_all_whole")
                & pl.col("district_code").is_in(sorted(districts_published))
            ).alias("whole_district")
        )
    )

    by_county = (
        crosswalk.group_by(
            *ZONE_KEY,
            "grade_level",
            pl.col("block_group_geoid").str.slice(0, 5).alias("county_fips"),
        )
        .agg(pl.col("num_population").sum().alias("_in_county"))
        .join(
            per_grade.select(*ZONE_KEY, "grade_level", "zone_pop"),
            on=[*ZONE_KEY, "grade_level"],
        )
        .join(county_pop, on="county_fips")
        .with_columns(
            (
                (pl.col("_in_county") >= WHOLE_AREA_MIN_SHARE * pl.col("county_pop"))
                & (pl.col("_in_county") >= WHOLE_AREA_MIN_SHARE * pl.col("zone_pop"))
            ).alias("_whole")
        )
        .filter("_whole")
        .group_by(*ZONE_KEY, "county_fips")
        .agg(pl.len().alias("_n"))
        .join(grades, on=ZONE_KEY)
        .filter(pl.col("_n") == pl.col("_grades"))
        .select(*ZONE_KEY, "county_fips")
    )
    if by_county.select(ZONE_KEY).is_duplicated().any():
        raise ZoneRollupError("a zone is the whole of two counties")

    out = (
        grades.select(ZONE_KEY)
        .join(
            whole_district.select(*ZONE_KEY, "whole_district"), on=ZONE_KEY, how="left"
        )
        .join(by_county, on=ZONE_KEY, how="left")
        .with_columns(
            pl.when(pl.col("whole_district"))
            .then(pl.lit("school_district"))
            .when(pl.col("county_fips").is_not_null())
            .then(pl.lit("county"))
            .otherwise(pl.lit("block_groups"))
            .alias("estimate_source")
        )
        .with_columns(
            pl.when(pl.col("estimate_source") == "school_district")
            .then(pl.col("district_code"))
            .when(pl.col("estimate_source") == "county")
            .then(pl.col("county_fips"))
            .alias("area_key")
        )
        .select(*ZONE_KEY, "estimate_source", "area_key")
        .sort(ZONE_KEY)
    )
    chosen = whole_district.filter("whole_district")
    near = whole_district.filter(
        ~pl.col("whole_district") & (pl.col("_sole") == pl.col("_grades"))
    ).sort(ZONE_KEY)
    summary = {
        "zones_by_source": dict(
            out.group_by("estimate_source").len().sort("estimate_source").iter_rows()
        ),
        "whole_district_min_population_share": (
            round(float(chosen["district_share"].min()), 4) if chosen.height else None
        ),
        "sole_zones_not_whole_district": [
            {
                "zone": "/".join(r[c] for c in ZONE_KEY),
                "extension": r["extension"],
                "district_share": round(r["district_share"], 4),
            }
            for r in near.iter_rows(named=True)
        ],
        "county_zones": [
            "/".join(r)
            for r in out.filter(pl.col("estimate_source") == "county")
            .select(*ZONE_KEY, "area_key")
            .iter_rows()
        ],
        "note": (
            "A zone is its whole district when it is the district's only zone "
            "at every grade it serves, no extension beyond the unified outline "
            "serves those grades, and it holds at least "
            f"{WHOLE_AREA_MIN_SHARE:.0%} of the district's {CENSUS_YEAR} population at "
            "each (district_share: the smallest share over its grades). "
            "sole_zones_not_whole_district lists the district's only zones that "
            "fail the other tests; county_zones the zones that take county "
            "figures (zone/county FIPS)."
        ),
    }
    return out, summary
