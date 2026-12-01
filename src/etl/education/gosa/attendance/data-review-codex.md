# Data Review: attendance

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source entity and demographic cell, with empty, `TFS`, and anomalous zero encodings represented correctly in gold. No bronze-to-gold accuracy defect was found.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first; 2025 was the priority year.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review.
- Artifact freshness: FRESH — all 22 bronze SHA-256 values match `bronze-data-structure.md`. The transform was last modified before manifest generation at 2026-10-25 03:21:32 UTC; passing validation followed at 03:26:07 UTC.

## Files Reviewed

- Transform: `src/etl/education/gosa/attendance/transform.py`
- Contract: `contracts/education/attendance.odcs.yaml`
- Bronze files: all 22 `attendance_2004` through `attendance_2025` files; direct row/cell inspection of 2004, 2007, 2009, 2011, 2012, 2018, 2021, 2022, 2024, and 2025.
- Gold files: all 66 year/detail Parquet files under `data/gold/education/attendance/year=*/`, with detailed reconciliation of the three 2025 files.
- Manifest: `data/gold/education/attendance/_transform_manifest.json`
- Validation report: `data/gold/education/attendance/_validation.json`
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `data/bronze/education/gosa/attendance/bronze-data-structure.md`, repository data-cleaning standards, and `src/etl/education/CLAUDE.md`.

## Contract Verification

- Schema/parquet column match: PASS — all files have the contract's nine columns in exact order and compatible physical types.
- Column roles and grain: PASS — year, two geography FKs, demographic FK, and five metrics agree with the transform; all 37,995 new rows have unique natural keys.
- Metric units and derived quality checks: PASS — `num_students` is a nonnegative count and all four rates are bounded proportions. The contract authors the tier-partition, state demographic-partition, masking, co-null, and Era 8 completeness checks.
- Categorical enums: PASS — 15 gold demographics equal the contract enum and manifest output; 2025 adds no new suffix or detail-level value.
- Detail levels and layout metadata: PASS — 2025 `schools`, `districts`, `states` have 34,515, 3,465, and 15 rows; partition and path template agree.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)`, and demographic targets match dimension keys.
- Schema hash/version consistency: PASS — version 1.2.0 and schema hash `9033e13d86bf30d8958b6deedc65f10eebc3bb5e4ce4547215e5726aa86ecd95` are unchanged from the prior contract; `year_range` extends to 2004–2025.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp 03:26:07 UTC follows manifest generation at 03:21:32 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 24 checks passed, including composite school FKs; zero failures.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — `absentee_tiers_partition_population`, state race/gender partitions, zero-population rate nulling, chronic-era nulling, tidy-era suppression and co-null checks, and 2023–2025 published-count completeness are present.

## Manifest Verification

- Files processed coverage: PASS — 22 of 22 bronze files appear once. The 2025 entry records 2,533 rows, 83 columns, and `era_8_tidy_rpt`. Independent reads found no parsed-row loss; no read-loss event was recorded.
- Categorical and recode coverage: PASS — 30 observed source demographic spellings/suffixes map to 15 canonical values; `ASIAN` maps to `asian_pacific_islander`. Both categoricals have `unmapped_count: 0`.
- Row-count reconciliation: PASS — 53,771 bronze entities expand to 806,190 gold rows. The only reductions are the documented 2004 trailing 23-row corrupt re-paste and 2009's two duplicate entities (30 demographic rows). For 2025, 2,533 × 15 = 37,995, with no filter or deduplication.
- Metric stats sanity: PASS — 2025 `num_students` ranges 0–1,850,404; each rate ranges 0–1. Its 4,449 null counts equal 4,445 raw `TFS` counts plus four impossible literal-zero counts; 4,411 raw empty count cells become real zeros. Each rate has exactly 4,411 nulls, matching the empty-count cells.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every source file contributes its named ending year. The complete ledger is below. In 2004, 23 rows are removed before ×15 expansion; in 2009, 30 duplicate demographic rows are removed afterward.

  | Year | Bronze | Gold | Year | Bronze | Gold |
  | ---: | ---: | ---: | ---: | ---: | ---: |
  | 2004 | 2,243 | 33,300 | 2015 | 2,462 | 36,930 |
  | 2005 | 2,254 | 33,810 | 2016 | 2,474 | 37,110 |
  | 2006 | 2,285 | 34,275 | 2017 | 2,479 | 37,185 |
  | 2007 | 2,345 | 35,175 | 2018 | 2,486 | 37,290 |
  | 2008 | 2,392 | 35,880 | 2019 | 2,491 | 37,365 |
  | 2009 | 2,417 | 36,225 | 2020 | 2,493 | 37,395 |
  | 2010 | 2,452 | 36,780 | 2021 | 2,505 | 37,575 |
  | 2011 | 2,481 | 37,215 | 2022 | 2,512 | 37,680 |
  | 2012 | 2,485 | 37,275 | 2023 | 2,518 | 37,770 |
  | 2013 | 2,469 | 37,035 | 2024 | 2,535 | 38,025 |
  | 2014 | 2,460 | 36,900 | 2025 | 2,533 | 37,995 |

- Filter accounting: PASS — the 2004 trailing block starts with an unkeyable fragment and all 22 later keys already occur in intact rows. No 2025 source row is filtered. Two 2022 `School`/`ALL` sentinel rows become district rows, without loss.
- Join accounting: N/A within the transform — no enrichment join. Dimension right keys are unique (284/284 districts, 4,390/4,390 schools, 57/57 demographics); zero 2025 gold FKs are unmatched.
- Deduplication accounting: PASS — 2025 has zero duplicate raw entity keys and 37,995 unique gold keys. The two 2009 duplicate entities have identical metrics, differing only in a non-fact name. For `768:ALL`, both bronze copies give count 150 and tiers 68/29.3/2.7; the single gold `all` row has 150 and 0.68/0.293/0.027.
- Aggregation/unpivot accounting: PASS — each entity's 15 demographic metric groups become 15 rows. There is no numeric aggregation. An independently constructed 2025 long table joined one-to-one to all 37,995 gold rows, with zero mismatches in any of the five metric columns.

## Reconciliation Checks

- Artifact freshness: PASS — source checksums, manifest inventory, gold partitions, and validation order agree.
- Contract freshness: PASS — emitted contract covers current output; no `_metadata.json` dependency.
- Year coverage: PASS — no missing or extra year; `LONG_SCHOOL_YEAR=2024-25` gives 2025.
- Row preservation: PASS — 2025 has 1 state, 231 district, and 2,301 school source entities, becoming 15, 3,465, and 34,515 gold rows.
- Column coverage: PASS — all five metric families across all 15 suffixes were independently decoded for 2025. Other source fields are keys, the constant `#RPT_NAME`, names, or grades-served attributes.
- Recode accuracy: PASS — 2025 has 4,411 empty count cells and `TFS` rate-cell counts of 1,265 / 1,561 / 3,333 / 3,079, exactly matching the manifest ledger. All 37,995 × 5 independently decoded metric values match gold.
- Asian-family demographic recodes (§5b): PASS — no Pacific Islander source suffix exists; the six 2025 state race counts sum to the `ALL` count of 1,850,404, consistent with the combined bucket.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — 2025 has `asian_pacific_islander` only, with no `asian` or `pacific_islander` rows. No within-category rollup is synthesized.
- Demographic collision aggregation before dedup (§5): N/A — 15 raw suffixes map one-to-one to 15 canonical values in each entity.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — level is in the filename.
- Canonical column vocabulary (§16): PASS — `num_students` and `_rate` names follow applicable conventions.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or academic `subject` fact column.
- Tidy long format (§9): PASS — one row per demographic; no demographic suffix in a gold column name.
- FK keys present in dimension tables (§13): PASS — no unmatched 2025 district, composite school, or demographic key.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — declared enum, natural grain, and composite school relationship match the data.
- Standards compliance (remaining §1–§16 items): PASS — IDs stay strings; suppression becomes NULL or a source-supported zero; geography sentinels become NULL; rates use 0–1 scale; no untraceable row or value was found.

