# Data Review: pathway_completion_ctae

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves all 703 bronze identities and derives every CTAE gold value correctly; all five years reconcile without a missing, extra, or mismatched row.

## Summary

- Review date: 2026-10-24
- Review mode: Contract-and-manifest-first, with direct workbook-to-Parquet reconciliation
- Scope: shared bronze -> shared reader and mask -> topic transform -> contract -> validator -> gold accuracy
- Artifact freshness: FRESH — all five workbook SHA-256 hashes match the bronze structure report; the 2025 workbook predates the manifest, and the passing validation timestamp (2026-10-24 23:25:55 UTC) follows manifest generation (23:24:55 UTC). The contract and gold were emitted in that run.
- Refresh emphasis: the 2025 workbook's sole sheet is named `2023`, but all 703 `COHORT YEAR` cells are 2025. The reader takes the first sheet and checks the in-file year against the filename.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/pathway_completion_ctae/transform.py`
- Shared transform logic: `src/etl/education/georgiainsights/_pathway_completion_shared.py`
- Contract: `contracts/education/pathway_completion_ctae.odcs.yaml`
- Bronze files: the five `YYYY Pathways Graduation Rates.xlsx` workbooks (2021-2025) under `data/bronze/education/georgiainsights/pathway_graduation_rate/`; all five inspected directly
- Gold files: all 15 `year=YYYY/{states,districts,schools}.parquet` files under `data/gold/education/pathway_completion_ctae/`
- Manifest: `data/gold/education/pathway_completion_ctae/_transform_manifest.json`
- Validation report: `data/gold/education/pathway_completion_ctae/_validation.json`
- Supporting docs: `data/bronze/education/georgiainsights/pathway_graduation_rate/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education ETL conventions, and data cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — each of the 15 files has exactly `year` Int32, `district_code` String, `school_code` String, `ctae_pathway_rate` Float64, in contract order.
- Column roles and grain: PASS — year, district FK, composite school FK, and one key metric; `(year, district_code, school_code)` is unique with expected NULL geography on aggregate rows.
- Metric units and derived quality checks: PASS — bronze 0-100 CTAE rates become 0-1 proportions. The contract includes the derived unit-interval check and authored one-state-row and post-2021 no-zero checks.
- Categorical enums: N/A — this topic has no fact categorical or demographic column. `detail_level` selects files and is absent from Parquet.
- Detail levels and layout metadata: PASS — schools, districts, states, `year` partitions, and path template match all 15 files; 2025 has 504, 198, and 1 rows respectively.
- Foreign-key descriptors: PASS — district joins on `district_code`; school joins on `(district_code, school_code)`.
- Schema hash/version consistency: PASS — recomputing the emitter's schema hash from contract properties and grain gives `594f582de7e867f9ceb73dd0ddc55c92e61ffccfddef09fbf0b3dfa5d5e122d8`, the recorded value. Version is 1.1.0; `year_range` and available years cover 2021-2025. Adding a year changes coverage, not schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; 24 pass, 0 fail, 0 warning; timestamp follows the manifest by 60 seconds.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass, including all four contract SQL checks and composite-aware school FK validation.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — this one-metric fact has no component or partition-sum invariant. The transform authors the structural state-row check and source-specific no-zero check; the 2021 four-metric suppression condition is asserted in the shared transform before selecting CTAE.

## Manifest Verification

- Files processed coverage: PASS — exactly one workbook per year, 2021-2025; 2025 records 703 rows and the same nine source columns as earlier files. Current inventory and all five structure-report checksums agree.
- Categorical and recode coverage: PASS — `{}` is appropriate: there are no topic categoricals. `ALL` geography sentinels become NULL and IDs are padded, then checked against direct source keys. No read-loss event is recorded; direct Excel reads and the repo reader each yield 703 of 703 2025 rows.
- Row-count reconciliation: PASS — total bronze = total gold = 3,476, with zero filtered rows and expansion factor 1 in each year. Actual Parquet counts equal the manifest.
- Metric stats sanity: PASS — 2025 has 605 numeric and 98 NULL CTAE values, exactly the 54 `NA` plus 44 `TFS` source cells; numeric gold range is 0.3511-1.0. Earlier-year null counts and ranges also match the final gold files.

## Row and Join Accounting

| Year | Bronze | State | District | School | Gold | CTAE NULL | Direct value/key mismatches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2021 | 688 | 1 | 195 | 492 | 688 | 60 | 0 |
| 2022 | 690 | 1 | 194 | 495 | 690 | 94 | 0 |
| 2023 | 694 | 1 | 195 | 498 | 694 | 97 | 0 |
| 2024 | 701 | 1 | 197 | 503 | 701 | 101 | 0 |
| 2025 | 703 | 1 | 198 | 504 | 703 | 98 | 0 |

- Bronze file/year disposition: PASS — all five workbooks are processed once; every source `(year, SYSTEM ID, SCHOOL ID)` maps to exactly one normalized gold identity. `SYSTEM NAME` and `SCHOOL NAME` are dimension attributes and are intentionally excluded; the other three pathway measures feed separate sibling topics.
- Filter accounting: N/A — no source rows are filtered. Null metric cells retain their entity rows.
- Join accounting: PASS — the sole join is the 2022 suppression lookback in `_apply_lookback_mask`. Its 690 right-side geography keys are unique; 678 of 688 2021 identities match and 10 do not. The left join preserves all 3,476 combined rows; unmatched identities produce no mask. The 2025 rows are not eligible for the 2021 mask. All 2025 district and composite school keys resolve in current dimensions.
- Deduplication accounting: PASS — source geography keys are unique within every workbook, years do not overlap, and normalized gold keys remain unique. The collision guard precedes defensive dedup; no row was removed or multiplied.
- Aggregation/unpivot accounting: N/A — no source rows are collapsed or expanded. State and district figures are independently published rows, not computed from school rows, so no aggregate formula is reconstructed. CTAE numeric cells are divided by 100; 2021 suppression is a cell mask.
- 2025 identity churn: PASS — nine keys appear in 2025 but not 2024, and seven 2024 keys are absent in 2025; the same key changes appear in bronze and gold. The new charter networks `7820620` and `7830642` retain seven-digit district codes and their district and school rows.

## Reconciliation Checks

- Artifact freshness: PASS — source checksums, manifest inventory, validation order, and 15 gold files agree.
- Contract freshness: PASS — contract properties and gold schemas agree, including 2025 coverage; no legacy metadata dependency.
- Year coverage: PASS — exactly 2021-2025 in bronze, manifest, contract, and gold.
- Row preservation: PASS — direct full-key comparison found no missing or extra gold identity in any year.
- Column coverage: PASS — `COHORT YEAR` -> `year`; `SYSTEM ID` -> `district_code`; `SCHOOL ID` -> `school_code`; `CTAE` -> `ctae_pathway_rate`. Names are excluded as dimension attributes, and the remaining rates belong to sibling topics.
- Recode accuracy: PASS — all actual 2025 CTAE source cells were compared directly with gold: numeric value / 100, `NA`/`TFS` -> NULL. No other nonnumeric CTAE token or zero occurs in 2025. The same comparison passed for all prior years after applying the documented 2021 mask.
- Asian-family demographic recodes (§5b): N/A — no demographic source field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field or duplicate normalized keys.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `district_code`, `school_code`, `ctae_pathway_rate`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — one pathway rate with a nonredundant `*_rate` name.
- Shared categorical utilities applied (§10a): N/A — no grade or subject column.
- Tidy long format (§9): PASS — one metric family and one row per entity-year.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — zero unmatched 2025 district codes and zero unmatched 2025 composite school keys; validator passes across all years.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract grain and FK descriptors match observed files; no categorical filters are implied.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs are strings with leading-zero normalization, geography aggregates use NULL keys, suppression uses NULL rather than zero from 2022 onward, and metric stats are computed on the final DataFrame.

## Spot Checks

### Check 1: 2025 state rate

- Bronze: `2025 Pathways Graduation Rates.xlsx`, `SYSTEM ID=ALL`, `SCHOOL ID=ALL`, `COHORT YEAR=2025`, `CTAE=98.45`.
- Transform path: shared `_transform_one_year` converts `ALL` to NULL and divides CTAE by 100; topic `main` selects CTAE.
- Gold: `year=2025/states.parquet`, `(2025, NULL, NULL)`, `ctae_pathway_rate=0.9845`.
- Result: MATCH; preserved published state aggregate.

### Check 2: new 2025 school

- Bronze: 2025 workbook, Henry `SYSTEM ID=675`, `SCHOOL ID=0805`, Impact Academy High School, `CTAE=98.59`.
- Transform path: `_transform_one_year` retains the school key and scales CTAE; no filter or dedup changes the row.
- Gold: `year=2025/schools.parquet`, `(2025, 675, 0805)`, `ctae_pathway_rate=0.9859`.
- Result: MATCH; this key is new relative to 2024 and is present in the school dimension.

### Check 3: 2025 suppression and new charter

- Bronze: 2025 workbook, charter network `7820620`, district `SCHOOL ID=ALL` and school `SCHOOL ID=0620`, both with `CTAE=TFS`.
- Transform path: reader converts `TFS` to NULL; `_transform_one_year` retains the seven-digit district code and nulls only the aggregate school key.
- Gold: 2025 district `(7820620, NULL)` and school `(7820620, 0620)` each exist with NULL CTAE.
- Result: MATCH; two distinct entity rows preserved.

### Check 4: historical zero mask

- Bronze: 2021 workbook, Bleckley `612/115` Success Academy has `CTAE=0`; the same normalized key `612/0115` has `CTAE=TFS` in the 2022 workbook.
- Transform path: `_apply_lookback_mask` matches the unique 2022 key and masks this 2021 CTAE cell. Across 2021, 61 CTAE zeros partition into 47 joint all-four-zero rows, 13 additional lookback masks, and one retained zero.
- Gold: 2021 `612/0115` CTAE is NULL; the only remaining 2021 CTAE zero is `761/0212`, whose 2022 value is numeric 100.
- Result: MATCH; mask counts and surviving zero agree with bronze, manifest, and gold.

### Check 5: prior schema era

- Bronze: the 2023 workbook has a `2023` sheet and state CTAE 97.75; the 2024 workbook has state CTAE 98.24.
- Transform path: first-sheet read, in-file year check, and CTAE / 100 in each file.
- Gold: state rates 0.9775 (2023) and 0.9824 (2024).
- Result: MATCH; same schema era as the 2025 refresh.

## Notes

- This audit did not edit bronze, gold, code, contract, or validator output. It independently compared every CTAE source cell and natural key with current Parquet, using the transform's documented 2021 suppression rule.
- The 2021 lookback rule remains an inference from adjacent-year source markers for ambiguous zero-encoded cells. The contract discloses that limitation; the 2025 refresh does not alter the rule or its asserted counts.
