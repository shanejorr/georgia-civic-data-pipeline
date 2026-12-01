# Data Review: people_living_with_hiv

## Verdict

**Status**: PASS
**Must-fix count**: 0

Summary: All 1,005 gold rows and 2,010 metric cells reconcile to the six bronze PDFs or explicitly documented calculations; no transformation accuracy fixes are required.

## Summary

- Review date: 2026-10-28
- Review mode: Contract-and-manifest-first
- Scope: bronze -> transform.py -> contract -> validator -> gold accuracy review
- Artifact freshness: FRESH — all six bronze SHA-256 checksums match the structure report; the transform and shared reader predate the manifest, and validation follows it.
- Independently extracted every county observation, statewide total, statewide race count, and population denominator used by this topic from `pdftotext -layout -nopgbrk` output. Compared the complete expected key set and both metrics against actual Parquet: zero missing keys, extra keys, or unequal cells, including NULLs.
- Separately exercised the current transform's reading and assembly functions entirely in memory: the resulting DataFrame exactly equals current gold. No export, contract emission, transform `main()`, or artifact-writing validator was run.

## Files Reviewed

- Transform: `src/etl/health/dph/people_living_with_hiv/transform.py`
- Shared source reader and mappings: `src/etl/health/dph/_hiv.py`; report inventory in `src/etl/health/dph/download.py`; PDF extraction in `src/etl/immigration/_readers.py`.
- Contract: `contracts/health/people_living_with_hiv.odcs.yaml`
- Bronze directory: `data/bronze/health/dph/hiv_surveillance/`, resolved from the topic's `bronze:` entry in `topic-status.yaml`. All six PDFs were inspected, independently extracted, and reconciled:
  - 2019: `HIV_EPI_2019_GA_HIV_Surveillance_Summary_12072023_fixed error.pdf`
  - 2020: `HIV_EPI_2020_GA_HIV_Surveillance_Summary_120723_Fixed error.pdf`
  - 2021: `HIV_EPI_2021_GA_HIV_Surveillance_Summary_20231207_fixed error.pdf`
  - 2022: `HIV_EPI_2022_HIV_Surveillance_Summary_20240318.pdf`
  - 2023: `HIV Surveillance Summary Report, Georgia, 2023_updated on 3.13.26_ally.pdf`
  - 2024: `HIV_EPI_2024_GA_HIV_Surveillance_Summary_202604.pdf`
- Gold files: all 12 files under `data/gold/health/people_living_with_hiv/year={2019,2020,2021,2022,2023,2024}/`: `counties.parquet` and `states.parquet` for each year.
- Manifest: `data/gold/health/people_living_with_hiv/_transform_manifest.json`
- Validation report: `data/gold/health/people_living_with_hiv/_validation.json`
- Dimension data and contracts: `data/gold/_dimensions/{counties,demographics}.parquet`, `contracts/_dimensions/{counties,demographics,tracts}.odcs.yaml`.
- Supporting docs: `data/bronze/health/dph/hiv_surveillance/bronze-data-structure.md`; `docs/contract-creation.md`; `docs/codex-review-contract.md`; repository and health ETL instructions; `docs/health-data-sources.md` B4; cleaning standards and checklist; bronze, transform, review, fix, and pipeline workflow skills. Relevant crosswalk, transformer, metadata, contract-emitter/reader, and validator implementations were also inspected.
- Independence: no existing topic review report informed the findings.

## Contract Verification

