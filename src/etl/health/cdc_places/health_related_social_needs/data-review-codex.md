# Data Review: health_related_social_needs

## Verdict

**Status**: NEEDS FIXES
**Must-fix count**: 1

Summary: All 20,601 gold rows and 65,142 published numeric values reconcile exactly to bronze. One MEDIUM fix is required: the emitted contract incorrectly says these seven measures cover different adult populations and have different denominators.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all four bronze checksums match; transform modified `2026-10-28T09:17:51.179326+00:00`, manifest generated `2026-10-28T09:17:57.669745+00:00`, validation timestamp `2026-10-28T09:24:59.672905+00:00`.
- Independent reconciliation used Python's CSV reader and decimal arithmetic to reconstruct every expected key and metric cell without using the transform's reshape. Missing keys: 0; extra keys: 0; duplicate gold keys: 0; numeric/null mismatches: 0 across 123,606 metric cells.
- A separate replay of the current reader and pure transformation functions, entirely in memory, reproduced persisted gold and all five manifest sections compared: files, row counts, categoricals, metric statistics and notes. No export, contract emission or validation-report writing was invoked.
- No early termination; the complete review was performed. Prior reviewer reports were not read.

## Files Reviewed

- Transform: `src/etl/health/cdc_places/health_related_social_needs/transform.py`.
- Shared implementation: `src/etl/health/cdc_places/_places.py`, including all source reads, validation lookups, filters, pivots, coverage calculations and emitted prose used by this topic.
- Contract: `contracts/health/health_related_social_needs.odcs.yaml`.
- Shared bronze directory: `data/bronze/health/cdc_places/places/`, resolved through the topic's `bronze:` entry in `topic-status.yaml`; there is no topic-specific bronze directory.
- Bronze observations: `places_county_2025_release_swc5-untb.csv` and `places_tract_2025_release_cwsq-ngmh.csv`; both files were inspected in full.
- Bronze documentation: `places_county_2025_release_metadata_swc5-untb.json`, `places_tract_2025_release_metadata_cwsq-ngmh.json`, `_provenance.md`, and `bronze-data-structure.md` in that directory. The two JSON files describe the datasets and columns; they contain no additional observations to ingest.
- Gold: `data/gold/health/health_related_social_needs/year=2023/counties.parquet` and `data/gold/health/health_related_social_needs/year=2023/tracts.parquet`.
- Manifest: `data/gold/health/health_related_social_needs/_transform_manifest.json`.
- Validation report: `data/gold/health/health_related_social_needs/_validation.json`.
- Dimensions: `data/gold/_dimensions/counties.parquet`, `data/gold/_dimensions/tracts.parquet`, and their contracts under `contracts/_dimensions/`.
- Supporting references: root and ETL/domain `CLAUDE.md` instructions; `docs/codex-review-contract.md`; `docs/contract-creation.md`; `docs/health-data-sources.md` B1; the required cleaning, profiling, transformation, review and pipeline skills; relevant reader, transformer, contract-emitter, metadata, contract-reader and validator utilities.
- External semantic cross-check: [CDC's health-related social-needs measure definitions](https://www.cdc.gov/places/measure-definitions/health-related-social-needs.html), accessed 2026-10-28, supports the seven definitions, target adult population and time windows.

## Contract Verification

- Schema/parquet column match: PASS — both files have the same ten columns, in exactly the declaration/contract order. `year` is Int32, both geography keys and `measure` are strings, and all six metrics are Float64.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, one categorical and six metrics. Natural grain is `(year, county_fips, tract_geoid, measure)`; precisely one geography key is populated per row. No surrogate key or demographic axis is introduced.
- Metric units and derived quality checks: PASS — all six metrics use `proportion`; all have SQL bounds of [0, 1]. `pct_adults` alone is the key metric. No component counts or pooled-rate formula are declared, correctly: these are modeled prevalences rather than published case-count/population ratios.
- Categorical enums: PASS — the seven authored measure values exactly equal actual gold distinct values, the manifest map output and observed source IDs after recoding. Every value covers 2023 and 2,943 gold rows; no total value is invented.
- Detail levels and layout metadata: PASS — `counties` and `tracts`, default `counties`, partition `year`, path `health/health_related_social_needs/year={year}/{detail}.parquet`, both local and S3 servers, available years `[2023]` and year range `2023-2023` match disk.
- Foreign-key descriptors: PASS — global counties on `county_fips`, global tracts on `tract_geoid`; both targets have unique natural keys and all fact keys resolve.
- Schema hash/version consistency: PASS — freshly projected transform declarations and current contract properties independently yield `8023d35f3058adba7245766c7fca2a0c7fea630d50e51be4b48c492a21a09e2b`; version `1.0.0` is appropriate for this new topic.
- Served population semantics: FAIL — `limitations`, the `measure` description and `non_additive.reason` inherit claims that the measures cover different adults. All seven target the same adults aged 18 and older. See Fix 1; the overlap warning itself remains correct.

## Validator Verification

- `_validation.json` fresh + passing: PASS — timestamp `2026-10-28T09:24:59.672905+00:00` is later than manifest generation; `passed: true`, 22 pass, 0 fail, 0 warning.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks passed, including both detail levels' geography and disclosure checks. Separately executing the contract's 17 SQL checks against current Parquet in an in-memory DuckDB connection also passed every assertion.
- Validator warnings explained: N/A — none. Each age-adjusted metric's 19,488 NULLs is the documented tract-only absence, not suppression or a failed match.
- §15b quality-check coverage (cross-column invariants authored): PASS — estimate/CI ordering for both trios, crude completeness, county-only age-adjusted completeness, exactly one geography key, measure-specific BRFSS year, complete county/tract measure grids and the year floor are authored and enforced. The overlapping social-needs measures are neither a partition nor a strict subset hierarchy; no sum-to-one rule is justified.

## Manifest Verification

- Files processed coverage: PASS — both observation CSVs are present with exact current row counts and ordered column inventories: county 12,720/22 columns; tract 111,359/24 columns. The JSON metadata and two Markdown documents are non-observation inputs. No unacknowledged read loss or unprocessed observation file exists.
- Categorical and recode coverage: PASS — actual `SOCLNEED` rows contain exactly the seven mapped IDs below; every mapping is semantically correct and `unmapped_count` is 0.
- Row-count reconciliation: PASS — 124,079 shared-source rows = 102,365 other-category rows + 1,113 age-adjusted rows folded into county columns + 20,601 gold rows. Manifest per-year counts and explicit reasons exactly match the independent ledger.
- Metric stats sanity: PASS — all six final-data summaries exactly match the manifest, including min/max, rounded mean, non-null count and null fraction. All estimates and bounds are numeric and possible on their published scale; no masking or suppression event is needed.

| Bronze measure ID | Gold measure | County gold rows | Tract gold rows |
| --- | --- | ---: | ---: |
| EMOTIONSPT | lack_of_social_emotional_support | 159 | 2,784 |
| FOODINSECU | food_insecurity | 159 | 2,784 |
| FOODSTAMP | received_food_stamps | 159 | 2,784 |
| HOUSINSECU | housing_insecurity | 159 | 2,784 |
| LACKTRPT | lack_of_reliable_transportation | 159 | 2,784 |
| LONELINESS | loneliness | 159 | 2,784 |
| SHUTUTILITY | utility_shutoff_threat | 159 | 2,784 |

All seven source IDs are BRFSS 2023. The release year 2025 is never substituted for the source year. SNAP receipt retains its meaning as assistance received, rather than an unmet hardship, in the topic-specific definitions and direction text.

| Metric | Non-null | NULL | Minimum | Maximum | Mean |
| --- | ---: | ---: | ---: | ---: | ---: |
| pct_adults | 20,601 | 0 | 0.016 | 0.751 | 0.1939 |
| pct_adults_ci_lower | 20,601 | 0 | 0.012 | 0.709 | 0.1655 |
| pct_adults_ci_upper | 20,601 | 0 | 0.021 | 0.808 | 0.2242 |
| pct_adults_age_adjusted | 1,113 | 19,488 | 0.044 | 0.434 | 0.2094 |
| pct_adults_age_adjusted_ci_lower | 1,113 | 19,488 | 0.036 | 0.383 | 0.1768 |
| pct_adults_age_adjusted_ci_upper | 1,113 | 19,488 | 0.053 | 0.495 | 0.2439 |

## Row and Join Accounting

- Bronze file/year disposition: PASS — one release/schema era, with the expected county/tract column differences. All source years and all 40 measures are accounted for; only this topic's seven-measure family enters gold.
- Filter accounting: PASS — the category filter removes precisely the five other CDC categories. Their combined county/tract source counts are `HLTHOUT` 37,223, `PREVENT` 21,714, `RISKBEH` 12,408, `DISABLT` 21,714 and `HLTHSTAT` 9,306. These sum to 102,365. All 15,509 BRFSS-2022 rows belong to other categories; zero social-needs observations are lost by omitting a 2022 gold partition.
- Join accounting: PASS — all reference and dimension keys are unique; no unexpected unmatched key or row multiplication occurs. Detailed counts follow.
- Deduplication accounting: PASS — zero duplicate source geography × measure × value-type groups across both complete CSVs. There are zero duplicate natural keys before and after gold deduplication. The documented higher-crude-value tie-break retains nothing over a competing row because no competing row exists. Harmonization, collision checking, deduplication and geography nulling each preserve 20,601 rows.
- Aggregation/unpivot accounting: PASS — county pairs reshape from 2,226 source rows into 1,113 gold rows without combining prevalence values; 19,488 tract rows remain 19,488. No count aggregation, weighted average, synthetic state row or geographic rollup is performed. Check 1 recomputes the six values of one collapsed county pair explicitly.

| Source file / BRFSS year | Read | Other categories removed | Social-needs rows | Age-adjusted rows folded | Gold |
| --- | ---: | ---: | ---: | ---: | ---: |
| County / 2022 | 1,590 | 1,590 | 0 | 0 | 0 |
| County / 2023 | 11,130 | 8,904 | 2,226 | 1,113 | 1,113 |
| Tract / 2022 | 13,919 | 13,919 | 0 | 0 | 0 |
| Tract / 2023 | 97,440 | 77,952 | 19,488 | 0 | 19,488 |
| Total | 124,079 | 102,365 | 21,714 | 1,113 | 20,601 |

| Join or generated comparison grid | Cardinality and observed result |
| --- | --- |
| Reader measure-pin lookup | 40 distinct right keys; 111,359 tract rows and 12,720 county rows retained; unmatched left keys 0; unused right measure IDs 0. |
| Reader value-type lookup | 2 distinct right keys; same input/output counts; unmatched left keys 0. Tract input validly leaves the age-adjusted lookup key unused. |
| Reader category-label lookup | 6 distinct right keys; same input/output counts; unmatched left keys 0; unused category keys 0. |
| Tract geography validation | 2,784 distinct source geographies -> 2,784 after left join to 2,796 unique dimension keys; unmatched source keys and county/name disagreements 0. The 12 unused dimension keys exactly match the documented special-use/water exclusions. |
| County geography validation | 159 source geographies -> 159 after left join to 159 unique dimension keys; unmatched keys, unused keys and name disagreements 0. |
| Crude/age-adjusted pivot | 20,601 crude left rows, 1,113 unique adjusted right rows, 20,601 joined rows. County anti-joins in both directions return 0. Exactly 19,488 unmatched left rows are tracts; their three adjusted cells are correctly NULL. |
| Coverage cross-products | 159 counties × 7 measures = 1,113; (2,796 tracts − 12 without estimates) × 7 = 19,488. These grids validate membership and never generate output observations. |
| County-versus-tract diagnostic | 19,488 tract facts remain 19,488 after their many-to-one dimension join; grouping gives 1,113 unique county × measure ranges. All 1,113 county facts match one range, with 0 missing matches and 36 outside-range estimates, exactly as documented. This calculation changes prose only. |

## Reconciliation Checks

- Artifact freshness: PASS — checksum gate passes all four source files with no unanalyzed files. Gold has exactly the two expected files, the sole 2023 partition and no stale partition. Both executable source files predate manifest generation.
- Contract freshness: PASS — current declaration/schema hash, exact data replay and on-disk column order agree; no legacy metadata dependency is used. Freshness does not excuse the factual prose defect in Fix 1.
- Year coverage: PASS — source `year` 2023 for every retained measure; 2025 is the release, not the observation year. No cross-era or trend inference is made from the two shared-source BRFSS years.
- Row preservation: PASS — independent CSV/Decimal reconstruction matches all 20,601 natural keys and all six metric cells per key, including structural NULLs. All 65,142 numeric source values survive once.
- Column coverage: PASS — field lineage and excluded-field dispositions follow below. The profiling report's suggested prevalence-type categorical is represented losslessly by separate crude/age-adjusted column trios, as explicitly documented by the implemented layout.
- Recode accuracy: PASS — every observed measure, category, statistic type and geography code agrees with its meaning and handling; no fallback label or invented value occurs.
- Asian-family demographic recodes (§5b): N/A — neither source nor gold contains racial breakdowns.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): N/A — no demographic breakdown or synthetic demographic total.
- Demographic collision aggregation before dedup (§5): N/A — no demographic mapping or collisions.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — `year`, `county_fips`, `tract_geoid`, `measure`, crude trio, adjusted trio.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — only the two legitimate geography FKs are retained; no label, coordinate, population context or structural helper column leaks into facts.
- Canonical column vocabulary (§16): PASS — descriptive `pct_*` names, consistent with the shared PLACES schema; validator vocabulary check passes.
- Shared categorical utilities applied (§10a): N/A — no grade or academic-subject column.
- Tidy long format (§9): PASS — measures remain an observation axis; statistic variants are the six same-measure metric columns.
- FK keys present in dimension tables (§13): PASS — all 159 county keys and 2,784 tract keys resolve; neither dimension has a duplicated key.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): FAIL — keys, filters and joins are correct, but consumers of the description and additivity explanation receive the incorrect target-population distinction in Fix 1.
- Standards compliance (catch-all for §1–§16 items not enumerated above): FAIL — one served semantic error. Types, scaling, source-defined suppression handling, logging/accounting, domain geography nulling, one-family shape, and complete final-frame manifest statistics pass. No impossible source metric is retained or hidden by dropping its row.

