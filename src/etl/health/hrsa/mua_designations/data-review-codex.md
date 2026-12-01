# Data Review: mua_designations

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: No confirmed bronze-to-gold accuracy defect. All 4,293 county-year rows independently match source-derived status, designation counts and the declared score-date rule; sampled Census population calculations match gold. Historical-score policy needs reconciliation with domain guidance (see Needs Follow-up).

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH within the inspected scope — validation follows the manifest and current code; inspected checksums match profiling. All input modification times precede the manifest. Unsampled block-file contents were not rehashed.
- Requested resource limit: projected lazy CSV/Parquet scans, Georgia predicates pushed into scans, and only three county block-population JSON files inspected. Neither the complete 161-file block-data inventory nor the statewide block geometry layer was reread.
- Independence: no prior Claude, Kimi or Codex review was read. Only this report was written; no transform, contract, bronze, gold or validation artifact was changed.

## Files Reviewed

- Transform: `src/etl/health/hrsa/mua_designations/transform.py`.
- Shared calculations: `src/etl/health/hrsa/_shortage.py` (history, tract vintage, block weights, subdivision assignment, union and coverage tiers).
- Contract: `contracts/health/mua_designations.odcs.yaml`.
- Primary bronze: `data/bronze/health/hrsa/mua_designations/MUA_DET.csv` (20,152 national component rows; 439 Georgia rows), `MUA_DATAMART_METADATA.XLSX` (dictionary definitions), and its bronze structure report.
- Shared bronze: `data/bronze/census/reference/relationship_2010_2020/tab20_tract20_tract10_st13.txt`; `TAB2010_TAB2020_ST13.zip` (projected member scan filtered to three Georgia counties); `data/bronze/census/reference/county_subdivisions/dec_pl_2020_county_subdivisions.json`; subdivision ZIP checksum and assignment code.
- Block samples: `data/bronze/census/reference/blocks/dec_pl_2020_blocks_051.json`, `dec_pl_2020_blocks_143.json`, `dec_pl_2020_blocks_215.json` (Chatham, Haralson and Muscogee). The other block files received inventory/mtime inspection only.
- Gold files: all 27 `data/gold/health/mua_designations/year=2000/` through `year=2026/counties.parquet` files, 159 rows each; projected county and tract dimensions.
- Manifest: `data/gold/health/mua_designations/_transform_manifest.json`.
- Validation report: `data/gold/health/mua_designations/_validation.json`.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md` C1, root and ETL/domain agent instructions, the four bronze structure reports, and the cleaning, profiling, transform, review, fix and pipeline skill instructions. Relevant contract-emitter/reader and validation utilities were inspected.

## Contract Verification

- Schema/parquet column match: PASS — all 27 Parquet schemas match contract-derived types and column order, not just the latest partition.
- Column roles and grain: PASS — `year`, `county_fips`, nullable `tract_geoid`; `coverage_status` is explicitly excluded from the grain. Actual `(year, county_fips, tract_geoid)` duplicate groups: 0.
- Metric units and derived quality checks: PASS — four population/designation counts are Int64; share is Float64 `proportion`; IMU is Float64 `score` bounded 0–100, with a stronger authored qualifying-score check `(0,62]`. Year is Int32 and identifiers are strings. The headline share has exactly one key-metric flag and a correct `pooled_rates` declaration. Omission of statistical `metric_component` tags follows the shortage-area domain precedent because residents are designated in geographic clusters.
- Categorical enums: PASS — actual coverage values exactly equal `whole_county`, `whole_county_population_group`, `part_of_county`, `none`. All four source designation-type and three component-type mappings have correct semantics and zero unmapped values. Source status/population-type code-description pairs also match exhaustively.
- Detail levels and layout metadata: PASS — counties only, 2000–2026, one `counties.parquet` per year; no extra Parquet files or empty partitions. `path_template`, local/S3 server paths and partition declaration agree.
- Foreign-key descriptors: PASS — county FK targets global counties; tract FK targets global tracts and is NULL on every row. All 159 county keys resolve independently.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the emitter's schema hash reproduces `4592c43a9dcc5a9a50fcabed368e33ff602a0e42d7f76b4bd28ab174c0130afe`. Contract ID `health.mua_designations`, domain `health`, subtopic `hrsa`, key metric and year range agree with the transform.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-28T14:48:23.396277+00:00`, after manifest `2026-10-28T14:47:30.722661+00:00`; `passed: true`. Current topic code and shared helper predate the run. Gold files were written at 14:47:30 UTC and the contract followed them.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 19 pass, 0 fail, 1 warning category. Independently reran all 19 contract SQL assertions in an in-memory DuckDB connection: every assertion passed without writing validator output.
- Validator warnings explained: PASS — seven early-year IMU null-rate spikes (2000–2006) reflect the explicit last-update mask. Independent source-date recomputation matches every score and NULL. In 2000, 66 scores are NULL: 16 counties have no designation and 50 designated counties lack an eligible score; in 2026, 11 are NULL: 9 without designations and 2 with governor's exceptions only.
- §15b quality-check coverage (cross-column invariants authored): PASS — covered/population formula, non-NULL share/counts, whole-county identity, status/count consistency, positive-share geographic support, covered population bounds, fixed county populations/state sum, complete year-county grid, qualifying score/status relationship and NULL tract key are authored. Source joins additionally have runtime coverage/cardinality guards.

