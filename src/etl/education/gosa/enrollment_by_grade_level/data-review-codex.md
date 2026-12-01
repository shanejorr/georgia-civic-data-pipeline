# Data Review: enrollment_by_grade_level

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The revised 2024 and new 2025 bronze files reconcile exactly to current gold at the full natural key and count-value level. No bronze-to-gold accuracy defect was found.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, emphasizing 2024 and 2025
- Artifact freshness: FRESH — all 15 current bronze SHA-256 hashes match the structure report; the manifest, contract, and gold were written after the current transform, and passing validation followed them.

## Files Reviewed

- Transform: `src/etl/education/gosa/enrollment_by_grade_level/transform.py`
- Contract: `contracts/education/enrollment_by_grade_level.odcs.yaml`
- Bronze files: all 15 `data/bronze/education/gosa/enrollment_by_grade_level/enrollment_by_grade_level_2011.csv` through `_2025.csv`, especially revised `_2024.csv` and new `_2025.csv`
- Gold files: all 45 `data/gold/education/enrollment_by_grade_level/year=2011` through `year=2025` school, district, and state Parquet files
- Manifest: `data/gold/education/enrollment_by_grade_level/_transform_manifest.json`
- Validation report: `data/gold/education/enrollment_by_grade_level/_validation.json`
- Supporting docs: `data/bronze/education/gosa/enrollment_by_grade_level/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, repo ETL and data-cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — all 45 files have, in order, `year`, `district_code`, `school_code`, `enrollment_period`, `grade_level`, `num_students`.
- Column roles and grain: PASS — year, two geography FKs, two categoricals, one count metric; the natural key is year + geography + period + grade. No duplicate natural keys in source-derived rows or gold.
- Metric units and derived quality checks: PASS — `num_students` is `Int64`, `unit: count`, the sole key metric, with nonnegative and suppression-floor SQL checks.
- Categorical enums: PASS — source values are exactly Fall/Spring and K/1st–12th; the manifest's mappings yield exactly the contract's two periods and 13 canonical grades, with zero unmapped values.
- Detail levels and layout metadata: PASS — schools, districts, states in every year partition; path template, partition column, default detail, available years, and year range agree.
- Foreign-key descriptors: PASS — school FK uses composite `(district_code, school_code)`; district FK uses `district_code`.
- Schema hash/version consistency: PASS — current transform and contract specify `1.1.0`; the contract carries a schema hash and its six-column schema matches gold. The 2025 addition changes coverage and prose, not column schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated 2026-10-25 03:25:19 UTC; validation ran 03:26:15 UTC and reports `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 23 passes, zero failures; all 14 contract quality SQL checks pass.
- Validator warnings explained: PASS — null-rate spikes in 2021 (37,904 TFS cells, 58.2%) and 2022 (37,885 retained TFS cells, 58.1%) coincide with the source's suppression regime. Sparse school rows reduce the rate in 2023–2025.
- §15b quality-check coverage (cross-column invariants authored): PASS — authored checks cover 26 state rows/year, 13 per state/period, dense pre-2023 grade sets, 26 rows per published district in the sparse era, count domain, geography-code lengths, and hierarchy monotonicity. No aggregate formula or second metric needs a component check.

## Manifest Verification

- Files processed coverage: PASS — all 15 current CSVs listed once, including revised 2024 (28,455 rows) and new 2025 (28,199). Every file's raw CSV record count equals its parsed count; there is no read loss.
- Categorical and recode coverage: PASS — actual source distinct values match manifest; both `unmapped_count` values are zero; gold distinct values match contract enums.
- Row-count reconciliation: PASS — 859,522 bronze rows minus 52 explicitly filtered 2022 sentinel twins equals 859,470 gold rows. Every other year, including 2024 and 2025, is one-to-one.
- Metric stats sanity: PASS — 2024 has 1,115 TFS cells and 2025 has 942; these equal gold null counts. All other source values in those years are digit strings of at least 10, preserved as nonnegative counts. Earlier true zeros remain zero.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one file and one in-file school year per ending calendar year; 2012 metric-header casing is normalized; the 2023–2025 constant report-name field, institution names, and grades-served description are excluded as nonfact attributes.
- Filter accounting: PASS — only 52 `School` + `INSTN_NUMBER=ALL` rows in 2022 are removed. All 52 match a school-coded row on district, period, grade, and count, including TFS; the transform checks this before filtering. Revised 2024 and new 2025 have zero filtered rows.
- Join accounting: PASS — no enrichment join. The 2022 twin-check anti join has zero unmatched twins. Dimension district and composite school keys are unique. The 2024 and 2025 gold keys have zero unmatched district or school keys (234 distinct districts and 2,300 distinct school keys each year), so dimension joins do not multiply matched facts.
- Deduplication accounting: PASS — zero duplicate natural keys after the 2022 twin filter in all 15 files; defensive dedup removes zero rows. No survivor tie-break affects current gold.
- Aggregation/unpivot accounting: N/A — source is already one row per period/grade/geography cell. State and district rows are independently published, not computed by collapsing school rows; no aggregate formula needs recomputation.

