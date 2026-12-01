# Data Review: georgia_milestones_end_of_grade

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2026 refresh faithfully represents the three new workbooks. All published 2026 subject rows and metrics reconcile to gold; the withheld ELA-family blocks are correctly excluded and recorded.

## Summary

- Review date: 2026-10-24 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, prioritizing 2026
- Artifact freshness: FRESH — all 33 bronze-file SHA-256 hashes match the bronze inventory; the manifest covers all 33 files, and validation follows the manifest.
- Limitation: full cell-level source-to-gold comparison was performed for 2026 published subject blocks. Earlier schema eras received source inspection, representative row traces, and contract/manifest/validator coverage, not a second exhaustive cell comparison.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/georgia_milestones_end_of_grade/transform.py`
- Contract: `contracts/education/georgia_milestones_end_of_grade.odcs.yaml`
- Bronze files: all 33-file inventory and SHA-256 hashes; direct workbook inspection of the three 2026 files, plus 2015, 2018, 2021, 2022, 2024, and 2025 files
- Gold files: all 33 `data/gold/education/georgia_milestones_end_of_grade/year=*/*.parquet` files for schema/counts; direct values in 2026 and representative earlier partitions
- Manifest: `data/gold/education/georgia_milestones_end_of_grade/_transform_manifest.json`
- Validation report: `data/gold/education/georgia_milestones_end_of_grade/_validation.json`
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `data/bronze/education/georgiainsights/georgia_milestones_end_of_grade/bronze-data-structure.md`, repo ETL and cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — all 33 files have the contract's 23 columns in order.
- Column roles and grain: PASS — `year`, composite geography keys, `grade_level`, `subject`, and `assessment_type` define the natural grain; metrics have the declared types. There are no demographic rows in bronze.
- Metric units and derived quality checks: PASS — counts, score, percentile, and 0–1 proportions have appropriate units and range checks. The contract has 35 quality checks, including proficiency sums, cumulative shares, Lexile complement, SGP bands, SGP count <= tested count, and era constraints.
- Categorical enums: PASS — grade, subject, and assessment enums cover the actual gold distinct values; 2026 contains only `eog` and the four released academic subjects.
- Detail levels and layout metadata: PASS — three files per represented year (`schools`, `districts`, `states`), 2015–2026 excluding 2020; contract path template and default detail agree with disk.
- Foreign-key descriptors: PASS — district and composite `(district_code, school_code)` school descriptors agree with dimension contracts and validator resolution.
- Schema hash/version consistency: PASS — emitted contract version 1.1.0 and schema hash `809585caadc31c223e2d1014c4f7c664c242540eb5dbd005b88f02aad2a1c0c7`; the refresh adds data and coverage prose, with no new fact column or enum value.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-25T03:29:44Z`; validation timestamp `2026-10-25T03:30:40Z`, `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 23 pass, 0 fail; all 35 quality checks pass; 244 district keys and 2,108 composite school keys resolve.
- Validator warnings explained: PASS — one warning groups 11 null-rate spikes. The 2026 Lexile nulls follow the source's fully withheld ELA and Reading Status blocks; older score/Lexile spikes reflect published era and block coverage. The 2026 source-to-gold comparison found no cast-induced nulls in released blocks.
- §15b quality-check coverage (cross-column invariants authored): PASS — partition/complement and era checks are present and passing.

## Manifest Verification

- Files processed coverage: PASS — 33 current bronze files and 33 manifest entries, with no missing or extra file; all 33 documented checksums match current files. The 2026 entries are School 28,893, State 15 after 17 all-null state block rows were removed by the reader, and System 7,067.
- Categorical and recode coverage: PASS — all three categorical ledgers have `unmapped_count: 0`; actual 2026 headers map to the declared subject and assessment values. The grade values 3–8 map to `03`–`08`.
- Row-count reconciliation: PASS — manifest `total_bronze=343,919`, `total_gold=246,252`; actual gold also has 246,252 rows. The 2026 ledger is detailed below.
- Metric stats sanity: PASS — 2026 ranges fit the contract; released proportions are on the 0–1 scale, scale scores and SGP medians retain native scales. The source's `--` markers become null.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one State, System, and School source per each of 11 years; all have matching gold partitions. The 2026 raw block-row total is 35,992: State 32, System 7,067, School 28,893. The manifest starts at 35,975 because the state reader already removed 17 withheld rows before `record_file`.
- Filter accounting: PASS — 2026 withheld rows are Reading Status 6/1,329/5,650, ELA 6/1,329/5,650, and SGP ELA 5/1,105/4,399 (State/System/School). Every cell in those three blocks is `--`, including the state cells; the source supplies no released ELA values. Total withheld rows: 19,479. They are recorded under distinct withheld reasons, not mistaken for small-population suppression. Non-ELA fully suppressed school and district cells remain as null-valued observations where the block has released data elsewhere.
- Join accounting: PASS — the 2026 SGP Mathematics source has 5,509 unique keys (5/1,105/4,399 by level), all matching exactly one Mathematics parent; no unmatched child key or duplicate parent/child key. Reading Status and ELA have identical 6,985-key sets; SGP ELA's 5,509 keys all belong to ELA. The shared 2015 charter promotion is confined to that era; 2026 identifiers require no promotion.
- Deduplication accounting: PASS — 2026 source parent keys and gold keys are unique at each level; no 2026 row is removed by deduplication. The transform checks divergent natural-key collisions before defensive deduplication.
- Aggregation/unpivot accounting: PASS — wide source rows expand into subject blocks. After the 19,479 withheld rows are removed, 5,509 SGP Mathematics rows fold one-to-one into Mathematics, giving `35,992 - 19,479 - 5,509 = 11,004` gold rows: 10 State, 2,199 district, 8,795 school. This fold copies the SGP metrics; it does not average or sum values.

## Reconciliation Checks

- Artifact freshness: PASS — checksum, inventory, partition years, manifest, and validator agree.
- Contract freshness: PASS — contract was emitted in the same run as the manifest and gold; no `_metadata.json` dependency.
- Year coverage: PASS — 2015–2019 and 2021–2026, no 2020 source or gold.
- Row preservation: PASS — independent 2026 workbook scan finds exactly one gold row for every Mathematics, Science, Social Studies, and HS Physical Science source row at each level. No missing or duplicate 2026 gold key.
- Column coverage: PASS — all released source metric subheaders map to 2026 gold metrics. Independent comparison of every released 2026 parent and SGP Mathematics metric cell found zero value mismatches, including source suppression cells and percentage division by 100.
- Recode accuracy: PASS — 2026 `Mathematics`, `Science`, `Social Studies`, `HS Physical Science`, and `SGP Mathematics` map correctly; all assessment types are `eog` and grades retain zero-padded strings.
- Asian-family demographic recodes (§5b): N/A — source has no demographic fields.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — source has no demographic fields.
- Demographic collision aggregation before dedup (§5): N/A — source has no demographic field.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual parquet starts `year`, `district_code`, `school_code`, `grade_level`, `subject`, `assessment_type`, then metrics.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none occur in parquet.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable names follow the standard; `num_sgp_received` is the topic's published SGP count spelling.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): PASS — both are called before validation/export.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — subject and grade are row keys.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — validator checks district and composite school keys; demographic is not applicable.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — roles, categorical enums, natural key, and composite school descriptor align.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — 2026 identifiers remain strings; counts are Int64, year Int32, metrics Float64; suppression nulls, year partitions, geography nulling, manifest stats, and source scale are consistent.

## Spot Checks

### Check 1 — 2026 district Mathematics

- Bronze: `Spring-2026-EOG-System-Level-All-Grades.xlsx`, `System - Grade 3`, first data row, System Code `601`: Mathematics Number Tested `236`, Mean Scale Score `543.9406779661017`, `% Beginning Learner` `5.932203389830509`.
- Transform path: `_unpivot_blocks` (lines 882–994), `_cast_and_scale_metrics` (826–850), export in `main` (1653–1656).
- Gold: `year=2026/districts.parquet`, key `(601, 03, mathematics, eog)`: `num_tested=236`, `avg_scale_score=543.9406779661017`, `pct_beginning_learner=0.059322033898305086`.
- Result: MATCH — preserved and scaled.

### Check 2 — 2026 school Mathematics and suppressed Physical Science

- Bronze: `Spring-2026-EOG-School-Level-All-Grades.xlsx`, `School - Grade 8`, first data row `(601, 0195)`: Mathematics Number Tested `268`, Mean Scale Score `537.3805970149253`, `% Proficient Learner` `32.83582089552239`; the same row's HS Physical Science cells are all `--`.
- Transform path: `_unpivot_blocks` (882–994), `_cast_and_scale_metrics` (826–850), group filter (1332–1362). Physical Science remains because other entities in that grade/level have released values.
- Gold: `year=2026/schools.parquet` has Mathematics `268`, `537.3805970149253`, `0.3283582089552239`, and a Physical Science row for `(601, 0195, 08)` with null metrics.
- Result: MATCH — released row preserved; ordinary small-population suppression kept as null, not dropped.

### Check 3 — 2026 state SGP fold and withheld ELA

- Bronze: `Spring-2026-EOG-State-Level-All-Grades.xlsx`, `State - Grade 8`, Mathematics Number Tested `126997`, Mean Scale Score `528.2986054788696`, SGP Mathematics Number Received SGP `120070`, SGP Median `50`; ELA, Reading Status, and SGP ELA cells are all `--`.
- Transform path: state all-null drop (853–875), withheld detection (1267–1295), and one-to-one SGP fold (1451–1537).
- Gold: `year=2026/states.parquet`, `(08, mathematics, eog)` has `num_tested=126997`, `avg_scale_score=528.2986054788696`, `num_sgp_received=120070`, `sgp_median=50`; there is no 2026 ELA row.
- Result: MATCH — two source blocks collapse to one parent row without changing the source measures; withheld rows have an explicit disposition.

### Check 4 — earlier schema eras

- Bronze: 2015 State Grade 3 ELA `131790` tested and mean `502.82381819561425`; 2018 State Grade 8 Reading Status `% Below Grade Level=26.757590777545047`; 2021 State Grade 8 Reading Status `% Below Grade Level=32.184737`; 2022 State Grade 8 Mathematics `134799` tested, mean `510.06260432199053`, standard deviation `56.47436679830531`; 2024 State Grade 8 Mathematics `130335` tested, mean `523.5536808992213`; 2025 State Grade 8 Reading Status `% Below Grade Level=31.821336582506902` and ELA tested `129674`.
- Transform path: structural reader dispatch (1194–1249), unpivot, Reading Status / SGP folds, scale conversion.
- Gold: corresponding State rows match the counts/scores and show Lexile shares `0.2675759077754505` (2018), `0.32184737` (2021), `0.31821336582506904` (2025); 2022 standard deviation and 2024 Mathematics counts/scores match.
- Result: MATCH — representative checks cover the legacy single-sheet, Reading Status, consolidated, and SGP schemas.

## Notes

- `bronze-data-structure.md` retains some superseded early-era narrative in its body, but its later corrections and the actual source files agree with the transform. This did not produce a 2026 data defect.
- The report is an accuracy review of the current local files. A later GaDOE re-issue of 2026 ELA results would change the bronze checksums and require a new transform and review.
