# Data Review: state_charter_accountability_designations

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 720 gold rows exactly match an independent reconstruction of the 240 bronze school-years; no lost, duplicated, fabricated or incorrectly recoded observations were found.

## Summary

- Review date: 2026-10-27
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — the bronze checksum matches its profiling and provenance records, the current transform predates the manifest, and passing validation follows the manifest.
- **Metric-free design honored:** there are no metric columns and no key metric. `designation` is a grain categorical. Metric units, ranges, percentage scaling, metric null-rate spikes, metric statistics and numeric formula checks are **N/A and were skipped**, as requested. The empty `metric_stats` object is correct; no numeric column should be added.
- Verification included an exhaustive, multiplicity-sensitive comparison of independently reconstructed source tuples against every gold row, a replay of transformation stages in memory, and an in-memory reconstruction of the emitted contract. No transform, contract, bronze, gold or validation artifact was written.

## Files Reviewed

- Transform: `src/etl/education/scsc/state_charter_accountability_designations/transform.py`.
- Shared source logic: `src/etl/education/scsc/_shared.py`.
- Contract: `contracts/education/state_charter_accountability_designations.odcs.yaml`.
- Bronze: `data/bronze/education/scsc/state_charter_accountability_designations/scsc_school_summary_data.csv` — all 240 records and all 13 fields; accompanying `bronze-data-structure.md` and `_provenance.md`.
- Gold: `data/gold/education/state_charter_accountability_designations/year={2020,2021,2022,2023,2024,2025}/districts.parquet` — all six files, all 720 rows.
- Manifest: `data/gold/education/state_charter_accountability_designations/_transform_manifest.json`.
- Validation report: `data/gold/education/state_charter_accountability_designations/_validation.json`.
- Dimensions: `data/gold/education/_dimensions/districts.parquet`, `data/gold/education/_dimensions/schools.parquet`, and their contracts under `contracts/education/_dimensions/`.
- Source references under `data/bronze/education/scsc/_reference/`: `scsc_data.zip`; `scsc_cpf_framework_2023-24.pdf`, PDF page 3; `scsc_cpf_report_all_schools_2022-23.pdf`, pages 99–100; `scsc_cpf_report_all_schools_2023-24.pdf`, pages 306–307; `scsc_cpf_report_all_schools_2024-25.pdf`, pages 123–124. PDF text was inspected directly without writing extracts.
- Supporting instructions: root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/education/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the cleaning standards/checklist and bronze-structure, transform, Claude-review, fix-from-reviews and full-pipeline workflow skills. Relevant reader, transformer, metadata, contract-emitter/reader and API-registry code was also inspected. Prior review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year`, `district_code`, `school_code`, `area`, `designation`, in that order; `Int32`, `String`, `String`, `String`, `String` respectively.
- Column roles and grain: PASS — roles are `year`, `fk_district`, `fk_school`, `categorical`, `categorical`. The declared grain includes `designation` by design. The stronger functional dependency, one designation per `(year, district_code, area)`, also holds and has an authored SQL check.
- Metric units and derived quality checks: N/A — no metrics or key metric. Both categoricals remain grain columns; neither is misclassified as a metric.
- Categorical enums: PASS — all three area values and all six designation values match explicit transform maps, manifest output and actual parquet distinct values. No inferred enum masks an unexplained fallback.
- Detail levels and layout metadata: PASS — only `districts`, default `districts`, year partitioning, the local-gold server, `education/state_charter_accountability_designations/year={year}/{detail}.parquet`, available years 2020–2025 and no year gaps all match disk.
- Foreign-key descriptors: PASS — district FK targets `districts.district_code`; the school FK correctly declares the composite `(district_code, school_code)` target. School codes are intentionally NULL on all district rows.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed hash `943b7ac448d370ab3c5e83be73d3ab2b1ef91a7377979b0272928b96f858733b` matches. Rebuilding the entire contract in memory from the current transform's authored declaration produced an object equal to the current YAML.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-27T16:59:00.819648+00:00`; validation `2026-10-27T16:59:30.607808+00:00`; `passed: true`, 20 passes, zero failures and zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all are recorded passing. Independently executing all nine contract SQL checks against current parquet also passed: `non_empty` returned 720 and each violation-count query returned zero.
- Validator warnings explained: N/A — none. The percentage and metric null-rate checks explicitly report no applicable columns; demographic validation is also skipped because no demographic column exists.
- §15b quality-check coverage: PASS — checks enforce always-NULL school codes; one designation per school/year/area; all three areas per school-year; academic-only `exceeds`, `varied` and `not_rated`; `exceeds`/`varied` starting in 2024; and all 2020 academic rows being `not_rated`. Enum checks and a nonempty-table check bring the total to nine.

