# Data Review: advanced_placement_scores

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves all 8,822 source rows, keys, and published counts; derived rates, suppression handling, contract, and validation agree with the source.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, with exhaustive independent 2025 source-to-gold comparison and targeted cross-era checks.
- Scope: bronze → transform.py → contract → validator → gold accuracy.
- Artifact freshness: FRESH — all 22 bronze SHA-256 hashes match the bronze structure report; all 22 files occur in the manifest; passing validation follows manifest generation.
- Refresh focus: The 2025 source has the same 11 fields and 41 observed subject labels as 2024. School year 2024-25 correctly becomes year 2025.

## Files Reviewed

- Transform: src/etl/education/gosa/advanced_placement_scores/transform.py
- Contract: contracts/education/advanced_placement_scores.odcs.yaml
- Bronze files: all 22 advanced_placement_ap_scores_2004–2025 files, including direct reads from all five schema eras and complete 2025 comparison.
- Gold files: all 66 year=2004–2025 schools, districts, and states parquet files, emphasizing the three 2025 files.
- Manifest: data/gold/education/advanced_placement_scores/_transform_manifest.json
- Validation report: data/gold/education/advanced_placement_scores/_validation.json
- Supporting docs: bronze-data-structure.md, docs/codex-review-contract.md, docs/contract-creation.md, education ETL conventions, and data-cleaning standards. Prior review reports were not consulted.

## Contract Verification

- Schema/parquet column match: PASS — all 66 parquet files carry the eight declared columns in order: year, district_code, school_code, subject, num_tested, num_tests_taken, num_tests_3_or_higher, tests_3_or_higher_rate.
- Column roles and grain: PASS — year, geography FKs, subject categorical, and four metrics reflect the natural grain (year, district_code, school_code, subject). Aggregate geography is nullable.
- Metric units and derived quality checks: PASS — three counts and one bounded proportion; the rate is the key metric, with test-count numerator and denominator.
- Categorical enums: PASS — 42 historical contract subject values equal manifest-produced values; all 41 2025 values are mapped and 2025 introduces no new label.
- Detail levels and layout metadata: PASS — three detail files per year, year partitions, and correct 2004–2025 layout.
- Foreign-key descriptors: PASS — district FK and composite (district_code, school_code) school FK match dimension contracts.
- Schema hash/version consistency: PASS — hash 99b14eb4841245881a8b45f0ee2c661900216655a6bb25f5c72e79a90e7563f3, version 1.0.0; the new year changes no field, grain, type, or enum.

## Validator Verification

- _validation.json fresh + passing: PASS — manifest 2026-10-25T13:52:49Z; validation 2026-10-25T13:53:53Z; passed=true.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passed, zero failed, including schema for all 66 files, grain uniqueness, all 14 contract quality checks, and all FKs.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover qualifying counts within total tests, rate formula and co-null state, subject containment, and geographic hierarchy. Three historical tested-greater-than-tests source defects are pinned exceptions.

## Manifest Verification

- Files processed coverage: PASS — 22 files and years, five expected eras. A fresh read of every file agrees with its manifest row count and column list; every read has identical raw and parsed counts.
- Categorical and recode coverage: PASS — all 42 source labels occur in map_used; unmapped_count=0. The actual 2025 labels are all represented.
- Row-count reconciliation: PASS — 114,651 bronze → 114,643 gold; three explicit legacy exclusions and five rows removed by summing five two-row partial-count groups account for the exact difference. In 2025, 8,822 → 8,822.
- Metric stats sanity: PASS — 2025 null counts are 2,762 tested, 2,762 tests taken, 4,006 qualifying, and 4,013 rate. Source TFS counts match the first three exactly. Seven additional null rates have a suppressed denominator and published qualifying count. Non-null counts and rates meet their units.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 22 data files processed once; .DS_Store and the markdown profile are not data. Every year has its three expected parquet outputs and no extra parquet.
- Filter accounting: PASS — 2004 one junk non-key row with no metrics; 2005 malformed 644:xxxx, excluded from its district's published rollup; 2007 zero-count placeholder 678:9999. Each is in the manifest's explicit filter reasons. No 2025 filter.
- Join accounting: N/A — transform has no data joins. The generic validator finds zero unmatched district or composite school keys, including new 2025 charter 7830210/0210.
- Deduplication accounting: PASS — only the five pinned 2008–2009 duplicate natural-key groups exist before dedup; each pair is aggregated. No 2025 source or gold duplicate key.
- Aggregation/unpivot accounting: PASS — legacy wide rows receive the documented all_subjects constant; tidy rows are already one subject per row. No all_subjects total is fabricated. In 2009, Paulding district 710:ALL bronze triples (559,712,206) and (80,80,39) produce gold (639,792,245), rate 245/792=0.3093434343. The 2008 school 761:195 pair (41,60,1) and (5,NULL,NULL) produces tested=46, null test counts, and null rate; the suppressed component is not hidden by a partial sum.

