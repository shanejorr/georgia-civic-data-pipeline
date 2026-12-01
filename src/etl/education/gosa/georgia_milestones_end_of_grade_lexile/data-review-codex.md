# Data Review: georgia_milestones_end_of_grade_lexile

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source row, key, and metric value; the full 2015–2025 bronze-to-gold reconciliation also has no discrepancies.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, with priority on the new 2025 (2024-25 school year) file
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all ten CSV checksums match the 2026-10-25 bronze profile; the current transform predates the manifest and contract, and validation follows the manifest.
- Independently matched all 67,818 bronze rows to gold on natural keys and compared all five metrics, including NULLs. There were no missing or extra keys and no metric mismatches. The 2025 subset contributes 6,910 exact matches.

## Files Reviewed

- Transform: `src/etl/education/gosa/georgia_milestones_end_of_grade_lexile/transform.py`
- Contract: `contracts/education/georgia_milestones_end_of_grade_lexile.odcs.yaml`
- Bronze files: all ten `data/bronze/education/gosa/georgia_milestones_end_of_grade_lexile/georgia_milestones_end_of_grade_eog_lexile_scores_YYYY.csv` files for 2015–2019 and 2021–2025, with detailed inspection of 2015, 2021, 2024, and 2025
- Gold files: all 30 `year=YYYY/{schools,districts,states}.parquet` files under `data/gold/education/georgia_milestones_end_of_grade_lexile/`
- Manifest: `data/gold/education/georgia_milestones_end_of_grade_lexile/_transform_manifest.json`
- Validation report: `data/gold/education/georgia_milestones_end_of_grade_lexile/_validation.json`
- Supporting docs: `data/bronze/education/gosa/georgia_milestones_end_of_grade_lexile/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, the ETL standards and education domain instructions, and the districts and schools dimension contracts and Parquet files
- Semantic cross-check: 2024 and 2025 EOG by-grade achievement gold, restricted to `demographic=all` and `subject=english_language_arts`.

## Contract Verification

- Schema/parquet column match: PASS — the ten contract properties equal the ten columns, in order and type, in every inspected gold file; the validator confirms all 30 files.
- Column roles and grain: PASS — `year`, two education geography FKs, `grade_level`, `subject`, then five metrics; the natural key is `(year, district_code, school_code, grade_level, subject)` with aggregate geography NULLs. `avg_lexile_score` is the key metric and `num_with_lexile` its denominator count.
- Metric units and derived quality checks: PASS — four nonnegative counts and one Lexile score bounded to 0–2000; the contract also checks average/count co-nullness and the three source-supported count inequalities, including the 2025 tolerance of three for `num_with_lexile` over `num_tested`.
- Categorical enums: PASS — six `grade_level` values `03`–`08` and sole `subject` value `english_language_arts` match source, manifest, and gold. `detail_level` is encoded by file, not a gold column.
- Detail levels and layout metadata: PASS — schools, districts, and states exist for every source year; the `year={year}/{detail}.parquet` path, default schools detail, and `2015-2025` range agree with disk. There is correctly no 2020 partition.
- Foreign-key descriptors: PASS — district joins on `district_code`; school joins on composite `(district_code, school_code)`.
- Schema hash/version consistency: PASS — contract version `1.1.0`, hash `971f8f1c82d6b245c78083940fd83a5c5f13c30c86c1051d6cc24a1426f20420`, and 2025 example queries are present; current contract, manifest, and gold were emitted after the current transform file and pass contract schema validation.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-25T15:08:40.963368+00:00`; validation timestamp `2026-10-25T15:10:18.370693+00:00`, with `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all reported checks pass, including `contract_parquet_schema`, `grain_uniqueness`, `contract_quality_sql`, `foreign_keys`, and `canonical_vocabulary`.
- Validator warnings explained: N/A — no validator warnings. The transform documents the post-2020 `num_without_lexile` NULL spike and logs the 18 source-published 2025 count exceptions; neither is a validation failure.
- §15b quality-check coverage (cross-column invariants authored): PASS — average/count co-nullness, midpoint subset, without-Lexile subset, and the year-scoped with-Lexile bound are authored as SQL checks. A `with + without = tested` identity is correctly absent: published values violate it, including both unsuppressed 2025 `NO_LEXILE_SCORE` cells.

## Manifest Verification

- Files processed coverage: PASS — ten CSV files on disk, ten matching `files_processed` entries with the same years, row counts, and twelve-column header; their SHA-256 values all match the bronze profile. No source data file is ignored. Physical CSV line counts equal parsed rows plus one header in every year; no `read_loss` event exists.
- Categorical and recode coverage: PASS — three observed detail labels and six grades agree with actual CSV distinct values. The subject is a documented EOG ELA constant. Each mapping has `unmapped_count: 0`, and its produced values agree with gold and the relevant contract enums.
- Row-count reconciliation: PASS — `total_bronze = total_gold = 67,818`, `total_filtered = 0`, ten years. Each yearly manifest count agrees with its CSV and three Parquet files; all expansion factors are 1.0.
- Metric stats sanity: PASS — 2025 manifest non-NULL counts and min/max equal actual Parquet values for all five metrics. Source has 114 `TFS` cells each for tested, with-Lexile, and average; 437 for midpoint; and 6,908 for without-Lexile. Gold has exactly those NULL counts. All counts are nonnegative and 2025 averages span 364.6–1432.3.

## Row and Join Accounting

| Year | Bronze | Schools | Districts | States | Gold | Missing/extra keys | Metric mismatches |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2015 | 6,641 | 5,471 | 1,164 | 6 | 6,641 | 0 | 0 |
| 2016 | 6,664 | 5,481 | 1,177 | 6 | 6,664 | 0 | 0 |
| 2017 | 6,692 | 5,493 | 1,193 | 6 | 6,692 | 0 | 0 |
| 2018 | 6,741 | 5,519 | 1,216 | 6 | 6,741 | 0 | 0 |
| 2019 | 6,758 | 5,533 | 1,219 | 6 | 6,758 | 0 | 0 |
| 2021 | 6,768 | 5,514 | 1,248 | 6 | 6,768 | 0 | 0 |
| 2022 | 6,846 | 5,580 | 1,260 | 6 | 6,846 | 0 | 0 |
| 2023 | 6,881 | 5,599 | 1,276 | 6 | 6,881 | 0 | 0 |
| 2024 | 6,917 | 5,613 | 1,298 | 6 | 6,917 | 0 | 0 |
| **2025** | **6,910** | **5,601** | **1,303** | **6** | **6,910** | **0** | **0** |

- Bronze file/year disposition: PASS — one CSV per listed year, one source row per entity and grade, all retained. The 2025 school/district/state grade counts reconcile: `03` 1,255/221/1; `04` 1,259/219/1; `05` 1,253/217/1; `06` 613/218/1; `07` 609/216/1; `08` 612/212/1.
- Filter accounting: N/A — no source-row filter. No source value is silently dropped by a read, map, or cast; all nonnumeric 2025 metric tokens are `TFS` and become NULL.
- Join accounting: N/A for transformation — it has no row-producing join or lookup. Independent 2025 dimension probes found 0 unmatched among 230 district keys and 1,816 composite school keys; dimension key tables have 0 duplicate keys. Validation checks FKs across all years.
- Deduplication accounting: PASS — source and gold both have 0 duplicate natural-key groups in every year. Deduplication removes 0 rows; its tie-break has no effect on these files.
- Aggregation/unpivot accounting: N/A — state and district aggregates are published as their own bronze rows; the transform neither collapses nor expands source rows and does not recompute their averages. Each source aggregate is compared directly with its gold row.

## Reconciliation Checks

- Artifact freshness: PASS — profile lists exactly the present CSV inventory and all ten SHA-256 checksums match; manifest, contract, validation report, and 30 gold files describe this same run.
- Contract freshness: PASS — emitted from the current transform/gold run and validation passed; no `_metadata.json` dependency.
- Year coverage: PASS — source, manifest, contract availability, and gold contain 2015–2019 and 2021–2025; no 2020 or unexpected year.
- Row preservation: PASS — independent NULL-equal anti-joins found no missing or extra source keys in any year; comparison of all five cast metrics found zero mismatches across 67,818 rows.
- Column coverage: PASS — `SCHOOL_YEAR`, both geography codes, grade, and all five measures have direct lineage. `DETAIL_LEVEL` selects the output file. Both name columns belong to dimensions; the source year is represented by `year`. Fixed ELA subject is documented by the source's EOG Lexile scope.
- Recode accuracy: PASS — 2025 uppercase `ALL` yields NULL geography on six state and 1,303 district rows; earlier `All` does likewise. Grade codes remain zero-padded. Source `TFS` yields NULL, not zero or an invented value.
- Asian-family demographic recodes (§5b): N/A — source has no demographic field.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — fact has no demographic field.
- Demographic collision aggregation before dedup (§5): N/A — no demographic labels or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `district_code`, `school_code`, `grade_level`, `subject`, then five measures in contract and Parquet.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none occurs in gold.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable names are `num_tested`, zero-padded `grade_level`, ELA `subject`, `avg_lexile_score`, and count names with `num_` / `_or_above`.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): PASS — both are called and recorded in the manifest.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — grade is a row key; all five measure columns describe the same EOG Lexile cell.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — 2025 unmatched district keys 0 and unmatched `(district_code, school_code)` keys 0; no demographic FK applies.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — contract declares grade and subject enums, natural grain, and composite school FK; actual gold conforms.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — IDs remain strings, year is Int32, counts Int64, score Float64, suppressed cells are NULL, no percentage scaling is applied to counts or Lexile scores, and no impossible metric values were found.

## Spot Checks

### Check 1 — 2025 state aggregate and count exception

- Bronze: 2025 CSV, `State Level`, `ALL`/`ALL`, grade `04`: tested 124,338, with Lexile 124,341, midpoint 51,736, without Lexile 17, average 789.3.
- Transform path: `_resolve_year`, `_transform_era1` case-insensitive `ALL` nulling and direct metric casts; `null_aggregate_geography` and export to `states.parquet`.
- Gold: 2025 state grade `04`, both geography keys NULL, ELA subject, `124338 / 124341 / 51736 / 17 / 789.3` in the same metric order.
- Result: MATCH — published +3 with-Lexile excess is retained and satisfies the 2025-specific quality bound.

### Check 2 — 2025 school row with suppression and count exception

- Bronze: 2025 CSV, Bibb (`611`), Burdell (`0104`), grade `05`: `62 / 63 / 32 / TFS / 938`.
- Transform path: `_transform_era1` preserves string keys, uses shared grade and subject normalizers, and casts the five measures; `TFS` becomes NULL.
- Gold: 2025 school `(611,0104,05)`: `62 / 63 / 32 / NULL / 938.0`.
- Result: MATCH — no count was capped or fabricated.

### Check 3 — 2025 district `ALL` and suppressed measure

- Bronze: 2025 CSV, Bibb (`611`), district `INSTN_NUMBER=ALL`, grade `05`: `1625 / 1626 / 626 / TFS / 884.8`.
- Transform path: `_is_all_sentinel` nulls `school_code` before padding; explicit detail mapping sends row to `districts.parquet`.
- Gold: 2025 district `(611,NULL,05)`: `1625 / 1626 / 626 / NULL / 884.8`.
- Result: MATCH.

### Check 4 — prior suppression regime

- Bronze: 2021 CSV, Price Academy `(611,0307)`, grade `03`: all five source measures `TFS`.
- Transform path: all-string read and non-strict numeric casts preserve the row and NULL the measures.
- Gold: 2021 school `(611,0307,03)` exists with all five measures NULL.
- Result: MATCH.

### Check 5 — earliest file with empty fields

- Bronze: 2015 CSV, Price Academy `(611,0307)`, grade `04`: five empty metric cells.
- Transform path: `_transform_era1` retains the source key and casts empty cells to NULL.
- Gold: 2015 school `(611,0307,04)` exists with all five measures NULL.
- Result: MATCH.

### Check 6 — 2024 comparison cell

- Bronze: 2024 CSV, state grade `08`, title-case `All`: `142381 / 129724 / 79953 / 496 / 1163.8`.
- Transform path: same direct mapping and aggregate-geography handling used for 2025.
- Gold: 2024 state grade `08`: identical measures and NULL geography keys.
- Result: MATCH — the tested-count change into 2025 is present in source, not introduced by the refresh.

## Notes

- The 2025 Lexile `num_tested` equals the separate EOG by-grade achievement ELA, All Students count in all 6,796 cells where both publish a number: 6 state, 1,298 district, and 5,492 school cells. In 2024 only 4,600 of 6,808 jointly published cells were equal. This supports the contract's explanation of the 2025 counting-basis break; the Lexile transform itself does not join to that topic.
- Source publishes 18 cells where `STUDENTS_WITH_LEXILE > TOTAL_STUDENTS_TESTED` in 2025 (8 school, 8 district, 2 state; excess 1–3), versus none earlier. Manifest lists all 18, gold preserves them, and contract documents the exception. Source publishes `NO_LEXILE_SCORE` in only two 2025 cells; other 6,908 are `TFS` and NULL in gold.
- This is an audit of local, checksum-verified bronze files against local gold and contracts. Publisher acquisition and the meaning of its changed 2025 counting rule are documented in the bronze profile; they were not independently re-established from a fresh publisher download.
