# Data Review: school_attendance_zone_tracts

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 3

Summary: Square-degree area measurements change current block allocations; population-share formulas and their NULL conditions also lack required contract checks. Overlapping same-school phase-in polygons also slightly bias land shares. Source coverage, keys and current ratio arithmetic otherwise reconcile.

## Summary

- Review date: 2026-09-28
- Review mode: Contract-and-manifest-first, read-only except for this report.
- Scope: Census bronze and validated zones dependency -> transform.py -> contract -> validator -> actual gold. This is the normal fact-topic review, not a separate certification of every upstream zone boundary.
- Artifact freshness: FRESH — both bronze freshness gates pass, the zones hash matches the crosswalk manifest, and current transform/gold/manifest/validation timestamps are ordered correctly.
- Current output: 15,407 school rows in year 2027, 150 districts, 1,747 schools, 1,817 school/level/grade runs, 2,549 tracts.
- No transform, contract, bronze, gold, validation artifact or utility was changed. Recomputations and counterexamples ran in memory, with Python bytecode writes disabled.

## Files Reviewed

- Transform: `src/etl/education/school_zones/school_attendance_zone_tracts/transform.py`.
- Contract: `contracts/education/school_attendance_zone_tracts.odcs.yaml`.
- Bronze profile: `data/bronze/education/school_zones/school_attendance_zone_tracts/bronze-data-structure.md`. This folder intentionally contains only that document; its checksums reference shared Census inputs.
- Actual Census bronze: all 159 `data/bronze/census/reference/blocks/dec_pl_2020_blocks_*.json` files; `BlockAssign_ST13_GA.zip` (both school-district assignment tables); `tl_2020_13_tabblock20.zip` (all block identifiers, land/water areas and interior points). The tract-boundary ZIP was inventory/checksum verified.
- Actual zone bronze inspected: Savannah `data/bronze/education/school_zones/school_attendance_zones/625/infofinder__set003.json`, `infofinder__set005.json`, `infofinder__set007.json`, `infofinder__set009.json`, with relevant `sources.yaml` entries; all 1,604 files listed by the zones profile passed its freshness gate.
- Dependency: `data/gold/education/school_attendance_zones/year=2027/zones.parquet`, its manifest and `_validation.json`; `data/gold/education/_geometries/census_blocks_2020.parquet` and school-district reference mapping.
- Gold: `data/gold/education/school_attendance_zone_tracts/year=2027/schools.parquet` (the only fact file).
- Manifest: `data/gold/education/school_attendance_zone_tracts/_transform_manifest.json`.
- Validation: `data/gold/education/school_attendance_zone_tracts/_validation.json`.
- Dimensions: schools and districts under `data/gold/education/_dimensions/`; tracts under `data/gold/_dimensions/`.
- Supporting code/docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/school-attendance-zones.md`, repository/ETL/education instructions, cleaning standards and review checklist, workflow skill instructions, zones `_reference.py`/`_levels.py`, `build_geometry_layers.py`, `src/utils/geo/{crs,geoparquet}.py`, and relevant manifest/metadata/contract-emitter/validator code. No prior review reports were consulted.

## Contract Verification

- Schema/parquet column match: PASS — all 13 columns match in name, order and physical type; Int32 year, string keys/grades, Int64 counts, Float64 shares, Boolean largest flag.
- Column roles and grain: PASS — `(year, district_code, school_code, zone_level, grade_low, tract_geoid)` is unique. `grade_high` and the largest flag are explicitly excluded from grain. There are no NULL keys.
- Metric units and derived quality checks: PASS for declared types/ranges — two count components, three proportions, headline `pct_of_tract_population`. The area-weight formula itself fails independent measurement (Fix 1), and cross-column coverage needs Fix 2.
- Categorical enums: PASS — actual values match emitted enums; zone levels are elementary/middle/high. Grade-low values are `k,01,02,03,04,05,06,07,08,09,10`; grade-high values are `k,01,02,03,04,05,06,07,08,09,12`. Grade-run boundaries derive from canonical source bands, not fallback labels.
- Detail levels/layout: PASS — only `schools`, only `year=2027`, correct partition/path/local-gold metadata; no unexplained parquet files.
- Foreign-key descriptors: PASS — district FK, composite `(district_code, school_code)` school FK, global tract FK all agree with actual joins.
- Schema hash/version consistency: PASS — independently recomputed `01a2f75fccb589fb5b00a31753d63f88441c48e67944240649c133977f51e076`; version 1.0.0. No schema change is needed for the required numerical/quality fixes.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-09-28T13:13:00.343556+00:00`; validation `2026-09-28T13:13:00.463799+00:00`; 20 pass, 0 fail, 0 warning. Transform mtime is `13:11:50.515283+00:00`; parquet mtime `13:13:00.340793+00:00`.
- Contract-driven checks: PASS — independently reran `run_topic_validation(..., write_report=False)`: all 20 checks pass, including schema, grain, quality SQL, composite FKs, vocabulary, geography and disclosure. Also executed all 13 contract SQL queries directly in an in-memory DuckDB connection.
- Validator warnings explained: N/A for the crosswalk; upstream geometry warnings remain a dependency limitation listed below.
- §15b quality-check coverage: FAIL — share-sum checks, over-assignment and grade ordering exist, but row-level share identities and zero-denominator NULL rules are unenforced (Fix 2).

