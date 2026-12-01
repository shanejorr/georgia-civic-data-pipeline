# Data Review: state_charter_academic_comparison

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independently reconstructed all 1,485 retained source rows and compared all 7,425 gold metric cells exactly; no missing keys, extra keys, duplicate keys, incorrect recodes, or unexplained NULLs were found. All 435 excluded Value-Add rows have an explicit, valid disposition.

## Summary

- Review date: 2026-10-27
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — bronze checksum matches its profile; current transform predates the manifest; validation is newer than the manifest and passes.
- Method: Read the raw CSV with Python's standard-library CSV reader, independently construct expected natural keys and metrics without calling the transform, and compare every expected row with actual Parquet. Read-only DuckDB queries independently execute all 17 contract quality checks.
- Independence: No existing Claude or Codex review was read. Only this report was written; the transform, contract, runtime artifacts, and data were not regenerated or edited.

## Files Reviewed

- Transform: `src/etl/education/scsc/state_charter_academic_comparison/transform.py`
- Contract: `contracts/education/state_charter_academic_comparison.odcs.yaml`
- Bronze data: `data/bronze/education/scsc/state_charter_academic_comparison/scsc_academic_data.csv` — 1,920 rows, ten columns, five school years, one column-schema era.
- Bronze documentation: `data/bronze/education/scsc/state_charter_academic_comparison/bronze-data-structure.md` and `_provenance.md` in that directory.
- Gold: `data/gold/education/state_charter_academic_comparison/year=2021/districts.parquet`, `year=2022/districts.parquet`, `year=2023/districts.parquet`, `year=2024/districts.parquet`, and `year=2025/districts.parquet` under the same topic root.
- Manifest: `data/gold/education/state_charter_academic_comparison/_transform_manifest.json`
- Validation: `data/gold/education/state_charter_academic_comparison/_validation.json`
- Dimensions: `data/gold/education/_dimensions/districts.parquet` and `data/gold/education/_dimensions/schools.parquet`.
- Source references: `data/bronze/education/scsc/_reference/scsc_data.zip`; `scsc_cpf_framework_2021-22.pdf` p.4, `scsc_cpf_framework_2023-24.pdf` pp.5–6, `scsc_cpf_framework_2024-25.pdf` pp.5–6, and `scsc_accountability_presentation_2024-25.pdf` p.6 in that reference directory. PDFs were read through text extraction to stdout.
- Supporting standards: `docs/contract-creation.md`, `docs/codex-review-contract.md`, root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/education/CLAUDE.md`; the data-cleaning-standards skill and checklist, bronze-data-structure, transform-topic, data-review-claude, fix-from-reviews, and full-pipeline skill instructions. Relevant shared reader, deduplication, export, manifest, and contract-emitter implementations were inspected.

## Contract Verification

- Schema/parquet column match: PASS — all five Parquet files have exactly the contract's ten columns in the declared order: `year`, `district_code`, `school_code`, `grade_cluster`, `measure`, then the five metrics.
- Column roles and grain: PASS — `year` is Int32; both geography keys and both categoricals are strings; all metrics are Float64. Required keys contain no NULLs; `school_code` is NULL on all rows. Grain is `(year, district_code, school_code, grade_cluster, measure)`; primary-key positions agree. The 51 identifiers each resolve to a single-school charter district.
- Metric units and derived quality checks: PASS — all five metrics use `score`. The three source scores retain 0–100 CCRPI points; the two signed margins use bounds −100 to 100. No erroneous division by 100 occurs. Exactly one key metric is declared, `margin_over_school_comparison`; no count components are applicable to a score difference.
- Categorical enums: PASS — contract, explicit transform maps, manifest, and actual Parquet agree on four grade clusters and six measures. All observed non-Value-Add labels have exact mappings; there is no catch-all category.
- Detail levels and layout metadata: PASS — `detail_levels` and `default_detail` are `districts`; five nonempty files follow `education/state_charter_academic_comparison/year={year}/{detail}.parquet`. Partitioning, local/S3 layouts, 2021–2025 year range, and available years match actual output. No unexpected Parquet files exist.
- Foreign-key descriptors: PASS — district key targets `districts.district_code`; school FK declares the composite target `(district_code, school_code)`. The latter has no populated fact school keys to resolve.
- Schema hash/version consistency: PASS — version is `1.0.0`; independent use of the emitter's hash function reproduces `ed84b41638ed60888b432b9bed3761f78126c9d7e7d6493cbe27c9edeae5086f`. Capturing `_emit_contract()` arguments in memory, with the writer replaced by a collector, confirmed all ten authored column names/order, declared metric units/bounds/headline flag, required keys, and all nine authored quality checks agree with the emitted contract. No contract file was written during this check.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generation `2026-10-27T16:05:46.632229+00:00`; validation `2026-10-27T16:06:13.760881+00:00`, with `passed: true`. Current transform mtime is `2026-10-27T16:05:41.856062+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 19 passing checks, zero failures, one warning check. All 17 contract quality SQL queries were also executed independently against actual gold in an in-memory DuckDB connection: nonempty count 1,485; each of the other 16 violation counts is zero.
- Validator warnings explained: PASS — the warning check lists four spikes: district comparison and its margin in each of 2021 and 2022. Bronze has no district comparisons in 2021 (210 of 210 NULL), and 115 of 189 retained 2022 rows have no district comparison. Both margin NULL patterns exactly follow the missing source terms.
- §15b quality-check coverage (cross-column invariants authored): PASS — nine authored rules cover always-NULL school codes, both difference identities, both margin co-null identities, no 2021 district comparison, 2021-only stopgap measures, whole-school rows limited to 2022–2024, and whole-number source scores from 2024. Five metric range checks, two enum checks, and nonempty complete the 17-check suite. Whole-school weights are not published, so a multi-band weighted-total identity cannot be enforced from these columns.

