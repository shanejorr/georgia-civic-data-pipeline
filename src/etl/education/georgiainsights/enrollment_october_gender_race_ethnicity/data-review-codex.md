# Data Review: enrollment_october_gender_race_ethnicity

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 635,628 gold rows exactly match an independent reconstruction from all 36 bronze files; file coverage, suppression, categorical recodes, geography keys, and duplicate-state handling reconcile without unexplained loss or fabrication.

## Summary

- Review date: 2026-11-10 (America/New_York)
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 36 bronze SHA-256 checksums match the profiling report; current transform and shared lookup predate the manifest; validation follows manifest and contract emission.
- Method: Read every source record independently with Python's CSV reader, construct expected natural-key/count pairs without invoking transform functions, then compare every key and nullable count against all 54 actual gold Parquet files. No missing keys, extra keys, unequal values, or duplicate gold keys were found.

## Files Reviewed

- Transform: `src/etl/education/georgiainsights/enrollment_october_gender_race_ethnicity/transform.py`
- Shared recodes: `src/etl/education/georgiainsights/_enrollment_race_lookups.py`
- Contract: `contracts/education/enrollment_october_gender_race_ethnicity.odcs.yaml`
- Bronze files: all 36 CSVs under `data/bronze/education/georgiainsights/enrollment_october_gender_race_ethnicity/`, named `FTE Enrollment by Race_Ethnicity and Gender Fiscal YearYYYY-1 District.csv` and `FTE Enrollment by Race_Ethnicity and Gender Fiscal YearYYYY-1 School.csv`, for every fiscal year 2010–2027.
- Bronze profiling: `data/bronze/education/georgiainsights/enrollment_october_gender_race_ethnicity/bronze-data-structure.md`.
- Gold files: all 54 files under `data/gold/education/enrollment_october_gender_race_ethnicity/year=YYYY/{districts,schools,states}.parquet`, 2010–2027. No unexpected data files exist.
- Manifest: `data/gold/education/enrollment_october_gender_race_ethnicity/_transform_manifest.json`
- Validation report: `data/gold/education/enrollment_october_gender_race_ethnicity/_validation.json`
- Dimensions: `data/gold/education/_dimensions/{districts,schools}.parquet` and `data/gold/_dimensions/demographics.parquet`; dimension key conventions and contract FK descriptors were cross-read.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, root and ETL/domain agent instructions, the cleaning standards and review checklist, and the bronze-structure, transform, Claude-review, fix-from-reviews, and full-pipeline skill instructions. Relevant reader, transformer, metadata, contract-emitter/reader, validator, and vocabulary utility implementations were inspected. No previous review report was read.
- Supplementary source: `data/bronze/education/georgiainsights/enrollment_by_grade/FTE Enrollment by Grade Fiscal Year2027-1 District.csv`, for the published statewide enrollment comparison.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year: Int32`, `district_code: String`, `school_code: String`, `race: String`, `gender: String`, `num_students: Int64`, in that order, matching the authored declaration and contract properties.
- Column roles and grain: PASS — year; district/school FKs; race/gender categoricals; one count metric. The natural key is `(year, district_code, school_code, race, gender)`; nullable geography distinguishes aggregate levels. No duplicate gold key exists.
- Metric units and derived quality checks: PASS — `num_students` is the sole metric and sole key metric, with `unit: count`; no percentage scaling or metric components apply. All non-null counts are integers >=15. There are no impossible negative values to mask.
- Categorical enums: PASS — gold and manifest agree exactly with both authored enums: seven race values and `female`/`male`. Contract value-coverage row counts and year spans were recomputed for every enum value and match.
- Detail levels and layout metadata: PASS — `schools`, `districts`, `states`; default `schools`; year partitioning; local/S3 paths and path template agree with actual layout. Fiscal years 2010–2027 are continuous; October calendar year is fiscal year minus one, as documented.
- Foreign-key descriptors: PASS — district joins use `district_code`; school joins use the full `(district_code, school_code)` key. Race/gender are independent categoricals under the education cross-classification convention, rather than a fabricated combined demographic identifier.
- Schema hash/version consistency: PASS — transform and contract both declare version `1.1.0`; independently recomputed schema hash is `ed137f9d5a165e37f018c7a89234153a59494127b5d164105adc5cf4ce6628f2`, identical to the contract. Identity, domain, sub-topic, year range, and available years agree with the current files.

## Validator Verification

- `_validation.json` fresh + passing: PASS — transform mtime `2026-11-11T02:48:27.795116+00:00`; manifest `2026-11-11T02:48:47.109558+00:00`; contract mtime `2026-11-11T02:48:47.194941+00:00`; validation `2026-11-11T02:48:48.573641+00:00`, with `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 24 passing checks, zero failures. All 10 contract SQL checks passed, including enum/range checks, complete race/gender grids, suppression floor, unsuppressed state cells, and parent-count feasibility.
- Validator warnings explained: N/A — zero warnings. The high null rate is directly reproduced from source `*` cells; it is not a failed cast or join artifact.
- §15b quality-check coverage (cross-column invariants authored): PASS — six authored checks enforce state-versus-district and district-versus-school count feasibility, complete 7×2 partitions at every geography, the observed reporting floor, unsuppressed state cells, and 14 state rows per year. The four emitter-derived checks cover non-empty output, race/gender enums, and non-negative counts. There are no stored total/component or proportion families requiring further reconciliation SQL.

