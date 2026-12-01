# Data Review: wida_access

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The new 2025 workbook and the eight earlier workbooks reconcile to gold; no bronze-to-gold accuracy defect was found.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, prioritizing 2025.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — the transform predates the manifest (2026-10-25 15:34:37 UTC); the passing validator report is later (15:36:44 UTC). All nine bronze files match the profile checksums and the manifest inventory.
- Direct reconciliation: I independently reconstructed the workbook headers with openpyxl, keyed every source grade/domain/level cell to Parquet, and compared all four metrics on all 5,616 gold rows. No mismatch, missing key, or extra key was found. This includes every one of the 624 new 2025 rows.

## Files Reviewed

- Transform: src/etl/education/georgiainsights/wida_access/transform.py
- Contract: contracts/education/wida_access.odcs.yaml
- Bronze: all nine State-sheet XLSX workbooks (2017-2025) in data/bronze/education/georgiainsights/wida_access/, especially WIDA-ACCESS-2025-State-Results.xlsx
- Gold: all nine year=YYYY/states.parquet files in data/gold/education/wida_access/
- Manifest: data/gold/education/wida_access/_transform_manifest.json
- Validation report: data/gold/education/wida_access/_validation.json
- Supporting docs: bronze-data-structure.md, docs/codex-review-contract.md, docs/contract-creation.md, education ETL conventions, and data-cleaning standards. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all nine Parquet files have the contract's ten columns in the declared order.
- Column roles and grain: PASS — year + nullable state geography keys + grade_level + domain + proficiency_level is unique; all roles, physical types, and nullability agree with Parquet and the transform.
- Metric units and derived quality checks: PASS — three counts and one 0-1 proportion have the correct units. pct_at_proficiency_level is the key metric; num_at_proficiency_level and num_tested_in_domain are its numerator and denominator. All 15 SQL quality checks passed.
- Categorical enums: PASS — actual gold has exactly 13 grade codes, eight domain codes, and six level codes, matching contract and manifest.
- Detail levels and layout metadata: PASS — state-only files, year partitions, default detail states, and the year/detail path template agree with output.
- Foreign-key descriptors: PASS — district_code targets districts; school_code targets the composite (district_code, school_code) school key. Both are null on state rows.
- Schema hash/version consistency: PASS — version 3.0.0 and schema hash a1c27f6b01d82822fb9fe6d35ca27c9d8517804d89f4da8cc0774d58781237ba remain unchanged from the pre-refresh contract; year_range and value-coverage end years advance to 2025. No schema change requires a version bump.

## Validator Verification

- _validation.json fresh + passing: PASS — passed true; 20 pass, 0 fail, 0 warning; timestamp 15:36:44 UTC follows the manifest's 15:34:37 UTC generation.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — contract_parquet_schema, grain_uniqueness, contract_quality_sql, foreign_keys, canonical_vocabulary, and the other checks passed.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — the contract checks row count/share identity, constant grade/domain denominators, six-level count/share sums, count ordering, and state geography nulling.

## Manifest Verification

- Files processed coverage: PASS — nine current workbooks, one per 2017-2025 year; 2025 is recorded as era_1_standard with 13 source rows and 98 headers, the same layout as 2024. Its SHA-256 is af2bfc52f2588ee069183e1ca894d9f6d1ee9a8213637a4d2d34778fd0794fd6 and matches the bronze profile. All earlier checksums match too. There is no read_loss event.
- Categorical and recode coverage: PASS — unmapped_count is zero for grade_level, domain, and proficiency_level. The observed 13 grades, 12 domain spellings across eras (including four 2021 footnote variants), and six proficiency labels were confirmed in source headers/cells and match the gold/contract values.
- Row-count reconciliation: PASS — 125 data-region rows = eight standard files × 13 + 2021's 21. Eight 2021 note/blank rows are explicitly filtered; 117 grade rows × 8 domains × 6 levels = 5,616 gold rows, 624 per year. The manifest's total_filtered_explicit is eight; its derived total_filtered is zero because wide-to-long expansion exceeds input rows.
- Metric stats sanity: PASS — in 2025 every metric has 624 non-null values. Count-at-level range 0-11,272; share range 0-0.8472639807576668; domain-tested range 5,132-17,538; grade-wide tested range 5,223-17,539. Actual Parquet matches manifest and contract ranges.

## Row and Join Accounting

- Bronze file/year disposition: PASS — standard workbooks each have four title/header rows and 13 grade rows. The 2021 workbook has those plus eight non-data rows. Every grade row becomes 48 distinct fact rows. No year overlaps, disappears, or appears without bronze.
- Filter accounting: PASS — only 2021 sheet rows 18-25 are excluded at transform.py:340-374 and ledgered at lines 570-579. They are two blanks, four composite-formula footnotes, an explanatory note, and a URL. No 2025 row is filtered.
- Join accounting: PASS — each workbook has exactly one source row for each of 13 grade tokens. At transform.py:514-519 the per-domain denominator side has one row per grade; each 78-row level frame remains 78 after the left join. At line 538 the 624-row long frame joins a 13-row grade base and remains 624. Direct reconciliation found zero unmatched grades, null joined metrics, or multiplied keys.
- Deduplication accounting: PASS — no duplicate natural keys before or after the guard/dedup path at transform.py:638-652; all 5,616 expected keys are present exactly once. No tie-break chose a survivor.
- Aggregation/unpivot accounting: PASS — there is no categorical rollup that collapses observations. In Era 1 the domain denominator is the sum of its six source level counts (lines 510-513); in 2021 the published denominator matches that sum for all 104 grade/domain groups. The 96 source count/share columns unpivot to 624 rows per year with no missing source cell.

