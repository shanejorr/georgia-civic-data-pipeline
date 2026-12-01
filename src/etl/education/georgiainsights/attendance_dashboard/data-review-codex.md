# Data Review: attendance_dashboard

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The revised 2025 and new 2026 workbooks, and all seven earlier workbooks, reconcile to current gold by natural key and every metric. The only excluded source rows are documented, overlapping grade-band roll-ups.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, with priority on 2025 and 2026
- Artifact freshness: FRESH — all nine workbook SHA-256 hashes match the bronze profile; the manifest was generated at 2026-10-25 15:08:56 UTC and passing validation at 15:10:30 UTC. Both follow the current 2025/2026 inputs. The contract and manifest were emitted in the same transform run.
- Independent accounting: all 439,640 kept bronze rows were matched one-to-one to gold by `(year, district_code, school_code, demographic)`; all four metric columns matched on every row, including NULLs. There were no unmatched keys or metric differences.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/attendance_dashboard/transform.py`
- Contract: `contracts/education/attendance_dashboard.odcs.yaml`
- Bronze files: all nine `Attendance Dashboard Data - YYYY.xlsx` workbooks, 2018-2026; all three data sheets in each; the `Read Me` sheets in 2018, 2025 and 2026 were also inspected directly for the metric definitions and `TFS` acronym, and are excluded by code.
- Gold files: all 27 Parquet files under `data/gold/education/attendance_dashboard/year=2018/` through `year=2026/` (`districts.parquet`, `schools.parquet`, `states.parquet` per year)
- Manifest: `data/gold/education/attendance_dashboard/_transform_manifest.json`
- Validation report: `data/gold/education/attendance_dashboard/_validation.json`
- Supporting docs: `data/bronze/education/georgiainsights/attendance_dashboard/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, repo ETL and data-cleaning standards, education domain conventions. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — each of 27 files has exactly the contract's eight properties in order: `year`, `district_code`, `school_code`, `demographic`, `num_students`, `chronically_absent_rate`, `average_daily_absenteeism_rate`, `average_daily_attendance_rate`.
- Column roles and grain: PASS — year, composite geography FKs, demographic FK, and four metrics match the transform declaration. The natural key is year plus the two nullable geography keys plus demographic; no duplicate key occurs in bronze before dedup or gold after it.
- Metric units and derived quality checks: PASS — `num_students` is a nonnegative count and the three rates are bounded proportions on the source's native 0-1 scale. The key metric is `chronically_absent_rate`, with `num_students` as denominator. Contract quality SQL covers units and the authored enrollment partitions, subset bound, daily-rate complement, suppression co-nullity, and non-null enrollment.
- Categorical enums: PASS — the 29 observed, kept bronze labels map one-to-one to 29 gold demographic values. The contract enum, manifest `gold_values_produced`, actual gold distinct values, and demographics dimension agree. `military_connected` begins in 2025; `asian_pacific_islander` is combined as explicitly labeled by the source.
- Detail levels and layout metadata: PASS — schools, districts, states are present for every year; geography nulling, default detail, partition column, path template, available years, and `2018-2026` year range agree with the files.
- Foreign-key descriptors: PASS — school joins on `(district_code, school_code)`, district on `district_code`, and demographic on `demographic`. For 2025 and 2026, the dimension keys are unique and all 234/236 district, 2,301/2,293 school, and 29 demographic fact keys resolve. Generic validation passes FKs over all years.
- Schema hash/version consistency: PASS — contract version `1.1.0` reflects the added demographic enum value; contract schema hash is `4b379ac610234c777b534ff24fbd947e5fdc4a1f89437d4e5cc555db38753f5c`. The contract was emitted from the current transform with current gold, and the validator accepted every Parquet schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 2026-10-25 15:10:30 UTC follows manifest generation at 15:08:56 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 pass, 0 fail, 0 warning; all 14 contract SQL checks pass.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — the transform authors eight checks for gender, race, disability and grade enrollment partitions; special-population enrollment bounds; attendance/absenteeism complement; all-or-nothing rate suppression; and non-null enrollment.

## Manifest Verification

- Files processed coverage: PASS — the nine current workbook names, years, 11 headers and source row counts appear in `files_processed`; SHA-256 checks match the profile for all nine. The only other bronze file is the profile. The manifest contains no read-loss events; the three Excel sheets are read in full for each file.
- Categorical and recode coverage: PASS — all 29 kept source labels appear in `bronze_values_seen` and `map_used`, including `Military Connected Students` -> `military_connected`; `unmapped_count` is 0. The three `Grade Bands` labels are excluded before mapping and separately accounted for. There is no fallback or `unknown` gold category.
- Row-count reconciliation: PASS — 445,976 data-sheet rows = 439,640 gold rows + 6,336 grade-band roll-up rows. The latter are 3,177 in 2025 and 3,159 in 2026, both recorded under `grade_band_rollup_of_single_grades`; all other years have no filter loss.
- Metric stats sanity: PASS — manifest final-frame counts and ranges match gold. The 2025/2026 rate NULL counts are 8,102/8,060 per rate, exactly the kept bronze `TFS` rows. The rates remain in [0, 1]; `num_students` has no NULLs.

