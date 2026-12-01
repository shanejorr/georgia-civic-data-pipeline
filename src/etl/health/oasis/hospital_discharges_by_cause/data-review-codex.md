# Data Review: hospital_discharges_by_cause

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 2,105,920 gold rows reconcile to the source, but the transform emits an unscaled pooled-rate declaration for a per-100,000 metric, producing downstream figures 100,000 times too small.

## Summary

- Review date: 2026-10-30 (UTC)
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze inventories pass checksum and unanalyzed-file checks; the topic transform predates the manifest; validation follows the manifest. Independent reconstruction matches every current gold key and all four metric values.
- Independence: no prior Claude, Kimi, or Codex review was read. Only this report was written; no transform, contract, validation, bronze, or gold artifact was changed.
- Method: lazy Parquet scans with projection and year/file filters; gzipped JSON cannot use Parquet predicate pushdown, so source responses were decoded one file at a time, selecting measure offsets and relevant rows. No full bronze or gold dataset was materialized together.

## Files Reviewed

- Transform: `src/etl/health/oasis/hospital_discharges_by_cause/transform.py`.
- Contract: `contracts/health/hospital_discharges_by_cause.odcs.yaml`.
- Bronze: the shared directories resolved from `topic-status.yaml`: `data/bronze/health/oasis/dtt_discharge/` and `data/bronze/health/oasis/dtt_population/`.
- Actual source inspection: every one of the 358 discharge responses listed in the manifest and all 78 population responses used for the 26 years; additional pre-2016 race responses checked for the documented ethnicity exclusion. Request sidecars and saved page/configuration files were inspected.
- Gold: all 52 Parquet files, `data/gold/health/hospital_discharges_by_cause/year=2000/` through `year=2025/`, each containing `states.parquet` and `counties.parquet`.
- Manifest: `data/gold/health/hospital_discharges_by_cause/_transform_manifest.json`.
- Validation report: `data/gold/health/hospital_discharges_by_cause/_validation.json`.
- Shared implementation: `src/etl/health/oasis/_hospital.py`, `_rate_topic.py`, `_dtt.py`; relevant contract emitter, demographic, registry, MCP pooling, and Data Talk pooling code.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `demographics.parquet`; contract foreign-key descriptions, with tracts unpopulated in this topic.
- Supporting docs: both bronze structure reports; `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md` B3; root, ETL, and health agent instructions; cleaning standards and checklist; workflow skill instructions.

## Contract Verification

- Schema/parquet column match: PASS — all 52 files have the same nine columns in contract order: `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, `age_adjusted_discharge_rate_per_100k`, `discharge_rate_per_100k`, `num_discharges`, `num_population`.
- Column roles and grain: PASS — year, two geography FKs, demographic FK, cause categorical, four metrics. Natural grain is `(year, county_fips, tract_geoid, demographic, cause)`; zero duplicate groups in current gold.
- Metric units and derived quality checks: FAIL — both rates correctly carry `rate_per_population`, and both counts carry `count`; nonnegative checks are appropriate. However, the emitted `pooled_rates` entry falsely declares an unscaled quotient for the crude per-100,000 rate (Fix 1).
- Categorical enums: PASS — actual 84 causes and 11 demographic values match manifest output and contract enums. The 84th cause exists only before 2016; no fallback categories occur.
- Detail levels and layout metadata: PASS — `states`/`counties`, default `counties`, year partitions, local/R2 layout, 2000–2025 range and available-year list agree with disk.
- Foreign-key descriptors: PASS — county, tract, demographic references are correct. All 159 populated county keys and all 11 demographic keys resolve; tracts are always NULL.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputing the contract hash returns `cc0c6e4f697448415b8e31132a992f69fecae430fcd796fb777bdbabb99cd24f`, exactly the stored value. Pooling declarations are outside this hash, so a matching hash does not detect Fix 1.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-30T03:47:31.104193+00:00`; validation `2026-10-30T03:47:31.605447+00:00`; `passed: true`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 21 passing checks, zero failures, including all 32 contract quality checks.
- Validator warnings explained: PASS — one warning comprises 10 age-adjusted NULL-rate spikes in 2016–2025 (45.7%–55.2%, versus a 25.0% median). The additional small race populations, source cell codes, unknown-race count-only rows, zero-population masks and race-quality masks reproduce those NULLs exactly. No unexplained cast/join loss was found.
- §15b quality-check coverage (cross-column invariants authored): FAIL — count/population rate arithmetic, demographic and county partitions, cause hierarchy, source suppression, grid completeness, unavailable-cause exclusion and race masking are covered. The crude-rate check correctly includes `* 100000`, but does not test the contradictory machine-readable pooling formula (Fix 1).

