"""Transform: household income in each school attendance zone (all households).

One row per school zone (school x zone_level) with the zone's estimated
households, median household income (key metric) and mean household income,
each with a 90% margin of error, for all households. The zones are the
``school_attendance_zones`` geometry topic; the income is the ACS 5-year
estimates of the release ``_vintages.ACS_END_YEAR`` names, in its last
year's dollars. A zone that is its whole school district
takes the Census's own figures for that district; one that is its whole
county (and not a whole district) takes the county's; every other zone is
rolled up from **block groups** through the official
``school_attendance_zone_block_groups`` crosswalk (``estimate_source``).

Why whole districts and counties use their own figures (Shane, 2026-10-04):
the Census tabulates them from the households living there, so they need no
interpolation or placement of block groups, and the published median comes
from the full income distribution rather than 16 brackets. A zone is its
**whole school district** when, at every grade the school serves at the
level, (a) it is the district's only zone in the crosswalk, (b) no extension
beyond the district's unified outline serves the grade (Chattahoochee's Fort
Benning high-school area, which the ACS district does not include), and (c)
it holds at least ``WHOLE_AREA_MIN_SHARE`` of the 2020 population the
crosswalk weighs the district over at the grade (``block_universe``: blocks
in the district's TIGER outline). (c) catches a district whose other zones
were not collected; the slack covers digitizing slivers along the outline
(2026-10-04: the largest is Dalton, 0.61%, a sliver of its outline that
none of its zone sets covers). A zone is its
**whole county** when, at every grade, at least ``WHOLE_AREA_MIN_SHARE`` of
the county's 2020 population is in the zone and of the zone's in the county.
District figures are preferred where both apply (a county district without a
city district is both).

Why block groups, all households only (Shane, 2026-10-03, after the
tracts-vs-block-groups comparison): income varies inside tracts (18.5% of
block groups differ from their tract's median by more than their own margin,
where about 10% would by chance), and block groups nest exactly in tracts
(households and every bracket add up to the tract figures), so a zone that
splits a tract gets the income of its own block groups; margins stay about
the same. The Census publishes no race-of-householder brackets or medians at
block-group level, and the topic serves no demographic breakdown.

Method (whole districts and counties)
-------------------------------------
- Households, median and their margins are the published B19001 ``_001`` and
  B19013 figures; the mean is aggregate income (B19025) over households,
  margin by the Census ratio formula. A missing or top/bottom-coded published
  median, or a withheld aggregate, hard-fails (none on 2026-10-04). The ACS
  districts are the school district boundaries of the release's last year.
- The block-group roll-up is still computed for these zones and compared
  with the published figures (manifest ``whole_area_check``): an outside
  check on the method, and hard-fails on a gross gap.

Method (block groups)
---------------------
- **Zone weights.** The crosswalk gives, per school, grade and 2020 block
  group, ``pct_of_block_group_households``: the share of the block group's
  2020 households (P.L. 94-171 occupied housing units, block by block) in the
  zone at that grade. A block group's ACS households and income are placed in
  the zone in that share. A block group with no 2020 households has no
  household share; its population share stands in (``weight_basis`` in the
  manifest; the transform hard-fails if ACS households would sit in a block
  group with neither). A row here is a school's zone at one level, so its
  weight per block group is the mean of the share over the level's grades
  the school serves (a grade where the zone misses the block group counts
  0); where the zone differs between grades, ``zone_differs_by_grade`` is
  true.
- **Households** (B19001 ``_001``): weighted sum over the zone's block groups.
- **Median** (key metric): linear interpolation in the zone's distribution
  (the weighted sum of its block groups' 16 B19001 brackets), the Census's
  method for a median derived from a distribution. A median in the
  open-ended top bracket is top-coded 200001 ("$200,000 or more"); one in the
  lowest bracket interpolates from $0. Checked on the block groups themselves
  against the published B19013 median (manifest ``bg_median_check``).
- **Median margin**: the Census confidence-interval method for a median from
  a distribution, the 50th percentile's standard error built from the
  bracket margins (each zone bracket's margin the root sum of squares of its
  block groups' weighted margins, Census zero-cell rule across block groups
  and across brackets; proportion formula, switching to the addition form
  when its radicand is under ``RADICAND_FLOOR`` of the addition form's, so a
  near-zero radicand cannot produce a near-zero margin). Interval ends
  interpolated at 50% -/+ that error; margin = 1.645 x half the width; NULL
  where the upper end falls in the open-ended top bracket. Compared with the
  published block-group margins in ``bg_median_moe_check``.
- **Mean** = aggregate household income (B19025) / households over the
  zone's block groups with a published aggregate; published only where block
  groups whose aggregate the Census withheld hold at most 1%
  (``MEAN_MAX_WITHHELD_SHARE``) of the zone's households, else NULL. Margin:
  Census ratio formula (conservative: it omits the positive covariance of
  aggregate and households).
- **Reliability floor**: median and mean are published only where the zone
  holds at least ``MIN_HOUSEHOLDS`` (50) estimated households (every zone
  does on 2026-10-04).
- **Too uncertain to serve** (Shane, 2026-10-04): a median or mean whose 90%
  margin exceeds the estimate itself is withheld with its margin (NULL),
  whatever the source; manifest ``withheld_uncertain``. On 2026-10-04 one
  median (Atlanta's Obama Academy, 18,779 +/- 51,455, built mostly from block
  groups the Census publishes no median for) and no mean. Considered and
  rejected: a reliability flag column, and tract figures for these zones
  (smaller stated margins, but by importing the income of households outside
  the zone).

Decisions
---------
- **One measure family (§2a)**: household income of the zone's households:
  median (key), mean (same-event variant), households (base).
- **year** is the zones' school year (its ending calendar year), as on the
  crosswalk; the ACS release is ``_vintages.ACS_END_YEAR``'s (``ACS_SPAN``),
  in that year's dollars.
- **Grain** (year, district_code, school_code, zone_level), built one row
  per key; the dedup call is a documented no-op behind the collision guard.
- **Inputs are pinned**: the crosswalk must have passed its last validation
  after it was written (sha256 and validation time in the manifest). Bronze
  identities asserted: brackets add to households in every file; every
  crosswalk block group is in the bronze; every standard district maps to
  one ACS district. The district outlines and 2020 blocks are the reference
  layers the crosswalk was built from; a zone holding more people than its
  district's universe hard-fails (stale layers).
- **Shared code**: the crosswalk gate, grade weighting, weighted sums and
  margins, and the whole-district/county classification live in
  ``school_zones/_zone_rollup.py``, shared with ``school_zone_population``
  (moved there unchanged, 2026-10-08).
- **Overcount** (2026-10-08, contract 1.1.0, pending re-approval):
  households summed over a level's zones double-count where schools split
  the level's grades, so each row carries
  ``pct_level_households_overcounted``, its district level's share of
  summed 2020 households counted more than once (``household_overcount``,
  ``_zone_rollup.level_overcount``: the population topic's
  ``pct_level_overcounted`` by the household weights this roll-up uses),
  and the contract's school_code ``non_additive`` names it
  (``overlap_share``; it was ``conditional``, a possibility no row showed):
  consumers state the overlap only where it is above 0. Households, not
  population: the share describes ``SUM(num_households)``, the one figure
  here that adds, and its weights are the ones placing those households.
  One value per district level, the same on a whole-district or county
  zone's row, since the crosswalk, not the figures served, says which
  homes the level's zones hold.
- **Casts are strict**: the bronze is all-numeric with JSON null and the
  annotation sentinels as its only missingness.
- **Determinism**: zone sums run in numpy in a fixed order.

Usage:
    uv run python -m src.etl.education.school_zones.school_zone_income.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import polars as pl

from src.etl.census.acs import _acs
from src.etl.education.school_zones._vintages import (
    ACS_END_YEAR,
    ACS_SPAN,
    CENSUS_YEAR,
    POPULATION_COLUMN,
    acs_span,
    school_year,
)
from src.etl.education.school_zones._zone_rollup import (
    ACS_KEYS,
    BLOCK_GROUPS_DIM,
    LEVEL_KEY,
    SOURCES,
    ZONE_KEY,
    ZoneRollupError,
    classify_zones,
    district_universe,
    grade_variation,
    group_starts,
    level_overcount,
    load_crosswalk,
    overcount_check,
    overcount_note,
    weighted_sum,
    weighted_var,
    zone_grade_population,
    zone_weights,
)
from src.etl.education.school_zones.school_attendance_zones._levels import LEVELS
from src.etl.education.school_zones.school_zone_income.download import (
    BRACKETS,
    BRONZE_FILES,
    VARIABLES,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    EDUCATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

TOPIC = "school_zone_income"
BRONZE_DIR = Path("data/bronze/education/school_zones/school_zone_income")
GOLD_DIR = Path("data/gold/education/school_zone_income")

ERA = f"acs5_{acs_span(ACS_END_YEAR, sep='_')}"
Z90 = _acs.Z_90
# A median in the open-ended top bracket ($200,000 or more) cannot be
# interpolated: served as this jam value (the census topics serve 250001).
TOP_CODE = 200_001
# The mean is served only where block groups whose aggregate the Census
# withheld hold at most this share of the zone's estimated households.
MEAN_MAX_WITHHELD_SHARE = 0.01
# Income figures are published only for zones with at least this many
# estimated households.
MIN_HOUSEHOLDS = 50
# The median margin's proportion-form radicand is used only while it is at
# least this share of the addition form's.
RADICAND_FLOOR = 0.25
# Published B19013 medians outside this open interval are coded (2499 =
# "$2,500 or less", 250001 = "$250,000 or more"), not values.
PUBLISHED_MEDIAN_CODES = (2_499, 250_001)
# The level overcount column (``_zone_rollup.level_overcount``, by 2020
# households).
OVERCOUNT_COLUMN = "pct_level_households_overcounted"

N_BRACKETS = len(BRACKETS)
BRACKET_LO = np.array([lo for lo, _ in BRACKETS], dtype=float)
BRACKET_HI = np.array([np.nan if hi is None else hi for _, hi in BRACKETS])
BRACKET_COLS = [f"b{i:02d}" for i in range(1, N_BRACKETS + 1)]

STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "zone_level",
    "num_households",
    "num_households_moe",
    "median_household_income",
    "median_household_income_moe",
    "mean_household_income",
    "mean_household_income_moe",
    "pct_level_households_overcounted",
    "estimate_source",
    "zone_differs_by_grade",
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "zone_level": pl.Utf8,
    "num_households": pl.Int64,
    "num_households_moe": pl.Int64,
    "median_household_income": pl.Int64,
    "median_household_income_moe": pl.Int64,
    "mean_household_income": pl.Int64,
    "mean_household_income_moe": pl.Int64,
    "pct_level_households_overcounted": pl.Float64,
    "estimate_source": pl.Utf8,
    "zone_differs_by_grade": pl.Boolean,
    "detail_level": pl.Utf8,
}
METRIC_COLUMNS: list[str] = [
    "num_households",
    "num_households_moe",
    "median_household_income",
    "median_household_income_moe",
    "mean_household_income",
    "mean_household_income_moe",
    "pct_level_households_overcounted",
]
NATURAL_KEYS: list[str] = ["year", *ZONE_KEY]


class ZoneIncomeError(ZoneRollupError):
    """Raised when a bronze identity or a method check fails (the shared
    crosswalk gate and classification raise ``ZoneRollupError``)."""


# =============================================================================
# Inputs
# =============================================================================
def read_acs(level: str, year: int, manifest: TransformManifest) -> pl.DataFrame:
    """One ACS bronze file (``level`` = block_groups, districts or counties):
    households, the 16 brackets, the aggregate, the published median, and
    each one's margin (``_moe``), Float64, one row per geography keyed by
    ``ACS_KEYS[level]`` (block group GEOID, 5-digit Census school district
    code, county FIPS). Sentinels -> NULL (masked)."""
    path = BRONZE_DIR / BRONZE_FILES[level]
    geo, key = ACS_KEYS[level]
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    _acs.require_columns(df, ["NAME", *geo, *VARIABLES], path.name)
    manifest.record_file(path, year, ERA, df.height, df.columns)
    # Bronze rows are geographies, gold rows zones: no row-count ledger (as
    # in the crosswalks); main() notes it.
    names = {"households": "B19001_001", "aggregate": "B19025_001"}
    names |= {b: f"B19001_{i + 2:03d}" for i, b in enumerate(BRACKET_COLS)}
    names["published_median"] = "B19013_001"
    key_parts = geo[1:] if level == "districts" else geo
    cols = [pl.concat_str(key_parts).alias(key)]
    for name, var in names.items():
        cols.append(pl.col(f"{var}E").cast(pl.Float64, strict=True).alias(name))
        cols.append(
            pl.col(f"{var}M").cast(pl.Float64, strict=True).alias(f"{name}_moe")
        )
    out = df.select(cols)
    out = _acs.null_sentinels(out, [c for c in out.columns if c != key], manifest, year)
    bad = out.filter(
        pl.any_horizontal(pl.col(["households", *BRACKET_COLS]).is_null())
        | (pl.sum_horizontal(BRACKET_COLS) != pl.col("households"))
    )
    if bad.height or out[key].is_duplicated().any():
        raise ZoneIncomeError(
            f"{path.name}: {bad.height} rows whose brackets are missing or do not "
            f"add to households (or duplicate keys): {bad.head(3).rows()}"
        )
    return out


def read_block_groups(year: int, manifest: TransformManifest) -> pl.DataFrame:
    """The ACS block-group file (see ``read_acs``)."""
    return read_acs("block_groups", year, manifest)


def read_districts(year: int, manifest: TransformManifest) -> pl.DataFrame:
    """The ACS school-district file keyed by ``district_code``: the standard
    districts only (Fort Stewart's DoDEA district and the "Remainder of
    Georgia" balance have none); every standard district must be there."""
    acs = read_acs("districts", year, manifest)
    sdu = _acs.load_standard_district_map()
    out = acs.join(sdu, on="district_census_id", how="inner")
    missing = sdu.join(acs, on="district_census_id", how="anti")
    if missing.height:
        raise ZoneIncomeError(
            f"standard districts not in the ACS file: {missing.rows()}"
        )
    manifest.add_note(
        "acs_districts",
        {
            "standard_districts": out.height,
            "not_standard": sorted(
                acs.join(sdu, on="district_census_id", how="anti")[
                    "district_census_id"
                ].to_list()
            ),
            "note": (
                "ACS school districts kept (mapped to district_code through the "
                "districts dimension's standard districts) and those without a "
                "standard district (00003 Fort Stewart DoDEA, 99999 Remainder "
                "of Georgia), which no zone uses."
            ),
        },
    )
    return out.drop("district_census_id")


# =============================================================================
# Median interpolation
# =============================================================================
def _cumulative(counts: np.ndarray) -> np.ndarray:
    """Cumulative share of households through each bracket (rows with
    households only). Divided by the cumulative sum's own last value, so the
    last occupied bracket and every empty bracket after it are exactly 1: a
    separately reduced total can differ in the last bit (0.9999999999999999),
    which would send the p = 1 end of a median interval into an empty
    open-ended top bracket and NULL a computable margin."""
    running = np.cumsum(counts, axis=1)
    return running / running[:, -1:]


def interpolate(cum: np.ndarray, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """``(value, bracket)`` at cumulative share ``p`` per row, by linear
    interpolation in the first bracket whose cumulative share reaches ``p``
    (for ``p`` > 0 that bracket holds households, so the division is safe);
    0 at ``p`` = 0, the distribution's floor; NaN in the open-ended top
    bracket."""
    k = np.argmax(cum >= p[:, None], axis=1)
    rows = np.arange(len(k))
    c1 = np.where(k > 0, cum[rows, np.maximum(k - 1, 0)], 0.0)
    c2 = cum[rows, k]
    with np.errstate(invalid="ignore", divide="ignore"):
        value = BRACKET_LO[k] + (p - c1) / (c2 - c1) * (BRACKET_HI[k] - BRACKET_LO[k])
    value = np.where(p <= 0, 0.0, value)
    return np.where(k == N_BRACKETS - 1, np.nan, value), k


def median_and_moe(
    counts: np.ndarray, var: np.ndarray, var_total: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Median and its 90% margin per row from bracket counts, their
    variances (MOE^2 units, zero-cell rule already applied across block groups)
    and the total's variance. Rows must have households.

    Census CI method: SE(p) of the share below the median from the bracket
    variances (proportion formula, addition-form fallback), the interval's
    ends interpolated at 0.5 -/+ SE(p), MOE = 1.645 x half its width. NaN
    median = top-coded; NaN margin = top-coded median or an upper end in the
    open-ended top bracket."""
    cum = _cumulative(counts)
    half = np.full(len(counts), 0.5)
    median, k = interpolate(cum, half)
    rows = np.arange(len(k))
    c1 = np.where(k > 0, cum[rows, np.maximum(k - 1, 0)], 0.0)
    frac = (0.5 - c1) / (cum[rows, k] - c1)
    idx = np.arange(N_BRACKETS)[None, :]
    coef = np.where(idx < k[:, None], 1.0, 0.0)
    coef[rows, k] = frac
    contrib = coef**2 * var
    # Census zero-cell rule across the summed brackets: of those with a zero
    # estimate, only the largest margin enters.
    zero = (counts == 0) & (coef > 0)
    keep = np.argmax(np.where(zero, contrib, -1.0), axis=1)
    drop = zero & (idx != keep[:, None])
    v_below = np.where(drop, 0.0, contrib).sum(axis=1)
    total = counts.sum(axis=1)
    # Proportion form, unless its radicand is under RADICAND_FLOOR of the
    # addition form's (near-zero radicands gave margins as small as $150 on a
    # $134,518 median): then the addition form.
    addition = v_below + 0.25 * var_total
    rad = v_below - 0.25 * var_total
    rad = np.where(rad > RADICAND_FLOOR * addition, rad, addition)
    se_p = np.sqrt(rad) / Z90 / total
    low, _ = interpolate(cum, np.maximum(0.5 - se_p, 0.0))
    high, _ = interpolate(cum, np.minimum(0.5 + se_p, 1.0))
    moe = Z90 * (high - low) / 2
    return median, np.where(np.isnan(median), np.nan, moe)


def check_bg_medians(bgs: pl.DataFrame) -> dict:
    """The method on each block group's own brackets against the published
    B19013 median and margin; hard-fails on a gross mismatch (a bracket
    mix-up or a scale error)."""
    x = bgs.filter(pl.col("households") > 0).sort("block_group_geoid")
    counts = x.select(BRACKET_COLS).to_numpy()
    var = x.select(f"{b}_moe" for b in BRACKET_COLS).to_numpy() ** 2
    median, moe = median_and_moe(counts, var, x["households_moe"].to_numpy() ** 2)
    pub = x["published_median"].to_numpy()
    pub_moe = x["published_median_moe"].to_numpy()
    # Interior medians only: the published value is top-coded at 250001 and
    # ours at the $200,000 bracket edge, and the lowest bracket has no width.
    ok = ~np.isnan(pub) & (pub > 10_000) & (pub < 200_000) & ~np.isnan(median)
    rel = (median[ok] - pub[ok]) / pub[ok]
    ok_m = ok & ~np.isnan(pub_moe) & (pub_moe > 0) & ~np.isnan(moe)
    ratio = moe[ok_m] / pub_moe[ok_m]
    result = {
        "bg_median_check": {
            "block_groups": int(ok.sum()),
            "mean_relative_error": round(float(rel.mean()), 4),
            "median_abs_relative_error": round(float(np.median(np.abs(rel))), 4),
            "p95_abs_relative_error": round(float(np.quantile(np.abs(rel), 0.95)), 4),
            "note": (
                "Median interpolated linearly from each block group's own 16 "
                "B19001 brackets vs the published B19013_001E, block groups "
                "whose published median is inside (10000, 200000)."
            ),
        },
        "bg_median_moe_check": {
            "block_groups": int(ok_m.sum()),
            "median_ratio": round(float(np.median(ratio)), 3),
            "quartiles": [round(float(q), 3) for q in np.quantile(ratio, [0.25, 0.75])],
            "p05_p95": [round(float(q), 3) for q in np.quantile(ratio, [0.05, 0.95])],
            "share_under_half": round(float((ratio < 0.5).mean()), 4),
            "note": (
                "Margin of the interpolated block-group median (this topic's "
                "method) / published B19013_001M."
            ),
        },
    }
    # A bracket mix-up or a wrong scale moves these far beyond the method's
    # measured noise (2026-10-03: bias +0.2%, typical error 3%).
    if abs(rel.mean()) > 0.03 or np.median(np.abs(rel)) > 0.06:
        raise ZoneIncomeError(f"interpolated block-group medians off: {result}")
    if not 0.7 <= np.median(ratio) <= 1.8:
        raise ZoneIncomeError(f"block-group median margins off: {result}")
    return result


# =============================================================================
# Zone weights and estimates
# =============================================================================
def household_shares(crosswalk: pl.DataFrame) -> pl.DataFrame:
    """Per crosswalk row, the block group's share placed in the zone: its
    2020 household share, or, where the block group had no 2020 households,
    its population share (``basis``)."""
    return crosswalk.select(
        *ZONE_KEY,
        "grade_level",
        "block_group_geoid",
        pl.when(pl.col("num_block_group_households") > 0)
        .then(pl.col("pct_of_block_group_households"))
        .otherwise(pl.col("pct_of_block_group_population").fill_null(0.0))
        .alias("share"),
        pl.when(pl.col("num_block_group_households") > 0)
        .then(pl.lit("households"))
        .when(pl.col("num_block_group_population") > 0)
        .then(pl.lit("population"))
        .otherwise(pl.lit("none"))
        .alias("basis"),
    )


def household_overcount(crosswalk: pl.DataFrame) -> pl.DataFrame:
    """Per (district_code, zone_level): ``pct_level_households_overcounted``,
    the share of the level's zones' summed 2020 households counted more than
    once (``_zone_rollup.level_overcount`` over the household shares the
    roll-up weights by, block groups weighted by their 2020 households: one
    with none, whose population share stands in, weighs nothing and holds no
    ACS households). Computed from the crosswalk, so it is the same for a
    zone serving its district's or county's published figures: such a zone
    is the district's only one at its grades, 0 unless another school's zone
    holds the same homes at the level's other grades (a K-2 and a 3-5 school
    each covering the whole district, 0.5)."""
    return level_overcount(
        crosswalk,
        household_shares(crosswalk),
        "num_block_group_households",
        OVERCOUNT_COLUMN,
    )


def weight_basis(shares: pl.DataFrame, bgs: pl.DataFrame) -> dict:
    """ACS households in the crosswalk's block groups by the basis of their
    zone shares; hard-fails if any are in a block group with no basis (no
    2020 households and no 2020 population: they would be lost)."""
    per_bg = shares.select("block_group_geoid", "basis").unique()
    acs = per_bg.join(
        bgs.select("block_group_geoid", "households"), on="block_group_geoid"
    )
    lost = acs.filter((pl.col("basis") == "none") & (pl.col("households") > 0))
    if lost.height:
        raise ZoneIncomeError(
            f"ACS households with no {CENSUS_YEAR} weight: {lost.rows()}"
        )
    table = (
        acs.group_by("basis")
        .agg(
            pl.len().alias("block_groups"),
            pl.col("households").sum().alias("acs_households"),
        )
        .sort("basis")
    )
    return {r.pop("basis"): r for r in table.to_dicts()}


def zone_estimates(weights: pl.DataFrame, bgs: pl.DataFrame) -> pl.DataFrame:
    """One row per zone: households, median, mean and margins (Float64,
    before rounding; households already whole), plus the withheld share
    behind the mean."""
    missing = weights.join(bgs, on="block_group_geoid", how="anti")
    if missing.height:
        raise ZoneIncomeError(f"{missing.height} crosswalk block groups not in bronze")
    j = weights.join(bgs, on="block_group_geoid").sort([*ZONE_KEY, "block_group_geoid"])
    starts = group_starts(j.select(ZONE_KEY))
    w = j["weight"].to_numpy()
    hh_t = j["households"].to_numpy()
    hh = weighted_sum(hh_t, w, starts)
    var_hh = weighted_var(hh_t, j["households_moe"].to_numpy(), w, starts)
    counts = np.column_stack(
        [weighted_sum(j[b].to_numpy(), w, starts) for b in BRACKET_COLS]
    )
    var = np.column_stack(
        [
            weighted_var(j[b].to_numpy(), j[f"{b}_moe"].to_numpy(), w, starts)
            for b in BRACKET_COLS
        ]
    )

    # Aggregate over block groups with a published aggregate; households of
    # block groups whose aggregate the Census withheld.
    agg_t = j["aggregate"].to_numpy()
    published = ~np.isnan(agg_t)
    agg_t = np.where(published, agg_t, 0.0)
    withheld = (hh_t > 0) & ~published
    pub_w = np.where(published, w, 0.0)
    agg = weighted_sum(agg_t, pub_w, starts)
    var_agg = weighted_var(agg_t, j["aggregate_moe"].to_numpy(), pub_w, starts)
    hh_pub = weighted_sum(hh_t, pub_w, starts)
    var_hh_pub = weighted_var(hh_t, j["households_moe"].to_numpy(), pub_w, starts)
    hh_withheld = weighted_sum(hh_t, np.where(withheld, w, 0.0), starts)

    # Whole households, rounded once here (half to even) so the gold count
    # and the floor rule cannot disagree.
    num_hh = np.round(hh).astype(np.int64)
    has_hh = num_hh >= MIN_HOUSEHOLDS
    median = np.full(len(hh), np.nan)
    median_moe = np.full(len(hh), np.nan)
    m, mm = median_and_moe(counts[has_hh], var[has_hh], var_hh[has_hh])
    median[has_hh], median_moe[has_hh] = m, mm
    top = has_hh & np.isnan(median)
    median[top] = TOP_CODE

    with np.errstate(invalid="ignore", divide="ignore"):
        share = np.where(hh > 0, hh_withheld / hh, 0.0)
        mean = agg / hh_pub
        mean_moe = np.sqrt(var_agg + mean**2 * var_hh_pub) / hh_pub
    mean_ok = has_hh & (share <= MEAN_MAX_WITHHELD_SHARE) & (hh_pub > 0)

    out = j.select(*ZONE_KEY, "zone_differs_by_grade")[starts]
    return out.with_columns(
        pl.Series("num_households", num_hh),
        pl.Series("households_moe", np.sqrt(var_hh)),
        pl.Series("median", median),
        pl.Series("median_moe", median_moe),
        pl.Series("mean", np.where(mean_ok, mean, np.nan)),
        pl.Series("mean_moe", np.where(mean_ok, mean_moe, np.nan)),
        pl.Series("withheld_share", share),
        pl.Series("top_coded", top),
    ).with_columns(pl.col(pl.Float64).fill_nan(None))


# =============================================================================
# Whole-district and whole-county zones
# =============================================================================
def published_estimates(acs: pl.DataFrame, key: str) -> pl.DataFrame:
    """Per geography (``key``): the Census's own households, median and mean
    (aggregate / households, Census ratio-formula margin), Float64."""
    mean = pl.col("aggregate") / pl.col("households")
    return acs.select(
        pl.col(key).alias("area_key"),
        "households",
        "households_moe",
        pl.col("published_median").alias("median"),
        pl.col("published_median_moe").alias("median_moe"),
        mean.alias("mean"),
        (
            (
                pl.col("aggregate_moe") ** 2 + mean**2 * pl.col("households_moe") ** 2
            ).sqrt()
            / pl.col("households")
        ).alias("mean_moe"),
    )


def area_estimates(
    est: pl.DataFrame,
    sources: pl.DataFrame,
    districts: pl.DataFrame,
    counties: pl.DataFrame,
) -> tuple[pl.DataFrame, dict]:
    """``est`` (the block-group roll-up of every zone) with each whole-district
    and whole-county zone's figures replaced by its district's or county's
    published ones, plus ``estimate_source``; and the comparison of the two
    for those zones (``whole_area_check``). Hard-fails where a published
    figure the zone would take is missing or coded."""
    published = pl.concat(
        [
            published_estimates(districts, "district_code").with_columns(
                pl.lit("school_district").alias("estimate_source")
            ),
            published_estimates(counties, "county_fips").with_columns(
                pl.lit("county").alias("estimate_source")
            ),
        ]
    )
    used = sources.filter(pl.col("estimate_source") != "block_groups").join(
        published, on=["estimate_source", "area_key"], how="left"
    )
    low, top = PUBLISHED_MEDIAN_CODES
    bad = used.filter(
        pl.any_horizontal(
            pl.col(
                "households", "households_moe", "median", "median_moe", "mean"
            ).is_null()
        )
        | (pl.col("median") <= low)
        | (pl.col("median") >= top)
        | (pl.col("households") < MIN_HOUSEHOLDS)
    )
    if bad.height:
        raise ZoneIncomeError(
            f"{bad.height} whole-district/county zones whose published figures "
            f"are missing, coded or under the floor: {bad.head(3).rows()}"
        )

    figures = ["households_moe", "median", "median_moe", "mean", "mean_moe"]
    joined = est.join(
        used.select(
            *ZONE_KEY,
            "estimate_source",
            pl.col("households").alias("_pub_households"),
            *[pl.col(c).alias(f"_pub_{c}") for c in figures],
        ),
        on=ZONE_KEY,
        how="left",
    )
    area = pl.col("estimate_source").is_not_null()
    compare = joined.filter(area).select(
        ((pl.col("median") - pl.col("_pub_median")) / pl.col("_pub_median")).alias(
            "rel"
        ),
        (
            (pl.col("num_households") - pl.col("_pub_households"))
            / pl.col("_pub_households")
        ).alias("hh_rel"),
    )
    check = {}
    if compare.height:
        rel = compare["rel"].drop_nulls().to_numpy()
        hh_rel = compare["hh_rel"].to_numpy()
        check = {
            "zones": compare.height,
            "median_mean_relative_error": round(float(rel.mean()), 4),
            "median_abs_relative_error": round(float(np.median(np.abs(rel))), 4),
            "median_p90_abs_relative_error": round(
                float(np.quantile(np.abs(rel), 0.9)), 4
            ),
            "median_max_abs_relative_error": round(float(np.abs(rel).max()), 4),
            "households_median_abs_relative_error": round(
                float(np.median(np.abs(hh_rel))), 4
            ),
            "households_max_abs_relative_error": round(float(np.abs(hh_rel).max()), 4),
            "note": (
                "The block-group roll-up of each whole-district/county zone "
                "(not served) vs the published district/county figures it "
                "serves instead: an outside check on the block-group method."
            ),
        }
        # A bracket mix-up, wrong weights or a wrong district mapping moves
        # these far beyond the method's noise (2026-10-04: bias +0.5%,
        # typical error 0.8%, households typically exact).
        if abs(rel.mean()) > 0.03 or np.median(np.abs(rel)) > 0.05:
            raise ZoneIncomeError(f"block-group roll-up far from published: {check}")
        if np.median(np.abs(hh_rel)) > 0.02:
            raise ZoneIncomeError(f"households far from published: {check}")

    out = joined.with_columns(
        pl.col("estimate_source").fill_null("block_groups"),
        pl.when(area)
        .then(pl.col("_pub_households").round(0).cast(pl.Int64))
        .otherwise(pl.col("num_households"))
        .alias("num_households"),
        *[
            pl.when(area).then(pl.col(f"_pub_{c}")).otherwise(pl.col(c)).alias(c)
            for c in figures
        ],
        pl.when(area)
        .then(0.0)
        .otherwise(pl.col("withheld_share"))
        .alias("withheld_share"),
        (pl.col("top_coded") & ~area).alias("top_coded"),
    ).drop([c for c in joined.columns if c.startswith("_pub_")])
    return out, check


def withhold_uncertain(est: pl.DataFrame) -> tuple[pl.DataFrame, dict]:
    """NULL a median or mean (and its margin) whose margin exceeds it, and
    list the zones for the manifest."""
    out = est
    withheld = {}
    for col in ("median", "mean"):
        hit = pl.col(f"{col}_moe") > pl.col(col)
        withheld[col] = [
            "/".join(r) for r in est.filter(hit).select(ZONE_KEY).sort(ZONE_KEY).rows()
        ]
        out = out.with_columns(
            pl.when(hit).then(None).otherwise(pl.col(c)).alias(c)
            for c in (col, f"{col}_moe")
        )
    return out, {
        **withheld,
        "note": (
            "Zones whose median or mean was withheld (NULL, with its margin) "
            "because its 90% margin of error exceeded the estimate."
        ),
    }


def to_gold(est: pl.DataFrame, year: int) -> pl.DataFrame:
    """Round to dollars (households are already whole)."""

    def dollars(col: str) -> pl.Expr:
        return pl.col(col).round(0).cast(pl.Int64)

    return est.select(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        *ZONE_KEY,
        "num_households",
        dollars("households_moe").alias("num_households_moe"),
        dollars("median").alias("median_household_income"),
        dollars("median_moe").alias("median_household_income_moe"),
        dollars("mean").alias("mean_household_income"),
        dollars("mean_moe").alias("mean_household_income_moe"),
        OVERCOUNT_COLUMN,
        "estimate_source",
        "zone_differs_by_grade",
        pl.lit("school").alias("detail_level"),
    )


# =============================================================================
# Contract
# =============================================================================
QUALITY_CHECKS: list[dict] = [
    {
        "name": "median_in_published_range",
        "description": (
            "A block-group median lies in [0, 200000] or is the top-code "
            "200001 ('$200,000 or more'); a published district or county "
            "median lies strictly between the Census's codes 2499 and 250001 "
            "(unit currency has no automatic range check)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE median_household_income IS NOT "
            "NULL AND ((estimate_source = 'block_groups' AND NOT "
            "(median_household_income BETWEEN 0 AND 200000 OR "
            f"median_household_income = {TOP_CODE})) OR (estimate_source <> "
            "'block_groups' AND NOT median_household_income BETWEEN "
            f"{PUBLISHED_MEDIAN_CODES[0] + 1} AND {PUBLISHED_MEDIAN_CODES[1] - 1}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "published_figures_whole",
        "description": (
            "Published figures are served whole: every zone of a district "
            "taking them (estimate_source school_district or county) carries "
            "the same households, median and mean, and its median always has "
            "a margin."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT district_code FROM {object} WHERE "
            "estimate_source <> 'block_groups' GROUP BY estimate_source, "
            "district_code HAVING "
            "COUNT(DISTINCT num_households) > 1 OR COUNT(DISTINCT "
            "median_household_income) > 1 OR COUNT(DISTINCT "
            "mean_household_income) > 1 OR COUNT(*) > "
            "COUNT(median_household_income_moe))"
        ),
        "mustBe": 0,
    },
    {
        "name": "income_null_below_floor",
        "description": (
            "Median and mean are NULL wherever the zone's estimated households "
            f"are fewer than {MIN_HOUSEHOLDS} (the reliability floor)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_households IS NULL OR "
            f"(num_households < {MIN_HOUSEHOLDS} AND (median_household_income IS "
            "NOT NULL OR mean_household_income IS NOT NULL))"
        ),
        "mustBe": 0,
    },
    overcount_check(OVERCOUNT_COLUMN, "zone row"),
    {
        "name": "served_estimates_exceed_margins",
        "description": (
            "No served median or mean has a margin of error larger than itself "
            "(those are withheld as too uncertain)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE median_household_income_moe > "
            "median_household_income OR mean_household_income_moe > "
            "mean_household_income"
        ),
        "mustBe": 0,
    },
    {
        "name": "margins_follow_estimates",
        "description": (
            "num_households_moe is always present; a NULL median or mean never "
            "carries a margin; a mean always carries one; a top-coded median "
            "(200001) never does."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE num_households_moe IS NULL OR "
            "(median_household_income IS NULL AND median_household_income_moe IS "
            "NOT NULL) OR ((mean_household_income IS NULL) <> "
            "(mean_household_income_moe IS NULL)) OR (median_household_income = "
            f"{TOP_CODE} AND median_household_income_moe IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "income_figures_non_negative",
        "description": (
            "Means and every margin are >= 0 (currency has no automatic range check)."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE mean_household_income < 0 OR "
            "median_household_income_moe < 0 OR mean_household_income_moe < 0"
        ),
        "mustBe": 0,
    },
]


def _count(n: int, noun: str) -> str:
    return f"{n or 'no'} {noun}{'' if n == 1 else 's'}"


def limitations(facts: dict) -> str:
    """The contract's limitations, with this run's figures (``facts``, from
    the manifest notes) so the prose cannot go stale on a refresh."""
    return (
        "Describes the households living in each zone, not the students "
        "enrolled at its school: a zone is the default assignment, and "
        "students can attend elsewhere by transfer or at charter, magnet and "
        "other choice schools. "
        "A zone that is its whole school district, or its whole county, carries "
        "the Census's own published figures for it (estimate_source); the "
        "district figures are for the district's boundary in the ACS release. "
        "Every other zone's estimates are built from census block groups (the "
        "smallest areas the American Community Survey publishes income for), "
        "not surveyed in the zone: each block group's households and their "
        "income distribution are placed in the zone in proportion to the share "
        f"of its {CENSUS_YEAR} census households living there, so a zone that holds "
        "part of a block group gets that block group's income mix. All households "
        "only: no breakdown by race or other group (the Census publishes none "
        f"by block group). Income is the ACS {ACS_SPAN} 5-year "
        f"estimate in {ACS_END_YEAR} dollars, while the zones are those in effect "
        f"for the {facts['school_year']} school year and the household weights "
        f"are the {CENSUS_YEAR} "
        "census; a later school year will pair its zones with the newest ACS "
        "release, and consecutive releases share most of their sample, so a "
        "difference between years is not annual change. A block-group median "
        "is interpolated from 16 income brackets (applied to block groups it "
        f"lands within {facts['bg_p50']:.0%} of the Census's published median "
        "for half of them; applied to the whole-district and whole-county "
        f"zones, within {facts['area_p50']:.1%} of the published median for "
        f"half of them and {facts['area_p90']:.1%} for nine in ten); a median "
        "in the open-ended top bracket is top-coded 200001 ('$200,000 or "
        "more'). The mean is NULL where the Census withheld the aggregate "
        "income of block groups holding more than 1% of the zone's households. "
        "Margins of error (90%) of block-group estimates use the Census "
        "approximation formulas and do not include the error of placing block "
        "group households in zones. A median or mean whose margin of error "
        "exceeds the estimate is withheld (NULL: "
        f"{_count(facts['withheld_median'], 'median')} and "
        f"{_count(facts['withheld_mean'], 'mean')}). Others remain very "
        f"uncertain ({_count(facts['uncertain_median'], 'median')} with a "
        "margin over half the median, "
        f"{_count(facts['uncertain_mean'], 'mean')} over half the mean): read "
        "every figure with its margin. Coverage is the crosswalk's: districts whose "
        "zones were collected; a zone's gaps and stale boundaries carry through "
        "(see the school_attendance_zones topic). A row averages the zone over "
        "its grades where the zone differs by grade (zone_differs_by_grade). "
        "Zones are not enrollment: the households are the zone's residents, not "
        "the school's students' families."
    )


def contract_facts(est: pl.DataFrame, notes: dict) -> dict:
    """The figures ``limitations`` quotes: this run's checks and counts."""
    return {
        "bg_p50": notes["bg_median_check"]["median_abs_relative_error"],
        "area_p50": notes["whole_area_check"]["median_abs_relative_error"],
        "area_p90": notes["whole_area_check"]["median_p90_abs_relative_error"],
        "withheld_median": len(notes["withheld_uncertain"]["median"]),
        "withheld_mean": len(notes["withheld_uncertain"]["mean"]),
        "uncertain_median": est.filter(
            pl.col("median_moe") > 0.5 * pl.col("median")
        ).height,
        "uncertain_mean": est.filter(pl.col("mean_moe") > 0.5 * pl.col("mean")).height,
    }


USAGE = (
    "One row per school zone: a school with zones at two levels (a K-8 "
    "school's elementary and middle zones) has a row for each, so pin "
    "zone_level. A zone that is its whole school district carries the "
    "district's published figures, the same on every such row of the "
    "district (estimate_source school_district); one that is its whole "
    "county but not its district (a zone adding an area outside the "
    "district's unified outline, as a military base's high school area) "
    "carries the county's (county). Compare two zones' "
    "medians only when their margins of error do not overlap. Medians and "
    "means never add or average across rows. num_households never adds "
    "across zone_level (each level's zones cover the same homes again), or "
    "across the zones of a level whose pct_level_households_overcounted is "
    "above 0: schools that split the level's grades (a K-2 primary and a 3-5 "
    "elementary, a 9th-grade campus and a 10-12 high school) hold the same "
    "homes, and the share says how much of the summed households is counted "
    "more than once. Where it is 0, the district's zones at that level share "
    "no homes."
)


def emit_contract(year: int, facts: dict) -> Path:
    zone_school_year = school_year(year)
    return write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        # 1.1.0 (2026-10-08): added pct_level_households_overcounted.
        version="1.1.0",
        title="School Zone Household Income",
        summary=(
            "What households living in each Georgia public school's attendance "
            "zone earn: median and mean household income, all households."
        ),
        description=(
            "Household income of all households living in each Georgia public "
            "school's attendance zone: estimated households, median household "
            "income (the key metric) and mean household income, each with a 90 "
            "percent margin of error, from the American Community Survey "
            f"{ACS_SPAN} 5-year estimates ({ACS_END_YEAR} dollars). A zone that is its "
            "whole school district carries the Census's own figures for that district "
            "(tables B19001, B19013 and B19025), and one that is its whole "
            "county the county's (estimate_source). Every other zone is built "
            "from block-group estimates (tables B19001 and B19025), placed in "
            "the zone by the school_attendance_zone_block_groups crosswalk's "
            f"{CENSUS_YEAR} household shares: the zone's income distribution is the "
            "weighted sum of its block groups' 16 income brackets, the median "
            "is interpolated in it, and the mean is aggregate income over "
            "households. One row per school and zone level. year is the "
            f"school year the zones are in effect for ({year} = {zone_school_year})."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": year,
                "description": (
                    "School year the zones are in effect for, as its ending "
                    f"calendar year ({year} = {zone_school_year}). The income is the "
                    f"ACS {ACS_SPAN} 5-year estimate, in {ACS_END_YEAR} dollars."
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
                "validValues": list(LEVELS),
                "example": "elementary",
                "short_description": "Elementary, middle or high zone.",
                "description": (
                    "The level of the school's zone: elementary, middle or high, "
                    "as the crosswalk gives it. Most schools have one; a school "
                    "with zones at two or three levels (a K-8, a 6-12, a K-12 "
                    "school) has a row for each, and its zones can differ in "
                    "area. A school drawing a single grade at two levels is "
                    "counted at the lower one, as on the crosswalk."
                ),
            },
            {
                "name": "num_households",
                "type": "int64",
                "unit": "count",
                "nullable": False,
                "example": 2961,
                "description": (
                    "Estimated households in the zone (ACS B19001): for a "
                    "whole-district or whole-county zone, the Census's "
                    "estimate for the district or county; otherwise each "
                    f"block group's households times the share of its {CENSUS_YEAR} "
                    "households living in the zone, added over the zone's "
                    "block groups, rounded to whole households. Income figures "
                    f"are shown only where this is at least {MIN_HOUSEHOLDS}."
                ),
            },
            {
                "name": "num_households_moe",
                "type": "int64",
                "unit": "count",
                "nullable": False,
                "description": (
                    "90 percent margin of error of num_households: the "
                    "published margin for a whole district or county; "
                    "otherwise the root sum of squares of the block groups' "
                    "weighted margins (Census zero-cell rule). Never the "
                    "headline metric."
                ),
            },
            {
                "name": "median_household_income",
                "type": "int64",
                "unit": "currency",
                "key_metric": True,
                "example": 61250,
                "short_description": (
                    f"Median household income of the zone's households, {ACS_END_YEAR} "
                    "dollars."
                ),
                "jam_values": [
                    {
                        "value": TOP_CODE,
                        "meaning": (
                            "$200,000 or more (top-coded: a block-group "
                            "median falls in the open-ended top income "
                            "bracket)"
                        ),
                    }
                ],
                "null_meaning": (
                    f"Withheld by this topic: the zone has fewer than "
                    f"{MIN_HOUSEHOLDS} estimated households, or the median's "
                    "90 percent margin of error exceeds the median."
                ),
                "description": (
                    f"Median household income in the past 12 months, {ACS_END_YEAR} "
                    "dollars. For a whole-district or whole-county zone, the "
                    "Census's published median for it (B19013). Otherwise "
                    "interpolated linearly in the zone's income distribution "
                    "(the weighted sum of its block groups' 16 B19001 "
                    "brackets, under $10,000 to $200,000 or more), where "
                    "200001 means $200,000 or more: not a Census median, "
                    "applied to single block groups it lands within about 3% "
                    "of the published median for half of them."
                ),
            },
            {
                "name": "median_household_income_moe",
                "type": "int64",
                "unit": "currency",
                "null_meaning": (
                    "NULL when the median is NULL, top-coded (200001), or so "
                    "uncertain that the upper end of its interval falls in the "
                    "open-ended $200,000-or-more bracket (block-group medians "
                    "only)."
                ),
                "description": (
                    "90 percent margin of error of the median, dollars: the "
                    "published B19013 margin for a whole district or county. "
                    "For a block-group median, the Census confidence-interval "
                    "method for a median from a "
                    "distribution, with the 50th percentile's standard error "
                    "derived from the brackets' published margins in place of "
                    "the Census design factor, and the addition form used when "
                    "the proportion form's radicand is under a quarter of it "
                    "(this widens about 1% of margins). Applied to single block "
                    "groups it runs about 1.06 times the published margin."
                ),
            },
            {
                "name": "mean_household_income",
                "type": "int64",
                "unit": "currency",
                "example": 74310,
                "null_meaning": (
                    f"NULL when the zone has fewer than {MIN_HOUSEHOLDS} "
                    "estimated households, when block groups whose aggregate "
                    "income the Census withheld hold more than 1% of the "
                    "zone's households, or when the mean's 90 percent margin "
                    "of error exceeds the mean."
                ),
                "description": (
                    f"Mean household income, {ACS_END_YEAR} dollars: aggregate "
                    "household income (B19025) over households. For a whole district "
                    "or county, its published aggregate and households; otherwise "
                    "both weighted sums over the zone's block groups with a "
                    "published aggregate (those hold at least 99% of the "
                    "zone's households wherever a mean is shown)."
                ),
            },
            {
                "name": "mean_household_income_moe",
                "type": "int64",
                "unit": "currency",
                "null_meaning": "NULL exactly when the mean is NULL.",
                "description": (
                    "90 percent margin of error of the mean, dollars (Census "
                    "ratio formula; conservative, as it omits the positive "
                    "covariance of aggregate income and households)."
                ),
            },
            {
                "name": OVERCOUNT_COLUMN,
                "type": "float64",
                "unit": "proportion",
                "label": "Share of the Level's Households Counted Twice",
                "nullable": False,
                "example": 0.0,
                "short_description": (
                    "Share of the district's zones at this level's summed "
                    "households counted more than once."
                ),
                "description": (
                    "Share of the summed households of all the district's "
                    "zones at this zone_level that the sum counts more than "
                    "once, to 0.0001: 0 where the level's zones do not share "
                    "homes (most levels, and every level with one zone). "
                    "Where a level's grades are split between schools (a K-2 "
                    "primary and a 3-5 elementary drawing the same homes), "
                    "each school's zone counts those homes again: two such "
                    "zones over the same area give 0.5. From the "
                    f"{CENSUS_YEAR} household weights the roll-up uses: in "
                    "each block group, the households the level's zones hold "
                    "together (grade-averaged) beyond the most they hold at "
                    "any one grade, summed over block groups by their "
                    f"{CENSUS_YEAR} households; a home in one school's zone "
                    "for some grades and another's for the rest (a phased "
                    "rezoning) is held once and adds nothing. One value per "
                    "district and zone_level, on every zone row of it, "
                    "whatever the row's estimate_source. SUM(num_households) "
                    "over the level's zones double-counts where it is above "
                    "0; medians and means never add or average across zones "
                    "in any case."
                ),
            },
            {
                "name": "estimate_source",
                "type": "string",
                "nullable": False,
                "validValues": list(SOURCES),
                "exclude_from_grain": True,
                "example": "block_groups",
                "short_description": "Where the row's figures come from.",
                "description": (
                    "school_district: the zone is its whole school district "
                    "(the district's only zone at every grade the school "
                    "serves at this level), so the row carries the Census's "
                    "own figures for the district; county: the zone is its "
                    "whole county but not a whole district (a zone adding "
                    "an area outside the district's unified outline, as a "
                    "military base's high school area), so the county's own "
                    "figures; block_groups: built from the "
                    "zone's block groups (every other zone)."
                ),
            },
            {
                "name": "zone_differs_by_grade",
                "type": "boolean",
                "nullable": False,
                "exclude_from_grain": True,
                "example": False,
                "description": (
                    "True when the school's zone at this level is not the same "
                    "area at every grade it serves (a phased-in rezoning, or a "
                    "neighbouring school serving only some grades): the row then "
                    "describes the zone averaged over those grades. False for "
                    "most zones."
                ),
            },
        ],
        # Names the tables, not an "N-Year Estimates" product: MCP and Data
        # Talk read such a source as "year is the ACS period's end year"
        # (src/mcp/planning.py), and here year is the zones' school year.
        source=(
            "U.S. Census Bureau, American Community Survey tables B19001, "
            "B19013 and B19025 for school districts, counties and block groups "
            f"(the {ACS_SPAN} five-year release); school "
            f"attendance zones and their {CENSUS_YEAR} census block group crosswalk "
            "(this platform's school_attendance_zones and "
            f"school_attendance_zone_block_groups topics, weighted by {CENSUS_YEAR} "
            "Census P.L. 94-171 households)."
        ),
        source_url=f"https://data.census.gov/table/ACSDT5Y{ACS_END_YEAR}.B19001?g=040XX00US13$1500000",
        update_frequency="as zones change and each December (new ACS 5-year release)",
        year_range=(year, year),
        # A NULL income figure can be withheld: by this topic's 50-household
        # floor, as too uncertain (margin over the estimate), or (means) by
        # the Census withholding block-group aggregates.
        suppressed_to_null=True,
        limitations=limitations(facts),
        usage=USAGE,
        quality_checks=QUALITY_CHECKS,
        default_detail="schools",
        year_meaning=(
            f"Year {year} is the {zone_school_year} school year these attendance zones "
            "are in effect for, not when the income was measured: the income figures "
            f"are the American Community Survey {ACS_SPAN} 5-year estimates, in "
            f"{ACS_END_YEAR} dollars."
        ),
        non_additive=[
            {
                "column": "zone_level",
                "reason": (
                    "Each level's zones cover the same homes again (a home is in "
                    "an elementary, a middle and a high school zone), so "
                    "households summed across zone_level are counted up to three "
                    "times. Pin one level."
                ),
                "metrics": ["num_households", "num_households_moe"],
            },
            {
                "column": "school_code",
                "reason": (
                    "Where a level's grades are split between schools (a K "
                    "primary, a 1-2 and a 3-4 school; a 9th-grade campus and a "
                    "10-12 high school), each school's zone holds the same homes, "
                    "so households summed across schools can count them two to "
                    "four times."
                ),
                "metrics": ["num_households", "num_households_moe"],
                # Only split-grade schools' zones overlap; the level's share
                # of households counted twice says where (0 = no overlap).
                "overlap_share": OVERCOUNT_COLUMN,
            },
        ],
        search_aliases={
            "en": [
                "neighborhood income",
                "median income",
                "household earnings",
                "family income",
                "income by zone",
                "mean household income",
                "ACS income",
                "census income",
            ],
            "es": [
                "ingresos del hogar",
                "ingreso mediano",
                "ingresos familiares",
                "ingreso por zona",
                "ingresos del vecindario",
                "ingreso promedio",
                "ingresos del censo",
                "ingreso del hogar",
            ],
        },
    )


# =============================================================================
# Main
# =============================================================================
def record_notes(
    manifest: TransformManifest,
    provenance: dict,
    weights: pl.DataFrame,
    est: pl.DataFrame,
    basis: dict,
) -> None:
    """Inputs, zone counts, weight bases and income coverage, for review."""
    manifest.add_note("inputs", {**provenance, "acs_vintage": ACS_SPAN})
    manifest.add_note(
        "zones",
        {
            "school_zones": weights.select(ZONE_KEY).n_unique(),
            "schools": weights.select("district_code", "school_code").n_unique(),
            "zones_differing_by_grade": int(
                weights.unique(ZONE_KEY)["zone_differs_by_grade"].sum()
            ),
            "block_groups": weights["block_group_geoid"].n_unique(),
        },
    )
    manifest.add_note(
        "weight_basis",
        {
            "by_basis": basis,
            "note": (
                "ACS households of the crosswalk's block groups by what their "
                f"zone shares rest on: households (the block group's {CENSUS_YEAR} "
                f"households), population (no {CENSUS_YEAR} households: its population "
                f"share), none (no {CENSUS_YEAR} households or people; must hold no "
                "ACS households)."
            ),
        },
    )
    manifest.add_note(
        "income_coverage",
        {
            "zones": est.height,
            "below_floor": int((est["num_households"] < MIN_HOUSEHOLDS).sum()),
            "median_top_coded": int(est["top_coded"].sum()),
            "median_moe_open_bracket": int(
                est.filter(
                    pl.col("median").is_not_null()
                    & pl.col("median_moe").is_null()
                    & ~pl.col("top_coded")
                ).height
            ),
            "mean_null_aggregate_withheld": int(
                est.filter(
                    (pl.col("num_households") >= MIN_HOUSEHOLDS)
                    & (pl.col("withheld_share") > MEAN_MAX_WITHHELD_SHARE)
                ).height
            ),
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    crosswalk, year, provenance = load_crosswalk()

    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    bgs = read_block_groups(year, manifest)
    bg_checks = check_bg_medians(bgs)
    for key, value in bg_checks.items():
        manifest.add_note(key, value)

    districts = read_districts(year, manifest)
    counties = read_acs("counties", year, manifest)

    shares = household_shares(crosswalk)
    basis = weight_basis(shares, bgs)
    weights = zone_weights(shares, grade_variation(crosswalk))
    est = zone_estimates(weights, bgs)
    overcount = household_overcount(crosswalk)
    manifest.add_note(
        "level_overcount",
        overcount_note(overcount, est, OVERCOUNT_COLUMN, "households"),
    )
    est = est.join(overcount, on=LEVEL_KEY, how="left")
    if est[OVERCOUNT_COLUMN].null_count():
        raise ZoneIncomeError("a zone's level has no overcount share")

    sources, summary = classify_zones(
        crosswalk,
        district_universe(
            zone_grade_population(crosswalk)
            .filter(pl.col("schools_at_grade") == 1)
            .select("district_code", "grade_level")
            .unique()
        ),
        pl.read_parquet(BLOCK_GROUPS_DIM, columns=["county_fips", POPULATION_COLUMN])
        .group_by("county_fips")
        .agg(pl.col(POPULATION_COLUMN).sum().alias("county_pop")),
        set(districts["district_code"]),
    )
    manifest.add_note("whole_areas", summary)
    est, check = area_estimates(est, sources, districts, counties)
    manifest.add_note("whole_area_check", check)
    est, withheld = withhold_uncertain(est)
    manifest.add_note("withheld_uncertain", withheld)
    facts = contract_facts(
        est,
        {
            **bg_checks,
            "whole_area_check": check,
            "withheld_uncertain": withheld,
        },
    )
    facts["school_year"] = school_year(year)
    # One frame, but harmonize enforces TARGET_TYPES and the column order.
    combined = pl.concat(
        harmonize_columns([to_gold(est, year)], STANDARD_COLUMNS, TARGET_TYPES)
    )

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # No-op by construction (one row per zone, proven by the guard above);
    # the explicit sort_col keeps the tie-break documented.
    combined = deduplicate_by_detail_level(
        combined, NATURAL_KEYS, NATURAL_KEYS, NATURAL_KEYS, sort_col="num_households"
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning(f"NULL-rate spikes: {spikes.details}")
    validate_output(combined, required_non_null=["year", *ZONE_KEY])

    record_notes(manifest, provenance, weights, est, basis)
    manifest.add_note(
        "row_ledger",
        "Bronze rows are geographies (7,446 block groups, 182 school districts, "
        "159 counties) and gold rows school zones, so no bronze-to-gold row "
        "ledger is recorded; no rows are filtered.",
    )
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)
    logger.info(f"Emitted contract {emit_contract(year, facts)}")
    logger.info(f"{combined.height} rows")
    run_topic_validation(GOLD_DIR)


if __name__ == "__main__":
    main()
