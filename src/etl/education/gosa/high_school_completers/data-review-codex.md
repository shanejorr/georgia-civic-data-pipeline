# Data Review: high_school_completers

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source row and value, and a full independent reconciliation found no mismatch in any of the 15 years.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, with priority on school year 2024-25 (`year=2025`)
- Scope: bronze → `transform.py` → contract → validator → gold accuracy review
- Artifact freshness: FRESH — all 15 bronze SHA-256 values match the bronze profile; the manifest and contract were emitted after the current transform, and passing validation was written after the manifest. The bronze profile was edited later, but its recorded source inventory and checksums match the files actually transformed.

## Files Reviewed

- Transform: `src/etl/education/gosa/high_school_completers/transform.py`
- Contract: `contracts/education/high_school_completers.odcs.yaml`
- Bronze files: all 15 `data/bronze/education/gosa/high_school_completers/high_school_completers_2011.csv` through `high_school_completers_2025.csv`; the 2025 file received detailed review
- Gold files: all 45 Parquet files in `data/gold/education/high_school_completers/year=2011/` through `year=2025/`, three detail files per year
- Manifest: `data/gold/education/high_school_completers/_transform_manifest.json`
- Validation report: `data/gold/education/high_school_completers/_validation.json`
- Supporting docs: bronze `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, data-cleaning standards and review checklist, education ETL conventions, and workflow skill files

## Contract Verification

- Schema/parquet column match: PASS — all 45 files have the contract's eight columns in order: `year`, `district_code`, `school_code`, `demographic`, `completer_type`, `credential_type`, `num_completers`, `pct_of_credential_type`.
- Column roles and grain: PASS — year, three FKs, two topic categoricals and two metrics have the declared types and nullability; the six-column natural grain is unique. State geography is NULL/NULL and district geography has a NULL school code.
- Metric units and derived quality checks: PASS — `num_completers` is an Int64 nonnegative count, and `pct_of_credential_type` is a Float64 proportion in [0, 1]. Fourteen contract quality checks include the per-row denominator identity, count/percent co-presence, credential/cohort relationship, all-student share, and gender/race partitions.
- Categorical enums: PASS — actual gold values equal the nine demographic, two completer-type and six credential-type mapped values in the manifest; 2011 correctly has no general-education-diploma rows.
- Detail levels and layout metadata: PASS — schools, districts and states appear in all 15 year partitions, with no empty or unexpected Parquet files; partition and path metadata describe this layout.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)` school, and demographic descriptors match the domain/global dimension joins. The validator resolved all 202 district, 580 school and nine demographic keys across the full gold set.
- Schema hash/version consistency: PASS — contract `education.high_school_completers`, version `1.1.0`, hash `eaad9877ebafbad56cb0001268d4a0ef14cea222bcc9270c439aae86f6ecc975`, `year_range: 2011-2025`, and `available_years` through 2025 agree with the emitted layout and current transform declaration. No legacy metadata dependency is used.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `generated_at` 2026-10-25 04:16:57 UTC; validation timestamp 04:18:56 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passes, zero failures; all 14 contract quality checks passed.
- Validator warnings explained: N/A — zero warnings.
- §15b quality-check coverage (cross-column invariants authored): PASS — credential/cohort dependency, count/percent co-null direction, demographic total, gender/race count sums and rounded share sums, and row-level percentage identity are covered.

## Manifest Verification