## Manifest Verification

- Files processed coverage: PASS — independently enumerated 358 in-scope discharge files equal the manifest file/year set exactly, including every per-file decoded row count. Companion population reads are recorded as 8,050 source rows per year in `notes.derived_rows`; they are not miscounted as discharge source rows.
- Categorical and recode coverage: PASS — every observed cause label appears in the 84-entry explicit cause map. Actual sex values are All Sexes/Male/Female; race and ethnicity values match the saved options and explicit pair mapping. Both manifest `unmapped_count` values are zero. `Race Unknown` is a documented derived label, not an unmapped source fallback.
- Row-count reconciliation: PASS — 9,910,194 decoded discharge rows minus 7,938,674 explicitly filtered rows plus 134,400 derived unknown-race rows equals 2,105,920 gold rows. The manifest's net filtered count, 7,804,274, differs from explicit filtering by exactly those added rows.
- Metric stats sanity: PASS — independently scanned every metric/year NULL count, minimum, maximum and mean; all agree with manifest statistics, with its documented rounding. Count range 0–1,143,661; population 0–11,302,748; crude rate 0–97,368.42105263159; adjusted rate 0–32,476.814082599998.
- Read loss: none recorded. Exact response shape checks and complete key/value reconciliation reveal no unexplained read loss.

## Row and Join Accounting

- Bronze file/year disposition: PASS — all 26 detailed `none` and 52 detailed `sex` responses feed gold; 280 detailed race/ethnicity responses feed 2016–2025. The remaining 448 race responses cover 2000–2015, explicitly excluded because ethnicity was unrecorded. All 130 payer responses belong to the payer sibling; all 104 SES responses remain bronze by the recorded project decision; 26 Georgia-rankable and 26 NCHS-rankable responses are alternate cause lists outside this detailed-list topic. Request sidecars/configuration supply decoding and provenance, not additional fact observations. Population's 26 `none`, 26 `sex`, and 26 `race-eth` responses are used; its 52 age-crossed responses are outside this all-ages grain.
- Filter accounting: PASS — summary rows, repeated all-group observations, unused race/ethnicity cells, and unavailable ICD rows are counted below. Exclusions are source/decision backed. No unexplained geography filtering occurred.
- Join accounting: PASS — independently constructed population lookups have 1,600 distinct `(place, demographic)` keys per year and zero duplicate keys. Early years select 480 matching keys. Every retained non-unknown group matches exactly one population; unmatched non-unknown rows: zero. Unknown-race rows intentionally have no population. The race pair lookup has eight unique pairs (including the total); unselected pairs have explicit disposition. Geography maps 159 distinct counties plus Georgia, with no unmatched retained place. Independent expected and actual output key sets match for every year, excluding row multiplication. The mask has one share per place/year, touches 168 place-years, and preserves the key set and population.
- Deduplication accounting: PASS — zero duplicate source natural keys after the explicit repeated-total exclusions, and zero duplicate gold natural keys. Every repeated race/sex total was checked against the `none` request's three measures before exclusion; no differing retained-row choice was needed. The final collision guard/deduplication is a no-op on these inputs.
- Aggregation/unpivot accounting: PASS — measures are projected from the API row-major array without reshaping observation grain. Seven known race counts are subtracted from the published total to add 13,440 `race_unknown` rows per year from 2016. There is no synthesized residual cause. The 1,760 unavailable-cause rows dropped per late year include 160 of those derived unknown-race rows. A concrete residual recomputation appears in Check 6.

The complete year ledger follows. Each row was independently counted from actual source headers and actual Parquet. The two eras share identical ledger counts within their respective years.

