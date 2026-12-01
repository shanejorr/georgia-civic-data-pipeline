# Data Review: risk_behaviors

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 11,772 gold rows and 37,224 published numeric cells reconcile to bronze; the emitted contract incorrectly says these all-adult measures cover different populations and have different denominators.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review, including the shared `src/etl/health/cdc_places/_places.py` implementation.
- Artifact freshness: FRESH — all four bronze checksums match the structure report, both CSVs match the manifest, current transform/helper precede the manifest, and validation follows it.
- Accounting method: independently parsed every CSV record with Python's CSV reader, reconstructed the expected natural keys and six metrics using decimal division by 100, and compared every expected key/value/NULL with the actual Parquet. No missing keys, extra keys, duplicate keys, value mismatches, or NULL mismatches.
- Independently audited every join's cardinality and unmatched keys. Replayed the existing read/build steps in memory and rebuilt the entire contract in memory; both reproduce the current artifacts exactly. No export or artifact-writing entry point was run.
- The one required correction concerns served population semantics, not the numeric transformation. The existing overlap warning is appropriate; its additional claim that these measures have different adult populations is inaccurate.

## Files Reviewed

- Transform: `src/etl/health/cdc_places/risk_behaviors/transform.py`
- Shared implementation: `src/etl/health/cdc_places/_places.py`
- Contract: `contracts/health/risk_behaviors.odcs.yaml`
- Shared bronze directory, resolved from the topic's `bronze:` entry: `data/bronze/health/cdc_places/places/`
- Bronze data: `places_county_2025_release_swc5-untb.csv` (12,720 records; 22 columns) and `places_tract_2025_release_cwsq-ngmh.csv` (111,359 records; 24 columns).
- Bronze documentation: `places_county_2025_release_metadata_swc5-untb.json`, `places_tract_2025_release_metadata_cwsq-ngmh.json`, and `bronze-data-structure.md` in that directory. The metadata JSONs describe the datasets; they contain no additional fact rows.
- Gold: `data/gold/health/risk_behaviors/year=2022/counties.parquet`, `year=2022/tracts.parquet`, `year=2023/counties.parquet`, and `year=2023/tracts.parquet`.
- Manifest: `data/gold/health/risk_behaviors/_transform_manifest.json`
- Validation report: `data/gold/health/risk_behaviors/_validation.json`
- Dimensions: `data/gold/_dimensions/counties.parquet`, `data/gold/_dimensions/tracts.parquet`, and their contracts under `contracts/_dimensions/`.
- Supporting references: `docs/codex-review-contract.md`, `docs/contract-creation.md`, `docs/health-data-sources.md` B1, root/ETL/health instructions, the prescribed pipeline and cleaning-standard skills/checklist, and relevant reader, transformer, metadata, contract-emitter, contract-reader and validator implementations.
- Publisher definitions: [CDC, Health Risk Behaviors](https://www.cdc.gov/places/measure-definitions/health-risk-behaviors.html), checked 2026-10-28 to resolve the population claim. Prior Claude/Codex review reports were not read.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly the contract's ten columns, in order: `year`, `county_fips`, `tract_geoid`, `measure`, `pct_adults`, `pct_adults_ci_lower`, `pct_adults_ci_upper`, `pct_adults_age_adjusted`, `pct_adults_age_adjusted_ci_lower`, `pct_adults_age_adjusted_ci_upper`.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, one categorical and six metrics; natural grain is `(year, county_fips, tract_geoid, measure)`. Exactly one geography FK is populated. `year` and `measure` have no NULL observations; the geography FKs are appropriately optional. Physical types are Int32, String, String, String, and six Float64 columns. Parquet's fields allow NULL storage; the contract and its SQL enforce the required values.
- Metric units and derived quality checks: PASS — all six metrics are bounded `proportion`, with six executable unit-interval checks. `pct_adults` is the single key metric. Model-based prevalence has no published case-count components; neither population context column is mislabeled as a component or used to manufacture counts.
- Categorical enums: PASS — four explicitly authored measures agree with actual bronze labels, manifest recodes and all gold distinct values. `measure` has no total and is the only key-metric grain contributor.
- Detail levels and layout metadata: PASS — `counties`/`tracts`, county default, year partitioning, correct path template and local/S3 servers; only 2022 and 2023 exist. Sleep is 2022, the other three measures 2023; `year_meaning`, examples and per-value coverage describe that split.
- Foreign-key descriptors: PASS — global `county_fips -> counties.county_fips` and `tract_geoid -> tracts.tract_geoid` agree with the dimension contracts. No school/composite education key applies.
- Schema hash/version consistency: PASS — version `1.0.0`; recomputed hash `39cacbc1bc865d42a472e127378901e655a05a65677de41aa94715e2a2e022e5` matches. An in-memory rebuild from the current transform's contract arguments equals the entire parsed contract, including quality SQL, prose, value coverage and metadata.
- Contract prose fidelity: FAIL — `limitations` says “denominators differ by measure”; `measure.description` and `non_additive.reason` say the measures cover different adults. These four definitions all cover adults 18 and older. See Fix 1. Model/uncertainty, source years, suppression, geography coverage and county-only adjustment descriptions otherwise agree with the inspected source.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-28T09:17:12.758191+00:00`; validation `2026-10-28T09:24:11.395447+00:00`; `passed: true`, 22 passes, zero failures and zero warnings. Transform mtime `09:17:07.385611+00:00` and shared-helper mtime `08:43:03.919392+00:00` precede both.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all are explicitly passing in the report. FK evidence resolves 159 county keys and 2,784 tract keys. Also executed the existing `check_contract_quality_sql` read-only against current gold: all 17 declared SQL checks pass.
- Validator warnings explained: N/A — none. The three adjusted metrics are NULL on 94.6% of each year's rows because those are tract observations, not failed casts or matches.
- §15b quality-check coverage (cross-column invariants authored): PASS — both confidence-interval containment checks, adjusted columns present only on county rows, crude trio present everywhere, exactly one geography, expected year per measure, complete county/tract grids with documented gaps, and the domain year floor are enforced. The behaviors overlap; no partition sum, subset ordering or crude/adjusted equality invariant is warranted. Correct SQL does not validate the population assertions in Fix 1.

## Manifest Verification

- Files processed coverage: PASS — both and only both source CSVs are listed, with exact record counts and column inventories. Each `files_processed.year` is 2023, deliberately the latest year in a mixed-year file; actual source and filtering counts are separately recorded for both years. The two metadata JSONs are documentation, not omitted observations.
- Categorical and recode coverage: PASS — every one of four observed `measureid` values is mapped, no fallback is used, and `unmapped_count` is zero. No unacknowledged `read_loss` event exists; independent CSV record and physical-line counts agree with parsed counts.
- Row-count reconciliation: PASS — 124,079 shared-source rows minus 111,671 rows belonging to sibling categories minus 636 adjusted rows folded into columns equals 11,772 gold rows. All per-year counts and explicit filter reasons agree exactly.
- Metric stats sanity: PASS — independently recomputed all six metrics' per-year non-NULL/NULL counts, minimum, maximum and mean; all 12 summaries match the manifest at its recorded precision. All 37,224 published numeric values have exactly one decimal place in source percent units; division by 100 therefore requires no loss beyond their existing publication precision.

Every explicit recode was checked against actual source labels:

| Bronze measureid | Actual bronze label | Gold measure | BRFSS year | Gold county / tract rows |
|---|---|---|---|---|
| BINGE | Binge drinking among adults | binge_drinking | 2023 | 159 / 2,784 |
| CSMOKING | Current cigarette smoking among adults | current_cigarette_smoking | 2023 | 159 / 2,784 |
| LPA | No leisure-time physical activity among adults | no_leisure_time_physical_activity | 2023 | 159 / 2,784 |
| SLEEP | Short sleep duration among adults | short_sleep_duration | 2022 | 159 / 2,784 |

## Row and Join Accounting

- Bronze file/year disposition: PASS — one 2025-release schema era, with county/tract variants, audited completely. Both data files feed the table; metadata JSONs supply documentation only. All other source categories have an explicit sibling-topic disposition.
- Filter accounting: PASS — only `categoryid != RISKBEH` records are excluded as other categories. Adjusted county rows are recorded as a reduction in row count, but their three values survive in the corresponding crude row. No observations are removed for metric values or demographics.
- Join accounting: PASS — all lookup right-hand keys are unique; no unintended multiplication or unmatched county pair. All known right-only rows are explained below.
- Deduplication accounting: PASS — zero duplicate source `(level, locationid, measureid, datavaluetypeid)` groups across all 124,079 rows, zero pivoted natural-key duplicates, and zero gold duplicates. `deduplicate_by_levels(..., sort_col='pct_adults')` changes 11,772 rows to 11,772 rows. No conflicting or all-NULL twins require a winner.
- Aggregation/unpivot accounting: PASS — no arithmetic aggregation, geographic rollup or unpivot. The only row collapse is 636 crude/adjusted county pairs becoming 636 six-metric rows. Check 1 recomputes an entire pair. Coverage cross joins construct expected sets only and create no fact observations.

The complete file/year ledger is:

| File level | Source year | CSV records | Other categories excluded | Risk-behavior long rows | Adjusted rows folded into columns | Final gold rows |
|---|---:|---:|---:|---:|---:|---:|
| County | 2022 | 1,590 | 1,272 | 318 | 159 | 159 |
| County | 2023 | 11,130 | 10,176 | 954 | 477 | 477 |
| Tract | 2022 | 13,919 | 11,135 | 2,784 | 0 | 2,784 |
| Tract | 2023 | 97,440 | 89,088 | 8,352 | 0 | 8,352 |
| **Total** | | **124,079** | **111,671** | **12,408** | **636** | **11,772** |

The 111,671 out-of-topic rows comprise HLTHOUT 37,223; PREVENT 21,714; DISABLT 21,714; SOCLNEED 21,714; and HLTHSTAT 9,306. Their exclusion matches the source-category split, including the single missing TEETHLOST tract estimate in the shared source; it does not remove any risk-behavior estimate.

Join and lookup accounting covers the shared reader and coverage-note calculations, as well as the fact-producing pivot:

| Join / lookup | Left rows | Right rows / unique keys | Result rows | Unmatched and disposition |
|---|---:|---:|---:|---|
| Tract source -> measure pins | 111,359 | 40 / 40 | 111,359 | 0 left; 0 right |
| Tract source -> value-type labels | 111,359 | 2 / 2 | 111,359 | 0 left; unused right label is age-adjusted, unavailable at tract level |
| Tract source -> category labels | 111,359 | 6 / 6 | 111,359 | 0 left; 0 right |
| County source -> measure pins | 12,720 | 40 / 40 | 12,720 | 0 left; 0 right |
| County source -> value-type labels | 12,720 | 2 / 2 | 12,720 | 0 left; 0 right |
| County source -> category labels | 12,720 | 6 / 6 | 12,720 | 0 left; 0 right |
| Distinct tract source geographies -> tract dimension | 2,784 | 2,796 / 2,796 | 2,784 | 0 left; 12 documented right-only tracts; county/GEOID/name mismatches 0 |
| Distinct county source geographies -> county dimension | 159 | 159 / 159 | 159 | 0 left/right; county-name mismatches 0 |
| Crude rows LEFT JOIN adjusted rows | 11,772 | 636 / 636 | 11,772 | 0 unmatched county crude rows; 0 orphan adjusted rows; 11,136 tract rows appropriately lack adjustment |
| Coverage note: tract observations -> tract/county crosswalk | 11,136 | 2,796 / 2,796 | 11,136 | 0 left; same 12 unused dimension tracts |
| Coverage note: county observations -> tract min/max by county/measure | 636 | 636 / 636 | 636 | 0 left/right |

The pivot joins on `(level, geo_id, year, measureid)` with matching string geography IDs and Int32 years. All three source-label lookups preserve the full source count. Dimension joins validate geography only; they do not attach names or multiply fact rows. Coverage grids are 159 × 4 = 636 and (2,796 − 12) × 4 = 11,136, with no missing in-scope tract/measure pairs. Independently confirmed the note that 31 of 636 county estimates fall outside their own tract min/max; those are published separate model estimates, not invalid averages created here.

## Reconciliation Checks

- Artifact freshness: PASS — all four recorded bronze SHA-256 values match, no unanalyzed input file exists, source inventory/columns/counts match the manifest, and exactly four expected Parquets exist. No stale release/year/detail file is present.
- Contract freshness: PASS — full in-memory contract regeneration is identical; schema hash and all actual Parquet schemas agree. No legacy metadata artifact was used.
- Year coverage: PASS — sleep's 2,943 rows are 2022; the other three measures' 8,829 rows are 2023. No year is inferred from the release filename. Different yearly means reflect different measures, not a trend or scale shift.
- Row preservation: PASS — exhaustive independent comparison found 0 missing keys, 0 extra keys, 0 duplicate keys, 0 numeric mismatches and 0 NULL mismatches. All 12,408 relevant source records have a preserved-row or paired-column disposition.
- Column coverage: PASS — every source key, measure category and metric has the lineage below. Published statistic type is preserved through distinct crude/adjusted metric columns; omitting a `prevalence_type` categorical therefore loses no information.
- Recode accuracy: PASS — all four map entries and their full/short source labels agree; strict lookup has no fallback. County/tract level is determined by the pinned source file, not ambiguous `locationname` values.
- Asian-family demographic recodes (§5b): N/A — no demographic breakdown or Asian-family column exists in either source or gold.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic axis; behavior overlap is explicitly declared through `measure`.
- Demographic collision aggregation before dedup (§5): N/A — no demographic normalization/collision.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — actual order matches the ten-column schema above; no demographic column is needed.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the two required natural geography FKs, year, measure and six metrics remain. `tract_geoid` is the required FK, not an extraneous crosswalk attribute.
- Canonical column vocabulary (§16 — `num_tested`, `grade_level`, `subject`, `indicator_score`, proficiency-band names, `_or_above`, rate columns without `_pct`, etc.): PASS — proportion metrics use `pct_`; no forbidden variant. Education-specific vocabulary is inapplicable.
- Shared categorical utilities applied (§10a — `normalize_grade_column`, `apply_subject_normalization` when the gold output has those columns): N/A — no grade or academic subject.
- Tidy long format (§9 — no demographics/years/components as column names): PASS — one row per geography/measure/year; crude and age-adjusted statistics and their bounds are same-event variants, not separate behavior columns.
- FK keys present in dimension tables (§13 — `district_code`, `school_code`, `demographic`): PASS for applicable health geography FKs — all 159 county and 2,784 tract keys resolve, dimensions have unique keys, and there is no education/demographic FK.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL for population prose only (Fix 1). Structural grain, filterable `measure`, joins, county default and source-year metadata are correct.
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL for served semantic fidelity only (Fix 1). Numeric scale/types, suppression handling for current inputs, model-based-estimate caveats, no fabricated counts/rollups, logged filters, final-frame manifest statistics, shared geography nulling and generic post-contract validation otherwise comply.

Field-level lineage and exclusions:

| Source field(s) | Gold disposition / computation |
|---|---|
| `year` | Int32 `year`, preserved from each source record (2022/2023) |
| `locationid` and pinned file level | County file -> String `county_fips`, `tract_geoid=NULL`; tract file -> String `tract_geoid`, `county_fips=NULL` |
| `measureid` | Explicit four-entry map -> String `measure`; no fallback or collapsing aliases |
| `datavaluetypeid`, `data_value_type` | Codes/labels checked; CrdPrv selects crude columns, AgeAdjPrv selects adjusted columns; paired on exact geography/measure/year |
| `data_value` | /100 -> `pct_adults` or `pct_adults_age_adjusted` |
| `low_confidence_limit` | /100 -> `pct_adults_ci_lower` or `pct_adults_age_adjusted_ci_lower` |
| `high_confidence_limit` | /100 -> `pct_adults_ci_upper` or `pct_adults_age_adjusted_ci_upper` |
| `categoryid`, `category` | Validated against category vocabulary, then used to retain RISKBEH; category implicit in topic |
| `stateabbr`, `statedesc`, `datasource`, `data_value_unit` | Verified constants GA / Georgia / BRFSS / %; excluded |
| `countyname`, `countyfips` (tract only) | Validated against tract dimension; labels/containing county belong in dimension |
| `locationname` | Tract: redundant GEOID checked against locationid; county: name checked against dimension; excluded |
| `measure`, `short_question_text` | Full/short label pins checked; definitions belong in contract, not fact cells |
| `data_value_footnote_symbol`, `data_value_footnote` | Both empty on all 12,408 in-scope records; no suppression marker or footnoted estimate is lost |
| `totalpopulation`, `totalpop18plus` | Population context, not observed/model case counts or a computation denominator; excluded as planned |
| `geolocation` | Dimension/geography attribute; excluded |

All 35,316 crude numeric cells are populated. All 1,908 county adjusted numeric cells are populated, and all 33,408 tract adjusted cells are correctly NULL. The crude estimate ranges from 0.043 to 0.591; adjusted prevalence ranges from 0.088 to 0.481. Both intervals contain their corresponding estimates. No zero, off-scale value or suppression marker needs masking in the current source. The reader's refusal of a future invalid/suppressed input is not evidence of a defect in current gold.

## Spot Checks

CSV record numbers below count the header as record 1. There is one release/schema era; both geographic variants and both BRFSS years are represented.

### Check 1: Recompute a collapsed county pair and all six metrics

- Bronze: `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`, records 4726–4727: Fulton `13121`, BINGE, 2023. Crude estimate/interval `(15.9, 13.5, 18.4)` percent; adjusted `(15.8, 13.4, 18.3)` percent.
- Transform path: `transform.py:238-270` -> `_places.to_gold` (`_places.py:892-948`): keep RISKBEH, join the two types on exact geography/year/measure, divide each value by 100, map BINGE, harmonize and no-op dedup.
- Gold: `data/gold/health/risk_behaviors/year=2023/counties.parquet`, `(2023, '13121', NULL, 'binge_drinking')`: crude `(0.159, 0.135, 0.184)` and adjusted `(0.158, 0.134, 0.183)`. These are the six direct /100 calculations; no averaging or selection of one statistic over the other.
- Result: MATCH — two records validly reshaped into one row, all six values preserved.

### Check 2: Preserve sleep's source year rather than the release year

- Bronze: `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`, records 74–75: Appling `13001`, SLEEP, source `year=2022`; crude `(37.3, 30.7, 44.3)`, adjusted `(38.3, 31.6, 45.3)` percent.
- Transform path: `_places.read_release` preserves source year; `transform.py:146-157,273-290` pins SLEEP to 2022; `build_gold` pivots and scales.
- Gold: `data/gold/health/risk_behaviors/year=2022/counties.parquet`, `(2022, '13001', NULL, 'short_sleep_duration')`: crude `(0.373, 0.307, 0.443)`, adjusted `(0.383, 0.316, 0.453)`.
- Result: MATCH — preserved and paired; no 2023/2025 sleep observation is invented.

### Check 3: Retain a tract with a different measure missing in shared bronze

- Bronze: `data/bronze/health/cdc_places/places/places_tract_2025_release_cwsq-ngmh.csv`, record 14070: `13053020206`, LPA, 2023, CrdPrv `(17.7, 12.9, 23.0)` percent. The shared source's missing TEETHLOST observation for this tract belongs to a different category.
- Transform path: `transform.py:240,248` selects this behavior, `_places.to_gold` maps LPA and sets the tract FK; its absent adjusted twin is legitimate because this is a tract.
- Gold: `data/gold/health/risk_behaviors/year=2023/tracts.parquet`, `(2023, NULL, '13053020206', 'no_leisure_time_physical_activity')`: crude `(0.177, 0.129, 0.230)`, all three adjusted cells NULL.
- Result: MATCH — preserved; the unrelated missing estimate does not remove the tract's risk-behavior observations.

### Check 4: Tract-only crude values and geography nulling

- Bronze: `data/bronze/health/cdc_places/places/places_tract_2025_release_cwsq-ngmh.csv`, record 49854: `13121000100`, CSMOKING, 2023, CrdPrv `(6.8, 5.3, 8.5)` percent.
- Transform path: `transform.py:248,266-270` -> shared pivot and health geography rules; CSMOKING -> current_cigarette_smoking.
- Gold: `data/gold/health/risk_behaviors/year=2023/tracts.parquet`, `(2023, NULL, '13121000100', 'current_cigarette_smoking')`: crude `(0.068, 0.053, 0.085)`, adjusted trio NULL.
- Result: MATCH — one preserved tract row, with no county estimate attached in error.

### Check 5: Explicit out-of-topic disposition

- Bronze: `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`, record 2: Appling `13001`, ACCESS2, PREVENT, 2023, CrdPrv `17.9` percent.
- Transform path: `transform.py:240-247` -> `_places.select_category`, which excludes and records categories other than RISKBEH.
- Gold: no `(2023, '13001', NULL, 'lack_of_health_insurance')` row exists in this topic; actual measure distincts are exactly the four risk behaviors.
- Result: MATCH — correctly filtered to the sibling prevention family, not silently lost from this topic's family.

### Check 6: Trace extrema of every metric

- Bronze: the two CSVs above; all minimum/maximum cells were traced, not merely checked against ranges.
- Transform path: the same `_places.to_gold` /100 operation; no clipping, masking or re-ranking.
- Gold: extrema agree as follows. Bounds listed with their estimate allow each whole source observation to be checked.
- Result: MATCH for all 12 metric-extreme checks.

| Observation | Source record | Source estimate / lower / upper (%) | Gold estimate / lower / upper | Metric extrema covered |
|---|---:|---|---|---|
| Tract 13121009001, CSMOKING 2023, crude | Tract 54654 | 4.3 / 3.4 / 5.5 | 0.043 / 0.034 / 0.055 | Minima of all three crude metrics |
| Tract 13021011500, LPA 2023, crude | Tract 3990 | 59.1 / 53.4 / 65.0 | 0.591 / 0.534 / 0.650 | Crude estimate and upper-bound maxima |
| Tract 13121006802, SLEEP 2022, crude | Tract 52717 | 58.2 / 53.6 / 62.4 | 0.582 / 0.536 / 0.624 | Crude lower-bound maximum |
| Forsyth 13117, CSMOKING 2023, adjusted | County 4589 | 8.8 / 6.7 / 11.1 | 0.088 / 0.067 / 0.111 | Minima of all three adjusted metrics |
| Hancock 13141, SLEEP 2022, adjusted | County 5595 | 48.1 / 40.4 / 55.7 | 0.481 / 0.404 / 0.557 | Adjusted estimate and upper-bound maxima |
| Muscogee 13215, SLEEP 2022, adjusted | County 8475 | 44.2 / 41.8 / 46.5 | 0.442 / 0.418 / 0.465 | Adjusted lower-bound maximum |

## Required Fixes

### Fix 1: Correct the all-adult population explanation in the emitted contract

- **Severity**: MEDIUM
- **Issue**: The transform emits an incorrect explanation of the populations represented by its four risk-behavior estimates. `limitations` says “denominators differ by measure”; the `measure` description and `non_additive.reason` say the measures cover different adults. All four measures target adults 18 and older. Their non-additivity follows from overlapping behaviors, not distinct eligibility populations. These assertions are served grounding text and can cause downstream explanations to misstate what the percentages mean.
- **Evidence**: In `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`, Fulton records 4726, 4748 and 4778 identify BINGE, CSMOKING and LPA as “among adults”, all with `year=2023` and `totalpop18plus=856802`; SLEEP record 4794 is also “among adults”, with its correctly distinct survey year 2022. This population column is corroborating context, not a case-count denominator. [CDC's definitions](https://www.cdc.gov/places/measure-definitions/health-risk-behaviors.html) explicitly identify the population as “All Adults” for each of the four measures. Gold faithfully preserves their observed shares: Fulton 2023 `binge_drinking=0.159`, `current_cigarette_smoking=0.099`, `no_leisure_time_physical_activity=0.200`, and 2022 `short_sleep_duration=0.398`. Nevertheless, `contracts/health/risk_behaviors.odcs.yaml` describes those gold rows with “each covers its own adults (every measure counts adults 18 and older), so denominators differ by measure”, “the measures also cover different adults”, and the same different-adults claim in `measure.description`. `_places.py:1248-1251,1368-1373,1400-1402` supplies that generic wording; this topic passes it through unchanged at the locations below. Exact in-memory contract regeneration confirms this is current authored behavior, not stale prose.
- **Location**: `src/etl/health/cdc_places/risk_behaviors/transform.py:348-352` (`_columns`, inherited measure description), `src/etl/health/cdc_places/risk_behaviors/transform.py:390` (`limitations`), and `src/etl/health/cdc_places/risk_behaviors/transform.py:396` (`non_additive`).
- **Suggested fix**: Supply topic-accurate wording for all three contract surfaces from `transform.py`: all four measures estimate prevalence among adults 18 and older; an adult may have several behaviors, so summing their prevalences is not the share with any behavior. Remove the claims that eligibility populations/denominators differ by measure, while retaining the existing source-year distinction for sleep, model-estimate caveats and `non_additive` declaration. The topic can override its inherited measure description and contract arguments locally; no schema/grain/metric change is required. Re-run the transform to regenerate the contract and gold, then verify that all three incorrect phrases are absent and that the exhaustive row/value reconciliation is unchanged.

## Notes

- No unresolved value, row-coverage, recode or join risk remains from the checks performed; no deeper audit step was deferred.
- No suppressed source observation exists to trace: both footnote fields are empty and all three source metrics are numeric for all 12,408 in-scope rows. Structural tract adjusted NULLs were traced instead.
- No arithmetic aggregate was manufactured; the county-pair recomputation in Check 1 covers the only collapsed-row operation. Independent modeled county values are not required to equal tract averages.
- The published year-specific metric means are not temporal evidence: each behavior has exactly one survey year in this release.
- The SHA-256 of the reviewed transform is `6f3e5faac179a447d1a2545193ae5410173d5a1bffaca974fb42296783ff58bc`; shared helper `2cb8cbe793059c4d424ff4aa354076a92a164c693a3e5f43d3687bfc28fd4f4c`. Contract schema hash is recorded above.
- Only this review report was written. Transform, helper, bronze, gold, contract, manifest and validation report were not modified. The topic remains unapproved; this report does not change approval state.