- Files processed coverage: PASS — the manifest lists every one of the 15 current CSVs once, with correct columns, era and school-year ending year; 2025 has 35,370 rows in the `#RPT_NAME` era. No bronze file is omitted or ignored.
- Categorical and recode coverage: PASS — all observed source labels are present in the three manifest maps; every `unmapped_count` is zero. In particular, raw `Asian` maps to `asian_pacific_islander`, and `Native American/ Alaskan Native` maps to `native_american`.
- Row-count reconciliation: PASS — 514,350 bronze rows = 514,350 gold rows, zero filtered; all 15 annual counts match exactly. For 2025, 54 state + 9,828 district + 25,488 school = 35,370. Independent row-multiset comparison, including all keys and both metric values, found zero missing or extra rows in every year.
- Metric stats sanity: PASS — 2025 count range 10–125,516 (3,881 published, 31,489 NULL); proportion range 0.001–1 (5,732 published, 29,638 NULL), agreeing with source suppression. Earlier-year published zeros remain zeros; source blanks and `TFS` become NULL. No impossible value was found.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each CSV contains one matching `LONG_SCHOOL_YEAR`; 2011–2022 use the 11-column era and 2023–2025 add a constant report-name column. Per-file source and gold counts agree; there is no stale gold year.
- Filter accounting: N/A — no source rows are filtered, and all rows have a gold counterpart. Source names, presentation sort key and report name are excluded as non-fact fields, without removing their rows.
- Join accounting: N/A — the transform performs no merge or lookup; geography codes and categories are normalized directly. The independently checked output preserves 2025 school rows for 12 district codes without published district rollups, rather than fabricating rollups.
- Deduplication accounting: PASS — the pre-dedup natural key has zero duplicate groups in each CSV and across the nonoverlapping years; dedup removes zero rows. The documented count tie-break is therefore unused.
- Aggregation/unpivot accounting: N/A — the source is already long and the transform does not aggregate or unpivot rows. The percentage is scaled, not recomputed; the source's count-to-total formula was independently checked on all 3,881 testable 2025 rows (maximum one-decimal rounding deviation: 0.05 source percentage points).

## Reconciliation Checks

- Artifact freshness: PASS — all source hashes match the bronze profile, including 2025 SHA-256 `a7a44c17ac08d41c67c325571261253e0e93ed770fd0025c2a7cbc2aacd30491`; the manifest and validator are current relative to the transform and source files.
- Contract freshness: PASS — current contract follows the current transform and gold schema and contains the 2025 year; no `_metadata.json` dependency.
- Year coverage: PASS — 2011–2025 inclusive in bronze, manifest, contract and gold.
- Row preservation: PASS — exact full-row multiset reconciliation across all years, with zero unexplained loss, duplication or fabrication.
- Column coverage: PASS — every source fact key, categorical and metric maps to a gold column; `SCHOOL_DSTRCT_NM`, `INSTN_NAME`, `LABEL_SORT_ORDER`, and the constant Era 2 `#RPT_NAME` are legitimate non-fact exclusions.
- Recode accuracy: PASS — both completer labels, all six credential labels, all nine demographic labels and geography sentinels were compared against actual source distinct values and gold output.
- Asian-family demographic recodes (§5b): PASS — no separate Pacific Islander source label exists. In the 2025 state general-education-diploma group, the six race counts total 125,516, exactly the all-student count; the source's Asian count 6,765 appears under the combined gold key.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — the source and gold have one combined Asian/Pacific Islander race row per grain, no split Asian or Pacific Islander rows, and one row per other race/gender label.
- Demographic collision aggregation before dedup (§5): N/A — the nine source labels map one-to-one to nine canonical values; no collision or collapsed-row case exists.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified in actual 2025 Parquet and by the validator across all 45 files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16): PASS — `num_completers` and `pct_of_credential_type` use the established count and share naming; unrelated grade/subject/band fields are absent.
- Shared categorical utilities applied (§10a): N/A — there is no grade or subject column; the shared demographic normalizer is used.
- Tidy long format (§9): PASS — years, credentials and demographics are row keys, with no wide demographic/credential metrics.
- FK keys present in dimension tables (§13): PASS — validated against the districts, composite-key schools and demographics dimensions, including 2025's new `7820620`/`0620` school.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — the contract declares the observed natural grain, valid categorical values and dimension joins; missing district rollups are described rather than synthesized.
- Standards compliance (remaining §1–§16 items): PASS — string IDs preserve leading zeros and seven-digit charter codes, source 0–100 percentages are divided by 100, suppression becomes NULL, no impossible count/proportion values survive, and year partitioning follows the school year's ending calendar year.

