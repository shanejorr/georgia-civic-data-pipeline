# Data Review: dementia_deaths

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 732,160 gold rows and their four metrics match an independent reconstruction from current bronze responses. Suppression, unknown-race residuals, intentional exclusions and both masks are correct; no required transformation fixes were identified.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all 594 profiled source/configuration checksums match; all contributing requests, source responses and current gold were reconciled across 2000-2025.
- Method: read raw gzipped JSON arrays and request sidecars directly; reconstruct demographic selection, cause normalization, residual counts, population attachment and masks independently of the transform's build/selection/masking functions. Saved page rules supplied header dimension order. Compare all four metrics and all keys against every gold row; independently execute all 29 contract SQL checks in memory.
- Independence: no prior Claude, Codex or Kimi review was read. Only this report was written. The transform and generic validator were not rerun because they write other artifacts.

## Files Reviewed

- Transform: `src/etl/health/oasis/dementia_deaths/transform.py`.
- Shared execution logic: `src/etl/health/oasis/_rate_topic.py`, `_adrd.py`, `_hospital.py` and `_dtt.py`.
- Contract: `contracts/health/dementia_deaths.odcs.yaml`; relevant schema-hash implementation in `src/utils/contract_emitter.py`.
- Bronze, resolved from `topic-status.yaml`: `data/bronze/health/oasis/dtt_mortalityadrd/` and `data/bronze/health/oasis/dtt_population/`.
- Mortality inventory: 156 responses, 156 request sidecars and 11 configuration files. Read all 130 contributing responses and requests, five responses/year; the remaining 26 are explicitly excluded SES responses. The SES response shape was also inspected.
- Population inventory: 130 responses, 130 request sidecars and 11 configuration files. Read all 78 contributing `none`, `race-eth` and `sex` responses and requests; 52 age-breakdown responses are outside this all-ages topic.
- Gold: all 52 `data/gold/health/dementia_deaths/year={2000..2025}/{states,counties}.parquet` files.
- Manifest: `data/gold/health/dementia_deaths/_transform_manifest.json`.
- Validation: `data/gold/health/dementia_deaths/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet` and `data/gold/_dimensions/demographics.parquet`; the tract FK is wholly NULL.
- Supporting docs: both shared bronze structure reports; `docs/codex-review-contract.md`; `docs/contract-creation.md`; `docs/health-data-sources.md` B7; root, ETL and health instructions; cleaning standards/checklist and the bronze, transform, review, fix and pipeline skill instructions.

## Contract Verification

- Schema/parquet column match: PASS — exactly nine columns in contract order: `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, `age_adjusted_death_rate_per_100k`, `death_rate_per_100k`, `num_deaths`, `num_population`. Actual types: Int32, String, String, String, String, Float64, Float64, Int64, Int64.
- Column roles and grain: PASS — natural grain `(year, county_fips, tract_geoid, demographic, cause)` matches the data; nullable geography supports state rows. Year, demographic and cause have no NULLs. No duplicate canonical source keys or duplicate gold grain tuples.
- Metric units and derived quality checks: PASS — both rates are `rate_per_population`, in published events per 100,000; counts are `count`. The age-adjusted headline correctly has no `metric_component`, per the explicit health-domain decision. The crude rate has a `pooled_rates` declaration; usage states its 100,000 multiplier.
- Categorical enums: PASS — exactly 11 demographics and 16 served causes, matching manifest output and actual gold. Every raw cause appears in the explicit 25-label map; nine mapped causes have a documented exclusion. Both manifest unmapped counts are zero.
- Detail levels and layout metadata: PASS — `counties` and `states`, default `counties`; year partitioning and `health/dementia_deaths/year={year}/{detail}.parquet` match every file. Available years are exactly 2000-2025, without gaps or extras.
- Foreign-key descriptors: PASS — county, tract and demographic target global dimensions. All 159 populated county keys and all 11 demographic keys resolve; dimension keys are unique. No school/district join applies.
- Schema hash/version consistency: PASS — version 1.0.0; recomputed schema hash `b4d6b4a119422083818132877b77c818a2e9cf4ad1906ed073851da384f26982` equals the stored hash. Transform declarations, contract and gold agree.
- Contract-driven semantics: PASS — nested causes are declared non-additive; the Hispanic/non-Hispanic race convention, suppression and both masks are documented. Limitations/usage distinguish the age-adjusted headline from the poolable crude rate and warn about coding shifts.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`, timestamp `2026-10-30T06:04:53.678558+00:00`, after manifest `generated_at` `2026-10-30T06:04:53.006788+00:00`. The transform and four execution helpers predate these outputs.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 recorded passes, no failures or warnings. Independently executed all 29 contract SQL checks on current gold: the non-empty query returned 732,160; all violation-count queries returned zero.
- Validator warnings explained: N/A — none recorded.
- §15b quality-check coverage: PASS — authored checks cover crude-rate arithmetic, suppression on 1-4 deaths, zero-event rates, zero-population nulling, unknown-race structure, repeated population, cause hierarchy/totals, race/sex partitions, county/state reconciliation, masked-county bounds, both directions of the race mask, full yearly grid, NULL tracts and year floor. Documented source subtype shortfalls are accommodated rather than replaced with invented counts.

