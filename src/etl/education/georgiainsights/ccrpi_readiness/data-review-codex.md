# Data Review: ccrpi_readiness

## Verdict

**Status**: PASS
**Must-fix count**: 0

## Summary

The refreshed gold data faithfully represents all seven analyzed Georgia Insights workbooks. Row accounting is exactly one-to-one, both schema eras are handled explicitly, categorical mappings are exhaustive, metric scales agree with the contract, and direct source-to-gold traces reproduce the published values and keys. I found no correctness defect requiring a transform change.

## Files Reviewed

- `bronze-data-structure.md` and all seven inventoried bronze XLSX workbooks (2018-2019 and 2021-2025)
- `transform.py`
- `contracts/education/ccrpi_readiness.odcs.yaml`
- `_transform_manifest.json`
- `_validation.json`
- all 21 year/detail-level gold Parquet files
- applicable repository ETL, education-domain, contract, and data-cleaning standards

## Contract Verification

- Contract version `1.1.0`; schema hash `2341973aebcc7a2615c1f0438e40a389301d20edc5271389cbb0d093e7503d6d`.
- The nine-column contract matches the Parquet schema and order. Grain is `year`, geography keys, `demographic`, `grade_cluster`, `indicator`, and `sub_indicator`.
- `indicator_score` is correctly declared as the sole key metric with unit `score` and bounds 0-100. `unbenchmarked_rate` is correctly a 0-1 `proportion`.
- Enum domains match observed gold values. The source's explicit combined Asian/Pacific Islander population is represented only as `asian_pacific_islander`, consistent with the demographic standard.
- Contract descriptions accurately disclose the missing 2020 CCRPI year, the 2023 methodology/label boundary, the Era 2 sub-indicator axis, and the source's changing population of `unbenchmarked_rate`.
- Eighteen contract quality rules cover era nullability, rate population/duplication behavior, indicator-to-grade applicability, the 2022 partial release, the 2023 rename boundary, and sub-indicator nesting.

## Validator Verification

- `_validation.json` is fresh relative to the transform artifacts: manifest `2026-09-05T00:40:17.344649+00:00`; validation `2026-09-05T00:40:17.655767+00:00`.
- Recorded result: 21 passes, 0 failures, 0 warnings.
- Passing checks include schema/order/types, scale, suppression, tidy grain, categorical vocabulary, natural-key uniqueness, contract quality SQL, all three geography-nulling checks, and foreign keys.
- FK details resolve all 243 district keys, 2,407 school keys, and 10 demographic keys.

## Manifest Verification

- Bronze freshness check passed for all seven inventoried files; no unanalyzed file is present.
- Era detection is column-signature based: 2018-2019 are `era_1_base`; 2021-2025 are `era_2_sub_indicator`.
- All categorical manifests report `unmapped_count: 0`: demographic (10 canonical groups), grade cluster (3), indicator (8), and sub-indicator (17 including `all`).
- Mapping decisions are semantically supported: `All` and the suppression-read `NA` sub-indicator both mean the parent rollup in Era 2; genuine label aliases collapse, while the 2023 indicator-methodology renames remain separate series.
- No filtered, masked, reclassified, or unexplained read-loss event is recorded. Each XLSX read reports raw rows equal parsed rows.

## Row and Join Accounting

| Year | Bronze rows | Gold rows | Expansion factor |
|---:|---:|---:|---:|
| 2018 | 105,450 | 105,450 | 1.000 |
| 2019 | 105,640 | 105,640 | 1.000 |
| 2021 | 269,420 | 269,420 | 1.000 |
| 2022 | 213,650 | 213,650 | 1.000 |
| 2023 | 309,250 | 309,250 | 1.000 |
| 2024 | 304,670 | 304,670 | 1.000 |
| 2025 | 303,910 | 303,910 | 1.000 |
| **Total** | **1,611,990** | **1,611,990** | **1.000** |

There is one bronze file per year and no join, append overlap, or legitimate fan-out. The natural key is unique before and after detail-level splitting. State, district, and school counts reconcile to the manifest for every partition.

## Reconciliation Checks

- Observed year coverage is exactly 2018-2019 and 2021-2025; the sole gap is the documented 2020 federal-waiver year.
- Era 1 has no source sub-indicator or rate, and gold correctly carries typed NULLs for both. Era 2 always has a canonical sub-indicator.
- In 2021-2023, numeric `unbenchmarked_rate` values occur only on Accelerated Enrollment rows. In 2024-2025 the source populates both metric columns together and non-Accelerated-Enrollment rate values mirror the score; gold preserves and rescales this source behavior.
- Source suppression is preserved as metric NULL, with rows retained. Sample raw `indicator_score` null counts (including suppressed cells) equal 36,957 in 2018, 100,475 in 2021, 111,912 in 2023, 108,295 in 2024, and 106,177 in 2025.
- Observed metric values conform to their units and ranges; IDs are padded without truncating seven-digit charter-system codes, and aggregate geography keys are correctly nulled.

## Spot Checks

1. 2018 Appling County High (`601` / raw school `103`), all students, high-school Accelerated Enrollment: bronze score `76.01` became gold `76.01`; school code became `0103`; `sub_indicator` and rate are NULL as required for Era 1.
2. 2021 same school and population, Accelerated Enrollment / `All`: bronze score `97.50` and rate `53.36` became gold `97.5` and `0.5336`, with `sub_indicator=all`.
3. 2024 same school, all students, Attendance / `All`: the source's duplicated `72.7` score and rate became gold score `72.7` and proportion `0.727`, preserving the documented source redundancy.
4. 2025 same school, all students, College and Career Readiness / `All`: bronze `70.28` in both metric fields became gold score `70.28` and rate `0.7028`.
5. Aggregate partition counts and validator FK checks confirm that these school traces are not isolated successes: all state/district/school outputs retain their expected geography semantics and dimension coverage.

## Notes

The 2024-2025 non-Accelerated-Enrollment rate duplication is unusual but is directly present in the source and explicitly documented and tested. It is not a transformation defect.
