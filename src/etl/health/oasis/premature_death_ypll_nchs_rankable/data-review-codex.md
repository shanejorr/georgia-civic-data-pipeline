# Data Review: premature_death_ypll_nchs_rankable

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 2,288,000 gold rows and their three metrics match an independent reconstruction from bronze, but the transform emits a pooled-rate declaration that makes the current consumer calculate the per-100,000 headline metric 100,000 times too small and permits reconstruction of withheld rates.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including contract-driven aggregation semantics.
- Artifact freshness: FRESH — both shared bronze directories passed their complete checksum/inventory gates; current transform and shared helpers predate the manifest; validation follows the manifest and passes.
- Coverage: independently read all 312 relevant mortality responses and 52 age-specific population responses, one gzipped JSON response at a time. Independently reconstruct every expected key and metric, including both residuals and both masks; compare against projected, year-restricted lazy Parquet scans. Zero missing keys, unexpected keys, duplicate keys, or metric mismatches.
- Independently execute all 28 contract SQL checks against current Parquet: all pass. These checks do not test the pooled-rate consumer against its declaration, so they do not detect the required fix.

## Files Reviewed

- Transform: `src/etl/health/oasis/premature_death_ypll_nchs_rankable/transform.py`.
- Shared transformation/decoding: `src/etl/health/oasis/_ypll.py`, `_rate_topic.py`, `_dtt.py`; the cause map imported from `src/etl/health/oasis/deaths_by_cause_nchs_rankable/transform.py`.
- Contract: `contracts/health/premature_death_ypll_nchs_rankable.odcs.yaml`.
- Bronze mortality: `data/bronze/health/oasis/dtt_mortality/{2000..2025}/mortality_{year}_nchs_c01_none.json.gz`, `mortality_{year}_nchs_c01_sex.json.gz`, and `mortality_{year}_nchs_c{01..10}_race-eth.json.gz`, with their corresponding `.request.json` files and cached page/configuration files.
- Bronze population: `data/bronze/health/oasis/dtt_population/{2000..2025}/population_{year}_{age-sex,age-race-eth}.json.gz`, with requests and configuration.
- Gold: all 52 `data/gold/health/premature_death_ypll_nchs_rankable/year={2000..2025}/{states,counties}.parquet` files.
- Manifest: `data/gold/health/premature_death_ypll_nchs_rankable/_transform_manifest.json`.
- Validation report: `data/gold/health/premature_death_ypll_nchs_rankable/_validation.json`.
- Consumers: `src/utils/contract_emitter.py`, `src/utils/contract_reader.py`, `src/api/registry.py`, `src/mcp/tools.py`, and `src/datatalk/pooled.py`.
- Supporting docs: both bronze directories' `bronze-data-structure.md`; `docs/codex-review-contract.md`; `docs/contract-creation.md`; relevant OASIS decisions in `docs/health-data-sources.md`; repository and ETL/domain instructions; cleaning standards and checklist; bronze, transform, review, fix, and pipeline skill instructions.
- Independence: no existing topic review report was read before deriving these findings.

## Contract Verification

