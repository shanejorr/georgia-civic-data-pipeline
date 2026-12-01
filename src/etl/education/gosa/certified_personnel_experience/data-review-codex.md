# Data Review: certified_personnel_experience

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: The 2011–2025 bronze experience measurements reconcile exactly to gold, including the new 2025 file. The transform emits an inaccurate cross-topic claim about the staff total represented by the experience bands.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: shared certified-personnel bronze → experience transform → ODCS contract → validator → gold. The 2025 refresh received full source-to-gold comparison.
- Artifact freshness: FRESH — all 15 current CSV SHA-256 values match the shared bronze structure report; the manifest includes all 15 files and 2025; transform and shared reader modification times precede the manifest; validation passed after manifest generation.
- Data accuracy: all 744,204 in-scope bronze experience rows, carrying six measurements each for 124,034 entity-year-employee cells, match gold exactly. No missing or extra keys, metric mismatches, duplicate source keys, or duplicate gold keys were found.

## Files Reviewed

- Transform: `src/etl/education/gosa/certified_personnel_experience/transform.py`
- Shared reader and bronze path: `src/etl/education/gosa/_certified_personnel_shared.py`; `data/bronze/education/gosa/certified_personnel/`
- Contract: `contracts/education/certified_personnel_experience.odcs.yaml`
- Bronze files: all 15 `certified_personnel_2011.csv` through `certified_personnel_2025.csv`, with emphasis on `certified_personnel_2025.csv`; actual rows inspected in the 2011 and 2023 schema eras and in 2025.
- Gold files: all 45 `year=2011` through `year=2025` school, district, and state Parquet files under `data/gold/education/certified_personnel_experience/`.
- Manifest: `data/gold/education/certified_personnel_experience/_transform_manifest.json`
- Validation report: `data/gold/education/certified_personnel_experience/_validation.json`
- Dimension evidence: `data/gold/education/_dimensions/{districts,schools}.parquet`; cross-topic comparison: `data/gold/education/certified_personnel_composition/year=2025/states.parquet`.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, shared bronze `bronze-data-structure.md`, domain and data-cleaning standards. Prior review reports were not consulted.

## Contract Verification

- Schema/parquet column match: PASS — all 45 Parquet files have the ten contract properties in the declared order: year, district_code, school_code, employee_type, five band counts, average years. Actual types are Int32, Utf8 keys/categorical, Int64 counts, and Float64 mean.
- Column roles and grain: PASS — `year` + nullable geography FKs + `employee_type` is the natural key; all 124,034 gold keys are unique. The mean is the one declared key metric.
- Metric units and derived quality checks: PASS — five non-negative `count` metrics; the mean in years is unitless with an authored [0, 60] check. All six metrics are required and non-null. The contract has 11 SQL quality checks, including mean/band bounds and three state rows per year.
- Categorical enums: PASS — contract `employee_type` enum matches all three actual gold values and the manifest. Six bronze experience labels map exactly to the six gold metric columns; both manifest recodes have `unmapped_count: 0`.
- Detail levels and layout metadata: PASS — schools, districts, states exist for every year; path template, default detail, year partitioning, `2011-2025` year range, and available years agree with files.
- Foreign-key descriptors: PASS — district FK targets `district_code`; school FK targets the composite `(district_code, school_code)` schools key. The 2025 gold has 233 distinct district keys and 2,791 distinct school pairs, with no unmatched dimension keys; both dimension keys are unique.
- Schema hash/version consistency: PASS — version remains 1.0.0 and the schema hash `167aeba533a2e79b1a38b4cd634e78b1061d882e30468b2bbdca88851e14dbae` is unchanged from the prior contract; adding 2025 changed coverage, not schema.
- Authored description of experience-band total: FAIL — the contract says the five bands rebuild the entity's staff total and identifies the sibling composition total as the mean's denominator. The source's 2025 state rows show different totals across measure families (Fix 1).

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-25T00:52:22.080248+00:00`; validation timestamp `2026-10-25T00:52:22.152617+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passes, zero failures, zero warnings; `contract_parquet_schema`, `grain_uniqueness`, all 11 quality SQL checks, `foreign_keys`, and `canonical_vocabulary` pass.
- Validator warnings explained: N/A — none reported.
- §15b quality-check coverage (cross-column invariants authored): PASS — non-null grid, mean within band-implied bounds, and exactly three state employee rows per year are enforced. The source does not support an equality check between experience bands and sibling characteristic totals; the contract prose must reflect that limit.

