# Data Review: food_access

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 41,314 gold observations matches bronze keys, counts and calculated proportions; no transformation accuracy defect was found.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including the shared USDA reader.
- Artifact freshness: FRESH — bronze checksums match profiling; transform and shared reader predate the manifest; the passing validation is newer than the manifest. Transform, reader, contract, manifest, validation and all three parquet hashes remained unchanged between audit fingerprint checks.
- The national data were reduced immediately to `State = Georgia`. Detailed reconciliation used the resulting 2,791 rows per member. Source lookups and the saved official reference guide supplied definitions; no previous review report was read.
- Checked every gold key and all three metrics, supported by six explicit source-to-output traces below. This is a single release, with no additional schema era to sample.

## Files Reviewed

- Transform: `src/etl/health/usda/food_access/transform.py`.
- Shared ingestion and joins: `src/etl/health/usda/_sram.py`.
- Contract: `contracts/health/food_access.odcs.yaml`.
- Bronze directory: `data/bronze/health/usda/food_access_sram/`, resolved from this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze archive: `2025-sram-fara-data.zip`; inspected the General Tract Characteristics, Straight Line Distance and Driving Distance CSVs, their three variable lookups, and `SRAM Read Me.txt`.
- Saved source documentation: `data/bronze/health/usda/food_access_sram/sram_reference_guide_2026-10-24.html`; provenance and `bronze-data-structure.md` in the same directory.
- Gold: `data/gold/health/food_access/year=2025/{tracts,counties,states}.parquet`.
- Manifest: `data/gold/health/food_access/_transform_manifest.json`.
- Validation report: `data/gold/health/food_access/_validation.json`.
- Dimensions: `data/gold/_dimensions/{tracts,counties}.parquet`.
- Supporting standards: `docs/codex-review-contract.md`, `docs/contract-creation.md`, repository and ETL `CLAUDE.md` instructions, health domain conventions, the data-cleaning standards and checklist, and workflow skills named by the Codex review skill. Relevant reader, row-accounting, deduplication and contract-hash utilities were inspected.

## Contract Verification

- Schema/parquet column match: PASS — all three files have exactly `year`, `county_fips`, `tract_geoid`, `distance_method`, `distance_threshold`, `num_population_low_access`, `num_population`, `pct_population_low_access`, in that order. The transform's authored columns also match.
- Column roles and grain: PASS — `year`, county/tract FKs, two categoricals, and three metrics have the expected roles. Natural grain is `(year, county_fips, tract_geoid, distance_method, distance_threshold)`. There are no duplicate tuples. Geography nullability permits the three detail levels.
- Metric units and derived quality checks: PASS — both counts are `Int64`, `unit: count`, and respectively the numerator and denominator of the sole key metric. The key metric is `Float64`, `unit: proportion`, bounded to [0,1]. Counts are nonnegative and never exceed population.
- Categorical enums: PASS — both methods and all seven thresholds match the authored maps, actual gold, contract enums and manifest-produced values. Neither axis declares a total. Both are declared `non_additive`, preventing their overlapping populations from being presented as additive totals.
- Detail levels and layout metadata: PASS — only 2025 exists; three nonempty files match `detail_levels`, county default, year partitioning, `path_template` and the local gold server. `year_meaning` distinguishes June 2025 stores from the 2020 Census population and July 2026 release.
- Foreign-key descriptors: PASS — `county_fips` targets the global counties dimension and `tract_geoid` the global tracts dimension. Tract rows retain only the tract FK, county rows only the county FK, and state rows neither.
- Schema hash/version consistency: PASS — independently recomputed the emitter's schema hash as `f9a57b0379da8bc97eaafd586d54d0314cad9251306e3db1c0fa57a60bb1a936`, identical to the contract; version is `1.0.0`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-28T12:58:10.603768+00:00` is later than manifest generation `2026-10-28T12:56:23.917003+00:00`; `passed: true`, 24 passing checks, zero failures and zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all passed in the existing report. Independently executed all 18 contract SQL checks in an in-memory DuckDB connection against actual gold: nonempty count 41,314, and zero violations for each remaining check. The validator was not rerun because it writes runtime artifacts.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover numerator/denominator arithmetic and zero-denominator NULLs; threshold nesting; tract urban/rural combinations; one population per place; tract-to-county and county-to-state reconciliation; complete method/threshold/geography grids; zero-population special-use tracts; state population; count completeness and bounds; and the single release year. An unconditional driving >= straight-line check would be incorrect for the documented source exception.