## Row and Join Accounting

| Year | Bronze rows | Excluded bands | Gold state | Gold district | Gold school | Gold total |
|---:|---:|---:|---:|---:|---:|---:|
| 2018 | 47,870 | 0 | 28 | 5,605 | 42,237 | 47,870 |
| 2019 | 47,953 | 0 | 28 | 5,610 | 42,315 | 47,953 |
| 2020 | 47,970 | 0 | 28 | 5,666 | 42,276 | 47,970 |
| 2021 | 48,073 | 0 | 28 | 5,759 | 42,286 | 48,073 |
| 2022 | 48,398 | 0 | 28 | 5,806 | 42,564 | 48,398 |
| 2023 | 48,623 | 0 | 28 | 5,890 | 42,705 | 48,623 |
| 2024 | 48,948 | 0 | 28 | 6,019 | 42,901 | 48,948 |
| 2025 | 54,140 | 3,177 | 29 | 6,205 | 44,729 | 50,963 |
| 2026 | 54,001 | 3,159 | 29 | 6,254 | 44,559 | 50,842 |

- Bronze file/year disposition: PASS — all three data sheets per workbook are concatenated; the metadata sheet is intentionally excluded. Source `Group` counts in 2025 and 2026 reconcile by major family: `All` 2,536/2,530; single `Grade Level` 14,143/14,139; `Grade Bands` 3,177/3,159 (excluded); `Military Connected Students` 1,962/1,942; the remaining subgroup families are preserved. Every kept source row has exactly one gold match.
- Filter accounting: PASS — 2025 bands are 3 state + 643 district + 2,531 school rows; 2026 bands are 3 + 648 + 2,508. Every excluded band's enrollment equals the sum of its constituent single-grade rows at the same entity; the band keys and member-grade keys match exactly in both years. The filtered rows would overlap the retained grade demographic partition.
- Join accounting: N/A — the transform performs no join or lookup. The separate FK check above verifies downstream dimension joins have unique right-side keys and no unmatched fact keys.
- Deduplication accounting: PASS — no duplicate `(year, district_code, school_code, demographic)` group exists in any source year before dedup; none exists in gold. The documented defensive `num_students` tie-break discarded zero rows.
- Aggregation/unpivot accounting: N/A — three parallel source sheets are concatenated without reshaping or aggregation. The source-published state and district rows are preserved, not computed from schools. Excluded grade bands were independently recomputed from single-grade enrollment; see Spot Checks.

## Reconciliation Checks

- Artifact freshness: PASS — all nine source checksums match the 2026-10-25 profile; the manifest and validation are newer than the revised 2025 and new 2026 workbooks.
- Contract freshness: PASS — contract version, properties, enums, layout and year range reflect the current transform and gold; there is no `_metadata.json` dependency.
- Year coverage: PASS — 2018-2026, no gaps or extra years; 27 expected gold files and no unexpected Parquet files.
- Row preservation: PASS — full outer joins between independently normalized bronze and gold show 0 bronze-only and 0 gold-only keys across 439,640 kept rows; all four values match on every row, including suppression NULLs.
- Column coverage: PASS — the four source measures, year, two geographic IDs and subgroup have direct lineage through `COLUMN_RENAME` and `_transform_year`; `System Name` and `School Name` are dimension attributes, while `Group` is only needed to identify the excluded grade bands and is otherwise implied by subgroup. `detail_level` is derived from source ID sentinels and removed from Parquet as intended.
- Recode accuracy: PASS — all observed kept subgroup values are mapped, with the military spelling remap applied before the shared demographic normalizer; ID zero-padding and `All` -> NULL match source semantics. No source numeric value is default-filled or rescaled.
- Asian-family demographic recodes (§5b): PASS — the actual source label is `Asian/Pacific Islander`; gold has only `asian_pacific_islander`, never split Asian or Pacific Islander rows.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — six race buckets and the gender/disability/grade partitions sum exactly to each entity's `all` enrollment; overlapping grade bands are excluded. Special-population rows are subset indicators, as described in the contract.
- Demographic collision aggregation before dedup (§5): N/A — 29 distinct kept source subgroup labels map to 29 distinct canonical values; no collision or duplicate pre-dedup key was found.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified in Parquet and contract.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appear in any fact Parquet file.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — `num_students` and the three rate names follow the applicable vocabulary; grade is intentionally encoded as a demographic slice under the education domain rule.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — this topic has neither a `grade_level` nor a `subject` column.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — demographic values are rows; each metric column represents one measure.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — generic validator passes all years; independent 2025/2026 checks find zero unmatched composite school, district or demographic keys and zero duplicate dimension keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the contract's demographic enum, key metric, natural grain and composite school FK agree with actual gold.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs retain leading zeros as strings; year/count/rates use Int32/Int64/Float64; `TFS` becomes NULL; geography nulling follows education rules; no impossible metric values or unexplained row loss was found.

