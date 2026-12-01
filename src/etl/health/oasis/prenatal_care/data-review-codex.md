# Data Review: prenatal_care

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independently reconstructed all 270,240 gold rows from every bronze response, including the documented masks and race residuals; no missing keys, extra keys, or metric mismatches were found.

## Summary

- Review date: 2026-10-30.
- Review mode: Contract-and-manifest-first.
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review of health / oasis / prenatal_care only.
- Artifact freshness: FRESH — all 271 profiled bronze checksums match, no unanalyzed files, all 130 responses appear in the manifest, and current transform/helper code reproduces gold in memory.
- Independence: no existing Claude, Codex, or Kimi review was read. Existing comments about earlier fixes were treated as claims to verify.
- Method: independently indexed each gzipped response's row-major values using its request's measure order, reconstructed the one-way rows with separate Python dictionaries and arithmetic, applied the documented masks independently, and compared every key and all three metric cells with actual Parquet. Numeric comparison tolerance was 1e-12. A separate in-memory execution of the current shared pipeline produced an exactly equal sorted DataFrame.
- Review completed and report written within the requested first ten minutes.

## Files Reviewed

- Transform: `src/etl/health/oasis/prenatal_care/transform.py`, including settings, pins, authored columns, quality checks, prose and pipeline.
- Shared implementation: `src/etl/health/oasis/_birth_pct.py`, `_births.py`, `_rate_topic.py`, `_dtt.py` and the payer mapping they use.
- Contract: `contracts/health/prenatal_care.odcs.yaml`.
- Bronze: `data/bronze/health/oasis/dtt_birth/{2000..2025}/birth_{year}_{none,race-eth,mage,payer,ses}.json.gz`, all 130 responses and their 130 request sidecars; 11 config files. Shared bronze is resolved by this topic's `bronze:` entry in `topic-status.yaml`.
- Bronze profile: `data/bronze/health/oasis/dtt_birth/bronze-data-structure.md`; provenance and configuration under the same directory.
- Gold: all 52 files at `data/gold/health/prenatal_care/year={2000..2025}/{states,counties}.parquet`.
- Manifest: `data/gold/health/prenatal_care/_transform_manifest.json`.
- Validation report: `data/gold/health/prenatal_care/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `demographics.parquet`; tract FK is entirely NULL.
- Supporting instructions: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md`, root and ETL/domain instructions, the cleaning standards and checklist, and the bronze/transform/review/fix/full-pipeline skill workflow references.
- Relevant shared utility behavior: demographic normalization, manifest/dedup/geography helpers, contract emission/hash, contract reading, and generic validator checks.

## Contract Verification

- Schema/parquet column match: PASS — all 52 Parquet schemas have the same ten columns and order as the contract: year, county_fips, tract_geoid, demographic, mother_age, payer, care_measure, pct_of_births, num_births_with_measure, num_births.
- Column roles and grain: PASS — year and the six geography/breakdown keys form the natural grain; county keys are NULL statewide, tract keys always NULL. Each observation has at most one non-total breakdown.
- Metric units and derived quality checks: PASS — Float64 proportion for pct_of_births; Int64 counts for the two count metrics; year Int32, identifiers and categoricals strings. Exactly one key metric. Neither count is incorrectly declared a metric_component: num_births includes births excluded from the published percent's denominator.
- Categorical enums: PASS — actual gold, manifest and contract agree on all nine demographics, ten mother_age values, eight payer values including all, and three care_measure values. All manifest unmapped counts are zero. No fallback category was introduced.
- Detail levels and layout metadata: PASS — states/counties, default counties, year partitioning, local/R2 locations, path template, available years 2000-2025 and NULL semantics match actual output. No empty or unexpected Parquet file.
- Foreign-key descriptors: PASS — county and demographic targets agree with the dimensions; all 159 populated county keys and nine demographic keys resolve. No populated tract key.
- Schema hash/version consistency: PASS — version 1.0.0; recomputing the current emitter's hash from the declared contract properties/grain yields `9e9962e869d4968d4254d7532d6ba451e967f1813972a603525abc42361b3050`.
- API interpretation: care_measure is explicitly non_additive because its definitions overlap and num_births repeats across measures. There is no fabricated adequate-care total or pooled percentage.

## Validator Verification