## Manifest Verification

- Files processed coverage: PASS — the only source CSV is recorded once per data year, with matching 13-column inventory and counts. The two Markdown files are documentation and are explicitly excluded from ingestion. No source CSV is unaccounted for.
- Categorical and recode coverage: PASS — actual raw distinct values agree with the recorded maps; both `unmapped_count` values are zero. The shared reader merges 32 empty academic cells and one literal `NA` into NULL; the transform deliberately maps those 33 cells to `not_rated`, recording them as `(empty or NA)`.
- Row-count reconciliation: PASS — 240 bronze records become 720 gold rows, exactly 3× in every year. Replaying the stages in memory reproduces the entire manifest except its generation timestamp, including file records, row counts, maps and notes. No read-loss events exist; independent CSV and shared-reader counts are both 240.
- Metric stats sanity: N/A — `metric_stats: {}` is intentional for this metric-free topic.

The exhaustive designation reconciliation across the three source columns is:

| Raw source designation | Gold designation | Source cells | Gold rows |
| --- | --- | ---: | ---: |
| Exceeds | `exceeds` | 36 | 36 |
| Meets | `meets` | 444 | 444 |
| Approaches | `approaches` | 119 | 119 |
| Does Not Meet | `does_not_meet` | 75 | 75 |
| Varied | `varied` | 13 | 13 |
| Empty / literal NA | `not_rated` | 32 + 1 | 33 |
| **Total** | | **720** | **720** |

The three source column names map exactly to `academic`, `financial` and `operations`, with 240 gold rows per area. Only academic has `exceeds`, `varied` or `not_rated`.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one schema era, six school years; every source record survives as one row per area. The academic vocabulary changes in gold 2024 and both sides of that change were checked.
- Filter accounting: N/A — no source observations are intentionally filtered. All validation-helper filters identify invalid rows or count academic NULL cells; they do not remove observations. There is therefore no filtered-row negative trace to perform.
- Join accounting: PASS — the transform performs no enrichment join, crosswalk or name lookup. All 51 distinct district keys resolve to a dimension with 284 unique keys; joining all facts to it preserves exactly 720 rows. The 233 unreferenced dimension rows are other districts and harmless. All 51 referenced charter districts have exactly one school; the schools dimension has 4,374 distinct composite keys in 4,374 rows. NULL school FKs deliberately require no school match.
- Deduplication accounting: PASS — zero duplicate `(system_id, school_year)` source groups; zero duplicate school/year/area groups before and after deduplication; 720 rows in and 720 out. `sort_col="designation"` never selects between competing observations. No valid outcome is collapsed.
- Aggregation/unpivot accounting: PASS — `_unpivot_designations` at lines 247–293 expands each source record into exactly three observations. Harmonization/concatenation preserve 720 rows; shared geography nulling preserves 720 rows; export partitions them without further expansion or loss. There is no aggregation or collapsed-row case requiring a numeric formula trace.

All output is district detail, with `school_code` NULL:

| Gold year | Bronze school-years | Academic rows | Financial rows | Operations rows | Final gold rows | Removed rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2020 | 30 | 30 | 30 | 30 | 90 | 0 |
| 2021 | 35 | 35 | 35 | 35 | 105 | 0 |
| 2022 | 37 | 37 | 37 | 37 | 111 | 0 |
| 2023 | 41 | 41 | 41 | 41 | 123 | 0 |
| 2024 | 49 | 49 | 49 | 49 | 147 | 0 |
| 2025 | 48 | 48 | 48 | 48 | 144 | 0 |
| **Total** | **240** | **240** | **240** | **240** | **720** | **0** |