- Schema/parquet column match: PASS — all 52 files match the eight authored columns, in order: `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, `ypll_rate_per_100k`, `num_ypll_75`, `num_population_under_75`.
- Column roles and grain: PASS — year, county/tract FKs, demographic FK, cause categorical, then three metrics; unique natural grain `(year, county_fips, tract_geoid, demographic, cause)` with nullable state geography.
- Metric units and derived quality checks: PASS — rate is `rate_per_population`, preserving the source's per-100,000 scale; YPLL and population use `count`. Half-year YPLL is correctly Float64 under the health-domain exception. No Poisson `metric_component` is assigned to lost years.
- Categorical enums: PASS — 11 demographics and 50 causes exactly match actual gold. Every authored source-cause mapping preserves the source meaning.
- Detail levels and layout metadata: PASS — counties/states, default counties, year partitioning, local/S3 layout, available years and 2000–2025 range agree with gold. Each year has 87,450 county and 550 state rows.
- Foreign-key descriptors: PASS — county, tract, demographic point to their respective global dimensions; 159 populated county codes and all 11 demographics resolve; tract is always NULL.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed hash `4c3d7f1253b3def3fcb4b061eb394ec567a357ba751ccc30ebee90555e27eac4` matches the contract. The authored column specification also matches current physical types.
- Pooled-rate declaration: FAIL — its declared numerator/denominator are unscaled, while the metric equals their ratio multiplied by 100,000. The current consumer has no multiplier and does not require the source rate to be non-NULL. See Fix 1.

## Validator Verification

- `_validation.json` fresh + passing: PASS — validation `2026-10-30T05:57:00.117740+00:00`, after manifest `2026-10-30T05:56:59.226397+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 check results pass, zero fail, zero warnings. Independent in-memory DuckDB execution also passed every one of the 28 authored/derived SQL assertions; independent duplicate-grain count is zero.
- Validator warnings explained: N/A — none.
- §15b quality-check coverage (cross-column invariants authored): PASS for stored data — rate formula including the 100,000 multiplier, half-years, zero/no-population handling, residual rate NULLs, population presence/repetition, cause/race/sex/county sums, race masks in both directions, full grid, NULL tract, year bounds, and pre-2020 COVID zeros are enforced. Checks against source deaths run in `_ypll` because deaths are intentionally absent from this table. Contract-to-consumer pooling equivalence remains unenforced and fails independently.

## Manifest Verification

- Files processed coverage: PASS — all 312 scoped mortality response basenames match `files_processed` exactly, with correct year, breakdown and raw row count. The additional 52 population inputs are code-selected and accounted for by `notes.derived_rows[year].population_rows_read` (173,558 per year), rather than listed in `files_processed`.
- Categorical and recode coverage: PASS — no unmapped values. Source mapping produces the 49 published cause codes; `all_other_causes`, the additional gold value, is explicitly generated afterward and accounted for in `notes.derived_rows`. Demographic mapping covers all 11 output values. Actual source distinct labels include separate Asian and Native Hawaiian/Other Pacific Islander groups in every year.
- Row-count reconciliation: PASS — 12,160,330 mortality source rows reconcile to 2,288,000 gold rows after explicit filtering and 249,600 residual rows. The manifest's net `filtered` count differs from gross `filtered_explicit` by the documented derived rows, not unexplained loss.
- Metric stats sanity: PASS — independent per-year non-null counts, NULL counts, minima, maxima and means match all three manifest metric summaries to their recorded precision. Rate maximum 80,841.12149532711 is source-backed; years lost can exceed resident counts, so this is a legitimate per-population rate, not an invalid proportion.
- Read loss: PASS — no recorded read-loss events; independent raw `values` lengths equal header rows times requested measures in all 364 responses, and every request identifies its expected single calendar year.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all years 2000–2025 have identical structural coverage. The shared mortality inventory has 1,508 responses: this topic uses the 312 NCHS none/race-eth/sex responses; other cause lists, SES and age requests remain inputs for other families or are explicitly out of scope. Population has 130 responses: the 52 age-specific responses supply the denominator; the other 78 all-age responses are not needed. Requests and config are provenance/decoding inputs, not observations.
- Filter accounting: PASS — per year remove 185,465 summary rows, 188,160 race/ethnicity cross-cells outside the mutually exclusive platform groups, and 15,680 duplicate all-group rows. Non-county geography exclusions: zero. The independent audit verified each removed breakdown total equals the retained none-response counterpart for all three decoded measures.
- Join accounting: PASS — race/ethnicity selection uses eight unique label pairs including the duplicate all-group row, subsequently removed; no matching pair multiplies a source row. Population has exactly 1,600 unique `(place, demographic)` keys per year, each summed from exactly 17 under-75 age cells; all 80,000 non-unknown-race gold rows per year match one denominator. The 8,000 unknown-race rows intentionally have none. No other unmatched population keys; no multiplication. County mapping is one-to-one for 159 counties plus the state. Independently recomputed death shares identify exactly the manifest's 52 unique masked county-years, so the quality-mask join is many-to-one and preserves every row.
- Deduplication accounting: PASS — zero duplicate source keys after deliberate removal of redundant total rows; zero after adding residuals or in final gold. The collision guard precedes deduplication; its largest-YPLL tie-break is a no-op on these inputs.
- Aggregation/unpivot accounting: PASS — independently sum all 17 population age bins, calculate every unknown-race and residual-cause YPLL, and compare every resulting metric. This is JSON cell decoding plus residual generation, not a wide demographic-column unpivot. Concrete recomputations appear below.