## Manifest Verification

- Files processed coverage: Incomplete provenance — `files_processed=[]`, although the crosswalk reads zones and blocks. `notes.zones` pins the zones hash/time, and block-grade accounting is present; this is not evidence that inputs were skipped. Independent source reconciliation closes current-data coverage, but the manifest does not pin the reference-block layer.
- Categorical/recode coverage: Incomplete provenance — `categorical_mappings={}`. Actual inherited levels and generated grade runs were checked directly. There is no positive `unmapped_count` and no recorded/unacknowledged read-loss event.
- Row-count reconciliation: PASS — `total_gold=15407` matches parquet; 1,789 source zone rows become 1,817 grade runs and 15,407 tract rows. `years_processed=0` and `total_bronze=0` reflect absent input records, not missing 2027 output.
- Metric stats sanity: PASS — recomputed counts/nulls/ranges match; `num_population` 0–11,630, denominator 0–12,356. There are 1,701 zero allocations, 43 NULL tract-population shares over 10 empty tracts, 16 NULL area shares over five water-only tracts, and no NULL zone-population shares. Each NULL condition matches its actual denominator.

## Row and Join Accounting

| Stage / source | Rows / disposition |
| --- | --- |
| 159 county Census JSON files | 232,717 unique blocks; 10,711,908 people; one schema era (2020) |
| TIGER block attributes | 232,717 unique block IDs; population lookup retains 232,717; zero missing/mismatched populations |
| Unified / secondary BAF tables | Each has 232,717 unique block IDs; both joins retain 232,717; zero assignment mismatches |
| Reference block attributes | Every land area, water area, longitude and latitude matches raw TIGER |
| Tract population aggregation | 232,717 blocks -> 2,796 unique tract totals; every served denominator matches bronze independently |
| Zones input | 1,789 rows; 1,787 distinct school/level pairs; all pairs represented in crosswalk |
| Grade runs | 1,817 runs; no missing or extra school/level pairs |
| Final tract-total left join | 15,407 -> 15,407; zero unmatched tracts; unique right-side key |
| Dimension joins | 15,407 -> 15,407 each; zero unmatched fact keys and zero duplicate right-side keys |
| Final grain | 15,407 unique tuples; no deduplication or retained-row tie-break |

| Level | Input zone rows | School/grade runs | Final tract rows |
| --- | ---: | ---: | ---: |
| elementary | 1,036 | 1,057 | 6,873 |
| middle | 418 | 423 | 4,448 |
| high | 335 | 337 | 4,086 |
| Total | 1,789 | 1,817 | 15,407 |