## Spot Checks

### Check 1 — 2025 combined Asian/Pacific Islander

- Bronze: `attendance_2025.csv`, district `601`, `INSTN_NUMBER=ALL`: `STUDENT_COUNT_ASIAN=21`, tiers `71.4`, `28.6`, `TFS`, chronic `TFS`.
- Transform path: `_transform_tidy` → Era 8 cell decoders → `_normalize_demographics` topic-local Asian remap.
- Gold: district `601`, `asian_pacific_islander`: count 21; rates 0.714, 0.286, 0, 0.
- Result: MATCH.

### Check 2 — 2025 empty and suppressed counts

- Bronze: district `601` has `ALL=3379`, `ED=3379`, and empty `NOT_ED` count/rates. District `602` has `STUDENT_COUNT_ASIAN=TFS` and Asian tiers `71.4`, `28.6`, `TFS`.
- Transform path: `_era8_count_expr` and `_era8_rate_expr`; no filter.
- Gold: district `601` `not_economically_disadvantaged` has count 0 and four NULL rates; district `602` `asian_pacific_islander` has NULL count and tiers 0.714, 0.286, 0. Across complementary groups with testable arithmetic, 1,490/1,490 empty counts imply zero.
- Result: MATCH.

### Check 3 — 2025 impossible zero

- Bronze: school `604/0183`, `FEMALE` count `0`, tiers `TFS`, `TFS`, `100`, chronic `100`; `ALL=11`.
- Transform path: Era 8 decode, then `_null_impossible_zero_num_students` at `transform.py:1137`.
- Gold: school `604/0183`, `female` count NULL, tier rates 0, 0, 1, chronic 1. Three other contradictory female-zero counts at `611/0307`, `646/0205`, and `660/0307` are also masked.
- Result: MATCH.

### Check 4 — older schema and suppression eras

- Bronze: 2004 `601:1050` `All` count 428 and tiers 36.9/50.9/12.1; 2007 `sysschoolid=601:103` `All` count 977 and tiers 46.6/35.6/17.8; 2011 school `601/0103` `INDIAN` count and tiers 0; 2018 same school's `ALL` chronic 19; 2021 same school's `INDIAN` count/rates `TFS` (read as NULL).
- Transform path: `_transform_wide` and `_transform_tidy`, followed by era-conditioned masks.
- Gold: 2004 `601/1050` `all` is 428 and 0.369/0.509/0.121; 2007 `601/0103` `all` is 977 and 0.466/0.356/0.178; 2011 `601/0103` `native_american` has NULL count/rates; 2018 `601/0103` `all` chronic is 0.19; 2021 `601/0103` `native_american` has NULL count/rates.
- Result: MATCH.

## Notes

- The complete independent cell-by-cell numeric reconciliation covers 2025, the requested refresh year. Earlier years were checked through the all-year file/row ledger, schema-era samples, duplicate/corrupt-block cases, aggregate checks, and passing contract-driven validator.
- The interpretation of Era 8 `TFS` in rate cells as zero is supported by source tier partitions and encoding evidence; the CSV does not provide an explicit token legend.
