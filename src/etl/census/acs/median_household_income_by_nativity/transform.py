"""Transform ACS S0501 row 101 into median_household_income_by_nativity gold.

One row per year x geography x ``citizenship_status`` carrying the median income
of households (``median_household_income``, the key metric) by the nativity /
citizenship of the HOUSEHOLDER, with its 90 percent margin of error, from
subject table S0501 (Selected Characteristics of the Native and Foreign-Born
Populations), the single "Median Household income (dollars)" row. State and
county grain only, vintages 2020-2024 (decision D9). Single era: the pinned
cells sit at the same ids in every vintage (the row is ``_101`` throughout, but
it is pinned PER VINTAGE in the downloader because subject-table rows are
renumbered in general), so there is no column-based era detection - schema
drift hard-fails via ``require_columns`` instead.

Measure-family verdict (structure doc, re-confirmed): SINGLE TOPIC. One
statistic (the median of household income) over one axis, with the margin as
its same-event uncertainty variant (criterion 4). The bronze directory also
holds a SECOND family - B06011, the median income of INDIVIDUALS 15 and over
with income, by place of birth - which is a different universe and a
different quantity, and is NOT this topic.

Collected, not transformed (Shane, 2026-09-23)
-----------------------------------------------

The B06011 detailed-table files share this bronze directory and are never
read here: the file glob and the inventory pin exclude them (the freshness
gate still checksums the whole directory, which is fine). They could become
their own topic (``median_income_by_nativity``, four levels) without new
bronze work. The twenty files, ``acs5_{vintage}_{level}_b1.json``:

- 2020: acs5_2020_states_b1.json, acs5_2020_counties_b1.json,
  acs5_2020_districts_b1.json, acs5_2020_tracts_b1.json
- 2021: acs5_2021_states_b1.json, acs5_2021_counties_b1.json,
  acs5_2021_districts_b1.json, acs5_2021_tracts_b1.json
- 2022: acs5_2022_states_b1.json, acs5_2022_counties_b1.json,
  acs5_2022_districts_b1.json, acs5_2022_tracts_b1.json
- 2023: acs5_2023_states_b1.json, acs5_2023_counties_b1.json,
  acs5_2023_districts_b1.json, acs5_2023_tracts_b1.json
- 2024: acs5_2024_states_b1.json, acs5_2024_counties_b1.json,
  acs5_2024_districts_b1.json, acs5_2024_tracts_b1.json

Only the ten ``acs5subject_{vintage}_{level}_b1.json`` files (S0501; states +
counties) are read.

Decisions this module owns
--------------------------

- **Unpublished geographies are dropped, never served as NULL.** The API
  returns JSON ``null`` for every S0501 cell in a county the Census does not
  publish the table for - 135-139 of 159 counties per vintage (a foreign-born
  population threshold, not a total-population cut). Nullness is verified to
  be all-or-nothing per geography row on the RAW cells (a partially NULL row
  hard-fails so a human decides), the all-NULL rows are dropped before the
  unpivot with a ``record_filtered`` event per vintage, and the state row is
  always published. This follows the topic guidance of 2026-09-23 (the
  structure doc offered keep-or-drop) and matches ``labor_force_by_nativity``
  and ``occupation_by_nativity``. Coverage is the first sentence of
  ``limitations``.
- **Sentinels are NULLed AFTER the unpublished cut, never before.** ACS
  annotation sentinels are published numbers, not JSON nulls: Coweta County's
  2020 noncitizen-household median is ``-666666666`` with margin
  ``-222222222`` (too few sampled households to compute a median). Running
  ``_acs.null_sentinels`` first would turn that row into a "partially NULL"
  geography and trip the all-or-nothing gate; run second, it NULLs the pair
  in place (row kept, mask recorded) and the served row correctly carries a
  NULL median. The full family (-222222222, -333333333, -666666666, ...) is
  gated; only that one pair occurs in the S0501 files 2020-2024 (the
  structure doc's other sentinel counts belong to the untransformed B06011
  files).
- **Two distinct NULL meanings on the margin.** A NULL median (uncomputable,
  -666666666) always pairs with a NULL margin (-222222222). A NULL margin
  BESIDE a present median means the median is censored at a scale end
  (250001 / 2499) and the Census marks the margin "not appropriate"
  (-333333333) - an open-ended interval, NOT the controlled-estimate case seen
  in count tables. Neither jam value nor -333333333 occurs in 2020-2024, but
  the ``null_meaning`` prose and the ``moe_null_iff_jam_value`` check make the
  distinction enforceable at rest.
- **Top/bottom codes are real jam values, preserved + documented.** 250001 =
  "$250,000 or more" and 2499 = "$2,499 or less" are censored medians, not
  errors (domain rule: extreme-but-real); they are declared via
  ``jam_values`` and bound the ``within_censoring_window`` check. A median
  OUTSIDE [2499, 250001] is impossible (the source censors at both ends) and
  is NULLed by the section 4b helper - none in 2020-2024.
- **``citizenship_status`` is the shared five-value HIERARCHY** from
  ``_nativity.py`` (never edited here), mapped from S0501 columns C01-C05 via
  ``S0501_COLUMN_TO_CITIZENSHIP_STATUS``: all = native + foreign_born and
  foreign_born = naturalized + noncitizen on the HOUSEHOLD universe. Medians
  are never summed, so there is no partition check and no ``moe_sum``; the
  hierarchy is instead checked through the pooled-median bracketing property
  (below).
- **Pooled-median bracketing as the cross-row invariant.** The median of a
  union of two groups lies between the two groups' medians (for monotone
  interpolated CDFs, F(min) <= 0.5 <= F(max)), so the 'all' median must lie
  within [native, foreign_born] and the foreign_born median within
  [naturalized, noncitizen]. Verified 2026-09-23: 0 violations over all 118
  published year x geography groups. Authored as two exact, NULL-guarded
  quality checks - the cheapest guard against a column-swap in the unpivot.
- **Column names align with the served ``median_household_income`` topic**
  (B19013 + race iterations B19013B-I; its all rows equal this topic's S0501
  C01 medians): ``median_household_income`` / ``median_household_income_moe``,
  Int64, unit ``currency`` (no derived range check; the censoring-window
  check plays that role).
- **Dollars are each vintage's inflation-adjusted dollars** - comparable
  across geographies and citizenship groups within a vintage, not across
  vintages without a deflator (stated in ``limitations``).
- **Dedup tie-break is a documented no-op**: one pinned pull per (vintage,
  level) yields exactly one row per natural key, and
  ``assert_no_natural_key_collisions`` proves it before dedup runs; the
  explicit ``sort_col`` keeps the decision recorded per the standards.
- Metric casts use ``strict=False`` (the standards' default) followed by a
  parse-loss guard that hard-fails if any non-null string failed to parse:
  the source is verified all-numeric with JSON ``null`` as its only
  missingness, so a parse loss is schema drift, not suppression.

Usage:
    uv run python -m src.etl.census.acs.median_household_income_by_nativity.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.median_household_income_by_nativity.download import (
    B06011_LEVELS,
    BRONZE_DIR,
    S0501_COLUMNS,
    S0501_LEVELS,
    S0501_MEDIAN_HH_INCOME_ROW,
    s0501_variables,
    subject_file_name,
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

TOPIC = "median_household_income_by_nativity"
GOLD_DIR = Path("data/gold/census/median_household_income_by_nativity")

# One era: the pinned cells carry identical ids and labels in every vintage.
ERA = "acs5subject"
TABLE = "S0501"

# The S0501 family this transform reads, and the B06011 family it recognises
# and skips (collected, not transformed - module docstring). Any other name
# in the directory is drift and hard-fails in check_bronze_inventory().
SUBJECT_FILE_RE = re.compile(
    r"^acs5subject_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b(?P<batch>\d+)\.json$"
)

# Geography components the API appends per level (zero-padded strings, never
# cast to int); the county_fips inputs.
GEO_COMPONENTS: dict[str, list[str]] = {
    "states": ["state"],
    "counties": ["state", "county"],
}

# S0501 column block -> shared citizenship_status value (the categorical axis
# IS the column id; recorded on the manifest so the review has 100% coverage
# of which block landed on which value). Reused from _nativity, never edited.
CITIZENSHIP_BY_COLUMN: dict[str, str] = _nativity.S0501_COLUMN_TO_CITIZENSHIP_STATUS
# The map must cover exactly the downloader's pinned columns and draw only from
# the shared vocabulary - a drift here would otherwise surface as an enum or
# require_columns failure far from its cause.
assert tuple(CITIZENSHIP_BY_COLUMN) == tuple(S0501_COLUMNS), "pinned columns drifted"
assert tuple(CITIZENSHIP_BY_COLUMN.values()) == _nativity.CITIZENSHIP_STATUS_VALUES
# The downloader's own file-name helper and the shared one must agree, so the
# files the transform pins are the files the downloader wrote.
assert all(
    subject_file_name(v, lv) == _acs.subject_bronze_file_name(v, lv)
    for v in _acs.VINTAGES
    for lv in S0501_LEVELS
), "subject bronze file naming drifted between download.py and _acs.py"
assert all(v in S0501_MEDIAN_HH_INCOME_ROW for v in _acs.VINTAGES), "row not pinned"

MEDIAN = "median_household_income"
MEDIAN_MOE = "median_household_income_moe"
METRIC_COLUMNS: list[str] = [MEDIAN, MEDIAN_MOE]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "citizenship_status",
    MEDIAN,
    MEDIAN_MOE,
    "detail_level",
]
TARGET_TYPES: dict[str, type[pl.DataType]] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "citizenship_status": pl.Utf8,
    # Published whole dollars (estimate and margin alike).
    MEDIAN: pl.Int64,
    MEDIAN_MOE: pl.Int64,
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
    _acs.LEVEL_TO_DETAIL[level]: (
        _acs.GEO_KEYS_BY_DETAIL[_acs.LEVEL_TO_DETAIL[level]] + ["citizenship_status"]
    )
    for level in S0501_LEVELS
}

# The Census censors every published income median at both scale ends. The
# codes are real jam values (preserved + documented); a median outside the
# window is impossible and is NULLed by _null_impossible_values.
BOTTOM_CODE = 2499
TOP_CODE = 250001
JAM_VALUES = [
    {
        "value": BOTTOM_CODE,
        "meaning": (
            "$2,499 or less (bottom-coded: the median falls in the lowest, "
            "under-$2,500 interval; shown as '2,500-' by the Census)"
        ),
    },
    {
        "value": TOP_CODE,
        "meaning": "$250,000 or more (top-coded; shown as '250,000+' by the Census)",
    },
]

# Pivot helper reused by the row-shape checks: the geography grain.
_GEO = "year, county_fips, district_code, tract_geoid"

QUALITY_CHECKS = [
    {
        "name": "median_household_income_within_censoring_window",
        "description": (
            "A published median household income lies inside the source's "
            f"censoring window [{BOTTOM_CODE}, {TOP_CODE}]: the Census "
            f"bottom-codes every income median at {BOTTOM_CODE} ('$2,499 or "
            f"less') and top-codes at {TOP_CODE} ('$250,000 or more'), so a "
            "value outside the window is impossible and would be the "
            "signature of a scale or column-swap error (unit currency derives "
            "no range check; the jam values themselves sit exactly on the "
            "bounds). NULL-guarded."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            f"WHERE {MEDIAN} IS NOT NULL "
            f"AND {MEDIAN} NOT BETWEEN {BOTTOM_CODE} AND {TOP_CODE}"
        ),
        "mustBe": 0,
    },
    {
        "name": "median_household_income_moe_non_negative",
        "description": (
            "A published margin of error is never negative (keeps the "
            "all-negative ACS annotation sentinel family enforceable at rest "
            "on the margin column). NULL-guarded."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            f"WHERE {MEDIAN_MOE} IS NOT NULL AND {MEDIAN_MOE} < 0"
        ),
        "mustBe": 0,
    },
    {
        "name": "moe_null_when_median_null",
        "description": (
            "Co-null rule: an uncomputable median (ACS -666666666) always "
            "pairs with an uncomputable margin (-222222222), so a NULL median "
            "never carries a margin. One such pair exists in 2020-2024 (Coweta "
            "County noncitizen households, vintage 2020). The converse is not "
            "an invariant: a censored (jam-value) median is published with no "
            "margin."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            f"WHERE {MEDIAN} IS NULL AND {MEDIAN_MOE} IS NOT NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "moe_null_iff_jam_value",
        "description": (
            "A published median has a NULL margin exactly when it is a "
            f"censored jam value ({BOTTOM_CODE} / {TOP_CODE}), where the "
            "Census marks the margin 'not appropriate' (-333333333, an "
            "open-ended interval - NOT a controlled estimate); every other "
            "published median carries a margin. Enforces both directions of "
            f"the {MEDIAN_MOE} null_meaning at rest. No jam value occurs in "
            "2020-2024, so today the check asserts that every published "
            "median carries a margin."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            f"WHERE {MEDIAN} IS NOT NULL "
            f"AND (({MEDIAN_MOE} IS NULL) "
            f"<> ({MEDIAN} IN ({BOTTOM_CODE}, {TOP_CODE})))"
        ),
        "mustBe": 0,
    },
    {
        "name": "all_median_between_native_and_foreign_born",
        "description": (
            "Pooled-median bracketing (the hierarchy check for a statistic "
            "that cannot be summed): all households = native + foreign-born "
            "households, and the median of a union lies between the medians "
            "of its two parts, so the 'all' median is within "
            "[LEAST(native, foreign_born), GREATEST(native, foreign_born)] "
            "per year x geography (exact; verified 0 violations over 118 "
            "groups in 2020-2024). Guards a column-swap in the unpivot. "
            "NULL-guarded; pivot-style, never a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'all'"
            f"        THEN {MEDIAN} END) AS total,"
            "    MAX(CASE WHEN citizenship_status = 'native'"
            f"        THEN {MEDIAN} END) AS native,"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            f"        THEN {MEDIAN} END) AS fb"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE total IS NOT NULL AND native IS NOT NULL AND fb IS NOT NULL"
            "  AND total NOT BETWEEN LEAST(native, fb) AND GREATEST(native, fb)"
        ),
        "mustBe": 0,
    },
    {
        "name": "foreign_born_median_between_naturalized_and_noncitizen",
        "description": (
            "The second hierarchy level by pooled-median bracketing: "
            "foreign-born households = naturalized + noncitizen households, "
            "so the foreign_born median is within [LEAST(naturalized, "
            "noncitizen), GREATEST(naturalized, noncitizen)] per year x "
            "geography (exact; verified 0 violations in 2020-2024). "
            "NULL-guarded, so the Coweta 2020 group (noncitizen median "
            "uncomputable) is skipped."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN citizenship_status = 'foreign_born'"
            f"        THEN {MEDIAN} END) AS fb,"
            "    MAX(CASE WHEN citizenship_status = 'naturalized'"
            f"        THEN {MEDIAN} END) AS nat,"
            "    MAX(CASE WHEN citizenship_status = 'noncitizen'"
            f"        THEN {MEDIAN} END) AS noncit"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE fb IS NOT NULL AND nat IS NOT NULL AND noncit IS NOT NULL"
            "  AND fb NOT BETWEEN LEAST(nat, noncit) AND GREATEST(nat, noncit)"
        ),
        "mustBe": 0,
    },
    {
        "name": "five_citizenship_rows_per_geography",
        "description": (
            "Shape the bracketing checks assume: every served year x "
            "geography carries exactly five citizenship_status rows and "
            "exactly one 'all' row with a non-NULL median (unpublished "
            "counties are absent entirely, never partially present; the "
            "all-households median is always computable where the table is "
            "published), so a missing or duplicated block surfaces as a "
            "failure instead of a silently skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(CASE WHEN citizenship_status = 'all'"
            f"          AND {MEDIAN} IS NOT NULL THEN 1 END) AS n_total"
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
            "citizenship rows do not inflate the tally. County coverage is "
            "partial by design and is not asserted."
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
        "name": "district_code_always_null",
        "description": (
            "Structural fact: this topic collects state and county geography "
            "only (the Census does not publish S0501 for most school "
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


def cell(column: str, vintage: int, suffix: str) -> str:
    """Pinned S0501 cell id for a (column block, vintage), e.g. S0501_C03_101E.

    The row number is pinned per vintage in the downloader (subject-table
    rows are renumbered between vintages in general; 2020-2024 all use 101).
    """
    return f"{TABLE}_{column}_{S0501_MEDIAN_HH_INCOME_ROW[vintage]}{suffix}"


def check_bronze_inventory() -> int:
    """Hard-fail on an unexpected or missing bronze file; return the skipped count.

    The S0501 set (vintage x level, one batch: 10 value variables + NAME is far
    under the API cap) must be exactly present. The B06011 ``acs5_*`` files
    are recognised by their pinned names and skipped (collected, not
    transformed - module docstring). Anything else - a new vintage, a
    district pull, a second batch - must go through /bronze-data-structure
    and be added to the pins; it is never silently ingested or ignored.
    """
    expected_subject = {
        _acs.subject_bronze_file_name(v, lv)
        for v in _acs.VINTAGES
        for lv in S0501_LEVELS
    }
    not_transformed = {
        _acs.bronze_file_name(v, lv) for v in _acs.VINTAGES for lv in B06011_LEVELS
    }
    present = {p.name for p in BRONZE_DIR.glob("*.json")}
    unexpected = sorted(present - expected_subject - not_transformed)
    missing = sorted(expected_subject - present)
    if unexpected or missing:
        raise ValueError(
            f"bronze inventory drift in {BRONZE_DIR}: unexpected={unexpected} "
            f"missing={missing}"
        )
    for name in expected_subject:
        if not SUBJECT_FILE_RE.match(name):
            raise ValueError(f"unexpected bronze file name: {name}")
    skipped = sorted(present & not_transformed)
    logger.info(
        f"Skipping {len(skipped)} B06011 file(s) (collected, not transformed; "
        f"Shane, 2026-09-23), e.g. {skipped[:2]}"
    )
    return len(skipped)


def read_level(vintage: int, level: str, manifest: TransformManifest) -> pl.DataFrame:
    """Read the one pinned bronze file for (vintage, level) as an all-Utf8 frame."""
    path = BRONZE_DIR / _acs.subject_bronze_file_name(vintage, level)
    if not path.exists():
        raise FileNotFoundError(f"pinned bronze file missing: {path}")
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, ERA, df.height, df.columns)
    manifest.record_bronze(vintage, df.height)
    geo = GEO_COMPONENTS[level]
    _acs.require_columns(df, ["NAME", *geo, *s0501_variables(vintage)], path.name)
    if df.select(geo).is_duplicated().any():
        raise ValueError(f"{level} {vintage}: duplicate geography rows in bronze")
    return df


def cast_cells(
    df: pl.DataFrame, variables: tuple[str, ...], label: str
) -> pl.DataFrame:
    """Type the pinned cells as Int64 (whole dollars); JSON nulls pass through as NULL.

    ``strict=False`` is the standards' default; the parse-loss guard makes
    sure nothing else slips through: the source is verified all-numeric (the
    annotation sentinels are numeric too and are handled downstream), so a
    non-null string that fails to parse is schema drift and hard-fails.
    """
    typed = df.with_columns([pl.col(v).cast(pl.Int64, strict=False) for v in variables])
    before = df.select([pl.col(v).is_not_null().sum() for v in variables]).row(0)
    after = typed.select([pl.col(v).is_not_null().sum() for v in variables]).row(0)
    lost = [v for v, b, a in zip(variables, before, after) if b != a]
    if lost:
        raise ValueError(f"{label}: non-null strings failed to parse in {lost[:5]}")
    return typed


def drop_unpublished(
    df: pl.DataFrame,
    variables: tuple[str, ...],
    vintage: int,
    level: str,
    manifest: TransformManifest,
) -> tuple[pl.DataFrame, list[str]]:
    """Drop geographies the Census does not publish S0501 for; return kept + names.

    Runs on the RAW cast cells, before sentinel NULLing (module docstring):
    JSON null is the "not published" signal and is all-or-nothing per
    geography row (the structure doc's finding, re-verified here), while a
    sentinel is a published number for a single uncomputable cell. A
    partially NULL row would break the five-rows-per-geography shape and
    hard-fails so a human decides. The all-NULL rows are unpublished (below
    the foreign-born publication threshold) - dropped, never served as NULL
    or imputed - and the drop is recorded per vintage.
    """
    is_null = [pl.col(v).is_null() for v in variables]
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
    """Unpivot the five citizenship column blocks into tidy rows.

    The column id rides along as ``_column`` so the categorical map is
    recorded on observed data. Values are already Int64 whole dollars with
    sentinels NULLed; nothing is rescaled.
    """
    frames = [
        df.select(
            pl.lit(vintage, dtype=pl.Int32).alias("year"),
            pl.col("county_fips"),
            pl.col("district_code"),
            pl.col("tract_geoid"),
            pl.lit(column).alias("_column"),
            pl.lit(status).alias("citizenship_status"),
            pl.col(cell(column, vintage, "E")).alias(MEDIAN),
            pl.col(cell(column, vintage, "M")).alias(MEDIAN_MOE),
            pl.col("detail_level"),
        )
        for column, status in CITIZENSHIP_BY_COLUMN.items()
    ]
    long = pl.concat(frames)
    manifest.record_categorical(
        column="citizenship_status",
        map_dict=CITIZENSHIP_BY_COLUMN,
        bronze_series=long["_column"],
        gold_series=long["citizenship_status"],
    )
    return long.drop("_column")


def transform_level(
    vintage: int, level: str, manifest: TransformManifest, flow: dict[int, dict]
) -> tuple[pl.DataFrame, list[str]]:
    """Bronze (vintage, level) -> tidy citizenship rows + the served geography names."""
    label = f"{level} {vintage}"
    variables = s0501_variables(vintage)
    df = read_level(vintage, level, manifest)
    df = cast_cells(df, variables, label)
    kept, names = drop_unpublished(df, variables, vintage, level, manifest)
    # Sentinels AFTER the unpublished cut (module docstring): the Coweta 2020
    # noncitizen pair is a published number, not a JSON null.
    kept = _acs.null_sentinels(kept, list(variables), manifest, vintage)
    kept = _acs.assemble_geography(kept, level)
    # Row-flow arithmetic for the review: gold rows = published geographies x 5.
    flow.setdefault(vintage, {})[level] = {
        "bronze_rows": df.height,
        "unpublished_dropped": df.height - kept.height,
        "published_geographies": kept.height,
        "rows_per_geography": len(CITIZENSHIP_BY_COLUMN),
    }
    return to_long(kept, vintage, manifest), names


def _null_impossible_values(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Section 4b: NULL values impossible on their scale; record every mask.

    A median outside the source's censoring window [2499, 250001] cannot be
    published (the Census bottom- and top-codes at exactly those values), and
    a negative margin cannot exist - either is a publication error, not data.
    The row and its other columns are kept; the margin of a masked median is
    masked with it (a margin on an impossible estimate is meaningless and
    would otherwise fail the co-null check). None occurs in 2020-2024; the
    gate exists so a future vintage's defect is masked and recorded rather
    than served (the censoring-window check stays enforceable).
    """
    bad_median = pl.col(MEDIAN).is_not_null() & (
        ~pl.col(MEDIAN).is_between(BOTTOM_CODE, TOP_CODE)
    )
    bad_moe = pl.col(MEDIAN_MOE).is_not_null() & (pl.col(MEDIAN_MOE) < 0)
    rules: list[tuple[str, pl.Expr, str]] = [
        (
            MEDIAN,
            bad_median,
            f"median outside the censoring window [{BOTTOM_CODE}, {TOP_CODE}] "
            "(impossible)",
        ),
        (
            MEDIAN_MOE,
            bad_median & pl.col(MEDIAN_MOE).is_not_null(),
            "margin of a median masked as impossible",
        ),
        (MEDIAN_MOE, bad_moe, "negative margin (impossible)"),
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


def record_cross_checks(df: pl.DataFrame, manifest: TransformManifest) -> None:
    """Note the pooled-median bracketing figures for the data review.

    The contract's quality SQL enforces the same invariants at validation
    time; this note makes the actual violation counts reviewable without
    re-deriving them, alongside the served value range.
    """
    med = pl.col(MEDIAN)
    wide = df.group_by(["year", "county_fips"]).agg(
        med.filter(pl.col("citizenship_status") == "all").first().alias("all"),
        med.filter(pl.col("citizenship_status") == "native").first().alias("nat"),
        med.filter(pl.col("citizenship_status") == "foreign_born").first().alias("fb"),
        med.filter(pl.col("citizenship_status") == "naturalized").first().alias("ntz"),
        med.filter(pl.col("citizenship_status") == "noncitizen").first().alias("nc"),
    )
    # NULL-guarded like the contract SQL: min/max_horizontal ignore NULLs, so an
    # uncomputable component (Coweta 2020 noncitizen) would otherwise collapse
    # the interval to the other component and count as a false violation.
    h1 = wide.filter(
        pl.all_horizontal(pl.col("all", "nat", "fb").is_not_null())
        & ~pl.col("all").is_between(
            pl.min_horizontal("nat", "fb"), pl.max_horizontal("nat", "fb")
        )
    ).height
    h2 = wide.filter(
        pl.all_horizontal(pl.col("fb", "ntz", "nc").is_not_null())
        & ~pl.col("fb").is_between(
            pl.min_horizontal("ntz", "nc"), pl.max_horizontal("ntz", "nc")
        )
    ).height
    if h1 or h2:
        logger.warning(f"Pooled-median bracketing violations: {h1} / {h2}")
    else:
        logger.info(
            f"Pooled-median bracketing holds on all {wide.height} year x geography "
            "groups"
        )
    manifest.add_note(
        "pooled_median_bracketing",
        {
            "groups": wide.height,
            "all_outside_native_foreign_born": h1,
            "foreign_born_outside_naturalized_noncitizen": h2,
        },
    )
    stats = df.select(
        pl.col(MEDIAN).min().alias("median_min"),
        pl.col(MEDIAN).max().alias("median_max"),
        pl.col(MEDIAN_MOE).max().alias("moe_max"),
        (pl.col(MEDIAN).is_in([BOTTOM_CODE, TOP_CODE])).sum().alias("jam_value_rows"),
        pl.col(MEDIAN).is_null().sum().alias("median_null_rows"),
        (pl.col(MEDIAN).is_not_null() & pl.col(MEDIAN_MOE).is_null())
        .sum()
        .alias("moe_null_beside_median_rows"),
    ).row(0, named=True)
    manifest.add_note("served_value_profile", {k: int(v) for k, v in stats.items()})


def _contract_columns() -> list[dict]:
    """The in-code schema declaration, in STANDARD_COLUMNS order (no detail_level)."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                "ACS 5-year vintage END year: 2024 covers the pooled 2020-2024 "
                "survey period, with dollars inflation-adjusted to 2024. "
                "Consecutive vintages overlap."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13135",
            "description": (
                "5-digit county FIPS code (state 13 + county). Populated only "
                "on county-level rows; NULL on the state row. Only the 20 to "
                "24 counties the Census publishes S0501 for appear in a "
                "vintage (a foreign-born population threshold; see "
                "limitations)."
            ),
        },
        {
            "name": "district_code",
            "type": "string",
            "description": (
                "Always NULL: this topic collects state and county geography "
                "only (the Census does not publish S0501 for most school "
                "districts, so the district level was not collected). Kept "
                "for the census domain's standard key shape."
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
                "Nativity and citizenship of the HOUSEHOLDER: native vs "
                "foreign born, and the foreign born by citizenship; a "
                "hierarchy, never summed."
            ),
            "description": (
                _nativity.CITIZENSHIP_STATUS_DESCRIPTION
                + " In this topic the universe is HOUSEHOLDS, classified by the "
                "nativity and citizenship of the householder (S0501 columns "
                "C01-C05, row 'Households - Median Household income "
                "(dollars)'); every household member's income counts toward "
                "the household total regardless of their own nativity."
            ),
        },
        {
            "name": MEDIAN,
            "type": "int64",
            "unit": "currency",
            "key_metric": True,
            "label": "Median Household Income",
            "example": 77353,
            "jam_values": JAM_VALUES,
            "null_meaning": (
                "Median not computable: the Census had too few sampled "
                "households in the citizenship group to estimate a median "
                "(annotation -666666666, NULLed; the margin is NULL too). One "
                "such cell in 2020-2024: Coweta County noncitizen households, "
                "vintage 2020. Geographies the Census does not publish this "
                "table for are dropped, never served as NULL, and no value "
                "is suppressed by the platform."
            ),
            "short_description": (
                "Median income of households whose householder is in the "
                "citizenship group, in the vintage's inflation-adjusted "
                "dollars."
            ),
            "description": (
                "Median household income in the past 12 months, in whole "
                "dollars inflation-adjusted to the vintage end year, for "
                "households whose householder is in the citizenship_status "
                "group (S0501 row 'Median Household income (dollars)'; ACS "
                "5-year estimate). Medians never sum or average across "
                "geographies or citizenship groups, and dollars are not "
                "comparable across vintages without a deflator. Published "
                "medians are censored at both scale ends and preserved as "
                f"published (see jam_values): {TOP_CODE} means $250,000 or "
                f"more and {BOTTOM_CODE} means $2,499 or less - neither occurs "
                "in 2020-2024 (served range $30,640 to $169,491). A value "
                "outside that window is impossible and would be NULLed and "
                "recorded as a mask (none in 2020-2024). NULL when the source "
                "could not compute a median (see null_meaning)."
            ),
        },
        {
            "name": MEDIAN_MOE,
            "type": "int64",
            "unit": "currency",
            "null_meaning": (
                "Two distinct cases. Beside a NULL median: the median could "
                "not be computed (annotation -222222222) - the one Coweta "
                f"County 2020 noncitizen cell. Beside a PUBLISHED median: the "
                f"median is censored at a scale end ({BOTTOM_CODE} / "
                f"{TOP_CODE}) and the Census publishes no margin for an "
                "open-ended interval (annotation -333333333) - this is NOT a "
                "controlled estimate; none in 2020-2024. Enforced by the "
                "moe_null_when_median_null and moe_null_iff_jam_value checks."
            ),
            "description": (
                f"90 percent margin of error for {MEDIAN}, in the same "
                "inflation-adjusted whole dollars, as published. County "
                "margins on the naturalized and noncitizen groups reach "
                "several tens of thousands of dollars (maximum $52,700 in "
                "2020-2024). Never the headline metric."
            ),
        },
    ]


def _limitations(coverage: dict[int, dict]) -> str:
    """Compose limitations with the county-coverage caveat FIRST.

    Data Talk grounds its narrator on a sentence-truncated 500-char prefix of
    this text, so the analytically dangerous facts - partial county coverage,
    medians that never sum, vintage-specific dollars - precede the ACS period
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
        "threshold, not a total-population cut - and the published set shifts "
        "by vintage as counties cross it. Unpublished counties are absent from "
        "this table (not NULL, not zero, not imputed); the state row is always "
        "published; no school-district or tract geography is served at all. "
        "Statewide figures are complete; county figures cover metro Atlanta "
        "and the larger immigrant-receiving counties only. Medians never sum "
        "or average: never combine rows across geographies or across "
        "citizenship_status, which is a hierarchy, not a partition (all = "
        "native + foreign_born and foreign_born = naturalized + noncitizen "
        "households) - the 'all' median lies between the native and "
        "foreign-born medians, nothing more. Dollars are inflation-adjusted to "
        "each vintage's END year, so values are comparable across geographies "
        "and citizenship groups within a vintage but NOT across vintages "
        "without a deflator. Universe: households, classified by the "
        "HOUSEHOLDER's nativity and citizenship; the ACS asks citizenship, not "
        "legal status, so noncitizen covers lawful permanent residents, "
        "temporary visa holders, humanitarian migrants, and unauthorized "
        "migrants alike. Published medians are censored at both scale ends "
        f"and preserved as published ({TOP_CODE} = $250,000 or more, "
        f"{BOTTOM_CODE} = $2,499 or less; none occurs in 2020-2024). A NULL "
        "median means the Census could not compute one from too few sampled "
        "households (one cell: Coweta County noncitizen households, 2020) and "
        "its margin is NULL too; a NULL margin beside a published median would "
        "mark a censored median with no published margin, not a controlled "
        "estimate. ACS 5-year period estimates: the year column is the "
        "vintage END year and each estimate pools five years of survey "
        "responses (2024 = 2020-2024). Consecutive vintages share about 80 "
        "percent of their sample, so the series is heavily smoothed - never "
        "difference overlapping vintages as if they were annual change. "
        "Estimates are survey-based and carry 90 percent margins of error "
        "(the *_moe column, in the same dollars); county margins on the "
        "naturalized and noncitizen groups reach several tens of thousands of "
        "dollars. State and county rows serve vintages 2020-2024 only: the "
        "state row has NULL county_fips, county rows carry county_fips, and "
        "district_code and tract_geoid are NULL on every row."
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    skipped = check_bronze_inventory()
    manifest.add_note(
        "bronze_files_not_transformed",
        {
            "count": skipped,
            "family": "B06011 (acs5_*.json; individual median income by place "
            "of birth) - collected, not transformed (Shane, 2026-09-23)",
        },
    )

    # Pinned vintage x level loop (not a glob): the unit of work is the one
    # S0501 file per (vintage, level); the B06011 files are never touched.
    frames: list[pl.DataFrame] = []
    coverage: dict[int, dict] = {}
    flow: dict[int, dict] = {}
    for vintage in _acs.VINTAGES:
        for level in S0501_LEVELS:
            logger.info(f"Processing {ERA} {level} {vintage}")
            long, names = transform_level(vintage, level, manifest, flow)
            frames.append(long)
            if level == "counties":
                coverage[vintage] = {
                    "bronze_counties": 159,
                    "served_counties": len(names),
                    "served_names": names,
                }
    manifest.add_note("county_coverage", coverage)
    manifest.add_note("row_flow_by_vintage", flow)

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (a pinned pull yields exactly one row per key and the
    # guard above proves it); the explicit sort_col keeps the decision recorded.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=MEDIAN)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    # Section 4b masks (impossible values) - none expected; see the helper.
    combined = _null_impossible_values(combined, manifest)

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
            "Median household income by nativity and citizenship status of the "
            "householder from the American Community Survey 5-year subject "
            "table S0501 (Selected Characteristics of the Native and "
            "Foreign-Born Populations - the 'Median Household income "
            "(dollars)' row only), for Georgia and the 20 to 24 counties the "
            "Census publishes the table for, vintages 2020-2024: the median "
            "income of all households and of households whose householder is "
            "native, foreign born, a naturalized citizen, or not a U.S. "
            "citizen, in each vintage's inflation-adjusted dollars with its "
            "90 percent margin of error."
        ),
        title="Median Household Income by Nativity (ACS)",
        summary=(
            "What a typical household earns in Georgia and its larger "
            "immigrant-receiving counties, by whether the householder is "
            "native-born, foreign-born, a naturalized citizen or a "
            "noncitizen - American Community Survey 5-year medians."
        ),
        columns=_contract_columns(),
        source=(
            "U.S. Census Bureau, American Community Survey 5-Year Estimates, "
            "subject table S0501"
        ),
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
            "Census publishes appear. Pin citizenship_status to one value "
            "('all' is the total) and never sum or average medians across "
            "rows. Compare within a vintage only - dollars are "
            "inflation-adjusted per vintage. Read directly with DuckDB over "
            "Parquet."
        ),
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # No suppression markers exist in this source (unpublished geographies
        # are dropped, not served; the one uncomputable cell is an annotation
        # sentinel, NULLed and recorded as a mask), and a published 0 would be
        # a real median (none occurs - the bottom code is 2499).
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[_nativity.CITIZENSHIP_STATUS_NON_ADDITIVE],
        search_aliases={
            "en": [
                "immigrant household income",
                "immigrant income",
                "income by citizenship",
                "noncitizen income",
                "naturalized citizen income",
                "how much immigrants earn",
                "immigrant earnings",
                "income",
                "immigrants",
            ],
            "es": [
                "ingresos de inmigrantes",
                "ingreso del hogar",
                "ingresos por ciudadanía",
                "ingresos de no ciudadanos",
                "cuánto ganan inmigrantes",
                "hogares inmigrantes",
                "ingresos",
                "hogar",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("median_household_income_by_nativity transform complete")


if __name__ == "__main__":
    main()
