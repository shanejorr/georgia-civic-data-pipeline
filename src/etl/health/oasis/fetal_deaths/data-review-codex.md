# Data Review: fetal_deaths

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: Independent reconstruction of all 74,880 gold rows from the raw fetal-death and birth responses found no missing keys, extra rows, or metric mismatches. Suppression, denominators, residuals, and the two-event race mask reconcile exactly.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze inventories pass their checksums; current transform and reading helpers predate the successful gold run.
- Method: read-only audit using inline Python, Polars, and in-memory DuckDB. The independent reconstruction indexed raw JSON values using each saved request's measure order; it did not call the transform, its builders, or its decoder.
- Coverage: 208 actual responses, including all 78 fetal-death inputs, all 78 matching live-birth inputs, and 52 SES check-only responses; 535,808 decoded source rows inspected. All 52 gold Parquet files were read.
- No prior review report was read. Only this report was written.

## Files Reviewed

- Transform: `src/etl/health/oasis/fetal_deaths/transform.py`.
- Contract: `contracts/health/fetal_deaths.odcs.yaml`.
- Bronze directories, resolved from `topic-status.yaml`: `data/bronze/health/oasis/dtt_fetaldeath/` and `data/bronze/health/oasis/dtt_birth/`.
- Main fetal-death files: `data/bronze/health/oasis/dtt_fetaldeath/{2000..2025}/fetaldeath_{year}_{none,race-eth,mage}.json.gz`, with every corresponding request sidecar.
- Denominator files: `data/bronze/health/oasis/dtt_birth/{2000..2025}/birth_{year}_{none,race-eth,mage}.json.gz`, with every corresponding request sidecar.
- Check-only files: both modules' `{year}/*_{year}_ses.json.gz` responses and request sidecars, all 26 years.
- Gold: `data/gold/health/fetal_deaths/year={2000..2025}/{states,counties}.parquet`.
- Manifest: `data/gold/health/fetal_deaths/_transform_manifest.json`.
- Validation report: `data/gold/health/fetal_deaths/_validation.json`.
- Reading and mapping helpers: `src/etl/health/oasis/_births.py`, `src/etl/health/oasis/_rate_topic.py`, and `src/etl/health/oasis/_dtt.py`; relevant contract emitter/reader and generic validation logic.
- Dimensions: `data/gold/_dimensions/{counties,tracts,demographics}.parquet`; their contract FK definitions.
- Supporting context: both shared bronze structure reports; saved module configuration; `CLAUDE.md` / its `AGENTS.md` symlink; ETL and health conventions; `docs/contract-creation.md`; `docs/codex-review-contract.md`; relevant health source-catalog entries; cleaning standards/checklist and workflow skill instructions.

## Contract Verification

- Schema/parquet column match: PASS — all 52 files have exactly `year, county_fips, tract_geoid, demographic, mother_age, fetal_death_rate_per_1k, num_fetal_deaths, num_live_births_and_fetal_deaths`, in that order.
- Column roles and grain: PASS — natural key is `year + county_fips + tract_geoid + demographic + mother_age`; year is Int32, geography/demographic/category fields are strings, rate is Float64, and both counts are Int64. There are no duplicate natural keys.
- Metric units and derived quality checks: PASS — rate is `rate_per_population`, explicitly per 1,000 deliveries, and is the sole key metric. The two counts are its numerator/denominator components with `unit: count`. This is not a percentage to divide by 100. Counts are nonnegative and fetal deaths do not exceed a published denominator.
- Categorical enums: PASS — the nine demographic values and ten mother-age values exactly match actual gold and manifest outputs. All age labels map explicitly; no fallback category occurs.
- Detail levels and layout metadata: PASS — counties/states, county default, annual partitions, path template and local server agree with actual output. Every year has 2,862 county rows and 18 state rows; no empty or unexpected Parquet file exists.
- Foreign-key descriptors: PASS — county, tract and demographic roles point to the global dimensions and their natural keys. State geography keys are NULL; tract GEOIDs are always NULL.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the schema projection produces `ea6c4884cee1384f86b19acae4306db98b890e162170025c706d495413d81f87`, exactly the contract hash. Authored column declarations agree with contract types and units.
- Null semantics: PASS — source counts of zero are real, including raw JSON nulls decoded as zero. Suppressed rates, undefined zero-denominator rates, race residual rates, and masked race figures have documented NULL meanings.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-30T05:27:04.179781+00:00` follows manifest `2026-10-30T05:27:03.970615+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 passing check entries, zero failures and zero warnings. Independently executed all 28 emitted contract SQL checks against current Parquet using in-memory DuckDB; all passed.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS — formula and count bounds, rate suppression/presence, zero-denominator rules, residual NULL rules, one-way breakdowns, race and age accounting, county/state accounting where counts remain published, both race-mask halves, mask consistency, complete annual grid, always-NULL tract key, and the year floor are authored.

