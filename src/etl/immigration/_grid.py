"""Complete-grid helpers shared by every immigration topic.

The domain's gold shape (``src/etl/immigration/CLAUDE.md``, "Gold shape") is a
**full cross product** at state grain - every categorical carries an ``all``
total and an empty cell is a row, not a gap - and a **complete 159-county
grid** at county grain. These helpers build that shape the same way for every
topic that uses it: the ``deportation_data`` (ICE / EOIR) transforms, through
``deportation_data/_shared.py``, which re-exports them unchanged, and the
``dol_oflc`` work-visa transforms, which import them from here.

- :func:`cube_aggregate` - aggregate over every subset of the categoricals,
  filling the rest with ``all`` (the marginal cross product);
- :func:`complete_grid` - cross-join a time frame with every categorical's
  value list (and, at county grain, the 159 counties);
- :func:`fill_grid` - left-join the aggregates onto the grid; empty count
  cells become 0, and an aggregate outside the grid raises;
- :func:`georgia_county_fips` - the 159 Georgia county FIPS codes from the
  global counties dimension.

Nothing here reads a topic's columns or applies disclosure control; the
suppression helpers stay in ``deportation_data/_shared.py``.
"""

from __future__ import annotations

import itertools

import polars as pl

from src.utils.crosswalks import load_counties_dimension

#: The total token every categorical uses for its ``all`` row (``month``,
#: ``demographic``, ``case_status``, ...).
ALL = "all"


def cube_aggregate(
    df: pl.DataFrame,
    fixed_keys: list[str],
    cube_cols: list[str],
    aggs: list[pl.Expr],
) -> pl.DataFrame:
    """Aggregate over every subset of ``cube_cols``, filling the rest with `all`.

    Produces the full marginal cross product: for k cube columns, 2**k
    group-bys concatenated. ``month`` belongs in ``cube_cols`` at state grain
    (so the `all` month row is the annual total). Rows whose cube-column value
    is NULL (e.g. `Unknown` gender) contribute to the `all` marginal only.
    """
    parts: list[pl.DataFrame] = []
    for r in range(len(cube_cols) + 1):
        for subset in itertools.combinations(cube_cols, r):
            keep = list(subset)
            drop = [c for c in cube_cols if c not in keep]
            sub = df
            if keep:
                sub = sub.filter(
                    pl.all_horizontal([pl.col(c).is_not_null() for c in keep])
                )
            grouped = sub.group_by(fixed_keys + keep, maintain_order=False).agg(aggs)
            grouped = grouped.with_columns([pl.lit(ALL).alias(c) for c in drop])
            parts.append(
                grouped.select(
                    fixed_keys + cube_cols + [a.meta.output_name() for a in aggs]
                )
            )
    return pl.concat(parts, how="vertical_relaxed")


def georgia_county_fips() -> list[str]:
    """All 159 Georgia county FIPS codes from the global counties dimension."""
    return sorted(load_counties_dimension()["county_fips"].to_list())


def complete_grid(
    time_frame: pl.DataFrame,
    categorical_values: dict[str, list[str]],
    county_fips: list[str] | None = None,
) -> pl.DataFrame:
    """Cross-join a time frame with every categorical's value list (and counties).

    ``categorical_values`` maps each categorical column (including
    ``demographic``) to the values it takes at this grain — the full list
    (with `all`) at state grain, `['all']` for a pinned county-grain column.
    """
    grid = time_frame
    if county_fips is not None:
        grid = grid.join(
            pl.DataFrame({"county_fips": county_fips}, schema={"county_fips": pl.Utf8}),
            how="cross",
        )
    for col, values in categorical_values.items():
        grid = grid.join(
            pl.DataFrame({col: values}, schema={col: pl.Utf8}), how="cross"
        )
    return grid


def fill_grid(
    grid: pl.DataFrame,
    aggregated: pl.DataFrame,
    keys: list[str],
    zero_cols: list[str],
) -> pl.DataFrame:
    """Left-join aggregates onto the grid; empty count/sum cells become 0.

    Raises if the aggregate carries a key combination the grid does not — a
    value outside the declared vocabulary would otherwise vanish silently.
    """
    orphans = aggregated.join(grid, on=keys, how="anti")
    if orphans.height:
        sample = orphans.select(keys).head(5).to_dicts()
        raise ValueError(
            f"{orphans.height} aggregated cell(s) fall outside the grid (vocabulary or "
            f"time-frame mismatch); first few: {sample}"
        )
    out = grid.join(aggregated, on=keys, how="left")
    return out.with_columns(
        [pl.col(c).fill_null(0) for c in zero_cols if c in out.columns]
    )
