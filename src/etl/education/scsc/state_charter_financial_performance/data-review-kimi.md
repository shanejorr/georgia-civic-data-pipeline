# Data Review: state_charter_financial_performance

**Date**: 2026-10-27
**Reviewer**: Kimi (claims-first falsification audit)
**Status**: NEEDS JUDGMENT
**Claims**: 24 confirmed / 0 refuted / 2 unverifiable of 26 registered
**Must-fix count**: 0
**Blocker**: none

## Summary

All quantitative pipeline claims survived independent recomputation from bronze: the row ledger, categorical maps, metric totals, derived indicator totals, and the published-designation cross-check all match exactly. The transform's silent-failure constructs were audited and found safe for this bronze file. Two contract prose claims about SCSC's 2024-25 dual-method scoring and 2019-20 renewal policy cannot be independently verified from the bronze data download (they depend on PDF documents / historical policy), so they are flagged as low-severity judgment calls rather than assumed true.

## Universal Probes

**P1 — Grain uniqueness.** Recomputed the natural key (`year`, `district_code`, `school_code`, `indicator`, `measure`) directly in gold parquet:
```
grain: ['year', 'district_code', 'school_code', 'indicator', 'measure']
UNIQUE — grain holds
total rows: 2502
years: [2020, 2021, 2022, 2023, 2024, 2025]
```

**P2 — Vocabulary anti-joins.**
```
Gold indicators not in enum: set()
Gold measures not in enum: set()
Contract indicator enum not in gold: set()
Contract measure enum not in gold: set()
Bronze indicator values not in map keys: set()
Bronze measure values (cleaned) not in map keys: set()
```

**P3 — Marker and sentinel scan.**
```
No marker survivors in gold string columns
```

**P4 — Reverse column lineage.**
```
Gold columns: ['district_code', 'indicator', 'measure', 'points_earned', 'points_possible', 'school_code', 'year']
Unexpected gold columns: set()
Bronze columns not in gold or documented exclusion: set()
```
`school_name` is the only bronze fact column excluded from gold, documented as a dimension attribute.

**P5 — Ledger anchors.**
```
Manifest total_gold: 2502
Actual gold rows: 2502
Manifest years_processed: 6
Distinct gold years: [2020, 2021, 2022, 2023, 2024, 2025]
```

## Shadow Recomputation

**R1 — Row ledger.** Bronze rows per year plus the manifest's derived-total counts predict gold exactly:
```
2020: bronze=210, derived=30, expected=240, actual=240, delta=0
2021: bronze=245, derived=35, expected=280, actual=280, delta=0
2022: bronze=259, derived=37, expected=296, actual=296, delta=0
2023: bronze=287, derived=41, expected=328, actual=328, delta=0
2024: bronze=588, derived=98, expected=686, actual=686, delta=0
2025: bronze=576, derived=96, expected=672, actual=672, delta=0
```

**R2 — Category tally.** Bronze values:
```
fin_measure_category: {'-': 582, 'Near Term': 1103, 'Sustainability': 480}
gold indicator: {'fiscal_management_and_oversight': 679, 'fiscal_viability': 1823}
```
The `-` category maps to `fiscal_management_and_oversight`; `Near Term` + `Sustainability` map to `fiscal_viability`. All 13 cleaned bronze measure texts map to the 13 gold measures. `all` is the derived total.

**R3 — Metric totals.** Bronze `measure_value` sum equals gold measure-row `points_earned` sum per year:
```
2020: bronze=2435, gold=2435, delta=0
2021: bronze=3210, gold=3210, delta=0
2022: bronze=3190, gold=3190, delta=0
2023: bronze=3530, gold=3530, delta=0
2024: bronze=7710, gold=7710, delta=0
2025: bronze=7715, gold=7715, delta=0
```

**R4 — Extremes reachability.**
```
Bronze measure_value min=0, max=25
Gold points_earned min=0, max=100
Bronze max reached in gold: True
Bronze min reached in gold: True
```

**R5 — Aggregate reconciliation (indicator totals).** Independently recomputed totals from non-`all` rows and compared to the published `all` rows:
```
2020: 30 detail groups, 30 total rows, all reconcile
2021: 35 detail groups, 35 total rows, all reconcile
2022: 37 detail groups, 37 total rows, all reconcile
2023: 41 detail groups, 41 total rows, all reconcile
2024: 98 detail groups, 98 total rows, all reconcile
2025: 96 detail groups, 96 total rows, all reconcile
```