## Manifest Verification

- Files processed coverage: PASS — the single CSV appears once per source year, with the correct ten-column signature and source counts. The two Markdown files are documentation, explicitly outside ingestion. There are no additional topic data files or omitted years.
- Categorical and recode coverage: PASS — both `unmapped_count` values are zero. Observed source values, maps, produced values, and contract enums were exhaustively compared. `Value-Add` is deliberately filtered before the six-measure mapping.
- Row-count reconciliation: PASS — 1,920 source rows minus 435 explicitly filtered rows equals 1,485 actual gold rows. Each manifest year count agrees with the independent ledger below. There are no `read_loss` events; both physical data lines and CSV records number 1,920.
- Metric stats sanity: PASS — independently recalculated all five metrics' per-year NULL counts, minima, maxima, and rounded means; all match manifest statistics. Values are finite, in range after the one documented float correction, and on their source scale. Statistics describe the final deduplicated output.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 1,920 records of `scsc_academic_data.csv` are accounted for. The CSV is byte-identical to `scsc_data/scsc_academic_data.csv` in the locally retained publisher ZIP.
- Filter accounting: PASS — `transform.py:428` excludes exactly rows with `measure_name = 'Value-Add'`; row-for-row equivalence with `score_type = 'decimal'` holds over the entire source. All 1,485 retained rows have `score_type = 'percentage'`. The filter is a documented separation of a signed effect-size statistic from the CCRPI-point comparison family, recorded per year with reason `value_add_rows_deferred_to_own_topic`.
- Join accounting: N/A for transformation — there are no joins or lookup enrichment steps. Independent serving-key checks found zero duplicate district keys, zero duplicate composite school keys, and zero unmatched fact district identifiers. All 51 source identifiers resolve: 40 `commission_charter`, 11 `state_charter`; each has exactly one school in the schools dimension. A district join is therefore many-to-one without loss or multiplication; NULL school keys intentionally do not match a school row.
- Deduplication accounting: PASS — zero duplicate bronze groups at `(school_year, system_id, grade, measure_name)`, zero duplicate retained mapped groups, and zero duplicate gold natural keys. The collision guard and `charter_score` tie-break at `transform.py:621–641` cannot discard any current record; all 1,485 mapped keys survive.
- Aggregation/unpivot accounting: N/A — the source already has long-form measure rows. There is no row aggregation, unpivot, explosion, or synthetic total. Whole-school rows are publisher-provided observations preserved one-for-one; the transform does not construct them. Consequently no collapsed-row formula trace applies. Both derived differences were nevertheless recomputed for every retained row.

| Gold year | CSV rows | Value-Add excluded | Retained / gold | Distinct districts | Rows with all three source scores NULL |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2021 | 210 | 0 | 210 | 35 | 43 |
| 2022 | 265 | 76 | 189 | 37 | 5 |
| 2023 | 488 | 122 | 366 | 41 | 29 |
| 2024 | 580 | 145 | 435 | 49 | 14 |
| 2025 | 377 | 92 | 285 | 48 | 0 |
| Total | 1,920 | 435 | 1,485 | 51 across years | 91 |