## Manifest Verification

- Files processed coverage: PASS — all 15 current CSVs, 2011–2025, appear once with correct year, era, columns, and row count. The 2025 file has 228,285 rows, 11 expected columns, and the `era_1_2023_2025_rpt_name` label. All 15 SHA-256 checksums match the bronze profile.
- Categorical and recode coverage: PASS — source employee types are Administrators, PK-12 Teachers, and Support Personnel, mapping to the three declared snake_case values. The six experience labels `< 1`, `1-10`, `11-20`, `21-30`, `> 30`, `Average` map to the six named metrics. Source distinct values, manifest, and gold agree; no fallbacks occur.
- Row-count reconciliation: PASS — manifest totals 3,348,918 bronze, 2,604,714 explicitly filtered as other measure families, 744,204 experience rows, and 124,034 gold rows. Its `total_filtered` includes the 620,170 rows collapsed by the 6-to-1 pivot; this is a reshape, not discarded measurements. Per-year manifest and actual file counts match.
- Metric stats sanity: PASS — 2025 has 8,455 non-null values in each metric, no metric nulls, integral band counts, non-negative ranges, and mean range 0–51 years. Actual 2025 Parquet statistics match the manifest. No unacknowledged `read_loss` event exists.

## Row and Join Accounting

Every source file has 27 unique measure labels per geography/employee cell: 17 composition, 6 experience, and 4 compensation. The full 27-label key is unique in all 15 files. The six experience labels are complete and unique per cell in every file. The five band values remain source values; the published mean is carried through, not recomputed.

| Year | Bronze rows | Other-family rows | Experience rows | Gold rows | Schools | Districts | States |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2011 | 220,347 | 171,381 | 48,966 | 8,161 | 7,618 | 540 | 3 |
| 2012 | 220,725 | 171,675 | 49,050 | 8,175 | 7,599 | 573 | 3 |
| 2013 | 217,566 | 169,218 | 48,348 | 8,058 | 7,466 | 589 | 3 |
| 2014 | 218,160 | 169,680 | 48,480 | 8,080 | 7,486 | 591 | 3 |
| 2015 | 220,833 | 171,759 | 49,074 | 8,179 | 7,586 | 590 | 3 |
| 2016 | 221,130 | 171,990 | 49,140 | 8,190 | 7,580 | 607 | 3 |
| 2017 | 222,021 | 172,683 | 49,338 | 8,223 | 7,605 | 615 | 3 |
| 2018 | 222,966 | 173,418 | 49,548 | 8,258 | 7,640 | 615 | 3 |
| 2019 | 223,425 | 173,775 | 49,650 | 8,275 | 7,647 | 625 | 3 |
| 2020 | 224,127 | 174,321 | 49,806 | 8,301 | 7,664 | 634 | 3 |
| 2021 | 225,315 | 175,245 | 50,070 | 8,345 | 7,691 | 651 | 3 |
| 2022 | 226,638 | 176,274 | 50,364 | 8,394 | 7,732 | 659 | 3 |
| 2023 | 227,583 | 177,009 | 50,574 | 8,429 | 7,757 | 669 | 3 |
| 2024 | 229,797 | 178,731 | 51,066 | 8,511 | 7,816 | 692 | 3 |
| **2025** | **228,285** | **177,555** | **50,730** | **8,455** | **7,847** | **605** | **3** |

