# Data Review: ccrpi_progress

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The gold data faithfully represents all eight analyzed bronze workbooks across both source-schema eras. Row preservation is exact, categorical mappings are complete, rate and score scales are correct, suppression and the `100.00+` marker are handled as documented, and the contract-driven validation passed every check.

## Summary

- Coverage: 2018–2025, with 365,558 bronze rows and 365,558 gold rows.
- Grain: one row per year, district, school, demographic, grade cluster, and indicator.
- Key metric: `indicator_score`, a 0–100 score.
- Era A (2018–2020 and 2023–2025) publishes score/target/flag fields; Era B (2021–2022) publishes the ELP score plus four band-movement shares.
- No rows are filtered, expanded, or lost. The topic performs no joins.

## Files Reviewed

- `src/etl/education/georgiainsights/ccrpi_progress/transform.py`
- `data/bronze/education/georgiainsights/ccrpi_progress/bronze-data-structure.md`
- All eight bronze XLSX workbooks, including their selected data sheets and actual source values
- All 24 gold parquet files under `data/gold/education/ccrpi_progress/year=2018` through `year=2025`
- `data/gold/education/ccrpi_progress/_transform_manifest.json`
- `data/gold/education/ccrpi_progress/_validation.json`
- `contracts/education/ccrpi_progress.odcs.yaml`
- Relevant shared demographic, reader, transformer, metadata, contract, and validator utilities

## Contract Verification

- Contract version `1.1.0` and schema hash `b319ac004bb30ea44d0fa6225397ebe585293af5ae3d8abaa5afd7e09d645e8` agree with the current emitted schema.
- Parquet order and types match the contract: geography and demographic keys precede categorical grain columns, followed by `ccrpi_flag` and the seven metrics.
- `indicator_score` is the sole key metric and correctly uses `unit: score` with bounds 0–100. `indicator_target` is also a bounded score; all four band-movement fields use `unit: proportion`.
- The contract grain excludes `ccrpi_flag`, which is an attribute of the ELP result rather than a grain contributor.
- Enums cover all observed demographics, grade clusters, indicators, and flags. The source explicitly publishes a combined Asian/Pacific Islander category, so `asian_pacific_islander` is the correct canonical value and split Asian/Pacific Islander keys are correctly absent.
- Authored quality checks cover the material cross-column invariants: band shares sum to one within source rounding, Era-B suppression is all-or-nothing, band fields are Era-B-only, targets/flags are restricted to ELP and English learners, 2020–2022 lack targets/flags, and 2020–2022 are ELP-only.

## Validator Verification

- `_validation.json` is later than the manifest generation timestamp and reports `passed: true` with 21 passes, 0 failures, and 0 warnings.
- Contract/parquet schema, column order, data types, percentage scale, demographics, suppression-marker removal, tidy form, year non-nullness, categorical normalization, ID formatting, canonical vocabulary, and grain uniqueness all passed.
- All 20 generated contract quality checks passed.
- Foreign keys passed for all 242 district codes, 2,411 school codes, and 10 demographic keys.
- State, district, and school geography-nulling checks all passed.

## Manifest Verification

- The manifest inventories exactly the eight XLSX files documented by the bronze structure analysis and assigns the correct schema era to each.
- Per-year bronze and gold counts match exactly: 87,480; 65,898; 3,148; 2,674; 2,721; 67,452; 68,187; and 67,998 rows for 2018–2025 respectively.
- Total accounting is 365,558 bronze rows, 365,558 gold rows, and 0 filtered rows, with an expansion factor of 1.0 in every year.
- All four recorded categorical domains have `unmapped_count: 0`: demographic, grade cluster, indicator, and CCRPI flag.
- Manifest metric counts, null counts, ranges, and yearly schema gaps reconcile to the parquet data. All observed scores and targets are within 0–100; all band proportions are within 0–1.

## Row and Join Accounting

- Independent parquet inspection found 365,558 rows and zero duplicate natural-key tuples.
- Each bronze row produces exactly one gold row. There are no filters, aggregations, row expansions, demographic collisions, or joins.
- Gold counts match the manifest for every year and detail level. State rows have both geography keys null, district rows have only `school_code` null, and school rows retain both keys.
- All 3,111 populated Era-B rows have all four band fields and `indicator_score` populated together. No partial band suppression occurs.
- The maximum band-sum deviation is 0.0002, consistent with independent rounding of four bronze percentage columns and well inside the authored ±0.005 tolerance.

## Reconciliation Checks

- Gold contains exactly the expected 10 canonical demographic values, three grade clusters, three indicators, and three non-null flag values.
- No forbidden name, `detail_level`, or topic-label columns leak into the fact table.
- `indicator_target` and `ccrpi_flag` are never populated outside `progress_towards_elp`; they are also absent throughout 2020–2022 as required.
- The four band fields are populated only in 2021–2022 and divide the bronze 0–100 values by 100. Era-A rows correctly carry null band fields.
- `100.00+` is deterministically converted to the documented ceiling value 100. Suppression markers become null without dropping their rows.
- The source uses the literal combined labels `Asian/Pacific Islander` or `Asian / Pacific Islander`; no separate Asian or Pacific Islander records were found.

## Spot Checks

1. 2018 state aggregate, elementary, all students, ELA growth: bronze score 82.61 with `NA` target/flag becomes gold `indicator_score = 82.61`, null target/flag, and null district/school keys.
2. 2021 state aggregate, elementary English learners, ELP: bronze score 81.05 and band percentages 31.08, 11.93, 20.81, and 36.18 become 81.05 and proportions 0.3108, 0.1193, 0.2081, and 0.3618; the four shares sum to 1.0.
3. 2023 Appling County High School, high-school all students, mathematics: bronze `100.00+` becomes gold score 100.0, with IDs normalized from 601/103 to `601`/`0103`.
4. 2025 Appling County High School, high-school Asian/Pacific Islander, ELA: bronze `TFS` becomes a null score while the row and canonical combined demographic key are preserved.

## Notes

- The local filesystem mtimes of the checked-out transform and contract are newer than the artifacts, but repository history confirms the `1.1.0` version/value-coverage change was followed by a complete self-validating regeneration. Contract contents, manifest generation metadata, validation metadata, and gold values are mutually consistent.
- No follow-up item or must-fix transformation defect was identified.
