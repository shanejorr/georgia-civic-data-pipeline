"""Transform ACS S0501 (subject table) OCCUPATION rows into occupation_by_nativity.

One row per year x geography x ``citizenship_status`` x ``occupation`` carrying
the civilian employed population 16 years and over (``num_civilian_employed``,
the key metric's denominator) and that population's share in the occupation
group (``pct_of_civilian_employed``, the key metric), each with its 90 percent
margin of error. State and county grain only, vintages 2020-2024 (decision D9).
Single era: the pinned cell ids are identical in every vintage, so no
column-based era detection applies - schema drift hard-fails through
``require_columns`` instead.

Measure-family verdict (structure doc, re-confirmed): SINGLE TOPIC. One event
(the occupation a civilian employed person held in the reference week), one
share metric across an ``occupation`` axis, with the universe count as its
denominator component (criterion 2) and the margins as same-event
uncertainty variants (criterion 4). Labor-force status (S0501 rows 048-055)
is a different observation and is the sibling ``labor_force_by_nativity``.

Decisions this module owns
--------------------------

- **Column names.** The structure doc proposed ``occupation_share`` /
  ``civilian_employed``; the canonical-vocabulary registry
  (``src/utils/vocabulary.py``) fails any column ending in ``_share`` and
  section 16 asks share-of-denominator metrics to be ``pct_of_<denominator>``
  and counts to be ``num_*``. Hence ``pct_of_civilian_employed`` (+ ``_moe``)
  and ``num_civilian_employed`` (+ ``_moe``).
- **The ``occupation = 'all'`` row.** Bronze publishes no share for the
  universe row, only its count. The ``all`` row is served with
  ``pct_of_civilian_employed = 1.0`` (true by construction: every employed
  person holds some occupation) and a NULL margin (no sampling error is
  published for an identity; a served 0.0 would look like a measured
  margin). Serving 1.0 rather than NULL keeps the key metric non-NULL on
  the default (total) pin every serving surface starts from - the Data
  Explorer, MCP ``recommended_query`` and Data Talk all pin ``all`` first -
  and it makes the only NULL in the table the structural ``_moe`` one. Both
  facts are enforced by the ``all_row_share_is_one_with_no_margin`` check.
- **``citizenship_status`` is the shared five-value HIERARCHY** from
  ``_nativity.py`` (never edited here), mapped from S0501 columns C01-C05 via
  ``S0501_COLUMN_TO_CITIZENSHIP_STATUS``: all = native + foreign_born and
  foreign_born = naturalized + noncitizen. Both identities hold EXACTLY on
  the universe count in every published row of every vintage (verified
  2026-09-23: 0 mismatches over 118 geography rows) and are authored as
  quality checks. This overrides the structure doc's four-value partition
  proposal so the axis matches ``workers_by_citizenship`` and the other
  nativity topics - one filter value works everywhere.
- **Unpublished geographies are dropped, never served as NULL.** The Census
  publishes S0501 only where the foreign-born population clears a threshold
  (in practice about 7,000 foreign-born residents; the cut falls between
  6,966 and 7,059 in every vintage): ~135-139 of the 159 counties come
  back with EVERY cell JSON ``null`` (structure doc; verified
  all-or-nothing, 0 partially-NULL rows). Those
  rows are not observations and are dropped with a ``record_filtered``
  event; a partially-NULL row (never observed) hard-fails rather than
  serving a NULL metric. The served county set is 20-24 per vintage and
  the state row is always present - the dominant caveat, stated first in
  ``limitations``.
- **Percents become proportions, never counts.** The five occupation rows
  are published as percents of the universe with one decimal; they and their
  margins are divided by 100 and rounded to four decimals (one more than the
  published precision, which removes binary float noise such as
  ``41.6 / 100 = 0.41600000000000004`` without changing any value). They are
  never multiplied back into counts: the published rounding would give the
  reconstructed counts and margins false precision.
- **Partition tolerance.** The five published shares sum to 99.8-100.1 across
  all rows (each is rounded to 0.1 pp, so five of them can drift by up to
  0.25 pp), so the partition check uses a 0.003 tolerance on the 0-1 scale
  rather than the 0.002 first proposed - 0.998 sits exactly on that edge and
  fails in floating point.
- Metric casts use ``strict=True`` deliberately (same rationale as the ACS
  siblings): the source is verified all-numeric with JSON ``null`` as its only
  missingness, so a non-numeric cell is schema drift and must hard-fail.
  JSON ``null`` casts to NULL under either mode.
- No ACS annotation sentinel appears in the source (structure doc: full
  sentinel-family scan, 0 hits) and no margin is missing beside an estimate;
  ``_acs.null_sentinels`` still runs so a future vintage's sentinel is NULLed
  and recorded rather than served, and a section 4b helper NULLs any value
  impossible on its scale (negative count, share outside [0, 1]) - none in
  2020-2024.
- Dedup tie-break (``sort_col``) is a documented no-op: one pinned pull per
  (vintage, level) yields exactly one row per natural key, and the collision
  guard proves it before dedup runs.

Usage:
    uv run python -m src.etl.census.acs.occupation_by_nativity.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.occupation_by_nativity.download import (
    BRONZE_DIR,
    COLUMN_LABELS,
    LABEL_BY_CELL,
    ROW_LABELS,
    TABLE,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    CENSUS_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    CENSUS_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

TOPIC = "occupation_by_nativity"
GOLD_DIR = Path("data/gold/census/occupation_by_nativity")
ERA = "acs5subject"

FILE_RE = re.compile(
    r"^acs5subject_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)

# The universe row (a person count) and the five OCCUPATION rows (percents of
# the universe). Row 056 feeds the occupation 'all' row: its count is the
# denominator on every row and its share is 1 by construction.
UNIVERSE_ROW = "056"
OCCUPATION_BY_ROW: dict[str, str] = {
    UNIVERSE_ROW: "all",
    "061": "management_business_science_arts",
    "062": "service",
    "063": "sales_office",
    "064": "natural_resources_construction_maintenance",
    "065": "production_transportation_material_moving",
}
OCCUPATION_VALUES: tuple[str, ...] = tuple(OCCUPATION_BY_ROW.values())

# S0501 column block -> shared citizenship_status value (the hierarchy; see the
# module docstring). The categorical axis IS the cell id, so both maps are
# recorded on the manifest against the observed ids.
CITIZENSHIP_BY_COLUMN: dict[str, str] = dict(
    _nativity.S0501_COLUMN_TO_CITIZENSHIP_STATUS
)

# The maps must cover exactly the downloader's pinned rows/columns and draw only
# from the shared vocabulary - a drift here would otherwise surface as an enum
# or require_columns failure far from its cause.
assert set(OCCUPATION_BY_ROW) == set(ROW_LABELS), "pinned rows drifted"
assert set(CITIZENSHIP_BY_COLUMN) == set(COLUMN_LABELS), "pinned columns drifted"
assert tuple(CITIZENSHIP_BY_COLUMN.values()) == _nativity.CITIZENSHIP_STATUS_VALUES


def cell(column: str, row: str) -> str:
    """Cell id for one (column block, row), e.g. ``S0501_C03_061``."""
    return f"{TABLE}_{column}_{row}"


# Every pinned cell, estimate + MOE (60 value variables, two request batches).
VARIABLES: tuple[str, ...] = tuple(
    f"{c}{suffix}" for c in LABEL_BY_CELL for suffix in ("E", "M")
)
COUNT_VARIABLES: list[str] = [
    f"{cell(col, UNIVERSE_ROW)}{suffix}"
    for col in CITIZENSHIP_BY_COLUMN
    for suffix in ("E", "M")
]
SHARE_VARIABLES: list[str] = [v for v in VARIABLES if v not in COUNT_VARIABLES]
assert len(COUNT_VARIABLES) + len(SHARE_VARIABLES) == len(VARIABLES)

COUNT = "num_civilian_employed"
COUNT_MOE = "num_civilian_employed_moe"
SHARE = "pct_of_civilian_employed"
SHARE_MOE = "pct_of_civilian_employed_moe"

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    "occupation",
    COUNT,
    COUNT_MOE,
    SHARE,
    SHARE_MOE,
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "citizenship_status": pl.Utf8,
    "occupation": pl.Utf8,
    COUNT: pl.Int64,
    # Int64: every served count margin is a published integer.
    COUNT_MOE: pl.Int64,
    SHARE: pl.Float64,
    SHARE_MOE: pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = [COUNT, COUNT_MOE, SHARE, SHARE_MOE]
NATURAL_KEYS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    "occupation",
]

# The two grains this source publishes (S0501 is NULL at tract geography and
# for most school districts, so those levels were never collected). Gold level
# names gate the bronze file names; the singular detail_level names key dedup.
SUPPORTED_LEVELS: tuple[str, ...] = ("states", "counties")
DEDUP_KEYS = {
    _acs.LEVEL_TO_DETAIL[level]: (
        _acs.GEO_KEYS_BY_DETAIL[_acs.LEVEL_TO_DETAIL[level]]
        + ["citizenship_status", "occupation"]
    )
    for level in SUPPORTED_LEVELS
}

# Percent -> proportion: divide by 100 and keep four decimals (the published
# precision is 0.1 pp = 0.001; the extra digit only strips float noise).
PROPORTION_DECIMALS = 4

# Five shares each rounded to 0.1 pp can drift by up to 0.25 pp from 100;
# the observed extremes are 99.8 and 100.1 (0.998-1.001).
SHARE_SUM_TOLERANCE = 0.003

# Pivot helper reused by the row-shape checks: the geography grain.
_GEO = "year, county_fips, district_code, tract_geoid"

QUALITY_CHECKS = [
    {
        "name": "occupation_shares_sum_to_one",
        "description": (
            "Partition: the five occupation-group shares sum to 1 within "
            f"{SHARE_SUM_TOLERANCE} per year x geography x citizenship_status "
            "(each published share is rounded to 0.1 pp, so five of them can "
            "drift by up to 0.25 pp; observed range 0.998-1.001). "
            "NULL-guarded; pivot-style, never a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, citizenship_status,"
            f"    SUM({SHARE}) AS share_sum,"
            f"    COUNT({SHARE}) AS n_present"
            "  FROM {object}"
            "  WHERE occupation <> 'all'"
            f"  GROUP BY {_GEO}, citizenship_status"
            ") WHERE n_present = 5"
            f"  AND ABS(share_sum - 1.0) > {SHARE_SUM_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "all_row_share_is_one_with_no_margin",
        "description": (
            "Structural fact: the occupation 'all' row is the universe row - "
            f"its {SHARE} is exactly 1.0 by construction (every employed "
            f"person holds some occupation) and its {SHARE_MOE} is NULL "
            "(no sampling error is published for an identity)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE occupation = 'all'"
            f"   AND ({SHARE} IS NULL OR {SHARE} <> 1.0"
            f"        OR {SHARE_MOE} IS NOT NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "share_margin_present_on_every_occupation_row",
        "description": (
            "Co-null rule: every occupation-group row carries both a "
            "published share and its margin. Unpublished geographies are "
            "dropped by the transform and no annotation sentinel appears in "
            "vintages 2020-2024, so a NULL here means a new sentinel or a "
            "partially published geography in a future vintage and must be "
            "looked at, not passed."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE occupation <> 'all'"
            f"   AND ({SHARE} IS NULL OR {SHARE_MOE} IS NULL)"
        ),
        "mustBe": 0,
    },
    {
        "name": "universe_count_and_margin_never_null",
        "description": (
            "Completeness: the civilian employed count and its margin are "
            "present on every served row - the transform drops geographies "
            "the Census does not publish instead of serving NULL metrics, "
            "and the source carries no controlled or suppressed cell."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE {COUNT} IS NULL OR {COUNT_MOE} IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "universe_count_constant_across_occupation_rows",
        "description": (
            "Structural fact: the denominator is the same published cell "
            f"(S0501 row 056) on all six occupation rows, so {COUNT} and "
            f"{COUNT_MOE} take exactly one value per year x geography x "
            "citizenship_status (NULL-guarded by the never-null check)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, citizenship_status,"
            f"    MIN({COUNT}) AS lo, MAX({COUNT}) AS hi,"
            f"    MIN({COUNT_MOE}) AS lo_moe, MAX({COUNT_MOE}) AS hi_moe"
            "  FROM {object}"
            f"  GROUP BY {_GEO}, citizenship_status"
            ") WHERE lo <> hi OR lo_moe <> hi_moe"
        ),
        "mustBe": 0,
    },
    {
        "name": "all_equals_native_plus_foreign_born",
        "description": (
            "citizenship_status is a hierarchy, not a partition: the 'all' "
            "civilian employed count equals native + foreign_born EXACTLY "
            "per year x geography (S0501 columns C02 + C03 = C01; the source "
            "publishes an exact split - NULL-guarded, no tolerance). "
            "Evaluated on the occupation 'all' rows, where the count is "
            "carried once per citizenship_status."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            f"        THEN {COUNT} END) AS total,"
            "    MAX(CASE WHEN citizenship_status = 'native'"
            f"        THEN {COUNT} END) AS native,"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            f"        THEN {COUNT} END) AS fb"
            "  FROM {object}"
            "  WHERE occupation = 'all'"
            f"  GROUP BY {_GEO}"
            ") WHERE total IS NOT NULL AND native IS NOT NULL"
            "  AND fb IS NOT NULL AND total <> native + fb"
        ),
        "mustBe": 0,
    },
    {
        "name": "foreign_born_equals_naturalized_plus_noncitizen",
        "description": (
            "The second hierarchy level: the foreign_born civilian employed "
            "count equals naturalized + noncitizen EXACTLY per year x "
            "geography (S0501 columns C04 + C05 = C03; NULL-guarded, no "
            "tolerance). Evaluated on the occupation 'all' rows."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            f"        THEN {COUNT} END) AS fb,"
            "    MAX(CASE WHEN citizenship_status = 'naturalized'"
            f"        THEN {COUNT} END) AS nat,"
            "    MAX(CASE WHEN citizenship_status = 'noncitizen'"
            f"        THEN {COUNT} END) AS noncit"
            "  FROM {object}"
            "  WHERE occupation = 'all'"
            f"  GROUP BY {_GEO}"
            ") WHERE fb IS NOT NULL AND nat IS NOT NULL"
            "  AND noncit IS NOT NULL AND fb <> nat + noncit"
        ),
        "mustBe": 0,
    },
    {
        "name": "six_occupation_rows_per_citizenship_status",
        "description": (
            "Shape the partition and hierarchy checks assume: every year x "
            "geography x citizenship_status carries exactly six occupation "
            "rows, exactly one of them 'all', so a missing or duplicated "
            "occupation group surfaces as a failure instead of a silently "
            "skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, citizenship_status, COUNT(*) AS n,"
            "    COUNT(CASE WHEN occupation = 'all' THEN 1 END) AS n_all"
            "  FROM {object}"
            f"  GROUP BY {_GEO}, citizenship_status"
            ") WHERE n <> 6 OR n_all <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "five_citizenship_statuses_per_geography",
        "description": (
            "Shape: every served year x geography carries all five "
            "citizenship_status values (the Census publishes the five S0501 "
            "columns together or not at all - the transform drops the "
            "all-NULL geographies whole)."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    COUNT(DISTINCT citizenship_status) AS n_status"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE n_status <> 5"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_rows_present_every_year",
        "description": (
            "Completeness: the state row is always published, so every "
            "vintage carries exactly 30 state rows (5 citizenship_status x "
            "6 occupation; county_fips IS NULL). County coverage is "
            "partial by design and is not asserted."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS n_state"
            "  FROM {object}"
            "  GROUP BY year"
            ") WHERE n_state <> 30"
        ),
        "mustBe": 0,
    },
    {
        "name": "district_code_always_null",
        "description": (
            "Structural fact: S0501 is not published for most school "
            "districts and the district level was never collected, so "
            "district_code is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE district_code IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: S0501 is NULL at census-tract geography and "
            "the tract level was never collected, so tract_geoid is NULL on "
            "every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]

# Written for a state+county subject table, not the four-level ACS boilerplate
# (no SDU or tract sentences). The coverage caveat leads because Data Talk
# grounds on a 500-char sentence-truncated prefix of this text.
LIMITATIONS = (
    "County coverage is PARTIAL: the Census publishes this subject table "
    "only where the foreign-born population is large enough - in practice "
    "about 7,000 foreign-born residents (in every vintage each served county "
    "has at least 7,059 and each absent county at most 6,966, per "
    "foreign_born_population) - so just 20-24 "
    "of Georgia's 159 counties carry rows per vintage (22 in 2020, 20 in "
    "2021, 23 in 2022, 24 in 2023 and 2024 - the larger metro Atlanta "
    "counties plus Chatham, Clarke, Columbia, Hall, Houston, Muscogee, "
    "Richmond, Whitfield and a few others). The other ~135 counties are "
    "absent, not zero, and the served set shifts slightly between vintages "
    "as counties cross the threshold; the state row is always present. "
    "citizenship_status is a hierarchy, not a partition: all = native + "
    "foreign_born and foreign_born = naturalized + noncitizen, so never sum "
    "across it. The ACS asks citizenship, not legal status: noncitizen covers "
    "lawful permanent residents, temporary visa holders, humanitarian "
    "migrants, and unauthorized migrants alike. Occupation shares are served "
    "as published (percents rounded to 0.1, converted to 0-1 proportions), so "
    "the five groups sum to 1 within 0.003 and must not be multiplied back "
    "into counts - reconstructed counts would carry false precision; "
    "num_civilian_employed is the published universe estimate. The "
    "occupation 'all' row is the universe row: its share is 1 by "
    "construction and it has no margin. ACS 5-year period estimates: the "
    "year column is the vintage END year and each estimate pools five years "
    "of survey responses (2024 = 2020-2024); consecutive vintages share about "
    "80 percent of their sample, so the series is heavily smoothed - never "
    "difference overlapping vintages as if they were annual change. Estimates "
    "are survey-based and carry 90 percent margins of error (the *_moe "
    "columns, in the same units as their estimate); county share margins on "
    "the foreign_born, naturalized and noncitizen rows often run to several "
    "percentage points and can exceed 10 points, mostly on noncitizen rows "
    "(up to 20.2 points: Newton County's noncitizen service share in 2022 "
    "and 2024). "
    "Vintages 2020-2024 only. State and county geography only: district_code "
    "and tract_geoid are NULL on every row (the Census does not publish this "
    "table for census tracts or most school districts). No value is masked "
    "or suppressed in 2020-2024."
)


def _share_exprs(column: str, row: str) -> tuple[pl.Expr, pl.Expr]:
    """Share + margin expressions for one (column block, occupation row).

    The universe row has no published share: it is 1.0 by construction with
    a NULL margin (module docstring). Occupation rows: percent / 100, rounded
    to four decimals to strip float noise from the division.
    """
    if row == UNIVERSE_ROW:
        return (
            pl.lit(1.0, dtype=pl.Float64).alias(SHARE),
            pl.lit(None, dtype=pl.Float64).alias(SHARE_MOE),
        )
    return (
        (pl.col(f"{cell(column, row)}E") / 100.0)
        .round(PROPORTION_DECIMALS)
        .alias(SHARE),
        (pl.col(f"{cell(column, row)}M") / 100.0)
        .round(PROPORTION_DECIMALS)
        .alias(SHARE_MOE),
    )


def read_batches(
    paths: dict[int, Path], vintage: int, level: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Read the request batches of one (vintage, level) and join them wide.

    Each batch repeats NAME and the geography components (structure doc), so
    the batches are joined 1:1 on those columns - never by row position. A
    batch with a different geography set hard-fails.
    """
    geo_cols = ["NAME", "state"] + (["county"] if level == "counties" else [])
    wide: pl.DataFrame | None = None
    for batch in sorted(paths):
        path = paths[batch]
        df, loss = _acs.read_acs_bronze(path)
        manifest.record_read_loss(
            vintage, path.name, loss["raw_rows"], loss["parsed_rows"]
        )
        manifest.record_file(path, vintage, ERA, df.height, df.columns)
        manifest.record_bronze(vintage, df.height)
        _acs.require_columns(df, geo_cols, path.name)
        if wide is None:
            wide = df
            continue
        joined = wide.join(df, on=geo_cols, how="inner", validate="1:1")
        if joined.height != wide.height or joined.height != df.height:
            raise ValueError(
                f"{path.name}: batch geography mismatch - {df.height} rows "
                f"joined {joined.height} of {wide.height} already read"
            )
        wide = joined
    assert wide is not None
    return wide