| Bronze field(s) | Gold lineage / disposition |
| --- | --- |
| year | `year`, Int32; preserves each retained row's BRFSS year. |
| locationid | `county_fips` for county rows, `tract_geoid` for tract rows; other geography key NULL. |
| measureid | `measure`, all seven explicit mappings verified above. |
| data_value_type / datavaluetypeid | `CrdPrv` selects the crude metric trio; `AgeAdjPrv` selects the adjusted trio on the same county key. No statistic is discarded. |
| data_value, CrdPrv | `pct_adults` = published percent / 100, rounded to three decimals. |
| low_confidence_limit, CrdPrv | `pct_adults_ci_lower`, same scaling. |
| high_confidence_limit, CrdPrv | `pct_adults_ci_upper`, same scaling. |
| data_value, AgeAdjPrv | `pct_adults_age_adjusted`, same scaling; NULL for tracts because no source row exists. |
| low_confidence_limit, AgeAdjPrv | `pct_adults_age_adjusted_ci_lower`, same scaling/structural absence. |
| high_confidence_limit, AgeAdjPrv | `pct_adults_age_adjusted_ci_upper`, same scaling/structural absence. |
| category / categoryid | Explicit family routing; other categories counted as excluded. |
| measure / short_question_text | Labels checked against pinned source vocabulary and documented in contract, not stored as redundant fact attributes. |
| countyname / countyfips / locationname | Redundant geography names/tract-parent code; validated against dimensions and excluded. |
| stateabbr / statedesc / datasource / data_value_unit | Validated constants GA / Georgia / BRFSS / percent; excluded. |
| data_value_footnote_symbol / data_value_footnote | Both empty in every actual source row; no suppressed observation is silently converted or removed. |
| totalpopulation / totalpop18plus | Census context, not prevalence numerator/denominator components; deliberately excluded from facts. They also corroborate the common target-population issue in Fix 1. |
| geolocation | Centroid context excluded from fact schema. |