- Schema/parquet column match: PASS — every file has exactly `year`, `county_fips`, `tract_geoid`, `demographic`, `num_people_with_hiv`, `people_with_hiv_per_100k`, in that order. Types are respectively Int32, String, String, String, Int64, Float64; required `year` and `demographic` are populated.
- Column roles and grain: PASS — `year`, `fk_county`, `fk_tract`, `fk_demographic`, and two metrics; natural grain is `(year, county_fips, tract_geoid, demographic)`. County rows have only `demographic='all'`; statewide race rows have NULL geography keys. No duplicate grain tuple exists.
- Metric units and derived quality checks: PASS — the count is `unit: count` and the rate's numerator component; the sole key metric is `people_with_hiv_per_100k`, `unit: rate_per_population`. Rates remain per 100,000, including values above 1. Neither metric is a proportion. No county population is supplied or inferred as a gold denominator; pooling county rates is correctly discouraged.
- Categorical enums: PASS — the explicitly authored demographic enum equals all ten actual codes. The manifest's recode output has nine codes; the tenth, `race_unknown`, is a documented calculated residual, not a recoded bronze label. All nine non-NULL-rate `value_coverage` entries and six `total_row_years` match gold; `race_unknown` correctly has no non-NULL key-metric coverage.
- Detail levels and layout metadata: PASS — state and county files only, default `counties`, `year` partitions, path template `health/people_living_with_hiv/year={year}/{detail}.parquet`, and local/S3 locations agree with the actual layout. Exactly 159 county rows per year; 8 state rows through 2021 and 9 thereafter. No unexpected or empty Parquet files.
- Foreign-key descriptors: PASS — county, tract, and demographic targets, natural keys, global scopes, and projected attributes agree with dimension contracts. All 159 county FIPS and ten demographic keys resolve. `tract_geoid` is always NULL; no school/district composite FK applies.
- Schema hash/version consistency: PASS — regenerating properties from the current in-code `COLUMNS` declaration and hashing with the authored grain reproduces `f21014e7f1f61edb232191d10d3a60fb7bfa289bcea6e0d7a9f3951a98c9527d`. Version `1.0.0`, topic identity, `sub_topic=dph`, and 2019–2024 coverage agree.

## Validator Verification

- `_validation.json` fresh + passing: PASS — manifest `2026-10-28T11:44:34.905047+00:00`; validation `2026-10-28T11:45:28.003670+00:00`, `passed: true`, 22 passes, zero failures or warnings. Transform mtime is `11:44:23.042885+00:00`; shared reader mtime is `11:43:50.524631+00:00`.
- Contract-driven checks (schema, grain, quality SQL, FKs, vocabulary): PASS — all named checks pass. Independently executed all 15 contract SQL checks against current gold in an in-memory DuckDB connection: the non-empty check returns 1,005; all 14 violation queries return zero.
- Validator warnings explained: N/A — none. Higher rate NULL counts from 2022 reflect DPH's small-count withholding and the documented race-denominator gaps.
- §15b quality-check coverage (cross-column invariants authored): PASS — checks cover annual county/state completeness, county rows restricted to `all`, race-count reconciliation, Asian-family era separation, censored-count/rate co-null behavior, zero-count/rate pairing, small-count rate restrictions, expected rate availability, county counts below the state total, year floor, and always-NULL tract keys. Source population values remain intermediates, so no unsupported count/population rate identity can be enforced solely from gold.

## Manifest Verification

- Files processed coverage: PASS — the six inventoried PDFs exactly equal `files_processed` and the downloader's pinned report set. All source years are represented. The other two bronze files, `_provenance.md` and `bronze-data-structure.md`, are documentation rather than observations.
- Categorical and recode coverage: PASS — independently checked every one of the 159 county-name/FIPS mappings and all 17 observed state race/total label mappings; both manifest categoricals have `unmapped_count=0`. All 13 observed population-table label variants resolve correctly, including the two-population denominator for the combined Asian/Pacific Islander bucket.
- Row-count reconciliation: PASS — 1,109 selected source rows minus 110 explicit exclusions plus six derived unknown-race rows equals 1,005. The manifest's derived `total_filtered=104` is the net bronze-minus-gold difference, not the number explicitly discarded; its `total_filtered_explicit=110` and `notes.row_accounting` explain the distinction.
- Metric stats sanity: PASS — recomputed all per-year non-NULL counts, NULL counts/shares, minima, maxima, and means for both metrics; every summary matches the manifest. There are five NULL counts and 35 NULL rates overall. Counts range from 3 to 66,898; rates from 52.8 to 3,166.5 per 100,000. The published 3 and large Stewart rates have explicit source-backed explanations.
- Read loss: PASS — no recorded read-loss events. County-table candidate/parsed counts are 177/177 in 2019–2022 and 178/178 in 2023–2024; the independent extraction recovers all 159 counties in every PDF.