- Bronze file/year disposition: PASS — shared source inputs intentionally replace topic-local bronze; 2020 population weights support the documented 2026–27 zones (`year=2027`). Vendor enrollment fields and zone provenance remain outside this fact table.
- Filter accounting: PASS under the documented allocation model — blocks are restricted by BAF district/level; positive weights emit rows, zero weights are gaps. All four block-grade counters reproduce exactly: 96,539 straddling + 2,358,168 interior-point + 8,259 edge + 55,924 gap = 2,518,890 block-grade evaluations. These are not unique-block counts.
- Join accounting: PASS — all relevant key multiplicities and unmatched counts checked above. Tracts outside served zones are not fabricated into zero rows.
- Deduplication accounting: N/A — no silent `unique`/dedup step. Same-school source rows are combined by grade; contiguous equivalent assignments form runs.
- Aggregation/unpivot accounting: PASS for row coverage — only four districts change zone-row/run totals: 625, 52 -> 62; 657, 16 -> 28; 687, 8 -> 10; 708, 12 -> 16. Source bands, neighbor bands and phased rezoning explain the splits. Block allocations aggregate to tract rows. Area-based values need Fixes 1 and 3.
- Full in-memory replay: all keys, grade bounds, integer counts, population shares and largest flags match gold exactly. Eight area cells differ only by summation order, maximum 3.33e-16; none differ by more than 1e-12. This is reproducibility evidence, separate from independent formula testing.
- Independent scalar allocation/remainder calculation: zero integer mismatches for 434 Calhoun elementary blocks, 6,348 Savannah elementary blocks, 6,348 Savannah middle blocks at each of grades 6 and 7, and 6,536 Gwinnett middle blocks. This confirms the implementation of the stated rules; using square-degree inputs to those rules remains wrong.

## Reconciliation Checks

- Artifact freshness: PASS — crosswalk freshness gate: all 162 checksums match, no unanalyzed files. Zones freshness gate: all 1,604 match, no unanalyzed files. Current zones SHA-256 is `09ea8ed6f6f9e79b8f8f433e55cfed990c2944ac4cade32c0d07f9c280e86320`, exactly the manifest pin. Zones validation passes and postdates zones output.
- Contract freshness: PASS — schema/hash/current output agree, no legacy metadata dependency; current transform reproduces gold within floating-point tolerance.
- Year coverage: PASS — one source-weight era, 2020, and one effective school year, 2027; no invented annual observations.
- Row preservation: PASS — ledger above explains all source-zone/run/output changes; no unmatched keys or unexplained disappearing school/level pairs.
- Column coverage: PASS — complete field lineage below; population is residents, not student enrollment.
- Recode accuracy: PASS — no fallback categorical maps; leading zeros survive district/school/tract identifiers. Same-school phased source code `00199` arrives from the validated zones dependency as `0199`.
- Asian-family demographic recodes (§5b): N/A — no demographic axis.
- Demographic mutual exclusivity (§5a): N/A — no demographic axis.
- Demographic collision aggregation before dedup (§5): N/A — no demographic axis or dedup.
- Fact-table column order (§1): PASS for the education domain prefix and contract/parquet agreement. Broader ordering convention is not exact: tract FK follows grade categoricals, largest Boolean follows metrics; this does not alter keys or values.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, labels or descriptive names. `tract_geoid` is the crosswalk's legitimate natural FK, not a redundant dimension attribute.
- Canonical column vocabulary (§16): PASS — counts/shares and grade codes conform; band endpoints are intentionally `grade_low`/`grade_high`.
- Shared categorical utilities (§10a): N/A for `grade_level`/`subject`; canonical zone-band utilities supply the grades.
- Tidy long format (§9): PASS — one tract/run per row, no year/demographic columns.
- FK keys present in dimensions (§13): PASS — all three FK joins resolve, including composite school keys.
- Contract-driven API semantics: PASS for grain, FK joins and categorical filters; known non-additivity across zone levels and grade runs is declared. Area-share accuracy and missing quality invariants require fixes.
- Standards compliance: FAIL for equal-area measurement and §15b coverage. Same-school overlap allocation also needs Fix 3. Count/proportion scale, suppression handling, IDs, row grain and output layout pass. Manifest completeness is noted separately below.

### Field lineage