## Manifest Verification

- Files processed coverage: PASS — all 130 manifest mortality filenames exactly match the current contributing response set, including year, breakdown and decoded row count. Population provenance is recorded separately as 8,050 decoded rows/year in `notes.derived_rows`; all 78 contributing population files were independently inspected. SES and age files have explicit exclusions.
- Categorical and recode coverage: PASS — source labels, mappings, gold values and contract enums agree. Source `Unknown`, race-only/ethnicity-only rows and selected totals have explicit dispositions. `Race Unknown` is a documented derived label, not a fallback for failed recodes.
- Row-count reconciliation: PASS — 5,818,540 decoded mortality rows + 104,000 derived unknown-race rows - 5,190,380 explicitly filtered rows = 732,160 gold rows. The manifest's net `total_filtered` is 5,086,380; its difference from explicit filtering is exactly the 104,000 added residual rows.
- Metric stats sanity: PASS — all four metrics' per-year NULL/non-NULL counts, minima and maxima match actual final gold. Deaths range 0-11,427; population 0-11,302,748; crude rates 0-787.4015748031496; age-adjusted rates 0-546.1581706. Exact row-level value comparison found no discrepancy.
- Read loss: PASS — every contributing response has exactly one row-major block containing header count × requested measure count values, and every request identifies the correct year. No unexplained or unacknowledged read-loss event was found.

## Row and Join Accounting

The file ledger below applies separately to **every year 2000-2025**. Paths are relative to `data/bronze/health/oasis/dtt_mortalityadrd/{year}/`; raw headers and values were inspected directly.

| Response filename pattern | Decoded/year | Summaries removed/year | Non-summary/year |
|---|---:|---:|---:|
| `mortalityadrd_{year}_adrdcauses_c01_none.json.gz` | 4,186 | 186 | 4,000 |
| `mortalityadrd_{year}_adrdcauses_c01_race-eth.json.gz` | 86,940 | 30,620 | 56,320 |
| `mortalityadrd_{year}_adrdcauses_c02_race-eth.json.gz` | 86,940 | 30,620 | 56,320 |
| `mortalityadrd_{year}_adrdcauses_c03_race-eth.json.gz` | 28,980 | 13,620 | 15,360 |
| `mortalityadrd_{year}_adrdcauses_c01_sex.json.gz` | 16,744 | 4,744 | 12,000 |
| **Total** | **223,790** | **79,790** | **144,000** |

| Subsequent step, each year | Change | Rows remaining |
|---|---:|---:|
| Remove non-platform race/ethnicity cells | -96,000 | 48,000 |
| Remove checked repeated all-total rows from race and sex requests | -8,000 | 40,000 |
| Append unknown-race residual per place and source cause | +4,000 | 44,000 |
| Attach population/geography, harmonize and safety deduplicate | 0 | 44,000 |
| Remove nine proven all-zero causes, including their residual rows | -15,840 | 28,160 |
| Race mask and export | 0 | 28,160 |