| Year | Source rows | Summary rows removed | Repeated totals removed | Other race cells removed | Unknown rows added | ICD rows removed | Gold rows | Masked place-years |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2000 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2001 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2002 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2003 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2004 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2005 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2006 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2007 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2008 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2009 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2010 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2011 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2012 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2013 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2014 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2015 | 69,069 | 15,309 | 13,440 | 0 | 0 | 0 | 40,320 | 0 |
| 2016 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 42 |
| 2017 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 39 |
| 2018 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 21 |
| 2019 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 17 |
| 2020 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 13 |
| 2021 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 10 |
| 2022 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 8 |
| 2023 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 6 |
| 2024 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 3 |
| 2025 | 880,509 | 396,669 | 26,880 | 322,560 | 13,440 | 1,760 | 146,080 | 9 |

Early annual gold files contain 252 state and 40,068 county rows (84 causes × 3 demographics × 1/159 places). Late files contain 913 state and 145,167 county rows (83 causes × 11 demographics × 1/159 places). Each cause/demographic/place key was compared directly, so reconciliation also holds below these summarized totals. Across 168 masked place-years the 97,608 affected count cells equal `168 × 7 × 83`; those rows and their populations remain present.

## Reconciliation Checks

- Artifact freshness: PASS — all 2,195 discharge and 271 population data/config/request checksums match their structure reports; no unanalyzed file. Current input-derived and gold key/value sets agree.
- Contract freshness: PASS — contract emitted after the manifest and before validation; nine columns, enums, types and layout agree with current output; no `_metadata.json` dependency.
- Year coverage: PASS — every year 2000–2025, with no additional year.
- Row preservation: PASS — independently reconstructed all 2,105,920 served rows; no missing/extra keys or incorrect metric values, including all deliberate masks and derived rows.
- Column coverage: PASS — request `Times` -> year; source geography -> county FIPS/state NULL; race/ethnicity and sex -> demographic; Cause -> cause; the three named discharge measures -> the two rates and count; population module Population -> `num_population`. `tract_geoid` is a documented NULL constant. Payer, SES, deduplicated measures, percent measures and significance flags have valid exclusions for this family.
- Recode accuracy: PASS — explicit cause map, canonical demographic mappings and string FIPS preserve the intended meanings; no default-filled unknown/other categories.
- Asian-family demographic recodes (§5b): PASS — actual bronze publishes separate Asian and Native Hawaiian or Other Pacific Islander rows. Gold preserves the split non-Hispanic groups; no combined Asian/Pacific Islander rollup.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic of any race plus six non-Hispanic races plus the residual partition the total before deliberate masking; male/female form a separate category. No overlapping combined race rollup is present.
- Demographic collision aggregation before dedup (§5): N/A — the selected pairs and sex labels have no canonical collisions; repeated totals are separately cross-checked exclusions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified in every file.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the nine declared fields occur.
- Canonical column vocabulary (§16): PASS — health metric names and keys match their roles; no education-specific fields apply.
- Shared categorical utilities applied (§10a): N/A — no grade or subject columns. Shared demographic normalizer and geography-null rules are used.
- Tidy long format (§9): PASS — cause and demographic are row dimensions, not separate measure columns.
- FK keys present in dimension tables (§13): PASS — zero unmatched county or demographic keys; dimension keys are unique. No populated tract, district or school key.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — grain, filters and FKs are coherent, and cause overlap is declared `non_additive`; the crude-rate pooling declaration is incompatible with its per-100,000 units (Fix 1).
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL — stored values, Int32 year/Int64 counts/Float64 rates/string keys, source code-to-NULL handling, single measure family, collision guard, manifest statistics and validation satisfy the accuracy requirements; the erroneous pooling metadata remains a user-visible correctness defect.

## Spot Checks

Source row indices below are zero based. Source measure order is count, crude rate, adjusted rate.

### Check 1: Earliest year and withheld statewide adjusted rate

