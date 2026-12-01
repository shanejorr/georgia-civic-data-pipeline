# Data Review: english_learner_exit_rate

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The FY2025 refresh and all earlier years reconcile row for row and metric for metric from the held bronze CSVs to the current gold Parquet. No required transform fix was found.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first; FY2025 files prioritized
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the transform's mtime is 2026-10-25 14:17:29 UTC, the manifest was generated at 14:17:49 UTC, and the passing validator report is dated 14:18:17 UTC. All 14 current CSVs match the SHA-256 values in the bronze structure report.
- FY2025 result: 235 district rows and one state row in bronze and gold; zero missing or extra keys and zero value mismatches across all three metrics. The 2024-25 school year is labeled fiscal year 2025 throughout.

## Files Reviewed

- Transform: `src/etl/education/gosa/english_learner_exit_rate/transform.py`
- Contract: `contracts/education/english_learner_exit_rate.odcs.yaml`
- Bronze files: `data/bronze/education/gosa/english_learner_exit_rate/{district,state}_FY{2019..2025}.csv` (all 14 actual files)
- Gold files: `data/gold/education/english_learner_exit_rate/year={2019..2025}/{districts,states}.parquet` (all 14 actual files)
- Manifest: `data/gold/education/english_learner_exit_rate/_transform_manifest.json`
- Validation report: `data/gold/education/english_learner_exit_rate/_validation.json`
- Supporting docs and code: `data/bronze/education/gosa/english_learner_exit_rate/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, `src/etl/education/CLAUDE.md`, the data-cleaning standards and review checklist, and the relevant reader/transformer utility functions. No prior review report was read.

## Contract Verification

- Schema/parquet column match: PASS — all 14 files have exactly `year, district_code, school_code, num_el_exits, num_el_students, el_exit_rate` in contract order, with Int32/String/String/Int64/Int64/Float64 types.
- Column roles and grain: PASS — `year` plus the two geography FKs form the natural key; no duplicate tuple exists. `school_code` is always NULL, `district_code` is NULL only on the seven state rows, and there are no topic categorical columns.
- Metric units and derived quality checks: PASS — the two counts have `unit: count` and numerator/denominator component roles; `el_exit_rate` is the sole key metric with `unit: proportion`. All 13 contract quality checks, including count floor, co-null, numerator <= denominator, state-row, and rate reconciliation checks, are authored as SQL and passed.
- Categorical enums: N/A — the source has no demographic, grade, subject, or other fact categorical. `#RPT_NAME` and state descriptors are source metadata, not fact categories.
- Detail levels and layout metadata: PASS — contract lists `districts` and `states`, defaults to `districts`, and points to year-partitioned Parquet; each of 2019-2025 has exactly those two nonempty files.
- Foreign-key descriptors: PASS — district FK targets `districts.district_code`; school FK declares the composite `(district_code, school_code)` target, although this topic never populates `school_code`.
- Schema hash/version consistency: PASS — version remains 1.0.0 and schema hash `09953e17f7ba66a2dc6e9ad65f7f151fbc12a1dadc687360baf4367d394d135c` is unchanged from the committed pre-refresh contract. Only coverage and prose changed; contract year range and available years now include 2025.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; timestamp 2026-10-25 14:18:17 UTC follows manifest generation at 14:17:49 UTC.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passes, zero failures; all 13 contract quality queries pass. The validator reports all 244 populated district keys resolved.
- Validator warnings explained: N/A — zero warnings. FY2025 null counts match the bronze TFS pattern.
- §15b quality-check coverage (cross-column invariants authored): PASS — the contract checks the always-NULL school key, one state row per year, count/rate co-null rules, suppression floor, and `el_exit_rate` against `num_el_exits / num_el_students`. There is no partition-sum or multi-row aggregation in this topic.

## Manifest Verification

