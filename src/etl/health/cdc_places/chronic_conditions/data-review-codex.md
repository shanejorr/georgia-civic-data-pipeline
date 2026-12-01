# Data Review: chronic_conditions

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 37,223 in-scope bronze observations and their 111,669 numeric values reconcile to 35,315 gold rows; the county prevalence pivot accounts for the entire row reduction. No transformation accuracy defect was found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, limited to CDC PLACES category `HLTHOUT` in the shared 2025 release.
- Artifact freshness: FRESH — all four source-file SHA-256 checksums match the bronze profile; current transform and shared helper predate the manifest; the emitted contract and passing validation follow it.
- Method: Independent Polars lazy CSV scans, all-string IDs, projected columns, and `categoryid == 'HLTHOUT'` pushed into the scan. The principal reconciliation plan reports `PROJECT 10/24 COLUMNS` for tracts and `PROJECT 10/22 COLUMNS` for counties, with the category selection on each CSV scan. Whole-source row ledgers use only year/category/value-type columns. No full tract CSV was materialized.
- Verification includes exhaustive key/value reconciliation, every measure mapping, all four gold files, dimension cardinalities and unmatched keys, duplicate checks, and independent execution of all 17 contract SQL checks against an in-memory DuckDB view.
- Independence: No previous review report was read. Only this report was written; the transform and validator were not rerun with output-writing enabled.

## Files Reviewed