## Manifest Verification

- Files processed coverage: PASS — six entries cover all three data CSVs and three lookups. Each data CSV has 84,119 national rows, with widths 27, 135 and 135. Lookup row counts are 27, 135 and 135. Every recorded header exactly matches its current archive member. The archive's seventh member is explanatory read-me text; the saved guide and provenance are documentation, not omitted observations.
- Categorical and recode coverage: PASS — all 159 county name-to-FIPS mappings match the counties dimension and source geography checks. The two method-prefix mappings and seven threshold-column mappings preserve the source definitions, verified against the actual lookups. All three manifest categoricals have `unmapped_count: 0`.
- Row-count reconciliation: PASS — `total_gold: 41314` matches actual parquet. The explicit filter is 162,656 non-Georgia distance rows; the remaining 5,582 tract-method rows produce the explained expansion and rollups below. The manifest's `total_filtered: 126924` is the shared utility's net `168238 - 41314`, not a claim that only 126,924 rows were excluded. Its separate explicit filter count and `row_build` note provide the actual disposition.
- Metric stats sanity: PASS — manifest minimum, maximum and NULL counts match gold for all three metrics. Both counts have zero NULLs; low-access count ranges 0–8,157,044, population 0–10,711,908, and proportion 0–1 with exactly 98 NULLs. Stats are computed after deduplication. No read-loss event is recorded; member counts and coverage reconcile.

## Row and Join Accounting

All rows below belong to the single 2025 SRAM release. General rows provide denominators and geography rather than additional observations.

| Source or operation | Input rows | Disposition/output |
| --- | ---: | --- |
| General Tract Characteristics | 84,119 | 81,328 outside Georgia; 2,791 unique Georgia tracts retained as lookup inputs |
| Straight Line Distance | 84,119 | 81,328 outside Georgia; 2,791 unique Georgia tracts retained |
| Driving Distance | 84,119 | 81,328 outside Georgia; 2,791 unique Georgia tracts retained |
| Each distance-to-General join | 2,791 + 2,791 | 2,791 matched rows; zero unmatched keys on either side |
| Concatenate methods | 2 × 2,791 | 5,582 tract-method rows |
| County aggregation | 5,582 | 318 rows: 159 counties × 2 methods |
| State aggregation | 5,582 | 2 rows: Georgia × 2 methods |
| Concatenate geography levels | 5,582 + 318 + 2 | 5,902 wide rows |
| Unpivot seven thresholds | 5,902 | 41,314 long rows |
| Collision guard, deduplication, geography nulling | 41,314 | 41,314 rows; no key collisions or removals |
| Final tract file | — | 39,074 = 2,791 × 2 × 7 |
| Final county file | — | 2,226 = 159 × 2 × 7 |
| Final state file | — | 14 = 1 × 2 × 7 |

- Bronze file/year disposition: PASS — every data member and current gold file is accounted for; no synthetic additional year or stale partition exists.
- Filter accounting: PASS — only non-Georgia observations are excluded. The two distance members contribute the manifest's 168,238 bronze observation rows and 162,656 explicit exclusions. The General file's 81,328 non-Georgia lookup rows are excluded separately and deliberately do not inflate those observation counters.
- Join accounting: PASS — both distance inputs and General have 2,791 unique, identical tract-key sets. Both full joins therefore preserve exactly 2,791 rows. The tracts dimension has 2,796 distinct keys; all source tracts resolve with identical population and county prefix. Its five unmatched dimension-only keys are the documented water tracts `13039990000`, `13051990000`, `13127990000`, `13179990000`, `13191990000`. The county lookup has exactly 159 distinct keys, all source county names/prefixes match, and no county is missing. The additional tract-county verification join also has a unique right side and zero disagreements. No join multiplies source rows.
- Deduplication accounting: PASS — no duplicate source tract keys or expected output keys exist. Independent reconstruction and actual output both contain 41,314 distinct grain tuples. The configured higher-population tie-break is consequently a no-op.
- Aggregation/unpivot accounting: PASS — independently summed source counts and populations for every county and state, for both methods and all seven thresholds, then calculated ratios. All 41,314 expected keys and metric triples match gold, with exact count equality and proportion tolerance `1e-12`; zero missing keys, unexpected keys or mismatches.