- Files processed coverage: PASS — all 14 CSVs appear exactly once, with correct year, source column list, schema signature, and row count. FY2025 is routed to `district_era_2_rpt_name` and `state_era_3_rpt_name`. No current bronze file is ignored. There are no unacknowledged `read_loss` events.
- Categorical and recode coverage: PASS — `categorical_mappings` is empty because the only source descriptor (`#RPT_NAME`) is constant and dropped; the district name is a dimension attribute. Actual FY2025 `#RPT_NAME` values are constant within each file. No categorical fallback or unmapped value is used.
- Row-count reconciliation: PASS — manifest records 1,572 bronze and 1,572 gold rows, zero filtered, with expansion factor 1 in every year. Direct file-level reconciliation below agrees.
- Metric stats sanity: PASS — every manifest year/metric non-null count, null count, minimum, and maximum matches gold. FY2025 gold has 99 published exit counts/rates (98 district + one state), 179 published student counts (178 + one state); rate range is 0.054-0.410.

## Row and Join Accounting

| Fiscal year | District bronze → gold | State bronze → gold | Source duplicate keys | Total |
| --- | ---: | ---: | ---: | ---: |
| 2019 | 213 → 213 | 1 → 1 | 0 | 214 |
| 2020 | 210 → 210 | 1 → 1 | 0 | 211 |
| 2021 | 222 → 222 | 1 → 1 | 0 | 223 |
| 2022 | 223 → 223 | 1 → 1 | 0 | 224 |
| 2023 | 227 → 227 | 1 → 1 | 0 | 228 |
| 2024 | 235 → 235 | 1 → 1 | 0 | 236 |
| **2025** | **235 → 235** | **1 → 1** | **0** | **236** |

- Bronze file/year disposition: PASS — each CSV has one in-file fiscal year matching its filename; five observed column-signature eras are handled. FY2025 has 183 three-digit and 52 seven-digit district codes. Three FY2025 codes are new versus FY2024 (`7820620`, `7830648`, `7830649`) and three depart (`7820121`, `7820212`, `7830310`); the exact FY2025 roster appears in gold.
- Filter accounting: N/A — no source row is filtered. `SYSTEM_NAME` is excluded as a dimension attribute; `#RPT_NAME` is an observed constant; the state `SYSTEM_ID`/`SYSTEM_NAME` values are the constant “State of Georgia” and become NULL geography keys rather than an extra district.
- Join accounting: N/A for the transform — it performs no join or lookup. Independent FK audit: the districts dimension has 284 rows and 284 unique keys; all 244 fact district keys across years, including all 235 FY2025 keys, match it. The school FK has no populated fact keys. There is no right-side multiplication or unmatched left key.
- Deduplication accounting: PASS — all 1,572 source rows are unique on their year/detail/geography grain before the defensive dedup, including every FY2025 district `SYSTEM_ID`; all 1,572 remain. There is no retained-row tie-break to recompute.
- Aggregation/unpivot accounting: N/A — each input row maps to exactly one output row. The statewide rows are published source rows, not a district rollup. There is no collapsed-row formula; the published rate was independently checked against counts for all complete rows (FY2025 maximum absolute difference 0.0004872 on the 0-1 scale, within source rounding).

## Reconciliation Checks

- Artifact freshness: PASS — hashes, file inventory, year partitions, and timestamps agree.
- Contract freshness: PASS — emitted contract matches current gold and transform declarations; no legacy `_metadata.json` dependency.
- Year coverage: PASS — exactly 2019-2025 in bronze, manifest, contract, and gold.
- Row preservation: PASS — an independent keyed comparison of every source row against gold found zero missing or extra keys and zero mismatches for exits, students, and rate. This includes `TFS` → NULL and the documented FY2024 unverifiable-rate mask.
- Column coverage: PASS — `FISCAL_YEAR` → `year`; district `SYSTEM_ID` → `district_code`; the three `EL_*` metrics (or early `STATE_EL_*` metrics) → the three gold metrics. Constant report descriptors and names are validly excluded. `school_code` and state NULL geography are documented structural constants.
- Recode accuracy: PASS — FY2025 district and state headers have the expected `#RPT_NAME` signature; the report-name values are constant. No meaningful source category is recoded.
- Asian-family demographic recodes (§5b): N/A — no race data.
- Demographic mutual exclusivity (§5a): N/A — no demographic breakdown.
- Demographic collision aggregation before dedup (§5): N/A — no demographic rows.
- Fact-table column order (§1): PASS — year, geography keys, then metrics.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, names, source report label, or census ID in gold.
- Canonical column vocabulary (§16): PASS — count names use `num_*`, and the rate has no redundant `_pct` suffix.
- Shared categorical utilities applied (§10a): N/A — no grade or subject.
- Tidy long format (§9): PASS — no category or year encoded as a metric column; one row per fiscal year and LEA/state.
- FK keys present in dimension tables (§13): PASS — all 244 fact district keys match unique dimension keys; the school composite relationship is declared but unpopulated.
- Contract-driven API semantics: PASS — the contract's year range, key metric, row grain, two detail levels, and FK targets match the served Parquet shape.
- Standards compliance (§1–§16): PASS — IDs are strings, including seven-digit charters; metrics have correct types and 0-1 rate scale; published FY2025 counts are at least 10; no invalid or silently coerced numeric source token was found beyond `TFS`. FY2025 has 98 fully published district rows, 80 with only student count published, and 57 with all three metrics suppressed.