## Reconciliation Checks

- Artifact freshness: PASS — all 15 source hashes match the current bronze structure report, including 2024 `99c9280a…cf1e0e66` and 2025 `aa4565ff…d54f4416`; all 45 gold files and the manifest cover those years.
- Contract freshness: PASS — column order, units, enums, layout, and 2011–2025 coverage agree with current transform and gold; no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2011–2025 in bronze, manifest, contract, and gold; 2025 source `LONG_SCHOOL_YEAR=2024-25` maps to year 2025.
- Row preservation: PASS — independent full-row comparison of normalized bronze with gold for **each of 15 years** found zero bronze-only and zero gold-only rows, including count values and nulls. For 2024: 28,455/28,455; for 2025: 28,199/28,199.
- Column coverage: PASS — all fact keys, categoricals, and the count metric trace to source columns or filename/in-file year. Excluded columns are names, grades-served description, and a constant report label.
- Recode accuracy: PASS — `Fall`/`Spring` -> `fall`/`spring`; `K`, `1st`–`12th` -> `k`, `01`–`12`; `ALL` geography sentinels -> null. All observed values are covered.
- Asian-family demographic recodes (§5b): N/A — no demographic column or race breakdown.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows.
- Demographic collision aggregation before dedup (§5): N/A — no demographic rows or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, district, school, period, grade, count.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appear in gold.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable fields `grade_level` and `num_students` are canonical.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when gold has those columns): PASS — transform uses `normalize_grade_column` and records its map; there is no subject.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — grade and period are row keys.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — zero missing current-year district or composite school keys; no demographic FK.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract exposes both independent categorical filters and both valid dimension joins.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — source TFS becomes null; 2011–2020 zero stays zero; year is `Int32`, IDs and categories are strings, and count is `Int64`.

## Spot Checks

### Check 1 — revised 2024 school count

- Bronze: `_2024.csv`, school 601/0103, Fall, 9th, `ENROLLMENT_COUNT=279`.
- Transform path: `transform_file()` year check; `_transform()` period, grade, ID, and count mapping (lines 353–421).
- Gold: `year=2024/schools.parquet`, 601/0103, fall, `09`, `num_students=279`.
- Result: MATCH — preserved. The revised source's 22,761 school rows match current gold exactly.

### Check 2 — new 2025 school count and suppression

- Bronze: `_2025.csv`, school 601/0103, Fall, 9th = 250; school 604/0183, Fall, 7th = `TFS`.
- Transform path: `read_bronze_file()` maps TFS to null; `_transform()` maps period/grade/IDs and casts count (lines 352–421).
- Gold: `year=2025/schools.parquet` has 601/0103/fall/`09` = 250 and 604/0183/fall/`07` = null.
- Result: MATCH — count preserved and suppression nullified.

### Check 3 — new 2025 state aggregate

- Bronze: `_2025.csv`, State, `ALL`/`ALL`, Fall, K = 117,817.
- Transform path: `_transform()` maps both ALL sentinels to null and K to `k` (lines 385–421); export selects the state file.
- Gold: `year=2025/states.parquet`, null district/school, fall, `k` = 117,817.
- Result: MATCH — independently published state row preserved; no school-sum rollup was made.

### Check 4 — early-era zero and 2022 filtered twin

- Bronze: `_2011.csv`, school 611/0105, Fall, K = `0`; `_2022.csv`, district 7830636, Fall, K has `School`/`ALL` = 75 and school 0636 = 75.
- Transform path: zero survives count cast (line 418); `_drop_school_all_sentinel_twins()` verifies the identical school-coded row before removing the ALL twin (lines 292–341).
- Gold: 2011 school 611/0105/fall/`k` = 0; 2022 school 7830636/0636/fall/`k` = 75, one row.
- Result: MATCH — real zero retained and duplicate twin validly filtered.

## Notes

- For 2024 and 2025, every source school-period group's rows match exactly the non-PK grades in its published `GRADES_SERVED_DESC` (22,761 and 22,765 rows; zero missing or extra cells). School 714/0111 is Spring-only in 2025, as published. The 2025 source has 26 school-only district codes; gold preserves its 5,408 district rows and 26 state rows rather than inventing district aggregates.
- The earlier, superseded 2024 CSV is not present in bronze. This review verifies the current publisher-revised 2024 file against current gold but cannot independently reproduce the historical before/after key difference documented in the bronze structure report. This does not limit the current bronze-to-gold reconciliation.
