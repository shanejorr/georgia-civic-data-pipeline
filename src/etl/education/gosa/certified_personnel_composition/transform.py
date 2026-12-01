"""Transform certified_personnel_composition to gold.

One of THREE sibling topics that split the retired `certified_personnel`
topic (education §2a restructure, 2026-07). The GOSA Certified Personnel
report publishes a complete 27-label grid (`DATA_CATEGORY` x
`DATA_SUB_CATEGORY`) per employee group, but the 27 labels mix three
measure families with different units — headcounts, experience
bands/means, and FTE/salary/contract-day figures — which violates the
one-measure-family-per-fact-table rule (§2a) and Shane's single-unit rule
(no unit-heterogeneous value columns). The split:

    * `certified_personnel_composition` (THIS topic) — the 17 pure
      headcount labels: who the staff are, as five mutually exclusive
      staff-attribute axes (long shape, single `count` unit).
    * `certified_personnel_experience` — the 6 `Years Experience` labels.
    * `certified_personnel_compensation` — the 4 `Positions` labels.

All three read the SAME shared bronze source via
`src/etl/education/gosa/_certified_personnel_shared.py`
(`data/bronze/education/gosa/certified_personnel/` — the bronze dir keeps
the retired topic's name, like the `enrollment_by_subgroup_programs`
shared-bronze precedent). The shared module owns bronze reading, era
detection, the `ALL`-sentinel geography translation, and the
employee-type recode; this transform filters to its five bronze
`DATA_CATEGORY` families and applies its own label maps.

Design decisions (carried over from the retired transform where they
apply to the headcount families, plus split-specific ones):

- **Long shape, two staff-attribute columns.** One row per (year,
  geography, employee_type, staff_attribute_category, staff_attribute).
  The five axes each partition the SAME certified-personnel population a
  different way, so a wide pivot would put 17 same-unit columns on one
  row; the long shape keeps the API filterable on the attribute axes and
  matches the bronze grain. `staff_attribute_category` renames the
  confusing bronze family names: bronze `Certified Personnel` (also the
  dataset's own name) -> `certification_status`, and the vague bronze
  `Personnel` -> `employment_status`.
- **`num_staff` is a single-unit whole-person headcount.** All 17 labels
  are verified-integral counts (zero fractional values across all 15
  bronze years — re-asserted at transform time before the Int64 cast).
  The column carries `unit: count` and `key_metric: True`; it is NULL
  only on the two §4b defect-mask windows below (pinned by a
  biconditional quality check). No `metric_component` markers: a count
  headline has no numerator/denominator.
- **NOT a `demographic` column.** The gender and race_ethnicity axes
  reuse the canonical demographic value codes (`female`, `black`,
  `asian_pacific_islander`, ...) for cross-topic vocabulary consistency,
  but they describe STAFF, not the student demographic axis — the topic
  has no `demographic` column and does not join the demographics
  dimension.
- **`Race/Ethnicity` / `Asian` -> `asian_pacific_islander` (§5b).** The
  source publishes only 6 staff race buckets and NO Pacific Islander
  label in any era. Math test at the state rows of every year: the
  race-bucket sum equals the gender-bucket sum (the same
  certified-personnel population) to within ~0.03%, with the tiny
  residuals in BOTH directions (e.g. 2024 teachers: race 123,877 vs
  gender 123,848) — inconsistent with a dropped ~0.1-0.2% NHPI
  population, consistent with the pre-1997 OMB combined bucket plus
  small unreported-attribute noise. Bare "Asian" is therefore the
  combined Asian/Pacific Islander bucket (authored as a quality check on
  the sums; enum documented in the contract).
- **Two certification_status source-defect windows MASKED per §4b**
  (known-source-defect rule; retained_students-2012 precedent). The
  internal test: every staff_attribute_category axis partitions the same
  certified population, so the certification-axis state sums must match
  the gender-axis sums (they do, within ~0.5%, in every other year).
  (1) The 2016-17 file's certification_status axis captured ~3% of staff
  for ALL THREE employee types (state axis sums 714/3,368/222 vs
  gender sums 10,551/115,168/14,323) — both values masked for 2017.
  (2) The 2019-20 file's provisional bucket collapsed to ~19% of
  neighbors (state teachers 900 vs 4,745/4,716; 102 of 214 districts at
  zero; full mean reversion in 2020-21) while professional passes the
  axis-sum test — provisional masked for 2020, professional served.
  Both windows are internally consistent across levels (so they are
  source defects, not broken aggregates), remain in bronze, and are
  ledgered via manifest.record_masked. Rows are preserved with
  num_staff NULL.
- **Do not sum school rows to rebuild district/state headcounts.** Staff
  serving multiple schools are counted once per school assignment at
  school level but deduplicated at higher levels; in 1,938 district
  cells (1,811 in 2011-2024, 127 in 2025) — all in
  employment_status/part_time — the district headcount is smaller than a
  single school's count (e.g. 2023 district 669 support part_time:
  district 39, one school 41, school-row sum 172). Faithful bronze
  passthrough, documented in limitations.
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
  district row; no other district row is built from school rows. The grid checks are per
  cell (a copy inherits its school's complete grid); the state checks
  read state rows only.
- **No suppression in this source (all 15 years).** Every MEASURE value
  parses to a valid number; zero counts are real `0`.
  `suppressed_to_null=False`; the shared reader's `strict=False` cast is
  purely defensive.
- **Dedup is purely defensive.** The natural key is verified unique in
  every bronze file, files cover disjoint school years, and zfill
  creates no collisions. The collision guard runs first;
  `sort_col="num_staff"` would prefer a row with a reported value on any
  hypothetical future republication.
- **Quality checks (§15b)**, all verified against bronze across all 15
  years (2011-2025): axis<->attribute containment (17 valid pairs);
  exactly 51 state rows per year (17 labels x 3 employee types); the complete 17-label
  grid per (year, geography, employee_type) cell; the per-axis sub-grid
  (5/2/2/2/6 labels per axis per cell); and the §5b race-sum ==
  gender-sum consistency fact at state level (conditional aggregation,
  never a self-join). `num_staff >= 0` is covered by the unit-derived
  count range check, so no duplicate is authored. The employment-vs-gender
  and certification-vs-gender state checks allow 2% and 1% (D-33,
  2026-10-25; were 1% and 0.5%): both gaps have grown over the years (to
  0.96% and 0.47% in 2024-25), so the old limits had almost no headroom.
  Each check's description lists the per-year maxima and the likely cause:
  the employment excess is mostly missing from the district rows (staff in
  more than one district counted under both statuses at state level); the
  certification shortfall is support personnel in neither certification
  bucket in 12-21 districts a year since 2021.
- **Employee groups present.** A school or district has rows only for the
  employee groups it reports staff in (see the shared module; the cells
  are the same in all three sibling topics).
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

TOPIC = "certified_personnel_composition"
GOLD_DIR = Path("data/gold/education/certified_personnel_composition")

# The five bronze DATA_CATEGORY families this topic owns (the 17 headcount
# labels). The other two families (Positions, Years Experience) belong to
# the compensation / experience sibling topics.
COMPOSITION_BRONZE_FAMILIES: list[str] = [
    "Certificate Level",
    "Certified Personnel",
    "Gender",
    "Personnel",
    "Race/Ethnicity",
]

# DATA_CATEGORY -> staff_attribute_category (snake_case per §10). Renames
# the confusing bronze family names: "Certified Personnel" (also the
# dataset's own name) -> certification_status; the vague "Personnel" ->
# employment_status.
STAFF_ATTRIBUTE_CATEGORY_MAP: dict[str, str] = {
    "Certificate Level": "certificate_level",
    "Certified Personnel": "certification_status",
    "Gender": "gender",
    "Personnel": "employment_status",
    "Race/Ethnicity": "race_ethnicity",
}

# DATA_SUB_CATEGORY -> staff_attribute (snake_case per §10). Notes:
# - "Other *" (a Certificate Level value; the asterisk flags a source
#   footnote) -> "other".
# - "Asian" -> "asian_pacific_islander": the 6-bucket staff race scheme is
#   the pre-1997 OMB combined bucket (§5b math test in the module
#   docstring); never map to bare "asian" for this source.
STAFF_ATTRIBUTE_MAP: dict[str, str] = {
    "4 Yr Bachelor's": "4_yr_bachelors",
    "5 Yr Master's": "5_yr_masters",
    "6 Yr Specialist's": "6_yr_specialists",
    "7 Yr Doctoral": "7_yr_doctoral",
    "Other *": "other",
    "Professional": "professional",
    "Provisional": "provisional",
    "Female": "female",
    "Male": "male",
    "Full-time": "full_time",
    "Part-time": "part_time",
    "Asian": "asian_pacific_islander",
    "Black": "black",
    "Hispanic": "hispanic",
    "Multiracial": "multiracial",
    "Native American": "native_american",
    "White": "white",
}

# The 17 valid (staff_attribute_category, staff_attribute) pairs —
# staff_attribute_category is functionally determined by staff_attribute.
# Verified identical in all 15 bronze files; authored as a containment
# quality check.
VALID_AXIS_ATTRIBUTE_PAIRS: dict[str, list[str]] = {
    "certificate_level": [
        "4_yr_bachelors",
        "5_yr_masters",
        "6_yr_specialists",
        "7_yr_doctoral",
        "other",
    ],
    "certification_status": ["professional", "provisional"],
    "gender": ["female", "male"],
    "employment_status": ["full_time", "part_time"],
    "race_ethnicity": [
        "asian_pacific_islander",
        "black",
        "hispanic",
        "multiracial",
        "native_american",
        "white",
    ],
}

# Gold fact column order. `detail_level` is carried through dedup /
# geography-nulling / export splitting, then dropped by export_to_parquet().
# No `demographic` column — gender/race here are STAFF attributes.
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "employee_type",
    "staff_attribute_category",
    "staff_attribute",
    "num_staff",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "employee_type": pl.Utf8,
    "staff_attribute_category": pl.Utf8,
    "staff_attribute": pl.Utf8,
    "num_staff": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS: list[str] = ["num_staff"]

NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "employee_type",
    "staff_attribute_category",
    "staff_attribute",
    "detail_level",
]


# =============================================================================
# Family filter + label mapping
# =============================================================================


def filter_and_map(combined: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Filter the combined bronze frame to the 17 headcount labels and map
    the two staff-attribute columns.

    Records the per-year filtered-row counts (the sibling topics' 10
    labels) and both categorical recodes on the manifest. The "99999999"
    replace_strict default makes any new bronze label fail manifest.write()
    (unmapped_count > 0) instead of passing through silently.
    """
    dropped = (
        combined.filter(~pl.col("DATA_CATEGORY").is_in(COMPOSITION_BRONZE_FAMILIES))
        .group_by("year")
        .len()
    )
    for year, count in sorted(dropped.iter_rows()):
        manifest.record_filtered(
            year,
            count,
            "non_composition_families_owned_by_sibling_topics",
        )

    df = combined.filter(pl.col("DATA_CATEGORY").is_in(COMPOSITION_BRONZE_FAMILIES))
    df = df.with_columns(
        pl.col("DATA_CATEGORY")
        .replace_strict(STAFF_ATTRIBUTE_CATEGORY_MAP, default="99999999")
        .alias("staff_attribute_category"),
        pl.col("DATA_SUB_CATEGORY")
        .replace_strict(STAFF_ATTRIBUTE_MAP, default="99999999")
        .alias("staff_attribute"),
    )
    manifest.record_categorical(
        column="staff_attribute_category",
        map_dict=STAFF_ATTRIBUTE_CATEGORY_MAP,
        bronze_series=df["DATA_CATEGORY"],
        gold_series=df["staff_attribute_category"],
    )
    manifest.record_categorical(
        column="staff_attribute",
        map_dict=STAFF_ATTRIBUTE_MAP,
        bronze_series=df["DATA_SUB_CATEGORY"],
        gold_series=df["staff_attribute"],
    )

    # All 17 labels are verified-integral whole-person headcounts with zero
    # NULLs across all 15 bronze years — re-assert both facts so the Int64
    # cast is provably lossless, then cast.
    null_count = df["measure_value"].null_count()
    if null_count > 0:
        raise ValueError(
            f"{TOPIC}: {null_count} NULL measure_value rows in the headcount "
            "families — this source has no suppression; a NULL means a new "
            "non-numeric marker appeared in bronze. Investigate before serving."
        )
    fractional = df.filter(pl.col("measure_value") != pl.col("measure_value").floor())
    if fractional.height > 0:
        raise ValueError(
            f"{TOPIC}: {fractional.height} fractional measure_value rows in "
            "the headcount families (verified 0 across all bronze years) — "
            f"e.g. {fractional.head(5).to_dicts()}. Integer cast would lose "
            "data; investigate."
        )

    return df.select(
        pl.col("year"),
        pl.col("district_code"),
        pl.col("school_code"),
        pl.col("employee_type"),
        pl.col("staff_attribute_category"),
        pl.col("staff_attribute"),
        pl.col("measure_value").cast(pl.Int64).alias("num_staff"),
        pl.col("detail_level"),
    )


