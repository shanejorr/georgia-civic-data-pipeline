# Data Review: school_zone_population

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 3,890 rows' population, margins, land area and density match independent recomputation, but the grade-variation flag misses changes in the land footprint used to calculate area and density.

## Summary

- Review date: 2026-10-07 (America/New_York; artifact timestamps are UTC on 2026-10-08).
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including the crosswalk and dimension inputs.
- Artifact freshness: FRESH — all six profiled input checksums match; no unanalyzed files; current transform predates the manifest; passing validation follows the manifest.
- Independently reconstructed all estimates from all three raw JSON files and the complete 139,190-row crosswalk, without calling the topic transform or its calculation helpers. Exact matches for every served metric on all 3,890 rows. The population-based flag also matches the implemented algorithm; its stated meaning is incomplete (Fix 1).
- No prior review report was read. No transform, download, standalone validator that writes artifacts, dependency synchronization, branch switch or commit was performed. Only this report was written.

## Files Reviewed

- Transform: `src/etl/education/school_zones/school_zone_population/transform.py`.
- Contract: `contracts/education/school_zone_population.odcs.yaml`.
- Bronze files: `data/bronze/education/school_zones/school_zone_population/acs5_2024_block_groups_b1.json`, `acs5_2024_districts_b1.json`, `acs5_2024_counties_b1.json`, and `_provenance.md` in that directory. Every data row and numeric source cell was inspected computationally.
- Gold files: `data/gold/education/school_zone_population/year=2027/schools.parquet` (the only topic parquet; 3,890 rows).
- Manifest: `data/gold/education/school_zone_population/_transform_manifest.json`.
- Validation report: `data/gold/education/school_zone_population/_validation.json`.
- Other actual data: `data/gold/education/school_attendance_zone_block_groups/year=2027/schools.parquet`; `data/gold/_dimensions/block_groups.parquet`; `data/gold/education/_dimensions/districts.parquet`; `data/gold/education/_dimensions/schools.parquet`; selected non-geometry columns of `data/gold/education/school_attendance_zones/year=2027/zones.parquet`; and `data/gold/education/school_zone_income/year=2027/schools.parquet` for classification comparison.
- Supporting docs/code: the topic's `bronze-data-structure.md`, `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/school-attendance-zones.md`, root and ETL/domain instructions, the cleaning standards/checklist and workflow skills, `school_zone_population/download.py`, `school_zone_income/transform.py`, `census/acs/_acs.py`, and relevant manifest/emitter/freshness-gate utility code.

## Contract Verification

- Schema/parquet column match: PASS — all 12 names and their order match `schema[0].properties[]` and the authored declaration.
- Column roles and grain: PASS — `(year, district_code, school_code, zone_level, age_bracket)` is unique. `estimate_source` and `zone_differs_by_grade` are explicitly excluded from grain. Exactly one headline metric, `num_population`; no metric components.
- Metric units and derived quality checks: PASS — population and its margin are `count`; density and its margin are `rate_per_area`; land is `area`. All five have non-negative guards; density is correctly exempt from percentage scaling.
- Categorical enums: PASS — actual values exactly match `zone_level={elementary,middle,high}`, `age_bracket={all,5_17}` and `estimate_source={school_district,county,block_groups}`. The boolean has both values. The meaning of that boolean fails for land-only grade changes (Fix 1), despite valid type/vocabulary.
- Detail levels and layout metadata: PASS — only `schools`, default `schools`, year partition 2027, correct local/R2 paths. The descriptions explicitly distinguish the zones' 2026-27 school year from the ACS 2020-2024 survey period.
- Foreign-key descriptors: PASS — district joins on `district_code`; school joins on composite `(district_code, school_code)`.
- Schema hash/version consistency: PASS — independently recomputed hash `a813c4d8d2df95baf656a317cd54f57182e6061e95be1e0af0abe5bd2f21f8b7` matches; version `1.0.0`; education domain and school_zones subtopic agree.
- Additivity semantics: PASS — the contract flags overlapping `zone_level`, `school_code` and `age_bracket` axes and explains pooled density and overlapping split-grade schools. A sum across every gold row is deliberately not a state population total.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-08T02:53:06.537622+00:00`; validation `2026-10-08T02:53:06.630500+00:00`, `passed=true`. Transform mtime `2026-10-08T02:42:21.799697+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 20 pass, zero fail, zero warning. Independently executed all 17 contract SQL checks read-only: non-empty count 3,890 satisfies its positive-count assertion; every violation-count query returns zero.
- Validator warnings explained: N/A — none. Independently confirmed 295 NULL population margins and 295 NULL density margins, all controlled whole-area `all` rows: 294 school-district rows and one county row. No population or density estimates are NULL.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover age-subset bounds, density formulas and co-null relationships, positive land, exactly two bracket rows, equal zone attributes across brackets, uncertainty withholding, margin missingness, and consistency of published figures. These gold-only checks cannot detect an omitted source land-variation signal, which the direct reconciliation exposed.

