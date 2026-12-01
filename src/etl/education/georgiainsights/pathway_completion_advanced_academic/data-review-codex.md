# Data Review: pathway_completion_advanced_academic

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The approved topic's 2025 refresh preserves all 703 source rows and correctly converts every Advanced Academic value; an independent full-key and full-value comparison also matches all earlier years.

## Summary

- Review date: 2026-10-24
- Review mode: Contract-and-manifest-first
- Scope: shared bronze workbooks -> shared reader and topic transform -> contract -> validator -> gold accuracy review, prioritizing 2025
- Artifact freshness: FRESH — all five bronze SHA-256 hashes match the shared bronze structure report; the manifest includes all five current workbooks, was generated at 2026-10-24T23:49:37Z, and validation passed at 23:52:35Z.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/pathway_completion_advanced_academic/transform.py`
- Shared reader: `src/etl/education/georgiainsights/_pathway_completion_shared.py`
- Contract: `contracts/education/pathway_completion_advanced_academic.odcs.yaml`
- Bronze files: all five `20{21,22,23,24,25} Pathways Graduation Rates.xlsx` workbooks in `data/bronze/education/georgiainsights/pathway_graduation_rate/` (actual cells inspected independently with openpyxl)
- Gold files: all 15 state, district, and school Parquet files under `data/gold/education/pathway_completion_advanced_academic/year=2021/` through `year=2025/`
- Manifest: `data/gold/education/pathway_completion_advanced_academic/_transform_manifest.json`
- Validation report: `data/gold/education/pathway_completion_advanced_academic/_validation.json`
- Supporting docs: `data/bronze/education/georgiainsights/pathway_graduation_rate/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, education ETL and data-cleaning standards, reader and transformer utilities

## Contract Verification

- Schema/parquet column match: PASS — every Parquet file has exactly `year`, `district_code`, `school_code`, `advanced_academic_pathway_rate`, in contract order and with Int32/String/String/Float64 types.
- Column roles and grain: PASS — year and geography keys form the natural grain; the rate is the sole metric and key metric. Source names are correctly excluded as dimension attributes.
- Metric units and derived quality checks: PASS — `proportion` corresponds to source percentages divided by 100, with an emitted [0,1] SQL check. The authored one-state-row and post-2021 no-zero checks also pass. There is no source denominator from which to author a cross-column rate formula.
- Categorical enums: N/A — there is no fact categorical or demographic column.
- Detail levels and layout metadata: PASS — five year partitions each have nonempty `states.parquet`, `districts.parquet`, and `schools.parquet`; `detail_level` is encoded by filename and absent from rows. Contract path template and year range 2021-2025 agree.
- Foreign-key descriptors: PASS — district FK and composite `(district_code, school_code)` school FK match the dimensions.
- Schema hash/version consistency: PASS — contract version remains 1.1.0 with schema hash `81622502995f8e35a6fbeb80d7221969b6141551262052d2e35ccc578bc3bd6e`; the refreshed year range and available years include 2025, and the emitted schema matches the current transform declaration and Parquet.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, 24 passes, zero failures or warnings; its 23:52:35Z timestamp follows the manifest's 23:49:37Z generation.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks passed, including four contract quality SQL checks and composite school FK validation.
- Validator warnings explained: N/A — no warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — this one-metric source has no component or partition-sum invariant; the transform and contract check the applicable one-state-row, unit-range, and later-year zero rules. The shared reader asserts the two 2021 suppression-mask counts.

## Manifest Verification

- Files processed coverage: PASS — all five current XLSX files appear exactly once with the shared directory, single schema era, correct 9 columns, and years from `COHORT YEAR`. The 2025 workbook has one sheet named `2023`, but all 703 data rows say cohort 2025; the reader uses the cohort column and checks the filename.
- Categorical and recode coverage: PASS — no categorical map is applicable. All 2025 rate tokens across the four shared columns are numeric, `NA`, or `TFS`; the Advanced Academic column has 584 numeric, 63 `NA`, and 56 `TFS` cells. No `read_loss` events were recorded.
- Row-count reconciliation: PASS — manifest total bronze = gold = 3,476, with zero filtered rows and unit expansion factor in every year. Physical workbook data rows, unique source keys, and actual gold rows independently agree.
- Metric stats sanity: PASS — 2025 has 584 non-null and 119 null gold values, range 0.5833-1.0, matching source range 58.33-100.00 and markers. Other years' null counts and ranges also match source cells plus the documented 2021 mask.

## Row and Join Accounting

| Year | Bronze rows | State / district / school | Gold rows | Advanced Academic null disposition |
| --- | ---: | --- | ---: | --- |
| 2021 | 688 | 1 / 195 / 492 | 688 | 47 joint all-four-zero rows + 21 lookback-confirmed zero cells |
| 2022 | 690 | 1 / 194 / 495 | 690 | 140 `NA`/`TFS` markers |
| 2023 | 694 | 1 / 195 / 498 | 694 | 130 `NA`/`TFS` markers |
| 2024 | 701 | 1 / 197 / 503 | 701 | 122 `NA`/`TFS` markers |
| 2025 | 703 | 1 / 198 / 504 | 703 | 119 `NA`/`TFS` markers |