- Transform: `src/etl/health/cdc_places/chronic_conditions/transform.py`
- Shared transform implementation: `src/etl/health/cdc_places/_places.py`
- Contract: `contracts/health/chronic_conditions.odcs.yaml`
- Bronze directory: `data/bronze/health/cdc_places/places/`, resolved from this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze data: `places_tract_2025_release_cwsq-ngmh.csv` (31,323,362 bytes, 111,359 rows) and `places_county_2025_release_swc5-untb.csv` (3,464,832 bytes, 12,720 rows).
- Bronze documentation: `places_tract_2025_release_metadata_cwsq-ngmh.json`, `places_county_2025_release_metadata_swc5-untb.json`, and `bronze-data-structure.md`. The JSON files describe the datasets and are not observation inputs.
- Gold: `data/gold/health/chronic_conditions/year=2022/{counties,tracts}.parquet` and `year=2023/{counties,tracts}.parquet`.
- Manifest: `data/gold/health/chronic_conditions/_transform_manifest.json`
- Validation report: `data/gold/health/chronic_conditions/_validation.json`
- Dimensions: `data/gold/_dimensions/{counties,tracts}.parquet` and their contracts in `contracts/_dimensions/`.
- Supporting context: `CLAUDE.md` / `AGENTS.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, `docs/health-data-sources.md` B1, the cleaning standards/checklist and bronze/transform/review/fix/full-pipeline workflow skills. Relevant reader, transformer, metadata, contract-emitter, and generic-validator implementations were inspected.

## Contract Verification

- Schema/parquet column match: PASS — all four files exactly match the ten contract properties in order: `year`, `county_fips`, `tract_geoid`, `measure`, `pct_adults`, `pct_adults_ci_lower`, `pct_adults_ci_upper`, `pct_adults_age_adjusted`, `pct_adults_age_adjusted_ci_lower`, `pct_adults_age_adjusted_ci_upper`.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, one categorical, and six metrics. Natural grain is `(year, county_fips, tract_geoid, measure)`. Exactly one geography FK is populated per row. `year` is Int32, IDs and measure are String, all six metrics are Float64. Required year/measure are never NULL; structural geography and adjusted-value NULLs match their descriptions.
- Metric units and derived quality checks: PASS — all six metrics declare `proportion` with [0,1] range SQL. Exactly one headline metric, `pct_adults`. No fabricated counts or metric components: the published estimates are modeled, not cases divided by the source's population columns.
- Categorical enums: PASS — the 12 authored enum values equal the manifest mapping outputs and actual gold distinct values. `measure` has no total and is a key-metric grain contributor. Contract value coverage is correct: 2,942 rows for `all_teeth_lost` in 2022, 2,943 for each other measure in 2023.
- Detail levels and layout metadata: PASS — `counties` and `tracts`, default `counties`, year partitioning, `health/chronic_conditions/year={year}/{detail}.parquet`, and local/S3 server paths match the current files. No state or empty output file exists.
- Foreign-key descriptors: PASS — county and tract descriptors target global `counties.county_fips` and `tracts.tract_geoid`; both dimension contracts declare those natural primary keys.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed schema hash equals `0ca1c7a7f7c03917998c40e24bb54474ddec90d8e2ee2aa5c00c3e1dbb6d9b14`. Authored column names, order, types, metric units, enum, and year pins agree with the contract and actual output.
- Served semantics: PASS — contract prose identifies modeled estimates, the 2025 release, BRFSS 2022 versus 2023, county-only age adjustment, measure-specific adult populations, incomplete tract coverage, and the missing teeth-loss estimate. It cautions against summing measures, pooling places, evaluating local interventions, or interpreting the two year partitions as a trend. The source metadata confirms different population inputs for county and tract models; the contract preserves that distinction.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-28T08:19:26.634799+00:00`; validation `2026-10-28T08:20:24.672945+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all 22 recorded checks pass, zero failures and zero warnings, including schema, grain uniqueness, 17 quality queries, FK integrity, geography nulling, and canonical vocabulary. All 17 SQL queries were also executed independently against the current four parquet files: `non_empty` returns 35,315; all 16 violation queries return 0.
- Validator warnings explained: N/A — none. The adjusted trio's approximately 94.6% NULL rate in each year is structural: tract rows have no adjusted estimates. Each county adjusted cell is present.
- §15b quality-check coverage (cross-column invariants authored): PASS — both estimates must fall within their own intervals; crude trio present everywhere; adjusted trio present on counties and absent on tracts; exactly one geography key; pinned BRFSS year per measure; complete county and tract grids with named exceptions; health year floor. No sum-to-one or component-total invariant applies to these overlapping modeled measures.

## Manifest Verification

- Files processed coverage: PASS — both current CSVs are recorded, with exact header order and row counts. Two metadata JSON files are documentation, deliberately outside the named release input paths; the bronze inventory contains no unaccounted data file.
- Categorical and recode coverage: PASS — all 12 observed `measureid` values are explicitly mapped, all labels/short labels/year pins match actual `HLTHOUT` source rows in both files, and `unmapped_count` is 0. No fallback category is used.
- Row-count reconciliation: PASS — actual gold 35,315 equals `total_gold`; source 124,079 equals `total_bronze`; 86,856 other-category rows plus 1,908 pivoted county rows equals `total_filtered` 88,764. Per-year totals reconcile exactly below.
- Metric stats sanity: PASS — recomputed non-NULL counts, NULL counts, minima, maxima and means agree with all six metrics' per-year manifest statistics at their recorded precision. Crude metrics never NULL; the adjusted trio is NULL on precisely 33,407 tract rows. No out-of-range or nonnumeric in-scope source value exists, so no §4b mask is needed for this release.
- Read-loss accounting: PASS — no `read_loss` events; physical data-line counts independently equal parsed counts (111,359 tract; 12,720 county). The helper calls `record_read_loss`, which omits zero-loss events.

## Row and Join Accounting

- Bronze file/year disposition: PASS — one release/schema era, two BRFSS years, both data files fully accounted for.
- Filter accounting: PASS — all non-`HLTHOUT` rows belong to other PLACES families; 1,908 age-adjusted rows are reshaped into companion metrics rather than discarded. No in-scope observation is removed.
- Join accounting: PASS — explicit reference vocabularies have unique keys; every full-file code resolves. The county statistic join is exactly 1:1 with no unmatched pair. Geography lookups are many-to-one with no in-scope unmatched or multiplied rows.
- Deduplication accounting: PASS — zero duplicate source geography × measure × value-type keys, zero duplicate gold natural keys. The guarded dedup step at `transform.py:203-212` is a no-op: 35,315 before and after. Its explicit higher-crude-value tie-break is never exercised.
- Aggregation/unpivot accounting: PASS — no sums, averages, rollups or synthetic geography rows. The only collapse is the lossless county two-row-to-one-row pivot. The concrete Ben Hill trace below verifies all six retained values and the division-by-100 formula.

### File/year row ledger

`Other category` is removed by `_places.select_category` (`_places.py:869`); `Adjusted pivot` is folded into crude rows by `_places.to_gold` (`_places.py:888`).

| Source file/detail | BRFSS year | All bronze rows | Other category | HLTHOUT rows | Adjusted pivot | Gold rows |
|---|---:|---:|---:|---:|---:|---:|
| Tract CSV | 2022 | 13,919 | 11,136 | 2,783 | 0 | 2,783 |
| Tract CSV | 2023 | 97,440 | 66,816 | 30,624 | 0 | 30,624 |
| County CSV | 2022 | 1,590 | 1,272 | 318 | 159 | 159 |
| County CSV | 2023 | 11,130 | 7,632 | 3,498 | 1,749 | 1,749 |
| **Total** | | **124,079** | **86,856** | **37,223** | **1,908** | **35,315** |

Per-year manifest accounting: 2022 `15,509 = 2,942 gold + 12,408 other-category + 159 pivoted`; 2023 `108,570 = 32,373 gold + 74,448 other-category + 1,749 pivoted`. These equal the manifest's filtered totals 12,567 and 76,197.

### Join ledger

| Join / lookup | Input and right-side cardinality | Observed disposition |
|---|---|---|
| Measure pin diagnostic | All 111,359 tract and 12,720 county rows; 40 unique measure pins | All codes non-NULL and known; each resolves once; no multiplication or left loss |
| Value-type label diagnostic | Same source rows; 2 unique type labels | All resolve once; tract uses crude only, county uses both; unused adjusted label on tract input is expected |
| Category label diagnostic | Same source rows; 6 unique category labels | All resolve once; no multiplication or left loss |
| Tract geography diagnostic | 2,784 distinct in-scope places; 2,796 unique dimension keys | 2,784 after join; 0 unmatched left; 12 unused right keys, exactly the documented missing tracts; 0 GEOID/name/county-code/county-name disagreements |
| County geography diagnostic | 159 distinct in-scope places; 159 unique dimension keys | 159 after join; 0 unmatched on either side; 0 county-name disagreements |
| County crude-to-adjusted | 1,908 crude keys; 1,908 unique adjusted keys | 1,908 pairs; 0 unmatched on either side; join validated 1:1 |
| All crude rows left-joined to adjusted | 35,315 crude keys; 1,908 adjusted county keys | 35,315 output rows; 33,407 unmatched tract keys are intentional structural NULLs |

The first three joins and the geography lookups validate inputs; they do not supply new fact metrics. Their code paths are `_check_measure_pins` (`_places.py:722`) and `_check_geography` (`_places.py:787`). Coverage cross joins in `check_coverage` construct expected grids only, not output observations.

### Exhaustive categorical reconciliation

Actual bronze full/short labels were checked against every mapping's meaning, rather than accepting an enum merely because it appeared in gold. All county source counts below include both statistic types.

| Bronze measureid | Gold measure | Year | Tract source/gold rows | County source -> gold rows |
|---|---|---:|---:|---:|
| ARTHRITIS | arthritis | 2023 | 2,784 | 318 -> 159 |
| BPHIGH | high_blood_pressure | 2023 | 2,784 | 318 -> 159 |
| CANCER | cancer_non_skin_or_melanoma | 2023 | 2,784 | 318 -> 159 |
| CASTHMA | current_asthma | 2023 | 2,784 | 318 -> 159 |
| CHD | coronary_heart_disease | 2023 | 2,784 | 318 -> 159 |
| COPD | copd | 2023 | 2,784 | 318 -> 159 |
| DEPRESSION | depression | 2023 | 2,784 | 318 -> 159 |
| DIABETES | diagnosed_diabetes | 2023 | 2,784 | 318 -> 159 |
| HIGHCHOL | high_cholesterol | 2023 | 2,784 | 318 -> 159 |
| OBESITY | obesity | 2023 | 2,784 | 318 -> 159 |
| STROKE | stroke | 2023 | 2,784 | 318 -> 159 |
| TEETHLOST | all_teeth_lost | 2022 | 2,783 | 318 -> 159 |

Notable semantics match: CANCER is the source's “Cancer (non-skin) or melanoma among adults”; HIGHCHOL covers adults ever screened; TEETHLOST covers adults aged 65 and older. No demographic recode or synthesized `all` measure is introduced.

## Reconciliation Checks

- Artifact freshness: PASS — transform mtime `08:12:33.829854Z` and helper mtime `08:19:18.781156Z` precede manifest generation; source hashes match; gold layout/counts match the manifest; validation is later and passing.
- Contract freshness: PASS — contract mtime `08:19:26.718157Z` follows manifest generation, as expected from `main()`'s export/manifest/contract/validation sequence. Current authored schema and recalculated hash match. No legacy metadata dependency.
- Year coverage: PASS — 2022 contains only `all_teeth_lost` (2,942 rows); 2023 contains the other 11 measures (32,373). BRFSS source years are preserved; filename release year 2025 is not substituted.
- Row preservation: PASS — reversing gold into its source statistic types yields 37,223 rows. A full key comparison on `(year, level, locationid, measureid, datavaluetypeid)` finds 0 missing source keys and 0 gold-only keys. A validated 1:1 join compares all three numeric columns on every source row: 111,669 cells, 0 mismatches at tolerance 1e-12; maximum binary floating-point difference is 1.11e-16.
- Column coverage: PASS — every bronze fact key/categorical/metric is retained directly or represented by the lossless statistic pivot. Every gold column has source lineage below. Source populations remain contextual attributes, not fabricated modeled case counts.
- Recode accuracy: PASS — explicit bijective measure map, no fallback, observed raw IDs equal manifest input IDs, actual gold values equal both manifest output values and contract enum.
- Asian-family demographic recodes (§5b): N/A — source has no race breakdown or demographic fields.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic rows or synthesized rollups.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization/collisions.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — actual parquet order exactly matches the ten-property contract and standard columns excluding `detail_level`.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no redundant topic/detail field, names, centroids, source labels, population attributes or crosswalk IDs. `tract_geoid` is the required tract FK, not a redundant crosswalk field.
- Canonical column vocabulary (§16): PASS — share metrics use `pct_`; IDs and year follow health conventions. Education-specific names are N/A.
- Shared categorical utilities applied (§10a): N/A — no `grade_level`, academic `subject`, or demographic column. PLACES measure vocabulary is shared by its category topics in `_places.py`.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one geography/measure observation per row; crude and age-adjusted metrics and bounds are same-estimate statistics, consistent with the documented schema decision. Neither source statistic is lost.
- FK keys present in dimension tables (§13): PASS — all 159 county and 2,784 tract keys resolve; dimension natural keys are unique. School/district/demographic checks are N/A.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — geography roles resolve to the correct dimensions; `measure` remains filterable with correct year coverage and non-additivity; county-only adjusted values have explicit `null_meaning`; `year_meaning` identifies the release and survey years.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — snake_case fields; string keys; correct numeric types/scale; no suppressed source values; shared geography nulling; guarded dedup; final-frame manifest statistics; required pre-export validation/null-spike checks; generic contract-driven validation. All six metric columns belong to the modeled prevalence family as estimate/bound/statistic variants.

### Field lineage and exclusions

The entry path is `transform.py:197-218`: guarded release read -> category selection -> statistic pivot -> harmonization -> collision guard -> dedup -> shared geography nulling. `_places.to_gold` performs the following expressions.

| Gold field(s) | Bronze origin | Transformation / verification |
|---|---|---|
| year | year | Int32 cast; exhaustive equality with source; BRFSS 2022/2023 pins checked |
| county_fips | County CSV locationid | String retained on county rows; NULL on tract rows |
| tract_geoid | Tract CSV locationid | String retained on tract rows; NULL on county rows |
| measure | measureid | Explicit 12-entry mapping above; strict replacement, no default |
| pct_adults, pct_adults_ci_lower, pct_adults_ci_upper | data_value, low_confidence_limit, high_confidence_limit on CrdPrv rows | Float64, each divided by 100 and rounded to 3 decimals; all 105,945 cells checked |
| pct_adults_age_adjusted, pct_adults_age_adjusted_ci_lower, pct_adults_age_adjusted_ci_upper | Same three source columns on AgeAdjPrv county rows | Matched on level/geography/year/measure, divided by 100 and rounded to 3 decimals; all 5,724 cells checked; NULL on all tract rows |

`data_value_type`/`datavaluetypeid`, classified as fact categoricals in the bronze guide, survive through the two named metric blocks: crude and age-adjusted. This is a documented same-event representation choice, not an unexplained categorical loss. The guide's illustrative `pct_adults_ci_low/high` names become the consistently authored `pct_adults_ci_lower/upper` names without changing their meaning.

Other bronze fields have explicit dispositions: state and datasource/unit constants are guarded; category IDs/labels route siblings; full/short measure labels ground contract descriptions; location/county names and tract county codes validate dimensions; footnotes are all NULL (zero suppressed records); totalpopulation/totalpop18plus and centroid are contextual information deliberately omitted from facts. No gold metric is computed from an invented population or default fill.

### Metric ranges and structural NULLs

| Metric | 2022 min–max | 2023 min–max | NULL count 2022 / 2023 |
|---|---|---|---|
| pct_adults | 0.025–0.670 | 0.005–0.728 | 0 / 0 |
| pct_adults_ci_lower | 0.020–0.619 | 0.004–0.697 | 0 / 0 |
| pct_adults_ci_upper | 0.031–0.718 | 0.006–0.757 | 0 / 0 |
| pct_adults_age_adjusted | 0.043–0.372 | 0.022–0.467 | 2,783 / 30,624 |
| pct_adults_age_adjusted_ci_lower | 0.034–0.320 | 0.019–0.418 | 2,783 / 30,624 |
| pct_adults_age_adjusted_ci_upper | 0.054–0.427 | 0.025–0.553 | 2,783 / 30,624 |

## Spot Checks

### Check 1: 2022 tract teeth-loss estimate

- Bronze: `data/bronze/health/cdc_places/places/places_tract_2025_release_cwsq-ngmh.csv`, `year=2022`, `locationid=13223120108`, `measureid=TEETHLOST`, `CrdPrv`: 12.6%, CI 10.2–15.2%; full label names adults aged >=65 years.
- Transform path: `transform.py:199-201` -> `_places.to_gold` at `_places.py:888`; source year retained, measure mapped, crude trio divided by 100, tract geography selected.
- Gold: `data/gold/health/chronic_conditions/year=2022/tracts.parquet`, `tract_geoid=13223120108`, `measure=all_teeth_lost`: `pct_adults=0.126`, bounds `0.102, 0.152`; county FK and adjusted trio NULL. Preserved observation.
- Result: MATCH.

### Check 2: County two-row pivot and formula recomputation

- Bronze: `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`, Ben Hill `locationid=13017`, `year=2023`, `measureid=CHD`: crude 9.0%, CI 7.9–10.1%; adjusted 7.2%, CI 6.4–8.0%.
- Transform path: `transform.py:201` -> `_places.to_gold` at `_places.py:888`; keys include level, geography, year and measure. One adjusted row attaches to exactly one crude row.
- Gold: `data/gold/health/chronic_conditions/year=2023/counties.parquet`, `county_fips=13017`, `measure=coronary_heart_disease`: crude trio `(0.090, 0.079, 0.101)`; adjusted trio `(0.072, 0.064, 0.080)`.
- Recomputation: `(9.0, 7.9, 10.1, 7.2, 6.4, 8.0) / 100`, rounded to 3 decimals, equals all six gold cells. Two source rows reshape into one; no averaging, summation, or observation loss.
- Result: MATCH.

### Check 3: A second county adjusted estimate

- Bronze: same county CSV, Terrell `locationid=13273`, `year=2023`, `measureid=COPD`: crude 11.6%, CI 10.1–13.3%; adjusted 9.4%, CI 8.2–10.7%.
- Transform path: `transform.py:201` -> `_places.to_gold`; strict COPD mapping, statistic pairing, and /100 scaling.
- Gold: `data/gold/health/chronic_conditions/year=2023/counties.parquet`, `county_fips=13273`, `measure=copd`: crude `(0.116, 0.101, 0.133)`, adjusted `(0.094, 0.082, 0.107)`; tract FK NULL. Both source statistics preserved.
- Result: MATCH.

### Check 4: Rounded confidence-bound equality is retained

- Bronze: tract CSV, `locationid=13053020206`, `year=2023`, `measureid=STROKE`, crude 0.6%, CI 0.5–0.6%.
- Transform path: `transform.py:201` and `:276`; `_places.to_gold` scales the values; authored interval checks correctly allow equality.
- Gold: `data/gold/health/chronic_conditions/year=2023/tracts.parquet`, same GEOID, `measure=stroke`: `0.006`, lower `0.005`, upper `0.006`. Preserved rather than discarded for touching its confidence bound.
- Result: MATCH. The other two source tract stroke equalities (`13121001702`: 0.8%, 0.8–0.9%; `13179010102`: 0.6%, 0.6–0.7%) also survive exactly after scaling.

### Check 5: Negative disposition trace for another PLACES family

- Bronze: tract CSV, `locationid=13001950100`, `year=2023`, `categoryid=PREVENT`, `measureid=CHOLSCREEN`, crude 83.8%; county CSV also has `locationid=13001`, CHOLSCREEN crude 83.9%.
- Transform path: `transform.py:200` -> `_places.select_category` at `_places.py:869`, keeps only `HLTHOUT` and records other categories as `other_places_category`.
- Gold: no cholesterol-screening measure in any chronic_conditions file or enum. These observations belong to the prevention sibling, not the high-cholesterol outcome in this topic.
- Result: MATCH — intentionally filtered, with 86,856 other-category rows fully accounted for.

### Check 6: Missing estimate remains missing

- Bronze: no `TEETHLOST` row for tract `13053020206`; the tract does have the other 11 health-outcome rows. Twelve dimension tracts have no source estimates for any selected measure.
- Transform path: `transform.py:301` -> `_places.check_coverage` at `_places.py:947` checks the expected grid minus exactly these source gaps; no zero-fill or synthesized row.
- Gold: no `(13053020206, all_teeth_lost)` row, and exactly the same 12 whole-tract omissions as source. All other tracts have 12 measures; this tract has 11.
- Result: MATCH — absence is preserved and documented, rather than converted to zero.

## Notes

- This audit establishes fidelity to the current local 2025-release bronze snapshot; it does not independently validate CDC's statistical model or assert that a missing estimate means no disease.
- Audit began at approximately 08:20:56 UTC. The report was written within the requested first 12 minutes.
- The topic is unapproved. This review does not change approval, gold data, contracts, or any serving surface.