## Manifest Verification

- Files processed coverage: PASS — all three JSON inputs, their complete column sets and their correct row counts are recorded under school year 2027 and era `acs5_2020_2024`. Documentation files are not ingestion inputs. Six profiled checksums, including the three gold dependencies, match actual bytes.
- Categorical and recode coverage: PASS for the recorded recode — all seven B01001 cell identifiers are accounted for: `_001 -> all`, `_004/_005/_006/_028/_029/_030 -> 5_17`, `unmapped_count=0`. Zone levels are preserved from the crosswalk; estimate-source values are explicit classification results, not arbitrary fallback labels. The grade-variation derivation is defective as described in Fix 1.
- Row-count reconciliation: PASS for gold — manifest 3,890 equals actual 3,890, representing 1,945 zones twice. Generic bronze/year counters are incomplete: `total_bronze=0`, `years_processed=0` despite 7,787 source geography rows; the named row-ledger note deliberately opts out of tracking them. Independent accounting below supplies the missing ledger; no source or output row loss was found. This telemetry issue is follow-up, not a second proven value defect.
- Metric stats sanity: PASS — independently matched non-null counts, NULL counts, minima, maxima and rounded means for all five metrics. Population range 176–134,906; land 0.455–899.240 sq mi; density 0.8–11,349.7 residents/sq mi. No impossible values.
- Read-loss accounting: PASS — no read-loss events; raw JSON row counts match each `files_processed.bronze_rows`.

## Row and Join Accounting

The input and output grains differ. ACS rows are source geographies; crosswalk rows allocate them to school zones by grade. Every source file is completely parsed before the following dispositions.

| Input/step | Before | After/disposition |
|---|---:|---|
| Block-group JSON | 7,446 geographies | 7,446 unique 12-digit GEOIDs; all seven estimate/MOE pairs read |
| School-district JSON | 182 geographies | 180 standard districts map 1:1; `00003` and `99999` excluded from the published-standard-district lookup |
| County JSON | 159 geographies | 159 unique 5-digit FIPS lookup rows; one county used for a whole-county zone |
| Crosswalk | 139,190 zone/grade/block-group rows | 9,036 zone/grade groups; 2,110 district/grade groups |
| Average shares over a zone's served grades | 139,190 rows | 32,855 unique zone/block-group weight rows |
| Weighted sums over block groups | 32,855 rows | 1,945 zone records |
| Published-figure substitution | 1,945 zones | 388 district, 1 county, 1,556 block-group zones; 1,945 records retained |
| Age-bracket expansion | 1,945 zones | 3,890 school-detail rows: one `all`, one `5_17` per zone |
| Withholding, dedup, export | 3,890 rows | Zero withheld observations, zero duplicates, 3,890 written rows |

- Bronze file/year disposition: PASS — one ACS vintage, 2024, explicitly attached to zone school year 2027. All three files independently sum to 10,940,407 residents and 1,905,268 aged 5-17. No additional schema era exists.
- Filter accounting: PASS — the only source-geography lookup exclusion is the two nonstandard Census districts. All 7,446 block groups remain in the source lookup; 7,257 are touched by the collected-zone crosswalk. The remaining 189 contain 279,219 ACS residents outside that crosswalk's supplied block-group inventory and do not create standalone school rows. All 159 counties are parsed, although 158 are unused published-value lookups. These are coverage/lookup dispositions, not silently discarded school observations.
- Join accounting: PASS — the crosswalk natural key `(district_code,school_code,zone_level,grade_level,block_group_geoid)` has zero duplicates. District Census mapping is unique in both directions, with zero missing standard districts. The block-group dimension has zero duplicate GEOIDs; every crosswalk GEOID resolves in both ACS and land lookups. Population and land weights share all 32,855 keys; all joins feeding the rollup preserve this cardinality. Published district/county keys are unique within source type; attaching them is many-to-one, yielding 389 substitutions without multiplying the 1,945 zone keys. Source lookup classifications agree for every zone with income gold.
- Deduplication accounting: PASS — zero duplicate source geography keys, zero duplicate crosswalk keys and zero duplicate final natural keys. The final collision guard and explicit `sort_col` dedup are a no-op; no legitimate observation is selected away.
- Aggregation/unpivot accounting: PASS — source six-cell age sums, grade-averaged population/land weights, weighted block-group sums and margins independently recomputed. All 3,890 metric rows match exactly after published substitution, whole-person/0.001-area/0.1-density rounding and withholding.
- Weight accounting: PASS — every positive-2020-population crosswalk share equals `num_population / num_block_group_population`. Ten touched block groups with no 2020 population also have zero ACS residents; none are lost through a zero weight. Missing grades enter each zone/block-group mean with zero contribution, through the number of grades served by that zone.