## Manifest Verification

- Files processed coverage: PASS — all 36 current CSVs appear exactly once; each recorded year, parsed row count, and stripped column list matches the actual file. District files have 10 columns; school files have those columns plus `School ID`. These are level variants of one unchanged schema era, not year-based eras.
- Categorical and recode coverage: PASS — all nine effective map entries were checked semantically and against actual values; both `unmapped_count` values are zero. Raw gender `Total` is intentionally filtered before mapping and is separately accounted for, rather than an unobserved fallback.
- Row-count reconciliation: PASS — 136,260 raw/parsed rows, 45,420 filtered wide Total rows, 635,880 long rows before state deduplication, and 252 duplicate long state rows removed, leaving 635,628 gold rows. All 18 manifest year counts and expansion factors agree with actual output.
- Metric stats sanity: PASS — every year's non-null count, null count, rounded null fraction, minimum, maximum, and mean agrees with Parquet. Overall: 277,956 published counts, 357,672 NULL counts, minimum 15, maximum 387,073. Annual NULL fractions range from 53.16% to 60.19%.
- Read loss: PASS — independently counted physical data lines equal CSV records for every file. No unacknowledged `read_loss` event exists; absent read-loss/masking/reclassification sections are consistent with actual data.

### Exhaustive recode review

| Bronze value/column | Gold value | Result |
| --- | --- | --- |
| `Female` | `gender=female` | Correct |
| `Male` | `gender=male` | Correct |
| `Ethnic Hispanic` | `race=hispanic` | Correct |
| `Race AmericanIndian` | `race=native_american` | Correct |
| `Race Asian` | `race=asian` | Correct; separate Pacific Islander column exists in every file |
| `Race Black` | `race=black` | Correct |
| `Race Pacific Islander` | `race=pacific_islander` | Correct |
| `Race White` | `race=white` | Correct |
| `Two or more Races` | `race=multiracial` | Correct |

No source categorical value reaches an uncontrolled pass-through/default. Header whitespace is removed before column matching. Every race/gender combination has 45,402 gold observations across the held geography-years, including suppressed observations.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every source file is read; four preamble lines and one header are excluded from the record count. Every filename year agrees with its preamble fiscal year. Markdown profiling/provenance files are documentation and are excluded by the CSV inventory.
- Filter accounting: PASS — each gender occurs exactly 45,420 times in raw files. Only the 45,420 `Total` rows are filtered. Across all files' 317,940 geography/race triples, 131,646 totals are numeric and 186,294 are suppressed. Every numeric Total has two numeric components, and all 131,646 equal Female + Male exactly. There are zero published totals with a suppressed component, so this filter loses no independently published count. Suppressed totals are never filled or used to infer a suppressed component.
- Join accounting: PASS — the topic has no enrichment or inner/left dimension join that can change source rows. Direct dimension checks establish serving joins are many-to-one: 288 district dimension rows, zero duplicate district keys, all 260 used keys resolve; 4,378 school dimension rows, zero duplicate composite keys, all 2,736 used composite keys resolve. Joining populated fact keys produces exactly 635,376 district-keyed rows and 581,266 school-keyed rows, respectively, with zero unmatched rows or multiplication. The unused 28 district and 1,642 school dimension keys are harmless: dimensions cover other topics and periods.
- Deduplication accounting: PASS — zero within-file duplicate geography/gender keys; zero race-map collisions. The only 252 duplicate long keys are state twins: 14 per year from the two files. Every twin has identical counts, including NULL status; zero divergent duplicates. Dedup retains one copy; all school and district rows survive. Collision-guard and dedup helper implementations were inspected in addition to checking actual duplicates.
- Aggregation/unpivot accounting: PASS — exactly seven long observations per retained Female/Male source row, including seven-cell rows containing suppression. Concatenation adds no extra files. No sum/mean/weighted aggregation or synthetic district/state rollup occurs. The only many-to-one operation is identical-state deduplication, recomputed explicitly below.