The in-scope row flow is 1,920 read -> 1,485 after the sole row filter -> 1,485 after strict recodes/casts, score correction, and margin calculation -> 1,485 after harmonization/concatenation -> 1,485 after collision guard/deduplication -> 1,485 after geography nulling -> 1,485 written. No all-NULL observation is dropped.

| Gold year | Elementary | Middle | High | Whole school (`all`) | Retained measures and counts |
| --- | ---: | ---: | ---: | ---: | --- |
| 2021 | 90 | 81 | 39 | 0 | adjusted content mastery 70; non-adjusted content mastery 70; GaDOE achievement 70 |
| 2022 | 64 | 62 | 26 | 37 | content mastery 113; progress 76 |
| 2023 | 108 | 99 | 36 | 123 | content mastery 122; progress 122; grade band score 122 |
| 2024 | 129 | 114 | 45 | 147 | content mastery 145; progress 145; grade band score 145 |
| 2025 | 132 | 111 | 42 | 0 | content mastery 95; progress 95; grade band score 95 |

## Reconciliation Checks

- Artifact freshness: PASS — `scripts/check_bronze_freshness.py education scsc state_charter_academic_comparison` returned exit 0: all one data-file checksums match, no unanalyzed files. CSV SHA-256 is `f3a6c09e756a95d2f131c6ae399207488df553b63aec67d0451a3c5b9a52e152`.
- Contract freshness: PASS — contract emission follows current transform and agrees with the authored declaration, actual schema, years, and layout. No `_metadata.json` dependency was used.
- Year coverage: PASS — every source label is a consecutive `YYYY-YYYY` pair; ending years 2021–2025 exactly match gold. All five years of the one schema era were exhaustively checked.
- Row preservation: PASS — 1,485 expected keys equal 1,485 gold keys, with zero missing/extra rows and zero metric mismatches across 7,425 comparisons, including NULL equality.
- Column coverage: PASS — every bronze field and every gold field has the lineage/disposition below.
- Recode accuracy: PASS — `E -> elementary`, `M -> middle`, `H -> high`, `Whole School Score -> all`; six measure names map exactly to their descriptive snake_case forms. Gold grade counts are 523 elementary, 467 middle, 188 high, 307 all. Gold measure counts are 475 content mastery, 438 progress, 362 grade band score, and 70 each of the three stopgap measures.
- Asian-family demographic recodes (§5b): N/A — neither source nor gold has race or other demographic breakdowns.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column.
- Demographic collision aggregation before dedup (§5): N/A — no demographic mappings or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order matches the domain and contract exactly.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — all are absent from the Parquet files; `detail_level` only controls export.
- Canonical column vocabulary (§16): PASS — `grade_cluster` represents bands, not individual grades; `measure` identifies the academic statistic. No misleading percentage, subject, proficiency-band, or count naming is introduced.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or `subject` column is emitted. Grade-band normalization uses a complete explicit map.
- Tidy long format (§9): PASS — year, band, and measure are row values; the five metrics are source scores and same-comparison margins, not categorical levels disguised as columns.
- FK keys present in dimension tables (§13): PASS — all 51 district codes resolve with leading digits preserved. All school keys are NULL; the composite school target is correctly declared.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — both categoricals are independent, meaningful filters; geography descriptors and headline metric match the fact data. Whole-school rows represent weighted composites, never additive totals; contract descriptions and limitations explicitly explain this.
- Standards compliance (§1–§16 catch-all): PASS — shared read-loss tracking, strict maps, collision guard, harmonization, geography nulling, pre-export NULL-spike/output validation, final-frame manifest stats, export, contract emission, and last-step generic validation are present. Current numeric observations are valid apart from the documented floating-point residue handled below. No confirmed accuracy defect requires a transform change.

### Field-level lineage and exclusions