## Row and Join Accounting

- Bronze file/year disposition: PASS — the ledger below covers this topic's selected county-table rows and state-table total/race rows. Other PDF tables have explicit dispositions below.
- Filter accounting: PASS — `read_report()` records 18 district exclusions per year (108 total), plus the repeated county-table Georgia total in 2023 and 2024 (two total). The latter is checked against the state PWH table before exclusion. No county, selected race row, or year is discarded.
- Join accounting: PASS — the counties dimension has 159 distinct normalized names and 159 distinct FIPS. Resolving the 159-name lookup preserves 159 rows with zero unmatched names or unused dimension counties. Joining the lookup to 954 county observations preserves 954 rows, with no NULL FIPS or multiplication. The district cross-check joins 18 distinct district rows to 18 county-group summaries per year: 18 outputs, zero unmatched keys on either side, zero multiplication. State rows bypass the county-name join deliberately.
- Deduplication accounting: PASS — source counties are unique within every report; statewide race labels map injectively within each year. Before and after deduplication there are 1,005 rows and zero duplicate natural-key groups. No competing row or overlap-year winner exists; the explicit larger-count tie-break is unused.
- Aggregation/unpivot accounting: PASS — source observations are already long. No county metrics are averaged, unpivoted, or collapsed. Population components are summed only for the combined Asian/Pacific Islander denominator; one unknown-race residual is added per year. District sums are validation intermediates, never served aggregates. Concrete calculations appear in the spot checks.

| Year / source PDF | County-table rows | State total + printed race rows | Explicit exclusions | Derived unknown row | Gold counties | Gold state rows | Gold total |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019 | 177 | 7 | 18 | 1 | 159 | 8 | 167 |
| 2020 | 177 | 7 | 18 | 1 | 159 | 8 | 167 |
| 2021 | 177 | 7 | 18 | 1 | 159 | 8 | 167 |
| 2022 | 177 | 8 | 18 | 1 | 159 | 9 | 168 |
| 2023 | 178 | 8 | 19 | 1 | 159 | 9 | 168 |
| 2024 | 178 | 8 | 19 | 1 | 159 | 9 | 168 |
| **Total** | **1,064** | **45** | **110** | **6** | **954** | **51** | **1,005** |

The input row universe intentionally excludes population-denominator rows and unrelated tables. The structure report classifies district-only demographic tables, state gender/age/transmission breakdowns, late/stage-3 diagnoses, and deaths as outside these two county topics. The transform additionally serves the eligible statewide race breakdown. Its `notes.not_in_gold` explicitly excludes gender identity, birth sex, age and transmission breakdowns with no population denominator, and the state ever-stage-3 subset; those are not silently lost county observations. New diagnoses belong to sibling `health/dph/hiv_new_diagnoses`. Column percentages are redundant with counts and used as parsing checks. County names, district names/IDs, and footnote digits are labels or cross-check intermediates, not fact columns.

| Year | County published count sum | County count NULLs | County rate NULLs | Georgia count | Printed race sum | Derived race_unknown | Georgia population | Georgia rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2019 | 57,677 | 1 | 1 | 58,594 | 57,755 | 839 | 10,617,423 | 551.9 |
| 2020 | 59,074 | 0 | 0 | 59,949 | 59,110 | 839 | 10,710,017 | 559.7 |
| 2021 | 60,532 | 2 | 2 | 61,518 | 60,582 | 936 | 10,799,566 | 569.6 |
| 2022 | 63,073 | 1 | 7 | 63,984 | 63,053 | 931 | 10,912,876 | 586.3 |
| 2023 | 63,957 | 0 | 7 | 65,195 | 64,302 | 893 | 11,029,227 | 591.1 |
| 2024 | 66,061 | 1 | 7 | 66,898 | 66,143 | 755 | 11,180,878 | 598.3 |