### Per-file and per-year ledger

Each row below identifies the District and School files by fiscal year under the exact filename pattern in Files Reviewed. `Drop Total D/S` counts wide source rows. Each file contributes 14 long state rows before deduplication; exactly 14 long duplicates are removed per year. All gold year partitions have 14 state rows.

| Fiscal year | District CSV rows | School CSV rows | Drop Total D/S | Long rows before dedup | Gold districts | Gold schools | Gold states | Gold total |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 2010 | 561 | 6,816 | 187 / 2,272 | 34,426 | 2,604 | 31,794 | 14 | 34,412 |
| 2011 | 597 | 6,972 | 199 / 2,324 | 35,322 | 2,772 | 32,522 | 14 | 35,308 |
| 2012 | 603 | 6,969 | 201 / 2,323 | 35,336 | 2,800 | 32,508 | 14 | 35,322 |
| 2013 | 609 | 6,921 | 203 / 2,307 | 35,140 | 2,828 | 32,284 | 14 | 35,126 |
| 2014 | 606 | 6,882 | 202 / 2,294 | 34,944 | 2,814 | 32,102 | 14 | 34,930 |
| 2015 | 606 | 6,888 | 202 / 2,296 | 34,972 | 2,814 | 32,130 | 14 | 34,958 |
| 2016 | 621 | 6,879 | 207 / 2,293 | 35,000 | 2,884 | 32,088 | 14 | 34,986 |
| 2017 | 630 | 6,885 | 210 / 2,295 | 35,070 | 2,926 | 32,116 | 14 | 35,056 |
| 2018 | 642 | 6,903 | 214 / 2,301 | 35,210 | 2,982 | 32,200 | 14 | 35,196 |
| 2019 | 645 | 6,912 | 215 / 2,304 | 35,266 | 2,996 | 32,242 | 14 | 35,252 |
| 2020 | 651 | 6,906 | 217 / 2,302 | 35,266 | 3,024 | 32,214 | 14 | 35,252 |
| 2021 | 669 | 6,924 | 223 / 2,308 | 35,434 | 3,108 | 32,298 | 14 | 35,420 |
| 2022 | 672 | 6,942 | 224 / 2,314 | 35,532 | 3,122 | 32,382 | 14 | 35,518 |
| 2023 | 684 | 6,948 | 228 / 2,316 | 35,616 | 3,178 | 32,410 | 14 | 35,602 |
| 2024 | 708 | 6,972 | 236 / 2,324 | 35,840 | 3,290 | 32,522 | 14 | 35,826 |
| 2025 | 708 | 6,975 | 236 / 2,325 | 35,854 | 3,290 | 32,536 | 14 | 35,840 |
| 2026 | 714 | 6,951 | 238 / 2,317 | 35,770 | 3,318 | 32,424 | 14 | 35,756 |
| 2027 | 723 | 6,966 | 241 / 2,322 | 35,882 | 3,360 | 32,494 | 14 | 35,868 |

The exact total equation is `(136,260 - 45,420) × 7 - 252 = 635,628`. Manifest `total_filtered=0` is the shared tracker's clamped bronze-minus-gold statistic for expanding transforms, not a claim that no filtering occurred. Its explicit filter rollup correctly records 45,420 wide Total removals and 252 long duplicate removals; those are different processing stages.

### Field-level lineage

| Gold field | Source and expression | Audited disposition |
| --- | --- | --- |
| `year` | Filename `Fiscal YearYYYY-1`, verified against line-2 preamble, cast Int32 | Every row has the correct fiscal year; line-3 October date is in the preceding calendar year |
| `district_code` | `System ID`; empty state sentinel -> NULL before `zfill(3)` | 3- and 7-digit codes preserved; no fabricated `000` district |
| `school_code` | Four-digit prefix of `School ID`, regex `^(\d{4})-`; otherwise NULL | Leading zeros preserved; school names excluded; no unmatched non-state school prefix |
| `race` | Seven source count-column labels, unpivoted then strict shared map | All seven columns accounted for; no collision, combined rollup, or fabricated race |
| `gender` | `Gender`, strict Female/Male map after Total filter | Two observed values preserved; filter proved redundant for published totals |
| `num_students` | Corresponding race-column cell, `*` -> NULL, otherwise Int64 | Every published integer and suppressed cell matches exactly; no scaling/fill |