## Manifest Verification

- Files processed coverage: PASS — the 78 `files_processed` entries exactly cover the fetal module's three gold-producing breakdowns for all years; each recorded decoded row count matches its actual file. All 78 birth denominator files are named in `notes.births_rows_read`; the 52 check-only SES files are named in `notes.ses_rates_check`.
- Categorical and recode coverage: PASS — both recorded categoricals have `unmapped_count: 0`. Compared actual raw race/ethnicity pairs and age labels with the implemented selection, explicit maps, canonical outputs, and enums. Raw unknown cells and overlapping marginal race/ethnicity cells have an explicit disposition below.
- Row-count reconciliation: PASS — 238,602 main fetal source rows minus 167,882 explicitly excluded rows plus 4,160 computed residual rows equals 74,880 gold rows. The manifest's net `total_filtered: 163722` differs from explicit exclusions by exactly those 4,160 derived rows; this is explained, not unexplained loss.
- Metric stats sanity: PASS — independently recomputed non-NULL counts, NULL counts/shares, minima, maxima and rounded means for all three metrics in all 26 years: 78 metric/year entries agree.
- Read loss: PASS — no read-loss events are recorded; raw response shapes and selected repeated display-copy cells also reconcile directly.

## Row and Join Accounting

- Bronze file/year disposition: PASS — every relevant response is processed or explicitly check-only. The birth module's additional 26 payer responses and unrelated birth-outcome measures belong to other families and do not feed this topic. Request/config files describe the selected source rows; provenance/profiling markdown is not a fact input.
- Filter accounting: PASS — annually exclude 2,297 summary rows, 3,840 race/ethnicity cells outside the platform's mutually exclusive groups, and 320 duplicate all-group totals. No geography row is discarded. Append 160 race_unknown rows.
- Join accounting: PASS — the eight-entry race/ethnicity lookup has unique pair keys and selects 1,280 rows/year from 5,120 non-summary race-cross rows. Its 3,840 other rows are intentional marginal/unknown cells, not lost observations. Remove its 160 duplicate all-group rows after equality checks.
- Denominator join: PASS — both sides have exactly 2,880 distinct `Geography + demographic + mother_age` keys/year after residual creation. All 74,880 left keys match one right key, with no right-only keys or row multiplication.
- Geography lookup: PASS — all 159 county names match the independent county dimension; Georgia is the documented NULL-key state row. All 74,880 output keys resolve; no unexpected geography is admitted.
- Mask joins: PASS — one flag at most per year/place; 328 fetal-death and 97 birth flag keys, 26 shared, 399 in union. Independent expected-key reconstruction confirms that the joins preserve every row and mask exactly the intended cells.
- Summary-check and SES joins: PASS — raw header keys are unique. Independently checked 119,756 summary rows across the inspected files, excluding SES selected-group totals, which need not equal the all-SES total. Both SES bodies have identical 960-key geography/SES grids/year; place totals are unique. All 1,571 positive published SES subgroup rates equal fetal deaths / that subgroup's own deliveries × 1,000. SES stays in bronze under the documented dimension decision.
- Deduplication accounting: PASS — source header keys and constructed one-way keys are unique; duplicate all-group rows are equal to the none request before their explicit exclusion. Final deduplication drops zero observations and has no conflicting value to resolve.
- Aggregation/unpivot accounting: PASS — source is already long. The only added fact observations are 160 race_unknown residuals/year, computed before masking, with no suppressed source counts. Concrete residual recomputation appears in Check 5.

Annual main-source ledger; the matching birth inputs have the same row shape:

