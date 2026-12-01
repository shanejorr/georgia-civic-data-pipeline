# Data Review: sat_scores_highest

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: The 2025 refresh preserves every source school row and all distinct published district and state rollups; its keys, component recodes, suppression, counts, and scores match bronze exactly. No transformation accuracy defect was found.

## Summary

- Review date: 2026-10-25
- Review mode: Contract-and-manifest-first, with priority on the 2025 (2024-25 school year) file
- Scope: bronze -> `transform.py` -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 23 bronze checksums match the current bronze structure inventory; the transform predates the generated gold, manifest, contract, and passing validation report. The 2025 bronze file predates the run.

## Files Reviewed

- Transform: `src/etl/education/gosa/sat_scores_highest/transform.py`
- Contract: `contracts/education/sat_scores_highest.odcs.yaml`
- Bronze files: all 23 source files under `data/bronze/education/gosa/sat_scores_highest/` (2004-2025, with two complementary 2016 files); direct value reconciliation used every file
- Gold files: all 66 Parquet files under `data/gold/education/sat_scores_highest/year=*/` (22 years x schools/districts/states)
- Manifest: `data/gold/education/sat_scores_highest/_transform_manifest.json`
- Validation report: `data/gold/education/sat_scores_highest/_validation.json`
- Supporting docs: `data/bronze/education/gosa/sat_scores_highest/bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, the education ETL rules and data cleaning standards

## Contract Verification

- Schema/parquet column match: PASS — all 66 files have the contract's seven columns, types, and order: `year`, `district_code`, `school_code`, `demographic`, `test_component`, `num_tested`, `avg_score`.
- Column roles and grain: PASS — five natural-key fields are declared; all 176,246 gold rows are unique on that key. `avg_score` is the sole key metric; `num_tested` is its denominator component. Nullable geography keys match state/district/school levels.
- Metric units and derived quality checks: PASS — `num_tested` is a nonnegative `count` stored as Float64 because source combined-component counts can be fractional; `avg_score` is `score`, with component-specific scale SQL. The 2025 two-section score and count invariants are authored SQL checks.
- Categorical enums: PASS — the 10 demographic and 14 component values equal manifest mappings and gold distinct values. The returned 2025 EBRW label uses an existing enum value; Reading Test and WritLang Test end in 2024.
- Detail levels and layout metadata: PASS — schools/districts/states, year partitioning, default schools, local/S3 locations, and `year_range: 2004-2025` match disk.
- Foreign-key descriptors: PASS — district, composite `(district_code, school_code)` school, and demographic descriptors match their dimension keys.
- Schema hash/version consistency: PASS — recomputed `schema_hash` matches the contract; both hash and version `1.2.0` are unchanged from the pre-refresh contract, consistent with no new columns or enum values.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated 2026-10-25 13:43:25 UTC; validation timestamp 13:44:23 UTC; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 23 pass, 0 fail; all specified checks passed.
- Validator warnings explained: PASS — one `null_rate_spikes` warning covers count-only subgroup score rows in 2005-2010 and source `TFS` count suppression in 2021-2023. For example, 2021/2022/2023 bronze has 904/960/656 school `TFS` count cells. No 2025 spike was reported.
- §15b quality-check coverage: PASS — the 16 SQL checks include component ranges, historical and digital-SAT total formulas, 2025 two-section count mean, component-year coverage, subgroup-era rules, and count/score consistency.

## Manifest Verification

- Files processed coverage: PASS — 23/23 current source files listed with the correct years, including both 2016 files and the 1,389-row 2025 Era 5 file. All 23 current source hashes match the bronze structure report. No unacknowledged `read_loss` event exists.
- Categorical and recode coverage: PASS — both manifest categoricals have `unmapped_count: 0`. The 2025 source's seven component labels all map exactly; all 2025 rows are `All Students -> all`. Historical bare `Asian -> asian_pacific_islander` reflects the source's combined bucket; no split Asian or Pacific Islander rows were introduced.
- Row-count reconciliation: PASS — manifest totals 45,813 bronze records and 176,246 gold rows over 22 years; all per-year manifest gold counts match Parquet. The 2025 ledger is 1,389 bronze school/component rows -> 1,389 schools + 587 distinct district/component groups + 7 state components = 1,983 gold rows, with no source filter or deduplication.
- Metric stats sanity: PASS — 2025 manifest reports 1,711 non-null and 272 null values for each metric, with `avg_score` 3.2-1342.5 and `num_tested` 9-44,722. These agree with the Parquet files and the source's essay and SAT scales.

## Row and Join Accounting

- Bronze file/year disposition: PASS — each of the 23 files feeds its reporting year; 2016 old and redesigned files have disjoint component keys. `Recent *` measures belong to the sibling topic; national context, names, and constant assessment/indicator columns are intentionally excluded from this Georgia fact table.
- Filter accounting: PASS — the manifest's 59,129 explicit elisions are 59,052 entirely blank wide-format demographic/component cells, 72 byte-identical 2004 duplicate gold-grain rows, three 2008-2010 annotation rows, and two partial 2004 fragments duplicated by complete source records. These are cell/record dispositions, not lost observations. The 2025 file has zero filtered rows.
- Join accounting: PASS — the transform makes no dimension join. In modal rollup construction, the candidate-group anti join retains all-null groups; each winner key is unique and joins only to its own source group. In 2025 all 587 district and seven state context groups are unanimous: no unmatched group, row multiplication, or out-vote. The only divergent context groups in 2011-2025 are three 2024 district groups and one 2024 state group; the evidence-backed modal pairs are the gold values.
- Deduplication accounting: PASS — the 2004 source has 25 repeated entity IDs with byte-identical complete records, producing exactly 72 duplicate long-form keys. No other year has duplicate gold natural keys. The pre-dedup collision guard and deterministic `num_tested` tie-break retain identical values; 2025 has zero repeated school/component keys.
- Aggregation/unpivot accounting: PASS — independent reconstruction of all 2004-2010 wide cells yields exactly 118,344 gold keys and values after blank-cell elision, 72 identical duplicates, and documented invalid-score masks. For 2011-2025, all 40,234 school rows match source keys/counts/scores except seven published writing scores below 200 that are deliberately masked; 17,558 unanimous district-context groups and 106 unanimous state-context groups match exactly except three similarly masked district writing scores. The four divergent 2024 context groups use the supported modal pairs. No source rows are combined to calculate an average; district/state figures come from published context.

## Reconciliation Checks

- Artifact freshness: PASS — source hashes, run timestamps, 22 gold partitions, and manifest file/year coverage agree.
- Contract freshness: PASS — emitted contract matches the current transform and gold, with no legacy metadata dependency.
- Year coverage: PASS — 2004-2025, with both 2016 publications. The 2025 EBRW return and Reading Test/WritLang absence match actual bronze labels and contract value coverage.
- Row preservation: PASS — the full 2025 source-to-gold comparison found zero missing, extra, or mismatched school, district, or state rows; 2025 source/gold counts are 1,389/1,983 because rollup context is materialized once per group.
- Column coverage: PASS — source year, district/school codes, demographic, test component, three detail-level count/score pairs have traced gold destinations. National figures and names have documented out-of-scope/dimension dispositions.
- Recode accuracy: PASS — all observed raw component labels use explicit mappings, and 2025 has no fallback or unmapped value.
- Asian-family demographic recodes (§5b): PASS — 2004-2010 source offers no separate Pacific Islander category; historical `Asian` is the combined bucket and maps to `asian_pacific_islander`.
- Demographic mutual exclusivity (§5a): PASS — gold has no `asian` or `pacific_islander` rows alongside the combined category, and no synthesized subgroup rollup. The source's `all` lane is the only expected overlap.
- Demographic collision aggregation before dedup (§5): N/A — the source's distinct raw demographic headers map to distinct canonical categories; observed duplicate keys are byte-identical source records, not alias collisions.
- Fact-table column order (§1): PASS — year, geography, demographic, component, metrics in every Parquet file.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, names, national benchmark, or crosswalk attributes in gold.
- Canonical column vocabulary (§16): PASS — `num_tested`, `test_component`, and `avg_score` are used consistently; the Float64 count exception is documented and preserves source fractions.
- Shared categorical utilities (§10a): N/A — this topic has neither `grade_level` nor `subject`.
- Tidy long format (§9): PASS — one component and demographic per row.
- FK keys present in dimension tables (§13): PASS — zero unmatched district, composite school, or demographic keys over all 176,246 rows; the three right-side dimension key sets are unique.
- Contract-driven API semantics: PASS — categorical filter and three FK joins are coherent with the actual natural grain; count non-additivity across components is declared.
- Standards compliance (§1-§16): PASS — year/ID/metric types, aggregate-key nulling, suppression-to-null handling, component scale, validation, and year-partitioned files align with source and contract.

## Spot Checks

### Check 1: 2025 fractional count and digital SAT score

- Bronze: `sat_scores_highest_2025.csv`, school 628/0197, Combined 247.5 and 1078.2; Math 248 and 526.8; EBRW 247 and 551.4.
- Transform path: `_transform_era45` selects the three school rows, maps components, preserves decimal counts; `_modal_pair_rollup` emits the published district context.
- Gold: 628/0197 has those three exact values. Independent formula: `(248 + 247) / 2 = 247.5` and `526.8 + 551.4 = 1078.2`.
- Result: MATCH

### Check 2: 2025 suppressed essay and published state rollup

- Bronze: `sat_scores_highest_2025.csv`, 660/0205 Essay Writing has school/district `TFS` and state count 9, average 5.0.
- Transform path: `_to_float_expr` maps `TFS` to NULL; `_modal_pair_rollup` retains the null district group and the published state pair.
- Gold: school and district essay rows are present with NULL metrics; the state Essay Writing row is `(9, 5.0)`. Across all 2025 components, source has 198 suppressed school rows and 78 suppressed district context rows; gold has the corresponding 198 school and 74 distinct district/component NULL-metric rows.
- Result: MATCH

### Check 3: 2004 wide-source demographic and total

- Bronze: `sat_scores_highest_2004.csv`, 692:5050 has All Students count 285, High Verbal 506, High Math 497, High Total 1003; Asian count 10 and High Verbal 500.
- Transform path: `_transform_era1` resolves the double-space Asian score header, `_unpivot_era123` emits component rows, and the topic-local demographic override maps Asian to the combined category.
- Gold: 692/5050 has `all` reading 506, mathematics 497, verbal_math 1003, each count 285; `asian_pacific_islander` reading 500, count 10. The total formula is `506 + 497 = 1003`.
- Result: MATCH

### Check 4: 2007 and 2008 XLS schema eras

- Bronze: 2007 `ALL:ALL` has High Total0 996, Verbal0 497, Math0 499, Number Taken0 50,139; Asian count 2,744 with literal `NULL` High score. In 2008 `ALL:ALL` has High Total0 991, Verbal0 494, Math0 497, Writing0 486, Number Taken0 51,591.
- Transform path: `_transform_era23` unpivots the suffixes, interprets the 2007 literal `NULL` score as missing, and drops the 2008 annotation row.
- Gold: 2007 state all/verbal_math is `(50,139, 996)` and Asian count-only rows have NULL scores; 2008 state all/verbal_math is `(51,591, 991)` with writing 486. Both totals equal their verbal-plus-math sections.
- Result: MATCH

### Check 5: 2016 overlapping publications and 2024 context correction

- Bronze: 2016 601/0103 publishes old-SAT Combined `(77, 1311)` and redesigned Combined Test Score `(34, 1055)` in separate files. In 2024, 675/4050 Combined carries a mistaken district `(1011, 470)` and state `(37143, 505.4)` pair with no school metrics; 12 other district rows carry `(809.7, 987.8)`, 10 with school evidence, and 435 state rows carry `(32979, 1043.6)`.
- Transform path: both 2016 files flow through `_transform_era45` with distinct components. The 2024 `_modal_pair_rollup` excludes the evidence-free erroneous pair and selects the supported pair.
- Gold: both 2016 school components are present with their respective values; the 2024 district is `(809.7, 987.8)` and state Combined is `(32979, 1043.6)`.
- Result: MATCH

### Check 6: intentionally absent wide cell

- Bronze: the 2004 file includes many elementary/middle-school records whose High-score and Number Taken cells are all blank; its 2,245 complete records expand to 67,350 possible demographic/component cells, 54,189 of them empty.
- Transform path: `_unpivot_era123` elides a cell only when both metrics are NULL; the manifest records the elision.
- Gold: independent wide-cell reconstruction matches all 13,089 2004 gold rows after removing those empty cells and 72 identical duplicates; no empty observation is fabricated.
- Result: MATCH

## Notes

- The 2025 source is the class of 2025 / 2024-25 school-year file. Its EBRW label is reused for the digital SAT Reading and Writing section, while the former Reading Test and WritLang Test rows are absent. The contract documents the resulting trend gap and cross-era limits.
- The 2025 source reports the combined count as the mean of the two section counts. The state `(44,722)` is the source's rounded form of `(44,722 + 44,721) / 2 = 44,721.5`; the authored quality check allows that 0.5 rounding difference.