- Bronze file/year disposition: PASS — all contributing rows are accounted for. The additional SES response has 29,302 rows/year and is excluded before this ledger by policy. Population age responses are outside the all-ages denominator selection.
- Filter accounting: PASS — across 26 years: 2,074,540 summary rows; 2,496,000 non-platform race/ethnicity cells; 208,000 repeated totals; 411,840 unused-cause rows. No unmatched geography was dropped. All 411,840 excluded canonical cause rows were independently checked to have zero deaths.
- Join accounting: PASS — race selection uses eight unique `(Race, Ethnicity)` pairs including its checked total. Population has exactly 1,600 unique `(place, demographic)` keys/year: all 40,000 source-derived rows/year match; only the 4,000 derived unknown-race rows intentionally lack population. Geography has one mapping per place, with all counties resolving to the dimension. No key duplication, unexplained unmatched row or multiplication. Race-mask flags also use unique place/year keys and preserve row counts.
- Deduplication accounting: PASS — canonical source keys are unique before safety deduplication; all 732,160 served keys are unique. Repeated total rows are checked and removed before concatenation, not resolved arbitrarily by the metric sort.
- Aggregation/unpivot accounting: PASS — source dimensions become long-format key columns without multiplying measure rows. The only added aggregate is the unknown-race count, with no population or rates. Cause totals and age-adjusted rates are the published observations, never recomputed from subtypes.
- Mask accounting: PASS — 35 county-years in 19 counties exceed 20% unknown race on all ADRD deaths. Seven race groups × 16 causes × 35 county-years = 3,920 masked death counts; each rate loses 3,646 previously published values. Masked county-years by year: 2000: 5; 2001: 5; 2002: 6; 2003: 3; 2004: 10; 2005: 3; 2006: 3; later years: 0. Separately, 9,776 served rows have zero population and NULL rates. Rows and population remain; Georgia, all and sex rows are not race-masked.
- Final year/detail/category ledger: PASS — every year has 176 state rows + 27,984 county rows = 28,160, exactly 160 places × 11 demographics × 16 causes. Each demographic has 2,560 rows/year; each cause has 1,760 rows/year. Overall: 4,576 state rows and 727,584 county rows.

Independent raw-array checks reproduced the manifest's summary evidence: 36,140 County Summary/Georgia comparisons; 586,040 selected-cause totals; 586,040 selected-race totals; 1,054,872 selected-ethnicity totals; 108,836 selected-sex totals; and 208,000 duplicate all-total rows. No comparison failed. Selected Causes Total sums the listed child causes and is not the headline ADRD total.

## Reconciliation Checks

- Artifact freshness: PASS — all 323 mortality and 271 population source/configuration checksums match, without missing/unprofiled files. Current source/current gold equality independently confirms freshness.
- Contract freshness: PASS — current declaration, Parquet schemas and layout match; no legacy metadata artifact is used.
- Year coverage: PASS — all 26 calendar years, 2000-2025. Response shape is consistent within each requested breakdown; all three contributing breakdowns and every race batch were inspected for every year.
- Row preservation: PASS — exact source/derived/filter ledger; no unexplained loss, multiplication or output file.
- Column coverage: PASS — all classified fact keys, categoricals and metrics have lineage below; explicit exclusions agree with domain policy and source profiling.
- Recode accuracy: PASS — all 25 source cause labels and selected demographic cells map correctly. Source NULL numeric cells mean zero; negative source codes mean NULL. No unexplained default creates a metric.
- Asian-family demographic recodes (§5b): PASS — the actual source separately publishes Asian and Native Hawaiian or Other Pacific Islander throughout the inventory; gold retains the split convention.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race, six non-Hispanic groups and unknown residual partition race before the explicit mask. Male/female are a separate axis. No combined Asian/Pacific Islander row is synthesized.
- Demographic collision aggregation before dedup (§5): N/A — source selection has unique canonical keys and no colliding subgroup aliases.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual Parquet order matches standards and contract.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only health FK keys, categoricals and four metrics are stored; `tract_geoid` is the required health FK, always NULL here.
- Canonical column vocabulary (§16): PASS — metric/FK names agree with health conventions; neither per-population rate has a percentage suffix.
- Shared categorical utilities applied (§10a): N/A for absent grade/subject fields; the execution path uses shared canonical demographic normalization.
- Tidy long format (§9): PASS — cause and demographic values occupy rows; no year/category/demographic is encoded as a metric column.
- FK keys present in dimension tables (§13): PASS — unique county/demographic dimension keys and zero unmatched values; no populated tract or school keys.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — grain, total pins, cause enum, demographic FK, nested-cause non-additivity, rate units and NULL meanings agree with data.
- Standards compliance (catch-all for §1–§16): PASS — types, year floor, geography nulling, real zeros, suppression and final-frame statistics agree. Shared output/NULL-spike checks precede export; generic validation follows contract emission.

