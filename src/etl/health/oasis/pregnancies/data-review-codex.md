# Data Review: pregnancies

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 74,880 gold rows match an independent reconstruction from the actual bronze responses, including both metrics, geography, recodes, suppression and the three documented masks. No transformation accuracy defects were found.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review for `health oasis pregnancies`.
- Artifact freshness: FRESH — all 438 profiled input/config/request files match their recorded SHA-256 checksums; no unprofiled files. The transform and its three OASIS helpers predate the manifest. Validation is later than the manifest and passes.
- Method: independent Python indexing of the raw JSON response arrays using each saved request's measure order; no transform builder or decoder was used to construct expected values. Gzipped responses were processed sequentially, projecting the required measures and retaining the relevant rows. These nested response arrays do not support Parquet-style scan pushdown. Gold and dimension reads used lazy Parquet scans with projected columns and year/file filters before collection.
- Coverage: every pregnancy response and every served gold row, not only sampled years. Population support was examined across all 26 years. No transform, validation, bronze or gold files were changed; the only review output is this report.

## Files Reviewed

- Transform: `src/etl/health/oasis/pregnancies/transform.py`.
- Shared behavior: `src/etl/health/oasis/_births.py`, `_rate_topic.py` and `_dtt.py`; relevant manifest, export, metadata, contract-emission, contract-reader and generic-validator code in `src/utils/`.
- Contract: `contracts/health/pregnancies.odcs.yaml`.
- Bronze: all 78 responses `data/bronze/health/oasis/dtt_pregnancy/{2000..2025}/pregnancy_{year}_{none,race-eth,mage}.json.gz`, their saved requests, page lists/script and bronze structure report. Inventory: 167 checksummed files including configuration and requests.
- Supporting bronze: all 130 responses `data/bronze/health/oasis/dtt_population/{2000..2025}/population_{year}_{none,race-eth,sex,age-sex,age-race-eth}.json.gz`, their requests and profiling/configuration artifacts. Inventory: 271 checksummed files including configuration and requests.
- Gold: all 52 files `data/gold/health/pregnancies/year={2000..2025}/{states,counties}.parquet`; projected county and demographic dimension keys, plus county names to verify the name-to-FIPS mapping.
- Manifest: `data/gold/health/pregnancies/_transform_manifest.json`.
- Validation report: `data/gold/health/pregnancies/_validation.json`.
- Supporting docs: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md` A2; root, ETL and health agent instructions; cleaning standards and checklist; bronze-structure, transform-topic, data-review-claude, fix-from-reviews and full-pipeline skill instructions. No earlier review reports were read.

## Contract Verification

- Schema/parquet column match: PASS — all 52 files have the same seven columns, in contract order: `year`, `county_fips`, `tract_geoid`, `demographic`, `mother_age`, `pregnancy_rate_per_1k_females`, `num_pregnancies`. Types are respectively Int32, String, String, String, String, Float64 and Int64. The current `column_specs()` declaration agrees.
- Column roles and grain: PASS — year, county/tract/demographic FKs, mother's-age categorical and two metrics; natural key is `(year, county_fips, tract_geoid, demographic, mother_age)`. Zero duplicate gold keys. County/tract keys are nullable as required for state rows; `tract_geoid` is always NULL. The count is nullable specifically for the race mask.
- Metric units and derived quality checks: PASS — the rate is `rate_per_population`, preserving its per-1,000 scale, and the count is `count`. Both receive nonnegative guards; the authored upper-rate check is 1,000. Exactly one key metric is declared. No `metric_component` or `pooled_rates` is declared: the necessary female denominator is not published in gold, consistent with the source-family rule.
- Categorical enums: PASS — actual gold has nine demographic values and ten mother's-age values, exactly matching contract enums and manifest output values. `race_unknown` legitimately has no non-NULL key-metric coverage.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitioning, local/S3 Parquet paths, `health/pregnancies/year={year}/{detail}.parquet`, year range 2000–2025 and suppression/zero semantics agree with actual output. Each year has 2,862 county rows and 18 state rows; no empty or unexpected Parquet files.
- Foreign-key descriptors: PASS — county, tract and demographic descriptors resolve to their global dimensions. All 159 county keys and nine demographic keys resolve; no populated tract keys. Every source county name agrees with the dimension's FIPS/name pair.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the emitter's schema hash from the contract properties/grain reproduces `24e3c41793b919b4779392f3b16fb798f9ad2f461dc8c4cf95904b1bb95ce716`.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest generated `2026-10-30T05:45:04.909767+00:00`; validation timestamp `2026-10-30T05:45:05.157007+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 check results pass, zero failures, zero warnings. `contract_quality_sql` reports all 23 contract quality checks passing.
- Validator warnings explained: N/A — none reported.
- §15b quality-check coverage (cross-column invariants authored): PASS — SQL covers suppression on 1–4 pregnancies, zero/positive count versus rate, totals/age rate nullability, rate bounds, no rate on `race_unknown`, one-way breakdowns, race/age partition sums, race-mask application and count-null converse, county/state relationships including the unknown county, full grid, null tracts and years. The source-dependent female-denominator proofs run before export because their denominator columns are not in gold.