## Reconciliation Checks

- Artifact freshness: PASS — CSV SHA-256 is `1e85761c08f33c82a0761052a39748d3a71fb82c1042f7e30644ebbe7f2a57bf`, exactly as profiled. Its bytes equal the retained ZIP's `scsc_data/scsc_school_summary_data.csv` member. Transform mtime is `2026-10-27T16:58:42.740199+00:00`, before gold and manifest generation; relevant shared utilities also predate the manifest.
- Contract freshness: PASS — current transform declaration regenerates the entire current contract in memory, including layout, prose, quality SQL and coverage metadata. No `_metadata.json` dependency.
- Year coverage: PASS — all 240 school-year strings contain consecutive four-digit years, and their ending years produce exactly 2020–2025. No unexpected partitions or parquet files.
- Row preservation: PASS — a separate standard-library CSV read reconstructed all expected tuples using explicit source-to-area/designation mappings. Multiset comparison against parquet found **zero missing and zero unexpected rows**, including multiplicity. All year/area/designation counts therefore reconcile exactly.
- Column coverage: PASS — `system_id` supplies `district_code`; `school_year` supplies `year`; designation column names supply `area`; their cells supply `designation`; `school_code=NULL` is the documented district-detail constant. `school_name` is a dimension attribute. `grades_served`, `address`, `city`, `zip`, `grade_band`, `charter_term` and `attendance_zone` are current school attributes, not annual outcomes; each is constant within every source school across years and is validly excluded. All 13 source columns have a disposition.
- Recode accuracy: PASS — all observed labels are covered by explicit maps, with no `other`/`unknown` or pass-through fallback. Academic `not_rated` counts are 30 in 2020 and one each in 2023, 2024 and 2025; none occur in 2021–2022 or other areas.
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a): N/A — no demographics or synthesized demographic rollups.
- Demographic collision aggregation before dedup (§5): N/A — no demographics or collisions.
- Fact-table column order (§1): PASS — `year` -> geography keys -> the two categoricals; no metrics.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, names, addresses, Census IDs or current school attributes in parquet.
- Canonical column vocabulary (§16): PASS — names are snake_case and the stored categorical codes are canonical for this topic; no conflicting metric/assessment vocabulary applies.
- Shared categorical utilities applied (§10a): N/A — neither `grade_level` nor `subject` is published. Both topic categoricals use the shared strict mapping helper and are recorded in the manifest.
- Tidy long format (§9): PASS — the three wide designation columns become three area rows; no years or outcome categories are encoded as gold column names.
- FK keys present in dimension tables (§13): PASS — all 51 district codes resolve: 40 `commission_charter` and 11 `state_charter`; all are seven-character strings preserved without truncation. Composite school-key targets are correctly declared, with no populated school codes to resolve.
- Contract-driven API semantics: PASS — the API registry successfully parses the current contract with `key_metric=''`, both columns classified as categoricals and the intended grain. Counting within one year and area counts each school once; counting across areas counts it three times, as the contract explains. All three authored SQL examples execute against current gold.
- Standards compliance (§1–§16): PASS for applicable checks — shared reading, strict recodes, harmonization, guarded deduplication, domain geography nulling, pre-export validation, post-export manifest accounting, contract emission and final generic validation are present. Only `school_code` is NULL in gold (all 720 rows); every other column is fully populated. Metric-only requirements are N/A, including a metric NULL-rate check and a key-metric declaration.

## Spot Checks

CSV line numbers below are one-based and include the header. All checks use `data/bronze/education/scsc/state_charter_accountability_designations/scsc_school_summary_data.csv` and the corresponding `year=YYYY/districts.parquet` under the gold topic directory.

### Check 1: Earliest year and empty academic cell

- Bronze: line 11, Atlanta Heights Charter School, `system_id=7830410`, `school_year=2019-2020`; academic empty, financial `Meets`, operations `Meets`.
- Transform path: `transform_file`, lines 329–364; `_shared.add_year_and_record_file` and `add_district_keys`; `_unpivot_designations`, lines 247–293; strict categorical maps, lines 351–355.
- Gold: year 2020, district `7830410`, school NULL: `(academic, not_rated)`, `(financial, meets)`, `(operations, meets)`.
- Result: MATCH — one school-year preserved as three rows, retaining the academic denominator.