## Spot Checks

### Check 1 — 2025 state total and denominator

- Bronze: `high_school_completers_2025.csv` line 35361 has `ALL`/`ALL`, General Education Diplomas, Total, `PROGRAM_TOTAL=125516`, `PROGRAM_PERCENT=100`.
- Transform path: `transform_file()` lines 416–507 parses `2024-25` as 2025, nulls aggregate geography, maps categories and divides the percent by 100.
- Gold: `year=2025/states.parquet` has `year=2025`, NULL/NULL geography, `all`, `graduates`, `general_education_diplomas`, count 125,516 and proportion 1.0.
- Result: MATCH — preserved aggregate row; this is the denominator for the credential's subgroup shares.

### Check 2 — 2025 Asian-family recode and formula

- Bronze: 2025 line 35354, same state credential, `Asian`, count 6,765, percent 5.4; 6,765 / 125,516 × 100 = 5.389... and rounds to 5.4. The six published race counts sum exactly to 125,516.
- Transform path: `_map_demographics()` lines 342–379 remaps source `Asian` to the combined category; `transform_file()` line 507 scales the percent.
- Gold: `year=2025/states.parquet` has `asian_pacific_islander`, count 6,765, proportion 0.054.
- Result: MATCH — recoded and scaled without adding a second race row.

### Check 3 — 2025 suppressed count with published percent

- Bronze: 2025 line 9866, district 601, school 0103, General Education Diplomas, Asian: `PROGRAM_TOTAL=TFS`, `PROGRAM_PERCENT=.4`.
- Transform path: all-string suppression-aware read and metric casts, lines 397–405 and 491–507.
- Gold: `year=2025/schools.parquet` key 601/0103, `asian_pacific_islander`, `general_education_diplomas`: `num_completers=NULL`, `pct_of_credential_type=0.004`.
- Result: MATCH — count suppressed, published share retained.

### Check 4 — new 2025 charter school without invented district row

- Bronze: 2025 line 34227, district 7820620, school 0620, General Education Diplomas, Total: count 48, percent 100; no `INSTN_NUMBER=ALL` row exists for this district.
- Transform path: direct school classification and ID formatting, lines 434–507; no rollup join or synthesis in `main()`.
- Gold: `year=2025/schools.parquet` has 7820620/0620, count 48, proportion 1.0, while `districts.parquet` has no 7820620 row.
- Result: MATCH — preserved school observation and correctly absent district aggregate.

### Check 5 — earlier-era padding and suppression

- Bronze: `high_school_completers_2011.csv` line 16 has district 601, school `103`, College Prep Endorsements, Hispanic, `TFS` count and 6.9 percent.
- Transform path: Era 1 detection, school-code `zfill(4)`, demographic/credential maps, NULL count and scaled percent, lines 408–507.
- Gold: `year=2011/schools.parquet` has school `0103`, `hispanic`, `diplomas_college_prep`, NULL count and 0.069 proportion.
- Result: MATCH — source school ID is normalized and its unsuppressed share retained.

### Check 6 — older cohort/credential semantics

- Bronze: `high_school_completers_2022.csv` line 35842 has state Special Education Diplomas, Other Completers, Total, count 189 and percent 100.
- Transform path: explicit cohort and credential maps plus percentage scaling, lines 463–507.
- Gold: `year=2022/states.parquet` has `other_completers`, `special_education_diplomas`, `all`, count 189 and proportion 1.0.
- Result: MATCH — percent is within this credential, not across the Other Completers cohort.

## Notes

- Independent reconciliation used direct CSV parsing and direct Parquet reads; it compared a multiset of every gold key and metric, including NULLs, for all 514,350 rows. It found no duplicate source natural keys, missing gold tuples or extra gold tuples.
- The bronze structure report's single `PROGRAM_PERCENT` field description still refers to a completer-type total; its summary and later ETL note, the transform, contract and source arithmetic correctly identify the denominator as the credential's Total demographic row. This documentation inconsistency does not change gold data.