These county sums include published counts only; they do not fill suppressed cells. District checks preserve the five documented uncensored 2019 discrepancies: districts 1-1, 4, 8-1, and 9-2 are one above their county sums; district 5-1 is one below. Across all years, 99 district comparisons are exact, five have those pinned differences, and four fall within censored-cell bounds. No censored-cell residual is reported or stored by this audit.

## Reconciliation Checks

- Artifact freshness: PASS — current inventory, checksums, partitions, and timestamps agree; current-code in-memory reconstruction equals gold.
- Contract freshness: PASS — authored schema hash, actual schema, metadata, and code agree. No `_metadata.json` dependency.
- Year coverage: PASS — 2019–2024, exactly one input report per year; filename issue dates are not used as observation years. State-table titles confirm each data year.
- Row preservation: PASS — complete independent key reconciliation, 1,005/1,005 rows; all row-count changes are accounted for above.
- Column coverage: PASS — bronze year/title -> `year`; county label -> county FIPS; state race label -> demographic; county/state PWH N -> count; county printed rate or documented population calculation -> rate. `tract_geoid=NULL` is the health-domain constant; county `all` and derived `race_unknown` are explicit, documented values. Every classified fact field in this measure family is retained.
- Recode accuracy: PASS — exhaustive source-label/mapping comparison found no incorrect or fallback recode, leading-zero loss, or failed lookup.
- Asian-family demographic recodes (§5b): PASS — actual 2019–2021 PWH tables print the combined Asian/Native Hawaiian/Pacific Islander label; 2022–2024 print separate Asian and Native Hawaiian/Pacific Islander rows. Gold follows that change exactly, and the combined denominator sums the two printed population groups.
- Demographic mutual exclusivity (§5a — no rollup row alongside split source rows in the same category): PASS — no year/geography carries combined and split Asian-family rows together. Race groups plus the residual sum to each statewide total; `all` is the only overlap lane.
- Demographic collision aggregation before dedup (§5): N/A — no within-year canonical collisions or collapsed demographic observations. Different-year label aliases do not compete for the same key.
- Fact-table column order (year → geo → demographic → categoricals → metrics, §1): PASS — verified in all 12 actual files.
- Forbidden columns absent (`topic`, `detail_level`, name columns, census IDs, §11/§12): PASS — six lean fact columns only; no labels, health-district IDs, or population intermediate.
- Canonical column vocabulary (§16): PASS — `num_*` count naming and explicit per-100k rate naming; validator vocabulary check passes. Education-specific concepts do not apply.
- Shared categorical utilities applied (§10a): N/A — no `grade_level` or academic `subject`. Demographics use the shared HIV reader's explicit, canonical-guarded source maps rather than `normalize_demographic_column`; every actual mapping was verified, with no accuracy defect from this implementation difference.
- Tidy long format (§9): PASS — geography, demographic and year values are rows; no category/year metric columns.
- FK keys present in dimension tables (§13): PASS — all 159 county and ten demographic keys resolve; tract keys are unpopulated. School/district FKs do not apply.
- Contract-driven API semantics (row grain, filterable categoricals, FK joins): PASS — demographic is the disaggregation axis, county rows are totals only, statewide rows carry race detail, and geography NULLs identify the level. Key metric, numerator, units, and coverage accurately describe gold.
- Standards compliance (catch-all for §1–§16 items not enumerated above): PASS for accuracy — one prevalence measure family; correct integer/float types; suppression preserved as NULL; real published small counts preserved under the health rule; rates retain their population scale; no impossible values, unjustified masking, or fabricated populations. Pre-export validation/null-spike checks and final contract-driven validation are present. The specialised PDF parser checks tokens strictly before casting.

## Spot Checks