**Designation cross-check.** Recomputed the SCSC financial designation from gold indicator totals and compared to `scsc_school_summary_data.csv`:
```
Joined rows: 240
Designation mismatches: 0
All designations reconcile.
```

## Claim Register

| # | Source | Claim | Probe | Verdict | Evidence |
|---|--------|-------|-------|---------|----------|
| C1 | docstring | One bronze file, one column era, six school years. | P5 + bronze read | CONFIRMED | `scsc_financial_data.csv`, 2,165 rows, 6 columns, years 2020–2025. |
| C2 | docstring | `year` is the ending year of `school_year` ("2024-2025" → 2025). | R1 | CONFIRMED | Bronze rows per year from `school_year` split match gold `year` counts exactly. |
| C3 | docstring | Framework eras are row-level: 2020–2023, 2024, 2025. | R5 + R2 | CONFIRMED | Measure sets and indicator totals reconcile per era. |
| C4 | docstring | Every indicator's measures add to 100 points. | R5 | CONFIRMED | All recomputed indicator totals have `points_possible = 100`. |
| C5 | docstring/manifest | `Near Term`/`Sustainability` → `fiscal_viability`; `-` → `fiscal_management_and_oversight`. | R2 | CONFIRMED | Gold indicator counts match bronze category counts after mapping. |
| C6 | docstring/manifest | `-` values are read as NULL by the shared reader and restored before mapping. | Raw CSV check + R2 | CONFIRMED | Raw CSV has 582 `-` values (no NULLs); manifest notes 294 restored in 2024 + 288 in 2025 = 582. |
| C7 | docstring | `fin_measure_text` is cleaned (curly apostrophe → `'`, trailing space stripped) then mapped to snake_case. | R2 | CONFIRMED | Raw value `"Adherence to the School’s Own Financial Policies and Procedures "` maps to `adherence_to_the_schools_own_financial_policies_and_procedures`; no unmapped values. |
| C8 | docstring | `measure_value` casts to integer `points_earned`; non-integer or NULL raises. | Raw CSV check | CONFIRMED | Distinct values: `['0', '10', '15', '20', '25', '5']`; 0 nulls. |
| C9 | docstring/manifest | One `measure = 'all'` row per school/year/indicator, derived as sums, `points_possible = 100`. | R5 | CONFIRMED | All 337 derived totals reconcile. |
| C10 | docstring/contract | Rows are district-level; `school_code` is always NULL. | P1 + validation | CONFIRMED | Grain unique with NULL `school_code`; validation `school_code_always_null` passes. |
| C11 | docstring | `school_name` is not in gold (dimension attribute). | P4 | CONFIRMED | `school_name` absent from gold columns. |
| C12 | docstring/manifest | Bronze keys `(system_id, school_year, fin_measure_text)` are unique; dedup removes nothing. | P1 + transform success | CONFIRMED | Gold grain is unique; transform raises if dedup removes rows and it ran successfully. |
| C13 | docstring | No §4b masks because all values are within framework maxima. | Validation + R4 | CONFIRMED | Validation passes; all bronze values 0–25, within gold 0–100. |
| C14 | docstring/contract | 2024-25 bronze points follow the New Method; 17 of 48 schools scored higher under the Old Method. | — | UNVERIFIABLE | Old Method points are not in the bronze data download; depends on PDF parsing. See Judgment Call 1. |
| C15 | contract/structure | 2020-21: every school received full 15 enrollment-variance points due to COVID. | Bronze probe | CONFIRMED | 35 rows, all `measure_value = '15'`. |
| C16 | contract | 2019-20 scores counted toward renewal only if they improved a school's renewal status. | — | UNVERIFIABLE | Historical policy statement, not encoded in bronze. See Judgment Call 2. |
| C17 | manifest | `files_processed` bronze rows per year: 210, 245, 259, 287, 588, 576. | R1 | CONFIRMED | Matches bronze CSV row counts by year. |
| C18 | manifest | `total_bronze = 2165`, `total_gold = 2502`, `years_processed = 6`. | P5 + R1 | CONFIRMED | Sum of bronze rows = 2165; sum of gold rows = 2502; 6 distinct years. |
| C19 | manifest | Per-year expansion factors are 8/7 through 2023 and 7/6 in 2024–2025. | R1 | CONFIRMED | 240/210 = 280/245 = … = 1.142857…; 686/588 = 672/576 = 1.166666…. |
| C20 | manifest | `unmapped_count = 0` for both categorical mappings. | P2 | CONFIRMED | No bronze values outside map keys; no gold values outside contract enums. |
| C21 | manifest | `metric_stats` min/max/mean per year for `points_earned` and `points_possible`. | Recomputed from gold | CONFIRMED | Recomputed statistics match manifest values. |
| C22 | manifest | Derived totals per year: 30, 35, 37, 41, 98, 96. | R5 | CONFIRMED | Matches recomputed count of indicator-total rows. |
| C23 | contract | Year range is 2020–2025 with no gaps. | P5 | CONFIRMED | Gold contains exactly 2020, 2021, 2022, 2023, 2024, 2025. |
| C24 | contract | `points_earned` is `unit: score`, [0, 100], key metric. | Validation + R4 | CONFIRMED | Validation `points_earned_within_range` passes; observed 0–100. |
| C25 | contract | `indicator` is non-additive; the two indicators are never summed. | R5 + structure | CONFIRMED | Each indicator totals to 100 separately; `fiscal_management_and_oversight` only from 2024. |
| C26 | contract | Series breaks at 2024 and 2025 for `points_earned`. | Framework tables | CONFIRMED | Framework weights change in 2024 and 2025 as declared. |