### Gold counts by source and level

Each count below occurs separately for both `all` and `5_17`; all rows use school detail and year 2027.

| Level | Block groups | School district | County | Zones per bracket |
|---|---:|---:|---:|---:|
| elementary | 986 | 125 | 0 | 1,111 |
| middle | 336 | 130 | 0 | 466 |
| high | 234 | 133 | 1 | 368 |
| Total | 1,556 | 388 | 1 | 1,945 |

## Reconciliation Checks

- Artifact freshness: PASS — checksum inventory and generation ordering verified; no unexpected gold files.
- Contract freshness: PASS — exact current schema/order/hash, current output counts and school-year layout; no `_metadata.json` dependency.
- Year coverage: PASS — only 2027 gold, sourced by ACS vintage 2024 and the 2027 crosswalk; no fabricated extra year.
- Row preservation: PASS — all 1,945 crosswalk zones present, no extra zones, exactly two bracket rows each; 1,907 distinct schools in 175 districts.
- Column coverage: PASS — all 14 B01001 numeric columns contribute to population or margin; geography parts provide lookup keys. `NAME` is legitimately excluded. Source/crosswalk IDs do not leak into school facts. Land and density have explicit reverse lineage.
- Recode accuracy: FAIL — cell-to-age mapping and zone/source vocabulary are correct, but `zone_differs_by_grade` ignores changing land shares (Fix 1).
- Asian-family demographic recodes (§5b): N/A — no race data or demographic recode.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic column. The overlapping age total/subset is explicitly declared.
- Demographic collision aggregation before dedup (§5): N/A — no demographic aliases or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS for the enforced domain prefix and contract agreement — year, district, school, zone level and age precede metrics. The two non-grain descriptive attributes follow metrics; this does not affect keys, values or joins.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — all absent from actual parquet.
- Canonical column vocabulary (§16): PASS — population counts use `num_`; area/density names identify their units; no conflicting assessment/grade vocabulary.
- Shared categorical utilities applied (§10a): N/A — no gold `grade_level` or academic `subject`; validated crosswalk grade strings are internal weighting inputs.
- Tidy long format (§9): PASS — age brackets are rows; no sex/age-cell/year columns in gold.
- FK keys present in dimension tables (§13): PASS — all 175 district keys and 1,907 composite school keys resolve; school dimension composite key is unique.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL only for the grade-variation field's stated meaning (Fix 1); key/filter/FK descriptors otherwise agree with actual rows.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS for values/types/scale/sentinel handling, with the stated flag defect and provenance-counter follow-up. Actual types are Int32 year, string keys/categories, Int64 population/MOE, Float64 area/densities and boolean grade flag. Strict casts are safe for this inspected all-numeric JSON inventory. Only the controlled-MOE sentinel is negative, and it is correctly NULLed.

## Spot Checks

### Check 1: Block-group aggregation and zero-estimate margin rule

- Bronze: `data/bronze/education/school_zones/school_zone_population/acs5_2024_block_groups_b1.json`, GEOID `130099701011`: total 1,558 ±375; six school-age estimates `[56,93,0,49,105,34]`, margins `[50,82,14,56,83,41]`. Crosswalk zone `605/0300/elementary` serves grades 03–05 and touches 27 block groups. This group's population weight is `0.01590594744121715`, land weight `0.008614471373194552`.
- Transform path: `read_acs` lines 266–306, `zone_rollup` lines 457–497, `to_long` lines 641–673. Independently apply the six-cell zero-estimate quadrature rule, then weighted quadrature over block groups.
- Gold: weighted raw totals 26,197.362833359322 ±1,771.9069187836851 and 3,565.5033429972204 ±575.8036054805235 become `all=26,197 ±1,772`, `5_17=3,566 ±576`. Land 119.226 sq mi; densities 219.7 and 29.9; density margins 14.9 and 4.8.
- Result: MATCH — aggregated source rows, including a zero cell, accounted for; no component fabricated or silently lost.

