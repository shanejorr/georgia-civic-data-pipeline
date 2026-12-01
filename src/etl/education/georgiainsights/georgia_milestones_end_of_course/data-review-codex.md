# Data Review: georgia_milestones_end_of_course

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: The 2026 refresh matches its bronze workbooks row by row and metric by metric. A missing contract additivity declaration permits misleading count sums across full-year and seasonal administrations in earlier years.

## Summary

- Review date: 2026-10-24
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review; exhaustive 2026 reconciliation and representative older-era checks.
- Artifact freshness: FRESH — all 75 bronze checksums match; manifest, contract and gold were generated after the current transform edit, and passing validation followed them.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/georgia_milestones_end_of_course/transform.py` and the shared charter-promotion helper.
- Contract: `contracts/education/georgia_milestones_end_of_course.odcs.yaml`.
- Bronze files: all 75 inventoried and checksum-verified; all three `2025-2026-EOC-*-Level.xlsx` workbooks inspected and reconciled; representative 2014, 2017, 2018, 2021, 2024 and 2025 files inspected directly.
- Gold files: all 36 year/detail parquet files counted and checked for duplicate keys; all three 2026 files reconciled to source cells.
- Manifest: `data/gold/education/georgia_milestones_end_of_course/_transform_manifest.json`.
- Validation report: `data/gold/education/georgia_milestones_end_of_course/_validation.json`.
- Supporting docs: `data/bronze/education/georgiainsights/georgia_milestones_end_of_course/bronze-data-structure.md`, `docs/codex-review-contract.md`, ETL standards and education domain guidance.

## Contract Verification

- Schema/parquet column match: PASS — all 36 files have the contract's 22 columns in order; 2026 types are Int32 year, string geography/categoricals, Int64 counts and Float64 scores/shares.
- Column roles and grain: PASS — year, nullable geography FKs, administration and subject form the natural key. `avg_scale_score` is the key metric; `num_tested` is its denominator.
- Metric units and derived quality checks: PASS — counts, bounded score, percentile and proportions have matching units/checks; standard deviation has a non-negative check. All 37 contract quality SQL checks pass.
- Categorical enums: PASS — gold values equal contract enums. Raw `literature_and_composition_ii` correctly has no gold/enum value because its tested count and all metrics are suppressed.
- Detail levels and layout metadata: PASS — schools, districts and states exist for 2015–2026; year range, partition and path metadata match.
- Foreign-key descriptors: PASS — district key and composite `(district_code, school_code)` school key match dimension contracts; 2026 keys have zero unmatched values and dimension keys are unique.
- Schema hash/version consistency: PASS — contract version `1.1.0` and schema hash are current with parquet; 2026 adds no served column or enum value.
- Cross-administration additivity declaration: FAIL — the contract lacks `non_additive` for `administration`, although full-year tested and SGP-received counts include seasonal counts. See Fix 1.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated 2026-10-25 02:40:49 UTC; validation passed 2026-10-25 02:43:26 UTC.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass.
- Validator warnings explained: PASS — no validation warnings; 2026 Lexile and enrollment metrics are structurally null.
- §15b quality-check coverage (cross-column invariants authored): PASS — achievement co-null/sums, cumulative shares, SGP bands/count, Lexile pair, metric era/scope and tested-count presence are checked. These checks do not express cross-administration additivity.

## Manifest Verification

- Files processed coverage: PASS — all 75 current bronze files appear once; 2026 workbooks record 2,465 school, 802 system and 4 state source data rows.
- Categorical and recode coverage: PASS — every 2026 sheet name, including `Lit & Comp II`, is mapped; all titles confirm `full_year`; both categorical `unmapped_count` values are zero.
- Row-count reconciliation: PASS — 98,033 manifest bronze data rows and 97,312 gold rows. For 2026, 3,271 bronze = 2,559 gold + 711 fully suppressed literature rows + one blank system row. Three 2026 footnotes are separately ledgered but excluded before `bronze_rows` is recorded. All 12 annual gold counts match parquet.
- Metric stats sanity: PASS — 2026 proportions are in [0,1], `num_tested` is present on every gold row, and source-absent Lexile/enrollment metrics are null. Independent comparison found zero 2026 key or source-metric mismatches.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 75 checksum-verified files processed; one 2026 file per level, each sheet title confirms Full Year 2025-2026. No unexplained gold file/year.
- Filter accounting: PASS — 512 school, 198 system and one state Literature & Composition II row have every metric including tested count as `--`; all 711 are explicitly filtered. One blank system row and three footnotes are separately accounted for. A school Algebra CC row with tested count 14 but suppressed achievement fields is retained.
- Join accounting: N/A — the transform makes no row-changing join. Charter promotion is a string-key rewrite in 2015–2017, ledgered as 107, 122 and 51 rows plus one pinned 2017 rekey. Independent 2026 dimension checks find zero unmatched district or composite school keys and unique right-side keys.
- Deduplication accounting: PASS — 2026 raw keys are unique within each level, every retained source key matches gold, and all 36 gold files have unique natural keys. Dedup therefore removes no 2026 observation.
- Aggregation/unpivot accounting: N/A — subject sheets/zip members are concatenated, without within-transform aggregation or unpivot. Full-year values are publisher aggregates already in bronze.

## Reconciliation Checks

- Artifact freshness: PASS — all 75 documented hashes match; manifest inventory equals current inventory; timestamps and 2026 values agree with current transform output.
- Contract freshness: PASS — contract/parquet were emitted together after the transform modification; no legacy metadata artifact is used.
- Year coverage: PASS — gold years 2015–2026 and 36 level files match sources/manifest; 2026 has `full_year` only.
- Row preservation: PASS — all 1,953 school, 603 district and 3 state retained 2026 source rows match gold, without missing, added or duplicate keys.
- Column coverage: PASS — every 2026 source fact key, categorical and metric is represented or documented null; names, RESA and redundant state Content Area are excluded as non-fact attributes.
- Recode accuracy: PASS — 2026 Algebra CC, Biology, US History and Lit & Comp II are mapped distinctly; raw 0–100 shares are divided by 100; no fallback value is fabricated.
- Asian-family demographic recodes (§5b): N/A — no demographic breakdown.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — parquet has year, district_code, school_code, administration, subject, then metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — absent.
- Canonical column vocabulary (§16): PASS — `num_tested`, `subject`, `num_sgp_received` and `_or_above` names are used.
- Shared categorical utilities applied (§10a): PASS — shared subject normalization follows strict topic mapping; no grade column.
- Tidy long format (§9): PASS — subjects and administrations are row values.
- FK keys present in dimension tables (§13): PASS — 2026 district and composite school anti-joins have zero unmatched keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — `administration` is filterable but its overlap is undeclared, permitting an invalid sum. See Fix 1.
- Standards compliance (§1–§16): PASS for tested values, keys, suppression, scale, layout and filters; cross-administration additivity is the exception above.

## Spot Checks

### Check 1 — 2026 school values and scale

- Bronze: `2025-2026-EOC-School-Level.xlsx`, `School - Algebra CC`, Excel row 4, system `601`, school `0103`: Number Tested 230, Mean Scale Score 525.7521739130435, proficient-or-above 50.43478260869565, SGP received 115.
- Transform path: `transform.py:447-487`, `848-917`, `718-743` parse year/window, sheet subject and percent scale.
- Gold: `year=2026/schools.parquet`, corresponding full-year Algebra CC row has 230, 525.7521739130435, 0.5043478260869565 and 115.
- Result: MATCH — preserved row and scaled percentage.

### Check 2 — 2026 state values

- Bronze: `2025-2026-EOC-State-Level.xlsx`, `State - Algebra CC`, Excel row 4: Number Tested 141,765; beginning learner 26.002186717454943; SGP Median 50.
- Transform path: `transform.py:848-917`, `718-743`, `1171-1185`.
- Gold: `year=2026/states.parquet` has 141,765, 0.26002186717454945 and 50, with null geography keys.
- Result: MATCH.

### Check 3 — fully suppressed literature

- Bronze: first data row of `2025-2026-EOC-School-Level.xlsx` / `School - Lit & Comp II` at `(601,0103)` has `--` in tested count and every metric; all 711 literature rows have the same metric disposition.
- Transform path: `transform.py:610-637`, `848-917`, `942-979` nulls and records fully suppressed rows.
- Gold: no `literature_and_composition_ii` row in any 2026 level file; manifest records 711 exclusions.
- Result: MATCH — documented exclusion of metric-less records.

### Check 4 — suppressed fields with a real tested count

- Bronze: 2026 `School - Algebra CC`, Excel row 28, `(610,0106)`: Number Tested 14, Mean Scale Score and achievement shares `--`, SGP received 13.
- Transform path: `transform.py:610-637`, `698-743`, `942-979`.
- Gold: school row has `num_tested=14`, `avg_scale_score=NULL`, `pct_beginning_learner=NULL`, `num_sgp_received=13`.
- Result: MATCH — suppressed fields are null and the row survives.

### Check 5 — earlier structural eras

- Bronze: Winter 2014 state 9th Grade Literature has N 19,814 and beginning learner 22.53961845159988; Winter 2014 school zip History `(601,103)` has N 117; Spring 2018 wrapped school workbook 9th Grade Literature `(601,0103)` has N 145 and Lexile-below 37.241379; Full-Year 2020-2021 state American Literature has N 66,102 and enrolled-tested 57.949796; Spring 2025 state American Literature has N 100,399 and SGP received 74,413.
- Transform path: `transform.py:762-917` routes four structural file shapes; `659-743` formats IDs, nulls markers and scales shares.
- Gold: corresponding N values match; shares are 0.2253961845159988, 0.37241379 and 0.57949796; 2025 SGP received is 74,413; old school code `103` is `0103`.
- Result: MATCH — representative early, wrapped-workbook, COVID and SGP-era traces.

## Required Fixes

### Fix 1: Declare administration overlap for tested-count aggregation

- **Severity**: HIGH
- **Issue**: The transform emits `administration` as a grain categorical but omits a `non_additive` declaration for the count metrics `num_tested` and `num_sgp_received`. A full-year row already includes seasonal rows for the same geography, subject and year. Contract-driven consumers can sum across `administration` and report counts above the published total.
- **Evidence**: The 2025 state Algebra CC bronze workbooks report Winter-2024 Number Tested 21,715, Spring-2025 121,904, and Full-Year-2024-2025 143,619, exactly their sum. The corresponding `year=2025/states.parquet` rows preserve these counts; summing all three gives 287,238, versus the published full-year total of 143,619. Spring SGP received is 101,974 and full-year SGP received is 118,099, so summing those also counts spring recipients again. The emitted contract has no `non_additive` entry. `transform.py` describes full-year as an aggregate but calls `write_data_dictionary()` without this declaration.
- **Location**: `src/etl/education/georgiainsights/georgia_milestones_end_of_course/transform.py:1218` (`write_data_dictionary` arguments).
- **Suggested fix**: Add a `non_additive` row declaration for `administration`, covering both count metrics, explaining that `full_year` includes seasonal administrations. Re-run the transform to re-emit the contract and validation; preserve source rows and values.

## Notes

- The 2026 refresh has only full-year rows, so Fix 1 concerns years with multiple administrations, notably 2025.
- The independent 2026 comparison matched every retained source key and available metric cell. Older-year checks covered every file's checksum, all annual gold counts and duplicate keys, plus representative source-to-gold traces; they were not a second cell-by-cell replay of all 72 earlier files.