Source filenames below refer to the exact bronze directory and six-file inventory above. Source line numbers are one-based `pdftotext -layout -nopgbrk` lines. Transform locations refer to `src/etl/health/dph/people_living_with_hiv/transform.py`.

### Check 1: Earliest-era ordinary county

- Bronze: 2019 PDF, Table 29, line 1874: Fulton County, PWH count `16120`, rate `1515.1`.
- Transform path: `county_rows()` at line 645; `build_gold()` at line 1030 resolves Fulton to `13121`.
- Gold: `data/gold/health/people_living_with_hiv/year=2019/counties.parquet`, `(county_fips='13121', demographic='all')`: count 16,120, rate 1,515.1.
- Result: MATCH — preserved; diagnosis columns `557 / 52.4` were not confused with PWH.

### Check 2: Published uncensored small count

- Bronze: 2020 PDF, Table 29, line 1968: Webster County, PWH `3 / 115.6`.
- Transform path: `county_rows()` at line 645 checks the pinned `(2020, Webster): 3` exception and preserves the printed values.
- Gold: `data/gold/health/people_living_with_hiv/year=2020/counties.parquet`, `county_fips='13307'`: count 3, rate 115.6.
- Result: MATCH — correctly preserved under the documented health-domain publisher-suppression decision.

### Check 3: Censored count and early rate marker

- Bronze: 2021 PDF, Table 29, line 2154: Webster County, PWH `<5 / --`.
- Transform path: shared `_hiv._typed_rows()` converts the two tokens to NULL; `county_rows()` at line 645 preserves the observation.
- Gold: `data/gold/health/people_living_with_hiv/year=2021/counties.parquet`, `county_fips='13307'`: both metrics NULL.
- Result: MATCH — preserved row, no zero fill or inferred count. The 2019 `<5 / -` and 2022/2024 `<5 / ---` cases were also exhaustively checked.

### Check 4: Changed county-label era and withheld small-count rate

- Bronze: 2022 PDF, Table 29: Fulton Co., line 1662, PWH `16,975 / 1,579.6`; Glascock Co., line 1717, PWH `7 / ---`.
- Transform path: content-based `detect_layout()` at line 610; shared suffix removal; `county_rows()` at line 645 and county lookup in `build_gold()` at line 1030.
- Gold: `data/gold/health/people_living_with_hiv/year=2022/counties.parquet`: Fulton `13121` is 16,975 / 1,579.6; Glascock `13125` is 7 / NULL.
- Result: MATCH — the `Co.` layout and post-2021 rate withholding preserve count semantics.

### Check 5: Latest-era extreme county and footnote

- Bronze: 2024 PDF, Table 35, line 2368: Stewart Co.4, PWH `140 / 2911.2`; the footnote identifies cases associated with a federal immigration detention facility.
- Transform path: shared parser strips the footnote from the lookup name; `county_rows()` at line 645 keeps the published rate; contract prose at line 307 carries the facility caveat.
- Gold: `data/gold/health/people_living_with_hiv/year=2024/counties.parquet`, `county_fips='13259'`: 140 / 2,911.2.
- Result: MATCH — an extreme but source-backed rate is preserved and documented.

### Check 6: Calculated statewide rate and published later benchmark

- Bronze: 2019 PDF, Table 5, line 490: total 58,594; Table 30, line 2042: population 10,617,423. In 2024, Table 8 prints 66,898, Table 37 prints population 11,180,878, and Table 35 publishes the Georgia rate 598.3.
- Transform path: `read_population()` at line 859; `check_denominator()` at line 889; `state_all_row()` at line 935.
- Gold: `year=2019/states.parquet`, `demographic='all'`: `round(58,594 × 100,000 / 10,617,423, 1) = 551.9`. The corresponding 2024 row is 66,898 / 598.3, exactly the printed rate and the recomputation.
- Result: MATCH — calculated early statewide rates are disclosed; later rates are source values, not county-rate averages. All six years were recomputed.

