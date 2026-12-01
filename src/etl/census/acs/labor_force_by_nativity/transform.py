"""Transform ACS S0501 EMPLOYMENT STATUS bronze into labor_force_by_nativity gold.

One row per year x geography x citizenship_status, wide over the eight
EMPLOYMENT STATUS rows of subject table S0501 (Selected Characteristics of the
Native and Foreign-Born Populations): the population 16 years and over (a
count, the denominator) and seven shares of it - labor-force participation
(the key metric), civilian labor force, employed, unemployed, the unemployment
rate (a share of the CIVILIAN LABOR FORCE, not of the population), Armed
Forces, and not in labor force - each with its 90%% MOE sibling. State and
county grain only, vintages 2020-2024 (decision D9). Single era: the pinned
cells sit at the same ids in every vintage, so there is no column-based era
detection - schema drift hard-fails via ``require_columns`` instead.

Measure-family verdict (§2a, re-confirmed from the structure doc): SINGLE
TOPIC. One observed event - each person's labor-force status in the ACS
reference week - reported as a universe count plus shares of it; the shares
are same-event statistics (criterion 4), the count is their denominator
(criterion 2), and the unemployment rate is a ratio of two of the shares. The
occupation of the employed is a different observation and lives in
``occupation_by_nativity``.

Decisions this module owns
--------------------------

- **Batches join on geography, never row position.** Each (vintage, level)
  is two request files (batch 1 = columns C01-C03, batch 2 = C04-C05), both
  repeating NAME and the geography components. They are joined on ``state``
  (+ ``county``), the join must be 1:1, and the NAME values must agree.
  Batch membership is derived with the downloader's own
  ``_api.chunk_variables`` so the two can never disagree.
- **Unpublished geographies are dropped, not served.** The API returns JSON
  ``null`` for every S0501 cell in a county the Census does not publish this
  table for - 135-139 of 159 counties per vintage. The cut is a foreign-born
  population threshold, not total population (Bibb, 156k people, is NULL;
  Barrow, 84k, is published). Nullness is verified to be all-or-nothing per
  geography row (a partially NULL row hard-fails: the shape checks assume
  five complete citizenship rows per geography), the all-NULL rows are
  dropped before the unpivot, and the drop is recorded per vintage via
  ``record_filtered`` so the review can reconcile bronze 159 -> gold 20-24
  county rows. The state row is always published. Coverage is the first
  sentence of ``limitations``.
- **citizenship_status is the shared five-value HIERARCHY** from
  ``_nativity.py`` (C01 all, C02 native, C03 foreign_born, C04 naturalized,
  C05 noncitizen): all = native + foreign_born and foreign_born =
  naturalized + noncitizen. This overrides the structure doc's four-value
  partition proposal (topic guidance of 2026-09-23) so one filter value
  works across every nativity topic. Both identities hold EXACTLY on the
  universe count in every served row of every vintage (verified 2026-09-23:
  0 mismatches over 20 files) and are authored as exact quality checks.
- **Counts stay counts; percents become proportions.** Row 048 and its MOE
  are integer person counts (Int64). Rows 049-052, 054, 055 are percents of
  the population 16+ and row 053 is a percent of the civilian labor force,
  all published to ONE decimal; estimate and MOE are divided by 100 (plain
  division, as every other percent-to-proportion transform in this repo -
  no rounding). Nothing is multiplied back into counts: the one-decimal
  rounding would make such counts and their margins false precision. A
  precision guard hard-fails if a percent cell ever carries more than one
  decimal, so a source change cannot silently alter the served precision.
- **Column names** follow §16 (the vocabulary registry forbids ``*_share``):
  ``num_population_16_plus`` (count), ``labor_force_participation_rate`` (key metric),
  ``pct_civilian_labor_force``, ``pct_employed``, ``pct_unemployed``,
  ``unemployment_rate`` (a rate keeps the ``_rate`` form),
  ``pct_armed_forces``, ``pct_not_in_labor_force``, each with ``_moe``. The
  structure doc's ``*_pct`` suffix names are legal but not preferred.
- **No §4b mask applies.** Every served percent lies in [0, 100] with every
  margin at most 12.1 points (2022 counties), every count is positive, and
  no ACS annotation sentinel appears in any of the 20 files. The
  ``_acs.null_sentinels`` gate still runs so a future vintage's sentinel is
  NULLed and recorded rather than served (it would then fail the
  ``metrics_never_null_on_served_rows`` contract check - loudly, on purpose).
- **Dedup tie-break is a documented no-op**: a pinned pull yields exactly
  one row per natural key and ``assert_no_natural_key_collisions`` proves it;
  the explicit ``sort_col`` keeps the decision recorded per the standards.

Usage:
    uv run python -m src.etl.census.acs.labor_force_by_nativity.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census import _api
from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.labor_force_by_nativity.download import (
    BRONZE_DIR,
    COLUMN_LABELS,
    LEVELS,
    ROW_LABELS,
    TABLE,
    VARIABLES,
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

TOPIC = "labor_force_by_nativity"
GOLD_DIR = Path("data/gold/census/labor_force_by_nativity")

# One era: the pinned cells carry identical ids and labels in every vintage.
ERA = "acs5subject"

FILE_RE = re.compile(
    r"^acs5subject_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)

# Geography components the API appends per level (zero-padded strings, never
# cast to int); the batch join key and the county_fips inputs.
GEO_COMPONENTS: dict[str, list[str]] = {
    "states": ["state"],
    "counties": ["state", "county"],
}

# Pinned S0501 row -> gold metric name (§16 vocabulary: num_* for the count,
# pct_* for shares of the population 16+, _rate for the unemployment rate).
# Row 048 is the universe count; every other row is a percent of it except
# 053, which is a percent of the civilian labor force (row 050).
COUNT_ROW = "048"
ROW_TO_METRIC: dict[str, str] = {
    "048": "num_population_16_plus",
    "049": "labor_force_participation_rate",
    "050": "pct_civilian_labor_force",
    "051": "pct_employed",
    "052": "pct_unemployed",
    "053": "unemployment_rate",
    "054": "pct_armed_forces",
    "055": "pct_not_in_labor_force",
}
PERCENT_ROWS: tuple[str, ...] = tuple(r for r in ROW_TO_METRIC if r != COUNT_ROW)
# The map must cover exactly the downloader's pinned rows - a drift here would
# otherwise surface as a require_columns failure far from its cause.
assert tuple(ROW_TO_METRIC) == tuple(ROW_LABELS), "pinned rows drifted"

# S0501 column block -> shared citizenship_status value (the categorical axis
# IS the column id; recorded on the manifest so the review has 100% coverage
# of which block landed on which value). Reused from _nativity, never edited.
CITIZENSHIP_BY_COLUMN: dict[str, str] = _nativity.S0501_COLUMN_TO_CITIZENSHIP_STATUS
assert tuple(CITIZENSHIP_BY_COLUMN) == tuple(COLUMN_LABELS), "pinned columns drifted"
assert tuple(CITIZENSHIP_BY_COLUMN.values()) == _nativity.CITIZENSHIP_STATUS_VALUES

# Request batches exactly as the downloader chunked them, so batch N's file is
# required to hold batch N's variables (never inferred from what is present).
BATCH_VARIABLES: list[list[str]] = _api.chunk_variables(list(VARIABLES))

# Published percents carry one decimal (the precision the proportions inherit);
# a leading minus admits an annotation sentinel so the sentinel gate sees it.
PERCENT_RE = r"^-?\d+(\.\d)?$"


def cell(column: str, row: str) -> str:
    """Bare S0501 cell id for a (column block, row), e.g. S0501_C03_049."""
    return f"{TABLE}_{column}_{row}"


COUNT_VARIABLES: list[str] = [
    f"{cell(c, COUNT_ROW)}{s}" for c in CITIZENSHIP_BY_COLUMN for s in ("E", "M")
]
PERCENT_VARIABLES: list[str] = [
    f"{cell(c, r)}{s}"
    for c in CITIZENSHIP_BY_COLUMN
    for r in PERCENT_ROWS
    for s in ("E", "M")
]
assert set(COUNT_VARIABLES) | set(PERCENT_VARIABLES) == set(VARIABLES)

# Every estimate followed by its MOE sibling, in Census row order.
METRIC_COLUMNS: list[str] = [
    name for metric in ROW_TO_METRIC.values() for name in (metric, f"{metric}_moe")
]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, type[pl.DataType]] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "citizenship_status": pl.Utf8,
    # The universe count and its margin are published integers (persons).
    "num_population_16_plus": pl.Int64,
    "num_population_16_plus_moe": pl.Int64,
    **{c: pl.Float64 for c in METRIC_COLUMNS if not c.startswith("num_")},
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
]

# deduplicate_by_levels keys: the two grains this source publishes, from the
# shared four-level map restricted to state + county.
DEDUP_KEYS: dict[str, list[str]] = {
    level: _acs.GEO_KEYS_BY_DETAIL[level] + ["citizenship_status"]
    for level in ("state", "county")
}

# Share identities: each term is a one-decimal percent (+-0.0005 as a
# proportion), so three terms can disagree by up to 0.0015; observed max 0.001.
SHARE_TOLERANCE = 0.0015
# unemployment_rate vs pct_unemployed / pct_civilian_labor_force: observed max
# absolute deviation 0.00138 (2022 counties, native). The rounding bound is
# 0.0005 / pct_civilian_labor_force + 0.0005, i.e. 0.0015 at the smallest
# served share (0.52); 0.002 leaves headroom without admitting a real error.
RATE_TOLERANCE = 0.002

# Pivot helper reused by the row-shape checks: the geography grain.
_GEO = "year, county_fips, district_code, tract_geoid"

QUALITY_CHECKS = [
    {
        "name": "in_plus_not_in_labor_force_is_one",
        "description": (
            "Partition-sums-to-one: labor_force_participation_rate + "
            "pct_not_in_labor_force = 1 within 0.0015 on every row (the two "
            "published one-decimal "
            "percents sum to 100.0 exactly in vintages 2020-2024; the tolerance "
            "is the rounding headroom). NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE labor_force_participation_rate IS NOT NULL"
            "   AND pct_not_in_labor_force IS NOT NULL"
            "   AND ABS(labor_force_participation_rate + pct_not_in_labor_force - 1)"
            f"       > {SHARE_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "employed_plus_unemployed_equals_civilian_labor_force",
        "description": (
            "Component reconciliation: pct_employed + pct_unemployed = "
            "pct_civilian_labor_force within 0.0015 on every row (each term "
            "is a one-decimal percent of the population 16+; observed "
            "deviation at most 0.001). NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE pct_employed IS NOT NULL AND pct_unemployed IS NOT NULL"
            "   AND pct_civilian_labor_force IS NOT NULL"
            "   AND ABS(pct_employed + pct_unemployed - pct_civilian_labor_force)"
            f"       > {SHARE_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "civilian_plus_armed_forces_equals_in_labor_force",
        "description": (
            "Component reconciliation: pct_civilian_labor_force + "
            "pct_armed_forces = labor_force_participation_rate within 0.0015 "
            "on every row "
            "(the labor force is civilian + Armed Forces; observed deviation "
            "at most 0.001). NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE pct_civilian_labor_force IS NOT NULL"
            "   AND pct_armed_forces IS NOT NULL"
            "   AND labor_force_participation_rate IS NOT NULL"
            "   AND ABS(pct_civilian_labor_force + pct_armed_forces"
            f"           - labor_force_participation_rate) > {SHARE_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "unemployment_rate_reproduces_from_shares",
        "description": (
            "Same-event consistency: unemployment_rate (a share of the "
            "civilian labor force) equals pct_unemployed / "
            "pct_civilian_labor_force within 0.002 on every row - the "
            "rounding bound of three one-decimal percents is about 0.0015 at "
            "the smallest served civilian share (0.52) and the observed "
            "maximum deviation is 0.00138. Guards a mis-paired row 053 and a "
            "rate served on the wrong denominator. NULL-guarded and skipped "
            "where the civilian share is 0."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE unemployment_rate IS NOT NULL AND pct_unemployed IS NOT NULL"
            "   AND pct_civilian_labor_force IS NOT NULL"
            "   AND pct_civilian_labor_force > 0"
            "   AND ABS(unemployment_rate"
            "           - pct_unemployed / pct_civilian_labor_force)"
            f"       > {RATE_TOLERANCE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "all_equals_native_plus_foreign_born",
        "description": (
            "citizenship_status is a hierarchy, not a partition: the 'all' "
            "population 16+ equals native + foreign_born EXACTLY per year x "
            "geography (S0501 C02 + C03 = C01 on the universe count; the "
            "source publishes an exact partition - no tolerance, NULL-guarded). "
            "Pivot-style, never a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            "        THEN num_population_16_plus END) AS total,"
            "    MAX(CASE WHEN citizenship_status = 'native'"
            "        THEN num_population_16_plus END) AS native,"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        THEN num_population_16_plus END) AS fb"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE total IS NOT NULL AND native IS NOT NULL"
            "  AND fb IS NOT NULL AND total <> native + fb"
        ),
        "mustBe": 0,
    },
    {
        "name": "foreign_born_equals_naturalized_plus_noncitizen",
        "description": (
            "The second hierarchy level: the foreign_born population 16+ "
            "equals naturalized + noncitizen EXACTLY per year x geography "
            "(S0501 C04 + C05 = C03 on the universe count; no tolerance, "
            "NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            "        THEN num_population_16_plus END) AS fb,"
            "    MAX(CASE WHEN citizenship_status = 'naturalized'"
            "        THEN num_population_16_plus END) AS nat,"
            "    MAX(CASE WHEN citizenship_status = 'noncitizen'"
            "        THEN num_population_16_plus END) AS noncit"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE fb IS NOT NULL AND nat IS NOT NULL"
            "  AND noncit IS NOT NULL AND fb <> nat + noncit"
        ),
        "mustBe": 0,
    },
    {
        "name": "five_citizenship_rows_per_geography",
        "description": (
            "Shape the hierarchy checks assume: every served year x geography "
            "carries exactly five citizenship_status rows and exactly one "
            "'all' row with a non-NULL population count (unpublished counties "
            "are absent entirely, never partially present), so a missing or "
            "duplicated block surfaces as a failure instead of a silently "
            "skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(CASE WHEN citizenship_status = 'all'"
            "          AND num_population_16_plus IS NOT NULL THEN 1 END)"
            "      AS n_total"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE n <> 5 OR n_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "one_state_row_per_year",
        "description": (
            "Structural fact: the Census publishes the state row in every "
            "vintage, so each served year carries exactly one state geography "
            "(county_fips IS NULL) - counted on the 'all' block so the "
            "citizenship rows do not inflate the tally."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            "    COUNT(CASE WHEN county_fips IS NULL THEN 1 END) AS n_state"
            "  FROM {object} WHERE citizenship_status = 'all'"
            "  GROUP BY year"
            ") WHERE n_state <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_population_never_exceeds_state",
        "description": (
            "Geographic nesting: for every year x citizenship_status the "
            "population 16+ summed over the served counties is strictly "
            "below the state row - the served counties are a subset of the "
            "159 (20 to 24 per vintage), so they can never sum to or above "
            "the state. A sum at or above the state means a duplicated county "
            "or a mis-assembled FIPS. NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year, citizenship_status,"
            "    MAX(CASE WHEN county_fips IS NULL"
            "        THEN num_population_16_plus END) AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL"
            "        THEN num_population_16_plus END) AS county_sum"
            "  FROM {object}"
            "  GROUP BY year, citizenship_status"
            ") WHERE state_total IS NOT NULL AND county_sum IS NOT NULL"
            "  AND county_sum >= state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "metrics_never_null_on_served_rows",
        "description": (
            "Completeness and the MOE co-null rule in one: every served row "
            "carries all eight estimates and all eight margins. Unpublished "
            "geographies are dropped (never served as NULL), S0501 carries no "
            "annotation sentinel in vintages 2020-2024, and no cell is "
            "controlled, so a NULL in any metric column - estimate or margin - "
            "can only be a transform defect or a new sentinel in a future "
            "vintage, and must be looked at, not passed."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE "
            + " OR ".join(f"{c} IS NULL" for c in METRIC_COLUMNS)
        ),
        "mustBe": 0,
    },
    {
        "name": "district_code_always_null",
        "description": (
            "Structural fact: this topic collects state and county geography "
            "only (the Census publishes S0501 for just 27 of 182 unified school "
            "districts, so the district level was not collected), so no "
            "district rows are served and district_code is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE district_code IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "tract_geoid_always_null",
        "description": (
            "Structural fact: S0501 is NULL at every census tract, so no tract "
            "rows are served and tract_geoid is NULL on every row."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
        "mustBe": 0,
    },
]


def read_level(vintage: int, level: str, manifest: TransformManifest) -> pl.DataFrame:
    """Read + join the request batches for one (vintage, level) into one wide frame.

    The join is on the geography components (never row position) and must be
    1:1 with agreeing NAME values; every batch file must carry exactly the
    variables the downloader put in that batch.
    """
    geo = GEO_COMPONENTS[level]
    joined: pl.DataFrame | None = None
    for batch_no, batch_vars in enumerate(BATCH_VARIABLES, start=1):
        path = BRONZE_DIR / _acs.subject_bronze_file_name(
            vintage, level, batch=batch_no
        )
        if not path.exists():
            raise FileNotFoundError(f"pinned bronze file missing: {path}")
        df, loss = _acs.read_acs_bronze(path)
        manifest.record_read_loss(
            vintage, path.name, loss["raw_rows"], loss["parsed_rows"]
        )
        manifest.record_file(path, vintage, ERA, df.height, df.columns)
        _acs.require_columns(df, ["NAME", *geo, *batch_vars], path.name)
        part = df.select("NAME", *geo, *batch_vars)
        if joined is None:
            joined = part
            continue
        merged = joined.join(part, on=geo, how="inner", suffix="_b")
        if not (merged.height == joined.height == part.height):
            raise ValueError(
                f"{path.name}: batch join on {geo} is not 1:1 "
                f"({joined.height} x {part.height} -> {merged.height} rows)"
            )
        mismatched = merged.filter(pl.col("NAME") != pl.col("NAME_b"))
        if mismatched.height:
            raise ValueError(
                f"{path.name}: NAME disagrees between batches for "
                f"{mismatched.select(geo).head(5).to_dicts()}"
            )
        joined = merged.drop("NAME_b")
    assert joined is not None
    if joined.select(geo).is_duplicated().any():
        raise ValueError(f"{level} {vintage}: duplicate geography rows in bronze")
    # One bronze row per geography per (vintage, level) - the batches are the
    # same rows split by column, so the count is recorded once, after the join.
    manifest.record_bronze(vintage, joined.height)
    return joined


def cast_cells(df: pl.DataFrame, label: str) -> pl.DataFrame:
    """Type the pinned cells: counts -> Int64, percents -> Float64 (still 0-100).

    ``strict=False`` lets the JSON nulls through as NULL, so two guards make
    sure nothing else slips: every percent string must carry at most one
    decimal (the precision the proportions inherit), and every non-null
    string must have parsed (no sentinels or annotations exist in this
    source, so a parse loss is schema drift and hard-fails).
    """
    bad_precision = df.select(
        [
            (pl.col(v).is_not_null() & ~pl.col(v).str.contains(PERCENT_RE))
            .sum()
            .alias(v)
            for v in PERCENT_VARIABLES
        ]
    ).row(0)
    offenders = [v for v, n in zip(PERCENT_VARIABLES, bad_precision) if n]
    if offenders:
        raise ValueError(
            f"{label}: percent cells with more than one decimal or a non-numeric "
            f"value in {offenders[:5]} - the served precision would change"
        )
    typed = df.with_columns(
        [pl.col(v).cast(pl.Int64, strict=False) for v in COUNT_VARIABLES]
        + [pl.col(v).cast(pl.Float64, strict=False) for v in PERCENT_VARIABLES]
    )
    before = df.select([pl.col(v).is_not_null().sum() for v in VARIABLES]).row(0)
    after = typed.select([pl.col(v).is_not_null().sum() for v in VARIABLES]).row(0)
    lost = [v for v, b, a in zip(VARIABLES, before, after) if b != a]
    if lost:
        raise ValueError(f"{label}: non-null strings failed to parse in {lost[:5]}")
    return typed


def drop_unpublished(
    df: pl.DataFrame, vintage: int, level: str, manifest: TransformManifest
) -> tuple[pl.DataFrame, list[str]]:
    """Drop geographies the Census does not publish S0501 for; return kept + names.

    Nullness must be all-or-nothing per geography row (the structure doc's
    finding, re-verified here): a partially NULL row would break the
    five-rows-per-geography shape and hard-fails so a human decides. The
    all-NULL rows are unpublished (below the foreign-born publication
    threshold) - dropped, never served as NULL or imputed - and the drop is
    recorded per vintage.
    """
    is_null = [pl.col(v).is_null() for v in VARIABLES]
    any_null, all_null = pl.any_horizontal(is_null), pl.all_horizontal(is_null)
    partial = df.filter(any_null & ~all_null)
    if partial.height:
        raise ValueError(
            f"{level} {vintage}: {partial.height} geography row(s) are partially "
            f"NULL (expected all-or-nothing): {partial['NAME'].head(5).to_list()}"
        )
    unpublished = df.filter(all_null)
    kept = df.filter(~all_null)
    if unpublished.height:
        sample = unpublished["NAME"].head(3).to_list()
        logger.info(
            f"{level} {vintage}: dropping {unpublished.height} of {df.height} "
            f"unpublished geographies (every S0501 cell JSON null), e.g. "
            f"{sample}; serving {kept.height}"
        )
        manifest.record_filtered(
            vintage,
            unpublished.height,
            f"unpublished {level} geography: every S0501 cell JSON null "
            "(county below the foreign-born publication threshold)",
        )
    if level == "states" and kept.height != 1:
        raise ValueError(
            f"states {vintage}: expected the one state row, got {kept.height}"
        )
    names = sorted(kept["NAME"].str.replace(" County, Georgia", "").to_list())
    return kept, names


def to_long(
    df: pl.DataFrame, vintage: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Unpivot the five citizenship column blocks into tidy rows, wide over metrics.

    Row 048 (the universe count) and its MOE stay integer persons; every
    percent row and its MOE are divided by 100 to a proportion (published to
    one decimal percent, so three decimals as a proportion). The column id
    rides along as _column so the categorical map is recorded on observed
    data.
    """
    frames: list[pl.DataFrame] = []
    for column, status in CITIZENSHIP_BY_COLUMN.items():
        exprs: list[pl.Expr] = [
            pl.lit(vintage, dtype=pl.Int32).alias("year"),
            pl.col("county_fips"),
            pl.col("district_code"),
            pl.col("tract_geoid"),
            pl.lit(column).alias("_column"),
            pl.lit(status).alias("citizenship_status"),
        ]
        for row, metric in ROW_TO_METRIC.items():
            est, moe = pl.col(f"{cell(column, row)}E"), pl.col(f"{cell(column, row)}M")
            if row != COUNT_ROW:
                est, moe = est / 100.0, moe / 100.0
            exprs += [est.alias(metric), moe.alias(f"{metric}_moe")]
        exprs.append(pl.col("detail_level"))
        frames.append(df.select(exprs))
    long = pl.concat(frames)
    manifest.record_categorical(
        column="citizenship_status",
        map_dict=CITIZENSHIP_BY_COLUMN,
        bronze_series=long["_column"],
        gold_series=long["citizenship_status"],
    )
    return long.drop("_column")