`System Name` and the name portion of `School ID` are dimension attributes and validly excluded. All seven source metric columns are retained as long-form observations. The profile's older `student_count`/`demographic` examples are superseded by the canonical `num_students` vocabulary and explicit education `race` + `gender` convention; the actual contract and Parquet agree.

## Reconciliation Checks

- Artifact freshness: PASS — exact inventory/checksum agreement, preamble checks, manifest file coverage, and full value reconciliation support the current outputs; no stale partitions were found.
- Contract freshness: PASS — contract follows current transform/manifest emission, matches every Parquet schema and observed value-coverage statistic, and has no `_metadata.json` dependency.
- Year coverage: PASS — all 18 years, both source files per year, and all three gold detail levels per year are present.
- Row preservation: PASS — all 635,628 expected retained cells are present exactly once; all removals are accounted for by Total filtering and identical state duplicates.
- Column coverage: PASS — every fact key, categorical axis, and race count column has explicit lineage above; no dimension labels remain in facts.
- Recode accuracy: PASS — all effective mappings match source meaning and current actual distinct values; no fallback-created categories exist.
- Asian-family demographic recodes (§5b): PASS — distinct Asian and Pacific Islander source columns exist in all 36 files; gold retains `asian` and `pacific_islander`, never `asian_pacific_islander`.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — each geography-year has exactly seven race values × two gender values, without a combined race rollup or retained gender-total lane. FY2027 statewide race sums total 1,672,651, matching the sibling enrollment-by-grade source's statewide count.
- Demographic collision aggregation before dedup (§5): N/A — maps are one-to-one and no within-file natural-key collision exists. Only identical duplicate state publications collapse.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `district_code`, `school_code`, `race`, `gender`, `num_students` in every Parquet; no single `demographic` axis applies to this true cross-classification.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — none appear in any fact file.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — `num_students` is the canonical enrollment count; assessment/rate conventions do not apply.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or subject column; shared `_enrollment_race_lookups.py` supplies the two siblings' exact race/gender maps.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — seven wide race measures become categorical rows with one metric.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS — all 260 district and 2,736 composite school keys resolve; all seven race and both gender values also exist in the demographics dimension. Right-side cardinalities are unique.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — independent race/gender filtering, composite school joins, count unit, suppression meaning, fiscal-year interpretation, and geography nulling agree with actual facts.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — one enrollment measure family, integer counts, correct types/ID widths, no suppression-string residue, no impossible counts, no synthetic geographic aggregates, non-empty year/detail partitions, final-frame manifest statistics, pre-export checks, and contract-driven validation last in `main()`.

Aggregate reconciliations also match at every year/detail/race/gender group because all underlying nullable key/value pairs match exactly. Across years, district files contain 54,110 gold rows (22,968 NULL), schools 581,266 (334,704 NULL), and states 252 (zero NULL). Published-count sums are respectively 31,059,840; 30,188,108; and 31,132,411. These overlapping geography levels must not be summed together; suppression explains lower visible child sums. Annual statewide totals range from 1,667,685 to 1,769,657. The FY2026-to-FY2027 change from 1,715,031 to 1,672,651 is present in both publishers' source files, not introduced by this transform.

## Spot Checks

Source line numbers below are physical, one-based CSV lines, including four preamble lines and the header. Gold keys are `(year, district_code, school_code, race, gender)`.

### Check 1: Earliest-year maximum and duplicate-state collapse

- Bronze: `FTE Enrollment by Race_Ethnicity and Gender Fiscal Year2010-1 District.csv:7` and the corresponding `School.csv:7` each report empty System ID, Male, `Race White=387073`.
- Transform path: `_read_bronze_csv` (195–241), `_transform_file_frame` (249–385), then state deduplication (444–480).
- Gold: `year=2010/states.parquet`, `(2010, NULL, NULL, white, male)`, `num_students=387073`, exactly once.
- Result: MATCH — reshaped and deduplicated. Concrete collapse: two identical source cells `[387073, 387073]` represent one published observation of 387,073, rather than an erroneous sum of 774,146. All 252 state-twin groups were independently checked for equality.

### Check 2: Reported minimum at district level

