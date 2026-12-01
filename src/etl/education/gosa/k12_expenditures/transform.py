"""Transform k12_expenditures to gold.

One of TWO sibling topics that split the retired `revenues_and_expenditures`
topic (education §2a restructure, 2026-07). The GOSA K-12 Revenues and
Expenditures report packs two measure families into one file — money coming
in by funding source and money going out by spending function — which
violates the one-measure-family-per-fact-table rule (§2a): the key-metric
choice between "total revenue" and "total expenditure" is arbitrary, and
the old `rev_exp_category` column existed only to tell the two families
apart. The split:

    * `k12_expenditures` (THIS topic) — the "K-12 Expenditures" rows:
      `expenditure_function` (11 values) x `expenditure_amount` /
      `expenditure_per_pupil`. Schools + districts + states.
    * `k12_revenues` — the "K-12 Revenues" rows: `revenue_source`
      (6 values) x `revenue_amount` / `revenue_per_pupil`. Districts +
      states only (the source never publishes school-level revenues).

Both read the SAME shared bronze source via
`src/etl/education/gosa/_revenues_expenditures_shared.py`
(`data/bronze/education/gosa/revenues_and_expenditures/` — the bronze dir
keeps the retired topic's name, like the `enrollment_by_subgroup_programs`
shared-bronze precedent). The shared module owns bronze reading, era
detection, year cross-checks, the bucket filter, detail-level derivation
(incl. the Era 1 DOE OTHER split), ID formatting, the Era 3
verify-then-drop of FTE_COUNT, the collision guard, dedup, and geography
nulling; this transform owns the contract.

Design decisions (carried over from the retired transform where they apply
to the expenditure family, plus split-specific ones):

- **Column naming avoids FESR collisions.** No column is named
  `total_expenditures` — that name belongs to the FESR-methodology series
  (`per_pupil_expenditure` topic), whose included-cost totals intentionally
  differ from this topic's full function-level ledger. The two contracts
  cross-reference each other with the methodology distinction.
- **Era 1 DOE OTHER split (2023-2024).** Expenditure DOE OTHER rows with a
  real INSTN_NUMBER (9,526/year: GNETS programs, alternative schools,
  Pre-K centers, central offices) -> school detail (the same entities
  appeared under school in Era 2-4 via the ALL-marker heuristic in the
  years that publish them — 2011-2012, 2017, 2019-2022; the 2013-2016 and
  2018 files publish ~2,260 traditional schools only, so school-level
  totals cover just 74-80% of the state total in those five years); the
  176/year rows with INSTN_NUMBER='ALL' (16 RESA-style rollups x 11
  functions) -> district detail. Both recorded as manifest
  reclassification events. The 2025 file (2024-25) has no DOE OTHER
  level: it labels the same specialty programs and centers `School`
  directly (856 of the 866 2024 DOE OTHER entities with a real
  institution number), so they land at school detail as before; the
  split finds no rows and records nothing.
- **Structural completeness (verified on all 15 files).** Every year has
  exactly 11 state rows covering all 11 expenditure functions, and every
  district-detail entity carries exactly 11 rows covering all 11 functions
  (the retired topic's 17-pair checks restricted to the expenditure
  family). Every school-detail entity also carries exactly 11 rows
  covering all 11 functions, in every year (verified on gold: 43,834
  school entity-years, none partial). Corrected 2026-10-24: an earlier
  version of this docstring said some school entities publish partial
  function sets; no year of the expenditure family does. All three are
  pinned by quality checks.
- **The 2025 file (2024-25) publishes fewer district entities: 203**
  (180 standard districts + 23 charters), **not 2024's 248** (180 + 52
  charters + 16 RESAs). It has
  no RESA rows at district detail (the 16 RESA rollups, codes 850-888,
  are published 2011-2024 only; in 2025 RESA codes appear only on 374
  school rows: 34 entities x 11 functions, i.e. 16 RESA central offices,
  6 auxiliary facilities and 12 GNETS or academy programs), and only 23
  of its 52 single-school charters (7-character codes) have district
  rows. 29 of 2024's 52 charters have no 2025 district row: 26 still
  appear at school detail, 3 are absent from the file (7820121, 7820212,
  7830310). Three charters are new in 2025, at school detail only
  (7820620, 7830648, 7830649). 2025 rows: 203 x 11 = 2,233 district,
  3,245 x 11 = 35,695 school, 11 state = 37,939. School-level sums exceed
  district sums in 2025 (by 0.1-52% per function, 1.7% overall) because
  those 29 charters and the 34 RESA-coded entities have school rows but
  no district row. Faithful to bronze: no district rows are synthesized
  from school rows. (Earlier gaps of the same kind: Talbot County, 730,
  is absent from the 2018 file entirely; charters 7820618 in 2018 and
  7830620 / 7830621 in 2019 have school rows but no district row.)
- **State rows vs district sums (verified on gold).** 2011-2013: the
  state row equals the sum of ALL district rows within each function (to
  the cent in 2011 and 2013; within $0.47 in 2012). 2014-2025: it equals
  the sum of the standard districts only (to the cent), excluding the
  charter and RESA district rows, so a sum over all district rows
  overstates the state total (e.g. 2014 renovation_and_capital_projects
  ~5.3x, all of it charter capital spending; 2025 debt_services 1.34x,
  school_food_services 1.08x). Pinned by
  `state_equals_district_sum_by_era`.
- **No suppression; `expenditure_amount` never NULL.** Neither monetary
  column carries markers in any year (verified: zero cast-induced NULLs).
  `suppressed_to_null=False`; `expenditure_amount_never_null` pins it.
- **`expenditure_per_pupil` NULLs are confined to 2012-2014** (475 rows:
  13 in 2012 where FTE_COUNT == 0, 286 in 2013 and 176 in 2014 where
  FTE_COUNT is NULL). Legitimate missing denominators, not suppression;
  pinned by a quality check. The 2025 file has no NULLs. (The retired
  topic's 667-row total also included 192 revenue rows, now in the
  sibling topic.)
- **The per-FTE metric is not always a true per-pupil amount.** Verified
  artifacts where `expenditure_per_pupil == expenditure_amount` verbatim:
  the ENTIRE school detail level of the 2024 file (all 35,398 expenditure
  school rows — traditional schools included, so 2024 school-level per-FTE
  values carry no per-pupil information at all), all 9,526 DOE OTHER
  school rows of the 2023 file plus 151 other nonzero 2023 school rows,
  and the 2012 rows with a missing FTE_COUNT. In the 2025 file the
  artifact is back to a minority of school rows: 3,375 of the 18,228
  nonzero school rows (890 entities: 825 non-traditional entities whose
  bronze grade span is `N/A`, mostly the former DOE OTHER programs,
  central offices and facilities, plus 65 entities with a grade span,
  e.g. Cass High School, Lovejoy Middle School); the other 14,853 nonzero
  school rows carry true per-FTE values. On district and state rows the
  artifact is exactly the 16 RESA rollup rows (codes 850-888): every
  nonzero RESA row is verbatim in 2011-2012 and 2015-2024 (in 2013-2014
  those rows are the NULLs; there are none in 2025); standard districts,
  charters and the state rows carry true per-FTE values in every year
  (pinned by `per_pupil_verbatim_aggregate_rows_only_resa`). Preserved
  as published; the contract points to `per_pupil_expenditure` (FESR) as
  the reliable school-level PPE series.
- **Negative dollars are real; no §4b masks.** Signed dollars have no
  bounded scale — bronze publishes genuine negative budget adjustments in
  both metrics in every year. `unit: currency` derives no range check.
- **The Era 2-4 `School food Services` typo** (lowercase `food`, present
  in every year) maps to `school_food_services`.
- **No demographic column** — the source has no demographic breakout;
  every row is a monetary aggregate at its geography level.

Dedup tie-break: the shared module's collision guard + defensive dedup
(`sort_col=expenditure_amount`) — each bronze file is one school year and
the per-file grain is unique, so dedup removes nothing (a safety net only).
"""