### Check 2: Changed academic vocabulary

- Bronze: line 42, Cherokee Charter Academy, `7820212`, `2023-2024`: `Varied`, `Does Not Meet`, `Meets`.
- Transform path: the same read/year/key/unpivot/strict-map path; `_check_area_vocabulary`, lines 296–320, permits academic `varied` from 2024.
- Gold: year 2024, district `7820212`, school NULL: `(academic, varied)`, `(financial, does_not_meet)`, `(operations, meets)`.
- Result: MATCH — the source's mixed-grade-band outcome is preserved distinctly, rather than forced into an ordered rating.

### Check 3: Latest year and Exceeds

- Bronze: line 7, Academy for Classical Education, `7830623`, `2024-2025`: `Exceeds`, `Meets`, `Meets`.
- Transform path: lines 329–364, followed by harmonization and deduplication at lines 382–405; no duplicate exists to collapse.
- Gold: year 2025, district `7830623`, school NULL: `(academic, exceeds)`, `(financial, meets)`, `(operations, meets)`.
- Result: MATCH — all three observations survive with the ending school year and original district identifier.

### Check 4: Unavailable rating in 2023

- Bronze: line 60, DeKalb Brilliance Academy, `7830637`, `2022-2023`: academic empty, financial `Meets`, operations `Does Not Meet`.
- Transform path: academic NULL -> visible `(empty or NA)` label -> strict `not_rated` mapping, lines 247–293 and 351–355.
- Gold: year 2023, district `7830637`, school NULL: `(academic, not_rated)`, `(financial, meets)`, `(operations, does_not_meet)`.
- Result: MATCH — the actual 2022-23 CPF PDF, pages 99–100, independently confirms Academic Performance `Not Available` and unavailable grade-band data.

### Check 5: Unavailable rating in 2024

- Bronze: line 200, Sankofa Montessori, `7830646`, `2023-2024`: academic empty, financial `Approaches`, operations `Approaches`.
- Transform path: the same academic NULL recode and area unpivot.
- Gold: year 2024, district `7830646`, school NULL: `(academic, not_rated)`, `(financial, approaches)`, `(operations, approaches)`.
- Result: MATCH — the 2023-24 CPF PDF, pages 306–307, states `Not Available` and `Academic Designation Earned = NA`.

### Check 6: Literal NA and conflicting source PDF

- Bronze: line 78, Excelsior Village Academies, `7830648`, `2024-2025`: academic literal `NA`, financial `Does Not Meet`, operations `Approaches`.
- Transform path: shared reader's explicit `NA` null marker; academic NULL -> `not_rated`, lines 247–293 and 351–355. Contract prose at lines 627–638 and 733–741 explicitly identifies the source disagreement.
- Gold: year 2025, district `7830648`, school NULL: `(academic, not_rated)`, `(financial, does_not_meet)`, `(operations, approaches)`.
- Result: MATCH — the download is preserved. The actual 2024-25 CPF PDF, pages 123–124, says `Does Not Meet Standards` overall while its applicable grade-band designations read `NA`. This documented source conflict is not a transformation defect.

## Notes

- The 2025 categorical row counts reproduce the stated headlines: academic `exceeds` 19 + `meets` 9 = 28 of 48 schools; financial `meets` 22 of 48; operations `meets` 42 of 48. These are counts of observations, not added metric columns. Academic rows rated in 2025 number 47 because one of the 48 is `not_rated`.
- No formula-level collapsed-row trace applies: no source rows are aggregated, and deduplication removes zero rows. Numeric score/indicator recomputations in sibling topics were outside this metric-free review.
- The source vocabulary and frameworks change over time; the contract already states that counts of academic `meets` before and after 2024 are not directly comparable. No source designation was recomputed under a different year's framework.
- Audit execution was read-only except for this report. Existing runtime validation was inspected, and quality SQL was executed in an in-memory DuckDB connection; neither the transform's writing entrypoint nor the validation-report writer was run. Registry parsing was checked, not a deployed API request.