## Reconciliation Checks

- Artifact freshness: PASS — archive SHA-256 is `8e8ccda55aa478dd5907050249c28157d445568d242db8b5f85231b82c8afdbf`; saved guide SHA-256 is `4f068d1dfeff68ae0e69fc0057da6ebae692284ce60ca64ae0f049f573f59f4f`. Both match the bronze structure report. Audit fingerprint checks found no concurrent change to the reviewed code or gold artifacts.
- Contract freshness: PASS — authored columns, current parquet, recomputed hash, recorded timestamps and quality checks agree. No legacy metadata artifact was used.
- Year coverage: PASS — one documented release, 2025, above the health-domain year floor. Population vintage is expressly 2020.
- Row preservation: PASS — the complete ledger and independent key comparison account for all Georgia observations and derived rollups.
- Column coverage: PASS — source tract ID becomes `tract_geoid`; its prefix supplies checked county rollups; file identity supplies method; seven named count columns supply thresholds and numerator; General `POP2020` supplies denominator; year is the documented store-list constant; the key metric is calculated from the two counts. Source shares are checks rather than copied, rounded output. Optional subgroup counts are explicitly deferred in the bronze classification and transform scope; their denominators are consequently unnecessary. Housing-unit measures, context and flags are separately classified/excluded. Suspect `TractLOWI`-derived fields are excluded under the documented project decision. LILA classifications belong to the sibling family.
- Recode accuracy: PASS — `SD_SRAM_` -> `straight_line`, `DD_SRAM_` -> `driving`; combined `LAPOP1_10`, `LAPOP05_10`, `LAPOP1_20` and single `lapophalf`, `lapop1`, `lapop10`, `lapop20` map to the seven correct thresholds. All actual lookup long-name pins hold. There is no fallback-generated category.
- Asian-family demographic recodes (§5b): N/A — no demographic breakdown is published. Source Asian and NHOPI fields remain separate inputs to rounding diagnostics only.
- Demographic mutual exclusivity (§5a): N/A — no demographic rows or synthesized demographic totals.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization/collisions.
- Fact-table column order (§1): PASS — year -> geography FKs -> categoricals -> metrics in every file.
- Forbidden columns absent (§11/§12): PASS — no `topic`, `detail_level`, names, labels or auxiliary Census/crosswalk identifiers in parquet; `tract_geoid` is the required geography FK.
- Canonical column vocabulary (§16): PASS — `num_*` counts and `pct_population_low_access` proportion match the declared semantics.
- Shared categorical utilities applied (§10a): N/A — no grade or academic subject column.
- Tidy long format (§9): PASS — methods and thresholds are row values, not metric columns.
- FK keys present in dimension tables (§13): PASS — all 159 county and 2,791 source tract keys resolve; tract populations and counties also agree with the dimension. Education/demographic FKs do not apply.
- Contract-driven API semantics: PASS — categoricals preserve both choices, non-additivity declarations explain overlaps, the numerator/denominator support pooling, and `year_meaning` and NULL meanings distinguish store date, population vintage and undefined zero-population shares.
- Standards compliance: PASS — `Int32` year, string identifiers/categoricals, `Int64` counts, `Float64` proportions; no impossible count/proportion values; strict parsing rejects unexpected source cells instead of silently fabricating values. There are 1,893 urban and 898 rural tracts. Independently checked every tract's combined thresholds against its actual urban/rural flag and every positive-population single-distance source share against count/population × 100 within 0.005 percentage points. Source blank shares on zero-population tracts are preserved as undefined calculated shares. Rounded-count uncertainty is declared through `zero_is_real: false`, with no claim of publisher suppression. Shared validation and null-rate checks run before export.

## Spot Checks

### Check 1: Urban tract, method identity and proportional scale

- Bronze: archive General member, tract `13215001000`, Muscogee County: `Urban=1`, `POP2020=4937`. Straight Line has `SD_SRAM_LAPOP1_10=0` and `SD_SRAM_lapophalf=1079`; Driving has `DD_SRAM_LAPOP1_10=25` and `DD_SRAM_lapophalf=2473`.
- Transform path: `type_tracts()` joins and casts the source columns; `aggregate()` at `transform.py:1168` unpivots thresholds and calculates the ratio at line 1224.
- Gold: main-definition rows retain `(0,4937,0.0)` straight-line and `(25,4937,0.005063803929511849)` driving; half-mile rows retain `(1079,4937,0.21855377759773142)` and `(2473,4937,0.5009114847073122)`.
- Result: MATCH — preserved counts, correctly reshaped categories and 0–1 proportions.

