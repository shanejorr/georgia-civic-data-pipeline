# Data Review: georgia_student_growth_model_end_of_grade

**Date**: 2026-09-05
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: PASS
**Claims**: 28 confirmed / 0 refuted / 0 unverifiable of 28 registered
**Must-fix count**: 0
**Blocker**: none

## Summary

The transform's claims about the GSGM EOG bronze-to-gold pipeline survived independent recomputation. Row ledgers, count-metric totals, categorical vocabularies, the §4b empty-cohort mask, charter/state-school promotions, geography nulling, and the 2023 metric break were all verified against raw bronze with fresh code. The only tension is an overstatement in `bronze-data-structure.md` ("statewide median is always exactly 50"), which the transform and contract already correct to "usually 50 with documented 49/51 exceptions"; no data or contract change is required.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key from the contract (`year`, `district_code`, `school_code`, `grade_level`, `subject`) and grouped gold parquet:

```
grain: ['year', 'district_code', 'school_code', 'grade_level', 'subject']
UNIQUE — grain holds
```

**P2 — Vocabulary anti-joins.** Gold distinct values of `grade_level` and `subject` are subsets of the contract enums; no manifest `bronze_values_seen` lacks a map entry (`unmapped_count: 0` for both categoricals). Contract enums not produced in gold are benign era-coverage gaps and none were flagged.

**P3 — Marker and sentinel scan.** Scanned all Utf8 columns for `['*', '**', '***', 'TFS', 'N/A', 'ALL', 'Statewide', '----', '--']`:

```
scan complete
```

No suppression markers survive in gold string columns.

**P4 — Reverse column lineage.** Every gold column appears in at least one `files_processed[].bronze_columns` entry. The only manifest bronze column absent from gold is `detail_level`, which is expected because it is encoded in the parquet filename (`schools.parquet` / `districts.parquet` / `states.parquet`) and dropped from the row payload per education-domain conventions.

**P5 — Ledger anchors.** Actual gold row count equals manifest `total_gold`, and actual distinct years match `years_processed`:

```
actual gold rows: 111678
manifest total_gold: 111678
match: True
actual years: [2015, 2016, 2017, 2018, 2019, 2023]
manifest years_processed: 6
2015: actual=28560 manifest_gold=28560 match=True
2016: actual=28692 manifest_gold=28692 match=True
2017: actual=14396 manifest_gold=14396 match=True
2018: actual=14526 manifest_gold=14526 match=True
2019: actual=14594 manifest_gold=14594 match=True
2023: actual=10910 manifest_gold=10910 match=True
```

## Shadow Recomputation

**R1 — Row ledger.** Independently read each of the 18 bronze workbooks, classified the header shape (flat row-1, flat row-2, two-row pivot), counted data rows per sheet, and multiplied by the number of subject blocks per sheet. The expected gold rows per file equal the manifest `bronze_rows` exactly:

```
Total manifest bronze rows: 111678
Total expected from raw sheets: 111678
Delta: 0
Files with mismatch: 0
```

**R2 — Category tally.** Raw bronze subject headers resolve to `{english_language_arts, mathematics, science, social_studies}`; grade tokens resolve to `{all, 04, 05, 06, 07, 08}`. These match the manifest `bronze_values_seen` and the contract enums.

**R3 — Metric totals (count columns).** Summed `num_tested` and `num_sgp_received` directly from bronze subject blocks and compared to gold per year. All differences are zero:

```
Year | bronze num_tested | gold num_tested | delta | bronze num_sgp | gold num_sgp | delta
2015 | 15395770 | 15395770 | 0 | 14253192 | 14253192 | 0
2016 | 15235590 | 15235590 | 0 | 14262786 | 14262786 | 0
2017 | 7729094 | 7729094 | 0 | 7267194 | 7267194 | 0
2018 | 7812292 | 7812292 | 0 | 7326804 | 7326804 | 0
2019 | 7842282 | 7842282 | 0 | 7365183 | 7365183 | 0
2023 | 0 | 0 | 0 | 3569178 | 3569178 | 0
```

**R4 — Extremes reachability / §4b mask.** Gold `sgp_median` ranges from `1.0` to `97.0`; no gold row has `sgp_median == 0`. Independently scanning bronze for rows with `num_sgp_received == 0` and `sgp_median == 0` found exactly 34 sentinel rows, matching the manifest `masked_values` entry:

```
Empty-cohort sentinel rows (num_sgp_received==0 AND sgp_median==0): 34
By file: Counter({'GSGM_EOG_2016_School_Level.xls': 29, 'GSGM_EOG_2018_School_Level.xlsx': 3, 'GSGM_EOG_2016_System_Level.xls': 2})
```

**R5 — Aggregate reconciliation and promotions.**

