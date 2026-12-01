# Data Review: dementia_hospital_discharges

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 401,280 stored gold rows and 1,605,120 metric cells reconcile with bronze and the documented masks. The transform nevertheless emits a pooled-rate declaration that produces a rate 100,000 times too small and enables reconstruction of source-withheld rates.

## Summary

- Review date: 2026-10-30
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — both shared bronze inventories pass checksums; the passing validation is newer than the manifest, and both are newer than the current transform.
- Independently read every one of the 40 discharge responses feeding this topic, their request bodies, all 30 population responses needed for 2016–2025, and all 20 gold Parquet files. Reconstructed the complete expected output in memory without invoking the transform or writing intermediate files.
- Finding concerns executable contract semantics, not a mismatch in stored Parquet values. No early-stop condition applied.

## Files Reviewed

- Transform: `src/etl/health/oasis/dementia_hospital_discharges/transform.py`
- Contract: `contracts/health/dementia_hospital_discharges.odcs.yaml`
- Bronze discharge inputs: `data/bronze/health/oasis/dtt_dischargeadrd/{2016..2025}/dischargeadrd_{year}_adrdcauses_c01_none.json.gz`, `..._c01_race-eth.json.gz`, `..._c02_race-eth.json.gz`, and `..._c01_sex.json.gz`, with their `.request.json` sidecars.
- Bronze population inputs: `data/bronze/health/oasis/dtt_population/{2016..2025}/population_{year}_{none,race-eth,sex}.json.gz`, with their request sidecars.
- Bronze configuration: the saved page scripts and cause, time, geography, race, ethnicity, sex and measure catalogs; both shared directories' `bronze-data-structure.md` reports.
- Gold files: `data/gold/health/dementia_hospital_discharges/year={2016..2025}/{counties,states}.parquet` (20 files).
- Manifest: `data/gold/health/dementia_hospital_discharges/_transform_manifest.json`
- Validation report: `data/gold/health/dementia_hospital_discharges/_validation.json`
- Shared transformation logic: `src/etl/health/oasis/_rate_topic.py`, `_hospital.py`, `_adrd.py`, and `_dtt.py`.
- Contract/serving evidence: `src/utils/contract_emitter.py`, `src/utils/contract_reader.py`, `src/api/registry.py`, `src/mcp/tools.py`, and `src/datatalk/pooled.py`.
- Supporting standards: `AGENTS.md`/`CLAUDE.md`, `src/etl/CLAUDE.md`, `src/etl/health/CLAUDE.md`, `docs/contract-creation.md`, `docs/codex-review-contract.md`, and the cleaning-standards/checklist and bronze/transform/review/fix/full-pipeline skill instructions.
- Prior review reports were not read to develop these findings.

## Contract Verification

- Schema/parquet column match: PASS — all nine column names, order and actual data types match the contract and the current transform's `column_specs()` declaration.
- Column roles and grain: PASS — natural key is `(year, county_fips, tract_geoid, demographic, cause)`; no duplicate gold keys. State geography keys and all tract keys are NULL as required.
- Metric units and derived quality checks: PASS for stored data — both rates correctly use `rate_per_population`; counts use `count`. All four metrics have non-negative checks. The age-adjusted headline metric has no `metric_component`, as required by the health-domain decision. The incompatible pooled-rate declaration is Fix 1.
- Categorical enums: PASS — the actual 24 causes and 11 demographics exactly equal the contract enums. Both new served F02 subcodes begin in 2022. No inferred fallback category appears.
- Detail levels and layout metadata: PASS — `counties`/`states`, county default, year partitioning, path template, local layout and 2016–2025 coverage agree.
- Foreign-key descriptors: PASS — county and demographic FKs resolve to the global dimensions, with unique dimension keys; tract FK is correctly declared but never populated.
- Schema hash/version consistency: PASS — recomputing the emitter's schema hash gives `3ae263aa58624bfb14e323ae5f7f606b607e51e86b6a7e61135629a88ef6773c`, exactly the contract's value; version is `1.0.0`. Pooling metadata is outside that hash, so hash equality does not establish its correctness.
- Pooled-rate semantics: FAIL — the declared ratio lacks the rate's 100,000 multiplier and has no eligibility condition retaining source-withheld rates as NULL. See Fix 1.

