"""Shared machinery for the DOL OFLC wage-offer topics.

``h2a_wage_offers``, ``h2b_wage_offers`` and ``h1b_wage_offers`` publish the
wage employers offered on the Georgia applications DOL certified - a price,
which data-cleaning-standards §2a keeps out of the count tables
(``h2a_certifications`` / ``h2b_certifications`` / ``h1b_lca_positions``): the
key-metric choice between a wage and positions certified would be arbitrary,
the summary needs "and", the wage covers only certified applications paid in
one unit and does not sum across a breakdown, and no serving surface charts a
second headline metric. Each wage topic reads the SAME Georgia application rows
as its count sibling, through the sibling's ``prepare_applications(...,
extra_columns=...)``, so county placement, dedup and every pin are shared.

What is common, and lives here:

- **Positions as the unit.** Every certified application is expanded to one row
  per certified position (``expand_positions``), so an average is weighted by
  positions and a median is the wage of the median certified position; the
  number of positions is the statistic's N (``metric_component: denominator``)
  and the distinct applications its application count.
- **The gold shape** (``build_wage_gold``): state rows ``year`` x one occupation
  categorical (full cross with ``all``), and the complete 159-county x year grid
  with the categorical pinned to ``all`` - the same shape as the count topics.
  Counts are zero-filled; the wage is NULL exactly where the N is 0.
- **Quality checks** (``wage_quality_checks``): complete grids, no year gaps,
  counts never NULL, wage NULL iff N = 0, N partitions over the categorical,
  county N reconciles to the state N, the Georgia totals and wage pinned per
  year, and the ``all`` wage consistent with its parts (a weighted mean of the
  part averages; a median between the part medians) and, in years where every
  position has a county, with the 159 county wages in the same way.
- **County placement prose** (``placement_in_table``,
  ``county_placement_prose``): the sibling's placement rule, with its counts
  attributed to the sibling's own applications and this table's counts added.

Nothing here reads bronze or decides a topic's unit, bounds or statuses.
"""

from __future__ import annotations

from collections.abc import Sequence

import polars as pl

from src.etl.immigration._grid import (
    ALL,
    complete_grid,
    cube_aggregate,
    fill_grid,
    georgia_county_fips,
)
from src.etl.immigration.dol_oflc._oflc_shared import (
    address_column_prose,
    county_override_column_prose,
)

N_COUNTIES = 159

#: The statistics a wage topic can publish over its expanded positions.
MEAN = "mean"
MEDIAN = "median"


def expand_positions(
    apps: pl.DataFrame, wage_col: str, weight_col: str, app_col: str
) -> pl.DataFrame:
    """One row per certified position: the application's wage, repeated.

    ``weight_col`` must be a non-negative integer (positions certified);
    applications with 0 positions drop out. ``app_col`` identifies the
    application so a cell can count distinct applications.
    """
    bad = apps.filter(pl.col(weight_col).is_null() | (pl.col(weight_col) < 0))
    if bad.height:
        raise ValueError(f"{bad.height} application(s) with a NULL/negative weight")
    if app_col not in apps.columns:
        raise ValueError(f"missing application id column {app_col!r}")
    return (
        apps.filter(pl.col(weight_col) > 0)
        .with_columns(pl.col(wage_col).repeat_by(pl.col(weight_col)))
        .explode(wage_col)
        .drop(weight_col)
    )


def wage_aggs(
    stat: str, wage_col: str, app_col: str, wage_name: str, n_name: str, apps_name: str
) -> list[pl.Expr]:
    """The cell aggregation over expanded positions: wage statistic, N, apps.

    The statistic is taken over whole cents (every offer is a dollars-and-cents
    figure) and rounded half UP to the cent, so an exact half-cent (17.065)
    publishes as 17.07 and the result does not depend on the order floats
    are summed in.
    """
    cents = (pl.col(wage_col) * 100).round(0).cast(pl.Int64)
    if stat == MEAN:
        wage = cents.mean()
    elif stat == MEDIAN:
        wage = cents.median()
    else:
        raise ValueError(f"unknown statistic {stat!r}")
    return [
        # round(2) only canonicalizes the float (x / 100 can land a hair off).
        ((wage + 0.5).floor() / 100).round(2).cast(pl.Float64).alias(wage_name),
        pl.len().cast(pl.Int64).alias(n_name),
        pl.col(app_col).n_unique().cast(pl.Int64).alias(apps_name),
    ]