- Bronze file/year disposition: PASS — each file has one `LONG_SCHOOL_YEAR` agreeing with its filename's ending year; no year is omitted or fabricated. The old nine-column era covers 2011–2022; the 11-column era covers 2023–2025. `#RPT_NAME` is the expected constant. The 26,541 `GRADES_SERVED_DESC = N/A` rows in 2025 concern a dimension-only attribute, which the reader excludes.
- Filter accounting: PASS — in 2025, the 177,555 out-of-family rows are 21 labels × 8,455 cells. For example, 2025 state teachers' `Positions / Average Annual Salary = 71558.37` (source row 228243) belongs to compensation and correctly has no experience-column destination. All seven source families are known to the shared reader.
- Join accounting: N/A — this transform performs no joins. As a separate FK check, 2025 district and composite school keys match unique dimension keys with zero unmatched keys, and the validator reports zero FK failures over all years.
- Deduplication accounting: PASS — source `(year, district, school, employee type, measure label)` has no duplicates in any file; the post-pivot natural key likewise has no duplicates. Defensive deduplication removed zero rows. Files cover disjoint years, so there is no overlap winner to recompute.
- Aggregation/unpivot accounting: PASS — each complete six-row experience group pivots to one gold row, without arithmetic aggregation. For 2025 state teachers, the five published band counts 7,086 + 46,261 + 38,162 + 28,249 + 5,224 sum to 124,982 in the resulting gold row, and published `Average = 13.82` remains 13.82. This recomputes the one collapsed-row case and demonstrates all six source values survived.
- 2025 detail/major-category accounting: schools have 2,686 administrator, 2,491 teacher, and 2,670 support rows; districts have 203, 203, and 199; states have one each. The 30 districts with school but no district rows are absent from the 2025 bronze district aggregates and are not fabricated in gold; the contract identifies this coverage limit.

## Reconciliation Checks

- Artifact freshness: PASS — file inventory and checksums match the bronze profile; manifest, validation, contract, and gold all cover 2011–2025.
- Contract freshness: PASS — contract was emitted after the current transform; schema, layout, year range, and hash agree with gold. No `_metadata.json` is used.
- Year coverage: PASS — exactly 2011–2025, one CSV per year and three populated detail files per year.
- Row preservation: PASS — direct source-to-gold joins found zero unmatched source groups, zero extra gold groups, and zero differing metric values over all 744,204 experience source rows.
- Column coverage: PASS — `LONG_SCHOOL_YEAR` → year; district/school codes → nullable geography keys; `EMPLOYEE_TYPE` → employee_type; six `Years Experience / DATA_SUB_CATEGORY` labels and `MEASURE` → six metric columns. Names, report name, and grades served are source or dimension metadata; 21 other labels belong to the two sibling topics.
- Recode accuracy: PASS — all employee and experience-label map entries are exact; `ALL` geography sentinels become NULL at the correct detail; IDs retain string formatting and leading zeros.
- Asian-family demographic recodes (§5b): N/A — this fact has no demographic column. Race/Ethnicity source rows are assigned to the composition sibling and are explicitly filtered here.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows in this topic.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization in this topic.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, two geography keys, employee_type, five counts, mean.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — count metrics use `num_staff_*`; the experience mean uses `avg_years_experience`.
- Shared categorical utilities (§10a): N/A — no grade_level or academic subject column.
- Tidy long format (§9): PASS — employee_type is the row categorical; the six numeric columns are one experience measure family, not demographic or year columns.
- FK keys present in dimension tables (§13): PASS — no unmatched district or `(district_code, school_code)` pairs; composite school key audited.
- Contract-driven API semantics: FAIL — schema and filters are coherent, but contract descriptions imply the experience-band sum equals a sibling staff total and name that sibling total as the average's denominator; 2025 source values refute that interpretation (Fix 1).
- Standards compliance (remaining §1–§16): PASS for gold values, keys, detail-level nulling, no suppression, metric scale, manifest, and export layout. The semantic description failure is separately identified above.

## Spot Checks

### Check 1 — earliest schema era and leading-zero school key

- Bronze: `certified_personnel_2011.csv`, rows 71–76, district `601`, school `0103`, `PK-12 Teachers`, `Years Experience`: 1-10=13, 11-20=23, 21-30=21, <1=0, >30=4, Average=16.87.
- Transform path: shared `_transform_file` maps employee type and preserves the string school code; `filter_and_pivot` maps six labels into metric columns.
- Gold: `year=2011/schools.parquet`, (`601`,`0103`,`pk_12_teachers`) has 13, 23, 21, 0, 4, and 16.87 in the corresponding six columns.
- Result: MATCH — six source rows reshaped to one, including a real zero and preserved leading zero.