### Field-level lineage

| Gold column | Source and handling | Evidence |
|---|---|---|
| `year` | Request `Times`, checked against directory/filename; Int32 | All 208 contributing requests and all gold rows |
| `county_fips` | Geography -> saved page county FIPS/global dimension; Georgia -> NULL | 159 county keys, one state, no unmatched name |
| `tract_geoid` | Health-layout constant NULL | All 732,160 rows |
| `demographic` | Explicit race/ethnicity cells and sex labels; derived unknown residual; shared canonical labels | All selected source keys, 11 gold values |
| `cause` | Explicit map of 25 returned labels; nine checked all-zero codes excluded | All raw distinct labels, 16 served codes |
| `age_adjusted_death_rate_per_100k` | Published Age-Adjusted Death Rate; code decoding and both masks | Exact match on every served row; no averaging |
| `death_rate_per_100k` | Published Death Rate; code decoding and both masks | Exact match on every served row; deaths/population × 100,000 independently proved on all 584,302 non-NULL values |
| `num_deaths` | Published Deaths; unknown subtraction; race mask | Exact match including all 3,920 masked counts |
| `num_population` | Matching all-ages Population request and demographic selection, joined by place/group | All 41,600 lookup keys; NULL only on 66,560 served unknown-race rows |

The percent-of-deaths-by-cause measure and population percentage measures are explicitly `not_in_gold`. SES is excluded by policy; age and education breakdowns are outside this topic. Source names/request fields are lineage inputs, not additional fact columns.

## Spot Checks

### Check 1: Earliest year and rate formula

- Bronze: `data/bronze/health/oasis/dtt_mortalityadrd/2000/mortalityadrd_2000_adrdcauses_c01_none.json.gz`, Georgia / All ADRD Causes: 2,537 deaths; crude 30.83635062425682; age-adjusted 43.146766. Matching `dtt_population/2000/population_2000_none.json.gz`: 8,227,303 residents.
- Transform path: `build_gold` -> shared response reading, population join, geography mapping and export.
- Gold: `year=2000/states.parquet`, demographic `all`, cause `all`: identical four metrics, both geography FKs NULL. `2537 / 8227303 × 100000 = 30.83635062425682`.
- Result: MATCH — preserved, calendar year unchanged.

### Check 2: Latest year

- Bronze: `data/bronze/health/oasis/dtt_mortalityadrd/2025/mortalityadrd_2025_adrdcauses_c01_none.json.gz`, Georgia / All ADRD Causes: 11,427 deaths; crude 101.0993078851267; age-adjusted 89.8855059. Matching population response: 11,302,748.
- Transform path: `EXPECTED_YEARS` and `build_gold`; 2025 remains in this deaths topic.
- Gold: `year=2025/states.parquet`, `all` / `all`: identical counts, rates and population.
- Result: MATCH — the ER topic's separate 2025 holdback is not applied to deaths.

### Check 3: County and population join

- Bronze: `data/bronze/health/oasis/dtt_mortalityadrd/2024/mortalityadrd_2024_adrdcauses_c01_none.json.gz`, Fulton / All ADRD Causes: 871 deaths; crude 79.87396237211912; age-adjusted 83.257657. Matching population: 1,090,468.
- Transform path: `build_gold` -> `_rate_topic.build_year` population join -> `attach_geography`.
- Gold: `year=2024/counties.parquet`, county `13121`, `all` / `all`: identical four metrics, NULL tract. `871 / 1090468 × 100000 = 79.87396237211912`.
- Result: MATCH — one geography match and one denominator match, no multiplication.

### Check 4: Asian/Pacific Islander separation

- Bronze: `data/bronze/health/oasis/dtt_mortalityadrd/2024/mortalityadrd_2024_adrdcauses_c01_race-eth.json.gz`, Georgia / All ADRD Causes / Not Hispanic: Asian 150 deaths, crude 25.979964251569193, age-adjusted 38.7164437; Native Hawaiian or Other Pacific Islander 5 deaths, crude 68.03646754660498, age-adjusted 121.63200379999998.
- Transform path: `build_gold` -> `_rate_topic.race_eth_rows` -> canonical demographic normalizer.
- Gold: `year=2024/states.parquet`, `asian` and `pacific_islander`: exact values, populations 577,368 and 7,349; no combined row.
- Result: MATCH — split source convention retained.