## Manifest Verification

- Files processed coverage: PASS — seven logical records account for the HRSA CSV, tract relationship file, 159 county JSON files represented by their filename pattern, block relationship member, subdivision polygons/populations and block interior points. The workbook is documentation; `BlockAssign_ST13_GA.zip` contains school-district assignments and is intentionally unused by this topic. Shared-bronze directories match `topic-status.yaml`.
- Categorical and recode coverage: PASS — both recorded mappings have `unmapped_count: 0`; actual source distincts match. Coverage status is derived from designation/component flags rather than directly recoded; all 4,293 derived values were independently verified.
- Row-count reconciliation: PASS — actual gold count is exactly manifest `total_gold: 4293`, 159 for each year. The snapshot's 20,152 source rows and 19,713 explicit geographic exclusions reconcile to 439 Georgia components. Generic `total_filtered: 15859` is the net national-source-minus-final-gold difference, not a source-disposition count; explicit filter reasons and `row_derivation` explain the snapshot-to-history reshaping.
- Metric stats sanity: PASS — independently recomputed all six metrics' non-NULL counts, NULL counts/shares, minima, maxima and means for every year; zero mismatches with manifest statistics. No unacknowledged read-loss event is recorded; independently counted CSV rows match the manifest.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one snapshot era, built 2026-10-23. 20,152 national rows -> 439 Georgia components -> 190 unique designations. Three designations (00720, 00721, 00730; 20 components) ended before the first year-end date and contribute no county-year observation; 187 designations can contribute to the reconstructed history. The full output grid is 27 × 159 = 4,293 rows, including explicit zero-coverage rows.
- Filter accounting: PASS — 19,712 other out-of-state components plus one Georgia designation's Alabama component are excluded. No non-Georgia-primary designation has a Georgia component. Only geographic MUAs contribute to the share; MUPs remain represented in counts/status/eligible tier scores. A documented 14-person 2010-tract overlap now in Lee County is excluded from the Dougherty component by the block-county rule (manifest evidence; not independently spatially rebuilt).
- Join accounting: PASS within the stated reference sample — source designation fields are constant within each ID; source `(ID, area code)` duplicates: 0. Designation-to-year expansion is intentional. Year/as-of and ID/attributes lookups have unique right keys; designation-to-county expansion deliberately retains the one two-county MUP. Independently reconstructing all final status/count/score values finds zero mismatches, ruling out losses or multiplication affecting those fields. In sampled Census relationships, block-population joins are many-to-one with 0 unmatched atoms and exact population conservation. Statewide spatial joins were inspected through code guards and manifest evidence rather than rerun.
- Deduplication accounting: PASS — designation counts use distinct IDs within county/year; component repetition never becomes multiple designations. The final deduplicator is a no-op: the grid is unique and actual duplicate grain groups are 0. Covered-population union deduplicates `(year, county, block, 2010 tract)` atoms before summing, preserving fractional pieces of split blocks.
- Aggregation/unpivot accounting: PASS — component-to-designation, history expansion, designation-to-county rollup and atom union are explicit. No demographic or metric unpivot is applicable. Independent formula-level checks below cover tract unions, a withdrawal boundary, a subdivision and whole-county coverage.

