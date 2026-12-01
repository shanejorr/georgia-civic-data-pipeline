"""Copy a single-school charter's school rows to its missing district rows.

Georgia's state charter schools report under a 7-digit CAMPUS district
code: the 3-digit charter system (``782`` State Charter Schools, ``783``
State Commission Charter Schools) followed by the campus's 4-digit school
code (``7820620`` for school ``0620``). Each such "district" is one school,
so its district row and its school row describe the same students.

**The gap.** Many GOEWS (formerly GOSA) files publish the school row of a
single-school charter but no district row. It began in 2018 and widened in
the 2024-25 files (e.g. 29 charters in 2025 certified personnel, 24 in 2025
retained students). Without a district row, a district-level query returns
nothing for the charter and a sum over district rows leaves its students
out (2025 retained students: the 24 charters hold 22,007 enrolled and
3,215 retained students, about 8% of the state's 40,740 retained).

**Why copying is safe.** Where a single-school charter does publish a
district row, it equals its school row on every grain key and metric
(survey of every gosa topic's gold, 2026-10-25, published pairs only):
certified personnel composition 18,326 of 18,326 rows over 382
charter-years (compensation and experience 1,078 of 1,078); retained
students 3,375 rows over 375; high school completers 5,490 over 102;
attendance 6,360 over 424; dropout 7-12 4,722 over 323 and 9-12 2,354 over
161; program participation 3,330 over 370; demographic shares 4,440 over
370 except 4 English-learner cells in 2011 (school suppressed, district
published); enrollment by grade 8,434 rows, its other 1,134 district rows
(2023-2025) all NULL padding for grades the school does not serve. Each
consuming transform re-verifies this on its own gold with an authored
quality check (every district row of a single-school charter equals its
school row), so a topic whose published pairs disagree never calls this:
graduation rate (cohort counts differ), the three educator-qualification
topics (FTE differs) and k12_expenditures (per-pupil amounts differ) are
left alone.

**What it does.** For a 7-digit charter district code (``782``/``783``
prefix) in a year from 2018 on that has school rows but no district row,
that has exactly one school in the schools dimension AND exactly one
school in the year's rows (the same school), every school row is copied
to the district level: same ``district_code``, ``school_code`` NULL,
detail level ``district``, every other column (grain and metric) copied
unchanged. The copies are recorded per year on the manifest as derived
rows (count and district codes).

**What it never does.**

* Touch a code that is not a 7-digit 782/783 charter: ``799`` (state
  schools) and ``891`` (Department of Juvenile Justice) have several
  schools and suppressed cells, so their district rows cannot be rebuilt
  from school rows; 3-digit districts and the 7-digit ``799xxxx``
  state-school codes are not charters either.
* Overwrite, extend or duplicate a district row: a code-year with any
  district row is left alone (no partial fill).
* Copy a year before 2018 (:data:`FIRST_DERIVED_YEAR`).

**Row accounting.** Derived rows are gold rows with no bronze row, so they
raise the gold count; the manifest's derived ``filtered`` figure
(``bronze - gold``) shrinks by the same number. Read it with the manifest's
``derived`` events: rows removed = bronze - gold + derived.

Consumers (D-9, 2026-10): the three ``certified_personnel_*`` topics,
``retained_students``, ``high_school_completers``, ``attendance``,
``dropout_rate_7_12``, ``dropout_rate_9_12``, ``enrollment_demographic_shares``,
``enrollment_program_participation`` and ``enrollment_by_grade_level`` (which
also pads each sparse-era copy with NULL rows to the full grade grid). Each
also emits :func:`charter_district_quality_check`.

Usage (one call per consuming transform)::

    from src.etl.education.gosa._charter_district_rows import (
        add_single_school_charter_district_rows,
    )

    combined = add_single_school_charter_district_rows(combined, manifest=manifest)

Call it AFTER district/school code formatting (zero-padding) and BEFORE the
natural-key collision guard and dedup, so the guard sees the copied rows.
The frame must carry a ``detail_level`` column with ``school`` /
``district`` / ``state`` values; the copies get ``school_code`` NULL, which
the transform's geography nulling then leaves as is.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING

import polars as pl

if TYPE_CHECKING:  # pragma: no cover - typing only
    from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# The two charter SYSTEM prefixes of a 7-digit campus district code.
CHARTER_SYSTEM_PREFIXES: tuple[str, ...] = ("782", "783")

# GOEWS began omitting single-school charter district rows in 2018; earlier
# gaps (a handful, see the consuming topics' limitations) are left as is.
FIRST_DERIVED_YEAR: int = 2018

SCHOOLS_DIMENSION_PATH = Path("data/gold/education/_dimensions/schools.parquet")

# Ledger text recorded for every copy (manifest `derived` events).
DERIVED_REASON: str = (
    "single-school charter district row (7-digit 782/783 code) copied from "
    "its one school row: GOEWS published the school rows but no district row"
)


def is_charter_campus_code(col: str = "district_code") -> pl.Expr:
    """True where ``col`` is a 7-digit charter campus district code."""
    return (
        (pl.col(col).str.len_chars() == 7)
        & pl.col(col).str.contains(r"^\d{7}$")
        & pl.col(col).str.slice(0, 3).is_in(CHARTER_SYSTEM_PREFIXES)
    )


def single_school_charter_codes(schools_dim: pl.DataFrame) -> pl.DataFrame:
    """Charter campus codes with exactly one school in the dimension.

    Returns ``district_code`` plus ``dim_school_code`` (that one school).
    """
    return (
        schools_dim.select("district_code", "school_code")
        .unique()
        .filter(is_charter_campus_code())
        .group_by("district_code")
        .agg(
            pl.len().alias("_n_dim"),
            pl.col("school_code").first().alias("dim_school_code"),
        )
        .filter(pl.col("_n_dim") == 1)
        .drop("_n_dim")
    )


def add_single_school_charter_district_rows(
    df: pl.DataFrame,
    *,
    schools_dim: pl.DataFrame | None = None,
    manifest: TransformManifest | None = None,
    detail_col: str = "detail_level",
    year_col: str = "year",
    first_year: int = FIRST_DERIVED_YEAR,
) -> pl.DataFrame:
    """Append district rows copied from a single-school charter's school rows.

    For each (year, 7-digit charter district code) with ``year >=
    first_year``, school rows, no district row, exactly one school in
    ``schools_dim`` and exactly that one school in the year's rows, every
    school row is copied with ``school_code`` NULL and ``detail_col`` =
    ``"district"``. All other rows pass through unchanged and in order; the
    copies are appended at the end.

    Args:
        df: Long fact frame with ``year_col``, ``district_code``,
            ``school_code`` and ``detail_col`` (``school`` / ``district`` /
            ``state``), codes already zero-padded.
        schools_dim: The schools dimension (``district_code``,
            ``school_code``). Read from :data:`SCHOOLS_DIMENSION_PATH` when
            omitted.
        manifest: Optional ``TransformManifest``. When given, each year's
            copies are recorded via ``record_derived`` with
            :data:`DERIVED_REASON` and the district codes.
        detail_col: Detail-level column name.
        year_col: Year column name.
        first_year: First year eligible for a copy.

    Returns:
        ``df`` with the copied district rows appended.

    Raises:
        ValueError: If a required column is missing.
    """
    required = [year_col, "district_code", "school_code", detail_col]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(
            f"add_single_school_charter_district_rows requires columns "
            f"{required}; missing: {missing}"
        )
    if schools_dim is None:
        schools_dim = pl.read_parquet(
            SCHOOLS_DIMENSION_PATH, columns=["district_code", "school_code"]
        )

    dim_codes = single_school_charter_codes(schools_dim)
    school_rows = df.filter(
        (pl.col(detail_col) == "school")
        & (pl.col(year_col) >= first_year)
        & is_charter_campus_code()
    )
    if school_rows.height == 0:
        return df

    district_years = (
        df.filter(pl.col(detail_col) == "district")
        .select(year_col, "district_code")
        .unique()
    )
    # One school in the year's rows, the same one the dimension holds, and
    # no district row of any kind for the code that year.
    eligible = (
        school_rows.group_by(year_col, "district_code")
        .agg(
            pl.col("school_code").n_unique().alias("_n_year"),
            pl.col("school_code").first().alias("_year_school_code"),
        )
        .filter(pl.col("_n_year") == 1)
        .join(dim_codes, on="district_code", how="inner")
        .filter(pl.col("_year_school_code") == pl.col("dim_school_code"))
        .join(district_years, on=[year_col, "district_code"], how="anti")
        .select(year_col, "district_code")
    )
    if eligible.height == 0:
        return df

    copies = (
        school_rows.join(eligible, on=[year_col, "district_code"], how="semi")
        .with_columns(
            pl.lit(None, dtype=df.schema["school_code"]).alias("school_code"),
            pl.lit("district", dtype=df.schema[detail_col]).alias(detail_col),
        )
        .select(df.columns)
    )

    per_year = (
        copies.group_by(year_col)
        .agg(pl.len().alias("n"), pl.col("district_code").unique().sort())
        .sort(year_col)
    )
    for year, count, codes in per_year.iter_rows():
        if manifest is not None:
            manifest.record_derived(int(year), int(count), DERIVED_REASON, codes=codes)
        logger.info(
            "Year %d: copied %d school row(s) to the district level for %d "
            "single-school charter(s): %s",
            year,
            count,
            len(codes),
            ", ".join(codes),
        )
    return pl.concat([df, copies], how="vertical")


def charter_district_quality_check(
    *,
    keys: list[str],
    metrics: list[str],
    float_metrics: list[str] | None = None,
    years_sql: str = "",
    allow_null_padding: bool = False,
    description: str,
) -> dict:
    """Quality check: single-school charter district rows equal school rows.

    Counts, for every (year, 7-digit 782/783 district code) whose rows carry
    exactly one distinct school code, (a) district rows with no school row
    on the same ``keys`` or with any metric different from it, and (b)
    school rows with no district row on the same ``keys`` in a code-year
    that has district rows. Must be 0.

    Args:
        keys: Grain columns other than year / district_code / school_code
            (compared with ``IS NOT DISTINCT FROM``).
        metrics: Every metric column to compare.
        float_metrics: Subset of ``metrics`` compared with a 1e-9 relative
            tolerance (float noise) instead of exact equality.
        years_sql: Optional SQL predicate on ``year`` (e.g. ``"year >=
            2012"``) limiting the years checked.
        allow_null_padding: When True, a district row with no school row is
            allowed if every metric is NULL (a topic whose district rows
            carry NULL rows for cells the school does not publish).
        description: The check description (must say what it tests).
    """
    float_metrics = set(float_metrics or [])

    def differs(m: str) -> str:
        if m in float_metrics:
            return (
                f"((s.{m} IS NULL) <> (d.{m} IS NULL) OR ABS(s.{m} - d.{m}) "
                f"> 1e-9 * GREATEST(1, ABS(d.{m})))"
            )
        return f"s.{m} IS DISTINCT FROM d.{m}"

    key_join = "".join(f" AND s.{k} IS NOT DISTINCT FROM d.{k}" for k in keys)
    year_filter = f" AND {years_sql}" if years_sql else ""
    unmatched = "s.district_code IS NULL"
    if allow_null_padding:
        all_null = " AND ".join(f"d.{m} IS NULL" for m in metrics)
        unmatched = f"(s.district_code IS NULL AND NOT ({all_null}))"
    mismatch = " OR ".join(differs(m) for m in metrics)
    prefixes = ", ".join(f"'{p}'" for p in CHARTER_SYSTEM_PREFIXES)
    query = (
        "WITH codes AS (SELECT year, district_code FROM {object} "
        "WHERE school_code IS NOT NULL AND LENGTH(district_code) = 7 "
        f"AND SUBSTR(district_code, 1, 3) IN ({prefixes}){year_filter} "
        "GROUP BY year, district_code HAVING COUNT(DISTINCT school_code) = 1), "
        "d AS (SELECT o.* FROM {object} o JOIN codes c "
        "ON o.year = c.year AND o.district_code = c.district_code "
        "WHERE o.school_code IS NULL), "
        "s AS (SELECT o.* FROM {object} o JOIN codes c "
        "ON o.year = c.year AND o.district_code = c.district_code "
        "WHERE o.school_code IS NOT NULL) "
        "SELECT (SELECT COUNT(*) FROM d LEFT JOIN s "
        f"ON s.year = d.year AND s.district_code = d.district_code{key_join} "
        f"WHERE {unmatched} OR (s.district_code IS NOT NULL AND ({mismatch}))) "
        "+ (SELECT COUNT(*) FROM s "
        "JOIN (SELECT DISTINCT year, district_code FROM d) dy "
        "ON s.year = dy.year AND s.district_code = dy.district_code "
        "LEFT JOIN d "
        f"ON s.year = d.year AND s.district_code = d.district_code{key_join} "
        "WHERE d.district_code IS NULL)"
    )
    return {
        "name": "single_school_charter_district_rows_equal_school_rows",
        "description": description,
        "dimension": "consistency",
        "query": query,
        "mustBe": 0,
    }