### Check 2 — 2023 schema era and district aggregate

- Bronze: `certified_personnel_2023.csv`, rows 73613–73618, district `644`, school `ALL`, `Administrators`: band counts 5, 26, 139, 280, 64; Average=22.97.
- Transform path: shared reader converts the school `ALL` sentinel to NULL and classifies district detail; the pivot places each measurement in its own metric.
- Gold: `year=2023/districts.parquet`, (`644`,NULL,`administrators`) has exactly those six values.
- Result: MATCH — district row preserved, not rebuilt from schools.

### Check 3 — new 2025 state aggregate and six-to-one pivot

- Bronze: `certified_personnel_2025.csv`, rows 228275–228280, district/school `ALL`/`ALL`, `PK-12 Teachers`: <1=7,086; 1-10=46,261; 11-20=38,162; 21-30=28,249; >30=5,224; Average=13.82.
- Transform path: shared reader nulls both geography keys, recodes employee type, then `filter_and_pivot` maps all six labels without averaging or summing the mean.
- Gold: `year=2025/states.parquet`, (NULL,NULL,`pk_12_teachers`) has exactly these counts and 13.82; the five counts sum to 124,982.
- Result: MATCH — complete source-to-gold value trace and collapsed-row recomputation.

### Check 4 — new-year extreme but valid mean

- Bronze: `certified_personnel_2025.csv`, rows 200498–200503, district `756`, school `8010`, Support Personnel: band counts 0,0,0,0,1 and Average=51.
- Transform path: numeric cast, band-integrality assertion, pivot, and authored [0,60] mean quality check preserve the source value.
- Gold: `year=2025/schools.parquet`, (`756`,`8010`,`support_personnel`) has the same five counts and mean 51.0.
- Result: MATCH — the extreme value is source-backed and possible, so NULLing it would be wrong.

## Required Fixes

### Fix 1: Correct the claimed relationship between experience bands and sibling staff totals

- **Severity**: MEDIUM
- **Issue**: The emitted descriptions say the five experience-band counts rebuild an entity's total certified-personnel roster and that the mean's staff-count denominator is published in `certified_personnel_composition`. For state rows, the source families can have different totals. This language can cause consumers to use a sibling characteristic total as the denominator for the mean or treat the band sum as an interchangeable overall staff count.
- **Evidence**: In `data/bronze/education/gosa/certified_personnel/certified_personnel_2025.csv`, state PK-12 teachers' six Years Experience rows (source rows 228275–228280) yield band sum **124,982** and mean 13.82; Gender Female 98,828 + Male 26,059 (rows 228229–228230) yields **124,887**; Certified Personnel Professional 117,550 + Provisional 7,460 (rows 228223–228224) yields **125,010**. The experience gold state row preserves 124,982; the composition gold state rows preserve the other source totals. Thus the transform's `_band_description` claim that within-row band sum rebuilds the entity's staff total, and the mean description's identification of that total in the sibling topic, are not source-supported. The discrepancy also exists in earlier state rows, so it is not a 2025-only arithmetic error.
- **Location**: `src/etl/education/gosa/certified_personnel_experience/transform.py:476-478,646-649,669-672,724-726,747-750` (also the module-level explanation at lines 53–56).
- **Suggested fix**: Change the authored descriptions, limitations/usage, and notes in `transform.py` to say the five bands sum to the count **reported in experience bands for that row**. Do not call that sum the interchangeable certified-personnel total or identify a sibling composition total as the published denominator of `avg_years_experience`. State that source totals across measure families can differ, especially at state level. Re-emit the contract through the transform and retain the published metric values.

## Notes

- This is a read-only audit. No transform, bronze, gold, contract, validation, or utility file was changed.
- The source publishes the mean directly; its individual-level arithmetic cannot be independently recomputed from the five bands. The [0,60] range and band-implied lower/upper bounds pass for the current gold, while every published mean was independently compared with its source cell.
- The known 2025 gap of 30 district aggregate rows is a source coverage limit, not a transform loss. The gold correctly omits those district rows while retaining their school rows and all three state employee rows.
