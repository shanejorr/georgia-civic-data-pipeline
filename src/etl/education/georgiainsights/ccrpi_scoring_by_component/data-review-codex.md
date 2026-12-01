# Data Review: ccrpi_scoring_by_component

## Verdict

**Status**: PASS
**Must-fix count**: 0

## Summary

The refreshed output faithfully preserves all 37,279 rows from the 12 analyzed source workbooks. The transform correctly separates the historical component-points family from the redesigned component-scores family, preserves source-era structural NULLs, rescales only the graduation rate, and retains the source's valid RTC aggregates and bonus-point overshoots. No correctness defect was found.

## Files Reviewed

- `bronze-data-structure.md` and all 12 inventoried bronze Excel files (2012-2019 and 2022-2025)
- `transform.py`, the ODCS contract, `_transform_manifest.json`, `_validation.json`, and all 36 gold Parquet files
- applicable repository ETL, education, contract, and data-cleaning standards

## Contract Verification

- Contract version `1.2.0`; schema hash `f645754de4375353548b0277aa3d05a986ea906620d6d72ded655ddfe07739f0`.
- Contract schema and order match the 17-column Parquet schema. Grain is one row per year, geography/detail level, and grade cluster.
- `content_mastery` is the single key metric and is appropriately favored over the discontinued aggregate scores for current coverage.
- Points-era and score-era measures occupy distinct columns and are described as non-comparable. Score components are correctly bounded 0-100; the two aggregate score fields are unbounded because bonus points legitimately produce values above 100.
- `graduation_rate` alone is a proportion; all other measures remain on their native score/point scales.
- Contract quality rules cover metric-family era separation, aggregate-score retirement, 2022 COVID component suspension, high-school-only graduation rate, points reconciliation, and the points-era co-null relationship.

## Validator Verification

- Manifest `2026-09-05T00:38:27.483906+00:00` and validation `2026-09-05T00:38:27.651180+00:00` are fresh.
- Recorded result: 20 passes, 0 failures, 1 warning.
- The warning lists 100% NULL `ccrpi_score` and `ccrpi_single_score` in 2022-2025. This is the source-defined retirement pattern: both are blanket-suppressed in 2022 and absent from 2023 onward. It is documented and quality-checked, not a defect.
- Schema, types, scales, vocabulary, grain uniqueness, quality SQL, geography nulling, suppression, and FK checks otherwise pass.

## Manifest Verification

- Bronze freshness passed for all 12 inventoried files; no unanalyzed source exists.
- Era routing is exhaustive and semantically correct: 2012-2013 points/no configuration; 2014-2017 points/with configuration; 2018-2019 and 2022 scores/with aggregates; 2023-2025 scores/no aggregates.
- Grade cluster maps E/M/H to elementary/middle/high with `unmapped_count: 0`.
- The manifest records 37,279 bronze rows, 37,279 gold rows, and zero filtered rows. There are no masked, reclassified, or unexplained-loss events.

## Row and Join Accounting

| Year | Bronze | Gold | Factor |
|---:|---:|---:|---:|
| 2012 | 2,991 | 2,991 | 1.000 |
| 2013 | 2,968 | 2,968 | 1.000 |
| 2014 | 2,978 | 2,978 | 1.000 |
| 2015 | 3,060 | 3,060 | 1.000 |
| 2016 | 3,079 | 3,079 | 1.000 |
| 2017 | 3,069 | 3,069 | 1.000 |
| 2018 | 3,099 | 3,099 | 1.000 |
| 2019 | 3,138 | 3,138 | 1.000 |
| 2022 | 3,200 | 3,200 | 1.000 |
| 2023 | 3,212 | 3,212 | 1.000 |
| 2024 | 3,247 | 3,247 | 1.000 |
| 2025 | 3,238 | 3,238 | 1.000 |
| **Total** | **37,279** | **37,279** | **1.000** |

No join or fan-out is involved. Natural keys are unique. The nine RTC district rows in 2015-2017 are source-published records, resolve to the dimension allowlist, and are correctly retained.

## Reconciliation Checks

- Year coverage matches the source exactly; 2020-2021 are documented COVID gaps.
- Every points-era row has score-era fields NULL and every score-era row has points fields NULL.
- The points-era identity `achievement_points + progress_points + achievement_gap_points + challenge_points = ccrpi_score` is exact, while framework-specific component caps are preserved without false cross-era comparison.
- 2022 retains Content Mastery, Readiness, and high-school Graduation Rate while the source's Progress, Closing Gaps, and aggregate score suppressions remain NULL.
- Graduation rate is populated only for high clusters and transforms from source percentage points to a decimal proportion.
- `NA`, `TFS`, and `Too Few Students` remain represented as NULL without dropping their rows. No undocumented value mask is applied.

## Spot Checks

1. 2012 Appling County High (`601/0103`, high): bronze points `42.1 + 15.3 + 12.5 + 3.5` reconcile to CCRPI `73.4`; every field and the single score reproduce in gold.
2. 2016 same entity: bronze points `34.8`, `37.5`, `6.7`, and `2.3` reproduce and sum to `81.3`, demonstrating the later points framework is preserved on its own scale.
3. 2018 same entity: bronze component scores `69`, `88.4`, `95.8`, `73.7`, graduation `87`, and aggregates `80.9` reproduce; graduation alone becomes `0.87`.
4. 2022 same entity: the disclaimer-aware read yields Content Mastery `63.1`, Readiness `76.2`, Graduation `90.6`, and NULL suspended fields; gold reproduces these as `63.1`, `76.2`, `0.906`, and NULL.
5. 2025 same entity: bronze `68.7`, `75.5`, `64.6`, `77.3`, and `97.5` reproduce in gold, with graduation `0.975` and retired aggregate fields NULL.

## Notes

The validator's lone warning is fully explained by a published schema/availability change and does not represent data loss.