### Check 5: Published small count with suppressed rates

- Bronze: `data/bronze/health/oasis/dtt_mortalityadrd/2000/mortalityadrd_2000_adrdcauses_c01_none.json.gz`, Appling / Parkinson's Disease Only: `(Deaths, Death Rate, Age-Adjusted Death Rate) = (1, -5, -5)`.
- Transform path: shared cell-code decoding; topic `withheld_rate_facts` confirms the suppression relationship.
- Gold: `year=2000/counties.parquet`, `13001`, `all`, `parkinsons_disease_only`: count 1, both rates NULL, population 17,396.
- Result: MATCH — count preserved; hidden rates are not reconstructed.

### Check 6: Zero population mask

- Bronze: `data/bronze/health/oasis/dtt_mortalityadrd/2000/mortalityadrd_2000_adrdcauses_c02_race-eth.json.gz`, Atkinson / Not Hispanic / Native Hawaiian or Other Pacific Islander / Degeneration of Nervous System Due to Alcohol: raw deaths NULL (OASIS zero), both rates 0; matching population 0.
- Transform path: source zero decoding -> `_rate_topic.mask_no_population_rates`; topic `drop_unused_causes` and `facts` reconcile served mask totals.
- Gold: `year=2000/counties.parquet`, `13003`, `pacific_islander`, `alcoholic_degeneration_of_nervous_system`: deaths 0, population 0, both rates NULL.
- Result: MATCH — undefined rates masked, real zero count and row retained.

### Check 7: Formula-level residual recomputation

- Bronze: 2024 Georgia All ADRD Causes total is 10,815. Race/ethnicity responses give Hispanic 211; non-Hispanic White 8,352, Black 2,062, Asian 150, Native American 7, Pacific Islander 5 and Multiracial 23.
- Transform path: `build_gold` -> `_rate_topic.add_race_unknown`, before joins and masks.
- Gold: `year=2024/states.parquet`, `race_unknown`, `all`: `10815 - (211 + 8352 + 2062 + 150 + 7 + 5 + 23) = 5`; population and both rates NULL.
- Result: MATCH — concrete recomputation of the collapsed-row calculation; no invented denominator or hidden rate.

### Check 8: County-year race quality mask

- Bronze: `data/bronze/health/oasis/dtt_mortalityadrd/2000/mortalityadrd_2000_adrdcauses_c01_race-eth.json.gz`, Camden / Not Hispanic White / All ADRD Causes: 2 deaths, both rates -5. County total 3; unknown residual 1, so `1 / 3 > 0.20`.
- Transform path: topic `mask_race` -> `_hospital.mask_unknown_race` -> shared threshold mask, after source-value checks.
- Gold: `year=2000/counties.parquet`, `13039`, `white`, `all`: count and rates NULL; population 32,126 retained. All, sex and unknown counts remain.
- Result: MATCH — explicit quality policy, with row/population preservation.

### Check 9: Negative/disposition trace

- Bronze: `data/bronze/health/oasis/dtt_mortalityadrd/2024/mortalityadrd_2024_adrdcauses_c01_none.json.gz`, Georgia / Dementia in Other Diseases: raw deaths NULL, meaning zero. Selected Causes Total is 7,796; All ADRD Causes is 10,815.
- Transform path: `drop_unused_causes` proves each excluded cause has no deaths throughout the inventory; shared summary checks handle Selected Causes Total as the sum of listed children.
- Gold: no `dementia_in_other_diseases` row and no selected-summary row; published cause `all` retains 10,815 deaths. All excluded canonical cause rows were independently checked as zero.
- Result: MATCH — valid exclusion; neither unused-code zeros nor nested subtotals replace published totals.

## Notes

- No required transformation fixes, unresolved accuracy findings or early-stop conditions were identified.
- PASS concerns fidelity to current saved sources and documented project rules. Published age-adjusted rates were exhaustively compared to source values; the all-ages inputs do not permit independently recalculating age adjustment. All crude-rate arithmetic was independently verified.
- Clinical coding interpretations are labeled as interpretations in the contract. This audit did not obtain new DPH data or establish an external clinical coding crosswalk.
- Initial report written at 2026-10-30T06:49:46Z, approximately 10½ minutes after the audit began; the requested ten-minute target was missed.
