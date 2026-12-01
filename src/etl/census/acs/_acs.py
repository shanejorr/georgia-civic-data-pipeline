"""Shared transform helpers for the census/acs topic family.

Every ACS 5-year transform reads the same bronze shape (raw API JSON saved
by the topic's ``download.py``: row 0 = header, geography components as
trailing columns) and applies the same conventions (census-merge.md [see git
history] and ``src/etl/census/CLAUDE.md``): sentinel NULLing with manifest
masking, GEOID assembly, the SDU→district_code mapping, MOE math, and the
four-level detail/dedup structure. Keep per-topic ``transform.py`` files thin —
variable pinning, bronze→gold reshaping, and contract authoring stay per topic.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from pathlib import Path

import polars as pl

# The Census API JSON reader + missing-column guard are census-level (the
# nesd sub_topic reads the same payload shape); re-exported here under their
# established ACS names so ``_acs.read_acs_bronze`` / ``_acs.require_columns``
# keep working.
from src.etl.census._readers import read_census_api_json as read_acs_bronze
from src.etl.census._readers import require_columns

logger = logging.getLogger(__name__)

# ACS annotation sentinels (suppressed / inapplicable / controlled cells).
# Anything at or below this threshold is an annotation value, never data —
# the family is -222222222, -333333333, -555555555, -666666666, -888888888,
# -999999999 (https://www.census.gov/data/developers/data-sets/acs-5year/
# data-notes/errata.html). NULL them, keep the row, record the mask.
SENTINEL_THRESHOLD = -222_222_222

# Vintages served (design decision D9): the 2020-boundary era at every level.
VINTAGES: tuple[int, ...] = (2020, 2021, 2022, 2023, 2024)

# Gold detail-level names (plural, filename stems) → the singular
# ``detail_level`` column values used in-pipeline (CENSUS_DETAIL_LEVEL_FILES
# maps the singulars back to filenames at export).
LEVEL_TO_DETAIL: dict[str, str] = {
    "states": "state",
    "counties": "county",
    "districts": "district",
    "tracts": "tract",
}

# deduplicate_by_levels key map for census facts (topics with a categorical axis
# extend these lists with their breakdown column via ``dedup_keys``).
GEO_KEYS_BY_DETAIL: dict[str, list[str]] = {
    "state": ["year"],
    "county": ["year", "county_fips"],
    "district": ["year", "district_code"],
    "tract": ["year", "tract_geoid"],
}

# --- Shared limitations prose (assembled into each topic's limitations=) ----

PERIOD_LIMITATIONS = (
    "ACS 5-year period estimates: the year column is the vintage END year "
    "and each estimate pools five years of survey responses (2024 = "
    "2020-2024). Consecutive vintages share about 80%% of their sample, so "
    "the series is heavily smoothed - never difference overlapping vintages "
    "as if they were annual change. Estimates are survey-based and carry "
    "90%% margins of error (the *_moe columns); tract-level margins can be "
    "large relative to the estimate. All levels serve vintages 2020-2024 "
    "only, on 2020-vintage tract boundaries."
)

SDU_LIMITATIONS = (
    "District rows cover the ~180 standard (city/county) districts only: "
    "the Census publishes school-district estimates at unified school "
    "district geography, which has no codes for charter schools, RESAs, or "
    "state agencies, and its few Census-only districts (e.g. the Fort "
    "Stewart military district) have no GCD district code and are dropped."
)

GEO_LIMITATIONS = (
    "State rows have NULL county_fips, district_code, and tract_geoid; "
    "county rows carry only county_fips, district rows only district_code, "
    "tract rows only tract_geoid."
)


#: ``non_additive`` entry for the topic-specific ``race_iteration`` column
#: (poverty B17001A-I, median_household_income B19013A-I): the race-alone
#: iterations include Hispanic members, who are also in 'hispanic'.
RACE_ITERATION_NON_ADDITIVE: dict[str, str] = {
    "column": "race_iteration",
    "reason": (
        "The Census race iterations overlap: the race-alone groups (black, "
        "asian, native_american, pacific_islander, other, multiracial) "
        "include Hispanic members who are also counted in 'hispanic', so the "
        "groups never add up to 'all'."
    ),
}


def compose_limitations(topic_specific: str) -> str:
    """Assemble a census topic's ``limitations`` prose in served order.

    The TOPIC-SPECIFIC caveats come FIRST by design: Data Talk grounds its
    narrator on a sentence-truncated prefix of this text (500 chars), so the
    analytically dangerous, per-topic caveat (category overlap, universe
    scoping, censored medians, sparsity) must precede the shared
    period/geography/SDU boilerplate or it never reaches the model.
    """
    return f"{topic_specific} {PERIOD_LIMITATIONS} {GEO_LIMITATIONS} {SDU_LIMITATIONS}"


def bronze_file_name(vintage: int, level: str, batch: int = 1) -> str:
    """Canonical bronze basename for one (vintage, level, request batch)."""
    return f"acs5_{vintage}_{level}_b{batch}.json"


def subject_bronze_file_name(vintage: int, level: str, batch: int = 1) -> str:
    """Canonical bronze basename for a SUBJECT-table pull (``acs5subject_`` prefix).

    Subject tables (S0501 and kin) come from ``{v}/acs/acs5/subject`` and share
    a directory with detailed-table files in some topics, so the prefix keeps
    the two families distinguishable by name (and lets a transform's glob
    select one family only).
    """
    return f"acs5subject_{vintage}_{level}_b{batch}.json"


# Census API geography component columns that identify one row at each
# level - the 1:1 join keys for a (vintage, level)'s request batches.
BATCH_JOIN_KEYS: dict[str, list[str]] = {
    "states": ["state"],
    "counties": ["state", "county"],
    "districts": ["state", "school district (unified)"],
    "tracts": ["state", "county", "tract"],
}


def merge_batches(
    paths: Sequence[Path],
    vintage: int,
    level: str,
    manifest,  # noqa: ANN001
    *,
    era: str | Callable[[pl.DataFrame], str] = "acs5",
    expected_batches: int | None = None,
    batch_columns: Sequence[Sequence[str]] | None = None,
) -> pl.DataFrame:
    """Join one (vintage, level)'s request batches 1:1 on geography.

    The API caps a request at ~48 variables, so a table is pulled as several
    batch files covering the same geography rows with different variable
    slices. They are joined on the level's geography component columns
    (``BATCH_JOIN_KEYS``), never by row position; a lost row or a ``NAME``
    mismatch means the API paired different geographies across batches -
    hard-fail, never guess.

    Every file's read loss is recorded as it is read; its ``record_file``
    entry is written once the merge succeeds, labelled with ``era``: a fixed
    string (default ``"acs5"``), or a callable that receives the merged
    frame and returns the label - for a topic whose era is detected from the
    merged column signature (it may raise to reject the bronze before any
    file is recorded).

    Optional guards:
      - ``expected_batches``: hard-fail unless exactly this many files.
      - ``batch_columns``: one column list per path (same order); each file
        must carry ``NAME``, the join keys, and its own list. Without it only
        ``NAME`` + the join keys are required per file - the caller checks
        the merged frame's pinned variables.
    """
    if expected_batches is not None and len(paths) != expected_batches:
        raise ValueError(
            f"{level} {vintage}: expected {expected_batches} batch files, got "
            f"{[p.name for p in paths]}"
        )
    if not paths:
        raise ValueError(f"no batch files for {level} {vintage}")
    if batch_columns is not None and len(batch_columns) != len(paths):
        raise ValueError(
            f"{level} {vintage}: {len(batch_columns)} batch column lists for "
            f"{len(paths)} batch files"
        )
    keys = BATCH_JOIN_KEYS[level]
    merged: pl.DataFrame | None = None
    files: list[tuple[Path, int, list[str]]] = []
    for i, path in enumerate(paths):
        df, loss = read_acs_bronze(path)
        manifest.record_read_loss(
            vintage, path.name, loss["raw_rows"], loss["parsed_rows"]
        )
        files.append((path, df.height, df.columns))
        own = list(batch_columns[i]) if batch_columns is not None else []
        require_columns(df, ["NAME", *keys, *own], path.name)
        if merged is None:
            merged = df
            continue
        right = df.rename({"NAME": "_name_right"})
        joined = merged.join(right, on=keys, how="inner", validate="1:1")
        if joined.height != merged.height or joined.height != df.height:
            raise ValueError(
                f"{path.name}: batch join lost rows "
                f"({merged.height} vs {df.height} -> {joined.height})"
            )
        if joined.filter(pl.col("NAME") != pl.col("_name_right")).height:
            raise ValueError(f"{path.name}: NAME mismatch across batches")
        merged = joined.drop("_name_right")
    assert merged is not None  # paths is non-empty
    label = era(merged) if callable(era) else era
    for path, rows, columns in files:
        manifest.record_file(path, vintage, label, rows, columns)
    return merged


def assemble_geography(df: pl.DataFrame, level: str) -> pl.DataFrame:
    """Add the three geography FK columns + ``detail_level`` for one level.

    Exactly one FK is populated per level (state rows: none). The API returns
    geography components as separate trailing string columns; the 11-digit
    tract GEOID is state(2) + county(3) + tract(6) and the 5-digit county
    FIPS is state + county (census-merge.md [see git history] §3.2).
    """
    detail = LEVEL_TO_DETAIL[level]
    null_str = pl.lit(None, dtype=pl.Utf8)
    if level == "states":
        county, district, tract = null_str, null_str, null_str
    elif level == "counties":
        county = pl.col("state") + pl.col("county")
        district, tract = null_str, null_str
    elif level == "districts":
        # Raw SDU code lands in _sdu_code; sdu_to_district_code() maps it.
        county, tract = null_str, null_str
        district = null_str
    elif level == "tracts":
        county, district = null_str, null_str
        tract = pl.col("state") + pl.col("county") + pl.col("tract")
    else:
        raise ValueError(f"unknown level {level!r}")

    out = df.with_columns(
        county.alias("county_fips"),
        district.alias("district_code"),
        tract.alias("tract_geoid"),
        pl.lit(detail).alias("detail_level"),
    )
    if level == "districts":
        out = out.with_columns(pl.col("school district (unified)").alias("_sdu_code"))
    return out


def load_standard_district_map() -> pl.DataFrame:
    """SDU code → district_code for STANDARD districts, uniqueness-asserted.

    Restricted to ``district_type == 'standard'`` because charters map
    many-to-one onto their host county's SDU — a charter must not receive
    the host SDU's estimates. Asserts the restricted reverse map is unique
    in both directions so a districts-dimension rebuild cannot silently
    corrupt the join.
    """
    dim_path = Path("data/gold/education/_dimensions/districts.parquet")
    dim = pl.read_parquet(
        dim_path, columns=["district_code", "district_census_id", "district_type"]
    )
    standard = dim.filter(
        (pl.col("district_type") == "standard")
        & pl.col("district_census_id").is_not_null()
    ).select("district_census_id", "district_code")
    for col in ("district_census_id", "district_code"):
        dupes = standard.filter(pl.col(col).is_duplicated())
        if dupes.height > 0:
            raise ValueError(
                f"standard-district SDU map is not 1:1 on {col}: "
                f"{sorted(dupes[col].unique().to_list())}"
            )
    return standard


MAX_DROPPED_SDUS = 5


def sdu_to_district_code(df: pl.DataFrame, manifest, year: int) -> pl.DataFrame:  # noqa: ANN001
    """Map ``_sdu_code`` → ``district_code``; drop + log unmatched SDUs.

    Expected drops: the Census-only SDUs with no GCD standard district
    (e.g. Fort Stewart) and any state-remainder pseudo-entries. Hard-fails
    when more than ``MAX_DROPPED_SDUS`` distinct SDUs drop — that means the
    districts dimension lost its census ids, not that the Census added
    military bases.
    """
    mapping = load_standard_district_map()
    # assemble_geography seeds an all-NULL district_code — drop it so the
    # mapping's district_code lands under its own name after the join.
    out = df.drop("district_code", strict=False).join(
        mapping, left_on="_sdu_code", right_on="district_census_id", how="left"
    )
    unmatched = (
        out.filter(pl.col("district_code").is_null())["_sdu_code"]
        .unique()
        .sort()
        .to_list()
    )
    if len(unmatched) > MAX_DROPPED_SDUS:
        raise ValueError(
            f"{len(unmatched)} SDU codes have no standard district "
            f"(cap {MAX_DROPPED_SDUS}) - rebuild/inspect the districts "
            f"dimension: {unmatched}"
        )
    if unmatched:
        dropped = out.filter(pl.col("district_code").is_null()).height
        logger.info(
            f"Year {year}: dropping {dropped} row(s) for {len(unmatched)} "
            f"SDU(s) with no standard district: {unmatched}"
        )
        manifest.record_filtered(
            year,
            dropped,
            f"SDU codes with no GCD standard district (documented): {unmatched}",
        )
    return out.filter(pl.col("district_code").is_not_null()).drop("_sdu_code")


def null_sentinels(
    df: pl.DataFrame,
    columns: list[str],
    manifest,  # noqa: ANN001
    year: int,
) -> pl.DataFrame:
    """NULL ACS annotation sentinels in numeric ``columns``; record masks.

    Values at or below ``SENTINEL_THRESHOLD`` are annotation codes
    (suppressed / inapplicable / controlled), never data. Columns must
    already be numeric.
    """
    for col in columns:
        count = df.filter(pl.col(col) <= SENTINEL_THRESHOLD).height
        if count:
            df = df.with_columns(
                pl.when(pl.col(col) <= SENTINEL_THRESHOLD)
                .then(None)
                .otherwise(pl.col(col))
                .alias(col)
            )
            manifest.record_masked(
                col,
                count,
                "ACS annotation sentinel (suppressed/inapplicable/controlled)",
                years=[year],
            )
    return df


# --- MOE math (Census-documented approximations) -----------------------------

# Georgia's state average weight per ACS 5-year vintage, the AW input of the
# Census model for a 0%/100% percentage's margin (``moe_boundary_proportion``).
# Pinned from the Census's "VRE_AVERAGE_WEIGHT_{vintage}.csv" files
# (column AVERAGE_WEIGHT, row GEORGIA / 13) at
# https://www2.census.gov/programs-surveys/acs/replicate_estimates/{vintage}/documentation/5-year/
# - the same values as the Variance Replicate Estimates documentation's
# Appendix A "Average Weights and k-Values" - retrieved 2026-09-24. The
# file publishes one weight per state, applied here to person-universe rates
# (every current caller). Deliberately a plain dict with no default: a
# vintage missing here raises KeyError at the lookup, so adding a new
# December vintage forces someone to pin its weight from that year's file.
ACS5_AVERAGE_PERSON_WEIGHT_GA: dict[int, int] = {
    2020: 18,
    2021: 19,
    2022: 19,
    2023: 19,
    2024: 19,
}

# Constants of the Census 0%/100% model. 2.3 = -ln(0.1): the expected number
# of sampled cases at which observing zero of them has a 10% chance; R is
# capped at 0.5 (the p(1-p) maximum); 1.645 = the 90% z-value.
BOUNDARY_EXPECTED_CASES = 2.3
BOUNDARY_RATE_CAP = 0.5
Z_90 = 1.645


def moe_sum(*moe_cols: str, estimates: list[str] | None = None) -> pl.Expr:
    """MOE of a sum of estimates: sqrt of the sum of squared MOEs.

    The Census-approved approximation for aggregating detailed-table cells
    (e.g. summing sexes into an age bracket). NULL propagates: if any input
    MOE is NULL the aggregated MOE is NULL (never silently understated).

    ``estimates`` (opt-in: the member ESTIMATE columns, parallel to
    ``moe_cols``) applies the Census zero-estimate rule. Every margin whose
    estimate is non-zero enters the quadrature sum, but of the cells whose
    estimate is zero only the LARGEST margin does; when every member
    estimate is zero the result is just that largest margin. Summing all
    the zero cells' margins overstates the aggregate - Census Bureau,
    *2018-2022 Variance Replicate Estimates Tables* documentation, Example 5
    ("Alternate Method for Calculating the MOE for a Zero Count Estimate"):
    "When summing zero count estimates and using approximation methods to
    calculate the sum's margin of error, we have recommended using the
    largest MOE of the zero estimates in the approximation formula"; the
    same rule appears in the ACS *Using Estimates and Margins of Error*
    training (2017). A NULL estimate cannot be classified, so its margin
    enters in full (conservative); a NULL margin still NULLs the result.
    Without ``estimates`` the plain sqrt-sum-of-squares is returned,
    unchanged.
    """
    total = None
    for col in moe_cols:
        term = pl.col(col).pow(2)
        total = term if total is None else total + term
    assert total is not None, "moe_sum needs at least one column"
    if estimates is None:
        return total.sqrt()
    if len(estimates) != len(moe_cols):
        raise ValueError(
            f"moe_sum: {len(estimates)} estimate column(s) for "
            f"{len(moe_cols)} margin column(s) - they must be parallel"
        )
    is_zero = [pl.col(e) == 0 for e in estimates]
    nonzero_sq = None
    for zero, col in zip(is_zero, moe_cols):
        term = pl.when(zero).then(0.0).otherwise(pl.col(col).pow(2))
        nonzero_sq = term if nonzero_sq is None else nonzero_sq + term
    # max_horizontal ignores NULLs, so this is the largest margin among the
    # zero-estimate cells, or NULL when no member estimate is zero.
    largest_zero = pl.max_horizontal(
        [pl.when(zero).then(pl.col(col)) for zero, col in zip(is_zero, moe_cols)]
    )
    any_null_moe = pl.any_horizontal([pl.col(col).is_null() for col in moe_cols])
    return (
        pl.when(any_null_moe)
        .then(None)
        .otherwise((nonzero_sq + largest_zero.fill_null(0.0).pow(2)).sqrt())
    )


def moe_boundary_proportion(den: pl.Expr, avg_weight: float) -> pl.Expr:
    """Census model MOE for a percentage estimated at exactly 0% or 100%.

    ``R = min(2.3 * AW / Y, 0.5)``, ``SE = sqrt(R * (1 - R) * AW / Y)``,
    ``MOE = 1.645 * SE``, with ``Y`` the rate's denominator (the base of the
    percentage) and ``AW`` the state's average weight for the vintage
    (``ACS5_AVERAGE_PERSON_WEIGHT_GA``). The same margin serves 0% and
    100%. Source: ACS *Design and Methodology* ch. 12 (Variance Estimation,
    the model for zero estimates and 0%/100% percentages) and the ACS
    *Variance Replicate Estimates* documentation, whose worked example (New
    Mexico, AW 13, Y 6,000) gives 0.5% (0.00539 as a proportion).

    Returns a proportion (0-1 scale), NULL when the denominator is NULL or
    not positive. Very small bases hit the 0.5 cap and exceed 1.0 below
    about 13 people at AW 19 - the callers' ``null_moe_over_one`` mask
    NULLs those, where the Census caps its published margin at 100 points.
    """
    y = den.cast(pl.Float64)
    r = (BOUNDARY_EXPECTED_CASES * avg_weight / y).clip(upper_bound=BOUNDARY_RATE_CAP)
    moe = Z_90 * (r * (1.0 - r) * avg_weight / y).sqrt()
    return pl.when(y.is_null() | (y <= 0)).then(None).otherwise(moe)


def moe_ratio(
    num: pl.Expr,
    den: pl.Expr,
    moe_num: pl.Expr,
    moe_den: pl.Expr,
    *,
    avg_weight: float,
) -> pl.Expr:
    """MOE of a derived proportion p = num/den (ACS handbook formula).

    **Boundary rows (p exactly 0 or 1) use the Census model, not the
    formula.** When ``num == 0`` or ``num == den`` (``den > 0``, both
    component margins present) the margin is ``moe_boundary_proportion(den,
    avg_weight)``. The Census computes published rate margins from 80
    replicate weights; at a zero numerator every replicate is zero too, so
    it substitutes a model for 0% and 100% estimates (ACS *Design and
    Methodology* ch. 12; *Variance Replicate Estimates* documentation). The
    approximation below cannot see that: at p = 0 it returns ``MOE_num /
    den`` (the published zero-cell count margin over the base), about HALF
    the width of the Census's own published margin (median ours / published
    0.476 on the 2024 S2701 percent-uninsured tract 0%/100% cells), while
    the model reproduces the published 0%/100% margins to their 0.1-point
    rounding (median ratio 1.000 in 2020 and 2024, tracts and counties).
    Interior rows already match the published margins (median ratio 1.005
    tracts, 1.011 counties) and keep the approximation unchanged (verified
    against S2701 only). ``avg_weight`` is required and keyword-only so
    every caller must pin its vintage's weight
    (``ACS5_AVERAGE_PERSON_WEIGHT_GA[vintage]``). A NULL component margin
    still yields a NULL rate margin on every row, boundary or not (a
    controlled or masked component never gains a fabricated margin).

    **Interior rows (0 < p < 1).** ``MOE_p = sqrt(MOE_num^2 - p^2 *
    MOE_den^2) / den``, falling back to the ``+`` form ``sqrt(MOE_num^2 +
    p^2 * MOE_den^2) / den`` whenever the radicand is NOT positive. A
    negative radicand is the Census-documented fallback case; a radicand of
    exactly zero (equal margins at p = 1) is now a boundary row. Returns
    NULL when the denominator is NULL/zero. Callers NULL any result > 1 as
    known-bad (a 90%% half-width wider than the whole [0,1] scale).

    The interior branch is decided on the EXACT product form of the
    condition, ``MOE_num * den <= num * MOE_den`` (algebraically ``radicand
    <= 0`` for non-negative inputs), not on the rounded Float64 radicand:
    ``a^2 - (n/d)^2 * b^2`` lands on either side of zero when the true
    radicand is zero (e.g. n=9, a=9, d=21, b=21 evaluates to +1e-15), which
    let two poverty tract cells run the subtraction form and serve ~1e-08
    margins. Integer products below 2^53 are exact in Float64, so the
    comparison is exact for published ACS counts (max product ~2e11); for
    already-derived Float64 margins (``moe_sum`` output) it is at worst as
    accurate as the radicand and never less.
    """
    p = num / den
    fallback = (moe_num.pow(2) + p.pow(2) * moe_den.pow(2)).sqrt() / den
    primary = (moe_num.pow(2) - p.pow(2) * moe_den.pow(2)).sqrt() / den
    boundary = moe_boundary_proportion(den, avg_weight)
    return (
        pl.when(den.is_null() | (den == 0))
        .then(None)
        .when(moe_num.is_null() | moe_den.is_null())
        .then(None)
        .when((den > 0) & ((num == 0) | (num == den)))
        .then(boundary)
        .when((moe_num * den) <= (num * moe_den))
        .then(fallback)
        .otherwise(primary)
    )


def average_weight_sql(year_col: str = "year") -> str:
    """SQL ``CASE`` mapping a vintage column to its pinned GA average weight.

    For contract quality checks that re-derive a rate margin in SQL, so the
    check reads the same pinned table as the transform (an unpinned year
    yields NULL, but the transform already raised on it).
    """
    whens = " ".join(
        f"WHEN {vintage} THEN {weight}"
        for vintage, weight in sorted(ACS5_AVERAGE_PERSON_WEIGHT_GA.items())
    )
    return f"(CASE {year_col} {whens} END)"


def moe_boundary_proportion_sql(den_sql: str, year_col: str = "year") -> str:
    """SQL twin of ``moe_boundary_proportion`` (AW via ``average_weight_sql``).

    ``den_sql`` is the denominator column/expression; the caller guards it
    to be positive. Used by the ``*_rate_moe_reconciles_with_components``
    quality checks so the SQL boundary branch cannot drift from the helper.
    """
    aw = average_weight_sql(year_col)
    y = f"CAST({den_sql} AS DOUBLE)"
    r = f"LEAST({BOUNDARY_EXPECTED_CASES} * {aw} / {y}, {BOUNDARY_RATE_CAP})"
    return f"({Z_90} * SQRT({r} * (1 - {r}) * {aw} / {y}))"


def null_moe_over_one(
    df: pl.DataFrame,
    columns: list[str],
    manifest,  # noqa: ANN001
    year: int,
) -> pl.DataFrame:
    """NULL derived proportion-MOEs above 1.0 (known-bad; §4b) + record masks."""
    for col in columns:
        count = df.filter(pl.col(col) > 1.0).height
        if count:
            df = df.with_columns(
                pl.when(pl.col(col) > 1.0).then(None).otherwise(pl.col(col)).alias(col)
            )
            manifest.record_masked(
                col,
                count,
                "derived proportion MOE exceeds 1.0 (degenerate small-sample cell)",
                years=[year],
            )
    return df
