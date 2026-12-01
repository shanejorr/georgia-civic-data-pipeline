# Data Review: deaths_by_cause_nchs_rankable

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: An independent reconstruction from all 312 mortality responses and 78 population responses matches every natural key and all four metrics in all 2,288,000 current gold rows. No required transformation fixes were found.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze inventories pass the checksum gate; the topic transform predates the manifest; validation follows the manifest and passes. Current relevant shared-helper behavior was also checked.
- Method: Read raw request/response JSON directly and independently reconstruct the expected rows, source-cell decoding, demographic selection, two residuals, population attachment, and masks. Compare expected and actual data with a full, NULL-equal, one-to-one join on the five contract grain columns. All four metrics match exactly, including NULL positions; no floating-point tolerance was needed for this source-to-gold comparison.
- Resource use: Gold was scanned lazily with column projection and year partition selection; only one year's 88,000 rows was collected for each full comparison. Other queries collected aggregates, distinct values, or filtered records. Gzipped nested JSON responses require decompression and parsing; each response was read separately and only the needed headers and measures retained. No combined bronze or gold dataset was eagerly loaded.
- Independence: No existing Claude, Codex, or Kimi review report was read. Only this report was written; no transform, contract, validator output, bronze, or gold file was changed.

## Files Reviewed

- Transform: `src/etl/health/oasis/deaths_by_cause_nchs_rankable/transform.py`
- Contract: `contracts/health/deaths_by_cause_nchs_rankable.odcs.yaml`
- Bronze directories: `data/bronze/health/oasis/dtt_mortality/` and `data/bronze/health/oasis/dtt_population/`, resolved from this topic's explicit `bronze:` entry in `topic-status.yaml`.
- Mortality inputs: for every year 2000–2025, `{year}/mortality_{year}_nchs_c01_none.json.gz`, `{year}/mortality_{year}_nchs_c01_sex.json.gz`, and `{year}/mortality_{year}_nchs_c01_race-eth.json.gz` through `c10_race-eth.json.gz`, with their exact `.request.json` sidecars. All 312 responses were inspected directly.
- Population inputs: for every year 2000–2025, `{year}/population_{year}_{none,race-eth,sex}.json.gz`, with their request sidecars. All 78 responses were inspected directly.
- Gold: all 52 files at `data/gold/health/deaths_by_cause_nchs_rankable/year={2000..2025}/{counties,states}.parquet`.
- Manifest: `data/gold/health/deaths_by_cause_nchs_rankable/_transform_manifest.json`
- Validation report: `data/gold/health/deaths_by_cause_nchs_rankable/_validation.json`
- Shared implementation: `src/etl/health/oasis/_rate_topic.py`, `_dtt.py`, and the functions this transform uses from `_hospital.py`; relevant schema-emission and hashing logic in `src/utils/contract_emitter.py`.
- Dimensions: `data/gold/_dimensions/counties.parquet` and `data/gold/_dimensions/demographics.parquet`; tract FK is always NULL.
- Supporting docs: root `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, OASIS mortality entry A1 in `docs/health-data-sources.md`, both shared `bronze-data-structure.md` reports, and the required cleaning, profiling, transform, review, fix-loop, and pipeline skill instructions/checklist.

## Contract Verification

- Schema/parquet column match: PASS — all 52 Parquet footers have the exact nine contract columns, in order: `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, `age_adjusted_death_rate_per_100k`, `death_rate_per_100k`, `num_deaths`, `num_population`.
- Column roles and grain: PASS — `year` is Int32; geography, demographic, and cause are strings; both rates are Float64; deaths and population are Int64. The grain is `(year, county_fips, tract_geoid, demographic, cause)`. Required year, demographic, and cause are populated; geography NULLs distinguish state rows correctly.
- Metric units and derived quality checks: PASS — both rates use `rate_per_population` and retain the per-100,000 scale; both counts use `count`. Exactly one key metric is declared, the age-adjusted rate. Deaths/population are correctly not tagged as components of an age-adjusted rate. Crude-rate pooling and repeated population across causes are declared separately.
- Categorical enums: PASS — actual gold exactly matches 50 cause values and 11 demographic values in the contract. The 49 mapped source cause values plus the explicitly derived `all_other_causes` account for the cause enum.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`, year partitioning, 2000–2025 coverage without gaps, and the contract path template agree with actual files. There are 87,450 county rows and 550 state rows per year; no empty or extra Parquet files.
- Foreign-key descriptors: PASS — county, tract, and demographic descriptors target their global dimensions. Every populated county and demographic key resolves; the tract key is always NULL. No school/composite school FK applies.
- Schema hash/version consistency: PASS — version `1.0.0`; independently recomputed schema hash is `bc57cdc8648a8c2ecfecb056f01c13b160292dee2eed75281286da243fc44694`, exactly the contract value. Authored types, key shape, cause map, actual schema, and declared units agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-30T05:37:14.029422+00:00`; validation `2026-10-30T05:37:14.855059+00:00`; `passed: true`, 22 passing checks, zero failures, zero warnings.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — the stored run reports all 52 schemas matching, unique grain, all 29 contract quality checks passing, all populated FKs resolving, canonical vocabulary, correct types/geography nulling, and no suppression-marker strings.
- Validator warnings explained: N/A — no warnings. Independent metric-stat reconciliation also found no discrepancy.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover crude-rate arithmetic, 1–4-death rate withholding, zero-death rates, no rates on zero population, NULL-only residual/unknown rates, population presence/repetition, cause/race/sex partitions, population partitions, county/state reconciliation, bounds where race masking prevents exact county sums, the race mask in both directions, full annual grid, pre-2020 COVID counts, NULL tracts, and year bounds. Masked deaths are explicitly excluded where an equality cannot be asserted.
- This audit read the stored generic validator output; it did not rerun the validator, which would overwrite a file outside the permitted report.

