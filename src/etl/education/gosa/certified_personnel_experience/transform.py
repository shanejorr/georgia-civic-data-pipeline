"""Transform certified_personnel_experience to gold.

One of the THREE derived topics that replaced the retired single
`certified_personnel` topic under the education §2a restructure (one measure
family per fact table). All three read the SAME shared bronze source —
`data/bronze/education/gosa/certified_personnel/` (the bronze dir keeps the
retired topic's name, per the `enrollment_by_subgroup_programs` shared-bronze
precedent) — through `_certified_personnel_shared.read_combined_bronze()`:

    * `certified_personnel_composition` — the 17 pure headcount labels
      (certificate level, certification status, gender, employment status,
      race/ethnicity), long shape. Carries the TOTAL staff headcounts.
    * `certified_personnel_experience` — THIS topic: the 6 `Years Experience`
      labels (5 experience-band headcounts + the mean), wide shape.
    * `certified_personnel_compensation` — the 4 `Positions` labels (FTE
      position count + salary/contract-day averages), wide shape.

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — Certified Personnel
report, compiled from local school systems' Certified/Classified Personnel
Information (CPI) submissions. 15 CSV files, one per school year 2010-11
through 2024-25, at school / district / state level for three employee groups
(Administrators, PK-12 Teachers, Support Personnel).

Design decisions (from the shared module + the retired topic's verified
facts; see `_certified_personnel_shared.py` for the bronze-reading facts):

- **Wide shape.** The 6 `Years Experience` labels are one measure family
  (§2a): the mean years of experience plus the five mutually exclusive band
  headcounts that partition the same roster. Bronze's complete 27-label grid
  (verified in all 15 files) means every (year, geography, employee_type)
  cell carries exactly these 6 labels, so the long→wide pivot is lossless
  and produces a complete grid with zero NULLs: one row per (year,
  district_code, school_code, employee_type).
- **Band headcounts are verified-integral.** Zero fractional values across
  all 15 bronze years for the five band labels (2011-2024 as part of the
  retired topic's headcount-integrality verification over 3,120,633 bronze
  values; 2024-25 re-verified on 2026-10-24). Asserted
  again at transform time (non-null values equal their floor) before the
  cast to Int64 — the Int64 dtype then makes fractional values structurally
  impossible in gold.
- **`avg_years_experience` carries NO `unit` marker (§4a exemption).** It is
  an entity-level mean measured in YEARS (observed bronze range [0, 51]
  across all 15 years; the 51 is a one-person 2024-25 support-personnel
  cell, school 756/8010, that read 50 in 2023-24) — none of the unit
  vocabulary values fit: it is not a
  rescaled 0-100 percentage (`ratio` would also hard-fail the validator's
  median>1.5 percentage-scale check, since the typical value is ~13 years),
  not a proportion, and not a test score. Like the retired topic's unit-less
  `measure_value`, the range invariant is authored as a quality check
  instead: [0, 60] (a 60-year career is the conceivable extreme).
- **No `metric_component` tags (§4c).** The key metric is an average, and
  §4c says an average's denominator is the N it averages over. The source
  publishes no separate N for this mean: the five band columns sum (within
  a row) to the count reported in experience bands, a sum of partition
  cells rather than a published N. A sibling
  `certified_personnel_composition` total is not this mean's denominator
  either: source totals across measure families can differ at state level
  (2024-25 state PK-12 teachers: experience bands 124,982, gender 124,887,
  certification status 125,010; across the three employee groups the band
  sum and the gender sum are up to 0.26% apart in 2024-25). Flagging
  nothing is the honest choice (same rule as a rate whose denominator is
  unpublished; corrected after the 2026-10-24 review).
- **No suppression in this source (all 15 years).** Every bronze MEASURE
  parses to a valid number; zeros are real. `suppressed_to_null=False`; all
  six metric columns are declared `nullable: False` (complete measurement
  grid, zero NULLs verified) and a completeness quality check enforces it.
- **No §4b masks.** No impossible values exist in this family (no
  negatives, no out-of-range means). The 2016-17 source glitch documented on
  the retired topic affects only the `Certified Personnel`
  (professional/provisional) family — i.e. the composition sibling — not
  the `Years Experience` family.
- **Dedup is purely defensive.** The natural key is verified unique in
  every bronze file, files cover disjoint school years, and zfill creates
  no collisions. The collision guard runs first;
  `sort_col="avg_years_experience"` would prefer a row with a reported mean
  on any hypothetical future republication.
- **Cross-level counting caveat (faithful bronze passthrough).** Staff
  serving multiple schools are counted once per school assignment at school
  level but deduplicated at district/state level, so the band headcounts in
  school rows must never be summed to rebuild district or state counts
  (documented in the retired topic with observed district < single-school
  cells, all in composition's employment_status/part_time; no band cell
  here has a district below one of its schools, verified 2026-10-25, so
  the served prose does not claim it). The bands ARE safe to sum WITHIN a
  row (mutually exclusive partition; the sum is the count reported in
  experience bands, which at state level can differ slightly from the
  sibling composition totals);
  the mean must never be summed at all.
- **District aggregate rows are passed through as published; a
  single-school charter's missing one is copied (D-9).** The source omits
  the district (`INSTN_NUMBER` = `ALL`) rows for some districts that have
  school rows: 30 of 233 in 2024-25 (29 single-school state charters, 7-digit
  782/783 codes, plus `799` State Schools), 6 in 2017-18, 2 in 2018-19 (all
  single-school charters), none in other years. Where a single-school
  charter does publish its district row it equals its school row exactly
  (every year; re-checked on every run by
  `single_school_charter_district_rows_equal_school_rows`), so
  `_charter_district_rows.add_single_school_charter_district_rows` copies
  the school rows to the district level for the 37 missing charter-years
  (manifest `derived`). `799` (several schools) still has no 2024-25
  district row; no other district row is built from school rows. The
  state-row check reads state rows only; the other checks are per row.
- **Employee groups present (verified 2026-10-25).** A row exists only for
  an employee group the entity reports staff in; no row has zero staff in
  every band. 5,894 of 40,860 school-years (1,952 with one group, 3,942
  with two) and 72 of 3,145 district-years lack at least one group; every
  state year has all three. Stated in the purpose and limitations, which
  used to read as if every entity had all three groups.
- **Manifest row accounting.** `read_combined_bronze` records the full
  bronze file heights; this transform records the 21-of-27 out-of-family
  labels as filtered rows per year. The remaining 6-of-27 rows then collapse
  6→1 in the pivot (a reshape, not a drop), so gold rows = bronze rows / 27.
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa._certified_personnel_shared import (
    BRONZE_DIR,
    EMPLOYEE_TYPE_MAP,
    SOURCE_NAME,
    SOURCE_TAGS,
    SOURCE_URL,
    read_combined_bronze,
)
from src.etl.education.gosa._charter_district_rows import (
    add_single_school_charter_district_rows,
    charter_district_quality_check,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    export_to_parquet,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    EDUCATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

TOPIC = "certified_personnel_experience"
GOLD_DIR = Path("data/gold/education/certified_personnel_experience")

# The bronze DATA_CATEGORY family this topic owns (the other two derived
# topics own "Positions" and the five pure-headcount families).
EXPERIENCE_FAMILY = "Years Experience"

# DATA_SUB_CATEGORY -> gold metric COLUMN NAME (the pivot key). Recorded on
# the manifest BEFORE pivoting so the review sees the bronze->gold recode;
# the "99999999" replace_strict default routes any new bronze label into the
# manifest's unmapped guard (manifest.write raises) instead of passthrough.
YEARS_EXPERIENCE_MEASURE_MAP: dict[str, str] = {
    "< 1": "num_staff_less_than_1_yr",
    "1-10": "num_staff_1_to_10_yr",
    "11-20": "num_staff_11_to_20_yr",
    "21-30": "num_staff_21_to_30_yr",
    "> 30": "num_staff_over_30_yr",
    "Average": "avg_years_experience",
}

# The five mutually exclusive experience-band headcounts (verified integral
# across all 15 bronze years) and the entity-level mean.
BAND_COLUMNS: list[str] = [
    "num_staff_less_than_1_yr",
    "num_staff_1_to_10_yr",
    "num_staff_11_to_20_yr",
    "num_staff_21_to_30_yr",
    "num_staff_over_30_yr",
]

METRIC_COLUMNS: list[str] = [*BAND_COLUMNS, "avg_years_experience"]

# Gold fact column order. `detail_level` is carried through dedup /
# geography-nulling / export splitting, then dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "employee_type",
    *METRIC_COLUMNS,
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "employee_type": pl.Utf8,
    **{col: pl.Int64 for col in BAND_COLUMNS},
    "avg_years_experience": pl.Float64,
    "detail_level": pl.Utf8,
}

NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "employee_type",
    "detail_level",
]

# Pivot index = one wide row per entity-year-employee-group.
_PIVOT_INDEX: list[str] = [
    "year",
    "district_code",
    "school_code",
    "employee_type",
    "detail_level",
]


# =============================================================================
# Family filter + pivot
# =============================================================================


def filter_and_pivot(long: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Filter the combined frame to the Years Experience family and pivot wide.

    The label->column recode is recorded on the manifest BEFORE the pivot so
    the data review can verify the bronze->gold mapping; the pivot then uses
    the mapped names directly as gold column names.
    """
    # 21 of the 27 grid labels belong to the two sibling topics — record the
    # per-year drop so the manifest's bronze->gold row accounting is explicit.
    out_of_family = long.filter(pl.col("DATA_CATEGORY") != EXPERIENCE_FAMILY)
    for year, count in sorted(out_of_family.group_by("year").len().iter_rows()):
        manifest.record_filtered(year, count, "measure_family_owned_by_sibling_topic")

    exp = long.filter(pl.col("DATA_CATEGORY") == EXPERIENCE_FAMILY).with_columns(
        pl.col("DATA_SUB_CATEGORY")
        .replace_strict(YEARS_EXPERIENCE_MEASURE_MAP, default="99999999")
        .alias("years_experience_measure")
    )
    manifest.record_categorical(
        column="years_experience_measure",
        map_dict=YEARS_EXPERIENCE_MEASURE_MAP,
        bronze_series=exp["DATA_SUB_CATEGORY"],
        gold_series=exp["years_experience_measure"],
    )

    # aggregate_function=None -> polars RAISES on a duplicate (index, label)
    # pair, so a future republished key fails loudly here rather than being
    # silently aggregated (the collision guard in main() re-checks the wide
    # frame defensively).
    wide = exp.pivot(
        on="years_experience_measure",
        index=_PIVOT_INDEX,
        values="measure_value",
        aggregate_function=None,
    )

    unexpected = set(wide.columns) - set(STANDARD_COLUMNS)
    missing = set(STANDARD_COLUMNS) - set(wide.columns)
    if unexpected or missing:
        raise ValueError(
            f"{TOPIC}: pivot produced unexpected columns {sorted(unexpected)} "
            f"/ missing columns {sorted(missing)} — a new or renamed bronze "
            "Years Experience label"
        )

    _assert_band_counts_integral(wide)

    # Band headcounts -> Int64 (safe after the integrality assert; the dtype
    # then makes fractional values structurally impossible in gold).
    return wide.select(pl.col(col).cast(TARGET_TYPES[col]) for col in STANDARD_COLUMNS)