def build_wage_gold(
    positions: pl.DataFrame,
    years: Sequence[int],
    categorical: str,
    values: Sequence[str],
    aggs: list[pl.Expr],
    count_cols: Sequence[str],
) -> pl.DataFrame:
    """State (year x categorical, full cross) + county (159-county grid) rows.

    ``positions`` has one row per certified position with ``year``,
    ``county_fips`` (NULL = unplaced: state grain only) and ``categorical``.
    Count columns are zero-filled; the wage stays NULL on an empty cell.
    Returns both grains with ``county_fips`` and ``detail_level``.
    """
    year_frame = pl.DataFrame({"year": list(years)}, schema={"year": pl.Int32})
    cube = cube_aggregate(positions, ["year"], [categorical], aggs)
    state = fill_grid(
        complete_grid(year_frame, {categorical: list(values)}),
        cube,
        ["year", categorical],
        zero_cols=list(count_cols),
    ).with_columns(
        pl.lit(None).cast(pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )
    placed = positions.filter(pl.col("county_fips").is_not_null())
    county_agg = (
        placed.group_by("year", "county_fips")
        .agg(aggs)
        .with_columns(pl.lit(ALL).alias(categorical))
    )
    county = fill_grid(
        complete_grid(
            year_frame, {categorical: [ALL]}, county_fips=georgia_county_fips()
        ),
        county_agg,
        ["year", "county_fips", categorical],
        zero_cols=list(count_cols),
    ).with_columns(pl.lit("county").alias("detail_level"))
    return pl.concat([state, county], how="diagonal_relaxed")


def _values_sql(rows: dict[int, tuple]) -> str:
    return ", ".join(
        f"({y}, {', '.join(str(v) for v in vals)})" for y, vals in sorted(rows.items())
    )


def wage_quality_checks(
    *,
    categorical: str,
    n_parts: int,
    wage_col: str,
    n_col: str,
    apps_col: str,
    stat: str,
    state_pins: dict[int, tuple[float, int, int]],
    unplaced: dict[int, tuple[int, int]],
    wage_bounds: tuple[float, float],
    wage_label: str,
) -> list[dict]:
    """The §15b invariants every wage topic shares (see the module docstring).

    ``state_pins``: year -> (Georgia wage, N, applications) on the all-'all'
    state row. ``unplaced``: year -> (N, applications) with no county.
    ``wage_bounds``: the plausible range for any published cell's wage.
    """
    cells_per_year = n_parts + 1
    lo, hi = wage_bounds
    pins = _values_sql(state_pins)
    gaps = _values_sql({y: unplaced.get(y, (0, 0)) for y in state_pins})
    if stat == MEAN:
        parts_rule = (
            "the 'all' average equals the position-weighted average of its "
            "parts' averages, to within 1 cent (each is rounded to cents)"
        )
        parts_sql = "ABS(t_w - pwn / pn) > 0.0101"
        county_rule = (
            "the Georgia average equals the position-weighted average of the "
            "159 county averages, to within 1 cent"
        )
        county_sql = "ABS(s_w - cwn / cn) > 0.0101"
    else:
        parts_rule = (
            "the 'all' median lies between the smallest and largest median of "
            "its parts (a median of pooled groups cannot fall outside them)"
        )
        parts_sql = "t_w < pmin - 0.005 OR t_w > pmax + 0.005"
        county_rule = (
            "the Georgia median lies between the smallest and largest county median"
        )
        county_sql = "s_w < cmin - 0.005 OR s_w > cmax + 0.005"
    return [
        {
            "name": "grids_complete_every_year",
            "description": (
                f"Structural: every year carries {cells_per_year} state rows (each "
                f"{categorical} value and 'all') and {N_COUNTIES} county rows, one "
                "per Georgia county; a missing row would read as 'not reported'."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                "COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS s, "
                "COUNT(county_fips) AS c, COUNT(DISTINCT county_fips) AS dc "
                "FROM {object} GROUP BY year) "
                f"WHERE s <> {cells_per_year} OR c <> {N_COUNTIES} "
                f"OR dc <> {N_COUNTIES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_rows_categorical_all",
            "description": (
                f"County rows are totals: {categorical} is 'all' on every county row."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND "
                f"{categorical} <> '{ALL}'"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_year_gaps",
            "description": "Structural: the covered fiscal years are contiguous.",
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT COUNT(DISTINCT year) AS n, "
                "MIN(year) AS lo, MAX(year) AS hi FROM {object}) "
                "WHERE n <> hi - lo + 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "counts_never_null",
            "description": (
                f"{n_col} and {apps_col} are published on every row; an empty "
                "cell is a real zero."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {n_col} IS NULL OR "
                f"{apps_col} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "wage_null_exactly_when_no_positions",
            "description": (
                f"{wage_col} is NULL exactly where {n_col} is 0 (no certified "
                f"position in the cell has {wage_label}), and a cell with "
                "positions has at least one application and no more applications "
                "than positions."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE ({wage_col} IS NULL) <> "
                f"({n_col} = 0) OR ({n_col} = 0) <> ({apps_col} = 0) OR "
                f"{apps_col} > {n_col}"
            ),
            "mustBe": 0,
        },
        {
            "name": "wage_within_plausible_range",
            "description": (
                f"Every published {wage_col} lies in [{lo:,.2f}, {hi:,.2f}] "
                f"({wage_label}): below the floor is impossible for a certified "
                "job (the source values below it are excluded before the "
                "statistic), and above the ceiling no Georgia cell has ever been."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {wage_col} < {lo} OR "
                f"{wage_col} > {hi}"
            ),
            "mustBe": 0,
        },
        {
            "name": f"{categorical}_counts_sum_to_all",
            "description": (
                f"State rows: for every year the {categorical} = 'all' row's "
                f"{n_col} and {apps_col} equal the sums of its {n_parts} parts "
                "(each application has exactly one value)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                f"MAX(CASE WHEN {categorical} = '{ALL}' THEN {n_col} END) AS tn, "
                f"SUM(CASE WHEN {categorical} <> '{ALL}' THEN {n_col} END) AS pn, "
                f"MAX(CASE WHEN {categorical} = '{ALL}' THEN {apps_col} END) AS ta, "
                f"SUM(CASE WHEN {categorical} <> '{ALL}' THEN {apps_col} END) AS pa, "
                f"COUNT(CASE WHEN {categorical} <> '{ALL}' THEN 1 END) AS k "
                "FROM {object} WHERE county_fips IS NULL GROUP BY year) "
                f"WHERE k <> {n_parts} OR tn <> pn OR ta <> pa"
            ),
            "mustBe": 0,
        },
        {
            "name": f"{categorical}_wage_consistent_with_parts",
            "description": (
                f"State rows: for every year with positions, {parts_rule}."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                f"MAX(CASE WHEN c = '{ALL}' THEN w END) AS t_w, "
                f"MAX(CASE WHEN c = '{ALL}' THEN n END) AS t_n, "
                f"SUM(CASE WHEN c <> '{ALL}' THEN w * n END) AS pwn, "
                f"SUM(CASE WHEN c <> '{ALL}' THEN n END) AS pn, "
                f"MIN(CASE WHEN c <> '{ALL}' AND n > 0 THEN w END) AS pmin, "
                f"MAX(CASE WHEN c <> '{ALL}' AND n > 0 THEN w END) AS pmax "
                f"FROM (SELECT year, {categorical} AS c, {wage_col} AS w, {n_col} "
                "AS n FROM {object} WHERE county_fips IS NULL) GROUP BY year) "
                f"WHERE t_n > 0 AND ({parts_sql})"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_positions_reconcile_to_state",
            "description": (
                f"Per year, the state {n_col} and {apps_col} minus the sums over "
                "the 159 county rows equal the certified positions and "
                "applications no county could be assigned to (state grain only). "
                "Each application is placed once, at its first worksite."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                f"MAX(CASE WHEN county_fips IS NULL THEN {n_col} END) - "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN {n_col} END) AS dn, "
                f"MAX(CASE WHEN county_fips IS NULL THEN {apps_col} END) - "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN {apps_col} END) AS da "
                f"FROM {{object}} WHERE {categorical} = '{ALL}' GROUP BY year) AS t "
                f"JOIN (VALUES {gaps}) AS e(year, n, a) ON t.year = e.year "
                "WHERE dn <> e.n OR da <> e.a"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_wage_consistent_with_state",
            "description": (
                f"In every year in which every certified position has a county "
                f"(none at state grain only), {county_rule}: the county rows and "
                "the Georgia row are computed separately, and this ties them. "
                "Years with unplaced positions are skipped - those positions "
                "are in the Georgia figure only."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                "MAX(CASE WHEN county_fips IS NULL THEN w END) AS s_w, "
                "SUM(CASE WHEN county_fips IS NOT NULL THEN w * n END) AS cwn, "
                "SUM(CASE WHEN county_fips IS NOT NULL THEN n END) AS cn, "
                "MIN(CASE WHEN county_fips IS NOT NULL AND n > 0 THEN w END) "
                "AS cmin, "
                "MAX(CASE WHEN county_fips IS NOT NULL AND n > 0 THEN w END) "
                "AS cmax "
                f"FROM (SELECT year, county_fips, {wage_col} AS w, {n_col} AS n "
                f"FROM {{object}} WHERE {categorical} = '{ALL}') GROUP BY year) "
                f"AS t JOIN (VALUES {gaps}) AS e(year, n, a) ON t.year = e.year "
                f"WHERE e.n = 0 AND cn > 0 AND ({county_sql})"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_totals_pinned",
            "description": (
                f"The Georgia row (state, {categorical} 'all') of every year "
                f"equals the pinned {wage_col} (to the cent), {n_col} and "
                f"{apps_col}, with no other year: "
                + "; ".join(
                    f"FY{y} {w:,.2f} over {n:,} positions / {a:,} applications"
                    for y, (w, n, a) in sorted(state_pins.items())
                )
                + "."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT e.year IS NULL AS extra, g.w IS NULL "
                "AS missing, ABS(g.w - e.w) > 0.005 OR g.n <> e.n OR g.a <> e.a AS "
                f"differs FROM (VALUES {pins}) AS e(year, w, n, a) FULL OUTER JOIN "
                f"(SELECT year, {wage_col} AS w, {n_col} AS n, {apps_col} AS a FROM "
                f"{{object}} WHERE county_fips IS NULL AND {categorical} = '{ALL}') "
                "AS g ON e.year = g.year) WHERE extra OR missing OR differs"
            ),
            "mustBe": 0,
        },
    ]


def state_summary(gold: pl.DataFrame, categorical: str, cols: Sequence[str]) -> dict:
    """Per year, the Georgia (all-'all' state) row's values, for pins and prose."""
    rows = gold.filter(
        pl.col("county_fips").is_null() & (pl.col(categorical) == ALL)
    ).sort("year")
    return {
        int(r["year"]): tuple(r[c] for c in cols) for r in rows.iter_rows(named=True)
    }


# =============================================================================
# County placement prose (the sibling's rule; this table's counts)
# =============================================================================

#: The sibling prose's pointer to "limitations" - the sibling's own, not ours.
_SEE_LIMITATIONS = "(see limitations)"


def _count(n: int, noun: str) -> str:
    return f"{n:,} {noun}" + ("" if n == 1 else "s")


def placement_in_table(
    facts: dict, kept: pl.DataFrame, case_col: str
) -> dict[str, dict[str, int]]:
    """How many of THIS table's applications each placement rule moved.

    The sibling's placement facts count over all of its Georgia applications
    (every case status); the per-case lists (address overrides, ZIP-rule
    overrides, ZIP-rule known conflicts) are matched to ``kept`` on
    (fiscal year, case number). Blank-county fills carry no per-case list and
    are not counted here.
    """
    keys = set(zip(kept["year"].to_list(), kept[case_col].to_list(), strict=True))

    def tally(rows: list[dict]) -> dict[str, int]:
        hit = [r for r in rows if (int(r["fiscal_year"]), r["case_number"]) in keys]
        return {
            "applications": len(hit),
            "positions_certified": sum(int(r["positions_certified"]) for r in hit),
        }

    overrides = facts["county_overrides"]
    return {
        "address_overrides": tally(facts["address_placement"]["overrides"]),
        "zip_overrides": tally(overrides["overrides"]),
        "zip_known_conflicts": tally(overrides["known_conflicts"]),
    }


def county_placement_prose(
    sibling_name: str,
    facts: dict,
    placement: dict[str, dict[str, int]],
    noun: str = "application",
) -> str:
    """The ``county_fips`` placement sentences, every count attributed.

    The sibling's rule prose is quoted with its counts marked as the
    sibling's (over all of its Georgia applications, every case status), its
    "see limitations" pointed at the sibling's limitations, and this table's
    own counts (``placement_in_table``) added.
    """
    rule = (
        address_column_prose(facts["address_placement"], noun)
        + " "
        + county_override_column_prose(facts["county_overrides"], noun)
    )
    if _SEE_LIMITATIONS not in rule:
        raise ValueError(f"placement prose changed; no {_SEE_LIMITATIONS!r}: {rule}")
    rule = rule.replace(_SEE_LIMITATIONS, f"(see {sibling_name}' limitations)")
    a, z, k = (
        placement[key]["applications"]
        for key in ("address_overrides", "zip_overrides", "zip_known_conflicts")
    )
    return (
        f"County placement follows {sibling_name}; the counts in the next "
        f"sentences are that topic's, over all of its Georgia {noun}s of every "
        f"case status. {rule} "
        f"Of the {noun}s in this table, the address replaced DOL's county on "
        f"{_count(a, noun)} and the ZIP rule on {_count(z, noun)}; "
        f"{_count(k, noun)} failing the ZIP test keep DOL's county. A county DOL "
        "left blank is filled from the address or, failing that, the ZIP's "
        "population-dominant county; one neither can place counts in the "
        "statewide rows only."
    )


# =============================================================================
# Selecting the wage rows (certified, in one pay unit, inside the §4b floor)
# =============================================================================


def select_wage_applications(
    apps: pl.DataFrame,
    manifest,
    *,
    wage_raw_col: str,
    unit_col: str,
    unit: str,
    floor: float,
    floor_reason: str,
    extra_masks: Sequence[tuple[str, pl.Expr]] = (),
    expected: dict[int, tuple[int, int, int, int]],
    weight_col: str = "_certified",
    hourly_like_max: float | None = None,
) -> tuple[pl.DataFrame, dict]:
    """The applications whose wage enters the statistic, with ``_wage`` parsed.

    Keeps applications with at least one certified position (``weight_col`` >
    0), whose pay unit is exactly ``unit``, and whose wage is at least
    ``floor`` (and passes every ``extra_masks`` test, given as (reason,
    expression-true-means-invalid)). A certified in-unit application with an
    unparseable or blank wage stops the run. Every exclusion is recorded on
    the manifest (``record_filtered``) and pinned per year in ``expected``:
    year -> (other-unit applications, their positions, masked applications,
    their positions). Returns the kept rows and a per-year facts record;
    with ``hourly_like_max``, it also splits the other-unit rows into those
    whose wage is at most that (an hourly rate typed under another unit) and
    the rest (a genuine wage in that unit).
    """
    certified = apps.filter(pl.col(weight_col) > 0)
    for year, n in (
        apps.filter(pl.col(weight_col) <= 0).group_by("year").len().iter_rows()
    ):
        manifest.record_filtered(
            int(year), int(n), "no certified position (no wage offer to average)"
        )
    unit_key = pl.col(unit_col).str.strip_chars()
    other_unit = certified.filter(unit_key.ne_missing(unit))
    in_unit = certified.filter(unit_key == unit).with_columns(
        _parse_wage(wage_raw_col).alias("_wage")
    )
    bad = in_unit.filter(pl.col("_wage").is_null())
    if bad.height:
        raise ValueError(
            f"{bad.height} certified application(s) paid per {unit} with an "
            f"unparseable or blank {wage_raw_col}: "
            f"{bad.select('year', wage_raw_col).head(5).to_dicts()}"
        )
    masks = [(floor_reason, pl.col("_wage") < floor), *extra_masks]
    invalid = pl.any_horizontal([expr for _, expr in masks])
    masked = in_unit.filter(invalid)
    kept = in_unit.filter(~invalid)

    def per_year(frame: pl.DataFrame) -> dict[int, tuple[int, int]]:
        return {
            int(y): (int(a), int(p))
            for y, a, p in frame.group_by("year")
            .agg(pl.len(), pl.col(weight_col).sum())
            .iter_rows()
        }

    unit_by_year, masked_by_year = per_year(other_unit), per_year(masked)
    years = sorted({int(y) for y in apps["year"].unique().to_list()})
    observed = {
        y: (*unit_by_year.get(y, (0, 0)), *masked_by_year.get(y, (0, 0))) for y in years
    }
    expected_full = {y: expected.get(y, (0, 0, 0, 0)) for y in years}
    if observed != expected_full:
        raise ValueError(
            "excluded wage rows per year (other-unit apps, positions, masked apps, "
            f"positions) {observed} != pinned {expected_full}"
        )
    for y, (a, _) in unit_by_year.items():
        manifest.record_filtered(
            y, a, f"certified, but the wage is stated per another unit than {unit}"
        )
    for reason, expr in masks:
        for y, n in masked.filter(expr).group_by("year").len().iter_rows():
            manifest.record_filtered(int(y), int(n), f"§4b: {reason}")
    facts = {
        "by_year": {
            str(y): {
                "certified_applications": int(
                    certified.filter(pl.col("year") == y).height
                ),
                "certified_positions": int(
                    certified.filter(pl.col("year") == y)[weight_col].sum()
                ),
                "other_unit_applications": observed[y][0],
                "other_unit_positions": observed[y][1],
                "masked_applications": observed[y][2],
                "masked_positions": observed[y][3],
            }
            for y in years
        },
        "other_units": [
            {
                "fiscal_year": int(y),
                "unit": u,
                "applications": int(a),
                "positions": int(p),
                "min_wage": mn,
                "max_wage": mx,
            }
            for y, u, a, p, mn, mx in other_unit.with_columns(
                _parse_wage(wage_raw_col).alias("_w")
            )
            .group_by("year", unit_key.alias("unit"))
            .agg(
                pl.len(),
                pl.col(weight_col).sum(),
                pl.col("_w").min().alias("_min"),
                pl.col("_w").max().alias("_max"),
            )
            .sort("year", "unit")
            .iter_rows()
        ],
        "masks": {reason: masked.filter(expr).height for reason, expr in masks},
        "masked_rows": [
            {
                "fiscal_year": int(r["year"]),
                "wage": r["_wage"],
                "positions": int(r[weight_col]),
            }
            for r in masked.sort("year", "_wage").iter_rows(named=True)
        ],
        "kept_wage_range": {
            str(y): [float(mn), float(mx)]
            for y, mn, mx in kept.group_by("year")
            .agg(
                pl.col("_wage").min().alias("_min"), pl.col("_wage").max().alias("_max")
            )
            .sort("year")
            .iter_rows()
        },
    }
    if hourly_like_max is not None:
        wage = _parse_wage(wage_raw_col)
        split = {}
        for name, cond in (
            ("hourly_like", wage <= hourly_like_max),
            ("genuine_unit", wage > hourly_like_max),
        ):
            part = other_unit.filter(cond)
            split[name] = {
                "applications": part.height,
                "positions": int(part[weight_col].sum()),
                "min_wage": part.select(wage.min()).item() if part.height else None,
                "max_wage": part.select(wage.max()).item() if part.height else None,
            }
        facts["other_unit_split"] = {"hourly_like_max": hourly_like_max, **split}
    return kept, facts


def _parse_wage(col: str) -> pl.Expr:
    """A wage string -> Float64 (``$``, ``,`` and blanks tolerated)."""
    return (
        pl.col(col)
        .cast(pl.Utf8)
        .str.strip_chars()
        .str.replace_all(r"[$,]", "")
        .cast(pl.Float64, strict=False)
    )


def demote_unpublished_categoricals(manifest, published: Sequence[str]) -> None:
    """Move the sibling's categorical records that this topic does not publish.

    The sibling's ``prepare_applications`` records every categorical it maps;
    one used here only as a filter (``case_status``) or not at all would read
    to a reviewer as a gold column. They move to a note, verbatim.
    """
    moved = {
        name: mapping.to_dict()
        for name, mapping in manifest.categorical_mappings.items()
        if name not in published
    }
    for name in moved:
        del manifest.categorical_mappings[name]
    if moved:
        manifest.add_note("sibling_categoricals_not_published", moved)


# =============================================================================
# The partial last year: how the October-June window compares with full years
# =============================================================================


def partial_window_bias(
    kept: pl.DataFrame,
    stat: str,
    partial_year: int,
    window_end: tuple[int, int],
    *,
    wage_col: str = "_wage",
    weight_col: str = "_certified",
    date_col: str = "_decision_date",
) -> dict:
    """In each COMPLETE year, the statistic over decisions within the partial
    year's window (October 1 through ``window_end`` = (month, day)) minus the
    full-year statistic, Georgia-wide and position-weighted - how far a
    partial year like the last one reads from its eventual full year.
    """
    month, day = window_end
    rows = kept.filter(pl.col("year") != partial_year).with_columns(
        (
            (pl.col(date_col).dt.month() >= 10)
            | (pl.col(date_col).dt.month() < month)
            | (
                (pl.col(date_col).dt.month() == month)
                & (pl.col(date_col).dt.day() <= day)
            )
        ).alias("_in_window")
    )
    if rows[date_col].null_count():
        raise ValueError("a wage row has no decision date")
    positions = expand_positions(
        rows.with_columns(pl.int_range(pl.len()).alias("_app")).select(
            "year", wage_col, weight_col, "_in_window", "_app"
        ),
        wage_col,
        weight_col,
        "_app",
    )
    aggs = wage_aggs(stat, wage_col, "_app", "w", "n", "a")
    full = positions.group_by("year").agg(aggs)
    window = positions.filter(pl.col("_in_window")).group_by("year").agg(aggs)
    joined = full.join(window, on="year", suffix="_window").sort("year")
    by_year = {
        int(r["year"]): {
            "full_year": r["w"],
            "window": r["w_window"],
            "difference": round(r["w_window"] - r["w"], 2),
            "window_share_of_positions": round(r["n_window"] / r["n"], 4),
        }
        for r in joined.iter_rows(named=True)
    }
    diffs = [v["difference"] for v in by_year.values()]
    return {
        "window_end": f"{month:02d}-{day:02d}",
        "by_year": {str(y): v for y, v in by_year.items()},
        "min_difference": min(diffs),
        "max_difference": max(diffs),
    }


def partial_window_prose(bias: dict, stat: str, partial_year: int, fmt) -> str:
    """One sentence: the direction and size of the partial-window difference."""
    lo, hi = bias["min_difference"], bias["max_difference"]
    years = sorted(int(y) for y in bias["by_year"])
    noun = "average" if stat == MEAN else "median"
    span = f"FY{years[0]}-FY{years[-1]}"
    if (lo >= 0 < hi) or (hi <= 0 > lo):
        direction, reads = ("above", "high") if hi > 0 else ("below", "low")
        small, large = sorted((abs(lo), abs(hi)))
        return (
            f"Measured on the complete years {span}, the {noun} over decisions "
            f"from October through the same end date ran {fmt(small)} to "
            f"{fmt(large)} {direction} the full-year {noun} "
            + (
                "(at or " + direction + " it every year)"
                if small == 0
                else "every year"
            )
            + ", so "
            f"FY{partial_year}'s partial figure likely reads {reads} by about that "
            "much."
        )
    return (
        f"Measured on the complete years {span}, the {noun} over decisions from "
        f"October through the same end date ran from {fmt(abs(lo))} below to "
        f"{fmt(hi)} above the full-year {noun}, with no consistent direction."
    )