def drop_unpublished(
    wide: pl.DataFrame, vintage: int, level: str, manifest: TransformManifest
) -> pl.DataFrame:
    """Drop the geographies the Census does not publish S0501 for.

    Unpublished geographies come back with EVERY cell NULL (a foreign-born
    population threshold) - they are not observations and are dropped with a
    filter event. A partially NULL geography has never been observed and would
    mean a NULL metric on a served row, which this topic never does: hard-fail
    instead of guessing.
    """
    name = f"{ERA} {vintage} {level}"
    null_flags = [pl.col(c).is_null() for c in VARIABLES]
    all_null = pl.all_horizontal(null_flags)
    any_null = pl.any_horizontal(null_flags)
    partial = wide.filter(any_null & ~all_null)
    if partial.height:
        raise ValueError(
            f"{name}: {partial.height} geography row(s) are partially NULL "
            f"(never observed in 2020-2024): {partial['NAME'].to_list()[:5]}"
        )
    unpublished = wide.filter(all_null)
    if unpublished.height:
        sample = unpublished["NAME"].head(3).to_list()
        logger.info(
            f"{name}: dropping {unpublished.height} of {wide.height} "
            f"geographies the Census does not publish S0501 for (e.g. {sample})"
        )
        manifest.record_filtered(
            vintage,
            unpublished.height,
            f"{level}: not published by the Census (every S0501 cell NULL; "
            "foreign-born population below the publication threshold)",
        )
    published = wide.filter(~all_null)
    if level == "states" and published.height != 1:
        raise ValueError(
            f"{name}: expected exactly 1 state row, got {published.height}"
        )
    return published


