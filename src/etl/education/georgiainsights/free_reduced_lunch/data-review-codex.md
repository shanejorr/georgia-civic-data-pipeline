# Data Review: free_reduced_lunch

## Verdict

**Status**: PASS
**Must-fix count**: 0

## Summary

All 28 source files reconcile one-to-one to 35,141 gold rows. The transform cleanly excludes the known four-line footers, preserves all entity rows, rescales numeric rates, and retains the essential distinction between privacy-band suppression and FRL-program non-participation. The elevated recent suppression is present in bronze and is not a transformation artifact.

## Files Reviewed

- `bronze-data-structure.md` and all 28 district/school CSVs for fiscal years 2013-2026
- `transform.py`, contract, manifest, validation, and all 42 gold Parquet files
- applicable repository ETL, education, contract, suppression, percentage, and demographic standards

## Contract Verification

- Contract version `1.1.0`; schema hash `3a1e4394f33288dc91c72a06d9977bce94215412ce53a5277dab6094a4047f42`.
- Five-column schema/order match Parquet. Grain is one row per year and geography entity; omission of an all-valued demographic column is correct.
- `free_reduced_lunch_rate` is the sole key metric, correctly typed as a 0-1 `proportion`.
- `reporting_status` correctly distinguishes `reported`, `suppressed_privacy_band`, and `not_participating`. Contract prose warns that `*` may mean above 95% or below 5%, and that `#`/`NA` non-participation does not mean low poverty.
- Quality checks enforce status/rate consistency, status completeness, the [0.05, 0.95] publication band, state completeness, and one-to-one source/gold preservation.

## Validator Verification

- Manifest `2026-09-05T00:40:49.646886+00:00`; validation `2026-09-05T00:40:49.760221+00:00`.
- Recorded result: 21 passes, 0 failures, 0 warnings.
- Schema, types, percentage scale, suppression removal, tidy shape, null rates, categorical vocabulary, grain uniqueness, contract SQL, FKs, and all geography-level checks pass.
- All 250 district keys and 2,568 school keys resolve.

## Manifest Verification

- All 28 source checksums pass; no unanalyzed file is present.
- Each file's footer-stripped raw count equals its parsed count. Preamble title/year and footer shape are explicitly guarded.
- Marker mapping is exhaustive with `unmapped_count: 0`: `*` to privacy-band suppression, `#` and `NA` to non-participation; numeric cells derive `reported`.
- The 35,141 bronze rows equal 35,141 gold rows, with no filter, deduplication, mask, or reclassification loss.

## Row and Join Accounting

Every year has exact 1.000 expansion: annual rows range from 2,459 to 2,554, and the overall identity is `35,141 bronze = 35,141 gold`. District files provide one state row each; school files provide no state copy. There is no join or legitimate fan-out.

## Reconciliation Checks

- Exhaustive raw-token scan found only numerics, `*`, `#`, and `NA`; no empty or unknown metric cell exists.
- Raw counts are 26,561 numeric rates, 7,952 `*`, 622 `#`, and 6 `NA`. Gold has 26,561 `reported`, 7,952 `suppressed_privacy_band`, and 628 `not_participating`, with exactly 8,580 NULL rates.
- Every numeric bronze value lies in the published 5.0-95.0 band; gold minimum/maximum are 0.05/0.95.
- FY2016 is the only year with `NA` (two district and four school rows), and all six correctly retain non-participation semantics.
- Recent NULL counts rise to 997 in 2025 and 1,073 in 2026; direct bronze scans show the same marker increase.

## Spot Checks

1. 2013 Appling County High (`601/0103`): bronze `59.04` becomes gold `0.5904` with `reporting_status=reported`.
2. 2026 same school: bronze `*` becomes NULL with `suppressed_privacy_band`, preserving the dual-ended privacy-band meaning.
3. 2016 Foothills Regional High School district and Forsyth Virtual Academy school provide direct `NA` examples; both map to `not_participating`, not generic suppression.
4. Source `#` examples in both district and school files map to the same non-participation status, while their rate remains NULL.
5. Published boundary examples, including a 2026 school rate of `95`, remain reported as `0.95` rather than being incorrectly masked.

## Notes

This topic is an eligibility/program-participation measure. The report and contract correctly avoid interpreting `not_participating` or privacy suppression as a numeric poverty estimate.