Independent row ledger (all years output 159 counties):

| Year | Active Georgia components | Active designations | Designation-county/component associations |
|---|---:|---:|---:|
| 2000 | 330 | 157 | 157 |
| 2001 | 333 | 158 | 158 |
| 2002 | 333 | 158 | 158 |
| 2003 | 333 | 158 | 158 |
| 2004 | 333 | 158 | 158 |
| 2005 | 332 | 157 | 157 |
| 2006 | 332 | 157 | 157 |
| 2007 | 341 | 166 | 166 |
| 2008 | 341 | 166 | 166 |
| 2009 | 341 | 166 | 166 |
| 2010 | 350 | 166 | 166 |
| 2011 | 350 | 166 | 166 |
| 2012 | 349 | 165 | 165 |
| 2013 | 378 | 168 | 169 |
| 2014 | 378 | 168 | 169 |
| 2015 | 379 | 169 | 170 |
| 2016 | 367 | 167 | 168 |
| 2017 | 372 | 168 | 169 |
| 2018 | 368 | 167 | 168 |
| 2019 | 369 | 168 | 169 |
| 2020 | 369 | 168 | 169 |
| 2021 | 369 | 168 | 169 |
| 2022 | 369 | 168 | 169 |
| 2023 | 369 | 168 | 169 |
| 2024 | 369 | 168 | 169 |
| 2025 | 369 | 168 | 169 |
| 2026 | 388 | 169 | 170 |

The extra association from 2013 is MUP 07910 in Fulton and Clayton, not a duplicated source component. Latest status counts are 119 whole county, 7 whole-county population group, 24 partial and 9 none. Population total is 10,711,908 every year. Latest covered population is 4,029,176; pooled share is `4,029,176 / 10,711,908 = 0.3761398996331933`.

## Reconciliation Checks

- Artifact freshness: PASS within sampled checksums — primary CSV/workbook, both relationship files, both subdivision files and all three sampled block JSONs match their documented SHA-256 values. Every bronze input's mtime predates the manifest; full block-content freshness was intentionally not rehashed.
- Contract freshness: PASS — schema, types, hash, partitions and authored declarations match; no `_metadata.json` dependency.
- Year coverage: PASS — every year 2000–2026; Dec 31 for historical years and Oct 23 for 2026, explicitly described by `year_meaning`. Every year's denominator uses 2020 residents, not that year's population.
- Row preservation: PASS — exact source-filter ledger and independent history/status/count reconciliation above; no unexplained final observation loss or duplication found.
- Column coverage: PASS — every gold column has lineage below. The decided county-rollup model supersedes the bronze document's provisional designation-grain fields. Rural/metro attributes, labels, repeated designation populations and mostly NULL IMU input components are deliberately excluded, with manifest explanations. Source designation population is never added across component rows.
- Recode accuracy: PASS — all observed type/component/status/population code-description pairs agree; strict maps do not hide an unknown/other fallback. Proposed withdrawal remains active. The five inferred withdrawal dates are pinned and disclosed, not represented as source-supplied dates.
- Asian-family demographic recodes (§5b): N/A — no demographics.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographics.
- Demographic collision aggregation before dedup (§5): N/A — no demographics.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — all ten columns follow the declared order in every file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no labels, internal designation IDs, block IDs or auxiliary Census crosswalk identifiers in facts; county and tract fields are the required geography FKs.
- Canonical column vocabulary (§16): PASS — `num_` counts, `pct_` share, descriptive `coverage_status` and minimum IMU score; education-specific vocabulary is inapplicable.
- Shared categorical utilities applied (§10a): N/A — no grades or subjects.
- Tidy long format (§9): PASS — years are rows, not columns; no demographic/component values hidden in column names.
- FK keys present in dimension tables (§13): PASS — 159/159 county FKs; all tract FKs NULL. Independent tract-dimension population sums match every county's denominator (159 matched counties, 0 differences).
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — status is a filterable row attribute, not a grain contributor. Multi-county designation counts declare county non-additivity; pooling uses covered residents/population within one year.
- Standards compliance (§1–§16 remainder): PASS for observed data values and structure — zeros are real, there are no source suppression markers in the used measures, score NULLs are explained, counts retain integer types, geography nulling uses domain rules, and validation runs last. Historical-score policy is separately flagged below.