- `_validation.json` fresh + passing: PASS — passed=true; validation timestamp 2026-10-30T05:46:04.807401+00:00 follows manifest generation 2026-10-30T05:46:04.360683+00:00. Transform mtime 05:25:09 UTC and relevant births-helper mtimes precede this run.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 21 passing checks, zero failures, one warning check. Independently executed all 35 contract SQL queries in an in-memory DuckDB connection; every assertion passed.
- Validator warnings explained: PASS — the 16 null-rate spikes are pct_of_births and num_births_with_measure in 2007-2014. Actual bronze confirms -4 for every measure in 2008-2014, and for Kotelchuck/late care in 2007; visits remain published in 2007.
- §15b quality-check coverage: PASS — checks cover unit ranges, suppression, known-status denominators, zero denominators, count <= births, one-way breakdowns, births repeated consistently, complete grids, payer eras, race/age/payer/county reconciliations, the three later masks, residual NULLs, and exact blackout years. Checks respect masks and source NULLs.

## Manifest Verification

- Files processed coverage: PASS — exact set equality between 130 current responses and manifest file/year pairs; five responses each year. Requests/config are source interpretation inputs, not additional observations.
- Categorical and recode coverage: PASS — inspected all actual race, ethnicity, age and payer labels. The demographic manifest records the effective labels after the explicit race/ethnicity selection; raw omitted cross-cells have an accounted disposition.
- Row-count reconciliation: PASS — 305,578 decoded bronze rows; 219,658 explicitly excluded wide rows; 85,920 retained wide source rows; 4,160 derived race_unknown rows; 90,080 wide rows expanded threefold to 270,240 gold rows.
- Metric stats sanity: PASS — independently checked every year/metric's counts, NULLs, min, max and four-decimal mean against actual gold. pct_of_births spans 0-1 (179,235 NULLs); num_births_with_measure spans 0-27,536 (87,457 NULLs); num_births spans 0-150,804 (2,037 NULLs).
- Mask reconciliation: PASS — independently reproduced 73 zero-of-zero percent masks; 2,037 race-group rows in 97 county-years; 1,530 missing-status rows (1,156 direct tests and 374 bounds, including 101 zero and 273 withheld percentages); and 225 additional NULL residual counts. Existing NULL cells are distinguished from newly masked cells: the race mask changes 295 non-NULL percentages and 742 non-NULL measure counts.
- Read loss: PASS — no unacknowledged read-loss event. Every response has exactly two value blocks of the expected size; the decoder's repeated-block checks pass during the in-memory replay.

## Row and Join Accounting

Every year has the following raw response sizes, verified against both actual headers and manifest entries:

| Breakdown | Rows per file | Disposition |
| --- | ---: | --- |
| none | 161 | 160 place totals; one County Summary |
| race-eth | 7,245 | Remove summaries; select seven mutually exclusive platform groups; cross-check and remove the repeated all/all total |
| mage | 1,771 | Nine non-total ages per place; cross-check and remove the repeated total and summary rows |
| payer | 1,449 | Cross-check/remove All Payors; retain only payers recorded in the authorized years |
| ses | 1,127 | Verify source totals/percent denominators; exclude from this gold topic because no platform SES category is defined |
| Total | 11,753 | Same decoded inventory in every year |

Per year, the exclusions before payer-era filtering are 2,633 summary rows, 3,840 unused race/ethnicity cells, 480 repeated race/age/payer totals and 960 SES rows. Add 160 derived race_unknown rows, then expand each surviving wide row to three care measures.

| Years | Additional payer exclusions/year | Wide rows after residuals/year | State gold/year | County gold/year | Total gold/year |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2000-2007 | 1,120 | 2,880 | 54 | 8,586 | 8,640 |
| 2008-2012, 2015, 2017-2025 | 320 | 3,680 | 69 | 10,971 | 11,040 |
| 2013-2014 | 0 | 4,000 | 75 | 11,925 | 12,000 |
| 2016 | 160 | 3,840 | 72 | 11,448 | 11,520 |
| All 26 years | — | 90,080 total | 1,689 total | 268,551 total | 270,240 total |