## Manifest Verification

- Files processed coverage: PASS — all 312 current NCHS mortality response names and their actual decoded row counts match `files_processed`, with exactly 12 responses per year. The manifest's `derived_rows` note records 8,050 population input rows per year; direct inspection verified all three population response files per year and their use. Population responses are auxiliary inputs, not extra death observations.
- Categorical and recode coverage: PASS — both recorded mappings have `unmapped_count: 0`. All 49 source cause labels were observed and the literal transform map equals the manifest map. The seven mutually exclusive race/ethnicity pairs, all, male/female, and derived race_unknown produce exactly the contract/gold vocabulary. The residual cause is explicitly constructed after source recoding, explaining its absence from the source-map output list.
- Row-count reconciliation: PASS — 12,160,330 decoded mortality rows, 10,121,930 explicit source-row exclusions, and 249,600 derived rows give 2,288,000 gold rows. The manifest's net `total_filtered: 9,872,330` is bronze minus gold; its larger explicit-filter count is correct because residual rows are added afterward.
- Metric stats sanity: PASS — independently recomputed count, NULL count, minimum, maximum, and rounded mean for every metric/year match the manifest. No negative gold metric occurs. No unexplained read-loss events are present.

| Metric | Gold NULLs | Minimum | Maximum |
| --- | ---: | ---: | ---: |
| age_adjusted_death_rate_per_100k | 525,669 | 0 | 7,871.9821915 |
| death_rate_per_100k | 525,631 | 0 | 4,081.6326531 |
| num_deaths | 18,200 | 0 | 112,353 |
| num_population | 208,000 | 0 | 11,302,748 |