| Gold field | Bronze or declared-constant lineage |
|---|---|
| `year` | 2000–2026 as-of grid; designation start and actual/inferred withdrawal dates select active IDs |
| `county_fips` | Component county FIPS; full county-dimension grid retains counties with no active designation |
| `tract_geoid` | Typed NULL, required county-grain domain convention |
| `coverage_status` | Active type/component flags, ordered whole geographic -> whole population group -> part -> none |
| `num_population_in_geographic_mua` | Whole county population or deduplicated covered 2020 population atoms, rounded once per county/year |
| `num_population` | 2020 block P1_001N totals, checked against tract-dimension totals |
| `pct_population_in_geographic_mua` | Covered residents divided by county residents, no percentage rescaling |
| `num_geographic_designations` | Distinct active MUA/MUA-GE IDs with a component in the county |
| `num_population_designations` | Distinct active MUP/MUP-GE IDs with a component in the county |
| `min_imu_score` | Minimum non-exception source IMU among the selected tier; NULL unless every scored member's last update is on/before as-of |

## Spot Checks

### Check 1: Whole-county coverage and repeated designations

- Bronze: `MUA_DET.csv`, 00651, Jefferson County 13163, SCTY/MUA, designated and updated 1978-11-01, IMU 37.50.
- Transform path: `county_flags` at `src/etl/health/hrsa/mua_designations/transform.py:1528`, `build_grid:1577`.
- Gold: 2000 and 2026 have `whole_county`, population/covered population 15,709, share 1, IMU 37.5. In 2026 two geographic IDs do not double the covered population.
- Result: MATCH — designation count and population union measure different aspects of the same active designation set.

### Check 2: Chatham historical withdrawal and exact tract aggregation

- Bronze: 00744 names tract 13051010200; 00746 names 13051004500 and is withdrawn with missing withdrawal date, updated 2005-01-11. Projected relationship rows joined to `dec_pl_2020_blocks_051.json` independently produce 4,242 and 3,899 residents, respectively.
- Transform path: `date_undated_withdrawals:1157`, `tract_vintages:1325`, `covered_atoms:1463`, shared atom union, `build_grid:1577`.
- Gold: Chatham 2000–2004 covered population `4,242 + 3,899 = 8,141`; 2005 onward `4,242`. Denominator 295,291; latest share `4,242 / 295,291 = 0.014365490312945536`. Withdrawal removes 3,899, not the entire county row. IMU changes from NULL to 46.9 under the tier/date rule.
- Result: MATCH — aggregation and withdrawal boundary reproduce the disclosed inferred-date method.

### Check 3: County subdivision, independently published population

- Bronze: 00726, Yorkville/Buchanan Service Area, geographic MUA, CSD 1314390450, IMU 59.10; published Census subdivision JSON gives Buchanan 7,731 residents. Haralson block sample sums to 29,919.
- Transform path: `covered_atoms:1463`, `_shortage.csd_component_atoms:898`, `build_grid:1577`.
- Gold: Haralson 2000 and 2026, covered 7,731, population 29,919, share `0.25839767371904143`, `part_of_county`, one area designation, score 59.1.
- Result: MATCH — published CCD population and sampled county denominator reproduce the share; statewide spatial assignment was not rerun.