Per-year mortality ledger, verified for every year, with `{year}` ranging from 2000 through 2025:

| Response pattern | Files/year | Read rows/file | Summary rows/file | Other excluded/file | Retained/file |
| --- | ---: | ---: | ---: | ---: | ---: |
| `mortality_{year}_nchs_c01_none.json.gz` | 1 | 8,050 | 210 | 0 | 7,840 |
| `mortality_{year}_nchs_c01_sex.json.gz` | 1 | 32,200 | 8,680 | 7,840 duplicate all | 15,680 |
| `mortality_{year}_nchs_c{01..09}_race-eth.json.gz` | 9 | 43,470 | 17,870 | 19,200 non-platform + 800 duplicate all | 5,600 |
| `mortality_{year}_nchs_c10_race-eth.json.gz` | 1 | 36,225 | 15,745 | 15,360 non-platform + 640 duplicate all | 4,480 |
| Total | 12 | 467,705 | 185,465 | 203,840 | 78,400 |

Add 7,840 unknown-race rows and 1,760 residual-cause rows: **88,000 rows/year**. Across 26 years: 2,038,400 retained published observations + 203,840 unknown-race rows + 45,760 residual-cause rows = **2,288,000**.

Population ledger per year: age-sex reads 14,168 rows, excludes 4,088 summary rows, leaving 10,080 detailed cells; age-race-eth reads 159,390, excludes 51,870 summaries, leaving 107,520 cells. Select under-75 ages and the intended demographic pairs, aggregate 17 cells per output key, compare duplicate all-group populations between responses, and retain 1,600 denominator keys. The independent reconstruction checked the 17-cell count and duplicate-total agreement for every year.

Race-quality masking preserves rows and population: 7, 9, 6, 10, 7, 5 and 8 county-years in 2000–2006 respectively; none afterward. It NULLs 18,200 YPLL values and 16,456 previously populated rates. The separate no-population rule NULLs 32,470 rates. Source rate codes are exactly `-5`: 229,634; `-2`: 17; `-3`: 2. There are 1,776,277 published rates before the race mask and 1,759,821 afterward, agreeing with the manifest and gold.

## Reconciliation Checks