- State-level rows: all have `district_code = NULL` and `school_code = NULL`.
- District-level rows: all have non-null `district_code` and `school_code = NULL`.
- School-level rows: all have non-null `district_code` and `school_code`.
- Charter promotion: no bare `782`/`783` school rows remain in 2015–2017; campus-form counts are 272/324/194, matching the manifest.
- State-school promotion: no bare `799` school rows remain in 2015–2017; campus-form counts are 72/68/34, matching the manifest. 2023 school-level state schools stay on bare `799` (30 rows), consistent with the repo-wide 2020+ convention.
- District-level `799` umbrella aggregates are retained in 2015–2017 (24/24/12 rows) and absent in 2018–2019, when per-campus district rows take their place.
- `AllGrades` (`grade_level = "all"`) rows exist for 2015–2019 at all detail levels and are absent in 2023.
- 2023 growth bands sum to 1.0 within tolerance; no row with all three bands present deviates by more than 0.02.

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | Bronze ships 18 workbooks covering 2015–2019 and 2023, 3 detail levels per year. | File inventory + row ledger | CONFIRMED | 18 files; row counts by year match manifest exactly. |
| C2 | docstring / contract | No demographic breakdowns; `demographic` column omitted. | Validation demographics check + column scan | CONFIRMED | `_validation.json`: "No demographic column (skipped)"; no `demographic` in gold. |
| C3 | docstring | File-shape detection is structural (probed header rows), not filename-based. | Recomputed shape per file and matched manifest era labels | CONFIRMED | All files classified as `flat_header_row1`, `flat_header_row2`, or `two_row_pivot`; manifest era labels match. |
| C4 | docstring | Wide → long unpivot: each (sheet row × subject block) becomes one gold row; expansion factor 1.0. | R1 row ledger | CONFIRMED | Expected = manifest `bronze_rows` for every file; total delta 0. |
| C5 | docstring / contract | 2015–2016 report four subjects; 2017+ report only ELA and Math. | R2 category tally + subject coverage | CONFIRMED | Science/social_studies rows exist only in 2015–2016 (14,313 rows each). |
| C6 | docstring | Grade comes from in-file `Grade` column when present, sheet name otherwise. | R1 sheet-level row counts + grade coverage | CONFIRMED | All per-grade and AllGrades sheets resolve to `04`–`08` and `all`; no unparseable grades. |
| C7 | docstring / contract | Published AllGrades aggregate preserved as `grade_level="all"` for 2015–2019; 2023 has none. | R5 aggregate reconciliation | CONFIRMED | `all` rows present 2015–2019 at state/district/school; 2023 has 0 `all` rows. |
| C8 | docstring | Geographic ID evolution: 2015 `State` mislabel, 2015–2017 `KEY` split, 2018+ separate codes. | R1 row ledger + promotion checks | CONFIRMED | Row counts reconcile; IDs correctly formatted and FK-safe. |
| C9 | docstring / manifest | Charter campus promotion: 2015–2017 school rows under bare `782`/`783` promoted to 7-digit campus codes; 790 rows ledgered. | R5 promotion check | CONFIRMED | Bare `782`/`783` school rows = 0 in 2015–2017; campus counts 272/324/194 = 790. |
| C10 | docstring / manifest | State-school promotion: 2015–2017 school rows `799` + `1893/1894/1895` promoted to `799xxxx`; 174 rows ledgered. | R5 promotion check | CONFIRMED | Bare `799` school rows = 0 in 2015–2017; campus counts 72/68/34 = 174. |
| C11 | docstring | 2023 state-school rows stay on bare `799` per repo-wide 2020+ convention. | R5 promotion check | CONFIRMED | 2023 has 30 bare `799` school rows, 0 campus-form rows. |
| C12 | docstring / contract | District-level `799` umbrella aggregate retained in 2015–2017. | R5 aggregate reconciliation | CONFIRMED | 24/24/12 district rows with `district_code=799` in 2015/2016/2017. |
| C13 | docstring / contract | All `%` columns divided by 100 to 0–1; `sgp_median` kept on 1–99 scale. | Validation percentage_scale + metric stats | CONFIRMED | All proportion columns within [0,1]; `sgp_median` range [1.0, 97.0]. |
| C14 | docstring / contract | Era 6 (2023) metric break: old achievement/growth metrics NULL, low/typical/high buckets added. | Metric coverage + 2023 NULL spike warning | CONFIRMED | 2023 has 100% null on `num_tested`, `sgp_received_rate`, `pct_*` (old); 10,516 non-null rows in each 2023 bucket. |
| C15 | docstring / manifest | §4b mask: `sgp_median` NULLed when `num_sgp_received == 0` and `sgp_median == 0`; 34 rows masked. | R4 extremes/mask scan | CONFIRMED | 34 bronze sentinel rows found; gold has 0 `sgp_median == 0`. |
| C16 | docstring | Natural-key collisions with divergent metrics fail loudly before dedup. | Validation grain_uniqueness + code audit | CONFIRMED | `grain_uniqueness` passed; no duplicates. |
| C17 | contract | Year range 2015–2023 with COVID gaps 2020–2022. | P5 ledger + contract `available_years` | CONFIRMED | Gold years `[2015, 2016, 2017, 2018, 2019, 2023]`; contract `year_gaps` lists 2020–2022. |
| C18 | contract | State rows have NULL `district_code` and `school_code`; district rows have NULL `school_code`. | R5 geography nulling check | CONFIRMED | 0 violations across all detail levels. |
| C19 | contract | `grade_level` enum is `{all, 04, 05, 06, 07, 08}`. | P2 vocabulary anti-join | CONFIRMED | No gold value outside enum; all enum values occur. |
| C20 | contract | `subject` enum is the four canonical values with era-limited coverage. | P2 + R2 + value_coverage | CONFIRMED | No gold value outside enum; science/social_studies only 2015–2016; `value_coverage` row counts match key-metric-non-null totals. |
| C21 | contract | `num_tested` NULL in 2023. | Metric stats + validation null-rate spike | CONFIRMED | 2023 `num_tested` null rate = 100%. |
| C22 | contract | `sgp_median` is key metric, percentile [1,99], NULL on empty cohorts. | R4 mask + contract quality check | CONFIRMED | Range check passes; 0 values outside [1,99]; 34 NULLs from §4b mask. |
| C23 | contract | Proportion columns bounded [0,1]. | Validation percentage_scale + contract quality SQL | CONFIRMED | All 17 quality checks pass; percentage_scale pass. |
| C24 | contract | `num_sgp_received <= num_tested` where both present. | Contract quality SQL | CONFIRMED | Check `num_sgp_received_le_num_tested` passes. |
| C25 | contract | `sgp_received_rate` matches counts within 0.02. | Contract quality SQL | CONFIRMED | Check `sgp_received_rate_matches_counts` passes. |
| C26 | contract | `pct_proficient_learner_or_above <= pct_developing_learner_or_above`. | Contract quality SQL | CONFIRMED | Check `proficient_le_developing_or_above` passes. |
| C27 | contract | 2023 growth bands sum to 1.0 within 0.02. | R5 band-sum recomputation + contract quality SQL | CONFIRMED | 0 rows deviate by >0.02; check passes. |
| C28 | bronze-data-structure / contract | State-level median SGP is exactly 50 (structure doc); contract allows documented 49/51 exceptions. | R5 state-level scan | CONFIRMED | 5 state rows are 49 or 51; transform/contract correctly documents exceptions, preserving bronze values. |