- Bronze file/year disposition: PASS — all years, files and five breakdown formats are accounted for. Other birth-measure families stay outside this topic.
- Filter accounting: PASS — source summary and redundant total rows are cross-checks; unused race-only/cross-cells are replaced by the stated mutually exclusive selection and residual. Payers start in 2008; Medicare is retained only in 2013-2014 and PeachCare in 2013, 2014 and 2016. All dropped later payer cells have zero births. No geography row in the retained frame is unmatched.
- Join accounting: PASS — instrumented DataFrame joins during the in-memory rebuild and all masks. Every right-side join key was unique, and no left join multiplied or removed rows. The intentional race/ethnicity inner selection reduced 133,120 nonsummary source rows to 33,280 selected rows over 26 years: eight pairs per place, including the repeated all/all total. All eight mapping pairs occur at every place/year; all other pairs are explicitly accounted exclusions.
- Comparison joins: PASS — full joins in summary/total/payer checks retain their input group counts; the 26 payer-sum comparisons each match 160 places. Independent source arithmetic verifies 16,640 duplicate-total comparisons across race, age, payer and SES.
- Mask joins: PASS — known-status total keys are unique; both bound-attachment joins, race-share attachment and missing-mask/residual attachment preserve 270,240 rows. An unmatched bound is expected on overall rows and where a total percent is unavailable; it does not remove or default an observation.
- Geography lookup: PASS — 159 distinct source county names/FIPS match the unique counties dimension; Georgia uses the documented NULL state key.
- Deduplication accounting: PASS — no repeated selected source key, no post-expansion duplicate grain and no divergent-key collision; deduplication is a no-op. The deliberate removal of repeated all totals first verifies their values.
- Aggregation/unpivot accounting: PASS — only race_unknown is newly aggregated, by total minus seven known groups with NULL propagation. The threefold measure expansion preserves all source metrics; there are no averaged or recomputed source percentages.
- Manifest accounting interpretation: its generic total_filtered/expansion_factor compare wide input counts with long output counts. They are not a literal filter ledger; filtered_explicit plus the residual/expansion accounting above explains the difference exactly.

## Reconciliation Checks

- Artifact freshness: PASS — checksum/freshness gate exits 0; current shared-code replay equals actual gold.
- Contract freshness: PASS — authored output order, current gold schema, hash and available years agree; no _metadata.json dependency.
- Year coverage: PASS — every calendar year 2000-2025 retained, including rows with wholly unpublished care metrics.
- Row preservation: PASS — independent expected/actual key sets each contain 270,240 rows; zero missing or extra keys.
- Column coverage: PASS — request Times -> year; Geography/config -> county_fips; documented no-tract constant -> tract_geoid; Race × Ethnicity -> demographic; Age -> mother_age; Payor -> payer; source count-measure label -> care_measure; source published percent / 100 -> pct_of_births; paired source count -> num_births_with_measure; Births -> num_births. Each subsequent NULL follows an explicit, recorded rule.
- Recode accuracy: PASS — every actual source label follows the explicit mappings; no unknown label becomes a default zero, unknown or other.
- Asian-family demographic recodes (§5b): PASS — every era contains separate Asian and Native Hawaiian or Other Pacific Islander source rows; gold preserves asian and pacific_islander separately.
- Demographic mutual exclusivity (§5a): PASS — Hispanic uses All Races/Hispanic; the six named non-Hispanic groups use Not Hispanic. Unknown race/ethnicity is the remaining residual. No combined Asian/Pacific Islander rollup is served alongside split rows.
- Demographic collision aggregation before dedup (§5): N/A — no observed selected labels collide; source total cross-cells are deliberately excluded after checking.
- Fact-table column order (§1): PASS — year -> geography -> demographic -> categoricals -> metrics in every file.
- Forbidden columns absent (§11/§12): PASS — no topic, detail_level, place names, labels or dimension attributes in gold.
- Canonical column vocabulary (§16): PASS — key/count/proportion names agree with the health model; education-specific vocabulary is inapplicable.
- Shared categorical utilities (§10a): N/A — no academic subject or grade_level. Demographics use the shared demographic normalizer.
- Tidy long format (§9): PASS — care measures and breakdown groups are rows, not metric-family column blocks.
- FK keys present in dimensions (§13): PASS — 159/159 counties and 9/9 demographics resolve; unique dimension keys; no tract values.
- Contract-driven API semantics: PASS — natural grain, enum filters, FK roles, key metric and overlapping-measure advisory match actual data. Counts are not falsely offered as the known-status percent's components.
- Standards compliance (§1-§16): PASS — correct types, units, source codes, zero handling, masks before final stats/export, geography nulling via shared domain rules, complete nonempty year/detail files and final generic validation. Three prenatal definitions are same-birth variants within one measure family.

## Spot Checks

