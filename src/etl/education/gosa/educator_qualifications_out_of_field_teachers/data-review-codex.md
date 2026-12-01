# Data Review: educator_qualifications_out_of_field_teachers

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: The 2025 refresh reconciles to its source, but four previously approved 2023–2024 rows have the wrong school code.

## Summary

- Review date: 2026-10-24
- Review mode: Contract-and-manifest-first; 2025 prioritized
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, 2018–2025
- Artifact freshness: FRESH — all eight CSV SHA-256 values match the bronze structure report; the latest bronze mtime precedes the 2026-10-25 02:20:28 UTC manifest and 02:20:54 UTC passing validation. The contract was emitted with the manifest. The 2025 inventory is present in both manifest and gold.
- The required fix affects 2023–2024 only; the 2025 version of the same school is keyed correctly. Existing approval is not evidence that a known wrong key is accurate.

## Files Reviewed

- Transform: `src/etl/education/gosa/educator_qualifications_out_of_field_teachers/transform.py`
- Resolution dependency: `src/etl/education/gosa/_educator_lookups.py`; 2023–2025 `certified_personnel` CSVs used by that resolver
- Contract: `contracts/education/educator_qualifications_out_of_field_teachers.odcs.yaml`
- Bronze files: all eight `data/bronze/education/gosa/educator_qualifications_out_of_field_teachers/educator_qualifications_out_of_field_teachers_2018.csv` through `_2025.csv`, with direct inspection of both schema eras and concentrated row checks in 2025
- Gold files: all 24 `data/gold/education/educator_qualifications_out_of_field_teachers/year={2018..2025}/{districts,schools,states}.parquet` files; school dimension entries 667/0808 and 667/1019
- Manifest: `data/gold/education/educator_qualifications_out_of_field_teachers/_transform_manifest.json`
- Validation report: `data/gold/education/educator_qualifications_out_of_field_teachers/_validation.json`
- Supporting docs: `data/bronze/education/gosa/educator_qualifications_out_of_field_teachers/bronze-data-structure.md`, `docs/codex-review-contract.md`, education ETL conventions and data-cleaning standards. Prior review reports were not used.

## Contract Verification