### Check 4: Muscogee split-block weights and union

- Bronze: 00737's eight tract components and 00714's nineteen Georgia tract components, read as 2010 tracts. `dec_pl_2020_blocks_215.json` has 3,209 unique blocks totaling 206,922 residents. Projected block relationship recomputation gives 15,719.745057444597 residents for 00737 and 65,141.64814672072 for 00714.
- Transform path: `tract_vintages:1325`, shared `read_population_atoms:424` and `union_population:944`, `build_grid:1577`.
- Gold: their county atom union is 80,861.39320416532 before rounding, 80,861 served residents; share `80,861 / 206,922 = 0.3907801007142788`. Score 49.5 is the lower source IMU. This independently reproduces fractional block weighting and county-level rounding.
- Result: MATCH — correct 2010-vintage calculation under the documented ambiguous-vintage choice.

### Check 5: Negative disposition and governor's exception

- Bronze: 00714 has Alabama tract 01113030800, county 01113; Gwinnett 00642 is MUP-GE, not geographic MUA, with source IMU 0.
- Transform path: `filter_georgia:1021`, geographic-kind selection in `covered_atoms:1463`, score exclusion in `county_flags:1528`.
- Gold: no Alabama county row; Gwinnett 2026 has `part_of_county`, zero geographic designations and covered residents, one population designation and NULL IMU.
- Result: MATCH — the Alabama component is out of scope; MUP coverage and exception-score zero are not converted into geographic resident coverage or a numeric score.

### Check 6: Early County inferred withdrawal and replacement

- Bronze: 00630, whole-county MUA, withdrawn, missing end, update 2007-03-12. The active set then contains a whole-county MUP before a later geographic replacement.
- Transform path: `date_undated_withdrawals:1157`, `designation_history:1798`, tier selection and grid construction.
- Gold: 2006 whole county, covered 10,854/share 1; 2007–2011 whole-county population group, covered 0/share 0; 2012 whole county, share 1 and score 56.0.
- Result: MATCH — chronology matches the explicitly declared inferred end date; the original source end remains unknown.

## Needs Follow-up

- **Historical IMU score policy:** `src/etl/health/CLAUDE.md` under Shortage areas and `docs/health-data-sources.md` C1 say scores are current-only. This transform instead serves historical IMU values after the last update (`county_flags`, lines 1528–1574), including Jefferson's 37.5 in 2000. The source dictionary defines update as last review/update, supporting the method's rationale, but contains no historical score series. Recommend reconciling the domain decision explicitly before approval; if current-only remains binding, NULL scores before 2026 in the transform. This is a policy/interpretation discrepancy, not a proven wrong numeric value, so it is not counted as a required accuracy fix.

## Notes

- This is not topic approval. No serving or approval state was changed.
- Historical coverage uses today's component lists and fixed 2020 residents, not historically observed boundaries/populations. Five missing withdrawal dates are inferred from last update; all nationally dated withdrawal records inspected have matching update/end dates, but that does not independently prove the five missing dates. These assumptions are disclosed in contract limitations and manifest notes.
- Seven vintage-ambiguous designations are deliberately read as 2010; Muscogee 00737 is the material sampled case. This review verifies the chosen calculation, not independent historical boundary provenance.
- The three block samples comprise 10,764 unique blocks. Their relationship slice contains 15,867 raw intersections -> 10,870 `(2010 tract, 2020 block)` pieces, 0 unmatched population keys and zero population-conservation difference. Statewide 232,717-block/586-CCD spatial assignment and unsampled population contents rely on the fresh successful run's guards and manifest; they were not independently rebuilt, as requested.
- No confirmed must-fix transformation issue met the bronze/code/gold evidence threshold.