## Spot Checks

CSV row references below count the header as row 1. Gold keys include year 2023 and the indicated geography and measure; the other geography key is NULL.

### Check 1 — County pair collapse and all six formulas

- Bronze: `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`, rows 4760–4761, Fulton `13121`, `FOODINSECU`: crude estimate/lower/upper `14.8 / 11.7 / 17.9`; age-adjusted `14.7 / 11.6 / 17.8`; both source years 2023.
- Transform path: topic `build_gold()` lines 281–313 -> shared `to_gold()` lines 892–948; join on level, source geography, source year and measure ID, then divide each source value by 100 and round to three decimals.
- Gold: `year=2023/counties.parquet`, `(13121, food_insecurity)`: crude `0.148 / 0.117 / 0.179`; adjusted `0.147 / 0.116 / 0.178`. Thus `14.8/100=0.148`, `11.7/100=0.117`, `17.9/100=0.179`, `14.7/100=0.147`, `11.6/100=0.116`, `17.8/100=0.178`.
- Result: MATCH — two statistic rows reshape into one fact with all six published values preserved; no averaging or geographic aggregation.

### Check 2 — Tract-only statistic and low extreme

- Bronze: tract CSV row 55821, tract `13121009804`, `FOODSTAMP`, crude `1.6 / 1.2 / 2.1`, year 2023.
- Transform path: topic `build_gold()` -> shared `to_gold()`; the left join has no adjusted tract row, and geography selection populates only `tract_geoid`.
- Gold: `year=2023/tracts.parquet`, `(13121009804, received_food_stamps)`: crude `0.016 / 0.012 / 0.021`; all adjusted metrics NULL.
- Result: MATCH — global minima of all three crude metrics; absence of adjusted estimates remains structural NULL, never zero.