- Bronze: `FTE Enrollment by Race_Ethnicity and Gender Fiscal Year2010-1 District.csv:12`, Atkinson County (`602`), Female, `Two or more Races=15`.
- Transform path: strict race/gender mapping and unpivot in `_transform_file_frame` (249–385); district school key is set NULL.
- Gold: `year=2010/districts.parquet`, `(2010, 602, NULL, multiracial, female)`, `num_students=15`.
- Result: MATCH — preserved at the observed minimum, with no unnecessary masking.

### Check 3: Latest-year full row and per-cell suppression

- Bronze: `FTE Enrollment by Race_Ethnicity and Gender Fiscal Year2027-1 School.csv:9`, `601`, `0103-Appling County High School`, Female. In source-column order: Hispanic 96; American Indian `*`; Asian `*`; Black 115; Pacific Islander `*`; White 219; Two or more Races 15.
- Transform path: `*` null conversion in `_read_bronze_csv` (229–237), code extraction (335–359), seven-way unpivot and strict race mapping (363–383).
- Gold: `year=2027/schools.parquet`, district `601`, school `0103`, female, seven race rows carrying respectively `96, NULL, NULL, 115, NULL, 219, 15`.
- Result: MATCH — reshaped; suppressed cells become NULL while the row and leading-zero school key survive.

### Check 4: Separate Asian/Pacific Islander state cells

- Bronze: `FTE Enrollment by Race_Ethnicity and Gender Fiscal Year2027-1 District.csv:6`, State-Wide Female, `Race Asian=44524`, `Race Pacific Islander=862`; identical cells in `School.csv:6`.
- Transform path: separate map entries in `_enrollment_race_lookups.py`, applied by `_transform_file_frame` (369–383), then state deduplication.
- Gold: `year=2027/states.parquet`, female `race=asian` carries 44,524 and `race=pacific_islander` carries 862; no combined row exists.
- Result: MATCH — split-source convention preserved without conflation or double counting.

### Check 5: Rare published Pacific Islander school cell and charter key

- Bronze: `FTE Enrollment by Race_Ethnicity and Gender Fiscal Year2027-1 School.csv:6621`, System ID `7820412`, School ID `0412-Georgia Connections Academy (Virtual)`, Female, Pacific Islander 18.
- Transform path: district `zfill(3)` preserves the complete seven-digit key; school prefix extraction retains `0412`; strict map produces `pacific_islander`.
- Gold: `year=2027/schools.parquet`, `(2027, 7820412, 0412, pacific_islander, female)`, `num_students=18`.
- Result: MATCH — preserved, including the small published cell. Actual school suppression exceeds 99.8% for both American Indian and Pacific Islander in every year, consistent with the contract caveat.

### Check 6: New FY2027 school and composite dimension match

- Bronze: `FTE Enrollment by Race_Ethnicity and Gender Fiscal Year2027-1 School.csv:6774`, System ID `7830653`, `0653-Academy for Innovation in Medicine School`, Female, Black 67. The district-file row at line 690 also reports Female Black 67 for this single-school district.
- Transform path: filename/preamble year dispatch (392–421), code extraction and source-specific detail level (249–385).
- Gold: `year=2027/schools.parquet`, `(2027, 7830653, 0653, black, female)`, 67; `year=2027/districts.parquet`, `(2027, 7830653, NULL, black, female)`, 67. Both FK paths resolve in current dimensions.
- Result: MATCH — distinct published school and district observations preserved; no source-key promotion or joining loses the newly added school.

### Check 7: Negative/disposition trace for filtered Total

- Bronze: `FTE Enrollment by Race_Ethnicity and Gender Fiscal Year2027-1 School.csv:9–11`, Appling County High School Hispanic counts Female 96, Male 108, Total 204; multiracial counts 15, 17, Total 32.
- Transform path: `_transform_file_frame` Total filter (301–319), before unpivot. Source labels Female/Male are retained; Total is explicitly recorded as filtered.
- Gold: the female/male Hispanic values are 96/108, and multiracial values 15/17. No `gender=Total` or `gender=all` row exists.
- Result: MATCH — intentionally filtered, with exact recomputation `96 + 108 = 204` and `15 + 17 = 32`. The exhaustive check proves no numeric Total is removed beside a suppressed component, so the same justification holds beyond this sample.

## Notes

- This audit verifies preservation and interpretation of held source data. It does not establish that GaDOE's underlying enrollment collection is itself complete or correct, or verify live publisher revisions after these files were acquired.
- No transform, contract, validator, bronze, gold, dimension, or other existing file was changed. Only this report was written; no transform or report-writing validator command was rerun.
- No early-stop condition triggered. No unresolved correctness risk or required transform fix was identified.