The 208,000 population NULLs are exactly race_unknown's 160 places × 50 causes × 26 years. Death-count NULLs are exactly the authorized race mask: 52 county-years × 7 groups × 50 causes = 18,200. Large age-adjusted rates are source-backed small-group observations and documented, rather than impossible values on a bounded scale.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the following ledger was independently reproduced for every year. Other mortality cause lists feed sibling topics; SES is excluded by the domain decision; age files are retained bronze inputs from the dropped life-table work. Population age files are likewise outside this topic. Request sidecars/configuration supply interpretation rather than observations. The checksum gate accounts for the complete shared inventories, including those out-of-scope inputs.
- Filter accounting: PASS — source summaries, overlapping race/ethnicity cells outside the platform partition, and checked duplicate totals explain every excluded death row. No valid in-scope key is lost. Every geography in the selected inputs is Georgia or one of 159 counties, so geography exclusion removes zero rows.
- Join accounting: PASS — the race selector has eight unique `(Race, Ethnicity)` pairs, including the cross-check all pair. The remaining race cells have an explicit non-gold disposition. Each population year has exactly 1,600 unique `(Geography, demographic)` rows after selection, with no coded population cells or duplicate right keys. Its left join preserves 88,000 death rows: 80,000 rows match a population, and the 8,000 race_unknown rows intentionally do not. No other population key is unmatched. County-name/FIPS mapping covers all 159 counties and agrees with the dimension; dimension keys are unique. The race-mask join uses one flag per affected county-year and preserves the row count.
- Deduplication accounting: PASS — source selection has 78,400 unique retained keys per year; both residual stages also produce unique keys. Full expected/actual joins validate one-to-one natural-key cardinality for all 26 years. The 15,680 repeated total rows per year were compared directly with the none request before exclusion, with zero metric differences. Final generic deduplication is a no-op; its declared count tie-break discards no legitimate subgroup.
- Aggregation/unpivot accounting: PASS — no wide-to-long metric expansion is needed. Race_unknown adds 7,840 rows per year, then all_other_causes adds 1,760. Both subtractions were independently recomputed for every place/cause/group. Rates are never fabricated for those residuals. Concrete arithmetic appears below.

### Mortality ledger, identical in each year 2000–2025

| Response/file group | Files/year | Decoded rows | Summary rows excluded | Non-platform race cells excluded | Duplicate totals excluded | Retained source rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| c01_none | 1 | 8,050 | 210 | 0 | 0 | 7,840 |
| c01–c09_race-eth, each file | 9 | 43,470 each | 17,870 each | 19,200 each | 800 each | 5,600 each |
| c10_race-eth | 1 | 36,225 | 15,745 | 15,360 | 640 | 4,480 |
| c01_sex | 1 | 32,200 | 8,680 | 0 | 7,840 | 15,680 |
| Total | 12 | 467,705 | 185,465 | 188,160 | 15,680 | 78,400 |

Per year: `467,705 - 185,465 - 188,160 - 15,680 + 7,840 + 1,760 = 88,000`.

Each gold cause has 1,760 place/demographic rows per year; each demographic has 8,000 place/cause rows. Every year has 160 places × 11 demographics × 50 causes. Race masking changes cells, not these row counts.

### Population ledger, identical in each year 2000–2025

| Response | Decoded rows | Summary rows excluded | Other race cells excluded | Duplicate all rows excluded | Population keys retained |
| --- | ---: | ---: | ---: | ---: | ---: |
| none | 161 | 1 | 0 | 0 | 160 |
| race-eth | 7,245 | 2,125 | 3,840 | 160 | 1,120 |
| sex | 644 | 164 | 0 | 160 | 320 |
| Total | 8,050 | 2,290 | 3,840 | 320 | 1,600 |

### Year/detail ledger and masks

All rows and all four metrics matched independently in every listed year.

| Year | Mortality rows read | County gold rows | State gold rows | Masked county-years |
| --- | ---: | ---: | ---: | ---: |
| 2000 | 467,705 | 87,450 | 550 | 7 |
| 2001 | 467,705 | 87,450 | 550 | 9 |
| 2002 | 467,705 | 87,450 | 550 | 6 |
| 2003 | 467,705 | 87,450 | 550 | 10 |
| 2004 | 467,705 | 87,450 | 550 | 7 |
| 2005 | 467,705 | 87,450 | 550 | 5 |
| 2006 | 467,705 | 87,450 | 550 | 8 |
| 2007 | 467,705 | 87,450 | 550 | 0 |
| 2008 | 467,705 | 87,450 | 550 | 0 |
| 2009 | 467,705 | 87,450 | 550 | 0 |
| 2010 | 467,705 | 87,450 | 550 | 0 |
| 2011 | 467,705 | 87,450 | 550 | 0 |
| 2012 | 467,705 | 87,450 | 550 | 0 |
| 2013 | 467,705 | 87,450 | 550 | 0 |
| 2014 | 467,705 | 87,450 | 550 | 0 |
| 2015 | 467,705 | 87,450 | 550 | 0 |
| 2016 | 467,705 | 87,450 | 550 | 0 |
| 2017 | 467,705 | 87,450 | 550 | 0 |
| 2018 | 467,705 | 87,450 | 550 | 0 |
| 2019 | 467,705 | 87,450 | 550 | 0 |
| 2020 | 467,705 | 87,450 | 550 | 0 |
| 2021 | 467,705 | 87,450 | 550 | 0 |
| 2022 | 467,705 | 87,450 | 550 | 0 |
| 2023 | 467,705 | 87,450 | 550 | 0 |
| 2024 | 467,705 | 87,450 | 550 | 0 |
| 2025 | 467,705 | 87,450 | 550 | 0 |
| Total | 12,160,330 | 2,273,700 | 14,300 | 52 |