## Reconciliation Checks

- Artifact freshness: PASS — bronze profile checksums, manifest file list, transform/validation times, and gold partitions agree.
- Contract freshness: PASS — contract year_range is 2017-2025; schema matches current gold; no legacy metadata dependency.
- Year coverage: PASS — exactly 2017-2025.
- Row preservation: PASS — all 13 grade rows and 48 grade/domain/level positions per year survive; only the eight 2021 non-observations are excluded.
- Column coverage: PASS — Grade, year from filename/title, grade-wide tested count, 48 domain/level counts and shares per grade, and 2021 published domain totals have traceable gold fields. Other years' implicit domain totals are reconstructed. The 2021 enrollment-participation columns are explicitly excluded as a different measure family in the contract.
- Recode accuracy: PASS — K maps to k, grades 1-12 are zero padded, 2021 A-D composite suffixes map to the base domain codes, and all six level labels retain their meanings.
- Asian-family demographic recodes (§5b): N/A — no race or demographic field.
- Demographic mutual exclusivity (§5a): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field or collisions.
- Fact-table column order (§1): PASS — year, geography, three categoricals, four metrics.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, name, or census attribute in gold.
- Canonical column vocabulary (§16): PASS — grade_level is zero-padded; counts use num_*; the share uses pct_*.
- Shared categorical utilities applied (§10a): PASS — normalize_grade_column is used and recorded; no academic subject column exists.
- Tidy long format (§9): PASS — grade, domain, and proficiency are row values.
- FK keys present in dimension tables (§13): N/A — both geography keys are always null; the validator confirms there are no populated keys. The school descriptor is composite.
- Contract-driven API semantics: PASS — the natural grain and enum filters match actual rows; nullable state FKs cannot create spurious dimension matches.
- Standards compliance (§1-§16): PASS — types, scale, suppression/real zero behavior, state geography, partitions, manifest, and pre-export checks agree with source and gold.

## Spot Checks

### Check 1: 2025 count, share, and reconstructed denominator

- Bronze: WIDA-ACCESS-2025-State-Results.xlsx, State row 5, grade K, Reading Domain counts for levels 1-6 = 11,272 + 274 + 689 + 426 + 643 + 0 = 13,304. Level 1 share is 84.72639807576668%; overall tested is 13,308.
- Transform path: header flattening lines 271-319; unpivot lines 443-499; Era 1 denominator sum lines 510-513.
- Gold: year=2025/states.parquet at (k, reading, level_1_entering) has 11,272, 0.8472639807576668, 13,304, and 13,308 respectively.
- Result: MATCH — also verifies the six-row count aggregation and percentage scale.

### Check 2: 2025 upper-grade composite

- Bronze: 2025 workbook, grade 12, Overall Score Composite, Level 6 Reaching has count 1, six-level denominator 5,132, and overall tested 5,223.
- Transform path: domain/level maps lines 151-177; expansion and denominator lines 473-513.
- Gold: (2025, 12, overall_score_composite, level_6_reaching) has count 1, share 0.00019485580670303973, domain tested 5,132, overall tested 5,223.
- Result: MATCH.

### Check 3: 2021 special era and joins

- Bronze: ACCESS for ELLs 2021 State Results.xlsx, grade 6, Listening Domain counts = 132 + 360 + 1,111 + 1,033 + 2,208 + 2,900 = 7,744, equal to published Total Tested in Domain. Level 3 share is 14.346591%; overall tested is 7,753.
- Transform path: Era 2 detection lines 581-596; published denominator lines 506-509; joins lines 519 and 538.
- Gold: (2021, 06, listening, level_3_developing) has count 1,111, share 0.14346591, domain tested 7,744, overall tested 7,753.
- Result: MATCH.

### Check 4: Filtered row disposition

- Bronze: 2021 State rows 18-25 are blanks, A-D composite formula footnotes, a note, and a URL. Row 19 begins AOral Language = 50% Listening + 50% Speaking.
- Transform path: valid-grade filter lines 340-374; explicit eight-row filter ledger lines 570-579.
- Gold: only the 13 valid grades and 624 rows appear for 2021; none carries a footnote token.
- Result: MATCH — removed rows are not observations.

### Check 5: Earliest era

- Bronze: 2017 workbook, grade 6, Listening Level 3 Developing has count 1,260 and 28.074866%; six counts total 4,488.
- Transform path: Era 1 unpivot and denominator sum lines 473-513.
- Gold: (2017, 06, listening, level_3_developing) has 1,260, 0.28074866, domain tested 4,488, overall tested 4,488.
- Result: MATCH.

## Notes

- The workbooks prove accurate source-to-gold handling but cannot by themselves establish test-design comparability. WIDA says revised ACCESS was first administered in 2025-26, after the spring 2025 workbook: https://wida.wisc.edu/news/how-standard-setting-impacts-2026-wida-access-scores.
- This was a read-only audit. The transform, contract, bronze, manifest, validation, and gold files were not regenerated or modified.