| Bronze field / derived input | Gold field or disposition | Verification |
| --- | --- | --- |
| `school_year` | `year` | Ending calendar year via `_year_map()` / `parse_school_year`; all source labels valid; every row lands in the expected partition. |
| `system_id` | `district_code` | Original seven-character 782/783 identifier; padding is a no-op; no NULL, truncation, recoding, or lookup substitution. |
| District-only topic rule | `school_code` | Documented NULL string column; all rows satisfy the education district-key shape. |
| `grade` | `grade_cluster` | Four explicit, exhaustive mappings at `transform.py:184–189`, applied through `_map_categorical()` at line 291. |
| `measure_name` | `measure` | Six explicit retained mappings at `transform.py:193–200`; Value-Add has a separately accounted filter. |
| `school_score` | `charter_score` | Same numeric value, except one source float residue snapped to 100; all `nan`, `TFS`, and `NA` become NULL. |
| `school_comparison_score` | `school_comparison_score` | Numeric identity, source missing markers become NULL; no inferred or filled comparison. |
| `district_comparison_score` | `district_comparison_score` | Numeric identity, source missing markers become NULL; published elementary comparisons are preserved despite their limited use in SCSC designations. |
| Charter minus school comparison | `margin_over_school_comparison` | Exact difference after the documented float correction; NULL iff either term is NULL. |
| Charter minus district comparison | `margin_over_district_comparison` | Same exact difference and co-null behavior. |
| `school_name` | Excluded dimension attribute | Identifier preserved; names belong in shared dimensions. |
| `score_type` | Excluded constant on retained rows | Every retained row says `percentage`; the actual statistic is a CCRPI-point score, as confirmed in the framework. |
| `determination` | Explicitly excluded | Not treated as a consistently interpretable per-row designation. For example, source CSV line 355, Cirrus Charter Academy 2021 elementary GaDOE Achievement, has `Y` despite 7.0034 versus 18.74888398950131. The transform preserves the scores/margins without fabricating a designation from the letter. |

### Missing-value reconciliation

Every NULL source-score cell is explained by an actual raw marker; no valid numeric string was nullified. These counts also equal the manifest notes and Parquet:

| Year | Charter score NULLs (raw markers) | School comparison NULLs | District comparison NULLs |
| --- | --- | ---: | ---: |
| 2021 | 43 (`TFS`) | 43 (`nan`) | 210 (`nan`) |
| 2022 | 5 (`nan`) | 5 (`nan`) | 115 (`nan`) |
| 2023 | 29 (25 `nan`, 4 `TFS`) | 29 (`nan`) | 29 (`nan`) |
| 2024 | 14 (`nan`) | 14 (`nan`) | 14 (`nan`) |
| 2025 | 6 (3 `TFS`, 3 `NA`) | 0 | 0 |

## Spot Checks

CSV line numbers below are one-based physical lines including the header. All gold rows are in `data/gold/education/state_charter_academic_comparison/year={year}/districts.parquet`; omitted `school_code` values are NULL.

### Check 1: Earliest year, full-precision score and derived margin

- Bronze: `data/bronze/education/scsc/state_charter_academic_comparison/scsc_academic_data.csv:2`, district `7830623`, `2020-2021`, `E`, `Content Mastery Adjusted`: own `91.76300197964693`, school comparison `36.64189876892332`, district comparison `nan`.
- Transform path: `_year_map()` line 268, `_add_district_keys()` line 470, `_map_categorical()` line 291, `_cast_scores()` line 316, and differences in `transform_file()` lines 576–586.
- Gold: `(2021, 7830623, elementary, content_mastery_adjusted)` retains both numeric scores; school margin is `55.12110321072361`; district score and margin are NULL. Recomputed `91.76300197964693 - 36.64189876892332 = 55.12110321072361`.
- Result: MATCH — preserved, normalized, and derived correctly.

### Check 2: 2022 progress with an unavailable district comparison

- Bronze: same CSV line 12, district `7830623`, `2021-2022`, `E`, `Progress`, own `85.9`, school comparison `86.7`, district comparison `nan`.
- Transform path: same year/key/recode/cast paths; difference expressions propagate the missing district term.
- Gold: `(2022, 7830623, elementary, progress)` has `85.9`, `86.7`, NULL; margins `-0.7999999999999972` and NULL.
- Result: MATCH — source precision and missingness retained. The 2021-22 framework p.4 supports the contract's qualification that this year's progress is SCSC's SGP replication.

### Check 3: Whole-school floating-point residue