### Field lineage

| Gold field | Source / documented derivation | Audit result |
| --- | --- | --- |
| year | Request `Times`, matching file and directory year | All 390 in-scope requests agree |
| county_fips | Source Geography -> config county FIPS, checked against counties dimension; Georgia -> NULL | All 159 county keys match; no missing counties |
| tract_geoid | Documented NULL constant for state/county topic | NULL throughout |
| demographic | none -> all; seven disjoint race/ethnicity cells; Male/Female; residual race_unknown | Exact match for every key |
| cause | Explicit 49-label NCHS map; computed all_other_causes | Exact map, 50 final values |
| age_adjusted_death_rate_per_100k | Age-Adjusted Death Rate; negative codes -> NULL, source null -> 0; documented zero-population/race masks | Exact match throughout |
| death_rate_per_100k | Death Rate; same decoding/masks, no percentage rescaling | Exact match throughout |
| num_deaths | Deaths; source null -> 0; residuals are differences of published counts; race mask -> NULL | Exact match throughout |
| num_population | Population module, same place/year/group; repeated per cause; unknown race -> NULL | Exact match throughout |

YPLL measures belong to the separate measure family and sibling topics. SMR significance and the two percent measures are excluded by explicit domain rules. Source race-only/ethnicity-only overlap rows are not additional platform demographics.

## Reconciliation Checks

- Artifact freshness: PASS — `scripts/check_bronze_freshness.py health oasis deaths_by_cause_nchs_rankable` passed: 3,027 mortality and 271 population file checksums match, with no unanalyzed files. Both directories are complete for the topic's expected years.
- Contract freshness: PASS — current authored schema matches all actual files and the recomputed hash; contract emission and validation follow the gold run. No legacy metadata artifact was used.
- Year coverage: PASS — exactly 2000–2025; no missing or extra partitions or source years.
- Row preservation: PASS — zero missing keys, extra keys, duplicate keys, or metric discrepancies across all 2,288,000 rows.
- Column coverage: PASS — every in-scope fact key/categorical/metric has explicit forward and reverse lineage above; excluded measures and breakdowns have code/domain-backed dispositions.
- Recode accuracy: PASS — exhaustive actual source cause values and selected demographic cells match manifest maps, contract enums, and gold. No fallback produces an invented unknown/other category.
- Asian-family demographic recodes (§5b): PASS — bronze explicitly publishes separate Asian and Native Hawaiian or Other Pacific Islander cells in all years. Gold retains asian and pacific_islander; no combined asian_pacific_islander row is added.
- Demographic mutual exclusivity (§5a): PASS — Hispanic includes any race; six other known race groups use Not Hispanic, with remaining deaths in race_unknown. Male/female form a separate category. No overlapping race rollup is introduced.
- Demographic collision aggregation before dedup (§5): N/A — selected source cells have unique semantic/natural keys; no alias collisions require aggregation.
- Fact-table column order (year -> geo -> demographic -> categoricals -> metrics, §1): PASS — exact nine-column order verified in every Parquet footer.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only declared keys, cause, and four metrics are stored; county names remain outside facts.
- Canonical column vocabulary (§16): PASS — count prefixes and descriptive per-100k rate names are consistent with health conventions; education-specific terms do not apply.
- Shared categorical utilities applied (§10a): N/A — no grade_level or academic subject column. Demographic normalization uses the shared canonical utility.
- Tidy long format (§9): PASS — year, cause, and demographic are row keys rather than wide columns.
- FK keys present in dimension tables (§13): PASS — all 159 populated county keys and all 11 demographics resolve; both dimension key sets are unique. No school/district FK applies and no tract key is populated.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — cause has a complete declared enum including all, the grain matches actual unique keys, FK descriptors resolve, and the age-adjusted versus crude-rate distinction is documented. Serving execution itself is outside this data audit.
- Standards compliance (§1–§16 catch-all): PASS — correct year bounds, types, measure-family scope, suppression inheritance, documented impossible-rate masking, geography nulling, collision guard, explicit dedup tie-break, final-frame metric stats, and pre-export validation/null-spike checks. Source rates remain on their defined population scale.