## Manifest Verification

- Files processed coverage: PASS — all 78 pregnancy response basenames match `files_processed`, including all three breakdowns in every year. Recorded projected measures and decoded row counts match the raw arrays. Requests/configuration are supporting inputs rather than independent observations. The five annual population responses are support for proofs/masks and are accounted for through the shared bronze inventory and runtime check notes, not added to pregnancy observation counts.
- Categorical and recode coverage: PASS — zero unmapped values in both manifest mappings. Independently inspected all eight raw race labels, all four ethnicity labels and all ten mother's-age labels after removing summary labels. Manifest demographic labels describe the selected platform pairs plus the derived residual; raw `Unknown` race/ethnicity cells are intentionally represented through that residual.
- Row-count reconciliation: PASS — 240,084 decoded pregnancy rows -> 74,880 gold rows, fully accounted below. Manifest net filtered count 165,204 is distinct from 169,390 explicit exclusions: 4,186 derived residual rows explain the difference.
- Metric stats sanity: PASS — final per-year non-NULL counts, NULL counts, minima, maxima and means match actual gold for both metrics. Count range 0–185,771; rate range 0–1,000. Count NULLs: 693. Rate NULLs: 17,665.
- Read-loss events: none present; direct raw header/value cardinality checks succeeded for every inspected response. No unacknowledged loss.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all years 2000–2025 contain one `none`, one `race-eth` and one `mage` response. Request `Times`, directory and filename years agree. These three stable request shapes, rather than changes between calendar eras, are the bronze report's three schema groups.
- Filter accounting: PASS — every explicit exclusion is explained by duplicate selections, the platform's mutually exclusive demographic convention or the lack of a county FIPS; none removes a unique in-scope observation.
- Join accounting: PASS — the race/ethnicity selector has eight unique pair keys, selecting eight rows per place before discarding its duplicate total. Both population lookups have 1,280 unique `(Geography, demographic)` keys per year, 33,280 across years. Each joins to 2,880 pregnancy rows without multiplying rows; 2,720 match and the 160 `race_unknown` rows intentionally have no population. There are no unmatched known-group rows. Female lookups contain all 160 places and every needed age band. The state/county/unknown reconciliation has 18 unique `(demographic, mother_age)` rows on each side per year. The race-mask lookup has 99 distinct place-year keys, all matched to actual rows; its remaining unmatched left rows intentionally remain unmasked. Geography mapping is one-to-one for all 159 counties; only Georgia receives NULL county FIPS after the unknown county is explicitly removed.
- Deduplication accounting: PASS — raw response header keys are unique, and the independently built final keys are unique in every year. The 322 duplicate total rows per year are equal copies across the three requests and are explicitly removed before concatenation. The final `finish_year` collision guard/deduplicator has no observations to collapse; no conflicting survivor or nondeterministic tie was found.
- Aggregation/unpivot accounting: PASS — response arrays are decoded into observations without a metric-driven row expansion. Each year derives 161 residual race rows, one per source place including the unknown county. All mother's-age sums and every state's county-plus-unknown sum reconcile. Population ages are summed only to test denominators/masks, not to create pregnancy counts or replace withheld rates. A concrete residual and denominator recomputation appear in Spot Checks.

The same file-level ledger holds in each of the 26 years:

| Source request shape | Decoded rows/year | Summary rows removed | Body rows/year |
|---|---:|---:|---:|
| `none` | 162 | 1 | 161 |
| `race-eth` | 7,290 | 2,138 | 5,152 |
| `mage` | 1,782 | 172 | 1,610 |
| Total | 9,234 | 2,311 | 6,923 |

From each year's 6,923 body rows, discard 3,864 race/ethnicity cells outside the selected platform pairs and 322 duplicate totals, leaving 2,737 directly selected observations. Add 161 `race_unknown` residuals -> 2,898. Remove the unknown county's 18 rows -> 2,880, split into 18 statewide and 2,862 county rows. The masks change values only.

