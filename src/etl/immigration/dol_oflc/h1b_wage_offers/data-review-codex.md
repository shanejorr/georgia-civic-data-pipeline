# Data Review: h1b_wage_offers

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: Bronze-to-gold values, filters, weighting, grids, categoricals, and validation reconcile, but the served component-column descriptions omit the documented §4b exclusion and therefore state incorrect FY2021 coverage arithmetic.

## Summary

- Review date: 2026-09-26
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 27 shared-bronze checksums pass; the manifest was generated at `2026-09-26T03:56:40.133499+00:00`, the contract was emitted immediately afterward, and passing validation was generated at `2026-09-26T03:56:40.415757+00:00`.
- Outcome: the actual metrics and row dispositions reconcile. One user-visible contract-description defect must be corrected in `transform.py` and re-emitted.

## Files Reviewed

- Transform: `src/etl/immigration/dol_oflc/h1b_wage_offers/transform.py`
- Shared transform paths: `src/etl/immigration/dol_oflc/h1b_lca_positions/transform.py` and `src/etl/immigration/dol_oflc/_wage_shared.py`
- Contract: `contracts/immigration/h1b_wage_offers.odcs.yaml`
- Bronze files: 25 LCA disclosure workbooks under `data/bronze/immigration/dol_oflc/h1b_lca_positions/`, plus `census_geocoder_worksites.csv` and `tl_2020_13_county20.zip`; direct row inspection was bounded to the cached all-string projections for FY2020 Q1, FY2021 Q2, and FY2026 Q3.
- Gold files: 14 Parquet files (`counties.parquet` and `states.parquet` for FY2020-FY2026), 1,162 rows total.
- Manifest: `data/gold/immigration/h1b_wage_offers/_transform_manifest.json`
- Validation report: `data/gold/immigration/h1b_wage_offers/_validation.json`
- Supporting docs: `data/bronze/immigration/dol_oflc/h1b_wage_offers/bronze-data-structure.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the data-cleaning/review workflow skills, and `src/etl/immigration/CLAUDE.md`.

## Contract Verification

- Schema/parquet column match: PASS — all 14 files have contract order `year`, `county_fips`, `occupation_group`, `median_annual_wage_offer`, `num_positions_with_wage`, `num_applications_with_wage`.
- Column roles and grain: PASS — natural grain is `year` + nullable higher-grain `county_fips` + `occupation_group`; no duplicate grain tuples exist.
- Metric units and derived quality checks: PASS — currency key metric plus two non-negative count metrics; the authored wage-range and component checks pass.
- Categorical enums: PASS — seven contract values equal actual gold values; the six bronze-derived occupation groups have 622/622 observed raw SOC forms mapped and `unmapped_count: 0`; `all` is the documented synthetic rollup.
- Detail levels and layout metadata: PASS — seven state rows and 159 county rows per year, with `states` as the default detail.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties dimension; all 159 keys resolve.
- Schema hash/version consistency: PASS — version `1.0.0`, schema hash `381e247ee62c271e32f9c062fff0d104a21752501190dc656bbe7d5374844c65`, and FY2020-FY2026 layout agree with current gold.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation timestamp is 0.282 seconds after manifest generation; `passed: true` with 22 passes, 0 failures, and 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema, uniqueness, all 14 quality checks, county FK resolution, and canonical vocabulary passed.
- Validator warnings explained: N/A — no warnings were emitted.
- §15b quality-check coverage (cross-column invariants authored): PASS — complete grids, count non-nullness, wage/count co-nullness, wage bounds, occupation-component reconciliation, pooled-median bounds, county/state reconciliation, and per-year state pins are enforced.

## Manifest Verification

- Files processed coverage: PASS — all 25 disclosure workbooks appear in `files_processed`; all 27 inputs named by the shared-bronze document pass checksum freshness, while the geocoder and county-boundary effects are separately pinned in the manifest's placement notes.
- Categorical and recode coverage: PASS — `occupation_group` has zero unmapped values; sibling-only `case_status` and `visa_class` mappings are explicitly demoted to a manifest note because they are not gold columns.
- Row-count reconciliation: PASS — 4,269,415 workbook rows -> 3,869,254 distinct fiscal-year cases after 400,161 duplicate/re-determination removals -> 142,930 Georgia applications after 3,726,324 non-Georgia removals -> 135,857 certified applications after 7,073 non-certifying removals -> 128,121 annual-unit applications after 7,736 other-unit removals -> 128,120 retained applications after one §4b mask. Their 163,661 certified positions are aggregated into the documented complete 166-row annual grid.
- Metric stats sanity: PASS — actual gold has 166 rows per year; medians range from $23,046 to $680,000, counts are non-negative/non-null, and the median is NULL exactly when its position count is zero.

## Row and Join Accounting

- Bronze file/year disposition: PASS — FY2020-FY2025 each use Q1-Q4; FY2026 uses the documented cumulative Q3 partial file. File profiles, union sizes, and source windows are pinned per workbook.
- Filter accounting: PASS — all 4,141,295 explicit removals are reasoned and counted: 3,726,324 non-Georgia rows, 400,161 duplicate/re-determination rows, 7,073 applications with no certified position, 7,736 certified applications paid in a non-annual unit, and one invalid annual-wage row.
- Join accounting: PASS — county placement uses guarded address/geocoder and certain-only ZIP lookups with pinned before/after tallies. Eleven FY2025 retained positions/LCAs remain unplaceable and correctly occur only in state totals; no lookup multiplies rows.
- Deduplication accounting: PASS — one deterministic winner per `CASE_NUMBER` uses latest decision date and then later quarter; 400,161 rows are removed, same-date duplicates differ in wage fields zero times, and no dropped/kept duplicate changes worksite state.
- Aggregation/unpivot accounting: PASS — no unpivot is used. The 128,120 retained LCAs expand to 163,661 position rows, then aggregate to state occupation rollups and the 159-county grids. Counts partition exactly, and the one FY2025 county-placement gap explains the state/county difference.

## Reconciliation Checks

- Artifact freshness: PASS — `scripts/check_bronze_freshness.py immigration dol_oflc h1b_wage_offers` reports all 27 checksums matching with no unanalyzed files.
- Contract freshness: PASS — current contract and validation were emitted after the current transform and manifest; there is no `_metadata.json` dependency.
- Year coverage: PASS — FY2020-FY2026, with FY2026 correctly identified as partial through June 30, 2026.
- Row preservation: PASS — every row-count shift is covered by the ledger above; complete-grid zeros are documented generated observations, not fabricated source events.
- Column coverage: PASS — each fact key, categorical, and metric in the bronze classification has forward and reverse lineage; identifiers and source-only fields are removed before aggregation.
- Recode accuracy: PASS — SOC major-group handling, the 2010/2018 software-developer codes, six pinned malformed-code repairs, case-status rules, and annual pay-unit selection agree with the manifest and inspected bronze projections.
- Asian-family demographic recodes (§5b): N/A — no demographic column.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, county FK, occupation categorical, then metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none occur in Parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable count fields use `num_`; education-specific vocabulary is N/A.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — neither field exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 159 actual county keys resolve; education/demographic keys are N/A.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — schema mechanics are correct, but the served descriptions for both component metrics define a broader population than the values actually include in FY2021; see Fix 1.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — federal-fiscal-year semantics, complete-grid behavior, currency/count types, §4b masking, and the disclosure-control exemption are otherwise accurately implemented and documented.

## Spot Checks

### Check 1

- Bronze: cached all-string projection of `LCA_Disclosure_Data_FY2026_Q3.xlsx`, filtered to Georgia and re-applied DOL's certification-date rule, produced 14,480 certified LCAs / 17,316 positions; 964 LCAs / 1,513 positions used another pay unit; 13,516 LCAs / 15,803 positions remained, with a position-weighted median of $112,000.
- Transform path: `prepare_wage_applications()` -> `select_wage_applications()` -> `expand_positions()` -> `wage_aggs(median)`.
- Gold: FY2026 state `occupation_group = all` is exactly $112,000 over 15,803 positions and 13,516 applications.
- Result: MATCH

### Check 2

- Bronze: `LCA_Disclosure_Data_FY2020_Q1.xlsx`, case `I-200-19174-400080`: Georgia, Certified, SOC `29-1141`, one position, annual offer `70368.479999999996`, annual prevailing wage `64043`.
- Transform path: strict SOC mapping sends major group 29 to `education_health`; annual offer parses to $70,368.48 and expands once into the state/all position pools.
- Gold: the contribution is represented in FY2020 `education_health` (804 positions / 785 LCAs, median $68,519) and `all` (23,125 positions / 18,044 LCAs, median $87,194).
- Result: MATCH

### Check 3

- Bronze: `LCA_Disclosure_Data_FY2026_Q3.xlsx`, case `I-200-25267-330910`: Georgia, Certified, SOC `15-1299.09`, one position, wage `$41.56` with unit `Hour`.
- Transform path: `select_wage_applications()` excludes the row from the annual-wage statistic and records it under the other-unit tally.
- Gold: the row contributes to neither FY2026 wage N nor median; the manifest's FY2026 exclusion ledger contains 964 such LCAs / 1,513 positions, and kept N reconciles as 17,316 - 1,513 = 15,803.
- Result: MATCH

## Required Fixes

### Fix 1: Make component descriptions include the §4b exclusion

- **Severity**: MEDIUM
- **Issue**: The contract descriptions say `num_positions_with_wage` equals all certified positions minus only non-annual-unit positions and define `num_applications_with_wage` as every certified LCA with an annual wage. The transform also removes annual-unit records that fail its §4b validity masks, so those served definitions are false for FY2021 (and would also make the key metric/null description incomplete for a cell affected by such a mask).
- **Evidence**: The shared bronze profile and runtime manifest show FY2021 has 26,770 certified positions / 17,708 certified applications, 1,916 positions / 983 applications on another unit, and one annual-wage position/application masked because its $240,000 offer is below its $264,181 annual prevailing wage. The descriptions imply 24,854 positions and 16,725 applications, but actual gold has 24,853 and 16,724. `prepare_wage_applications()` applies this extra mask, while `build_columns()` omits it from the metric definitions.
- **Location**: `src/etl/immigration/dol_oflc/h1b_wage_offers/transform.py:494` (key metric and null semantics) and `src/etl/immigration/dol_oflc/h1b_wage_offers/transform.py:517` (component descriptions)
- **Suggested fix**: Define the statistic's qualifying population consistently in all three metric descriptions: certified positions/LCAs with `WAGE_UNIT_OF_PAY = Year` after the documented §4b validity exclusions. Change the count equality to subtract both other-unit and masked positions, make the application description use the same qualifying rule, and make the median/null wording refer to qualifying annual-wage positions. Re-run the transform to re-emit the contract and validation.

## Notes

- Inspection honored the bounded-read request: three unique quarter-workbook projections were spot-checked, never the full 25-workbook set; all broader accounting came from lazy projected/cached reads already captured in the manifest and from gold Parquet scans.
- No prior `data-review-claude.md` or `data-review-codex.md` was read before forming these findings.
- The FY2021 §4b record was not in the one FY2021 projection selected for direct spot inspection; its exact disposition is independently pinned by the transform, manifest, bronze structure report, contract limitations, and state-total arithmetic.