## Spot Checks

### Check 1: Earliest year, statewide total and population join

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_nchs_c01_none.json.gz`, Georgia / All NCHS Rankable Causes: 63,657 deaths, crude rate 773.7286447332741, adjusted rate 972.5354672. `data/bronze/health/oasis/dtt_population/2000/population_2000_none.json.gz`: Georgia population 8,227,303.
- Transform path: `rt.build_year`, cause mapping, `rt.read_population`, and `rt.attach_geography`, called by `transform.py:1083`.
- Gold: `year=2000/states.parquet`, demographic=all, cause=all: identical metrics/population; both geography FKs NULL. Crude arithmetic is `63,657 * 100,000 / 8,227,303 = 773.7286447332741`.
- Result: MATCH — preserved values and correct enrichment.

### Check 2: Latest year total

- Bronze: `data/bronze/health/oasis/dtt_mortality/2025/mortality_2025_nchs_c01_none.json.gz`, Georgia / all causes: 97,802 deaths, crude rate 865.293997530512, adjusted rate 742.8487263000001. The 2025 population none response has 11,302,748 residents.
- Transform path: `rt.build_year` and population join, through `transform.py:1083`.
- Gold: `year=2025/states.parquet`, all/all: exactly those values and population.
- Result: MATCH — latest year retained, with the same source schema as 2000.

### Check 3: Race/ethnicity request shape and Asian/Pacific Islander distinction

- Bronze: `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_nchs_c01_race-eth.json.gz`, Georgia / all causes / Not Hispanic: Asian has 1,599 deaths; Native Hawaiian or Other Pacific Islander has 44. Matching population race-eth cells have 577,368 and 7,349 residents.
- Transform path: `rt.race_eth_rows` selects the disjoint pairs and shared demographic normalization yields asian/pacific_islander; `rt.build_year` attaches population.
- Gold: `year=2024/states.parquet`: asian has 1,599 deaths, population 577,368, crude 276.94641892172757, adjusted 345.9428985; pacific_islander has 44 deaths, population 7,349, crude 598.7209144101238, adjusted 728.1590303.
- Result: MATCH — separate source categories remain separate and non-Hispanic.

### Check 4: Sex request shape

- Bronze: `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_nchs_c01_sex.json.gz`, Georgia / all causes: Male 50,274 deaths, Female 46,612, All Sexes 96,886.
- Transform path: `rt.sex_rows` normalizes Male/Female; `rt.build_year` checks and excludes the duplicate All Sexes total against the none request.
- Gold: `year=2024/states.parquet`: male 50,274, female 46,612, all 96,886. `50,274 + 46,612 = 96,886`.
- Result: MATCH — category rows preserved and repeated total excluded correctly.

### Check 5: Suppressed rates retain the published count

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_nchs_c01_none.json.gz`, Appling / Septicemia: Deaths=2, Death Rate=-5, Age-Adjusted Death Rate=-5.
- Transform path: `_dtt.decode_cell` converts -5 to NULL; `rt.build_year` keeps the count and joins population; county mapping yields 13001.
- Gold: `year=2000/counties.parquet`, 13001/all/septicemia: num_deaths=2, population=17,396, both rates NULL.
- Result: MATCH — withholding is respected without fabricating a rate.

### Check 6: Zero population mask

- Bronze: 2000 mortality NCHS race-eth all-causes cell, Atkinson / Native Hawaiian or Other Pacific Islander / Not Hispanic: zero deaths and zero decoded rates; the matching population response has population 0.
- Transform path: `rt.mask_no_population_rates` in `rt.build_year`; decision 5a in the topic transform.
- Gold: `year=2000/counties.parquet`, 13003/pacific_islander/all: deaths=0, population=0, both rates NULL.
- Result: MATCH — undefined zero-denominator rates are masked, while the observation remains.