Across all years: `240,084 - 60,086 - 100,464 - 8,372 + 4,186 - 468 = 74,880`.

| Year | Decoded pregnancy rows | Gold state/county rows | Count NULLs from race mask | Unknown-county pregnancies excluded from county rows |
|---|---:|---:|---:|---:|
| 2000 | 9,234 | 18 / 2,862 | 42 | 0 |
| 2001 | 9,234 | 18 / 2,862 | 42 | 0 |
| 2002 | 9,234 | 18 / 2,862 | 35 | 0 |
| 2003 | 9,234 | 18 / 2,862 | 35 | 0 |
| 2004 | 9,234 | 18 / 2,862 | 28 | 0 |
| 2005 | 9,234 | 18 / 2,862 | 28 | 0 |
| 2006 | 9,234 | 18 / 2,862 | 42 | 0 |
| 2007 | 9,234 | 18 / 2,862 | 28 | 0 |
| 2008 | 9,234 | 18 / 2,862 | 98 | 0 |
| 2009 | 9,234 | 18 / 2,862 | 84 | 0 |
| 2010 | 9,234 | 18 / 2,862 | 70 | 0 |
| 2011 | 9,234 | 18 / 2,862 | 84 | 0 |
| 2012 | 9,234 | 18 / 2,862 | 77 | 0 |
| 2013 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2014 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2015 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2016 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2017 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2018 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2019 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2020 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2021 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2022 | 9,234 | 18 / 2,862 | 0 | 0 |
| 2023 | 9,234 | 18 / 2,862 | 0 | 6,362 |
| 2024 | 9,234 | 18 / 2,862 | 0 | 5,936 |
| 2025 | 9,234 | 18 / 2,862 | 0 | 5,632 |

## Reconciliation Checks

- Artifact freshness: PASS — all source/config checksums match, no inventory drift; reviewed transform/helpers precede manifest, and validation follows it.
- Contract freshness: PASS — actual schema, authored schema, enums, version and regenerated hash agree; no `_metadata.json` dependency.
- Year coverage: PASS — exactly 2000–2025 in all three pregnancy request shapes, manifest and gold, without gaps or unsupported years.
- Row preservation: PASS — every expected key and both expected metric values agree across all 74,880 rows; the explicit and net row ledgers reconcile exactly.
- Column coverage: PASS — source `Times` -> Int32 year; geography names/config FIPS -> nullable county FK; constant NULL -> tract FK; exact race/ethnicity pairs and derived residual -> demographic FK; age labels -> mother's-age categorical; `Pregnancies` -> Int64 count; `Pregnancy Rate` -> Float64 rate, preserving source precision. Four first/repeat-pregnancy measures remain in shared bronze under the documented separate, unplanned measure family; no field from this topic's pregnancy family is lost. Population measures are support-only, not served metrics.
- Recode accuracy: PASS — all selected raw pairs and all age labels were independently mapped in every year; summary and unused crossed cells have explicit dispositions. No fallback category, unexpected default or fabricated count was found.
- Asian-family demographic recodes (§5b): PASS — the actual source separately publishes `Asian` and `Native Hawaiian or Other Pacific Islander` in every year. Separate `asian` and `pacific_islander` gold rows are correct; no combined bucket is synthesized.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic races and a disjoint unknown residual partition each total before the quality mask. Race-only rows that include Hispanic mothers stay in bronze. No crossed race/age rows or combined Asian/Pacific Islander rows exist.
- Demographic collision aggregation before dedup (§5): N/A — each selected pair maps to one distinct canonical group; residual is a new, disjoint group. No alias collisions require aggregation.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — actual Parquet order matches the standard and contract.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — all seven actual columns are authorized keys, categorical or metrics; no place names or population-support attributes are exported.
- Canonical column vocabulary (§16): PASS — `num_pregnancies`, `mother_age` and explicit per-1,000 rate naming are coherent with the health vocabulary. Education-specific names do not apply.
- Shared categorical utilities applied (§10a): N/A — no grade or subject columns. Demographic normalization uses the shared demographic path through `_rate_topic`.
- Tidy long format (§9): PASS — one mother's-age or demographic value per row; no age/year/race categories encoded as metric columns.
- FK keys present in dimension tables (§13): PASS — zero missing county or demographic keys; all tracts NULL. County FIPS/name mappings match the dimension, not merely its allowed key set. Education composite keys do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — declared totals for both breakdown axes, one-way shape, natural key, nullable state geography, metric scale and non-pooling instructions match actual data. Source uncertainty and the post-2022 county coverage break are explicitly documented.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — types, suppression, true zeros, geography nulling, final-data manifest stats, output partitioning and authored/runtime checks agree. The existing generic validation report was inspected; validation was not rerun because it writes runtime artifacts.