def transform_level(
    vintage: int, level: str, manifest: TransformManifest
) -> tuple[pl.DataFrame, list[str]]:
    """Bronze (vintage, level) -> tidy citizenship rows + the served geography names."""
    label = f"{level} {vintage}"
    df = read_level(vintage, level, manifest)
    df = cast_cells(df, label)
    df, names = drop_unpublished(df, vintage, level, manifest)
    # Defensive: no sentinel appears in 2020-2024 (module docstring), but a
    # future vintage's annotation must be NULLed + recorded, never served.
    df = _acs.null_sentinels(df, list(VARIABLES), manifest, vintage)
    df = _acs.assemble_geography(df, level)
    return to_long(df, vintage, manifest), names


def check_bronze_inventory() -> None:
    """Hard-fail on an unexpected or missing bronze file.

    A file outside the pinned vintage x level x batch set (a new vintage, a
    district pull) must go through /bronze-data-structure and be added to the
    pins - it is never silently ingested or ignored.
    """
    expected = {
        _acs.subject_bronze_file_name(v, lv, batch=b)
        for v in _acs.VINTAGES
        for lv in LEVELS
        for b in range(1, len(BATCH_VARIABLES) + 1)
    }
    present = {p.name for p in BRONZE_DIR.glob("*.json")}
    unexpected = sorted(present - expected)
    missing = sorted(expected - present)
    if unexpected or missing:
        raise ValueError(
            f"bronze inventory drift in {BRONZE_DIR}: unexpected={unexpected} "
            f"missing={missing}"
        )
    for name in present:
        if not FILE_RE.match(name):
            raise ValueError(f"unexpected bronze file name: {name}")