### Check 7: County-year race mask

- Bronze: `data/bronze/health/oasis/dtt_mortality/2000/mortality_2000_nchs_c01_race-eth.json.gz`, Catoosa / all causes / All Races / Hispanic: 1 death; population response: 620 residents. The source total is 465 deaths, with independently derived race_unknown=151, above 20%.
- Transform path: `transform.py:400` `mask_race`, invoked at `transform.py:1091`, through `hosp.mask_unknown_race` and the shared mask.
- Gold: `year=2000/counties.parquet`, 13047/hispanic/all: death count and both rates NULL; population=620. All, sex, and race_unknown rows remain. All 52 affected county-years independently reproduce the manifest mask.
- Result: MATCH — documented decision 11 changes cells without dropping rows or population.

### Check 8: Cause residual, formula-level reconciliation

- Bronze: `data/bronze/health/oasis/dtt_mortality/2024/mortality_2024_nchs_c01_none.json.gz`: Georgia all causes=96,886; sum of the 48 listed categories=79,482; source Selected Causes Total also equals 79,482.
- Transform path: `rt.add_residual_cause`, called inside `rt.build_year` through `transform.py:1083`.
- Gold: `year=2024/states.parquet`, all/all_other_causes: `96,886 - 79,482 = 17,404` deaths; rates NULL, population 11,204,208. The same formula yields 7,612 in 2000 and 18,005 in 2025, also matching gold.
- Result: MATCH — valid derived row; no residual rate is invented.

### Check 9: Unknown-race residual, formula-level reconciliation

- Bronze: 2024 NCHS c01_race-eth, Georgia / all causes: Hispanic 2,853; non-Hispanic White 63,700, Black 28,270, Asian 1,599, American Indian/Alaska Native 68, Pacific Islander 44, Multiracial 269. All races/ethnicities total=96,886.
- Transform path: `rt.add_race_unknown` before residual-cause construction and population attachment.
- Gold: `year=2024/states.parquet`, race_unknown/all: `96,886 - (2,853 + 63,700 + 28,270 + 1,599 + 68 + 44 + 269) = 83`; population and both rates NULL.
- Result: MATCH — remaining unknown race/ethnicity is accounted for without overlap or a fabricated denominator.

### Check 10: Negative/disposition trace for source summary rows

- Bronze: 2024 NCHS c01_none: County Summary / all causes=96,886, equal to Georgia; Georgia / Selected Causes Total=79,482, equal to the sum of listed categories.
- Transform path: `rt.check_summary_rows` cross-checks them; `rt._read_breakdown` excludes `is_summary` rows before final keys are built.
- Gold: no summary geography or selected-total cause exists. Georgia/all remains one row with 96,886 deaths; listed causes plus the explicitly computed residual reconcile to it.
- Result: MATCH — redundant source summaries are validly filtered rather than counted as observations.

## Notes

- Freshness nuance: `_hospital.py` has a file mtime about 20 seconds after this manifest. Comparison with the pre-run committed helper shows the topic's used masking and quality-check functions unchanged. The changed `race_mask_null_meaning` only adds a `kept` keyword default that produces the same text for this topic's call. This does not establish stale topic output; independent reconstruction of all current value paths also matches every gold row.
- Source schema is stable over 2000–2025. The none, race-eth, sex, and shorter final cause-batch request shapes were all exercised, rather than relying on sampled eras.
- Source cell-code totals independently reproduced the manifest before the race mask: adjusted -5=226,224, -2=3,450, -3=17; crude -5=229,636, -2=17. Source nulls decode to real zeros under the documented OASIS convention; no count is source-coded. Zero-population masking records 29,922 cells in each rate column; race masking records an additional 16,456 previously non-NULL cells per rate column and 18,200 death cells.
- This is an accuracy audit of the local source-to-gold transformation. It preserves the publisher's age-adjusted values; it does not independently reconstruct age standardization from death certificates or certify external publisher accuracy. The contract already documents the source's early race-series and cause-coding limitations.
