# Data Review: per_pupil_expenditure

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: FY2025 district and school values that reach gold reconcile with bronze, but the new district excluded-expenditure measure is omitted for FY2023–FY2025.

## Summary

- Review date: 2026-10-24
- Review mode: Contract-and-manifest-first
- Scope: shared FESR bronze → `_fesr_shared.py` → this topic's `transform.py` → ODCS contract → validator → gold; emphasis on FY2025.
- Artifact freshness: FRESH — all 19 source checksums match the bronze profile; the manifest includes all 19 files and was generated 2026-10-25 02:16:16 UTC; passing validation is newer (02:18:25 UTC). Both timestamps fall on October 24 in America/New_York.

## Files Reviewed

- Transform: `src/etl/education/gosa/per_pupil_expenditure/transform.py`; shared source reader: `src/etl/education/gosa/_fesr_shared.py`.
- Contract: `contracts/education/per_pupil_expenditure.odcs.yaml`.
- Bronze files: all 19 workbooks under `data/bronze/education/gosa/financial_efficiency_star_rating/` inventoried and checksummed; both FY2025 workbooks and representative 2016–2024 district and 2017–2024 school workbooks read directly.
- Gold files: all 21 Parquet files under `data/gold/education/per_pupil_expenditure/year=*/`.
- Manifest: `data/gold/education/per_pupil_expenditure/_transform_manifest.json`.
- Validation report: `data/gold/education/per_pupil_expenditure/_validation.json`.
- Supporting docs: the shared bronze directory's `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education ETL conventions, and data-cleaning standards.

## Contract Verification

- Schema/parquet column match: PASS — all 17 property names and their order match Parquet.
- Column roles and grain: PASS — `year`, `district_code`, `school_code` form the natural key; the other 14 columns are metrics. No duplicate gold keys.
- Metric units and derived quality checks: PASS for served fields — FTE is `count`, enrollment share is `proportion`, dollar fields are `currency`; all 15 contract quality checks have `type: sql`. Fix 1 concerns a missing metric.
- Categorical enums: N/A — no categorical or demographic column; empty manifest `categorical_mappings` is appropriate.
- Detail levels and layout metadata: PASS — district files FY2014–FY2025, school files FY2017–FY2025; year partitions and filename-implied detail levels agree with the contract.
- Foreign-key descriptors: PASS — district key and composite `(district_code, school_code)` school key agree with dimension tables; no FY2025 unmatched keys.
- Schema hash/version consistency: PASS for the current 17-column output — version `1.0.0`, hash `ea9016eba4caacdc00c5419c8999813a5aea53f943ac347a2478fe947519bb33`; adding the missing field requires a minor version bump.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; 02:18:25 UTC follows the 02:16:16 UTC manifest.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks passed.
- Validator warnings explained: PASS — 23 null-rate warnings arise from FY2014's unpublished federal split and FY2014–FY2016's lack of school rows, whose school-only metrics are structurally null.
- §15b quality-check coverage (cross-column invariants authored): PASS for served measures — PPE/FTE identity, component sums, level-specific nulls, key lengths, school/district FTE relation, and district universe are checked. A new district-only metric should receive a school-null structural check.

## Manifest Verification

- Files processed coverage: PASS — 10 district and 9 school workbooks; the FY2025 files are `era_2025` with 180 and 2,276 source rows, and their recorded columns match the files.
- Categorical and recode coverage: PASS — no categorical recodes; IDs are zero-padded without losing seven-digit charter codes. All four `read_loss` events have notes. One note acknowledges the substantive omitted measure in Fix 1.
- Row-count reconciliation: PASS — 40,170 fiscal-year source frames become 22,502 gold rows after 17,668 explicitly accounted overlap, absent, or no-panel-fact removals. Every year's `filtered` equals `filtered_explicit`; FY2025 has 2,456 input and 2,456 gold rows.
- Metric stats sanity: PASS for served FY2025 metrics — source and gold values, null patterns, scale, and published negative expenditures match; enrollment share is on the 0–1 scale.