### Check 2: Controlled published district total

- Bronze: `data/bronze/education/school_zones/school_zone_population/acs5_2024_districts_b1.json`, Appling County Census district `00060`: `B01001_001E=18493`, `B01001_001M=-555555555`; six school-age estimates `[661,763,450,711,480,329]` sum to 3,394; margins `[135,166,82,235,157,129]` yield a rounded margin of 386.
- Transform path: `read_acs` lines 279–293 masks the controlled margin; `map_districts` lines 355–383 maps `00060 -> 601`; `area_estimates` lines 570–635 substitutes published figures.
- Gold: `601/0103/high`, source `school_district`: `all=18,493`, margin NULL; `5_17=3,394 ±386`; land 508.273; densities 36.4 and 6.7. The all-ages density margin is also NULL.
- Result: MATCH — published figures preserved, sentinel never treated as a negative margin or zero uncertainty.

### Check 3: Whole-county military-extension case

- Bronze: `data/bronze/education/school_zones/school_zone_population/acs5_2024_counties_b1.json`, Chattahoochee `13053`: total 8,887 with controlled margin; six age cells `[162,158,43,103,213,48]` sum to 727; margins `[91,79,33,67,51,34]` yield 154 after rounding.
- Transform path: whole-area classifier invoked at lines 1605–1612; `area_estimates` lines 583–635 joins county published figures. The crosswalk's extension prevents substitution of the smaller unified district's figures.
- Gold: `626/0206/high`, source `county`: `all=8,887`, margin NULL; `5_17=727 ±154`; land 248.737; densities 35.7 and 2.9; age-density margin 0.6.
- Result: MATCH — correct county substitution and both bracket rows retained.

### Check 4: Grade-varying population footprint

- Bronze: block-group JSON and crosswalk for `625/0199/middle`, grades 06–08, 29 block groups. GEOID `130510105023` has total 781 ±320, school-age cells `[45,0,0,0,47,0]`, margins `[68,14,14,14,73,14]`; its averaged population/land weights are `0.1686143572621035` / `0.5521415526651102`.
- Transform path: `zone_rollup` lines 463–497 averages over all served grades, treating absent grade/block-group entries as zero; `to_long` rounds the resulting sums.
- Gold: raw rollups 37,286.52185322351 ±2,412.6512426836994 and 4,931.899956125937 ±597.2314170368127 become 37,287 ±2,413 and 4,932 ±597; land 42.987; densities 867.4 and 114.7; flag true.
- Result: MATCH — grade averaging and zero-cell margin treatment independently reproduced.

### Check 5: Land-only grade variation missed by the flag

- Bronze: block-group JSON, GEOID `131759503001` (Laurens): total 1,151 ±356; six age cells `[51,0,0,0,12,0]`. The actual crosswalk input for Northwest Laurens Elementary `687/0201/elementary` allocates the same 125/1,179 population share at all grades, but land share `0.7320049647431675` for k–02 and `0.7148569042905292` for 03–05. The block-group dimension's land is 4.848 sq mi.
- Transform path: `zone_rollup` line 463 uses income's population-only `grade_variation`; lines 465–497 independently average differing land shares, so the area is a mean across grades while the flag remains false.
- Gold: both bracket rows say `zone_differs_by_grade=false`, with land 199.454. Actual per-grade land rollups are 199.49570297935108 for k–02 and 199.41256918227668 for 03–05: a 0.0831337970744 sq mi difference, about 53.2 acres. Population/density numbers still match the implemented averaging formula.
- Result: MISMATCH — the flag does not disclose this land-footprint averaging (Fix 1).

### Check 6: Intentional nonstandard-district lookup exclusion

- Bronze: district JSON includes Fort Stewart `00003`, total 9,702, and Remainder of Georgia `99999`, total 15,104.
- Transform path: `map_districts` lines 359–379 inner-joins the uniqueness-checked standard-district map and explicitly reports both unmatched Census IDs.
- Gold: neither is emitted as a standalone district or school key; all school keys instead derive from the actual crosswalk. Fort Stewart extension populations can contribute through block-group rows where the crosswalk includes them, rather than an invented standard-district key.
- Result: MATCH — explicit lookup exclusion, not lost standard-district observations; all 180 standard districts match.

## Needs Follow-up