def _assert_band_counts_integral(df: pl.DataFrame) -> None:
    """Transform-time guard: band headcounts are whole-person counts.

    Verified fact (zero fractional values across all 15 bronze years); a
    violation means GOSA changed the measure's definition — fail loudly
    before the Int64 cast could silently truncate.
    """
    for col in BAND_COLUMNS:
        fractional = df.filter(
            pl.col(col).is_not_null() & (pl.col(col) != pl.col(col).floor())
        ).height
        if fractional:
            raise ValueError(
                f"{TOPIC}: {fractional} fractional value(s) in band headcount "
                f"column {col!r} — expected whole-person integer counts"
            )


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for this topic."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Shared bronze read (read-loss, file metadata, bronze counts, and the
    # employee_type categorical are recorded on this manifest by the reader).
    long = read_combined_bronze(manifest)

    # 2. Family filter + label recode + long->wide pivot (+ integrality
    # assert + dtype casts).
    combined = filter_and_pivot(long, manifest)
    logger.info(
        "Pivoted %d Years Experience rows into %d wide rows",
        long.filter(pl.col("DATA_CATEGORY") == EXPERIENCE_FAMILY).height,
        combined.height,
    )

    # 2b. Single-school charters whose district row the source omits
    # (2018, 2019, 2025): copy the one school's rows to the district level
    # (D-9; module docstring). Before the collision guard so it sees them.
    combined = add_single_school_charter_district_rows(combined, manifest=manifest)

    # 3. Collision guard BEFORE dedup: duplicate natural keys with divergent
    # metrics would mean zfill merged two distinct entities or a file
    # republished a key — raise so it gets investigated, never let dedup
    # pick a silent winner.
    assert_no_natural_key_collisions(
        combined,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        label=TOPIC,
    )
    # Tie-break: bronze keys are verified unique within every file and the
    # 15 files cover disjoint school years, so dedup is purely defensive.
    # sort_col="avg_years_experience" prefers a row with a reported mean on
    # any hypothetical future republication.
    pre_dedup = dict(combined.group_by("year").len().iter_rows())
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code", "employee_type"],
        district_keys=["year", "district_code", "employee_type"],
        state_keys=["year", "employee_type"],
        sort_col="avg_years_experience",
    )
    post_dedup = dict(combined.group_by("year").len().iter_rows())
    for year in sorted(pre_dedup):
        removed = pre_dedup[year] - post_dedup.get(year, 0)
        if removed > 0:
            manifest.record_filtered(year, removed, "duplicate_rows_deduped")

    # 4. Geography nulling — the shared reader's sentinel translation already
    # left state rows (NULL, NULL) and district rows school_code=NULL, but
    # the shared rule source keeps transform and validator in lockstep. No
    # §4b masks: no impossible values exist in this family in any year.
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # Pre-export sanity. All six metric columns have zero NULLs in every
    # year (complete measurement grid, no suppression), so any spike is a
    # regression.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status == "warning":
        logger.warning("Unexpected NULL-rate spikes: %s", spikes.details)
    validate_output(
        combined, required_non_null=["year", "detail_level", "employee_type"]
    )

    # 5. Manifest stats on the FINAL DataFrame, then export.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 6. Contract + README from the in-code column declaration.
    _emit_contract_and_readme(
        year_range=(int(combined["year"].min()), int(combined["year"].max()))
    )

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 7. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _quality_checks() -> list[dict]:
    """Cross-column / structural invariants (§15b), verified against bronze.

    Every check below was verified against all 15 bronze files (2011-2024
    before authoring, in the retired certified_personnel topic's
    verification sweep re-scoped to the Years Experience family; the 15th,
    2024-25, re-tested on 2026-10-24). None assumes every district with
    school rows has district rows.
    """
    never_null = " OR ".join(f"{col} IS NULL" for col in METRIC_COLUMNS)
    return [
        {
            "name": "avg_years_experience_within_range",
            "description": (
                "Mean years of experience lies within [0, 60] — a 60-year "
                "career is the conceivable extreme. Observed bronze range "
                "across all 15 years: [0, 51]. Authored with BOTH bounds "
                "because the column carries no `unit` marker (a mean in "
                "years fits no unit vocabulary value), so no range check "
                "auto-derives."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE avg_years_experience IS NOT NULL "
                "AND (avg_years_experience < 0 OR avg_years_experience > 60)"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_rows_exactly_3_per_year",
            "description": (
                "Structural fact: every year carries exactly 3 state-level "
                "rows — one wide row per employee type (administrators, "
                "PK-12 teachers, support personnel). Verified in all 15 "
                "bronze years."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year FROM {object} GROUP BY year "
                "HAVING SUM(CASE WHEN district_code IS NULL "
                "THEN 1 ELSE 0 END) <> 3"
                ") AS bad"
            ),
            "mustBe": 0,
        },
        {
            "name": "experience_measures_never_null",
            "description": (
                "Completeness: GOSA publishes the complete Years Experience "
                "measurement grid for every (year, geography, employee_type) "
                "cell — all five band headcounts and the mean are always "
                "present (zeros are real; nothing is suppressed). Verified: "
                "zero NULLs across all 15 bronze years in all six columns."
            ),
            "dimension": "completeness",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {never_null}",
            "mustBe": 0,
        },
        {
            "name": "avg_years_experience_consistent_with_bands",
            "description": (
                "avg_years_experience is the mean of the roster the five band "
                "headcounts partition, so it lies between the band-implied lower "
                "bound (band edges 0-1, 1-10, 11-20, 21-30, 31-60, where 60 is the "
                "contract's career ceiling) and upper bound, with a 0.01 tolerance "
                "for the published two-decimal rounding (0 violations on all "
                "124,141 rows across 2011-2025; 1,107 rows sit on the lower edge, "
                "697 on the upper; largest overshoot 0.0033)."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE (num_staff_less_than_1_yr + "
                "num_staff_1_to_10_yr + num_staff_11_to_20_yr + num_staff_21_to_30_yr "
                "+ num_staff_over_30_yr) > 0 AND (avg_years_experience < "
                "(1*num_staff_1_to_10_yr + 11*num_staff_11_to_20_yr + "
                "21*num_staff_21_to_30_yr + 31*num_staff_over_30_yr) / "
                "CAST(num_staff_less_than_1_yr + num_staff_1_to_10_yr + "
                "num_staff_11_to_20_yr + num_staff_21_to_30_yr + num_staff_over_30_yr "
                "AS DOUBLE) - 0.01 OR avg_years_experience > "
                "(1*num_staff_less_than_1_yr + 10*num_staff_1_to_10_yr + "
                "20*num_staff_11_to_20_yr + 30*num_staff_21_to_30_yr + "
                "60*num_staff_over_30_yr) / CAST(num_staff_less_than_1_yr + "
                "num_staff_1_to_10_yr + num_staff_11_to_20_yr + num_staff_21_to_30_yr "
                "+ num_staff_over_30_yr AS DOUBLE) + 0.01)"
            ),
            "mustBe": 0,
        },
        charter_district_quality_check(
            keys=["employee_type"],
            metrics=METRIC_COLUMNS,
            float_metrics=["avg_years_experience"],
            description=(
                "A single-school state charter (7-digit district code "
                "starting 782 or 783 whose rows carry one school code that "
                "year) has a district row for every school row, on the same "
                "employee_type, with the same five band headcounts and "
                "avg_years_experience (to 1e-9 times the larger of 1 and "
                "the value), and no other district row; checked in every "
                "year 2011-2025. It covers "
                "the district rows the source publishes (the evidence that "
                "copying is exact) and the ones copied from the school row "
                "where the source omits them (2018, 2019, 2025)."
            ),
        ),
    ]


def _emit_contract_and_readme(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract + README. Column order == STANDARD_COLUMNS
    minus detail_level."""

    def _band_description(label: str, lo_hi: str) -> str:
        return (
            f"Whole-person headcount of staff in this employee group with "
            f"{label} of experience. One of five mutually exclusive "
            f"experience bands ({lo_hi}). The bands may be summed WITHIN a "
            "row to get the staff count reported in experience bands (at "
            "state level this can differ slightly from the totals of other "
            "staff attributes in the sibling certified_personnel_composition "
            "topic, so do not treat them as interchangeable), but school "
            "rows must never be summed to rebuild district or state counts "
            "(staff "
            "serving multiple schools are counted once per school "
            "assignment but deduplicated at higher levels). Zero counts are "
            "real (no suppression in this source)."
        )

    write_data_dictionary(
        version="1.0.0",
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Governor's Office of Education and Workforce Strategy (GOEWS, "
            "formerly GOSA) certified-personnel "
            "years-of-experience measures, compiled from local school "
            "systems' Certified/Classified Personnel Information (CPI) "
            "submissions. For every Georgia public school, for each school "
            "district (all but `799` State Schools in 2024-25; see "
            "limitations), and for the state as a whole, publishes "
            "the experience distribution "
            "of the certified-personnel roster for each of three employee "
            "groups (Administrators, PK-12 Teachers, Support Personnel): "
            "headcounts in five mutually exclusive experience bands (less "
            "than 1 year, 1-10, 11-20, 21-30, over 30 years) plus the mean "
            "years of experience. One row per school, district, or state per "
            "year for each employee group it reports staff in: a school or "
            "district that employs no certified staff in a group has no row "
            "for that group (about one school-year in seven lacks at least "
            "one), while the state rows always cover all three. Coverage "
            "runs from the 2010-11 school "
            "year through 2024-25. This is one of three topics derived from "
            "the same GOSA Certified Personnel source: "
            "`certified_personnel_composition` carries the staff headcount "
            "axes (certificate level, certification status, gender, "
            "employment status, race/ethnicity — including the total staff "
            "counts), and `certified_personnel_compensation` carries the "
            "FTE position counts and salary/contract-day measures."
        ),
        title="Certified Personnel Years of Experience",
        summary=(
            "Experience distribution of Georgia school staff -- headcounts "
            "in five experience bands plus mean years of experience for "
            "administrators, PK-12 teachers, and support personnel by "
            "school, district, and state, 2011-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending calendar year of the school year. Year 2024 = "
                    "2023-2024 school year. Derived from the bronze "
                    "`LONG_SCHOOL_YEAR` column's ending year."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "nullable": True,
                "example": "644",
                "description": (
                    "GOSA district code (FK to the education districts "
                    "dimension): 3-digit zero-padded for standard districts, "
                    "7-digit for state/commission charter schools (present "
                    "from 2012 onward). NULL for state-level aggregate rows "
                    "(the bronze sentinel `ALL`)."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "nullable": True,
                "example": "0189",
                "description": (
                    "4-digit zero-padded GOSA school code (FK to the "
                    "education schools dimension, composite key with "
                    "district_code). NULL for district-level and "
                    "state-level aggregate rows (the bronze sentinel `ALL`)."
                ),
            },
            {
                "name": "employee_type",
                "type": "string",
                "nullable": False,
                "example": "pk_12_teachers",
                "validValues": sorted(EMPLOYEE_TYPE_MAP.values()),
                "short_description": (
                    "Which staff group the measurements cover: "
                    "administrators, PK-12 teachers, or support personnel."
                ),
                "description": (
                    "Employee group this row's experience measures cover. "
                    "Snake_case recode of bronze EMPLOYEE_TYPE: "
                    "`administrators`, `pk_12_teachers`, "
                    "`support_personnel`."
                ),
            },
            {
                "name": "num_staff_less_than_1_yr",
                "type": "int64",
                "unit": "count",
                "nullable": False,
                "example": 12,
                "short_description": (
                    "Headcount of staff with less than 1 year of experience."
                ),
                "description": _band_description(
                    "less than 1 year", "<1, 1-10, 11-20, 21-30, >30 years"
                ),
            },
            {
                "name": "num_staff_1_to_10_yr",
                "type": "int64",
                "unit": "count",
                "nullable": False,
                "example": 45,
                "short_description": (
                    "Headcount of staff with 1-10 years of experience."
                ),
                "description": _band_description(
                    "1 to 10 years", "<1, 1-10, 11-20, 21-30, >30 years"
                ),
            },
            {
                "name": "num_staff_11_to_20_yr",
                "type": "int64",
                "unit": "count",
                "nullable": False,
                "example": 30,
                "short_description": (
                    "Headcount of staff with 11-20 years of experience."
                ),
                "description": _band_description(
                    "11 to 20 years", "<1, 1-10, 11-20, 21-30, >30 years"
                ),
            },
            {
                "name": "num_staff_21_to_30_yr",
                "type": "int64",
                "unit": "count",
                "nullable": False,
                "example": 15,
                "short_description": (
                    "Headcount of staff with 21-30 years of experience."
                ),
                "description": _band_description(
                    "21 to 30 years", "<1, 1-10, 11-20, 21-30, >30 years"
                ),
            },
            {
                "name": "num_staff_over_30_yr",
                "type": "int64",
                "unit": "count",
                "nullable": False,
                "example": 4,
                "short_description": (
                    "Headcount of staff with more than 30 years of experience."
                ),
                "description": _band_description(
                    "more than 30 years", "<1, 1-10, 11-20, 21-30, >30 years"
                ),
            },
            {
                # NO `unit`: a mean measured in YEARS fits no unit vocabulary
                # value (§4a) — it is not a rescaled percentage (`ratio`
                # would also fail the validator's median>1.5 percentage-scale
                # check at a typical value of ~13 years), not a proportion,
                # and not a test score. The [0, 60] range invariant is
                # authored as a quality check instead.
                # NO `metric_component` tags anywhere in this table: §4c says
                # an average's denominator is the N it averages over, and the
                # source publishes no separate N for this mean (the band sum
                # is a sum of partition cells; sibling composition totals can
                # differ from it at state level, so they are not the N
                # either).
                "name": "avg_years_experience",
                "key_metric": True,
                "type": "float64",
                "nullable": False,
                "example": 13.28,
                "short_description": (
                    "Mean years of experience across the employee group's "
                    "certified-personnel roster."
                ),
                "description": (
                    "Mean years of experience across this entity's "
                    "certified-personnel roster for the employee group, in "
                    "years (0.01 precision; observed range [0, 51] across "
                    "all 15 source years, enforced to [0, 60] by a quality "
                    "check). An ENTITY-LEVEL mean: never sum it across "
                    "entities, and a state mean is not the sum (or simple "
                    "average) of district means. Carries no `unit` marker — "
                    "a mean in years fits none of the unit vocabulary "
                    "values — and no `metric_component` counts: the source "
                    "publishes no separate N for this mean. The five band "
                    "columns summed within a row give the count reported in "
                    "experience bands; source totals across measure families "
                    "can differ (at state level by up to 0.26% in 2024-25), "
                    "so do not use a sibling "
                    "`certified_personnel_composition` total as this mean's "
                    "denominator."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        suppressed_to_null=False,
        # Override = the emitter's derived limitations (first three sentences,
        # verbatim) plus the district-coverage gap and the employee-group
        # coverage. Wording matches the certified_personnel_composition
        # sibling.
        limitations=(
            "This source has no suppression; a 0 is a real reported value. "
            "State rows have NULL district_code and school_code. District "
            "rows have NULL school_code. District rows are served where the "
            "source publishes them. For a single-school state charter "
            "(7-digit district code) whose district row the source omits, "
            "the district row is a copy of its one school row (6 charters in "
            "2017-18, 2 in 2018-19, 29 in 2024-25); where the source does "
            "publish such a charter's district row, it equals the school "
            "row. `799` State Schools has school rows but no district row "
            "in 2024-25; its schools and the state rows are still served, "
            "and no other district row is built from school rows. A school "
            "or district has a row only for the employee groups it reports "
            "staff in (no row has zero staff in every band): 5,894 of "
            "40,860 school-years and 72 of 3,145 district-years lack at "
            "least one of the three groups, so a missing group means no "
            "certified staff of that kind were reported there, not a "
            "suppressed row."
        ),
        quality_checks=_quality_checks(),
        tags=SOURCE_TAGS,
        non_additive=[
            {
                "column": "school_code",
                "metrics": [
                    "num_staff_less_than_1_yr",
                    "num_staff_1_to_10_yr",
                    "num_staff_11_to_20_yr",
                    "num_staff_21_to_30_yr",
                    "num_staff_over_30_yr",
                ],
                "reason": (
                    "Staff serving several schools are counted once at each school but "
                    "once in the district and state rows, so school rows can add up to "
                    "more than the published district or state figure."
                ),
            }
        ],
        search_aliases={
            "en": [
                "teacher experience",
                "years teaching",
                "veteran teachers",
                "teacher seniority",
                "teacher tenure",
                "experienced educators",
                "administrator experience",
                "first-year teachers",
            ],
            "es": [
                "experiencia docente",
                "años de experiencia",
                "maestros veteranos",
                "antigüedad docente",
                "años enseñando",
                "experiencia de administradores",
                "docentes con experiencia",
                "maestros nuevos",
            ],
        },
    )


if __name__ == "__main__":
    main()
