"""Transform ACS B06011 into median_income_by_nativity gold.

One row per year x geography x ``place_of_birth`` carrying the median income
of INDIVIDUALS - persons 15 years and over with income - (``median_income``,
the key metric) with its 90 percent margin of error, from detailed table
B06011 (Median Income in the Past 12 Months by Place of Birth in the United
States), at four detail levels: state / county / district / tract, vintages
2020-2024 (decision D9). Single era: the five pinned cells carry identical ids
and labels in every vintage, so there is no column-based era detection -
schema drift hard-fails via ``require_columns`` instead.

Measure-family verdict (structure doc, family 1, re-confirmed): SINGLE TOPIC.
One statistic (the median of personal income) over one axis, with the margin
as its same-event uncertainty variant (criterion 4). It is a different
universe (persons with income, not households) and a different quantity (a
person's own income, not the pooled household total) from the sibling
``median_household_income_by_nativity`` (S0501), which is why the two are
separate topics.

Shared bronze (no bronze directory of its own)
----------------------------------------------

The twenty B06011 files were collected on 2026-09-23 by the SIBLING topic's
downloader into ``data/bronze/census/acs/median_household_income_by_nativity/``
(the directory was renamed from this topic's id the same day, to name the
family that became gold first). This topic reads only those
``acs5_{vintage}_{level}_b1.json`` files; the ten ``acs5subject_*`` S0501
files in the same directory are the sibling's and are recognised by their
pinned names and skipped. The pins (``B06011_CELLS``, the levels, the bronze
directory) are imported from the downloader that wrote the files, never
re-typed here; the structure doc and its checksum table are the sibling
directory's (``check_bronze_freshness.py census acs median_income_by_nativity``
checks that directory, through this module's ``BRONZE_DIR``).

Decisions this module owns
--------------------------

- **``place_of_birth`` is the shared five-value vocabulary** from
  ``_nativity.py`` (never edited here), mapped from the B06011 cells 001-005
  in table order: all, born_in_state, born_other_state, native_born_abroad,
  foreign_born - exactly the shared enum, asserted at import. The groups
  partition the persons with income, but medians never sum, so there is no
  partition check and no ``moe_sum``: the cross-row invariant is pooled-
  median bracketing (below). B06011 publishes no native total and no
  citizenship split; neither is derived.
- **Every geography is published; uncomputable medians stay as NULL rows.**
  B06011 has no JSON nulls (unlike S0501, whose unpublished counties the
  sibling drops): a missing median is the annotation -666666666 - too few
  sample observations or, for a 5-year median, a margin of error larger than
  the median itself (the Census blanks such unreliable medians, so no
  published margin exceeds its median; authored as ``moe_not_above_median``)
  - always paired with the margin -222222222 (verified on every cell
  2020-2024). Both are NULLed by ``_acs.null_sentinels`` (row
  kept, masks recorded). They are frequent at small geographies and for the
  small groups - native_born_abroad is uncomputable in about four of five
  tract rows - which ``limitations`` says up front. A JSON null would be a
  new "not published" case and hard-fails so a human decides.
- **Two distinct NULL meanings on the margin.** Beside a NULL median: not
  computable (-222222222). Beside a PUBLISHED median: the median is censored
  at a scale end (250001 / 2499) and the Census marks the margin "not
  appropriate" (-333333333, an open-ended interval - NOT a controlled
  estimate). Verified both ways on every cell 2020-2024: every -333333333
  margin sits beside a jam value and every jam value has one. Enforced at
  rest by ``moe_null_when_median_null`` and ``moe_null_iff_jam_value``.
- **Top/bottom codes are real jam values, preserved + documented.** 250001 =
  "$250,000 or more" and 2499 = "$2,499 or less" (the median falls in the
  lowest, under-$2,500 interval; the Census shows "2,500-") are censored
  medians, not errors (domain rule: extreme-but-real); declared via
  ``jam_values`` and bounding the censoring-window check. A median outside
  [2499, 250001] is impossible and is NULLed by the section 4b helper - none
  in 2020-2024 - as is a negative margin (none).
- **Pooled-median bracketing as the cross-row invariant.** All persons with
  income = the four place-of-birth groups, and the median of a union lies
  between the smallest and largest group median (for monotone CDFs, and the
  Census's within-interval interpolation is linear, so it holds for the
  interpolated medians too); verified exactly on all 2,739 served year x
  geography groups where all five medians are computable (2,749 in bronze,
  counting the two dropped Census-only SDUs). Authored as one exact,
  NULL-guarded check - the cheapest guard against a cell mix-up in the
  unpivot. It cannot be asserted when a group median is NULL.
- **Completeness is asserted directly.** Medians are not additive, so no
  county-sums-to-state check can catch a dropped geography; instead every
  vintage must serve exactly 1 state, 159 counties, 180 standard districts,
  and 2,796 tracts (``geography_counts_per_year``), each with five rows.
- **Column names**: ``median_income`` / ``median_income_moe`` (structure doc
  proposal), Int64 whole dollars as published, unit ``currency``. The word
  "individual" is carried by the title, descriptions, and ``limitations`` so
  consumers never confuse it with the household median.
- **Dollars are each vintage's inflation-adjusted dollars** - comparable
  across geographies and groups within a vintage, not across vintages
  without a deflator (``limitations``).
- **Dedup tie-break is a documented no-op**: one pinned pull per (vintage,
  level) yields exactly one row per natural key, and
  ``assert_no_natural_key_collisions`` proves it before dedup runs; the
  explicit ``sort_col`` keeps the decision recorded per the standards.
- Metric casts use ``strict=False`` (the standards' default) followed by a
  parse-loss guard that hard-fails if any non-null string failed to parse.
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).

Usage:
    uv run python -m src.etl.census.acs.median_income_by_nativity.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs, _nativity
from src.etl.census.acs.median_household_income_by_nativity.download import (
    B06011_CELLS,
    B06011_LEVELS,
    B06011_VARIABLES,
    BRONZE_DIR,
    S0501_LEVELS,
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

TOPIC = "median_income_by_nativity"
GOLD_DIR = Path("data/gold/census/median_income_by_nativity")

# One era: the pinned cells carry identical ids and labels in every vintage.
ERA = "acs5"

# B06011 cell -> shared place_of_birth value, in table order (the categorical
# axis IS the cell id; recorded on the manifest so the review has 100%
# coverage of which cell landed on which value). The map must cover exactly
# the downloader's pinned cells and spell exactly the shared enum.
PLACE_BY_CELL: dict[str, str] = dict(
    zip(B06011_CELLS, _nativity.PLACE_OF_BIRTH_VALUES, strict=True)
)
assert tuple(PLACE_BY_CELL) == (
    "B06011_001",
    "B06011_002",
    "B06011_003",
    "B06011_004",
    "B06011_005",
), "pinned B06011 cells drifted"
assert tuple(PLACE_BY_CELL.values()) == _nativity.PLACE_OF_BIRTH_VALUES
assert set(B06011_VARIABLES) == {f"{c}{s}" for c in B06011_CELLS for s in "EM"}

MEDIAN = "median_income"
MEDIAN_MOE = "median_income_moe"
METRIC_COLUMNS: list[str] = [MEDIAN, MEDIAN_MOE]

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "place_of_birth",
    MEDIAN,
    MEDIAN_MOE,
    "detail_level",
]
TARGET_TYPES: dict[str, type[pl.DataType]] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "place_of_birth": pl.Utf8,
    # Published whole dollars (estimate and margin alike).
    MEDIAN: pl.Int64,
    MEDIAN_MOE: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "district_code", "tract_geoid", "place_of_birth"]
DEDUP_KEYS = {
    level: keys + ["place_of_birth"] for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

# Geographies every vintage serves (verified on the bronze 2020-2024): the
# state, all counties, the standard districts (182 SDUs less 00003 Fort
# Stewart and 99999 Remainder of Georgia), and the 2020-vintage tracts.
# Pinned, not read from the dimensions, so a dimension regression that loses
# a district_census_id fails the completeness check instead of passing it.
EXPECTED_GEOGRAPHIES = {"state": 1, "county": 159, "district": 180, "tract": 2796}
ROWS_PER_GEOGRAPHY = len(PLACE_BY_CELL)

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
_STATE_ROW = "county_fips IS NULL AND district_code IS NULL AND tract_geoid IS NULL"

QUALITY_CHECKS = [
    {
        "name": "median_income_within_censoring_window",
        "description": (
            "A published median income lies inside the source's censoring "
            f"window [{BOTTOM_CODE}, {TOP_CODE}]: the Census bottom-codes "
            f"every income median at {BOTTOM_CODE} ('$2,499 or less') and "
            f"top-codes at {TOP_CODE} ('$250,000 or more'), so a value "
            "outside the window is impossible and would be the signature of "
            "a scale or cell mix-up (unit currency derives no range check; "
            "the jam values themselves sit exactly on the bounds). "
            "NULL-guarded."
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
        "name": "median_income_moe_non_negative",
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
            "Co-null rule: an unpublished median (ACS -666666666: too few "
            "sample observations, or for a 5-year median a margin larger "
            "than the median itself) always pairs with an unpublished margin "
            "(-222222222) - verified on every B06011 cell 2020-2024 - so a "
            "NULL median never carries a margin. The converse is not an "
            "invariant: a censored (jam-value) median is published with no "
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
            f"the {MEDIAN_MOE} null_meaning at rest (verified both ways on "
            "every B06011 cell 2020-2024)."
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
        "name": "moe_not_above_median",
        "description": (
            "A published margin never exceeds its published median: the "
            "Census does not publish a 5-year median whose margin of error "
            "would be larger than the median itself (it annotates it "
            "-666666666, served as NULL), so a margin above its median is "
            "the signature of an estimate/margin mix-up (verified 0 of "
            "59,109 published margins; the largest margin/median ratio is "
            "just under 1). NULL-guarded."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM {object} "
            f"WHERE {MEDIAN} IS NOT NULL AND {MEDIAN_MOE} IS NOT NULL "
            f"AND {MEDIAN_MOE} > {MEDIAN}"
        ),
        "mustBe": 0,
    },
    {
        "name": "all_median_within_place_of_birth_medians",
        "description": (
            "Pooled-median bracketing (the cross-row check for a statistic "
            "that cannot be summed): all persons with income = born_in_state "
            "+ born_other_state + native_born_abroad + foreign_born, and the "
            "median of a union lies between the smallest and largest median "
            "of its parts, so the 'all' median is within [LEAST, GREATEST] "
            "of the four group medians per year x geography (exact; verified "
            "0 violations over all 2,739 fully computable groups 2020-2024). "
            "Guards a cell mix-up in the unpivot. Checked only where all "
            "five medians are present (a NULL group median voids the "
            "bound); pivot-style, never a self-join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN place_of_birth = 'all'"
            f"        THEN {MEDIAN} END) AS total,"
            "    MAX(CASE WHEN place_of_birth = 'born_in_state'"
            f"        THEN {MEDIAN} END) AS p1,"
            "    MAX(CASE WHEN place_of_birth = 'born_other_state'"
            f"        THEN {MEDIAN} END) AS p2,"
            "    MAX(CASE WHEN place_of_birth = 'native_born_abroad'"
            f"        THEN {MEDIAN} END) AS p3,"
            "    MAX(CASE WHEN place_of_birth = 'foreign_born'"
            f"        THEN {MEDIAN} END) AS p4"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            ") WHERE total IS NOT NULL AND p1 IS NOT NULL AND p2 IS NOT NULL"
            "  AND p3 IS NOT NULL AND p4 IS NOT NULL"
            "  AND total NOT BETWEEN LEAST(p1, p2, p3, p4)"
            "                    AND GREATEST(p1, p2, p3, p4)"
        ),
        "mustBe": 0,
    },
    {
        "name": "five_place_of_birth_rows_per_geography",
        "description": (
            "Shape: every served year x geography carries exactly "
            f"{ROWS_PER_GEOGRAPHY} rows, one per place_of_birth value "
            "(uncomputable medians are NULL rows, never absent rows), so a "
            "missing or duplicated cell surfaces as a failure."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(DISTINCT place_of_birth) AS n_distinct"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            f") WHERE n <> {ROWS_PER_GEOGRAPHY}"
            f"  OR n_distinct <> {ROWS_PER_GEOGRAPHY}"
        ),
        "mustBe": 0,
    },
    {
        "name": "geography_counts_per_year",
        "description": (
            "Completeness at every level (medians are not additive, so no "
            "sums-to-state check can catch a dropped geography): each year "
            f"serves exactly {EXPECTED_GEOGRAPHIES['state']} state, "
            f"{EXPECTED_GEOGRAPHIES['county']} counties, "
            f"{EXPECTED_GEOGRAPHIES['district']} standard districts (the 182 "
            "Census unified school districts less 00003 Fort Stewart and "
            "99999 Remainder of Georgia), and "
            f"{EXPECTED_GEOGRAPHIES['tract']:,} tracts, counted on the 'all' "
            "rows."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT year,"
            f"    COUNT(CASE WHEN {_STATE_ROW} THEN 1 END) AS n_state,"
            "    COUNT(DISTINCT county_fips) AS n_county,"
            "    COUNT(DISTINCT district_code) AS n_district,"
            "    COUNT(DISTINCT tract_geoid) AS n_tract"
            "  FROM {object} WHERE place_of_birth = 'all'"
            "  GROUP BY year"
            f") WHERE n_state <> {EXPECTED_GEOGRAPHIES['state']}"
            f"  OR n_county <> {EXPECTED_GEOGRAPHIES['county']}"
            f"  OR n_district <> {EXPECTED_GEOGRAPHIES['district']}"
            f"  OR n_tract <> {EXPECTED_GEOGRAPHIES['tract']}"
        ),
        "mustBe": 0,
    },
    {
        "name": "total_median_present_above_tract",
        "description": (
            "Structural fact: the all-persons median is computable at every "
            "state, county, and district in 2020-2024 (its -666666666 "
            "annotations occur only at tracts: 95 tract cells), so a NULL "
            "'all' median above tract grain means a new sentinel or a "
            "mis-mapped cell and must be looked at, not passed."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE place_of_birth = 'all' AND {MEDIAN} IS NULL"
            "   AND tract_geoid IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "at_most_one_geography_fk_per_row",
        "description": (
            "Structural fact: a row carries at most one geography FK "
            "(state rows none; county/district/tract rows exactly their own)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (CASE WHEN county_fips IS NOT NULL THEN 1 ELSE 0 END"
            "  + CASE WHEN district_code IS NOT NULL THEN 1 ELSE 0 END"
            "  + CASE WHEN tract_geoid IS NOT NULL THEN 1 ELSE 0 END) > 1"
        ),
        "mustBe": 0,
    },
]

# Topic-specific caveats FIRST (compose_limitations): Data Talk grounds on a
# 500-char sentence-truncated prefix, so the universe (individuals, not
# households), the never-sum rule, and the heavy NULL rate must lead.
LIMITATIONS = _acs.compose_limitations(
    "Universe: INDIVIDUALS 15 years and over WITH income - each person's own "
    "income, not household income (for the household median by the "
    "householder's nativity and citizenship see "
    "median_household_income_by_nativity). Medians never sum or average: "
    "never combine rows across geographies or across place_of_birth, whose "
    "groups partition the persons but whose 'all' median only lies between "
    "the group medians. A NULL median means the Census did not publish one "
    "- too few sample cases, or a margin larger than the median (its margin "
    "is NULL too) - common for the small groups at small geographies: "
    "native_born_abroad is NULL in about four "
    "of five tract rows and over a third of county and district rows, "
    "foreign_born in over a third of tract rows and about one in eight "
    "county and district rows. Dollars are "
    "inflation-adjusted to each vintage's END year, so values compare "
    "across geographies and groups within a vintage but NOT across vintages "
    "without a deflator. Published medians are censored at both scale ends "
    f"and preserved as published ({TOP_CODE} = $250,000 or more, "
    f"{BOTTOM_CODE} = $2,499 or less); a censored median has no published "
    "margin (NULL), which is not a controlled estimate. place_of_birth is "
    "the shared nativity vocabulary: born_in_state (Georgia), "
    "born_other_state, native_born_abroad (Puerto Rico, a U.S. Island Area, "
    "or abroad to a U.S.-citizen parent), and foreign_born; B06011 "
    "publishes no native total and no citizenship split, and none is "
    "derived."
)


def check_bronze_inventory() -> int:
    """Hard-fail on an unexpected or missing bronze file; return the skipped count.

    The B06011 set (vintage x level, one batch: 10 value variables + NAME is
    far under the API cap) must be exactly present. The sibling topic's S0501
    ``acs5subject_*`` files share the directory and are recognised by their
    pinned names and skipped. Anything else - a new vintage, a second batch -
    must go through /bronze-data-structure and be added to the pins; it is
    never silently ingested or ignored.
    """
    expected = {
        _acs.bronze_file_name(v, lv) for v in _acs.VINTAGES for lv in B06011_LEVELS
    }
    sibling = {
        _acs.subject_bronze_file_name(v, lv)
        for v in _acs.VINTAGES
        for lv in S0501_LEVELS
    }
    present = {p.name for p in BRONZE_DIR.glob("*.json")}
    unexpected = sorted(present - expected - sibling)
    missing = sorted(expected - present)
    if unexpected or missing:
        raise ValueError(
            f"bronze inventory drift in {BRONZE_DIR}: unexpected={unexpected} "
            f"missing={missing}"
        )
    skipped = sorted(present & sibling)
    logger.info(
        f"Skipping {len(skipped)} S0501 file(s) of the sibling topic "
        f"median_household_income_by_nativity, e.g. {skipped[:2]}"
    )
    return len(skipped)


def read_level(vintage: int, level: str, manifest: TransformManifest) -> pl.DataFrame:
    """Read the one pinned bronze file for (vintage, level) as an all-Utf8 frame."""
    path = BRONZE_DIR / _acs.bronze_file_name(vintage, level)
    if not path.exists():
        raise FileNotFoundError(f"pinned bronze file missing: {path}")
    df, loss = _acs.read_acs_bronze(path)
    manifest.record_read_loss(vintage, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, vintage, ERA, df.height, df.columns)
    manifest.record_bronze(vintage, df.height)
    geo = _acs.BATCH_JOIN_KEYS[level]
    _acs.require_columns(df, ["NAME", *geo, *B06011_VARIABLES], path.name)
    if df.select(geo).is_duplicated().any():
        raise ValueError(f"{level} {vintage}: duplicate geography rows in bronze")
    return df


def cast_cells(df: pl.DataFrame, label: str) -> pl.DataFrame:
    """Type the pinned cells as Int64 (whole dollars); refuse JSON nulls.

    ``strict=False`` is the standards' default; the guards make sure nothing
    slips through: B06011 is verified all-numeric with no JSON null (every
    missing median is a numeric annotation sentinel, handled downstream), so a
    null cell or a non-null string that fails to parse is schema drift and
    hard-fails.
    """
    variables = list(B06011_VARIABLES)
    nulls = [v for v in variables if df[v].null_count()]
    if nulls:
        raise ValueError(
            f"{label}: JSON null in {nulls[:5]} - B06011 has published every "
            "geography 2020-2024; decide how an unpublished cell is served"
        )
    typed = df.with_columns([pl.col(v).cast(pl.Int64, strict=False) for v in variables])
    lost = [v for v in variables if typed[v].null_count()]
    if lost:
        raise ValueError(f"{label}: non-numeric strings failed to parse in {lost[:5]}")
    return typed


def to_long(
    df: pl.DataFrame, vintage: int, manifest: TransformManifest
) -> pl.DataFrame:
    """Unpivot the five place-of-birth cells into tidy rows.

    The cell id rides along as ``_cell`` so the categorical map is recorded on
    observed data. Values are already Int64 whole dollars with sentinels
    NULLed; nothing is rescaled.
    """
    frames = [
        df.select(
            pl.lit(vintage, dtype=pl.Int32).alias("year"),
            pl.col("county_fips"),
            pl.col("district_code"),
            pl.col("tract_geoid"),
            pl.lit(cell).alias("_cell"),
            pl.lit(place).alias("place_of_birth"),
            pl.col(f"{cell}E").alias(MEDIAN),
            pl.col(f"{cell}M").alias(MEDIAN_MOE),
            pl.col("detail_level"),
        )
        for cell, place in PLACE_BY_CELL.items()
    ]
    long = pl.concat(frames)
    manifest.record_categorical(
        column="place_of_birth",
        map_dict=PLACE_BY_CELL,
        bronze_series=long["_cell"],
        gold_series=long["place_of_birth"],
    )
    return long.drop("_cell")


def transform_level(
    vintage: int, level: str, manifest: TransformManifest, flow: dict[int, dict]
) -> pl.DataFrame:
    """Bronze (vintage, level) -> tidy place-of-birth rows."""
    label = f"{level} {vintage}"
    df = cast_cells(read_level(vintage, level, manifest), label)
    # Sentinels on the raw cells (row kept, mask recorded). Masks are recorded
    # before the SDU drop so the manifest counts match the structure doc's
    # bronze sentinel census.
    df = _acs.null_sentinels(df, list(B06011_VARIABLES), manifest, vintage)
    bronze_rows = df.height
    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)
    flow.setdefault(vintage, {})[level] = {
        "bronze_rows": bronze_rows,
        "served_geographies": df.height,
        "rows_per_geography": ROWS_PER_GEOGRAPHY,
    }
    return to_long(df, vintage, manifest)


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
    than served.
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
    """Note the bracketing figures, NULL rates, and value profile for the review.

    The contract's quality SQL enforces the invariants at validation time;
    this note makes the counts reviewable without re-deriving them.
    """
    geo = ["year", "county_fips", "district_code", "tract_geoid"]
    med = pl.col(MEDIAN)
    wide = df.group_by(geo).agg(
        med.filter(pl.col("place_of_birth") == place).first().alias(place)
        for place in _nativity.PLACE_OF_BIRTH_VALUES
    )
    parts = list(_nativity.PLACE_OF_BIRTH_VALUES[1:])
    complete = wide.filter(
        pl.all_horizontal(pl.col(_nativity.PLACE_OF_BIRTH_VALUES).is_not_null())
    )
    violations = complete.filter(
        ~pl.col("all").is_between(pl.min_horizontal(parts), pl.max_horizontal(parts))
    ).height
    if violations:
        logger.warning(f"Pooled-median bracketing violations: {violations}")
    else:
        logger.info(
            f"Pooled-median bracketing holds on all {complete.height} fully "
            "computable year x geography groups"
        )
    manifest.add_note(
        "pooled_median_bracketing",
        {"complete_groups": complete.height, "violations": violations},
    )
    null_rates = (
        df.group_by("detail_level", "place_of_birth")
        .agg(
            pl.len().alias("rows"),
            med.is_null().sum().alias("median_null"),
            (med.is_not_null() & pl.col(MEDIAN_MOE).is_null())
            .sum()
            .alias("jam_value_rows"),
        )
        .sort("detail_level", "place_of_birth")
    )
    manifest.add_note("null_rates_by_level_and_place", null_rates.to_dicts())
    stats = df.select(
        med.min().alias("median_min"),
        med.max().alias("median_max"),
        pl.col(MEDIAN_MOE).max().alias("moe_max"),
        med.is_in([BOTTOM_CODE, TOP_CODE]).sum().alias("jam_value_rows"),
        med.is_null().sum().alias("median_null_rows"),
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
                "on county-level rows."
            ),
        },
        {
            "name": "district_code",
            "type": "string",
            "example": "667",
            "description": (
                "GCD school district code (FK to the education districts "
                "dimension). Populated only on district-level rows - Census "
                "unified-school-district estimates mapped onto the 180 "
                "standard districts via the dimension's district_census_id."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "example": "13121001100",
            "description": (
                "11-digit census tract GEOID (2020 boundaries). Populated only "
                "on tract-level rows."
            ),
        },
        {
            "name": "place_of_birth",
            "type": "string",
            "nullable": False,
            "validValues": list(_nativity.PLACE_OF_BIRTH_VALUES),
            "example": "foreign_born",
            "short_description": (
                "Where the person was born: Georgia, another state, abroad as "
                "a U.S. citizen, or abroad as a foreign national."
            ),
            "description": (
                _nativity.PLACE_OF_BIRTH_DESCRIPTION
                + " In this topic the universe is persons 15 years and over "
                "with income (B06011 cells 001-005), and the rows are medians, "
                "so the partition is of the PEOPLE - the medians never sum: "
                "the 'all' median lies between the four group medians. "
                "B06011 has no native total and no citizenship split of the "
                "foreign born."
            ),
        },
        {
            "name": MEDIAN,
            "type": "int64",
            "unit": "currency",
            "key_metric": True,
            "label": "Median Individual Income",
            "example": 39297,
            "jam_values": JAM_VALUES,
            "null_meaning": (
                "Median not published by the Census (annotation -666666666, "
                "NULLed; the margin is NULL too): too few sample "
                "observations in the place-of-birth group, or, for these "
                "5-year medians, a margin of error larger than the median "
                "itself (an unreliable estimate). Common for "
                "native_born_abroad and foreign_born at tract grain. Every "
                "geography is published; no value is suppressed by the "
                "platform."
            ),
            "short_description": (
                "Median past-12-months income of persons 15 and over with "
                "income in the place-of-birth group, in the vintage's "
                "inflation-adjusted dollars."
            ),
            "description": (
                "Median income in the past 12 months of INDIVIDUALS 15 years "
                "and over with income (each person's own income - not "
                "household income), in whole dollars inflation-adjusted to "
                "the vintage end year, for persons in the place_of_birth "
                "group (ACS 5-year estimate, table B06011). Medians never sum "
                "or average across geographies or groups, and dollars are not "
                "comparable across vintages without a deflator. Published "
                "medians are censored at both scale ends and preserved as "
                f"published (see jam_values): {TOP_CODE} means $250,000 or "
                f"more and {BOTTOM_CODE} means $2,499 or less (mostly tract "
                "cells of the small groups). A value outside that window is "
                "impossible and would be NULLed and recorded as a mask (none "
                "in 2020-2024). NULL when the source did not publish a "
                "median (see null_meaning)."
            ),
        },
        {
            "name": MEDIAN_MOE,
            "type": "int64",
            "unit": "currency",
            "null_meaning": (
                "Two distinct cases. Beside a NULL median: the median was not "
                "published - too few sample observations or a margin larger "
                "than the median (annotation -222222222). Beside a PUBLISHED "
                f"median: the median is censored at a scale end ({BOTTOM_CODE} "
                f"/ {TOP_CODE}) and the Census publishes no margin for an "
                "open-ended interval (annotation -333333333) - this is NOT a "
                "controlled estimate. Enforced by the moe_null_when_median_null "
                "and moe_null_iff_jam_value checks."
            ),
            "description": (
                f"90 percent margin of error for {MEDIAN}, in the same "
                "inflation-adjusted whole dollars, as published. A published "
                "margin never exceeds its median: the Census does not publish "
                "a 5-year median whose margin would be larger (the median is "
                "NULL instead), though tract margins on the small groups can "
                "come close to it. Never the headline metric."
            ),
        },
    ]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    skipped = check_bronze_inventory()
    manifest.add_note(
        "shared_bronze",
        {
            "bronze_dir": str(BRONZE_DIR),
            "read": "the 20 B06011 acs5_*.json files",
            "skipped_sibling_files": skipped,
            "sibling_topic": "census/acs/median_household_income_by_nativity "
            "(S0501, acs5subject_*.json)",
        },
    )

    # Pinned vintage x level loop (not a glob): the unit of work is the one
    # B06011 file per (vintage, level); the sibling's S0501 files are never
    # touched.
    frames: list[pl.DataFrame] = []
    flow: dict[int, dict] = {}
    for vintage in _acs.VINTAGES:
        for level in B06011_LEVELS:
            logger.info(f"Processing {ERA} {level} {vintage}")
            frames.append(transform_level(vintage, level, manifest, flow))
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
            "Median individual income by place of birth from the American "
            "Community Survey 5-year estimates (detailed table B06011, Median "
            "Income in the Past 12 Months by Place of Birth in the United "
            "States), for Georgia at state, county, school district, and "
            "census tract geography, vintages 2020-2024: the median income of "
            "all persons 15 years and over with income and of those born in "
            "Georgia, born in another state, native born abroad, and foreign "
            "born, in each vintage's inflation-adjusted dollars with its 90 "
            "percent margin of error."
        ),
        title="Median Individual Income by Place of Birth (ACS)",
        summary=(
            "The median personal income (from all sources) of Georgia "
            "residents with income, by whether they were born in Georgia, "
            "another state, outside the U.S. as a U.S. citizen (Puerto Rico, "
            "a U.S. Island Area, or to American parents), or in another "
            "country - ACS 5-year medians down to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B06011?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        default_detail="counties",
        # NULL medians are the source withholding an estimate it could not
        # compute or judged unreliable (the closest census precedent,
        # median_household_income on B19013, keeps the default); a published 0
        # cannot occur (the bottom code is 2499).
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "personal income",
                "individual income",
                "income by birthplace",
                "income of immigrants",
                "how much people earn",
                "born abroad income",
                "income",
                "immigrants",
            ],
            "es": [
                "ingreso personal",
                "ingreso individual",
                "ingresos de inmigrantes",
                "cuánto ganan las personas",
                "ingresos",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)
    logger.info("median_income_by_nativity transform complete")


if __name__ == "__main__":
    main()