- Artifact freshness: PASS — all 3,027 mortality and 271 population checksum entries match; no unanalyzed files. Source files/current helpers predate the completed transformation. Every expected output partition exists, with no unexpected Parquet files.
- Contract freshness: PASS — current authored columns, Parquet, layout, identity and schema hash agree; no `_metadata.json` dependency. Current metadata has the semantic defect in Fix 1, not a staleness issue.
- Year coverage: PASS — every source and gold year 2000–2025 accounted for; no year offset or fabricated year.
- Row preservation: PASS — complete key-set equality and zero duplicate keys for all 26 independently reconstructed annual outputs.
- Column coverage: PASS — year from request `Times`; county FIPS from cached geography configuration checked against the county dimension; tract NULL by domain rule; demographic from the explicit race/ethnicity pairs or sex; cause from the 49-entry strict source map plus the residual constant; YPLL/rate from source cells; population from the 17 age-bin sum. Death measures belong to the sibling family and are check-only here; significance flags and computable percentages are deliberately excluded. Population's age field is consumed in the denominator calculation, not silently lost.
- Recode accuracy: PASS — all 49 cause-label mappings checked; no fallback categories or source values silently passed through. Negative source cell codes become NULL and raw JSON nulls become real zero.
- Asian-family demographic recodes (§5b): PASS — the source separately publishes Asian and Native Hawaiian/Other Pacific Islander throughout the input years; keeping `asian` and `pacific_islander` is correct.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic groups and the unknown residual; no combined Asian/Pacific Islander row or overlapping race-only aggregate is emitted. Gender is a separate breakdown.
- Demographic collision aggregation before dedup (§5): N/A — selected source labels have no canonical-key collisions. Residual aggregation precedes guarded deduplication.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — checked every Parquet schema.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — eight-column schema contains only keys, categorical and metrics. County FIPS and the intentionally NULL tract GEOID are the health-domain FKs.
- Canonical column vocabulary (§16): PASS — canonical `num_*` counts and population-scaled rate name; no prohibited education-specific names apply.
- Shared categorical utilities applied (§10a): N/A — no grade or subject columns. Demographic normalization uses the shared normalizer.
- Tidy long format (§9): PASS — year, demographic and cause are row fields, not separate metric columns.
- FK keys present in dimension tables (§13): PASS — independently checked unique dimension keys and zero unmatched county/demographic keys. Tracts have no populated values; school composite keys do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — row grain/filter/FK declarations are correct, but the declared pooled formula is inconsistent with the rate scale and allows a withheld source rate to be reconstructed. See Fix 1.
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL only for Fix 1. IDs retain their five-character string representation; year Int32, population Int64, rates and half-years Float64; shared geography nulling is used; all files are nonempty. Source extreme rates and valid half-years are preserved. Checks, masks, and final manifest stats occur before export; generic validation runs after contract emission.

## Spot Checks

### Check 1: Earliest-year state total and real zero

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_nchs_c01_none.json.gz`, headers `Georgia / All NCHS Rankable Causes`: YPLL 644,476.5, rate 8,183.323543461318. `Georgia / COVID-19` has raw YPLL null and rate 0.
- Transform path: `main()` lines 660–661 -> `_ypll.build_gold/build_year/finish_year`; `_dtt.decode_cell` turns raw null into zero. Age-specific population supplies 7,875,486.
- Gold: `year=2000/states.parquet`, `demographic=all`: all-cause values match exactly; COVID YPLL and rate are both 0, with the same population.
- Result: MATCH — both state rows preserved with correct source semantics.

### Check 2: Population aggregation and latest-era published rate

- Bronze: `data/bronze/health/oasis/dtt_population/2024/population_2024_age-sex.json.gz`, Georgia/All Sexes, under-75 bins: 120711 + 519485 + 688813 + 720672 + 454104 + 308256 + 800014 + 767835 + 773194 + 753178 + 735731 + 684578 + 707696 + 678913 + 671627 + 590755 + 479047 = 10,454,609. Mortality `2024/mortality_2024_nchs_c01_none.json.gz` publishes Georgia all-cause YPLL 811,127 and rate 7,758.558928411383.
- Transform path: `_ypll._under_75_rows/read_population_under_75`, then population join and `check_ypll_rate`, reached through `transform.py:661`.
- Gold: `year=2024/states.parquet`, all/all: `(YPLL, population, rate) = (811127, 10454609, 7758.558928411383)`. Recomputed rate = 811127 × 100000 / 10454609, identical. Fulton all/all also matches `(68503.5, 1028058, 6663.38864149688)` in `year=2024/counties.parquet`.
- Result: MATCH — age rows correctly aggregate; denominator lookup does not multiply or lose observations.

### Check 3: Residual-cause and unknown-race formulas

- Bronze: all 2024 NCHS none/race-eth batches. Georgia/all total is 811,127; the 48 cause categories sum to 679,983.5; the seven platform race groups' all-cause YPLL sum to 809,953.
- Transform path: `_rate_topic.add_race_unknown` and `add_residual_cause` within `_ypll.build_year`, reached through `transform.py:661`.
- Gold: Georgia `all_other_causes/all` YPLL = 811127 − 679983.5 = **131143.5**, rate NULL, population 10,454,609. Georgia `all/race_unknown` YPLL = 811127 − 809953 = **1174**, rate and population NULL. Independently recomputed these two formulas for every place, year, and applicable group/cause.
- Result: MATCH — documented derived observations, not duplicated source totals.

### Check 4: Suppressed rate remains NULL in stored gold

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_nchs_c01_none.json.gz`, `Georgia / Shigellosis and Amebiasis`: Deaths 1, YPLL 30.5, rate code **-5**.
- Transform path: source-code decoding and `_ypll.finish_year`, reached through `transform.py:661`; no rate imputation.
- Gold: `year=2000/states.parquet`, all/shigellosis_and_amebiasis: YPLL 30.5, rate NULL, population 7,875,486.
- Result: MATCH for stored data. Applying the contract's pooled declaration to this same row returns a non-NULL value despite the withheld source rate; see Check 8 and Fix 1.