| Gold fields | Source / expression |
| --- | --- |
| `year` | Zones build constant 2027, effective school year 2026–27 |
| `district_code`, `school_code`, `zone_level` | Validated zones rows; natural school composite key |
| `grade_low`, `grade_high` | Canonical zone bands expanded per grade; contiguous same-weight/same-person assignments compressed by `_school_runs` |
| `tract_geoid` | First 11 digits of Census block GEOID, retained from reference blocks |
| `num_population` | Raw `P1_001N` allocated per block/grade by zone weights, largest remainder, then summed by school/run/tract |
| `num_tract_population` | All bronze block `P1_001N` in the tract, including blocks outside served zones |
| `pct_of_tract_population` | Allocated people / whole-tract population; NULL for zero denominator |
| `pct_of_tract_area` | Sum of TIGER `ALAND20 * block_weight` / all tract ALAND20; NULL for no land. This is modeled block-weighted land, not direct zone/tract polygon intersection |
| `pct_of_zone_population` | Allocated tract people / total allocated people in the school/level/grade run |
| `is_largest_zone_for_tract` | Per-grade population rank, then allocated land, district and school tie-break; true only if first for every grade in the run |

## Spot Checks

### Check 1: Complete district-outline aggregation

- Bronze: `data/bronze/census/reference/blocks/dec_pl_2020_blocks_037.json`, TIGER block ZIP and BAF. Example block `130379501001000` has P1_001N=17. Calhoun's complete 434-block universe consists of tract `13037950100`: 207 blocks, 2,760 people, 480,739,622 m² land; tract `13037950200`: 227 blocks, 2,813 people, 245,451,880 m² land. `sources.yaml` district 619 explicitly assigns one elementary school, 0179, the district outline.
- Transform path: `_reference.district_block_mask`, `_grade_weights` interior-point branch, `district_level_rows` aggregation, `tract_totals`, `build` (lines 264–340, 384–396).
- Gold: school `619/0179`, elementary k–05: two rows, 2,760 and 2,813 people; tract population/area shares both 1.0. Zone shares recompute as 2760/5573=0.49524493091692084 and 2813/5573=0.5047550690830791.
- Result: MATCH — all blocks accounted for; no straddling, edge or gap blocks.

### Check 2: Split-block area and largest-remainder failure

- Bronze: `data/bronze/census/reference/blocks/dec_pl_2020_blocks_051.json`, block `130510108113007`: P1_001N=305, P3_001N=222. Block geometry comes from `tl_2020_13_tabblock20.zip`. Savannah elementary source sets 003 and 007 contain school codes 0200, 3064 and 4052; current validated zones supply their clipped polygons.
- Transform path: `_coverage_matrices` lines 159/170, `_grade_weights`, `_apportion`, tract aggregation.
- Current square-degree weights: 0.6601944518467433 / 0.3225328376776339 / 0.01727271047562272 -> 201 / 99 / 5 people.
- Independently measured EPSG:5070 intersection areas: 1,109,726.5678161073 / 541,983.2489911692 / 29,029.128009746993 m². Normalized weights 0.6602611138619862 / 0.32246724017582223 / 0.017271645962191527 -> 202 / 98 / 5 people. Both allocations conserve 305; only the latter uses the prescribed physical areas.
- Gold: tract `13051010811`, district 625, elementary k–05: school 0200 has 2,421 people and share 0.3445772843723313, versus equal-area 2,422 and 0.3447196128664959; school 3064 has 4,488 versus 4,487. Denominator remains 7,026.
- Result: MISMATCH — confirmed Fix 1.

### Check 3: Grade-specific phased source rows

- Bronze: Savannah `infofinder__set005.json` contains West Chatham school 0199; `infofinder__set009.json` is `26-27 SY WEST CHATHAM 7TH & 8TH GRADE`, source school code 00199. The source registry explicitly assigns grades 07–08 to set 009; validated zones preserve both source rows.
- Transform path: per-grade zone sets and `_school_runs` (lines 232–328); source rows combine for grades 7–8, but only the main row serves grade 6.
- Gold: school `625/0199`, tract `13051010502`, has separate 06–06 and 07–08 rows. Both receive 101 people from 23 positive-weight blocks, whole-tract denominator 3,174 and share 0.031821045998739764. Grade-6 zone population is 29,135 -> zone share 0.003466620902694354; grade-7/8 zone population is 37,925 -> 0.0026631509558338825.
- Result: MATCH for current grade/person/run accounting; distinct grade-run denominators are preserved.