Independent metric reconciliation:

- All 28,468 published rates for mother's ages 10–14 through 40–44 reproduce as `pregnancies * 1,000 / female population` at the transform's relative tolerance of `1e-6`.
- All 4,534 positive published all-age/45–55 rates imply a denominator between the corresponding 10–54/10–59 or 45–54/45–59 female-population bounds, allowing the transform's half-person rounding slack.
- Raw rate codes on retained source rows: 12,147 instances of `-5`, 77 of `-2` and four of `-3`; all become NULL. Every count is a nonnegative integer before the race-quality mask.
- Population masks independently reproduce 589 rate cells for no residents and a further 191 for residents but nobody aged 10–59. The race mask independently reproduces 99 county-years, 693 count cells and 497 additional rate cells; it affects no statewide row.
- Final rate NULL accounting: `12,147 + 77 + 4 + 4,160 race_unknown rows + 589 + 191 + 497 = 17,665`. Final count NULLs are exactly the 693 masked race rows.
- County total counts equal Georgia through 2022. State minus county totals is exactly the unknown-county count from 2023: `161,374 - 155,012 = 6,362`; `160,189 - 154,253 = 5,936`; `157,295 - 151,663 = 5,632`. The corresponding identity was also verified for every demographic/age row before masking.

## Spot Checks

### Check 1: Earliest-year total, none request shape

- Bronze: `data/bronze/health/oasis/dtt_pregnancy/2000/pregnancy_2000_none.json.gz`, header `Georgia`: count 167,963; rate 59.82625904136508.
- Transform path: `build_one_way_year` at `transform.py:368`, shared `build_one_way_year`/`read_breakdown`, geography attachment in `build_gold` at `transform.py:586`.
- Gold: `year=2000/states.parquet`, `(demographic=all, mother_age=all)`: NULL geography FKs, count 167,963 and rate 59.82625904136508.
- Disposition: preserved with state geography normalized.
- Result: MATCH.

### Check 2: Latest-year age row and formula

- Bronze: `data/bronze/health/oasis/dtt_pregnancy/2025/pregnancy_2025_mage.json.gz`, `(Georgia, 15 - 17)`: 1,784 pregnancies, rate 8.123158743095997. `data/bronze/health/oasis/dtt_population/2025/population_2025_age-sex.json.gz`, `(Georgia, 15-17 years, Female)`: 219,619 residents.
- Transform path: shared `mother_age_rows`; `prove_pregnancy_rate` at `transform.py:435` and `build_year` at `transform.py:484`.
- Gold: `year=2025/states.parquet`, `(all,15_17)`: count 1,784; rate 8.123158743095997. Recalculation `1,784 * 1,000 / 219,619 = 8.123158743095997`.
- Disposition: age label recoded; count/rate preserved, denominator used for proof only.
- Result: MATCH.

### Check 3: Latest-year split Asian/Pacific Islander race rows

- Bronze: `data/bronze/health/oasis/dtt_pregnancy/2025/pregnancy_2025_race-eth.json.gz`: `(Georgia, Asian, Not Hispanic)` -> 6,924 and 33.03009631392902; `(Georgia, Native Hawaiian or Other Pacific Islander, Not Hispanic)` -> 162 and 61.45675265553869.
- Transform path: `build_one_way_year` -> shared `race_eth_rows`, exact pair selector and shared demographic normalization.
- Gold: `year=2025/states.parquet`, `mother_age=all`: `asian` and `pacific_islander` carry those distinct counts/rates.
- Disposition: preserved as two mutually exclusive source groups.
- Result: MATCH.

### Check 4: Aggregated residual formula

- Bronze: 2025 `none` Georgia count 157,295; `race-eth` selected counts: Hispanic 25,142; non-Hispanic white 59,886, black 56,445, Asian 6,924, American Indian/Alaska Native 145, Pacific Islander 162, multiracial 3,596.
- Transform path: shared `_births.add_race_unknown`, called through `build_one_way_year` at `transform.py:368`.
- Gold: `year=2025/states.parquet`, `(race_unknown,all)`: count 4,995 and rate NULL. Recalculation: `157,295 - (25,142 + 59,886 + 56,445 + 6,924 + 145 + 162 + 3,596) = 4,995`.
- Disposition: valid derived residual from unsuppressed counts; no rate fabricated.
- Result: MATCH.