- Bronze file/year disposition: PASS — all five current workbooks are processed; no extra data workbook or unexpected gold year exists. The separate bronze structure Markdown is documentation, not an input workbook.
- Filter accounting: N/A — there is no row filter; all source rows remain, including rows with NULL rates. Dropped `SYSTEM NAME` and `SCHOOL NAME` are dimension attributes.
- Join accounting: PASS — the only transform join is the 2022 marker lookup for 2021 masking (`_pathway_completion_shared.py:454-476`). Its 690 lookup keys are unique, 2021 has 688 unique keys, 10 of those lack a 2022 identity, and the left join cannot multiply rows. The unmatched 2021 zero at `721/0391` is preserved as published. For 2025, all 198 district and 504 composite school keys resolve; the dimension tables have no duplicate natural keys.
- Deduplication accounting: PASS — source keys are unique in every workbook, including all 703 keys in 2025. Concatenation is disjoint by cohort year; the defensive dedup at shared module lines 361-375 removes zero rows. All 3,476 natural keys are unique in gold.
- Aggregation/unpivot accounting: N/A — no rows are collapsed, aggregated, or unpivoted. State and district rates are publisher rows, not recomputed from schools. The one-to-one row and value comparison is the applicable reconciliation.

## Reconciliation Checks

- Artifact freshness: PASS — source inventory and SHA-256 hashes match the 2026-10-24 bronze profile; the manifest covers that inventory and 2025 gold is present.
- Contract freshness: PASS — emitted contract includes 2025, agrees with current transform and gold, and has no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2021-2025 in source, manifest, contract, and gold.
- Row preservation: PASS — independent comparison found zero missing gold keys, zero extra gold keys, zero duplicate source or gold keys, and zero value mismatches across all 3,476 Advanced Academic observations, including NULLs.
- Column coverage: PASS — `COHORT YEAR`, `SYSTEM ID`, `SCHOOL ID`, and `ADVANCED ACADEMIC` each have direct gold lineage. The three other independent rate columns feed their sibling topics and the 2021 joint mask; source name columns are correctly absent from this fact.
- Recode accuracy: PASS — `ALL` becomes NULL geography, standard IDs retain/pad digit strings, 7-digit network IDs pass through, `NA`/`TFS` become NULL, and numeric percentages divide by 100. Every observed 2025 token follows one of those paths.
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographics.
- Demographic collision aggregation before dedup (§5): N/A — no demographics.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, district, school, rate.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — absent from all 15 Parquet files.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — the sole measure has the expected `_rate` suffix; unrelated columns are absent.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject column.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one independent measure, no wide subgroup columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 2025 distinct districts and composite school keys resolve; validator passes FKs over all years. Demographic is absent by design.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — natural-key grain, metric unit, and composite school join are coherent; there are no fact categoricals to filter.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — 2025 IDs and numeric types are correct; impossible out-of-range values, unexpected markers, read loss, and null-rate spikes were not observed.

## Spot Checks

### Check 1

- Bronze: `2025 Pathways Graduation Rates.xlsx`, Excel row 704, state `ALL/ALL`, Advanced Academic `99.70`.
- Transform path: shared module lines 286-329 reads `COHORT YEAR=2025`; lines 229-280 null aggregate keys and divide by 100; topic transform lines 141-163 selects and exports the rate.
- Gold: `year=2025/states.parquet`, `(2025, NULL, NULL)`, `0.997`.
- Result: MATCH — published state aggregate preserved and scaled.

### Check 2

- Bronze: 2025 workbook, Excel row 569, Ware County district `748/ALL`, `99.34`.
- Transform path: shared module lines 229-280 and topic selection.
- Gold: `year=2025/districts.parquet`, `(2025, 748, NULL)`, `0.9934` (floating-point representation `0.9934000000000001`).
- Result: MATCH — district aggregate is preserved, not rolled up from schools.

### Check 3

- Bronze: 2025 workbook, Excel row 524, Taliaferro County `731/ALL`, `TFS`.
- Transform path: shared `read_bronze_file` suppression handling, then shared module lines 273-280 and topic selection.
- Gold: `year=2025/districts.parquet`, `(2025, 731, NULL)`, rate NULL; row retained.
- Result: MATCH — suppression has the correct disposition.

### Check 4

- Bronze: 2025 workbook, Excel row 131, Cobb County/Hillgrove `633/0707`, `99.70`; Excel row 645, Mountain Education `7820108/0108`, `58.33`.
- Transform path: shared module lines 229-280 preserves ordinary and 7-digit network IDs and scales rates.
- Gold: `year=2025/schools.parquet` has `0.997` and `0.5833`, respectively, on those exact keys.
- Result: MATCH — both ordinary and network school identities and values trace through.

### Check 5

- Bronze: 2021 workbook, Excel row 60, KidsPeace `622/0112`, all four rates `0`; Excel row 22, Hurricane Transition Academy `609/0392`, Advanced Academic `0` and the same key has `TFS` in 2022.
- Transform path: shared module lines 390-433 applies the joint mask to the first; lines 436-513 applies the unique-key 2022 lookback to the second.
- Gold: both 2021 school rows remain with Advanced Academic NULL. Independent recomputation gives 47 joint rows and 21 additional lookback cells, exactly the manifest counts.
- Result: MATCH — these are cell masks, not row loss. No source rows collapse into a gold row, so no aggregate formula is applicable.

## Notes

- The sibling Fine Arts and World Language gold outputs may still end in 2024 during this staged refresh. This review assesses only Advanced Academic gold; their lag does not affect this topic's source-to-gold match.
- The 2021 zero left at `721/0391` is published as zero and absent from the 2022 lookback. The contract explicitly cautions users about that unresolved historical source encoding; it is not a 2025 refresh defect.