# =============================================================================
# §4b known-source-defect masks
# =============================================================================

# (mask predicate, manifest reason, affected years) — see main() step 3b for
# the axis-sum evidence behind each window.
_SOURCE_DEFECT_MASKS: list[tuple[pl.Expr, str, list[int]]] = [
    (
        (pl.col("year") == 2017)
        & (pl.col("staff_attribute_category") == "certification_status"),
        "2016-17 source defect: the certification_status axis captured ~3% "
        "of staff at every level for all three employee types (state axis "
        "sums 714/3,368/222 vs gender-axis sums 10,551/115,168/14,323) — "
        "known-source-defect mask per §4b; rows preserved.",
        [2017],
    ),
    (
        (pl.col("year") == 2020) & (pl.col("staff_attribute") == "provisional"),
        "2019-20 source defect: provisional counts collapsed to ~19% of "
        "adjacent years (state teachers 900 vs 4,745/4,716; 102 of 214 "
        "districts report zero) while professional counts pass the "
        "certification-vs-gender axis-sum test — known-source-defect mask "
        "per §4b; rows preserved.",
        [2020],
    ),
]


def _apply_source_defect_masks(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL num_staff on the two verified source-defect windows (§4b)."""
    for predicate, reason, years in _SOURCE_DEFECT_MASKS:
        affected = df.filter(predicate).height
        if affected == 0:
            raise ValueError(
                f"{TOPIC}: source-defect mask matched 0 rows ({reason[:60]}…) "
                "— bronze changed; re-verify the defect window before masking."
            )
        manifest.record_masked(
            column="num_staff", count=affected, reason=reason, years=years
        )
        logger.info("§4b mask: NULLed num_staff on %d rows (%s)", affected, years)
        df = df.with_columns(
            pl.when(predicate)
            .then(None)
            .otherwise(pl.col("num_staff"))
            .alias("num_staff")
        )
    return df


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for this topic."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read all 15 bronze CSVs through the shared reader (read-loss,
    # per-file metadata, bronze counts, and the employee_type recode are
    # recorded on this manifest), then filter to the 17 headcount labels
    # and map the staff-attribute columns.
    combined = read_combined_bronze(manifest)
    combined = filter_and_map(combined, manifest)
    logger.info("Composition rows after family filter: %d", combined.height)

    # 1b. Single-school charters whose district row the source omits
    # (2018, 2019, 2025): copy the one school's rows to the district level
    # (D-9; module docstring). Before the collision guard so it sees them.
    combined = add_single_school_charter_district_rows(combined, manifest=manifest)

    # 2. Collision guard BEFORE dedup: duplicate natural keys with divergent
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
    # sort_col="num_staff" prefers a row with a reported value on any
    # hypothetical future republication.
    pre_dedup = dict(combined.group_by("year").len().iter_rows())
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=[
            "year",
            "district_code",
            "school_code",
            "employee_type",
            "staff_attribute_category",
            "staff_attribute",
        ],
        district_keys=[
            "year",
            "district_code",
            "employee_type",
            "staff_attribute_category",
            "staff_attribute",
        ],
        state_keys=[
            "year",
            "employee_type",
            "staff_attribute_category",
            "staff_attribute",
        ],
        sort_col="num_staff",
    )
    post_dedup = dict(combined.group_by("year").len().iter_rows())
    for year in sorted(pre_dedup):
        removed = pre_dedup[year] - post_dedup.get(year, 0)
        if removed > 0:
            manifest.record_filtered(year, removed, "duplicate_rows_deduped")

    # 3. Geography nulling — the shared reader's sentinel translation
    # already left state rows (NULL, NULL) and district rows
    # school_code=NULL, but the shared rule source keeps transform and
    # validator in lockstep.
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # 3b. §4b known-source-defect masks (retained_students-2012 precedent).
    # Diagnostic: in every normal year the certification_status axis sums
    # to the gender axis within ~±20 at the state rows (the same certified
    # population partitioned two ways). Two collection cycles fail it and
    # are masked to NULL (rows preserved, counts ledgered):
    #   * 2016-17: the ENTIRE certification_status axis captured ~3% of
    #     staff for all three employee types (state gaps vs gender sums:
    #     administrators 9,837; teachers 111,800; support 14,101) —
    #     professional AND provisional masked for year 2017.
    #   * 2019-20: the provisional bucket only (teachers 900 vs a
    #     gender-sum-implied ~4,809 and 4,745/4,716 neighbors; support 28
    #     vs ~113; admins 21 vs 29; professional passes the axis-sum test)
    #     — provisional masked for year 2020.
    combined = _apply_source_defect_masks(combined, manifest)

    # Pre-export sanity. Outside the two masked defect windows num_staff
    # has zero NULLs (asserted above), so any other spike is a regression.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status == "warning":
        logger.warning("Unexpected NULL-rate spikes: %s", spikes.details)
    validate_output(
        combined,
        required_non_null=[
            "year",
            "detail_level",
            "employee_type",
            "staff_attribute_category",
            "staff_attribute",
        ],
    )

    # 4. Manifest stats on the FINAL DataFrame, then export.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 5. Contract from the in-code column declaration.
    _emit_contract(
        year_range=(int(combined["year"].min()), int(combined["year"].max()))
    )

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 6. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _quality_checks() -> list[dict]:
    """Cross-column / structural invariants (§15b), verified against bronze.

    Every check below was tested against all 15 bronze files (the 15th,
    2024-25, re-tested on 2026-10-24); observed margins are in the
    descriptions. num_staff non-negativity is NOT re-authored here — the
    `count` unit already derives a `>= 0` range check, and a duplicate
    would be decorative.
    """
    valid_pairs = ", ".join(
        f"('{axis}', '{attribute}')"
        for axis, attributes in VALID_AXIS_ATTRIBUTE_PAIRS.items()
        for attribute in attributes
    )
    return [
        {
            "name": "staff_attribute_category_attribute_valid_pair",
            "description": (
                "staff_attribute_category is functionally determined by "
                "staff_attribute: every (staff_attribute_category, "
                "staff_attribute) combination is one of the 17 valid pairs "
                "published by GOSA (verified identical in all 15 bronze "
                "years)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE (staff_attribute_category, staff_attribute) "
                f"NOT IN ({valid_pairs})"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_rows_exactly_51_per_year",
            "description": (
                "Structural fact: every year carries exactly 51 state-level "
                "rows (17 staff-attribute labels x 3 employee types). "
                "Verified in all 15 bronze years."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year FROM {object} GROUP BY year "
                "HAVING SUM(CASE WHEN district_code IS NULL "
                "THEN 1 ELSE 0 END) <> 51"
                ") AS bad"
            ),
            "mustBe": 0,
        },
        {
            "name": "complete_17_label_grid_per_cell",
            "description": (
                "Structural fact: every (year, geography, employee_type) "
                "cell carries the complete grid of exactly 17 rows with 17 "
                "distinct staff_attribute labels — GOSA publishes the full "
                "measurement grid for every entity (zeros included, nothing "
                "suppressed), so the family filter inherits a complete "
                "17-label sub-grid. Verified in all 15 bronze years. GROUP "
                "BY treats NULL geography keys as equal, so the check "
                "self-scopes to each detail level."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year, district_code, school_code, employee_type "
                "FROM {object} "
                "GROUP BY year, district_code, school_code, employee_type "
                "HAVING COUNT(*) <> 17 "
                "OR COUNT(DISTINCT staff_attribute) <> 17"
                ") AS bad"
            ),
            "mustBe": 0,
        },
        {
            "name": "per_axis_attribute_count_per_cell",
            "description": (
                "Structural fact: within every (year, geography, "
                "employee_type) cell, each staff-attribute axis carries "
                "exactly its own full label set — 5 certificate levels, 2 "
                "certification statuses, 2 genders, 2 employment statuses, "
                "6 race/ethnicity buckets. Verified in all 15 bronze years. "
                "GROUP BY treats NULL geography keys as equal, so the check "
                "self-scopes to each detail level."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year, district_code, school_code, employee_type, "
                "staff_attribute_category FROM {object} "
                "GROUP BY year, district_code, school_code, employee_type, "
                "staff_attribute_category "
                "HAVING COUNT(*) <> "
                "(CASE staff_attribute_category "
                "WHEN 'certificate_level' THEN 5 "
                "WHEN 'race_ethnicity' THEN 6 "
                "ELSE 2 END) "
                "OR COUNT(DISTINCT staff_attribute) <> "
                "(CASE staff_attribute_category "
                "WHEN 'certificate_level' THEN 5 "
                "WHEN 'race_ethnicity' THEN 6 "
                "ELSE 2 END)"
                ") AS bad"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_race_sums_match_gender_sums",
            "description": (
                "§5b consistency fact behind the combined "
                "asian_pacific_islander bucket: at state level, the 6 "
                "race-bucket headcounts and the 2 gender-bucket headcounts "
                "sum over the same certified-personnel population, so per "
                "(year, employee_type) the two sums differ by at most 0.1% "
                "relative (observed max residual across all 15 bronze "
                "years: 0.038%, in both directions). Written as one "
                "conditional-aggregation scan — never a self-join (§15b)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year, employee_type, "
                "SUM(CASE WHEN staff_attribute_category = 'race_ethnicity' "
                "THEN num_staff END) AS race_total, "
                "SUM(CASE WHEN staff_attribute_category = 'gender' "
                "THEN num_staff END) AS gender_total "
                "FROM {object} WHERE district_code IS NULL "
                "AND staff_attribute_category IN ('race_ethnicity', 'gender') "
                "GROUP BY year, employee_type"
                ") AS sums "
                "WHERE race_total IS NOT NULL AND gender_total IS NOT NULL "
                "AND ABS(race_total - gender_total) > "
                "0.001 * GREATEST(race_total, gender_total)"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_certificate_level_sums_match_gender_sums",
            "description": (
                "Axis-partition fact: at state level the certificate_level axis and "
                "the gender axis sum over the same certified population, so per (year, "
                "employee_type) the two sums differ by at most 0.001 relative "
                "(observed max residual 6 staff, 0.005%). Conditional aggregation - "
                "never a self-join (§15b)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year, employee_type, "
                "SUM(CASE WHEN staff_attribute_category = 'certificate_level' "
                "THEN num_staff END) AS axis_total, "
                "SUM(CASE WHEN staff_attribute_category = 'gender' "
                "THEN num_staff END) AS gender_total "
                "FROM {object} WHERE district_code IS NULL "
                "AND staff_attribute_category IN ('certificate_level', 'gender') "
                "GROUP BY year, employee_type"
                ") AS sums "
                "WHERE axis_total IS NOT NULL AND gender_total IS NOT NULL "
                "AND ABS(axis_total - gender_total) > "
                "0.001 * GREATEST(axis_total, gender_total)"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_employment_status_sums_match_gender_sums",
            "description": (
                "Axis-partition fact: at state level the employment_status axis and "
                "the gender axis sum over the same certified population, so per (year, "
                "employee_type) the two sums differ by at most 2% relative. The "
                "employment axis is never the smaller (excess +1 to +907 staff), and "
                "its largest relative excess per year has grown from 0.03% to 0.96%: "
                "2011 0.03%, 2012 0.13%, 2013 0.13%, 2014 0.20%, 2015 0.24%, 2016 "
                "0.31%, 2017 0.64%, 2018 0.66%, 2019 0.65%, 2020 0.78%, 2021 0.87%, "
                "2022 0.93%, 2023 0.92%, 2024 0.88%, 2025 0.96% (2025 support "
                "personnel, 188 staff; the largest in staff is 907, 0.72%, 2025 PK-12 "
                "teachers). Most of the excess is absent from the district rows "
                "(2025: 160 of 907 for PK-12 teachers, 0 of 188 for support "
                "personnel), so it comes mainly from staff working in more than one "
                "district, consistent with a person counted once as full-time and "
                "once as part-time at state level but once by gender. 2% leaves about "
                "twice the 2025 gap. Conditional aggregation - never a self-join "
                "(§15b)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year, employee_type, "
                "SUM(CASE WHEN staff_attribute_category = 'employment_status' "
                "THEN num_staff END) AS axis_total, "
                "SUM(CASE WHEN staff_attribute_category = 'gender' "
                "THEN num_staff END) AS gender_total "
                "FROM {object} WHERE district_code IS NULL "
                "AND staff_attribute_category IN ('employment_status', 'gender') "
                "GROUP BY year, employee_type"
                ") AS sums "
                "WHERE axis_total IS NOT NULL AND gender_total IS NOT NULL "
                "AND ABS(axis_total - gender_total) > "
                "0.02 * GREATEST(axis_total, gender_total)"
            ),
            "mustBe": 0,
        },
        {
            "name": "num_staff_null_only_in_defect_mask_windows",
            "description": (
                "num_staff is NULL exactly on the two §4b "
                "known-source-defect mask windows and nowhere else: the "
                "entire certification_status axis in 2017, and the "
                "provisional bucket in 2020. Everywhere else the source "
                "has no suppression and zero NULLs (verified across all "
                "15 bronze years). The biconditional guards both a mask "
                "regression (a defect cell served) and a new unexplained "
                "NULL."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                "(num_staff IS NULL) <> ("
                "(year = 2017 AND staff_attribute_category = "
                "'certification_status') "
                "OR (year = 2020 AND staff_attribute = 'provisional'))"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_certification_sums_match_gender_sums",
            "description": (
                "The axis-partition fact behind the §4b defect masks: at state level "
                "the certification_status axis and the gender axis sum over the same "
                "certified population, so per (year, employee_type) the two sums "
                "differ by at most 1% relative. Largest relative gap per year outside "
                "the masked windows: under 0.02% in 2011-2019, then 2021 0.28%, 2022 "
                "0.38%, 2023 0.35%, 2024 0.47%, 2025 0.46%, each time support "
                "personnel short on the certification axis (by 44-89 staff, the same "
                "shortfall summed over 12-21 districts each year), consistent with "
                "some support staff reported with a gender but in neither "
                "certification bucket; the source does not say. 1% leaves about twice "
                "the largest gap. Groups whose certification cells are masked (2017; "
                "2020, where provisional is masked) are excluded via the NULL-count "
                "filter, so the check self-scopes to served data. Conditional "
                "aggregation — never a self-join (§15b)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year, employee_type, "
                "SUM(CASE WHEN staff_attribute_category = "
                "'certification_status' THEN num_staff END) AS cert_total, "
                "SUM(CASE WHEN staff_attribute_category = 'gender' "
                "THEN num_staff END) AS gender_total, "
                "COUNT(CASE WHEN staff_attribute_category = "
                "'certification_status' AND num_staff IS NULL "
                "THEN 1 END) AS masked_cells "
                "FROM {object} WHERE district_code IS NULL "
                "AND staff_attribute_category IN "
                "('certification_status', 'gender') "
                "GROUP BY year, employee_type"
                ") AS sums "
                "WHERE masked_cells = 0 "
                "AND cert_total IS NOT NULL AND gender_total IS NOT NULL "
                "AND ABS(cert_total - gender_total) > "
                "0.01 * GREATEST(cert_total, gender_total)"
            ),
            "mustBe": 0,
        },
        charter_district_quality_check(
            keys=["employee_type", "staff_attribute_category", "staff_attribute"],
            metrics=["num_staff"],
            description=(
                "A single-school state charter (7-digit district code "
                "starting 782 or 783 whose rows carry one school code that "
                "year) has a district row for every school row, on the same "
                "employee_type, staff_attribute_category and "
                "staff_attribute, with the same num_staff, and no other "
                "district row; checked in every year 2011-2025. It covers "
                "the district rows the source publishes (the evidence that "
                "copying is exact) and the ones copied from the school row "
                "where the source omits them (2018, 2019, 2025)."
            ),
        ),
    ]


def _emit_contract(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract. Column order == STANDARD_COLUMNS minus
    detail_level."""
    write_data_dictionary(
        version="1.0.0",
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Georgia certified-personnel staff composition, from the "
            "Governor's Office of Education and Workforce Strategy (GOEWS, "
            "formerly GOSA) Certified "
            "Personnel report (compiled from local school systems' "
            "Certified/Classified Personnel Information (CPI) submissions). "
            "For every Georgia public school, for each school district "
            "(all but `799` State Schools in 2024-25; see limitations), "
            "and for the state as a whole, publishes staff "
            "headcounts along five "
            "mutually exclusive staff-attribute axes — certificate level "
            "(Bachelor's through Doctoral, plus Other), certification "
            "status (Professional / Provisional), gender, employment "
            "status (Full/Part-time), and race/ethnicity — for each of "
            "three employee groups (Administrators, PK-12 Teachers, "
            "Support Personnel) that the school or district reports staff "
            "in, school years 2010-11 through 2024-25. "
            "This topic covers WHO the staff are; its sibling topics from "
            "the same GOSA source cover how experienced they are "
            "(`certified_personnel_experience`: years-of-experience band "
            "headcounts and the mean) and their positions and pay "
            "(`certified_personnel_compensation`: FTE position counts and "
            "average salary/contract days)."
        ),
        title="Certified Personnel Composition (Staff Characteristics)",
        summary=(
            "Staff headcounts by certificate level, certification status, "
            "gender, employment status, and race/ethnicity for Georgia "
            "schools and districts, 2011-2025."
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
                    "Which staff group the headcount covers: "
                    "administrators, PK-12 teachers, or support personnel."
                ),
                "description": (
                    "Employee group this headcount covers. Snake_case "
                    "recode of bronze EMPLOYEE_TYPE: `administrators`, "
                    "`pk_12_teachers`, `support_personnel`."
                ),
            },
            {
                "name": "staff_attribute_category",
                "type": "string",
                "nullable": False,
                "example": "race_ethnicity",
                "validValues": sorted(STAFF_ATTRIBUTE_CATEGORY_MAP.values()),
                "short_description": (
                    "Which staff-attribute axis the row slices by: "
                    "certificate level, certification status, gender, "
                    "employment status, or race/ethnicity."
                ),
                "description": (
                    "The staff-attribute axis this row belongs to. Each of "
                    "the five axes partitions the SAME certified-personnel "
                    "population a different way, so rows from different "
                    "axes must never be summed together. Renamed from the "
                    "confusing bronze DATA_CATEGORY family names: bronze "
                    "`Certified Personnel` -> `certification_status`, "
                    "bronze `Personnel` -> `employment_status`; the other "
                    "three are direct snake_case recodes. The axis is "
                    "functionally determined by `staff_attribute` (17 "
                    "valid pairs, enforced by a quality check)."
                ),
            },
            {
                "name": "staff_attribute",
                "type": "string",
                "nullable": False,
                "example": "5_yr_masters",
                "validValues": sorted(set(STAFF_ATTRIBUTE_MAP.values())),
                "short_description": (
                    "The specific attribute value within the chosen axis "
                    "(e.g. 5_yr_masters, professional, female, full_time, "
                    "black)."
                ),
                "description": (
                    "Specific attribute value within the axis. Snake_case "
                    "recode of bronze DATA_SUB_CATEGORY — e.g. "
                    "`5_yr_masters` (axis `certificate_level`), "
                    "`professional` (axis `certification_status`), "
                    "`full_time` (axis `employment_status`). `other` is "
                    "the fifth CERTIFICATE LEVEL bucket (bronze `Other *`; "
                    "the asterisk flags a source footnote), not a race "
                    "value. Gender and race values reuse the canonical "
                    "demographic vocabulary but describe STAFF — there is "
                    "no `demographic` column and no join to the "
                    "demographics dimension. `asian_pacific_islander` is "
                    "the bronze staff-race label `Asian`: the source "
                    "publishes only 6 race buckets with no separate "
                    "Pacific Islander label in any year, and state-level "
                    "race-bucket sums equal the gender-bucket sums (same "
                    "population, residuals under 0.04% in both directions) "
                    "— the pre-1997 OMB combined Asian + Pacific Islander "
                    "bucket per data-cleaning-standards §5b. Certification "
                    "status caveat: two source-defect windows on this axis "
                    "are masked to NULL (see num_staff) — the whole axis in "
                    "2017 and the provisional bucket in 2020."
                ),
            },
            {
                "name": "num_staff",
                "type": "int64",
                "unit": "count",
                "key_metric": True,
                "example": 42,
                "null_meaning": (
                    "Known-source-defect mask (§4b), NOT suppression: the "
                    "2016-17 certification_status axis (all values) and "
                    "the 2019-20 provisional counts are demonstrably wrong "
                    "at the source and are NULLed rather than served. All "
                    "other cells are never NULL."
                ),
                "short_description": (
                    "Whole-person headcount of staff in the employee group "
                    "with the given attribute value."
                ),
                "description": (
                    "Whole-person headcount of certified personnel in the "
                    "employee group carrying the row's staff-attribute "
                    "value. All 17 labels are verified-integral counts; "
                    "the source has no suppression (zeros are real). Each "
                    "staff_attribute_category "
                    "axis partitions the same population, so only sum "
                    "num_staff across rows WITHIN one axis (one "
                    "staff_attribute_category value) — never across axes. "
                    "Do not sum school rows to rebuild district or state "
                    "headcounts (staff serving multiple schools are "
                    "counted once per school assignment but deduplicated "
                    "at higher levels). Two known source-defect windows on "
                    "the certification_status axis are masked to NULL per "
                    "§4b (the certification-axis staff sums otherwise "
                    "match the gender-axis sums within ~0.5% — the "
                    "internal test both windows fail): the ENTIRE axis in "
                    "the 2016-17 file (captured ~3% of staff at every "
                    "level, e.g. state professional PK-12 teachers 2,689 "
                    "vs ~110,000 in adjacent years) and the provisional "
                    "bucket in the 2019-20 file (state teachers 900 vs "
                    "4,745/4,716 neighbors; 102 of 214 districts at zero; "
                    "professional passes the axis-sum test and is served). "
                    "The bad values are recorded in the transform manifest "
                    "and remain in bronze; they are not served."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        suppressed_to_null=False,
        limitations=(
            "This source has no suppression markers in any year (2010-11 "
            "through 2024-25); zero counts are published as real `0` "
            "values. num_staff is NULL only on the two masked "
            "source-defect windows described below. The five "
            "staff_attribute_category axes each partition the SAME "
            "certified-personnel population a different way — sum "
            "num_staff only across rows within a single axis, never "
            "across axes (the total would multiply-count every person). "
            "staff_attribute_category is functionally determined by "
            "staff_attribute (17 valid pairs). There is no total row: a "
            "group's staff total is the sum within one axis, and the axes "
            "do not give exactly the same total: at state level each axis "
            "sums to within 1%% of the gender axis (the employment_status "
            "axis runs highest; see the axis quality checks). A school or "
            "district has rows only for the employee "
            "groups it reports staff in. Gender and race/ethnicity "
            "values reuse the canonical demographic vocabulary but "
            "describe STAFF, not the student demographic axis — there is "
            "no `demographic` column and these rows do not join the "
            "demographics dimension. The race_ethnicity axis uses the "
            "pre-1997 OMB combined `asian_pacific_islander` bucket (no "
            "separate Pacific Islander label exists in the source). Two "
            "known source-defect windows on the certification_status "
            "axis are MASKED to NULL rather than served (§4b "
            "known-source-defect rule; both fail the internal "
            "certification-vs-gender axis-sum test that every other year "
            "passes within ~0.5%%): the entire axis in the 2016-17 file "
            "(captured ~3%% of staff at every level) and the provisional "
            "bucket in the 2019-20 file (~19%% of adjacent years; 102 of "
            "214 districts at zero; professional passes the test and is "
            "served). The published defect values remain in bronze and "
            "in the transform manifest's mask ledger. School rows "
            "must not be summed to rebuild district or state headcounts: "
            "staff serving multiple schools are counted once per school "
            "assignment but deduplicated at higher levels, so a district "
            "count can even be smaller than a single school's count "
            "(observed only in employment_status/part_time; 1,938 cells). "
            "District rows are served where the source publishes them. For a "
            "single-school state charter (7-digit district code) whose "
            "district row the source omits, the district row is a copy of "
            "its one school row (6 charters in 2017-18, 2 in 2018-19, 29 "
            "in 2024-25); where the source does publish such a charter's "
            "district row, it equals the school row. `799` State Schools "
            "has school rows but no district row in 2024-25; its schools "
            "and the state rows are still served, and no other district "
            "row is built from school rows. "
            "State rows have NULL district_code and school_code; district "
            "rows have NULL school_code. Experience and "
            "compensation/salary measures from the same GOSA source live "
            "in the sibling topics `certified_personnel_experience` and "
            "`certified_personnel_compensation`."
        ),
        quality_checks=_quality_checks(),
        tags=SOURCE_TAGS,
        # staff_attribute is only meaningful within a chosen
        # staff_attribute_category (the five axes' label sets are
        # disjoint), so the two filter together — surfaced to API/MCP
        # consumers as a filter_hint.
        dependent_filters=[
            {
                "primary": "staff_attribute_category",
                "dependent": "staff_attribute",
                "note": (
                    "Filter staff_attribute together with "
                    "staff_attribute_category — the valid attribute set "
                    "depends on the chosen axis (5 certificate levels, 2 "
                    "certification statuses, 2 genders, 2 employment "
                    "statuses, 6 race/ethnicity buckets)."
                ),
            }
        ],
        non_additive=[
            {
                "column": "staff_attribute_category",
                "reason": (
                    "Each category (race, gender, certification, and so on) splits the "
                    "same staff a different way, so adding rows across categories "
                    "counts every person once per category."
                ),
            },
            {
                "column": "school_code",
                "metrics": ["num_staff"],
                "reason": (
                    "Staff serving several schools are counted once at each school but "
                    "once in the district and state rows, so school rows can add up to "
                    "more than the published district or state figure."
                ),
            },
        ],
        search_aliases={
            "en": [
                "teacher demographics",
                "teacher diversity",
                "teachers by race",
                "educator gender",
                "degree level",
                "teacher credentials",
                "certification status",
                "full-time teachers",
                "staff race",
            ],
            "es": [
                "diversidad de maestros",
                "maestros por raza",
                "docentes por género",
                "nivel de estudios",
                "credenciales de docentes",
                "perfil del personal",
                "estatus de certificación",
                "docentes de tiempo completo",
            ],
        },
    )


if __name__ == "__main__":
    main()