### Check 4: Intentional gap disposition

- Bronze: `dec_pl_2020_blocks_135.json`, block `131350501101002`, has 16 people (four 18+); BAF assigns it to Gwinnett. Interior point (-83.9977441, 34.1383668).
- Transform path: Gwinnett middle grade 6 has no zone weight for this block; `_grade_weights` gap branch returns zero rather than inventing a school. Of 6,536 district blocks: 539 straddling, 5,803 interior, 59 edge, 135 gap.
- Gold: tract `13135050110` middle rows allocate 4,225 people to district 667/school 0209 and 1,130 to district 764/school 0104; total 5,355 of 5,398. The gap is not renormalized away. The 16-person block above is excluded from allocations as documented.
- Result: MATCH — explicit negative/disposition trace, not unexplained row loss.

### Check 5: Zero-denominator water tract

- Bronze: 2020 Census block population and TIGER ALAND20 aggregate to zero population and zero land for tract `13039990000`.
- Transform path: `tract_totals`, conditional share expressions at lines 388–396.
- Gold: `620/0295`, high 09–12, has 0 allocated people and 0 denominator; tract-population and tract-area shares are NULL, zone-population share is 0.0.
- Result: MATCH — actual NULLs obey documented semantics, but the contract does not enforce all of those conditions (Fix 2).

### Check 6: Overlapping polygons for the same school

- Bronze: Savannah `infofinder__set005.json` names West Chatham 0199 and school 5062; `infofinder__set009.json` adds a grade-7/8 polygon for the same West Chatham school under code 00199. Their current validated West Chatham polygons overlap by 989,194.72 m². Census block `130510108103026` has P1_001N=0 and TIGER ALAND20=15,753 m².
- Transform path: all source zone rows enter `_grade_weights` separately (line 286), then `_school_runs` sums same-school allocations (line 241). This counts shared same-school area twice in the normalization denominator.
- Gold: for tract `13051010810`, grade run 07–08, West Chatham `625/0199` has land share 0.3903008039448782; school `625/5062` has 0.6096991960551217. Dissolving same-school polygons within the grade before weighting, while leaving the current CRS and every other rule unchanged, yields 0.390295703955135 and 0.609704296044865. The affected block's weights shift from 0.6183197710311443 / 0.3816802289688558 to 0.6117863885889043 / 0.38821361141109556: 102.9203736 m² transferred. No population allocation changes. Of the two repeated school/level pairs in the source, only 0199 overlaps; 0520's pieces do not.
- Result: MISMATCH — small but demonstrated land-allocation error, independent of the projection defect.

## Needs Follow-up

- **Dependency source confidence:** zones validation passes its hard checks but records 311 feeder-pattern warnings, 20 population/enrollment warnings, 17 second-copy discrepancies and one historical SABS discrepancy. In particular, second-copy warnings include `633/1067` elementary at 66.7% population agreement and `675/0291` elementary at 94.6%, explicitly “needs a cause”; `631/0115` high has 39.4% SABS population agreement and needs a known rezoning. These belong to the upstream zones review/registry, not an invented correction to crosswalk counts. This report verifies derivation from the current pinned zones, not their independent real-world accuracy.
- **Manifest completeness:** record actual zones/block input files, row counts/schema/hash and categorical dispositions in `main()`. Current `files_processed`/`categorical_mappings` are empty and no block-layer hash is pinned. This limits future freshness auditability, despite successful current bronze/reference/gold reconciliation. No current skipped file or wrong category was demonstrated, so it is not inflated into a confirmed value-loss fix.

## Required Fixes

### Fix 1: Measure block shares in an equal-area projection