### Check 3 — High extreme retained

- Bronze: tract CSV row 3982, tract `13021011500`, `FOODSTAMP`, crude `75.1 / 70.9 / 79.0`.
- Transform path: topic `build_gold()` -> shared `to_gold()`, percent conversion; no outlier mask.
- Gold: `(13021011500, received_food_stamps)`: crude `0.751 / 0.709 / 0.790`, adjusted trio NULL.
- Result: MATCH — global maxima of the crude estimate and lower bound are source-backed and preserved. Separately, row 52701, tract `13121006802`, `FOODSTAMP`, source `74.3 / 66.9 / 80.8` yields `0.743 / 0.669 / 0.808`, including the global crude-upper-bound maximum.

### Check 4 — County-only adjusted extremes

- Bronze: county CSV row 4633, Forsyth `13117`, `SHUTUTILITY`, adjusted `4.4 / 3.6 / 5.3`; row 6457, Jefferson `13163`, `LONELINESS`, adjusted `43.4 / 37.4 / 49.5`; row 2457, Clayton `13063`, `LONELINESS`, adjusted `43.2 / 38.3 / 48.1`.
- Transform path: topic `build_gold()` -> shared county-pair check and adjusted left join in `to_gold()`.
- Gold: Forsyth adjusted `0.044 / 0.036 / 0.053`; Jefferson `0.434 / 0.374 / 0.495`; Clayton `0.432 / 0.383 / 0.481`.
- Result: MATCH — together these trace the minimum and maximum of every adjusted metric. Different crude and adjusted values remain separate columns.