- Runtime provenance counters do not record actual bronze totals or processed years: `total_bronze=0`, `years_processed=0`; the note also says no rows are filtered despite the explicit nonstandard-district lookup exclusion. Independent full accounting found no lost observations, so this is not a separate proven gold accuracy defect. Record the heterogeneous source grains and lookup exclusions explicitly on a future provenance improvement.
- Whole-district eligibility's reference-block universes and extension geometry were reviewed through code, recorded diagnostics and agreement with income's classification, rather than independently reconstructing the statewide block geometry. The 99% classification threshold is an explicit shared method, not a discovered error. Numeric published substitutions were checked exhaustively against actual bronze.

## Required Fixes

### Fix 1: Include land-footprint changes in the grade-variation flag

- **Severity**: MEDIUM
- **Issue**: `zone_differs_by_grade` is described as indicating that a school's zone is not the same area at every grade and that the row averages across those grades. Its derivation only compares block-group population allocations, so it remains false when land allocations differ while population allocations are identical. The topic then serves an averaged land area and density without the promised indicator.
- **Evidence**: Bronze `data/bronze/education/school_zones/school_zone_population/acs5_2024_block_groups_b1.json` contains Laurens GEOID `131759503001`, total 1,151 ±356. Its actual crosswalk input `data/gold/education/school_attendance_zone_block_groups/year=2027/schools.parquet` gives `687/0201/elementary` the same 125/1,179 population share in all six grades, but land shares 0.7320049647431675 for k/01/02 and 0.7148569042905292 for 03/04/05. With dimension land 4.848, the complete grade-specific land totals differ by 0.0831337970744 sq mi (199.49570297935108 vs 199.41256918227668), while population gold serves the mean 199.454 and `zone_differs_by_grade=false` on both rows. Across the full crosswalk, three false-flag zones have per-grade land-total differences greater than 0.001 sq mi: `687/0201/elementary`, `708/0197/elementary`, `633/0287/elementary`. This is larger than binary floating-point noise. The imported helper signatures use only block-group IDs and `num_population`, proving why land-only changes are missed.
- **Location**: `src/etl/education/school_zones/school_zone_population/transform.py:463` (population-only variation reused for both population and land weights at lines 464–467 and propagated at line 483); the served meaning is authored at lines 1455–1466.
- **Suggested fix**: In this topic's `transform.py`, augment the existing population-based grade-variation result with a comparison of the per-grade block-group land-share allocations, aligned over the zone's full block-group set with missing shares treated as zero. OR meaningful land variation into `zone_differs_by_grade` before creating the weights, using a small numerical tolerance to avoid classifying mere floating-point summation noise as a change. Preserve the current averaging formulas and grain. On regeneration, both rows for `687/0201/elementary` must have the flag true while the current numeric estimates remain unchanged; confirm the other material land-only cases too.

## Notes

- The review did not stop early. Full source inventories, every numeric source cell, all final metric rows, source lookup cardinalities and categorical values were checked. No forecast or synthetic current-year population was introduced: year is explicitly the zones' school year.
- Land can slightly exceed the drawn polygon area because the crosswalk allocates census blocks. The manifest records maximum ratio 1.0578 and its 10% plus 0.01-sq-mi gate; this is documented approximation, not evidence of wrong units. Published district vs block-group discrepancies are also explicitly reported, and the published figures are the declared output for whole-area zones.
- No observation meets the withholding rule on this run, so no real withheld-value trace exists. The strict rule, co-null handling and zero observed withholding count were verified; no artificial test records or files were created.
- Shared gold was treated as read-only throughout. Existing worktree changes were left intact.

## Fixes applied (2026-10-07, after review)

- **Fix 1** applied: this topic's `grade_variation` ORs income's population-set test with a land test: the zone's land summed per grade (crosswalk land shares times dimension land) differs between its grades by at least 0.001 sq mi, the served precision (`LAND_GRADE_DIFF_SQ_MI`). Twelve zones differ by any amount above floating-point noise; 9 by less than 0.001 sq mi, which cannot change a served land area. After the re-run, `687/0201/elementary`, `708/0197/elementary` and `633/0287/elementary` carry `zone_differs_by_grade = true` on both rows (19 zones in all, manifest `zones.zones_differing_by_grade`); every population, margin, density and land value is unchanged. The column description now names both tests. Test: `test_land_only_difference_between_grades_flags_the_zone`. Validation 20/0/0.
- Needs Follow-up (bronze counters): not changed; income records the same (bronze rows are geographies, gold rows zones; the `row_ledger` note says so).
