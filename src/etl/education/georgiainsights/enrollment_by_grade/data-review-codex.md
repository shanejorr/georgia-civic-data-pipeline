# Data Review: enrollment_by_grade

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 38,430 FY2027 fall rows match bronze exactly; the 51 held-year Parquet files are byte-identical to the approved FY2010–2026 baseline. No transformation accuracy defects found.

## Summary

- Review date: 2026-11-10 (America/New_York).
- Review mode: Contract-and-manifest-first, independent refresh audit.
- Scope: bronze → transform.py → contract → validator → gold, emphasizing the new October 6, 2026 count (`year=2027`, fall only) and changes to held years.
- Artifact freshness: FRESH — transform mtime `2026-11-11T02:48:15.714044+00:00`; manifest generated `2026-11-11T02:48:36.837256+00:00`; contract mtime `2026-11-11T02:48:36.957422+00:00`; validation timestamp `2026-11-11T02:48:38.408552+00:00`. These UTC times fall on November 10 locally. Bronze and all 54 gold Parquet files precede the manifest.
- Independently parsed all 70 CSVs with Python's CSV reader, checked all 1,429,005 source count cells, and reconstructed the complete expected natural-key/value records without calling the topic transform. Every one of the 1,317,030 actual gold rows matched, with no missing, extra, duplicated, or changed records.
- Independently recomputed the approval hash over only `year=2010`–`year=2026`: `c7069fec65263869ffce8f36cb1726d64c63900d0bf4d76b6b84c1b5ded67f9a`, exactly matching `topic-status.yaml`'s approved baseline. All 68 held bronze hashes also match the HEAD profiling document. There are no held-year data changes to investigate.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/enrollment_by_grade/transform.py`, including its diff against HEAD.
- Contract: `contracts/education/enrollment_by_grade.odcs.yaml`, including its diff against HEAD.
- Bronze files: all 70 CSVs in `data/bronze/education/georgiainsights/enrollment_by_grade/`: the District/School pair for each fall FY2010–2027 and spring FY2010–2026. The refreshed files are `FTE Enrollment by Grade Fiscal Year2027-1 District.csv` and `FTE Enrollment by Grade Fiscal Year2027-1 School.csv`.
- Gold files: all 54 files under `data/gold/education/enrollment_by_grade/year=2010/` through `year=2027/`, each partition containing `schools.parquet`, `districts.parquet`, and `states.parquet`.
- Manifest: `data/gold/education/enrollment_by_grade/_transform_manifest.json`.
- Validation report: `data/gold/education/enrollment_by_grade/_validation.json`.
- Dimensions: `data/gold/education/_dimensions/districts.parquet` and `schools.parquet`.
- Supporting context: the bronze structure document, `topic-status.yaml`, `CLAUDE.md`/`AGENTS.md`, `src/etl/CLAUDE.md`, `src/etl/education/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, the prescribed workflow/standards skills and code-review checklist, and relevant shared grade, deduplication, export, geography-nulling, manifest, schema-hash, validator and approval-hashing implementations.
- Prior Claude/Codex review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — all 54 files have exactly `year`, `district_code`, `school_code`, `enrollment_period`, `grade_level`, `num_students`, in that order. Types are `Int32`, `String`, `String`, `String`, `String`, `Int64`.
- Column roles and grain: PASS — year, district FK, school FK, two categoricals, and one count metric; unique grain is `(year, district_code, school_code, enrollment_period, grade_level)`. Geography NULLs correctly represent aggregate levels. `num_students` is the sole key metric; both categoricals are grain contributors.
- Metric units and derived quality checks: PASS — `num_students` has `unit=count`, remains unscaled, is non-negative and non-null. All 11 quality entries declare `type: sql`.
- Categorical enums: PASS — actual gold, manifest and contract agree on `fall`/`spring` and the 15 grade codes `pk`, `k`, `01`–`12`, `all`. All per-value coverage counts and first/last years were checked against actual Parquet. Fall ends in 2027; spring ends in 2026.
- Detail levels and layout metadata: PASS — schools/districts/states, default schools, year partitioning, local server path and `education/enrollment_by_grade/year={year}/{detail}.parquet` match disk. Available years and year range are FY2010–2027 with no gaps. Purpose, summary and year description explicitly explain fall-only FY2027. Snapshot non-additivity is declared.
- Foreign-key descriptors: PASS — districts join on `district_code`; schools join on the full `(district_code, school_code)` key. NULL semantics correctly state no source suppression and real reported zeros.
- Schema hash/version consistency: PASS — independently recomputed `78fcbea4c8f1e76a69318a2e5fa50e3cfbecd810b2122e50c025fe4a36f267fe`. It and version `1.1.0` match HEAD; the refresh changes coverage and descriptions without changing schema.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp follows the manifest; `passed=true`, 24 passes, 0 failures, 0 warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all explicitly pass; schema check covers all 54 Parquet files and quality SQL covers all 11 contract checks. The FK implementation uses composite school keys.
- Validator warnings explained: N/A — none reported.
- §15b quality-check coverage (cross-column invariants authored): PASS — authored checks enforce total versus 14 grades, complete 15-row entity blocks, non-null periods/counts, both periods somewhere in the complete dataset, state versus district totals, and school versus district totals. The dataset-wide period check correctly allows the newest year to be fall-only; FY2027 coverage was separately verified directly against bronze.

## Manifest Verification

- Files processed coverage: PASS — the 70 CSV names exactly equal `files_processed` and the profiling checksum inventory; recorded rows and columns match independent CSV reads for every file. One raw header per file type across all years confirms a single layout. Both new preambles say `Fiscal Year 2027-1` and `October 6, 2026 (FTE 2027-1)`.
- Categorical and recode coverage: PASS — every effective grade-map entry has the expected meaning: `Grade PK→pk`, `Grade KK→k`, `Grade 01`–`Grade 12→01`–`12`, and `Total→all` via the literal `all`. Cycle `1→fall`, `3→spring` agrees with preambles. Both `unmapped_count` values are zero; no read-loss events exist.
- Row-count reconciliation: PASS — 95,267 raw rows, 7,430 redundant School-file System Total rows filtered before expansion, 525 identical state cells removed after expansion: `(95,267 − 7,430) × 15 − 525 = 1,317,030`. FY2027 contributes `(2,803 − 240) × 15 − 15 = 38,430` rows. `total_filtered=0` is the shared tracker's expansion-sensitive derived field; actual removals are recorded in `filtered_explicit` with reasons. Those explicit events mix 7,430 wide rows and 525 long rows and must be applied at their respective stages.
- Metric stats sanity: PASS — per-year row counts, non-null counts, minima, maxima and rounded means exactly match actual gold. FY2027 range is 0–1,672,651, with 20,278 reported zero cells and no NULL counts. Each FY2027 grade code has 2,562 rows across the three detail levels.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every CSV feeds its filename year and period, cross-checked against its preamble. `_provenance.md` and `bronze-data-structure.md` are documentation, not ignored data inputs. No unexpected Parquet files exist.
- Filter accounting: PASS — all 7,430 removed `System Total` rows exactly equal the corresponding District-file rows on all 15 counts; FY2027 accounts for 240 of them. No substantive source observation is lost. Actual school identities are unique within every file and all school names have the four-digit code prefix.
- Join accounting: N/A for ETL — no joins or dimension enrichment occur. Independent downstream join checks found unique dimension keys and zero unmatched fact keys. All 258 district keys and 2,728 composite school keys resolve against 288 district and 4,378 school dimension rows. For FY2027, 240 district keys and 2,321 school pairs resolve one-to-one, with no multiplication. The 30 unused district and 1,650 unused school dimension keys are expected because dimensions cover other topics/years; they do not create facts.
- Deduplication accounting: PASS — only the two identical state copies collide: 15 cells per year/period, 525 overall and 15 in FY2027. Every pair agrees on its metric. The explicit higher-count tie-break therefore cannot change values. No district or school observations collide, before or after deduplication.
- Aggregation/unpivot accounting: PASS — 14 grade columns become 14 long rows, plus the published Total becomes `all`; every retained entity produces 15 rows. No averages or synthetic geographic aggregates are computed. Published totals equal component sums for every source row. Concrete duplicate and rollup recomputations appear below.

The following ledger accounts for each District/School file pair. The filename is `FTE Enrollment by Grade Fiscal Year{year}-{cycle} {District|School}.csv`, where fall is cycle 1 and spring is cycle 3. Raw columns include state copies and School-file System Totals. The System Total column counts wide rows removed; each pair also loses 15 duplicate long state cells. Gold columns count final rows.

| Year | Period | District raw | School raw | System Totals removed | School gold | District gold | State gold |
|---|---|---:|---:|---:|---:|---:|---:|
| 2010 | fall | 187 | 2,458 | 186 | 34,065 | 2,790 | 15 |
| 2010 | spring | 187 | 2,457 | 186 | 34,050 | 2,790 | 15 |
| 2011 | fall | 193 | 2,485 | 192 | 34,380 | 2,880 | 15 |
| 2011 | spring | 195 | 2,485 | 194 | 34,350 | 2,910 | 15 |
| 2012 | fall | 197 | 2,489 | 196 | 34,380 | 2,940 | 15 |
| 2012 | spring | 197 | 2,488 | 196 | 34,365 | 2,940 | 15 |
| 2013 | fall | 199 | 2,474 | 198 | 34,125 | 2,970 | 15 |
| 2013 | spring | 199 | 2,472 | 198 | 34,095 | 2,970 | 15 |
| 2014 | fall | 199 | 2,462 | 198 | 33,945 | 2,970 | 15 |
| 2014 | spring | 199 | 2,463 | 198 | 33,960 | 2,970 | 15 |
| 2015 | fall | 199 | 2,466 | 198 | 34,005 | 2,970 | 15 |
| 2015 | spring | 199 | 2,466 | 198 | 34,005 | 2,970 | 15 |
| 2016 | fall | 204 | 2,468 | 203 | 33,960 | 3,045 | 15 |
| 2016 | spring | 204 | 2,467 | 203 | 33,945 | 3,045 | 15 |
| 2017 | fall | 208 | 2,500 | 207 | 34,380 | 3,105 | 15 |
| 2017 | spring | 208 | 2,499 | 207 | 34,365 | 3,105 | 15 |
| 2018 | fall | 214 | 2,514 | 213 | 34,500 | 3,195 | 15 |
| 2018 | spring | 214 | 2,513 | 213 | 34,485 | 3,195 | 15 |
| 2019 | fall | 214 | 2,516 | 213 | 34,530 | 3,195 | 15 |
| 2019 | spring | 214 | 2,516 | 213 | 34,530 | 3,195 | 15 |
| 2020 | fall | 216 | 2,516 | 215 | 34,500 | 3,225 | 15 |
| 2020 | spring | 216 | 2,516 | 215 | 34,500 | 3,225 | 15 |
| 2021 | fall | 222 | 2,528 | 221 | 34,590 | 3,315 | 15 |
| 2021 | spring | 222 | 2,528 | 221 | 34,590 | 3,315 | 15 |
| 2022 | fall | 224 | 2,537 | 223 | 34,695 | 3,345 | 15 |
| 2022 | spring | 224 | 2,537 | 223 | 34,695 | 3,345 | 15 |
| 2023 | fall | 227 | 2,541 | 226 | 34,710 | 3,390 | 15 |
| 2023 | spring | 227 | 2,541 | 226 | 34,710 | 3,390 | 15 |
| 2024 | fall | 235 | 2,557 | 234 | 34,830 | 3,510 | 15 |
| 2024 | spring | 235 | 2,557 | 234 | 34,830 | 3,510 | 15 |
| 2025 | fall | 235 | 2,558 | 234 | 34,845 | 3,510 | 15 |
| 2025 | spring | 235 | 2,558 | 234 | 34,845 | 3,510 | 15 |
| 2026 | fall | 238 | 2,554 | 237 | 34,740 | 3,555 | 15 |
| 2026 | spring | 238 | 2,554 | 237 | 34,740 | 3,555 | 15 |
| 2027 | fall | 241 | 2,562 | 240 | 34,815 | 3,600 | 15 |

FY2027 stage counts: District read 241 → 241 retained → 3,615 long rows; School read 2,562 → 2,322 retained (2,321 schools plus state) → 34,830 long rows; concatenate 38,445 → remove 15 state twins → 38,430; geography nulling changes no row counts. There is no FY2027 spring file or gold row.

## Reconciliation Checks

- Artifact freshness: PASS — all 70 current bronze hashes match profiling, manifest inventory matches disk, timestamps are ordered, and no read-loss events exist.
- Contract freshness: PASS — current emitted contract describes the new year and correct period coverage, matches all actual schemas and value coverage, and has no `_metadata.json` dependency.
- Year coverage: PASS — fall FY2010–2027 and spring FY2010–2026; October 6, 2026 correctly belongs to ending fiscal/school year 2027.
- Row preservation: PASS — exhaustive key/value equality and the ledger explain all filtering, reshaping and deduplication.
- Column coverage: PASS — field lineage is complete: filename/preamble fiscal year → `year`; System ID → padded `district_code` or state NULL; School name prefix → `school_code`; cycle suffix → `enrollment_period`; grade headers/Total → `grade_level`; the corresponding integer cell → `num_students`. System Name and the school-name text are dimension attributes; no other source metrics or categoricals are discarded.
- Recode accuracy: PASS — all 15 grade mappings, both period mappings, whitespace state sentinels and four-digit school prefixes independently verified. FY2027's district IDs retain all 183 three-digit and 57 seven-digit codes.
- Asian-family demographic recodes (§5b): N/A — source and gold have no race axis.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic recoding/collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — exact six-column order checked in all files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — applicable names are `grade_level` and `num_students`.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): PASS — shared grade normalizer and map are used and recorded; subject is absent.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — all grades are row values, with published `all` kept separate.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — zero orphan districts or composite school keys; dimension keys are unique.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — period and grade remain separate grain axes; total-grade semantics and snapshot non-additivity are documented; composite joins resolve without multiplication.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — natural keys, correct integer/string types, real zeros, no suppression markers or impossible negative counts, shared geography nulling, final-frame manifest stats, and validation after contract emission. No masks, weights or default-generated metrics exist.

## Spot Checks

Source line numbers below count physical lines, including the four-line preamble and header. New-file paths are relative to `data/bronze/education/georgiainsights/enrollment_by_grade/`; gold paths are relative to `data/gold/education/enrollment_by_grade/`.

### Check 1: FY2027 district, year and kindergarten recode

- Bronze: `FTE Enrollment by Grade Fiscal Year2027-1 District.csv:6`, System ID `601`, Appling County: Total `3238`, Grade PK `214`, Grade KK `233`, Grade 01 `236`, Grade 12 `244`. Preamble gives October 6, 2026 and fiscal year 2027-1.
- Transform path: `transform.py:245–270` verifies year/cycle; `transform.py:307–326` assigns year, fall and district level; `transform.py:374–439` constructs keys, casts counts and reshapes grades.
- Gold: `year=2027/districts.parquet`, `(2027, '601', NULL, 'fall')`: `all=3238`, `pk=214`, `k=233`, `01=236`, `12=244`; all 15 counts match. The 14-grade sum is 3,238.
- Result: MATCH — preserved and reshaped; school year is not incorrectly labeled 2026.

### Check 2: School key, real zero and total formula

- Bronze: `FTE Enrollment by Grade Fiscal Year2027-1 School.csv:6`, `601`, `0103-Appling County High School`: Grade PK through Grade 08 are all `0`; grades 09–12 are `269, 218, 194, 244`; Total `925`.
- Transform path: `transform.py:353–383` extracts/preserves school key `0103`; `transform.py:384–439` casts and unpivots.
- Gold: `year=2027/schools.parquet`, district `601`, school `0103`, fall: zeros remain zero; `09=269`, `10=218`, `11=194`, `12=244`, `all=925`. Independently, `269 + 218 + 194 + 244 = 925`.
- Result: MATCH — all 15 rows preserved, leading zero retained, no zero-to-NULL conversion.

### Check 3: State twins collapse correctly

- Bronze: `FTE Enrollment by Grade Fiscal Year2027-1 District.csv:246` and `FTE Enrollment by Grade Fiscal Year2027-1 School.csv:2567` both carry whitespace System ID and identical state counts: Total `1672651`, Grade PK `48289`, Grade KK `108975`, Grade 09 `140511`, Grade 12 `124750`.
- Transform path: `transform.py:307–326` identifies state sentinel; `transform.py:511–570` collision-checks, records and removes state twins, then applies shared geography nulling.
- Gold: `year=2027/states.parquet` has exactly 15 fall rows with both geography keys NULL. The `all` pair `[1,672,651, 1,672,651]` produces one `1,672,651`, not their sum; `pk=48,289`, `k=108,975`, `09=140,511`, `12=124,750` also match. The 14 state grades sum to 1,672,651, as do the 240 district Total values. All 15 state-versus-district identities agree.
- Result: MATCH — identical duplicate observations validly collapsed, with no fabricated state aggregate.

### Check 4: Explicit filter disposition and school rollup

- Bronze: `FTE Enrollment by Grade Fiscal Year2027-1 School.csv:12`, district `601`, ` System Total`, Total `3238` and all 14 grades exactly equal District-file line 6. The six actual school totals immediately above it are `925, 338, 692, 752, 389, 142`.
- Transform path: `transform.py:328–352` removes this redundant wide aggregate before school-code extraction; the District-file row remains canonical.
- Gold: no phantom System Total school row exists; `year=2027/districts.parquet` retains one 15-row district block. Independent school-total recomputation is `925 + 338 + 692 + 752 + 389 + 142 = 3,238`. All 15 component sums match this district; all 240 FY2027 districts reconcile on every grade and Total.
- Result: MATCH — intentional filter verified; no legitimate enrollment is lost.

### Check 5: Earliest held year

- Bronze: `FTE Enrollment by Grade Fiscal Year2010-1 District.csv:6`, district `601`: Total `3537`, Grade PK `238`, Grade KK `283`, Grade 01 `278`, Grade 12 `212`.
- Transform path: the same single-layout read/key/unpivot path in `transform.py:225–439`.
- Gold: `year=2010/districts.parquet`, district `601`, fall: `all=3537`, `pk=238`, `k=283`, `01=278`, `12=212`. Entire held-year output also matches the approved byte hash.
- Result: MATCH — historical values unchanged.

### Check 6: Historical special identifier and missing name

- Bronze: `FTE Enrollment by Grade Fiscal Year2011-3 School.csv:2484`: System ID `7991893`, empty System Name, `1893-N/A`, Total `204`, Grade PK `12`, Grade 12 `43`.
- Transform path: `transform.py:353–390` extracts code `1893`, preserves the seven-digit district, excludes descriptive names and casts count cells. An absent descriptive name is not a row filter.
- Gold: `year=2011/schools.parquet`, `(2011, '7991893', '1893', 'spring', 'all')` has `num_students=204`; the independent full comparison also matches PK `12` and grade 12 `43`.
- Result: MATCH — state-school split-era identity and observation survive.

### Check 7: Latest held spring remains separate

- Bronze: `FTE Enrollment by Grade Fiscal Year2026-3 District.csv:6`, district `601`: Total `3288`, Grade PK `210`, Grade KK `240`, Grade 12 `260`.
- Transform path: `transform.py:450–466` maps cycle 3 to spring; the common reshape preserves each count independently of fall.
- Gold: `year=2026/districts.parquet`, district `601`, spring: `all=3288`, `pk=210`, `k=240`, `12=260`. No FY2027 spring rows are introduced.
- Result: MATCH — held spring coverage and values unchanged.

## Notes

- This is a local artifact audit. It establishes fidelity to the held publisher CSVs and the recorded approval baseline; it does not independently verify GaDOE's underlying headcount collection or re-download public files.
- The operational AST differs from HEAD only in `transform_file`'s manifest era label and `_emit_contract_and_readme`'s coverage descriptions; the per-file value transformation and main pipeline are unchanged after removing docstrings/comments. Byte equality independently proves no held-year output regression.
- Only this report was written. No transform, bronze, gold, contract, validation report, shared utility or other review report was modified or regenerated.