### Check 5: Race/ethnicity convention and negative disposition

- Bronze: `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_nchs_c01_race-eth.json.gz`, Georgia/all causes. Asian/Not Hispanic YPLL 14,039.5; Native Hawaiian or Other Pacific Islander/Not Hispanic 663.5. Black/All Ethnicities has 348,338; Black/Not Hispanic has 336,219.5. The Selected Races Total/All Ethnicities row repeats YPLL 811,127.
- Transform path: `_rate_topic.race_eth_rows` selects the disjoint platform pairs, using shared demographic normalization; `_read_breakdown` excludes summary rows. Reached through `transform.py:661`.
- Gold: state/all-cause `asian=14039.5`, `pacific_islander=663.5`, `black=336219.5`. The Black/All Ethnicities row is deliberately excluded to avoid overlap with Hispanic, and Selected Races Total does not create another all row.
- Result: MATCH — split Asian/PI semantics and intentional filter disposition verified.

### Check 6: Early-year race-quality mask

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_nchs_c01_race-eth.json.gz`, Early/White/All NCHS Rankable Causes/Not Hispanic: YPLL 345 and rate 6,322.155030236394. The same year's none/race batches give Early all-cause deaths 131, known-group deaths 103: unknown share `(131−103)/131 = 21.374%`.
- Transform path: `_ypll.death_unknown_shares`, then `transform.py:668` -> `_ypll.mask_unknown_race`.
- Gold: `year=2000/counties.parquet`, county `13099`, white/all: YPLL and rate NULL, population 5,457 preserved. All seven known race groups are masked on every cause of that county-year.
- Result: MATCH — mask is measured on deaths, not lost years, and does not delete rows.

### Check 7: Latest-year coverage

- Bronze: `data/bronze/health/oasis/dtt_mortality/2025/mortality_2025_nchs_c01_none.json.gz`, Georgia/all causes: YPLL 781,334.5 and rate 7,431.878564300175; 2025 population age inputs sum to 10,513,284.
- Transform path: `transform.py:660–661`, same decoder and annual builder as earlier years.
- Gold: `year=2025/states.parquet`, all/all: the identical three values. Residual cause independently equals `781334.5 − 654504 = 126830.5`.
- Result: MATCH — latest source year is fully represented.

### Check 8: Contract-driven pooled formula against current gold

- Bronze: the 2024 Georgia total in Check 2 proves the published rate is per 100,000, not a plain fraction.
- Transform path: `transform.py:645–646` emits `pooled_rates=[{column: ypll_rate_per_100k, numerator: num_ypll_75, denominator: num_population_under_75}]`. `src/utils/contract_emitter.py:_build_pooled_rates` and `src/api/registry.py:PooledRate` define this as numerator/denominator with no multiplier. `src/mcp/tools.py:1803–1816` implements exactly `SUM(num)/SUM(den)` over non-NULL parts; Data Talk uses that aggregate.
- Gold: evaluating the consumer formula read-only against Georgia 2024 all/all yields **0.07758558928411383**, whereas the stored, source-backed headline rate is **7758.558928411383**: 100,000-fold difference. For the withheld 2000 shigellosis row, the formula returns **0.000003872776867357774** even though the stored rate is NULL (and multiplying it back to per-100,000 would still reconstruct the withheld rate).
- Result: MISMATCH — demonstrated by executing the consumer's formula against actual Parquet; no deployed service call was made.

## Required Fixes

### Fix 1: Stop declaring unsupported YPLL pooling semantics

- **Severity**: HIGH
- **Issue**: The emitted `pooled_rates` declaration promises that the per-100,000 YPLL metric equals an unscaled numerator/denominator ratio. Current consumers use that ratio literally, generating a result 100,000 times too small under the headline metric's name. The declaration also admits rows whose published rate is withheld, because YPLL and population remain populated; the usage prose explicitly recommends that eligibility rule. Thus the contract can manufacture non-NULL rates where gold deliberately preserves source suppression.
- **Evidence**: Bronze `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_nchs_c01_none.json.gz`, Georgia/all causes, publishes YPLL 811127 and rate 7758.558928411383. Actual gold `data/gold/health/premature_death_ypll_nchs_rankable/year=2024/states.parquet` preserves these and population 10454609. The transform's declaration reaches the plain `SUM(num_ypll_75)/SUM(num_population_under_75)` expression in `src/mcp/tools.py:1803–1816`, which returns 0.07758558928411383 on that row. Separately, bronze Georgia 2000 shigellosis has one death and rate -5; actual gold rate is NULL, YPLL 30.5 and population 7875486, but the same expression returns a non-NULL ratio. Both discrepancies were reproduced with read-only queries against actual gold. The contract's row-level formula check includes the 100000 multiplier; its consumer declaration does not.
- **Location**: `src/etl/health/oasis/premature_death_ypll_nchs_rankable/transform.py:645–646`; related pooling promises and row eligibility at lines 417–426 and in the rate-column description.
- **Suggested fix**: With the current consumer contract, stop emitting this unsupported `pooled_rates` declaration and remove the corresponding claims that it supplies a correctly scaled rate or may pool every row with non-NULL YPLL. Preserve published gold rates, YPLL, population, and the deliberate absence of Poisson metric components. Re-enabling this capability requires a shared pooling representation/consumer that explicitly supports the 100000 multiplier and excludes rows with withheld source rates; that shared change is outside this report-only audit. Do not change the published metric's scale or the real population denominator to accommodate the existing ratio-only consumer. Re-run the transform and generic validation after correcting the authored metadata, and verify that consumers cannot produce the two incorrect results above.

## Notes

- No transform, contract, utility, bronze, gold, or validation output was modified. Only this review report was written.
- Full value reconciliation used an independent raw-JSON/request parser and explicit demographic/age rules, rather than calling the transform's output-building functions. Gold was scanned lazily with column projection and explicit year paths; only one year's projected rows were materialized at a time. Gzipped JSON has no Parquet-style scan pushdown, so each response was decoded separately and immediately reduced to needed cells.
- Missing population entries in `files_processed` and the residual's absence from the source cause-map output list are explained by the existing code and manifest notes; both were independently traced and do not establish data loss or a separate required fix.
- This review establishes fidelity to the locally cached DPH source and the current consumer implementation. It does not independently validate DPH's death certification, race ascertainment, population estimation, or upstream revisions. No health topic approval or publication was performed.
- Data/documentation attribution: Georgia Civic Data (georgiacivicdata.org), CC BY 4.0; original mortality and population source: Georgia Department of Public Health, OASIS.