### Check 1: Earliest published series

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_none.json.gz`, Georgia: Births 132,286; inadequate Kotelchuck count 11,463; percent 9.18539055738966.
- Transform path: transform.py:254 SETTING, then :1390 build_gold; _birth_pct.prove_percent and to_long.
- Gold: `data/gold/health/prenatal_care/year=2000/states.parquet`, all breakdowns: pct_of_births 0.0918539055738966, num_births_with_measure 11,463, num_births 132,286.
- Result: MATCH — source percent preserved on the correct scale.

### Check 2: Transition year and blackout years

- Bronze: `data/bronze/health/oasis/dtt_birth/2007/birth_2007_none.json.gz`, Georgia: fewer-than-five-visits count 7,837; percent 6.03170938197491; Births 150,804. Kotelchuck/late care use -4. In `2008/birth_2008_none.json.gz`, every care count/percent is -4; Births is 146,464.
- Transform path: transform.py:234-253 published/blackout definitions, :259 SETTING code handling, :1390 build_gold.
- Gold: 2007 visits are 0.0603170938197491 and 7,837; 2007 Kotelchuck/late metrics and all 2008 care metrics are NULL, with births retained.
- Result: MATCH — legitimate transition-year visits survive; unpublished years remain represented without fabricated zeros.

### Check 3: Latest state and county figures and denominator

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_none.json.gz`: Georgia inadequate care 25,255, percent 21.336904269070573, Births 125,143; Fulton 2,192, percent 21.596059113300492, Births 10,932.
- Transform path: transform.py:254 SETTING, :1390 build_gold and :1395 facts/pins.
- Gold: Georgia (0.21336904269070572, 25,255, 125,143); Fulton county_fips 13121 (0.21596059113300492, 2,192, 10,932), in pct/count/births order.
- Formula: Georgia's implied known-care denominator is 25,255 / 0.21336904269070572 = 118,363; 125,143 - 118,363 = 6,780 births excluded from the percent's denominator. Dividing by all births would be wrong; the transform does not do so.
- Result: MATCH.

### Check 4: Split Asian/Pacific Islander and residual recomputation

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_race-eth.json.gz`, Georgia inadequate-care counts: Hispanic 6,160; non-Hispanic White 7,216, Black 9,954, Asian 927, American Indian/Alaska Native 27, NH/other Pacific Islander 62, Multiracial 716. Their Births counts are 23,224; 53,971; 37,688; 6,044; 93; 135; 3,224.
- Transform path: transform.py:1390 -> _births.build_one_way_year, _rate_topic.race_eth_rows, _births.add_race_unknown, then long expansion.
- Gold: distinct asian and pacific_islander rows preserve counts 927 and 62 and proportions 0.16283154751449147 and approximately 0.4732824427480916. race_unknown has no percent.
- Formula: race_unknown count = 25,255 - (6,160 + 7,216 + 9,954 + 927 + 27 + 62 + 716) = 193. Its births = 125,143 - 124,379 = 764. Gold contains exactly (NULL, 193, 764).
- Result: MATCH — concrete recomputation of the only derived aggregation.

### Check 5: No known-care denominator

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_race-eth.json.gz`, Terrell (13273), Hispanic, inadequate care: zero count and zero percent, one birth. The other groups exhaust the total's known-status births.
- Transform path: transform.py:1399 -> _birth_pct.mask_no_known_status; independently recomputed its zero remaining bound.
- Gold: 2000 counties, Hispanic inadequate-care row: pct_of_births NULL, num_births_with_measure 0, num_births 1.
- Result: MATCH — undefined zero-of-zero percentage is masked while the count and row remain.

### Check 6: Missing-status mask and residual protection

- Bronze: `data/bronze/health/oasis/dtt_birth/2000/birth_2000_none.json.gz`, Baldwin (13009): inadequate-care count 41, percent 9.85576923076923, births 551. Known-care denominator = 41 / 0.0985576923076923 = 416; unknown = 135 / 551 = 24.50%.
- Transform path: transform.py:1401 -> _birth_pct.mask_missing_share.
- Gold: pct_of_births and num_births_with_measure NULL, num_births 551. The corresponding race_unknown measure count is also NULL rather than revealing the masked input through a residual.
- Result: MATCH — documented >20% rule, with no row loss.

### Check 7: Intentional negative/disposition traces

- Bronze: `data/bronze/health/oasis/dtt_birth/2025/birth_2025_payer.json.gz`, Medicare and PeachCare each have zero births in every place; All Payors repeats the none total. The race-eth response additionally contains Asian/All Ethnicities, which overlaps Hispanic.
- Transform path: transform.py:1390 -> _birth_pct._payer_rows and _rate_topic.race_eth_rows.
- Gold: no Medicare/PeachCare rows in 2025; All Payors is represented once as payer all; Asian/Not Hispanic supplies the asian row, while the overlapping race-only total is excluded.
- Result: MATCH — removals follow explicit source/project rules and are included in the ledger.

## Notes

- No must-fix transformation defect or unresolved audit risk was found.
- The source's certificate/race-recording breaks and unusual county series remain source limitations, documented in the emitted contract; matching bronze does not turn them into comparable time series.
- Only this report was written. Transform, shared helpers, contract, bronze, gold and runtime reports were not modified. In-memory replay and SQL checks did not export or regenerate artifacts.