- **Severity**: MEDIUM
- **Issue**: Area-based population allocation measures stored longitude/latitude polygons with `shapely.area`, using square degrees instead of physical area. This alters split-block weights, largest-remainder population allocations and derived shares.
- **Evidence**: Check 2 traces raw Census block `130510108113007` (305 people), source zone codes, current gold and EPSG:5070 areas. Replacing only area measurements with `area_m2`, entirely in memory, keeps all 15,407 output keys and tract denominators but changes 27 population rows, 9,542 area-share values above 1e-12, and 216 zone-population shares. The robust three-school example shifts allocation from 201/99/5 to 202/98/5. Whole-rebuild maximum differences also include tiny edge slivers that disappear under projection; those should be inspected when implementing the correction rather than treated as independent population errors.
- **Location**: `src/etl/education/school_zones/school_attendance_zone_tracts/transform.py:159` and line 170, `_coverage_matrices`.
- **Suggested fix**: Measure block and intersection areas using the repository's EPSG:5070 area helper, or perform area overlay in EPSG:5070. Keep point tests in a consistent CRS, preserve the documented allocation rules, and inspect threshold/edge-sliver behavior. Rebuild crosswalk/manifest/contract/validation and verify the specific block and tract allocations above. Do not edit gold directly.

### Fix 2: Enforce share formulas and zero-denominator NULL rules

- **Severity**: MEDIUM
- **Issue**: Authored quality SQL checks enforce some sums but do not enforce row-level population-share identities or documented NULL conditions. Missing shares can pass because comparisons against SQL NULL do not count as violations.
- **Evidence**: Raw populations and current gold include 43 zero-denominator rows and 15,364 positive-denominator rows; Checks 1 and 5 prove the intended formulas/NULL behavior. In a read-only, in-memory counterexample replacing both population-share columns on all current rows with NULL, all 13 emitted quality SQL checks still pass. This is a demonstrated missing invariant, not a claim that current gold has those corruptions. The audit skill explicitly requires missing obvious §15b invariants to be fixed.
- **Location**: `src/etl/education/school_zones/school_attendance_zone_tracts/transform.py:406`, `QUALITY_CHECKS`; corresponding formulas at lines 388–396.
- **Suggested fix**: Add NULL-aware checks requiring count components and `pct_of_tract_population = num_population / num_tract_population` when the denominator is positive, NULL exactly when it is zero; likewise check `pct_of_zone_population` against the per-year/district/school/level/grade-run sum with its zero-denominator condition. Use floating-point tolerance and window/conditional aggregation, retain existing partition/over-assignment checks, and demonstrate that the all-NULL counterexample fails. Add other source-dependent NULL checks at build time where their denominator is not retained in gold.

### Fix 3: Union same-school polygons before normalizing grade weights

- **Severity**: LOW
- **Issue**: The same school's overlapping source polygons are treated as separate competing zones for a grade. Summing their allocations afterward does not undo the duplicated overlap in the normalization denominator, biasing land shares against neighboring schools.
- **Evidence**: Check 6 connects Savannah's two West Chatham source records to current overlapping gold geometry and Census block `130510108103026` (zero people; 15,753 m² land). With the CRS and other rules unchanged, unioning only same-school polygons transfers 102.9203736 m² from school 0199 to 5062. Current tract `13051010810` grade-7/8 shares 0.3903008039448782 / 0.6096991960551217 become 0.390295703955135 / 0.609704296044865. Population is unchanged; the limited observed impact is why severity is LOW.
- **Location**: `src/etl/education/school_zones/school_attendance_zone_tracts/transform.py:286` (per-source-row weights), and line 241 (`_school_runs` combines weights after allocation).
- **Suggested fix**: For each district/level/grade source set, union all polygons belonging to the same school before calculating candidate shares, straddling status, weights and whole-person allocations. Then construct contiguous school grade runs from those school-level allocations. Verify both phase-in bands remain and that same-school overlap is counted once; retain grade 6's different source coverage.

## Notes

- The normal generic validator was rerun with `write_report=False`; the existing `_validation.json` was not rewritten. Neither transform `main()` nor any export/contract writer was invoked.
- Full numerical reproduction establishes current artifacts match current code, not that the allocation formula is correct; equal-area recomputation independently identifies Fix 1.
- The review covers all Census block populations/assignments/land attributes, all gold rows, all natural keys and contract SQL, plus targeted independent allocation and source-zone traces. It does not re-audit every district's source geometry or digitization.
- Independent largest-flag recomputation checked all 32,303 tract/level/grade ranking groups: zero mismatches. Recomputed every manifest metric statistic: zero discrepancies.
- Report written early and updated incrementally; completed within the requested approximate 20-minute budget.
