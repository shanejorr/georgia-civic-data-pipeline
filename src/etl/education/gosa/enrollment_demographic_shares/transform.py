"""Transform the shared enrollment_by_subgroup_programs bronze into tidy
demographic-share gold (``enrollment_demographic_shares``).

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — "Enrollment by
Subgroup Programs", 22 files spanning school years 2003-04 through 2024-25.
This DERIVED topic exposes the demographic-share side of that publication:
for every Georgia public school, district, and the state, the share of
enrollment in each of 12 demographic subgroups. The sibling topic
``enrollment_program_participation`` exposes the program side of the SAME
bronze files; all bronze reading/era/ID/scaling logic both topics must agree
on lives in ``_enrollment_subgroup_programs_shared``.

Design decisions (clean-room from bronze-data-structure.md + standards;
every bronze claim re-verified 2026-06-11):

- **Tidy long unpivot.** The 12 wide ``pct_<demographic>`` columns become
  one row per (year, district_code, school_code, demographic). Expansion
  factor is exactly 12x the (deduplicated) wide row count.
- **Uniform demographic grid.** Era gaps (pre-2011 bronze has no migrant /
  male / female columns; 2012-2017 bronze drops male/female) emit rows with
  ``enrollment_ratio = NULL`` rather than dropping the rows, so every
  entity-year carries the same 12 demographics. Pinned by the
  ``twelve_demographic_rows_per_entity`` and ``era_gap_demographics_null``
  quality checks.
- **Asian/Pacific Islander (§5b).** Bronze publishes exactly 6 race buckets
  in all 22 years and never a separate Pacific Islander column anywhere.
  The math test is inconclusive here (race percentages are integer-rounded:
  verified state-row race sums are 101 in 2004, 99 in 2011 — pure rounding
  noise), so the structural argument governs, and §5b's known-combined list
  already includes this bronze: bare "Asian" is the pre-1997 OMB combined
  bucket, mapped to ``asian_pacific_islander``. The remap happens BEFORE
  ``normalize_demographic_column`` via the column->label map below.
- **No ``all`` row.** GOSA publishes no category-total share column, so no
  ``all`` demographic exists in this topic (nothing to unpivot from).
- **``enrollment_ratio`` is ``unit: ratio``, not ``proportion``.** Bronze
  is 0-100 (divided by 100 here, §4), but bronze legitimately exceeds 100
  for special-population shares at alternative/behavioral/early-childhood/
  state-special schools, where the count of students served exceeds the
  October FTE snapshot denominator: verified maxima are ED 132 (2008
  Mountain Creek Academy, 705:0108) -> 1.32 and SWD 117 (2004 Butler Early
  Childhood Center, 611:0179) -> 1.17. These are extreme-but-conceivable
  (§4b: preserve + document), so the bounded-proportion check would be
  wrong; the ``enrollment_ratio_sane_upper_bound`` quality check (<= 1.5)
  still catches any unscaled 0-100 regression.
- **AYP-era denormalization.** ``met_ayp`` / ``improvement_status`` are
  entity-level NCLB indicators published 2004-2010 only; the unpivot
  repeats them across the 12 demographic rows per entity (intentional —
  no sidecar table). NULL from 2011 on (pinned by
  ``ayp_columns_null_post_2010``). Sentinels ('', ' ', '.', 'N/A') -> NULL;
  codes lowercase via shared maps recorded to the manifest. Both are
  **excluded from the row grain** (``exclude_from_grain``): they describe
  the entity-year rather than identify the row — (year, district_code,
  school_code, demographic) is unique on its own in every year — and
  keeping them in the grain forced serving-layer consumers to pin a value,
  which silently excluded every post-2010 (NULL-era) row.
- **Race partition-sum check authored at a loose tolerance; male+female
  check authored tight.** Race shares are published as integer-rounded
  percentages (six values each rounded to 1pp -> sums legitimately land
  anywhere near 0.97-1.03), real all-zero race rows exist, and 2023-2025
  TFS suppression NULLs individual cells — so ``race_shares_sum_to_one``
  requires all six shares non-NULL and a positive sum, and pins
  |sum - 1| <= 0.10 (measured range 0.93-1.02 over 46,733 groups), which
  still catches a dropped/duplicated bucket (0.2-0.5 shift) or a partially
  unscaled era. The male+female pair IS provably tight: across all 22,461 pairs
  where both shares are non-NULL, |male + female - 1| <= 0.03 with zero
  violations, so ``male_female_shares_sum_to_one`` pins it (NULL-guarded).
- **Dedup tie-break.** Bronze repeats verified: 2004 has 109 exact
  duplicate rows (full-row byte-identical repeats); 2009 has 4 duplicate
  key groups (2 byte-identical; 2 — Ivy Prep 768:ALL, Scholars Academy
  770:ALL — differ only in the School Name / Grades dimension attributes
  that never enter the fact table, with all 9 shares and both AYP values
  identical). ``assert_no_natural_key_collisions`` (metrics + both AYP
  categoricals) proves the duplicates agree on every fact column before
  ``deduplicate_by_detail_level`` removes them; ``sort_col=
  "enrollment_ratio"`` is the documented safety-net tie-break (prefer a
  populated share over a hypothetical null twin). Removals are recorded
  per year via ``manifest.record_filtered``.
- **2011 LEP school-level sparsity.** The 2011 file suppresses
  ``ENROLL_PERCENT_LEP`` on ~87%% of school rows (district/state complete;
  2012+ complete) — GOSA's pre-CCRPI cell-suppression policy. Values
  present are real; nothing is imputed. Surfaces as an expected
  english_learners NULL-rate spike in 2011.
- **Detail levels.** state/district/school; 2009 and 2010 publish no state
  row (none is synthesized). The 2022 single-school charter aggregates
  mislabeled School/'ALL' are reclassified to district in the shared module
  (recorded via ``record_reclassified``).
- **No §4b masks.** No value in any era is impossible on the metric's
  domain (the >1.0 ratios are real published GOSA artifacts, documented
  above; negatives do not occur — verified).
- **2025 refresh (2026-10-24).** The 2024-25 file has the 2023-24 header
  byte for byte, so it routes through the shared ``era_c`` reader with no
  new logic; the revised 2023-24 file differs only in GRADES_SERVED_DESC
  (a dimension attribute), and 2004-2024 gold is byte-identical after the
  refresh. Three 2025 traits, all kept as published: (1) 19 Department of
  Juvenile Justice (891) Regional Youth Detention Center schools publish
  only ED = 100, so each yields one populated row (1.0) and 11 NULL rows
  in the uniform grid (the NULL-guarded checks skip them); (2) ED shares
  jump (state 0.68 vs 0.64; school median 0.83 vs 0.73; schools at 1.0
  from 349 to 781, 15% to 34% of schools with a published share), cause
  not stated; (3) as in 2023-24, no literal 0 and nothing above 100 in any
  demographic column. The source file has 26 district codes with School
  rows but no District row in 2025 (16 in 2023 and in 2024).
- **ED is free/reduced-price meal eligibility, not like-for-like.** The ED
  share equals GaDOE's free and reduced-price meal eligibility rate (the
  free_reduced_lunch topic) within 0.6 points at every school both publish
  in 2022-2025 (1,410-1,851 schools a year; GOSA's GA AWARDS help defines
  the ED percentage the same way: meal-eligible students over October FTE
  enrollment), and it inherits that rate's swings: state 0.56 (2021), 0.45
  (2022), 0.59 (2023), 0.64 (2024), 0.68 (2025); Cobb 0.39 / 0.19 / 0.42
  (2021-2023). Neither publisher documents a cause, so the limitations
  state the swings and no cause (the 2024-25 Community Eligibility
  Provision expansion is a plausible one, not confirmed).
- **Single-school charter district rows copied (D-9).** Of the codes
  without a District row, 24 in 2025 and 14 in 2023 and 2024 are
  single-school state charters (7-digit 782/783 codes; also 6 in 2018, 2
  in 2019 and 1 in 2011); the rest are 799 and 891. After the copy below,
  gold lacks a district row only for 799 and 891 (2023-2025) and charter
  7820210 (2011). Where a single-school charter does publish its
  District row it equals its School row on every demographic (2012 on; in
  2011 the School row's suppressed English-learner share sits under a
  published District share for 4 charters; re-checked on every run by
  ``single_school_charter_district_rows_equal_school_rows``), so
  ``_charter_district_rows.add_single_school_charter_district_rows`` copies
  the School rows to the district level from 2018 on (manifest
  ``derived``). 2011 and 799 / 891 are left as published. Copied here, on
  this topic's long rows, not in the shared module, so the manifest counts
  gold rows.
"""

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_NAME, SOURCE_TAGS, SOURCE_URL
from src.etl.education.gosa._charter_district_rows import (
    add_single_school_charter_district_rows,
    charter_district_quality_check,
)
from src.etl.education.gosa._enrollment_subgroup_programs_shared import (
    BRONZE_DIR,
    DEMOGRAPHIC_PCT_COLUMNS,
    WIDE_AYP_COLUMNS,
    WIDE_KEY_COLUMNS,
    build_combined_wide_dataframe,
)
from src.utils.demographics import (
    DEMOGRAPHIC_ALIASES,
    SENTINEL_UNMATCHED_DEMOGRAPHIC,
    normalize_demographic_column,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    export_to_parquet,
    harmonize_columns,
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

TOPIC = "enrollment_demographic_shares"
GOLD_DIR = Path("data/gold/education/enrollment_demographic_shares")

# Wide column -> the demographic label fed to normalize_demographic_column.
# Labels mirror the bronze column semantics, with one deliberate exception:
# the bronze ASIAN columns carry the label "Asian/Pacific Islander" — the
# §5b topic-local remap of GOSA's combined 6-bucket "Asian" (see module
# docstring). DEMOGRAPHIC_ALIASES then canonicalizes every label.
DEMOGRAPHIC_SOURCE_LABELS: dict[str, str] = {
    "pct_asian_pacific_islander": "Asian/Pacific Islander",
    "pct_black": "Black",
    "pct_hispanic": "Hispanic",
    "pct_native_american": "Native American",
    "pct_multiracial": "Multiracial",
    "pct_white": "White",
    "pct_migrant": "Migrant",
    "pct_economically_disadvantaged": "Economically Disadvantaged",
    "pct_students_with_disabilities": "Students With Disabilities",
    "pct_english_learners": "Limited English Proficient",
    "pct_male": "Male",
    "pct_female": "Female",
}

# Gold fact column order. detail_level is carried through dedup / geography
# nulling / export splitting, then dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "demographic",
    # Entity-level AYP categoricals, denormalized across the 12 demographic
    # rows per entity-year (2004-2010 only; NULL thereafter).
    "met_ayp",
    "improvement_status",
    "enrollment_ratio",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "demographic": pl.Utf8,
    "met_ayp": pl.Utf8,
    "improvement_status": pl.Utf8,
    "enrollment_ratio": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS: list[str] = ["enrollment_ratio"]

# Natural key on the long frame (pre-dedup, detail_level still present).
NATURAL_KEYS: list[str] = [
    "year",
    "detail_level",
    "district_code",
    "school_code",
    "demographic",
]


# =============================================================================
# Unpivot
# =============================================================================


def _unpivot_demographic_shares(
    wide: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Unpivot the 12 demographic-share columns into tidy long rows.

    Each wide row emits exactly 12 long rows (one per demographic); keys and
    the AYP categoricals ride along verbatim. The demographic value is
    derived from the source column identity: wide column -> §5b-aware label
    -> ``normalize_demographic_column`` -> canonical key, and the full
    two-hop mapping is recorded to the manifest (column names as the bronze
    side, per skill §4.3a's effective-slice rule for the alias hop).
    """
    long_df = wide.unpivot(
        on=DEMOGRAPHIC_PCT_COLUMNS,
        index=WIDE_KEY_COLUMNS + WIDE_AYP_COLUMNS,
        variable_name="_pct_column",
        value_name="enrollment_ratio",
    )

    # Hop 1: wide column -> demographic label (raises on drift via
    # replace_strict with no default — every wide column must be mapped).
    long_df = long_df.with_columns(
        pl.col("_pct_column")
        .replace_strict(DEMOGRAPHIC_SOURCE_LABELS)
        .alias("_demographic_label")
    )
    # Hop 2: label -> canonical key via the shared alias path (§5).
    long_df = long_df.with_columns(
        normalize_demographic_column("_demographic_label").alias("demographic")
    )

    # The label set is fixed at authoring time, so the sentinel firing means
    # DEMOGRAPHIC_ALIASES changed underneath us — fail loudly, never export.
    bad = long_df.filter(
        pl.col("demographic").is_null()
        | (pl.col("demographic") == SENTINEL_UNMATCHED_DEMOGRAPHIC)
    )
    if bad.height > 0:
        raise ValueError(
            f"{bad.height} unpivoted rows produced an unmatched/NULL "
            f"demographic: {bad['_demographic_label'].unique().to_list()}"
        )

    # Manifest: record both hops in one reviewable map — wide column ->
    # canonical key (mechanical) plus the effective DEMOGRAPHIC_ALIASES
    # slice (label -> canonical key) actually hit (§4.3a).
    alias_slice = {
        label: DEMOGRAPHIC_ALIASES[label.upper()]
        for label in DEMOGRAPHIC_SOURCE_LABELS.values()
    }
    column_to_key = {
        col: DEMOGRAPHIC_ALIASES[label.upper()]
        for col, label in DEMOGRAPHIC_SOURCE_LABELS.items()
    }
    manifest.record_categorical(
        column="demographic",
        map_dict={**column_to_key, **alias_slice},
        bronze_series=long_df["_pct_column"],
        gold_series=long_df["demographic"],
    )

    return long_df.drop("_pct_column", "_demographic_label")


# =============================================================================
# Pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for enrollment_demographic_shares."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Shared bronze layer: reads all 22 files, records read-loss / files /
    # bronze counts / the 2004 junk-row filter / the 2022 reclassification /
    # AYP recodings into THIS topic's manifest, and returns the wide frame.
    wide = build_combined_wide_dataframe(manifest)

    # 2. Project to the columns this topic owns (the program pairs belong to
    # the sibling topic) and unpivot to one row per demographic.
    wide = wide.select(WIDE_KEY_COLUMNS + WIDE_AYP_COLUMNS + DEMOGRAPHIC_PCT_COLUMNS)
    long_df = _unpivot_demographic_shares(wide, manifest)
    logger.info(
        "Unpivoted %s wide rows into %s long rows (x12 demographics)",
        f"{wide.height:,}",
        f"{long_df.height:,}",
    )

    # 3. Harmonize to the declared schema (defensive: types already match).
    long_df = harmonize_columns([long_df], STANDARD_COLUMNS, TARGET_TYPES)[0]

    # 3b. Single-school charters whose district row the source omits
    # (2018 on): copy the one school's rows to the district level (D-9; see
    # the module docstring). Before the collision guard so it sees them.
    long_df = add_single_school_charter_district_rows(long_df, manifest=manifest)

    # 4. Collision guard BEFORE dedup: the known bronze duplicates (2004:
    # 109 exact repeats; 2009: 4 groups) must agree on the share AND both
    # AYP categoricals — divergence means an era-routing/alias bug.
    assert_no_natural_key_collisions(
        long_df,
        natural_keys=NATURAL_KEYS,
        metric_cols=["enrollment_ratio", "met_ayp", "improvement_status"],
    )
    # Tie-break: duplicates are proven identical on every fact column, so
    # the winner is immaterial; prefer a populated share over a null twin
    # as the documented safety net.
    before_by_year = dict(long_df.group_by("year").len().iter_rows())
    long_df = deduplicate_by_detail_level(
        long_df,
        school_keys=["year", "district_code", "school_code", "demographic"],
        district_keys=["year", "district_code", "demographic"],
        state_keys=["year", "demographic"],
        sort_col="enrollment_ratio",
    )
    after_by_year = dict(long_df.group_by("year").len().iter_rows())
    for year in sorted(before_by_year):
        removed = before_by_year[year] - after_by_year.get(year, 0)
        if removed > 0:
            manifest.record_filtered(
                year,
                removed,
                "duplicate_long_rows_removed_by_dedup"
                "_bronze_repeats_verified_identical_on_all_fact_columns",
            )

    # 5. Geography nulling per the shared domain rules (state rows: both
    # keys NULL; district rows: school_code NULL). No §4b masks (docstring).
    long_df = null_aggregate_geography(
        long_df,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # Expected NULL-rate spikes: Era A's 3-of-12 missing demographics (25%
    # floor pre-2011), the 2011 LEP school suppression, and 2023-25 TFS.
    spike_result = check_null_rate_spikes(long_df, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning("NULL-rate spikes (documented causes): %s", spike_result.details)

    validate_output(long_df, required_non_null=["year", "detail_level", "demographic"])

    # 6. Manifest stats on the FINAL frame, then export + manifest.
    manifest.record_gold_from_dataframe(long_df)
    manifest.compute_metric_stats(long_df, METRIC_COLUMNS)
    export_to_parquet(long_df, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 7. Contract + README from the in-code column declaration.
    _emit_contract_and_readme(
        year_range=(int(long_df["year"].min()), int(long_df["year"].max()))
    )

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 8. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _emit_contract_and_readme(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract and README via ``write_data_dictionary``.

    Column declaration order MUST match STANDARD_COLUMNS minus
    ``detail_level`` — the contract properties and the validator's schema
    check follow it.
    """
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        # 2.0.0: met_ayp / improvement_status dropped from the row grain
        # (attribute flags, not identity axes) — a breaking grain change.
        version="2.0.0",
        description=(
            "Governor's Office of Education and Workforce Strategy (GOEWS, "
            "formerly GOSA) enrollment "
            "demographic shares. For every Georgia public school, school "
            "district, and the state as a whole, the share of enrollment in "
            "each of 12 demographic subgroups: six race/ethnicity buckets "
            "(Asian/Pacific Islander, Black, Hispanic, Native American, "
            "Multiracial, White), two sexes (male, female — published 2011 "
            "and 2018 onward), and four special populations (migrant — "
            "published 2011 onward, economically disadvantaged, students "
            "with disabilities, English learners). This topic is COMPUTED "
            "from the shared 'Enrollment by Subgroup Programs' files "
            "(FTE enrollment disaggregated by subgroup); the companion "
            "enrollment_program_participation topic exposes the program-"
            "participation side of the same files. enrollment_ratio is the "
            "share GOEWS publishes for each subgroup: the subgroup's FTE "
            "count over the entity's total FTE enrollment (October snapshot "
            "denominator). Coverage spans school years 2003-04 through "
            "2024-25. The 2004-2010 files also carry the NCLB-era Met AYP "
            "and Improvement Status indicators, denormalized across the 12 "
            "demographic rows per entity-year and NULL from 2011 on (AYP "
            "retired). Demographics whose column a source year does not "
            "publish (pre-2011 migrant/male/female; 2012-2017 male/female) "
            "are emitted with NULL enrollment_ratio so the 12-demographic "
            "grid is uniform across years."
        ),
        title="Enrollment Demographic Shares",
        summary=(
            "Each demographic subgroup's share of enrollment by Georgia "
            "school, district, and statewide, 2004-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending calendar year of the school year (2024 = the "
                    "2023-24 school year). Sourced from LONG_SCHOOL_YEAR for "
                    "2011+ (cross-checked against the filename); from the "
                    "bronze filename for 2004-2010."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "601",
                "description": (
                    "GOSA district code (FK to districts dimension): 3-digit "
                    "zero-padded for standard districts, 7-digit for charter "
                    "districts. NULL on state-level aggregate rows."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0103",
                "description": (
                    "4-digit zero-padded GOSA school code (composite FK to "
                    "schools dimension with district_code). NULL on district- "
                    "and state-level aggregate rows."
                ),
            },
            {
                "name": "demographic",
                "type": "string",
                "nullable": False,
                "example": "black",
                "description": (
                    "Canonical demographic code (FK to demographics "
                    "dimension). Exactly 12 values: asian_pacific_islander, "
                    "black, hispanic, native_american, multiracial, white, "
                    "migrant, economically_disadvantaged, "
                    "students_with_disabilities, english_learners, male, "
                    "female. The source's 'Asian' bucket is the pre-1997 "
                    "OMB combined Asian + Pacific Islander bucket (the "
                    "source publishes only 6 race buckets and never a "
                    "separate Pacific Islander column), so it maps to "
                    "asian_pacific_islander per data-cleaning-standards "
                    "section 5b. No 'all' row exists — GOEWS (formerly "
                    "GOSA) publishes no category-total share in this report."
                ),
                "short_description": (
                    "Which demographic subgroup the share is for; one of 12 "
                    "race, sex, and special-population codes (no 'all' row)."
                ),
            },
            {
                "name": "met_ayp",
                "type": "string",
                "exclude_from_grain": True,
                "example": "yes",
                "null_meaning": (
                    "NULL for 2011+ (AYP retired) and for 2004-2010 rows "
                    "whose bronze value was blank or N/A."
                ),
                "description": (
                    "NCLB-era Adequate Yearly Progress indicator (yes/no), "
                    "published 2004-2010 only. An entity-level value "
                    "repeated (denormalized) across the 12 demographic rows "
                    "of the same (year, district, school) tuple. Bronze "
                    "sentinels blank/N/A are NULL."
                ),
                "short_description": (
                    "NCLB-era Adequate Yearly Progress flag (yes/no); "
                    "populated 2004-2010 only, NULL afterward."
                ),
            },
            {
                "name": "improvement_status",
                "type": "string",
                "exclude_from_grain": True,
                "example": "adeq",
                "null_meaning": (
                    "NULL for 2011+ (AYP retired) and for 2004-2010 rows "
                    "whose bronze value was blank or '.'."
                ),
                "description": (
                    "NCLB-era school improvement-status code (adeq, "
                    "adeq_dnm, dist, ni, ni_ayp), published 2004-2010 only "
                    "and denormalized across the 12 demographic rows per "
                    "entity-year. Bronze sentinels '.' and blank are NULL."
                ),
                "short_description": (
                    "NCLB-era school improvement-status code; populated "
                    "2004-2010 only, NULL afterward."
                ),
            },
            {
                "name": "enrollment_ratio",
                "type": "float64",
                "unit": "ratio",
                "key_metric": True,
                "example": 0.25,
                "short_description": (
                    "This subgroup's share of the entity's total FTE "
                    "enrollment, on a 0-1 scale (may exceed 1.0 for ED/SWD "
                    "at some special schools)."
                ),
                "description": (
                    "Share of the entity's total FTE enrollment in this "
                    "demographic, on the 0-1 decimal scale (bronze 0-100 "
                    "divided by 100). From 2023 GOEWS (formerly GOSA) suppresses "
                    "rather than publishes zero shares — the 2023-25 files "
                    "contain no literal 0 in any demographic column (5,815 "
                    "zero cells in 2022 versus 0 in each of 2023, 2024 and "
                    "2025), and 91%% of the cells that were 0 in 2022 are "
                    "TFS-suppressed in 2023. A NULL in 2023-25 "
                    "therefore usually means 'at or near zero', not "
                    "'unknown', and zero-share counts or trends must not be "
                    "compared across the 2022/2023 boundary; a published 0 "
                    "is a real zero only in 2004-2022. NULL when the bronze "
                    "cell was suppressed (TFS — program-wide from 2023) or when the "
                    "source year does not publish the demographic's column "
                    "(pre-2011 migrant/male/female; 2012-2017 male/female; "
                    "2011 additionally suppresses English-learner shares on "
                    "~87%% of school rows; 2025 publishes only the "
                    "economically_disadvantaged share, 1.0, for 19 Department "
                    "of Juvenile Justice (district 891) Regional Youth "
                    "Detention Center schools, so their other 11 demographics "
                    "are NULL as not published). Declared unit: ratio rather than "
                    "proportion per section 4a: GOSA's published shares for "
                    "economically_disadvantaged and "
                    "students_with_disabilities legitimately exceed 1.0 at "
                    "alternative/behavioral/early-childhood/state-special "
                    "schools in 2004-2010 where the served count exceeds "
                    "the October FTE snapshot denominator (verified maxima: "
                    "1.32 ED at 2008 Mountain Creek Academy, 1.17 SWD at "
                    "2004 Butler Early Childhood Center); all other "
                    "demographics stay within [0, 1.02] (rounding "
                    "artifacts). Values are preserved per section 4b "
                    "(extreme-but-conceivable, not impossible). The "
                    "economically_disadvantaged share is not like-for-like "
                    "across years (a 2022 dip and a 2024-2025 rise): see "
                    "the limitations before comparing it across years or "
                    "districts."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        # Override the auto-derived examples: the derived third query would
        # pair met_ayp with the latest year, but met_ayp is NULL from 2011
        # on, so that query would mislead with zero rows. Scope the AYP
        # example to an AYP-era year instead.
        example_queries=[
            {
                "description": "Latest year (2025), schools detail",
                "query": (
                    "SELECT * FROM enrollment_demographic_shares "
                    "WHERE year = 2025 LIMIT 100"
                ),
            },
            {
                "description": "Economically disadvantaged share in 2025",
                "query": (
                    "SELECT * FROM enrollment_demographic_shares "
                    "WHERE demographic = 'economically_disadvantaged' "
                    "AND year = 2025 LIMIT 100"
                ),
            },
            {
                "description": (
                    "AYP-era slice: met_ayp = 'yes' in 2010 (met_ayp / "
                    "improvement_status are only populated 2004-2010)"
                ),
                "query": (
                    "SELECT * FROM enrollment_demographic_shares "
                    "WHERE met_ayp = 'yes' AND year = 2010 LIMIT 100"
                ),
            },
        ],
        quality_checks=[
            {
                "name": "race_shares_sum_to_one",
                "description": (
                    "The six race buckets partition enrollment: where all six shares "
                    "are published and not all zero, they sum to 1 within a loose 0.10 "
                    "tolerance (integer-rounded source percentages; observed range "
                    "0.93-1.02 over 46,733 entity-years, 0 violations). A dropped or "
                    "duplicated bucket, or a partially unscaled era, moves the sum by "
                    "0.2-0.5 and fails."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, school_code, "
                    "SUM(enrollment_ratio) AS s, COUNT(enrollment_ratio) AS n "
                    "FROM {object} WHERE demographic IN ('asian_pacific_islander', "
                    "'black', 'hispanic', 'multiracial', 'native_american', 'white') "
                    "GROUP BY year, district_code, school_code) "
                    "WHERE n = 6 AND s > 0 AND ABS(s - 1.0) > 0.10"
                ),
                "mustBe": 0,
            },
            {
                "name": "ayp_constant_within_entity_year",
                "description": (
                    "met_ayp and improvement_status describe the entity-year, not the "
                    "row (the 2.0.0 grain decision that removed them from the natural "
                    "key), so all 12 demographic rows of an entity-year carry one "
                    "value each (0 varying entity-years today)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year, district_code, school_code "
                    "FROM {object} GROUP BY year, district_code, school_code "
                    "HAVING COUNT(DISTINCT met_ayp) > 1 "
                    "OR COUNT(DISTINCT improvement_status) > 1) AS bad"
                ),
                "mustBe": 0,
            },
            {
                "name": "enrollment_ratio_sane_upper_bound",
                "description": (
                    "enrollment_ratio is unit: ratio, so the derived range "
                    "check only enforces >= 0 — an unscaled 0-100 "
                    "regression would slip through. The legitimate above-"
                    "1.0 ratios (ED/SWD at alternative/early-childhood/"
                    "state-special schools, 2004-2010) top out at a "
                    "verified 1.32, so any value above 1.5 means an "
                    "unscaled value, not a real share."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE enrollment_ratio IS NOT NULL "
                    "AND enrollment_ratio > 1.5"
                ),
                "mustBe": 0,
            },
            {
                "name": "ayp_columns_null_post_2010",
                "description": (
                    "Structural fact: the NCLB AYP program ended after the "
                    "2009-10 school year and the 2011+ bronze publishes no "
                    "Met AYP / Improvement Status columns, so both "
                    "categoricals must be NULL on every row from 2011 on."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2011 AND "
                    "(met_ayp IS NOT NULL OR improvement_status IS NOT NULL)"
                ),
                "mustBe": 0,
            },
            {
                "name": "era_gap_demographics_null",
                "description": (
                    "Structural fact: the pre-2011 bronze publishes no "
                    "migrant/male/female columns and the 2012-2017 bronze "
                    "publishes no male/female columns, so those demographic "
                    "rows must carry NULL enrollment_ratio in those years "
                    "(the grid rows exist; the metric cannot)."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE enrollment_ratio IS NOT NULL AND ("
                    "(year <= 2010 AND demographic IN "
                    "('migrant', 'male', 'female')) OR "
                    "(year BETWEEN 2012 AND 2017 AND demographic IN "
                    "('male', 'female')))"
                ),
                "mustBe": 0,
            },
            {
                "name": "twelve_demographic_rows_per_entity",
                "description": (
                    "Structural fact: the unpivot emits all 12 demographic "
                    "rows for every (year, district_code, school_code) "
                    "entity (era-gap demographics as NULL-metric rows), so "
                    "every entity-year group must contain exactly 12 rows. "
                    "GROUP BY treats NULL geography keys as equal, which "
                    "matches the entity identity across detail levels."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM ("
                    "SELECT year, district_code, school_code "
                    "FROM {object} "
                    "GROUP BY year, district_code, school_code "
                    "HAVING COUNT(*) <> 12) AS bad_entities"
                ),
                "mustBe": 0,
            },
            {
                "name": "no_published_zero_shares_2023_2025",
                "description": (
                    "Structural fact behind the enrollment_ratio description: "
                    "from 2023 the publisher suppresses zero shares (TFS or "
                    "blank) instead of printing 0, and the 2023-2025 files "
                    "contain no literal 0 in any demographic column, so no "
                    "row in those years may carry enrollment_ratio = 0. "
                    "Pinned to the verified years: a later file that prints "
                    "zeros again should be checked and this range extended "
                    "or not."
                ),
                "dimension": "consistency",
                "query": (
                    "SELECT COUNT(*) FROM {object} "
                    "WHERE year BETWEEN 2023 AND 2025 "
                    "AND enrollment_ratio = 0"
                ),
                "mustBe": 0,
            },
            {
                "name": "male_female_shares_sum_to_one",
                "description": (
                    "Where bronze publishes both sex shares (2011 and "
                    "2018+), male + female must sum to 1 within the "
                    "1pp-per-bucket integer rounding (verified: 0 of "
                    "22,461 non-NULL pairs deviate beyond 0.03). "
                    "NULL-guarded — TFS-suppressed and era-gap cells are "
                    "skipped. The race partition is pinned separately by "
                    "race_shares_sum_to_one at a looser 0.10 tolerance "
                    "(six integer-rounded buckets)."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM ("
                    "SELECT year, district_code, school_code, "
                    "MAX(CASE WHEN demographic = 'male' THEN "
                    "enrollment_ratio END) AS m, "
                    "MAX(CASE WHEN demographic = 'female' THEN "
                    "enrollment_ratio END) AS f "
                    "FROM {object} "
                    "GROUP BY year, district_code, school_code"
                    ") WHERE m IS NOT NULL AND f IS NOT NULL "
                    "AND ABS(m + f - 1.0) > 0.03"
                ),
                "mustBe": 0,
            },
            charter_district_quality_check(
                keys=["demographic"],
                metrics=["met_ayp", "improvement_status", "enrollment_ratio"],
                float_metrics=["enrollment_ratio"],
                years_sql="year >= 2012",
                description=(
                    "A single-school state charter (7-digit district code "
                    "starting 782 or 783 whose rows carry one school code "
                    "that year) has a district row for every school row, "
                    "on the same demographic, with the same "
                    "enrollment_ratio (to 1e-9 times the larger of 1 and "
                    "the value), met_ayp and improvement_status, and no "
                    "other district row; checked in every year 2012-2025 "
                    "(in 2011 the school's English-learner share is "
                    "suppressed under a published district share for 4 "
                    "charters). It covers the district rows the source "
                    "publishes (the evidence that copying is exact) and "
                    "the ones copied from the school row where the source "
                    "omits them (2018 on)."
                ),
            ),
        ],
        limitations_extra=(
            "Some district codes have school rows but no district row in "
            "the source file. For a single-school state charter (7-digit "
            "district code) the district row is then a copy of its one "
            "school row, from 2018 on (6 charters in 2018, 2 in 2019, 14 "
            "in 2023 and 2024, 24 in 2025); where the source publishes "
            "such a charter's district row it equals the school row, "
            "except that in 2011 the school's English-learner share is "
            "often suppressed. Still missing: charter 7820210 in 2011 and, "
            "in 2023-2025, districts 799 (state schools) and 891 "
            "(Department of Juvenile Justice), which have several schools, "
            "so a district-level query returns nothing for them in those "
            "years. The 2009 and 2010 files publish no state row, so those "
            "years have no state-level shares (none is computed). "
            "economically_disadvantaged is not a like-for-like group across "
            "years. Its share matches the Georgia Department of Education's "
            "free and reduced-price meal eligibility rate (the "
            "free_reduced_lunch topic) within 0.6 percentage points at every "
            "school both publish in 2022-2025, and it moves with that rate: "
            "statewide it is 0.59 in 2020, 0.56 in 2021, 0.45 in 2022, 0.59 "
            "in 2023, 0.64 in 2024 and 0.68 in 2025, and Cobb County falls "
            "from 0.39 in 2021 to 0.19 in 2022 before returning to 0.42 in "
            "2023. In 2025 the school median is 0.83 (0.73 in 2024) and 781 "
            "schools publish exactly 1.0, 34% of schools with a published "
            "share (349, or 15%, in 2024). GOEWS does not document these "
            "shifts; check the group's share before comparing it across "
            "years or districts."
        ),
        tags=SOURCE_TAGS,
        search_aliases={
            "en": [
                "student demographics",
                "race and ethnicity",
                "school diversity",
                "student body makeup",
                "percent hispanic",
                "english learner share",
                "disability share",
                "poverty share",
                "poor students",
            ],
            "es": [
                "composición estudiantil",
                "diversidad escolar",
                "raza y etnia",
                "porcentaje de hispanos",
                "estudiantes pobres",
                "pobreza estudiantil",
                "aprendices de inglés",
                "estudiantes con discapacidades",
                "matrícula por raza",
            ],
        },
    )


if __name__ == "__main__":
    main()