## Row and Join Accounting

- Bronze file/year disposition: PASS for rows — all 19 files are processed. The 2025 district workbook expands to 180 rows in each of FY2023–FY2025; the school workbook to 2,276 in each. Every FY2025 key survives.
- Filter accounting: PASS — FY2025 has no filtered row. The FY2025 school back-windows contain 37 FY2023-only and 21 FY2024-only keys with no fiscal-year facts; those are outside their years' base-publication universe. Across years the manifest records 1,800 district overlap rows, 15,617 school overlap rows, 22 restated-school rows, 225 all-null school rows, and four rating-only rows.
- Join accounting: PASS — FY2025 rating overlays have unique right keys (180 districts; 2,276 district/school pairs), preserve row counts, and have no unmatched left keys. School semi/anti joins classify later-publication keys; no FY2025 source-only key carries a FY2023/FY2024 expenditure fact. The district overlap aggregates have identical key sets on both sides of their inner join. FY2025 gold has zero unmatched district or composite school FKs.
- Deduplication accounting: PASS — no duplicate FY2025 source or gold natural keys. Overlap merges select each fiscal year's own publication; the final gold has no key collision.
- Aggregation/unpivot accounting: PASS — the three fiscal-year blocks in each FY2025 file expand to 540 district and 6,828 school frames; overlapping rows collapse to existing FY2023/FY2024 universes plus 180 district and 2,276 school FY2025 rows. PPE is publisher-supplied, with its expenditures/FTE identity checked in the contract.

## Reconciliation Checks

- Artifact freshness: PASS — current source checksums, manifest inventory, validation timestamp, Parquet partitions, and contract agree.
- Contract freshness: PASS — Parquet matches the emitted contract; no `_metadata.json` dependency.
- Year coverage: PASS — FY2014–FY2025 district, FY2017–FY2025 school, no extra year.
- Row preservation: PASS for published rows — FY2025's 180/2,276 keys match gold exactly; for every year manifest source minus filtered equals gold.
- Column coverage: FAIL — the FY2025 district workbook publishes 180 non-null `District_Excluded_Amt_23`, 180 `_24`, and 180 `_25` cells; the spending topic carries none.
- Recode accuracy: PASS for served fields — direct source-to-gold equality joins gave zero FY2025 mismatches across seven district and twelve school metrics. FY2023/FY2024 republications also gave zero mapped-cell mismatches over shared keys (at $0.01 tolerance).
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a): N/A — no demographics.
- Demographic collision aggregation before dedup (§5): N/A — no demographics.
- Fact-table column order (§1): PASS — year, geography keys, metrics.
- Forbidden columns absent (§11/§12): PASS — no names, `topic`, `detail_level`, source concatenated ID, or rating-family columns.
- Canonical column vocabulary (§16): PASS — FESR enrollment, PPE, and enrollment-share names are canonical.
- Shared categorical utilities (§10a): N/A — no grade or subject column.
- Tidy long format (§9): PASS — fiscal-year blocks become `year` rows.
- FK keys present in dimension tables (§13): PASS — zero FY2025 district or composite school misses.
- Contract-driven API semantics: PASS for represented fields — grain, detail files, and dimension joins are coherent; Fix 1 is a missing metric.
- Standards compliance: FAIL for source-field coverage only (Fix 1); source negative-dollar adjustments are preserved.

## Spot Checks

### Check 1 — FY2025 district value and missing field

- Bronze: `financial_efficiency_star_rating_fesr_district_2025.xlsx`, `system_id=601`: `District_Amt_25=44,850,730.54`, `District_K12_Enrollment_25=3,194`, `District_PPE_25=14,042.18`, and `District_Excluded_Amt_25=130,729,261.26`.
- Transform path: shared `_district_pattern_f_map` and `_district_build_year_frame`; topic `STANDARD_COLUMNS` selection at line 152.
- Gold: FY2025 district `601` matches the first three values; `excluded_expenditures` is null and no district-specific excluded amount exists. `44,850,730.54 / 3,194 = 14,042.18` to cents.
- Result: MISMATCH for excluded expenditure; MATCH for carried values and formula.