## Code Findings

The targeted code audit found no silent-loss constructs whose dangerous input actually occurs in bronze:

- `cast(..., strict=False)` is used intentionally for ID formatting and metric scaling. For IDs, the inputs are numeric strings or integers that convert cleanly; for metrics, the `na_values` read already maps suppression markers to `NaN`, and the scan confirmed zero residual string survivors in gold.
- `replace_strict(_GRADE_VALUE_MAP, default=None)` maps known grade tokens to canonical values and NULLs unknowns. The transform logs and filters any unparseable grades; the independent scan found none.
- `_split_compound_key` slices the 7-digit `KEY` as `slice(0,3)` / `slice(3,4)`, producing a 3-digit district code and 4-digit school code. The promotion checks confirm the split is FK-safe.
- `_format_ids` uses `str.zfill(width)` rather than `str.slice`, so 7-digit charter/state-school codes are preserved unchanged while 3/4-digit codes are padded.
- `assert_no_natural_key_collisions` runs before `deduplicate_by_detail_level`, so any promotion-induced key collision would fail loudly rather than be silently resolved.
- `null_aggregate_geography` is applied after promotions/dedup and correctly yields the expected NULL patterns.

No Required Fixes follow from the code audit.

## Required Fixes

None.

## NEEDS_JUDGMENT

None.

## Notes

- `schema_hash` in contract: `b96869f8e00ff393b0217be9b9e2b932b47f4c1b9d4ac90c24617d90fe5a912f`.
- `_validation.json`: passed with 20 passes, 0 failures, 1 warning. The warning is the expected 2023 NULL-rate spike for metrics intentionally absent in Era 6.
- Foreign keys: all 225 distinct `district_code` values and all 1,945 distinct `(district_code, school_code)` pairs resolve in their respective dimensions.
- The `bronze-data-structure.md` Overview states "Median SGP is on a 0–100 scale" and later claims the "statewide median is always exactly 50." The transform's `bronze-data-structure.md` corrections (dated 2026-06-12 and updated 2026-09-05) already flag and fix the first overstatement; the 49/51 state rows found in this audit are documented exceptions in the transform docstring and contract description, so no additional change is required.