- Bronze: same CSV line 1892, district `7830625`, `2022-2023`, `Whole School Score`, `Progress`: own `100.00000000000007`, school comparison `90.24584615384614`, district comparison `88.6649230769231`. The same school's sole band is elementary; line 1888 publishes own progress exactly `100` with identical comparisons.
- Transform path: `_snap_float_noise_to_bounds()` lines 349–425, before margin calculation; manifest note identifies precisely this one cell.
- Gold: `(2023, 7830625, all, progress)` has own `100.0`, unchanged comparisons, school margin `9.754153846153855`, district margin `11.335076923076898`.
- Result: MATCH — supported float-noise correction, not an invented score or discarded observation. The one-band composite independently corroborates the bound; all other score cells retain their parsed source values.

### Check 4: 2024 all-NULL observation remains present

- Bronze: same CSV line 190, Atlanta Unbound Academy, district `7830632`, `2023-2024`, `E`, `Progress`; all three score fields are `nan`.
- Transform path: reader NULL markers followed by `_cast_scores()`; no all-NULL filter exists.
- Gold: `(2024, 7830632, elementary, progress)` exists with all five metrics NULL.
- Result: MATCH — preserved availability observation; neither row deletion nor zero substitution occurs.

### Check 5: Latest year, NA charter score with available comparisons

- Bronze: same CSV line 596, Excelsior Village Academies, district `7830648`, `2024-2025`, `E`, `Grade Band Score`; own `NA`, school comparison `71.00`, district comparison `77.00`.
- Transform path: shared suppression reader, `_cast_scores()`, and NULL-propagating differences.
- Gold: `(2025, 7830648, elementary, grade_band_score)` has NULL own score, `71.0` and `77.0` comparisons, both margins NULL.
- Result: MATCH — valid comparison values are preserved while the unavailable charter score and differences remain NULL.

### Check 6: TFS suppression in the earliest year

- Bronze: same CSV line 88, district `7830410`, `2020-2021`, `M`, `Content Mastery Adjusted`: own `TFS`, comparisons both `nan`.
- Transform path: shared `SUPPRESSION_VALUES` plus the explicit `nan` marker at read, then numeric casting and differences.
- Gold: `(2021, 7830410, middle, content_mastery_adjusted)` exists with all five metrics NULL.
- Result: MATCH — suppressed row retained, suppression marker does not leak as a string or NaN.

### Check 7: Latest-year score scale and both differences

- Bronze: same CSV line 53, district `7830623`, `2024-2025`, `E`, `Content Mastery`: own `93.00`, school comparison `61.00`, district comparison `52.00`.
- Transform path: strict category mapping and Float64 cast; difference expressions in `transform_file()`.
- Gold: `(2025, 7830623, elementary, content_mastery)` contains `93.0`, `61.0`, `52.0`, with differences `32.0` and `41.0`.
- Result: MATCH — `93 - 61 = 32`, `93 - 52 = 41`; the score-type word `percentage` does not incorrectly trigger proportion scaling.

### Check 8: Negative disposition trace for a filtered observation

- Bronze: same CSV line 13, district `7830623`, `2021-2022`, `E`, `Value-Add`, `decimal`, own `-0.0229`, school comparison `0.0853`, district comparison `nan`.
- Transform path: `_drop_value_add_rows()` line 428 excludes the effect-size family before score-bound handling or measure mapping; the 2022 manifest records 76 such rows.
- Gold: no `value_add` measure or effect-size observation exists. The adjacent same-school/band progress observation in Check 2 is retained.
- Result: MATCH — valid, explicitly accounted family exclusion; legitimate signed effect sizes are not mistaken for invalid CCRPI scores.

## Notes

- This audit establishes faithful transformation of the retained publisher CSV, not independent reconstruction of SCSC's comparison-zone weights. The source framework explains that the weights use student-address information unavailable in this public input. Published multi-band whole-school scores likewise lack public enrollment weights and are preserved rather than recomputed.
- The 2023-24 framework p.6 directly supports enrollment-weighted whole-school composites and whole-number scores; the 2024-25 presentation p.6 explicitly removes whole-school scores. The 2024-25 framework p.5 limits use of district comparisons to middle/high bands. Keeping the elementary comparison values actually published in the CSV, with that caveat documented in the contract, is accurate.
- Source method differences, especially 2022 progress, and the non-additivity of scores are documented limitations. No unsupported cross-year equivalence or summed-score interpretation was needed to establish this PASS.
- Review commands used in-memory calculations and stdout only. No transform rerun, validator-output rewrite, data edit, or prior-review comparison was performed.