### Check 7: Combined Asian-family denominator aggregation

- Bronze: 2019 PDF, Table 5, line 501: Asian/Native Hawaiian/Pacific Islander count 298; Table 30 prints Asian population 454,147 and NHPI population 6,641.
- Transform path: `race_rows()` at line 764; `add_race_rates()` at line 827; `race_population()` at line 849 sums the two population components.
- Gold: `data/gold/health/people_living_with_hiv/year=2019/states.parquet`, `demographic='asian_pacific_islander'`: count 298; `round(298 × 100,000 / (454,147 + 6,641), 1) = 64.7`.
- Result: MATCH — concrete component-sum recomputation; no false Asian-only label or overlapping split rows.

### Check 8: Derived unknown-race row

- Bronze: 2024 PDF, Table 8, lines 783 and 792–798: total 66,898; race counts 44,592 + 10,530 + 6,549 + 383 + 23 + 10 + 4,056 = 66,143. Source methods explain missing demographic information.
- Transform path: `race_rows()` at line 764 calculates `unknown = total - sum(known race counts)` and adds the row; `add_race_rates()` supplies no invented population or rate.
- Gold: `data/gold/health/people_living_with_hiv/year=2024/states.parquet`, `demographic='race_unknown'`: `66,898 - 66,143 = 755`; rate NULL.
- Result: MATCH — explicitly derived, with no suppressed race count involved. All six residuals reconcile in the accounting table.

### Check 9: Race-rate availability changes

- Bronze: 2023 PDF, Table 8, line 811: multiracial 3,726; Table 37, line 2535: population 233,359. The 2024 PDF, Table 8, line 797 prints NHPI count 10; Table 37 prints population 8,111.
- Transform path: `add_race_rates()` at line 827 calculates rates only when a denominator exists and count is at least 12.
- Gold: `year=2023/states.parquet`, `multiracial`: 3,726 / 1,596.7, since `round(3,726 × 100,000 / 233,359, 1) = 1,596.7`. `year=2024/states.parquet`, `pacific_islander`: 10 / NULL.
- Result: MATCH — multiracial rate availability begins when the printed population appears; the newly calculated small-count NHPI rate is withheld while its published count survives.

### Check 10: Intentionally excluded district row

- Bronze: 2019 PDF, Table 29: district `1-1 Northwest (Rome)`, PWH 1,162 / 170.0.
- Transform path: `read_report()` at line 959 records the district exclusion; `check_districts()` at line 703 uses it only for reconciliation. Its one-person discrepancy from the uncensored county sum is explicitly pinned.
- Gold: `data/gold/health/people_living_with_hiv/year=2019/` has 159 county observations and eight statewide observations, no district key or district observation; the statewide total remains the independent Table 5 total 58,594.
- Result: MATCH — correctly filtered under the health-domain geography rule; district data were not fabricated as a county or state row.

## Notes

- PASS concerns fidelity to current bronze and documented project rules, not the completeness or medical interpretation of DPH surveillance. No new external claims or source refresh was needed.
- DPH's 2019–2020 table sections do not reconcile perfectly with their printed totals; the derived unknown-race values are approximate in those years, as the existing contract explains. These source inconsistencies are not corrected by inventing counts.
- DPH prints small-count county rates in 2019–2021 and withholds them from 2022. The transform preserves that source-era distinction, including Webster's decided 2020 exception; it documents the difference from the sibling diagnoses topic's harmonised rate policy.
- County sums exclude censored counts and fall below the state total. The state row is read independently, not manufactured by summing counties. Population denominators used for state/race calculations stay in the manifest's notes rather than becoming fabricated county denominators.
- No early-stop condition was triggered. The audit completed full source-to-gold reconciliation and did not modify transform, shared utilities, contracts, bronze, gold, or validation artifacts.
- Reviewed transform SHA-256: `ee03f843c11ab81c4c82a7b2cd90c40dc0b7ad4efc69cb68fda5bee4b9052deb`.
