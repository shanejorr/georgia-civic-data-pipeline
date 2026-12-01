# Data Review: median_household_income_by_nativity

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Fresh artifacts, exhaustive 590-row bronze-to-gold reconciliation, complete file disposition, and direct sentinel/filter traces found no transformation accuracy defects.

## Summary

- Review date: 2026-09-23
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 30 bronze checksums pass; transform mtime `2026-09-23T21:11:13.632447+00:00` precedes manifest generation `2026-09-23T21:19:55.529226+00:00`; validation `2026-09-23T21:21:16.661977+00:00` is newer than the manifest and passed.
- Accounting result: independently reconstructed every S0501 gold row from the raw JSON. Expected 590 rows; actual 590; missing 0; extra 0; metric mismatches 0.

## Files Reviewed

- Transform: `src/etl/census/acs/median_household_income_by_nativity/transform.py`
- Contract: `contracts/census/median_household_income_by_nativity.odcs.yaml`
- Bronze files: all 30 JSON files inventoried and checksum-verified — 10 `acs5subject_*` S0501 files processed and 20 `acs5_*` B06011 files explicitly excluded as the separate individual-income family.
- Gold files: 10 Parquet files — `states.parquet` and `counties.parquet` for each year 2020-2024.
- Manifest: `data/gold/census/median_household_income_by_nativity/_transform_manifest.json`
- Validation report: `data/gold/census/median_household_income_by_nativity/_validation.json`
- Supporting docs: `data/bronze/census/acs/median_household_income_by_nativity/bronze-data-structure.md`, `data/bronze/census/acs/median_household_income_by_nativity/_provenance.md`, `src/etl/census/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the data-cleaning/review workflow skills.

## Contract Verification

- Schema/parquet column match: PASS — all 10 Parquet files have exactly `year`, `county_fips`, `district_code`, `tract_geoid`, `citizenship_status`, `median_household_income`, `median_household_income_moe`, in contract order.
- Column roles and grain: PASS — roles are `year`, three Census geography FKs, one categorical, and two metrics; the logical grain is `year` + the three geography columns + `citizenship_status`, matching the actual unique key.
- Metric units and derived quality checks: PASS — estimate and MOE are `Int64` currency; the estimate is the sole key metric; no component counts apply to a median. Authored SQL enforces the censoring window, non-negative MOEs, estimate/MOE null relationships, hierarchy bracketing, row shape, and level structure.
- Categorical enums: PASS — contract enum and actual gold both contain exactly `all`, `native`, `foreign_born`, `naturalized`, `noncitizen`; manifest `unmapped_count` is 0.
- Detail levels and layout metadata: PASS — contract reports `counties` and `states`, defaults to `counties`, partitions by year, and matches the 2020-2024 directory/file layout.
- Foreign-key descriptors: PASS — descriptors correctly target counties, education districts, and tracts; validation found all 25 populated county keys in the counties dimension, while district and tract keys are intentionally unpopulated.
- Schema hash/version consistency: PASS — contract version is `1.0.0`; stored and independently recomputed schema hashes both equal `4dccf9564728b0913a93a06945b6390880b9b13107a516d0be48e091a90b7750`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-23T21:19:55.529226+00:00`; validation `2026-09-23T21:21:16.661977+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passes, 0 failures, 0 warnings; all 12 contract quality checks passed.
- Validator warnings explained: N/A — validator emitted no warnings, including no NULL-rate spikes or tidy-format warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — the contract enforces five rows per served geography, one state geography per year, estimate/MOE co-null semantics, jam-value/MOE semantics, both levels of pooled-median bracketing, and always-NULL district/tract keys. No partition-sum or component-total check applies because medians cannot be added.

## Manifest Verification

- Files processed coverage: PASS — the manifest names all 10 S0501 files, one state and one county file for every 2020-2024 vintage. The other 20 current bronze files are the documented B06011 individual-income family and are explicitly pinned and rejected from ingestion by `check_bronze_inventory()`.
- Categorical and recode coverage: PASS — observed C01-C05 map semantically to total, native, foreign born, naturalized, and noncitizen exactly as documented by S0501; all five values were observed; no fallback or unmapped value exists.
- Row-count reconciliation: PASS — 800 source geography rows were read; 682 all-NULL unpublished county geographies were explicitly filtered; 118 published geographies were unpivoted to five citizenship rows each, yielding exactly 590 gold rows. The generic manifest `bronze - gold` fields are not filter counts for this expanding transform; `filtered_explicit` and `notes.row_flow_by_vintage` provide the correct accounting.
- Metric stats sanity: PASS — final-data stats match direct Parquet scans. Median income spans $30,640-$169,491; MOE spans $306-$52,700; the only NULL estimate/MOE pair is the documented Coweta 2020 noncitizen sentinel pair; no jam value or post-unpivot §4b mask occurs.

## Row and Join Accounting

- Bronze file/year disposition: PASS — current inventory is exactly the 10 processed S0501 files plus the 20 explicitly excluded B06011 files. No unexplained or stale bronze file exists.
- Filter accounting: PASS — unpublished county rows removed by year are 137, 139, 136, 135, and 135 for 2020-2024 (682 total). Every removed row has all ten pinned S0501 estimate/MOE cells as JSON NULL; all 10 source files have zero partially-NULL geography rows.
- Join accounting: N/A — this transform performs no joins or lookup enrichment. County FIPS is assembled directly from source state/county components, and the post-export FK validator confirms full dimension coverage.
- Deduplication accounting: PASS — every source file has unique geography components, the reconstructed long table has unique natural keys, actual gold has 590 distinct keys for 590 rows, and deduplication removes zero rows.
- Aggregation/unpivot accounting: PASS — no rows are aggregated and no metric is recomputed. Each of 118 published geography rows expands deterministically to the five C01-C05 citizenship rows; exhaustive cell comparison found zero mismatches.

## Bronze-to-Gold Row Ledger

| Year | Level | Bronze geography rows | Unpublished rows removed | Published geographies | Gold rows (x5) |
|---|---:|---:|---:|---:|---:|
| 2020 | state | 1 | 0 | 1 | 5 |
| 2020 | county | 159 | 137 | 22 | 110 |
| 2021 | state | 1 | 0 | 1 | 5 |
| 2021 | county | 159 | 139 | 20 | 100 |
| 2022 | state | 1 | 0 | 1 | 5 |
| 2022 | county | 159 | 136 | 23 | 115 |
| 2023 | state | 1 | 0 | 1 | 5 |
| 2023 | county | 159 | 135 | 24 | 120 |
| 2024 | state | 1 | 0 | 1 | 5 |
| 2024 | county | 159 | 135 | 24 | 120 |
| **Total** |  | **800** | **682** | **118** | **590** |

## Field-Level Lineage

| Gold field | Bronze source / rule | Verification |
|---|---|---|
| `year` | Vintage in each pinned filename | All five vintages match filenames and partitions. |
| `county_fips` | `state` + `county` on county files; NULL on state files | All populated values are 5-character strings and resolve in the counties dimension. |
| `district_code` | Documented constant NULL; S0501 district files are not collected | NULL on all 590 rows; enforced by quality SQL. |
| `tract_geoid` | Documented constant NULL; S0501 tract cells are unavailable | NULL on all 590 rows; enforced by quality SQL. |
| `citizenship_status` | S0501 column block C01-C05 | Exhaustive map review and actual distinct-value comparison pass. |
| `median_household_income` | `S0501_C0x_101E`, integer dollars; ACS annotation sentinels -> NULL | All 590 expected values match gold, including the one sentinel-to-NULL case. |
| `median_household_income_moe` | `S0501_C0x_101M`, integer dollars; ACS annotation sentinels -> NULL | All 590 expected values match gold, including the paired sentinel-to-NULL case. |

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksums, manifest inventory, gold partitions, contract, and validation timestamps are mutually current.
- Contract freshness: PASS — contract mtime follows the transform and coincides with manifest generation; schema, years, detail levels, values, and gold layout agree; there is no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2020-2024 in bronze, manifest, contract, and gold; no gaps or unexpected years.
- Row preservation: PASS — exhaustive reconstruction reports `expected=590`, `actual=590`, `missing=0`, `extra=0`, `value_mismatch=0`.
- Column coverage: PASS — every S0501 `fact_key`, `fact_categorical`, and `fact_metric` has direct lineage. `NAME` is correctly excluded as a dimension attribute; B06011 columns are correctly excluded as a separately scoped, untransformed measure family.
- Recode accuracy: PASS — C01 -> `all`, C02 -> `native`, C03 -> `foreign_born`, C04 -> `naturalized`, C05 -> `noncitizen`; the source hierarchy and contract prose agree.
- Asian-family demographic recodes (§5b): N/A — this topic has no race or `demographic` axis.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — `citizenship_status` is a documented hierarchy rather than the shared demographic FK.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization or collisions exist.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order is year, Census geography FKs, citizenship categorical, then the two metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appears in Parquet; `detail_level` is encoded by filename.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — validator confirms vocabulary; the shared `median_household_income` names and currency units agree with the approved sibling topic.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade, subject, or shared-demographic field exists.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — the five S0501 column blocks are unpivoted to `citizenship_status`; one row holds one estimate/MOE observation.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 25 populated county keys resolve; district and tract keys are intentionally NULL; no school or demographic key exists.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the contract exposes the correct key metric, `citizenship_status` filter/total, nullable cross-level geography keys, county join, and state/county detail levels.
- Standards compliance (catch-all for §1-§16 items not enumerated above): PASS — IDs/types, sentinel handling, year attribution, one-measure-family scope, NULL semantics, year partitioning, exact file ownership, and final manifest statistics conform to the Census/domain standards.

## Spot Checks

### Check 1: Earliest-vintage state total

- Bronze: `acs5subject_2020_states_b1.json`, Georgia, C01 = estimate `61224`, MOE `306`.
- Transform path: `read_level()` -> `cast_cells()` -> `drop_unpublished()` (kept) -> `to_long()` C01 -> `all`.
- Gold: 2020 state row, `citizenship_status=all`, estimate `61224`, MOE `306`.
- Result: MATCH

### Check 2: Latest-vintage county value

- Bronze: `acs5subject_2024_counties_b1.json`, Gwinnett County (`state=13`, `county=135`), C04 = estimate `90554`, MOE `3202`.
- Transform path: county FIPS assembly -> C04 -> `naturalized`, direct integer pass-through.
- Gold: 2024 county `13135`, `citizenship_status=naturalized`, estimate `90554`, MOE `3202`.
- Result: MATCH

### Check 3: Sentinel-to-NULL special case

- Bronze: `acs5subject_2020_counties_b1.json`, Coweta County (`13077`), C05 estimate `-666666666`, MOE `-222222222`.
- Transform path: the geography remains published; `_acs.null_sentinels()` NULLs both annotated cells; C05 maps to `noncitizen`; row is preserved.
- Gold: 2020 county `13077`, `citizenship_status=noncitizen`, both metrics NULL. Manifest records one mask for each exact bronze column.
- Result: MATCH

### Check 4: Global maximum estimate

- Bronze: `acs5subject_2024_counties_b1.json`, Forsyth County (`13117`), C04 estimate `169491`, MOE `14985`.
- Transform path: direct integer pass-through; value is inside the source censoring window and is not masked.
- Gold: 2024 county `13117`, `citizenship_status=naturalized`, estimate `169491`, MOE `14985`.
- Result: MATCH

### Check 5: Intentional filtered-row disposition

- Bronze: `acs5subject_2024_counties_b1.json`, Appling County (`13001`), all ten C01-C05 estimate/MOE cells are JSON NULL.
- Transform path: `drop_unpublished()` classifies the row as wholly unpublished before sentinel handling, records the filter, and emits no long rows.
- Gold: no 2024 `county_fips=13001` row under any citizenship status.
- Result: MATCH

## Notes

- No prior Claude, Codex, or Kimi review report was read before reaching this verdict.
- No join, aggregation, weighted average, rollup, or multi-row collapse exists, so a formula-level recomputation is N/A; the exhaustive direct-cell reconstruction is the stronger applicable check.
- The generic manifest `filtered` values (`bronze - gold`) should not be interpreted as removed-row counts after a five-way unpivot. The explicit filter events and `row_flow_by_vintage` note reconcile the transformation exactly.
- This audit changed no transform, contract, bronze, gold, validator, or shared utility file; only this report was created.