| Stage | Rows per year | Rows over 26 years |
|---|---:|---:|
| none response | 161 | 4,186 |
| race-eth response | 7,245 | 188,370 |
| mage response | 1,771 | 46,046 |
| Total decoded | 9,177 | 238,602 |
| Summary rows excluded | -2,297 | -59,722 |
| Other race/ethnicity cells excluded | -3,840 | -99,840 |
| Repeated all-group totals excluded | -320 | -8,320 |
| Source observations retained | 2,720 | 70,720 |
| race_unknown residuals added | +160 | +4,160 |
| Final observations | 2,880 | 74,880 |
| State / county output | 18 / 2,862 | 468 / 74,412 |

Within each year/place, the 18 observations are one overall row, seven known-race rows, one race_unknown row, and nine mother-age rows. Each known race therefore has 160 rows/year; the all demographic has 1,600 rows/year (overall plus nine age groups), and race_unknown has 160.

Actual annual gold and NULL accounting:

| Year | State rows | County rows | Fetal-death NULLs | Denominator NULLs | Rate NULLs |
|---|---:|---:|---:|---:|---:|
| 2000 | 18 | 2,862 | 196 | 398 | 1,507 |
| 2001 | 18 | 2,862 | 126 | 328 | 1,459 |
| 2002 | 18 | 2,862 | 133 | 314 | 1,423 |
| 2003 | 18 | 2,862 | 182 | 370 | 1,503 |
| 2004 | 18 | 2,862 | 161 | 342 | 1,410 |
| 2005 | 18 | 2,862 | 189 | 370 | 1,428 |
| 2006 | 18 | 2,862 | 189 | 391 | 1,461 |
| 2007 | 18 | 2,862 | 217 | 398 | 1,390 |
| 2008 | 18 | 2,862 | 217 | 454 | 1,392 |
| 2009 | 18 | 2,862 | 189 | 398 | 1,393 |
| 2010 | 18 | 2,862 | 56 | 251 | 1,294 |
| 2011 | 18 | 2,862 | 63 | 272 | 1,316 |
| 2012 | 18 | 2,862 | 70 | 279 | 1,317 |
| 2013 | 18 | 2,862 | 7 | 167 | 1,276 |
| 2014 | 18 | 2,862 | 7 | 167 | 1,235 |
| 2015 | 18 | 2,862 | 49 | 209 | 1,319 |
| 2016 | 18 | 2,862 | 35 | 195 | 1,308 |
| 2017 | 18 | 2,862 | 49 | 209 | 1,300 |
| 2018 | 18 | 2,862 | 35 | 195 | 1,270 |
| 2019 | 18 | 2,862 | 49 | 209 | 1,313 |
| 2020 | 18 | 2,862 | 7 | 167 | 1,326 |
| 2021 | 18 | 2,862 | 14 | 174 | 1,268 |
| 2022 | 18 | 2,862 | 7 | 167 | 1,278 |
| 2023 | 18 | 2,862 | 21 | 181 | 1,291 |
| 2024 | 18 | 2,862 | 0 | 160 | 1,307 |
| 2025 | 18 | 2,862 | 28 | 188 | 1,326 |

NULL ledger: fetal-death NULLs = 328 masked place-years × seven races = 2,296. Denominator NULLs = 4,160 residual rows + 399 × seven race rows = 6,953. Rate NULLs = 14,837 source-suppressed rates + 14,576 zero-delivery masks + 4,160 residual rows + 1,537 additional non-NULL rates removed by the race mask = 35,110. All three equal actual Parquet counts.

## Reconciliation Checks