from __future__ import annotations

import logging
from pathlib import Path

from src.etl.education.gosa import SOURCE_TAGS
from src.etl.education.gosa._revenues_expenditures_shared import (
    BRONZE_DIR,
    BUCKETS,
    SOURCE_NAME,
    SOURCE_URL,
    build_bucket_frame,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, export_to_parquet, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

TOPIC = "k12_expenditures"
GOLD_DIR = Path("data/gold/education/k12_expenditures")
SPEC = BUCKETS["expenditures"]

STANDARD_COLUMNS = SPEC.standard_columns
METRIC_COLUMNS = SPEC.metric_columns


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for this topic."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read all 15 bronze CSVs through the shared builder (read-loss,
    # per-file metadata, bronze counts, the revenue-family filter, era
    # transforms incl. the DOE OTHER split, collision guard, dedup, and
    # geography nulling all happen there, recorded on this manifest).
    combined = build_bucket_frame(manifest, "expenditures")
    logger.info("Expenditure rows after bucket build: %d", combined.height)

    # 2. Pre-export sanity. The only expected NULLs are the 475
    # expenditure_per_pupil rows in 2012-2014 (missing/zero Era 3 FTE
    # denominators), far below the spike threshold.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status == "warning":
        logger.warning("NULL-rate spikes: %s", spikes.details)
    validate_output(
        combined,
        required_non_null=["year", "detail_level", "expenditure_function"],
    )

    # 3. Manifest stats on the FINAL DataFrame, then export.
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(combined, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 4. Contract from the in-code column declaration.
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

    # 5. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _quality_checks() -> list[dict]:
    """Cross-column / structural invariants (§15b), verified against bronze.

    `currency` derives no range check, and negative values are legitimate,
    so no range check is authored either.
    """
    return [
        {
            "name": "state_rows_complete_every_year",
            "description": (
                "Every year publishes exactly 11 state rows — one per "
                "expenditure_function value, covering all 11 functions "
                "(verified across all 15 bronze files). State rows "
                "self-scope via NULL geography keys."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year FROM {object} "
                "WHERE district_code IS NULL AND school_code IS NULL "
                "GROUP BY year HAVING COUNT(*) <> 11 OR "
                "COUNT(DISTINCT expenditure_function) <> 11"
                ") AS bad_years"
            ),
            "mustBe": 0,
        },
        {
            "name": "district_entities_carry_all_11_functions",
            "description": (
                "Every district-detail entity (districts, RESA rollups "
                "through 2024, charters) carries exactly 11 rows covering "
                "all 11 expenditure_function values in every year it "
                "appears (verified across all 15 bronze files; the retired "
                "combined topic's 17-pair check restricted to the "
                "expenditure family). The check scopes to district rows "
                "via geography NULL-ness; school entities have their own "
                "check."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, district_code "
                "FROM {object} WHERE district_code IS NOT NULL AND "
                "school_code IS NULL GROUP BY year, district_code "
                "HAVING COUNT(*) <> 11 OR "
                "COUNT(DISTINCT expenditure_function) <> 11"
                ") AS bad_entities"
            ),
            "mustBe": 0,
        },
        {
            "name": "school_entities_carry_all_11_functions",
            "description": (
                "Every school-detail entity carries exactly 11 rows "
                "covering all 11 expenditure_function values in every year "
                "it appears (verified on all 15 bronze files: 43,834 "
                "school entity-years, none partial; this corrects earlier "
                "prose that said some school entities publish partial "
                "function sets). The served expenditure_function prose "
                "relies on it: summing the 11 functions gives a school's "
                "total expenditure. Scoped to school rows via a non-NULL "
                "school_code."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, district_code, "
                "school_code FROM {object} WHERE school_code IS NOT NULL "
                "GROUP BY year, district_code, school_code "
                "HAVING COUNT(*) <> 11 OR "
                "COUNT(DISTINCT expenditure_function) <> 11"
                ") AS bad_entities"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_equals_district_sum_by_era",
            "description": (
                "Within each year and expenditure_function, the state row "
                "equals the sum of ALL district rows in 2011-2013 (within "
                "$0.50: to the cent in 2011 and 2013, at most $0.47 off in "
                "2012) and the sum of the standard districts only in "
                "2014-2025 (within $0.01), excluding the charter "
                "(7-character codes) and RESA (codes 850-888) district "
                "rows (verified on gold). The served limitations rely on "
                "it; a violation means a revised file changed how the "
                "state total is built. One scan with conditional "
                "aggregation; state and district rows self-scope via "
                "geography NULL-ness."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, expenditure_function, "
                "MAX(CASE WHEN district_code IS NULL "
                "THEN expenditure_amount END) AS state_amount, "
                "SUM(CASE WHEN district_code IS NOT NULL "
                "THEN expenditure_amount END) AS all_district_sum, "
                "SUM(CASE WHEN district_code IS NOT NULL AND "
                "LENGTH(district_code) = 3 AND district_code NOT BETWEEN "
                "'850' AND '888' THEN expenditure_amount END) "
                "AS standard_district_sum "
                "FROM {object} WHERE school_code IS NULL "
                "GROUP BY year, expenditure_function) AS t "
                "WHERE state_amount IS NOT NULL AND ("
                "(year <= 2013 AND ABS(state_amount - "
                "COALESCE(all_district_sum, 0)) > 0.5) OR "
                "(year >= 2014 AND ABS(state_amount - "
                "COALESCE(standard_district_sum, 0)) > 0.01))"
            ),
            "mustBe": 0,
        },
        {
            "name": "per_pupil_verbatim_aggregate_rows_only_resa",
            "description": (
                "On district and state rows, the report artifact "
                "expenditure_per_pupil = expenditure_amount (on a nonzero "
                "amount) occurs only on the RESA service-agency rows "
                "(district codes 850-888; every nonzero RESA row in "
                "2011-2012 and 2015-2024, NULL in 2013-2014, no RESA rows "
                "in 2025). Standard districts, charters and the state rows "
                "carry true per-FTE values in every year (verified on "
                "gold). The served expenditure_per_pupil prose relies on "
                "it. School rows are out of scope: the artifact covers "
                "many school rows (all of 2024's)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NULL "
                "AND expenditure_amount <> 0 AND expenditure_per_pupil = "
                "expenditure_amount AND NOT (district_code IS NOT NULL "
                "AND LENGTH(district_code) = 3 AND district_code BETWEEN "
                "'850' AND '888')"
            ),
            "mustBe": 0,
        },
        {
            "name": "expenditure_amount_never_null",
            "description": (
                "The source publishes no suppression and no missing dollar "
                "amounts: the total-dollars column is populated on every "
                "row of all 15 bronze files (verified). A NULL means a "
                "parsing regression or a new suppression regime — either "
                "must be analyzed, not silently passed."
            ),
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object} WHERE expenditure_amount IS NULL",
            "mustBe": 0,
        },
        {
            "name": "expenditure_per_pupil_null_only_in_2012_2014",
            "description": (
                "expenditure_per_pupil NULLs are confined to 2012-2014 — "
                "the only years whose bronze carried an FTE_COUNT column "
                "(475 rows with a missing/zero FTE denominator: 13 in 2012, "
                "286 in 2013, 176 in 2014). Every other year, 2025 "
                "included, is fully populated (verified). A NULL elsewhere "
                "means a parsing "
                "regression or a source change."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE expenditure_per_pupil "
                "IS NULL AND year NOT IN (2012, 2013, 2014)"
            ),
            "mustBe": 0,
        },
    ]


def _emit_contract(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract. Column order == STANDARD_COLUMNS minus
    detail_level."""
    write_data_dictionary(
        version="1.0.0",
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "K-12 expenditures for every Georgia public school, school "
            "district, and the state as a whole, by spending function, "
            "published by the Governor's Office of Education and Workforce "
            "Strategy (GOEWS, formerly GOSA). Each row reports the total "
            "dollar amount and the "
            "per-FTE (full-time-equivalent student) dollar amount for one "
            "of 11 expenditure functions — instruction, pupil services, "
            "instructional support, school administration, general "
            "administration, maintenance and operations, transportation, "
            "media, school food services, debt services, and renovation "
            "and capital projects — covering school years 2010-11 through "
            "2024-25. This is the full function-level spending ledger: all "
            "expenditures, broken out by function. The revenue side of the "
            "same report lives in the sibling topic `k12_revenues` "
            "(K-12 revenues by funding source, district/state detail); the "
            "two topics split the retired combined "
            "`revenues_and_expenditures` topic (one measure family per "
            "fact table) and share one bronze source, so they join cleanly "
            "on year and district_code. Distinct from the "
            "`per_pupil_expenditure` topic (FESR methodology), which is an "
            "included-cost per-pupil spending series whose totals "
            "intentionally differ from this full ledger."
        ),
        title="K-12 Expenditures by Spending Function",
        summary=(
            "K-12 dollars spent by Georgia public schools and districts, "
            "broken out by spending function (instruction, transportation, "
            "administration, ...), 2011-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending (spring) calendar year of the school year (e.g. "
                    "2024 for 2023-24), parsed from the source's SCHOOL_YEAR "
                    "/ LONG_SCHOOL_YEAR column and cross-checked against the "
                    "filename year."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "644",
                "description": (
                    "GOSA district code (FK to districts dimension): 3-digit "
                    "zero-padded county/city codes or 7-digit compound codes "
                    "for commission / state charter schools. Codes 850-888 "
                    "are RESA service agencies (typed 'resa' in the "
                    "dimension): their district-level rollup rows are "
                    "published 2011-2024 only (none in 2025); RESA codes "
                    "also appear on school-detail rows for GNETS and other "
                    "programs (2012, 2017, 2019-2025; in 2025 only there). "
                    "NULL on state-level rows — the bronze sentinel 'ALL' "
                    "is mapped to NULL."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0189",
                "description": (
                    "4-digit zero-padded GOSA school code (composite FK to "
                    "schools dimension with district_code). NULL on district- "
                    "and state-level rows (bronze sentinel 'ALL' mapped to "
                    "NULL). The 2012 file publishes a minority of codes as "
                    "3-digit; they are zero-padded to match the other years. "
                    "2023-2024 'DOE OTHER' rows (GNETS programs, alternative "
                    "schools, Pre-K centers, central offices) carry real "
                    "institution numbers and appear under the school detail "
                    "level, matching where the pre-2023 files placed the "
                    "same entities in the years that publish them "
                    "(2011-2012, 2017, 2019-2022; the 2013-2016 and 2018 "
                    "files publish traditional schools only). The 2025 file "
                    "has no DOE OTHER level and labels the same entities "
                    "School directly."
                ),
            },
            {
                "name": "expenditure_function",
                "type": "string",
                "nullable": False,
                "label": "Expenditure Function",
                "example": "instruction",
                "validValues": sorted(set(SPEC.category_map.values())),
                "short_description": (
                    "Spending function of the expenditure: instruction, "
                    "pupil_services, transportation, school_administration, "
                    "and 7 more."
                ),
                "description": (
                    "Spending function of the expenditure (11 values): "
                    "instruction, pupil_services, instructional_support, "
                    "school_administration, general_administration, "
                    "maintenance_and_operations, transportation, media, "
                    "school_food_services, debt_services, and "
                    "renovation_and_capital_projects. Every school, "
                    "district and state row set carries all 11 functions "
                    "in every year it appears (enforced by quality checks), "
                    "so summing expenditure_amount over the 11 functions "
                    "gives the entity's total expenditure. The bronze "
                    "spelling 'School food "
                    "Services' (lowercase food) is an upstream-report typo "
                    "normalized to school_food_services."
                ),
            },
            {
                "name": "expenditure_amount",
                "type": "float64",
                "unit": "currency",
                "key_metric": True,
                "example": 3960000.00,
                "short_description": (
                    "Total dollars spent on this function at the row's "
                    "level; negatives are real budget adjustments."
                ),
                "description": (
                    "Total dollar amount spent on this expenditure function "
                    "at the row's detail level. Never NULL (enforced by a "
                    "quality check — the source publishes no suppression). "
                    "Negative values are legitimate budget adjustments / "
                    "corrections and are preserved; no range check applies. "
                    "This is the full-ledger figure; it is NOT comparable "
                    "to the FESR-methodology totals in the "
                    "per_pupil_expenditure topic, which count only included "
                    "costs."
                ),
            },
            {
                "name": "expenditure_per_pupil",
                "type": "float64",
                "unit": "currency",
                "example": 6696.37,
                "null_meaning": (
                    "NULL = the entity has no FTE denominator (district "
                    "central offices, zero-FTE programs) in the 2012-2014 "
                    "source files — the only years whose bronze carried an "
                    "FTE_COUNT column (475 rows), NOT suppression."
                ),
                "description": (
                    "Per-FTE (full-time-equivalent student) dollar amount "
                    "spent on this function. Can be negative (budget "
                    "adjustments). NULL only in 2012-2014 where the bronze "
                    "FTE denominator was missing or zero (475 rows; "
                    "enforced by a quality check). Caution — not always a "
                    "true per-pupil amount: in the 2024 file the source "
                    "publishes expenditure_per_pupil equal to "
                    "expenditure_amount verbatim on EVERY school-detail row "
                    "(all 35,398 rows, traditional schools included), so "
                    "2024 school-level values carry no per-pupil "
                    "information at all; in 2023 the same artifact covers "
                    "all 9,526 DOE OTHER school rows plus 151 other "
                    "nonzero school rows; in 2012 it covers the rows with "
                    "a missing FTE_COUNT; in 2025 it covers 3,375 of the "
                    "18,228 nonzero school rows (890 entities: 825 "
                    "non-traditional entities such as the former DOE OTHER "
                    "programs, central offices and facilities, plus 65 "
                    "schools with a grade span, e.g. Cass High School), "
                    "while the other 14,853 nonzero 2025 school rows carry "
                    "true per-FTE values; and in the other years that "
                    "publish non-traditional entities it covers about "
                    "3,000 school rows a year, 90-95% of them on the "
                    "non-traditional entities (school codes 6xxx-8xxx: "
                    "central offices, facilities, programs), which carry "
                    "it on nearly every nonzero row. On district and state "
                    "rows the artifact is "
                    "confined to the 16 RESA rollup district rows (codes "
                    "850-888; every nonzero RESA row in 2011-2012 and "
                    "2015-2024, NULL in 2013-2014, no RESA rows in 2025): "
                    "standard-district, charter and state rows carry true "
                    "per-FTE values in every year (enforced by a quality "
                    "check). For a reliable "
                    "school-level per-pupil spending series, use the "
                    "per_pupil_expenditure topic (FESR methodology) "
                    "instead; here, verify expenditure_per_pupil <> "
                    "expenditure_amount (or sanity-check the magnitude) "
                    "before treating a school-level value as per-pupil "
                    "spending."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        # No suppression anywhere in this source: zero non-numeric markers
        # in either monetary column across all 15 files (verified).
        suppressed_to_null=False,
        limitations=(
            "State rows have NULL district_code and school_code; district "
            "rows have NULL school_code. The school detail level includes "
            "non-traditional entities (central offices, GNETS programs, "
            "Pre-K centers, maintenance/transportation facilities — school "
            "codes 6xxx-8xxx) only in 2011-2012, 2017 and 2019-2025 (~650 "
            "central-office/facility and ~200 program entities per year); "
            "the 2013-2016 and 2018 files publish traditional schools only "
            "(~2,260 entities), so school-level totals in those five years "
            "cover roughly 74-80% of the state total, do not sum to district "
            "totals, and are not comparable with the other years (state "
            "rows are complete in every year; district rows cover every "
            "entity with school rows except Talbot County (730), which is "
            "absent from the 2018 file entirely, so the 2018 state row "
            "excludes it too, three charters with school rows but no "
            "district row in 2018-2019 (7820618 in 2018; 7830620 and "
            "7830621 in 2019), and the 2025 coverage change below). "
            "District detail includes the 16 RESA service-agency rollups "
            "(district codes 850-888) in 2011-2024 only (the 2025 file has "
            "none) — exclude the non-traditional school entities and the "
            "RESA rows when analyzing traditional schools/districts only. "
            "The 2025 file (2024-25) publishes fewer district rows: 203 "
            "district entities (180 standard districts + 23 single-school "
            "charters; 2024: 180 + 52 charters + 16 RESAs). 29 charters in "
            "the 2025 file (26 carried over from 2024, 3 new) and 34 "
            "RESA-coded entities (16 RESA central offices, 6 auxiliary "
            "facilities, 12 GNETS or academy programs) have school rows but "
            "no district row, and 3 of 2024's charters are absent from the "
            "file, so a "
            "charter's district-level series may end in 2024 and 2025 "
            "school-level sums exceed district sums (by 0.1-52% per "
            "function, 1.7% overall); no district rows are synthesized. "
            "expenditure_per_pupil is "
            "not a true per-pupil amount everywhere: the 2024 file "
            "publishes it equal to expenditure_amount on every "
            "school-detail row (traditional schools included — 2024 "
            "school-level per-FTE values are totals, not per-pupil "
            "amounts), the 2023 file does so on all DOE OTHER school rows "
            "plus 151 other nonzero school rows, the 2012 file on its "
            "missing-FTE rows, the 2025 file on 3,375 of its 18,228 nonzero "
            "school rows (890 entities, mostly non-traditional), the other "
            "years on most non-traditional school rows (school codes "
            "6xxx-8xxx), and every year on the RESA district rows that "
            "carry a value (2011-2012, 2015-2024) — for a "
            "reliable school-level per-pupil spending series use the "
            "per_pupil_expenditure topic (FESR methodology) instead. State "
            "rows do not always equal the sum of all district rows within "
            "a function: in 2011-2013 the state row equals the sum of all "
            "district rows (within $0.47), but from 2014 on it equals the "
            "sum of the standard districts only, excluding the charter and "
            "RESA district rows, so a sum over all district rows overstates "
            "the state total (e.g. the 2014 renovation_and_capital_projects "
            "district sum runs about 5x the published state total, all of "
            "the excess charter spending; 2025 debt_services 1.34x) — "
            "exclude charters and RESAs to reconcile to the state row from "
            "2014 on, and otherwise treat each detail level as its own "
            "published series. This topic is the full "
            "function-level ledger; its totals intentionally differ from "
            "the FESR included-cost figures in per_pupil_expenditure. No "
            "suppression exists in this topic — NULL never means "
            "suppressed; the only NULL metric values are 475 "
            "expenditure_per_pupil rows in 2012-2014 with a missing/zero "
            "FTE denominator. Negative dollar values are legitimate budget "
            "adjustments and are preserved."
        ),
        tags=SOURCE_TAGS,
        quality_checks=_quality_checks(),
        search_aliases={
            "en": [
                "school spending",
                "money spent",
                "school budget",
                "instruction spending",
                "transportation costs",
                "administrative costs",
                "cafeteria costs",
                "capital projects spending",
                "spending by category",
                "debt payments",
            ],
            "es": [
                "gasto escolar",
                "gastos de instrucción",
                "dinero gastado",
                "presupuesto escolar",
                "costos de transporte",
                "gastos administrativos",
                "gastos de cafetería",
                "gasto por categoría",
                "gasto en construcción",
            ],
        },
    )


if __name__ == "__main__":
    main()