- Bronze: `data/bronze/health/oasis/dtt_discharge/2000/discharge_2000_detailed_c01_none.json.gz`, row 0, Georgia / All Causes: `944990`, `11486.024034850789`, `-3`.
- Transform path: `transform.py:291–303` -> `_hospital.build_year_without_race` -> shared cell decoder and population join; state geography nulling.
- Gold: `data/gold/health/hospital_discharges_by_cause/year=2000/states.parquet`, all/all: count 944,990, population 8,227,303, crude rate 11486.024034850789, adjusted rate NULL; both geography keys NULL.
- Result: MATCH — preserved count/crude rate; source-withheld adjusted rate remains NULL.

### Check 2: Last pre-ICD exclusion year

- Bronze: `data/bronze/health/oasis/dtt_discharge/2015/discharge_2015_detailed_c01_none.json.gz`, row 66, Georgia / Lack of Oxygen to the Fetus: `36`, `0.3532212601521677`, `0.3951948`.
- Transform path: `transform.py:198`, `291–303`; drop rule does not apply before 2016.
- Gold: `year=2015/states.parquet`, all/lack_of_oxygen_to_the_fetus: the same count and rates; population 10,191,912.
- Result: MATCH — legitimate earlier observations are preserved.

### Check 3: Explicit unavailable-cause exclusion

- Bronze: `data/bronze/health/oasis/dtt_discharge/2016/discharge_2016_detailed_c01_none.json.gz`, row 66, Georgia / Lack of Oxygen to the Fetus: JSON `null`, `0`, `0`. OASIS's null count means zero.
- Transform path: `transform.py:198`, `291–303` -> `_hospital.drop_rate_rows`, the recorded ICD-10-CM decision.
- Gold: no such 2016 row; the same disposition holds for every place/group and every year 2016–2025.
- Result: MATCH — authorized exclusion, not loss of nonzero source observations. All 17,600 excluded rows were checked to have only zero/NULL discharge counts and rates; population is not a criterion for this exclusion.

### Check 4: Latest-year source suppression

- Bronze: `data/bronze/health/oasis/dtt_discharge/2025/discharge_2025_detailed_c01_none.json.gz`, row 160, Appling / Accidental Shooting: `1`, `-5`, `-5`.
- Transform path: `transform.py:291–303` -> decoder; explicit cause recode and county FIPS mapping.
- Gold: `year=2025/counties.parquet`, `13001`, all/accidental_shooting: count 1, population 19,100, both rates NULL.
- Result: MATCH — small published count retained; withheld rates not recomputed in stored gold.

### Check 5: Pre-2016 ethnicity disposition

- Bronze: `2000/discharge_2000_detailed_c01_race-eth.json.gz` and `2015/discharge_2015_detailed_c01_race-eth.json.gz` under the discharge directory: Georgia / All Races / All Causes has Hispanic and Not Hispanic JSON null counts (decoded zero); Unknown ethnicity equals all ethnicity, respectively 944,990 and 1,009,191.
- Transform path: `transform.py:176`, `291–303` -> `_hospital.check_ethnicity_unrecorded`, then the no-race year builder.
- Gold: only all/male/female demographics before 2016; no fabricated zero-valued known-race observations.
- Result: MATCH — documented exclusion is supported by actual source values and the run's per-place guard.

### Check 6: Race partition and concrete residual recomputation

- Bronze: `data/bronze/health/oasis/dtt_discharge/2025/discharge_2025_detailed_c01_race-eth.json.gz`, Georgia / All Causes. Total 1,143,661; Hispanic any race 76,653; non-Hispanic White 570,162, Black 388,698, Asian 23,019, American Indian/Alaska Native 2,353, Pacific Islander 535, Multiracial 39,022.
- Transform path: `transform.py:291–303` -> `_rate_topic.race_eth_rows` and `add_race_unknown`; `transform.py:419–427` applies the place-year quality mask only where the unknown share exceeds 20%.
- Gold: `year=2025/states.parquet`, all cause: each named group matches its source count. Their sum is 1,100,442; `1,143,661 - 1,100,442 = 43,219`, exactly the gold `race_unknown` count and the source's Unknown-ethnicity total. Its population and rates are NULL. Asian and Pacific Islander remain separate.
- Result: MATCH — formula-level trace of the added residual row. The 3.78% unknown share does not mask Georgia.