- Artifact freshness: PASS — checksum command passes all 219 profiled fetal files and 271 profiled birth files, with no unanalyzed files. Transform modified at 05:26:37 UTC; reading helpers predate it; gold written at 05:27:03 UTC; manifest, contract and successful validation follow.
- Contract freshness: PASS — current ordered schema, types, geography files, years and recomputed hash agree; no legacy metadata artifact was used.
- Year coverage: PASS — all years 2000–2025, exactly once in each required detail file; request Times, directory years and gold years agree.
- Row preservation: PASS — independent reconstruction yields the same 74,880 unique keys; zero missing or extra rows and zero mismatched metric tuples. Integer metrics/NULLs compare exactly; floating rates compare to numerical tolerance.
- Column coverage: PASS — year comes from request Times; county_fips from geography names; tract_geoid is the documented NULL constant; demographic from explicit race/ethnicity selection or residual; mother_age from explicit age labels or one-way all constants; fetal-death count/rate from their named measures; denominator from Births plus fetal deaths.
- Recode accuracy: PASS — actual raw labels, explicit pair selection and age maps agree with final categories. No fabricated unknown/other default is used.
- Asian-family demographic recodes (§5b): PASS — every year's source independently publishes Asian and Native Hawaiian or Other Pacific Islander. Gold preserves the split asian/pacific_islander convention.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic race groups and the unknown residual; no combined Asian/Pacific Islander rollup or overlapping race-only marginal is served.
- Demographic collision aggregation before dedup (§5): N/A — selected pairs map one-to-one, and residual construction adds a distinct key; no alias collisions exist.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual ordered schema matches the contract on every file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only standard geography FKs, demographic, mother_age and metrics remain.
- Canonical column vocabulary (§16): PASS — domain-appropriate count/rate names and standard keys; education-specific vocabulary is inapplicable.
- Shared categorical utilities applied (§10a): N/A — no grade_level or academic subject column. Demographics use the shared canonical alias path through the race helper.
- Tidy long format (§9): PASS — no year, race or age categories encoded as metric columns.
- FK keys present in dimension tables (§13): PASS — 159/159 county keys and 9/9 demographic keys resolve. Dimension keys are unique; tract has no populated fact keys. No education geography keys apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — mother_age and demographic are independent one-way filters, with all totals documented; headline metric, component units and per-1,000 scale agree with gold.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS — counts stay integral/nonnegative, IDs remain strings, state geography is nulled through shared rules, suppression remains NULL, extreme but possible rates remain unchanged, all filters have dispositions, and validation/NULL checks precede export.

Additional numerical reconciliation: 41,307 published rates with positive denominators reproduce as fetal deaths × 1,000 / deliveries before race masking. Removing 1,537 newly masked rates leaves exactly 39,770 non-NULL gold rates. Final rates range from 0 to 157.89473684210526; fetal-death counts range from 0 to 1,296; delivery counts range from 0 to 152,096.

## Spot Checks

Source paths below are relative to the two exact shared bronze directories listed above; gold keys identify rows inside the matching year/detail file.

### Check 1: Earliest-year overall observation

- Bronze: `dtt_fetaldeath/2000/fetaldeath_2000_none.json.gz`, Georgia = 1,158 fetal deaths and 8.677797428134648; matching `dtt_birth/2000/birth_2000_none.json.gz` = 132,286 births.
- Transform path: `build_fd_year`, `build_year`, `check_rates`, `finish_year` (transform lines 423–540 and 622–630).
- Gold: `year=2000/states.parquet`, demographic=all, mother_age=all: count 1,158, denominator 133,444, rate 8.677797428134648. Recompute 1,158 × 1,000 / (132,286 + 1,158).
- Result: MATCH — preserved source counts/rate with the correct derived denominator.

### Check 2: Latest-year county observation

- Bronze: `dtt_fetaldeath/2025/fetaldeath_2025_none.json.gz`, Fulton = 80 and 7.26480203414457; matching birth file = 10,932.
- Transform path: `build_year` and `rt.attach_geography` (transform lines 501–540 and 647–648).
- Gold: `year=2025/counties.parquet`, county_fips=13121, demographic=all, mother_age=all: 80, denominator 11,012, rate 7.26480203414457.
- Result: MATCH — preserved; county dimension lookup matches Fulton.

### Check 3: Mother-age breakdown

- Bronze: `dtt_fetaldeath/2024/fetaldeath_2024_mage.json.gz`, Georgia, 15 - 17 = 15 fetal deaths and 9.535918626827717; matching birth mage row = 1,558.
- Transform path: `bh.build_one_way_year` through `build_fd_year` and `build_year`; explicit `bh.mother_age_rows` map (transform lines 433–442 and 512–540).
- Gold: `year=2024/states.parquet`, demographic=all, mother_age=15_17: 15, denominator 1,573, rate 9.535918626827717.
- Result: MATCH — relabelled without crossing age with race.

### Check 4: Published rate suppression retained

- Bronze: `dtt_fetaldeath/2000/fetaldeath_2000_none.json.gz`, Appling = 3 fetal deaths and rate code -5; matching births = 278.
- Transform path: `rt.decode_file` via `build_fd_year`, denominator join in `build_year`, and code removal in `finish_year`.
- Gold: `year=2000/counties.parquet`, county_fips=13001, demographic=all, mother_age=all: count 3, denominator 281, rate NULL.
- Result: MATCH — count preserved and withheld rate never reconstructed.