## Spot Checks

### Check 1 — FY2025 published district row

- Bronze: `district_FY2025.csv` line 14, `SYSTEM_ID=710`: 154 exits, 1,312 students, rate 11.7.
- Transform path: filename routing and era detection (lines 364-381); drop `#RPT_NAME` (lines 329-330); key and metric casts and rate division (lines 285-312).
- Gold: `year=2025/districts.parquet`, district `710`: 154, 1,312, 0.117. `154/1312=0.117378`, consistent with one-decimal source rounding.
- Result: MATCH — preserved and scaled.

### Check 2 — FY2025 suppression, district and state

- Bronze: `district_FY2025.csv` line 3, district `699`: `TFS, 21, TFS`; line 179, district `7820612`: `TFS, TFS, TFS`. `state_FY2025.csv` line 2: `State of Georgia`, 17,027 exits, 154,590 students, rate 11.01.
- Transform path: reader nulls TFS; district/state prefix routing (lines 359-381); state descriptor drop (lines 331-332); state geography NULL and metric casts (lines 285-312).
- Gold: district `699` has NULL/21/NULL, district `7820612` has three NULL metrics, and the state row has NULL geography with 17,027/154,590/0.1101.
- Result: MATCH — suppressed cells and state aggregation level preserved.

### Check 3 — early district era and FY2023 report-name era

- Bronze: `district_FY2019.csv` line 2, district `601`: 37/274/13.5; `district_FY2023.csv` line 2, same district: 40/288/13.9.
- Transform path: district era 1 requires no descriptor drop; district era 2 drops constant `#RPT_NAME`; both use `_to_gold` (lines 285-336).
- Gold: respective district rows are 37/274/0.135 and 40/288/0.139.
- Result: MATCH — both district schema eras preserved.

### Check 4 — state prefix and unprefixed eras

- Bronze: `state_FY2019.csv` line 2, `STATE_EL_*` = 12,125/121,921/9.94; `state_FY2022.csv` line 2, `EL_*` = 14,348/136,295/10.53.
- Transform path: `STATE_PREFIX_RENAMES` for state era 1 (lines 333-334); no rename for state era 2; `_to_gold` scales both rates.
- Gold: state rows 12,125/121,921/0.0994 and 14,348/136,295/0.1053.
- Result: MATCH — both earlier state schema eras preserved.

### Check 5 — FY2024 unverifiable rate

- Bronze: `district_FY2024.csv` line 181, district `7820612`: `TFS, TFS, 100`. Across that file, 130 published rates accompany a suppressed exit count.
- Transform path: `_null_unverifiable_rates` (lines 423-469) masks rates whenever either count is NULL; manifest records 130 masked cells, all in 2024.
- Gold: district `7820612` has three NULL metrics; FY2024 has 130 NULL rates, matching the count-suppression set.
- Result: MATCH — explicit, documented value masking; row retained.

## Notes

- This is an audit of the held, checksummed bronze files and local gold. The publisher's live download was not re-fetched during this review.
- No transform join, row aggregation, unpivot, or actual deduplication occurs, so there is no collapsed-row value to recompute.
