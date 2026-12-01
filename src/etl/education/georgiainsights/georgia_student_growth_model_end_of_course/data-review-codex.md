# Data Review: georgia_student_growth_model_end_of_course

## Verdict

**Status**: PASS
**Must-fix count**: 0

## Summary

All 18 source workbooks reconcile one-to-one to 23,861 gold rows. The transform correctly handles three structural layouts, course-label evolution, compound school keys, charter-campus promotion, source suppression (including the undocumented 2016 `9999` sentinel), percentage scaling, and the non-comparable 2015-2019 versus 2023 growth metric designs. No correctness defect was found.

## Files Reviewed

- `bronze-data-structure.md` and all 18 XLS/XLSX sources for 2015-2019 and 2023 at state, system, and school levels
- `transform.py`, charter-promotion and subject-normalization helpers, ODCS contract, manifest, validation, and all 18 gold Parquet files
- applicable repository ETL, education, assessment, contract, suppression, and scale standards

## Contract Verification

- Contract version `1.1.0`; schema hash `b61cbc13276d29f15eb1165e51a0bae4fe514b4bb6dd4989f5be02a6433e4db1`.
- The 14-column schema/order match Parquet. Grain is year, geography, and EOC subject; omitting grade and demographic is faithful to the source.
- `sgp_median` is the single key metric and correctly remains on the 1-99 percentile scale. Count fields remain counts; all rate/share fields are 0-1 proportions.
- The contract correctly keeps the 2015-2019 Typical-or-High share separate from 2023's Low/Typical/High bands; the two definitions are not conflated.
- Subject descriptions preserve curriculum-era distinctions while unifying only genuine label aliases such as Economics and Economics/Business/Free Enterprise.
- Quality SQL covers SGP-subset counts, received-rate reconciliation, nested achievement cumulatives, 2023 band sums, and cross-era metric exclusivity.

## Validator Verification

- Manifest `2026-09-05T00:41:33.692219+00:00`; validation `2026-09-05T00:41:33.805386+00:00`.
- Recorded result: 20 passes, 0 failures, 1 warning.
- Warning details are exactly the 2023 source redesign: tested count, received-SGP rate, achievement cumulatives, and Typical-or-High growth are no longer published. The replacement fields are present and the mutually exclusive era structure is contract-checked.
- All other schema, type, scale, vocabulary, suppression, grain, quality SQL, geography, and FK checks pass; 210 district and 1,049 school keys resolve.

## Manifest Verification

- All 18 source checksums pass and no unanalyzed file exists.
- Layout routing is exhaustive: per-subject stem sheets, combined state sheets, and 2023 level/subject sheets.
- The subject ledger covers every observed sheet/column label and produces ten canonical subjects with `unmapped_count: 0`.
- Mask ledger records exactly 11 `9999` values in each of five impossible-scale fields in the 2016 system Physical Science sheet. Counts are deliberately not masked.
- Rekey ledger records 69, 78, and 44 school-subject rows in 2015, 2016, and 2017 promoted from umbrella charter system IDs to their canonical campus district IDs. Metrics are unchanged.

## Row and Join Accounting

| Year | Bronze | Gold | Factor |
|---:|---:|---:|---:|
| 2015 | 5,797 | 5,797 | 1.000 |
| 2016 | 6,507 | 6,507 | 1.000 |
| 2017 | 3,586 | 3,586 | 1.000 |
| 2018 | 3,337 | 3,337 | 1.000 |
| 2019 | 3,540 | 3,540 | 1.000 |
| 2023 | 1,094 | 1,094 | 1.000 |
| **Total** | **23,861** | **23,861** | **1.000** |

Blank structural spacer rows are removed before the manifest's bronze counts. No fact row is filtered or deduplicated, and no join/fan-out occurs.

## Reconciliation Checks

- Coverage is exactly 2015-2019 and 2023; no 2020-2022 partition is fabricated.
- All 22,191 rows with both counts satisfy `num_sgp_received <= num_tested`.
- Across 20,004 complete count/rate rows, the maximum publisher-rounding difference between `sgp_received_rate` and `num_sgp_received / num_tested` is 0.005; none exceeds contract tolerance.
- All 19,809 complete achievement cumulative pairs satisfy Proficient-or-above <= Developing-or-above.
- All 964 complete 2023 growth-band triples sum to one (maximum floating deviation `2.22e-16`), and no row mixes those bands with the earlier Typical-or-High metric.
- Gold SGP median range is 1-97 after the invalid 9999 values are nulled; every proportion lies in [0,1].

## Spot Checks

1. 2015 Appling County High (`Key=6010103`), 9th Grade Literature: bronze tested/SGP counts `287/259`, rate `90`, median `40`, achievement `25/72`, and Typical-or-High `53` become gold `287/259`, `0.90`, `40`, `0.25/0.72`, and `0.53`; the compound key splits to `601/0103`.
2. 2016 Clay district (`630`), Physical Science: bronze retains valid counts `9/8` but stores `9999` in all five bounded metrics. Gold keeps the counts and NULLs exactly those impossible sentinels.
3. 2019 Appling district, 9th Grade Literature: source `263/252`, rate `95.81749`, median `43.5`, and shares `47.619048/82.539683/61.507937` reproduce as counts, percentile, and once-scaled proportions.
4. 2023 Appling County High (`601/0103`), Algebra I: source SGP count `242`, median `61`, and bands `21.4876033/35.9504132/42.5619835` reproduce as `242`, `61`, and proportions summing to one. Retired tested/rate/achievement/Typical-or-High fields remain NULL.
5. The 2023 blank spacer row is not treated as a fact; the subsequent first data row retains its source identity and metrics.

## Notes

The validator warning is source-defined schema evolution, not missing transformation output. The 2016 sentinel mask follows the repository rule for known impossible values and is tightly scoped and fully ledgered.