### Check 5 — Ordinary tract mapping

- Bronze: tract CSV row 49859, `13121000100`, `EMOTIONSPT`, year 2023, crude `16.7 / 14.2 / 19.2`.
- Transform path: topic `build_gold()` -> shared strict measure mapping and geography selection in `to_gold()`.
- Gold: `(13121000100, lack_of_social_emotional_support)`: `0.167 / 0.142 / 0.192`, adjusted trio and `county_fips` NULL.
- Result: MATCH — source year, tract identity, measure meaning and all three values survive.

### Check 6 — Negative disposition / excluded source year

- Bronze: county CSV row 24, `13001`, `COLON_SCREEN`, category `PREVENT`, year 2022, crude `58.7`; tract CSV row 13, `13001950100`, same measure/category/year, crude `56.8`.
- Transform path: topic `build_gold()` line 283 -> shared `select_category()` lines 873–889; `categoryid != SOCLNEED` is recorded as `other_places_category` for the actual source year.
- Gold: neither observation appears in this topic; all observed gold measures are the seven `SOCLNEED` measures and all source-derived gold years are 2023.
- Result: MATCH — intentional sibling-family exclusion, not lost social-needs data. No 2022 placeholder or fabricated zero is created.

### Check 7 — Target-population semantics

- Bronze: all seven Fulton measure pairs carry the same `totalpop18plus=856802`; all seven observations for tract `13121000100` carry `totalpop18plus=4293`. An exhaustive grouping finds exactly one adult-population value across these seven measures/types for every one of 159 counties and 2,784 tracts. CDC's measure definitions identify the same adult target for all seven.
- Transform path: topic `_columns()` inherits the shared measure description; `emit_contract()` lines 403 and 408 inherit shared limitations/additivity prose without specializing their population claims.
- Gold: both cited geographies have all seven correct facts, but their contract says “denominators differ by measure” and “the measures also cover different adults (every measure counts adults 18 and older).”
- Result: MISMATCH — the numerical data is accurate; its served explanation incorrectly attributes a difference in target populations. See Fix 1.