### Check 2: Rural rule differs from the single-distance threshold

- Bronze: General tract `13163960300`, Jefferson County: `Urban=0`, `POP2020=5808`. Driving has `LAPOP1_10=89`, `lapop10=89`, `lapop1=3515`, `lapophalf=4174`.
- Transform path: the three combined source columns retain their distinct identities; urban/rural checks at `transform.py:1009` onward verify the rural ten-mile selection; `aggregate()` preserves the selected counts.
- Gold: driving `1_mile_urban_10_miles_rural` is `(89,5808,0.015323691460055097)`, while `all_tracts_half_mile` is `(4174,5808,0.71866391184573)`.
- Result: MATCH — the mixed definition is not confused with one mile for all tracts.

### Check 3: Zero-population special-use tract

- Bronze: General tract `13029980000`, Bryan County: `POP2020=0`, `Urban=0`. Both distance members publish zero counts at every selected threshold; directly inspected raw single-distance share cells are empty strings.
- Transform path: `aggregate()` line 1224 calculates a share only when population exceeds zero; `build_gold()` at line 1263 preserves the tract row and nulls the county FK.
- Gold: both methods and all seven thresholds retain counts `(0,0)` and NULL share, with `county_fips=NULL`. All seven documented zero-population tracts remain: 7 × 2 × 7 = 98 NULL shares, exactly the entire gold NULL-share count.
- Result: MATCH — undefined 0/0 is not fabricated as zero, and the source row is retained.

### Check 4: Driving below straight-line source exception

- Bronze: General tract `13135050570`, Gwinnett County: population 4,040, urban. At half a mile, straight-line counts are 4,038 and driving counts 4,035 in both the mixed half-mile/ten-mile column and the single half-mile column.
- Transform path: `note_driving_vs_straight_line()` records the anomaly; aggregation does not replace, reorder or clamp the source counts.
- Gold: `all_tracts_half_mile` retains `4038/4040=0.9995049504950495` straight-line and `4035/4040=0.9987623762376238` driving; the mixed half-mile rows retain the same counts.
- Result: MATCH — the anomalous source observation is preserved and disclosed.

### Check 5: County and state formula-level recomputation

- Bronze: sum the Georgia Straight Line `SD_SRAM_LAPOP1_10` values and matched General populations. Forsyth's `13117*` tracts total 92,896 and 251,283; all Georgia tracts total 1,376,441 and 10,711,908. Driving statewide totals are 3,018,574 and 10,711,908.
- Transform path: `aggregate()` lines 1179–1187 sums both columns before lines 1215–1224 calculate the proportion. No tract share is averaged.
- Gold: Forsyth straight-line `92896/251283=0.3696867675091431`; Georgia straight-line `1376441/10711908=0.1284963425750109`; Georgia driving `3018574/10711908=0.28179610952595935`. Chattahoochee's extreme source-backed shares also survive: straight-line `5365/9565=0.5608991113434396`, driving `6518/9565=0.6814427600627287`.
- Result: MATCH — real collapsed-row examples reproduce the county/state formulas. All other county/state method-threshold combinations were also reconciled independently.

### Check 6: Explicit out-of-scope row disposition

- Bronze: General member includes Alabama, Autauga County, raw tract ID `1001020100`, padded GEOID `01001020100`.
- Transform path: `_sram.georgia_rows()` at `src/etl/health/usda/_sram.py:344` pads IDs, compares Georgia's state name with prefix `13`, and keeps `State == 'Georgia'`.
- Gold: no Alabama key exists. The independent expected-vs-actual key comparison found no non-Georgia or other unexpected output observations.
- Result: MATCH — intentional state-scope filtering, with counts accounted for above.

## Notes

- This report concerns the source snapshot and local artifacts inspected on 2026-10-28. It does not independently validate USDA's geographic modeling, refresh the download, or audit the sibling LILA topic.
- No transform, contract, dimension, bronze, gold or validation artifact was changed. No transform or artifact-writing validator was run. The review report is the only persistent file written by this audit.
- No correctness fixes or unresolved transformation risks were identified within the reviewed scope.