## Validator Verification

- `_validation.json` fresh + passing: PASS — `passed: true`; validation `2026-10-30T04:19:33.794463+00:00` follows manifest `2026-10-30T04:19:33.543997+00:00`. Transform modification time is `2026-10-30T03:31:41.800339+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — 22 reported passes, zero failures, zero warnings. Independently executed all 34 contract SQL checks against the actual gold in an in-memory DuckDB connection: `non_empty` returns 401,280 and satisfies `mustBeGreaterThan: 0`; the other 33 checks return their required zero violations.
- Validator warnings explained: N/A — none reported.
- §15b quality-check coverage (cross-column invariants authored): PASS for the stored fact table — crude-rate/count/population identity, small-cell rate withholding, zero-event behavior, population consistency, cause hierarchy and containment, race/sex partitions, county/state reconciliation, structural grid, new-code years and both directions of the race mask are enforced. These SQL checks do not test the downstream pooled-rate metadata.

## Manifest Verification

- Files processed coverage: PASS for the primary response inventory — exactly 40 expected discharge responses appear, with matching filenames, years, breakdowns and decoded row counts. Population dependencies are recorded as 8,050 rows read per year in `notes.derived_rows`, rather than individual `files_processed` entries; all 30 were separately inspected and reconciled in this audit.
- Categorical and recode coverage: PASS — every observed cause is covered by the explicit 25-label map; the intentionally excluded anxiety code is absent from the served 24-value enum. Both categorical mappings have `unmapped_count: 0`. Raw race/ethnicity/sex values were inspected directly.
- Row-count reconciliation: PASS — actual total 401,280 matches the manifest exactly. The difference between net filtering and explicit filtering is the 40,000 derived race-unknown rows, not unexplained loss.
- Metric stats sanity: PASS — all per-year metric minima, maxima, non-null counts and null counts match actual gold. No negative metric survives. Overall NULL counts: adjusted rate 169,100; crude rate 88,438; discharges 12,222; population 36,480.
- Read-loss accounting: PASS — gzipped JSON uses the topic's decoder rather than the tabular reader; every response's value-array length equals headers × requested measures. No read-loss event is present or needed for these successful, exact-shape reads.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the shared discharge directory has 60 responses, 60 request sidecars and 11 configuration files. Forty responses feed this rate topic; the 20 SES/payer responses are explicitly outside its scope. The population directory has 130 responses, 130 sidecars and 11 configurations; this topic reads the 30 all-age none/race-eth/sex responses for its ten years. Earlier years and age-crossed responses are outside this topic's scope. Both profile/checksum gates pass: 131 discharge files and 271 population files, no unanalyzed files.
- Filter accounting: PASS — all removals are accounted for below. Excluded cause rows all have source count zero; no nonzero observation is discarded. Race masks change cells, not rows.
- Join accounting: PASS — the race/ethnicity selection lookup has eight unique pairs (one total and seven known groups), so its inner join implements an explicit population partition without multiplication. Each year's population lookup has exactly 1,600 unique `(place, demographic)` keys. All 40,000 direct observation rows match it; only the 4,000 deliberately derived race-unknown rows lack a population. The 159 county-name/FIPS entries match unique county-dimension keys, with Georgia assigned NULL geography. The race-mask lookup has unique county-year keys and preserves the full grid. An additional independent audit of all 152,950 Selected Causes Total rows found no duplicate raw header keys, unmatched grouped keys, or count discrepancies in its summary-check join.
- Deduplication accounting: PASS — no duplicate selected source observation key and no duplicate gold natural key. The 8,000 repeated total rows per year are explicitly compared with the none request and removed; all compared metric values agree. The later guarded deduplication is a no-op.
- Aggregation/unpivot accounting: PASS — bronze is already long. Four thousand race-unknown rows per year are derived as total minus the seven mutually exclusive groups before cause exclusions. No cause rollup or age-adjusted rate is synthesized. Concrete residual recomputation appears in Check 5.

Per-file ledger is identical in all ten years; both cause batches were inspected in every year:

| Discharge response | Decoded rows | Summary rows removed | Non-platform race cells removed | Repeated totals removed | Direct rows retained |
| --- | ---: | ---: | ---: | ---: | ---: |
| `c01_none` | 4,186 | 186 | 0 | 0 | 4,000 |
| `c01_race-eth` | 115,920 | 39,120 | 57,600 | 2,400 | 16,800 |
| `c02_race-eth` | 79,695 | 28,495 | 38,400 | 1,600 | 11,200 |
| `c01_sex` | 16,744 | 4,744 | 0 | 4,000 | 8,000 |
| Total per year | 216,545 | 72,545 | 96,000 | 8,000 | 40,000 |

After adding 4,000 race-unknown rows, each year has 44,000 candidate rows. Cause exclusions and final files reconcile as follows:

| Year | Cause rows excluded | State rows | County rows | Gold rows | Counties with race mask |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2016 | 5,280 | 242 | 38,478 | 38,720 | 28 |
| 2017 | 5,280 | 242 | 38,478 | 38,720 | 19 |
| 2018 | 5,280 | 242 | 38,478 | 38,720 | 6 |
| 2019 | 5,280 | 242 | 38,478 | 38,720 | 7 |
| 2020 | 5,280 | 242 | 38,478 | 38,720 | 1 |
| 2021 | 5,280 | 242 | 38,478 | 38,720 | 2 |
| 2022 | 1,760 | 264 | 41,976 | 42,240 | 4 |
| 2023 | 1,760 | 264 | 41,976 | 42,240 | 1 |
| 2024 | 1,760 | 264 | 41,976 | 42,240 | 2 |
| 2025 | 1,760 | 264 | 41,976 | 42,240 | 8 |

The complete ledger is `2,165,450 - 725,450 - 960,000 - 80,000 + 40,000 - 38,720 = 401,280`. The manifest's `total_filtered_explicit = 1,804,170`; net `total_filtered = 1,764,170` subtracts the 40,000 derived rows. Each demographic has 3,520 rows/year through 2021 and 3,840 thereafter; each served cause has 1,760 rows in each year it exists.

Cell masks also reconcile exactly: 5,078 crude-rate cells are NULLed for zero population; the 78 county-years above 20% unknown race/ethnicity account for 12,222 discharge-count cells, 11,586 crude-rate cells and 7,055 adjusted-rate cells NULLed. Their populations and rows remain. No blanket small-cell count suppression is added.

## Reconciliation Checks

- Artifact freshness: PASS — current inventories/checksums, exact input coverage, current schema and passing runtime artifacts agree.
- Contract freshness: PASS — current `column_specs()` names agree with actual gold, contract schema hash recomputes exactly, and contract emission/validation follow the current transform. No `_metadata.json` dependency.
- Year coverage: PASS — every year 2016–2025; no other gold year. All request years match folders and expected input years.
- Row preservation: PASS — exhaustive key-set comparison has zero missing, unexpected or duplicated gold rows after the documented exclusions/derivations.
- Column coverage: PASS — all in-scope fact keys, categoricals and three discharge metrics survive. Population's two percentage measures are explicitly non-gold fields. SES and payer data remain outside this topic by the recorded domain decisions.
- Recode accuracy: PASS — reviewed all 25 cause-map entries and every observed race/ethnicity/sex label. No fallback or collision changed meaning.
- Asian-family demographic recodes (§5b): PASS — raw responses explicitly distinguish `Asian` and `Native Hawaiian or Other Pacific Islander`; the gold split is correct and no combined rollup exists.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — Hispanic includes every race; white, black, Asian, American Indian/Alaska Native, Pacific Islander and multiracial rows are non-Hispanic. Race-unknown is their residual. Sex is a separate demographic category. No overlapping race-only source totals are served.
- Demographic collision aggregation before dedup (§5): N/A — the selected source pairs map one-to-one; no demographic alias collision exists.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `county_fips`, `tract_geoid`, `demographic`, `cause`, adjusted rate, crude rate, discharge count, population.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — no extraneous label or crosswalk attributes.
- Canonical column vocabulary (§16): PASS — counts use `num_`; population-scaled rates explicitly name `per_100k`; no redundant percentage suffix.
- Shared categorical utilities applied (§10a): N/A for grades/subjects; neither is present. Demographics use the shared normalizer through the rate helper.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one row per place/year/demographic/cause; metrics remain one discharge-event family.
- FK keys present in dimension tables (§13): PASS — all 159 county FIPS and all 11 demographic values resolve; dimension PK duplicate counts are zero. Education FKs are absent; tract keys are all NULL.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL solely for pooled-rate scale/withholding (Fix 1). Grain, totals, filter vocabularies and FK descriptors are otherwise coherent; overlapping causes are correctly declared non-additive.
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL solely for the executable pooled-rate metadata. Stored years are Int32, IDs/categoricals strings, counts Int64 and rates Float64. Pre-export validation, null-spike checks, manifest statistics and the final generic validator are present. Source rates are retained at their published per-100,000 scale; their negative codes become NULL, and source JSON null counts become real zeroes.

Field lineage, independently reconciled over the entire output:

| Gold field | Bronze origin and operation |
| --- | --- |
| `year` | Single request `Times` value, matching folder/filename; cast Int32 |
| `county_fips` | Response Geography -> saved geography catalog -> county dimension; Georgia -> NULL |
| `tract_geoid` | Documented NULL constant: this module has no tract output |
| `demographic` | None-request all, explicit race/ethnicity pairs, sex labels, or computed unknown residual |
| `cause` | Explicit source-label map; anxiety excluded throughout; two new F02 codes excluded before 2022 |
| `age_adjusted_discharge_rate_per_100k` | Source Age-Adjusted Hospital Discharge Rate, negative codes -> NULL, documented race mask |
| `discharge_rate_per_100k` | Source Hospital Discharge Rate, negative codes -> NULL, zero-population and race masks; no division by 100 |
| `num_discharges` | Source Hospital Discharges, JSON null -> 0; unknown residual where applicable; documented race mask |
| `num_population` | Same-year Population response at the exact place/demographic; unknown-race denominator stays NULL |

## Spot Checks

Source row numbers below are one-based response `rowHeaders` positions, not spreadsheet line numbers. Rates are shown at source precision or rounded for readability; exhaustive comparisons used a tolerance of 1e-12.

### Check 1: Earliest year, published statewide total

- Bronze: `data/bronze/health/oasis/dtt_dischargeadrd/2016/dischargeadrd_2016_adrdcauses_c01_none.json.gz`, row 1, Georgia / All ADRD Causes: 3,839 discharges, crude rate `37.20452974598581`, adjusted rate `39.3688033`. Population response supplies 10,318,636.
- Transform path: `build_gold()` -> shared `build_year()`, population lookup, `finish_year()` and export.
- Gold: `year=2016/states.parquet`, demographic `all`, cause `all`, both geography keys NULL: identical count, rates and population. Disposition: preserved and enriched.
- Result: MATCH

### Check 2: Latest year and explicit county lookup

- Bronze: `data/bronze/health/oasis/dtt_dischargeadrd/2025/dischargeadrd_2025_adrdcauses_c01_none.json.gz`, row 1: Georgia 4,484 discharges, crude `39.67176831687303`, adjusted `32.5244296`, population 11,302,748. Separately, 2024 `..._c01_none.json.gz` row 859: Cobb 216, crude `27.380624912058757`, adjusted `24.9658259`, population 788,879.
- Transform path: strict cause map, county catalog lookup and same-year population join.
- Gold: 2025 state total is identical; 2024 Cobb appears once at FIPS `13067` with the same four metric values. Disposition: preserved with correct geography.
- Result: MATCH

### Check 3: Race/ethnicity selection and the sex request shape

- Bronze: 2024 `dischargeadrd_2024_adrdcauses_c01_race-eth.json.gz`, row 163, Georgia / Black or African-American / All ADRD Causes / Not Hispanic: 1,179, crude `33.82853837473241`, adjusted `36.2746574`; matching population 3,485,223. The same year's `..._c01_sex.json.gz`, row 2, Georgia / All ADRD Causes / Male: 2,048, crude `37.81692214939715`, adjusted `35.656668`, population 5,415,565.
- Transform path: shared `race_eth_rows()` chooses the non-Hispanic pair and normalizes to `black`; `sex_rows()` normalizes to `male`. Neither request's repeated all row is retained a second time.
- Gold: 2024 state rows `black/all` and `male/all` have those exact values. Disposition: recoded and preserved.
- Result: MATCH

### Check 4: Published small count and withheld rates

- Bronze: `data/bronze/health/oasis/dtt_dischargeadrd/2016/dischargeadrd_2016_adrdcauses_c01_race-eth.json.gz`, row 403, Georgia / Native Hawaiian or Other Pacific Islander / All ADRD Causes / Not Hispanic: `[1, -5, -5]`; population is 5,981.
- Transform path: decoder preserves count 1, converts each -5 to NULL, and normalizes the separate Pacific Islander group.
- Gold: 2016 state `pacific_islander/all`: count 1, population 5,981, both rates NULL. Stored disposition is correct. The pooled declaration can undo this withholding; see Fix 1 and Check 8.
- Result: MATCH for bronze -> stored gold

### Check 5: Formula-level residual recomputation

- Bronze: Georgia 2016 all-ADRD total is 3,839. Known-group counts from that year's race/ethnicity response are white 2,421, black 888, Hispanic 28, Asian 22, multiracial 48, American Indian/Alaska Native 1 and Pacific Islander 1.
- Transform path: shared `add_race_unknown()` computes `3839 - (2421 + 888 + 28 + 22 + 48 + 1 + 1) = 430`; it supplies no population or rate.
- Gold: 2016 state `race_unknown/all` is 430, with population and both rates NULL. The same recomputation matched every place/year/cause residual before the race mask. Disposition: valid aggregation/subtraction.
- Result: MATCH

### Check 6: Explicit >20% unknown-race mask

- Bronze: 2016 race-eth response row 5,123, Barrow / White / All ADRD Causes / Not Hispanic: count 12, crude `21.875455738661223`, adjusted `23.513798`. Barrow's all count is 17 and its unknown residual is 4; `4 / 17 = 23.5294%`. Its non-Hispanic white population is 54,856.
- Transform path: `mask_race()` at transform line 717 delegates to the shared county-year threshold mask.
- Gold: 2016 county `13013`, demographic `white`, cause `all`: all three discharge metrics NULL, population 54,856 retained; row retained. Disposition: source-backed mask required by the recorded domain decision.
- Result: MATCH

### Check 7: Negative/disposition traces for excluded causes

- Bronze: 2021 `dischargeadrd_2021_adrdcauses_c01_none.json.gz`, row 7, Georgia / Dementia with Mood Disturbance: count JSON null (source zero), rates `[0, 0]`. The same row shape is zero throughout the pre-2022 inputs. Anxiety is zero in every place, year and selected demographic; 2024 none-response row 5 is an example.
- Transform path: `DROP` at lines 245–254 and the hospital helper exclude the two October-2022 F02 codes before 2022, and exclude anxiety throughout. All removed source counts were independently checked as zero.
- Gold: no mood/psychotic rows before 2022; both exist from 2022 onward. No anxiety row exists. Disposition: intentional exclusion, 5,280 candidate rows/year through 2021 and 1,760 thereafter, including computed unknown rows.
- Result: MATCH

### Check 8: Executable pooled-rate declaration

- Bronze: 2024 all-ADRD none-response counts are Cobb 216 and Fulton 342; population inputs are 788,879 and 1,090,468. The published statewide total is 4,057 / 11,204,208 × 100,000 = `36.20960981802551`.
- Transform path: `emit_contract()` line 1535 declares the crude rate as the unscaled count/population ratio. `src/mcp/tools.py`'s pooled branch computes `SUM(num_discharges) / SUM(num_population)` over rows carrying both parts, without checking whether the rate is NULL. `src/datatalk/pooled.py` consumes this result without applying a multiplier.
- Gold: Cobb+Fulton count sum 558 and population sum 1,879,347 yield the correct crude rate `29.69116400536995` per 100,000. Executing the current consumer's SQL expression against these actual gold rows yields `0.0002969116400536995` before presentation rounding. The statewide one-row formula similarly yields `0.0003620960981802551` instead of the stored `36.20960981802551`. On Check 4's suppressed row the formula returns `0.00016719612104999163` despite the stored rate being NULL.
- Result: MISMATCH — declaration versus source/gold metric semantics; Fix 1.

## Required Fixes

### Fix 1: Remove the incompatible pooled-rate declaration

- **Severity**: HIGH
- **Issue**: `emit_contract()` advertises `discharge_rate_per_100k` as a plain ratio of discharge count to population. The current pooled-rate contract/consumer supports an unscaled ratio only, so aggregation understates this metric by a factor of 100,000. It also admits rows with a NULL source rate whenever count and population exist, enabling a rate to be reconstructed where OASIS explicitly withheld it. Both behaviors contradict this transform's source scale and withholding semantics.
- **Evidence**: Bronze `data/bronze/health/oasis/dtt_dischargeadrd/2024/dischargeadrd_2024_adrdcauses_c01_none.json.gz` supplies Cobb/Fulton counts 216/342; matching population bronze supplies 788,879/1,090,468. Their identical gold values imply `558 * 100000 / 1879347 = 29.69116400536995`. The contract emitted by transform line 1535 instead instructs the actual pooled branch in `src/mcp/tools.py:1803` to divide the sums without a multiplier, yielding `0.0002969116400536995` in a read-only SQL reproduction. For withholding, the 2016 race-eth response row 403 is `[1, -5, -5]`; gold correctly stores count 1, population 5,981 and crude rate NULL. The same pooled expression nevertheless emits a non-NULL ratio because it checks only count/population. No post-query scaling or source-rate eligibility check repairs either issue in the inspected consumer path.
- **Location**: `src/etl/health/oasis/dementia_hospital_discharges/transform.py:1535`
- **Suggested fix**: Remove this `pooled_rates` entry from `emit_contract()` while the supported declaration has only `column`, `numerator` and `denominator`. Keep the source-published gold rates at their correct per-100,000 scale and keep withheld cells NULL. Reintroduce automated pooling only after the contract/consumer can explicitly represent the 100,000 multiplier and source-rate eligibility/withholding rules; that broader serving change is outside this transform-only review. Do not compensate by rescaling counts, populations or stored source rates. Re-run the transform and its validation to regenerate the contract after the edit.

## Notes

- Only this report was written. Transform, contracts, bronze, gold, runtime validation and other reviews were left unchanged.
- The independent SQL reproduction exercises the inspected consumer formula against current gold. No live API request, deployment or approval was performed; the finding concerns behavior enabled when this contract is consumed.
- The pre-existing modified contract was audited as found on disk. Its schema, hash and emission time agree with the current transform output; its working-tree modification alone is not evidence of staleness.
- Population file-level provenance is less explicit than primary-response provenance: filenames are absent from `files_processed`, while row totals are retained in manifest notes. This review directly verified their inventory, checksums, join uniqueness and all resulting population values; no population loss or fabrication was found.
- Fingerprints at review: contract SHA-256 `5a686e5d63c8f4c31561c6699a0fda8660549c15236c4a72babb33c2347ccba2`; manifest SHA-256 `72745b91432e29be5222b878af849bb1c7e5c9914efa293f42cae525bc3dd43e`.