## Spot Checks

### Check 1 — earliest source era and aggregate geography

- Bronze: 2018 workbook, `All Students`, `System ID=All`, `School ID=All`, `Subgroup=All`: 1,777,720 students, chronic rate 0.120, daily absenteeism 0.049, daily attendance 0.951.
- Transform path: `transform.py:289-321` reads the sheet; `transform.py:379-480` derives state detail and NULL geography, maps `All` to `all`, and preserves metrics.
- Gold: `year=2018/states.parquet`, `(NULL, NULL, all)` has 1,777,720, 0.120, 0.049, 0.951.
- Result: MATCH — one preserved source aggregate row.

### Check 2 — revised 2025 military subgroup

- Bronze: revised 2025 workbook, `Subgroups`, `System ID=All`, `School ID=All`, `Subgroup=Military Connected Students`: 36,299 students and rates 0.137, 0.054, 0.946.
- Transform path: `transform.py:202-206` remaps the spelling, and `transform.py:457-475` applies the shared demographic alias.
- Gold: `year=2025/states.parquet`, `(NULL, NULL, military_connected)` has 36,299 and the same three rates; all 1,962 military rows match bronze one-to-one.
- Result: MATCH — recoded and preserved.

### Check 3 — 2025 suppression and school-code padding

- Bronze: revised 2025 workbook, `Subgroups`, `System ID=755`, `School ID=206`, `Subgroup=Black`: 5 students; all three rates are `TFS`.
- Transform path: `transform.py:428-451` pads the school ID and casts suppressed rates to NULL.
- Gold: `year=2025/schools.parquet`, `(755, 0206, black)` has 5 students and three NULL rates.
- Result: MATCH — preserved denominator and correctly suppressed rates.

### Check 4 — new 2026 combined race and suppression

- Bronze: 2026 workbook, `Subgroups`, `System ID=741`, `School ID=187`, `Subgroup=Asian/Pacific Islander`: 5 students; all three rates are `TFS`.
- Transform path: `transform.py:428-475` pads the school ID, maps the combined source label and nulls suppressed rates.
- Gold: `year=2026/schools.parquet`, `(741, 0187, asian_pacific_islander)` has 5 students and three NULL rates.
- Result: MATCH — correct combined-race key and suppression.

### Check 5 — new 2026 grade and scale

- Bronze: 2026 workbook, `Grade Level`, `System ID=761`, `School ID=213`, `Subgroup=Kindergarten`: 112 students and rates 0.223, 0.068, 0.932.
- Transform path: `transform.py:428-480` pads the school ID, maps the grade into demographic, and casts the rates without rescaling.
- Gold: `year=2026/schools.parquet`, `(761, 0213, kindergarten)` has 112 and the same three rates.
- Result: MATCH — correct grade encoding and rate scale.

### Check 6 — grade-band filter and recomputation

- Bronze: 2026 state `Grades K-5` band has 760,379 students and chronic rate 0.135. The same state's kindergarten and Grades 1-5 rows sum to 760,379; their enrollment-weighted chronic rate is 0.134908, which rounds to the published band rate. In 2025 the corresponding band has 778,386 students and rate 0.153; the six grades sum to 778,386 and yield 0.152499 from their separately rounded rates, within 0.000501 of the published band rate. Every 2025/2026 band enrollment was checked against its member-grade sum with zero differences.
- Transform path: `transform.py:341-371` records and filters `Group=Grade Bands` before demographic normalization.
- Gold: the 13 single-grade rows remain at state level in each year; no grade-band demographic row is emitted. The band is therefore intentionally filtered, not a missing keyed observation.
- Result: MATCH — exclusion follows the explicit no-overlapping-grade rule, and both published bands are traceable to kept rows.

## Needs Follow-up

- The topic remains marked approved in `topic-status.yaml`, but its stored approved gold SHA-256 (`e775f9c6…`) differs from the refreshed current gold (`13839f89…`). This is expected from the 2025/2026 refresh. After accepting the refresh, re-approve the topic to capture the new baseline; this is an approval-state step, not a transform accuracy fix.

## Notes

- The prior 2025 workbook copy is no longer in the current bronze directory, so the claim that its earlier 49,001 rows were unchanged in the revision was not independently retested. Every row in the current revised 2025 workbook was reconciled directly to current gold.
- No transform join, row aggregation, unpivot, or actual deduplication occurred. The only collapsed-data formula relevant to source-row disposition is the independently checked grade-band roll-up used to justify filtering.