- Schema/parquet column match: PASS — all 24 files have, in order, `year`, `district_code`, `school_code`, `poverty_subgroup`, `total_fte`, `out_of_field_fte`, `out_of_field_fte_rate`; no extra columns. Types are Int32, Utf8, Utf8, Utf8, Float64, Float64, Float64.
- Column roles and grain: PASS — year + nullable education geography keys + poverty subgroup is the natural key. The poverty subgroup describes the school's poverty stratum, not a student demographic. No gold duplicate grain tuples.
- Metric units and derived quality checks: PASS — both FTE columns are `count` with numerator/denominator component markers; the headline rate is a `proportion` on 0–1. Thirteen SQL quality checks include component bounds, rate reconciliation, total-row presence, school-stratum mirroring, poverty-stratum disjointness, and state/district structural checks.
- Categorical enums: PASS — the contract, manifest, 2025 bronze and gold agree on `total`, `high_poverty`, `low_poverty`; source `Total`, `High Poverty`, `Low Poverty` are exhaustively mapped.
- Detail levels and layout metadata: PASS — `schools`, `districts`, `states` occur in every `year=2018` through `year=2025` partition; layout and default detail match the files.
- Foreign-key descriptors: PASS — district FK is `district_code`; school FK uses the composite `(district_code, school_code)`. The validator finds all keys in the dimensions. The wrong 2023–2024 key is an *existing but incorrect* school dimension key, which FK existence cannot detect.
- Schema hash/version consistency: PASS — contract version remains 1.0.0 for this year-only refresh; `schema_hash` and seven-column structure are unchanged. The contract advertises 2018–2025 and 2025 examples.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true` at 02:20:54 UTC, later than manifest generation at 02:20:28 UTC.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — schema for 24 files, natural-key uniqueness, all 13 quality SQL checks, composite-aware school FK, and vocabulary all pass.
- Validator warnings explained: N/A — no warnings are recorded. Direct 2022+ null counts match `TFS` suppression after accounting for documented 2023/2025 row removal.
- §15b quality-check coverage: PASS — relevant cross-column and long-format row invariants are authored; no uncovered 2025 invariant found.

## Manifest Verification

- Files processed coverage: PASS — eight CSVs and both header eras appear with the actual row counts; 2025 has 4,008 rows and the `CATEGORY_FTE` era. No unprocessed CSV or unexplained parquet.
- Categorical and recode coverage: PASS — all three raw poverty labels map correctly; `unmapped_count: 0`. Era constants are `Out_of_Field` and `Teachers` in every 2025 row. All 2025 school years are `2024-25`.
- Row-count reconciliation: PASS — 30,390 bronze rows to 30,280 gold rows. The 110-row difference consists of 56 placeholder rows, four cataloged source-gap school rows, and 50 identical-key duplicate publications. In 2025 specifically, 4,008 -> 3,989 after 19 placeholder drops -> 3,971 after 18 deduplications.
- Metric stats sanity: PASS — direct 2025 bronze numeric maxima and gold ranges agree; the 2025 rate is 0.10–0.97 in gold, and the source integer percent is divided by 100. No 2025 rate is outside [0,1], and nonnumeric `TFS` becomes null.

## Row and Join Accounting

| Year | Bronze | Distinct name/detail lookup keys | Rows after name join | Documented drops | Identical-key dedup | Gold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2018 | 3,757 | 2,481 | 3,757 | 0 | 0 | 3,757 |
| 2019 | 3,759 | 2,487 | 3,759 | 0 | 0 | 3,759 |
| 2020 | 3,779 | 2,494 | 3,779 | 0 | 0 | 3,779 |
| 2021 | 3,790 | 2,506 | 3,790 | 0 | 0 | 3,790 |
| 2022 | 3,789 | 2,502 | 3,789 | 0 | 0 | 3,789 |
| 2023 | 3,800 | 2,509 | 3,800 | 41 | 32 | 3,727 |
| 2024 | 3,708 | 2,426 | 3,708 | 0 | 0 | 3,708 |
| 2025 | 4,008 | 2,499 | 4,008 | 19 | 18 | 3,971 |

- Bronze file/year disposition: PASS — 2018–2022 use `OUTOFFIELD_FTE`/`OUTOFFIELD_FTE_PCT`; 2023–2025 use `CATEGORY_FTE`/`CATEGORY_FTE_PCT`. Every source file is read once and contributes its ending school-year partition.
- Filter accounting: PASS — 2025's 19 unresolved truncated charter-container rows have matching bare-school publications in the same poverty stratum with identical metric triples, including the two different Genesis campus values. The 2023 drops are 37 placeholders and four cataloged source-gap rows. These are the only row filters.
- Join accounting: PASS for row cardinality, FAIL for the 2023–2024 Gwinnett key. `_attach_codes` joins one resolved row per distinct `(district_name_raw, instn_name_raw, detail_level)` back to every source row; before/after counts match in all years, so no join loss or multiplication. In 2025, 2,209 distinct school-name combinations have an exact same-year certified-personnel match with zero conflicting resolved codes; remaining cases use guarded aliases, dimensions, pins, or charter rescue. An existing FK is insufficient to prove a name-to-code match.
- Deduplication accounting: PASS — 2025's 18 duplicate natural-key rows occur in 11 charter entities; within each duplicate group all three metrics, including nulls, agree. The collision guard runs before dedup. Example: Miles Ahead Charter School and its truncated container publication each report 16.0 total FTE, 11.7 out-of-field FTE, and 73% for `total`; one gold row at 7830639/0639 has 16.0, 11.7, and 0.73. This is the required collapsed-row recomputation.
- Aggregation/unpivot accounting: N/A — source rows are already long-format by poverty stratum; the transform does not calculate district/state aggregates or unpivot measure columns. It preserves the source's published aggregates.

## Reconciliation Checks

- Artifact freshness: PASS — bronze checksums match the structure report, gold year inventory matches the manifest, and validator follows the manifest.
- Contract freshness: PASS — seven contract properties match actual parquet schema and current transform declarations; no legacy metadata dependency.
- Year coverage: PASS — 2018–2025 only, with 24 nonempty files.
- Row preservation: PASS — per-year row ledger above; replay of the current in-memory transform equals every stored gold file on all seven columns after sorting by natural key. That replay checks runtime reproducibility; the independent same-year coded-source check below exposes the semantic key error it cannot catch.
- Column coverage: PASS — both era metrics, school year, school/district names and poverty band have traceable dispositions. The constant report category and role are verified and excluded; names are held only during lookup, not in facts.
- Recode accuracy: PASS for poverty labels, year conversion, 0–100 to 0–1 rates, and `TFS` nulls; FAIL for the 2023–2024 Gwinnett school code.
- Asian-family demographic recodes (§5b): N/A — source has no race or student demographic axis.
- Demographic mutual exclusivity (§5a): N/A — school poverty bands are a topic categorical, with one school in at most one non-total band.
- Demographic collision aggregation before dedup (§5): N/A — no demographic column or aliases.
- Fact-table column order (§1): PASS — year, geography, categorical, metrics.
- Forbidden columns absent (§11/§12): PASS — no names, `topic`, `detail_level`, or dimension-only attributes in parquet.
- Canonical column vocabulary (§16): PASS — FTE metric names and `_rate` suffix agree with the contract and vocabulary check.
- Shared categorical utilities (§10a): N/A — no grade or subject column.
- Tidy long format (§9): PASS — poverty strata are rows, not columns.
- FK keys present in dimension tables (§13): PASS for referential integrity; FAIL for semantic correctness of the 2023–2024 667/0808 school binding.
- Contract-driven API semantics: FAIL for those four rows — a school-dimension join labels them with the inactive 667/0808 entity rather than active 667/1019; ordinary contract/FK checks still pass.
- Standards compliance: FAIL only for the proven wrong school key; source `TFS` is null, IDs retain leading zeros, aggregate geography is null, and no extra 2025 value or field loss was found.

## Spot Checks

### Check 1 — earliest era, state aggregate

- Bronze: 2018 CSV, `State of Georgia / All Georgia Schools / Total`: FTE 118,009.1, out-of-field FTE 13,272.7, published 11%.
- Transform path: `_transform_era` uses the older `OUTOFFIELD_*` columns, derives state level, and divides percent by 100; `null_aggregate_geography` clears both geography keys.
- Gold: 2018 `states.parquet`, `total`: `(NULL, NULL)`, 118,009.1, 13,272.7, 0.11.
- Result: MATCH — preserved published aggregate.

### Check 2 — suppression era

- Bronze: 2022 CSV, Worth County Middle School / Total: FTE 42.7, `OUTOFFIELD_FTE=TFS`, percent 11.
- Transform path: `_transform_era` casts the suppressed count to null and divides 11 by 100.
- Gold: the corresponding 2022 school row retains total FTE 42.7, null out-of-field FTE, and rate 0.11.
- Result: MATCH — one suppressed cell does not null the independently published rate.

### Check 3 — new-year state value and formula

- Bronze: 2025 CSV, `State of Georgia / All Georgia Schools / Total`: 112,105 total FTE, 12,234.5 out-of-field FTE, published 11%.
- Transform path: new `CATEGORY_FTE` era, state geography nulling, percent / 100.
- Gold: 2025 `states.parquet`: 112,105.0, 12,234.5, 0.11; 12,234.5 / 112,105 = 0.1091, consistent with the published rounded percent.
- Result: MATCH.

### Check 4 — new-year name rescue

- Bronze: 2025 Clayton County / Charles R. Drew High School / Total: 82 FTE, 16.5 out-of-field FTE, 20%; 2025 Jenkins County / Virtual Preparatory Academy of GA @ Jenkins / Total has three `TFS` cells.
- Transform path: `_attach_codes` invokes the curated pin for Clayton's ambiguous school and alias for the Jenkins name.
- Gold: Clayton 631/0115 has 82.0, 16.5, 0.20; Jenkins 682/0202 has three null metrics. Neither becomes an orphan or an invented zero.
- Result: MATCH.

### Check 5 — new specialty label and filtered twins

- Bronze: 2025 `State Specialty School` / Discovery Regional High School / Total has `TFS`, `TFS`, 60%; the generic charter label has two truncated Genesis Total rows, 27.9/17.2/62 and 26.4/14.4/55, alongside bare Boys/Girls school rows with the same respective values.
- Transform path: school-name rescue binds Discovery to 7820620/0620; `_drop_documented_gaps` removes the ambiguous Genesis twins while the two bare rows survive.
- Gold: Discovery is `(NULL, NULL, 0.60)` on the three metrics; Genesis Boys 7830615/0615 is 27.9/17.2/0.62 and Girls 7830616/0616 is 26.4/14.4/0.55.
- Result: MATCH — six specialty-label source rows produce six school rows; the Genesis drops remove redundant publications, not a campus.

### Check 6 — wrong historical school key

- Bronze: 2023/2024 CSVs publish Gwinnett County / `Gwinnett School of Mathematics, Science and Technolo` with Total metrics 74.6/21.3/29% and 75.6/23.9/32%. The same-year `certified_personnel_2023.csv` and `_2024.csv` list the full school name at 667/1019.
- Transform path: `_attach_codes` calls the shared resolver; its school-code pin covers this truncated name only for 2025, so 2023–2024 fall through to a prefix match on 667/0808.
- Gold: both 2023 and 2024 `schools.parquet` files have `total` and `low_poverty` rows keyed 667/0808; 2025 correctly uses 667/1019. Dimension 667/0808 is inactive with no NCES id; 667/1019 is active with a school id and grades 09–12.
- Result: MISMATCH — four rows carry a wrong FK despite correct numeric metrics.

## Needs Follow-up

- The 2020 bronze has an unusual concentration of literal zero out-of-field counts, and the contract documents possible suppression-as-zero. Source evidence does not identify which individual zeros are suppressed, so this is not a proven transform fix. The machine-readable `zero_is_real: true` should be revisited if the publisher clarifies the historical suppression policy.

## Required Fixes

### Fix 1: Correct the 2023–2024 Gwinnett school key

- **Severity**: HIGH
- **Issue**: Four Gwinnett School of Mathematics, Science and Technology fact rows in 2023–2024 are assigned to inactive school 667/0808 instead of the source-supported 667/1019, causing incorrect school-dimension joins.
- **Evidence**: `data/bronze/education/gosa/educator_qualifications_out_of_field_teachers/educator_qualifications_out_of_field_teachers_2023.csv` and `_2024.csv` contain the 52-character-truncated school name; same-year `data/bronze/education/gosa/certified_personnel/certified_personnel_2023.csv` and `_2024.csv` identify the full name as 667/1019. The 2023 and 2024 gold school files instead contain the `total` and `low_poverty` rows at 667/0808. `_educator_lookups.py:639-651` pins this truncation only in 2025, allowing the earlier years to fall through to 0808; the 2025 gold already demonstrates the correct 1019 binding.
- **Location**: `src/etl/education/gosa/educator_qualifications_out_of_field_teachers/transform.py:628` (name-resolution call; pin implemented in `src/etl/education/gosa/_educator_lookups.py:639-651`)
- **Suggested fix**: Make the resolution path bind this exact truncated Gwinnett name to 667/1019 in 2023 and 2024 as well as 2025, preferably by extending the shared resolver's guarded pin. Rerun this transform and validation; since these are approved years, handle the resulting gold-baseline change through the topic approval process.

## Notes

- This is an audit-only report. No transform, bronze, gold, contract, validator, dimension, or other repo file was edited during the review.
- Numeric equality between a replayed transform and gold proves reproducibility, not semantic correctness of name resolution; the same-year coded source is why Fix 1 remains required.