def record_cross_checks(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Note the hierarchy and share-identity figures for the data review.

    The contract's quality SQL enforces the same invariants at validation
    time; this note makes the actual mismatch counts and maximum deviations
    reviewable without re-deriving them.
    """
    count = pl.col("num_population_16_plus")
    wide = df.group_by(["year", "county_fips"]).agg(
        count.filter(pl.col("citizenship_status") == "all").first().alias("all"),
        count.filter(pl.col("citizenship_status") == "native").first().alias("nat"),
        count.filter(pl.col("citizenship_status") == "foreign_born")
        .first()
        .alias("fb"),
        count.filter(pl.col("citizenship_status") == "naturalized")
        .first()
        .alias("ntz"),
        count.filter(pl.col("citizenship_status") == "noncitizen").first().alias("nc"),
    )
    h1 = wide.filter(pl.col("all") != pl.col("nat") + pl.col("fb")).height
    h2 = wide.filter(pl.col("fb") != pl.col("ntz") + pl.col("nc")).height
    dev = df.select(
        (
            pl.col("labor_force_participation_rate")
            + pl.col("pct_not_in_labor_force")
            - 1
        )
        .abs()
        .max()
        .alias("in_plus_not_in_minus_one"),
        (
            pl.col("pct_employed")
            + pl.col("pct_unemployed")
            - pl.col("pct_civilian_labor_force")
        )
        .abs()
        .max()
        .alias("employed_plus_unemployed_minus_civilian"),
        (
            pl.col("pct_civilian_labor_force")
            + pl.col("pct_armed_forces")
            - pl.col("labor_force_participation_rate")
        )
        .abs()
        .max()
        .alias("civilian_plus_armed_minus_in"),
        (
            pl.col("unemployment_rate")
            - pl.col("pct_unemployed") / pl.col("pct_civilian_labor_force")
        )
        .abs()
        .max()
        .alias("unemployment_rate_minus_unemployed_over_civilian"),
    ).row(0, named=True)
    if h1 or h2:
        logger.warning(f"Hierarchy mismatches on num_population_16_plus: {h1} / {h2}")
    else:
        logger.info(
            f"Hierarchy holds exactly on all {wide.height} year x geography groups"
        )
    manifest.add_note(
        "citizenship_hierarchy_on_population_16_plus",
        {
            "groups": wide.height,
            "all_ne_native_plus_foreign_born": h1,
            "foreign_born_ne_naturalized_plus_noncitizen": h2,
        },
    )
    manifest.add_note(
        "share_identity_max_abs_deviation",
        {k: (None if v is None else round(float(v), 6)) for k, v in dev.items()},
    )


def _contract_columns() -> list[dict]:
    """The in-code schema declaration, in STANDARD_COLUMNS order (no detail_level)."""
    share_of_population = (
        "Published as a one-decimal percent of the population 16 and over "
        "and served as a proportion (divided by 100). Do not multiply by "
        "num_population_16_plus to rebuild a headcount - the rounding makes "
        "such counts false precision."
    )
    moe = (
        "90 percent margin of error for {col}, in the same unit as the "
        "estimate (a proportion: published percentage points divided by 100). "
        "Never the headline metric."
    )
    never_null = (
        "Never NULL on a served row: unpublished geographies are dropped, and "
        "S0501 carries no annotation sentinel in vintages 2020-2024."
    )
    moe_null = (
        "Never NULL on a served row in vintages 2020-2024. A NULL margin "
        "beside a present estimate would be a controlled estimate (no "
        "sampling error published), never suppression."
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                "ACS 5-year vintage END year: 2024 covers the pooled 2020-2024 "
                "survey period. Consecutive vintages overlap."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13135",
            "description": (
                "5-digit county FIPS code (state 13 + county). Populated only "
                "on county-level rows; NULL on the state row. Only the 20 to "
                "24 counties the Census publishes S0501 for appear (a "
                "foreign-born population threshold)."
            ),
        },
        {
            "name": "district_code",
            "type": "string",
            "description": (
                "Always NULL: this topic collects state and county geography "
                "only. The Census publishes S0501 for just 27 of Georgia's 182 "
                "unified school districts (2024 vintage), so the district "
                "level was not collected and no district rows are served. "
                "Kept for the census domain's standard key shape."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: S0501 is NULL at every census tract, so no tract "
                "rows are served. Kept for the census domain's standard key "
                "shape."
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
                + " In this topic the universe is the population 16 years and "
                "over (S0501 columns C01-C05, EMPLOYMENT STATUS rows)."
            ),
        },
        {
            "name": "num_population_16_plus",
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 1152869,
            "null_meaning": never_null,
            "short_description": (
                "Estimated people 16 and over in the citizenship category - "
                "the base every share is a percent of."
            ),
            "description": (
                "ACS 5-year estimate of the population 16 years and over in "
                "the citizenship_status category (S0501 row 'Population 16 "
                "years and over'), a count of persons. The denominator of "
                "labor_force_participation_rate and of every other share except "
                "unemployment_rate. The count the shares were computed from "
                "is unrounded; the published shares are rounded, so shares "
                "times this count are approximate."
            ),
        },
        {
            "name": "num_population_16_plus_moe",
            "type": "int64",
            "unit": "count",
            "null_meaning": moe_null,
            "description": (
                "90 percent margin of error for num_population_16_plus, as "
                "published (integer persons). Never the headline metric."
            ),
        },
        {
            "name": "labor_force_participation_rate",
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "label": "Labor Force Participation Rate",
            "example": 0.712,
            "null_meaning": never_null,
            "short_description": (
                "Share of people 16+ who are working or looking for work "
                "(civilian labor force plus Armed Forces)."
            ),
            "description": (
                "Labor-force participation: the share of the population 16 "
                "and over that is in the labor force - employed, unemployed "
                "and looking, or in the Armed Forces (S0501 row 'In labor "
                "force'). Equals pct_civilian_labor_force + pct_armed_forces "
                "and 1 - pct_not_in_labor_force, within rounding. "
                + share_of_population
                + " The numerator count is not published, so only the "
                "denominator is served."
            ),
        },
        {
            "name": "labor_force_participation_rate_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": moe_null,
            "description": moe.format(col="labor_force_participation_rate"),
        },
        {
            "name": "pct_civilian_labor_force",
            "type": "float64",
            "unit": "proportion",
            "example": 0.71,
            "null_meaning": never_null,
            "short_description": (
                "Share of people 16+ in the civilian labor force (employed "
                "plus unemployed, excluding Armed Forces)."
            ),
            "description": (
                "Share of the population 16 and over in the civilian labor "
                "force - employed or unemployed, excluding the Armed Forces "
                "(S0501 row 'Civilian labor force'). Equals pct_employed + "
                "pct_unemployed within rounding, and is the base of "
                "unemployment_rate. " + share_of_population
            ),
        },
        {
            "name": "pct_civilian_labor_force_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": moe_null,
            "description": moe.format(col="pct_civilian_labor_force"),
        },
        {
            "name": "pct_employed",
            "type": "float64",
            "unit": "proportion",
            "example": 0.683,
            "null_meaning": never_null,
            "short_description": (
                "Share of people 16+ who are employed (the employment-to-"
                "population ratio)."
            ),
            "description": (
                "Share of the population 16 and over that is employed in the "
                "civilian labor force (S0501 row 'Employed') - the "
                "employment-to-population ratio, not the share of the labor "
                "force that has a job. " + share_of_population
            ),
        },
        {
            "name": "pct_employed_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": moe_null,
            "description": moe.format(col="pct_employed"),
        },
        {
            "name": "pct_unemployed",
            "type": "float64",
            "unit": "proportion",
            "example": 0.027,
            "null_meaning": never_null,
            "short_description": (
                "Share of ALL people 16+ who are unemployed - smaller than "
                "the unemployment rate, which is a share of the labor force."
            ),
            "description": (
                "Share of the population 16 and over that is unemployed - "
                "without a job, available, and actively looking (S0501 row "
                "'Unemployed') - as a share of everyone 16+, NOT of the labor "
                "force. For the conventional unemployment rate use "
                "unemployment_rate, which divides by the civilian labor "
                "force instead. " + share_of_population
            ),
        },
        {
            "name": "pct_unemployed_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": moe_null,
            "description": moe.format(col="pct_unemployed"),
        },
        {
            "name": "unemployment_rate",
            "type": "float64",
            "unit": "proportion",
            "example": 0.037,
            "null_meaning": never_null,
            "short_description": (
                "Unemployed as a share of the civilian labor force - the "
                "conventional unemployment rate."
            ),
            "description": (
                "Unemployment rate: the unemployed as a proportion of the "
                "CIVILIAN LABOR FORCE, not of the population 16+ (S0501 row "
                "'Unemployed - Percent of civilian labor force'). Served as "
                "published (one-decimal percent divided by 100), never "
                "recomputed from the rounded shares; it reproduces "
                "pct_unemployed / pct_civilian_labor_force within 0.002. "
                "Published zeros are real: a county subgroup with no "
                "unemployed respondents in the sample reports 0.0."
            ),
        },
        {
            "name": "unemployment_rate_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": moe_null,
            "description": moe.format(col="unemployment_rate"),
        },
        {
            "name": "pct_armed_forces",
            "type": "float64",
            "unit": "proportion",
            "example": 0.003,
            "null_meaning": never_null,
            "short_description": "Share of people 16+ serving in the Armed Forces.",
            "description": (
                "Share of the population 16 and over in the Armed Forces "
                "(S0501 row 'Armed Forces'), the non-civilian part of the "
                "labor force. Published zeros are real (no Armed Forces "
                "respondents in the sample). " + share_of_population
            ),
        },
        {
            "name": "pct_armed_forces_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": moe_null,
            "description": moe.format(col="pct_armed_forces"),
        },
        {
            "name": "pct_not_in_labor_force",
            "type": "float64",
            "unit": "proportion",
            "example": 0.288,
            "null_meaning": never_null,
            "short_description": (
                "Share of people 16+ neither working nor looking for work "
                "(students, retirees, caregivers, others)."
            ),
            "description": (
                "Share of the population 16 and over not in the labor force - "
                "neither employed, unemployed and looking, nor in the Armed "
                "Forces: students, retirees, caregivers, the disabled, and "
                "discouraged workers (S0501 row 'Not in labor force'). Equals "
                "1 - labor_force_participation_rate within rounding. "
                + share_of_population
            ),
        },
        {
            "name": "pct_not_in_labor_force_moe",
            "type": "float64",
            "unit": "proportion",
            "null_meaning": moe_null,
            "description": moe.format(col="pct_not_in_labor_force"),
        },
    ]


def _limitations(coverage: dict[int, dict]) -> str:
    """Compose limitations with the county-coverage caveat FIRST.

    Data Talk grounds its narrator on a sentence-truncated 500-char prefix of
    this text, so the analytically dangerous facts - partial county coverage,
    the citizenship hierarchy, shares vs counts - precede the ACS period
    boilerplate. The shared four-level prose (_acs.compose_limitations) is not
    used: its SDU and tract clauses do not apply to a state + county topic.
    """
    per_vintage = ", ".join(
        f"{c['served_counties']} in {year}" for year, c in sorted(coverage.items())
    )
    counts = [c["served_counties"] for c in coverage.values()]
    return (
        f"County coverage is PARTIAL: the Census publishes S0501 for only "
        f"{min(counts)} to {max(counts)} of Georgia's 159 counties per vintage "
        f"({per_vintage}) - the counties above a FOREIGN-BORN population "
        "threshold, not a total-population cut (2024 vintage: Bibb County, "
        "roughly 157,000 people, is unpublished; Barrow, roughly 90,000, is "
        "published) - and the published set "
        "shifts by vintage as counties cross it. Unpublished counties are "
        "absent from this table (not NULL, not zero, not imputed), so summing "
        "county rows never reproduces the state; the state row is always "
        "published; no school-district or tract geography is served at all. "
        "Statewide figures are complete; county figures cover metro Atlanta "
        "and the larger immigrant-receiving counties only. citizenship_status "
        "is a hierarchy, not a partition: all = native + foreign_born and "
        "foreign_born = naturalized + noncitizen, so never sum across it; the "
        "ACS asks citizenship, not legal status, so noncitizen covers lawful "
        "permanent residents, temporary visa holders, humanitarian migrants, "
        "and unauthorized migrants alike. num_population_16_plus is a count "
        "of persons; every other metric is a share published to one decimal "
        "percent and served as a proportion (three decimals). Do not multiply "
        "a share by the count to rebuild a headcount - the rounding makes such "
        "counts and their margins false precision - and note that "
        "unemployment_rate is a share of the CIVILIAN LABOR FORCE while "
        "pct_unemployed is a share of everyone 16 and over. ACS 5-year period "
        "estimates: the year column is the vintage END year and each estimate "
        "pools five years of survey responses (2024 = 2020-2024). Consecutive "
        "vintages share about 80%% of their sample, so the series is heavily "
        "smoothed - never difference overlapping vintages as if they were "
        "annual change. Estimates are survey-based and carry 90%% margins of "
        "error (the *_moe columns, in the same unit as their estimate); county "
        "margins on the citizenship subgroups reach 10 to 12 percentage "
        "points. State and county rows serve vintages 2020-2024 only: the "
        "state row has NULL county_fips, county rows carry county_fips, and "
        "district_code and tract_geoid are NULL on every row."
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    check_bronze_inventory()

    # Pinned vintage x level loop (not a glob): every (vintage, level) is two
    # batch files joined on geography, so the unit of work is the pair.
    frames: list[pl.DataFrame] = []
    coverage: dict[int, dict] = {}
    for vintage in _acs.VINTAGES:
        for level in LEVELS:
            logger.info(f"Processing {level} {vintage}")
            long, names = transform_level(vintage, level, manifest)
            frames.append(long)
            if level == "counties":
                coverage[vintage] = {
                    "bronze_counties": 159,
                    "served_counties": len(names),
                    "served_names": names,
                }
    manifest.add_note("county_coverage", coverage)

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (a pinned pull yields exactly one row per key and the
    # guard above proves it); the explicit sort_col keeps the decision recorded.
    combined = deduplicate_by_levels(
        combined, DEDUP_KEYS, sort_col="num_population_16_plus"
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # No §4b mask: every served value is inside its unit's range and no
    # sentinel exists (module docstring); the contract range checks guard it.

    record_cross_checks(combined, manifest)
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
            "Labor-force status of the population 16 years and over by "
            "nativity and citizenship from the American Community Survey "
            "5-year estimates (subject table S0501, Selected Characteristics "
            "of the Native and Foreign-Born Populations - the EMPLOYMENT "
            "STATUS rows), for Georgia and the 20 to 24 counties the Census "
            "publishes it for, vintages 2020-2024: the population 16+ (a "
            "count) and its labor-force participation (the headline metric), "
            "civilian labor force, employed, unemployed, Armed Forces and "
            "not-in-labor-force shares plus the unemployment rate (a share of "
            "the civilian labor force), for the total, native, foreign-born, "
            "naturalized-citizen and noncitizen populations, each with its "
            "90 percent margin of error."
        ),
        title="Labor Force Status by Nativity (ACS)",
        summary=(
            "How Georgia's native-born, foreign-born, naturalized and "
            "noncitizen residents 16 and over participate in the labor force - "
            "participation, employment and unemployment rates from ACS 5-year "
            "estimates for the state and its larger immigrant-receiving "
            "counties."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSST5Y2024.S0501?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=_limitations(coverage),
        # Override the derived usage prose: it would advertise joins on
        # district_code and tract_geoid, which are NULL on every row here.
        usage=(
            "Star-schema fact table at state and county grain, one row per "
            "year x geography x citizenship_status. Join the counties "
            "dimension on county_fips (NULL on the state row); district_code "
            "and tract_geoid are always NULL. Only the 20 to 24 counties the "
            "Census publishes appear - filter citizenship_status to one value "
            "and never sum across it. Read directly with DuckDB over Parquet."
        ),
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # No suppression markers exist in this source (unpublished geographies
        # are dropped, not served), and every published zero is a real share.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[_nativity.CITIZENSHIP_STATUS_NON_ADDITIVE],
        search_aliases={
            "en": [
                "labor force participation",
                "workforce participation",
                "employment rate",
                "immigrant workers",
                "immigrant unemployment",
                "foreign-born workers",
                "not in labor force",
                "jobs",
                "immigrants",
            ],
            "es": [
                "participación laboral",
                "tasa de participación",
                "fuerza laboral",
                "trabajadores inmigrantes",
                "desempleo de inmigrantes",
                "tasa de empleo",
                "empleo",
                "trabajo",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("labor_force_by_nativity transform complete")


if __name__ == "__main__":
    main()