### Check 5: Residual formula and race selection

- Bronze: `dtt_fetaldeath/2024/fetaldeath_2024_race-eth.json.gz`, Georgia: total 906; Hispanic 144; non-Hispanic white 266, black 431, Asian 33, Native American 1, Pacific Islander 2, multiracial 14.
- Transform path: `bh.build_one_way_year` calls `rt.race_eth_rows` and `bh.add_race_unknown` through `build_fd_year` (transform lines 433–442).
- Gold: `year=2024/states.parquet`, demographic=race_unknown, mother_age=all: count 15, denominator/rate NULL.
- Recompute: 906 − (144 + 266 + 431 + 33 + 1 + 2 + 14) = 15; raw unknown ethnicity 3 plus non-Hispanic unknown race 12 gives the same 15.
- Result: MATCH — valid aggregation/residual without undoing source count suppression.

### Check 6: Intentionally filtered overlapping rows

- Bronze: the same 2024 race-eth file contains Georgia, White, All Ethnicities = 374; White, Not Hispanic = 266. Its none file also contains County Summary = 906, matching Georgia = 906.
- Transform path: pair selection in `rt.race_eth_rows` through `build_fd_year`; `bh.read_breakdown` checks/removes summary rows.
- Gold: demographic=white has 266 fetal deaths, not 374; no second white marginal or County Summary geography is served. The 159 counties' all-group counts sum to 906.
- Result: MATCH — the overlapping marginal and summary are validly filtered, with their contents accounted for.

### Check 7: Birth-only race mask preserves fetal deaths

- Bronze: `dtt_fetaldeath/2009/fetaldeath_2009_race-eth.json.gz`, Ben Hill, non-Hispanic black = 5 fetal deaths and rate 86.20689655172414; matching births = 53. Overall fetal deaths = 5, unknown = 0; overall births = 296, known-race births = 148, unknown births = 148.
- Transform path: denominator construction gives 58; `race_unknown_shares` and `mask_race` (transform lines 698–779) apply the two-event rule.
- Gold: `year=2009/counties.parquet`, county_fips=13017, demographic=black, mother_age=all: fetal deaths 5, denominator/rate NULL.
- Recompute: fetal unknown share 0/5 = 0%; live-birth unknown share 148/296 = 50% > 20%. Only denominator/rate require masking.
- Result: MATCH — correct separate treatment of the two events.

### Check 8: Undefined zero-delivery rate

- Bronze: `dtt_fetaldeath/2024/fetaldeath_2024_mage.json.gz` and matching birth mage file, Appling, 10 - 14: zero fetal deaths and births; source shows rate zero.
- Transform path: `mask_no_deliveries` (transform lines 469–498).
- Gold: `year=2024/counties.parquet`, county_fips=13001, demographic=all, mother_age=10_14: both counts 0, rate NULL.
- Result: MATCH — source zero counts preserved, undefined rate correctly NULLed, row retained.

### Check 9: Gestation-series boundary retained

- Bronze: Georgia none responses for 2007 and 2008: fetal deaths 1,292 / 1,088, matching births 150,804 / 146,464, source rates 8.494634967389016 / 7.3736716547386685.
- Transform path: ordinary year path plus `BREAK_PINS` checked by `facts` before the race mask (transform lines 283–286 and 912–916).
- Gold: matching `year=2007/states.parquet` and `year=2008/states.parquet` overall rows keep the same counts/rates and denominators 152,096 / 147,552.
- Result: MATCH — no synthetic smoothing, rebasing or reassignment across the documented series boundary.

## Notes

- Recomputed source-to-gold results are an audit of the recorded bronze, not a re-extraction or certification of the publisher's underlying records.
- The source has four request shapes, rather than separate chronological schemas; all four were inspected throughout 2000–2025. There is no wide-to-long expansion; residual creation supplies the required concrete aggregate trace.
- The ordinary source rows and residuals are fully accounted for. Race masks intentionally make some county sums incomplete; the contract describes that limit and pooling guidance restricts race calculations to rows carrying denominators.
- No transform, shared helper, contract, bronze, gold, or validation artifact was modified or regenerated.