def unpivot_long(
    published: pl.DataFrame, vintage: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Wide 5 column blocks x 6 rows -> tidy long format, maps recorded.

    The cell ids ride along as ``_column`` / ``_row`` so both categorical maps
    are recorded on observed data. The universe count is carried on every row
    of its citizenship_status group (it is the share's denominator).
    """
    long = pl.concat(
        [
            published.select(
                pl.lit(vintage, dtype=pl.Int32).alias("year"),
                pl.col("county_fips"),
                pl.col("district_code"),
                pl.col("tract_geoid"),
                pl.lit(column).alias("_column"),
                pl.lit(status).alias("citizenship_status"),
                pl.lit(row).alias("_row"),
                pl.lit(occupation).alias("occupation"),
                pl.col(f"{cell(column, UNIVERSE_ROW)}E").alias(COUNT),
                pl.col(f"{cell(column, UNIVERSE_ROW)}M").alias(COUNT_MOE),
                *_share_exprs(column, row),
                pl.col("detail_level"),
            )
            for column, status in CITIZENSHIP_BY_COLUMN.items()
            for row, occupation in OCCUPATION_BY_ROW.items()
        ]
    )
    manifest.record_categorical(
        column="citizenship_status",
        map_dict=CITIZENSHIP_BY_COLUMN,
        bronze_series=long["_column"],
        gold_series=long["citizenship_status"],
    )
    manifest.record_categorical(
        column="occupation",
        map_dict=OCCUPATION_BY_ROW,
        bronze_series=long["_row"],
        gold_series=long["occupation"],
    )
    return long.drop("_column", "_row")


def transform_level(
    paths: dict[int, Path],
    vintage: int,
    level: str,
    manifest: TransformManifest,
    flow: dict[int, dict],
) -> pl.DataFrame:
    """One (vintage, level) -> the 30 tidy rows per published geography."""
    wide = read_batches(paths, vintage, level, manifest)
    _acs.require_columns(wide, list(VARIABLES), f"{ERA} {vintage} {level}")

    # Cast the raw cells first (strict=True on purpose - see the module
    # docstring; JSON null casts to NULL) and NULL any annotation sentinel
    # before reshaping, so masks are recorded against the bronze cell census.
    wide = wide.with_columns(
        [pl.col(c).cast(pl.Int64, strict=True) for c in COUNT_VARIABLES]
        + [pl.col(c).cast(pl.Float64, strict=True) for c in SHARE_VARIABLES]
    )
    wide = _acs.null_sentinels(wide, list(VARIABLES), manifest, vintage)
    published = drop_unpublished(wide, vintage, level, manifest)

    # Row-flow arithmetic for the review. Every batch file carries the same
    # geography rows (the 1:1 join proved it), so bronze rows = geographies x
    # batches, and gold rows = published geographies x 30.
    flow.setdefault(vintage, {})[level] = {
        "bronze_rows": wide.height * len(paths),
        "batches": len(paths),
        "geographies": wide.height,
        "unpublished_dropped": wide.height - published.height,
        "published_geographies": published.height,
        "rows_per_geography": len(CITIZENSHIP_BY_COLUMN) * len(OCCUPATION_BY_ROW),
    }
    return unpivot_long(_acs.assemble_geography(published, level), vintage, manifest)


def _null_impossible_values(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Section 4b: NULL values impossible on their scale; record every mask.

    A negative count/margin or a share (or its margin) outside [0, 1] cannot
    exist on these metrics' scales - it is a publication error, not data. The
    row and its other columns are kept. None occurs in vintages 2020-2024;
    the gate exists so a future vintage's defect is masked and recorded
    rather than served (the contract range checks stay enforceable).
    """
    rules: list[tuple[str, pl.Expr, str]] = [
        (COUNT, pl.col(COUNT) < 0, "negative count (impossible)"),
        (COUNT_MOE, pl.col(COUNT_MOE) < 0, "negative margin (impossible)"),
        (
            SHARE,
            (pl.col(SHARE) < 0) | (pl.col(SHARE) > 1),
            "share outside [0, 1] (impossible)",
        ),
        (
            SHARE_MOE,
            (pl.col(SHARE_MOE) < 0) | (pl.col(SHARE_MOE) > 1),
            "share margin outside [0, 1] (impossible)",
        ),
    ]
    for col, bad, reason in rules:
        hit = df.filter(bad)
        if hit.height == 0:
            continue
        years = sorted(int(y) for y in hit["year"].unique())
        logger.warning(f"Masking {hit.height} {col} value(s) - {reason}; years {years}")
        df = df.with_columns(pl.when(bad).then(None).otherwise(pl.col(col)).alias(col))
        manifest.record_masked(col, hit.height, reason, years=years)
    return df


def _contract_columns() -> list[dict]:
    """The in-code schema declaration, in STANDARD_COLUMNS order (no detail_level)."""
    occupation_prose = {
        "all": "The whole civilian employed population 16+ (the universe row).",
        "management_business_science_arts": (
            "Management, business, science, and arts occupations."
        ),
        "service": "Service occupations.",
        "sales_office": "Sales and office occupations.",
        "natural_resources_construction_maintenance": (
            "Natural resources, construction, and maintenance occupations."
        ),
        "production_transportation_material_moving": (
            "Production, transportation, and material moving occupations."
        ),
    }
    assert tuple(occupation_prose) == OCCUPATION_VALUES
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                "ACS 5-year vintage END year: 2024 covers the pooled "
                "2020-2024 survey period. Consecutive vintages overlap."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13135",
            "description": (
                "5-digit county FIPS code (state 13 + county). Populated "
                "only on county-level rows; NULL on state rows. Only the "
                "20-24 counties the Census publishes this table for appear "
                "in a vintage (see limitations)."
            ),
        },
        {
            "name": "district_code",
            "type": "string",
            "description": (
                "Always NULL: the Census does not publish this subject table "
                "for most school districts and the district level was not "
                "collected. Kept for the census domain's standard key shape."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: the Census publishes no census-tract estimates "
                "for this subject table. Kept for the census domain's "
                "standard key shape."
            ),
        },
        {
            "name": "citizenship_status",
            "type": "string",
            "nullable": False,
            "validValues": list(_nativity.CITIZENSHIP_STATUS_VALUES),
            "example": "foreign_born",
            "short_description": (
                "Native vs foreign born, and the foreign born by citizenship; "
                "a hierarchy, never summed."
            ),
            "description": (
                _nativity.CITIZENSHIP_STATUS_DESCRIPTION
                + " In this topic the universe is the civilian employed "
                "population 16 years and over (S0501 columns C01-C05)."
            ),
        },
        {
            "name": "occupation",
            "type": "string",
            "nullable": False,
            "validValues": list(OCCUPATION_VALUES),
            "example": "management_business_science_arts",
            "short_description": (
                "Major occupation group of the job held, or 'all' for the "
                "whole employed population."
            ),
            "description": (
                "Major occupation group (the standard five-group ACS scheme, "
                "unchanged across 2020-2024) of the job the person held in "
                "the reference week; the five groups partition the civilian "
                "employed population, and 'all' is the universe row. "
                + " ".join(f"{k}: {v}" for k, v in occupation_prose.items())
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 178596,
            "null_meaning": (
                "Never NULL in vintages 2020-2024: geographies the Census "
                "does not publish are dropped rather than served as NULL, "
                "and the source carries no annotation sentinel."
            ),
            "short_description": (
                "Estimated civilian employed people 16+ in the citizenship "
                "category (the share's denominator)."
            ),
            "description": (
                "ACS 5-year estimate of the civilian employed population 16 "
                "years and over in the citizenship_status category (S0501 "
                "row 056, the published universe count), repeated on every "
                "occupation row of the group as the denominator of "
                f"{SHARE}. Survey estimate, not a full count - see "
                f"{COUNT_MOE}. Do not multiply it by the shares to rebuild "
                "occupation counts: the shares are rounded to 0.1 pp."
            ),
        },
        {
            "name": COUNT_MOE,
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "Controlled estimate: the Census fixed the value to an "
                "official total and publishes no sampling error for it. "
                "Every margin is present in vintages 2020-2024."
            ),
            "description": (
                f"90 percent margin of error for {COUNT}, as published "
                "(integer persons). Never the headline metric."
            ),
        },
        {
            "name": SHARE,
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "label": "Share of Civilian Employed",
            "example": 0.326,
            "null_meaning": (
                "Never NULL in vintages 2020-2024: geographies the Census "
                "does not publish are dropped rather than served as NULL. "
                "A NULL would mean a share the source published outside "
                "0-100 (masked as impossible) or a new annotation sentinel."
            ),
            "short_description": (
                "Share of the group's civilian employed people working in "
                "the occupation group (0-1)."
            ),
            "description": (
                "Share of the citizenship_status group's civilian employed "
                "population 16+ working in the occupation group, on the 0-1 "
                "scale: the published percent (S0501 rows 061-065, one "
                "decimal) divided by 100 and rounded to four decimals. The "
                "five occupation groups sum to 1 within 0.003. On the "
                "occupation 'all' row the value is 1.0 by construction (the "
                "universe row publishes no share). Served as published, "
                "never recomputed from counts; a value impossible on the "
                "scale would be NULLed and recorded (none in 2020-2024)."
            ),
        },
        {
            "name": SHARE_MOE,
            "type": "float64",
            "unit": "proportion",
            "null_meaning": (
                "Not applicable on the occupation 'all' row: the share is 1 "
                "by construction and no sampling error is published for it. "
                "Every occupation-group row carries a margin in vintages "
                "2020-2024."
            ),
            "description": (
                f"90 percent margin of error for {SHARE}, on the same 0-1 "
                "scale: the published percentage-point margin divided by "
                "100 and rounded to four decimals. NULL on the occupation "
                "'all' row. Never the headline metric."
            ),
        },
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # Group the subject-table files by (vintage, level) -> {batch: path}. The
    # acs5subject_ prefix is the whole family here; any other name is drift.
    groups: dict[tuple[int, str], dict[int, Path]] = {}
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path.name}")
        vintage, level = int(match["vintage"]), match["level"]
        if level not in SUPPORTED_LEVELS:
            raise ValueError(f"{path.name}: unsupported level {level!r}")
        batch = int(match["batch"])
        batches = groups.setdefault((vintage, level), {})
        if batch in batches:
            raise ValueError(f"{path.name}: duplicate batch {batch}")
        batches[batch] = path
    if not groups:
        raise RuntimeError(f"no bronze files found in {BRONZE_DIR}")

    flow: dict[int, dict] = {}
    frames: list[pl.DataFrame] = []
    for (vintage, level), batches in sorted(groups.items()):
        logger.info(
            f"Processing {ERA} {vintage} {level} "
            f"({len(batches)} batch file(s): {[p.name for p in batches.values()]})"
        )
        frames.append(transform_level(batches, vintage, level, manifest, flow))

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (one pinned pull per (vintage, level) yields exactly
    # one row per key and the guard above proves it); the explicit sort_col
    # keeps the dedup decision documented per the standards.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=COUNT)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # Section 4b masks (impossible values) - none expected; see the helper.
    combined = _null_impossible_values(combined, manifest)

    # Row-flow arithmetic for the review: bronze rows are counted per batch
    # file, so gold = published geographies x 30 is not visible from the
    # expansion factor alone.
    manifest.add_note("row_flow_by_vintage", flow)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")

    validate_output(combined, required_non_null=["year"])
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=CENSUS_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Occupation of the civilian employed population 16 years and over "
            "by nativity and citizenship status, from the American Community "
            "Survey 5-year subject table S0501 (Selected Characteristics of "
            "the Native and Foreign-Born Populations - the civilian employed "
            "universe row and the five OCCUPATION rows only), for Georgia and "
            "the counties the Census publishes the table for (20-24 of 159 "
            "per vintage), vintages 2020-2024: the civilian employed count "
            "and the share working in each of the five major occupation "
            "groups (management/business/science/arts; service; sales and "
            "office; natural resources/construction/maintenance; production/"
            "transportation/material moving), for the total, native, "
            "foreign-born, naturalized-citizen and noncitizen populations, "
            "each with its 90 percent margin of error."
        ),
        title="Occupation by Nativity (ACS)",
        summary=(
            "What kinds of jobs Georgia's native-born, foreign-born, "
            "naturalized and noncitizen workers hold - the share of the "
            "civilian employed in each of five major occupation groups, for "
            "the state and its larger counties."
        ),
        columns=_contract_columns(),
        source=(
            "U.S. Census Bureau, American Community Survey 5-Year Estimates, "
            "subject table S0501"
        ),
        source_url="https://data.census.gov/table/ACSST5Y2024.S0501?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        # Override the derived usage prose: it would advertise joins on
        # district_code and tract_geoid, which are NULL on every row here.
        usage=(
            "Star-schema fact table at state and county grain. Join the "
            "counties dimension on county_fips (NULL on state rows); "
            "district_code and tract_geoid are always NULL. Pin "
            "citizenship_status and occupation to one value each (both carry "
            "an 'all' total; citizenship_status is a hierarchy, never summed). "
            "Read directly with DuckDB over Parquet."
        ),
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # ACS publishes no suppression markers and this table carries no
        # annotation sentinel in 2020-2024; unpublished geographies are
        # dropped, and a published 0 is a real estimate.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[_nativity.CITIZENSHIP_STATUS_NON_ADDITIVE],
        search_aliases={
            "en": [
                "occupations",
                "types of jobs",
                "kinds of jobs",
                "immigrant jobs",
                "jobs",
                "service jobs",
                "construction jobs",
                "management jobs",
                "immigrants",
            ],
            "es": [
                "ocupaciones",
                "tipos de trabajo",
                "tipos de empleo",
                "oficios",
                "trabajos de inmigrantes",
                "empleo",
                "trabajo",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("occupation_by_nativity transform complete")


if __name__ == "__main__":
    main()