### Check 5: Source-suppressed rate

- Bronze: `data/bronze/health/oasis/dtt_pregnancy/2000/pregnancy_2000_race-eth.json.gz`, `(Atkinson, Asian, Not Hispanic)`: count 1, rate code `-5`.
- Transform path: `_dtt.decode_cell` -> shared reader -> `finish_year` at `transform.py:540`; no withheld-rate recomputation.
- Gold: `year=2000/counties.parquet`, `(county_fips=13003, demographic=asian, mother_age=all)`: count 1, rate NULL.
- Disposition: count preserved and source-suppressed rate NULLed.
- Result: MATCH.

### Check 6: Both population masks

- Bronze: 2000 `race-eth`, `(Atkinson, Native Hawaiian or Other Pacific Islander, Not Hispanic)`: pregnancy count `null` (source zero), rate 0, population 0. Appling's corresponding pregnancy row also has count `null`/rate 0; its all-age population is 1 but the projected 10–59 population sums to 0.
- Transform path: `build_year` at `transform.py:484`, calling `_births.mask_no_residents` and `_births.mask_no_residents_10_59`.
- Gold: `year=2000/counties.parquet`, `pacific_islander/all` for Atkinson `13003` and Appling `13001`: count 0, rate NULL.
- Disposition: true-zero counts retained; undefined rates masked for separately verified reasons.
- Result: MATCH.

### Check 7: Race-quality mask

- Bronze: `data/bronze/health/oasis/dtt_pregnancy/2000/pregnancy_2000_race-eth.json.gz`, `(Catoosa, All Races, Hispanic)`: count 9, rate 47.12041884816754. Independent residual for Catoosa is 376 of 750 total pregnancies: 50.13%, above the 20% threshold.
- Transform path: `mask_race` at `transform.py:623`, shared unknown-share calculation and mask.
- Gold: `year=2000/counties.parquet`, `(13047,hispanic,all)`: count and rate NULL; total 750 and `race_unknown` 376 remain.
- Disposition: row retained, metrics masked by the documented rule.
- Result: MATCH.

### Check 8: Intentional unknown-county exclusion

- Bronze: `data/bronze/health/oasis/dtt_pregnancy/2025/pregnancy_2025_none.json.gz`, `Unknown Georgia County`: 5,632 pregnancies; rate code `-2`. Georgia's total is 157,295.
- Transform path: `drop_unknown_county` at `transform.py:388`, with the explicit filtered-row record through `record_year` at `transform.py:519`.
- Gold: no invented county key or separate unknown-county row. Georgia retains 157,295; counties total 151,663, giving the exact 5,632 difference. All 18 one-way unknown-county rows have the same explicit exclusion.
- Disposition: valid exclusion from county geography, observations retained in the published statewide totals.
- Result: MATCH.

### Check 9: Recording-break observation preserved

- Bronze: `data/bronze/health/oasis/dtt_pregnancy/2008/pregnancy_2008_race-eth.json.gz`, `(Georgia, Multiracial, Not Hispanic)`: 7,179 pregnancies; rate 180.5583501006036.
- Transform path: exact race-pair selection through `build_one_way_year`; statewide unknown share does not trigger `mask_race`.
- Gold: `year=2008/states.parquet`, `(multiracial,all)`: the same count and rate; the contract documents the recording break.
- Disposition: unusual but source-backed values preserved and caveated.
- Result: MATCH.

## Notes

- Exact female denominators by race are not available in these bronze requests, and age 55 cannot be isolated from the population module's five-year bands. Race-specific rates therefore remain the source's published rates; the all-age/45–55 denominator checks establish bounds. This source limitation is explicitly documented, and no pooled rate or derived female population is served.
- The review verifies fidelity to the recorded OASIS responses; it does not independently validate DPH's underlying pregnancy reporting, race recording or out-of-state termination coverage. The source's 2007–2008 race break and 2023 county-allocation break are preserved and described, not repaired by invented values.
- No derived termination figures were produced. The four first/repeat measures are deliberately outside this topic's documented family.
- Report written within the requested first ten minutes. No prior review was consulted and no validation/transform pipeline was rerun.
- Data/documentation credit: Georgia Civic Data (georgiacivicdata.org) and original source Georgia DPH OASIS; CC BY 4.0 applies to this review documentation.