### Check 7: Stored crude rate versus declared pooling formula

- Bronze: `data/bronze/health/oasis/dtt_discharge/2024/discharge_2024_detailed_c01_none.json.gz`, row 0, Georgia / All Causes: count 1,105,975, crude rate 9871.06808441971, adjusted code -3. `data/bronze/health/oasis/dtt_population/2024/population_2024_none.json.gz` supplies population 11,204,208.
- Transform path: `transform.py:953` emits the count/population `pooled_rates` entry; the quality check at `transform.py:717–732` instead uses count × 100000 / population.
- Gold: `year=2024/states.parquet` correctly stores 9871.06808441971. Applying the declared quotient gives `1105975 / 11204208 = 0.09871068084419711`. The existing MCP calculation at `src/mcp/tools.py:1803–1816` uses that quotient, without a factor.
- Result: MISMATCH — source and stored gold agree; the contract recipe would produce a value 100,000 times smaller than the named metric (Fix 1).

## Required Fixes

### Fix 1: Stop declaring an unscaled quotient for the per-100,000 crude rate

- **Severity**: HIGH
- **Issue**: The transform declares `discharge_rate_per_100k` as a `pooled_rates` quotient of `num_discharges / num_population`, but that declaration's implemented meaning is an unscaled ratio of sums. The metric is actually that quotient multiplied by 100,000. A downstream weighted-rate request would therefore return the wrong scale even for one row, and likewise when combining counties. The correct stored rates do not protect consumers that follow the emitted machine-readable recipe.
- **Evidence**: Bronze `data/bronze/health/oasis/dtt_discharge/2024/discharge_2024_detailed_c01_none.json.gz` row 0 publishes count `1105975` and crude rate `9871.06808441971`; population bronze publishes `11204208`. Gold `data/gold/health/hospital_discharges_by_cause/year=2024/states.parquet`, demographic/cause `all`/`all`, preserves those values. `transform.py:953` emits `{column: discharge_rate_per_100k, numerator: num_discharges, denominator: num_population}`. The emitted ODCS contract contains that exact entry. The current registry `PooledRate` and emitter support only those three names; `src/mcp/tools.py:1803–1816` computes `SUM(num_discharges) / SUM(num_population)` with no scaling, yielding `0.09871068084419711` for this row. The transform's own quality SQL correctly multiplies by `100000`, demonstrating the disagreement within the authored metadata.
- **Location**: `src/etl/health/oasis/hospital_discharges_by_cause/transform.py:953`; related pooling claim at `transform.py:555`.
- **Suggested fix**: With the current three-field pooling schema, omit this invalid `pooled_rates` entry from `emit_contract()` and revise the associated usage claim so it does not promise automatic pooling. Keep the source-backed per-100,000 gold values, units, and explicit `SUM(num_discharges) * 100000 / SUM(num_population)` guidance. Restore a machine-readable pooling declaration only when the shared schema and consumers can represent and apply the factor; adding an unsupported `scale` key here alone will fail the emitter. Re-run the transform and validate that the emitted contract no longer directs consumers to the unscaled formula. If scaled pooling support is added centrally instead, verify a single-row pooled result and a county rollup both reproduce the published per-100,000 rate.

## Notes

- This is a complete value/key reconciliation of this topic's selected source family, not a sample-only audit: zero missing/extra gold keys; zero mismatched source-derived values; maximum absolute difference for both rates was zero.
- The shared `_hospital.py` mtime is later than this run's manifest. The topic transform itself predates the run, and independent reconstruction from current source/configuration and the current documented rules matches every output value and exclusion. No behavioral gold staleness was found; the later shared-helper timestamp alone was not treated as proof of changed output.
- Validation checks stored data arithmetic and successfully detects many source errors, but does not validate that a pooling declaration reproduces its metric. Its passing result therefore does not contradict Fix 1.
- The health topic is unapproved; this report proves the contract/consumer calculation defect locally and does not claim a live endpoint currently serves this topic. No service was started or changed.
- Publisher revisions, external clinical validity, and the legal correctness of the recorded ICD exclusion decision were outside this local bronze-to-gold audit. Authorized source limitations and masks were evaluated as recorded project rules.