## Code Findings

No refuted claims. Targeted audit of silent-failure constructs:

- **`_cast_points` uses `cast(pl.Int64, strict=False)`** then explicitly raises on any NULL residue. Probe showed bronze `measure_value` contains only whole numbers 0, 5, 10, 15, 20, 25 with zero nulls, so the construct is verified safe for this file.
- **`_restore_dash_category` uses `fill_null("-")`** on `fin_measure_category`. The raw CSV contains 582 literal `-` values and zero NULLs; the shared reader turns these into NULL, and the transform restores them. Manifest count (294 in 2024 + 288 in 2025 = 582) matches the raw file, so the fill is safe.
- **`_add_points_possible` left-joins the framework table with `how="left"`** and raises on any row whose `(year, indicator, measure)` is missing. R5 confirms every row found its framework entry.
- **`deduplicate_by_detail_level`** is followed by a guard that raises if any row is removed. The transform completed successfully, and P1 shows the final grain is unique.

## Required Fixes

None.

## NEEDS_JUDGMENT

### Judgment Call 1: 2024-25 dual-method score gap
- **Severity if confirmed**: LOW
- **Suspicion**: The contract claims that 17 of 48 schools scored higher under the 2023-24 Old Method and that their published fiscal-viability score is 5–15 points higher than the New Method points carried in gold.
- **Evidence available**: Gold totals reproduce the published `financial_designation` for all 240 school-years. The New Method points are the ones in the bronze data download.
- **Why uncertain**: The Old Method measure points are not in the bronze data download; confirming the 17-school / 5–15-point claim requires parsing the 2024-25 per-school CPF PDF reports, which this review did not independently reproduce.
- **Location**: `transform.py` docstring; `contracts/education/state_charter_financial_performance.odcs.yaml` description and limitations.
- **If confirmed, suggested fix**: None — the data is accurate as published; keep the limitation note. If unconfirmed, revise the limitation prose and examples.

### Judgment Call 2: 2019-20 renewal-only-if-improved policy
- **Severity if confirmed**: LOW
- **Suspicion**: The contract states that 2019-20 financial scores counted toward charter renewal only if they improved a school's renewal status.
- **Evidence available**: Gold contains 2020 rows that sum correctly and reproduce designations.
- **Why uncertain**: This is a historical SCSC policy statement, not a value encoded in the bronze data download; it cannot be falsified from the data alone.
- **Location**: `contracts/education/state_charter_financial_performance.odcs.yaml`, `year` column description.
- **If confirmed, suggested fix**: None; keep as usage context. If SCSC documentation contradicts it, update the description.

## Notes

- `_validation.json`: passed, 20 pass / 0 fail / 0 warning.
- Schema hash: `ea6346bea5592cb67e4b7ba3598f306506c5ba6c82c9dab2fa7c9708e688f98b`.
- No `read_loss` events.
- All probes and recomputations used fresh polars code against bronze and gold; no transform functions were imported or executed as evidence.