### Check 2 — FY2025 school value and negative adjustment

- Bronze: school FY2025 workbook `601/103`: `Sch_With_CC_25=13,408,085.75`, FTE `1,013`, `Sch_PPE_25=13,236.02`, `Sch_Weight_25=0.3172000050544739`; another source row `672/290` has `Sch_Federal_Amt_25=-8,818.44`.
- Transform path: shared `_school_era_2025_map`, `_school_build_year_frame`, and base-key merge.
- Gold: `601/0103` matches all four fields; `13,408,085.75 / 1,013 = 13,236.0175`, rounded to `13,236.02`. `672/0290` retains `included_federal_expenditures=-8,818.44`.
- Result: MATCH.

### Check 3 — overlapping publication collapse

- Bronze: FY2024 school workbook `601/103` has `school_ppe_24=12,300.5703125`, `school_with_cc_24=12,952,499`; FY2025 republishes these as `Sch_PPE_24=12,300.5703125`, `Sch_With_CC_24=12,952,499`.
- Transform path: `_merge_school_overlaps` keeps the FY2024 base key and first non-null fiscal-year value.
- Gold: FY2024 `601/0103` has PPE `12,300.5703125` and total `12,952,499` once, without a duplicate key.
- Result: MATCH; two bronze rows collapse to one observation without changing its values.

### Check 4 — earlier schema eras

- Bronze: FY2016 district `System ID=601`, `PPE_2016=9,125.54`; FY2017 school `SystemId=601`, `SchoolId=103`, `Included_School_Amt_17=7,413,403.40`, `PPE_17=8,758.37`; FY2022 school `systemid=601`, `schoolid=177`, `ppe_22=13,210.2998046875`.
- Transform path: respective era maps and fiscal-year base-key merge.
- Gold: corresponding values are `9,125.54`, `7,413,403.40`/`8,758.37`, and `13,210.2998046875`; school IDs are zero-padded.
- Result: MATCH.

## Required Fixes

### Fix 1: Carry the published district excluded-expenditure measure

- **Severity**: MEDIUM
- **Issue**: The new district workbook publishes a distinct excluded-expenditure amount for FY2023–FY2025, but this spending topic omits all 540 non-null values. The existing `excluded_expenditures` column is school-only and represents a different amount; filling it on district rows would misstate its meaning.
- **Evidence**: The FY2025 district workbook has 180 non-null values in each of `District_Excluded_Amt_23/_24/_25`. District `601` publishes `$118,927,610.89`, `$123,135,444.77`, and `$130,729,261.26`; its gold district rows for those years have `excluded_expenditures=NULL` and no other excluded-cost field. Shared `_district_pattern_f_map` does not map these inputs, `_record_dropped_district_columns` records the loss, and this topic's `STANDARD_COLUMNS` excludes any unlisted field. The bronze profile places the new amount in the annual spending family; the read-loss note calls the schema decision pending, not accepted.
- **Location**: `src/etl/education/gosa/per_pupil_expenditure/transform.py:90-129,152` (source mapping and dropped-column declaration: `src/etl/education/gosa/_fesr_shared.py:459-477,544-552`).
- **Suggested fix**: Map `District_Excluded_Amt_{yy}` to a separately named district-only currency metric for FY2023–FY2025, add it to this topic's selected and declared columns, bump the contract minor version, and check that it is null on school rows. Remove these three source fields from the dropped-column ledger once served; rerun transform and validation. Do not combine the district amount with school-only `excluded_expenditures`.

## Notes

- The FY2025 school workbook's rolling-PPE split columns are ledgered as dropped, but they are rating-window inputs outside this annual panel and do not yield another fix here.
- Prior Claude, Kimi, and Codex review reports were not read.