## Required Fixes

### Fix 1: Correct the shared-population explanation in this topic's emitted contract

- **Severity**: MEDIUM
- **Issue**: The contract incorrectly tells consumers that the seven social-needs measures cover different adult populations and have different denominators. All seven target adults aged 18 and older. The true reason these shares cannot be added into a share with any need is overlap between conditions; differing target age groups are not a reason for this topic. This text is grounding metadata for API/MCP/Data Talk consumers, so the distinction is a factual semantic error rather than a stylistic preference.
- **Evidence**: In bronze `data/bronze/health/cdc_places/places/places_county_2025_release_swc5-untb.csv`, all seven Fulton `13121` measures and both statistic types have year 2023 and adult population `856802`; the tract CSV's seven `13121000100` measures all have adult population `4293`. Every source geography has exactly one adult-population value across the seven measures/types. CDC's definitions independently confirm that all seven share the adult 18+ target. Gold `year=2023/counties.parquet` and `tracts.parquet` preserve these measures correctly, but their emitted contract's limitations say “each covers its own adults (every measure counts adults 18 and older), so denominators differ by measure”; its `non_additive.reason` says “the measures also cover different adults,” and its `measure.description` repeats that claim. Shared `_places.py` functions `limitations()`, `non_additive()` and `_measure_description()` supply these assertions; the topic passes them through unchanged.
- **Location**: `src/etl/health/cdc_places/health_related_social_needs/transform.py:358–365` (`_columns()`); `src/etl/health/cdc_places/health_related_social_needs/transform.py:403–408` (`emit_contract()` limitations and non-additive arguments).
- **Suggested fix**: Specialize this topic's limitations, measure description and non-additivity reason in `transform.py` so they state that all seven measures target adults aged 18 and older and that overlapping needs prevent summing the shares into a union prevalence. Remove the inherited claims of different populations/denominators from all three surfaces. Preserve the accurate modeled-estimate, SNAP-direction and no-pooling caveats, all schema/units, and the current numeric output. Re-run the transform and validation to regenerate the contract; this prose-only correction does not require a version bump. A targeted verification should confirm those three contract fields no longer assert different adult targets while gold remains value-identical.

## Notes

- Only this review report was written. Bronze, transform/helper code, contracts, manifest, validation report and Parquet were not modified.
- Reviewed county Parquet SHA-256: `39e39ef63ce99e06cc5a76e728a405ec3181a27a2857b868cde6b2fada99693b`.
- Reviewed tract Parquet SHA-256: `786a4175f3fba1b36a356502db7d285ed0eca96675ad8f14464f038a2d89890a`.
- No suppressed or impossible metric was encountered. The 12 dimension tracts absent from the source are absent from gold, not zero-filled. The shared source's missing `TEETHLOST` observation belongs to another category and creates no gap here.
- Thirty-six county estimates outside their own tracts' ranges reconcile to source-backed, separately modeled county figures; none was masked or recomputed from tracts.
- This review concerns the current local release snapshot. It neither approves the topic nor publishes any change.
