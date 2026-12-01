"""Transform k12_revenues to gold.

One of TWO sibling topics that split the retired `revenues_and_expenditures`
topic (education §2a restructure, 2026-07). The GOSA K-12 Revenues and
Expenditures report packs two measure families into one file — money coming
in by funding source and money going out by spending function — which
violates the one-measure-family-per-fact-table rule (§2a): the key-metric
choice between "total revenue" and "total expenditure" is arbitrary, and
the old `rev_exp_category` column existed only to tell the two families
apart. The split:

    * `k12_revenues` (THIS topic) — the "K-12 Revenues" rows:
      `revenue_source` (6 values) x `revenue_amount` / `revenue_per_pupil`.
    * `k12_expenditures` — the "K-12 Expenditures" rows:
      `expenditure_function` (11 values) x `expenditure_amount` /
      `expenditure_per_pupil`.

Both read the SAME shared bronze source via
`src/etl/education/gosa/_revenues_expenditures_shared.py`
(`data/bronze/education/gosa/revenues_and_expenditures/` — the bronze dir
keeps the retired topic's name, like the `enrollment_by_subgroup_programs`
shared-bronze precedent). The shared module owns bronze reading, era
detection, year cross-checks, the bucket filter, detail-level derivation
(incl. the Era 1 DOE OTHER split), ID formatting, the Era 3
verify-then-drop of FTE_COUNT, the collision guard, dedup, and geography
nulling; this transform hard-asserts the revenue-specific structure and
owns the contract.

Design decisions (carried over from the retired transform where they apply
to the revenue family, plus split-specific ones):

- **Districts + states ONLY — the source never publishes school-level
  revenues.** Verified across all 15 files: zero revenue rows at school
  detail in any year (the 2023-2024 files' DOE OTHER revenue rows are all
  INSTN_NUMBER='ALL' RESA-style rollups -> district; none carry a real
  institution number; the 2025 file has no DOE OTHER level). HARD-ASSERTED
  after the build: a school-detail
  revenue row raises, so a future file that adds them halts for analysis
  instead of silently changing the topic's shape. Per
  src/etl/education/CLAUDE.md, the fact table still emits a `school_code`
  column — always NULL — so every education fact table shares the same
  key-column shape; the `school_code_always_null` quality check pins it.
- **Structural completeness (verified on all 15 files).** Every year has
  exactly 6 state rows covering all 6 revenue sources, and every
  district-detail entity (districts, RESAs, charters) carries exactly 6
  rows covering all 6 sources. Both pinned by quality checks (the retired
  topic's 17-pair checks, restricted to the revenue family).
- **The 2025 file (2024-25) publishes fewer district entities: 203, not
  2024's 248.** It has no RESA rows at district detail (the 16 RESA
  rollups, codes 850-888, are present 2011-2024 only), and 29 of 2024's
  52 single-school charters (7-character codes) have no 2025 district-level
  row (26 appear only at school detail, 3 are absent from the file:
  7820121, 7820212, 7830310), so they have no 2025 revenue rows; 3 new
  charters (7820620, 7830648, 7830649) appear at school detail only.
  2025: 180 standard districts + 23 charters
  = 203 entities x 6 sources + 6 state rows = 1,224 rows. Faithful to
  bronze: no district rows are synthesized (school rows carry
  expenditures only, never revenues).
- **No suppression; `revenue_amount` never NULL.** Neither monetary column
  carries markers in any year (verified: zero cast-induced NULLs).
  `suppressed_to_null=False`; `revenue_amount_never_null` pins it.
- **`revenue_per_pupil` NULLs are confined to 2013-2014** (192 district
  rows: 96 in 2013, 96 in 2014, all with a NULL Era 3 FTE_COUNT
  denominator). Legitimate missing denominators, not suppression. Note
  this is TIGHTER than the retired topic's 2012-2014 window: the 2012
  NULLs (13 rows with FTE_COUNT == 0) are all expenditure rows, so the
  revenue check pins 2013-2014 only. The 2025 file has no NULLs.
- **The per-FTE metric is not always a true per-pupil amount.** The 16
  RESA service-agency district rows (codes 850-888; no FTE denominator)
  publish `revenue_per_pupil` equal to `revenue_amount` verbatim — all
  438 nonzero verbatim rows (2011-2012 and 2015-2024; the same RESA rows
  are the NULLs in 2013-2014) are exactly those RESAs, including the
  96/year DOE-OTHER-routed rows in 2023-2024. The 2025 file has no RESA
  rows and no verbatim rows. Standard districts and the state rows carry
  true per-FTE values in every year. Preserved as published.
- **State lottery is 0.0 through 2024; the 2025 file has the first
  nonzero value.** Every state_lottery row of 2011-2024 publishes 0.0 in
  both metrics. The 2025 file publishes one nonzero district row,
  Cherokee County (`628`: 115,609.07; per-FTE 2.68), plus the matching
  state row (115,609.07; per-FTE 0.07). Preserved as published; two
  quality checks pin both facts.
- **Negative dollars are real; no §4b masks.** Signed dollars have no
  bounded scale — bronze publishes genuine negative budget adjustments in
  both metrics. `unit: currency` derives no range check.
- **State rows vs district sums (verified on gold, 2026-10-25).** The same
  era rule as k12_expenditures: 2011-2013, the state row equals the sum of
  ALL district rows within each source (to the cent in 2011 and 2013;
  within $0.43 in 2012); 2014-2025, it equals the sum of the standard
  districts only (to the cent), excluding the charter and RESA district
  rows. 2018 has 179 standard districts: Talbot County (730) is absent
  from that file entirely, so the state row excludes it too. The 2025
  state row leaves out $129.9M of charter state_qbe revenue (plus $12.1M
  local and $7.6M state_other). Pinned by
  `state_equals_district_sum_by_era`.
- **The six sources look narrower than all district revenue.** Statewide
  federal revenue is $67.7M in 2025, 0.27% of the $25.0B six-source total
  (0.26-0.49% every year 2012-2025; 3.0% in 2011); 96 of the 180 standard
  districts report $0 federal in 2025, DeKalb (644) reports $0 in
  2015-2023 and 2025, and Cherokee (628) falls from $10.6M (2011) to
  $0.14M (2025). That looks like general-fund scope, but bronze carries no
  fund-scope metadata and GOEWS has not confirmed it, so the contract
  states what the figures show rather than a definition.
- **No demographic column** — the source has no demographic breakout;
  every row is a monetary aggregate at its geography level.

Dedup tie-break: the shared module's collision guard + defensive dedup
(`sort_col=revenue_amount`) — each bronze file is one school year and the
per-file grain is unique, so dedup removes nothing (a safety net only).
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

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

TOPIC = "k12_revenues"
GOLD_DIR = Path("data/gold/education/k12_revenues")
SPEC = BUCKETS["revenues"]

STANDARD_COLUMNS = SPEC.standard_columns
METRIC_COLUMNS = SPEC.metric_columns


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for this topic."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read all 15 bronze CSVs through the shared builder (read-loss,
    # per-file metadata, bronze counts, the expenditure-family filter, era
    # transforms, collision guard, dedup, and geography nulling all happen
    # there, recorded on this manifest).
    combined = build_bucket_frame(manifest, "revenues")
    logger.info("Revenue rows after bucket build: %d", combined.height)

    # 2. HARD-ASSERT the revenue-specific structure: the source never
    # publishes school-level revenues (verified across all 15 files). A
    # school-detail row here means a future file changed the topic's shape
    # — halt for analysis, never serve it silently.
    school_rows = combined.filter(pl.col("detail_level") == "school").height
    if school_rows:
        raise ValueError(
            f"{TOPIC}: {school_rows} school-detail revenue row(s) found — the "
            "source has never published school-level revenues (verified on "
            "all 15 bronze files). A new file changed the topic's shape; "
            "re-analyze before serving."
        )

    # 3. Pre-export sanity. The only expected NULLs are the 192
    # revenue_per_pupil rows in 2013-2014 (missing Era 3 FTE denominators),
    # far below the spike threshold.
    spikes = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spikes.status == "warning":
        logger.warning("NULL-rate spikes: %s", spikes.details)
    validate_output(
        combined,
        required_non_null=["year", "detail_level", "revenue_source"],
    )

    # 4. Manifest stats on the FINAL DataFrame, then export. No school
    # rows exist, so export_to_parquet writes only districts.parquet and
    # states.parquet per year (it skips empty detail levels).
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

    revenue_amount >= "no range" — `currency` derives no range check, and
    negative values are legitimate, so no range check is authored either.
    """
    return [
        {
            "name": "state_rows_complete_every_year",
            "description": (
                "Every year publishes exactly 6 state rows — one per "
                "revenue_source value, covering all 6 sources (verified "
                "across all 15 bronze files). State rows self-scope via "
                "NULL geography keys."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year FROM {object} "
                "WHERE district_code IS NULL AND school_code IS NULL "
                "GROUP BY year HAVING COUNT(*) <> 6 OR "
                "COUNT(DISTINCT revenue_source) <> 6"
                ") AS bad_years"
            ),
            "mustBe": 0,
        },
        {
            "name": "district_entities_carry_all_6_sources",
            "description": (
                "Every district-detail entity (districts, RESA rollups "
                "through 2024, charters) carries exactly 6 rows covering all 6 "
                "revenue_source values in every year it appears (verified "
                "across all 15 bronze files; the retired combined topic's "
                "17-pair check restricted to the revenue family). The "
                "check scopes to district rows via geography NULL-ness."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, district_code "
                "FROM {object} WHERE district_code IS NOT NULL AND "
                "school_code IS NULL GROUP BY year, district_code "
                "HAVING COUNT(*) <> 6 OR "
                "COUNT(DISTINCT revenue_source) <> 6"
                ") AS bad_entities"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_equals_district_sum_by_era",
            "description": (
                "Within each year and revenue_source, the state row equals "
                "the sum of ALL district rows in 2011-2013 (within $0.50: "
                "to the cent in 2011 and 2013, at most $0.43 off in 2012) "
                "and the sum of the standard districts only in 2014-2025 "
                "(within $0.01), excluding the charter (7-character codes) "
                "and RESA (codes 850-888) district rows (verified on gold). "
                "The served limitations rely on it; a violation means a "
                "revised file changed how the state total is built. One "
                "scan with conditional aggregation; state and district rows "
                "self-scope via geography NULL-ness."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, revenue_source, "
                "MAX(CASE WHEN district_code IS NULL "
                "THEN revenue_amount END) AS state_amount, "
                "SUM(CASE WHEN district_code IS NOT NULL "
                "THEN revenue_amount END) AS all_district_sum, "
                "SUM(CASE WHEN district_code IS NOT NULL AND "
                "LENGTH(district_code) = 3 AND district_code NOT BETWEEN "
                "'850' AND '888' THEN revenue_amount END) "
                "AS standard_district_sum "
                "FROM {object} WHERE school_code IS NULL "
                "GROUP BY year, revenue_source) AS t "
                "WHERE state_amount IS NOT NULL AND ("
                "(year <= 2013 AND ABS(state_amount - "
                "COALESCE(all_district_sum, 0)) > 0.5) OR "
                "(year >= 2014 AND ABS(state_amount - "
                "COALESCE(standard_district_sum, 0)) > 0.01))"
            ),
            "mustBe": 0,
        },
        {
            "name": "revenue_amount_never_null",
            "description": (
                "The source publishes no suppression and no missing dollar "
                "amounts: the total-dollars column is populated on every "
                "row of all 15 bronze files (verified). A NULL means a "
                "parsing regression or a new suppression regime — either "
                "must be analyzed, not silently passed."
            ),
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object} WHERE revenue_amount IS NULL",
            "mustBe": 0,
        },
        {
            "name": "revenue_per_pupil_null_only_in_2013_2014",
            "description": (
                "revenue_per_pupil NULLs are confined to 2013-2014 — the "
                "revenue rows whose Era 3 bronze FTE_COUNT denominator was "
                "NULL (192 district rows: 96 in 2013, 96 in 2014). Every "
                "other year, 2025 included, is fully populated (verified; the retired "
                "combined topic's 2012 NULLs were all expenditure rows, so "
                "this topic's window is tighter). A NULL elsewhere means a "
                "parsing regression or a source change."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE revenue_per_pupil IS "
                "NULL AND year NOT IN (2013, 2014)"
            ),
            "mustBe": 0,
        },
        {
            "name": "school_code_always_null",
            "description": (
                "Structural fact: this is a district/state-only topic — the "
                "source has never published school-level revenues (verified "
                "across all 15 bronze files; the transform also hard-asserts "
                "it before export). school_code exists only to keep the "
                "shared education key-column shape and is always NULL."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "state_lottery_zero_through_2024",
            "description": (
                "Historical fact the served revenue_source prose relies on: "
                "state_lottery revenue_amount and revenue_per_pupil are "
                "published as 0.0 on every row of 2011-2024 (verified across "
                "the 14 bronze files for those years; 3,117 gold rows, 0 "
                "nonzero). A nonzero lottery value in those years means a "
                "revised file changed the history and the contract prose "
                "must be re-analyzed, not silently served."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE year <= 2024 AND "
                "revenue_source = 'state_lottery' AND (revenue_amount <> 0 "
                "OR revenue_per_pupil <> 0)"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_lottery_2025_nonzero_only_cherokee_and_state",
            "description": (
                "The 2025 file (2024-25) publishes the source's first "
                "nonzero state_lottery revenue: one district row, Cherokee "
                "County (district_code 628), plus the matching state row "
                "(verified; all other 2025 lottery rows are 0.0). The "
                "revenue_source prose names exactly these two rows, so a "
                "nonzero 2025 lottery value on any other row means a revised "
                "file and the prose must be re-analyzed."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE year = 2025 AND "
                "revenue_source = 'state_lottery' AND (revenue_amount <> 0 "
                "OR revenue_per_pupil <> 0) AND district_code IS NOT NULL "
                "AND district_code <> '628'"
            ),
            "mustBe": 0,
        },
        {
            "name": "revenue_per_pupil_verbatim_only_on_resa_rows",
            "description": (
                "Structural fact the served revenue_per_pupil prose relies "
                "on: a nonzero revenue_per_pupil equal to revenue_amount "
                "verbatim (the source's un-normalized per-FTE artifact) "
                "occurs only on the RESA service-agency district rows "
                "(3-digit codes 850-888; 438 rows, 2011-2012 and "
                "2015-2024); standard-district, charter and state rows carry "
                "true per-FTE values in every year, 2025 included (verified). "
                "A violation means the source moved the artifact onto other "
                "rows and the prose must be re-analyzed."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE revenue_amount <> 0 "
                "AND revenue_per_pupil = revenue_amount AND "
                "(district_code IS NULL OR length(district_code) <> 3 OR "
                "district_code NOT BETWEEN '850' AND '888')"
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
            "K-12 revenues for every Georgia public school district and the "
            "state as a whole, by funding source, published by the "
            "Governor's Office of Education and Workforce Strategy (GOEWS, "
            "formerly GOSA). Each row "
            "reports the total dollar amount and the per-FTE "
            "(full-time-equivalent student) dollar amount for one of 6 "
            "revenue sources — local, federal, state QBE (Quality Basic "
            "Education formula), state lottery, state other, and other — "
            "covering school years 2010-11 through 2024-25. District and "
            "state detail only: the source never publishes school-level "
            "revenues. The spending side of the same report lives in "
            "the sibling topic `k12_expenditures` (K-12 expenditures by "
            "spending function, school detail included); the two topics "
            "split the retired combined `revenues_and_expenditures` topic "
            "(one measure family per fact table) and share one bronze "
            "source, so they join cleanly on year and district_code."
        ),
        title="K-12 Revenues by Funding Source",
        summary=(
            "K-12 dollars taken in by Georgia public school districts, "
            "broken out by funding source (local, federal, state QBE, "
            "lottery, other), 2011-2025."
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
                    "dimension; present 2011-2024 only, none in 2025). NULL "
                    "on state-level rows — the bronze sentinel 'ALL' is "
                    "mapped to NULL."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "description": (
                    "Always NULL: the source publishes revenues at district "
                    "and state detail only — there are no school-level "
                    "revenue rows in any year (enforced by a quality check "
                    "and a transform-time assertion). The column exists so "
                    "every education fact table shares the same key-column "
                    "shape. For school-level finance, see the sibling topic "
                    "k12_expenditures (expenditures only)."
                ),
            },
            {
                "name": "revenue_source",
                "type": "string",
                "nullable": False,
                "label": "Revenue Source",
                "example": "state_qbe",
                "validValues": sorted(set(SPEC.category_map.values())),
                "short_description": (
                    "Funding source of the revenue: local, federal, "
                    "state_qbe, state_lottery, state_other, or other."
                ),
                "description": (
                    "Funding source of the revenue (6 values): local "
                    "(local taxes and other local funds), federal, "
                    "state_qbe (Georgia's Quality Basic Education formula "
                    "allotment), state_lottery, state_other (state funds "
                    "outside QBE and lottery), and other. NOTE: "
                    "state_lottery revenue_amount is published as 0.0 on "
                    "every row of 2011-2024 in this source (lottery "
                    "dollars evidently flow outside this ledger); the "
                    "category is kept for grid completeness, faithful to "
                    "bronze. The 2025 file publishes the first nonzero "
                    "lottery revenue: one district row, Cherokee County "
                    "(district_code 628, 115,609.07), plus the matching "
                    "state row (115,609.07); every other 2025 lottery row "
                    "is 0.0 (both facts enforced by quality checks). Every "
                    "district and state row set carries all 6 sources in "
                    "every year (enforced by quality checks), so summing "
                    "revenue_amount over the 6 sources gives the entity's "
                    "total revenue as this report counts it. The federal "
                    "figures suggest that is narrower than all district "
                    "revenue (see limitations)."
                ),
            },
            {
                "name": "revenue_amount",
                "type": "float64",
                "unit": "currency",
                "key_metric": True,
                "example": 3960000.00,
                "short_description": (
                    "Total dollars received from this revenue source at the "
                    "row's level; negatives are real budget adjustments."
                ),
                "description": (
                    "Total dollar amount received from this revenue source "
                    "at the row's detail level. Never NULL (enforced by a "
                    "quality check — the source publishes no suppression). "
                    "Negative values are legitimate budget adjustments / "
                    "corrections and are preserved; no range check applies."
                ),
            },
            {
                "name": "revenue_per_pupil",
                "type": "float64",
                "unit": "currency",
                "example": 6696.37,
                "null_meaning": (
                    "NULL = the entity has no FTE denominator in the "
                    "2013-2014 source files (the only revenue rows whose "
                    "bronze FTE_COUNT was missing; 192 district rows), NOT "
                    "suppression."
                ),
                "description": (
                    "Per-FTE (full-time-equivalent student) dollar amount "
                    "received from this revenue source. Can be negative "
                    "(budget adjustments). NULL only in 2013-2014 where the "
                    "bronze FTE denominator was missing (192 district rows; "
                    "enforced by a quality check). Caution — not always a "
                    "true per-pupil amount: the 16 RESA service-agency "
                    "district rows (codes 850-888, no FTE denominator; "
                    "published 2011-2024 only) carry revenue_per_pupil "
                    "equal to revenue_amount verbatim in 2011-2012 and "
                    "2015-2024; in 2013-2014 those same 96 RESA rows per "
                    "year are the NULL revenue_per_pupil rows (no FTE "
                    "denominator). This includes the 2023-2024 "
                    "DOE-OTHER-routed rows (all 438 nonzero verbatim rows "
                    "across 2011-2024 are exactly those RESAs). The 2025 "
                    "file has no RESA rows and no verbatim rows. "
                    "Standard-district and state rows carry true per-FTE "
                    "values. Verify "
                    "revenue_per_pupil <> revenue_amount (or sanity-check "
                    "the magnitude) before treating a value as per-pupil "
                    "revenue."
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
            "District and state detail only — the source never publishes "
            "school-level revenues, so school_code is always NULL (school-"
            "level finance exists only on the expenditure side; see the "
            "sibling topic k12_expenditures). State rows have NULL "
            "district_code and school_code. District detail includes the 16 "
            "RESA service-agency rollups (district codes 850-888) in "
            "2011-2024 only (the 2025 file has none) — exclude them when "
            "analyzing traditional districts only. 29 of the 52 single-school "
            "charters (7-character district codes) have no 2025 revenue rows: "
            "the 2025 file publishes no district-level row for them, so a "
            "2025 sum over district rows is not comparable with 2024 for "
            "charters (2025 district entities: 180 standard districts + 23 "
            "charters; 2024: 180 + 52 charters + 16 RESAs). State rows do not "
            "always equal the sum of all district rows within a revenue "
            "source: in 2011-2013 the state row equals the sum of all "
            "district rows (within $0.43), but from 2014 on it equals the sum "
            "of the standard districts only, excluding the charter and RESA "
            "district rows, so a sum over all district rows overstates the "
            "state total (e.g. the 2025 district rows carry $129.9M of "
            "charter state_qbe revenue that the state row leaves out; Talbot "
            "County (730) is absent from the 2018 file entirely, so the 2018 "
            "state row excludes it too) — exclude charters and RESAs to "
            "reconcile to the state row from 2014 on, and otherwise treat "
            "each detail level as its own published series. The six revenue "
            "sources look narrower than all the revenue a district takes in "
            "(the figures look like general-fund scope; GOEWS has not "
            "documented the scope): statewide federal revenue is $67.7M in "
            "2025, 0.3% of the $25.0B total (0.3-0.5% in every year "
            "2012-2025; 3.0% in 2011), 96 of the 180 standard districts "
            "report $0 federal revenue in 2025, DeKalb County (644) reports "
            "$0 in 2015-2023 and 2025, and Cherokee County (628) falls from "
            "$10.6M in 2011 to $0.14M in 2025. Do not read federal as all the "
            "federal aid a district receives, or the six-source sum as all "
            "district revenue. revenue_per_pupil is "
            "not a true per-pupil amount everywhere: a few dozen district "
            "rows per year in 2011-2012 and 2015-2024 publish it equal to "
            "revenue_amount verbatim (exactly the 16 RESA rollups, district "
            "codes 850-888, which have no FTE denominator; in 2013-2014 the "
            "same RESA rows are NULL instead; none in 2025). No "
            "suppression exists in this topic — NULL never means "
            "suppressed; the only NULL metric values are 192 "
            "revenue_per_pupil district rows in 2013-2014 with a missing "
            "FTE denominator. Negative dollar values are legitimate budget "
            "adjustments and are preserved."
        ),
        tags=SOURCE_TAGS,
        quality_checks=_quality_checks(),
        search_aliases={
            "en": [
                "school funding",
                "school money",
                "QBE formula",
                "lottery funding",
                "federal funding",
                "state aid",
                "local funding",
                "quality basic education",
            ],
            "es": [
                "financiamiento escolar",
                "fondos escolares",
                "fondos federales",
                "fondos estatales",
                "dinero para escuelas",
                "fórmula QBE",
                "fondos de la lotería",
                "ingresos escolares",
            ],
        },
    )


if __name__ == "__main__":
    main()