## Reconciliation Checks

- Artifact freshness: PASS — 22 matching source hashes, source inventory and counts match manifest, manifest gold counts match parquet, and validation is newer.
- Contract freshness: PASS — column list, year range, subject enum, layout, and checks agree with current transform and gold; no legacy metadata dependency.
- Year coverage: PASS — 2004–2025 without gaps or extras.
- Row preservation: PASS — independently rebuilt all 2025 keys and three source counts from the CSV. One-to-one key join with gold has 8,822 matches, zero missing, zero extra, and zero mismatches for each count. All 8,822 rates match the count ratio or the correct null state.
- Column coverage: PASS — legacy compound IDs; tidy year, geography, and subject; and all three count fields have source lineage. Names are dimension attributes. The legacy 0–100 percentage is correctly recomputed from counts.
- Recode accuracy: PASS — 2025 source detail rows reconcile exactly: school 6,059+451=6,510; district 2,129+142=2,271; state 40+1=41. ALL sentinels become null geography.
- Asian-family demographic recodes (§5b): N/A — no demographic field.
- Demographic mutual exclusivity (§5a): N/A — no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic field.
- Fact-table column order (§1): PASS — year, geography, subject, metrics.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, names, or census ID in the fact schema.
- Canonical column vocabulary (§16): PASS — num_tested and academic subject use canonical terms.
- Shared categorical utilities (§10a): PASS — shared subject normalizer follows the explicit source map; no grade field exists.
- Tidy long format (§9): PASS — one subject per row.
- FK keys present in dimensions (§13): PASS — validator resolves all 190 district keys and all 673 composite school keys.
- Contract-driven API semantics: PASS — subject enum and total, key metric and components, non-additivity declarations, and composite school FK agree with gold.
- Standards compliance (remaining §1–§16): PASS — string padded IDs, Int32 year, Int64 counts, Float64 rate, null aggregate geography, null suppression, and no unexplained 2025 scale change.

## Spot Checks

### Check 1 — 2025 state total

- Bronze: 2025 CSV, STATE ALL SUBJECTS, ALL/ALL: 103,303 students, 202,757 tests, 149,513 qualifying.
- Transform path: _transform_tidy and _pct_expr, lines 600–660 and 388–413.
- Gold: 2025 states, null geography, all_subjects, same counts, rate 149513/202757=0.7373999418.
- Result: MATCH — preserved with a derived rate.

### Check 2 — 2025 subject recode

- Bronze: 2025 CSV, STATE, Eng. Language & Comp: 18,555 tests, 14,159 qualifying.
- Transform path: Era E detail checks, SUBJECT_MAP, and _pct_expr, lines 566–660.
- Gold: 2025 states, english_language_and_composition, same counts, rate 14159/18555=0.7630827270.
- Result: MATCH — subject normalized without changing its meaning.

### Check 3 — 2025 suppression edge

- Bronze: 2025 CSV, Cass Middle School 608/0195, SCHOOL ALL SUBJECTS: tested=TFS, taken=TFS, qualifying=10.
- Transform path: _cast_count_exprs, _transform_tidy, _pct_expr, lines 436–447 and 600–660.
- Gold: 2025 schools, 608/0195/all_subjects: null tested and taken, qualifying=10, null rate. Six other rows with this pattern are handled identically.
- Result: MATCH — published count retained and no rate invented.

### Check 4 — new charter key

- Bronze: 2025 CSV, Pataula Charter Academy 7830210/0210, ALL Subjects and Capstone, all count cells TFS.
- Transform path: _geography_exprs and _transform_tidy, lines 374–386 and 600–660.
- Gold: both school rows and district rows exist with the source's null counts; composite school FK resolves.
- Result: MATCH — seven-digit district and school leading zero retained.

### Check 5 — legacy controls

- Bronze: 2004 696:275 has tested=1 and blank test counts; 2005 644:xxxx has invalid nonnumeric school ID; 2008 761:195 has two partial rows; 2010 601:103 has 28/28/17 and rounded 60.7%.
- Transform path: legacy ID split/filter, pinned duplicate aggregation, count-derived rate.
- Gold: 2004 696/0275 has 1 and null test counts; 644:xxxx absent; 2008 761/0195 has tested=46 and null test counts/rate; 2010 601/0103 has 28/28/17 and 17/28=0.6071428571.
- Result: MATCH — legacy era, exclusion, and aggregation checks agree with source.

## Notes

- The 2025 state all_subjects rate rose from 0.6889644193 in 2024 to 0.7373999418 in 2025. Both recompute from published source counts; this is a source-year difference.
- This audit did not rerun the transform or modify bronze, gold, contract, validation, or code.
